# Go sync.Pool 及其背后的机制

> 原文标题：Go sync.Pool and the Mechanics Behind It
> 原文链接：https://victoriametrics.com/blog/go-sync-pool/
> 发布日期：2024-08-23

---


## 核心要点

- 池双端队列 - 8 个槽位
- 1. 当尾部的池双端队列被完全取空，它会从链表中移除，链中下一个池双端队列成为新的尾部
- 把 head 与 tail 索引打包进单个 64 位值，代码就能一次性更新两个索引，使该操作成为原子操作
- 队列中的实际数据存放在名为 vals 的环形缓冲区里，其大小必须是 2 的幂
- 此外，两个 writer 池 bufioWriter2kPool 与 bufioWriter4kPool 用来应对不同的写入需求

## 导读

池双端队列 - 8 个槽位；1. 当尾部的池双端队列被完全取空，它会从链表中移除，链中下一个池双端队列成为新的尾部；把 head 与 tail 索引打包进单个 64 位值，代码就能一次性更新两个索引，使该操作成为原子操作。全文分 7 个小节展开。

---

本文是 Go 并发处理系列的一部分：

- [Go sync.Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go sync.WaitGroup and The Alignment Problem](https://victoriametrics.com/blog/go-sync-waitgroup/)
- Go sync.Pool and the Mechanics Behind It（就是本文）
- [Go sync.Cond, the Most Overlooked Sync Mechanism](https://victoriametrics.com/blog/go-sync-cond/)
- [Go sync.Map: The Right Tool for the Right Job](https://victoriametrics.com/blog/go-sync-map/)
- [Understanding Go's sync.Map from API to Hash Trie](https://victoriametrics.com/blog/go-sync-map-hash-trie/)
- [Go Sync.Once is Simple… Does It Really?](https://victoriametrics.com/blog/go-sync-once/)
- [Go Singleflight Melts in Your Code, Not in Your DB](https://victoriametrics.com/blog/go-singleflight/)

在 [VictoriaMetrics 源码](https://github.com/VictoriaMetrics/VictoriaMetrics/)中，我们大量使用 `sync.Pool`，说实话，它非常契合我们处理临时对象（尤其是 byte buffer 或 slice）的方式。

它在标准库里也很常见。比如在 `encoding/json` 包中：

```
package json

var encodeStatePool sync.Pool

// An encodeState encodes JSON into a bytes.Buffer.
type encodeState struct {
	bytes.Buffer // accumulated output

	ptrLevel uint
	ptrSeen  map[any]struct{}
}
```

在这里，`sync.Pool` 用来复用 `*encodeState` 对象，这些对象负责把 JSON 编码进 `bytes.Buffer` 的过程。

与其每次用完后把这些对象丢掉（那只会给 GC 增加工作量），我们把它们放进池子（`sync.Pool`）里存起来。下次需要类似对象时，直接从池中取，而不必从零新建。

在 `net/http` 包里你也能找到多个 `sync.Pool` 实例，用来优化 I/O 操作：

```
package http

var (
	bufioReaderPool   sync.Pool
	bufioWriter2kPool sync.Pool
	bufioWriter4kPool sync.Pool
)
```

当服务端读取请求体或写响应时，它可以从这些池里快速取出预先分配好的 reader 或 writer，省掉额外的分配。此外，两个 writer 池 `bufioWriter2kPool` 与 `bufioWriter4kPool` 用来应对不同的写入需求。

```
func bufioWriterPool(size int) *sync.Pool {
	switch size {
	case 2 << 10:
		return &bufioWriter2kPool
	case 4 << 10:
		return &bufioWriter4kPool
	}
	return nil
}
```

好了，开场就到这里。

今天我们深入看看 `sync.Pool` 到底是什么、如何定义、如何使用、底层发生了什么，以及你可能想了解的其他一切。

顺便说一句，如果你想要更实战的内容，我们 Go 专家写过一篇好文章，讲我们在 VictoriaMetrics 中如何使用 `sync.Pool`：[Performance optimization techniques in time series databases: sync.Pool for CPU-bound operations](https://victoriametrics.com/blog/tsdb-performance-techniques-sync-pool/)

## 什么是 sync.Pool？

简单说，Go 中的 `sync.Pool` 就是一个存放临时对象、以便后续复用的地方。

但有个前提：你无法控制池中保留多少对象，而且你放进去的任何东西都可能在任何时刻被移除，没有任何预警——读完最后一节你就知道原因了。

好消息是，这个池是线程安全的，所以多个 goroutine 可以同时访问它。考虑到它属于 `sync` 包，这并不意外。

*「但我们为什么要费劲复用对象？」*

当你同时跑着大量 goroutine 时，它们经常需要类似的对象。想象一下并发地多次执行 `go f()`。

如果每个 goroutine 都创建自己的对象，内存占用会迅速上升，这会给 GC 带来压力，因为它必须在这些对象不再需要时把它们清理掉。

这就形成了一个循环：高并发导致高内存占用，高内存占用又拖慢 GC。`sync.Pool` 的设计初衷就是帮助打破这个循环。

```
type Object struct {
	Data []byte
}

var pool sync.Pool = sync.Pool{
	New: func() any {
		return &Object{
			Data: make([]byte, 0, 1024),
		}
	},
}
```

要创建一个池，你可以提供一个 `New()` 函数，当池为空时用它返回一个新对象。这个函数是可选的；如果你不提供，池为空时就只返回 `nil`。

在上面的代码中，目标是复用 `Object` struct 实例，特别是它内部的 slice。

复用 slice 有助于减少不必要的增长。

举例来说，如果这个 slice 在使用过程中增长到 8192 字节，你可以在放回池之前把它的长度重置为零。底层数组容量仍是 8192，所以下次你需要时，那 8192 字节可以直接复用。

```
func (o *Object) Reset() {
	o.Data = o.Data[:0]
}

func main() {
	testObject := pool.Get().(*Object)

	// do something with testObject

	testObject.Reset()
	pool.Put(testObject)
}
```

流程很清楚：你从池中取一个对象，使用它，重置它，然后放回池中。重置既可以发生在放回之前，也可以发生在取出之后，它不是强制的，但属于常见做法。

如果你不喜欢用类型断言 `pool.Get().(*Object)`，有几种方式可以避免：

1. 用一个专门函数从池中取对象：

```
func getObjectFromPool() *Object {
	obj := pool.Get().(*Object)
	return obj
}
```

2. 自己写一个泛型版本的 `sync.Pool`：

```
type Pool[T any] struct {
	sync.Pool
}

func (p *Pool[T]) Get() T {
	return p.Pool.Get().(T)
}

func (p *Pool[T]) Put(x T) {
	p.Pool.Put(x)
}

func NewPool[T any](newF func() T) *Pool[T] {
	return &Pool[T]{
		Pool: sync.Pool{
			New: func() interface{} {
				return newF()
			},
		},
	}
}
```

泛型包装让你能以更类型安全的方式使用池，避免类型断言。

只是要注意，它因为多了一层间接调用，会带来一点点额外开销。多数情况下这点开销微不足道，但如果你处在对 CPU 极其敏感的环境里，最好跑一下 benchmark，看看是否值得。

但这还没完。

### sync.Pool 与分配陷阱

如果你留意了前面许多例子（包括标准库中的），会发现我们存进池里的通常不是对象本身，而是指向对象的指针。

让我用一个例子解释原因：

```
var pool = sync.Pool{
	New: func() any {
		return []byte{}
	},
}

func main() {
	bytes := pool.Get().([]byte)

	// do something with bytes
	_ = bytes

	pool.Put(bytes)
}
```

我们用的是 `[]byte` 的池。一般情况下（虽然不总是），当你把一个值传入 interface 时，可能使该值被放到堆上。这里也一样，不只是 slice，任何你传给 `pool.Put()` 的非指针值都可能如此。

用逃逸分析检查一下：

```
// escape analysis
$ go build -gcflags=-m

bytes escapes to heap
```

这里我并不是说变量 `bytes` 搬到了堆上，我会说「bytes 的值通过 interface 逃逸到了堆上」。

要真正理解为什么会这样，我们需要深入逃逸分析的原理（也许另写一篇文章）。不过，如果我们传给 `pool.Put()` 的是指针，就不会有额外分配：

```
var pool = sync.Pool{
	New: func() any {
		return new([]byte)
	},
}

func main() {
	bytes := pool.Get().(*[]byte)

	// do something with bytes
	_ = bytes

	pool.Put(bytes)
}
```

再跑一次逃逸分析，你会看到它不再逃逸到堆上。想了解更多，Go 源码里有[一个示例](https://github.com/golang/go/blob/2580d0e08d5e9f979b943758d3c49877fb2324cb/src/sync/example_pool_test.go#L15)。

## sync.Pool 内部实现

在深入 `sync.Pool` 实际工作方式之前，值得先掌握 Go PMG 调度模型的基础，它正是 `sync.Pool` 如此高效的根基。

有一篇配有插图的好文章拆解了 PMG 模型：[PMG models in Go](https://blog.devtrovert.com/p/goroutine-scheduler-revealed-youll)

如果你今天偷懒，只想要一个简化版的总结，我帮你准备好了：

PMG 分别代表 P（逻辑 **p**rocessor）、M（**m**achine thread）与 G（**g**oroutine）。关键点是：每个逻辑处理器（P）同一时刻只能运行一个机器线程（M）。而一个 goroutine（G）要运行，必须绑定到某个线程（M）上。

PMG 模型

这归结为两个要点：

1. 如果你有 n 个逻辑处理器（P），只要有至少 n 个机器线程（M）可用，你就能并行运行最多 n 个 goroutine。
2. 在任意时刻，单个处理器（P）上只能运行一个 goroutine（G）。所以当 P1 忙于某个 G 时，其他 G 无法在该 P1 上运行，直到当前 G 被阻塞、执行完成，或发生其他情况把它让出来。

但关键在于：Go 中的 `sync.Pool` 并不是一个大池子，它实际上由若干个「本地」池组成，每个本地池绑定到 Go 运行时当时管理的某个特定处理器上下文（P）。

本地池

当一个运行在处理器（P）上的 goroutine 需要从池中取对象时，它会先检查自己 P 本地的池，然后才去别处找。

这是一个很聪明的设计选择，因为这意味着每个逻辑处理器（P）都有自己的一套对象可用。这减少了 goroutine 之间的争用，因为同一时刻只有一个 goroutine 能访问它所属 P 的本地池。

所以整个过程非常快，因为不存在两个 goroutine 试图同时从同一个本地池抓走同一个对象的可能。

### 本地池与伪共享（False Sharing）问题

前面我们提到「同一时刻只有一个 goroutine 能访问 P 本地池」，但实际情况要微妙一些。

看下面的图，每个 P 本地池实际上包含两个主要部分：共享池链（`shared`）和一个私有对象（`private`）。

每个 local 有两部分：private 与 shared

下面是 Go 源码中本地池的定义：

```
type poolLocalInternal struct {
	private any       
	shared  poolChain 
}

type poolLocal struct {
	poolLocalInternal
	pad [128 - unsafe.Sizeof(poolLocalInternal{})%128]byte
}
```

`private` 字段存放单个对象，且只有拥有这个 P 本地池的那个 P 才能访问它，我们称之为私有对象。

这样设计是为了让 goroutine 能快速拿到一个可复用对象（即私有对象），而无需碰任何 mutex 或同步技巧。换句话说，只有一个 goroutine 能访问自己的私有对象，没有别的 goroutine 与它竞争。

但如果私有对象不可用，这时就轮到共享池链（`shared`）出场了。

*「为什么会不可用？我以为只有一个 goroutine 能取走并放回私有对象，那谁在竞争？」*

好问题。

确实同一时刻只有一个 goroutine 能访问某个 P 的私有对象，但有个陷阱。如果 Goroutine A 取走了私有对象，然后被阻塞或被抢占，Goroutine B 可能开始在同一个 P 上运行。此时 Goroutine B 无法访问该私有对象，因为 Goroutine A 还占着它。

与简单的私有对象不同，共享池链（`shared`）要复杂一些。

所以 `Get()` 的流程可以简单想象成这样：

sync.Pool.Get()

*上图并不完全准确，因为它没有考虑 victim 池。*

如果共享池链也是空的，`sync.Pool` 要么创建一个新对象（前提是你提供了 `New()` 函数），要么直接返回 nil。顺便说一句，共享池内部还有一个 victim 机制，我们最后也会讲到。

*「等等，我看到 P 本地池里有个 `pad` 字段，那是干什么的？」*

看 P 本地池结构时，最扎眼的就是这个 pad 属性。它是 VictoriaMetrics 的 CTO [Aliaksandr Valialkin](https://x.com/valyala) 在[这个 commit](https://go-review.googlesource.com/c/go/+/40918) 中调整成现在这样的：

```
type poolLocal struct {
	poolLocalInternal
	pad [128 - unsafe.Sizeof(poolLocalInternal{})%128]byte
}
```

这个 `pad` 看起来有点奇怪，因为它不提供任何直接功能，但它实际上是为了防止现代多核处理器上可能出现的一个问题：伪共享（false sharing）。

要理解它为什么重要，我们得先看看 CPU 如何处理内存与缓存。所以准备好来一次不太浅的 CPU 内部机制之旅吧（不过别担心，我们会控制在可接受范围内）。

现代 CPU 使用一个叫 CPU cache 的部件来加速内存访问，这个缓存被划分为称为 cache line 的单元，通常存放 64 或 128 字节数据。当 CPU 需要访问内存时，它不会只取一个字节或一个字，而是加载整条 cache line。

这意味着如果两块数据在内存中挨得很近，它们可能落在同一条 cache line 上，即使它们在逻辑上是彼此独立的。

现在，在 Go 的 `sync.Pool` 语境下，每个逻辑处理器（P）都有自己的 `poolLocal`，它们存在一个数组里。如果 `poolLocal` 结构体小于一个 cache line 的大小，那么来自不同 P 的多个 `poolLocal` 实例就可能落在同一条 cache line 上。麻烦就从这里开始：如果两个运行在不同 CPU 核上的 P 同时访问各自的 `poolLocal`，它们可能无意中踩到彼此的脚。

即便每个 P 只操作自己的 `poolLocal`，这些结构体也可能共享同一条 cache line。

当一个处理器修改了某条 cache line 中的内容，**其他处理器缓存中的整条 cache line 都会被置为无效**，即使它们操作的是该 line 中不同的变量。这会因不必要的缓存失效与额外内存流量带来严重的性能损失。

带 cache line 的本地池

这就是 `128 - unsafe.Sizeof(poolLocalInternal{})%128` 的来历。

它计算出需要填充多少字节，使 P 本地池的总大小是 128 字节的整数倍。这种填充让每个 poolLocal 独占一条 cache line，从而避免伪共享，让一切运行得更快、真正无冲突。

### 池链与池双端队列

`sync.Pool` 中的共享池链由类型 `poolChain` 表示。

从名字你可能会猜它是双向链表，你猜对了。但有个转折：这个链表里的每个节点并不是一个可复用对象，而是另一种结构，叫池双端队列（`poolDequeue`）。

```
type poolChain struct {
	head *poolChainElt
	tail atomic.Pointer[poolChainElt]
}

type poolChainElt struct {
	poolDequeue
	next, prev atomic.Pointer[poolChainElt]
}
```

poolChain 的设计相当有策略性，下图说明了某些东西：

共享池链

当当前的池双端队列（链表头部那个）满了，就会创建一个新的双端队列，其大小是前一个的两倍。这个更大更新的池随后被加入链中。

看看 poolChain 结构体，你会发现它有两个字段：指针 `head *poolChainElt` 与原子指针 `tail atomic.Pointer[poolChainElt]`。

这两个字段揭示了机制如何运作：

- 生产者（拥有当前 P 本地池的那个 P）只向最新的池双端队列添加新条目，也就是我们说的**头部（head）**。因为只有生产者动头部，不需要锁或任何花哨的同步手法，所以非常快。
- 消费者（其他 P）从链表尾部的池双端队列取条目。因为可能有多个消费者同时弹取，对尾部的访问通过原子操作同步，以维持顺序。

共享池链：机制

但关键在这里：

1. 当尾部的池双端队列被完全取空，它会从链表中移除，链中下一个池双端队列成为新的尾部。而头部的情况略有不同。
2. 当头部的池双端队列没有条目了，它不会被移除，而是留在原地，等待新条目加入时被重新填充。

共享池链：清空尾部

现在来看看池双端队列的定义。顾名思义「dequeue」，它是一个双端队列。

不像普通队列只能在尾部添加、从头部移除，双端队列允许你在两端插入和删除元素。

它的机制其实和池链很像：设计上让一个生产者能从头部添加或移除条目，同时多个消费者能从尾部取条目。

```
type poolDequeue struct {
	headTail atomic.Uint64
	vals []eface
}
```

生产者（即当前 P）可以把新条目加到队列前端，或从前端取走条目。

与此同时，消费者只从队列尾部取条目。这个队列是无锁的，也就是说它不用锁来协调生产者与消费者，只用原子操作。

你可以把这个队列理解成一种环形缓冲区（ring buffer）。

*「什么是环形缓冲区？」*

环形缓冲区（circular buffer）是一种使用固定大小数组、以循环方式存储元素的数据结构。它被称为「环」，因为在某种意义上缓冲区的末尾会绕回来与开头相接，看起来就像一个圆。

池双端队列 - 8 个槽位

在我们讨论的池双端队列语境下，`headTail` 字段是一个 64 位整数，把两个 32 位索引打包进同一个值。

headTail atomic.Uint64

这两个索引就是队列的头部与尾部，用来跟踪数据在缓冲区中存储与访问的位置：

- **tail 索引**指向缓冲区中最旧条目的位置，当消费者（比如其他 goroutine）从缓冲区读取时，从这里开始并向后推进。
- **head 索引**是下一份数据将被写入的位置。新数据进来时放在这个 head 索引处，然后索引移动到下一个可用槽位。

*「但为什么？为什么不干脆用 head 和 tail 两个字段？」*

把 head 与 tail 索引打包进单个 64 位值，代码就能一次性更新两个索引，使该操作成为原子操作。

当两个消费者（或一个消费者与一个生产者）同时尝试从队列弹出条目时，这尤为有用。CompareAndSwap（CAS）操作 `d.headTail.CompareAndSwap(ptrs, ptrs2)` 确保只有其中一个成功，另一个失败并重试，从而在不用复杂锁的情况下保持秩序。

队列中的实际数据存放在名为 `vals` 的环形缓冲区里，其大小必须是 2 的幂。

这个设计选择让队列在到达缓冲区末尾时的环绕处理更容易。缓冲区中每个槽位是一个 `eface` 值，这是 Go 底层表示空接口（`interface{}`）的方式。

```
type eface struct {
	typ, val unsafe.Pointer
}
```

缓冲区中的一个槽位会一直处于「使用中」状态，直到两件事发生：

- tail 索引越过该槽位，意味着该槽位中的数据已被某个消费者消费。
- 访问过该槽位的消费者把它置为 nil，表示生产者现在可以复用它存新数据。

简而言之，池链把链表与环形缓冲区结合起来作为每个节点。当一个双端队列填满，就创建更大的新双端队列并链接到链头。这套结构能高效管理大量对象。

池链 - 池双端队列

现在，该深入流程了：对象如何被取出、放回，以及如何被自动回收。这也能解释 Go 对 sync.Pool 的那句说明：*「Pool 中存储的任何条目都可能在任何时间被自动移除，且不会收到通知。」*

## Pool.Put()

我们从 `Put()` 流程开始，因为它比 `Get()` 简单一些，而且它还牵扯到另一个过程：把 goroutine 固定（pin）到某个 P 上。

当 goroutine 对 `sync.Pool` 调用 `Put()` 时，它做的第一件事是尝试把对象存进当前 P 的本地池的私有槽位。如果该私有槽已被占用，对象就被推到池链的头部，也就是共享部分。

```
func (p *Pool) Put(x interface{}) {
	// If the object is nil, it will do nothing
	if x == nil {
		return
	}

	// Pin the current P's P-local pool
	l, _ := p.pin()

	// If the private pool is not there, create it and set the object to it
	if l.private == nil {
		l.private = x
		x = nil
	}

	// If the private object is there, push it to the head of the shared chain
	if x != nil {
		l.shared.pushHead(x)
	}

	// Unpin the current P
	runtime_procUnpin()
}
```

我们还没讲过 `pin()` 与 `runtime_procUnpin()`，但它们对 `Get()` 与 `Put()` 都很重要，因为它们确保 goroutine 在整个操作期间保持「钉在」当前 P 上。我的意思是：

从 Go 1.14 起，Go 引入了抢占式调度，也就是说如果某个 goroutine 在处理器 P 上运行太久（通常约 10ms），运行时可以暂停它，让其他 goroutine 有机会运行。

总体而言这对公平性与响应性有好处，但在处理 `sync.Pool` 时可能引发问题。

`sync.Pool` 中的 `Put()` 与 `Get()` 等操作假定 goroutine 在整个操作过程中停留在同一个处理器（比如 P1）。如果 goroutine 在操作中途被抢占，然后在另一个处理器（P2）上恢复，它正在使用的本地数据可能来自错误的处理器。

那么 `pin()` 做了什么？下面是 Go 源码中解释它的注释：

```
// pin pins the current goroutine to P, disables preemption and
// returns poolLocal pool for the P and the P's id.
// Caller must call runtime_procUnpin() when done with the pool.
func (p *Pool) pin() (*poolLocal, int) { ... }
```

基本上，`pin()` 在把对象放进池的期间临时禁用了调度器抢占该 goroutine 的能力。

虽然说「把当前 goroutine 钉到 P 上」，实际发生的是当前线程（M）被锁定到处理器（P）上，从而阻止它被抢占。结果就是运行在该线程上的 goroutine 也不会被抢占。

副作用之一是，如果你在运行时修改 `GOMAXPROCS(n)`（它控制 P 的数量），`pin()` 也会顺便更新处理器数量。不过那不是这里关注的重点。

sync.Pool.Put()

那共享池链呢？

当你需要往链上加条目时，操作会先检查链的头部。还记得 `head *poolChainElt` 指针吗？那是链表中最新的池双端队列。

根据情况，可能发生以下三种事：

1. 如果链的头部缓冲区是 `nil`，意味着链里还没有池双端队列，就创建一个初始缓冲区大小为 8 的新双端队列，条目随即放进这个全新的双端队列。
2. 如果链的头部缓冲区不是 `nil` 且没有满，条目就直接加到头部位置的缓冲区。
3. 如果链的头部缓冲区不是 `nil` 但已满（即 head 索引已绕一圈追上 tail 索引），就创建一个新双端队列，其缓冲区大小是当前头部的两倍。条目被放入这个新双端队列，池链的头部更新为指向它。

`Put()` 流程差不多就是这样。它相对简单，因为不涉及与其他处理器（P）的本地池交互，一切都在池链当前头部内完成。

## sync.Pool.Get()

乍看之下，`Get()` 函数和 `Put()` 很像。

它先把当前 goroutine 钉住到它的 P 上以防抢占，然后不用任何同步就从 P 本地池检查并抓取私有对象。如果私有对象不在，就检查共享池链并从链头弹出。

只有运行在当前 P 本地池上的 goroutine 能访问链头，这就是我们用 `popHead()` 的原因：

```
func (p *Pool) Get() interface{} {
	// Pin the current P's P-local pool
	l, pid := p.pin()

	// Get the private object from the current P-local pool
	x := l.private
	l.private = nil

	// If the private object is not there, pop the head of the shared pool chain
	if x == nil {
		x, _ = l.shared.popHead()

		// Steal from other P's cache
		if x == nil {
			x = p.getSlow(pid)
		}
	}
	runtime_procUnpin()

	// If the object is still not there, create a new object from the factory function
	if x == nil && p.New != nil {
		x = p.New()
	}
	return x
}
```

与 `Put()` 中的 `p.pin()` 不同，这里我们还拿到了 `pid`，即当前 goroutine 所运行在的 P 的 ID。我们在窃取（stealing）过程中需要它——如果快路径失败，就会用到。

快路径是指对象在当前 P 的缓存中可用。但如果这条路走不通，也就是私有对象与共享链头部都为空，慢路径（`getSlow`）就接管了。

在慢路径中，我们尝试从其他处理器（P）的缓存池中窃取对象。

窃取的思想是复用其他处理器缓存中可能闲置的对象，而不是从头创建新对象。如果另一个 P 的缓存池里有富余对象，当前 P 就可以把它们拿去用。

sync.Pool.Get() - 窃取过程

窃取过程基本就是循环遍历所有 P（除了当前的 `pid`），尝试从每个 P 的共享池链抓取一个对象：

```
for i := 0; i <int(size); i++ {
	l := indexLocal(locals, (pid+i+1)%int(size))
	if x, _ := l.shared.popTail(); x != nil {
		return x
	}
}
```

如我们之前所说，在 poolChain 中，提供者（当前 P）在头部推入与弹出，而多个消费者（其他 P）从尾部弹出。

所以 `popTail` 会看链表中最后一个池双端队列，并尝试从该双端队列末端抓取数据。

- 如果找到数据，窃取成功，数据被返回。
- 如果在该双端队列中没找到数据，tail 索引递增，该双端队列从链中移除。

这个过程持续进行，直到成功窃取到数据，或遍历完所有池链仍一无所获。

*「那如果窃取过程失败，它会用 `New()` 创建新对象吗？」*

还不完全是。

如果所有窃取尝试之后仍找不到数据，函数接下来会尝试从所谓的「victim」中取数据。这是一个与 `sync.Pool` 如何清理对象相关的新概念，我们下一节再细讲 victim 机制。

先简要复述目前讲到的内容。

sync.Pool.Get()

我们尝试用一切可能的方式抓取对象，如果什么都没有，最后才用 `New()` 创建新对象。若 `New()` 为 nil，就直接返回 nil。就这么简单。

在尝试过 victim 池之后，它会被原子地标记为空（不过并发访问仍可能从中取到数据）。后续的 Get() 操作会跳过检查 victim 缓存，直到它再次被填充。

那么，victim 池是什么？

## Victim 池

尽管 `sync.Pool` 的目的是更好地管理资源，它并没有给开发者提供直接清理或管理对象生命周期的工具。相反，`sync.Pool` 在后台处理清理，以避免无限制增长导致内存泄漏。

这种清理主要通过 Go 的垃圾回收器（GC）完成。

还记得我们讲过的 `pin()` 吗？原来 `pin()` 还有个副作用。每次 `sync.Pool` 第一次调用 `pin()` 时（或在 `GOMAXPROCS` 改变 P 数量之后），它会被加入 sync 包中一个叫 `allPools` 的全局 slice：

```
package sync

var (
	allPoolsMu Mutex

	// allPools is the set of pools that have non-empty primary
	// caches. Protected by either 1) allPoolsMu and pinning or 2)
	// STW.
	allPools []*Pool

	// oldPools is the set of pools that may have non-empty victim
	// caches. Protected by STW.
	oldPools []*Pool
)
```

这个 `allPools []*Pool` slice 跟踪你应用中所有活跃的 `sync.Pool` 实例。

每轮垃圾回收（GC）开始之前，Go 运行时会触发一个清理过程来清理 allPools slice。工作方式如下：

1. GC 启动前，它调用 `clearPool`，把 `sync.Pool` 中的所有对象（包括私有对象与共享池链）转移到所谓的 victim 区域。
2. 这些对象不会立刻被丢弃，暂时留在 victim 区域。
3. 同时，上一轮 GC 周期中就已存在于 victim 区域的对象，会在当前 GC 周期中被彻底清理。

或者你可能想看看源码：

```
func poolCleanup() {
	// Drop victim caches from all pools.
	for _, p := range oldPools {
		p.victim = nil
		p.victimSize = 0
	}

	// Move primary cache to victim cache.
	for _, p := range allPools {
		p.victim = p.local
		p.victimSize = p.localSize
		p.local = nil
		p.localSize = 0
	}

	// The pools with non-empty primary caches now have non-empty
	// victim caches and no pools have primary caches.
	oldPools, allPools = allPools, nil
}
```

但为什么需要 victim 机制？为什么清空池中所有对象要花最多两轮 GC？

`sync.Pool` 采用 victim 机制，是为了避免在 GC 周期刚结束就把池一下子彻底清空。如果池被一次性清空，会带来性能问题，因为任何新的对象请求都需要从头重建。所以先把对象移到 victim 区域，`sync.Pool` 就确保了在对象被彻底丢弃之前，还有一段缓冲期可以复用它们。

总结一下：`sync.Pool` 中的一个对象需要**至少** 2 轮 GC 才会被彻底移除。

对于 `GOGC` 值较低的程序来说，这可能是个问题——`GOGC` 控制 GC 运行以清理无用对象的频率。如果 `GOGC` 设得太低，清理过程可能过快移除未使用对象，导致更多缓存未命中。

最后一句：即使有了 `sync.Pool`，如果你面对极高并发且 GC 较慢，仍可能遇到更多开销。这种情形下，一个好办法是对 `sync.Pool` 的使用施加限流。

```
               Put(x)
                 │
                 ▼
        ┌─────────────────┐   private 空？   ┌──────────────┐
        │  pin() 到当前 P  │──────是────────▶│ private = x  │
        └────────┬────────┘                 └──────────────┘
                 │ 否
                 ▼
        ┌─────────────────┐
        │ shared.pushHead │──▶ 头部 dequeue 满？ ──是──▶ 新建 2 倍大小的 dequeue
        └─────────────────┘
```

上图左侧是 `Put()` 的判定路径；`Get()` 则反过来：先 `private`、再 `shared.popHead()`、再窃取其他 P 的 `popTail()`、最后查 victim，仍未命中才调用 `New()`。

```
        Get() 查找顺序
        ┌───────────────────────────────────────────┐
        │ 1. 当前 P 的 private（无需同步，最快）        │
        │ 2. 当前 P 的 shared 链头 popHead()          │
        │ 3. 遍历其他 P 的 shared 链尾 popTail() 窃取 │
        │ 4. victim 池（上一轮 GC 迁移过来的）          │
        │ 5. New()（若为 nil 则返回 nil）              │
        └───────────────────────────────────────────┘
```

> 💡 **译注**：`pad` 之所以按 128 字节对齐而非 64 字节，是因为不同 CPU 架构的 cache line 大小不同（x86 通常 64 字节，部分 ARM/POWER 为 128 字节）。取较大值可以同时覆盖两种情况——代价是每个 P 的 `poolLocal` 多占几十字节，而 P 的数量最多也就 `GOMAXPROCS` 个，这点浪费换来的是避免整条 cache line 被判无效带来的严重性能抖动，非常划算。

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
- [pool](https://victoriametrics.com/blog/tags/pool/)

---

## 总结

**关键结论**

- 池双端队列 - 8 个槽位
- 1. 当尾部的池双端队列被完全取空，它会从链表中移除，链中下一个池双端队列成为新的尾部
- 把 head 与 tail 索引打包进单个 64 位值，代码就能一次性更新两个索引，使该操作成为原子操作

**行文脉络**

- 什么是 sync.Pool？
- sync.Pool 内部实现
- Pool.Put()
- sync.Pool.Get()
- Victim 池
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
