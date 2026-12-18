# Loki：受 Prometheus 启发、面向云原生的开源日志系统

> 原文标题：Loki: Prometheus-inspired, open source logging for cloud natives
> 原文链接：https://grafana.com/blog/loki-prometheus-inspired-open-source-logging-for-cloud-natives/
> 发布日期：2018-12-13

---

## 核心要点

- Loki 的设计目标只有一条主线：只做 grep，不做全文索引，因此日志可以「便宜到不需要劝人少打日志」；数据全部放对象存储（如 S3），索引放 Cassandra/Bigtable/DynamoDB。
- 写入路径由 promtail → distributor → ingester 组成：distributor 对日志标签做一致性哈希把同一 stream 固定路由到同一个 ingester，ingester 把日志 gzip 成 chunk 攒满后刷盘，默认复制 3 份。
- promtail 复用 Prometheus 的 relabel 规则，使日志和指标共享 namespace / service / instance 等标签，这是「从指标告警一键跳到对应日志」的前提。
- 读取路径靠 querier：先用标签与时间范围在索引里裁出匹配的 chunk，再解压 grep，同时向 ingester 补取尚未 flush 的热数据；当时单次查询由单个 querier 完成，尚未做分布式 grep。
- 可扩展性来自「无状态 + 分片」：distributor/querier 可水平扩，ingester 有状态但内置 ring 拓扑变更后的 chunk 再均衡，相关代码来自已生产运行两年多的 Cortex。
- 2018 年 12 月发布时 Loki 仍是 alpha，官方明确不建议用于生产；作者也承认它只擅长 grep，告警和 dashboard 这类场景仍应交给指标。

## 导读

这篇是 Loki 在国内 DevOpsDays 演讲的配套文章，也是 Loki 发布当天最有信息量的一手材料：它不只宣布一个新项目，而是把「为什么现有日志方案不够用」讲透了——pod 一被替换日志就永久丢失、kubectl 只留最近日志、从 Grafana 跳到 CLI 再跳回来太痛苦、而成熟的商业方案又贵到让人被迫少打日志。作者的取舍很激进：放弃全文索引，只保留标签索引 + 暴力 grep，用对象存储换来近乎无限的留存。读完之后你能画出 Loki 的读写两条链路，理解它为什么能便宜，也能判断它在你的场景里哪里会撞墙——比如它当时并不适合做告警和 dashboard 的数据源。

---

### 引言

这篇博客是我在 <https://devopsdaysindia.org> 演讲的配套文章。我会聊动机、架构，以及 Grafana 里日志功能的未来！直接开始吧。演讲幻灯片在这里：<https://speakerdeck.com/gouthamve/devopsdaysindia-2018-loki-prometheus-but-for-logs>

### 动机

Grafana 是时序数据事实上的 dashboard 方案。它支持 40 多种数据源（截至本文写作时），而且随着 teams、folders 等新功能的加入，dashboard 这条故事线已经相当成熟。现在，我们想从「一个 dashboard 方案」走向「一个可观测性平台」，成为系统着火时你第一时间会去的地方。

### 完整可观测性

可观测性。关于它到底指什么，外面有很多定义。对我来说，可观测性就是能看清你的系统以及它们如何运行、表现如何。我很喜欢把可观测性拆成三部分（或者说三根支柱）的模型：metrics、logs 和 traces；三者互相补充，帮你快速定位问题出在哪。

下面这个例子说明了我在工作中是如何处理故障的：

Prometheus 发来一条告警说某个东西不对，我打开对应服务的 dashboard。如果我发现某个 panel 或图表有异常，我会把查询放到 Grafana 新的 [Explore UI](https://grafana.com/blog/2018/09/21/grafanas-explore-ui-taking-a-deeper-dive-into-data-with-prometheus-queries/?pg=loki-prometheus-inspired-open-source-logging-for-cloud-natives&plcmt=in-text) 里深挖。比如我发现某个服务在抛 500 错误，我会试着搞清楚是某个特定的 handler/route 在抛，还是所有实例都在抛，等等。

下一步，一旦我对「哪里出错、错在哪一层」有了大致的心智模型，我就去看日志。在 Loki 之前，我一直用 [kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl/#install-kubectl) 拿到相关日志，看看具体报错是什么、我能不能做点什么。这对错误类问题很有效，但有时候我是因为延迟升高被 paged 的。这种情况下，我能从 trace 里得到更多信息：哪里慢、哪个方法/操作/函数慢。我们用 [Jaeger](https://www.jaegertracing.io/) 拿 trace。

虽然这些东西并不总能直接告诉我到底哪里错了，但通常都能让我足够接近，去看代码并定位问题。然后我要么扩容服务（如果是服务过载），要么部署修复。

### 日志

Prometheus 很好用，Jaeger 也快到位了，kubectl 还算凑合。标签模型足够强大，能让我查到出错服务的根因。如果我发现是 ingester 服务在报错，我会执行：`kubectl --namespace prod logs -l name=ingester | grep XXX`，拿到相关日志并在里面 grep。

如果我发现是某个特定实例在报错，或者我想 tail 某个服务的日志，那就只能用单个 pod 去 tail，因为 kubectl 不支持基于 label selector 去 tail。这不理想，但对大多数场景够用。

只要 pod 不崩溃、不被替换，这套做法是可行的。可一旦 pod 或节点被终止，日志就永久丢了。另外 kubectl 只保留最近的日志，所以当我们想要前一天或更早的日志时就是瞎的。再者，在 Grafana 和 CLI 之间来回跳也不理想。我们需要一个能减少上下文切换的方案，而我们调研过的很多方案要么贵得离谱，要么扩展性很差。

这也在意料之中，因为它们做的事情远远多于 select + grep，而后者本质上就是我们需要的。看完现有方案之后，我们决定自己造一个。

### Loki

对任何开源方案都不满意，我们开始和人聊，然后发现非常多的人有同样的痛点。事实上，我后来意识到，即使在今天，很多开发者仍然在 SSH 上机器 grep/tail 日志！他们用的方案要么太贵，要么不够稳定。甚至有人在被要求少打日志——我们认为这对日志来说是反模式。我们觉得可以做一个东西，既给自己用，也给更广泛的开源社区用。我们只有一个主要目标：

- 保持简单。只支持 grep！

保持简单。只支持 grep！

下面这条来自 [@alicegoldfuss](https://twitter.com/alicegoldfuss) 的推文不是背书，只是用来说明 Loki 试图解决的问题

- 我们还有另外几个目标：

  - 日志应该便宜。不应该有人被要求少打日志。
  - 易于运维和扩展
  - metrics、logs（以及之后的 traces）需要能协同工作

最后一点很重要。我们已经在用 [Prometheus](https://grafana.com/oss/prometheus/?pg=loki-prometheus-inspired-open-source-logging-for-cloud-natives&plcmt=in-text) 采集指标相关的元数据，我们希望把这些元数据用于日志关联。比如 Prometheus 给每条指标打上 namespace、service name、instance ip 等标签。当我收到告警时，就用这些元数据判断该去哪里找日志。如果我们能让日志也带上同样的元数据，就能在指标和日志之间无缝切换。我们写的内部设计文档在[这里](https://docs.google.com/document/d/11tjK_lvp1-SVsFZjgOTr1vV3-q6vBAsZYIQ5ZeYBkyM/edit)。下面是 Loki 的演示视频：

#### 视频：Loki - 受 Prometheus 启发、面向云原生的开源日志系统

> 💡 **译注**：这里的「元数据对齐」是可观测性里最容易被低估的一环。指标侧的高基数标签（比如 pod 名、instance IP）在 Prometheus 里往往被当成成本负担，但在日志关联场景里恰恰是钥匙：只有日志和指标共享同一套标签语义（同源、同 relabel 规则），Grafana 里才能从一条曲线点进对应时间窗的日志流。Loki 后来把这套约定固化成「日志流 = 标签集 + 时间戳 + 日志行」，正是为了避免为每条日志建索引。

### 架构

靠着构建和运维 [Cortex](https://github.com/cortexproject/cortex)——我们作为服务运行的水平可扩展、分布式版 Prometheus——的经验，我们得出了下面的架构：

日志架构！

指标与日志之间的元数据匹配对我们至关重要，所以最初我们决定只针对 Kubernetes。思路是：在每个节点上跑一个日志采集 agent，用它收集日志，与 Kubernetes API 对话以确定日志正确的元数据，然后把日志发到一个中心服务，我们就能在 Grafana 里展示这些收集到的日志。

这个 agent 支持与 Prometheus 相同的配置（relabelling 规则），以保证元数据对得上。我们把这个 agent 叫做 promtail。

接下来是 Loki，可扩展的日志收集引擎。

写入路径和读取路径（查询）彼此相当解耦，分开讲会更清楚。

下图是 Loki 的写入链路：

![写入路径：promtail 采集 → distributor 按标签哈希选 ingester → ingester 把日志 gzip 成 chunk 攒满后落入对象存储，索引单独存。](/images/posts/grafana/136-loki-prometheus-inspired-open-source-logging-for-cloud-natives/01-write-path.svg)

#### Distributor

一旦 promtail 收集并发送日志给 Loki，distributor 就是第一个接收它们的组件。我们可能每秒收到数百万次写入，我们并不想把它们一来就写进数据库——那会压垮任何数据库。我们需要在数据到来时做批处理和压缩。

我们的做法是把数据构建成压缩后的 chunk，也就是在日志进来时对它们做 gzip。ingester 组件是一个有状态组件，负责构建、随后刷出这些 chunk。我们有多个 ingester，而属于同一个 stream 的日志必须始终落到同一个 ingester，这样所有相关条目才能进到同一个 chunk 里。为此我们构建了一个 ingester 的 ring 并使用一致性哈希。当一条条目进来时，distributor 对日志的标签做哈希，然后根据哈希值查出应该把这条条目发给哪个 ingester。

此外，为了冗余和韧性，我们会把它复制 n 份（默认 3 份）。

#### Ingester

现在 ingester 会接收条目并开始构建 chunk。

这基本上就是把日志 gzip 起来再追加。一旦 chunk「写满」，我们就把它刷到数据库。我们为 chunk 和索引使用不同的数据库，因为它们存储的数据类型不同。

一旦 chunk「写满」，我们就把它刷到数据库

刷出一个 chunk 之后，ingester 会创建一个新的空 chunk，把新条目加进那个 chunk 里。

#### Querier

读取路径相当简单，繁重的工作主要由 querier 完成。给定时间范围和 label selector，它会查索引找出哪些 chunk 匹配，然后在里面 grep，把结果返回给你。它也会和 ingester 通信，拿到那些尚未刷盘的最近数据。

下图是读取路径：

![读取路径：querier 先用索引把搜索范围裁到少量 chunk，再解压 grep，并合并 ingester 中尚未 flush 的热数据。](/images/posts/grafana/136-loki-prometheus-inspired-open-source-logging-for-cloud-natives/02-read-path.svg)

需要注意，目前每次查询都由单个 querier 帮你在所有相关日志里 grep。我们已经在 Cortex 里用 frontend 实现了查询并行化，同样的思路可以扩展到 Loki，实现分布式 grep，让大查询也变得足够快。

Loki：看一眼 Querier

### 可扩展性

现在来看看它是否能扩展。

1. 我们把 chunk 放进对象存储，这部分是可扩展的。
2. 我们把索引放进 Cassandra/Bigtable/DynamoDB，这些同样是可扩展的。
3. distributor 和 querier 是无状态组件，可以水平扩展。

说到 ingester，它是有状态的，但我们把完整的分片与再分片生命周期都做进去了。当一次滚动发布完成，或 ingester 被扩容/缩容时，ring 的拓扑会改变，ingester 会重新分配它们的 chunk 以匹配新拓扑。这部分代码基本来自 Cortex，而 Cortex 已经在生产环境运行了两年多。

### 注意事项

虽然这些在概念上都行得通，但随着规模增长，我们预期会撞上新的问题和限制。考虑到所有数据都会躺在 S3 这样的对象存储里，运行成本应该非常低。但你只能在数据里 grep。这可能不适合告警或构建 dashboard 之类的场景——那些你最好用指标来做。

### 结论

Loki 目前非常 alpha，不应该在生产环境使用。我们希望尽快公布和发布 Loki，以便从社区获得反馈和贡献，弄清楚什么在起作用、什么需要改进。我们相信这能帮我们在明年交付一个质量更高、更切中需求的生产版本。

Loki 可以在本地运行，也可以在 Grafana Cloud 上作为免费 demo 运行。我们非常希望你去试一试，并给我们留言告诉我们你的想法。访问 [Loki 首页](https://grafana.com/loki?pg=loki-prometheus-inspired-open-source-logging-for-cloud-natives&plcmt=in-text) 今天就上手。

## 总结

- Loki 的核心取舍是「索引标签、不索引内容」：省下的是索引存储与写入放大，付出的是每次查询必须解压 grep，因此查询速度取决于索引能裁掉多少 chunk。
- 两条链路的关键耦合点是「同一标签集的日志必须落在同一 ingester」，靠一致性哈希 + ring 保证；一旦这个前提破了，chunk 会被打散，查询会退化成扫描全量数据。
- promtail 复用 Prometheus 的 relabel 规则，是整套关联体验的地基；如果两边标签语义不一致，Loki 就只是一个便宜的日志存储，拿不到「指标→日志」的跳转收益。
- 单 querier grep 是当时最明显的天花板，官方也直说了分布式 grep 还没做；评估时要把「大范围查询」和「高并发查询」当成两个独立问题来看。
- alpha 阶段的警告（勿用于生产）与「不适合告警/dashboard」的边界必须认真对待：Alerting 需要对全量日志做持续模式匹配，这恰好是 grep-only 架构最不擅长的。
