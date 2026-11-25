# 真实世界的 GitOps：把 Flux、Flagger 与 Linkerd 组合起来

> 原文标题：Real-world GitOps with Flux, Flagger, and Linkerd
> 原文链接：https://www.cncf.io/blog/2023/05/25/real-world-gitops-with-flux-flagger-and-linkerd/
> 发布日期：2023-05-25
> 原文作者：Flynn

---

## 核心要点

- Flux 只做**单向**同步：把 Git 仓库的状态刷到集群，绝不反向回写；`flux bootstrap` 之后，集群里只有 Flux 自己是手工装的。
- 依赖编排是 Flux 最值钱的能力：`infrastructure.yaml` 用 `dependsOn` 声明 `cert-manager → linkerd` 的先后；应用侧 `apps` 只声明 `flagger` 与 `ingress-nginx` 两个叶子依赖，其余由 Flux 自行推导。
- Flagger 没有「发起一次发布」这样的资源：改动 Deployment 就会触发渐进式发布，流量切换交给 SMI TrafficSplit（Linkerd）或 Ingress（NGINX）执行。
- Canary 的默认节奏是 0% 起步、每 10 秒加 5%、到 `maxWeight: 50` 就判定成功并直接切到 100%，全程「略少于两分钟」；成功率低于 70% 累计 3 次即回滚。
- Flagger 会额外造出 `-primary` 与 `-canary` 两套 Service/Deployment，**四个对象始终同时存在**；排查时看 Canary 资源和流量权重，不要看 Pod 数量。
- 最大的坑是 Git 与集群会失配：发布失败后 Flagger 回滚工作负载，但**无法撤销触发它的那次 Git 提交**，于是仓库写着 1.1.0、集群跑着 1.0.0。

## 导读

GitOps 和 service mesh 常被当成两件不相干的事，这篇文章把它们放进同一个真实案例里：用 Flux 管理集群状态，用 Flagger 做渐进式发布，用 Linkerd 执行流量切分。作者 Flynn 是 Linkerd 背后的 Buoyant 的工程师，内容来自他在 Service Mesh Academy 的 workshop，因此讲的不是「理论上应该怎样」，而是「照着做会在哪里卡住」。全文按 Flux、Flagger、Linkerd 三段推进，每段都给出可运行仓库里真实的 YAML 片段和踩坑记录。读完你应该能判断：这套组合适合什么规模的团队，以及最该提前防的两个失效模式是什么。

---

“GitOps”和“service mesh”可能不是你会立刻联想到一起的两个词——但也许它们应该被放在一起看。这两种截然不同的技术在各自领域都很强，组合起来则远大于各部分之和。本文会讲清楚：要把 Flux、Flagger 和 Linkerd 组合起来、在真实世界里跑通 GitOps，你需要知道什么。

## 我们为什么在这里

先说清楚：在一篇静态文字的博客里，我们能做和不能做的事情分别是什么。**这篇文章本身不会让你成为 GitOps 专家。** GitOps 很复杂，练习是无可替代的，光读一篇文章拿不到那份经验。

我们能提供的，是一次对「让 GitOps 真正跑起来」这件事的细致审视——好的、坏的、难看的都说。我们会谈概念与约定，谈什么做法有效、什么无效，让你之后投入的练习能产出最大价值。

最后，别忘了我们准备了一个现成的 demo 仓库给你练手：<https://github.com/BuoyantIO/gitops-linkerd>，完整操作说明见其中的 [README.md](https://github.com/BuoyantIO/gitops-linkerd/blob/main/README.md)。

## GitOps 速览

如果你完全没接触过 GitOps，那些讲「持续部署」和「唯一不可变事实来源」的定义可能只会让你更糊涂。就我们的用途而言，一个简单的理解方式是：GitOps 是一种管理集群配置的方法——把我们想要的配置放进 Git 仓库，再让某个软件负责让集群变成仓库描述的样子。

换句话说，你不是靠 `kubectl apply` 去改集群，而是靠一次 Git 提交。

这看起来像是倒退了一步，但它优雅地实现了两件在生产环境里极其重要的事：

- 你总能确切知道集群正在跑什么配置。
- 你总能知道某次变更是谁做的。

这两点打开了一扇通往许多好事情的门，因为*知道集群的状态，就意味着你能轻易复制它*。知识就是力量。

在底层，我们用的是同样出自 WeaveWorks 的 Flux 和 Flagger。

### Flux

Kubernetes 集群没法原生地和 Git 仓库交互。Flux 是弥合这道鸿沟的工具：一个 Flux agent 跑在你的集群里，同时监视仓库和集群的变化。只要它发现任何一侧有变化，就会做它需要做的事，让集群看起来和仓库一致。

**注意**：Flux 只会让*集群*变得像*仓库*。它没有提供反方向的通路，因为那会是个糟糕透顶的主意！GitOps 的全部要点就是 Git 仓库持有「你想要什么状态」的真相，所以让仓库反过来修改它，就成了反模式。

Flux 本身相当简单：它能读 GitHub 或 GitLab 上的仓库，你把它指向仓库里某个目录，该目录下的 YAML 文件定义了 Flux 的 *Kustomization*。一个 Kustomization 定义包含三个关键部分：

- *source* 告诉 Flux 去哪里读「应该存在于集群里的基础资源」。source 可以是 Git 仓库里的一个目录，也可以是一个 Helm chart。
- 一组可选的 *patches*，即标准的 JSON patch 定义，告诉 Flux 在把基础资源应用到集群之前如何修改它们。
- 一个可选的 *dependencies* 列表，告诉 Flux 还有哪些 Kustomization 必须先于它被应用。

这三者的组合相当强大，同时又相对简单（不过我得承认，JSON patch 用起来并不总是愉快）。稍后我们会深入看怎么设计 Kustomization，以及一个典型的 Kustomization 长什么样。

### Flagger

Flagger 是 Flux 的搭档，专门处理渐进式交付。所谓渐进式交付，是指部署新版本工作负载时，应当把流量慢慢地引到新版本上，确认它能工作，而不是瞬间把所有流量切到那个（可能已经坏掉的）新版本。

> 💡 **译注**：这里的关键是「Flagger 不自己搬流量」。它只负责观察指标、做决策，然后改写某个流量控制组件的配置（Ingress、SMI TrafficSplit 或 HTTPRoute），由后者真正切分流量。之所以这样设计，是因为 Kubernetes 生态里做流量切分的东西太多——Ingress controller、service mesh、Gateway API 各有各的抽象——如果 Flagger 自己去实现一份，就会和这些组件打架。代价是配置耦合：`metricsServer` 必须和 Linkerd Viz 用同一个 Prometheus，指错了就永远拿不到指标。

Flagger 一开始让人费解的地方是：你并不需要显式提交一个「现在请做一次渐进式发布」的资源。你只需要改一个 Deployment，剩下的交给 Flagger——它会注意到自己管理范围内的对象有任何变化，然后*自动*调整集群里的东西，把渐进式发布搭起来。

这意味着 Flagger 需要一种办法来控制流向新版本的流量。它并不直接做这件事：它需要改写系统里另一个组件的配置，由那个组件真正执行流量切换。Flagger 有几种可选方式：

- 对于调用链顶端的工作负载，它可以对接多种 ingress controller；
- 它可以对调用链任意位置的流量使用 SMI TrafficSplit；或者
- 它可以使用 Gateway API HTTPRoute。

（目前 Linkerd 依赖 SMI TrafficSplit 机制，稍后再细说。）

## Linkerd 速览

如果你此前没接触过 Linkerd，它是一个 service mesh：一层在平台层面提供安全、可靠性与可观测性能力的基础设施，且不需要修改你的应用。事实上，它目前是唯一 CNCF 毕业的 service mesh，提供了出色的安全性、一流的运维简洁性，以及所有生产级 service mesh 中最低的开销。

和多数 mesh 一样，Linkerd 的工作方式是在每个工作负载容器旁边放一个 sidecar 代理，并让 sidecar 拦截工作负载进出方向的所有流量。这种低层级的访问能力，让 Linkerd 对集群内网络通信拥有极大的控制力与可见性。

Linkerd 同时支持 SMI TrafficSplit 资源和（自 2.12 起）Gateway API HTTPRoute 资源。不过在 2.12 与 2.13 中，Linkerd 对 HTTPRoute 的支持是有限的，这意味着 Flagger 需要使用 SMI TrafficSplit 接口。

## 动手实践：Flux

和很多事情一样，从基础理论跳到真正实践并不容易。一个好的起点是前面提到的 demo 仓库 <https://github.com/BuoyantIO/gitops-linkerd>。它的 [README.md](https://github.com/BuoyantIO/gitops-linkerd/blob/main/README.md) 有把一切跑起来的完整说明，不过我们也在这里把重点和坑过一遍。

你需要先准备一个空集群、一个能用的 `kubectl`，以及 `flux` CLI。完整安装说明见 <https://fluxcd.io/flux/installation/>，在 Mac 与 Linux 上最省事的做法是 `brew install fluxcd/tap/flux`。

### 仓库布局与 `flux bootstrap`

有一点非常重要：使用 Flux 时，你通常是先把所有 Kustomization 写好、把 Flux 装到本地机器上，然后运行 `flux bootstrap`，让 Flux 替你在集群里把一切装起来！你不需要在任何阶段手工搭建集群。

运行 `flux bootstrap` 时，你要告诉 Flux 用哪个 Git 仓库、从哪个分支和路径开始查找它的配置。这引出两个很重要的点：

1. Flux 需要访问你的 Git 仓库，这通常意味着它需要访问 GitHub 或 GitLab，也就是你需要给 Flux 准备一个 access token。完整细节见 <https://fluxcd.io/flux/installation/#bootstrap>——但这里有个坑：Flux 不仅要能读，还要能写（比如在 GitHub 上它需要能创建 deploy key）。有关 token 权限的说明要**仔细读**。
2. 如果你是在理解一个已有的 Flux 部署，那么**你**需要知道当初传给 `flux bootstrap` 的是哪个分支、哪个路径，这样你才知道从哪读起、才能搞清楚发生了什么。

本文不会给出 `gitops-linkerd` 完整的 `flux bootstrap` 命令：我们想聚焦概念与坑，而不是 Git 权限配置之类的细节。bootstrap 的全部细节请看 `gitops-linkerd` 仓库里的 `README.md`。

不过 `gitops-linkerd` 仓库配置里有两处很值得一看。它的配置起点位于 `main` 分支的 `clusters/my-cluster` 目录，那里既有集群基础设施所需的全部定义，*也*有一个指向另一个仓库的引用，指向应用本身。如果你想把这套东西用于自己的 Flux/Flagger/Linkerd 环境，一个好的起点是：集群基础设施部分原样保留，把应用定义换成你自己的。

`clusters/my-cluster` 采用了一种相当典型的 Flux 布局：

- `infrastructure.yaml` 告诉 Flux 要搭建哪些集群基础设施；
- `apps.yaml` 告诉 Flux 我们要在这套基础设施之上运行哪些应用；以及
- `flux-system` 是一个存放 Flux 自身定制的目录。本文不深入 `flux-system`，但知道它是什么有好处。

「基础设施」与「应用」之间的划分是模糊的，大体上属于约定俗成。但如果你想拿 `gitops-linkerd` 作为自己集群定义的起点，一开始基本可以只关注 `apps.yaml`，集群基础设施部分先别动。

### `gitops-linkerd` 的集群基础设施

`infrastructure.yaml` 定义了集群基础设施的五个独立组件，每个组件都是这个 YAML 文件里的一个独立文档：

- cert-manager
- Linkerd
- NGINX
- Flagger
- Weave GitOps

（回忆一下：Flux 本身是我们唯一手工安装的东西。另外，Weave GitOps 是 Flux 的一个仪表盘，可以看 <https://www.cncf.io/blog/2023/04/24/how-to-use-weave-gitops-as-your-flux-ui/>。）

重要的是，`infrastructure.yaml` 还定义了这些组件之间的依赖关系，这是 Flux 一个尤其强大的方面。我们先快速看前两个元素：`cert-manager` 和 `linkerd`。

#### `cert-manager` 组件

`infrastructure.yaml` 里的第一个文档是这样的：

```
---
apiVersion: kustomize.toolkit.fluxcd.io/v1beta2
kind: Kustomization
metadata:
  name: cert-manager
  namespace: flux-system
spec:
  interval: 1h
  retryInterval: 1m
  timeout: 5m
  prune: true
  wait: true
  sourceRef:
    kind: GitRepository
    name: flux-system
  path: ./infrastructure/cert-manager
```

这里有几件事需要理解：

- `name: cert-manager` 设定这个 Kustomization 的名字。之后描述依赖时，我们就用这个名字引用该组件。
- `namespace: flux-system` 把 Kustomization 自身放在 `flux-system` 命名空间里；这并不意味着 cert-manager 会住在 `flux-system` 里。

按约定，`flux-system` 是集群基础设施核心元素的「家」，其他命名空间留给应用。

- 这里没有 `dependsOn` 属性，所以这个 Kustomization 不依赖任何东西。
- `sourceRef` 有点魔法：引用 `flux-system` 这个 `GitRepository`，实际含义是「和 Kustomization 自身所在的同一个 Git 仓库」。
- `path: ./infrastructure/cert-manager` 告诉我们去 source 的哪个位置找这个 Kustomization 的更多文件。
- `wait: true` 表示 Flux 会等所有已安装的东西都就绪，再继续处理其他 Kustomization。
- `interval: 1h` 表示 Flux 每小时检查一次有没有需要处理的新变化。

如果去看 `./infrastructure/cert-manager`，我们会找到几个文件：

```
kustomization.yaml
namespace.yaml
release.yaml
repository.yaml
```

阅读入口永远是 `kustomization.yaml`，这里它很简单：

```
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: cert-manager
resources:
  - namespace.yaml
  - repository.yaml
  - release.yaml
```

这告诉 Flux 去应用那三个 YAML 文件。我们在这里不深挖它们——`gitops-linkerd` demo 里有详细得多的说明——但有几件事需要知道：

- `namespace.yaml` 创建 `cert-manager` 命名空间；
- `repository.yaml` 让 Flux 执行 `helm repo add`，添加一个 Helm 仓库；以及
- `release.yaml` 让 Flux 从 `repository.yaml` 添加的仓库里 `helm install` 一个 chart。

注意这其实是一个*无序*列表：`kustomize` 会自动对所有文件里的资源排序，确保它处理的资源按正确顺序被应用。

对这些文件的深入讲解留给 `gitops-linkerd` demo 本身，这里只提一点：如果你看 `repository.yaml` 和 `release.yaml`，会发现它们定义的是 `cert-manager` 命名空间里的资源，而不是 `flux-system` 里的。这个模式你会反复见到：由某个 Kustomization 管理的资源，应该放在适合被管理组件自己的命名空间里。

所以这里要带走三个重要概念：

1. 尽管名字叫 Kustomization，你并不一定非得在其中应用 patch。
2. 在一个 Kustomization 里，你既可以应用 Kubernetes 原生资源，*也可以*应用更上层的 Flux 资源。
3. 由 Kustomization 创建和管理的资源，应该放在适合该组件的命名空间里，而不是 `flux-system`。

随着你继续看 `gitops-linkerd` 的定义，这些概念会反复出现。

#### `linkerd` 组件

`infrastructure.yaml` 里的第二个文档定义了 `linkerd` 组件：

```
---
apiVersion: kustomize.toolkit.fluxcd.io/v1beta2
kind: Kustomization
metadata:
  name: linkerd
  namespace: flux-system
spec:
  dependsOn:
    - name: cert-manager
  interval: 1h
  retryInterval: 1m
  timeout: 5m
  prune: true
  wait: true
  sourceRef:
    kind: GitRepository
    name: flux-system
  path: ./infrastructure/linkerd
```

其中大部分与 `cert-manager` 的 Kustomization 一致：有 `name`，仍在 `flux-system` 命名空间，更多文件在 `./infrastructure/linkerd` 里，等等。

主要区别是新增的 `dependsOn` 属性，它说明 `linkerd` 这个 Kustomization 依赖 `cert-manager` 这个 Kustomization。（还要注意 `dependsOn` 的取值是数组，所以你可以列出多个依赖。）这是 Flux 最强大的特性之一：定义一个复杂的启动顺序，只需要说明谁依赖谁，然后让 Flux 去干所有的苦活。

快速看一下 `./infrastructure/linkerd` 目录，会发现比 `cert-manager` 那边多得多：

```
README.md
ca.crt
ca.key
kustomization.yaml
kustomizeconfig.yaml
linkerd-certs.yaml
linkerd-control-plane.yaml
linkerd-crds.yaml
linkerd-smi.yaml
linkerd-viz.yaml
namespaces.yaml
repositories.yaml
```

和前面一样，阅读入口仍然是 `kustomization.yaml`。这次它更复杂，因为我们要装四个独立的 Linkerd 组件（它的 CRD、控制面、SMI 扩展与 Viz 扩展），并且需要配置 Linkerd 使用来自 cert-manager 的自定义证书——不过你可以在这些文件里看到全貌。

同样，深入讲解大多留给 `gitops-linkerd` demo，但值得一提：`cert-manager` 的 Kustomization 里叫 `repository.yaml`，而 `linkerd` 的 Kustomization 里叫 `repositories.yaml`，名字变成了复数。名字对 Flux 完全不重要，因为它必须在 `kustomization.yaml` 里被显式列出：这意味着你可以自由选择对后来读者友好的名字。

`infrastructure.yaml` 里还有很多内容，剩下的都留给 `gitops-linkerd` demo 和你的自行阅读。我们继续看应用部分。

### `gitops-linkerd` 的应用

`gitops-linkerd` 仓库设置为安装 [Faces demo](https://github.com/BuoyantIO/faces-demo/) 作为它的应用。这定义在 `clusters/my-cluster/apps.yaml` 里，写法和 `infrastructure.yaml` 基本完全一致：

```
---
apiVersion: kustomize.toolkit.fluxcd.io/v1beta2
kind: Kustomization
metadata:
  name: apps
  namespace: flux-system
spec:
  dependsOn:
    - name: flagger
    - name: ingress-nginx
  interval: 10m
  retryInterval: 1m
  timeout: 5m
  prune: true
  wait: true
  sourceRef:
    kind: GitRepository
    name: flux-system
  path: ./apps
```

这里值得注意几点：

- 我们每十分钟检查一次变化，而不是每小时。
- 我们只显式列出 `flagger` 和 `ingress-nginx` 作为依赖，因为这两个是我们基础设施依赖图的叶子。其余的全部由 Flux 从那里自行推导。

你还会注意到，看 `./apps` 里的东西时会觉得和前面差别很大。首先，`./apps` 里只有一个目录 `faces`。这是因为 Flux 很适合同时管理多个应用：它会自动递归进入子目录，所以我们可以每个应用一个目录。

和往常一样，对 `faces` 应用，我们从它的 `./apps/faces/kustomization.yaml` 文件开始：

```
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: faces
resources:
  - namespace.yaml
  - faces-sync.yaml
  - faces-ingress.yaml
  - faces-canary.yaml
  - faces-abtest.yaml
```

这一部分看起来直截了当，只是文件名字暗示这里和我们的基础设施非常不同。同样，真正的深入讲解留给 `gitops-linkerd` demo，但有几个概念值得在这里看看。

#### `kustomization.yaml` 定义了应用的命名空间

首先注意，这个 Kustomization 有一个顶层的 `namespace` 属性，而不是用 `metadata.name` 加 `metadata.namespace`。顶层 `namespace` 属性会为这个 Kustomization 里引用的*每一个*资源设定命名空间，*无论该资源自己是否尝试定义命名空间*。

这样做的用意是：可以方便地克隆一个应用，并把它放进任何符合你需求的命名空间，而不必去编辑每一个 `metadata.namespace`。

#### `faces-sync.yaml` 使用 Git 仓库

这个 Kustomization 引用了 `faces-sync.yaml`；如果看那个文件，会发现它的 source 是一个 Git 仓库，而不是 Helm chart：

```
---
apiVersion: source.toolkit.fluxcd.io/v1beta2
kind: GitRepository
metadata:
  name: faces
spec:
  interval: 10m
  url: https://github.com/BuoyantIO/faces-demo
  ref:
    branch: main
  ignore: |
    /*
    !/k8s/01-base/*-profile.yaml
    !/k8s/01-base/faces.yaml
    !/k8s/01-base/faces-gui.yaml
```

- 我们使用 Git 仓库的 `https` URL，这样 Flux 不需要任何特殊权限：它只是在读 GitHub 上的一个公开仓库。
- `ref.branch: main` 告诉 Flux 去看 `main` 分支。
- 最后，`ignore` 属性很重要且容易被忽略：`faces-demo` 仓库里有*非常*多东西，而 Flux 几乎一样都不需要！所以我们可以明确告诉 Flux 忽略*除*我们关心的那几个文件之外的*一切*。
- `faces-sync.yaml` 还定义了一些 patch，用于作用于它从 GitHub 拉下来的文件。这些在 `gitops-linkerd` demo 里有说明。

#### `faces-canary.yaml` 与 `faces-abtest.yaml` 配置 Flagger

这两个文件我们放到下面 Flagger 一节再细谈。

### 引导集群

铺垫完这些背景，我们可以讲运行 `flux bootstrap` 时实际发生了什么！这是一个把大量复杂性变成用户面前一件简单事情的漂亮例子。

（再说一次，我们刻意不在本文给出 `gitops-linkerd` 完整的 `flux bootstrap` 命令。bootstrap 的全部细节请见 `gitops-linkerd` 仓库的 `README.md`。）

1. 首先，`flux bootstrap` 会建立到你指定 Git 仓库的访问：校验凭据、检出正确的分支、创建 deploy key，等等。
2. 接着，它会读取你给它的起始目录里所有 YAML 文件，用这些文件完成 Flux 自身必要的配置，并且关键地——构建出整个依赖图。
3. 之后，它会开始遍历依赖图，尽可能高效地安装东西。Flux 很乐意在能并行的地方并行，只在必要处阻塞。

{{< figure src="/images/posts/cncf/410-real-world-gitops-with-flux-flagger-and-linkerd/01-bootstrap.svg"
    caption="flux bootstrap 的本质是「读目录、建依赖图、按图并行安装」：Git 是唯一输入，人是最后才发现结果的那一个。" >}}

一个非常重要的 Flux CLI 命令是 `flux get kustomizations`——它会显示 Flux 知道的所有 Kustomization，并且关键地，显示它们的状态。你也可以用 Weave GitOps UI 看图形化视图。这个过程在 bootstrap 期间太有用，以至于 `flux get kustomizations --watch` 可以提供持续刷新的视图。

最后一个关键点：因为没有任何东西依赖我们的应用，Flux **不会**等应用就绪并跑起来才宣布成功！要确保 `flux bootstrap` 结束后应用真的在跑，要么加一个依赖该应用的假组件，要么（简单得多！）直接用 `kubectl rollout status` 等你的应用就绪。

### Flux 最大的坑

进入日常运行后，Flux 相当直白，但有一个很大的例外：其实没办法用任何标准方式「监听」Git 仓库，所以 Flux 是靠轮询发现变化的。这种轮询可能相当慢，因为「几分钟甚至一小时才发现一次变化并滚动出去」往往并不是什么大事。

当然，如果你正在积极开发某个东西，情况就不一样了！推一个 commit 然后什么反应都没有，会让人很不安。你可以把轮询间隔调小来缓解，但更好的办法是用 `flux reconcile` 命令，对指定 Kustomization 立刻触发一次处理，例如：

```
flux reconcile kustomization apps --with-source
```

关于 `flux reconcile` 有一个重要说明：它**不会**递归地协调你在命令行里指定的那个 Kustomization 内部包含的其他 Kustomization。这对 `gitops-linkerd` 仓库里的 Kustomization 有影响：`apps` 里包含一个指向另一个 Git 仓库的 `faces` Kustomization。如果我们改了那个二级 Git 仓库里的东西，并想触发一次新的协调，就要显式让 Flux 去看 `faces` 这个 Kustomization（记得它在 `faces` 命名空间里）：

```
flux reconcile kustomization faces -n faces --with-source
```

## 动手实践：Flagger

Flux 给了你一套非常强大的工具，让你通过往 Git 仓库提交来管理集群，而不是直接修改集群。Flagger 在 Flux 之上引入了渐进式部署：与其把 Deployment 一次性更新到新版本，Flagger 可以把流量优雅地迁到新版本，并持续监控新版本的工作情况，从而让在线更新安全得多。

Flagger 依赖外部组件来实现这一点：

- 第一，需要某个外部的东西能把流量平滑地从旧版本挪到新版本。这可以是对调用链边缘的东西用 ingress controller，也可以是对调用链更深处的东西用 SMI TrafficSplit 或 Gateway API HTTPRoute。`gitops-linkerd` 演示了如何为此使用 NGINX 和 Linkerd 的 SMI 扩展。Linkerd 的未来版本也会支持 HTTPRoute 机制。
- 第二，Flagger 需要监控外部指标，以确认新版本确实在工作；它还需要知道你要操作的那些 Deployment 是怎么打标签的。这两点都通过给 Flagger 的 Helm chart 传值来设定。

在 `gitops-linkerd` 里，我们在 `infrastructure/flagger/release.yaml` 中配置 Flagger，给 Helm 传了这些值：

```
  values:
    meshProvider: linkerd
    metricsServer: http://prometheus.linkerd-viz:9090
    selectorLabels: app,name,app.kubernetes.io/name,service
```

依次说明：

- `meshProvider` 告诉 Flagger 用的是哪个 service mesh。
- `metricsServer` 把 Flagger 指向 Linkerd 的 Viz 扩展所用的同一个 Prometheus。**Flagger 必须使用与 Linkerd Viz 相同的 Prometheus，否则不会工作。** 如果你把 Linkerd Viz 指向了一个新的 Prometheus 实例，也必须同步修改 Flagger 的配置。
- `selectorLabels` 告诉 Flagger，Deployment 会用哪些标签去找自己的 Pod。Faces demo 主要使用 `service`，而它默认不在 `selectorLabels` 列表里。

### Flagger Canary

Flux 常处理 Kustomization 资源，而 Flagger 常处理 Canary 资源——名字来自常见的「金丝雀」部署模式：新版本先分到一小部分流量，然后慢慢增加，直到承担全部负载。Flagger 也能管理 A/B 部署模式：新版本接收所有带特定 header 之类的流量——不过这种场景下你依然用的是 Canary 资源。

来看 `gitops-linkerd` 里一个 Canary 定义。这是 `apps/faces/faces-canary.yaml` 里的第一个文档：

```
---
apiVersion: flagger.app/v1beta1
kind: Canary
metadata:
  name: face
spec:
  provider: linkerd
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: face
  progressDeadlineSeconds: 60
  service:
    port: 80
    targetPort: http
  analysis:
    interval: 10s
    threshold: 3
    maxWeight: 50
    stepWeight: 5
    metrics:
      - name: request-success-rate
        thresholdRange:
          min: 70
        interval: 1m
    webhooks:
      - name: load-test
        type: rollout
        url: http://flagger-loadtester.flagger-system/
        metadata:
          cmd: "hey -z 2m -q 10 -c 2 http://face-canary.faces/"
```

和往常一样，真正的深入讲解会发生在 `gitops-linkerd` demo 里，但这里先看重点：

- `targetRef` 指定我们要监视哪个资源的变化。在这个例子里是名为 `face` 的 Deployment。（Flagger 也知道怎么处理 DaemonSet，但 target 必须和 Canary 在同一个命名空间。）
- `provider: linkerd` 表示我们想让 Flagger 与 Linkerd 交互来切换流量（通过管理一个 SMI TrafficSplit）。
  - `service` 属性告诉 Flagger 到底哪部分流量需要被切换。它需要和 Deployment 里定义的一个端口对得上。
- 在 `analysis` 段里，有若干属性协同定义流量切换得多快。
  - 如配置所示，我们从 0% 流量开始，然后每 10 秒（`analysis.interval`）再切 5% 流量（`analysis.stepWeight`）。一旦达到 50%（`analysis.maxWeight`），我们就认为够了，直接跳到 100%。
  - 整体效果是：如果一切顺利，把全部流量切到新版本只需要略少于两分钟。`analysis` 段给了你很多控制项来调优，让它适配你应用的需要。
- `analysis.metrics` 描述如何判断一切正常。这里我们看 `request-success-rate`，要求它高于 70%。（`request-success-rate` 是 Flagger 内置的分析指标：含义是去 Flagger 配置的那个 Prometheus 里，查正在做金丝雀的服务的成功率。）
- `analysis.threshold` 描述测试在什么时候算失败。在这个例子里，如果我们看到成功率低于 70% 的情况出现三次，就中止这次发布。
- `analysis.webhooks` 使用了 Flagger 内置的负载生成器，给金丝雀持续施加负载，以确保指标有意义。更多内容见 <https://docs.flagger.app/usage/webhooks#load-testing>。

{{< figure src="/images/posts/cncf/410-real-world-gitops-with-flux-flagger-and-linkerd/02-canary-ramp.svg"
    caption="这个 Canary 的流量曲线：0% 起步，每 10 秒加 5%，到 50% 就直接跳到 100%。所以「略少于两分钟」不是估算值，而是这三个参数算出来的确定结果。" >}}

### Flagger A/B 测试

Canary 发布是在「只要成功」的前提下随着时间慢慢切流量，全部切完就结束；A/B 测试则只切换符合特定条件的流量。A/B 测试可以在一定时间后结束，也可以一直跑到某个用户明确决定它结束。

A/B 测试的一个常见用途是给一部分用户看新版 UI，同时收集反馈。当 UI 设计师觉得反馈足够了，就可以决定是把新版本推给所有人，还是把所有人退回旧 UI。

在 Flagger 里，A/B 测试同样用 Canary 资源实现。下面是 `gitops-linkerd` 中 `apps/faces/faces-canary.yaml` 里定义的 Canary：

```
apiVersion: flagger.app/v1beta1
kind: Canary
metadata:
  name: faces-gui
spec:
  provider: nginx
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: faces-gui
  ingressRef:
    apiVersion: networking.k8s.io/v1
    kind: Ingress
    name: faces-gui
  progressDeadlineSeconds: 60
  service:
    port: 80
    targetPort: http
  analysis:
    interval: 10s
    threshold: 3
    iterations: 10
    # A/B test routing
    match:
      - headers:
          x-faces-user:
            exact: "testuser"
    metrics:
      - name: request-success-rate
        thresholdRange:
          min: 70
        interval: 1m
    webhooks:
      - name: load-test
        type: rollout
        url: http://flagger-loadtester.flagger-system/
        metadata:
          cmd: "hey -z 2m -q 10 -c 2 -H 'x-faces-user: testuser' -host faces-gui.faces.sslip.io http://ingress-nginx-controller.ingress-nginx"
      - name: load-test-primary
        type: rollout
        url: http://flagger-loadtester.flagger-system/
        metadata:
          cmd: "hey -z 2m -q 10 -c 2 -H 'x-faces-user: normaluser' -host faces-gui.faces.sslip.io http://ingress-nginx-controller.ingress-nginx"
```

到这里大部分内容你应该已经熟悉了，但确实有一些差异：

- `provider` 是 `nginx` 而不是 `linkerd`。对这个 A/B 测试，Flagger 会去改一个由 NGINX 监视的 Ingress 资源，而不是改一个由 Linkerd 监视的 SMI TrafficSplit。
- `ingressRef` 指定 Flagger 应该管理哪个 Ingress 资源。
- 新增了 `analysis.match` 段，用来描述要切换哪些流量。在这个例子里，我们给带 `x-faces-user: testuser` header 的流量路由到测试的 B 侧（新版本）。
- 这个 A/B 测试是基于时间的：经过 10 个（`analysis.iterations`）10 秒（`analysis.interval`）的周期后，测试结束，新版本被提升。
  - 也可以用 webhook 做人工闸门。这稍微进阶一些，详情见 <https://docs.flagger.app/usage/webhooks#manual-gating>。
- 在 `analysis.webhooks` 里，我们同时给 A 侧和 B 侧施加负载。

值得一提：Flagger 目前无法用 `linkerd` provider 做 A/B 测试。不过随着 Linkerd 采纳更多 Gateway API，这一点会改变！

### Flagger 内部机制

当然，关于 Flagger 还有海量内容可以讨论。和往常一样，我们大多会克制住这种冲动，但有几个方面必须讲，否则很难理解它在干什么。

首先，Flagger 处理 Service 的方式一开始可能非常令人困惑。举个例子，考虑一个名为 `face` 的 Deployment 对应的 Canary，以及一个名为 `face` 的 Service：

```
---
apiVersion: v1
kind: Service
metadata:
  name: face
  namespace: faces
spec:
  type: ClusterIP
  selector:
    service: face
  ports:
  - port: 80
    targetPort: http
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: face
  namespace: faces
spec:
  selector:
    matchLabels:
      service: face
  template:
    metadata:
      labels:
        service: face
    spec:
      containers:
      - name: face
        image: dwflynn/faces-service:0.8.0
        imagePullPolicy: Always
        ports:
        - name: http
          containerPort: 8000
        ...
```

1. Flagger 需要理解 Deployment 使用的 selector，以便和它的 Pod 对上号。在我们的例子里，因为我们告诉过 Flagger `service` 在它的 `selectorLabels` 里，Flagger 会找到 `service: face` 这个标签。
2. Flagger 会创建一个新的 Deployment，名为 `face-primary`，并打上 `service: face-primary` 标签。
3. Flagger 会创建一个新的 Service，名为 `face-primary`，其 selector 为 `service: face-primary`。
4. Flagger 会修改 `face` 这个 Service，让它也使用 `service: face-primary` 的 selector。
5. Flagger 会创建一个新的 Service，名为 `face-canary`，其 selector 为 `service: face`。此时：
   - Service `face` 与 Service `face-primary` 都选中 `face-primary` Deployment。这是原本的生产 `face` 工作负载。
   - Service `face-canary` 会选中 `face` Deployment。这将是金丝雀工作负载。
6. Flagger 会把 `face` 流量的 100% 路由到 `face-primary` Service，0% 路由到 `face` Service。

这意味着 `face` 的全部流量都会流向生产工作负载。

{{< figure src="/images/posts/cncf/410-real-world-gitops-with-flux-flagger-and-linkerd/03-flagger-topology.svg"
    caption="Flagger 造出的对象拓扑：三个 Service、两个 Deployment 同时存在。看清 selector 指向哪一边，就明白为什么「Pod 数量翻倍」并不代表发布失败。" >}}

当一个 Canary 进入激活状态，Flagger 会修改 `face` Deployment，让它带上金丝雀工作负载，然后借助当前生效的流量切换机制，逐步把流量引向金丝雀服务。

当 Canary 完成，Flagger 会修改 `face-primary` Deployment，让它带上被提升的工作负载，然后重置流量：100% 去 `face-primary`，0% 去 `face`。

这里有两个关键点要记住：

1. 要在 Canary 进行中观察它，可以用 `kubectl get canaries` 看 Canary 对象，但也可以直接用 Linkerd Viz 看流量权重。用 Linkerd Viz 可能更简单，特别是当你已经在用 Linkerd Viz 仪表盘的时候。
2. **两个 Deployment 和两个 Service 始终存在。** 不要被这一点搞糊涂：去看 Canary 资源或者流量切分！

### Flagger 最大的坑

最后，用 Flagger 时有一个巨大的坑。它不一定会经常出现，想清楚了也不怎么奇怪，但**非常**重要：

**当一次 Canary 发布失败时，发布会被重置，但 Flagger 无法修改触发这次发布的那个 Git 提交。**

这意味着：如果你通过把 `face` Deployment 的 `image` 从 1.0.0 版更新到 1.1.0 版来发起一次 Flagger 发布，而它失败了，**你的 Git 仓库里仍然写着 1.1.0，但你的集群跑的是 1.0.0**。这不是 bug：你并不希望 Flagger 有能力去编辑你的 Git 仓库。然而，这正是「Git 永远为真」这个想法最大的崩塌点。

处理这件事最简单的办法朴素得不能再朴素：盯着你的发布直到它们结束，如果失败了，就去处理它！要么修好问题继续向前滚，要么推一个 commit 把版本改回你实际还在用的那个。

## 真实世界的 GitOps：Flux、Flagger 与 Linkerd

就是这样：一次对 Flux、Flagger 与 Linkerd 的旋风式巡览！更详细的 workshop 源码在 <https://github.com/BuoyantIO/gitops-linkerd>：看 README.md 和 DEMO.md 就能知道如何探索这个仓库、如何跑起这个 demo（非常感谢 WeaveWorks 的 Russ Parmer 在把这一切组装起来时提供的宝贵帮助：任何错误都是我的，不是他的！）。

如果你觉得有意思，可以去看 Service Mesh Academy 的 [Real-World GitOps with Flux, Flagger, and Linkerd](https://buoyant.io/service-mesh-academy/real-world-gitops-with-flagger-and-linkerd) workshop，动手探索我在这里讲的一切！另外，一如既往欢迎反馈——你可以在 [Linkerd Slack](https://slack.linkerd.io/) 上找到 `@flynn`。

---

## 总结

- **先说边界：这篇文章教不会你 GitOps**。作者明确说了，练习无可替代；文章的价值在于让你在练习时少踩坑，而不是省掉练习。
- **Flux 的单向性是设计选择，不是能力缺失**。允许仓库被集群反写，等于放弃「Git 是唯一事实来源」这个前提，因此当 Flagger 回滚导致 Git 与集群失配时，正确的做法是补一次提交，而不是让工具去改写历史。
- **依赖图是这套方案的核心抽象**。你只声明「谁依赖谁」，Flux 负责拓扑排序与并行；`apps` 只列 `flagger` 和 `ingress-nginx` 两个叶子依赖，就是这种写法的典型收益。
- **渐进式发布的可靠性取决于流量切换组件的能力**。Flagger 本身不搬流量，Linkerd 目前只能通过 SMI TrafficSplit 参与，HTTPRoute 支持有限，这直接决定了 A/B 测试在 Linkerd 下暂时做不了。
- **排查 Canary 要看权重，不要看副本数**。`face`、`face-primary`、`face-canary` 三套 Service 与两套 Deployment 在发布期间同时存在，光看 Pod 数量只会得出错误结论。
- **轮询与手动 reconcile 是一对配套机制**。日常慢一点无所谓，开发时要显式 `flux reconcile --with-source`，并且记住它不递归，二级仓库要单独指定命名空间。
