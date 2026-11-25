# 版本化指标：hostmetrics 首发 Release Candidate 指标

> 原文标题：Versioned metrics: Shipping the first Release Candidate metrics in hostmetrics
> 原文链接：<https://opentelemetry.io/blog/2026/hostmetrics-process-scraper-rc/>
> 发布日期：2026-10-13

---

## 核心要点

- 这是 OTel 系统指标从 v0 迁移到 v1 的重要一步
- 从 RC 到 stable 预计还需约 6 个月的观察期
- 技术上较有看点的部分是两个配套机制

## 导读

OpenTelemetry Collector Contrib v0.160.0 为 hostmetrics receiver 的 process scraper 增加了输出 Release Candidate（RC）阶段的 process 语义约定指标的能力，这是迈向稳定 v1 之前的最后一个阶段。System SIG 为此投入了将近一年，我们认为 process 指标的状态已经不错——但 RC 之所以存在，正是为了让社区来证明这一点。如果你采集 process 指标，我们希望你试试新的版本化输出，并告诉我们哪里出问题了。（全文分 4 个小节展开。）

---

> 💡 **译注**：OpenTelemetry 的信号与约定有明确的成熟度阶梯：development → alpha → beta → release candidate（RC）→ stable。RC 是一个「冻结待验」的窗口期：定义不再大改，希望用户实际接入以暴露问题。对 hostmetrics 的 process scraper 来说，RC 意味着指标名、类型、属性已经按新的语义约定改完，但还需要真实世界的仪表盘和查询来验证。

## 为什么 hostmetrics receiver 的稳定化曾被阻塞

process scraper 的指标在 OpenTelemetry 语义约定中已经发生变化。向这些约定对齐意味着改动用户已经依赖的指标名、类型和属性，因此我们不能简单地在原地修改定义然后发个版本。

Collector 中处理行为变更的常用工具是 feature gate，但 gate 只能在已经存在的代码路径之间切换。我们需要的是：让某个指标的 legacy 定义与 RC 定义**同时存在于代码中**，并且能按指标逐个选择，从而让终端用户主动选择启用新指标。理想情况下，这件事还不应影响用户的配置 schema。

这个要求撞上了配置 schema `metadata.yaml`。该文件定义了 receiver 会发出哪些指标和属性，以及如何发出。hostmetrics receiver 的每个 scraper 都有这样一个文件，[mdatagen](https://github.com/open-telemetry/opentelemetry-collector/tree/62cdad2ea133239380b44d20d84eb26e114779b6/cmd/mdatagen?from_branch=main) 据此生成发射代码。当两个 `<metric>` 定义同名但在类型或属性上不同时，它们无法共存于同一个文件。

> 💡 **译注**：mdatagen 是 Collector 的代码生成器，读取各组件的 `metadata.yaml` 并产出 Go 侧的指标描述符、属性 schema 和自观测代码。它的 `metrics:` 块同时决定了两件事：组件发射什么，以及用户在 Collector 配置里能写什么（`metrics:` 下可按指标启停）。这就是为什么「两份 schema」会直接变成「两套用户配置」。

正如[版本化指标的 GitHub issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/45592) 中所讨论的，System SIG 最终落在两条不同的路径上：

1. 为 legacy 与 RC 指标使用两套不同的配置 schema。
2. 使用同一套配置 schema，同时容纳 legacy 与 RC 指标。

第一种做法把 legacy 和 RC 指标放进各自的 schema，绕开了命名冲突；但 `metadata.yaml` 里的 `metrics:` 块正是生成终端用户编写 Collector 配置所用 `metrics:` 块的来源。两份 schema 文件就意味着两个用户配置块，于是每个既有用户迟早都要改配置——要么在升级时改，要么在 legacy 块最终被移除时改。

第二种做法是让两份定义共存于一个文件，并更新 mdatagen 来处理名称冲突。这样用户零成本，组件维护者也只需维护一个 `metadata.yaml`，但代价是必须先修改 collector core 仓库中的 mdatagen 本身，scraper 的工作才能开始。

System SIG 选择了第二种：版本化指标，并由 feature gate 驱动迁移。本文余下部分，就是一个组件 codeowner 做这类迁移时的实际样貌。

## 为 mdatagen 增加版本化指标支持

为了给指标做版本化，我们为 mdatagen 增加了后缀支持，用 `@` 标记版本，例如 `<metric-name>@<version-number>`。之所以选 `@`，是因为它在 OTel 指标名中不合法，因此不可能与任何真实名称冲突。这个后缀只作为 `metadata.yaml` 中的 key 存在；它在发射时会被剥离，所以后端实际收到的指标名是 `process.cpu.utilization`，而不是 `process.cpu.utilization@v1`。

接着我们更新了 mdatagen 的 schema 文件 `metadata-schema.yaml`，它定义了组件的 `metadata.yaml` 可以使用哪些字段。我们在 metrics 部分新增了 `migration` 字段，用来描述从 legacy 指标到其版本化替代者的路径。

```yaml
metrics:
  # Optional: migration/aliasing information to support dual-schema emission.
  # When present, generated code will emit this metric and the target metric
  # according to the gates specified below.
  migration:
    # Required: target metric key in this metadata file to emit to during migration.
    to: string
    # Required: feature gates controlling emission. The referenced gates must be
    # declared under feature_gates below in this file.
    through_gates:
      # Required: when enabled, emission of the old (current) metric is disabled.
      disable_old: string
      # Required: when enabled, emission of the new (target) metric is enabled.
      enable_new: string
```

迁移路径通过 `through_gates` 定义用于迁移的 feature gate：`disable_old` 在启用时停用旧的 legacy 指标，`enable_new` 在启用时启用 RC 指标。下面是从 process scraper 的 [`metadata.yaml`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/47fd6d863a675e4e653418084645cccbc16aeb8b/receiver/hostmetricsreceiver/internal/scraper/processscraper/metadata.yaml?plain=1#L187) 中摘出的一段，展示了这种做法。

```yaml
process.cpu.utilization:
  enabled: false
  description: >-
    Percentage of total CPU time used by the process since last scrape,
    expressed as a value between 0 and 1. On the first scrape, no data point is
    emitted for this metric.
  unit: '1'
  stability: development
  gauge:
    value_type: double
  attributes: [state]
  migration:
    to: process.cpu.utilization@v1
    through_gates:
      disable_old: scraper.process.DontEmitV0SystemConventions
      enable_new: scraper.process.EmitV1SystemConventions

process.cpu.utilization@v1:
  enabled: false
  description: >-
    Difference in process.cpu.time since the last measurement, divided by the
    elapsed time and number of CPUs available to the process. On the first
    scrape, no data point is emitted for this metric.
  unit: '1'
  stability: beta
  gauge:
    value_type: double
  attributes: [cpu.mode]
```

> [!NOTE]
>
> 你可能会注意到这里的示例使用了 `stability: beta`。这是因为 mdatagen 没有为 RC 定义稳定性级别，所以这里用了 beta——beta 之后的下一个级别就是 stable。

接下来我们更新了模板以处理版本化指标。模板在 mdatagen 中用于定义生成的 Go 代码长什么样。这一步是为了确保当你有两个同名指标时（例如 `process.cpu.utilization` 与 `process.cpu.utilization@v1`）不会发生命名冲突。更新后，mdatagen 能为这两个不同指标各自生成代码而不冲突。这项工作在 Collector core 仓库中完成，见 [mdatagen 版本化指标的 PR](https://github.com/open-telemetry/opentelemetry-collector/pull/15309)。

最后，System SIG 定义了处理版本化指标时必须遵循的规则。归结起来就是处理「双重发布」期间的冲突，也就是当我们发出同名指标时会遇到的问题。这种情况会在同时发出 legacy 与 RC 指标时出现。为处理它，我们发布了一份 RFC，其中的规则见[语义约定 feature gate RFC](https://github.com/open-telemetry/opentelemetry-collector/blob/71f0462d5460ad3055201fd0f17658e56362d63a/docs/rfcs/semconv-feature-gates.md#handling-conflicts-during-double-publishing)。

- **属性不同**：如果指标名不变但某个属性被重命名，则发出单个指标，同时包含 v0 与 v1 的属性。例如，如果 `process.cpu.time` 在 v0 中使用 `process.owner`、在 v1 中使用 `process.owner.name`，则发出一个同时带这两个属性的指标。
- **指标类型不同**：如果指标名不变但类型改变（例如从 Gauge 变为 UpDownCounter），则发出单个使用 v1 类型的指标，实质上是让新约定优先。例如，如果 `system.memory.usage` 从 Gauge 变为 UpDownCounter，就以 UpDownCounter 发出。

这些规则会在你关闭 `disable_old` gate、并用 `enable_new` 启用 RC 指标时触发，因为此时允许同时发出 legacy 与 RC 指标。为遵循这些规则，mdatagen 也做了更新，让生成代码自动处理它们。在这种场景下，我们会打印一条 warning，告知终端用户 legacy 指标已被禁用、且两个属性都会在 RC 指标下发出。原因在于：如果 legacy 与最新指标同名，我们无法同时写出两者。上面的 YAML 即是示例——`process.cpu.utilization` 被版本化了，但它的属性发生了变化。

> 💡 **译注**：这里的取舍值得留意。合并属性意味着同一个数据点上会同时出现 `state`（v0）和 `cpu.mode`（v1）两个语义等价的属性，这是迁移期的临时形态——查询侧可以先切到新属性，等 legacy gate 关闭后再移除旧属性。类型变更则无法这样合并（一个 metric 只能是 Gauge 或 UpDownCounter 之一），因此只能保留新类型。

接下来，如果指标的类型发生了变化、而 legacy 与 RC 中的名字相同，我们同样会禁用 legacy 指标、只发出 RC 指标；这也会以 warning 记录。

在生成代码里处理 RFC 规则，把「遵守规则」的负担从组件维护者转移到了生成代码中，使从 legacy 到 RC 语义约定的迁移变得顺畅。

下图示意版本化指标从 metadata 到后端的流转：

```
  metadata.yaml：一个文件、两个 key
  ┌──────────────────────────────────────────────────────────────┐
  │ process.cpu.utilization            ← legacy（v0）            │
  │   migration.to: process.cpu.utilization@v1                   │
  │   through_gates.disable_old: DontEmitV0SystemConventions     │
  │   through_gates.enable_new:  EmitV1SystemConventions         │
  │ process.cpu.utilization@v1         ← RC（v1，beta）          │
  └──────────────────┬───────────────────────────────────────────┘
                     │
                     ▼
  ┌──────────────────────────────────────────────────────────┐
  │ 按两个 gate 的组合决定发 v0、发 v1，或两者同发           │
  │ 同名同类型 → 只发最新；同名不同类型 → 只发最新并告警     │
  └──────────────────────────────────────────────────────────┘
                     │   mdatagen 生成代码，出口处剥离 @v1 后缀
                     ▼
  后端收到：process.cpu.utilization
```

两个 gate 的各种组合对应的行为如下表：

```
┌────────────────────────────────┬──────────────────────────┬────────────────────────┐
│ disable_old ↓ / enable_new →   │ 关闭（默认）             │ 开启                   │
├────────────────────────────────┼──────────────────────────┼────────────────────────┤
│ 关闭（默认）                   │ 只发 legacy 指标         │ legacy + RC 同时发出   │
├────────────────────────────────┼──────────────────────────┼────────────────────────┤
│ 开启                           │ 什么都不发（配置错误）   │ 只发 RC 指标           │
└────────────────────────────────┴──────────────────────────┴────────────────────────┘
```

## RC 阶段的 process scraper

hostmetrics receiver 中的 process scraper 是第一个采用这套版本化指标方案的组件。首先，process 语义约定被提升为 release candidate，这一步在[这个 PR](https://github.com/open-telemetry/semantic-conventions/pull/3758) 中完成。

我们用 process scraper 的 `metadata.yaml` 中定义的迁移路径来定义 legacy 与 RC 的 feature gate。当 schema 更新为包含新的 release candidate 指标与属性之后，我们用更新后的 mdatagen 工具生成了新代码。这样就得到了正确的迁移路径。

以下指标与属性被更新并版本化：

| Legacy metric                   | RC metric                               | Unit change                     | Attribute change                                      |
| ------------------------------- | --------------------------------------- | ------------------------------- | ----------------------------------------------------- |
| `process.context_switches`      | `process.context_switches@v1`           | `{count}` → `{context_switch}`  | `context_switch_type` → `process.context_switch.type` |
| `process.cpu.time`              | `process.cpu.time@v1`                   | none                            | `state` → `cpu.mode`                                  |
| `process.cpu.utilization`       | `process.cpu.utilization@v1`            | none                            | `state` → `cpu.mode`                                  |
| `process.disk.io`               | `process.disk.io@v1`                    | none                            | `direction` → `disk.io.direction`                     |
| `process.handles`               | `process.windows.handle.count@v1`       | `{count}` → `{handle}`          | none                                                  |
| `process.open_file_descriptors` | `process.unix.file_descriptor.count@v1` | `{count}` → `{file_descriptor}` | none                                                  |
| `process.paging.faults`         | `process.paging.faults@v1`              | `{faults}` → `{fault}`          | `paging_fault_type` → `system.paging.fault.type`      |
| `process.threads`               | `process.thread.count@v1`               | `{threads}` → `{thread}`        | none                                                  |

下面是一份简单指南，说明如何从 process scraper 发出 legacy 或 RC 指标。首先我们需要一份针对 process scraper 的简单 collector 配置。在这个例子里，我们还启用了 `process.cpu.utilization`，用来演示：只要 legacy 指标被启用，用户的配置就不需要提到 RC 指标，RC 指标也会被发出。

```yaml
receivers:
  hostmetrics:
    collection_interval: 5s
    scrapers:
      process:
        metrics:
          process.cpu.utilization:
            enabled: true

exporters:
  debug:
    verbosity: detailed

service:
  pipelines:
    metrics:
      receivers: [hostmetrics]
      exporters: [debug]
```

接下来，要使用 RC 版 process scraper，我们必须提供用于发出 RC 指标的 feature gate。自 v0.160.0 起这是必需的，因为这些 feature gate 处于 alpha 阶段，意味着默认关闭：

```sh
./otelcontribcol<your-local-system-image> --config=<your-config>.yaml --feature-gates=scraper.process.EmitV1SystemConventions
```

scraper 运行起来后，请注意日志输出：

```text
[WARNING] Legacy metric `process.cpu.time` disabled: same emitted name as `process.cpu.time@v1` with different attributes; only latest will be emitted with combined attributes    {"resource": {"service.instance.id": "60c55fb8-c66b-4345-aef5-abb193e79a0d", "service.name": "otelcontribcol", "service.version": "0.161.0-dev"}, "otelcol.component.id": "hostmetrics", "otelcol.component.kind": "receiver", "otelcol.signal": "metrics", "scraper": "process", "legacy_attributes": ["state"], "latest_attributes": ["cpu.mode"]}
...
[WARNING] Legacy metric `process.cpu.utilization` disabled: same emitted name as `process.cpu.utilization@v1` with different attributes; only latest will be emitted with combined attributes    {"resource": {"service.instance.id": "60c55fb8-c66b-4345-aef5-abb193e79a0d", "service.name": "otelcontribcol", "service.version": "0.161.0-dev"}, "otelcol.component.id": "hostmetrics", "otelcol.component.kind": "receiver", "otelcol.signal": "metrics", "scraper": "process", "legacy_attributes": ["state"], "latest_attributes": ["cpu.mode"]}
...
[WARNING] Legacy metric `process.disk.io` disabled: same emitted name as `process.disk.io@v1` with different attributes; only latest will be emitted with combined attributes    {"resource": {"service.instance.id": "60c55fb8-c66b-4345-aef5-abb193e79a0d", "service.name": "otelcontribcol", "service.version": "0.161.0-dev"}, "otelcol.component.id": "hostmetrics", "otelcol.component.kind": "receiver", "otelcol.signal": "metrics", "scraper": "process", "legacy_attributes": ["direction"], "latest_attributes": ["disk.io.direction"]}
```

可以看到我们打印了三条 warning：一条针对 `process.cpu.time` 指标，一条针对 `process.cpu.utilization`，一条针对 `process.disk.io`。这是因为这些指标的 v1 版本与 legacy 版本相比属性不同。生成代码打印这条 warning，是为了表明由于上文 RFC 描述的双重发布问题，我们在内部只发出 RC 指标，而不发出 legacy 指标。

下面是实际的指标及其属性。请注意，用户的配置里并不需要提到 RC 指标 `process.cpu.utilization@v1`，但这里我们只发出了 RC 指标，因为 legacy 与 RC 指标同名而属性不同。在这个例子中，legacy 指标的属性是 `state`，RC 指标的属性是 `cpu.mode`。

```text
Metric #1
Descriptor:
     -> Name: process.cpu.utilization
     -> Description: Difference in process.cpu.time since the last measurement, divided by the elapsed time and number of CPUs available to the process. On the first scrape, no data point is emitted for this metric.
     -> Unit: 1
     -> DataType: Gauge
NumberDataPoints #0
Data point attributes:
     -> cpu.mode: Str(user)
     -> state: Str(user)
StartTimestamp: 2026-09-16 09:27:59.35 +0000 UTC
Timestamp: 2026-09-16 09:28:06.413091903 +0000 UTC
Value: 0.001253
NumberDataPoints #1
Data point attributes:
     -> cpu.mode: Str(system)
     -> state: Str(system)
StartTimestamp: 2026-09-16 09:27:59.35 +0000 UTC
Timestamp: 2026-09-16 09:28:06.413091903 +0000 UTC
Value: 0.001003
NumberDataPoints #2
Data point attributes:
     -> cpu.mode: Str(iowait)
     -> state: Str(wait)
```

版本化指标方案让我们得以不破坏用户的配置。如果你原本在配置里发出 `process.cpu.utilization`，那么只需使用 feature gate `scraper.process.EmitV1SystemConventions`，就能发出该指标最新的 RC 版本。

## 从 RC 走向 stable

process scraper 走向稳定的下一步是等待六个月。System SIG 希望社区试用 RC 阶段的 process scraper，这给终端用户时间来判断 RC 指标与属性是否会破坏他们的仪表盘。如果他们只发出 RC 指标，查询是否仍返回预期结果，仪表盘是否仍能正常渲染？在不能的地方，RC 期就是更新它们的窗口。你可以把任何反馈报告到 System SIG 的 Slack 频道 [#otel-system-metrics](https://cloud-native.slack.com/archives/C05CTFE9U4A?link-check=no&last-validated=2026-10-05)。

---

## 总结

**关键结论**

- 这是 OTel 系统指标从 v0 迁移到 v1 的重要一步
- 从 RC 到 stable 预计还需约 6 个月的观察期
- 技术上较有看点的部分是两个配套机制

**行文脉络**

- 为什么 hostmetrics receiver 的稳定化曾被阻塞
- 为 mdatagen 增加版本化指标支持
- RC 阶段的 process scraper
- 从 RC 走向 stable

*（本段由正文结构与核心要点自动整理。）*
