# 数据库隔离级别与 MVCC

> 原文标题：Database Isolation Levels and MVCC
> 原文链接：https://www.cncf.io/blog/2023/05/16/database-isolation-levels-and-mvcc/
> 发布日期：2023-05-16
> 原文作者：Datenlord

---

## 核心要点

- 隔离级别从严格到宽松依次是 Serializable、Repeatable read、Read committed、Read uncommitted；越严格，并发事务互相「看见」的程度越低。
- Read uncommitted 几乎没有用处：它能读到其他事务尚未提交、甚至最终会回滚的写入。
- Repeatable read 保证同一事务内多次读取同一数据得到相同值，但无法处理「数据条数变化」——涉及插入或删除时仍会出现幻读。
- Serializable 的定义是「仿佛」所有事务一个个串行执行；注意是「仿佛」，实际实现靠的是 Snapshot 这类放松约束的变体，它也是多数数据库默认支持的隔离级别。
- Snapshot 为每条数据保留多个版本（MVCC），配合读时间戳 R 与写时间戳 W 实现读写并行；它只保证写写冲突的顺序，读写交叉时仍会写出被交换的结果。
- MVCC 必须配合垃圾回收：只有当某个版本相关的所有读操作都已完成、且存在更新版本时，旧版本才能被删除。

## 导读

这是一篇讲数据库底层机制的文章，用一个只有 3 个 Key 的 KV 存储，把四个隔离级别的差异从「读未提交」一路推导到「可串行化」。作者的重点不在罗列定义，而在指出每一层的缺口：Read uncommitted 会读到回滚的脏数据，Read committed 只看已提交结果，Repeatable read 挡得住值变化却挡不住记录条数变化，而 Serializable 的「仿佛串行」在实际实现里被放宽成了 Snapshot。文章后半段进一步把 Snapshot 落到 MVCC 上：多版本 + 读时间戳如何让读写并行、旧版本何时才能回收，最后把 MVCC 与无锁数据结构的 epoch 机制做了一次类比——两者都在用多版本解决读写冲突，区别只是版本数量。

---

## 数据库隔离级别简介

当数据库同时处理多个事务时，需要决定这些事务能否看到彼此的修改、能看到多少，等等。按照隔离的严格程度，可以从严格到宽松分为 Serializable、Repeatable read、Read committed、Read uncommitted。我们用下面这个 KV 存储的例子来说明这四种隔离级别。KV 存储的初始状态如下：

表 1：

| Key | Value |
|-----|-------|
| 1   | AA    |
| 2   | BB    |
| 3   |       |

### Read uncommitted（读未提交）

两个事务同时执行，自上而下是执行顺序。

表 2：

| Operation Order | Transaction 1 | Transaction 2 |
|---|---|---|
| 1 | | |
| 2 | Read Key 1 | |
| 3 | | Write Key 1 Value DD |
| 4 | Read Key 1 | |

在 Read uncommitted 隔离级别下，同时执行的多个事务能够看到彼此尚未提交的写操作，这几乎可以说是没什么用。

在上面的例子里，Operation 2 读到 "AA"，而即便第二个事务最终 Rollback，Operation 4 依然读到了 "DD"。

### Read committed（读已提交）

在 Read committed 隔离级别下执行的两个事务，同样按自上而下的顺序。

表 3：

| Operation Order | Transaction 1 | Transaction 2 |
|---|---|---|
| 1 | Start Transaction | Start Transaction |
| 2 | Read Key 1 | |
| 3 | | Write Key 1 Value DD |
| 4 | | Commit |
| 5 | Read Key 1 | |

在 Read committed 隔离级别下，只有 Commit 之后的结果才能被看到。因此在表 2 的执行顺序里，Operation 2 和 Operation 4 都能读到 "AA"，也就是说 Key 1 的值没有变化。如果两个事务按表 3 那样执行，Operation 2 会读到 "AA"，而 Operation 5 会读到 "DD"，因为此时 Transaction 2 已经执行成功。

### Repeatable read（可重复读）

如果表 3 里的 Transaction 1 有两次连续的读操作，而用户希望保证读到相同的值，那就应该使用 repeatable read 隔离级别。在该隔离级别下，同一事务内多次读取同一条数据保证得到相同的值，即使这期间该数据被其他已提交的事务修改过。当然，这个隔离级别也有无法保证隔离的情况，如下所示：

表 4：

| Operation Order | Transaction 1 | Transaction 2 |
|---|---|---|
| 1 | Start Transaction | Start Transaction |
| 2 | Read Key 1 | |
| 3 | | Write Key 1 Value DD |
| 4 | | Commit |
| 5 | Read Key 1 | |

在 repeatable read 隔离级别下，Operation 2 返回 ["CC"] 作为结果，意味着只返回了 Key 3 的值，而 Operation 5 的结果是 ["CC", "DD"]。概括来说，repeatable read 隔离级别仍然无法完美处理涉及多条数据的情形，尤其是插入或删除新数据的时候。

> 💡 **译注**：这里要区分「值变了」和「记录集合变了」。Repeatable read 保证的是前者——同一个 Key 反复读到的值不变；但它挡不住后者：另一个事务新插入了一行，第二次读取就会多出一条记录，这就是幻读（phantom read）。原文表 4 画的是单 Key 的读，而正文讨论的 `["CC"]` / `["CC", "DD"]` 已经是范围读取的结果，说的正是这种「结果集条数变了」的情况。MVCC 的版本可见性只作用于「已经存在的数据项」，对「新出现的行」无能为力，所以多数数据库在 repeatable read 之上还要靠间隙锁或 Serializable 兜底。

### Serializable（可串行化）

最严格的隔离级别叫 Serializable，它也是定义最清晰的。该级别下的执行结果「仿佛」所有事务都被序列化、一个接一个地执行。

值得强调上面这句话里的「仿佛」二字。为了提升性能，很少有数据库真的用物理意义上的串行执行来保证 Serializable，而只是达到类似效果，实现方式有多种。Serializable 级别下有一个子类叫 Snapshot，它与 Serializable 类似，但约束稍弱。正是因为放松了约束，才有了性能更好的实现，也使它成为大多数数据库默认支持的隔离级别。

接下来我们谈谈 Snapshot，并由此延伸到 MVCC 的实现。

## Snapshot 隔离级别与 MVCC

为了区分最严格的 Serializable 与 Snapshot，我们来看下面两个事务的例子。

表 5：

| Operation Order | Transaction 1 | Transaction 2 |
|---|---|---|
| 1 | Start Transaction | Start Transaction |
| 2 | Read Key 1 --> variable V | |
| 3 | | Read Key 2 --> variable W |
| 4 | Write Key 2 with variable V | |
| 5 | | Write Key 1 with variable W |
| 6 | Commit | Commit |

如果严格遵循 Serializable 隔离级别，那么无论 Transaction 1 还是 2 先执行，Key 1 和 Key 2 的最终值都一样，要么都是 "AA"，要么都是 "BB"。

然而在 Snapshot 级别下执行，结果却是 Key 1 和 Key 2 的值被交换了。

在这种情况下，Snapshot 的隔离能力显然更弱。面对读写交叉的事务，隔离似乎无能为力，它只保证了有写冲突的事务之间的顺序。

{{< figure src="/images/posts/cncf/402-database-isolation-levels-and-mvcc/01-version-chain.svg"
    caption="MVCC 的版本链与可见性：读事务以读时间戳 R 为界，只能读到 R 之前提交的版本；更早的版本要等到没有读者再引用它，才能被回收。" >}}

上面的例子具体展示了 Snapshot 隔离级别与 Serializable 的差异，但我们还没有完整描述 Snapshot 的特征：

- Snapshot 中的事务有两个重要的时间戳：读时间戳 R 和写时间戳 W。R 之后的所有读操作只能读到在 R 之前提交的数据。
- Snapshot 允许两个没有写交集的事务同时并行执行。

为了同时满足这两个特征，很自然会想到为每条数据保存多个版本：写操作提交时，新数据保存到新版本中，旧版本不被覆盖——这就是我们所说的 MVCC（Multiversion concurrency control，多版本并发控制）。

{{< figure src="/images/posts/cncf/402-database-isolation-levels-and-mvcc/02-write-skew.svg"
    caption="Snapshot 的边界：写集合相交的事务必须排开（否则回滚），而读集合相交、写集合不相交的事务可以并行——这正是表 5 中两个 Key 被互换的原因。" >}}

我们知道读操作之间不冲突，而在 Snapshot 级别下写操作不能同时执行（或发现冲突后回滚），所以 MVCC 主要作用于读写冲突的场景，让两个看似冲突的事务能够并发执行。

MVCC 也需要垃圾回收，否则过多的旧版本数据会占用不必要的存储空间。接下来的问题是：如何判断某个版本的数据可以删除了？答案是：在存在更新版本的前提下，当涉及该版本数据的所有读操作都已完成时，它就可以被删除。

## 一些随想

在介绍 MVCC 的过程中，我们很容易抓住以下几个关键点：

1. 多版本。
2. 垃圾处理。
3. 提升并发操作的效率。

在 DatenLord 之前一篇题为「Rust 语言无锁数据结构的内存管理」的文章中，我们介绍过另一项与这些关键词相关的技术，即用于无锁数据结构的「基于 epoch 的内存管理」（epoch）方法。Epoch 维护两代内存状态：当最老一代的内存不再被访问时，对应内存就会被回收释放，并开启新的一代。这样做的目的，同样是让「修改新一代数据」的操作与「读取老一代数据」的操作能够并行，也就是实现读写并发的优化。当然，除了这些相似之处，两者也有区别：MVCC 可以同时存在多个版本，而 epoch 始终只有两个版本。这可以理解为 epoch 的内存管理粒度更粗，因此在竞争激烈时，epoch 有时会导致内存压力上升。

总的来说，MVCC 与 epoch 在核心思想上相似：都是用多版本的内存控制技术来解决并发读写冲突的问题。

## 原文小结

本文介绍了数据库的四种隔离级别，并用例子说明了不同隔离级别之间的差异。

随后，我们深入探讨了 Snapshot——一种使用最广泛的隔离级别——以及它最常用的实现方式 MVCC。

最后，我们比较并讨论了 MVCC 与无锁数据结构内存管理机制的异同。

DatenLord 的 Xline 项目专注于跨云 metadata 管理的 KV 存储，目前在实践中正是使用 MVCC 来实现数据库隔离。如果你想了解更多，请参考 Xline 的 GitHub 链接：https://github.com/datenlord/Xline

---

## 总结

- **隔离级别的递进，本质是在回答三个问题**：能否读到未提交的写（Read uncommitted vs Read committed）、同一事务内反复读是否稳定（Repeatable read）、以及跨多行的读写交叉是否被约束（Serializable）。
- **Repeatable read 的缺口是幻读**，不是脏读；它保证单条数据的值不变，却挡不住记录集合变化，这也是很多数据库仍需间隙锁的原因。
- **Serializable 的关键词是「仿佛」**：真实系统很少物理串行，而是用 Snapshot 等放松约束的实现逼近语义，性能与严格性在这里是一笔明确的交易。
- **MVCC 用空间换并发**：多版本让读操作不必等待写操作，代价是版本链的存储开销与垃圾回收的复杂度；回收条件必须同时满足「存在更新版本」与「相关读者已结束」。
- **与 epoch 的类比**：两者都用多版本解决读写冲突，区别在版本数量——MVCC 允许任意多版本，epoch 固定两代；因此竞争激烈时 epoch 更容易出现内存压力。
- **实践指向**：作者所在的 Xline 项目用 MVCC 实现隔离，说明这套机制不只属于传统关系型数据库，在分布式 KV 存储中同样是主流选择。

一句话概括：隔离级别定义了「能看到什么」，MVCC 则是让这些定义在并发下真正可行的那套多版本账本。
