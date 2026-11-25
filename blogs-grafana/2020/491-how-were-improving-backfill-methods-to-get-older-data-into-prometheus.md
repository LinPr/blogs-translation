# 我们如何改进 backfill 方法，把更早的数据导入 Prometheus

> 原文标题：How we’re improving backfill methods to get older data into Prometheus
> 原文链接：https://grafana.com/blog/how-were-improving-backfill-methods-to-get-older-data-into-prometheus/
> 发布日期：2020-09-03

---

## 核心要点

- backfill 不是往 Prometheus 推实时数据，而是批量导入大量历史数据；2020 年 9 月时有两个进行中的实现。
- 第一个是 retroactive rule persistence（对应 Prometheus 最老的 open issue #11）：用 `promtool backfill rules` 按指定时间范围重算 recording rules，解决「加了 rule 之后 30 天视图只有一部分有数据」的问题。
- 第二个是 CSV 批量导入，POC 见 PR #7586，基于 Dipack 的 PR #5887，已经能跑通。
- CSV 格式的核心列是 `metric_name,label_name,label_value,timestamp_ms,...,value,type,...,unit,...`，但仍需简化：标签列按最大指标展开会产生大量空列，也可能暂不支持 exemplar。
- 还缺批处理：现在是一次性把所有数据写进内存再统一 flush，应该改成按 2 小时一个 block 周期性落盘（代价是无法处理乱序数据）。
- 两者都是 offline 工具型方案（生成 block 后手工移到 data 目录），社区还想做 online backfill，通过网络直接推 streams/blocks。

## 导读

这篇回答的是一个具体的运维难题：Prometheus 里的历史数据是「从现在开始」的，那新加的 recording rule 怎么补上过去 30 天，从别的监控系统迁过来时那三年历史数据又怎么进来。作者（Grafana Labs 的 Ganesh Vernekar）把当时两条并行的实现路线讲清楚了：一条是让 `promtool` 重算历史 recording rules，一条是从 CSV 批量导入，并坦白了各自还差什么——格式要不要简化、缺不缺 batching、乱序数据怎么办。读完你能判断自己该等哪个工具、迁移时 CSV 长什么样，以及为什么 online backfill 被排在了最后。

---

几周前，我和 Red Hat 的首席软件工程师 Bartek Plotka 在 [KubeCon + CloudNativeCon EU](https://events.linuxfoundation.org/kubecon--cloudnativecon-europe/) 上做了一场 [Prometheus](/oss/prometheus/?pg=how-were-improving-backfill-methods-to-get-older-data-into-prometheus&plcmt=in-text) 深度分享。我们聊了很多话题，亮点包括 Prometheus 的扩展、remote-write 和元数据。分享最后我们做了一个小 demo，演示如何从 CSV 文件把数据导入 Prometheus。

我想借这篇博客进一步讲清 Prometheus 里 backfill 的现状。但首先我要澄清 backfill 是什么：它不是把实时数据推进 Prometheus 的办法，而是批量加载大量更早数据的手段。

目前有两种进行中的 backfill 实现，我希望它们都能很快被合并！

### 回溯式规则持久化（Retroactive rule persistence）

目前 Prometheus 里最老的 open issue 标题是[「Persist Retroactive Rule Reevaluations」](https://github.com/prometheus/prometheus/issues/11)，我想在这里展开一下。

在 Prometheus 里，[recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/#recording-rules) 不过是周期性执行（默认 1 分钟一次）的普通查询，结果被存进另一个指标。这样你就能快速加载 dashboard，并降低 Prometheus 的负载。

举个例子：如果你有一个跨七天的 dashboard，里面的查询做 `sum(high_cardinality_metric)`，而 `high_cardinality_metric` 匹配超过 10 万条时间序列，那你就要为过去七天加载大量样本再求和。如果 dashboard 还设了自动刷新，情况更糟——它会给 Prometheus 带来持续负载。

为了抵消这个开销，我们可以写一条 recording rule：`job:high_cardinality_metric:sum = sum(high_cardinality_metric)`，每分钟执行一次。它只考虑最新的点，而不是过去七天的所有点。

在 dashboard 里，你不再用上面那个查询，而是用 `job:high_cardinality_metric:sum`，它只返回七天里的单条序列。这快得多，对 Prometheus 的负载也低得多。

recording rules 在 Prometheus 里被大量使用，是最受欢迎的特性之一。但它们并非没有缺点。

大多数情况下，你在创建 dashboard 或给服务加 instrumentation 时并不知道基数或查询负载有多大，所以一开始不会去写 recording rules。只有等 dashboard 做出来、用起来之后，你才会发现需要 recording rules。可是一旦你加上了，新的记录指标只从你添加 recording rule 的那一刻开始存在。这意味着你不能在加 rule 的瞬间就切换 dashboard——你会看到一张几乎空白的图。对那种默认就看 30 天的 dashboard 来说这尤其痛苦，因为你得等一个月才能切到 recording rules。

> 💡 **译注**：这个问题之所以棘手，根源在于 Prometheus 的存储模型——recording rule 的产物和普通样本一样，是按时间顺序追加进 head block 的，没有「回填历史」这条路径。所以 rule 只有「从现在开始生效」这一种语义，过去的时间窗口在物理上就是空白的。这也解释了为什么修法不是改存储，而是让 `promtool` 在离线状态下按给定时间范围跑一遍规则、生成对应的 block——本质上是把 Prometheus 自己的查询能力当成一个批处理引擎来用。

为解决这个问题，我们的 community bridge mentee [Jessica Greben](https://github.com/JessicaGreben) 写了一份很棒的[设计文档](https://docs.google.com/document/d/16s_-RxYwQYcb4G4mvpmjPolEbD24o54a1LPqJ538Vhc/edit#)，甚至已经提交了[一个 WIP PR](https://github.com/prometheus/prometheus/pull/7675)。思路是给 promtool 加一个命令 `promtool backfill rules`，你指定 recording rules 和想要回填的时间范围。如果你有想法，请去评论！

### 从 CSV 批量导入数据

另一种 backfill 是简单的批量导入。这是用户经常提的需求，用例也很多。比如你想把一些数据加载进 Prometheus 以便用 PromQL 分析；或者你正在从别的监控系统迁移，想把更早的数据（有时是三年的量）搬进 Prometheus。

我们在最近一次 [dev summit](https://docs.google.com/document/d/1yuaPKLDvhJNXMF1ubsOOm5kE2_6dvCxHowBQIDs0KdU/edit) 上讨论过简单的批量导入，并决定支持 CSV 和 OpenMetrics 两种格式。基于此，Bartek 写了一个从 CSV 导入的[快速 POC](https://github.com/prometheus/prometheus/pull/7586)，并在演讲里做了 demo。它是基于 [Dipack](https://github.com/dipack95) [之前的 PR](https://github.com/prometheus/prometheus/pull/5887) 做的。而且它基本能跑通！

demo 在这里：

在把它做成官方工具之前，还有几件事要定下来，首先是就 CSV 格式达成共识。当前格式是：

```
metric_name,label_name,label_value,timestamp_ms,label_name,label_value,help,value,type,exemplar_value,unit,exemplar_timestamp_ms

metric1,pod,abc-1,1594885435,instance,1,some help,1245214.23423,counter,-0.12,bytes because why not,1

metric1,pod,abc-1,1594885436,instance,1,some help,1.23423,counter,-0.12,bytes because why not,1

metric1,pod,abc-2,1594885432,,,some help2,1245214.23421,gauge,,bytes,
```

我们计划把格式稍微简化一点。例如，标签最多的指标需要多少组 `label_name`、`label_value` 列，就得声明多少组，这会让小指标留出一堆空列。也许更简单的做法是把整个 metric 当成一个字符串放进去，加载时再解析。另外也许先放弃对 exemplar 的支持，等它成为 Prometheus 的一等公民再说。（有反馈？写[这里](https://github.com/prometheus/prometheus/pull/7586)。）

第二个欠缺的是 batching。今天我们会打开多个 block，把所有数据写进内存，最后一次性 flush。更合理的做法是一次写入两小时的数据，周期性地刷到磁盘。如果 CSV 里的数据不是有序的，这件事就很难做——但也许我们该只支持有序数据？

这些都是很小的改进，我认为这个 PR 大体上已经到位了，我们（Grafana Labs 和 Bartek）这个月会专门花些时间把它清理好。

### 更多 backfill

我们还没完！上面两种方法都是基于离线工具的方式：你跑一条命令生成 block，然后把 block 移到 Prometheus 的数据目录。我们还想支持在线 backfill，也就是通过网络把 streams / blocks 推给 Prometheus。这在同一次 dev summit 上讨论过，我们在思路上有粗略共识，但对具体怎么实现还没有定论。

话虽如此，一旦离线 backfill 工具发布，我们会持续收集反馈。然后我们会用这些经验和反馈，为用户设计一个高效且实用的在线 backfill 方案。

最后我想指出，backfill 只是我们聊的内容中很小的一部分，你绝对应该去看那段视频！

---

{{< figure src="/images/posts/grafana/491-how-were-improving-backfill-methods-to-get-older-data-into-prometheus/01-offline-backfill.svg" caption="离线 backfill 的共同形态：用 promtool 在 Prometheus 之外按时间范围生成 block，再把 block 移进数据目录，由 Prometheus 启动时加载。" >}}

## 总结

- **backfill 解决的是「历史窗口」而不是「实时写入」**：它把过去的数据一次性变成 block，而不是给 Prometheus 增加一条实时推数据的通道；实时写入仍然走 remote-write。
- **两种方法的取舍很清楚**：回溯式规则重算保住了 recording rules 的语义一致性（算出来的值和你当时就配了 rule 应当一致），但只能补 Prometheus 自己算得出来的派生指标；CSV 导入能搬任意来源的原始样本，代价是格式要自己拼、单位与类型容易写错。
- **加 recording rule 之前先想好 30 天视图**：一旦切到 rule，切换时刻之前的图就是空的，所以「先补跑 backfill 再改 dashboard」是唯一避免断层的顺序。
- **CSV 格式当时还在变**：列是按最大指标展开的稀疏表，官方打算简化成「整条 metric 一个字符串 + 加载时解析」，并可能先砍掉 exemplar——照抄当时的格式写迁移脚本要留意这一点。
- **乱序数据是 batching 的前提条件**：想按 2 小时一个 block 周期落盘，就必须假设输入有序；这条约束最终可能会变成对用户的硬要求。
- 一句话：2020 年 Prometheus 的 backfill 还停在「离线生成 block、手工搬运」的阶段，在线方案要等离线工具跑出真实反馈之后才设计。
