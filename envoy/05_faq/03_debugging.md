# FAQ - Debugging

本文档涵盖 Envoy 调试过程中的常见问题，包括内部响应生成、HTTP/2 重置、路由匹配失败、413 错误以及 X-Forwarded-Proto 与 :scheme 头的区别。理解这些机制能够帮助你快速定位和解决生产环境中的问题。

## 为什么 Envoy 发送内部响应

Envoy 在多种情况下会生成本地（内部）响应，例如编解码器验证失败、路由匹配错误等。有两种主要的调试方法：

### Trace 日志

使用 `-l trace` 运行 Envoy 可以获取详细的每流（per-stream）和每连接（per-connection）事件数据。每当生成内部响应时，Envoy 会在 debug 级别记录日志：`"Sending local reply with details [unique reason]"`。需要注意的是，trace 日志会显著降低性能，不适合在高负载生产环境中长期开启。

### 访问日志变量

如果无法使用 trace 日志，可以在访问日志格式中添加 `%RESPONSE_CODE_DETAILS%` 变量。这种方式可以在不重启 Envoy 或切换到 trace 模式的情况下，为每个生成的响应提供具体原因。完整的响应代码详情文档可以在 Envoy HTTP 连接管理器配置参考中找到。

**关键要点：** 每个响应详情字符串都映射到代码库中的单一位置，因此详情值可以直接定位触发条件——无论是编解码器检查、路由查找失败还是其他过滤器决策。

## 为什么 Envoy 发送 HTTP/2 重置

HTTP/2 重置行为主要由 **nghttp2** 驱动，这是 Envoy 的 HTTP/2 帧编解码器。nghttp2 严格执行 HTTP/2 规范，而许多真实世界的客户端并未完全遵守规范——这种不匹配会触发意外的流重置。

### 调试方法

**Trace 日志** 是最直接的途径。使用 `-l trace` 运行 Envoy 会暴露详细的 nghttp2 错误输出。在 `source/common/http/http2/codec_impl.cc` 中查找匹配 `"invalid http2: [nghttp2 error detail]"` 模式的条目——例如，格式错误的 `content-length` 头会在那里显示。

**HTTP/2 统计信息** 提供了补充信号。当流因头数量限制或洪水检测而被重置时，相关的 `http2` 计数器会递增，即使没有 trace 日志也能提供问题的量化视图。

### 主要限制

与内部响应路径不同，Envoy 对 nghttp2 为何选择重置特定流的可见性很有限。编解码器做出决策；Envoy 只能观察结果。

### 常见重置触发器

- 头超出配置限制
- 洪水检测激活
- 来自上游客户端或服务器的不合规 HTTP/2 头字段

## 为什么路由未找到

当 Envoy 记录 `"route_not_found"` 时，最常见的原因是 **host:port 匹配问题**。

### 问题描述

你的路由配置可能匹配 `www.host.com`，但如果客户端发送请求到 `www.host.com:443`，Envoy 不会匹配它——端口使其成为不同的字符串。

### 修复方法 1：显式域名列表

在虚拟主机域名中添加端口变体：

```yaml
domains:
  - "www.host.com"
  - "www.host.com:80"
  - "www.host.com:443"
```

### 修复方法 2：在 HCM 层面剥离端口

配置 `HttpConnectionManager` 在匹配前移除端口：

- `strip_any_host_port` — 无条件从 host 头中剥离端口
- `strip_matching_host_port` — 仅当端口与监听器的本地端口匹配时才剥离端口

### 调试方法

首先比较路由配置的域名规则与客户端实际发送的头。端口组件很容易被忽略，因为它在客户端通常是隐式的，但在线路头中是显式的。

## 为什么 Envoy 发送 413 响应

Envoy 对每个请求施加默认缓冲限制。大多数过滤器以流模式运行，传递数据或暂停等待外部事件（如身份验证检查）。

### 核心问题

某些过滤器——主要是 buffer 过滤器——需要将完整的请求或响应体加载到内存中。当请求体超过配置的缓冲限制时，Envoy 响应 413（请求实体过大）。

### 关键权衡

- 缓冲限制可以提高，但这样做会增加内存不足（OOM）的风险
- 这些限制的存在是为了在负载下保护 Envoy 的内存占用

### 解决方案

如果你看到 413 错误，说明需要完整体缓冲的过滤器达到了 Envoy 的默认缓冲上限。检查你的 buffer 过滤器配置，并在增加限制之前权衡内存影响。更多配置细节请参考 [flow control 文档](https://www.envoyproxy.io/docs/envoy/latest/faq/configuration/flow_control#faq-flow-control)。

## X-Forwarded-Proto 与 :scheme 的区别

这两个头服务于不同的目的，尽管它们通常携带相同的值。

### 何时出现差异

在大多数流量中，两个头是一致的——TLS 连接携带 `https://` 请求，明文携带 `http://`。但存在边缘情况：客户端可能通过 TLS 连接请求 `http://` 内容，或者内部网格可能以明文转发 `https://` 请求。

### Envoy 如何划分职责

- `:scheme` — 用于 **内容相关操作**，例如基于 URL 方案的缓存查找
- `X-Forwarded-Proto` — 用于 **加密相关操作**，例如剥离默认端口（TLS 为 443，明文为 80）

文档总结为："Envoy 将尝试在引用内容时使用 :scheme 头"，而 `X-Forwarded-Proto` 用于"执行与底层加密相关的操作"。

### 实际应用

`:scheme` 反映客户端 *请求* 的内容，而 `X-Forwarded-Proto` 反映实际使用的 *传输层*。需要知道"这是否是线路级 TLS？"的过滤器或路由配置应该检查 `X-Forwarded-Proto`。需要遵守原始 URL 方案的逻辑（例如缓存键、重定向）应该使用 `:scheme`。

## 调试最佳实践

1. **优先使用访问日志变量**：在生产环境中，使用 `%RESPONSE_CODE_DETAILS%` 比启用 trace 日志更安全、性能影响更小
2. **分层调试**：先从统计指标获取宏观视图，再通过日志深入细节
3. **注意端口匹配**：路由未找到问题中，host:port 匹配是最容易被忽略的细节
4. **理解编解码器限制**：HTTP/2 重置很多时候是 nghttp2 严格执行规范的结果，Envoy 本身的控制能力有限
5. **权衡内存与功能**：调整缓冲限制时，始终考虑 OOM 风险

## 设计决策背后的原因

- **严格的 HTTP/2 合规性**：nghttp2 的严格执行确保 Envoy 作为代理的正确性，即使这意味着拒绝某些不合规客户端
- **响应代码详情的单一映射**：每个详情字符串对应单一代码位置的设计使得问题定位变得确定性和可追溯
- **缓冲限制的默认值**：保守的默认值保护 Envoy 免受内存耗尽，反映了稳定性优先于便利性的设计理念
- **:scheme 与 X-Forwarded-Proto 的职责分离**：这种分离支持复杂的边缘情况，例如 TLS 终止代理场景

## 相关主题

- [HTTP 连接管理器配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man)
- [访问日志配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/access_log/usage)
- [Flow Control 配置](https://www.envoyproxy.io/docs/envoy/latest/faq/configuration/flow_control)
- [HTTP/2 协议选项](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/core/v3/protocol.proto#envoy-v3-api-msg-config-core-v3-http2protocoloptions)
- [路由配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/route_config)
- [响应代码详情](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/response_code_details)
