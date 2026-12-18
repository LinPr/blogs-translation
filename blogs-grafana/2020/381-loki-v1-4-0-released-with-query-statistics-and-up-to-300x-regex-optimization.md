# Loki v1.4.0 发布：查询统计与最高 300 倍的正则优化

> 原文标题：Loki v1.4.0 released, with query statistics and up to 300x regex optimization
> 原文链接：https://grafana.com/blog/loki-v1-4-0-released-with-query-statistics-and-up-to-300x-regex-optimization/
> 发布日期：2020-04-02

---

## 核心要点

- 新增查询统计：用 `logcli --stats` 或 API 返回的 JSON 里能拿到 `Summary.TotalBytesProcessed`、`TotalLinesProcessed` 等指标，示例查询在 5.8 秒内扫了 32GB、1.05 亿行。
- 统计显示「多处理了 2800 万行」并不是 bug：重复行计数器只统计**通过过滤表达式之后**的行，而示例里没有任何行匹配，chunk 重叠又带来额外重复读取。
- 正则过滤被优化成等价的 `bytes.Contains` 串联，`|~ "val1|val2"` 这类查询基准提升 5 倍到 300 倍以上，对用户完全透明。
- LogQL 支持数值字面量与二元运算（`sum(rate({app="foo"}[5m])) * 2`）；promtail 新增 `--dry-run` 和从 stdin 管道输入，可以直接拿一行日志调试 pipeline。
- 客户端（Promtail、Docker logging driver、Fluent Bit、Fluentd）遇到 429 改为指数退避重试而非丢弃，默认最多重试约 8.5 分钟。
- 新增 `max_chunk_age` 强制刷盘；设置过小（如 5m）会产生大量小 chunk，官方建议保持默认 1h，慢速日志流可调到 2h。

## 导读

这是一份 Loki 1.4.0 的发布说明，但它的价值不在功能清单，而在作者把一次「发布前发现数据对不上」的调查过程完整写了出来：新加的查询统计报告处理了 1.05 亿行，而 promtail 的行数计数器只算出 7730 万行，差了 2800 万。顺着这条线，你能看清 Loki 的查询在 chunk 存储上到底发生了什么——为什么 7 个 ingester 会收到 84 次请求、为什么 `TotalDuplicates` 显示 0 却仍有重复、为什么 chunk 重叠会导致反复读取同一批数据。读完你会知道怎么用 `--stats` 做容量评估，以及为什么 `max_chunk_age` 不要随手调小。

---

1.3.0 发布至今已经过去两个多月。几周前我们就开始为 1.4.0 做准备；不过就在我写这篇发布博客时，我们发现新的 statistics 对象（稍后会讲到）给出了一些令人困惑的统计数字。理清之后，我们又玩起了那个老游戏：「等等，先别发！我还想再加一个东西！」这会让「打 tag 发布前用于测试改动」的计时重新开始——于是又过去了几周，但终于，我们来了！

Loki v1.4.0 带来了来自 40 多位贡献者的 130 多个 PR！我想我们说过很多次了，但如果没有社区提供的帮助与支持，Loki 不会有今天的一半。这 130 项改动覆盖了相当广的功能和修复范围，也带有一些关于升级的重要说明，但先让我们从有趣的部分开始：

## 新增内容

### 查询统计

1.3.0 引入了 [query frontend](https://grafana.com/blog/2020/02/05/new-feature-in-loki-v1.3-the-query-frontend/)，它通过并行化查询带来了大幅性能提升。但到底有多好？我们意识到需要更好的统计，并希望通过 API 暴露出来，让客户端能看到一次查询到底处理了多少数据。

举个例子，让我用 `logcli` 对一个较大的查询跑一遍，加上 `--stats` 标志（外面再套一层 `time`，这样能看到查询总耗时）。

```
work-pc:~ ewelch$ time logcli query '{container_name="ingress-nginx"} |= "pppppppp" ' --since=1h --stats
https://logs-dev-ops-tools1.grafana.net/loki/api/v1/query_range?direction=BACKWARD&end=1585742819881616000&limit=30&query=%7Bcontainer_name%3D%22ingress-nginx%22%7D+%7C%3D+%22pppppppp%22+&start=1585739219881616000
Ingester.TotalReached          84
Ingester.TotalChunksMatched      7435
Ingester.TotalBatches          0
Ingester.TotalLinesSent      0
Ingester.HeadChunkBytes      26 MB
Ingester.HeadChunkLines      89057
Ingester.DecompressedBytes      2.3 GB
Ingester.DecompressedLines      7599926
Ingester.CompressedBytes      598 MB
Ingester.TotalDuplicates      0
Store.TotalChunksRef          6064
Store.TotalChunksDownloaded      6064
Store.ChunksDownloadTime      14.038946798s
Store.HeadChunkBytes          0 B
Store.HeadChunkLines          0
Store.DecompressedBytes      30 GB
Store.DecompressedLines      97844591
Store.CompressedBytes          7.7 GB
Store.TotalDuplicates          0
Summary.BytesProcessedPerSeconds      6.2 GB
Summary.LinesProcessedPerSeconds      20169102
Summary.TotalBytesProcessed          32 GB
Summary.TotalLinesProcessed          105533574
Summary.ExecTime              5.232437764s

real    0m5.811s
user    0m0.092s
sys    0m0.104s
```

这个查询是刻意构造的，用来匹配并返回任意日志行（我很确定我们的 ingress pod 里没有任何 *pppppppp*）。这会强制 Loki 打开时间范围内的每一个 chunk、搜索每一行日志，看有没有匹配 *pppppppp* 的内容，直到返回达到请求的数量上限。

可以看到我们确实处理了相当多的数据！统计信息相当啰嗦，因为我们一直用它们来微调 Loki 里各个活动的部件。不过大多数人最关心的主统计大概是 Summary 这一段：

```
Summary.BytesProcessedPerSeconds      6.2 GB
Summary.LinesProcessedPerSeconds      20169102
Summary.TotalBytesProcessed          32 GB
Summary.TotalLinesProcessed          105533574
Summary.ExecTime              5.232437764s
```

这就是并行化的威力：我们在这个环境里的设置把查询请求按 5 分钟切成块，全部在 12 个 querier 上并行执行。至少对我来说，每秒处理 2000 万行日志和 6.2GB 依然很惊人 :)

有一项我自己也提了问题，所以值得说明一下。我们在这个环境里其实并没有跑 84 个 ingester，只有 7 个。但是 12 个 querier 每一个都各自负责一个分片时间范围，并对每个 ingester 发出了请求，所以 ingester 请求总数累加起来是 84。

![一次查询的扇出：query frontend 按 5 分钟切片，12 个 querier 并行拉取，每个 querier 都要问一遍 7 个 ingester，于是 Ingester.TotalReached 累加成 84。](/images/posts/grafana/381-loki-v1-4-0-released-with-query-statistics-and-up-to-300x-regex-optimization/01-query-shard.svg)

这些信息现在会作为额外的 JSON 返回在结果对象里。更多信息见[文档](https://github.com/grafana/loki/blob/v1.4.0/docs/api.md#Statistics)。

在开头我提到这个结果对象正是 1.4.0 延期的原因，这里解释一下。本文后面还会提到另一个新功能：它允许 promtail 添加一个 metric stage，对它发送的每个 stream 做行数统计。我当时查询这些数据，想和处理过的数据做准确度对比，结果数字完全对不上！

举个例子，如果我跑这个查询 `sum(rate(promtail_custom_line_count_total{container_name="ingress-nginx"}[1m]))*60*60`——它取那个容器每秒的日志速率，乘以 60 得到每分钟行数，再乘以 60 得到每小时行数——结果是 77,309,672。

然而，和上面的统计对比一下（为便于阅读加了逗号）：

```
Summary.TotalLinesProcessed          105,533,574
```

它显示我们多处理了 28,223,902 行！这特别让人困惑，因为 Ingester 和 Store 的 TotalDuplicates 都是零！

很高兴地说，在彻底调查之后，我们并没有在统计代码里发现任何 bug。但我们确实发现了重复计数器的一个实现细节：我们只统计**通过过滤表达式之后**的重复行，而在我的刻意构造的例子里，没有任何内容匹配 / 通过过滤表达式。调查还发现，chunk 存储里的重复日志（复制带来的结果）比我们预想的多得多。我们仍在研究进一步减少重复的方法。

此外，像这样的请求还存在 chunk 相互重叠的情况。我们有很多集群里的很多 ingress nginx pod，都在同一时间段写日志，Loki 必须读遍并排序，才能尝试按正确顺序返回结果。这会导致一定程度的 chunk 重复处理。虽然它不像调查中发现的重复数据那么显著，但这是个未来我们可能进一步优化的方向。

> 💡 **译注**：这段「2800 万行多算了」的解释值得细读，因为它揭示了日志系统统计口径里最容易误会的一点：Loki 的 `TotalLinesProcessed` 统计的是**扫描过**的行，而不是**匹配到**的行。搜索引擎为了判断某行是否匹配必须先解压并检查它，所以「扫了 1 亿行、返回 0 行」是正常结果，成本全在扫描上。这也解释了为什么 `--stats` 对容量评估有用：它告诉你查询的实际代价是 32GB 解压后数据，而不是返回的那 30 条日志。同理，重复计数器放在过滤器之后，是为了衡量「真正浪费在重复结果上的开销」——如果你的过滤条件很宽松、重复又很多，这个数字才会变大。

### LogQL 中的二元运算符与数值字面量

这个版本里有几个 PR 扩展了 LogQL，使其支持带数值字面量的二元运算符。说得更简单些，你现在可以对 metric 查询做数学运算，像这样：

- `sum(rate({app="foo"}[5m])) * 2`
- `sum(rate({app="foo"}[5m]))/1e6`

关于可以做哪些二元运算，请看[这个 PR](https://github.com/grafana/loki/pull/1662)。

关于数值字面量，请看[这个 PR](https://github.com/grafana/loki/pull/1677)。

### 正则优化

在盯着一堆 trace 并尝试优化查询之后，我们发现某些基于正则表达式的过滤器性能远慢于对应的字符串匹配版本。示例查询：

```
{app="foo"} |~ "val1|val2"
```

这个对每行日志做正则测试、看是否包含 val1 或 val2 的操作，比起我们用于类似非正则过滤查询的 `bytes.Contains` 慢得多：

```
{app="foo"} |= "val1"
```

事实上，对这个场景我们发现，把正则 `val1|val2` 替换成等价的 `bytes.Contains("val1") || bytes.Contains("val2")` 会快得多。

更多细节可以在 [PR](https://github.com/grafana/loki/pull/1787) 里找到，但在各种用例中我们观察到了 5 倍到 300 倍以上的基准提升！

最棒的是，这一切对用户完全透明，而且我们现在有了一个持续发现并优化这类问题的机制！

### 把数据管道到 promtail 以及 `--dry-run`

> **2020/04/07 更新：** 1.4.0 发布后不久我们发现，管道功能在 Linux 和 Windows 上不工作！1.4.1 已发布修复该问题！

对 promtail 来说，这是配置和调试 pipeline 时早该有的功能，现在你可以这样做来测试单行日志：

```
work-pc:loki ewelch$ echo -n 'level=debug msg="test log (200)"' | promtail -config.file=cmd/promtail/promtail-local-config.yaml --dry-run -log.level=debug 2>&1 | sed 's/^.*stage/stage/g'

level=info ts=2020-03-31T21:20:58.74432Z caller=server.go:147 http=[::]:80 grpc=[::]:9095 msg="server listening on addresses"
level=info ts=2020-03-31T21:20:58.746217Z caller=main.go:67 msg="Starting Promtail" version="(version=step-log-query-94d6cf9-WIP, branch=step-log-query, revision=94d6cf97)"
stage=0 name=regex labels={} time=2020-03-31T17:20:58.743671-04:00 entry="level=debug msg=\"test log (200)\""
stage=1 name=labels labels={} time=2020-03-31T17:20:58.743671-04:00 entry="level=debug msg=\"test log (200)\""
stage=2 name=regex labels="{level=\"debug\"}" time=2020-03-31T17:20:58.743671-04:00 entry="level=debug msg=\"test log (200)\""
stage=3 name=labels labels="{level=\"debug\"}" time=2020-03-31T17:20:58.743671-04:00 entry="level=debug msg=\"test log (200)\""
stage=4 name=regex labels="{level=\"debug\", status_code=\"200\"}" time=2020-03-31T17:20:58.743671-04:00 entry="level=debug msg=\"test log (200)\""
stage=5 name=output labels="{level=\"debug\", status_code=\"200\"}" time=2020-03-31T17:20:58.743671-04:00 entry="level=debug msg=\"test log (200)\""
level=debug ts=2020-03-31T21:20:58.748601Z caller=pipeline.go:97 component=pipeline component=pipeline msg="finished processing log line" labels="{level=\"debug\", status_code=\"200\"}" time=2020-03-31T17:20:58.743671-04:00 entry="test log (200)" duration_s=0.004902197
2020-03-31T17:20:58     {level="debug", status_code="200"}      test log (200)
```

这个例子里的配置文件是一个精简版的 promtail 配置，用来测试我们的 pipeline：

```
clients:
    - url: required but ignored by dry-run

scrape_configs:
    - job_name: test
      pipeline_stages:
          - regex:
                expression: level=(?P<level>\w+)
          - labels:
                level: ""
          - regex:
                expression: \((?P<status_code>\d{3})\)
          - labels:
                status_code: ""
          - regex:
                expression: msg="(?P<message>.*)"
          - output:
                source: message
```

注意我们启用了 debug 日志、把 stderr 重定向到 stdout，并用一个很简单的 `sed` 过滤器去掉 pipeline stage 前面的一些日志噪声：

`-log.level=debug 2>&1 | sed 's/^.*stage/stage/g'`

你也可以 `cat` 一个文件进 promtail 的 stdin 来处理文件。（或者用任何进程的 stdout！）

`--dry-run` 也不是必须的；你可以直接运行 promtail，通过 stdin 喂数据，让它把这些行发到 Loki。

我们意识到在配置和调试 [pipeline stages](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/) 方面还有很大改进空间，但希望这能有所帮助！

### 客户端重试 429 限流失败

这仅适用于 loki 仓库里的客户端：

- Promtail
- Docker logging driver
- Fluent Bit
- Fluentd

现在任何推送到 Loki 却收到 429 http 响应码的请求都会被重试；此前它们会被直接丢弃。

随着我们不断改进 Loki 的限流，以确保服务端能抵御行为不当的客户端，我们讨论过当 Loki 让客户端退让一下时，客户端到底该怎么做。

最初我们决定这样解决问题：让客户端丢弃任何触发限流的日志。但后来我们改变了主意，转而选择对这些日志做带退避的重试。

这把发送失败的锅推到了两个地方。第一是重试上限。promtail 里的默认值（因而也包括共享同一底层代码的 Docker logging driver 和 Fluent Bit）会对 429（以及 500）做指数退避重试，默认配置下最长约 8.5 分钟。（这可以修改；更多信息见[配置文档](https://github.com/grafana/loki/blob/v1.4.0/docs/clients/promtail/configuration.md#client_config)。）

第二处就是日志文件本身。到某个时刻，大多数日志文件会按大小或时间滚动。Promtail 会尝试读取已滚动的日志文件，但只尝试一次。如果你对日志丢失极其敏感，那就把日志文件设得很大、使用基于大小的滚动规则，并调高那些重试超时。这应该能保护你免受 Loki 服务端故障或网络问题的影响。

## 值得一说的改动

### max_chunk_age

PR [1558](https://github.com/grafana/loki/pull/1558) 允许配置 `max_chunk_age`，它会强制刷出任何达到该存在时间的 chunk，无论它是否空闲。这对限制 Loki 内存用量、以及降低 ingester 崩溃时日志丢失风险都很有用。

不过要小心！把这个值设得太低会导致刷出大量小 chunk。Loki 讨厌小 chunk（我们正在研究改进办法）。1h 的默认值对大多数人来说大概不错，但如果你的日志流写入很慢，可以考虑增加到 2h。

举个例子，如果我们把 `chunk_target_size` 设为 1.5MB，一个日志流大约需要每秒写 1500 字节，才能在 1 小时内填满 1.5MB。我们平均一条 ingress-nginx 日志是 300 字节，这意味着在 `max_chunk_age` 为 1h 的情况下，至少要每秒 5 行的速率才能把 chunk 填满。

翻看我们所有的 stream 后发现，很多 stream 的写入速率根本填不满一个 chunk，而当标签把日志文件拆成更多更小的 stream 时，这个比例还会进一步降低。

没填满并不是大问题。我想说的是：如果你把这个值设成 5m 之类的，你会很难受。

### query_ingesters_within

PR [1572](https://github.com/grafana/loki/pull/1572) 增加了一个标志，告诉 querier 跳过对超过某个时间段的请求向 ingester 查询。这与上面的 `max_chunk_age` 组合起来非常有用：你可以安全地把 `query_ingesters_within` 设成比 `max_chunk_age` 更大的值，从而省掉对 ingester 已不再持有的数据的无谓查询。

### 运行时配置

PR [1484](https://github.com/grafana/loki/pull/1484) 使用了来自 Cortex 的新 runtimeconfig 包，它允许 Loki 在运行时重载某些配置而无需重启。更多信息见[文档](https://github.com/grafana/loki/tree/v1.4.0/docs/configuration#runtime-configuration-file)。

### Promtail 的 stream 行数计数器指标

PR [1678](https://github.com/grafana/loki/pull/1678) 让你可以配置一个 metric stage，它会为 promtail 创建的每个日志 stream 输出一个计数器：

```
- metrics:
      line_count_total:
          config:
              action: inc
              match_all: true
          description: A running counter of all lines with their corresponding
              labels
          type: Counter
```

这可以帮助你更好地理解哪些应用日志量最大。

### loki-canary 的 DDOS 修复

PR [1581](https://github.com/grafana/loki/pull/1581) 修复了 loki-canary 里的一个 bug，那个 bug 是他们对我们的集群发起的第二次 DDOS 攻击的元凶 :)

### 手工检查 chunk

PR [1577](https://github.com/grafana/loki/pull/1577) 带来了一个非常方便的工具，可以直接打开并检查 chunk 文件！

## 升级注意事项

我们尽一切努力保持 Loki 向后兼容，使升级应该是低风险、低摩擦的。

不幸的是 Loki 是软件，而软件很难，有时事情并不像我们希望的那样简单。

在 1.4.0 版本中，从旧版本升级时你可能需要额外的步骤。我们在文档里创建了[专门页面详细说明这点](https://grafana.com/docs/loki/latest/operations/upgrade#140)。

主要你需要担心的是，你运行的 Loki 版本是否是 1.2.0 或更旧！（或者如果你跑的是 1.3.0，可以直接升到 1.4.0，那就忽略这条。）

## 想了解更多 Loki？

*（原文此处是一段引导读者前往 Loki 文档与下载页的行动号召，抓取时被截断，故未保留内容。）*

## 总结

- **查询统计是这次最实用的增量**：`--stats` 把一次查询拆成 Ingester、Store、Summary 三段数字，能直接看出成本落在扫描上而非返回结果上——示例里返回 0 行，仍解压了 32GB、扫描 1.05 亿行。
- **数字对不上先怀疑口径，再怀疑代码**：`TotalLinesProcessed` 统计扫描行数，重复计数器只在过滤之后累加，`Ingester.TotalReached` 是 querier × ingester 的请求次数而非 ingester 数量；理解这三条就不会把正常行为当成 bug。
- **正则是日志过滤的性能陷阱**：`|~ "a|b"` 的逐行正则匹配比 `|= "a"` 的字节查找慢一到两个数量级，1.4.0 内部改写后提升 5–300 倍，而且用户不需要改查询。
- **`max_chunk_age` 不要调小，且要与 `query_ingesters_within` 配对**：它按时间强制刷盘，设成 5m 会把每个流切成大量小 chunk；把 `query_ingesters_within` 设得比它大，才能避免 querier 去问 ingester 要那些已经被刷走的数据。
- **429 重试把「丢日志」换成了「晚日志」**：默认指数退避约 8.5 分钟后仍会失败，此时能否兜住取决于日志文件滚动策略——按大小滚动 + 放大文件，是这个方案成立的前提。
- 一句话：1.4.0 的主角不是新功能，而是让查询的代价第一次变得可测量。
