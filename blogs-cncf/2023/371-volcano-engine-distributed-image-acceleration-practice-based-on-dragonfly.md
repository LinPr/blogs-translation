# 火山引擎：基于 Dragonfly 的分布式镜像加速实践

> 原文标题：Volcano Engine: distributed image acceleration practice based on Dragonfly
> 原文链接：https://www.cncf.io/blog/2023/04/13/volcano-engine-distributed-image-acceleration-practice-based-on-dragonfly/
> 发布日期：2023-04-13
> 原文作者：Gaius（Dragonfly maintainer）

---

## 核心要点

- 火山引擎镜像仓库 CR 以 TOS 作为存储后端，大规模并发拉取最终会被 TOS 的带宽与 API QPS 卡住，这是引入 P2P 的直接动因。
- 客户端改用 Nydus 格式后，对 TOS 的请求量会上升一个数量级，单靠扩容 TOS 的 QPS 无法满足。
- 在 Dragonfly 与 Kraken 的对比中，Dragonfly 因社区活跃、用户更多、且对 Nydus 做了优化而被选中；两者在高可用、containerd 支持、HTTPS 仓库支持上都能满足要求。
- 部署方案按产品形态分叉：VKE 用 DaemonSet 每节点跑一个 dfdaemon 吃满节点带宽，VCI 因上层只有 Pod 而退化成 Deployment 形式的少量缓存副本。
- 压测环境为 10 Gbit/s 容器仓库、Dragonfly v2.0.8，镜像为 Nginx（500 MB）与 TensorFlow（3 GB），并发规模 50/100/200/500 个 Pod。
- 大规模场景下 Dragonfly（含与 Nydus 组合）相比 OCIv1 节省 90% 以上的容器启动时间；回源峰值与回源流量也随并发上升基本不再增长。

## 导读

这是一篇把「镜像拉取」当成分布式系统问题来解的实践记录。它先算清楚瓶颈在哪：无论镜像仓库服务本身还是它下面的对象存储，带宽与 QPS 总有一个上限，而 Nydus 懒加载会把请求量再放大一个数量级。文章随后用一张选型对比表说明为什么是 Dragonfly 而不是 Kraken，再落到火山引擎最具体的一层——同样一套 P2P 控制面，在 VKE（有真实节点）与 VCI（只有虚拟节点）上必须用两种不同的 dfdaemon 部署形态。最后是压测：启动耗时、回源峰值带宽、回源总量三个维度的对照。对正在被「大镜像 + 高并发扩容」折磨的平台团队，这份数据比架构图更有说服力。

---

## 术语与定义

| 术语 | 定义 |
| --- | --- |
| OCI | Open Container Initiative，Linux 基金会项目，由 Docker 于 2015 年 6 月发起，旨在为操作系统级虚拟化（最重要的是 Linux 容器）设计开放标准。 |
| OCI Artifact | 遵循 OCI 镜像规范的产品。 |
| Image | 本文中的 image 指 OCI Artifact。 |
| Image Distribution | 按 OCI distribution 规范实现的产品分发。 |
| ECS | 由 CPU、内存和云盘组成的一组资源，逻辑上对应数据中心基础设施中的计算硬件实体。 |
| CR | 火山引擎镜像分发服务。 |
| VKE | 火山引擎深度融合新一代云原生技术，提供以容器为核心的高性能 Kubernetes 容器集群管理服务，帮助用户快速构建容器化应用。 |
| VCI | 火山引擎的 Serverless 容器化计算服务。当前 VCI 与容器服务 VKE 无缝集成，提供 Kubernetes 编排能力。使用 VCI，你可以专注于构建应用本身，无需购买和管理底层云服务器等基础设施，只需为容器实际运行消耗的资源付费。VCI 还支持秒级启动、高并发创建、沙箱容器安全隔离等能力。 |
| TOS | 火山引擎提供的海量、安全、低成本、易用、高可靠、高可用的分布式云存储服务。 |
| Private Zone | 基于专有网络 VPC 环境的私有 DNS 服务。该服务允许把私有域名映射到一个或多个自定义 VPC 内的 IP 地址。 |
| P2P | 点对点技术。P2P 网络中的 peer 从服务器下载数据后，也可以作为服务器供其他 peer 下载。当大量节点同时下载时，可以保证后续下载的数据不必再从服务器端拉取，从而降低服务端压力。 |
| Dragonfly | 基于 P2P 技术的文件分发与镜像加速系统，是云原生架构下镜像加速领域的标准方案与最佳实践，目前由云原生计算基金会（CNCF）作为孵化项目托管。 |
| Nydus | Nydus 加速框架实现了一个内容寻址的文件系统，通过懒加载（lazy loading）加速容器镜像启动。它已支持每天创建百万级加速镜像容器，并与 Linux 内核的 erofs 和 fscache 深度集成，实现内核态的镜像加速支持。 |

## 背景

火山引擎镜像仓库 CR 使用 TOS 存储容器镜像。目前它在一定程度上能满足大规模并发拉取镜像的需求，但拉取的最终并发受限于 TOS 的带宽与 QPS。

下面简要介绍当前大规模拉取镜像遇到的两个场景：

1. 客户端数量在增长，镜像也越来越大，TOS 的带宽最终会不够用。
2. 如果客户端使用 Nydus 转换镜像格式，对 TOS 的请求量会上升一个数量级，TOS API 的 QPS 限制使其无法满足需求。

无论镜像仓库服务自身还是底层存储，最终都会有带宽与 QPS 的限制。如果只依赖服务端提供的带宽和 QPS，很容易无法满足需求。因此需要引入 P2P 来降低服务端压力、满足大规模并发拉取镜像的需求。

**对基于 P2P 技术的镜像分发系统的调研**

开源社区有几个 P2P 项目，这里简要介绍。

[**Dragonfly**](https://github.com/dragonflyoss/Dragonfly2)

**架构**

**Manager**

- 存储动态配置，供 seed peer 集群、scheduler 集群和 dfdaemon 消费。
- 维护 seed peer 集群与 scheduler 集群之间的关系。
- 提供与 harbor 结合的异步任务管理能力，用于镜像预热。
- 与 scheduler 实例、seed peer 实例保持 keepalive。
- 为 dfdaemon 筛选最优的 scheduler 集群。
- 提供可视化控制台，方便用户管理 P2P 集群。

**Scheduler**

- 基于多特征智能调度系统选择最优的 parent peer。
- 为 P2P 集群构建调度有向无环图。
- 基于 peer 的多特征评估结果剔除异常 peer。
- 调度失败时，通知 peer 回源下载。

**Dfdaemon**

- 为 dfget 提供下载能力的 gRPC 服务，并适配不同的源协议。
- 可以作为 seed peer。开启 Seed Peer 模式后，它可作为 P2P 集群中回源下载的 peer，即整个集群下载的根 peer。
- 为容器镜像仓库镜像和任意 HTTP 后端提供代理。
- 通过 HTTP、HTTPS 及其他自定义协议下载对象。

[**Kraken**](https://github.com/uber/kraken)

**架构**

**Agent**

- 是 P2P 网络中的 peer 节点，需要部署在每个节点上。
- 实现了 docker registry 接口。
- 把自己拥有的数据通知给 tracker。
- 下载其他 agent 的数据（tracker 会告诉该 agent 从哪个 agent 下载这份数据）。

**Origin**

- 负责从存储读取数据用于 seeding。
- 支持不同的存储。
- 以哈希环的形式实现高可用。

**Tracker**

- P2P 网络中的协调者，跟踪谁是 peer、谁是 seeder。
- 跟踪 peer 拥有哪些数据。
- 为 peer 提供有序的、可供下载数据的 peer 节点。
- 以哈希环的形式实现高可用。

**Proxy**

- 实现了 docker registry 接口。
- 把镜像层传给 Origin 组件。
- 把 tag 传给 build-index 组件。

**Build-Index**

- tag 与 digest 的映射：当 agent 下载对应 tag 的数据时，从 Build-Index 获取对应的 digest 值。
- 集群间镜像复制。
- 把 tag 数据存入存储。
- 以哈希环的形式实现高可用。

**Dragonfly 与 Kraken 对比**

| 项 | Dragonfly | Kraken |
| --- | --- | --- |
| 高可用 | scheduler 一致性哈希环支持高可用 | tracker 一致性哈希环，多副本保证高可用 |
| Containerd 支持 | 支持 | 支持 |
| HTTPS 镜像仓库 | 支持 | 支持 |
| 社区活跃度 | 活跃 | 不活跃 |
| 用户数量 | 较多 | 较少 |
| 成熟度 | 高 | 高 |
| 是否针对 Nydus 优化 | 是 | 否 |
| 架构复杂度 | 中 | 中 |

**小结**

综合项目整体成熟度、社区活跃度、用户数量、架构复杂度、是否针对 Nydus 优化、未来发展趋势等因素，Dragonfly 是 P2P 项目中的最佳选择。

## 方案

对火山引擎来说，主要考虑的是 VKE 与 VCI 通过 CR 拉取镜像。

- VKE 的产品形态是基于 ECS 部署的 K8s，因此非常适合在每个节点上部署 dfdaemon，充分利用每个节点的带宽，进而充分发挥 P2P 的能力。
- VCI 的产品形态是底层有一批资源充足的虚拟节点，上层服务以 Pod 为载体，因此无法像 VKE 那样在每个节点上部署 dfdaemon，只能采用部署若干 dfdaemon 作为缓存的形态，利用缓存能力。
- VKE 或 VCI 的客户端拉取的是已经过 Nydus 格式转换的镜像。在这种场景下，dfdaemon 需要作为缓存使用，且不宜使用过多节点，以免给 Scheduler 带来过大的调度压力。

基于火山引擎对上述产品的需求，结合 Dragonfly 的特性，需要设计一套兼顾多方因素的部署方案。Dragonfly 的部署方案设计如下。

**架构**

- 火山引擎的资源归属于主账号，P2P 控制组件按主账号级别隔离，每个主账号下有一套 P2P 控制组件。服务端实现 P2PManager controller，通过该 controller 管控 P2P 控制面的所有部分。
- P2P 控制组件部署在 CR 数据面 VPC 中，通过 LB 暴露给用户集群。
- 在 VKE 集群上，dfdaemon 以 DaemonSet 部署，每个节点一个 dfdaemon。
- 在 VCI 上，dfdaemon 以 Deployment 部署。
- ECS 上的 containerd 通过 `127.0.0.1:65001` 访问本节点的 dfdaemon。
- 通过用户集群中部署的一个 controller 组件，基于 PrivateZone 能力在用户集群内生成 `<clusterid>.p2p.volces.com` 域名；该 controller 会按一定规则选出特定节点（包括 VKE、VCI）上的 dfdaemon Pod，并以 A 记录的形式把上面的域名解析到它。
- ECS 上的 Nydusd 通过 `<clusterid>.p2p.volces.com` 域名访问 dfdaemon。
- VCI 上的镜像服务客户端与 Nydusd 通过 `<clusterid>.p2p.volces.com` 域名访问 dfdaemon。

{{< figure src="/images/posts/cncf/371-volcano-engine-distributed-image-acceleration-practice-based-on-dragonfly/02-deployment.svg"
    caption="同一套 P2P 控制面在两种产品形态下的落地差异：VKE 有真实节点，dfdaemon 以 DaemonSet 常驻、containerd 直接走 localhost；VCI 上层是 Pod，只能退化成少量 Deployment 副本，靠 PrivateZone 域名把请求引到选定的 dfdaemon。" >}}

{{< figure src="/images/posts/cncf/371-volcano-engine-distributed-image-acceleration-practice-based-on-dragonfly/01-pull-path.svg"
    caption="dfdaemon 发起拉取时的三条路径：先向 Scheduler 询问最优 parent peer，从同集群 peer 分片下载而不回源；只有在调度失败或缓存未命中时才经 seed peer 回源到 CR / TOS。" >}}

> 💡 **译注**：为什么 P2P 能把「并发拉取」从乘法变成常数？在没有 P2P 时，N 个节点同时拉一个 3 GB 镜像，回源流量理论上限就是 N × 3 GB，N 增大必然压垮源站。引入 P2P 后，回源只需要满足「集群里至少有一份副本」，其余 N-1 份从 peer 之间分片传输，回源流量与 N 基本脱钩——这正是文中「回源峰值与回源流量随并发上升不再显著增长」的原因。代价是把压力从源站转移到了调度器和节点上行带宽上，所以 dfdaemon 的数量（也就是 peer 数量）本身要受控，否则 Scheduler 会先成为瓶颈。

## 压测

**环境**

- 容器仓库：带宽 10 Gbit/s
- Dragonfly Scheduler：2 副本，Request 1C2G，Limit 4C8G，带宽 6 Gbit/s
- Dragonfly Manager：2 副本，Request 1C2G，Limit 4C8G，带宽 6 Gbit/s
- Dragonfly Peer：Limit 2C6G，带宽 6 Gbit/s，SSD

**镜像**

- Nginx（500M）
- TensorFlow（3G）

**组件版本**

Dragonfly v2.0.8

**从 Pod 创建到容器启动**

Nginx Pod 在并发 50、100、200、500 时，全部 Pod 从创建到启动的耗时。

TensorFlow Pod 在并发 50、100、200、500 时，全部 Pod 从创建到启动的耗时。

在大型镜像场景下，使用 Dragonfly 以及 Dragonfly + Nydus 相比 OCIv1 场景可以节省 90% 以上的容器启动时间。使用 Nydus 后启动时间更短，是因为它的懒加载特性——只需要拉取 Pod 启动所需的一小部分元数据。

**容器仓库的回源峰值带宽**

Nginx Pod 并发 50、100、200、500 时的存储峰值流量。

TensorFlow Pod 并发 50、100、200、500 时的存储峰值流量。

**容器仓库的回源流量**

Nginx Pod 并发 50、100、200、500 时的回源流量。

TensorFlow Pod 并发 50、100、200、500 时的回源流量。

在大规模场景下，使用 Dragonfly 只有少量镜像需要回源，而 OCIv1 场景下所有镜像都必须回源，因此使用 Dragonfly 的回源峰值与回源流量远小于 OCIv1。而且在引入 Dragonfly 之后，随着并发数增加，回源峰值与回源流量不会显著增长。

## 参考

- 火山引擎：<https://www.volcengine.com/>
- 火山引擎 VKE：<https://www.volcengine.com/product/vke>
- 火山引擎 CR：<https://www.volcengine.com/product/cr>
- Dragonfly：<https://d7y.io/>
- Dragonfly GitHub 仓库：<https://github.com/dragonflyoss/Dragonfly2>
- Nydus：<https://nydus.dev/>
- Nydus GitHub 仓库：<https://github.com/dragonflyoss/image-service>

---

## 总结

- **瓶颈在存储侧，不在镜像仓库服务侧。** CR 用 TOS 存镜像，扩容 CR 并不能绕过 TOS 的带宽与 API QPS 上限，所以真正的解法是减少回源本身，而不是把回源做得更快。
- **Nydus 会放大请求量，与 P2P 是互补而非替代。** 懒加载把「一次大请求」拆成「大量小请求」，QPS 压力上升一个数量级；P2P 恰好能把这类高频小请求收敛到集群内部。
- **选型看的是生态而不是功能表。** Dragonfly 与 Kraken 在高可用、containerd、HTTPS 仓库上都达标，决定性因素是社区活跃度、用户规模与对 Nydus 的原生优化。
- **同一套控制面必须有多种数据面形态。** VKE 的节点可以常驻 dfdaemon，VCI 的虚拟节点不行，只能退化成少量缓存副本——基础设施形态决定了加速方案的拓扑，而不是反过来。
- **peer 数量既是加速能力也是调度负担。** 节点越多缓存越稠密、回源越少，但 Scheduler 需要维护的调度 DAG 也越大，因此 VCI 侧刻意只用少量副本。

一句话概括：镜像加速的本质不是「下载更快」，而是把 N 份重复流量压缩成 1 份回源加 N-1 份局域网分发。
