# 用 OpenTelemetry 把 Lambda trace 发送到 Grafana Cloud

> 原文标题：Send Lambda traces to Grafana Cloud with OpenTelemetry
> 原文链接：https://grafana.com/blog/send-lambda-traces-to-grafana-cloud-with-opentelemetry/
> 发布日期：2023-10-12

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 从下面的截图可以看到我们用的是 Node.js 14.x，但如前所述，选适合你需求的语种即可
- 区域，以 amd64 执行
- 为落实这一点，我在与 Lambda 函数同区域启动了一台 Debian EC2 实例
- 后来他们又意识到，客户希望以厂商中立的方式对应用做插桩并导出可观测性数据 —— 主要是为了避免锁定，并在选择可观测性工具与后端时保有更大灵活性

## 导读

AWS 的 serverless 技术之所以流行，是因为它能以低成本扩展，并很好地分离关注点。然而，由于 Lambda 这类 serverless 架构的瞬时性与基础设施抽象化，观测它们颇具挑战。与传统系统有稳定的主机不同，serverless 函数是短暂的，往往快速伸缩且彼此隔离运行。这种瞬时性，叠加分布式 serverless 交互本身的复杂性，让有效监控更加困难。（全文分 7 个小节展开。）

---

幸运的是，AWS 早早意识到监控需求的增长，构建了 Amazon CloudWatch 与 AWS X-Ray 这样的集成方案。后来他们又意识到，客户希望以厂商中立的方式对应用做插桩并导出可观测性数据 —— 主要是为了避免锁定，并在选择可观测性工具与后端时保有更大灵活性。于是有了 AWS Distribution for OpenTelemetry（ADOT），它提供高效的、厂商中立的插桩方式，并支持把数据导出到 AWS 自家产品之外，也包括 Grafana Labs 这样的第三方厂商。

最近我们从许多用户那里听到，他们想用 OpenTelemetry 给 Lambda 函数做插桩，并通过 OpenTelemetry protocol (OTLP) 把数据发送到 Grafana。你可以用[不同](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/?pg=blog&plcmt=body-txt)[方式](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/otlp/send-data-otlp/?pg=blog&plcmt=body-txt)把 OpenTelemetry 数据发到 Grafana。但如果你已经用 OpenTelemetry 自动插桩或 SDK 给应用做过插桩，我们推荐用 [Grafana Agent](https://grafana.com/oss/agent/?pg=blog&plcmt=body-txt) 作为 OTLP 端点 —— 因为作为出站网关，它能同时保证可扩展性与可靠性。这样，所有 OTLP 数据都会流向 Grafana Agent，再由它负责写入托管在 Grafana Cloud 上的各个遥测数据库。

本文中我们将看看如何用 ADOT 把 AWS Lambda trace 导出到 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)，并以 Grafana Agent 作为 OTLP 端点。

我的示例 Lambda 应用用的是 Node.js，但你也可以从[其他受支持的语言](https://aws-otel.github.io/docs/getting-started/lambda)中选择。

下面是本方案将要使用的架构概览：

%3Aquality(90)%2F&w=3840&q=75)

开始动手！

## 从 Lambda UI 创建一个 Node.js Lambda 函数

先创建一个示例 Lambda 函数。当然你可以用现成的 blueprint 或容器镜像，但为简单起见我们从零开始。在 AWS Lambda UI 中新建一个 Lambda 函数，填写必要信息，包括名称、运行时与架构。从下面的截图可以看到我们用的是 Node.js 14.x，但如前所述，选适合你需求的语种即可。

%3Aquality(90)%2F&w=3840&q=75)

## 为 Lambda 函数添加插桩

对 AWS Lambda 而言，既定的部署模式是添加一个包含自动插桩技术的 layer，然后用其内容包装 handler。你可以用 `AWS_LAMBDA_EXEC_WRAPPER` 环境变量简化配置。

关于你所在区域 ADOT Lambda layer 所需的 Amazon Resource Name（ARN），请参考 [ADOT 关于 Lambda 与 Node.js 的文档](https://aws-otel.github.io/docs/getting-started/lambda/lambda-js)。

我们的 Lambda 函数位于 `eu-west-2` 区域，以 `amd64` 执行。我用了这个 layer ARN：


```
arn:aws:lambda:eu-west-2:901920570463:layer:aws-otel-nodejs-amd64-ver-1-15-0:1
```

如何给函数添加 Lambda layer 取决于你的管理方式。可以用 AWS CloudFormation，也可以从 UI 添加。为简单起见，我用了 Lambda 函数界面里的「Add layer」选项。

%3Aquality(90)%2F&w=3840&q=75)

## 部署并配置 Grafana Agent 作为 OTLP 端点

Grafana Cloud 的一个突出特性是它的[集成（integrations）](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，它们简化了把 Grafana Agent 配置为中转遥测数据回 Grafana Cloud 的过程。其中甚至有一个 OpenTelemetry 集成，可简化把 Grafana Agent 安装配置为 OTLP 端点的过程。

为落实这一点，我在与 Lambda 函数同区域启动了一台 Debian EC2 实例。然后按[集成指南中的步骤](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-opentelemetry/?pg=blog&plcmt=body-txt)操作即可。

%3Aquality(90)%2F&w=3840&q=75)

现在，Grafana Agent 已启动运行，并配置为把 OTLP 数据中转到 Grafana Cloud。

## 为 Lambda 函数设置环境变量

回到 Lambda 函数 UI，我们需要通过 **Configuration** > **Environmental variables** 为 Lambda collector 添加一些环境变量来控制行为。下面是可能需要配置的变量清单。

|  |  |  |  |
| --- | --- | --- | --- |
| **环境变量** | **值** |  | **说明** |
| AWS_LAMBDA_EXEC_WRAPPER | /opt/otel-handler | 必填 | 用于激活 ADOT layer 中的代码 |
| OPENTELEMETRY_COLLECTOR_CONFIG_FILE | /var/task/config.yaml | 必填 | collector 配置文件路径，需以 /var/task/ 为前缀 |
| OTEL_EXPORTER_OTLP_ENDPOINT | http://localhost:4318 | 必填 | Grafana Agent 的目标 URL |
| OTEL_EXPORTER_OTLP_PROTOCOL | http/protobuf | 必填 | 连接 Grafana Agent 所用的协议 |
| OTEL_SERVICE_NAME | lambda-service | 可选 | 在 Grafana Cloud Traces 中显示的服务名 |
| OTEL_LOG_LEVEL | debug | 可选 | 日志级别 |
| OTEL_PROPAGATORS | tracecontext | 可选 | 设为「tracecontext」以禁用默认的 X-Ray，只启用 w3c trace context propagator |
| OTEL_TRACES_SAMPLER | always_on | 可选 | 设为「always_on」，即使没有传入 trace context 也创建 trace |

## 为函数添加 OpenTelemetry collector 配置文件

ADOT Lambda layer 中包含构建好的 OpenTelemetry collector，它作为 Lambda extension 启动。这个内嵌 collector 会自动接收来自 Lambda 的遥测数据。我们需要重新配置它，把 OTLP 数据发送到 Grafana Agent。

ADOT Lambda layer 使用 `config.yaml` 文件，需要调整它以便把数据导出到 Grafana Agent。为此，我们要在 Lambda 函数根目录创建一个 config.yaml 文件并粘贴以下配置。


```yaml
receivers:
 otlp:
   protocols:
     grpc:
     http:

exporters:
  logging:
  otlp:
    endpoint: "<grafa_agent_host>:4317"
    tls:
      insecure: true

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [logging,otlp]
    metrics:
      receivers: [otlp]
      exporters: [logging,otlp]
  telemetry:
    metrics:
      address: localhost:8888
```

当使用 TLS 证书不可行时，可以考虑给 Collector 用 `insecure: true` 选项，就像上面代码片段那样。但要注意，推荐且更安全的做法是使用 TLS 证书。

## 创建测试并运行

一切配置就绪后，我们应该运行 Lambda 函数来产生一些 trace。我们来创建一个测试事件：

%3Aquality(90)%2F&w=3840&q=75)

从 Lambda 函数执行输出中，我们可以看到一个 `traceId`：

%3Aquality(90)%2F&w=3840&q=75)

现在我们可以用 Grafana Cloud 的 explore 模式查看这些事务。按所需服务名（「lambda-service」）过滤并查看事务即可。整条 trace 由内置的 OpenTelemetry 插桩自动创建。

%3Aquality(90)%2F&w=3840&q=75)

## 告诉我们你的想法

回过头看，我们已经揭开了用 Grafana Agent 与 OpenTelemetry 把 AWS Lambda trace 集成到 Grafana Cloud Traces 的迷雾。如你所见，整个过程既直接又高效。

Serverless 世界可能非常难以整体掌握，但利用 trace 能力能带来有价值的洞察，让你评估性能、发现瓶颈并优化 serverless 应用。

我们致力于持续改进，你的反馈在这段旅程中非常宝贵。请与我们分享你的想法与经验。可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=send-lambda-traces-to-grafana-cloud-with-opentelemetry&plcmt=in-text) 的 #opentelemetry 频道找到我们的团队。

下图示意本方案的数据链路：

```
   ┌──────────── AWS Lambda（eu-west-2）────────────┐
   │  ① 调用触发                                    │
   │      │                                         │
   │      ▼                                         │
   │  AWS_LAMBDA_EXEC_WRAPPER=/opt/otel-handler     │
   │      │  包装 handler，加载 ADOT layer          │
   │      ▼                                         │
   │  内嵌 OTel Collector（Lambda extension）       │
   │      │  读 /var/task/config.yaml               │
   └──────┼──────────────────────────────────────────┘
          │ OTLP（http/protobuf → :4317）
          ▼
   ┌──────────── EC2 上的 Grafana Agent ────────────┐
   │  OTLP receiver → 批处理/重试 → remote_write    │
   └──────┬──────────────────────────────────────────┘
          ▼
   ┌──────────── Grafana Cloud ─────────────────────┐
   │  Tempo（Traces）─▶ Grafana Cloud Traces 查询   │
   └────────────────────────────────────────────────┘
```

关键点在于：Lambda 只负责把 OTLP 推给就近的 Agent，Agent 再统一负责鉴权、重试与写入，避免在函数里塞入后端凭据。

> 💡 **译注**：ADOT Lambda layer 里跑的是一个**精简版 Collector**，它以 Lambda extension 的形式与函数同生命周期启动。`OTEL_PROPAGATORS=tracecontext` 之所以重要，是因为默认同时启用 X-Ray propagator，而上游若只发 W3C `traceparent`，两套上下文并存容易导致链路断开；只保留 W3C 能保证端到端连续。

*上手 Grafana Cloud Traces 最省事的方式是 Grafana Cloud 的永久免费套餐，包含 10k metrics、50GB logs、50GB traces、50GB profiles 等。[今天就来注册免费账号！](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 从下面的截图可以看到我们用的是 Node.js 14.x，但如前所述，选适合你需求的语种即可
- 区域，以 amd64 执行

**行文脉络**

- 从 Lambda UI 创建一个 Node.js Lambda 函数
- 为 Lambda 函数添加插桩
- 部署并配置 Grafana Agent 作为 OTLP 端点
- 为 Lambda 函数设置环境变量
- 为函数添加 OpenTelemetry collector 配置文件
- 创建测试并运行
- 告诉我们你的想法

*（本段由正文结构与核心要点自动整理。）*
