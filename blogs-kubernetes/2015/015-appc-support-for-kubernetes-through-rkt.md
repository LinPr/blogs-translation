# 通过 RKT 为 Kubernetes 引入 AppC 支持

> 原文标题：AppC Support for Kubernetes through RKT
> 原文链接：https://kubernetes.io/blog/2015/05/appc-support-for-kubernetes-through-rkt/
> 发布日期：2015-05-00

---

## 核心要点

- Kubernetes 合入了一个 pull request，为社区加上 appc 容器规范支持，落地形式是 CoreOS 的 rkt 运行时。
- 官方明确表态：Docker 会被无限期支持，且仍是默认运行时，新增 rkt 不是替代关系。
- 真正的收益是选择权——按工作负载挑运行时、换运行时不必重建集群，甚至在同一集群里混用不同运行时。
- appc 当时只是由 CoreOS 发起的新规范，作者看中的是它在安全与性能上的潜力，而不是当下的成熟度。

## 导读

2015 年 5 月，Kubernetes 接受了一个让容器运行时变成"可替换件"的 pull request：通过 CoreOS 的 rkt 支持 appc 规范。这篇短文回答的是「已经支持 Docker 了，为什么还要再接一个运行时」。结论并不是二选一：Docker 的地位不变，appc 带来的是选择权和潜在的安全、性能能力。读完这篇，你能理解 Kubernetes 为什么从一开始就把运行时与编排器刻意解耦，以及这种解耦在几年后为何会被固化成 CRI 这样一层标准接口。

---

本文原文发表于 2015 年，已超过一年，内容可能已过时。请在阅读时确认页面信息是否仍然正确。

> 原文作者：Craig McLuckie（Google）
> 原文日期：2015 年 5 月 4 日，星期一

我们最近刚接受了 Kubernetes 项目的一个 pull request，为 Kubernetes 社区加上 appc 支持。appc 是由 CoreOS 发起的一项新的开放容器规范，通过 CoreOS 的 rkt 容器运行时来支持。

对 Kubernetes 项目和更广泛的容器社区而言，这是重要的一步。它为容器世界带来了灵活性与选择，也为 Kubernetes 开发者承诺了一些颇具吸引力的新安全与性能能力。

基于容器的运行时（如 Docker 或 rkt）一旦配上智能的编排技术（如 Kubernetes 和/或 Apache Mesos），就构成了对开发者构建与运行应用方式的一次真正颠覆。虽然这些配套技术还相对年轻，但它们确实承诺了一些非常强大的新方式，用来组装、部署、更新、调试和扩展解决方案。我相信世界还没有感受到容器的全部潜力，接下来几年会格外令人兴奋！正因如此，出现多个属性不同、目的不同的项目是合理的；根据某个具体应用的需求，把不同的部件（无论是容器运行时还是编排器）插接在一起，也是合理的。

Docker 在让容器技术民主化、让外部世界都能用上容器这件事上做得非常出色，我们期望 Kubernetes 无限期地支持 Docker。CoreOS 也已经在 rkt 上做了有意思的工作，打造出一个优雅、干净、简单且开放的平台，具备一些确实有趣的属性。它看起来已经准备好为容器提供一个安全且高性能的运行环境。Kubernetes 团队与 CoreOS 的 appc 团队已经合作了一段时间，从很多方面看，他们设计 rkt 时就是把它当作 Kubernetes 的一个简单、可插拔的运行时组件来考虑的。

真正好的一点是：有了 Kubernetes，你现在可以根据工作负载的需求挑选最适合自己的容器运行时，可以在不替换集群环境的情况下更换运行时，甚至可以在同一个集群里让应用的不同部分跑在不同的容器运行时上。多一种选择，最终只会让终端开发者受益。

下图示意这一版改动在架构上的落点——运行时从"唯一实现"变成"节点侧的可替换组件"：

![Pod spec 仍然只描述应用本身，kubelet 按节点配置选择运行时，Docker 与 rkt 并排存在；换运行时不需要重建集群。](/images/posts/kubernetes/015-appc-support-for-kubernetes-through-rkt/01-pluggable-runtime.svg)

> 💡 **译注**：为什么"多接一个运行时"值得专门写一篇博客？因为在 2015 年，容器运行时在 Kubernetes 里并不是一个抽象层，而是硬编码在 kubelet 里的实现细节。这次改动第一次把"运行时"变成了一个可装配点，也迫使代码里出现"运行时接口"的雏形——一年半后 Kubernetes v1.5 引入 CRI（Container Runtime Interface），把这种插拔关系固化成 gRPC 接口。代价是 rkt 本身没能走远：项目在 2019 年被归档，其集成也随之中止，但"编排器不该绑定某一个运行时"这个结论留了下来，dockershim 在 v1.24 被移除正是同一逻辑的延续。

- [←上一篇](https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_29/)
- [下一篇→](https://kubernetes.io/blog/2015/05/kubernetes-release-0160/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **这不是 Docker 与 appc 的二选一**。文章反复强调 Docker 会被无限期支持，新增支持只是让 Kubernetes 在中立性上前进一步。
- **抽象的价值在于组合**。同一集群内混用运行时、按工作负载选运行时、不重建集群就换运行时——这三条能力只有在运行时被视为可插拔组件时才成立。
- **当时 appc 的卖点是"承诺"而不是"现状"**。作者自己也说这些配套技术还很年轻，选择 appc 是押注它的安全与性能设计，不是因为生态更成熟。
- **教训在后续几年才显现**：接口抽象（后来的 CRI）活了下来，具体实现（rkt）没有；把可替换点设计成标准接口，比绑定某个"更好的运行时"更持久。
