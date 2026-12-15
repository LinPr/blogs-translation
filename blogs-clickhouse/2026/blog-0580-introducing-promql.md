# 正式发布 ClickHouse 新的 TimeSeries 引擎：开箱即用的 Prometheus 替代品

> 原文标题：Introducing ClickHouse's new TimeSeries Engine: Your drop-In Prometheus replacement
> 原文链接：https://clickhouse.com/blog/introducing-promql
> 发布日期：2026-09-16
> 原文作者：James Cunningham

---

## 核心要点

- ClickHouse Cloud 上线 PromQL 与 `TimeSeries` 表引擎的私有预览，同时 ClickStack 也支持 PromQL。
- 指标通过 Prometheus remote-write v1 协议写入 `TimeSeries` 表；该表存指标元数据、一组 label 和带时间戳的值。采集侧完全不变——现有的 Prometheus server、agent、OpenTelemetry Collector 及其抓取配置都保留。
- 查询有四种入口，全部跑服务器里同一套 PromQL 实现：Prometheus HTTP API、Prometheus remote-read、`clickhouse-client --dialect promql`、以及 SQL 里的 `prometheusQuery` / `prometheusQueryRange` 表函数。
- PromQL 方言覆盖率**已超过 85%**，目标是 100%，按「能解锁最多 dashboard」的顺序推进。
- 私有预览只接管**存储与查询**；Recording Rules / Alerting Rules 的迁移方案将在后续公告中给出。
- 当前不支持：可视化 PromQL 查询构建器、对 PromQL 查询告警、Native Histograms、OpenMetrics 与 remote-write v2、降采样，以及 ClickStack 标准 OTLP 管道写入 `TimeSeries` 表。

## 导读

这篇文章回答的是「既然 ClickHouse 已经存了日志和 trace，能不能把指标也搬过来，而不用把团队积累的 PromQL 全部重写成 SQL」。ClickHouse 的答案是：不翻译查询，而是在服务器内实现 PromQL，并新做一个专为时序数据设计的 `TimeSeries` 表引擎。文章花了不少篇幅解释 PromQL 为什么不是 SQL 的简写——拉取式采集、抓取时刻才产生时间戳、counter 的重置语义、histogram 的 `le` 桶家族，这些设计决定了 `irate()` 和 `histogram_quantile()` 必须理解数据模型才能算对。读完你会知道这个预览接管了 Prometheus 四个职责中的哪两个、四种查询入口怎么配、以及哪些能力还得再等。

---

> **TL;DR：** 在 ClickHouse Cloud 里存储和查询 Prometheus 指标，而不用重写团队已经依赖的 PromQL 查询。私有预览允许你通过 Prometheus remote write 发送指标，然后在 ClickStack、Grafana 或 ClickHouse 中用 PromQL 查询它们。

今天，我们宣布 ClickHouse Cloud 上 PromQL 与 `TimeSeries` 表引擎进入私有预览，同时 ClickStack 也支持 PromQL。

ClickHouse 已经是很多团队存放日志和 trace 的地方。现在，使用 Prometheus 的团队可以在同一个地方存储和查询指标，而不必把已有的 PromQL 查询重写成 SQL。

把指标通过 Prometheus remote write 发过来，它们会落到一张 `TimeSeries` 表里——这张表建立在 ClickHouse 专为时序数据设计的存储引擎上。然后通过 ClickStack、Grafana 或 ClickHouse 用 PromQL 查询。语言不变，存储可以变。

但支持 PromQL 不只是接受一种新的查询语法。这门语言反映了 Prometheus 指标生命周期中一系列设计决策：指标怎么暴露、怎么抓取、怎么编码、怎么解释。要理解 ClickHouse 需要保留什么，得先理解为什么 Prometheus 指标值得拥有自己的查询语言。

你可以[加入 PromQL 私有预览的等待列表](https://clickhouse.com/cloud/promql-support-waitlist)。

视频地址：[PromQL 与 TimeSeries 引擎发布演示](https://www.youtube.com/watch?v=pNE_Ul5ly5s)

## 为什么 Prometheus 指标值得拥有自己的查询语言？

PromQL 不是 SQL 的简写。PromQL 存在的原因，藏在数据的形状里，也藏在 Prometheus 自身的设计决策里——以及它作为指标规范的那些决策里。每一个决策都立在一套有十余年历史的设计之上，为的是应对观测分布式系统所需的规模和协同。

Prometheus 于 [2012 年在 SoundCloud](https://promlabs.com/blog/2022/11/24/prometheus-turns-10/) 起步，由刚离开 Google 的工程师构建，他们想要的是自己内部用惯的那套性质：维度数据模型、拉取式采集路径，以及一门同时理解这两者的查询语言。Julius Volz 就在那一年写出了 PromQL 的第一种形态，作为原型的一部分，那个原型已经能抓取、存储和画图了。[公开宣布](https://developers.soundcloud.com/blog/prometheus-monitoring-at-soundcloud/)是在 2015 年 1 月。自那以后，这门语言和这套类型就是一对，这也是为什么今天读 PromQL 的人，面对的是一套已有十多年历史的数据模型。

这个模型之所以扩散开，是有原因的。2016 年 5 月，云原生计算基金会[接受 Prometheus 作为其第二个托管项目](https://prometheus.io/blog/2016/05/09/prometheus-to-join-the-cloud-native-computing-foundation/)，紧随 Kubernetes 之后。Prometheus 是为这样一种环境构建的：实例短暂存在，身份是一组 label 而不是主机名。而这正是 Kubernetes 后来在全世界铺开的环境。一整代平台团队同时继承了这两者。这就是为什么那么多组织跑着他们从未刻意选择的 PromQL dashboard 与告警。

要理解为什么 Prometheus 指标值得拥有自己的查询语言，必须先理解它们的生命周期。我们走一遍 Prometheus 指标的生命周期：

![Prometheus 指标生命周期](https://clickhouse.com/uploads/blogimage1_a714783ac5.png)

### 为拉取而暴露

在 Prometheus 的设计里，应用不主动把指标发给接收方，而是在一个 HTTP 端点上暴露当前状态，然后等着。那个载荷里没有时间戳、没有历史，也没有任何「一定有人会来读」的承诺。

这单个决策塑造了 Prometheus 数据被采集、存储、查询的几乎所有方面。一个埋点过的服务不需要投递缓冲区、不需要后端地址，也不需要处理监控系统变慢或不可用。它只负责暴露当前状态。这让应用很易于埋点——更重的工作（采集、定时、存储、失败处理）被推到了下游。

代价是应用对时间一无所知，于是每一个关于时间的问题都得由别的东西、在别的地方回答。一个看似简单的采集选择，成了整个系统的地基。

> 💡 **译注**：拉取模型是 PromQL 语义的源头，不是巧合。因为时间戳由采集器在抓取那一刻打上，所以同一个时间窗口内不同序列的样本数可能不等、采样间隔会漂移，`irate()`/`rate()` 必须靠外推去够到窗口边界；反过来，如果是推送模型、时间戳由发送方给定，这些问题会变成「时钟偏移」而不是「采样不规则」。理解这一点，就理解了为什么 PromQL 的函数签名里到处是 range vector 而不是简单的 `GROUP BY time`。

### 为采集而抓取

采集器按固定间隔拉取每个端点，时间线就在那一刻被创建。应用贡献的是一个值。值可以是单调递增的 counter、任意增减的 gauge、分桶测量的 histogram，或者聚合测量的 summary。这四种核心 Prometheus 指标类型可以在官方文档[这里](https://prometheus.io/docs/concepts/metric_types/)看到更多说明。但它们全都没有时间戳。贡献时间戳的是采集器，具体说是在抓取的那一刻。

拉取带来了目标发现、抓取本身即健康信号，以及一种在指标系统退化时天然保护应用的设计。代价是它不给你一条规整的时间线。间隔会在负载下漂移，抓取会失败留下空洞，目标会随着每次部署出现和消失。两条描述同一请求路径的序列，在同一个窗口内可能持有不同数量的样本。

### 为存储而编码

因为一次抓取只携带当前状态，其余含义必须由类型来承载。这就是为什么 Prometheus 的类型放在普通数值列旁边显得不寻常。

gauge 是直白的情况，读到什么就是什么。counter 不是。它只增不减，除了作为两次读取之间的差值毫无意义，而进程重启时它会归零。histogram 更复杂：一次抓取无法承载一个分布，所以 histogram 以一族累积桶序列的形式发布，它们共享一个 `le` label（即 “less than or equal to” 的缩写），只有把这些兄弟序列重新组合起来，分布才存在。

类型是一份契约。它声明了这个数字允许被如何解释，也携带了列定义无法表达的信息。

### 为观测而查询

等到查询执行时，前面三个决策已经定好了它的前提。

以 `irate(http_requests_total[5m])` 为例。计数归零必须被读成重启，而不是掉了几百万。样本很少正好落在窗口边界上，所以结果必须靠外推够到区间的边缘。间隔是变化的，所以窗口不能假定固定样本数。每一条都直接源自暴露方式、抓取方式和编码方式。

`histogram_quantile(0.95, ...)` 从另一个方向继承同样的负担。它按 `le` 重新分组兄弟桶序列，按顺序合并它们的计数，然后在承载目标排名的那个桶内部做插值。

**这就是为什么 Prometheus 指标值得拥有自己的语言；也是为什么 PromQL 作为一门独立的语言存在。** 它承载了一个为不可预测投递而生的数据模型所积累的知识，并把这份知识应用到每一次查询上，而不要求坐在键盘前的人记住其中任何一条。

在这个预览之前，在 ClickHouse 里用 PromQL 查询 Prometheus 指标没有标准做法。团队要么把查询重写成 SQL，要么自己搭建并维护一层 PromQL 到 SQL 的翻译。

这一切都能用 SQL 表达，但要正确翻译很难。每个 PromQL 函数都带着边界条件，哪怕在重置处理上有一处细微差别，也会产出一条看起来合理、结果却不同的查询。迁移期间，这种不一致恰好会在最不该出问题的时刻摧毁信心。

在 ClickHouse 内部求值 PromQL，把这份责任交给了服务器。它让我们能保留这门语言的确切语义，产出一致的结果——正是用户本来就从 Prometheus 期待的结果。这种一致性让团队有信心：迁移不会悄悄改变 dashboard、告警或查询的含义。ClickHouse 如何高效做到这一点本身就是一个题目，我们会在另一篇文章里讲。

我们对性能很偏执，而这份偏执延伸到 SQL 的边界之外。把 PromQL 转译成 SQL 不是我们的全部责任，把 PromQL 转译成*高性能的* SQL 才是，而我们乐于承担这个责任。

## 私有预览里有什么？

一个 Prometheus 部署干四件事：某个东西抓取目标，某个东西存储样本，某个东西回答查询，某个东西评估规则。

**这个预览接管的是存储与查询。**

采集不变。继续用你已经在跑的 Prometheus server、agent 或 OpenTelemetry collector，继续用你调好的抓取配置。ClickHouse 通过 Prometheus remote-write v1 协议接收它们产生的数据。

样本落到一张 `TimeSeries` 表里，它存储指标元数据、一组 label 和带时间戳的值。检索就是 PromQL 登场的地方。任何已经对接 Prometheus HTTP API 的工具，都可以指向这个服务来查询。Prometheus server 可以把这张表当作 remote-read 后端。`clickhouse-client` 通过它的 `promql` 方言直接求值 PromQL。SQL 则通过 `prometheusQuery` 与 `prometheusQueryRange` 表函数访问它。这四条路径跑的都是服务器内同一套 PromQL 实现，所以无论从哪个入口发，同一个查询含义相同。

最后，如果你在找一个告警评估工具，把 Alerting Rules 和 Recording Rules 带进 ClickHouse，请关注后续公告。

![在 ClickHouse 中存储 Prometheus 指标的私有预览架构](https://clickhouse.com/uploads/blogimage2_3e3b048848.png)

## 怎么把指标送进来？

等你的 ClickHouse Cloud 服务被我们的支持团队升级之后，创建一张 `TimeSeries` 表。列清单是可选的，默认值就是个合理的起点。

```sql
CREATE DATABASE prometheus;
CREATE TABLE prometheus.metrics ENGINE = TimeSeries;
```

如果你跑 Prometheus，把这个端点加为 remote-write 目标：

```yaml
remote_write:
  - url: https://your-service.clickhouse.cloud:8443/prometheus/api/v1/write?database=prometheus&table=metrics
    basic_auth:
      username: default
      password: <password>
```

如果你用 OpenTelemetry Collector 采集指标，就用 Prometheus remote-write exporter：

```yaml
extensions:
  basicauth/demo:
    client_auth: { username: default, password: "<password>" }
...
exporters:
  prometheusremotewrite:
    endpoint: https://your-service.clickhouse.cloud:8443/prometheus/api/v1/write?database=prometheus&table=metrics
    auth:
      auth: { authenticator: basicauth/demo }
```

## 怎么查？

查询 Prometheus server 有很多方式，各有优劣。这里是你能用的全部方式：

{{< figure src="/images/posts/clickhouse/blog-0580-introducing-promql/01-flow.svg" caption="四条查询入口收敛到同一个实现：Grafana / Prometheus 兼容 HTTP API、remote-read、clickhouse-client 的 promql 方言、以及 SQL 表函数，最终都由服务器内的同一个 PromQL 求值器处理，所以入口不同不改变查询含义。" >}}

### 通过 Grafana

把一个 Grafana 的 Prometheus 数据源指向本服务。URL 在 `/api/v1` 之前就结束，表的选择通过查询参数传递：

```yaml
apiVersion: 1
datasources:
  - name: ClickHouse Prometheus
    type: prometheus
    access: proxy
    url: https://your-service.clickhouse.cloud:8443/prometheus
    basicAuth: true
    basicAuthUser: default
    jsonData:
      httpMethod: GET
      customQueryParameters: database=prometheus&table=metrics
```

### 通过 curl

```bash
curl --user default:<password> --get \
  "https://your-service.clickhouse.cloud:8443/prometheus/api/v1/query" \
  --data-urlencode "query=rate(http_requests_total[5m])" \
  --data-urlencode "database=prometheus" \
  --data-urlencode "table=metrics"
```

### 通过 clickhouse-client CLI

```bash
clickhouse-client \
  --dialect promql \
  --promql_database prometheus \
  --promql_table metrics \
  --query 'rate(http_requests_total[5m])'
```

### 在 ClickHouse 会话里通过 SQL

```sql
SELECT
    tags['service'] AS service,
    time_series
FROM prometheusQueryRange(
    prometheus.metrics,
    'sum by (service) (rate(http_requests_total[5m]))',
    now() - INTERVAL 1 HOUR,
    now(),
    INTERVAL 1 MINUTE
);
```

## 以及，通过 ClickStack

作为同一个私有预览的一部分，ClickStack 把 `TimeSeries` 表暴露为 PromQL 数据源。数据源配置好之后，你在图表编辑器里写 PromQL，ClickStack 会通过后端由 ClickHouse 支撑的 Prometheus 兼容接口把它发出去。

预览覆盖图表、dashboard、序列查询和标量查询。ClickStack 也能把 PromQL 代理到外部的 Prometheus 兼容端点，所以存放在 ClickHouse 之外的指标也能通过同一个接口读取。

私有预览的重点是通过图表和 dashboard 探索指标。你直接在图表编辑器里写 PromQL；可视化 PromQL 查询构建器、以及对 PromQL 查询告警，暂时还不支持。

ClickStack 还支持在 PromQL 查询里使用变量，让你把过滤值传进表达式，并在指标、日志、trace 之间统一过滤条件。我们正在积极扩展这块集成。

[演示视频（mp4）](https://clickhouse.com/uploads/export_1789394191651_web_louder_5c28d31f3b.mp4)

在写入方面，发往 `TimeSeries` 表的指标需要走上面展示的 Prometheus remote-write 管道。ClickStack 标准的 OTLP 管道不会填充这些表。如果你已经在用 OpenTelemetry Collector，配置它的 Prometheus remote-write exporter，把指标发到这张表。

> **Note：** ClickStack 也通过一种专用的数据源类型支持 OpenTelemetry 指标，这一点没有变化。未来我们会探索通过 `TimeSeries` 引擎支持 OpenTelemetry 指标——从而把 Prometheus 与 OpenTelemetry 指标统一到单一数据源类型下，并让 OTel 指标也能用 PromQL 查询。

## 未来计划支持什么？

**方言覆盖**已超过 85%，我们正朝着 100% 推进，顺序是「一次解锁最多 dashboard」。如果你喜欢的函数或操作符还不在支持范围内，把你那些不被支持的查询发给我们，是让支持落地的最好方式。完整的「支持 / 不支持」清单见文档[这里](https://clickhouse.com/docs/reference/functions/table-functions/prometheusQueryRange)。

**降采样**是个常被提到的话题。它比「给表加一个 TTL 然后宣布功能完成」复杂得多。我们想发布的降采样特性，不是按更粗的粒度存一份数据副本，而是在合适的时候做可配置的 compaction。

**Native Histograms** 是 Prometheus 生态新引入的数据结构，这个新结构需要我们从一开始就给予恰当的重视，争取一次做对。

**RecordingRules 与 AlertingRules** 是 Prometheus 生态的核心组件，我们已经计划在后续博客里宣布迁移这些规则的方案。

**OpenMetrics** 与 **remote-write v2 协议**正开始在类似的技术中出现，我们计划扩充支持的协议清单，同时通过官方 [OTEL ClickHouse Exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/clickhouseexporter/README.md) 支持直接插入。

## 哪里可以读到更多？

PromQL 接口的资料可以在官方文档[这里](https://clickhouse.com/docs/concepts/features/interfaces/prometheus)找到，支持的 PromQL 函数与操作符清单在[这里](https://clickhouse.com/docs/reference/functions/table-functions/prometheusQueryRange#supported-promql-features)。

我们会在后续博客里讲 `TimeSeries` 表引擎的技术内幕，如果想先睹为快，可以读这张表引擎的官方文档[这里](https://clickhouse.com/docs/engines/table-engines/special/time_series)。

任何问题、好奇之处、想给的反馈，都可以在我们的社区 Slack 的 #promql 频道提出。

## 怎么加入私有预览？

这个预览把 Prometheus 指标带进 ClickHouse 做存储与查询，同时保留用户已经习惯的 PromQL 语义。

私有预览今天开放，名额有限。[在这里注册](https://clickhouse.com/cloud/promql-support-waitlist)，并告诉我们：

- 你的指标规模有多大、基数有多高。
- 你的 dashboard 和告警里实际包含哪些 PromQL。
- 需要满足什么条件，你才会从今天跑的指标系统迁走。

如果你已经在和 ClickHouse 的客户团队对接，也可以向他们提一下这个预览。想了解这个特性的更多信息，读[PromQL 文档](https://clickhouse.com/docs/concepts/features/interfaces/prometheus)。

你的反馈会帮助塑造接下来做什么。

祝监控愉快！

## 总结

- **接管的是四个职责中的两个**：Prometheus 部署要抓取、存储、查询、评估规则；本预览只接管存储与查询，采集侧（Prometheus server / agent / OTel Collector 及其抓取配置）原样保留，改动面因此很小。
- **四种查询入口、一套实现**：Prometheus HTTP API、remote-read、`clickhouse-client --dialect promql`、`prometheusQuery(Range)` 表函数，全部在服务器内跑同一个 PromQL 引擎，所以入口选择不影响结果——这一点比「多支持一种入口」更重要。
- **PromQL 不是 SQL 的语法糖**：拉取式采集决定了时间戳由抓取时刻产生、间隔会漂移；counter 归零必须解释成重启；histogram 的分布要靠 `le` 桶家族重组。把这些语义留在服务器里实现，比让每个团队自己写 PromQL→SQL 翻译层更可靠。
- **预览的边界要记清**：没有可视化查询构建器、没有基于 PromQL 的告警、没有 Native Histograms / OpenMetrics / remote-write v2 / 降采样；ClickStack 标准 OTLP 管道也**不会**写入 `TimeSeries` 表，必须走 remote-write exporter。
- **迁移顺序**：先用它替掉存储与查询（只读路径），确认 dashboard 与告警查询结果不变，再等 Recording Rules / Alerting Rules 的迁移方案落地——规则迁移才是真正有状态、易出错的一步。
- 一句话：它不要求你放弃 PromQL，而是要求你放弃「Prometheus 必须自己存指标」这个假设。
