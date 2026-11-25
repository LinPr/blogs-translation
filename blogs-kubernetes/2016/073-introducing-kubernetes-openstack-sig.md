# 认识 Kubernetes OpenStack Special Interest Group

> 原文标题：Introducing the Kubernetes OpenStack Special Interest Group
> 原文链接：https://kubernetes.io/blog/2016/04/introducing-kubernetes-openstack-sig/
> 发布日期：2016-04-22
> 原文作者：Steve Gordon（Red Hat）、Ihor Dvoretskyi（Mirantis）

---

## 核心要点

- SIG-OpenStack 聚焦两个方向：用 Kubernetes 管理**跑在 OpenStack 之上**的容器化负载，以及用 Kubernetes 管理**OpenStack 服务自身**的容器化部署。
- OpenStack 侧已有四个直接对口的项目：Kolla（服务容器化与部署工具）、Kuryr（容器网络/存储模型与 OpenStack 基础设施的桥接）、Magnum（容器即服务）、Murano（应用目录，含对 Kubernetes 的支持）。
- 除项目之外还有一批 Heat 模板，可直接部署 Kubernetes 本身或基于 Kubernetes 的方案（如 OpenShift on OpenStack）。
- 参与方覆盖 CoreOS、eBay、GoDaddy、Google、IBM、Intel、Mirantis、OpenStack Foundation、Rackspace、Red Hat、Romana、Solinea、VMware 等组织。
- SIG 当时的产出是一份**方案梳理文档**：把各种集成路径汇总，帮助用户导航 OpenStack 生态，并向运维者回收哪种方案最好用。
- 2016 年 4 月 25–29 日的 OpenStack Summit Austin 上有大量相关议程，SIG 特别希望运维者参与两场 Ops 工作坊。

## 导读

这篇是该系列「SIG 巡礼」中的一篇，由一个兴趣小组自己写的介绍，因此除了组织信息，也是一份 2016 年「Kubernetes × OpenStack」集成图谱。它回答的问题很具体：当你同时拥有 OpenStack 和 Kubernetes 时，到底有哪几种把它们拼起来的方式，每种方式由哪个项目承载。读完你能把 Kolla、Kuryr、Magnum、Murano 各自的职责分清楚，也能理解为什么 SIG 的第一件事是「梳理方案」而不是「写代码」。文章后半段是会议与参与方式，属于活动信息，可快速略过。

---

***编者注：**本周我们集中介绍 [Kubernetes Special Interest Groups](https://github.com/kubernetes/kubernetes/wiki/Special-Interest-Groups-(SIGs))；今天这篇来自 SIG-OpenStack 团队，介绍他们促进 OpenStack 与 Kubernetes 两个社区之间交流的使命。*

Kubernetes 项目周围的社区包含若干 Special Interest Group（SIG），目的是在有兴趣的贡献者之间，围绕重要子话题组织聚焦的讨论。今天我们想介绍 [Kubernetes OpenStack SIG](https://github.com/kubernetes/kubernetes/wiki/SIG-Openstack)，它关注 [Kubernetes](http://kubernetes.io/) 与开源云计算平台 [OpenStack](http://www.openstack.org/) 之间的交互。

SIG 中正在讨论两个高层场景：

- 用 Kubernetes 管理运行在 OpenStack 之上的容器化负载
- 用 Kubernetes 管理容器化的 OpenStack 服务本身

在这两个场景中，目标都是促进不断壮大的 Kubernetes 社区与 OpenStack 社区之间思想的互相授粉。OpenStack 社区自身包含多个项目，广泛覆盖上述两种用例所需的支撑能力，包括：

- [Kolla](http://governance.openstack.org/reference/projects/kolla.html) —— 提供 OpenStack 服务容器，以及用于运营 OpenStack 云的部署工具。
- [Kuryr](http://governance.openstack.org/reference/projects/kuryr.html) —— 在容器网络/存储框架模型与 OpenStack 基础设施服务之间提供桥接。
- [Magnum](http://governance.openstack.org/reference/projects/magnum.html) —— 为 OpenStack 提供「容器即服务」。
- [Murano](http://governance.openstack.org/reference/projects/murano.html) —— 为 OpenStack 提供应用目录（Application Catalog）服务，其中包括对 Kubernetes 本身以及由 Kubernetes 管理的容器化应用的支持。

此外还有一批示例模板，用于借助 OpenStack 的编排服务（[Heat](http://governance.openstack.org/reference/projects/heat.html)）来部署和配置 Kubernetes 本身，或者配置围绕 Kubernetes 构建的方案，例如 [OpenShift](https://github.com/redhat-openstack/openshift-on-openstack/)。虽然这些做法各有优劣，但共同点是：能够或有可能使用 Kubernetes，并在条件允许时利用它与 OpenStack 服务之间更深的集成。

目前 SIG 的参与者来自广泛的组织，包括但不限于：CoreOS、eBay、GoDaddy、Google、IBM、Intel、Mirantis、OpenStack Foundation、Rackspace、Red Hat、Romana、Solinea、VMware。

SIG 当前正在[整理这些方案的相关信息](https://docs.google.com/document/d/1wNl_xcITKwzUsFNRu5npUTJuh9pbJAdzzpG6Cd2Fcp0/edit?ts=57033dd6)，以帮助 Kubernetes 用户穿行 OpenStack 生态，同时收集反馈——面对所提出的各项需求，哪种方案对运维者最友好。

**Kubernetes 在 OpenStack Summit Austin**

[OpenStack Summit](https://www.openstack.org/summit/austin-2016/) 于 4 月 25 日至 29 日在奥斯汀举行，其中安排了大量与容器以及使用 Kubernetes 做容器管理相关的议程。如果你打算来奥斯汀，可以在线查看[日程](https://www.openstack.org/summit/austin-2016/summit-schedule/)，里面有若干与 [Kubernetes](https://www.openstack.org/summit/austin-2016/summit-schedule/global-search?t=Kubernetes) 以及整体[容器化](https://www.openstack.org/summit/austin-2016/summit-schedule/global-search?t=containers)相关的演讲和动手工作坊。Kubernetes OpenStack SIG 的成员尤其希望听取运维者在「[Ops: Containers on OpenStack](https://www.openstack.org/summit/austin-2016/summit-schedule/events/9500)」和「[Ops: OpenStack in Containers](https://www.openstack.org/summit/austin-2016/summit-schedule/events/9501)」两场工作坊中的想法。

Kubernetes 社区的专家也会在 Container Expert Lounge 现场解答你的迫切问题。休息室位于 Austin Convention Center 的四层。

关注 [@kubernetesio](https://twitter.com/kubernetesio) 和 [#OpenStackSummit](https://twitter.com/search?q=%23openstacksummit)，可以在整周内跟进 Kubernetes 在 OpenStack Summit 上的最新动态。

**与我们联系**

如果你对 Kubernetes 和 OpenStack 感兴趣，有几种参与方式：

- 给 [SIG-OpenStack 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-openstack)发邮件
- 在 [Kubernetes Slack](http://slack.k8s.io/) 上和我们聊：[#sig-openstack 频道](https://kubernetes.slack.com/messages/sig-openstack/)，以及 freenode 上的 #openstack-kubernetes
- 参加我们每两周一次、太平洋时间下午 2 点的会议；通过[会议记录](https://docs.google.com/document/d/1iAQ3LSF_Ky6uZdFtEZPD_8i6HXeFxIeW4XtGcUJtPyU/edit)里的 zoom 视频会议接入。

> 💡 **译注**：文中两个场景看似只是方向相反，实际上对应两套完全不同的信任边界。第一种（K8s 管跑在 OpenStack 上的负载）里，OpenStack 是 IaaS 底座，Kubernetes 是它上面的租户；第二种（K8s 管 OpenStack 服务）里，Kubernetes 反而成了底座，OpenStack 的 API 服务被拆成容器交给它调度——这正是 Kolla 与后续 OpenStack-Helm 走的路线。分不清这两者，就会误以为 Kolla、Magnum 是竞争关系，其实它们服务的是不同的层次。

## 总结

- 分清两个集成方向是读懂这一整片生态的前提：OpenStack 当底座时用 Magnum / Kuryr，Kubernetes 当底座时用 Kolla；Heat 模板两者都能用。
- 四个 OpenStack 项目的分工可以按「管什么」记：Kolla 管服务的容器化与部署，Kuryr 管网络与存储的模型对接，Magnum 管容器集群的供给，Murano 管应用目录。
- SIG 的第一项产出是文档而不是代码，这是新兴交叉领域的常态：在实现收敛之前，先把方案空间和运维者反馈收集起来更有价值。
- 这是一篇 2016 年的介绍文章，具体的会议时间、Slack 频道、项目归属都已发生变化；把它当作历史切片读，而不是当作当前的参与指南。
- 注意「inter-pollination」这类原文表述在中文里没有对应词，直译成「互相授粉」保留了原意，但读者应理解为「两个社区双向交流、互相借用设计思路」。
