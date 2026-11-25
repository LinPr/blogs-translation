# 缩短反馈回路：用 OpenTelemetry、Grafana Cloud 与 Digma.ai 实现 Java 可观测性

> 原文标题：Shorten your feedback loop: Java observability with OpenTelemetry, Grafana Cloud, and Digma.ai
> 原文链接：https://grafana.com/blog/shorten-your-feedback-loop-java-observability-with-opentelemetry-grafana-cloud-and-digma-ai/
> 发布日期：2024-06-22

---


## 核心要点

- 1. OTLP endpoint：我们会把所有应用可观测性数据发送到该目标
- 2. Grafana instance ID 3. 创建一个 API token，稍后连接到 Grafana Cloud 实例时会用到
- 1. 在新 observability 子目录下创建一个名为 config.river 的新文件
- 1. 创建一个新的 docker-compose.yaml 文件
- 编辑「Runtime observability backend URL」字段，设为 <http://localhost:4317

## 导读

*Ron Dover 是 [Digma.ai](http://digma.ai) 的 CTO 与联合创始人。Digma.ai 是一个用于代码运行时 AI 分析的 IDE 插件，帮助在复杂代码库中加速开发。Ron 坚信以证据为基础的开发，并推崇在软件工程的各个方面持续反馈。*（全文分 4 个小节展开。）

---

传统上，软件开发者依赖简单的日志来理解代码执行情况、排查问题。指标、trace、仪表盘与度量指标主要属于 IT 与基础设施团队的领域，开发者对自身应用的性能可见性有限。这种职责划分往往意味着开发者只在问题出现时才被动使用可观测性工具。

随着现代可观测性方案的出现，这一格局正在改变。[OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt) 这类工具简化了 Java 应用的链路追踪，Grafana 这样的平台则提供了更清晰的应用性能视图，让可观测性对开发者更友好。此外，[Digma.ai](http://digma.ai) 这样的专用工具正在弥合仪表盘与日常编码工作流之间的鸿沟，让开发者能在整个开发生命周期中主动使用可观测性。

但实践中这要怎么做？如果可观测性只是聚合数据，那对谁都没好处。因此本文的目标是演示开发者如何通过**缩短反馈回路**把可观测性投入实际使用。具体来说，我们要缩短「缺陷或问题被引入」与「开发者意识到问题及来源」之间的时间。

## 把 Java 应用连接到 Grafana Cloud 与 Digma.ai

在本示例场景中，我们会把一个示例 Spring Boot 应用连接到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。我们还会使用 [Digma.ai](http://Digma.ai)，一个可以直接在 IDE 中分析应用 trace 的持续反馈工具。为了更有意思，我们会用一个名为 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 的新技术——它是 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 的组件化、易于使用的开源发行版。用 Alloy 可以简单地配置要采集哪些数据、要发送到哪里。完整的 pipeline 大致如下：

```
  ┌──────────────────────────┐
  │  Spring Boot 应用（Java）│
  │  自动插桩 → OTLP traces  │
  └────────────┬─────────────┘
               │ OTLP (4317/4318)
               ▼
  ┌──────────────────────────────────────────────────┐
  │  Grafana Alloy（observability 路由器）           │
  │                                                  │
  │  otelcol.receiver.otlp "default"                 │
  │        │                                         │
  │        ▼                                         │
  │  otelcol.processor.batch "default"               │
  │        │                                         │
  │        ├───────────────┬─────────────────────────┤
  │        ▼               ▼                         │
  │  exporter.otlp    exporter.otlphttp              │
  │  "digma"          "grafana_cloud"                │
  └────────┬───────────────┬─────────────────────────┘
           │               │
           ▼               ▼
  ┌────────────────┐  ┌──────────────────────┐
  │ Digma 后端     │  │ Grafana Cloud        │
  │ （IDE 内分析） │  │ Application Obs.     │
  └────────┬───────┘  │ + Tempo（trace 存储）│
           │          └──────────┬───────────┘
           ▼                     │
  ┌────────────────┐             │
  │ IntelliJ IDE   │◀────────────┘
  │ 代码内洞察标注 │   可跳转查看 trace
  └────────────────┘
```

本示例的代码位于[这个 GitHub 仓库](https://github.com/doppleware/spring-petclinic-cf)。

## 如何把 Java 应用连接到 Grafana Cloud

你需要一个 Grafana Cloud 账号才能开始。如果还没有，可以用[这个链接](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)注册免费版（大约只需五秒钟）。

完成后，我们需要获取一批参数，以便继续配置并把数据发送到你新建的应用可观测性实例！在 Grafana 首页，点击 OpenTelemetry 框中的 **Configure** 按钮：

在 OTel 页面中，我们需要抄下几个后面会用到的参数，如下方截图所示：

1. **OTLP endpoint**：我们会把所有应用可观测性数据发送到该目标。
2. **Grafana instance ID**
3. 创建一个 **API token**，稍后连接到 Grafana Cloud 实例时会用到。

把这些值复制到安全的地方，后面的配置会用到。

### 启动并配置 Grafana Alloy 容器

Grafana Alloy 容器将充当我们的可观测性「路由器」，在把可观测性数据传给 Grafana Cloud 实例与 Digma 之前进行采集与聚合。

先在示例应用下创建一个「observability」子目录。与配置可观测性 pipeline 相关的一切都放在这里。

1. 在新 observability 子目录下创建一个名为 `config.river` 的新文件。这个 Alloy 配置使用受 Terraform 启发的配置语言。粘贴以下内容并保存：

```hcl
// 基本认证
otelcol.auth.basic "grafana_auth" {
  username = env("GRAFANA_CLOUD_INSTANCE_ID")
  password = env("GRAFANA_CLOUD_API_TOKEN")
}

// 定义接收器，接收应用发出的数据
otelcol.receiver.otlp "default" {
  // 配置默认 grpc 端点 "0.0.0.0:4317"
  grpc {
  }
  // 配置默认 http/protobuf 端点 "0.0.0.0:4318"
  http {
  }

  output {
    traces = [otelcol.processor.batch.default.input]
  }
}

// 处理器通过批处理输出来优化网络吞吐
otelcol.processor.batch "default" {
  output {
    traces = [otelcol.exporter.otlp.digma.input, otelcol.exporter.otlphttp.grafana_cloud.input]
  }
}

// 两个 exporter 会把数据同时发送到 Digma（用于分析代码可观测性）与我们的 Grafana Cloud 实例

otelcol.exporter.otlp "digma" {
  // 向 Digma 发送 trace，不启用 TLS
  client {
    endpoint = env("DIGMA_OTLP_ENDPOINT")

  }
}

otelcol.exporter.otlphttp "grafana_cloud" {
  client {
    endpoint = env("GRAFANA_CLOUD_OTLP_ENDPOINT")
    auth = otelcol.auth.basic.grafana_auth.handler
  }
}
```

在这个文件中，我们用代码定义可观测性 pipeline，结构如下：

- **OTLP receiver**。该组件接收 Java 应用发出的 trace。
- **OTLP processor**。用于通过批处理策略优化输出，把 trace 成批发送而不是逐条发送。
- **Exporter**。这些组件把 trace 发出以进行存储与处理。我们会把 trace 发送到两个目的地：Grafana Cloud 实例与 Digma（用于分析代码）。

1. 创建一个新的 `docker-compose.yaml` 文件。该文件定义 Alloy 容器并挂载我们的配置文件。

```yaml
version: "3.6"
services:
  grafana-agent:
    image: grafana/agent:latest
    restart: always
    command:
      - run
      - --server.http.listen-addr=0.0.0.0:12345
      - /etc/agent/config.river
    volumes:
      - ./config.river:/etc/agent/config.river
    ports:
      - "12345:12345"
      - "4317:4317"
    extra_hosts:
      - "host.docker.internal:host-gateway"
    environment:
      - AGENT_MODE=flow
      - OTLP_EXPORTER_DIGMA_COLLECTOR_API=host.docker.internal:5050
      - GRAFANA_CLOUD_OTLP_ENDPOINT=--REPLACE_WITH_GRAFANA_ENDPOINT--
      - GRAFANA_CLOUD_API_TOKEN=${GRAFANA_CLOUD_API_TOKEN}
      - GRAFANA_CLOUD_INSTANCE_ID=--REPLACE_WITH_GRAFNA_INSTANCE_ID--
```

用从 Grafana Cloud 采集到的信息替换「environment」元素下的值。我们希望通过参数方式传入 API token，避免把它存储在本地任何文件中。

按如下方式运行 Docker Compose 文件：

```bash
cd observability
docker compose up -e GRAFANA_CLOUD_API_TOKEN=--REPLACE_WITH_TOKEN--
```

Grafana Alloy 自带一个用于调试 pipeline 状态的 UI，可通过[这个 URL](http://localhost:12345) 访问。在那里我们可以看到 pipeline 每个组件的状态与配置，还有一张漂亮的图展示不同组件之间的关系。

### 安装 Digma 插件

现在我们需要安装 Digma 插件，以便立即开始从 Java 应用采集数据。你可以在 IDE 中从 IntelliJ marketplace 安装：

接下来，配置 Digma 插件，把本地 trace 发送到前面步骤创建的 Alloy 容器。进入 IntelliJ IDE 的 **Settings** 页面，搜索「Digma」调出 Digma 插件配置页：

编辑「Runtime observability backend URL」字段，设为 <http://localhost:4317>。这是 Alloy collector 使用的默认端口。

### 运行代码并验证一切如预期工作！

安装 Digma 后，你的代码会被自动插桩。

你可以在 IDE 中打开 Digma 可观测性面板，验证一切工作正常。该面板始终反映最新采集到的可观测性数据。

## 开发代码时如何使用可观测性数据

在你工作的过程中——运行、调试或跑测试——Digma 插件都在忙于分析可观测性数据、查找问题、生成有用的使用分析。然后它把数据整合进 IDE。数据也会与代码本身紧密结合，因此你能在 trace 与对应代码行之间快速跳转。

你可以在三个主要区域看到这些数据发挥作用：

### 可观测性面板

我们在做数据 pipeline 健康检查时已经看过这个区域。在这里你可以快速跳到最近一次操作的 trace，或导航到相关端点。

### 洞察面板

该面板专门用于更深入地分析每个代码位置、资产、数据库查询端点等。它与 IDE 中的代码交互，可以带你跳转到相关代码位置，或展示与当前所选代码相关的洞察（问题与分析）。

### 代码注释

安装插件后，你会看到 CodeLens 叠加在代码上，标示运行时使用情况、死代码与关键洞察：

### 附加技巧：从 IDE 打开 Grafana Cloud 中的链路追踪可视化

如上一节所见，我们可以在 IDE 内查看链路追踪可视化。不过我们也可以把 Digma 与 Grafana Cloud 连接起来，直接在你的实例中打开 trace。

要启用该行为：

1. 打开 Digma 设置页。
2. 把 Digma IntelliJ 插件的「Jaeger link mode」设置改为 external
3. 把「Jaeger URL」设置改为指向你的 Grafana Cloud Traces 页面。可以使用下面的 URL 模板（并替换 [Your_Account]）：https://[YOUR_ACCOUNT].grafana.net/explore?left=%7B%22range%22%3A%7B%22from%22%3A%22now-5m%22%2C%22to%22%3A%22now%22%7D%2C%22datasource%22%3A%22grafanacloud-traces%22%2C%22queries%22%3A%5B%7B%22query%22%3A%`{TRACE_ID}`%22%2C%22queryType%22%3A%22traceql%22%7D%5D%7D

现在，在 IntelliJ 的 Digma Observability 视图中，如果你点击 trace 按钮，就会在 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=shorten-your-feedback-loop-java-observability-with-opentelemetry-grafana-cloud-and-digma-ai&plcmt=in-text) 中看到该 trace 的可视化。

## 带反馈地编码

现在一切都跑起来了，你可以开始尝试[持续反馈（continuous feedback，CF）](https://digma.ai/continuous-feedback/)这一新的开发实践，它提供代码即时反馈与分析。作为开发者，我们会注意到大量关于代码运行时的有用数据可以轻松采集；然而，让这些数据变得有用完全是另一回事。这就是为什么把代码可观测性更紧密地融入开发周期，能加速代码发布，并比以往更早地发现问题。观看[这个视频](https://www.youtube.com/watch?v=3wgQl69WSvw)了解 CF 如何工作。

欢迎在我们的 [Slack 频道](https://continuous-feedback.slack.com/ssb/redirect)上联系我们，告诉我们你的体验有何不同、你利用上了哪些类型的反馈！

> 💡 **译注**：这篇的核心思路是 **fan-out**：单个 OTLP receiver 进来的 trace，用 `batch` processor 之后同时导出给两个后端——一个给「组织视角」（Grafana Cloud，长期留存、跨服务关联），一个给「个人视角」（Digma，IDE 内即时分析）。注意 digma 那个 exporter 用的是 `otelcol.exporter.otlp`（原生 gRPC、不启 TLS），而 grafana_cloud 用的是 `otelcol.exporter.otlphttp` 并挂了 basic auth handler，这是两种 exporter 的典型差异：`otlp` 走 gRPC，`otlphttp` 走 HTTP/protobuf。

---

## 总结

**关键结论**

- 1. OTLP endpoint：我们会把所有应用可观测性数据发送到该目标
- 2. Grafana instance ID 3. 创建一个 API token，稍后连接到 Grafana Cloud 实例时会用到
- 1. 在新 observability 子目录下创建一个名为 config.river 的新文件

**行文脉络**

- 把 Java 应用连接到 Grafana Cloud 与 Digma.ai
- 如何把 Java 应用连接到 Grafana Cloud
- 开发代码时如何使用可观测性数据
- 带反馈地编码

*（本段由正文结构与核心要点自动整理。）*
