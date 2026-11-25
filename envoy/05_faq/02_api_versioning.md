# FAQ - API Versioning

本文汇总了 Envoy 官方文档中关于 API 版本管理的常见问题，涵盖 v3 API 的配置方式、版本化设计的原因、包命名规范，以及增量 xDS（Incremental xDS）的支持状态。理解这些内容有助于正确配置 Envoy、避免使用已废弃的 API，并合理规划 xDS 控制平面的演进路径。

---

## 如何配置 Envoy 使用 v3 API

**无需任何额外配置。** 所有 bootstrap 文件默认即为 v3 格式。Envoy 当前只支持 v3 API，早期的 v1 和 v2 API 已被完全移除，不再提供兼容层或迁移路径。

> **重要提示：** 如果你仍在使用基于 v2 API 的配置文件，必须将其迁移至 v3，否则 Envoy 无法正常启动。v1/v2 已不再有任何支持。

---

## 为什么 Envoy API 需要版本化

Envoy API（即 xDS API 家族）采用了一套基于 Protobuf 的语义版本管理方案，其设计参考了 Google Cloud API 设计指南。版本化的核心目的是：

- **向后兼容性保证**：在同一个主版本（major version）内，不允许破坏性变更（breaking changes），确保用户升级 Envoy 时已有配置不会失效。
- **技术债务管理**：通过主版本号的切换，可以清理旧版本中积累的设计缺陷和历史包袱。
- **生态系统稳定性**：为 gRPC、Envoy、控制平面（如 Istio、xDS-server）等广泛部署的组件提供稳定的合约。

### v3 作为最终稳定版本

Envoy 项目最初规划了定期进行主版本升级（v3 → v4 → ...）的演进路线。但随着 Envoy 及 gRPC 生态系统的大规模部署，版本升级的代价已变得极高，因此该计划已被放弃。

**v3 被视为永久性的最终主版本（permanent final major version）。**

这意味着：
- 后续不会再有 v4、v5 等主版本。
- 废弃（deprecation）机制仍会继续使用，用于提示更好的配置方式已存在，但 **被废弃的字段永远不会从 proto 定义中删除，Envoy 也不会移除对废弃字段的实现支持**。
- 各个客户端实现（如 Istio）可能会对废弃字段发出警告，甚至停止支持，但 Envoy Proxy 本身承诺永不移除。

---

## 包命名规范（Package Naming）

Envoy API 由一系列独立版本化的 Protobuf 包组成。主版本号直接嵌入到包名和目录路径中。

### 命名格式

```
envoy.<category>.<service>.<vN>
```

示例：
- `envoy.service.trace.v3` — 追踪服务（Tracing），v3 版本
- `envoy.config.cluster.v3` — Cluster 配置，v3 版本
- `envoy.extensions.filters.http.router.v3` — HTTP Router 过滤器，v3 版本

对应的目录路径示例：
```
api/envoy/service/trace/v3/
api/envoy/config/cluster/v3/
```

### 重要规则

- **子包（subpackage）不允许存在**。例如 `envoy.service.trace.v3.somethingelse` 这样的命名是明确禁止的。
- 当工程师说"v3 API"时，他们指的是根配置资源（Bootstrap、Cluster 等）所在的版本号。完整 API 在技术上是一个由不同版本包组成的有向无环图（DAG），可能同时跨越 `vN` 和 `v(N-1)` 的包。

### vNalpha 版本

对于尚未稳定的新功能，可以使用 `vNalpha` 后缀（如 `v3alpha`）。在 alpha 版本中允许任意破坏性变更。正式的新 API 特性应直接添加到稳定的 `v3` 版本中，而非 alpha，理由如下：

1. 用户可以在稳定版本上立即使用新功能。
2. `vNalpha` 可以从 `vN` 机械生成，无需并行维护两套代码。
3. 鼓励用户留在当前稳定版本，而不是追踪 alpha。

---

## 向后兼容性规则（Backwards Compatibility）

在同一主版本内，以下变更均属于**破坏性变更**，被明确禁止：

| 禁止的变更类型 | 影响范围 |
|---|---|
| 字段重新编号（field renumbering）或类型更改 | Wire 格式兼容性（标准 Proto 规则） |
| 字段或命名空间重命名 | 破坏 YAML/JSON 加载、gRPC endpoint URL、`Any` type URL 匹配，以及依赖代码 |
| 将单例字段升级为 `repeated` | JSON wire 格式不兼容 |
| 将字段包装进 `oneof` | 破坏生成的语言绑定（如 Go stubs） |
| 提高 `protoc-gen-validate` 注解的严格性 | 已通过校验的配置可能变为非法 |

### 例外情况

以下场景允许破坏性变更：

- **14 天窗口期**：新字段或消息在引入后 14 天内、且尚未进入任何发行版，可进行破坏性修改。
- **vNalpha 版本**：alpha 版本中允许任意破坏性变更。
- **work_in_progress 注解**：被标记为 `work_in_progress` 的 Proto 定义不受此约束。

> **注意：** `google.protobuf.UInt32Value` 等 wrapped type 的默认值变更不受本政策约束。

---

## 新 API 特性的添加方式

新的包、消息（message）、枚举（enum）、字段（field）以及枚举值（enum value）可以安全添加，同时保持向后兼容性。

**最佳实践：** 新特性应直接添加到当前稳定的主版本（v3）中，而非 alpha 版本。

---

## 客户端特性（Client Features）

不同的 xDS 客户端支持的字段集合可能不同。Protobuf 的默认语义是：**客户端静默忽略它不认识的字段**，这可以作为"客户端不支持该字段"的信号。

### 双写（dual-write）策略

当一个字段有废弃版本和新版本时，可以同时设置两个字段，以便同时支持新旧客户端。示例场景：某字段从旧格式迁移到新格式，同时写入两个字段可兼容不同版本的客户端。

### 客户端特性注册表

但静默忽略并不总是安全的，存在以下反例：

- **路由匹配合取条件（route matcher conjunct condition）**：如果客户端忽略了某个条件字段，可能导致路由策略被绕过，产生安全漏洞。
- **特定响应格式依赖**：某些客户端期望特定的响应格式（如 `Struct`-in-`Any` 编码的 JSON），如果忽略该字段，会导致配置解析失败。

对于这类无法安全忽略的字段，Envoy 维护了一个正式的 **[Client Features 注册表](https://www.envoyproxy.io/docs/envoy/latest/api/client_features)**，客户端可通过该注册表声明自身的能力集合。

---

## 增量 xDS 支持（Incremental xDS）

增量 xDS 协议旨在通过两种机制提升 xDS 更新的效率和可扩展性：

### Delta xDS（增量推送）

传统的 xDS 协议每次推送"全量世界状态"（full state of the world），即便只有少量资源发生变化，也需要传输整个资源集合。Delta xDS 改为只传输**发生变化的资源差量（delta）**，显著降低网络开销和处理延迟。

**当前支持状态：**
- 所有 xDS 协议（包括 ADS — Aggregated Discovery Service）均已完整支持 Delta xDS。

### On-demand xDS（按需加载）

On-demand xDS 允许资源按需懒加载（lazy load）：只有当某个请求实际需要某资源时，才触发该资源的加载，而非在启动时推送所有资源。

**当前支持状态：**
- On-demand xDS 支持非常有限，目前**仅适用于 VHDS（Virtual Host Discovery Service）**。

### 选择建议

| 需求 | 推荐方案 |
|---|---|
| 需要增量更新，减少全量推送开销 | **Delta xDS**（广泛可用） |
| 需要按需懒加载资源 | **On-demand xDS via VHDS**（仅限虚拟主机场景） |

> **注意：** On-demand xDS 尚不是通用特性，不适用于 CDS、EDS、RDS 等其他 xDS 子协议。如需通用增量更新，Delta xDS 是目前的最佳选择。

---

## 关键概念速查

| 术语 | 含义 |
|---|---|
| `xDS` | 通用发现服务协议族（CDS/EDS/LDS/RDS/ADS 等） |
| `ADS` | Aggregated Discovery Service，聚合发现服务 |
| `VHDS` | Virtual Host Discovery Service，虚拟主机发现服务 |
| `Delta xDS` | 只传输资源差量的增量 xDS 协议 |
| `On-demand xDS` | 按需懒加载资源的 xDS 模式 |
| `vNalpha` | 不稳定的 alpha 版本包，允许任意破坏性变更 |
| `work_in_progress` | Proto 注解，标记尚未稳定的定义 |
| `Bootstrap` | Envoy 启动配置的根资源类型 |
| `protoc-gen-validate` | Protobuf 字段校验注解生成工具 |

---

## 最佳实践总结

1. **始终使用 v3 API**：v1/v2 已完全移除，无兼容层。
2. **不要依赖字段删除**：废弃字段永远不会从 Envoy 中删除，但应避免使用废弃字段以保持配置清晰。
3. **新功能直接添加到 v3**：不要等 alpha，直接在稳定版本中添加特性。
4. **使用 Delta xDS 优化性能**：对于大规模集群，使用 Delta xDS 替代全量推送可显著提升效率。
5. **注意客户端特性差异**：当配置字段无法被安全忽略时，查阅 Client Features 注册表，确保客户端声明了所需能力。
6. **包命名遵守规范**：不要创建 vN 版本的子包，新功能扩展应通过添加消息/字段而非新建子包实现。

---

## 相关主题

- [Envoy API 版本管理指南（GitHub）](https://github.com/envoyproxy/envoy/blob/main/api/API_VERSIONING.md)
- [Envoy Client Features 注册表](https://www.envoyproxy.io/docs/envoy/latest/api/client_features)
- [xDS REST 和 gRPC 协议](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol)
- [ADS（Aggregated Discovery Service）](https://www.envoyproxy.io/docs/envoy/latest/configuration/overview/xds_api)
- [VHDS（Virtual Host Discovery Service）配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/vhds)
- [Bootstrap 配置参考](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/bootstrap/v3/bootstrap.proto)
- [Envoy FAQ 总览](https://www.envoyproxy.io/docs/envoy/latest/faq/overview)
