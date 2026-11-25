# 从 Datadog 迁移到 Grafana Cloud：企业为何迁移，以及它如何让业务变得更好

> 原文标题：From Datadog to Grafana Cloud: Why companies migrate and how it changes business for the better
> 原文链接：https://grafana.com/blog/from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better/
> 发布日期：2025-02-11

---


## 核心要点

- Professional Services 还帮助 LexisNexis 在四个月内完成 Datadog 迁移，实现可观测性成本节省超过 50%
- 事实上，另一家客户——一家 POS 支付服务提供商——在迁出 Datadog 后节省了约 40%
- 一家网络安全公司在把超过 2000 万个活跃 series 与数百个 Dashboard 从 Datadog 迁移到 Grafana Cloud 时有着类似体验
- 借助 Adaptive Metrics 这项通过把未使用与部分使用的指标聚合为更低基数版本来帮助降本的功能，Grafana Cloud 用户平均削减了 35% 的指标成本
- 事实上，我们可观测性调查的受访者中有 85% 表示，他们已在生产中使用或在调研这个开源遥测框架

## 导读

*"贵得离谱。"* *"只有通用的数据库指标。"* *"总是超限。"* *"毫无透明度。"*（全文分 6 个小节展开。）

---

这些是我们的客户用来解释自己为何寻找 Datadog 替代方案、并迁移到 Grafana Labs 可观测性解决方案的原话。

Grafana Cloud 提供了 LexisNexis Risk Solutions 所需要的可扩展性，使其能把收购来的公司迁移到一个统一的可观测性平台上。在 [ObservablityCON 2024](https://grafana.com/events/observabilitycon/2024/enterprise-observability-strategies-lessons-learned/?pg=from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better&plcmt=in-text)上，LexisNexis 软件工程总监 Neil Wilson 表示："我们做过从 Datadog 的迁移，也从 Elastic 搬出来过。Grafana 在为我们指明做法上确实起了关键作用。"

一家最近从 Datadog 迁出的金融软件公司的工程师表示，借助全托管的 Grafana Cloud 产品，"你能获得成本节省、优秀的社区驱动工具，以及为组织微调一切的灵活性。这是一个扎实的平台。"

许多可观测性团队——从财富 100 强公司到热门初创企业——都会同意这一点。过去两年间，我们迎来了众多从 Datadog 迁移到 Grafana Cloud 的公司。在我们看来，这都属于一个持续的趋势：从专有平台转向透明、成本高效且基于开放标准的可观测性平台。

本文中，我们重点说明用户为什么选择 Grafana Cloud 作为 Datadog 的替代方案——以及迁移后他们获得的收益。

下图概括了用户提到的迁移驱动因素与收益：

```
        迁移前（Datadog）                    迁移后（Grafana Cloud）
 ┌───────────────────────────────┐   ┌───────────────────────────────┐
 │ 账单不可预测、缺乏透明度      │──▶│ 按用量计费 + billed usage API │
 │ 专有 agent 与专有查询语言     │──▶│ OTel 原生 + PromQL/LogQL      │
 │ metrics/logs/traces 各用各的  │──▶│ 单一 pane of glass            │
 │ 每个团队各自建告警，重复劳动  │──▶│ 共享告警与 Dashboard          │
 └───────────────────────────────┘   └───────────────────────────────┘
```

## 1. 成本节省

根据 [Grafana Labs 2024 年可观测性调查](https://grafana.com/observability-survey/2024/?pg=from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better&plcmt=in-text#whats-next-addressing-gaps-and-driving-innovation)，不可预测的账单与成本是从业者最关心的问题之一。

"我们希望把花出去的每一块钱都发挥最大价值"，这是业界常见的说法——这句话出自 ASAPP 的 Staff Site Reliability Engineer Ramiro de Zavalia。ASAPP 是一家 AI 驱动的软件公司，迁移到了 Grafana Cloud。

有时候很难判断哪个平台能兑现这个承诺。但在云成本管理公司 Vantage [近期的一次价格对比](https://www.vantage.sh/blog/datadog-vs-grafana-cost)中，结论是："Grafana Cloud 与 Datadog 都提供完整的监控平台，Grafana 的主要优势在于可定制性，Datadog 的优势在于统一的方式与广泛的集成。**不过，Grafana Cloud 往往显著更便宜，尤其在有大量主机的场景中，这使它成为许多组织具有成本效益的选择。**"

Grafana Cloud 用户把这一点归功于两个因素：透明度与工具。

对一家全球支付服务商来说，围绕自定义指标与日志控制可观测性成本的困难，并不在于工程师缺乏纪律，而在于厂商缺乏透明度。

使用 Datadog 时，"我们花了很多钱，"该公司一位工程师说，"但很难降低成本，因为根本看不清楚该砍什么。"

一家网络安全公司有着类似经历。虽然工程师在遗留技术栈中是 Datadog 的老用户，但这段体验最终并没有带来节省，因为他们在扩展时无法控制数据的流入。

当这家公司迁移到 Grafana Cloud 后，他们发现即使作为该平台的新手，也能从 Grafana Labs 团队获得专家级的洞察与协助。"团队能帮我们排查问题，最终还帮我们优化了支出，"该公司一位工程师说，"关于成本如何计算，透明度和可见性都高得多。"

事实上，另一家客户——一家 POS 支付服务提供商——在迁出 Datadog 后节省了约 40%。

### Adaptive Metrics

自 2023 年起，我们更进一步，直接为所有 Grafana Cloud 用户提供同等程度的节省。借助 Adaptive Metrics 这项通过把未使用与部分使用的指标聚合为更低基数版本来帮助降本的功能，Grafana Cloud 用户平均削减了 35% 的指标成本。

> 💡 **译注**：Adaptive Metrics 之所以能省钱，是因为 Grafana Cloud 按「活跃 series」计费，而一个指标即便没人看，只要还在被采集就持续产生写入与存储成本。它用记录规则把长期未被 Dashboard / 告警引用的指标降维聚合（保留汇总、丢掉高基数标签），删掉的是「基数」而不是「数据」，查询仍然可用——这也是降本幅度能到 35% 却不影响排障的原因。

HCLSoftware 旗下数据分析与管理事业部 Actian 在从之前的三个可观测性平台迁移到 Grafana Cloud 时，实现了"成本的急剧下降"——并预计随着他们继续扩大 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) 的使用，还能进一步节省。

更重要的是，这些节省转化为他们在整个组织中对可观测性的同等投入。

"同样的代码、同样的 agent、同等程度的可观测性与 Dashboard，所以我们能在开发环境中更早发现问题，并在进入生产之前修好它，"Actian 首席云运营工程师 Suleyman Kutlu 说。"借助 Grafana，我们能在每个环境中实施同等程度的可观测性。过去由于成本原因，这是不可能的。"

总部位于丹佛、专注大数据分析的软件公司 Palantir 从 Datadog 转向 Grafana Labs 的可观测性工具，以便在业务达到超大规模时整合系统。"Grafana Labs 的解决方案让我们能在所有环境中统一可观测性工具，显著降低成本，并提升运营效率，"Palantir 生产基础设施负责人 Greg DeArment 指出。

另一位来自全球支付平台的资深平台工程师更简单地总结了他的迁移："这番投入感觉像是一笔投资，换来的是采集遥测方式与计费内容的灵活性。"

## 2. 开源、开放标准、OpenTelemetry

OpenTelemetry 的流行度呈指数级增长，2024 年该开源项目的 [Google 搜索量与 GitHub PR 数量都翻了一倍](https://grafana.com/opentelemetry-report/?pg=from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better&plcmt=in-text)。事实上，我们[可观测性调查](https://grafana.com/observability-survey/2024/?pg=from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better&plcmt=in-text)的受访者中有 85% 表示，他们已在生产中使用或在调研这个开源遥测框架。

ComplyAdvantage 团队是 OpenTelemetry 的长期拥趸，看重它的厂商中立性与开箱插桩能力。"你只需几行代码就能开始，并从中获得最大收益，"ComplyAdvantage 首席 SRE Adam Wilson 在 [ObservabilityCON 2023](https://grafana.com/events/observabilitycon/2023/how-complyadvantage-overhauled-observability-with-grafana-opentelemetry/?pg=from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better&plcmt=in-text)上说。

而 ComplyAdvantage 使用 Datadog 的体验则无法这样形容。他们很快发现，自己的开源思维与专有工具并不合拍。"那感觉就像我们在说不同的语言，"Wilson 说。

结果证明，开源与开放标准正是许多公司想听到的通用语言。

为了实现互操作性，对 OpenTelemetry 格式的支持已原生内置到 Grafana Cloud 平台的各类工具中——从我们的 metrics、logs、traces 后端到 Application Observability 等——因此团队在平台间迁移时无需重新实现 SDK 或学习新的遥测格式。

因此，一家从 Datadog 迁移到 Grafana Cloud 的美国保险公司称，得益于 OpenTelemetry 插桩，整个过程"很直接"。

ComplyAdvantage 也有同感。在他们新的 Grafana Cloud 基础设施中，应用监控数据进入其 gateway，而 gateway 现在使用 span metrics。流经第一层 OpenTelemetry gateway 的每条 trace，其元数据与指标都会被提取出来，然后直接发送到 Grafana Cloud。

换句话说，Wilson 说，"这完全说得通"。

## 3. 单一 pane of glass

Kubernetes 集群散布在三个云厂商上。各团队自建可观测性技术栈。不同信号的遥测数据存放在不同工具中，还各用各的 agent。

把数据统一到单一 pane of glass 的困难是真实存在的。而驾驭分散的数据源正是 Grafana Cloud 生来要解决的问题。"我们相信数据无处不在，我们的客户有许多厂商、许多数据库、许多使用不同技术的团队，"Grafana Labs CEO 兼联合创始人 Raj Dutt 在"[NYSE Floor Talk](https://grafana.com/blog/2022/11/01/watch-grafana-labs-ceo-co-founder-raj-dutt-discuss-why-companies-need-observability/?pg=from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better&plcmt=in-text)"节目中说。"无论你的数据在哪里，Grafana 都能帮你理解你的系统，而无需把所有东西都合并到单一数据库中。"

正因如此，那些迁出 Datadog 并把分散数据整合到 Grafana Cloud 的公司都把这一点列为关键收益。

[Actian](https://www.actian.com/)运营着一套分布式 IT 基础设施，包含 70 多个横跨 AWS、Azure 与 Google Cloud 的 Kubernetes 集群。为了获得对该基础设施的可见性，团队过去要依赖三种不同的可观测性工具——以及三个不同的 agent——分别负责 synthetic monitoring、metrics 与 logs。

为了简化监控环境，他们转向 Grafana Cloud。"现在我们只用一个工具就能满足可观测性方面的任何需求，"Actian 的 Kutlu 在[ObservabilityCON 2023 的一次演讲](https://grafana.com/events/observabilitycon/2023/how-actian-created-customizable-observability-tool-with-grafana/?pg=from-datadog-to-grafana-cloud-why-companies-migrate-and-how-it-changes-business-for-the-better&plcmt=in-text)中说。"分析危机或事故时，我们不需要在多个控制台之间切换。"

一家全球支付平台也有类似的收获。"用一个工具处理一切，对调试与协作帮助很大，"一位资深工程师说。

该团队甚至得以演进他们的告警策略：在 Grafana 中为所有团队创建可复用的告警与 Dashboard。

"在 Datadog 里，每个团队都得自己搭一套，导致出错或覆盖不全，"一位资深平台工程师说。"我们可以为每个应用设置通用告警，团队订阅即可，省得各自重复造轮子。"

对 ComplyAdvantage 来说，Grafana 单一 pane of glass 成功与否的最终证明，在于可观测性如何直接影响其业务。"对我们来说，最重要的是人们开始以数据讲故事的方式发生了变化，"Wilson 解释道。例如，公司 CEO 现在会用基础设施数据来帮助与客户和合作伙伴讨论他们如何使用 ComplyAdvantage。

Wilson 说："能从应用里采集一些请求 header，进而在产品、销售、业务的各个方面产生这种影响——这具有革命性。"

## 4. 提升开发者生产力与更深洞察

有时候你付了钱却真的得不到相应的东西。当一家金融软件公司需要更深入的指标洞察、并需要更好地支撑其多云可观测性技术栈时，他们发现 Datadog 无法交付。

"Datadog 给我们的只有通用的数据库指标，"该公司一位资深软件工程师说，他把更丰富的数据库监控能力归功于 Grafana Cloud 的 Amazon CloudWatch 解决方案。"我们现在有了 Postgres 所需的引擎级洞察，这是 Datadog 无法提供的。"

把时间用在更好的洞察上，而不是试图优化一个可观测性方案，正是另一家客户——一家网络安全公司——想要实现的转变。

从 Datadog 跳到 Grafana Cloud 之后，这家网络安全公司的首席 SRE 表示，SRE 现在每天只花 10% 的时间来管理和支持使用其基础设施的工程师，因为整个团队都能轻松上手并在 Grafana 中开始构建告警。于是团队不必整天盯 Dashboard，而是在问题出现时迅速评估并排查。

"我们是一家数据驱动的公司；我们的决策更准确，也更贴近真实场景，而不是只依赖轶事，"这家网络安全公司的技术架构师说。"当你不是数据驱动时，决策会非常主观，往往导致不理想的结果。"

## 5. 与 Grafana Labs 的合作

好吧，尽管我们上面说了这么多好话，我们也知道你在想什么：迁移很痛苦。这是"你认识的魔鬼"对"你不认识的魔鬼"。或者用老话的 v2.0 版：别把~~你的数据~~送给陌生人。

你没说错。但你还没听过公司与 Grafana Labs 一起做迁移后的说法。

LexisNexis 团队直接与 Grafana Labs Professional Services 合作，后者指导工程师如何优化查询，并在部分用例中把响应时间从 30 秒降到 1 秒以内。Professional Services 还帮助 LexisNexis 在四个月内完成 Datadog 迁移，实现可观测性成本节省超过 50%。

LexisNexis Risk Solutions 软件工程总监 Neil Wilson 说："我们非常依赖 Grafana 帮我们完成这次转变，而它进行得非常好。"

一家网络安全公司在把超过 2000 万个活跃 series 与数百个 Dashboard 从 Datadog 迁移到 Grafana Cloud 时有着类似体验。"（Professional Services）团队与我们一道搞清了用量、设了限制，并帮我们处理了 cardinality，所以我们的体验从一开始就改善了，"一位首席 SRE 说。

而且出挑的不只是技术能力。另一家客户——一家 POS 服务平台提供商——从 Grafana 的课程以及 Professional Services 每周的 office hours 中获益，用来解决迁移中的问题。

一位深度参与该过程的工程师说："我们公司的一条准则是'用心关怀'，而 Grafana 感觉也是同样的态度。"

## 6. 获得认可的可观测性领导力

Grafana Labs 在 [Gartner® Magic Quadrant™ for Observability Platforms](https://www.gartner.com/en/documents/5663323)\* 中被评为 Leader——这是一系列认可中的一项，表明我们公司与社区在现代软件开发管理领域正发挥关键作用。

我们也很自豪，Grafana Labs 在 2024 年 12 月的 Gartner Peer Insights "Voice of the Customer"：Observability Platforms 中被评为 Customers' Choice。

事实上，截至 2025 年 2 月 6 日，基于 [Gartner Peer Insights™](https://www.gartner.com/reviews/market/observability-platforms/vendor/grafana-labs)上的 134 条评价，Grafana Labs 在 Observability Platforms 市场的总体评分为 4.6（满分 5），其中 93% 的客户推荐我们的产品。

一位从遗留技术栈迁移到 Grafana Cloud 的软件开发人员说："在用过之前的可观测性工具之后再用 Grafana，就像呼吸了一口新鲜空气。它具备了我对可观测性厂商想要的一切。"

> ## Grafana Labs Professional Services：从 Datadog 到 Grafana Cloud 的迁移
>
> Grafana Labs 的 Professional Services 提供广泛的技术专长，已成功指导超过 50 家客户从 Datadog 迁移到 Grafana Labs 的解决方案。我们这支训练有素、通过认证的团队把深厚的技术知识与动手支持相结合，确保跨业务部门的无缝采纳，并构建可长期扩展的框架。
>
> Professional Services 团队在 Datadog 方面也有充分的技术储备，已成功完成众多大规模迁移。
>
> 想进一步了解 Professional Services 及他们如何帮助你，请联系你的 Grafana Labs 代表。

#### 免责声明

*Gartner 不为其研究出版物中描述的任何厂商、产品或服务背书，也不建议技术用户只选择评级最高或具有其他称号的厂商。Gartner 研究出版物由 Gartner 研究机构的观点构成，不应被理解为事实陈述。Gartner 就该研究不作任何明示或暗示的担保，包括对适销性或特定用途适用性的担保。*

*Gartner® Magic Quadrant™ for Observability Platforms，Gregg Siegfried、Matt Crossley、Mrudula Bangera、Padraig Byrne，2024 年 8 月 12 日*

*GARTNER 是 Gartner 的注册商标与服务商标，Magic Quadrant 与 Peer Insights 是 Gartner, Inc. 和/或其关联公司在美国及国际上的注册商标，经许可在此使用。保留所有权利。*

*Gartner Peer Insights 内容由最终用户个人基于其自身对平台上所列厂商的体验所表达的观点构成，不应被理解为事实陈述，也不代表 Gartner 或其关联公司的观点。Gartner 不为此内容中描述的任何厂商、产品或服务背书，也不就该内容的准确性或完整性（包括对适销性或特定用途适用性的担保）作出任何明示或暗示的担保。*

---

## 总结

**关键结论**

- Professional Services 还帮助 LexisNexis 在四个月内完成 Datadog 迁移，实现可观测性成本节省超过 50%
- 事实上，另一家客户——一家 POS 支付服务提供商——在迁出 Datadog 后节省了约 40%
- 一家网络安全公司在把超过 2000 万个活跃 series 与数百个 Dashboard 从 Datadog 迁移到 Grafana Cloud 时有着类似体验

**行文脉络**

- 1. 成本节省
- 2. 开源、开放标准、OpenTelemetry
- 3. 单一 pane of glass
- 4. 提升开发者生产力与更深洞察
- 5. 与 Grafana Labs 的合作
- 6. 获得认可的可观测性领导力

*（本段由正文结构与核心要点自动整理。）*
