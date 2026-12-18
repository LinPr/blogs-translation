# 生而 OTel-Native：构建可导出到任意可观测性栈的产品

> 原文标题：OTel-Native by Design - Building Products That Export to Any Observability Stack
> 原文链接：<https://opentelemetry.io/blog/2026/otel-native-by-design/>
> 发布日期：2026-10-08

---

## 核心要点

- 四种信号都支持：traces、metrics、logs，以及 Profiles（自 2026-03-26 起进入 public alpha）
- 这个模式的价值在于：平台不需要为每个用户实现一套 exporter，只需要实现一次「按配置推送」
- 产品设计时应同时支持两者，因为很多用户会把不同信号发到不同后端（trace 给 Tempo、log 给 Loki）
- routing connector 的关键限制是：pipeline 必须是静态定义的，不能在运行时按租户动态创建
- 云平台侧的通用模式：用户在控制台配置一个 OTLP endpoint，平台的管道随后把该租户的遥测复制一份发过去

## 导读

感谢 [Dan Gomez Blanco](https://github.com/danielgblanco)（New Relic）的贡献。（全文分 5 个小节展开。）

---

如果你在构建自托管软件或 SaaS 产品，用户迟早会要求把 **logs、traces 和 metrics** 发送到他们自己的可观测性栈——无论是为了满足合规要求、管理成本，还是把所有可观测性数据集中到一处。

把用户锁死在你内置的仪表盘里，或者只允许导出到某些厂商，只会制造不必要的摩擦。反之，支持导出到任意兼容 OpenTelemetry（OTel）的后端，是一种厂商中立、面向未来的实践，把选择可观测性栈的自由交给用户。

本文概述如何设计你的产品，让用户在需要时可以把 logs、traces 和 metrics 导出到 OTel 后端。

![通过 OTLP 标准启用遥测导出，让用户在自己选择的平台上拥有并分析自己的数据。](<https://opentelemetry.io/blog/2026/otel-native-by-design/cover.png)

## 四种可观测性信号

OpenTelemetry 定义了四种信号类型，它们都通过标准的 [OpenTelemetry Protocol（OTLP）](https://opentelemetry.io/docs/specs/otlp/) 传输：

- **[Logs](https://opentelemetry.io/docs/concepts/signals/logs/)：** 事件记录、请求/访问日志，以及带时间戳和元数据的应用日志。
- **[Traces](https://opentelemetry.io/docs/concepts/signals/traces/)：** 分布式 trace 与 span，让用户看到跨服务的请求流转，并将其与日志关联起来。
- **[Metrics](https://opentelemetry.io/docs/concepts/signals/metrics/)：** Counter、gauge 和 histogram（例如请求速率、延迟、错误率）。
- **[Profiles](https://opentelemetry.io/docs/concepts/signals/profiles/)：** 采样剖析数据，展示应用在执行过程中把资源消耗在哪些地方。

> [!NOTE] Profiles 处于 public alpha
>
> Profiles 已于 2026 年 3 月 26 日进入 [public alpha](https://opentelemetry.io/blog/2026/profiles-alpha/)。作为一种信号，OpenTelemetry 希望 profiles 能与当前三大可观测性信号并列，通过捕获整个代码库中的资源使用模式，帮助用户排查生产事故。
>
> 尽管本文只聚焦 logs、traces 和 metrics，我们也很期待看到 profiles 如何成形，以及社区如何在各自的可观测性系统中使用它。

三种信号（logs、traces 和 metrics）的导出方式是同一套：让用户配置一个 OTLP endpoint，然后**推送（push）**遥测到该地址。你可以根据产品实际产生的内容，支持其中一种、两种或全部三种。

许多支持 OTel 导出的平台至少支持 traces 和 logs，支持 metrics 的也越来越多。从一开始就为三者一起设计，可以避免日后再来补课。

## 一个「好的」遥测系统长什么样

一个扎实的导出方案，对你支持的每种信号都应有几个清晰属性：

- **厂商中立：** 用户可以指向任意兼容 OTel 的端点——一个 [Collector 实例](https://opentelemetry.io/docs/collector/)，或[众多直接支持 OTLP 的后端](https://opentelemetry.io/ecosystem/vendors/)之一——而不必为每家单独开发集成。
- **无需深度定制开发：** 外部平台（或用户自己的工具链）可以用标准 [OTel SDK](https://opentelemetry.io/docs/languages/) 和 OTLP 协议接入，而不是专有 API。
- **保留丰富上下文：** 导出的数据应包含元数据、时间戳，以及在可得情况下的 trace/span 关联（例如把日志记录链接到 trace ID），这样用户在自己的后端里调试和分析时不会丢失上下文。
- **支持 Semantic Conventions：** 遵循[语义约定](https://opentelemetry.io/docs/specs/semconv/)，可以确保遥测数据保持标准化，任何兼容后端都能轻易解读。它也降低了终端用户理解软件系统行为的认知负担——无论该系统是第一方还是第三方。

如果你针对所发出的信号遵循了这些原则，你的设计就与当代平台对待可观测性导出的思路是一致的。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 定义的标准传输协议，基于 gRPC 或 HTTP 承载 protobuf 编码的遥测数据。它之所以是「互操作的地基」，是因为它把「数据长什么样」和「怎么传」都标准化了：任何产品只要实现 OTLP exporter，就能对接 Jaeger、Tempo、Prometheus、各类云厂商后端乃至一个 Collector，而不需要为每个目的地写适配器。这也是本文反复强调「push + OTLP」的原因——协议统一后，多对多的集成矩阵被压缩成多对一。

## 两种语境：你的产品跑在哪里？

如何加入 OTel 导出，取决于**谁拥有**产生遥测的系统。先把这一点理清，才能选对做法。

### 自托管软件

你的产品是一个应用或系统（例如身份服务器、service mesh、数据库），客户在**他们自己的**环境（他们的数据中心、他们的云、他们的 Kubernetes 集群）里安装并运行它。

在这种情况下，你**用 OpenTelemetry 为产品做插桩**。当客户配置好 endpoint（例如通过[环境变量](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/)或配置文件）后，你的应用就从他们正在运行的进程里导出遥测。

由于 OpenTelemetry 提供了[如此标准的配置选项](https://opentelemetry.io/docs/specs/otel/configuration/)，用户可以预期获得与他们已经用过的其他 OTel 插桩系统一致的配置体验。

导出发生在客户的环境中；二进制和目的地都由他们掌控。_示例：Keycloak、Kuma。_

### 云平台

你的产品是一个平台，客户在上面部署**他们自己的**应用，或使用你的托管服务（例如 PaaS、serverless、API gateway）。工作负载跑在**你的**基础设施上。

在这种情况下，你增加一个**平台功能**，例如「Telemetry Drains」或「Observability Destinations」，让客户配置遥测**发往何处**。你的平台从他们的工作负载（以及你自己的服务，例如 router）收集遥测，并转发到客户的 OTLP endpoint。

导出由你的基础设施完成，而不是由客户运行的某个应用二进制完成。_示例：Heroku、Cloudflare。_

简而言之：**用户部署的软件** → 聚焦**内置插桩**与 endpoint 配置；**你运营的平台** → 聚焦**可配置的导出目的地**，由你的基础设施负责转发。

下图对比这两种语境的边界归属：

```
           客户环境                          你的平台

┌────────────────────────────┐    ┌────────────────────────────┐
│        你的产品进程        │    │        客户工作负载        │
│      + 内置 OTel SDK       │    │     （他们自己的应用）     │
└──────────────┬─────────────┘    └──────────────┬─────────────┘
               │                                 │
               ▼                                 ▼
┌────────────────────────────┐    ┌────────────────────────────┐
│    客户配置的 Collector    │    │          你的平台          │
│           / 后端           │    │      Telemetry Drains      │
└────────────────────────────┘    └──────────────┬─────────────┘
                                                 │
                                                 ▼
                                  ┌────────────────────────────┐
                                  │         客户配置的         │
                                  │       OTLP endpoint        │
                                  └────────────────────────────┘

      导出责任：左侧在客户的二进制里，右侧在你的基础设施里
```

## 别人是怎么做的

本文聚焦四个集成——Kuma、Keycloak、Cloudflare 和 Heroku——作为上述两种语境下的代表性示例，但它们远非仅有的已通过 OTLP 原生导出遥测的产品。[OpenTelemetry Integrations](https://opentelemetry.io/ecosystem/integrations/) 页面列出了提供原生插桩或一等公民插件（first-class plugin）的库与服务。

下面介绍这四者如何处理**全部三种信号**（或其子集），以及你可以从中学到什么。

| 平台               | Logs | Traces | Metrics | 部署模式           | 备注                                        |
| ------------------ | ---- | ------ | ------- | ------------------ | ------------------------------------------- |
| Kuma               | 是   | 是     | 是      | 用户部署的软件     | 每种信号独立策略，全部基于 OTel             |
| Keycloak           | 是†  | 是     | 是      | 用户部署的软件     | †Logs 处于预览；三者共用同一 endpoint       |
| Cloudflare Workers | 是   | 是     | 否\*    | 平台               | \*尚不支持 metrics 导出                     |
| Heroku             | 是   | 是     | 是      | 平台               | 用户通过 `--signals` 选择信号               |

### 自托管路线：Kuma 与 Keycloak

如果你的用户把软件部署到他们自己的环境里，最佳实践是让应用自带 OpenTelemetry 插桩，并暴露用于配置其 OTLP endpoint 的开关。

#### Kuma

无论客户把 Kuma 的 control plane 和 data plane 跑在自己的 Kubernetes 集群还是 VM 上，它都预配置好了把 logs、traces 和 metrics 发往 OTel 后端。

用户通过 mesh policy 配置导出，导出来自他们自己的 Kuma 部署：

- **MeshAccessLog：** 把访问日志路由到 OTel Collector（endpoint + 诸如 mesh 名称、开始时间等属性）。
- **MeshTrace：** 处理分布式 trace，支持可配置的采样与打标。
- **MeshMetric：** 暴露 control plane 与 data plane 的 metrics。与 OpenTelemetry 和 Prometheus 集成。

例如，把 traces 发往 OTel 后端看起来是这样：

```yaml
# MeshTrace policy
backends:
  - type: OpenTelemetry
    openTelemetry:
      endpoint: otel-collector:4317
```

发送访问日志遵循完全相同的模式，只是换一种 policy：

```yaml
# MeshAccessLog policy
backends:
  - type: OpenTelemetry
    openTelemetry:
      endpoint: otel-collector:4317
body:
  kvlistValue:
    values:
      - key: mesh
        value:
          stringValue: '%KUMA_MESH%'
attributes:
  - key: start_time
    value:
      stringValue: '%START_TIME%'
```

延伸阅读：

- [Kuma MeshAccessLog – OpenTelemetry](https://kuma.io/docs/2.13.x/policies/meshaccesslog/#opentelemetry)
- [Kuma MeshTrace](https://kuma.io/docs/latest/policies/meshtrace/)（OpenTelemetry 后端）
- [Kuma observability](https://kuma.io/docs/2.13.x/explore/observability/)

#### Keycloak

Keycloak 是另一个自托管软件提供优秀遥测导出功能的例子。

用户不需要额外的 sidecar 或平台功能，只要传入一个指向其 Collector endpoint 的启动参数，Keycloak 进程自己就完成了导出。

它使用单一遥测 endpoint，但提供了细粒度的开关来切换特定信号：

- **Traces：** `tracing-enabled=true`（覆盖 HTTP 请求、DB、LDAP、出站 HTTP/IdP）。
- **Metrics：** 通过同一 OTel 集成暴露详细 metrics。
- **Logs：** 目前处于预览且默认关闭（`--features=opentelemetry-logs --telemetry-logs-enabled=true`，另可用 `--telemetry-logs-level` 做级别过滤）。

定义 endpoint、可选 headers 与首选协议（gRPC 或 HTTP）的方式如下：

```bash
bin/kc.sh start --telemetry-endpoint=http://my-otel-endpoint:4317 --telemetry-protocol=grpc
```

延伸阅读：

- [Keycloak Observability / Telemetry](https://www.keycloak.org/observability/telemetry)

> [!NOTE] 一个共同的设计模式
>
> 两种部署模式有一个共同且反复出现的主题。
>
> **基于 OTel/OTLP 的推送式导出是首选且实用的模式。** 有些产品为三种信号暴露同一个 endpoint（例如 Keycloak 使用单一共享 endpoint），另一些则让用户选择要发送哪些信号（Heroku 的 `--signals`）。
>
> 原生支持所有遥测信号，能让用户更灵活地在他们选择的后端中构建完整视图。

### 平台路线：Cloudflare 与 Heroku

当你掌控基础设施时，一种直接的用户体验是在平台层面处理导出：从用户的工作负载拉取数据，再推送到他们的目的地。

#### Cloudflare Workers

由于用户直接运行代码在 Cloudflare 的基础设施上，它通过 **Observability Destinations** 平台功能来处理导出。它给用户提供了简化的设计：在 dashboard 里配置一个 OTLP endpoint，Cloudflare 就会自动把 Workers 的 traces 和 logs 推送到该目的地。

虽然目前还不支持 metrics，但 trace 数据提供了深度的端到端可见性，因为它记录了 handler 调用、bindings、出站 fetch 调用等。用户还可以在 `wrangler.toml` 中配置采样率。

延伸阅读：

- [Exporting OpenTelemetry data from Workers](https://developers.cloudflare.com/workers/observability/exporting-opentelemetry-data/)
- [Cloudflare Workers and Traces](https://developers.cloudflare.com/workers/observability/traces/)

#### Heroku

Heroku 采用了略有不同、高度可配置的方式：**Telemetry Drains**。用户通过指定 endpoint、传输协议和 headers 来添加目的地，然后显式选择**要导出哪些信号**。

随后 Heroku 平台从用户的应用（通过 OTel SDK）和第一方服务（例如他们的 Router）收集数据，并推送到该目的地。

```bash
heroku telemetry:add <endpoint> --app <app-name> --signals traces,metrics,logs --transport http --headers '{"Authorization": "ingestion key"}'
```

让用户对导出哪些信号拥有细粒度控制，是一种务实的设计模式，尤其适合需要管理数据量与摄取成本的团队。

延伸阅读：

- [Heroku Telemetry](https://devcenter.heroku.com/articles/heroku-telemetry)
- [Heroku OpenTelemetry signals and attributes](https://devcenter.heroku.com/articles/heroku-opentelemetry-signals-and-attributes-reference)
- [Working with Heroku Telemetry Drains](https://devcenter.heroku.com/articles/working-with-heroku-telemetry-drains)

## 设计你的导出模型

在三种基础遥测信号上，根本的架构问题是一样的：你的平台是要求用户**定期轮询某个 API** 取数据，还是**直接把遥测投递**到用户指定的 endpoint？

### 经典做法：自定义轮询 API

平台传统上通过提供 API 来暴露遥测，用户必须定期轮询、处理分页，并把结果摄取到自己的后端。

如果你已经有一套成熟、经过充分测试的 logs 或 metrics API，这是一个合理的起点，因为扩展它通常比新建一条 push 路径更容易。但它有实实在在的代价：

- 你把相当重的运维责任转移给了用户。他们现在必须构建可扩展的轮询系统，能管理轮询间隔、对 API 响应分页、失败重试、补齐缺失数据。
- 用户可能构建出无法扩展、不符合你的标准、且随着你的 API schema 与平台一同演进还需要在其侧大量维护的自定义方案。
- 实现接近实时的投递变得明显更难，而这往往是 traces、metrics 这类延迟敏感信号的关键要求。

对 logs 来说，基于 pull 的实现通常长这样（例如[CloudWatch Logs 风格](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/8bee89f9928b4b1f81700f9ab0e5886d428bfae6/receiver/awscloudwatchreceiver/logs.go#L293)）：

```text
state: last_end_time
every poll_interval:
  start_time = last_end_time
  end_time   = now()
  next_token = null
  do:
    response = FilterLogEvents(log_groups, start_time, end_time, next_token)
    emit(response.events)
    next_token = response.nextToken
  while next_token != null
```

在这里，你还需要为 metrics 或 trace API 编写类似的状态跟踪逻辑。

尽管会迫使用户写自定义代码把你的 API 响应转成标准格式，但当你无法采用 Prometheus 这类更标准化的方式时，自定义轮询模型对每种受支持的信号都是可行的。

不过对于新设计，它不该是默认选择。

### 面向标准的做法：OTLP

对于面向开发者、实时的遥测，OTLP push 已成为主流模式。

你的服务（或你运行的 OpenTelemetry Collector）不必等着被询问，而是主动用 OTLP（基于 HTTP 或 gRPC）把 logs、traces 和 metrics 直接导出到用户配置的 endpoint。

它用一套厂商中立、行业标准的协议承载所有遥测，这意味着你不必为支持的每种信号重新实现一遍遥测投递逻辑。

此外，OTLP 对结构化数据和元数据提供一等公民支持，帮助自动保留关键上下文，例如把特定日志记录链接到它们的父 trace ID。

从用户的角度看，这几乎是即插即用。任何兼容 OTel 的后端都能近乎实时地摄取数据，无需自定义轮询逻辑。

下图对比 pull 与 push 两条路径的责任与延迟特征：

```
── Pull：由客户轮询你的自定义 API ────────────────────────────────
          客户侧后端                           你的产品 API
  ┌────────────────────────┐            ┌────────────────────────┐
  │  定时器 / 分页 / 重试  │ ───▶ 轮询  │   FilterLogs（分页）   │
  │  状态跟踪 / 格式转换   │ ◀─── 数据  │      按游标取增量      │
  └────────────────────────┘            └────────────────────────┘

  责任在客户：间隔、分页、重试、补齐、格式转换
  延迟：一个轮询周期

── Push：由你的产品主动投递 ──────────────────────────────────────
     你的服务 / Collector                       客户侧后端
  ┌────────────────────────┐            ┌────────────────────────┐
  │  OTel SDK / exporter   │ ───▶ OTLP  │  Tempo / Loki / Mimir  │
  │   已配置的 endpoint    │            │     任意 OTLP 后端     │
  └────────────────────────┘            └────────────────────────┘

  责任在你：持续投递、重试、批处理
  延迟：接近实时，上下文随包携带
```

### 构建导出体验

在产品中实现导出模型时，应力求以最少配置获得最大灵活性。

#### 让用户配置 OTLP endpoint

先从让用户提供自己的 OTLP endpoint 以及必要的认证 headers（例如 ingestion key）开始。

_但不要止步于此！_

为了让用户控制导出量、简化数据管理并降低成本，应像 Heroku 那样，让用户显式切换想导出的信号。

#### 标准化架构

在底层，你有两个主要选项：在各服务中直接使用 OpenTelemetry SDK 发出数据，或运行一个内部 OTel Collector，汇总系统遥测后再导出到用户的 endpoint。

坚持使用标准的 OpenTelemetry 环境变量（例如 [`OTEL_EXPORTER_OTLP_ENDPOINT`](https://opentelemetry.io/docs/languages/sdk-configuration/otlp-exporter/#otel_exporter_otlp_endpoint)），可以让底层管道可靠、易文档化、易推理。

#### 保持语义一致

除了基于 OTel 的环境变量，还要确保所有信号的语义保持一致。[Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/) 是你保持属性命名与 schema 一致的参考，也说明了 logs 和 metrics 究竟如何关联回 trace 与 span ID。[Weaver](https://opentelemetry.io/blog/2025/otel-weaver/) 建立在 Semantic Conventions 之上，让你定义自己的属性名与 schema、与不断演进的代码和基础设施保持同步，并维护联邦式的语义约定注册表。

当用户把你的遥测摄取到他们的可观测性后端时，一切都能端到端衔接起来，讲述完整的故事。

这种做法的一个好处是：你不必为各家厂商分别构建集成。通过 OTLP 导出遥测，你就让用户能按他们想要的格式去转换和摄取数据。

例如，用户可能希望把 logs 同时转发到自己的后端和一个 S3 之类的对象存储，以满足合规要求。

### 把遥测路由到用户那里

在设计面向用户的配置界面时，你需要决定遥测路由的粒度。通常有两条路径，各自服务不同类型的用户。

#### 单一 endpoint

对绝大多数用户来说，单一 endpoint 配置是最理想的。用户填入一个 base URL，你的 exporter 在内部拼接标准的 OTLP 路径（`v1/traces`、`v1/metrics`、`v1/logs`）。

#### 按信号区分的 endpoint

规模较大的客户，或管理复杂可观测性设置的客户，可能希望把不同信号发往不同平台。

OTLP 原生支持这一点：`OTEL_EXPORTER_OTLP_<SIGNAL>_ENDPOINT` 模式的按信号变量，以及相应的 [header 配置](https://opentelemetry.io/docs/languages/sdk-configuration/otlp-exporter/#header-configuration)。例如，要为 logs 配置单独的 endpoint，你会用 [`OTEL_EXPORTER_OTLP_LOGS_ENDPOINT`](https://opentelemetry.io/docs/languages/sdk-configuration/otlp-exporter/#otel_exporter_otlp_logs_endpoint)。

在应用中暴露这种按信号的路由在技术上可选，但对高级用户来说是很大的价值增量。

### 运行 Collector 以管理多租户

一旦你通过 OTLP push 数据（logs、traces、metrics 的任意组合），仍需决定如何运行 Collector 来管理多个租户。

你的 Collector 架构需要沿两个增长维度[扩展](https://opentelemetry.io/docs/collector/scaling/)：接纳更多用户，以及随着你发布新功能而带来的遥测量增长。

#### 每个租户一个 Collector

如果你的架构已经在基础设施层面隔离租户，可以为每个客户部署一个专用的 Collector 实例。此时每个实例都有一份专属配置，直接指向该客户自己的导出 endpoint。

这提供了很强的逻辑隔离保证：某个客户管道中的变慢或配置错误不会影响其他客户。

尽管你可以[构建自定义 Collector 二进制](https://opentelemetry.io/docs/collector/extend/ocb/)，只打包必需组件，但部署成百上千个 Collector 实例会变得很吃资源。

正因为这个权衡，该架构通常最适合企业级 SaaS 产品——强多租户隔离是硬要求，且客户可能有复杂的 endpoint 配置。

![每租户一个 Collector 的架构提供强隔离保证，代价是更高的资源占用。](<https://opentelemetry.io/blog/2026/otel-native-by-design/collector-per-tenant.png)

#### 共享 Collector + 每租户静态 pipeline

这里的「静态」是指每个租户的 pipeline 与路由规则都预先定义在 Collector 的配置文件中，而不是在运行时动态下发。

这在思路上接近 [gateway 部署模式](https://opentelemetry.io/docs/collector/deploy/gateway/)：你平台的所有遥测都汇入一个集中式的 Collector。在其内部为每个租户定义独立的 pipeline——[routing connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.158.0/connector/routingconnector#readme) 在这里非常合适，它根据租户 ID 之类的 resource 属性把数据导向正确的 pipeline（从而导向正确的外部 endpoint）。

这种模式适合处于早期或中等规模的团队：运维一套部署比管理每租户的实例更简单。你只需监控和扩缩一套部署，所有路由都集中在一处配置。

不过，随着客户群增长，你必须能接受维护一份不断变大的动态配置文件。

![共享 Collector 模式更易监控与维护，因为所有导出都经由同一个 Collector 实例。](<https://opentelemetry.io/blog/2026/otel-native-by-design/shared-collector.png)

```
                 共享 Collector + 每租户静态 pipeline

  租户 A 应用 ──┐                ┌──────────────────────────────────┐
  租户 B 应用 ──┼── OTLP ──────▶ │        单个 Collector            │
  租户 C 应用 ──┘                │                                  │
                                 │  receiver                        │
                                 │     │                            │
                                 │     ▼                            │
                                 │ routing connector（按 tenant_id）│
                                 │    ┌──────┬──────┬──────┐        │
                                 │    ▼      ▼      ▼      ▼        │
                                 │ pipelineA pipelineB pipelineC    │
                                 │    │      │      │               │
                                 └────┼──────┼──────┼───────────────┘
                                      ▼      ▼      ▼
                                   A 后端  B 后端  C 后端

  对比：每租户一个 Collector → 隔离强、资源开销大；共享 Collector → 运维简单、配置集中
```

### 自定义轮询 API vs OTLP：结论

当选择落在「让用户轮询自定义 API」与「让用户通过共享标准摄取」之间时，大多数面向开发者的现代平台都应选后者。只有当标准化不可行时，才应该采用自定义轮询 API。

OpenTelemetry 的统一协议保留丰富上下文、近乎实时地投递数据，并已在 Cloudflare、Heroku、Kuma 和 Keycloak 的云与自托管部署中经受规模化验证。此外，OpenTelemetry 独立于特定厂商，这意味着用户可以根据业务需要在可观测性后端之间自由切换，而不必完整翻修其遥测管道。

不过，采用 OpenTelemetry 并非没有成本：你的团队必须投入时间学习和实现 OpenTelemetry，并编写必要文档，指导用户和内部团队遵循最佳实践。

但考虑到 OTel 在可观测性领域日益上升的采用率——该项目最近[从 CNCF 毕业](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation-solidifying-status-as-the-de-facto-observability-standard/)——这笔前期投入会有回报：你平台上集成的工具会依赖 OpenTelemetry 来导出它们自己的遥测。

## 总结

总而言之，你不需要构建定制集成才能让用户把遥测导出到他们自己的后端。

如果你准备在应用中实现 OTel-native 导出，以下是关键的架构与设计步骤：

- 决定在 logs、traces 和 metrics 中支持哪些信号。理想情况下三者都应支持，但先从你的产品实际产生的内容开始。
- 用 OTLP 通过 OTel SDK 或 Collector 导出这些信号。同一套基于 push 的架构适用于三种信号。
- 让用户配置目的 endpoint 和可选的认证 headers。对于配置更复杂的团队，可以考虑按信号分别设置 endpoint。
- 允许用户启用或禁用单个信号，以控制数据量与成本。
- 记录你的 endpoint 格式（gRPC/HTTP）、必需 headers，以及每种信号的属性/schema 语义，让用户能放心地在自己的后端中依赖这些数据。
- 选择 Collector 拓扑：每个租户一个 Collector 以获得强隔离，或共享 Collector 配合按租户的 pipeline 以降低运维开销。
- 提供示例配置或环境变量片段，让用户能快速上手。

上面这些要点也概括了 Cloudflare（metrics 除外）、Heroku、Kuma 和 Keycloak 都遵循的黄金法则：**默认 push、保持厂商中立、把契约写清楚**。

从一开始就用开放标准为三种信号做设计，可以消除摩擦、降低工程开销，并让客户能够按自己的方式充分利用自己的数据。

<!-- 如果你已经在产品中实现了 OTel-native 导出，可以考虑
[把它加入 OpenTelemetry Integrations](https://opentelemetry.io/ecosystem/integrations/#how-to-add)。
这是向更广泛社区展示你工作的绝佳方式。 -->

> [!NOTE]
>
> **如果你是作为终端用户而非构建者读到这里：** 你不必等你的 SaaS 厂商自己开窍。
>
> 直接向他们要 OTLP 导出；这是一个合理且越来越常见的诉求，而现在你可以把本文发给他们！
