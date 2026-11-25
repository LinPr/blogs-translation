# CNCF 加入 Google Summer of Code 2019：17 名实习生，覆盖 containerd、CoreDNS、Kubernetes、OPA、Prometheus、Rook 等项目

> 原文标题：CNCF joins Google Summer of Code 2019 with 17 interns, projects for containerd, CoreDNS, Kubernetes, OPA, Prometheus, Rook and more
> 原文链接：https://www.cncf.io/blog/2019/08/23/cncf-joins-google-summer-of-code-2019-with-17-interns-projects-for-containerd-coredns-kubernetes-opa-prometheus-rook-and-more/
> 发布日期：2019-08-23

---

## 核心要点

- 2019 年 GSoC 从 63 个国家接收 1,276 名学生，分配到 201 个开源组织；GSoC 举办 15 届累计接收 109 个国家的 14,000+ 学生，为 651 个项目写了 3,500 万行以上代码。
- CNCF 这一届带 17 名实习生，是历年规模最大的一届，导师全部来自社区内公司（Sysdig、IBM、Red Hat、Alibaba、Grafana、Kinvolk、Styra 等）。
- 17 个项目分布是 Prometheus 5 个、Kubernetes 4 个、其余 8 个各 1 个（Falco、containerd、CoreDNS、Linkerd/Envoy、OPA、rkt、Rook、TiKV），集中在性能剖析、调度与设备拓扑、存储与快照、策略与安全四类缺口上。
- Prometheus 一家占了 5 个名额，其中两个直接改 TSDB 与查询引擎：正则匹配器拆分与 postings 压缩。
- 编码阶段于 8 月 19 日结束，CNCF 表示后续会单独发布进展报告——本文只是项目名单与目标，不含完成度结论。

## 导读

这篇是 CNCF 参加 2019 年 Google Summer of Code 的公告，主体是一份 17 条「学生 + 导师 + 项目目标」的清单，而不是技术文章。它回答了三个问题：GSoC 这个项目本身的规模有多大、CNCF 在其中承担什么角色、当年这 17 个暑期项目分别要解决云原生栈里的哪个具体缺口。读完你能看清 2019 年社区最缺人的地方在哪——存储快照与多网卡、GPU 与设备拓扑、Prometheus 的查询与压测基建，几乎每一条都是当时生产环境的真实痛点。文中所有项目描述都是立项时的目标，能不能落地要看后续报告。

---

自 2005 年起，[Google Summer of Code](https://g.co/gsoc)（GSoC）已经接收了来自世界各地的数千名大学生，让他们用整个暑假写代码、了解开源社区。今年 GSoC 从 63 个国家接收了 [1,276 名学生](https://opensource.googleblog.com/2019/05/google-summer-of-code-2019-statistics.html)，进入 201 个开源组织工作。这个项目今年已是第 15 届，累计接收来自 109 个国家的 14,000 多名学生，他们一共为 651 个开源项目写了超过 3,500 万行代码。

被接收的学生有机会在导师带领下工作，并成为活跃开源社区的一员。CNCF 很荣幸是这些社区之一，今年夏天我们带了 17 名实习生——这是历年最大的一届。社区导师与实习生配对，帮他们推进 CNCF 项目的某些具体方面。

> 💡 **译注**：GSoC 不是传统意义上的「公司实习」，它由 Google 出资给学生发津贴，学生远程为自己社区中意的开源组织做项目，导师是项目维护者而非 HR。因此判断一届 GSoC 的产出，不看「招了多少人」，而看这些项目最终有没有合入上游主干——这也是原文结尾特意说明「进展稍后另行报告」的原因。

“CNCF 高度支持 GSoC 的使命，很高兴今年再次参与，并以创纪录的 17 名实习生展示了范围很广的云原生贡献。开源正在接管世界，这个项目已经成为学生影响我们共同依赖的未来技术的重要催化剂。”—— Chris Aniszczyk，CTO，Cloud Native Computing Foundation（CNCF）

CNCF 项目、导师和学生的更多细节见下文。编码阶段已于 8 月 19 日结束，我们会很快回报进展！

---

**Falco**

*项目：Falco 引擎性能分析与优化*

学生：[Mattia Lavacca](https://www.linkedin.com/in/mattia-lavacca-737084154/?originalSubdomain=it)，都灵理工大学（意大利）

导师：

- [Michael Ducy](https://github.com/mfdii)，Sysdig
- [Leonardo Di Donato](https://github.com/leodido)，Sysdig
- [Loris Degioanni](https://github.com/ldegio)，Sysdig

这个项目要建立一套追踪与剖析 Falco Engine 性能的机制。首先要监测并记录 Falco 现有的性能约束，再基于这些信息放宽已发现瓶颈的影响，对 Falco 引擎做优化。最后给出性能改进分析，并把结果与初始状态对比。

**containerd**

*项目：containerd 的远程 blob 存储*

学生：[Yeshwanth Reddy Karnatakam](https://www.linkedin.com/in/golazynani/?originalSubdomain=in)，Reva University（印度）

导师：

- [Phil Estes](https://github.com/estesp)，IBM

这个项目要让 containerd 能为镜像内容（layer blob）使用远程 blob 存储。

**CoreDNS**

*项目：CoreDNS 支持基于源 IP 的查询阻断/放行*

学生：[An Xiao](https://github.com/ihac)，浙江大学（中国）

导师：

- [Yong Tang](https://github.com/yongtang)，MobileIron

当 CoreDNS 在公网或 Kubernetes 集群内部提供 DNS 服务时，入站 DNS 查询的源 IP 是一个重要身份标识。出于安全考虑，应当只允许特定查询（来自指定源 IP 或 CIDR 段）通过，以防服务器被攻击。这个项目的目标是为 CoreDNS 提供类似防火墙的、基于源 IP 的阻断/放行机制。启用我们写的插件（名为 firewall）后，用户可以为任意 DNS 查询定义 ACL，例如允许授权查询做递归，或阻断未授权查询访问受保护的 DNS 区域。

**Kubernetes**

*项目：为外部 Manila provisioner 实现卷快照支持*

学生：[Róbert Vašek](https://github.com/gman0?tab=followers)，日利纳大学（斯洛伐克）

导师：

- [Tomáš Smetana](https://github.com/tsmetana)，Red Hat

OpenStack Manila 在云环境中管理共享文件系统。能从容器世界轻松创建和访问这些文件系统被证明非常有用——csi-manila 就是干这个的。处理共享文件系统时另一个高需求特性是打快照，以及在 Kubernetes 这类容器编排器内部从快照创建新的 share。csi-manila 本身是相当新的软件，还缺一些功能，比如实例级快照。这个 GSoC 项目就试图补上这个功能缺口。

**Kubernetes**

*项目：为 Dashboard 增加 Custom Resource Definitions 支持*

学生：[Elijah Oyekunle](https://www.linkedin.com/in/elijahoyekunle/?originalSubdomain=ng)，阿库雷联邦理工大学（尼日利亚）

导师：

- [Marcin Maciaszczyk](https://github.com/maciaszczykm)，Loodse
- [Sebastian Florek](https://github.com/floreks)，Loodse

Kubernetes dashboard 过去支持 Third Party Resources（TPR），但 TPR 在 Kubernetes 中已被 Custom Resource Definitions（CRD）取代。结果是 Dashboard 里原有的 TPR 支持被移除，而 CRD 支持还没补上。这个提案要为 dashboard 提供通用的 Custom Resource Definitions 支持，对齐此前的 TPR 体验。

> 💡 **译注**：TPR 是 Kubernetes 1.7 之前的扩展机制，因为与 API 版本化机制冲突而在 1.8 被废弃、由 CRD 取代。这类「旧机制下线、新机制未接」的空窗在 Dashboard 这种独立仓库里尤其常见，因为 Dashboard 的发版节奏跟 k8s 主干并不同步。

**Kubernetes**

*项目：用 Kubernetes + Kubeflow 运行 GPU 共享工作负载*

学生：[Jianbo Ma](https://github.com/Sakuralbj)，浙江大学（中国）

导师：

- [Lei Zhang](https://github.com/resouer)，Alibaba
- [Jian He](https://github.com/jian-he)，Alibaba
- [Kai Zhang](https://github.com/wsxiaozhang?tab=stars)，Alibaba

GPUSharing 是一个开源项目，利用 Kubernetes 的调度能力和 Device Plugin 的可扩展性来实现 GPU 共享。本项目要把它与 kubeflow/arena 集成。

**Kubernetes**

*项目：为 Dashboard 增加插件机制*

学生：[Ajat Prabha](https://www.linkedin.com/in/ajatprabha/?originalSubdomain=in)，印度理工学院焦特布尔分校

导师：

- [Marcin Maciaszczyk](https://github.com/maciaszczykm)，Loodse
- [Sebastian Florek](https://github.com/floreks)，Loodse

这个项目要为 Kubernetes Dashboard 引入插件机制，内容包括定义插件框架的架构、边界范围、它如何增强 Dashboard UI，以及如何让第三方 API 用来扩展功能。

**Kubernetes**

*项目：节点级硬件设备拓扑感知的 Kubernetes*

学生：[Junjun Li](https://github.com/hellolijj)，浙江大学（中国）

导师：

- [Lei Zhang](https://github.com/resouer)，Alibaba
- [Jian He](https://github.com/jian-he)，Alibaba
- [Kai Zhang](https://github.com/wsxiaozhang?tab=stars)，Alibaba

这个项目要改造现有的 Kubernetes topology manager，使其能感知节点级的通用硬件设备拓扑。这样一来，由于节点上 NVIDIA GPU 设备之间存在数据互连，深度学习训练可以显著提速。

**Linkerd 与 Envoy Proxy**

*项目：多 mesh 性能基准测试工具*

学生：[Shahriyar Mammadov](https://www.linkedin.com/in/sakom/)，国际技术大学 ITU（美国）

导师：

- [Lee Calcote](https://github.com/leecalcote)，SolarWinds

基准测试一直在努力提高性能标准以保持市场相关性，在提升客户忠诚度、SEO 排名等方面也扮演重要角色。同时影响性能的因素很多。在 Web 服务器前面放一个高性能代理非常重要，而这只能靠持续的性能测量与改进来实现。

**Open Policy Agent（OPA）**

*项目：OPA 与 IPTables 集成*

学生：[Urvil Patel](https://www.linkedin.com/in/urvil38/?originalSubdomain=in)，L.D. 工程学院（印度）

导师：

- Reinaldo Penno，Cisco
- [Tim Hinrichs](https://github.com/timothyhinrichs)，Styra

这个项目用 OPA 的策略语言 Rego 来设计 IPTable 规则的布局，实现从该策略生成 IPTables 的算法，并编写把生成的 IPTables 规则装载到 Linux 宿主机的代码。

**Prometheus**

*项目：扩展 Prombench 并为 Prometheus 增加规则格式化*

学生：[Hrishikesh Barman](https://www.linkedin.com/in/hrishikesh-barman-9550b4165/)，Girijananda Chowdhury 管理与技术学院（印度）

导师：

- [Krasi Georgiev](https://github.com/krasi-georgiev)，Red Hat

Prometheus 的基准测试工具 Prombench 将被扩展，以支持更多测试、更新的组件和指标，帮助开发者和用户发现 bug、做扩展性测试。我们要解决的另一个任务是长期存在的 Prometheus 规则格式化问题。

**Prometheus**

*项目：面向 Prometheus TSDB 的 GitHub 集成基准测试工具*

学生：[Vladimir Masarik](https://www.linkedin.com/in/vladimir-masarik-8b4000131/?originalSubdomain=cz)，马萨里克大学（捷克）

导师：

- [Krasi Georgiev](https://github.com/krasi-georgiev)，Red Hat

这个项目要让数据库性能问题更容易被发现。新引入的性能缺陷很难被注意到，靠人工排查发现的过程又很繁琐。Prometheus TSDB 目前还没有这类能力，这个项目就是要补上。计划是编写细粒度的性能测试，并用 Prow（基于 Kubernetes、与 GitHub 集成的 CI/CD 系统）把测试流程自动化。此外，为了便于分析，被测 pull request 的基准结果会与 master 分支的测试结果做对比。幸运的是，实现基准测试的基础设施已部分存在，也已有一些基准测试，这为项目提供了很好的起点。

> 💡 **译注**：在 TSDB 这类存储引擎上，「性能回归」往往不是功能挂了，而是某条查询慢了几倍或内存涨了一点。把基准测试挂到每一个 PR 上、并与 master 基线做差分对比，才可能在合并前拦住回归——这是 Prometheus 后来持续投入压测基建的起点。

**Prometheus**

*项目：用正则匹配器做集合查找优化与 Postings 压缩*

学生：[Zhiqi Wang](https://www.linkedin.com/in/zhiqi-wang-43a041147/)，卡内基梅隆大学（美国）

导师：

- [Ganesh Vernekar](https://github.com/codesome)，Grafana

正则匹配器的一个常见用法是查询匹配一组标签值的所有 series，例如 `up{instance=~"foo|bar|baz"}`。Grafana 的模板变量功能是这种模式的重度用户。我们的目标是识别并把它拆成三个不同的匹配器，各自选中三种情况，从而让 Grafana 生成的模板化查询快得多。Postings 是一组数字的列表，这些数字是对包含某个标签对的 series 的引用，用作查找所需 series 的索引表。这个项目要研究并实现针对这些结构的压缩。

**Prometheus**

*项目：继续处理 Prombench 中的低垂果实问题*

学生：[Nikita Kokitkar](https://www.linkedin.com/in/nikita-kokitkar-0b0208144/)，浦那计算机技术学院（印度）

导师：

- [Krasi Georgiev](https://github.com/krasi-georgiev)，Red Hat

这个项目要处理一些待办工作：检查 Prow 能否被 GitHub Actions 取代、如何拿到没有空洞的指标，以及其他标为「低垂果实」的问题。

**rkt**

*项目：通过实现 runc stage2 支持 OCI runtime spec*

学生：[Alejandro Germain](https://www.linkedin.com/in/apgermain/?trk=people_directory&originalSubdomain=uk)，赫特福德大学（英国）

导师：

- [Iago López Galeiras](https://github.com/iaguis)，Kinvolk GmbH

rkt 实现了 appc 容器规范的 App Container Executor 规范，并用 systemd unit 属性来落地其特性。但要用同样的方式实现 OCI runtime spec 并不合适，因为 systemd unit 属性与规范定义的内容并不一致。这个项目的目标是用 runc 替换 systemd unit 属性，从而实现 OCI runtime spec。

**Rook**

*项目：为 Rook 存储提供方支持多网络接口*

学生：[Giovan Isa Musthofa](https://www.linkedin.com/in/giovanism/?originalSubdomain=id)，印度尼西亚大学

导师：

- [Dmitry Yusupov](https://github.com/dyusupov)，Nexenta Systems

这个项目要新建一套 API，为 Rook 存储提供方启用多网络接口。目前 Rook 的存储提供方只有「用 hostNetwork 或不用」两个选项。新 API 将用于为 Rook 集群定义网络资源，Rook operator 消费并管理这些定义，从而对存储提供方的网络访问实现更细粒度的控制。

**TiKV**

*项目：RocksDB 自动调参提案*

学生：[Yuanli Wang](https://www.linkedin.com/in/pentium/)，明尼苏达大学（美国）

导师：

- [Wu Sheng](https://github.com/wu-sheng)，Tetrate

这个项目要用机器学习方法自动调节数据库配置。

## 总结

- 这届 GSoC 的 17 个项目基本可以按「性能」「存储」「调度与设备」「策略与安全」四类归档，其中 Prometheus 独占 5 个名额，说明 2019 年社区最缺的是可观测性与压测基建的人力。
- 存储方向异常密集：containerd 远程 blob、csi-manila 快照、Rook 多网卡，三个项目都指向同一个问题——Kubernetes 的存储抽象在「快照」「跨网络访问」「镜像分发」这些边缘场景上还不完整。
- 本文只写了立项目标，没有任何完成度数据；引用这些项目时不能当作「已交付功能」，真实结果要看上游仓库的合并记录与后续进展报告。
- 一个容易忽略的细节：CoreDNS 的 firewall 插件和 OPA 的 iptables 集成本质上是同一类工作——把「策略」从散落的配置收敛成可编程、可审计的规则源。
