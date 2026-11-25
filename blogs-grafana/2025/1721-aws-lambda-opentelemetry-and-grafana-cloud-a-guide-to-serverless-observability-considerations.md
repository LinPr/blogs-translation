# AWS Lambda、OpenTelemetry 与 Grafana Cloud：serverless 可观测性考量指南

> 原文标题：AWS Lambda, OpenTelemetry, and Grafana Cloud: a guide to serverless observability considerations
> 原文链接：https://grafana.com/blog/aws-lambda-opentelemetry-and-grafana-cloud-a-guide-to-serverless-observability-considerations/
> 发布日期：2025-04-16

---


## 核心要点

- 3. 短暂性（ephemeral）：函数可能只为一次请求而存在，因此遥测必须被快速导出
- 4. 把排序键（sort key）设为 VoteId（String），用于唯一追踪每一张票
- 1. 没有传统服务器：没有直接的服务器访问权限，你就无法像在传统环境里那样安装 agent 或自定义遥测工具
- 2. 高度分布式的组件：serverless 架构天生是分布式的，这让跨 Lambda、API Gateway、DynamoDB 等组件追踪请求变得更难
- 4. 冷启动与无状态操作：每次调用都是隔离的，这让 Trace 与上下文传播变得复杂

## 导读

在我们日益 serverless 化的世界里，可观测性不只是"锦上添花"——它是必需的。像 AWS Lambda 这样的 serverless 函数带来巨大收益，但也引入了复杂性，尤其是在监控与调试方面。在之前的[一篇文章](https://grafana.com/blog/2023/10/11/send-lambda-traces-to-grafana-cloud-with-opentelemetry/?pg=aws-lambda-opentelemetry-and-grafana-cloud-a-guide-to-serverless-observability-considerations&plcmt=in-text)里，我提供了一份快速、实用的指南，讲如何用 OpenTelemetry 把 AWS Lambda 的 Trace 发送到 Grafana Cloud。（全文分 5 个小节展开。）

---

在此基础之上，本文探讨用 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=aws-lambda-opentelemetry-and-grafana-cloud-a-guide-to-serverless-observability-considerations&plcmt=in-text)——我们用于监控应用并最小化平均解决时间的方案——为 AWS Lambda 开启可观测性的关键考量。我们会讨论 serverless 可观测性的独特挑战、使用 OpenTelemetry 的优势、OpenTelemetry Collector 的部署模式，以及 Grafana Cloud 如何支撑有效监控。

另外，随着 [Formula One](https://www.formula1.com/) 赛季开赛（如果你和我一样是法拉利车迷，我懂你的痛 😅），我会用一个有趣的实践项目把所有内容串起来：用 Lambda、OpenTelemetry 与 Grafana Cloud 追踪 F1 的"当日最佳车手（Driver of the Day）"。

## 等等，为什么我不能只装个 OpenTelemetry SDK 就完事？

所以你上了 serverless。你的 AWS Lambda 函数在跑它们该跑的事，现在你想要可观测性。自然地，你想到 OpenTelemetry——Trace、指标、日志的标准工具箱——加上 SDK、把数据发到后端，就完事了，对吧？

**没那么简单。**

如果你在 Lambda 上试过，很可能撞上问题——Trace 丢了、Span 断了、dashboard 上出现奇怪的缺口。这不是因为 OpenTelemetry 坏了，而是因为 **Lambda 不一样**，原因如下：

1. **没有传统服务器**：没有直接的服务器访问权限，你就无法像在传统环境里那样安装 agent 或自定义遥测工具。
2. **高度分布式的组件**：serverless 架构天生是分布式的，这让跨 Lambda、API Gateway、DynamoDB 等组件追踪请求变得更难。
3. **短暂性（ephemeral）**：函数可能只为一次请求而存在，因此遥测必须被快速导出。许多库不支持强制 flush，这使数据捕获变得复杂。
4. **冷启动与无状态操作**：每次调用都是隔离的，这让 Trace 与上下文传播变得复杂。冷启动引入延迟，而跨请求维持 Trace 连续性需要 OpenTelemetry 这类专门工具。

这些挑战要求健壮的插桩、高效的数据采集与高级的关联能力。

## ADOT vs 自定义 SDK：给 Lambda 做 OpenTelemetry 插桩的两条路

理解给 AWS Lambda 函数做 OpenTelemetry 插桩的可用方法，对提升可观测性至关重要。开发者通常采用两种方式之一：

### 1. AWS Distro for OpenTelemetry（ADOT）Lambda layer

AWS Distro for OpenTelemetry（ADOT）是 AWS 支持并全托管的 OpenTelemetry 发行版。它通过提供预配置的 AWS Lambda layer 简化可观测性搭建，能以最小配置自动给你的函数插桩。更多细节见 [aws-otel.github.io](https://aws-otel.github.io/docs/getting-started/lambda?utm_source=chatgpt.com)。

使用 ADOT 时还有这些考量：

- **自动插桩**：ADOT 内含一个嵌入式轻量 collector，实现即插即用的可观测性。用这套方案你不必修改函数代码；遥测数据会被自动捕获并发往配置好的后端。
- **配置**：要在 Lambda 函数里使用 ADOT，把 ADOT Lambda layer 加到函数上，并配置环境变量来自定义其行为，例如定义采样率、exporter 端点或特定追踪属性。
- **适用场景**：这种方式适合快速搭建，以及那些希望开启标准可观测性能力（如 Trace 与指标）但不需要自定义插桩的团队。它非常适合较简单的 serverless 应用，或作为在 AWS Lambda 上入门可观测性的第一步。

### 2. 自定义 OpenTelemetry 插桩

使用自定义 OpenTelemetry 插桩，你可以灵活地精细调整遥测数据采集。借助 [OpenTelemetry SDK](https://opentelemetry.io/docs/platforms/faas/lambda-auto-instrument/)，你可以同时实现自动插桩与手动插桩，从而对采集什么数据、如何处理这些数据进行细粒度控制。

使用自定义插桩时还有这些考量：

- **自定义处理**：如果你的可观测性需求超出基础搭建，你可以集成自定义 collector，或用外部系统处理与导出遥测数据。这种方式能支持更复杂的能力，如动态采样、数据转换，或把遥测路由到多个后端。
- **适用场景**：自定义插桩适合复杂、大规模、需要高级遥测处理的应用，或需要为满足特定业务需求而定制可观测性方案的团队，例如与自定义后端集成、或管理高容量遥测数据。

选哪种取决于应用的复杂度与可观测性需求。对直截了当的搭建，ADOT 提供免折腾的方案；而自定义插桩为更复杂、更高级的部署提供更大灵活性。

## 为什么 Lambda 的执行生命周期会影响你的遥测

两种方式都依赖对 Lambda 执行模型细节的理解。如果我们想要一致、可靠的可观测性，就需要知道遥测数据在何时、如何被采集——更重要的是，它在何时可能丢失。

### 初始化（Init）

- **扩展初始化（Extension init）**：Lambda 会在 runtime 与函数代码之前初始化扩展（例如监控工具）。

  - *遥测采集可以在这里开始，但配置错误的扩展可能导致早期阶段数据丢失。*
- **Runtime 初始化**：函数运行环境被准备好。

  - *该阶段不直接发出遥测，但准备时间会影响冷启动指标。*
- **函数初始化**：你的代码被加载并准备执行。

  - *自定义插桩（例如手工初始化 SDK）通常从这里开始。*

### 调用（Invoke）

- **冷启动（Cold start）**：新执行环境中的首次调用会带来额外延迟。

  - *遥测工具会捕获到这一点，但重要的是配置它们把冷启动时间单独记录下来。*
- **热启动（Warm start）**：后续调用复用同一环境。

  - *遥测通常更一致，但初始化事件会被跳过。*

### 关闭（Shutdown）

- **资源清理**：环境被终止，资源被释放。

  - *如果遥测缓冲区在关闭前未被 flush，数据可能丢失。*

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

上图展示了不同生命周期阶段，它来自 [AWS Lambda 生命周期](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)文档，你可以在那里找到该主题的更多细节。

### 为什么这很重要

如果你的 OpenTelemetry SDK 正在缓冲 Span 或指标，你必须在关闭*之前* flush 它们，否则数据就丢了。很多 SDK 不会自动 flush，尤其在 Lambda 这种短生命周期环境里。这就是为什么 ADOT 这类工具在内部处理遥测 flush——也是为什么自己动手时必须具备生命周期意识。

## Collector 部署选项：直连、agent 还是 gateway

现在我们已经讲完给应用插桩、产生遥测数据的各种方式。下一个问题是：怎么把数据发到可观测性平台。我们来探讨可用的不同选项。

### 1. 直接集成——不用 collector

直接集成的做法是把遥测数据直接发到可观测性厂商，不经过 OpenTelemetry Collector。这种方式搭建简单，只需配置应用把数据直接发到厂商的 OpenTelemetry 端点。但它有明显缺点：

- **厂商锁定**：对单一厂商的强依赖
- **灵活性有限**：遥测采集上任何重大变更都需要重新部署所有应用
- **处理能力受限**：难以修改数据（例如改属性）、批处理效率低，且只能用头部采样（head-based sampling）
- **维护复杂度更高**：数据处理上的定制或优化空间极小

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 2. Agent 部署——ADOT 或 OpenTelemetry layer

在基于 agent 的部署中，用一个 collector 从应用发送遥测数据，例如带 OpenTelemetry Collector 的 Lambda layer。这种方式通过提供额外的处理能力与灵活性来增强可观测性。

使用 collector 的"agent"模式的好处：

- 更强的处理能力，更高效地处理遥测数据
- 可配置选项，如批处理、重试与数据修改
- 可用上 OpenTelemetry Collector 的更多特性，获得更好的定制与优化

这套方案的缺点：

- 需要每个应用旁都跑一个 collector，带来额外复杂度
- 管理多个服务时维护工作量增加
- 每个部署的 collector 都需要定期升级与安全补丁

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 3. Gateway 部署

在 gateway 部署中，一个集中式的 OpenTelemetry Collector 运行在负载均衡器后面，为遥测数据管理提供可扩展、高可用且易于升级的方案。

gateway 模式的好处：

- 所有服务共用一个端点，后端组件可以被替换或演进而不影响应用
- 集中式配置，简化管理并降低运维开销
- 批处理、压缩与属性修改（例如降低 cardinality）以优化性能
- 对尾部采样（tail-based sampling）更友好：第一层 collector 用 load-balancing exporter 把某个 Trace 的所有 Span 路由到下游部署中的同一个 collector，第二层执行尾部采样
- 支持多云厂商，可以同时向多个厂商发送数据以便对比

这套方案的缺点：

- 会在你的环境里引入额外基础设施，需要维护，并可能增加运维负担

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 用 Lambda、OpenTelemetry 与 Grafana Cloud 构建"Driver of the Day"应用

如果你和我一样是 F1 车迷，你可能注意到每场比赛期间都有一个"[Driver of the Day](https://www.formula1.com/en/page/vote)"投票。为了演示如何把刚才讨论的部署考量用起来，我决定构建一个简单应用来模拟这个投票过程，并用 AWS Lambda 做后端。下面是我将要实现的技术架构概览：

**Lambda 函数：**

我会创建三个 Lambda 函数：`Posting-Votes`、`Processing-Votes` 与 `Getting-Votes`。

**用 Grafana Cloud 搭建可观测性：**

为了开启可观测性，每个 Lambda 函数都会用 ADOT layer 插桩，它会自动捕获遥测数据。每个 Lambda 函数的环境变量会被配置为把数据发到 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=aws-lambda-opentelemetry-and-grafana-cloud-a-guide-to-serverless-observability-considerations&plcmt=in-text)，再由 Grafana Alloy 把数据发到 Grafana Cloud OTLP 端点。你可能已经注意到，我采用的是 gateway 部署模式。

下图展示了整体架构。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

此外，我还部署了一个 React Web 应用，让用户可以投票并查看结果，如下所示。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 1 步：搭建你的 AWS Lambda 函数

创建三个 Lambda 函数：

- `Posting-Votes`：该函数捕获从 React Web 应用提交的投票，并传给 `Processing-Vote` 函数。
- `Processing-Votes`：该函数处理收到的投票并存入 DynamoDB。
- `Getting-Votes`：该函数读取已处理的投票并展示结果。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你可以在[这个 GitHub 仓库](https://github.com/kadjoudi/Lambda-Observability-OTel-GrafanaCloud)里找到这些 Lambda 函数的源码。

### 第 2 步：为每个函数添加 OpenTelemetry ADOT layer

对每个 Lambda 函数（`Posting-Votes`、`Processing-Votes`、`Getting-Votes`）添加 ADOT Lambda layer。务必查阅 [AWS ADOT 文档](https://aws-otel.github.io/docs/getting-started/lambda)，根据你使用的编程语言选择合适的 ADOT layer 版本。（你也可以用 [OpenTelemetry Lambda layer](https://opentelemetry.io/docs/platforms/faas/lambda-auto-instrument/)。）找到你所用语言[最新的插桩层发布](https://github.com/open-telemetry/opentelemetry-lambda/releases)，把 tag 改成你的 Lambda 所在区域后使用其 ARN。

在我的例子里，我用的是 Python + ADOT。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 3 步：配置环境变量

为每个 Lambda 函数配置环境变量。"gateway"部署模式会额外引入一层 OpenTelemetry Collector 以支持更高级的用例。你可以选择部署 OpenTelemetry Collector 或 Grafana Alloy。在我的例子里，我选择部署 Grafana Alloy。

我按照文档中的[安装说明](https://grafana.com/docs/grafana-cloud/send-data/alloy/set-up/install/linux/?pg=aws-lambda-opentelemetry-and-grafana-cloud-a-guide-to-serverless-observability-considerations&plcmt=in-text)把它装在了 EC2 实例上。

接下来，我们需要更新环境变量以包含 Grafana Alloy 端点：

```
ALLOY_OTLP_ENDPOINT
```

下面是我配置的环境变量。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

之后，配置你的 Lambda 函数把遥测数据导出到 Grafana Alloy，再由它转发到 Grafana Cloud。

**可选：agent 部署**

如果你要走"agent"部署，只需添加 ADOT 或自定义 OpenTelemetry Lambda layer（参考第 2 步）。

要把遥测数据发到 Grafana Cloud，需要以下两个值：

- `OTEL_EXPORTER_OTLP_ENDPOINT`
- `OTEL_EXPORTER_OTLP_HEADERS`

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你可以从 Grafana 账号里的 OpenTelemetry 卡片中找到这些值。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-11.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 4 步：为 Lambda 函数添加 OpenTelemetry Collector 配置文件

为你的 Lambda 函数创建 OpenTelemetry Collector 配置文件。该文件将定义遥测数据如何被采集与导出，并指定 Grafana Alloy 端点。

配置文件准备好后，把它上传到 Lambda 部署包中，以确保与 Grafana Alloy 正确集成。注意要使用 `otlp exporter`。

下面是一个把遥测数据发到 Grafana Alloy 的 OpenTelemetry Collector 配置示例：

```
receivers:
 otlp:
   protocols:
     grpc:
       endpoint: "localhost:4317"
     http:
       endpoint: "localhost:4318"
exporters:
 debug:
   verbosity: detailed
 otlp:
   endpoint: ${ALLOY_OTLP_ENDPOINT}:4317
   tls:
     insecure: true

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp, debug]
    metrics:
      receivers: [otlp]
      exporters: [otlp, debug]
    logs:
      receivers: [otlp]
      exporters: [otlp, debug]
```

**可选：agent 部署**

下面是一个把遥测数据直接发到 Grafana Cloud 的 OpenTelemetry Collector 配置示例。

```
receivers:
 otlp:
   protocols:
     grpc:
       endpoint: "localhost:4317"
     http:
       endpoint: "localhost:4318"

exporters:
exporters:
 debug:
   verbosity: detailed

 otlphttp/grafana:
   endpoint: ${OTEL_EXPORTER_OTLP_ENDPOINT}
   headers:
     Authorization: ${OTEL_EXPORTER_OTLP_HEADERS}

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlphttp/grafana,debug]
    metrics:
      receivers: [otlp]
      exporters: [otlphttp/grafana,debug]
    logs:
      receivers: [otlp]
      exporters: [otlphttp/grafana,debug]
```

### 第 5 步：配置 DynamoDB

为了存储与管理投票，创建一个名为 `f1-votes-table` 的 DynamoDB 表。`Processing-Vote` Lambda 函数将用它记录并读取投票数据。

1. 进入 AWS 管理控制台并打开 Amazon DynamoDB。
2. 点击 **Create table**，表名输入 `f1-votes-table`。
3. 把分区键（partition key）设为 `UserDisplayName`（String），用于标识提交投票的用户。
4. 把排序键（sort key）设为 `VoteId`（String），用于唯一追踪每一张票。
5. 点击 **Create table** 完成设置。

该表将高效存储用户投票，同时确保每张票可被唯一识别。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-12.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 6 步：配置 API Gateway 触发 Lambda 函数

为了让前端能与后端交互，创建一个 API Gateway 来触发 `Posting-Votes` 与 `Get-Votes` Lambda 函数。

- POST /vote 端点会把投票发给 `Posting-Vote` Lambda 函数。
- GET /votes 端点会从 `Getting-Votes` Lambda 函数取回投票结果。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-13.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这套设置确保前后端服务之间的无缝连接。

### 第 7 步：测试应用

测试方面我们有两个选项：

#### 选项 1：手动测试

在 AWS Lambda 控制台为 `Posting-Vote` 与 `Getting-Votes` 创建测试事件。

- 验证投票是否被正确处理并存入 DynamoDB。

**Posting-Vote**

在 Lambda 测试 UI 中创建如下测试：

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-14.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

**Posting-Vote 的结果**

执行上一个测试，你应该得到如下结果。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-15.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

**Getting-Votes**

在 Lambda 测试 UI 中创建如下测试：

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-16.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

**Getting-Votes 的结果**

执行上一个测试，你应该得到如下结果。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-17.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

#### 选项 2：部署 Web React 前端应用

与在隔离状态下测试单个 Lambda 函数的选项 1 不同，选项 2 用部署好的 Web React 前端测试整条流程。这种方式提供更真实的端到端场景，覆盖前端、后端与数据库之间的交互。

##### 步骤 1：部署前端

按[这里](https://github.com/kadjoudi/f1-driver-of-the-day)提供的部署说明部署 React 应用。确保它正确连接到你的后端 Lambda 端点与 DynamoDB。

##### 步骤 2：通过 Web UI 提交投票

在浏览器中打开已部署的 Web 应用。

- 选择一个候选人或选项。
- 点击 **Vote** 按钮提交投票。

##### 步骤 3：观察行为

提交投票后，UI 应显示确认消息。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-18.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 第 8 步：验证遥测数据已发送到 Grafana Cloud

我们可以确认 Lambda 环境的遥测数据是否成功到达 Grafana Cloud——无论通过 Explore 模式还是 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)。

#### 1. 在 Grafana Cloud Explore 模式中查看 Trace

- 在 Grafana Cloud 中进入 **Explore** 菜单。
- 查看是否有来自 Lambda 函数的 Trace 进来。
- 验证 Span 与指标被正确记录。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-19.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

#### 2. 使用 Grafana Cloud Application Observability

现在一切按预期工作，让我们在 Grafana Cloud 中打开 Application Observability：

- 进入某个 stack：https://<your-stack-name.>grafana.net。
- 展开左上角 Grafana logo 下方的菜单。
- 点击 **Application**。

Application Observability 依赖从 Trace 生成并摄取到 Grafana Cloud 的指标。这些指标用于在 Application Observability 中展示 Rate、Error、Duration（RED）方法的信息。

![](https://grafana.com/media/blog/2025/04/lambda-otel/lambda-otel-20.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

---

下图把前面讨论的三种 Collector 部署模式与 Lambda 生命周期放在一起看：

```
 ① 直连                 ② agent（ADOT layer）        ③ gateway（本文采用）
┌──────────────┐       ┌──────────────────────┐     ┌──────────────────────┐
│ Lambda 函数  │       │ Lambda 函数          │     │ Lambda 函数          │
│  SDK 直发    │       │  └ ADOT layer +      │     │  └ ADOT layer        │
│              │       │    embedded collector│     │    导出到 ALLOY_OTLP │
└──────┬───────┘       └──────────┬───────────┘     └──────────┬───────────┘
       │                          │                            │
       │                   每个函数旁一个 collector        ┌───▼────────────┐
       │                                                  │ Grafana Alloy  │
       │                                                  │ (EC2, 统一入口)│
       │                                                  │ batch/压缩/改属性│
       │                                                  └───┬────────────┘
       ▼                          ▼                            ▼
              厂商 OTLP 端点 / Grafana Cloud OTLP 端点
```

生命周期决定了数据何时可能丢：Init 之前 → Invoke（cold/warm）→ Shutdown 前必须 flush。

> 💡 **译注**：关键在于 Lambda 的 **freeze/thaw** 语义——函数返回后运行环境会被冻结而不是销毁，后台的导出线程也随之暂停。因此"异步批量导出"在传统服务器上没问题，在 Lambda 上却可能在冻结瞬间丢掉整个缓冲区。ADOT layer 内含的 embedded collector 之所以必须存在，就是为了在调用结束前主动完成 flush；这也是"直连"模式在 Lambda 上最容易出现 Trace 断裂的根因。

> 💡 **译注**：**尾部采样（tail-based sampling）** 需要先看到同一个 Trace 的全部 Span 才能决定留不留，因此它要求"同一 Trace 的所有 Span 必须到达同一 collector 实例"。gateway 模式用两层 collector 解决这个问题：第一层按 traceID 哈希做负载均衡（load-balancing exporter）保证同 Trace 同落点，第二层才做采样决策。文中"直连模式只能用 head-based sampling"即由此而来——没有 collector，就没有地方缓存整条 Trace。

---

## 总结

**关键结论**

- 3. 短暂性（ephemeral）：函数可能只为一次请求而存在，因此遥测必须被快速导出
- 4. 把排序键（sort key）设为 VoteId（String），用于唯一追踪每一张票
- 1. 没有传统服务器：没有直接的服务器访问权限，你就无法像在传统环境里那样安装 agent 或自定义遥测工具

**行文脉络**

- 等等，为什么我不能只装个 OpenTelemetry SDK 就完事？
- ADOT vs 自定义 SDK：给 Lambda 做 OpenTelemetry 插桩的两条路
- 为什么 Lambda 的执行生命周期会影响你的遥测
- Collector 部署选项：直连、agent 还是 gateway
- 用 Lambda、OpenTelemetry 与 Grafana Cloud 构建"Driver of the Day"应用

*（本段由正文结构与核心要点自动整理。）*
