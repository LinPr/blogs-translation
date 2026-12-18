# 用 OpenTelemetry Java Agent 获取 JMX 指标洞察

> 原文标题：Gaining JMX Metric Insights with the OpenTelemetry Java Agent
> 原文链接：<https://opentelemetry.io/blog/2023/jmx-metric-insight/>
> 发布日期：文中未注明

---

## 核心要点

- JMX（Java Management Extensions）是一种管理和监控 Java 应用的技术
- 通过 JMX 指标可以获取应用性能和资源使用的详细信息，帮助识别趋势或潜在问题
- 该模块可以原生收集和导出应用服务器通过本地 MBeans 暴露的指标
- 所需的 MBeans 和对应指标可通过 YAML 配置文件描述
- 用户也可以通过 YAML 文件提供自定义指标定义

## 导读

[JMX](https://www.oracle.com/technical-resources/articles/javase/jmx.html)（Java Management Extensions）是一项用于管理和监控 Java 应用的技术。从 JMX 指标中可以获知应用的性能与资源使用等详细信息。这些数据能帮你发现趋势或潜在问题，在演变成严重故障前采取措施。出现问题时，我们也能借助采集到的指标进行诊断，并优化系统以达到最佳性能。（全文分 3 个小节展开。）

---

随着 [JMX Metric Insight](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/61d1e53727bede6e5289fd996ea3c95ee89c4bb6/instrumentation/jmx-metrics?from_branch=main) 模块并入 [OpenTelemetry Java agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation)，我们不再需要为了采集 JMX 指标而单独部署一个服务。agent 现在可以原生地采集并导出应用服务器通过被插桩应用本地 [MBeans](https://docs.oracle.com/javase/tutorial/jmx/mbeans/index.html) 暴露的指标。所需的 MBean 与对应指标可通过一份 YAML 配置文件描述，每条指标配置允许精确地选择和标识指标。JMX Metric Insight 自带若干预定义配置，为流行的应用服务器或框架提供精选的 JMX 指标集合，例如：

- [ActiveMQ](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/09671184832be2ca5a8356a5753a001a49a300b8/instrumentation/jmx-metrics/javaagent/activemq.md?from_branch=main)
- [Hadoop](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/3df64dabf914606bebb74dbf83fc45021b773368/instrumentation/jmx-metrics/javaagent/hadoop.md?from_branch=main)
- [Jetty](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/e4547d427d4ca69c4cee9912263ac988775b7771/instrumentation/jmx-metrics/javaagent/jetty.md?from_branch=main)
- [Kafka Broker](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/2bdddafdc49d17d8e5482f4f97b782afe85884d3/instrumentation/jmx-metrics/javaagent/kafka-broker.md?from_branch=main)
- [Tomcat](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/4ec198fbadeadd1dd53bd07ecd356239c577efd4/instrumentation/jmx-metrics/javaagent/tomcat.md?from_branch=main)
- [WildFly](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/39a68b068d88e6389824b5ae406c8f8c9e344b96/instrumentation/jmx-metrics/javaagent/wildfly.md?from_branch=main)

你也可以通过一份或多份 YAML 文件提供自定义指标定义。更多信息见 [YAML 文件语法文档](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/bc8deee72a88bc7cccb401adde14a422ca424dc4/instrumentation/jmx-metrics/javaagent?from_branch=main#configuration-files)。

> 💡 **译注**：**JMX（Java Management Extensions）** 是 Java 平台标准的监控管理框架，通过 **MBean**（Managed Bean，受管 Bean）暴露应用的运行时指标。**Java agent** 是一种在 JVM 启动时通过 `-javaagent` 参数挂载的组件，可在类加载时做字节码插桩。JMX Metric Insight 把 JMX 指标采集能力直接内置到 OTel Java agent，省去部署额外 JMX 采集器的麻烦。

## 观察 Kafka Broker 指标

下面我们用 JMX Metric Insight 模块导出预定义指标集合，观察 Kafka Broker 的健康状况，并导出到 Prometheus。

在 macOS 上可以用 Homebrew 安装 Kafka：

```shell
brew install kafka
```

启动 Zookeeper：

```shell
zookeeper-server-start /usr/local/etc/kafka/zookeeper.properties
```

### 挂载 OpenTelemetry Java 插桩 agent

在启动 Kafka Broker 之前，通过 `KAFKA_OPTS` 环境变量把 OpenTelemetry Java 插桩 agent 挂载到 Kafka Broker 上。你可以[下载最新版 agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases)。

```shell
export KAFKA_OPTS="-Dapplication.name=my-kafka-app
-Dotel.metrics.exporter=prometheus
-Dotel.exporter.prometheus.port=9464
-Dotel.service.name=my-kafka-broker
-Dotel.jmx.target.system=kafka-broker
-javaagent:/path/to/opentelemetry-javaagent.jar"
```

现在可以启动 Kafka Broker：

```shell
kafka-server-start /usr/local/etc/kafka/server.properties
```

Kafka broker 现在应该已经启动运行。为验证安装，我们可以创建一个 topic，并用 Kafka 控制台 producer 与 consumer 进行测试。创建 Kafka topic：

```shell
kafka-topics --create --bootstrap-server localhost:9092 --replication-factor 1 --partitions 1 --topic my-test-topic
```

启动 Kafka 控制台 producer，向我们创建的 topic 生产消息：

```console
$ kafka-console-producer --broker-list localhost:9092 --topic test
>First message
>Second message
```

再启动 Kafka 控制台 consumer，从头消费该 topic 的消息：

```console
$ kafka-console-consumer --bootstrap-server localhost:9092 --topic test --from-beginning
First message
Second message
```

如果能看到 consumer 收到这两条消息，就说明 Kafka 安装工作正常。

### 将指标导出到 Prometheus

指标可以通过任何受支持的 metric exporter 导出到你选择的后端。完整的 exporter 列表及其配置选项见 [Properties: exporters](https://opentelemetry.io/docs/languages/java/configuration/#properties-exporters)。

例如，你可以用 OTLP exporter 把指标导出到 OTel Collector，做一些处理后再在所选后端消费。为简便起见，本例直接把指标导出到 Prometheus。

我们将以 Prometheus 为数据源，在 Grafana 仪表盘上可视化指标。本演示中用 Docker 部署 Prometheus。创建 `prometheus.yml` 文件，内容为这份最小配置：

```yaml
global:
  scrape_interval: 10s
  evaluation_interval: 10s

scrape_configs:
  - job_name: my-kafka-broker
    scrape_interval: 5s
    static_configs:
      - targets: [host.docker.internal:9464]
```

然后运行下面的命令在 Docker 上部署 Prometheus：

```shell
docker run -d \
    -p 9090:9090 \
    -v path/to/prometheus.yml:/etc/prometheus/prometheus.yml \
    prom/prometheus
```

Prometheus 容器应该已运行。现在可以访问 <http://localhost:9090> 浏览 Prometheus 仪表盘。这里我们在 Prometheus 上查看 `kafka_request_count_total` 指标。

![在 Prometheus 上展示的 Kafka Broker 示例指标](<https://opentelemetry.io/blog/2023/jmx-metric-insight/prometheus.png)

另见 [Prometheus 安装选项](https://prometheus.io/docs/prometheus/latest/installation/)。

下图示意本例的数据流：

```
  Kafka Broker(挂载 OTel Java agent)         Prometheus            Grafana
  ┌────────────────────────────┐  scrape    ┌────────────┐  查询   ┌────────┐
  │ JMX MBeans                 │◀───────────│ /metrics   │◀────────│ 仪表盘 │
  │ → JMX Metric Insight       │  :9464     │ (pull)     │         └────────┘
  │ → Prometheus exporter      │            └────────────┘
  │   暴露 /metrics (port 9464)│
  └────────────────────────────┘
```

### 在 Grafana 仪表盘查看指标

接下来我们在 Grafana 仪表盘中可视化 Prometheus 指标。首先用以下命令拉取 Grafana docker 镜像：

```shell
docker run -d -p 3000:3000 grafana/grafana
```

现在访问 <http://localhost:3000> 进入 Grafana 首页。点击 Add Data Source 并选择 Prometheus，填入 HTTP URL，默认为 <http://localhost:9090>。然后即可新建 Dashboard，在多种可视化（Graph、Singlestat、Gauge、Table、Text 等）中选择，创建新的面板并添加想观察的任何指标。下面是一个包含 6 个面板的示例仪表盘，每个面板观察一项指标，可以实时观察 Kafka Broker 的健康状况。

![展示 6 项 Kafka Broker 指标的 Grafana 仪表盘](<https://opentelemetry.io/blog/2023/jmx-metric-insight/grafana.png)

## OTel 演示应用中的 JMX Metric Insight

你也可以探索官方的 [OpenTelemetry Astronomy Shop 演示应用](https://github.com/open-telemetry/opentelemetry-demo)。其中将 checkout 服务与会计、欺诈检测服务连接起来的 [消息队列服务](https://github.com/open-telemetry/opentelemetry-demo/tree/65489fd5faaff8438832e41fa7b3577f37565022/src/kafka?from_branch=main) 基于 Kafka，并使用 JMX Metric Insight 模块开箱即用地导出 Kafka broker 指标。可参阅 [文档](https://opentelemetry.io/docs/demo/services/kafka/)。

![展示 kafka_request_count 指标的 Prometheus 仪表盘](<https://opentelemetry.io/blog/2023/jmx-metric-insight/kafka-request-count-dashboard.png)

![在 metrics explorer 中查看的 Kafka 指标列表](<https://opentelemetry.io/blog/2023/jmx-metric-insight/metrics-explorer.png)

## 该模块的更多能力

本例我们只观察了 Kafka Broker 预定义集合中的几项指标。Kafka 暴露的指标并非全部都在该集合内，如果你的需求未被预定义集合覆盖，别担心！该模块支持你创建自定义指标定义 yaml 文件，因此可以观察任何作为 MBean 属性暴露的指标。要了解 yaml 文件结构，可以看一段 [kafka-broker.yaml](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/aabd14fb6ea88a7122a5bfc10abbb3051e4abf54/instrumentation/jmx-metrics/javaagent/src/main/resources/jmx/rules/kafka-broker.yaml?from_branch=main) 的片段：

```yaml
---
rules:
  - bean: kafka.server:type=BrokerTopicMetrics,name=MessagesInPerSec
    mapping:
      Count:
        metric: kafka.message.count
        type: counter
        desc: The number of messages received by the broker
        unit: '{messages}'
```

每个文件可包含多条规则。每条规则通过 object name 识别一组一个或多个 MBean。本例中 `kafka.server:type=BrokerTopicMetrics,name=MessagesInPerSec` 标识一个唯一的 MBean。我们关心该 MBean 的 `Count` 属性，在 `mapping` 下指定。产出的指标名为 `kafka.message.count`，instrument 类型为 `counter`，表示该指标是单调递增的和（monotonic sum），单位为 `{messages}`，并附有一段描述。这段 yaml 比较简单，想尝试更多配置选项，可前往 [文档](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/68cf3c4a399e32b3932239e35927cce2c3db3a22/instrumentation/jmx-metrics/javaagent/README.md?from_branch=main) 了解并试用该模块的全部功能。

最后，如果你认为某些指标应被纳入预定义集合，或者对该模块的增强有任何想法，欢迎向 [仓库](https://github.com/open-telemetry/opentelemetry-java-instrumentation) 贡献。

---

## 总结

**关键结论**

- JMX（Java Management Extensions）是一种管理和监控 Java 应用的技术
- 通过 JMX 指标可以获取应用性能和资源使用的详细信息，帮助识别趋势或潜在问题
- 该模块可以原生收集和导出应用服务器通过本地 MBeans 暴露的指标

**行文脉络**

- 观察 Kafka Broker 指标
- OTel 演示应用中的 JMX Metric Insight
- 该模块的更多能力

*（本段由正文结构与核心要点自动整理。）*
