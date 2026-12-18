# 稀疏直方图如何提升 Prometheus TSDB 的效率、精度与可合并性

> 原文标题：How sparse histograms can improve efficiency, precision, and mergeability in Prometheus TSDB
> 原文链接：https://grafana.com/blog/how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb/
> 发布日期：2021-11-04

---

## 核心要点

- Grafana Labs 与 Björn “Beorn” Rabenstein 在内部 hackathon 上把稀疏高分辨率直方图做成了可运行的 prototype，Prometheus TSDB 已能实验性地写入与读取这类数据。
- 存储形态是根本差异：传统直方图每个 bucket 一条 series（加 `+Inf`、`_sum`、`_count` 共 17 条），稀疏直方图把全部 bucket 塞进**一条** series。
- 实测索引体积下降约 **93%**（正好是 17 倍关系），chunk 体积下降 43%–48%，索引 + chunk 合计下降约 **40%–60%**。
- 精度相对误差从 **43% 降到 4.3%**，因为 bucket 由数据动态决定（实测一条系列用到 1 到 128 个 bucket），不再靠人拍脑袋定义边界。
- 索引便宜之后，按 `status_code`、`route` 这类标签做分区重新变得划算，而分区是过去直方图最不敢碰的操作。

## 导读

这篇是 2021 年 PromCon NA 演讲的配套文章，讲的是 Prometheus 长期被诟病的一个短板：直方图的 bucket 要人手定义，定义完还不能跨布局合并，而每条 bucket 都要占一条 series，代价高到让人不敢做标签分区。Grafana Labs 在 hackathon 里和 Björn Rabenstein 一起把「稀疏高分辨率直方图」推进到能跑的程度，并给出真实的抓取、TSDB 落盘与压测数据。文章从传统实现的三个问题讲起，依次拆解 exposition 侧的限制逻辑、chunk 的元数据与 delta-of-delta 编码，最后用两块实测数据说明收益和后续路线。读完你能判断这套改动为什么值得等，以及它离生产还有多远。

---

Grafana Labs 最近举办了[公司史上第一届全员 hackathon](https://grafana.com/blog/2021/10/01/highlights-from-grafana-labs-first-company-wide-hackathon/?pg=how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb&plcmt=in-text)，我们和 [Björn “Beorn” Rabenstein](https://grafana.com/author/beorn/?pg=how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb&plcmt=in-text) 联手，把稀疏高分辨率直方图（sparse high-resolution histograms）在 [Prometheus TSDB](https://grafana.com/blog/2020/07/27/what-recent-optimizations-in-the-prometheus-storage-engine-tsdb-will-enable-in-the-future/?pg=how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb&plcmt=in-text) 里做成了一个能跑的 prototype。

Prometheus TSDB 现在已获得实验性支持，可以存储和读取这种新的稀疏高分辨率直方图。在 PromCon 2021 上，我们公布了项目进行中的最新结果。（想深入了解稀疏直方图，可以看 Björn 写的[详细设计文档](https://docs.google.com/document/d/1cLNv3aufPZb3fNfaJgdaRBZsInZKKIHo9E6HinJVbpM/edit)。）

你也可以查看 Grafana Labs [ObservabilityCON 2021](https://grafana.com/go/observabilitycon/2021/metrics-platform/?pg=blog&plcmt=in-text) 上关于稀疏直方图的最新分享。

## Prometheus 里直方图已知的那些事

直方图到底是什么？

简单说，[直方图](https://grafana.com/blog/2020/06/23/how-to-visualize-prometheus-histograms-in-grafana/?pg=how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb&plcmt=in-text)是把数值观测按区间归类、并统计每个区间内观测次数的一种方式，用它看数据分布很有用，比如延迟指标。

Prometheus 目前的实现如下：每个 bucket 用一条 series 表示，每条 series 带一个标签声明区间的上界，以及取值小于等于该上界的观测次数。也就是说，计数是**累积**存储的（每个 bucket 包含更小 bucket 的计数）。此外还有一些额外的 series，比如装所有观测值之和的 `_sum`，以及装观测总数的 `_count`。

但当前这套直方图实现有几个问题。

第一，**用户必须手动定义 bucket**。这基本等于凭猜测决定边界该取多少，用户只能祈祷数据不会超出边界、也不会丢精度。这种方法很笨拙，我们更希望自动确定合适的 bucket 大小。

另一个问题是查询需要**同时跨时间和跨标签聚合**，而当直方图的 bucket 布局各不相同时，这种聚合根本做不了。理想情况下，不同的布局应该被选成互相兼容的，这样它们能合并在一起而不损失精度。

还需要**准确的估计**。误差率必须足够低，才能算出正确的分位数估计。这要求 bucket 更小，并且为意料之外的观测准备更多 bucket。

最后，我们相信**如果能降低直方图的成本，分区就会变得可行得多**。我们怀疑很多直方图用户并没有尽可能多地做分区，比如按 HTTP 状态码标签、按 route 或 path 标签分区。但如果直方图便宜得多，你想怎么分区都行。

下图对照了两种实现在 TSDB 里的存储形态差异：

![传统直方图把每个 bucket 摊成一条 series，17 条 series 才凑出一个直方图；稀疏直方图把 bucket 布局写进 chunk 元数据，一条 series 装下全部 bucket，索引项因此只剩 1/17。](/images/posts/grafana/783-how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb/01-series-model.svg)

## prototype 内部

原文用一个热力图的例子展示高分辨率稀疏直方图能带来什么样的洞察。当然，新直方图的用例和可视化方式远不止于此。

热力图里那条「带子」的宽度，反映观测值有多均匀。从左到右，先看到延迟整体缓慢上升，然后稳定下来；同时也看到请求变多（红色和橙色 bucket）。过了一段时间，新的 canary 被部署，一部分请求因此变快。等灰度发布完成，延迟变得更一致（整体也更低），但可预测性反而下降，因为观测值散布在很大的范围里。

又过了一段时间，系统的一部分开始表现异常，延迟猛涨。图上出现两条「慢」的带子，可能来自某个重操作，也可能来自冷缓存。热力图精确显示出问题从什么时候开始、到什么时候结束。问题结束之后，延迟继续上升，然后才稳定下来。

这只是我们希望从高分辨率直方图获得的洞察之一，但因为 Prometheus 里的 bucket 太贵，现在根本做不到。

下面讲讲我们在这个 prototype 里实现的 exposition 与 TSDB 编码，以及跑过的 benchmark。

## exposition 侧代码

稀疏直方图的插桩建立在现有插桩的基础之上。原文给出的示例代码里，橙色那条线暴露的是传统直方图。**sparse buckets factor** 定义了稀疏直方图的精度，也就是从一个 bucket 到下一个 bucket 的增长幅度。我们会按需动态分配足够多的 bucket 来容纳数据。

理论上它可以无限增长，不设上限。但为了限制资源消耗，你可以设一个上限。这个例子里我们把上限设为 150 个 bucket。

为了守住这个上限，exposition 会自动开启一个新的 chunk，只包含当前正在使用的 bucket（这类似 counter reset）。这种动作的发生频率也有限制，这里限制为每小时一次。我们预计这通常足以把 bucket 数控制在限额内；如果不行，精度会被自动降低（bucket 变宽），以减少 bucket 数量。

## chunk 编码（简化版）

数据被抓取之后，究竟是怎么存进直方图 chunk 的？这里有两个主要组成部分：chunk 开头是描述直方图精确形状的元数据，之后是逐个直方图样本。

元数据里有两个关键条目。第一个是 **schema**，就是一个描述增长因子的数字。前面的例子里我们展示了 1.1 的增长因子，这个值会被编码成一个简单的整数。

然后我们声明实际用到的是哪些 bucket。理论上 bucket 可以有无限多个，其中一部分承载数据，另一部分因为没有任何数据而需要被跳过。所以我们把它编码成一串条目：先声明跳过了多少个（未使用的）bucket，再声明接下来使用了多少个 bucket（这些我们会编码数据）。

这就是我们称之为**稀疏**直方图的原因——它是避开「维护所有未使用 bucket 的开销」的一种高效办法。

注意，仅这两个元数据条目，就已经完整、精确地描述了直方图的形状。

至于实际数据，我们借鉴了 Prometheus 现有普通时间序列的 XOR 编码，只是这里的字段更多，而且 bucket 的字段数量是可变的（数量可以从元数据推导出来）。

下图是 chunk 内部从元数据到样本的编码分层：

![chunk 头部的 schema 与 bucket 游程描述了形状，样本则是三级递进压缩：第一个样本全量存、第二个存 delta、第三个起存 delta-of-delta，只有浮点的 sum 字段沿用 XOR 编码。](/images/posts/grafana/783-how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb/02-chunk-encoding.svg)

第一个进来的直方图样本，我们把所有字段原样存储——整数、浮点数、整数序列都按原始值写。第二个直方图开始存 delta。从第三个直方图起，其余全部存 delta-of-delta。唯一例外是 `sum` 字段：因为它是浮点数，我们沿用与标准时间序列相同的 XOR 编码。

> 💡 **译注**：这里的三级递进是时序压缩的经典套路，关键在于「越晚的样本越可预测」。第一个样本是基线只能全量写；第二个样本与基线做差，数值量级立刻变小；第三个样本开始做二阶差分，只要数据平稳，delta-of-delta 就落在 0 附近，编码后只花几个比特。这也解释了为什么稀疏直方图能在 bucket 更多的情况下反而把 chunk 压小——压缩收益来自时序上的平稳性，与 bucket 个数关系不大。而 `sum` 因为要参与全精度浮点运算不能有损，只能退回 XOR。

所有这些数据写进一条位流，再序列化成字节块。一个 chunk 既包含描述直方图格式的完整元数据，也包含全部直方图样本。

## 稀疏直方图的测试环境

我们在 Grafana Cloud 的 dev 集群上给 Cortex gateway 同时插桩了传统直方图和稀疏高分辨率直方图。Cortex gateway 是挡在 Cortex 集群前面的组件，所有读写流量都经过它。我们还起了两个 Prometheus 实例：一个只抓传统直方图，另一个只抓高分辨率稀疏直方图。然后我们比较了「饱和状态」下的存储占用——也就是所有需要填满的 bucket 都被填满、稀疏程度较低的那种情况。

把两种场景下每个直方图占用的 series 数摊开看，差异一目了然：

| 观测项 | 传统直方图 | 稀疏高分辨率直方图 |
|--------|-----------|-------------------|
| bucket 对应的 series | 14 条（每个已定义 bucket 一条） | 0 条，bucket 全在 chunk 里 |
| `+Inf` / `sum` / `count` | 各 1 条 | 0 条，字段在样本内 |
| 每个直方图占用的 TSDB series | **17 条** | **1 条** |
| bucket 数量 | 固定，由用户在代码里写死 | 动态，实测 1–128 |

传统直方图那边我们有 14 条 series（每个已定义 bucket 一条），加上 `+Inf` 这条无限 bucket、`sum` 和 `count`，每个直方图对应 17 条 TSDB series。

稀疏高分辨率直方图那边，不同直方图系列的 bucket 数量是变化的。我们观察到它从 1 个 bucket 到 128 个 bucket 不等，而且是动态的。因为所有这些 bucket 都存在同一个 chunk 里，TSDB 里只需要一条时间序列就能代表一个直方图及其全部 bucket。

于是我们有两个被观测的数据块：Block A 抓了 18 小时数据，有 249 个直方图；Block B 抓了 2 小时数据，有 144 个直方图。series 数量上，传统实现是 17 的倍数，稀疏实现是 1 的倍数。两边抓的是同一个东西，但 Block A 的直方图数量接近翻倍，因为中间发生了一次 Cortex gateway 滚动发布，标签变化导致直方图数量增加。用稀疏直方图，我们可以用多得多的 bucket，却只占用一小部分 series，索引成本也随之下降。精确的索引节省数据在下面的 benchmark 结果里。

原文还给出了稀疏直方图数据块中部分序列的动态 bucket 快照，可以看到 bucket 数量差异极大。

举个例子：一条 PromQL 查询的代价可能极其便宜也可能极其昂贵，因此会产生各种不同的延迟，这类操作就需要更多 bucket。但另一些响应类型，比如错误或 gateway 超时，返回的延迟通常很一致，这类直方图只需要很少的 bucket，甚至只要一个。它们形成的 series 非常轻量。

这最终说明：把直方图按不同标签拆成多个直方图可能太贵了，因为 bucket 数量是动态的。

## TSDB benchmark

现在看 benchmark 结果。

先看索引大小：数据块的索引下降了约 93%。仔细看会发现这正好是 17 倍的缩减，恰好反映了传统与稀疏直方图所需 series 数量的比值。

再看 chunk：虽然这个直方图里的 bucket 更多，编码依然高效，体积分别下降约 43% 和 48%。把索引和 chunk 的体积合起来看，整体下降约 40% 到 60%。这也意味着 Prometheus 在这类直方图上占用的内存会同样减少，因为内存中的 Head block 使用的是与落盘 block 相同的 chunk 编码。另外，series 标签通常占用大量内存，而每个直方图只留一条 series 之后这部分也会减少。内存和磁盘空间的整体节省就是这么来的。

## 稀疏直方图的下一步

小结一下：我们在 Prometheus 里的稀疏直方图 prototype 去掉了定义 bucket 的麻烦，并让直方图可以轻松聚合与合并。

在测试中，我们看到精度提升（更细的 bucket 带来的）——相对误差从 43% 降到 4.3%，存储显著下降，索引下降 93%。索引在很大程度上决定了运维成本和资源消耗，所以这些结果看起来很有希望。

你可以把索引上的节省好好利用起来，因为新的稀疏直方图也让分区变得可行。正如观察到的，分区是次线性扩展的：只有那些确实需要很多 bucket 的 series 才会占用它们，很多 series 都会更轻量。相比之下，现有的传统直方图会为**所有**分区后的直方图分配所有 bucket/series。

到目前为止我们完成的工作，只包含抓取、写入 TSDB，以及在 TSDB 层读取原始直方图。但还有很多工作要做！

我们日程上最重要的一项是 PromQL 支持，让 PromQL 能原生处理这些稀疏直方图。我们还希望用 PromQL 在 recording rules 里创建稀疏直方图。此外还需要一个兼容层，把传统直方图和稀疏直方图桥接起来，让两者能协同工作。细节可以看 Björn 在我们 PromCon 演讲之后发布的 [PromQL 工作探索文档](https://docs.google.com/document/d/1ch6ru8GKg03N02jRjYriurt-CZqUVY09evPg6yKTA1s/edit#)。

我们还想拿更多数据来试，确定查询成本；而且因为索引大幅缩减，我们认为这些直方图的查找成本最终也会下降。

如果你对代码感兴趣，可以看 Prometheus 项目和 `client_golang` 仓库里的 `sparsehistogram` 分支。我们很想听听你的想法！

我们在 PromCon NA 2021 演讲上的 slides 在[这里](https://docs.google.com/presentation/d/1G2A7oAk6w76TBee6uVm25cmsaTWiXcTzq63YawvtRvg/edit?usp=sharing)。

---

## 总结

- **问题的根源是 series 数量，不是 bucket 数量。** 传统直方图的代价来自「每个 bucket 一条 series」，所以 bucket 越多索引越贵；稀疏直方图把布局搬进 chunk 元数据，索引项与 bucket 数彻底解耦，93% 的索引降幅就是这么来的。
- **能合并靠的是布局约定。** 用增长因子（schema）而不是任意上界来定义 bucket，任意两个布局只要 schema 一致就能无损合并，跨时间、跨标签聚合才成立。
- **精度与成本不再是取舍关系。** bucket 按数据动态分配，实测单条 series 用到 1–128 个，相对误差从 43% 降到 4.3%，同时存储还更省。
- **partitioning 是被解放出来的能力。** 过去按 `status_code`、`route` 拆直方图会成倍放大 series，现在只有真正需要多 bucket 的子集会变重，扩展呈次线性。这是这套改动最容易被低估的价值。
- **上线还缺三块。** PromQL 原生支持、recording rules 里的直方图构造、以及传统与稀疏之间的兼容桥接层。截至本文发布，prototype 只覆盖抓取、写入与 TSDB 层读取。
- 一句话：稀疏直方图把「直方图该长什么样」从用户的猜测交还给数据的分布，代价是需要在存储层重做一套 chunk 编码。
