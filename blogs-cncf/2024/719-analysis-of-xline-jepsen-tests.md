# Xline 的 Jepsen 测试分析

> 原文标题：Analysis of Xline Jepsen tests
> 原文链接：https://www.cncf.io/blog/2024/02/19/analysis-of-xline-jepsen-tests/
> 发布日期：2024-02-19
> 原文作者：DatenLord

---

## 核心要点

- Xline 是 CNCF sandbox 项目，提供 etcd 兼容 API，但用 CURP 替代 Raft，多数情况下 1-RTT 即可达成共识（Raft 至少 2-RTT）。
- Jepsen 是黑盒混沌测试框架，用 Knossos 验线性一致性、用 Elle 验事务可串行化，Nemesis 负责 kill/pause/partition/clock 等故障注入。
- 测试暴露两类设计问题：异步持久化导致执行顺序不可推理；以及在 1-RTT 内生成 etcd 的 revision 根本不可行。
- 异步持久化有两条具体翻车路径：Read State 里命令 ID 与 log index 坐标系不一致；KV 先于日志落盘导致重启后命令被执行两次（非幂等事务）。
- 理论上已证明：泛化共识（Generalized Consensus）中确定任意两条命令的先后至少需要 2 个消息延迟，因此 CURP 上的 revision 必然要多付一个 RTT。
- 结语：Xline 在 etcd 兼容层改为「命令提交后再分配 revision」，并把非兼容测试的一致性模型降为可串行化。

## 导读

一份少见的「自己打自己」的工程质量报告：DatenLord 用 Jepsen 压测自家分布式 KV 存储 Xline，然后把失败原因逐条摊开——不是为了证明测试通过，而是为了说明为什么某些设计做不到。文中先把可串行化、线性一致性、严格可串行化三个模型讲清，再解释 Jepsen 的 Checker 与 Nemesis 怎么工作，最后落到两个具体缺陷：异步持久化让执行顺序失去可推理的坐标系，以及在 1-RTT 内生成 revision 违反了泛化共识的下界。对做分布式存储的人来说，这篇的价值在于「证明式否定」——它告诉你哪些优化在协议层面就无从谈起。

---

## 目录

1. 摘要
2. 引言
   1. Xline
   2. Jepsen
      1. Checkers
      2. Nemesis
3. Jepsen 测试设计
   1. 数据一致性
      1. 可串行化（Serializability）
      2. 线性一致性（Linearizability）
      3. 严格可串行化（Strict Serializability）
   2. Jepsen 的 etcd 测试
      1. Registers
      2. Sets
      3. Append
      4. WR
   3. Jepsen 的 Xline 测试
4. 测试结果分析
   1. 测试结果
   2. 异步存储持久化
   3. Revision 生成
      1. 背景
      2. 旧实现分析
      3. 为什么 1-RTT 内生成 revision 不可行？
      4. Xline 中的修复
5. 参考文献

## 摘要

本文主要介绍 Jepsen 在分布式 KV 存储 Xline 测试中的应用，包括对混沌工程框架 Jepsen 的介绍、对一致性模型的解释，以及对测试结果的分析。

## 引言

首先，让我们概览一下 Xline 和 Jepsen 测试框架。

### Xline

[Xline](https://github.com/xline-kv/Xline) 是一个分布式键值存储，目前是 CNCF sandbox 项目。与 etcd 类似，Xline 提供一致的键值存储，以及 watch、分布式锁等功能。

Xline 提供与 etcd 兼容的 API，但它与 etcd 的主要差别在共识协议上。

Xline 使用 [CURP](https://www.usenix.org/system/files/nsdi19-park.pdf) 作为共识协议，这使它能在多数情况下于 1-RTT（Round Trip Time，往返时延）内达成共识，而 Raft 至少需要 2-RTT。因此，Xline 在高延迟环境中能获得更高的性能。

### Jepsen

[Jepsen](https://github.com/jepsen-io/jepsen) 是一个用于验证分布式系统的框架，属于混沌工程领域。它提供一致性检查与故障注入能力。具体来说，Jepsen 执行黑盒测试：它模拟复杂的真实部署环境，对数据库执行一系列操作，测试完成后用一致性检查器验证结果是否符合数据库承诺的一致性保证。

#### Checkers

Jepsen 用 checker 对执行结果做一致性检查。目前 Jepsen 有两类 checker：Knossos 与 Elle。

Knossos 用于检查结果是否线性一致，Elle 用于检查数据库事务的一致性。

需要注意，这些 checker 无法保证检测出所有不一致，因为线性一致性与可串行化检查都是 NP 完全问题 [1][2]。Jepsen 的 checker 通过限制计算范围，让测试能在较短的时间窗内完成。

#### Nemesis

Jepsen 中负责故障注入的组件叫 nemesis。Jepsen 内置了一些 nemesis 选项：

- kill：杀掉某些节点上的数据库进程
- pause：暂停某些节点上的数据库进程
- partition：在任意两个节点之间制造网络分区，例如多数派 / 少数派分区
- clock：让某些节点上的系统时钟偏移

这些组件可以模拟分布式系统部署环境中常见的软硬件故障。此外，Jepsen 作为高度灵活的框架，允许用户自定义 nemesis。例如，对 etcd 而言，我们可以把集群成员变更也做成一种 nemesis，从而在测试中增加 / 删除节点。因此，nemesis 不仅能用于故障注入，也能触发系统中可能发生的某些事件。

## Jepsen 测试设计

接下来，我会详细分析 etcd 的 Jepsen 测试设计，并说明我们如何把 Jepsen 测试应用到 Xline 上。

### 数据一致性

首先简要介绍三个一致性模型，作为后续分析的背景：可串行化、线性一致性、严格可串行化。关于这些一致性模型更详细的信息可以在 Jepsen 官网 [3] 找到。

#### 可串行化

可串行化是一种适用于多个对象（例如 etcd 中的多个 key）的事务模型，其中每个事务的操作是原子的。它有几个特征：

- 内部一致性：事务中的读操作能看到此前所有写操作的结果。
- 外部一致性：一个事务（记作 T1）中的读，能看到另一个事务（记作 T0）中的写。我们称 T0 对 T1 可见。
- 全可见性：所有可见关系构成一个全序。这也意味着有些事务之间并没有这种可见关系，把所有事务上的可见关系合起来构成的是偏序。

#### 线性一致性

线性一致性适用于单个对象，每个操作同样是原子的。所有操作表现为一个实时顺序，也就是说操作结果的顺序反映了操作完成的具体时刻。

#### 严格可串行化

严格可串行化结合了可串行化与线性一致性，实现了最强的一致性保证。它可以被看作多对象上的线性一致性。此时我们不仅保证全可见性，还要求所有事务表现为实时顺序。

### Jepsen 的 etcd 测试

先简单介绍 Jepsen 针对 etcd 的测试设计。etcd 的一致性采用严格可串行化模型。Jepsen 为 etcd 开发了以下测试：

#### Registers

Register 是 Knossos 中内置的、用于检查线性一致性的模型。由于线性一致性适用于单个对象，这里用 register 表示单个对象，支持 read/write/compare-and-set 三种操作。Knossos 验证所有作用于 register 的操作结果是否线性一致。

#### Sets

Sets 测试针对陈旧读（stale read）。etcd 支持允许陈旧读以提升读性能，但默认关闭。Sets 测试只有 compare-and-set 一种操作，它对单个 key 执行多次操作，并检查结果是否可串行化。换言之，它检查每一次 CAS 操作是否原子地发生。

#### Append

Append 测试检查严格一致性，包含两种操作：read 与 append。Append 把某个 key 的值视作一个列表，append 操作向该列表追加一个元素。

实现 append 的方式是：先从 etcd 读取某个 key 的值，然后在一个事务中检查该值是否发生变化；如果没有变化，就写入追加后的新值。

在这个测试里，不仅所有事务都必须是原子的，Jepsen 还会检查这些事务是否按实时顺序发生。

#### WR

WR 测试用事务对多个 key 执行读/写操作，同样检查严格可串行化。

### Jepsen 的 Xline 测试

Jepsen 测试框架由四个主要部分组成：DB、Client、Checkers 与 Nemesis。每个部分都是用户可实现的独立接口。由于 Xline 实现了与 etcd 兼容的 API，我们复用了 Jepsen 为 etcd 编写的测试。在这些测试的基础上，我们在 Jepsen 中实现了 Xline 的 DB 接口。Xline 也有自己的客户端 SDK，走的是 CURP 共识，我们也为此在 Jepsen 中实现了 client 接口。因此这些测试实际上分为两类：针对 etcd 客户端的兼容性测试，以及针对 Xline 原生客户端的测试（目前尚未测试）。

## 测试结果分析

接下来，我会详细说明 Xline 的 Jepsen 测试结果，以及我们发现的问题。

### 测试结果

最初的测试中我们遇到了相当多的问题，其中大部分与 Xline 的事务操作有关。有些是小 bug，有些则是设计缺陷。调试和定位这些问题实际上花了不少时间。

我会详细解释两大类问题：异步存储持久化与 revision 生成。

### 异步存储持久化

在 etcd 中，存储持久化是同步的。节点收到一条日志后，会先把日志同步持久化到存储设备，然后执行日志中的命令；执行完成后，结果会同步持久化到存储设备。这使得集群能够容忍超过多数节点同时关机或断电，而不影响一致性。

相比之下，Xline 假设集群始终有多数节点存活，不考虑所有节点同时失效的场景。这与一些基于内存的 Raft 实现类似。这给了我们一些优化机会，Xline 最初的设计是把所有存储持久化操作都做成异步的。

然而，这样做引入了几个问题：

**问题一：执行顺序难以推理。** 由于最终执行结果是异步的，我们无法轻易确定日志的执行顺序。在 Xline 的 Read State 实现中（从 follower 读取以减轻 leader 负载），当 follower 收到只读操作时，它会向 leader 请求一些信息：

- 步骤 1：如果还有未完成的命令，请求它们的 ID。
- 步骤 2：如果所有命令都已执行完，请求执行完之后的当前日志索引。

follower 随后等待系统状态达到该信息所表示的位置，然后执行读操作。此时，前面提到执行顺序的不确定性会带来复杂度，并导致最初实现中的 bug：

- 实现没有等到该索引之前所有由索引表示的日志执行完成，就执行了读操作。
- 事实上，仅仅从步骤 1 拿到命令 ID 是不够的，因为日志索引可能代表比命令 ID 更新的系统状态。这是因为我们的日志执行是异步的，顺序无法确定！

**问题二：日志存储与 KV 存储不一致。** 考虑这样一个场景：由于这些操作是异步的，某个节点上 KV 的持久化先于日志持久化完成。如果此时节点因某种原因重启，它会恢复出不那么新的日志，从而在恢复过程中把同一条日志执行两次。而并非所有操作都是幂等的，例如基于谓词的事务执行两次就不幂等。这说明 KV 持久化必须发生在日志持久化之后。

基于上述问题，我们可以得出一个结论：异步持久化引入了许多需要考虑的额外状态，使系统状态难以推理和分析。此外，它还可能影响性能。我们目前正在考虑改用同步方式替代异步存储持久化，以简化系统实现。这可能会牺牲一些性能，但正确性始终比性能更重要。

{{< figure src="/images/posts/cncf/719-analysis-of-xline-jepsen-tests/02-async-persistence.svg" caption="异步持久化的两条翻车路径：左边是命令 ID 与日志索引两套坐标系对不上，右边是 KV 先落盘导致重启后同一命令被执行两次。" >}}

### Revision 生成

在最初的设计中，我们希望 Xline 在兼容 etcd 的同时获得 1-RTT 的共识性能。etcd 中有一个叫 revision 的概念，表示对系统所做的修改。每个 KV 请求都需要返回一个 revision。因此我们最初实现了一种（如今已被证明是错误的）在 1-RTT 内生成 revision 的方法。但最终证明，在 1-RTT 内生成 revision 不可行。这个实现也导致涉及 revision 的 Jepsen 测试（具体来说是 Append）失败。

下面我来解释旧实现是什么样子、为什么它是错的，以及为什么在 1-RTT 内生成 revision 不可能。

> 💡 **译注**：这里说的「revision」不是版本号字符串，而是 etcd 的全局单调递增计数器，它是「所有写操作的全局顺序」的具体编码。所以「能不能在 1-RTT 内给出 revision」等价于「能不能在 1-RTT 内确定全局顺序」——这才是问题的要害，也是后文用泛化共识下界来论证的原因。

#### 背景

首先需要一些关于 CURP 共识 [4] 的背景。CURP 实现 1-RTT 的原理是：每个节点上共同托管了一个 witness（见证者）。在执行命令之前，客户端需要先把命令记录到多数 witness 上。之后命令就可以直接在 leader 上执行，无需复制到 follower，因为命令信息已存储在 witness 上，即使集群中有少数节点失效，也能恢复出原始命令。记录在 witness 上的命令有两个特征：

1. 命令之间可交换（commute）。
2. 命令之间没有顺序。

这实际上与 Generalized Paxos [5] 的实现非常相似，二者都利用命令之间的可交换性来优化请求延迟。可交换性决定了记录在 witness 上的命令的这两个特征。可交换意味着两条命令修改的 key 不能重叠，不可交换的命令必须串行执行。可交换的命令可以并发执行，也就意味着它们之间没有顺序。

{{< figure src="/images/posts/cncf/719-analysis-of-xline-jepsen-tests/01-curp-vs-raft.svg" caption="Raft 与 CURP 的往返次数差异：Raft 必须先复制再提交，CURP 只要在多数 witness 上记下命令即可在 leader 直接执行，但也因此失去了命令的全局顺序。" >}}

#### 旧实现分析

在旧实现中，每个节点在本地为每条命令分配一个 revision。这里必须保证所有命令的 revision 分配顺序在各个节点上一致。在每个节点上的执行阶段之前，我们按照日志索引的顺序为每个节点分配 revision。乍看之下这似乎没有问题：既然 revision 是按日志索引顺序分配的，那么各节点上的 revision 分配顺序不应该一致吗？然而我们忽略了一件事：命令的部分信息可能仍然只记录在 witness 上！如果某个节点崩溃后从 witness 恢复，它并不知道恢复出来的命令的顺序，这就导致不同节点上的 revision 分配顺序不一致。

#### 为什么 1-RTT 内生成 revision 不可行？

revision 这个概念对 Raft 来说很自然：整个分布式系统被抽象成一个状态机，revision 的值代表状态。这意味着对系统的所有修改存在一个全局顺序。

对 CURP 共识协议而言，由于记录在 witness 上的命令是无序的（因为来自客户端的请求是并发的），如果我们想确定顺序，就必须再引入一个额外的 RTT 在每个 witness 上同步它们。这个「记录 + 排序」的两步过程至少需要两个 RTT。

与 Generalized Paxos 一样，CURP 利用可交换性，这意味着命令之间可能不存在顺序。于是所有命令构成一个偏序，称为命令历史（command history）[5]。在这种情况下，revision 这个概念并不适用。

在 Generalized Consensus and Paxos 论文中，作者实际上证明了：在泛化共识中，确定任意两条命令之间的顺序至少需要两个消息延迟（Learning is impossible in fewer than 2 message delays）。以下是原论文 [5] 中的证明：

> Suppose l learns a value proposed by p in one message delay.
>
> Then it is possible that every message sent by p was lost except for ones
> received by l. If all messages from p and l to other processes are lost, then
> there is nothing to prevent another learner from learning a different value
> proposed by another proposer, violating consistency.
>
> （假设 learner l 在一个消息延迟内就获知了 proposer p 提出的值。那么完全可能出现这样的情况：p 发出的所有消息除了被 l 收到的那些之外全部丢失。倘若 p 与 l 发往其他进程的消息也都丢失，就没有任何东西能阻止另一个 learner 获知另一个 proposer 提出的不同值——一致性因此被破坏。）

#### Xline 中的修复

**etcd 兼容性。** 根据前面的讨论，Xline 实际上不可能在保持 1-RTT 共识性能的同时兼容 etcd 的 revision。因此在与 etcd 的兼容层中，我们需要等每条命令提交后再为它分配 revision，这需要两个 RTT。

**Append 测试。** Append 测试中的事务测试用 revision 来保证事务的原子性。Append 测试要求严格可串行化。从上面的讨论可以看到，对 CURP 共识而言所有命令不存在全局顺序，所以这实际上违反了严格可串行化的要求。CURP 中的偏序只保证可串行化。因此，在 Xline 测试（非 etcd 兼容）中，我们不能直接使用 Append 测试。换句话说，在为 Xline 编写 Jepsen 测试时，一致性模型应该改为更弱的可串行化模型。

## 参考文献

[1] P. B. Gibbons and E. Korach, "Testing shared memories," *Siam journal on computing*, vol. 26, no. 4, pp. 1208–1244, 1997.

[2] C. H. Papadimitriou, "The serializability of concurrent database updates," *Journal of the acm (jacm)*, vol. 26, no. 4, pp. 631–653, 1979.

[3] "Jepsen consistency." Available: <https://jepsen.io/consistency>

[4] S. J. Park and J. Ousterhout, "Exploiting commutativity for practical fast replication," in *16th usenix symposium on networked systems design and implementation (nsdi 19)*, Boston, MA: USENIX Association, Feb. 2019, pp. 47–64. Available: <https://www.usenix.org/conference/nsdi19/presentation/park>

[5] L. Lamport, "Generalized consensus and paxos," 2005.

---

## 总结

- **测试的价值在于暴露「设计层」缺陷**：Jepsen 找出的不是边界条件写错，而是「异步持久化」与「1-RTT revision」这两个前提本身站不住脚，这类问题改代码改不掉，只能改设计。
- **坐标系必须唯一**：Read State 的 bug 本质是用命令 ID 与 log index 两套坐标系描述同一件事，异步执行下二者无法互相推导。运维上看是「偶发读到旧数据」，设计上看是「没有统一的逻辑时间」。
- **落盘顺序有方向性**：日志必须先于 KV 持久化。反过来会在崩溃恢复时重放已生效的命令，而谓词类事务不幂等，重放即写坏状态。
- **1-RTT revision 是被证明不可能的**：CURP 的命令可交换意味着偏序而非全序，而 revision 是全序的具体编码。泛化共识的下界（≥2 个消息延迟）决定了兼容 etcd revision 就必然要 2-RTT。
- **兼容层的代价要显式记账**：Xline 的选择很务实——对 etcd 兼容路径付 2-RTT，对原生路径把一致性模型降为可串行化，而不是假装两者都能拿满。
