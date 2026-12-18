# Go 中的弱指针：为什么现在值得关注

> 原文标题：Weak Pointers in Go: Why They Matter Now
> 原文链接：https://victoriametrics.com/blog/go-weak-pointer/
> 发布日期：2024-11-29

---


## 核心要点

- 「等等，为间接对象花掉 8 个字节，是不是有点浪费？
- 撰写本文时，weak 包还没正式发布，预计会在 Go 1.24 落地
- 2. 但等到第二次垃圾回收运行时，强引用（a）已经不再被使用了
- 当 GC 决定该释放这块内存时，它只需要把间接对象里的指针置为 nil（或 0x0）就行，不用挨个去更新每一个弱指针
- 这和 Go 处理 int、bool、float32、float64 之类的「微小对象」（tiny object）的方式有关

## 导读

之前我们聊字符串驻留（string interning）时，提到过一个 Go 用来实现其 unique map 特性的概念：「弱指针」（weak pointer）。当时为了不脱离那篇文章的主线，我们只是草草带过了一下。（全文分 4 个小节展开。）

---

如果你还没读过那篇，我强烈建议去看看：[Inside Go's Unique Package: String Interning Simplified](https://victoriametrics.com/blog/go-unique-package-intern-string/)。它是那些让 VictoriaMetrics 产品更快的优化技巧之一。先读后读都行，完全看你。

> 💡 **译注**：弱指针（weak pointer）是一种**不阻止垃圾回收（GC）**的引用。普通指针是「强引用」，只要它还指向某块内存，GC 就不能回收；弱指针则相反，它只是「顺便知道」这块内存在哪，一旦没有任何强引用持有该内存，GC 就可以回收它，而所有指向它的弱指针会自动变成 `nil`。这让「缓存」「驻留表」「附属数据」这类结构可以在不阻止回收的前提下挂靠到主对象上。

## 那么，什么是弱指针？

弱指针本质上是一种引用某块内存、但不把它「锁住」的方式，这样当没有其他人正在持有它时，垃圾回收器就可以把它清理掉。

*「可为什么要费劲搞弱指针？Go 里有这玩意儿吗？」*

有的，Go 确实有弱指针这个概念。它属于 weak 包，和 Go runtime 绑定得相当紧密。有意思的是，它过去更像是个内部工具，但最近有人推动通过这个[提案](https://github.com/golang/go/issues/67552)把它公开出来。

挺酷的吧？

弱指针的关键点在于它们是安全的。如果它指向的内存被清理了，弱指针会自动变成 `nil`——所以不存在误指向已释放内存的风险。而当你确实需要持有那块内存时，可以把弱指针转换成强指针。这个强指针就是在告诉垃圾回收器：「嘿，我正在用这块内存，先别动它。」

*「等等，它会自己变成 nil？这听着……有点危险啊。」*

是的，弱指针确实可能变成 `nil`——而且有时候是在你完全没料到的时刻。

它们比普通指针更难用。任何时候，只要它指向的内存被清理掉了，弱指针就可能变成 `nil`。而这发生在没有任何强指针持有那块内存的时候。所以，务必每次都检查你刚从弱指针转换出来的强指针是否为 `nil`。

至于清理到底什么时候发生——它并不是即时的。即使已经没人引用那块内存了，清理时机也完全由垃圾回收器说了算。

*「行吧，来点代码！」*

撰写本文时，weak 包还没正式发布，预计会在 Go 1.24 落地。但我们可以先偷看一下源码，动手玩玩。这个包提供两个主要 API：

- `weak.Make`：从一个强指针创建弱指针。
- `weak.Pointer[T].Strong`：把弱指针转换回强指针。

看个例子：

```
type T struct {
  a int
  b int
}

func main() {
  a := new(string)
  println("original:", a)

  // make a weak pointer
  weakA := weak.Make(a)

  runtime.GC()

  // use weakA
  strongA := weakA.Strong()
  println("strong:", strongA, a)

  runtime.GC()

  // use weakA again
  strongA = weakA.Strong()
  println("strong:", strongA)
}

// Output:
// original: 0x1400010c670
// strong: 0x1400010c670 0x1400010c670
// strong: 0x0
```

这段代码里发生了什么：

1. 第一次垃圾回收（`runtime.GC()`）之后，弱指针 `weakA` 仍然指向那块内存，因为我们在 `println("strong:", strongA, a)` 这一行里还在使用变量 `a`。内存还在被使用，自然不能被清理。
2. 但等到第二次垃圾回收运行时，强引用（`a`）已经不再被使用了。这意味着垃圾回收器可以安全地清理那块内存，于是 `weakA.Strong()` 返回 `nil`。

下面这张图对比了两次 GC 之间引用关系的差异：

```
   第一次 GC 之后                     第二次 GC 之后
   ─────────────────                 ─────────────────
   a (强引用, 仍在使用)               a (强引用, 不再使用)
        │                                  ╳ (已消失)
        ▼                                  ▼
   ┌──────────────┐                  ┌──────────────┐
   │  string 内存  │                  │  string 内存  │  ← 已被 GC 回收
   └──────────────┘                  └──────────────┘
        ▲                                  ▲
        │                                  │
   weakA.Strong()                    weakA.Strong()
        │                                  │
   → 0x1400010c670                   → 0x0 (nil)
```

现在，如果你把这段代码里的 `string` 指针换成别的类型——比如 `*int`、`*bool` 或其他类型，你可能会注意到行为不一样，最后那个 `strong` 输出可能不是 `nil`。

这和 Go 处理 `int`、`bool`、`float32`、`float64` 之类的「微小对象」（tiny object）的方式有关。这些类型会按微小对象分配，即使它们实际上已经没人用了，垃圾回收器也可能不会在这一轮 GC 里立刻清理掉。想深入了解，可以去看看 [Go Runtime Finalizer and Keep Alive](https://victoriametrics.com/blog/go-runtime-finalizer-keepalive/) 里关于微小对象分配的内容。

弱指针在特定场景下管理内存非常实用。

- 比如，它们非常适合规范化映射（canonicalization map）——也就是你只想为某份数据保留唯一一份副本的场景。这和之前[关于字符串驻留的讨论](https://victoriametrics.com/blog/go-unique-package-intern-string/)是相通的。
- 另一种场景是，你希望某块内存的生命周期与另一个对象保持一致，类似 JavaScript 的 WeakMap。WeakMap 允许对象在不再被使用时被自动清理。

所以，弱指针的主要好处是它们让你能告诉垃圾回收器：*「嘿，如果没人用这个资源，扔掉它也没关系——我随时可以重建它。」* 这对那些占用大量内存、但只在被主动使用时才需要存在的对象非常合适。

## 弱指针是怎么工作的？

有意思的是，弱指针并不直接指向它所引用的内存。相反，它是一个（用泛型实现的）简单结构体，内部持有一个「间接对象」（indirection object）。这个对象很小，只有 8 字节，它才指向真正的内存目标。

```
type Pointer[T any] struct {
	u unsafe.Pointer
}
```

下图示意弱指针如何通过间接对象引用内存：

```
    弱指针 weakA                     间接对象                   真正目标
   ┌────────────────┐          ┌──────────────────┐      ┌──────────────┐
   │ Pointer[string]│          │  indirection obj │      │   string     │
   │  u unsafe.Ptr ─┼─────────▶│     (8 bytes)    │─────▶│   数据块      │
   └────────────────┘          └──────────────────┘      └──────────────┘
                                        ▲
                                        │  所有指向同一对象的弱指针
                                        │  共享同一个间接对象
                               weakA2 也指向它
```

为什么要这样设计？

这样的结构让垃圾回收器可以一次性、高效地清理掉指向某个对象的所有弱指针。当 GC 决定该释放这块内存时，它只需要把间接对象里的指针置为 `nil`（或 `0x0`）就行，不用挨个去更新每一个弱指针。

下图示意 GC 回收内存时只需要改动间接对象：

```
   GC 之前                                  GC 之后
   ─────────                               ─────────
   weak A ─┐                               weak A ─┐
           ├──▶ [ indirection ] ──▶ 内存           ├──▶ [ indirection ] ──▶ nil
   weak B ─┘                               weak B ─┘          (一处改动，全部生效)
```

除此之外，这种设计还支持相等比较（`==`）。由同一个原始指针创建的弱指针会被视为「相等」，即使它们指向的对象已经被垃圾回收了也一样。

```
func main() {
	a := new(string)

	// make a weak pointers
	weakA := weak.Make(a)
	weakA2 := weak.Make(a)

	println("Before GC: Equality check:", weakA == weakA2)

	runtime.GC()

	// Test their equality
	println("After GC: Strong:", weakA.Strong(), weakA2.Strong())
	println("After GC: Equality check:", weakA == weakA2)
}

// Before GC: Equality check: true
// After GC: Strong: 0x0 0x0
// After GC: Equality check: true
```

这能成立，是因为来自同一原始对象的弱指针共享同一个间接对象。当你调用 `weak.Make` 时，如果某个对象已经有关联的弱指针，就会复用已有的间接对象，而不是新建一个。

「等等，为间接对象花掉 8 个字节，是不是有点浪费？」

看上去也许是，但作者会说这不是什么大问题。弱指针通常用在以节省内存为目标的场景里。比如在规范化映射中——你通过只保留每份唯一数据的一个副本来消除重复——光是避免冗余就已经省下大量内存了。

话虽如此，如果你在「大量唯一项、几乎没有重复」的场景里使用弱指针，最终占用的内存可能比你预期的更多。所以在决定弱指针是否适合你的问题时，务必考虑具体的使用场景。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格注重清晰与简洁，尽量用易于理解的方式解释概念，即使它并不总是与学术上的严谨完全一致。

如果你发现任何过时的内容，或者有问题想问，别客气，随时联系我。可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [VictoriaMetrics 的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及 for-range 的坑](https://victoriametrics.com/blog/go-array/)
- [Go 的切片：要么长，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go map 揭秘：键值对到底是怎么存的](https://victoriametrics.com/blog/go-map/)
- [Go 的 defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring，或者说 go mod vendor：那是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控服务、跟踪指标、了解各项表现，不妨看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**、省成本的方式来守护你的基础设施。

而我们是一群 Gopher，热爱研究、实验和分享关于 Go 及其生态的知识。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [weak pointer](https://victoriametrics.com/blog/tags/weak-pointer/)

---

## 总结

**关键结论**

- 「等等，为间接对象花掉 8 个字节，是不是有点浪费？
- 撰写本文时，weak 包还没正式发布，预计会在 Go 1.24 落地
- 2. 但等到第二次垃圾回收运行时，强引用（a）已经不再被使用了

**行文脉络**

- 那么，什么是弱指针？
- 弱指针是怎么工作的？
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
