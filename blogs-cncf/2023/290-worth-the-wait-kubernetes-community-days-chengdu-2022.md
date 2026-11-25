# 值得等待——Kubernetes Community Days 成都 2022 回顾

> 原文标题：Worth the wait – Kubernetes Community Days Chengdu 2022
> 原文链接：https://www.cncf.io/blog/2023/01/09/worth-the-wait-kubernetes-community-days-chengdu-2022/
> 发布日期：2023-01-09

---

## 核心要点

- 2022 年 11 月 18 日，由 CNCF、DaoCloud、华为云、四川天府银行、OPPO 共同发起的 KCD 成都 2022 举办，线上线下合计近 2000 人参与。
- Merbridge 用 eBPF 完全替代 iptables 做流量拦截，在 Kuma 网格上带来 12% 的网络延迟下降，下一步计划支持 Ambient Mesh（alpha）与双栈。
- OPPO 自 2017 年起实践云原生，2019 年下半年起半年内把中间件与数据库全部迁到 Kubernetes；当前云业务集群分布在全球十余个国家、数十个机房、数百个集群，涉及数十万物理节点、数百万容器。
- 四川天府银行 2014 年基于 Docker 小规模尝试，2019 年与 DaoCloud 合作启动容器云项目，基于 Kubernetes 构建融合微服务治理、DevOps 与安全的复合中台。
- CubeFS 在机器学习场景下，其缓存加速方案在不同情况下可把公有云 GPU 性能提升 80%–360%；已与 Kubernetes、Prometheus、Vitess、MySQL、Helm 等生态集成，并被京东、Shell、网易采用。
- Karmada 通过 Resource Interpreter Webhook 介入 ResourceTemplate → ResourceBinding → Work → Resource 各阶段，补齐了自定义资源（CRD）的完整分发能力。

## 导读

这是一篇社区活动回顾，但内容并不只是「顺利举办」：九场分享覆盖了 eBPF 加速服务网格、传统企业中间件与数据库上云、银行多活基础设施、边缘计算安全、Dapr 运行时、分布式存储与多云编排。这些主题基本勾勒出 2022 年底国内云原生落地的真实面貌——从互联网公司走向银行、运营商与传统制造业，从「能不能上 Kubernetes」转向「多集群、多活、异构怎么管」。文中给出的规模数字与项目路线图，比会议通稿更有参考价值。

---

11 月 18 日，由 CNCF、DaoCloud、华为云、四川天府银行、OPPO 共同发起的「Kubernetes Community Days 成都 2022」成功举办，聚集了终端用户、贡献者与技术专家，分享了关于云原生多行业实践、热门开源项目与社区贡献经验的丰富内容。活动吸引了近 2000 人线上观看与线下参与。参与者不只是云原生技术开发者与从业者，还有尚未毕业、积极在问答与圆桌讨论中发言的大学生。云原生的传播正变得越来越广泛而深入。让我们一起回顾讲师们的精彩内容。

## 01 开场致辞

### 云原生野史

活动开场，主持人 Paco Xu——Kubernetes 社区 Kubeadm reviewer、SIG-Node 成员，DaoCloud 架构师与开源团队负责人——向大家表示热烈欢迎。他也提到，受疫情影响 KCD 成都一再延期，但我们终于见面了。他送上祝愿，并深入探讨如何一起走上云原生之旅。

DaoCloud 研发副总裁 Peter Pan 受邀为活动做开场演讲。他幽默地说，为了给后面丰富的主题热身，他先带来一段云原生野史的介绍。

- **云荒野（Cloud Wild）**：云原生技术由来已久。早期有 LXC、微服务、分布式技术等在各自独立发展。这一时期可称为「云荒野」，意味着当时一切都在独自生长。
- **基于 Kubernetes 的云重生**：直到 Kubernetes 出现，它们被组装起来，云诞生的时代到来，云原生开始显露锋芒。Kubernetes 的出现给操作系统带来了新的定义。例如，传统操作系统最重要的人机接口，在云原生时代演化为应用接口，因为此时的第一公民已经变成应用及其产生的数据。
- **云蔓生（Cloud Overgrown）**：随后，开源的爆发带来了大量局部最优解的选择与组合挑战。接着进入云集群的时代（小字：云生存）。
- **云原生（Cloud Native）**：然而企业用户需要的是全局最优解，可以理解为覆盖多云编排、信创异构、应用交付、可观测性、云边协同、微服务治理、应用商店与数据服务等能力的最大公约数。因此，找到数字世界的全局最优解、真正迎来云原生时代，是所有云原生从业者孜孜以求的目标。

## 02 热门开源项目

### Merbridge

在寻找数字世界全局最优解的旅程中，从微观视角看有哪些热门技术？第一位分享的讲师是来自 DaoCloud 的 Kebe Liu，**Istio Steering Committee 成员**，近年来专注于云原生与 Istio、eBPF 等领域，也是 Merbridge 的发起人。Merbridge 源自社区讨论：很多人希望有一个项目能基于 eBPF 为服务网格提供加速能力。Merbridge 实现了这一点，只需一行命令就能启用 eBPF 加速的服务网格。Merbridge 的目标是聚焦服务网格加速领域。

通过用 eBPF 完全替代 iptables 实现应用加速，且不修改任何与服务网格相关的代码，用起来很轻。Kebe 与我们分享了 Merbridge 如何用 eBPF 做流量拦截，以及如何解决四元组冲突问题，并介绍了 Merbridge 目前已实现的七项能力：可在服务网格场景中用 eBPF 完全替代 iptables；网络加速；无侵入、无需改动；支持 Istio、Linkerd、Kuma 等主流 Service Mesh；完整支持 Istio 与 Kuma 的全部能力，包括流量过滤规则等；为 Kuma 网格带来 12% 的网络延迟下降；支持 Ambient Mesh 模式（alpha），不惧任何 CNI 影响。

后续计划包括实现对 Ambient Mesh（alpha）的支持、适配更低版本的 eBPF 要求（规划中）、节点间加速与双栈支持。最后，他演示了如何用 Merbridge 实现加速以及相应场景下的加速效果，并邀请开发者加入社区安装试用、参与讨论与贡献。

来源：Kebe Liu（DaoCloud）幻灯片分享

### 资源：

- 网站**：**<https://merbridge.io/zh/>
- 项目链接**：**<https://github.com/merbridge/merbridge>
- Slack：[join.slack.com/t/merbridge/shared\_invite/zt-11uc3z0w7-DMyv42eQ6s5YUxO5mZ5hwQ](https://join.slack.com/t/merbridge/shared_invite/zt-11uc3z0w7-DMyv42eQ6s5YUxO5mZ5hwQ)

## 03 云原生中的中间件

### OPPO 的中间件与数据库实践

接着，两位来自 OPPO 的讲师分享了「云原生时代 OPPO 的中间件与数据库实践」。OPPO 从 2017 年开始实践云原生技术。由于云原生技术专业门槛较高，进展缓慢，直到 2019 年下半年更多专业人员加入后才加速。仅用半年时间，OPPO 的中间件、数据库等业务就全部迁移到 Kubernetes。目前 OPPO 云业务使用的 Kubernetes 集群分布在全球十余个国家、数十个机房、数百个集群，涉及数十万物理节点与数百万容器。

为了更好地适配业务需求与运维管理，OPPO 自研了一套集群管理模型，并在 Kubernetes 上做了大量定制开发。会上，OPPO 高级工程师 Yin Tongqiang 分享了许多 Kubernetes 定制的技术原理与中间件云原生的成果。随后，OPPO 高级工程师 Chen Wenyu 分享了 OPPO 在数据库云原生化方面的探索实践。他在分享中提到，OPPO 的数据库云原生研究从去年开始，已成功支撑近万套集群、数十万容器节点、近亿级 QPS 与数十 PB 级存储。同时，他还详细介绍了基于云原生数据库、面向关系型数据库自研的 OPPO 分布式计算引擎，以及适配 OPPO 业务需求的审计功能。

来源：Yin Tongqiang 与 Chen Wenyu（OPPO）幻灯片分享

## 04 探索多集群多活基础设施

### 银行实践

来自四川天府银行科技运维部的部门经理 Ma Li 分享了四川天府银行「基于云原生容器平台——探索多区域、多集群、多活基础设施」的内容。她介绍，早在 2014 年四川天府银行就关注新兴领域，基于 Docker 开展了小规模尝试。2019 年他们与 DaoCloud 达成合作，启动容器云项目，构建了基于 Kubernetes、融合微服务治理、DevOps 与安全的复合中台体系。由此形成新的 IT 架构平台，为企业互联网金融业务的快速发展护航，助力敏捷转型、降本增效，并建立起业务连续性提升体系。云原生技术的引入不仅带来技术架构的更新，也带来了组织架构与业务架构的变化。她提到，微服务治理与 DevOps 的引入提升了协作效率，形成「开发运维一体化体系」，持续推动业务向敏捷转型，大幅提升应用版本迭代速度与上线效率，快速响应市场变化。随后，Ma Li 还介绍了基于云的信创工作——把多个平台之间松耦合的关系云原生化，同时兼顾底层设备运维的便利性与上层应用的稳定性及多活形态。最后，Ma Li 还分享了两个具体技术案例，介绍四川天府银行在多中心应用调度与容器持久化存储建设方面的探索与实践。

来源：Ma Li（四川天府银行）幻灯片分享

## 05 为云原生边缘计算场景的安全落地保驾护航

### 聚焦安全

安全是永恒的话题，无论对产品还是开源项目，安全都极其重要。在边缘计算场景中，由于网络环境与设备的复杂多样，安全要求更为严苛。因此，完整的安全威胁建模与安全防护分析是保障项目安全的基础。作为 KubeEdge 的核心开发者，来自华为云的边缘计算技术专家 Guohui Lin 带来了「助力云原生边缘计算场景安全落地」的分享。他介绍了边缘计算的形态、定义与关键挑战，指出在边缘计算场景中，云原生具备四项核心优势：解耦软件开发以提升灵活性与可维护性、支持多云以避免厂商锁定、避免侵入式定制、提升工作效率与资源利用率。于是，首个云原生边缘计算开源项目 KubeEdge 应运而生。接着，他介绍了 KubeEdge 的架构、核心概念、云边端协同管理等功能。KubeEdge 的使用场景进一步面向更大规模的边缘，安全也一直是社区持续关注与投入的部分。他介绍，KubeEdge 是首个完成 CNCF SLSA 评估的亚洲项目，也是首个完成 CNCF fuzzing 测试计划的项目，建立了完整的漏洞管理机制，并针对内部与外部攻击以及供应链安全建立了威胁模型。最后，他分享了 KubeEdge 在卫星计算、工业互联、高速交通与汽车云边协同等方面的应用案例。

来源：Guohui Lin（KubeEdge）幻灯片分享

## 06 分布式应用运行时介绍与实践

深信服 Go 工程师 Yang Dingrui 与微软高级技术顾问 Zhu Yongguang 携手分享了「分布式应用运行时介绍与实践」。Distributed Application Runtime（Dapr）是一个可移植、事件驱动、用于构建跨云与边缘分布式应用的运行时。Dapr 的目标是提供最佳实践的构建块、可扩展可插拔的组件，以及一致、可移植、开放的 API，可适配任何语言或框架，同时采纳流行标准并支持任何云与边缘，保持由社区驱动的中立性，帮助企业开发者更高效地开发分布式应用。Yang Dingrui 介绍了 Dapr 的微服务构建块、对任何语言/框架/云或边缘基础设施的兼容与适配，以及服务调用、状态管理、可观测性与分布式追踪等功能特性。随后，Zhu Yongguang 结合实际案例介绍了 Dapr 在自托管 Docker 模式与 Kubernetes 上的使用。他指出，在基于 Dapr 做微服务的过程中，大家常用同步调用，但除此之外异步调用同样关键。

来源：Yang Dingrui（深信服）与 Zhu Yongguang（微软）幻灯片分享

## 07 CubeFS 在机器学习平台上的应用

随着云原生应用在企业中的逐步深入，云架构的环境已被彻底改变。越来越多企业把核心业务应用迁移到云原生容器环境。面对这些应用产生的海量数据，作为容器环境核心基础设施之一的分布式存储面临前所未有的挑战。OPPO 资深后端工程师 He Chi 以「云原生存储 CubeFS 在机器学习平台的技术实践」为主题，介绍了 OPPO 于 2019 年开源的面向大规模容器平台的分布式文件系统 CubeFS。CubeFS 具备多租户与灵活的权限管理，支持数据与元数据扩展、纠删码、多级缓存，可针对大/小文件优化存储，并适配 POSIX、HDFS、S3 等多种文件系统接口。He Chi 介绍了 CubeFS 的架构、功能模块与适用场景，并以机器学习应用场景为案例，分享了 CubeFS 的缓存加速方案——在不同情况下可把公有云 GPU 性能提升 80%–360%。在生态建设方面，CubeFS 已与 Kubernetes、Prometheus、Vitess、MySQL、Helm 等项目完成生态集成，并被京东、Shell、网易应用于相关业务场景。

来源：He Chi（OPPO）分享

### 资源：

- 项目地址：<https://github.com/cubeFS/cubefs>

## 08 Karmada Resource Interpreter Webhook 解析

作为开源多云编排项目，Karmada 已被越来越多企业应用于多云与混合云场景。青云资深软件工程师 Xinzhao Xu 以「Karmada Resource Interpreter Webhook 解析」为题，分享了 Karmada 在可扩展性方面提出的新特性——资源解释器（resource interpreter）。借助资源解释器，Karmada 现在可以深度支持自定义资源的分发。Xinzhao Xu 以「创建一个 nginx 应用」为例，指出当面对类似 deployment 的 CRD 功能、需要进行副本数调度时，Karmada 无法正确修改其副本数。因此 Karmada 引入 Resource Interpreter Webhook，通过介入从 ResourceTemplate 到 ResourceBinding 到 Work 再到 Resource 的各阶段，实现完整的自定义资源分发能力。随后，他介绍了 Resource Interpreter Webhook 的结构，以及 InterpretReplica hook、ReviseReplica hook、Retain hook、AggregateStatus hook 等，并号召对 Karmada 感兴趣的开发者加入社区讨论、使用与贡献。

来源：Xinzhao Xu（OPPO）幻灯片分享

### 资源：

- 项目**：**<https://github.com/karmada-io/karmada>
- Slack**：**<https://slack.cncf.io/#karmada>

## 09 圆桌讨论

### 云原生时代的挑战

来自 DaoCloud、华为、OPPO 与深信服的五位讲师围绕「云原生给你和你的领域带来了什么挑战」进行了圆桌讨论，并回答了参会者提问。非常感谢所有讲师的精彩分享。参会者表示收获良多，期待下次再见。

– 结束 –

演讲视频可在此查看：<https://space.bilibili.com/1274679632/channel/seriesdetail?sid=2818322>。

> 💡 **译注**：为什么 KCD 这类区域性社区活动值得看？因为官方大会（KubeCon）讲的往往是「行业最前沿在试什么」，而 KCD 讲的是「本地企业已经跑通了什么」。这篇里的数字——OPPO 数百个集群、四川天府银行的多活改造、CubeFS 在 GPU 场景 80%–360% 的加速——都来自真实生产规模，比厂商白皮书更能反映 2022 年底国内云原生落地的水位：容器化已经不是问题，多集群调度、异构信创、边缘与存储才是。

---

## 总结

- **活动规模与构成**：2022 年 11 月 18 日，CNCF、DaoCloud、华为云、四川天府银行、OPPO 联合发起，近 2000 人线上+线下参与，受众已从工程师扩展到在校学生。
- **服务网格的 eBPF 路线在收敛**：Merbridge 用 eBPF 完全替代 iptables、零代码改动，在 Kuma 上实测 12% 延迟下降，路线图指向 Ambient Mesh——这与当时 Istio 侧向 ambient 模式的转向是同一趋势。
- **传统行业的规模化样本**：OPPO 半年完成中间件与数据库全量上 K8s，当前数百集群、数十万节点；四川天府银行从 Docker 试验走到基于 K8s 的复合中台，说明金融行业的顾虑点已从「要不要上」转向「多活与信创怎么落」。
- **边缘与安全绑定**：KubeEdge 强调 SLSA 评估、fuzzing 测试计划与漏洞管理机制——边缘场景的网络与设备复杂度决定了安全必须是项目级能力，而不是附加项。
- **多云编排的最后一公里在 CRD**：Karmada 的 Resource Interpreter Webhook 解决的是「自定义资源怎么被正确分发与改副本」这类细节问题，这正是多云从 demo 走向生产时必然撞上的墙。
- **一句话**：这场迟到的成都 KCD，记录的是国内云原生从「互联网公司尝鲜」转向「银行、制造、运营商规模化落地」的那一年。
