# Kubernetes 1.11：集群内负载均衡与 CoreDNS 插件正式 GA

> 原文标题：Kubernetes 1.11: In-Cluster Load Balancing and CoreDNS Plugin Graduate to General Availability
> 原文链接：https://kubernetes.io/blog/2018/06/27/kubernetes-1.11-release-announcement/
> 发布日期：2018-06-27

---

## 核心要点

- 1.11 是 2018 年第二个版本，两个最受期待的特性同时 **GA**：基于 IPVS 的集群内 Service 负载均衡，以及 CoreDNS 作为集群 DNS 插件。
- IPVS 尚未成为默认模式，但它在内核态提供高性能负载均衡，编程接口比 iptables 更简单，为集群级分布式负载均衡器带来更高的吞吐、更低的编程延迟与更高的扩展上限。
- CoreDNS 成为 kubeadm 的**默认** DNS，单可执行文件、单进程、Go 编写，活动部件比 kube-dns 少。
- 两个 beta 特性值得关注：**Dynamic Kubelet Configuration**（通过 API Server 在线改 kubelet 配置）与 **CRD 多版本支持**（含 `status` / `scale` 子资源）。
- 存储侧四个更新：CSI 支持 raw block volume（alpha）、PV 在线扩容（alpha）、动态最大卷数量（alpha）、StorageObjectInUseProtection 转正式。
- 项目数据：累计 2 万+ 个人贡献者、4 万+ 社区成员，每月平均 250 家公司与 1300+ 人贡献代码。

## 导读

一篇节奏紧凑的版本公告：开头点明「网络与 DNS 两件事毕业」，中段逐条走读 IPVS、CoreDNS、Dynamic Kubelet、CRD 多版本与存储更新，末段是用户案例、生态与会议信息。它更重要的价值在于给随后一周的「4 Days of Kubernetes」系列做索引——那四篇深度文章分别对应本文的四个特性，本文读完可以当作路线图来用。想判断自己的集群是否该切 IPVS 或 CoreDNS，看本文的「为什么」段落基本够用。

---

我们很高兴宣布 Kubernetes 1.11 发布，这是 2018 年的第二个版本！

本次发布继续推进 Kubernetes 的成熟度、可扩展性与灵活性，也标志着团队在过去一年里投入的功能取得重大进展。这个新版本让网络方面的关键特性走向稳定，把来自 SIG-API Machinery 与 SIG-Node 的两个重要特性开放为 beta 测试，并继续增强过去两个版本一直作为焦点的存储能力。这些特性让「把任意基础设施——公有云或自建——接入 Kubernetes」变得越来越可行。

本次发布的显著新增内容包括两个呼声极高的特性的 GA：基于 IPVS 的集群内负载均衡，以及作为集群 DNS 插件选项的 CoreDNS。这意味着生产应用可以获得更高的可扩展性与灵活性。

下面深入看看本次发布的关键特性：

## 基于 IPVS 的集群内 Service 负载均衡正式 GA

本次发布中，[基于 IPVS 的集群内 Service 负载均衡](https://github.com/kubernetes/features/issues/265)已进入稳定阶段。IPVS（IP Virtual Server）在内核态提供高性能负载均衡，其编程接口比 iptables 更简单。这一变化为 Kubernetes Service 模型所代表的、集群范围的分布式负载均衡器带来了更好的网络吞吐、更低的编程延迟和更高的扩展上限。IPVS 目前还不是默认模式，但集群已经可以开始用它承载生产流量。

## CoreDNS 晋升正式可用

[CoreDNS](https://coredns.io) 现在可以作为[集群 DNS 插件选项](https://github.com/kubernetes/features/issues/427)使用，并且在使用 kubeadm 时就是默认选项。CoreDNS 是一个灵活、可扩展的权威 DNS 服务器，直接与 Kubernetes API 集成。相比之前的 DNS 服务器，CoreDNS 的活动部件更少——它只有一个可执行文件、一个进程；它还支持通过自定义 DNS 记录来满足灵活的用例。CoreDNS 用 Go 编写，因此是内存安全的。想了解更多可以去[这里](https://youtu.be/dz9S7R8r5gw)。

> 💡 **译注**：为什么「单进程」值得单独拿出来讲？kube-dns 的 Pod 里跑着 `kubedns`、`dnsmasq`、`sidecar` 三个容器，一次查询要跨进程甚至跨容器边界：`dnsmasq` 负责缓存与 stub domain，`kubedns` 负责应答 External Service。两边职责切得死，导致「在 external service 里用 stub domain」这种组合根本做不到（kubernetes/dns#131）。CoreDNS 把缓存、转发、Kubernetes 应答全部收进一个进程的插件链，能力组合不再受进程边界限制——这才是「部件更少」真正的收益，而不只是少几个容器。

## Dynamic Kubelet Configuration 进入 beta

这个特性让新的 Kubelet 配置可以在运行中的集群里滚动生效。目前 Kubelet 通过命令行参数配置，在运行中的集群里更新 Kubelet 配置相当困难。有了这个 beta 特性，用户可以通过 API Server 配置运行中集群里的 Kubelet。

## CustomResourceDefinition 现在可以定义多个版本

CustomResourceDefinition 不再被限制为只能定义自定义资源的一个版本，而这个限制此前很难绕过。现在通过这个 beta [特性](https://github.com/kubernetes/features/issues/544)，可以定义资源的多个版本。未来这一能力会扩展出一定程度的自动转换；目前它允许自定义资源的作者「以安全的方式做版本推进，例如从 v1beta1 到 v1」，并为确实存在变更的资源建立迁移路径。

CustomResourceDefinition 现在还支持 [`status` 与 `scale` 子资源](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/api-machinery/customresources-subresources.md)，从而与监控、高可用框架集成。这两项变更提升了使用 CustomResourceDefinition 在生产环境运行云原生应用的能力。

## CSI 的增强

容器存储接口（CSI）在过去几个版本中一直是重要话题。在[1.10 进入 beta](https://github.com/container-storage-interface/spec/blob/master/spec.md)之后，1.11 继续为 CSI 增强了一批特性：本次发布为 CSI 增加了 raw block volume 的 alpha 支持，把 CSI 接入新的 kubelet 插件注册机制，并让向 CSI 插件传递 secret 变得更简单。

## 新的存储特性

[PersistentVolume 在线扩容](https://github.com/kubernetes/features/issues/284)作为 alpha 特性引入。它让用户无需先终止 Pod、卸载卷，就能增大 PV 的容量：用户更新 PVC 以请求新的容量，kubelet 会为这个 PVC 调整文件系统大小。

[动态最大卷数量](https://github.com/kubernetes/features/issues/554)作为 alpha 特性引入。这个新特性让 in-tree 卷插件可以声明一个节点上能挂载的最大卷数量，并允许该上限随节点类型变化。此前这些限制是硬编码的，或通过环境变量配置。

StorageObjectInUseProtection 特性现在已稳定，它会阻止删除[已绑定到 PersistentVolumeClaim 的 PersistentVolume](https://github.com/kubernetes/features/issues/499)，以及[正被 Pod 使用的 PersistentVolumeClaim](https://github.com/kubernetes/features/issues/498)。这道保护有助于避免删除仍与活跃 Pod 关联的 PV 或 PVC 所引发的问题。

> 💡 **译注**：动态最大卷数量看似小事，其实是调度器的痛点。在此之前，一个节点的可挂载卷上限（比如 AWS 上某些机型只能挂 25 块 EBS）是写死的常量或环境变量，调度器只能按最保守的数字预留名额；节点类型一混用，要么浪费挂载位、要么调度成功却在挂载阶段失败。让插件自报上限，等于把「容量」这一维度还给节点对象本身。

社区中的每个特别兴趣小组（SIG）都在持续为自己的专业领域交付呼声最高的增强、修复与功能。完整的 SIG 收录清单请见[发布说明](https://github.com/kubernetes/kubernetes/blob/release-1.11/CHANGELOG-1.11.md#111-release-notes)。

## 可用性

Kubernetes 1.11 已可在 [GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.11.0)。想开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。

你也可以用 kubeadm 安装 1.11。1.11.0 会以 Deb 与 RPM 包的形式提供，可在 6 月 28 日左右通过 [Kubeadm 集群安装器](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/)安装。

## 4 天特性博客系列

如果你想更深入地探索这些特性，请两周后回来看我们的「4 Days of Kubernetes」系列，我们会详细走读以下特性：

- Day 1：[基于 IPVS 的集群内 Service 负载均衡正式 GA](https://kubernetes.io/blog/2018/07/09/ipvs-based-in-cluster-load-balancing-deep-dive/)
- Day 2：[CoreDNS 晋升正式可用](https://kubernetes.io/blog/2018/07/10/coredns-ga-for-kubernetes-cluster-dns/)
- Day 3：[Dynamic Kubelet Configuration 进入 beta](https://kubernetes.io/blog/2018/07/11/dynamic-kubelet-configuration/)
- Day 4：[使用 Kubernetes 调整 PersistentVolume 大小](https://kubernetes.io/blog/2018/07/12/resizing-persistent-volumes-using-kubernetes/)

## 发布团队

本次发布得以完成，靠的是数百位贡献者在技术与非技术内容上的努力。特别感谢由 Red Hat 的 Kubernetes 社区经理 Josh Berkus 带领的[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.11/release_team.md)。发布团队的 20 位成员协调了发布的诸多方面，从文档到测试、验证以及特性完整性。

随着 Kubernetes 社区不断成长，我们的发布流程成为开源软件开发中协作精神的一次精彩展示。Kubernetes 仍在快速获得新用户。这种增长形成了正向反馈循环：更多贡献者提交代码，造就更有活力的生态。Kubernetes 至今已有 2 万+ 个人贡献者，以及 4 万+ 人的活跃社区。

## 项目活跃度

CNCF 一直在持续打磨 DevStats，这个雄心勃勃的项目用来可视化投入到项目中的海量贡献。[K8s DevStats](https://devstats.k8s.io) 展示了主要公司贡献者的贡献分布，并附有一套令人印象深刻的预置报表，覆盖从个人贡献者到 pull request 生命周期时长的一切内容。平均每月有 250 家不同公司和 1300+ 人为 Kubernetes 贡献代码。想了解 Kubernetes 项目与社区的整体活跃度，可以[看看 DevStats](https://devstats.k8s.io)。

## 用户亮点

成熟、全球化的组织正在大规模地把 [Kubernetes 用于生产](https://kubernetes.io/case-studies/)。社区近期发布的用户故事包括：

- 被誉为「记录之报」的 **The New York Times**，在 Google Cloud Platform 与 Kubernetes 的帮助下[迁出自家数据中心、进入公有云](https://kubernetes.io/case-studies/newyorktimes/)。这意味着交付速度的显著提升：从 45 分钟缩短到只要几秒钟。
- 美国领先时尚零售商 **Nordstrom** 从[采用 Docker 容器、以 Kubernetes 编排](https://kubernetes.io/case-studies/nordstrom/)开始云原生之旅。结果是运维效率大幅提升，CPU 利用率依工作负载不同从 5 倍提升到 12 倍。
- 用于便捷建站与托管网站的 SaaS 方案 **Squarespace**，[在 Kubernetes 的帮助下把单体应用迁到微服务](https://kubernetes.io/case-studies/squarespace/)。部署时间因此缩短了近 85%。
- 领先的社交媒体管理平台 **Crowdfire**，从单体应用迁移到[基于 Kubernetes 的自定义部署方案](https://kubernetes.io/case-studies/crowdfire/)。这一改动把部署时间从 15 分钟缩短到不足 1 分钟。

Kubernetes 是否帮到了你的团队？把你的故事分享给社区。

## 生态更新

- CNCF 近期扩展了认证体系，新增 Certified Kubernetes Application Developer 考试。CKAD 考试认证个人为 Kubernetes 设计、构建、配置并暴露云原生应用的能力。更多信息见[这里](https://www.cncf.io/blog/2018/03/16/cncf-announces-ckad-exam/)。
- CNCF 近期新增了一个合作伙伴类别：Kubernetes Training Partners（KTP）。KTP 是经过审核的培训提供商层级，在云原生技术培训方面有深厚经验。查看合作伙伴并了解更多见[这里](https://www.cncf.io/certification/training/)。
- CNCF 还提供[在线培训](https://www.cncf.io/certification/training/)，教授创建与配置真实 Kubernetes 集群所需的技能。
- Kubernetes 文档现在提供了[用户旅程](https://k8s.io/docs/home/)：根据读者是谁、想做什么，给出具体的学习路径。对初学者来说学习 Kubernetes 比以往更容易，有经验的用户也能找到面向集群管理员与应用开发者的任务旅程。

## KubeCon

全球最大的 Kubernetes 聚会 KubeCon + CloudNativeCon 即将来到[上海](https://events.linuxfoundation.cn/events/kubecon-cloudnativecon-china-2018/)（2018 年 11 月 14–15 日）与[西雅图](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/)（2018 年 12 月 11–13 日）。大会将包含技术演讲、案例研究、开发者深度解析、沙龙等环节！两场活动的 CFP 目前都在开放中。今天就[提交你的演讲](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/program/call-for-proposals-cfp/)并[注册](https://www.regonline.com/registration/Checkin.aspx?EventID=2246960)吧！

## Webinar

7 月 31 日太平洋夏令时上午 10 点，加入 Kubernetes 1.11 发布团队的成员，了解本次发布的主要特性，包括集群内负载均衡与 CoreDNS 插件。在[这里](https://www.cncf.io/event/webinar-kubernetes-1-11/)注册。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的？在我们的每周[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上，以及通过下面的渠道发出你的声音。

感谢你持续的支持与反馈。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入倡导者社区门户 [K8sPort](http://k8sport.org/)
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

---

## 总结

- **两个 GA 决定 1.11 的定位**：IPVS 负载均衡与 CoreDNS 一起毕业，说明 1.11 的重点是「把网络层的可扩展性欠账还掉」，而不是堆新 API。二者都不强制默认（IPVS 仍非默认），给使用者留出了灰度窗口。
- **IPVS 的收益来自数据结构而非功能**：iptables 是「为防火墙设计的规则链」，规则数随 Service×Pod 线性增长；IPVS 用哈希表，规则数与规模基本解耦。这就是大规模集群——Service 数量上万时——必须考虑切 IPVS 的原因。
- **CoreDNS 的收益来自架构而非配置**：一进程、一可执行文件、插件链，消除了 kube-dns 三容器分工带来的能力边界（stub domain 与 external service 不能共存）。迁移时 `kubeadm` 会自动把你的 ConfigMap 翻译成 Corefile。
- **两个 beta 别忽略**：Dynamic Kubelet Configuration 改变了 kubelet 的配置下发方式（从命令行参数到 API Server），CRD 多版本 + `status`/`scale` 子资源则是把自定义资源真正推向生产的前提。
- **存储的四个变化方向一致**：都在减少「必须先停机 / 先卸载 / 先手工算容量」的前置条件——在线扩容免停机，动态最大卷数量免写死上限，StorageObjectInUseProtection 免误删。
- 一句话概括：1.11 是一个「可扩展性版本」，把集群规模的天花板从 iptables 规则数和 DNS 进程边界上挪开了。

