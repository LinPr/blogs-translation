# Grafana OpenTelemetry Distribution for .NET：为应用可观测性而优化

> 原文标题：The Grafana OpenTelemetry Distribution for .NET: Optimized for Application Observability
> 原文链接：https://grafana.com/blog/the-grafana-opentelemetry-distribution-for-net-optimized-for-application-observability/
> 发布日期：2023-11-17

---


## 核心要点

- 我们期待上游组件的新版本，它们将包含对 .NET 8 的支持以及对稳定 HTTP 语义约定的支持
- 4. 点击 Create API Key（MetricsPublisher 角色），把 key 复制到下面的命令中
- OpenTelemetry 项目提供了许多不同组件与插桩，支持不同语言与遥测信号
- 这些能力带来无缝体验，同时也帮助降低成本
- 此外，我们的每次发布都针对 Grafana Cloud Application Observability 做过测试，以确保每个版本稳定且可预期

## 导读

OpenTelemetry 项目提供了许多不同组件与插桩，支持不同语言与遥测信号。然而新用户常常发现很难为特定用例挑出正确的组件并正确配置。为此，OpenTelemetry 定义了 [distribution](https://opentelemetry.io/docs/concepts/distributions/)（发行版）这一概念，即经过裁剪与定制的 OpenTelemetry 组件版本。（全文分 5 个小节展开。）

---

在 Grafana Labs，我们[全力投入 OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)。这就是为什么我们很高兴宣布 Grafana OpenTelemetry Distribution for Java 与 .NET 进入公开预览。虽然它们是我们的第一批 OTel 发行版，但不会是最后一批，因为我们计划扩大投入，确保其他语言也能拥有出色的插桩体验。

本文聚焦 Grafana OpenTelemetry Distribution for .NET。我们会谈它的收益、我们对上游的承诺，并展示如何立刻上手。开始吧！

*注：如果 Java 是你更偏好的语言，请查看姊妹篇 —— 针对 [Grafana OpenTelemetry Distribution for Java](https://grafana.com/blog/2023/11/16/the-grafana-opentelemetry-distribution-for-java-optimized-for-application-observability/?pg=the-grafana-opentelemetry-distribution-for-net-optimized-for-application-observability&plcmt=in-text) 的上手专属指引。*

## 为什么要用 Grafana OpenTelemetry 发行版？

我们的 Grafana OpenTelemetry 发行版可用于任何 OpenTelemetry 兼容的数据库，并且针对 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 做了优化 —— 后者是我们监控应用并把平均修复时间（MTTR）降到最低的方案。它们只需最少的设置与配置，让你非常轻松地从应用发出遥测数据。

我们的发行版：

- 打包了有用的插桩
- 填充 Application Observability 所需的 resource 属性与遥测数据
- 让你快速丢弃 Grafana Cloud 不使用的遥测数据，从而节省可观测性成本

这些能力带来无缝体验，同时也帮助降低成本。此外，我们的每次发布都针对 Grafana Cloud Application Observability 做过测试，以确保每个版本稳定且可预期。

我们让你能快速上手：把遥测数据直接发往 Grafana Cloud，跳过 Grafana Agent 或 OpenTelemetry Collector 的设置。不过在生产使用中，[我们建议运行 Grafana Agent 或 OpenTelemetry Collector](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/export/?pg=blog&plcmt=body-txt)以获得可靠性。

%3Aquality(90)%2F&w=3840&q=75)

## 如何上手 Grafana OpenTelemetry Distribution for .NET

你可以用极少或零改动轻松上手我们的 .NET 发行版。

### 步骤 1：安装包

要安装包含完整依赖集的发行版，把 [Grafana.OpenTelemetry](https://www.nuget.org/packages/Grafana.OpenTelemetry/) NuGet 包的引用加到项目中：


```
dotnet add package --prerelease Grafana.OpenTelemetry
```

### 步骤 2：在应用启动时启用 Grafana 发行版

`TracerProviderBuilder`、`MetricProviderBuilder` 或 `OpenTelemetryLoggerOptions` 上的 `UseGrafana` 扩展方法可用来设置 Grafana 发行版。默认情况下，遥测数据会发往本地运行、监听 OpenTelemetry Protocol（OTLP）默认端口的 Grafana Agent 或 OTel collector。


```
using OpenTelemetry;
using OpenTelemetry.Trace;
using Grafana.OpenTelemetry;

public class Program
{
    public static void Main(string[] args)
    {
        using var tracerProvider = Sdk.CreateTracerProviderBuilder()
            .UseGrafana()
            .Build();
    }
}
```

给定 zone、instance ID 与 API token，遥测数据可以直接发往 Grafana Cloud，无需 agent 或 collector 参与。按下面的步骤操作并设置环境变量，即可把数据直发 Grafana Cloud。

1. 在 [https://grafana.com/profile/org](https://grafana.com/profile/org?pg=the-grafana-opentelemetry-distribution-for-net-optimized-for-application-observability&plcmt=in-text) 的 Grafana 区段中点击 **Details**。
2. 把 **Instance ID** 与 **Zone** 的最后一部分复制到下面的命令中（例如从 EU Belgium - gcp europe-west1 - eu - prod-eu-west-0 中取 prod-eu-west-0）。
3. 在左侧菜单点击 **Security**，然后点击 **API Keys**。
4. 点击 **Create API Key**（`MetricsPublisher` 角色），把 key 复制到下面的命令中。
5. service name、namespace、version、instance id 与部署环境的合理默认值已设置好。如果你想自定义这些设置，请按[这些步骤](https://github.com/grafana/grafana-opentelemetry-dotnet/blob/main/docs/configuration.md#customizing-resource-attributes)操作。

   export GRAFANA\_CLOUD\_INSTANCE\_ID= export GRAFANA\_CLOUD\_ZONE= export GRAFANA\_CLOUD\_API\_KEY=

最后，向该服务发起几次请求，确认它向 Grafana Cloud 发送数据。数据出现可能需要最多一分钟。

### 步骤 3：在 Grafana Cloud 的 Application Observability 中观测服务

在 Grafana 中，把 URL 路径替换为 `/a/grafana-app-observability-app/services`**或者**：

1. 点击左上角的菜单图标
2. 打开 **Observability** 菜单
3. 点击 **Application**

详细安装说明与故障排查指南，请参考[项目 README](https://github.com/grafana/grafana-opentelemetry-dotnet#installation)。

## 承诺回馈上游 OpenTelemetry

虽然我们推出了这些 Grafana 发行版，我们仍承诺回馈上游 OpenTelemetry 项目。我们的发行版是上游 OpenTelemetry 插桩的轻量封装，且**可以轻松与 Grafana Cloud Application Observability 集成**。这意味着你可以从 Grafana 发行版起步，但如果愿意也能轻松[迁移到上游 OpenTelemetry 插桩](https://github.com/grafana/grafana-opentelemetry-dotnet/blob/main/docs/migration.md)。这样你在切换到上游产品时，仍可使用 OpenTelemetry API，以及同一套知识与技能。

反过来，你也可以把我们的发行版与任何 OpenTelemetry 兼容的数据库与厂商配合使用，包括 Grafana OSS 与 Grafana Enterprise。

最后，我们的目标是先在上游投入新特性，再将其引入我们的发行版。最近我们贡献了 [.NET Framework 上 HttpClient 的指标支持](https://github.com/open-telemetry/opentelemetry-dotnet/pull/4870)与 [OWIN 的指标支持](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/pull/1335)。这有利于更广泛的社区，并确保我们所有产品都能与上游 SDK 良好协作，而不只是与 Grafana 发行版协作。

## 接下来做什么？

OpenTelemetry 项目为 .NET 用户提供了出色的插桩生态，而我们有许多想法，要让这一切都轻松地为 Grafana Cloud 用户可用。除改进与增强发行版现有功能外，我们正聚焦三个主要方向。

首先也是最重要的，我们期待上游组件的新版本，它们将包含对 .NET 8 的支持以及对稳定 HTTP 语义约定的支持。一旦有发布版本且我们完成测试，就会把这些组件打包进我们的发行版。

我们也在积极把[自动插桩](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation)支持集成到发行版中。目前我们让用户以最少的代码改动发出遥测数据；但我们力求为那些希望从 .NET 应用以零代码改动发出遥测数据的 Grafana Cloud 用户提供开箱即用的体验。

最后，我们正在扩展测试与验证流程，重点关注 Grafana Cloud Application Observability 用户的稳定性与向后兼容性。无论他们用的是 .NET Framework 还是 AOT（Ahead-of-Time）编译，我们都希望用户能自信地使用最新上游特性，并避免对其现有可观测性工作流造成意外中断。

## 告诉我们你的想法

来我们的社区 Slack 频道聊聊。要自助加入 Grafana Slack，请访问 [https://slack.grafana.com](https://slack.grafana.com/?pg=the-grafana-opentelemetry-distribution-for-net-optimized-for-application-observability&plcmt=in-text)，加入 [#application-observability](https://grafana.slack.com/archives/C05E87XRK3J) 频道。

你也可以在 [Java](https://github.com/grafana/grafana-opentelemetry-java/issues) 与 [.NET](https://github.com/grafana/grafana-opentelemetry-dotnet/issues) 的项目页面上提问，或提交 bug、增强与特性建议的 issue。

下图示意 .NET 发行版的两种接入方式：

```
  ┌────────────────────────────────────────────────────────┐
  │ .NET 应用                                               │
  │ dotnet add package Grafana.OpenTelemetry                │
  │                                                        │
  │ Sdk.CreateTracerProviderBuilder()                      │
  │     .UseGrafana()   ← 一次调用完成全部装配              │
  │     .Build();                                          │
  │                                                        │
  │ UseGrafana() 内部：                                    │
  │  ├─ 打包上游插桩（ASP.NET Core / HttpClient / gRPC…）    │
  │  ├─ 填 resource 属性（service.name / namespace / 环境） │
  │  └─ 丢弃 Cloud 不用的遥测 → 降成本                      │
  └───────────────────────┬────────────────────────────────┘
                          │
        ┌─────────────────┴──────────────────┐
        ▼ 默认（无需配置）                    ▼ 直发 Cloud（设三个环境变量）
  ┌──────────────────────┐        ┌────────────────────────────┐
  │ 本地 OTLP 端口        │        │ GRAFANA_CLOUD_INSTANCE_ID  │
  │ Grafana Agent /       │        │ GRAFANA_CLOUD_ZONE         │
  │ OTel Collector        │        │ GRAFANA_CLOUD_API_KEY      │
  │ （生产推荐）           │        │ （快速验证，约 1 分钟出数）  │
  └──────────┬───────────┘        └─────────────┬──────────────┘
             └──────────────────┬───────────────┘
                                ▼
              Grafana Cloud Application Observability
```

与 Java 版不同，.NET 版无需 `-javaagent` 这类启动参数，插桩在进程内通过 SDK 装配完成，因此「零改动」的路径要靠即将支持的 auto-instrumentation 才能达成。

> 💡 **译注**：`UseGrafana()` 所做的「填 resource 属性」并非可有可无的装饰。Application Observability 依靠 `service.name`、`service.namespace`、`deployment.environment` 这些 resource 属性来构建服务清单与依赖图；缺了它们，数据虽能入库，却无法在服务视图中正确归类。这也是发行版相对于「裸用上游 SDK」的主要价值。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的付费方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 我们期待上游组件的新版本，它们将包含对 .NET 8 的支持以及对稳定 HTTP 语义约定的支持
- 4. 点击 Create API Key（MetricsPublisher 角色），把 key 复制到下面的命令中
- OpenTelemetry 项目提供了许多不同组件与插桩，支持不同语言与遥测信号

**行文脉络**

- 为什么要用 Grafana OpenTelemetry 发行版？
- 如何上手 Grafana OpenTelemetry Distribution for .NET
- 承诺回馈上游 OpenTelemetry
- 接下来做什么？
- 告诉我们你的想法

*（本段由正文结构与核心要点自动整理。）*
