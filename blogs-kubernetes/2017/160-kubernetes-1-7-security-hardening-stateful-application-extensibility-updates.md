# Kubernetes 1.7：安全加固、有状态应用更新与可扩展性

> 原文标题：Kubernetes 1.7: Security Hardening, Stateful Application Updates and Extensibility
> 原文链接：https://kubernetes.io/blog/2017/06/kubernetes-1-7-security-hardening-stateful-application-extensibility-updates/
> 发布日期：2017-06-30
> 原文作者：Aparna Sinha（Google）、Ihor Dvoretskyi（Mirantis）

---

## 核心要点

- Network Policy API 在 1.7 升级为 stable，用户可以通过网络插件设定并强制执行"哪些 Pod 之间可以通信"的规则。
- 新增 Node authorizer 与配套的准入控制插件，按 Pod 所在节点限制 kubelet 能访问的 Secret、Pod 等对象。
- StatefulSet 更新进入 beta，支持滚动更新等策略，可对 Kafka、Zookeeper、etcd 这类有状态应用做自动化升级；Pod Management Policy 让无需顺序启动的应用扩容更快。
- 本地存储（Local Storage）以 alpha 形式提供，可通过标准 PVC/PV 接口与 StorageClass 在 StatefulSet 中使用。
- API aggregation 在运行时把第三方或用户自建的 apiserver 与 Kubernetes API 一同服务；CRI 增加了获取容器指标的 RPC，containerd 集成进入 alpha。
- Third Party Resource（TPR）被 Custom Resource Definitions（CRD）取代，TPR 计划在 1.8 移除，使用者应尽快迁移。

## 导读

这是 Kubernetes 1.7 的发布公告，作者是发布团队的 Aparna Sinha 与 Ihor Dvoretskyi。1.7 的三个主题——安全加固、有状态工作负载、可扩展性——都直接来自企业生产环境的反馈，因此这份清单本身就记录了 2017 年大规模落地时最痛的几处：Secret 明文落在 etcd、Pod 之间没有网络隔离、kubelet 权限过大、有状态应用无法自动升级。文中还列出 TPR→CRD 的弃用决定与几个早期用户案例。读它可以对照后续版本，看清这些 alpha/beta 特性各自花了多久才稳定下来。

---

今天，我们宣布 Kubernetes 1.7 发布。这是一个里程碑版本，增加了安全、存储与可扩展性方面的特性，其动机来自 Kubernetes 在最苛刻的企业环境中被广泛用于生产。

一眼概括，本版本的安全增强包括加密的 Secret、Pod 间通信的网络策略、限制 kubelet 访问的节点授权器（node authorizer），以及客户端/服务端 TLS 证书轮换。

对于在 Kubernetes 上运行横向扩展数据库的用户，本版本有一个重要特性：为 StatefulSet 增加了自动更新，并增强了 DaemonSet 的更新。我们还宣布本地存储的 alpha 支持，以及让 StatefulSet 更快扩容的 burst 模式。

此外，对高级用户而言，本版本的 API aggregation 允许用户自建的 apiserver 在运行时与 Kubernetes 其余 API 一起被服务。其他亮点包括可扩展的准入控制器（admission controller）、可插拔的云厂商（cloud provider）以及容器运行时接口（CRI）的增强。

## 新增内容

安全：

- [Network Policy API](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 升级为 stable。网络策略通过网络插件实现，允许用户设定并强制执行"哪些 Pod 可以与哪些 Pod 通信"的规则。
- [Node authorizer](https://kubernetes.io/docs/reference/access-authn-authz/node/) 与准入控制插件是新增能力，按 kubelet 所在的节点限制它对 Secret、Pod 及其他对象的访问。
- [Secret 加密](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)以及对 etcd 中其他资源的加密，现在以 alpha 形式提供。
- [Kubelet TLS bootstrapping](https://kubernetes.io/docs/admin/kubelet-tls-bootstrapping/) 现在支持客户端与服务端证书轮换。
- API server 存储的[审计日志](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)现在更可定制、更可扩展，支持事件过滤与 webhook，同时为系统审计提供更丰富的数据。

有状态工作负载：

- [StatefulSet 更新](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#updating-statefulsets)是 1.7 的新 beta 特性，允许对 Kafka、Zookeeper、etcd 这类有状态应用做自动化更新，支持滚动更新等多种更新策略。
- StatefulSet 现在还通过 [Pod Management Policy](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#pod-management-policies)，为不需要顺序启动的应用提供更快的扩容和启动速度。这可能带来显著的性能提升。
- [本地存储](https://kubernetes.io/docs/concepts/storage/volumes/#local)（alpha）是有状态应用呼声最高的特性之一。用户现在可以通过标准的 PVC/PV 接口以及在 StatefulSet 中通过 StorageClass 访问本地存储卷。
- DaemonSet 本来就为每个节点创建一个 Pod 并已有更新特性，1.7 又加入了智能的[回滚与历史记录](https://kubernetes.io/docs/tasks/manage-daemon/rollback-daemon-set/)能力。
- 新的 [StorageOS 卷插件](https://kubernetes.io/docs/concepts/storage/volumes/#storageos)可以利用本地或挂载的节点存储，提供集群级的高可用持久卷。

可扩展性：

- 运行时的 [API aggregation](https://kubernetes.io/docs/concepts/api-extension/apiserver-aggregation/)是本版本最强大的可扩展特性，允许高级用户把 Kubernetes 风格的预制 API、第三方 API 或用户自建的 API 加入集群。
- [容器运行时接口](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-node/container-runtime-interface.md)（CRI）新增了从运行时获取容器指标的 RPC 调用。[CRI 的验证测试](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-node/cri-validation.md)已经发布，与 [containerd](http://containerd.io/) 的 alpha 集成也已可用，支持基本的 Pod 生命周期与镜像管理。可以阅读我们之前[介绍 CRI 的深度文章](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes)。

其他特性：

- 引入了[外部准入控制器](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)的 alpha 支持，为 API server 提供两种加入自定义业务逻辑的方式：在对象创建时修改对象，以及校验策略。
- [基于策略的联邦资源放置](https://kubernetes.io/docs/tasks/federation/set-up-placement-policies-federation/)以 alpha 形式引入，可依据监管、价格或性能等自定义要求，为联邦集群提供放置策略。

弃用：

- Third Party Resource（TPR）已被 Custom Resource Definitions（CRD）取代，后者提供更干净的 API，并解决了 TPR beta 期间提出的问题和边界情况。如果你在使用 TPR 这一 beta 特性，建议尽快[迁移](https://kubernetes.io/docs/tasks/access-kubernetes-api/migrate-third-party-resource/)，因为社区计划在 Kubernetes 1.8 中移除它。

以上只是 Kubernetes 1.7 特性亮点的一部分。完整列表请见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG.md#v170)。

## 采用情况

这个版本得益于我们庞大而开放的社区。三年间，我们仅在 Kubernetes 主仓库就提交了超过 50,000 个 commit；对 Kubernetes 的其他扩展则贡献在相关仓库中，共同为项目带来整体稳定性。这样的迭代速度让 Kubernetes 成为有史以来增长最快的开源项目之一。

Kubernetes 的采用来自世界各地、各个行业。近期社区的用例如下：

- NBC Sports Group 旗下的 GolfNow 把应用迁移到 Kubernetes，获得了更好的资源利用率，并[把基础设施成本砍掉了一半](https://kubernetes.io/case-studies/golfnow)。
- 视频基础设施方案提供商 Bitmovin 展示了他们如何用 Kubernetes 在云上和本地做[多阶段金丝雀部署](https://kubernetes.io/blog/2017/04/multi-stage-canary-deployments-with-kubernetes-in-the-cloud-onprem)。
- 全球最大的在线超市 Ocado 用 Kubernetes 为他们的智能仓库构建分布式数据中心。完整架构见[这里](http://ocadotechnology.com/blog/creating-a-distributed-data-centre-architecture-using-kubernetes-and-containers/)。
- Kubernetes 是否正在帮助你的团队？[分享你的故事](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)给社区。查看我们不断增长的用户案例库，向 [Box](https://kubernetes.io/case-studies/box) 这样已在组织中采用 Kubernetes 的优秀公司学习。

向 Kubernetes 1.7 [发布团队](https://github.com/kubernetes/features/blob/master/release-1.7/release_team.md)致以巨大的敬意与感谢，团队由 Google 的 Dawn Chen 领导。

## 可用性

Kubernetes 1.7 已在 GitHub 上[可供下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.7.0)。想开始使用 Kubernetes，可以试试这些[交互式教程](https://kubernetes.io/docs/tutorials/kubernetes-basics/)。

## 参与社区

12 月 6–8 日在奥斯汀举行的 [CloudNativeCon + KubeCon](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-north-america) 将是有史以来最大的 Kubernetes 聚会，欢迎加入。[演讲征集](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-north-america/program/cfp)开放至 8 月 21 日，[优惠注册](https://www.regonline.com/registration/Checkin.aspx?EventID=1903774&_ga=2.224109086.464556664.1498490094-1623727562.1496428006)于 10 月 6 日截止。

最简单的参与方式是加入众多与你兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有什么想向 Kubernetes 社区广播的？可以在我们每周的[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上发声，也可以通过这些渠道：

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

非常感谢我们庞大的贡献者与支持者社区，是你们让这个版本以及所有版本成为可能。

> 💡 **译注**：本版本最容易被低估的是 Node authorizer。在此之前，kubelet 使用的客户端证书属于整个集群共享的身份，任何一个节点被攻破，攻击者都能读取全集群的 Secret——这在多租户环境里等同于"一破全破"。Node authorizer 把 kubelet 的身份与它所在的节点绑定，再配合准入控制，让节点只能读到调度给它的 Pod 相关的 Secret。这条改动不新增任何 API，却实质性地缩小了爆炸半径，也是后来 Pod Security、ServiceAccount token 卷投影等一系列收紧动作的前奏。

---

## 总结

- **1.7 的主线是把"能跑"变成"敢跑"。** 加密 Secret、Network Policy stable、Node authorizer、审计日志增强，四项都在回答同一个问题：生产环境里多租户隔离与合规审计怎么做。
- **有状态应用终于能自动升级。** StatefulSet 更新进入 beta，配合 Pod Management Policy 与 DaemonSet 回滚，Kafka/Zookeeper/etcd 这类"手工滚动"的场景开始被编排接管；本地存储 alpha 补上了性能敏感型负载的存储选项。
- **可扩展性从"改代码"转向"加 API"。** API aggregation 让第三方 apiserver 与核心 API 并列服务，外部准入控制器让策略可以落在集群之外，这两条共同把 Kubernetes 变成可被平台团队二次开发的底座。
- **CRD 取代 TPR 是不可逆的方向。** TPR 在 1.8 移除，仍在用 TPR 的集群需要提前迁移；新项目不应再基于 TPR 设计。
- **这份清单的"alpha/beta"标注值得留意。** 本地存储、Secret 加密、containerd 集成在当时都还是 alpha，生产采用需要评估升级路径，而不是照着特性名直接上。
