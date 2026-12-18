# Go 中的优雅关闭：实用模式

> 原文标题：Graceful Shutdown in Go: Practical Patterns
> 原文链接：https://victoriametrics.com/blog/go-graceful-shutdown/
> 发布日期：2025-05-02

---


## 核心要点

- 例如在 Kubernetes 中，默认宽限期是 30 秒，除非用 terminationGracePeriodSeconds 字段另行指定
- 也就是说，争取在 25 秒内完成所有事情，避免数据丢失或不一致
- 一种好的做法是预留约 20% 的时间作为安全边际，以免清理还没完成就被杀掉
- 具体等待多长取决于你的 readiness probe 配置；本文用下面这个简单配置，等待 5 秒
- 不可阻塞的信号：某些信号，如 SIGKILL（信号编号 9），无法被捕获或忽略。它们可能终止进程

## 导读

例如在 Kubernetes 中，默认宽限期是 30 秒，除非用 terminationGracePeriodSeconds 字段另行指定；也就是说，争取在 25 秒内完成所有事情，避免数据丢失或不一致；一种好的做法是预留约 20% 的时间作为安全边际，以免清理还没完成就被杀掉。全文分 7 个小节展开。

---

任何应用的优雅关闭通常都满足三个最低条件：

1. 关闭入口，停止来自 HTTP、pub/sub 等来源的新请求或消息。但保持对第三方服务（如数据库、缓存）的出向连接仍然活跃。
2. 等待所有进行中的请求完成。如果某个请求耗时过长，返回一个优雅的错误。
3. 释放关键资源，如数据库连接、文件锁或网络监听器。做最后的清理。

本文聚焦 HTTP 服务与容器化应用，但核心理念适用于所有类型的应用。

关于 Go 中优雅关闭实践的更多讨论，见 [Reddit](https://www.reddit.com/r/golang/comments/1kd6um8/graceful_shutdown_in_go_practical_patterns/) 与 [Hacker News](https://news.ycombinator.com/item?id=43889610) 上的讨论。

## 1. 捕获信号

在处理优雅关闭之前，我们首先要捕获终止信号。这些信号告诉应用该退出、开始关闭流程了。

那么，什么是信号？

在类 Unix 系统中，信号是软件中断。它们通知进程发生了某件事，应当采取行动。信号发出时，操作系统中断进程的正常流程来投递这个通知。

可能的几种行为：

- **信号处理器（signal handler）**：进程可以为某个特定信号注册处理器（一个函数）。收到该信号时这个函数会被执行。
- **默认动作**：如果没有注册处理器，进程按该信号的默认行为处理。这可能是终止、停止、继续或忽略该进程。
- **不可阻塞的信号**：某些信号，如 `SIGKILL`（信号编号 9），无法被捕获或忽略。它们可能终止进程。

你的 Go 应用启动时，甚至在 `main` 函数运行之前，Go runtime 就会自动为许多信号（`SIGTERM`、`SIGQUIT`、`SIGILL`、`SIGTRAP` 等）注册信号处理器。不过对优雅关闭来说，通常只有三个终止信号重要：

- `SIGTERM`（Termination）：请进程终止的标准且礼貌的方式。它不强追进程停下。Kubernetes 想让你应用退出时就会先发这个信号，然后才强制杀掉它。
- `SIGINT`（Interrupt）：用户想在终端里停止进程时发出，通常是按 `Ctrl+C`。
- `SIGHUP`（Hang up）：最初用于终端断开连接。现在常被改用作通知应用重新加载配置。

人们主要关心 `SIGTERM` 与 `SIGINT`。`SIGHUP` 如今用于关闭的较少，更多用于重载配置。详见 [SIGHUP Signal for Configuration Reloads](https://blog.devtrovert.com/p/sighup-signal-for-configuration-reloads)。

默认情况下，当你的应用收到 `SIGTERM`、`SIGINT` 或 `SIGHUP` 时，Go runtime 会终止应用。

洞察：Go 是如何终止你的应用的

当你的 Go 应用收到 `SIGTERM`，runtime 先用内置处理器接住它，检查是否注册了自定义处理器。如果没有，runtime 临时禁用自己的处理器，再把同一个信号（`SIGTERM`）发给应用。这一次由操作系统按默认行为处理，也就是终止进程。

你可以用 `os/signal` 包注册自己的信号处理器来覆盖这一行为。

```
func main() {
  signalChan := make(chan os.Signal, 1)
  signal.Notify(signalChan, syscall.SIGINT, syscall.SIGTERM)

  // Setup work here

  <-signalChan

  fmt.Println("Received termination signal, shutting down...")
}
```

优雅关闭从信号设置开始

`signal.Notify` 告诉 Go runtime 把指定信号投递到 channel，而不是走默认行为。这让你能手动处理它们，避免应用被自动终止。

带 1 容量的缓冲 channel 是可靠处理信号的好选择。内部实现上，Go 用一个带 default 分支的 `select` 语句向该 channel 发送信号：

```
select {
case c <- sig:
default:
}
```

这与通常用于接收 channel 的 `select` 不同。用于发送时：

- 如果缓冲还有空间，信号被发出，代码继续执行。
- 如果缓冲已满，信号被丢弃，`default` 分支执行。如果你用的是无缓冲 channel 且没有 goroutine 正在接收，这个信号就会丢失。

尽管它只能存一个信号，这个缓冲 channel 仍能帮你避免在应用还在初始化、尚未开始监听时丢掉第一个信号。

你可以对同一个信号多次调用 `Notify`。Go 会把这个信号发到所有已注册的 channel。

当你多次按 `Ctrl+C`，它不会自动杀掉应用。第一次 `Ctrl+C` 给前台进程发 `SIGINT`，再按一次通常还是发 `SIGINT`，而不是 `SIGKILL`。大多数终端（如 bash 或其他 Linux shell）不会自动升级信号。如果你想强制停止，必须用 `kill -9` 手动发 `SIGKILL`。

这在本地开发中并不理想——你可能希望第二次 `Ctrl+C` 强制终止应用。你可以在收到第一个信号后立刻用 `signal.Stop` 让应用不再监听后续信号：

```
func main() {
  signalChan := make(chan os.Signal, 1)
  signal.Notify(signalChan, syscall.SIGINT)

  <-signalChan

  signal.Stop(signalChan)
  select {}
}
```

从 Go 1.16 起，你可以用 `signal.NotifyContext` 简化信号处理，它把信号处理与 context 取消绑定起来：

```
ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
defer stop()

// Setup tasks here

<-ctx.Done()
stop()
```

你仍应在 `ctx.Done()` 之后调用 `stop()`，以便第二次 `Ctrl+C` 能强制终止应用。

## 2. 超时意识

知道应用在收到终止信号后还有多长时间可以关闭，这一点很重要。例如在 Kubernetes 中，默认宽限期是 30 秒，除非用 `terminationGracePeriodSeconds` 字段另行指定。超过这个时间，Kubernetes 会发 `SIGKILL` 强制停止应用。这个信号无法捕获或处理。

你的关闭逻辑必须在这个时间内完成，包括处理剩余请求和释放资源。

假设默认是 30 秒。一种好的做法是预留约 20% 的时间作为安全边际，以免清理还没完成就被杀掉。也就是说，争取在 25 秒内完成所有事情，避免数据丢失或不一致。

## 3. 停止接受新请求

使用 `net/http` 时，你可以通过调用 `http.Server.Shutdown` 方法实现优雅关闭。该方法让服务器停止接受新连接，等待所有活跃请求完成，然后关闭空闲连接。

它的行为如下：

- 如果某个连接上已有请求在进行，服务器会允许它完成。之后该连接被标记为空闲并被关闭。
- 如果客户端在关闭期间尝试建立新连接，会失败，因为服务器的监听器已经关闭。这通常会得到 “connection refused” 错误。

在容器化环境（以及许多其他带外部负载均衡器的编排环境）中，不要立刻停止接受新请求。即使 pod 已被标记为终止，它可能还会在一段时间内收到流量。

Kubernetes 的内部组件如 `kube-proxy` 会很快感知到 pod 状态变成 “Terminating”。随后它们会优先把**内部流量**路由到 `Ready,Serving` 端点，而不是 `Terminating,Serving` 的端点。

但外部负载均衡器独立于 Kubernetes 运行。它通常用自己的健康检查机制判断哪些后端节点该接收流量。这个健康检查表明节点上是否还有健康（`Ready`）且非终止中的 pod。然而这个检查需要一点时间才能传播开。

有两种处理方式：

1. 用 `preStop` hook 睡眠一段时间，让外部负载均衡器有时间意识到 pod 正在终止。

   ```
   lifecycle:
   preStop:
   	exec:
   	command: ["/bin/sh", "-c", "sleep 10"]
   ```

   而且非常重要的一点：`preStop` hook 花费的时间**包含在** `terminationGracePeriodSeconds` 之内。
2. 让 readiness probe 失败，并在代码层面睡眠。这个做法不仅适用于 Kubernetes 环境，也适用于其他带负载均衡器、需要知道 pod 未就绪的环境。

什么是 readiness probe？

readiness probe 通过配置的方式（HTTP 请求、TCP 连接或执行命令）周期性检查容器健康状况，从而判断容器何时准备好接受流量。如果探测失败，Kubernetes 把该 pod 从 service 的 endpoints 中移除，在它重新就绪之前不再接收流量。

要在这个短暂窗口内避免连接错误，正确的策略是先让 readiness probe 失败。这告诉编排器你的 pod 不该再接收流量了：

```
var isShuttingDown atomic.Bool

func readinessHandler(w http.ResponseWriter, r *http.Request) {
    if isShuttingDown.Load() {
        w.WriteHeader(http.StatusServiceUnavailable)
        w.Write([]byte("shutting down"))
        return
    }

    w.WriteHeader(http.StatusOK)
    w.Write([]byte("ok"))
}
```

先让 readiness 失败来延迟关闭

这个模式也被用作测试镜像里的代码示例。在[他们的实现](https://github.com/kubernetes/kubernetes/blob/95860cff1c418ea6f5494e4a6168e7acd1c390ec/test/images/agnhost/netexec/netexec.go#L357)中，用一个已关闭的 channel 来通知 readiness probe 在应用准备关闭时返回 HTTP 503。

在更新 readiness probe 表明 pod 不再就绪之后，等几秒钟，让系统有时间传播这个变化。

具体等待多长取决于你的 readiness probe 配置；本文用下面这个简单配置，等待 5 秒：

```
readinessProbe:
  httpGet:
    path: /healthz
    port: 8080
  periodSeconds: 5
```

*本指南只给你优雅关闭背后的思路。具体关闭策略该怎么规划，取决于你应用的特点。*

## 4. 处理进行中的请求

既然我们在优雅地关闭服务器，就需要根据关闭预算选择一个超时：

```
ctx, cancelFn := context.WithTimeout(context.Background(), timeout)
err := server.Shutdown(ctx)
```

调用 `server.Shutdown` 时，服务器停止接受新连接并关闭空闲连接，然后等待活跃 handler 结束。这个调用在两种情况下返回：

1. 所有活跃 handler 在 `ctx` 过期前结束，
2. 如果 `ctx` 先过期，Shutdown 返回 `ctx.Err()`，但未完成的 handler 会继续运行。

因此，返回 `nil` 错误意味着优雅关闭成功完成。非 nil 错误意味着要么 context 在关闭完成前就过期了，要么服务器无法关闭某个监听器。如果是 context 过期，一些 handler 可能还在运行。此时从 `main` 返回会连同进程一起终止它们，可能导致数据丢失、状态不一致、数据损坏……所以退出前一定要检查错误。

一个常见问题是：服务器正在关闭时，handler 并不会自动感知。

那么，我们怎么通知 handler 服务器正在关闭？答案是使用 context。主要有两种做法：

### a. 用 context 中间件注入取消逻辑

这个中间件用一个监听关闭信号的 context 包裹每个请求：

```
func WithGracefulShutdown(next http.Handler, cancelCh <-chan struct{}) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        ctx, cancel := WithCancellation(r.Context(), cancelCh)
        defer cancel()

        r = r.WithContext(ctx)
        next.ServeHTTP(w, r)
    })
}
```

### b. 用 `BaseContext` 为所有连接提供全局 context

这里我们创建一个带自定义 `BaseContext` 的服务器，可在关闭期间取消。这个 context 在所有入向请求间共享：

```
ongoingCtx, cancelFn := context.WithCancel(context.Background())
server := &http.Server{
    Addr: ":8080",
    Handler: yourHandler,
    BaseContext: func(l net.Listener) context.Context {
        return ongoingCtx
    },
}

// After attempting graceful shutdown:
cancelFn()
time.Sleep(5 * time.Second) // optional delay to allow context propagation
```

在 HTTP 服务器中，你可以自定义两类 context：`BaseContext` 与 `ConnContext`。对优雅关闭来说 `BaseContext` 更合适。它让你创建一个带取消能力的全局 context，作用于整个服务器，你可以取消它来通知所有活跃请求服务器正在关闭。

带传播延迟的完整优雅关闭

如果你的函数不尊重 context 取消，所有这些优雅关闭的工作都白费。尽量避免使用 `context.Background()`、`time.Sleep()` 或任何忽略 context 的函数。

例如，`time.Sleep(duration)` 可以替换成感知 context 的版本：

```
func Sleep(ctx context.Context, duration time.Duration) error {
    select {
    case <-time.After(duration):
        return nil
    case <-ctx.Done():
        return ctx.Err()
    }
}
```

资源泄漏

在较旧的 Go 版本中，`time.After` 会导致内存泄漏，直到定时器触发才释放。这在 Go 1.23 及以后已修复。如果你不确定自己用的是哪个版本，考虑用 `time.NewTimer` 配合 `Stop`，并在 `Stop` 返回 false 时可选地检查 `<-t.C`。

参见：[time: stop requiring Timer/Ticker.Stop for prompt GC](https://github.com/golang/go/issues/61542)

虽然本文聚焦 HTTP 服务器，同一概念也适用于第三方服务。例如 `database/sql` 包有 `DB.Close` 方法。它关闭数据库连接、阻止新查询开始，同时等所有进行中的查询结束后才完全关闭。

优雅关闭的核心原则在所有系统中都一样：**停止接受新请求或消息，并在定义的宽限期内给已有操作完成的时间。**

有人可能会问 `server.Close()` 方法——它立即关闭进行中的连接，不等请求完成。能否在 `server.Shutdown()` 返回错误后使用它？

简短回答是能，但这取决于你的关闭策略。`Close` 方法会强制关闭所有活跃监听器与连接：

- 正在使用网络的 handler 在尝试读写时会收到错误。
- 客户端会立刻收到连接错误，如 `ECONNRESET`（“socket hang up”）。
- 不过，不涉及网络交互的长耗时 handler 可能会**继续在后台运行**。

这就是为什么用 context 传播关闭信号仍是更可靠、更优雅的做法。

## 5. 释放关键资源

一个常见错误是一收到终止信号就释放关键资源。此时你的 handler 与在途请求可能还在使用那些资源。应当把资源清理推迟到关闭超时已过或所有请求都完成之后。

很多情况下，让进程直接退出就够了。操作系统会自动回收资源。例如：

- Go 分配的内存在进程终止时自动释放。
- 文件描述符由 OS 关闭。
- 进程句柄等 OS 级资源被回收。

不过，有些重要场景在关闭时仍需显式清理：

- **数据库连接**应当被正确关闭。如果还有未结束的事务，需要提交或回滚。没有正确的关闭，数据库只能依赖连接超时。
- **消息队列与 broker** 通常要求干净的关闭。这可能涉及刷出消息、提交 offset，或通知 broker 客户端正在退出。否则可能出现 rebalance 问题或消息丢失。
- **外部服务**可能不会立刻察觉断开。手动关闭连接能让这些系统比等 TCP 超时更快完成清理。

一个好规则是：按组件初始化的**逆序**关闭组件。这尊重了组件间的依赖关系。

Go 的 `defer` 语句让这更简单——最后 defer 的函数最先执行：

```
db := connectDB()
defer db.Close()

cache := connectCache()
defer cache.Close()
```

有些组件需要特殊处理。例如，如果你在内存中缓存数据，可能需要在退出前把数据写到磁盘。这种情况下，为该组件设计专门的关闭例程来妥善清理。

## 小结

下面是优雅关闭机制的完整示例。它写得平铺直叙、结构简单，便于理解。你可以按需定制，用 `errgroup`、`WaitGroup` 或其他模式：

```
const (
	_shutdownPeriod      = 15 * time.Second
	_shutdownHardPeriod  = 3 * time.Second
	_readinessDrainDelay = 5 * time.Second
)

var isShuttingDown atomic.Bool

func main() {
	// Setup signal context
	rootCtx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	// Readiness endpoint
	http.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
		if isShuttingDown.Load() {
			http.Error(w, "Shutting down", http.StatusServiceUnavailable)
			return
		}
		fmt.Fprintln(w, "OK")
	})

	// Sample business logic
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		select {
		case <-time.After(2 * time.Second):
			fmt.Fprintln(w, "Hello, world!")
		case <-r.Context().Done():
			http.Error(w, "Request cancelled.", http.StatusRequestTimeout)
		}
	})

	// Ensure in-flight requests aren't cancelled immediately on SIGTERM
	ongoingCtx, stopOngoingGracefully := context.WithCancel(context.Background())
	server := &http.Server{
		Addr: ":8080",
		BaseContext: func(_ net.Listener) context.Context {
			return ongoingCtx
		},
	}

	go func() {
		log.Println("Server starting on :8080.")
		if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			panic(err)
		}
	}()

	// Wait for signal
	<-rootCtx.Done()
	stop()
	isShuttingDown.Store(true)
	log.Println("Received shutdown signal, shutting down.")

	// Give time for readiness check to propagate
	time.Sleep(_readinessDrainDelay)
	log.Println("Readiness check propagated, now waiting for ongoing requests to finish.")

	shutdownCtx, cancel := context.WithTimeout(context.Background(), _shutdownPeriod)
	defer cancel()
	err := server.Shutdown(shutdownCtx)
	stopOngoingGracefully()
	if err != nil {
		log.Println("Failed to wait for ongoing requests to finish, waiting for forced cancellation.")
		time.Sleep(_shutdownHardPeriod)
	}

	log.Println("Server shut down gracefully.")
}
```

下图把整个关闭流程按时间轴串起来：

```
时间轴 →

SIGTERM   ┌─ isShuttingDown = true
  │       │    /healthz 开始返回 503
  ▼       ▼
──●───────●──────────────────────●──────────────────────────●──────────▶
  │       │                      │                          │
  │       │◀─ _readinessDrainDelay ─▶│                     │
  │       │   (等 LB / endpoints    │                      │
  │       │    感知到 pod 不就绪)    │                     │
  │       │                      │                          │
  │       │                  server.Shutdown(ctx)           │
  │       │                  · 停止接受新连接                │
  │       │                  · 关闭空闲连接                  │
  │       │                  · 等活跃 handler 结束           │
  │       │                      │                          │
  │       │                      │  ctx 超时 → cancelFn()  │
  │       │                      │  仍未结束 → 硬等         │
  │       │                      │  _shutdownHardPeriod     │
  │       │                      │                          │
  ▼       ▼                      ▼                          ▼
 入口关闭   新流量被引流到别的 pod    在途请求完成        进程退出
```

> 💡 **译注**：`SIGTERM` 与 `SIGKILL` 的区别是整个话题的起点：`SIGTERM` 是「请你自行退出」的请求，可以被捕获，因此你能借它做优雅关闭；`SIGKILL` 由内核直接施加，无法捕获、无法忽略，进程立刻消失，什么清理代码都不会执行。Kubernetes 删 pod 时先发 `SIGTERM`，等待 `terminationGracePeriodSeconds`（默认 30 秒，且 `preStop` 时间也算在内），超时才发 `SIGKILL`。所以优雅关闭的时间预算本质上是「你必须在这段宽限期内做完所有事」。

## 关于我们

如果你想监控服务、跟踪指标并观察一切表现，你也许该看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且省钱的方式，守护你的基础设施。

而我们是 Gopher，热衷于研究、实验并分享关于 Go 及其生态的知识。如果你发现任何过时内容或有疑问，别犹豫，联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [VictoriaMetrics 的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及 for-range 的坑](https://victoriametrics.com/blog/go-array/)
- [Go 中的切片：要么长，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go Map 详解：键值对究竟是如何存储的](https://victoriametrics.com/blog/go-map/)
- [Golang Defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring 或 go mod vendor：它是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [http](https://victoriametrics.com/blog/tags/http/)
- [graceful shutdown](https://victoriametrics.com/blog/tags/graceful-shutdown/)
- [kubernetes](https://victoriametrics.com/blog/tags/kubernetes/)

---

## 总结

**关键结论**

- 例如在 Kubernetes 中，默认宽限期是 30 秒，除非用 terminationGracePeriodSeconds 字段另行指定
- 也就是说，争取在 25 秒内完成所有事情，避免数据丢失或不一致
- 一种好的做法是预留约 20% 的时间作为安全边际，以免清理还没完成就被杀掉

**行文脉络**

- 1. 捕获信号
- 2. 超时意识
- 3. 停止接受新请求
- 4. 处理进行中的请求
- 5. 释放关键资源
- 小结
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
