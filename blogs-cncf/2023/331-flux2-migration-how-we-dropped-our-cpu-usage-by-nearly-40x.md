# Flux2 迁移：我们如何把 CPU 占用降低近 40 倍

> 原文标题：Flux2 migration: how we dropped our CPU usage by nearly 40x
> 原文链接：https://www.cncf.io/blog/2023/03/09/flux2-migration-how-we-dropped-our-cpu-usage-by-nearly-40x/
> 发布日期：2023-03-09
> 原文作者：Surya Pandian

---

## 核心要点

- TrueLayer 有 40 多个工程团队，Flux1 时代「一个 GitOps 仓库每集群一个 agent」，每个 agent 独占 1 个 CPU core，**40 个 core 被永久占用**。
- Flux2 给了可配置的 CRD 接口：用 `GitRepository` 描述「从哪个仓库拉」，用 `Kustomization` 描述「应用哪些清单」，于是拓扑从「按仓库铺 agent」改成「按集群一个 agent」。
- 关键设计是新增一个集中仓库 `flux-capacitor`，存放所有应用的 `GitRepository` 与 `Kustomization` CR，由它作为唯一事实来源（single source of truth）。
- 迁移后一个 agent 管理 **40+ 个 GitRepository 与 240 个 Kustomization**，CPU 占用下降近 40 倍，reconcile 也更快。
- `flux-capacitor` 的更新由各 GitOps 仓库 CI 中的脚本自动完成，应用增删都会同步反映到 Flux 配置，避免人工维护漂移。
- Flux1 已进入生命周期尾声；迁移本身可以很平滑，前提是先把「agent 拓扑」想清楚再动手。

## 导读

这是一篇典型的「迁移复盘」：问题很朴素——40 个团队各占一个 Flux agent，40 个 CPU core 就这么被吃掉了；解法也很朴素——Flux2 的 CRD 让 agent 数量与仓库数量解耦。作者没有停在「升级了版本、省了钱」这一层，而是把三套目录结构（GitOps 仓库、Flux1 的 Helm release、flux-capacitor 仓库）都摆了出来，让「为什么这样改就能省 40 倍」变得可推演。如果你正在管多团队共享的 Kubernetes 集群，或者正准备从 Flux1 迁到 Flux2，这篇的拓扑对比值得直接拿去当方案模板。

---

Flux1 正在走向终点。经过一次周密规划的 Flux2 迁移，我们既降了成本，也加快了 reconcile 速度。

Kubernetes 是容器编排与部署这类任务的首选系统，但它也有缺点。在 Kubernetes 上跑应用的团队，最终会攒下大量 Kubernetes manifest 文件。随着发布频率提高，把这些 manifest 反复送进 Kubernetes 集群会变成一件枯燥且耗资源的工作。于是 [Flux](https://fluxcd.io/) 登场了——它把这件事自动化。在 TrueLayer，我们已经从 Flux 身上看到了不错的效果。随着 [Flux2](https://github.com/fluxcd/flux2) 发布，我们想分享一下我们是如何从 Flux1 迁移到新版本的，以及这个过程带来了什么。

## Flux 是什么？

Flux 是一个把来源中的 Kubernetes manifest 持续 reconcile 进 Kubernetes 集群的工具。如果 Kubernetes manifest 被提交到 GitHub 仓库这类来源中，Flux 就能持续同步这些 manifest 并把它们 apply 到集群里。在 TrueLayer，我们使用 Flux 把 Kubernetes manifest 送进集群已经很久了。随着 Flux1 的生命周期接近尾声，我们开始探索 Flux2 的新可能。Flux2 有[许多新特性](https://fluxcd.io/flux/concepts/)，其中以下几点我们特别感兴趣：

- 服务端校验（server side validations）
- 用 [CustomResourceDefinition](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/) 对象来[配置 Flux](https://fluxcd.io/flux/components/)
- 架构上支持[多租户](https://www.cloudflare.com/learning/cloud/what-is-multitenancy/)

我们梳理了迁移到 Flux2 的关键收益，以及如何让它为我们所用。

## 我们的 GitOps 架设

在 TrueLayer，我们有**超过 40 个工程团队**。每个团队都拥有许多微服务 / 应用，每个应用都有自己的 Kubernetes manifest 文件。在我们的持续集成（CI）流水线中，我们渲染应用 manifest（使用 [Helm](https://helm.sh/) 或 [Kustomize](https://kustomize.io/)），并自动针对对应的 GitOps 仓库创建包含这些 Kubernetes manifest 文件的 GitHub pull request。

我们的 GitOps 仓库结构以团队为中心。在每个团队仓库内部，我们遵循同一套模式：每个环境一个目录，其下是各个已部署应用的目录，以及它们的 Kubernetes YAML manifest。

```
gitops-team1
├── production
│   ├── application1
│   │   └── manifest.yaml
│   └── applicationN
│   	└── manifest.yaml
└── sandbox
	├── application1
	│   └── manifest.yaml
	└── applicationN
    	└── manifest.yaml
.
.
.

gitops-teamN
├── production
│   ├── application1
│   │   └── manifest.yaml
│   └── applicationN
│   	└── manifest.yaml
└── sandbox
	├── application1
	│   └── manifest.yaml
	└── applicationN
    	└── manifest.yaml
```

## Flux1 的架设

GitOps 的架设看起来相当简单，但 Flux1 的架设却相当复杂。每个 GitOps 仓库在每个集群里都有一个 Flux GitOps agent。这些 agent 各自跑在一个 CPU core 上，因此**有 40 个 CPU core 被永久分配**。

我们通过 Terraform 脚本，用 [Flux Helm chart](https://charts.fluxcd.io/) 的 Helm release 来管理每一个 Flux GitOps agent。

```
    resource "helm_release" "flux-gitops-team1" {
      name      = "flux-gitops-team1"
      namespace = "team1"
      chart     = "https://charts.fluxcd.io"
      version   = "0.1.22"
      values = [
        file("/helm_values/flux/values-gitops-team1.yaml")
      ]
    }
```

## Flux2 的架设与挑战

常规的 Flux2 架设会和 Flux1 差不多——每个 GitOps 仓库一个 Flux GitOps agent。但我们利用 Flux2 更具可配置性的接口，设计了一套新的架设方式。Flux2 引入了许多 CRD，其中我们想用 [GitRepository](https://fluxcd.io/flux/components/source/gitrepositories/) 和 [Kustomization](https://fluxcd.io/flux/components/kustomize/kustomization/)。GitRepository 资源配置一个 GitOps 仓库（比如来自 GitHub 的仓库）如何被拉取进集群；随后 Kustomization 资源读取它，把 GitOps 仓库中的 Kubernetes manifest 应用到集群本身。如果我们能用一个 Flux GitOps agent 同步所有 Custom Resource，就能把 CPU core 从 40 个降到 1 个。我们很兴奋地要把这件事做成。与 Flux1 的架设不同——那里每个仓库一个 Flux GitOps agent——在 V2 的架设里，我们每个集群一个 agent。我们用 GitRepository Custom Resource 配置每个仓库，用 Kustomization Custom Resource 配置 GitOps 仓库里的每个应用。我们创建了一个集中仓库，用来存放所有应用的 GitRepository 与 Kustomization Custom Resource 的 manifest。这个仓库被我们亲切地命名为 `flux-capacitor`，取自 1985 年电影《回到未来》中让时间旅行成为可能的关键部件。

```
flux-capacitor
├── production
│   ├── gitops-team1
│   │   ├── app1-flux-kustomize-or-helm.yaml
│   │   ├── appN-flux-kustomize-or-helm.yaml
│   │   └── gitrepo1.yaml
│   └── gitops-teamN
│   	├── app1-flux-kustomize-or-helm.yaml
│   	├── appN-flux-kustomize-or-helm.yaml
│   	└── gitrepoN.yaml
└── sandbox
	├── gitops-team1
	│   ├── app1-flux-kustomize-or-helm.yaml
	│   ├── appN-flux-kustomize-or-helm.yaml
	│   └── gitrepo1.yaml
	└── gitops-teamN
    	├── app1-flux-kustomize-or-helm.yaml
    	├── appN-flux-kustomize-or-helm.yaml
    	└── gitrepoN.yaml
```

这个 `flux-capacitor` 仓库通过它自己的 Flux GitOps agent、经由 Terraform 脚本被同步并应用到集群。这个 agent 通过 Terraform 脚本里[的 Flux2 Helm chart](https://github.com/fluxcd-community/helm-charts/tree/main/charts/flux2-sync) 的 Helm release 来管理。

```
    resource "helm_release" "flux-capacitor" {
      name              = "flux-capacitor"
      namespace         = "flux2"
      chart             = "https://github.com/fluxcd-community/helm-charts/tree/main/charts/flux2-sync"
      values = [
        file("helm_values/flux2/flux-capacitor-values.yaml")
      ]
    }
```

GitRepository Custom Resource 与 Kustomization Custom Resource 通过 Flux GitOps agent 在集群中创建。这些资源随后同步对应的 GitOps 仓库，并 apply 该仓库中存在的 Kubernetes manifest。由于 GitOps 仓库里含有应用的 Kubernetes manifest，应用就被成功部署进集群。我们通过在 GitOps 仓库的 CI 流水线里运行脚本，把「新增或删除应用时更新 `flux-capacitor` 仓库」这件事自动化了。这意味着 `flux-capacitor` 仓库会与部署到集群的应用的 Flux 配置自动保持同步。`flux-capacitor` 同时也是唯一事实来源，需要时可以据此对 Flux 配置做全局性的改动。

下图对比了迁移前后 agent 的铺法——差别不在 Flux 本身的能力，而在于「谁负责描述仓库」：

{{< figure src="/images/posts/cncf/331-flux2-migration-how-we-dropped-our-cpu-usage-by-nearly-40x/01-flux1-vs-flux2.svg"
    caption="Flux1 与 Flux2 的 agent 拓扑：Flux1 按仓库铺 40 个 agent 各占 1 core，Flux2 每集群 1 个 agent，用 GitRepository / Kustomization CR 描述 40+ 仓库与 240 个应用。" >}}

> 💡 **译注**：为什么「40 倍」不是夸张的营销数字？Flux1 的 agent 是按仓库实例化的，每个实例都持有一份 informer 缓存、watch 一组资源、跑自己的 reconcile 循环——即使某个团队一天只发布一次，这些常驻开销也照付。Flux2 把「拉哪个仓库」降级成一份 CR 数据，由同一个 controller 共享缓存与工作队列，于是成本从「按仓库数线性增长」变成「按集群数近乎常数」。这也解释了为什么迁移的关键动作是集中式仓库，而不是某个开关。

## 结果

用原来的 Flux 架设，我们每个 GitOps 各跑一个 pod，40 个团队意味着大量现金与 CPU 开销。但用这套架设，整个集群只跑**一个** Flux GitOps agent。总共，一个 Flux GitOps agent 管理着 40 多个 [GitRepoCRDResource](https://fluxcd.io/flux/components/source/gitrepositories/) 和 240 个 [FluxKustomizeCRDResource](https://fluxcd.io/flux/components/kustomize/kustomization/)。我们的 Flux2 迁移为「配置驱动的架设方式」铺平了道路。它不仅大幅降低了成本，还让 Flux 的 reconcile 更快，CPU 占用降低了近 40 倍。随着 Flux1 日落，迁移到 Flux2 听起来像件吓人的事。但只要有合适的迁移方案，工程团队就能收获这些好处。

---

## 总结

- **成本来自拓扑，不来自版本**：40 个 core 的浪费源于「每仓库一个 agent」的实例化方式；Flux2 提供 CRD 只是让这种拓扑变得可替换。
- **集中式仓库是解法的枢纽**：`flux-capacitor` 把分散在各团队的 Flux 配置收敛成一份可审计的清单，既让单 agent 成为可能，也让全局变更有了落点。
- **抽象层级要选对**：`GitRepository` 管来源、`Kustomization` 管应用，职责分离后每个团队仍只改自己的目录，平台侧只维护 CR。
- **自动化同步是长期可维护的前提**：靠 CI 脚本在应用增删时更新 `flux-capacitor`，否则集中仓库很快就会与实际部署漂移，退化成第二个需要人工同步的真相来源。
- **迁移前先画拓扑**：版本升级本身不难，难的是决定「agent 按什么维度铺」；这个决定一旦错了，省下的 CPU 会在别处以复杂度形式还回来。
