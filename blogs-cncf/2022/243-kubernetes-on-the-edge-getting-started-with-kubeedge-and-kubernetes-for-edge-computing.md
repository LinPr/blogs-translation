# Kubernetes 上边缘：用 KubeEdge 入门边缘计算

> 原文标题：Kubernetes on the edge: getting started with KubeEdge and Kubernetes for edge computing
> 原文链接：https://www.cncf.io/blog/2022/08/18/kubernetes-on-the-edge-getting-started-with-kubeedge-and-kubernetes-for-edge-computing/
> 发布日期：2022-08-18

---

## 核心要点

- Gartner 的数据显示，当时只有 10% 的数据在传统数据中心之外产生和处理，预计到 2025 年这一比例将升至 75%；McKinsey 认为未来 5–7 年边缘计算涉及的硬件价值可达 2000 亿美元。
- 边缘侧最大的价值来自三条：省带宽（实时处理后再上传低粒度数据）、降延迟（减少回源次数）、提升可靠性（断网时本地仍能工作）。
- KubeEdge 的边缘组件只需 70MB 内存即可与云端通信并部署容器；在丢包等不可靠网络下它能保持 6ms 响应时间，而 K3s、K8s、MicroK8s 接近 1 秒。
- 官方伸缩测试显示单集群可承载 100,000 个并发边缘节点、管理超过 1,000,000 个活跃 Pod；作为对照，默认 Kubernetes 的最佳实践上限是 5,000 节点 / 150,000 Pod。
- 独立安全审计未发现严重漏洞，只有少量中危问题且已快速修复。
- 架构上分两侧：云侧 CloudCore（CloudHub / EdgeController / DeviceController），边缘侧 EdgeCore（EdgeHub / Edged / MetaManager / EventBus / ServiceBus / DeviceTwin / Mappers）。

## 导读

这篇文章回答的是：边缘计算听起来很美，但它到底省了什么、Kubernetes 为什么适合边缘、以及 KubeEdge 相对原生 K8s 补了哪些坑。作者给出的路径是先把边缘计算的价值（成本、性能、可靠性、隐私）讲清楚，再对比三种 Kubernetes 边缘部署架构，最后落到 KubeEdge 的组件划分与真实案例。读完你能拿到 KubeEdge 云边两侧各组件的职责清单、几个可量化的性能数字，以及 Hong Kong–Zhuai–Macau 大桥、中国电信 CDN 这类规模化落地场景的参考。

---

开发者总是在设法提升软件的可靠性与性能，同时尽可能降低成本。实现这一目标的一种方式就是边缘计算，它正在各行业快速普及。

根据 [Gartner](https://www.gartner.com/smarterwithgartner/what-edge-computing-means-for-infrastructure-and-operations-leaders) 的数据，今天只有 10% 的数据在传统数据中心之外产生和处理。到 2025 年，由于物联网（IoT）的快速扩张以及嵌入式设备上可用的算力增加，这一数字将升至 75%。McKinsey 已经识别出 100 多个不同的用例，并认为未来 5–7 年内边缘计算将创造[价值 2000 亿美元的硬件市场](https://www.mckinsey.com/industries/technology-media-and-telecommunications/our-insights/new-demand-new-markets-what-edge-computing-means-for-hardware-companies)。

在本文中，你将了解 [Kubernetes](https://kubernetes.io/) 如何成为企业在其技术栈中落地边缘计算的领先工具之一。你会学到边缘计算的普遍收益、Kubernetes 为边缘计算带来的具体好处，以及如何用 KubeEdge 针对边缘场景优化 Kubernetes。

## 边缘计算的收益

为企业引入新技术的唯一理由，应当是它确实创造了价值。边缘计算有大量炒作，某种程度上已经成了一个流行词，但如果使用得当，它对企业的真实意义是什么？我们来看边缘计算的几个主要收益。

### 成本节省

对于数据量很大的某些工作负载，在边缘处理数据可能比支付在云端处理这些数据所需的带宽费用更划算。在某些情况下，计算也可以放到客户端设备上（例如用户的电脑或手机），以减轻你自己服务器的负载。

你还可以通过在边缘做实时处理、只把更低粒度的数据发到云端做长期历史[分析](https://www.influxdata.com/time-series-analysis-methods/)，来减少需要付费长期存储的数据量。

### 性能提升

把计算资源移近用户可以降低延迟，用户因此获得更好的体验。这种延迟降低，以及因减少数据中心往返而降低的带宽成本，也意味着新的功能与特性变得可行。

### 可靠性提升

一个恰当设计、充分利用边缘计算的应用，对最终用户来说会更可靠。即使与数据中心的网络连接中断，关键工作仍可借助边缘计算资源完成，例如 IoT 场景。边缘计算有助于减少架构中的单点故障。

### 安全与隐私保护

边缘计算既能提升软件的安全性，也能提升用户的隐私。通过把更多数据留在边缘、远离集中式数据中心，与更传统的架构相比，安全事件的影响范围（blast radius）可以被缩小。另一方面，如果不遵循恰当的安全最佳实践，大量的边缘设备在某些情况下也会让安全变得更困难。

边缘计算还能让遵守数据隐私法规更容易。与其把数据发到云端再存储，不如在用户自己的设备上或边缘侧完成处理，然后删除，或在删除个人可识别信息后再做转换。

## 为什么在边缘使用 Kubernetes？

现在你知道了采用边缘计算有诸多好处，接下来的问题是如何落地。可选方案很多，从自建平台到使用其他公司提供的服务都有。另一种处理边缘计算的策略是使用 Kubernetes。

用 Kubernetes 做边缘计算有多方面优势，既有技术层面的，也有业务层面的。从技术角度看，K8s 本来就是为跨数据中心工作、处理与边缘计算类似的问题而设计的。因此，从多区域数据中心走向多个边缘站点并不是很大的跨越。

从业务角度看，选择 Kubernetes 作为边缘计算平台，你就能获得庞大社区带来的好处：长期来看，这能省下你自己构建许多通用功能的工作量，并确保项目得到维护、安全性有保障。你还能获得大量熟悉 Kubernetes 的开发者，这让招聘和上手都更容易。

## Kubernetes 边缘架构

用 Kubernetes 做边缘计算有多种架构选择。我们来看几种最流行的方案。

用 Kubernetes 做边缘计算的第一种方式，是在每个边缘站点部署一整套集群。如果成本不是主要因素，这可以是高可用集群，也可以是单台服务器。管理所有这些独立集群会带来一些复杂度，需要借助任意主流云厂商的服务，或自建定制工具来监控和管理这些集群。

第二种部署 Kubernetes 的方式，是只在数据中心里保留一个 Kubernetes 集群，然后由部署到各站点的节点完成边缘计算。这种方案更适合资源受限的设备，因为 Kubernetes 集群的控制面及其他任务的开销都在云端管理。这种策略的缺点是网络变得更棘手，因为你需要能够处理连接中断，并处理控制面与边缘站点之间的数据同步。

第三种主要的 Kubernetes 边缘架构与前一种类似，唯一的区别是边缘处理节点使用某种资源极低的边缘设备，由它负责在 Kubernetes 边缘节点与设备本身之间传递数据以供处理。

## Kubernetes 边缘计算的发行版选择

无论是架构还是选用哪个 Kubernetes 发行版，用 Kubernetes 做边缘计算都有多种可选方案。这些发行版解决了让标准 Kubernetes 难以用于边缘计算的一些问题：

- 边缘设备往往没有足够的硬件资源来支撑一套完整的 Kubernetes 基础部署
- Kubernetes 默认对设备离线运行的支持并不好
- 默认不支持 Modbus、UPC UA、Bluetooth 这类非 TCP/IP 协议

为填补这一功能缺口，不同公司创造了几种用于边缘计算的 Kubernetes 发行版。主要选项有 [K3s](https://www.cncf.io/projects/k3s/)、[MicroK8s](https://github.com/canonical/microk8s) 和 [KubeEdge](https://github.com/kubeedge/kubeedge)。本文余下部分将聚焦 KubeEdge 及其为在边缘使用 Kubernetes 带来的好处。

## 什么是 KubeEdge？

[KubeEdge](https://kubeedge.io/en/) 是一个构建在 Kubernetes 之上的开源边缘计算框架，是 CNCF 孵化级[项目](https://www.cncf.io/projects/kubeedge/)。KubeEdge 帮助开发者用同一个统一平台在云端和边缘部署与管理容器化应用。KubeEdge 负责边缘与云基础设施之间的网络、部署与数据同步。

## KubeEdge 的特性与优势

KubeEdge 提供了许多让开发者更省心的特性。我们来看几个让 KubeEdge 在边缘计算场景中脱颖而出的重要特性。

### 韧性

边缘计算与混合架构最大的挑战之一，是如何处理边缘侧的连接性、以及如何把数据从边缘同步到云端。KubeEdge 在基础 Kubernetes 之上提供了额外特性来简化这件事。

这一点会在架构一节更深入地展开，这里先举个例子：KubeEdge 支持用 MQTT 作为边缘节点之间的通信协议。MQTT 是为 [IoT](https://www.influxdata.com/what-is-industry-4-0/) 工作负载设计的，提供了多种处理不可靠网络的方式，这只是 KubeEdge 简化边缘计算的一种方式。

### 低资源占用

KubeEdge 提供了一个边缘组件，用于与云端 Kubernetes 集群通信并部署容器，运行时只需 70MB 内存。在只占用少量资源的同时，KubeEdge 在请求响应时间上仍能胜过其他方案。当面对丢包等不可靠网络时，这种性能差距会更大。在这些条件下，KubeEdge 能保持 6ms 的响应时间，而 K3s、K8s 和 MicroK8s 接近整整一秒。

（来源：<https://elastisys.com/master-thesis-evaluation-of-kubernetes-alternatives-for-fog-computing/>）

### 可伸缩性

最近的一次[性能测试](https://kubeedge.io/en/blog/scalability-test-report/)显示，KubeEdge 成功扩展到 100,000 个并发边缘节点，并在这些边缘节点上管理超过 1,000,000 个活跃 Pod。作为对照，按默认 Kubernetes 的最佳实践[文档](https://kubernetes.io/docs/setup/best-practices/cluster-large/)，不应超过 5,000 个节点或 150,000 个 Pod。

### 安全

KubeEdge 高度重视保护开发者数据的安全。最近一次[独立安全](https://adalogics.com/blog/kubeedge-security-engagement)审计没有发现严重的安全漏洞，只发现少量中危漏洞，且已快速修复。

## KubeEdge 架构与组件

KubeEdge 的架构包含许多不同组件，它们被划分为云侧与边缘侧两部分。本节我们来看 KubeEdge 两侧的主要组件。

{{< figure src="/images/posts/cncf/243-kubernetes-on-the-edge-getting-started-with-kubeedge-and-kubernetes-for-edge-computing/01-architecture.svg"
    caption="KubeEdge 云边分工：云侧 CloudCore 通过 Kubernetes API 感知期望状态并经 CloudHub 下发，边缘侧 EdgeCore 用 EdgeHub 接收、MetaManager 落本地 SQLite、Edged 真正操作容器，设备数据则经 EventBus/DeviceTwin 与 Mappers 回流。" >}}

### KubeEdge 云侧组件

KubeEdge 云侧组件都属于所谓的 “CloudCore”，它负责通过 API 与 Kubernetes 集群通信，再与边缘设备通信。

- **CloudHub** – 与边缘设备上的 EdgeHub 建立 websocket 连接，把云端的变更传递到边缘
- **EdgeController** – 处理边缘上节点与 Pod 的元数据，并允许把云端数据发送到特定的边缘节点
- **DeviceController** – 与 EdgeController 类似，处理特定设备的元数据，使数据能在边缘与云端之间同步

### KubeEdge 边缘侧组件

KubeEdge 边缘侧组件都属于 “EdgeCore”，负责应用容器、设备与云端之间的通信。

- **EdgeHub** – 通过 websocket 连接云端，负责把设备数据传回云端、把云端数据传给设备
- **Edged** – 运行在边缘节点上的 agent，负责管理边缘设备上实际运行的容器与 Pod
- **MetaManager** – MetaManager 处理 Edged 与 EdgeHub 之间的消息，同时通过 SQLite 提供元数据的持久化与查询
- **EventBus** – MQTT 客户端，让边缘设备可以与 MQTT server 交互，为 KubeEdge 提供 pub/sub 能力
- **ServiceBus** – HTTP 客户端，让边缘设备可以通过 HTTP 与其他服务交互
- **DeviceTwin** – 存储设备状态并与云端同步设备状态，同时提供查询接入 KubeEdge 的设备的能力
- **Mappers** – KubeEdge Mappers 让边缘节点可以通过 Modbus、OPC-UA、Bluetooth 等常见 IoT 协议通信。

> 💡 **译注**：云边分离的难点不在「把 Pod 调度到边缘」，而在「边缘断网时控制面还以为它在线」。KubeEdge 的做法是让 Edged 与 MetaManager 在边缘侧保留一份本地状态（SQLite），云边消息由 EdgeHub 缓存重试；所以边缘节点在失联期间仍能维持既有 Pod 运行，甚至按最后下发的期望状态自愈——这也是它把「离线自治」当作独立能力、而不是原生 K8s 的一个配置项的原因。

## KubeEdge 用例

### 更快的软件部署

KubeEdge 的目标是把 Kubernetes 与云原生带到边缘计算。这意味着开发者能获得云原生带来的全部好处，例如更快的部署、更少的 bug 和更可靠的软件。无论你在构建哪类应用，都能在较高层面受益于这些特性。

### 数据存储与处理

采用边缘计算的一大原因，是让数据处理更快、更高效——因为它更靠近数据的产生源头。边缘的工作负载常常涉及时序数据，以及传感器采集这些数据时的实时处理。

中国移动给出的一个架构示例展示了如何用 KubeEdge 做到这一点。在边缘侧，[Kuiper](https://github.com/lf-edge/ekuiper) 用于处理来自 [MQTT](https://www.influxdata.com/mqtt/) broker 的数据。数据随后用 [InfluxDB](https://www.influxdata.com/products/influxdb-overview/) 存储在边缘——这是一个非常适合边缘工作负载的开源[时序数据库](https://www.influxdata.com/time-series-database/)。数据存入 InfluxDB 后，可用于分析、生成[预测](https://www.influxdata.com/time-series-forecasting-methods/)、生成[数据可视化](https://www.influxdata.com/how-to-visualize-time-series-data/)，或创建自动化告警与任务。InfluxDB 还内置[边缘数据复制](https://www.influxdata.com/products/influxdb-edge-data-replication/)，可用于把边缘实例的数据镜像回云端。

（来源：<https://www.cncf.io/blog/2021/08/03/edge-stream-data-processing-based-on-kubeedge-and-kuiper/>）

### 机器学习与 AI

部署机器学习模型是边缘计算的另一个常见用例。把模型移到边缘设备上，你不仅降低了带宽成本和延迟，还获得了更好的隐私与安全优势，因为数据不必离开设备或边缘站点就能被分析。

KubeEdge 提供了自己的工具包 [Sedna](https://github.com/kubeedge/sedna)，让部署来自 Tensorflow、Pytorch 等流行机器学习框架的模型更容易。

## 开始使用 KubeEdge

要开始使用 KubeEdge，你需要一个运行中的 Kubernetes 集群，以及用作边缘节点的硬件或虚拟机（运行 Ubuntu 或 CentOS）。准备好之后，你可以用 Keadm 先安装 KubeEdge 的云侧组件，再创建一个 token，用另一条 Keadm 命令在边缘设备上安装 KubeEdge 组件。

上手 KubeEdge 的另一种选择是使用 [KubeSphere](https://github.com/kubesphere/kubesphere)，这是一个为多云与混合部署设计的 Kubernetes 发行版。KubeSphere 提供了组件系统，让为 Kubernetes 增加功能变得容易，并且官方支持 KubeEdge。你只需在安装 KubeSphere 时修改默认[配置文件](https://kubesphere.io/docs/v3.3/pluggable-components/kubeedge/)，并提供你的 Kubernetes 集群的 IP 地址与端口。

## 接下来做什么？

让你的 KubeEdge 增强版 Kubernetes 集群跑起来之后，还有很多可以深入学习的选项。一个很好的资源是 KubeEdge 官方的[示例仓库](https://github.com/kubeedge/examples)，展示了不同用例与真实世界的例子。这些仓库可以克隆并在你自己的硬件上运行。下面几个例子值得一看：

- [边缘数据分析](https://github.com/kubeedge/examples/blob/master/apache-beam-analysis/README.md) – 在边缘搭建 Apache Beam 做流处理。这个例子可以作为模板，Beam 也可以替换为任何其他流处理工具。
- [人脸检测](https://github.com/kubeedge/examples/blob/master/kubeedge-edge-ai-application/README.md) – 这个例子展示了如何部署一个使用 OpenCV 的服务，运行在带摄像头模块的 Raspberry Pi 上，检测人脸并把数据发回云端。
- [虚拟计数设备](https://github.com/kubeedge/examples/tree/master/kubeedge-counter-demo) – 如果你没有硬件可以作为边缘设备，KubeEdge 还提供了这个 demo，用一个虚拟设备来产生数据。

除了基础示例，覆盖企业如何在生产环境、大规模地在边缘使用 Kubernetes 的案例研究同样有用。以下是一些值得一看的资源：

- [港珠澳大桥监测](https://www.altoros.com/blog/kubeedge-monitoring-edge-devices-at-the-worlds-longest-sea-bridge/) – 港珠澳大桥是世界上最大的跨海大桥，全长 34 英里。大桥通过沿桥分布的一系列塔架上的 KubeEdge 进行监测。每座塔架采集 14 类数据，包括 CO2、光照强度、大气压、噪声和温度。KubeEdge 还用于部署 AI 及其他业务应用，在边缘处理这些数据。
- [中国电信 CDN](https://www.cncf.io/blog/2022/03/18/e-cloud-large-scale-cdn-using-kubeedge/) – [中国电信](https://en.wikipedia.org/wiki/China_Telecom)是中国最大的科技与通信公司之一，市值超过 3000 亿美元。在为超过 3.6 亿用户部署新 CDN 以降低延迟、提升内容与应用性能时，他们以 KubeEdge 为基础。
- Chick-fil-A – Chick-fil-A 使用 Kubernetes 管理部署在每家餐厅的边缘计算基础设施。选择 Kubernetes 是因为它能带来可用性、边缘低延迟，以及快速迭代与部署的能力。

这里最重要的收获应当是：Kubernetes 用于边缘计算的方式非常多样。各种规模、各个行业的企业都在利用 Kubernetes 提供的特性，让软件更高效、更可靠。

---

## 总结

- **边缘计算的收益必须逐条对账，而不是整体感觉「更先进」**：省带宽的前提是原始数据量远大于处理后的结果；降延迟的前提是用户与边缘站点之间的物理距离真的更近；可靠性的前提是业务能接受「云边最终一致」。原文给出的 10%→75%、2000 亿美元都是行业预测，落到自己场景仍要做一次带宽与时延的量化。
- **三种 Kubernetes 边缘架构的核心权衡是「控制面放哪」**：每站点一套集群自治性强但运维成本高；单集群 + 边缘节点省资源但网络要求高；再加一层极低功耗设备做协议转换，则多一跳、多一类故障点。没有普适答案，取决于能否接受断网时失去调度能力。
- **KubeEdge 真正解决的问题是「离线自治 + 非 IP 协议接入」**：原生 K8s 假设节点与控制面之间是持续可达的，也不认识 Modbus/OPC-UA/Bluetooth。KubeEdge 用 MetaManager 的本地 SQLite 缓存与 Mappers 的协议转换补上这两块，这才是它相对 K3s/MicroK8s 的差异点。
- **性能数字要看清测试条件**：70MB 内存与 6ms 响应来自资源受限设备与不可靠网络的对比测试，10 万节点 / 100 万 Pod 来自官方伸缩报告。这些是能力上限的证明，不等于你的业务集群在同规模下会有同样的表现——尤其当边缘节点上的应用本身很重时。
- **容易踩的坑**：把「边缘」当成「小型云」。边缘设备往往是异构的、可能长期离线、可能无法远程登录，因此升级策略、日志回传、证书轮换都要按「可能失联数天」来设计，而不是照搬云上的滚动更新习惯。
- 选型建议：如果只是想在资源小的节点上跑 K8s，K3s 足够；如果核心诉求是海量站点统一纳管、离线自治、以及 Modbus 这类工业协议接入，再考虑 KubeEdge——它带来能力的同时也带来了云边两套组件需要一起维护的成本。

一句话概括：Kubernetes 让边缘节点获得了和云端一致的交付体验，而 KubeEdge 补的是「云端以为边缘永远在线」这个假设——补上它，边缘才真正可用。
