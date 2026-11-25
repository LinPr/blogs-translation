# Listener Filters

Listener Filters 是 Envoy 在新连接建立时、网络过滤器链处理之前运行的特殊过滤器。它们在连接接受时检查或操作连接元数据，能够进行协议检测、源/目标地址重写、连接级速率限制等操作，而无需触及网络过滤器中的数据平面逻辑。Listener Filters 的关键特性是它们可以在不终止 TLS 的情况下窥探协议信息（如 SNI、ALPN），或者在连接真正进入处理流程之前就做出路由决策。

## 核心概念与工作机制

Listener Filters 在 Envoy 的处理流程中处于非常早期的位置：

1. **执行时机**：在新连接被 accept 后立即运行，位于网络过滤器链之前
2. **非侵入式检测**：多个 Listener Filters（如 TLS Inspector、HTTP Inspector）采用"窥探"模式，读取初始字节但不消费数据，连接随后会正常传递给下游过滤器
3. **元数据填充**：Listener Filters 提取的信息（如 SNI、ALPN、原始目标地址）会填充到动态元数据和过滤器状态中，供后续的 FilterChainMatch、网络过滤器和 HTTP 过滤器使用
4. **独立性**：每个 filter chain 可以有独立的 Listener Filters 配置，允许对不同流量采用不同的检测策略

## TLS Inspector

TLS Inspector 用于检测入站连接是否使用 TLS，并在检测到 TLS 时从 ClientHello 中提取 SNI（Server Name Indication）和 ALPN（Application-Layer Protocol Negotiation）信息。

### 工作原理

读取连接的初始字节以检查 ClientHello。提取的 SNI 和 ALPN 数据可以通过 `FilterChainMatch` 的 `server_names` 和 `application_protocols` 字段驱动路由决策。它作为 listener filter 运行——在任何网络过滤器处理连接之前。

### 配置示例

```yaml
listener_filters:
  - name: tls_inspector
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.listener.tls_inspector.v3.TlsInspector
```

### 统计指标

所有指标根路径为 `tls_inspector`：

| 指标 | 类型 | 说明 |
|---|---|---|
| `tls_found` / `tls_not_found` | Counter | 是否检测到 TLS |
| `alpn_found` / `alpn_not_found` | Counter | ALPN 协商结果 |
| `sni_found` / `sni_not_found` | Counter | ClientHello 中是否存在 SNI |
| `client_hello_too_large` | Counter | ClientHello 超过限制 |
| `bytes_processed` | Histogram | 做出决策前检查的字节数；超大 hello 限制为 64KiB；如果连接在足够数据到达前终止则不记录 |

### 动态元数据

检测失败时，过滤器会在 `envoy.filters.listener.tls_inspector` 命名空间下写入元数据，说明失败原因——例如 ClientHello 过大或根本未检测到 TLS。

### 最佳实践

- ClientHello 大小的 64KiB 上限是硬限制；超过此限制的连接会递增 `client_hello_too_large` 计数器且无法成功完成 TLS 检查
- 将其放置在任何需要 SNI/ALPN 感知能力的网络过滤器之前
- 可用于在同一端口上同时服务 TLS 和明文流量，通过 `tls_found`/`tls_not_found` 结果分支

## HTTP Inspector

HTTP Inspector 检测入站流量是否为 HTTP，如果是，则识别具体版本（HTTP/1.0、HTTP/1.1 或 HTTP/2）。这使得可以根据检测到的应用协议路由到不同的 `FilterChain` 配置。

### 工作原理

作为 listener filter 运行——在网络过滤器处理流量之前检查原始字节。检测到的协议会填充 `FilterChainMatch` 中的 `application_protocols`，允许进行协议感知的链选择，无需 TLS/ALPN。

### 配置示例

```yaml
listener_filters:
  - name: "envoy.filters.listener.http_inspector"
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.listener.http_inspector.v3.HttpInspector
```

该过滤器没有额外的配置字段——仅需类型声明即可。

### 统计指标

所有指标为 counter，根路径为 `http_inspector`：

| 指标 | 说明 |
|------|-------------|
| `read_error` | 检查期间的原始读取失败 |
| `http10_found` | HTTP/1.0 检测次数 |
| `http11_found` | HTTP/1.1 检测次数 |
| `http2_found` | HTTP/2 检测次数 |
| `http_not_found` | 未识别为 HTTP 的流量 |

### 使用建议

- 与 `FilterChainMatch.application_protocols` 配合使用，将 HTTP/1.x 和 HTTP/2 流量路由到单独的 filter chains
- 常与 TLS Inspector 结合使用，在同一端口上处理 TLS（基于 ALPN 的检测）和明文（基于 HTTP Inspector 的检测）流量
- 作为 listener filter，每个连接只运行一次，在任何网络过滤器处理之前——协议嗅探的开销最小

## Original Destination

Original Destination 过滤器恢复被重定向连接的原始目标地址，使下游处理看到的是重定向前的目标而不是 listener 绑定的地址。相应的 [original destination cluster](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/service_discovery#arch-overview-service-discovery-types-original-destination) 可以将流量转发到该恢复的地址。

### 平台支持

**Linux**

从通过 iptables `REDIRECT` 或 `TPROXY` 目标重定向的连接中读取 `SO_ORIGINAL_DST`。对于 TPROXY，listener 的 `transparent` 选项也必须设置。

**Windows**

也读取 `SO_ORIGINAL_DST`，但重定向来自容器端点上的 HNS 策略。要求：
- listener 上必须设置 `traffic_direction`
- 入站和出站流量需要单独的 listener

支持的重定向数据包类型：
- TCP/IPv4
- UDP
- Raw UDPv4（不带 header-include 选项）
- Raw ICMP

> 注意：截至文档编写时（2021 年 2 月），Windows 支持仅在 Insider Program 中；完整支持计划在即将发布的 Windows Server 版本中提供。

### Internal Listeners

对于通过 Envoy 内部 listener 的用户空间套接字，过滤器读取动态元数据和过滤器状态对象，而不是系统套接字选项。

- 动态元数据键：`envoy.filters.listener.original_dst`，字段 `local`——期望包含 `IP:port` 的字符串
- 过滤器状态对象：
  - `envoy.filters.listener.original_dst.local_ip` —— 目标地址
  - `envoy.filters.listener.original_dst.source_ip` —— 源地址

动态元数据优先；过滤器状态作为回退被查询。内部上游传输应用于将元数据从端点主机传递到用户空间套接字上的套接字/过滤器状态。

### 配置示例

```yaml
listener_filters:
  - name: envoy.filters.listener.original_dst
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.listener.original_dst.v3.OriginalDst
```

### 使用场景

这个过滤器对于透明代理部署至关重要，在这种部署中 Envoy 在客户端不知情的情况下拦截流量。它确保即使流量被重定向，Envoy 仍然知道客户端原本想要访问的真实目标。

## Original Source

Original Source 过滤器在 Envoy 连接上游时，将下游客户端的远程 IP 地址复制为源 IP。客户端以 `10.1.2.3` 访问 Envoy 时，Envoy 会使用相同的 IP 作为其上游源。

### 约束与警告

- Windows 上不支持
- Linux 上需要 `CAP_NET_ADMIN` 权限
- 同时支持 IPv4 和 IPv6；上游必须支持正在使用的版本

### 与 Proxy Protocol 的交互

如果下游地址在到达 Envoy 之前已被转换或代理，仅凭此过滤器无法确定真实来源。将其与 Proxy Protocol listener filter 配对以恢复原始远程地址。

### 额外的网络设置（Linux/sidecar）

来自上游的返回流量通常会直接路由回真实客户端，绕过 Envoy。必须使用基于 **mark** 值的 iptables + 路由规则将该流量强制返回 Envoy。

`mark` 字段（无符号整数）标记来自此 listener 的所有上游数据包。值 `0` 禁用标记。

mark 值为 `123`、接口为 `eth0` 的命令：

```bash
iptables  -t mangle -I PREROUTING -m mark     --mark 123 -j CONNMARK --save-mark
iptables  -t mangle -I OUTPUT     -m connmark --mark 123 -j CONNMARK --restore-mark
ip6tables -t mangle -I PREROUTING -m mark     --mark 123 -j CONNMARK --save-mark
ip6tables -t mangle -I OUTPUT     -m connmark --mark 123 -j CONNMARK --restore-mark
ip rule add fwmark 123 lookup 100
ip route add local 0.0.0.0/0 dev lo table 100
ip -6 rule add fwmark 123 lookup 100
ip -6 route add local ::/0 dev lo table 100
echo 1 > /proc/sys/net/ipv4/conf/eth0/route_localnet
```

### 配置示例

监听端口 8888，使用 Proxy Protocol 解析真实下游地址，用 `123` 标记上游数据包：

```yaml
listeners:
- address:
    socket_address:
      address: 0.0.0.0
      port_value: 8888
  listener_filters:
    - name: envoy.filters.listener.proxy_protocol
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.listener.proxy_protocol.v3.ProxyProtocol
    - name: envoy.filters.listener.original_src
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.listener.original_src.v3.OriginalSrc
        mark: 123
```

### 关键配置字段

| 字段 | 类型 | 目的 |
|-------|------|---------|
| `mark` | uint32 | 应用于上游数据包的 Netfilter 标记；`0` 禁用标记 |

## Proxy Protocol

Proxy Protocol 过滤器添加对 HAProxy Proxy Protocol 的支持，从通过中间代理的连接中提取原始客户端 IP 和 PORT，这些中间代理会在连接字符串前添加此元数据。

### 工作原理

- 假设下游连接来自包含原始坐标的代理
- 提取并使用这些作为远程地址
- 自动检测每个连接的版本 1 或版本 2
- 支持 v2 中的可选 TLV（Type-Length-Value）扩展

### 配置要点

**基本设置：**

```yaml
listener_filters:
  - name: envoy.filters.listener.proxy_protocol
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.listener.proxy_protocol.v3.ProxyProtocol
```

**TLV 存储选项** (`tlv_location`)：

1. **DYNAMIC_METADATA**（默认）- 存储在 `envoy.filters.listener.proxy_protocol` 命名空间下
2. **FILTER_STATE** - 作为单个映射存储在 `envoy.network.proxy_protocol.tlv` 键下

**带 Filter State 的 TLV：**

```yaml
listener_filters:
  - name: envoy.filters.listener.proxy_protocol
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.listener.proxy_protocol.v3.ProxyProtocol
      tlv_location: FILTER_STATE
      rules:
        - tlv_type: 0xEA
          on_tlv_present:
            key: "aws_vpce_id"
```

**TLV 值编码：**

- 默认：UTF-8 清理（无效序列 → `!`）
- 可选：通过 `value_string_encoding: BASE64` 对二进制值进行 BASE64 编码

**RBAC 匹配示例：**

```yaml
matcher:
  matcher_tree:
    input:
      name: filter_state
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.matching.common_inputs.network.v3.FilterStateInput
        key: "envoy.network.proxy_protocol.tlv"
        field: "aws_vpce_id"
    exact_match_map:
      map:
        "vpce-12345678":
          action:
            name: allow
```

### 统计指标

**常规** (`proxy_proto.[<stat_prefix>.]`)：
- `not_found_disallowed` - 拒绝缺少头部的连接
- `not_found_allowed` - 允许缺少头部的连接（配置时）

**按版本** (`proxy_proto.[<stat_prefix>.]versions.<v1|v2>`)：
- `found` - 解析的有效头部
- `disallowed` - 因版本限制而拒绝
- `error` - 格式错误的头部

**传统** (无 stat_prefix)：
- `downstream_cx_proxy_proto_error` - 总协议错误数

### 重要注意事项

⚠️ **默认情况下必须存在协议** - 没有头部的连接会被拒绝，除非启用 `allow_requests_without_proxy_protocol`（非标准）

⚠️ **协议错误关闭连接** - 格式错误的头部或不支持的地址族（例如 AF_UNIX）会触发立即关闭

## Local Rate Limit

Local Rate Limit 过滤器在 listener 级别对入站连接应用令牌桶速率限制。每个新套接字连接消耗一个令牌；当没有令牌剩余时，连接立即关闭，防止被下游过滤器进一步处理。

### 工作原理

- 使用跨所有工作线程共享的令牌桶算法（进程级限制）
- 每个 filter chain 实例维护独立的速率限制
- 无可用令牌 → 立即关闭套接字，不执行进一步的 filter chain 处理
- Type URL: `type.googleapis.com/envoy.extensions.filters.listener.local_ratelimit.v3.LocalRateLimit`

### 配置

关键配置元素：
- **token_bucket**：定义速率限制参数
- **stat_prefix**：用于统计命名
- **runtime_enabled**：可选的运行时功能标志

### 统计指标

根路径为 `listener_local_ratelimit.<stat_prefix>.`：
- **rate_limited** (Counter)：因速率限制而关闭的总连接数

### 运行时控制

可以通过 `enabled` 运行时配置字段动态启用/禁用。

### 重要说明

- **进程级共享**："令牌桶在所有 worker 之间共享，因此速率限制应用于每个 Envoy 进程"
- **每个过滤器独立**："每个过滤器和 filter chain 都有独立的速率限制"
- 网络层全局速率限制可通过单独的全局速率限制网络过滤器实现

## 设计模式与最佳实践

### 执行顺序

Listener Filters 在网络过滤器之前运行，使它们成为协议嗅探和连接元数据提取的正确位置。

### 非终止性

多个过滤器（TLS Inspector、HTTP Inspector）是**非终止的**——它们窥探字节并将连接传递下去，不消耗或修改数据流。

### OS 级配置需求

某些过滤器（如 Original Source）需要 **OS 级配置**（iptables、路由表）才能正常工作；仅 Envoy 配置是不够的。务必仔细遵循文档中的系统设置步骤。

### 动态元数据传播

Listener Filters 填充的动态元数据（TLS Inspector、Proxy Protocol）可被后续的网络/HTTP 过滤器和路由匹配使用，提供了一种在处理流程早期注入上下文信息的强大机制。

### 独立速率限制

Local Rate Limit 过滤器在每个 filter chain 上独立工作，允许对不同类型的流量应用不同的连接速率策略。

## 相关主题

- **FilterChainMatch**：利用 Listener Filters 提取的元数据（SNI、ALPN、application_protocols）进行路由决策
- **Network Filters**：Listener Filters 之后的处理阶段，处理连接的实际数据流
- **Original Destination Cluster**：与 Original Destination Listener Filter 配合使用的集群类型
- **Global Rate Limit Filter**：网络层的全局速率限制，与 Local Rate Limit 的进程级限制互补
- **Transparent Proxy 部署**：需要 Original Destination 和 Original Source 过滤器的典型场景
- **TLS 配置**：TLS Inspector 提取的信息如何驱动 TLS 上下文选择和 SNI 路由