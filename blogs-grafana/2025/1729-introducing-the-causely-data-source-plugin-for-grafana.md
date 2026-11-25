# Causely 数据源插件登陆 Grafana

> 原文标题：Introducing the Causely data source plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-causely-data-source-plugin-for-grafana/
> 发布日期：2025-04-26

---


## 核心要点

- 1. 安装 Causely 插件
- 2. 把你的 Causely 部署连接到 Grafana 实例
- 3. 把 Causely panel 加到你的 dashboard 中
- 理解每个根因的影响范围与可能的修复路径
- orm 专为减少手动关联、告警风暴与事故期间靠猜的情况而打造

## 导读

*Endre Sara 是 Causely 的联合创始人，在那里他正在构建一个因果推理平台，以持续保障服务可靠性并消除人工排障。此前，Endre 曾任 Turbonomic 高级工程副总裁，以及 Goldman Sachs 的副总裁。*（全文分 3 个小节展开。）

---

在 Causely，我们相信可观测性工具不应只是收集更多数据——它们应该让你真正理解这些数据。这就是为什么我们构建了一个实时分析因果关系的系统，帮团队理解应用**为什么**会劣化，而不只是**何时**发生了什么。

Causely 平台是一个由因果图（causal graph）驱动的系统，它会自动摄取指标、Trace 与日志，并推断应用与基础设施故障及异常的根因。我们的 Causal Reasoning Platform 专为减少手动关联、告警风暴与事故期间靠猜的情况而打造。今天我很高兴向大家介绍全新的 Causely 数据源插件 for Grafana。

## 为什么做一个 Grafana 插件？

我们为 Grafana 构建 Causely 数据源插件，是因为已经有太多工程师"住"在这些 dashboard 里，用它来获得跨组织可观测性栈的一致可视化与告警体验。

有了 Causely 插件，用户可以在查看指标、Trace 与日志的同时看到应用问题的成因，无需切换工具。Causely 还与 Alertmanager 集成，用诊断上下文丰富告警，让事故响应工作流更快、更聚焦。

![](https://grafana.com/media/blog/2025/04/causely/causely-grafana-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

除了技术层面的考量，当我们思考谁是最理想的合作伙伴来完成这个使命时，Grafana Labs 脱颖而出：它对 OpenTelemetry 等开放标准的深度支持、对透明度的坚持，以及包括 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 在内不断壮大的云原生工具生态。

## 我们对开源的投入

Causely 以构建于开源之上并为开源做贡献为荣。我们是 OpenTelemetry 社区的积极参与者，而这个插件我们也设计成对所有 Grafana 用户开放且可扩展。

除了支持开放标准，我们团队还向上游关键插桩项目提交贡献，包括 [Go Redis](https://github.com/redis/go-redis/pull/2826)、[Node.js 数据库插桩](https://github.com/open-telemetry/opentelemetry-js-contrib/pull/1916)、[Go GraphQL](https://github.com/ravilushqa/otelgqlgen/pull/176) 与 [Beyla](https://github.com/grafana/beyla/pull/1247)。我们相信可观测性应当是开放的、可扩展的、由社区驱动的。

这份投入的关键一环是我们对 Beyla 的使用——一个开源、基于 eBPF 的自动插桩 agent。Beyla 是 Causely 的核心组件，它让用户能快速上手：无需 sidecar、无需改代码，自动从 Kubernetes 环境采集 Trace 与指标。它帮我们以低摩擦的方式快速交付价值，同时不干扰开发者的工作流。

而 Causely 的 Grafana 插件则把这些智能带入 Grafana，让它对你的团队真正可行动。

## Causely + Grafana：如何工作

把 Causely 引入 Grafana，形成一个强力的闭环：在你团队既有工作流内把可观测性与根因分析配成一对。

有了 Causely 与 Grafana，你可以：

- 即时查看环境中所有活跃异常的根因
- 实时看到影响你服务的最高优先级问题
- 在 SLO 被突破之前识别出处于风险中的 SLO
- 自动把识别出的根因送入 Alertmanager
- 理解每个根因的影响范围与可能的修复路径

想进一步了解 Causely 如何工作，请看我们的[产品页](https://www.causely.ai/product)。

上手很直接：

1. **安装 Causely 插件。** 它可在 Grafana 的[数据源插件目录](https://grafana.com/grafana/plugins/esara-causely-app/?pg=blog&plcmt=body-txt)中找到，也可以通过 [GitHub](https://github.com/esara/grafana) 安装。
2. **把你的 Causely 部署连接到 Grafana 实例。** 无需改动插桩，因为 Causely 使用 Beyla 自动从你的 Kubernetes 工作负载摄取遥测数据。
3. **把 Causely panel 加到你的 dashboard 中。** 连接完成后，你就能看到根因、理解影响，并在问题升级之前抢先处理。

完整搭建步骤见 [Causely 插件文档](https://grafana.com/grafana/plugins/esara-causely-app/?tab=installation&pg=introducing-the-causely-data-source-plugin-for-grafana&plcmt=in-text)。

想开始看到根因而非只是症状？今天就试试 Causely 插件 for Grafana！更多信息请访问 [Causely.ai](http://causely.ai)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace 与 dashboard 最简单的方式。你可以*[*注册*](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)*我们的慷慨永久免费额度，并了解我们适配各种用例的套餐。*

---

下图示意 Causely 如何把"因果图"这一层嵌入既有的可观测性栈：

```
   ┌───────────┐  ┌───────────┐  ┌───────────┐
   │  Metrics  │  │  Traces   │  │   Logs    │   原始遥测
   └─────┬─────┘  └─────┬─────┘  └─────┬─────┘
         │              │              │
         │        ┌─────┴─────┐        │         Beyla（eBPF）
         │        │ 采集来源  │◀───────┘         无需改代码
         │        └─────┬─────┘
         └──────────────┼──────────────┘
                        ▼
          ┌──────────────────────────────┐
          │  Causely Causal Graph        │
          │  · 摄取 metrics/traces/logs  │
          │  · 推断根因（root cause）    │
          │  · 预判 SLO 风险             │
          └───────┬──────────────┬───────┘
                  │              │
                  ▼              ▼
        ┌──────────────────┐  ┌──────────────────┐
        │ Grafana          │  │ Alertmanager     │
        │ Causely 数据源   │  │ 告警带上诊断上下文│
        │ 与指标并排展示   │  └──────────────────┘
        └──────────────────┘
```

> 💡 **译注**：Causely 属于 **RCA（root cause analysis）类产品**，它并不替代 Prometheus/Loki/Tempo，而是叠在它们之上做"跨信号关联"。这也是它必须做成 Grafana 数据源插件的原因：根因结论只有和原始指标并排展示在同一张 dashboard 上，工程师才愿意相信并使用它；如果是另一个独立 UI，就等于又多了一个要切换的工具。

> 💡 **译注**：`Beyla` 是 Grafana 的 eBPF 自动插桩 agent，通过在内核侧拦截网络与系统调用自动生成 span 与 RED 指标。用它作为采集层意味着 **Causely 的接入门槛不取决于你的代码是否已插桩**——这对遗留应用或第三方二进制尤其重要，也是文中强调"no sidecars, no code changes"的实际含义。

---

## 总结

**关键结论**

- 1. 安装 Causely 插件
- 2. 把你的 Causely 部署连接到 Grafana 实例
- 3. 把 Causely panel 加到你的 dashboard 中

**行文脉络**

- 为什么做一个 Grafana 插件？
- 我们对开源的投入
- Causely + Grafana：如何工作

*（本段由正文结构与核心要点自动整理。）*
