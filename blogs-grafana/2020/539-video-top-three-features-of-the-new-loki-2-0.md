# 视频：Loki 2.0 的三个最佳特性

> 原文标题：Video: Top three features of the new Loki 2.0
> 原文链接：https://grafana.com/blog/video-top-three-features-of-the-new-loki-2-0/
> 发布日期：2020-11-05

---

## 核心要点

- Loki 2.0 的三个重点特性：single store Loki 生产可用（不再需要外部索引）、高基数 Loki 指标补充 Prometheus、用 Prometheus 风格规则对日志做告警。
- 视频里的 NGINX Web 分析 dashboard 只依赖原始 NGINX access 日志和 Loki 2.0 的能力，没有别的采集组件；在 Grafana 面板库的编号是 12559。
- 试用路径有两条：自行[安装 Loki](https://grafana.com/docs/loki/latest/installation/) 或注册 Grafana Cloud 的 30 天免费试用（含 50GB 日志）。
- Grafana Cloud 试用同时开放新的 Cloud Alerting 附加组件，可对日志做 Prometheus 风格告警。
- 作者是解决方案工程团队的 Ward Bekker；他给 Loki 的定位仍是那句「像 Prometheus，但面向日志」，只是到 2.0 才真正兑现。

## 导读

这是一条两分钟就能读完的视频导语，回答的是「Loki 2.0 到底该看哪三点」。作者从解决方案工程师的视角挑出了三个对日常使用影响最大的变化：索引终于可以完全交给对象存储、日志里能长出 Prometheus 拿不到的高基数指标、以及直接拿日志写告警规则。真正的干货在配套的 NGINX dashboard 里——它证明只要 access log 字段足够，整块 Web 分析面板可以完全由日志算出来。读完你会知道从哪开始试、以及为什么这三件事要放在一起看。

---

大家好，我是解决方案工程团队的 [Ward Bekker](https://grafana.com/author/ward/?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text)。我刚发布了一个关于 Loki 2.0 新版本的视频，很想分享给大家。

[Loki](https://grafana.com/oss/loki/?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text) 团队在上周的 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2020/?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text) 大会上[宣布](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text)了全新的 Grafana Loki 2.0。这是一个令人兴奋、功能密集的版本。Loki 的口号——「像 Prometheus，但面向日志」——比以往任何时候都更名副其实。

在下面的视频里，我会快速带你过一遍这个版本中我最喜欢的三个特性：

- 跟外部索引说再见。Single store Loki 现在已经可以用于生产。
- 用高基数的 Loki 指标来补充 Prometheus。
- 用强大的 Prometheus 风格告警规则对日志做告警。

告诉我你怎么看这次 Loki 的新版本——期待在视频评论区看到你的反馈！

> 💡 **译注**：这三条其实是同一件事的三个侧面，串起来才看得懂。「不要外部索引」把日志与索引一起塞进对象存储，才让后面的查询成本降下来；成本降下来之后，你才敢把高基数维度（user id、request id、URL 路径）当指标算——这类数据放进 Prometheus 会直接击穿序列数上限，而在 Loki 里只是对日志做一次 `sum by (...)` 聚合；既然能聚合出指标，就能像 Prometheus 一样写规则做告警，于是日志侧也获得了 SLO 式的表达力。所以顺序是：存储模型简化 → 高基数聚合变可行 → 告警模型与 Prometheus 统一。

## 自己动手试试这个 NGINX Web 分析 dashboard

视频里的那个 NGINX dashboard 只用了原始 NGINX access 日志和 Loki 2.0 的能力。你可以[在这里下载它](https://grafana.com/grafana/dashboards/12559?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text)，拿你自己的 NGINX 日志试试。也告诉我你的使用感受！

## 今天就开始用 Loki 2.0

你可以[自行安装](https://grafana.com/docs/loki/latest/installation/?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text)来试用 Loki v2.0，或者注册 [Grafana Cloud 的 30 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text)。免费试用包含 50GB 日志，你还能用上新的 Grafana Cloud Alerting 附加组件，对日志做强大的 Prometheus 风格告警。

想了解更多 2.0 版本的内容，可以点播观看 ObservabilityCON 的场次：[用日志与 Grafana 做可观测性](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?pg=video-top-three-features-of-the-new-loki-2-0&plcmt=in-text)。

*感谢 Dave Schmid 热心制作了 Loki dashboard 的动画。*

---

## 总结

- **single store 是 2.0 的地基**：索引与日志 chunk 一起落到对象存储，运维对象从「两套存储」收敛为「一个桶」，这是 v1.5.0 引入 boltdb-shipper 后的正式收尾。
- **高基数指标应该从日志里算，而不是塞进 Prometheus**：`sum by (user_id)` 这类聚合在 Loki 里没有序列爆炸问题，代价是每次查询都要扫描原始日志、延迟高于预聚合指标。
- **告警规则与 Prometheus 同构**：LogQL 的指标查询可以套用同样的告警语法，日志侧的 SLO 与指标侧的告警终于能写在一起。
- **demo 比宣传语更有说服力**：NGINX dashboard（编号 12559）只吃 access log 就能做出完整的 Web 分析，说明按需建模的日志字段设计比采集更多指标更重要。
- 一句话：Loki 2.0 让「日志即指标」从口号变成了可告警的查询。
