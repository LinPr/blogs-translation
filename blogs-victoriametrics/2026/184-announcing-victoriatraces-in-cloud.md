# VictoriaTraces 登陆 VictoriaMetrics Cloud：完整可观测性已经就位

> 原文标题：VictoriaTraces in VictoriaMetrics Cloud: Complete Observability is Here
> 原文链接：https://victoriametrics.com/blog/announcing-victoriatraces-in-cloud/
> 发布日期：2026-09-29

---


## 核心要点

- 你随时可以升配或降配 5. 输入期望的 retention 与存储大小（存储会根据 retention 给出建议值）
- 1. 用你的 VictoriaMetrics Cloud 账号登录 2. 点击 Create Deployment，输入部署名称 3. 选择 AWS 部署所在的区域
- 1. 选择你的部署 2. 进入 Access Tokens 3. Generate 一个具备 Read/Write 权限的新 token 4. 复制 token 值并存到安全的地方
- traces 尚不支持用户自定义的告警规则与 recording 规则（即将支持）
- 随着这次发布，你现在可以在同一个地方管理全部三种信号——metrics、logs 与 traces——并享有你已习惯的 VictoriaMetrics 可预测定价、可靠性与运维简洁性

## 导读

今年早些时候，我们在 VictoriaMetrics Cloud 中上线了 VictoriaLogs，把快速、高性价比的日志管理带给所有人。今天我们推出迈向完整可观测性的最后一个重要步骤：[VictoriaTraces 现已对所有云用户开放](https://victoriametrics.com/products/cloud)。（全文分 4 个小节展开。）

---

随着这次发布，你现在可以在同一个地方管理全部三种信号——metrics、logs 与 traces——并享有你已习惯的 VictoriaMetrics 可预测定价、可靠性与运维简洁性。

## 缺失的那块信号

当你只需要知道「发生了什么」或「发生得多频繁」时，日志和指标够用了。但当一次请求要穿过多个服务时，其中任何一个都可能无法解释问题究竟出在*哪里*。

假设你的仪表盘显示错误率上升，日志里开始出现超时信息。仪表盘的其余部分看起来正常：数据库健康，CPU、内存、网络都正常。那到底哪儿出了问题？

没有 tracing，找问题就是一场试错。超时的那个服务可能是原因，也可能是它下游某个自身不产生错误的依赖拖慢了它。一条分布式 trace 能精确定位到该看哪里。

Cloud 里的 VictoriaTraces 给你一个托管的 tracing 后端，可用来监控与诊断任何分布式系统，例如：

- Kubernetes 中的微服务
- Serverless 架构
- 事件驱动系统
- 多租户 SaaS
- 批处理与数据管道
- AI 训练或推理集群的追踪
- 或者任何由超过几个服务组成的系统

下图示意为什么只有日志与指标时「超时」难以归因，而 trace 能把链路串起来：

```
  只有 metrics / logs：           加上 traces：

   ┌─────────┐                      ┌─────────┐
   │svc-a ⏱ │ 超时日志              │svc-a    │──┐
   └─────────┘                      └─────────┘  │ span 60ms
        │ 谁慢的？                              ▼
        ▼                                ┌─────────┐
   ┌─────────┐   ┌─────────┐             │svc-b    │──┐
   │svc-b ?  │   │svc-c ?  │             └─────────┘  │ span 50ms
   └─────────┘   └─────────┘                          ▼
                                                 ┌─────────┐
                                                 │  db     │──┐
                                                 └─────────┘  │ span 48ms ← 元凶
                                                              ▼
                                                        tail latency
```

## VictoriaTraces in Cloud 怎么工作？

VictoriaMetrics Cloud 中的 VictoriaTraces 是一个完全托管的分布式 tracing 服务。你负责写入、存储与查询分布式 tracing 数据，而不需要自己运行 tracing 后端。

VictoriaMetrics 团队负责供给、鉴权、监控、审计日志、备份、软件更新与部署生命周期。这一切都由我们托管，并受 [VictoriaMetrics Cloud SLA](https://victoriametrics.com/legal/cloud/terms-of-service/#service-levels) 覆盖。

### 部署

开始你的第一个 VictoriaTraces 部署：

1. 用你的 VictoriaMetrics Cloud 账号登录
2. 点击 **Create Deployment**，输入部署名称
3. 选择 AWS 部署所在的区域

   
4. 选择档位。你随时可以升配或降配
5. 输入期望的 retention 与存储大小（存储会根据 retention 给出建议值）

   
6. 点击 **Create**

就这样。你的 VictoriaTraces 部署通常几分钟内就能用了。如果有疑问，看看[快速开始](https://docs.victoriametrics.com/victoriametrics-cloud/get-started/)指南，或者[联系我们](https://victoriametrics.com/contact-us/)。

### 发送数据

现在该发数据了。VictoriaMetrics Cloud 中的 VictoriaTraces 接收 OpenTelemetry Protocol（OTLP）。

这让你能从极其多样的来源采集分布式 tracing 数据。

开始发送数据之前，你需要一个 write token：

1. 选择你的部署
2. 进入 **Access Tokens**
3. **Generate** 一个具备 Read/Write 权限的新 token
4. 复制 token 值并存到安全的地方。

接下来，你需要 endpoint URL：

1. 选择你的部署
2. 进入 **Overview**
3. 复制 **Endpoint** 旁边显示的 URL

通过 HTTP 接入你的 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)、Grafana Alloy、[vtagent](https://docs.victoriametrics.com/victoriatraces/vtagent/)，或者直接用 [OTel SDK](https://docs.victoriametrics.com/victoriatraces/data-ingestion/opentelemetry/) 把分布式 tracing 数据发到 VictoriaMetrics Cloud。下面的片段展示如何配置 OTLP Collector，把 endpoint URL 与 access token 填进去。

```
exporters:
  otlphttp/victoriatraces:
    traces_endpoint: https://<DEPLOYMENT_ENDPOINT_URL>/insert/opentelemetry/v1/traces
    headers:
      Authorization: "Bearer <ACCESS_TOKEN>"
    compression: gzip
    encoding: proto

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlphttp/victoriatraces]
```

### 分析

用内置 UI 通过 LogsQL 查询你的数据，这也是 VictoriaLogs 使用的同一套查询语言。

要访问 UI，在部署菜单里选择 **Explore**。

VictoriaTraces 内置 UI

在这里你可以用 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/) 直接查询 traces 数据。UI 会根据你部署里的数据展示可用的过滤器。

### 集成

要在仪表盘里可视化数据，接入 Grafana 或 Jaeger，使用 Jaeger 或 Tempo 数据源即可。下面是 Grafana 搭配 VictoriaTraces 能做出来的一点效果。

Grafana 展示某个 span 的耗时。

分布式 tracing 数据的时间视图。

服务依赖图。

所有集成指南都在 VictoriaMetrics Cloud 控制台的 **Integrations** 区域。

VictoriaMetrics Cloud 中的集成指南。

## 可预测的定价：容量档位

和 Cloud 里的其他一切一样，VictoriaTraces 采用容量档位（capacity tiers）售卖。这让成本容易预测。用量波动时你可以升档或降档。

按预期写入的数据量选择容量档位。

| 档位 | Span 写入速率（spans/s） | 数据写入速率（MB/s） | 24 小时内新增 stream 数 |
| --- | --- | --- | --- |
| 1 | 800 | 0.8 | 50 |
| 2 | 1200 | 1.2 | 60 |
| 3 | 2200 | 2.0 | 60 |
| 4 | 3200 | 3.2 | 80 |
| 5 | 5000 | 4.5 | 80 |

以及按你预期的查询负载。

| 档位 | 数据读取速率（GB/s） | 单次查询读取量（GB） |
| --- | --- | --- |
| 1 | 4.6 | 4 |
| 2 | 11.49 | 6 |
| 3 | 16.37 | 9.2 |
| 4 | 19.64 | 11.9 |
| 5 | 21.9 | 14.9 |

点击几下就能切换档位，且不丢任何数据。如果你需要帮助，我们可以随时提供[按需的 POC（概念验证）](https://victoriametrics.com/products/cloud/#cloudpocrequest)，为你的场景找出最合适的方案。

> 💡 **译注**：这里的 **stream** 是 VictoriaTraces 里的存储单元概念，大致对应「一组共享相同资源属性的 trace 数据流」，与 VictoriaLogs 的 stream 概念一脉相承而非 Prometheus 的 series。因此「24 小时内新增 stream 数」这个限度，衡量的是你标签组合的新鲜度——一旦属性组合爆炸（例如把用户 ID、请求 ID 放进 resource attributes），会很快撞到上限，而不是撞到写入速率上限。调 tracing 时优先怀疑 resource attributes 的基数，比怀疑 span 数量更有用。

## 常见问题

**可以用哪些协议发送 traces？** 在 VictoriaMetrics Cloud 中，VictoriaTraces 只接受基于 HTTP 的 OTLP，通过单一 traces endpoint 写入。自建的 VictoriaTraces 也支持 OTLP/gRPC，但 Cloud 在上线阶段不提供。

**我的 exporter 配的是 OTLP/gRPC，要改什么？** 大多数情况下改一行：把 `otlp` exporter 换成 `otlphttp`，并指向你的部署 endpoint。这是最常见的配置问题，如果分布式 tracing 数据没到，先查这里。注意 Kubernetes 系统组件（kube-apiserver、kubelet）默认通过 gRPC 在 4317 端口导出 OTLP，所以中间需要一个 OpenTelemetry Collector 接收 gRPC 再以 HTTP 导出。

**哪些 collector 与 agent 可用？** OpenTelemetry Collector 及其任意发行版、Grafana Alloy，以及直接从应用导出、完全不用 collector 的 OpenTelemetry SDK。Fluent Bit 也可以，它的 OpenTelemetry 输出支持 traces 且仅走 HTTP。

**我需要给服务重新插桩吗？** 不需要。如果你已经在发 OTLP，只需要改一个 endpoint。如果你用的是 Jaeger 或 Zipkin 插桩，运行带 `jaeger` 或 `zipkin` receiver 的 OpenTelemetry Collector，它会在出口把数据转换成 OTLP。

**我能把 traces 与 metrics、logs 关联起来吗？** 目前还不能自动关联。你可以手动关联共享属性的分布式 tracing 数据与日志，这样 Grafana 的关联功能可以把日志行里的 `trace_id` 链接到对应 trace，也能反向链接。自动的跨信号关联在路线图上。更多细节见[关联指南](https://docs.victoriametrics.com/opentelemetry/#correlations)。

**上线时 VictoriaTraces on VictoriaMetrics Cloud 有哪些限制？** 上线时存在以下限制。

- 单节点部署，无高可用、无副本。
- 仅支持基于 HTTP 的 OTLP，不支持 gRPC。
- traces 尚不支持用户自定义的告警规则与 recording 规则（即将支持）。

**价格是多少？** 你选择一个容量档位，按小时计量，加上存储与网络出口费用。按 span 写入、存储或查询都不额外收费，也没有按主机或按用户的费用。会推动账单变化的只有切换档位与调整 retention，而这两件事都是你有意为之。

**我能先试用吗？** 可以。新账号有 200 美元额度，可在 30 天内使用，无需信用卡。我们也会按需为现有 Cloud 用户提供免费额度来测试 VictoriaTraces。

- [victoriatraces](https://victoriametrics.com/blog/tags/victoriatraces/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [roadmap](https://victoriametrics.com/blog/tags/roadmap/)

---

## 总结

**关键结论**

- 你随时可以升配或降配 5. 输入期望的 retention 与存储大小（存储会根据 retention 给出建议值）
- 1. 用你的 VictoriaMetrics Cloud 账号登录 2. 点击 Create Deployment，输入部署名称 3. 选择 AWS 部署所在的区域
- 1. 选择你的部署 2. 进入 Access Tokens 3. Generate 一个具备 Read/Write 权限的新 token 4. 复制 token 值并存到安全的地方

**行文脉络**

- 缺失的那块信号
- VictoriaTraces in Cloud 怎么工作？
- 可预测的定价：容量档位
- 常见问题

*（本段由正文结构与核心要点自动整理。）*
