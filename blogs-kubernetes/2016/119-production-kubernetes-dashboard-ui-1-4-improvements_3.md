# 为生产环境改进 Kubernetes Dashboard：1.4 版本 UI 做了什么

> 原文标题：How we improved Kubernetes Dashboard UI in 1.4 for your production needs​
> 原文链接：https://kubernetes.io/blog/2016/10/production-kubernetes-dashboard-ui-1-4-improvements_3/
> 发布日期：2016-10-03
> 原文作者：Dan Romlein（Apprenda）

---

## 核心要点

- 1.4 版 Dashboard 为集群中所有工作负载加上实时 CPU 与内存使用曲线，这是 Web UI 相对 CLI 的天然优势。
- 展示对象从工作负载扩展到 Service、Ingress、PersistentVolumeClaim、Secret、ConfigMap，并新增只对集群运维可见的 Admin 区（Namespace、Node、Persistent Volume）。
- 侧边栏导航取代 1.1 的单页堆叠：一级对象（如 Workloads、Services and Discovery）汇总其子对象，未来还能承载聚合数据。
- 日志功能修掉了「日志量一大把系统打崩」的缺陷，并支持按日期查看。
- 版本号从 1.1 直接跳到 1.4，是为了与 Kubernetes 主发行版的版本号对齐。
- 全局创建入口从两个按钮收敛为一个 Create 按钮，官方 logo 也从文字换成 SVG。

## 导读

这篇是 Dashboard 团队在 Kubernetes 1.4 发布时的一次阶段性复盘：为什么一个「官方 Web UI」值得存在，以及它在三个月里补上了哪些生产环境真正需要的东西。结论是 Dashboard 的定位不是替代 kubectl，而是补上 kubectl 缺的两块——同时看多个资源的上下文感，以及监控与排障时的可视化。读完你能知道 1.4 具体加了哪些资源类型和交互，也能理解当时团队在「给新手做引导」和「给运维做工具」之间的取舍，以及侧边栏这种信息架构为什么难做。

---

上周 [Kubernetes 1.4](https://kubernetes.io/blog/2016/09/kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere/) 发布，Dashboard——Kubernetes 的官方 Web UI——也随之带来了一批令人兴奋的更新与改进。过去三个月对 Dashboard 团队来说是忙碌的三个月，我们很高兴在这里分享这些努力最终落成的特性。如果你还不熟悉 Dashboard，[GitHub 仓库](https://github.com/kubernetes/dashboard#kubernetes-dashboard)是很好的起点。

在拆开这些新特性之前，先快速回顾一下：Dashboard 最初于 2016 年 3 月发布。它整个生命周期的关注点之一一直是「上手体验」——对 Kubernetes 新手来说，它没那么令人生畏；并且通过一次展示多个资源，它补上了 [kubectl](https://kubernetes.io/docs/user-guide/kubectl-overview/)（CLI）所缺少的上下文感。但在最初那个版本之后，产品团队意识到，一味为初学者做打磨其实是操之过急了：Dashboard 还有一些根本性的产品需求没有满足，而只有满足了这些需求，它才可能有一个真正高效的、能引导新用户的 UX。这就成了本次发布的使命：通过展示更多资源、发挥 Web UI 在监控与排障上的长处，并用对用户友好的方式把这一切组织起来，从而缩小 Dashboard 与 kubectl 之间的差距。

**监控图表**

实时可视化是 UI 相对 CLI 的一项优势，1.4 里我们很高兴把这项能力用上：为集群中运行的所有工作负载引入实时的 CPU 与内存使用曲线。尽管第三方监控方案已经很多，Dashboard 至少应该在这个方向上提供一些开箱即用的基础功能。图表路线图上的下一步是延长曲线所代表的时间跨度、增加下钻能力以呈现更多细节，以及改善在不同图表之间关联数据的体验。

> 💡 **译注**：这里的曲线不是 Dashboard 自己算出来的，它读的是集群里指标采集组件上报的数据——2016 年的标准做法是部署 Heapster（后来被 metrics-server 取代）。也就是说「装了才有图，没装就是空白」，Dashboard 只负责把已有的指标画出来。理解这一点很重要：Dashboard 的监控能力上限，取决于集群里指标管道铺到了什么程度。

[](https://lh5.googleusercontent.com/q2xNqiQkdcaAY9UdAlxXJkhofpb-AwMKoxE8Jdd3qRB0v8qffi4_s8GUaszmYGclNemAWCrEmbTqegKPfRoUgYHy9aRAYILXqRX1BCdLBQCUGHd-Euv0PuT5VI9viT3iSXBRHshv)

**日志**

基于对 Kubernetes 的前身 [Borg](https://research.google/pubs/large-scale-cluster-management-at-google-with-borg/) 所做的用户研究，以及社区持续反馈，我们知道日志对用户极其重要。正因如此，我们一直在想办法改进 Dashboard 里的日志功能。这个版本修复了一个「日志量一大就把系统搞崩」的问题，并新增了按日期查看日志的能力。

**展示更多资源**

上一个版本已经把全部工作负载带进了 Dashboard：Pod、Pet Set、Daemon Set、Replication Controller、Replica Set、Service 和 Deployment。到了 1.4，我们在这个集合上又加了 Service、Ingress、PersistentVolumeClaim、Secret 和 ConfigMap。我们还引入了一个「Admin」区，用来放那些与 Namespace 无关的全局对象：Namespace、Node 和 Persistent Volume。等角色（role）功能加上之后，这一区只对集群运维人员展示，而开发者看到的侧边栏会从 Namespace 下拉框开始。

就像把一摞散纸装订成书需要胶水一样，我们得用某种方式给这些资源建立秩序，它们的价值才能真正体现出来——所以 1.4 里我们最想宣布的特性之一，就是导航。

**导航**

在 1.1 里，所有资源只是简单地堆在同一张页面上。侧边栏的引入让你可以快速跳到集群的任意一个方面。走到这个方案，意味着我们花了大量时间思考 Kubernetes 对象的层级结构——这件事很难，因为按设计，这些对象之间的契合方式更像一个活的有机体，而不是一组嵌套的线性关系。我们最终拿到的方案，在「分组带来的组织性」和「保留尽可能多相关信息的鸟瞰视角」之间取得了平衡。侧边栏的设计简单而灵活，以便将来容纳更多资源。它的一级对象（例如 "Workloads"、"Services and Discovery"）会把子对象收拢在下面，未来还会把子对象的聚合数据也放进去。

![导航模型的这次改动是 1.4 的结构性变化：1.1 把所有资源平铺在一页里，1.4 改成按对象归属分组的侧边栏，集群级对象被单独收进 Admin 区。](/images/posts/kubernetes/119-production-kubernetes-dashboard-ui-1-4-improvements_3/01-compare-nav.svg)

[](https://lh4.googleusercontent.com/wam1i4Y3GGLwNFxynWYK17me9UDCaw3yo0dDqqTt7Y79bJ5YK7uHd3yreRnftPOtRkOvo-CjlWNPEx2raBdCN5JTxG2fU3fwqeIPsDaeuqhnWl0IrSYQ32uC7cVt2q51LQNhialX)

> 💡 **译注**：为什么给 Kubernetes 对象做导航层级这么难？因为这些对象之间既有「拥有」关系（Deployment 拥有 ReplicaSet，ReplicaSet 拥有 Pod），又有「引用」关系（Pod 引用 Secret、ConfigMap、PVC），还有完全跨 Namespace、只属于集群的关系（Node、PersistentVolume）。任何一棵树都只能表达其中一种，剩下的靠标签和命名去补。侧边栏能做的只是把这些关系里最常用的那几条抬到一级入口，这也是它必须保持「简单、灵活」的原因。

**更贴近 Material Design**

Dashboard 遵循 Google 的 [Material design](https://material.google.com/) 体系，新 UI 把这些原则的实现打磨得更细：全局创建入口从两个选项收敛为一个初始的 "Create" 按钮；官方 Kubernetes logo 改用 SVG 呈现，而不是纯文字；并引入卡片（card）来更好地归组不同类型的内容（例如在 "Workloads" 页面上，把 Replication Controller 表格和 Pod 表格分开）。Material 针对桌面端企业级软件的设计指引目前还很有限（它更侧重移动优先的场景），所以 UI 的一些方面只能靠我们自己发挥，我们为此与 Google Cloud Platform 的 UX 团队紧密合作——借助他们在「更密集的信息场景下落地 Material」方面的经验。

**示例用例**

为了展示 Dashboard 1.4 的新特性如何让用户在真实世界里过得更轻松，我们设想这样一个场景：

我是一名集群运维人员，一个客户来找我说他们的应用 Kubernetes Dashboard 出现了性能问题。处理这个问题的第一步，是把 Namespace 切到正确的 `kube-system`，看看究竟发生了什么。

进入对应的 Namespace 之后，我打开 Deployment，看有没有什么不对劲的地方。果然，我注意到 CPU 使用量出现了一个尖峰。

我意识到需要对那个应用做一次滚动更新，升到一个能扛住当前明显上涨的请求量的新版本，于是我更新了这个 Deployment 的镜像，随之创建出一个新的 [Replica Set](https://kubernetes.io/docs/user-guide/replicasets/)。

既然这个 Replica Set 已经创建好了，我可以打开它某个 Pod 的日志，确认它已经成功连上了 API server。

就这么简单，问题排查完了。Dashboard 提供了一个集中位置让我们扫出问题的来源，一旦定位到，我们就能下钻进去、解决根因。

**为什么跳过了一些版本号？**

如果你从 1.0 开始一路跟着 Dashboard，可能会被版本号的跳跃搞糊涂：我们走的是 1.0、1.1……1.4。这样做是为了与 Kubernetes 主发行版同步，希望以后这种版本号上的对应关系能更容易理解。

**还有更多在后面**

Dashboard 正在积蓄势头，在这些早期阶段参与其中是非常令人兴奋、也很有收获的。如果你想了解更多参与贡献的方式，看看 [SIG UI](https://github.com/kubernetes/community/blob/master/sig-ui/README.md)。来 Kubernetes Slack 的 [#sig-ui 频道](https://kubernetes.slack.com/messages/sig-ui/)和我们聊聊。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- Dashboard 的定位始终是 kubectl 的补充而非替代：它换来的是「一次看多个资源」的上下文感和图形化监控，代价是灵活性不如命令行。
- 1.4 的实质进展是把资源覆盖面从工作负载扩到了 Service/Ingress/PVC/Secret/ConfigMap，并用 Admin 区把集群级对象与 Namespace 内对象分开，为后面的 RBAC 做铺垫。
- 实时 CPU/内存曲线是这一版最直观的卖点，但它依赖集群里已有的指标采集组件，不是 Dashboard 自带的能力。
- 侧边栏导航的出现说明一件事：Kubernetes 资源的层级不是一棵树就能表达清楚的，UI 的信息架构只能做近似。
- 版本号从 1.1 跳到 1.4 不是功能规模的体现，而是刻意与 Kubernetes 主发行版对齐。
