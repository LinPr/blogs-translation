# 如何按 OpenTelemetry 标准把 Spring Boot 应用接入 Grafana

> 原文标题：How to integrate a Spring Boot app with Grafana using OpenTelemetry standards
> 原文链接：https://grafana.com/blog/how-to-integrate-a-spring-boot-app-with-grafana-using-opentelemetry-standards/
> 发布日期：2023-10-31

---


## 核心要点

- 这一行指定 Docker 容器的基础镜像。这里使用的是基于 Alpine Linux 的 Liberica OpenJDK 17 镜像。Liberica 是 OpenJDK 的认证发行版
- 它暴露 4317 端口，对应 OTLP gRPC receiver。这意味着其他服务或应用可以在该端口上把遥测数据发给这个 collector
- 这一行定义一个名为 JAR_FILE 的构建期参数，默认值指向 build/libs 目录下的某个 JAR 文件。这个 JAR 文件想必是 Java 应用的编译产物
- 本节定义可以加到 collector 的扩展。扩展是可选组件，可提供额外能力
- 这一行把 JAR_FILE 参数指定的 JAR 文件复制进 Docker 镜像，并重命名为 app.jar

## 导读

*Maciej Nawrocki 是 Bright Inventions 的高级后端开发工程师，专注于 DevOps 与监控。Adam Waniak 是 Bright Inventions 的高级后端开发工程师，对 DevOps 有浓厚兴趣。[Bright Inventions](https://brightinventions.pl/?utm_source=grafana&utm_medium=referral&utm_campaign=guest-post) 是一家位于波兰格但斯克的软件咨询工作室，专长于移动端、Web、区块链与 IoT 系统。*（全文分 5 个小节展开。）

---

在 Bright Inventions，我们为客户开发软件解决方案时始终把应用优化放在首位。然而，你无法优化你没有度量过的东西。这正是 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 这类工具发挥作用的地方 —— 它提供了强大的平台，用来实时可视化与分析指标。

Spring Boot 是广为人知的框架，我们每天都在用。它自带一套指标与监控能力。不过，要真正驾驭这些指标，接入 Grafana 这样的可视化工具会带来巨大价值。

%3Aquality(90)%2F&w=3840&q=75)

本指南将演示如何按 OpenTelemetry 标准把 Spring Boot 应用接入 Grafana。我们还会给出多个实用示例帮你跟上！

## 为指标、日志与 trace 把 Spring Boot 应用接入 Grafana

为帮你开始用 Grafana 监控 Spring Boot 应用，我们将演示如何为应用与 OpenTelemetry Collector 搭建 Docker 容器；如何配置必要的 sidecar 与 collector；最后如何把一切都顺畅地部署到 Amazon Elastic Container Service（Amazon ECS）。请看下面五个步骤。

### 第 1 步：集成 OpenTelemetry Java instrumentation

对 Java 应用，插桩以 sidecar 形式提供。也就是说，它是一个与我们主应用一起运行的应用程序。

首先我们创建一个 Dockerfile，用来构建启用了 OpenTelemetry 插桩的 Java 应用镜像，让应用能够产出遥测数据（如 trace 与指标），供兼容 OpenTelemetry 的工具采集与分析。

这个 Dockerfile 定义对 AWS 部署很方便；而在运行配置中加入 Java agent 则会简化本地开发。


```dockerfile
FROM bellsoft/liberica-openjdk-alpine:17
ARG JAR_FILE=build/libs/\*.jar
COPY ${JAR_FILE} app.jar
ADD https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/download/v1.30.0/opentelemetry-javaagent.jar /opt/opentelemetry-agent.jar
ENTRYPOINT java -javaagent:/opt/opentelemetry-agent.jar \
    -Dotel.resource.attributes=service.instance.id=$HOSTNAME \
    -jar /app.jar
```

这个 Dockerfile 描述了创建启用了 OpenTelemetry 插桩的 Java 应用 Docker 镜像的步骤。我们逐行拆解。

`FROM bellsoft/liberica-openjdk-alpine:17`

- 这一行指定 Docker 容器的基础镜像。这里使用的是基于 Alpine Linux 的 Liberica OpenJDK 17 镜像。Liberica 是 OpenJDK 的认证发行版。

`ARG JAR_FILE=build/libs/*.jar`

- 这一行定义一个名为 JAR_FILE 的构建期参数，默认值指向 build/libs 目录下的某个 JAR 文件。这个 JAR 文件想必是 Java 应用的编译产物。

`COPY ${JAR_FILE} app.jar`

- 这一行把 JAR_FILE 参数指定的 JAR 文件复制进 Docker 镜像，并重命名为 app.jar。

`ADD https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/download/v1.30.0/opentelemetry-javaagent.jar /opt/opentelemetry-agent.jar`

- 这一行直接从 GitHub releases 页面下载 OpenTelemetry Java agent（版本 1.26.0），并以 opentelemetry-agent.jar 之名放到 Docker 镜像的 /opt 目录。

`ENTRYPOINT java -javaagent:/opt/opentelemetry-agent.jar\ -Dotel.resource.attributes=service.instance.id=$HOSTNAME \ -jar /app.jar`

- 这一行定义从该镜像启动容器时要执行的命令。它以启用 OpenTelemetry Java agent 的方式运行 Java 应用。-javaagent 标志指定 OpenTelemetry agent JAR 的路径。
- -Dotel.resource.attributes=service.instance.id=$HOSTNAME 按照 [OpenTelemetry 语义约定](https://github.com/open-telemetry/semantic-conventions)设置 `service.instance.id`。这一项必须在 Dockerfile 里设置，因为 HOSTNAME（也就是 Docker 容器 ID）是在容器启动时动态分配的。
- `-jar /app.jar` 参数告诉 Java 从复制进镜像的 app.jar 文件运行应用。

本地开发时，你可以下载 [OpenTelemetry Java agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation#getting-started) 并以所需的 OTel 设置把它加入运行配置。

### 第 2 步：准备 OpenTelemetry Collector 配置

这份配置让 OpenTelemetry Collector 通过 OpenTelemetry Protocol（OTLP）接收遥测数据、处理数据，然后把 trace 导出到某个 OTLP 端点（带基本认证）、把指标导出到某个 Prometheus remote write 端点（同样带基本认证）。它还会给指标数据添加特定属性。

我们先从 OpenTelemetry Collector 镜像创建一个带自定义配置的 Dockerfile。


```dockerfile
FROM otel/opentelemetry-collector-contrib:0.77.0
COPY collector-config.yml /etc/otelcol-contrib/config.yaml
```

`FROM otel/opentelemetry-collector-contrib:0.77.0`

- 这一行指定 Docker 容器的基础镜像。基础镜像是 OpenTelemetry Collector Contrib 0.77.0 版本。OpenTelemetry Collector 的「contrib」版本包含核心版本中没有的额外组件与 receiver，提供扩展功能。

`COPY collector-config.yml /etc/otelcol-contrib/config.yaml`

- 这一行把名为 collector-config.yml 的文件从宿主机（或构建上下文）复制进 Docker 镜像。文件被放到镜像的 /etc/otelcol-contrib/ 目录并重命名为 config.yaml。这个文件是 OpenTelemetry Collector 的自定义配置。

从该镜像启动容器时，OpenTelemetry Collector 会用 collector-config.yml 提供的自定义配置运行。这让用户可以定义自己的 pipeline、receiver、processor 与 exporter，从而按具体需求定制 collector。

collector-config.yml：


```yaml
extensions:
  basicauth/traces:
    client_auth:
      username: "${TEMPO_USERNAME}"
      password: "${TEMPO_PASSWORD}"
  basicauth/metrics:
    client_auth:
      username: "${PROM_USERNAME}"
      password: "${PROM_PASSWORD}"
  basicauth/logs:
    client_auth:
      username: "${LOKI_USERNAME}"
      password: "${LOKI_PASSWORD}"

receivers:
  otlp:
    protocols:
      grpc:
      http:

processors:
  batch:
  attributes/metrics:
    actions:
      - action: insert
        key: deployment.environment
        value: "${DEPLOY_ENV}"
      - key: "process_command_args"
        action: "delete"
  attributes/logs:
    actions:
      - action: insert
        key: loki.attribute.labels
        value: container
      - action: insert
        key: loki.format
        value: raw

exporters:
  otlp:
    endpoint: "${TEMPO_ENDPOINT}"
    auth:
      authenticator: basicauth/traces

  prometheusremotewrite:
    endpoint: "${PROM_ENDPOINT}"
    auth:
      authenticator: basicauth/metrics

  loki:
    endpoint: "${LOKI_ENDPOINT}"
    auth:
      authenticator: basicauth/logs

service:
  extensions: [ basicauth/traces, basicauth/metrics, basicauth/logs ]
  pipelines:
    traces:
      receivers: [ otlp ]
      processors: [ batch ]
      exporters: [ otlp ]

    metrics:
      receivers: [ otlp ]
      processors: [ batch,attributes/metrics ]
      exporters: [ prometheusremotewrite ]

    logs:
      receivers: [ otlp ]
      processors: [ batch,attributes/logs ]
      exporters: [ loki ]
```

这份配置定义了 OpenTelemetry Collector 的搭建方式。我们逐节拆解。

#### Extensions

- 本节定义可以加到 collector 的扩展。扩展是可选组件，可提供额外能力。
- 定义了三个基本认证扩展：一个用于 trace（basicauth/traces），一个用于指标（basicauth/metrics），一个用于日志（basicauth/logs）。这些扩展让 collector 能用基本认证与外部服务认证。
- 这些扩展的用户名与密码通过环境变量设置（${TEMPO_USERNAME}、${TEMPO_PASSWORD}、${PROM_USERNAME}、${PROM_PASSWORD}、${LOKI_USERNAME} 与 ${LOKI_PASSWORD}）。

#### Receivers

- 定义了 [OTLP Receiver](https://github.com/open-telemetry/opentelemetry-collector/blob/main/receiver/otlpreceiver/README.md#otlp-receiver)，它可以用 OTLP 接收遥测数据。
- 为该 receiver 启用了两种协议：gRPC 与 HTTP。

#### Processors

- 定义了 batch processor，它把多个遥测数据点批处理成更少、更大的分组，以优化传输。
- 定义了 attributes processor，用来添加或修改遥测数据的属性。

  - `attributes/metrics` 设置为插入来自 ${DEPLOY_ENV} 环境变量值的 `deployment.environment`，并丢弃 process_command_args 这个指标标签 —— 它很长，而且我们不会用到。
  - `attributes/logs` 按 [Grafana Labs 的建议](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/collector/opentelemetry-collector//?pg=blog&plcmt=body-txt)进行配置。

#### Exporters

- 定义了 OTLP Exporter，把 trace 数据发送到 ${TEMPO_ENDPOINT} 环境变量指定的端点。它使用 basicauth/traces 扩展做认证。
- 定义了 prometheusremotewrite exporter，把指标数据发送到 ${PROM_ENDPOINT} 环境变量指定的端点。它使用 basicauth/metrics 扩展做认证。
- 配置了 Grafana Loki exporter，把日志发送到 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)。

#### Service

- 本节定义哪些扩展、receiver、processor 与 exporter 处于启用状态。
- 两个基本认证扩展（basicauth/traces 与 basicauth/metrics）被激活。
- 定义了三条 pipeline：

  - traces pipeline 用 OTLP receiver 接收数据，用 batch processor 处理，再用 OTLP exporter 导出。
  - metrics pipeline 用 OTLP receiver 接收数据，用 batch 与 attributes processor 处理，再用 prometheusremotewrite exporter 导出。
  - logs pipeline 用 OTLP receiver 接收数据，用 batch 与 attributes/logs processor 处理，再用 Loki exporter 导出。

你可以在 Grafana 内自动生成 OpenTelemetry Collector 的最小配置。要使用该特性，请导航到：**Home** > **Connections** > **Add New Connection** > **OpenTelemetry Collector**，或直接通过链接访问：https://[yourname].grafana.net/connections/add-new-connection/collector-open-telemetry。

%3Aquality(90)%2F&w=3840&q=75)

请注意，生成的配置中会显式写出用户名、密码与端点。出于安全考虑，我们建议把它们设为环境变量。**善用该特性快速获取指标（[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)）、日志（[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)）与 trace（[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)）的凭证与端点**。

这些环境变量应存放在 .env 文件中：


```
LOKI_USERNAME=123456
LOKI_PASSWORD=eyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX0=
LOKI_ENDPOINT=https://logs-prod-eu-west-0.grafana.net/api/prom/push

TEMPO_ENDPOINT=tempo-eu-west-0.grafana.net:443
TEMPO_USERNAME=234567
TEMPO_PASSWORD=glc_eyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX0=

PROM_ENDPOINT=https://prometheus-prod-01-eu-west-0.grafana.net/api/prom/push
PROM_USERNAME=345678
PROM_PASSWORD=eyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX0=
```

## 第 3 步：搭建 Docker Compose

现在我们来写一个包含应用与 OpenTelemetry Collector 的 docker-compose 文件。应用把遥测数据发给 collector，collector 再处理并导出到其他系统。该搭建确保应用与 collector 能通过共享网络通信。


```yaml
version: '3.8'
services:
  opentelemetry-collector:
    build:
      context: ./otel-collector
      dockerfile: Dockerfile
    ports:
      - "4317:4317"   # OTLP gRPC receiver
    environment:
      DEPLOY_ENV: local
    env_file:
      .env
    networks:
      - observability-example

  application:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8080:8080"
    depends_on:
      - opentelemetry-collector
    environment:
      OTEL_TRACES_SAMPLER: always_on
      OTEL_TRACES_EXPORTER: otlp
      OTEL_METRICS_EXPORTER: otlp
      OTEL_LOGS_EXPORTER: otlp
      OTEL_EXPORTER_OTLP_PROTOCOL: grpc
      OTEL_SERVICE_NAME: observability-example
      OTEL_EXPORTER_OTLP_ENDPOINT: http://opentelemetry-collector:4317
      OTEL_PROPAGATORS: tracecontext,baggage,

    networks:
      - observability-example

networks:
  observability-example:
```

这个 docker-compose 文件定义了一套用 Docker Compose 管理的多容器应用环境。我们来拆解：

`opentelemetry-collector`

- 该服务用 ./otel-collector 目录中的 Dockerfile 构建镜像。
- 它暴露 4317 端口，对应 OTLP gRPC receiver。这意味着其他服务或应用可以在该端口上把遥测数据发给这个 collector。
- 该服务使用名为 .env 的环境文件设置环境变量。
- 它连接到名为「observability-example」的网络。

`application`

- 该服务用当前目录（.）中的 Dockerfile 构建镜像。
- 它暴露 8080 端口。
- depends_on 指令表示该服务应仅在 opentelemetry-collector 服务启动之后启动。
- environment 部分为应用设置环境变量。这些变量配置应用的 OpenTelemetry 插桩：

  - OTEL_EXPORTER_OTLP_ENDPOINT：指定 OTLP exporter 的端点。应用会把遥测数据发送到 opentelemetry-collector 服务的 4317 端口。
  - OTEL_PROPAGATORS：配置用于上下文传播的 propagator。这里使用 tracecontext 与 baggage。
  - OTEL_METRICS_EXPORTER/OTEL_TRACES_EXPORTER/OTEL_LOGS_EXPORTER：指定要使用的指标 exporter，这里为「otlp」。
  - 它同样连接到 observability-example 网络。

运行所提供的 docker-compose 文件，就能搭出一套可用 OpenTelemetry Collector 为应用做插桩与监控的环境。

下图示意这三条 pipeline 的数据流向：

```
   ┌──────────────────────────────┐
   │ Spring Boot 应用              │
   │  + opentelemetry-javaagent   │
   │  （traces / metrics / logs） │
   └──────────────┬───────────────┘
                  │ OTLP gRPC :4317
                  ▼
   ┌─────────────────────────────────────────────────────────────┐
   │ OpenTelemetry Collector（contrib 0.77.0）                    │
   │                                                             │
   │  receiver:  otlp（grpc / http）                              │
   │      │                                                      │
   │      ├── traces  ─▶ processors: batch                       │
   │      │                  └─▶ exporter: otlp  ──────────────┐ │
   │      │                                                    │ │
   │      ├── metrics ─▶ processors: batch, attributes/metrics  │ │
   │      │                  └─▶ exporter: prometheusremotewrite│ │
   │      │                                                    │ │
   │      └── logs    ─▶ processors: batch, attributes/logs     │ │
   │                         └─▶ exporter: loki  ──────────────┐│ │
   └───────────────────────────────────────────────────────────┼┼─┘
                                                               ││
              ┌────────────────────────────────────────────────┘│
              │                    ┌────────────────────────────┘
              ▼                    ▼                    ▼
        ┌──────────┐        ┌────────────┐       ┌──────────┐
        │  Tempo   │        │ Prometheus │       │   Loki   │
        │ （trace） │        │  （指标）   │       │ （日志）  │
        └──────────┘        └────────────┘       └──────────┘
```

三条 pipeline 各自独立配置 processor 与 exporter，因此你可以在 metrics 上删标签、在 logs 上重写格式，而完全不影响 traces。

> 💡 **译注**：这里把 `service.instance.id` 写死在 Dockerfile 里是个小技巧 —— Docker 容器启动时才会分配 HOSTNAME（即容器 ID），如果在应用代码里读取就会拿不到稳定值。用 `service.instance.id` 让同一个服务的多个实例在 Grafana 里能被区分开，否则它们会合并成一条曲线。

## 第 4 步：在 AWS ECS 上部署 Spring Boot 应用与 OpenTelemetry Collector（可选）

现在 Spring 应用与 OpenTelemetry Collector 的 Docker 定义都有了，我们继续把它们部署到 Amazon ECS。

示例里用 ECS 是因为 Bright Inventions 主要依赖 AWS 作为云厂商。不过值得一提的是，Kubernetes、Docker Swarm 或任何其他云厂商都可以同等考虑，取决于你的具体基础设施需求与偏好。

我们不把两个组件合并进一个容器，而是在同一个 ECS task 内把它们作为独立实体部署。这种方式确保每个组件有独立生命周期，同时凭借共享的网络命名空间实现无缝通信。

具体步骤如下：

- 创建 Elastic Container Registry（ECR）仓库 —— 分别为 app 与 otel-collector
- 构建并把 Docker 镜像推送到 ECR
- 创建同时包含应用与 collector 的 ECS task definition
- 在 ECS 上把它们作为一个 service 一起部署

我们的 GitLab 仓库里有[一个按上述流程做的示例项目](https://gitlab.com/bright.dev/spring-observability-bootstrap/-/tree/v1.0.0?ref_type=tags)。构建并推送 Docker 镜像以及部署本身，都通过 GitLab CI/CD pipeline 完成。Task definition 位于 AWS CDK 中。

请务必把 .env 文件中存放的任何密钥迁移到 AWS Systems Manager Parameter Store。这能确保配置数据得到安全、集中的管理。该步骤在示例 GitLab 仓库中有演示。

如果你想为自己的 Spring Boot 应用构建 CI/CD pipeline，[看看我们的另一篇文章](https://brightinventions.pl/blog/create-ci-cd-pipeline-in-gitlab-with-aws-cdk-docker-spring-boot-and%C2%A0gradle/)。

%3Aquality(90)%2F&w=3840&q=75)

## 第 5 步：在 Grafana 中利用产出的数据

现在你可以用提供给 Tempo、Loki 与 Prometheus 的数据来[构建你的第一个 dashboard](https://grafana.com/docs/grafana/latest/getting-started/build-first-dashboard/?pg=blog&plcmt=body-txt)，或[导入已有 dashboard](https://grafana.com/docs/grafana/latest/dashboards/manage-dashboards/?pg=blog&plcmt=body-txt#export-and-import-dashboards)。

我们推荐使用[专为本示例准备的 dashboard](https://grafana.com/grafana/dashboards/18860-http-metrics-opentelemetry/?pg=how-to-integrate-a-spring-boot-app-with-grafana-using-opentelemetry-standards&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

而在审视 tracing 与日志方面，[Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 功能似乎相当顺手。

## 准备开始优化了吗？

这五个步骤将帮助你把监控提升到下一个层级。你将能够度量应用性能，并在必要时加以改进。希望你觉得本教程有用！如有任何问题，随时联系我们（可以在 [LinkedIn](https://www.linkedin.com/in/adam-waniak-469792171/)[上找到我们](https://www.linkedin.com/in/maciej-nawrocki/)）。如果你想读更多这类教程，也请告诉我们！

分析愉快！

*想把你的 Grafana 故事与 dashboard 分享给社区？给我们发邮件到 [stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 这一行指定 Docker 容器的基础镜像。这里使用的是基于 Alpine Linux 的 Liberica OpenJDK 17 镜像。Liberica 是 OpenJDK 的认证发行版
- 它暴露 4317 端口，对应 OTLP gRPC receiver。这意味着其他服务或应用可以在该端口上把遥测数据发给这个 collector
- 这一行定义一个名为 JAR_FILE 的构建期参数，默认值指向 build/libs 目录下的某个 JAR 文件。这个 JAR 文件想必是 Java 应用的编译产物

**行文脉络**

- 为指标、日志与 trace 把 Spring Boot 应用接入 Grafana
- 第 3 步：搭建 Docker Compose
- 第 4 步：在 AWS ECS 上部署 Spring Boot 应用与 OpenTelemetry Collector（可选）
- 第 5 步：在 Grafana 中利用产出的数据
- 准备开始优化了吗？

*（本段由正文结构与核心要点自动整理。）*
