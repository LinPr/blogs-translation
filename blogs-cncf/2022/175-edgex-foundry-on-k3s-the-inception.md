# 在 K3s 上跑 EdgeX Foundry：缘起

> 原文标题：EdgeX Foundry on K3s – the inception
> 原文链接：https://www.cncf.io/blog/2022/01/04/edgex-foundry-on-k3s-the-inception/
> 发布日期：2022-01-04
> 原文作者：Ruturaj Kadikar

---

## 核心要点

- 边缘之所以成为刚需，是因为 5G、IoT、AI/ML、自动驾驶、VR 这些场景共同卡在两个指标上：最低延迟与网络高可用；中心化的云架构会把这两点放大成瓶颈。
- 5G Super Blueprint 把边缘分成三段：User Edge（最后一公里，用户自建、CAPEX 模式）、Service Provider Edge（运营商私有网络、按服务消费）、5G Core（开放云原生 5G 网络功能与管理平面）。
- EdgeX Foundry 同时覆盖 UE 与 SPE 两段，它由 4 层微服务（Device Services / Core Services / Supporting Services / Application Services）组成，这些服务放在哪里就决定了部署形态。
- EdgeX Foundry 目前处于 LF Edge 项目生命周期（PLD）的第三阶段 Impact Stage，即已达成增长目标、进入自我维持的开发与维护循环。
- 编排选 K3s 而非 minikube/kind：后两者不适合生产；K3s 与 MicroK8s 都是轻量变体，但 K3s 不绑定 Linux 发行版且采用多节点架构，更适合边缘。

## 导读

这是「EdgeX Foundry on K3s」系列的第一篇，回答的是「为什么要在边缘用 Kubernetes 跑 EdgeX Foundry」。作者没有直接上手部署，而是先把背景铺清楚：边缘到底解决了 5G 与 IoT 的什么问题、Linux Foundation 的两条社区线（LF Networking 与 LF Edge）如何交汇成 5G Super Blueprint、EdgeX Foundry 的四层架构为什么能同时落在 UE 与 SPE、以及为什么编排器最终选了 K3s 而不是 minikube、kind 或 Kubernetes 本体。读完你能看懂 UE/SPE/5G Core 的分段逻辑，也能明白 EdgeX 各服务层与部署位置之间的对应关系，为第二篇的实际动手打底。

---

*本文是关于如何在 K3s 上部署与运维 EdgeX Foundry 的系列文章第一篇。EdgeX Foundry 是一个面向 IoT Edge 的开源软件框架，K3s 则是一个轻量、高可用且安全加固的编排器。*

其他文章：

- [EdgeX Foundry on K3s – the Initiation](https://www.infracloud.io/blogs/edgex-k3s-part-2/)

## 为什么要强调边缘

当我们开始真正意义上使用边缘计算时，我觉得我们正走近技术复兴的边缘。边缘正在成为所有新兴与未来技术的基本要素。一些常见例子如图 1 所示：

- 边缘是 5G 的互补方案。
- 边缘是 IoT 与 Fog 的骨干。
- AI 与 ML 负载需要边缘来实现实时数据处理。
- 自动驾驶借助边缘满足任务关键型延迟与高可靠性要求。
- VR 应用对延迟、网络与可靠性的严苛要求需要边缘。
- 在流媒体转播全球事件时，边缘可以减轻宽带网络的压力。
- 软件升级可以利用边缘来降低回传网络的负载压力。

**图 1 – 5G 技术栈示意**

上述所有领域的共同主要问题都是最低延迟要求与网络高可用性。在传统的基于云的架构中，这两个问题会被加剧，因为它是一种集中式架构。边缘通过分散数据处理，在缓解这两个压力点上扮演重要角色，因而成为所有这些技术的关键组成部分。

> 💡 **译注**：这里的因果链值得掰开：云架构把算力集中，于是「数据要去中心算」这件事本身就成了延迟的下限——无论网络多快，物理距离决定了往返时间。边缘不是把云变小，而是把「决策位置」前移，让必须在毫秒级完成的判断（刹车、避障、工业控制闭环）留在本地，把可以容忍延迟的部分（训练、聚合分析、长期存储）继续回传。所以边缘与云是分工关系，不是替代关系——这也是后文 EdgeX 用 Application Services 把数据再送往各大云平台的原因。

## 探索边缘时该关注什么

边缘主要是一种由应用或用例驱动的策略。因此它的实现会随用例与底层问题（例如延迟、网络带宽、可扩展性、安全等）而变化。5G 的采用同样如此。各行业正在制定新的工具与技术，以便在 IoT、IIoT、娱乐等领域采用 5G。当前正是选择正确实现路径、制定有助于接纳未来技术的标准的合适阶段。

Linux Foundation 发起了两个开放社区，即 LF Networking 与 LF Edge。这两个社区分别提供网络基础设施与服务的生态，以及边缘计算的可互操作框架。此外，LF Networking 与 LF Edge 相互集成，以提供开源的边缘框架与无缝的边缘网络。但在其中，有一点吸引了我的注意并促使我进一步探索，那就是 5G Super Blueprint 计划。

如我们目前所知，所有新兴技术都迫切需要低延迟、高带宽且可扩展的网络。为解决这些问题，LF Networking 宣布了 5G Super Blueprint（见图 2）——这是一次社区驱动的集成与演示，把多个开源计划汇聚在一起，展示面向最终用户的端到端用例，呈现其实现架构。

**图 2 – 5G Super Blueprint，来源：[Linux Foundation](https://www.lfnetworking.org/5g-super-blueprint/)**

### User Edge（UE）

如你所见，5G Super Blueprint 主要分成三部分。第一部分名为 User Edge，也被视为最后一公里网络。它处理的是更靠近最终用户的应用。它使用本地部署与分布式计算资源来降低延迟，也通过减少通往数据中心的非必要回传通信来减轻宽带网络的压力。除此之外，我们还能获得自治性、更高的安全与隐私，以及总体成本的下降。应用在 UE 中使用的商业模式一般基于 CAPEX：基础设施及其运维由用户自己承担，而不是作为托管服务交付。

### Service Provider Edge（SPE）

与 UE 相反，SPE 是分布式但共享的空间，主要作为服务被消费。相比云，它被认为更安全、更私密，因为它使用由服务提供商运营的私有网络（有线和无线/蜂窝）。它比 UE 更标准化，但也会根据用例与位置而有一些独特要求。

### 5G Core

5G Blueprint 的核心由一组工具构成，提供开放的云原生 5G 网络功能；以及遵循 5G 原则、能够供给这些 5G 功能（例如网络加速器、向量包处理器等）的云基础设施。它还包括一个管理平面，用于编排、自动化并管理网络功能的生命周期。

### Edge native 与 cloud native 相似吗

不，有细微差别。Edge native 应用会借助云原生原则，同时把边缘在资源受限、安全、延迟与自治性等方面的独特特征考虑进去。Edge native 应用的开发方式会利用云，并与上游资源协同工作。那些不理解集中式云计算资源、远程管理与编排，或不利用 CI/CD 的边缘应用，并不是真正的「edge native」，它们更接近传统的本地部署（on-premises）应用。

## 为什么选 EdgeX Foundry

### 在 5G Super Blueprint 中同时覆盖 UE 与 SPE

我在边缘领域从 EdgeX Foundry 开始探索的第一个原因，是它在 UE 与 SPE 空间中都是一个有交集的项目。这意味着你可以在 UE 中使用它，也可以在 SPE 中使用它，或者两者组合使用。要理解这如何做到，我们得深入它的架构。

**图 3 – EdgeX 架构，来源：[EdgeX Foundry](https://docs.edgexfoundry.org/2.0/#edgex-foundry-service-layers)**

如图 3 所示，EdgeX Foundry 主要分为 4 层，简述如下：

- **Device Services**：负责与边缘设备交互，并与其他服务连接。
- **Core Services：**主要负责处理设备信息与数据处理。它由以下服务组成：
  - ***Core data：***持久化仓库及相关管理服务，用于存放从南侧对象采集到的数据。
  - ***Command：***一项便于并控制从北侧到南侧执行动作请求的服务。
  - ***Metadata：***一个关于连接到 EdgeX Foundry 的对象元数据的仓库及相关管理服务。Metadata 提供添加新设备并将其与所属 device service 配对的能力。
  - ***Registry and Configuration：***向 EdgeX Foundry 的其他微服务提供其内部相关服务的信息，以及微服务的配置属性（即初始化值的仓库）。
- **Supporting services（可选）：**支持类服务涵盖范围很广的微服务，包括 Edge 分析（也称本地分析）。它们主要负责日志、调度与数据清理（在 EdgeX 中也称为 scrubbing）。
  - ***Rules Engine：***Edge 分析服务的参考实现，基于 EdgeX 实例采集到的传感器数据，在边缘执行 if-then 条件触发。
  - ***Scheduling：***EdgeX 内部的「时钟」，可以触发任意 EdgeX 服务中的操作。
  - ***Logging：***为所有 EdgeX 服务提供集中日志设施。服务通过 REST API 向该设施发送日志条目，日志可持久化到数据库或日志文件。
  - ***Alerts and Notifications：***为 EdgeX 服务提供集中发送告警或通知的设施。
- **Application services：**应用服务是提取、处理/转换感知数据，并把数据发送到你选择的端点或进程的手段。它们也会把数据发往许多主流云厂商（Amazon IoT Hub、Google IoT Core、Azure IoT Hub、IBM Watson IoT…）、MQTT(s) 主题以及 HTTP(s) REST 端点。

先把这四层与南北向数据通路放在一起看：

{{< figure src="/images/posts/cncf/175-edgex-foundry-on-k3s-the-inception/01-layers.svg" caption="EdgeX Foundry 的四层结构：南侧设备经 Device Services 进入，Core Services 负责设备与数据的持久化，Supporting Services 可选地做本地分析与清理，Application Services 再把数据送往云端或 MQTT/REST 端点。" >}}

这些服务放在哪里，决定了 EdgeX Foundry 的实现落在 UE 还是 SPE。下图（图 4）详细描述了这种放置方式。

松耦合架构与微服务设计使得它的服务能以多种组合方式部署。

**图 4 – EdgeX 实现策略，来源：[EdgeX Foundry](https://docs.edgexfoundry.org/2.0/#deployments)**

同一套服务，切分位置不同，落点就从 UE 换到 SPE：

{{< figure src="/images/posts/cncf/175-edgex-foundry-on-k3s-the-inception/02-placement.svg" caption="同一份 EdgeX 服务集合，服务放在哪里就决定了实现形态：全部落在用户侧的资源上即为 UE，落在运营商共享的边缘空间即为 SPE。" >}}

### 已晋级为 LF Edge 项目的 Impact Stage

回到选择 EdgeX Foundry 的理由：它目前处于 LF Edge 项目生命周期文档（PLD）流程的第 3 阶段。所有新项目以如下阶段进入：

- 第 1 阶段 "At Large"，是 TAC 认为对顶级项目生态或整个 Edge 生态重要、或有可能变重要的项目。
- 第二阶段 "Growth Stage"，面向有志于达到 Impact Stage 并已确定增长计划的项目。
- 最后是第三阶段 "Impact Stage"，面向已达成增长目标、如今处于自我维持的开发、维护与长期支持循环中的项目。

**图 5 – LF Edge 项目生命周期文档，来源：[LF Edge](https://www.lfedge.org/projects/)**

### 为什么选 K3s

在边缘工作时，你需要一个轻量、适应资源受限环境且高可用的编排器来管理 edge native 应用。可选方案有很多，例如 [minikube](https://github.com/kubernetes/minikube)、[kind](https://github.com/kubernetes-sigs/kind)、[Kubernetes](https://kubernetes.io/)、[K3s](https://k3s.io/) 与 [MicroK8s](https://microk8s.io/)。虽然 minikube 与 kind 是上手或演示用的流行工具，但它们不符合生产要求。Kubernetes 是编排 edge native 微服务的好选择。K3s 与 MicroK8s 是 Kubernetes 的轻量变体，更适合边缘场景。两者都能部署在 Raspberry Pi 这类小设备上，也能部署在 AWS 实例上。K3s 不依赖特定 Linux 发行版，并遵循多节点架构。基于这些原因，我们聚焦 K3s 来部署 EdgeX Foundry。

> 💡 **译注**：minikube 与 kind 之所以被排除，不是「性能不够」，而是设计目标不同：它们本质上是「在一台机器上模拟一个集群」的测试工具，节点是容器、控制面没有真正的高可用、网络与存储插件也都是为短生命周期准备的。边缘场景要求节点断电重启后能自愈、要求控制面在多节点上真正冗余，这两点它们都不提供。K3s 把 etcd 换成默认的 SQLite（也可选 etcd）、把二进制压到单文件、去掉云厂商相关代码，同时保留标准 Kubernetes API——这才是它能在资源受限设备上跑、又不丢生产语义的原因。

## 结论

本文我们看到了：

- 边缘对新兴技术为何必要？
- Linux Foundation 如何为开源边缘与网络做贡献？
- EdgeX Foundry 是什么？
- 为什么 K3s 与边缘互补？

希望这篇内容对你有帮助、也足够有趣。请期待本系列第二篇，我们将探索如何在 K3s 上部署 EdgeX Foundry，以及如何把树莓派的传感器数据发送到 EdgeX Foundry。

想看到更多这类文章，请订阅我们的每周通讯。我很想听听你对本文的想法，欢迎在 [Twitter](https://www.twitter.com/infracloudio) 或 [LinkedIn](https://www.linkedin.com/company/infracloudio) 上开启对话 :)。

### 参考资料

- [Edge computing and 5G: A reality check](https://enterprisersproject.com/article/2021/6/edge-computing-and-5g-reality-check)
- [The Edge is Becoming More Critical in a World of 5G and IoT](https://blogs.akamai.com/2021/03/the-edge-is-becoming-more-critical-in-a-world-of-5g-and-iot.html)
- [Where does Edge computing work with 5G?](https://stlpartners.com/edge_computing/5g-edge-computing/)
- [5G technology needs Edge computing architecture](https://www.cisco.com/c/en/us/solutions/enterprise-networks/edge-computing-architecture-5g.html)
- [The Yin and Yang of 5G and Edge Cloud](https://www.ciena.com/insights/articles/the-ying-and-yang-of-5g-and-edge-cloud.html)
- LF 5G Super Blueprint

---

## 总结

- **边缘的价值是位置，不是算力。** 5G、IoT、自动驾驶、VR 的共同约束都是「最低延迟 + 网络高可用」，集中式云架构在这两点上天然吃亏；把处理分散到数据产生地附近才是解法，所以边缘是云的补充而非替代。
- **UE / SPE / 5G Core 的划分依据是谁运营基础设施。** UE 走 CAPEX、用户自己承担运维；SPE 是运营商私有网络上的共享空间、按服务消费；5G Core 提供云原生 5G 网络功能与管理平面。判断一个用例落在哪段，看的是「谁出钱、谁运维、网络是否专用」。
- **EdgeX 能横跨 UE 与 SPE，靠的是层与层之间的松耦合。** 4 层微服务（Device / Core / Supporting / Application）拆开部署，全量在用户侧就是 UE，把 Core 与 Supporting 上移到运营商侧就成 SPE——这是架构决策，不是配置开关。
- **edge native ≠ cloud native 换个地方跑。** 原文的判据很明确：不理解集中式云资源、远程管理与编排、CI/CD 的应用，只是传统 on-prem 应用，不配叫 edge native。资源受限、安全、延迟、自治性这四点必须体现在设计里。
- **K3s 胜出的原因是「生产语义 + 轻量」同时成立。** minikube 与 kind 是单机模拟的测试工具，不适合生产；K3s 不绑发行版、多节点架构、能上树莓派也能上 AWS 实例，因此成为本系列的部署底座。
- 一句话概括：这一篇讲的是选型逻辑——先用 UE/SPE 定位你的用例，再按层切分 EdgeX，最后用 K3s 承载；真正的部署动作在第二篇。
