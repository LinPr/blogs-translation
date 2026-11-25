# CNCF 长期成员 Mirantis 会籍升级至 Gold

> 原文标题：Longtime Cloud Native Computing Foundation Member Mirantis Upgrades Membership to Gold
> 原文链接：https://www.cncf.io/blog/2025/01/30/longtime-cloud-native-computing-foundation-member-mirantis-upgrades-membership-to-gold/
> 发布日期：2025-01-30

---

## 核心要点

- Mirantis 于 **2016 年**加入 CNCF，2025 年 1 月 30 日宣布将会籍升级至 **Gold**，同时把 KubeCon + CloudNativeCon Europe 的赞助也提升到 Gold 级。
- 官方给出的动因是「加倍押注 100% 纯开源业务」，而非产品线扩张。
- Mirantis 的产品全部基于或关联 Kubernetes，包括企业级产品 **MOSK**（Mirantis OpenStack on Kubernetes）与 **MKE**（Mirantis Kubernetes Engine）。
- 自研项目包括 **k0s**（CNCF 认证的轻量级 Kubernetes 发行版，面向 AI 推理等分布式边缘负载）与 **k0smotron**（Kubernetes 控制面软件），两者均已广泛采用。
- Mirantis 活跃参与并贡献 **50 多个**开源项目（由 Randy Bias 主管的 Open Source Program Office 统筹），近期还把 **Mirantis Secure Registry（MSR）** 迁到了 CNCF 项目 **Harbor** 之上。
- 文中预告 Mirantis 即将发布一个建立在现有 CNCF 生态项目之上的新开源项目。

## 导读

这是一则标准的会员升级新闻稿，信息密度不高，但对判断厂商在 CNCF 生态中的站位有参考价值。文中的关键信号有三层：Mirantis 把会籍与大会赞助同时提到 Gold 级，表明这是预算层面的长期承诺；技术路线上它把自己定义为「100% 纯开源」，即不靠专有闭源层变现；产品线上则从 OpenStack 时代一路收到 Kubernetes 与边缘发行版 k0s、控制面 k0smotron 上。文中还提到它把商业产品 MSR 换成基于 Harbor 实现，是「用 CNCF 项目替换自研组件」的一个具体案例。

---

*加倍押注开源，Mirantis 进一步投资云原生生态*

**加利福尼亚州旧金山，2025 年 1 月 30 日** —— 为云原生软件构建可持续生态的 Cloud Native Computing Foundation®（CNCF®）今日宣布，[Mirantis](https://www.mirantis.com/) 已将会籍升级至 Gold——该公司用开源软件帮助组织完全掌控其战略性基础设施。

Mirantis 帮助企业加速实现价值、简化现代工作负载在任意所需位置的规模化运营，方式是交付云原生开源软件，让组织对其战略性基础设施拥有完全控制权。该公司把智能自动化与云原生专业能力结合起来，用于管理和运维虚拟机、容器、Kubernetes 以及云环境。

> 💡 **译注**：CNCF 的会员分级（Platinum / Gold / Silver / End User 等）不只是荣誉头衔，会费按级别差异很大，且 Gold 及以上通常附带理事会席位与更高的市场曝光权重。厂商在这种新闻稿里强调「升级」而非「加入」，真正想传达的是长期投入的确定性——对下游用户来说，这通常意味着该产品的开源路线短期内不会被商业化策略反转。

「Mirantis 自 2016 年加入 CNCF 以来，一直深度投入 Kubernetes 与 CNCF 生态。在我们加倍押注成为 100% 纯开源业务的过程中，我们决心进一步投资这些生态，」Mirantis 开源战略与技术副总裁 Randy Bias 表示。「举例来说，我们交付了 100% 开源的 k0s——一个通过 CNCF 认证的 Kubernetes 轻量级发行版。我们很快还会宣布另一个新的开源项目，它建立在我们已有的 CNCF 生态项目之上，将有助于 Kubernetes 的成长与丰富。」

Mirantis 长期为 Kubernetes 项目做贡献，其每一款产品都基于或关联 Kubernetes，包括企业级产品 Mirantis OpenStack on Kubernetes（MOSK）与 Mirantis Kubernetes Engine（MKE）。Mirantis 最近还把 Mirantis Secure Registry（MSR）[迁移](https://www.mirantis.com/blog/mirantis-moves-to-cncf-harbor-for-mirantis-secure-registry/)到了 Harbor 之上。

作为开源的长期拥护者，Mirantis 积极参与并贡献了超过 [50 个开源项目](https://www.mirantis.com/open-source/)，这些工作由公司内部、Bias 领导的 Open Source Program Office 统筹推进。该公司还创建了多个被广泛采用的开源项目，例如 k0s——针对 AI 推理等分布式边缘工作负载优化的 Mirantis 认证 Kubernetes 发行版，以及 k0smotron——一款 Kubernetes 控制面软件。Mirantis 同时使用了大量 Graduated、Incubating 与 Sandbox 阶段的项目，包括 OpenTelemetry、Project Sveltos、KubeVirt、Rook、Calico、Prometheus 等。

> 💡 **译注**：k0s 与 k0smotron 的分工值得留意：k0s 把 Kubernetes 的各个组件打成一个二进制、去掉宿主机的强依赖，适合边缘节点；k0smotron 则把控制面本身当成 Kubernetes 的工作负载来跑（控制面即 Pod），于是「管理多个集群」退化成「管理一个集群里的若干工作负载」。这是边缘场景里降低运维半径的常见思路。

「从一开始，Mirantis 就看到了 Kubernetes 与 CNCF 的重要性，一直是云原生生态中有价值的贡献者，」CNCF CTO Chris Anizczyk 表示。「他们成为 Gold 会员的举动受到 CNCF 与社区的欢迎，我们期待该团队持续参与和支持。」

在 CNCF 即将于 4 月 1–4 日在伦敦举办的旗舰会议 [KubeCon + CloudNativeCon Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 上，Mirantis 已把赞助提升至 Gold 级，届时将展示其最新的开源创新成果。

**更多资源**

- [CNCF X](https://twitter.com/cloudnativefdn/)
- [CNCF 官网](https://cncf.io/)
- [了解 CNCF 会员制度](https://cncf.io/join)
- [了解 CNCF 最终用户社区](http://www.cncf.io/people/end-user-community.)

**关于 Cloud Native Computing Foundation**

云原生计算让组织能够在公有云、私有云和混合云中，用开源软件栈构建并运行可扩展的应用。Cloud Native Computing Foundation（CNCF）托管着全球技术基础设施的关键组件，包括 Kubernetes、Prometheus 和 Envoy。CNCF 汇聚了业界顶尖的开发者、最终用户与厂商，并举办全球最大的开源开发者会议。CNCF 由 800 多个会员支持，其中包括全球最大的云计算与软件公司，以及 200 多家创新初创企业；它是非营利组织 Linux Foundation 的一部分。更多信息请访问 [www.cncf.io](http://www.cncf.io)。

###

The Linux Foundation 已注册相关商标并使用商标。Linux Foundation 商标列表请见其商标使用页面。Linux 是 Linus Torvalds 的注册商标。

媒体联系人

Jessie Adams-Shore

The Linux Foundation

PR@CNCF.io

---

## 总结

- **这是一次预算层面的背书，不是产品发布**：会籍和大会赞助同时升到 Gold，说明 Mirantis 把 CNCF 生态当作长期渠道而非市场活动。
- **「100% 纯开源」是理解它产品策略的钥匙**：k0s、k0smotron 都是可自由分发的开源件，公司靠订阅与支持变现，而不是靠闭源功能锁。
- **MSR 迁到 Harbor 是标志性动作**：用 CNCF 项目替换自研的镜像仓库组件，既减少维护面，也向生态表明「我们不只是索取者」。
- **产品谱系的连续性值得注意**：从 OpenStack on Kubernetes（MOSK）到 MKE、到 k0s/k0smotron，主线始终是「把基础设施抽象成 Kubernetes 原语」。
- **对读者的实际价值有限**：文中没有版本号、性能数据或架构细节，唯一可跟进的线索是那个尚未公布的新开源项目。
- 一句话概括：一条会员升级公告，透露出的是「开源发行版 + 支持订阅」这条路在边缘场景仍然成立。
