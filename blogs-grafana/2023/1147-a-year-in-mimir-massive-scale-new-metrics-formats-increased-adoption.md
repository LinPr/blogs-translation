# Mimir 这一年：超大规模、新的指标格式、越来越多人采用

> 原文标题：A year in Mimir: Massive scale, new metrics formats, increased adoption
> 原文链接：https://grafana.com/blog/a-year-in-mimir-massive-scale-new-metrics-formats-increased-adoption/
> 发布日期：2023-03-28

---

## 核心要点

- Mimir 在单租户 1,000,000,000（10 亿）活跃序列的负载下完成压测，测试集群规模约 1,500 个副本、7,000 CPU 核、30 TiB 内存，压测中发现并修复的问题直接带来了性能提升。
- 分片查询引擎把一次查询拆到多个 CPU 核与多台机器并行：time splitting 按时间切片，query sharding 按序列分片，后者让高基数、CPU 密集型查询的执行时间缩短约 10 倍。
- Mimir 从「Prometheus 原生」变成「所有指标的单一 TSDB」：2022 年 8 月起开源了 Datadog、InfluxDB、Graphite 三个写代理，随后通过 OTel Collector 支持 OpenTelemetry，用户不必改代码。
- Mimir 2.2 引入乱序样本写入的实验性支持，打破 Prometheus TSDB「只接受 1 小时内有序样本」的限制，让 Mimir 从长期存储升级为通用 TSDB。
- 2023 年的路线图是原生直方图（native histograms）与更简化的部署模式；GitHub star 数约 3,000 并在增长。
- 调研数据：68% 的活跃 Grafana 用户配置了至少 4 个数据源，其中 28% 接了 10 个以上——这正是催生「一个 TSDB 收所有指标」的现实压力。

## 导读

这是 Grafana Mimir 发布一周年的复盘：它要回答的是「一个开源 TSDB 到底能不能扛住 10 亿活跃序列」这个问题。答案是分三块给出的——规模上做过 10 亿序列压测，查询上靠时间切片与 query sharding 把单查询并行化到多机，兼容性上用写代理把 Datadog、InfluxDB、Graphite、OpenTelemetry 的数据都收进同一个存储。文章还交代了乱序样本写入为什么重要，以及下一年的重点是原生直方图和更简单的部署模式。读完之后，你能判断 Mimir 与 Prometheus 长期存储方案之间的边界在哪里。

---

当初我们[把 Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 引入开源生态时，并没有掩饰自己的野心。在把一些[更简单的问题](https://grafana.com/blog/2022/03/30/qa-with-our-ceo-about-grafana-mimir/?pg=blog&plcmt=body-txt)回答完之后（顺便记录一下：Mimir 这个名字来自[北欧神话](https://en.wikipedia.org/wiki/M%C3%ADmir)，读作 [/mɪ'mir/](https://itinerarium.github.io/phoneme-synthesis/?w=/m%C9%AA%27mir/)），我们很快就着手兑现承诺：做出世界上最可扩展、性能最好的开源时间序列数据库（TSDB）。

自[一年前发布 Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt) 以来，我们一直把精力放在强化 Mimir 的核心能力上：提供真正的大规模——[10 亿活跃序列乃至更多](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)，同时具备[易部署](https://grafana.com/docs/mimir/latest/operators-guide/getting-started/?pg=blog&plcmt=body-txt)、多租户、持久化存储、高可用和[极快的查询性能](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=blog&plcmt=body-txt)。我们也扩展了 Mimir 的互操作性：开源了写代理，可以原生摄入不同的指标格式（再也不用改你的代码了），并引入乱序样本摄入。

为了管好这些指标，Grafana Mimir——以及由 Mimir 驱动的 Grafana Cloud Metrics 与 Grafana Enterprise Metrics——提供了一整套既大规模又灵活的功能。另外，我们还希望在开源社区里建立起对这套 TSDB 的信心，所以从一开始就在 Grafana Labs 内部完整地吃自己的狗粮。

「很酷的一点是，Mimir 里发布的功能已经在 Grafana Labs 的 [Grafana Cloud] 上跑了好几个月，从小集群到非常大的集群都有，」Grafana Labs 软件工程师 Marco Pracucci 在[「Grafana's Big Tent」播客](https://grafana.com/blog/2022/05/03/grafana-mimir-maintainers-tell-all/?pg=blog&plcmt=body-txt)上说。「这就是我们对这套系统稳定性有信心的原因。」

或者用 Grafana Labs 首席软件工程师 Cyril Tovena 在同一期播客里的说法：「它已经久经实战检验。」

如今，Mimir 在 GitHub 上有大约 [3,000 个 star](https://star-history.com/#grafana/mimir&Date) 并仍在增长，我们很兴奋能继续打造下一代 TSDB，让它更高效、更省钱。下面来看看 Mimir 今天走到哪里——以及未来要往哪里去。

## 扩展到 10 亿活跃序列？已完成。

整个行业对大规模采集指标的需求从未止歇，这种规模在几年前还无法想象。在 Grafana Labs，我们看到越来越多的客户需要从各种数据源抓取数亿条活跃时间序列。在最近的 [Grafana Labs 可观测性调研](https://grafana.com/observability-survey-2023/?pg=blog&plcmt=body-txt)中，68% 的活跃 Grafana 用户表示他们在 Grafana 中至少配置了 4 个数据源，其中 28% 的数据源数量在 10 个以上。

在把工具交付给用户之前，我们要先确认跑在 Mimir 上的 Grafana Cloud 能从容支撑这种规模。于是在 2021 年，我们用开源性能测试工具 [Grafana k6](https://k6.io/) 对 Mimir 做了大规模压测，场景是单一租户下 1,000,000,000（没错，是「十亿」）活跃序列。测试过程中我们发现并修复了若干问题，这些修复显著提升了 Mimir 的性能。

想了解更多，可以读我们的[这篇博客：我们如何把新的 Prometheus TSDB Grafana Mimir 扩展到 10 亿活跃序列](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)。你也可以在跨越 1,500 个副本、约 7,000 个 CPU 核、30 TiB 内存的 Grafana Mimir 集群上运行[这个 Grafana k6 脚本](https://github.com/grafana/mimir/tree/main/operations/k6)来复现我们的结果。

## 查询快 10 倍

随着越来越多组织转向分布式基础设施，跨多台机器高效查询数据的需求也更强了。但这往往意味着一条查询里带着高基数数据，横跨多个时间序列、集群和 namespace。

为了解决这个问题，我们把 Mimir 建在[微服务架构](https://grafana.com/docs/mimir/latest/operators-guide/architecture/about-grafana-mimir-architecture/?pg=blog&plcmt=body-txt)之上，因此 Mimir 的[所有组件](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/?pg=blog&plcmt=body-txt)都可以水平扩展。其中一个组件是负责执行查询的 [querier](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/querier/?pg=blog&plcmt=body-txt)。随着我们扩展并摄入更多指标，不仅要以更高吞吐量处理查询，Mimir 还得在不牺牲性能的前提下扛住更大、基数更高的查询。

为了突破单线程执行查询的限制，我们引入了两种分片技术，让一条查询可以跨多个 CPU 核和多台机器并行执行：**time splitting**（时间切片）和 **query sharding**（查询分片）。借助这个分片查询引擎，Mimir 能跑出极快的高基数查询——仅 query sharding 一项，就让高基数、CPU 密集型查询的执行时间缩短了 10 倍。

![分片查询引擎：query frontend 先按时间把查询切成多个子查询（time splitting），querier 再把每个子查询按序列分片（query sharding），并行打到 ingester 与 store-gateway 上，最后在 frontend 合并结果——一条查询因此能吃满多个 CPU 核和多台机器。](/images/posts/grafana/1147-a-year-in-mimir-massive-scale-new-metrics-formats-increased-adoption/01-query-sharding.svg)

可以看我们[关于 Mimir 查询性能的博客](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=blog&plcmt=body-txt)，以及在 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/operators-guide/architecture/query-sharding/?pg=blog&plcmt=body-txt)里了解 query sharding 的工作方式。

## 一个 TSDB 收下你所有指标

随着去年 8 月 Mimir 写代理的发布，这个开源项目变成了一个全能型 TSDB。

发布 Mimir 时，我们的重点是原生摄入 Prometheus 指标。但四个月之内，我们就[开源了三个写代理](https://github.com/grafana/mimir-proxies)，用来摄入 Datadog、InfluxDB 和 Graphite 的指标。[OpenTelemetry](https://grafana.com/docs/mimir/latest/operators-guide/configure/configure-otel-collector/?pg=blog&plcmt=body-txt) 也很快通过 OpenTelemetry Collector（OTel Collector）跟上了。

有了这些代理，用户不必改代码就能把指标摄入 Mimir。毕竟 Mimir 的愿景不是做最好的、最可扩展的 Prometheus 后端，而是做最好的、最可扩展的时间序列数据库——就这样。

要开始摄入 Datadog、InfluxDB 和 Graphite 指标，请看我们[关于 Mimir 扩展互操作性的博客](https://grafana.com/blog/2022/07/25/new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/?pg=blog&plcmt=body-txt)。关于 OpenTelemetry 的更多内容，请看 [Mimir 文档](https://grafana.com/docs/mimir/latest/operators-guide/configure/configure-otel-collector/?pg=blog&plcmt=body-txt)。

![写入侧的互操作层：Datadog、InfluxDB、Graphite 各自经对应的写代理转换成 Prometheus 兼容格式，OpenTelemetry 走 OTel Collector 的 remote write exporter，最终都落到同一套 Mimir 存储里。](/images/posts/grafana/1147-a-year-in-mimir-massive-scale-new-metrics-formats-increased-adoption/02-ingest-formats.svg)

## 不要求严格时间顺序也能写入数据

传统上，Prometheus TSDB 只接受 1 小时以内、且时间有序的样本，其余一律丢弃。由于 Prometheus 采用拉取模型、按固定节奏抓取数据，这对用户来说其实算不上多大的限制；但确实有几类场景需要乱序支持。（想想那些被编程为异步写指标的 IoT 设备。）而且，随着可观测性扩展到不同行业和用例，有序采样的限制对某些方案来说可能就成了拦路虎。

[Grafana Mimir 2.2](https://grafana.com/docs/mimir/latest/release-notes/v2.2/?pg=blog&plcmt=body-txt) 带来了接受乱序样本的实验性支持。有了乱序支持，Grafana Mimir 可以接受任何需要写入旧样本的指标系统的时序数据。这让 Grafana Mimir 成为[一个通用 TSDB](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt)，而不只是长期存储。

> 💡 **译注**：Prometheus 的拉取模型意味着样本天然按抓取顺序到达，所以「乱序样本一律丢弃」在纯 pull 场景下几乎不出问题；但一旦数据来自 push 型系统（IoT 设备离线缓存后补传、边缘网关批量上报、跨地域链路延迟），样本就会迟到且顺序打乱。Mimir 要当「通用 TSDB」，就必须能接住这类数据，否则用户只能回头改采集端。

了解更多，请参考我们[关于乱序样本摄入的博客](https://grafana.com/blog/2022/09/07/new-in-grafana-mimir-introducing-out-of-order-sample-ingestion/?pg=blog&plcmt=body-txt)以及相关的 TK 文档。

## Grafana Mimir 的下一步

随着项目在 GitHub 上的热度持续上升，来自各类公司的用户也在增加，比如 [Adobe](https://grafana.com/blog/2023/01/13/reduce-mean-time-to-hello-world-with-opentelemetry-grafana-mimir-grafana-tempo-and-grafana-inside-adobes-observability-stack/?pg=blog&plcmt=body-txt)——他们在 [ObservabilityCON 2022 的一场分享](https://grafana.com/go/observabilitycon/2022/observability-strategy-adobe-with-open-telemetry-grafana-mimir-and-tempo/?pg=blog&plcmt=body-txt)（现可点播）中讲了自家基于 OpenTelemetry、Grafana Mimir 和 Grafana Tempo 的可观测性栈；还有 Pipedrive，他们立刻看到了 Mimir 的优势。

「迁移到 Mimir 最大的好处，是解决了我们面临的 Prometheus 扩展性上限，」Pipedrive 基础设施团队负责人 Karl-Martin Karlson 在 Grafana Labs 的博客中写道。「随着 Pipedrive 的服务每天暴露越来越多的指标，迁移到 Mimir 给了我们大得多的扩展空间。」

在指标热度持续上升、客户[投入 Grafana Enterprise Metrics](https://grafana.com/blog/2022/07/28/how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits/?pg=blog&plcmt=body-txt) 与 Grafana Cloud 的同时，团队正打算在未来一年扩大 Mimir 的覆盖范围。这包括支持 [Prometheus 新的原生直方图（native histograms）](https://promcon.io/2022-munich/talks/native-histograms-in-prometheus/)，以及更简化的部署模式以便更容易地扩展。请关注日志、追踪、测试、可维护性等众多方面的后续改进。说到底，我们的目标是成为存储你所有指标的那一个最好的工具。

想了解 Grafana Labs 团队如何打造出最可扩展、性能最好的 TSDB，可以听「Grafana's Big Tent」播客的[这期 Mimir 专题](https://grafana.com/blog/2022/05/03/grafana-mimir-maintainers-tell-all/?pg=blog&plcmt=body-txt)。

你也可以在「[Intro to Grafana Mimir](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)」网络研讨会上了解如何上手 Grafana Mimir，免费点播；或者直接在 [GitHub](https://github.com/grafana/mimir) 上看 Mimir。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最省事的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **规模是压出来的，不是宣称的**：10 亿活跃序列的单租户压测跑了 1,500 副本、7,000 核、30 TiB 内存，压测期间发现的问题再回灌成性能改进——这条路径比任何 benchmark 数字都更能说明 Mimir 的稳定性来源。
- **查询性能靠「拆」**：time splitting 解决「一条查询时间跨度太长」，query sharding 解决「一条查询要扫的序列太多」，两者叠加才能让高基数查询真正并行，单靠加机器收效有限。
- **互操作性是 Mimir 与 Prometheus 长期存储的分水岭**：写代理让 Datadog、InfluxDB、Graphite 的数据不必改代码就能进来，OTel Collector 再把 OpenTelemetry 接上；目标是「一个 TSDB 收所有指标」，而不只是「更快的 Prometheus 后端」。
- **乱序写入把 Mimir 从长期存储推到通用 TSDB**：只要数据源是 push 型或存在离线补传，有序采样的限制就会变成硬约束；2.2 的实验性支持正是为这类场景开路，但注意它当时仍是实验特性。
- **看到路线图要分清「已有」与「将做」**：原生直方图、简化部署模式在本文发布时仍属未来计划，读旧文时不要把愿景当成现状。
- 一句话：Mimir 这一年的主线是把「规模」「查询」「格式兼容」三件事分别做到可用，再用多租户与持久化存储把它们缝成一个产品。
