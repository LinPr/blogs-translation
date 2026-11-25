# 如何拿下 Certified Argo Project Associate（CAPA）认证考试

> 原文标题：How to ace the Certified Argo Project Associate (CAPA) exam
> 原文链接：https://www.cncf.io/blog/2024/10/18/how-to-ace-the-certified-argo-project-associate-capa-exam/
> 发布日期：2024-10-18

---

## 核心要点

- CAPA 是 **90 分钟、60 道多选题、及格线 >75%** 的助理级（associate）认证，由 PSI 在线监考，考试费 **250 美元**，黑五或 KubeCon / Open Source Summit 前后常有折扣。
- 四大考纲域及权重：**Argo Workflows 36%、Argo CD 34%、Argo Rollouts 18%、Argo Events 12%**——Workflows 与 CD 合计占七成，是复习重点。
- 考务上最关键的一条：**提前 30 分钟进入 PSI 流程**做证件与房间检查；遇到拿不准的题先标记，因为后一题有时会暗含前一题的线索。
- 交卷后 **24 小时**出成绩。作者给的难度排序是 **KCNA/CGOA/CAPA/CKAD/PCA/KCSA/CKA/CKS**，CAPA 排在 CKAD 之前。
- 这是一门新考试，官方教程很少，Google 搜出来的「题库/速成班」多为骗局，作者明确劝退。
- 复习的正确顺序是先补 **GitOps / CICD / SDLC** 基础，再上 Argo 各工具的官方文档，否则 DAG、渐进式发布这些概念会悬空。

## 导读

Argo 这四个工具（CD、Workflows、Rollouts、Events）在真实集群里经常被当成「会 Argo CD 就行」的一件事，CAPA 恰恰是在纠正这个误解：它按四个工具域分别计分，考的是「什么时候该用哪个、以及它们怎么拼起来」。本文是作者 Giorgi Keratishvili 的备考复盘，价值集中在三处：完整考纲权重表、考试形式与 PSI 平台注意事项、以及一份经过筛选的学习资料清单。他考这门试时市面上几乎没有教程，所以清单里的链接都是他实际用过的。读完你能直接排出复习优先级，也知道哪些坑不必踩。

---

## 引言

过去五年里，**GitOps** 已经成为在 Kubernetes 生态中使用 GIT 的最有趣的实践之一。人们听到 Argo 会立刻联想到 Argo CD，但没多少人知道除了 **GitOps** 工具之外还有别的东西。Argo 项目本身就是一套工具集，作为云原生与 Kubernetes 原生方案开发，用来加速 **SDLC** 并自动化完整的 DevOps 方案。除了 **ArgoCD**，还有 **Argo Workflow**、**Argo Rollout** 和 **Argo Events** 这些出色的工具，它们在本次考试中被大量覆盖，并给出如何有效使用它们的真实案例。如果你打算考 CAPA，这篇博客会对你很有意思，因为我们会深入这场考试所考察的各个域，并结合我的备考历程讲怎么准备。

**Argo Project** 是一套开源工具，用于在 Kubernetes 上部署和运行应用与工作负载。它扩展了 Kubernetes API，在应用部署、容器编排、事件自动化、渐进式交付等方面解锁了强大能力；Argo 项目创建者也写过一篇很有意思的博客，解释他们为什么要做这个项目。Argo Workflow 是早于 Argo CD 的第一个工具。

## 谁应该考这门认证？

> CAPA 是一项 associate 级别的认证，面向工程师、数据科学家以及其他希望展示自己对 Argo Project 生态理解的人。
>
> 获得 CAPA 认证的人可以向当前和潜在雇主证明：他们能在 Argo Project 生态中导航，包括何时以及为何使用每个工具、理解每个工具集的基本原理、解释何时该用哪个工具及原因，以及把每个工具与其他工具集成起来。
>
> CAPA 将证明考生对 Argo Project 生态、术语以及各工具最佳实践的扎实理解，以及它与常见 DevOps、GitOps、平台工程及相关实践的关联。想了解更多关于考试的信息并订阅更新，请访问 [Linux Foundation 培训与认证网站](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/?__hstc=60185074.b26b63c073c93f83a3bd0b8c1f23903f.1715940514472.1715940514472.1715940514472.1&__hssc=60185074.1.1715940514472&__hsfp=120088197)。

和其他认证相比，我不会说它是最简单的，但它仍属于 pre-professional（专业前）难度，是检验自己 **Argo Project** 知识水平的好方式。就我个人感受，难度顺序是这样的：**KCNA/CGOA/CAPA/CKAD/PCA/KCSA/CKA/CKS**。需要提醒一点：我考 **CAPA** 时已经通过了 **CGOA**，而当时备考几乎没有教程或博客可参考，只有一些看起来很可疑、像骗局的题库（dumps），所以千万别上当。下面我会列出目前所有应该能帮上忙的新课程与资料。

至于哪些人最该考：**SysAdmin / Dev / Ops / SRE / 管理者 / 平台工程师**，或者任何在生产环境上做事的人——懂一点 **GitOps** 基础永远是好事，尤其当我们管理多个集群时，这是一项很实用的技能。

## 考试形式与 PSI 监考注意事项

我们已经准备好给集群里每个安全漏洞打补丁、把黑客从生产系统里赶出去、让攻击者难以攻破你的集群了？到这一步之前还有很长的路。首先得弄清楚：和 **CKAD**、**CKA**、**CKS** 相比，这是一门什么样的考试。这是 CNCF 采用多选题形式的一门考试，而与其他**多选题**考试相比，我认为它并不轻松。不过它仍被归为 pre-professional 级别，与 **KCNA/PCA/CGOA/KCSA** 同级。

考试在线进行，监考方式与其他 Kubernetes 认证类似，由 PSI 承办。作为一个在 PSI 上考过 15 场以上考试的人，我可以说每次都是一段新旅程。**我强烈建议提前 30 分钟进入考场流程**，因为要先做证件预检，还要检查你所在的房间是否符合考试要求。请务必看这两份材料：[**考试规则**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/exam-rules-and-policies) 和 [**PSI 门户使用指南**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/taking-the-exam)。

你有 **90 分钟**回答 **60 道题**，一般来说时间够用，**及格线是 >75%**。要做好遇到刁钻题目的准备。我把其中几道题标记为待复查，也建议你这么做——因为有时你能在下一道题里发现提示或部分答案，这样就能回头参考这些被标记的题。价格方面，考试费是 **250 美元**，但**经常**能遇到**折扣**，比如**黑色星期五**促销，或者 KubeCon、Open Source Summit 等 CNCF 活动临近的档期。

> 💡 **译注**：这里的「后一题藏线索」不是玄学。多选题题组往往围绕同一个 YAML 片段或同一个场景展开，前一题问「该用哪个工具」，后一题问「该配置哪个字段」，因此把不确定的题标记下来而不是死磕，是有实际收益的应试策略——90 分钟 60 题意味着平均每题只有 90 秒。

## 学习路径

到这一步，我们已经知道报名的是什么，也准备好投入时间训练了，但该从哪里开始？在考这门试之前，我对 Kubernetes、**Flux CD** 和 **Argo Project** 生态已有不错的经验，也通过了 **CGOA** 考试，但从这次备考中我依然学到了很多。

乍一看，下面这个清单可能显得过于简单，但我们必须先学 **GitOps**、**CICD** 和 **SDLC** 的基础，才能理解分支策略、事件驱动架构这类更高层的概念。

## 拆解考纲域与能力项

```
**Argo Workflows 36%**
    理解 Argo Workflow 基础
    生成与消费 Artifacts
    理解 Argo Workflow Templates
    理解 Argo Workflow Spec
    使用 DAG（有向无环图）
    用 Argo Workflows 运行数据处理作业

**Argo CD 34%**
    理解 Argo CD 基础
    使用 Argo CD 同步应用
    使用 Argo CD Application
    用 Helm 和 Kustomize 配置 Argo CD
    识别常见的 Reconciliation（调和）模式

**Argo Rollouts 18%**
    理解 Argo Rollouts 基础
    使用常见的渐进式发布策略
    描述 Analysis Template 与 AnalysisRun

**Argo Events 12%**
    理解 Argo Events 基础
    理解 Argo Event 组件与架构
```

下图是这四个工具域的关系：

{{< figure src="/images/posts/cncf/977-how-to-ace-the-certified-argo-project-associate-capa-exam/01-argo-suite.svg"
    caption="CAPA 考纲的四个工具域及权重：Argo CD 与 Argo Workflows 合计占 70%，Rollouts 与 Events 各占不到两成。" >}}

## ARGO PROJECT

Argo 项目以 Argo CD 和 Argo Workflows 领衔，这两位主力干将已经成为各自领域事实上的标准工具。与 Argo CD 和 Workflows 并肩的是 Argo Events 和 Rollouts，它们各自也有庞大而成功的追随者。早期做出的一个明智决定是：这些各有用途的工具，可以单独使用，也可以与 Argo 其余工具配合使用。

Argo CD 是全球最流行、增长最快的 GitOps 工具。它允许用户为应用定义一份 Git 作为事实来源，并保持其与目标 Kubernetes 集群同步。这个强大的工具与 Argo Rollouts（负责渐进式交付）、以及 Crossplane（管理基础设施）、OPA 与 Kyverno（安全策略）这类开源工具结合后会更加强大。

Argo Workflows 提供了一个为 Kubernetes 打造的强大工作流引擎，其中每个步骤都运行在自己的 pod 中。这带来了巨大的规模和灵活的多步骤工作流任务。Argo Workflows 在数据管道以及 Kubernetes 原生 CI/CD 管道方面尤其流行。与 Argo Events 这个 Kubernetes 原生事件引擎配合时，Workflows 会变得格外强大：它可以检测 Kubernetes 中的事件并触发动作——动作可以落在 Argo Workflows，也可以是其他服务——同时为 webhook 与 api-call 提供通用接口。

## **什么是 Argo Workflows？**

Argo Workflows 是一个开源的容器原生工作流引擎，用于在 Kubernetes 上编排并行作业。Argo Workflows 以 Kubernetes CRD 的形式实现。

- 定义工作流，其中每一步都是一个容器。
- 把多步骤工作流建模为任务序列，或用图（DAG）刻画任务之间的依赖关系。
- 借助 Kubernetes 上的 Argo Workflows，以几分之一的时间轻松运行机器学习或数据处理这类计算密集型作业。
- 无需配置复杂的软件开发产品，直接在 Kubernetes 上原生运行 CI/CD 管道。

## 为什么选 Argo Workflows？

- 从零为容器设计，没有传统 VM 和基于服务器的环境的开销与限制。
- 云无关，可以跑在任何 Kubernetes 集群上。
- 在 Kubernetes 上轻松编排高度并行的作业。
- Argo Workflows 让一台云规模的超级计算机触手可及！

## ***Argo Workflows：简介与快速指南***

一份深入介绍 Argo Workflows 的指南，涵盖基础、核心概念和快速教程。它解释了 Argo Workflows 如何编排 Kubernetes 上的并行作业，详细说明如何用容器和 DAG 定义工作流，并给出安装与运行 Argo Workflows 的实操步骤。它还强调了 Argo Workflows 与 Codefresh 在 CI/CD 管道上的集成，突出易用性与云原生能力。更多细节请见 [Argo Workflows: The Basics and a Quick Tutorial](https://codefresh.io/learn/argo-workflows/)。

## ***为 Argo Workflows 配置 Artifact 仓库***

这篇 Pipekit 的文章解释了如何为 Argo Workflows 配置 artifact 仓库。它给出了设置与管理 artifact 仓库的分步说明，从而能高效处理和存储工作流执行期间产生的 artifact。对于在 Kubernetes 环境中保证工作流顺畅有效运行，这份指南很有价值。更多信息请见 [How to Configure an Artifact Repo for Argo Workflows](https://pipekit.io/blog/configure-artifact-repo-argo-workflows)。

## 使用 DAG（有向无环图）

***Directed Acyclic Graph（DAG）***——有向无环图是一种边有方向、且不存在环的有限图。它在计算机科学中被用于建模各种系统，包括任务调度、数据流和依赖管理。DAG 支撑拓扑排序这类高效算法，也是计算复杂度与数据结构概念的核心。[Directed acyclic graph](https://en.wikipedia.org/wiki/Directed_acyclic_graph)

***DAG 概述与用例***——有向无环图是由顶点和有向边构成的结构，表示活动及其顺序。每条边都有方向，且不存在环，意味着一旦离开某个顶点就无法回到它。DAG 适合为数据处理流程建模，确保任务按特定顺序执行而不重复。参见 [Directed Acyclic Graph (DAG) Overview & Use Cases](https://hazelcast.com/glossary/directed-acyclic-graph/)。

***Argo Workflows 中的 DAG***——Argo Workflows 的 DAG 指南解释了如何用有向无环图创建工作流。它涵盖如何定义任务依赖，以在复杂工作流中获得更好的并行度与简洁性。示例包括一个含串行与并行任务执行的样例工作流，以及增强的依赖逻辑、用于错误处理的 fail-fast 行为等特性。参见 [DAG — Argo Workflows](https://argo-workflows.readthedocs.io/en/latest/walk-through/dag/)。

## 什么是 Argo CD？

Argo CD 遵循 **GitOps** 模式，用 Git 仓库作为定义应用期望状态的事实来源。Kubernetes manifest 可以通过多种方式指定：

- [kustomize](https://kustomize.io/) 应用
- [helm](https://helm.sh/) chart
- [jsonnet](https://jsonnet.org/) 文件
- 纯 YAML/JSON manifest 目录
- 任何配置为配置管理插件的自定义配置管理工具

Argo CD 自动化地把期望的应用状态部署到指定的目标环境。应用部署可以跟踪分支、标签的更新，也可以固定在某个 Git commit 上的特定 manifest 版本。关于不同跟踪策略的更多细节，见 [tracking strategies](https://argo-cd.readthedocs.io/en/stable/user-guide/tracking_strategies/)。

Argo CD 以 Kubernetes controller 的形式实现，持续监控运行中的应用，把当前实际状态与（Git 仓库中指定的）期望目标状态做比较。若某个已部署应用的实际状态偏离目标状态，就被认为处于 `OutOfSync`。Argo CD 会报告并可视化这些差异，同时提供自动或手动把实际状态同步回期望目标状态的能力。对 Git 仓库中期望目标状态的任何修改，都可以被自动应用并反映到指定的目标环境。

{{< figure src="/images/posts/cncf/977-how-to-ace-the-certified-argo-project-associate-capa-exam/02-argocd-loop.svg"
    caption="Argo CD 的 GitOps 回路：期望状态来自 Git，controller 持续比对实际状态，偏离即判为 OutOfSync 并触发同步。" >}}

## ***Argo CD：基础***

Nandhabalan Marimuthu 的文章「Argo CD Fundamentals」介绍了 Argo CD 的基础——一个面向 Kubernetes 的声明式持续交付工具。它涵盖 GitOps、应用管理、同步与自动化工作流等关键概念，并给出在 DevOps 环境中有效使用 Argo CD 的实践洞察与示例。[Understand The Basics — Argo CD](https://argo-cd.readthedocs.io/en/stable/understand_the_basics/)

## ***理解基础***

Argo CD——Argo CD 是一个面向 Kubernetes 的声明式、GitOps 持续交付工具。它自动化应用部署，让用户可以通过 Git 仓库管理 Kubernetes 资源。通过监控与同步应用状态，Argo CD 确保 Git 中的期望状态与集群中的实际状态一致。理解 Argo CD。

## 深入理解 Argo CD

通过 Codefresh 探索 Argo CD：一份使用 Argo CD 这个 GitOps 持续交付工具部署应用的全面指南。了解它的特性、优势，以及如何搭建与 Kubernetes 无缝集成的自动化应用部署管道。掌握 GitOps 的力量，实现高效、可扩展的软件交付。

## 使用 Argo CD 同步应用

***使用 kubectl 配合 Argo CD 同步应用***——该链接提供了用 kubectl 与 Argo CD 同步 Kubernetes 资源的指导。它强调 kubectl 与 Argo CD 在同步和管理 Kubernetes 资源方面的兼容性。命令式与声明式两种方式都受支持，从而确保在 Kubernetes 集群内无缝集成与高效资源管理。[Sync Applications with Kubectl — Argo CD](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-kubectl/#:~:text=You%20can%20use%20%22kubectl%22%20to,of%20resources%20are%20equally%20supported.)

***Argo CD 中的同步选项***：面向 Kubernetes 的声明式 GitOps 持续交付——Argo CD 的同步选项简化了 Kubernetes 部署。凭借自动同步、手动同步和 hook 等特性，它确保应用更新无缝进行。可自定义同步策略，包括 pruning 与 sync wave 限制，以实现高效的资源管理。轻松监控同步状态与历史，获得全面的部署控制。[Sync Options — Argo CD — Declarative GitOps CD for Kubernetes](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-options/)

## 使用 Argo CD Application

***用 Argo CD 做声明式配置***——该链接提供了 Argo CD 同步选项的全面指南。它详述了同步 Kubernetes 资源的各种策略，包括自动与手动方式。用户可以了解 hook、资源过滤与自定义，从而确保在 Kubernetes 集群内高效管理与部署应用。[Declarative Setup — Argo CD](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/)

## **什么是 Argo Rollouts？**

Argo Rollouts 是一个 Kubernetes controller 加一组 CRD，为 Kubernetes 提供蓝绿、金丝雀、金丝雀分析、实验以及渐进式交付等高级部署能力。

Argo Rollouts（可选地）与 ingress controller 和 service mesh 集成，利用它们的流量调度能力，在更新期间逐步把流量切到新版本。此外，Rollouts 可以查询并解释来自各指标提供方的指标，以验证关键 KPI，并在更新期间驱动自动的 promote 或 rollback。

## 为什么选 Argo Rollouts？

Kubernetes 原生的 Deployment 对象支持 RollingUpdate 策略，它在更新期间提供一组基础的安全保障（readiness probe）。但滚动更新策略面临许多局限：

- 对发布速度几乎没有控制手段
- 无法控制流向新版本的流量
- readiness probe 不适合更深入、压力型或一次性检查
- 无法查询外部指标来验证更新
- 可以中止推进，但无法自动 abort 并回滚更新

出于这些原因，在大规模、高流量的生产环境中，滚动更新常被认为风险过高：它无法控制爆炸半径，可能发布得过于激进，而且失败时没有自动回滚能力。

## Controller 特性

- 蓝绿更新策略
- 金丝雀更新策略
- 细粒度、带权重的流量切换
- 自动回滚与 promote
- 人工判断
- 可自定义的指标查询与业务 KPI 分析
- ingress controller 集成：NGINX、ALB
- Service Mesh 集成：Istio、Linkerd、SMI
- 指标提供方集成：Prometheus、Wavefront、Kayenta、Web、Kubernetes Jobs

## ***Argo Rollouts：面向 Kubernetes 的渐进式交付***

Argo Rollouts 是一个面向 Kubernetes 的渐进式交付工具。它支持 Canary 与 Blue-Green 这类高级部署策略，确保应用更新平滑可控。凭借流量切换与分析等特性，它让团队在 Kubernetes 环境中以信心和可靠性交付软件。参见 [Argo Rollouts](https://argoproj.github.io/rollouts/) 与 <https://argo-rollouts.readthedocs.io/en/stable/>。

***Argo Rollouts：概念、安装与操作简介***——[Argo Rollouts: Quick Guide to Concepts, Setup & Operations](https://codefresh.io/learn/argo-rollouts/)

## 使用常见的渐进式发布策略

***面向 Kubernetes 的渐进式交付 Controller***——Argo Rollouts 通过提供蓝绿、金丝雀和实验等高级部署策略，简化了 Kubernetes 部署。自动回滚与回滚分析确保可靠性。这份文档介绍了相关概念，帮助用户利用其强大特性，在 Kubernetes 环境中实现无缝、可控的应用部署。[Kubernetes Progressive Delivery Controller](https://argo-rollouts.readthedocs.io/en/stable/concepts/)

***用 Argo Rollouts 执行渐进式部署策略***——[Progressive Deployment Strategies using Argo Rollout](https://www.opsmx.com/blog/progressive-deployment-strategies-using-argo-rollout/)

## 描述 Analysis Template 与 AnalysisRun

*Analysis Template*——<https://docs.opsmx.com/opsmx-intelligent-software-delivery-isd-platform-argo/user-guide/delivery-verification/analysis-template>

*为 Rollouts 创建 Analysis Run*——<https://argo-rollouts.readthedocs.io/en/release-1.5/generated/kubectl-argo-rollouts/kubectl-argo-rollouts_create_analysisrun/>

# 什么是 Argo Events？

Argo Events 是一个面向 Kubernetes 的事件驱动依赖管理器，帮助你从 webhook、s3、定时任务、流等多种事件源定义多个依赖，并在事件依赖成功解析后触发 Kubernetes 对象。

## 特性

- 管理来自多种事件源的依赖。
- 能够为事件依赖的解析自定义业务级约束逻辑。
- 从简单的线性实时依赖，到复杂的多源批处理作业依赖，都能管理。
- 框架可扩展，可以加入自己的事件源监听器。
- 用任意布尔逻辑定义事件依赖的解析。
- 兼容 CloudEvents。
- 可以在运行时管理事件源。

## ***Argo Events——简介与快速指南***

在 Codefresh 上探索 Argo Events：发现面向 Kubernetes 的事件驱动自动化。学习如何构建由各种来源的事件触发、具备韧性与可扩展性的工作流。利用 Argo CD、Events 和 Workflows 的力量，简化 CI/CD 管道并优化 Kubernetes 部署。用无缝自动化赋能你的 DevOps。[Argo Events: the Basics and a Quick Tutorial](https://codefresh.io/learn/argo-events/)

## ***Argo Events：面向 Kubernetes 的事件依赖管理器***

Argo Events 教程介绍了 Argo 这个开源工作流引擎，聚焦事件驱动架构。它详述安装、配置与使用，强调面向 Kubernetes 的事件驱动工作流。学习如何自动化任务、基于事件触发工作流，并简化 Kubernetes 运维，实现高效、可扩展的开发与运营。[Argo Events — The Event-Based Dependency Manager for Kubernetes](https://argoproj.github.io/argo-events/tutorials/01-introduction/)

## 理解 Argo Event 组件与架构

***Argo Events——面向 Kubernetes 的事件驱动依赖管理器***——Argo Events 是 Argo 项目的一部分，编排 Kubernetes 原生的事件驱动工作流。它的架构利用 trigger、gateway 和 sensor 从 Pub/Sub 系统、HTTP 端点等各种来源检测事件，进而启动工作流。这种去中心化的云原生系统在 Kubernetes 集群内实现可扩展、有韧性的事件处理与自动化。参见 Argo Events — The Event-Based Dependency Manager for Kubernetes。

***Kubernetes 上的事件驱动架构***——借助 Argo Events 探索 Kubernetes 上事件驱动架构的动态世界。这篇博客深入探讨微服务编排、利用 Kubernetes 的能力，以及用 Argo Events 简化工作流。探索无缝的事件处理与可扩展方案，在现代技术格局中释放高效、响应式系统的潜力。[Event-Driven Architecture on Kubernetes with Argo Events](https://blog.devops.dev/event-driven-architecture-on-kubernetes-with-argo-events-75b9115bb1fc)

## 关键学习资料

你可以通过以下我实际使用过的资料，自由探索和学习 CAPA 认证及相关主题；当然，Argo Project 的**官方文档**是我们最好的朋友。

- <https://trainingportal.linuxfoundation.org/courses/introduction-to-gitops-lfs169>
- <https://training.linuxfoundation.org/training/devops-and-workflow-management-with-argo-lfs256/>
- <https://killercoda.com/argo>
- <https://argoproj.github.io/>
- <https://akuity.io/what-is-argo/>
- <https://codefresh.io/learn/argo-cd/what-is-the-argo-project-and-why-is-it-transforming-development/>
- <https://ravikirans.com/capa-certified-argo-project-associate-study-guide/>
- <https://kloudsaga.com/learning-path-certified-argo-project-associate-exam/>
- <https://argo-workflows.readthedocs.io/en/latest/quick-start/>

目前课程不多，因为这还是一门新考试，我**强烈建议不要点击 Google 搜索里跳出来的每一个课程**——正因为是新考试，骗局相当多。

我希望不久的将来能看到来自 kodekloud、killersh 这类更大平台推出更多课程。

# 结论

这门考试不简单。在其他认证之间，我会这样排序：**KCNA/CGOA/CAPA/CKAD/PCA/KCSA/CKA/CKS**。考试结束后 **24 小时**内你会收到评分，通过之后整体感觉相当满足。希望这篇内容对你有帮助 🚀

---

## 总结

- **优先级按权重排**：Argo Workflows（36%）与 Argo CD（34%）占七成，先吃透这两个；Rollouts（18%）重点在蓝绿/金丝雀与 AnalysisRun 的关系；Events（12%）掌握 gateway → sensor → trigger 这条链即可。
- **CAPA 考的是「选型」而非「操作」**：全多选题意味着不会让你现场写 YAML，而是问「这个场景该用 Argo Workflows 还是 Argo CD」、「这次渐进式发布该配哪种策略」。
- **前置知识不能跳**：GitOps 与声明式 reconciled state 的差异是理解 Argo CD 的前提；DAG 是理解 Argo Workflows 的前提。缺了这两块，背考纲也没用。
- **考务细节比想象中重要**：提前 30 分钟、标记待复查、保持房间合规，这三件事出问题会直接吃掉你的答题时间。
- **资料选择要谨慎**：新考试缺乏权威教程，官方文档 + 那几门 Linux Foundation 课程足够，凡是卖「真题题库」的一律绕开。
- 一句话：把 Argo CD 和 Argo Workflows 学到能给别人讲清楚，CAPA 就已经过了一半。
