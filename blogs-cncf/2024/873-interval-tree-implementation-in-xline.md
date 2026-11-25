# Xline 中的区间树实现

> 原文标题：Interval tree implementation in Xline
> 原文链接：https://www.cncf.io/blog/2024/07/17/interval-tree-implementation-in-xline/
> 发布日期：2024-07-17

---

## 核心要点

- Xline 重构时发现 CURP 冲突检测是关键路径瓶颈：Speculative Pool 与 Uncommitted Pool 上的每次查询都要全量遍历，单次复杂度 O(n)。
- 换成区间树后，插入、删除、重叠查询的最坏复杂度都降到 O(log(n))；核心技巧是在红黑树每个节点上维护子树的 `max`（子树内 high 的最大值）。
- 直接用 `Rc<RefCell<T>>` 实现红黑树在性能上完全打不过 etcd 的 Go 实现（10000 次插入 2,999,694 ns vs 3,237,907 ns），而且 `Rc` 是 `!Send`，根本无法跨 Tokio 任务共享。
- 退而求其次的 `Arc<QCell<T>>` 解决了线程安全问题，但引用计数开销让性能再降 1–3 倍（10000 次插入涨到 7,726,849 ns）。
- 最终方案是「用数组模拟指针」：`Vec<Node>` + `Option<u32>` 索引，删除时与末尾节点交换，所有操作回到 O(1) 指针更新——10000 次插入降到 1,406,707 ns，比 etcd 的 Go 版本和 `Rc<RefCell>` 版本都快 1–2 倍。

## 导读

Xline 是 CNCF 沙箱项目，目标是跨数据中心、跨云的强一致 KV 存储。它在 CURP 协议里需要为每条待处理命令找出所有冲突命令，而这个动作落在关键路径上——原来的做法是遍历池中的全部命令，单次 O(n)，直接成为性能瓶颈。这篇文章完整记录了一次数据结构替换：先说清为什么需要区间树，再讲区间树在红黑树上的定义与 `max` 的妙用，然后把篇幅放在 Rust 实现的三种尝试上——`Rc<RefCell>`、`Arc<QCell>`、数组模拟指针——并用 bench 数字说明为什么前两种在「树/图这类内存密集型结构」上必然吃亏。读完你能拿到的不是一个区间树库，而是「在安全 Rust 里怎么绕开引用计数」这条经验。

---

## 为什么要实现区间树

在最近一次 Xline 重构中，我们识别出一处性能瓶颈，源头是关键路径上的两个数据结构：Speculative Pool 与 Uncommitted Pool。这两个结构用于 CURP 中的冲突检测。具体来说，协议要求对每一条被处理的命令，都必须找出所有与当前命令冲突的命令。

举例来说，在 KV 操作 `put` / `get_range` / `delete_range` 中，我们需要考虑这些操作之间可能存在的冲突。由于每个 KV 操作都覆盖一段键区间，问题就变成了：判断给定的键区间是否与池中某个键区间相交。直接遍历整个集合会让每次查询的时间复杂度为 O(n)，这降低了效率，并最终导致性能瓶颈。

为解决这个问题，我们需要引入区间树数据结构。区间树支持对重叠区间进行高效的插入、删除与查询，这些都能在 O(log(n)) 时间内完成。因此，我们可以用区间树来维护键区间的集合。

下图是这处瓶颈的成因：冲突检测要回答「新命令的键区间是否碰到池里任一条已存在的区间」，而池中的区间是无序堆积的，线性扫描无法提前剪枝。

{{< figure src="/images/posts/cncf/873-interval-tree-implementation-in-xline/01-linear-vs-tree.svg"
    caption="冲突检测的两种做法：线性扫描必须逐条比对全部 n 条命令，区间树则靠「按 low 有序 + 子树 max」把一侧子树整棵跳过。" >}}

## 区间树实现简介

Xline 里的区间树实现基于《算法导论》（第 3 版），它是对自平衡二叉搜索树的扩展。

区间树建立在一棵二叉平衡树（例如红黑树）之上，区间本身被用作键。对于区间 [low, high]，我们先按 low 值排序，若 low 值相同再按 high 值排序，从而为区间集合建立一个全序关系。如果不处理重复区间，那么按 high 值排序是不必要的。此外，对于平衡树中的每个节点，我们维护以该节点为根的子树中 high 的最大值，记为 `max`。

继续阅读

- 了解 Xline 的[命令去重机制](https://www.cncf.io/blog/2024/05/30/xline-command-deduplication-mechanism-ii-rifl-implementation/)
- 看看[谁在使用 Xline](https://www.cncf.io/blog/2024/05/02/early-explorations-and-practices-of-xline-a-stateful-application-managed-by-karmada/)，以及他们用它做什么
- 分析 [Xline Jepsen 测试](https://www.cncf.io/blog/2024/02/19/analysis-of-xline-jepsen-tests/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

> 💡 **译注**：为什么「子树 max」这一个额外字段就够用了？因为区间树的剪枝逻辑本质上只关心一件事：某棵子树里有没有可能碰到目标区间。红黑树已保证左子树所有 low 都小于根的 low，所以当目标区间落在根的右侧时，左子树**无法**按 low 排除；此时唯一能救场的就是「左子树里最大的 high 有多大」。如果这个 max 仍小于目标的 low，说明左子树整体在目标之前，可以整棵跳过；否则必有交集。这就是把 O(n) 扫描压到 O(log n) 的全部秘密——用一个聚合值换掉一次遍历。

## 插入 / 删除

与红黑树的插入/删除相同，最坏时间复杂度为 O(log(n))。

## 重叠查询

给定区间 i，我们需要查询当前树中是否有区间与 i 重叠。

《算法导论》给出的伪代码如下。

![\(算法导论\) 中的 INTERVAL-SEARCH 伪代码](https://www.cncf.io/wp-content/uploads/2024/07/unnamed-22.png)

有了 `max` 的定义，这个问题的解决就变得直截了当：对于以 x 为根的子树 T_x，如果 i 与 x_i 不相交，那么 i 必定位于 x_i 的左侧或右侧。

1. 如果 i 位于 x_i 的左侧，那么我们可以排除右子树，因为 `i.high` 小于 `x_i.low`。
2. 如果 i 位于 x_i 的右侧：这种情况下我们**无法**排除左子树，因为左子树中节点的区间仍可能与 i 相交。这正是 `max` 派上用场的地方。

- 如果 x 左子树中 high 的最大值仍小于 `i.low`，那么我们可以忽略 x 的左子树。
- 如果 x 左子树中 high 的最大值大于等于 `i.low`，那么 x 的左子树中一定存在相交的区间——因为左子树中所有的 low 都小于 `x_i.low`，而 i 位于 x_i 的右侧，所以左子树中所有的 low 都小于 `i.low`，因此必然存在交集。

以上几点可以验证伪代码的正确性，而从代码中我们可以推断出查询的最坏时间复杂度为 O(log(n))。

## 用安全 Rust 实现区间树

### 难点

要构造一棵区间树，我们首先需要实现一棵红黑树。在红黑树中，每个节点必须引用其父节点，这就要求对单个节点实例拥有多重所有权。

### Rc<RefCell<T>>

我起初尝试使用 Rust 中最常见的多重所有权实现 `Rc<RefCell<T>>`，树节点结构类似下面这段代码。

```
struct Node<T, V> {  
    left: Option<NodeRef<T, V>>,  
    right: Option<NodeRef<T, V>>,  
    parent: Option<NodeRef<T, V>>,  
    ...  
}  
  
struct NodeRef<T, V>(Rc<RefCell<Node<T, V>>>);
```

这个数据结构定义看起来直截了当，但实际使用起来相当繁琐，因为 `RefCell` 要求用户显式调用 `borrow` 或 `borrow_mut`，这迫使我要写大量辅助函数来简化实现。下面是一些例子。

```
impl<T, V> NodeRef<T, V> {  
    fn left<F, R>(&self, op: F) -> R  
    where  
        F: FnOnce(&NodeRef<T, V>) -> R,  
    {  
        op(self.borrow().left())  
    }  
  
    fn parent<F, R>(&self, op: F) -> R  
    where  
        F: FnOnce(&NodeRef<T, V>) -> R,  
    {  
        op(self.borrow().parent())  
    }  
  
    fn set_right(&self, node: NodeRef<T, V>) {  
        let _ignore = self.borrow_mut().right.replace(node);  
    }  
  
    fn set_max(&self, max: T) {  
        let _ignore = self.borrow_mut().max.replace(max);  
    }  
    ...  
}
```

`RefCell` 用起来不顺手，但更糟的是，我们代码里需要大量使用 `Rc::clone`，因为自顶向下遍历树节点时，我们需要持有节点的所有权类型，而不是引用。例如在前面提到的 `INTERVAL-SEARCH` 操作中，每次执行 `x = x.left` 或 `x = x.right`，我们都要先借用 x 本身，再给它赋值。所以我们必须先取得左（或右）节点的所有权类型，再把 x 更新为新值。这带来了大量引用计数开销。

这个开销有多大？我在本地用随机数据做插入与删除，对自己的实现做了基准测试。环境是 Intel 13600KF 处理器与 DDR4 内存。

```
test bench_interval_tree_insert_100           ... bench:       9,821 ns/iter (+/- 263)  
test bench_interval_tree_insert_1000          ... bench:     215,362 ns/iter (+/- 6,536)  
test bench_interval_tree_insert_10000         ... bench:   2,999,694 ns/iter (+/- 134,979)  
test bench_interval_tree_insert_remove_100    ... bench:      18,395 ns/iter (+/- 750)  
test bench_interval_tree_insert_remove_1000   ... bench:     385,858 ns/iter (+/- 7,659)  
test bench_interval_tree_insert_remove_10000  ... bench:   5,465,355 ns/iter (+/- 114,735)
```

用同样的数据和环境，与 etcd 的 Go 语言区间树实现做对比。

```
BenchmarkIntervalTreeInsert100-20                 123747             12250 ns/op  
BenchmarkIntervalTreeInsert1000-20                  7119            189613 ns/op  
BenchmarkIntervalTreeInsert10_000-20                 340           3237907 ns/op  
BenchmarkIntervalTreeInsertRemove100-20            24584             45579 ns/op  
BenchmarkIntervalTreeInsertRemove1000-20             344           3462977 ns/op  
BenchmarkIntervalTreeInsertRemove10_000-20             3         358284695 ns/op
```

如你所见，我们的 Rust 实现并无优势，在某些情况下甚至让插入操作变慢了。（注：etcd 的节点删除实现似乎有点问题。观察节点数从 1000 增到 10000 时的表现，其复杂度可能并不符合 O(log(n))。）

### 线程安全问题

即使我们勉强接受这样的性能，一个更严重的问题浮现出来：`Rc<RefCell<T>>` 无法用于多线程环境！由于 Xline 构建在 Rust 的 Tokio 运行时之上，它需要在多个线程间共享同一个区间树实例。不幸的是，`Rc` 本身是 `!Send` 的，因为 `Rc` 内部的引用计数是以非原子方式增减的。这就导致整个区间树数据结构无法被发送到其他线程。除非我们单独起一个线程并通过 channel 通信，否则无法在多线程环境中使用它。

### 其他智能指针

所以我们需要考虑其他智能指针来解决这个问题。一个自然的想法是使用 `Arc<RefCell<T>>`。然而 `RefCell` 本身是 `!Sync` 的，因为它的借用检查只能在单线程内使用，无法同时被多个线程共享；而 `Arc<T>` 当且仅当 T 是 `Sync` 时才是 `Send`，因为 `Arc` 本身允许克隆。

### Arc<Mutex<T>> ？

在多线程环境中，多重所有权只能用 `Arc<Mutex<T>>` 实现。然而这显然是我们这个用例的反模式：它要求每个节点上都有一把互斥锁，而树中可能有几十万甚至上百万个节点，这并不现实。

### QCell

在用常规方法无果之后，我们尝试了一个叫 `qcell` 的 crate，它是 `RefCell` 的多线程替代品。作者非常巧妙地解决了多重所有权下的借用检查问题。

### QCell 的设计

由于 `qcell` 的设计在 GhostCell 论文中有形式化论证，我这里就介绍 GhostCell 论文中的设计。

在 Rust 中，操作数据的权限与数据本身绑定，也就是说你必须先拥有数据才能修改它的状态。具体来说，要修改数据 T，你或者需要拥有一个 T 本身，或者需要拥有一个 `&mut T`。

GhostCell 的设计理念是把操作数据的权限与数据本身分离：对于一份数据，数据 T 本身是一个类型，它的权限也是某个特定类型，记为 `P_t`。这个设计比 Rust 现有的设计更灵活，因为权限类型的一个实例可以拥有一组数据的权限，即单个 `P_t` 可以对应多个 T。在这种设计下，只要权限实例本身是线程安全的，它所管理的数据集合也就是线程安全的。

要在 qcell 中使用这一设计，首先创建一个 `QCellOwner` 表示权限，再创建 `QCell<T>` 表示存储的数据。

```
let mut owner = QCellOwner::new();  
let item = Arc::new(QCell::new(&owner, Vec::<u8>::new()));  
owner.rw(&item).push(0);
```

`QCellOwner` 对它注册的 QCell 拥有读/写访问权（通过 `QCellOwner::rw` 或 `QCellOwner::ro`），所以只要 `QCellOwner` 是线程安全的，QCell 中的数据也就是线程安全的。这里 `QCellOwner` 本身是 `Send + Sync` 的，而 `QCell` 只要 T 满足条件就是 `Send + Sync`。

```
impl<T: ?Sized + Send> Send for QCell<T>  
impl<T: ?Sized + Send + Sync> Sync for QCell<T>
```

### 使用 QCell

得益于它的设计，QCell 的开销非常低（这里不展开细节），因为它借助 Rust 的类型系统在编译期完成借用检查，而 `RefCell` 是在运行时检查的，所以使用 QCell 不仅能让你在多线程环境中使用，还能带来性能提升。

下一步是把 QCell 应用到我们的树实现中。由于 QCell 只提供内部可变性，为了能实现多重所有权，我们还需要 `Arc`，大致如下。

```
pub struct IntervalTree {  
    node_owner: QCellOwner,  
    ...  
}  
  
struct NodeRef<T, V>(Arc<QCell<Node<T, V>>>);
```

看起来不错，但性能如何？

```
test bench_interval_tree_insert_100           ... bench:      41,486 ns/iter (+/- 71)  
test bench_interval_tree_insert_1000          ... bench:     586,854 ns/iter (+/- 13,947)  
test bench_interval_tree_insert_10000         ... bench:   7,726,849 ns/iter (+/- 102,820)  
test bench_interval_tree_insert_remove_100    ... bench:      75,569 ns/iter (+/- 325)  
test bench_interval_tree_insert_remove_1000   ... bench:   1,135,232 ns/iter (+/- 7,539)  
test bench_interval_tree_insert_remove_10000  ... bench:  15,686,474 ns/iter (+/- 194,385)
```

与之前几组测试相比，性能下降了 1–3 倍。这说明最大的开销不在 cell 本身，而在引用计数；在我们的区间树场景里，用 `Arc` 比用 `Rc` 慢得多。

不用 `Arc` 的替代方案是 arena 分配，即一次性为所有对象分配内存、再一次性释放。然而这种方式不适合树数据结构，因为我们需要动态地分配和释放节点内存。

### 数组模拟指针

性能测试表明，我们在智能指针上的尝试失败了。在 Rust 的所有权模型下用智能指针实现树结构，性能表现很差。

那么能不能不用指针来实现？一个自然的想法是用数组模拟指针。

我们的树结构重新设计如下。

```
pub struct IntervalTree {  
    nodes: Vec<Node>,  
    ...  
}  
  
pub struct Node {  
    left: Option<u32>,  
    right: Option<u32>,  
    parent: Option<u32>,  
    ...  
}
```

如你所见，数组在 Rust 中的优势在于你不需要拥有节点，只需记录索引。每次插入新节点时，它被 push 到 nodes 之后，其索引为 `nodes.len() - 1`。

插入很直接，那节点删除呢？一个朴素的做法是把 `Vec` 中对应节点置空，这样 `Vec` 里就留下一个「洞」。这需要维护额外状态来跟踪这个洞，以便下次插入时复用它。而且这种做法让 `Vec` 中节点的空间难以回收，即使大部分节点都已被删除。

那么如何解决这个问题？受 petgraph 中方法的启发，我们可以在删除之前把待删除节点与 `Vec` 中最后一个节点交换。这样就能高效地回收内存。注意我们还需要更新与最后一个节点相关联的指针，因为它的位置变了。在 petgraph 的实现中，这个操作可能很耗时，因为一个节点可能连接到任意数量的其他节点。但在我们的树结构中，我们只需更新该节点的 parent、left child 和 right child 指针，因此这是一个 O(1) 操作。这就高效地解决了节点删除的问题。

下图是这套「交换删除」的机制：数组里没有真正意义上的空闲块，唯一的「洞」永远出现在末尾。

```
删除节点 B（索引 1）：

  交换前           索引:  0    1    2    3
  ┌──────────────────────────────────────┐
  │ nodes:  [ A ][ B ][ C ][ D ]         │   D 是末尾节点
  └──────────────────────────────────────┘
                    ▲              ▲
                    │              └─ 把 D 搬到 B 的位置
                    └─ B 待删除
  交换后
  ┌──────────────────────────────────────┐
  │ nodes:  [ A ][ D ][ C ]              │   pop() 直接回收末尾
  └──────────────────────────────────────┘
  同时更新：D 的 parent / left / right 里原本指向 3 的索引 → 1
           D 原父节点的对应子指针 → 1
  整个过程 O(1)，不需要空闲链表
```

我们来给新实现做一次基准测试：

```
test bench_interval_tree_insert_100           ... bench:       3,333 ns/iter (+/- 87)  
test bench_interval_tree_insert_1000          ... bench:      85,477 ns/iter (+/- 3,552)  
test bench_interval_tree_insert_10000         ... bench:   1,406,707 ns/iter (+/- 20,796)  
test bench_interval_tree_insert_remove_100    ... bench:       7,157 ns/iter (+/- 69)  
test bench_interval_tree_insert_remove_1000   ... bench:     189,277 ns/iter (+/- 3,014)  
test bench_interval_tree_insert_remove_10000  ... bench:   3,060,029 ns/iter (+/- 50,829)
```

可以观察到这个实现带来了巨大的性能收益：比之前的 `Rc<RefCell<Node>>` 方案和 etcd 中的 Go 实现都快约 1–2 倍。

用数组模拟指针不仅轻松解决了所有权问题，而且由于数组内存布局连续、对缓存更友好，它甚至比使用真正的指针性能更好。

## 小结

至此，我们用安全 Rust 成功实现了一棵区间树。通过上述各种尝试，我们发现：在 Rust 中用引用计数智能指针实现树或图这类数据结构是低效的，因为它们不适合内存密集型操作。未来如果我还需要用安全 Rust 实现类指针数据结构，我会优先选择数组而不是智能指针。

---

## 总结

- **先量瓶颈再换结构**：Xline 的问题不是「区间树很酷」，而是冲突检测落在关键路径、单次 O(n) 无法剪枝。区间树只是把「按 low 有序 + 子树 max」这两个不变量引入后必然得到的答案。
- **`max` 是唯一的额外状态**：红黑树本身已经提供 O(log n) 的插入/删除与有序性，区间查询能剪枝全靠每个节点记住子树 high 的最大值。少这一个字段，查询就退化回遍历。
- **Rust 里树结构的真正敌人是引用计数，不是 `RefCell` 本身**：`Rc<RefCell>` 慢；`Arc<QCell>` 虽然把借用检查挪到编译期，但 `Arc` 的原子增减又把收益吃掉（1–3 倍劣化）。作者的结论是「最大开销来自引用计数」，而非 cell。
- **线程安全约束会直接否决方案**：`Rc` 是 `!Send`、`RefCell` 是 `!Sync`、`Arc<T>` 只在 T 为 `Sync` 时才是 `Send`。Xline 跑在 Tokio 上要跨任务共享一棵树，所以 `Rc<RefCell>` 连「性能差但能用」都算不上，是根本不可用。
- **数组模拟指针是这个场景的最优解**：`Vec<Node>` + `Option<u32>` 索引彻底绕开所有权问题；删除时与末尾交换（借鉴 petgraph），因为树节点只有三个指针要更新，交换成本是 O(1) 而非图结构的任意度。附带收益是连续内存带来的缓存友好性。
- **适用边界**：这套做法的前提是节点数量可控、且可以接受 `Vec` 在扩容时搬移元素（索引稳定，但地址不稳定）。如果结构需要长期持有节点地址、或删除频率极高且要求内存立即归还给系统，仍要另作权衡。

一句话概括：在安全 Rust 里实现树，别跟 `Rc`／`Arc` 较劲，把指针换成索引。
