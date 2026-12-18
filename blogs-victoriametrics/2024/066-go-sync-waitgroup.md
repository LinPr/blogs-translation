# Go sync.WaitGroup 与对齐问题

> 原文标题：Go sync.WaitGroup and The Alignment Problem
> 原文链接：https://victoriametrics.com/blog/go-sync-waitgroup/
> 发布日期：2024-09-06

---


## 核心要点

- Go 1.11 的方案是精简：把 state（含 counter 与 waiter）和 sema 合并成 3 个 uint32 字段
- 第一个元素（state1[0]）用于 sema
- 第二个元素（state1[1]）用于跟踪 waiter 计数
- 第三个元素（state1[2]）用于 counter
- 它由 VictoriaMetrics 的 CTO Aliaksandr Valialkin 贡献，在变更 22015 中引入

## 导读

Go 1.11 的方案是精简：把 state（含 counter 与 waiter）和 sema 合并成 3 个 uint32 字段；第一个元素（state1[0]）用于 sema；第二个元素（state1[1]）用于跟踪 waiter 计数。全文分 5 个小节展开。

---

本文是 Go 并发处理系列的一部分：

- [Go sync.Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- Go sync.WaitGroup and The Alignment Problem（就是本文）
- [Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)
- [Go sync.Cond, the Most Overlooked Sync Mechanism](https://victoriametrics.com/blog/go-sync-cond/)
- [Go sync.Map: The Right Tool for the Right Job](https://victoriametrics.com/blog/go-sync-map/)
- [Understanding Go's sync.Map from API to Hash Trie](https://victoriametrics.com/blog/go-sync-map-hash-trie/)
- [Go Sync.Once is Simple… Does It Really?](https://victoriametrics.com/blog/go-sync-once/)
- [Go Singleflight Melts in Your Code, Not in Your DB](https://victoriametrics.com/blog/go-singleflight/)

WaitGroup 基本上是「等待若干个 goroutine 完成工作」的一种手段。

`sync` 的每个原语都有自己的一套问题，这个也不例外。我们要重点关注 WaitGroup 的对齐问题——这也是它内部结构在不同版本中反复变化的原因。

本文基于 Go 1.23。如果后续有任何变化，欢迎通过 [X(@func25)](https://x.com/func25) 告诉我。

## 什么是 sync.WaitGroup？

*如果你已经熟悉 sync.WaitGroup，可以放心跳过这一节。*

先看问题：想象你手上有个大任务，于是你决定把它拆成若干可以同时运行、彼此不依赖的小任务。

为此我们使用 goroutine，因为它们能让这些小任务并发执行：

```
func main() {
    for i := 0; i < 10; i++ {
        go func(i int) {
            fmt.Println("Task", i)
        }(i)
    }

    fmt.Println("Done")
}

// Output:
// Done
```

但关键在于，主 goroutine **很可能**在其他 goroutine 完成之前就结束并退出了。

当我们派生大量 goroutine 去做事时，我们希望跟踪它们，这样主 goroutine 不会在其他人做完之前就结束退出。这就是 WaitGroup 的用武之地。每当一个 goroutine 完成任务，它通知 WaitGroup。

一旦所有 goroutine 都报到「完成」，主 goroutine 就知道可以安全结束，一切圆满收尾。

```
func main() {
    var wg sync.WaitGroup

    wg.Add(10)
    for i := 0; i < 10; i++ {
        go func(i int) {
            defer wg.Done()
            fmt.Println("Task", i)
        }(i)
    }

    wg.Wait()
    fmt.Println("Done")
}

// Output:
// Task 0
// Task 1
// Task 2
// Task 3
// Task 4
// Task 5
// Task 6
// Task 7
// Task 8
// Task 9
// Done
```

典型的流程是这样的：

- 添加 goroutine：在启动 goroutine 之前，你告诉 WaitGroup 预期有多少个。通过 `WaitGroup.Add(n)` 完成，n 是你计划运行的 goroutine 数量。
- goroutine 运行：每个 goroutine 各自干活。完成时它调用 `WaitGroup.Done()` 把计数器减一，以此通知 WaitGroup。
- 等待所有 goroutine：在不干重活的那个主 goroutine 里，你调用 `WaitGroup.Wait()`。这会让主 goroutine 暂停，直到 WaitGroup 中的计数器变为零。通俗地说，它会一直等到所有其他 goroutine 都完成并发出「已完成」信号。

通常你会看到在启动 goroutine 时使用 `WaitGroup.Add(1)`：

```
for i := 0; i < 10; i++ {   
    wg.Add(1)
    go func() {
        defer wg.Done()
        ...
    }()
}
```

两种方式在技术上都没问题，但使用 `wg.Add(1)` 会有一点点性能损失。不过，相比使用 `wg.Add(n)`，它更不容易出错。

*「为什么 `wg.Add(n)` 被认为容易出错？」*

要点在于：如果循环逻辑以后变了，比如有人加了 `continue` 跳过某些迭代，事情就会乱掉：

```
wg.Add(10)
for i := 0; i < 10; i++ {
    if someCondition(i) {
        continue  
    }

    go func() {
        defer wg.Done()
		...
    }()
}
```

这个例子中我们在循环之前用了 `wg.Add(n)`，假定循环一定会精确启动 n 个 goroutine。

但如果这个假设不成立，比如某些迭代被跳过了，你的程序可能卡在那里等那些从未启动的 goroutine。老实说，这类 bug 真的很难排查。

这种情形下 `wg.Add(1)` 更合适。它可能带来一点性能开销，但比人为错误的开销好得多。

使用 `sync.WaitGroup` 时还有一个很常见的错误：

```
for i := 0; i < 10; i++ {
    go func() {
        wg.Add(1)  
        defer wg.Done()
        ...
    }()
}
```

问题在于，`wg.Add(1)` 是在 goroutine **内部**调用的。这可能出问题，因为该 goroutine 有可能在主 goroutine 已经调用了 `wg.Wait()` 之后才开始运行。

那会导致各种时序问题。另外你可能注意到了，上面所有例子都在 `defer` 中使用 `wg.Done()`。它确实应该配合 `defer` 使用，以避免多返回路径或 panic 恢复带来的问题，确保它总会被调用，而不会无限期阻塞调用方。

基础部分差不多就这些。

## sync.WaitGroup 长什么样？

我们先看看 sync.WaitGroup 的源码。你会注意到 `sync.Mutex` 中也有类似的模式。

再说一次，如果你不熟悉 mutex 的工作方式，我强烈建议先读这篇文章：[Go Sync Mutex: Normal & Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)。

```
type WaitGroup struct {
	noCopy noCopy

	state atomic.Uint64 
	sema  uint32
}

type noCopy struct{}

func (*noCopy) Lock()   {}
func (*noCopy) Unlock() {}
```

在 Go 里，把一个 struct 赋给另一个变量就轻松完成了复制。但有些 struct（比如 WaitGroup）真的不该被复制。

复制 WaitGroup 会搞乱事情，因为跟踪 goroutine 及其同步状态的内部状态在两个副本之间会不一致。如果你读过 mutex 那篇，就明白这个意思：想象一下复制 mutex 的内部状态会出什么问题。

WaitGroup 也可能出现同类问题。

### noCopy

WaitGroup 中引入 `noCopy` 结构体是为了帮助防止复制错误——它不是抛错，而是作为一个警告。它由 VictoriaMetrics 的 CTO [Aliaksandr Valialkin](https://x.com/valyala) 贡献，在变更 [#22015](https://go-review.googlesource.com/c/go/+/22015) 中引入。

`noCopy` 结构体实际上不影响程序运行。它充当一个标记，让 `go vet` 之类的工具能检测出 struct 被以不该有的方式复制了。

```
type noCopy struct{}

func (*noCopy) Lock()   {}
func (*noCopy) Unlock() {}
```

它的结构极其简单：

1. 没有字段，因此不占任何有意义的内存空间。
2. 有两个方法 `Lock` 与 `Unlock`，它们什么都不做（no-op）。这两个方法只是为了配合 `go vet` 中的 `-copylocks` 检查器。

当你在代码上运行 `go vet` 时，它会检查是否有带 `noCopy` 字段的 struct（比如 WaitGroup）被以可能引发问题的方式复制了。

它会抛出一个错误提醒你可能有问题。这给你一个提前修复的机会，而不是让问题变成 bug：

```
func main() {
	var a sync.WaitGroup
	b := a

	fmt.Println(a, b)
}

// go vet:
// assignment copies lock value to b: sync.WaitGroup contains sync.noCopy
// call of fmt.Println copies lock value: sync.WaitGroup contains sync.noCopy
// call of fmt.Println copies lock value: sync.WaitGroup contains sync.noCopy
```

这个例子里，`go vet` 会警告 3 处不同的复制点。你可以自己在 [Go Playground](https://go.dev/play/p/8D42-xGo5jy) 上试试。

注意，它纯粹是我们编写与测试代码时的保护措施，程序仍可照常运行。

### 内部状态

`WaitGroup` 的状态存放在一个 `atomic.Uint64` 变量中。如果你读过 mutex 那篇，可能已经猜到了：这个单一值里打包了好几样东西。

sync.WaitGroup 的内部状态

拆解如下：

- Counter（高 32 位）：这部分记录 WaitGroup 正在等待的 goroutine 数量。当你用正值调用 `wg.Add()` 时，它增加该计数器；调用 `wg.Done()` 时，计数器减一。
- Waiter（低 32 位）：记录当前有多少 goroutine 在等待计数器（高 32 位）归零。每次调用 `wg.Wait()` 都会增加这个「waiter」计数。一旦计数器归零，它就释放所有等待中的 goroutine。

最后一个字段是 `sema uint32`，这是由 Go 运行时管理的内部信号量。

当 goroutine 调用 `wg.Wait()` 且计数器不为零时，它增加 waiter 计数，然后通过调用 `runtime_Semacquire(&wg.sema)` 阻塞。这个调用会让 goroutine 睡眠，直到被对应的 `runtime_Semrelease(&wg.sema)` 唤醒。

我们会在另一篇文章里深入这些内容，但现在我想聚焦在对齐问题上。

#### 对齐问题

我知道，聊历史似乎很无聊，特别是当你只想直奔结论时。但相信我，了解过去是理解现在的最佳方式。

我们快速看一下 WaitGroup 在几个 Go 版本中是如何演变的：

不同 Go 版本中的 sync.WaitGroup

我可以告诉你，WaitGroup 的核心（counter、waiter 与 semaphore）在不同 Go 版本中并没有真正改变。但这些元素的组织方式被修改了很多次。

当我们谈**对齐（alignment）**时，指的是数据类型需要存储在特定内存地址上，以便高效访问。

举例来说，在 64 位系统上，像 `uint64` 这样的 64 位值理想上应存放在 8 字节倍数的内存地址上。原因是 CPU 可以一次性取走对齐的数据，而如果数据未对齐，可能需要多次操作才能访问。

对齐问题

在 32 位架构上事情会变得棘手，编译器并不保证 64 位值按 8 字节边界对齐。它们可能只按 4 字节边界对齐。

当我们用 atomic 包对 state 变量做操作时，这就成了问题。`atomic` 包[特别指出](https://pkg.go.dev/sync/atomic@go1.23.0#pkg-note-BUG)：

*「在 ARM、386 与 32 位 MIPS 上，调用者有责任为通过原始 atomic 函数以原子方式访问的 64 位字安排 64 位对齐。」*

因此，如果在这些 32 位架构上我们没有把 state 这个 `uint64` 变量对齐到 8 字节边界，就可能[导致程序崩溃](https://github.com/golang/go/blob/5c472132bf88cc04c85ad5f848d8a2f77f21b228/src/runtime/internal/atomic/asm_386.s#L105)。

那么怎么修？我们看看各版本是如何处理的。

**Go 1.5：state1 [12]byte**

我建议你在读下面代码时先花点时间猜猜这个方案的底层逻辑，然后我们一起过一遍。

```
type WaitGroup struct {
	state1 [12]byte
	sema   uint32
}

func (wg *WaitGroup) state() *uint64 {
	if uintptr(unsafe.Pointer(&wg.state1))%8 == 0 {
		return (*uint64)(unsafe.Pointer(&wg.state1))
	} else {
		return (*uint64)(unsafe.Pointer(&wg.state1[4]))
	}
}
```

WaitGroup 没有直接用一个 uint64 作为 state，而是在数组里留出 12 字节（`state1 [12]byte`）。这看起来比需要的多，但背后有原因。

Go 1.5 中的 WaitGroup

用 12 字节的目的是确保有足够空间找到一个正确对齐的 8 字节段。

struct 的对齐取决于其字段类型，因此根据架构可能是 8 字节或 4 字节。如果 `state1` 的起始地址未对齐，代码可以简单偏移几个字节（这里是 4 字节），在这 12 字节内找到一个对齐的区段。

**Go 1.11：state1 [3]uint32**

用 12 字节有点过头，其中 4 字节基本闲着没用。Go 1.11 的方案是精简：把 state（含 counter 与 waiter）和 sema 合并成 3 个 uint32 字段。

```
type WaitGroup struct {
	noCopy noCopy

	state1 [3]uint32
}

// state returns pointers to the state and sema fields stored within wg.state1.
func (wg *WaitGroup) state() (statep *uint64, semap *uint32) {
	if uintptr(unsafe.Pointer(&wg.state1))%8 == 0 {
		return (*uint64)(unsafe.Pointer(&wg.state1)), &wg.state1[2]
	} else {
		return (*uint64)(unsafe.Pointer(&wg.state1[1])), &wg.state1[0]
	}
}
```

那么现在如何避免 state 对齐问题？答案在 `state()` 方法里，但如果你不熟悉 unsafe 包，可能会觉得有点绕。

由于 `state1` 现在是 uint32 数组，它的起始地址是 4 字节的倍数。

*对数组类型变量来说，它的对齐方式与其元素类型的对齐方式一致。*

如果 `wg.state1` 的地址不是 8 字节对齐，`state()` 方法是这样工作的：

- 第一个元素（`state1[0]`）用于 sema。
- 第二个元素（`state1[1]`）用于跟踪 waiter 计数。
- 第三个元素（`state1[2]`）用于 counter。

Go 1.11 中的 WaitGroup

而如果 `wg.state1` 的地址是 8 字节对齐的，那么 `state1` 中的元素会按上图所示在 state 与 sema 之间重新排布。

**Go 1.18：state1 uint64；state2 uint32**

之前方案的麻烦在于，无论面对 64 位还是 32 位对齐，我们都得在 12 字节数组里腾挪 state 与 sema，对吧？但既然如今大多数系统是 64 位，为更常见的情形做优化就合情合理了。

Go 1.18 的思路很简单：在 64 位系统上我们不需要做任何特殊处理，`state1` 存 state，`state2` 存信号量：

```
type WaitGroup struct {
	noCopy noCopy

	state1 uint64
	state2 uint32
}

// state returns pointers to the state and sema fields stored within wg.state*.
func (wg *WaitGroup) state() (statep *uint64, semap *uint32) {
	if unsafe.Alignof(wg.state1) == 8 || uintptr(unsafe.Pointer(&wg.state1))%8 == 0 {
		// state1 is 64-bit aligned: nothing to do.
		return &wg.state1, &wg.state2
	} else {
		state := (*[3]uint32)(unsafe.Pointer(&wg.state1))
		return (*uint64)(unsafe.Pointer(&state[1])), &state[0]
	}
}
```

不过，在 4 字节对齐的系统上，代码会退回到 Go 1.11 的方案。`state()` 方法把 `state1` 与 `state2` 转换成一个 3 元素 uint32 数组，并重排元素，以保证 `state` 与 `sema` 正确对齐。

Go 1.18 中的 WaitGroup

有意思的是 Go 1.20，他们决定用 `atomic.Uint64` 来管理 state，彻底去掉了对 `state()` 方法的需求。

**Go 1.20：state atomic.Uint64**

Go 1.19 引入了一项关键优化，确保原子操作中使用的 uint64 值即使在 32 位架构上也总是对齐到 8 字节边界。

为此，Russ Cox 引入了一个特殊结构体 `atomic.Uint64`，它基本上就是对 uint64 的封装：

```
type Uint64 struct {
	_ noCopy
	_ align64
	v uint64
}

// align64 may be added to structs that must be 64-bit aligned.
// This struct is recognized by a special case in the compiler
// and will not work if copied to any other package.
type align64 struct{}
```

那 `align64` 到底是什么来头？

当你在 struct 里包含 `align64` 时，它向 Go 编译器发出信号：整个 struct 需要在内存中按 8 字节边界对齐。

*「但 align64 究竟是怎么做到的？」*

嗯，`align64` 只是一个普通的空结构体。它没有任何方法或特殊行为，不像我们前面讲的 `noCopy` 结构体。

但神奇的地方就在这里。

`align64` 字段本身不占空间，但它充当一个「标记」，告诉 Go 编译器以不同方式处理这个 struct。Go 编译器识别 `align64`，并自动用必要的 padding 调整 struct 的内存布局，确保整个 struct 起始于 8 字节边界。

有了它，WaitGroup struct 变得简单多了：

```
type WaitGroup struct {
	noCopy noCopy

	state atomic.Uint64 
	sema  uint32
}
```

得益于 `atomic.Uint64`，state 保证是 8 字节对齐的，所以你不必再担心那些会破坏 64 位变量原子操作的对齐问题。

## sync.WaitGroup 的内部工作机制

我们已经讲过内部结构，以及 32 位架构上 uint64 的对齐问题（尤其在涉及原子操作时）。但还有一个重要问题没解决：

*「为什么不干脆把 counter 与 waiter 拆成两个独立的 uint32 变量？」*

看起来这能简化事情，对吧？

如果我们用 mutex 来管理并发，就不必担心是 32 位还是 64 位系统，也不会有对齐问题。

但这有代价。使用锁（比如 mutex）会带来开销，尤其在操作频繁时。每次加锁解锁都会增加一点延迟，在高频操作下会累积起来。

所以我们改用原子操作安全地修改这个 64 位变量，而不需要加锁解锁 mutex。

现在我们来拆解 WaitGroup 中每个方法的工作方式，并理解 Go 如何利用 state 实现无锁算法。

### wg.Add(delta int)

当我们向 `wg.Add(?)` 方法传入一个值时，它会相应调整 counter。

如果你传入正数 delta，就加到 counter 上。有意思的是，你也可以传负 delta，它会从 counter 中减去。

你可能已经猜到，`wg.Done()` 就是 `wg.Add(-1)` 的简写：

```
// Done decrements the [WaitGroup] counter by one.
func (wg *WaitGroup) Done() {
	wg.Add(-1)
}
```

不过，如果负 delta 导致 counter 降到零以下，程序会 panic。WaitGroup 在更新前不检查 counter，而是先更新再检查。这意味着如果调用 `wg.Add(?)` 后 counter 变成负数，它会保持负值，直到 panic 发生。

所以，如果你捕获了这个 panic 并打算复用 WaitGroup，请务必小心。

*如果你只是想了解概览，可以跳过下面这段代码；但如果你想深挖细节，它就是为你准备的。*

```
func (wg *WaitGroup) Add(delta int) {
    ... // we excludes the race stuffs

    // Add the delta to the counter
	state := wg.state.Add(uint64(delta) << 32)

    // Extract the counter and waiter count from the state
	v := int32(state >> 32)
	w := uint32(state)
	...

	if v < 0 {
		panic("sync: negative WaitGroup counter")
	}
	if w != 0 && delta > 0 && v == int32(delta) {
		panic("sync: WaitGroup misuse: Add called concurrently with Wait")
	}
	if v > 0 || w == 0 {
		return
	}
	if wg.state.Load() != state {
		panic("sync: WaitGroup misuse: Add called concurrently with Wait")
	}

	// Reset waiters count to 0.
	wg.state.Store(0)
	for ; w != 0; w-- {
		runtime_Semrelease(&wg.sema, false, 0)
	}
}
```

注意你可以通过 `wg.state.Add(uint64(delta) << 32)` 原子地增加计数器。

有个可能不那么广为人知的细节：当你用正 delta 表示新任务或新 goroutine 开始时，这**必须发生在调用 `wg.Wait()` 之前**。

所以，如果你要复用 WaitGroup，或者想等一批任务完成后重置、再等下一批，你需要确保所有 `wg.Wait` 调用都已完成，然后再为下一轮任务发起新的 `wg.Add(positive)` 调用。

这样能避免「WaitGroup 当前到底在管哪些任务」的混乱。

另一方面，你可以在任何时刻用负 delta 调用 `wg.Add(?)`，只要它不把计数器推成负数。

### Wait()

关于 `wg.Wait()` 没太多可说的。它基本上就是循环，尝试用 CAS（Compare-And-Swap）原子操作增加 waiter 计数。

```
// Wait blocks until the [WaitGroup] counter is zero.
func (wg *WaitGroup) Wait() {
	... // we excludes the race stuffs

	for {
        // Load the state of the WaitGroup
		state := wg.state.Load()
		v := int32(state >> 32)
		w := uint32(state)
		if v == 0 {
			// Counter is 0, no need to wait.
			...

			return
		}
		// Increment waiters count.
		if wg.state.CompareAndSwap(state, state+1) {
			...

			runtime_Semacquire(&wg.sema)
			if wg.state.Load() != 0 {
				panic("sync: WaitGroup is reused before previous Wait has returned")
			}
			...

			return
		}
	}
}
```

如果 CAS 操作失败，说明另一个 goroutine 修改了状态，也许计数器归零了，或者被增加/减少了。这种情况下 `wg.Wait()` 不能假定一切还和原来一样，所以它重试。

当 CAS 成功，`wg.Wait()` 增加 waiter 计数，然后通过信号量让 goroutine 睡眠。

如果你还记得，在 `wg.Add()` 末尾它会检查两个条件：计数器是否为 0，以及 waiter 计数是否大于 0。如果两者都成立，它就唤醒所有等待中的 goroutine，并把状态重置为 0。

`sync.WaitGroup` 的故事差不多就这些。如果你读到这里，说明你确实喜欢细节，感谢你一路坚持！

```
     wg.state (atomic.Uint64)
     ┌───────────────────────────────┬──────────────────────────┐
     │  高 32 位：counter             │  低 32 位：waiter         │
     │  Add(+) 增加 / Done() 减 1     │  Wait() 增加              │
     └───────────────────────────────┴──────────────────────────┘
                     │ counter 归零且有 waiter
                     ▼
              runtime_Semrelease(&wg.sema) × waiter 次
                     │
                     ▼
              所有阻塞的 Wait() 返回
```

上图把「64 位打包两个计数器」与信号量唤醒的因果关系串在一起：counter 只在 `Add` 里变，waiter 只在 `Wait` 里变，二者的交互点就是末尾那次批量 `Semrelease`。

```
    对齐问题与三代实现对照

    Go 1.5               Go 1.11              Go 1.20
    [12]byte             [3]uint32            atomic.Uint64 + align64
    ┌──┬──┬──┬──┐        ┌──┬──┬──┐           ┌────────────────┐
    │  │  │  │  │        │s0│s1│s2│           │ state (8B 对齐) │
    └──┴──┴──┴──┘        └──┴──┴──┘           ├────────────────┤
    手动偏移 4 字节        按 %8 结果重排         │ sema (4B)      │
    找对齐段               state/sema 位置        └────────────────┘
                          随对齐情况互换          由编译器插入 padding
```

上图对比了三代 WaitGroup 在 32 位架构上保证 8 字节对齐的不同手段：手动偏移 → 手工重排 → 编译器自动 padding。

> 💡 **译注**：`align64` 之所以能生效，依赖的是 Go 编译器里的一处**特殊处理**（下文源码注释里的 "recognized by a special case in the compiler"），而不是语言层面的通用机制。这意味着你自己写一个同名空 struct 并不会获得对齐效果——必须直接使用 `atomic.Uint64`/`atomic.Int64` 这类标准库类型。同理，`noCopy` 也不产生运行时开销，它只是给 `go vet` 的静态信号。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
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
- [waitgroup](https://victoriametrics.com/blog/tags/waitgroup/)

---

## 总结

**关键结论**

- Go 1.11 的方案是精简：把 state（含 counter 与 waiter）和 sema 合并成 3 个 uint32 字段
- 第一个元素（state1[0]）用于 sema
- 第二个元素（state1[1]）用于跟踪 waiter 计数

**行文脉络**

- 什么是 sync.WaitGroup？
- sync.WaitGroup 长什么样？
- sync.WaitGroup 的内部工作机制
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
