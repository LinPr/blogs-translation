# Go time 包中的单调时钟与墙上时钟

> 原文标题：Monotonic and Wall Clock Time in the Go time package
> 原文链接：https://victoriametrics.com/blog/go-time-monotonic-wall-clock/
> 发布日期：2025-07-25

---


## 核心要点

- 这可以带来最高 1.5 倍的性能提升（快 50%）
- 这提供了极大的范围——约 ±2920 亿年
- 在上面的例子中，这表示自程序开始运行以来已经过了 0.001219709 秒
- 一个著名例子是闰秒 bug，它导致了 2016 年 Cloudflare 的一次故障
- 在公共互联网上，NTP 通常能达到几毫秒以内的精度；在高速局域网中，精度可以优于 1 毫秒

## 导读

现代操作系统通常维护两种时钟：墙上时钟（wall clock）和单调时钟（monotonic clock）。（全文分 4 个小节展开。）

---

墙上时钟是显示日历日期与时间的「真实世界」时钟，比如 UTC 或你的本地时间。这个时钟可以被同步调整（例如通过 NTP），也可以由系统管理员手动修改。它还可能在夏令时切换或闰秒时突然跳变。

NTP（Network Time Protocol）是一种标准互联网协议，允许计算机交换时间戳。计算机使用 NTP 将自己的时钟同步到协调世界时（UTC）。在公共互联网上，NTP 通常能达到几毫秒以内的精度；在高速局域网中，精度可以优于 1 毫秒。

由于墙上时钟可能向前或向后跳、变慢或变快，直接用墙上时钟测量时间间隔会引入误差。例如，通过 NTP 同步时间可能让时钟略微加速或减速；插入一个闰秒可能导致同一秒重复出现，等等。

在 Go 1.9 之前，time API 只使用墙上时钟时间。当系统时钟被调整时，这会产生 bug。一个著名例子是闰秒 bug，它导致了 [2016 年 Cloudflare 的一次故障](https://blog.cloudflare.com/how-and-why-the-leap-second-affected-cloudflare-dns/)。

为了解决这些问题，操作系统还使用了第二类时钟：单调时钟。这个时钟永远不会倒退。它只会稳定地向前推进，且无法被手动调整。

因为两种时钟行为不同，它们的用途也不同：

- 墙上时钟用于「报时」（给出具有全局意义的时间戳）。
- 单调时钟用于可靠地「测量时间间隔」。

Go 遵循了同样的思路。

> 💡 **译注**：为什么单调时钟能解决闰秒问题？NTP 的实现（如 Linux 的 `ntpd`）在需要把时钟向后拨时，通常不会直接跳回去，而是让时钟短暂「变慢」甚至停顿（这一手法叫 slewing / leap smear）。这种调整对墙上时钟是必要的（否则时间戳会重复），但对「测量耗时」是灾难——一段代码可能测出负的耗时。单调时钟绕开了这个问题，它只回答「自某个起点以来过了多少个纳秒」，与日历无关。

## 单调时钟（Monotonic Clock）

在 Go 中，调用 `time.Now()` 会返回一个表示当前时刻的 `time.Time` 结构体。这个结构体实际上持有两个不同的值：墙上时钟时间和一个（可选的）单调时钟读数。

单调部分在内部存储在 `time.Time` 结构体的 `ext` 字段里。你无法通过 Go 的公开 API 直接访问它——它只在幕后使用。

由于单调读数与当前进程和系统运行时长绑定，它在运行中的程序之外没有真实意义。这也是为什么序列化 `time.Time` 时不会包含单调分量。

但你在调试时可能注意到，打印 `time.Time` 结构体会多出一个类似 `m=+0.000123456` 的后缀：

```
func main() {
	now := time.Now()
	fmt.Println(now) // 2024-11-10 23:00:00 +0000 UTC m=+0.001219709
}
```

那个 `m=` 值显示了捕获该 `time.Time` 的瞬间单调时钟的偏移（以秒计）。在上面的例子中，这表示自程序开始运行以来已经过了 `0.001219709` 秒。

当你的 Go 程序启动时，它会记录当前操作系统的单调时钟值。每次调用 `time.Now()`，Go 计算自程序启动以来经过了多少时间。这就是那个隐藏的单调字段所显示的：**自进程启动以来**经过的纳秒数，而不是自机器开机以来。

## 常见错误

`time.Time` 中的单调时钟是可选的。一个 `time.Time` 值只有在由 runtime 直接创建时才包含单调读数。

这恰好只发生在一个地方：调用 `time.Now()` 时。构造 `time.Time` 值的其他方式，例如 `time.Date`、`time.Unix`、`time.Parse` 或任何反序列化函数，都不会设置单调标记。

下面这些只设置墙上时钟时间：

```
func main() {
	now := time.Now()
	fmt.Println(now)
	fmt.Println(now.UTC())
	fmt.Println(now.Truncate(0))
	fmt.Println(time.Date(2025, 7, 13, 0, 0, 0, 0, time.UTC))
}

// Output:
// 2025-07-13 12:14:36.707899 +0000 UTC m=+0.000080168
// 2025-07-13 12:14:36.707899 +0000 UTC
// 2025-07-13 12:14:36.707899 +0000 UTC
// 2025-07-13 00:00:00 +0000 UTC
```

可以看到，后三个时间都没有 `m=` 前缀。

上面的示例假设你的 location 使用 UTC 时区。要得到同样的输出，如有需要请把系统时区设为 UTC：

```
func init() {
   os.Setenv("TZ", "UTC")
}
```

### 比较两个 time.Time 值

一个常见错误是用相等运算符比较 `time.Time` 值：

```
func main() {
	now := time.Now()
	nowUTC := now.UTC()
	nowTruncated := now.Truncate(0)

	fmt.Println(now == nowUTC) // false
	fmt.Println(now == nowTruncated) // false
	fmt.Println(nowUTC == nowTruncated) // false
}
```

这里有两个问题。第一，调用 `now.UTC()` 或 `now.Truncate(0)` 时，这些方法会刻意从原值中移除单调部分。这就是 `now != nowTruncated` 的原因。

第二点更令人困惑：尽管 `now.UTC()` 和 `now.Truncate(0)` 都剥离了单调读数，用 `==` 比较它们仍然返回 `false`。这是因为 `time.Time` 结构体包含一个表示 location 的指针（`*time.Location`）。`UTC()` 方法不但移除了单调部分，还把 location 指针设为 nil。而 `Truncate(0)` 并没有改变 location 指针。

要正确比较两个 `time.Time` 值，应使用 `Equal` 方法：

```
fmt.Println(now.Equal(nowUTC)) // true
fmt.Println(now.Equal(nowTruncated)) // true
fmt.Println(nowUTC.Equal(nowTruncated)) // true
```

现在一切都符合预期了。`Equal` 方法有两条检查路径：

- 如果两个 `time.Time` 值都有单调读数，Go 比较它们的单调时钟。
- 如果没有，Go 比较墙上时钟值，包括秒和纳秒。

```
func (t Time) Equal(u Time) bool {
	// monotonic clock check
	if t.wall&u.wall&hasMonotonic != 0 {
		return t.ext == u.ext
	}

	// wall clock check
	return t.sec() == u.sec() && t.nsec() == u.nsec()
}
```

### 用墙上时钟测量时间

正如我们讨论过的，`time.Date`、`time.Unix` 和 `time.Parse` 这类函数创建只含墙上时钟字段的 `time.Time` 值。这些构造函数从不附带单调读数，因为它们不查询 runtime 的单调计数器。

只有 `time.Now`（以及少数内部调用它的辅助函数）会获取单调计数器并把它存进值里。当你使用不改变时刻本身的操作（例如 `Add`、`AddDate`、`Sub`、`Round`、`Truncate`，或与 `Duration` 的简单运算）时，如果原本有单调部分，Go 会把它一并带过去。

例如，`time.Since` 只是 `time.Now().Sub(t)` 的简写。如果你的 `time.Time` 值包含单调时钟，它就会使用单调时钟：

```
package time

func Since(t Time) Duration {
	if t.wall&hasMonotonic != 0 {
		return subMono(runtimeNano()-startNano, t.ext)
	}
	return Now().Sub(t)
}
```

如果你把 `time.Since` 用在没有单调时钟的 `time.Time` 值上，就可能出问题：

```
// parse the time (wall clock only, no monotonic)
lastModified, _ := time.Parse(http.TimeFormat, rawHeader)

// lastModified lacks monotonic data, so Since falls back to wall clock math
ago := time.Since(lastModified)
```

问题在于系统的墙上时钟可能不准确，而且可能被调整。这意味着 `ago` 可能并不代表 `lastModified` 与现在之间真实的时长。

关于性能的一个技巧

当你有超高热点路径需要获取当前墙上时钟时间时，有一个性能技巧。

不用 `time.Now()`，你可以借助另一个带有单调时钟的 `time.Time` 值来计算当前时间：

```
past := time.Now()
...
past.Add(time.Since(past))
```

这可以带来最高 1.5 倍的性能提升（快 50%）。但代价是它不会感知任何时钟调整，因为它用单调时钟（快路径）计算当前时间。否则，还是用更清晰的 `time.Now()`。

*（来源：[Aliaksandr Valialkin](https://x.com/valyala)）*

### 基于单调时间来调度

另一方面，如果你的应用关心「现在墙上时钟是几点？」或「下一个要处理的墙上时钟时间是什么？」，你需要使用墙上时钟比较，并且要小心时间可能倒退。

例如，在某些系统上，当机器进入睡眠或挂起时，单调时钟通常会暂停。系统恢复后，单调时钟从它停下的地方继续。睡眠期间的时间不会被计入。

Go 的设计默认在测量间隔和调度 timer 时使用单调时间（如 `time.NewTicker`、`time.Sleep` 等），帮你避免许多时序 bug，尤其是墙上时钟跳变引起的那类。这几乎总是正确的行为——除非你确实需要按人们看到的墙上时钟来调度，而不管时间跳变。这出现在 cron job、日志轮转、告警检查以及其他必须遵循日历时钟的任务中。

vmalert（VictoriaMetrics 的一个组件，以基于时间的方式检查告警状态）曾因系统时间变化导致过真实的生产问题。这在 [2025 年 6 月 20 日的 PR](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/9228/files)中修复了。

## time.Time 长什么样

在 Go 1.9 之前，`time.Time` 结构体很简单：

```
type Time struct {
	sec int64
	nsec int32

	loc *Location
}
```

这里，`sec` 是从 Go「内部」纪元（公元 1 年 1 月 1 日 00:00:00 UTC）起算的带符号 64 位秒数。`nsec` 是 [0, 1e9) 范围内的带符号 32 位纳秒数。二者合起来在数十亿年的范围内提供 1 纳秒精度。

Go 1.9 引入了单调时间，使测量经过时间不受时钟变化影响。从该版本起，调用 `time.Now()` 返回的 `time.Time` 值可以同时携带墙上时钟时间戳和一个可选的单调时间戳。

无论哪个 Go 版本，`time.Time` 一直占用 24 字节内存（两个 64 位字加一个指针）。在 Go 1.9 加入单调时间时，Go 团队保持了同样的尺寸：

```
type Time struct {
	wall uint64
	ext  int64

	loc *Location
}
```

仅看这个结构体，你无法看出两个时间戳是如何存储的。答案来自 Go 如何演化其时间布局。

为了把两个数字塞进 128 位，Go 改变了布局。当**没有**单调时间戳时，`ext` 可以用全部 64 位存储墙上时钟秒数。这提供了极大的范围——约 ±2920 亿年。

仅含墙上时钟时的 Go time.Time 字段

当存储单调时间戳时，`ext` 改为存放单调秒数。此时，墙上秒数被移入 `wall` 字。

包含单调时间戳时的 Go time.Time

为此，Go 使用 `wall` 中此前不需要的 33 位来表示墙上时钟秒数。这覆盖了 1885 到 2157 年，对实际日期来说足够。`wall` 的低 30 位仍然像以前一样存储纳秒。

但如果一个 `time.Time` 携带单调时钟，而它的墙上时钟日期落在 1885–2157 范围之外，会发生什么？

你可以在 `time.Add()` 方法中看到这一行为——它通常不会剥离单调时钟。它把 duration 同时加到墙上时钟和单调时钟上：

```
func (t Time) Add(d Duration) Time {
	...
	if t.wall&hasMonotonic != 0 {
		te := t.ext + int64(d)
		if d < 0 && te > t.ext || d > 0 && te < t.ext {
			// Monotonic clock reading now out of range; degrade to wall-only.
			t.stripMono()
		} else {
			t.ext = te
		}
	}
	return t
}
```

不过，当墙上时钟落在有效范围之外时，Go 会静默地剥离单调数据。所有这些腾挪对 `time.Time` 的使用者都是隐藏的。它就是能工作，但理解这个技巧能帮你知道底层发生了什么。

大多数时候这都没问题。但当我们的应用扩展到许多不同的机器和场景时，我们需要考虑边界情况，并理解一切是如何工作的。

下图示意 `time.Time` 的两种内存布局：

```
   仅墙上时钟（wall-clock only）              含单调时钟（with monotonic）
  ┌───────────────────────────────┐        ┌───────────────────────────────┐
  │ wall uint64                   │        │ wall uint64                   │
  │  ├─ 低位 30 bit：纳秒         │        │  ├─ 低位 30 bit：纳秒         │
  │  └─ 其余位：标志              │        │  ├─ 33 bit：墙上秒(1885-2157) │
  ├───────────────────────────────┤        │  └─ 1 bit：hasMonotonic       │
  │ ext int64                     │        │ ext int64                     │
  │  └─ 全部 64 bit：墙上秒       │        │  └─ 单调纳秒（自进程启动）    │
  │     （范围约 ±2920 亿年）     │        │                               │
  ├───────────────────────────────┤        ├───────────────────────────────┤
  │ loc *Location                 │        │ loc *Location                 │
  └───────────────────────────────┘        └───────────────────────────────┘
       24 字节                                   24 字节（大小不变）
```

## 关于我们

如果你想监控你的服务、追踪 metrics 并了解一切运行得如何，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它快速、**开源**，并且能节省成本，是看住你基础设施的好办法。

我们还是 Gopher，热衷于研究、实验并分享关于 Go 及其生态的知识。如果你发现任何过时内容或有疑问，欢迎联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上私信我。

相关文章：

- [VictoriaMetrics 上的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及与 for-range 的那些坑](https://victoriametrics.com/blog/go-array/)
- [Go 中的切片：要么长大，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go map 详解：键值对到底是怎么存的](https://victoriametrics.com/blog/go-map/)
- [Golang defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring，即 go mod vendor：那是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

---

## 总结

**关键结论**

- 这可以带来最高 1.5 倍的性能提升（快 50%）
- 这提供了极大的范围——约 ±2920 亿年
- 在上面的例子中，这表示自程序开始运行以来已经过了 0.001219709 秒

**行文脉络**

- 单调时钟（Monotonic Clock）
- 常见错误
- time.Time 长什么样
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
