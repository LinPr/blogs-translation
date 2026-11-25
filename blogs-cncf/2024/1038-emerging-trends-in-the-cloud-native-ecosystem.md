# 云原生生态的若干新兴趋势

> 原文标题：Emerging trends in the cloud native ecosystem
> 原文链接：https://www.cncf.io/blog/2024/11/19/emerging-trends-in-the-cloud-native-ecosystem/
> 发布日期：2024-11-19
> 原文作者：Jatinder Singh Purba、Krishnakumar V、Prabhat Kumar、Shreshta Shyamsundar（Infosys）

---

## 核心要点

- Infosys 团队给出 2025 年的六条云原生主线：**FinOps 成本治理、内部开发者平台（IDP）、云原生承载 AI、可观测性开放标准、云原生安全、绿色 IT**，外加一条贯穿十年的底层趋势——Kubernetes 成为企业标配。
- 成本治理的代表项目是 **OpenCost**，它与 OpenTelemetry、Jaeger、Prometheus、OpenSearch 一起构成「先能观测，才能省钱」的链路。
- Backstage 在 2023 年 CNCF 年度报告中拿下**终端用户贡献数第一**、整个生态**增速第四**；Infosys 为一家美国保险公司实施后，新开发者上手时间缩短约 **40%**、代码部署频率提升 **35%**。
- OpenAI 自 2016 年起就在 Kubernetes 上跑训练与推理，集群规模已达 **2500 个节点**；CNCF 今年发布了云原生 AI Landscape 与白皮书。
- 可观测性的话语权正从商业厂商转向开放标准：**OpenTelemetry** 与 **TAG-Observability** 在推「可观测性查询语言规范」。
- 可持续性已从「可选项」变成合规项：欧盟 2024 年的可持续性报告规则是主要推力，**Kepler**（基于 eBPF 的能耗估算）与 **OpenCost** 是当前可试点的两个项目。

## 导读

这是一篇面向企业决策者的年度趋势盘点，视角来自 Infosys 的云原生实践团队，而不是 CNCF 官方。文章的结构很清楚：六条趋势，每条说清「为什么现在发生」「有哪些项目在支撑」「企业可以怎么起手试点」。它不复述项目功能，而是把项目放回到预算、合规、开发者体验这些真实约束里。如果你需要一份给管理层看的「2025 年该往哪投」的材料，或者想快速知道某个方向上有哪些现成的 CNCF 项目可用，这篇文章的密度是够的。

---

在 2024 年的最后一个季度，云原生生态依然强劲，终端用户正在收获十多年现代化改造带来的好处。本文梳理了观察到的若干趋势，它们将引导 2025 年云原生生态的投资方向与终端用户兴趣。这些趋势大多由 Linux Foundation 旗下的基金会推动，包括 Cloud Native Computing Foundation（CNCF）、The FinOps Foundation、Open Source Security Foundation（OpenSSF）与 LF AI & Data Foundation。

下图把六条趋势与各自的代表项目放在一起：

{{< figure src="/images/posts/cncf/1038-emerging-trends-in-the-cloud-native-ecosystem/01-trends.svg"
    caption="六条趋势的共同点：每一条都能落到一个具体的 CNCF 或姊妹基金会项目上，而不是纯概念。" >}}

## 云成本控制变酷了：FinOps 是新时尚

云原生架构如今是绿地项目的默认选择。企业客户对云原生架构的大规模采用，伴随着过去几年对成本的日益关注 [1]。与典型的单体相比，云原生架构更复杂、层次更多。用基础设施即代码（IaC）做自动化，让团队可以大规模地创建和销毁基础设施，形成一个高度动态、需要计量和管理成本的环境。随着越来越多组织向云与云原生架构做现代化改造，计量和控制成本将变得至关重要。

虽然 FinOps 有自己的独立基金会，但 CNCF 的项目如 OpenCost 正在推动这一领域向前 [2, 3]。OpenCost 是一个提供 Kubernetes 开销与资源分配可见性的工具，它帮助准确计量并按比例分摊成本。此外，客户也在寻找正确的工具与最佳实践，在不牺牲性能的前提下降低整体开销。云原生生态正在快速演进以满足这一需求。

这一趋势与「能否观测和计量资源消耗及 IT 资产的其他参数」密切相关。因此，OpenTelemetry、Jaeger、Prometheus 以及 OpenSearch（隶属 Open Search Foundation）等相关项目也有助于实现这一目标。

*组织可以通过试点 OpenCost 这类 FinOps 项目来实践这一趋势，并努力弄清 IT 预算究竟花在了哪里。*

## 你的开发者是不是快被工具淹没了？IDP 是救生筏！

云原生方法引入的额外工具会增加开发者摩擦，这不是秘密。容器之类的概念革新了运维，但它们也带来了开发者除应用代码库与工具链之外还必须掌握的新概念。因此，2023 年见证了内部开发者门户（IDP）与平台工程的迅速崛起，用来应对这一问题。

Backstage 是开发 IDP 的开放框架 [4]。在 2023 年 CNCF 年度报告中，它录得了最高的终端用户贡献数，在整个生态中的增速排名第四 [5]。这证明了终端用户对 IDP 的兴趣。尤其是 Backstage，它正快速成为构建 IDP、加速云原生生产力的既成标准。

IDP 是保障开发者生产力的必需品，也是平台工程这一更大主题中相当大的一部分。除开发者门户之外，客户还在寻求平台工程能力，以便在 Kubernetes 核心之上构建对开发者与运维都友好的抽象。

Infosys 最近为一家领先的美国保险公司实施的 Backstage 方案已经显示出令人期待的结果 [6]。该方案把新开发者的上手时间缩短了约 40%，把代码部署频率提升了 35%。它大幅优化了从产生需求到上生产的交付周期，并相应提升了客户满意度。

*终端用户可以先分析业界已有的内部开发者门户，再在组织内试点。实施 Backstage 是个很有前景的第一步，因为它是 CNCF 项目，势能很足，采用者也在增加。*

## 云原生为 AI 提供动力

自 2016 年以来，行业先驱 OpenAI 一直在 Kubernetes 上运行其训练与推理工作负载 [7]。它通过运行多达 2500 个节点的集群，把平台技术的边界向前推。云原生技术与平台的优势——比如可扩展性与动态性——会直接转移到人工智能（AI）工作负载上。对于大语言模型（LLM）尤其如此，这个快速演进的 AI 技术领域正在改变它触及的每一个行业。云原生领域服务 AI 训练与服务的趋势，横跨 LF AI & Data 与 CNCF 两个基金会 [8]。CNCF 也在今年早些时候发布了一份云原生 AI Landscape 以及配套白皮书 [9, 10]。

LF AI & Data 与 CNCF 托管着 AI 革命的关键构建块项目，包括：

- OPEA，一组面向 GenAI 工作负载的云原生模式 [11]
- Milvus，一个高性能向量数据库 [12]
- Kubeflow，在 Kubernetes 上部署机器学习工作流的项目 [13]
- KServe，用于服务预测式与生成式机器学习模型的工具集 [14]

除项目之外，Kubernetes 本身也在做基础性改进，比如用弹性索引作业（elastic indexed job）更好地承载 AI 工作负载的需求 [15]。这一领域相当多的思想领导力来自 CNCF 运行时技术咨询组（TAG-Runtime）下属的云原生 AI 工作组 [16]。

*尝试 AI 的公司通常从专有 SaaS 或云服务起步。它们可以进一步搭建并运行 KServe 这样的开源项目，用开源 LLM 做实验，从而把触角延伸到云原生 AI。能够自行筛选并自托管 LLM，是应对专有方案在隐私、安全、监管方面顾虑的第一步，也是在这一领域建立自研能力的第一步。*

## 跨越孤岛：开放标准统一可观测性

可观测性对云原生项目的成功至关重要，因为它们的架构复杂且动态。此外，随着混合云与多云环境的兴起，拥有一套全面的可观测性方案变得很关键。云原生可观测性必须超越 CPU、内存、存储、网络吞吐这类传统指标。而且，云原生可观测性的指标量与相关元数据比传统环境高出若干个数量级。所有这些都给「为云原生架构实现有效可观测性」带来了技术与运维上的挑战。

过去十年，这一云原生技术领域一直由大型闭源商业厂商驱动。尽管 Prometheus（带时序数据库的监控系统 [17]）与 Fluentd（统一的日志层 [18]）这类开源项目被广泛采用，终端用户通常还是会转向 Dynatrace、AppDynamics、Splunk 这类功能更完整的商业套件。但这也带来了成本与可移植性上的顾虑。

两个关键的 CNCF 项目正通过「可观测性查询语言规范」[19] 等倡议推动这一领域的变化。这两个项目是 OpenTelemetry——一套为指标、日志与链路创建遥测管道的工具、API 与 SDK [20]——以及可观测性技术咨询组（TAG-Observability）[21, 22]。这种走向开源标准的趋势正在可观测性领域推动良性变化，并为终端用户与服务提供方带来大量参与机会。

*试点 OpenTelemetry 与 Fluentd 这类 CNCF 项目，可以改进可观测性管道、减少厂商锁定并降低成本。*

## 云原生安全：一场新的高风险博弈

现代架构需要新的、有创意的安全方法。零信任与安全供应链这类概念，正在同时获得终端用户组织与国家层面的关注 [23]。随着采用微服务架构的应用数量增加，加上有组织恶意行为者（例如 Lockbit 2.0、Conti）手段日益复杂，安全在 CNCF 的优先级清单上位居首位 [24]。

最近毕业的项目 Falco（运行时安全威胁检测工具）是朝这个方向迈出的一大步 [25]。此外，云原生架构同时依赖 CNCF 以及 OpenSSF [26] 等相关 Landscape 与基金会来推动安全供应链的创新。TAG-Security 是 CNCF 的关键组成部分 [27]。除保障 CNCF 项目的安全之外，它还发布白皮书，为业界在安全议题上提供方向 [28]。作为安全的关键组成部分，策略即代码（policy as code）这一领域正由 Open Policy Agent（OPA）与 Kyverno 等项目推动 [29, 30]，两者都提供把安全策略定义为代码的能力。

虽然已有前沿的开源项目覆盖安全领域的某些部分，这一趋势仍由成熟安全厂商提供的产品套件主导。此外，各家云厂商也提供与其实现原生的安全产品套件，比如 AWS Inspector 与 Microsoft Defender for Cloud。开源与成熟厂商合作提供全面安全方案的这一趋势，很可能在可预见的未来延续下去。

*终端用户可以同时借助厂商与开源项目，在基础设施与应用的所有层次上实施安全护栏。组织可以通过教育安全团队了解云原生与微服务架构带来的新挑战，来提升其能力。*

## 未来是绿色的：为什么可持续 IT 不再是可选项

GreenIT、GreenOps 与可持续性如今是热门话题。有些 CNCF 项目通过计量 Kubernetes 平台上应用的碳消耗来服务这一需求。例子包括 Kepler [31]——一个使用扩展伯克利包过滤器（eBPF）采集并导出指标、以估算各 Pod 能耗的 operator——以及 OpenCost [32]，一个提供 Kubernetes 开销与资源分配可见性的工具。对碳消耗的可观测性是降低碳排放、提升可持续性的关键第一步。

可持续的 IT 运营正越来越多地受到立法驱动，比如 2024 年欧盟的可持续性报告规则与条例 [33]。企业目前通过绿色数据中心、减少终端设备等项目摘取低垂的果实。但在未来几年，它们需要深入下去，为应用开发找出最可持续的选择。

这一领域的工具仍处于早期阶段，但有多个开源项目与标准正在开发中。走在前列的终端用户正在把绿色原则整合进自己的工具与应用，以降低碳足迹。

> 💡 **译注**：为什么用 eBPF 估能耗而不是直接读电表？因为 Pod 级别没有「电表」可读——一台机器上几十个容器共享同一份功耗，唯一能拆分的办法是采集硬件性能计数器（PMU）与 cgroup 级 CPU 周期/指令数，再套上能耗模型换算成焦耳。Kepler 正是走这条路：它用 eBPF 在内核侧低成本地取这些计数器，因此观测开销小到可以常开。但要注意这是**估算**：模型基于特定 CPU 架构的回归系数，跨代际硬件会漂移，适合做趋势与归因，不适合当电费账单。

*作为第一步，组织可以为其容器工作负载试点 Kepler 或 OpenCost。*

*对于已部署 IT 版图中的其他层次，公司可能需要从云厂商或第三方厂商那里识别并筛选出计量碳成本与可持续性影响的工具。*

如果缺少一条在过去十年一直驱动云原生的总括性趋势，这份清单就不完整——那就是 Kubernetes 成为现代技术平台首选的云原生编排器。

### 从小众到常态：Kubernetes 已是企业必备工具

Google 在 2014 年首次将 Kubernetes 开源，作为其内部编排器 Borg 的开放实现 [34]。它是 CNCF 的第一个项目，也是第一个毕业的项目。它已成为现代化项目的既成平台。Kubernetes 保持着每年三个版本的节奏，但在其成熟阶段，正在推进的多数特性都围绕可靠性、扩展性与安全性。这是好事，因为它提升了 Kubernetes 的生产就绪度——在可预见的未来，它很可能仍是现代化改造与绿地开发的首选平台。

终端用户正在通过标准化最佳实践、为围绕 Kubernetes 构建有效平台建立稳定的蓝图，来为云原生实现的未来做准备。这一趋势也体现在平台工程的兴起与被接受上——如今它聚焦于围绕 Kubernetes 建设有效平台所需的工具链 [35]。

平台工程是设计、构建与运营可复用软件平台的实践，为多个应用提供运行基础。它带来更快的交付、更好的质量与更高的可扩展性。除 Kubernetes（当今多数平台的核心引擎）之外，平台工程还聚焦于可观测性、策略即代码、内部开发者门户、安全、持续集成/持续开发（CI/CD）与存储等构建块。最终结果是：为平台上托管的任何应用提供可靠性、性能、可扩展性与可用性这类业务能力，并让用户以声明式、自助的方式获得这些能力。

{{< figure src="/images/posts/cncf/1038-emerging-trends-in-the-cloud-native-ecosystem/02-platform-layers.svg"
    caption="平台工程的三层结构：Kubernetes 提供调度与隔离，中间层把各类能力做成可复用构建块，最上层交付的是业务可感知的能力。" >}}

*终端用户组织需要建立强大的平台工程能力。这将对「如何用 Kubernetes 构建有效容器平台」产生重大影响。一个不错的起点是梳理组织内的关键用例，找出哪些可以通过平台工程方法标准化和自动化。*

## 参考资料：

[1] <https://www.cloudkeeper.com/insights/blog/2024-state-finops-report-key-trends-cloud-finops>

[2] <https://www.finops.org/introduction/what-is-finops/>

[3] <https://www.opencost.io/>

[4] <https://backstage.io>

[5] <https://www.cncf.io/reports/cncf-annual-report-2023/>

[6] <https://www.cncf.io/case-studies/infosysinsurancecustomer/>

[7] <https://kubernetes.io/case-studies/openai/>

[8] <https://lfaidata.foundation/>

[9] <https://landscape.cncf.io/?group=cnai>

[10] <https://www.cncf.io/reports/cloud-native-artificial-intelligence-whitepaper/>

[11] <https://opea.dev/>

[12] <https://milvus.io/>

[13] <https://kserve.github.io/website/latest/>

[14] <https://www.kubeflow.org/>

[15] <https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3715-elastic-indexed-job#summary>

[16] <https://tag-runtime.cncf.io/wgs/cnaiwg/>

[17] <https://prometheus.io/>

[18] <https://www.fluentd.org/>

[19] <https://github.com/cncf/tag-observability/blob/main/working-groups/query-standardization.md>

[20] <https://opentelemetry.io/>

[21] <https://github.com/cncf/tag-observability>

[22] <https://github.com/cncf/tag-observability/blob/whitepaper-v1.0.0/whitepaper.md>

[23] <https://www.whitehouse.gov/wp-content/uploads/2022/01/M-22-09.pdf>

[24] <https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-cncf-on-demand-webinar-understanding-the-open-source-cloud-native-security-landscape/>

[25] <https://falco.org/>

[26] <https://openssf.org/community/sigstore/>

[27] <https://github.com/cncf/tag-security>

[28] <https://tag-security.cncf.io/publications/>

[29] <https://www.openpolicyagent.org/>

[30] <https://kyverno.io/>

[31] <https://sustainable-computing.io/>

[32] <https://www.opencost.io/>

[33] <https://finance.ec.europa.eu/capital-markets-union-and-financial-markets/company-reporting-and-auditing/company-reporting/corporate-sustainability-reporting_en>

[34] <https://www.sdxcentral.com/articles/news/how-kubernetes-1-29-improves-open-source-cloud-native-production-readiness/2023/12/>

[35] <https://www.gartner.com/en/articles/what-is-platform-engineering>

---

## 总结

- **六条趋势其实共用一条公式**：先能观测（OpenTelemetry / Prometheus / Kepler），再做归因（OpenCost），最后才能优化（FinOps / GreenOps）。跳过第一步的成本治理，往往只是在猜。
- **IDP 的收益可以用数字说话**：上手时间 −40%、部署频率 +35%，这两个指标比「开发者体验提升」更能说服预算审批人，也说明平台工程的价值应当这样度量。
- **AI 与云原生不是两个赛道**：OpenAI 2500 节点集群、KServe/Kubeflow/Milvus/OPEA 的分工，说明云原生正在成为 AI 的默认底座；Kubernetes 侧为此做的调整（弹性索引作业）是具体的信号。
- **可观测性是最可能出现标准更替的领域**：从商业套件转向开放标准，直接动因是成本与可移植性；查询语言规范化这一步一旦落地，迁移成本会显著下降。
- **绿色 IT 的驱动力是监管而非技术**：欧盟 2024 报告规则是第一推动力，Kepler / OpenCost 现在能做的只是「容器层」的计量，其余层次仍需从云厂商或第三方补齐。
- **Kubernetes 的成熟表现在节奏上**：每年三个版本不变，但特性重心已从「加功能」转向可靠性、扩展性、安全性——这也是平台工程能成立的前提。

一句话：这六条趋势可以归为两句话——「把成本与碳变成可计量的数」和「把平台变成可复用的产品」。
