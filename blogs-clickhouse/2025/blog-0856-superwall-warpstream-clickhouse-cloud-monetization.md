# Superwall 如何用 WarpStream 与 ClickHouse Cloud 支撑订阅变现的规模增长

> 原文标题：How Superwall uses WarpStream and ClickHouse Cloud to scale subscription monetization
> 原文链接：https://clickhouse.com/blog/superwall-warpstream-clickhouse-cloud-monetization
> 发布日期：2025-09-23
> 原文作者：ClickHouse and Confluent

---

## 核心要点

- Superwall 只有 **14 人**，却为数百个移动订阅类 App 提供付费墙变现能力，覆盖终端用户达数十亿。
- 业务要求近实时：每一次付费墙浏览、转化和实验都要被采集、流式传输并立刻分析，客户后台必须在秒级刷新，不能接受按小时或按天汇总。
- 当前技术栈每秒摄入 **100 MB** 以上事件，总数据量 **300 TB 以上**，且每月新增约 **40 TB**；由 ClickPipes 从 WarpStream 直接流入 ClickHouse Cloud。
- 早期栈是 Kafka + 单台 EC2 上的 ClickHouse，磁盘扩容成了长期背景任务；换成第三方托管服务后，算力、备份、托管费加自有 S3 的账单「非常非常贵」。
- 迁移的直接动因是 Kafka table engine 的**可观测性缺口**：监控有限、没有告警，出问题时无法判断是「整条链路停了」还是「只有报表停了」。
- ClickPipes 把无效记录落到独立的错误表，保留可审计轨迹，同时不影响有效记录的持续写入；Brian 用三个词总结新栈：durable、scalable、powerful。

## 导读

这是一篇客户访谈式的案例：一个 14 人的小团队，靠付费墙 SDK 为数百个移动 App 做订阅变现，每天要处理每秒 100 MB 的转化事件。文章按时间线讲了他们技术栈的三次演进——从 Kafka 加单机 ClickHouse 的 MVP，到自建托管服务的成本失控，再到 WarpStream（BYOC 模式的 Kafka 兼容层）配 ClickHouse Cloud（存算分离 + SharedMergeTree）加 ClickPipes。真正值得读的不是「他们用了什么」，而是几个具体的决策理由：为什么 retained Kafka 的重放能力对小团队是心理保险，为什么存算分离终结了「反复改磁盘大小」这件事，以及为什么自写 connector 在可观测性上会留下无法回答的灰区。读完你能判断自己的团队在「自运维 vs 全托管」这条线上的位置。

---

[Superwall](https://www.superwall.com/) 是一个小团队在做大事。公司只有 14 个人，却为数百个移动订阅类 App 提供付费墙变现能力，这些 App 触达的终端用户达数十亿。

它的卖点很直接：集成一次 Superwall 的 SDK，你就能立刻对结账流程做 A/B 测试、全局调整定价、上线折扣，全都不需要发布应用商店更新。正如联合创始人兼 CTO Brian Anglin 所解释的，这个平台的核心是持续平衡供给与需求。「数字产品通常是高固定成本、低可变成本，」他说，「你会希望自己能接住任何报价，同时又不会蚕食那些本来愿意付更多的客户。」

但这种规模的实验与优化一点也不简单。每一次付费墙浏览、转化和实验都会产生一个事件，必须被采集、流式传输并做近实时分析。仪表盘要在几秒内更新，客户才能看到结果。为了每秒摄入 100 MB 的事件、存储 300+ TB 数据，Superwall 需要一套既快、又持久、而且可能最重要的——低运维负担的技术栈。

我们找到了 Brian，聊了聊他们最终为什么落在 [WarpStream](https://www.warpstream.com/) 和 [ClickHouse Cloud](https://clickhouse.com/cloud) 上，这套栈在过去几年里如何演进，以及最后把一切串起来的那个缺失环节。

## 从 Apache Kafka® 和 ClickHouse 起步

Superwall 刚开始搭建平台时，团队有两个主要需求：一条可靠的数据流主干，用来承接 SDK 涌来的事件；以及一个分析型数据库，能足够快地理解这些事件，从而驱动客户仪表盘。「我们不想将就按小时或按天的汇总，」Brian 说，「我们要的是近实时。」

在流式一侧，Kafka 兼容性很重要。「丢数据真的很糟，而且我们自己也会犯错。」他说。通过调高保留期，团队可以在出问题时重放事件，或者在出现新用例时重新处理数据。这种持久性给了团队快速前进的底气。

分析一侧，他们选了 [ClickHouse](https://clickhouse.com/)。PostHog 和 Cloudflare 的博客——其中一篇展示了 [Cloudflare 如何每秒处理 600 万请求](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/)——让 Brian 相信它能扛住 Web 规模的工作负载。「我当时想，如果他们的 Kafka 加 ClickHouse 那套栈能做到这个，那对我们这个只有一个小客户的小破 SDK 来说肯定够用了。」他开玩笑说。

ClickHouse 的[物化视图](https://clickhouse.com/docs/materialized-views)，在他看来就像「魔法」。团队不必再写自定义作业去更新计数器或汇总指标，可以直接靠 ClickHouse 做实时预聚合。「当我意识到用 SQL 就能做到这件事时，我心想，哦，这容易太多了。」

[压缩](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)是另一个意外之喜，让团队能在不拉高成本的前提下存下海量数据。「我们达到的压缩比让我震惊，」Brian 说，「在任何其他数据库系统里你都得不到这种白送的好处。」

最初的生产栈很简单：前面是 Kafka，后面是跑在单台 EC2 实例上的 ClickHouse。「这两样东西一旦跑通，」Brian 说，「我们就开始对它写查询，然后就有了交付一个极简 MVP 所需要的一切——而且比这个领域里任何人的方案都更实时。」

## 随 WarpStream 与 ClickHouse Cloud 演进

然而几个月之内，这套早期栈的局限就显现出来了。ClickHouse 跑在 EC2 上时，磁盘空间是个持续的头疼问题。「我发现自己一次又一次地去调实例规格，」Brian 回忆道，「它变成了我脑子里一直在转的一个后台任务。」

他们找了一家第三方 ClickHouse 咨询公司，解决了一些问题，却又引入了另一些问题，包括成本。「当我真的把算力、备份、托管服务，再加上我们自己 AWS 账号里的 S3 用量算了一遍，」他说，「那真的非常非常贵。」

在他们寻找更好的长期基础时，[ClickHouse Cloud](https://docs.google.com/document/u/0/d/1VZYKrf8OQnYLIywxa1mRR4F7MWSq8O-MBLvux72ZtK0/edit) 成了分析侧合乎逻辑的下一步。它的[存算分离](https://clickhouse.com/docs/guides/separation-storage-compute)承诺终结无止境的磁盘扩容，而 [SharedMergeTree](https://clickhouse.com/docs/cloud/reference/shared-merge-tree) 提供了可以随需求伸缩的弹性扩展能力。同样重要的是，定价模型与他们的用量方式对得上。「能直接刷信用卡就换来更多存储，这相当有吸引力，」Brian 说。

在流式一侧，[WarpStream](https://www.warpstream.com/)（2024 年 9 月被 [Confluent 收购](https://www.confluent.io/blog/confluent-acquires-warpstream/)）成了答案。它保留了 Kafka 兼容性——意味着无需重写——同时引入了 bring-your-own-cloud（BYOC）模式，让他们在大规模运行时更便宜、更容易。「比起自己在本机搭 Kafka，我跑了一下那个小 agent 的 demo，它直接就通了，」Brian 说，「开箱就有一个 Kafka 兼容的 API 在跑，这太让人神清气爽了。」

ClickHouse Cloud 与 WarpStream 合在一起，给 Superwall 提供了跟上增长所需的可扩展、成本可控、低运维的技术栈。只差最后一块拼图……

> 💡 **译注**：WarpStream 的 BYOC 模式值得单独说一句「为什么」。传统托管 Kafka 是「数据落在厂商的云账号里」，你按吞吐付费，还要为跨云/跨账号的数据传输付一笔出口费；WarpStream 把 broker 换成无状态的 agent，数据直接写进**你自己账号下的 S3**，于是存储成本按对象存储计价、扩展只需多跑几个 agent，也不必把数据搬出你的合规边界。代价是延迟更高（它用对象存储的批提交换取低成本），所以它适合「分钟级可接受、但要便宜且能重放」的事件流，不适合作为低延迟消息总线的替代品。Superwall 的场景恰恰是前者：付墙事件不需要毫秒级投递，但绝对不能丢。

## 用 ClickPipes 把数据从 WarpStream 摄入 ClickHouse

在 Superwall 完全迁移到新的 ClickHouse Cloud + WarpStream 栈之前，他们需要一种可靠的方式在两者之间搬数据，同时不给自己增加运维负担。摄入一旦中断，客户仪表盘就可能变旧。

他们此前依赖 ClickHouse OSS 里的 Kafka table engine。但这种做法监控能力有限、没有通知，而且扩展性与 ClickHouse 服务器绑死——灰区太多。「每次出问题，问题永远是：是全都停了，还是只是报表停了？」Brian 说。自己跑 connector 也不吸引人。「我就是没信心我们能把它做到完美。」

[ClickPipes](https://clickhouse.com/cloud/clickpipes) 提供了一个好得多、且全托管的方式。通过把数据从 WarpStream 这类 Kafka 兼容源直接流进 ClickHouse Cloud，它给了 Brian 和团队既持久又省心的体验。那些曾经可能让管道停摆的无效记录，现在会落到一张专门的[错误表](https://clickhouse.com/blog/evolution-of-clickpipes#system-tables-centralization)里供人查看。「如果出了问题，我们仍然能为有效记录保持可用，而且有可审计的轨迹记录哪些数据没进来，」他说。

今天，ClickPipes 稳定地把每秒 100 MB 以上的事件从 WarpStream 搬进 ClickHouse Cloud，支撑着一个总量超过 300 TB、每月增长 40 TB 的数据集。它没有变成又一个要去搭建和维护的系统，而是把摄入负担从他们肩上卸了下来，同时消除了那些曾经拖慢他们的灰区。这份清晰让他们能专注于开发产品功能、快速接入新的集成，因为他们知道底下的管道是可靠的。

## Confluent + ClickHouse =「持久、可扩展、强大」

即便在 Superwall 这样的规模下，客户仪表盘依然能在数秒内加载。开发者能立即获得所需的可见性，及时衡量定价实验或结账流程的成效。

对 Brian 而言，这套新栈的强项在于它在持久性、可扩展性与简洁性之间的平衡。Kafka 兼容性确保数据不丢，也让出现新用例时重放数据流变得容易。ClickHouse 的物化视图与索引策略给了他们足够的性能去支撑复杂的拆解分析（比如按几十个属性分析付费墙转化率），而无需做取舍。而因为整套栈都是全托管的，团队可以把精力放在产品创新上，而不是运维。

下图展示了 Superwall 今天的数据栈，由 WarpStream 与 ClickHouse Cloud 驱动：

![Superwall Customer Story Diagram.png](https://cms.clickhouse-dev.com:1337/uploads/Superwall_Customer_Story_Diagram_19dec2ecc2.png)

「它完全是弹性的，」Brian 在谈到这套新栈时说，「存储侧和流式侧，我们想把量加到多大就能加到多大。而且它基本是免运维的，这正是我们一直想达到的目标。」

有了 Confluent 出品的 WarpStream 与 ClickHouse Cloud，曾经由多个托管服务和不停调磁盘拼凑起来的局面，变成了一套连贯的架构：流式与分析在一条有韧性的管道里串起来。当被要求用三个词概括这套栈时，Brian 停顿了一下，说：「Durable, scalable, powerful（持久、可扩展、强大）。」

## 帮移动 App 更聪明地变现

今天，Superwall 开始叠加新的 AI 驱动功能，比如 Demand Score——它把无数信号卷成一个预测用户订阅可能性的单一指标。这是公司计划为开发者带来更多智能与个性化的一个早期例子。「在 Confluent 和 ClickHouse 之上，我们还有非常多要做的事，」Brian 说。

这份扎实的基础给了他们专注于真正重要之事的自由：做产品。「我们希望让自己的系统尽可能水平可扩展、简单、且运维强度低，」Brian 说，「因为我们要成功，不需要成为 10 倍水平的 Kafka 工程师或 ClickHouse 工程师——我们需要把产品做好。」

Superwall 的野心很大，但团队保持着清醒。「我们是个小团队，我们尽力而为，」Brian 说，「但我们确实依赖优秀的厂商和伙伴。」有 Confluent 与 ClickHouse 并肩工作，他们已准备好继续构建、迭代，帮助移动订阅类 App 优化变现。

准备好把你的数据栈提升到下一个层级了吗？现在就开始免费试用 [ClickHouse Cloud](https://clickhouse.com/cloud) 和 [WarpStream by Confluent](https://console.warpstream.com/signup)。

---

## 总结

- **小团队的杠杆在「不自己造」。** 14 人支撑数百个 App、数十亿终端用户，前提是流式、分析、摄入三段都由托管服务承担；团队自评「不需要成为 10 倍 Kafka 或 ClickHouse 工程师」。
- **重放能力是小团队的保险。** 调高 Kafka 保留期让 Superwall 可以在出错时重放、出现新用例时重新处理，这比事后补数据便宜得多。
- **存算分离解决的是运维心理负担。** 早期单机 EC2 时代，磁盘扩容是一件「一直悬在脑子里」的事；ClickHouse Cloud 的存算分离与 SharedMergeTree 把这件事彻底移出待办清单。
- **可观测性缺口比性能更致命。** 自跑 Kafka table engine 的痛点不是吞吐，而是出问题时无法区分「整条链路停了」还是「只有报表停了」；错误表 + 审计轨迹把这种不可回答的问题变成了可查的记录。
- **规模数字可作容量参考。** 每秒 100 MB 事件、300 TB 存量、每月 40 TB 增量，是 WarpStream + ClickPipes + ClickHouse Cloud 组合的一个真实工作点。
- **成本要按全口径算。** 第三方托管方案的问题在于算力、备份、托管费与自有 S3 叠加后的总账，单看某一项报价容易误判。
