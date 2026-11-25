# 在 CNCF 集群上部署 1000 节点 OpenShift（第一部分）

> 原文标题：Deploying 1000 nodes of OpenShift on the CNCF Cluster (Part 1)
> 原文链接：https://www.cncf.io/blog/2016/08/23/deploying-1000-nodes-of-openshift-on-the-cncf-cluster-part-1/
> 发布日期：2016-08-23
> 原文作者：Jeremy Eder（Red Hat，Senior Principal Software Engineer）

---

## 核心要点

- Red Hat 只从 CNCF 的 1000 节点集群里获批 300 个节点，于是先铺 OpenStack Platform 8（Liberty）做虚拟化，再在上面装基于 Kubernetes 1.3 的 OpenShift Container Platform 3.3（当时仍是 beta）。
- 单次测试的目标规模是 13,000 个 namespace、52,000 个 Pod、78,000 个 Template、260,000 个 Secret、39,000 条 Route，全部由 cluster-loader 用一份 YAML 驱动。
- 巨大的对象数量把 etcd 的单次测试磁盘峰值推到 12.5GB，Red Hat 对大环境 etcd 的容量建议因此上调到 20GB。
- Kubernetes PR #29093 让 master 在约 13,000 个项目 / 52,000 个 Pod 时进入 panic 与重启的循环（约 19:00 出现），该缺陷已在上游和 OpenShift 3.3 产品中修复。
- OpenShift 3.3 随附的 Ansible 2.1 让 100+ 节点的安装变慢并触发 OOM；与 Ansible 社区联合优化后，3.3 alpha 的 100 节点安装回到约 22 分钟。

## 导读

这是一份大集群压测的现场记录，回答的问题是「把 OpenShift 推到 1000 节点、52,000 个 Pod 时，哪一层先撑不住」。结论不是某个组件崩了，而是三处具体的容量与代码问题：etcd 的磁盘水位、Kubernetes master 的一处 panic 缺陷、以及 Ansible 在大量主机上的内存与耗时回归。读完你能拿到一份真实的对象数量清单、一个可复用的压测工具（cluster-loader）的工作方式、以及大环境里 etcd 该给多少磁盘这种可以直接抄进参考设计的数字。文中「硬件」「软件」两节及若干拓扑图在抓取时只留下占位符，缺失部分不做推测补齐。

---

想象一下：在自愈集群上立起数千个租户、数千个应用，跑着数千个 Docker 格式的容器镜像与路由；再往前一步，这些镜像只要往 registry 上传一次就能全部更新，且不停机。我们在 1000 节点集群上、跑在 Red Hat OpenStack 之上的 [Red Hat OpenShift Container Platform](https://github.com/openshift/origin/blob/master/README.md) 上做到了这件事。本文讲我们是怎么部署的：

| ****Kubernetes 对象**** | ****数量**** |
| --- | --- |
| [Nodes](https://docs.openshift.com/enterprise/3.2/architecture/infrastructure_components/kubernetes_infrastructure.html#node) | 1,000 |
| [Namespaces（projects）](https://docs.openshift.com/enterprise/3.2/architecture/core_concepts/projects_and_users.html#namespaces) | 13,000 |
| [Pods](https://docs.openshift.com/enterprise/3.2/architecture/core_concepts/pods_and_services.html#pods) | 52,000 |
| [Build Configs](https://docs.openshift.com/enterprise/3.2/architecture/core_concepts/builds_and_image_streams.html#builds) | 39,000 |
| [Templates](https://docs.openshift.com/enterprise/3.2/architecture/core_concepts/templates.html) | 78,000 |
| [Image Streams](https://docs.openshift.com/enterprise/3.2/architecture/core_concepts/builds_and_image_streams.html#image-streams) | 13,000 |
| [Deployment Configs 与 Services](https://docs.openshift.com/enterprise/3.2/architecture/core_concepts/deployments.html#deployments-and-deployment-configurations) | 39,000（含 13,000 个 Replication Controller） |
| [Secrets](https://docs.openshift.com/enterprise/3.2/dev_guide/secrets.html) | 260,000 |
| [Routes](https://docs.openshift.com/enterprise/3.2/architecture/core_concepts/routes.html) | 39,000 |

[云原生计算基金会（CNCF）](https://www.cncf.io/)的使命，是创造并推动一种新的计算范式被广泛采用——这种范式面向现代分布式系统环境，能够扩展到数万个自愈的多租户节点。愿景很好，但怎么走到那里？

CNCF 社区把 [CNCF cluster](https://www.cncf.io/cluster) 开放出来推进这一使命。它由 1000 个节点组成，对开源社区是一项很有用的公共设施。高端裸机的大片算力并不常见，过去 8 周里 Red Hat 的工程师们把这个环境用得相当充分——为我们的客户压测开源方案。

## 为什么要先上 OpenStack？

CNCF 的 1000 个节点里，我们只获批了 300 个；而我们要测的是扩到 1000 节点，于是决定自己再部署一层 OpenStack：部署基于 OpenStack Liberty 的 [Red Hat OpenStack Platform 8](https://github.com/redhat-openstack)，由它提供虚拟机，再在虚拟机上安装 Red Hat [OpenShift Container Platform 3.3](https://github.com/openshift/origin/blob/master/README.md)（基于 Kubernetes 1.3，当时仍在 beta）。

OpenShift Container Platform 跑在 OpenStack 之上也是常见的客户配置，我们同样想把它压一压。未来我们期待做这样一个测试场景：直接把 OpenShift 部署到 1000 节点的裸机集群上，并在这里的后续博文中给出部署、性能及其他问题的对比。

许多云原生系统正在转向容器打包、动态管理与微服务化。[Red Hat OpenShift Container Platform](https://github.com/openshift/origin/blob/master/README.md)（构建在 [Red Hat Enterprise Linux](https://www.redhat.com/en/technologies/linux-platforms/enterprise-linux)、[Docker](https://github.com/docker) 与 [Kubernetes](https://github.com/kubernetes/kubernetes) 之上）正是这一形态的典型。Red Hat OpenShift Container Platform 与 Red Hat OpenStack Platform 都是可规模化部署的现代分布式系统。

本文记录的是我们在 CNCF 环境上持续测试的第一阶段。

我们成功地在自愈集群上立起了数千个租户、数千个应用、数千个 Docker 格式的容器镜像、Pod 与路由，它们全部可以通过一次新的 registry 上传完成更新，且不需要停机。这很漂亮——一个基于领先的 Kubernetes 编排项目的 1000 节点容器平台，能承载来源多样的巨大应用负载。即便在这样的负载水平下，我们仍有充裕的余量。

> 💡 **译注**：这里最容易被读错的是「为什么不直接在裸机上测」。答案藏在数字里：CNCF 只给了 300 台机器，而目标是 1000 节点，多出来的一层虚拟化不是为了演示 OpenStack，而是把 300 台物理机切成 1000 个节点的手段。代价是每台物理机要承载 3–4 个节点，性能数据里混进了 hypervisor 的开销，所以文中反复强调「未来会做裸机直接部署的对比」。读这份数据时应当把它当成 **OpenShift-on-OpenStack 的组合表现**，而不是 OpenShift 单独的上限；同理，后面出现的 panic、Ansible OOM 这类问题，也分别归属于 Kubernetes 与安装器两个不同层次，与虚拟化层无关。

## 硬件

（原文此处为硬件清单截图，staging 抓取时仅留下图片占位，具体型号与数量未保留。）

## 软件

（原文此处为软件清单截图，staging 抓取时仅留下图片占位，版本明细未保留。）

## 目标

1. 1000 节点 OpenShift 集群与参考设计
2. 把系统推到极限
3. 找出可提升容量与性能的配置改动与最佳实践
4. 记录问题并在上游提交 issue，条件允许时提交补丁

在 CNCF 环境内，Red Hat 工程师部署了一套 OpenShift-on-OpenStack 环境。考虑到我们[此前](http://www.zdnet.com/article/openstack-the-telecoms-cloud-of-choice/)对这两个产品可扩展性与性能的经验，我们先着手搭一套能满足上层 OpenShift 扩展性测试需要的 OpenStack 环境。

我们用了三台 OpenStack controller，并配置 OpenStack 把 VM 放在每个节点的本地 NVMe 磁盘上。随后配置两个 host aggregate 组，以便同时跑两套独立的 1000 节点 OpenShift 集群来并行推进工作。我们把 Neutron 配置为使用 VXLAN 隧道，并按我们的 [OpenShift v3 Scaling, Performance and Capacity Planning](https://access.redhat.com/articles/2191731) 指南创建了 flavor。

下图是这套环境的逻辑结构：一个 [TripleO](https://wiki.openstack.org/wiki/TripleO) director 节点同时充当 jumpbox/utility 节点，三台 OpenStack controller 通过镜像服务（Glance）为 300 个 OpenStack 节点提供镜像。

{{< figure src="/images/posts/cncf/001-deploying-1000-nodes-of-openshift-on-the-cncf-cluster-part-1/01-topology.svg" caption="三层结构：300 个 CNCF 节点先被 OpenStack 切成虚拟机（VM 落在本地 NVMe，镜像由 Glance 分发），OpenShift 3.3 再装在这些 VM 上；上层看到的是 1000 个节点，而物理机只有 300 台。" >}}

这套部署拓扑代表了大规模 OpenShift-on-OpenStack 部署的最佳实践。

为加快安装、减轻支撑系统（也就是 yum 仓库与 Docker registry）的压力，我们预先在每个节点上拉好了必需的 OpenShift 容器。

搭起这朵云花的时间和精力比预想的少，部分要归功于 OpenStack、[Ansible](https://www.ansible.com/) 与 Kubernetes 背后的开源社区。这些社区在把项目往各个方向推、拉、扭，也在造工具让客户满意——Ansible 社区尤其乐于助人、迭代飞快。

当租户、host aggregate、网络与基础镜像都导入 Glance 之后，我们就可以开始部署 OpenShift Container Platform 了。（原文此处附有一张所建环境的架构图，staging 抓取时图片未保留。）

更具体一些，我们在两个 host aggregate 中分别部署了以下内容：

（原文此处为两张表格：一张列出数量、类型、用途/备注与 flavor（EC2 规格）信息，另一张列出 flavor 名称、vCPU、RAM 与磁盘信息。staging 抓取的 Markdown 未保留表格内容。）

## 负载

为达成把 OpenShift 扩到 1000 节点的主要目标，Red Hat 的 OpenShift 性能与扩展性团队写了若干测试框架（当然是[开源的](https://github.com/openshift/svt)），用来驱动 Kubernetes 与 OpenShift。

我们用来往 OpenShift 环境里灌内容的主力工具叫 [cluster-loader](https://github.com/openshift/svt/tree/master/openshift_scalability)。它接收一个 yaml 文件作为输入，文件里描述你想要的完整环境：

> 我想要这样一个环境：数千个 deployment config（其中包含 service 与 replication controller），再加数千条 route、Pod（每个自动挂一个持久存储卷）、secret、image stream、build 定义等等。

cluster-loader 为 Kubernetes 提供了灵活、成熟、功能丰富的扩展性测试能力。你只需要改 yaml 的内容，就能表达你期望的环境长什么样。如果你已经为自己的内部应用栈写好了模板，也有负载生成器，把它们指给 cluster-loader 很容易，还可以在 yaml 配置里给它们传测试专用的变量。

除 cluster-loader 之外，我们在同一个仓库里还写了应用性能、网络性能、可靠性与磁盘 I/O 性能的自动化。

我们用于 1000 节点测试的 cluster-loader yaml 配置如下（原文此处附配置文件，staging 抓取时未保留）。这份配置表达的是要创建：

- 20000 个 project（namespace），并在每个 project 内再创建
  - 1 个 user
  - 3 个 build config
  - 6 个 template
  - 1 个 image stream
  - 2 个 deploymentconfig，各带一个 256 字节的环境变量
  - 1 个 deploymentconfig，带 2 个 replication controller 与一个 256 字节的环境变量
  - 20 个 secret
  - 3 条 route

这份配置代表了共享 Web 托管集群中开发者所用功能的一个合理组合。

配置的最后一段是「tuningset」——cluster-loader 的限速机制，它每次创建 5 个 project，每个之间等 250ms，每批 5 个之间等 10 秒。不过考虑到我们要达到的规模，这一段在本次测试中没有启用。

下图是这次压测的写入链路，以及故障点在链路上的位置：

{{< figure src="/images/posts/cncf/001-deploying-1000-nodes-of-openshift-on-the-cncf-cluster-part-1/02-load-path.svg" caption="cluster-loader 按 yaml 批量建对象，经 OpenShift master 写入 etcd；panic 循环发生在 master 这一环（Kubernetes #29093），而 etcd 的 12.5GB 峰值是同一批对象的另一面。" >}}

由于这次测试创建了数量惊人的 Kubernetes「对象」，我们注意到 etcd 占用了相当多的磁盘空间，因此我们对大环境的 etcd 容量建议提高到了 20GB（测试中的峰值为 12.5GB；原文此处附监控截图，staging 抓取时未保留）。

测试过程中遇到的另一个问题是 <https://github.com/kubernetes/kubernetes/pull/29093>：表现为 kubernetes master 服务反复 panic 与重启的循环，大约发生在 19:00（此时约 13,000 个 cluster-loader project、52,000 个 Pod）。该问题已在上游以及 OpenShift 3.3 产品中解决。

> 💡 **译注**：这几个数字值得停下来想一下它们之间的关系，因为这决定了 20GB 这个建议该怎么用。一次测试里 Pod 数与 project 数并不线性相关——每个 project 会带出 3 个 build config、2 个 deployment config、若干 replication controller，而 deployment config 一滚动就会产生新的 Pod 与 ReplicaSet 历史；etcd 里膨胀最快的往往不是 Pod 本身，而是这些「历史对象」。所以 12.5GB 是**一个特定的对象组合**压出来的水位，不是「52,000 Pod = 12.5GB」的换算率。把建议翻倍到 20GB 的真正含义是：给 compaction 与快照留出余量，避免在写入高峰时磁盘先满、进而触发 etcd 的 NOSPACE 告警把整个集群变成只读。这是大集群最常见的一类「不是 bug 的宕机」。

## 顺路去 Ansible 那边转了一圈

有点意外的是，我们用 CNCF 的过程还顺路拐进了 Ansible 的地盘。OpenShift 的产品安装器是用 Ansible 写的，它是业界真正复杂的 role 与 playbook 的优秀参考。为满足客户需求，OpenShift 3.3 内置了 Ansible 2.1，后者带来了更先进的证书管理等能力。和任何一次大版本升级一样，不只是 Ansible 内部，OpenShift 安装器里也发生了大量重构与优化。

当我们开始对 OpenShift 3.3 最早的几个构建做规模测试时，首先注意到大规模安装（100+ 节点）比过去更慢。此外我们还看到 Ansible 的内存用量上升，过程中甚至撞到了几次 OOM。

我们做了一些排查，发现用户在几周前就[报过这个 issue](https://github.com/ansible/ansible/issues/16749)，修复工作已经在进行。我们与 Ansible 的 James Cammarata 和 Andrew Butcher 合作，对 Ansible core 以及 OpenShift 使用它的方式都做了性能优化。

更新后的代码合入 Ansible 与 OpenShift 之后，OpenShift 3.3 alpha 的 100 节点安装恢复正常——大约 22 分钟，内存用量也回到预期水平，与 Ansible 1.9 的资源需求相当。

（原文此处附有展示 Ansible、CPU 与内存使用情况的性能曲线截图，staging 抓取时未保留。）

## 小结

与 CNCF 集群打交道，让我们在几个可以向 Kubernetes 持续贡献价值的关键领域学到了重要经验，包括：

1. 为更多类型的负载增加编排层支持，
2. 坚定地走向 core+plugin 模型，
3. 为高性能负载提供更优雅的支持，
4. 继续打磨对开发者友好的工作流，兑现云原生计算的承诺。

在 CNCF 的 1000 节点集群上做基准测试，给了我们大量信息。把这批新实验室设备上线时确实有些磨合的阵痛，我们与 Intel 的实验室支持同事紧密协作，才把环境成功部署起来。我们很快会向 [cncf/cluster](https://github.com/cncf/cluster) 提交 Pull Request，继续测试裸机场景，并在后续博文（第二部分）中发布结果。

想了解 Red Hat 性能与规模工程团队接下来在做什么？可以看我们的 [Trello 看板](https://trello.com/b/M1bpo55E/scalability)。

---

## 总结

- **虚拟化是手段不是目的**：300 个物理节点 → 1000 个节点，是为了在受限的机器配额下达到目标规模；因此这套数据反映的是 OpenShift-on-OpenStack 的组合表现，把它当作 OpenShift 的裸机上限会读错。
- **压测工具决定结论的形状**：cluster-loader 用一份 yaml 描述整个环境（project、build config、template、route、secret 的配比），换一份 yaml 就是另一个实验。想复现或质疑这些数字，先看它那份配置里各对象的比例。
- **etcd 是大集群里最先告急的资源**：12.5GB 的峰值来自「每 project 多个 deployment config + 历史对象」的组合，20GB 的建议本质是给 compaction 与快照留余量，避免 NOSPACE 让集群整体只读。
- **规模一到，问题会分属不同层次**：PR #29093 是 Kubernetes master 的代码缺陷（约 13,000 项目 / 52,000 Pod 处触发），Ansible 的变慢与 OOM 是安装器的性能回归（issue #16749）。定位大集群故障时先分清是控制面代码、安装器还是容量配置，别把三层混成一团。
- **这份记录的价值在「过程」而非「结论」**：目标是 1000 节点与参考设计，实际产出是三处具体修复与一条容量建议；这类压测真正留下的资产通常就是这些可回填到参考设计里的数字。
