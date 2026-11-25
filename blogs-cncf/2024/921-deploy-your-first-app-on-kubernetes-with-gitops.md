# 用 GitOps 在 Kubernetes 上部署你的第一个应用

> 原文标题：Deploy your first app on Kubernetes with GitOps
> 原文链接：https://www.cncf.io/blog/2024/09/09/deploy-your-first-app-on-kubernetes-with-gitops/
> 发布日期：2024-09-09

---

## 核心要点

- ArgoCD 的核心机制只有一个动作：持续比对 Git 里声明的期望状态与集群里的实际状态，不一致就同步回去。
- 安装只需四条命令：加 Helm 仓库、`helm repo update`、建 `argocd` 命名空间、`helm install argocd argo/argo-cd`。
- 首次登录用内置 admin 账号，初始密码从 `argocd-initial-admin-secret` 里 base64 解码取出，取完应立即改掉。
- 一个 Application 对象的七个字段（名字、project、同步策略、仓库 URL、路径、集群、命名空间）就定义了「把哪个目录部署到哪个集群」。
- 仓库里直接放 Helm chart 也行，因此 ArgoCD 与 Helm、Kustomize、Jsonnet 是叠加关系而非替代关系；`guestbook` 示例可以一条流程走完。
- 一旦开启自动同步，Git 提交就是发布动作本身——回滚也退化成一次 revert 提交。

## 导读

这篇入门文回答的是「ArgoCD 是什么、为什么值得用、怎么在半小时内跑起来」。作者先列出 GitOps 的七项能力，再展开十项收益（多集群、RBAC、SSO、审计、回滚、同步策略等），最后用官方 Helm chart 装一套 ArgoCD 并部署 `guestbook` 示例应用。它适合已经把应用跑在 Kubernetes 上、但发布还靠 `kubectl apply` + CI 脚本手工触发的人。读完后你会拥有一条可以从 Git 提交一路追到集群状态的链路，以及在出问题时把它撤回原样的能力。

---

## 引言

在云原生技术不断演进的格局中，管理 Kubernetes 集群里的部署变得越来越复杂。ArgoCD 应运而生，它用 GitOps 方法论简化并自动化了部署过程。本文会深入介绍 ArgoCD，探讨它的特性、收益，以及如何上手。

## ArgoCD 是什么？

*来源：Argo readme 文档*

ArgoCD 是一个开源、声明式的 Kubernetes GitOps 持续交付工具。它通过监控 Git 仓库，把 Git 中定义的期望状态与集群中的实际状态同步，从而自动化应用程序向 Kubernetes 集群的部署。

下图是它唯一的核心动作：

{{< figure src="/images/posts/cncf/921-deploy-your-first-app-on-kubernetes-with-gitops/01-sync-loop.svg"
    caption="ArgoCD 同步闭环：Git 仓库定义期望状态，ArgoCD 持续比对差异并驱动集群收敛；开启自动同步后，漂移会被自动纠正。" >}}

### ArgoCD 的关键特性：

1. **GitOps 工作流**：ArgoCD 遵循 GitOps 原则，Git 仓库就是定义应用期望状态的唯一事实来源。
2. **自动同步**：它持续监控你的 Git 仓库，并把变更自动应用到 Kubernetes 集群。
3. **多集群管理**：ArgoCD 可以从单一界面管理跨多个 Kubernetes 集群的应用。
4. **基于角色的访问控制（RBAC）**：它提供细粒度的访问控制，用于管理应用与集群。
5. **Web UI 与 CLI**：ArgoCD 同时提供易用的 Web 界面和强大的命令行界面来管理部署。
6. **SSO 集成**：它支持与多种单点登录（SSO）提供方集成，以增强安全性。
7. **审计轨迹**：ArgoCD 保留所有变更与部署的详细历史，便于审计。

## 为什么用 ArgoCD？

在管理 Kubernetes 部署方面，ArgoCD 有几项显著优势：

1. **GitOps 工作流**
   ArgoCD 实现了 GitOps 方法论，把 Git 仓库作为声明式基础设施与应用的唯一事实来源。这一做法确保整个系统架构可版本化、可追溯、可复现。
2. **自动同步**
   ArgoCD 持续监控配置好的 Git 仓库，并自动把 Kubernetes 集群更新为仓库中定义的期望状态。这种自动化减少了部署过程中的手工干预与潜在的人为错误。
3. **多集群管理**
   借助 ArgoCD，你可以从单一界面管理跨多个 Kubernetes 集群的应用。这种集中式控制简化了拥有复杂分布式基础设施的组织的运维。
4. **增强的安全性**
   ArgoCD 提供了一系列健壮的安全能力，包括：
   - 基于角色的访问控制（RBAC），实现细粒度权限
   - 单点登录（SSO）集成，实现集中式认证
   - 审计轨迹，完整记录所有操作与变更
5. **Kubernetes 原生架构**
   ArgoCD 专为 Kubernetes 构建，充分利用了 Kubernetes 原生控制器与 CRD（自定义资源定义）。这种深度集成保证了最佳性能以及与 Kubernetes 生态的兼容性。
6. **声明式的应用定义**
   ArgoCD 支持多种配置管理工具，包括 Kustomize、Helm 和 Jsonnet。这种灵活性让团队可以声明式地定义应用，促进一致性并减少配置漂移。
7. **可视化与监控**
   ArgoCD 的 Web UI 提供对应用部署的实时可见性，包括：
   - 应用及其各组件的健康状态
   - Git 仓库与集群状态之间的同步状态
   - 详细的部署历史与回滚能力
8. **可扩展性**
   ArgoCD 的架构在设计上可以高效扩展，既支持小项目，也支持拥有多集群、多应用的大型企业环境。
9. **回滚与灾难恢复**
   ArgoCD 保留完整的应用部署历史，出问题时可以快速回滚到之前已知可用的状态。这一能力显著降低停机时间，提升整体系统可靠性。
10. **可定制的同步策略**
    ArgoCD 允许通过可定制的同步策略微调同步行为。这些策略可以自动清理（prune）资源、实现应用自愈，以及受控地把变更传播到各个环境。

借助这些特性，ArgoCD 简化了 Kubernetes 部署，增强了开发与运维团队之间的协作，并为在云原生环境中实施持续交付提供了扎实的基础。

> 💡 **译注**：第 9、10 条其实是同一个机制的两面。ArgoCD 之所以能「回滚」，不是因为它备份了集群，而是因为 Git 里有历史版本——它只要把集群同步到某个旧提交即可。同理，「自愈」也不是集群自己修好，而是 ArgoCD 在下一次比对时发现实际状态偏离了 Git，又把差异抹掉。理解了这点，就会明白：Git 里放的东西如果不完整（比如用 `kubectl edit` 改过的东西），ArgoCD 也救不回来。

## 上手 ArgoCD

现在我们已经理解了 ArgoCD 是什么、为什么有用，接下来走一遍用 ArgoCD Helm chart 安装并部署应用的过程。

### 前置条件

开始之前，请确保你具备：

- 一个 [Kubernetes](http://kubernetes.io/) 集群
- 已安装 [Helm](http://helm.0/)
- kubectl 已配置好，可以与你的集群通信

### 第 1 步：安装 ArgoCD

我们用官方的 ArgoCD Helm chart 在 Kubernetes 集群中安装 ArgoCD。

1. 添加 ArgoCD 的 Helm 仓库：
   `helm repo add argo https://argoproj.github.io/argo-helm`
2. 更新 Helm 仓库：
   `helm repo update`
3. 为 ArgoCD 创建命名空间：
   `kubectl create namespace argocd`
4. 用 Helm 安装 ArgoCD：
   `helm install argocd argo/argo-cd --namespace argocd`

### 第 2 步：访问 ArgoCD UI

ArgoCD 装好后，就可以访问它的 Web 界面：

1. 对 ArgoCD server 的 Service 做端口转发：
   `kubectl port-forward svc/argocd-server -n argocd 8080:443`
2. 打开浏览器，访问 `https://localhost:8080`
3. 用默认的 admin 凭据登录：
   - 用户名：admin
   - 密码：（用下面的命令获取）`kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d`

> 💡 **译注**：这一步是整套流程里最容易被忽略的安全隐患。`argocd-initial-admin-secret` 是明文可解码的，而且默认权限很高；生产环境应当在首次登录后立刻改密码、启用 SSO 或对接 OIDC，然后把这个 Secret 删掉。另外 `port-forward` 只适合本地验证，不要把 8080 直接暴露到公网。

### 第 3 步：用 ArgoCD 部署一个应用

ArgoCD 已经就绪，我们来部署一个示例应用：

1. 在 ArgoCD UI 中点击「New App」

2. 填写应用详情：
   - Application Name：`sample-app`
   - Project：`default`
   - Sync Policy：`Automatic`
   - Repository URL：<https://github.com/argoproj/argocd-example-apps.git>
   - Path：`guestbook`
   - Cluster：[https://kubernetes.default.svc](https://kubernetes.default.svc/)（集群内）
   - Namespace：`default`
3. 点击「Create」完成部署

ArgoCD 现在会把该应用从 Git 仓库同步到你的 Kubernetes 集群。你可以在 ArgoCD UI 里观察部署进度。

## 结语

ArgoCD 借助 GitOps 原则简化了 Kubernetes 部署。它提供了一整套强大的工具，用于跨多集群管理应用、保证一致性，并改善团队成员之间的协作。按照本指南给出的步骤，你就可以开始用 ArgoCD 精简 Kubernetes 部署，拥抱 GitOps 工作流。

随着你对 ArgoCD 越来越熟悉，可以进一步探索它的高级特性，例如自定义健康检查、资源钩子（resource hooks），以及与 CI/CD 管道的集成。凭借健壮的生态与活跃的社区，ArgoCD 完全有条件成为你 Kubernetes 部署策略中的必备工具。

---

## 总结

- **ArgoCD 做的事很小但很关键**：只做「比对 Git 与集群、然后把集群拉齐」这一件事，其余能力（多集群、RBAC、审计、回滚、UI）都是围绕这个动作长出来的。
- **安装路径最短是 Helm**：`argo/argo-cd` chart 一条 `helm install` 就能起；验证阶段用 `port-forward` 加初始密码登录即可，但这一步必须在生产前替换掉。
- **一个 Application 就是七行配置**：仓库地址 + 路径 + 目标集群 + 命名空间 + 同步策略，构成了「部署什么、部署到哪、怎么部署」的完整声明。
- **它与 Helm 不冲突**：chart 放在 Git 里也行，ArgoCD 负责「把它应用到集群」，Helm 负责「把它渲染成 YAML」，两者职责分层。
- **最大的坑在 Git 之外**：任何绕过 Git 的手工变更（`kubectl edit`、临时 `patch`）都会变成 ArgoCD 眼中的漂移，要么被抹掉，要么以无法追溯的方式存在。
- 一句话概括：换上 GitOps 之后，发布动作从「跑一条命令」变成「提交一次 Git」，回滚也随之退化成 `revert`——这才是它真正的价值。
