# KubeCon + CloudNativeCon Europe 2025：第三天主题演讲回顾

> 原文标题：KubeCon + CloudNativeCon Europe 2025: Day Three Keynote Recap
> 原文链接：https://www.cncf.io/blog/2025/04/07/kubecon-cloudnativecon-europe-2025-day-three-keynote-recap/
> 发布日期：2025-04-07

---

## 核心要点

- Google 与 Bytedance 提出「LLM 感知的负载均衡」两条原则：为每个 LLM 请求建模**成本**，并持续采集后端指标构建**实时性能快照**；他们判断 2025 年将是「生产规模化」的一年。
- 电信圆桌（Ericsson、Vodafone、Orange、Swisscom）的结论是行业需要**文化转变**，让电信厂商采用云原生工具链，口号是「我们今天修掉的每件事，都是明天少欠的技术债」。
- Sonatype 与 Kusari 梳理了欧盟 **CRA**（Cyber Resilience Act，网络韧性法案）对含数字要素产品的合规要求。
- CNCF TOC 启动 **TAG reboot**，目标是把 TAG 扩展到能支撑下一个十年的规模；TOC 识别出的空白领域是多集群管理、成本管理与可持续性、以及基础设施置备与密钥管理工具。
- CERN 的 Ricardo Rocha 与 Apple 的 Katie Gamanji 代表 TOC 发言；EPFL 的 Carolina Lindqvist 介绍了 **SKA** 望远镜项目——3 个站点、12 个成员国、每年 **600 PB** 数据。

## 导读

这是 KubeCon + CloudNativeCon Europe 2025 最后一天主题演讲的速记。当天的话题跨度很大：从 LLM 推理服务的调度效率，到电信行业怎么接纳云原生工具链，再到欧盟法规合规、CNCF 治理结构的自我调整，最后落在天文学这种极端数据规模的科研负载上。五段演讲各自给了一个明确结论，而不是产品发布。如果你只想抓一条主线，那就是：云原生的下一阶段不是「能不能跑在 Kubernetes 上」，而是「怎么让 AI、电信、科研这些重负载在 Kubernetes 上跑得有效率、跑得合规」。

---

KubeCon + CloudNativeCon Europe 2025 的最后一天再次迎来晴朗明媚的天气，参会者络绎不绝地涌入会场，了解 LLM、5G 与 6G 等前沿话题的最新进展。以下是主题演讲的要点速览。

Google 杰出工程师 Clayton Coleman 与 Bytedance 软件工程师 Jiaxin Shan 带来了 **《Kubernetes 中的 LLM 感知负载均衡：效率的新时代》**。他们的结论是：负载均衡器是关键所在，而借助两条基本原则，GenAI 服务中的大量工作都可以被自动化掉——第一，为每个到来的 LLM 请求建模其成本，并判断把它发给某个后端会如何影响其他请求的延迟；第二，通过持续采集指标，为每个后端的性能建立实时快照，从而捕捉硬件、并发度与客户端可见延迟之间的复杂关系。他们的预测是：2025 年将是生产规模化之年。

> 💡 **译注**：为什么 LLM 的负载均衡不能沿用传统做法？普通 HTTP 请求的成本可以用「连接数 × 平均响应时间」近似，而一个 LLM 请求的成本取决于**输入长度（prefill）**和**输出长度（decode）**，后者在请求开始时并不知道。同样的 QPS，短问答和长文生成对 GPU 的占用可能相差一个数量级。所以在这里「无状态轮询」会失效，必须按请求成本加权、并按后端实时状态修正——这也是为什么两位演讲者强调要持续采集指标而不是一次性配置权重。

由 Ericsson 软件工程的 Faseela K、Vodafone 的 Tom Kivlin、Orange 的 Philippe Ensarguet 与 Swisscom 的 Joel Studler 组成的电信专家圆桌，讨论了 **《电信行业的云原生演进：5G、6G 以及更远的未来》**。他们的结论是：这个行业需要一次文化转变，技术公司需要采用云原生工具链，才能把生产力的提升做到最大。「我们今天修掉的每件事，都是明天少欠的技术债。」

Sonatype 的 OSPO 负责人 Eddie Knight 与 Kusari 的 CTO Michael Lieberman 探讨了 **《拨开迷雾：厘清云原生领域的 CRA 合规》**。他们的演讲解释了《网络韧性法案》（Cyber Resilience Act）——这是欧盟的一项立法，旨在保护消费者与企业免受含数字要素产品带来的网络安全威胁。

CERN 的计算工程师 Ricardo Rocha 与 Apple 的高级现场工程师 Katie Gamanji 代表 CNCF 技术监督委员会（TOC）介绍了 **《云原生贝克街 221B》**。在诸多工作之中，TOC 已经启动了 TAG reboot 计划，目标是扩大 TAG 的规模，让社区为云原生的下一个十年做好准备。TOC 还识别出了几个他们认为将塑造生态未来趋势的空白领域，包括多集群管理、成本管理与可持续性，以及围绕基础设施置备与密钥管理的工具链。

EPFL 的系统专家 Carolina Lindqvist 分享了 **《光速科学：面向天文工作负载的云原生基础设施》**。平方公里阵列射电望远镜（Square Kilometre Array）有三个站点——南非的一台望远镜、澳大利亚的一台望远镜，以及位于英国的总部——拥有 12 个成员国，每年产生 **600 PB** 数据！这个项目的科学目标非常多样。

想更多地体验 KubeCon + CloudNativeCon Europe 2025 第三天？[看视频！](https://www.linkedin.com/posts/cloud-native-computing-foundation_kubecon-cloudnativecon-activity-7313952932893188096-gvBL?)

---

## 总结

- **AI 推理的瓶颈在调度而非算力**：LLM 请求的成本差异极大，把「请求成本建模」和「后端实时性能快照」两件事做进负载均衡器，是提升 GPU 利用率与降低尾延迟的抓手。
- **电信行业卡在组织与文化**：5G/6G 的网络功能要云原生化，技术选型只是第一步，流程、技能与责任划分的调整才是主要成本。
- **合规正在成为工程需求**：CRA 把安全义务写进法规，意味着 SBOM、漏洞响应流程、组件溯源这些事要从「最佳实践」升级为「交付物」。
- **CNCF 治理在主动扩容**：TAG reboot 与多集群管理、成本/可持续性、基础设施置备与密钥管理这几个空白领域的提出，反映的是生态重心从「单个集群怎么跑」转向「大规模集群群怎么管」。
- **科研是云原生的极端压测场**：SKA 每年 600 PB 的数据量，把存储分层、数据本地性、跨站点调度的边界条件一次性摆在台面上。

一句话概括：第三天的关键词是「效率」——AI 要推理效率，电信要组织效率，科研要数据吞吐效率，而 CNCF 要治理效率。
