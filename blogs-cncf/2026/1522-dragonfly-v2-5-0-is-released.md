# Dragonfly v2.5.0 发布

> 原文标题：Dragonfly v2.5.0 is released
> 原文链接：https://www.cncf.io/blog/2026/06/30/dragonfly-v2-5-0-is-released/
> 发布日期：2026-06-30
> 原文作者：Gaius Qi（Dragonfly Maintainer）

---

## 核心要点

- 客户端新增 `dfget hf://` 与 `dfget modelscope://` 协议：模型仓库可直接从 Hugging Face 与 ModelScope 下载，Git LFS 数据走 Dragonfly P2P 加速。
- 新增 `dragonfly-injector` Mutating Admission Webhook，通过注解策略把客户端二进制、dfdaemon socket 挂载与 CLI 工具注入应用 Pod，无需重建镜像即可使用 P2P 下载。
- 新增下载黑名单（blocklist）作为应急手段：被拦截的 gRPC 下载返回 `PermissionDenied`，HTTP 代理下载返回 `FORBIDDEN`。
- 限流覆盖控制面与客户端：Manager / Scheduler 的 gRPC 服务端可对 unary 请求与流式连接限流，客户端支持出向、入向、回源、预取带宽与自适应限流。
- 新增 `dfctl` 命令管理客户端本地任务；容器镜像代理配置可简化为一份 `_default/hosts.toml`，dfdaemon 从 containerd 的 `ns` 查询参数推断上游 registry。
- Nydus 新增 virtio-pmem DAX 的 uffd 支持、Storage 层从 Proxy 模式切换到 Dragonfly SDK 模式，以及镜像与 OCI 格式互转。

## 导读

这是一篇标准的版本发布公告，但两个方向上的变化值得多看一眼：向上，Dragonfly 把「P2P 加速」直接做到了模型仓库这一层（`hf://`、`modelscope://`），正好对上当下 AI 工作负载拉取大模型权重的刚需；向下，injector webhook 让 P2P 能力可以不侵入业务镜像地注入 Pod。除此之外，黑名单、全链路限流、`dfctl` 与 registry 配置简化，补的都是运维侧长期被抱怨的短板。下面按原文章节完整列出新增能力、重要修复与 Nydus 的更新。

---

Dragonfly v2.5.0 正式发布。

感谢所有让这个 [Dragonfly](https://d7y.io/) 版本得以发布的[贡献者](https://github.com/dragonflyoss/dragonfly/graphs/contributors)。

## 新特性与增强

### 直接从 Hugging Face 与 ModelScope 下载仓库

Dragonfly Client 现在支持直接从 Hugging Face 与 ModelScope 下载模型仓库。用户可以运行 `dfget hf://deepseek-ai/DeepSeek-OCR`、`dfget modelscope://models/deepseek-ai/DeepSeek-OCR` 这样的命令来拉取仓库。Git LFS 数据通过 Dragonfly P2P 加速下载，其余的仓库元数据则通过 Git 协议获取。

更多信息请参考 [Hugging Face 仓库下载](https://github.com/dragonflyoss/dragonfly/issues/4419) 与 [ModelScope 仓库下载](https://github.com/dragonflyoss/dragonfly/issues/4420)。

**用于 Kubernetes Webhook 注入的 Dragonfly Injector**

Dragonfly 提供了 [dragonfly-injector](https://github.com/dragonflyoss/dragonfly-injector)，一个用于自动注入 P2P 能力的 Kubernetes Mutating Admission Webhook。它可以通过基于注解的策略，把 Dragonfly 客户端二进制与配置、dfdaemon socket 挂载以及 CLI 工具注入应用 Pod，使 Pod 无需重建容器镜像即可使用 Dragonfly 下载文件。Helm Chart 现在也支持在启用 webhook 注入的情况下部署 Dragonfly。

更多细节请参考 [配合 webhook 注入使用 Dragonfly](https://d7y.io/docs/next/getting-started/installation/helm-charts/#using-dragonfly-with-webhook-injection)。

{{< figure src="/images/posts/cncf/1522-dragonfly-v2-5-0-is-released/01-injector.svg"
    caption="webhook 注入的路径：MutatingAdmissionWebhook 在 Pod 创建时按注解决定是否注入，注入后 Pod 内的 dfdaemon 与 CLI 通过挂载的 socket 走 Dragonfly P2P，而镜像本身不需要包含任何 Dragonfly 组件。" >}}

> 💡 **译注**：为什么「注入」这件事在 P2P 分发场景里格外重要？因为 P2P 下载链路要求每个节点上都有一个常驻的 dfdaemon 作为本地代理，而绝大多数业务镜像既不自带这个二进制，也不愿意为了下载方式而改动构建流程。webhook 注入把「安装 P2P 客户端」从构建期挪到了调度期：Pod 起来时由 apiserver 侧补上二进制、配置与 socket 挂载，业务容器完全无感，镜像保持原样。代价是这条注入链路的可用性变成了下载链路的前置依赖——webhook 不可用时要么拒绝创建 Pod，要么按失败策略放行。

### 用于下载控制的黑名单

Dragonfly 支持在 Manager 控制台配置黑名单，以禁用特定下载。这可以作为一项应急措施，缓解突发异常请求对服务造成的影响。被拦截的下载被命中时，gRPC 下载返回 `PermissionDenied` 错误码，HTTP 代理下载返回 `FORBIDDEN` 状态。

更多信息请参考 [黑名单](https://d7y.io/docs/next/advanced-guides/blocklist/)。

### 全面的限流能力

Dragonfly 在控制面与客户端两侧引入了更完整的限流能力。Manager 与 Scheduler 的 gRPC 服务端现在支持可配置的请求速率限制，覆盖 unary 请求与流式连接。客户端支持出向带宽、入向带宽、回源带宽、预取带宽、上传请求、下载请求以及自适应限流，以便更好地保护源站服务，并在高负载下提升系统稳定性。

更多信息请参考 [限流](https://d7y.io/docs/next/advanced-guides/rate-limit/)。

### dfctl 命令行工具

Dragonfly Client 引入了 `dfctl`，一个用于管理客户端本地存储中任务的命令行工具，涵盖 tasks、persistent tasks 与 persistent cache tasks。它支持列出与移除本地资源，并可通过 Scheduler 预热文件与镜像任务。

更多信息请参考 [dfctl](https://d7y.io/docs/next/reference/commands/client/dfctl/)。

### 容器镜像代理配置简化

dfdaemon 现在可以从 containerd registry mirror 请求所附加的 `ns` 查询参数推断上游 registry。配合 `proxyAllRegistries: true`，用户只需一份 `_default/hosts.toml` 配置就能把所有 registry 都路由到 Dragonfly，而不再需要为每个 registry 维护单独的 `hosts.toml` 文件与 `X-Dragonfly-Registry` 头。

更多信息请参考 [从 containerd ns 查询参数推断上游 registry](https://github.com/dragonflyoss/client/issues/1791) 与 [proxyAllRegistries 文档更新](https://github.com/dragonflyoss/d7y.io/pull/410)。

### 客户端下载与传输优化

Dragonfly Client 在多个方面提升了下载效率与文件传输可靠性。parent selector 与 piece collector 现在协作更紧密，在做出调度决策之前先收集到足够多的 parent peer，从而提升带宽利用率，同时对不稳定的 parent peer 保留优雅回退。文件导出与下载操作现在使用带缓冲写入，gRPC 流缓冲区大小与连接设置也做了调整，以改善大文件传输性能。

### HTTP 处理与重定向安全改进

HTTP 后端现在使用 HTTP/1.1，并改进了 stat 请求处理：当响应带 `Transfer-Encoding` 但没有 `Content-Length` 时，改用 HEAD 请求重试。Dragonfly 还会在跟随跨源重定向时剥离 `Authorization`、`Cookie` 这类敏感头，并且不再缓存相对路径形式的 HTTP 307 重定向 Location，但在请求处理过程中仍能正确解析它们。

### 其他增强

- Manager 新增 ExternalRedis 的 TLS 支持，包括 CA 证书、客户端证书、密钥与 `insecureSkipVerify` 选项。
- 移除已废弃的 V1 预热 API 端点，并把健康检查统一到 `/healthy` 端点。
- 改进上传与下载的指标采集，移除未使用的 gRPC piece 下载逻辑。
- 改进 `INSTANCE_NAME` 生成方式：使用 Kubernetes 构建期环境变量，并回退到系统主机名。
- 新增 dfdaemon 的 `hickory_dns` 选项，使 DNS 解析器行为可配置。
- 改进 OCI registry blob 下载的任务 ID 计算，减少跨 registry 的重复下载与存储。

## 重要缺陷修复

- 修复 peer TTL 与 `concurrent_piece_count` 的 Redis Lua 脚本参数顺序问题，避免意外的 key 过期与错误的 peer 状态。
- 修复 PostgreSQL 在初始化默认 Scheduler Cluster 与 Seed Peer Cluster 记录之后 SERIAL 序列的处理问题，避免创建新集群时主键冲突。
- 修复相对路径 HTTP 307 重定向的处理：对相对 `Location` 值跳过缓存，并在跟随重定向之前基于 base URL 解析。

## Nydus

### 新特性与增强

- 支持为 Ondemand 数据构建预取优化的 layer blob。
- 支持把 Nydus 镜像转换为 OCI 格式，以及转换为本地归档/从本地归档转换。
- Nydusify Copy 支持零磁盘传输。
- 为 virtio-pmem DAX 后端引入基于 uffd 的支持，以便在 Kata 场景下实现高性能的按需镜像加载。
- 支持把 Storage 层从 Proxy 模式切换为 Dragonfly SDK 模式，以提升 P2P 缓存命中性能。
- 支持使用短容器 ID 提交，并在提交前同步文件系统。
- 支持在恢复 Nydusd 时重发 FUSE 请求，修复热升级测试。

### 重要缺陷修复

- 修复 Blobfs 与 fuse-backend-rs 0.12.0 的兼容性。
- 修复 failover-policy 参数解析。
- 修复 Builder 在符号链接覆盖目录时发生的 panic。
- 修复 chunkdict 去重逻辑、DBSCAN 聚类与 chunk 排序中的多个问题。
- 修复 Nydus 镜像识别逻辑。
- 修复 fusedev 中嵌套挂载点的重新挂载失效问题。
- 修复 Nydusctl 后端指标计数器被重置时出现的异常值。
- 修复 Nydusify 在镜像名被修改后找不到 blob 的问题。
- 修复 Nydusify 中的纯 HTTP 转换。

## 其他

更多细节可以查看 [CHANGELOG](https://github.com/dragonflyoss/dragonfly/blob/main/CHANGELOG.md)。

## 链接

- Dragonfly 官网：<https://d7y.io/>
- Dragonfly 仓库：<https://github.com/dragonflyoss/dragonfly>
- Dragonfly Client 仓库：<https://github.com/dragonflyoss/client>
- Dragonfly Injector 仓库：<https://github.com/dragonflyoss/dragonfly-injector>
- Dragonfly Console 仓库：<https://github.com/dragonflyoss/console>
- Dragonfly Charts 仓库：<https://github.com/dragonflyoss/helm-charts>
- Dragonfly Monitor 仓库：<https://github.com/dragonflyoss/monitoring>

---

## 总结

- **两个发力方向**：向上接入模型仓库（`hf://`、`modelscope://`，仅 Git LFS 走 P2P、元数据走 Git 协议），向下用 injector webhook 把 P2P 能力无侵入地注入业务 Pod。
- **运维短板被补齐**：黑名单提供应急开关（gRPC 返回 `PermissionDenied`、HTTP 返回 `FORBIDDEN`），Manager / Scheduler 与客户端两侧都有可配置限流，`dfctl` 补上了本地任务管理这块空白。
- **配置复杂度显著下降**：`proxyAllRegistries: true` + 从 `ns` 查询参数推断上游 registry，意味着不再需要为每个 registry 单独维护 `hosts.toml` 与自定义 header。
- **安全相关修复值得关注**：跨源重定向剥离 `Authorization` 与 `Cookie`，是对凭证外泄风险的直接修补；相对 307 重定向的处理也一并修正。
- **升级前先看数据层**：Redis Lua 参数顺序与 PostgreSQL SERIAL 序列两个 bug 都会造成「状态错误」而非直接崩溃，升级时应留意存量集群的 key 过期与主键冲突。
- 一句话：v2.5.0 的主线是「让 P2P 分发能被 AI 工作负载直接用上，并且让运维不再需要为它写一堆例外配置」。
