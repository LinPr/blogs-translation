# Make Before Break：ClickHouse Cloud 更快的扩容机制

> 原文标题：Make Before Break - Faster Scaling Mechanics for ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/make-before-break-faster-scaling-mechanics-for-clickhouse-cloud
> 发布日期：2026-05-08
> 原文作者：Ashwath Singh, Manas Alekar, Jayme Bird, Manish Gill and Francesco Ciocchetti

---

## 核心要点

- 旧的垂直扩容靠「滚动重启」：一次摘掉 1 个 replica 换规格，最坏情况下单个 replica 要先等长查询结束（最多 60 分钟）再优雅退出，3 副本集群扩一次容可能超过 **3 小时**。
- 摘 replica 期间流量被压到剩余副本上，如果此时利用率本就在上升，剩余副本可能 OOM 或 CPU 被限流——扩容动作本身会引发故障。
- Make Before Break（MBB）改成「先加后减」：新 pod 立刻以目标规格加入并接流量，旧 pod 之后再被逐个拆掉，滚动重启与资源挤压两个问题同时消失。
- 障碍来自 Kubernetes StatefulSet 的 ordinal 机制：pod 身份与启停顺序绑定在 `server-0/1/2` 上，无法任意拆掉 `server-0`。团队的解法是把 operator 重构为 **MultiSTS**——每个 replica 由自己的 StatefulSet 管理。
- 全量迁移（SingleSTS → MultiSTS）是一个约 **2 年**的项目，最后一批客户迁移耗时超过 1 年；期间在 ClickHouse 内核侧推动了 DDL、外部表引擎、物化视图、part 元数据同步等多处修复，`SYSTEM SYNC REPLICA` 也为此加了 `FROM` 修饰符。

## 导读

这篇文章讲的是 ClickHouse Cloud 一个看似纯运维、实际上牵动数据库内核的改动：把垂直扩容从「滚动重启」换成「Make Before Break」。作者把因果链摊得很清楚——扩容慢的根因不是 pod 启停慢，而是 StatefulSet 的 ordinal 让「拆掉指定 pod」这件事做不到；而拆不掉旧 pod、只能先摘流量，又会在扩容压力最大的时刻把负载压到剩余副本上。真正有价值的部分是后半段：为了在不停机的前提下把上千个集群从 SingleSTS 迁到 MultiSTS，团队写了独立的 migration controller、加了一层 mutex、用 Temporal 编排，并在 `ON CLUSTER DDL`、外部表引擎、物化视图、ReplicatedMergeTree 的 part 元数据、跨 AZ 拓扑这些地方逐个踩坑。读者能拿到一套「状态化服务如何做在线拓扑变更」的完整参考，以及「弹性」这个能力在数据库内核里到底需要补哪些洞。

---

ClickHouse Cloud 创建之初，做技术决策时最主要的考量是速度。为此我们决定让自研的 clickhouse-operator 借助 StatefulSets 来控制 server pod。

这是个合理的选择——Kubernetes StatefulSets 是运行 clickhouse server 这类有状态负载的首选。而且它也确实服务得很好。StatefulSets 给了我们很多优势：可以挂载 PVC（Persistent Volume Claims，持久卷声明）、可以做滚动重启、还可以只增加 replica 数量就完成扩容。

然而 clickhouse-operator 当时做了一个关键决定：所有 ClickHouse server replica 都由**单个** StatefulSet 管理。这同样是个合理的选择，有状态负载本来就应该这么处理。

但随着手动扩容和自动扩容进入视野，这个决定被证明是命运攸关的。在决定构建自动扩容基础能力时，我们判断大多数 ClickHouse 负载更适合纵向扩容（scale up）而非横向扩容（scale out）。因此现有的扩容系统都是按纵向扩容来设计的。

当一个服务需要更多内存或 CPU 资源时——无论是基于 autoscaler 的决策建议，还是客户手动触发——我们都**不**增减 replica 数量。相反，我们一次重启一个 replica，做滚动重启。重启之后，server pod 就以新的规格起来了。

> **注**：CPU:内存的比例目前保持不变。

## 理解 pod 驱逐（eviction）

值得花点时间弄清楚这究竟是怎么发生的。下面这张架构图展示了 ClickHouse Cloud 历史上是如何调整 pod 规格的。

![pod_scaling.png](https://clickhouse.com/uploads/pod_scaling_59ddb8e08c.png)

上图中两个有意思的组件是 autoscaler 和 mutating webhook。pod 的规格调整只可能在 pod 终止/重启时发生。因为正是在 pod 创建的那一刻，mutating webhook 拦截该 pod 并修改其 spec。这次修改让实际创建的 pod 带上我们期望的规格。从图中可以清楚看到，「合适的规格」由两个因素决定：客户设置的纵向扩容上下限，以及我们的推荐系统基于历史使用数据给出的建议。

同样显而易见的是，我们无法同时重启所有 replica。为了尽量减少 replica 上的中断，我们有一个 Pod Disruption Budget（PDB）。PDB 施加某些约束，例如任意时刻只允许 1 个 pod 重启。显然的后果是：对一个 3 副本集群来说，我们会做顺序的滚动重启。

另一个需要考虑的重要因素是：replica 的终止很少是瞬时的。server pod 上通常跑着各种任务——从长查询到备份等等。在试图驱逐 pod 时我们必须顾及这些。例如，如果有备份正在某个 pod 上运行，我们绝不驱逐它。对于长查询（我们的定义是运行超过 10 分钟的查询），我们最多等 60 分钟让它完成。如果到时仍未完成、而扩容确实必要，我们就继续驱逐该 pod。

上述情况的含义很重要——在最坏情况下，我们为了调整规格而驱逐一个 replica，它可能需要长达 1 小时才能优雅终止、然后才能重新起来。当一个 ClickHouse replica 重启时，它还必须初始化并加载表和字典——这一过程的耗时取决于集群中表和字典的数量。因此对一个 3 副本集群来说，这意味着调整整个集群的规格可能耗时超过 3 小时。显然，纵向扩容可能是个缓慢的过程。

## 资源紧张

![resource_crunch.png](https://clickhouse.com/uploads/resource_crunch_d03acf72b8.png)

扩容期间做滚动重启还有别的后果。偶尔，纵向扩容这一动作本身会让集群承受比原本更大的压力。原因在于：当一个 replica 被驱逐时，我们首先把它从负载均衡器上摘掉——既然知道它已被标记为待终止，我们就不希望它再接受任何新查询。这意味着原本分布在比如 3 个 replica 上的流量，现在只会分布在剩下的 2 个上。当然，这建立在「replica 终止后客户端会重试查询、并在过程中重新与 ClickHouse Cloud 建立连接」这个假设之上。

如果集群没有跑重负载，这可能不是什么大问题——比如说利用率正在下降、反正我们也要缩容。但如果利用率正在上升、集群需要更多资源（通过纵向扩容获得），把某个 replica 拿走 1 小时对集群可能就是有害的。事实上在最坏情况下，剩余 replica 可能在压力下崩溃，也可能被 OOM kill 掉，或者 CPU 被限流。

## Make Before Break

### 以及 StatefulSets 的局限

出于上述原因，我们需要一种更高效的纵向扩容方式。于是我们提出了所谓 Make-Before-Break 扩容。思路相当简单。

![limitations_stateful_sets.png](https://clickhouse.com/uploads/limitations_stateful_sets_d00ef2e1fb.png)

与其做滚动重启，不如立刻给现有集群增加容量。这立刻解决了前面描述的两个问题——不再有滚动重启，也不再出现资源紧张。

- 我们做「Make」操作，新 pod 被加入集群，得益于 webhook 它们以正确的规格起来。
- 然后做「Break」操作，它把旧 pod 标记为待废弃，旧 pod 最终被终止。

理论上这是个简单的想法，但实践中原生 StatefulSets 的限制让我们无法实现它。

> **为什么？**
>
> 因为 Kubernetes StatefulSets 是基于 ordinal（序号）的。StatefulSets 给每个 pod 分配一个固定的序号索引（例如 server-0、server-1、server-2），这个序号决定了它的身份和启动顺序。这种严格的序号排序意味着你无法轻易增加或删除任意 pod——在不打乱这个序列的前提下改变 replica 集合会变得复杂。对 Make-Before-Break 扩容来说，我们想先起新 replica（如 server-3、server-4）、再移除已有 replica（如 server-0、server-1），这种刚性就成了根本性限制。

![ordinals.png](https://clickhouse.com/uploads/ordinals_361d9e45f1.png)

所以当我们加上 server-3、server-4 和 server-5（我们的 Make 操作）之后，移除 server-0、server-1 和 server-2 并不是简单的操作。要让 MBB 成立，我们需要能拆掉任意 pod 的能力。

有一些变通做法，比如 [StatefulSet Start Ordinals](https://kubernetes.io/blog/2023/04/28/statefulset-start-ordinal/)，但它们有前提代价——比如移动起始序号仍然意味着我们要按严格顺序 break，而不是拆掉任意 pod。我们也探索过 [Advanced StatefulSet](https://docs.pingcap.com/tidb-in-kubernetes/stable/advanced-statefulset) 和 [CloneSets](https://openkruise.io/docs/next/user-manuals/cloneset/)，但它们都有一定局限，所以我们判断自研这个能力更好。

最终我们落地的方案在概念上相当简单——我们重构了 Kubernetes operator，给它加了一条独立的代码路径，让我们可以创建多个 StatefulSet，每个 StatefulSet 拥有自己的 server pod。

![sts.png](https://clickhouse.com/uploads/sts_df308bf747.png)

用这个办法，我们既能灵活地拆掉任意一个 StatefulSet，又能保留 StatefulSet 控制器管理每个独立 pod 的好处。这个方案相比直接管理 pod 还有更大优势：这意味着我们 operator 里潜在的 bug 影响运行中的 server pod 的可能性要小得多——只要 STS 对象还在，server pod 就会继续运行。

{{< figure src="/images/posts/clickhouse/blog-0636-make-before-break-faster-scaling-mechanics-for-clickhouse-cloud/01-compare.svg" caption="两种扩容路径的差别：滚动重启是「先减后加」，扩到一半时集群承载能力反而下降；Make Before Break 是「先加后减」，全程都有足够副本承接流量。" >}}

> 💡 **译注**：MBB 之所以值得为它重写 operator，关键在于它把「容量不足」的窗口彻底消掉了。滚动重启的时间下界不由 Kubernetes 决定，而由两个业务因素决定：长查询的 60 分钟等待上限，以及 pod 起来后加载表和字典的耗时。这两个都随集群规模增长，所以集群越大、扩容越慢——正好与直觉相反。而 MBB 里新 pod 是**先**以目标规格就绪、开始接流量，旧 pod 才退出，因此「容量」这个变量在整个过程中单调不减，扩容耗时只取决于新 pod 就绪速度。

## 在线迁移

### 自研 Kubernetes 控制器与 Temporal

去年我们在 ClickHouse Cloud 中以特性开关的方式推出了 MultiSTS 方案。所有新服务都以 MultiSTS 模式创建。但我们的存量集群中仍有相当一部分跑在旧的 SingleSTS 方式上。在允许查询继续运行的同时迁移这些服务，是下一个大任务。

### 在线迁移的要求

从 SingleSTS 到 MultiSTS 的迁移必须是**在线**的，因为我们希望避免客户停机。停机-启动式的迁移大概会更容易，但实际做在线迁移是个好主意——恰恰因为迁移本身也采用 MBB 风格（我们会 *Make* 新的 MultiSTS pod，再 *Break* 旧的 SingleSTS pod）。这对 MBB 策略本身是一次关键考验。如果它连集群的一次性迁移都做不了，我们几乎不可能指望它能在每一次扩容或升级事件中稳定工作。

因此在线迁移的要求如下：

1. 所有客户查询（INSERT/SELECT/DDL）应照常工作。
2. 我们需要把 catalog 从旧 replica 同步到新 replica。
3. 我们需要同步元数据，以避免任何潜在的数据丢失。
4. 迁移应当是可逆的——以防我们遇到问题。
5. 迁移期间应当能够处理「两个集群并存」（SingleSTS + MultiSTS）的中间状态。

这要求我们写一个新的控制器。为什么不重构现有的，而要新写一个？

* 它让主同步循环与迁移代码路径之间解耦得更好。
* 把迁移的复杂度与常规 reconcile 隔离开来很有好处——否则你可能给主同步循环引入 bug。
* 隔离之后，开发、维护和测试都大大简化。

### 实战中的迁移：MBB 风格

这个负责把编排从 SingleSTS 转到 MultiSTS 的自研控制器同样以 MBB 风格工作——控制器临时阻塞某个服务的 operator reconcile，创建 MultiSTS replica，把它的 SingleSTS replica 从负载均衡器移除，最后用横向扩容机制把它们缩掉（也就是「break」掉）。

迁移完成后，迁移控制器把控制权交回 clickhouse-operator 做常规 reconcile 操作。此时目标服务已经运行在 MultiSTS 模式。整个过程没有停机——迁移期间始终有 SingleSTS 或 MultiSTS 的 replica 可用于服务查询！

![Blog_MakeBeforeBreakAnimation_202503_V4.0.gif](https://clickhouse.com/uploads/Blog_Make_Before_Break_Animation_202503_V4_0_cf8f29b50c.gif)

### 构建维护模式

尽管这个控制器的编排步骤很小心，迁移期间仍有很多地方可能出问题。云操作——有些由客户触发（比如停止服务），有些是自动的（定时备份、基于服务活跃度的闲置处理）——会干扰迁移，可能引出非常复杂的场景。

为避免这种情况，我们在 ClickHouse Cloud 中引入了「维护模式（Maintenance Mode）」的概念，思路是利用「部分维护（Partial Maintenance）」——在这个模式下，通过共享 proxy 直接打到 replica 的 SQL 查询会继续工作，但云操作在维护期间被临时禁用。

![table.png](https://clickhouse.com/uploads/table_585f04cc38.png)

### 迁移编排——Temporal

这些迁移还有另一个重要方面——与其他系统的协调。触发迁移的信号需要传达给 Kubernetes 控制器，而迁移成功或失败的结果需要回传。

这些维护的编排通过 Molen 完成——这是我们自研的、基于 [Temporal](https://temporal.io/) 的自动化系统。Temporal 自带大量开箱即用的特性，我们在工作流中都用上了：

* **持久化执行（Durable Execution）**——这是我们利用的 Temporal 的关键能力。迁移结束后，我们希望把集群恢复到原始配置，所以需要一个地方存储这些配置。多亏 [Temporal 的 Activity Inputs and Outputs](https://docs.temporal.io/activities)，它们总是持久的、且能在工作流后续被引用，我们无需做任何手工数据库操作就得到了这一切。
* **故障检测**——如果迁移失败，我们希望收到通知并采取行动。借助 Temporal 这变得相当容易。
* **重试策略与超时**——禁用闲置、禁用自动扩容、禁用备份等操作通过我们的内部管理 API 完成。这些操作可能失败，因此有了 Temporal，我们得到了自动的故障检测。
* **调度能力**——因为我们有数千个需要执行的迁移，我们希望分批调度、以每天 10–20 个的速率执行。用 Temporal 的调度能力很容易做到。
* **可组合（Composable）**——我们很喜欢 Temporal 能把 activity 串起来这一点——一个 activity 的输出可以成为下一个的输入。这种可组合性带来了非常愉快的编程体验。
* **可扩展（Scalable）**——Temporal worker 自身的可扩展性在任何时候都不是问题。工作流一旦启动，任务就被调度到我们内部工具链 K8s 集群上运行的 Temporal worker 上，一切「就是能跑」。

我们创建了两个工作流：

* 一个「Watcher」父工作流，按周期调度运行，检查哪些集群被安排了维护，并在 Temporal 中为每个集群并发启动子迁移工作流。
* 子「Migration Workflow」——负责触发单个服务的迁移。
    * 执行一些关于维护的健全性检查，检查配置漂移和其他一些内部配置细节，然后把服务置为「部分维护模式」。
    * 捕获实例「状态」（因为状态在迁移过程中会变化）。
    * 与 migration-controller 通信。
    * 等待控制器本身发出的各种 Kubernetes 事件（Start、PodsReady、Finished）。
    * 迁移完成后，我们把实例从「部分维护模式」移出——集群状态恢复到迁移之前的样子。

![migration_orchestration.png](https://clickhouse.com/uploads/migration_orchestration_69d7d8ea4d.png)

{{< figure src="/images/posts/clickhouse/blog-0636-make-before-break-faster-scaling-mechanics-for-clickhouse-cloud/02-flow.svg" caption="在线迁移的编排链路：Temporal 的 Watcher 派发子工作流，工作流把服务置入部分维护模式并记录初始状态，migration-controller 执行 Make-then-Break，最后交回 operator 做常规 reconcile。" >}}

### 迁移控制器设计

#### 复用 operator 的原语

迁移控制器实现为主 operator 之上的一层包装，专门用于把迁移活动与常规操作独立编排。在迁移控制器内部，主 operator 已有的逻辑被复用于标准任务，比如同步数据库与表、以及集群配置。同时，那些负责协调与排序迁移步骤的迁移专属编排逻辑，则完全封装在迁移控制器自身内部。这种清晰的分离让迁移相关的关注点保持隔离、降低了运维风险。这个设计也让我们在必要时能轻松回滚迁移，在需要时退回常规 operator。

![operator_primitives.png](https://clickhouse.com/uploads/operator_primitives_848bcdb41d.png)

### 与 Kubernetes 控制器的同步

既有包装控制器、又让主 operator 对同一个 Custom Resource（CR）做 reconcile，问题在于现在有 2 个控制环作用于同一个资源。这可能是灾难性的，因为你再也无法推理 reconcile 的逻辑了。所以我们希望通过「任意时刻只允许单个控制器掌管」来控制这一行为。

为实现这一点，我们实现了一个互斥（mutex）机制，确保任意时刻只有一个控制器进程在执行。这保证了串行执行，防止两个控制器并发 reconcile 同一资源引发的问题。

![synchronization.png](https://clickhouse.com/uploads/synchronization_cad3213649.png)

> 💡 **译注**：为什么这里必须用互斥锁，而不能靠 Kubernetes 的乐观并发（`resourceVersion` 冲突重试）？因为冲突重试只保证「写入不丢」，不保证「两个控制环的决策不打架」：两边都基于各自读到的旧状态算出了下一步动作，然后先后写入，各自都「成功」了，但结果是一个把另一个的意图覆盖掉。对迁移这种多步骤、有中间态的操作来说，这种交错会让状态机停在错误的位置。用 mutex 把控制环降级为单写者，代价是可用性略降，换来的是可推理。

### 迁移中的挑战

虽然纸面上听起来相当标准，但 ClickHouse Cloud 每个客户跑的负载都是独特的，这意味着迁移绝非易事。这也是对 ClickHouse 动态增删 replica 能力、以及我们自己 MultiSTS 实现的一次重大压力测试。我们遇到了很多有意思的挑战。开发这次迁移时，ClickHouse Server 还没有在如此弹性的环境中被测试过，我们预期会在 replica 不断增删的集群中冒出许多新问题。

下面讨论其中一些挑战：

1. **在 `ON CLUSTER DDL` 查询未完成时丢弃 replica**。如果一个 replica 在待处理的 DDL 操作仍在队列中时被丢弃，对该 replica 主机名的 DNS 查询可能失败，因为主机名已不存在。

    **解决办法：** 我们提交了修复，确保 DDL 查询能更好地处理已被移除的 replica，并且不会阻塞整个集群。

2. **外部表引擎与连接缺失**。一些集群使用了[外部表引擎](https://clickhouse.com/docs/engines/table-engines/integrations)（例如 PostgreSQL、RabbitMQ、NATS），而它们已不再有活跃连接。在传统重启中，这些问题常被忽略；但在 MBB 迁移中——当全新的 replica 上线时——它们会试图复制这些外部依赖并失败。

    **解决办法：** 我们把集群置于 debug 模式以定位损坏的连接，有时自己修好；其他情况下，我们与客户一起恢复缺失的外部依赖。

3. **外部字典与外部依赖**。ClickHouse 中的外部字典可以引用外部表或存储（比如 S3）。引用缺失或配置错误会在新 replica 供给时造成失败。

    **解决办法：** 我们与 ClickHouse 内核团队合作，他们在 ClickHouse 本身修复了其中一些问题，让未来的迁移更稳健。

4. **物化视图的底层表已被删除**。如果某个物化视图的底层表在某个时刻被删除，新加入的 replica 会无法正确重建该表。

    **解决办法：** 内核团队贡献的另一处修复，确保系统在 MBB 迁移期间能正确重建所需的基础表。

![mvs_tables.png](https://clickhouse.com/uploads/mvs_tables_da1f1661af.png)

5. **Part 元数据同步问题**。在 ReplicatedMergeTree 中，本地 part 元数据存在 EBS 上。在 MBB 的缩容操作中，我们会在一个仍然存活的 replica 上运行 `SYSTEM SYNC REPLICA LIGHTWEIGHT`。该命令原本会尝试从所有其他 replica 同步 part，包括那些正在持续写入的新建 replica，从而导致僵局。

    **解决办法：** 我们加了 `FROM` 修饰符，只从那些不再处理流量的「即将 break」的 replica 同步。这样我们就能优雅地同步 part 元数据而不阻塞。

![part_sync.png](https://clickhouse.com/uploads/part_sync_174ee1687a.png)

6. **MultiSTS 拓扑故障**。我们的 MultiSTS 方案旨在把 replica 分散到不同可用区（或可用域）上。但某些场景会破坏期望的 `maxSkew` 约束（例如从 replica 集合 `[a, b]` 变成 `[a, b, c, c]`，然后移除 `[a, b]`，最后剩下 `[c, c]`——结果是不合法的分布）。

    **解决办法：** 我们细化了拓扑逻辑，确保在过渡期间新旧 replica 都满足可用区约束。

![multi_sts.png](https://clickhouse.com/uploads/multi_sts_aedc165a84.png)

很多时候，办法就是把集群置于 debug 模式、从我们这边修复问题。但另一些时候，办法是联系客户、和他们一起解决问题。在这次实践中我们发现了一些有意思的 ClickHouse 内核问题，并由内核团队修复了。所有这些工作最终让 ClickHouse 对这类操作更具弹性、更耐受。重要的是，「make before break」原则意味着这些问题从未干扰客户的生产负载。

我们花了很长时间才完成这些迁移，这是一个艰苦的过程。最终我们培养出了识别迁移问题并快速分诊的能力——这些问题通常是已知的，修复办法也简单（但并不容易），只有少数例外需要特殊处理。

随着 MultiSTS 迁移最终完成，ClickHouse Cloud 客户终于可以充分享受 Make Before Break 了！

真的是这样吗？

## 系统表

如果你是 ClickHouse 的常规用户，一定见过 ClickHouse 维护的[系统表](https://clickhouse.com/docs/operations/system-tables)。这些表主要用于调试目的——当某个查询、某个备份或整个集群出问题时，这些表是 ClickHouse 工程师第一个去看的地方。

许多系统表是内存中的、因此不持久。然而即便是那些持久化的表（通常是 `Engine = MergeTree` 且带 `_log` 后缀的表，例如 [`system.query_log`](https://clickhouse.com/docs/operations/system-tables/query_log) 和 [`system.text_log`](https://clickhouse.com/docs/operations/system-tables/text_log)）也一直是 replica 本地的。这意味着系统表没有使用 ClickHouse Cloud 客户通常可用的 [SharedMergeTree 引擎](https://clickhouse.com/docs/cloud/reference/shared-merge-tree)。原因相当简单——如果 SharedMergeTree 出了问题，通过系统表调试它的能力必须被保留下来。

但同时，我们非常希望在执行 Make Before Break 操作期间保留系统表。为此，ClickHouse 内核团队（具体是 [Julia Kartseva](https://github.com/jkartseva)）实现了一种新的基于 S3 的 Disk——[`s3_plain_rewritable`](https://clickhouse.com/docs/en/operations/storing-data#s3-plain-rewritable-storage)。通过把系统表从旧的 disk 类型迁到新的 `s3_plain_rewritable` 上，我们得以把所有系统表数据保留在对象存储上。再结合按表名、uuid 和对象存储路径来 **ATTACH** 表的命令，我们现在能在 MBB 操作期间保留系统表。

![system_tables.png](https://clickhouse.com/uploads/system_tables_045684441a.png)

### 系统表的 attach

attach 看起来是足够简单的操作，但它需要对系统表做非常细粒度的跟踪。我们修改了 clickhouse-operator，让它开始跟踪这些表及其 replica 名字。这很重要，因为每个 replica 都有自己的、replica 本地的 `system.query_log` 副本。当旧的 3 个 replica 消失后，我们希望具备把来自那 3 个 replica 的系统表 attach 到新创建的 replica 上的能力（理想情况下保持同样的表分布）。

这对留存（retention）也很重要。目前我们有 30 天的硬性上限。随着云上 MBB 操作（升级和扩容）越来越多，累积的系统表也越来越多。这会影响 replica 启动时间。我们目前正在探索改善途径。

> 💡 **译注**：这里「30 天上限」和「replica 启动时间」的联系值得注意：因为系统表要跟着 replica 一起被 attach，累积的 part 数量会直接转化成启动时要扫描和挂载的对象数。MBB 把「重启」从每小时一次变成每次操作都发生，于是这项原本被忽略的常数开销就被放大了——这也是为什么架构上更优的方案，反而会暴露存储层原来不成问题的细节。

## 结论

构建 MultiSTS、Make Before Break 和 Live Migrations 是一个约 2 年的项目。这涉及一长串各具独特挑战的客户。我们最终留下了不少「拖尾」客户，他们由于各种原因花了相当长时间才迁移完成。典型流程是：迁移几个客户 -> 遇到问题 -> 修复问题 -> 继续。我们也不得不非常主动地向客户沟通这些迁移的影响（通过 UI，以及给关键客户发邮件）。

我们还要处理一些有特殊要求的客户，工程师们亲力亲为地管理这些情况。重要的是，「make before break」原则意味着这些问题从未干扰客户的生产负载。

最终，我们花了 1 年多时间迁移最后一个客户，现在我们很高兴地报告：整个集群舰队都运行在 MultiSTS 上。我们成功为新的 Scale 和 Enterprise 层客户启用了 Make Before Break 功能。MBB 已经在数千个集群的扩容与升级操作中运行。结果是我们的扩容时间显著改善，这些集群不再受我们上面描述的问题困扰，比如中断或漫长的扩容时间。容量现在能相对快速地到位。

如果你有兴趣在云基础设施与数据库的交叉领域解决类似挑战，欢迎投递简历。我们在招人！

---

## 总结

- **扩容慢的根因在抽象层，不在执行层**：pod 启停并不慢，慢的是「必须先摘流量才能换规格」——而这一点源于单 StatefulSet 的 ordinal 约束。换掉抽象（MultiSTS）之后，滚动重启和资源挤压两个问题同时消失。
- **MBB 的本质是让容量单调不减**：先 Make 再 Break，全程有足够副本承接流量；扩容耗时不再由长查询等待（最多 60 分钟）和表/字典加载时间决定，而只取决于新 pod 就绪速度。
- **迁移本身是 MBB 的最好验证**：SingleSTS → MultiSTS 的在线迁移也走 Make-then-Break，这既是对策略的压力测试，也顺带保证了客户零停机。
- **两个控制环写同一资源必须串行化**：包装控制器与主 operator 并存时，靠 mutex 让任意时刻只有一个控制环生效，比依赖乐观并发冲突重试更安全——后者只保证写入不丢，不保证决策不打架。
- **弹性能力会向下打到内核**：`ON CLUSTER DDL` 遇到已删除 replica、外部表引擎连不上、物化视图底层表缺失、`SYSTEM SYNC REPLICA` 需要 `FROM` 限定、跨 AZ `maxSkew` 被打破——这些都不是 K8s 层能解决的，必须改 ClickHouse 本身。
- **系统表的持久化是容易被忽略的一环**：用 `s3_plain_rewritable` 把 replica 本地的 `_log` 表搬到对象存储再 ATTACH 回来，才能让 MBB 不丢调试信息；但累积的 30 天数据会拉长 replica 启动时间，这是一个新的待解问题。
