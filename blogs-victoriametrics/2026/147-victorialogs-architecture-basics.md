# VictoriaLogs 基础：你需要知道的一切，配示例与图示

> 原文标题：VictoriaLogs Basics: What You Need to Know, with Examples & Visuals
> 原文链接：https://victoriametrics.com/blog/victorialogs-architecture-basics/
> 发布日期：2026-01-14

---


## 核心要点

- 时间过滤，例如 _time:5m 表示最近 5 分钟
- 你针对聚合结果告警，例如“1 分钟内的错误日志数”、“5xx 占总请求的比例”、“错误最多的 top 路径”、“从日志字段计算出的 p99 延迟”
- 当 -storageDataPath 的可用空间低于 -storage.minFreeDiskSpaceBytes（默认 10MB）时，存储会切换到只读模式并拒绝新的写入
- 这个查询回答一个简单问题：哪些支付方式失败太频繁（失败率超过 2%）？
- 最后一行只保留高于 2% 的行

## 导读

本文覆盖了大家最常问到的约 80% 的 VictoriaLogs 概念与功能。更深入的细节与完整参考请见官方 [VictoriaLogs 文档](https://docs.victoriametrics.com/victorialogs/)。（全文分 6 个小节展开。）

---

这是系列文章的一部分：

1. [VictoriaLogs 实用摄入指南：message、time 与 streams](https://victoriametrics.com/blog/victorialogs-concepts-message-time-stream)
2. VictoriaLogs 基础：你需要知道的一切，配示例与图示

## 什么是 VictoriaLogs？

VictoriaLogs 是一个[资源占用低、速度快](https://docs.victoriametrics.com/victorialogs/#benchmarks)的轻量级、schemaless、零配置（单二进制）日志数据库。你可以立刻部署它来：

- 接收来自众多来源与格式的日志（Elasticsearch Bulk API、Loki、OpenTelemetry、Datadog、JSON Lines（`jsonline`）、Journald、Syslog……）
- 以压缩形式把日志存到磁盘，并设置 retention 让旧数据自动删除
- 在内置 Web UI（`vmui`）的 `/select/vmui/` 路径下查询与排查日志，无需额外配置
- 接入 Grafana 做仪表盘与可视化探索
- 通过 `vmalert` 接入告警（通常再配 Alertmanager 发送到 Slack、邮件等通知渠道）

VictoriaLogs 总览、摄入查询仪表盘与告警

### 单机与集群

你可以用[预编译二进制](https://docs.victoriametrics.com/victorialogs/quickstart/#pre-built-binaries)或在 Kubernetes 上通过 [Helm chart](https://docs.victoriametrics.com/helm/victoria-logs-single/) 部署 VictoriaLogs。这种默认部署模式通常称为**单机（single-node）** VictoriaLogs。

单机实例随可用资源（CPU、RAM、磁盘 I/O、磁盘空间）纵向扩展。它可以运行在拥有数百个 CPU 核心的服务器上，并且视负载与硬件情况，每天可摄入数 TB 日志。

如果单机 VictoriaLogs 达到了扩展性瓶颈（最常见的是磁盘 I/O 或磁盘空间），你可以切换到集群部署来进一步扩展。集群模式通过把系统拆成三种角色来实现水平扩展：写入（`vlinsert`）、查询（`vlselect`）与存储（`vlstorage`）：

```
┌─────────────────────────┐      ┌───────────────────────────┐
│ single-node             │      │ cluster                   │
│                         │      │                           │
│  victoria-logs          │      │  vlinsert ─┐              │
│   · ingest              │      │            ├─▶ vlstorage-1│
│   · query               │      │  vlselect ─┘   vlstorage-2│
│   · storage (local disk)│      │                           │
│                         │      │  (各角色可独立扩缩容)     │
└─────────────────────────┘      └───────────────────────────┘
```
这样你就可以用更多节点横向扩展，并行利用磁盘 I/O。这些组件也可以独立扩缩容。

这有助于澄清一个常见问题：为了复制与高可用，是否必须用集群模式？

不一定。VictoriaLogs 的集群模式不会在 `vlstorage` 节点之间自动复制数据。这与我们的指标方案 VictoriaMetrics 集群模式不同——后者的存储节点复制是内置的。VictoriaLogs 采用的是另一种做法：

```
        ┌──────────────┐        ┌───────────────────────┐
        │  vlagent     │───────▶│ VictoriaLogs target 1 │
        │ (ingest 侧   │        └───────────────────────┘
        │  复制同一批  │        ┌───────────────────────┐
        │  日志)       │───────▶│ VictoriaLogs target 2 │
        └──────────────┘        └───────────────────────┘
```

VictoriaLogs 通常通过在摄入层复制（例如用 `vlagent`）、把同一批日志发送给多个独立的 VictoriaLogs 目标来实现高可用——这些目标既可以是多台单机实例，也可以是多个彼此独立的集群。

最后一个很贴心的细节是：所有这些组件（无论单机还是集群模式）都是同一个可执行文件（`victoria-logs`）里的不同角色：

```
victoria-logs  (one binary)
├── single-node      →  ingest + query + storage
├── vlinsert         →  ingest gateway
├── vlselect         →  query gateway
└── vlstorage        →  storage node
```

> 💡 **译注**：`single-node` 并不对应某个 `-role` 参数——它就是不带 `-storageNode` 启动的默认形态，本地磁盘直接承担存储。而 `vlinsert`/`vlselect` 通过 `-storageNode` 把读写转发出去，`vlstorage` 则只负责本地 `-storageDataPath`。

因为在底层是同一个二进制，核心功能也是共享的。我们先从单机部署讲起，再深入集群模式。

VictoriaLogs 单机仪表盘见[这里](https://grafana.com/grafana/dashboards/22084)

## Retention

VictoriaLogs 开箱即用，默认值都很合理，所以你不需要任何必填 flag 就能启动它。但在生产环境，我们强烈建议针对你的负载检查并显式设置控制磁盘用量的那些 flag。

基于时间的 retention 由 `-retentionPeriod` flag 控制。默认 VictoriaLogs 保留 7 天数据（支持的最小值是 `1d`）。你可以用这个 flag 修改：

```
./victoria-logs -retentionPeriod=10d
```

底层上，VictoriaLogs 按天分区存储数据。每个日分区包含某个 UTC 日历日的日志（例如 UTC 时间 2025‑12‑12 的日志）。如果你不在 UTC 时区，一个本地日历日可能会跨越两个 UTC 日分区。

retention 生效时，VictoriaLogs 通过丢弃整个分区（而不是单条日志）来删除旧数据。实际表现就是先删除最旧的日分区/目录。相比尝试删除散落在许多文件中的单条日志，这通常更快也更可预测：

```
disk/
├── 2025-12-10/   ← 最旧，retention 先丢弃整个目录
├── 2025-12-11/   ← 接着丢弃
├── 2025-12-12/   ← 仍在 -retentionPeriod 范围内，保留
└── 2025-12-13/   ← 最新
```

如果你想加一道简单的安全网，避免日志无限增长，可以使用基于磁盘的 retention。以下 flag 只能**二选一**：

- `-retention.maxDiskSpaceUsageBytes`：按绝对大小限制存储（例如 `100GiB`）
- `-retention.maxDiskUsagePercent`：按磁盘百分比限制存储（例如 `80`）

达到设定上限时，VictoriaLogs 会自动优先删除最旧的数据。

```
# Disk-based retention (absolute limit: 100GiB)
./victoria-logs -retention.maxDiskSpaceUsageBytes=100GiB

# Disk-based retention (percent limit: 80%)
./victoria-logs -retention.maxDiskUsagePercent=80
```

你可以放心地把基于时间的 retention（`-retentionPeriod`）与基于磁盘的 retention（`-retention.maxDisk*`）组合使用。它们是分别检查的，任意一个都可能删除旧分区。

- 基于时间的 retention 会删除超过 `-retentionPeriod` 的日志，即使磁盘用量还低于 `-retention.maxDisk*` 限额。
- 基于磁盘的 retention 可以在磁盘用量高于设定限额时，更早地删除最旧的分区。

注意两个磁盘限额是互斥的。你可以设置 `-retention.maxDiskSpaceUsageBytes` 或 `-retention.maxDiskUsagePercent`，但不能同时设置两者。

## 查询语言

VictoriaLogs 会自动为你日志中出现的所有字段建立索引。这意味着你可以按摄入的任何 key/value 对进行搜索与过滤，无需事先规划 schema，也无需手动创建索引——即使不同日志行包含的字段集完全不同。

### 查询

LogsQL 是你在 VictoriaLogs 中搜索、过滤与聚合日志所用的查询语言。你可以立即在内置 Web UI 的 `http://<victoria-logs>:9428/select/vmui/` 里试用它。

也可以在 [VictoriaLogs Playground](https://play-vmlogs.victoriametrics.com) 上无需部署直接查询。

每个查询都由两部分组成：必填的 filter 与可选的 pipe：

- filter 描述要选出哪些日志。
- pipe 描述选出之后要对这些日志做什么。

```
filter (选择日志)                 pipe (处理结果)
┌────────────────────────┐        ┌───────────────────────────┐
│ _time:5m level:="error"│───────▶│ stats by (service) count()│   选中的日志交给 pipe
└────────────────────────┘        └───────────────────────────┘
```

LogsQL 查询总是以至少一个 filter 开头。filter 可以是：

- 自由文本搜索词（在日志 message 即 `_msg` 中搜索）
- 针对字段的结构化条件，例如 `status_code:~"5.."` 或 `service:="checkout"`
- 时间过滤，例如 `_time:5m` 表示最近 5 分钟
- stream 过滤，例如 `{app="api"}`（等价于 `_stream:{app="api"}`），它使用优化过的 stream 索引

你可以用 `AND`、`OR`、`NOT` 组合 filter。大多数情况下 `AND` 可以省略，所以可以写 `_time:5m level:="error"` 而不是 `_time:5m AND level:="error"`。

在 filter 把相关日志缩小到范围之后，pipe 让你对它们做变换与聚合。pipe 用 `|` 符号串联，从左到右执行，有点像 Unix 管道。

在上面的示例里，`|` 后面的部分是 `stats` pipe。这个 pipe 用于分析与聚合。为了方便，LogsQL 还为常见的 `stats` 查询提供了快捷写法。例如下面两者等价：

```
_time:5m level:="error" | stats count()
_time:5m level:="error" | count()
```

VictoriaLogs 的 filter 与 pipe 非常多，多到连贡献者都记不全。这是因为它们要覆盖从简单日志查找到复杂分析的各种需求，还包含用于排障、理解查询行为与性能的工具。你可以在 [LogsQL 文档](https://docs.victoriametrics.com/victorialogs/logsql/)中找到所有这些 filter 与 pipe。

下面这些实用示例展示了 LogsQL 的典型工作流：先缩小到关心的日志，再用 `stats` 汇总，最后对结果做后处理（例如计算比例或过滤输出）。

*这一节保持在高层次。这里的目标是介绍 LogsQL，细节我们会在后续文章中展开。*

这个查询回答一个简单问题：哪些支付方式失败太频繁（失败率超过 2%）？

```
event:="payment"
  | stats by (payment_method)
      count() as total,
      count() if (status:="failed") as failed
  | math failed * 100 / total as fail_pct
  | fail_pct:> 2
```

输出包含支付事件总数、失败事件数以及计算出的失败百分比。最后一行只保留高于 2% 的行。

这个查询通过找出失败登录超过 5 次的 (`user_id`, `ip`) 组合，帮你发现可能的暴力破解或撞库尝试：

```
event:="login" status:="failed"
  | stats by (user_id, ip)
      count() as failed_logins
  | failed_logins:> 5
```

这个查询适合安全审计：谁授予了 `admin` 或 `superuser`、授给了谁、授了多少次：

```
event:="role_changed" new_role:in("admin", "superuser")
  | stats by (actor, target_user, new_role) count() as changes
```

这个查询找出错误率高的服务。它按服务统计日志总数与错误日志数，换算成百分比，然后只保留高于 5% 的服务：

```
* | stats by (service)
    count() as total,
    count() if (log_level:="error") as errors
  | math errors * 100 / total as error_rate_pct
  | error_rate_pct:> 5
```

下面的查询按服务计算 p95 请求延迟，从而找出请求慢的服务：

```
* | stats by (service)
    quantile(0.95, request_duration_ms) as p95
  | p95:> 2000
```

有些字段在不同日志行之间的唯一值可能非常多。这被称为 high cardinality。例如 `trace_id` 通常每个请求都不同，而 `user_id` 与 `ip` 在真实系统中也可能有大量不同取值。

幸运的是，VictoriaLogs 对高基数（high-cardinality）字段值的处理非常好，因此把这些字段保留在日志中是可行的。这听起来简单，但会带来很大的优势。你可以从一张图或一条告警出发——它显示某处出问题了（例如支付失败在上升）——然后用同一份数据精确弄清到底发生了什么。你能看到哪个支付方式受影响、哪些用户被波及、涉及哪些 IP、以及哪些 trace 能端到端讲清完整故事。

你不需要事后重新设计 schema 或添加特殊索引规则。你只需查询已有的字段，因为 VictoriaLogs 会为所有字段建索引。

> 💡 **译注**：这与 Elasticsearch/Loki 的心智模型差别很大。ES 需要预先定义 mapping 与 index pattern，Loki 只索引 label 而把正文当纯文本扫描，VictoriaLogs 则对每条日志的所有字段建立倒排索引，所以 `user_id`、`trace_id` 这类高基数字段也能被高效过滤，不必为了性能把它们塞进 label。

Stream 字段与 cardinality

关键规则是不要用高基数字段作为 stream 字段。Stream 字段应当是某个来源稳定的标识，例如 host、instance、pod 或 container。如果你把 `trace_id`、`user_id` 或 `ip` 放进 stream 字段，VictoriaLogs 可能创建过多 stream，从而在摄入与查询时增加资源消耗。

### 可视化

很多查询（尤其是以 `| stats ...` 结尾的查询）会返回一张小的数字表，非常适合快速检查。
例如这个查询返回单个数字：最近 5 分钟出现了多少条错误日志：

```
> _time:5m level:="error" | stats count()

{"count(*)":"2090695"}
```

如果你想看它随时间如何变化，可以把结果按时间分桶。下面的查询看最近一小时，每 5 分钟桶返回一个点：

```
> _time:1h level:="error" | stats by (_time:5m) count()

{"_time":"2025-12-20T14:50:00Z","count(*)":"284"}
{"_time":"2025-12-20T14:45:00Z","count(*)":"3361"}
{"_time":"2025-12-20T14:40:00Z","count(*)":"3270"}
{"_time":"2025-12-20T14:35:00Z","count(*)":"3099"}
{"_time":"2025-12-20T14:30:00Z","count(*)":"3007"}
{"_time":"2025-12-20T14:25:00Z","count(*)":"3220"}
{"_time":"2025-12-20T14:20:00Z","count(*)":"3369"}
{"_time":"2025-12-20T14:15:00Z","count(*)":"3094"}
{"_time":"2025-12-20T14:10:00Z","count(*)":"3115"}
{"_time":"2025-12-20T14:05:00Z","count(*)":"3265"}
{"_time":"2025-12-20T14:00:00Z","count(*)":"3256"}
{"_time":"2025-12-20T13:55:00Z","count(*)":"3275"}
{"_time":"2025-12-20T13:50:00Z","count(*)":"2753"}
```

如果你通过 HTTP 端点 `/select/logsql/query` 执行这些查询，响应会以 JSON lines 流式返回（每行一个 JSON 对象）。这种格式便于查看，而且它实际上就是 [vmui](https://play-vmlogs.victoriametrics.com) 在你执行查询时底层使用的方式。

不过，Grafana 面板更适合使用专门的 Prometheus 兼容 stats API：

- Instant stats（`/select/logsql/stats_query`）：返回求值时刻的快照，类似 Prometheus 的 instant query。`vmalert` 的大多数常规告警使用它，因为每次求值只需要知道当前是否超过阈值。
- Range stats（`/select/logsql/stats_query_range`）：带 `step` 返回时间序列数据，类似 Prometheus 的 range query。`vmalert` 在回放/回填、或规则需要一串连续数据点时会用到它。

要在 Grafana 中可视化 LogsQL（Time series、Stat、Table 等面板），在 Grafana 数据源 provisioning 配置里添加 VictoriaLogs 数据源：

```
- name: VictoriaLogs
  type: victoriametrics-logs-datasource
  access: proxy
  url: http://victorialogs:9428
```

下图示意 vmalert 基于 VictoriaLogs 的告警链路：

```
┌────────────────────────────────┐
│ VictoriaLogs                   │
│  · 存日志                      │
│  · LogsQL 聚合出 stats         │
└────────────────────────────────┘
    │ /select/logsql/stats_query
    ▼
┌────────────────────────────────┐
│ vmalert                        │
│  · 读 rules YAML（type: vlogs）│
│  · 求值，判断 firing           │
└────────────────────────────────┘
    │ notify
    ▼
┌────────────────────────────────┐
│ Alertmanager                   │
│  · 路由与分组                  │
│  · Slack / 邮件                │
└────────────────────────────────┘
    │ recording rule 写回
    ▼
┌────────────────────────────────┐
│ VictoriaMetrics                │
│  · ALERTS                      │
│  · ALERTS_FOR_STATE            │
└────────────────────────────────┘
```
- VictoriaLogs（VL）：存储日志，并用 LogsQL 在日志上计算 stats。
- `vmalert`：读取规则 YAML 文件，周期性执行规则中的查询，判断告警是否处于 firing，并决定把 recording rule 的结果写到哪里。
- Alertmanager：接收来自 `vmalert` 的通知，并按自身配置路由到 Slack、邮件、PagerDuty 等。

在 `vmalert` 规则文件中，你可以设置 `type: vlogs`。这告诉 `vmalert`：`expr` 是 stats-query 风格的 LogsQL，因此查询必须包含 `| stats ...`（或其快捷写法）以产生数值输出：

```
groups:
  - name: vlogs
    type: vlogs
    interval: 1m
    rules:
      - alert: HasErrorLogs
        expr: |
          error
            | stats by (service) count() as errors
            | filter errors:>0
        for: 2m
        annotations:
          description: >
            Service {{$labels.service}} had {{$value}} error logs in the last 5 minutes.
```

这条规则检查最近 5 分钟内日志里是否出现 `error` 这个词，并按 `service` 分组。`vmalert` 每分钟求值一次（`interval: 1m`）。如果条件持续为真 2 分钟（`for: 2m`），告警就会触发，并按每个受影响的服务发送带当前错误数的通知（前提是你的日志包含 `service` 字段）。

把规则保存到文件之后，启动 `vmalert` 并指向 VictoriaLogs 与 Alertmanager：

```
./bin/vmalert \
  -rule=alert.rules \
  -datasource.url=http://victorialogs:9428 \
  -notifier.url=http://alertmanager:9093
```

可以这样理解：

- 你不会直接针对单条日志行告警。
- 你针对聚合结果告警，例如“1 分钟内的错误日志数”、“5xx 占总请求的比例”、“错误最多的 top 路径”、“从日志字段计算出的 p99 延迟”。
- 因为告警引擎比较的是数字（>、<、rate……），查询必须在 `stats` 内产生数值，例如 `count()`、`sum()`、`rate()`、`quantile()`。

底层上，`vmalert` 会向 instant stats API（`/select/logsql/stats_query`）发送 HTTP 请求，我们在 Grafana 可视化一节已经介绍过它。响应可以理解为：

```
{
  "status":"success",
  "data":{
    "resultType":"vector",
    "result":[
      {"metric":{"__name__":"errors","service":"checkout"},"value":[1736183100,"12"]},
      {"metric":{"__name__":"errors","service":"payments"},"value":[1736183100,"3"]}
    ]
  }
}
```

换成更易读的格式，它看起来像：

```
2026-01-06T17:05:00Z errors{service="checkout"} 12
2026-01-06T17:05:00Z errors{service="payments"} 3
```

基于日志的告警总是要回答一个问题：“在多大的时间窗口上统计日志？”

如果你在 `expr` 里写 `_time:5m`，你就显式选择了时间窗口。如果你的 `expr` 没有明确定义时间窗口，`vmalert` 会根据 group 的 `interval` 自动应用一个（它对最近一个 `interval` 的日志求值）。

例如，如果 group 的 `interval` 是 `1m`，那么每次求值时 `vmalert` 都对最近 1 分钟的日志执行查询。

不过，要让告警系统变得“完美”，你仍然需要 VictoriaMetrics（或任何其他 metrics 后端）。

当告警使用 `for: ...` 时，它的意思是“不要立即触发”，即条件必须在整个 `for` 时长内持续为真。为此，`vmalert` 必须记住告警首次进入 pending 状态的时间。

如果 `vmalert` 重启，这个计时器就会丢失（除非它被存到某处），于是 pending 时间会从零重新开始。这可能导致告警延迟，行为与你预期不符。这正是 metrics 后端能帮忙的地方：

```
vmalert ──write──▶ VictoriaMetrics
   ▲                   │
   │                   │  ALERTS
   └────restore────────┤  ALERTS_FOR_STATE
                       ▼
              for 计时器可恢复
```

有了 metrics 后端，`vmalert` 通过写入两条内置时间序列来持久化该状态：

- `ALERTS`，显示当前告警状态（pending 或 firing）。
- `ALERTS_FOR_STATE`，存储告警变为 active 时的 Unix 时间戳，使 `vmalert` 能在重启后恢复 `for` 计时器。

提个问题！

如果 VictoriaLogs 既能用图表与趋势帮你看清全局，又能下钻到具体用户与日志行看细节，那么什么时候该用 VictoriaMetrics 而不是 VictoriaLogs？

VictoriaLogs 的图表能力非常适合把日志变成数字，然后在需要细节时回查匹配的日志行。但 VictoriaLogs 不是 metrics 数据库。VictoriaMetrics 专门为高效存储时间序列、并在很长时间范围上快速查询而构建。它也是 `vmalert` 存储与恢复告警状态（包括 `for` 计时器）的地方。

一种常见做法是：在 VictoriaLogs 上用 LogsQL 算出你关心的指标，然后在 `vmalert` 中用 **recording rule**（下一节）把结果作为时间序列写入 VictoriaMetrics。

之后，仪表盘与告警读取已存储的时间序列，而不是每次刷新都扫描日志，同时 `vmalert` 能在重启之间保持告警行为稳定。

### Recording Rule

recording rule 是 `vmalert` 按计划运行的一类规则。它取查询的数值输出，转成时间序列，再把这些 sample 发送到 metrics 后端（通常是远程写入 VictoriaMetrics）。

与告警规则不同，recording rule 不产生 pending 或 firing 状态，也不发送通知。它只产生可复用的指标数据，供仪表盘使用或作为其他告警的输入。

recording rule 总是包含一个 record 名称（`record`）与一个表达式（`expr`）。你也可以附加额外的 label。record 名称会成为 `vmalert` 写入的 metric 名称：

```
groups:
  - name: vlogs-recording
    type: vlogs
    interval: 1m
    rules:
      - record: vlogs:path_requests:count
        expr: '* | stats by (path) count() as total'
```

用上面的规则，`vmalert` 每分钟执行一次 LogsQL stats 查询，统计每个 path 的日志数。结果会写成一个名为 `vlogs:path_requests:count` 的新指标。每个 `path` 变成自己的时间序列（`path=...`），值是该窗口内的日志数量。

对于 `type: vlogs`，`vmalert` 还会把 stats 列名保存在一个名为 `stats_result` 的 label 中。在这个例子里它是 `stats_result="total"`，因为查询用了 `count() as total`。

结果 label 会被保留下来以区分各条序列。例如，如果查询按 `path` 分组，那么每个 path 都成为新指标的一条独立序列：

```
vlogs:path_requests:count{path="/api/login",stats_result="total"} 120
vlogs:path_requests:count{path="/api/orders",stats_result="total"} 45
```

每次运行时，`vmalert` 会在特定时间戳上调用数据源求值表达式。这个时间戳不一定是“当前系统时间”，因为 `vmalert` 可能会为摄入延迟做调整，并对齐到 group 的 interval 以保持结果稳定。

一个实用的细节是：单个 `| stats ...` 查询可能返回多个数字，例如同时返回 `count()` 和多个 `quantile()` 值。这种情况下你会得到同一分组的多个时间序列，`stats_result` 帮你分辨每条序列代表哪个值。

> 💡 **译注**：recording rule 的价值在于把“每次查询都要扫日志”变成“扫一次、存成时序、之后查时序”。对周期性仪表盘和大范围回溯尤其明显——VictoriaMetrics 存储时序的压缩率与查询效率远高于反复对原始日志做聚合。

## VictoriaLogs 集群

在集群模式下，VictoriaLogs 以三种角色运行：写入（`vlinsert`）、查询（`vlselect`）与存储（`vlstorage`）。你可以独立部署并扩缩这些角色：

```
             ┌───────────────────────────────────────────┐
  shippers   │                                           │
 ┌────────┐  │  ┌────────────┐        ┌───────────────┐  │
 │vlagent │──┼─▶│  vlinsert  │───────▶│  vlstorage-1  │  │
 │Vector  │  │  └────────────┘        └───────────────┘  │
 │Fluent  │  │        │               ┌───────────────┐  │
 │OTel    │  │        │        ┌─────▶│  vlstorage-2  │  │
 └────────┘  │        │        │      └───────────────┘  │
             │  ┌────────────┐  │                        │
  Grafana ───┼─▶│  vlselect  │──┘                        │
  vmui       │  └────────────┘                           │
  vlogscli   │                                           │
             └───────────────────────────────────────────┘
```

这些角色仍然是同一个 `victoria-logs` 二进制，差别只在于启动方式。

如果你用 `-storageNode=...` 启动一个实例，它就不会在本地磁盘上打开存储（`-storageDataPath`）。相反，它把写入与读取转发给 `-storageNode` 中列出的存储节点，因此这个实例表现得就像写入与查询网关。

这意味着当单机部署不够用时，你不需要“迁移”到另一个产品。你可以把现有的单机 VictoriaLogs 保留为 `vlstorage-1`，再部署一个实例作为 `vlstorage-2`（使用它自己的 `-storageDataPath`），然后启动一个或多个网关实例，让 `-storageNode` 同时指向这两个存储节点：

```
step 1  victoria-logs -storageDataPath=/data1     →  vlstorage-1
step 2  victoria-logs -storageDataPath=/data2     →  vlstorage-2
step 3  victoria-logs -storageNode=vlstorage-1,vlstorage-2  →  vlinsert / vlselect 网关
```

换句话说，扩展到集群可能就是这么简单：增加更多存储节点，然后让写入与查询网关通过 `-storageNode` 指向它们。

通常你不会手工接这些，因为 Helm chart [victoria-logs-cluster](https://docs.victoriametrics.com/helm/victoria-logs-cluster/) 与 operator 资源 [VLCluster](https://docs.victoriametrics.com/operator/resources/vlcluster/) 会帮你处理这些 flag 与角色。

VictoriaLogs Cluster 仪表盘见[这里](https://grafana.com/grafana/dashboards/23274)

### 各组件

在集群中，`vlinsert` 是写入网关。日志采集器（vlagent、Vector、Fluent Bit、Promtail、OpenTelemetry collector 或自定义生产者）把数据发给 `vlinsert`。它对接入的日志做分片，并转发到 `vlstorage` 节点（通过内部端点 `/internal/insert`）。

```
 shippers ──▶ vlinsert ──┬──▶ vlstorage-1
                         ├──▶ vlstorage-2
                         └──▶ vlstorage-N     (按 stream 分片)
```

如果某个存储节点不可用，`vlinsert` 会临时停止向它发送数据，并把写入路由到其余存储节点。这可能会临时增加仍健康节点上的 CPU、RAM 与磁盘用量。

`vlstorage` 是唯一在磁盘上存储持久数据的角色。它负责写入数据、应用压缩、在后台合并 part，并执行 retention。

`vlselect` 是读取与查询网关。当用户打开 Grafana Explore、运行 `vlogscli`、调用查询 API 或使用 `vmui`（内置 Web UI）时，请求都会到达 `vlselect`。

```
 Grafana / vmui / vlogscli / HTTP API
                  │ 查询请求
                  ▼
┌──────────────────────┐
│ vlselect             │
│  · 只做协调，不存数据│
└──────────────────────┘
    │ fan-out 到各存储节点
    ├──▶ vlstorage-1
    ├──▶ vlstorage-2
    ├──▶ ...
    └──▶ vlstorage-N
                  │ 合并各节点结果
                  ▼
        返回客户端
```

它把查询 fan-out 到各存储节点，合并结果，再把响应返回给客户端。默认情况下，只要有任何存储节点不可用，查询就会报错失败。

```
 vlselect ──▶ vlstorage-1  ✓
          ──▶ vlstorage-2  ✗ (unavailable)
          ──▶ 默认：整个查询返回 error
```

允许部分响应

部分响应默认关闭，因此只要有任何 `vlstorage` 节点不可用，查询就会失败。
如果你想要部分结果，可以在单次请求中用 `allow_partial_response` 查询参数启用，或者在 `vlselect` 上用 `-search.allowPartialResponse` 设为默认值。
要最明确的行为，可以在查询本身里用 `options(allow_partial_response=true)`。它的优先级高于 flag 与查询参数。

### 路由与安全

虽然我们把 `vlinsert`、`vlselect` 与 `vlstorage` 当作不同角色来谈，但它们都是同一个 `victoria-logs` 二进制、用不同 flag 启动的。这意味着除非你加以限制，任何节点在技术上都能接受 `/insert/*` 或 `/select/*` 请求。

实际的差别在于节点的配置方式。存储节点不带 `-storageNode` 运行，因此它会在 `-storageDataPath` 打开本地存储并持久化日志。写入与查询网关带 `-storageNode` 运行，因此它们把读写转发给列出的存储节点，而不是在本地存数据。

为防止这些组件被意外使用，一种常见做法是使用支持严格路由的负载均衡器，例如 `vmauth`：

```
 clients ───────────▶┌──────────────────────────────┐
                     │          vmauth              │
                     │  （按路径严格路由）          │
                     └────┬───────────────────┬─────┘
                          │  /insert/.*       │  /select/.*
                          ▼                   ▼
                 ┌────────────────┐  ┌────────────────┐
                 │    vlinsert    │  │    vlselect    │
                 │   /insert/*    │  │   /select/*    │
                 └────────┬───────┘  └────────┬───────┘
                          │                   │
                          └─────────┬─────────┘
                                    ▼
                         ┌──────────────────────┐
                         │       vlstorage      │
                         │   仅集群内可达       │
                         └──────────────────────┘

  其余路径一律拒绝；vlstorage 从不直接对外暴露
```

但你需要理解端点模式：

- 公开 API 端点是给客户端用的：`/insert/*` 用于向 vlinsert 摄入，`/select/*` 用于查询
- 内部集群端点只用于组件间通信：`/internal/insert` 与 `/internal/select/*`。这些路径应当只在私有网络内可达，绝不能暴露到公网。

```
Public      /insert/*            → vlinsert
Public      /select/*            → vlselect
Internal    /internal/insert     → 仅集群内部
Internal    /internal/select/*   → 仅集群内部
```

下面是一个 `vmauth` 配置示例：

```
unauthorized_user:
  url_map:
    # Public querying API -> vlselect
    - src_paths:
        - "/select/.*"
      url_prefix:
        - "http://vlselect-1:9428"
        - "http://vlselect-2:9428"

    # Public ingestion API -> vlinsert
    - src_paths:
        - "/insert/.*"
      url_prefix:
        - "http://vlinsert:9428"
```

另一方面，`vlstorage` 应保持私有，只在集群内部可达。

VictoriaLogs 还提供了一些 flag，在路径前缀层面减少“走错路由”的流量：

- 对于查询角色（`vlselect`）：`-select.disable` 会同时禁用 `/select/*` 与 `/internal/select/*`，而 `-internalselect.disable` 只禁用 `/internal/select/*`。
- 对于写入角色（`vlinsert`）：`-insert.disable` 会同时禁用 `/insert/*` 与 `/internal/insert`，而 `-internalinsert.disable` 只禁用 `/internal/insert`。

```
vlselect   -select.disable            → 关掉 /select/*  与 /internal/select/*
           -internalselect.disable    → 只关掉 /internal/select/*

vlinsert   -insert.disable            → 关掉 /insert/*   与 /internal/insert
           -internalinsert.disable    → 只关掉 /internal/insert
```

## 其他功能

以下是你在真实系统中很可能会用到的几个额外功能：

#### 删除

当必须“撤销”某个错误时（例如密钥/PII 被不小心打进日志），Delete API 可以帮你移除已经摄入的日志。

该功能默认关闭，必须用 `-delete.enable` 启用。在集群中，内部删除端点也默认关闭，需要在 `vlselect` 上设置 `-internaldelete.enable`。

#### Live tailing

Live tailing 通过 `/select/logsql/tail` 实时流式接收新到达的日志（类似 `tail -f`，但用 LogsQL 过滤）。

你发送一次查询并保持 HTTP 连接打开，UI 或 CLI 随后会在新匹配的日志到达时收到它们。这对快速调试、验证一次发布、或盯住正在发生的事故都很有用。

#### 多租户（租户隔离）

多租户让你用一套 VictoriaLogs 部署（单机或集群）服务多个团队或环境，同时保持他们的日志彼此隔离。VictoriaLogs 在内部把每条摄入的日志分配给一个租户，租户由两个数字标识：

- `AccountID`：通常是团队或组织
- `ProjectID`：通常是该账号下的环境或项目

租户信息来自摄入与查询请求的 HTTP header。如果这些 header 缺失，VictoriaLogs 会使用默认租户 `AccountID=0` 与 `ProjectID=0`。实际含义是：

- 如果你用 `AccountID=10, ProjectID=1` 摄入日志，就必须用同样的租户 header 查询才能看到这些数据。
- 如果你不带租户 header 查询，就只能看到存储在默认租户（`0:0`）中的数据。

> 💡 **译注**：这与 VictoriaMetrics 集群版的 `AccountID`/`ProjectID` 语义一致，头部通常是 `AccountID` 与 `ProjectID`（vmauth 可以用 `-auth.httpHeader` 之类的方式从 token 映射）。排查“日志明明写进去了却查不到”时，第一件事就是核对租户 header。

#### 低磁盘保护

磁盘空间耗尽是把日志系统搞挂的最常见原因之一。当 `-storageDataPath` 的可用空间低于 `-storage.minFreeDiskSpaceBytes`（默认 `10MB`）时，存储会切换到只读模式并拒绝新的写入。这样在你去清理空间或扩容磁盘期间，已存储的日志仍然可查。

`/metrics` 端点会暴露 `vl_free_disk_space_bytes{path="..."}` 与 `vl_storage_is_read_only{path="..."}`。这些指标足以做简单告警，从而在摄入被阻塞之前就处理低磁盘状况。

## 关于我们

我们是 VictoriaMetrics，一支提供开源、高可扩展且成本高效的监控、日志与追踪方案的团队，全球用户信赖我们以降低其可观测性成本。更多细节请见 [VictoriaMetrics](https://docs.victoriametrics.com/)、[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 与 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)。

---

## 总结

**关键结论**

- 时间过滤，例如 _time:5m 表示最近 5 分钟
- 你针对聚合结果告警，例如“1 分钟内的错误日志数”、“5xx 占总请求的比例”、“错误最多的 top 路径”、“从日志字段计算出的 p99 延迟”
- 当 -storageDataPath 的可用空间低于 -storage.minFreeDiskSpaceBytes（默认 10MB）时，存储会切换到只读模式并拒绝新的写入

**行文脉络**

- 什么是 VictoriaLogs？
- Retention
- 查询语言
- VictoriaLogs 集群
- 其他功能
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
