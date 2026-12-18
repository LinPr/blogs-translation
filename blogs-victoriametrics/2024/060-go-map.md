# Go Map 详解：键值对到底是如何存储的

> 原文标题：Go Maps Explained: How Key-Value Pairs Are Actually Stored
> 原文链接：https://victoriametrics.com/blog/go-map/
> 发布日期：2024-08-16

---


## 核心要点

- hint 26 同理。4 个 bucket 时，load factor 为 26/4 = 6.5，同样触及阈值。当你超过 26 时，map 需要扩容以高效容纳更多元素
- 每个 bucket 最多只能容纳 8 个键值对，如下图所示
- 上面的 map 有 2 个 bucket，而 len(map) 为 6
- 设想你有 4 个 bucket，但其中一个由于高碰撞被 8 个键值对完全填满，而另外 3 个都是空的
- 你真的需要仅仅因为要再加一条、而它不幸也落在第一个满 bucket 里，就把 map 扩容到 8 个 bucket 吗？

## 导读

hint 26 同理。4 个 bucket 时，load factor 为 26/4 = 6.5，同样触及阈值。当你超过 26 时，map 需要扩容以高效容纳更多元素；每个 bucket 最多只能容纳 8 个键值对，如下图所示；上面的 map 有 2 个 bucket，而 len(map) 为 6。全文分 5 个小节展开。

---

> Go 内置 map 已不再使用本文介绍的 bucket 与 overflow bucket 实现。Go 1.24 用基于 Swiss Tables 的实现替换了它。如果你想了解今天的 map 如何工作，请看 [How Swiss Tables Work in Go's Built-in Map](https://victoriametrics.com/blog/go-swiss-table-map/)。

如果你是 Go 新手，弄清楚如何使用 Go 的 map 可能有点让人困惑。即使你已经有经验，理解 map 真正如何工作也相当不容易。

举个例子：你有没有给 map 设过「hint」，并好奇为什么它叫 hint 而不是像 slice 那样简单地叫长度？

```
// hint = 10
m := make(map[string]int, 10)
```

又或者你注意到，对 map 使用 for-range 循环时，顺序与插入顺序不一致，而且在不同时间遍历同一个 map 顺序还会变。奇怪的是，如果在同一时刻遍历，顺序通常是一样的。

这是个很长的故事，系好安全带，我们开始。

## Go 中的 Map：快速上手

那么，我们来聊聊 Go 中的 map，它是一种内置类型，充当键值存储。不像数组只能用 0、1、2 这样递增的索引作为键，在 map 中键可以是任何可比较（comparable）的类型。

这给了你更多灵活性。

```
m := make(map[string]int)
m["a"] = 1
m["b"] = 2

m // map[a:1 b:2]
```

在这个例子中，我们用 `make()` 创建了一个空 map，键是 string、值是 int。

Map["a": 1, "b": 2]

现在，除了手动逐个赋值，你还可以用 map 字面量省点时间。它让你在创建 map 时一次性设置好所有键值对：

```
m := map[string]int{
    "a": 1,
    "b": 2,
}
```

你只需在首次创建 map 时把键与值列在花括号内，就这么简单。

如果你后来发现某个键值对不再需要了，Go 也有办法。有一个方便的 `delete` 函数，可以删掉你不想要的键：`delete(m, "a")`。

map 的零值是 `nil`，而 nil map 在某些方面有点像空 map。你可以试着在它里面查找键，Go 不会抓狂、也不会让你的程序崩溃。

如果你查找一个不存在的键，Go 只是悄悄给你该 map 值类型的「零值」：

```
var m map[string]int

println(m["a"]) // 0
m["a"] = 1      // panic: assignment to entry in nil map
```

但问题是：你不能向 nil map 添加新的键值对。

事实上，Go 处理 map 的方式与处理 slice 相当相似。map 与 slice 都从 `nil` 开始，而当它们是 nil 时，你做一些「无害」的操作，Go 不会 panic。例如，你可以遍历一个 nil slice，没有任何「戏剧性」。

那么，如果你试着遍历一个 nil map 呢？

```
var m map[string]int

for k, v := range m {
    println(k, v)
}
```

什么都不会发生，没有错误，没有意外。它只是静静地什么都不做。

Go 的做法是把任何类型的默认值都当作有用的东西，而不是会让程序炸掉的东西。Go 唯一会发作的时候，是你做了真正非法的事，比如试图向 nil map 添加新的键值对，或访问 slice 中越界的索引。

关于 Go 的 map，还有几点你应该知道：

- 对 map 的 for-range 循环不会以任何特定顺序返回键。
- map 不是线程安全的，如果你同时读（或用 for-range 迭代）和写同一个 map，Go 运行时会引发致命错误。
- 你可以通过简单的 `ok` 检查判断某个键是否在 map 中：`_, ok := m[key]`。
- map 的键类型必须是可比较的。

我们深入最后一点，关于 map 的键。前面我说「键可以是任何可比较的类型」，但这里面还有更多内容。

*「那么，到底什么是可比较类型？什么不是？」*

很简单：如果你能用 `==` 比较同类型的两个值，那么该类型就被认为可比较。

```
func main() {
    var s map[int]string

    if s == s {
        println("comparable")
    }
}

// compile error: invalid operation: s == s (map can only be compared to nil)
```

但如你所见，上面的代码根本编译不过。编译器抱怨：*「invalid operation: s == s (map can only be compared to nil)」*。

同样的规则适用于其他不可比较类型，比如 slice、函数，或包含 slice、map 的 struct 等等。所以，如果你想用这些类型作为 map 的键，那就不走运了。

```
func main() {
  var s map[[]int]string
}

// compile error: invalid map key type []intcompilerIncomparableMapKey
```

但这里有个小秘密：interface 既可以是可比较的，也可以是不可比较的。

这是什么意思？你完全可以用空 interface 作为键来定义 map，不会有任何编译错误。但要小心，很有可能会遇到运行时错误。

```
func main() {
    m := map[interface{}]int{
        1: 1,
        "a": 2,
    }

    m[[]int{1, 2, 3}] = 3
    m[func() {}] = 4
}

// panic: runtime error: hash of unhashable type []int
// panic: runtime error: hash of unhashable type func()
```

在你试图把一个不可比较类型作为 map 键赋值之前，一切看起来都没问题。

那时你就会撞上运行时错误，它比编译期错误更难处理。正因如此，除非你有充分理由与约束能防止误用，最好避免用 `interface{}` 作为 map 的键。

但那个错误信息——*「hash of unhashable type []int」*——看着有点晦涩。这个 hash 是怎么回事？好，这正是我们深入 Go 底层实现的信号。

## Map 结构剖析

*在解释 map 这类东西的内部实现时，很容易陷入 Go 源码的细枝末节。但我们会保持轻松简单，即使 Go 新手也能跟上。*

你在 Go 代码中看到的单个 map，其实是一个抽象，它隐藏了数据如何组织的复杂细节。实际上，Go 的 map 由许多更小的单元组成，这些单元被称为「bucket」（桶）。

```
type hmap struct {
  ...
  buckets unsafe.Pointer
  ...
}
```

看上面的 Go 源码，一个 map 包含一个指向 bucket 数组的指针。

这就是为什么当你把 map 赋给变量或传给函数时，变量与函数参数共享同一个 map 指针。

```
func changeMap(m2 map[string]int) {
  m2["hello"] = 2
}

func main() {
  m1 := map[string]int{"hello": 1}
  changeMap(m1)
  println(m1["hello"]) // 2
}
```

但别搞混了，map 底层是指向 `hmap` 的指针，但它们不是引用类型，也不像 C# 中 `ref` 参数那样按引用传递——如果你把整个 map `m2` 换掉，调用方的原 map `m1` 不会受影响。

```
func changeMap(m2 map[string]int) {
  m2 = map[string]int{"hello": 2}
}

func main() {
  m1 := map[string]int{"hello": 1}
  changeMap(m1)
  println(m1["hello"]) // 1
}
```

在 Go 中，一切都是按值传递的。实际发生的情况略有不同：当你把 map `m1` 传给 `changeMap` 函数时，Go 复制了 `*hmap` 结构。所以 `main()` 中的 `m1` 与 `changeMap()` 中的 `m2` 在技术上是不同的指针，指向同一个 `hmap`。

Map is passed by value

关于这个话题，Dave Cheney 有一篇很好的文章：[There is no pass-by-reference in Go](https://dave.cheney.net/2017/04/29/there-is-no-pass-by-reference-in-go)。

每个 bucket 最多只能容纳 8 个键值对，如下图所示。

Buckets of a map

上面的 map 有 2 个 bucket，而 `len(map)` 为 6。

所以，当你向 map 添加键值对时，Go 并不会随意或顺序地把它丢进去。相反，它根据键的 hash 值把键值对放进某个 bucket，而 hash 值由 `hash(key, seed)` 决定。

我们看下图中最简单的赋值场景：当我们有一个空 map，并向它赋一个键值对 `"hello": 1`。

Assign a key-value pair to an empty map

它先把 “hello” 哈希成一个数字，然后把这个数字对 bucket 数量取模。

由于这里只有一个 bucket，任何数模 1 都是 0，所以它直接进入 bucket 0；当你再添加一个键值对时，同样的过程会发生。它会试着放进 bucket 0，如果第一个槽位已被占用或键不同，就移到该 bucket 的下一个槽位。

看看 `hash(key, seed)`，当你对两个键相同的 map 使用 for-range 循环时，可能会注意到键的输出顺序不同：

```
func main() {
	a := map[string]int{"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 6}
	b := map[string]int{"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 6}

	for i := range a {
		print(i, " ")
	}
	println()

	for i := range b {
		print(i, " ")
	}
}

// Output:
// a b c d e f 
// c d e f a b
```

这怎么可能？map a 中的键 “a” 与 map b 中的键 “a” 不是以同样方式哈希的吗？

关键在于：虽然 Go 中 map 使用的 hash 函数在**相同键类型**的所有 map 中是一致的，但该 hash 函数使用的 `seed` 对每个 map 实例都不同。所以，当你创建新 map 时，Go 会专门为该 map 生成一个随机 seed。

在上面的例子中，`a` 与 `b` 使用相同的 hash 函数（因为键都是 `string` 类型），但每个 map 都有自己独特的 seed。

*「等等，一个 bucket 只有 8 个槽位？那 bucket 满了会怎样？它会像 slice 那样扩容吗？」*

差不多。当 bucket 开始变满、甚至几乎满时（具体取决于算法对「满」的定义），map 就会触发扩容，可能会把主 bucket 数量翻倍。

但这里有个更有意思的地方。

当我说「主 bucket」时，是在为另一个概念铺垫：「overflow bucket」（溢出桶）。它们在你遇到高碰撞时登场。设想你有 4 个 bucket，但其中一个由于高碰撞被 8 个键值对完全填满，而另外 3 个都是空的。

High collision on bucket 0

你真的需要仅仅因为要再加一条、而它不幸也落在第一个满 bucket 里，就把 map 扩容到 8 个 bucket 吗？

绝对不需要，对吧？那种情况下把 bucket 数翻倍相当浪费。

相反，Go 通过创建与第一个 bucket 相连的「overflow bucket」更高效地处理这件事。新的键值对被存进这个 overflow bucket，而不是强制完整扩容。

Map's overflow buckets

Go 中的 map 在满足两种条件之一时扩容：要么 overflow bucket 太多，要么 map 过载（load factor 太高）。

由于有这两个条件，也就有两种扩容方式：

- 一种是把 bucket 数量翻倍（过载时）。
- 一种保持大小不变但重新分配条目（overflow bucket 太多时）。

如果 overflow bucket 太多，重新分配条目比单纯增加内存更好。

目前 Go 的 load factor 设为 6.5，这意味着 map 被设计为每个 bucket 平均维持 6.5 个元素，大约是容量的 80%。当 load factor 超过该阈值，map 就被视为过载。这种情况下，它会分配一个大小为当前两倍的新 bucket 数组，然后把元素重新哈希进这些新 bucket。

即便某个 bucket 只是「几乎满」，我们也需要扩容，原因在于性能。我们通常认为 map 中访问与赋值是 O(1)，对吧？但并不总是那么简单。

Map operations are slow when high collision

bucket 中被占用的槽位越多，速度就越慢。

当你想再加一个键值对时，不只是检查 bucket 是否有空位，还要把键与该 bucket 中每个已有键比较，以决定是新增条目还是更新已有条目。

而当你有 overflow bucket 时会变得更糟，因为你还得检查这些 overflow bucket 中的每个槽位。这种变慢同样影响访问与删除操作。

但 Go 团队替你想到了，他们为我们优化了这个比较过程。

还记得我们给键 “Hello” 做哈希时得到的 hash 吗？Go 并不会把它丢掉。它实际上把 “Hello” 的 tophash 作为 `uint8` 缓存在 bucket 中，并用它来与新键的 tophash 快速比较。这让初次检查非常快。

Map's tophash

比较 `tophash` 之后，如果匹配，意味着这些键「可能」相同。然后 Go 才进入更慢的过程，检查键是否真的完全一致。

*「为什么用 `make(map, hint)` 创建新 map 时提供的不是确切大小，而只是 hint？」*

到现在，你大概能回答这个问题了。`make(map, hint)` 中的 `hint` 参数告诉 Go 你**预期**这个 map 会容纳的初始元素数量。

这个 hint 有助于减少随着元素添加而需要扩容的次数。

由于每次扩容都涉及分配新的 bucket 数组并复制已有元素，这并不是最高效的过程。以更大的初始容量起步，可以帮你避免一些昂贵的扩容操作。

让我用真实数据给你看看 bucket 数量如何随元素添加而增长：

| Hint 范围 | Bucket 数量 | 容量 |
| --- | --- | --- |
| 0 - 8 | 1 | 8 |
| 9 - 13 | 2 | 16 |
| 14 - 26 | 4 | 32 |
| 27 - 52 | 8 | 64 |
| 53 - 104 | 16 | 128 |
| 105 - 208 | 32 | 256 |
| 209 - 416 | 64 | 512 |
| 417 - 832 | 128 | 1024 |
| 833 - 1664 | 256 | 2048 |

*「为什么 hint 14 会得到 4 个 bucket？我们只需要 2 个 bucket 就能覆盖 14 个条目。」*

这就是 load factor 发挥作用的地方，还记得 6.5 这个 load factor 阈值吗？它直接影响 map 何时需要扩容。

- 在 hint 13 时，我们有 2 个 bucket，load factor 为 13/2 = 6.5，刚好触及阈值但没有超过。所以当你把 hint 提到 14 时，load factor 会超过 6.5，触发扩容需求。
- hint 26 同理。4 个 bucket 时，load factor 为 26/4 = 6.5，同样触及阈值。当你超过 26 时，map 需要扩容以高效容纳更多元素。

基本上，从第二个区间开始，你可以看到 hint 范围是前一个的两倍，bucket 数量与容量也如此。

## 扩容时的搬迁（Evacuation）

如前面所说，搬迁并不总是意味着把 bucket 数量翻倍。如果 overflow bucket 太多，搬迁仍会发生，但新的 bucket 数组与旧的大小相同。

更有意思的场景是 bucket 数量翻倍，所以我们就聚焦这个。

map 扩容回答了两个常见问题：「为什么不能取 map 元素的地址？」以及「为什么 for-range 的顺序在不同时间不保证一致？」

```
func main() {
	a := map[string]int{"a": 1}
	ptr := &a["a"]
}

// compiler error: invalid operation: cannot 
// take address of a["a"] (map index expression of type int)
```

当 map 扩容时，它分配一个大小为旧的两倍的新 bucket 数组。旧 bucket 中所有条目的位置都失效了，它们需要被移动到新 bucket 中的新内存地址。

Map's evacuation

而问题是：如果你的 map 有 1000 个键值对，一次性移动所有键的开销会很大，可能让你的 goroutine 阻塞一段可观的时间。为避免这一点，Go 使用「增量扩容」（incremental growth），每次只重新哈希一部分元素。

这样，过程被摊开，你的程序能继续平稳运行，不会突然卡顿。

这个过程会稍微复杂一些，因为我们要在读取、写入、删除或迭代的同时维护 map 的完整性，同时还要管理旧 bucket 与新 bucket。

*「增量扩容什么时候发生？」*

只有两种场景会触发增量扩容：当你向 map 赋键值对，或从 map 删除键时。这两种动作都会触发搬迁过程，并且至少有一个 bucket 被移到新 bucket 数组。

当你执行 `m["Hello"] = 2` 这类赋值时，如果 map 正在扩容过程中，它做的第一件事就是搬迁包含 `Hello` 键的那个旧 bucket。

该旧 bucket 中的每个元素会被移到两个新 bucket 之一，即使 map 有超过 2 个 bucket，这个过程也一样。

Key "Hello" could move to either two new buckets

举例来说，如果你从 4 个 bucket 扩容到 8 个，旧 `bucket 1` 中的元素要么移到新 `bucket 1`，要么移到新 `bucket 5`。我们怎么知道？只是涉及位运算的一点数学。

如果 `hash % 4 == 1`，那么 `hash % 8 == 1` 或 `hash % 8 == 5`。因为对 `H % 4 == 1` 的旧 bucket，`H` 的最后两位是 `01`。当我们考虑新 bucket 数组的最后三位时：

- 如果第三位（从右数）是 0，最后三位是 001，即 `H % 8 == 1`。
- 如果第三位（从右数）是 1，最后三位是 010，即 `H % 8 == 5`。

How old bucket evacuates

如果旧 bucket 有 overflow bucket，map 也会把这些 overflow bucket 中的元素移到新 bucket。所有元素搬完之后，map 通过 `tophash` 字段把旧 bucket 标记为「已搬迁」（evacuated）。

今天的讨论就到这里。Go map 确实比这更复杂，还有很多我们没提到的细节，例如 tophash 不只用于比较，也用于搬迁。

下图串起 bucket、overflow 与扩容三者的关系：

```
      map (hmap)
      ┌──────────────────────────────────────────────┐
      │  buckets ──▶ ┌────────┐ ┌────────┐ ┌────────┐  │
      │              │bucket 0│ │bucket 1│ │bucket 2│  │
      │              │slot 0..7│ │ ...    │ │ ...    │  │
      │              └───┬────┘ └────────┘ └────────┘  │
      │                  │ 满 / 高碰撞时挂接              │
      │                  ▼                            │
      │              ┌────────────┐                    │
      │              │ overflow   │──▶ 再溢出则再挂一串   │
      │              │ bucket     │                    │
      │              └────────────┘                    │
      └──────────────────────────────────────────────┘
                │ 触发扩容（load factor > 6.5 或 overflow 过多）
                ▼
      ┌──────────────────────────────────────────────┐
      │  new buckets（2 倍大小 / 同大小重排）           │
      │  搬迁时按 H 多出的一位决定去 idx 还是 idx+oldN  │
      └──────────────────────────────────────────────┘
```

> 💡 **译注**：bucket 只存 8 个键值对、tophash 用 1 字节做预筛选，这两者都是为了「一次缓存行读取尽量多命中」。8 个 `uint8` 的 tophash 恰好 8 字节，可以一次读出；如果直接用完整 hash（8 字节）做每个槽位的比较，就会把 bucket 撑大、破坏缓存友好性。同样，`hint` 之所以只叫 hint，是因为它只是帮 `make` 预分配 bucket 数组的**建议值**——实际 bucket 数量还得按 load factor 向上取整，且扩容后可能再变。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
- [Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)
- [Go Sync Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Inside Go's Unique Package: String Interning Simplified](https://victoriametrics.com/blog/go-unique-package-intern-string/)
- [Vendoring, or go mod vendor: What Is It?](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [map](https://victoriametrics.com/blog/tags/map/)

---

## 总结

**关键结论**

- hint 26 同理。4 个 bucket 时，load factor 为 26/4 = 6.5，同样触及阈值。当你超过 26 时，map 需要扩容以高效容纳更多元素
- 每个 bucket 最多只能容纳 8 个键值对，如下图所示
- 上面的 map 有 2 个 bucket，而 len(map) 为 6

**行文脉络**

- Go 中的 Map：快速上手
- Map 结构剖析
- 扩容时的搬迁（Evacuation）
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
