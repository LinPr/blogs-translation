# 可观测性入门

> 原文: https://opentelemetry.io/docs/concepts/observability-primer/

## 什么是可观测性？

可观测性（Observability）让你能够从外部理解一个系统，即在不了解系统内部工作原理的情况下，仍然可以对系统提出问题并进行分析。它帮助你轻松排查和处理新型问题，即所谓的"未知的未知"（unknown unknowns）——那些你甚至不知道自己需要去寻找的问题。

换言之，一个具备可观测性的系统，能让你在出现新问题时，**无需添加额外的埋点代码**就能定位根因，并回答"为什么会发生这种情况？"这一问题。

要使系统具备可观测性，必须对其进行**插桩（instrumentation）**：即应用程序代码必须能够发出**追踪（traces）**、**指标（metrics）**或**日志（logs）**信号，并将这些数据发送到可观测性后端。

**OpenTelemetry** 是实现这一目标的主要机制。

---

## 可靠性与指标

### 核心术语

| 术语 | 定义 |
|------|------|
| **遥测数据（Telemetry）** | 系统发出的数据，包含追踪、指标和日志。 |
| **可靠性（Reliability）** | 回答"服务是否正在做用户期望它做的事情？"这一问题。一个系统可以 100% 在线运行，但如果用户点击"添加到购物车"时，系统一直返回错误，那它就是**不可靠的**。 |
| **指标（Metrics）** | 一段时间内对基础设施或应用程序的数值型数据聚合。例如：系统错误率、CPU 利用率、某个服务的请求速率等。 |
| **SLI（服务水平指标，Service Level Indicator）** | 从**用户视角**衡量服务行为的指标。例如，网页加载速度。 |
| **SLO（服务水平目标，Service Level Objective）** | 通过将一个或多个 SLI 与业务价值挂钩，向组织传达可靠性承诺的方式。 |

---

## 理解分布式追踪

### 日志（Logs）

日志是服务或组件发出的带时间戳的消息，不一定与某个特定的请求相关联。它们几乎存在于所有主要的编程语言运行时中，是开发者最熟悉的可观测性工具之一。

**日志示例：**

```
I, [2021-02-23T13:26:23.505892 #22473]  INFO -- : [6459ffe1-ea53-4044-aaa3-bf902868f730] Started GET "/" for ::1 at 2021-02-23 13:26:23 -0800
```

然而，日志通常**缺乏上下文信息**，例如它们是从哪里被调用的。仅仅依靠日志，要理解一个请求在分布式系统中的完整路径，往往非常困难。当日志与 span 或 trace 相关联时，其价值才会大幅提升。

### Span

**Span 是可观测性的基本单元**，代表一个工作单元或操作。每个 span 记录了该操作执行期间发生的事情，包含以下信息：

- **名称（Name）**：操作的名称
- **时间相关数据**：开始时间和持续时长
- **结构化日志消息（Span Events）**：操作过程中发生的离散事件
- **属性（Attributes）**：描述该操作的键值对元数据

**Span 属性示例：**

| 属性键 | 属性值 |
|--------|--------|
| `http.request.method` | `"GET"` |
| `network.protocol.version` | `"1.1"` |
| `url.path` | `"/webshop/articles/4"` |
| `url.query` | `"?s=1"` |
| `server.address` | `"example.com"` |
| `server.port` | `8080` |
| `url.scheme` | `"https"` |
| `http.route` | `"/webshop/articles/:article_id"` |
| `http.response.status_code` | `200` |
| `client.address` | `"192.0.2.4"` |
| `client.socket.address` | `"192.0.2.5"` |
| `user_agent.original` | `"Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:72.0)..."` |

Span 提供了可观测性数据中日志所缺乏的上下文信息，是理解系统行为的关键构建块。

### 分布式追踪（Distributed Traces）

**Trace（追踪）** 记录了单个请求在多个服务中传播时所经过的路径。Trace 由一个或多个 span 组成：

- **根 Span（Root Span）**：Trace 中的第一个 span，代表请求从开始到结束的完整过程。
- **子 Span（Child Spans）**：提供关于请求各个步骤更细粒度的上下文信息，揭示请求在整个系统中的执行细节。

在微服务或分布式系统中，一个用户请求可能会经过多个独立的服务，这使得在本地难以重现和调试问题。分布式追踪通过将整个请求路径可视化，使这类问题变得易于分析和排查。

**瀑布图可视化：**

可观测性后端通常将 trace 渲染为**瀑布图（waterfall diagram）**，展示根 span 与其子 span 之间的父子关系。嵌套的 span 代表嵌套的操作，图表会同时展示各 span 的时间轴，直观地呈现整个请求链路的耗时分布。

```
[根 Span: GET /webshop/articles/4]──────────────────────────────── 120ms
  ├── [子 Span: 认证检查]──────── 5ms
  ├── [子 Span: 数据库查询]──────────────────── 80ms
  │     └── [子 Span: 连接池获取]── 3ms
  └── [子 Span: 响应序列化]──── 10ms
```

通过这种可视化方式，可以快速定位分布式系统中性能瓶颈所在的具体服务和操作。

---

## 信号汇总

OpenTelemetry 支持以下三种核心信号：

| 信号 | 描述 | 适用场景 |
|------|------|----------|
| **追踪（Traces）** | 记录请求在分布式服务中的完整路径，由多个 span 组成 | 请求链路分析、性能瓶颈定位、根因排查 |
| **指标（Metrics）** | 基础设施或应用程序的数值型时序数据聚合 | 容量规划、告警、SLO 监控 |
| **日志（Logs）** | 带时间戳的离散事件消息 | 审计追踪、调试、事件记录 |

三种信号相互补充，共同构成完整的可观测性体系。当日志与追踪关联时，可以从日志直接跳转到对应的 trace，大幅提升排障效率。

---

## 延伸阅读

- [信号概述](https://opentelemetry.io/docs/concepts/signals/)
- [追踪详解](https://opentelemetry.io/docs/concepts/signals/traces/)
- [指标详解](https://opentelemetry.io/docs/concepts/signals/metrics/)
- [日志详解](https://opentelemetry.io/docs/concepts/signals/logs/)
- [什么是 OpenTelemetry？](https://opentelemetry.io/docs/what-is-opentelemetry/)
