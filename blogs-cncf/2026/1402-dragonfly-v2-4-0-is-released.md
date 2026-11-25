# Dragonfly v2.4.0 发布

> 原文标题：Dragonfly v2.4.0 is released
> 原文链接：https://www.cncf.io/blog/2026/02/05/dragonfly-v2-4-0-is-released/
> 发布日期：2026-02-05
> 原文作者：epower

---

## 核心要点

- v2.4.0 引入基于 TLV 的 **Vortex** 传输协议替代 peer 之间的 gRPC：TCP 版大文件下载耗时降低 **50%**，QUIC 版降低 **40%**，同时压低峰值内存。
- 新增**两阶段调度算法**：中心调度 + 节点级二次调度，按实时负载做 P2P 下载选点。
- 新增 **Request SDK**，用一致性哈希把用户请求路由到 Seed Peer，取代原先依赖 Kubernetes Service 的负载均衡。
- 多集群部署简化为给每个集群显式指定 `schedulerClusterID`，不再依赖 IDC、hostname、IP 这类位置元数据推断集群亲和性。
- Go client 正式弃用，后续开发与维护全部转向 **Rust client**；Nydus 增加 CRC32 校验、FUSE 请求重发、Nydus-to-OCI 反向转换。

## 导读

这是一个典型的项目版本公告，信息密度集中在传输层和调度层的两个改动上。Vortex 协议的意义不只是「快 50%」，而是把 peer 之间数据面从 gRPC 的通用 RPC 框架换成 TLV 二进制格式——少一层序列化和 HTTP/2 帧开销，对动辄 GB 级的镜像和模型分发是直接收益。两阶段调度则针对 P2P 网络里最常见的失效模式：中心调度器看不到每个节点的实时负载，选出的源节点可能正在被大量下载压满。本文逐条列出新增特性、破坏性变更（Go client 弃用）、以及 Nydus 侧的修复清单，适合升级前对照检查。

---

Dragonfly v2.4.0 发布了！感谢所有让这个 [Dragonfly](https://d7y.io/) 版本得以发布的[贡献者](https://github.com/dragonflyoss/dragonfly/graphs/contributors)。

### 新特性与改进

#### 负载感知调度算法

一个两阶段调度算法，把中心调度与节点级二次调度结合起来，基于实时负载感知来优化 P2P 下载性能。

更多信息请参考[调度](https://d7y.io/docs/next/operations/deployment/applications/scheduler/#scheduling)。

> 💡 **译注**：一阶段调度由 Scheduler 在所有候选 peer 里挑出一批，二阶段由 peer 自己按 CPU、带宽、正在进行的下载任务等本地指标再筛一次。这么拆的原因是可扩展性——集群上万节点时，中心调度器逐个采集实时负载既不现实也会成为瓶颈，把「细粒度决策」下沉到节点侧，中心只需要维护粗粒度的拓扑与容量视图。

#### P2P 文件传输支持 Vortex 协议

Dragonfly 提供了基于 TLV 的新传输协议 Vortex，用于提升内网环境下的下载性能。它用 TLV（Tag-Length-Value）格式作为轻量协议，替代 peer 之间数据传输所用的 gRPC。与 gRPC 相比，基于 TCP 的 Vortex 把大文件下载时间降低 50%，基于 QUIC 的 Vortex 降低 40%，两者都有效降低了峰值内存占用。

更多信息请参考 [TCP Protocol Support for P2P File Transfer](https://github.com/dragonflyoss/design/blob/main/systems-analysis/tcp-protocol/tcp-protocol.md) 和 [QUIC Protocol Support for P2P File Transfer](https://github.com/dragonflyoss/design/blob/main/systems-analysis/quic-protocol/quic-protocol.md)。

下图是 peer 之间数据面的协议切换：

{{< figure src="/images/posts/cncf/1402-dragonfly-v2-4-0-is-released/01-vortex.svg"
    caption="同一份 piece 数据，从 gRPC 的帧封装加 protobuf 序列化换成 TLV 直读，省下的编码开销直接体现在大文件下载时间和峰值内存上。" >}}

#### Request SDK

一个用一致性哈希把用户请求路由到 Seed Peer 的 SDK，取代了此前基于 Kubernetes Service 的负载均衡方式。

### 用 scheduler cluster ID 简化多集群 Kubernetes 部署

Dragonfly 支持通过给每个集群显式指定 `schedulerClusterID`，来简化多 Kubernetes 集群的部署与管理。这种方式让用户直接控制集群亲和性，而不必依赖 IDC、hostname 或 IP 这类基于位置的调度元数据。

借助该特性，每个 Peer、Seed Peer 和 Scheduler 都通过一个明确定义的 scheduler cluster ID 确定自己的目标调度集群。这保证了集群之间的精确隔离，以及可预测的跨集群行为。

更多信息请参考 [Create Dragonfly Cluster Simple](https://d7y.io/docs/next/getting-started/quick-start/multi-cluster-kubernetes/#create-dragonfly-cluster-simple)。

### Manager 与 Scheduler 组件的性能与资源优化

增强了 Manager 和 Scheduler 组件的服务性能与资源利用率，同时显著降低 CPU 与内存开销，带来更高的系统效率和更好的资源管理。

### 增强的预热能力

- 预热任务支持基于 IP 选择 peer，采用带优先级的选点逻辑：指定 IP 优先级最高，其次是按数量选择，最后是按百分比选择。
- 支持在单个请求中预热多个 URL。
- 支持通过 Scheduler 的 gRPC 接口预热文件和镜像。

### 按镜像 blob 的 SHA256 计算 task ID，避免重复下载

Client 现在支持直接从镜像 blob 的 SHA256 哈希计算 task ID，而不再使用下载 URL。当同一个 blob 从不同 registry 域名被访问时，这一改进可避免重复下载与数据重复。

> 💡 **译注**：同一个镜像层在 `docker.io`、私有 Harbor、以及各云厂商的镜像加速域名下 URL 完全不同，但内容哈希一致。用 URL 作 task ID，Dragonfly 会认为这是三个不同任务，各下载一遍；改用 blob digest 作 ID，就能命中同一份 P2P 缓存。

### 缓存 HTTP 307 重定向以支持分片下载

支持缓存 HTTP 307（Temporary Redirect）响应，以优化 Dragonfly 的多分片下载性能。当一个下载 URL 被拆成多个分片时，重定向目标现在会被缓存，从而消除冗余的重定向请求并降低延迟。

### Go Client 弃用，由 Rust client 替代

Go client 已弃用，由 [Rust Client](https://github.com/dragonflyoss/client) 替代。未来所有开发与维护将只聚焦于 Rust client，它提供更好的性能、稳定性与可靠性。

更多信息请参考 [dragoflyoss/client](https://github.com/dragonflyoss/client)。

#### 其他改进

- 在 Dragonfly Rust client 中为 ARM64 启用 64K 页大小支持。
- 修复 `dfget version` 输出中缺失 git commit metadata 的问题。
- 支持 containerd V3 配置下 `io.containerd.cri.v1.images` 插件的 `config_path`。
- 在 reqwest 中用 hickory-dns 替换 glibc DNS resolver，实现 DNS 缓存，避免分片下载期间过多的 DNS 查询。
- 支持 `--include-files` 标志，从目录中有选择地下载文件。
- 增加 `--no-progress` 标志，用于关闭下载进度条输出。
- 后端操作支持自定义请求头，可灵活配置 HTTP 请求的 header。
- 重构日志输出，减少冗余日志并提升整体日志效率。

### 重要 bug 修复

- 将数据库字段类型从 text 改为 longtext，以支持存储预热任务的信息。
- 修复 Scheduler 关闭期间重复停止 seed peer 服务导致的 panic。
- 修复只指定 Redis 密码、未设置用户名时 broker 认证失败的问题。

### Nydus

#### 新特性与改进

- Nydusd：为 RAFS V5 和 V6 两种格式增加 CRC32 校验支持，增强数据完整性验证。
- Nydusd：在 nydusd 恢复（restoration）期间支持重发 FUSE 请求，提升守护进程恢复的可靠性。
- Nydusd：增强 VFS 状态保存机制，以支持守护进程热升级与故障转移。
- Nydusify：引入 Nydus 到 OCI 的反向转换能力，可无缝迁移回 OCI 格式。
- Nydusify：为镜像拷贝实现零磁盘传输，显著降低拷贝操作期间的本地磁盘占用。
- Snapshotter：在 bootstrap 中内置 `blob.meta`，提升 RAFS v6 镜像的 blob 拉取可靠性。

#### 重要 bug 修复

- Nydusd：修复 registry 认证中 `access_token` 字段的 auth token 拉取。
- Nydusd：为 umount API 增加递归的 inode/dentry 失效处理。
- Nydus Image：修复 optimize 子命令中的多个问题，并增加后端配置支持。
- Snapshotter：为 proxy 模式实现惰性父节点恢复，以处理父快照缺失的情况。

我们鼓励你访问 [d7y.io](https://d7y.io/) 网站了解更多。

### 其他

更多细节可查看 [CHANGELOG](https://github.com/dragonflyoss/dragonfly/blob/main/CHANGELOG.md)。

### 链接

- Dragonfly 网站：<https://d7y.io/>
- Dragonfly 仓库：<https://github.com/dragonflyoss/dragonfly>
- Dragonfly Client 仓库：<https://github.com/dragonflyoss/client>
- Dragonfly Console 仓库：<https://github.com/dragonflyoss/console>
- Dragonfly Charts 仓库：<https://github.com/dragonflyoss/helm-charts>
- Dragonfly Monitor 仓库：<https://github.com/dragonflyoss/monitoring>

## 总结

- **升级优先级最高的是传输层**：Vortex 在 TCP 下省 50%、QUIC 下省 40% 的大文件下载时间，改动集中在 peer 之间，属于不换 API 就能拿到的性能收益。
- **调度从「中心全知」转向「分层决策」**：两阶段算法把实时负载的判断下沉到节点侧，是 P2P 系统扩展到大规模集群的必然选择。
- **多集群配置项要提前规划**：如果现在依赖 IDC / hostname 推断集群亲和性，v2.4.0 之后应尽早切到显式 `schedulerClusterID`，避免位置元数据变化导致跨集群串流。
- **破坏性变更只有一个但要立刻处理**：Go client 弃用，自研工具链里如果嵌入过 Go client，需要迁移到 Rust client。
- **task ID 语义变化可能影响缓存命中率**：从 URL 改为 blob SHA256 后，历史缓存键不再匹配，升级初期会有一段缓存重建期。
