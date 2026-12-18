# 如何用 Grafana Pyroscope 排查 Go 的内存泄漏

> 原文标题：How to troubleshoot memory leaks in Go with Grafana Pyroscope
> 原文链接：https://grafana.com/blog/how-to-troubleshoot-memory-leaks-in-go-with-grafana-pyroscope/
> 发布日期：2023-04-20

---

## 核心要点

- Go 有 GC 不代表不会泄漏：最常见的两种是 goroutine 永久阻塞（如向无缓冲 channel 发送后无人接收），以及 Timer/Ticker 未释放
- 泄漏的代价分三层：性能下降、系统不稳定（触发 Linux OOM killer）、资源与成本上升，所以越早发现越好
- `time.After` 的底层 Timer 在触发前不会被 GC 回收，官方文档明确建议在 goroutine 里改用 `time.NewTimer` / `time.NewTicker` 并显式 `Stop`
- 接入 Pyroscope 只需 `go get github.com/pyroscope-io/client/pyroscope` 加约 20 行初始化代码，默认采集 CPU、alloc objects/space、inuse objects/space，goroutine、mutex、block 需要显式开启
- 排查顺序是「先看 goroutine，再看 memory」：memory profile 只告诉你谁分配了内存，不会告诉你谁在持有它
- 修复前先写复现测试，可用 `go test -bench=. -benchmem` 与 `goleak` 锁定行为，避免同类问题复发

## 导读

Go 是带 GC 的语言，所以「内存泄漏」常被误以为不可能发生。这篇文章用一段十几行的 HTTP server 代码说明泄漏是怎么发生的：goroutine 卡在向 channel 发送数据上，永远不退出，连带它引用的内存一起无法回收。作者接着给出了一条可操作的排查路径——先在日志、指标、trace 里定位出问题的组件和时间点，再用 Pyroscope 的持续 profiling 把范围收窄到具体函数，最后用测试把问题钉住。文中的每个步骤都配了可直接复制的代码。

---

内存泄漏在任何编程语言里都可能是严重问题，Go 也不例外。尽管 Go 是带垃圾回收的语言，它仍然可能出现内存泄漏，进而导致性能下降，甚至让操作系统耗尽内存。

为了保护自己，Linux 操作系统实现了 Out-of-Memory（OOM）killer：它会识别并终止那些占用过多内存、导致系统无响应的进程。

这篇文章会探讨 Go 中内存泄漏最常见的成因，并演示如何用开源持续 profiling 方案 [Grafana Pyroscope](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt) 找到并修复这些泄漏。

## 传统可观测性信号

内存泄漏通常是通过随时间监控程序或系统的内存占用发现的。

如今系统复杂度已经高到很难直接缩小范围、指出泄漏发生在代码的哪一处。但这类泄漏会造成相当严重的问题：

1. **性能下降。** 随着泄漏发生，系统可用内存越来越少，程序可能变慢甚至崩溃，表现为性能退化。
2. **系统不稳定。** 如果泄漏足够严重，整个系统会变得不稳定，导致崩溃或其他系统级故障。
3. **成本与资源占用上升。** 随着泄漏发生，系统可能需要消耗更多资源来管理内存，从而降低了其他程序可用的系统资源总量。

正因如此，尽早发现并修复泄漏非常重要。

## Go 中内存泄漏的常见成因

开发者常常因为没能正确关闭资源、或者放任资源无界创建而造成内存泄漏，这一点同样适用于 goroutine。goroutine 可以被视为一种资源：它消耗系统资源（例如内存与 CPU 时间），如果管理不当就可能造成内存泄漏。

goroutine 是由 Go runtime 管理的轻量级执行线程，在 Go 程序运行过程中可以动态创建与销毁。

在 Go 里理论上可以创建无限多个 goroutine，因为 Go runtime 能创建并管理数百万个 goroutine，而不会带来显著的性能开销。不过实际上限取决于可用的系统资源，如内存、CPU 与 I/O。

开发者使用 goroutine 时常犯的一个错误，是创建太多 goroutine 却没有正确管理它们的生命周期。这会导致内存泄漏，因为不再需要的 goroutine 可能继续占用系统资源。

如果一个 goroutine 被创建后永不终止，它可能一直执行下去，并持有着内存中对象的引用，使这些对象[无法被垃圾回收](https://tip.golang.org/doc/gc-guide)。这会让程序内存占用随时间增长，最终可能形成内存泄漏。

如果你想把单个 HTTP 请求的工作并行化，创建多个 goroutine 并把工作分派给它们是合理的。

```
package main

import (
    "log"
    "net/http"
    "time"

    _ "net/http/pprof"
)

func main() {
    http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
        responses := make(chan []byte)
        go longRunningTask(responses)
           // do some other tasks in parallel
    })
    log.Fatal(http.ListenAndServe(":8081", nil))
}

func longRunningTask(responses chan []byte) {
    // fetch data from database
    res := make([]byte, 100000)
    time.Sleep(500 * time.Millisecond)
    responses <- res
}
```

上面这段简单代码演示了一个连数据库的 HTTP server 如何并行地泄漏 goroutine 与内存。由于 HTTP 请求并没有等待 response channel，`longRunningTask` 会永久阻塞，本质上泄漏了这个 goroutine 以及它创建的那块资源。

![泄漏的因果链：handler 用 make(chan \[\]byte) 创建无缓冲 channel 后直接返回，longRunningTask 卡在 responses <- res 上永远等不到接收方，其栈上引用的 100000 字节切片因此无法被 GC 回收。](/images/posts/grafana/1165-how-to-troubleshoot-memory-leaks-in-go-with-grafana-pyroscope/01-goroutine-leak.svg)

要避免这种情况，必须确保所有 goroutine 在不再需要时都被正确终止。可以用几种技巧做到：用 channel 通知某个 goroutine 应该退出、用 context 取消把取消信号传播给 goroutine、用 `sync.WaitGroup` 确保所有 goroutine 都已完成再退出程序。

为了避免无限创建 goroutine，我还建议使用 [worker pool](https://gobyexample.com/worker-pools)。当应用承受压力时，创建过多 goroutine 会导致性能变差，因为 Go runtime 不得不管理它们的生命周期。

> 💡 **译注**：这里的 `responses := make(chan []byte)` 是无缓冲 channel，发送方必须等到有接收方才能返回。`main` 里起了 goroutine 之后立刻返回、既不接收也不关闭 channel，于是 `longRunningTask` 永久停在 `responses <- res` 这一行。注意泄漏的不只是 goroutine 本身的栈（几 KB），还有它引用的那块 `100000` 字节的切片 —— 栈上有引用，GC 就认为它活着。这也是为什么 goroutine 泄漏经常表现为「内存线性上涨、CPU 却很闲」：泄漏对象不需要做任何事，只需要被引用着。

Go 中 goroutine 与资源泄漏的另一常见表现，是 Timer 或 Ticker 没有被正确释放。Go 关于 [`time.After`](https://pkg.go.dev/time#After) 函数的[文档](https://pkg.go.dev/time#After)其实暗示了这种可能：

> “After waits for the duration to elapse and then sends the current time on the returned channel. It is equivalent to NewTimer(d).C. The underlying Timer is not recovered by the garbage collector until the timer fires. If efficiency is a concern, use NewTimer instead and call Timer.Stop if the timer is no longer needed.”

（译文：After 等待时长过去，然后把当前时间发送到返回的 channel 上。它等价于 `NewTimer(d).C`。底层 Timer 在触发之前不会被垃圾回收器回收。如果在意效率，请改用 `NewTimer`，并在不再需要该 timer 时调用 `Timer.Stop`。）

如下所示，我建议在 goroutine 中始终使用 [`timer.NewTimer`](https://pkg.go.dev/time#NewTimer) 与 [`timer.NewTicker`](https://pkg.go.dev/time#NewTicker)，这样就能在请求结束时正确释放资源。

## 如何用 Pyroscope 找到并修复内存泄漏

持续 profiling 是发现内存泄漏的有效手段，尤其适用于泄漏发生在很长时间跨度内、或者发生得太快而无法人工观察的情况。持续 profiling 会随时间定期采样程序的内存与 goroutine 使用情况，从中找出可能指示泄漏的模式与异常。

通过分析 goroutine 与 memory profile，你可以在 Go 应用里定位内存泄漏。以下是使用 Pyroscope 的具体步骤。

（说明：本文聚焦 Go，但 Pyroscope 同样支持其他语言的内存 profiling。）

### 第 1 步：定位内存泄漏的来源

假设你已经有了监控，第一步是用日志、指标或 trace 判断出系统的哪一部分出了问题。

它可能以多种形式显现：

- 应用或 Kubernetes 记录了重启。
- 针对应用或主机内存占用的告警。
- 伴随 exemplar trace 的 SLO 违约。

一旦确定了出问题的系统部分与时间点，就可以用持续 profiling 把范围收窄到有问题的函数。

### 第 2 步：把 Pyroscope 集成进你的应用

要开始对 Go 应用做 profiling，需要先把我们的 Go module 引入你的应用：

```
go get github.com/pyroscope-io/client/pyroscope
```

然后在应用里加入以下代码：

```
package main

import "github.com/pyroscope-io/client/pyroscope"

func main() {
    // These 2 lines are only required if you're using mutex or block profiling
    // Read the explanation below for how to set these rates:
    runtime.SetMutexProfileFraction(5)
    runtime.SetBlockProfileRate(5)

    pyroscope.Start(pyroscope.Config {
        ApplicationName: "simple.golang.app",

        // replace this with the address of pyroscope server
        ServerAddress: "http://pyroscope-server:4040",

        // you can disable logging by setting this to nil
        Logger: pyroscope.StandardLogger,

        // optionally, if authentication is enabled, specify the API key:
        // AuthToken:    os.Getenv("PYROSCOPE_SB_AUTH_TOKEN"),

        // you can provide static tags via a map:
        Tags: map[string] string {
            "hostname": os.Getenv("HOSTNAME")
        },

        ProfileTypes: [] pyroscope.ProfileType {
            // these profile types are enabled by default:
            pyroscope.ProfileCPU,
                pyroscope.ProfileAllocObjects,
                pyroscope.ProfileAllocSpace,
                pyroscope.ProfileInuseObjects,
                pyroscope.ProfileInuseSpace,

                // these profile types are optional:
                pyroscope.ProfileGoroutines,
                pyroscope.ProfileMutexCount,
                pyroscope.ProfileMutexDuration,
                pyroscope.ProfileBlockCount,
                pyroscope.ProfileBlockDuration,
        },
    })

    // your code goes here
}
```

要了解更多，请查看 [Pyroscope 文档](https://pyroscope.io/docs/golang/)。

### 第 3 步：深入查看相关 profile

我建议先看随时间的 goroutine，确认有没有值得关注的地方，再切到内存排查。

在这个例子里，问题很明显就是我们的 `longRunningTask`，应该去看一看。但在真实场景中，你需要探索并把火焰图上看到的东西与应用里预期发生的相互印证。

有意思的是，火焰图里的 goroutine 堆栈实际上展示了函数的当前状态 —— 在我们的例子里，它阻塞在向 channel 发送上。这又是一条帮你理解代码正在做什么的信息。

> 对于内存而言，profile 会告诉你哪个函数分配了内存、分配了多少，但不会告诉你谁在持有它。你得自己弄清楚代码里到底哪里错误地持有了内存。

想更深入了解 Go 的性能 profile，我推荐读 [Julia Evans 这篇很棒的博文](https://jvns.ca/blog/2017/09/24/profiling-go-with-pprof/)。

### 第 4 步：用测试确认并预防

假设你已经定位到了问题，现在大概很想直接动手修 —— 但我建议先写一个能暴露问题的测试。

这样你可以避免让另一位工程师再犯同样的错误。而且既然你已经确信找到了问题，你会有一个坚实的反馈回路来证明它确实被解决了。

Go 有强大的测试框架，你可以用它写 benchmark 或测试来复现你的场景。

在 [benchmark](https://dave.cheney.net/2013/06/30/how-to-write-benchmarks-in-go) 期间，你甚至可以利用 `-benchmem`：

```
go test -bench=. -benchmem
```

要输出内存分配情况，如有需要你也可以用 [runtime.ReadMemStats](https://pkg.go.dev/runtime#ReadMemStats) 写一些自定义逻辑。

你还可以用 [goleak](https://github.com/uber-go/goleak) 包验证执行结束后没有 goroutine 泄漏：

```
func TestA(t *testing.T) {
    defer goleak.VerifyNone(t)

    // test logic here.
}
```

### 第 5 步：修复内存泄漏

现在你已经能复现并理解问题，该迭代修复方案并部署测试了。你可以再次利用持续 profiling 监控这次改动，验证是否符合预期。

## 认识 Pyroscope

最后，在完成所有这些调查与工作之后，你可以在 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=body-txt) 里截一张内存占用下降的图，向同事们分享这次胜利。

如果你还没试过 [Pyroscope](http://pyroscope.io)，现在正是上手的好时机。Pyroscope 团队已加入 Grafana Labs，我们正在把该项目与 Grafana Phlare 合并。可以看看我们发布这个消息的[博文](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt)，并在 [GitHub 上关注进展](https://github.com/grafana/pyroscope)。

*想了解更多？* *[现在免费注册](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=button)* *GrafanaCon 2023，直接听 Grafana Pyroscope 项目负责人讲他们的专场* *[Continuous profiling with Grafana Pyroscope: developer experience, flame graphs, and more](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=blog&plcmt=body-txt)**。*

---

## 总结

- **GC 只管「不可达」，不管「不必需」**：goroutine 卡在 channel 发送上时，栈里的引用仍算可达，GC 只能看着内存涨。判断泄漏时先看 goroutine 数量曲线，通常比看 heap 更快定位。
- **`time.After` 是高频陷阱**：它底层 Timer 在触发前不可回收，循环里反复调用会持续堆积；在 goroutine 内应改用 `NewTimer`/`NewTicker` 并在返回前 `Stop`。
- **memory profile 的边界要清楚**：它回答「谁分配」，不回答「谁持有」。真正的泄漏判定往往要结合 goroutine 堆栈（看到阻塞点）与代码逻辑（找到未释放的引用）。
- **修复流程比工具重要**：先定位组件与时间点 → 接入 agent → 看 goroutine 再切 memory → 写复现测试 → 修复后用 profile 验证，这条闭环同样适用于其他语言的内存问题。
- 一句话概括：Pyroscope 把「内存为什么一直涨」这个问题，从猜谜变成了一次可以按步骤走完的排查。
