# OpenTelemetry Collector 迈向 v1 的路线图

> 原文标题：The roadmap to v1 for the OpenTelemetry Collector
> 原文链接：https://opentelemetry.io/blog/2024/collector-roadmap/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Collector 尽管已在生产环境广泛使用，但一直未正式发布 v1.0 稳定版
- 社区要求正式稳定化以获得长期支持保证、满足企业采用策略、推动 OpenTelemetry 成为 CNCF 毕业项目
- 这一路线图为项目提供了清晰可达成的目标，避免分散精力，并向新贡献者明确当前重点

## 导读

[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 是 OpenTelemetry 中非常受欢迎的组件，已经进行了相当长时间的开发。它是一个二进制程序，允许接收多种格式的遥测数据，进行转换后发送到目的地。过去几年在各种博客文章和演讲中对 Collector 有诸多介绍。如果你还没有机会了解 Collector，这里有一份相关演讲的小清单：

---

- [Connected Observability Pipelines in the OpenTelemetry Collector - Dan Jaglowski](https://www.youtube.com/watch?v=uPpZ23iu6kI)
- [OpenTelemetry Collector Antipatterns - Adriana Villela](https://opentelemetry.io/blog/2024/otel-collector-anti-patterns/)
- [Telemetry Showdown: Fluent Bit Vs. OpenTelemetry Collector - Henrik Rexed](https://www.youtube.com/watch?v=ykq1F_3PmJw)
- [OpenTelemetry Collector Deployment Patterns - Juraci Kröhling](https://www.youtube.com/watch?v=WhRrwSHDBFs)
- [OTTL Me Why Transforming Telemetry in the OpenTelemetry Collector Just Got Better - Tyler Helmuth & Evan Bradley](https://www.youtube.com/watch?v=uVs0oUV72CE)
- [Manage OpenTelemetry Collectors at scale with Ansible - Ishan Jain](https://opentelemetry.io/blog/2024/scaling-collectors/)

Collector 已经成为希望通过采用 OpenTelemetry 来改进系统遥测数据的组织的核心组件。世界各地的组织已经采用了它，并通过管道成功处理大量数据，正如以下演讲所记录的：

- [Adopting OpenTelemetry Collector @ eBay - Swapping Engines Mid Flight - Vijay Samuel](https://www.youtube.com/watch?v=tZJd6W-CIcU)
- [Ingesting 6.5 Tb of Telemetry Data Daily Through OpenTelemetry Protocol and Collectors - Gustavo Pantuza](https://www.youtube.com/watch?v=aDysORX1zIs)
- [Today, Not Tomorrow: Scalable Strategies for Migrating to OpenTelemetry - Jason Anderson & Kevin Broadbridge](https://www.youtube.com/watch?v=iPGd9_aYu-A)
- [How and Why You Should Adopt and Expose OSS Interfaces Like OTel & Prometheus - Daniel Hrabovcak & Shishi Chen](https://www.youtube.com/watch?v=D71fK2MFreI)
- [Why, How to, and Issues: Tail-Based Sampling in the OpenTelemetry Collector - Reese Lee](https://www.youtube.com/watch?v=l4PeclHKl7I)

几个月前，社区[发出呼吁](https://github.com/open-telemetry/community/issues/1971)，要求宣布 OpenTelemetry Collector 稳定。

![Can haz Collector v1?](https://opentelemetry.io/blog/2024/collector-roadmap/can-haz-collector.png)

你可能会问自己：“为什么会有人希望 Collector 被宣布为稳定？你刚刚才说它已经在生产中使用了！”没错，Collector 及其配置在核心组件方面已经相当稳定了一段时间。然而，对于希望采用 Collector 的各种组织来说，“非官方稳定”还不够好：

- 官方 v1 将表明 OpenTelemetry 社区准备好提供长期支持，并且不引入向后不兼容的变更（除非提升主版本号）。
- 有政策不使用预发布软件的组织将能够开始采用 Collector。
- Collector 的稳定性有助于社区推动 OpenTelemetry 成为 CNCF 毕业项目。

> 💡 **译注**：CNCF Graduated project（毕业项目）是 CNCF 中成熟度最高的项目层级，表示项目已具备完善的治理、广泛的采用和稳定的发布。

稳定化请求遭到了维护者的反对，因为将任何东西称为 1.0 都会无限期地设定预期。这引发了一系列讨论和会议，Collector 的维护者们聚集在一起，决定 1.0 对 Collector 究竟意味着什么。

经过大量反复讨论后，我们决定了一个有限的范围作为关注重点：

1. 一个只包含 OTLP receiver 和 OTLP exporter 的 Collector 发行版。
2. Collector 组件依赖的各个 Go 模块也必须按照项目的
   [版本控制指南](https://github.com/open-telemetry/opentelemetry-collector/blob/f0c7a8b5077040e9946020ed3496fe8d262009fd/VERSIONING.md?from_branch=main#general-go-api-considerations)
   标记为稳定。

除此之外，根据用户反馈，贡献者希望改进以下几个方面：

- Collector 自身产生的遥测数据：
  - Traces、metrics 和 logs 必须可通过 OTLP 提供。
  - 遥测数据的配置必须遵循配置 schema。
- Collector 的可扩展性：
  - 必须改进队列、背压和错误的处理。
  - 为终端用户提供清晰的基准测试和性能预期。
- 配得上作为关键基础设施的稳定组件的整体文档。

[路线图](https://github.com/open-telemetry/opentelemetry-collector/blob/af92ca87d82026e700c29eea922f23e3a8aff2dc/docs/ga-roadmap.md?from_branch=main)
已发布在 Collector 仓库中，并创建了里程碑来跟踪进行中的工作。为了确保工作成功，交付物的范围被限制为提供：

- 一个清晰且可实现的目标
- 不分心所需的专注
- 向新贡献者传达项目关注方向的信号

如下方架构所示，稳定的 Collector 发行版范围被聚焦于 OTLP receiver 与 exporter 之间的核心数据通路：

```
        数据源                        Collector (v1 稳定发行版)                       后端
        ┌──────────┐     OTLP     ┌─────────────────────────┐     OTLP     ┌────────┐
        │ 应用/   │─────────────▶│ otlp receiver          │─────────────▶│Jaeger/ │
        │ Agent    │              │ → processor (batch 等)  │              │Tempo/  │
        │          │              │ → otlp exporter        │              │Prometheus
        └──────────┘              └─────────────────────────┘              └────────┘
```

正如你在
[项目看板](https://github.com/orgs/open-telemetry/projects/83)
上看到的，还有很多工作要做，但大家对此充满热情。如果你热心帮忙，可以通过在 GitHub 上的任何一个 open issue 上评论来联系，或者参加每周三举行的 Collector SIG 会议。要快速了解 1.0 进展，可以查看跟踪
[issue](https://github.com/open-telemetry/opentelemetry-collector/issues/9375)。

---

## 总结

**关键结论**

- OpenTelemetry Collector 尽管已在生产环境广泛使用，但一直未正式发布 v1.0 稳定版
- 社区要求正式稳定化以获得长期支持保证、满足企业采用策略、推动 OpenTelemetry 成为 CNCF 毕业项目
- 这一路线图为项目提供了清晰可达成的目标，避免分散精力，并向新贡献者明确当前重点

*（本段由正文结构与核心要点自动整理。）*
