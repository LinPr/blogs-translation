# KoolKits：重新发明 Kubernetes 调试镜像

> 原文标题：KoolKits – Kubernetes debugging re(image)ined
> 原文链接：https://www.cncf.io/blog/2022/03/25/koolkits-kubernetes-debugging-reimageined/
> 发布日期：2022-03-25
> 原文作者：Tom Granot

---

## 核心要点

- KoolKits 是给 `kubectl debug` 用的「调试专用」临时容器镜像，按语言分 JVM、Node、Python 三套，全部基于 `ubuntu:20.04`。
- 它解决的是生产镜像「瘦身」带来的反噬：Alpine、distroless 镜像为了缩短拉取时间剥掉了几乎所有工具，连 shell 都可能没有。
- 三个语言版本分别是 AdoptOpenJDK 17.0.2（含 Maven 3.8.4）、Node 16.13.1、Python 3.10.2，各自带 `jabba` / `nvm` / `pyenv` 便于切换运行时版本。
- 镜像体积大是刻意的取舍：只需拉取一次、常驻集群 registry，之后按需启动，不追求持续拉取的效率。
- KoolKits 用「临时容器加入同一进程命名空间」绕开了对生产镜像改造的需求，但断点、状态修改、敏感数据暴露这三类风险依然存在。

## 导读

生产镜像越做越薄，出事时却越难查——这是云原生环境里一个结构性矛盾。KoolKits 的思路是：生产镜像继续薄，调试能力通过 `kubectl debug` 拉一个「电池全含」的临时容器补进来，让它与原容器共享进程命名空间。文章解释了为什么需要这么做、为什么最终选择了体积庞大的 Ubuntu 基础镜像而不是 Alpine、以及不同语言镜像里都塞了什么。读完你能判断这套镜像适不适合自己的集群，也能理解「不要为了调试而改造生产镜像」这条边界在哪里。

---

[KoolKits（Kubernetes toolkits）](https://github.com/lightrun-platform/koolkits)是一组高度预设立场（highly-opinionated）、按语言区分、开箱即用的调试容器镜像。说白了，它们就是你在一次艰难排查中、面对一个陌生 shell 时，最想在生产 Pod 里装上的那一堆东西。

如果你更习惯看视频而不是读文字，我们做了一个两分钟的项目介绍。

先给一点背景：这些容器镜像是为新的 [`kubectl debug` 特性](https://kubernetes.io/docs/tasks/debug-application-cluster/debug-running-pod/#ephemeral-container)准备的，该特性会拉起[临时容器（Ephemeral containers）](https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/)来做交互式排障。一个 KoolKit 会被 `kubectl debug` 拉取、作为容器在你的 Pod 里启动，并且能够访问与原容器相同的进程命名空间。

由于生产容器通常[**相当贫瘠**](https://cloud.google.com/architecture/best-practices-for-building-containers#remove_unnecessary_tools)，用 KoolKit 意味着你可以**拿专业工具来排障**，而不必依赖当初构建生产镜像的人出于慷慨（或者疏忽）留下的那点东西。

> 💡 **译注**：临时容器（Ephemeral Container）与普通的 sidecar 有本质区别：它不能声明端口、资源需求，也不支持探针，更不能用于常规工作负载——因为它存在的唯一目的就是排障，所以它的生命周期语义被刻意设计成「不可重启、不进调度决策」。这也解释了为什么 KoolKits 的镜像体积可以放任变大：临时容器是手动触发、按需拉取的一次性对象，它不参与每次 Pod 启动的拉取路径，自然也不会拖慢滚动发布。

每套 KoolKit 里的工具都经过仔细挑选，关于整个项目背后的动机你可以[在下面读到更多](https://lightrun.com/debugging/koolkits-debugging-toolkits-for-kubernetes/#the-motivation-behind-koolkits)。

如果你只想看看核心内容，可以直接去 GitHub 上看[完整项目](https://github.com/lightrun-platform/koolkits)。

下图是 `kubectl debug` 与 KoolKit 的配合方式：

{{< figure src="/images/posts/cncf/200-koolkits-kubernetes-debugging-reimageined/01-ephemeral-debug.svg"
    caption="kubectl debug 把 KoolKit 镜像拉成 Pod 内的临时容器，与该 Pod 原有容器共享进程命名空间，因此调试工具能直接看到目标进程。" >}}

## 调试 Kubernetes 很难

想搞清楚一个 Kubernetes Pod 内部究竟发生了什么，并不简单：

**多实例（也就是网络地狱）**——要有效调试一个基于 Kubernetes 的应用，你需要能访问同一应用在多个 Pod/节点上的多个副本，以及运行在不同 Pod/节点上的多个应用。想拿到那个执行了你关心的那段代码的具体应用实例的 shell 并调试它，你得先在一堆实例里认出它，而且即便如此，由于 shell 是一对一的，你仍被限制在某个特定 Pod 里。

**镜像里没有工具、也没有基础设施**——云原生世界的最佳实践是交付「瘦镜像」，即尽可能不含冗余的容器基础镜像，以保证拉取速度。但这也意味着许多容器缺少基础工具——[有些基本上什么都没有，连 shell 都没有](https://github.com/GoogleContainerTools/distroless)——这使得在 shell 层面调试几乎不可能。

**下断点可能引发级联故障**——一般来说，分布式应用倾向于构造互相依赖的服务：一个 Web 服务依赖某个 bootstrap 服务，另一个服务调用这个 Web 服务因而依赖它，如此层层展开。如果一个服务挂了，所有依赖它的服务也会挂。当我们在一个被其他服务依赖的服务里下断点时，就有级联故障的风险——一个服务杀死了依赖它的服务，那个服务又杀死了依赖它的服务，如此传递。

**调试会改变状态**——使用调试器，你可以修改应用里的各种值、改变状态。对于本应排除任何内部干预的生产应用，这可能造成灾难性后果——所有状态变更都应当通过外部输入以及对输入施加的逻辑来发生，而不是由开发者干预应用产生。

**隐私考量**——市面上大多数工具并不阻止开发者接触到私密、敏感的数据。相反，开发者可以在允许他们看到信用卡信息、个人健康数据等位置下断点。

这个领域的工具本身也差强人意——那些把本地环境连到远程集群用于开发的工具，通常只允许你在任意时刻处理一个服务：你能连上远程服务，但一次只能开发一个。此外，服务网格排障工具依赖……嗯，依赖服务网格，而如今并非所有集群都有服务网格。

## KoolKits 背后的动机

我们很早就意识到，用对的工具打出一记重拳，是排障开发者的一大力量来源——于是我们想着总得找办法回馈社区，KoolKits 的点子就这么来了。

让我们深入说说 KoolKits 为什么相当有用：

如前面提到的，有一条[广为人知的 Kubernetes 最佳实践](https://cloud.google.com/blog/products/containers-kubernetes/kubernetes-best-practices-how-and-why-to-build-small-container-images)：应当构建**小**的容器镜像。这有几个合理的理由：

1. 构建镜像消耗的资源更少（也就是 CI 时长更少）
2. 拉取镜像耗时更短（毕竟谁会愿意为这么大的入口流量付费呢？）
3. 东西越少，暴露给安全漏洞的攻击面就越小——尤其是在[连空操作的日志记录都不再安全的](https://en.wikipedia.org/wiki/Log4Shell)今天

而且已经有很多现成工具能帮你轻松做到这一点：

1. [Alpine Linux](https://hub.docker.com/_/alpine)基础镜像非常小
2. [Distroless Docker 镜像](https://github.com/GoogleContainerTools/distroless)更进一步，除运行时之外的东西全部移除
3. [Docker 多阶段构建](https://docs.docker.com/develop/develop-images/multistage-build/)有助于产出瘦身的最终生产镜像

问题始于你想调试这些容器内部发生的事情时。使用小的生产镜像，你同时放弃了一大批在理清应用问题时**无价**的工具。

而使用 KoolKit，你既能享受小生产镜像的好处，又不必在工具质量上妥协——每套 KoolKit 都包含针对其所代表运行时的精选工具，外加一套更通用的 Linux 系统工具。

*附注：KoolKits 受到 [`kubespy`](https://github.com/huazhihao/kubespy) 和 [`netshoot`](https://github.com/nicolaka/netshoot) 的启发。*

## 一些考量

在构建这些镜像的过程中我们做了不少决策，下面列出我们考虑过的一些点。

### 镜像体积

KoolKits 的 Docker 镜像往往……呃，相当**大**。

KoolKits 的定位是下载一次、留在集群的 Docker registry 里，之后按需立刻启动为容器。既然它们不用于持续拉取，又既然它们本该塞满好东西，这就是我们愿意承受的副作用。

### 使用 Ubuntu 基础镜像

难以做出真正精简的镜像，部分原因是我们决定以完整的 Ubuntu 20.04 系统作为每套 KoolKit 的基础。这主要源于我们想复刻你本地调试时所用的同一套环境，把它搬进集群。

举例来说，这意味着不必为了 Ubuntu 里你习惯的那些包，去将就 Alpine 的替代品。实际上，这意味着我们有办法把**没有 Alpine 版本**的工具塞进每套 KoolKit。

### 使用语言版本管理器

每套 KoolKit 都尽可能使用语言版本管理器，而不是依赖语言专属的发行版。这么做是为了让你能方便地安装更早的运行时版本，也为了让你可以随意在运行时版本之间切换（比如只为拿到某些仅存在于特定运行时版本的工具），按需而行。

## 可用的 KoolKits

仓库里每个文件夹都包含该 KoolKit 背后的 Dockerfile，以及一段关于该调试镜像的简短说明。所有 KoolKit 都基于 [`ubuntu:20.04`](https://hub.docker.com/layers/ubuntu/library/ubuntu/20.04/images/sha256-57df66b9fc9ce2947e434b4aa02dbe16f6685e20db0c170917d4a1962a5fe6a9?context=explore) 基础镜像，因为真实的人需要真实的 shell。

可用的 KoolKits 列表：

1. [`koolkit-jvm`](https://github.com/lightrun-platform/koolkits/blob/main/jvm/README.md)——AdoptOpenJDK 17.0.2 及相关工具（包括用于便捷版本管理的 `jabba`，以及 Maven 3.8.4）
2. `koolkit-node`——Node 16.13.1 及相关工具（包括用于便捷版本管理的 `nvm`）
3. [`koolkit-python`](https://github.com/lightrun-platform/koolkits/blob/main/python/README.md)——Python 3.10.2 及相关工具（包括用于便捷版本管理的 `pyenv`）

注意你不必自己构建它们——所有 KoolKits 都公开托管在 [Docker Hub](https://hub.docker.com/repository/docker/lightruncom/koolkits) 上，免费使用。

## 即将推出的 KoolKits

- 一套全新的、基于 Go 1.17.7 的 KoolKit
- JVM KoolKit——支持 [`jvm-profiler`](https://github.com/uber-common/jvm-profiler)、[`jHiccup`](https://github.com/giltene/jHiccup)
- Node.js KoolKit——支持 [`llnode`](https://github.com/nodejs/llnode)、[`thetool`](https://github.com/sfninja/thetool)
- Python KoolKit——支持 [`vardbg`](https://github.com/CCExtractor/vardbg)、[`memprof`](https://github.com/jmdana/memprof)

## 参与贡献

我们非常乐意把遗漏的工具加进任何镜像——直接[提一个 pull request](https://github.com/lightrun-platform/koolkits/pulls)或[开一个 issue](https://github.com/lightrun-platform/koolkits/issues)来建议即可。

KoolKits 由 Lightrun 创建——一个开发者可观测性平台。借助 Lightrun，开发者可以实时地向本地或生产环境中运行的应用添加新的只读日志、指标和追踪，而无需重新部署或停止应用。Lightrun 开箱即用地支持 Kubernetes，无需端口转发或服务网格之类的奇技淫巧，就能做多 Pod、多集群调试。[今天就在你的 IDE 里免费获取 Lightrun。](https://lightrun.com/?utm_source=cncf&utm_medium=article&utm_campaign=koolkits)

## 总结

- **KoolKits 补的是「瘦镜像」的另一半**：生产镜像继续追求小，调试能力通过临时容器外挂进来，两者不再互斥。
- 关键机制是 `kubectl debug` + 临时容器 + 共享进程命名空间：镜像本身不需要被改造，KoolKit 也不必常驻运行，用完即弃。
- 体积是明确的取舍而非缺陷：官方按「下载一次、留在 registry」的用法设计，因此选择了完整的 `ubuntu:20.04` 而非 Alpine，代价是镜像大、拉取慢——如果集群节点频繁驱逐本地镜像，这个代价会被放大。
- 版本管理器（`jabba` / `nvm` / `pyenv`）让同一套镜像能覆盖多个运行时版本，比给每个版本各做一个镜像更划算。
- 容易踩的坑：断点与状态修改在生产环境可能引发级联故障，调试工具也可能让开发者直接看到敏感数据；KoolKit 只解决了「工具够不够」，并没有解决「该不该在生产上动手」。
