# k0s 的 2025：社区成长、治理推进与 Kubernetes 创新的一年

> 原文标题：k0s in 2025: A year of community growth, governance, and Kubernetes innovation
> 原文链接：https://www.cncf.io/blog/2026/01/26/k0s-in-2025-a-year-of-community-growth-governance-and-kubernetes-innovation/
> 发布日期：2026-01-26
> 原文作者：Prithvi Raj（CNCF Ambassador）

---

## 核心要点

- k0s 在 2025 年共发布 **39 个稳定版本**，当前支持 Kubernetes 1.34，而 1.31 与 1.30 已进入 EOL。
- 2025 年初 k0s 被接纳为 **CNCF Sandbox** 项目，随后正式提交了 [CNCF 孵化申请](https://github.com/cncf/toc/issues/1962)（toc issue #1962）。
- 内置的控制平面负载均衡器支持 **IPVS 与用户态两种后端**，简化 HA 部署；新增 `--kubelet-root-dir` 参数可覆盖默认的 kubelet 数据目录。
- **nftables 支持在 v1.33 GA**，在多数现代 Linux 发行版上取代 iptables 成为默认；Windows worker 支持在 v1.34 进入 Alpha。
- 2026 年路线图：目标 **2 月发布 v1.35**，重点是控制平面体验、运维可观测性与基础兼容性，并跟进 containerd 2.x。
- 待办清单里还有 RISC-V 构建支持与声明式 etcd 成员管理——前者尚无官方二进制，后者已可用于 GitOps 式的 etcd 扩缩容。

## 导读

这是一篇开源项目的年度复盘，作者是 CNCF Ambassador，文章结构很朴素：发了多少版、加了什么能力、进了什么基金会阶段、社区怎么长、明年做什么。对读者真正有用的是中间那张「能力清单」——内置控制平面 LB、`--kubelet-root-dir`、nftables GA、声明式 etcd 成员管理、基于 OCI registry 的扩展、Windows 与 RISC-V 支持。这些能力拼起来回答了同一个问题：单二进制发行版能不能撑住边缘、异构节点和 GitOps 这三类场景。如果你在选轻量级 Kubernetes 发行版，2026 年 2 月的 v1.35 与 containerd 2.x 兼容性是两个值得等的观察点。

---

站在 2026 年的起点，值得回顾 2025 年 [**k0s**](https://k0sproject.io/) 作为项目、作为社区所取得的进展。过去一年带来了令人兴奋的进步、采用率的提升和更强的社区参与。

[k0s](https://github.com/k0sproject/k0s) 是一个开源的单二进制 Kubernetes 发行版，设计目标是轻量、易于部署且高度灵活。项目旨在降低搭建与管理 Kubernetes 集群的复杂度。

这份 2025 年回顾梳理 k0s 去年的关键里程碑，并勾勒出带我们走进 2026 年的那股势头。

### 主要特性与版本发布

去年，k0s 项目持续交付聚焦于**稳定性、可扩展性（extensibility）与多环境运维**的增强。

关键改进包括：

- **稳定版本**

k0s 项目全年共发布 39 个稳定版本。现在已支持 Kubernetes 1.34；而 Kubernetes 1.31 与 1.30 已进入生命周期终止（EOL）。

- **运维与环境的灵活性**针对边缘场景增强了特性，在资源受限环境中提升资源效率与韧性。安装、升级与自动化的易用性改进降低了采用门槛，同时让不同工作负载可以采用更灵活的部署形态。
- **安全与治理聚焦**k0s 社区在安全加固、策略互操作性和可观测性集成上做了投入，以支持最终用户。

### k0s 近期与即将到来的亮点

- **动态控制平面负载均衡器**内置的控制平面负载均衡器现在简化了 HA 部署。它同时支持 IPVS 与用户态后端，以适应不同环境。
- **`--kubelet-root-dir` 参数**用户可以覆盖 kubelet 的默认数据路径（`/var/lib/kubelet`），改善与非标准或受限环境的兼容性。
- **nftables 支持（v1.33 GA）**基于 nftables 的现代防火墙支持已稳定，在多数现代 Linux 发行版上取代 iptables 成为默认。
- **声明式 etcd 成员管理**支持以 GitOps 风格配置 etcd 集群成员关系——扩缩容与恢复流程更安全。
- **基于 OCI registry 的扩展**支持从符合 OCI 规范的 registry 部署 Helm chart 及其他扩展，统一了分发与更新方式。
- **Windows 节点支持（v1.34 Alpha）**Windows worker 的早期支持已可用，具备基础功能，也为社区留出了贡献空间。
- **RISC-V 架构支持**k0s 可以为 RISC-V 平台构建。虽然尚未正式发布二进制，但基础已经就位，只待基础设施测试。

这些增强帮助 k0s 在**多样化的基础设施上交付生产级性能**，同时保留了定义这个项目的简洁性。

> 💡 **译注**：这些能力为什么值得逐条看？因为它们对应的都是「单二进制发行版」长期被质疑的短板。内置控制平面 LB 让 HA 不再依赖外部 VIP 或 keepalived；`--kubelet-root-dir` 解决的是边缘设备上根分区只读或空间紧张、kubelet 数据必须挪到别处的问题；nftables GA 是跟着发行版走的——新版 Debian、Ubuntu、RHEL 系已把 nftables 作为默认后端，继续依赖 iptables 迟早会撞上兼容断层；而声明式 etcd 成员管理把「扩一个控制平面节点」从手工 `etcdctl member add` 变成一次 Git 提交，这才是 GitOps 能覆盖控制平面的前提。换句话说，这一串不是功能堆叠，而是把「轻量」和「能上生产」这两件原本冲突的事往一起拉。

### k0s 加入 CNCF Sandbox

2025 年初，k0s 达成一个重要里程碑：被 CNCF Sandbox 项目接纳。

加入这个计划让 k0s 能够通过更广泛的社区参与和反馈来加速开发，实现更深的互操作性与创新。

加入 CNCF Sandbox 强调了这个项目对开放治理与社区驱动创新的承诺，也为与其他 CNCF 计划更紧密的协作打开了门。

### k0s 的 CNCF 孵化申请

k0s 已正式提交 [**CNCF 孵化申请**](https://github.com/cncf/toc/issues/1962)，这是迈向更广泛社区治理与 CNCF 生态对齐的关键一步。这一动作反映了项目的成熟度、不断增长的采用率，以及对开放协作的承诺，也邀请更多贡献和更紧密的集成。

### 社区成长与采用

任何开源项目的核心都是它的社区。2025 年，k0s 社区出现了显著成长：

- **采用扩大与贡献者增长**

各行业的组织开始把 k0s 作为 Kubernetes 运维的基础层，从初创公司到大型企业。代码、文档、工具和测试方面的贡献加速，结果是更多维护者和贡献者参与到项目的塑造中。

- **稳定的社区会议**k0s 项目维持着定期的[社区会议](https://zoom-lfx.platform.linuxfoundation.org/meetings/k0s?view=month)，为讨论、更新和路线图对齐提供透明空间。
- **社区活跃度上升**贡献者参与度持续攀升。更多开发者加入讨论、提交 PR、报告 issue，并协作开发功能。
- **社区驱动的公开路线图**k0s 的路线图**由社区输入塑造**。功能需求、issue 优先级排序与规划越来越多地由社区主导，确保开发与真实用户需求保持一致。

### 活动与社区运营

社区参与是今年的一个亮点：

- k0s 在云原生会议、meetup 和社区讨论中都有突出出现。
- 本地 meetup、培训课程和线上活动降低了入门门槛，把从业者聚在一起应对共同的挑战。

成为 Sandbox 项目之后，k0s 参加了 KubeCon India 与 KubeCon North America，带来项目 lightning talk、contribfest 环节和 k0s 展台。

### 展望：2026 年有什么在等待

随着 k0s 继续演进为一个现代 Kubernetes 发行版，今年将在稳定性与灵活性两方面带来**重大创新**。以下是路线图上的内容：

#### k0s v1.35 发布（目标：2026 年 2 月）

即将到来的 v1.35 版本聚焦于改善控制平面体验、运维可观测性与基础兼容性。

**与上游对齐**

k0s 与上游 Kubernetes 版本保持紧密对齐。随着 Kubernetes 引入新的 API、容器运行时和网络栈变更，k0s 确保及时的支持与测试，以实现无缝采用。

### 更深入的社区协作

团队计划在 2026 年与社区更紧密地合作，尤其是在功能、发布规划、测试和支持新环境方面。

**支持 containerd 2.x**

随着 containerd 2.x 即将到来，k0s 将确保兼容性与平滑的迁移路径。这对长期运行时稳定性和生态互操作性至关重要。

### 增强的运维能力

若干关键运维改进正在开发中：

- **etcd 管理增强**：更健壮的生命周期控制与更好的恢复流程。
- **控制平面节点优雅终止**：减少计划内节点关机或扩缩容事件期间的干扰。

### 透明的路线图

GitHub 上的[公开路线图](https://github.com/orgs/k0sproject/projects/4/views/2)帮助用户和贡献者与优先级、里程碑和开放讨论保持一致。这是让 k0s 更社区驱动、更可预测的关键一环。

### 感谢与邀请

我们对前方的一切感到兴奋，并邀请你在 2026 年继续贡献、协作、与 k0s 一起构建。

**为来年一个更强、更有活力的生态干杯。**

### k0s 社区

k0s 社区讨论将在 Kubernetes Slack Workspace 上进行。加入 [#k0s-users](https://kubernetes.slack.com/archives/C0809EA06QZ) 与 [#k0s-dev](https://kubernetes.slack.com/archives/C07VAPJUECS) 频道，提出问题、分享用户故事、与维护者讨论你的贡献。

如需邀请，请填写[邀请表单](https://forms.gle/sKwq26McSusRDyoE9)。你也可以查看社区 office hours 的[会议记录](https://docs.google.com/document/d/1K7kc4nARFsM60RpzWF7xREF9FHySDuWSu9_6dstkLlg/edit?usp=sharing)。

---

## 总结

- **39 个稳定版本、一年内跟到 1.34**，说明 k0s 的发布工程已经跟上上游节奏。选型时真正该核对的是「你的目标 K8s 版本是否还在支持矩阵里」——文中明确 1.30/1.31 已 EOL，仍在这两个版本上的集群需要规划升级。
- **nftables GA 是隐藏的升级提醒**：它已替换 iptables 成为默认后端，意味着依赖 iptables 规则的既有网络策略、审计脚本或三方 CNI 插件需要在升级前实测，而不是升级后排查。
- **声明式 etcd 成员管理改变了运维模型**：控制平面扩缩容从「登录节点跑 `etcdctl`」变成「改配置再 apply」，这既是可复现性的提升，也意味着误操作的 blast radius 变大——权限与审批必须跟着收紧。
- **Sandbox 到孵化申请，是治理成熟而不是功能成熟**：两者不是同一件事。提交申请意味着项目愿意接受中立的治理结构、采用 CNCF 的行为准则与安全流程，对准备长期依赖它的企业来说，这比多一个功能更重要。
- **RISC-V 与 Windows 还处在「有基础、无承诺」阶段**：可以构建、可以跑基础功能，但没有官方二进制或严格支持。若要用于生产，应把它当作自行承担风险的试验，而不是可依赖的能力。
