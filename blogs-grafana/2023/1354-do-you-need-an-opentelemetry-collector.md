# 你需要 OpenTelemetry Collector 吗？

> 原文标题：Do you need an OpenTelemetry Collector?
> 原文链接：https://grafana.com/blog/do-you-need-an-opentelemetry-collector/
> 发布日期：2023-11-22

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 它们可以在一个地方统一管理
- 但在真实部署中，我们会遇到很多必须要在中间放一个 collector 的理由
- 当然，如果应用写法能避免这点会更好，但这是人们常遇到的场景
- 最近发布的 Adaptive Metrics 特性让成本决策可以在后端做出，取得了长足进展，但许多组织仍希望从源头控制发送量

## 导读

当你使用 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) SDK 从基础设施或应用收集日志、指标与 trace 时，你会发现很多资料里人们都在用 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 与 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)。他们从发送遥测数据的应用或基础设施开始，数据被送到 collector，collector 再把它送到 Grafana 这类后端，后端可能执行包括可视化在内的许多功能。架构长这样：（全文分 5 个小节展开。）

---

%3Aquality(90)%2F&w=3840&q=75)

本文的目的是讨论这些中间 collector 为什么如此流行 —— 以及为什么最终是被推荐的。别担心，我不让你等包袱：如果你想以任何频率收集任何规模的遥测数据，你都应该用 collector。下面我们就细说其中缘由。

## 什么是 collector，我需要一个吗？

上图中中间的遥测「Collector」是一个能连接各类数据源以收集遥测（日志、指标、trace）的工具。这些 collector 充当中间人，从不同地方抓取并收集数据，再传给存储后端，从而把数据收集与存储的复杂性抽象掉。这种 collector 模式在遥测世界里很常见；[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 也被用作中间件，例如从 NGINX 这类应用收集指标再送给 Grafana。

但如果应用已经在推送遥测数据，为什么还要多管一个软件组件，而不是直接把遥测发到后端？毕竟，通过给 OTel SDK 配置这样的环境变量，确实可以不用 collector 或 agent 而直接发到 [Grafana 的 OpenTelemetry Protocol（OTLP）端点](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/otlp/send-data-otlp/?pg=blog&plcmt=body-txt)：


```
OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_ENDPOINT=https://otlp-gateway-prod-us-east-0.grafana.net/otlp
HEADER="Basic $(echo -n $GRAFANA_INSTANCE_ID:$TOKEN | base64)"
OTEL_EXPORTER_OTLP_HEADERS="Authorization=$HEADER"
OTEL_TRACES_EXPORTER=otlp
OTEL_METRICS_EXPORTER=otlp
OTEL_LOGS_EXPORTER=otlp
OTEL_SERVICE_NAME="my-cool-service"
```

%3Aquality(90)%2F&w=3840&q=75)

这种配置对测试环境够用。但在真实部署中，我们会遇到很多必须要在中间放一个 collector 的理由。

## 支持 collector 的理由之一：过滤敏感数据

一个常见情形：你在从某个不是你写的服务采集遥测，而这个服务恰好会记录自己的 API token；或者它记录了某类用户输入，而用户可以输入国民身份号码、信用卡号等敏感值。当然，如果应用写法能避免这点会更好，但这是人们常遇到的场景。

如果遥测是从基础设施或应用直接写到 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 这类后端，你就有一个潜在问题：任何有权访问你 Grafana 系统的人都可能看到用户 PII，而不只是发送它的基础设施的所有者。

%3Aquality(90)%2F&w=3840&q=75)

没有 collector，这很难处理；有了它，就相当直接。

在文档中，OTel Collector 把这些内容归在「[transforming telemetry](https://opentelemetry.io/docs/collector/transforming-telemetry/)」下。你可以配置一个 processor 来脱敏信息，大致如下：创建一个 processor，然后把它插入 logs pipeline。


```
processors:
  transform/redact_info:
    error_mode: ignore
    log_statements:
    - context: log
      statements:
      - replace_all_matches(attributes, "secret_value", "********")

service:
  pipelines:
    logs:
      receivers: [...]
      processors: [transform/redact_info, abc]
      exporters: [...]
```

在 Grafana Agent 中，你可以用封装好的 [otelcol.processor.transform](https://grafana.com/docs/agent/latest/flow/reference/components/otelcol.processor.transform/?pg=do-you-need-an-opentelemetry-collector&plcmt=in-text) 组件配合 Flow 配置做同样的事：


```
otelcol.processor.transform "redact_info" {
  error_mode = "ignore"

  log_statements {
    context = "log"
    statements = [
      "replace_all_matches(attributes, \"secret_value\", \"********\")",
    ]
  }
}
```

## 支持 collector 的理由之二：管理成本

collector 的第二个用例：在发送前清洗与过滤遥测数据，以此帮你管理账单。因为 Grafana [按摄入数据量（GB）计费](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/contract-pricing-terms/?pg=blog&plcmt=body-txt)，你可以用 collector 丢掉那些你确定不会被用到、或特别占空间的数据。换句话说：发多少，就花多少。

最近发布的 [Adaptive Metrics](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt) 特性让成本决策可以在后端做出，取得了长足进展，但许多组织仍希望从源头控制发送量。而如果你跑的是 Grafana OSS 或 Grafana Enterprise，你发送的数据量终究要落到某块磁盘上，按量计费。

%3Aquality(90)%2F&w=3840&q=75)

对遥测数据「乱喷一通」（spray and pray）在成本和隐私/治理两方面都有风险。在应用层控制发送内容通常意味着改应用代码。虽然 Grafana 通过 Adaptive Metrics 在后端层提供了一定控制，但中间的 collector 才是控制发送内容最有力的方式。

## 支持 collector 的理由之三：解耦

直接把遥测上报给后端，在你刚起步或正在开发新服务时看起来是个方便选择。你可以在开发过程中观测该服务，并在敏感信息进入流程前发现它。若情况如此，也许你确实不需要那套清洗与过滤。又或者你是[手工给应用插桩](https://opentelemetry.io/docs/concepts/instrumentation/manual/)，因此也不存在过度上报。

这样能work！但这种做法的问题在于，服务现在与某个后端端点紧密耦合。如果你的服务在私有网络中、无法访问公网，这就不行。而如果你指向 Grafana OSS 或 Grafana Enterprise，这可能就有麻烦。当你需要对自己的 Grafana 实例做维护（可能带来少量停机）时，服务在那段时间无法上报遥测，中间也没有任何「缓冲」。

更糟的是：如果端点变了，你可能得重启服务，因为它的环境配置指向了错误的地方。这些就是把遥测上报服务直接耦合到后端的缺点。

当你拥有大量微服务、或几百台不同的 Linux 机器时，这个问题会变得尤其尖锐。把所有那些遥测上报方都配置为指向单个 collector（[或 collector 集群](https://grafana.com/docs/agent/latest/static/operation-guide/?pg=do-you-need-an-opentelemetry-collector&plcmt=in-text#horizontal-scaling)）显然更合理。这些 collector 带来了大得多的运维灵活性，因为：

- 它们可以在一个地方统一管理
- 你的应用与基础设施只与 collector 耦合
- 由 collector 负责把信息路由到之后的目的地

%3Aquality(90)%2F&w=3840&q=75)

最后一个考量是切换后端。如果你要从另一个可观测性平台切到 Grafana，或从 Grafana Enterprise 迁到 Grafana Cloud，只改动架构中的 collector 层要比修改全部应用容易得多。

## 那么有没有不带 collector 的时候？

取决于你是谁。如果你在做一次性项目，或某个服务还在早期开发阶段，不带 collector 大概也没问题。

但也有人需要一步步照着文档给生产系统插桩。例如，如果你是负责多个不同代码库的 SRE，你的约束就完全不同。有时你可以直接改应用或基础设施，有时你绝对不想改，因为那不是你的东西，或者它已经在生产环境。

对那些直接修改应用/基础设施、且清楚这里限制与考量的人，不带 collector 是可以的。但对大多数人而言，collector 在几乎所有场景下都有益。因此你会看到 Grafana Labs 出品的文档大多在引导人们使用 collector，以从源头避开我们能够预见的那些坑（耦合问题、维护、数据量与治理问题）。

下图对比直连与经 collector 两条路径：

```
  直连（无 collector）
  ┌────────────┐   OTLP + Basic Auth   ┌──────────────────┐
  │  应用 /    │──────────────────────▶│ Grafana Cloud    │
  │  基础设施   │                       │ OTLP Gateway     │
  └────────────┘                       └──────────────────┘
   · 端点变更 → 改环境变量、可能要重启
   · 后端维护 → 期间数据直接丢失，无缓冲
   · 敏感字段 → 原样入库，PII 无拦截点
   · 私有网络 → 无法直连公网端点

  经 collector
  ┌────────────┐   OTLP    ┌──────────────────────┐   OTLP   ┌──────────┐
  │  应用 /    │──────────▶│ Collector / Agent    │─────────▶│ 后端      │
  │  基础设施   │           │ ├─ processor: 脱敏    │          │ Loki     │
  └────────────┘           │ ├─ processor: 丢弃    │          │ Tempo    │
        ▲                  │ └─ 队列 / 重试 / 批量  │          │ Mimir    │
        │                  └──────────┬───────────┘          └──────────┘
        └── 只与 collector 耦合 ───────┘
            换后端 = 只改 collector 出口配置
```

同一份应用侧配置，在右图里被一次性固定下来，之后所有变更都只发生在中间那一层。

> 💡 **译注**：collector 的「缓冲」能力来自 exporter 的 sending queue 与 retry 机制 —— 数据先入内存（或持久化）队列，失败后按退避策略重试。需要注意这并非无限缓冲：队列满后最旧的数据会被丢弃，所以它只能吸收短时抖动（后端滚动升级、网络抖动），不能替代真正的持久化管道。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。我们最近为慷慨的永久免费套餐新增了特性，包括三名用户可访问全部 Enterprise 插件。此外还有适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 它们可以在一个地方统一管理
- 但在真实部署中，我们会遇到很多必须要在中间放一个 collector 的理由

**行文脉络**

- 什么是 collector，我需要一个吗？
- 支持 collector 的理由之一：过滤敏感数据
- 支持 collector 的理由之二：管理成本
- 支持 collector 的理由之三：解耦
- 那么有没有不带 collector 的时候？

*（本段由正文结构与核心要点自动整理。）*
