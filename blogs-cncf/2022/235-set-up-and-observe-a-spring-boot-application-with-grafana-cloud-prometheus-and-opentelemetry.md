# 用 Grafana Cloud、Prometheus 与 OpenTelemetry 搭建并观测一个 Spring Boot 应用

> 原文标题：Set up and observe a Spring Boot application with Grafana Cloud, Prometheus, and OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2022/07/21/set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry/
> 发布日期：2022-07-21

---

## 核心要点

- 三条遥测链路共用一个 Grafana Agent：traces 走 OTLP（`http://agent:4317`）、logs 走 Loki 的 push API、metrics 走 Prometheus 的 `remote_write`。
- Java 侧埋点零代码改动：只需 `-javaagent:./opentelemetry-javaagent.jar` 加 `OTEL_TRACES_EXPORTER`、`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`、`OTEL_SERVICE_NAME` 三个环境变量，Agent 就会在入站请求、出站 HTTP、数据库调用等边界自动生成 span。
- 日志与 trace 的关联完全靠 trace ID：把 `%X{trace_id}` 写进 `logging.pattern.file`，同一条日志在 Grafana 里就能一键跳到对应 trace。
- 指标与 trace 的关联靠 exemplar：Prometheus 把 `trace_id` 作为 exemplar 的元数据标签返回，但 Grafana 数据源里的 Label name 必须配成 `trace_id`（默认是 `traceID`），否则跳转链接根本不显示。
- 一个前置条件容易被忽略：Micrometer 当时还不支持 exemplar，所以想演示 exemplar，只能绕开 Spring Boot 集成、直接用 Prometheus 客户端库埋点。

## 导读

这篇文章是一份可跑通的端到端教程：把一个只有两个接口的 Spring Boot 应用，用 OpenTelemetry Java Agent、Prometheus 客户端和 Grafana Agent 分别接入 traces、metrics、logs，再在 Grafana Cloud 里验证三者能互相跳转。作者的落点不是「怎么采数据」，而是「怎么让数据之间能对上」——trace ID 如何写进日志、exemplar 如何把指标点回 trace、以及每个环节哪些配置一旦漏掉关联就静默失效。照着做完，你能得到一套本地 docker-compose 可复现的观测环境，以及一张排查「关联不生效」的检查表。

---

Spring Boot 是非常流行的微服务框架，它为 Java 开发者提供了一个可自动配置、生产级的 Spring 应用起点，从而大幅简化 Web 应用开发。

本文会给出详细步骤，说明如何观测一个 [Spring Boot](https://spring.io/projects/spring-boot) 应用：用 [Prometheus](https://prometheus.io/) 与 [OpenTelemetry](https://opentelemetry.io/) 为它埋点，并在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中采集并关联该应用的日志、指标与 trace。

具体来说，我们会：

1. 用 OpenTelemetry 为一个简单的 Spring Boot 应用 [Hello Observability](https://github.com/adamquan/hello-observability) 埋点，并通过 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 把 traces 送到 Grafana Cloud。
2. 自动记录应用的每个请求，并通过 Grafana Agent 把这些日志送到 Grafana Cloud，然后把日志与应用的 trace、指标关联起来。
3. 用 Prometheus 为应用埋点以采集指标，并借助 Grafana 的 [exemplar](https://grafana.com/docs/grafana/latest/basics/exemplars/?pg=blog&plcmt=body-txt) 把指标与 trace 关联起来。

很让人兴奋！先介绍一下这个简单得出奇的 Spring Boot 应用——Hello Observability。

## Spring Boot 应用简介

Hello Observability 应用极其简单。它主要包含一个 Java 类 `HelloObservabilityBootApp`，其中有可为 HTTP 请求提供服务的两个方法。

克隆[仓库](https://github.com/adamquan/hello-observability)来看代码，然后构建应用与应用容器：

```
git clone https://github.com/adamquan/hello-observability.git
cd hello-observability/hello-observability
./mvnw package
docker build -t hello-observability .
```

之后你可以直接运行应用并在这里访问它：<http://localhost:8080/hello>。确实是个非常简单的应用！

`java -jar target/*.jar`

你也可以用下面的命令在 Docker 容器里运行，并在这里访问应用：<http://localhost:8080/hello>

`docker run -d -p 8080:8080 --name hello-observability hello-observability`

用下面的命令停止该容器：

`docker stop hello-observability`

到目前为止我们还没做任何采集日志、指标与 trace 的埋点。要做到这些，你需要用 docker-compose 启动所有服务——生成和采集日志、指标、trace 所需的配置都已经准备好了。

现在我们在本地用 Docker 跑起整套栈，看看实际效果。整套栈包含：

- Hello Observability 应用
- 一个简单的压测发起器（load runner）
- 用于指标的 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)
- 用于日志的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)
- 用于 trace 的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)
- 用于采集日志、指标与 trace 的 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt)
- [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)

下图是这套栈的采集与写入关系：应用只负责产生数据，Grafana Agent 是唯一出口，三个后端各存一种信号，Grafana 再从三个数据源把画面拼起来。

{{< figure src="/images/posts/cncf/235-set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry/01-pipeline.svg"
    caption="三种信号共用 Grafana Agent：traces 走 OTLP 4317、logs 走 Loki push API、metrics 走 remote_write，随后由 Grafana 统一查询。" >}}

```
cd hello-observability/local
docker-compose up
```

等所有容器起来后，你可以在这里访问应用：<http://localhost:8080/hello>，在这里访问 Grafana：<http://localhost:3000>。一个名为 **Hello Observability** 的仪表盘也已经预加载好了。

希望这让你有点兴奋了！在深入埋点细节之前，我们先快速介绍一下 Grafana Cloud 与 Grafana Agent。

## 如何配置 Grafana Cloud

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是一个全托管的可组合可观测性平台，把指标、trace 与日志和 Grafana 集成在一起。借助 Grafana Cloud，你可以用上最好的开源可观测性软件，包括 Prometheus、Grafana Loki 和 Grafana Tempo，而不必承担安装、维护和扩展这套观测栈的负担。这让你可以专注于数据以及数据呈现出的业务洞察，而不是存储和提供数据的底层设施。

Grafana Cloud 的[免费套餐](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)让所有人都能用上。除了免费之外，该套餐还提供 [Grafana OnCall](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=blog&plcmt=body-txt)、[Synthetic monitoring](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?pg=blog&plcmt=body-txt) 和 [Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 等高级能力。[创建一个免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)就可以跟着做了！

要把日志、指标与 trace 送到 Grafana Cloud，我们需要先取得 Loki、Prometheus 与 Tempo 的连接信息，才能相应配置 Agent。这就是接下来要做的事。

### 连接 Grafana Cloud Traces

Grafana Cloud Traces 是基于 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 的全托管、高可扩展、高性价比的分布式追踪系统，我们的 trace 会送到这里。

Tempo 的连接信息包括 endpoint URL 与用户凭证。打开 [grafana.com](https://grafana.com/) 并登录，注意从账号下拉框中选择正确的账号。我的账号名是 **aquan**。点击 **My Account**，然后在 **Tempo** 区域点击 **Send Traces**。

你应当看到类似下图的界面，其中包含 endpoint 与用户凭证信息。你可以点击 **Generate now** 链接生成新的 API Key，或导航到 **Security → API Keys** 区域。

两种方式都会进入类似下面的 API Key 创建界面。（不用担心我暴露自己的 API Key，它已经被删除了。）

在本例中，我的 Grafana Cloud 账号的 Tempo 信息如下：

- Endpoint: `https://tempo-us-central1.grafana.net:443`
- User: `160639`
- API Key: `REDACTED-API-KEY（原文公开的示例密钥，已省略）`

### 连接 Grafana Cloud Logs

Grafana Cloud Logs 是 Grafana 基于 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的全托管日志方案。Loki 是一个受 Prometheus 启发、可水平扩展、高可用、多租户的日志聚合方案。它的设计目标是高性价比、易运维：它不为日志内容建索引，只为每个日志流建立一组标签索引。

与获取 Tempo 连接信息类似，我们可以在账号页面的 **Loki** 区域获取 Loki 的连接信息：

- Endpoint: `https://logs-prod3.grafana.net/loki/api/v1/push`
- User: `164126`
- API Key: `REDACTED（原文公开示例值，已省略）`

### 连接 Grafana Cloud Metrics

最后是 Grafana Cloud Metrics，我们可以在账号页面的 **Prometheus** 区域取得全部连接信息：

- Endpoint: `https://prometheus-prod-10-prod-us-central-0.grafana.net/api/prom/push`
- User: `330312`
- API Key: `REDACTED（原文公开示例值，已省略）`

> 💡 **译注**：原文在这里原样贴了三个 API Key，作者特别注明「它已经被删除了」。这篇译文保留原文以便对照，但这些 Key 均已失效；如果你照做，请用自己账号生成的新 Key，并且只通过环境变量或 Secret 注入，不要像文中这样写进 `agent.yaml` 提交到仓库。

连接信息收齐之后，我们就可以配置 Grafana Agent，让它把日志、指标与 trace 送到 Grafana Cloud。

## 如何配置 Grafana Agent

[Grafana Agent](https://grafana.com/docs/agent/latest/) 是一个采集指标、日志与 trace 的一体化 agent。它内置了常见集成，开箱即可监控，因此不必再装第二套软件。Grafana Agent 让遥测数据的发送变得简单，是把指标、日志与 trace 送往 Grafana 那套「有主见」的观测栈时的首选采集器——无论是在本地还是在 Grafana Cloud 中。

Agent 的全部配置都在 `agent.yaml` 文件里。我们来看看 agent 究竟是怎么配置的。

### 配置 traces

在追踪语境下，Grafana Agent 通常被当作用于 trace 的管道，把 trace 从应用卸载下来并转发到存储后端。Grafana Agent 支持以多种格式接收 trace：OpenTelemetry（OTLP）、Jaeger、Zipkin 和 OpenCensus。

下面是 Grafana Agent 配置文件中 `traces` 一节。除了 Grafana Cloud Tempo 的 URL 与认证信息，我们基本上是在说：agent 期望通过 HTTP 协议接收 OTLP 格式的 trace。你也可以把它配成使用 Jaeger 格式，但我们推荐 OTLP。

```yaml
traces:
  configs:
  - name: default
    remote_write:
      - endpoint: tempo-us-central1.grafana.net:443
        basic_auth:
          username: 160639
          password: <API_KEY>
    receivers:
      otlp:
        protocols:
          http:
```

### 配置 logs

下面是 `agent.yaml` 中的 clients 一节，其中包含我们之前收集到的全部连接信息。

```yaml
clients:
  - url: https://logs-prod3.grafana.net/loki/api/v1/push
    basic_auth:
      username: 164126
      password: <API_KEY>
```

### 配置 metrics

在 metrics 一节中，`remote_write` 包含全部连接信息。`scrape_configs` 一节定义抓取任务，稍后再讨论。

```yaml
   remote_write:
    - basic_auth:
        username: 330312
        password: <API_KEY>
      url: https://prometheus-prod-10-prod-us-central-0.grafana.net/api/prom/push
```

接下来看看埋点是怎么做的，以及日志、指标与 trace 是如何被采集的。我们从 OpenTelemetry 的 trace 开始。

## 如何用 OpenTelemetry 为 Spring Boot 埋点

开源可观测性框架 [OpenTelemetry](https://opentelemetry.io/) 正在快速普及。OpenTelemetry 是 OpenTracing 与 OpenCensus 合并的产物。截至本文写作时，trace 是 OpenTelemetry 最成熟的组件，logs 仍处于实验阶段。本文只关注 OpenTelemetry 的追踪部分。

OpenTelemetry 是一组 API、SDK 与工具的集合，可用于埋点、生成、采集和导出遥测数据，进而帮你分析软件的性能与行为。OpenTelemetry 与厂商无关、与平台无关，这也是它迅速流行起来的原因之一。

一般而言，埋点可以发生在三个不同的位置：你的应用代码；应用依赖的库与框架；以及 Kubernetes、Envoy、Istio 这类底层平台。OpenTelemetry 的好处在于，许多流行的库与框架（如 Spring、Express 等）里已经完成了埋点。

值得一提的是 OpenTelemetry 的[自动埋点](https://opentelemetry.io/docs/concepts/components/#automatic-instrumentation)能力。自动埋点让开发者不必改动任何代码就能采集遥测数据。我们将利用 Java Agent 的自动埋点能力为 Hello Observability 应用埋点，无需任何代码改动。

### 用 Java Agent 做自动埋点

OpenTelemetry [Java Agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation) 可以挂载到任何 Java 8+ 应用上做自动埋点。它通过动态注入字节码，从众多流行库与框架中捕获遥测数据。挂载之后，它会在应用与服务的边界处（入站请求、出站 HTTP 调用、数据库调用等）自动捕获遥测数据。如果你想以其他自定义方式为应用代码或服务埋点，就需要使用手动埋点。

有了 Java Agent 出色的自动埋点能力，为我们的 Spring Boot 应用埋点非常直接：只要在运行应用时带上 `-javaagent:./opentelemetry-javaagent.jar` 参数即可。`cloud/docker-compose.yaml` 文件中的 hello-observability 应用服务如下：

```yaml
  hello-observability:
    image: hello-observability
    volumes:
      - ./logs/hello-observability.log:/tmp/hello-observability.log
      - ./logs/access_log.log:/tmp/access_log.log
    environment:
      JAVA_TOOL_OPTIONS: -javaagent:./opentelemetry-javaagent.jar
      OTEL_EXPORTER_OTLP_TRACES_ENDPOINT: http://agent:4317
      OTEL_SERVICE_NAME: hello-observability
      OTEL_TRACES_EXPORTER: otlp
    ports:
      - "8080:8080"
```

注意我们通过 `-javaagent` 参数传入 Java Agent 的 jar 文件，把它作为 docker 容器的环境变量。截至本文写作时，仓库里已经包含了一个最新的 agent。如果需要，你也可以下载 agent 的[最新版本](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/download/v1.11.1/opentelemetry-javaagent.jar)，并复制到 `hello-observability` 目录下。

另外三个环境变量用于告诉 agent 把 trace 送到哪里、以何种方式发送。关于可用于配置 agent 的系统属性与环境变量，详见 OpenTelemetry Java Agent 的[配置文档](https://github.com/open-telemetry/opentelemetry-java/blob/main/sdk-extensions/autoconfigure/README.md)。

- **`OTEL_TRACES_EXPORTER`**：用于追踪的 exporter。我们把它设为 `otlp`，即使用 OpenTelemetry exporter。
- **`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`**：要连接的 OTLP traces endpoint。由于我们是通过 Grafana Agent 把 trace 送到 Grafana Cloud，这里要设为 agent 的地址。注意端口号是 `4317`。
- **`OTEL_SERVICE_NAME`**：用于标识应用的 service name。我们直接设为应用名 `hello-observability`。

应用运行期间，登录你的 Grafana Cloud 账号。在 **Explore** 中选择 Tempo 数据源。在我的例子里它叫 **grafanacloud-aquan-traces**。点击 **Search** 按钮，在 **Service Name** 里选择 **hello-observability**，就能看到 trace。还记得我们把 `OTEL_SERVICE_NAME` 设成了 `hello-observability` 吗？

点击其中一条 trace，可以看到它的瀑布图。等日志与指标也送到 Grafana Cloud 之后，你就能把日志、指标与 trace 关联起来看！这就是统一可观测性平台的力量！

如果你全部在本地运行，还能看到额外附赠的 **Node Graph**，截至本文写作时它仍处于 beta 阶段。

上面那条 trace 的 node graph 看起来是这样的：

### 采集日志并与 trace 关联

trace 已经有数据进来了，接下来采集应用日志，看看如何把日志与 trace 关联起来。

Spring Boot 内置支持自动记录请求日志。`CommonsRequestLoggingFilter` 类可用于记录入站请求，你只需要添加一个 bean 定义来配置它。在源码目录下有个名为 `RequestLoggingFilterConfig.java` 的文件，内容如下：

```java
@Configuration
public class RequestLoggingFilterConfig {
	@Bean
	public CommonsRequestLoggingFilter logFilter() {
		CommonsRequestLoggingFilter filter = new CommonsRequestLoggingFilter();
		filter.setIncludeQueryString(true);
		filter.setIncludeHeaders(true);
		filter.setIncludeClientInfo(true);
		return filter;
	}
}
```

这个日志过滤器还要求把日志级别设为 `DEBUG`。`application.properties` 文件如下：

```properties
logging.file.name=/tmp/hello-observability.log
logging.level.org.springframework=INFO
logging.level.org.springframework.web.filter.CommonsRequestLoggingFilter=DEBUG
logging.pattern.file=%d{yyyy-MM-dd HH:mm:ss} - %msg traceID=%X{trace_id} %n
```

我们在告诉 Spring Boot 把日志写入 `/tmp/hello-observability.log`，并包含日期时间、日志消息以及 trace ID。其中特别值得注意的是 `trace_id`：它让我们能把日志与之前采集的 trace 自动关联起来，后面你就会看到。

如果你查看 `hello-observability.log`，应当会看到下面这样的日志行。注意到 trace ID 了吗？

```
2022-03-11 18:15:56 - After request [GET /hello, client=192.168.80.2, headers=[host:"hello-observability:8080", user-agent:"curl/7.81.0-DEV", accept:"*/*"]] traceID=f179e69bd5f342233b9bc66728901f7f
```

用 Grafana Agent 把日志送到 Grafana Cloud 非常简单，细节请参考文档[用 Grafana Agent 采集日志](https://grafana.com/docs/grafana-cloud/logs/collect-logs-with-agent/?pg=blog&plcmt=body-txt)。下面是 `agent.yaml` 里用于日志的 `scrape_configs` 一节：

```yaml
    scrape_configs:
      - job_name: hello-observability
        static_configs:
          - targets: [localhost]
            labels:
              job: hello-observability
              __path__: /tmp/hello-observability.log
      - job_name: tomcat-access
        static_configs:
          - targets: [localhost]
            labels:
              job: tomcat-access
              __path__: /tmp/access_log.log
```

可以看到，Agent 正在从 `hello-observability.log` 文件读取日志。我们还启用了对应用 Tomcat 访问日志的采集，以便基于它做一些有意思的可视化。`application.properties` 中配置 Tomcat 访问日志的部分如下——我们基本上是把访问日志写到 `/tmp/access_log.log`，Grafana Agent 也正是从那里读取的。应用容器与 agent 容器通过 docker volume 挂载看到的是同一个文件。

```properties
server.tomcat.accesslog.enabled=true
server.tomcat.accesslog.rotate=false
server.tomcat.accesslog.suffix=.log
server.tomcat.accesslog.prefix=access_log
server.tomcat.accesslog.directory=/tmp
server.tomcat.accesslog.pattern=common
```

进入 Grafana Cloud，打开 **Explore**，选择 Loki 数据源。在我的例子里它叫 `grafanacloud-aquan-logs`。用 **Log browser** 选择 `hello-observability` 这个 job，然后点击 **Show logs**。

你应当看到一些日志行。展开其中一行，点击 `grafanacloud-quan-traces`，就会看到类似下面的内容。日志与 trace 之间这种神奇的关联全靠 trace ID 自动完成！

现在我们把指标也加进来，让可观测性故事完整起来。

### 用 Prometheus 为 Spring Boot 埋点

Grafana Cloud 提供了 Spring Boot 集成，可以把 Spring Boot 应用的指标送到 Grafana Cloud，并附带开箱即用的可视化仪表盘。

Spring Boot 通过 [Micrometer](https://micrometer.io/) 内置支持指标采集。不过截至本文写作时，Micrometer 还不支持 [exemplar](https://grafana.com/docs/grafana/latest/basics/exemplars/?pg=blog&plcmt=body-txt)。既然我们想展示 Grafana 的 exemplar 能力，就改用 Prometheus 直接为应用埋点来采集性能指标，而不使用 Spring Boot 集成。（Grafana Labs 产品经理 Jen Villa 有一篇关于 exemplar 的[好文章](https://grafana.com/blog/2022/02/23/introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics/?pg=blog&plcmt=body-txt)。）

看一下 `HelloObservabilityBootApp` 这个 Java 类。我们分别为这个简单应用埋了一个 [Counter](https://prometheus.io/docs/concepts/metric_types/#counter)、一个 [Gauge](https://prometheus.io/docs/concepts/metric_types/#gauge)、一个 [Histogram](https://prometheus.io/docs/concepts/metric_types/#histogram) 和一个 [Summary](https://prometheus.io/docs/concepts/metric_types/#summary)，纯粹是为了演示。

确认应用正在运行。进入 Grafana Cloud 的 Hello Observability 仪表盘。**Requests per Minute** 可视化展示了带 exemplar 的 Prometheus 指标，那些绿点就是 exemplar。

把鼠标悬停在其中一个绿点上，会弹出一个面板，里面有一个 `trace_id` 标签，并提供直接跳转到该 trace 的链接。这就是 exemplar 的力量！

如果你好奇 Prometheus 采集到的带 exemplar 的指标长什么样，向 http://localhost:9090/api/v1/query_exemplars?query={job="hello-observability"} 发一个请求看看。结果大致如下，exemplar 以 `span_id` 和 `trace_id` 作为元数据标签。

`{"labels":{"span_id":"405e4b409d62cd38","trace_id":"7893cdf3ce9d2401ffcee7d7f0db569d"},"value":"1.090101375","timestamp":1647142355.737}`

要让 exemplar 弹窗里出现指向 Tempo 的链接，你必须在 Prometheus 数据源配置里把 Label name 设为 `trace_id`——默认值是 `traceID`。否则你不会看到那个链接。云账号里预配置的 Prometheus 数据源无法编辑，你必须用相同的连接信息再创建一个 Prometheus 数据源，然后加上 exemplar 配置。

另外，由于 exemplar 仍属新特性，你还得为自己的 Grafana Cloud 账号申请启用它。如果你在本地运行 Grafana，最新版本已经支持 exemplar。

## 在 Grafana 中关联日志、指标与 trace

可观测性并不只是把日志、指标与 trace 这些遥测数据采集齐全。更重要的是关联这些遥测数据，并从中得出可执行的洞察。

你当然可以通过把它们画在同一个仪表盘上来做可视化的连接与关联。从导出的 `cloud/dashboards/hello-observability.json` 文件导入 Hello Observability 仪表盘，并选择对应的 Loki 与 Prometheus 数据源，你会看到同一个 **Hello Observability** 仪表盘把日志、指标与 trace 连在了一起。

除了仪表盘，Grafana 还让你可以用许多不同方式连接与关联日志、指标和 trace：

1. **用分屏从指标找到相关日志。** Loki 的日志使用与 Prometheus 指标相同的 Service Discovery 机制、以系统化的方式打标签。这让你能为任何指标可视化找到对应日志，在同一个 UI 里点几下就能更快排障。例如，从 **Requests per Minute** 面板点击 **Explore**，再点 **Split**，选择 **Loki** 数据源，你就会看到同一时间范围内与该指标相关的日志。日志为我们正在观察和排查的指标提供了精确的上下文。

2. **用 Loki 从日志中提取指标。** Loki 使用 LogQL——一种受 Prometheus 启发的查询语言——从日志中提取指标。从日志中提取指标、并用时间序列可视化展示日志消息，可以快速、轻松地深入了解应用行为。举例来说，**HTTP status codes** 随时间变化的面板就是基于 Tomcat 访问日志创建的指标可视化，查询如下：

```logql
sum by (status) (count_over_time({job="tomcat-access"} | pattern `<*> - - <*> "<_>"` != "/metrics" [1m]))
```

3. **用日志按 trace ID 找到 trace。** 如你所见，沿着 trace ID 链接就能轻松从日志转到 trace。借助日志，你可以按路径、状态码、延迟、用户、IP 以及其他任何能加到同一行日志上的字段来搜索 trace ID。例如，你可以很轻松地把日志过滤到只剩失败的 trace、超时 SLA 的 trace 等等。这让问题真正发生时的排查容易得多。

4. **找到一个 span 对应的全部日志。** span 中含有指向相关日志的链接，点一下就能看与 span 关联的日志。

5. **用 exemplar 从指标找到 trace。** 当 trace、日志与指标都带上一致的元数据时，你就能建立以前不可能建立的关联。正如你在 **Latency** 面板中看到的，当 OpenTelemetry 同时用于追踪时，Prometheus 指标会被打上 trace ID。当你从 exemplar 跳到 trace 时，就能直接跳到那个出问题的服务的日志！

这五条路径的本质是同一条链上的不同入口，如下图所示：任何一个信号都能带着 ID 走到其他两个信号。

{{< figure src="/images/posts/cncf/235-set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry/02-correlate.svg"
    caption="关联链路：指标样本上的 exemplar 带着 trace_id 指向 trace，trace 的 span 再指向同一 trace ID 的日志行，所以从任一入口都能横向跳转。" >}}

## 结论

哇，内容真不少！

但希望你已经看到，为 Spring Boot 应用的日志、指标与 trace 埋点有多容易，以及 Grafana 那套基于 Prometheus、Grafana Loki 与 Grafana Tempo 的「有主见」的观测栈，如何帮你在 Grafana Cloud 中把遥测数据连贯地连接与关联起来。去给你的应用埋点，享受做仪表盘的乐趣吧！

*Grafana Cloud 是上手指标、日志、trace 与仪表盘最省事的方式。我们提供慷慨的永久免费额度和适配各种用例的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **关联的物理载体只有两个：trace ID 和 exemplar。** 日志靠 `%X{trace_id}` 写进文本，指标靠 exemplar 把 `trace_id`/`span_id` 挂在样本上；两条路径都不需要额外组件，但都要求上游真的把 ID 传下来。
- **先确认 agent 是唯一出口，再排查应用侧。** 三条链路都指向同一个 Grafana Agent（`agent:4317` 收 OTLP、Loki push、Prometheus remote_write），如果 trace 有、日志没有，问题通常落在 `scrape_configs` 的 `__path__` 或 volume 挂载，而不是 Java 代码。
- **`trace_id` 与 `traceID` 的大小写差异是这套方案最隐蔽的坑。** Grafana 的 Prometheus 数据源默认按 `traceID` 找 exemplar 标签，而 OpenTelemetry 写进去的是 `trace_id`；不改配置的表现是「绿点有、链接没有」，很容易被误判成 exemplar 没生效。
- **Spring Boot 集成与 Prometheus 直接埋点不能混着用。** 前者靠 Micrometer，当时不支持 exemplar；要 exemplar 就必须自己引 Prometheus 客户端。选型时先确认你真正需要哪种能力，再决定用哪条接入路径。
- **本地 docker-compose 栈与 Grafana Cloud 的行为并不完全一致。** 本地最新版 Grafana 直接支持 exemplar，Cloud 账号还需要单独申请开通——照抄教程前先对齐版本与开关状态。
