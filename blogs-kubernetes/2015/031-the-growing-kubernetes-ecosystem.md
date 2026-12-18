# 不断壮大的 Kubernetes 生态

> 原文标题：The Growing Kubernetes Ecosystem
> 原文链接：https://kubernetes.io/blog/2015/07/the-growing-kubernetes-ecosystem/
> 发布日期：2015-07-24
> 原文作者：Martin Buhr（Google）

---

## 核心要点

- 2015 年 7 月 Kubernetes v1 发布当周，生态的竞争焦点已经不是「能不能编排」，而是「怎么装、怎么托管、怎么进企业」：本文一口气列了 13 家厂商方案加 5 家服务伙伴。
- CoreOS 的 Tectonic Preview 把 Kubernetes 1.0、7x24 企业支持、指南与培训打包出售，是「有主张的企业发行版」这一品类的开端。
- Kismatic 给纯开源 Kubernetes 补上 RBAC、Kerberos、LDAP/AD 集成与审计——这些能力当时并不在上游，而是发行商以插件形式外挂的。
- Jenkins 的 Kubernetes 插件把 slave 做成按构建任务弹性创建、构建完即销毁的 Docker 容器，是「按需 Pod 化 CI worker」的早期形态。
- 同一时期出现了 Biarca、Cloud Technology Partners、DoIT、OpenCredo、Pythian 五家服务伙伴，说明采用瓶颈已从技术转向组织与技能。

## 导读

这是一篇典型的生态盘点稿：Kubernetes v1 刚发布，作者把当时围绕它做发行版、平台集成、存储与网络插件、培训咨询的公司列了一圈。它回答的问题不是「Kubernetes 有什么功能」，而是「谁在把它变成企业能买、能装、能用的东西」。读完你会发现两条线索：一是几乎所有厂商都在补同一批缺口（安装、认证、审计、网络），二是这些外挂能力后来大多被上游吸收，发行商不得不重新寻找差异点。这也是理解 Kubernetes 生态演化节奏的一份原始切片。

---

过去一年，Kubernetes 项目势头惊人，本周早些时候发布的 [Kubernetes v1](https://tectonic.com/) 把这一势头推到了顶点。与此同时，Kubernetes 周边的生态也在开花结果，我们想借此机会介绍一些我们看到的、比较酷的东西。

### CloudBees 与 Jenkins

[CloudBees](https://www.hds.com/corporate/press-analyst-center/press-releases/2015/gl150721.html) 和 Jenkins 社区做了一个 Kubernetes 插件，让 Jenkins slave 可以被构建成 Docker 镜像，并跑在由 Kubernetes 管理的 Docker 主机上——既可以是 Google Cloud Platform，也可以是本地更小规模的 Kubernetes 实例。这些弹性 slave 会在 Jenkins 为它们调度任务时上线，构建完成后被销毁，从而保证 master 总能拿到干净的工作区，同时把构建的资源占用压到最低。

### CoreOS 与 Tectonic

[CoreOS](https://www.kismatic.com/) 推出了 Tectonic，一个「有主张」的 Kubernetes、CoreOS 与 Docker 企业发行版。Tectonic 包含用于工作流与仪表盘的管理控制台、用于构建和共享容器的集成 registry，以及用于自动化部署和定制滚动更新的额外工具。在 KuberCon 上，CoreOS 发布了 Tectonic Preview，让用户可以方便地拿到 Kubernetes 1.0、7x24 企业级支持、Kubernetes 指南与培训，帮企业开始体验 Kubernetes、CoreOS 与 Docker 的威力。

### Hitachi Data Systems

[Hitachi Data Systems](http://info.meteor.com/blog/meteor-and-a-galaxy-of-containers-with-kubernetes) 宣布，Kubernetes 加入了其企业级 Unified Computing Platform（UCP）的已验证方案列表。伴随这一公告，Hitachi 验证了 Kubernetes 与 VMware 可以在 UCP 平台上并排运行，为容器化应用与传统虚拟化负载提供了一套企业级方案。

### Kismatic

[Kismatic](https://mesosphere.com/training/kubernetes/) 为纯开源 Kubernetes 提供企业支持。他们发布了专为生产级企业环境打造的开源、且带商业支持的 Kubernetes 插件。现在任何 Kubernetes 部署都能受益于模块化的基于角色的访问控制（RBAC）、用于基础认证的 Kerberos、LDAP/AD 集成、丰富的审计能力，以及与平台无关的 Linux 发行版软件包。

### Meteor Development Group

[Meteor Development Group](https://www.mirantis.com/blog/kubernetes-docker-mirantis-openstack-6-1/) 是 JavaScript 应用平台 Meteor 的创造者，他们用 Kubernetes 构建 [Galaxy](https://www.mirantis.com/blog/kubernetes-docker-mirantis-openstack-6-1/)，用来在生产环境跑 Meteor 应用。Galaxy 会从免费的测试应用一路扩展到适合生产的高可用托管。

### Mesosphere 与 DCOS

Mesosphere 把 Kubernetes 作为一等公民纳入了其数据中心操作系统（DCOS）平台。借助 DCOS，企业可以在数千个节点上部署 Kubernetes——既可以是裸金属也可以是虚拟机，既可以跑在本地也可以跑在云上。Mesosphere 还推出了 [Kubernetes 训练营](http://www.opencontrail.org/opencontrail-kubernetes-integration/)（Kubernetes Training Bootcamp）的 beta，并表示未来会提供更多内容。

### Mirantis

[Mirantis](http://pachyderm.io/) 正在让混合云应用可以跨 OpenStack 以及其他支持 Kubernetes 的云运行。一个 OpenStack Murano 应用包支持完整的应用生命周期动作，例如部署、创建集群、创建 pod、向 pod 添加容器、扩容与缩容。

### OpenContrail

[OpenContrail](http://www.platalytics.com/) 正在开发 kubernetes-contrail 插件，目标是把 Kubernetes 的集群管理能力与 OpenContrail 的网络服务自动化能力缝合起来。考虑到 Kubernetes 天然的、事件驱动的 pod 与 service 抽象，基于 OpenContrail 的虚拟网络策略方法与编程 API 去做网络服务策略的执行，只是一个简单的扩展。

### Pachyderm

[Pachyderm](https://github.com/metral/corekube) 是一个容器化的数据分析引擎，它提供 Hadoop 的广泛功能，同时具备 Docker 的易用性。用户只需把数据分析逻辑放进容器，Pachyderm 就会把计算分发到数据所在之处。他们刚刚发布了在 Kubernetes 上的完整部署（用于本地部署），以及在 Google Container Engine 上的部署，从而免去了自己运行集群的全部运维开销。

### Platalytics

[Platalytics, Inc](http://www.redhat.com/en/about/blog/welcoming-kubernetes-officially-enterprise-open-source-world) 宣布为其 Spark 应用平台推出「一键部署到任何地方」的能力。它基于 Kubernetes、Docker 和 CoreOS，可以把 Apache Hadoop、Spark 以及 Platalytics 平台以单击的方式简单、自动地部署到所有主流公有云，包括 Google、Amazon、Azure、DigitalOcean，以及私有本地云。它还支持混合云场景，让公有云与私有云上的资源可以混着用。

### Rackspace 与 Corekube

[Rackspace](https://github.com/metral/corekube) 打造了 Corekube，作为在 OpenStack 上部署 Kubernetes 的简单快捷方式。它使用一套由 etcd、fleet 和 flannel 协同的解耦基础设施，让用户不必手动折腾就能试用 Kubernetes 与 CoreOS。

### Red Hat

[Red Hat](http://www.redhat.com/en/about/blog/welcoming-kubernetes-officially-enterprise-open-source-world) 长期支持 Kubernetes，也是该项目的重要贡献者。用他们自己的话说：「从 Red Hat Enterprise Linux 7 和 Red Hat Enterprise Linux Atomic Host，到 OpenShift Enterprise 3 以及即将推出的 Red Hat Atomic Enterprise Platform，我们非常适合把容器创新带入企业，并以 Kubernetes 作为编排的共同骨干。」

### Redapt

[Redapt](http://www.redapt.com/kubernetes/%20%E2%80%8E) 正在推出一系列交钥匙的本地 Kubernetes 方案，与 Kubernetes 伙伴生态中的其他伙伴共同打造。其中包括利用 CoreOS/Tectonic、Mirantis OpenStack 和 Mesosphere 平台做管理与供给的设备。Redapt 还提供私有云、公有云与多云方案，帮助客户把 Kubernetes 部署顺利、快速地推入生产。

---

与此同时，我们也看到一批服务伙伴涌现出来，帮助客户采用 Kubernetes 与容器：

### Biarca

[Biarca](http://biarca.io/building-distributed-multi-cloud-applications-using-kubernetes-and-containers/) 用 Kubernetes 来简化应用部署，并通过有策略管理的 policy，在可用的混合云与多云集群之间按需扩展。他们网站上的一段视频演示了如何用 Kubernetes 在基于 OpenStack 的私有云里部署应用，并用 GCE 这样的公有云来应对应用的突发需求。

### Cloud Technology Partners

[Cloud Technology Partners](http://www.cloudtp.com/container-adoption-services/) 开发了一套以 Kubernetes 为核心的容器服务方案，帮助企业落地容器最佳实践、采用与实施。这套方案帮助组织理解容器如何带来竞争优势。

### DoIT International

[DoIT International](http://doit-intl.com/kubernetes) 提供一个 Kubernetes 训练营，由一系列动手练习与穿插的小讲座组成，覆盖容器基础、使用 Docker、Kubernetes 和 Google Container Engine 等实操主题。

### OpenCredo

[OpenCredo](https://www.opencredo.com/2015/04/20/kubernetes/) 除了咨询与方案交付，还提供一门实操型、实验式的容器与调度器课程。这门为期三天的课程让开发团队快速上手，并在真实场景中有效使用容器，内容涵盖容器总体概念以及 Docker 和 Kubernetes。

### Pythian

[Pythian](http://www.pythian.com/google-kubernetes/) 专注于帮助客户设计、实现和管理那些直接贡献营收与业务成功的系统。他们提供小型、[训练有素且经验丰富的数据专家专职团队](http://www.pythian.com/blog/lessons-learned-kubernetes/)，具备帮助公司用容器解决大数据问题所需的深厚 Kubernetes 与容器经验。

> 💡 **译注**：为什么这份名单上的公司几乎都在做「安装 + 认证 + 网络 + 培训」？因为 1.0 的上游只承诺了 API 与核心控制器（apiserver、scheduler、controller-manager、kubelet、kubectl），而把集群从零台机器变成可用状态所需的证书生成、CNI 网络、认证授权、审计这些都交给外部。于是 2015 年的差异化空间天然落在「最后一公里」：谁能把 241 步安装收敛成一键、谁能把 RBAC 和 Kerberos 拼进企业已有的目录服务，谁就能卖。反过来说，这也解释了后来几年发行商不断被「上游化」挤压的原因——kubeadm（2016 年 alpha）、RBAC 进核心（1.6 起默认）、authentication webhook，一项项把外挂搬进了上游。读这份名单时不妨把它当成为「哪些能力终将被内核吸收」的清单。

- [←上一篇](https://kubernetes.io/blog/2015/07/weekly-kubernetes-community-hangout_23/)
- [下一篇→](https://kubernetes.io/blog/2015/08/Weekly-Kubernetes-Community-Hangout/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **v1 发布当周生态就已成规模**：13 家企业级方案 + 5 家服务伙伴，覆盖发行版、平台集成、网络、数据分析、CI 与培训，说明 Kubernetes 从项目走向产品的速度极快。
- **发行商的差异点集中在「上游不做的事」**：证书与安装、RBAC、Kerberos/LDAP 集成、审计、Murano 式的应用编排包。这些后来大部分被上游吸收，是判断发行商长期价值的关键坐标。
- **托管与「免运维」是另一条主线**：Pachyderm 强调「消除自己跑集群的全部开销」，Tectonic 强调 7x24 支持，本质都是把运维复杂度打包出售。
- **服务伙伴的集体出现是采用曲线变陡的信号**：当咨询、训练营、三天课程同时出现，说明真正的门槛已经从「有没有功能」变成「团队会不会用、组织愿不愿改」。
- **容易踩的坑是照抄厂商话术**：本文是 Google 员工撰写的生态盘点，各家的能力描述来自厂商自述；「已支持」「正在开发」「beta」在文中混用，判断成熟度时要以实际可用性为准。
