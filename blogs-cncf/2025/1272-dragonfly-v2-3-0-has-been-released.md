# Dragonfly v2.3.0 发布

> 原文标题：Dragonfly v2.3.0 has been released
> 原文链接：https://www.cncf.io/blog/2025/08/15/dragonfly-v2-3-0-has-been-released/
> 发布日期：2025-08-15

---

## 核心要点

- v2.3.0 引入**持久化缓存任务**与配套命令行工具 `dfcache`，面向机器学习模型 checkpoint 这类超大文件的读写与分发场景，导出时用硬链接替代文件复制。
- 新增用 Rust 实现的 P2P 文件传输协议 **Vortex**，采用 TLV（Tag-Length-Value）封装，Length 字段 32 位、单包最大 4 GiB。
- 大文件分发链路重写：调度算法、peer 间负载均衡、P2P 协议与网络传输层同时优化，Client 与 Scheduler 两侧都有性能改动。
- 可观测性补上 OpenTelemetry tracing，覆盖 Manager、Scheduler、Peer 三段，可用单个 task ID 查端到端下载延迟并在 Jaeger 中查看。
- 安全与治理能力补齐：Personal Access Token 支持 scope 细粒度授权、用户操作审计日志、GC 审计日志与手动强制 GC、磁盘空间校验和按水位触发的 LRU 回收。
- 与 CNCF TAG Security 联合完成一次安全审计，具体问题与修复记录在 issue #3811。

## 导读

Dragonfly 是 CNCF 的 P2P 文件分发与镜像加速项目，v2.3.0 这个版本的主线很清楚：把「一次性分发」扩展成「可持久复用的缓存」，再用协议和调度优化把大文件场景的性能拉起来。文章按功能块逐项罗列了 12 项改动，其中 dfcache、Vortex 协议、大文件分发增强和 OpenTelemetry tracing 是值得重点关注的四项，其余多是围绕存储管理、审计与预热的工程化补齐。如果你在跑大规模镜像分发或模型权重分发，可以从「持久化缓存任务」和「磁盘 GC 水位」两节判断是否值得升级。

---

## 新特性

### 持久化缓存任务（Persistent Cache Task）

它被设计成为任务提供持久化缓存能力。这个工具可以在 P2P 网络里导入和导出文件，方案专门针对高速读写做过工程化设计，因此在涉及大文件的场景里尤其有优势——比如机器学习模型 checkpoint，这类数据需要在网络中快速、可靠地访问和分发，直接关系到训练与推理流程能否跑起来。借助 P2P 分发与持久化缓存，dfcache 能显著降低 I/O 瓶颈，加快大体积数据资产的周转。

下图示意 `dfcache` 一次导入导出所经过的链路：

{{< figure src="/images/posts/cncf/1272-dragonfly-v2-3-0-has-been-released/01-dfcache-p2p-flow.svg"
    caption="dfcache 把文件注册成持久化缓存任务，由 Scheduler 调度 peer 之间互相取片，导出时用硬链接把缓存文件直接挂到目标路径。" >}}

关于 `dfcache` 命令行工具的用法，请参考：[dfcache](https://d7y.io/docs/next/reference/commands/client/dfcache/)。

```
$ dfcache import /tmp/file.txt  
⣷ Done: 2229733261
```

```
dfcache export 2229733261 -O /tmp/file.txt
```

> 💡 **译注**：普通 task 是「下载完就结束」，缓存随任务生命周期回收；持久化缓存任务的意义在于让文件在本地长期留存并可被反复引用，所以 `import` 返回的是一个 task ID（示例里的 `2229733261`），后续 `export` 靠这个 ID 定位数据。这也解释了为什么导出要用硬链接——数据本来就已经在本地磁盘上了，再复制一遍纯属浪费。

### 资源搜索（任务与持久化缓存任务）

资源搜索特性支持统一查询任务，涵盖文件、镜像以及持久化缓存任务。它优化了资源访问路径，提升了任务管理与检索的效率。

### Vortex：基于 TLV 的 P2P 文件传输协议

Vortex 协议是 Dragonfly 项目的一部分，用 Rust 实现的高性能点对点（P2P）文件传输协议。它采用 TLV（Tag-Length-Value）格式做高效、灵活的数据传输，非常适合大规模文件分发场景。

包格式：

- Packet Identifier（8 位）：唯一标识每一个数据包
- Tag（8 位）：指明 Value 字段里的数据类型
- Length（32 位）：表示 Value 字段的长度，最大 4 GiB
- Value（变长）：实际数据内容，最大 1 GiB

协议格式：

```
-------------------------------------------------------------------------------------------------  
|                            |                   |                    |                         |  
| Packet Identifier (8 bits) |    Tag (8 bits)   |  Length (32 bits)  |   Value (up to 4 GiB)   |  
|                            |                   |                    |                         |  
-------------------------------------------------------------------------------------------------
```

更多信息请参考 [Vortex 协议文档](https://github.com/dragonflyoss/vortex/blob/main/docs/README.md)。

> 💡 **译注**：选 TLV 而不是 JSON / protobuf 这类带 schema 的编码，是因为流的每个包都要被快速判断类型并路由——8 位的 Tag 让接收端不做反序列化就能知道「这是分片数据还是控制指令」，Length 前置则允许直接跳过不关心的包。对动辄几十 GB 的模型权重来说，这种「零解析开销」的设计比压缩率更值钱。

### 大文件分发能力增强

本次发布显著增强了 Dragonfly 的大文件分发能力，效率与性能都有提升。我们重写了面向大文件场景的调度算法，让资源与任务的分配更聪明；同时新增了机制，在大文件传输期间更有效地平衡各 peer 的负载。对 P2P 协议和网络传输层的优化进一步提升了传输效率。

这些改进包括针对 [Client](https://github.com/dragonflyoss/client) 和 [Scheduler](https://github.com/dragonflyoss/dragonfly) 的性能优化，更多细节可以查看项目里的 PR。

### Personal Access Token（PAT）支持 scope

通过允许用户为每个 PAT 定义具体的访问权限（scope），我们显著提升了 Open API 交互的安全性。PAT 不再只能授予宽泛权限，现在可以限制到某个集成或任务真正需要的那部分特权。

### 预热能力增强

#### 为预热任务实现分布式限流

通过在分布式系统中限制预热请求的发起速率，避免过量的预热活动压垮源站。这项增强让预热过程更稳定。

#### 预热支持设置 piece 长度

允许调整 piece 大小后，用户可以优化数据传输效率，在大文件场景下尤其明显。

#### 灵活的预热范围：按百分比或数量设置 peer 范围

该特性让用户能更精确地指定预热覆盖的范围。

### 用户操作审计日志

这个特性引入了完整的审计日志能力，用于追踪系统中的用户操作。审计日志会记录用户执行的关键动作，例如发起预热任务、删除任务缓存，以及其他重要的系统交互。

### 垃圾回收

Dragonfly 支持 GC 审计日志与 GC 作业记录，用于追踪和管理垃圾回收活动。Manager 支持自动化的 GC 记录保留，可以按可配置的时间段保存记录；同时也提供了按需手动触发强制 GC 的能力。

该特性保证了对 GC 过程的高效监控和管理，既通过自动保留策略提供灵活性，也支持人工介入立即执行 GC。

### 用硬链接优化文件下载

文件下载需要既高效又安全。如果用户下载的是一个大文件，先下载再复制到输出路径并不高效；我们可以改为给文件创建一个硬链接，把这个链接交给用户。这样就能避免复制文件，省下时间和资源。如果硬链接失败（例如跨文件系统），dfdaemon 会回退到复制文件。

更多信息请参考[文件下载工作流](https://github.com/dragonflyoss/design/blob/main/systems-analysis/file-download-workflow-with-hard-link/README.md)。

### Piece 哈希计算的硬件加速

该特性启用了硬件加速的 Piece 哈希计算，性能和效率都有显著提升。借助专用硬件，哈希计算过程被加速，大文件的处理速度随之提升。

### 存储管理增强

#### 操作前的磁盘空间校验

该特性通过实现磁盘空间校验增强了客户端的存储功能。检测到磁盘空间不足时，客户端会返回失败响应，避免潜在的数据损坏或操作不完整。

#### 磁盘垃圾回收管理

该特性通过引入基于磁盘用量的可配置 GC 阈值，增强了 Peer 的磁盘管理能力。`distThreshold` 参数允许用户指定一个具体的磁盘容量（例如 `10TiB`）作为计算 GC 触发点的基准。设置之后，`distHighThresholdPercent`（例如 80%）与 `distLowThresholdPercent`（例如 60%）会相对于该容量计算。如果未提供 `distThreshold` 或将其设为 0，则这两个百分比基于磁盘的实际总空间计算。磁盘用量超过高水位时，Dragonfly 触发 GC（LRU）回收空间；用量回落到低水位以下时，GC 停止。这使得逻辑上的部分磁盘空间可以被高效地用于缓存，提升资源利用率与系统性能。

> 💡 **译注**：`distThreshold` 的价值在于把「缓存能用多少盘」和「整块盘有多大」解耦。线上常见的是 10TiB 的数据盘上只划 2TiB 给缓存：不设这个参数，80% 高水位意味着要等盘用到 8TiB 才回收，早就把别的业务挤爆了；设成 2TiB 之后，1.6TiB 就开始 LRU 回收，缓存空间变成可预期的预算。

### 支持 OpenTelemetry 链路追踪

Dragonfly 支持基于 OpenTelemetry 的 tracing，覆盖 Manager、Scheduler 和 Peer。这为下载过程提供了端到端可见性，用户可以用一个具体的 task ID 查询详细信息，例如整体下载延迟。该集成让整个系统的监控与性能分析变得高效。

在 Manager、Scheduler 和 Peer 中按如下方式添加 tracing 配置。

之后就可以访问 Jaeger UI 查看 trace。

更多信息请参考 [Tracing 文档](https://d7y.io/docs/next/operations/best-practices/observability/tracing/)。

### 安全性增强

我们诚挚感谢 [CNCF TAG Security](https://tag-security.cncf.io/) 在本次联合安全审计中的协作。他们的专业能力与细致审查帮助我们找出了 Dragonfly 中需要改进的安全面。关于所处理的具体安全问题及对应修复，请参考该 issue：[#3811](https://github.com/dragonflyoss/dragonfly/issues/3811)。

## Nydus

### 重要 bug 修复

- 修复了 `sysinfo` 库导致的内存泄漏与文件描述符泄漏。
- 清理 Unix domain socket（UDS），避免 dfdaemon 启动崩溃。
- 防止客户端重复从多个父节点下载同一个 piece。

### 其他

更多细节见 [CHANGELOG](https://github.com/dragonflyoss/dragonfly/blob/main/CHANGELOG.md)。

### 链接

- Dragonfly 官网：<https://d7y.io/>
- Dragonfly 仓库：<https://github.com/dragonflyoss/dragonfly>
- Dragonfly Client 仓库：<https://github.com/dragonflyoss/client>
- Dragonfly Console 仓库：<https://github.com/dragonflyoss/console>
- Dragonfly Charts 仓库：<https://github.com/dragonflyoss/helm-charts>
- Dragonfly Monitor 仓库：<https://github.com/dragonflyoss/monitoring>

---

## 总结

- **主线是「缓存」而不是「分发」**：持久化缓存任务把一次性下载变成可长期复用、可按 task ID 再次 `export` 的本地资产，这才是模型权重、数据集这类场景真正缺的东西。
- **Vortex 协议选型很务实**：TLV + 8 位 Tag + 32 位 Length，牺牲了一点表达力，换来接收端零解析即可路由，适合超大文件的流式传输。
- **性能改进集中在长尾**：调度算法、peer 负载均衡、P2P 协议与传输层四处同时动刀，说明 v2.3.0 盯的是「大文件在大量 peer 下越传越慢」这个老问题。
- **可观测性终于覆盖全链路**：Manager / Scheduler / Peer 三段都接 OpenTelemetry，能用 task ID 定位单次下载的耗时分布，比翻日志可靠得多。
- **运维侧的坑要留意**：`distThreshold` 相关阈值一旦按逻辑容量配置，实际可用缓存空间就会小于物理盘容量，做容量规划时要按这个预算算，别按整盘算。
- 一句话：这个版本把 Dragonfly 从「镜像分发加速器」往「通用大文件 P2P 缓存层」推了一步。
