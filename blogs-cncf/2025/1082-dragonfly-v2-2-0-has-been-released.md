# Dragonfly v2.2.0 发布：客户端用 Rust 编写，P2P 协议升到 V2

> 原文标题：Dragonfly v2.2.0 has been released
> 原文链接：https://www.cncf.io/blog/2025/01/07/dragonfly-v2-2-0-has-been-released/
> 发布日期：2025-01-07

---

## 核心要点

- **客户端改用 Rust 编写**，换来内存安全与性能提升，并作为独立子模块维护（`dragonflyoss/client`）。
- 客户端新增**预取带宽限速**（`proxy.prefetchRateLimit`）与 **leeching 模式**（关闭共享即只下载不上传），避免预取把网络压满、抢掉正在进行的下载任务。
- 针对 Nydus 的小 I/O 场景做了五项优化：`X-Dragonfly-Prefetch` 请求头、HTTP 代理独立缓存、RocksDB 内存缓存与前缀搜索、CRC-32-Castagnoli 硬件加速、下载路径复用 gRPC 连接。
- **P2P 传输协议升到 V2**，定义更规范、更清晰、性能更好，规范落在 `dragonflyoss/api`。
- Harbor v2.13 预热集成支持**多架构镜像**、三档预热范围（单个 Seed Peer / 全部 Seed Peer / 全部 Peer）与指定目标调度集群；管理面则新增 **Task Manager**、**Peer Manager**、cluster scopes 的 hostname 正则与 CIDR 匹配、跨集群建任务的分布式限流、自签证书预热与服务间 gRPC 的 mTLS。
- 配套发布 Nydus v2.3.0（支持 hot upgrade 与 fusedev overlay 可写挂载）与 Console v0.2.0（重做 UI，新增预热、Task Manager、PAT 管理页面）；同时修复调度期构造 DAG 的线程安全问题与 OpenTelemetry 库导致的内存泄漏。

## 导读

这是一份典型的 CNCF 项目发版公告，但它给出的信息密度比一般 release note 高：客户端改用 Rust 编写是一次实现层的大动作，P2P 协议升到 V2 是对外契约的重写，而 Harbor 预热的三档粒度和 cluster scopes 的 hostname 正则/CIDR 匹配则直接决定多集群场景能不能用。文章按「客户端 → 协议 → 集成 → 管理面 → 安全 → 可观测性」的顺序铺开，最后附上 Nydus 与 Console 的配套版本。读这份公告最值得留意的是：Dragonfly 正在把重心从「单集群 P2P 分发」转向「多集群 + AI 模型分发」，Hugging Face Hub 的 Git LFS 加速和 OCI Model Spec 就是这条线的开端。

---

Dragonfly v2.2.0 发布了！🎉🎉🎉 感谢让这次发布成为可能的[贡献者](https://github.com/dragonflyoss/dragonfly/graphs/contributors)，也欢迎访问 [d7y.io](https://d7y.io) 网站。

## **功能特性**

#### **用 Rust 编写的客户端**

客户端改用 Rust 编写，带来的好处包括保障内存安全、提升性能等。客户端是 Dragonfly 的一个子模块，参见 [dragonflyoss/client](https://github.com/dragonflyoss/client)。

#### **客户端支持预取带宽限速**

客户端现在支持对预取请求做限速，这可以避免网络过载、减少与正在进行的下载任务之间的竞争，从而提升整体系统性能。配置 `proxy.prefetchRateLimit` 选项的方式参见[文档](https://d7y.io/docs/next/reference/configuration/client/dfdaemon/)。

下图示意客户端里下载限速、上传限速与预取限速的用法。

![Dragonfly 客户端的三种限速：download.rateLimit 限制下载带宽，upload.rateLimit 限制上传带宽，proxy.prefetchRateLimit 限制预取带宽且优先级低于下载](https://www.cncf.io/wp-content/uploads/2024/12/dragonfly-1.png)

图中三条通道各自独立：`download.rateLimit` 限制下载带宽，`upload.rateLimit` 限制上传带宽，`proxy.prefetchRateLimit` 限制预取带宽，且预取的优先级低于下载。

#### **客户端支持 leeching**

如果用户把客户端配置为关闭共享，它就变成了一个 leech（只下载、不上传）。

#### **优化客户端处理 Nydus 大量小 I/O 的性能**

- 新增 `X-Dragonfly-Prefetch` HTTP 头。若 `X-Dragonfly-Prefetch` 被设为 `true` 且是一次 range 请求，客户端会预取整个任务。这个特性让 Nydus 能控制哪些请求需要预取。
- 客户端的 HTTP 代理增加了一份独立缓存，减少对 gRPC 服务器的请求，从而降低请求延迟。
- 增大 RocksDB 的内存缓存，并启用前缀搜索以便快速查找 piece 元数据。
- 使用带硬件加速的 CRC-32-Castagnoli 算法，降低 piece 内容哈希计算的开销。
- 下载复用 gRPC 连接，并优化了下载逻辑。

#### **定义 P2P 传输协议 V2**

定义 P2P 传输协议的 V2 版本，使其更规范、更清晰、性能更好，参见 [dragonflyoss/api](https://github.com/dragonflyoss/api)。

#### **增强 Harbor 集成与 P2P 预热**

Dragonfly 改进了与 Harbor v2.13 的镜像预热集成，包含以下增强：

- 支持预热多架构镜像。
- 用户可选择预热范围，实现多粒度预热（单个 Seed Peer、全部 Seed Peer、全部 Peer）。
- 用户可以指定 scheduler cluster ID，把镜像预热到期望的 Dragonfly 集群。

更多细节参见[文档](https://d7y.io/docs/next/advanced-guides/preheat/)。

#### **Task Manager**

用户可以用 task ID 或下载 URL 搜索某个缓存任务的所有 peer，并删除所选 peer 上的缓存，参见[文档](https://d7y.io/docs/next/advanced-guides/task-manager/)。

#### **Peer Manager**

Manager 会定期同步 peer 的信息，也允许手动刷新。此外，它会把 peer 信息展示在 Manager Console 上。

#### **为集群作用域增加 hostname 正则与 CIDR 以匹配客户端**

客户端启动时会把 hostname 和 IP 上报给 Manager。Manager 随后根据集群作用域（cluster scopes）的配置，把最匹配的集群（含 scheduler 与 seed peer）返回给客户端。

{{< figure src="/images/posts/cncf/1082-dragonfly-v2-2-0-has-been-released/01-cluster-match.svg"
    caption="客户端归属匹配：客户端上报 hostname 与 IP，Manager 按 cluster scopes（v2.2.0 起支持 hostname 正则与 CIDR）选出最匹配的集群，再把该集群的 scheduler 与 seed peer 返回给客户端。" >}}

#### **支持跨集群创建任务的分布式限流**

用户可以在 Manager Console 里为不同集群的任务创建配置限流。

#### **支持用自签名证书预热镜像**

预热需要调用容器镜像仓库来解析镜像 manifest、构造下载 blob 的 URL。如果容器镜像仓库使用自签名证书，用户可以在 Manager 的配置里配置该自签名证书，供调用仓库时使用。

#### **服务间 gRPC 调用支持 mTLS**

在 Manager、Scheduler、Seed Peer 与 Peer 的配置里设置自签名证书后，服务之间的 gRPC 调用就会走 mTLS。

#### **可观测性**

Dragonfly 推荐使用 Prometheus 做监控。Prometheus 与 Grafana 的配置维护在 [dragonflyoss/monitoring](https://github.com/dragonflyoss/monitoring/) 仓库里。

Grafana 面板列示如下：

|  |  |  |  |
| --- | --- | --- | --- |
| **名称** | **ID** | **链接** | **说明** |
| Dragonfly Manager | 15945 | <https://grafana.com/grafana/dashboards/15945> | Dragonfly Manager 的 Grafana 面板。 |
| Dragonfly Scheduler | 15944 | <https://grafana.com/grafana/dashboards/15944> | Dragonfly Scheduler 的 Grafana 面板。 |
| Dragonfly Client | 21053 | <https://grafana.com/grafana/dashboards/21053> | Dragonfly Client 与 Dragonfly Seed Client 的 Grafana 面板。 |
| Dragonfly Seed Client | 21054 | <https://grafana.com/grafana/dashboards/21054> | Dragonfly Seed Client 的 Grafana 面板。 |

## **Nydus**

Nydus v2.3.0 发布，详见 [Nydus Image Service v2.3.0](https://github.com/dragonflyoss/nydus/releases/tag/v2.3.0)。

- builder：支持 `--parent-bootstrap` 用于合并。
- builder/nydusd：支持批量 chunk 合并。
- nydusify/nydus-snapshotter：支持 OCI reference types。
- nydusify：支持远程镜像的导出/导入。
- nydusify：支持 `--push-chunk-size`，用于大体积镜像。
- nydusd/nydus-snapshotter：支持基本的 failover 与热升级（hot upgrade）。
- nydusd：支持 fusedev 的 overlay 可写挂载。

## **Console**

Console v0.2.0 发布，重做了 UI、改进了交互流程。此外新增了更多功能页面，例如预热、Task Manager、PAT（Personal Access Tokens）管理等。更多细节参见[文档](https://d7y.io/docs/next/advanced-guides/web-console/)。

## **文档**

重构网站文档，让 Dragonfly 对用户来说更简单、更实用，参见 [d7y.io](https://d7y.io/)。

## **重要缺陷修复**

以下内容只列出本次发布中比较重要的缺陷修复。

- 修复调度期间构造 DAG（Directed Acyclic Graph，有向无环图）时出现的线程安全问题。
- 修复 OpenTelemetry 库引起的内存泄漏。
- 避免 dynconfig 从 Manager 刷新数据时触发热重载。
- 防止并发下载请求导致状态机迁移失败。
- 使用 `context.Background()` 避免 dfdaemon 取消 stream。
- 修复 job 记录过多时清理过期 job 拖慢数据库的性能问题。
- 复用 gRPC 连接池，避免重复构造请求。

## **AI 基础设施**

#### **Model Spec**

Dragonfly 社区正在协作定义 OCI Model Specification。OCI Model Specification 旨在为在云原生环境中打包、分发与运行 AI 模型提供一套标准方式。该规范的目标是把模型打包为 OCI artifact，以利用 OCI 的分发能力并保证模型部署的效率，更多细节参见 [CloudNativeAI/model-spec](https://github.com/CloudNativeAI/model-spec)。

#### **支持加速分发 Hugging Face Hub（Git LFS）上的 AI 模型**

把通过 Git LFS 协议下载的大文件改为经 Dragonfly P2P 分发，参见[文档](https://d7y.io/docs/next/operations/integrations/hugging-face/)。

> 💡 **译注**：这几条功能看起来零散，其实指向同一个使用场景的两种负载。传统镜像层的瓶颈是「层数少、单层大」，所以一份 P2P 协议加上 seed peer 就够了；而 Nydus 的按需加载和 AI 模型的 Git LFS 下载都是「大量小 piece / 小文件」的负载，瓶颈从带宽变成每 piece 的哈希、元数据查询与 gRPC 往返。v2.2.0 里针对 Nydus 的那五项优化（独立缓存、RocksDB 前缀搜索、CRC-32 硬件加速、连接复用、`X-Dragonfly-Prefetch`）以及把 Git LFS 纳入 P2P，本质都是在补这一侧的常数开销。

## **维护者**

社区新增了四位 Maintainer，希望能帮助更多贡献者参与社区。

- [Han Jiang](https://github.com/CormickKneey)：就职于快手，将专注于 Dragonfly 的工程工作。
- [Yuan Yang](https://github.com/yyzai384)：就职于阿里巴巴集团，将专注于 Dragonfly 的工程工作。

## **其他**

更多细节可以查看 [CHANGELOG](https://github.com/dragonflyoss/dragonfly/blob/main/CHANGELOG.md)。

## **链接**

- Dragonfly 网站：<https://d7y.io/>
- Dragonfly 仓库：<https://github.com/dragonflyoss/dragonfly>
- Dragonfly Client 仓库：<https://github.com/dragonflyoss/client>
- Dragonfly Console 仓库：<https://github.com/dragonflyoss/console>
- Dragonfly Charts 仓库：<https://github.com/dragonflyoss/helm-charts>
- Dragonfly Monitor 仓库：<https://github.com/dragonflyoss/monitoring>

## **Dragonfly Github**

![Dragonfly GitHub 二维码](https://www.cncf.io/wp-content/uploads/2025/01/unnamed-75.png)

---

## 总结

- **客户端 Rust 化是本版本最重的改动**：它同时指向内存安全与性能两个诉求，并把客户端拆成独立子模块，此后客户端可以按自己的节奏发版。
- **限速是分层的**：下载、上传、预取三条通道各有独立限速，预取限速的意义在于「别让后台预热把前台的在线下载挤掉」，这是生产环境里最常见的相互干扰。
- **协议升 V2 意味着生态要跟上**：规范落在独立的 `dragonflyoss/api`，客户端、scheduler、seed peer 都要按新契约实现，好处是更规范、更清晰、性能更好。
- **预热能力向多集群、多架构扩展**：三档预热范围加 scheduler cluster ID，让「预热到哪个集群的哪些节点」变成可配置项，而不是全量广播。
- **AI 场景是新增量**：OCI Model Spec 与 Hugging Face Git LFS 加速都指向「把模型当 artifact 分发」，复用已有的 P2P 与 registry 生态。
- 一句话概括：v2.2.0 一边补工程债（Rust 客户端、协议 V2、内存泄漏），一边为小文件与模型分发这两个新负载做常数级优化。
