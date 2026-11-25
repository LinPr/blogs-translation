# RBC Capital Markets 在 Kubernetes 上的应用部署精简之路：与 FluxCD 同行

> 原文标题：Streamlining application deployment on Kubernetes at RBC Capital Markets: A journey with FluxCD
> 原文链接：https://www.cncf.io/blog/2025/05/22/streamlining-application-deployment-on-kubernetes-at-rbc-capital-markets-a-journey-with-fluxcd/
> 发布日期：2025-05-22

---

## 核心要点

- RBC Capital Markets 把平台层与租户应用层拆成**两组独立的 OCI 仓库**，FluxCD 分别监视并调和，平台与业务互不阻塞。
- 该文所述 GitOps 的「单一事实来源」不是 Git 仓库而是 **OCI 仓库**，回滚方式因此变成「回退到上一个 OCI 版本」。
- 多租户隔离靠 namespace + RBAC：每个租户一个专属 namespace，FluxCD 施加 RBAC 策略，租户只能改自己名下的资源。
- 部署流水线分四段：平台部署、租户应用部署、多租户隔离、持续交付流水线。
- 收益被归纳为四点：上市更快、可靠性更高、协作更强、治理更好（Git/OCI 作为审计轨迹）。
- 三个真实坑：仓库随租户增长变得臃肿、敏感信息需要外部密钥管理（如 HashiCorp Vault）、租户的 GitOps/Kubernetes 认知需要长期投入培训。

## 导读

这是 RBC 云原生系列的第二篇，第一篇讲整体云演进，这一篇下沉到 Capital Markets 的具体做法：如何用 FluxCD 在一个多租户 Kubernetes 平台上同时管理平台层与各交易台、风控、股票应用团队自己的应用。文章的价值不在概念，而在它把「平台层仓库」和「租户仓库」明确分开，并给出了随之而来的隔离、审计与回滚设计。文中也少见地写了失败面——仓库膨胀、密钥管理、租户上手成本。适合正在设计内部多租户 GitOps 平台的团队对照参考。

---

正如我们在本系列[第一篇博客](https://www.cncf.io/blog/2025/02/18/royal-bank-of-canadas-cloud-evolution/)中所了解的，RBC 在云旅程中采取了整体性的方法，在整个企业范围内推动技术落地。在今天的文章中，我们将分享 Capital Markets 是如何把 Kubernetes 与 FluxCD 集成进我们的技术栈的。

在快节奏的资本市场世界里，敏捷性、可靠性与可扩展性至关重要。在 RBC Capital Markets，我们持续演进技术栈以满足客户需求。这一演进的关键使能因素之一，是我们采用 Kubernetes 来部署应用。本文会带你走过我们在 Kubernetes 上部署应用的旅程，尤其聚焦于我们如何利用 **FluxCD** 把平台与用户应用作为租户来管理。

### 资本市场为什么需要 Kubernetes

资本市场运行在高度动态的环境中，毫秒之差就可能决定结果。我们的应用需要高可用、可扩展、并能从故障中恢复。凭借自身能力，Kubernetes 已成为大规模管理容器化应用的行业标准。它让我们能够：

- **按市场需求动态伸缩应用**。
- **通过自愈能力确保高可用**。
- **零停机地无缝发布更新**。
- **优化整个基础设施的资源利用率**。

然而，大规模管理 Kubernetes——尤其是在我们这样的多租户环境中——有它自己的一套挑战。这正是 **FluxCD** 发挥作用的地方。

### 认识 FluxCD：面向 Kubernetes 的 GitOps

FluxCD 是一个 GitOps 工具，帮助我们自动化 Kubernetes 上应用的部署与管理。它遵循**声明式基础设施即代码**的原则：应用与基础设施的期望状态定义在 Open Container Initiative（OCI）仓库中。FluxCD 持续监视这些仓库，确保集群的实际状态与期望状态一致。它让我们能够：

- **跨多个环境自动化部署**。
- **以 OCI 作为单一事实来源强制一致性**。
- **通过回退到上一个 OCI 版本简化回滚**。
- **在保持严格治理的同时为租户提供自助服务**。

> 💡 **译注**：这里把事实来源放在 OCI 仓库而不是 Git 仓库，是一个值得注意的选择。Flux 的 `OCIRepository` 源可以直接拉取打包成 OCI artifact 的配置（`flux push artifact`），好处是配置与制品共用同一套仓库、签名与保留策略，消费端也不需要 Git 凭据；代价是「谁改了什么」的审计要回到构建流水线去看，而不是 `git log`。这也解释了文中为什么把「Git 和 OCI 作为审计轨迹」并列，而不是只说 Git。

### 我们的部署架构

我们横跨多个团队运作（例如交易台、风险管理团队、股票应用团队），每个团队都在我们的 Kubernetes 平台上部署并管理自己的应用。以下是我们用 FluxCD 构建的部署流水线结构。

#### 1. 平台部署

平台层包含运行应用所需的全部共享服务与基础设施组件，具体包括：

- 用于路由流量的 **Ingress controller**。
- **监控与日志**工具，如 Prometheus、Loki 和 Grafana。
- **证书管理**与网络配置。
- 用于租户专属配置的**自定义资源定义（CRD）**。

我们用一组专用的 OCI 仓库来定义平台的期望状态。FluxCD 监视这些仓库，并把任何变更自动应用到 Kubernetes 集群。这确保平台始终是最新的，并在所有环境中保持一致。

#### 2. 租户应用部署

每个租户都有自己的 OCI 仓库，在其中定义自己应用的期望状态。这些仓库包含：

- **Kubernetes manifest**（Deployment、Service、ConfigMap 等）。
- 用于打包应用的 **Helm chart**。
- **环境专属配置**（例如 dev、qa、production）。

FluxCD 被配置为监视这些租户仓库，并把应用部署到 Kubernetes 集群中各自对应的 namespace。这让租户能够独立管理自己的应用，同时遵守平台的治理策略。

{{< figure src="/images/posts/cncf/1217-streamlining-application-deployment-on-kubernetes-at-rbc-capital-markets-a-journey-with-fluxcd/01-deploy-topology.svg"
    caption="平台层与租户层各自持有 OCI 仓库，FluxCD 分别调和后写入平台 namespace 与各租户 namespace，RBAC 把租户的写入范围限制在自身 namespace 内。" >}}

#### 3. 多租户隔离

为确保租户之间的隔离，我们使用 Kubernetes namespace 与基于角色的访问控制（RBAC）。每个租户被分配一个专属 namespace，在其中部署并管理自己的应用。FluxCD 施加 RBAC 策略，确保租户只能修改自己 namespace 内的资源。

#### 4. 持续交付流水线

FluxCD 与我们的 CI/CD（持续集成／持续部署）流水线无缝集成。当租户把变更推送到自己的仓库时，FluxCD 会自动获取这些变更并部署到相应环境。这让我们以最少的人工介入实现持续交付。

{{< figure src="/images/posts/cncf/1217-streamlining-application-deployment-on-kubernetes-at-rbc-capital-markets-a-journey-with-fluxcd/02-cd-loop.svg"
    caption="一次变更的生命周期：租户提交 → CI 构建并推送 OCI artifact → FluxCD 检测新版本并调和 → 集群到达期望状态，失败时回退到上一个 OCI 版本。" >}}

### 在 RBC Capital Markets 使用 FluxCD 的收益

我们在部署流程中看到的改进包括：

- **更快的上市时间**：自动化部署缩短了推出新功能与更新的时间。
- **更高的可靠性**：GitOps 确保部署一致且可复现，降低了出错风险。
- **更强的协作**：租户可以独立管理自己的应用，平台团队则专注维护底层基础设施。
- **更好的治理**：Git 与 OCI 充当审计轨迹，让我们能够追踪变更并强制执行合规。

### 挑战与经验教训

尽管 FluxCD 很适合我们的用例，我们一路上也遇到了一些挑战：

- **管理大型仓库**：随着租户与应用数量增长，管理庞大的 Git 仓库会变得笨重。我们的应对方式是把仓库拆成更小、更易管理的部分。
- **敏感信息**：管理敏感信息需要谨慎考虑。我们集成了 FluxCD 与 HashiCorp Vault 等外部管理工具，以改进敏感信息的处理方式。
- **租户上手**：向租户普及 GitOps 实践与 Kubernetes 概念是一项持续的工作。我们投入了培训与文档，帮助租户尽快跟上。

> 💡 **译注**：「仓库拆分」和「密钥外置」这两条其实是同一个约束的两面。Flux 的调和是拉取式的，集群需要能读到源、也需要能解出密文；一旦把密钥也放进 OCI artifact，任何能拉该仓库的人就拿到了明文。所以生产实践通常是：仓库里只放 `EncryptedSecret` 或外部密钥的引用（如 External Secrets Operator 指向 Vault），解密发生在集群内，而集群侧的凭据由平台团队统一轮换。这也让「租户自助」与「平台治理」的边界变得可审计。

### 展望未来

随着我们继续扩展 Kubernetes 平台，我们正在探索改进部署流程的新方式。我们重点关注的方向包括：

- **进阶 GitOps 模式**：实施金丝雀部署、蓝绿部署以及其他进阶部署策略。
- **策略执行**：使用 Open Policy Agent（OPA）等工具在租户之间强制策略。
- **可观测性**：增强监控与告警能力，为应用健康状况提供更好的可见性。

在高度竞争的环境中，我们将继续创新，也期待看到这些技术如何演进。

---

## 总结

- **架构核心是「两层仓库」**：平台层一组 OCI 仓库、每个租户各自一组，FluxCD 分别调和。这避免了租户变更触发平台重建，也让平台升级不被业务发布卡住。
- **隔离靠 Kubernetes 原生能力**：namespace + RBAC，FluxCD 只负责施加策略。这意味着隔离强度取决于 RBAC 设计是否正确，而不是 Flux 本身。
- **OCI 代替 Git 做源有三重后果**：回滚变成切换版本号、审计要到构建流水线追、消费端不需要 Git 凭据；如果团队强依赖 `git log` 追溯，需要额外补齐。
- **三个坑都可预期**：仓库随租户数量线性膨胀要提前拆分；密钥必须外部化（Vault + 集群内解密）；租户培训是长期成本，不是一次性项目。
- **下一步方向与之呼应**：金丝雀／蓝绿需要更细的调和粒度，OPA 用于把治理从 RBAC 提升到策略层，可观测性则让「平台是否真的在正常工作」变得可见。
