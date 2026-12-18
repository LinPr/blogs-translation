# Kubernetes 1.23：双栈 IPv4/IPv6 网络正式 GA

> 原文标题：Kubernetes 1.23: Dual-stack IPv4/IPv6 Networking Reaches GA
> 原文链接：https://kubernetes.io/blog/2021/12/08/dual-stack-networking-ga/
> 发布日期：2021-12-08
> 原文作者：Bridget Kromhout (Microsoft)

---

## 核心要点

- 双栈 IPv4/IPv6 网络在 Kubernetes v1.23 晋级 GA，从 v1.9 的 alpha 算起，这条路走了五年多。
- v1.23 删除了 `IPv6DualStack` 特性门控，双栈能力不再需要开关——只要集群网络配置成双栈，随时可用。
- Service API 用 `ipFamilyPolicy`（`SingleStack` / `PreferDualStack` / `RequireDualStack`）、`ipFamilies`、`clusterIPs` 三个字段取代了单一的 `ipFamily` 字段，一个 Service 即可同时服务两个地址族。
- 默认行为仍是单栈：Service 按 `ipFamilyPolicy` 决定，Pod 的 IP 家族由 CNI 插件决定，`pod.status.PodIPs` 有没有第二个地址取决于插件。
- 接入的前提是节点具备可路由的 IPv4/IPv6 接口，且所用网络插件（部分 CNI 或 kubenet）支持双栈；各云厂商的支持程度并不一致。
- 双栈不要求两个地址族各有一块独立网卡，也不允许同一个 Pod 在同一地址族内出现多个 IP。

## 导读

「Kubernetes 什么时候支持 IPv6？」这个问题从 v1.9 的 alpha 一直问到 v1.23。这期间 Kubernetes 先做到了 IPv6-only 集群（v1.18），但「从 IPv4 迁移到 IPv6」这一步始终缺着。v1.23 把双栈网络推到了 GA，同时拆掉了背后的特性门控——也就是说，能力一直在，现在只是正式对外承诺稳定。这篇文章梳理了 Service API 的字段变化、默认仍是单栈的原因，以及你在自己的集群里启用双栈需要满足哪些前置条件。

---

「Kubernetes 什么时候支持 IPv6？」自从 v1.9 首次加入 IPv6 的 alpha 支持以来，这个问题被问得越来越频繁。Kubernetes 从 v1.18 起就支持 IPv6-only 集群，但那时还做不到从 IPv4 迁移到 IPv6。终于，[双栈 IPv4/IPv6 网络](https://github.com/kubernetes/enhancements/tree/master/keps/sig-network/563-dual-stack/)在 Kubernetes v1.23 中达到了正式可用（GA）。

双栈网络对你意味着什么？我们来看看……

## Service API 的更新

在 1.20 之前，[Service](https://kubernetes.io/docs/concepts/services-networking/service/) 是单栈的，要用两个地址族就得为每个地址族各建一个 Service。1.20 重新实现了 Service，使其可以同时容纳两个地址族，用户体验因此简化：一个 Service 就能处理 IPv4 和 IPv6 两类工作负载。运行在 IPv4 与 IPv6 任意组合上的 Service 之间，都可以做双栈负载均衡。

Service API 现在有了支持双栈的新字段，取代原先的单一 `ipFamily` 字段。

- 把 `ipFamilyPolicy` 设为 `SingleStack`、`PreferDualStack` 或 `RequireDualStack` 三者之一，即可选择你想要的地址族策略。Service 可以在单栈与双栈之间切换（有一定限制）。
- 把 `ipFamilies` 设为一个地址族列表，可以指定地址族被使用的顺序。
- `clusterIPs` 包含了原先的 `clusterIP`，但允许有多个条目，因此不必再为两个地址族各跑一份重复的 Service；你可以在两个地址族里都分配 cluster IP。

两个地址族的取舍全都落在 Service 与 Pod 各自的字段上，下图对比了单栈与双栈两种形态：

![单栈下一个 Service 只有一个 clusterIP；双栈下 ipFamilyPolicy、ipFamilies、clusterIPs 三个字段共同决定地址分配，而 Pod 侧拿到几个 IP 仍取决于 CNI 插件。](/images/posts/kubernetes/411-dual-stack-networking-ga/01-single-vs-dual.svg)

注意 Pod 也是双栈的。但对某个具体 Pod 而言，不可能在同一地址族里设置多个 IP 地址。

## 默认行为仍然是单栈

从 1.20 把双栈 Service 作为 alpha 重新实现开始，Kubernetes 的底层网络就已经包含双栈能力，无论集群是否配置了启用双栈的特性门控。

Kubernetes 1.23 在把该特性晋级为 stable 的同时移除了这个特性门控。只要你想配置双栈，它始终可用。你可以把集群网络设置为单栈 IPv4、单栈 IPv6，或者双栈 IPv4/IPv6。

Service 按你的配置来，但 Pod 默认取 CNI 插件给出的结果。如果你的 CNI 插件只分配单栈 IP，除非 `ipFamilyPolicy` 明确要求 `PreferDualStack` 或 `RequireDualStack`，否则你拿到的是单栈。如果 CNI 插件分配双栈 IP，`pod.status.PodIPs` 默认就是双栈的。

即便双栈已经可用，使用它也不是强制的。文档中的示例展示了[双栈 Service 配置](https://kubernetes.io/docs/concepts/services-networking/dual-stack/#dual-stack-service-configuration-scenarios)的多种可能。

## 现在就可以试用双栈

上游 Kubernetes 已经把[双栈网络](https://kubernetes.io/docs/concepts/services-networking/dual-stack/)作为 GA（stable）特性支持，但各家厂商对双栈 Kubernetes 的支持程度可能不同。节点需要用可路由的 IPv4/IPv6 网络接口来供给。Pod 需要是双栈的。给 Pod 分配 IP 地址的是[网络插件](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/network-plugins/)，所以真正需要支持双栈的，是集群所用的那个网络插件。部分容器网络接口（CNI）插件支持双栈，kubenet 也支持。

生态对双栈的支持正在增多：你可以[用 kubeadm 创建双栈集群](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/dual-stack-support/)，在本地[用 KIND 试一个双栈集群](https://kind.sigs.k8s.io/docs/user/configuration/#ip-family)，也可以在云厂商上部署双栈集群（先确认该厂商文档里 CNI 或 kubenet 的可用情况）。

> 💡 **译注**：为什么 GA 之后「默认仍是单栈」这件事值得强调？因为双栈不是零成本开关——它要求节点双栈寻址、CNI 分配两个地址、kube-proxy 与 DNS 都要按双栈规则处理，任何一个环节缺位都会导致 Pod 只能拿到一族地址。Kubernetes 的做法是把「能力」和「策略」分开：能力（`IPv6DualStack`）在 1.23 变成永远开启，而策略交给 Service 上的 `ipFamilyPolicy` 与 CNI 的实际分配，这样运维不用为了升级而被迫改造网络，也让集群可以从单栈平滑地长成双栈。

## 参与 SIG Network

SIG-Network 希望从社区的双栈网络实践中学习，以了解不断演进的需求和你的使用场景。[KubeCon NA 2021 的 SIG-network 更新视频](https://www.youtube.com/watch?v=uZ0WLxpmBbY&list=PLj6h78yzYM2Nd1U4RMhv7v88fdiFqeYAP&index=4)总结了该 SIG 近期的进展，包括双栈在 1.23 进入 stable。

SIG-Network 当前在 GitHub 上的 [KEP](https://github.com/orgs/kubernetes/projects/10) 与 [issue](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue+label%3Asig%2Fnetwork) 体现了该 SIG 的关注重点。[双栈 API server](https://github.com/kubernetes/enhancements/issues/2438)就是可以考虑贡献的方向之一。

[SIG-Network 会议](https://github.com/kubernetes/community/tree/master/sig-network#meetings)是一个友好、开放的场合，你可以在这里与社区建立联系并分享想法。期待听到你的声音！

## 致谢

双栈网络特性凝聚了许多 Kubernetes 贡献者的工作。感谢所有贡献代码、经验报告、文档、代码评审以及介于其间的一切的人。Bridget Kromhout 在 [Dual-Stack Networking in Kubernetes](https://containerjournal.com/features/dual-stack-networking-in-kubernetes/) 中详细记述了这次社区协作。Tim Hockin 与 Khaled (Kal) Henidak 在 2019 年的 KubeCon 主题演讲（[The Long Road to IPv4/IPv6 Dual-stack Kubernetes](https://www.youtube.com/watch?v=o-oMegdZcg4)），以及 Lachlan Evenson 在 2021 年的演讲（[And Here We Go: Dual-stack Networking in Kubernetes](https://www.youtube.com/watch?v=lVrt8F2B9CM)），讲述了这段跨越五年、涉及大量代码的双栈历程。

---

## 总结

- **GA 的含义是「能力常开、策略自选」**：`IPv6DualStack` 门控被删除，双栈不再需要特性开关，但默认形态依旧是单栈，是否上双栈由网络配置与 CNI 决定。
- **Service API 是三段式**：`ipFamilyPolicy` 管策略（是否容忍/强制双栈），`ipFamilies` 管顺序，`clusterIPs` 管多地址分配；原来「一族一个 Service」的重复部署可以退休了。
- **Pod 侧不做决定**：Pod 拿到几个 IP 由网络插件给出，`pod.status.PodIPs` 只是结果，不是你能直接指定的输入。
- **接入前提要逐项核对**：节点双栈寻址、CNI（或 kubenet）支持双栈、云厂商明确支持，三者缺一不可；本地可以先拿 KIND 验证。
- **不要指望它自动帮你迁移**：双栈解决的是「同时持有两族地址」，IPv4 到 IPv6 的存量工作负载迁移仍是独立议题。
