# 用 Argo CD 揭开企业级持续交付的「秘方」

> 原文标题：Unveil the secret ingredients of continuous delivery at enterprise scale with Argo CD
> 原文链接：https://www.cncf.io/blog/2022/01/27/unveil-the-secret-ingredients-of-continuous-delivery-at-enterprise-scale-with-argo-cd/
> 发布日期：2022-01-27
> 原文作者：Yuan Tang（Akuity）、Hong Wang（Akuity）、Alexander Matyushentsev（Intuit）

---

## 核心要点

- Argo CD 单个实例的实测规模是约 2300 个 application、26 个集群、500 个 Git 仓库，靠的是三个组件分工：repo server 生成 manifest、application controller 做 reconcile、API server 展示 diff。
- 拆成三个组件而不是打成一个单体，目的是把 GitOps 当多租户服务提供：应用开发者不需要自己跑任何额外软件。
- application 上千之后 reconcile 会出现数百毫秒延迟，调大 ConfigMap 里的 `controller.status.processors`（默认 20）可以缓解，但要同步上调 controller 的 request / limit。
- controller 分片靠加 StatefulSet 副本数，并把 `ARGOCD_CONTROLLER_REPLICAS` 设成相同值，否则实例不知道总副本数、无法正确再平衡。
- repo server 通常 3–4 个实例就够支撑数百到数千仓库，真正的风险是 mono repo：每次提交会让该仓库内全部应用的 manifest 缓存失效，可能触发内存尖峰和 OOM；用 `reposerver.parallelism.limit` 限并发、或用 commit webhook 配合 `argocd.argoproj.io/manifest-generate-paths` 注解可以规避。
- 单实例管理超过 5000 个 application 时，要给 API server 增加内存 limit，因为它会为所有 application 维护内存缓存。

## 导读

这篇文章回答的是「Argo CD 在什么规模上还够用、不够用时该拧哪个旋钮」。作者的切入方式很具体：先讲 GitOps operator 必须做的三件事（clone、diff、apply），再说明 Argo CD 为什么把这三件事拆给三个组件——不是为了架构好看，而是为了把 GitOps 作为多租户服务交付。然后是本文的主体：application controller、repo server、API server 各自的容量瓶颈，以及 `controller.status.processors`、`ARGOCD_CONTROLLER_REPLICAS`、`reposerver.parallelism.limit`、mono repo 的缓存失效这几个具体问题的成因与对策。读完你能对着自己的实例规模判断先调哪里，也能理解为什么「加副本」在 controller 上不像无状态 Web 服务那么简单。

---

### 深入 Argo CD 与企业级运行最佳实践

*这是我们在 [KubeCon China 2021 演讲](https://github.com/terrytangyuan/public-talks/tree/main/talks/unveil-the-secret-ingredients-for-argo-cd-at-enterprise-scale-kubecon-china-2021)的回顾。如果你想进一步了解 Argo 或 [Akuity](https://akuity.io/) 的产品与服务，可以在[我们的网站](https://akuity.io/resources)上找到我们过去与未来的所有会议演讲。*

《功夫熊猫》里的面汤并没有秘方，但企业级规模的 Argo CD 里确实烘焙进了大量功夫。你知道 Argo CD 能支撑成千上万个 application 吗？你试过接入数百个 Kubernetes 集群吗？那单个 application 里有上千个对象的情况呢？本文会深入 Argo CD 来回答这些问题，并展示在企业规模下使用 Argo CD 的最佳实践。

## Argo 是什么？

[Argo 项目](https://argoproj.github.io/)是一套 Kubernetes 原生的工具，用于部署和运行 job 与应用。它运用 GitOps 范式（如持续交付与渐进式交付），并在 Kubernetes 之上实现 MLOps。它由 4 个相互独立的 Kubernetes 原生项目组成。我们看到不同团队用这些产品不同的组合来解决各自的独特问题。如果你想分享自己的 Argo 之旅，欢迎在 [CNCF Argo Slack 频道](https://argoproj.github.io/community/join-slack/)联系我们，我们会邀请你在社区会议、相关大会和 meetup 上做分享。

我们有一个非常强大的社区，产品也得到了大量公司的认可与使用，正在成为 Kubernetes 原生 GitOps 方案与数据处理引擎的事实标准。

我们已被接纳为 CNCF 孵化项目。项目累计获得了两万多颗 GitHub star、600 位贡献者，以及 350 家最终用户公司。我们为当前的进展感到自豪，也很享受作为开源社区一部分的感觉。我们正积极朝着 CNCF 毕业的目标努力。

## GitOps Operator

在深入可伸缩性挑战之前，先说说 GitOps 本身。首先，什么是 GitOps？其中一种定义是：GitOps 是一套用 Git 来管理基础设施与应用配置的实践。

这意味着任何 GitOps operator 都需要按顺序自动化以下步骤：

- 通过克隆 Git 仓库（如 GitHub、GitLab）从 Git 取回 manifest
- 用 `kubectl diff` 把 Git 里的 manifest 与 Kubernetes 集群中的实际资源做比较
- 最后用 `kubectl apply` 把变更推入 Kubernetes 集群

这正是 Argo CD 做的事。这个 GitOps 工作流看起来并不难，但魔鬼在细节里。我们接下来就看看，实现这套 GitOps 工作流时哪里会出问题、以及你能怎么应对。

## Argo CD 架构

先看一下 Argo CD 的架构。它有三个主要组件，恰好对应 GitOps operator 的三项职能：

- Argo CD repo server 负责克隆 Git 仓库并提取 Kubernetes 资源 manifest。
- Argo CD application controller 拉取被管理 Kubernetes 集群的资源，并为每个 application 把实际资源 manifest 与 Git manifest 做比较。
- Argo CD API server 把 diff 结果（实际 manifest 与 Git 中 manifest 之间的差异）呈现给最终用户。

你可能会想——为什么要这么多组件？为什么不把所有东西打包成一个小应用、一次做完这三项 GitOps 职能？

{{< figure src="/images/posts/cncf/178-unveil-the-secret-ingredients-of-continuous-delivery-at-enterprise-scale-with-argo-cd/01-architecture.svg" caption="Argo CD 三个组件的分工：repo server 负责生成 manifest，application controller 负责 reconcile，API server 负责展示 diff；拆开的理由是让一个实例服务多个团队与集群。" >}}

> 💡 **译注**：为什么这三件事必须拆开？因为它们的伸缩维度完全不同。repo server 是 CPU 敏感型（要 fork / exec Kustomize、Helm 二进制），application controller 是内存与连接敏感型（要为每个 application 维护一份状态缓存，还要连所有被管集群），API server 是无状态的（可以随便扩）。如果合成一个进程，扩某个维度就得把另外两个一起扩，代价浪费在不需要资源的地方。这也是后文调优建议能一个组件一个组件给的原因。

## 多租户

原因在于，Argo CD 是把 GitOps 能力作为一种服务提供给多个团队的。它能管理多个集群、从多个 Git 仓库取回 manifest，并服务多个相互独立的团队。

换句话说，你可以在公司里为应用工程师启用 GitOps，而不必要求他们自己运行和管理任何额外软件。

这一点**极其重要**，尤其是在你的组织正在采纳 Kubernetes、而应用开发者还不是 Kubernetes 专家的时候。GitOps-as-a-service 不仅能强制推行最佳实践，还能减少支持团队从开发者那里收到的疑问和问题，从而实现自助服务。

## 可伸缩性

这也意味着 Argo CD 需要管理可能数百个 Kubernetes 集群、从数千个 Git 仓库取回 manifest，并把结果呈现给数千名用户。这时事情可能变得有点复杂。

好消息是，Argo CD 开箱的伸缩性就很好。Argo CD 针对在 Kubernetes 之上运行做了优化，使用户能够充分利用 Kubernetes 的可伸缩性。

*（原文此处配了一张截图，展示某个 Argo CD 实例暴露的指标）*

上面的截图可视化了某个现网 Argo CD 实例暴露的指标。如你所见，它管理着部署在 26 个集群上的近 2300 个 application，manifest 存放在 500 个 Git 仓库里。也就是说，有数百个应用开发团队在用这个实例，并在几乎没有额外开销的情况下享受 GitOps。

不幸的是，没有哪个应用可以无限伸缩，到了某个点你可能需要调整配置，以节省资源并在某些边缘场景下获得更好的性能。我们这就开始逐一梳理你可能需要调整的 Argo CD 配置。

## Application Controller

### application 太多

Argo CD 的 controller 以多个 worker 运行。worker 组成一条流水线，逐个 reconcile application。默认的进程数是 20，这通常足以处理数百个 application。但如果你有上千个或更多 application，就可能开始看到几百毫秒的延迟。随着你接入越来越多的 application，延迟还会增加。

改善性能、降低延迟的一个策略是增加 controller 里的 worker 数。你可以在 Argo CD 的 ConfigMap 里通过 `controller.status.processors` 修改它。worker 越多，意味着 Argo CD 同时处理更多 application。注意这也会需要更多内存和 CPU，所以别忘了相应更新 controller 的资源 request 与 limit。

### 集群太多

随着 application 越来越多，controller 会消耗更多内存和 CPU。到某个时候，运行多个 controller 实例、让每个实例用更少的计算资源可能是合理的做法。要做到这一点，你可以利用 controller 的分片（sharding）功能。

与无状态 Web 应用不同，简单地跑多个 Kubernetes controller 实例是行不通的。对 Argo CD 来说，难点在于 controller 需要了解整个被管理 Kubernetes 集群的状态，才能正确地 reconcile 应用资源。不过，你可以运行多个 controller 实例，让每个实例负责一部分 Kubernetes 集群。

分片可以通过增加 argocd-application-controller StatefulSet 的副本数来启用。别忘了把 `ARGOCD_CONTROLLER_REPLICAS` 更新为相同的值。这是必需的，因为 controller 实例需要知道副本总数，并基于更新后的配置触发重启以重新平衡工作。结果就是，每个 controller 实例做的工作更少，消耗的内存与 CPU 资源也更少。

## Repo Server

### manifest 生成

下一个可能需要调优的组件是 Argo CD repo server。如前所述，repo server 负责从 Git 仓库取回资源 manifest，这意味着 Argo CD 需要克隆仓库并从克隆下来的仓库里读取 YAML 文件。

克隆 Git 仓库并不是最困难的任务。GitOps 最佳实践之一是把应用源代码与部署 manifest 分开，因此部署仓库通常很小、不需要太多磁盘空间。所以如果你的仓库里就是一堆纯 YAML 文件，那你没问题，不需要对 repo server 配置做任何改动。

然而问题在于，部署仓库通常并不存放纯 YAML 文件。用户更喜欢用 Kustomize、Helm 或 Jsonnet 这类配置管理工具，这些工具帮开发者避免重复的 YAML 内容，并能更高效地引入变更。当然，你可以要求用户把生成后的 YAML 存进部署仓库，但 Argo CD 有更好的方案：它可以在运行时动态生成 manifest。

Argo CD 开箱支持多种配置管理工具，也允许配置任意其他配置管理工具。在 manifest 生成期间，Argo CD repo-server 会 exec / fork 配置管理工具的二进制并返回生成的 manifest，这往往需要内存和 CPU。为了确保 manifest 生成过程足够快，建议增加 repo-server 的副本数。

### Mono 仓库

通常跑 3 到 4 个 repo server 实例就足以处理数百甚至数千个 Git 仓库。Argo CD 会激进地缓存生成的 manifest，不需要频繁重新生成。

但如果你把部署 manifest 放在所谓的 mono 仓库里，就可能遇到一些性能问题。mono 仓库，就是一个简单意义上「装了很多 application」的仓库。

现实世界中的 mono repo 可能有数百个 application，既包括基础设施组件，也包括多个微服务。通常，mono 仓库用来表示整个集群的期望状态。

这会带来一些性能挑战。对 mono repo 的每次提交都会让该仓库内所有 application 的现有缓存失效。这意味着 Argo CD 需要突然为数百个 application 重新生成 manifest，从而引发 CPU / 内存尖峰。有些配置管理工具不允许并发生成 manifest，例如多个依赖同一个带条件依赖的 Helm chart 的 application，就必须顺序处理。

### 限制并行度

生成大量 manifest 会引入 CPU 与内存的尖峰。内存尖峰是最大的问题，因为它可能导致 OOM（Out-of-memory）被杀。要解决这个问题，你可以通过 `reposerver.parallelism.limit` 限制每个 repo server 实例并发生成 manifest 的数量。具体数值取决于你愿意给 repo server 多少内存，以及你的配置管理工具会用多少内存。

### 用 webhook 配合缓存

接下来介绍另一种性能优化技巧，它可能帮你完全避开 manifest 生成的尖峰。Argo CD 之所以会让所有 application 的 manifest 缓存失效，是因为它并不假设生成的 manifest 只依赖 application 相关目录内的文件。但实际情况往往就是如此。

为了避免在无关文件变更时进行不必要的缓存失效，你可以配置 commit webhook，并给 Argo CD application 打上 `argocd.argoproj.io/manifest-generate-paths` 注解。注解的值应当包含该 application 所依赖的目录列表。每当 webhook 通知 Argo CD 有新提交时，它会检查 webhook payload 中列出的变更文件，如果新提交没有触碰与该 application 相关的任何文件，就复用上一次提交生成的 manifest。

## API Server

API server 是一个无状态 API，横向扩展性很好，也不需要太多计算资源。API server 会为所有 Argo CD application 维护一份内存缓存。所以如果你用单个 Argo CD 实例管理超过 5000 个 application，可能需要考虑增加内存 limit。

把前面三个组件的调优手段放在一起看，规模瓶颈与对应参数的关系如下：

{{< figure src="/images/posts/cncf/178-unveil-the-secret-ingredients-of-continuous-delivery-at-enterprise-scale-with-argo-cd/02-tuning.svg" caption="每个调优参数都对应一类具体的资源压力：worker 数对应 reconcile 延迟，副本数与分片对应 controller 资源，并行度上限与 webhook 对应 manifest 生成的内存尖峰。" >}}

## 监控与告警

Argo CD 暴露了[大量 Prometheus 指标](https://github.com/argoproj/argo-cd/blob/master/docs/operator-manual/metrics.md)。下面给出几个例子：

- `argocd_app_reconcile` 表示 application reconcile 的性能
- `workqueue_depth` 表示 controller 队列深度
- `argocd_app_sync_total` 统计历史上 application 同步操作的次数

你可以使用[社区维护的 Grafana dashboard](https://github.com/argoproj/argo-cd/blob/master/examples/dashboard.json)，并参考[高可用文档](https://github.com/argoproj/argo-cd/blob/master/docs/operator-manual/high_availability.md)了解相关指标。

## 社区与更多资源

希望本文能让你大致看到，你的开发 / 运维团队在使用 Argo CD 时能做到什么（而这只是 Argo 套件里我们提供的其中一个产品）。

更多信息请访问 [Akuity 网站](https://akuity.io/)，并查看下面的社区相关链接。

- [Argo 相关项目与资源精选列表](https://github.com/terrytangyuan/awesome-argo)
- [Argo 社区日历](https://calendar.google.com/calendar/embed?src=argoproj@gmail.com)（[ICS 文件](https://calendar.google.com/calendar/ical/argoproj%40gmail.com/public/basic.ics)）
- [Argo 项目 GitHub 组织](https://github.com/argoproj)
- [社区治理](https://github.com/argoproj/argoproj/blob/master/community/GOVERNANCE.md)
- [会议上的 Argo](https://docs.google.com/document/d/1VWiwmintCq7cdoZaW8D49JpEWbLJ6PrOWQNELRg1ALg/edit?usp=sharing)
- [ArgoCon](https://argoproj.github.io/argocon21/)
- [Slack](https://argoproj.github.io/community/join-slack)
- [Twitter](https://twitter.com/argoproj)
- [Reddit](https://www.reddit.com/r/argoproj/)

感谢 Wojtek Cichon。

---

## 总结

- **先量规模，再调参数**：文中给出的基准点是单实例约 2300 个 application / 26 个集群 / 500 个仓库。低于这个量级基本不用动配置；超过之后再按「application 数量 → controller workers，集群数量 → 分片，manifest 生成尖峰 → 并行度上限」的顺序排查。
- **worker 数与资源 request / limit 必须成对调整**：只把 `controller.status.processors` 从 20 调大而不同步上调 controller 的 CPU / 内存限制，结果是更多 worker 抢同样的资源，延迟未必改善反而更容易被限流或 OOM。
- **controller 分片不是「加副本」这么简单**：必须同时改 StatefulSet 副本数与 `ARGOCD_CONTROLLER_REPLICAS`。两者不一致时，实例不知道总副本数，重平衡会算错，表现为分片不均或反复重启。
- **mono repo 是 repo server 的主要风险源，不是仓库大小**：仓库小不代表没问题，一个装了几百个 application 的 mono repo 每次提交都会让整片缓存失效。`reposerver.parallelism.limit` 是止血手段，`manifest-generate-paths` 注解 + commit webhook 才是根治办法。
- **别忽略 API server 与可观测性**：API server 无状态好扩，但它缓存所有 application，超过 5000 个就要加内存；同时 `argocd_app_reconcile`、`workqueue_depth`、`argocd_app_sync_total` 三个指标足以判断是 reconcile 慢、队列堆积还是同步过于频繁。

> 一句话概括：Argo CD 的「秘方」不在某一个神奇配置，而在按组件各自的资源敏感点分别调节，并且每次只动一个旋钮。
