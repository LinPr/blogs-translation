# Go sync.Mutex：正常模式与饥饿模式

> 原文标题：Go sync.Mutex: Normal and Starvation Mode
> 原文链接：https://victoriametrics.com/blog/go-sync-mutex/
> 发布日期：2024-08-09

---


## 核心要点

- 被 1000 个 goroutine 共享
- 这段汇编运行一个 30 个周期的紧凑循环（runtime.procyield(30)），反复让出 CPU 并递减自旋计数器
- 所以总共最多尝试 120 个周期
- Locked（第 0 位）：mutex 当前是否被锁。若为 1，则 mutex 已锁定，其他 goroutine 无法获取
- Woken（第 1 位）：若有 goroutine 已被唤醒并正试图获取 mutex，则置 1。其他 goroutine 不应被不必要地唤醒

## 导读

被 1000 个 goroutine 共享；这段汇编运行一个 30 个周期的紧凑循环（runtime.procyield(30)），反复让出 CPU 并递减自旋计数器；所以总共最多尝试 120 个周期。全文分 6 个小节展开。

---

本文是 Go 并发处理系列的一部分：

- Go sync.Mutex：正常模式与饥饿模式（我们在这里）
- [Go sync.WaitGroup 与对齐问题](https://victoriametrics.com/blog/go-sync-waitgroup/)
- [Go sync.Pool 及其背后的机制](https://victoriametrics.com/blog/go-sync-pool/)
- [Go sync.Cond，最被忽视的同步机制](https://victoriametrics.com/blog/go-sync-cond/)
- [Go sync.Map：用对工具做对事](https://victoriametrics.com/blog/go-sync-map/)
- [从 API 到 Hash Trie 理解 Go 的 sync.Map](https://victoriametrics.com/blog/go-sync-map-hash-trie/)
- [Go Sync.Once 很简单……真的吗？](https://victoriametrics.com/blog/go-sync-once/)
- [Go Singleflight 在你的代码里融化，而不是在你的数据库里](https://victoriametrics.com/blog/go-singleflight/)

Mutex，即 **MUT**ual **EX**clusion（互斥），在 Go 中基本上是确保同一时刻只有一个 goroutine 在操作共享资源的手段。这个资源可以是一段代码、一个整数、一个 map、一个 struct、一个 channel，或者几乎任何东西。

上面的解释并不是严格的「学术」定义，但它是理解这个概念的有用方式。

在今天的讨论中，我们仍旧从问题出发，转向解决方案，然后深入探究它底层究竟是如何拼装起来的。

## 为什么我们需要 sync.Mutex？

如果你在 Go 里折腾 map 的时间够长，可能会遇到这样讨厌的错误：

```
fatal error: concurrent map read and map write
```

这是因为我们没有保护 map，让多个 goroutine 试图同时访问并写入它。

我们可以用带 mutex 的 map 或 `sync.Map`，但那不是今天的重点。今天的主角是 `sync.Mutex`，它有三个主要操作：`Lock`、`Unlock` 与 `TryLock`（这个我们现在不展开）。

当一个 goroutine 锁住 mutex 时，它基本上是在说：「嘿，我要用一下这个共享资源」，其他所有 goroutine 都得等到 mutex 被解锁。用完之后，它应该解锁 mutex，好让其他 goroutine 轮到。

就这么简单。我们用一个简单的计数器例子看看它如何工作：

```
var counter = 0
var wg sync.WaitGroup

func incrementCounter() {
	counter++
	wg.Done()
}

func main() {
	for i := 0; i < 1000; i++ {
		wg.Add(1)
		go incrementCounter()
	}

	wg.Wait()
	fmt.Println(counter)
}
```

我们有一个 `counter` 变量，被 1000 个 goroutine 共享。Go 新手会认为结果应该是 1000，但它从来不是。这是因为所谓的「竞态条件」（race condition）。

竞态条件发生在多个 goroutine 在没有恰当同步的情况下同时访问并修改共享数据时。在这个例子中，自增操作（`counter++`）不是原子的。

它由多个步骤组成，下面是 ARM64 架构下 `counter++` 的 Go 汇编代码：

```
MOVD	main.counter(SB), R0
ADD	$1, R0, R0
MOVD	R0, main.counter(SB)
```

`counter++` 是一个读-改-写（read-modify-write）操作，上面的步骤并非原子，也就是说它们不是作为一个不可中断的单一动作执行的。

举例来说，goroutine G1 读取 counter 的值，而在它写入更新后的值**之前**，goroutine G2 读到了同一个值。随后两者都写回自己更新后的值，但由于它们读到的是同一个原始值，其中一次自增实际上就丢了。

Race condition

用 `atomic` 包是处理这个问题的好办法，但今天我们聚焦 mutex 如何解决它：

```
var counter = 0
var wg sync.WaitGroup
var mutex sync.Mutex

func incrementCounter() {
	mutex.Lock()
	counter++
	mutex.Unlock()
	wg.Done()
}

func main() {
	for i := 0; i < 1000; i++ {
		wg.Add(1)
		go incrementCounter()
	}

	wg.Wait()
	fmt.Println(counter)
}
```

现在结果就是 1000，正如我们预期。这里用 mutex 非常直白：用 `Lock` 与 `Unlock` 把临界区包起来。但要小心，如果你对一个已经解锁的 mutex 调用 `Unlock`，会导致致命错误 `sync: unlock of unlocked mutex`。

通常建议用 defer `mutex.Unlock()` 来确保解锁一定会发生，即使出了岔子。我们也有一篇关于 [Golang Defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)的文章。

另外，你也可以通过 `runtime.GOMAXPROCS(1)` 把 `GOMAXPROCS` 设为 1，结果仍然正确地是 1000。这是因为我们的 goroutine 不会并行运行，而且这个函数足够简单，运行期间不会被抢占。

## Mutex 结构：解剖

在深入 Go 的 `sync.Mutex` 中加锁与解锁流程之前，我们先拆解 mutex 自身的结构（或者说解剖）：

```
package sync

type Mutex struct {
	state int32
	sema  uint32
}
```

核心上，Go 中的 mutex 有两个字段：`state` 与 `sema`。它们看起来像简单的数字，但实际含义远不止表面所见。

`state` 字段是一个 32 位整数，表示 mutex 的当前状态。它实际上被划分为多个位，用来编码关于该 mutex 的各种信息。

Mutex structure

我们按照图中内容逐一梳理 `state`：

- Locked（第 0 位）：mutex 当前是否被锁。若为 1，则 mutex 已锁定，其他 goroutine 无法获取。
- Woken（第 1 位）：若有 goroutine 已被唤醒并正试图获取 mutex，则置 1。其他 goroutine 不应被不必要地唤醒。
- Starvation（第 2 位）：该位表示 mutex 是否处于饥饿模式（置 1）。我们稍后会深入这个模式的含义。
- Waiter（第 3-31 位）：剩余位数用来追踪有多少 goroutine 在等待该 mutex。

另一个字段 `sema` 是一个 `uint32`，充当信号量，用于管理与唤醒等待中的 goroutine。mutex 被解锁时，其中一个等待的 goroutine 会被唤醒去获取锁。

与 state 字段不同，`sema` 没有特定的位布局，而是依赖运行时内部代码来处理信号量逻辑。

## Mutex 加锁流程

在 `mutex.Lock` 函数中有两条路径：处理常见情形的 fast path 与处理不常见情形的 slow path。

```
func (m *Mutex) Lock() {
	// Fast path: grab unlocked mutex.
	if atomic.CompareAndSwapInt32(&m.state, 0, mutexLocked) {
		if race.Enabled {
			race.Acquire(unsafe.Pointer(m))
		}
		return
	}
	// Slow path (outlined so that the fast path can be inlined)
	m.lockSlow()
}
```

fast path 被设计得非常快，预期能处理大多数「mutex 尚未被占用」的加锁情况。这条路径还会被内联，也就是直接嵌入调用它的函数中：

```
$ go build -gcflags="-m"

./main.go:13:12: inlining call to sync.(*Mutex).Lock
./main.go:15:14: inlining call to sync.(*Mutex).Unlock
```

顺便一提，这个被内联的 fast path 是个巧妙的技巧，利用了 Go 的内联优化，在 Go 源码中被大量使用。

当 fast path 中的 CAS（Compare And Swap）操作失败时，说明 state 字段不为 0，mutex 当前已被锁定。

真正值得关注的是 slow path `m.lockSlow`，它承担了大部分繁重工作。我们不会太深入源码，因为那需要大量关于 Go 内部运作的知识。

我会讨论机制，可能带一点内部代码，以保持清晰。在 slow path 中，goroutine 会持续自旋（spin）以尝试获取锁，而不是直接进入等待队列。

*「你说的自旋是什么意思？」*

自旋意味着 goroutine 进入一个紧凑循环，反复检查 mutex 状态而不放弃 CPU。

在这里，它并不是简单的 `for` 循环，而是底层的汇编指令来做 spin-wait。我们快速瞥一眼 ARM64 架构下的这段代码：

```
TEXT runtime·procyield(SB),NOSPLIT,$0-0
	MOVWU	cycles+0(FP), R0
again:
	YIELD
	SUBW	$1, R0
	CBNZ	R0, again
	RET
```

这段汇编运行一个 30 个周期的紧凑循环（`runtime.procyield(30)`），反复让出 CPU 并递减自旋计数器。

自旋之后，它会再次尝试获取锁。如果失败，它还有三次机会自旋，才彻底放弃。所以总共最多尝试 120 个周期。若仍拿不到锁，它就增加等待者计数、把自己放进等待队列、进入睡眠，等待被信号唤醒后再试。

为什么需要自旋？

自旋背后的想法是先等一小会儿，期待 mutex 很快会释放，让该 goroutine 无需承担睡眠-唤醒的开销就能拿到 mutex。

如果我们的机器没有多核，自旋就不会启用，因为那只会白白浪费 CPU 时间。

*「但如果已经有别的 goroutine 在等这个 mutex，那这个 goroutine 先拿到锁，似乎不公平吧？」*

这就是为什么我们的 mutex 有两种模式：正常模式与饥饿模式。饥饿模式下自旋不生效。

在正常模式下，等待 mutex 的 goroutine 被组织成先进先出（FIFO）队列。当一个 goroutine 被唤醒、尝试获取 mutex 时，它并不会立刻获得控制权。相反，它必须与当时同样想要该 mutex 的新 goroutine 竞争。

这种竞争偏向新来的 goroutine，因为它们已经在 CPU 上运行，能迅速尝试抓取 mutex，而排队的 goroutine 还在唤醒过程中。

Mutex in Normal Mode

结果就是，刚被唤醒的 goroutine 可能经常在竞争中输给新来的竞争者，并被放回队列的最前面。

*「如果那个 goroutine 运气很差，每次醒来都刚好有新 goroutine 到来呢？」*

好问题。如果发生这种情况，它就永远拿不到锁。这就是我们需要把 mutex 切换到饥饿模式的原因。有一个 [issue #13086](https://github.com/golang/go/issues/13086) 讨论了之前设计的不公平问题。

如果一个 goroutine 超过 1 毫秒仍未能获取锁，饥饿模式就会启动。它旨在确保等待中的 goroutine 最终能公平地获得 mutex。

在这种模式下，当某个 goroutine 释放 mutex 时，它直接把控制权交给队列最前面的 goroutine。这意味着没有竞争、没有来自新 goroutine 的争抢。它们甚至不会尝试获取锁，只是排到等待队列末尾。

Mutex in Starvation Mode

在上图中，mutex 持续把访问权交给 G1、G2，依此类推。每个曾等待的 goroutine 获得控制权时都会检查两个条件：

- 它是否是等待队列中的最后一个 goroutine。
- 它等待的时间是否小于 1 毫秒。

只要任一条件为真，mutex 就切回正常模式。

## Mutex 解锁流程

解锁流程比加锁流程简单。我们仍有两条路径：被内联的 fast path，以及处理不常见情形的 slow path。

fast path 会清掉 mutex state 中的 locked 位。如果你还记得 mutex 的解剖，这是 `mutex.state` 的第 0 位。如果清掉该位后 state 变为 0，说明没有其他标志被设置（比如等待中的 goroutine），我们的 mutex 现在完全空闲。

但如果 state 不为 0 呢？

那就轮到 slow path，它需要知道我们的 mutex 处于正常模式还是饥饿模式。下面是 slow path 的实现：

```
func (m *Mutex) unlockSlow(new int32) {
	// 1. Attempting to unlock an already unlocked mutex 
	// will cause a fatal error.
	if (new+mutexLocked)&mutexLocked == 0 {
		fatal("sync: unlock of unlocked mutex")
	}
	if new&mutexStarving == 0 {
		old := new
		for {
			// 2. If there are no waiters, or if the mutex is already locked,
			// or woken, or in starvation mode, return.
			if old>>mutexWaiterShift == 0 || old&(mutexLocked|mutexWoken|mutexStarving) != 0 {
				return
			}
			// Grab the right to wake someone.
			new = (old - 1<<mutexWaiterShift) | mutexWoken
			if atomic.CompareAndSwapInt32(&m.state, old, new) {
				runtime_Semrelease(&m.sema, false, 1)
				return
			}
			old = m.state
		}
	} else {
		// 3. If the mutex is in starvation mode, hand off the ownership 
		// to the first waiting goroutine in the queue.
		runtime_Semrelease(&m.sema, true, 1)
	}
}
```

在正常模式下，如果存在等待者、且没有其他 goroutine 已被唤醒或已获得锁，mutex 会尝试原子地把等待者计数减一，并打开 `mutexWoken` 标志。如果成功，它就释放信号量，唤醒其中一个等待的 goroutine 去获取 mutex。

在饥饿模式下，它原子地递增信号量（`mutex.sem`），并把 mutex 所有权直接交接给队列中第一个等待的 goroutine。`runtime_Semrelease` 的第二个参数决定是否以 `true` 做交接（handoff）。

今天的讨论就到这里。感谢你的阅读，编码愉快。

下图对比两种模式下的唤醒行为：

```
   正常模式（Normal）                        饥饿模式（Starvation）
 ┌────────────────────────┐            ┌────────────────────────┐
 │ 释放锁 → 唤醒队首 G1     │            │ 释放锁 → 直接交接给 G1   │
 │        │               │            │        │               │
 │        ▼               │            │        ▼               │
 │  G1 与「新来的」G9 竞争   │            │  G9 不参与竞争           │
 │   │         │          │            │  直接排到队尾            │
 │   ▼         ▼          │            │                        │
 │ 谁先 CAS 谁赢            │            │  G1 无竞争拿到锁         │
 │  输者回到队列最前          │            │                        │
 └────────────────────────┘            └────────────────────────┘
  吞吐优先，可能饿死老等待者                 公平优先，1ms 阈值触发
```

> 💡 **译注**：`state` 字段用位域而不是多个独立字段，是为了让「加锁」「唤醒」「等待者计数」这些状态能在**一次** CAS 中原子地一起修改——如果拆成多个变量，就必须用多个原子操作加锁，慢且难以保证一致性。同理，`mutexWaiterShift = 3` 表示等待者计数从第 3 位开始，所以第 3-31 位最多能表示约 5 亿个等待者。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [Golang Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [Inside Go's Unique Package: String Interning Simplified](https://victoriametrics.com/blog/go-unique-package-intern-string/)
- [Vendoring, or go mod vendor: What is it?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [sync](https://victoriametrics.com/blog/tags/sync/)
- [mutex](https://victoriametrics.com/blog/tags/mutex/)

---

## 总结

**关键结论**

- 被 1000 个 goroutine 共享
- 这段汇编运行一个 30 个周期的紧凑循环（runtime.procyield(30)），反复让出 CPU 并递减自旋计数器
- 所以总共最多尝试 120 个周期

**行文脉络**

- 为什么我们需要 sync.Mutex？
- Mutex 结构：解剖
- Mutex 加锁流程
- Mutex 解锁流程
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
