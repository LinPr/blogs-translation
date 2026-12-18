# Grafana Tempo 随 v1.0 发布正式 GA

> 原文标题：Grafana Tempo is now GA with the release of v1.0
> 原文链接：https://grafana.com/blog/grafana-tempo-is-now-ga-with-the-release-of-v1-0/
> 发布日期：2021-06-10

---

## 核心要点

- Grafana Tempo 从 beta 晋升为 GA，[Tempo 1.0.0](https://github.com/grafana/tempo/releases/tag/v1.0.0) 正式发布，此时距 2020 年 10 月 ObservabilityCON 上的首次亮相约 8 个月。
- 规模上，Tempo 的摄入量从亮相时的约 15 万 spans/s 涨到持续 200 万+ spans/s、近 350 MB/s。
- 在 Grafana 里按 traceID 搜索要扫过 136TB 压缩后的 trace 数据、790 亿+ 条 trace，响应 p50 为 1.75 秒。
- 这 8 个月的工作几乎全在稳定性与规模上：压缩、WAL replay、ingester 性能、穷尽式搜索（exhaustive search）。
- 1.0 之后的重心转向中小用户：当时 Tempo 只能通过日志或 exemplars 发现 trace，原生搜索（native search）是下一个目标。
- 同期宣布 Grafana Cloud Traces GA，免费层每月可上传 50GB trace。

## 导读

这篇文章回答的是「Tempo 凭什么可以宣布 GA」。答案不在功能清单，而在两组数字：8 个月里摄入量从约 15 万 spans/s 涨到 200 万+ spans/s，同时按 traceID 检索 790 亿条 trace 的 p50 延迟压到 1.75 秒——对一个只把数据丢进对象存储的追踪后端来说，这证明它在真实规模下站得住。读完你会清楚 1.0 到底做完了哪些工程（压缩、WAL 重放、ingester 调优、穷尽式搜索）、它当前的能力边界在哪（必须先从日志或 exemplar 拿到 traceID，还不能按标签自由检索），以及作者对中小用户立下的下一个承诺。

---

看着一个你投入了大量时间的项目以 Tempo 这样的速度成长，是件令人兴奋的事。[Tempo](https://grafana.com/oss/tempo/?pg=grafana-tempo-is-now-ga-with-the-release-of-v1-0&plcmt=in-text) 不是我第一个从第一行代码一路护送到生产发布的软件，但它是我主导的第一个大规模开源项目。能和这样一个既使用你的软件、又能持续改进它的社区一起工作，是很有力量的事。正因如此，我非常自豪地宣布：Tempo 已从 beta 晋升为 GA，[Tempo 1.0.0](https://github.com/grafana/tempo/releases/tag/v1.0.0) 正式发布！

## 规模化下的性能

我们是在 2020 年 10 月的 [ObservabilityCON 上宣布 Tempo 的](https://grafana.com/blog/2020/10/26/observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs/?pg=grafana-tempo-is-now-ga-with-the-release-of-v1-0&plcmt=in-text)。当时我很兴奋地宣布，这个新的分布式追踪项目正以约 15 万 spans/s 的速度摄入数据。相比之前的约 1 万 spans/s，这看起来是了不起的成就——不过一切大概都是相对的。

目前我们观察到的是持续超过 200 万 spans、每秒近 350 MB 的摄入量。所有这些数据都会被打包、压缩，然后塞进 GCS 以便后续检索。如果你在 Grafana 里用某个 traceID 搜索 Tempo，这次搜索会覆盖 136TB 压缩后的 trace 数据和 790 亿+ 条 trace，响应返回的 p50 是 1.75 秒。

> 💡 **译注**：为什么「按 traceID 直接定位」能做到 1.75 秒，搜索却仍然受限？关键在于 Tempo 的索引对象是 traceID 本身，而 traceID 由调用方随机生成、天然均匀分布，所以只要按 traceID 的字节前缀算出该去对象存储的哪个位置读，就能直接跳到目标 block——这是一个哈希查找，跟数据量基本无关，136TB 也只是「桶更大」。反过来，按标签、按服务名去查就没这么便宜了：这些信息散落在每个 block 内部的头部里，只能靠遍历 block 元数据来缩小范围，所以 1.0 时代必须先用日志或 exemplar 拿到 traceID，再回 Tempo 取整条链路。这也正是「native search」要解决的问题：为标签建一层可检索的索引。

## 影响与未来

Tempo 过去 8 个月的工作全部围绕稳定性与规模展开。[压缩](https://github.com/grafana/tempo/pull/504)、[WAL 重放](https://github.com/grafana/tempo/pull/668)、[ingester 性能](https://github.com/grafana/tempo/pull/694)、[穷尽式搜索](https://github.com/grafana/tempo/pull/489)，等等等等。结果是，Tempo 真正打动了那些要处理海量 trace 的重度用户，也打动了欣赏它运维简单的人。把更多 trace 数据以更低成本存下来这个诉求，与那些 trace 摄入量达到每秒数万乃至数十万 spans 的用户产生了共鸣。外界的反响非常热烈，有些日子我会被关于 Tempo 及其影响的讨论请求淹没。

接下来，我们打算开始补上那些让 Tempo 对中型和小型用户更有吸引力的功能。目前 Tempo 需要[通过日志或 exemplars 来发现 trace](https://grafana.com/blog/2020/11/09/trace-discovery-in-grafana-tempo-using-prometheus-exemplars-loki-2.0-queries-and-more/?pg=grafana-tempo-is-now-ga-with-the-release-of-v1-0&plcmt=in-text)，但我们很快就打算加入原生搜索，让「换到 Tempo」这个理由更有说服力。

请留意后续的公告！也欢迎收看我们 6 月 10 日的 GrafanaCONline 演讲[《用 Grafana Tempo 做开源分布式追踪》](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=grafana-tempo-is-now-ga-with-the-release-of-v1-0&plcmt=in-text)，深入了解 Tempo。

## 在 Grafana Cloud 上试用 Tempo

配合 1.0 发布，我们还宣布 Grafana Cloud Traces 正式可用——它在我们全托管的 [Grafana Cloud 可观测性栈](https://grafana.com/products/cloud/?pg=grafana-tempo-is-now-ga-with-the-release-of-v1-0&plcmt=in-text)里把 trace 与 metrics、logs、dashboard 整合在一起。在 Grafana Cloud 的免费层里，用户每月可以免费上传最多 50GB 的 trace。[注册一个 Grafana Cloud 账号](https://grafana.com/get/?pg=grafana-tempo-is-now-ga-with-the-release-of-v1-0&plcmt=in-text)，就可以快速开始使用 Grafana Cloud Traces。

![Tempo 1.0 的读写两侧：写入侧把 span 批量打包压缩后落到 GCS 这类对象存储，只保留按 traceID 可寻址的索引；读取侧用 traceID 直接定位 block，标签维度的检索此时仍要借道日志或 exemplar。](/images/posts/grafana/676-grafana-tempo-is-now-ga-with-the-release-of-v1-0/01-tempo-path.svg)

## 团队

最后，要感谢那些为这个项目付出良多的人。正如伟大的教练 Norman Dale 曾说过的：

> 场上五名球员作为一个整体运转：团队、团队、团队——没有人比其他人更重要。

Annanay Agarwal（[annanay25](https://github.com/annanay25)）、Daniel Gonzalez（[dgzlopes](https://github.com/dgzlopes)）、Koenraad Verheyden（[kvrhdn](https://github.com/kvrhdn)）、Mario Rodriguez（[mapno](https://github.com/mapno)）和 Marty Disibio（[mdisibio](https://github.com/mdisibio)），都应该为自己所做的工作感到自豪——他们帮助社区、回应 issue，一起打造了 Grafana Tempo 这个极高规模、成本高效的分布式追踪后端。还有无数其他人提交了 PR、开了 issue，或者只是在我们的 #tempo Slack 频道里聊了几句。任何形式的贡献都欢迎！

请[加入我们的社区](https://grafana.com/docs/tempo/latest/community/?pg=grafana-tempo-is-now-ga-with-the-release-of-v1-0&plcmt=in-text)，并[在 Slack 上打个招呼](https://app.slack.com/client/T05675Y01/)！降低你的追踪成本、提高你的数据量，让我们一起把 Tempo 做得更好！

---

## 总结

- **GA 的依据是规模而不是功能**：200 万+ spans/s、136TB、790 亿条 trace、p50 1.75 秒，这组数字才是 1.0 的实质内容。
- **Tempo 的取舍始终是「便宜」优先**：只用对象存储、不做倒排索引，换来的是把 trace 保留成本压到接近存储单价本身。
- **代价是发现路径受限**：1.0 只能靠日志或 exemplar 拿到 traceID 再回查，按服务/标签直接检索要等 native search。
- **1.0 之前的 8 个月全是硬工程**：压缩、WAL 重放、ingester 性能、穷尽式搜索，都是让「能跑」变成「能长期跑」的必要条件。
- **免费层 50GB/月是明确的试用门槛**：它足够验证接入链路和查询体验，但撑不起全量生产流量。
- 一句话：Tempo 1.0 把「trace 存得起」这件事做成了产品，接下来才轮到「trace 找得到」。
