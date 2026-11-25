# 在 Grafana Cloud Logs 中用全文搜索更快找到关键日志行

> 原文标题：Find the log line that matters faster with full-text search in Grafana Cloud Logs
> 原文链接：https://grafana.com/blog/find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs/
> 发布日期：2026-11-17

---

## 核心要点

- Grafana Cloud Logs 的全文搜索（full-text search）已正式 GA，基于 2026 年 4 月收购的 Logline 技术，为 Loki 增加专用二级索引。
- 在 Grafana Cloud 规模下，现有能力的索引开销约为计算 **+10%**、存储 **+10%**，大部分被「少读数据省下的查询算力」抵消。
- DATEV eG 实测：同一批新写入日志从「3 分钟处理近 1 TB」变为「3 秒内处理约 100 GB」，参与搜索的日志量下降 **80–90%**。
- 加速覆盖 `|=` 精确串匹配、`|~` 字面量正则（含 `(?i)`）、结构化元数据/标签过滤，以及 JSON 解析后的字段过滤。
- 使用零成本迁移：不改摄取管道、不重设标签、不学新查询语言，仍是原来的 LogQL；旧的超时查询现在秒级返回。

## 导读

Loki 只索引 label、不索引日志内容的经典设计把存储成本压得很低，但也留下一个长期痛点：找个一次性的 request ID 或 trace ID，往往要把整段时间窗内的 chunk 全读一遍。Grafana Cloud Logs 新增的全文搜索用一层二级索引回答「哪块数据里可能包含这个字面量」，从而把扫描范围裁掉大半。这篇文章交代了它的成本账、支持哪些 LogQL 写法，以及三条真实的使用场景。读完之后你能判断：哪些查询会自动走快路径，哪些高级正则仍然不被支持。

---

一张带着交易 ID 的支持工单进来了。答案就在日志里，但你不知道是哪个服务打的、哪个 pod 处理的、哪一天发生的。于是你写下每次都会写的那条查询 `{service="payments"} |= "txn-123456"`，把时间范围拉到最近两周，然后等。接着查询超时了。

[Loki](https://grafana.com/oss/loki/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text) 最初就建立在一个简单想法上：索引 label，不索引日志内容，把压缩后的日志廉价地放进对象存储。这个设计让存储成本低、运维轻，也正是随着日志量增长，团队持续选择 Loki 以及由 Loki 驱动的全托管日志聚合系统 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text) 的原因。对大多数查询来说，这个模型运转得很好。但当你搜索一个高度唯一的值——比如 request ID、job ID、user ID 或 device ID——label 能缩小搜索范围的程度是有上限的。Loki 仍然要读大量原始日志数据，才能找到那几行匹配结果。到了 TB 乃至 PB 规模，这个过程既慢又贵。

为了解决这个问题，我们为 Grafana Cloud Logs 构建了全文搜索，它基于 Grafana Labs [在 2026 年 4 月收购的 Logline 技术](https://grafana.com/blog/grafana-labs-acquires-logline/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)。全文搜索现在已在 Grafana Cloud Logs 中正式可用（GA），它为 Loki 增加了一个专用二级索引，让你能在横跨数周的日志里秒级找到特定日志行，而不必做全量扫描。你可以直接跳到那个真正重要的 transaction ID、user ID 或错误上，缩短定位时间。

> 「启用 Logline 之后，我们对新提交日志跑的第一次查询，改进就非常明显，」DATEV eG 的 OpenTelemetry & Grafana Cloud 管理员 Timo Kirzdörfer 说。「我们从 3 分钟处理近 1 TB 日志，变成 3 秒内处理约 100 GB。这意味着针对新提交日志所要搜索的日志量下降了 80–90%，而且结果是立刻就能看到的。」

这篇文章会展开讲全文搜索如何加速日志调查。你也可以在下面的 ObservabilityCON 2026 演讲里了解更多。

## 为什么只靠 label 走不远

历史上，Loki 只索引 label，然后扫描所选 stream 里的每一行。当选择器和时间范围本身就很窄时，这很快。若要用一个宽选择器在大时间窗里搜单个 request ID，就意味着要读完所有这些行。如果你在大规模上跑过 Loki，大概用过下面某一种技巧来避开这次扫描：

- **把完整或部分 ID 放进 label。** 这看起来是显而易见的解法，但会制造高基数。request ID 和 user ID 会产生太多唯一 stream，摄取和查询性能都会受损，最终撞上配置的限制。Loki 的[基数（cardinality）指引](https://grafana.com/docs/loki/latest/get-started/labels/cardinality/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)反对这么做，是有充分理由的。
- **缩短时间范围去猜。** 如果你大致知道事情发生在什么时候，这办法可行。但在事故处理中，或者面对几天后才进来的工单，你通常并不知道。
- **把一部分日志送到独立的全文索引系统。** 这意味着要多跑一套系统、为索引每个字段付费，还要让工程师在调查中途切换工具。

全文搜索消除了这个取舍。二级索引告诉 Loki 哪些数据可能包含某个字面量，于是 Loki 只读那部分数据、跳过其余部分。这对一条查询要扫描多少数据、要多快返回，差别很大。

而且它没有传统倒排索引那样的开销。在 Grafana Cloud 规模下、以当前能力而言，其背后的 Logline 技术只增加约 10% 的计算成本和 10% 的存储成本。这部分成本在很大程度上被 Loki 因少读数据而省下的查询算力抵消。

Loki 也依然保持 schemaless。你保留自己的 label 和摄取管道——不管用的是 [Alloy](https://grafana.com/docs/alloy/latest/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)、[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)，还是其他受支持的客户端——也继续写 [LogQL](https://grafana.com/docs/loki/latest/query/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)。对于[受支持的查询](https://grafana.com/docs/grafana-cloud/send-data/logs/niah/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text#supported-queries)，过去会超时的搜索现在能在数秒甚至更短时间内返回。

{{< figure src="/images/posts/grafana/2054-find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs/01-index-pruning.svg"
    caption="同一个 |= 查询的两条执行路径：传统 Loki 读完整个时间窗的 chunk 再逐行过滤；有二级索引后先裁掉「不可能包含该字面量」的 chunk，只对候选数据做逐行过滤。" >}}

> 💡 **译注**：这里是全文搜索成本能压得住的关键。**倒排索引（inverted index）是把「词 → 出现位置」全量物化**，代价随日志总量线性增长，而且日志这种文本天然高熵（trace ID、时间戳、随机串），索引体积很快超过数据本身，这也是「把日志再灌一套 ES」方案贵得离谱的根本原因。而文中这层索引只回答一个是/否问题：**这块数据里有没有这个字面量**。它不需要保存每个 token 的去向，只需要给每块数据一份可裁剪的摘要，因此体积是个位数的百分比，查询时也只需据此跳过整块数据、再对剩下的块做原来的逐行过滤。换句话说，它买到的不是「不扫描」，而是「少扫描」——但足够把 TB 级全扫变成 GB 级局部扫。也正因如此，支持范围只覆盖字面量与字面量正则，复杂正则构造仍然要退回全扫。

## 用全文搜索更快得到答案

全文搜索会加速几类用于「大海捞针」式查找的 LogQL 模式：

- **精确字符串匹配**，用 `|=`。
- **字面量正则搜索**，用 `|~`，包括大小写敏感搜索和用 `(?i)` 做的大小写不敏感搜索。
- **针对结构化元数据和标签属性的 label 过滤表达式**，例如 `| transaction_id="12345"`。
- **解析器之后的字面量表达式**，作用于已提取的属性，例如 `| json | transaction_id="12345"`。

部分高级正则构造不受支持，细节见[全文搜索文档](https://grafana.com/docs/grafana-cloud/send-data/logs/niah/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)。

上面这些模式支撑起从「追一个 transaction ID」到「揪出一个间歇性错误」的各类调查。下面是更快的查找如何帮助工程师和 AI agent 顺着线索走下去。

### 跨数周日志追踪一个 ID

大多数大海捞针式的搜索都从单个标识符开始：来自支持工单的 customer ID、来自支付告警的失败交易，或者从某个慢 span 上抄下来的 trace ID。

有了全文搜索，你原本就在用的行过滤就是快路径：

```
{service="payments"} |= "txn-123456"
```

Loki 不必再读取 stream 选择器在整个时间范围内命中的每一个 chunk。索引会把它送到可能包含 `txn-123456` 的数据上。你可以用更宽的选择器搜索更大的时间范围，结果依然快到足以让你保持专注。

值班轮换上的任何人都能粘贴一个 ID、设一个很长的时间范围，然后拿到答案。你不再需要一位 Loki 专家来把这条查询变得高效。

### 揪出罕见且间歇性的错误

有些最难查的事故从来不会出现在仪表盘上。一个错误每天在几台主机上出现几次，唯一的证据就是埋在日志里的某个特定字符串。

全文搜索加速字面量和大小写不敏感搜索，所以你可以跨服务去找罕见错误，而不必事先知道它会出现在哪里：

```
{service="api"} |~ "(?i)webhook signature mismatch"
```

你也可以组合多个字面量来收窄结果，同时仍然留在快路径上：

```
{service="api"} |= "txn-123456" |~ "(?i)webhook signature mismatch"
```

你能更快找到某个间歇性故障的第一次出现，从而更容易把这次故障与一次部署、一个依赖或某个具体客户关联起来。

### 加速 AI 驱动的调查

随着 AI agent 承担更多调查工作，快速查找变得更重要。AI 驱动的调查往往连续跑很多条查询：agent 验证一个假设，搜索一个 ID，跟着它进入另一个服务，然后再搜一次。

更快的大海捞针式查询意味着每一步都更早返回，调查也就持续向前推进。

## 开始使用

如果你在用 Grafana Cloud Logs，全文搜索现在即可使用，且不额外收费。你不需要改动摄取、重新设计 label，也不需要学习新的查询语言。

在[你的 stack 中试用全文搜索](https://grafana.com/launch/explore?schemaVersion=1&panes=%7B%222go%22%3A%7B%22datasource%22%3A%22grafanacloud-logs%22%2C%22queries%22%3A%5B%7B%22refId%22%3A%22A%22%2C%22expr%22%3A%22%22%2C%22queryType%22%3A%22range%22%2C%22datasource%22%3A%7B%22type%22%3A%22loki%22%2C%22uid%22%3A%22grafanacloud-logs%22%7D%2C%22editorMode%22%3A%22builder%22%2C%22direction%22%3A%22backward%22%7D%5D%2C%22range%22%3A%7B%22from%22%3A%22now-1h%22%2C%22to%22%3A%22now%22%7D%2C%22compact%22%3Afalse%7D%7D&pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)，或者今天就[创建一个免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)开始。

要跑第一次搜索：

1. 在 Grafana Cloud stack 中打开 **Explore**，选择你的 Grafana Cloud Logs 数据源。
2. 选一个 stream 选择器，为你平时会搜的值加一条行过滤，比如 request ID、customer ID 或错误字符串。
3. 设一个比平时敢用的更长的时间范围，比如最近几天或几周，然后运行查询。

受支持的查询模式与最佳实践见[全文搜索文档](https://grafana.com/docs/grafana-cloud/send-data/logs/niah/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)。

更快的搜索是我们帮助团队从日志中获得更多价值的方式之一。在 ObservabilityCON 2026 上，我们还公布了 [Adaptive Logs 更新](https://grafana.com/blog/observabilitycon-2026-announcements/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text#keep-only-the-data-worth-paying-for-adaptive-telemetry-updates)，让你对存储成本有更多控制。想了解更多，可以看这次活动的[点播演讲](https://grafana.com/events/observabilitycon/2026/agenda/building-grafana-cloud-for-next-generation-cost-efficiency-and-scale/?pg=find-the-log-line-that-matters-faster-with-full-text-search-in-grafana-cloud-logs&plcmt=in-text)。

---

## 总结

- **它解决的是「高基数唯一值」这一类查询**：request ID、trace ID、user ID 这种值放到 label 里会炸基数，放到全文索引里才合适。基数受限的场景本来就不慢，收益不明显。
- **索引而不是第二套系统**：全文搜索是 Loki 内部的一层二级索引，摄取管道、label 设计、查询语言都不变，这决定了它能「顺手用上」而不是又一次迁移项目。
- **成本是两位数百分比，不是翻倍**：约 +10% 计算、+10% 存储，且被少读数据省下的查询算力部分抵消；代价模型和「再搭一套 ES」不在一个量级。
- **能力边界清楚**：`|=`、字面量 `|~`（含 `(?i)`）、结构化元数据/标签过滤、解析后字段过滤都走快路径；复杂正则构造仍需全扫，看到不受支持的写法时要预期退化。
- **它同时服务人和 agent**：对值班工程师来说是不用精通 Loki 也能写出高效查询；对 AI agent 来说是连续几十条查询的累积延迟被压下来。
- 一句话：**从「读完整段时间窗」变成「只读可能命中的那几块」**，这就是全文搜索的全部魔法。
