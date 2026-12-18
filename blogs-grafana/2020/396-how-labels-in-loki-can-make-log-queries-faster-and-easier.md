# Loki 的标签如何让日志查询更快、更简单

> 原文标题：How labels in Loki can make log queries faster and easier
> 原文链接：https://grafana.com/blog/how-labels-in-loki-can-make-log-queries-faster-and-easier/
> 发布日期：2020-04-22

---

## 核心要点

- Loki 的 stream 由**全部标签键值的组合**唯一确定，任何一个标签值变化就产生一个新 stream——标签就是索引本身，不是查询时的过滤条件。
- 索引条目数与 stream 数同量级，chunk 也是 per-stream 的，所以高基数会同时把索引做大、把日志切碎成大量填不满的小 chunk，官方原话是「This can kill Loki」。
- 性能的正解是并行化：索引通常比摄入的日志量小一个数量级，查询时按 label 命中 stream 后把 chunk 分片（shard interval 可配到 5m）并行扫，20 个 querier 就能秒级处理 GB 级日志。
- 官方自己正在把 `level` 从动态标签降级为过滤表达式：对中低流量应用，`{app="loki"} |= "level=error"` 与带 `level` 标签一样快，却省掉最多 5 倍的 chunk。
- 官方全环境使用 `chunk_target_size: 1536000`（压缩后 1.5MB），配合 snappy 需要 5–10 倍的原始日志才能填满；`max_chunk_age` 默认 1h、`chunk_idle_period` 默认 30m 会提前把没填满的 chunk 刷出。
- 每个 stream 内部日志必须时间递增，时间戳更旧的条目会被直接丢弃；多机时间戳抖动要靠 `instance` 这类标签拆流解决，而不是指望 Loki 帮你缓冲重排。

## 导读

这篇回答的是「Loki 到底该给日志打哪些标签」——一个用惯了全文索引型日志系统的人最容易做错的选择。结论有点反直觉：性能来自并行扫描分片，而不是来自更细的标签索引，标签给多了反而会让索引膨胀、把 chunk 切碎。读完你会知道一个 stream 是怎么被定义的、几千个 stream 为什么能把 Loki 拖垮、`|=` 过滤为什么能替代 `level` 标签，以及 `chunk_target_size`、`max_chunk_age` 这几个参数如何决定 chunk 是「填满再刷」还是「空着就刷」。如果只用一句话记住：先考虑并行化和 LogQL 过滤，再考虑加标签。

---

在 Loki 项目的第一年里，我们收到的问题和反馈绝大多数来自熟悉 [Prometheus](https://prometheus.io/docs/visualization/grafana/) 的人。毕竟 Loki 就是「[日志版的 Prometheus](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text)」。

不过最近我们看到越来越多没有 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text) 经验的人在[试用 Loki](https://github.com/grafana/loki)，他们中不少人来自处理日志策略完全不同的系统。这也带来了大量关于 Loki 一个重要概念的问题——这个概念即便是 Prometheus 老手也会想深入了解：标签（Labels）。

这篇会覆盖不少内容，既面向刚接触 Loki 的读者，也适合想复习一遍的人。我们会依次聊：

- **什么是标签？**
- **Loki 如何使用标签**
- **基数（Cardinality）**
- **用并行化获得最佳 Loki 性能**
- **最佳实践**
- **小结**

## 什么是标签？

标签是键值对，内容可以任意定义。我们喜欢把它们称作「描述日志流的元数据」。如果你熟悉 Prometheus，`job` 和 `instance` 这类标签你应该见过，下面的例子也会沿用它们。

我们随 Loki 提供的 scrape 配置里也定义了这些标签。如果你在用 Prometheus，让 Loki 与 Prometheus 的标签保持一致是 Loki 的杀手锏之一——它让[把应用指标和日志关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text)变得异常容易。

## Loki 如何使用标签

Loki 里的标签承担一项非常关键的职责：它们定义 stream。更准确地说，**所有标签键与值的组合**定义了 stream。只要有一个标签值发生变化，就会产生一个新的 stream。

如果你熟悉 Prometheus，那边用的词是 series；不过 Prometheus 多一个维度——指标名（metric name）。Loki 把它简化掉了：没有指标名，只有标签，并且我们选择用 stream 而不是 series。

来看一个例子：

```yaml
scrape_configs:
    - job_name: system
      pipeline_stages:
      static_configs:
          - targets:
                - localhost
            labels:
                job: syslog
                __path__: /var/log/syslog
```

这段配置会 tail 一个文件并赋予一个标签：`job=syslog`。可以这样查询：

```logql
{job="syslog"}
```

这会在 Loki 中创建一个 stream。

现在把例子稍微扩展一下：

```yaml
scrape_configs:
    - job_name: system
      pipeline_stages:
      static_configs:
          - targets:
                - localhost
            labels:
                job: syslog
                __path__: /var/log/syslog
    - job_name: system
      pipeline_stages:
      static_configs:
          - targets:
                - localhost
            labels:
                job: apache
                __path__: /var/log/apache.log
```

现在我们在 tail 两个文件。每个文件只带一个标签、一个取值，所以 Loki 会存两个 stream。

这几个 stream 有几种查法：

```logql
{job="apache"} <- 给我看 job 标签为 apache 的日志
{job="syslog"} <- 给我看 job 标签为 syslog 的日志
{job=~"apache|syslog"} <- 给我看 job 是 apache **或** syslog 的日志
```

最后一个例子里，我们用正则标签匹配器取到了 job 标签有两个取值的 stream。再想想「多一个标签」还能怎么用：

```yaml
scrape_configs:
    - job_name: system
      pipeline_stages:
      static_configs:
          - targets:
                - localhost
            labels:
                job: syslog
                env: dev
                __path__: /var/log/syslog
    - job_name: system
      pipeline_stages:
      static_configs:
          - targets:
                - localhost
            labels:
                job: apache
                env: dev
                __path__: /var/log/apache.log
```

现在不需要正则了，可以直接这么写：

```logql
{env="dev"} <- 返回所有 env=dev 的日志，这里包含两个日志流
```

读到这里，标签的威力应该开始显现了：单个标签就能一次查多个 stream，多个标签组合起来又能写出非常灵活的查询。

标签是 Loki 日志数据的索引。它们用来定位压缩后的日志内容，而内容本身以 chunk 的形式单独存放。每一个由标签与取值组成的唯一组合定义一个 stream，一个 stream 的日志会被攒批、压缩，然后写成 chunk。

![标签组合就是 stream 的主键：日志先进 stream，攒批压缩成 chunk 后落对象存储，索引里留下的只是「这组标签对应哪些 chunk」。](/images/posts/grafana/396-how-labels-in-loki-can-make-log-queries-faster-and-easier/01-stream-chunk.svg)

为了让 Loki 高效又省钱，我们必须负责任地使用标签。下一节会更细地讨论这一点。

## 基数（Cardinality）

前面两个例子里，标签都是静态定义、只有一个取值；但标签也可以用动态的方式生成。拿 Apache 日志举例，你可能会用一条很长的正则来解析这样的日志行：

```text
11.11.11.11 - frank [25/Jan/2000:14:00:01 -0500] "GET /1986.js HTTP/1.1" 200 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
```

```yaml
- job_name: system
   pipeline_stages:
      - regex:
        expression: "^(?P<ip>\\S+) (?P<identd>\\S+) (?P<user>\\S+) \\[(?P<timestamp>[\\w:/]+\\s[+\\-]\\d{4})\\] \"(?P<action>\\S+)\\s?(?P<path>\\S+)?\\s?(?P<protocol>\\S+)?\" (?P<status_code>\\d{3}|-) (?P<size>\\d+|-)\\s?\"?(?P<referer>[^\"]*)\"?\\s?\"?(?P<useragent>[^\"]*)?\"?$"
    - labels:
        action:
        status_code:
   static_configs:
   - targets:
      - localhost
     labels:
      job: apache
      env: dev
      __path__: /var/log/apache.log
```

这条正则匹配日志行的每一个组成部分，并把每部分的值提取到一个捕获组里。在 pipeline 代码内部，这些数据被放进一个临时数据结构，可以在处理这一行日志的过程中用于多种目的（处理完就丢弃）。更多细节见[这里](https://grafana.com/docs/loki/latest/clients/promtail/pipelines?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text)。

我们会用这条正则里的两个捕获组，根据日志行本身的内容动态设置两个标签：

action（例如 `action="GET"`、`action="POST"`）与 status_code（例如 `status_code="200"`、`status_code="400"`）。

下面走一遍几条示例日志：

```text
11.11.11.11 - frank [25/Jan/2000:14:00:01 -0500] "GET /1986.js HTTP/1.1" 200 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
11.11.11.12 - frank [25/Jan/2000:14:00:02 -0500] "POST /1986.js HTTP/1.1" 200 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
11.11.11.13 - frank [25/Jan/2000:14:00:03 -0500] "GET /1986.js HTTP/1.1" 400 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
11.11.11.14 - frank [25/Jan/2000:14:00:04 -0500] "POST /1986.js HTTP/1.1" 400 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
```

在 Loki 中会创建出下面这些 stream：

```text
{job="apache",env="dev",action="GET",status_code="200"} 11.11.11.11 - frank [25/Jan/2000:14:00:01 -0500] "GET /1986.js HTTP/1.1" 200 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
{job="apache",env="dev",action="POST",status_code="200"} 11.11.11.12 - frank [25/Jan/2000:14:00:02 -0500] "POST /1986.js HTTP/1.1" 200 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
{job="apache",env="dev",action="GET",status_code="400"} 11.11.11.13 - frank [25/Jan/2000:14:00:03 -0500] "GET /1986.js HTTP/1.1" 400 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
{job="apache",env="dev",action="POST",status_code="400"} 11.11.11.14 - frank [25/Jan/2000:14:00:04 -0500] "POST /1986.js HTTP/1.1" 400 932 "-" "Mozilla/5.0 (Windows; U; Windows NT 5.1; de; rv:1.9.1.7) Gecko/20091221 Firefox/3.5.7 GTB6"
```

这四行日志会变成四个独立的 stream，并开始填进四个独立的 chunk。

任何匹配到这些标签/取值组合的后续日志行，都会被追加到已有的 stream 里。而如果来了新的唯一标签组合（比如 `status_code="500"`），又会创建一个新 stream。

再设想一下，如果你给 `ip` 也设了标签。那就不只是「每个用户的每次请求各自成为独立 stream」，而是「同一个用户、不同 action 或不同 status_code 的每次请求都各自成为独立 stream」。

简单算一下：假设有四种常见 action（GET、PUT、POST、DELETE）和四种常见状态码（其实可能不止四种！），那就是 16 个 stream、16 个独立 chunk。如果再按每个用户乘一遍（因为我们用了 `ip` 标签），很快就是几千甚至几万个 stream。

这就是高基数。它能杀死 Loki。

我们说到*基数*时，指的是标签与取值的组合、以及它们创建出的 stream 数量。高基数有两种成因：使用可能取值很多的标签（例如 `ip`），**或者**组合大量标签——即便每个标签的取值集合很小且有限，比如同时用 `status_code` 和 `action`。

高基数会让 Loki 构建巨大的索引（意味着 $$$$），并向对象存储刷出成千上万个极小的 chunk（意味着慢）。Loki 目前在这种配置下表现非常差，会成为最不划算、也最不好玩的运行与使用方式。

> 💡 **译注**：为什么「stream 多」会同时打穿索引和存储？因为 Loki 的索引只记「标签组合 → 该 stream 的 chunk 列表」，所以索引条目数与 stream 数同量级，stream 数翻十倍，索引就大一个量级，而这份索引必须常驻内存才好用。另一头，chunk 是 per-stream 的：每个活跃 stream 都得在 ingester 里占一个还没填满的 chunk。stream 一多，每个 chunk 就写得很慢，往往还没到 1.5MB 就先撞上 `max_chunk_age`（1h）或 `chunk_idle_period`（30m）被刷出去，于是对象存储里堆满几 KB 的小文件——查询时每个文件都要单独发一次读请求，延迟和成本一起上去。所以高基数的代价不是线性叠加，而是索引与 chunk 数量双重放大。

## 用并行化获得最佳 Loki 性能

现在你可能会问：如果多用标签、或让标签取值变多都不好，那我要怎么查日志？如果数据完全没被索引，查询岂不是很慢？

我们看到不少习惯索引型方案的人在用 Loki 时，会觉得必须先定义大量标签才能有效查询日志。毕竟很多其他日志方案都是围绕索引构建的，这是很常见的思维定式。

用 Loki 时，你可能需要先忘掉已知的做法，换个角度想想这个问题能不能用并行化解决。Loki 的杀手锏是把查询切成小块并行分发出去，从而在很短时间内查询海量日志数据。

这种「暴力」的路子听起来可能不够优雅，我来解释一下它为什么合理。

大型索引既复杂又昂贵。日志数据的全文本索引，大小往往和日志数据本身相当甚至更大。要查询日志，你得把这个索引加载起来；为了性能，它大概还得常驻内存。这很难水平扩展，而且随着日志摄入增长，索引会迅速变大。

再看 Loki：索引通常比摄入的日志量小一个数量级。所以只要你把 stream 数量和 stream 的 churn 控制好，索引的增长相比日志摄入会非常缓慢。

Loki 因此能把固定成本压到尽可能低（索引大小、内存需求、日志的静态存储），而把查询性能变成一件可以在运行时通过水平扩展来控制的事。

为看清这一点，回到前面那个「按 IP 查访问日志」的例子。我们不想用标签存 IP，而是用[过滤表达式](https://grafana.com/docs/loki/latest/logql?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text#filter-expression)来查：

```logql
{job="apache"} |= "11.11.11.11"
```

在后端，Loki 会把这条查询切成更小的分片（shard），对标签匹配到的每个 stream 打开对应 chunk，开始查找这个 IP。

![并行化查询：索引只把查询路由到 stream，切出的 shard 由多个 querier 并发扫 chunk，IP 过滤发生在扫描阶段而不是索引里。](/images/posts/grafana/396-how-labels-in-loki-can-make-log-queries-faster-and-easier/02-query-fanout.svg)

分片的大小和并行度都可以配置，取决于你给了多少资源。你可以把 shard interval 配到 5m、部署 20 个 querier，几秒钟处理 GB 级日志；也可以更激进一点，开 200 个 querier 去处理 TB 级日志。

正是「更小的索引 + 并行暴力扫描」与「更大更快的全文本索引」之间的这个取舍，让 Loki 相比其他系统省下成本。维护一个大索引的成本和复杂度都很高，而且通常是固定成本——不管你有没有在查，24 小时都在付费。

这个设计带来的好处是：你可以自己决定要有多少查询算力，并且能按需调整。查询性能变成了「你愿意为它花多少钱」的函数。与此同时，数据被高度压缩、存在 S3 和 GCS 这类低成本对象存储里。这把固定运营成本压到最低，同时仍然保住了极强的查询能力。

> 💡 **译注**：这两段其实在讲成本结构，而不是技术优劣。索引型方案把成本放在「常驻」这一侧：索引要建、要在内存里、要 24 小时可用，账单与是否有人查询无关。Loki 把成本挪到「按需」这一侧：固定成本只有标签索引和压缩后的 chunk，查询贵不贵取决于那一刻你开了多少个 querier。所以判断该不该加标签的标准不是「查起来方便吗」，而是「为了少扫几 GB 数据，我愿意让索引和 chunk 数量永久变差多少」。

## 最佳实践

Loki 仍在活跃开发中，我们也在持续优化性能。以下是目前关于标签的最佳实践，能让你的 Loki 体验最好。

### 1. 静态标签是好的

host、application、environment 这类信息非常适合做标签。它们对某个系统或应用是固定的，取值也有界。用静态标签能让「从逻辑上」查询日志变得容易（比如：给我看某个应用在某个环境下的全部日志，或者给我看某台主机上所有应用的日志）。

### 2. 动态标签要少用

标签取值组合太多，就会产生太多 stream。在 Loki 里这要付出的代价是索引变大、存储里的小 chunk 变多，反过来还会真的降低性能。

要避免这些问题，在确定需要之前就别加标签！改用过滤表达式（`|= "text"`、`|~ "regex"`……）去暴力扫描那些日志。它管用——而且很快。

从早期开始，我们就通过 promtail pipeline 动态设置 `level` 标签。当时觉得很直观，因为我们经常只想看 `level="error"` 的日志；但现在我们正在重新评估这个做法。对许多应用来说，写成 `{app="loki"} |= "level=error"` 已经被证明和 `{app="loki",level="error"}` 一样快。

这听起来可能有点意外：如果应用是中低流量，那个标签会把一个应用的日志拆成最多五个 stream，也就意味着要存 5 倍的 chunk。而加载 chunk 本身是有开销的。再想想如果查询是 `{app="loki",level!="debug"}`——它要加载的 chunk 比 `{app="loki"} != "level=debug"` **多得多**。

上面我们说过，除非你*需要*，否则不要加标签。那什么时候才*需要*？稍后有一节讲 `chunk_target_size`。如果你把它设成 1MB（这是一个合理的值），Loki 会尝试在压缩后大小达到 1MB 时切块，这大约对应 5MB 左右的未压缩日志（取决于压缩率，也可能多达 10MB）。如果你的日志量足够大，能在比 `max_chunk_age` 更短的时间里写出 5MB，或者在那个时间窗口内能写出**很多**个 chunk，那就可以考虑用动态标签把它拆成独立 stream。

你要避免的，是把一个日志文件拆成多个 stream，结果 chunk 因为 stream 空闲、或者在填满之前撞上最大存活时间而被提前刷出。从 [Loki 1.4.0](https://grafana.com/blog/2020/04/01/loki-v1.4.0-released-with-query-statistics-and-up-to-300x-regex-optimization/?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text) 起，有一个指标能帮你弄清 chunk 为什么被刷出：

```promql
sum by (reason) (rate(loki_ingester_chunks_flushed_total{cluster="dev"}[1m]))
```

chunk 被刷出时是否已填满并不是决定性的，但填满会改善运维的很多方面。所以目前的指导原则是：尽量不用动态标签，改用过滤表达式。比如不要加 `level` 动态标签，改用 `|= "level=debug"`。

### 3. 标签取值必须有界

如果你在动态设置标签，永远不要用可能无界、取值无限的标签。这对 Loki 一定会造成大问题。

尽量把取值限制在尽可能小的集合里。关于 Loki 到底能扛住多少，我们没有完美的指导，但对动态标签来说，想想个位数、或者几十个值。静态标签就没这么严格：比如你的环境里有 1000 台主机，用一个有 1000 个取值的 host 标签完全没问题。

### 4. 注意客户端施加的动态标签

Loki 有多个客户端可选：[Promtail](https://github.com/grafana/loki/tree/master/docs/clients/promtail)（它也支持摄入 systemd journal 和基于 TCP 的 syslog）、[FluentD](https://github.com/grafana/loki/tree/master/fluentd/fluent-plugin-grafana-loki)、[Fluent Bit](https://github.com/grafana/loki/tree/master/cmd/fluent-bit)、[Docker 插件](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text)，还有更多！

这些客户端都提供了配置「哪些标签会被施加到日志流上」的方式。但你要留意那些可能被自动加上去的动态标签。可以用 Loki 的 series API 看看你的日志流长什么样，判断有没有办法减少 stream、降低基数。Series API 的细节见[这里](https://grafana.com/docs/loki/latest/api?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text#series)，也可以用 [logcli](https://grafana.com/docs/loki/latest/getting-started/logcli?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text) 查询 series 信息。

### 5. 配置缓存

Loki 能在多个层级缓存数据，这对性能的提升非常明显。这部分细节会放在之后一篇文章里讲。

### 6. 每个 stream 内的日志必须时间递增

很多人用 Loki 时碰到的一个问题，是客户端收到乱序日志条目的报错。原因是 Loki 里有一条硬性规则：

- 对任何单个日志流，日志必须始终按时间递增的顺序发送。如果收到的日志时间戳比该 stream 上一条已收到日志更旧，这条日志会被丢弃。

这句话里有几处值得展开。第一，这个限制是**按 stream** 的。看个例子：

```text
{job="syslog"} 00:00:00 i'm a syslog!
{job="syslog"} 00:00:01 i'm a syslog!
```

如果 Loki 收到的是这两行、且属于同一个 stream，一切正常。但换成下面这种情况呢：

```text
{job="syslog"} 00:00:00 i'm a syslog!
{job="syslog"} 00:00:02 i'm a syslog!
{job="syslog"} 00:00:01 i'm a syslog!  <- 乱序，被拒绝！
```

糟糕……能怎么办？如果这些日志本来来自不同的机器呢？我们可以再加一个每台机器唯一的标签来解决：

```text
{job="syslog", instance="host1"} 00:00:00 i'm a syslog!
{job="syslog", instance="host1"} 00:00:02 i'm a syslog!
{job="syslog", instance="host2"} 00:00:01 i'm a syslog!  <- 接受，这是一个新 stream！
{job="syslog", instance="host1"} 00:00:03 i'm a syslog!  <- 接受，对 stream 1 仍然有序
{job="syslog", instance="host2"} 00:00:02 i'm a syslog!  <- 接受，对 stream 2 仍然有序
```

但如果乱序是应用自己产生的呢？那恐怕就麻烦了。如果你正在用 [promtail pipeline stage](https://grafana.com/docs/loki/latest/clients/promtail/stages/timestamp?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text) 之类的方式从日志行里提取时间戳，你可以改回**不**提取，让 Promtail 给日志行分配时间戳。或者，更理想的是从应用侧修掉。

「可我就想让 Loki 帮我解决！你为什么不能把 stream 缓冲起来重排序？！」说实话，因为那会给 Loki 增加大量内存开销和复杂度，而这篇反复在讲的一条主线就是：我们要让 Loki 保持简单、保持低成本。理想情况下，我们更愿意改进客户端，让它们做基本的缓冲与排序，那看起来是解决这个问题更合适的位置。

另外值得注意：Loki push API 的批量特性，有时会让人收到一些其实是误报的乱序错误。（可能是一个批次部分成功并已经写入；也可能是已经成功过的条目被回报为乱序；或者新条目其实被接受了。）

> 💡 **译注**：这条「按 stream 时间递增」的规则不是实现偷懒，而是 ingester 内存模型的直接结果：每个 stream 在内存里对应一个正在追加的 chunk，chunk 是「一次追加、只追加尾部」的不可变块，压缩后直接落对象存储。没有回头插入的语义，就没有办法把乱序日志塞进已封口的 chunk，也没有随机写的索引去定位它。所以修法只有两条：让它别乱序（客户端缓冲/排序），或者让它进另一个 stream（`instance` 标签按来源拆流）——后者能生效，是因为不同 stream 之间的时间顺序本来就互不约束。

### 7. 使用 `chunk_target_size`

这个配置是今年早些时候[发布 Loki v1.3.0](https://grafana.com/blog/2020/01/22/loki-1.3.0-released/?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text) 时加进来的，我们已经在上面试验了好几个月。现在我们的所有环境里都配了 `chunk_target_size: 1536000`。它指示 Loki 尽量把所有 chunk 填到*压缩后* 1.5MB 的目标大小。更大的 chunk 对 Loki 处理更高效。

还有几个配置会影响 chunk 能填到多满。Loki 默认 `max_chunk_age` 为 1h、`chunk_idle_period` 为 30m，用来限制内存占用，也限制进程崩溃时可能丢失的日志量。

取决于所用的压缩算法（我们一直用 snappy，它的压缩率偏低但性能更好），你需要 5–10 倍、也就是 7.5–10MB 的原始日志数据才能填满一个 1.5MB 的 chunk。别忘了 chunk 是 per-stream 的：你把日志文件拆成越多 stream，内存里就同时躺着越多 chunk，它们也就越有可能在填满之前撞上前面提到的那些超时被刷出去。

大量又小又没填满的 chunk 目前就是 Loki 的氪星石。我们一直在努力改进，也可能在某些场景下引入 compactor 来缓解。但总的来说，指导原则不会变：尽最大努力把 chunk 填满！

如果你的应用日志写得足够快、能很快把这些 chunk 填满（远快于 `max_chunk_age`），那么用动态标签把它拆成多个 stream 就更合理一些。

## 小结

最后，让我再把这匹死马抽一遍！

> 用并行化换性能，而不是用标签和索引。

对标签要严格。静态标签一般没问题，但动态标签要少用（或者干脆不用！）。如果你的日志流写入速度达到每分钟 5–10MB，那么可以考虑用动态标签把它拆成两三个 stream，从而提升查询性能。如果日志量比这更小，就老老实实用[过滤表达式](https://grafana.com/docs/loki/latest/logql?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text#filter-expression)。

在 Loki 里，索引不一定通往性能！优先考虑并行化和 LogQL 查询过滤。

请记住：与其他日志存储方案相比，Loki 需要一种不同的思考方式。我们为更少的 stream、更小的索引而优化，这有助于填出更大的 chunk，而大 chunk 更容易通过并行化来查询。

我们在持续改进 Loki，也在研究各种优化手段。欢迎常回来看看[Loki 的故事如何展开](https://grafana.com/categories/loki/?pg=how-labels-in-loki-can-make-log-queries-faster-and-easier&plcmt=in-text)，和大家一起想清楚怎样把这个确实高效的工具用到最好。

## 想进一步了解 Loki？

报名参加我们的 **Intro to Loki** 网络研讨会，时间是 4 月 22 日（周三）上午 9:30（太平洋时间）/ 16:30 UTC。议程包括：Loki 如何工作、运行与试用 Loki 的基础配置、如何在 Grafana 里使用 Loki、查询入门，以及与 Loki 团队成员的 Q&A。

[报名参加 Loki 网络研讨会](https://grafana.zoom.us/webinar/register/7215857536772/WN_jPoX1vgzTK2P65f9L949NA)

---

## 总结

- **标签决定物理布局，不是查询语法糖**：改一个标签值就是新增一个 stream、一组新 chunk、一批新索引条目；这类改动在数据量上来之后无法「事后优化」，只能重写数据。
- **高基数的惩罚是双重的**：索引随 stream 数膨胀且要常驻内存，chunk 因写入慢而频繁被超时刷出，最终表现为查询又慢又贵；官方原文的措辞是「can kill Loki」，没有留余地。
- **先并行化、后加标签**：多数「查得慢」的场景用 `|=`、`|~` 过滤配合更多 querier 就能解决，且这部分成本是按需的；而索引和 chunk 的代价是常驻的。
- **填满 chunk 比多切流更重要**：`chunk_target_size`（官方用 1536000）+ snappy 意味着需要 5–10 倍原始日志才能填满，`max_chunk_age` 1h 与 `chunk_idle_period` 30m 是兜底；用 `loki_ingester_chunks_flushed_total` 按 reason 拆解能直接看出是不是在刷小 chunk。
- **乱序错误要按 stream 理解**：同 stream 内必须时间递增，跨机器抖动靠 `instance` 标签拆流，别指望 Loki 帮你重排；push API 的批量语义还会制造少量误报。
- 适用边界：这些建议针对 2020 年的 Loki（1.4/1.5 时代），当时 chunk 还是「每 stream 一段、按大小/时长/空闲刷出」的模型；其中「先过滤后加标签」「chunk 要填满」两条至今仍是 Loki 的基本盘，而 multi-store 时代的索引方案变化不影响这些结论。
