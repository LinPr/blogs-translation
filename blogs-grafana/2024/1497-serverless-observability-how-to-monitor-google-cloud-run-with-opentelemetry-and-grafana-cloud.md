# Serverless 可观测性：如何用 OpenTelemetry 与 Grafana Cloud 监控 Google Cloud Run

> 原文标题：Serverless observability: How to monitor Google Cloud Run with OpenTelemetry and Grafana Cloud
> 原文链接：https://grafana.com/blog/serverless-observability-how-to-monitor-google-cloud-run-with-opentelemetry-and-grafana-cloud/
> 发布日期：2024-05-24

---


## 核心要点

- 在应用容器前面用 Nginx、Envoy 或 Apache2 做代理
- 以选择自己的 region）的 blog-otel-grafana-o11y 项目里创建 otel-grafana-o11y 仓库
- 运行应用监控、日志与 trace（也就是真正实现可观测性）
- 数据采集：依靠开放标准，用 OpenTelemetry 实现无锁定（lock-in free）的插桩，采集指标、trace 与日志
- OpenTelemetry 已成为采集遥测数据（包括 trace、指标与日志）的首选开源方案

## 导读

[OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=serverless-observability-how-to-monitor-google-cloud-run-with-opentelemetry-and-grafana-cloud&plcmt=in-text) 已成为采集遥测数据（包括 trace、指标与日志）的首选开源方案。这个项目尤其独特之处在于，它专注于摆脱对专有代码的依赖，为用户提供更强的控制力与灵活性。（全文分 8 个小节展开。）

---

作为 Grafana Labs 的资深解决方案工程师，我花了很多时间探索 OpenTelemetry，业余时间也不例外。继我此前那篇[用 OpenTelemetry 把 AWS Lambda trace 发送到 Grafana Cloud](https://grafana.com/blog/2023/10/11/send-lambda-traces-to-grafana-cloud-with-opentelemetry/?pg=serverless-observability-how-to-monitor-google-cloud-run-with-opentelemetry-and-grafana-cloud&plcmt=in-text) 的博客之后，我开始好奇把 OTel 应用到其他 serverless 方案上会怎样。

Serverless 平台有许多好处：只为实际使用的资源付费，并随工作负载需求自动扩缩。此外，serverless 模式免去了管理底层基础设施的需要，意味着开发者有更多时间专注于应用的开发与部署。

然而，由于 serverless 天然的短生命周期特性，在可观测性方面有时会遇到挑战。serverless 任务是短时运行的，这意味着这些实例内部产生的遥测数据必须及时导出。这正是 OpenTelemetry 的用武之地——它提供基于推送（push）的方式，用 [OpenTelemetry Protocol（OTLP）](https://opentelemetry.io/docs/specs/otel/protocol/)摄入遥测数据。

本文中，我会演示如何用 OpenTelemetry 为 [Google Cloud Run](https://cloud.google.com/run/docs)——Google Cloud Platform（GCP）上的 serverless 方案——采集遥测数据。我们会探索如何对 Node.js 应用使用 OpenTelemetry 自动插桩，以高效地把遥测数据从 Cloud Run 服务导出，并用 [Grafana Cloud Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability//?pg=blog&plcmt=body-txt) 分析这些数据。

*注：本文用到的完整源码可以在 [GitHub](https://github.com/kadjoudi/otel-cloud-run-grafana-o11y/) 上找到。*

## 先讲一些背景

Google Cloud Run 是一个全托管的容器运行时，能把你的容器化代码从零自动扩缩到处理传入请求所需的任意实例数。

Google 最近更新了 Cloud Run 架构，引入了[多容器（multi-containers，即 sidecar）](https://cloud.google.com/blog/products/serverless/cloud-run-now-supports-multi-container-deployments)的概念。此前一个 Cloud Run 服务只能运行一个容器；现在可以随主（ingress）容器一起启动一个 sidecar 容器。[据 Google 介绍](https://cloud.google.com/blog/products/serverless/cloud-run-now-supports-multi-container-deployments)，这一变化旨在覆盖多种用例，包括：

- 运行应用监控、日志与 trace（也就是真正实现可观测性）
- 在应用容器前面用 Nginx、Envoy 或 Apache2 做代理
- 增加认证与授权过滤器
- 运行出站连接代理

有了 sidecar 容器，我们就可以部署 [OTel Collector](https://opentelemetry.io/docs/collector/)，采集 Cloud Run 服务产生的遥测数据。

能采集到遥测数据只是拼图的一块；我们还需要一个后端来存储这些数据并从中提炼洞察。这就是 [Grafana Cloud Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=serverless-observability-how-to-monitor-google-cloud-run-with-opentelemetry-and-grafana-cloud&plcmt=in-text) 的用武之地。

Application Observability 是一个开箱即用的可观测性方案，利用 OpenTelemetry 语义约定与 Prometheus 数据模型，旨在把现代应用（例如 serverless）的平均修复时间（MTTR）降到最低。

Application Observability 在以下方面帮助用户：

- **数据采集**：依靠开放标准，用 OpenTelemetry 实现无锁定（lock-in free）的插桩，采集指标、trace 与日志。
- **可视化**：借助预置的仪表盘与工作流，包括 Service Inventory、Service Overview 与 Service Map，更容易探索指标、日志与 trace。
- **异常检测**：使用预配置的仪表盘检测服务与应用中的异常。

## 准备 Node.js 应用

自动插桩的美妙之处在于，它能为任何应用插桩（参见该语言的[自动插桩支持](https://opentelemetry.io/docs/concepts/instrumentation/zero-code/)），从各种库与框架采集遥测数据，而完全不需要改代码。

本文使用的 Node.js 应用基于 [OpenTelemetry Node.js 入门示例](https://opentelemetry.io/docs/languages/js/getting-started/nodejs/)，做了几处修改。它由两个服务组成：Service A 与 Service B。Service A 把请求转给 Service B，监听 8080 端口；Service B 在 5050 端口用一句简单的消息响应请求：*"GRAFANA APPLICATION O11Y IS AWESOME !!!"*。这个配置旨在展示两个服务之间的通信，以及 OTel 如何捕获这种交互。

下图示意这套示例应用与 sidecar 的结构：

```
  ┌─────────────────────── Cloud Run Service ────────────────────────┐
  │                                                                  │
  │  ┌──────────────┐   HTTP    ┌──────────────┐                     │
  │  │  Service A   │──────────▶│  Service B   │                     │
  │  │  :8080       │           │  :5050       │                     │
  │  └──────┬───────┘           └──────┬───────┘                     │
  │         │ OTLP/HTTP (push)         │ OTLP/HTTP (push)            │
  │         └────────────┬─────────────┘                             │
  │                      ▼                                           │
  │           ┌──────────────────────┐                               │
  │           │  OTel Collector      │  (sidecar 容器)              │
  │           │  contrib:0.94.0      │                               │
  │           │  health_check :13133 │                               │
  │           └──────────┬───────────┘                               │
  └──────────────────────┼───────────────────────────────────────────┘
                         │ OTLP over TLS
                         ▼
        ┌────────────────────────────────────┐
        │ Grafana Cloud                      │
        │  Tempo / Prometheus / Loki         │
        │  → Application Observability       │
        └────────────────────────────────────┘

  容器启动顺序由 container-dependencies 保证：
  otelcollector 先于 servicea / serviceb 启动，后于二者停止
```

## 搭建 Cloud Run 服务

关于搭建 Cloud Run 的前提条件与步骤，已有大量资料。本文假设你已完成这些准备；若尚未完成，可以按这篇[教程](https://cloud.google.com/run/docs/tutorials/custom-metrics-opentelemetry-sidecar)操作。

由于 Cloud Run 基于容器运行，我们需要创建一个 [Artifact Registry](https://cloud.google.com/artifact-registry/docs/docker/store-docker-container-images) Docker 仓库来存放应用服务镜像。

我们在 `europe-west9` region（你可以选择自己的 region）的 `blog-otel-grafana-o11y` 项目里创建 `otel-grafana-o11y` 仓库。首先确保启用 Artifact Registry API。

接着在控制台运行以下命令。

```bash
gcloud config set project blog-grafana-o11y-otel
gcloud config set run/region europe-west9

gcloud artifacts repositories create grafana-o11y-otel \
    --repository-format=docker \
    --location=europe-west9 \
    --project=blog-grafana-o11y-otel
```

## 为 Node.js 服务配置自动插桩

Cloud Run 服务配置好后，接下来关注我们的 Node.js 应用。我们先看这两个服务的代码。

**1. Service A**

```javascript
const express = require("express"); // 引入 Express 框架
const app = express(); // 创建 Express 应用实例
const axios = require("axios"); // 引入 axios 库用于发 HTTP 请求

// 定义处理根 URL ('/') GET 请求的路由
app.get("/", async (req, res) => {
	// 向 Service B 发送 GET 请求
	let response = await axios.get("http://localhost:5050");

	// 向客户端返回响应，把 Service B 的响应数据与自定义消息拼接
	res.send("Service B says: " + response.data);
});

// 定义监听端口：若设置了 PORT 环境变量则用其值，否则默认 8080
const port = parseInt(process.env.PORT) || 8080;

// 启动 Express 服务器并监听指定端口
app.listen(port, () => {
	console.log(`Service A listening on port ${port}`); // 打印日志表示服务器已启动
});
```

**2. Service B**

```javascript
const express = require("express"); // 引入 Express 框架
const app = express(); // 创建 Express 应用实例

// 定义处理根 URL ('/') GET 请求的路由
app.get("/", async (req, res) => {
	res.send("GRAFANA APPLICATION O11 IS AWESOME !!!!"); // 返回 "GRAFANA APPLICATION O11 IS AWESOME" 消息
});

// 定义监听端口：若设置了 PORT 环境变量则用其值，否则默认 5050
const port = parseInt(process.env.PORT || 5050);

// 启动 Express 服务器并监听指定端口
app.listen(port, () => {
	console.log(`Service B listening on port ${port}`); // 打印日志表示服务器已启动
});
```

现在，我们按 [OpenTelemetry JavaScript 文档](https://opentelemetry.io/docs/languages/js/automatic/)与 [@open-telemetry/auto-instrumentions-node 文档](https://www.npmjs.com/package/@opentelemetry/auto-instrumentations-node)，用 npm 配置 Node.js 的自动插桩。

```bash
npm install --save @opentelemetry/api
npm install --save @opentelemetry/auto-instrumentations-node
```

要以自动插桩方式运行 Node.js 应用，执行以下命令。

```bash
node --require @opentelemetry/auto-instrumentations-node/register  serviceA.js
```

对这两个服务，我们需要创建 `package.json` 文件，包含所有必要的依赖与运行命令。这个 JSON 包随后会在构建 Docker 镜像的过程中使用。

下面是 Service A 的 `package.json` 示例，其中指定了 `express` 与 `axios` 库，以及 OpenTelemetry 自动插桩库。

```json
{
  "name": "ServiceA",
  "version": "1.0.0",
  "description": "serviceA running in Cloud Run",
  "main": "index.js",
  "scripts": {
    "start": "node --require @opentelemetry/auto-instrumentations-node/register  serviceA.js"
  },
  "dependencies": {
    "@opentelemetry/api": "^1.8.0",
    "@opentelemetry/auto-instrumentations-node": "^0.43.0",
    "axios": "^1.6.2",
    "express": "^4.18.2"
  }
}
```

接着为 Service A 创建 [Dockerfile](https://docs.docker.com/reference/dockerfile/)。

```dockerfile
FROM node:20.12.0-slim
WORKDIR /usr/src/app
COPY package*.json ./
RUN npm install

# Copy local code to the container image.
COPY . .

# Run the web service on container startup.
ENV PORT=8080
CMD [ "npm", "start" ]
```

……然后把它推送到 Artifact Registry。

```bash
gcloud builds submit --tag europe-west9-docker.pkg.dev/blog-grafana-o11y-otel/grafana-o11y-otel/servicea:latest
```

对 Service B 重复同样的流程。

从 Cloud UI 可以看到我们的 Service A 与 Service B 容器已成功推送。

## 配置 OpenTelemetry Collector 以连接 Application Observability

Grafana Cloud Application Observability 与 OpenTelemetry Collector 兼容，并原生接受 OTLP。要把 OpenTelemetry Collector 设置为向 Grafana Cloud 发送数据的采集器：

- 创建和/或登录一个 Grafana Cloud 账号。若还没有，你今天就可以创建一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。
- [安装 OpenTelemetry Collector](https://opentelemetry.io/docs/collector/installation/)。

*注：OpenTelemetry Collector 有两个发行版：core 与 contrib。Application Observability 需要 **contrib 发行版**。*

### 1. 创建 OTel Collector 配置文件

OpenTelemetry Collector 需要一个 **config.yaml** 配置文件才能运行。好消息是，Application Observability 提供了引导式配置菜单，帮你生成 OTel Collector 配置。要获取这份配置，从列表中选择 **Add service → OpenTelemetry Collector**。

OpenTelemetry Collector 集成会生成一份可用于 Grafana Cloud Application Observability 的 OpenTelemetry Collector 配置。

为确保 collector 与 Cloud Run 服务无缝配合，我们可以在 extension 部分加入 `health_check` 选项。（更多细节见下文「部署 Cloud Run 服务」一节。）

```yaml
extensions:
  health_check:
...
service:
  extensions: [health_check,basicauth/grafana_cloud_tempo, basicauth/grafana_cloud_prometheus, basicauth/grafana_cloud_loki]
```

完整的配置文件见 [GitHub](https://github.com/kadjoudi/otel-cloud-run-grafana-o11y/tree/main/OTelCollector) 仓库。你也可以参阅 [Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/collector/opentelemetry-collector/?pg=serverless-observability-how-to-monitor-google-cloud-run-with-opentelemetry-and-grafana-cloud&plcmt=in-text#configuration)了解更多。

### 2. 创建 OTel Collector 的 Dockerfile

下面是把前述 OTel Collector 配置打包进 contrib collector 镜像的 Dockerfile 内容：

```dockerfile
FROM otel/opentelemetry-collector-contrib:0.94.0
COPY collector-config.yaml /etc/otelcol-contrib/config.yaml
```

### 3. 推送 OTel Collector

```bash
gcloud builds submit --tag europe-west9-docker.pkg.dev/blog-grafana-o11y-otel/grafana-o11y-otel/otelcollector:latest
```

## 部署 Cloud Run 服务

现在三个容器都已存放在 Artifact Registry 中。接下来可以部署 Google Cloud Run 服务了。我选择用 YAML 方式，配合 [Knative](https://knative.dev/docs/) 来配置 Cloud Run 服务。

在继续之前，有一点必须提到：OTel Collector 采用推送模型，因此当应用发送遥测数据时，它期望 OTel Collector 已就绪、能接收并导出数据。这意味着 OTel Collector 必须在应用之前启动，并在应用关闭之后才停止。

幸运的是，Google 为 Cloud Run sidecar 增加了一个很有用的特性：[**容器依赖（container dependency）**](https://cloud.google.com/run/docs/deploying#multicontainer-features)。这让我们能控制容器的启动与停止顺序：确保 OTel Collector 在 Service A 与 Service B 之前启动、在它们之后停止。这一点非常重要，否则我们就会漏掉本应采集的数据。我们还需要使用[启动健康检查探针](https://cloud.google.com/configuring/healthchecks)才能成功部署。

另外，按照 [OTEL 文档](https://opentelemetry.io/docs/languages/js/automatic/)的说明，我们会使用环境变量，在每个容器部分传入配置值。*注：目前只有 [Trace 支持](https://opentelemetry.io/docs/languages/js/automatic/)通过环境变量配置。*

例如，我们会使用以下环境变量。

|  |  |  |
| --- | --- | --- |
| 环境变量 | ServiceA 容器 | ServiceB 容器 |
| OTEL\_SERVICE\_NAME | ServiceA | ServiceB |
| OTEL\_LOG\_LEVEL | info | info |
| OTEL\_EXPORTER\_OTLP\_PROTOCOL | http/protobuf | http/protobuf |

下面来看 `service.yaml`，我们在其中设置容器启动顺序并指定健康检查探针。

```yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  annotations:
    run.googleapis.com/launch-stage: BETA
  name: grafana-o11y-otel
  labels:
    cloud.googleapis.com/location: "europe-west9"
spec:
  template:
    metadata:
      annotations:
# 下面这一行用于设置容器启动顺序
        run.googleapis.com/container-dependencies: '{"servicea":["otelcollector"],  "serviceb":["otelcollector"]}'
    spec:
      containers:
        - image: "europe-west9-docker.pkg.dev/blog-grafana-o11y-otel/grafana-o11y-otel/servicea:latest"
          name: servicea
          env:
            - name: OTEL_SERVICE_NAME
              value: "ServiceA"
            - name: OTEL_PROPAGATORS
              value: "tracecontext"
            - name: OTEL_LOG_LEVEL
              value: "info"
            - name: OTEL_EXPORTER_OTLP_PROTOCOL
              value: "http/protobuf"
          ports:
            - containerPort: 8080
        - image: "europe-west9-docker.pkg.dev/blog-grafana-o11y-otel/grafana-o11y-otel/serviceb:latest"
          name: serviceb
          env:
            - name: PORT
              value: "5050"
            - name: OTEL_SERVICE_NAME
              value: "ServiceB"
            - name: OTEL_PROPAGATORS
              value: "tracecontext"
            - name: OTEL_LOG_LEVEL
              value: "info"
            - name: OTEL_EXPORTER_OTLP_PROTOCOL
              value: "http/protobuf"
# 下面几行定义健康检查探针配置
        - image: "europe-west9-docker.pkg.dev/blog-grafana-o11y-otel/grafana-o11y-otel/otelcollector:latest"
          name: otelcollector
          startupProbe:
            httpGet:
              path: /
              port: 13133
          resources:
            limits:
              cpu: 1000m
              memory: 512Mi
```

来部署我们的 Cloud Run 服务。

```bash
 gcloud run services replace service.yaml
```

应得到类似如下输出，其中 `URL` 就是调用地址。

```text
Applying new configuration to Cloud Run service [grafana-o11y-otel] in project [blog-grafana-o11y-otel] region [europe-west9]
✓ Deploying... Done.
  ✓ Creating Revision...
  ✓ Routing traffic...
Done.
New configuration has been applied to service [grafana-o11y-otel].
URL: https://grafana-o11y-otel-xscqzsykua-od.a.run.app
```

部署完成后，你可以用下面的命令获取并保存服务 URL——其中 `$SERVICE_NAME` 是 YAML 文件中的服务名（`grafana-o11y-otel`），`$REGION` 是之前设置的 region（`europe-west9`）：

```bash
gcloud run services describe $SERVICE_NAME --platform managed --region $REGION --format 'value(status.url)'
```

通过 Cloud Run 控制台，可以确认我们的 Cloud Run 服务连同三个容器都已成功部署。此外，我们还能看到环境变量已更新。

现在你可以发一些请求来产生 trace 数据。我们用循环每五秒发一次请求（记得完成后停掉脚本）：

```bash
while true; do curl "https://grafana-o11y-otel-xscqzsykua-od.a.run.app"; sleep 5; done;
```

## 用 Grafana Cloud Application Observability 分析数据

一切按预期工作后，我们打开 Grafana Cloud 中的 Application Observability：

- 进入某个 stack：https://<your-stack-name.>grafana.net
- 展开 Grafana logo 下方的左上角菜单
- 点击 **Application**

Application Observability 依赖从 trace 生成并摄入 Grafana Cloud 的指标。这些指标用于在 Application Observability 中展示 Rate Error Duration（RED）方法的信息。

要完成设置，点击 **Enable Application Observability**。

*注：生成指标并显示图表可能需要最多五分钟。*

**Service Inventory** 页面列出所有向 Grafana Cloud 发送分布式 trace 的服务。可以看到我们成功捕获了 Service A 与 Service B。

我们也可以查看 **Service Map** 页面，以高层视图获得相关服务与健康指标的图形。

接着进入我们每个服务（Service A 与 Service B）的 **Service Overview** 页面。该页面提供健康状况概览，包含以下对象的 RED 指标：

- 服务本身
- 相关的上游与下游服务
- 在该服务上执行的操作

**Traces** 视图展示与我们服务相关的所有 trace。默认情况下，Application Observability 按 service 与 service namespace 过滤 trace。自定义搜索查询有两种方式：

- 使用 Trace 查询语言 TraceQL
- 点击 **Search** 使用可视化的 TraceQL 查询构建器

## 告诉我们你的想法！

总结一下，OpenTelemetry 让 Node.js 应用的自动插桩变得相当简单：安装自动插桩所需的 Node.js 包，并配置 OTel Collector 采集遥测数据并发往 Grafana Cloud 即可。

把 OpenTelemetry 强大的数据采集能力与 Grafana Cloud Application Observability 的可视化分析能力结合起来，组织就能获得全面的可观测性。这使团队能主动识别并处理问题，并优化其性能与可靠性——即便在可见性往往成问题的 serverless 环境中也是如此。

我们致力于持续改进，而你的反馈在这段旅程中无比宝贵。如果你用过 OTel 与 Grafana Cloud 做 serverless 可观测性，欢迎分享你的想法与体验。你可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=serverless-observability-how-to-monitor-google-cloud-run-with-opentelemetry-and-grafana-cloud&plcmt=in-text) 的 #opentelemetry 频道找到我们团队。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace 与仪表盘最简单的方式。我们最近为慷慨的永久免费额度增加了新特性，包括三个用户可使用全部 Enterprise 插件。此外，各种用例都有对应方案。**[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog-application-observability-ga&plcmt=in-txt)**！*

> 💡 **译注**：serverless 场景下遥测「推」而不是「拉」，根本原因是实例生命周期不可预测——拉取式（如 Prometheus scrape）很可能在你抓取之前实例就已经被回收。OTLP 推送使数据在进程关闭前就被送出；配合 Cloud Run 的 `container-dependencies` 保证 collector 后于应用停止，才能避免最后一段时间的数据丢失。

---

## 总结

**关键结论**

- 在应用容器前面用 Nginx、Envoy 或 Apache2 做代理
- 以选择自己的 region）的 blog-otel-grafana-o11y 项目里创建 otel-grafana-o11y 仓库
- 运行应用监控、日志与 trace（也就是真正实现可观测性）

**行文脉络**

- 先讲一些背景
- 准备 Node.js 应用
- 搭建 Cloud Run 服务
- 为 Node.js 服务配置自动插桩
- 配置 OpenTelemetry Collector 以连接 Application Observability
- 部署 Cloud Run 服务
- 用 Grafana Cloud Application Observability 分析数据
- 告诉我们你的想法！

*（本段由正文结构与核心要点自动整理。）*
