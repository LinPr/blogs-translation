# 为什么 OpenStack 拥抱 Kubernetes 对两个社区都是好事

> 原文标题：Why OpenStack's embrace of Kubernetes is great for both communities
> 原文链接：https://kubernetes.io/blog/2016/07/openstack-kubernetes-communities/
> 发布日期：2016-07-26
> 原文作者：Martin Buhr（Google）

---

## 核心要点

- Mirantis 宣布重写其私有云平台，把 Kubernetes 作为底层编排引擎——这是 OpenStack 阵营对容器编排之争的一次公开表态。
- 对 OpenStack 用户的价值：滚动升级、版本化、金丝雀发布、自愈基础设施，以及容器化带来的资源效率。
- 对 Kubernetes 用户的价值：借 OpenStack 获得管理虚拟机负载的成熟框架，从而在同一平台上同时管 VM 与容器。
- 云原生的三条判据被明确写出：容器打包、动态调度、微服务化。
- 双方的交汇点是「混合架构」——现实中没有人会一夜之间把所有 VM 换成容器。

## 导读

这篇是 2016 年 7 月的一篇立场文，回答的是「OpenStack 和 Kubernetes 是竞争还是互补」。作者给出的答案很明确：互补。文章从两个方向论证——Kubernetes 能给 OpenStack 带来生命周期管理能力（滚动更新、自愈、金丝雀），OpenStack 能给 Kubernetes 带来管理虚拟机与裸机存储网络的能力。读完之后你会理解为什么此后几年 OpenStack 项目（Magnum、Kolla 等）围绕 Kubernetes 重新组织了自己的定位，也能看清「混合负载」这个说法在 2016 年就已经是行业共识而非事后总结。

---

[Mirantis](https://www.mirantis.com/) 是 [OpenStack](http://stackalytics.com/?release=mitaka) 最大的贡献者。今天它[宣布](https://techcrunch.com/2016/07/25/openstack-will-soon-be-able-to-run-on-top-of-kubernetes/)，将重写自己的私有云平台，改用 Kubernetes 作为底层编排引擎。我们认为这对 OpenStack 和 Kubernetes 两个社区都是向前的一大步。有了 Kubernetes 在底层，OpenStack 用户将获得 Kubernetes 带来的巨大效率、可管理性和弹性，同时让自己的应用更容易采用云原生模式。而 Kubernetes 社区则可以对自己的编排框架选择更有信心，并获得从单一平台同时管理容器与虚拟机两类应用的能力。

**通往云原生之路**

Google 花了十多年时间开发、应用并打磨云原生计算的原则。一个云原生应用应当是：

- **容器打包**的。应用由一组密闭、可复用的单元组成，可跨不同环境迁移；
- **动态调度**的，以获得更高的基础设施效率、更低的运维开销；
- **基于微服务**的。松耦合的组件会显著提升应用整体的敏捷性、弹性和可维护性。

这些原则让我们建成了世界上最大、最高效、最强大的云基础设施，任何人都可以通过 [Google Cloud Platform](http://cloud.google.com/) 使用它。也正是同样的原则，造就了 Linux 容器近来的流行。两年前我们开源 Kubernetes，是为了推动容器以及可扩展的微服务架构应用被广泛采用；最近发布的 [Kubernetes 1.3](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/) 引入了一批特性，用来连接企业负载与云原生负载。我们预计，云原生原则的采用会在 OpenStack 社区内带来同样的收益，并让 OpenStack 与那些拥抱云原生的公有云厂商之间的衔接更顺畅。

**让 OpenStack 变得更好**

我们从企业客户那里听到，他们希望走向云原生的基础设施与应用模式。因此，OpenStack 也朝这个方向移动并不令人意外 [1]——像 [eBay](http://fortune.com/2016/04/23/ebay-parlays-new-age-tools/) 和 [GoDaddy](http://thenewstack.io/tns-analysts-show-95-consider-containerizing-openstack/) 这样的大型 OpenStack 用户，已经把 Kubernetes 作为技术栈的关键组件。Kubernetes 与云原生模式将通过支持滚动更新、版本化以及新组件与新特性的金丝雀发布，改善 OpenStack 的生命周期管理。此外，OpenStack 用户还将受益于自愈的基础设施，这让 OpenStack 更易管理，也更能抵御核心服务和单台计算节点的故障。最后，OpenStack 用户会体会到容器化基础设施带来的开发者效率与资源效率。

**OpenStack 对 Kubernetes 用户同样是好工具**

反过来，把 Kubernetes 纳入 OpenStack，会让 Kubernetes 用户获得一套用于部署和管理虚拟机应用的健壮框架。当用户转向云原生模式时，他们会面临管理混合应用架构的挑战——架构中同时存在虚拟机和 Linux 容器。Kubernetes 与 OpenStack 的组合意味着，他们可以在同一个平台上、用同一套工具做到这一点。

云原生运动的势头正随着 Kubernetes 及相关项目不断增强，我们为此感到兴奋，并期待与 Mirantis 及其合作伙伴 Intel，以及 OpenStack 社区中的其他成员一起，把云原生的好处带给他们的应用与基础设施。

[1] 可以在这里查看 Kubernetes-OpenStack Special Interest Group 的[成立公告](https://kubernetes.io/blog/2016/04/introducing-kubernetes-openstack-sig)，以及 CoreOS CEO Alex Polvi 在最近一次 OpenStack 峰会上关于「OpenStack on Kubernetes」的[精彩演讲](https://www.youtube.com/watch?v=e-j9FOO-i84)。

> 💡 **译注**：这篇短文的真正信息量在标题之外——它把「谁编排谁」这个当时还没定论的问题答了。2016 年两条路线在打架：OpenStack 想用自己的 Nova 管虚拟机、Magnum 管容器；容器阵营则主张所有东西都该被 Kubernetes 调度。Mirantis 选择「OpenStack 跑在 Kubernetes 之上」，等于承认编排层的通用抽象（Pod、Service、控制器）比 IaaS 层的资源抽象更高一层。这也解释了后来 OpenStack 项目的自我定位：IaaS 负责提供裸金属、网络、块存储这些 Kubernetes 自己搞不定的东西，编排则交给 Kubernetes。对读者的实用价值是：判断一个私有云方案是否「云原生」，看它是把 Kubernetes 当成一个受管服务塞进 IaaS，还是把自己的控制面跑在 Kubernetes 上——后者才是这篇文章描述的方向。

## 总结

- 文章的核心判断是分工而非替代：Kubernetes 负责编排与生命周期，OpenStack 负责虚拟机、网络、存储等 IaaS 资源。
- 两个社区各自的收益都很具体：OpenStack 侧拿到滚动更新、自愈与容器效率；Kubernetes 侧拿到管理 VM 负载的成熟框架。
- 「混合架构」是这篇的现实前提——VM 与容器会在很长一段时间里共存，因此需要一个能同时管两者的平台。
- 这是厂商立场文而非技术文档，既没有性能数据也没有迁移路径；引用其结论时要记得作者来自 Google，且当时 Mirantis 的重写尚未落地。
- 文中的链接（TechCrunch 报道、SIG 公告、YouTube 演讲）是追溯这段历史的一手材料，比结论本身更耐读。
