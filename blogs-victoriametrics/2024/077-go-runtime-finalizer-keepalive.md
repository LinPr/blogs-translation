# Go Runtime 的 Finalizer 与 KeepAlive

> 原文标题：Go Runtime Finalizer and Keep Alive
> 原文链接：https://victoriametrics.com/blog/go-runtime-finalizer-keepalive/
> 发布日期：2024-11-08

---


## 核心要点

- 要符合「微型对象」，大小必须小于 16 KB，且不能包含或关联任何指针
- 1. 打开文件时，我们设置一个 finalizer，在 f 不再被需要时关闭文件描述符
- 可以在这里试一下：<https://go.dev/play/p/9EkDLsj-tse
- FourBytes（4 字节）被视为微型对象（tiny object），Go 会把多个微型对象打包进一个块
- 1. 第一轮 GC 中，对象被标记为可达，并执行它的 finalizer

## 导读

要符合「微型对象」，大小必须小于 16 KB，且不能包含或关联任何指针；1. 打开文件时，我们设置一个 finalizer，在 f 不再被需要时关闭文件描述符；可以在这里试一下：<https://go.dev/play/p/9EkDLsj-tse。全文分 4 个小节展开。

---

## 1. Finalizer

有意思的是，Go 的 runtime 包里有个 API 叫 `runtime.SetFinalizer`。这个小特性让你为某个对象设置「finalizer」（终结器）。

所谓 finalizer，本质上是绑在对象上的一个函数，一旦垃圾回收器认定该对象不再需要，这个函数就会运行。

```
type FourInts struct {
	A int; B int; C int; D int
}

func final() {
	a := &FourInts{}
	runtime.SetFinalizer(a, func(a *FourInts) {
        fmt.Println("finalizer of FourInts called")
    })
}

func main() {
	final()
	runtime.GC()
	time.Sleep(time.Millisecond)
}

// Output: finalizer of FourInts called
```

这段代码里我拿了一个指向 `FourInts` 实例的指针，然后为它设置 finalizer。于是垃圾回收器运行时，一旦该对象不再被需要，就会调用这个 finalizer——在这个例子中就是打印一条消息。

挺酷的吧？

需要注意的是，这个写法下我们的实例 `a` 会分配在堆上。

Go 的垃圾回收器最终会触发 finalizer，但不会恰好在对象不再被使用的瞬间发生。finalizer 会运行，但时间点没有具体保证。它是**不可预测的**，意味着你不能依赖它做任何需要即时生效的动作。

由于 Go 的垃圾回收器在幕后运行，finalizer 的时机完全取决于 GC 周期。这种不可预测性让 finalizer 带上某种「魔法」气质——而嗯，我们 Gophers 一般不太喜欢魔法。Go 并不真的鼓励像其他语言那样把 finalizer 当析构函数用，主要因为这样依赖它会在 GC 没按你希望的时间发生时导致内存泄漏。

来个简短例子说明 finalizer 有多不可预测：

```
type FourBytes struct {
	A byte; B byte; C byte; D byte
}

func final() {
	a := &FourBytes{}
	runtime.SetFinalizer(a, func(a *FourBytes) {
        fmt.Println("finalizer of FourBytes called")
    })
}

func main() {
	final()
	runtime.GC()
	time.Sleep(time.Millisecond)
}
```

可以在这里试一下：<https://go.dev/play/p/9EkDLsj-tse>

令人意外的是，什么也没打印。而我们所做的只是把 `FourInts` 换成字段为 `byte` 的 `FourBytes`。那这是怎么回事？

实际上，上面这段代码有点不稳定——它可能打印 finalizer 消息，也可能完全安静。从四个 int 变成四个 byte 缩小了对象，而这又改变了 Go runtime 分配器处理它的方式。

`FourBytes`（4 字节）被视为**微型对象**（tiny object），Go 会把多个微型对象打包进一个块。

块中的微型对象

这种打包有个奇怪的副作用：只要该批次中还有任何一个对象在使用，这一批里任何一个对象的 finalizer 都可能永不被运行。基本上，只要批里至少有一个对象还在，Go 就把整批视为「使用中」。

要符合「微型对象」，大小必须小于 16 KB，且不能包含或关联任何指针。

*「那我们该干脆避开 finalizer 吗？」*

老实说，如果你发现自己需要 finalizer，那很可能说明设计上有问题。但话说回来，当它确实是合适的工具时，用它本身没什么错。

这里确实有一种套路，尤其对写库的人来说。避免 finalizer「魔法」的好办法，是提供一个显式函数，并在 finalizer 里放一个兜底计划：

- 创建类似 `Close`、`Release`、`Dispose` 的方法（随你偏好），让用户能通过程序释放资源，掌握控制权，而不是把事情交给垃圾回收器。
- 然后把 finalizer 作为兜底，确保用户失误时资源仍被释放，也许再加一条警告日志，指向具体的文件与行号，帮助排查资源泄漏。

简而言之，finalizer 应该是安全网，而不是显式清理的替代品。这个套路在 [Go I/O Closer, Seeker, WriterTo, and ReaderFrom](https://victoriametrics.com/blog/go-io-closer-seeker-readfrom-writeto/) 一文里讨论过，我当时提到了 `os.File`。

我们稍微后退一步：

当你创建 `os.File` 时，Go 实际上会设置一个 finalizer，在它不再被需要时自动 `close()` 文件描述符：

```
func newFile(fd int, name string, kind newFileKind, nonBlocking bool) *File {
	f := &File{&file{
		pfd: poll.FD{
			Sysfd:         fd,
			IsStream:      true,
			ZeroReadIsEOF: true,
		},
		name:        name,
		stdoutOrErr: fd == 1 || fd == 2,
	}}
	...

	runtime.SetFinalizer(f.file, (*file).close)
	return f
}
```

现在，如果你显式调用 `Close()`，它走同样的步骤，最终调用 `close()`，然后清除 finalizer：

```
func (file *file) close() error {
	...

	// no need for a finalizer anymore
	runtime.SetFinalizer(file, nil)
	return err
}
```

这里有个警告：程序结束时，Go 不会专门为了运行 finalizer 而触发一次 GC 周期。所以如果你的程序在 GC 再次启动之前就结束了，任何待运行的 finalizer 都不会执行。

从这个套路可以看出，Go 同一时间只允许每个对象有一个 finalizer。如果你再添加一个，它会直接替换掉第一个；而把 finalizer 设为 `nil` 就能移除它。

*「finalizer 一旦运行，对象从技术上就不该再被使用，但如果我们偏要这么做呢？」*

这就进入了「对象复活」（object resurrection）这片有趣又棘手的领域——这也是 finalizer 常被劝阻使用的原因之一。

对象复活指：垃圾回收器（GC）已标记为不可达的对象，因某种原因获得了新引用，从而回到可达池中、阻止了它的清理。这在支持 finalizer 的语言里都可能发生，包括 Go。

底层上，Go 的 GC 发现一个带 finalizer 的不可达对象时，会调用该 finalizer，但不会立刻释放该对象。在 finalizer 内部你仍能访问这个对象；如果 finalizer 为它创建了新引用——也许把它赋给了一个全局变量或其他存活的结构——对象就重新变得可达。

为了防止问题，Go 把真正的内存清理推迟到下一个 GC 周期：

1. 第一轮 GC 中，对象被标记为可达，并执行它的 finalizer。也就是说，无论 finalizer 里有没有创建引用，该对象在这一轮都被标记为可达。
2. 第二轮 GC 中，如果对象不可达，它最终才被清掉。

正是这套机制让 finalizer 算不上初学者友好——你确实需要一些 Go 经验才能安全使用。否则很容易让程序崩溃：

```
type FourInt struct {
	A int
	B *int
	C int
	D int
}

func final() {
	a := &FourInt{}
	runtime.SetFinalizer(&a.B, func(b **int) {
		fmt.Println("finalizer of FourInt.B called")
	})
}

func main() {
	final()
	runtime.GC()
	time.Sleep(time.Millisecond)
}

// fatal error: runtime.SetFinalizer: pointer not at beginning of allocated block
```

我调整了这个 struct，让 `B` 成为 `int` 的指针，并把 finalizer 设在 `a.B` 上而不是 `a` 上。

结果程序以致命错误崩溃，而且无法恢复。

这引出 `runtime.SetFinalizer` 的另一个要求：finalizer 必须挂在内存块的第一个字（也就是开头）上。这里 `a.B` 不是块的起点，只是它的一部分。

内存中的 FourInt 结构

这意味着，如果你为 `FourInt.A` 设 finalizer，而 `FourInt.A` 恰好是个指针，那就完全没问题，因为 `FourInt.A` 与 `FourInt` 共享同一个起始地址。

我们把 `B` 换回 `int` 再试着为它设 finalizer，看看会发生什么：

```
type FourInt struct {
	A int
	B int
	C int
	D int
}

func final() {
	a := &FourInt{}
	runtime.SetFinalizer(&a.B, func(b *int) {
		fmt.Println("finalizer of FourInt.B called")
	})
}

func main() {
	final()
	runtime.GC()
	time.Sleep(time.Millisecond)
}

// Output: finalizer of FourInt.B called
```

程序这次不崩了，finalizer 也如期被调用。

但等等，我刚不是说 `SetFinalizer` 在对象不在内存块开头时会崩溃吗？

事实证明，微型对象是这个规则的例外。这里 `FourInt.B` 不是指针，且 8 字节低于 16 字节阈值，因此算作微型对象。

所以归根结底，finalizer 作为兜底层很好用，但它的不可预测性与反直觉行为使它不适合日常使用。事实上已经有一个被接受的提案，要[用新的 AddCleanup API 取代 finalizer](https://github.com/golang/go/issues/67535)——我们后面肯定会讲到。

## 2. KeepAlive

Go runtime 包里另一个值得讨论的 API 是 `runtime.KeepAlive`。名字说明了一切——它让对象保持存活，以免被垃圾回收器回收。但你可能需要它的原因并不那么显然。

我们回到 `File` 的例子，这次我们模拟它，而不是直接用 `os.File`：

```
type File struct {
	fd int

	_ [2]int
}

func OpenFile() *File {
	f := &File{fd: rand.Int() % 100}
	runtime.SetFinalizer(f, func(b *File) {
		fmt.Println("Closing file with fd", b.fd)
	})
	return f
}

func doingSomethingWithFile(fd int) {
	runtime.GC()
	fmt.Printf("Doing something with file with fd %d\n", fd)
}

func main() {
	f := OpenFile()
	doingSomethingWithFile(f.fd)
}

// Output:
// Closing file with fd 25
// Doing something with file with fd 25
```

在这里试一试：<https://go.dev/play/p/rVprMIlx2qb>

对不熟悉文件处理的人，这里简单说明：应用打开文件时，操作系统会给它一个文件描述符（`fd`）。这个数字就像文件的把手，让你的应用可以对文件执行操作（读、写、关闭），而不用直接管理文件本身。

回到这个例子，它是这样演进的：

1. 打开文件时，我们设置一个 finalizer，在 `f` 不再被需要时关闭文件描述符。到这会儿，这个套路你应该很熟了。
2. 调用 `doingSomethingWithFile` 时，垃圾回收器运行，回收了我们刚打开的文件 `f`。
3. finalizer 运行并关闭文件描述符，打印：*"Closing file with fd 25"*。
4. 最后，我们还在试图用这个文件描述符，但它已经被关了。于是我们打印：*"Doing something with file with fd 25"*。

基本上，finalizer 跑得太早了——在 `doingSomethingWithFile` 还指望这个文件打开着的时候，它就把 `fd` 对应的文件关了。

*「为什么会这样？`main` 里还在用 `f`，怎么会被回收？」*

对我们来说很清楚：`f` 在 `main` 里还在用，所以不该在 `doingSomethingWithFile` 期间被回收。但编译器看法不同。

我们把 `f.fd` 传给 `doingSomethingWithFile` 之后，编译器就认为 `f` 不再被使用，允许垃圾回收器把它当作可回收对象。GC 照做，finalizer 就被触发了。

你大概已经猜到修复办法：只需让 `f` 一直留到 `doingSomethingWithFile` 用完它。

```
func main() {
	f := OpenFile()
	doingSomethingWithFile(f.fd)
	runtime.KeepAlive(f)
}
```

在这里试一试：<https://go.dev/play/p/yCChTvjP3pl>

在 `main` 末尾加上 `runtime.KeepAlive(f)`，就确保 `f` 一直到那一行都保持「存活」，防止过早终结。

`runtime.KeepAlive` 并不难理解——它只是创建对对象的一个引用，通过确保代码中仍存在显式引用来让它保持「存活」。这个函数由 runtime 支撑，专门用来避免内联、删除无用代码之类的优化。

根据 Go 文档，`runtime.KeepAlive` 主要用于避免 finalizer 过早运行的情况。

恭喜你读到这里！现在你对 Go 内部了解更多了——有趣的是，一门语言你钻得越深，它反而显得越陌生。

```
   finalizer 的 GC 两轮生命周期

   第 1 轮 GC
   ┌────────────────────────────────────────────────┐
   │ 对象不可达                                       │
   │   │                                             │
   │   ├─ 无 finalizer ──▶ 立刻回收                  │
   │   └─ 有 finalizer ──▶ 标记「可达」+ 调用 f()    │
   │                         │                       │
   │                         ├─ f() 中未取到引用 ──┐ │
   │                         └─ f() 中存入全局变量 ─┼─┐
   └───────────────────────────────────────────────┼─┼┘
                                                   │ │
   第 2 轮 GC                                      │ │
   ┌───────────────────────────────────────────────▼─┼┐
   │ 不可达 → 真正释放内存                            │
   │                                                 │
   │ 复活（resurrect）→ 继续存活 ◀────────────────────┘
   └──────────────────────────────────────────────────┘
```

上图解释「为什么 finalizer 里还能访问对象」：GC 在第一轮特意把它标成可达，第二轮才真正决定去留。

```
   KeepAlive 解决的时间窗口

   main:  f := OpenFile()      doingSomethingWithFile(f.fd)      return
             │                          │
             │  f 最后一次被使用 ───────▶│ 编译器认为 f 已死
             │                          │ GC 可回收 f
             │                          │ finalizer: close(fd)
             │                          │
             │                          ▼
             │                  仍在用 fd，但已被关闭 ✗
             │
             └─ 加 runtime.KeepAlive(f) ─────────────────▶ 引用延伸到此处
                                                          ✓ fd 保持有效
```

上图把 `KeepAlive` 的作用可视化：它并不「延长对象使用」的语义，而是把最后一处引用人为挪到函数结尾，堵住那段编译器认为「已死」的窗口。

> 💡 **译注**：`runtime.SetFinalizer` 要求指针位于分配块起始处，而 `<16KB` 且不含指针的「tiny object」会被 runtime 打包进同一个 span——所以对小对象设 finalizer 既不崩也不可靠。另外程序退出时不会为 finalizer 额外跑 GC，`KeepAlive` 也无法阻止进程终止时的资源遗漏，这也是 `os.File` 要同时提供显式 `Close()` 的原因。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [Golang Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring, or go mod vendor: What is it?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [runtime](https://victoriametrics.com/blog/tags/runtime/)

---

## 总结

**关键结论**

- 要符合「微型对象」，大小必须小于 16 KB，且不能包含或关联任何指针
- 1. 打开文件时，我们设置一个 finalizer，在 f 不再被需要时关闭文件描述符
- 可以在这里试一下：<https://go.dev/play/p/9EkDLsj-tse

**行文脉络**

- 1. Finalizer
- 2. KeepAlive
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
