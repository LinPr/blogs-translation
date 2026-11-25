# 用 Jenkins 与 Devtron 搭建 Kubernetes CI/CD 流水线

> 原文标题：Kubernetes CI/CD pipeline with Jenkins and Devtron
> 原文链接：https://www.cncf.io/blog/2024/10/17/kubernetes-ci-cd-pipeline-with-jenkins-and-devtron/
> 发布日期：2024-10-17

---

## 核心要点

- 结论先行：**建议不要让 Jenkins 承担 Continuous Deployment**，只保留它在 Continuous Integration（CI）上的位置，把 CD 交给 Devtron、ArgoCD、FluxCD 这类 Kubernetes 原生工具。
- Jenkins 做 CD 有 **9 类具体问题**：大量 Groovy 脚本、配置复杂、权限模型粗、缺生产级能力、缺高级发布策略、无原生可观测性、非云原生、GitOps 支持有限、维护开销高。
- 一个「理想的 Kubernetes CD 平台」应有四项硬指标：**强 RBAC、策略驱动的流水线、审批式部署、受控部署窗口**。
- Devtron 提供两种接法：**External Webhook**（Jenkins 构建完 cURL 通知 Devtron）与 **JobCI**（Devtron 用插件反向触发 Jenkins 并取日志）。
- Devtron 的 CD 流水线是**三段式**：Pre-Deployment（扫描）、Deployment（审批 + 执行）、Post-Deployment（通知），每段都可挂插件。
- 部署执行类型可选 **Automatic / Manual**，发布策略支持 **Rolling、Recreate、Canary、Blue-Green** 四种。

## 导读

Jenkins 是 CI 时代最成功的工具之一，但它被拉去做 CD 之后，问题会随着集群数量和环境数量线性放大：Groovy 脚本越写越长、插件越装越多、权限越管越乱。这篇文章的立场很明确——把 Jenkins 按回 CI 的位置，让 Devtron 接管 CD。作者先用一整节把 Jenkins 做 CD 的九条缺点逐条列出来（包括几起零日漏洞的参考链接），再给出「理想 CD 平台」的四项检查项，最后用两个可操作的接入路径（External Webhook、JobCI）演示怎么把两者拼起来。读完你能拿到一份判断自己团队该不该换 CD 工具的清单，以及一套可直接照做的配置步骤。

---

### ***TL;DR**：用 Jenkins 和 Devtron 搭建一条强大的 Kubernetes CI/CD 流水线。*

在[上一篇关于 Jenkins 的博客](https://devtron.ai/blog/what-is-jenkins-a-quick-guide-for-ci-cd-with-jenkins/)中，我们已经讲过如何搭建 Jenkins 流水线，以及 Jenkins 用于 Kubernetes 环境 CI/CD 流水线的优缺点。本文会深入探讨：如果用 Jenkins 来管理持续部署（CD），可能遇到哪些挑战。我们也会看看如何在复杂的 Kubernetes 环境中执行稳健的持续部署——把 Jenkins 留给持续集成（CI），并把 Jenkins 与 Devtron 集成，获得完整的 CI/CD 体验。

## 用 Jenkins 做持续部署流水线

> 我们建议不要让 Jenkins 承担持续部署。

> 💡 **译注**：CI 与 CD 对工具的要求本质不同。CI 是「把代码变成可验证的制品」，一次构建失败重跑即可，幂等、无副作用；CD 是「把制品变成对外可见的状态变更」，它要求幂等、可审计、可回滚、有审批门禁，还要能回答「现在生产上跑的是哪个版本」。Jenkins 的模型是「跑脚本」，脚本天然不承诺幂等与可回滚，所以用它做 CD 时这些性质得靠插件和约定人工补齐——这才是上面九条缺点的共同根源，而不只是「Jenkins 老了」。

Jenkins 最初是为持续集成（CI）设计的。不过凭借它的灵活程度，Jenkins 也被用于持续部署。它自带多个 Jenkins 插件，可以集成进流水线，通过 Jenkins 执行持续部署。用 Jenkins 做 CD 流水线有两种管理方式：

**作为 Jenkins CI 流水线的一个 Stage 集成**：这种方式下，你可以在已有的构建流水线里新增一个 stage，由它向 Kubernetes 环境执行部署。通常你得自己写脚本，把配置应用到目标环境。

**设置专用的 Jenkins Agent**：在目标 Kubernetes 环境上配置一个独立的 Jenkins agent。这个 agent 负责向目标环境执行部署。

### Jenkins 用于 Kubernetes 持续部署（CD）的缺点

尽管 Jenkins 被广泛用于持续集成（CI）和持续部署（CD），但在某些情况下你并不想用它。以下是 Jenkins 用于 Kubernetes 持续部署的一些缺点。

#### **大量脚本编写**

Jenkins 流水线通过 Groovy 脚本执行。当需要把应用/服务部署到多个环境时，编写和管理这些脚本会变得繁琐且容易出错。此外，理解 Groovy 并写出这些脚本本身就有学习曲线。

#### **配置复杂**

通过 Jenkins 脚本管理关键配置，会带来配置错误和敏感信息泄露的风险，也让配置变更的审计与追踪变得困难。它高度依赖插件，而管理大量插件会变得棘手，因为这些插件需要频繁更新以避免兼容性问题。

#### **安全问题**

在 Jenkins 中，每个流程/步骤都通过 Jenkins 流水线处理，而流水线以脚本形式存在；随着规模扩大，管理这些脚本会越来越复杂，也容易引入人为错误。此外，Jenkins 的权限与访问控制体系相当复杂，尤其是在大团队协作时。跨多个团队和项目做细粒度访问控制，不像在一些现代持续部署（CD）工具（如 ArgoCD 或 Devtron）里那样直接。由于 Jenkins 严重依赖第三方插件，它会引入安全漏洞，尤其是在插件未定期更新时；而管理这张复杂的插件网本身就是一大挑战。以下是几篇关于 Jenkins 因庞大插件生态而出现零日漏洞的参考链接：

- [https://www.jenkins.io/security/advisory/2024-01-24/](https://www.jenkins.io/security/advisory/2024-01-24/?ref=devtron.ai)
- [https://www.trendmicro.com/en\_in/research/24/c/cve-2024-23897.html](https://www.trendmicro.com/en_in/research/24/c/cve-2024-23897.html?ref=devtron.ai)
- [https://www.bleepingcomputer.com/news/security/jenkins-discloses-dozens-of-zero-day-bugs-in-multiple-plugins/](https://www.bleepingcomputer.com/news/security/jenkins-discloses-dozens-of-zero-day-bugs-in-multiple-plugins/?ref=devtron.ai)
- [https://nordicdefender.com/blog/critical-jenkins-vulnerability-cve-2024-23897](https://nordicdefender.com/blog/critical-jenkins-vulnerability-cve-2024-23897?ref=devtron.ai)

#### **缺少生产环境能力**

Jenkins 最初是为持续集成（CI）设计的，后来通过一些取巧手段和插件被扩展到持续部署。即使有自定义脚本和插件，它也缺少对稳定生产流水线至关重要的内置生产能力，例如策略驱动的流水线、审批工作流、生产配置保护、容灾机制、配置漂移检测、发布管理等。

#### **缺乏生产级能力**

Jenkins 最初是为持续集成设计的，但在部署能力上存在局限。它缺少针对生产部署的内置审批流程与门禁，也缺少对金丝雀发布、蓝绿部署等高级部署策略的原生支持。Jenkins 同样无法为生产部署提供可见性与回滚能力。

#### **维护开销**

用 Jenkins 执行 CI/CD 流水线操作，依赖大量插件和大量脚本。这些插件与流水线需要不时验证，以确认当前版本仍受支持。随着时间和规模增长，这会变成一项繁琐且额外的负担，得不断把一切保持最新。此外，Jenkins 可能很吃资源，尤其在有多条流水线和并发构建的大型部署中。它常需要专用服务器和频繁的性能调优，因为并发构建与任务会让性能随时间下降。

#### **缺少高级部署策略**

Jenkins 不原生支持金丝雀发布、蓝绿部署或滚动更新等高级部署策略。要实现这些，得自定义脚本或集成第三方工具。

#### **没有原生监控与可观测性**

Jenkins 开箱不提供高级的监控、日志或可观测性能力。要了解部署健康状况或性能，你得集成外部监控工具，并可能在 Grafana 里自建仪表盘。对于部署在 Kubernetes 上的工作负载，你看不到它们的实时状态——是已部署还是处于 pending——而这又是任何持续部署的重要方面，现代持续部署（CD）工具（如 ArgoCD 或 Devtron）都具备。

#### **并非 Kubernetes 原生**

Jenkins 并非专为 Kubernetes 设计，因此在管理 Kubernetes 部署时，相比 ArgoCD、FluxCD 或 Devtron 这类 Kubernetes 原生工具，会显得笨拙低效。做 Kubernetes 部署时，Jenkins 常需要额外的工具或脚本来集成，导致配置更复杂。此外，Jenkins 不是云原生的，它最初是为本地（on-premise）部署设计的。虽然它可以适配云环境，但无法提供专为 Kubernetes 环境设计的云原生 CD 工具那种无缝集成、自动伸缩与成本优化能力。在云原生环境中，Jenkins 常需要手动为构建 agent 和资源扩容，而现代 CD 工具会根据负载自动伸缩。

#### **GitOps 支持有限**

Jenkins 不原生支持 GitOps 工作流，而 GitOps 在 Kubernetes 环境的持续部署中越来越流行。要走 GitOps 模型，就得集成额外的配置层和工具，这会引入对多种工具的管理，从而增加复杂度。此外，它没有自动化/基于 SLO 的回滚机制，而这对持续部署流水线极为关键。

### Kubernetes 的理想持续部署平台检查清单是什么？

持续部署是软件开发生命周期的关键组成部分，它提供了执行极速部署的能力。每一次发往生产服务器的部署都关系到用户看到的应用/服务状态；举例来说，一次部署出错，影响可能很严重，会导致所有服务中断。要在稳定与创新之间取得平衡，每一次发往服务器的部署都应该通过某些检查。理想的持续部署检查清单可以是：

#### **强健的访问管理（RBAC）**

拥有强健的 RBAC 对部署流程至关重要，它确保只有被授权的干系人才能执行关键动作，例如在生产服务器上触发部署。

#### **策略驱动的流水线**

强制执行某些策略，可以确保在执行部署之前遵循最佳实践。举例来说，策略可以是部署前必须扫描 Docker 镜像，若检测到漏洞则中止部署。

#### **基于审批的部署**

审批流程降低了错误的部署进入生产环境、从而中断各区域服务的概率。建立审批流程、要求干系人批准部署，能降低服务中断的概率。

#### **受控部署**

它帮助你获得对部署的控制权，确保稳定性并避免在高峰时段造成干扰。为计划内的部署定义时间窗口，或在关键业务时段完全禁止部署。

> 注意：Devtron 支持强健的 CI，专为 Kubernetes 环境精心打造，提供多项特性与灵活性。不过本文只聚焦 Devtron 的 CD 能力。

### 用 Devtron 做持续部署

Devtron 的 CD 能力包括：选择部署类型（Automatic 或 Manual）、部署方式（Helm 或 GitOps）、多种部署策略、基于审批的部署，以及部署前/后阶段。接下来我们在 Devtron 仪表盘上动手部署应用。

本文中我们会用 Jenkins 配合 Devtron 来构建、部署和管理 Kubernetes 应用。在上一篇博客里我们构建了镜像并推送到 Docker Hub，这次会用同一个镜像（由 Jenkins 构建），通过 Devtron 仪表盘的全部 CD 能力来部署它。

下图是两者分工的边界——关键点是 Jenkins 的输出物只是镜像，部署动作完全不经过它：

{{< figure src="/images/posts/cncf/975-kubernetes-ci-cd-pipeline-with-jenkins-and-devtron/01-ci-cd-split.svg"
    caption="Jenkins 只负责构建与推送镜像；推送完成后由 Webhook 通知 Devtron，后续的审批、策略校验与发布策略全部在 Devtron 侧完成。" >}}

#### **Step 1：安装 Devtron**

安装 Devtron 的唯一前提是有一个运行中的 Kubernetes 集群。完整安装请[参照官方文档](https://docs.devtron.ai/install?ref=devtron.ai)。

#### **Step 2：创建应用工作流**

安装好 Devtron 后，我们可以先[创建一个新应用](https://docs.devtron.ai/usage/applications/create-application?ref=devtron.ai)并配置 CI/CD 工作流。在设置 CI/CD 流水线之前，需要先做一些配置，即 [Git 仓库](https://docs.devtron.ai/usage/applications/creating-application/git-material?ref=devtron.ai)、[构建配置](https://docs.devtron.ai/usage/applications/creating-application/docker-build-configuration?ref=devtron.ai)和[基础配置](https://docs.devtron.ai/usage/applications/creating-application/deployment-template?ref=devtron.ai)；具体设置方式可参考 [Devtron 文档](https://docs.devtron.ai/?ref=devtron.ai)。完成所有必需配置后，我们来创建工作流，即 CI/CD 流水线。本文中我们会用 Jenkins 作为 CI 流水线，Devtron 则提供两种执行部署的方式，下面逐一来看。第一种是 Deploy Image from External Service，Devtron 会提供一个 External Webhook 来执行部署。另一种是 Deployment Using JobCI，通过 Devtron 的 JobCI 和 Devtron 插件来执行。

#### **Step 3：配置 External Webhook**

配置完成后，选择用于部署的流水线类型。本例中我们选择 Deploy Image from External Service，因为我们已经有一个由 Jenkins 构建的 Docker 镜像。

[Fig. 1] Devtron 的 external webhook 部署

选好流水线类型（即 Deploy Image from External Service）后，我们会跳到 CD 流水线的配置页。在 CD 流水线配置中，需要提供 **Environment**、**Namespace**，并选择执行类型 **Automatic** 或 **Manual**。此外，Devtron 还让我们具备执行高级部署策略的能力，即 **Rolling**、**Recreate**、**Canary** 和 **Blue-Green**。

[Fig. 2] external webhook 部署配置

完成上述配置后点击 **Create Pipeline**，现在就能看到应用工作流的可视化，即该应用的 CI/CD 流水线。CI 部分在 Jenkins 服务器上执行，产出的 Docker 镜像会被 webhook 拉取。Devtron 的 CD 流水线将帮助我们执行稳健的 CD 操作。

[Fig. 3] Devtron webhook 流水线

来为 External Webhook 做一些配置：我们需要在 Jenkins 流水线里发一个 cURL 请求，让 Devtron 知道镜像已由外部服务构建完成。

在 Workflow Editor 中点击 External Source (Webhook) > 选择或自动生成带所需权限的 token > Auto-generate token > {输入 token 名称} > Generate token。

点击 Sample cURL request > 复制该示例 cURL 请求，连同自动生成的 token 和 Docker 镜像 tag 一起集成到你的 Jenkins 流水线中。

[Fig. 4] webhook 配置

#### **Step 4：通过 External Webhook 执行 Devtron 的 CD**

现在我们已经为 CI 配好了 External webhook，接下来设置通过 Devtron 的 CD 流水线。

点击 Deploy（部署流水线），你会进入 **Edit deployment pipeline** 页面，在这里可以配置一条稳健的 CD 流水线。

为了确保发往关键环境的部署不带漏洞，可以进入 **Pre-Deployment stage**。在这个阶段，你可以配置 Devtron 的插件来扫描 Docker 镜像；如果检测到漏洞，就可以停止部署。

[Fig. 5] Devtron 的插件

Devtron 还允许你设置审批流程：每次部署执行前都需要相关干系人批准。要设置审批，进入 Deployment stage > Approval for deployment，在这里可以选择在向特定环境执行部署前需要多少个人批准。

此外，你还可以选择执行部署流水线的方式，即 Automatic 或 Manual。

[Fig. 6] 部署审批

要设置部署过程完成后的通知，可以进入 Post Deployment stage，配置 Custom Email Notifier 这类插件。它会在部署流程完成时发送通知。

[Fig. 7] CD 完成时的通知器

完成所有配置后点击 Update Pipeline，然后相应触发你的应用流水线。应用部署完成后，你可以通过 Devtron 仪表盘管理应用，利用 Deployment Window 做受控部署、跨环境配置管理、强健的用户访问管理等多项能力。可以继续参考 Devtron 文档深入探索。

#### **Stage 5：使用 JobCI 部署**

另一种用 Devtron 和 Jenkins 部署应用的方式是使用 JobCI 流水线。在 Devtron 中需要选择 Create a job。

[Fig. 8] Job CI 流水线

要配置 Job CI 和 CD 流水线，进入 New Workflow > Create a job > 你会被带到 Basic configuration > 设置 Pipeline Name、Source Type、Branch Name 等基础配置。

[Fig. 9] 创建 job

基础配置完成后，进入 Task to be executed。这里需要添加 Devtron 的插件，由它们帮助触发 Jenkins 流水线并通过 Devtron 部署应用。

Devtron 的 [Jenkins 插件](https://docs.devtron.ai/usage/plugins/plugin-list/jenkins?ref=devtron.ai)帮助我们远程触发 Jenkins 流水线，并把日志拉取到 Devtron 仪表盘。流水线成功执行后，生成的容器镜像就可以在 Devtron 仪表盘上供我们部署（前提是你的 Jenkins 流水线把 Docker 镜像推送到了与 Devtron 配置的容器仓库）。

[Fig. 10] Jenkins 插件

如果容器仓库没有与 Devtron 配置在一起，你可以用 Devtron 的 [pull images from the container repository 插件](https://docs.devtron.ai/usage/plugins/plugin-list/pull-images-from-container-repository?ref=devtron.ai)。这个插件会持续轮询指定的容器仓库，并从容器仓库把镜像拉到 Devtron 以供部署。

[Fig. 11] 从容器仓库拉取镜像

点击 Update Pipeline 按钮，就完成了。我们已经配置好 Job CI，它会触发我们的 Jenkins CI 流水线并取回容器镜像用于部署。

关于用 Devtron 的 CD 流水线，可以参考第 4 步，那里描述了如何配置并执行 Devtron 的稳健 CD 流水线。

Devtron 的 CD 之所以能承载这些要求，是因为它把「检查」变成了流水线里可插拔的阶段，而不是靠脚本里加 `if`：

{{< figure src="/images/posts/cncf/975-kubernetes-ci-cd-pipeline-with-jenkins-and-devtron/02-cd-stages.svg"
    caption="Devtron 的 CD 流水线分 Pre-Deployment / Deployment / Post-Deployment 三段，扫描、审批、通知各挂在自己的阶段上，因此策略校验发生在部署动作之前。" >}}

## 结论

Jenkins 是一个强大的 CI/CD 工具，但作为持续部署工具，它有明显的缺点，尤其是在现代、云原生、以 Kubernetes 为中心的环境中。ArgoCD、FluxCD 或 Devtron 这类替代方案为高级部署策略、GitOps 工作流和 Kubernetes 管理提供了更好的开箱集成，对许多寻求可扩展、自动化 CD 解决方案的组织来说更合适。本文我们讲了 Jenkins 在 Kubernetes 持续部署（CD）方面的潜在缺点、理想 CD 流水线应具备的能力，以及 Devtron 如何帮助我们在集成 Jenkins 的前提下搭建稳健的 CI/CD 流水线。

在管理 Kubernetes 方面，Devtron 是一个完整的解决方案，具备处理稳健持续部署（CD）操作的能力，例如强健的 RBAC、审批工作流、Devtron 插件、漏洞扫描、配置漂移管理、发布编排和团队协作。当需要管理多个 Kubernetes 集群资源，以及处理「跨多个 Kubernetes 集群管理多个应用」这类 Day 2 运维时，Devtron 就像救星一样。

如果你有任何疑问，欢迎[联系我们](https://rebrand.ly/devtron-demo?ref=blog)。也欢迎加入我们活跃成长的 [Discord 社区](https://rebrand.ly/Devtron-Discord?ref=devtron.ai)，参与热烈的讨论与知识分享。

#### **相关文章**

- [Kubernetes CI/CD Pipelines with Jenkins and ArgoCD](https://devtron.ai/blog/kubernetes-ci-cd-pipelines-with-jenkins-and-argocd/)2 天前 · 11 分钟阅读
- [What is Jenkins? A Quick Guide for CI/CD with Jenkins](https://devtron.ai/blog/what-is-jenkins-a-quick-guide-for-ci-cd-with-jenkins/)1 个月前 · 12 分钟阅读
- [Devtron vs Jenkins: Jenkins Alternatives for Kubernetes](https://devtron.ai/blog/devtron-vs-jenkins-how-do-they-stack-against/)

---

## 总结

- **核心判断是「职责切分」而不是「工具好坏」**：Jenkins 在 CI 上没问题，问题出在它被拉去做 CD 后，脚本、插件、权限三件事同时膨胀。
- **九条缺点里最硬的两条是权限与可观测性**：细粒度 RBAC 和部署实时状态，这两项在 Jenkins 上都要靠外部方案拼，而它们在多集群场景下恰好最吃紧。
- **四项检查项可以直接当选型清单用**：强 RBAC、策略驱动、审批式部署、受控部署窗口——任何 CD 工具缺一项，生产环境早晚要补丁式绕过。
- **两种接法的取舍**：External Webhook 侵入最小，Jenkins 只需在末尾追加一次 cURL；JobCI 则是 Devtron 反向驱动 Jenkins 并回传日志，适合希望「一个面板看全流程」的团队。
- **注意文章的商业立场**：这是 Devtron 的会员投稿，对 Jenkins 的批评有其立场背景，但列出的技术事实（插件依赖、无原生 GitOps、无 SLO 回滚）可独立验证。
- 一句话概括：把 Jenkins 按回 CI，把 CD 交给理解 Kubernetes 的工具，是最省事的收敛方式。
