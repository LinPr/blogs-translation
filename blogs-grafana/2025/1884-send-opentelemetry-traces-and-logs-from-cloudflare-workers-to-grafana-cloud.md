# 从 Cloudflare Workers 向 Grafana Cloud 发送 OpenTelemetry traces 和 logs

> 原文标题：Send OpenTelemetry traces and logs from Cloudflare Workers to Grafana Cloud
> 原文链接：https://grafana.com/blog/send-opentelemetry-traces-and-logs-from-cloudflare-workers-to-grafana-cloud/
> 发布日期：2025-12-04

---


## 核心要点

- Cloudflare Workers 是一个开发者平台，可把 serverless 函数、前端、容器和数据库部署到覆盖全球 330 多个城市的网络中
- 1. 在 Grafana 门户中创建 Grafana Cloud access policy token
- header 名称是 Authorization，值是以 Basic … 开头的 Base64 编码 token
- 2. 在 Cloudflare Workers Observability 中添加 destinations
- 用户体验优化： 客户端分析能揭示哪些浏览器、操作系统或设备主导了你的流量。如果你发现某个浏览器版本表现差，可以复现并修复。语言与地区信息还能为本地化决策或 A/B 测试提供依据

## 导读

Cloudflare Workers 是一个开发者平台，可把 serverless 函数、前端、容器和数据库部署到覆盖全球 330 多个城市的网络中；1. 在 Grafana 门户中创建 Grafana Cloud access policy token；header 名称是 Authorization，值是以 Basic … 开头的 Base64 编码 token。全文分 2 个小节展开。

---

> *注：本文由 Cloudflare 高级产品经理 Nevika Shah 联合撰写。*

[Cloudflare Workers](https://workers.cloudflare.com/product/workers-ai) 是一个开发者平台，可把 serverless 函数、前端、容器和数据库部署到覆盖全球 330 多个城市的网络中。然而随着应用规模增长，拥有合适的可观测性工具来排查问题、监控性能并在问题出现时收到告警，就变得至关重要。

上个月，Cloudflare Workers 宣布支持[导出 OpenTelemetry logs 和 traces](https://blog.cloudflare.com/workers-tracing-now-in-open-beta/)，让你可以把这些数据直接发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。通过采用 [OpenTelemetry Protocol](https://opentelemetry.io/)（OTLP）作为传输层，并在两个平台上都提供简便的配置流程，你可以把 Workers 应用的 traces 和 logs 直接流入你的 Grafana Cloud stack。

新的 [Cloudflare Workers 集成（面向 Grafana Cloud）](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-cloudflare-workers/?pg=blog&plcmt=body-txt)提供预置仪表盘，让你能快速可视化数据并从中获得价值。这包括按请求位置、耗时等属性下钻到 traces 和 logs 的能力。把数据发送到 Grafana Cloud 后，你可以使用：

- [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)，由 [Grafana Tempo](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt) 驱动，提供分布式追踪能力，可跟随一个请求穿过你的 Worker
- [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)，由 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 驱动，存储日志以便你集中检索

## 开箱即用的 traces、logs 和仪表盘

从 Workers 应用导出数据使用的是一条基于推送的流水线，借助 Cloudflare 内置的 Workers Observability 功能 **[Destinations](https://developers.cloudflare.com/workers/observability/exporting-opentelemetry-data/)**，把遥测数据直接转发到 Grafana Cloud。只需填入你的 OpenTelemetry endpoint 就能开始发送——无需安装 agent，也无需管理 sidecar。

配置完成后，你可以自动调查：

- **Traces：** OpenTelemetry spans 会在 Workers 运行时内被自动插桩。对 API 的 subrequest、以及对 [Worker bindings](https://developers.cloudflare.com/workers/observability/traces/spans-and-attributes/)（例如 [R2 Object Storage](https://developers.cloudflare.com/r2/) 和 [Workers Key-Value Store](https://developers.cloudflare.com/kv/)）的调用等 span 会被自动发出并由 Tempo 接收。
- **Logs**：你的 Workers 发出的日志会被转发到 Loki，并建立索引以支持检索与告警。
- **预置仪表盘**：Grafana Cloud 提供为 Cloudflare Workers 遥测数据量身定制的现成面板，让你无需从零搭建仪表盘，就能看到请求量、延迟分布、错误率和地理分布模式。

多个 Worker 可以把数据发往同一个 Grafana Cloud stack，流水线会自动伸缩；没有需要预置或维护的基础设施。

下图示意 Worker 到 Grafana Cloud 的推送链路：

```
  ┌──────────────────────────────┐
  │ Cloudflare Workers（330+ 城市）│
  │  · 自动插桩的 spans          │
  │  · 应用日志                  │
  └──────────────┬───────────────┘
                 │ Destinations（OTLP push）
                 ▼
  ┌──────────────────────────────┐
  │ Grafana Cloud OTLP endpoint  │
  │  /v1/traces  →  Tempo        │
  │  /v1/logs    →  Loki         │
  └──────────────┬───────────────┘
                 ▼
  预置仪表盘 / Traces Drilldown / Logs Drilldown
```

整条链路是 push 模型，没有 agent 或 sidecar 需要你自己运维。

### 实用场景

下面是这类数据用于诊断和管理应用健康度的几个场景：

- **排查特定区域的性能问题：** 如果欧洲用户反馈变慢，把仪表盘过滤到那些 colo，检查延迟分布。你可以用 Tempo 一步步跟随慢 trace，用 Loki 查看错误或长耗时操作是否相关。由于遥测是全球的，你可以把欧洲的模式与其他大洲对比，从而隔离问题。
- **容量与流量规划：** 通过观察各大洲、各时区的请求量趋势，你可以预判增长，并相应调整缓存或计算限额。
- **安全与异常检测：** 来自异常 HTTP 方法或意料之外国家的突然尖峰可能意味着滥用。该集成的实时 metrics 和 logs 能帮助你快速识别这些异常并启动缓解措施。
- **用户体验优化：** 客户端分析能揭示哪些浏览器、操作系统或设备主导了你的流量。如果你发现某个浏览器版本表现差，可以复现并修复。语言与地区信息还能为本地化决策或 A/B 测试提供依据。

## 配置步骤

从高层看，这个集成由两部分构成：

- 在 Cloudflare 仪表盘中配置指向你的 Grafana Cloud OTLP endpoint 的 **[Destination](https://developers.cloudflare.com/workers/observability/exporting-opentelemetry-data/)**
- 给你的 Worker 加一小段配置，告诉 Cloudflare 把 traces 和 logs 发往 Grafana Cloud

### 配置 OTLP destinations

1. **在 Grafana 门户中创建 Grafana Cloud access policy token**。添加新的 OTLP 连接时，Grafana 会显示一个 OTLP endpoint（例如 `https://otlp-gateway-prod-us-east-2.grafana.net/otlp`）以及用于认证的 header 名称/值对。header 名称是 `Authorization`，值是以 `Basic …` 开头的 Base64 编码 token。
2. **在 Cloudflare Workers Observability 中添加 destinations。** 在 Cloudflare 仪表盘中打开 [Workers Observability 页面](https://dash.cloudflare.com/?to=/:account/workers-and-pages/observability/destinations)，添加两个 destination：一个用于 traces，一个用于 logs。对每个 destination，填入 Grafana OTLP endpoint 加上相应后缀（`/v1/traces` 或 `/v1/logs`），并提供上一步得到的 `Authorization` header 及其值。

> 💡 **译注**：`otlp-gateway-prod-us-east-2.grafana.net/otlp` 是 Grafana Cloud 的 OTLP 网关，标准 OTLP HTTP 路径是在其后追加 `/v1/traces`、`/v1/logs`、`/v1/metrics`。Cloudflare 的 Destinations 要求你手工拼上这个后缀，而不是只填网关根地址。

---

## 总结

**关键结论**

- Cloudflare Workers 是一个开发者平台，可把 serverless 函数、前端、容器和数据库部署到覆盖全球 330 多个城市的网络中
- 1. 在 Grafana 门户中创建 Grafana Cloud access policy token
- header 名称是 Authorization，值是以 Basic … 开头的 Base64 编码 token

**行文脉络**

- 开箱即用的 traces、logs 和仪表盘
- 配置步骤

*（本段由正文结构与核心要点自动整理。）*
