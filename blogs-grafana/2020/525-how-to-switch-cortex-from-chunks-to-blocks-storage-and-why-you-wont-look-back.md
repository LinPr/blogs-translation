# 如何把 Cortex 从 chunks 存储切到 blocks 存储（以及为什么你不会想回头）

> 原文标题：How to switch Cortex from chunks to blocks storage (and why you won’t look back)
> 原文链接：https://grafana.com/blog/how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back/
> 发布日期：2020-10-20

---

## 核心要点

- 切换分两件独立的事：**migration** 让在线集群的新数据开始写 blocks（改写入路径 + 双读），**conversion** 把历史 chunks 离线重写成 blocks，两件事可以分开做、分别回滚。
- 双读是迁移可行的前提：Cortex 现在能同时查询 chunks 与 blocks 并合并结果，也能合并来自 chunks-based 与 block-based ingester 的数据，因此迁移窗口内不会出现查询断档。
- `blocksconvert` 由三个角色组成：Scanner 扫描 chunks 索引表按天生成 plan，Scheduler 分发 plan，Builder 按 plan 下载 chunk 构建 block 并上传，多个 Builder 可并行加速。
- 转换后空间省 20%–60%，来源是样本去重、series 标签集只写一次 index、以及 block index 的字符串去重。
- 官方给出的换算基准：BigTable 索引表扫描约 100 GiB/小时，plan 文件约为索引表体积的 10%；1M series 一天的 block 约需 20 分钟构建、约 4GB 磁盘。
- Grafana Labs 已将多个生产集群迁到 blocks 引擎，官方口径是零停机、零中断，迁移期间查询性能无下降。

## 导读

Cortex 1.4 把 blocks 引擎做到了可用于生产，但真正卡住老用户的是另一件事：已经在跑 chunks 存储的集群，怎么切过去而不丢数据、不停机。这篇文章把切换拆成「迁移」与「转换」两半——前者动配置，后者动历史数据——并给出了双读、`blocksconvert` 三组件和几个可以拿来做容量估算的实测数字。读完你会知道切换的先后顺序、每一步依赖哪个能力，以及该拿什么指标去估算转换要跑多久、占多少空间。

---

如果你一直在关注 Cortex——[Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back&plcmt=in-text) 的长期分布式存储——的博客更新，想必注意到了最近的 [Cortex 1.4 发布](https://grafana.com/blog/2020/10/06/now-ga-cortex-blocks-storage-for-running-prometheus-at-scale-with-reduced-operational-complexity/?pg=how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back&plcmt=in-text)，它的重点是让对「blocks 引擎」的支持达到可用于生产的水平。Marco Pracucci 已经写过 [Cortex 里的 blocks 支持、它如何降低以超大规模运行 Prometheus 的运维复杂度](https://grafana.com/blog/2020/07/29/how-blocks-storage-in-cortex-reduces-operational-complexity-for-running-prometheus-at-massive-scale/?pg=how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back&plcmt=in-text)，以及 Grafana Labs 为什么在这件事上投入了这么多。所以这篇我要聚焦一个对长期使用 Cortex 的人很重要的问题：

**如果你现在跑的是以前的「chunks」存储，到底该怎么切换到 blocks？**

这个问题有两个部分的答案。第一部分我称之为「迁移」（migration），讲的是重新配置一个正在运行的生产集群，让新数据开始写进 blocks。第二部分我称为「转换」（conversion），处理的是已有的数据该怎么办。

## 把在线集群从 chunks 迁移到 blocks 存储

集群迁移的思路其实很简单：重新配置写入路径，让数据写进 blocks；再重新配置读取路径，让它既能查这些 blocks，也能查已有的 chunks 数据。

为了让这一切跑通，Cortex 需要补上几个缺失的功能，两条路径上也得修掉几个 bug。

现在，Cortex 已经[能同时查询两套存储并合并结果](https://github.com/cortexproject/cortex/pull/2747)，也能正确处理并[合并来自 chunks-based 与 block-based ingester 的数据](https://github.com/cortexproject/cortex/pull/3013)——而这正是迁移过程中查询 Cortex 会遇到的场景。

我们[制定了一套执行这次迁移的流程](https://cortexmetrics.io/docs/blocks-storage/migrate-cortex-cluster-from-chunks-to-blocks/)，并且已经成功迁移了多个支撑我们 [Hosted Metrics 服务](https://grafana.com/products/cloud/?pg=how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back&plcmt=in-text)的生产集群。

![迁移期间的读路径：写入路径改为落 blocks 之后，历史时间窗仍落在 chunks 里，querier 必须同时问两套存储并把结果合并，否则迁移那一刻的长区间查询会出现断档。](/images/posts/grafana/525-how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back/01-migration.svg)

> 💡 **译注**：为什么非要「双读」而不是「切完再看」？因为 Prometheus 的查询几乎总会跨越迁移时刻：一个 `rate(x[1h])` 的窗口大概率一部分落在 chunks 时代、一部分落在 blocks 时代。如果读取路径只认 blocks，迁移当天的长区间查询要么报错、要么静默返回残缺曲线——后者更危险。双读把「存储格式切换」变成对查询透明的一件事，代价是迁移窗口内每次查询都要扇出到两套存储再做合并，延迟会上升，所以要盯住迁移期间 querier 的耗时。另外，合并 ingester 数据这一条针对的是另一类不一致：迁移中同时存在两种 ingester，同一个 series 的近期样本可能从两边都返回，不去重就会双计。

## 把长期存储从 chunks 转换成 blocks

那旧数据怎么办？这就是转换流程的用武之地。

Cortex OSS 现在提供了一整套[做 chunks 到 blocks 转换的工具](https://cortexmetrics.io/docs/blocks-storage/convert-long-term-storage-from-chunks-to-blocks/)。我们把这套工具叫 `blocksconvert`，它由以下几部分组成：

- **Scanner**，读取 chunks 存储使用的 Cortex 索引，生成 plan。每个 plan 包含一组 series 和 chunk ID，它们要被写进同一个 block。因为我们用的是 1 天的 block，所以每个 plan 覆盖单个用户一天的数据。
- **Builder**，拿一个 plan，下载其中引用的 chunk，然后构建出一个 block 并上传到长期存储。之后 Builder 重复这个过程，直到没有更多 plan 可用。可以同时跑多个 Builder 来加快转换速度。
- **Scheduler**，负责把 plan 分发给 Builder。

这些工具协同工作，把已有的 chunks 转换成 blocks。

![blocksconvert 的三段式流水线：Scanner 按「单用户单天」切出 plan 写成文件，Scheduler 把 plan 派给空闲 Builder，Builder 下载 chunk、构建 block 并上传到长期存储；瓶颈只在 Builder 的磁盘与并行度。](/images/posts/grafana/525-how-to-switch-cortex-from-chunks-to-blocks-storage-and-why-you-wont-look-back/02-conversion.svg)

**在我们的转换过程中，我们算出 blocks 占用的空间比 chunks 存储少 20% 到 60%。**

促成这个缩减的有几个因素：

- 不同 ingester 产出的 chunk 里可能含有重复的样本（即便开了 chunk 同步也一样），但转成 block 时这些样本会被去重。
- 单个 series 的每个 chunk 都带有一个包含该 series 标签集的头部，这部分占了 chunk 总体积的相当大比例。转成 block 时，每个 series 的标签集只在 block 的 index 里写一次。
- block index 使用字符串去重来压缩索引体积。

**Builder** 已经针对「单个 block 内包含大量 series」做过优化，它唯一受限的是用于构建 block 的那块磁盘的剩余空间。

## 值得的回报

在 Grafana Labs，我们已经把多个生产集群迁移到 Cortex 新的 blocks 存储引擎，**全程没有停机或中断，迁移期间查询性能也没有下降。**

实际上，这里有一些来自我们基础设施上转换过程的数字：

- 扫描存放在 BigTable 里的索引表，速度约为 100 GiB/小时，生成的 plan 文件体积约为索引表的 10%。
- 为 1M series 构建一个包含一天样本的 block，大约需要 20 分钟。
- 这样为 1M series 生成的 block 约占 4GB 磁盘空间。

所以，如果你现在的 Cortex 还跑在 chunks 存储上，为什么不试试 blocks 呢？

---

## 总结

- **先分清两件事再动手**：migration 改的是集群配置（写入路径 + 双读），conversion 改的是历史数据（离线跑 `blocksconvert`）。迁移可以立刻止损，历史数据可以慢慢转，两者互不阻塞。
- **双读是切换的安全带，也是短期的成本**：没有它，跨迁移时刻的区间查询会断档；有了它，querier 在迁移窗口内要扇出两套存储，延迟上升是预期的，不是故障。
- **20%–60% 的空间收益来自三处去重**：重复样本、每个 chunk 重复的标签集头部、以及 index 里的字符串。收益大小取决于你原来的重复度，别把上限当预期。
- **转换的容量可以自己算**：索引扫描 ~100 GiB/小时、plan 约为索引的 10%、1M series 一天的 block 约 20 分钟 / 4GB，拿这三个数就能估出总时长和 Builder 需要多少并行度。
- **瓶颈在 Builder 的磁盘**：Scanner 与 Scheduler 都很轻，Builder 受限于构建 block 时的本地剩余空间，扩容就是加 Builder + 加盘。
- 一句话：这次切换真正换掉的是运维复杂度，不只是存储格式——一个 block 就是一段可独立上传、可独立校验的时间片，而 chunk 需要索引与存储两侧保持一致。
