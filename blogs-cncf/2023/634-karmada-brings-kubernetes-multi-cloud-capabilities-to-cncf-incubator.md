# Karmada 把 Kubernetes 的多云能力带进 CNCF 孵化阶段

> 原文标题：Karmada brings Kubernetes multi-cloud capabilities to CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2023/12/12/karmada-brings-kubernetes-multi-cloud-capabilities-to-cncf-incubator/
> 发布日期：2023-12-12

---

## 核心要点

- **CNCF TOC 投票通过，Karmada 从 Sandbox 晋升为孵化项目**，成为第 30 多个孵化项目之一。
- **Karmada 让应用无需改造即可跨多个 Kubernetes 集群与多云运行**，靠的是 Kubernetes 原生 API 加高级调度能力。
- **项目 2021 年由一汽、华为云、工商银行、浦发银行、趣头条、VIPKid、小红书等联合发起**，同年 9 月进入 CNCF Sandbox。
- **社区规模已到 540+ contributor、来自 60+ 组织、20+ 国家和地区**，7 名 maintainer、23 名 approver/reviewer，生产环境用户 23 家。
- **控制面由 5 个组件构成**：karmada-apiserver、karmada-scheduler、karmada-controller-manager、etcd、karmada-agent。
- **路线图聚焦多集群安全、更大规模、可观测性、应用分发与生态集成**五个方向。

## 导读

这是一则项目晋升公告，价值在于它顺带把 Karmada 的定位和架构讲清楚了一次。如果你正在纠结「多集群管理到底该由谁来做」——是各自集群的 Argo/Flux，还是中间加一层调度控制面——这篇文章给出的答案是后者：把 Kubernetes API 再抽象一层，让应用和 YAML 完全不用改。文中还列出了控制面的五个组件、社区里程碑数字，以及来自华为云、DaoCloud、Zendesk、携程、Shopee、网易等用户的实际使用场景。

---

CNCF [技术监督委员会（TOC）](https://www.cncf.io/people/technical-oversight-committee/)已投票通过，接纳 Karmada 为 CNCF 孵化项目。

[Karmada](https://karmada.io/) 是一个 Kubernetes 管理系统，让用户可以在多个 Kubernetes 集群和多个云之间运行云原生应用，而无需修改应用本身。通过与 Kubernetes 原生 API 集成并提供高级调度能力，Karmada 实现了开放的多集群、多云 Kubernetes。

Karmada 于 2021 年由多家组织联合发起，包括[一汽](http://www.faw.com/)、[华为云](https://www.huaweicloud.com/)、[工商银行](https://www.icbc.com.cn/en/column/1438058319784067131.html)、[浦发银行](https://eng.spdb.com.cn/)、[趣头条](https://ir.qutoutiao.net/)、[VIPKid](https://www.vipkid.com/en-us/) 和[小红书](https://www.xiaohongshu.com/)，并于同年 9 月被接纳为 CNCF Sandbox 项目。目前项目拥有来自 20 多个国家和地区、60 多个组织的 500 余名贡献者。共有 70 名项目成员，其中包括 7 名 maintainer 和 23 名来自 15 个组织的 approver 与 reviewer。此外还有 23 家[公开的采用者](https://karmada.io/adopters/)在生产环境中使用 Karmada，包括 DaoCloud、携程集团、Vivo 等。

> “Karmada 自诞生以来就获得了广泛关注与支持，如今正帮助越来越多的最终用户在多云环境中高效地管理 Kubernetes 集群和分布式应用，”Karmada 项目创始人兼 maintainer Kevin Wang 表示。“我们非常高兴 Karmada 达到了 CNCF 孵化阶段，并将继续致力于建设全球社区，让项目更加健壮。”

> “Karmada 填补了多云、多集群 Kubernetes 环境下调度与编排若干领域的空白，可以为分布式组织提供更好的性能和更低的成本，”负责 Karmada 晋升孵化的 TOC Sponsor Nikhita Raghunath 表示。“自加入 CNCF Sandbox 以来，项目团队不知疲倦地增加新特性与能力，并与更广泛的云原生生态建立集成。我们期待看到项目持续成长。”

**主要组件：**

- karmada-apiserver 在 Kubernetes 之外额外暴露 Karmada API。
- karmada-scheduler 负责把资源调度到集群。
- karmada-controller-manager 运行各类自定义控制器进程。
- etcd 用作 API 资源的后端存储。
- karmada-agent 通过从控制面同步配置，负责管理某一个特定集群。

{{< figure src="/images/posts/cncf/634-karmada-brings-kubernetes-multi-cloud-capabilities-to-cncf-incubator/01-control-plane.svg"
    caption="Karmada 控制面：karmada-apiserver 承载 Karmada API 与 etcd 存储，scheduler 负责选集群、controller-manager 负责下发，agent 则驻留在成员集群侧同步配置。" >}}

**重要里程碑：**

- 3,600+ GitHub Stars
- 3,500+ pull request
- 1,400+ issue
- 540+ 贡献者
- 60+ 个 release
- 20+ 生产用户

作为 CNCF 孵化项目，Karmada 会继续规划项目[路线图](https://github.com/karmada-io/karmada/blob/master/ROADMAP.md)，并积极增加新特性与功能，包括：

- 多集群安全：最小化控制面权限，降低控制面故障后对成员集群的影响范围（blast radius）。
- 更大规模落地：继续降低高并发下的访问延迟、资源消耗和对系统稳定性的影响。
- 多集群可观测性、监控与日志。
- 多集群应用分发：简化部署、插件安装与生命周期管理。
- 与云原生生态更深入的集成。

> 💡 **译注**：CNCF 的成熟度分 Sandbox → Incubating → Graduated 三级，晋升孵化并不等于功能冻结，而是 TOC 认可了项目的治理结构、贡献者多样性和采用规模，愿意为其背书。对使用方来说，真正的信号是「有人做过尽职调查」，而不是「接口从此不变」——Karmada 的 API 在孵化期仍可能演进，锁定版本前建议先看 ROADMAP。

作为 CNCF 托管的项目，Karmada 属于一个与其技术利益一致的中立基金会，同时也属于更大的 Linux 基金会，后者提供治理、市场支持与社区推广。Karmada 加入了其他 30 多个[孵化](https://www.cncf.io/projects/)项目。关于各成熟度级别的要求，请访问 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

**最终用户与合作伙伴的支持表态**

> “华为云致力于发展云原生技术、产业与生态，”华为云 CTO Bruno Zhang 表示。“Karmada 源于社区与华为云在多云管理领域的深厚积累，为企业提供了从单集群到分布式云架构的平滑演进方案。作为 Karmada 项目的发起方和主要贡献者之一，华为云将继续与 CNCF 及社区合作，释放云原生的普适价值。”

> “Karmada 为多云策略提供了无缝的基础设施，”DaoCloud 联合创始人兼首席架构师 Kai Yan 表示。“凭借中立、与厂商无关的设计，用户可以低成本地在多个云与混合云之间连接和切换。它为跨集群微服务编排、跨集群弹性伸缩、多云接入和容灾提供了便捷的方案。”

> “Karmada 让我们能够为 Zendesk 内部工程团队提供多集群架构，同时保持认证、配置下发和服务管理的单一入口，”Zendesk Compute 团队工程经理 Adam Minasian 表示。“我们很高兴在 Karmada 进入 CNCF 孵化阶段后继续与项目合作。”

> “无论是出于对厂商锁定的顾虑，还是业务快速扩张的需要，混合多云都已成为携程的现实选择，”携程集团容器与混合云团队总监 Honghui Yue 表示。“Karmada 凭借标准的 Kubernetes API 兼容性、关注点分离的原则以及活跃的社区，帮助我们构建了混合多云的控制面，降低了架构迁移的成本和异构环境管理的复杂度。同时，携程在旅游行业的成功复苏，也得益于用 Karmada 实现的故障隔离架构与多集群 HPA。”

> “Karmada 简化了多集群环境下的集群与应用交付及管理，实现跨集群的资源协调，从而提升应用的可用性与韧性。它保证了应用部署与更新的稳定、高效和可控，”Shopee 专家工程师 He Li 表示。

> “Karmada 作为一个开源的多云容器编排平台，为云原生中间件提供了灵活可靠的跨平台、跨地域、跨云资源管理能力，为中间件跨城市、跨数据中心的高可用打下基础，”网易高级软件工程师 Xiangyong Meng 表示。

---

## 总结

- **晋升意味着什么**：Karmada 进入孵化阶段后归入中立基金会治理，获得治理、市场与社区推广支持；对采用者而言，这通常是「可以评估用于生产」的信号，而非「API 已冻结」的承诺。
- **它解决的问题边界**：Karmada 面向的是「多集群、多云」这一层的调度与分发，不替代单个集群内的 Deployment、Service 等原语，应用 YAML 保持不变。
- **控制面的心智模型**：karmada-apiserver + etcd 是状态中心，scheduler 决定「落到哪个集群」，controller-manager 负责「真的落下去」，agent 负责成员集群侧的同步——排查问题时按这条链路逐段收敛。
- **被验证过的场景**：携程的故障隔离与多集群 HPA、DaoCloud 的跨云切换、Zendesk 的统一接入入口，说明它主要被用于容灾、弹性与避免厂商锁定，而不是单纯的「集群数量管理」。
- **路线图里的两个硬骨头**：控制面故障时的爆炸半径控制，以及高并发下的延迟与资源开销——这两点恰好也是多集群方案在生产环境最容易翻车的地方。
