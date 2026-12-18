# 深入 Go 的 unique 包：简化版字符串驻留（string interning）

> 原文标题：Inside Go's Unique Package: String Interning Simplified
> 原文链接：https://victoriametrics.com/blog/go-unique-package-intern-string/
> 发布日期：2024-09-30

---


## 核心要点

- 最后补充一点：这种自动垃圾回收（它负责清理 map）在决定是否使用 Go 1.23 引入的 interning 特性时，可能是个潜在的障碍
- 为了说明它是什么意思：Go 1.23 里 Go 团队推出了新的 unique 包
- 看看 net/netip 包的源码：Go 团队决定用 unique 包对一个名为 addrDetail 的 struct 里的 IPv6 zone 名做 interning
- 在输出里你会注意到 h1 与 h2 指向同一个内存地址（0x14000090270），而 w1 是不同地址（0x14000090280）
- h1 与 h2 的相等检查（h1 == h2）基于这些指针的比较，而非字符串的实际内容

## 导读

VictoriaMetrics 源码中用到的优化之一就是所谓的 string interning（字符串驻留）。我们的性能优化系列里有一篇文章专门深入讲过：[Performance optimization techniques in time series databases: strings interning](https://victoriametrics.com/blog/tsdb-performance-techniques-strings-interning/)。（全文分 5 个小节展开。）

---

为了说明它是什么意思：Go 1.23 里 Go 团队推出了新的 `unique` 包。它就是用「聪明」的方式处理重复值。

- Michael Knyszek 写过一篇很棒的博客拆解它：[New unique package](https://go.dev/blog/unique)。
- 如果你对更多数字感兴趣，Valentin Deleplace 的文章也从问题讲到解法，还带了一些节省内存的漂亮数据：[Interning in Go](https://medium.com/google-cloud/interning-in-go-4319ea635002)。

思路很简单。

当代码里出现多个相同的值时，你只存一份。它们不再各持一份副本，而是全部指向这一份，效率高得多。这个过程在编程界通常叫「interning」（驻留）。

最大的收益是省内存。你不会把空间浪费在四处飘荡的同一份值的多个副本上。

你只有一个真正权威的版本，其他一切都指回它。而 `unique` 包的美妙之处在于它在背后替你管理这一切。你几乎不用操心，Go 帮你干重活。

## 为什么要做 string interning？

在之前那篇文章里，我们用 map 快速演示过一个朴素版 string interning：

```
var internStringsMap = make(map[string]string)

func intern(s string) string {
     m := internStringsMap
     if v, ok := m[s]; ok {
         return v
     }
     m[s] = s
     return s
}
```

当你把字符串 `s` 传给 intern 函数时，它检查这个字符串是否已经在 `internStringsMap` 里。如果在，我们就跳过存储副本，直接返回已有的那份。如果不在，就存进去，下次同样的字符串出现时，直接复用已存的那份。

简单吧？

*「没意义啊！Go 在把字符串传给函数或返回时，不是每次都会复制吗？」*

Go 里的字符串行为很像 slice：当你把字符串赋给新变量——比如从 `a` 到 `b`——Go 不会复制真正的值（比如字符串 "VictoriaMetrics"），而只是复制所谓的「string header」，类似 slice header。

关于 slice 的更多内容：[Slices in Go: Grow Big or Go Home](https://victoriametrics.com/blog/go-slice/)

所以 `a` 与 `b` 最终指向同一个底层字节数组。

```
type stringStruct struct {
	str unsafe.Pointer // []byte
	len int
}
```

字符串共享同一个底层字节数组

在有人问「但这不安全吧？万一其中一个改了字符串呢？」之前先说：没问题。

Go 强制字符串不可变（至少在正常情况下），所以即使它们共享同一块内存，谁也不能改变底层值。关键问题是：当我们有多个完全相同的字符串值时，如何利用这种共享底层字节数组来省内存？

这就是 string interning 的用武之地，它保证所有相同字符串共享同一个字节数组，从而降低内存占用。

对字符串做 interning

但上面那版 string interning 不是线程安全的。你不能直接把它丢进多 goroutine 的场景。Go 的 map 不擅长并发访问与修改，所以要走并发就得换个更安全的东西。

关于 Go map 实际怎么工作的更多内容：[Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)

于是我们试了另一种方案，用 `sync.Map` 解决并发问题：

```
var internStringsMap sync.Map

func intern(s string) string {
    m := &internStringsMap
    interned, _ := m.LoadOrStore(s, s)
    return interned.(string)
}
```

好，这解决了并发访问与修改的问题，很棒。

但我们还有另一个问题：加入的唯一值越多，这个 map 就越大，最终你会面对无界内存增长的枪口。没有某种清理机制，这东西会永远长下去，这并不理想。

我们可以用简单的 TTL（time-to-live）机制给每个 key 或整个键值对设置过期来解决。这会增加复杂度，但你可以参考 [VictoriaMetrics](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/ead3250b804593e9662b7ed4717c0d62c5fedfa2/lib/bytesutil/internstring.go#L23) 是怎么处理的。

Go 的 unique 包采取了不同的策略，类似 sync.Pool，本文也会讨论。

[Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)

string interning 还有另一个好处，Michael Knyszek 指出过：更快的相等比较。

正常情况下，比较两个字符串是这样的：

- 首先检查它们是否起始于同一内存地址（本质上比较指针）以及长度是否相同。
- 如果两者都不成立，那就只能逐字节比较字符串。

当然，Go 可能会做优化，不是字面意义的逐字节（而是按块），但如果两个长字符串相同，比较仍然昂贵，因为你要一路检查到最后一个字节。

如果你把所有字符串都做了 interning——也就是每个不同字符串在内存中只有一份规范副本——那你只需要比较内存地址（指针）。指针相同，字符串必然相等。

不必遍历字节，不必操心长度——一次快速的指针比较就完事。

## Unique 包

unique 包只暴露两个主要的公开部分：类型 `Handle[T]` 与函数 `Make[T]()`。

看起来是这样：

```
package unique 

// Handle is a globally unique identity for some value of type T.
type Handle[T comparable] struct {
  value *T
}

// Make returns a globally unique handle for a value of type T. Handles
// are equal if and only if the values used to produce them are equal.
func Make[T comparable](value T) Handle[T] { ... }
```

`Make` 函数的目的是为你传入的任意可比较值提供一个规范的、全局唯一的 handle。

它不是直接返回值本身，而是给你一个 `Handle[T]`，它相当于该值的一种引用。这个 handle 让你能高效地比较值、管理内存，而不必担心内存里飘着同一个东西的多份副本。

换句话说，当你反复用同一个值调用 `Make` 时，你总会拿到同一个 `Handle[T]`。

所以如果两个 handle 相等，你就确定它们的底层值也相等。比较 handle 比比较值本身高效得多，特别是当那些值很大或很复杂时。不必深挖值的实际内容，只比较 handle 就行，因为 handle 本质上就是指针，很快。

我们用一个简单的「Hello, World」例子拆解一下：

```
func main() {
	h1 := unique.Make("Hello")
	h2 := unique.Make("Hello")
	w1 := unique.Make("World")

	fmt.Println("h1:", h1)
	fmt.Println("h2:", h2)
	fmt.Println("w1:", w1)
	fmt.Println("h1 == h2:", h1 == h2)
	fmt.Println("h1 == w1:", h1 == w1)
}

// Output:
// h1: {0x14000090270}
// h2: {0x14000090270}
// w1: {0x14000090280}
// h1 == h2: true
// h1 == w1: false
```

在输出里你会注意到 `h1` 与 `h2` 指向同一个内存地址（0x14000090270），而 `w1` 是不同地址（0x14000090280）。`h1` 与 `h2` 的相等检查（`h1 == h2`）基于这些指针的比较，而非字符串的实际内容。这让比较绕过了逐字符检查的需要。

让 unique 更强大的地方在于，它不局限于字符串，你可以对任何可比较类型做 interning。

我们确实能看到它在实践中怎么用，看看 `net/netip` 包的源码：Go 团队决定用 unique 包对一个名为 `addrDetail` 的 struct 里的 IPv6 zone 名做 interning：

```
package netip

type addrDetail struct {
	isV6   bool   // IPv4 is false, IPv6 is true.
	zoneV6 string // != "" only if IsV6 is true.
}

var (
	z0    unique.Handle[addrDetail]
	z4    = unique.Make(addrDetail{})
	z6noz = unique.Make(addrDetail{isV6: true})
)

func (ip Addr) WithZone(zone string) Addr {
	if !ip.Is6() {
		return ip
	}
	if zone == "" {
		ip.z = z6noz
		return ip
	}
	ip.z = unique.Make(addrDetail{isV6: true, zoneV6: zone})
	return ip
}
```

如果你有一个带 zone 的 IPv6 地址，它会被存进一个 unique handle。

在改用 unique 包之前，这段代码也用过他们 `internal/intern` 包里的自定义 interning 方案，而那个包本身是从 <https://github.com/go4org/intern> 的 interning 逻辑移植来的。

关于 string interning 还有一个隐藏彩蛋：如果你对一个大字符串的子串做 interning，虽然子串与原串共享同一个底层字节数组，但只要那个大字符串在程序其他地方不再被使用，它依然可以被垃圾回收。

所以你能保住 interning 带来的内存节省，而不必不必要地拖住整个原始大字符串。

讲完这些，我们进入底层原理。

## Interning 是怎么工作的

在深入 unique 包内部之前，有一个值得提到的新概念：「弱指针」（weak pointer）。这是 Go 的新增特性（至少在我写这篇文章时如此），它改变了我们在内存中处理引用的方式。

### 什么是弱指针？

正常情况下，当你持有指向某个对象的指针，垃圾回收器（GC）会认为该对象「在用」，不会释放它。

弱指针（或弱引用）的工作方式不同，它是对内存对象的引用，但不会阻止 GC 释放那块内存。不过你可以在需要时把它转回普通的（强）指针。

指针类型

换句话说，用弱指针时，如果没有强引用（普通指针）持有该内存，GC 仍然可以回收它。

*「但这真正的用例是什么？」*

在 Michael Knyszek 的 Go [提案](https://github.com/golang/go/issues/67552)里，弱指针面向的是「你需要引用一个对象，但不想控制**这个对象活多久**」的场景。如果后来你决定「其实我需要它留着」，可以把弱指针转成强指针。

而弱指针的美妙之处在于它是「非侵入式」的，它自己不管理内存。

*「好，那我们怎么知道内存何时失效了？」*

说得好。

当 GC 决定该释放某个对象的内存时，它只是把弱指针更新为 nil。麻烦在于弱指针可能在你没察觉时就变成 nil。

所以每次要用弱指针时，你得先检查它是否仍然有效（即非 nil）。如果是 nil，内存已经没了，那我们就没办法了。

有意思的是，弱指针并不直接指向内存中的对象，而是指向所谓的「间接对象」（indirection object），它像个中间人，类型是 `atomic.Uintptr`（如果我记错了请纠正我）。这个间接对象只是一小块 8 字节内存，里面存放着指向实际被引用内存的地址。

弱指针

这层间接的原因是效率。

当 GC 释放某个对象的内存时，它只需更新间接对象里的这一个指针。这样所有引用那块内存的弱指针瞬间都变成 nil，无需额外工作。

弱指针回收

它加速了整个过程，因为 GC 不需要逐个遍历并手动清除每一个弱指针。

弱指针这个概念在内部存在了一段时间，但最近 Go 团队接受了 Michael Knyszek 的提案 [「weak: new package providing weak pointers」](https://github.com/golang/go/issues/67552)，把它纳入公开 API。

### 全局树形 map

为了跨不同类型做去重，有一个全局的「map 的 map」，名为 `uniqueMaps`：

```
var uniqueMaps = concurrent.NewHashTrieMap[*abi.Type, any]() // any is always a *uniqueMap[T]."
```

虽然 `uniqueMaps` 的值类型写作 `any`，但在底层它始终是 `*uniqueMap[T]`。所以我们实际得到的是一个两级结构，用于管理规范值，并按类型组织。

uniqueMaps

在顶层，`uniqueMaps` 是一个 hash-trie map，key 表示具体类型（`*abi.Type`）。每个类型 key 对应另一个 map，具体是 `*uniqueMap[T]`，它本身也是 hash-trie map（`HashTrieMap`）。这个内层 map 保存该类型的规范值。内层 map 的 key 就是值本身，而 value 是指向被驻留对象的弱指针。

所以不是一个巨大的 map 存放所有类型的值，而是每个类型各有一个 map，保持整洁。

*「等等，HashTrieMap 到底是什么？」*

我们不会在这里深入技术细节，但可以快速概述一下。

hash-trie 是哈希表与 trie（也称前缀树）的混合体。它把 key 哈希，然后用哈希的片段在 trie 结构中导航。每一层，trie 根据哈希的某些比特分支。

这个 map 由两类节点组成：

- 间接节点（Indirect nodes）：trie 的内部节点，每个包含一个子指针数组，分支依据 key 哈希的比特。
- 条目节点（Entry nodes）：叶子节点，实际的键值对存放在这里。

如果两个 key 恰好哈希到同一个值，它们会被放入条目节点上附加的溢出列表（overflow list）。查找 key 时，会扫描这个溢出列表找到正确匹配。

结构讲清了，我们深入这个包里最常用的 API：`Make[T comparable](value T) Handle[T]`。

### Make[T comparable](value T) Handle[T]

当我们调用 `Make()` 时，它会寻找与类型 T 对应的 unique map。为了确定值的类型，Go 使用一个名为 `abi.Type` 的内部类型。

如果这是你第一次为该类型调用 `Make()`，这个 map 还不存在。

这种情况下，函数会创建新 map，并启动一个*后台清理过程*，确保 map 不会一直持有不再需要的值（清理过程稍后再说）。

由于多个 goroutine 可能同时尝试创建同一个 map，hash-trie map 被设计为并发安全的。所以哪个 goroutine 先创建成功谁就赢，其余的都直接使用同一个 map。

```
func Make[T comparable](value T) Handle[T] {
	// Find the map for type T.
	typ := abi.TypeFor[T]()
	ma, ok := uniqueMaps.Load(typ)
	if !ok {
		setupMake.Do(registerCleanup)
		ma = addUniqueMap[T](typ)
	}
	m := ma.(*uniqueMap[T])
	...

}
```

拿到 map 之后，如果我们传入的值已经存过，就取出已有的规范版本。如果值还不存在，我们就创建该值的一个新克隆并存入 map。

*「但为什么要克隆值？」*

记得我们前面谈过的：当你取一个字符串的子串或切片时，新字符串仍然引用原始那个更大的内存字节数组。

即使新字符串很小，只要它还有任何部分被引用，整个原始大字符串（或字节数组）就会一直留着。

由于我们的 unique map 把值当作 key，如果不克隆值，我们可能最终持有远超实际需要的内存。你可能被困在「小小的 key 拖着巨大的内存块」的情形里。

克隆值

事实上，这个确切的问题之前就被指出过。

我们前面提到的文章 [Interning in Go](https://medium.com/google-cloud/interning-in-go-4319ea635002) 的作者 Valentin Deleplace 就为此开了一个 [issue](https://github.com/golang/go/issues/69370)。他发现即使只驻留了一个小子串，原始大字符串仍然滞留在内存中。

原因呢？`Make()` 函数确实克隆了值，却无意中把原始值用作了 unique map 的 key。

现在，无论取回还是插入 map 之后，函数都会尝试把弱指针转回强指针，以确保值仍然有效（也就是还没被垃圾回收）。如果指针是 `nil`，说明内存已被收回。

```
func Make[T comparable](value T) Handle[T] {
	...

	var (
		toInsert     *T // Pointer to the key
		toInsertWeak weak.Pointer[T] // The value to insert
	)
	newValue := func() (T, weak.Pointer[T]) {
		if toInsert == nil {
			toInsert = new(T)
			*toInsert = clone(value, &m.cloneSeq)
			toInsertWeak = weak.Make(toInsert)
		}
		return *toInsert, toInsertWeak
	}
	var ptr *T
	for {
		// Check the map.
		wp, ok := m.Load(value)
		if !ok {
			// Try to insert a new value into the map.
			k, v := newValue()
			wp, _ = m.LoadOrStore(k, v)
		}
		// Now that we're sure there's a value in the map, let's
		// try to get the pointer we need out of it.
		ptr = wp.Strong()
		if ptr != nil {
			break
		}
		// The weak pointer is nil, so the old value is truly dead.
		// Try to remove it and start over.
		m.CompareAndDelete(value, wp)
	}
	runtime.KeepAlive(toInsert)
	return Handle[T]{ptr}
}
```

这种情况下，函数会把旧条目从 map 中移除并重新开始，尝试存入该值的新版本。

一旦一切就绪、值被成功取回或创建，函数就返回一个 `Handle[T]`，它包装着指向该值规范版本的指针（`return Handle[T]{ptr}`）。

这个 `Handle[T]` 现在可用于比较或管理值，而完全不必比较值的实际内容。

总结一下，使用 `Make()` 的流程如下：

unique.Make() 流程

「但弱指针到底什么时候变成 nil？或者说 key 什么时候失效？」

好问题！当没有任何 `Handle` 或其他对象引用该 `Handle` 所管理的内存时，弱指针就变成 nil——严格说，是它指向的间接对象里持有的是 nil 内存地址——然后垃圾回收器（GC）介入做它的工作。一旦 GC 察觉没东西再持有那块内存，它就把弱指针标记为 nil，该值被释放。

这个话题我们下一节深入。

### 清理

现在聊清理，因为如果没有办法整理 map，我们就会回到前面说的无界内存增长问题。那么系统怎么知道何时该从 map 中删除一个值？

嗯，unique 包由 Go 团队背书，并得到 Go runtime 垃圾回收器（GC）的支持。

当你第一次调用 `Make()` 时，它会向 GC 注册一个清理过程。这基本上是在说：*「嘿，你什么时候开始标记阶段，跟我说一声！」* 如果你读过 [Go's sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)，会认出这里有个类似的模式。

所以当 GC 启动标记阶段时，它会向这些全局 map 发出通知。

清理过程随后遍历每个 unique map（记住，每个类型有独立的一个 map），并移除所有弱引用已变成 nil 的条目。

最后补充一点：这种自动垃圾回收（它负责清理 map）在决定是否使用 Go 1.23 引入的 interning 特性时，可能是个潜在的障碍。

问题在于你无法直接控制对象能留多久。唯一的变通方式是调整 `GOGC` 值来推迟垃圾回收，但为了这一个优化却影响整个应用。如果你把 `GOGC` 设得很低，可能遇到值被过早清扫掉的问题。

```
   unique.Make 的两级结构

   uniqueMaps (HashTrieMap)
   ┌─────────────────────────────────────────────┐
   │ key: *abi.Type(string) ──▶ *uniqueMap[string]│
   │ key: *abi.Type(addrDetail) ──▶ *uniqueMap[addrDetail] │
   └─────────────────────────────────────────────┘
                    │
                    ▼  某类型的 *uniqueMap[T]
   ┌─────────────────────────────────────────────┐
   │ key: 值本身（规范副本 clone）                  │
   │ value: weak.Pointer[T] ─────▶ 间接对象(8B)   │
   │                                    │         │
   └────────────────────────────────────┼─────────┘
                                        ▼
                                  实际 *T 内存
                                  （GC 可回收）
```

上图把「按类型分表 + 弱指针间接」两层结构画清楚了：map 的 value 不是强引用，所以 GC 可以随时收回真正的 T 内存。

```
   弱指针回收与 Make 的重试循环

   Handle 存活            最后一个 Handle 消失
        │                        │
        ▼                        ▼
   间接对象 → *T            GC 标记阶段
   （强引用存在）                 │
                                  ▼
                            间接对象 → nil
                                  │
                    ┌─────────────┴───────────┐
                    ▼                         ▼
         wp.Strong() == nil          map 里留下过期条目
                    │                         │
                    ▼                         ▼
        m.CompareAndDelete(value, wp)   registerCleanup 遍历
        然后重试 LoadOrStore             删除弱引用为 nil 的项
```

上图说明「弱指针变 nil」有两条回收路径：`Make()` 里的按需删除，以及 GC 标记阶段的批量清扫。

> 💡 **译注**：`unique.Make` 的 key 是「克隆后的值」，这一点是理解内存行为的核心。issue [#69370](https://github.com/golang/go/issues/69370) 里描述的泄漏正是「克隆了 value，却把原始大字符串当 key」导致的——value 很小、key 却拖着整个底层数组。另外 `runtime.KeepAlive(toInsert)` 这一行不能省：它保证在 `Handle` 被构造出来之前，`toInsert` 不会被编译器判定为「已死」而被 GC 回收，否则可能出现「刚插入 map 就被回收」的窗口。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
- [Go Sync Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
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
- [unique](https://victoriametrics.com/blog/tags/unique/)
- [intern](https://victoriametrics.com/blog/tags/intern/)
- [string](https://victoriametrics.com/blog/tags/string/)
- [performance](https://victoriametrics.com/blog/tags/performance/)

---

## 总结

**关键结论**

- 最后补充一点：这种自动垃圾回收（它负责清理 map）在决定是否使用 Go 1.23 引入的 interning 特性时，可能是个潜在的障碍
- 为了说明它是什么意思：Go 1.23 里 Go 团队推出了新的 unique 包
- 看看 net/netip 包的源码：Go 团队决定用 unique 包对一个名为 addrDetail 的 struct 里的 IPv6 zone 名做 interning

**行文脉络**

- 为什么要做 string interning？
- Unique 包
- Interning 是怎么工作的
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
