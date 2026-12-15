# ClickHouse 获得 AWS 广告与营销技术能力认证

> 原文标题：ClickHouse achieves AWS Advertising and Marketing Technology Competency
> 原文链接：https://clickhouse.com/blog/achieves-aws-advertising-marketing-technology-competency
> 发布日期：2026-07-30

---

## 核心要点

- ClickHouse 通过了 **AWS Advertising and Marketing Technology Competency**（广告与营销技术能力认证），AWS 官方认可其在广告技术、营销技术场景的服务能力。
- 认证背后的典型负载是**每秒数百万事件、跨数十亿数据点的归因查询**，以及对高精度明细与聚合视图的实时双读需求。
- **Braze** 迁移到 ClickHouse Cloud 后把原先的多系统架构收敛为单一方案，获得 **8 倍性能提升**，2024 年处理超过 **3.9 万亿条**消息与 Canvas 动作，每小时持续摄入 **10 亿+** 事件。
- **Cognitiv** 把 ClickHouse 作为其机器学习基础设施的底座，用于优化实时竞价（RTB）算法。
- **Klaviyo** 用 ClickHouse 支撑漏斗分析与实时分群，让客户能追踪跨多个触点的复杂客户旅程。

## 导读

这篇文章是 ClickHouse 的一则能力认证公告：它拿到了 AWS 面向广告与营销技术领域的专项 Competency。公告本身不长，但用 Braze、Cognitiv、Klaviyo 三个客户案例说明了为什么这个领域的负载特别难啃——高并发写入、跨数十亿点的归因、明细与聚合的实时并存。读完你能知道 AWS 这个认证考察的是什么，以及广告/营销技术平台在这类负载上通常卡在哪里。

---

我们很高兴宣布，ClickHouse 已获得 [AWS Advertising and Marketing Technology competency](https://aws.amazon.com/advertising-marketing/partners/)（广告与营销技术能力认证），这代表 AWS 认可我们在服务广告与营销技术领域各类组织方面所具备的深厚专业能力。这一里程碑也印证了我们长期以来的投入：交付高性能分析能力，支撑全球最严苛的营销与广告负载。

> 💡 **译注**：AWS 的 Competency（能力认证）属于 Partner Network 的专项认证体系，和「某个服务在 AWS 上能跑」是两回事。它要审的是厂商在特定行业或工作负载下经过验证的技术方案、安全与运维实践，以及可核对的客户案例——所以公告里花了大半篇幅讲 Braze、Cognitiv、Klaviyo 的具体数字。理解这一点，才能判断这类认证对自己的选型参考价值有多大：它证明的是「有人在这个行业里真的跑起来了」，而不是「跑得比谁都快的基准测试成绩」。

## 应对营销数据的独特需求

营销与广告平台面对的是相当特殊的挑战：每秒数百万事件、跨数十亿数据点的复杂归因查询，以及必须实时同时提供高精度明细数据和聚合视图、并能基于它们采取行动。这些需求会把很多数据库推到极限。ClickHouse 就是为这种规模而设计的——列式存储带来高压缩比与快速扫描，并行执行引擎承接海量并发，领域专用的 SQL 函数让复杂分析变得可行且直观。

像 **Braze** 这样的公司，正在用 ClickHouse Cloud [改造他们的实时分析管道](https://clickhouse.com/videos/meetupny_march_2025_01)。2024 年，Braze 处理了超过 3.9 万亿条消息及其他 Canvas 动作，同时每小时持续摄入超过 10 亿条事件，其中包含购买、注册这类直接影响收入的动作。对 Braze 的客户——包括 PayPal、Gap、Canva、The Guardian、Max 等品牌——来说，「实时」意味着在几秒内就知道一次活动是否已投递、谁点了、这次点击有没有转化。通过迁移到 ClickHouse Cloud，Braze 用一个统一、更快的方案替换了原先复杂的多系统架构，取得 8 倍性能提升，并大幅降低了运维开销。

在程序化广告领域，**Cognitiv** 把 ClickHouse 作为其[机器学习基础设施的底座](https://clickhouse.com/blog/transforming-ad-tech-how-cognitiv-uses-clickhouse-to-build-better-machine-learning-models)，处理海量数据集以优化实时竞价算法。正如其团队所说：「ClickHouse 是我们数据战略的中心——它非常快、成本效率高，但最重要的是它能连到一切。」

像 **Klaviyo** 这样的营销自动化平台，用 ClickHouse [实现精细的漏斗分析与实时分群](https://clickhouse.com/blog/how-klaviyo-uses-a-192-node-clickhouse-cluster-for-real-time-segmentation-and-personalization)，让客户能够追踪跨多个触点的复杂客户旅程。

## 展望

这项 AWS 广告与营销技术能力认证，反映了我们持续投入营销与广告技术生态的决心。我们会继续创新、扩展能力，帮助这个领域的组织把数据转化为竞争优势，交付他们支撑内部运营与面向客户应用所需的性能。

## 相关文章

* [Klaviyo 如何用 192 节点的 ClickHouse 集群做实时分群与个性化](https://clickhouse.com/blog/how-klaviyo-uses-a-192-node-clickhouse-cluster-for-real-time-segmentation-and-personalization)
* [改造广告技术：Cognitiv 如何用 ClickHouse 构建更好的机器学习模型](https://clickhouse.com/blog/transforming-ad-tech-how-cognitiv-uses-clickhouse-to-build-better-machine-learning-models)
* [Braze 如何用 ClickHouse Cloud 重建其实时分析管道](https://clickhouse.com/videos/meetupny_march_2025_01)

## 总结

- **认证的性质**：这是 AWS Partner Network 的专项能力认证，考察的是厂商在广告/营销技术场景下经过验证的技术能力和客户成功案例，不是产品功能清单。
- **为什么这个领域的负载难**：写入侧要扛每秒数百万事件，查询侧要同时给出高精度明细与预先聚合的视图，还要在秒级回答归因类问题——三者对存储与执行引擎的要求互相冲突。
- **ClickHouse 的应对手段**：列式存储换取压缩与扫描效率、并行执行承接并发、领域专用 SQL 函数降低复杂分析的表达成本，三者合起来才让「明细 + 聚合」实时双读变得可行。
- **客户案例给出的量级参考**：Braze 8 倍性能提升、3.9 万亿条消息/年；Cognitiv 用它支撑 RTB 模型训练与推断；Klaviyo 用 192 节点集群做实时分群。
- **适用边界**：公告本身没有披露认证的具体测试项与评测方法，也没有给出基准数据；如果你要评估 ClickHouse 是否适合自己的广告技术栈，应参考上面三个案例原文里的架构细节，而不是把认证当作性能承诺。
