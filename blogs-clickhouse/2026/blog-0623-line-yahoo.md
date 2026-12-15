# LY Corporation 如何用 ClickHouse 观测全球最大规模的 Kafka 部署之一

> 原文标题：How LY Corporation uses ClickHouse to observe one of the largest Kafka deployments on earth
> 原文链接：https://clickhouse.com/blog/line-yahoo
> 发布日期：2026-02-09

---

## 核心要点

- LY Corporation（LINE 与 Yahoo! Japan 合并而成）的 Kafka 平台峰值处理 **3100 万条消息/秒**，每天超过 **1 万亿条消息、2.6 PB I/O**，运行在 **200+ broker** 之上，服务 **25,000+ 客户端服务器**。
- Kafka 的 API 请求日志（produce、fetch、consume、broker 间复制、管理操作）被拦截、序列化为 Protobuf 写入内部 Kafka，再由 log ingestor 批量写入 ClickHouse，**每秒 700 万行**，累计超过 **4.1 万亿行**。
- 这套数据只用 **24 个 ClickHouse 节点**就撑住了。选型三要素是：SQL 兼容性、列式压缩率、性能与水平扩展能力。
- 靠这份请求日志，团队用一条跨数十亿行的 SQL 定位到一个 **Produce 与 ListOffsets 之间的竞态条件**，从而把猜测变成可提交给 Kafka 上游的补丁。
- 可观测性栈是分层的：端到端探测、Async Profiler（CPU/JVM）、内核层（delay accounting、eBPF、按盘采集、SMART），最下面是 ClickHouse 支撑的 API 请求日志。
- 结论：在「没人遇过的问题」成为日常的规模上，可查询性比仪表盘数量更重要——你要能对任意时刻的系统行为做**取证**。

## 导读

当 Kafka 大到你只能跑在「开源项目从没设想过的负载」上，排障就不再是看仪表盘，而是要在数千亿条记录里找那一毫秒发生了什么。LY Corporation 用 ClickHouse 存下每秒 700 万行的 Kafka API 请求日志，把「假设」变成「证据」。这篇文章复盘了他们的一次真实排障：produce 失败、复制停滞、offset 倒退，最后定位到 Kafka 内部的竞态。读完你能理解超大规模可观测性栈该分几层、为什么 API 层日志不可替代，以及为什么 24 个节点就够。

---

LY Corporation 用 ClickHouse 观测着全球最大规模的 Kafka 部署之一：每天处理超过 1 万亿条消息、2.6 PB 的 I/O。ClickHouse 每秒摄入 700 万行 API 日志，让毫秒级的排障在大多数传统可观测性工具根本触及不到的规模上成为可能。仅用 24 台服务器，LY 就能实时分析超过 4.1 万亿行数据，帮助工程师定位 Kafka 上游的 bug 并改善性能。

要理解 [LY Corporation](https://www.lycorp.co.jp/en/)，你得把尺度想得很大。不是「大型科技公司」那种大，而是「全国性数字基础设施」那种大。LY 由 LINE 与 Yahoo! Japan 合并而来，运营着日本最流行的即时通讯应用、全国最大的新闻门户之一、一个庞大的支付生态，以及无数在它们之间搬运数据的后端服务。

很少有系统能比 LY 全公司范围的 Apache Kafka 平台更好地体现这种规模。它是公司的中枢神经系统——承载从应用日志到微服务事件再到游戏内遥测的消息总线。峰值时，该平台每秒处理 3100 万条消息。加起来就是每天超过 1 万亿条消息和 2.6 PB 的 I/O。

"这是一个极其大规模的 Kafka 集群，"LY Kafka 平台团队的高级软件工程师兼技术负责人 Haruki Okada 说。"规模非常庞大——大概是全球最大的部署之一。"

正如 Haruki 在[我们 2025 年 6 月东京可观测性 happy hour](https://clickhouse.com/jp/videos/tokyo-o11y-happy-hour-line-corp-18jun25) 上所解释的，在这种规模上跑 Kafka，意味着会遇到别人从未见过的问题。解决它们需要一种大多数公司根本达不到的可观测性水平——以及一个足够快、足够省成本、对开发者足够友好的数据库来跟上节奏。

## 独一无二的 Kafka 部署

用 Haruki 的话说，Kafka 是"我们最受欢迎的中间件之一"。他没夸张。LY 几乎什么都用它：服务之间经典的 pub/sub 通信、日志管道、异步处理、游戏内数据流式传输，以及让内部系统间数据库保持同步的 CDC 流程。只要一个服务会产生数据，它大概率会碰到 Kafka。

但真正的挑战不只是用例的多样性，而是**体量**。LY 的 Kafka 平台运行在 200 多个 broker 上，服务超过 25,000 台客户端服务器。到了这个负载水平，哪怕极小的低效都会滚雪球般变成生产事故。

而且由于 Kafka（最初在 LinkedIn 开发、2011 年开源）从来不是为每天万亿条消息的负载设计的，LY 经常发现自己身处无人涉足的领域。用 Haruki 的话说："在这种规模上运行时，我们会撞上世界上还没有别人遇到过的问题。"一路下来，他们追踪并为上游贡献了修复：从日志删除中的竞态条件，到一个由意外 `fsync` 调用引起的隐蔽性能问题，再到一个会在连接突增时拖垮性能的 Linux 内核问题。

"这类问题可能每天都在冒出来，所以可观测性变得极其重要，"Haruki 说。"我们会分析每个问题的根本结构，而要触达根因，我们需要对整个系统栈的每一部分都有最大程度的可观测性。"

## LY 的多层可观测性栈

为了在这种规模上跑在问题前面，LY 团队搭出的可观测性栈更像一间完整的研究实验室，而不是典型的监控配置。

![Line Yahoo User Story Issue 1233 (2).jpg](https://clickhouse.com/uploads/Line_Yahoo_User_Story_Issue_1233_2_e2c7e6071a.jpg)

多层可观测性栈采集 Kafka、JVM、内核与磁盘指标，用于实时诊断。

在最上层，他们运行一个持续测量端到端性能的探针——一条消息从 producer 到 broker 再到 consumer 走完全程要多久。在其下，他们用 Async Profiler 持续剖析 Kafka 进程，捕获 CPU 行为和 JVM 层洞察，帮助定位热点。再往下，他们做得更深：用 delay accounting、eBPF 工具、按磁盘的读采集器以及 SMART 数据 exporter 对 Linux 内核做埋点。如果内核调度器抖了一下，或者某块盘开始有异常行为，他们都知道。

但当事情出问题时，最重要的那一层是由 ClickHouse 支撑的 Kafka API 请求日志管道——因为正是在那里，LY 能看到系统在任意给定时刻到底在做什么。每一笔发往 Kafka 的请求——produce、fetch、consume、broker 间复制、管理操作——都会被拦截、通过 Protocol Buffers 序列化、推入一个内部 Kafka 集群，然后由一个 "log ingestor" 消费并大批量写入 ClickHouse。

{{< figure src="/images/posts/clickhouse/blog-0623-line-yahoo/01-flow.svg" caption="Kafka API 请求日志链路：每笔请求在 broker 侧被拦截并序列化为 Protobuf，经内部 Kafka 削峰后由 log ingestor 批量写入 ClickHouse，形成可 SQL 查询的取证数据源。" >}}

![Line Yahoo User Story Issue 1233.jpg](https://clickhouse.com/uploads/Line_Yahoo_User_Story_Issue_1233_23e232957b.jpg)

Kafka API 请求经拦截器流入 ClickHouse，形成高吞吐、可查询的可观测性数据。

这产生了极其庞大的数据量。LY 在 ClickHouse 中每秒存储 700 万行 API 请求日志。随着时间推移，这已经长成一个超过 4.1 万亿行的数据集。正如 Haruki 所说，"摄入 ClickHouse 的数据量极其庞大。"

{{< figure src="/images/posts/clickhouse/blog-0623-line-yahoo/02-layers.svg" caption="LY 的多层可观测性栈：从端到端探测逐层下沉到 JVM、内核与硬件，最底层的 API 请求日志提供「任意时刻系统在做什么」的完整证据。" >}}

## 为什么选 ClickHouse

LY 团队选 ClickHouse 主要有三个原因。第一是 [SQL 兼容性](https://clickhouse.com/docs/sql-reference)，这意味着工程师不需要专门培训就能查询这些数据。"SQL 是我们开发者最熟悉的查询语言，"Haruki 说。"这是一个很大的优势。"

第二是[压缩能力](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)。"ClickHouse 在存储上极其高效，"Haruki 说。"得益于列式架构，它达到了非常高的压缩率。即使数据量很大，存储效率依然很高。"

最后但同样重要的是[性能](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast)和[水平扩展能力](https://clickhouse.com/docs/architecture/horizontal-scaling)。"性能是关键，"他说。"我们每秒摄入 700 万行，而这只需要 24 个 ClickHouse 集群节点，既节能又划算。"

工程师通过 Redash 仪表盘或直接写 SQL 查询来访问这些数据，通常是在实时排障过程中。而正如 Haruki 在[东京 happy hour](https://clickhouse.com/jp/videos/tokyo-o11y-happy-hour-line-corp-18jun25) 上展示的，正是这种可查询性让他们抓到了迄今为止最诡异的 Kafka bug 之一。

> 💡 **译注**：为什么「API 请求日志」这一层不可替代？端到端探测只告诉你**慢了多久**，Async Profiler 只告诉你**CPU 花在哪**，内核指标只告诉你**系统在等什么**——三者都无法还原「在 T 时刻，究竟是哪两个操作撞在了一起」。Kafka 的请求日志恰好是唯一带精确时间戳、又能覆盖每个协议入口的记录。也正因为它的写入速率（每秒 700 万行）远超一般日志系统能承受的查询负载，才需要一个按列压缩、单查询能扫数千亿行的存储。这就是「取证」和「监控」的区别：监控回答「现在怎么样」，取证回答「当时发生了什么」。

## 在生产环境抓到一只 Kafka bug

故事始于 LY 几乎从未见过的情况：某个特定 Kafka 分区上的 produce 请求开始失败。当 Haruki 查看常规仪表盘时，他看到更令人警觉的现象——复制完全停止了。leader 在收消息，但 follower 跟不上，导致 producer 失去 quorum 并拒绝新消息。

乍看之下像是 follower 的问题。但当他深入 follower 日志，发现了关于 "offset out of order" 和 "non-monotonic offsets" 的奇怪信息。这不该发生。Kafka 分区里的 offset 总是严格加一向前推进。一次向后的跳跃就能破坏整条复制管道。于是他 dump 了相关缓冲区。这时他遇到了一个"奇怪的现象"。offset 正常递增……然后突然往回跳了几十个值。Kafka 内部的某个深处出了问题。

Haruki 怀疑这可能是两个 Kafka API——Produce 和 ListOffsets——之间的[竞态条件](https://en.wikipedia.org/wiki/Race_condition)，两者都会触碰磁盘上底层的 log segment。在一个极窄的时间窗口里，两个线程可能以冲突的方式访问或修改 offset 状态。"到这一步，我只能靠读代码来形成假设，"Haruki 说。"关键是如何证明它。"

为了确认自己的猜想，Haruki 需要知道确切是什么时候发生了哪些 API 调用。他说，这时"我们用 ClickHouse 采集的 API 请求日志真的帮了大忙"。利用存进 ClickHouse 的 API 请求日志，Haruki 对事发时间段跑了一条跨越数十亿行的 SQL 查询。结果就在那里：一次 ListOffsets 调用恰好落在 Produce 请求开始失败的那一刻。有了两个操作确实相撞的清晰证据，假设变成了确认的上游 bug。

Haruki 和 LY 团队向 Kafka 社区提交了补丁，该问题目前正在评审中。如果没有 ClickHouse 让他们能轻松查询数万亿条 API 日志，这个问题会难解决得多。

## 为什么 ClickHouse 在 LY 的规模上重要

对大多数公司来说，Kafka 是稳健、可预期的底层设施。而在 LY Corporation 的规模上，它是一台跑在开源平台设计上限边缘的高性能机器。

ClickHouse 给了 LY 一些特别的东西：用普通 SQL 对一个每天万亿条消息的系统做实时取证的能力。工程师可以有一个直觉、写一条查询，然后跨数十亿甚至数万亿条记录把行为追踪到毫秒。

用 Haruki 的话说："ClickHouse 在我们的自动化监控工作中扮演着非常重要的角色。我们处理着海量数据——大约每秒 700 万行——但只用 24 台服务器，就实现了出色的性价比。"

当你在 LY 这样的规模上运行时，意外无法避免。但有了 ClickHouse 作为可观测性平台的核心，即使最古怪、最罕见的 bug 也会留下痕迹。而正是这些痕迹，让 Haruki 和 LY 团队能每天让全球最大的 Kafka 系统之一平稳运行。

## 想升级团队的可观测性栈？

想看看 Managed ClickStack 如何处理你的可观测性数据？几分钟就能上手，并获赠 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-55-looking-to-upgrade-your-team-s-observability-stack-sign-up&utm_blogctaid=55)

## 总结

- **规模是可观测性方案的第一约束**。每天 1 万亿条消息、2.6 PB I/O、200+ broker、25,000+ 客户端，决定了常规采样与聚合式监控在这里会失效，必须保留可回溯的原始请求记录。
- **API 请求日志是排障的「最后一块拼图」**。端到端探测、JVM 剖析、内核指标各自只能回答一部分问题，只有带毫秒时间戳的请求日志能证明「哪两个操作在什么时候相撞」。
- **24 个节点撑住每秒 700 万行**，靠的是列式压缩 + SQL 兼容 + 水平扩展三者叠加；缺任何一条，这套栈要么太贵、要么没人会用。
- **适用边界**：这套方案是为「问题罕见但后果严重」的场景设计的，代价是持续写入极高频的日志。对中小规模 Kafka，先把 broker 指标和消费者延迟看全，收益更直接。
- **可复用的一点**：把「假设」转成「可查询的假设」是最有效率的排障方式——先想清楚需要哪条证据，再去确认日志里有没有这个维度和时间精度。
