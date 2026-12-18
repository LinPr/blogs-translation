# 用 VictoriaLogs Drilldown 找出支付为什么失败

> 原文标题：Finding Why Payments Fail with VictoriaLogs Drilldown
> 原文链接：https://victoriametrics.com/blog/finding-why-payments-fail-with-victorialogs-drilldown/
> 发布日期：2026-10-27

---


## 核心要点

- 只剩一行：payment，占过去一小时全部 warning 的 100%
- 它覆盖了 100% 的 warnings
- 例外是 service.version，它有两个：2.0.2 和 2.0.3
- 2.0.3 已经产生了大约两百条 warning 行
- Patterns 是从日志的 1/10 抽样 估算出来的

## 导读

Grafana 的 [Logs Drilldown](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/logs/) 是一种点选式的日志调查方式，不用写查询。Drilldown 让你按服务、label、pattern 或任何其他字段把日志拆开，一次点一下地缩小范围，直到问题出现在视野里。（全文分 7 个小节展开。）

---

它是一个强大的工具，但只能用于 Loki。所以我们把同样的体验做进了 VictoriaLogs 数据源。

我们很高兴地宣布，Grafana 的 VictoriaLogs 数据源现在随附 Drilldown 集成。它完全运行在 Grafana Explore 内部，不需要额外安装任何东西。

*Drilldown 自 VictoriaLogs 数据源 [v0.33.1](https://github.com/VictoriaMetrics/victorialogs-datasource/releases/tag/v0.33.1) 和 VictoriaLogs [v1.33.0](https://github.com/VictoriaMetrics/VictoriaLogs/releases/tag/v1.33.0) 起可用。*

这篇文章里，我们通过用 [VictoriaLogs Drilldown](https://docs.victoriametrics.com/victorialogs/integrations/grafana/#drilldown) 拆解一次支付事故来演示它怎么工作——**一条查询都不用写**。应用是 [OpenTelemetry demo](https://github.com/open-telemetry/opentelemetry-demo) 商店，它的日志被发送到 VictoriaLogs，而事故是用这个 demo 内建的某个 feature flag 故意制造的。调查过程本身是真的，每一张截图都来自那套环境。你也可以在 [VictoriaMetrics Grafana playground](https://play-grafana.victoriametrics.com/explore?schemaVersion=1&panes=%7B%226hn%22%3A%7B%22datasource%22%3A%22PD775F2863313E6C7%22%2C%22queries%22%3A%5B%7B%22refId%22%3A%22A%22%2C%22datasource%22%3A%7B%22type%22%3A%22victoriametrics-logs-datasource%22%2C%22uid%22%3A%22PD775F2863313E6C7%22%7D%2C%22expr%22%3A%22*%22%2C%22editorMode%22%3A%22code%22%2C%22queryType%22%3A%22instant%22%7D%5D%2C%22range%22%3A%7B%22from%22%3A%22now-1h%22%2C%22to%22%3A%22now%22%7D%2C%22panelsState%22%3A%7B%22logs%22%3A%7B%22sortOrder%22%3A%22Descending%22%2C%22columns%22%3A%5B%22Time%22%2C%22Line%22%5D%2C%22visualisationType%22%3A%22logs%22%2C%22labelFieldName%22%3A%22labels%22%7D%7D%2C%22compact%22%3Afalse%7D%7D&orgId=1) 上自己试一试。

## 打开 Drilldown

要打开 Drilldown，进入 **Explore**，选择 VictoriaLogs 数据源，把查询编辑器切到 **Code** 模式，然后点击编辑器工具栏上的 **Drilldown** 按钮。

Drilldown 从 Explore 的查询编辑器打开。这个按钮只在 Code 模式下出现。

Drilldown 主页面有一排标签页，每一种对应一种拆分日志的方式。**Services** 按服务分组，**Stream fields** 按日志存储时携带的 stream 字段分组，**Patterns** 按日志消息的模式分组。标签页旁边的 **+** 按钮可以为任意其他字段新增一个标签页，这样同一张表格也能为某个 namespace、某台主机或某个状态码构建出来。

第一个标签页 **Services** 按 `service.name` 字段列出每个服务，带有计数、占总量的比例，以及每行一个小图表。表格上方还有一个堆叠图，展示同样的体量随时间的变化。每行里的图表显示该服务的日志在这个时间范围内的分布，颜色代表日志级别：绿色是 info，黄色是 warning，红色是 error，蓝色是 debug。对于 OpenTelemetry 日志，级别由数据源的 [OpenTelemetry preset](https://docs.victoriametrics.com/victorialogs/integrations/grafana/#opentelemetry-preset) 设置。标签页上方的级别按钮可以按日志级别过滤表格。

图表看起来正常，没有尖峰，各行的黄色和红色也几乎没有。于是我们按 warning 和 error 过滤日志，看看究竟哪些服务有它们。

下图示意 Drilldown 在这个场景里提供的「逐层收窄」路径，每一步都不需要写查询：

```
  ┌───────────────────────────────────────────────────────────────┐
  │ 1. Services        → 按 service.name 分组，看谁的量/级别异常    │
  └───────────────────────────┬───────────────────────────────────┘
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │ 2. 级别按钮         → 只留 error / warning，缩小到 payment      │
  └───────────────────────────┬───────────────────────────────────┘
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │ 3. Stream fields   → 按 service.version 拆分，发现 2.0.3 才有   │
  └───────────────────────────┬───────────────────────────────────┘
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │ 4. Patterns        → 所有 warning 收敛成 1 条消息模式           │
  └───────────────────────────┬───────────────────────────────────┘
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │ 5. Logs (展开一行)  → err.stack 指向 charge.js:37 + loyalty=gold │
  └───────────────────────────┬───────────────────────────────────┘
                              ▼
                     Go to editor（等价查询）
```

> 💡 **译注**：Drilldown 的思路是「用数据自身的维度做导航树」。它不去猜你想问什么，而是先把日志按服务/流字段/模式摊开成可点击的表格，你每点一次就等价于往 LogsQL 查询里追加一个过滤条件。所以调查过程中虽然没有手写查询，最后点 **Go to editor** 时得到的是一个完整的、可复现的查询。

## 按级别和按服务过滤

我们点击标签页上方的 **error** 按钮。表格和图表现在只统计 error 级别的条目，而结果是零。我们再勾上 **warning**。只剩一行：`payment`，占过去一小时全部 warning 的 100%。图表显示它们大约在半小时前开始出现，在一分钟之内起量，而且一直没有停过。

带 error 和 warning 级别的日志

要看某个服务的细节，点击它那一行的 **Filter for** 图标。这会打开 Drilldown 的详情视图，只显示所选过滤条件的信息：一张按级别拆分的体量图，以及该选择的 logs、stream fields、其他字段和 patterns 几个标签页。

详情视图：这里的一切都与 payment 服务有关。

## Stream fields 与按字段拆分

是 payment 服务自己变了，还是它对别的什么做出反应？我们并不知道有没有发生过部署。级别过滤把所有不好的条目之外的东西都藏了起来，所以我们重新把 **error** 和 **warning** 关掉。图表重新填满正常流量，而 warnings 作为薄薄的一层黄色叠在上面，起始于同一分钟。

不带级别过滤的 **payment** 服务

我们打开 **Stream fields** 标签页。[Stream fields](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 是标识一条日志来自哪个应用实例的字段，VictoriaLogs 把每个实例的日志存成独立的 stream。对 OpenTelemetry 日志来说，扮演这个角色的是 resource attributes：`service.name`、`service.namespace`、`service.version` 以及其他。在整个一小时里，它们每个都只有一个值。例外是 `service.version`，它有两个：`2.0.2` 和 `2.0.3`。

我们点开 `service.version`，看到 warnings 只出现在新版本里，于是把这个版本加进过滤条件。

拆分结果给出了结论：旧版本从未告警，新版本会。

下图示意 stream 与 stream 字段的关系，以及为什么按 `service.version` 拆分就能定位到「部署」：

```
  一条日志
     │
     ├── stream 字段 (决定它属于哪条 stream)         ┌── _time
     │     service.name    = payment                 ├── _msg
     │     service.version = 2.0.3   ◀── 关键维度     ├── app.loyalty.level
     │     service.namespace = otel-demo             └── err.stack ...
     │
     ▼
  VictoriaLogs 按「stream 字段的完整组合」把日志分段存储:

  stream A: {service.name=payment, service.version=2.0.2, ...}  → 0 条 warning
  stream B: {service.name=payment, service.version=2.0.3, ...}  → ~150 条 warning

  所以 2.0.3 这个版本一被选中，warning 就 100% 命中
```

> 💡 **译注**：stream fields 是 VictoriaLogs 的核心概念——它们不是普通的「字段」，而是**分区键**。VictoriaLogs 会按 stream 字段的组合把日志切分成不同的 stream 分别存储与索引，所以按 stream 字段过滤非常快；反过来，如果把高基数的东西（比如 request ID）放进 stream 字段，就会造出海量 stream，代价很高。

## Patterns

2.0.3 已经产生了大约两百条 warning 行。我们重新打开 **warning**，这样选择范围就是新版本的 warnings、不含其他内容，然后打开 **Patterns** 标签页。它把只有数字、ID、时间戳之类不同、其余相同的日志消息归并成一行，带有计数和每个 pattern 的占比。这里所有 warnings 都塌缩成单独一行：

```
Payment request failed. Invalid token. app.loyalty.level=gold
```

它覆盖了 100% 的 warnings。计数显示 `~150`。Patterns 是从日志的 [1/10 抽样](https://docs.victoriametrics.com/victorialogs/logsql/#sample-pipe) 估算出来的。在一个很大的选择范围上按形状对每一行做分组会很慢，而抽样足以看出哪些 pattern 占主导，所以这个计数是近似值。点击某一行上的 **Filter for pattern** 会把该 pattern 加到过滤条件里，过滤后的视图会显示精确数字。

每一条 warning 消息都是同一个 pattern。`~` 标记表示这是来自抽样的估算值。

## 日志行

我们找到了最常见的 warning pattern。现在看看日志，弄明白是什么导致了失败。我们打开 **Logs** 标签页，点击任意一行把它展开。展开的条目列出这条日志的所有字段，字段上方的搜索框可以收窄列表：输入 `err` 就只剩错误相关的字段。

`err.stack` 精确指向 payment 服务里的那一行：`charge.js:37`，而消息点出了那个 trait：`app.loyalty.level=gold`。新版本会拒绝 loyalty 等级为 gold 的客户的支付 token，这就是为什么只有一部分用户看到了错误。

一条条目就够了。堆栈指向代码，消息点出了 loyalty 等级。

下图示意「模式 → 单条日志」的下降过程，以及最后从哪两个字段拿到结论：

```
  ~150 条 warning
        │  Patterns 归并（忽略数字/ID/时间戳）
        ▼
  1 个 pattern
  "Payment request failed. Invalid token. app.loyalty.level=gold"
        │  展开任意一条
        ▼
  ┌────────────────────────────────────────────────────────────┐
  │ _time             2026-10-27T..                            │
  │ _msg              Payment request failed. Invalid token.    │
  │ service.name      payment                                  │
  │ service.version   2.0.3                                    │
  │ app.loyalty.level gold              ◀── 触发条件             │
  │ err.stack         ... charge.js:37  ◀── 出问题的代码位置     │
  └────────────────────────────────────────────────────────────┘
```

## 回到编辑器

原因已经清楚了。为了在 Explore 里继续，我们点击 **Go to editor**：抽屉关闭，查询编辑器拿到同样的过滤条件，以 chip 形式呈现。

同样的选择现在变成了编辑器里的一个查询。

## 我们发现了什么

Payment 版本 2.0.3 会以「Invalid token」拒绝 gold 等级客户的扣款请求。其他等级的客户正常支付。下一步属于 payment 服务的负责人：回滚到 2.0.2，然后看着同一块 Drilldown 屏幕上的 warning 数量降到零。

我们全程没有手写查询就走到了这里：级别按钮指向了服务，stream fields 揭示了部署，patterns 显示出一条消息，而一行展开的日志点出了原因。

Drilldown 也在 [VictoriaMetrics Grafana playground](https://play-grafana.victoriametrics.com/explore?schemaVersion=1&panes=%7B%226hn%22%3A%7B%22datasource%22%3A%22PD775F2863313E6C7%22%2C%22queries%22%3A%5B%7B%22refId%22%3A%22A%22%2C%22datasource%22%3A%7B%22type%22%3A%22victoriametrics-logs-datasource%22%2C%22uid%22%3A%22PD775F2863313E6C7%22%7D%2C%22expr%22%3A%22*%22%2C%22editorMode%22%3A%22code%22%2C%22queryType%22%3A%22instant%22%7D%5D%2C%22range%22%3A%7B%22from%22%3A%22now-1h%22%2C%22to%22%3A%22now%22%7D%2C%22panelsState%22%3A%7B%22logs%22%3A%7B%22sortOrder%22%3A%22Descending%22%2C%22columns%22%3A%5B%22Time%22%2C%22Line%22%5D%2C%22visualisationType%22%3A%22logs%22%2C%22labelFieldName%22%3A%22labels%22%7D%7D%2C%22compact%22%3Afalse%7D%7D&orgId=1) 上启用了：打开 Explore，切到 Code 模式，点击 **Drilldown**，就能在实时数据上试用，不用安装任何东西。如果遇到什么问题，请到[数据源仓库](https://github.com/VictoriaMetrics/victorialogs-datasource) 开 issue。

- [VictoriaLogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [Grafana](https://victoriametrics.com/blog/tags/grafana/)
- [Drilldown](https://victoriametrics.com/blog/tags/drilldown/)
- [OpenTelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [Logs](https://victoriametrics.com/blog/tags/logs/)

---

## 总结

**关键结论**

- 只剩一行：payment，占过去一小时全部 warning 的 100%
- 它覆盖了 100% 的 warnings
- 例外是 service.version，它有两个：2.0.2 和 2.0.3

**行文脉络**

- 打开 Drilldown
- 按级别和按服务过滤
- Stream fields 与按字段拆分
- Patterns
- 日志行
- 回到编辑器
- 我们发现了什么

*（本段由正文结构与核心要点自动整理。）*
