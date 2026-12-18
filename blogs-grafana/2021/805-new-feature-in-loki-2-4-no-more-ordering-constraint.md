# Loki 2.4 新特性：不再有顺序约束

> 原文标题：New feature in Loki 2.4: no more ordering constraint
> 原文链接：https://grafana.com/blog/new-feature-in-loki-2-4-no-more-ordering-constraint/
> 发布日期：2021-12-04

---

## 核心要点

- Loki 2.4 取消「日志必须按时间戳升序摄入」的硬约束：乱序日志现在默认被接受，无需任何额外配置或升级步骤。
- 允许的乱序范围是一个**有效期窗口（validity window）**，上限为 `highest_timestamp_written - ingester.max-chunk-age / 2`；`max_chunk_age` 为 `2h` 时，最多可接受比该流最高写入时间戳早 `1h` 的日志。
- 每个租户可通过 `unordered_writes: <bool> | default = true` 单独覆盖默认值。
- 实现上的关键洞察是：只有 `ingester` 需要改。Loki 本就要处理多副本带来的重叠与重复日志，所以只要在下刷存储前把 block 重排好，查询侧无需改动。
- 内存中用一维 range tree 替代原来只追加的 headBlock 追加语义；在有序数据上仍保留「跳过 block」与「免重排」两项优化，因此性能几乎没有损失。
- 技术选型上排除了 skip list：它的空间放大代价与 ingester「内存昂贵」的前提冲突。

## 导读

日志必须有序写入，是 Loki 自诞生起最常被抱怨的限制之一，它把排序这件事推给了每一层中间组件。这篇由 Loki 维护者撰写的文章解释了 2.4 为什么能去掉它：先把问题范围收窄到 ingester，再用 range tree + 有效期窗口在内存与性能之间换取写入自由度。读完你会知道乱序写入的边界条件在哪、为什么「高度乱序」仍然有代价，以及升级到 2.4 到底需不需要改配置。

---

[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 的新版本[在 11 月发布了](https://grafana.com/blog/2021/11/10/loki-2-4-is-easier-to-run-with-a-new-simplified-deployment-model/?pg=new-feature-in-loki-2-4-no-more-ordering-constraint&plcmt=in-text)，我想借此聊聊其中最令人兴奋的特性之一。Loki 2.4 终于移除了「所有数据必须以时间戳升序摄入」的要求。取而代之的是，Loki 现在允许乱序日志，只要落在可配置的**有效期窗口（validity window）**之内（后面会细说）。本文会讲清这一切意味着什么，以及我们为什么为此激动。

如果你想了解更多，并想看看 Loki 团队的演示，请查看我们的 [ObservabilityCON 专场](https://grafana.com/go/observabilitycon/2021/easy-to-use-loki/?pg=blog&plcmt=in-text)。

## 简要背景

Loki 把**压缩后的**日志存放在对象存储中，这有助于维持极低成本的运营模式。（后台做了大量工作，以确保在没有优化 schema、也没有吃内存的存储节点的情况下仍然够快，但那是另一篇文章的话题。）Loki 不会在收到每一行日志后立刻写入存储，而是先在内存中缓冲，之后再以更大的块刷写出去。这被称为**写入去放大（write deamplification）**，它让我们能减少写入次数。当你的存储按操作次数而非仅按容量计费时，这是一种尤其有用的降本手段。Loki 在一个名为 `ingester` 的子组件中缓冲这些日志。

在深入了解 `ingester` 的内部机制、以及我们为支持无序写入所做的设计取舍之前，先理解一点 Loki 的数据模型很重要。

在 Loki 中，日志被分组为「流（stream）」，一个流就是一组唯一的标签名与标签值。例如下面这组唯一标签就决定了一个「流」，它通常可以类比为一个日志文件：

`{application="api", cluster="us-central", environment="prod"} =>`

而这些是与该流关联的日志集合（注意它们按时间戳递增排列！）：

```
[
(timestamp_0, "line 0"),
(timestamp_1, "line 1"),
(timestamp_4, "line 2"),
]
```

如果尝试追加一条时间戳更早的日志行，例如 `(timestamp_2, "oops old log line")`，就会触发 `out_of_order` 错误，该行被丢弃而不是被存储。这正是 Loki 2.4 要改变的行为。

下面进入正题，讲讲它是怎么实现的。

## 我们面对的约束

那么，放宽顺序约束到底是要解决什么问题，谁又能从中受益？虽然从定义上说，*移除*约束总是让事情更简单，但我想具体说明这项改动如何解决了终端用户以及第三方开发者面临的问题。

**终端用户：** 对简单的场景——比如 tail 一个始终有序的日志文件——要求有序日志并不难。但一旦引入聚合层就会变复杂。这类扇入（fan-in）部署相当常见：一个「傻瓜式」agent 把原始日志文件转发给中心化的聚合器，聚合器施加特定的字段映射等处理，再把文件转发给 Loki。结果就是，聚合之后的日志可能不再有序，而 Loki 等于在无意中把维护这些复杂且易错配置的责任，甩给了这个中间层。

**与 Loki 集成的第三方开发者：** Loki 团队维护 promtail agent，但还有很多其他 agent 可以把日志发送到 Loki。有时它们会加入批处理与重试这类优化。在负载之下，这些优化可能导致较新的批次*先于*较旧的批次被接受，于是 Loki 就会拒绝较旧的批次。这同样是一个难以排查、令人恼火的问题。

我还应该提一下**顺序与基数（cardinality，即存在多少个不同的日志流）的棘手交叉点**。有时摄入高基数数据源会极其低效，比如引入一个取值多且无上界的标签，例如 `request_id`。试图修正这个问题，往往最终会变成乱序日志、被覆盖的时间戳，或基数问题。这个坑我不打算挖太深，但可以看看我之前的[这篇文章](https://grafana.com/blog/2020/09/16/how-were-making-it-easier-to-use-the-loki-logging-system-with-aws-lambda-and-other-short-lived-services/?pg=new-feature-in-loki-2-4-no-more-ordering-constraint&plcmt=in-text)（正是本文例子的来源），以及 Ed Welch 那篇出色的[标签指南](https://grafana.com/blog/2020/08/27/the-concise-guide-to-labels-in-loki/?pg=new-feature-in-loki-2-4-no-more-ordering-constraint&plcmt=in-text)，深入阅读。

## 我们是怎么做到的

这个新特性始于一年多以前，我和 Ed（[@slim-bean](https://github.com/slim-bean)）下班后喝着啤酒时的一个思想实验：如果能把 Loki 的顺序约束去掉或放宽会怎样？这会让 Loki 的使用与集成大幅简化——但具体怎么实现？

前面提到，`ingester` 组件会在日志刷写到存储之前先缓冲它们。为了防止数据丢失，Loki 会为数据创建多个*副本*并存放在不同的 ingester 上，这样某个副本失败时还有其他副本可用。结果是，存储中平均存在不止一份数据，它们被分组成不同的「chunk」（压缩日志的集合）。而 Loki 在查询存储时，本来就已经能处理重叠/重复的日志。

回到顺序问题：这意味着，只要我们把这些日志在发送到存储之前重新排序、组织成有序的「chunk」，Loki 的其他子组件就能正常读取它们。

这就把问题隔离到了 ingester 这一处。那么，如何在那里高效地支持无序写入？我们需要兼顾两条原则：

**1. 内存压力（空间）** ingester 在内存中缓冲日志，这意味着它对内存表示*有多大*极其敏感。日志会先累积到更小的 **block** 中并分别压缩，然后拼起来组成一个 **chunk**，再发送到存储。无论以哪种方式在内存中插入日志，我们都要顾及空间，因为内存很贵。

历史上，写入是以单调递增的时间戳顺序被接受到 **headBlock** 的，headBlock 会周期性地被「切（cut）」成一个压缩的、不可变的 block。这些 block 随后被组合成一个 chunk，持久化到存储。

```
    Data while being buffered in Ingester          |                                Chunk in storage
                                                   |
    Blocks                    Head                 |       ---------------------------------------------------------------------
                                                   |       |   ts0   ts1    ts2   ts3    ts4   ts5    ts6   ts7    ts8    ts9  |
--------------           ----------------          |       |   ---------    ---------    ---------    ---------    ---------   |
|    blocks  |--         |  head block  |          |       |   |block 0|    |block 1|    |block 2|    |block 4|    |block 5|   |
|(compressed)| |         |(uncompressed)|          |       |   |       |    |       |    |       |    |       |    |       |   |
|            | | ------> |              |          |       |   ---------    ---------    ---------    ---------    ---------   |
|            | |         |              |          |       |                                                                   |
-------------- |         ----------------          |       ---------------------------------------------------------------------
  |            |                                   |
  --------------                                   |
```

由于 Loki 的顺序约束，这些 block 保持着单调递增的时间戳（缩写为 `ts`）顺序，其中：

```
start       end
ts0         ts1          ts2        ts3
--------------           --------------
|            |           |            |
|            | --------> |            |
|            |           |            |
|            |           |            |
--------------           --------------
```

这让我们能在内存中存放更多数据，因为每个 block 都是从 headBlock 切出后被压缩的。在移除顺序约束之后，我们仍然沿用这个模式来降低内存压力，尽管 block 之间与 chunk 之间的顺序不再有保证。那么，如何保证无序的写入与读取依然*够快*？

**2. 速度（时间）** 当 ingester 只接受有序日志时，在内存中遍历它们很容易。这一点我们同样要考虑，以确保读延迟不受影响。

我们考察了不少可以任意顺序插入、但能按序高效遍历的数据结构，最终把选择范围收敛到**[跳表（skip list）](https://en.wikipedia.org/wiki/Skip_list)**与**[平衡二叉树](https://en.wikipedia.org/wiki/Binary_search_tree)**两类方案之间。跳表因为空间放大代价而不那么有吸引力。（记住，我们很在意内存的最小化。）

最终我们选择了树——具体来说是一维的[范围树（range tree）](https://en.wikipedia.org/wiki/Range_tree)，它的基准测试结果更好。不过，*任何*方案都不会比原先顺序约束所保证的「只追加」更高效。问题就变成了：为了这项更强的功能，我们愿意付出多少性能代价？又该如何把它降到最低？

记住，Loki 会把写入序列化为压缩的 **block**，再分组为 **chunk**。当 block 之间的顺序有保证时（如顺序约束下的情况），查询时就可以*跳过*不需要的 block。对于按序到达的数据，Loki 仍然会应用这一优化。此外，由有序 block 组成的 chunk 在刷写到存储之前也无需*重排序*。这两项收益让 Loki 在处理有序数据时几乎不损失性能。高度无序的数据在查询时需要检查更多 block，并在刷写存储前需要重排序，但在我们开发到生产的各种工作负载中，这一点还没有变得明显。

下图说明默认配置下这两条路径的差别：

![有序数据仍享受「跳过 block」与「免重排」两项优化；高度乱序数据要检查更多 block 并在 flush 前重排序，代价体现在查询与刷写两端。](/images/posts/grafana/805-new-feature-in-loki-2-4-no-more-ordering-constraint/02-ordered-vs-unordered.svg)

> 💡 **译注**：为什么排序这件事必须发生在内存里的 head block，而不能放到查询时做？因为 Loki 的存储形态是「压缩后的 block 拼成 chunk 写对象存储」，压缩后的 block 是不可变的——想在里面插一条早于块内时间范围的日志，唯一办法是解压、插入、重压，代价极高。所以要么在写入端要求有序（旧方案，把负担外推给用户和中间层），要么在内存里维护一个可任意插入且能按序遍历的结构（新方案，负担落回 ingester 的内存与 CPU）。这就是为什么选型的两个评价维度是「空间」和「时间」——它们恰好是 ingester 唯一的两项资源。

## 生效方式

无序写入已成为 Loki 2.4 的默认运行模式，这意味着不需要任何额外配置或升级步骤。这会立刻简化许多与日志摄入相关的边界情况，带来更轻松愉快的使用体验。你也可以按租户覆盖该行为，通过开关 `unordered_writes: <bool> | default = true`。

Loki 接受的乱序日志最早可回溯到 `highest_timestamp_written - ingester.max-chunk-age / 2`，也就是**有效期窗口**。这意味着当 `max_chunk_age` 为 `2h` 时，Loki 会接受比该流最高已写入时间戳早最多 `1h` 的乱序写入。之所以这样设计，是为了避免出现意外的存储成本——比如过去一周每小时只写一行日志，这会迫使 Loki 创建大量仅含单条日志的 chunk。

下图示意一条日志从乱序到达，到被排序、压缩并最终落盘的完整路径：

![乱序写入把排序推迟到 ingester 内存中的 head block（range tree），切块压缩后的 block 再拼成 chunk 刷写到对象存储。](/images/posts/grafana/805-new-feature-in-loki-2-4-no-more-ordering-constraint/01-ingester-write-path.svg)

这个新特性的设计与实现过程让我们极为兴奋，它既催生了一批新的用例，也拆除了既有用例的门槛。这种「开箱即用」的特性会改善 Loki 的使用体验，而这正是我们一直坚持的目标，尤其是在项目不断成长的过程中。

希望你喜欢 [Loki 2.4](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)！欢迎保持联系并告诉我们你的想法——无论是在 GitHub 上、[Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=new-feature-in-loki-2-4-no-more-ordering-constraint&plcmt=in-text) 的 #loki 频道，还是在我们的社区会议中！

*上手 [Grafana Loki](https://grafana.com/oss/loki/?pg=new-feature-in-loki-2-4-no-more-ordering-constraint&plcmt=in-text) 最简便的方式是 Grafana Cloud，它有[免费与付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=blog&plcmt=in-text)覆盖各种用例。如果你还没在用 Grafana Cloud，[现在就免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。*

---

## 总结

- **升级即生效，不需要改配置**：无序写入在 2.4 里默认开启；只有需要关掉时才要显式设置 `unordered_writes: false`，而这是按租户生效的开关。
- **「允许乱序」不等于「允许任意久远的乱序」**：窗口上限是 `max-chunk-age / 2`。默认 `2h` 的 chunk 年龄意味着只能回补 1 小时内的日志，更早的数据依然会被丢弃——用批量回填方式导入历史日志时，这一条最容易踩坑。
- **高度乱序仍然有性能代价**，只是作者的生产负载尚未观察到明显影响：代价发生在查询（要检查更多重叠 block）和 flush（要先重排）两端，而不是写入被拒绝。压测这类场景时要同时看查询延迟和 ingester 的内存。
- **这项改动只动了 ingester**，因为 Loki 本就为多副本一致性处理过重叠/重复日志；如果你在自己维护 fork，要改的边界比想象中窄。
- **窗口设计的目的之一是防止存储成本失控**：若无限制地接受稀疏的远古日志，会产生大量「每块只有一行」的 chunk，压缩率归零。
