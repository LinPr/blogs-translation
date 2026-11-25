# Envoy Q&A 深度问答

本文件记录对 Envoy 文档的深度问答，每个问题都配有原理解释和实际例子。

---

## Q1: L3/L4 过滤器链（Filter Chain）是什么？有什么用？

**来源文档：** `01_introduction/01_what_is_envoy.md`

---

### 什么是 L3/L4？

先理解网络分层：

- **L3（网络层）**：IP 协议，关心的是"数据包从哪来、到哪去"（IP 地址）
- **L4（传输层）**：TCP / UDP 协议，关心的是"两端之间的连接和字节流"（端口、连接状态）
- **L7（应用层）**：HTTP、gRPC、Redis 等，关心的是"这个请求的业务含义是什么"

Envoy 的 L3/L4 过滤器链工作在**字节流层面**，它在 TCP 连接建立之后、应用协议解析之前介入。

---

### 过滤器链（Filter Chain）的概念

Envoy 的 listener 接收到一个新 TCP 连接时，会将这条连接交给一条**过滤器链**处理。链上可以串联多个 filter，每个 filter 处理完后将数据传递给下一个：

```
TCP 连接建立
     │
     ▼
┌─────────────────────────────────┐
│         Filter Chain            │
│                                 │
│  [Filter 1: TLS Inspector]      │  ← 判断是否是 TLS 流量
│         │                       │
│  [Filter 2: Network Filter]     │  ← 处理具体协议（Redis/MongoDB/HTTP）
│         │                       │
│  [Filter 3: ...]                │
└─────────────────────────────────┘
     │
     ▼
  转发给上游
```

关键点：**每个 filter 都在操作原始字节流**，而不是解析好的 HTTP 请求。

---

### 为什么需要 L3/L4 过滤器，而不是全部用 L7？

因为不是所有协议都是 HTTP。Redis、MongoDB、PostgreSQL、MySQL 都有自己的二进制协议，Envoy 需要在传输层理解这些协议，才能提供：

1. **连接级别的统计**：这条连接发了多少个 Redis 命令、多少查询
2. **协议感知路由**：根据 Redis key 前缀路由到不同集群
3. **故障注入**：模拟数据库连接失败
4. **TLS 终止**：在 L4 层处理加密，上游收到的是明文

---

### 实际例子

#### 例子 1：纯 TCP 代理（最简单）

场景：你有一个 MySQL 服务，想让 Envoy 代理 TCP 连接，收集连接统计。

```yaml
static_resources:
  listeners:
  - name: mysql_listener
    address:
      socket_address:
        address: 0.0.0.0
        port_value: 3306
    filter_chains:
    - filters:
      # L4 过滤器：TCP Proxy，将字节流转发给上游集群
      - name: envoy.filters.network.tcp_proxy
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.tcp_proxy.v3.TcpProxy
          stat_prefix: mysql_tcp
          cluster: mysql_upstream

  clusters:
  - name: mysql_upstream
    load_assignment:
      cluster_name: mysql_upstream
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address:
                address: 10.0.0.1
                port_value: 3306
```

效果：Envoy 在 3306 端口监听，将所有 TCP 连接透明转发给 MySQL，同时收集 `mysql_tcp.downstream_cx_total` 等指标。

---

#### 例子 2：Redis 协议感知代理（命令级路由）

场景：你有两个 Redis 实例，`user:*` 开头的 key 路由到 user-redis，其他走 default-redis。

```yaml
static_resources:
  listeners:
  - name: redis_listener
    address:
      socket_address:
        address: 0.0.0.0
        port_value: 6379
    filter_chains:
    - filters:
      # L4 过滤器：Redis Proxy，能解析 Redis 协议
      - name: envoy.filters.network.redis_proxy
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.redis_proxy.v3.RedisProxy
          stat_prefix: redis
          settings:
            op_timeout: 5s
          prefix_routes:
            routes:
            # 根据 key 前缀路由
            - prefix: "user:"
              cluster: redis_users
            - prefix: "session:"
              cluster: redis_sessions
            # 默认路由
            catch_all_route:
              cluster: redis_default

  clusters:
  - name: redis_users
    # ... 指向 user Redis 实例
  - name: redis_default
    # ... 指向默认 Redis 实例
```

这里 `envoy.filters.network.redis_proxy` 就是一个 **L4 network filter**，它能理解 Redis 的 RESP 协议，但它工作在 TCP 连接层面，而不是 HTTP 层面。

---

#### 例子 3：TLS 终止 + 协议探测（TLS Inspector）

场景：同一个端口，既要处理 TLS 加密的连接，也要处理明文连接，根据是否有 TLS 路由到不同的 filter chain。

```yaml
listeners:
- name: multi_protocol_listener
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 443
  # Listener Filter：在 filter chain 选择之前运行，探测流量类型
  listener_filters:
  - name: envoy.filters.listener.tls_inspector
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.listener.tls_inspector.v3.TlsInspector

  filter_chains:
  # Filter Chain 1：匹配 TLS 流量
  - filter_chain_match:
      transport_protocol: tls
      server_names:
      - "api.example.com"
    transport_socket:
      name: envoy.transport_sockets.tls
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
        common_tls_context:
          tls_certificates:
          - certificate_chain:
              filename: /etc/certs/server.crt
            private_key:
              filename: /etc/certs/server.key
    filters:
    - name: envoy.filters.network.http_connection_manager
      # ... 处理 HTTPS 流量

  # Filter Chain 2：匹配明文流量
  - filter_chain_match:
      transport_protocol: raw_buffer
    filters:
    - name: envoy.filters.network.tcp_proxy
      # ... 转发明文 TCP
```

这里的关键点：
- **`tls_inspector`** 是一个 **Listener Filter**（在 filter chain 选择之前运行），它读取连接的前几个字节判断是否是 TLS
- 根据探测结果，选择不同的 **Filter Chain**
- 每个 filter chain 里的 filter 才是真正处理数据的 **Network Filter**

---

#### 例子 4：PostgreSQL 可观测性代理

场景：代理 PostgreSQL 流量，不修改任何东西，只是收集每个 SQL 查询的统计信息。

```yaml
listeners:
- name: postgres_listener
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 5432
  filter_chains:
  - filters:
    # PostgreSQL network filter：解析 PG 协议，收集指标
    - name: envoy.filters.network.postgres_proxy
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.network.postgres_proxy.v3.PostgresProxy
        stat_prefix: postgres
    # TCP Proxy 紧跟其后，负责实际转发字节
    - name: envoy.filters.network.tcp_proxy
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.network.tcp_proxy.v3.TcpProxy
        stat_prefix: postgres_tcp
        cluster: postgres_upstream
```

注意这里有**两个 filter 串联**：
1. `postgres_proxy` 解析 PostgreSQL 协议，记录统计（SELECT/INSERT/UPDATE 次数、错误数等）
2. `tcp_proxy` 将字节流实际转发给上游数据库

`postgres_proxy` 不需要知道怎么转发，它只是"观察"字节流；`tcp_proxy` 不需要知道是什么协议，它只是"搬运"字节流。这就是**可组合的过滤器链**的威力。

---

### 层级总结

```
Listener（监听端口）
├── Listener Filters（连接建立后、filter chain 选择前）
│   └── tls_inspector, http_inspector, original_dst 等
│
└── Filter Chain（按条件选择一条）
    ├── filter_chain_match（匹配条件：SNI、端口、源IP等）
    └── Network Filters（串联处理字节流）
        ├── redis_proxy / postgres_proxy / mongo_proxy（协议解析层）
        ├── tcp_proxy（字节流转发层）
        └── http_connection_manager（升入 L7 处理，接管后续的 HTTP Filter Chain）
```

**关键结论：**
- L3/L4 filter chain 是 Envoy 处理**任意 TCP/UDP 协议**的通用扩展机制
- 每个 filter 只做一件事（协议解析、TLS、转发），通过串联实现复杂功能
- 当协议是 HTTP 时，最后一个 network filter 通常是 `http_connection_manager`，它负责将 L4 字节流"升级"为 L7 HTTP 处理，并启动自己内部的 HTTP filter chain

---

*记录时间：2026-08-02 | 来源：01_introduction/01_what_is_envoy.md*

---

## Q2: Envoy 核心术语的关系是什么？Upstream 和 Cluster 有什么区别？

**来源文档：** `01_introduction/02_arch_overview.md`

---

### 一张图看懂所有术语的位置关系

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Envoy Mesh                                  │
│  （多个 Envoy 实例协同构成的通信网格）                                  │
│                                                                      │
│   ┌──────────────┐                      ┌──────────────────────────┐│
│   │   Downstream │                      │        Cluster           ││
│   │   （客户端）  │                      │  （一组逻辑相似的后端）    ││
│   │              │    ┌─────────────┐   │                          ││
│   │  Browser     │───▶│   Envoy     │   │  ┌────────┐ ┌────────┐  ││
│   │              │    │             │──▶│  │Upstream│ │Upstream│  ││
│   │  Mobile App  │───▶│  Listener   │   │  │host:1  │ │host:2  │  ││
│   │              │    │ :8080 (HTTP)│   │  └────────┘ └────────┘  ││
│   │  另一个服务   │    │             │   │       ↑                  ││
│   │  (也是DS)    │    │  Listener   │   │  ┌────────┐             ││
│   └──────────────┘    │ :6379 (Redis│   │  │Upstream│             ││
│                       └─────────────┘   │  │host:3  │             ││
│                                         │  └────────┘             ││
│                                         └──────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
```

---

### 逐个术语拆解

#### Host — 最基础的单元

"能进行网络通信的逻辑网络应用"——一个 Host 就是一个**有独立网络地址的进程**。

```
物理机 192.168.1.10
├── 进程 A：user-service   端口 8001   → 这是一个 Host
├── 进程 B：order-service  端口 8002   → 这是另一个 Host
└── 进程 C：Envoy          端口 8080   → 这也是一个 Host

# 三个 Host 共享同一台物理机，但各自有独立的网络标识
```

#### Downstream vs Upstream — 相对于 Envoy 的方向

这两个词**相对于 Envoy 这个代理**来定义方向：

```
      请求方向 ──────────────────────────────────▶

┌──────────┐   发请求    ┌─────────┐   转发请求   ┌──────────┐
│ Browser  │ ──────────▶│  Envoy  │ ────────────▶│user-svc  │
│          │◀────────── │         │◀──────────── │          │
└──────────┘   收响应    └─────────┘   收响应      └──────────┘
  Downstream                              Upstream

# Browser 是 Downstream（在 Envoy 的下游，向 Envoy 发请求）
# user-svc 是 Upstream（在 Envoy 的上游，接收 Envoy 的请求）
```

**重要：Downstream 和 Upstream 是角色，不是固定的服务。**

在 Service Mesh 中，同一个服务在不同视角下角色不同：

```
┌──────────┐         ┌──────────┐         ┌──────────┐
│  svc-A   │         │  svc-B   │         │  svc-C   │
│          │────────▶│          │────────▶│          │
└──────────┘         └──────────┘         └──────────┘

# 对 svc-B 旁边的 Envoy 来说：
#   svc-A 是 Downstream（向 svc-B 发请求的一方）
#   svc-C 是 Upstream  （svc-B 调用的后端）
```

#### Listener — Envoy 的"耳朵"

Listener 是 Envoy 监听的网络地址，Downstream 连接这里。

```
一个 Envoy 进程可以同时有多个 Listener：

Envoy 进程
├── Listener A: 0.0.0.0:8080  ← 接收 HTTP 流量
├── Listener B: 0.0.0.0:6379  ← 接收 Redis 流量
├── Listener C: 0.0.0.0:5432  ← 接收 PostgreSQL 流量
└── Listener D: /tmp/app.sock ← 接收 Unix Socket 流量（本机进程间）
```

每个 Listener 有自己独立的 filter chain，处理不同类型的协议。

---

### Upstream 和 Cluster 的区别（重点）

这是最容易混淆的概念。

**一句话区别：**
- **Upstream Host** = 一个具体的后端实例（有 IP 和端口）
- **Cluster** = 一组提供相同服务的 Upstream Host 的**逻辑集合**

#### 图解

```
Cluster: "user-service"
（这是一个逻辑名字，代表"用户服务"这个集群）
│
├── Upstream Host 1: 10.0.0.1:8080   ← 用户服务第1个实例
├── Upstream Host 2: 10.0.0.2:8080   ← 用户服务第2个实例
└── Upstream Host 3: 10.0.0.3:8080   ← 用户服务第3个实例

Cluster: "order-service"
（另一个集群，代表"订单服务"）
│
├── Upstream Host 4: 10.0.1.1:9090   ← 订单服务第1个实例
└── Upstream Host 5: 10.0.1.2:9090   ← 订单服务第2个实例
```

**路由配置时，你写的是 Cluster 名字，而不是某个具体 IP：**

```yaml
# 路由配置：把 /api/user/* 的请求发给 "user-service" 集群
routes:
- match:
    prefix: /api/user/
  route:
    cluster: user-service   # ← 这里是 Cluster 名

- match:
    prefix: /api/order/
  route:
    cluster: order-service  # ← 这里是另一个 Cluster 名

# Envoy 内部负载均衡会从 user-service 集群中挑选一个具体的 Upstream Host
```

#### 实际例子：电商系统

```
           ┌─────────────────────────────────────────────────────────┐
           │                    Envoy                                 │
           │  ┌─────────────┐                                        │
           │  │  Listener   │  路由规则：                             │
  用户请求 ──▶│  :80        │  /api/user/*  → Cluster: user-svc     │
           │  └─────────────┘  /api/order/* → Cluster: order-svc    │
           │         │         /api/pay/*   → Cluster: payment-svc  │
           └─────────┼───────────────────────────────────────────────┘
                     │
          ┌──────────┼──────────────────────────┐
          │          │                           │
          ▼          ▼                           ▼
  Cluster:       Cluster:                   Cluster:
  user-svc       order-svc                  payment-svc
  ┌──────────┐   ┌──────────┐               ┌──────────┐
  │10.0.0.1  │   │10.0.1.1  │               │10.0.2.1  │
  │:8080     │   │:9090     │               │:7070     │
  ├──────────┤   ├──────────┤               ├──────────┤
  │10.0.0.2  │   │10.0.1.2  │               │10.0.2.2  │
  │:8080     │   │:9090     │               │:7070     │
  ├──────────┤   └──────────┘               └──────────┘
  │10.0.0.3  │
  │:8080     │    ↑ 这里每一个 IP:Port 都是一个 Upstream Host
  └──────────┘
      ↑
  这个框就是一个 Cluster
```

#### Cluster 的核心能力（这些是作用于集群整体的）

```
Cluster: user-svc
├── 服务发现：成员从哪来？
│   └── EDS（xDS动态）/ DNS / 静态配置
│
├── 负载均衡：挑哪个 Host 处理请求？
│   └── 轮询 / 最少请求 / 一致性哈希 / 随机
│
├── 健康检查：谁是健康的 Host？
│   └── 定期 HTTP/TCP/gRPC 探测
│
└── 熔断：保护整个集群不被打垮
    └── 最大连接数 / 最大并发请求 / 最大重试数
```

**所以 Cluster 不只是"一堆 IP 的列表"，它是包含了发现、均衡、健康、熔断等完整策略的服务抽象。**

---

### Mesh — 全局视角

```
                      Envoy Mesh
┌─────────────────────────────────────────────────┐
│                                                  │
│  ┌────────┐  ┌────────┐  ┌────────┐             │
│  │svc-A   │  │svc-B   │  │svc-C   │             │
│  │        │  │        │  │        │             │
│  └───┬────┘  └───┬────┘  └───┬────┘             │
│      │           │           │                  │
│  ┌───▼────┐  ┌───▼────┐  ┌───▼────┐             │
│  │envoy-A │  │envoy-B │  │envoy-C │  ← sidecar  │
│  └───┬────┘  └───┬────┘  └───┬────┘             │
│      └───────────┴───────────┘                  │
│         所有流量都经过 Envoy 代理                  │
│                                                  │
│  ┌──────────────────────────────────┐            │
│  │  Control Plane (Istio / xDS)     │            │
│  │  统一下发配置给所有 Envoy 实例    │            │
│  └──────────────────────────────────┘            │
└─────────────────────────────────────────────────┘

# Mesh 是一个全局概念：所有 Envoy 实例 + 它们所代理的服务 + 控制平面
# 共同构成一张透明的通信网格
```

---

### 一句话总结四个核心概念的关系

```
Downstream ──请求──▶ Listener ──路由到──▶ Cluster ──负载均衡──▶ Upstream Host
   客户端              Envoy监听点          服务抽象             具体后端实例
```

| 概念 | 类比 | 关键点 |
|------|------|--------|
| Downstream | 打电话的人 | 向 Envoy 发起连接 |
| Listener | 电话号码 | Envoy 的入口，可有多个 |
| Cluster | 客服部门 | 同类服务的集合，含策略 |
| Upstream Host | 具体的客服坐席 | 实际处理请求的进程 |

---

*记录时间：2026-08-02 | 来源：01_introduction/02_arch_overview.md*

---

## Q4: Envoy 内部 HTTP/2 抽象是什么？半关闭（half-close）和流的销毁时机如何理解？

**来源文档：** `01_introduction/02_arch_overview.md` — 协议支持与内部抽象、HTTP 生命周期

---

### 一、为什么 Envoy 内部用 HTTP/2 作为统一抽象？

HTTP/1.1、HTTP/2、HTTP/3 是三种不同的协议，但 Envoy 需要支持它们之间的任意互转（比如下游 HTTP/1.1、上游 HTTP/2）。

**核心问题：如果每种协议都单独处理，代码会爆炸。**

Envoy 的解法是：在内部用 **HTTP/2 语义**作为统一的中间表示，所有协议在进入 Envoy 后立刻被 codec 转换成这种抽象，出去时再转换回目标协议。

```
                    ┌─────────────────────────────────────────┐
                    │               Envoy 内部                  │
                    │                                         │
HTTP/1.1 请求 ──▶  │  HTTP/1.1 Codec                         │
                    │    ↓ 转换                                │
HTTP/2 请求  ──▶  │  HTTP/2 抽象（Stream, Headers, Data...）│  ──▶ 路由 / 过滤器
                    │    ↑ 转换                                │     （协议无关）
HTTP/3 请求 ──▶   │  HTTP/3 Codec                            │
                    │                                         │
                    └─────────────────────────────────────────┘
```

**为什么选 HTTP/2 而不是其他？**

因为 HTTP/2 是这三者中语义最丰富的：

| 特性 | HTTP/1.1 | HTTP/2 | HTTP/3 |
|------|----------|--------|--------|
| 多路复用（Stream） | ❌ | ✅ | ✅ |
| Header 帧/数据帧分离 | ❌ | ✅ | ✅ |
| 双向流式数据 | ❌ | ✅ | ✅ |
| 独立半关闭（END_STREAM） | 有限 | ✅ | ✅ |

用 HTTP/2 做抽象，可以完整表达 HTTP/3 的所有语义；HTTP/1.1 在转换时会丢弃一些特性（比如多路复用），但这是预期行为（HTTP/1.1 本来就不支持）。

**实际好处：**

```
过滤器（限速、认证、路由等）写一次，对所有协议生效

vs.

没有统一抽象时：
  为 HTTP/1.1 写一套过滤器
  为 HTTP/2 写一套过滤器
  为 HTTP/3 写一套过滤器
  维护三份代码
```

---

### 二、Stream 是什么？先理解这个

在 HTTP/2 中，一条 TCP 连接上可以同时跑多个独立的请求/响应对，每一对叫一个 **Stream（流）**。

```
一条 HTTP/2 TCP 连接
│
├── Stream 1: GET /api/user/1   → 响应 200 OK
├── Stream 3: GET /api/order/2  → 响应 200 OK（同时在跑）
├── Stream 5: POST /api/pay     → 响应 201 Created（同时在跑）
└── ...（奇数 stream id 是客户端发起的）

# 这就是多路复用：多个请求共享一条连接，互不阻塞
```

HTTP/1.1 没有 stream 概念，一条连接一次只能处理一个请求（除非用 pipelining，但几乎没人用）。

Envoy 内部对 HTTP/1.1 的每个请求也创建一个虚拟的 stream 对象，统一处理。

---

### 三、什么是半关闭（Half-Close）？

TCP 连接是**全双工**的——两个方向的数据可以独立发送。"关闭"也可以分方向进行：

```
客户端                          服务端
   │────── 请求数据 ──────────▶│
   │◀───── 响应数据 ────────────│

"关闭"某个方向 = 告诉对方"我这个方向发完了"，但我还能接收你那边的数据
```

在 HTTP/2 中，`END_STREAM` 标志位承担这个职责：
- 请求的最后一帧设置 `END_STREAM` = 客户端说"我的请求体发完了"
- 响应的最后一帧设置 `END_STREAM` = 服务端说"我的响应体发完了"

**独立半关闭（Independent Half-Close）** 是指：**两个方向的结束是完全独立的**，一个方向结束不会触发另一个方向结束。

---

### 四、Stream 销毁时机的两种场景

#### 场景一：HTTP/2 / HTTP/3 + 独立半关闭启用

```
请求方向（↓）和响应方向（↑）独立跟踪 END_STREAM：

          ┌──────────────────────────────────────┐
          │           Stream 状态机               │
          │                                      │
          │  请求侧: [发送中] → [END_STREAM 到达] │
          │  响应侧: [发送中] → [END_STREAM 到达] │
          │                                      │
          │  销毁条件：两侧都 END_STREAM + 2xx    │
          └──────────────────────────────────────┘

时间轴：
t=0  客户端开始发送请求 body（比如上传文件）
t=1  客户端发完请求，END_STREAM ↓ 到达 Envoy
t=2  服务端开始发送响应（流式响应）
t=3  服务端响应持续发送...
t=4  服务端发完，END_STREAM ↑ 到达 Envoy
t=5  ✅ 两侧均 END_STREAM → Stream 销毁
```

这是 gRPC 双向流的典型模式：

```
gRPC 双向流（Bidirectional Streaming RPC）：

客户端                    Envoy                  服务端
   │── 消息1 ──────────▶│────────────────────▶│
   │── 消息2 ──────────▶│────────────────────▶│
   │                    │◀────────────────────│── 响应1
   │── 消息3 ──────────▶│────────────────────▶│
   │                    │◀────────────────────│── 响应2
   │── END_STREAM ─────▶│────────────────────▶│  ← 请求发完了
   │                    │◀────────────────────│── 响应3
   │                    │◀── END_STREAM ───────│  ← 响应发完了
   │                    │                     │
   │                  Stream 在此销毁（两侧都 END_STREAM）

# 请求侧先结束，但 Stream 不会立即销毁
# 服务端可以继续发响应
```

#### 场景二：HTTP/1.1 或禁用独立半关闭

```
HTTP/1.1 不支持真正的独立半关闭，当响应完成时，流立即销毁：

t=0  客户端开始发送请求 body（大文件，还在传输中）
t=2  服务端已经处理完，发回响应（比如 200 OK）
t=2  ✅ 响应完成 → Stream 立即销毁
t=2  客户端还在发送的请求 body → ❌ 被强制 RESET

# 即使客户端的请求还没发完，响应一到就结束了
```

---

### 五、用三个具体场景对比

#### 场景 A：普通 REST 请求（GET /api/user）

```
客户端 HTTP/1.1                Envoy              上游 HTTP/2

GET /api/user/1
Content-Length: 0
─────────────────────────▶
(无请求体，立即 END)

                            路由到上游
                            ─────────▶  GET /api/user/1

                                         ◀─────────  200 OK
                                                     {"name": "Alice"}
                                                     END_STREAM
                            ◀─────────
HTTP/1.1 Response
200 OK
◀─────────────────────────

# 这种情况两种模式行为一致，请求/响应都很短
```

#### 场景 B：文件上传 + 服务端流式进度响应（需要独立半关闭）

```
客户端 HTTP/2                 Envoy              上游 HTTP/2

POST /upload
[Stream 1 开始]
body chunk 1 ───────────────▶
body chunk 2 ───────────────▶
body chunk 3 ───────────────▶
                                          ◀──── 202 Accepted（先返回）
                             ◀────────────────
100 Continue / 进度响应
◀───────────────────────────

body chunk 4 ───────────────▶
body chunk 5 ───────────────▶
END_STREAM ─────────────────▶  请求发完了
                                          ◀──── 200 OK（最终响应）
                             ◀────────────────
                                          ◀──── END_STREAM
[Stream 1 销毁]

# 独立半关闭允许服务端在接收完整请求之前就开始回复
# 两侧独立追踪进度
```

如果这个场景用 HTTP/1.1（或禁用独立半关闭）：

```
POST /upload HTTP/1.1

body chunk 1 ───────────────▶
body chunk 2 ───────────────▶
                                          ◀──── 200 OK（服务端先返回）
[响应完成 → Stream 立即销毁！]
body chunk 3  ✗ 被 RESET，丢弃
body chunk 4  ✗ 丢弃
```

#### 场景 C：gRPC 服务端流式 RPC（Server Streaming）

```
message Request { string query = 1; }
message Result  { string item  = 1; }
rpc Search(Request) returns (stream Result);

客户端 HTTP/2                 Envoy              gRPC 服务端

HEADERS :method=POST
        :path=/SearchService/Search
DATA    {query: "apple"}
END_STREAM ───────────────▶           ───────▶
# 请求发完，END_STREAM 在请求方向

                                          ◀──── DATA {item: "Apple iPhone"}
                             ◀────────────
DATA {item: "Apple iPhone"}
◀───────────────────────────

                                          ◀──── DATA {item: "Apple MacBook"}
                             ◀────────────
DATA {item: "Apple MacBook"}
◀───────────────────────────

                                          ◀──── END_STREAM（响应发完）
                             ◀────────────
END_STREAM
◀───────────────────────────
[Stream 销毁]

# 请求侧 END_STREAM 早就到了
# 独立半关闭允许响应侧继续发数据，直到它也 END_STREAM
# Stream 在响应方向也 END_STREAM 后才销毁
```

---

### 六、为什么要有"2xx 才销毁"的条件？

注意文档中说："请求和响应都到达 end-of-stream **且状态为 2xx** 时销毁流"。

这是为了处理**错误重试**场景：

```
t=0  客户端开始发送大请求体（50MB 文件）
t=1  上游响应了 503 Service Unavailable + END_STREAM
t=1  ← 如果立即销毁 stream，就无法重试了！

正确行为：
t=1  收到 503 + END_STREAM
t=1  Envoy 判断：非 2xx，需要重试
t=1  请求 body 还在（stream 未销毁），可以重新发给另一个上游
t=2  新上游响应 200 OK + END_STREAM
t=2  ✅ 2xx + 两侧 END_STREAM → Stream 销毁
```

---

### 总结

```
                内部抽象（Codec API）
                      │
     所有协议 ──转换──▶│ HTTP/2 Stream 表示
                      │（Headers + Data + END_STREAM）
                      │
              ┌───────┴────────┐
              │                │
    独立半关闭启用           HTTP/1.1 / 禁用
    （HTTP/2 / HTTP/3）
              │                │
    两侧各自追踪         响应完成即销毁
    END_STREAM          请求未完会被 reset
              │
    条件：两侧 END_STREAM + 2xx
    才真正销毁 stream
              │
    适合：gRPC 流式、双向流、
    大文件上传带进度响应等场景
```

---

*记录时间：2026-08-02 | 来源：01_introduction/02_arch_overview.md*

---

## Q3: 内核负载均衡和显式连接均衡是什么？为什么长连接需要特殊处理？

**来源文档：** `01_introduction/02_arch_overview.md` — 连接绑定机制

---

### 先理解 Envoy 的多线程结构

Envoy 是单进程多线程的。每个 Worker Thread 都是一个完整的事件循环，独立处理连接。

```
Envoy 进程
├── Main Thread        ← 处理配置更新、Admin 接口
├── Worker Thread 0    ← 处理连接（事件循环）
├── Worker Thread 1    ← 处理连接（事件循环）
├── Worker Thread 2    ← 处理连接（事件循环）
└── Worker Thread 3    ← 处理连接（事件循环）

# 一个连接一旦被某个 Worker 接受，就永远绑定在这个 Worker 上
# 直到连接关闭，整个生命周期不会迁移到其他 Worker
```

连接不会在 Worker 之间漂移，这保证了请求热路径无锁。代价是：**新连接如何分配给哪个 Worker 变得至关重要**。

---

### 内核负载均衡（默认模式）

**机制：SO_REUSEPORT**

Envoy 默认为每个 Listener 在每个 Worker 上各创建一个 socket fd，所有 socket fd 都监听同一个端口，通过 `SO_REUSEPORT` 选项实现。内核在收到新连接的 SYN 包时，自动将其分配给其中一个 socket（即一个 Worker）。

```
外部客户端发起连接 ──▶ 端口 :8080

内核视角：
┌──────────────────────────────────────────────────┐
│  端口 :8080 上有 4 个 socket（SO_REUSEPORT）       │
│                                                  │
│  socket_fd=5 → Worker 0                          │
│  socket_fd=6 → Worker 1                          │
│  socket_fd=7 → Worker 2                          │
│  socket_fd=8 → Worker 3                          │
│                                                  │
│  新来一个 SYN → 内核按哈希/轮询分配给其中一个       │
└──────────────────────────────────────────────────┘
```

内核的分配依据是**连接的四元组哈希**（src_ip, src_port, dst_ip, dst_port），分配时**不考虑每个 Worker 当前的连接数**，只保证统计上均匀。

---

### 为什么短连接没问题，长连接有问题？

#### 短连接场景（HTTP/1.1）✅

```
时间轴：

t=0:  客户端 A 连接 → Worker 0
      客户端 B 连接 → Worker 1
      客户端 C 连接 → Worker 2
      客户端 D 连接 → Worker 3

t=1:  客户端 A 完成请求，断开连接  [Worker 0: 0个连接]
      客户端 B 完成请求，断开连接  [Worker 1: 0个连接]
      ...

t=2:  新连接来了，内核均匀分配 → 各 Worker 都差不多

# 短连接频繁建立和断开，长期来看内核的哈希分配
# 统计上是均匀的，每个 Worker 的负载趋于平衡
```

#### 长连接场景（HTTP/2 / gRPC）❌

HTTP/2 和 gRPC 的连接是**长期存活的**，一条连接上可以发送成千上万个请求（多路复用）。

```
时间轴：

t=0:  服务刚启动
      100个客户端连接进来，内核均匀分配：
      Worker 0: 25个连接
      Worker 1: 25个连接
      Worker 2: 25个连接
      Worker 3: 25个连接   ← 很均衡

t=100: 运行了一段时间
       Worker 0 的客户端主要是"长期在线"的服务，连接没断
       Worker 1 的客户端有很多发版重启了，连接断掉，新连接进来：
       Worker 0: 25个连接  ← 这些连接活跃度高，每条连接上有大量请求
       Worker 1: 8个连接   ← 有些连接关闭了，但新连接内核可能又分到别人
       Worker 2: 31个连接  ← 新连接涌入时分到了这里
       Worker 3: 36个连接  ← 连接数已经明显不均衡了

问题：内核看的是"谁接受新连接"，不看"当前谁最忙"
      Worker 3 有 36 条活跃的 gRPC 连接（每条上跑大量并发流）
      Worker 1 只有 8 条，却没有新连接分进来帮助平衡
```

图示不均衡的状态：

```
每个 Worker 的连接数（运行一段时间后）：

Worker 0: ████████████████████████████ 28个连接
Worker 1: ████████ 8个连接
Worker 2: ████████████████████████████████ 31个连接
Worker 3: ████████████████████████████████████ 36个连接

# HTTP/2 连接不像 HTTP/1.1 那样频繁重建
# 一旦某个 Worker 积累了更多连接，这个不平衡会持续很久
```

---

### 显式连接均衡（Explicit Connection Balancing）

Envoy 通过 Listener 上的 `connection_balance_config` 开启，目前支持 `ExactBalance` 策略。

**核心机制：跨 Worker 共享原子计数器**

```
开启显式均衡后，Envoy 在所有 Worker 之间共享一个连接计数器：

         ┌─────────────────────────────┐
         │   共享连接计数（原子变量）    │
         │   Worker 0: 25              │
         │   Worker 1: 25              │
         │   Worker 2: 25              │
         │   Worker 3: 25              │
         └─────────────────────────────┘
                      ▲
         每当有新连接到来，Envoy 查询哪个 Worker 连接数最少
         然后将这个连接"重定向"给那个 Worker 处理
```

**ExactBalance 的工作流程：**

```
新连接 SYN 到达 Worker 2 的 socket_fd

Step 1: Worker 2 检查共享计数器
        Worker 0: 25连接
        Worker 1: 8连接  ← 最少
        Worker 2: 31连接
        Worker 3: 36连接

Step 2: Worker 2 发现自己不是连接数最少的
        通过跨线程机制，将这个连接"转交"给 Worker 1

Step 3: Worker 1 接手并处理这条连接
        连接从此绑定在 Worker 1 上

结果：各 Worker 连接数趋于精确相等（Exact Balance）
```

配置示例：

```yaml
listeners:
- name: grpc_listener
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 9090
  # 开启显式连接均衡
  connection_balance_config:
    exact_balance: {}      # ExactBalance 策略，无额外参数
  filter_chains:
  - filters:
    - name: envoy.filters.network.http_connection_manager
      typed_config:
        codec_type: HTTP2   # gRPC 服务
        # ...
```

---

### 两种模式的代价对比

```
┌─────────────────────┬──────────────────────────┬──────────────────────────┐
│                     │  内核负载均衡（默认）       │  显式连接均衡             │
├─────────────────────┼──────────────────────────┼──────────────────────────┤
│ 实现机制            │ SO_REUSEPORT + 内核哈希    │ 跨线程原子计数器           │
├─────────────────────┼──────────────────────────┼──────────────────────────┤
│ 均衡依据            │ 新连接数统计均匀            │ 当前存活连接数精确均匀      │
├─────────────────────┼──────────────────────────┼──────────────────────────┤
│ 跨线程通信          │ 无（完全无锁）             │ 有（原子 CAS 操作）        │
├─────────────────────┼──────────────────────────┼──────────────────────────┤
│ 性能开销            │ 极低                      │ 略高（每次新连接一次原子操作）│
├─────────────────────┼──────────────────────────┼──────────────────────────┤
│ 适合场景            │ HTTP/1.1 短连接            │ HTTP/2 / gRPC 长连接      │
├─────────────────────┼──────────────────────────┼──────────────────────────┤
│ 长期稳定性          │ 连接数可能逐渐偏斜          │ 始终保持精确平衡           │
└─────────────────────┴──────────────────────────┴──────────────────────────┘
```

---

### 为什么 HTTP/2 的不均衡会影响性能

HTTP/2 的多路复用意味着每条连接上的**并发流（stream）数量**才是真正的负载指标，而不是连接数。但 ExactBalance 只均衡连接数，不均衡流数量。

```
极端情况：

Worker 0: 5条连接，每条连接上 100 个并发流  → 500 个并发流
Worker 1: 5条连接，每条连接上   1 个并发流  → 5 个并发流

# 连接数相等，但实际负载相差 100 倍
```

这是 ExactBalance 的局限性——它是目前 Envoy 提供的近似解，而非完美解。对于极度依赖 HTTP/2 多路复用的场景，真正的负载均衡需要在请求层面（L7）而不是连接层面（L4）处理。

**结论：**
- 默认（内核均衡）：适合连接短暂、创建频繁的场景
- 显式均衡（`exact_balance`）：适合长连接场景，代价是每次新连接多一次原子操作，但对于长连接来说这个开销占比极小

---

*记录时间：2026-08-02 | 来源：01_introduction/02_arch_overview.md*

---

## Q5: Cluster 预热的完成标准是什么？需要多少 Host 健康才算预热完成？

**来源文档：** `01_introduction/05_arch_upstream.md` — Cluster Warming

---

### 直接回答

**预热完成的判定标准不是"健康的 Host 数量达到某个阈值"，而是：**

> 所有已发现的 Host 都完成了**第一次**健康检查探测（收到响应或超时），各自的初始健康状态已确立。

换句话说：**探测完成（无论结果是健康还是不健康）= 预热完成**，而不是"全部健康才算完成"。

---

### 为什么是这个设计？

如果 Envoy 要求"所有 Host 都健康才预热完成"，会有一个致命问题：

```
场景：集群有 10 个实例，其中 2 个因某种原因一直不健康

            等待所有 Host 健康...
                    │
              永远等不到 ❌
                    │
          路由一直返回 503/404
                    │
             服务完全不可用
```

Envoy 的设计哲学是**最终一致性**，它只需要在开始路由之前知道每个 Host 的健康状态，不需要它们全都是健康的。

---

### 两个阶段的完成判定

#### 阶段一：服务发现完成

| 发现类型 | 完成条件 |
|----------|----------|
| Static | 立即完成（配置里写死了） |
| Strict DNS / Logical DNS | 第一次 DNS 解析返回结果 |
| EDS | 收到第一个来自 xDS 管理服务器的 EDS 更新 |
| Original Destination | 立即完成（无需预先发现） |

关键点：**收到"第一次结果"即完成，不等待稳定或充分**。

#### 阶段二：初始健康检查完成（如果配置了健康检查）

```
发现了 N 个 Host
│
├── 向所有 N 个 Host 同时发送第一次健康检查探测
│
│   Host 1 ──▶ [探测] ──▶ 响应 200 OK    → 标记为 HEALTHY
│   Host 2 ──▶ [探测] ──▶ 响应 503       → 标记为 UNHEALTHY
│   Host 3 ──▶ [探测] ──▶ 超时           → 标记为 UNHEALTHY
│   Host 4 ──▶ [探测] ──▶ 响应 200 OK    → 标记为 HEALTHY
│   Host 5 ──▶ [探测] ──▶ 响应 200 OK    → 标记为 HEALTHY
│
└── 所有 N 个 Host 都收到结果（或超时）
         ↓
    ✅ 预热完成（无论几个健康、几个不健康）
```

---

### 预热完成之后发生什么？

```
集群活跃，10 个 Host，其中 3 个 UNHEALTHY：

正常路由：流量只发给 7 个 HEALTHY 的 Host

但如果 UNHEALTHY 比例超过 Panic 阈值（默认 50%）：
  进入 Panic 模式 → 流量发给全部 10 个 Host（忽略健康状态）
  原因：与其把全部流量压到少数健康 Host 导致雪崩，不如广播

# 这是预热完成之后的路由策略，与"预热是否完成"是两个独立概念
```

---

### 健康检查阈值与预热的关系

```yaml
health_checks:
- http_health_check:
    path: /health
  healthy_threshold: 2    # 连续 2 次成功才标记为 HEALTHY（正常运行时）
  unhealthy_threshold: 3  # 连续 3 次失败才标记为 UNHEALTHY（正常运行时）
  interval: 10s
  timeout: 5s
```

微妙之处：
- **预热阶段**：只做 1 次初始探测确立初始状态，无论结果立即完成预热
- **正常运行阶段**：按 `interval` 定期探测，按 `threshold` 判定状态变更

---

### 图示：新增 Cluster 的完整预热时序

```
t=0   CDS 推送新 Cluster "user-service-v2"
      DNS 解析开始 / EDS 订阅开始

t=1   DNS 返回 5 个 IP → 阶段一完成
      同时向 5 个 Host 发出初始健康探测

t=2   Host 1: 200 OK ✅
      Host 2: 200 OK ✅
      Host 3: 503    ❌

t=6   Host 4: 超时   ❌（等到 timeout=5s）
      Host 5: 200 OK ✅

      5 个 Host 全部有了初始状态 → ✅ 预热完成

t=6   原子切换：
      新 Cluster 开始接收流量（只路由到 Host1、Host2、Host5）
      旧 Cluster 停止接收新请求（存量连接优雅排空）

t=后续 Host3、Host4 继续接受定期探测
       连续 healthy_threshold 次成功 → 重新加入负载均衡
```

---

### 总结

| 问题 | 答案 |
|------|------|
| 需要全部 Host 健康才算完成？ | ❌ 不需要 |
| 需要达到某个健康百分比？ | ❌ 没有这个要求 |
| 真正的完成条件是什么？ | 所有 Host 完成**第一次**探测（有结果或超时） |
| 不健康的 Host 怎么处理？ | 预热完成后不参与路由；超过 Panic 阈值则全量路由 |
| 预热最长需要多久？ | 取决于最慢 Host 的探测超时（`timeout` 配置） |

---

*记录时间：2026-08-02 | 来源：01_introduction/05_arch_upstream.md*

---

## Q6: Downstream/Upstream 统计如何提供 per-hop 视图？怎么用 Grafana 可视化？

**来源文档：** `03_configuration/09_observability.md`、`04_operations_admin/03_stats_overview.md`

---

### 一、Envoy 的 Stats 命名结构

Envoy 的每个统计指标都带有完整的层级前缀，格式是：

```
<子系统>.<stat_prefix>.<指标名>

例子：
  listener.ingress_http.downstream_cx_total      ← Listener 维度（下游）
  cluster.user_service.upstream_rq_total         ← Cluster 维度（上游）
  http.ingress_http.downstream_rq_2xx            ← HTTP 维度（下游响应码）
  cluster.user_service.upstream_rq_time          ← 上游响应时间（Histogram）
```

**每个 Envoy 实例同时产生两类指标：**

```
                    Envoy 实例（Service A 的 sidecar）
                    ┌─────────────────────────────────┐
  Service A ──────▶ │  downstream_* 指标               │ ──────▶ Service B
  （本机进程）       │  （记录从 A 收到的流量）            │   upstream_* 指标
                    │                                 │   （记录发往 B 的流量）
                    └─────────────────────────────────┘
```

---

### 二、per-hop 视图是怎么形成的

Service A 调用 Service B 的完整链路上有两个 Envoy，各自记录一段：

```
[Service A] → [Envoy-A] → 网络 → [Envoy-B] → [Service B]

Envoy-A 记录：
  cluster.service_b.upstream_rq_total = 100    ← A 发出了 100 个请求
  cluster.service_b.upstream_rq_5xx   = 2      ← 其中 2 个收到 5xx
  cluster.service_b.upstream_rq_time  = P99 45ms  ← P99 延迟 45ms

Envoy-B 记录：
  listener.http.downstream_cx_total   = 150    ← B 收到了 150 个连接（来自多个调用方）
  http.ingress.downstream_rq_total    = 300    ← B 收到了 300 个请求
  http.ingress.downstream_rq_5xx      = 3      ← B 返回了 3 个 5xx
```

**把两段拼起来，就是一跳（hop）的完整视图：**

```
A→B 这一跳：
  发出请求：100（Envoy-A upstream）
  收到请求：300（Envoy-B downstream，含来自其他调用方的请求）
  A视角的5xx：2 个（Envoy-A 观察到上游返回 5xx）
  B视角的5xx：3 个（Envoy-B 观察到自己返回 5xx）
  A视角的延迟：45ms（含网络传输时间）
  B视角的延迟：40ms（仅服务处理时间，不含网络）
  差值（网络延迟）：45 - 40 = 5ms
```

在复杂的 Mesh 中，对每一跳做同样的分析，就能得到端到端的健康视图：

```
用户 → [Envoy-Gateway] → [Envoy-A] → [Envoy-B] → [Envoy-DB-Proxy]

每个箭头都有一对 upstream/downstream 统计，
聚合后可以精确定位延迟和错误发生在哪一跳
```

---

### 三、指标导出到 Prometheus

Envoy 内置 Prometheus 格式的 `/stats/prometheus` 端点（Admin 接口上）：

```bash
# 直接访问 Envoy Admin（默认端口 9901）
curl http://localhost:9901/stats/prometheus

# 输出格式：
# HELP envoy_cluster_upstream_rq_total Total requests to upstream
# TYPE envoy_cluster_upstream_rq_total counter
envoy_cluster_upstream_rq_total{envoy_cluster_name="user_service"} 1024
envoy_cluster_upstream_rq_xx{envoy_cluster_name="user_service",envoy_response_code_class="2"} 1020
envoy_cluster_upstream_rq_xx{envoy_cluster_name="user_service",envoy_response_code_class="5"} 4
envoy_cluster_upstream_rq_time_bucket{envoy_cluster_name="user_service",le="1"}  50
envoy_cluster_upstream_rq_time_bucket{envoy_cluster_name="user_service",le="5"}  200
...
```

**开启 Prometheus 统计标签（推荐）：**

```yaml
# bootstrap config
stats_config:
  stats_tags:
  - tag_name: envoy_cluster_name
    regex: "^cluster\\.((.+?)\\.).*$"
  - tag_name: envoy_listener_address
    regex: "^listener\\.((.+?)\\.).*$"
  use_all_default_tags: true   # 开启内置标签提取规则
```

---

### 四、完整的指标链路：Envoy → Prometheus → Grafana

```
每个 Pod 里的 Envoy sidecar
(admin :9901/stats/prometheus)
        │
        │ Prometheus scrape（每15s）
        ▼
  Prometheus Server
  （存储时序数据，支持 PromQL 查询）
        │
        │ 数据源
        ▼
    Grafana
  （Dashboard 可视化）
```

**Prometheus scrape 配置（kubernetes 环境）：**

```yaml
# prometheus.yml
scrape_configs:
- job_name: 'envoy-sidecars'
  kubernetes_sd_configs:
  - role: pod
  relabel_configs:
  # 只抓取有 prometheus.io/scrape=true 注解的 Pod
  - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
    action: keep
    regex: true
  # 使用 Pod 的 9901 端口（Envoy admin）
  - source_labels: [__meta_kubernetes_pod_ip]
    target_label: __address__
    replacement: "$1:9901"
  # 把 pod name、namespace 加为标签
  - source_labels: [__meta_kubernetes_pod_name]
    target_label: pod
  - source_labels: [__meta_kubernetes_namespace]
    target_label: namespace
  metrics_path: /stats/prometheus
```

---

### 五、Grafana 关键查询（PromQL）

#### 请求成功率（per 上游集群）

```promql
# 某集群的 5xx 错误率
rate(envoy_cluster_upstream_rq_xx{envoy_response_code_class="5"}[5m])
/
rate(envoy_cluster_upstream_rq_total[5m])
```

#### P99 上游延迟

```promql
histogram_quantile(0.99,
  sum(rate(envoy_cluster_upstream_rq_time_bucket{
    envoy_cluster_name="user_service"
  }[5m])) by (le)
)
```

#### 下游 vs 上游请求对比（识别丢失请求）

```promql
# 下游收到的请求数
rate(envoy_http_downstream_rq_total{namespace="prod"}[1m])

# 上游发出的请求数
rate(envoy_cluster_upstream_rq_total{namespace="prod"}[1m])

# 差值 = 被 Envoy 本身消化（重定向、直接响应、熔断拦截等）
```

#### 熔断触发次数（发现过载信号）

```promql
rate(envoy_cluster_upstream_rq_pending_overflow[5m])   # 等待队列溢出
rate(envoy_cluster_upstream_cx_overflow[5m])            # 连接数熔断
rate(envoy_cluster_upstream_rq_retry[5m])               # 重试次数
```

#### 各跳延迟拆解（定位慢在哪一跳）

```promql
# Envoy-A 视角的 A→B 延迟（含网络）
histogram_quantile(0.99,
  rate(envoy_cluster_upstream_rq_time_bucket{
    envoy_cluster_name="service_b", pod=~"service-a-.*"
  }[5m])
)

# Envoy-B 视角的本地处理延迟
histogram_quantile(0.99,
  rate(envoy_http_downstream_rq_time_bucket{
    pod=~"service-b-.*"
  }[5m])
)

# 网络延迟 ≈ A视角延迟 - B视角延迟
```

---

### 六、Grafana Dashboard 搭建建议

#### 推荐面板布局

```
┌─────────────────────────────────────────────────────────┐
│  服务概览 Dashboard                                       │
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │
│  │ RPS      │  │ 成功率    │  │ P99延迟  │  │ 活跃连接│  │
│  │ (QPS)    │  │ (2xx/总) │  │          │  │        │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘  │
│                                                         │
│  ┌───────────────────────┐  ┌───────────────────────┐  │
│  │ 上游请求量 by 集群     │  │ 延迟分布（Heatmap）    │  │
│  │ （折线图，对比各集群）  │  │                       │  │
│  └───────────────────────┘  └───────────────────────┘  │
│                                                         │
│  ┌───────────────────────┐  ┌───────────────────────┐  │
│  │ 5xx 错误率 by 集群    │  │ 熔断/重试触发次数      │  │
│  └───────────────────────┘  └───────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

#### 现成方案

| 方案 | 说明 |
|------|------|
| **Istio + Grafana** | Istio 自带完整 Grafana 配置，包含 Service、Workload、Mesh 三层 Dashboard，开箱即用 |
| **Envoy 官方仪表板** | Grafana Dashboard ID `6693`，适合非 Istio 场景 |
| **自建** | 用上面的 PromQL 查询自己搭，更灵活 |

#### Istio 的三层视图（最完整的 Mesh 可视化）

```
Mesh 视图（全局）
├── 所有服务的入/出流量总览
├── 全局错误率热力图
└── 服务拓扑图（显示调用关系和流量）

Service 视图（服务级）
├── 该服务的 RPS、成功率、P50/P99 延迟
├── 按调用方分类的入站流量
└── 按被调方分类的出站流量

Workload 视图（实例级）
├── 单个 Pod 的详细指标
└── 可对比同一服务的不同实例，发现异常个例
```

---

### 七、配置 Envoy 以获得最佳可观测性

```yaml
# 在 HCM 的 stat_prefix 中使用有意义的名字
- name: envoy.filters.network.http_connection_manager
  typed_config:
    stat_prefix: ingress_http    # 会成为 http.ingress_http.* 前缀

# 在 Cluster 中使用服务名
clusters:
- name: user_service             # 会成为 cluster.user_service.* 前缀
  # ...

# 开启访问日志（配合 Prometheus 使用更完整）
access_log:
- name: envoy.access_loggers.file
  typed_config:
    path: /dev/stdout
    json_format:
      start_time: "%START_TIME%"
      method: "%REQ(:METHOD)%"
      path: "%REQ(X-ENVOY-ORIGINAL-PATH?:PATH)%"
      response_code: "%RESPONSE_CODE%"
      duration: "%DURATION%"
      upstream_cluster: "%UPSTREAM_CLUSTER%"
      upstream_host: "%UPSTREAM_HOST%"
      response_flags: "%RESPONSE_FLAGS%"   # 关键：记录熔断/超时等原因
```

---

### 总结

```
per-hop 视图实现原理：
  每个 Envoy sidecar 同时记录 downstream（入）和 upstream（出）两侧指标
  相邻 sidecar 的 upstream 和 downstream 指标对应同一条链路的两端
  差值 = 网络开销；对比 = 定位错误发生在哪一侧

可视化路径：
  Envoy Admin :9901/stats/prometheus
    → Prometheus scrape（15s间隔）
      → Grafana PromQL 查询
        → Dashboard（服务成功率、延迟分布、熔断触发、拓扑图）

推荐 Grafana Dashboard ID: 6693（Envoy 官方）
Istio 场景：内置三层 Dashboard（Mesh / Service / Workload）
```

---

*记录时间：2026-08-02 | 来源：03_configuration/09_observability.md*

---

## Q7: Listener 和 Filter 的层级结构、执行顺序是什么？如何对应到配置文件？

**来源文档：** `01_introduction/03_arch_listeners.md`

---

### 一、完整层级总览图

```
一个 Envoy 进程
│
├── Listener A  (0.0.0.0:80)
│   ├── [1] Listener Filters        ← 第一层：连接建立后最先跑
│   │   ├── tls_inspector
│   │   └── original_dst
│   │
│   ├── [2] Filter Chain 选择        ← 第二层：根据元数据挑一条链
│   │   ├── filter_chain_match: SNI="api.example.com" → Chain A
│   │   ├── filter_chain_match: SNI="app.example.com" → Chain B
│   │   └── (默认，无 match)                           → Chain C
│   │
│   └── [3] Network Filters (Chain A) ← 第三层：处理字节流
│       ├── postgres_proxy             （可串联多个）
│       └── tcp_proxy
│
├── Listener B  (0.0.0.0:443)
│   ├── [1] Listener Filters
│   │   └── tls_inspector
│   │
│   ├── [2] Filter Chain 选择
│   │   └── filter_chain_match: TLS → Chain X
│   │
│   └── [3] Network Filters (Chain X)
│       └── http_connection_manager   ← 特殊：升入 L7
│           │
│           └── [4] HTTP Filters      ← 第四层：只在 HCM 内部
│               ├── ext_authz
│               ├── ratelimit
│               ├── fault
│               └── router            ← 必须是最后一个
│
└── Listener C  (0.0.0.0:53/UDP)
    └── UDP Listener Filter           ← UDP 走独立路径
        └── dns_filter
```

---

### 二、执行顺序时序图（一条 HTTPS 请求的完整流程）

```
客户端 TLS 连接到达 :443
         │
         ▼
┌────────────────────────────────────────────────────────┐
│  STEP 1: Listener Filters（串行执行）                    │
│                                                        │
│  tls_inspector:                                        │
│    读取前几个字节 → 判断是 TLS                           │
│    提取 SNI = "api.example.com"                         │
│    提取 ALPN = "h2"（HTTP/2）                           │
│    ↓ 写入连接元数据                                     │
│    继续（或 Stop 等待外部服务）                           │
└────────────────────────────────────────────────────────┘
         │  元数据已就绪
         ▼
┌────────────────────────────────────────────────────────┐
│  STEP 2: Filter Chain 选择                              │
│                                                        │
│  遍历所有 filter_chain_match：                          │
│    Chain 1: transport_protocol=tls ✅                  │
│             server_names=["api.example.com"] ✅         │
│             application_protocols=["h2"] ✅             │
│    → 选中 Chain 1（最具体的优先）                        │
└────────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────┐
│  STEP 3: Network Filters（Chain 1，串行执行）            │
│                                                        │
│  TLS Transport Socket:                                 │
│    先进行 TLS 握手，解密流量                              │
│    ↓ 后续 filter 看到的是明文                            │
│                                                        │
│  http_connection_manager:                              │
│    解析 HTTP/2 帧 → 创建 Stream                         │
│    ↓ 进入 HTTP Filter Chain                             │
└────────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────┐
│  STEP 4: HTTP Filters（HCM 内部，串行执行）              │
│                                                        │
│  ext_authz:                                            │
│    调用外部认证服务                                       │
│    ← 返回 OK → 继续                                     │
│    ← 返回 403 → 直接响应，后续 filter 不再执行            │
│         ↓                                              │
│  ratelimit:                                            │
│    检查限速配额                                          │
│    ← 未超限 → 继续                                      │
│         ↓                                              │
│  router:                                               │
│    匹配路由规则                                          │
│    选择 Cluster → 获取连接池 → 发往上游                  │
└────────────────────────────────────────────────────────┘
         │
         ▼
      上游服务
```

---

### 三、配置文件与图层的精确对应

下面是一份**完整的带注释配置**，每一行都标注了对应哪个图层：

```yaml
static_resources:
  listeners:

  # ═══════════════════════════════════════════════
  # [Listener 本体]：绑定 address + port，是整个处理的入口
  # ═══════════════════════════════════════════════
  - name: https_listener
    address:
      socket_address:
        address: 0.0.0.0
        port_value: 443

    # ─────────────────────────────────────────────
    # [STEP 1] Listener Filters
    # 在"选哪条 Filter Chain"之前运行
    # 职责：读取连接元数据，写入 metadata 供后续选择使用
    # ─────────────────────────────────────────────
    listener_filters:

    - name: envoy.filters.listener.tls_inspector
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.listener.tls_inspector.v3.TlsInspector
        # 效果：读取 ClientHello，提取 SNI 和 ALPN
        # 提取结果自动写入连接 metadata，供 filter_chain_match 使用

    # ─────────────────────────────────────────────
    # [STEP 2] Filter Chain 列表
    # Envoy 根据 filter_chain_match 选择最匹配的一条
    # ─────────────────────────────────────────────
    filter_chains:

    # ── Chain 1：匹配 api.example.com 的 TLS + HTTP/2 流量 ──
    - filter_chain_match:
        # 这些条件来自 tls_inspector 写入的元数据
        transport_protocol: tls                    # 必须是 TLS
        server_names: ["api.example.com"]          # SNI 必须匹配
        application_protocols: ["h2", "http/1.1"]  # ALPN 必须匹配

      # TLS 在 transport_socket 层处理（Network Filter 之前）
      transport_socket:
        name: envoy.transport_sockets.tls
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
          common_tls_context:
            tls_certificates:
            - certificate_chain: { filename: /certs/api.crt }
              private_key:       { filename: /certs/api.key }

      # ─────────────────────────────────────────
      # [STEP 3] Network Filters
      # 处理解密后的明文字节流，串行执行
      # ─────────────────────────────────────────
      filters:

      # HTTP Connection Manager：把 L4 字节流升级为 L7 HTTP 处理
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
          stat_prefix: api_https
          codec_type: AUTO   # 自动识别 HTTP/1.1 或 HTTP/2

          # 路由配置（HCM 持有，router filter 使用）
          route_config:
            name: api_routes
            virtual_hosts:
            - name: api_backend
              domains: ["api.example.com"]
              routes:
              - match:  { prefix: /v1/user }
                route:  { cluster: user_service }
              - match:  { prefix: /v1/order }
                route:  { cluster: order_service }

          # ─────────────────────────────────────
          # [STEP 4] HTTP Filters（HCM 内部）
          # 对每个 HTTP 请求/响应串行执行
          # 注意：router 必须是最后一个
          # ─────────────────────────────────────
          http_filters:

          # 外部认证（先鉴权）
          - name: envoy.filters.http.ext_authz
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ext_authz.v3.ExtAuthz
              grpc_service:
                envoy_grpc:
                  cluster_name: auth_service

          # 全局限速（后限流）
          - name: envoy.filters.http.ratelimit
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ratelimit.v3.RateLimit
              domain: api_gateway
              rate_limit_service:
                grpc_service:
                  envoy_grpc:
                    cluster_name: ratelimit_service

          # 路由（必须最后）
          - name: envoy.filters.http.router
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router

    # ── Chain 2：所有其他 TLS 流量（兜底） ──
    - filter_chain_match:
        transport_protocol: tls   # 只要是 TLS，但 SNI 不匹配上面的
      transport_socket:
        # ... TLS 配置 ...
      filters:
      - name: envoy.filters.network.tcp_proxy
        typed_config:
          stat_prefix: fallback_tls
          cluster: default_backend

    # ── Chain 3：默认（无 match = 明文 TCP 兜底） ──
    - filters:
      - name: envoy.filters.network.tcp_proxy
        typed_config:
          stat_prefix: plaintext_tcp
          cluster: plaintext_backend
```

---

### 四、四个层级的职责对比表

```
┌──────────────────┬──────────────────┬────────────────────┬─────────────────────┐
│    层级           │   运行时机         │    看到什么          │    能做什么          │
├──────────────────┼──────────────────┼────────────────────┼─────────────────────┤
│ Listener Filter  │ 连接建立后，选链   │ 原始 TCP 字节       │ 提取 SNI/ALPN/IP    │
│                  │ 之前（最早）       │ （TLS 还没解密）    │ 写元数据；暂停/恢复  │
├──────────────────┼──────────────────┼────────────────────┼─────────────────────┤
│ Filter Chain     │ Listener Filter  │ 连接的元数据         │ 选择哪条 Chain       │
│ 选择             │ 完成之后           │ (SNI, ALPN, IP等)  │（最具体优先）        │
├──────────────────┼──────────────────┼────────────────────┼─────────────────────┤
│ Network Filter   │ 选链之后，每次    │ 明文字节流           │ 协议解析、TCP代理、  │
│ (L3/L4)         │ 有数据时           │ （TLS 已解密）      │ 统计收集、升入 L7   │
├──────────────────┼──────────────────┼────────────────────┼─────────────────────┤
│ HTTP Filter      │ HCM 解析出完整    │ HTTP Headers/Body  │ 认证、限速、路由、   │
│ (L7，HCM内)     │ HTTP 消息之后      │ Trailers/Status    │ 故障注入、改写       │
└──────────────────┴──────────────────┴────────────────────┴─────────────────────┘
```

---

### 五、Filter Chain 选择的"最具体优先"规则

```
假设有这些 filter_chain_match：

Chain 1: transport_protocol=tls, server_names=["api.example.com"]   ← 2个条件
Chain 2: transport_protocol=tls                                      ← 1个条件
Chain 3: (空，默认)                                                   ← 0个条件

来了一条 SNI=api.example.com 的 TLS 连接：
  ✅ Chain 1 匹配（2个条件都满足）
  ✅ Chain 2 匹配（1个条件满足）
  ✅ Chain 3 匹配（默认总是匹配）
  → 选 Chain 1（条件最多、最具体）

来了一条 SNI=other.example.com 的 TLS 连接：
  ❌ Chain 1 不匹配（SNI 不符）
  ✅ Chain 2 匹配
  ✅ Chain 3 匹配
  → 选 Chain 2

来了一条明文 TCP 连接：
  ❌ Chain 1 不匹配
  ❌ Chain 2 不匹配（transport_protocol 要求 tls）
  ✅ Chain 3 匹配（默认）
  → 选 Chain 3

来了一条明文 TCP 连接（没有 Chain 3 兜底）：
  ❌ 无匹配 → 连接被直接关闭 ⚠️
```

---

### 六、特殊场景：多个 Network Filter 串联

当多个 Network Filter 串联时，数据流方向如下：

```
下游客户端
    │ 读方向（入站数据）
    ▼
Network Filter 1  (postgres_proxy)
    │ onData() 解析 PG 协议，记录统计，字节流继续传递
    ▼
Network Filter 2  (tcp_proxy)
    │ onData() 转发字节流到上游
    ▼
上游 PostgreSQL

上游 PostgreSQL
    │ 写方向（返回数据）
    ▼
Network Filter 2  (tcp_proxy)
    │ onWrite() 将上游响应字节传给下游
    ▼
Network Filter 1  (postgres_proxy)
    │ onWrite() 解析响应（可选，有些 filter 不处理 write 方向）
    ▼
下游客户端

# 关键：读方向是从上到下（按 filters 列表顺序）
#       写方向是从下到上（反序）
```

**配置对应：**
```yaml
filters:
- name: envoy.filters.network.postgres_proxy   # 先（读方向先执行）
  typed_config: ...

- name: envoy.filters.network.tcp_proxy        # 后（读方向后执行，写方向先执行）
  typed_config: ...
```

---

### 七、HTTP Filters 的请求/响应方向

HTTP Filters 的顺序在请求和响应方向是**不同的**：

```
请求方向（下游 → 上游）：按配置顺序 1→2→3→router
响应方向（上游 → 下游）：按配置顺序反转 router→3→2→1

配置：
  http_filters:
  - ext_authz        ← 请求：第1个  响应：最后1个
  - ratelimit        ← 请求：第2个  响应：第2个（倒数）
  - router           ← 请求：第3个（最后）  响应：第1个

请求流：  client → [ext_authz] → [ratelimit] → [router] → upstream
响应流：  upstream → [router] → [ratelimit] → [ext_authz] → client
```

这个设计让每个 filter 可以在 `decodeHeaders()`（请求）和 `encodeHeaders()`（响应）中分别处理两个方向的逻辑。

---

### 总结一句话记忆

```
连接到达
  → [Listener Filter]  读元数据（SNI/IP/ALPN）        配置：listener_filters
  → [Chain 选择]       按元数据挑最匹配的链            配置：filter_chain_match
  → [Network Filter]   处理字节流，按顺序串行          配置：filter_chains[].filters
  → [HTTP Filter]      处理 HTTP 语义（仅 HCM 内）     配置：http_filters
  → [Router]           路由到 Cluster → 上游          配置：route_config（最后一个 http_filter）
```

---

*记录时间：2026-08-02 | 来源：01_introduction/03_arch_listeners.md*

---

## Q8: Envoy 配置文件的完整层级关系（洋葱模型）

**来源文档：** 综合所有配置章节

---

### 洋葱模型：从外到内

Bootstrap（根）
  └── static_resources├── listeners[]
        │├── address（端口绑定）
        │     ├── listener_filters[]    ← 最先跑，提取SNI/IP元数据
        │     └── filter_chains[]
        │           ├── filter_chain_match  ← 选链条件
        │           ├── transport_socket    ← TLS终止
        │           └── filters[]           ← Network Filter (L4)
        │                 └── http_connection_manager
        │                       ├── http_filters[]  ← HTTP Filter (L7)
        │                       │     └── router（最后）
        │                       └── route_config
        │                             └── virtual_hosts[]
        │                                   └── routes[]  ← 路径匹配→cluster名
        │
        └── clusters[]                ← 与listeners平级
              ├── health_checks
              ├── circuit_breakers
              ├── outlier_detection
              └── load_assignment
                    └── endpoints[]   ← 具体 IP:Port


```
╔══════════════════════════════════════════════════════════════════════╗
║  Bootstrap（启动配置，整个 yaml 的根）                                 ║
║  admin / stats_config / tracing / node                               ║
║                                                                      ║
║  ╔════════════════════════════════════════════════════════════════╗  ║
║  ║  static_resources                                              ║  ║
║  ║  （静态声明；动态等价物是 xDS: LDS/CDS/EDS/RDS/SDS）            ║  ║
║  ║                                                                ║  ║
║  ║  ┌──────────────────────────────────┐                         ║  ║
║  ║  │  Listeners（流量入口）            │                         ║  ║
║  ║  │  address: 0.0.0.0:443           │                         ║  ║
║  ║  │                                  │                         ║  ║
║  ║  │  ┌────────────────────────────┐  │                         ║  ║
║  ║  │  │  Listener Filters          │  │                         ║  ║
║  ║  │  │  （最先运行，读连接元数据）  │  │                         ║  ║
║  ║  │  │  tls_inspector             │  │                         ║  ║
║  ║  │  │  original_dst              │  │                         ║  ║
║  ║  │  └────────────────────────────┘  │                         ║  ║
║  ║  │             ↓ 选链               │                         ║  ║
║  ║  │  ┌────────────────────────────┐  │                         ║  ║
║  ║  │  │  Filter Chain              │  │                         ║  ║
║  ║  │  │  filter_chain_match: SNI   │  │                         ║  ║
║  ║  │  │  transport_socket: TLS     │  │                         ║  ║
║  ║  │  │                            │  │                         ║  ║
║  ║  │  │  ┌──────────────────────┐  │  │                         ║  ║
║  ║  │  │  │  Network Filters      │  │  │                         ║  ║
║  ║  │  │  │  （L4 字节流处理）    │  │  │                         ║  ║
║  ║  │  │  │                      │  │  │                         ║  ║
║  ║  │  │  │  ┌────────────────┐  │  │  │                         ║  ║
║  ║  │  │  │  │  HTTP Conn Mgr │  │  │  │                         ║  ║
║  ║  │  │  │  │  （升入 L7）    │  │  │  │                         ║  ║
║  ║  │  │  │  │                │  │  │  │                         ║  ║
║  ║  │  │  │  │  ┌──────────┐  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │HTTP Filter│  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │  Chain    │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │ext_authz  │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │ratelimit  │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │fault      │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │  ┌──────┐ │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │  │Router│ │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │  │  ↓   │ │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │  │Route │ │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │  │Config│ │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  │  └──────┘ │  │  │  │  │                         ║  ║
║  ║  │  │  │  │  └──────────┘  │  │  │  │                         ║  ║
║  ║  │  │  │  └────────────────┘  │  │  │                         ║  ║
║  ║  │  │  └──────────────────────┘  │  │                         ║  ║
║  ║  │  └────────────────────────────┘  │                         ║  ║
║  ║  └──────────────────────────────────┘                         ║  ║
║  ║                                                                ║  ║
║  ║  ┌──────────────────────────────────┐                         ║  ║
║  ║  │  Clusters（上游服务定义）          │                         ║  ║
║  ║  │  ┌────────────────────────────┐  │                         ║  ║
║  ║  │  │  Health Checks             │  │                         ║  ║
║  ║  │  │  Circuit Breakers          │  │                         ║  ║
║  ║  │  │  Outlier Detection         │  │                         ║  ║
║  ║  │  │  Load Balancing Policy     │  │                         ║  ║
║  ║  │  │  ┌──────────────────────┐  │  │                         ║  ║
║  ║  │  │  │  Endpoints (EDS)     │  │  │                         ║  ║
║  ║  │  │  │  10.0.0.1:8080       │  │  │                         ║  ║
║  ║  │  │  │  10.0.0.2:8080       │  │  │                         ║  ║
║  ║  │  │  └──────────────────────┘  │  │                         ║  ║
║  ║  │  └────────────────────────────┘  │                         ║  ║
║  ║  └──────────────────────────────────┘                         ║  ║
║  ╚════════════════════════════════════════════════════════════════╝  ║
╚══════════════════════════════════════════════════════════════════════╝
```

---

### 配置文件的 YAML 骨架（层级与洋葱一一对应）

```yaml
# ══════════════════════════════════════════════
# 第 1 层：Bootstrap 根配置
# ══════════════════════════════════════════════
admin:
  address:
    socket_address: { address: 127.0.0.1, port_value: 9901 }

node:
  id: my-envoy
  cluster: my-cluster

stats_config:
  use_all_default_tags: true

static_resources:

  # ════════════════════════════════════════════
  # 第 2 层：Listeners（流量入口）
  # ════════════════════════════════════════════
  listeners:
  - name: https_listener
    address:
      socket_address: { address: 0.0.0.0, port_value: 443 }

    # ══════════════════════════════════════════
    # 第 3 层：Listener Filters
    # 最先执行，提取连接元数据
    # ══════════════════════════════════════════
    listener_filters:
    - name: envoy.filters.listener.tls_inspector    # 提取 SNI + ALPN
    - name: envoy.filters.listener.original_dst     # 提取原始目标 IP

    # ══════════════════════════════════════════
    # 第 4 层：Filter Chains（可以有多条）
    # 每条有自己的匹配条件和 filter 列表
    # ══════════════════════════════════════════
    filter_chains:

    - filter_chain_match:                 # ← 第 4a 层：匹配条件
        transport_protocol: tls
        server_names: ["api.example.com"]
        application_protocols: ["h2"]

      transport_socket:                   # ← 第 4b 层：TLS 终止（在 network filter 之前）
        name: envoy.transport_sockets.tls
        typed_config:
          "@type": ...DownstreamTlsContext
          common_tls_context:
            tls_certificates:
            - certificate_chain: { filename: /certs/server.crt }
              private_key:       { filename: /certs/server.key }

      # ════════════════════════════════════════
      # 第 5 层：Network Filters（L4，字节流）
      # 串联执行，按列表顺序
      # ════════════════════════════════════════
      filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": ...HttpConnectionManager
          stat_prefix: api_https
          codec_type: AUTO

          # ══════════════════════════════════════
          # 第 6 层：HTTP Filters（L7，仅 HCM 内）
          # 请求方向：顺序执行；响应方向：逆序执行
          # ══════════════════════════════════════
          http_filters:
          - name: envoy.filters.http.ext_authz      # 认证（最先）
          - name: envoy.filters.http.ratelimit       # 限速
          - name: envoy.filters.http.fault           # 故障注入（测试用）
          - name: envoy.filters.http.router          # 路由（必须最后）

          # ════════════════════════════════════════
          # 第 7 层：Route Config（HCM 持有，router 使用）
          # ════════════════════════════════════════
          route_config:
            virtual_hosts:

            # ══════════════════════════════════════
            # 第 8 层：Virtual Host（域名匹配）
            # ══════════════════════════════════════
            - name: api_vhost
              domains: ["api.example.com"]

              # ════════════════════════════════════
              # 第 9 层：Routes（路径匹配 → 动作）
              # ════════════════════════════════════
              routes:
              - match:
                  prefix: /v1/user
                  headers:
                  - name: x-version
                    exact_match: "v2"
                route:                    # 转发到上游 cluster
                  cluster: user_service_v2
                  timeout: 30s
                  retry_policy:
                    retry_on: 5xx
                    num_retries: 3

              - match: { prefix: /v1/ }
                route: { cluster: api_backend }

  # ════════════════════════════════════════════
  # 第 2 层（并列）：Clusters（上游服务定义）
  # 与 listeners 平级，在 static_resources 下
  # ════════════════════════════════════════════
  clusters:
  - name: user_service_v2
    type: EDS                             # 服务发现类型

    # ══════════════════════════════════════════
    # 第 3 层（Cluster 内）：健康、熔断、负载均衡策略
    # ══════════════════════════════════════════
    health_checks:
    - http_health_check: { path: /health }
      timeout: 5s
      interval: 10s

    circuit_breakers:
      thresholds:
      - max_connections: 1000
        max_requests: 5000

    outlier_detection:
      consecutive_5xx: 5
      interval: 10s

    lb_policy: ROUND_ROBIN

    # ════════════════════════════════════════
    # 第 4 层（Cluster 内）：Endpoints（具体实例）
    # ════════════════════════════════════════
    load_assignment:
      cluster_name: user_service_v2
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address: { address: 10.0.0.1, port_value: 8080 }
        - endpoint:
            address:
              socket_address: { address: 10.0.0.2, port_value: 8080 }
```

---

### 每层的核心问题与对应字段

```
┌──────┬──────────────────────┬────────────────────────┬───────────────────────┐
│ 层级 │  核心问题             │  YAML 字段              │  动态等价（xDS）       │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  1   │ Envoy 怎么启动？      │ admin / node / stats   │ 无（Bootstrap 是静态） │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  2   │ 监听哪个端口？        │ listeners[].address     │ LDS                   │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  3   │ 连接是什么类型？      │ listener_filters[]      │ 随 LDS 下发           │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  4   │ 用哪条处理链？        │ filter_chain_match      │ 随 LDS 下发           │
│      │ 要不要 TLS？         │ transport_socket        │ SDS（证书部分）        │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  5   │ L4 如何处理字节流？   │ filters[network]        │ 随 LDS 下发           │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  6   │ L7 如何处理 HTTP？    │ http_filters[]          │ 随 LDS 下发           │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  7   │ 请求路由到哪？        │ route_config            │ RDS                   │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  8   │ 哪个域名？            │ virtual_hosts[].domains │ VHDS（增量）          │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│  9   │ 哪个路径？路由策略？  │ routes[].match/route    │ RDS                   │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│ 10   │ 上游服务在哪里？      │ clusters[]              │ CDS                   │
├──────┼──────────────────────┼────────────────────────┼───────────────────────┤
│ 11   │ 实例的 IP 是什么？    │ load_assignment         │ EDS                   │
└──────┴──────────────────────┴────────────────────────┴───────────────────────┘
```

---

### Listeners 和 Clusters 的关系

这两个是平级的，但他们之间通过 **Cluster 名字** 连接：

```
Listeners（流量入口，接收请求）        Clusters（上游出口，转发请求）
        │                                      │
        │   route: cluster: user_service ───▶  │  name: user_service
        │                                      │
        │         路由配置中写的                 │  Cluster 定义中写的
        │         cluster 名字字符串              │  name 字符串
        │         是唯一的连接纽带               │
        └──────────────────────────────────────┘

                    两侧都是在 static_resources 下平级定义
                    通过名字字符串引用，运行时 Envoy 将其关联起来
```

---

*记录时间：2026-08-02 | 来源：综合配置文档*

---

## Q9: x-request-id 和 traceparent 有冲突吗？使用 OTel SDK 能从 Envoy 获取 trace 信息吗？

**来源文档：** `01_introduction/06_arch_observability.md`

---

### 先搞清楚两者的本质区别

这是最关键的一点：**它们根本不是同一类东西**，所以不存在冲突。

```
x-request-id（Envoy 的东西）        traceparent（W3C 标准）
─────────────────────────────        ──────────────────────────────────
用途：Envoy 内部日志关联 ID          用途：分布式追踪上下文传播
格式：UUID                           格式：00-{trace-id}-{span-id}-{flags}
示例：a1b2c3d4-e5f6-...              示例：00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
谁生成：Envoy 自动生成                谁生成：最上游的 tracer（Envoy 或 SDK）
作用范围：关联同一请求的所有日志行     作用范围：跨服务构建完整调用链
本质：日志关联键                      本质：追踪上下文载体（含 trace-id、span-id、采样标志）
```

**关键结论：`x-request-id` 不是 trace ID，它只是一个 UUID 用来把同一个请求的多条日志行串起来。真正的分布式 trace 上下文是 `traceparent`。**

---

### 不同 tracer 使用不同的 header

Envoy 支持多种追踪提供者，每种用不同的 header 传播 trace context：

```
┌─────────────────────┬──────────────────────────────────────┬─────────────────┐
│  提供者              │  传播用的 Header                       │  OTel SDK 兼容  │
├─────────────────────┼──────────────────────────────────────┼─────────────────┤
│ OpenTelemetry       │ traceparent, tracestate (W3C 标准)    │ ✅ 原生兼容      │
├─────────────────────┼──────────────────────────────────────┼─────────────────┤
│ Zipkin (B3)         │ x-b3-traceid, x-b3-spanid,           │ ⚠️ 需配置B3传播器│
│                     │ x-b3-parentspanid, x-b3-sampled      │                 │
├─────────────────────┼──────────────────────────────────────┼─────────────────┤
│ Jaeger              │ uber-trace-id                         │ ⚠️ 需配置传播器  │
├─────────────────────┼──────────────────────────────────────┼─────────────────┤
│ Datadog             │ x-datadog-trace-id, x-datadog-parent-id│ ⚠️ 需配置传播器│
├─────────────────────┼──────────────────────────────────────┼─────────────────┤
│ AWS X-Ray           │ x-amzn-trace-id                      │ ⚠️ 需配置传播器  │
└─────────────────────┴──────────────────────────────────────┴─────────────────┘

所有提供者都会额外维护 x-request-id（Envoy 的日志关联 ID，与上面独立）
```

---

### 三种组合场景

#### 场景一：Envoy 配置 OTel tracer + 服务使用 OTel SDK ✅ 最佳实践

```
外部请求 (无 traceparent)
        │
        ▼
  ┌─────────────┐
  │   Envoy      │  ← 配置了 envoy.tracers.opentelemetry
  │              │
  │  ① 生成新的 trace context：
  │    traceparent: 00-[新traceID]-[envoy的spanID]-01
  │    x-request-id: [UUID]（独立生成，用于日志）
  │              │
  │  ② 向 OTLP Collector 上报 Envoy 的 span
  └──────┬───────┘
         │ 转发请求，携带 traceparent + x-request-id
         ▼
  ┌─────────────┐
  │  Your Service│  ← 使用 OTel SDK (W3C 传播器)
  │              │
  │  ① SDK 读取 traceparent，提取 trace context
  │    trace-id = 与 Envoy 相同 ← 关键：同一个 trace
  │    parent-span-id = Envoy 的 span-id
  │  ② 创建子 span
  │  ③ 业务逻辑执行完后，向 OTLP Collector 上报
  └─────────────┘

结果：Jaeger/Tempo 中看到一条完整 trace：
  Envoy (proxy) span
  └── Your Service span  ← 父子关系清晰
```

**这种场景完全正常，两者读写同一个 `traceparent` header，共享同一个 trace-id。**

---

#### 场景二：Envoy 未配置 tracer + 服务使用 OTel SDK ⚠️ 缺少代理层

```
外部请求 (无 traceparent)
        │
        ▼
  ┌─────────────┐
  │   Envoy      │  ← 没有配置 tracing
  │              │
  │  只生成 x-request-id（日志关联用）
  │  不生成也不修改 traceparent
  └──────┬───────┘
         │ 转发请求，携带 x-request-id，无 traceparent
         ▼
  ┌─────────────┐
  │  Your Service│  ← OTel SDK
  │              │
  │  没有收到 traceparent → SDK 自己创建新 trace
  │  这个 trace 里没有 Envoy 的 span
  └─────────────┘

结果：trace 里只有服务自己的 span，看不到 Envoy 这一跳的延迟/状态
      x-request-id 可以用来关联 Envoy 的访问日志，但和 trace 是两套系统
```

---

#### 场景三：Envoy 配置 Zipkin tracer + 服务使用默认 OTel SDK ❌ 会断链

```
  ┌─────────────┐
  │   Envoy      │  ← 配置了 Zipkin tracer
  │              │
  │  设置 B3 headers：
  │    x-b3-traceid: abc123
  │    x-b3-spanid:  def456
  │    x-b3-sampled: 1
  └──────┬───────┘
         │
         ▼
  ┌─────────────┐
  │  Your Service│  ← OTel SDK，默认只读 W3C traceparent
  │              │
  │  没有 traceparent → 自己创建新 trace（不同的 trace-id！）
  │  B3 headers 被忽略
  └─────────────┘

结果：trace 断裂！Envoy spans 和服务 spans 是两条不相关的 trace
      在 Jaeger 里根本看不出它们是同一个请求
```

**解决方法：** 给 OTel SDK 加 B3 传播器：

```python
# Python 示例
from opentelemetry.propagators.b3 import B3MultiFormat
from opentelemetry.propagate import set_global_textmap

set_global_textmap(B3MultiFormat())  # 读/写 B3 headers

# 或者同时支持 W3C 和 B3（推荐过渡期使用）
from opentelemetry.propagators.composite import CompositePropagator
from opentelemetry.propagators.b3 import B3MultiFormat
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

set_global_textmap(CompositePropagator([
    TraceContextTextMapPropagator(),  # W3C
    B3MultiFormat(),                  # B3 (Zipkin/Jaeger)
]))
```

---

### Envoy 配置 OTel tracer（完整配置）

```yaml
# bootstrap 全局 tracing 配置
tracing:
  provider:
    name: envoy.tracers.opentelemetry
    typed_config:
      "@type": type.googleapis.com/envoy.config.trace.v3.OpenTelemetryConfig
      # 发送 spans 到 OTLP Collector
      grpc_service:
        envoy_grpc:
          cluster_name: opentelemetry_collector
      service_name: my-envoy-proxy     # 在 trace 里显示的服务名

# HCM 里开启 tracing（每个 listener 需要单独配置）
- name: envoy.filters.network.http_connection_manager
  typed_config:
    tracing:
      # 采样率 100%（生产建议降低）
      random_sampling:
        value: 100.0
      # 将重要信息加到 span 的 attributes 中
      custom_tags:
      - tag: http.request_id
        request_header:
          name: x-request-id        # 把 x-request-id 也加到 span 里，方便日志关联
      - tag: upstream.cluster
        metadata:
          kind: { host: {} }
          metadata_key:
            key: envoy.cluster_name

---
# 需要一个指向 OTLP Collector 的 cluster
clusters:
- name: opentelemetry_collector
  type: STRICT_DNS
  typed_extension_protocol_options:
    envoy.extensions.upstreams.http.v3.HttpProtocolOptions:
      "@type": type.googleapis.com/envoy.extensions.upstreams.http.v3.HttpProtocolOptions
      explicit_http_config:
        http2_protocol_options: {}   # OTLP gRPC 需要 HTTP/2
  load_assignment:
    cluster_name: opentelemetry_collector
    endpoints:
    - lb_endpoints:
      - endpoint:
          address:
            socket_address:
              address: otel-collector.monitoring.svc
              port_value: 4317
```

---

### x-request-id 和 traceparent 如何配合使用

虽然它们不冲突，但可以在访问日志里把两者关联起来，方便调试：

```yaml
# 访问日志格式，同时记录两者
access_log:
- name: envoy.access_loggers.file
  typed_config:
    path: /dev/stdout
    json_format:
      request_id: "%REQ(X-REQUEST-ID)%"           # Envoy UUID（日志关联）
      trace_id: "%REQ(TRACEPARENT)%"               # W3C trace context
      upstream_cluster: "%UPSTREAM_CLUSTER%"
      duration_ms: "%DURATION%"
      response_code: "%RESPONSE_CODE%"
      response_flags: "%RESPONSE_FLAGS%"
```

**这样一条访问日志同时包含：**
- `request_id`：可以在 Envoy 所有日志中搜这个 UUID，找到同一请求的所有日志行
- `trace_id`：可以在 Jaeger/Tempo 中搜这个 trace-id，看完整调用链

---

### 总结

```
x-request-id：Envoy 的日志关联 ID
  ├── Envoy 自动生成 UUID
  ├── 用于把同一请求的多条日志行关联起来
  ├── 不是 trace ID，不用于分布式追踪上下文传播
  └── 所有 tracing provider 配置下都存在，互不影响

traceparent（W3C）：分布式追踪上下文
  ├── 由最上游的 tracer 生成（Envoy 或第一个服务）
  ├── 包含 trace-id（128位）、span-id（64位）、采样标志
  ├── 沿调用链逐跳传播，每跳创建子 span
  └── OTel SDK 默认读写这个 header

OTel SDK + Envoy 是否兼容？
  ✅ Envoy OTel tracer  + OTel SDK（W3C 传播器）→ 完美配合，同一 trace
  ⚠️ Envoy 无 tracer   + OTel SDK               → 服务有 trace，缺 Envoy span
  ❌ Envoy Zipkin/Jaeger + OTel SDK（只有W3C）   → trace 断裂，需加 B3 传播器
```

---

*记录时间：2026-08-02 | 来源：01_introduction/06_arch_observability.md*

---

## Q10: 既然 OTel 能关联日志和 trace，为什么 Envoy 还要 x-request-id？配置 OTel 后能直接用 trace-id 关联日志吗？

**来源文档：** `01_introduction/06_arch_observability.md`

---

### 核心原因：采样（Sampling）

这是最本质的原因。

```
生产环境的 tracing 采样率通常是 1%~5%：

请求 1   → 被采样 ✅ → 有 trace-id → 日志可以关联到 trace
请求 2   → 未采样 ❌ → 没有 trace-id → 日志怎么关联？
请求 3   → 未采样 ❌ → 没有 trace-id → 日志怎么关联？
...
请求 100 → 被采样 ✅ → 有 trace-id
```

`x-request-id` 是**无条件生成**的，不受采样率影响。
只要有请求，就有 x-request-id，日志永远可以被关联。

如果完全依赖 trace-id 做日志关联，99% 的请求出问题时你就找不到对应的日志。

---

### 其他补充原因

**1. x-request-id 早于 OTel 存在**

Envoy 2016年诞生，OTel 2019年才合并(OpenTracing + OpenCensus)。x-request-id 是那个时代的实用解法。

**2. 不依赖追踪基础设施**

很多小型部署没有 Jaeger/Tempo，但日志关联是基本需求。x-request-id 零依赖，任何场景都能用。

**3. 传播链路断裂的兜底**

```
Service A (有 OTel) → Service B (没有 OTel) → Service C (有 OTel)

traceparent 经过 B 时被丢弃，A 和 C 的 span 断裂
但 x-request-id 是 Envoy 设置的，无论服务有没有 OTel SDK 都会被转发
→ 日志层面的关联仍然完整
```

---

### 配置 OTel 后，可以用 trace-id 关联日志吗？

**可以，而且有两种方案：**

---

#### 方案一：在访问日志里直接输出 traceparent（简单）

```yaml
access_log:
- name: envoy.access_loggers.file
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.access_loggers.file.v3.FileAccessLog
    path: /dev/stdout
    json_format:
      # 同时保留两个 ID，各司其职
      request_id:  "%REQ(x-request-id)%"    # 无条件存在，用于基础日志关联
      traceparent: "%REQ(traceparent)%"      # 有 trace 时的关联键
      # 也可以只取 trace-id 部分（traceparent 的第2段）
      # traceparent 格式: 00-{32位traceID}-{16位spanID}-{flags}
      method:      "%REQ(:METHOD)%"
      path:        "%REQ(:PATH)%"
      status:      "%RESPONSE_CODE%"
      duration_ms: "%DURATION%"
      upstream:    "%UPSTREAM_CLUSTER%"
      flags:       "%RESPONSE_FLAGS%"
```

日志输出效果：
```json
{
  "request_id":  "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
  "method": "GET",
  "path": "/api/user/1",
  "status": 200,
  "duration_ms": 42
}
```

用 Grafana Loki 查询时，同时两种方式都能找到日志：
```
# 通过 request-id（所有请求都有）
{app="envoy"} | json | request_id="a1b2c3d4-..."

# 通过 trace-id（被采样的请求）
{app="envoy"} | json | traceparent=~".*4bf92f3577b34da6a3ce929d0e0e4736.*"
```

---

#### 方案二：使用 OTel Access Logger（最强关联，推荐）

Envoy 有一个专用的 OTel 访问日志插件 `envoy.access_loggers.open_telemetry`，它把访问日志作为 **OTel Log Records** 发给 Collector，并自动附加 trace context（span-id、trace-id）。

这样在 Grafana 中，一条 trace 可以直接钻取（drill down）到对应的日志行。

```yaml
# HCM 配置
- name: envoy.filters.network.http_connection_manager
  typed_config:
    tracing:
      provider:
        name: envoy.tracers.opentelemetry   # ① 先配置 OTel tracer
        # ...

    access_log:
    - name: envoy.access_loggers.open_telemetry   # ② 再配置 OTel 访问日志
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.access_loggers.open_telemetry.v3.OpenTelemetryAccessLogConfig
        common_config:
          log_name: envoy-access-log
          grpc_service:
            envoy_grpc:
              cluster_name: otel_collector   # 与 tracing 发往同一个 Collector
        # 要写入日志的字段（OTel LogRecord attributes）
        attributes:
          values:
          - key: http.method
            value:
              string_value: "%REQ(:METHOD)%"
          - key: http.url
            value:
              string_value: "%REQ(:PATH)%"
          - key: http.status_code
            value:
              string_value: "%RESPONSE_CODE%"
          - key: envoy.upstream_cluster
            value:
              string_value: "%UPSTREAM_CLUSTER%"
          - key: envoy.request_id        # 仍然保留 x-request-id
            value:
              string_value: "%REQ(x-request-id)%"
```

**工作原理：**
```
请求到达 Envoy
│
├── OTel Tracer 创建 span（含 trace-id）
│
├── 业务处理完成
│
└── OTel Access Logger 发送日志到 Collector：
      LogRecord {
        trace_id:  "4bf92f3577b34da6a3ce929d0e0e4736"   ← 自动注入！
        span_id:   "00f067aa0ba902b7"                    ← 自动注入！
        body:      "GET /api/user/1 200 42ms"
        attributes: { http.method=GET, http.status_code=200, ... }
      }
```

**Collector 收到后转发给 Loki（日志存储）：**

```
Loki 存储的日志条目自动带 trace-id 和 span-id label
→ 在 Grafana Tempo 看 trace 时，可以直接点击 "相关日志" 跳转到 Loki
→ 在 Grafana Loki 看日志时，可以直接点击 trace-id 跳转到 Tempo
→ 完美的日志-追踪双向关联
```

---

### 三种方案对比

```
┌────────────────────┬──────────────────┬────────────────────┬────────────────────┐
│  方案               │  配置复杂度       │  覆盖率              │  关联能力           │
├────────────────────┼──────────────────┼────────────────────┼────────────────────┤
│ 只用 x-request-id  │ 零（默认就有）    │ 100%请求           │ 只关联日志行，       │
│                    │                  │                    │ 无法关联到 trace    │
├────────────────────┼──────────────────┼────────────────────┼────────────────────┤
│ 日志里加 traceparent│ 低（改日志格式）  │ 被采样的请求有       │ 日志→trace 单向关联  │
│                    │                  │ trace-id，其余无    │ 需手动搜索          │
├────────────────────┼──────────────────┼────────────────────┼────────────────────┤
│ OTel Access Logger │ 中（需配 tracer  │ 被采样的请求        │ 双向自动关联，       │
│                    │ + access logger  │ 完整关联；未采样    │ Grafana 一键跳转    │
│                    │ + Collector）    │ 有日志但无 trace   │ 最佳体验            │
└────────────────────┴──────────────────┴────────────────────┴────────────────────┘
```

---

### 推荐做法（三层并存）

```yaml
json_format:
  # 第一层：x-request-id（100%覆盖，最基础的日志关联）
  request_id: "%REQ(x-request-id)%"

  # 第二层：traceparent（被采样的请求，可关联到 trace）
  trace_context: "%REQ(traceparent)%"

  # 业务字段
  method: "%REQ(:METHOD)%"
  status: "%RESPONSE_CODE%"
  ...

# 同时配置 OTel Access Logger（可选，需要 Collector 基础设施）
# 实现自动双向关联
```

**两个 ID 分工：**
- `x-request-id`：出问题时"先找日志"的入口，100%可用
- `traceparent / trace-id`：找到日志后"深入调用链"的工具，采样率控制覆盖范围

---

*记录时间：2026-08-02 | 来源：01_introduction/06_arch_observability.md*

---

## Q11: 一个请求在 Envoy 中经历哪 11 个阶段？（Life of a Request 可视化）

**来源文档：** `01_introduction/09_life_of_a_request.md`

---

### 全流程图（下游→上游→下游）

```
下游客户端
    │
    │ TCP 连接 + TLS ClientHello
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 1: Listener TCP Accept                                      ║
║  ListenerManager → ActiveTcpListener::onAccept()                 ║
║  选定 Worker Thread，连接绑定到该 Worker 直到生命周期结束          ║
╚══════════════════════════════════════════════════════════════════╝
    │
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 2: Listener Filter Chain + Network Filter Chain 匹配        ║
║  tls_inspector 读取 ClientHello → 提取 SNI + ALPN                 ║
║  按"最具体优先"原则选中一条 Filter Chain                          ║
╚══════════════════════════════════════════════════════════════════╝
    │
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 3: TLS Transport Socket 解密（下游侧）                       ║
║  SslSocket::doRead() 执行 TLS 握手，输出明文字节流                 ║
║  全程非阻塞，事件驱动                                             ║
╚══════════════════════════════════════════════════════════════════╝
    │ 明文字节流
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 4: Network Filter Chain 处理（L4）                          ║
║  Network::FilterManagerImpl 实例化各 filter                       ║
║  ReadFilter::onData() 串行处理字节流                               ║
║  HCM 是最后一个（也是最重要的）Network Filter                     ║
╚══════════════════════════════════════════════════════════════════╝
    │ 字节流交给 HCM
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 5: HTTP/2 Codec 解码（下游侧）                              ║
║  基于 nghttp2，将 TCP 字节流解复用为独立 Stream                    ║
║  统一抽象：HTTP/1.1 / HTTP/2 / HTTP/3 对上层接口相同              ║
╚══════════════════════════════════════════════════════════════════╝
    │ HTTP Stream（Headers/Data/Trailers）
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 6: HTTP Filter Chain 处理（L7）                             ║
║  StreamDecoderFilter::decodeHeaders() 串行处理                    ║
║  ext_authz → ratelimit → fault → router（顺序执行）               ║
║  router::decodeHeaders() 触发路由选择                             ║
║  向 ClusterManager 请求连接池 → 构建 UpstreamRequest              ║
╚══════════════════════════════════════════════════════════════════╝
    │ 路由决策：选中 Cluster
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 7: 负载均衡                                                  ║
║  从 Cluster 的端点列表中选一个 Upstream Host                       ║
║  算法：加权轮询 / Maglev / 最少请求 / 随机                         ║
║  检查连接池 → 可用则复用，不可用则新建（受熔断限制）               ║
╚══════════════════════════════════════════════════════════════════╝
    │ 选定 Upstream Host + 连接池
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 8: HTTP/2 Codec 编码（上游侧）                              ║
║  将内部 HTTP 抽象序列化为 HTTP/2 帧                               ║
║  与同一连接的其他 Stream 多路复用（阶段5的逆操作）                 ║
╚══════════════════════════════════════════════════════════════════╝
    │ HTTP/2 帧
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 9: TLS Transport Socket 加密（上游侧）                       ║
║  与阶段3对称，对上游连接加密                                       ║
║  上游 Cluster 配置指定 transport socket                           ║
╚══════════════════════════════════════════════════════════════════╝
    │ 加密字节流 → 上游服务
    │
    │ ═══════════════ 上游处理中 ════════════════
    │
    │ 上游响应（逆向路径）
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 10: 响应路径 + HTTP 生命周期管理                             ║
║  响应经 HTTP/Network Filter 反向流回下游                           ║
║  StreamEncoderFilter::encodeHeaders() 逆序执行                    ║
║  更新端点异常检测状态（outlier detection）                         ║
║  流销毁：HTTP/2 两侧 END_STREAM + 2xx；HTTP/1 响应完成即销毁       ║
╚══════════════════════════════════════════════════════════════════╝
    │ 响应到达下游
    ▼
╔══════════════════════════════════════════════════════════════════╗
║  阶段 11: 请求后处理                                               ║
║  ① 统计信息更新（批处理→主线程定期写入 statsd 等）                 ║
║  ② 访问日志写入                                                   ║
║  ③ 追踪 Span 完成并上报                                          ║
╚══════════════════════════════════════════════════════════════════╝

下游客户端收到响应
```

---

### 11 个阶段总览表

```
┌──────┬─────────────────────────────┬──────────────────┬─────────────────────────────────┐
│ 阶段 │  名称                        │  层级            │  关键动作                        │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  1   │ Listener TCP Accept          │ 网络层           │ 接受连接，绑定 Worker Thread     │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  2   │ Listener Filter + 链选择     │ L4 元数据        │ 读 SNI/ALPN，选 Filter Chain    │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  3   │ TLS 解密（下游）             │ 传输层           │ TLS 握手，输出明文字节流         │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  4   │ Network Filter Chain         │ L4 字节流        │ 协议解析/统计，传给 HCM         │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  5   │ HTTP/2 Codec 解码（下游）    │ L7 升级          │ 字节流→Stream，统一协议抽象      │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  6   │ HTTP Filter Chain            │ L7 处理          │ 认证/限速/故障注入，路由决策     │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  7   │ 负载均衡                     │ 集群管理         │ 选 Host，检查/创建连接池         │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  8   │ HTTP/2 Codec 编码（上游）    │ L7→字节流        │ Stream→帧，与其他请求多路复用    │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│  9   │ TLS 加密（上游）             │ 传输层           │ 明文字节→加密，发给上游          │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│ 10   │ 响应路径 + 生命周期管理      │ 全层逆向         │ 响应反向流回，流销毁条件判断     │
├──────┼─────────────────────────────┼──────────────────┼─────────────────────────────────┤
│ 11   │ 请求后处理                   │ 观测层           │ 统计/访问日志/Trace Span 上报   │
└──────┴─────────────────────────────┴──────────────────┴─────────────────────────────────┘
```

---

### 请求路径 vs 响应路径的对称性

```
请求方向（→）                     响应方向（←）
─────────────────                ─────────────────
1. TCP Accept                    11. 请求后处理
2. Listener Filter/选链           10. 响应路径管理
3. TLS 解密（下游）               ←→  9. TLS 加密（上游）
4. Network Filter（顺序）         ←→  4. Network Filter（逆序）
5. HTTP/2 解码（下游）            ←→  8. HTTP/2 编码（上游）
6. HTTP Filter（decodeXxx顺序）   ←→  6. HTTP Filter（encodeXxx逆序）
7. 负载均衡                       ←→  7. (异常检测状态更新)
```

**关键规则：**
- 请求阶段3~9 在响应时**完全镜像对称**
- HTTP Filter 请求方向：`ext_authz → ratelimit → router`
- HTTP Filter 响应方向：`router → ratelimit → ext_authz`（反向）
- Network Filter 响应方向同样反向执行

---

### 各阶段对应的配置位置

```
阶段 1  → listeners[].address（端口绑定）
阶段 2  → listeners[].listener_filters[]（tls_inspector）
          listeners[].filter_chains[].filter_chain_match（选链条件）
阶段 3  → filter_chains[].transport_socket（TLS 证书配置）
阶段 4  → filter_chains[].filters[]（network filters 列表）
阶段 5  → HCM 的 codec_type: AUTO（HTTP/2 codec 自动选择）
阶段 6  → HCM 的 http_filters[]（认证/限速/路由filter列表）
          HCM 的 route_config（路由规则）
阶段 7  → clusters[].lb_policy（负载均衡算法）
          clusters[].circuit_breakers（熔断配置）
阶段 8  → clusters[].http2_protocol_options（上游 HTTP/2）
阶段 9  → clusters[].transport_socket（上游 TLS 配置）
阶段 10 → （内部流管理，无直接配置，受 codec_type 影响）
阶段 11 → HCM 的 access_log（访问日志）
          bootstrap 的 tracing（追踪配置）
          bootstrap 的 stats_sinks（统计 sink）
```

---

### 哪些阶段可能导致请求失败？

```
阶段 2  → 无匹配 Filter Chain → 连接直接关闭（静默！）
阶段 3  → TLS 握手失败 → 连接关闭（证书无效/SNI 不匹配）
阶段 6  → ext_authz 返回 403 → 直接响应，不继续
          ratelimit 返回 429 → 直接响应，不继续
          router 找不到路由 → 404
阶段 7  → 无健康 Host → 503 Service Unavailable
          熔断触发（连接数/并发请求超限）→ 503 + x-envoy-overloaded
          连接池创建失败 → 503
阶段 9  → 上游 TLS 握手失败 → 502 Bad Gateway
阶段 10 → 请求超时 → 504 Gateway Timeout
          上游 stream reset → 502
          重试耗尽 → 最后一次上游响应的错误码

# 响应码 + %RESPONSE_FLAGS% 访问日志字段可以快速定位失败发生在哪个阶段
```

常见 `RESPONSE_FLAGS` 对应的阶段：

| 标志 | 含义 | 对应阶段 |
|------|------|----------|
| `NR` | No Route found | 阶段 6 |
| `UH` | No healthy upstream | 阶段 7 |
| `UO` | Upstream overflow (熔断) | 阶段 7 |
| `UT` | Upstream request timeout | 阶段 10 |
| `UR` | Upstream remote reset | 阶段 10 |
| `UC` | Upstream connection failure | 阶段 9 |
| `RL` | Rate limited | 阶段 6 |
| `UAEX` | Unauthorized (ext_authz) | 阶段 6 |

---

*记录时间：2026-08-02 | 来源：01_introduction/09_life_of_a_request.md*

---

## Q12: Docker 启动的两个端口分别是什么作用？

**来源文档：** `02_getting_started/02_quick_start_run.md`

---

```bash
docker run --rm -it -p 9901:9901 -p 10000:10000 envoyproxy/envoy:v1.40.0
```

### 端口对比

```
┌──────────────┬─────────────────────────────────┬──────────────────────────────────┐
│   端口        │  9901（Admin 管理接口）           │  10000（代理监听端口）             │
├──────────────┼─────────────────────────────────┼──────────────────────────────────┤
│ 用途          │ 运维/监控/调试                    │ 业务流量代理                       │
├──────────────┼─────────────────────────────────┼──────────────────────────────────┤
│ 谁访问        │ 运维人员、Prometheus 采集          │ 客户端、浏览器、上游调用方         │
├──────────────┼─────────────────────────────────┼──────────────────────────────────┤
│ 关键 API      │ /stats/prometheus               │ 根据配置的路由规则转发             │
│              │ /config_dump                    │                                  │
│              │ /clusters                       │                                  │
│              │ POST /logging（改日志级别）       │                                  │
│              │ POST /healthcheck/fail（下线）   │                                  │
├──────────────┼─────────────────────────────────┼──────────────────────────────────┤
│ 配置位置      │ bootstrap.admin                 │ static_resources.listeners       │
├──────────────┼─────────────────────────────────┼──────────────────────────────────┤
│ 生产安全      │ ⚠️ 绑定 127.0.0.1，不对外暴露   │ 按需暴露，可加 TLS                │
└──────────────┴─────────────────────────────────┴──────────────────────────────────┘
```

默认配置文件已写入：`02_getting_started/envoy-default.yaml`

---

*记录时间：2026-08-02 | 来源：02_getting_started/02_quick_start_run.md*
