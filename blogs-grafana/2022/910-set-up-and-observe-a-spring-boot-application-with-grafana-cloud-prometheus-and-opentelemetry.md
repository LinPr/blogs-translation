# 用 Grafana Cloud、Prometheus 和 OpenTelemetry 搭建并观测一个 Spring Boot 应用

> 原文标题：Set up and observe a Spring Boot application with Grafana Cloud, Prometheus, and OpenTelemetry
> 原文链接：https://grafana.com/blog/set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry/
> 发布日期：2022-04-27

---

## 核心要点

- 用 OpenTelemetry **Java Agent** 给 Spring Boot 做自动插桩，只需一个 `-javaagent` 参数、无需改代码，就能把 traces 通过 OTLP（端口 `4317`）发给 Grafana Agent，再进 Grafana Cloud Traces。
- 日志与 traces 的关联不靠猜测，而靠日志格式里的 `traceID=%X{trace_id}`：同一个 trace ID 同时出现在日志行和 span 上，Grafana 就能从日志一键跳到 trace。
- 指标侧没有用 Spring Boot 集成或 Micrometer，而是直接用 Prometheus client 插桩，原因是当时 **Micrometer 还不支持 exemplar**，而本文要演示的正是 exemplar。
- exemplar 弹窗里的跳转链接有个前提：Prometheus 数据源的 Label name 必须配成 `trace_id`（默认是 `traceID`），否则看不到链接；且 Grafana Cloud 账号需要单独申请开通 exemplar。
- 关联的五种方式分别是：split 分屏看日志、LogQL 从日志抽指标、按 trace ID 从日志找 trace、从 span 找日志、用 exemplar 从指标跳到 trace。
- 整套演示可以在本地用 `docker-compose` 起全栈（应用 + 压测 + Prometheus + Loki + Tempo + Agent + Grafana），也可以把数据发到 Grafana Cloud。

## 导读

这篇文章是一份完整的动手教程：从零给一个极简的 Spring Boot 应用（Hello Observability）加上 logs、metrics、traces 三种信号，再把这三种信号送进 Grafana Cloud，最后演示它们在 Grafana 里如何互相跳转。它真正想回答的问题是——「关联」到底靠什么实现？答案是两个 ID：日志里的 `trace_id`，和指标样本上的 exemplar。跟着做一遍，你能同时得到一套可运行的环境和一套可复用的插桩思路，而不只是几个界面截图。

---

Spring Boot 是一个非常流行的微服务框架，它为 Java 开发者提供了一个可以从自动配置、生产级 Spring 应用起步的平台，从而大幅简化 Web 应用开发。

在这篇博客里，我们将逐步演示如何观测一个 [Spring Boot](https://spring.io/projects/spring-boot) 应用：用 [Prometheus](https://prometheus.io/) 和 [OpenTelementry](https://opentelemetry.io/) 给它做插桩，并在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中采集与关联该应用的日志、指标和 traces。

具体来说，我们会：

1. 用 OpenTelemetry 给一个简单的 Spring Boot 应用 [Hello Observability](https://github.com/adamquan/hello-observability) 做插桩，并用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 把 traces 发送到 Grafana Cloud。
2. 自动记录应用的每一个请求，并用 Grafana Agent 把这些日志发送到 Grafana Cloud。然后把日志与应用的 traces、metrics 关联起来。
3. 用 Prometheus 给应用做插桩以采集指标，并利用 Grafana 的 [exemplar](https://grafana.com/docs/grafana/latest/basics/exemplars/?pg=blog&plcmt=body-txt) 把指标与 traces 关联起来。

非常令人兴奋！先让我介绍一下这个极其简单的 Spring Boot 应用：Hello Observability。

## Hello Observability 应用简介

Hello Observability 应用非常简单。它主要包含一个 Java 类 `HelloObservabilityBootApp`，其中有 2 个可以处理 HTTP 请求的方法。

![Hello ObservabilityBootApp 类里的两个 HTTP 请求处理方法](https://a-us.storyblok.com/f/1022730/8836a96db8/spring-boot-grafana-cloud-diagram-http-requests.png)

克隆[仓库](https://github.com/adamquan/hello-observability)查看代码，然后构建应用与应用容器：

```
git clone https://github.com/adamquan/hello-observability.git
cd hello-observability/hello-observability
./mvnw package
docker build -t hello-observability .
```

接下来你可以直接运行应用，并在这里访问它：<http://localhost:8080/hello>。确实是个非常简单的应用！

`java -jar target/*.jar`

![应用启动后的 /hello 响应](https://a-us.storyblok.com/f/1022730/01e80d8272/spring-boot-grafana-cloud-hello-observability.png)

你也可以用下面的命令在 Docker 容器里运行它，然后在这里访问应用：<http://localhost:8080/hello>

`docker run -d -p 8080:8080 --name hello-observability hello-observability`

用下面的命令停止这个 Docker 容器：

`docker stop hello-observability`

到目前为止我们还没做任何插桩，所以没有采集日志、指标和 traces。要做到这一点，你需要用 docker-compose 启动所有服务。生成与采集日志、指标、traces 所需的所有配置都已经写好了。

现在让我们在本地 Docker 里跑起整套栈，看看实际效果。整套栈包含：

- Hello Observability 应用
- 一个简单的压测工具（load runner）
- 用于指标的 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)
- 用于日志的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)
- 用于 traces 的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)
- 用于采集日志、指标和 traces 的 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt)
- [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)

```
  cd hello-observability/local
  docker-compose up
```

所有容器起来之后，你可以在 <http://localhost:8080/hello> 访问应用，在 <http://localhost:3000> 访问 Grafana。此外还会预加载一个名为 **Hello Observability** 的 dashboard。

![预加载的 Hello Observability dashboard](https://a-us.storyblok.com/f/1022730/fed8fe984b/spring-boot-grafana-cloud-dashboard-hello-observability-app.png)

希望这已经让你兴奋起来了！在深入插桩细节之前，我们先快速介绍一下 Grafana Cloud 和 Grafana Agent。

## 如何配置 Grafana Cloud

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是一个全托管的可组合可观测性平台，把指标、traces 和日志与 Grafana 集成在一起。有了 Grafana Cloud，你可以用上最好的开源可观测性软件，包括 Prometheus、Grafana Loki 和 Grafana Tempo，而不用承担安装、维护和扩展可观测性栈的负担。这让你可以专注于数据以及数据揭示的业务洞察，而不是存储和提供数据的这套基础设施。

![Grafana Cloud 把 Prometheus、Loki、Tempo 等开源组件以托管服务的形式提供](https://a-us.storyblok.com/f/1022730/afd9083b3c/spring-boot-grafana-cloud-diagram-grafana-stack.png)

Grafana Cloud 的[免费套餐](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)让所有人都能用上它。除了免费之外，该套餐还让你可以使用 [Grafana OnCall](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=blog&plcmt=body-txt)、[Synthetic monitoring](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?pg=blog&plcmt=body-txt)和 [Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)等进阶能力。[创建一个免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一起动手吧！

要把日志、指标和 traces 发送到 Grafana Cloud，我们需要先取得 Loki、Prometheus 和 Tempo 的连接信息，这样才能相应地配置 Agent。这就是接下来要做的事。

### 连接 Grafana Cloud Traces

Grafana Cloud Traces 是基于 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 的全托管、高可扩展、高性价比的分布式追踪系统。我们的 traces 就会送到这里。

Tempo 的连接信息包括 endpoint URL 和用户凭证。打开 [grafana.com](https://grafana.com/?pg=set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry&plcmt=in-text) 并登录。请确保在账号下拉菜单里选对了账号，我的账号名是 **aquan**。点击 **My Account**，然后在 **Tempo** 区域点击 **Send Traces**。

![在 Grafana Cloud 账号页面的 Tempo 区域点击 Send Traces](https://a-us.storyblok.com/f/1022730/2ada2369ca/spring-boot-grafana-cloud-ui-configure-tempo.png)

你应该会看到类似下面截图的内容，包含 endpoint 与用户凭证信息。你可以点击 **Generate now** 链接生成一个新的 API Key，或者进入 **Security → API Keys** 区域。

![Tempo 的 endpoint 与用户凭证信息](https://a-us.storyblok.com/f/1022730/eb9975a5fa/spring-boot-grafana-cloud-configure-tempo.png)

两种方式都会进入类似下面的 API Key 创建页面。（不用担心我泄露 API Key，它已经被删掉了。）

![创建 API Key 的页面](https://a-us.storyblok.com/f/1022730/05174efaf3/spring-boot-grafana-cloud-create-api-key.png)

![API Key 创建成功后的页面](https://a-us.storyblok.com/f/1022730/3e5575de55/spring-boot-grafana-cloud-api-created-token.png)

就本例而言，我的 Grafana Cloud 账号的 Tempo 信息如下：

- Endpoint：`https://tempo-us-central1.grafana.net:443`
- User：`160639`
- API Key：`REDACTED-API-KEY（原文公开的示例密钥，已省略）`

### 连接 Grafana Cloud Logs

Grafana Cloud Logs 是 Grafana 基于 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的全托管日志方案。Loki 是一个受 Prometheus 启发的、可水平扩展、高可用的多租户日志聚合方案。它的设计目标是高性价比与易运维：它不索引日志的内容，而是为每条日志流索引一组标签。

和你获取 Tempo 连接信息时类似，我们可以在账号页面的 **Loki** 区域拿到 Loki 的连接信息：

- Endpoint：`https://logs-prod3.grafana.net/loki/api/v1/push`
- User：`164126`
- API Key：`REDACTED（原文公开示例值，已省略）`

### 连接 Grafana Cloud Metrics

最后是 Grafana Cloud Metrics，我们可以在账号页面的 **Prometheus** 区域拿到全部连接信息：

- Endpoint：`https://prometheus-prod-10-prod-us-central-0.grafana.net/api/prom/push`
- User：`330312`
- API Key：`REDACTED（原文公开示例值，已省略）`

把所有连接信息收集齐之后，我们就可以配置 Grafana Agent，让它把日志、指标和 traces 发送到 Grafana Cloud。

## 如何配置 Grafana Agent

[Grafana Agent](https://grafana.com/docs/tempo/latest/configuration/grafana-agent/?pg=blog&plcmt=body-txt) 是一个用于采集指标、日志和 traces 的一体化 Agent。它内置了常用集成，因此你不需要安装不止一个软件就完成监控。Grafana Agent 让发送遥测数据变得简单，是把指标、日志和 trace 数据发送到 Grafana 这套有明确取向的可观测性栈（无论自建还是在 Grafana Cloud 上）的首选采集器。

![Grafana Agent 是采集 metrics、logs、traces 的一体化 Agent](https://a-us.storyblok.com/f/1022730/14260a3490/spring-boot-grafana-cloud-diagram-grafana-agent.png)

Agent 的全部配置都在 `agent.yaml` 文件里。我们来看看 Agent 到底是怎么配置的。

下图给出三条管道与后端的对应关系：

![同一个 Grafana Agent 进程并行跑三条管道：traces 用 OTLP receiver 接应用推送后 remote_write 到 Tempo，logs 用 log collector tail 文件后推到 Loki，metrics 先由 Agent 自己 scrape 再 remote_write 到 Prometheus。三条管道在配置里分别由 traces、logs、metrics 三节定义。](/images/posts/grafana/910-set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry/01-telemetry-fanout.svg)

### 配置 traces

在追踪的语境下，Grafana Agent 常被当作一条追踪管道使用：把 traces 从应用卸载下来，转发到存储后端。Grafana Agent 支持以多种格式接收 traces：OpenTelemetry（OTLP）、Jaeger、Zipkin 和 OpenCensus。

![Grafana Agent 作为追踪管道，接收多种格式的 traces](https://a-us.storyblok.com/f/1022730/7da71fe2f0/spring-boot-grafana-cloud-diagram-grafana-agent-ingest-traces.png)

下面是 Grafana Agent 配置文件里的 `traces` 段。除了 Grafana Cloud Tempo 的 URL 和认证信息之外，我们基本上就是在说：Agent 期望通过 HTTP 协议接收 OTLP 格式的 traces。如果你愿意，也可以把它配置成使用 Jaeger 格式，但我们推荐 OTLP 格式。

```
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

### 配置日志

下面是 `agent.yaml` 文件里的 clients 段，其中包含我们之前收集的全部连接信息。

```
clients:
  - url: https://logs-prod3.grafana.net/loki/api/v1/push
    basic_auth:
      username: 164126
      password: <API_KEY>
```

### 配置指标

在 metrics 段里，`remote_write` 包含全部连接信息。`scrape_configs` 段定义抓取任务，我们稍后讨论。

```
   remote_write:
    - basic_auth:
        username: 330312
        password: <API_KEY>
      url: https://prometheus-prod-10-prod-us-central-0.grafana.net/api/prom/push
```

我们继续往下看插桩是怎么做的，以及日志、指标和 traces 是如何采集的。先从 OpenTelemetry traces 开始。

## 如何用 OpenTelemetry 给 Spring Boot 做插桩

开源可观测性框架 [OpenTelemetry](https://opentelemetry.io/) 正快速流行起来。OpenTelemetry 是 OpenTracing 与 OpenCensus 合并的产物。截至本文写作时，traces 是 OpenTelemetry 最成熟的组件，日志仍处于实验阶段。本文只聚焦 OpenTelemetry 的追踪部分。

OpenTelemetry 是一组 API、SDK 和工具的集合，你可以用它们给软件做插桩、生成、采集并导出遥测数据，进而帮助分析软件的性能与行为。OpenTelemetry 既不绑定厂商也不绑定平台，这也是它快速流行起来的原因之一。

![OpenTelemetry 的分层：API、SDK、导出器与后端](https://a-us.storyblok.com/f/1022730/f2b21848ae/spring-boot-grafana-cloud-diagram-opentelemetry-architecture.png)

总体而言，插桩可以发生在三个不同的位置：你的应用代码里；应用所依赖的库和框架里；以及底层平台，例如 Kubernetes、Envoy 或 Istio。OpenTelemetry 的好处在于，许多流行的库和框架（例如 Spring、Express 等）里已经做好了插桩。

值得一提的是 OpenTelemetry 的[自动插桩](https://opentelemetry.io/docs/concepts/components/#automatic-instrumentation)能力。自动插桩让开发者无需改动任何代码就能采集遥测数据。我们将利用 Java Agent 的自动插桩能力来给 Hello Observability 应用做插桩，不需要改一行代码。

### 用 Java Agent 做自动插桩

OpenTelemetry 的 [Java Agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation) 可以挂载到任何 Java 8+ 应用上做自动插桩。它动态注入字节码，从许多流行的库和框架里采集遥测数据。一旦挂载，它就会自动在应用与服务的边界处采集遥测数据，例如入站请求、出站 HTTP 调用、数据库调用等。如果你想用其他自定义方式给应用代码或服务做插桩，就需要手动插桩。

借助 Java Agent 出色的自动插桩能力，给我们的 Spring Boot 应用做插桩非常直接。我们只需要在运行应用时带上 `-javaagent:./opentelemetry-javaagent.jar` 参数。`cloud/docker-compose.yaml` 文件里的 hello-observability 服务长这样：

```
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

注意，我们把 Java Agent 的 jar 文件通过 `-javaagent` 参数、以环境变量的形式传给了 Docker 容器。截至本文写作时，仓库里已经包含了一个最新的 agent。如果你想，也可以下载 [agent 的最新版本](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/download/v1.11.1/opentelemetry-javaagent.jar)，并把它拷贝到 `hello-observability` 目录。

另外三个环境变量用来告诉 agent 往哪里发、怎么发 traces。关于可用于配置 agent 的系统属性和环境变量的细节，请参阅 OpenTelemetry Java Agent 的[配置说明](https://github.com/open-telemetry/opentelemetry-java/blob/main/sdk-extensions/autoconfigure/README.md)。

- **OTEL\_TRACES\_EXPORTER：** 用于追踪的导出器。我们把它设为 `otlp`，也就是使用 OpenTelemetry 导出器。
- **OTEL\_EXPORTER\_OTLP\_TRACES\_ENDPOINT：** 要连接的 OTLP traces endpoint。由于我们是通过 Grafana Agent 把 traces 发送到 Grafana Cloud，这里需要填 agent 的 URL。注意端口号是 `4317`。
- **OTEL\_SERVICE\_NAME：** 用来标识我们应用的服务名。我们直接把它设为应用名 `hello-observability`。

在应用运行期间，登录你的 Grafana Cloud 账号。在 **Explore** 里选择你的 Tempo 数据源。在我的例子里它叫 **grafanacloud-aquan-traces**。点击 **Search** 按钮，在 **Service Name** 里选择 **hello-observability**，就能看到你的 traces 了。还记得我们把 `OTEL_SERVICE_NAME` 设成了 `hello-observability` 吗？

![在 Tempo 数据源里按 service name 搜索 traces](https://a-us.storyblok.com/f/1022730/e2b0d99a12/spring-boot-grafana-cloud-ui-java-agent-opentelemtry-traces.png)

点开其中一条，就能看到这条 trace 的瀑布图可视化。稍后当我们把日志和指标也发送到 Grafana Cloud 之后，你就能把日志、指标和 traces 关联在一起了！这就是统一可观测性平台的力量！

![一条 trace 的瀑布图，展示了各 span 的耗时与嵌套关系](https://a-us.storyblok.com/f/1022730/5ef50b2234/spring-boot-grafana-cloud-screenshot-visualization-of-trace.png)

如果你是在本地运行全部组件，还能看到作为额外功能提供的 **Node Graph**（截至本文写作时仍处于 beta）。

![Grafana 中的 Node Graph 视图（beta）](https://a-us.storyblok.com/f/1022730/388e3ce398/spring-boot-grafana-cloud-ui-node-graph.png)

上面那条 trace 的 node graph 长这样：

![上面那条 trace 对应的 node graph](https://a-us.storyblok.com/f/1022730/a9db60acee/spring-boot-grafana-cloud-node-graph-trace.png)

### 采集日志并与 traces 关联

traces 已经进来了，接下来我们也采集应用的日志，看看怎样把日志与 traces 关联起来。

Spring Boot 内置支持自动记录请求日志。`CommonsRequestLoggingFilter` 类可以用来记录入站请求，你只需要添加一个 bean 定义来配置它。我们在源码目录下一个名为 `RequestLoggingFilterConfig.java` 的文件里有如下 Java 类定义。

```
@Configuration
public class RequestLoggingFilterConfig {
    @Bean
    public CommonsRequestLoggingFilter logFilter() {
        CommonsRequestLoggingFilter filter =
new CommonsRequestLoggingFilter();
        filter.setIncludeQueryString(true);
        filter.setIncludeHeaders(true);
        filter.setIncludeClientInfo(true);
        return filter;
    }
}
```

这个日志过滤器还需要把日志级别设为 `DEBUG`。`application.properties` 文件长这样：

```
logging.file.name=/tmp/hello-observability.log
logging.level.org.springframework=INFO
logging.level.org.springframework.web.filter.CommonsRequestLoggingFilter=DEBUG
logging.pattern.file=%d{yyyy-MM-dd HH:mm:ss} - %msg traceID=%X{trace_id} %n
```

我们在告诉 Spring Boot 把日志写到 `/tmp/hello-observability.log` 文件里，包含日期时间、日志消息和 trace ID。特别值得注意的是 `trace_id`——它让我们能自动把日志与此前采集到的 traces 关联起来，稍后你会看到。

如果你去看 `hello-observability.log` 日志文件，应该会看到这样的日志行。注意到 trace ID 了吗？

```
2022-03-11 18:15:56 - After request [GET /hello, client=192.168.80.2, headers=[host:"hello-observability:8080", user-agent:"curl/7.81.0-DEV", accept:"*/*"]] traceID=f179e69bd5f342233b9bc66728901f7f
```

用 Grafana Agent 把日志发送到 Grafana Cloud 极其简单。细节请参阅[用 Grafana Agent 采集日志](https://grafana.com/docs/grafana-cloud/logs/collect-logs-with-agent/?pg=blog&plcmt=body-txt)的文档。下面是 `agent.yaml` 文件里用于日志的 `scrape_configs` 段：

```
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

如你所见，Agent 会从 `hello-observability.log` 文件读取日志。我们还启用并采集了应用的 Tomcat access log，这样可以基于它做出一些有趣的视图。下面是 `application.properties` 里配置 Tomcat access log 的部分——我们基本上就是把访问日志写到 `/tmp/access_log.log` 文件里，Grafana Agent 也从那里读取。应用容器和 agent 容器通过 Docker volume 挂载看到的是同一个文件。

```
server.tomcat.accesslog.enabled=true
server.tomcat.accesslog.rotate=false
server.tomcat.accesslog.suffix=.log
server.tomcat.accesslog.prefix=access_log
server.tomcat.accesslog.directory=/tmp
server.tomcat.accesslog.pattern=common
```

进入 Grafana Cloud，打开 **Explore**，选择 Loki 数据源。在我的例子里它叫 `grafanacloud-aquan-logs`。用 **Log browser** 选择 `hello-observability` 这个 job，然后点击 **Show logs**。

![在 Explore 里用 Log browser 选择 job 后查看日志](https://a-us.storyblok.com/f/1022730/6baf57ddfd/spring-boot-grafana-cloud-ui-logs-hello-observability.png)

你应该会看到一些日志行。展开其中一行，点击 `grafanacloud-quan-traces`，就会看到类似下面的内容。日志与 traces 之间这种神奇的关联全靠 trace ID 自动完成！

![从日志行直接跳到对应的 trace](https://a-us.storyblok.com/f/1022730/92ad03cf62/spring-boot-grafana-cloud-ui-logs-traces-correlation.png)

现在让我们通过采集指标，把可观测性的故事补完整。

### 用 Prometheus 给 Spring Boot 做插桩

Grafana Cloud 有一个 [Spring Boot 集成](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-springboot/?pg=blog&plcmt=body-txt)，可以把 Spring Boot 应用指标发送到 Grafana Cloud，并附带一个开箱即用的可视化 dashboard。

Spring Boot 也通过 [Micrometer](https://micrometer.io/) 内置支持指标采集。不过截至今天，Micrometer 还不支持 [exemplar](https://grafana.com/docs/grafana/latest/basics/exemplars/?pg=blog&plcmt=body-txt)。由于我们想展示 Grafana 的 exemplar 能力，我们会直接用 Prometheus 给应用插桩来采集性能指标，而不是用 Spring Boot 集成。（Grafana Labs 产品经理 Jen Villa 有一篇关于 exemplar 的[不错的博客文章](https://grafana.com/blog/2022/02/23/introducing-exemplar-support-in-grafana-cloud-tightly-coupling-traces-to-your-metrics/?pg=blog&plcmt=body-txt)。）

看一下 `HelloObservabilityBootApp` 这个 Java 类。我们纯粹为了演示，用 [Counter](https://prometheus.io/docs/concepts/metric_types/#counter)、[Gauge](https://prometheus.io/docs/concepts/metric_types/#gauge)、[Histogram](https://prometheus.io/docs/concepts/metric_types/#histogram)和 [Summary](https://prometheus.io/docs/concepts/metric_types/#summary)给这个简单应用做了插桩。

确保应用正在运行。进入 Grafana Cloud 的 Hello Observability dashboard。**Requests per Minute** 这个视图展示的就是带 exemplar 的 Prometheus 指标，图上的绿点就是 exemplar。

![Requests per Minute 面板，曲线上的绿点即 exemplar](https://a-us.storyblok.com/f/1022730/24b354c6a2/spring-boot-grafana-cloud-dashboard-prometheus-metrics.png)

把鼠标悬停在其中一个绿点上，会弹出一个带 `trace_id` 标签的面板，里面有一个可以直接带你去对应 trace 的链接。这就是 exemplar 的力量！

![悬停 exemplar 后弹出的面板，其中 trace_id 可点击跳转到 trace](https://a-us.storyblok.com/f/1022730/a8863320c7/spring-boot-grafana-cloud-exemplars.png)

如果你对 Prometheus 采集到的带 exemplar 的指标好奇，可以请求 [http://localhost:9090/api/v1/query\_exemplars?query={job=”hello-observability”}](http://localhost:9090/api/v1/query_exemplars?query=%7Bjob=%22hello-observability%22) 看看。结果大致如下。exemplar 以元数据标签的形式存在，即 `span_id` 和 `trace_id`。

`{"labels":{"span_id":"405e4b409d62cd38","trace_id":"7893cdf3ce9d2401ffcee7d7f0db569d"},"value":"1.090101375","timestamp":1647142355.737}`

> 💡 **译注**：为什么 exemplar 要带上 `span_id` 而不只是 `trace_id`？因为一条 trace 里有很多 span，只有定位到具体那个 span，才能知道「这个桶里的慢样本究竟慢在哪个环节」。`trace_id` 让你进得去那条 trace，`span_id` 让你直接落到那段耗时上——这是 exemplar 从「能跳转」升级为「能定位」的关键。

要让 exemplar 弹窗里显示出指向 Tempo 的链接，你必须把 Prometheus 数据源配置里的 Label name 设成 `trace_id`，默认值是 `traceID`。否则你看不到那个链接。你无法编辑云账号里预配置的 Prometheus 数据源，只能用同样的连接信息再建一个 Prometheus 数据源，然后加上 exemplar 配置。

![Prometheus 数据源中的 exemplar 配置，Label name 需设为 trace_id](https://a-us.storyblok.com/f/1022730/b9291c36a5/spring-boot-grafana-cloud-exemplar-configuration.png)

另外，由于 exemplar 还比较新，你确实需要为你的 Grafana Cloud 账号申请开通它。如果你在本地运行 Grafana，最新版本已经支持 exemplar。

## 在 Grafana 里关联 logs、metrics 和 traces

可观测性不只是把遥测数据以日志、指标和 traces 的形式采集起来。更重要的是能够关联这些遥测数据，并从中得出可行动的洞察。

![可观测性的三大支柱与它们之间的关联](https://a-us.storyblok.com/f/1022730/80f702fd12/spring-boot-grafana-cloud-diagram-observability-pillars.png)

关联之所以成立，是因为三处共享同一个 trace ID：

![左边是没有共享上下文的排障路径：只能靠时间窗口在三个数据源之间来回猜；右边是本文搭出的路径：日志格式写入 traceID、指标样本带 exemplar 的 trace_id、span 反向关联日志，三处指向同一个 ID，于是一次点击就能从指标落到日志。](/images/posts/grafana/910-set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry/02-correlation.svg)

你当然可以通过把遥测数据画到同一个 dashboard 上来做可视化的连接与关联。从导出的 `cloud/dashboards/hello-observability.json` 文件导入 Hello Observability dashboard，并选择对应的 Loki 与 Prometheus 数据源。你会看到同一个 **Hello Observability** dashboard 把日志、指标和 traces 连接在了一起。

除了 dashboard 之外，Grafana 还让你能用多种不同方式连接与关联日志、指标和 traces：

1. **用分屏从指标找到相关日志。** Loki 的日志以与 Prometheus 指标相同的方式、通过同一套 Service Discovery 机制被系统化地打上标签。这让你能为任何一个指标视图找到对应日志，只需点几下就能在同一个 UI 里更快地排障。例如在 **Requests per Minute** 面板上点击 **Explore** 再点 **Split**，选择 **Loki** 数据源，你就能在相同时间范围内看到与该指标相关的日志。日志为我们正在可视化和排查的指标提供了精确的上下文。

![从指标面板分屏查看同一时间范围内的 Loki 日志](https://a-us.storyblok.com/f/1022730/3142f9d6c1/spring-boot-grafana-cloud-dashboard-correlate-metrics-logs.png)

2. **用 Loki 从日志中提取指标。** Loki 使用 LogQL——一种受 Prometheus 启发的查询语言——从日志中提取指标。把日志中提取的指标用时间序列可视化出来，可以又快又容易地深入理解应用行为。举个例子，**HTTP status codes** 随时间的面板就是一个基于 Tomcat access log 创建的指标可视化，用的查询是：

```
sum by (status) (count_over_time(
  {job="tomcat-access"} | pattern <*> - - <*> "<_>" != "/metrics" [1m]))
```

> 💡 **译注**：`pattern` 是 LogQL 自带的解析器，按给定的模板把一行日志切成字段，不用写正则，因此比 `|~` 快得多；模板里的 `<…>` 是占位符，对应 common access log 各字段的位置。查询末尾的 `!= "/metrics"` 不能省——它过滤掉监控系统自己抓取产生的请求，否则状态码分布会被这些 200 稀释，看起来一切正常。最后 `sum by (status)` 按状态码聚合成时间序列，日志就被「当作」指标来用了，不必为此单独埋一个 counter。

![HTTP 状态码随时间的面板，数据来自从 Tomcat access log 派生的指标](https://a-us.storyblok.com/f/1022730/41d2648806/spring-boot-grafana-cloud-http-status-codes.png)

3. **用带 trace ID 的日志找到 traces。** 如你所见，沿着 trace ID 链接就能轻松从日志转到 traces。借助日志，你可以按路径、状态码、延迟、用户、IP，或任何其他能加到同一日志行上的字段来搜索 trace ID。例如你可以轻松把日志过滤到只剩失败的、超过延迟 SLA 的 trace 等等。这让真正出问题时的排查容易得多。
4. **找到某个 span 对应的所有日志。** span 里包含指向相关日志的链接。只需一次点击，就能查看与 span 关联的相关日志。
5. **用 exemplar 从指标找到 traces。** 当 traces、日志和指标都带上一致的元数据时，你就能建立以前不可能做到的关联。正如你在 **Latency** 面板上看到的，当同时使用 OpenTelemetry 做追踪时，Prometheus 指标会带上 trace ID。当你从 exemplar 跳到 trace 时，就能直接落到那个出问题的服务的日志上！

## 结论

哇，内容真不少！

但希望你已经看到，给一个 Spring Boot 应用做日志、指标和 traces 的插桩是多么容易，以及 Grafana 基于 Prometheus、Grafana Loki 和 Grafana Tempo 的这套有明确取向的可观测性栈，如何帮你在 Grafana Cloud 里把这些遥测数据连贯地连接与关联起来。去给你的应用插桩，然后享受做 dashboard 的乐趣吧！

*Grafana Cloud 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **插桩的起点选自动插桩**：Java Agent 挂 `-javaagent` 就能拿到入站请求、出站 HTTP、数据库调用这些边界上的 span，只有业务语义上的自定义埋点才需要手写。
- **关联的锚点是 trace ID**：日志靠 `traceID=%X{trace_id}` 写进格式串，指标靠 exemplar 挂上 `trace_id`，两者都指向 Tempo 里的同一条 trace，Grafana 只是把这三处的同一个 ID 连起来。
- **exemplar 有两个隐藏前提**：数据源里 Label name 必须是 `trace_id`（默认 `traceID` 不生效），且 Grafana Cloud 账号需要申请开通；漏掉任何一个，弹窗里都不会出现跳转链接。
- **为什么绕开 Micrometer**：当时 Micrometer 不支持 exemplar，而本文要演示的正是 exemplar，所以改用 Prometheus client 直接插桩——这是典型的功能可用性决定技术选型，而不是偏好问题。
- **日志也能变成指标**：用 LogQL 的 `count_over_time` + `pattern` 从 access log 直接算 HTTP 状态码分布，省掉了为这类需求单独埋一个 counter。
- **本地与云端同构**：`docker-compose` 起的是同一套 Prometheus / Loki / Tempo / Agent / Grafana，只改 Agent 的 `remote_write` 与客户端地址就能切到 Grafana Cloud，调试与生产可以共用一份配置结构。

一句话概括：三种信号之所以能互跳，不是因为 Grafana 做了什么魔法，而是因为插桩时就把同一个 trace ID 写进了每一处。
