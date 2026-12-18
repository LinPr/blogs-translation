# Go synctest：解决不稳定的测试

> 原文标题：Go synctest: Solving Flaky Tests
> 原文链接：https://victoriametrics.com/blog/go-synctest/
> 发布日期：2025-05-23

---


## 核心要点

- 想象一下如果它要等 5 秒而不是 5 微秒
- 测试实际上并没有等 5 秒
- 例如，如果一个 goroutine 睡 5 秒，而其他 goroutine 也都阻塞了，Go 会立刻把合成时间向前推进 5 秒
- synctest 是 Go 1.24 引入的新特性
- 这个测试启动一个 goroutine 去修改共享变量：它把 shared 设为 1，睡 1 微秒，再设为 2

## 导读

要理解 `synctest` 解决了什么，我们必须先看核心问题：并发测试中的不确定性。（全文分 3 个小节展开。）

---

```
func TestSharedValue(t *testing.T) {
	var shared atomic.Int64
	go func() {
		shared.Store(1)
		time.Sleep(1 * time.Microsecond)
		shared.Store(2)
	}()

	// Check the shared value after 5 microseconds
	time.Sleep(5 * time.Microsecond)
	if shared.Load() != 2 {
		t.Errorf("shared = %d, want 2", shared.Load())
	}
}
```

这个测试启动一个 goroutine 去修改共享变量：它把 `shared` 设为 1，睡 1 微秒，再设为 2。

同时，主测试函数等 5 微秒后检查 `shared` 是否已经变成 2。乍看起来，这个测试应该永远通过——毕竟 5 微秒足够 goroutine 跑完了。

然而，反复执行：

```
go test -run TestSharedValue -count=1000
```

会发现测试有时会失败。你可能看到这样的输出：

```
shared = 0, want 2
```

或者

```
shared = 1, want 2
```

这是因为测试是不稳定的（flaky）。有时检查执行时 goroutine 还没跑完，甚至还没被启动。结果取决于系统调度器，以及运行时多快能把这个 goroutine 捡起来执行。

`time.Sleep` 的精度和调度器的行为差异很大。操作系统差异、系统负载等因素都会影响时序。这使得任何仅依赖 sleep 的同步策略都不可靠。

虽然这个例子用微秒级延迟做演示，但真实世界的问题往往涉及毫秒甚至秒级延迟，尤其是在高负载下。

受这类不稳定问题影响的真实系统包括：后台清理、重试逻辑、基于时间的缓存淘汰、心跳检测、分布式环境中的 leader election 等等。

这类测试依赖时序，而且可能很耗时。想象一下如果它要等 5 秒而不是 5 微秒。

## 什么是 synctest？

`synctest` 是 Go 1.24 引入的新特性。它让并发代码能够以确定性的方式被测试——把 goroutine 放到受控的隔离环境中运行。

看一个不使用 `synctest` 的例子：

```
func TestTimingWithoutSynctest(t *testing.T) {
	start := time.Now().UTC()
	time.Sleep(5 * time.Second)
	t.Log(time.Since(start))
}
```

用下面的命令运行：

```
go test . -v
```

你会看到输出从来不是精确的 `5s`，而可能是 `5.329s`、`5.394s` 或 `5.456s`。这些偏差来自系统调度延迟与时钟精度。

有了 `synctest`，时间完全受控。时长变得一致，输出永远是 `5s`。

要使用 `synctest`，把测试逻辑包进一个函数并传给 `synctest.Run()`：

```
import "testing/synctest"

func TestTimingWithSynctest(t *testing.T) {
	synctest.Run(func() {
		start := time.Now().UTC()
		time.Sleep(5 * time.Second)
		t.Log(time.Since(start))
	})
}
```

然后用 `GOEXPERIMENT=synctest` 标志运行：

```
GOEXPERIMENT=synctest go test -run TestTimingWithSynctest -v
```

示例输出：

```
=== RUN   TestTimingWithSynctest
    main_test.go:8: 5s
--- PASS: TestTimingWithSynctest (0.00s)
PASS
```

注意 `synctest` 里的 `time.Sleep` 会立刻返回。测试实际上并没有等 5 秒。这让测试跑得快得多，同时依然精确。

现在我们知道 `synctest` 通过操纵时间来产生确定性行为，就可以用它修掉前面那个不稳定的测试。只要把测试主体包进 `synctest.Run`：

```
func TestSharedValue(t *testing.T) {
	synctest.Run(func() {
		var shared atomic.Int64
		go func() {
			shared.Store(1)
			time.Sleep(1 * time.Microsecond)
			shared.Store(2)
		}()

		// Check the shared value after 5 microseconds
		time.Sleep(5 * time.Microsecond)
		if shared.Load() != 2 {
			t.Errorf("shared = %d, want 2", shared.Load())
		}
	})
}
```

这样改完，测试每次都能通过。但它凭什么解决了「Go runtime 调度器没有把 goroutine 捡起来执行」这个问题？

原因是时间受控。这 5 微秒是模拟出来的，不是真实的。代码运行时，时间实际上是冻结的，由 `synctest` 管理其推进。换句话说，逻辑不再依赖真实时间，而是依赖一个确定性的执行顺序。

### 等待机制

除了合成时间，`synctest` 还提供了一个强大的同步原语：`synctest.Wait` 函数。

调用 `synctest.Wait()` 会阻塞，直到同一 `synctest` 组内所有其他 goroutine 要么已结束、要么处于「持久阻塞（durably blocked）」状态。`Wait()` 最常见的用法是：启动后台 goroutine，然后暂停到它们到达稳定点，再做断言。

下面这个例子用 `Wait()` 确保 `afterFunc` 回调已被调用：

```
synctest.Run(func() {
    ctx, cancel := context.WithCancel(context.Background())
    
    afterFuncCalled := false
    context.AfterFunc(ctx, func() {
        afterFuncCalled = true
    })
    
    // Cancel the context and wait for the AfterFunc to complete
    cancel()
    synctest.Wait()

    // Now we can safely check that the callback has been called
    fmt.Printf("after context is canceled: afterFuncCalled=%v\n", afterFuncCalled)
})
```

当我们调用 `cancel()` 时，传给 `context.AfterFunc` 的函数会在一个单独的 goroutine 中运行。没有协调机制，我们无法确定那个 goroutine 何时被调度、何时结束。

由于 `synctest` 追踪测试 bubble 内的所有 goroutine，它知道它们的精确状态。当 `Wait()` 返回时，它保证所有其他 goroutine 要么已结束、要么已阻塞。这让你能对程序状态做出可靠、确定的断言。

## synctest 是怎么工作的

`synctest` 通过创建名为「bubble」的隔离环境来工作。一个 bubble 就是一组 goroutine，它们在一个受控、独立的环境中运行，与程序的正常执行隔离开。

当你调用 `synctest.Run(f)` 时，Go runtime 会创建一个新的执行 bubble。这个 bubble 有几个独特特征，使其区别于常规 Go 行为：

### 1. 合成时间（Synthetic Time）

每个 bubble 有自己的合成时钟。这个合成时间从 2000 年 1 月 1 日 UTC 午夜开始（epoch 946684800000000000）：

```
func TestTimingWithSynctest(t *testing.T) {
	synctest.Run(func() {
		t.Log(time.Now().UTC())
	})
}

// Output:
// 2000-01-01 00:00:00 +0000 UTC
```

在 bubble 内部，时间不会随真实时间推进。相反，Go 会暂停时间并观察 goroutine 在做什么。只要还有 goroutine 处于活跃状态（未阻塞），合成时间就保持冻结：

```
func TestTimingWithSynctest(t *testing.T) {
	synctest.Run(func() {
		t.Log(time.Now().UnixNano())

		var now int64
		for range 10000000 {
			now = time.Now().UnixNano()
		}

		t.Log(now)
	})
}

// Output:
// 946684800000000000
// 946684800000000000
```

只有当 bubble 内所有 goroutine 都阻塞时，时间才会推进。这意味着它们在等待 `time.Sleep`、channel 接收、mutex 或其他阻塞调用之类的操作。

在 `synctest` bubble 中，时间只会推进到触发已调度事件的时刻。这让测试能完全控制执行的时序与顺序。

例如，如果一个 goroutine 睡 5 秒，而其他 goroutine 也都阻塞了，Go 会立刻把合成时间向前推进 5 秒。这样该 goroutine 立刻恢复执行，无需等待真实时间流逝。

### 2. Goroutine 协调

调用 `synctest.Run(f)` 时，当前 goroutine 成为 bubble 的 root。这个 root goroutine 负责管理合成时间，并协调 bubble 内所有其他 goroutine 的执行。

传给 `synctest.Run` 的函数 `f` 会在一个新的 goroutine 中启动，并成为 bubble 的一部分。root goroutine 随后进入一个循环，管理时间并控制其他 bubble goroutine 的调度。

（原文此处有一张示意图：展示 synctest 的 goroutine 状态。）

阻塞的 goroutine 分为两类：**外部阻塞（external blocked）** 与 **持久阻塞（durably blocked）**。

**持久阻塞**意味着该 goroutine 无法继续，直到有别的东西触发解阻塞，而这个「别的东西」是受测试环境内部控制的。例子包括：

- `time.Sleep()`
- `sync.Cond.Wait()`
- `sync.WaitGroup.Wait()`
- 对 `nil` channel 的操作
- `select` 语句，且所有 case 涉及的都是 bubble 内的 channel
- 在 bubble 内创建的 channel 上的发送与接收

如果 goroutine 在等待 bubble 之外的事件，它**不是**持久阻塞的。这些包括：

- 文件或网络 I/O 之类系统调用
- 外部事件处理（例如从 socket 读取）
- 在 bubble 之外创建的 channel 上的操作

从 `synctest` 的视角看，阻塞在外部事件上的 goroutine 被视为「仍在运行」，因为它的进展依赖真实世界状态。

所以如果你有一个永远外部阻塞的 goroutine，另一个 goroutine 持久阻塞在 `time.Sleep(5 * time.Microsecond)` 上，那么这个 sleep 永远不会完成。因为外部阻塞让系统无法达到「全部阻塞」状态，合成时间不会推进，持久阻塞的 goroutine 就一直停着。

当没有运行中的 goroutine、且所有活跃 goroutine 都持久阻塞时，`synctest` 会继续，要么唤醒等待 `synctest.Wait()` 的 goroutine，要么让 root goroutine 继续执行。决策逻辑如下：

```
func (sg *synctestGroup) maybeWakeLocked() *g {
	if sg.running > 0 || sg.active > 0 {
		return nil
	}

	sg.active++
	if gp := sg.waiter; gp != nil {
		return gp
	}

	return sg.root
}
```

此时 root goroutine 的职责是找出下一个已调度的定时器事件。这可能由 `time.Sleep`、`time.Timer`、`time.Ticker` 或 `time.AfterFunc` 触发——它们在内部都会创建定时器。

一旦 root 找到下一个事件，它就把合成时间设到那个时刻（`sg.now = next`），然后把自己挂起，等测试调度器恢复那个应当运行的 goroutine。

请记住，`synctest` 的设计目标主要是测试同步逻辑的时序与正确性，而不是精确模拟真实世界的时序行为。若使用不当，它可能掩盖在真实条件下才会出现的 bug。

最后一点说明：本文写作时 `synctest` 仍处于实验阶段。一些细节可能随时间变化，但核心概念预计会保持稳定。

下图示意 synctest bubble 的时间推进与状态判定：

```
                        ┌─────────────── bubble ───────────────┐
                        │                                      │
   synctest.Run(f) ────▶│  root goroutine  ← 管理合成时钟       │
                        │        │                             │
                        │        │  记录 running / active 计数  │
                        │        ▼                             │
                        │  ┌──────────────────────────────┐    │
                        │  │ 所有 goroutine 都持久阻塞？   │    │
                        │  └───────┬──────────────┬───────┘    │
                        │        否│              │是           │
                        │          ▼              ▼            │
                        │   时间保持冻结    有 goroutine 在     │
                        │   继续执行        等 synctest.Wait？  │
                        │                        │             │
                        │              ┌─────────┴─────────┐   │
                        │             是│                   │否 │
                        │              ▼                   ▼   │
                        │        唤醒 waiter        找到最早定时器│
                        │                           now = next │
                        └──────────────────────────────────────┘
                                        │
                                        ▼
                          推进合成时间 → 被唤醒的 goroutine 继续
```

关键区分在于「持久阻塞」：只有等待 bubble 内部可控事件（`time.Sleep`、bubble 内的 channel、`WaitGroup` 等）才算数；等待真实 I/O 的 goroutine 会让时钟永久停摆。

> 💡 **译注**：`synctest` 的核心思想是「虚拟时间（fake clock）+ 全局静止点检测」。它把测试中的所有 goroutine 关进一个 bubble，当检测到没有任何 goroutine 处于可运行状态时，就直接把时钟跳到下一个定时器到期时刻——于是 `time.Sleep(5*time.Second)` 瞬时完成。这与传统「注入 clock 接口」的做法相比更进一步：不需要改被测代码，`time` 包在 bubble 内被自动替换。代价是：一旦有 goroutine 阻塞在真实 I/O 上，整个机制就无法推进，所以测试里要避免混入真实网络/文件操作。

## 我们是谁

如果你想监控服务、追踪指标、了解各项表现，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它快速、**开源**、省钱，是照看你基础设施的好办法。

另外，我们是 Gopher——热爱研究、实验并分享 Go 及其生态知识的爱好者。如果你发现内容过时或有疑问，欢迎联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [Golang Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring, or go mod vendor: What is it?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [synctest](https://victoriametrics.com/blog/tags/synctest/)
- [goroutine](https://victoriametrics.com/blog/tags/goroutine/)
- [test](https://victoriametrics.com/blog/tags/test/)

---

## 总结

**关键结论**

- 想象一下如果它要等 5 秒而不是 5 微秒
- 测试实际上并没有等 5 秒
- 例如，如果一个 goroutine 睡 5 秒，而其他 goroutine 也都阻塞了，Go 会立刻把合成时间向前推进 5 秒

**行文脉络**

- 什么是 synctest？
- synctest 是怎么工作的
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
