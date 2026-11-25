# 什么是 Flux CD？

> 原文标题：What is Flux CD?
> 原文链接：https://www.cncf.io/blog/2023/09/15/what-is-flux-cd/
> 发布日期：2023-09-15

---

## 核心要点

- Flux CD 由 Weaveworks 于 2016 年启动，现为 CNCF 毕业项目；2023 年 7 月 Flux v2 宣布 GA，标记为 GA 的 API 承诺向后兼容。
- 它由 GitOps Toolkit 的一组可组合控制器构成：source、kustomize、helm、notification、image-reflector 与 image-automation。
- 每个控制器只负责一件事——source 统一获取制品，其余控制器分别做渲染、Helm release 管理、事件通知、镜像发现与回写。
- 安装只需 `flux check --pre` 加一条 `flux bootstrap github`，bootstrap 会把控制器以 manifest 形式推到 Git 再装回集群，实现自举。
- Flux 本身只是 GitOps 流水线里的「对账代理」，完整链路还需要容器平台、Git 托管、镜像仓库与构建服务器四块。
- 生态侧已有 VS Code 扩展、Terraform Controller、Flamingo、AKS/Azure Arc 与 EKS Anywhere 等集成。

## 导读

这篇文章回答的是一个看似简单的问题：Flux CD 到底是什么。答案分三层——它是 GitOps 的持续交付工具，是一组各管一段的控制器，也是一条完整流水线里的对账代理。文章从 GA 状态讲起，逐条列出能力（自动化部署、渐进式交付、pull 模式、工具兼容性），再拆解 GitOps Toolkit 的五个控制器，最后把 Flux 放回「容器平台 + Git 仓库 + 镜像仓库 + 构建服务器」的完整上下文里，并梳理了它的生态扩展。适合把它当作选型前的入门速览。

---

## 概述

[Flux CD](http://www.fluxcd.io/) 由 Weaveworks 于 2016 年开发，是一款用于简化和自动化应用部署的 GitOps 持续交付工具。它起步时只是一个小型内部项目，如今已是 [CNCF 毕业项目](https://www.cncf.io/announcements/2022/11/30/flux-graduates-from-cncf-incubator/)，拥有规模庞大且活跃的贡献者与用户社区。

2023 年 7 月，[项目宣布](https://fluxcd.io/blog/2023/07/flux-ga) Flux CD v2 正式可用（Generally Available，GA）。这一里程碑意味着被标记为 GA 的 API 现在已足够稳定可靠，可用于生产环境。用户可以放心使用这些 API，因为它们提供向后兼容保证，现有实现会像以前一样无缝工作。Flux 包含多个 API，但并非所有 API 目前都已达到 GA 状态。使用 Flux CD 的组织很多，包括 [GitLab](https://about.gitlab.com/blog/2023/02/08/why-did-we-choose-to-integrate-fluxcd-with-gitlab/)、Orange、Ring Central、MediaMarktSaturn 以及[许多其他组织](https://fluxcd.io/adopters/)。

本文将概述 Flux CD：它是什么、能做什么、如何上手。我们还会讨论 Flux CD 生态——其中包含若干可用于扩展 Flux CD 能力的其他工具与服务。

## 什么是 Flux CD？

Flux CD 是一款开源的持续交付与 GitOps 工具，旨在简化并自动化 Kubernetes 上应用与基础设施的部署及生命周期管理。借助 Flux CD，开发者和运维人员可以用声明式的方式，把应用与配置的期望状态定义为存放在 Git 仓库中的代码。

Flux CD 持续监听仓库的变更，并自动把更新应用到 Kubernetes 集群，确保实际状态与期望状态一致。通过采用 GitOps 思路，Flux CD 让团队获得可靠且可审计的部署流程，同时促进跨环境的协作与可追溯性。凭借灵活的架构与完备的功能集，Flux CD 已成为在 Kubernetes 环境中落地 GitOps 工作流、实现无缝应用交付的有力工具，广受欢迎。

### Flux CD 的特性与能力

Flux CD 发挥 GitOps 原则的效力来高效管理 Kubernetes 资源，确保应用部署顺畅、配置管理稳健。以下是 Flux CD 的一些显著特性：

- **自动化部署**：Flux CD 通过持续监听 Git 仓库变更并自动把更新应用到集群，实现应用部署自动化。这消除了人工干预、减少了人为错误，并保证部署的一致性。
- **GitOps 工作流**：遵循 GitOps 思路，Flux CD 允许开发者在 Git 中定义期望状态与配置变更。这促进了版本控制、协作与可审计性，简化了变更管理与追踪。
- **渐进式交付**：借助 Flagger，Flux CD 让团队可以实施金丝雀发布、蓝绿发布、A/B 测试等渐进式交付策略。这使得生产环境中的应用更新安全可控，把风险降到最低。
- **设计即安全**：Flux CD 在构建时就考虑了安全性，采用基于拉取（pull-based）的操作方式、最小权限原则，并与安全工具无缝集成。这些特性有助于维持安全的部署流水线并保护敏感资源。
- **兼容各类常用工具**：Flux CD 可与大量流行的 Kubernetes 工具无缝集成，包括 Kustomize、Helm、GitHub、GitLab、Harbor、自定义 webhook，以及 OPA、Kyverno 等策略驱动的校验。这种灵活性让团队可以使用自己偏好的工具，并轻松把 Flux CD 融入既有工作流。

Flux CD 通过自动化部署、保证配置一致、支持渐进式交付、优先考虑安全，以及与多种 Kubernetes 工具兼容，帮助团队建立稳健且可扩展的 CD 工作流。

## Flux CD 是如何工作的？

Flux CD 是一个为 Kubernetes 集群配置管理提供 GitOps 能力的工具。在 GitOps 流水线中，集群的期望状态存放在 Git 仓库里，Flux CD 负责确保集群的实际状态与仓库中定义的期望状态一致。

下面是对 Flux CD 工作方式的简化说明：

- **Flux CD**：Flux CD 以 agent 的形式运行在 Kubernetes 集群中，持续监听 Git 仓库和集群两侧的变更。

- **Git 仓库**：集群的期望状态（包括配置与资源）存放在 Git 仓库中。Flux 可以读取托管在 GitHub、GitLab 等平台上的 Git 仓库。
- **Flux Kustomizations**：Flux 使用 Kustomization，即 Git 仓库某个特定目录下的 YAML 文件。这些 Kustomization 定义了三个关键部分：

- **自动同步**：当 Git 仓库发生变更（例如新的 commit，或 Kustomization 的更新）时，Flux 会检测到变化并自动同步集群，使其匹配新的期望状态。
- **部署与发布自动化**：Flux CD 负责部署与发布自动化。它自动完成容器、Service、Deployment、网络策略等在 Kubernetes 上的编排与发布。它是连接代码、服务与运行中集群的「粘合剂」。

> 💡 **译注**：为什么这里强调「持续对账」而不是「一次部署」？两者对故障的处理方式完全不同。传统推式部署失败后，需要有人再跑一次流水线；而对账模式里，控制器每轮循环都会重新计算「Git 期望」与「集群实际」的差异，只要差异存在就会重试收敛——这意味着一个手工 `kubectl edit` 造成的漂移，会在下一轮对账时被无声地改回去。理解这一点很关键：使用 Flux 之后，集群里所有手工变更都只是「暂时生效」，Git 才是唯一事实来源。

总体而言，Flux CD 借助受版本控制的 Git 仓库来简化 Kubernetes 集群配置的管理，保证一致性，并实现高效的部署与发布自动化。

下图示意 Flux CD 的对账环：

{{< figure src="/images/posts/cncf/526-what-is-flux-cd/01-reconcile-loop.svg"
    caption="Flux 的控制器从 Git 仓库获取期望状态，渲染成清单后同步到集群，再持续比对差异并纠正偏移。" >}}

**延伸阅读：**

- [What is GitOps?](https://www.weave.works/technologies/gitops/)
- [GitOps – Operations by Pull Request](https://www.weave.works/blog/gitops-operations-by-pull-request)
- [The GitOps Pipeline – Part 2](https://www.weave.works/blog/the-gitops-pipeline)

## 如何安装 Flux CD？

安装 Flux CD 是一个快速简单的过程。首先，你需要安装 flux CLI。装好 CLI 之后，运行几条简单命令就能为 staging 与 production 集群搭好一套 GitOps 工作流，整个过程只需几分钟。

安装 Flux CD CLI：

1- 用 Homebrew 安装 CLI：

```
brew install fluxcd/tap/flux
```

2- 导出你的 GitHub personal access token 与用户名：

```
export GITHUB_TOKEN=<your-token>  
export GITHUB_USER=<your-username>
```

3- 运行下面的命令，检查运行 Flux 所需的各项是否齐备：

```
flux check --pre
```

输出类似于：

```
► checking prerequisites  
✔ kubernetes 1.27.3 >=1.24.0  
✔ prerequisites checks passed
```

4 – 在你的集群中安装 Flux

运行 bootstrap 命令：

```
flux bootstrap github \  
--owner=$GITHUB_USER \  
--repository=fleet-infra \  
--branch=main \  
--path=./clusters/my-cluster \  
--personal
```

输出类似于：

```
► connecting to github.com  
✔ repository created  
✔ repository cloned  
✚ generating manifests  
✔ components manifests pushed  
► installing components in flux-system namespace  
deployment "source-controller" successfully rolled out  
deployment "kustomize-controller" successfully rolled out  
deployment "helm-controller" successfully rolled out  
deployment "notification-controller" successfully rolled out  
✔ install completed  
► configuring deploy key  
✔ deploy key configured  
► generating sync manifests  
✔ sync manifests pushed  
► applying sync manifests  
◎ waiting for cluster sync  
✔ bootstrap finished
```

更详细的逐步操作说明，请访问 [Flux CD 的入门页面](https://fluxcd.io/flux/get-started/)。

## FluxCD：GitOps Toolkit 的各个组件

Flux CD 由 GitOps Toolkit 组件构成：这是一组可组合的 API 与专门工具，用于在 Kubernetes 之上构建持续交付平台。

这套 toolkit 可用于扩展 Flux CD 的功能，也可用于构建持续交付系统。

GitOps Toolkit 组件包括：

1. **Source controller**：它提供制品获取的统一接口。Source Controller 让各类 Git 仓库与你的 Kubernetes 集群无缝集成。它持续监听仓库变更（例如新的 commit 或清单更新），并自动把这些变更同步到集群。
2. **Kustomize Controller**：借助流行的配置管理工具 Kustomize，Kustomize Controller 让集群管理员可以在不修改原始源文件的前提下，为不同环境定制 Kubernetes 清单。这使得跨多环境的部署变得顺畅且自动化，简化了复杂配置的管理过程。
3. **Helm Controller**：该控制器用于以声明式方式、通过 Kubernetes 清单管理 Helm chart 的发布。它支持直接基于 Git 仓库完成 Helm release 的安装、升级与删除。
4. **Notification Controller**：该控制器为通知集成提供支持，让团队可以实时收到部署与配置状态的告警和更新。无论是通过 Slack 还是邮件这类常用沟通平台，Notification Controller 都会让团队了解任何变更、错误或成功的部署，从而快速响应潜在问题、保障运行顺畅。
5. **Image Reflector 与 Automation Controller**：这两个控制器协同工作，让 Git 仓库与最新容器镜像保持同步。image-reflector-controller 扫描镜像仓库并创建反映镜像元数据的 Kubernetes 资源；image automation controller 则根据扫描到的最新镜像，更新 Git 仓库中的 YAML 文件。

下图示意 GitOps Toolkit 里各控制器的分工：

{{< figure src="/images/posts/cncf/526-what-is-flux-cd/02-toolkit-components.svg"
    caption="source-controller 统一获取 Git / Helm / OCI 制品，其余控制器分别负责渲染应用、管理 Helm release、回写镜像版本与对外发通知。" >}}

## 用 Flux CD 搭建 GitOps 流水线需要什么

Flux CD 支持 GitOps 部署，并提供了在 Kubernetes 上管理部署的方式。它把容器在 Kubernetes 上的编排与发布自动化（原文此句在此处截断）。那么，它如何嵌入 GitOps 流水线？搭建一条 GitOps 流水线究竟需要哪些东西？我们来逐一看看。

### 容器平台

一个用于管理「承载你应用的容器」的声明式系统。Kubernetes 就是这样一个例子。但当我们说「例子」时，意思是它其实是唯一的选择。Kubernetes 如今已无处不在，而它的生态，正如我们将看到的，极其庞大。

### 代码仓库（Git 管理）

任何软件开发生命周期的核心都是使用在线 Git 托管平台，以便围绕这些云端托管的仓库简化团队协作。Git 仓库管理变更、保存版本历史，并且天生适合处理复杂的分支结构。最流行的 Git 工具包括 GitHub 与 GitLab，但市面上还有更多选择。

### 容器镜像仓库

容器仓库的作用是存储应用的整体信息、文件与组件，形式是容器镜像。这些容器镜像充当模板，支撑应用的快速开发与扩展。这方面的例子有 Docker Hub、Amazon ECR 和 Quay.io。

### Flux CD：对账（GitOps）代理

对账代理（即 Flux CD）是这样一种软件：它确保运行在 Kubernetes 上的应用与 Git 仓库中的描述一致。它充当 Git 与 Kubernetes 之间的桥梁，观察生产环境中正在发生什么，并持续与 Git 中「应该发生什么」的描述做比较。

如果出现不一致，对账代理可以触发各种修复序列。这些序列可能包括自动修复，或者向平台团队发出告警。目标是恢复生产环境中的应用与 Git 中的描述之间的平衡。

这可以说是 GitOps 流水线中最重要的部分。Flux CD 是当今领先的 GitOps agent 之一。它适配所有 Git 提供方与各类容器仓库，并能与其他自动化工具无缝集成。

### 构建服务器

随着业务扩展，为代码库贡献的开发者数量会增加。他们频繁提交更新或 commit，可能带来大量变更。管理这种代码更新的持续集成（即 CI）对于避免潜在错误变得至关重要。把流程中的某些环节自动化是必要的，而构建服务器正是在这里发挥关键作用。构建服务器是一种软件，它自动完成每次新变更的构建，并把它在流水线中向前推进到生产环境。流行的构建服务器包括 Jenkins X 与 CircleCI。

## Flux CD 生态

Flux CD 最初由 Weaveworks 开发，如今由社区作为 Flux CD 项目的一部分维护。随着它的流行度与被采用度不断提升，越来越多的公司与项目贡献了附加能力。基于 Flux CD 构建的产品与解决方案包括 Azure、D2iQ Kommander、Giant Swarm，以及我们 Weaveworks 的 Weave GitOps Assured 与 Weave GitOps Enterprise。

还有许多其他工具出现以扩展 Flux CD 的能力，包括：

### Visual Studio Code 扩展

Visual Studio Code 扩展构建在 Flux CD 之上，可用于可视化、配置和调试 GitOps 工作流所需的 Flux 对象（source 与 workload）。这个扩展极大简化了开发者的应用部署：他们可以直接从 VS Code 部署代码，而不必成为 Kubernetes 专家。完整的功能列表与安装说明见 [Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=Weaveworks.vscode-gitops-tools)。

延伸阅读：

- [GitOps Without Leaving your IDE](https://fluxcd.io/blog/2022/09/gitops-without-leaving-your-ide/)
- [GitOps Deployments from VS Code with little to no Kubernetes Knowledge](https://www.weave.works/blog/gitops-deployments-from-vs-code)

### Terraform Controller

Terraform Controller 是一个与 Flux 集成的专用控制器，用于把 GitOps 原则应用到 Terraform 资源上。结合 Flux 与 Terraform 的能力，TF-controller 让你可以在 Kubernetes 与 Terraform 生态中，对基础设施资源和应用资源一并采用 GitOps 实践。参见[文档](https://weaveworks.github.io/tf-controller/)与[使用场景](https://weaveworks.github.io/tf-controller/)。

延伸阅读：

- [How to GitOps your Terraform](https://fluxcd.io/blog/2022/09/how-to-gitops-your-terraform/)
- [Manage Infrastructure Using the Terraform Controller with Weave GitOps](https://www.weave.works/blog/terraform-controller-weave-gitops)

### Flamingo

[Flamingo](https://github.com/flux-subsystem-argo/flamingo) 是面向 Argo CD 的 Flux 子系统，用户可以借此在 Kubernetes 集群上实现 GitOps 时兼得两者之长。这个强大的工具把 Argo CD 友好的界面与集成其中的 Flux CD 自动化能力结合起来，简化了部署管理。

详见我们的博客文章「[Flamingo: Expand Argo CD with Flux](https://www.weave.works/blog/flamingo-expand-argo-cd-with-flux)」。

### Weave GitOps

Weave GitOps 是一个全栈 GitOps 平台，让开发者能轻松用 GitOps 把应用部署到任意 Kubernetes 集群。Weave GitOps 由 Flux CD 驱动，是 [weave-gitops](https://docs.gitops.weave.works/docs/intro/index.html) 项目下面向 Flux 的免费开源 GUI。Weave GitOps UI 为运维团队提供关键信息，帮助他们轻松发现问题并解决。

延伸阅读：

- [How to use Weave GitOps as your Flux UI](https://fluxcd.io/blog/2023/04/how-to-use-weave-gitops-as-your-flux-ui/)
- [Getting Started with Weave GitOps](https://docs.gitops.weave.works/docs/getting-started/intro/)

### AKS 与 Azure Arc

Flux CD 被用于在 Azure Kubernetes Service（AKS）与启用 Azure Arc 的 Kubernetes（Arc K8s）中启用 GitOps。它以 addon 形式提供，由 Azure 负责安装与管理。通过 Flux CD 集成，用户在把声明式配置管理与部署到 Kubernetes 集群时，既遵循 GitOps 原则，又拥有一套安全可靠的工具箱。

延伸阅读：

- [The New GitOps Extension on AKS and Azure Arc Enables Trusted Delivery and Control](https://www.weave.works/blog/gitops-for-microsoft-aks-and-arc)
- [Watch – GitOps in Microsoft Azure with Flux by Chris Sanders & Jonathan Innis](https://www.youtube.com/watch?v=60jhYD2wLkY)
- [Tutorial: Implement CI/CD with GitOps (Flux v2)](https://learn.microsoft.com/en-us/azure/azure-arc/kubernetes/tutorial-gitops-flux2-ci-cd)
- [Tutorial: Deploy applications using GitOps with Flux v2](https://learn.microsoft.com/en-us/azure/azure-arc/kubernetes/tutorial-use-gitops-flux2?tabs=azure-cli)

### EKS Anywhere

EKS Anywhere 与 Flux CD 集成，为集群管理提供 GitOps 工作流支持。用户可以（可选地）配置 Flux CD，并把集群配置提交到 Git 仓库。之后 Flux CD 会监听 Git 中已提交的配置文件，让集群的实际状态与配置文件中描述的期望状态保持一致。

延伸阅读：

- [EKS Anywhere – Manage Cluster with GitOps](https://anywhere.eks.amazonaws.com/docs/clustermgmt/cluster-flux/)
- [Blue/Green Kubernetes upgrades for Amazon EKS Anywhere using Flux](https://aws.amazon.com/blogs/containers/blue-green-kubernetes-upgrades-for-amazon-eks-anywhere-using-flux/)
- [Watch – GitOps with Amazon EKS Anywhere + Flux – Dan Budris](https://www.youtube.com/watch?v=U2n3oYuIIfc)

## 用 Weave GitOps 扩展 Flux CD

Weave GitOps 是由 Flux 与 Flagger 驱动的先进 GitOps 方案。它让开发者能轻松用 GitOps 把应用部署到任意 Kubernetes 集群，并把运维人员从手工任务中解放出来。借助 Weave GitOps，DevOps 团队可以构建并维护引入持续交付、环境晋级（stage promotion）与渐进式交付的 GitOps 流水线。

Weaveworks 提供两个层级的 GitOps 方案：

- [Weave GitOps Assured：](https://www.weave.works/product/gitops/) 如果你在生产环境中使用 Flux CD，这是最适合你的方案。它把用于持续交付与渐进式交付的开源软件与来自云原生专家、企业级支持（CVE 响应、hot fix）结合在一起。
- [Weave GitOps Enterprise：](https://www.weave.works/product/gitops-enterprise/) 对于希望扩展 GitOps 运维规模的团队，Weave GitOps 是理想之选。它提供更简便的上手体验，通过基于 Web 的界面，用户不仅能安装和可视化 Flux CD，还能管理 Helm Chart 与应用部署。它为 Kubernetes 专业能力有限的团队提供了轻松、安全部署应用所需的工具。

[联系我们](http://www.weave.works/contact) 预约演示以了解更多。

---

## 总结

- **Flux 的定位是「对账代理」，不是完整 CI**：它只负责把 Git 里的期望状态同步到集群；镜像构建属于上游构建服务器（Jenkins X、CircleCI 等）的职责，两者不能混为一谈。
- **五个控制器各管一段，可按需组合**：这是 GitOps Toolkit 与单体 CD 工具最大的差别——你完全可以只用 source + kustomize，或只引入 helm-controller 管理既有 Helm release。
- **`flux bootstrap` 是自举的关键**：它把控制器清单推到 Git 仓库，再由仓库把它们装回集群，集群的安装动作本身也进了版本控制，这才是「Git 是唯一事实来源」的完整闭环。
- **pull 模式是安全假设的一部分**：集群主动去拉 Git，而不是由外部 CI 拿 kubeconfig 推入，这消除了把高权限凭证放在集群外部带来的风险。
- **GA 不等于全部 API 都稳定**：v2 在 2023 年 7 月 GA，但文中明确指出并非所有 API 都达到 GA，选型时要逐个确认自己用到的那几个 CRD 的稳定性等级。
- 一句话概括：**Flux CD 把「部署」重新定义成「持续对账」**——不再有一次性执行的部署动作，只有永不停止的差异收敛。
