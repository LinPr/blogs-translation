# Dockershim：一段历史背景

> 原文标题：Dockershim: The Historical Context
> 原文链接：https://kubernetes.io/blog/2022/05/03/dockershim-historical-context/
> 发布日期：2022-05-03
> 原文作者：Kat Cosgrove

---

## 核心要点

- Dockershim 在 Kubernetes v1.24 中被移除，这是一项正面改动；社区的困惑与不满主要来自信息传达不清，而不是技术决策本身有问题。
- 根因是历史顺序：Docker Engine 作为容器运行时早于 CRI 出现，且并不兼容 CRI，于是 kubelet 里加了一个 shim 来补缝隙。
- 这个 shim 从来不是长期方案：它给 kubelet 引入了大量不必要的复杂度，导致面向 Docker 的集成实现不一致，维护者负担上升，也与开源中不维护厂商专属代码的原则相悖。
- KEP-2221 提出移除 dockershim，v1.20 正式弃用；随后因社区反应，Docker 与 Mirantis 联合以 cri-dockerd 的形式继续支持这套代码。
- Docker 作为工具和公司都不会消失，Docker 镜像在所有符合 CRI 的运行时上继续可用。
- 时间线是理解这件事的关键：许多今天的用户是在"移除决定"之后才加入的，自然没经历过那些让 dockershim 成为必要的选择。

## 导读

Dockershim 被移除时，社区里出现过相当程度的恐慌，其中大部分源于上下文缺失：为什么 kubelet 里会有这么一块对接 Docker 的代码，又为什么非删不可。这篇文章把时间线倒回 Kubernetes 早期——只有一个运行时、CRI 尚未诞生、用户开始要求可选择性——再解释 shim 如何作为权宜之计被塞进 kubelet，最后如何因维护成本与开源理念而走向移除。它同时是官方的一次复盘：作者明确承认当年弃用公告的沟通做得不好。读完你会明白这不是"Docker 被抛弃"，而是一次为开放标准付账的架构清理。

---

Dockershim 已随 Kubernetes v1.24 被移除，这对项目而言是一项积极的举措。不过，无论在社会层面还是软件开发层面，上下文对于完整理解一件事都很重要，因此这值得更深入地回顾。伴随 Kubernetes v1.24 中对 dockershim 的移除，我们看到社区里出现了一些困惑（有时甚至到了恐慌的程度）以及对这一决定的不满，很大程度上是因为围绕这次移除缺少上下文。把 dockershim 从 Kubernetes 中弃用并最终移除的决定，并不是仓促或轻率做出的。但它酝酿得太久了，以至于今天许多用户加入项目的时间都晚于这个决定，更不用说晚于那些最初让 dockershim 成为必要的选择了。

那么，dockershim 到底是什么，它为什么要消失？

在 Kubernetes 的早期，我们只支持一种容器运行时，那就是 Docker Engine。那时候外面其实没有太多其他选择，而 Docker 是与容器打交道的主流工具，所以这并不是一个有什么争议的选择。后来，我们开始加入更多容器运行时，比如 rkt 和 hypernetes，情况变得很清楚：Kubernetes 用户希望能自己挑选最适合的运行时。于是 Kubernetes 需要一种方式，让集群运维者能灵活使用他们选定的任意运行时。

[容器运行时接口](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/)（CRI）的发布就是为了提供这种灵活性。CRI 的引入对项目和用户来说都是好事，但它确实带来了一个问题：Docker Engine 作为容器运行时的使用早于 CRI，而 Docker Engine 并不兼容 CRI。为解决这个问题，我们引入了一个小小的软件 shim（dockershim），作为 kubelet 组件的一部分，专门用来填补 Docker Engine 与 CRI 之间的缝隙，让集群运维者基本可以不受打扰地继续把 Docker Engine 当作容器运行时使用。

> 💡 **译注**：为什么"早于 CRI"会造成这么大的麻烦？CRI 定义的是一套 gRPC 接口（`RuntimeService` 与 `ImageService`），kubelet 只认这套契约。Docker Engine 的 API 是自己的 HTTP API，语义、对象模型、镜像命名规则都与 CRI 不同——比如 CRI 里的 Pod 是一个 sandbox 概念，而 Docker 里没有对应物。所以 shim 并不是简单地转发请求，它要做概念映射：把 sandbox 翻译成"pause 容器"，把 CRI 的镜像引用翻译成 Docker 的引用格式，还得处理 cgroup 驱动、日志格式、exec/attach 的流式语义。每加一个新特性（比如新的日志驱动、新的 cgroup v2 行为），都要在 shim 里再做一遍翻译。这就是"权宜之计变成长期负债"的典型形态。

![两条路径对比：移除前 kubelet 内置 dockershim 负责把 CRI 调用翻译成 Docker Engine 的 API；移除后 kubelet 只认 CRI，containerd 与 CRI-O 原生实现，需要继续用 Docker Engine 时才额外引入 cri-dockerd。](/images/posts/kubernetes/429-dockershim-historical-context/01-runtime-path.svg)

然而，这个小软件 shim 从来就不是为了成为永久方案而存在的。在数年时间里，它的存在给 kubelet 本身引入了大量不必要的复杂度。由于这个 shim，一些集成在 Docker 上的实现并不一致，导致维护者的负担增加，而维护厂商专属代码也不符合我们的开源理念。为了减少这种维护负担，并转向一个更协作、支持开放标准的社区，[KEP-2221 被提出](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2221-remove-dockershim)，建议移除 dockershim。随着 Kubernetes v1.20 的发布，弃用正式生效。

我们在这件事的沟通上做得并不好，不幸的是，弃用公告在社区里引发了一些恐慌。围绕"这对 Docker 这家公司意味着什么"、"Docker 构建的容器镜像还能不能跑"、"Docker Engine 到底是什么"的困惑，在社交媒体上引发了一场大火。这是我们的错；当时我们应该更清楚地说明发生了什么以及为什么。为了应对这一点，我们发布了一篇[博客](https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/)和配套的 [FAQ](https://kubernetes.io/blog/2020/12/02/dockershim-faq/)，以缓解社区的恐惧，并纠正一些关于 Docker 是什么、容器在 Kubernetes 里如何工作的误解。出于社区的关切，Docker 与 Mirantis 共同同意以 [cri-dockerd](https://www.mirantis.com/blog/the-future-of-dockershim-is-cri-dockerd/) 的形式继续支持 dockershim 代码，让你在需要时仍可把 Docker Engine 用作容器运行时。而对于想尝试 containerd 或 cri-o 等其他运行时的用户，我们也[编写了迁移文档](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/change-runtime-containerd/)。

后来我们[对社区做了调研](https://kubernetes.io/blog/2021/11/12/are-you-ready-for-dockershim-removal/)，[发现仍有许多用户存有疑问和顾虑](https://kubernetes.io/blog/2022/01/07/kubernetes-is-moving-on-from-dockershim)。作为回应，Kubernetes 维护者与 CNCF 承诺通过扩充文档和其他项目来解决这些问题。事实上，这篇博客本身就是这个项目的一部分。如今已有这么多终端用户成功迁移到了其他运行时，加上文档的改进，我们相信现在每个人都有一条铺好的迁移之路。

Docker 不会消失，无论是作为工具还是作为公司。它是云原生社区和 Kubernetes 项目历史中重要的一部分。没有他们，我们不会走到今天。话虽如此，从 kubelet 中移除 dockershim 最终对社区、生态、项目乃至整个开源世界都是好事。这是让我们所有人聚在一起支持开放标准的一个机会，我们很高兴能在 Docker 和社区的帮助下这样做。

---

## 总结

- **这是一次技术债清理，不是对 Docker 的否定**：被移除的是 kubelet 里那块把 Docker Engine 的私有 API 翻译成 CRI 的适配代码，镜像格式、Dockerfile、镜像仓库流程都不受影响。
- **"shim 从来不是长期方案"是理解整件事的关键**：它诞生于 CRI 出现之后、Docker 尚不兼容 CRI 的时间窗口，作用是不让用户被打断；一旦 CRI 生态成熟，它的存在就只剩成本。
- **官方在这里做了明确复盘**：v1.20 的弃用公告沟通不到位，才导致了 2020 年底那场"Kubernetes 要抛弃 Docker 了"的误解，后续的博客、FAQ、调研与 cri-dockerd 都是补救措施。
- **cri-dockerd 是留给"必须用 Docker Engine"场景的出口**：它把原来在 kubelet 内部的 shim 拆成独立进程，由 Docker 与 Mirantis 继续维护，而不是 Kubernetes 继续背着。
- **对今天的升级者的实际含义**：判断节点运行时、检查是否存在对 Docker Engine 的隐式依赖（Pod 里执行 `docker` 命令、私有仓库配置等），再选择迁移到 containerd / CRI-O 或改用 cri-dockerd。
- 一句话概括：dockershim 的移除是"当年那个权宜之计到期了"，而不是"Docker 不能用了"。
