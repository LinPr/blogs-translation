# Grafana Cloud 迎来全保留期 trace 搜索

> 原文标题：Full trace retention search comes to Grafana Cloud
> 原文链接：https://grafana.com/blog/full-trace-retention-search-comes-to-grafana-cloud/
> 发布日期：2022-03-25

---

## 核心要点

- Grafana Cloud Traces 已开启 full trace retention search（beta），并推送到所有基于 GCP 的集群，搜索范围从「最近数据」扩展到完整的 30 天保留期。
- 该能力随 Grafana Tempo v1.3 引入，底层是 Tempo 的 backend datastore search。
- 实现方式是 serverless 扇出：每次查询拉起数百甚至数千个 Google Cloud Functions 并行扫描数据，几秒内返回结果。
- 内部搜索吞吐为 30–60 GB/s；而写入侧是 250 MB/s，30 GB 数据只需 2 分钟就能写进来，所以搜索「还不够快」。
- 单次可搜索的时间范围目前仍上限 24 小时，beta 标签暂不摘除。
- 下一步押注列式存储格式（如 Parquet），并围绕 metrics generator 推新功能。

## 导读

Tempo 一直以「能装」著称，但能不能把装进去的 trace 快速搜出来，是另一回事。这篇短文宣布了一件具体的产品进展：Grafana Cloud Traces 的搜索不再只看最近的数据，而是覆盖完整 30 天保留期——代价是它仍然只是 beta。文章后半段少见地给出了内部性能数字（30–60 GB/s 的搜索吞吐、250 MB/s 的写入速率），并用一道简单的算术说明为什么这个速度还不够。读完你能看清 Tempo 搜索当前的架构约束，以及团队认为的下一步在哪里。

---

本周，我们在 [Grafana Cloud Traces](https://grafana.com/products/cloud/features/?pg=full-trace-retention-search-comes-to-grafana-cloud&plcmt=in-text#cloud-traces) 中开启了 full trace retention search（beta）。这项能力也已在最近发布的 [Grafana Tempo v1.3](https://grafana.com/blog/2022/01/25/grafana-tempo-1.3-released-backend-datastore-search-auto-forget-compactors-and-more/?pg=full-trace-retention-search-comes-to-grafana-cloud&plcmt=in-text) 中引入。

此前，打开 Grafana Cloud Traces 数据源时，你会先看到一条提示。这条提示只是告诉用户：[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 的搜索是为近期 trace 校准的，与你选择的时间窗口无关。

现在，我们已把全保留期搜索推送到所有基于 Google Cloud Platform 的集群！这意味着你目前在近期 trace 搜索中已经用到的所有能力，现在都可以覆盖你完整的 30 天保留期。

（原图中展示的是 Grafana Tempo 里的 trace 搜索条件，需要注意：当前单次可搜索的最大范围仍是 24 小时。）

![全保留期搜索改变的是「能搜多远」：从只覆盖近期数据扩展到完整 30 天保留期，但单次查询的时间跨度仍受 24 小时限制。](/images/posts/grafana/885-full-trace-retention-search-comes-to-grafana-cloud/02-before-after.svg)

> 💡 **译注**：为什么以前只能搜「最近」的 trace？因为 Tempo 不是倒排索引式的搜索引擎，它的搜索要真的去后端对象存储里把数据读出来扫一遍。扫描成本与你跨过的数据量成正比，所以早期实现只对最近一段数据做校准，避免用户在查询窗口里选了一个很大的范围却等了很久。Tempo v1.3 引入的 backend datastore search 把这套扫描做成可并行的后端任务，才让「把 30 天全扫一遍」在几秒内返回成为可能——代价是吞吐和成本都压在 serverless 层上。

## 幕后细节

Grafana Tempo 的搜索目前构建在 serverless 技术之上。每次你发起一次搜索，都会拉起数百个（甚至数千个）Google Cloud Functions，它们扫描你的数据，并在短短几秒内返回搜索结果。

![Tempo 全保留期搜索的请求路径：查询在前端拆成任务后扇出到大量 serverless 函数，各函数并行扫描对象存储中的数据。](/images/posts/grafana/885-full-trace-retention-search-comes-to-grafana-cloud/01-search-path.svg)

该功能目前已在所有基于 GCP 的集群上线。幸运的是，这覆盖了我们在美国、欧洲和澳大利亚的主要集群。如果你是 Grafana Cloud Traces 的客户，几乎可以肯定你就在覆盖范围之内！（还没有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号？[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

## 为什么还不摘掉 beta

我们还没有准备好摘掉 full trace retention search 的 beta 标签。归根结底，Tempo 追求的是规模：它要做市面上最能装、最强的[分布式追踪后端](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=full-trace-retention-search-comes-to-grafana-cloud&plcmt=in-text)，而搜索还没到那一步。

在内部，我们能够以 30 GB/s 到 60 GB/s 的速率搜索 trace 数据。这听起来很多，但当你的写入速率是 250 MB/s 时，写入 30 GB 只需要 2 分钟（而且这还没算上副本因子）。

> 💡 **译注**：这段算术是全文的关键：250 MB/s × 120 秒 = 30 GB。也就是说，搜索端花 1 秒扫过的数据，写入端 2 分钟就能再灌一批进来。只要搜索速度没有明显超过写入速度，就无法支撑「随时把保留期内所有数据扫一遍」这种用法，所以搜索吞吐的上限直接决定了 Tempo 能对外承诺什么样的查询体验。副本因子被单独提出来，是因为 3 副本意味着同一份数据在存储里存在 3 份，扫描量也会随之放大。

此外，搜索吞吐的波动也比我们希望的要大。30 GB/s 到 60 GB/s 是一个很大的区间。这源于我们对 serverless 技术的依赖，以及从 Google Cloud Storage 拉取海量数据这一事实。这种波动大概在某种程度上会一直存在，但我们相信仍能显著降低它。

## 下一步

我们需要更快，仅此而已。我们会继续调整现有的搜索算法与后端，但我相信，要把它推到下一个层次，最终需要一种全新的 trace 数据存储方式。[列式格式](https://parquet.apache.org/)是一个很可能的方向，我们仍在积极研究。

另外，围绕 [metrics generator](https://github.com/grafana/tempo/pull/1206) 还有一些令人兴奋的新功能即将到来。预计开源版 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 和 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 都会有相应进展。

感谢阅读！如果你有任何问题，或者想了解最新信息，欢迎加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 中的 #tempo 频道。这里还有一个方便的[社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=full-trace-retention-search-comes-to-grafana-cloud&plcmt=in-text)以及[代码仓库本身](https://github.com/grafana/tempo/)。

Happy tracing！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的付费方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **这次发布改的是搜索的时间边界，不是单次查询的跨度。** 覆盖从「最近」变成「完整 30 天保留期」，但单次查询仍上限 24 小时——两者不要混为一谈。
- **架构决定特性：** 无索引、靠对象存储扫描，所以搜索必须扇出到大量 serverless 函数并行跑；这也解释了为什么该能力先在 GCP 集群落地。
- **速度问题是一道除法题：** 30 GB/s–60 GB/s 的扫描速度对上 250 MB/s 的写入速度，30 GB 数据 2 分钟就写满，搜索侧没有余量，因此 beta 不能摘。
- **波动是同等重要的指标。** 30–60 GB/s 的区间意味着尾延迟不可控，团队把「降低方差」和「提高上限」列为两个独立目标。
- **方向已经指向存储层：** 列式格式（如 Parquet）是为了让扫描只读需要的列，而不是换更快的函数；metrics generator 则是把 trace 的衍生价值做进写入链路。
