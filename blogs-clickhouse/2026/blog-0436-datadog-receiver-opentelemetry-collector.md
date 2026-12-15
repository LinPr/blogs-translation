# 用 OpenTelemetry Collector 迁移 Datadog 遥测

> 原文标题：Migrate Datadog telemetry with the OpenTelemetry Collector
> 原文链接：https://clickhouse.com/blog/datadog-receiver-opentelemetry-collector
> 发布日期：2026-07-21

---

## 核心要点

- 迁移可观测性平台不只是换存储：Datadog agent 和 SDK 可能已经铺在上千个应用、主机、虚拟机和 K8s pod 上，迁移一开始就得先做「替换全部埋点」这个大工程。
- 改造后的 Datadog receiver 让应用**继续用 Datadog SDK**、已部署的 agent 只需改配置指向 receiver，由 receiver 把 logs / traces / metrics 翻译成 OpenTelemetry 数据模型再走标准 Collector 管道。
- 迁移因此可以拆成两步：先只换后端做评估（用多 exporter 把同一份遥测并行发往 Datadog 与 ClickStack），确认收益后再决定要不要一并换成 OTel 埋点。
- ClickStack 是建在 ClickHouse 上的开源可观测性平台，在大规模日志与链路负载下可比 Datadog 成本效率高 **100 倍以上**；Clever 迁移后索引了全部日志、保留期从 3 天提到 **60 天**、压缩比 **10x**，可搜索日志量增加 **200 倍**而成本 **0% 增长**。
- receiver 这次补齐了五个实际缺口：日志记录结构与时间戳、severity 与资源属性映射、trace/span ID 关联（含 128 位 trace ID 重组）、结构化 JSON 日志解析（`decode_json_message` 默认开启）、以及支持 Datadog Agent 7.59+ 默认使用的 Zstandard 压缩。
- 边界要清楚：该 receiver 在上游仍是 **alpha** 组件，ClickStack 发行版里也需要 feature flag 才能启用；日志与链路已可推荐用于评估，**metrics 仍需进一步测试**，只支持 v1 / v2 的 metrics intake 端点。

## 导读

这篇文章解决的是「想换可观测性后端，但不想先重写全部埋点」这个现实问题。通常的迁移路径要求你把 Datadog SDK 换成 OpenTelemetry SDK、把 Datadog agent 换成 Collector，这本身就是一个跨团队、跨发布周期的大项目，很多团队在评估阶段就被这一步挡住了。文章介绍的路径是：保留应用里的 Datadog SDK，只把已部署 agent 的出口改成指向 Collector 上的 Datadog receiver，由它做协议与数据模型的翻译。更关键的是后半部分——作者详列了 receiver 之前为什么「不好用」：时间戳丢失导致日志落在 Unix 纪元、trace ID 无法与 OTel 侧关联、JSON 日志变成一坨不透明字符串、新版 agent 的 zstd 压缩直接被打回。这些坑决定了「能不能真的把 Datadog 数据当 OTel 数据用」。读完你能判断自己的场景是否已经可以迁（日志和链路可以，metrics 还早），以及怎么用双 exporter 做零风险评估。

---

## 更快开始一次 Datadog 迁移 {#a_faster_way_to_start_a_datadog_migration}

迁移一个可观测性平台，远不只是改变数据存储的位置。Datadog agent 和 SDK 可能已经部署在成千上万个应用、主机、虚拟机和 Kubernetes pod 上。在评估另一个后端之前先替换掉所有这些埋点，会让迁移一开始就变成一个庞大的项目。

随着 OpenTelemetry Collector 的 Datadog receiver 近期得到改进，应用可以继续使用现有的 Datadog SDK，而已经部署的 agent 可以重新配置，用 Datadog 原生协议把遥测发送给 receiver。receiver 会把日志、链路和指标翻译成 OpenTelemetry 数据模型，并让它们通过标准的 Collector 管道。

一旦进入这条管道，遥测就可以被过滤、变换、批处理，并导出到任何受支持的目的地。团队可以在评估另一个可观测性后端、或开始更大范围迁移的同时，继续运营自己已有的采集基础设施。

![Datadog agent 发往 OpenTelemetry Collector 中的 Datadog receiver](https://clickhouse.com/uploads/datadog_otel_jul2026_image6_eed07b574a.png)

本文将介绍 Datadog receiver 的这些改进，以及它们如何简化向 OpenTelemetry Collector 所支持目的地的迁移，并以 ClickStack 作为实战示例。

## 为什么团队会把遥测迁出 Datadog {#why_teams_move_telemetry_out_of_datadog}

对很多团队来说，把可观测性数据迁出 Datadog 的原因是成本。随着应用增长、越来越多的服务被埋点，日志和链路的量都在上升。到了一定规模，团队就只能在「花更多钱」和「少保留一些自己产生的遥测」之间做选择。

成本约束随后会塑造排查时你能拿到什么。团队可能会对链路采样、让日志不被索引、把指标做降采样汇总，或者缩短保留期。这些控制手段中的每一个，都在削减工程师需要弄清「到底发生了什么」时可以查询的上下文。

[ClickStack](https://clickhouse.com/clickstack) 提供了一个例子，说明换一种存储架构会如何改变这道算式。它是建在 ClickHouse 之上、开箱即用的开源可观测性平台，把 OpenTelemetry 原生的采集管道与一个专为日志、指标、链路打造的界面结合起来，提供搜索、看板、告警、链路浏览和 AI 辅助排查。对于大规模的日志与链路负载，ClickStack 的成本效率可以比 Datadog 高 100 倍以上。这让团队可以按自己的运维需求设定保留期，并把以后可能需要的那些事件留下来。

> 全保真遥测对 agentic 排查尤其有用。agent 无法对「在排查开始之前就已被丢弃」的事件做推理。它还需要足够的历史，用来把当前这次故障与此前的失败、行为变化和更长时间跨度的模式做对比。

Clever 的迁移说明了这个差别。它那 400 个服务和 200 个 AWS Lambda 函数每月产生约 150 TB 未压缩日志。使用 Datadog 时，Clever 只索引了其中 10% 的日志，并保留三天。把负载迁到 ClickHouse Cloud 之后，它索引了全部日志，把保留期提高到 60 天，并取得 10 倍的压缩比。它的工程师拿到的可搜索日志数据多了 200 倍，成本却没有增加。

> 「用 ClickHouse，我们看到的压缩比是 10 倍……这些日志对所有的工程师都很容易访问；他们不必去想该去 Grafana、Athena、Datadog 还是别的什么地方。而这一切的价格增幅是 0%。」
>
> Jake Gutierrez，Clever 高级软件工程师

## 更换可观测性平台的隐性成本 {#the_hidden_cost_of_changing_observability_platforms}

经济账可能很有说服力，但要达到那个状态看起来令人生畏。一个大型组织可能有数百个用 Datadog SDK 埋点的应用，以及数千个部署在主机、Kubernetes 集群和虚拟机上的 Datadog agent。要把这些换成基于 OpenTelemetry 的埋点和采集层，本身就可能成为一个大项目。

这不只是把一个 agent 换成另一个 agent。团队可能需要部署并配置 OpenTelemetry Collector、更新应用埋点、重建日志处理与路由规则，还要验证字段和关联关系在变更后依然完好。应用团队和基础设施团队往往按不同的发布节奏工作，这使得一次协同迁移很难快速完成。

对于已经决定统一到 OpenTelemetry 的团队，这些工作是值得的。对其他人来说，在平台迁移之外再承担这些工作可能太多了。团队也应当能够在做出这个承诺之前先评估新的可观测性平台。把采集层的迁移与平台的迁移分开，让他们可以快速评估平台，然后独立决定是采用 OpenTelemetry，还是继续使用现有的采集基础设施。

> 💡 **译注**：为什么「分两步走」比「一步到位」重要？埋点迁移的爆炸半径覆盖所有应用团队，而评估新后端只需要一两个网关层的改动。如果把两件事绑在一个项目里，评估就得排期等所有团队改完代码，风险与工期被同时放大；拆开之后，你可以在两周内用真实流量验证「新后端能不能省下 60% 的钱」，再决定是否为标准化 OTel 付出编队成本。这也解释了为什么 receiver 的成熟度值得关心——它是让第一步变便宜的那个零件。

## 在评估新栈的同时保留你的 Datadog agent {#keep_your_datadog_agents_while_you_evaluate_a_new_stack}

在典型的 OpenTelemetry 部署中，遥测会先被发送到 OpenTelemetry Collector，然后再存入目标数据存储或可观测性方案。Collector 接收来自 agent 模式 Collector（例如采集 Kubernetes 指标与日志的那些）的数据，或来自为应用埋点的 OpenTelemetry SDK 的数据。Collector 应用所需的过滤或变换、对事件做批处理，再把这些发送到目标目的地。

![典型的 OpenTelemetry Collector 部署](https://clickhouse.com/uploads/datadog_otel_jul2026_image8_c6ecef19ff.png)

> Collector 可以有多种部署方式。agent 模式的 Collector 可以运行在靠近应用或主机的位置，而集中式的 gateway Collector 通过 OTLP 接收来自许多 agent 的数据。在更大规模下，这一层 gateway 提供了一个集中管理处理、路由与批处理的地方。

[Datadog receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/datadogreceiver) 为这套架构增加了另一个输入。这个 receiver 已经加入 OpenTelemetry Collector Contrib 发行版有一段时间，它暴露一个端点，能够理解 Datadog agent 和 SDK 使用的协议；它把进来的 Datadog 载荷转换成 OpenTelemetry 数据模型，随后这些数据通过正常的 Collector 管道。

因此，现有的 Datadog agent 可以被重新配置，把日志和链路发送到运行在集中式 OpenTelemetry Collector 上的这个 receiver。应用可以继续使用现有的 Datadog SDK，已经部署在整个基础设施上的 agent 也保持原样。

![Datadog agent 改为指向集中式 Collector 上的 Datadog receiver](https://clickhouse.com/uploads/datadog_otel_jul2026_image5_8ebfe7a260.png)

一旦 Datadog 遥测进入 Collector 管道，它就可以被处理并导出到任何受支持的目的地。团队可以在更换存储与分析后端的同时，保留现有的 Datadog agent 和 SDK。这条路径可以一直作为他们的采集方式，也可以支撑他们逐步迁移到 OpenTelemetry 埋点。

同样的设置也让评估变得更简单。一条 Collector 管道可以配置多个 exporter，让团队把同一份遥测并行发送到现有平台和一个新目的地（例如 ClickStack）。他们可以在同一份数据上比较两个平台，然后再决定是否迁移。

![用多个 exporter 并行发往 Datadog 与 ClickStack](https://clickhouse.com/uploads/datadog_otel_jul2026_image3_67d0c982ce.png)

## 用 ClickStack 做的实战示例 {#worked_example_with_clickstack}

[视频：Datadog 遥测迁移演示](https://www.youtube.com/embed/i4wj8C8yqYw)

在下面的示例中，我们用 ClickStack 来展示如何把来自现有 Datadog agent 和 SDK 的遥测迁移到另一个可观测性后端。

为此，我们使用 OpenTelemetry Collector 的 ClickStack 发行版，发布为 `clickhouse/clickhouse-otel-collector`。我们维护这个发行版，其默认值针对 ClickHouse 做了优化，其中包含已配置为监听 8126 端口的 Datadog receiver。

ClickStack 用 HyperDX 界面中提供的 ingestion API key 来保护数据摄入。我们把这个值作为 API key 传给 Datadog agent/SDK，让 ClickStack Collector 在接受遥测之前先对它做认证。

下面这个示例展示了如何启动 Collector、配置 Datadog agent，并把日志和链路发送进 ClickStack。

这个演示将使用 [Hacker News 演示应用](https://github.com/ClickHouse/hn-news-analyzer)。如果你想跟着做，需要克隆 `datadog-instrumentation` 分支：

```bash
git clone --branch datadog-instrumentation https://github.com/ClickHouse/hn-news-analyzer.git
```

然后你需要按 [README 里的说明](https://github.com/ClickHouse/hn-news-analyzer/tree/datadog-instrumentation) 把这个应用跑起来。

![HackerNews Analyzer 应用界面截图](https://clickhouse.com/uploads/Hacker_News_Analyzer_Click_Stack_O_Tel_Demo_5_07pm_07_21_74690d468d.jpeg)

*HackerNews 应用的截图*

完成之后，用[一体化镜像](https://clickhouse.com/docs/use-cases/observability/clickstack/deployment/all-in-one)启动 ClickStack。这个镜像同时包含 ClickHouse、ClickStack 界面（HyperDX）以及 OpenTelemetry Collector 的 ClickStack 发行版：

```bash
docker run --name clickstack \
  -p 8080:8080 \
  -p 8123:8123 \
  -p 4317:4317 \
  -p 4318:4318 \
  -p 127.0.0.1:18126:8126 \
  -e ENABLE_DATADOG_RECEIVER=true \
clickhouse/clickstack-all-in-one:latest
```

这里我们把 Collector 容器上的 8126 端口映射到宿主机的 18126 端口。因此 Datadog receiver 可以通过 [http://127.0.0.1:18126](http://127.0.0.1:18126) 访问。我们还需要用环境变量 `ENABLE_DATADOG_RECEIVER` 启用 Datadog receiver。

下一步，我们[安装 Datadog agent](https://docs.datadoghq.com/agent/?tab=Host-based)。在 Mac 上可以运行下面这条命令：

```bash
DD_SITE="datadoghq.com" bash -c "$(curl -L https://install.datadoghq.com/scripts/install_mac_os.sh)"
```

下载完成之后，我们修改 `/opt/datadog-agent/etc/datadog.yaml`，把链路和日志发送到 ClickStack OTel collector。

```yaml
api_key: "<YOUR_CLICKSTACK_INGESTION_KEY>"

# Metrics destination
dd_url: "http://127.0.0.1:18126"

# ClickStack currently supports the Datadog v2 metrics intake.
use_v3_api:
  series:
    enabled: false

# Trace destination
apm_config:
  enabled: true
  apm_dd_url: "http://127.0.0.1:18126"

# Log destination
logs_enabled: true

logs_config:
  logs_dd_url: "http://127.0.0.1:18126"
  force_use_http: true

# These require Datadog's backend, which we aren't using, so we disable them.
remote_updates: false

remote_configuration:
  enabled: false
```

要拿到 API key，可以进入 ClickStack 界面，在左下角选中你的用户，进入 `Team Settings` > `API and Agents`，然后复制 `Ingestion API Key`。

![在 ClickStack 界面中复制 Ingestion API Key](https://clickhouse.com/uploads/Untitled_Design_1999x1130_4583d3d24f.png)

修改完配置之后，我们需要重启 Datadog agent：

```bash
sudo launchctl kickstart -k system/com.datadoghq.agen
```

然后我们就可以回到 ClickStack 界面，浏览由 Datadog agent 采集到的链路、日志和指标。

![在 ClickStack 中浏览 Datadog agent 上报的链路](https://clickhouse.com/uploads/datadog_otel_jul2026_image1_879224e089.png)

![在 ClickStack 中浏览 Datadog agent 上报的日志](https://clickhouse.com/uploads/datadog_otel_jul2026_image2_84a4edc6ed.png)

![在 ClickStack 中浏览 Datadog agent 上报的指标](https://clickhouse.com/uploads/datadog_otel_jul2026_image4_aad8fadc5a.png)

{{< figure src="/images/posts/clickhouse/blog-0436-datadog-receiver-opentelemetry-collector/01-flow.svg" caption="迁移链路：Datadog agent 用原生协议把遥测发到 Collector 上的 Datadog receiver，receiver 翻译成 OpenTelemetry 数据模型后进入标准管道，最终导出到 ClickStack（ClickHouse）。应用埋点无需改动。" >}}

## 贡献改进 {#contributing_improvements}

当我们用真实的 Datadog 迁移负载去评估现有 receiver 时，发现了几处影响日志和链路的缺口。大部分工作集中在把 Datadog 载荷翻译成正确的 OpenTelemetry 表示，好让下游系统能够解释、关联和查询这些数据，而不需要任何 Datadog 专有逻辑。

这些改进包括：

- **正确的 OpenTelemetry 日志记录。** 此前字段被写成字符串属性，日志时间戳没有被设置，导致记录出现在 Unix 纪元。现在 receiver 会把 Datadog 的毫秒时间戳转换成纳秒，并填充 OpenTelemetry 的 timestamp、observed timestamp、body、severity 和 resource 字段。
- **资源属性与 severity。** `info`、`warn`、`error` 这类 Datadog 状态现在会映射到对应的 OpenTelemetry `SeverityNumber` 和 `SeverityText`。主机名、服务名、环境，以及已知的容器、云和 Kubernetes 标签会被提升为标准资源属性。日志随后按资源分组。
- **链路与日志关联。** `dd.trace_id` 和 `dd.span_id` 字段现在会填充到 OpenTelemetry 记录真正的 trace ID 和 span ID 中。receiver 还会从 Datadog 拆分表示中重建完整的 128 位 trace ID。这一行为默认启用，使来自 Datadog 的日志和 span 能与用 OpenTelemetry 埋点的服务关联起来。
- **结构化 JSON 日志。** Datadog agent 会把应用的 JSON 日志作为一个不透明字符串转发，因为 JSON 预处理通常发生在 Datadog 后端。receiver 现在提供一个默认开启的 `decode_json_message` 选项，在 Collector 内完成这项处理。它会提取 body、时间戳、severity、trace 标识、资源字段以及其余日志属性。
- **与当前 Datadog agent 兼容。** Datadog Agent 7.59 及更高版本默认用 Zstandard 压缩 HTTP 载荷。receiver 现在在 gzip 之外也支持 Zstandard，让当前版本的 agent 能正常连接，而不会因为压缩方式被打回。

这些变更合在一起，让一个 Datadog agent 把相互关联的、OpenTelemetry 原生的日志、指标和链路发送到 OpenTelemetry Collector。

我们已把更新后的 receiver 包含在 ClickStack 的 OpenTelemetry Collector 发行版中。上述所有改进也都贡献给了上游 OpenTelemetry Collector Contrib 项目，因此任何使用标准 Contrib 发行版的人都可以用到。

## 今天就能迁什么 {#what_you_can_migrate_today}

Datadog receiver 在 OpenTelemetry Collector Contrib 中仍是 alpha 组件，因此在 ClickStack Collector 发行版里也被标记为实验性——需要打开 feature flag 才能启用。在我们推荐把它作为大规模生产迁移的基础之前，仍有工作要做。

我们已经用日志和链路负载对更新后的 receiver 做了大量测试，可以放心推荐用它来评估 ClickStack；但指标还需要进一步测试与开发。receiver 目前支持 Datadog 的 v1 和 v2 metrics intake 端点。使用更新协议版本的 agent 部署，必须显式配置为通过受支持的端点发送指标。我们计划通过上游 OpenTelemetry 项目继续改进这一覆盖范围。

就目前而言，当你的应用已经在用 Datadog SDK、或者你的基础设施上跑着 Datadog agent 时，这个 receiver 提供了一条快速评估 ClickStack 或其他可观测性平台的路径。一条 Collector 管道可以把同样的日志和链路同时发给 Datadog 和正在评估的平台，让两条遥测管道并行运行。团队可以在现有 Datadog 管道保持不变的情况下，验证自己的数据在新平台中如何被呈现与查询，然后再决定是否推进更大范围的迁移。如果评估显示出明确收益，同一套架构也可以支撑渐进式迁移：保留现有的 Datadog 埋点，同时让各个服务逐步转向 OpenTelemetry。

## 结论 {#conclusion}

有了这些改进，我们认为 Datadog receiver 已经可以在各类可观测性平台上更广泛地使用。我们很高兴把它提供在 ClickStack 的 OpenTelemetry Collector 发行版中，也已把改动贡献到上游，供使用标准 Contrib 发行版的用户使用。

---

## 立即上手

想看看 ClickHouse 在你的数据上跑得怎么样？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1356-get-started-today-sign-up&utm_blogctaid=1356)

---

## 总结

- **迁移动机的排序很重要**：绝大多数团队先被成本逼走，才考虑协议标准化。文章把「换后端」与「换埋点」明确拆成两件事，让成本收益可以先被验证。
- **receiver 是协议翻译层，不是数据源**：它把 Datadog 原生载荷转成 OTel 数据模型后立刻交出控制权，后续的过滤、变换、批处理和路由都发生在标准 Collector 管道里，因此能直接复用你已有的 processor/exporter 配置。
- **「能收到」和「能用」是两回事**：时间戳落到 Unix 纪元、severity 缺失、trace ID 无法关联、JSON 日志变成不透明字符串——这些曾经让迁过去的数据无法用于真正排查。这次改进的重点全在语义保真，而不是吞吐。
- **兼容性坑在压缩**：Datadog Agent 7.59+ 默认 zstd，旧 receiver 只认 gzip，新版 agent 会直接被拒。跨版本升级时可复现的「迁移后没数据」往往就是这一条。
- **双 exporter 是零风险评估的关键手法**：同一份遥测并行发往 Datadog 与新平台，用同一批真实数据做对照，比造压测数据可信得多。
- **当前可用边界**：日志与链路可用于评估甚至渐进迁移，metrics 只支持 v1/v2 intake 端点、仍需更多测试，且组件在上游是 alpha、在 ClickStack 里需要 feature flag。
