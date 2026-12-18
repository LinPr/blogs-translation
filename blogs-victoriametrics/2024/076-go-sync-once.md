# Go sync.Once 很简单……真的吗？

> 原文标题：Go sync.Once is Simple... Does It Really?
> 原文链接：https://victoriametrics.com/blog/go-sync-once/
> 发布日期：2024-11-01

---


## 核心要点

- 虽然从我们的角度看它现在有 2 个函数调用，但实际并非如此
- 从 Go 1.21 起，我们有了 OnceFunc、OnceValue 与 OnceValues
- 在许多 CPU 架构（如 x86-64）上，访问 struct 的第一个字段更快，因为它位于内存块的基地址
- 然后如果 done 还是 0（表示函数还没跑过），就把 done 设为 1 并运行 f()
- 这其实就是 Rob Pike 在 2010 年写的 sync.Once 最初版本

## 导读

虽然从我们的角度看它现在有 2 个函数调用，但实际并非如此；从 Go 1.21 起，我们有了 OnceFunc、OnceValue 与 OnceValues；在许多 CPU 架构（如 x86-64）上，访问 struct 的第一个字段更快，因为它位于内存块的基地址。全文分 4 个小节展开。

---

本文是我们关于 Go 并发处理系列的一部分，先快速回顾已经讲过的话题：

- [Go sync.Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go sync.WaitGroup and The Alignment Problem](https://victoriametrics.com/blog/go-sync-waitgroup/)
- [Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)
- [Go sync.Cond, the Most Overlooked Sync Mechanism](https://victoriametrics.com/blog/go-sync-cond/)
- [Go sync.Map: The Right Tool for the Right Job](https://victoriametrics.com/blog/go-sync-map/)
- [Understanding Go's sync.Map from API to Hash Trie](https://victoriametrics.com/blog/go-sync-map-hash-trie/)
- Go sync.Once is Simple… Does It Really?（就是本文）
- [Go Singleflight Melts in Your Code, Not in Your DB](https://victoriametrics.com/blog/go-singleflight/)

`sync.Once` 大概是最好用的同步原语，但它内部的东西比你想象的多。

这是个好机会：通过同时摆弄原子操作与 mutex 来理解它如何工作。

本文将拆解 `sync.Once` 是什么、该怎么正确使用，以及——也许最重要的一点——它内部究竟怎么运转。我们还会看看它的几个近亲：`OnceFunc`、`OnceValue[T]` 与 `OnceValues[T, K]`。

## 什么是 sync.Once？

当你需要某个函数只运行一次，无论它被调用多少次、有多少 goroutine 同时打上来，`sync.Once` 正是你要找的东西。

它非常适合初始化单例资源——这类事在应用生命周期里只该发生一次，比如建立数据库连接池、初始化 logger，或者配置指标系统等等。

```
var once sync.Once
var conf Config

func GetConfig() Config {
    once.Do(func() {
        conf = fetchConfig()
    })
    return conf
}
```

如果 `GetConfig()` 被调用多次，`fetchConfig()` 只会执行一次。

`sync.Once` 真正的好处是它把某些操作延迟到首次需要时才做（lazy-loading），这能提升运行时性能、减少初始内存占用。比如某张大查找表只在第一次被访问时创建，那么创建它所需的内存与处理时间就一直省到那一刻。

大多数情况下，用它来初始化（外部）资源比用 `init()` 更好。

有一点很重要，必须记住：一旦你用某个 `sync.Once` 对象运行过函数，就这样了——你不能复用它。它做完就做完了。

`sync.Once` 用 `Do(f)` 成功运行函数之后，会在内部用 `done` 标志把自己标记为「完成」，从那之后，任何进一步的 `Do(f)` 调用都不会再运行函数，哪怕传的是不同的函数。

```
var once sync.Once

func main() {
    once.Do(func() {
        fmt.Println("This will be printed once")
    })

    once.Do(func() {
        fmt.Println("This will not be printed")
    })
}

// Output:
// This will be printed once
```

也没有内置方式重置 `sync.Once`。它完成使命后就彻底退休了。

这里有个有意思的转折。如果你传给 `Once.Do` 的函数在运行中 panic 了，`sync.Once` 仍然把这当成「任务达成」。也就是说后续 `Do(f)` 调用不会再运行函数。这挺棘手，尤其当你试图捕获 panic 之后再处理错误时——没有重试。

另外，如果你需要处理 `f` 可能产生的错误，写起来会有点别扭：

```
var once sync.Once
var config Config

func GetConfig() (Config, error) {
    var err error
    once.Do(func() {
        config, err = fetchConfig() 
    })
    return config, err
}
```

这能用，但只对第一次调用有效。

问题在于，如果 `fetchConfig()` 失败，只有第一次调用能收到错误。后续调用——第二次、第三次等等——都不会返回那个错误（[venicedreamway](https://www.reddit.com/user/venicedreamway/) 指出了这点）。要让各次调用行为一致，得把 `err` 提到包级作用域，像这样：

```
var once sync.Once
var config Config
var err error

func GetConfig() (Config, error) {
    var err error
    once.Do(func() {
        config, err = fetchConfig() 
    })
    return config, err
}
```

不过好消息是！从 Go 1.21 起，我们有了 `OnceFunc`、`OnceValue` 与 `OnceValues`。

它们基本上是 `sync.Once` 上的便利包装，让事情更顺，同时不牺牲性能。`OnceFunc` 很直接：它接收你的函数 `f`，把它包进另一个函数，你可以随便调用这个包装函数，但 `f` 本身只运行一次：

```
var wrapper = sync.OnceFunc(printOnce)

func printOnce() {
  fmt.Println("This will be printed once")
}

func main() {
  wrapper()
  wrapper()
}

// Output:
// This will be printed once
```

即使你调用 `wrapper()` 很多次，`printOnce()` 也只在第一次调用时运行。

那么，如果 `f()` 在首次执行时 panic 呢？之后每次调用 `wrapper()` 都会以同样的错误 panic。它像把失败状态锁定了，这样当某些关键东西没正确初始化时，你的应用不会装作没事继续跑。

但这并没真正优雅地解决捕获错误的问题。

我们继续看更有用的东西：`OnceValue` 与 `OnceValues`。它们酷的地方在于记住 `f` 首次执行的结果，后续调用直接返回缓存结果。

```
var getConfigOnce = sync.OnceValue(func() Config {
	fmt.Println("Loading config...")
	return fetchConfig() // Pretend this is expensive
})

func main() {
	config1 := getConfigOnce() // Loading config...
	config2 := getConfigOnce() // No print, just returns the cached config
  ...
}

// Output:
// Loading config...
```

第一次调用 `getConfigOnce()` 之后，它就直接给你同样的结果，不再重新运行 `fetchConfig()`。除了自带 lazy loading，你在这里也不用操心闭包。

那错误呢？取东西通常涉及错误处理。

这就是 `sync.OnceValues` 登场的地方。它工作方式像 `OnceValue`，但允许你返回多个值，包括错误。于是你可以同时缓存结果与首次运行时出现的错误。

```
var config Config

var getConfigOnce = sync.OnceValues(fetchConfig)

func main() {
  var err error

  config, err = getConfigOnce()
  if err != nil {
    log.Fatalf("Failed to fetch config: %v", err)
  }
  ...
}
```

现在 `getConfigOnce()` 行为就像一个普通函数——它仍然并发安全，缓存结果，并且只在首次付出运行函数的代价。之后每次调用都很便宜。

*「那么，如果发生了错误，它也会被缓存？」*

不幸的是，会。无论是 panic 还是 error，结果与失败状态都会被缓存。所以调用方代码需要意识到它可能面对的是缓存的错误或失败状态。如果你需要重试，就得从 `sync.OnceValues` 创建一个新实例来重新执行初始化。

另外，示例里我们把 error 作为第二个返回值，是为了贴合我们习惯的典型函数签名；但说实话，第二个返回值可以是任何你需要的东西。

## 它是怎么实现的？

如果你对 Go 的原子操作或同步技巧不熟，`sync.Once` 是个很好的起点，因为它是最简单的同步原语之一。

相比 `sync.Mutex` 这类 [Go 里最棘手的同步工具](https://victoriametrics.com/blog/go-sync-mutex/)，它确实简单得多。所以我们退一步，想想 `sync.Once` 究竟是怎么实现的。

`sync.Once` 的基本结构：

```
type Once struct {
	done atomic.Uint32
	m    Mutex
}
```

你首先注意到的是 `done` 字段，它使用原子操作。

有个有趣的细节：`done` 被放在 struct 最顶部是有原因的。在许多 CPU 架构（如 x86-64）上，访问 struct 的第一个字段更快，因为它位于内存块的基地址。这个小优化让 CPU 能更直接地加载第一个字段，而不用计算内存偏移。

另外，放在顶部还有助于内联优化，我们稍后会讲到。

那么，实现 `sync.Once` 让函数只运行一次，你第一个想到什么？用 mutex，对吧？

```
func (o *Once) Do(f func()) {
	o.m.Lock()
	defer o.m.Unlock()

	if o.done.Load() == 0 {
		o.done.Store(1)
		f()
	}
}
```

简单，能完成任务。思路是 mutex（`o.m.Lock()`）一次只让一个 goroutine 进入临界区。然后如果 `done` 还是 0（表示函数还没跑过），就把 `done` 设为 1 并运行 `f()`。

这其实就是 Rob Pike 在 2010 年写的 `sync.Once` 最初版本。

刚看的这个版本能用，但不是性能最好的。即使在首次调用之后，每次 `Do(f)` 调用仍然要抢锁，意味着 goroutine 之间互相等待。我们完全可以做得更好——如果任务已完成，就快速退出。

```
func (o *Once) Do(f func()) {
  if atomic.LoadUint32(&o.done) == 1 {
    return
  }

  // slow path
  o.m.Lock()
  defer o.m.Unlock()

  if o.done.Load() == 0 {
    o.done.Store(1)
    f()
  }
}
```

这给了我们一条**快路径**：`done` 标志已设置时，完全跳过锁、立刻返回。又快又干脆。但如果标志没设，就落到**慢路径**：锁 mutex、重查 `done`，然后运行函数。

拿到锁之后必须重查 `done`，因为在检查标志与实际锁住 mutex 之间有个小窗口，另一个 goroutine 可能已经跑了 `f()` 并设置标志。另外注意我们是在调用 `f()` **之前**设置 `done` 标志，思路是即便 `f()` panic 了，也标记为「成功」，防止它再跑一次。

但这一步恰恰是个错误。

设想这个场景：我们把 `done` 设为 1，但 `f()` 还没跑完——也许它卡在某个耗时的网络调用上。

带竞态条件的 sync.Once

这时第二个 goroutine 来了，检查标志，看到已设置，就误以为「太好了，资源已就绪！」但实际上它还在取。结果呢？空指针解引用加 panic！资源还没准备好，系统却过早使用了它。

我们可以用 `defer` 修复：

```
func (o *Once) Do(f func()) {
  if o.done.Load() == 1 {
    return
  }

  // slow path
  o.m.Lock()
  defer o.m.Unlock()

  if o.done.Load() == 0 {
    defer o.done.Store(1)
    f()
  }
}
```

你可能会想：「行，这下看起来挺扎实了。」但它仍不完美。

思路是 Go 支持一种叫内联优化（inlining optimization）的东西。

如果一个函数足够简单，Go 编译器会把它「内联」，也就是把函数代码直接贴到调用处，从而更快。但我们的 `Do()` 函数对编译器来说仍太复杂——它有多条分支、一个 defer、还有函数调用。

为了帮编译器对内联做更好的决策，我们可以把慢路径逻辑挪到另一个函数：

```
func (o *Once) Do(f func()) {
	if o.done.Load() == 0 {
		o.doSlow(f)
	}
}

func (o *Once) doSlow(f func()) {
	o.m.Lock()
	defer o.m.Unlock()
  
	if o.done.Load() == 0 {
		defer o.done.Store(1)
		f()
	}
}
```

这让 `once.Do()` 简单得多，编译器可以内联它。

虽然从我们的角度看它现在有 2 个函数调用，但实际并非如此。`o.done.Load()` 是一个原子操作，Go 编译器以特殊方式处理它（编译器 intrinsic），所以不计入函数调用的复杂度。

*「那为什么不干脆把 `doSlow()` 也内联？」*

原因是首次调用 `Do(f)` 之后，常见场景是快路径——只是检查函数是否已经运行过。

在真实应用中，`f()` 运行一次之后（那是慢路径），通常还会有很多次 `once.Do(f)` 调用，它们只需要快速检查 `done` 标志，不加锁、不重跑函数。

这就是我们为什么要针对快路径优化：只检查是否已完成，然后立刻返回。还记得我们讲过的 `done` 字段为什么放在 `Once` struct 最前面吗？正是因为这样能让快路径更快，访问更容易。

现在我们有了 `sync.Once` 的完美版本，但最后留个小测验。Go 团队还提到过一个用 compare-and-swap（CAS）操作的实现版本，它能让我们的 `Do()` 简单得多：

```
func (o *Once) Do(f func()) {
	if o.done.CompareAndSwap(0, 1) {
		f()
	}
}
```

思路是：哪个 goroutine 能成功把 `done` 从 0 换成 1，就「赢」了这场竞争并运行 `f()`，其他 goroutine 直接返回。

但 Go 团队为什么不用这个版本？在往下读之前，你能猜出原因吗——我们已经讨论过这个错误了。

对，这把我们带回前面提过的同一个错误：

带 Compare-And-Swap（CAS）操作的 sync.Once

当「获胜」的 goroutine 还在运行 `f()` 时，其他 goroutine 可能来了、看到 `done` 标志、以为 `f()` 已经跑完，然后就去使用尚未完全准备好的资源。

……就是这样！`sync.Once` 在实现与使用上都很简单，但要把它弄对，结果还挺棘手的。

```
   Do() 的快慢路径与冲突窗口

   goroutine A                        goroutine B
       │                                   │
       │ done.Load() == 0                  │
       │ 进入 doSlow()                     │
       │ m.Lock()                          │
       │ done.Load() == 0                  │
       │ f() 开始执行 ……                    │
       │                                   │ done.Load() == 1 ?
       │                                   │   ├─ 若「先存后跑」→ 误判完成 ✗
       │                                   │   └─ 若 defer 存 flag → 阻塞在 m ✗
       │ f() 返回                          │
       │ defer done.Store(1)               │
       │ m.Unlock()                        │
       │                                   │ 拿到锁，重查 → 跳过 f() ✓

   关键：done 必须在 f() 返回后才置位，
         且快路径不能只看 done 就认为「结果可用」。
```

上图把「为什么不能用 CAS 直接置位」画成两条时间线：`done` 一旦早于 `f()` 完成而置位，B 就会在 A 还在跑的时候认为资源可用。

```
   sync.Once 家族

   sync.Once                最底层，手动 Do()
     │
     ├─ sync.OnceFunc      包装无返回值函数，缓存 panic
     │
     ├─ sync.OnceValue[T]  包装单返回值函数，缓存结果
     │
     └─ sync.OnceValues[T,K] 包装多返回值函数，可带 error
                             结果与错误都被缓存，无法重试
```

上图展示四者的包含关系：三个 `OnceXxx` 都是 `sync.Once` 之上的一层语法糖，代价是失败状态同样被固化。

> 💡 **译注**：`done` 用 `atomic.Uint32` 而非 `uint32` + `atomic.LoadUint32`，是 Go 1.19 引入的类型化原子类型。另外 `defer o.done.Store(1)` 的顺序很关键：它保证 `f()` 返回（或 panic 展开时）才置位，从而让等待中的 goroutine 看到的是「已完成」而不是「进行中」。Go 里 `sync.Once` 的 `Do` 语义是「返回时 f 已执行完毕」，这与 `init()` 的顺序保证不同——`Do` 是阻塞式的。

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
- [once](https://victoriametrics.com/blog/tags/once/)

---

## 总结

**关键结论**

- 虽然从我们的角度看它现在有 2 个函数调用，但实际并非如此
- 从 Go 1.21 起，我们有了 OnceFunc、OnceValue 与 OnceValues
- 在许多 CPU 架构（如 x86-64）上，访问 struct 的第一个字段更快，因为它位于内存块的基地址

**行文脉络**

- 什么是 sync.Once？
- 它是怎么实现的？
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
