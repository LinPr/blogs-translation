# 用 Grafana OpenTelemetry Starter 与 Spring Boot 3 简化可观测性

> 原文标题：Simplify observability with the Grafana OpenTelemetry Starter and Spring Boot 3
> 原文链接：https://grafana.com/blog/simplify-observability-with-the-grafana-opentelemetry-starter-and-spring-boot-3/
> 发布日期：2023-09-06

---


## 核心要点

- 4. 把 Instance ID 和 Zone 复制到文件里对应的字段
- 6. 点击 Create API Key（角色选 MetricsPublisher），把生成的 key 复制到文件中
- 默认的日志输出可读性很差 —— 我们使用推荐的 Spring Boot 日志表达式
- 高级部署选项，推荐用于生产场景。详见 Grafana Agent 的 OpenTelemetry 配置
- 借助这些工具，你可以在单个服务里同时拿到日志、指标和 trace —— 就和用 Prometheus 配合 Spring Boot 一样简单

## 导读

为了帮助简化用 Grafana Cloud 对 Spring Boot 应用做插桩的过程，我们很高兴推出 Grafana OpenTelemetry Starter —— 这个项目把 Spring Boot 3 中 Micrometer 的最新增强能力，通过 OpenTelemetry 接入 Grafana Cloud。借助这些工具，**你可以在单个服务里同时拿到日志、指标和 trace** —— 就和用 Prometheus 配合 Spring Boot 一样简单。（全文分 3 个小节展开。）

---

本文将深入介绍 Grafana OpenTelemetry Starter 的特性、收益以及分步实施方法。我们的目标是帮你尽快开始监控 Spring Boot 应用，从而把更多时间花在 Grafana Cloud 里探索和关联日志与指标上。

> ### 什么是 Spring Boot？
>
> Spring Boot 是非常流行的微服务框架，它为 Java 开发者提供了构建生产级应用的积木块 —— 也就是 Spring starter —— 从而极大简化 Web 应用开发。Grafana OpenTelemetry Starter 就是一个 Spring starter 的例子。
>
> ### 什么是 OpenTelemetry？
>
> OpenTelemetry 是一个开源可观测性框架，帮助开发者生成与管理 telemetry 数据，例如 trace、metric 和 log。它提供了一种与厂商无关的方式来对应用做插桩，把可观测性数据采集并导出到各种后端，包括 Grafana。换句话说，OpenTelemetry 让你可以轻松切换到其他厂商，而无需改动应用（某些情况下只需改一个「数据发往哪里」的配置项）。

## 如何用 Grafana OpenTelemetry Starter 对 Spring Boot 3 应用做插桩

体验 OpenTelemetry 与 Grafana 搭配的最简单方式，是注册一个免费的 Grafana Cloud 账号。（如果你还没在用 Grafana Cloud，可以[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）

我们先在 Spring Boot 应用里加入 Grafana OpenTelemetry Starter：

找到 [grafana-opentelemetry-starter](https://mvnrepository.com/artifact/com.grafana/grafana-opentelemetry-starter) 的最新版本，加到 `build.gradle` 中：


```groovy
implementation 'com.grafana:grafana-opentelemetry-starter:1.3.1'
```

……或者加到 `pom.xml` 中：


```xml
  com.grafana
  grafana-opentelemetry-starter
  1.3.1
```

接下来，在 `application.yaml` 中加入几项配置：


```yaml
spring:
  application:
    name: demo-app

grafana:
  otlp:
    cloud:
      zone: 553386
      instance-id: prod-eu-west-0
      api-key: eyJr...Nn0=
```

或者，如果你用的是 application.properties：


```properties
spring.application.name=demo-app
grafana.otlp.cloud.zone=553386
grafana.otlp.cloud.instance-id=prod-eu-west-0
grafana.otlp.cloud.api-key=eyJr...Nn0=
```

最后，登录你的 Grafana Cloud 账号，把上面文件里的所有示例值替换成真实值。

1. 打开 [grafana.com](https://grafana.com/auth/sign-up/create-user?pg=simplify-observability-with-the-grafana-opentelemetry-starter-and-spring-boot-3&plcmt=in-text) 并登录。
2. 进入 [Overview](https://grafana.com/profile/org?pg=simplify-observability-with-the-grafana-opentelemetry-starter-and-spring-boot-3&plcmt=in-text) 页面。
3. 在 **Grafana** 区域点击 **Details** 按钮。
4. 把 **Instance ID** 和 **Zone** 复制到文件里对应的字段。
5. 在左侧点击 **Security**，再点击 **API Keys**。
6. 点击 **Create API Key**（角色选 MetricsPublisher），把生成的 key 复制到文件中。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

现在你就可以启动应用了！

## 在 Grafana Cloud 中探索 Spring Boot 的 OpenTelemetry 数据

### 日志

即使你在应用里什么都没记录（这完全没问题），也可以转而用日志来排查问题。例如你可以看到应用抛出的异常。（trace 也能做到这一点。）

应用运行期间，登录你的 Grafana Cloud 账号。在 **Explore** 中选择 Grafana Loki 数据源。在我的环境里，它叫做 **grafanacloud-gregorzeitlinger-logs**。

默认的日志输出可读性很差 —— 我们使用推荐的 Spring Boot 日志表达式：


```logql
{exporter="OTLP"} | json | line_format "{{if .severity}}{{alignRight 5 .severity}}{{end}} {{alignRight 10 .resources_service_instance_id}}{{if .attributes_thread_name}}/{{alignRight 20 .attributes_thread_name}}{{end}}{{if .instrumentation_scope_name }} - {{alignRight 40 .instrumentation_scope_name}}{{end}}: {{.body}}"
```

> 💡 **译注**：LogQL 是 Loki 的查询语言，语法受 PromQL 启发，由「log selector（`{exporter="OTLP"}`）+ pipeline（`| json`、`| line_format`）」两段组成。这里先用 `| json` 把 JSON 日志解析成标签，再用 `| line_format` 配合 Go template 函数把各字段对齐排版。

点击某一行日志，就能看到更多细节，例如异常的完整堆栈。

%3Aquality(90)%2F&w=3840&q=75)

堆栈可能很长，继续往下滚，直到右侧出现一个小小的 Copy 图标。用这段堆栈可以定位到出错的确切代码行（例如用 IntelliJ IDEA 的「Analyze Stack Trace」）。

%3Aquality(90)%2F&w=3840&q=75)

### 指标

接着，我们用 metric 来总览 JVM 健康状况与 Spring Boot HTTP 服务器。在 Grafana Cloud 中进入 **Dashboards > New > Import**。在下一个界面输入 `18887`，点击 **Load**。

%3Aquality(90)%2F&w=3840&q=75)

在最后一个界面选择 Prometheus 数据源：

%3Aquality(90)%2F&w=3840&q=75)

metric 数据每分钟才发往 Grafana Cloud 一次，所以看板需要一点时间才会填充出数据。顶部面板用流行的 RED 指标 —— rate、errors、duration —— 展示 Spring Boot HTTP 服务器的概览。第二行显示 CPU 与堆内存的利用率。最后一行显示花在垃圾回收上的（阻塞）时间，以及当前已加载的类数量和线程数。

%3Aquality(90)%2F&w=3840&q=75)

下图示意这套 Starter 把三类信号统一送往 Grafana Cloud 的路径：

```
  Spring Boot 3 应用                          Grafana Cloud
  ┌──────────────────────────┐               ┌─────────────────────┐
  │  Micrometer + OTel API   │               │  Loki    (logs)     │
  │  ┌────────────────────┐  │   OTLP/HTTP   │  Mimir   (metrics)  │
  │  │ grafana-otel-      │──┼──────────────▶│  Tempo   (traces)   │
  │  │ starter            │  │               │                     │
  │  └────────────────────┘  │               │  Grafana (查询/关联)│
  └──────────────────────────┘               └─────────────────────┘
```

同一个进程内的 Starter 同时产出 logs、metrics、traces，因此在 Grafana 里可以从一条日志直接跳到对应 trace，或从指标跳到 exemplar。

## 进一步了解 OpenTelemetry、Spring Boot 与 Grafana Cloud

本文已覆盖了让一个典型 Spring Boot 3 应用跑起来所需的全部内容。

下一步，你可以阅读……

- **Application Observability**，一个由 OpenTelemetry 驱动的完整可观测性方案，用于对应用与服务做插桩和监控。详见 [Application Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=simplify-observability-with-the-grafana-opentelemetry-starter-and-spring-boot-3&plcmt=in-text)。
- **高级部署选项**，推荐用于生产场景。详见 [Grafana Agent 的 OpenTelemetry 配置](https://grafana.com/docs/agent/latest/flow/tasks/collect-opentelemetry-data/?pg=simplify-observability-with-the-grafana-opentelemetry-starter-and-spring-boot-3&plcmt=in-text)。

如果遇到问题，或有关于 Grafana OpenTelemetry Starter 的疑问，可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=simplify-observability-with-the-grafana-opentelemetry-starter-and-spring-boot-3&plcmt=in-text) 的 #opentelemetry 频道找到我们团队。

*如果你还没用上 Grafana Cloud —— 开始做可观测性最省事的方式 —— 现在就可以[注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的 metrics、logs、traces 和用户数、长期保留，以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- 4. 把 Instance ID 和 Zone 复制到文件里对应的字段
- 6. 点击 Create API Key（角色选 MetricsPublisher），把生成的 key 复制到文件中
- 默认的日志输出可读性很差 —— 我们使用推荐的 Spring Boot 日志表达式

**行文脉络**

- 如何用 Grafana OpenTelemetry Starter 对 Spring Boot 3 应用做插桩
- 在 Grafana Cloud 中探索 Spring Boot 的 OpenTelemetry 数据
- 进一步了解 OpenTelemetry、Spring Boot 与 Grafana Cloud

*（本段由正文结构与核心要点自动整理。）*
