# Kubernetes 1.12：Kubelet TLS Bootstrap 与 Azure 虚拟机规模集（VMSS）正式可用

> 原文标题：Kubernetes 1.12: Kubelet TLS Bootstrap and Azure Virtual Machine Scale Sets (VMSS) Move to General Availability
> 原文链接：https://kubernetes.io/blog/2018/09/27/kubernetes-1-12-release-announcement/
> 发布日期：2018-09-27
> 原文作者：Kubernetes v1.12 Release Team

---

## 核心要点

- Kubernetes 1.12 是 2018 年的第三个版本，两个重量级特性转入 GA：**Kubelet TLS Bootstrap** 与 **Azure VMSS 支持**。
- Kubelet TLS Bootstrap 让 kubelet 自己生成私钥与 CSR、由集群 CA 签发客户端证书，从而可以启用 Node authorizer 与 NodeRestriction 准入控制；v1（GA）意味着生产就绪且向后兼容有保证。
- Kubelet **服务端**证书的 bootstrap 与轮转进入 beta：kubelet 首次启动时不再长期使用自签证书，而是向 API server 申请由集群根 CA 签发的证书，并在临近过期时自动续期。
- Azure VMSS 支持进入 stable，可与 cluster-autoscaler 集成，按同样的条件自动伸缩 Kubernetes 集群。
- 本版新增 alpha：`RuntimeClass`（向控制面暴露容器运行时属性）、CSI 快照/恢复；beta：拓扑感知动态供给（含 AWS EBS、GCE PD）、Pod 进程命名空间共享、按 condition 打 taint、HPA 自定义指标与快速扩缩、Pod 垂直扩缩、KMS 静态加密。
- 项目规模：超过 22,000 名独立贡献者、45,000+ 人的活跃社区，平均每月 259 家公司、1,400+ 人为 Kubernetes 贡献代码。

## 导读

这是 1.12 的发布公告，主线很明确：这一版继续「把内部改进和已有特性推向稳定」，两个 GA 特性一个关乎安全（kubelet 身份从手工发证变成自动签发），一个关乎云上弹性（Azure VMSS 与 cluster-autoscaler 打通）。文章按「两个 GA → 一串 alpha/beta 更新 → 获取方式 → 社区数据」组织，信息密度高但结构清楚。读完之后你能判断自己的集群是否该在这个版本上打开 Node authorizer，以及哪些 beta 特性值得提前试用。

---

我们很高兴宣布 Kubernetes 1.12 发布，这是我们 2018 年的第三个版本！

今天的版本继续聚焦于内部改进与把特性推进到稳定状态。这个最新版本毕业了几个关键特性，例如安全与 Azure 相关的能力。本次发布中值得注意的新增内容，包括两个备受期待、正式转入一般可用（GA）的特性：Kubelet TLS Bootstrap 与对 Azure 虚拟机规模集（VMSS）的支持。

这些新特性意味着更高的安全性、可用性、韧性以及更易用，让生产应用更快推向市场。这个版本也标志着 Kubernetes 在开发者侧日益成熟与精细。

让我们深入了解本次发布的关键特性：

## Kubelet TLS Bootstrap 正式可用

我们很兴奋地宣布 [Kubelet TLS Bootstrap](https://github.com/kubernetes/features/issues/43) 正式可用（GA）。在 Kubernetes 1.4 中，我们引入了一个从集群级证书颁发机构（CA）申请证书的 API。这个 API 最初的意图，是让 kubelet 能够获得 TLS 客户端证书的签发。该特性允许 kubelet 自己 bootstrap 进一个 TLS 加固的集群。最重要的是，它自动化了签名证书的签发与分发。

过去，kubelet 第一次运行时，必须在集群启动过程中通过带外流程把客户端凭据交给它。这个负担落在运维者身上。由于这项任务手动执行极其繁琐、自动化又很复杂，许多运维者给所有 kubelet 部署了同一份凭据、同一个身份。这类部署方式阻止了节点锁定（node lockdown）特性的使用，例如 Node authorizer 与 NodeRestriction 准入控制器。

为缓解这个问题，[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth) 引入了一种方式，让 kubelet 生成私钥和 CSR，提交给集群级的证书签名流程。v1（GA）的定级表示生产级加固与就绪，并附带长期向后兼容的保证。

下图是 bootstrap 的四个步骤——注意它不是「一次性配置」，而是一条可以反复执行、并支撑后续轮转的通道：

![Kubelet TLS Bootstrap：kubelet 生成私钥与 CSR → 提交到 certificates.k8s.io → 由集群 CA 批准并签发 → 获得绑定 Node 身份、可自动轮换的证书。](/images/posts/kubernetes/238-kubernetes-1-12-release-announcement/01-tls-bootstrap.svg)

与此同时，[Kubelet 服务端证书的 bootstrap 与轮转](https://github.com/kubernetes/features/issues/267)正在转入 beta。目前，kubelet 首次启动时会生成一对自签证书/密钥，用于接受入向 TLS 连接。这个特性引入了一个流程：先在本地生成密钥，然后向集群 API server 发出证书签名请求（CSR），以获得由集群根证书颁发机构签发的对应证书。此外，当证书临近过期时，将使用同一机制申请更新后的证书。

> 💡 **译注**：为什么这两件事要一起做？因为「所有 kubelet 共用一个身份」不只是不安全，它直接让节点隔离失效——Node authorizer 靠 kubelet 的客户端证书来判定「这个请求来自哪个节点」，如果 100 个节点长得一模一样，就只能全部放行或全部拒绝。把身份做到每个节点唯一，NodeRestriction 才能限制 kubelet 只能读写自己节点上的对象；而证书会过期，所以自动轮转必须和自动签发配套，否则半年后整个集群会一起失效。

## 对 Azure 虚拟机规模集（VMSS）与 Cluster-Autoscaler 的支持现已稳定

Azure 虚拟机规模集（VMSS）允许你创建并管理一个同构的 VM 池，它能按需求或按预设时间表自动扩缩。这让你可以轻松管理、伸缩和负载均衡多台 VM，从而提供高可用与应用韧性，非常适合可作为 Kubernetes 工作负载运行的大规模应用。

有了这个新的稳定特性，Kubernetes 支持[用 Azure VMSS 伸缩容器化应用](https://github.com/kubernetes/features/issues/514)，包括[与 cluster-autoscaler 集成](https://github.com/kubernetes/features/issues/513)，按同样的条件自动调整 Kubernetes 集群的规模。

## 其他值得注意的特性更新

[`RuntimeClass`](https://github.com/kubernetes/features/issues/585) 是一个新的集群级资源，把容器运行时属性暴露给控制面，本版作为 alpha 特性发布。

[Kubernetes 与 CSI 的快照/恢复功能](https://github.com/kubernetes/features/issues/177)作为 alpha 特性引入。它提供了标准化的 API 设计（CRD），并为 CSI 卷驱动增加 PV 快照/恢复支持。

[拓扑感知的动态供给](https://github.com/kubernetes/features/issues/561)现已进入 beta，意味着存储资源现在能理解自己位于何处。这还包括对 [AWS EBS](https://github.com/kubernetes/features/issues/567) 与 [GCE PD](https://github.com/kubernetes/features/issues/558) 的 beta 支持。

[可配置的 Pod 进程命名空间共享](https://github.com/kubernetes/features/issues/495)正在转入 beta，意味着用户可以通过在 PodSpec 中设置一个选项，让 Pod 内的容器共享同一个 PID 命名空间。

[按 condition 为节点打 taint](https://github.com/kubernetes/features/issues/382)现已进入 beta，意味着用户可以用 taint 来表达会阻止调度的节点状态。

Horizontal Pod Autoscaler 中的[任意/自定义指标](https://github.com/kubernetes/features/issues/117)正在转入第二轮 beta，以测试一些额外的功能增强。这次重写的 Horizontal Pod Autoscaler 功能包括对自定义指标与状态条件（status conditions）的支持。

让 [Horizontal Pod Autoscaler 更快达到合适规模](https://github.com/kubernetes/features/issues/591)的改进正在转入 beta。

[Pod 的垂直扩缩](https://github.com/kubernetes/features/issues/21)现已进入 beta，这使得在 Pod 生命周期内变更其资源 limit 成为可能。对于那些「宠物」（即销毁重建代价极高的 Pod）来说，这一点尤其有价值。

[通过 KMS 实现静态加密](https://github.com/kubernetes/features/issues/460)现已进入 beta。它增加了多个加密提供方，包括 Google Cloud KMS、Azure Key Vault、AWS KMS 和 Hashicorp Vault，在数据被写入 etcd 时对其加密。

## 可用性

Kubernetes 1.12 已可在 [GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.12.0)。要开始使用 Kubernetes，请查看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。你也可以用 [Kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 安装 1.12。

## 为期 5 天的特性博客系列

如果你想更深入地探索这些特性，请下周回来看我们的「5 Days of Kubernetes」系列，我们会提供以下特性的详细演练：

- 第 1 天 - Kubelet TLS Bootstrap
- 第 2 天 - 对 Azure 虚拟机规模集（VMSS）与 Cluster-Autoscaler 的支持
- 第 3 天 - 快照功能
- 第 4 天 - RuntimeClass
- 第 5 天 - 拓扑资源

## 发布团队

本次发布得以实现，离不开数百位贡献了技术与非技术内容的个人的努力。特别感谢由 VMware 开源技术中心的编排与容器负责人 Tim Pepper 带领的[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.12/release_team.md)。发布团队中的 36 位成员协调了本次发布的许多方面，从文档到测试、验证以及特性完成度。

随着 Kubernetes 社区不断成长，我们的发布流程展现了开源软件开发中令人惊叹的协作示范。Kubernetes 继续以极快的速度获得新用户。这种增长形成了一个正向反馈循环：更多贡献者提交代码，从而造就更繁荣的生态。迄今为止，Kubernetes 拥有超过 22,000 名独立贡献者，以及 45,000 人以上的活跃社区。

## 项目速度

CNCF 持续改进 DevStats，这是一个雄心勃勃的项目，用于可视化投入到项目中的各种贡献。[K8s DevStats](https://devstats.k8s.io) 展示了主要公司贡献者的贡献构成，以及一套令人印象深刻的预配置报表，涵盖从个人贡献者到 PR 生命周期时间的方方面面。平均而言，每月有 259 家不同的公司和 1,400 多名个人为 Kubernetes 做贡献。[查看 DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All)，了解更多关于 Kubernetes 项目与社区整体速度的信息。

## 用户亮点

成熟的全球性组织正在大规模地[在生产中使用 Kubernetes](https://kubernetes.io/case-studies/)。最近发布的社区用户故事包括：

- **Ygrene**，一家 PACE（Property Assessed Clean Energy）融资公司，正在用云原生技术[为金融行业带来安全与可伸缩性](https://kubernetes.io/case-studies/ygrene/)，用 Kubernetes 把部署时间缩短到五分钟。
- **Sling TV**，一家直播电视流媒体服务，使用 Kubernetes [支撑其混合云战略](https://kubernetes.io/case-studies/slingtv/)，为客户提供高质量服务。
- **ING**，一家荷兰跨国银行与金融服务集团，迁移到 Kubernetes，目标是最终能够[在 48 小时内从想法走到生产](https://kubernetes.io/case-studies/ing/)。
- **Pinterest**，一家运行着 1,000 个微服务和数十万数据作业的 Web 与移动应用公司，迁移到 Kubernetes，以[构建按需伸缩能力并简化部署流程](https://kubernetes.io/case-studies/pinterest/)。
- **Pearson**，一家服务 7,500 万学习者的全球教育公司，正在用 Kubernetes [改变教育内容在线交付的方式](https://kubernetes.io/case-studies/pearson/)，并节省了 15–20% 的开发者生产力。

Kubernetes 是否正在帮助你的团队？[分享你的故事](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)给社区。

## 生态更新

- CNCF 最近发布了[半年度 CNCF 调查](https://www.cncf.io/blog/2018/08/29/cncf-survey-use-of-cloud-native-technologies-in-production-has-grown-over-200-percent/)的结论，发现过去六个月内生产环境中云原生技术的使用增长了 200% 以上。
- CNCF 扩展了其认证项目，新增 Certified Kubernetes Application Developer 考试。CKAD 考试认证个人为 Kubernetes 设计、构建、配置和暴露云原生应用的能力。更多信息见[这里](https://www.cncf.io/blog/2018/03/16/cncf-announces-ckad-exam/)。
- CNCF 新增了一个合作伙伴类别：Kubernetes Training Partners（KTP）。KTP 是一层经过审核的培训提供方，在云原生技术培训方面有深厚经验。查看合作伙伴并了解更多[这里](https://www.cncf.io/certification/training/)。
- CNCF 还提供[在线培训](https://www.cncf.io/certification/training/)，教授创建和配置真实世界 Kubernetes 集群所需的技能。
- Kubernetes 文档现在提供了[用户旅程（user journeys）](https://k8s.io/docs/home/)：根据读者是谁、想做什么而设计的特定学习路径。对初学者来说，学习 Kubernetes 比以往任何时候都更容易；更有经验的用户也能找到面向集群管理员与应用开发者的任务旅程。

## KubeCon

世界最大的 Kubernetes 聚会 KubeCon + CloudNativeCon 将于 2018 年 11 月 13–15 日来到[上海](https://events.linuxfoundation.cn/events/kubecon-cloudnativecon-china-2018/)，并于 2018 年 12 月 10–13 日来到[西雅图](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/)。大会将包含技术演讲、案例研究、开发者深度剖析、沙龙等更多内容！[立即注册](https://www.cncf.io/community/kubecon-cloudnativecon-events/)！

## 网络研讨会

11 月 6 日太平洋时间上午 10 点，加入 Kubernetes 1.12 发布团队的成员，了解本次发布的主要特性。在[这里](https://zoom.us/webinar/register/WN_DYMejau3TMaTbk91oC3YkA)注册。

## 参与其中

参与 Kubernetes 最简单的方式，是加入众多与你的兴趣相符的[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有什么想向 Kubernetes 社区广播的？在我们的每周[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上，以及通过下面的渠道，发出你的声音。

感谢你持续的反馈与支持。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

---

## 总结

- **1.12 的两个 GA 都在补「默认不安全」的历史债**：kubelet 证书从共用身份变成每节点独立身份，是启用 Node authorizer / NodeRestriction 的前提；Azure VMSS 进 stable 则让云上弹性成为受支持的一等能力。
- **GA 的含义是兼容性承诺**：v1 不只是「功能完成」，而是生产加固 + 长期向后兼容；选型时可以把 TLS Bootstrap 与 VMSS 当作可靠的基础能力，而非实验特性。
- **服务端证书轮转还差一步**：客户端证书已 GA，服务端证书 bootstrap/rotation 仍在 beta，意味着 kubelet 对外提供的 TLS 端点证书管理还没完全自动化，升级时要留意。
- **alpha 与 beta 的分界线值得看清**：`RuntimeClass` 与 CSI 快照是 alpha（API 可能变），拓扑感知供给、PID 命名空间共享、按 condition 打 taint、HPA 自定义指标、Pod 垂直扩缩、KMS 加密均在 beta，适合在非关键环境先试。
- **HPA 与 VPA 在这一版同时前进**：HPA 拿到自定义指标与更快的扩缩，VPA 支持 Pod 生命周期内调整 limit——两者组合会带来「谁在改 limit」的冲突，落地前需要明确边界。
