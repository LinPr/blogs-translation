# 如何用 OpenTelemetry resource attribute 与 Grafana Cloud Application Observability 加速根因分析

> 原文标题：How to use OpenTelemetry resource attributes and Grafana Cloud Application Observability to accelerate root cause analysis
> 原文链接：https://grafana.com/blog/how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis/
> 发布日期：2024-06-18

---


## 核心要点

- 1. 运行应用并打开 <http://localhost:8080/rolldice，确认它能正常工作
- 1. 导航到 https://<your-stack-name.grafana.net 对应的 stack
- 4. 你就能看到不同的指标图表了
- 2. 点击 Application，选择你选定的应用名称
- 2. 点击 Service & Operation 区域内的任意一行，会打开该 span 的细节

## 导读

设想这样一个场景：你使用 [OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis&plcmt=in-text)，可观测性后端跑在若干台主机上。你采集应用延迟数据，发现近期有所上升，想深入调查。但你怎么知道是哪台主机导致了劣化？（全文分 4 个小节展开。）

---

这正是 [OpenTelemetry resource](https://opentelemetry.io/docs/languages/js/resources/) 的用武之地。

在 OpenTelemetry 语境中，*resource* 代表产生遥测数据的实体，例如容器、主机、进程、服务或操作系统。创建 `TraceProvider` 或 `MetricProvider` 时，会为其关联一个 resource，因此其 `Tracer` 与 `Meter` 产生的所有 span 与指标都会带上这个 resource。

下图示意 resource、attribute 与遥测数据之间的关系：

```
  ┌───────────────────────────────────────────────────────┐
  │  Resource＝产生遥测数据的实体                         │
  │  （host / container / process / service / OS）        │
  │                                                       │
  │  attributes：                                         │
  │    host.id            = 5E60C495-…                    │
  │    host.name          = worker-03                     │
  │    service.instance.id= 12098e72-…                    │
  │    os.type            = linux                         │
  └───────────────────────────┬───────────────────────────┘
                              │ 由 resource detector 采集
                              ▼
  ┌───────────────────────────────────────────────────────┐
  │  TraceProvider / MetricProvider                       │
  └───────────┬───────────────────────────┬───────────────┘
              ▼                           ▼
  ┌────────────────────┐      ┌────────────────────────┐
  │ Tracer → Spans     │      │ Meter → Metrics        │
  │ （每条 span 挂上    │      │ （每个时间序列挂上     │
  │   该 resource）    │      │   该 resource）        │
  └────────────────────┘      └────────────────────────┘
              │                           │
              └─────────────┬─────────────┘
                            ▼
      Application Observability：按 resource 属性 Breakdown
                            │
                            ▼
               定位到「哪台主机 / 哪个实例」出问题
```

每个 resource 都有自己的*属性（attributes）*集合。例如，一台主机有关于其 ID、镜像、名称、类型、IP 与 CPU 的属性。有了这些信息，你就能过滤并缩小到哪些主机导致了问题。你甚至可以比较属性来发现规律。例如你可能注意到某种类型的所有主机延迟都更好，然后可以利用这一信息去调整其余主机，向性能更好的那些看齐。

关于 resource 的信息是通过 OpenTelemetry *[resource detector](https://opentelemetry.io/docs/languages/php/resources/#resource-detection)* 采集的，但并非所有 resource detector 都默认启用。

下面我们详细看看如何用 resource detector 采集 resource attribute，以及如何用 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 从这些属性中得出有意义的洞察。

## 如何采集 resource attribute

大多数 OpenTelemetry SDK 都提供了一组可用的 resource detector。最常见的包括 host、cloud provider、service、process、process runtime、operating system、container 与 Kubernetes。每种语言的 SDK 都有各自设置 resource detector 的方式。

你可以查阅各语言的文档，了解每种 resource detector 类型的具体设置方式：

- **Java**：[AWS](https://github.com/open-telemetry/opentelemetry-java-contrib/tree/main/aws-resources)、[GCP](https://github.com/open-telemetry/opentelemetry-java-contrib/tree/main/gcp-resources)、[Providers](https://github.com/open-telemetry/opentelemetry-java-contrib/tree/main/resource-providers)
- **.NET**：[AWS](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Resources.AWS)、[Azure](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Resources.Azure)、[Container](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Resources.Container)、[GCP](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Resources.Gcp)、[Host](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Resources.Host)、[Process](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Resources.Process)、[Runtime](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/main/src/OpenTelemetry.Resources.ProcessRuntime)
- **Node.js**：[Alibaba](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/main/detectors/node/opentelemetry-resource-detector-alibaba-cloud)、[AWS](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/main/detectors/node/opentelemetry-resource-detector-aws)、[Azure](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/main/detectors/node/opentelemetry-resource-detector-azure)、[Container](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/main/detectors/node/opentelemetry-resource-detector-container)、[GCP](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/main/detectors/node/opentelemetry-resource-detector-gcp)、[Instana](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/main/detectors/node/opentelemetry-resource-detector-instana)、[General](https://github.com/open-telemetry/opentelemetry-js/tree/main/experimental/packages/opentelemetry-sdk-node#resourcedetectors)
- **Go**：[AWS](https://github.com/open-telemetry/opentelemetry-go-contrib/tree/main/detectors/aws)、[GCP](https://github.com/open-telemetry/opentelemetry-go-contrib/tree/main/detectors/gcp)
- **Python**：[Azure](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/resource/opentelemetry-resource-detector-azure)、[Container](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/resource/opentelemetry-resource-detector-container)
- **PHP**：[Azure](https://github.com/open-telemetry/opentelemetry-php-contrib/tree/main/src/ResourceDetectors/Azure)、[Container](https://github.com/open-telemetry/opentelemetry-php-contrib/tree/main/src/ResourceDetectors/Container)

本文后面会走一遍在 Node.js 中设置 resource detector 的例子。

> ### 致力于上游 OpenTelemetry
>
> 我们认为有几个 resource attribute 对用户很有帮助，例如主机与服务的 ID、名称与版本。OpenTelemetry SDK 是增量开发的，不同语言在功能开发顺序上的优先级可能不同。参与这些 SDK 的人数也各不相同，这意味着有些语言比其他语言稍微领先一些。这正是我们的团队一直在不同语言 SDK 中积极实现某些属性的 resource detector 的原因——我们可以把它们都带到同样的水平。
>
> 在 Grafana Labs，我们非常重视、并[深度投入](https://grafana.com/blog/2024/01/31/opentelemetry-and-grafana-labs-whats-new-and-whats-next/?pg=how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis&plcmt=in-text) OpenTelemetry 项目。这意味着我们创建或改进 resource detector 的工作是直接在上游完成的，以惠及所有用户，而不仅仅是 Grafana 用户。

## 如何使用 resource attribute

现在我们走一遍如何采集 `host.id` 与 `service.instance.id` 信息的例子，它们是我们的 OpenTelemetry SDK 团队参与过的 resource attribute 范例。现在这些属性可以通过各自的 resource detector 采集，或作为云厂商 resource detector 的一部分，在 Node.js、Java、.NET、Go、Python 与 PHP SDK 中采集：

- `host.id`：唯一主机 ID。在云上，它必须是云厂商分配的 `instance_id`。对非容器化系统，它应该是 `machine-id`。
- `service.instance.id`：服务实例的字符串 ID，格式为 UUID。对于相同的 `service.namespace,service.name` 组合，每个实例必须唯一。

*注：本指南面向本地开发或评估环境，会直接把数据发送到 Grafana Cloud，不经过 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 或 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)。生产环境指南可以看[这里](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/instrument/nodejs/?pg=how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis&plcmt=in-text)。*

*你也可以把数据发送到 Grafana Cloud 或自托管的 Grafana LGTM Stack（可参考这份[指南](https://github.com/grafana/docker-otel-lgtm/)），并用 Grafana 构建自己的仪表盘。*

*由于 OpenTelemetry 是厂商中立的，你也可以按照本文步骤用于任何接受 OTLP 协议 OpenTelemetry 数据的厂商后端——忽略 Grafana 特有的部分即可。*

请确保本地已安装 [Node.js 与 npm](https://docs.npmjs.com/downloading-and-installing-node-js-and-npm)。

### 创建一个 Node.js 应用

如果你已有应用，可以跳过这一步。本示例使用一个基础的 [Express](https://expressjs.com/) 应用，你也可以用其他框架。

1. 在开发目录中创建一个空的 `package.json`。

   npm init -y
2. 安装 Express 依赖。

   npm install typescript ts-node @types/node express @types/express

   npx tsc --init
3. 创建一个 `app.ts` 文件。

```text
import express, { Express } from 'express';

const PORT: number = parseInt(process.env.PORT || '8080');
const app: Express = express();

function getRandomNumber(min: number, max: number) {
 return Math.floor(Math.random() * (max - min) + min);
}

app.get('/rolldice', (req, res) => {
 res.send(getRandomNumber(1, 6).toString());
});

app.listen(PORT, () => {
 console.log(`Listening for requests on http://localhost:${PORT}`);
});
```

1. 运行应用并打开 <http://localhost:8080/rolldice>，确认它能正常工作。

   $ npx ts-node app.ts Listening for requests on <http://localhost:8080>

下面的命令会安装 Node.js API、SDK 与自动插桩工具。

```bash
npm install --save @opentelemetry/api
npm install --save @opentelemetry/auto-instrumentations-node
```

### 配置应用

接下来，我们需要获取连接 Grafana 的认证环境变量。

1. 登录 [Grafana Cloud](https://grafana.com/?pg=how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis&plcmt=in-text)（还没有 Grafana Cloud 账号？[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）。浏览器会导航到 Grafana Cloud Portal 页面：[https://grafana.com/profile/org](https://grafana.com/profile/org?pg=how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis&plcmt=in-text)。如果该账号可以访问多个 Grafana Cloud 组织，从左上角 **organization** 下拉框中选择一个组织。如果该组织可以访问多个 Grafana Cloud stack，从**左侧边栏**或主 **Stacks** 列表导航到某个 stack。
2. 选定一个 stack（或在只有一个 stack 的情况下），在 **Manage your Grafana Cloud Stack** 之下，点击 OpenTelemetry 区域的 **Configure**。

1. 在 **Password/API Token** 区域，点击 **Generate now** 创建一个新的 API token：

- 给 API token 起个名字——例如 `test-service`。
- 点击 **Create token**。
- 不要复制 token，直接点击 **Close**。
- 点击 **Copy to Clipboard**，把环境变量复制到剪贴板。

1. 选一个 Service Name 来标识该服务——例如 `test`。

现在，用你上面获取的信息更新下面的 shell 脚本以配置应用，并启用自动插桩。

```bash
# 来自上述步骤的认证环境变量
export OTEL_EXPORTER_OTLP_PROTOCOL="http/protobuf"
export OTEL_EXPORTER_OTLP_ENDPOINT="https://..."
export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Basic ..."
export OTEL_SERVICE_NAME=

export OTEL_TRACES_EXPORTER="otlp"
export OTEL_METRICS_EXPORTER="otlp"
export NODE_OPTIONS="--require @opentelemetry/auto-instrumentations-node/register"

# 列出我们想采集其属性的 resource detector
export OTEL_NODE_RESOURCE_DETECTORS="env,host,os,serviceinstance"
```

如果你的应用使用云厂商，把它加到上面 `OTEL_NODE_RESOURCE_DETECTORS` 环境变量的 detector 列表里。

```bash
# Alibaba Cloud
export OTEL_NODE_RESOURCE_DETECTORS="env,host,serviceinstance,alibaba"

# Amazon Web Services
export OTEL_NODE_RESOURCE_DETECTORS="env,host,os,serviceinstance,aws"

# Azure
export OTEL_NODE_RESOURCE_DETECTORS="env,host,os,serviceinstance,azure"

# Google Cloud Platform
export OTEL_NODE_RESOURCE_DETECTORS="env,host,os,serviceinstance,gcp"
```

### 运行应用

现在一切都配置好了，可以运行应用了。

```bash
$ npx ts-node app.ts
OpenTelemetry automatic instrumentation started successfully
OpenTelemetry automatic instrumentation started successfully
Listening for requests on http://localhost:8080
```

## 在 Application Observability 中观察服务

在 Grafana Cloud 中打开 Application Observability：

1. 导航到 `https://<your-stack-name>.grafana.net` 对应的 stack。
2. 展开 Grafana logo 下方左上角的菜单。
3. 点击 **Metrics**，然后点击 **New metric exploration**。
4. 你就能看到不同的指标图表了。

### 定位有问题的 resource

指标页面会列出当前发送到你的 Grafana 实例的所有指标。你也可以过滤出想关注的指标，例如延迟。

从列表中，你可以点击 **Select** 来选择要进一步分析的图表。

例如，选择 `traces_spanmetrics_latency_count` 的图表，会打开一个页面，列出所有可以用于拆分的 resource。点击任意取值，你就能看到按所选 resource 的不同属性取值拆分的各种图表。你也可以点击 **Breakdown** 标签，然后点击任意 resource 名称来完成同样的选择。下面是选择 `host_id` 时的样子：

在这个例子中，我们可以看到第一张图比其他图的值更高。如果你已经知道那台主机与其他主机的差异，这有助于你确定是什么导致那个特定 resource 的延迟更高。选择其他 resource（例如 `service_instance_id` 等）时的做法类似。

### 按 resource attribute 取值过滤 trace

如果仅知道上一步发现的 resource attribute 还不够，你可以在 **Traces** 标签获取更多细节。按以下步骤操作：

1. 展开 Grafana logo 下方左上角的菜单。
2. 点击 **Application**，选择你选定的应用名称。
3. 点击 **Traces** 标签。

你会注意到它正被 `{resource.service.name="test"}` 过滤。

在 TraceQL 中选择 **Edit**，并添加你采集到的任意 resource attribute，例如：

1. 查看来自同一 host ID 的所有 trace：`{resource.service.name="test" && resource.host.id="5E60C495-B5F9-54CA-B256-30016D15AAE4"}`
2. 查看来自同一 service instance ID 的所有 trace：`{resource.service.name="test-service-id-6" && resource.service.instance.id="12098e72-fd23-4927-92d4-65a205014241"}`

这会列出与你所选取值匹配的 trace。要获取这些 trace 的更多细节，你可以：

1. 点击你感兴趣的那条 trace 的 **Trace ID** 列取值。这会在右侧打开一个区域，显示该 trace 的细节。
2. 点击 **Service & Operation** 区域内的任意一行，会打开该 span 的细节。
3. 点击 **Resource Attributes** 或 **Span Attributes**，会列出随该 span 发送的所有取值。

掌握了 resource attribute 的取值，你就可以判断哪些取值对你的应用最优，然后调整那些未达预期的部分。

## 告诉我们你的想法

我们很想听听你使用 Application Observability 与 OpenTelemetry 的体验！欢迎通过 [https://slack.grafana.com](https://slack.grafana.com?pg=how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis&plcmt=in-text) 加入我们的社区 Slack，进入 [#application-observability](https://grafana.slack.com/archives/C05E87XRK3J) 频道与我们交流。

另外，完整的实现细节与最佳实践，可以查看我们的 [Application Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=how-to-use-opentelemetry-resource-attributes-and-grafana-cloud-application-observability-to-accelerate-root-cause-analysis&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace 与仪表盘最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：resource 与 span attribute 的区别常被混淆：resource 描述「谁在产生数据」（主机、容器、服务实例），在进程生命周期内基本不变；span attribute 描述「这一次操作的具体细节」（HTTP 状态码、DB 语句）。因此按 `host.id` 拆分面板、按 `resource.host.id` 过滤 TraceQL 是排查「某台机器/某个实例有问题」的标准动作。注意 `OTEL_NODE_RESOURCE_DETECTORS` 是**白名单**语义：不写 `serviceinstance`，`service.instance.id` 就不会被采集，指标里也就无法按实例拆分。

---

## 总结

**关键结论**

- 1. 运行应用并打开 <http://localhost:8080/rolldice，确认它能正常工作
- 1. 导航到 https://<your-stack-name.grafana.net 对应的 stack
- 4. 你就能看到不同的指标图表了

**行文脉络**

- 如何采集 resource attribute
- 如何使用 resource attribute
- 在 Application Observability 中观察服务
- 告诉我们你的想法

*（本段由正文结构与核心要点自动整理。）*
