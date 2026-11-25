# Architecture Overview

Envoy 是一个高性能的 L4/L7 代理，采用单进程多线程架构，专为现代微服务和服务网格场景设计。其核心设计理念是将网络透明化——应用程序无需感知底层代理的存在。本文档系统梳理 Envoy 的核心架构概念、线程模型、监听器机制、HTTP 处理流程、上游集群管理以及可观测性体系，帮助读者理解 Envoy 的设计思路与内部工作机制。

---

## 核心术语（Terminology）

Envoy 文档中使用了一套特定术语，理解这些术语是读懂架构的前提。

| 术语 | 含义 |
|------|------|
| **Host** | 能够进行网络通信的逻辑网络应用。多个 Host 可以共享同一物理机，只要每个 Host 拥有独立可寻址的网络标识即可。 |
| **Downstream** | 连接到 Envoy 并发送请求、接收响应的 Host，即客户端侧。 |
| **Upstream** | 接收来自 Envoy 连接和请求并返回响应的 Host，即后端服务侧。 |
| **Listener** | 一个具名的网络位置（如端口号、Unix Domain Socket 等），Downstream 客户端连接到此处。一个 Envoy 进程可以同时暴露多个 Listener。 |
| **Cluster** | 一组逻辑上相似的 Upstream Host 的集合。成员关系通过服务发现确定，请求路由遵循负载均衡策略，健康状态通过主动健康检查验证。 |
| **Mesh** | 一组协调工作的 Host，提供一致的网络拓扑。Envoy Mesh 特指由多个 Envoy 代理构成的消息传递底层基础设施，用于连接分布式系统中的多种服务和应用平台。 |
| **Runtime configuration** | 与 Envoy 并行运行的带外（out-of-band）实时配置系统。允许在不重启代理、不修改主配置的情况下动态变更配置参数。 |

> **注意**：Envoy 官方承认其中一些定义在业界存在争议，但在其文档和代码库中保持一致使用。

---

## 整体架构：单进程多线程（Single Process, Multiple Threads）

Envoy 的核心架构选择是**单进程多线程**模型，专为高并发、非阻塞 I/O 设计。这一设计使 Envoy 避免了多进程模型中的 IPC 开销，同时利用多核 CPU 实现水平扩展。

### 三类核心线程

| 线程类型 | 职责 |
|----------|------|
| **Main Thread** | 处理 xDS 配置更新、统计数据刷新、Admin 管理接口；不在请求热路径（hot path）上 |
| **Worker Threads** | 由 `--concurrency` 参数控制数量；负责所有监听、过滤和流量转发操作 |
| **File Flusher Thread** | 专用于写入 Access Log，避免阻塞其他工作线程 |

**最佳实践**：Worker Thread 数量应设置为硬件线程数（逻辑 CPU 核心数），以充分利用 CPU 资源。

### 连接绑定机制

每个被接受（accepted）的连接在其整个生命周期内都绑定到同一个 Worker Thread。这一设计的好处是：
- 请求热路径完全并行化，几乎无需加锁
- 避免了连接级别的上下文切换开销

默认情况下，各 Worker 独立接受连接，依赖内核进行负载均衡。对于长连接较少的工作负载（如 HTTP/2、gRPC Service Mesh），可以对每个 Listener 配置显式的连接均衡（explicit connection balancing）。

> **注意（Windows 平台）**：由于 Windows 内核异步 I/O 模型的限制，Envoy 在 Windows 上会自动强制启用连接均衡。

### 事件循环：Dispatcher

每个线程通过 `Event::Dispatcher` 运行一个事件循环，底层封装了 `libevent`，负责管理文件描述符、定时器和信号。Dispatcher 支持三种运行模式：

| 模式 | 说明 |
|------|------|
| `Block` | 持续运行直到没有待处理事件 |
| `NonBlock` | 执行当前就绪事件后立即退出 |
| `RunUntilExit` | 长期运行线程的标准模式，仅在调用 `dispatcher.exit()` 时退出 |

### 线程本地存储（Thread Local Storage, TLS）

为了避免锁竞争，Envoy 的各组件（如 Cluster Manager）使用 TLS 机制，让每个线程持有共享数据的独立副本：

- Main Thread 分配一个 TLS slot，并向所有 Worker 推送更新闭包（update closure）
- Worker Thread 的读操作是 O(1) 的 vector 查找，**数据路径上完全无锁**
- 这是 Envoy 实现极高吞吐量的关键机制之一

### io_uring 集成

每个 Worker 维护独立的 `io_uring` 实例，Worker 之间无竞争。完成事件（completion events）通过 `eventfd` 通知 Dispatcher，使 io_uring 能与其他事件驱动机制透明共存。

### 扩展线程（Extension Threads）

部分扩展需要独立线程处理阻塞操作：

| 扩展 | 用途 |
|------|------|
| `AsyncFileManagerThreadPool` | 阻塞式文件 I/O |
| `CacheEvictionThread` | 后台缓存大小管理 |
| `GeoipProvider` | 文件变更时重新加载数据库 |
| `GetAddrInfoDnsResolver` | 通过 `getaddrinfo` 进行阻塞式 DNS 查询 |

---

## 监听器（Listeners）

Envoy 支持在单个进程中配置任意数量的 Listener，但**推荐每台机器部署一个 Envoy 实例**，以简化运维并统一统计数据。

### TCP Listener

**Filter Chain 机制**是 TCP Listener 的核心：

- 每个 Listener 拥有独立配置的 `filter_chains`
- 通过 `filter_chain_match` 条件选择匹配的 Filter Chain
- 每个 Filter Chain 包含一个或多个 L3/L4 网络过滤器

新连接到达时的处理流程：
1. 选择匹配的 Filter Chain
2. 实例化连接级别的过滤器栈（filter stack）
3. 过滤器栈开始处理后续事件

常见代理任务包括：速率限制、TLS 客户端认证、HTTP 连接管理、MongoDB 嗅探、原始 TCP 代理等。

**Listener Filters**（监听器过滤器）在网络级过滤器之前运行，用于操作连接元数据，影响后续过滤器或 Cluster 的处理方式。

**动态配置**：Listener 可通过 Listener Discovery Service（LDS）在运行时动态获取。

### UDP Listener

UDP Listener 与 TCP 有以下关键行为差异：

- UDP Listener Filter 每个 Worker **实例化一次**，对该 Worker 来说是全局的
- 每个 Filter 处理该 Worker 在其端口上接收到的**所有** UDP 数据报
- Listener 使用 `SO_REUSEPORT` 内核选项，内核会将同一 UDP 4-tuple 始终哈希到同一个 Worker，从而支持面向会话（session-oriented）的过滤器行为

---

## HTTP 连接管理（HTTP Connection Management）

Envoy 内置了一个名为 **HTTP connection manager** 的网络过滤器，负责将原始字节转换为 HTTP 级别的消息和事件，并处理跨切面关注点（cross-cutting concerns）。

### 核心功能

- Access Logging（访问日志）
- 分布式追踪（Distributed Tracing）
- Header 操作（增删改）
- 路由表管理（Route Table Management）
- 统计指标生成

### 协议支持与内部抽象

Envoy 原生支持 HTTP/1.1、HTTP/2、HTTP/3 和 WebSocket。**设计亮点**：Envoy 内部围绕 HTTP/2 多路复用设计——无论下游使用何种协议，所有流（stream）都通过 Codec API 被规范化为 HTTP/2 类似的抽象。这意味着大多数代码路径是**协议无关的（protocol-agnostic）**，极大简化了实现复杂度。

### HTTP 生命周期

代理从 Downstream Codec 成功解码请求 Header 时开始。流的销毁取决于上游协议和半关闭（half-close）配置：

| 场景 | 行为 |
|------|------|
| HTTP/2 或 HTTP/3（启用独立半关闭） | 请求和响应都到达 end-of-stream 且状态为 2xx 时销毁流 |
| HTTP/1 或禁用半关闭 | 响应完成时销毁流，即使请求尚未完成；此时未完成的请求会被 reset |

### 路由表（Route Table）

每个 HTTP connection manager filter 都关联一个路由表，可通过以下方式配置：
- **静态配置**：在 Envoy 配置文件中直接声明
- **动态配置**：通过 RDS（Route Discovery Service）API 动态获取

### 重试插件（Retry Plugins）

两类重试插件可修改默认的主机选择行为：

**Host Predicates**（主机断言，可组合多个，任一拒绝则拒绝）：

| 插件 | 功能 |
|------|------|
| `PreviousHostsPredicate` | 排除已尝试过的 Host |
| `OmitCanaryHostsPredicate` | 排除在 `envoy.lb` filter metadata 中标记 `canary: true` 的 Host |
| `OmitHostMetadataConfig` | 排除匹配指定 metadata key/value 的 Host |

**Priority Predicates**（优先级断言，仅可指定一个）：

| 插件 | 功能 |
|------|------|
| `PreviousPrioritiesConfig` | 将负载转移到未尝试过的优先级，通过 `update_frequency` 控制重算节奏 |

主机选择重试持续进行，直到断言接受某个主机或达到 `host_selection_retry_max_attempts` 上限。

### 内部重定向（Internal Redirects）

Envoy 可以内部处理 3xx 响应——拦截重定向、合成新的上游请求，并将最终响应返回给原始客户端。关键行为：

- 默认支持 `302`，可配置为 `301/302/303/307/308` 的任意组合
- HTTP `303` 若原始方法不是 `GET` 或 `HEAD`，则触发无请求体的 `GET`
- 跨 scheme 重定向（HTTP→HTTPS）默认被阻止，需设置 `allow_cross_scheme_redirect: true`
- 重定向链长度由 `max_internal_redirects` 限制
- 重定向时 Envoy 设置 `x-envoy-original-url` Header，并从 `Location` Header 重写 `Authority`/`Host`、`Scheme` 和 `Path`

> **重要警告**：HCM 级别的 Header 清理（sanitization）在整个重定向链中**只执行一次**；路由级别的 Header 修改会在每一跳时应用。

---

## 上游集群管理（Upstream Cluster Manager）

Cluster Manager 负责管理 Envoy 中的所有上游 Cluster，将网络和 HTTP 层面的关注点从过滤器栈中抽象出来。

### 核心职责

- 跟踪 Host 的可用性和健康状态
- 做出负载均衡决策
- 通过 TLS 在 Worker 线程本地存储上游连接数据（单线程模型）
- 管理上游连接类型（TCP/IP 或 Unix Domain Socket）
- 协议协商

### Cluster 配置方式

**静态配置**：在启动时直接在 Envoy 配置中声明。

**动态配置（CDS）**：通过 Cluster Discovery Service API 动态获取，支持集中式配置管理，减少重启需求。

### Cluster 预热（Cluster Warming）

在 Cluster 变为活跃状态之前，必须完成预热序列：

1. 初始服务发现加载（DNS 解析、EDS 更新等）
2. 初始健康检查（如果配置了主动健康检查，向每个发现的 Host 发送一次请求以建立基线健康状态）

| 场景 | 行为 |
|------|------|
| 新增 Cluster | 在预热完成前对 Envoy 其他部分不可见；引用该 Cluster 的路由返回 404 或 503 |
| 更新 Cluster | 旧 Cluster 继续服务流量；新 Cluster 预热完成后**原子切换** |

> **设计原因**：原子切换确保 Cluster 更新时不中断流量，这是 Envoy 支持零停机配置更新的基础。

### 相关子系统

Cluster Manager 管辖的子系统还包括（各有独立文档）：
- 服务发现（Service Discovery）：DNS、EDS 等
- 主动健康检查（Health Checking）
- 连接池（Connection Pooling）
- 负载均衡算法（Load Balancing Policies）
- 异常点检测（Outlier Detection）
- 熔断器（Circuit Breaking）
- 负载报告服务（Load Reporting Service, LRS）
- Aggregate / Composite / MCP 多集群模式

---

## 可观测性（Observability）

Envoy 内置了完整的可观测性体系，包含三个支柱：统计指标、访问日志和分布式追踪。

### 统计指标（Statistics）

统计指标按来源分为三类：

| 类别 | 说明 |
|------|------|
| **Downstream** | 入站连接/请求的指标（Listener、HTTP connection manager、TCP proxy） |
| **Upstream** | 出站连接/请求的指标（连接池、Router filter、TCP proxy） |
| **Server** | 实例健康指标，如运行时间、内存分配情况 |

三种数据类型：

| 类型 | 说明 | 示例 |
|------|------|------|
| **Counter** | 单调递增的无符号整数 | 总请求数 |
| **Gauge** | 可升可降的无符号整数 | 当前活跃请求数 |
| **Histogram** | 流式值，聚合为百分位摘要 | 上游延迟分布 |

**性能设计**：Counter 和 Gauge 批量处理后周期性刷新；Histogram 在接收时立即写入。

统计指标通过规范化字符串标识，动态部分被提取为 Tag。这可通过 Tag Specifier API 进行配置。自 v2 API 起，Envoy 支持可插拔的 sink 实现（如 StatsD、Prometheus），部分 sink 支持基于 Tag/Dimension 的发送。

**架构价值**：在典型代理场景中，Downstream 和 Upstream 统计数据同时存在，提供每跳（per-hop）的网络视图。在整个 Mesh 中聚合后，这些统计数据能提供端到端的健康可见性。

### 访问日志（Access Logging）

作为可观测性的独立支柱，访问日志记录每个请求/连接的详细信息，支持多种输出格式和 sink 类型（文件、gRPC 等），通过独立的 File Flusher Thread 写入，不阻塞请求处理。

### 分布式追踪（Distributed Tracing）

作为第三个可观测性支柱，Envoy 支持接入主流追踪系统（如 Zipkin、Jaeger、OpenTelemetry 等），自动传播追踪上下文，提供跨服务的请求链路可见性。

---

## 线程开发模式与安全实践（Development Patterns）

### 线程创建

**始终**使用 `Thread::ThreadFactory`（来自 `FactoryContext`），**永不**直接使用 `std::thread`。这确保了：
- 正确的线程追踪
- 信号处理
- 崩溃转储（crash dump）可见性

### 跨线程调度

| 场景 | 方法 |
|------|------|
| Main Thread → 所有 Worker | `ThreadLocal::Instance::runOnAllThreads` |
| 任意线程 → 任意线程 | `Event::Dispatcher::post()`（线程安全的队列化调度） |

### 监控与故障排查

| 工具 | 说明 |
|------|------|
| **Watchdog** | 独立监控线程，通过周期性时间戳检查监控所有线程；未响应触发 "Miss" 或 "MegaMiss" 事件，可能终止进程以生成 core dump（默认阈值：200ms） |
| **Debug assertions** | `ASSERT_IS_MAIN_OR_TEST_THREAD()` 及 Worker 线程等价宏，在 debug 构建中捕获线程违规 |
| **Mutex tracing** | 通过 `--enable-mutex-tracing` 启用；通过 Admin 接口暴露锁竞争热点（持锁/等锁时间） |

---

## xDS 动态配置体系

Envoy 的核心优势之一是支持全动态配置，无需重启即可更新所有配置。xDS（x Discovery Service）是一套统一的 gRPC/REST API 协议族：

| API | 全称 | 用途 |
|-----|------|------|
| LDS | Listener Discovery Service | 动态获取 Listener 配置 |
| RDS | Route Discovery Service | 动态获取路由表 |
| CDS | Cluster Discovery Service | 动态获取 Cluster 配置 |
| EDS | Endpoint Discovery Service | 动态获取 Cluster 端点列表 |
| SDS | Secret Discovery Service | 动态获取 TLS 证书/密钥 |

**设计理念**：通过将配置管理从 Envoy 进程本身分离出去，控制平面（如 Istio）可以集中管理大量 Envoy 实例的配置，实现真正的动态服务网格。

---

## 其他协议支持

Envoy 对以下协议提供一级（first-class）支持，内置专用过滤器：

- **gRPC**：作为 HTTP/2 的超集原生支持，提供 gRPC 统计、追踪、转码等能力
- **MongoDB**：流量嗅探、统计采集
- **DynamoDB**：请求统计与错误分类
- **Redis**：命令级统计、健康检查、分片路由
- **PostgreSQL**：查询统计

---

## 相关主题

- [Envoy Listener 配置参考](https://www.envoyproxy.io/docs/envoy/latest/api-v3/listeners/listeners)
- [HTTP 连接管理器（HCM）配置](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_connection_management)
- [线程模型详解](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/intro/threading_model)
- [Cluster Manager 与服务发现](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/cluster_manager)
- [负载均衡策略](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancing)
- [健康检查](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/health_checking)
- [熔断器（Circuit Breaking）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking)
- [异常点检测（Outlier Detection）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/outlier)
- [可观测性：统计指标](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/statistics)
- [分布式追踪](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/tracing)
- [xDS API 概览](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration)
- [TLS 与安全架构](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/security/ssl)
- [热重启（Hot Restart）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/hot_restart)
- [过载管理器（Overload Manager）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/overload_manager)
