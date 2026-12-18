# 从 API 到 Hash Trie：深入理解 Go 的 sync.Map

> 原文标题：Understanding Go's sync.Map from API to Hash Trie
> 原文链接：https://victoriametrics.com/blog/go-sync-map-hash-trie/
> 发布日期：2026-08-26

---


## 核心要点

- 最后一次用一个新 key 调 Swap，所以 map 必须插入一个新条目。benchmark 立刻删掉这个 key。于是下一轮开始时仍是同样那 1,023 个 key
- 用更少的子节点会让性能下降 50% 甚至更多；而把节点加到 32 个子节点只提升了约 1%
- indirect 节点随后提供 16 个子槽位，对应 4 位哈希组能表示的每个值
- 到 100 万条目时，这些数组用掉 36.1 MiB
- 在这些测量中，sync.Map 用的内存大约是普通 map 的 3 到 5 倍

## 导读

最后一次用一个新 key 调 Swap，所以 map 必须插入一个新条目。benchmark 立刻删掉这个 key。于是下一轮开始时仍是同样那 1,023 个 key；用更少的子节点会让性能下降 50% 甚至更多；而把节点加到 32 个子节点只提升了约 1%；indirect 节点随后提供 16 个子槽位，对应 4 位哈希组能表示的每个值。全文分 10 个小节展开。

---

本文是「Go 并发处理」系列的一部分：

- [Go sync.Mutex：Normal 与 Starvation 模式](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go sync.WaitGroup 与对齐问题](https://victoriametrics.com/blog/go-sync-waitgroup/)
- [Go sync.Pool 及其背后的机制](https://victoriametrics.com/blog/go-sync-pool/)
- [Go sync.Cond，最被忽视的同步机制](https://victoriametrics.com/blog/go-sync-cond/)
- [Go sync.Map：正确的工具用在正确的地方](https://victoriametrics.com/blog/go-sync-map/)
- 从 API 到 Hash Trie：深入理解 Go 的 sync.Map（就是本文）
- [Go Sync.Once 很简单……真的吗？](https://victoriametrics.com/blog/go-sync-once/)
- [Go Singleflight 融化在你的代码里，而不是你的 DB 里](https://victoriametrics.com/blog/go-singleflight/)

自从我上[一篇 sync.Map 文章](https://victoriametrics.com/blog/go-sync-map/)之后，`sync.Map` 已经变了。它的公开 API 没变，但 Go 1.24 把默认实现换成了一个实验性的 hash trie。

Go 1.26 移除了实验开关，正式把 hash trie 定为标准库中 `sync.Map` 的实现。

本文会**从零开始**讲当前实现，所以你不需要先读旧文。我们会从一个普通 map 一路推到 `sync.Map` 背后的设计。如果你已经熟悉这些前置内容，可以放心跳过。

## 1. 从一个普通的 Go map 说起

### map 如何找到一个 key

在看 `sync.Map` 之前，我们需要先弄清一个**所有** map 实现都共享的问题：一个 map 如何在它存储的所有东西里找到某个 key。

普通的 Go map 给了我们最简单的起点：

```
m := map[string]int{}

m["cat"] = 31
m["dog"] = 28

value, ok := m["cat"]
fmt.Println(value, ok) // 31 true
```

查找很简单：在 map 的存储里找到 `"cat"` 这个 key，把它的值取出来。内部实现并不线性地检查、扫描每一个 key——那样一来，随着 map 增长（可能有成千上万个 key），每次查找都会变得更费劲。

相反，查找会先对 key 施加一个哈希函数：

把 key 哈希成一个定宽整数。

哈希结果在 32 位架构上是 32 位，在 64 位架构上是 64 位。本文使用 64 位的例子。

例如，哈希的前 4 位就可以把搜索范围缩小到 `"dog"` 与 `"cat"` 两个 key：

哈希定位 + 相等性检查。

在这块更小的存储区域里，再用相等性检查（`==`）比较真正的 key，确认精确匹配。

内置的 `map[K]T` 与 `sync.Map` 都共享这个策略：**用哈希缩小范围，再比较真实 key**。区别在于它们组织存储的方式不同，所以查找代码也不一样。

### 普通 map 不是并发读写安全的

普通 map 不在 goroutine 之间同步访问。下面这段代码让一个 goroutine 写、另一个读：

```
func main() {
	m := map[string]int{}

	go func() {
		for {
			m["requests"]++
		}
	}()

	go func() {
		for {
			fmt.Println(m["requests"])
		}
	}()

	select {}
}
```

这段代码存在数据竞争，可能以这样的方式终止：

```
fatal error: concurrent map read and map write
```

原因是：一次写入可能改动 map 的多个部分，而查找也会读这些部分。它可能更新某个 key 或 value、改动查找用的元数据与计数器、通过把条目拷进新存储来扩容，等等。

读操作使用同样的存储与元数据来找 key。没有同步的话，读操作可能在写操作正改这些部分时去访问它们，因为写入不是原子的。

这也是为什么你不能取 map 条目的地址：

```
p := &m["cat"] // invalid operation: cannot take address of m["cat"]
```

根本不存在一个可以交出去的稳定地址。

标准的、带类型的解决办法是用互斥锁保护 map，`sync.Mutex` 或 `sync.RWMutex`：

```
type Counters struct {
	mu sync.RWMutex
	m  map[string]int
}

func (c *Counters) Load(key string) (int, bool) {
	c.mu.RLock()
	defer c.mu.RUnlock()
	v, ok := c.m[key]
	return v, ok
}

func (c *Counters) Store(key string, value int) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.m[key] = value
}
```

这常常就是**最好的设计**。你保留了具体的 key 与 value 类型，不需要任何类型断言；而且因为一把锁保护整个结构体，你可以一次改多个条目，而不会让别的 goroutine 看到「改到一半」的状态。

同样的包装也可以写成一个泛型类型：

```
type Map[K comparable, V any] struct {
	mu sync.RWMutex
	m  map[K]V
}
```

局限在于：所有操作都要通过同一把 `sync.RWMutex` 协调。读锁可以与其他读锁并发，但写者要等已有读者退出，并且排斥其他所有操作。

外部加锁与内部加锁。

这个设计对整张 map 只用一把锁，所以并发访问会在那把锁上产生争用。我们需要一种「把锁分片」的办法——这正是 `sync.Map` 登场的地方。

## 2. sync.Map 提供了什么

`sync.Map` 提供了常见 map 操作的并发版本。多个 goroutine 可以调用 `Load`、`Store`、`Delete`，不需要用外部锁保护这张 map：

```
var m sync.Map

m.Store("cat", 31)

value, ok := m.Load("cat")
if ok {
	number := value.(int)
	fmt.Println(number)
}

m.Delete("cat")
```

`sync.Map` 的零值有效，所以可以直接声明并立即使用，不必初始化。不过一旦用过，就**不能再复制它**。另见 [Go 如何用 sync.noCopy 检测结构体复制](https://func25.dev/posts/go-sync-nocopy/)。

这份便利是有代价的：类型信息丢了。`sync.Map` 的 key 与 value 都是 `any`，`Load` 也返回 `any`。

在把值当作具体类型使用之前，通常需要类型断言：

```
m.Store("cat", 31)

value, _ := m.Load("cat")
number := value.(int) // value is any, so the type has to be restored
```

key 参数的类型是 `any`，但传进去的 key 仍然必须可比较（comparable）。所以 slice 作为 key 在调用处能编译通过，但 `sync.Map` 尝试哈希它时会 panic。

```
package main

import "sync"

func main() {
	var m sync.Map
	m.Store([]int{1, 2, 3}, "value")
}
```

```
panic: runtime error: hash of unhashable type []int
```

还有一个局限：`sync.Map` 不允许把若干个选定的 key 作为一个原子操作一起更新。

如果两个 key 必须一起变化，别的 goroutine 可能在这两次改动之间读到 map，只看到一半的更新。而用自带互斥锁的普通 `map[K]T` 就不会有这个问题，因为同一把锁可以保护这两次改动。

标准库文档明确说：**大多数代码应该用普通 map**。不要每次需要一个带锁的 map 就伸手去拿 `sync.Map`。它推荐在两种场景下用 `sync.Map`：

- 一个条目写一次、读很多次，例如只增不减的缓存。
- 不同 goroutine 主要使用**不同**的 key。

## 3. 在你伸手拿 sync.Map 之前

从很多 goroutine 里调用 `sync.Map` 是安全的，这是简单的那部分。但它与普通 map 有几处不同，这些地方需要多一点小心。

下面是 `sync.Map` 的主要方法：

```
Load(key) // returns the value and whether the key was found
Store(key, value) // stores the value under the key
Delete(key) // removes the key and its value
LoadOrStore(key, value) // returns the current value or stores the new value
LoadAndDelete(key) // removes the key and returns its previous value
Swap(key, value) // replaces the value and returns its previous value
CompareAndSwap(key, old, new) // replaces old with new only when the current value equals old
CompareAndDelete(key, old) // deletes the key only when the current value equals old
Range(func(key, value any) bool) // calls the function for entries until it returns false
Clear() // removes every entry
```

你可能已经注意到 `sync.Map` 没有 `Len`。统计条目数的唯一办法是用 `Range` 走一遍：

```
n := 0
m.Range(func(key, value any) bool {
	n++
	return true
})
```

但 `Range` **不给你快照**。它遍历的是当前活的结构（后面会看到）。如果遍历过程中别的 goroutine 存了或删了某个 key，你可能看到也可能看不到它；而你拿到的某个 key 的值，可能来自遍历中的任意时刻。

用 `for range` 遍历普通 `map[K]T`，或者用 `Range` 方法遍历 `sync.Map` 时，key 的顺序有几个有趣的细节。

每个 `sync.Map` 在首次使用时都会选一个随机的哈希种子。种子会影响每个 key 的哈希，所以两张含相同 key 的 map 会把它们放在存储里的不同位置。普通 `map[K]T` 思路也一样。

如果我们通过 `Range` 方法观察它们的顺序，可能是这样：

```
sync.Map #1: [6 3 5 1 2 4 0 7]
sync.Map #2: [2 6 3 1 5 4 0 7]
sync.Map #3: [6 5 1 0 2 4 7 3]
```

不同 `sync.Map` 值之间的顺序就是这样变化的。那么如果是**同一个** `sync.Map` 反复遍历呢？`Range` 的顺序依然**未定义**（和普通 map 一样），但当前实现会让它看起来是稳定的。

下面是对比 `sync.Map.Range` 与普通 map 的 range：

```
sync.Map    [7 2 6 0 3 5 1 4]   [7 2 6 0 3 5 1 4]   [7 2 6 0 3 5 1 4]
plain map   [5 6 7 0 1 2 3 4]   [3 4 5 6 7 0 1 2]   [4 5 6 7 0 1 2 3]
```

内置 `map` 每次 `range` 循环都会选随机的起始偏移，所以迭代顺序更容易变化。相比之下，`sync.Map.Range` 总是从 0 到 15 依次遍历子槽位。如果存储结构没变，重复调用可能返回同一顺序。

这个行为**不属于** `sync.Map` 的契约，它是内部细节。插入、删除与并发更新都会改变 `Range` 读到哪些条目、以及在什么时刻读到。我们绝不该写出依赖任一 map 类型顺序的代码。

另外，每一次调用本身是安全的，但 `sync.Map` 不会把多次调用变成一次事务。如果 `Clear` 与 `Store` 同时发生，`Store` 可能被丢掉——`Clear` 是通过换上一张新的空 map 来一次性丢掉整张 map 的。

并发的 Store 与 Clear。

如果 `Store` 先开始，它可能读到了当前的存储。`Clear` 紧接着跑，把那块存储换成了新的空存储。`Store` 调用正常返回，但它完成了写入，写进的是那块已经被丢弃的存储。

`sync.Map` 通常比普通 map 更占内存。为了量化差异，我们在插入任何条目之前记录堆使用量，再在每张 map 里插入同样数量的 `int` key 与 value 之后记录一次。

每次测量前都跑 GC，清掉无关垃圾。减去起始堆大小后，就得到每张填满的 map 大致新增了多少内存：

每张 map 新增的堆内存。

普通 map 把 `int` 的 key 与 value 一起存在槽位数组里。到 100 万条目时，这些数组用掉 36.1 MiB。`sync.Map` 为每一对 key-value 单独分配一个对象、通过 `any` 存两者，还要构建包含子指针与互斥锁的 trie 节点。这些分配把它的总量推到 115.9 MiB。

当然，两种 map 的实际开销还取决于 key / value 类型、条目数与 Go 版本。在这些测量中，`sync.Map` 用的内存大约是普通 map 的 3 到 5 倍。

公平地说，有两件事可以让 `sync.Map` 值得考虑：

1. 它提供了 `LoadOrStore`、`CompareAndSwap` 这类「一次调用即原子」的操作。普通 map 需要你自己在「读 + 写」这一组合外面加锁。
2. 当共享互斥锁确实是瓶颈时，`sync.Map` 可能有帮助——但你应该先测量。仅凭「并发安全」这一点不足以选它，因为带锁的普通 map 也是安全的，而且通常代码更简单。

## 4. 公开类型现在非常小

到这里，从外部看我们已经有了完整图景。本文剩下的部分要打开 `sync.Map`，跟着内部发生的事情走。

公开类型是：

```
package sync

type Map struct {
	_ noCopy
	m isync.HashTrieMap[any, any]
}
```

第一个字段 `_ noCopy` 只是为了让 `go vet` 在你误复制 `sync.Map` 时给出警告：

```
var a sync.Map
b := a // assignment copies lock value to b: sync.Map contains sync.noCopy
```

*另见 [Go 如何用 sync.noCopy 检测结构体复制](https://func25.dev/posts/go-sync-nocopy/)。*

第二个字段 `m isync.HashTrieMap[any, any]` 才是我们关心的。它装着 map 里的每一个 key 与 value，而整个 hash trie 就活在它的类型里。`isync` 是 `internal/sync` 的别名。

`HashTrieMap` 最初是为 `unique` 包创建的。后来 Go 计划把它复用到 `sync.Map`，它就搬到了 `internal/sync`。

现在看那个字段背后的具体类型。它是一个泛型结构体：

```
type HashTrieMap[K comparable, V any] struct { ... }
```

所以内部类型**可以**持有具体的 key 与 value 类型。那为什么 `sync.Map` 把它实例化成 `isync.HashTrieMap[any, any]`？

如果 `sync.Map` 能用具体的 key / value 类型而不是 `any`，

- `Load` 就能返回真实类型的值，调用方不需要类型断言。
- trie 也能直接以那些类型存储 key 与 value，避免接口装箱——而上文的内存开销里就有装箱的贡献。

API 本可以长这样：

```
var prices sync.Map[string, int]
prices.Store("pizza", 9)
price, ok := prices.Load("pizza") // price is an int
```

问题在于 `sync.Map` 是在 Go 有泛型之前加入的。Go 不能直接把它换成 `sync.Map[K, V]`，因为 `var m sync.Map` 这样的既有代码会编译不过——那会违反 Go 1 兼容性承诺。

有两个有趣的思路可以解决这个问题：

- 提议中的 [`sync/v2`](https://github.com/golang/go/issues/71076) 包会提供一个全新的泛型 API。
- 另一场关于[默认类型参数](https://github.com/golang/go/discussions/48287)的讨论，考虑在未指定类型时让 `sync.Map` 等价于 `sync.Map[any, any]`。

回到 `sync.Map`。每个公开方法都直接委托给内部 map：

```
func (m *Map) Load(key any) (value any, ok bool) {
	return m.m.Load(key)
}

func (m *Map) Store(key, value any) {
	m.m.Store(key, value)
}

func (m *Map) Delete(key any) {
	m.m.Delete(key)
}
```

因此，理解当前的 `sync.Map`，就是理解 `internal/sync.HashTrieMap`。

在读那个类型之前，我们得先知道 trie 是什么。

## 5. 从 trie 到 hash trie

trie 把 key 拆成更小的片段，每个片段用一层树来表示。查找按顺序读这些片段，在每一层选一个子节点。这里每个片段是一个字符：

带共享前缀的字符串 trie。

要找 `"cat"`，查找依次读 `c`、`a`、`t`。要找 `"can"`，它读 `c`、`a`，然后失败，因为没有 `n` 子节点。

但字符串并不是这里重点。关键在于每一层取的是「被查找对象的下一个片段」。一个片段可以是

- 一个字符，
- 一组字符，
- 一个字节，
- 一个比特，
- **一组比特**，
- ……

最后那个就是 hash trie 用的。它不是在 key 上走，而是在 **key 的哈希**上走。

### 什么是 hash trie？

`sync.Map` 用一棵 hash trie 存它的 key。在 Go 里，这棵树有一个根，随着树生长在下面添加更多节点。内部的 `HashTrieMap` 直接存根指针：

```
type HashTrieMap[K comparable, V any] struct {
	inited   atomic.Uint32
	initMu   Mutex
	root     atomic.Pointer[indirect[K, V]]
	...
	seed     uintptr
}
```

你可能注意到，`root` 是一个指向 `indirect[K, V]` 节点的原子指针。这个 indirect 节点类型我们稍后解释。每次查找都先加载这个指针，然后用哈希在每一层选一个子节点：

hash trie 的根。

查找先从 key 算出一个 64 位哈希，然后把哈希切成 4 位一组。第一组选根的子节点，之后每一组选下一层的子节点。

假设我们要查找 key `"cat"`，它的哈希是这样的：

一个 64 位哈希，按 4 位分组。

4 位有 16 种可能值，从 `0000` 到 `1111`，所以每一组是 0 到 15 的数字。因此树**永远不会超过 16 层**。

为什么每个节点是 16 个子节点，而不是更少或更多？

源码注释说 16 个是 `Load` 性能的**甜点**。用更少的子节点会让性能下降 50% 甚至更多；而把节点加到 32 个子节点只提升了约 1%。因此从 16 变到 32 会让每个子节点数组翻倍，却几乎换不来额外性能。

`"cat"` 的第一组是 `1011`，十进制等于 11。于是查找读根节点下的第 11 号子节点，找到了 `"cat"` 条目，不需要再下一层：

第一组哈希选中第 11 号子节点。

第 11 号子节点上的节点叫作*条目节点（entry node）*，它同时存着 key `"cat"` 与它的值。

假设我们还想存一对以 `"dog"` 为 key 的数据。它的哈希也以 `1011` 开头，与 `"cat"` 相同，于是选中同一个子槽位：

冲突的子槽位扩展成 indirect 节点。

map 不能把两个 key 放在同一个槽位里，所以它在那里放一个新节点，把两个条目都下沉一层。这个新节点叫 *indirect 节点*：它持有子指针，而不是 key 与 value。

它们的第二组哈希不再选中同一个子节点了：`"cat"` 用 `1001` 选第 9 号，而 `"dog"` 用 `0110` 选第 6 号。

如果第二组还是选中同一个子节点，map 就需要再加一个 indirect 节点去检查第三组。它会一直加 indirect 节点，直到这些 key 选到不同的子节点为止。

现在看 Go 源码里怎么表示这些节点。两种节点都以同一个头部开头：

```
type indirect[K comparable, V any] struct {
	node[K, V]
	...
}

type entry[K comparable, V any] struct {
	node[K, V]
	...
}

type node[K comparable, V any] struct {
	isEntry bool
}
```

`isEntry` 告诉 map 这个节点是 indirect 节点还是条目节点。两个具体结构体都把这段共享头部放在最前面。indirect 节点随后提供 16 个子槽位，对应 4 位哈希组能表示的每个值：

```
type indirect[K comparable, V any] struct {
	node[K, V]
	dead     atomic.Bool
	mu       Mutex
	parent   *indirect[K, V]
	children [16]atomic.Pointer[node[K, V]]
}
```

条目节点包含一个 key 与它的值，查找时用它来校验 key 并返回存着的值：

```
type entry[K comparable, V any] struct {
	node[K, V]
	overflow atomic.Pointer[entry[K, V]]
	key      K
	value    V
}
```

那如果两个不同 key 的**完整哈希相同**这种罕见情况呢？16 个 4 位组全都一样，每一层都为两个 key 选中同一个子节点。到第 16 组之后，map 已经没有哈希位可用来再建一层 indirect 节点了。

这就是条目节点里我们还没解释的 `overflow` 字段的职责：

```
type entry[K comparable, V any] struct {
	node[K, V]
	overflow atomic.Pointer[entry[K, V]]
	key      K
	value    V
}
```

子槽位指向一个条目，它的 `overflow` 字段指向下一个哈希相同的条目：

完整哈希冲突时的 overflow 链表。

恭喜你读到这里。hash trie 的主要思路已经讲完，现在可以看每个 `sync.Map` 操作在并发下如何读写它。

下图概括 hash trie 的两类节点与它们的关系：

```
                    root (indirect)
              ┌──────────────────────────────┐
              │ dead  mu  parent             │
              │ children[0..15]              │
              └───┬──────┬──────┬──────┬─────┘
        index 6   │      │ ...  │      │  index 11
                  ▼      ▼      ▼      ▼
            ┌─────────┐        ┌──────────────┐
            │ entry   │        │ indirect     │  ← 同级再冲突则下沉
            │ key     │        │ children[16] │
            │ value   │        └───┬──────┬───┘
            │ overflow│            │      │
            └────┬────┘            ▼      ▼
                 ▼              entry   entry
            ┌─────────┐        (index9) (index6)
            │ entry   │  ← 完整 64 位哈希相同
            │ key     │
            │ value   │
            └─────────┘

  每个 4 位哈希组 = 一次子节点选择；最多 16 层
```

## 6. 各个操作是怎么工作的

大多数 `sync.Map` 方法都先找到某个 key 对应的子节点，再做该操作特有的工作。`Clear` 与 `Range` 是例外，它们走单独的路径，因为两者都不是从某个 key 出发。

### Load

我们可以沿用前面 `"cat"` 与 `"dog"` 存在同一个 indirect 节点下的例子。下图展示 `Load("cat")` 的完整流程。既然我们已经「掌握」了 hash trie，它应该看起来很熟悉：

经两层 trie 的 Load("cat")。

如果选中的子节点是 `nil`，key 不在 map 里，`Load` 返回零值与 `false`。如果子节点里是**别的** key，`Load` 就一个个检查 overflow 条目。

下面是 `Load` 的完整形态，语法略有简化：

```
func (ht *HashTrieMap[K, V]) Load(key K) (value V, ok bool) {
	// lazy init
	ht.init()
	// Get the hash of the key using this sync.Map's seed.
	hash := ht.keyHash(unsafe.Pointer(&key), ht.seed)

	i := ht.root.Load()
	hashShift := 8 * goarch.PtrSize
	for hashShift != 0 {
		// The next four bits are read from the hash and used as a child index.
		hashShift -= 4
		index := (hash >> hashShift) & 15
		n := i.children[index].Load()

		// A nil child means that the key is missing from the map.
		if n == nil {
			return *new(V), false
		}
		if n.isEntry {
			// Compare the actual key and check overflow entries.
			return n.entry().lookup(key)
		}

		// An indirect node continues at the next trie level.
		i = n.indirect()
	}
	panic("ran out of hash bits")
}
```

*如果你不想逐行跟，注释已经足够看懂流程。下面会逐部分解释。*

`Load` 以 `init()` 开头，与大多数 hash trie 操作一样。这是惰性初始化：首次使用时才创建 trie 状态，这也是我们可以直接使用 `sync.Map` 零值、不必自己初始化的原因。

```
var m sync.Map

m.Store("cat", 31) // Store directly without panicking
value, ok := m.Load("cat")
```

接下来是主体部分。同一套流程可以写成在每一层 trie 都适用的可复用步骤：

Load 中重复的步骤。

在 4 位哈希组把我们带到条目节点之后，我们仍需确认它装的确实是请求的那个 key。

对 `n.entry().lookup(key)` 的调用执行这次相等性检查（`==`）。它先从子槽位里的条目开始，沿着 overflow 链表往下走，直到找到匹配的 key 或走到尽头。匹配则返回存着的值与 `true`；走到尽头则返回零值与 `false`。

`Load` 在读取时**不获取节点互斥锁**。它唯一可能拿的全局锁是首次惰性初始化时的 `initMu`。因此并发的 `Load` 调用可以同时运行。

所以 `Load` 运行时，写者可能正持着节点锁更新某个子指针，但 `Load` 既不在意、也不等待那把锁：

子指针的原子发布。

`Load` 原子地读取每个子指针：它要么看到旧指针，要么看到新指针，绝不会看到写了一半的指针。即使另一个写者已经把指针从 map 里替换掉，读取这个指针依然是安全的。

接下来看 `Store` 如何发布新的指针。

### Store

公开的 `sync.Map.Store` 最终会到这个内部方法：

```
func (ht *HashTrieMap[K, V]) Store(key K, new V) {
	_, _ = ht.Swap(key, new)
}
```

这里的 `Swap` 必须处理两种可能：

- key 存在，替换它的值并返回旧值。
- key 不存在，插入它。

写者先在**无锁**状态下走一遍 trie，停在一个 `nil` 子节点或一个条目上：

```
for {
	i = ht.root.Load()
	hashShift = 8 * goarch.PtrSize

	// find the node for the key
	for hashShift != 0 {
		...
	}

	// Lock the parent and check the child again.
	i.mu.Lock()
	n = slot.Load()
	if (n == nil || n.isEntry) && !i.dead.Load() {
		break
	}
	i.mu.Unlock()
}
```

`for hashShift != 0 {}` 这个循环我们在 `Load` 里讲过：它遍历 trie 找到条目节点，这里不再重复。写者随后只锁住**包含选中子指针的那个 indirect 节点**，而不是 map 里的每一个节点。

下图示意这种局部加锁：

- 更新 A 锁 `root.mu`。
- 更新 B 或 C 锁 `X.mu`。
- 更新 D 锁 `Y.mu`。

写者锁定直接父节点。

因此，对 B 与 C 的更新必须依次进行，因为它们共享 `X.mu`；而对 B 与 D 的更新使用不同的互斥锁，可以同时进行。

然而，在搜索循环（`for hashShift != 0`）与锁住 indirect 节点（`i.mu.Lock()`）之间有一个窗口期。另一个写者可能在这个窗口里更新了选中的子节点。如果子节点变了，搜索循环的结果就过期了：

取得父锁后重新校验。

所以上图中的写者 A 不能继续使用它先前读到的指针，对吧？它已经「过时」了。

写者 A 在取得锁之后通过 `slot.Load()` **重新加载**槽位。如果选中的子节点现在是个 indirect 节点，或者它的父节点被标记为 `dead`，写者就从根重新开始。

这也是上面那段代码有外层循环的原因：

```
for {
	// find the node for the key
	for hashShift != 0 {
		...
	}

	// Lock the parent and check the child again.
	i.mu.Lock()
	n = slot.Load()
	if (n == nil || n.isEntry) && !i.dead.Load() {
		break
	}
	i.mu.Unlock()
	...
}
...
```

只有当子节点是 `nil` 或条目节点、并且父 indirect 节点还没被标记为 `dead`（已删除）时，它才会继续往下走。

在插入、更新与删除操作里我们都会看到同样的模式：写者在无锁状态下读取、锁住直接父 indirect 节点、再次检查节点状态，然后修改并发布更新。

当 key 存在时，map 先检查选中槽位里的条目，再检查它的 overflow 条目。找到匹配的 key 后，它创建一个带新值的*替换（replacement）*条目，并发布更新后的链表：

```
newEntry, old, swapped := oldEntry.swap(key, new)
if swapped {
	slot.Store(&newEntry.node)
	return old, true
}
```

什么叫「替换」？

在不改动周围 overflow 链表的情况下替换条目。

替换意味着 map **不修改**已有条目里的值。相反，它新建一个 key 相同、值更新的条目。读者可能仍持有旧条目，而旧条目依旧按预期工作。

如果槽位是 `nil`，插入就更直接：

```
newEntry := newEntryNode(key, new)
if oldEntry == nil {
	slot.Store(&newEntry.node)
}
```

条目在被原子存储发布之前已经完整初始化。

但如果写者把整条 overflow 链表检查完仍然找不到 key 呢？这时 `Swap` 是在插入新 key，所以槽位必须同时容纳已有条目和新条目，对吧？此时 `Swap` 需要：

- 一个 indirect 节点，成为包含旧条目与新条目子树的根，或者

  把条目扩展成 indirect 节点。
- 当旧条目与新条目的完整 64 位哈希相同时，用一条 overflow 链表——新条目成为链表头。

  完整哈希冲突变成 overflow 链表。

### LoadOrStore 与比较类操作

`LoadOrStore`、`CompareAndSwap` 与 `CompareAndDelete` 的工作方式与 `Store` 类似。它们使用同样的四步写入流程：

1. 无锁搜索 trie。
2. 锁住选中槽位的直接父节点。
3. 重新读取槽位，确认它仍然有效。
4. 用原子指针存储发布替换。

区别在于第 3 步在改动槽位之前检查的条件：

- `LoadOrStore` 只在 key 仍然缺失时才存新值。如果别的写者先存了这个 key，它就干脆返回那个值。
- `CompareAndSwap` 接收期望的当前值 `old`。只有当 key 存在、且当前值仍与该期望一致时，才替换。
- `CompareAndDelete` 使用与 `CompareAndSwap` 相同的条件，但是**删除**条目而不是替换它的值。

虽然这些名字描述的是两个动作，它们把检查与更新合成了一个原子操作。父 indirect 节点上的互斥锁阻止另一个写者在这两步之间改动槽位。

### Delete

`Delete` 只是 `LoadAndDelete` 的包装。它忽略两个返回值：被删除的值，以及表示 key 是否存在的 `loaded` 布尔值：

```
func (ht *HashTrieMap[K, V]) Delete(key K) {
	_, _ = ht.LoadAndDelete(key)
}
```

与 `Store` 一样，`LoadAndDelete` 也走上面描述的四步。如果在锁住父节点、重新检查槽位之后发现 key 不存在，它就返回 `false` 且不改动 trie。当 key 仍然存在时，删除有三种情况：

1. **indirect 节点里还有其他子节点，或者它本身就是根。**

   map 清掉选中的子指针然后停下。非根的 indirect 节点可能被留下只有一个子节点，而根即使 16 个子指针全为 `nil` 也依然保留。
2. **非根 indirect 节点变空。**

   此时 `LoadAndDelete` 仍持有这个空节点的锁。它锁住父节点、把空节点标记为 `dead`、从父节点里清掉指向它的指针，然后解锁空节点。父节点保持加锁，因为它自己也可能需要被剪掉。

   

   移除空的 indirect 节点。

   如果上一层父节点也变空，同样的过程向上重复。剪枝会停在一个仍有子节点的 indirect 节点或根上。
3. **overflow 链表里还有其他条目。**

   map 原子地把子指针替换为链表的剩余部分，然后停下，因为这个子节点并不为空。

   

   删除第一个 overflow 条目。

让我意外的是：当一个 indirect 节点只剩下一个条目节点时，Go **不会**把这个条目提升上来替换那个 indirect 节点。

如果 `Store` 与 `Delete` 竞争会怎样？`Store` 可能在 `Delete` 把某个 indirect 节点从 trie 中移除之前，读到了指向它的指针。

并发删除之后的 Store 重试。

这只是个小测验，考考记忆。答案就在上面第二个要点里：

- 当 `Store` 在等这个节点的互斥锁时，`Delete` 把节点标记为 `dead`、从父节点清掉指针、并解锁该节点。
- `Store` 随后取得互斥锁并再次检查节点。`dead` 标志告诉 `Store`：它那个旧指针已经不属于当前 trie，于是它解锁节点并从当前根重试。

### Clear

`Clear` 不会遍历 trie 逐个移除条目节点。它创建一个新的空根，并替换当前的根指针：

```
func (ht *HashTrieMap[K, V]) Clear() {
	ht.init()
	ht.root.Store(newIndirectNode[K, V](nil))
}
```

`newIndirectNode(nil)` 创建一个 16 个子指针全为 `nil` 的根。随后原子的 `root.Store` 把这个节点设为新根。

并发操作可能在 `Clear` 替换根之前已经加载了旧的根。那个操作仍可以用旧节点完成，因为这些指针依然有效。旧 trie 从 map 上不可达了，只要没有 goroutine 还持有其中某个指针，Go 的垃圾回收器就能回收它。

已存条目数不影响 `Clear` 的工作量，所以这个方法本身是 O(1)。

### Range

`Range` 加载一次当前根，并把它传给 `iter`：

```
func (ht *HashTrieMap[K, V]) Range(yield func(K, V) bool) {
	ht.init()
	ht.iter(ht.root.Load(), yield)
}
```

这就是字面意义上的深度优先搜索（DFS）。在每个 indirect 节点上，`iter` 从索引 0 到 15 依次读子节点。指向另一个 indirect 节点的子节点会触发递归调用，那次调用会读完整个分支，主循环才移到下一个子节点。

当子节点指向条目节点时，`iter` 把它的 key 与 value 交给回调，然后读取它 overflow 链表上的所有条目：

```
func (ht *HashTrieMap[K, V]) iter(
	i *indirect[K, V],
	yield func(key K, value V) bool,
) bool {
	for j := range i.children {
		n := i.children[j].Load()
		if n == nil {
			continue
		}
		if !n.isEntry {
			if !ht.iter(n.indirect(), yield) {
				return false
			}
			continue
		}
		for e := n.entry(); e != nil; e = e.overflow.Load() {
			if !yield(e.key, e.value) {
				return false
			}
		}
	}
	return true
}
```

`Range` 既不锁节点，也不在调用回调之前复制所有条目，所以另一个 goroutine 可以在 `Range` 读 trie 的同时插入、更新、删除或清空。

某个子节点可能在并发改动之前被读到，另一个可能在改动之后被读到。因此同一次调用里，回调收到的值可能来自不同时刻。

无论我们拿到什么顺序，公开 API 保证：**每个 key 的回调最多被调用一次**。

下图对比旧实现与 hash trie 的实现差异：

```
  旧实现（Go < 1.24）                    当前实现（Go 1.24+）
  ┌────────────────────────┐             ┌────────────────────────┐
  │ read map（无锁快路径） │             │ root → indirect 树     │
  │  ────────────────────  │             │  ────────────────────  │
  │ dirty map（一把 mutex）│             │ 每个 indirect 节点一把 │
  └───────────┬────────────┘             │ 独立 mutex             │
              │                          └───────────┬────────────┘
              │ miss 计数达到 dirty 大小             │
              ▼                                      ▼
  ┌────────────────────────┐             ┌────────────────────────┐
  │ dirty 整体提升为 read  │             │ 原子读写子指针         │
  │ （拷一遍全部活条目）   │             │ 删除即剪枝，无提升过程 │
  └────────────────────────┘             └────────────────────────┘
```

## 内部实现告诉了我们什么

hash trie 的源码直接说明了它的首要优先级：

实现是围绕「频繁的 Load」设计的。

代码现在能解释这句话了：

- `Load` 对 key 做哈希，沿原子指针前进，既不取节点互斥锁，也不分配新的 trie 节点。
- `Store` 要做的事更多：搜索条目、锁住父 indirect 节点、再次读取子节点，还可能要分配一个条目或另一个 indirect 节点。并发结构变化还可能迫使它从根重试。

因此，读密集的负载是 `sync.Map` 最轻松的场景，因为 `Load` 避免了共享锁上的争用。

但写密集的负载也并非自动就不合适。落在**不同** indirect 节点上的写入可以使用不同的互斥锁，所以多个 goroutine 可以同时更新这棵树。当然，不同的 key 并不保证不同的锁，这一点前面讨论过。

普通 map 配 `RWMutex` 的开销正好相反：查找直接简单，但每个操作都用同一把锁。并发度低时这个设计可能更便宜，因为它避免了

- trie 遍历，
- 原子子指针，
- 额外的节点分配。

Go 自带的 benchmark 会把 `sync.Map` 与 `RWMutexMap` 做对比。下面这些结果来自 Apple M4 Pro，使用 benchmark 的并行 runner：

```
go test sync -run='^$' \
  -bench='BenchmarkMap(SwapCollision|SwapMostlyHits)$' \
  -benchmem -benchtime=200ms -count=1 -cpu=1,8
```

`Memory` 列先是 `RWMutexMap`，再是 `sync.Map`。

| Swap 模式 | CPU 数 | `map + RWMutex` | `sync.Map` | 内存 |
| --- | --- | --- | --- | --- |
| 反复更新同一个 key | 1 | 19.43 ns/op | 28.99 ns/op | 0 / 48 B/op |
| 反复更新同一个 key | 8 | 101.5 ns/op | 124.4 ns/op | 0 / 48 B/op |
| 绝大多数命中，每 1,024 次一次未命中 | 1 | 35.35 ns/op | 58.90 ns/op | 12 / 60 B/op |
| 绝大多数命中，每 1,024 次一次未命中 | 8 | 195.1 ns/op | 32.87 ns/op | 12 / 60 B/op |

在同一个 key 的测试里，两张 map 都只能一次一个地处理写入，因为每个 goroutine 都在更新同一个 key。

`sync.Map` 要新建条目并走 hash trie，所以在 1 CPU 和 8 CPU 下 `RWMutexMap` 都更快。

第二个 benchmark 叫 `SwapMostlyHits`。map 一开始有 key `0` 到 `1022`，benchmark 按 1,024 次操作一个周期循环：

- 前 1,023 次用这些已存在的 key 之一调用 `Swap`，所以每次都能在 map 里找到 key。
- 最后一次用一个新 key 调 `Swap`，所以 map 必须插入一个新条目。benchmark 立刻删掉这个 key。于是下一轮开始时仍是同样那 1,023 个 key。

这就构成每 1,023 次命中一次未命中。

这个「多数命中」的测试如预期地改变了结果：

- 1 CPU 下 `RWMutexMap` 胜出，因为它的单锁没有竞争 goroutine。
- 8 CPU 下，那把锁把更新与偶发的插入删除都串行化了。

hash trie 可以并发更新不同的 indirect 节点，所以在这个特定负载里 `sync.Map` 吞吐高得多。

这些 benchmark 并不能证明哪张 map 在所有场景都更快，但它们说明你的 benchmark 必须把真实应用的关键要素测对：goroutine 数量、key 分布、map 规模、应用调用 `Load` / `Store` / `Delete` 的频率等等。

## 加餐：旧的 sync.Map 有什么问题？

在 Go 1.24 之前，`sync.Map` 使用两张原生 map：

- `read` map 负责无锁快路径，
- `dirty` map 在一把 mutex 后面存放较新的条目。

流程简化如下：

1. `Load` 先查 `read`。
2. 如果那里没有这个 key，但 `dirty` 里可能有更新的 key，`Load` 就取得 mutex、查 `dirty`，并给未命中计数器加一。
3. 一旦未命中次数达到 `dirty` 的大小，整个 `dirty` map 就成为新的 `read` map。

在未命中次数把 dirty 提升上来之前，新 key 走的是加锁路径。

这个设计在「一个 key 写一次、读很多次」时表现特别好：已经在 `read` 里的 key 可以无锁加载。问题不在于每个操作都要拿 mutex，额外的开销出现在 key 被频繁添加或删除的时候：

- 新 key 会一直留在 `dirty` 里，直到下一次提升。这期间加载这个 key 都需要同一把 mutex。
- 创建新的 `dirty` map 需要把 `read` 里所有未删除条目拷到另一张原生 map。
- 被删除的条目可能一直留在 `read` 里，直到后续某次提升。原生 map 也可能保留已不再使用的槽位内存。
- 修改互不相关 key 的写者，在需要 `dirty` map 时仍可能要等同一把 mutex。

hash trie 不再同时使用 `read` 与 `dirty` 两张 map。加载会立即沿原子子指针前进；会改变 trie 的写入只锁最近的 indirect 节点；如果删除导致节点变空，Go 可以把这些节点从该 key 的路径上移除。这里没有 `dirty` map、没有未命中计数器、也没有提升阈值。写到不同分支还能使用不同的节点锁。

这并不意味着 hash trie 总是更快。旧实现里命中 `read` 非常便宜；hash trie 必须走节点、加载原子指针，有时还要分配新节点。真正的区别是：新 key 不再等待 `dirty` 提升，而写到不同分支时也不总是共享同一把 mutex。

> 💡 **译注**：这里的 hash trie 与函数式语言里的 HAMT（Hash Array Mapped Trie）思路相近但不完全相同——Go 的实现用的是**定宽 16 路数组 + 每个节点一把 mutex + 原子子指针**，靠「原地加锁更新」而不是路径复制来实现并发安全。因此它既不是纯粹的持久化数据结构，也不需要像 HAMT 那样写时复制整条路径。另一点值得注意：`sync.Map` 的零值可用来自 `ht.init()` 的惰性初始化，而「不可复制」由 `noCopy` 在 `go vet` 层面保证。

## 源码引用

- [`src/sync/map.go`](https://go.dev/src/sync/map.go)
- [`src/internal/sync/hashtriemap.go`](https://go.dev/src/internal/sync/hashtriemap.go)
- [`src/sync/map_bench_test.go`](https://go.dev/src/sync/map_bench_test.go)
- [`sync.Map` 包文档](https://pkg.go.dev/sync#Map)
- [Go 1.24 发布说明](https://go.dev/doc/go1.24#syncpkgsync)
- [把 hash trie 设为默认实现的提交](https://github.com/golang/go/commit/aecb8faa91e2b40e3651ee93c8e70635ed367677)
- [移除旧实现的提交](https://github.com/golang/go/commit/e15a14c4ddcb7854ecb5fb2f6dc01e8933a11652)
- [替换旧实现的提案与 benchmark 讨论](https://github.com/golang/go/issues/70683)
- [Go 内存模型](https://go.dev/ref/mem)

## 我们是谁

我们是 VictoriaMetrics，一个提供开源、高可扩展且高性价比的监控、日志与追踪方案的团队，全球用户信赖我们以降低他们的可观测性成本。想了解更多，请查看 [VictoriaMetrics](https://docs.victoriametrics.com/)、[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 与 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [sync](https://victoriametrics.com/blog/tags/sync/)
- [map](https://victoriametrics.com/blog/tags/map/)
- [concurrency](https://victoriametrics.com/blog/tags/concurrency/)

---

## 总结

**关键结论**

- 最后一次用一个新 key 调 Swap，所以 map 必须插入一个新条目。benchmark 立刻删掉这个 key。于是下一轮开始时仍是同样那 1,023 个 key
- 用更少的子节点会让性能下降 50% 甚至更多；而把节点加到 32 个子节点只提升了约 1%
- indirect 节点随后提供 16 个子槽位，对应 4 位哈希组能表示的每个值

**行文脉络**

- 1. 从一个普通的 Go map 说起
- 2. sync.Map 提供了什么
- 3. 在你伸手拿 sync.Map 之前
- 4. 公开类型现在非常小
- 5. 从 trie 到 hash trie
- 6. 各个操作是怎么工作的
- 内部实现告诉了我们什么
- 加餐：旧的 sync.Map 有什么问题？

*（本段由正文结构与核心要点自动整理。）*
