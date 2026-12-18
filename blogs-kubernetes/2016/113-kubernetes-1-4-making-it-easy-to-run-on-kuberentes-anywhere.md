# Kubernetes 1.4：让 Kubernetes 在任何地方都易于运行

> 原文标题：Kubernetes 1.4: Making it easy to run on Kubernetes anywhere
> 原文链接：https://kubernetes.io/blog/2016/09/kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere/
> 发布日期：2016-09-26
> 原文作者：Aparna Sinha（Google）

---

## 核心要点

- 1.4 的头号主题是**降低安装与使用门槛**：kubeadm 把引导集群压缩成 `kubeadm init` 与 `kubeadm join` 两条命令，不再需要复杂脚本。
- 安装被进一步简化为「用系统包管理器装」：Kubernetes 与其依赖被打包进 Red Hat、Ubuntu Xenial 等主流发行版，可 `apt-get` / `yum` 直接安装。
- 有状态应用支持集体前进：`ScheduledJob` 进入 Alpha、init-containers 进入 Beta、**Dynamic PVC Provisioning 进入 Beta**，并引入 `StorageClass` 允许管理员暴露多个 provisioner 供用户选择。
- 集群联邦（Federation）补齐三块：Federated ReplicaSets 与 Federated Services 进入 Beta，还新增 secrets、events、namespaces；Federated Ingress 以 Alpha 起步，先在 GCP 上提供跨集群的单一 L7 全局负载均衡 VIP。
- 多租户安全补上两个抓手：**Pod Security Policy** 让管理员控制 Pod/容器 security context 的创建与校验，**AppArmor** 支持让用户用一个字段就把容器跑在指定 profile 里。
- 调度与可靠性增强：inter-pod affinity/anti-affinity 进入 Alpha，关键 add-on 获得优先级调度，Pod Disruption Budget 用于限制节点升级等操作一次性删掉的 Pod 数量；同时上线了与 CLI 有 90% 对齐度的 Dashboard UI。

## 导读

这是一份典型的版本发布公告，但它的分量不在功能清单的长短，而在于它标记了 Kubernetes 从「能跑」转向「好装」的拐点。1.0 GA 之后 15 个月里，用户反馈最集中的诉求就是「让 Kubernetes 本身更容易安装和使用」，1.4 的绝大部分工作都在回应这一点：kubeadm 第一次让普通用户不靠厂商脚本就能起一个集群，`StorageClass` 第一次让存储从「管理员手工建 PV」变成了「用户声明、系统供给」。读完你能快速判断哪些能力在这个版本里只是 Alpha（不建议上生产）、哪些已经 Beta 可用，也能看清联邦、多租户安全、调度这三条线在当时各自走到了哪一步。

---

今天我们很高兴地宣布 Kubernetes 1.4 发布。

自 15 个多月前正式 GA 以来，Kubernetes 持续成长，并在业界获得了广泛采用。从全新的初创公司到大型企业，用户都在描述 Kubernetes 在为构建、部署和管理分布式应用上带来了多么大的不同。然而，我们收到的首要用户诉求之一，是让 Kubernetes 本身更容易安装和使用。我们认真对待了这一反馈，1.4 因此包含多项重大改进。

这些安装与可用性方面的增强，是社区协同工作的成果——来自 SIG-Cluster-Lifecycle 的 20 多位贡献者走到一起，大幅简化了 Kubernetes 的用户体验，覆盖安装、启动、证书生成、服务发现、网络以及应用部署等方面。

本版本的其他产品亮点还包括：在任意云上简化集群部署、有状态应用的简便安装，以及大幅扩展的集群联邦（Cluster Federation）能力——它让跨多个集群、多个云的部署变得直截了当。

**新增内容：**

**两条命令创建集群** —— 要开始使用 Kubernetes，用户必须先供给节点、安装 Kubernetes 并引导集群。用户的一个常见诉求是：在任意云（公有云、私有云或裸金属）上都有一个简单、可移植的方式来完成这件事。

- Kubernetes 1.4 引入了 ['kubeadm'](https://kubernetes.io/docs/getting-started-guides/kubeadm/)，把引导过程缩减为两条命令，不涉及任何复杂脚本。Kubernetes 安装完成后，`kubeadm init` 启动 master，`kubeadm join` 把节点加入集群。
- 安装还被「把 Kubernetes 与其依赖一起打包」进一步简化，覆盖包括 Red Hat 与 Ubuntu Xenial 在内的多数主流 Linux 发行版。这意味着用户现在可以用 `apt-get`、`yum` 这类熟悉的工具安装 Kubernetes。
- 附加组件的部署（例如 overlay 网络）借助 [DaemonSet](https://kubernetes.io/docs/admin/daemons/) 可以缩减为一条命令。
- 支撑这份简洁的，是新的证书 API 及其在 kubelet [TLS bootstrap](https://kubernetes.io/docs/admin/master-node-communication/#kubelet-tls-bootstrap) 中的应用，以及一个新的发现 API。

**扩展的有状态应用支持** —— 云原生应用天生为容器而写，但许多既有应用还需要额外特性才能轻松容器化。最常见的是批处理、数据库和键值存储这类有状态应用。在 Kubernetes 1.4 中，我们引入了一系列简化此类应用部署的特性，包括：

- [ScheduledJob](https://kubernetes.io/docs/user-guide/scheduled-jobs/) 以 Alpha 形式引入，让用户可以按固定间隔运行批处理作业。
- init-containers 进入 Beta，回应了「在启动主应用之前先运行一个或多个容器」的需求，例如在启动数据库或多层应用时对依赖排序。
- [Dynamic PVC Provisioning](https://kubernetes.io/docs/user-guide/persistent-volumes/) 进入 Beta。该特性现在让集群管理员可以暴露多个存储 provisioner，并允许用户通过新的 Storage Class API 对象进行选择。
- 针对 MariaDB、MySQL、Jenkins 这类常见有状态应用，经过整理与预测试的 [Helm charts](https://github.com/kubernetes/charts) 将可以通过 Helm 包管理器第 2 版实现一条命令启动。

**集群联邦 API 的扩充** —— 全球客户最常提的能力之一，是构建横跨多个区域与多个云的集群来运行应用。

- [Federated Replica Sets](https://kubernetes.io/docs/user-guide/federation/replicasets/) Beta —— 副本现在可以跨越部分或全部集群，从而实现跨区域或跨云复制。联邦副本总数以及各集群的相对权重／副本数，由一个 federated replica-set controller 持续调和，以确保你在每个区域／云中都拥有所需的 pod。
- Federated Services 现在进入 Beta，同时 [secrets](https://kubernetes.io/docs/user-guide/federation/secrets/)、[events](https://kubernetes.io/docs/user-guide/federation/events) 与 [namespaces](https://kubernetes.io/docs/user-guide/federation/namespaces) 也被加入联邦 API。
- [Federated Ingress](https://kubernetes.io/docs/user-guide/federation/federated-ingress/) Alpha —— 从 Google Cloud Platform（GCP）开始，用户可以创建一个单一的 L7 全局负载均衡 VIP，覆盖部署在 GCP 内一个集群联邦中的各项服务。借助 GCP 中的 Federated Ingress，外部客户端指向单个 IP 地址，就会被送到该 GCP 联邦中任意区域或可用区里最近、且有余量的集群。

**容器安全支持** —— 多租户集群的管理员需要有能力在租户、基础设施组件和系统最终用户之间提供不同的权限集合。

- [Pod Security Policy](https://kubernetes.io/docs/user-guide/pod-security-policy/) 是一个新对象，让集群管理员可以控制 pod／容器 security context 的创建与校验。管理员可以把 service account、组和用户与一组约束关联起来，从而定义 security context。
- 新增 [AppArmor](https://kubernetes.io/docs/admin/apparmor/) 支持，让管理员能运行更安全的部署，并对系统做更好的审计与监控。用户只需设置一个字段，就能把容器配置为在指定的 AppArmor profile 中运行。

**基础设施增强** —— 我们继续基于用户与生态的需求，扩充 Kubernetes 的调度器、存储与客户端能力。

- 调度器 —— 为希望自定义 Kubernetes 如何共置或分散 pod 的用户，引入 [inter-pod affinity 与 anti-affinity](https://kubernetes.io/docs/user-guide/node-selection/) Alpha。同时为 DNS、Heapster、Kube Dashboard 这类[集群附加组件提供优先级调度能力](https://kubernetes.io/docs/admin/rescheduler/#guaranteed-scheduling-of-critical-add-on-pods)。
- 中断 SLO —— 引入 Pod Disruption Budget，用于限制集群管理操作（例如节点升级）在任一时刻删除 pod 所带来的影响。
- 存储 —— 新增 Quobyte 与 Azure Data Disk 的[卷插件](https://kubernetes.io/docs/user-guide/volumes/)。
- 客户端 —— 新增 Swagger 2.0 支持，使非 Go 客户端也能使用。

**Kubernetes Dashboard UI** —— 最后，一个外观出色的 Kubernetes [Dashboard UI](https://github.com/kubernetes/dashboard#kubernetes-dashboard)，与 CLI 有 90% 的功能对齐度，用于一目了然的日常管理。

> 💡 **译注**：为什么这一版里「同时出现 Alpha / Beta」需要特别留意？在 Kubernetes 的成熟度模型里，Alpha 意味着功能可能随时改动甚至被移除、API 字段名会变、默认关闭且不保证向后兼容；Beta 则表示 API 形状基本稳定、默认开启，但仍可能在后续版本中做不兼容调整（1.4 时代的 `storage.k8s.io/v1beta1`、`batch/v1alpha1` 就是这种状态）。所以同一份公告里，`ScheduledJob`（Alpha，后来演化为 CronJob）、Federated Ingress（Alpha，仅 GCP）都不宜直接放进生产路径，而 Dynamic PVC Provisioning、init-containers 这类 Beta 特性可以先在非关键业务上验证再推广。

完整更新列表见 GitHub 上的 [release notes](https://github.com/kubernetes/kubernetes/pull/33410)。除了功能本身，Kubernetes 开发中最令人印象深刻的方面是贡献者社区。1.4 版本尤其如此，它的全貌将在接下来几周里逐步展开。

**可用性**

Kubernetes 1.4 可在 [get.k8s.io](http://get.k8s.io/) 下载，也可通过托管在 [GitHub](http://github.com/kubernetes/kubernetes) 上的开源仓库获取。想开始使用 Kubernetes，可以试试 [Hello World 应用](https://kubernetes.io/docs/hellonode/)。

想参与这个项目，请加入[每周社区会议](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)，或从这里标记为 help 的条目开始贡献。

**用户与案例研究**

自 Kubernetes 1.0 GA 发布以来的 15 个月里，这个项目的[采用度与热度](http://kubernetes.io/case-studies/)超出了所有人的想象。Kubernetes 在数百家组织的生产环境中运行，还有数千个组织正在开发阶段。以下是运行 Kubernetes 的公司的一些独特亮点：

- **[Box](https://www.box.com/)** —— 把推出服务的时间从六个月缩短到不到一周。[阅读更多](https://blog.box.com/blog/kubernetes-box-microservices-maximum-velocity/)关于 Box 如何在 Kubernetes 上运行关键任务生产服务的内容。
- **[Pearson](https://www.pearson.com/)** —— 最小化了复杂度，提升了工程师生产力。[阅读](http://kubernetes.io/case-studies/pearson) Pearson 如何用 Kubernetes 重塑这家全球最大的教育公司。
- **[OpenAI](https://openai.com/)** —— 一家非营利的人工智能研究公司，用 Kubernetes 构建了[深度学习基础设施](https://openai.com/blog/infrastructure-for-deep-learning/)，以最大化研究人员的工作效率，让他们能专注于科学。

我们非常感谢 900 多位贡献者的社区，他们贡献了 5000 多次 commit，才让这次发布成为可能。想更近距离了解社区是如何使用 Kubernetes 的，欢迎参加用户大会 [KubeCon](http://events.linuxfoundation.org/events/kubecon)，直接听取用户和贡献者的分享。

**保持联系**

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

感谢你的支持！

## 总结

- 1.4 的定位要放在时间线上看：1.0 GA 后 15 个月，用户最痛的不是缺功能而是装不上。kubeadm 与发行版打包这两件事，把「装 Kubernetes」从专家任务降级成了普通系统管理操作。
- `StorageClass` 是这一版里影响最长远的设计。它把「管理员预建 PV」改成「管理员声明存储类别、用户按名申请」，存储第一次在 Kubernetes 里获得了类似计算资源的抽象层级——今天所有 CSI 驱动的 StorageClass 用法都可以追溯到这个 Beta。
- 联邦（Federation）在这个版本达到功能高峰（ReplicaSets/Services Beta，Ingress Alpha），但它的架构假设是「控制面集中、集群同构」，后来被多集群管理工具取代。读这段历史时要区分「当时确实可用」与「后来被证明是死路」，不要把 Federated Ingress 这类仅 GCP 可用的 Alpha 能力当作通用方案。
- 多租户安全的两块拼图在这一版出现：Pod Security Policy 管「容器能声明什么权限」，AppArmor 管「容器运行时能做什么」。PSP 本身后来在 1.25 被移除，但它试图回答的问题（谁能创建什么样的 Pod）仍然由 Pod Security Admission 与各种策略引擎接管。
- 公告里 Alpha 与 Beta 混排，是判断「能不能用」的关键信息：Alpha 不要上生产，Beta 可以在非关键路径验证。1.4 的 `ScheduledJob` 后来改名 CronJob，正说明 Alpha 阶段的字段与语义都可能变动。
- Pod Disruption Budget 是这一版最容易被忽略但最实用的特性：它不阻止运维操作，只约束「自愿中断」一次能动多少 Pod。节点升级、集群缩容这类日常操作如果没有 PDB，服务可用性就只能靠运气。
