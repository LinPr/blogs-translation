# 京东从 OpenStack 转向 Kubernetes 的历程

> 原文标题：Inside JD.com's Shift to Kubernetes from OpenStack
> 原文链接：https://kubernetes.io/blog/2017/02/inside-jd-com-shift-to-kubernetes-from-openstack/
> 发布日期：2017-02-10
> 原文作者：京东基础架构平台部（Infrastructure Platform Department）

---

## 核心要点

- 京东在 2014 年用 OpenStack + Novadocker driver 把容器当虚拟机管，做出第一代容器引擎 JDOS 1.0；到 2016 年 11 月线上已跑 15 万个容器，单集群规模 4,000–10,000 个计算节点。
- 2016 年启动的 JDOS 2.0 换到 Kubernetes 之上：以 docker 镜像为核心打通从源码到镜像再到部署的 CI/CD，镜像内含完整应用栈，部署即构建。
- 平台引入 system / application / Pod 三层抽象，一个 system 直接对应一个 namespace，GitLab、Jenkins、Harbor、Logstash、Prometheus 自身也跑在该集群里。
- 网络沿用第一代方案：基于 OpenStack Neutron 的 VLAN 模型，每个 Pod 独占一个 Neutron port 和独立 IP；自研 CNI 插件 Cane 把 kubelet 与 Neutron 对接，并代理 LoadBalancer 与内部 DNS。
- 在部分 IDC 试验在线任务与离线任务混部，整体资源利用率比 JDOS 1.0 提升约 30%；JDOS 2.0 已接入约 20% 的应用，2 个集群日常运行约 2 万个 Pod。

## 导读

这篇文章讲的是国内超大型电商的一次平台换代：为什么把已经跑得很顺的 OpenStack 容器方案推倒，换成 Kubernetes。作者把路径分成三段——物理机时代、JDOS 1.0 的容器化时代、JDOS 2.0 的应用容器平台，重点交代了后者的架构选择：镜像里装完整软件栈、以 system/application/Pod 三层建模、网络继续用 Neutron 的 VLAN 而非另起一套。文中给出的数字很具体：申请资源从一周缩短到几分钟、单集群上万节点、混部后资源利用率提升约 30%。读完你能看清一次真实的平台迁移里，哪些是必须换掉的抽象，哪些是值得保留的存量资产。

---

*编者按：今天的文章由京东基础架构平台部团队撰写，讲述他们从 OpenStack 迁移到 Kubernetes 的过程。京东是中国最大的公司之一，也是第一家进入《财富》全球 500 强的中国互联网公司。*

**集群建设的历史**

**物理机时代（2004–2014）**

2014 年之前，公司的应用全部部署在物理机上。在物理机时代，从申请资源到应用上线平均要等一周。由于缺乏隔离，应用之间会相互影响，埋下大量潜在风险。当时每台物理机上的 tomcat 实例平均不超过 9 个。物理机资源浪费严重，调度也不灵活。物理机一旦故障，应用迁移要花上几个小时；自动扩缩容更无从谈起。为了提升应用部署效率，我们自研了编译打包、自动部署、日志采集、资源监控等一批系统。

**容器化时代（2014–2016）**

2014 年秋，在首席架构师刘海峰带领下，基础架构平台部（[IPD](https://github.com/ipdcode)）开始寻找新的解法，Docker 进入了我们的视野。当时 Docker 正在崛起，但还略显单薄，在生产环境上缺乏经验。我们对 Docker 做了反复测试，并做了定制修改以修复若干问题，例如 device mapper 导致的系统崩溃以及一些 Linux 内核 bug。我们还在 Docker 上补充了不少新特性，包括磁盘限速、容量管理、镜像构建时的层合并等。

为了把容器集群管好，我们选择了 OpenStack + Novadocker driver 的架构，把容器当作虚拟机来管理。这就是京东第一代容器引擎平台 JDOS 1.0（JD Datacenter Operating System）。JDOS 1.0 的主要目标是把基础设施容器化，从此所有应用都跑在容器里，而不再跑在物理机上。在应用运维方面，我们充分利用了已有的工具。开发者申请生产环境计算资源的时间从一周缩短到几分钟。计算资源池化之后，哪怕扩容 1,000 个容器也能在秒级完成。应用实例之间彼此隔离。应用的平均部署密度与物理机利用率都提升了三倍，带来了可观的经济收益。

我们在每个 IDC 部署集群，并提供统一的全局 API 以支持跨 IDC 部署。生产环境中单个 OpenStack 分布式容器集群最多有 10,000 个计算节点，最少 4,000 个。第一代容器引擎平台（JDOS 1.0）成功支撑了 2015 与 2016 年的「6.18」和「11.11」大促。到 2016 年 11 月，线上已有 150,000 个容器在运行。

*「6.18」与「11.11」是京东最受关注的两场线上促销，类似黑五。2016 年 11 月 11 日的履约订单量达到 3,000 万单。*

在开发与推广 JDOS 1.0 的实践中，应用是从物理机直接迁移到容器上的。本质上，JDOS 1.0 是一个 IaaS 实现，因此应用部署仍然严重依赖编译打包与自动部署工具。但 JDOS 1.0 的实践非常有意义。第一，我们成功把业务搬进了容器；第二，我们对容器网络与存储有了深入理解，知道如何把它们打磨到最好；第三，这些经验为我们开发全新的应用容器平台打下了坚实基础。

**新的容器引擎平台（JDOS 2.0）**

**平台架构**

当 JDOS 1.0 从 2,000 个容器增长到 100,000 个容器时，我们启动了新的容器引擎平台（JDOS 2.0）。JDOS 2.0 的目标不只是基础设施管理平台，而是一个面向应用的容器引擎平台。在 JDOS 1.0 与 Kubernetes 的基础上，JDOS 2.0 整合了 JDOS 1.0 的存储与网络，打通了从源码到镜像、再到部署的 CI/CD 流程。同时，JDOS 2.0 提供日志、监控、排障、终端与编排等一站式服务。JDOS 2.0 的平台架构如下表所示。

| 功能 | 产品 |
| --- | --- |
| 源码管理 | Gitlab |
| 容器工具 | Docker |
| 容器网络 | Cane |
| 容器引擎 | Kubernetes |
| 镜像仓库 | Harbor |
| CI 工具 | Jenkins |
| 日志管理 | Logstash + Elastic Search |
| 监控 | Prometheus |

在 JDOS 2.0 中，我们定义了两个层级：系统（system）与应用（application）。一个系统由若干应用组成，一个应用由若干提供相同服务的 Pod 组成。通常，一个部门可以申请一个或多个系统，系统直接对应 Kubernetes 的 namespace。这意味着同一系统的 Pod 会处在同一个 namespace 中。

下图对比两代平台的定位差异——同样是把应用放进容器，但抽象层级与交付方式已经完全不同：

{{< figure src="/images/posts/kubernetes/143-inside-jd-com-shift-to-kubernetes-from-openstack/02-jdos-1-vs-2.svg" caption="JDOS 1.0 是 IaaS 层的容器化，镜像里只有操作系统与运行时，应用仍靠自动部署工具铺开；JDOS 2.0 把应用栈打进镜像，用 system / application / Pod 三层建模，交付的边界从「机器」挪到了「应用」。" >}}

JDOS 2.0 的大多数组件（GitLab / Jenkins / Harbor / Logstash / Elastic Search / Prometheus）本身也以容器方式部署在 Kubernetes 平台上。

**一站式方案**

1. JDOS 2.0 以 docker 镜像为核心实现持续集成与持续部署。
2. 开发者把代码推送到 git。
3. Git 触发 jenkins master 生成构建任务（build job）。
4. Jenkins master 调用 Kubernetes 创建 jenkins slave Pod。
5. Jenkins slave 拉取源码，编译打包。
6. Jenkins slave 把产物与 Dockerfile 发送到装有 docker 的镜像构建节点。
7. 镜像构建节点构建镜像。
8. 镜像构建节点把镜像推送到镜像仓库 Harbor。
9. 用户在不同 zone 创建或更新应用 Pod。

上面这九步在平台内部收敛成一条链路，其中最难的一步——为一次构建临时准备一台机器——被 Kubernetes 直接消掉了：

{{< figure src="/images/posts/kubernetes/143-inside-jd-com-shift-to-kubernetes-from-openstack/01-cicd.svg" caption="JDOS 2.0 的 CI/CD 链路：Jenkins master 不再维护固定的 slave 池，而是让 Kubernetes 为一个构建任务临时创建 slave Pod，构建结束即回收。" >}}

JDOS 1.0 中的 docker 镜像主要由操作系统与应用的运行时软件栈组成，因此应用部署仍依赖自动部署等工具。而在 JDOS 2.0 中，应用部署在镜像构建阶段就完成了，镜像包含完整的软件栈（包括应用本身）。有了这样的镜像，我们就能在任何环境中实现「按设计运行应用」的目标。

**网络与外部服务负载均衡**

JDOS 2.0 沿用 JDOS 1.0 的网络方案，它基于 OpenStack Neutron 的 VLAN 模型实现。该方案能在容器之间提供高效通信，非常适合公司内部的集群环境。每个 Pod 在 Neutron 中占用一个 port，拥有独立 IP。基于容器网络接口标准（[CNI](https://github.com/containernetworking/cni)），我们开发了新项目 Cane，用于集成 kubelet 与 Neutron。

同时，Cane 也负责 Kubernetes service 中 LoadBalancer 的管理。当 LoadBalancer 被创建/删除/修改时，Cane 会调用 Neutron 中 lbaas 服务对应的创建/移除/修改接口。此外，Cane 项目中的 Hades 组件为 Pod 提供内部 DNS 解析服务。

> 💡 **译注**：为什么京东不另起一套 overlay 网络，而是继续复用 Neutron？因为存量资产就在这里：IDC 级的 VLAN 网络、负载均衡、防火墙策略和运维体系都已按这套模型建成，Pod 直接拿到 VLAN 内真实 IP，与物理机、LB 处在同一个平面，省掉了封装开销和 MTU 调优，监控与 ACL 也不用重做。代价同样明确——Pod 密度受 VLAN 与 IP 地址池、Neutron port 数量约束，跨 IDC 通信要靠 Neutron 的全局能力，CNI 插件也因此必须深度耦合 Neutron 而非只做本地的 veth 接线。

*Cane 项目的源码目前仍在完善中，不久会在 GitHub 上发布。*

**灵活调度**

JDOS 2.0 接入了包括大数据、Web 应用、深度学习等多种类型的应用，并采用更多样、更灵活的调度方式。在部分 IDC，我们试验性地混部在线任务与离线任务。与 JDOS 1.0 相比，整体资源利用率提升了约 30%。

**小结**

Kubernetes 丰富的功能让我们可以把更多精力放在平台的整个生态上（例如网络性能），而不是平台本身。特别是 SRE 们非常认可 replication controller 的能力：借助它，应用的扩缩容可以在几秒内完成。JDOS 2.0 目前已接入约 20% 的应用，部署了 2 个集群，日常运行约 20,000 个 Pod。我们计划接入公司更多应用，替换现有的 JDOS 1.0，也乐于在这个过程中与社区分享经验。

感谢 Kubernetes 以及其他开源项目的所有贡献者。

*——京东基础架构平台部团队*

- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提出问题（或回答问题）
- [下载](http://get.k8s.io/) Kubernetes
- 通过 [Slack](http://slack.k8s.io/) 与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- 这次迁移的实质不是换一个编排器，而是换抽象层级：JDOS 1.0 把容器当虚拟机，交付单位是机器；JDOS 2.0 把应用栈打进镜像，交付单位是应用，于是「部署」这件事前移到了镜像构建阶段。
- 保留下来的东西和换掉的东西同样重要。网络没换——继续用 Neutron 的 VLAN 模型，Pod 拿真实 IP；换掉的是 OpenStack 作为编排层的位置，改由 Kubernetes 承担调度与副本管理。判断标准很朴素：存量抽象还能不能表达新需求。
- 自研组件都卡在边界的缺口上：Cane 补 kubelet 与 Neutron 之间缺失的 CNI 适配，顺带代理 LoadBalancer 与内部 DNS；Harbor、GitLab、Jenkins 则被容器化后一起交给 Kubernetes 调度。
- 数字说明收益来源：申请资源从一周到几分钟，是池化；1,000 个容器秒级扩容，是调度；利用率提升约 30%，是混部在线与离线任务。三者不是同一件事，落地节奏也不同。
- 文章成文于 2017 年初，JDOS 2.0 只接入了约 20% 的应用，属于双平台并行期。它给不出「一次切换成功」的结论，但给出了一个可复用的替换路径：先容器化基础设施，再应用化，最后才谈混部与利用率。
