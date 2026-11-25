# 2024 年值得关注的 8 大云计算趋势

> 原文标题：Top 8 cloud computing trends to look for in 2024
> 原文链接：https://www.cncf.io/blog/2024/01/23/top-8-cloud-computing-trends-to-look-for-in-2024/
> 发布日期：2024-01-23

---

## 核心要点

- 2024 年全球云计算基础设施支出预计**首次突破 1 万亿美元**（IDC），推动力来自大企业与中小组织的共同迁移。
- 趋势来自与 **20 位云领域 C-level 高管**在 KubeCon + CloudNativeCon North America 2023 上的交流，共总结出 8 条。
- 8 条分别是：AI as a Service、混合云与多云、边缘计算、量子计算、Serverless、绿色计算、低代码/无代码、Kubernetes 与 Docker 关注度上升。
- 量化数据：**81%** 的组织已使用两家及以上云厂商（Gartner）；边缘计算市场到 2028 年将增长 **1113 亿美元**（CAGR 15.7%）；Serverless 2023–2028 年 CAGR 为 **23.17%**；ICT 行业贡献了全球约 **1.8%–3.9%** 的温室气体排放。

## 导读

这是一篇趋势速览：作者在 KubeCon NA 2023 上与 20 位云厂商与云用户的 C-level 高管交谈，把听到的判断整理成 8 条方向。文章的价值不在于深度论证，而在于给出可核对的数字锚点——万亿级支出、81% 多云采用率、边缘与 Serverless 的复合增长率。阅读时建议带着一个警惕：8 条趋势里既有真正在改变架构决策的（AI as a Service、多云、边缘），也有被媒体热度推高的（量子计算在 2024 年还远不到生产就绪）。文中的市场数字来自 Gartner、MarketsandMarkets、Mordor Intelligence 等机构的公开引用，可作为内部预算讨论的参考，但不宜当作精确预测。

---

本文带你了解 AI 的影响力、关键技术预测，以及云基础设施领域正在演进的格局。

你知道吗？根据 IDC 的预测，全球云计算基础设施支出将在 2024 年[首次突破 1 万亿美元](https://www.businesswire.com/news/home/20201015005069/en/Cloud-Adoption-and-Opportunities-Will-Continue-to-Expand-Leading-to-a-1-Trillion-Market-in-2024-According-to-IDC)。这是个惊人的数字！而且推动这股浪潮的不只是大公司，中小组织也在积极拥抱这场变革。那么，究竟有哪些关键技术与新兴趋势在驱动这笔庞大的云基础设施投资？这场转型又在如何塑造全球企业的未来？

这两个问题的答案，在我最近参加 [KubeCon + CloudNativeCon North America 2023](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 并与 20 位云领域 C-level 高管交流时浮现出来。这些互动给了我一些关于来年云技术预测的有价值信息，也正是今天想分享的内容。

本文你将了解到：

- AI 如何影响云基础设施
- 2024 年值得关注的 8 大技术预测
- 未来五年云计算市场的细分格局将如何演变

开始吧！

## 云计算领域值得关注的 8 大趋势

对各行各业的企业——尤其是云计算行业——来说，接下来这一年既令人兴奋，也充满挑战与苛刻要求。在这个「字节级卓越」的时代，我们正站在一批令人眼花缭乱的创新面前，它们将重新定义我们与数字宝藏的交互方式以及对其算力的驾驭方式。在继续造势之前，先深入看看那些将构成云之未来的关键技术。

### 1. AI as a Service

AI 正在颠覆全球几乎每个行业的技术格局，而云将在让全球企业用上 AI 这件事上扮演关键角色。像 [ChatGPT](https://dzone.com/articles/unlocking-the-power-of-chatgpt-guide) 这样的生成式 AI 模型，在海量数据上训练与管理，需要可观的算力。多数组织没有足够资源自己完成这件事。因此，通过云平台提供的 AI-as-a-service 将在未来几年赋能这类组织用上这项变革性技术。

### 2. 混合云与多云策略

采用多云与混合策略的组织数量来年预计会增加。事实上，按 Gartner 近期的一项调研，[约 81% 的组织](https://www.gartner.com/en/conferences/apac/infrastructure-operations-cloud-india/featured-topics/cloud#:~:text=a%20Multicloud%20Strategy%3F-,Organizations%20are%20increasingly%20working%20with%20multiple%20cloud%20providers.,best%2Dof%2Dbreed%20solutions.)表示自己正在使用两家或更多云厂商。这带来了出色的灵活性与成本优势，但也给既有系统集成与数据治理增加了复杂度。随着组织寻求在安全性与灵活性之间取得平衡，混合云与多云作为下一代基础设施方案，预计在未来几年获得显著增长。

> 💡 **译注**：多云的真正成本不在「多买一家」，而在**控制面被切成几块**：身份与权限（IAM）模型不一致、网络互通要额外打通、可观测性数据格式各异、数据驻留（data residency）要求可能禁止跨云复制。因此多云往往不是战略选择，而是并购、业务单元自治或历史遗留的自然结果——先承认这一点，再决定哪些能力要统一（通常是指标与日志的采集层），哪些可以各自为政。

### 3. 边缘计算

尽管[边缘计算](https://dzone.com/articles/edge-computing-the-new-frontier-in-international-d)并不是一个相对新的概念，全球各地组织对它的采用却在加速。全球边缘计算[市场规模预计到 2028 年增长 1113 亿美元](https://www.marketsandmarkets.com/Market-Reports/edge-computing-market-133384090.html)，年复合增长率（CAGR）达 15.7%。云厂商向边缘转移，主要是为了回应 5G、物联网（IoT）设备与延迟敏感型应用等下一代技术的增长。边缘计算还让系统变得分布式，把数据与处理推向离用户更近的位置。这种思路显著降低延迟、减少带宽成本、改善连接性能。

### 4. 量子计算

[量子计算](https://dzone.com/articles/quantum-computing-unleashing-the-power-of-a-new-er)预计将因其运行复杂数据处理算法的能力而获得显著关注。它借助量子物理学的原理，提供大幅提升的数据处理能力，能在更短时间内处理海量数据。它以量子比特（qubit）形式存储数据，这是一种远为简洁的数据形式。此外，它也是成本效益较高的云计算趋势之一。

### 5. Serverless 计算

[Serverless 计算](https://dzone.com/articles/cloud-serverless-computing)预计将在 2023–2028 年间实现 [23.17% 的年复合增长率](https://www.mordorintelligence.com/industry-reports/serverless-computing-market)。这一新趋势促成了构建与运行软件应用和服务的新方式，而无需自行管理基础设施本身。它让用户可以编写与部署代码，而不必操心底层基础设施。这给开发者带来一系列好处：更快的上市时间、可扩展性，以及部署新服务时更低的开销。

### 6. 绿色计算

绿色计算（也称绿色 IT 或可持续 IT）的采用预计在未来几年显著增长。其驱动力是一种认知：全球温室气体排放中约 [1.8% 到 3.9%](https://www.acm.org/media-center/2021/october/tpc-tech-brief-climate-change)来自全球信息与通信技术（ICT）行业。绿色计算意味着在计算机、芯片及其他技术组件的整个生命周期中——从设计、制造到使用与废弃——贯彻环境友好实践。目标是尽可能减少对环境的负面影响，在整个链条上降低碳排放与能耗，包括制造商、数据中心与终端用户。此外，绿色计算还延伸到选用可持续来源的原材料、减少电子废弃物，以及通过使用可再生资源来推动可持续性。

### 7. 低代码/无代码云方案

用户必须编写大量代码、具备深厚技术知识才能构建应用、解决现实问题的日子已经过去了。如今，企业可以用低代码与无代码云方案来构建应用，并利用 AI 及其各个子领域。这些方案让网站、应用、服务等的开发无需任何技术专长即可完成。这不仅降低了构建方案所需的时间与成本，还加快了产品开发速度，同时把错误减到最少。像 Figma 与 Zoho 这样的工具，让用户无需计算基础设施或编码技能，就能设计并开发网站、应用与服务。

### 8. 对 Kubernetes 与 Docker 的关注度上升

在云计算的流变格局中，[Kubernetes](https://dzone.com/articles/a-complete-introduction-to-kubernetes-an-orchestra) 与 [Docker](https://dzone.com/articles/docker-commands-beginners-should-know) 作为活跃的技术脱颖而出。这些开源平台能够从一个中心位置高效管理服务与工作负载，让应用从统一来源无缝运行。它们的可扩展性与有效性使其在大规模部署中至关重要。随着对云服务的依赖不断增强，Kubernetes 与 Docker 在管理个人用户与组织的云部署方面扮演着关键角色。

## 结论

在与云行业 20 位 C-level 高管交流之后，我收集到了关于那些有望在未来几年重塑云格局的关键技术与趋势的洞察。文中强调的趋势预示了云计算市场一个令人振奋且具变革性的阶段，其目标是提升技术效率、成本效益，并让企业与终端用户都能更容易地获得技术能力。请继续关注我们云计算文章的下一期内容；期待很快与你再次交流。

---

## 总结

- **钱在往哪走**：2024 年云基础设施支出首次跨过 1 万亿美元门槛，说明「上云」已从选项变成默认基线，讨论重心转向「怎么上、上哪几家」。
- **真正影响架构的三条**：AI as a Service 把 GPU 与模型推理外包给云；混合/多云（81% 采用率）迫使组织面对控制面碎片化；边缘计算把处理推向用户侧以压延迟。
- **被热度放大的两条**：量子计算在 2024 年仍处早期，文章未给出任何落地案例；低代码/无代码解决的是长尾业务应用的交付速度，不替代核心系统。
- **两个结构性变量**：绿色计算受监管与 ESG 报告驱动，会实质影响数据中心选址与采购；Serverless 的 23.17% CAGR 反映的是运维责任转移，而非成本必然下降。
- **读法建议**：把文中的市场数字当作方向性锚点，而非精确预算依据——它们分别引自 IDC、Gartner、MarketsandMarkets、Mordor Intelligence 与 ACM，口径与统计范围各不相同。
- 一句话：2024 年的云不是「要不要上」，而是「在哪一层上」——基础设施、平台还是模型。
