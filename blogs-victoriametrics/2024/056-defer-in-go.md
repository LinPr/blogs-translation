# Golang Defer：从基础到陷阱

> 原文标题：Golang Defer: From Basic To Traps
> 原文链接：https://victoriametrics.com/blog/defer-in-go/
> 发布日期：2024-07-26

---


## 核心要点

- 结果是，相比之前需要堆分配 defer 对象的做法，这些站点获得了 30% 的性能提升
- 根据 Open-coded defers 提案，有了这项优化，在 cmd/go 二进制中，该优化适用于 370 个静态 defer 站点中的 363 个
- 如果 if 块内的 defer 语句只被调用一次，且不在循环或其他动态上下文中，它就能受益于 Go 1.13 引入的优化，也就是 defer 对象会被栈分配
- 所以，尽管 a 之后发生了变化，传给 pushAnalytic 的 a 的值在 defer 被调度时就被设为了 10
- 输出实际上还是 10，和之前一样

## 导读

结果是，相比之前需要堆分配 defer 对象的做法，这些站点获得了 30% 的性能提升；根据 Open-coded defers 提案，有了这项优化，在 cmd/go 二进制中，该优化适用于 370 个静态 defer 站点中的 363 个；如果 if 块内的 defer 语句只被调用一次，且不在循环或其他动态上下文中，它就能受益于 Go 1.13 引入的优化，也就是 defer 对象会被栈分配。全文分 8 个小节展开。

---

defer 语句大概是我们在开始学 Go 时最先觉得相当有趣的东西之一，对吧？

Golang Defer：从基础到陷阱

但它还有很多细节会让不少人栽跟头，也有很多我们日常使用时很少触及的有趣方面。

举例来说，defer 语句其实有 3 种类型（截至 Go 1.22，之后可能还会变）：open-coded defer、堆分配（heap-allocated）defer 与栈分配（stack-allocated）defer。每一种都有不同的性能特征与最适合的场景，如果你想优化性能，了解这些很有帮助。

本次讨论中，我们将覆盖从基础到更高级用法的全部内容，并且会稍微——只是一点点——深入一些内部细节。

## 什么是 defer？

在深入之前，先快速看一下 defer。

在 Go 中，`defer` 是一个关键字，用于把函数的执行推迟到外层函数结束时。

```
func main() {
  defer fmt.Println("hello")
  fmt.Println("world")
}

// Output:
// world
// hello
```

在这段代码中，defer 语句安排 `fmt.Println("hello")` 在 `main` 函数的最末尾执行。因此 `fmt.Println("world")` 立即被调用，先打印 “world”。之后，由于我们用了 defer，在 `main` 结束前的最后一步打印 “hello”。

这就像设置一个稍后运行的任务，就在函数退出之前。这对清理动作非常有用，比如关闭数据库连接、释放 mutex 或关闭文件：

```
func doSomething() error {
  f, err := os.Open("phuong-secrets.txt")
  if err != nil {
    return err
  }
  defer f.Close()

  // ...
}
```

上面的代码是展示 defer 如何工作的好例子，但它同时也是使用 defer 的反面教材。我们会在下一节讲到。

*「好，那为什么不把 `f.Close()` 放在最后？」*

有几点好理由：

- 我们把关闭动作放在打开附近，这样更容易跟踪逻辑，也不容易忘记关闭文件。我不想为了确认文件是否关闭而把函数往下滚一遍，那会让我偏离主逻辑。
- 即使发生 panic（运行时错误），被推迟的函数也会在函数返回时被调用。

当 panic 发生时，栈会被展开，被推迟的函数会以特定顺序执行——下一节会讲。

## Defer 是堆叠的

当你在一个函数中使用多个 `defer` 语句时，它们按「栈」顺序执行，也就是说最后被 defer 的函数最先执行。

```
func main() {
  defer fmt.Println(1)
  defer fmt.Println(2)
  defer fmt.Println(3)
}

// Output:
// 3
// 2
// 1
```

每次调用 defer 语句，你都是把该函数加到当前 goroutine 链表的顶部，就像这样：

Goroutine defer chain

而当函数返回时，它会沿着链表遍历，按上图中的顺序逐个执行。

但请记住，它并不会执行 goroutine 链表中所有的 defer，只运行返回的那个函数里的 defer，因为我们的 defer 链表可能包含来自许多不同函数的 defer。

```
func B() {
  defer fmt.Println(1)
  defer fmt.Println(2)
  A()
}

func A() {
  defer fmt.Println(3)
  defer fmt.Println(4)
}
```

所以，只有当前函数（或当前栈帧）中的被推迟函数会被执行。

Stack frame defers

但有一种典型情况会让当前 goroutine 中所有被推迟的函数都被追踪并执行，那就是发生 panic 时。

## Defer、Panic 与 Recover

除了编译期错误，我们还会遇到一堆运行时错误：除以零（仅整型）、越界、解引用 nil 指针等等。这些错误会导致应用 panic。

Panic 是一种停止当前 goroutine 执行、展开栈并执行当前 goroutine 中被推迟函数的方式，它会导致我们的应用崩溃。

要处理意外错误、防止应用崩溃，你可以在被推迟的函数中使用 `recover` 函数，从而重新掌控正在 panic 的 goroutine。

```
func main() {
  defer func() {
    if r := recover(); r != nil {
      fmt.Println("Recovered:", r)
    }
  }()

  panic("This is a panic")
}

// Output:
// Recovered: This is a panic
```

通常人们会在 panic 里放一个 error，并用 `recover(..)` 捕获它，但它可以是任何东西：字符串、int 等等。

在上面的例子中，被推迟函数内部是唯一可以使用 `recover` 的地方。我再解释一下。

这里可以列几个常见错误。我在真实代码里至少见过三处这样的写法。

第一个错误，直接把 recover 当作被推迟函数使用：

```
func main() {
  defer recover()

  panic("This is a panic")
}
```

上面的代码仍会 panic，这是 Go 运行时的设计使然。

`recover` 函数的用途是捕获 panic，但它必须在一个被推迟的函数内部被调用才能正常工作。

在底层，我们对 `recover` 的调用实际上是 `runtime.gorecover`，它会检查 recover 调用是否发生在正确的上下文中——具体来说，是来自 panic 发生时处于活动状态的那个被推迟函数。

*「这是否意味着我们不能在被推迟函数内部的另一个函数里使用 recover，像这样？」*

```
func myRecover() {
  if r := recover(); r != nil {
    fmt.Println("Recovered:", r)
  }
}

func main() {
  defer func() {
    myRecover()
    // ...
  }()

  panic("This is a panic")
}
```

正是如此，上面的代码不会像你预期的那样工作。这是因为 recover 并不是直接被某个被推迟函数调用，而是从嵌套函数中调用。

另一个错误是试图从别的 goroutine 捕获 panic：

```
func main() {
  defer func() {
    if r := recover(); r != nil {
      fmt.Println("Recovered:", r)
    }
  }()

  go panic("This is a panic")

  time.Sleep(1 * time.Second) // Wait for the goroutine to finish
}
```

说得通吧？我们已经知道 defer 链属于特定的 goroutine。如果某个 goroutine 能介入另一个 goroutine 来处理 panic，那会很麻烦，因为每个 goroutine 都有自己的栈。

不幸的是，如果不在那个 goroutine 中处理 panic，这种情况下唯一的出路就是让应用崩溃。

## Defer 的参数（包括 receiver）会被立即求值

我以前踩过这个坑：旧数据被推送到了分析系统，而且很难查出原因。

我的意思是：

```
func pushAnalytic(a int) {
  fmt.Println(a)
}

func main() {
  a := 10
  defer pushAnalytic(a)

  a = 20
}
```

你觉得输出会是什么？是 10，不是 20。

这是因为当你使用 defer 语句时，它会当场获取这些值。这被称为「按值捕获」。所以，尽管 `a` 之后发生了变化，传给 `pushAnalytic` 的 `a` 的值在 defer 被调度时就被设为了 10。

有两种办法可以修复。

第一种是用闭包。这意味着把被推迟的函数调用包在另一个函数里。这样你就按引用捕获变量，而不是像之前那样按值。

```
func main() {
  a := 10
  defer func() {
    pushAnalytic(a)
  }()

  a = 20
}

// Output:
// 20
```

第二种是传变量的内存地址，而不是它的值。

```
func pushAnalytic(a *int) {
  fmt.Println(*a)
}

func main() {
  a := 10
  defer pushAnalytic(&a)

  a = 20
}
```

两种方法都能解决问题，但在 Go 中闭包可能更符合惯用法，尤其是在处理简单的变量捕获时。

*「这很简单，我知道。你居然会栽在这个坑里？」*

说一门语言有陷阱感觉有点奇怪，对吧？但我真正栽进去的陷阱是这个：

```
type Data struct {
  a int
}

func (d Data) pushAnalytic() {
  fmt.Println(d.a)
}

func main() {
  d := Data{a: 10}
  defer d.pushAnalytic()

  d.a = 20
}

// Output: 
// 10
```

输出实际上还是 10，和之前一样。

这是因为 defer 语句也会立即求值它的 receiver，捕获那一刻 `d` 的值。在底层，receiver 就像一个参数，所以 defer 语句相当于这样：

```
defer Data.pushAnalytic(d) // defer d.pushAnalytic()
```

所以同样的规则适用：被推迟函数的参数会被立即求值。

同样，有两种办法修复，但它们与之前简单变量的例子略有不同。

*「用闭包或者指针来解决，对吧？」*

用闭包可以，但仅用指针还不够。即使我们把 `Data{}` 改成 `&Data{}`，也修不好，因为我们仍然把解引用后的值传给了被推迟的函数：

```
d := &Data{}
defer Data.PushAnalytic(*d)
```

我们需要改变把 receiver 传给被推迟函数的方式，从值 receiver 改为指针 receiver。

```
func (d *Data) pushAnalytic() {
  fmt.Println(d.a)
}
```

好，现在它按预期工作了。

总结一下：被推迟函数的参数是在 defer 语句被**执行（或被调度）**时求值的，而不是在被推迟函数被调用时。

## Defer 与错误处理

现在回到之前打开文件并关闭它的例子。我说过，「这是展示 defer 如何工作的好例子，但它同时也是使用 defer 的反面教材」：

```
func doSomething() error {
  f, err := os.Open("phuong-secrets.txt")
  if err != nil {
    return err
  }
  defer f.Close()

  // ...
}
```

问题在于，如果我们用 `defer f.Close()`，就失去了优雅处理错误的机会，因为 `Close` 方法会返回 error，而我们把它忽略了。

*「优雅？你是说把 error 返回给调用方？」*

我说的「优雅」，是指我们可以把 error 返回给调用方，或记录下来以便进一步排查。我们不想失去更好地理解自己代码的机会。

在我们的例子中，如果 `close` 方法返回 error，通常意味着文件描述符未能被正确关闭。原因可能有很多，比如系统调用被中断，或底层 I/O 错误。

对需要高可用与高可靠性的软件来说，这是件大事。

*「但你怎么把 error 返回给调用方呢？」*

要做到这一点，我们不能像平常那样直接 return error，而是借助 defer 与命名返回值来实现。

```
func doSomething() (err error) {
  f, err := os.Open("phuong-secrets.txt")
  if err != nil {
    return err
  }
  defer func() {
    err = errors.Join(err, f.Close())
  }()

  // ...
}
```

所以，尽管我们把 `Close` 方法推迟了，我们仍通过命名返回值把它的错误与原始 error 合并，从而有效地返回它产生的任何错误。`nil` 在 `errors.Join` 中会被丢弃，因此一行完成是安全的。

*注意，这个例子是为了向你展示 defer 如何掩盖错误，而不是专门讨论文件打开与关闭的问题。*

## Defer 的类型：堆分配、栈分配与 open-coded defer

当我们调用 `defer` 时，我们创建了一个名为 `_defer` 的 defer 对象结构体，它保存了关于被推迟调用的所有必要信息。

如前所述，这个对象会被压入 goroutine 的 defer 链。

每次函数退出——无论是正常退出还是因错误退出——编译器都会确保调用 `runtime.deferreturn`。该函数负责展开被推迟调用的链，从 defer 对象中取回存储的信息，然后按正确顺序执行被推迟的函数。

堆分配与栈分配类型的区别在于 defer 对象被分配在哪里。在 Go 1.13 之前，我们只有堆分配的 defer。

3 types of defer

目前（Go 1.22），如果你在循环中使用 defer，它会被堆分配。

```
func main() {
  for i := 0; i < unpredictableNumber; i++ {
    defer fmt.Println(i) // Heap-allocated defer
  }
}
```

这里的堆分配是必要的，因为 defer 对象的数量在运行时才确定。堆能确保程序可以处理任意数量的 defer，无论它们在函数中出现多少次、出现在哪里，都不会撑爆栈。

别慌，堆分配确实被视为不利于性能，但 Go 试图通过复用 defer 对象池来优化。

我们有两个池：逻辑处理器 P 的本地缓存池，用于避免锁竞争；以及由所有 goroutine 共享、从中取用的全局缓存池——取出后再把 defer 对象放进处理器 P 的本地池。

*「那 Go 1.22 里 `if` 语句中的 defer 呢？它也是不可预测的。」*

好眼力，把 defer 放在 `if` 语句里确实可能是不可预测的。

从 Go 1.13 起，defer 可以栈分配，这意味着我们在栈上构造 `_defer` 对象，然后把它压入 goroutine 的 defer 链。

如果 `if` 块内的 defer 语句只被调用一次，且不在循环或其他动态上下文中，它就能受益于 Go 1.13 引入的优化，也就是 defer 对象会被栈分配。

```
func testDefer(a int) {
	if a == unpredictableNumber {
		defer println("Defer in if") // stack-allocated defer
	}
	if a == unpredictableNumber+1 {
		defer println("Defer in if") // stack-allocated defer
	}

  for range a {
    defer println("Defer in for") // heap-allocated defer
  }
}
```

上面的代码片段在 Go 1.23 中依然成立。

根据 [Open-coded defers 提案](https://github.com/golang/proposal/blob/master/design/34481-opencoded-defers.md)，有了这项优化，在 `cmd/go` 二进制中，该优化适用于 370 个静态 defer 站点中的 363 个。结果是，相比之前需要堆分配 defer 对象的做法，这些站点获得了 30% 的性能提升。

既然这么好，那我们为什么还需要叫「open-coded defer」的东西？

如果我们就直接把 defer 放到函数末尾呢？直接调用的性能远好于另外两种。截至 Go 1.13，大多数 defer 操作耗时约 35ns（相比 Go 1.12 的约 50ns 有所下降）。作为对比，直接调用耗时约 6ns。

你估计已经猜到了。

Go 会在汇编代码中把我们的 defer 调用直接内联到函数末尾，以及每个 return 语句之前，但这种类型要适用有一些限制。

还记得上面的例子吗？我把它再放一遍，方便讨论：

```
func testDefer(a int) {
	if a == unpredictableNumber {
		defer println("Defer in if") // stack-allocated defer
	}
	if a == unpredictableNumber+1 {
		defer println("Defer in if") // stack-allocated defer
	}

  for range a {
    defer println("Defer in for") // heap-allocated defer
  }
}
```

如果一个函数中至少有一个堆分配的 defer，那么该函数中任何 defer 都**不会**被内联或 open-code。

也就是说，要优化上面的函数，我们应该移除堆分配的 defer，或把它挪到别处。

```
func testDefer(a int) {
	if a == unpredictableNumber {
		defer println("Defer in if") // open-coded defer
	}
	if a == unpredictableNumber+1 {
		defer println("Defer in if") // open-coded defer
	}
}
```

另一件要记住的事：函数中 defer 数量与 return 语句数量的乘积需要小于等于 15，才能落入这一类。

这是因为我们要把 defer 放到每个 return 语句之前，对吧？如果退出路径太多，我们的二进制代码会变得相当臃肿。

另外，经过一番交流，著名 Golang 贡献者 [Cuong Le Manh](https://github.com/cuonglm) 补充了一条有趣的规则：「*如果 defer 语句数量超过 8，open-coded defer 就不会被应用。*」

原来在底层，open-coded defer 是由一个只有 8 位的 bitmask 管理的。open-coded defer 的目的是优化小函数，所以这个限制说得通。

今天的讨论到这里就够长了。

下图汇总了三种 defer 的判定路径：

```
                    编译期扫描函数中的 defer
                              │
                              ▼
               ┌──────────────────────────────┐
               │ 是否存在堆分配的 defer？        │──是──┐
               │（循环 / 动态次数 / defer>8）    │      │
               └──────────────┬───────────────┘      │
                              │ 否                   │
                              ▼                      ▼
               ┌──────────────────────────────┐  ┌─────────────────────┐
               │ defers × returns <= 15 ?      │  │ 全部走堆分配          │
               │ defer 数 <= 8 ?               │  │ _defer 来自对象池     │
               └──────────────┬───────────────┘  │ 由 deferreturn 展开   │
                    是 │            │ 否          └─────────────────────┘
                       ▼            ▼
        ┌───────────────────┐  ┌──────────────────┐
        │ open-coded defer  │  │ stack-allocated  │
        │ 内联到每个 return  │  │ _defer 在栈上     │
        │ 约 6ns 级别        │  │ 约 35ns 级别      │
        └───────────────────┘  └──────────────────┘
```

> 💡 **译注**：`recover` 只能在「直接被 defer 的那个函数」里生效，是因为编译器会把 `recover()` 编译成对 `runtime.gorecover` 的调用，而后者会读取当前 goroutine 的 `_panic` 结构并检查 `deferreturn` 标记的上下文。多包一层普通函数（`myRecover()`）时，调用栈上已不再有「正在被 defer 展开」的标记，`gorecover` 就直接返回 `nil`。同理，panic 与 defer 链都绑定在单个 goroutine 上，跨 goroutine 无法 recover。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Sync Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Inside Go's Unique Package: String Interning Simplified](https://victoriametrics.com/blog/go-unique-package-intern-string/)
- [Vendoring, or go mod vendor: What Is It?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [defer](https://victoriametrics.com/blog/tags/defer/)
- [recover](https://victoriametrics.com/blog/tags/recover/)

---

## 总结

**关键结论**

- 结果是，相比之前需要堆分配 defer 对象的做法，这些站点获得了 30% 的性能提升
- 根据 Open-coded defers 提案，有了这项优化，在 cmd/go 二进制中，该优化适用于 370 个静态 defer 站点中的 363 个
- 如果 if 块内的 defer 语句只被调用一次，且不在循环或其他动态上下文中，它就能受益于 Go 1.13 引入的优化，也就是 defer 对象会被栈分配

**行文脉络**

- 什么是 defer？
- Defer 是堆叠的
- Defer、Panic 与 Recover
- Defer 的参数（包括 receiver）会被立即求值
- Defer 与错误处理
- Defer 的类型：堆分配、栈分配与 open-coded defer
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
