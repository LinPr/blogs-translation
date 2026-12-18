# Go sync.Map：用对的工具做对的事

> 原文标题：Go sync.Map: The Right Tool for the Right Job
> 原文链接：https://victoriametrics.com/blog/go-sync-map/
> 发布日期：2024-10-04

---


## 核心要点

- entry 结构体里指针的行为定义了该 entry 在 map 中的状态，共有 3 种可能状态
- 如果你用了很久，可能会注意到一些新增项，比如 CompareAndDelete、CompareAndSwap 与 Swap（Go 1.20 引入）
- 还有 Clear()，由 Go 1.23 加入
- 1. Normal 状态：这是活跃状态
- 2. Deleted 状态：处于 deleted 状态的 entry 在 readonly 与 dirty map 之间共享

## 导读

entry 结构体里指针的行为定义了该 entry 在 map 中的状态，共有 3 种可能状态；如果你用了很久，可能会注意到一些新增项，比如 CompareAndDelete、CompareAndSwap 与 Swap（Go 1.20 引入）；还有 Clear()，由 Go 1.23 加入。全文分 4 个小节展开。

---

> ⚠️ **更新提示**：`sync.Map` 已不再使用本文讲解的 readonly + dirty map 设计。Go 1.24 把默认实现换成了 hash trie，Go 1.26 将该实现正式化。如果你想了解今天 `sync.Map` 的工作方式，请看 [Understanding Go's sync.Map from API to Hash Trie](https://victoriametrics.com/blog/go-sync-map-hash-trie/)。

> 原文在此处直接写有上述更新说明（`sync.Map` no longer uses the read-only and dirty-map design explained in this article…），译文予以保留。

本文是 Go 并发处理系列的一部分：

- [Go sync.Mutex: Normal and Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go sync.WaitGroup and The Alignment Problem](https://victoriametrics.com/blog/go-sync-waitgroup/)
- [Go sync.Pool and the Mechanics Behind It](https://victoriametrics.com/blog/go-sync-pool/)
- [Go sync.Cond, the Most Overlooked Sync Mechanism](https://victoriametrics.com/blog/go-sync-cond/)
- Go sync.Map: The Right Tool for the Right Job（就是本文）
- [Understanding Go's sync.Map from API to Hash Trie](https://victoriametrics.com/blog/go-sync-map-hash-trie/)
- [Go Sync.Once is Simple… Does It Really?](https://victoriametrics.com/blog/go-sync-once/)
- [Go Singleflight Melts in Your Code, Not in Your DB](https://victoriametrics.com/blog/go-singleflight/)

普通的 Go map 在同时读写时不是并发安全的。

所以你常看到人们用 `sync.Mutex` 或 `sync.RWMutex` 配合 map 来把局面控制住。但我们是否就该下结论说这套方案不如 `sync.Map`——一个直接内置在 Go 标准库里的同步原语？

嗯，也不尽然。实际上，两者各有位置，取决于你想做什么。

要记住的是，`sync.Map` 并不是所有并发 map 场景的神奇替代品。大多数时候，你可能还是该用原生 Go map，配合锁或其他协调策略。

[Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)

如果你的服务写多于读，或者需要做 `sync.Map` 处理不好的复杂操作，你实际上可能会看到性能下降——内存与 CPU 都是如此。

这是因为 `sync.Map` 背后用了两个 map。

另一点：用普通 map 你能得到更好的类型安全。而 `sync.Map` 把 key 与 value 存成 `interface{}`，因此丢掉了部分类型保证。

## 什么是 sync.Map？

如前所述，用普通 map 做并发访问是危险操作：

```
func main() {
    m := make(map[string]int)

    go func() {
        for {
            m["blog"] = 1
        }
    }()

    go func() {
        for {
            fmt.Println(m["blog"])
        }
    }()

    select{} // block-forever trick
}

// fatal error: concurrent map read and map write
```

是的，这会崩溃，因为 Go 不允许你从多个 goroutine 同时读写普通 map，否则就炸。

这时候 `sync.Map` 登场了。

当你有多个 goroutine 读或写时，`sync.Map` 替你处理所有加锁（或原子操作）——不需要手动加锁，也不用担心竞态条件。

而且，读取、写入、删除 key 相比「普通 map + mutex」一般更快：

```
func main() {
    var syncMap sync.Map

    // store a key-value pair
    syncMap.Store("blog", "VictoriaMetrics")

    // load a value by key "blog"
    value, ok := syncMap.Load("blog")
    fmt.Println(value, ok)

    // delete a key-value pair by key "blog"
    syncMap.Delete("blog")
    value, ok = syncMap.Load("blog")
    fmt.Println(value, ok)
}

// Output:
// VictoriaMetrics true
// <nil> false
```

就这样，`sync.Map` 用简单操作让事情很轻松，就像普通 map 一样，但并发在背后被处理好了。

当你写入 `sync.Map` 时，该写操作会在未来任何读之前完成同步。所以在 Go 的内存模型里，一旦你写了某样东西，后续的读保证能看到这些变化，绝不可能出现某个 goroutine 在另一个 goroutine 写完之前读到旧数据的情况。

但这里「读」和「写」到底指什么？我们按 `sync.Map` 提供的方法来拆解：

```
func (m *Map) Load(key any) (value any, ok bool)

func (m *Map) Store(key, value any)
func (m *Map) LoadOrStore(key, value any) (actual any, loaded bool)

func (m *Map) Delete(key any)
func (m *Map) LoadAndDelete(key any) (value any, loaded bool)
func (m *Map) CompareAndDelete(key, old any) (deleted bool)

func (m *Map) Swap(key, value any) (previous any, loaded bool)
func (m *Map) CompareAndSwap(key, old, new any) (swapped bool)

func (m *Map) Range(f func(key, value any) bool)
func (m *Map) Clear()
```

以下是这些方法的要点：

- `Load`、`Store`、`Delete` 与 `Clear`：这些是基础操作，工作方式跟普通 Go map 一样。
- `Swap`：替换旧值并返回之前的值。它也是背后支撑 `Store()` 方法的机制。
- `LoadOrStore`：很实用——检查 key 是否已存在。如果存在，直接返回已有值而不修改任何东西，`loaded` 为 `true`。如果 key 不存在，就存入新值并返回它，`loaded` 为 `false`。
- `LoadAndDelete`：尝试按 key 取值，如果存在，就从 map 中移除该 key 并返回值。找到了并删除了则 `loaded` 为 `true`，否则为 `false`。
- `CompareAndDelete` 与 `CompareAndSwap`：条件式的。只有当 key 当前值等于旧值时才删除或替换。比较成功则删除/更新并返回 `true`；否则什么也不做并返回 `false`。
- `Range(f)`：这是遍历 map 的方式。它对每个键值对应用函数 `f`。如果函数在某个时刻返回 `false`，迭代就停止，就像 for 循环里的 `break`。

这些方法都是原子的，但 `Range` 有点特殊。

`Range` 不会在整个迭代期间锁住 map，这意味着你遍历 map 时，其他 goroutine 仍可以增、改、删条目。

*「那这在并发环境下有什么帮助？」*

我们都听说过原生 map 在同时读写时会抛致命错误。但很多人没意识到的是，即使只是遍历 map，在有并发访问时也不安全。

```
func main() {
    m := make(map[string]int)

    go func() {
        for {
            m["blog"] = 1
        }
    }()

    go func() {
        for {
            for range m {
                fmt.Println("iterating")
            }
        }
    }()

    select{} // block-forever trick
}

// fatal error: concurrent map iteration and map write
```

而这正是 `sync.Map` 出彩的地方，对吧？

用 `sync.Map.Range`，它被设计为在迭代期间处理并发读写而不锁住整个 map。不过代价是，遍历时你拿不到 map 完全一致的快照。

我知道有些人会想：*「等等，是不是少了点什么？」*

是的，`sync.Map` 没有 `Len()` 方法告诉你它有多少条目。如果你需要，只能用 `Range` 方法自己数。

另外，`sync.Map` 相比早期版本功能更丰富了。如果你用了很久，可能会注意到一些新增项，比如 `CompareAndDelete`、`CompareAndSwap` 与 `Swap`（Go 1.20 引入）。还有 `Clear()`，由 Go 1.23 加入。

## sync.Map 是怎么工作的

`sync.Map` 的魔法来自它使用两个独立原生 map：readonly map 与 dirty map。

```
type Map struct {
	mu Mutex
	read atomic.Pointer[readOnly]
	dirty map[any]*entry
	misses int
}
```

readonly map 是快速、无锁查找发生的地方。

它基于一个 `atomic.Pointer` 构建，让多个 goroutine 无需加任何锁就能访问它。这使它非常适合数据以读为主、不常修改的场景。但有个问题：readonly map 未必总是持有最新数据，尤其是刚有新数据加入时。

这就是 dirty map 的用武之地。

dirty map 存储在 readonly map 仍被用于查找期间新增的条目。当你需要读取或修改只存在于 dirty map 中的数据时，就需要用 mutex 防止竞态条件——从 `sync.Map` 的结构你能看到，dirty map 就是个普通 Go map，没有任何内置并发保护。

sync.Map 的结构

readonly map 还有个额外招数：一个 `amended` 标志，告诉它是否已过期。如果该标志为 true，意味着 dirty map 中至少有一个键值对还没进 readonly map。

```
type readOnly struct {
	m       map[any]*entry
	amended bool // true if the dirty map contains some key not in m.
}
```

简而言之，`sync.Map` 努力保持 readonly map 快速、无锁，而 dirty map 处理更新的数据，在慢路径上退回 mutex 加锁。

*「所以 dirty map 是 readonly map 的扩展键值存储？」*

是的，但不完全准确。

dirty map 包含 readonly map 里的全部数据，外加尚未提升（promote）到 readonly map 的新条目。然而这并不意味着当你在 readonly map 或 dirty map 中修改一个值时需要分别更新两个 map。

因为 Go 并不把你的值类型直接存在 map 里。相反，Go 用指向 `entry` 结构体的指针来保存值，长这样：

```
type entry struct {
	p atomic.Pointer[any]
}
```

这个 entry 结构体包含指向实际数据的指针（`p`）。

所以当你更新值，只需更新这个指针。由于 readonly 与 dirty 两个 map 指向同一个 entry，它们会自动都看到更新后的值。

双重指针间接

看起来只是个简单的 struct，但里面有些有趣的细节。

entry 结构体里指针的行为定义了该 entry 在 map 中的状态，共有 3 种可能状态：

- **Normal 状态**：entry 有效。指针 `p` 指向真实值，entry 存在于那两个 map 中，意味着它正在被积极使用，可以无问题地读取。
- **Deleted 状态**：当 entry 从 `sync.Map` 中删除时，它不会立刻从 readonly map 中移除。相反，指针 `p` 只是被设为 `nil`，表示该 entry 已被删除但仍然存在于 map 中。
- **Expunged 状态**：这是 key 被完全移除的特殊状态。entry 被标记为一个特殊哨兵值，表示它已被彻底删除。

Entry 状态

```
var expunged = new(any)
```

为了讲清这些状态之间的差别，我们过一遍它们的性质：

1. **Normal 状态**：这是活跃状态。readonly map 与 dirty map 共享同一个活跃 entry，不过 dirty map 可能比 readonly map 包含更多活跃 entry。当活跃 entry 被删除时，它转变为 deleted 状态。
2. **Deleted 状态**：处于 deleted 状态的 entry 在 readonly 与 dirty map 之间共享。内部有机制最终把所有 deleted entry 转为 expunged 状态。
3. **Expunged 状态**：一旦 entry 进入 expunged 状态，它就只存在于 readonly map，不在 dirty map 里。当 dirty map 被提升以替换 readonly map（即 `read = dirty`）时，这些 expunged entry 被彻底移除。
4. **复活（Revival）**：如果同一个 key 再次被加入，deleted 与 expunged 的 entry 都可以复活，也就是回到 normal 状态重新活跃。
5. 一个 key 不能从 normal 状态直接跳到 expunged 状态，反之亦然。它必须先经过 deleted 状态。

Entry 状态转换

这个概念看起来有点复杂，但随着深入 `sync.Map` 的内部机制，我们会看清这些状态转换如何发生、`sync.Map` 如何管理它们。

### Load：sync.Map 如何加载数据并提升 dirty map

当你从 `sync.Map` 加载（或获取）数据时，它总是先检查 readonly map。

如果在那里找到了 key，很好——结束了，值立刻返回。但如果没找到，事情就有意思了。此时系统检查 readonly map 是否被「修改」（amended），也就是可能有数据躺在 dirty map 里。

现在我们走慢路径：`sync.Map` 获取 mutex 并检查 dirty map 里是否有该 key。

从 sync.Map 加载数据的流程

每次系统不得不去看 dirty map（无论是否找到数据），都算一次「miss」。`sync.Map` 用 `map.misses` 计数器记录这些 miss。

如果 miss 太多，就是个信号：readonly map 落后了——它已过期，错过了太多查找。此时系统决定提升 dirty map，也就是让 dirty map 成为新的 readonly map，旧的 readonly map 被替换。

dirty map 的提升

dirty map 随后被重置为 nil。

一旦找到的 key 已被删除（entry 指针为 nil 或被 expunged），load 操作会忽略该 entry，像 key 不存在一样返回——这很合理，因为该 key 已不再有效。

这里的关键结论是什么？

如果你频繁添加新键值对，readonly map 最终会变得过期。那时系统不得不反复回退到慢路径处理查找，这在背后触发了大量维护工作。

### Store/Swap：expunged 状态

当你在 `sync.Map` 里用 `Store`（或 `Swap`）时，它可以新增 key 或更新已有 key，取决于该 key 是否已在那些 map 中（它可能已被删除但仍存在这些 map 里）。

和 load 一样，有快路径与慢路径。

如果 key 恰好在 readonly map 里且未被 expunged，那就是快路径——一切不加锁发生，直接搞定。

但如果 key 在 readonly map 里且已被 expunged，我们就必须「复活」或取消 expunged。这意味着先把它的指针设为 nil、把它加回 dirty map，然后再赋新值。

复活一个 expunged entry

如前所述，被删除的 key 可能处于以下状态之一：

- **刚删除（Recently deleted）**：entry 的指针 `p` 被设为 `nil`，意味着 key 刚被删除但仍同时存在于 readonly 与 dirty map 中。
- **Expunged**：这是 key 已被删除一阵子、并从 dirty map 完全移除的状态。复活 expunged key 比刚删除的 key 要多干点活，因为它已不在 dirty map 中。

简而言之，expunged key 比刚删除的 key 更「彻底消失」。

*「那我们为什么需要 expunged 状态？」*

expunged 状态有两个主要原因：

第一，key 被删除时由 nil 指针表示，但 key 本身仍同时存在于 read 与 dirty map 中。随着时间推移，这些「软删除」的 key 会堆积并使 `sync.Map` 膨胀，且没有办法回收它们占用的空间。

这就是 expunged 状态的用武之地，它充当一个中间阶段，让这些 entry 得以被清理。

一旦 key 被标记为 expunged，它就只存在于 readonly map 中；当 dirty map 被提升以替换 readonly map 时，这些 expunged key 就被彻底移除。

第二，与其立刻从两个 map 中移除这些 key，`sync.Map` 采取更懒散的策略，让它们稍后批量清理，而不是逐个清理。

*「但 key 什么时候从 nil 状态变成 expunged 状态？」*

要回答这个，我们回到存储操作的流程。

如果 key 在 readonly 与 dirty map 里都不存在，新的键值对会被加入 dirty map。这一点我们前面提过，readonly map 并不总是最新的，所以新条目先落在 dirty map。

但如果 map 刚被提升、当前 dirty map 是 nil 呢？

如我们之前所说，dirty map 是 readonly map 的扩展版本，包含旧条目与新条目。在这个阶段，整个 readonly map 会被复制到 dirty map——除了已删除的 key（nil 状态与 expunged 状态），而那些 nil 条目会被标记为 expunged。

```
func (m *Map) dirtyLocked() {
	if m.dirty != nil {
		return
	}

	read := m.loadReadOnly()
	m.dirty = make(map[any]*entry, len(read.m))
	for k, e := range read.m {
		if !e.tryExpungeLocked() { // nil -> expunged
			m.dirty[k] = e
		}
	}
}
```

新的 dirty map

此后 dirty map 就是干净的，没有已删除的 key，而 readonly map 中所有已删除的 key 都被标记为 expunged。

如果你还有点困惑，下面的图应该能帮你理清：

expunged entry 的流转

### Delete：sync.Map 如何删除数据

当你需要从 readonly map 中删除键值对时，不需要获取任何锁。

得益于 Go 的 atomic 包和一点自旋锁技巧，指针在循环中被更新为 `nil` 直到成功（如果另一个 goroutine 已经删过，则失败）。

这是以无锁方式完成的：

```
func (e *entry) delete() (value any, ok bool) {
	for {
		p := e.p.Load()
		if p == nil || p == expunged {
			return nil, false
		}
		if e.p.CompareAndSwap(p, nil) {
			return *p, true
		}
	}
}
```

这段代码里，`e.p` 是 readonly map 中该 entry 的指针。当我们找到那个键值对，就尝试把该指针设为 nil——如果成功，key 现在处于「deleted」状态。

足够简单。

但如果键值对在 dirty map 里呢？那更简单。不用操心 nil 或 expunged 状态，我们可以直接用 Go 原生的 `delete(m, key)` 函数从 dirty map 里删掉 entry。干脆利落，不需要额外步骤——直接从 map 里干净移除。

*「为什么不干脆设为 nil？它最终会被 expunged 并被系统移除，对吧？」*

我们不只依赖把 entry 指针设为 nil 的原因是：如果你处在不停删除又存储 key 的模式里——同时不触发 `Load()`——dirty map 会因堆积条目而膨胀。

dirty map 提升为 readonly map 是由 `misses` 计数器触发的，而它只在你调用 `Load()`（或其他 `LoadXXX` 方法）时增长。

所以如果你只删和存、不做任何 `Load()` 操作，提升可能永远不会发生，你的 dirty map 就会持续增长。

其实有个相关 issue：[sync.Map keys will never be garbage collected](https://github.com/golang/go/issues/40999)。它说明如果你的代码重度依赖存储与删除，但不常用 `Load()`，dirty map 就可能膨胀。

这种用法违背了 `sync.Map` 的通用建议——它更适合频繁读的场景。

好了，我们过完了 sync.Map 对应原生 map 的所有基本操作。

*「那 Range() 之类的其他操作呢？」*

有意思的是，`Load()` 并不是触发 dirty map 提升的唯一途径。`Range()` 操作也能做到。

当你用 `Range()` 遍历 `sync.Map` 时，它先检查 readonly map 是否最新。如果 readonly map 没问题，就在它上面迭代。

但如果 readonly map 已过期（amended），系统不会同时处理 readonly 与 dirty map，而是把 dirty map 提升以替换 readonly map，然后在提升后的 map 上迭代。

你可能会想：「为什么不实现一个同样思路的 `Len()` 方法？提升 dirty map 然后直接返回 `len(read)`？」

听起来有道理，但实际情况更复杂。

记住，nil 指针与 expunged entry（已删除的 key）仍然留在 map 里，它们不算真实数据。如果要有准确的计数，你得做额外工作过滤掉这些已删除的 key。于是我们又回到遍历 map、统计真实数据的做法。

呼……今天的讨论就到这里。`sync.Map` 无疑是个好工具，但它可能显著增加内存使用——如你所见，为了维护 map 稳定性、为快速读密集操作做优化，背后创建了多少对象。

Happy mapping！

```
   sync.Map 的双 map 结构

   ┌──────────────────────────────────────────────────────┐
   │ Map                                                  │
   │  mu      Mutex        （保护 dirty 与 misses）        │
   │  read    atomic.Pointer[readOnly]  ─────┐            │
   │  dirty   map[any]*entry ────────┐       │            │
   │  misses  int                    │       │            │
   └─────────────────────────────────┼───────┼────────────┘
                                     ▼       ▼
              ┌──────────────────────────────────────────┐
              │  readOnly { m map[any]*entry, amended }   │
              │  dirty    map[any]*entry                  │
              └──────────────────────────────────────────┘
                        │  共享同一批 *entry
                        ▼
                 ┌───────────────┐
                 │ entry         │
                 │  p atomic.Ptr │──▶ 实际值（或 nil / expunged）
                 └───────────────┘
```

上图解释「两个 map 但只改一处」的关键：read 与 dirty 共享同一批 `*entry`，所以修改值只需 CAS 一次 `entry.p`，两个 map 会同时看到新值。

```
   entry 状态机

          Store 新 key
                │
                ▼
          ┌──────────┐   delete()    ┌───────────┐  dirtyLocked()  ┌───────────┐
          │  Normal  │──────────────▶│  Deleted  │────────────────▶│ Expunged  │
          │ p = 值    │               │ p = nil   │  (按需)          │ p=expunged│
          └──────────┘               └───────────┘                 └───────────┘
                ▲                          │                             │
                │      Store 同一 key       │       Store 同一 key        │
                └──────────────────────────┴─────────────────────────────┘
                                   复活（revive）
                │
                ▼
     dirty 提升为 read 时，Expunged 条目被彻底丢弃
```

上图把「删除不必立刻真删」的策略画清楚了：`Deleted` 是可复活的软删除，`Expunged` 是等下一次提升时才真正消失的墓碑。

> 💡 **译注**：`entry.p` 用 `atomic.Pointer[any]` 而不是直接存 `any`，是整个设计能成立的前提——它让「read 与 dirty 共享同一个 entry」变成可能，从而避免写两份。代价就是每次读都要多一次指针跳转（文中「双重指针间接」）。另外注意 expunged 是个**类型为 `*any` 的全局哨兵**，不能用 `nil` 判断来代替：`p == nil` 是「软删除」，`p == expunged` 是「已彻底移除，不在 dirty 里」，两者在复活路径上工作量完全不同。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Series at VictoriaMetrics](https://victoriametrics.com/categories/go-@-victoriametrics/)
- [Go I/O Readers, Writers, and Data in Motion.](https://victoriametrics.com/blog/go-io-reader-writer/)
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
- [sync](https://victoriametrics.com/blog/tags/sync/)
- [map](https://victoriametrics.com/blog/tags/map/)

---

## 总结

**关键结论**

- entry 结构体里指针的行为定义了该 entry 在 map 中的状态，共有 3 种可能状态
- 如果你用了很久，可能会注意到一些新增项，比如 CompareAndDelete、CompareAndSwap 与 Swap（Go 1.20 引入）
- 还有 Clear()，由 Go 1.23 加入

**行文脉络**

- 什么是 sync.Map？
- sync.Map 是怎么工作的
- 保持联系
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
