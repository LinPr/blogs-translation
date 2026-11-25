# 用 Kubernetes 驾驭 Wercker 的自动化平台

> 原文标题：Steering an Automation Platform at Wercker with Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/07/automation-platform-at-wercker-with-kubernetes/
> 发布日期：2016-07-15
> 原文作者：Andy Smith（Wercker）

---

## 核心要点

- Wercker 用 Kubernetes 调度每天数百万个执行用户 CI/CD 作业的容器，绝大多数生命周期等同于一次构建、测试或部署的耗时。
- 集群按信任边界切成三层：跑基础设施的 Patrician 节点、跑不可信公开作业的 Peasant 节点，以及普通的 Controller 节点。
- 最重的 API 用法是「动态 Pod」：worker pod 从队列取到作业描述后，现造一个 runner pod，跑完即销毁。
- 入口流量走 Kubernetes 的 Ingress，NetScaler 之外的读写路径全部通过服务自注册接进前端。
- 作者当时期待 1.3 的 Pet Sets 与 Init Containers 来优化有状态与初始化流程，并看好 Minikube 改善本地开发体验。

## 导读

这篇文章回答的是一个很具体的问题：一个多租户的容器化 CI/CD 平台，怎么在 Kubernetes 上既跑得动又隔离得住。Wercker 的答案是把节点按信任等级分层，再把每个用户的每一次构建都做成一个一次性 Pod，从而把「不可信代码」关在最小的爆炸半径里。文中没有复杂配置，更多是设计取舍的说明，读完后你能理解为什么后来 Kubernetes 需要 Job、Namespace 和网络策略这类原语，也能看清 2016 年 Ingress 的成熟度处在什么位置。

---

在 [Wercker](http://wercker.com/)，我们运行着数百万个容器来执行用户的 CI/CD 作业。其中绝大多数都是短命的，只活到构建、测试与部署跑完为止；剩下的也一样短命——我们不都是如此吗——只是通常活得稍久一点，用来跑我们自己的基础设施。因为要在许多节点上跑许多容器，我们需要一个高度可扩展的调度器来让日子好过一点，于是决定落地 Kubernetes。

Wercker 是一个以容器为中心的自动化平台，帮助开发者构建、测试和部署他们的应用。我们支持任意多条流水线，从构建代码、测试微服务之间的 API 契约，到把容器推到镜像仓库，再部署到各种调度器上。所有这些流水线作业都跑在 Docker 容器里，而每一个产物本身也可以是一个 Docker 容器。

当然，我们也用 Wercker 来构建 Wercker，并把它自己部署到 Kubernetes 上。

**概览**

由于我们是一个用来运行多服务云原生代码的平台，我们在隔离上做了很多设计决策。最底层我们用 [CoreOS](http://coreos.com/) 和 [cloud-init](https://coreos.com/os/docs/latest/cloud-config.html) 引导一个由异构节点组成的集群，我把这些节点命名为 Patrician、Peasant，另外还有一类没有酷名字、就叫 Controller 的控制节点。也许我们该改叫 Constable 的。

Patrician 节点是我们大部分基础设施运行的地方。这些节点有合适的网络接口，既能与后端服务通信，也能被各种负载均衡器路由到。日志在这里聚合后再发往日志服务，此外还有大量用于上报和处理作业运行结果的微服务，以及大量处理 API 调用的微服务。

光谱的另一端是 Peasant 节点，公开作业在这里运行。公开作业由 worker pod 组成：它们从作业队列里读取任务，并动态生成新的 runner pod 来执行作业。作业本身是我们开源 [CLI 工具](http://github.com/wercker/wercker)的一次实例化——就是你在装好 Docker 的笔记本上能跑的那一个。这些节点对其余基础设施的访问非常受限，而作业自身运行的容器则被隔离得更彻底。

Controller 就是控制器，我打赌我们的 Controller 和你的长得一模一样。

{{< figure src="/images/posts/kubernetes/083-automation-platform-at-wercker-with-kubernetes/01-compare-nodes.svg" caption="两类节点的分工本质上是信任边界：Patrician 承载平台自身的有状态服务，Peasant 只跑用户提交的公开作业，因此前者的网络可达性远高于后者。" >}}

**动态 Pod**

我们对 Kubernetes API 最重的使用，毫无疑问就是「动态创建 Pod」这套系统，它充当实际作业执行的运行时环境。从队列里取出作业描述之后，我们定义一个包含全部相关环境的新 Pod：检出代码、管理缓存、执行作业、上传产物都在里面完成。我们启动这个 Pod，监控它的进度，并在作业结束时销毁它。

> 💡 **译注**：为什么是「动态造 Pod」而不是「复用一批常驻容器」？因为 CI/CD 作业的环境几乎不可预知——不同语言、不同依赖、不同工具链，复用容器会让上一次作业的残留状态污染下一次构建。用一次性 Pod 换来的好处是环境天然干净、隔离边界与 Pod 边界重合；代价是每次都要付镜像拉取与 Pod 启动的延迟，并且必须把产物推到外部存储，否则 Pod 一销毁结果就没了。这条路子后来被 Job、以及各种基于 Job 的自定义控制器继承了下来。

**Ingress**

为了给 HTTP API 调用提供后端，并允许 handler 自行注册，我们用了 Kubernetes 里的 Ingress 机制。它的配置过程算不上最清晰，但把 [nginx 示例](https://kubernetes.io/blog/2016/03/kubernetes-1-2-and-simplifying-advanced-networking-with-ingress/)读得足够透之后，我们最终到达了一个不错的状态：把服务接到前端变得很容易。

**1.3 即将带来的特性**

虽然我们总体上把所有 Pod 和容器都当成一次性的，并且预期失败后会快速重启，但我们仍然期待 Pet Sets 与 Init Containers，用它们来优化部分流程。我们也很高兴看到 [Minikube](https://github.com/kubernetes/minikube) 的官方支持逐步成形，它改善了我们的本地测试与开发。

**结论**

Kubernetes 帮我们省掉了「在许多节点上管理许多许多容器」这件并不简单的事。它提供了健壮的 API 与工具来审视这些容器，并内置了大量对日志、指标、监控与调试的支持。仅服务发现与网络这两项就为我们省下了大量时间，让开发速度大幅提升。

Cheers to you Kubernetes，继续保持 :)

## 总结

- 分层的核心不是性能而是信任：Patrician 承载有状态的后端与日志，Peasant 只跑用户提交的不可信作业，这样一次恶意构建最多只能影响一个已经极度受限的节点。
- 「一次作业一个 Pod」把生命周期问题变成了调度问题：不需要回收复用容器，不需要清理残留状态，代价是 Pod 的创建延迟与 API Server 压力。
- 这种自建 worker pod + runner pod 的做法，本质上是在 Job/CronJob 出现之前手写了一遍批处理控制器；今天用 Job 加自定义 controller 可以省掉大量样板。
- Ingress 在 2016 年仍需要读示例才能拼出来，说明当时它还是「能用但不友好」的状态，生产接入要有踩坑的心理准备。
- 一次性容器策略的前提是快速重启与队列可重放：作业描述必须自包含，产物必须外置存储，否则 Pod 一销毁结果就没了。
