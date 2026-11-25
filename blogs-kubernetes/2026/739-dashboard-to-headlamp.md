# 从 Kubernetes Dashboard 到 Headlamp：理解这次交接

> 原文标题：From Kubernetes Dashboard to Headlamp: Understanding the Transition
> 原文链接：https://kubernetes.io/blog/2026/06/01/dashboard-to-headlamp/
> 发布日期：2026-06-01
> 原文作者：Will Case（Headlamp）

---

## 核心要点

- Kubernetes Dashboard 项目已归档，Headlamp 作为 Kubernetes SIG UI 项目承接「图形化入口」这个角色。
- 浏览工作负载、按 RBAC 编辑 manifest、删除资源、扩缩副本这些 Dashboard 常规操作在 Headlamp 中原样保留，动作权限模型不变。
- 从「一次一个集群」升级为单界面多集群，dev / staging / prod 可以并排查看，不必切换工具或丢失上下文。
- Projects 用 namespace + label 拼出以应用为中心的视图，底层仍是原生 Kubernetes 对象，且完全可选。
- 部署形态可二选一也可叠加：集群内（共享环境、沿用集群认证与 RBAC）或桌面端（本地开发、多集群、无需往集群里部署任何东西）。
- 迁移前的准备工作主要是盘点访问路径：现有 kubeconfig 与 service account 认证模型通常无需改动即可继续用。

## 导读

Kubernetes Dashboard 归档之后，很多团队面临同一个问题：那把「点开就能看见集群里有什么」的入口交给谁。这篇来自 Headlamp 团队的过渡指南不谈迁移命令，而是先把两边的映射关系讲清楚——哪些操作是照搬的、哪些是 Dashboard 结构上做不了而 Headlamp 补上的、以及为什么 Headlamp 把「应用视图」和「多集群」做成了核心能力。按工作负载 → 关系 → 插件 → 部署形态的顺序读下来，你能判断出团队当前的用法是否需要调整，以及该选集群内部署还是桌面端。文末还给了迁移前值得先盘点的几件事，官方承诺的逐步迁移指南尚未发布。

---

对很多人来说，Kubernetes Dashboard 是他们窥见 Kubernetes 的第一扇窗。它提供了一种简单的可视化方式：看清集群里跑着什么、检查资源、在不依赖命令行的前提下建立信心。多年来，它帮助开发者、学生和运维人员读懂 Kubernetes，也是进入这个生态的重要入口。

Kubernetes Dashboard 项目如今已经归档。我们深深尊重这个团队所做的工作，也尊重 Dashboard 在「让 Kubernetes 对如此多用户更易上手」这件事上扮演的角色。

Headlamp 建立在这个基础之上，并把它继续往前推。它保留了可视化界面的清晰度，同时补上了符合当下 Kubernetes 使用方式的能力：多集群可见性、以应用为中心的视图、通过插件实现的扩展性，以及集群内与桌面端都能用的灵活部署选项。

本文的目的，是帮你稳妥地完成这次交接。在进入迁移的具体机制之前，我们先从熟悉的地方开始——看看 Kubernetes Dashboard 里常见的工作流如何映射到 Headlamp，也讲讲切换之后什么没变、什么变好了。目标不只是替换一个工具，而是延续一份以用户为中心的遗产，让你落在一个能随着 Kubernetes 用法演进而一起成长的界面里。

## 把 Kubernetes Dashboard 的工作负载映射到 Headlamp

如果你用过 Kubernetes Dashboard，Headlamp 里的很多工作流会让你觉得熟悉。Headlamp 没有引入新的思维方式，而是在用户已经熟悉的工作负载之上做扩展，并且是以实用的方式扩展。重点是连续性：以前能用的仍然能用，只是留出了更多成长空间。

### 查看工作负载与资源

在 Kubernetes Dashboard 里，大多数用户是从浏览 pod、deployment、service、namespace 这类工作负载开始的。Headlamp 保留了这个同样的起点。工作负载依然容易找到和检查，在 namespace 与集群之间切换则更简单。资源仍按熟悉的方式组织，导航手感更顺——尤其是在你同时面对多个环境时。

### 编辑与操作资源

和 Kubernetes Dashboard 一样，Headlamp 允许你在界面上直接查看和编辑 manifest，权限由你的 RBAC 决定。你可以在界面里删除资源、扩缩工作负载、更新配置。所有操作都遵循标准 Kubernetes RBAC。凡是在 Dashboard 里能做的动作，在 Headlamp 里都能找到对应能力，对访问控制的尊重也一致。

### 理解资源之间的关系

Headlamp 开始扩展体验的地方，是它如何呈现资源之间的关系。除了列表视图，Headlamp 还提供了可视化方式，让你看见工作负载、service 与配置之间是怎么连起来的。这为理解提供了上下文，同时不改变用户已经依赖的底层工作负载。

概括地说：你在 Kubernetes Dashboard 里做的那些事，在这里依然存在。Headlamp 保留熟悉的工作流，同时让「随着集群、团队和应用增长而扩展」变得更容易。

## Headlamp 在哪些地方超越了 Kubernetes Dashboard

### 从单集群扩展到多集群工作流

Kubernetes Dashboard 被设计成一次只对一个集群工作。这个模型在简单场景下很好用，但当团队开始采用多个环境时就变成了限制。Headlamp 扩展了这个视野：你可以在同一个界面里操作多个集群，不必切换工具，也不会丢失上下文。这让并排管理开发、预发和生产环境变得更容易。

对于在多个地方运行 Kubernetes 的团队，这一转变减少了摩擦。你可以保持方位感，并有信心地在集群之间移动。

### 从资源列表到 Projects 给出的应用上下文

Projects 给你一种以应用为中心的方式来看 Kubernetes。你不必在多个列表之间来回跳，而是可以把相关的工作负载、service 与支撑资源归拢到一处。这让应用更容易理解：你能看见哪些东西属于一起、在上下文中跟踪变更，并在不必逐块扫描集群的情况下排障。

Projects 建立在原生 Kubernetes 概念之上。namespace、label 与 RBAC 依然按原来的方式工作。Headlamp 增加的是一个可视化层，把相关资源聚到一起。

Projects 是可选的。如果你的任务适合在单个资源层面处理，你仍然可以那样做。当你需要更多上下文时，Projects 帮你退后一步看全貌。

### 用插件扩展 Headlamp 界面

Headlamp 可以通过插件扩展，把常见工作流直接带进界面。你不必切换工具，而是在同一个地方、带着同一份上下文工作。

例如，Flux 插件把 GitOps 工作流带进 Headlamp。团队可以在查看 Flux 所管理的 Kubernetes 资源的同时看到应用状态，从而更容易理解 Git 里的变更与集群里实际运行的东西之间是什么关系。

AI Assistant 遵循同样的模式。它给界面加了一层对话能力，帮用户理解自己看到的内容、排查问题或直接采取行动。这一切都发生在问题出现的同一个屏幕里。

### 构建你自己的插件

插件是可选的，也不限于社区构建的扩展。平台团队和项目团队同样可以创建自己的插件。这让组织能够接入符合自身工作流与内部工具的定制集成，同时保持用户体验一致。

## 选择 Headlamp 的运行方式与位置

Headlamp 让团队在使用 Kubernetes UI 这件事上有弹性。你可以把它直接跑在集群里、当作桌面应用使用，或根据需要在两者之间组合。

在集群内运行 Headlamp 适合共享环境。它提供一套集中管理、访问受控的界面，天然融入 Kubernetes 的部署方式，并遵循与其他集群内组件相同的认证与 RBAC 规则。

桌面应用往往更适合本地开发和新人上手。当你需要在一个地方管理多个集群时，它也很好用。用户可以用现有的 kubeconfig 连接，不需要往集群里部署任何东西。

这些选项并不互斥。很多团队日常用桌面应用干活，同时依靠集群内部署来服务共享或生产环境。

## 为迁移做准备

在从 Kubernetes Dashboard 迁到 Headlamp 之前，不妨先停下来，盘点一下你今天是怎么用 Dashboard 的。前期花一点时间做反思，能大大让这次交接变得顺滑、熟悉。

先记下你访问哪些集群和 namespace、认证是怎么做的。Headlamp 依赖标准的 Kubernetes 认证与 RBAC。多数情况下，现有访问模型无需改动即可延续：如果用户本来就用 kubeconfig 文件或 service account 连接，他们在 Headlamp 里能访问到同样的资源。

另一件值得思考的事，是对你的团队最重要的那些工作流。有些用户靠 Dashboard 做快速检查或排障，另一些用它做轻量编辑或校验。Headlamp 支持这些同样的工作流，并在其上叠加了可选能力。清楚自己今天依赖什么，能让这次交接变得可预期，也更能建立信心。

如果你想在迁移前先探索或试用 Headlamp，可以在 [headlamp.dev](https://headlamp.dev) 了解更多。

> 💡 **译注**：为什么这次交接强调「认证模型不变」而不是「功能对齐」？Kubernetes 的可视化客户端本质上只是 API server 的另一个调用方，它能看到什么、能改什么，全部由 kubeconfig 里的身份与集群侧 RBAC 决定。因此 Dashboard 的归档不会让你的权限模型失效——换一个前端，授权这一层完全没动。真正的迁移风险在别处：Dashboard 的部分视图是它自研的聚合逻辑（比如某些资源关系图），这些在 Headlamp 里对应的是 Projects 与插件，行为不完全一致；再就是集群内部署的入口、ServiceAccount、Ingress 这些外围配置需要重建。把「授权不变、视图与部署形态要重配」分开看，迁移的评估清单会清楚很多。

本文聚焦于理解这次交接以及可以期待什么。一份逐步的迁移指南即将发布，会详细走一遍安装与迁移过程。

---

## 总结

- **这是继承而不是重写**：Headlamp 刻意不引入新的操作范式，pod / deployment / service / namespace 的浏览与按 RBAC 编辑、扩缩、删除动作都照搬，用户不需要重建心智模型。
- **真正的增量在三处**：单界面多集群、以应用为中心的 Projects、以及把 GitOps（Flux）与 AI Assistant 这类工作流拉进界面的插件机制。
- **底层语义没有变**：Projects 建立在 namespace、label、RBAC 之上，它只是加了一层聚合视图；Projects 也可不用，单资源视角始终可用。
- **部署形态是可组合的选择**：集群内适合共享环境并复用集群认证，桌面端适合本地开发与多集群管理，很多团队两者并用。
- **迁移前先盘点访问路径**：认证与 RBAC 通常无需改动，但集群内入口、ServiceAccount、Ingress 等外围配置需要重新搭建。
- 官方给出的这篇只是「理解过渡」，逐步迁移指南当时尚未发布。
