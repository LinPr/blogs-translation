# Grafana OpenTelemetry Distribution for Java：为应用可观测性而优化

> 原文标题：The Grafana OpenTelemetry Distribution for Java: Optimized for Application Observability
> 原文链接：https://grafana.com/blog/the-grafana-opentelemetry-distribution-for-java-optimized-for-application-observability/
> 发布日期：2023-11-17

---


## 核心要点

- 4. 点击 Add API Key（MetricsPublisher 角色），把 key 复制到下面的命令中
- 6. 可选：添加属性以过滤数据
- service.instance.id：唯一实例标识，例如 pod 名称（默认会生成一个 UUID）
- OpenTelemetry 项目提供了许多不同组件与插桩，支持不同语言与遥测信号
- service.version：应用版本，用于判断是否是新版本引入了 bug

## 导读

OpenTelemetry 项目提供了许多不同组件与插桩，支持不同语言与遥测信号。然而新用户常常发现很难为特定用例挑出正确的组件并正确配置。为此，OpenTelemetry 定义了 [distribution](https://opentelemetry.io/docs/concepts/distributions/)（发行版）这一概念，即经过裁剪与定制的 OpenTelemetry 组件版本。（全文分 4 个小节展开。）

---

在 Grafana Labs，我们[全力投入 OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)。这就是为什么我们很高兴宣布 Grafana OpenTelemetry Distribution for Java 与 .NET 进入公开预览。虽然它们是我们的第一批 OTel 发行版，但不会是最后一批，因为我们计划扩大投入，确保其他语言也能拥有出色的插桩体验。

本文聚焦 Grafana OpenTelemetry Distribution for Java。我们会谈它的收益、我们对上游的承诺，并展示如何立刻上手。开始吧！

*注：如果 .NET 是你更偏好的语言，请查看姊妹篇 —— 针对 [Grafana OpenTelemetry Distribution for .NET](https://grafana.com/blog/2023/11/16/the-grafana-opentelemetry-distribution-for-.net-optimized-for-application-observability/?pg=the-grafana-opentelemetry-distribution-for-java-optimized-for-application-observability&plcmt=in-text) 的上手专属指引。*

## 为什么要用 Grafana OpenTelemetry 发行版？

我们的 Grafana OpenTelemetry 发行版可用于任何 OpenTelemetry 兼容的数据库，并且针对 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 做了优化 —— 后者是我们监控应用并把平均修复时间（MTTR）降到最低的方案。它们只需最少的设置与配置，让你非常轻松地从应用发出遥测数据。

我们的发行版：

- 打包了有用的插桩
- 填充 Application Observability 所需的 resource 属性与遥测数据
- 让你快速丢弃 Grafana Cloud 不使用的遥测数据，从而节省可观测性成本

这些能力带来无缝体验，同时也帮助降低成本。此外，我们的每次发布都针对 Grafana Cloud Application Observability 做过测试，以确保每个版本稳定且可预期。

在本教程中，我们将展示如何把遥测数据直接发往 Grafana Cloud，跳过 Grafana Agent 或 OpenTelemetry Collector 的设置。不过在生产使用中，[我们建议运行 Grafana Agent 或 OpenTelemetry Collector](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/export/?pg=blog&plcmt=body-txt)以获得可靠性。

%3Aquality(90)%2F&w=3840&q=75)

## 如何上手 Grafana OpenTelemetry Distribution for Java

你可以轻松上手我们的 Java 发行版，无需对应用做任何改动。

### 步骤 1：下载插桩 agent

下载 Grafana OpenTelemetry Distribution for Java：[grafana-opentelemetry-java.jar](https://github.com/grafana/grafana-opentelemetry-java/releases)。

### 步骤 2：运行 Java 应用

1. 在 [https://grafana.com/profile/org](https://grafana.com/profile/org?pg=the-grafana-opentelemetry-distribution-for-java-optimized-for-application-observability&plcmt=in-text) 的 **Grafana** 区段中点击 **Details**。
2. 把 **Instance ID** 与 **Zone** 的最后一部分复制到下面的命令中（例如从 EU Belgium - gcp europe-west1 - eu - prod-eu-west-0 中取 prod-eu-west-0）。
3. 在左侧菜单点击 **Security**，然后点击 **API Keys**。
4. 点击 **Add API Key**（`MetricsPublisher` 角色），把 key 复制到下面的命令中。
5. 选择一个 **Service Name** 来标识该服务（例如 *cart*）。
6. 可选：添加属性以过滤数据：

   - **deployment.environment**：部署环境名称（staging 或 production）
   - **service.namespace**：用于对相似服务分组的 namespace（例如 *shop* 会在 Grafana Cloud Application Observability 中创建 *shop/cart*）
   - **service.version**：应用版本，用于判断是否是新版本引入了 bug
   - **[service.instance.id](http://service.instance.id)**：唯一实例标识，例如 pod 名称（默认会生成一个 UUID）

把 *[-javaagent 选项](https://github.com/grafana/opentelemetry-demo/blob/5ec31b5eb16b3e9e5c2b7cb8f3461bd7c4a84223/src/frauddetectionservice/Dockerfile#L22)* 连同下面的环境变量加到 Java 命令中（[Dockerfile 示例](https://github.com/grafana/grafana-opentelemetry-java/blob/main/Dockerfile)）：


```
export GRAFANA_CLOUD_INSTANCE_ID=
export GRAFANA_CLOUD_ZONE=
export GRAFANA_CLOUD_API_KEY=
export OTEL_SERVICE_NAME=
export OTEL_RESOURCE_ATTRIBUTES=deployment.environment=,service.namespace=,service.version=
java -javaagent:path/to/grafana-opentelemetry-java.jar -jar myapp.jar
```

最后，向该服务发起几次请求。这会产生活动，并确认向 Grafana Cloud 发送数据时没有错误。数据出现可能需要最多五分钟。

### 步骤 3：在 Grafana Cloud 的 Application Observability 中观测服务

在 Grafana 中，把 URL 路径替换为 `/a/grafana-app-observability-app/services`**或者**：

1. 点击左上角的菜单图标
2. 打开 **Observability** 菜单
3. 点击 **Application**

%3Aquality(90)%2F&w=3840&q=75)

详细安装说明与故障排查指南，请参考[项目 README](https://github.com/grafana/grafana-opentelemetry-java#grafana-cloud-otlp-gateway)。

## 承诺回馈上游 OpenTelemetry

虽然我们推出了这些 Grafana 发行版，我们仍承诺回馈上游 [OpenTelemetry 项目](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)。我们的发行版是上游 OpenTelemetry 插桩的轻量封装，提供[成本控制](https://github.com/grafana/grafana-opentelemetry-java#data-saver)以及**与 Grafana Cloud Application Observability 的轻松集成**。这意味着你可以从 Grafana 发行版起步，但如果愿意，也能轻松迁移到上游 OpenTelemetry 插桩。（更多信息见我们的 [Java 文档](https://github.com/grafana/grafana-opentelemetry-java/?pg=blog&plcmt=body-txt#migrating-to-opentelemetry-instrumentation-for-java)。）这样你在切换到上游产品时，仍可使用 OpenTelemetry API，以及同一套知识与技能。

反过来，你也可以把我们的发行版与任何 OpenTelemetry 兼容的数据库与厂商配合使用，包括 [Grafana OSS](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 与 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt)。

最后，我们的目标是先在上游投入新特性，再将其引入我们的发行版。这有利于更广泛的社区，并确保我们所有产品都能与上游 SDK 良好协作，而不只是与 Grafana 发行版协作。

## 告诉我们你的想法

来我们的 Grafana Labs Community Slack 频道聊聊。要自助加入 Grafana Slack，请访问 [https://slack.grafana.com](https://slack.grafana.com/?pg=the-grafana-opentelemetry-distribution-for-java-optimized-for-application-observability&plcmt=in-text)，加入 [#application-observability](https://grafana.slack.com/archives/C05E87XRK3J) 频道。

你也可以在 [Java](https://github.com/grafana/grafana-opentelemetry-java/issues) 与 [.NET](https://github.com/grafana/grafana-opentelemetry-dotnet/issues) 的项目页面上提问，或提交 bug、增强与特性建议的 issue。

下图示意 Java agent 的数据路径与两条可选链路：

```
  ┌──────────────────────────────────────────────┐
  │  JVM                                          │
  │  java -javaagent:grafana-opentelemetry-java.jar│
  │  ├─ 上游 OTel 插桩（自动埋点库/框架）           │
  │  └─ Grafana 层：resource 属性 + data saver      │
  └───────────────────┬──────────────────────────┘
                      │ OTLP
        ┌─────────────┴──────────────┐
        │                            │
        ▼ 教程路径（快速验证）        ▼ 生产推荐路径
  ┌──────────────────┐      ┌────────────────────────┐
  │ Grafana Cloud    │      │ Grafana Agent /        │
  │ OTLP Gateway     │      │ OTel Collector         │
  │ （直连，无中间层） │      │ （缓冲、重试、扇出）     │
  └────────┬─────────┘      └───────────┬────────────┘
           └──────────────┬─────────────┘
                          ▼
  ┌──────────────────────────────────────────────┐
  │  Grafana Cloud Application Observability      │
  │  Mimir（指标）· Loki（日志）· Tempo（trace）    │
  └──────────────────────────────────────────────┘
```

直连适合验证链路是否打通；生产环境加上 Agent/Collector 这一跳，是为了获得重试、缓冲与多后端扇出能力。

> 💡 **译注**：OpenTelemetry 的「distribution（发行版）」不等于 fork。它通常只是把上游的插桩库、SDK 与若干默认配置打包在一起，并补上特定厂商需要的 resource 属性（如 `deployment.environment`）与数据裁剪逻辑。这也解释了为什么文中强调「可轻松迁移回上游」—— 底层 API 与语义约定是一致的，发行版只是外层的约定封装。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的付费方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 4. 点击 Add API Key（MetricsPublisher 角色），把 key 复制到下面的命令中
- 6. 可选：添加属性以过滤数据
- service.instance.id：唯一实例标识，例如 pod 名称（默认会生成一个 UUID）

**行文脉络**

- 为什么要用 Grafana OpenTelemetry 发行版？
- 如何上手 Grafana OpenTelemetry Distribution for Java
- 承诺回馈上游 OpenTelemetry
- 告诉我们你的想法

*（本段由正文结构与核心要点自动整理。）*
