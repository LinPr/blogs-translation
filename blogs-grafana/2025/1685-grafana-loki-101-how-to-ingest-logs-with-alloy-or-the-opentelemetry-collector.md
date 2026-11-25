# Grafana Loki 101：如何用 Alloy 或 OpenTelemetry Collector 摄取日志

> 原文标题：Grafana Loki 101: How to ingest logs with Alloy or the OpenTelemetry Collector
> 原文链接：https://grafana.com/blog/grafana-loki-101-how-to-ingest-logs-with-alloy-or-the-opentelemetry-collector/
> 发布日期：2025-02-25

---


## 核心要点

- Grafana Loki——我们可水平扩展、高可用、多租户的日志聚合系统——正面应对这些挑战，为你提供一个既成本高效又易于运维的开源工具
- 所以，虽然大多数数据库使用基于特定结构的索引来帮助归类数据，Loki 允许你以任意格式发送日志
- 如果你还没迁移，他甚至提供了迁移到 Alloy 的信息
- OpenTelemetry 正迅速成为行业标准，它能提供一致的属性与格式集合，帮助解决其中一些问题
- 根据你的配置方式，我们建议用以下两种模式之一部署 Loki

## 导读

日志在可观测性中扮演关键角色，但它们也自带挑战。[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)——我们可水平扩展、高可用、多租户的日志聚合系统——正面应对这些挑战，为你提供一个既成本高效又易于运维的开源工具。（全文分 4 个小节展开。）

---

本文中，我们先多介绍一点 Loki 的工作方式，然后通过两个演示带你用 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 或 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 配置 Loki 开始摄取日志。我们还会提供更多资源，帮你快速从日志中获得最大价值，那我们开始吧。

## 什么是 Loki？

在讨论如何用 Loki 摄取日志之前，先退一步看 Loki 要解决的挑战。又因为 Loki 并不遵循传统日志系统的一些模式，理解它的工作方式也很重要。

日志的存储成本可能很高——尤其在没有有效压缩技术的情况下——而且它们常常分散在不同文件、系统甚至网络中。大规模下人工搜索也很困难：随着日志量增长，查询会越来越多地吃掉时间与算力。此外，由于存在可选组件与多种格式，标准化程度也不足。

我们把 Loki 设计为优化存储成本，并帮你无论日志是什么格式都能快速、轻松地筛选。所以，虽然大多数数据库使用基于特定结构的索引来帮助归类数据，Loki 允许你以任意格式发送日志。你定义少量 [label](https://grafana.com/docs/loki/latest/get-started/labels/?pg=blog&plcmt=body-txt)（容器名、环境、主机名），Loki 就为这些 label 建索引，而不是为整行日志建索引，这让它灵活得多。

对这些数据执行查询时，你不必依赖一个巨大且高度结构化的索引。相反，Loki 只搜索并获取与查询中给出的 label 匹配的 chunk。这通常以并行方式完成，因此更快、更具成本效益。

要理解这一切如何运作，需要知道 Loki 本质上是基于微服务的架构。它的组件包括处理入站请求的 distributor，以及持久化数据并发送到长期存储的 ingester。还有 query frontend、scheduler 与 querier 协同组织并执行用户查询，以及 compactor、ruler 等其他服务。数据随后以两种主要文件类型存储：index（label）与 chunk（压缩后的日志条目流）。

下图示意写入与读取两条链路：

```
 写路径
 client ──▶ distributor ──▶ ingester ──▶ 对象存储（chunk + index）
              （校验/复制）   （前缀校验、
                             去重、拒绝乱序）

 读路径
 client ──▶ query frontend ──▶ scheduler ──▶ querier ──▶ ingester（近实时）
            （拆分大查询、       （排队、        │
              结果缓存）          公平调度）      └────▶ 对象存储（历史数据）
```

> 注：如果想更细致地了解各组件，来自 "Zero to Hero: Loki" 系列的[这个视频](https://www.youtube.com/watch?v=_hv4i84Z68s&list=PLDGkOdUX1Ujr9QOsM--ogwJAYu6JD48W7&index=8)用一座实体的日志处理厂做类比，逐个拆解了每个组件。

根据你的配置方式，我们建议用以下两种模式之一部署 Loki：

- **Monolithic（单体）。** 对初学者来说这是最好的起点。它把所有组件作为单个二进制或 Docker 镜像运行。单体模式甚至可以扩到多个副本，作为中间选项。
- **Microservices（微服务）。** 为 Kubernetes 部署而设计，你可以把各组件作为完全独立的服务运行。这是最可扩展、最灵活、最可靠的选项，但也最复杂。

要了解更多关于 Loki 与我们刚讲的内容，请观看下面这个由 Grafana Labs 两位高级开发者倡导者 Nicole van der Hoeven 与 Jay Clifford 主讲的 "How to Get Started with Loki" 视频。视频中还包含一个单体模式入门与在 Grafana 中可视化数据的演示。

## 如何用 Grafana Alloy 向 Loki 摄取日志

现在你对 Loki 如何工作有了更好的理解，我们来看看如何把遥测数据送入 Loki。入门来说，采集并发送日志到 Loki 有三种主要方式：

- **主要方式（Primary）。** 该方式依赖 Grafana Alloy——我们对 OpenTelemetry Collector 的发行版，内置 Prometheus 优化，同时支持 metrics、logs、traces 与 profiles 多种信号。
- **专用方式（Specialized）。** 包括标准 OpenTelemetry Collector 与 Promtail。下一节我们会更深入地讨论。
- **第三方方式（Third party）。** 包括各种 Loki 兼容客户端，各有自己的配置规范。（本文不覆盖，但我们也有[针对 Fluentd 与 Fluent Bit 的具体演示](https://www.youtube.com/watch?v=s43IBSVyTpQ)。）

如果你是 Loki 新手，我们建议从主要方式开始。如前面提到的，Grafana Alloy 是一个通用遥测采集器，提供完整的日志组件套件，用于采集、转换与发送日志信号。这可以在两种模式下完成：

- **Loki pipeline。** 完全 Loki 原生的 pipeline，允许 Alloy 组件基于 Loki 默认的 payload 结构收发日志。如果你采集的是服务器、Kubernetes 集群或基于 Syslog 的设备的基础设施日志，这是最好的上手 pipeline。
- **OpenTelemetry pipeline。** 使用 OpenTelemetry Collector 组件构建的完全原生 OpenTelemetry pipeline。它提供一种厂商中立的方式采集日志，并发送到符合 OpenTelemetry 标准的数据库。

选哪种取决于你的需求，但 Alloy 最棒的地方在于你可以并行运行两种 pipeline 风格，所以以后优先级变了也不用更换采集器。

想自己试试，我们做了一个交互式演示，你可以通过[这个 GitHub 仓库](https://github.com/grafana/loki-fundamentals/tree/intro-to-ingesting)或在我们的 [Killercoda 沙箱](https://killercoda.com/grafana-labs/course/loki/intro-to-ingest)里跟着做。我们还会用演示应用 Carnivorous Greenhouse 来采集日志。

首先，用这条命令启动环境，它会构建 Docker 镜像并启动容器：

```
docker compose up -d
```

然后运行这条命令检查这些容器的状态：

```
docker ps
```

接下来需要构建 Alloy 配置。用 `local.file_match` 找到存放我们日志的目录。

```
local.file_match "applogs" {
    path_targets = [{"__path__" = "/tmp/app-logs/app.log"}]
    sync_period = "5s"
}
```

把这个文件加到我们的 `alloy-config.alloy` 中：

```
echo 'local.file_match "applogs" {
    path_targets = [{"__path__" = "/tmp/app-logs/app.log"}]
    sync_period = "5s"
}' >> ./alloy-config.alloy
```

然后用这份配置重载 Alloy：

```
curl -X POST http://localhost:12345/-/reload
```

完成后，你应该能在 Alloy UI 中看到新组件。

接下来，用 `loki_push` 组件连接 Loki 并把日志写入其中：

```
loki.write "local_loki" {
    endpoint {
        url = "http://loki:3100/loki/api/v1/push"
    }
}
```

并把它加到我们的配置中：

```
echo 'loki.write "local_loki" {
    endpoint {
        url = "http://loki:3100/loki/api/v1/push"
    }
}' >> ./alloy-config.alloy
```

重载 Alloy 后，你会在 Alloy UI 中看到这些组件，此时就可以开始抓取日志了。我们使用 `loki.source.file` 组件：

```
loki.source.file "local_files" {
    targets    = local.file_match.applogs.targets
    forward_to = [loki.write.local_loki.receiver]
}
```

然后把它加到我们的配置中：

```
echo 'loki.source.file "local_files" {
    targets    = local.file_match.applogs.targets
    forward_to = [loki.write.local_loki.receiver]
}' >> ./alloy-config.alloy
```

再次重载 Alloy，在 UI 中看到该组件。完成后，你可以去 Carnivorous Greenhouse 的 UI 确认自己在产生日志，然后到 Grafana 中查询日志。

下一步是开始添加 [label](https://grafana.com/docs/loki/latest/get-started/labels/?pg=blog&plcmt=body-txt)。label 是键值对，你可以把它想成描述日志流的元数据，它们让你更有效地过滤与查询日志。本文不深入讲 label 最佳实践，但一般规则是：用 label 区分不同日志流，并归组你经常查询的数据。label 的取值还应是有限的，以防索引失控增长。

> 💡 **译注**：Loki 与"全文索引"型日志系统最大的差异就在这里——只有 label 进索引，日志正文只被压缩存进 chunk 后顺序扫描。所以"label 基数爆炸"和"日志量大但 label 少"对 Loki 而言是完全不同性质的问题。

关于上面步骤的更多背景，以及如何动态添加 label 的细节，请观看下面 Jay 的 "Introduction to Ingesting logs with Loki" 视频。如果你还没迁移，他甚至提供了迁移到 Alloy 的信息。

## 如何用 Loki 摄取 OpenTelemetry 日志

如前所述，日志的一个主要挑战是构成一条日志条目的组件种类繁多，以及日志可以被格式化的方式多种多样。[OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=grafana-loki-101-how-to-ingest-logs-with-alloy-or-the-opentelemetry-collector&plcmt=in-text) 正迅速成为行业标准，它能提供一致的属性与格式集合，帮助解决其中一些问题。

不过，某些 OpenTelemetry 属性是可选的。此外，日志组件在网络传输时是压缩的，解包后通常以 JSON 格式呈现。

Loki 自带完全兼容 OpenTelemetry 的端点。这意味着你可以用 [OpenTelemetry 协议（OTLP）](https://opentelemetry.io/docs/specs/otel/protocol/)格式把日志直接发送到 Loki，无需先转换 payload 格式。这让你能构建简单得多的基于 OpenTelemetry 的 pipeline，无需关心 Loki 的 payload 结构。这也意味着你可以使用官方 OpenTelemetry Collector，而不必用包含第三方转换器的 OpenTelemetry Collector Contrib。

要亲手看看如何用 Loki 摄取 OpenTelemetry 日志，我们回到 Carnivorous Greenhouse 应用。用我们准备好的 [GitHub 仓库](https://github.com/grafana/loki-fundamentals/tree/intro-to-otel)或 [Killercoda 沙箱](https://killercoda.com/grafana-labs/course/loki/intro-to-ingest-otel)跟着做。

在这个交互式演示中，我们用以下命令创建环境：

```
python3 -m venv .venv
source ./.venv/bin/activate
```

接下来，需要安装 Carnivorous Greenhouse 应用依赖的 Python 包：

```
pip install -r requirements.txt
```

你需要安装插桩应用所需的 OpenTelemetry 包，包括包含 OpenTelemetry API 与 SDK 的 `opentelemetry-distro`，以及允许我们以 OTLP 格式导出日志的 `opentelemetry-exporter-otlp`：

```
pip install opentelemetry-distro opentelemetry-exporter-otlp
```

现在可以用 OpenTelemetry 编排我们的应用了。首先，需要在应用中引入依赖。我们会用 VS Code 编辑器，把下面的代码片段复制到编辑器中的 `app.py` 文件里名为 `#### otel dependencies ####` 的区块下：

```
# Import the function to set the global logger provider from the OpenTelemetry logs module.
from opentelemetry._logs import set_logger_provider

# Import the function to set the global logger provider from the OpenTelemetry logs module.
from opentelemetry._logs import set_logger_provider

# Import the OTLPLogExporter class from the OpenTelemetry gRPC log exporter module.
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import (
    OTLPLogExporter,
)

# Import the LoggerProvider and LoggingHandler classes from the OpenTelemetry SDK logs module.
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler

# Import the BatchLogRecordProcessor class from the OpenTelemetry SDK logs export module.
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor

# Import the Resource class from the OpenTelemetry SDK resources module.
from opentelemetry.sdk.resources import Resource
```

下一步是初始化 OpenTelemetry logger 并把日志导出到 OpenTelemetry Collector。把下面的代码片段复制到同一个 `app.py` 文件中 `## Otel logger initialization ##` 区块下：

```
# Create an instance of LoggerProvider with a Resource object that includes
# service name and instance ID, identifying the source of the logs.
logger_provider = LoggerProvider(
    resource=Resource.create(
        {
            "service.name": "greenhouse-app",
            "service.instance.id": "instance-1",
        }
    ),
)

# Set the created LoggerProvider as the global logger provider.
set_logger_provider(logger_provider)

# Create an instance of OTLPLogExporter with insecure connection.
exporter = OTLPLogExporter(insecure=True)

# Add a BatchLogRecordProcessor to the logger provider with the exporter.
logger_provider.add_log_record_processor(BatchLogRecordProcessor(exporter))

# Create a LoggingHandler with the specified logger provider and log level set to NOTSET.
handler = LoggingHandler(level=logging.NOTSET, logger_provider=logger_provider)

# Attach OTLP handler to the root logger.
logging.getLogger().addHandler(handler)
```

现在可以用 OpenTelemetry Collector、Loki 与 Grafana 运行我们的技术栈了。首先运行：

```
docker-compose up -d
```

然后运行这条命令启动 Carnivorous Greenhouse 应用：

```
python app.py
```

应用运行后，你可以访问它并执行产生日志的操作，包括创建账号、登录、从饥饿的植物那里采集指标。那些日志随后会被发送到 Loki，你就能查询并可视化数据了。

观看下面的 "Introduction to Ingesting OpenTelemetry Logs with Loki" 视频，更细致地了解我们概述的步骤。视频中 Jay 还详细介绍了 OpenTelemetry Collector 以及结构化元数据（structured metadata）在 Loki 中的作用，并带你走一遍在 Grafana 中查询数据的过程。

## 今天就上手 Loki

希望这为你提供了开始向 Loki 摄取日志所需的基础。想了解更多，请查看 Jay 与 Nicole 的完整 "[Zero to Hero: Loki](https://www.youtube.com/watch?v=1uk8LtQqsZQ&list=PLDGkOdUX1Ujr9QOsM--ogwJAYu6JD48W7)" 系列，或阅读我们 Ed Welch 的"[简明指南](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=blog&plcmt=body-txt)"Loki 博客系列，其中包含关于 [label](https://grafana.com/blog/2023/12/20/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=blog&plcmt=body-txt)、[查询性能](https://grafana.com/blog/2023/12/28/the-concise-guide-to-loki-how-to-get-the-most-out-of-your-query-performance/?pg=blog&plcmt=body-txt)与[摄取乱序日志](https://grafana.com/blog/2024/01/04/the-concise-guide-to-loki-how-to-work-with-out-of-order-and-older-logs/?pg=blog&plcmt=body-txt)的文章。

你也应该阅读[我们的文档](https://grafana.com/docs/loki/latest/send-data/?pg=blog&plcmt=body-txt)，我们在那里提供了各种关于向 Loki 发送日志的新信息，包括从 [Kubernetes Helm chart](https://grafana.com/docs/loki/latest/send-data/k8s-monitoring-helm/?pg=blog&plcmt=body-txt)、[Kafka](https://grafana.com/docs/loki/latest/send-data/alloy/examples/alloy-kafka-logs/?pg=blog&plcmt=body-txt)等来源发送数据的教程。

如果你在寻找更多快速上手的方式，无论你对 Loki 的内部机制理解到什么程度，都可以看看 [Grafana Cloud Logs](https://grafana.com/products/cloud/grafana-logs/?pg=blog&plcmt=body-txt)——由 Loki 驱动的全托管方案，以及 [Logs Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt)——从日志中获取洞察的免查询体验。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Grafana Loki——我们可水平扩展、高可用、多租户的日志聚合系统——正面应对这些挑战，为你提供一个既成本高效又易于运维的开源工具
- 所以，虽然大多数数据库使用基于特定结构的索引来帮助归类数据，Loki 允许你以任意格式发送日志
- 如果你还没迁移，他甚至提供了迁移到 Alloy 的信息

**行文脉络**

- 什么是 Loki？
- 如何用 Grafana Alloy 向 Loki 摄取日志
- 如何用 Loki 摄取 OpenTelemetry 日志
- 今天就上手 Loki

*（本段由正文结构与核心要点自动整理。）*
