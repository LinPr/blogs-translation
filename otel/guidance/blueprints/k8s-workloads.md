# Kubernetes 工作负载的托管遥测平台

> 原文: https://opentelemetry.io/docs/guidance/blueprints/managed-telemetry-platforms-for-k8s-workloads/

本蓝图针对在 Kubernetes 环境中采用平台工程实践、希望为工程团队提供统一 OpenTelemetry 工具和标准的组织。适用于云原生环境下的高自治产品团队，目标是构建一致、可扩展、受治理的遥测平台。

---

## 目录

- [背景与动机](#背景与动机)
- [核心挑战](#核心挑战)
- [战略指南](#战略指南)
- [实施行动](#实施行动)
- [附录](#附录)

---

## 背景与动机

随着组织加速采用云原生标准和现代软件交付实践，它们通常采用联邦模型——团队或业务单元高度自治，负责其系统的完整软件开发生命周期（SDLC），从设计到生产运维。

这种"你构建，你运行它"（you build it, you run it）的模型旨在赋能产品交付，但可能无意中造成碎片化的服务管理实践和混乱的可观测性景观，无法充分发挥 OpenTelemetry 和现代可观测性工具的优势。产品团队优先考虑功能交付而非非功能性需求（NFR），如遥测插桩，并将这些任务视为交付目标的负担。

为应对此问题，组织广泛采用云原生平台工程模型来降低认知负荷和抽象复杂性。通过将可观测性视为一个精心策划的内部[平台产品][1]，组织可以提供一条"铺设好的道路"（paved road）或"黄金路径"（golden path），确保高质量、上下文相关的可观测性，同时让团队保持对领域特定概念的插桩控制。

```
平台工程模型：可观测性作为内部产品

┌─────────────────────────────────────────────────────────────┐
│                    组织环境                                  │
│                                                              │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐                │
│   │ 产品团队A │  │ 产品团队B │  │ 产品团队C │  ← 高自治     │
│   └────┬─────┘  └────┬─────┘  └────┬─────┘                  │
│        │              │              │                        │
│        └──────────────┼──────────────┘                      │
│                       ▼                                      │
│   ┌─────────────────────────────────────────┐               │
│   │     平台团队（Platform Engineering）     │               │
│   │  ┌──────────────────────────────────┐   │               │
│   │  │  铺设好的道路 (Paved Road)         │   │               │
│   │  │  - 标准 SDK 配置                  │   │               │
│   │  │  - 自动插桩                       │   │               │
│   │  │  - Collector Gateway              │   │               │
│   │  │  - 语义约定                       │   │               │
│   │  └──────────────────────────────────┘   │               │
│   └─────────────────────────────────────────┘               │
│                       │                                      │
│                       ▼                                      │
│              ┌────────────────┐                              │
│              │  可观测性后端   │                              │
│              └────────────────┘                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 核心挑战

在联邦式、分布式环境中运营的组织通常面临一组独特的挑战，阻碍有效的可观测性和云原生成熟度。

### 挑战概览表

| # | 挑战领域 | 具体表现 | 影响 |
|---|---------|---------|------|
| 1 | **配置不一致，组织标准采用率低** | 各团队独立配置 SDK、插桩库和上下文传播 | 数据无法关联、维护负担重 |
| 2 | **跨集群 Collector 配置蔓延** | 数十/数百集群中手动管理各自 Collector 配置 | 配置漂移、不可靠的发布 |
| 3 | **数据管道未针对可观测性优化** | 应用直接导出到后端，或与审计日志管道混合 | 单点故障、高延迟 |
| 4 | **缺乏遥测治理，ROI 低** | 自治团队生成大量低价值数据 | 不必要成本、碳排放、高认知负荷 |
| 5 | **SDK 和数据管道可观测性低** | 默认队列/重试/批处理配置不适合特定环境 | 静默数据丢失、资源浪费 |

---

### 1. 配置不一致，组织标准采用率低

在产品团队高度自治的环境中，各自配置应用和服务的可观测性方式可能并存，即使共享同一计算层。这包括为应用设置 OpenTelemetry SDK、配置插桩包和库，或决定如何向/从其依赖传播可观测性上下文。

```
图1：缺乏一致的语义约定和上下文传播导致的孤岛

┌─ Kubernetes Node ──────────────────────────────┐
│                                                │
│   ┌──────────┐         ┌──────────┐           │
│   │ 📦 App A │         │ 📦 App B │           │
│   └─────┬────┘         └─────┬────┘           │
│         │                    │                 │
│         │    ┌───────────┐   │                 │
│         │    │ 🔀 Collector│  │                 │
│         │    └─────┬─────┘   │                 │
│         │          │         │                 │
└─────────┼──────────┼─────────┼─────────────────┘
          │          │         │
          │   ✗ 依赖（上下文传播断裂）
          │          │         │
          ▼          │         ▼
┌─ Traces Backend ─┐  │  ┌─ Metrics Backend ─┐
│ 🧵 Trace X       │  │  │ 📈 Container      │
│ 🧵 Trace Y       │  │  │    Metrics        │
└──────────────────┘  │  └───────────────────┘
                     ✗
          关联断裂（缺少 k8s.* 属性）
```

**导致的问题：**

- **语义约定不一致：** 遥测缺少通用 [Resource][3] 属性（如 `service.version`、`k8s.cluster.name`、`example.cost.center`），破坏跨信号、应用和系统层的关联
- **上下文孤岛：** 没有一致的 [上下文传播][4]（如 W3C Trace Context）内置于每个 SDK，分布式追踪在服务边界断裂
- **SDK 版本碎片化：** 生产中运行差异很大的 OpenTelemetry SDK 版本，引入维护和安全问题
- **高认知负荷：** 开发者必须为每个新服务手动配置 SDK 和插桩包
- **速度降低：** 遥测插桩相关的工程标准变更或后端迁移会产生摩擦

---

### 2. 跨集群 Collector 配置蔓延

随着 OpenTelemetry 采用规模扩大，组织跨数十或数百个 Kubernetes 集群部署，手动管理各环境的 Collector 配置造成维护负担。不同 Collector 部署由不同团队处理时尤其具有挑战性。

**导致的问题：**

- **配置漂移：** 不同集群最终有不同的解析规则、过滤逻辑和端点配置
- **缺乏关注点分离：** 不同 Collector 层的遥测处理类型之间没有清晰区分
- **手动劳作：** 平台团队在重复配置任务上花费过多时间
- **不可靠的发布：** 没有版本控制、可审计的部署，跨机群应用修复风险高

---

### 3. 数据管道未针对可观测性数据需求优化

```
❌ 不推荐：应用直接导出到后端

App1 ─┐
App2 ─┼──► 公网 ──► 第三方后端
App3 ─┤
...   │
AppN ─┘

问题：
- 单点故障
- 凭证管理复杂（数千应用）
- 网络中断导致服务中断
- 缺乏中央网络治理
```

**导致的问题：**

- **单点故障：** 数百个应用直接向互联网导出，剥夺了中央网络治理
- **延迟和运营价值：** 过于复杂的日志管道可能引入显著延迟，使实时运营告警在重大事件中无用
- **缺乏中央控制：** 配置深度嵌入各应用时，平台团队无法轻松重路由数据、更换供应商或应用全局网络策略

---

### 4. 缺乏遥测治理，ROI 低

没有集中治理和可观测性标准的可衡量采用，自治团队可能生成大量低价值数据，降低信噪比。

**导致的问题：**

- **无法归因的数据质量问题：** 未强制执行一致的语义约定，平台团队无法将遥测支出或数据质量关联到特定业务单元
- **低效数据类型：** 当原始日志等信号未用于其预期目的时，产生沉重的存储和索引成本
- **不必要成本：** 数据存储、网络出口或后端摄入成本增加
- **碳排放：** 低价值数据处理不利于实现绿色软件目标
- **高认知负荷：** 大数据量增加噪声，迫使用户和代理过滤低质量数据

---

### 5. SDK 和数据管道可观测性和运营效率低

在生产中运营 OpenTelemetry SDK 和 Collector 的挑战之一是识别默认配置（队列、重试、批处理）何时对特定环境不是最优的。

**导致的问题：**

- **静默数据丢失和导出失败：** 数据导出失败或 Collector 丢弃数据，而这些错误未被观察或告警
- **不必要的资源利用：** 运营者过度配置 SDK 和 Collector 资源

---

## 战略指南

### 指南概览

| # | 指南 | 解决的挑战 | 实施行动 |
|---|------|-----------|---------|
| 1 | 集中化默认、可扩展的 SDK 和插桩配置 | 1, 4 | 1, 2 |
| 2 | 建立遥测生产的共享所有权 | 4, 5 | 1, 2, 5 |
| 3 | 维护一组集中管理的 Collector Gateway | 2, 3, 4 | 1, 3, 5 |
| 4 | 在不同层高效聚合、处理和采样遥测 | 3, 4 | 2, 4 |

---

### 指南 1: 集中化默认、可扩展的 SDK 和插桩包配置

**解决的挑战**: [1](#1-配置不一致组织标准采用率低), [4](#4-缺乏遥测治理roi-低) | **实施行动**: [1](#行动-1使用-opentelemetry-operator-或内部共享包进行应用级配置), [2](#行动-2将组织标准纳入默认可扩展的应用级配置)

负责可观测性工具的团队应维护一组资源，为 [SDK][6] 和 [插桩库][7] 提供基本的、开箱即用的配置。目标是让 Kubernetes 集群中部署的应用以最少的输入（最多添加一个注解或调用一个共享内部库）发出基本级别的遥测，并向依赖传播上下文。

平台团队应确保此基础配置保持可扩展，允许应用所有者控制 SDK 的不同方面（如缓冲区大小、导出器重试）和插桩库，以满足其应用的特定需求。

```
集中化配置模型：

┌─────────────────────────────────────────────────────┐
│  平台团队提供                                        │
│  ┌───────────────────────────────────────────────┐  │
│  │  基础配置 (Base Config)                       │  │
│  │  - 组织级 Resource 属性                       │  │
│  │  - 标准导出端点                               │  │
│  │  - W3C TraceContext 传播器                    │  │
│  │  - 资源检测器                                 │  │
│  │  - 基础插桩库                                 │  │
│  └───────────────────────────────────────────────┘  │
│                      │ 可扩展                        │
│                      ▼                              │
│  ┌───────────────────────────────────────────────┐  │
│  │  应用所有者扩展                               │  │
│  │  - 业务特定属性                               │  │
│  │  - 自定义采样率                               │  │
│  │  - 额外插桩库                                 │  │
│  │  - SDK 调优（缓冲区、重试）                   │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

**预期成果：**

- **一致的组织标准：** 特定组织标准（如 Resource 属性、导出器端点）自动应用于整个技术栈
- **一致的上下文传播：** 使用兼容的传播器配置在服务间传播 Trace Context
- **更低认知负荷：** 应用所有者可从低级配置中抽身
- **更易维护：** 采用工程标准和最佳实践的工作量最小化

---

### 指南 2: 建立遥测生产的共享所有权

**解决的挑战**: [4](#4-缺乏遥测治理roi-低), [5](#5-sdk-和数据管道可观测性和运营效率低) | **实施行动**: [1](#行动-1使用-opentelemetry-operator-或内部共享包进行应用级配置), [2](#行动-2将组织标准纳入默认可扩展的应用级配置), [5](#行动-5监控-sdk-和-collector-以确保可靠性要求)

为平衡治理和自治，平台团队应"左移"插桩，确保应用所有者对其应用发出的遥测拥有完全控制和所有权。

OpenTelemetry [客户端设计原则][8] 在 API（默认为空操作实现）和 SDK（注册时提供 API 实现）之间建立了清晰的分离。这提供了清晰的职责分离，允许应用所有者仅依赖 OpenTelemetry API，专注于用领域特定上下文（如业务交易、用户 ID）丰富遥测，而依赖提供的默认配置开箱即用地产生遥测。

```
图2：平台团队和应用所有者之间的共享所有权模型

┌─ Application Ownership ──────────────────────────────┐
│                                                       │
│   ┌────────────┐    ┌────────────┐                   │
│   │ Application │    │   ⚙️ Config│                   │
│   └──────┬─────┘    └─────┬──────┘                   │
│          │                 │                          │
└──────────┼─────────────────┼──────────────────────────┘
           │                 │ 扩展自
           │                 ▼
┌──────────┼─────────────────────────────────────────────┐
│          │      Platform Ownership                     │
│          │           │                                 │
│          │    ┌──────┴───────┐  ┌──────────────┐     │
│          │    │ ⚙️ Base Config│  │🔀 Collector  │     │
│          │    └──────────────┘  │  Pipelines   │     │
│          │                      └──────┬───────┘     │
└──────────┼─────────────────────────────┼───────────────┘
           │                             │
           ▼                             ▼
┌─ Application ──────────────────────────────────────────┐
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐ │
│  │💼 Biz    │  │👽 3rd-   │  │  OpenTelemetry        │ │
│  │  Logic   │  │  Party   │  │  ┌────────┐ ┌─────┐ │ │
│  └────┬─────┘  │  Libs    │  │  │📦 Inst │ │📦SDK│ │ │
│       │        └────┬─────┘  │  │  Libs  │ │     │ │ │
│       │             │        │  └───┬────┘ └──┬──┘ │ │
│       │             │        │      │ Uses    │     │ │
│       └─────────────┼────────┼──────┘        │     │ │
│                     └────────┼───────────────┘     │ │
│                              │ Implemented By      │ │
│                              ▼                     │ │
│                         ┌────────┐                 │ │
│                         │📦 OTel  │                 │ │
│                         │  SDK   │                 │ │
│                         └───┬────┘                 │ │
└─────────────────────────────┼──────────────────────┘
                              │ Exports
                              ▼
                    ┌──────────────────┐
                    │ 🔀 Collector     │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │ 🗄️ Observability │
                    │    Backend       │
                    └──────────────────┘
```

**预期成果：**

- **关联到业务成果：** 应用发出的遥测包含必要的领域和业务逻辑上下文
- **清晰的所有权和责任：** 确保数据来源，允许团队衡量遥测质量
- **改进的遥测信号使用：** 应用所有者在组织标准指导下更熟悉 OpenTelemetry 信号
- **可靠的遥测生产：** 监控内部 SDK 指标提供优化队列、重试、批处理的信息

---

### 指南 3: 维护一组集中管理的 Collector Gateway

**解决的挑战**: [2](#2-跨集群-collector-配置蔓延), [3](#3-数据管道未针对可观测性数据需求优化), [4](#4-缺乏遥测治理roi-低) | **实施行动**: [1](#行动-1使用-opentelemetry-operator-或内部共享包进行应用级配置), [3](#行动-3使用-opentelemetry-operator-或-helm-charts-部署-collector-gateway), [5](#行动-5监控-sdk-和-collector-以确保可靠性要求)

建议此类型 Kubernetes 环境中的遥测自动摄入到部署为 OpenTelemetry [Collector Gateway][14] 的集中层。[指南 1](#指南-1-集中化默认可扩展的-sdk-和插桩包配置) 中提供的基础配置应确保遥测使用 OTLP 导出到此层。

```
图3：OpenTelemetry Collector Gateway 的一般行为

┌─ Application ─┐
│  📦 OTel SDK  │
└──────┬────────┘
       │ OTLP
       ▼
┌─────────────┐
│ ⚖️ Load      │
│  Balancer   │
└──┬───┬───┬──┘
   │   │   │
   ▼   ▼   ▼
┌─ Collector Gateway ──────────┐
│ ┌──────┐ ┌──────┐ ┌──────┐  │
│ │🔀 C1 │ │🔀 C2 │ │🔀 C3 │  │
│ └──┬───┘ └──┬───┘ └──┬───┘  │
└────┼────────┼────────┼──────┘
     │        │        │
     └────────┴────────┘
              │
              ▼
      ┌──────────────┐
      │ 🗄️ Backend   │
      └──────────────┘
```

在多租户环境中，可能需要链式连接多个 Collector Gateway 以适应不同场景。例如，多集群设置中每个集群有本地 Gateway，全局 Gateway 用于尾部采样；或命名空间级 Gateway 由独立团队管理，汇入集群级 Gateway。

**信号隔离策略对比：**

| 策略 | 描述 | 优势 | 劣势 |
|------|------|------|------|
| **每信号独立 Gateway** | 为日志、指标、追踪部署独立 Gateway | 简化资源分配和容量规划 | 共享处理器配置需跨 Gateway 复制 |
| **单 Gateway 多内存限制器** | 单 Gateway 中为每信号定义不同 `memory_limiter` | 配置集中，减少维护 | 需要更复杂的管道配置 |

**预期成果：**

- **针对可观测性数据需求优化的管道：** 结合 OTLP 导出器/接收器配置与负载均衡、可靠的 Collector 管道
- **高效的计算资源使用：** 水平扩展的集中 Gateway 比每节点 DaemonSet 或每 Pod Sidecar 更高效
- **整合的 Collector 配置：** 允许跨多层整合 Collector 配置部署

---

### 指南 4: 在不同层高效聚合、处理和采样遥测

**解决的挑战**: [3](#3-数据管道未针对可观测性数据需求优化), [4](#4-缺乏遥测治理roi-低) | **实施行动**: [2](#行动-2将组织标准纳入默认可扩展的应用级配置), [4](#行动-4配置-collector-处理器以实现高效遥测量)

```
图4：多租户架构，基于 Trace ID 的全局负载均衡和尾部采样

┌─ Cluster A ──────────────────────────────┐
│  ┌──────────┐    ┌─ Local Gateway ─────┐ │
│  │ 📦 OTel   │    │ 🔀 Collector  🔀    │ │
│  │  SDK     │──► │  Collector         │ │
│  └──────────┘    └─────────┬──────────┘ │
└────────────────────────────┼─────────────┘
                             │ OTLP (spans)
┌─ Cluster B ────────────────┼─────────────┐
│  ┌──────────┐    ┌─ Local  │ Gateway ─┐ │
│  │ 📦 OTel   │    │ 🔀 Coll  🔀 Coll  │ │
│  │  SDK     │──► │  ector   ector    │ │
│  └──────────┘    └─────────┬──────────┘ │
└────────────────────────────┼─────────────┘
                             │
              ┌──────────────┼──────────────┐
              │   Unified Global Gateway    │
              │  ┌─ Load Balancing Layer ──┐│
              │  │ 🔀 Coll 🔀 Coll 🔀 Coll ││
              │  └──────────┬──────────────┘│
              │             │ Route by      │
              │             │ Trace ID      │
              │  ┌──────────▼──────────────┐│
              │  │ Tail Sampling Layer     ││
              │  │ 🔀 Coll 🔀 Coll 🔀 Coll ││
              │  └──────────┬──────────────┘│
              └─────────────┼───────────────┘
                            │
             ┌──────────────┼──────────────┐
             │              │              │
             ▼              ▼              ▼
      ┌──────────────────────────────────────┐
      │     🗄️ Observability Backend         │
      │  (metrics & logs 直接从 Local Gateway)│
      └──────────────────────────────────────┘

  各层处理职责：
  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐
  │ App SDK     │  │ Local Gateway│  │ Sampling Layer│
  │             │  │              │  │               │
  │ Head 采样   │  │ 脱敏         │  │ 尾部采样      │
  │ 聚合        │  │ 富化         │  │ 后处理        │
  │ 限制        │  │ OTTL         │  │               │
  │             │  │ 治理         │  │               │
  └─────────────┘  └──────────────┘  └───────────────┘
```

遥测处理应尽可能靠近应用层进行，避免计算和传输成本。然而，在某些情况下，将处理决策推迟到不同 Collector 层可能是理想的，如促进维护、强制执行标准、使用 [OTTL][28] 执行高级过滤/转换，或使用 [脱敏][31] 规则确保敏感信息不会到达特定后端。

**预期成果：**

- **高效的遥测量：** 智能采样、多层指标聚合和中央转换/过滤的最佳使用
- **高效的计算资源使用：** 在早期阶段聚合或过滤数据，减少传输和计算资源
- **中央治理和护栏：** 平台团队有中央点控制数据排放

---

## 实施行动

### 行动概览

| # | 行动 | 实施的指南 |
|---|------|-----------|
| 1 | 使用 OpenTelemetry Operator 或内部共享包进行应用级配置 | 1 |
| 2 | 将组织标准纳入默认、可扩展的应用级配置 | 1, 2, 4 |
| 3 | 使用 OpenTelemetry Operator 或 Helm Charts 部署 Collector Gateway | 3 |
| 4 | 配置 Collector 处理器以实现高效遥测量 | 4 |
| 5 | 监控 SDK 和 Collector 以确保可靠性要求 | 2, 3 |

---

### 行动 1: 使用 OpenTelemetry Operator 或内部共享包进行应用级配置

**实施的指南:** [1](#指南-1-集中化默认可扩展的-sdk-和插桩包配置)

如果环境在支持的 [Kubernetes 版本][32] 和 [插桩语言][33] 范围内，建议优先使用 [OpenTelemetry Operator for Kubernetes][34] 进行[自动插桩][35]。

```
OpenTelemetry Operator 自动插桩流程：

┌─────────────────────────────────────────────────────┐
│  1. 安装 OpenTelemetry Operator                     │
│     (集群级，一次安装)                               │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  2. 创建 Instrumentation CR                         │
│  ┌───────────────────────────────────────────────┐  │
│  │ apiVersion: opentelemetry.io/v1alpha1        │  │
│  │ kind: Instrumentation                         │  │
│  │ metadata:                                     │  │
│  │   name: my-instrumentation                    │  │
│  │ spec:                                         │  │
│  │   exporter:                                   │  │
│  │     endpoint: gateway:4317                    │  │
│  │   propagators:                                │  │
│  │     - tracecontext                            │  │
│  │   sampler:                                    │  │
│  │     type: parentbased_always_on              │  │
│  └───────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  3. 添加注解到 Pod 或 Namespace                     │
│  ┌───────────────────────────────────────────────┐  │
│  │ # 命名空间级（影响所有 Pod）                  │  │
│  │ metadata:                                     │  │
│  │   annotations:                                │  │
│  │     instrumentation.opentelemetry.io/inject- │  │
│  │       java: "true"                            │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

**如果无法部署 Operator，推荐替代方案：**

| 方案 | 适用语言 | 实现方式 |
|------|---------|---------|
| **基础容器镜像** | 支持零代码插桩的语言 | 下载插桩代理/库，提供默认配置，配置基础 `CMD` |
| **共享语言库** | 不支持零代码插桩的语言 | 编程方式配置 SDK 和插桩库，提供扩展钩子 |

**声明式配置推荐：**

当支持时，建议标准化使用[声明式配置][38]。这种基于 YAML 的配置模型为 SDK 和插桩配置提供一致性。

---

### 行动 2: 将组织标准纳入默认、可扩展的应用级配置

**实施的指南:** [1](#指南-1-集中化默认可扩展的-sdk-和插桩包配置), [2](#指南-2-建立遥测生产的共享所有权), [4](#指南-4-在不同层高效聚合处理和采样遥测)

无论配置如何交付，平台团队应在其产品中包含以下最低基础配置：

#### 基础配置清单

| 配置项 | 推荐值/策略 | 说明 |
|--------|------------|------|
| **导出器** | OTLP HTTP/protobuf（默认）或 OTLP gRPC | 导出到最优 Collector（如集群内本地 Gateway） |
| **传播器** | W3C Trace Context (`tracecontext`) | 确保分布式追踪不在服务边界断裂 |
| **资源检测器** | 云提供商、Kubernetes、OS、容器自动检测 | 无需手动输入即可实现一致性 |
| **插桩库** | 精选最小集（HTTP、gRPC、消息、数据库） | 不要默认启用所有库 |
| **处理器/读取器/视图** | 聚合时间性、导出间隔、属性限制 | 根据后端和组织标准配置 |

#### 推荐的组织级 Resource 属性

| 属性 | 用途 | 获取方式 |
|------|------|---------|
| `service.name` | 服务标识 | 环境变量或 CI/CD 注入的标签 |
| `service.version` | 识别蓝/绿部署或渐进式发布中的遥测来源 | 环境变量 |
| `service.namespace` 或 `service.owner` | 资源所有权 | 环境变量 |
| `deployment.environment.name` | 环境标识（如 `production`、`staging`） | 环境变量 |
| 其他属性 | 通过 Kubernetes Downward API 注入 | `valueFrom.fieldRef.fieldPath` |

> ⚠️ **注意：** 后端/SaaS 端点或 API 密钥不应包含在应用级配置中，建议在 Collector Gateway 层处理。

#### SDK 配置覆盖机制

根据 [行动 1](#行动-1使用-opentelemetry-operator-或内部共享包进行应用级配置) 中提供 OTel 配置的方式，平台团队必须记录开发者如何继承基线以及如何扩展它：

| 配置交付方式 | 基本覆盖 | 复杂覆盖 |
|-------------|---------|---------|
| **OpenTelemetry Operator** | 通过 Pod spec 注入标准环境变量 | 通过 Helm/Kustomize 管理 `Instrumentation` CR |
| **基础容器镜像** | 通过环境变量覆盖镜像中的默认值 | 修改 Dockerfile |
| **内部库** | 库提供的配置钩子 | 传入标准配置块 |
| **声明式配置** | 环境变量插值 | 配置合并（开发成熟后） |

---

### 行动 3: 使用 OpenTelemetry Operator 或 Helm Charts 部署 Collector Gateway

**实施的指南:** [3](#指南-3-维护一组集中管理的-collector-gateway)

部署集中 Gateway 层时，平台团队应在 [OpenTelemetry Operator][34] 或官方 [OpenTelemetry Helm Charts][44] 之间标准化。

| 部署工具 | 适用场景 | 特点 |
|---------|---------|------|
| **OpenTelemetry Operator** | 已用 Operator 进行应用自动插桩 | 创建 `OpenTelemetryCollector` CR，设置 `mode: deployment` 或 `mode: statefulset`，抽象 Kubernetes 样板 |
| **官方 Helm Charts** | 基础设施团队偏好对原生 Kubernetes 清单的精细控制 | 支持 GitOps 工作流，灵活配置 Ingress、PDB、亲和性 |

#### Gateway 弹性配置清单

| 配置项 | 组件 | 作用 |
|--------|------|------|
| **memory_limiter** | 处理器（管道第一个） | 防止大规模遥测峰值时的 OOM 崩溃，强制丢弃/背压 |
| **otlp/otlp_http 导出器** | 导出器 | 配置队列和重试，处理后端瞬时故障 |
| **file_storage 扩展** | 扩展 | 后端长时间中断时缓冲数据到磁盘，防止数据丢失 |
| **gRPC 负载均衡** | 网络 | 避免标准 K8s Service 的连接级负载均衡导致的热点 |
| **基于内存和内部遥测的扩展** | HPA + 自定义指标 | 基于内存利用率、活跃连接或管道队列深度扩展 Gateway 副本 |
| **配置即代码** | Git + ArgoCD/Flux | 审计跟踪、分阶段发布、即时回滚 |

#### Gateway Collector 配置示例

```yaml
# Gateway Collector 配置
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  # 第一个处理器：内存限制器（防止 OOM）
  memory_limiter:
    check_interval: 1s
    limit_mib: 1024
    spike_limit_mib: 256

  # 批处理器
  batch:
    timeout: 10s
    send_batch_size: 1024

  # K8s 属性处理器（补充 Downward API 不可用的字段）
  k8sattributes:
    auth_type: serviceAccount
    extract:
      metadata:
        - k8s.deployment.name
        - k8s.deployment.uid
        - k8s.namespace.name
        - k8s.pod.name
        - k8s.pod.uid

exporters:
  otlp:
    endpoint: backend.example.com:4317
    # 重试配置
    retry_on_failure:
      enabled: true
      initial_interval: 5s
      max_interval: 30s
      max_elapsed_time: 300s
    # 发送队列
    sending_queue:
      enabled: true
      num_consumers: 10
      queue_size: 10000
      # 持久化队列（可选，需要 file_storage 扩展）
      # storage: file_storage

extensions:
  file_storage:
    directory: /var/lib/otelcol/queue
    timeout: 10s
  health_check:
    endpoint: 0.0.0.0:13133

service:
  extensions: [health_check, file_storage]
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, k8sattributes, batch]
      exporters: [otlp]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, k8sattributes, batch]
      exporters: [otlp]
    logs:
      receivers: [otlp]
      processors: [memory_limiter, k8sattributes, batch]
      exporters: [otlp]
```

---

### 行动 4: 配置 Collector 处理器以实现高效遥测量

**实施的指南:** [4](#指南-4-在不同层高效聚合处理和采样遥测)

为用基础设施上下文丰富遥测、减少低价值遥测的传输和摄入成本，并在数据离开企业网络前强制合规，平台团队应考虑在 Collector Gateway 中配置以下处理步骤（按顺序）：

```
Collector 处理管道顺序：

  输入遥测
     │
     ▼
┌──────────────────┐
│ 1. k8sattributes │  提取 K8s 元数据（deployment、namespace 等）
│    processor     │  补充 Downward API 不可用的字段
└────────┬─────────┘
         ▼
┌──────────────────┐
│ 2. 过滤和转换     │  - 丢弃单 span 追踪和健康检查端点日志
│    processors     │  - 移除噪声属性（如 process.command_line）
│ (attributes,      │  - 脱敏敏感信息
│  filter,          │  - OTTL 转换
│  redaction,       │
│  resource,        │
│  transform)       │
└────────┬─────────┘
         ▼
┌──────────────────┐
│ 3. tail_sampling  │  严格保留策略：
│    processor      │  - 100% 保留错误/高延迟追踪
│                   │  - 5% 基线保留成功/正常请求
│                   │  需要 load_balancing 导出器按 Trace ID 路由
└────────┬─────────┘
         ▼
    导出到后端
```

#### 处理器配置示例

```yaml
processors:
  # K8s 属性处理器
  k8sattributes:
    auth_type: serviceAccount
    extract:
      metadata:
        - k8s.deployment.name
        - k8s.statefulset.name
        - k8s.namespace.name
        - k8s.pod.name

  # 过滤处理器：丢弃健康检查和调试日志
  filter:
    traces:
      span:
        - 'attributes["http.route"] == "/health"'
        - 'attributes["http.route"] == "/metrics"'
        - 'attributes["http.route"] == "/ready"'
    logs:
      log_record:
        - 'severity_text == "DEBUG"'
        - 'severity_text == "TRACE"'

  # 脱敏处理器：移除敏感属性
  redaction:
    allow_all_keys: false
    allowed_values:
      - "(?i)^(?!.*(secret|password|token)).*"
    blocked_values:
      - "(?i).*secret.*"
      - "(?i).*password.*"
      - "(?i).*token.*"
    blocked_attribute_names:
      - process.command_line

  # 尾部采样处理器
  tail_sampling:
    decision_wait: 30s
    num_traces: 50000
    policies:
      # 保留所有错误追踪
      - name: errors-policy
        type: status_code
        status_code:
          status_codes: [ERROR]
      # 保留高延迟追踪
      - name: latency-policy
        type: latency
        latency:
          threshold_ms: 1000
      # 基线采样成功请求
      - name: baseline-policy
        type: probabilistic
        probabilistic:
          sampling_percentage: 5

# 负载均衡导出器（用于尾部采样的前置层）
exporters:
  loadbalancing:
    protocol:
      otlp:
        timeout: 10s
    resolver:
      dns:
        hostname: tail-sampling-collector-headless.otel.svc.cluster.local
```

---

### 行动 5: 监控 SDK 和 Collector 以确保可靠性要求

**实施的指南:** [2](#指南-2-建立遥测生产的共享所有权), [3](#指南-3-维护一组集中管理的-collector-gateway)

OpenTelemetry SDK 和 Collector 导出描述其组件运行内部状态的标准遥测。应用所有者和平台团队应确保这些遥测被可靠地产生、监控和按要求采取行动。

#### SDK 自指标监控

| 语言 | 支持方式 | 监控内容 |
|------|---------|---------|
| **Java** | `opentelemetry-sdk` 插桩库 | 内部队列容量、丢弃 span、导出器延迟 |
| **Go** | `sdk/metric` 包 | 同上 |
| **.NET** | `EventSource` | 内部诊断 |
| **Node.js** | `diag` | 内部诊断 |
| **其他** | 参考具体实现 | 支持因语言而异 |

#### Collector 内部遥测监控

```yaml
# Collector 内部遥测配置
service:
  telemetry:
    # 通过 OTLP 发出内部指标
    metrics:
      address: 0.0.0.0:8888
      # 也可配置导出到后端
    logs:
      level: info
```

**关键监控指标：**

| 指标 | 含义 | 告警阈值建议 |
|------|------|------------|
| `otelcol_processor_memory_limiter` | 内存限制器状态 | 持续触发时告警 |
| `otelcol_exporter_send_failed` | 导出失败计数 | > 0 时告警 |
| `otelcol_exporter_queue_capacity` | 队列容量 | > 80% 时告警 |
| `otelcol_receiver_refused` | 接收拒绝计数 | > 0 时告警 |
| `otelcol_processor_batch_batch_send_size` | 批处理发送大小 | 监控趋势 |

---

## 附录

### 附录 1: 分布式追踪采样技术

采样主要可在两个不同层配置：

| 采样层 | 技术 | 优势 | 劣势 |
|--------|------|------|------|
| **SDK** | Head 采样 | 高效使用计算资源，未采样的追踪不记录/导出 | 在 span 创建时做决策，通常为概率采样，可能错过关键追踪（如含错误的） |
| **Collector** | 概率采样 | 可在任何 Collector 层配置，不需要 Collector 间协调 | 同 SDK 概率采样的局限 |
| **Collector** | 尾部采样 | 丰富的采样策略（如按延迟、错误），高效存储关键追踪 | 需要更多资源，需要负载均衡层按 Trace ID 路由 |

```
采样架构对比：

Head 采样 (SDK 层):
┌────────┐     ┌────────┐     ┌────────┐
│  App A │     │  App B │     │  App C │
│ ┌────┐ │     │ ┌────┐ │     │ ┌────┐ │
│ │SDK │ │     │ │SDK │ │     │ │SDK │ │
│ └─┬──┘ │     │ └─┬──┘ │     │ └─┬──┘ │
│   │采样│     │   │采样│     │   │采样│
│   │决策│     │   │决策│     │   │决策│
└───┼────┘     └───┼────┘     └───┼────┘
    │              │              │
    ▼              ▼              ▼
  采样的 span  采样的 span  采样的 span

✅ 高效（未采样的不导出）
❌ 可能错过关键追踪


Tail 采样 (Collector 层):
┌────────┐     ┌────────┐     ┌────────┐
│  App A │     │  App B │     │  App C │
│ ┌────┐ │     │ ┌────┐ │     │ ┌────┐ │
│ │SDK │ │     │ │SDK │ │     │ │SDK │ │
│ └─┬──┘ │     │ └─┬──┘ │     │ └─┬──┘ │
└───┼────┘     └───┼────┘     └───┼────┘
    │ 全部导出      │              │
    ▼              ▼              ▼
┌─────────────────────────────────────┐
│      Load Balancing Layer           │
│   按 Trace ID 路由                  │
└────────────────┬────────────────────┘
                 ▼
┌─────────────────────────────────────┐
│      Tail Sampling Layer            │
│   收集完整追踪后做采样决策          │
│   - 保留错误追踪                    │
│   - 保留高延迟追踪                  │
│   - 基线采样成功追踪                │
└─────────────────────────────────────┘

✅ 丰富的采样策略
❌ 需要更多资源和两层 Collector
```

---

### 附录 2: gRPC 负载均衡

gRPC 依赖 HTTP/2，在单个长生命期 TCP 连接上多路复用多个请求。标准 Kubernetes Service 在 Layer 4（TCP）使用 `kube-proxy` 运行，因此它们平衡的是_连接_，而非单个_请求_。当 SDK 或 Collector 通过标准 K8s Service 连接到 Gateway 时，它建立一个 TCP 连接并无限期保持。结果是该代理 100% 的遥测将流到单个 Gateway Pod。

```
gRPC 连接粘滞问题：

┌──────┐
│ SDK  │═══════════════════════┐  (单个长生命 TCP 连接)
└──────┘                       │
                                │
┌─ K8s Service (ClusterIP) ─┐  │
│  kube-proxy (L4)           │  │
└──┬───┬───┬────────────────┘  │
   │   │   │                     │
   ▼   ▼   ▼                     │
┌──────┐ ┌──────┐ ┌──────┐      │
│ GW 1 │ │ GW 2 │ │ GW 3 │      │
│ 🔥🔥🔥│ │      │ │      │      │
│ 热点! │ │ 空闲 │ │ 空闲 │      │
└──────┘ └──────┘ └──────┘      │

❌ 100% 流量到一个 Pod
❌ 新扩展的 Pod 无流量
❌ HPA 无效
```

#### 三种解决方案对比

| 方案 | 实现方式 | 精确度 | 复杂度 | 适用场景 |
|------|---------|--------|--------|---------|
| **客户端负载均衡** | Headless Service + DNS 解析 + round_robin | 高（每请求） | 中 | 无 Service Mesh，集群内流量 |
| **L7 代理 / Service Mesh** | Envoy/NGINX 或 Istio/Linkerd | 高（每请求） | 中-高 | 已有 Service Mesh |
| **服务端连接回收** | `max_connection_age` 配置 | 低（重连时） | 低 | 最简起点，无客户端变更 |

**客户端负载均衡配置：**

```yaml
# Headless Service (Gateway)
apiVersion: v1
kind: Service
metadata:
  name: gateway-collector-headless
spec:
  clusterIP: None  # Headless
  selector:
    app: otel-collector-gateway
  ports:
    - port: 4317
      name: otlp-grpc

# OTLP 导出器配置（发送端）
exporters:
  otlp:
    endpoint: dns:///gateway-collector-headless.otel.svc.cluster.local:4317
    balancer_name: round_robin  # v0.105.0 起为默认
```

**服务端连接回收配置：**

```yaml
# Gateway OTLP gRPC 接收器
receivers:
  otlp:
    protocols:
      grpc:
        keepalive:
          server_parameters:
            max_connection_age: 60s
            max_connection_age_grace: 10s
```

> 💡 **推荐：** 如果组织已运行 Service Mesh，L7 代理选项无需 OpenTelemetry 侧配置。无 Service Mesh 且流量在同一集群内，客户端负载均衡提供最精确的分布。两者都不可用时，服务端连接回收是最简起点。或者考虑使用 OTLP/HTTP，它基于 HTTP/1.1 或短生命期 HTTP/2 连接，不存在同样的粘滞行为。

---

### 附录 3: SDK 配置覆盖

根据 [行动 1](#行动-1使用-opentelemetry-operator-或内部共享包进行应用级配置) 中提供 OTel 配置的方式，平台团队必须记录开发者如何继承基线以及如何扩展它：

| 配置交付方式 | 基本覆盖 | 复杂覆盖 |
|-------------|---------|---------|
| **OpenTelemetry Operator** | Pod/命名空间注解选择加入/退出；标准环境变量覆盖基线属性 | 通过 Helm/Kustomize 管理 `Instrumentation` CR，平台维护基础模板，应用所有者提供本地覆盖 |
| **基础容器镜像** | 环境变量覆盖镜像中的默认值 | 修改 Dockerfile |
| **内部库** | 库提供的配置钩子，传入标准配置块（如 NodeSDKConfiguration） | 自定义配置逻辑 |
| **声明式配置** | 环境变量插值，基础 YAML 读取本地环境变量 | 配置合并（功能成熟后），开发者提供的 `custom-otel.yaml` 与平台 `base-otel.yaml` 合并 |

---

### 附录 4: `file_storage` 扩展部署说明

使用 [file_storage][48] 扩展和 OTLP 导出器的 `sending_queue.storage` 提供额外的完整性保证，但它脱离了无状态部署，要求 Gateway 以 `StatefulSet` 和 `PersistentVolumeClaims` 部署。

```
file_storage 权衡：

┌─────────────────────────────────────────────────────┐
│  优势                                               │
│  ✅ 后端故障时防止数据丢失                           │
│  ✅ 自动重试缓冲数据                                │
├─────────────────────────────────────────────────────┤
│  劣势                                               │
│  ❌ 需要 StatefulSet + PVC                          │
│  ❌ 管理磁盘压力、卷扩容等运维开销                  │
│  ❌ 延迟背压传播（数据先缓冲到磁盘）                │
│  ❌ memory_limiter 不会提前触发背压                  │
│  ❌ 持久队列满后管道阻塞，返回 429                   │
└─────────────────────────────────────────────────────┘

决策矩阵：
┌──────────────────┬─────────────────┬────────────────┐
│ 数据丢失可接受？  │ 运维开销可接受？ │ 建议           │
├──────────────────┼─────────────────┼────────────────┤
│ 是               │ -               │ 不用 file_storage│
│ 否               │ 是              │ 使用 file_storage│
│ 否               │ 否              │ 评估替代方案    │
└──────────────────┴─────────────────┴────────────────┘
```

---

### 附录 5: `k8s_attributes` 处理器部署说明

```
k8s_attributes 处理器注意事项：

1. 代理穿透问题
   ┌──────┐     ┌───────┐     ┌──────────┐
   │ Pod  │ ──► │ Proxy │ ──► │ Collector│
   └──────┘     └───────┘     └──────────┘
   原始 Pod IP    代理 IP       看到的是代理 IP ❌

   解决方案：
   - 启用代理 pass-through 模式
   - 或通过 Downward API 注入 k8s.pod.uid 作为 Resource 属性
     配置 pod_association 匹配 Resource 属性

2. RBAC 权限
   ServiceAccount 需要 get/watch/list 权限：
   - deployments → k8s.deployment.name, k8s.deployment.uid
   - statefulsets → k8s.statefulset.name
   缺少权限 → 静默跳过对应属性的富化 ❌

3. 内存消耗
   ┌─────────────────────────────────────────┐
   │ Gateway 模式（Deployment/StatefulSet）  │
   │ 每个 Pod 缓存整个集群的元数据           │
   │ 内存 ∝ 集群大小                          │
   │                                         │
   │ DaemonSet 模式                          │
   │ 每个 Pod 只缓存本节点元数据              │
   │ 内存 ∝ 节点上 Pod 数量                   │
   └─────────────────────────────────────────┘
```

---

## 参考实现

以下参考实现与本蓝图密切相关：

| 组织 | 规模 | 架构特点 | 相关指南 |
|------|------|---------|---------|
| [Adobe](../reference-implementations/adobe.md) | 大型企业，数千 Collector | 三层 Collector 管道，信号级隔离 | 指南 1, 2, 3 |
| [Mastodon](../reference-implementations/mastodon.md) | 全球规模，小团队 | 单层简单架构，尾部采样 | 指南 1, 4 |
| [Skyscanner](../reference-implementations/skyscanner.md) | 24 集群，1000+ 微服务 | 双层 Agent + Gateway，Istio 集成 | 指南 3, 4 |

---

## 链接引用

[1]: https://platformengineering.org/talks-library/platform-as-a-product
[2]: /docs/concepts/semantic-conventions/
[3]: /docs/concepts/resources/
[4]: /docs/concepts/context-propagation/
[5]: /docs/guidance/
[6]: /docs/languages/sdk-configuration/
[7]: /docs/concepts/instrumentation/libraries/
[8]: /docs/specs/otel/library-guidelines/#opentelemetry-client-generic-design
[9]: /docs/specs/otel/metrics/sdk/#view
[10]: /docs/specs/otel/trace/sdk/#span-processor
[11]: https://github.com/open-telemetry/weaver
[12]: /blog/2025/otel-weaver/
[13]: /docs/specs/semconv/otel/sdk-metrics/
[14]: /docs/collector/deploy/gateway/
[15]: https://github.com/open-telemetry/opentelemetry-collector/tree/main/processor/memorylimiterprocessor/README.md
[16]: /docs/collector/internal-telemetry/
[17]: /docs/specs/otel/metrics/#programming-model
[18]: /docs/specs/otel/trace/api/#span-creation
[19]: /docs/specs/otel/logs/api/#emit-a-logrecord
[20]: /docs/specs/otel/metrics/sdk/#meterprovider
[21]: /docs/specs/otel/trace/sdk/#tracer-provider
[22]: /docs/specs/otel/logs/sdk/#loggerprovider
[23]: /docs/concepts/sampling/
[24]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/probabilisticsamplerprocessor/README.md
[25]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor/README.md
[26]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/loadbalancingexporter/README.md
[27]: /docs/specs/otel/metrics/sdk/#exemplar
[28]: https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/pkg/ottl/README.md
[31]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/redactionprocessor/README.md
[32]: https://github.com/open-telemetry/opentelemetry-operator/blob/main/docs/getting-started/compatibility.md#compatibility-matrix
[33]: https://github.com/open-telemetry/opentelemetry-operator/blob/main/docs/auto-instrumentation/README.md
[34]: /docs/platforms/kubernetes/operator/
[35]: /docs/platforms/kubernetes/operator/automatic/
[36]: /docs/zero-code/
[37]: /docs/languages/
[38]: /docs/languages/sdk-configuration/declarative-configuration/
[39]: https://kubernetes.io/docs/concepts/workloads/pods/downward-api/
[40]: /docs/specs/otel/configuration/sdk-environment-variables/
[41]: https://github.com/open-telemetry/opentelemetry-specification/blob/main/spec-compliance-matrix.md#environment-variables
[42]: /docs/zero-code/java/agent/configuration/
[43]: https://github.com/open-telemetry/opentelemetry-js/blob/main/experimental/packages/opentelemetry-sdk-node/src/types.ts
[44]: /docs/platforms/kubernetes/helm/
[45]: /docs/platforms/kubernetes/operator/horizontal-pod-autoscaling/
[46]: https://github.com/open-telemetry/opentelemetry-collector/tree/main/exporter/otlpexporter/README.md
[47]: https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/otlphttpexporter/README.md
[48]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/extension/storage/filestorage/README.md
[49]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/k8sattributesprocessor/README.md
[50]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/attributesprocessor/README.md
[51]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/filterprocessor/README.md
[52]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/resourceprocessor/README.md
[53]: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/transformprocessor/README.md
[54]: /docs/collector/components/processor/
[55]: /docs/collector/components/connector/
[56]: /docs/specs/semconv/otel/
[57]: /docs/collector/troubleshooting/
[61]: /docs/collector/configuration/#location
[62]: https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/k8sattributesprocessor/README.md#production-deployment-guide
