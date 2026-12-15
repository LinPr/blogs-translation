# 从 Rockset 到 ClickHouse：Lens 如何让数据库更快、更高效

> 原文标题：From Rockset to ClickHouse: How Lens made its database faster and more efficient
> 原文链接：https://clickhouse.com/blog/rockset-migration-to-clickhouse-lens
> 发布日期：2024-08-22
> 原文作者：ClickHouse

---

## 核心要点

- Lens 是一个把所有内容和交互都存到区块链上的开放社交协议，其机器学习系统既跑周期性批量任务，也跑回复排序这类低延迟实时任务。
- 旧链路是 Postgres → AWS DMS → Kinesis → Rockset，多层同步带来数秒甚至数分钟的延迟，实时特征计算直接不可用。
- Rockset 对并发查询数有硬上限，Lens 只能反复升级到更贵的套餐，直到成本不可接受，或者让查询排队等待。
- 改用 **ClickHouse Cloud + PeerDB** 做 Postgres CDC，POC 只用了 **1–2 天**，团队把迁移形容为「无缝」。
- 千万级行规模的表，写入耗时从 Rockset 时代的约 **24 小时**降到 **1–2 小时**。
- 代码适配也比预期快：不需要围绕 Rockset 的库封装大量方法，只处理查询与写入即可，扩容由托管服务承担。

## 导读

这是 ClickHouse 的一篇客户案例，主角是开放社交协议 Lens Protocol。它回答的问题很具体：一个每天要算几百个特征、同时要兼顾批量训练与实时排序的机器学习平台，为什么从 Postgres 换到 Rockset 之后仍然不够用，最后又为什么落到 ClickHouse。文章给出了旧架构的具体瓶颈（多层 CDC 同步的延迟、并发查询上限）、迁移路线的具体选择（自建 Kubernetes operator 对比 ClickHouse Cloud、用 PeerDB 替代 DMS + Kinesis），以及迁移后的量化收益。读完能拿到一条对类似团队有参考价值的判断：当延迟来自「链路上工具太多」而不是「引擎太慢」时，把链路的层数砍掉往往比换更贵的套餐更有效。

---

[Lens](https://www.lens.xyz/) 是一个开放的社交协议，所有内容和交互都存储在区块链上。Lens 让用户拥有并掌控自己的个人资料、社交图谱和数据，同时提供一套技术栈，让开发者可以在 Lens 之上构建自己想要的社交应用。

与其他社交网络一样，Lens Protocol 高度依赖机器学习，来提供更相关、更愉快、更可信的用户体验。按 Lens 团队的说法，Lens 的机器学习系统覆盖面很广：既有决定内容以何种顺序呈现给用户的 feed 排序算法，也有识别并抑制恶意活动的复杂机器人检测机制。

每天，Lens 团队都会在多个不同时间窗口上计算并评估数百个特征，用来刻画用户行为与内容互动。这些任务里有重型的批量作业——周期性运行，用于更新模型和特征；也有较轻的实时作业——比如回复排序，需要以更低的延迟即时处理，才能给出立刻可见的反馈。

团队最初依靠 Postgres 和 Rockset 来支撑数据需求。但在旧架构下受困于数据摄取的延迟和查询并发上限之后，他们转向 ClickHouse Cloud，以获得更快、更高效的数据处理能力。

## 撞上 Postgres 的天花板

Lens Protocol 构建在 [Polygon 区块链](https://en.wikipedia.org/wiki/Polygon_(blockchain))之上，并计划在 2024 年第四季度迁移到 [Lens network](https://x.com/LensProtocol/status/1790458242855751950)。最初，Lens 用一个简单的 Postgres 数据库来管理用户交互和内容。他们没有采用传统的 RPC 端点，而是实现了一套 GraphQL API，让集成方（在 Lens Protocol 上构建应用的开发者）更容易与区块链交互并开发前端应用。

按 Lens 团队的说法，这在早期运转良好。但随着平台增长、集成方要求更复杂的功能，Postgres 的局限就显现出来了。数据科学团队于是转向 Rockset——它在数据处理能力上更强，尤其是在复杂查询和聚合方面。

## Rockset 的性能挑战

然而，即便迁到了 Rockset，新的挑战又出现了。要把数据从 Postgres 摄取到 Rockset，他们必须同时用上 [AWS Database Migration Service](https://aws.amazon.com/dms/)（DMS）和 [Amazon Kinesis Data Streams](https://aws.amazon.com/kinesis/data-streams/)。这套流程先用 DMS 捕获 Postgres 的变更，再把数据经由 Kinesis 流式传输到 Rockset。

Lens 团队发现，这么多层叠加在一起，在同步上带来了大量延迟。整个流程会额外增加几秒钟、有时甚至几分钟的延迟。对实时作业来说，这是个大问题。

> 💡 **译注**：为什么每多一层就多几秒？因为 CDC 链路的延迟不是简单的「传输时间」相加，而是每一跳都要等自己的批次。DMS 读 Postgres 的 WAL 后要攒批再写，Kinesis 的消费者要等 `GetRecords` 轮询周期，Rockset 又要等自己的摄取批。三层各等一个批次，叠加起来就是秒级到分钟级；而且这条链路没有端到端的背压协调，任何一跳变慢都会被放大。相比之下 PeerDB 把「读 WAL → 转换 → 写入 ClickHouse」放在同一个进程内完成，批次可以做得更小、更频繁，链路只剩一跳，延迟自然塌下来。

Lens 团队描述的另一项重大挑战是 Rockset 的并发查询限制。Rockset 对同时可执行的查询数量有预设上限；一旦触到上限，Lens 要么升级到更贵的套餐——他们确实升级过好几次，直到成本变得不可行——要么让额外的查询排队，导致数据处理延迟。这对实时机器学习任务尤其成问题，因为及时取回并处理数据正是关键所在。他们试过用定制方案绕过这些限制，但限制并没有消失，反而给整体架构添了复杂度，尤其是在 Lens 的数据处理需求不断增长的情况下。

于是，Lens 团队开始了一个寻找更好数据库管理方案的过程。

## 从 Rockset 迁移到 ClickHouse

在为 Lens 寻找 Rockset 替代品的过程中，团队短暂考虑过 Amazon Aurora，起了一些 RDS 集群来应付眼前的数据需求。但 Aurora 被认为不足以满足 Lens 的长期需要。他们清楚自己需要一个能处理高速查询、并能随着 Lens Protocol 成长而高效扩展的数据库。

几周之前，Lens 刚在另一个项目里开始用 ClickHouse。那个项目的主要需求是一个能把原始查询跑得尽可能快的数据库。正如 Lens 团队一位成员所说：「如果你唯一看重的指标是查询速度，那就上 ClickHouse。」

基于早期使用 ClickHouse 的经验，他们开始探索把它用到 Lens Protocol 上。起初，他们研究过用 Kubernetes operator 自行部署和管理。但在进一步了解 [ClickHouse Cloud](https://clickhouse.com/cloud)、看到上手有多划算和多简单之后，他们选择了云版本。

> 「数据库从来都不是什么好玩的事，」一位团队成员笑着解释，「作为托管服务，ClickHouse Cloud 帮我们把很大一部分负担从肩上卸下来了。」

他们做了一个快速的概念验证，在既有的 Postgres 数据库与 ClickHouse 之间搭起数据同步。他们用 [PeerDB](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database) 来管理 CDC 流程，从 Postgres 到 ClickHouse 高效地流式传输更新，不需要复杂的自定义配置。通过创建数据镜像并配置好所需的 helm charts，他们很快就有了一个完全可用的环境。

正如 Lens 团队一位成员所说：「集成快得惊人，只花了一两天就实现了。」

团队把这次迁移形容为「无缝」。大部分数据已经迁移并在 ClickHouse 中投入运行，团队现在的重点是改造和重写那些此前依赖 Rockset API 的既有代码，使其适配 ClickHouse 的 API。

按 Lens 的说法，这件事比预期更快，因为他们不必再围绕 Rockset 所需要的那些库封装大量方法。他们只需要处理查询和数据写入，不用操心扩缩 VI 之类的复杂度。PeerDB 的集成让整个过程更加顺畅，因为这两套系统本就是为彼此而设计的。

![Avara customer story.png](https://clickhouse.com/uploads/Avara_customer_story_11501b204c.png)

## 用上 ClickHouse 之后的巨大改善

切换到 ClickHouse 已经给 Lens Protocol 的数据运营带来了显著收益。通过去掉 Rockset 时代所需的那些多层数据传输，团队实现了近乎即时的数据处理。千万级行规模的表，在 Rockset 下写入耗时约 24 小时，如今用 ClickHouse 加 PeerDB 只要 1–2 小时。

> 一位团队成员说：「我们减少了摩擦。以前是三个工具勉强配合着工作，现在我们有 ClickHouse 和 PeerDB，两者是专门为彼此打造的。这让我们的日子好过多了，也彻底消除了延迟问题。」

ClickHouse 能在高并发查询量下不出现性能下降，是另一个大优势。Rockset 的查询上限会阻碍 Lens 团队的工作、造成令人沮丧的瓶颈，而 ClickHouse 让团队可以随着 Lens Protocol 成长而扩展其机器学习运作。多出来的容量将提升数据处理流程的速度与效率，让团队能够支撑更复杂的功能，并改善平台整体的用户体验。

「我们想尽可能多地服务请求，」一位团队成员说，「ClickHouse 给我们的东西，我们非常满意。」

## 从 Rockset 迁移到 ClickHouse 的经验

回顾这次迁移，最重要的经验之一是快速原型验证的价值。用 ClickHouse 上手并做出 POC 很容易，这让 Lens 能快速测试并验证它的性能。

「用产品永远比读文档、画架构图更好。用产品是判断一件事能不能行的最省事方式。」

Lens 团队还谈到平台工程的重要性，以及要选择那些能长期扩展、并且彼此配合良好的方案。

往前看，Lens 对 ClickHouse 为其 Lens Network 及未来社交产品打开的可能性感到兴奋。这其中包括构建一个[特征存储](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)，用来简化特征在不同机器学习模型之间的管理与复用，提升一致性并加速新 ML 方案的交付。

随着迁移到 ClickHouse Cloud，Lens 在转向 Lens network 的过程中已处于有利位置，可以扩展其数据运营。除了 ClickHouse 在性能与效率上的价值，Lens 团队也认可这次迁移带来的可扩展性与安心感。

正如团队一位成员所说：「作为开发者，当东西能用而且简单时，你会有一种很好的直觉。我们没有经历什么大工程，也没去找什么奇怪的 bug。ClickHouse 给了我们信心，让我们相信自己做了正确的决定，而且这套东西能扩展。」

## 总结

- **延迟来自链路层数，而不是引擎不够快。** Postgres → DMS → Kinesis → Rockset 这条路径每多一层就多一段同步开销，几秒到几分钟的延迟对实时排序这类任务就是硬伤。用 PeerDB 一条 CDC 链路替掉三层工具，延迟问题随之消失。
- **并发上限会随着业务增长变成成本问题。** Rockset 的并发查询数是套餐约束，Lens 只能反复升级，直到价格不可接受；评估数据库时要看「规模翻倍之后，限制你是怎么体现出来的」。
- **迁移前先做小型 POC，用真实数据量验证。** Lens 用一两天就搭出同步链路，等于用最低成本拿到了性能数据——团队自己的总结是「用产品比读文档更有效」。
- **托管服务换掉的是运维负担，不是灵活性。** 团队放弃自建 Kubernetes operator，换来的是「不用管扩缩容」；代价是部分细粒度控制权，需要按团队自身的运维能力权衡。
- **量化收益要盯住具体作业。** 这次可对外复述的数字是千万级行表从约 24 小时降到 1–2 小时，以及代码适配比预期更快——两者都可以在评估阶段用同样的方法预先测量。
