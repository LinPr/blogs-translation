# Jaeger v2 发布：把 OpenTelemetry 放进内核

> 原文标题：Jaeger v2 released: OpenTelemetry in the core!
> 原文链接：https://www.cncf.io/blog/2024/11/12/jaeger-v2-released-opentelemetry-in-the-core/
> 发布日期：2024-11-12

---

## 核心要点

- Jaeger v2 是一次**架构重写**：以 OpenTelemetry Collector 框架为底座，再在其上实现 Jaeger 特有的存储、查询与 UI 能力。
- 原生支持 OTLP 数据格式，**省掉 OTLP → Jaeger 内部格式的转换步骤**，既提性能也减代码。
- 多个角色二进制（agent / collector / ingester / query）合并为**单个 `jaeger` 二进制**，用 YAML 配置切换角色；镜像体积约 40MB，v1 约 30MB。
- 新增**尾采样（tail sampling）**能力（复用上游 `tailsamplingprocessor`），同时保留 v1 的 Remote 与 Adaptive 头采样。
- 直接继承 Collector 生态：认证、证书热加载、内部监控、健康检查、z-pages，以及 Kafka exporter/receiver、span-to-metric connector 等扩展。
- 2.0.0 已覆盖 Jaeger 全部核心功能，2025 年继续补齐 Helm Chart、OpenTelemetry Operator 原生支持、ClickHouse 官方存储等。

## 导读

这篇文章由 Jaeger 维护者以项目博客形式发布，宣布 Jaeger v2 正式发布。核心不是「加了多少功能」，而是**换了一个底座**：把 Jaeger 的组件全部重构到 OpenTelemetry Collector 框架上。对读者来说值得关注的有三点：为什么两个项目要合并代码路径、单二进制 + YAML 配置的部署模型长什么样、以及存储读写这条链路在新架构里怎么被抽象成 extension。文末给出了明确的 v2 路线图和迁移文档入口。

---

[Jaeger](https://www.jaegertracing.io/) 是广受欢迎的开源分布式追踪平台，作为 Cloud Native Computing Foundation（CNCF）最早一批毕业项目之一，已经走过了成功的 9 年历程。在超过 60 个版本之后，Jaeger 正以即将发布的 Jaeger v2 庆祝一个重要的里程碑。这个新版本为 Jaeger 各组件带来了新的架构：以 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 框架为基础，并扩展它来实现 Jaeger 独有的功能。它带来了显著的改进与变化，让 Jaeger 更灵活、更可扩展，也与 OpenTelemetry 项目更对齐。

本文会深入 Jaeger v2 的细节，探讨它的设计、功能与收益，分享用户可以从这个令人兴奋的新版本中期待什么，以及项目的下一步。

## OpenTelemetry 基础

OpenTelemetry 是应用插桩的事实标准，为可观测性提供了基础。Jaeger 现在建立在这个项目的基石——OpenTelemetry Collector 之上。Jaeger 是一个完整的追踪平台，包含存储与 UI。OpenTelemetry Collector 通常是采集流水线中的中间组件，用于接收、处理、转换并导出不同类型的遥测数据。两个系统存在一些重叠，例如 `jaeger-agent` 和 `jaeger-collector` 扮演的角色与 OpenTelemetry Collector 能做的事类似，但只针对 traces。

历史上，Jaeger 和 OpenTelemetry Collector 一直在复用彼此的代码。Collector 通过导入 Jaeger 的包来支持旧版 Jaeger 格式的 receiver；Jaeger 则复用 Collector 的 receiver 与数据模型转换器。正因为这种协同效应，让两个项目更紧密地结合，一直是我们一段时间以来的目标。

OpenTelemetry Collector 的设计非常灵活、易于扩展，因此很容易为 Jaeger 的使用场景追加所需组件。

## 功能与收益

通过让 Jaeger v2 的架构与 OpenTelemetry Collector 对齐，我们为用户带来了若干值得期待的功能与收益：

- **原生 OpenTelemetry 处理**：Jaeger v2 原生支持 OTLP 数据格式，省掉了从 OTLP 到 Jaeger 内部数据格式的转换步骤，性能更好。
- **批处理**：OpenTelemetry Collector 的 pipeline 以批（batch）为单位处理数据，这对 ClickHouse 这类「批量插入性能高得多」的存储后端尤其重要。Jaeger v2 得以利用这种基于批的内部流水线设计。
- **熟悉的开发体验**：Jaeger v2 沿用与 OpenTelemetry Collector 相同的配置与部署模型，开发者体验更一致。
- **获得 OpenTelemetry Collector 的能力**：Jaeger v2 继承 Collector 的全部核心特性，包括认证、证书重载、内部监控、健康检查、z-pages 等。
- **更强的采样能力**：Jaeger v2 引入尾采样（tail-based sampling），使用上游的 [OpenTelemetry-contrib processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor)。同时完全支持 Jaeger 原有的 [Remote](https://www.jaegertracing.io/docs/1.62/sampling/#remote-sampling) 与 [Adaptive](https://www.jaegertracing.io/docs/1.62/sampling/#adaptive-sampling) 头采样方式。
- **接入 OpenTelemetry Collector 生态**：Jaeger v2 可以使用大量为 OpenTelemetry Collector 提供的扩展，例如 span-to-metric connector、遥测重写处理器、PII 过滤等。举例来说，我们可以直接复用 Kafka exporter 与 receiver 来复现 Jaeger v1 的 collector-ingester 部署模型，而不必维护任何额外代码。

结果是更精简的代码库，更重要的是让 Jaeger 具备面向未来的能力：随着 OpenTelemetry 演进，Jaeger 始终是开源用户的首选追踪系统。由于两个项目之间紧密集成，OpenTelemetry 与 Jaeger 的兼容性在第一天就能得到支持。这种持续协作会让更多用户更快地采用开源技术。

> 💡 **译注**：这里说的「省掉转换步骤」不只是性能优化。v1 的 Jaeger 有自己的一套内部数据模型（`model.Span`），而 OTLP 是另一套 protobuf 模型，两者之间要反复转换，每次 OTel 语义约定更新都要跟着改转换代码。v2 直接在 Collector 的 `pdata` 模型上工作，等于把「谁适配谁」的问题从根上去掉了——这也是为什么维护者能靠一个社区项目的框架删掉大半个自研代码库。

## 设计与架构

总体而言，Jaeger v2 的架构与一个标准的 OpenTelemetry Collector 非常相似：有若干 *pipeline* 负责接收和处理遥测数据（一个 pipeline 封装了 *receivers*、*processors* 和 *exporters*），还有 *extensions* 负责与遥测处理不直接相关的功能。

```
                    单个 jaeger 二进制（Collector 框架）
   ┌───────────────────────────────────────────────────────────────┐
   │  pipelines                                                    │
   │   ┌──────────┐    ┌───────────┐    ┌──────────────────────┐   │
   │   │ receiver │───▶│ processor │───▶│ exporter             │   │
   │   │  OTLP    │    │ batch /   │    │  (写路径)            │   │
   │   │  Jaeger  │    │ tail      │    └──────────┬───────────┘   │
   │   │  Kafka   │    │ sampling  │               │               │
   │   └──────────┘    └───────────┘               ▼               │
   │                                        ┌──────────────┐       │
   │  extensions                            │   storage    │       │
   │   ┌────────────────────┐               │  extension   │       │
   │   │ query  🔎          │──────────────▶│  (共享存储)  │       │
   │   │ (读取路径 + UI)    │               └──────────────┘       │
   │   └────────────────────┘                                      │
   └───────────────────────────────────────────────────────────────┘
```

Jaeger v2 在如何使用 Collector 框架上做了几个设计决定。

### Query Extension 🔎

Collector 主要面向数据摄取而设计，查询 traces 并在 UI 中呈现属于不在其职责范围内的功能。Jaeger v2 把它实现为一个 Collector extension。

### 单二进制

Jaeger v1 为不同用途提供了多个二进制（agent、collector、ingester、query）。这些二进制被硬编码成执行不同功能，并通过命令行暴露不同的配置项。我们意识到，在 v2 架构里这些复杂性并不必要——只要在配置文件中启用不同组件，就能实现同样的效果。我们也对可执行文件体积做了一些基准测试，发现如果把 Jaeger v2 所有可能的组件打进一个二进制，包括约 3MB（压缩后）的 UI 静态资源，最终得到的容器镜像约 40MB，而 v1 约 30MB。因此，Jaeger v2 只交付一个二进制 `jaeger`，通过 YAML 配置文件适配不同的部署角色，与 OpenTelemetry Collector 完全一致。

```
  v1：多个二进制，各自硬编码角色     v2：一个二进制，配置决定角色
  ┌──────────┐ ┌──────────┐          ┌────────────────────────────┐
  │  agent   │ │ collector│          │        jaeger              │
  └──────────┘ └──────────┘          │  + config-collector.yaml   │
  ┌──────────┐ ┌──────────┐          │  + config-query.yaml       │
  │ ingester │ │  query   │          │  + config-ingester.yaml    │
  └──────────┘ └──────────┘          └────────────────────────────┘
```

### 存储实现

Jaeger 与 OpenTelemetry Collector 都处理遥测数据，但处理方式不同。

- **OpenTelemetry Collector**：专注于单向数据处理（接收、处理、导出）。要存数据，它为每种数据库提供专门的 exporter（例如 Elasticsearch Exporter）。
- **Jaeger**：既要写也要读，允许通过 UI 查询与可视化。这要求有一个共享的存储后端，与 Collector 的做法不同。

Jaeger v2 实现了 storage extension 来抽象存储层。这让查询组件（读路径）与通用 exporter（写路径）都能与各种存储后端交互，而无需为每种后端写专门实现。这种做法提供了灵活性，也保持了对 Jaeger v1 多存储能力的兼容。

## v2 里有什么

- ✅ 单个二进制与 [Docker 镜像](https://hub.docker.com/r/jaegertracing/jaeger)，可通过配置以不同角色运行，例如 collector、ingester、query，并提供针对这些角色的[配置文件模板](https://github.com/jaegertracing/jaeger/tree/main/cmd/jaeger)集合。
- ✅ 支持所有官方存储后端，与 Jaeger v1 完全向后兼容。
- ✅ 支持 Kafka 作为中间队列，兼容 OTLP 与 Jaeger 旧版两种数据格式。
- ✅ 支持主存储与归档存储。
- ✅ 支持 remote 与 adaptive 头采样。
- ✅ 支持尾采样。
- ✅ 服务性能管理（SPM）。
- ✅ 内部可观测性集成到 OpenTelemetry Collector 配置中。
- ✅ 刷新的文档与 [v1→v2 迁移指南](https://www.jaegertracing.io/docs/next-release-v2/migration/)。

▶️ 现在就可以试用 Jaeger v2，更多用法参见 [Getting Started](https://www.jaegertracing.io/docs/next-release-v2/getting-started/) 文档：

```bash
docker run --rm --name jaeger \
  -p 16686:16686 \
  -p 4317:4317 \
  -p 4318:4318 \
  jaegertracing/jaeger:2.0.0
```

## 下一步

2.0.0 版本已经支持 Jaeger 的全部核心功能，但开发会在 2025 年继续，以补齐剩余功能、改进性能并提升整体用户体验。

Jaeger v2 的路线图包含以下里程碑：

- 🚧 Jaeger v2 的 Helm Chart。
- 🚧 OpenTelemetry Operator 原生支持 Jaeger v2。
- 📅 将存储后端实现升级到 Storage v2 接口，以原生使用 OpenTelemetry 数据。
- 📅 支持 ClickHouse 作为官方存储后端。
- 🔮 升级 UI，使其原生使用 OpenTelemetry 数据。
- 🔮 升级 UI，规范化依赖关系视图。

## 借力导师项目 🎓

Jaeger v2 的路线图在设计时就刻意避免大爆炸式重构，而是对现有代码库做增量改进，从而把需要改动的地方压到最少。但这仍然是一大块新开发工作，对于一个由志愿者驱动的项目来说往往难以持续。通过参与 Linux Foundation、CNCF 和 Google 运营的[导师项目](https://www.jaegertracing.io/mentorship/)——例如 LFX Mentorship 与 Google Summer of Code——我们得以吸引新贡献者并推进 Jaeger v2 路线图。对项目和参与实习的同学来说，这都是双赢且有收获的经历。请关注我们下一期导师项目，一起把路线图上的条目做出来。

## 结论

Jaeger v2 代表着 Jaeger 项目向前迈出的重要一步，带来了更好的灵活性、可扩展性，以及与 OpenTelemetry 项目的对齐。凭借原生 OTLP 摄取、简化的部署模型，以及对 OpenTelemetry Collector 能力的继承，Jaeger v2 有望提供更高效、更易扩展的分布式追踪方案。

随着 Jaeger v2 的开发继续推进，我们可以期待一个更健壮、功能更丰富的系统。请关注后续更新，准备好用 Jaeger v2 体验下一代分布式追踪吧！

---

## 总结

- **一句话**：v2 不是功能版本，而是底座版本——从自研组件切换到 OpenTelemetry Collector 框架，由此换来 OTLP 原生、单二进制和整个 Collector 生态。
- **部署变化最大**：v1 的 agent / collector / ingester / query 四个二进制变成一个 `jaeger` 加若干份 YAML 模板；升级时重点检查旧命令行参数有没有对应的配置项。
- **存储要单独理解**：Collector 只有写路径（各数据库专用 exporter），Jaeger 还要读路径，因此 v2 用 storage extension 同时服务 query 与 exporter，这是它和普通 Collector 部署的关键差异。
- **采样能力是净增量**：尾采样可复用上游 `tailsamplingprocessor`，头采样（remote / adaptive）保持 v1 行为不变。
- **仍未完成的部分**：Helm Chart、OpenTelemetry Operator 原生支持、ClickHouse 官方后端、UI 读 OTel 原生数据都在路线图上，2024 年底上生产要先评估这些缺口。
