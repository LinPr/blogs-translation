# ObservabilityCON 2025：Grafana Labs 全部发布一览

> 原文标题：ObservabilityCON 2025: A guide to all the announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/observabilitycon-2025-announcements/
> 发布日期：2025-10-08

---


## 核心要点

- 更快的根因分析：把异常、依赖关系与时间线汇聚到单一视图中。它还与 Grafana Assistant 集成，让团队能把 30 分钟的 war room 变成 3 分钟的诊断
- 自从我们首次在 GrafanaCON 2025 上发布 Assistant 以来，我们看到了大量热情和参与，早期用户已经获得了可衡量的收益
- 想更多了解我们如何帮你用开放的可观测性云做更多事，请看主题演讲，下面则是对 ObservabilityCON 2025 全部新闻的快速回顾
- 想看 Grafana Labs 旗舰可观测性活动的最新内容，请查看 ObservabilityCON 2025 主页！
- 在 ObservabilityCON 上，团队还透露 Assistant 现在支持 profiles 与 MCP server，提供产品内引导，并提供量身定制的 RBAC 控制

## 导读

今天在伦敦举行的 [ObservabilityCON 2025](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt) 上，我们发布了一系列令人兴奋的 Grafana Cloud 公告与更新，它们重新构想了 SaaS 经济学，简化了大规模运行可观测性栈的复杂度，并提供了**真正有用**的 AI 工具。（通过聊天机器人做根因分析？是的，请给我来一份！）（全文分 4 个小节展开。）

---

想更多了解我们如何帮你用开放的可观测性云做更多事，请看[主题演讲](https://grafana.com/events/observabilitycon/2025/keynote/?pg=blog&plcmt=body-txt)，下面则是对 ObservabilityCON 2025 全部新闻的快速回顾。

![标题为「The Open Observability Cloud」的信息图，分三个板块：SaaS Economics、Complexity Simplified 与 Actually Useful AI](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F3114x1750%2Ffb19122e27%2Fobscon-25-announcements-release-summary.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 真正有用的 AI

我们已在 Grafana Cloud 中集成了 AI 能力，帮你更快解决故障、降低运维开销，并让任何技能水平的用户都能用上可观测性。

**Grafana Assistant**（[现已正式 GA](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=blog&plcmt=body-txt)）是一个上下文感知的 AI agent，它帮你：

- 更快地编写和调试查询
- 构建并优化 dashboard
- 调查问题与异常
- 理解遥测趋势与模式
- 用自然语言更直观地操作 Grafana

在 ObservabilityCON 上，团队还透露 Assistant 现在支持 profiles 与 MCP server，提供产品内引导，并提供[量身定制的 RBAC 控制](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/privacy-and-security/?pg=blog&plcmt=body-txt)。

![Grafana Assistant 界面截图，输入框中带有请求调查某个服务问题的任务提示](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x957%2F6f0b6be1ab%2Fobscon-25-announcements-assistant.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

自从我们首次在 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/llm-grafana-assistant/?pg=observabilitycon-2025-announcements&plcmt=in-text) 上发布 Assistant 以来，我们看到了大量热情和参与，早期用户已经获得了可衡量的收益。

> 「对我们来说最大的用例之一是降低工程师的认知负担」LexisNexis Risk Solutions 软件工程总监 Neil Wilson 说，「Grafana Assistant 帮我们更快找到根因——而且不需要对我们复杂系统的每个部分都有深厚专业知识。这缩短了培训时间，也降低了某位专家离职带来的风险。」

现在我们又向前迈了一步，推出 **Assistant Investigations**（[public preview](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/introduction/investigations/?pg=blog&plcmt=body-txt)），它使用多个专用 agent 去分析你的可观测性栈、发现异常行为，并拼出你系统更完整的图景。它会给出可执行的缓解与修复建议；由于它直接嵌在 Assistant 中，你得到的是解决复杂故障的一条无缝、有引导的工作流。

想了解更多，请看我们[关于 Assistant 与 Assistant Investigations 的博客](https://grafana.com/blog/2025/10/08/grafana-assistant-ga-assistant-investigations-preview?pg=observabilitycon-2025-announcements&plcmt=in-text)。

## SaaS 经济学重新构想

这是一个令人沮丧却无比熟悉的挑战：可观测性成本持续上升，但遥测数据的价值并没有同步跟上。这就是为什么我们在 ObservabilityCON 上做了若干发布，帮你优化可观测性成本、最大化数据价值，并降低云环境中的运维复杂度。

### 扩展后的 Adaptive Telemetry 套件：削减成本，保留全部价值

随着遥测数据量增长，区分信号与噪声、控制成本变得越来越难。这就是我们在 Grafana Cloud 里构建 Adaptive Telemetry 的原因：一整套功能，分析你的遥测数据是如何被使用的，并自动建议聚合、采样、丢弃或缩减低价值数据等动作。这让你能专注于让系统平稳运行的关键信号，同时降低可观测性成本。

这套能力起始于 [Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/?pg=blog&plcmt=body-txt) 与 [Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs/?pg=blog&plcmt=body-txt)，现在我们很高兴分享 **[Adaptive Traces](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-traces/?pg=blog&plcmt=body-txt)** 的正式 GA 以及 **[Adaptive Profiles](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/adaptive-profiles/?pg=blog&plcmt=body-txt)** 的私有预览。

**Adaptive Traces：最大化 tracing 数据的价值**

在现代分布式系统中，tracing 有助于揭示瓶颈与依赖关系，但随着规模扩大，成本攀升，dashboard 里也塞满了来自**成功请求**的冗余数据。Grafana Cloud 中的 Adaptive Traces 用 **tail sampling** 解决这个问题——这种技术会在收集完一条 trace 的全部或大部分 span 之后，才做出采样或丢弃的决定——从而确保你只保留真正重要的洞察。

凭借自定义策略管理、异常检测，以及与 [Traces Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces//?pg=blog&plcmt=body-txt) 的集成，Adaptive Traces 提供了一种强大的闭环体验，帮你穿透噪声、加速根因分析。

![图表展示某个 HTTP GET 服务的 span 延迟与实际采样到的 traces，以及异常检测的效果](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F988x816%2F9ae6d01953%2Fobscon-25-announcements-adaptive-traces.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

**Adaptive Profiles：可扩展的持续 profiling，而不让成本失控**

Grafana Cloud 中的 Adaptive Profiles 让你能跨基础设施扩展持续 profiling，而不必担心成本超支。它会根据工作负载的行为自动调高数据采集的精度，在真正重要的时刻给出关键的性能洞察，同时让日常监控保持高效、可负担。

想了解更多关于 Adaptive Traces、Adaptive Profiles 以及整个 Adaptive Telemetry 套件的信息，请看[这篇博客](https://grafana.com/blog/2025/10/08/adaptive-telemetry-suite-in-grafana-cloud/?pg=observabilitycon-2025-announcements&plcmt=in-text)。

### 集中掌控你的可观测性支出

借助 Grafana Cloud 中的 **Cost Management and Billing** 应用（[现已正式 GA](https://grafana.com/whats-new/2025-10-06-cost-management-and-billing-application/?pg=blog&plcmt=body-txt)），管理员能获得一套集中的工具来管理、控制和优化其可观测性支出。通过把账单与用量信息集中到一处，Cost Management and Billing 成为你的一站式中心：把钱归属到团队与项目、管理发票、设置主动的用量告警。

想了解更多，请访问 Cost Management and Billing 的[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/?pg=blog&plcmt=body-txt)。

![Cost Management and Billing dashboard 展示 2025 年 10 月的各项成本指标](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1614x936%2F73fc8f11e9%2Fobscon-25-announcements-cost-management.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

### Grafana Bring Your Own Cloud（BYOC）：利用你已有的 CSP 折扣

我们意识到许多用户已经在 AWS、Google Cloud 等云服务商（CSP）那里拥有折扣与抵扣额度。通过 [Grafana BYOC](https://grafana.com/products/bring-your-own-cloud-byoc/?pg=blog&plcmt=body-txt)，你可以在获得 Grafana Cloud 全部好处的同时，继续享用你与 CSP 之间的特殊价格协议。

想了解更多，请查看我们的 [Bring Your Own Cloud 页面](https://grafana.com/products/bring-your-own-cloud-byoc/?pg=blog&plcmt=body-txt)。

### Grafana Federal Cloud：安全可靠的可观测性

[Grafana Federal Cloud](https://grafana.com/products/fedramp-federal-cloud/?pg=blog&plcmt=body-txt)（[现已正式 GA](https://grafana.com/products/fedramp-federal-cloud/?pg=blog&plcmt=body-txt)）已获得 **FedRAMP High** 与 **DoD Impact Level 5（IL5）** 授权，使这个完全托管、高度可扩展的可观测性平台能服务于在高度受监管环境中运作的美国联邦机构与承包商。

Grafana Federal Cloud 为组织提供安全可靠的云端监控能力，覆盖其基础设施、应用与服务，确保数据保护并符合严格的安全标准。

想了解更多，请访问我们的 [Grafana Federal Cloud 文档](https://grafana.com/docs/federal-cloud/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：**FedRAMP High 与 DoD IL5 这两个认证，值得简单说明它到底意味着什么、以及为什么它足以单独发一条公告**。**FedRAMP（Federal Risk and Authorization Management Program）是美国联邦政府的云服务安全授权体系，分 Low / Moderate / High 三档**——**High 档大致对应「一旦数据泄露会造成严重或灾难性影响」的系统，比如执法记录、医疗数据、关键基础设施**。**而 DoD IL5（Impact Level 5）是国防部自己的分级，用于处理受控非机密信息（CUI）中较敏感的那部分**。**这两者都不是"填个表"能拿到的**：**通常要数年时间，涉及数百项 NIST SP 800-53 控制项的落实与审计**（**加密、审计日志、访问隔离、物理安全、供应链审查、人员背景调查……**）。**这对产品的实际影响是**：**它把客户群从"任何公司"缩小到"任何公司 + 美国联邦机构"，但后者此前是完全不可触达的**——**政府部门有预算、有强制性的可观测性需求，却没有合规的产品可以买**。**顺带说一个常见的误解**：**很多人以为这类认证只是"合规装饰"，实际上它反向驱动了产品架构**——**比如"数据必须留在美国境内"这条要求，就直接决定了 region 设计与多租户隔离方式**。**这也是为什么 Federal Cloud 是一个独立产品线而不是一个开关**。

## 复杂度被简化

可观测性历来昂贵、割裂、难以扩展，这就是我们在添加新能力，帮助从开发者到 SRE 的每一位工程师降低复杂度、为企业级工作负载交付可靠性。

### 由 knowledge graph 驱动的全栈可观测性

面对当今的复杂系统，你无法孤立地监控应用或基础设施——你需要覆盖**整个技术栈**的可观测性。这正是 [Grafana Cloud Knowledge Graph](https://grafana.com/docs/grafana-cloud/knowledge-graph/?pg=blog&plcmt=body-txt)（前身是 Asserts）的用武之地。

[knowledge graph](https://grafana.com/docs/grafana-cloud/knowledge-graph/?pg=blog&plcmt=body-txt) 把 Grafana Cloud 中 [Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt)、[Frontend Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=blog&plcmt=body-txt) 与 [Kubernetes Monitoring](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=blog&plcmt=body-txt) 各方案里的 metrics、logs、traces 与 profiles 连接起来，并把它们组合成一张关于系统应用、数据库、节点等实体的单一智能地图。随后 knowledge graph 会为你提供：

- **统一、智能的工作流**：自动发现并映射服务与依赖关系，呈现精选的 dashboard 与实时健康洞察，无需深厚的 PromQL 功底。
- **更快的根因分析**：把异常、依赖关系与时间线汇聚到单一视图中。它还与 Grafana Assistant 集成，让团队能把 30 分钟的 war room 变成 3 分钟的诊断。
- **开箱即用的洞察**：与 Application Observability 配合使用时，knowledge graph 为 Kubernetes、数据库和云服务提供内置智能，减少告警疲劳、缩短 MTTR，让工程师能高效地排障。
- **面向整个团队的集中知识**：把已有的 dashboard、告警，甚至 metrics 上的 tags 直接集成进 knowledge graph，这样在 RCA 期间团队每个人对系统行为与状态都有共同理解。

想了解更多关于 Grafana Cloud Knowledge Graph 的信息，[请看我们的文档](https://grafana.com/docs/grafana-cloud/knowledge-graph/?pg=observabilitycon-2025-announcements&plcmt=in-text)。

![复杂的网络图，互连的节点与连线展示服务之间的关系](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1616x963%2Fdaa3e9ed8a%2Fobscon-25-announcements-knowledge-graph.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

> 💡 **译注**：**"knowledge graph（知识图谱）用于可观测性"这个说法很容易被当成营销词，但它在这里指的是一件很具体的事，值得拆开看**。**传统可观测性的组织方式是"按信号分家"**：**metrics 在 Prometheus 里，logs 在 Loki 里，traces 在 Tempo 里，profiles 在 Pyroscope 里**——**而它们之间唯一的连接是几个字符串标签**（**`service.name`、`k8s.pod.name`、`host.name`……**）。**这些标签的问题是**：**它们是"扁平的"，只表示"这条数据和那个实体有关"，不表示"那个实体依赖另一个实体"**。**所以当你看到某个服务延迟飙高时，系统不知道它下游调用了谁，也不知道那个下游跑在哪台机器上**——**这些关系只存在于人的脑子里或架构图里**。**knowledge graph 做的事就是把这些关系**显式建模**成图**：**节点 = 服务/数据库/节点/Pod，边 = 依赖/部署在/调用**。**一旦关系被建模，两个能力才成为可能**：**（1）**沿图遍历的传播分析**——**A 慢是因为它调 B，B 慢是因为它和 C 抢同一个数据库连接池**——**这种跨三跳的推理，纯看单信号 dashboard 是做不出来的**；（**2）**自动收敛**——**一个根因故障会让 50 个服务同时告警，但如果知道拓扑，就能判断"这 50 个告警都是从同一个上游传下来的"，把它们折叠成 1 个**。**这就是为什么公告里说它能"减少告警疲劳"——**不是因为告警变少了，而是因为"同一件事"被识别为同一件事了**。**顺带说，这也是为什么它前身叫 Asserts**（**断言/断言式监控，就是从"系统应该是什么样"的拓扑出发做判断**）——**改名成 knowledge graph 反而更准确地描述了它的技术本质**。

### Service Center：以服务为中心的视图

在可观测性的语境里，**service（服务）** 是一个或一组软件功能。这些服务是从 metric labels 动态推导出来的，但在分布式系统里它们可能变得难以追踪，因为这些 labels 在分裂到微服务、集群或区域之后往往并不一致。

而借助 [Grafana Cloud Service Center](https://grafana.com/docs/grafana-cloud/alerting-and-irm/service-center/?pg=blog&plcmt=body-txt)，你可以定义自己的**静态** service label 定义，让你的团队有一个统一的视图来组织和支持某个服务。这有助于你定义归属关系，并更好地追踪服务的健康与性能。通过 [Service Center](https://grafana.com/docs/grafana-cloud/alerting-and-irm/service-center/?pg=blog&plcmt=body-txt)，你可以获得：

- **Inventory（清单）**：这个落地页包含与某个特定服务相关的全部 Grafana Cloud 资源，并带有可直接跳转到各产品域预过滤视图的链接。
- **Operational review（运营复盘）**：团队可以查看基于 SLO、告警、故障与 Grafana Cloud IRM 页面的历史摘要信息。随后可以借助这些数据评估某段时间内的服务表现，从而持续改进运维与可靠性。

Service Center 最新的更新包括正在触发的告警规则与告警实例的历史视图。我们还增加了平均解决时间（MTTR）、平均响应时间、按用户划分的告警组归属，以及按数据源划分的 page 的历史视图。

想了解更多，请看我们的 [Service Center 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/service-center/?pg=blog&plcmt=body-txt)。

![Dashboard 展示故障详情、SLO 与告警数据，包含错误预算等信息](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1427x872%2F95970a1394%2Fobscon-25-announcements-service-center.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

### 即将推出 public preview：Database Observability 与 Instrumentation Hub

大多数应用性能问题的源头都在数据库，而传统工具只能停在「数据库很慢」这一步。但借助 Grafana Cloud 中的 **Database Observability**，你可以打开这个黑盒，获得**查询级**的可见性与 AI 驱动的优化建议，让数据库排障更快更容易。

你可以用 Database Observability 追踪跨数据库的每一条查询，并轻松地把查询与应用、基础设施信号关联起来。此外，你可以深入到执行计划、schema 细节与索引中定位低效点，还能拿到 AI 驱动的、可直接运行的代码建议。

Database Observability 很快就会在 public preview 中提供。[加入 waitlist](https://forms.gle/VeoxhXqSMkrHULQH9) 以便在可用时收到通知。

同样即将推出：**Instrumentation Hub**，一个点选式的体验，让你能自动发现 instrumentation 的缺口，并大规模部署可观测性覆盖范围。

[点击这里](https://docs.google.com/forms/d/e/1FAIpQLSdiA40upSyEzu-xh0MZ9jTQPzLHpMfvr18kV-Z-z42XxHF_Sg/viewform)报名早鸟访问。

![Dashboard 展示数据库性能指标：耗时、错误、速率、累计时间等](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1144%2F9ba4a0137e%2Fobscon-25-announcements-db-observability.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

> 💡 **译注**：**"大多数应用性能问题的源头都在数据库"这句话不只是常识,它还解释了一个尴尬的现状：可观测性投入最大的地方（应用侧插桩、分布式追踪）往往不是问题所在的地方**。**原因是**：**应用侧的可见性技术上容易实现（加 SDK 就行），而数据库侧的可见性技术上很难**——**因为数据库通常不是你的代码，你只能通过它暴露的少量指标（连接数、QPS、慢查询数）来观察它**。**所以你看到的典型场景是**：**某个接口慢，你在 trace 里看到它的 span 花了 800ms，然后看到一个 `SELECT` 子 span 花了 780ms**——**到这里 tracing 就到底了，因为 span 只会告诉你"这条 SQL 花了多久"，不会告诉你"为什么"**（**缺索引？执行计划退化了？锁等待？还是被别的会话拖住了？**）。**Database Observability 要补的正是这一段**：**把查询文本、执行计划、schema、索引这些"数据库内部信息"拉进可观测性平台，和 trace/日志对齐**。**这条链路一旦打通，那个 780ms 的 span 就能直接点进去看到"这条 SQL 没走索引，全表扫描了 200 万行"**。**顺带说，"AI 驱动的、可直接运行的代码建议"这个设计很关键**——**数据库优化的建议（比如创建索引）是有风险的（写入变慢、锁表），所以给出"ready-to-run 的 DDL"而不是"建议你加个索引"，等于把责任边界说清楚了：工具建议、人决策、然后执行**。**这也是第 1849 篇里"human in the loop"原则在另一个产品上的体现**。

## 致敬 Grafana Labs 的合作伙伴

今年的 ObservabilityCON 上，我们举办了有史以来第一届 **Grafana Labs Partner Summit**，并借首届 Grafana Labs Partner Awards 表彰了合作伙伴生态所创造的非凡影响。

2025 年的奖项在收入影响、新客户获取、销售协作、赋能以及客户成功等方面表彰卓越表现，聚焦那些在与 Grafana Labs 合作交付价值、共同塑造可观测性未来方面真正树立了标杆的伙伴。各类别的获奖者见下图：

![橙色背景，文字为「Grafana Labs Partner Summit」与「Partner Award Winners」](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1920x1080%2Fe3a224b88e%2Fobscon-25-announcements-partner-summit.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

Partner Summit 还提供了一个专门的场合，通过分享战略更新、即将推出的计划以及联合营销与 go-to-market 协作的新机会，来加强与我们合作伙伴的一致性。

想了解更多与 Grafana Labs 的合作机会，请访问[这个页面](https://grafana.com/partnerships/?pg=observabilitycon-2025-announcements&plcmt=in-text)。

想看 Grafana Labs 旗舰可观测性活动的最新内容，请查看 [ObservabilityCON 2025 主页](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt)！

---

下图把这十几个发布按文章的三条主线归位，方便看清它们之间的层次关系：

```
 ┌──────────────────────────────────────────────────────────────────────┐
 │                     ObservabilityCON 2025 发布全景                     │
 └──────────────────────────────────────────────────────────────────────┘

 ① 真正有用的 AI（AI 辅助工作流，横向贯穿下面三类）
 ┌──────────────────────────────────────────────────────────────────────┐
 │ Grafana Assistant  ── GA ──▶ 写查询/建 dashboard/解释趋势/自然语言导航 │
 │   新增：Profiles 支持 · MCP server · 产品内引导 · 专属 RBAC            │
 │        │                                                             │
 │        └──▶ Assistant Investigations（public preview）               │
 │             多个专用 agent 并行分析 → 异常 + 建议                      │
 └──────────────────────────────────────────────────────────────────────┘

 ② SaaS 经济学重新构想（成本与合规，决定"能不能用得起/能不能用"）
 ┌──────────────────────────────────────────────────────────────────────┐
 │ 管数据量    Adaptive Telemetry 套件                                   │
 │             Metrics(GA) · Logs(GA) · Traces(GA) · Profiles(预览)       │
 │             └─ 手段：聚合 / 采样 / 丢弃 / 降精度                       │
 │                                                                      │
 │ 管钱        Cost Management and Billing ── GA ── 归属+发票+用量告警    │
 │                                                                      │
 │ 管采买方式  BYOC（沿用自有 CSP 折扣）                                  │
 │             Federal Cloud ── GA ── FedRAMP High / DoD IL5             │
 └──────────────────────────────────────────────────────────────────────┘

 ③ 复杂度被简化（把"孤立监控"变成"有拓扑的整体")
 ┌──────────────────────────────────────────────────────────────────────┐
 │ Knowledge Graph（原 Asserts）                                        │
 │   metrics + logs + traces + profiles                                 │
 │        │                 ▲                                           │
 │        │                 │ 跨信号连接                                  │
 │   App O11y / Frontend O11y / K8s Monitoring                          │
 │        │                                                             │
 │        ├──▶ 单一智能地图：app / db / node 的实体与依赖                 │
 │        │                                                             │
 │   Service Center ── 静态 service label 定义 → 归属 + 运营复盘          │
 │                                                                      │
 │   即将（public preview）                                              │
 │   Database Observability（查询级可见性 + 执行计划 + AI 建议）           │
 │   Instrumentation Hub（自动发现插桩缺口并规模化部署）                  │
 └──────────────────────────────────────────────────────────────────────┘
                    │
                    ▼
        所有能力都在 Grafana Cloud 一个平台上交付
```

**读这张图的关键**：**① 是横切的"效率层"**（**它不拥有数据，只帮你更少时间地使用数据**）；**② 是"经济层"**（**决定数据量与采买方式，即成本边界**）；**③ 是"结构层"**（**决定数据之间的连接方式，即洞察上限**）。**三者相乘才是产品主张**：**同样一份 telemetry，有拓扑结构 + 有 AI 探索 + 有成本控制，才可能"做更多事"**。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

**Tags**：[ObservabilityCON](https://grafana.com/tags/observabilitycon?pg=observabilitycon-2025-announcements)

> 💡 **译注**：**把这篇"发布汇总"和它链接的各个单篇博客对照，能看出一条很清晰的叙事结构，值得点出来**：**三个板块的顺序不是随意的**——**它对应的是厂商认为客户会依次遇到的三个瓶颈**。**第一个瓶颈是"数据太贵"**（**② SaaS 经济学**），**因为这是所有人最先撞上的墙**：**信号一多，账单先炸，然后团队才开始想"哪些数据其实没用"**。**第二个瓶颈是"数据之间没有关系"**（**③ 复杂度被简化**），**因为当你把数据量控制住之后，会发现剩下的数据依然回答不了"为什么"**——**这就是 knowledge graph 与 Database Observability 要解决的**。**第三个瓶颈才是"人不够用"**（**① AI**），**因为前两个问题解决后，剩下的限制是"有多少工程师懂怎么问对问题"**。**换一个角度看这条路径也是成立的**：**成本优化是"砍"（少存），拓扑建模是"连"（存得更有结构），AI 是"问"（用得更省力）**——**顺序恰好是从"减少投入"走向"提高产出"**。**顺带一个实用提醒**：**别被"AI 排障"吸引就从①开始上手**——**如果数据本身没有拓扑结构、成本也没控住，AI 拿到的是一堆昂贵但孤立的数据，它只能做局部问答，做不出跨服务的推理**。**真正的杠杆顺序是先②（把账单和用量看清）、再③（把拓扑建起来）、最后①（让 AI 在结构化的数据上探索）**。**这也解释了为什么这三条主线里，只有 AI 那条被写成"actually useful"**——**厂商自己也知道这个词是在回应"AI 只是花架子"的质疑，而"有用"的前提恰恰是下面两层已经打好了地基**。

---

## 总结

**关键结论**

- 更快的根因分析：把异常、依赖关系与时间线汇聚到单一视图中。它还与 Grafana Assistant 集成，让团队能把 30 分钟的 war room 变成 3 分钟的诊断
- 自从我们首次在 GrafanaCON 2025 上发布 Assistant 以来，我们看到了大量热情和参与，早期用户已经获得了可衡量的收益
- 想更多了解我们如何帮你用开放的可观测性云做更多事，请看主题演讲，下面则是对 ObservabilityCON 2025 全部新闻的快速回顾

**行文脉络**

- 真正有用的 AI
- SaaS 经济学重新构想
- 复杂度被简化
- 致敬 Grafana Labs 的合作伙伴

*（本段由正文结构与核心要点自动整理。）*
