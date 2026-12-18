# 视频教程：用 Grafana Loki 写出有效的排障查询

> 原文标题：Video tutorial: Effective troubleshooting queries with Grafana Loki
> 原文链接：https://grafana.com/blog/video-tutorial-effective-troubleshooting-queries-with-grafana-loki/
> 发布日期：2021-01-08

---

## 核心要点

- Loki 不对日志正文建索引，这与 Elasticsearch、Solr 这类全文检索引擎是两条完全不同的技术路线。
- 一支 3 分钟的视频演示了「没有索引怎么搜」：靠 label 选流 + 过滤器逐行筛选，也就是作者说的 forensic troubleshooting。
- 视频的落点是 Loki 的 filter 能力，看完全片就掌握这套排障手法。
- 配套还给了 5 篇延伸阅读：LogQL 特殊字符转义、查询期日志转换与告警、Loki 入门、TB 级日志秒级过滤、Loki 的非技术收益。
- Loki 可以自己装，也可以在 Grafana Cloud 上几分钟拉起。

## 导读

这篇是一次视频分享，回答的是很多人看到 Loki 时的第一个疑问：不建全文索引，凭什么还能做有效的排障查询？Ward Bekker 用一支 3 分钟的视频给出了答案——Loki 把「检索」换成了「过滤」，先用 label 把范围收窄到少数几个流，再用过滤器在海量日志行里逐层筛出目标。读完（看完）你会知道这条思路成立的原因，也能顺着他给出的 5 篇延伸文章继续深挖 LogQL 的过滤与转换能力。

---

大家好，我是解决方案工程团队的 [Ward Bekker](https://grafana.com/author/ward/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text)。我最近又录了一支 Loki 视频，很想和大家分享。

[Loki](https://grafana.com/oss/loki/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text) 不对日志建索引，这一点和 Elasticsearch、Solr 这类流行的全文检索引擎的做法很不一样。

听起来像个巨大的限制：不索引日志行，怎么做强大的搜索？在这支 3 分钟的短视频里，我会演示如何在没有索引的情况下写出有效的 Loki 排障查询。

看完这支视频，你就会用 Loki 的「filter」能力做取证式排障（forensic troubleshooting）。

> 💡 **译注**：这里的「不索引」指的是不给日志**正文**建倒排索引——Loki 只为每条流的 label 组合（如 `{job="mysql", level="error"}`）建索引，正文压缩后按 chunk 存放。所以查询的第一步永远是 label matcher 挑流，第二步才是对命中的 chunk 逐行过滤。这个取舍换来了极低的写入成本和存储成本：日志直接按原样压进对象存储，不需要分词、建表、维护倒排。代价是查询必须真的去「翻」数据，因此过滤器写得对不对、顺序排得好不好，直接决定一条查询是几秒还是几分钟。

![全文检索引擎 vs Loki：前者为正文建倒排索引、查询命中索引即返回；后者只索引 label，查询时按 label 选流、再对压缩 chunk 并行扫描过滤。](/images/posts/grafana/572-video-tutorial-effective-troubleshooting-queries-with-grafana-loki/01-index-model.svg)

想进一步压榨 Loki 的用法，可以看这几篇博客：

- [如何用 Loki 的 LogQL 转义特殊字符](https://grafana.com/blog/2021/01/05/how-to-escape-special-characters-with-lokis-logql/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text)
- [在查询日志的同时转换它们，并在 Loki 内部设置告警](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text)
- [Loki 入门：一个受 Prometheus 启发的开源日志系统（略有技术含量版）](https://grafana.com/blog/2020/05/12/an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text)
- [如何用 Loki 的 LogQL 写出秒级过滤 TB 级日志的快速查询](https://grafana.com/blog/2020/12/08/how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text)
- [Loki 的全部非技术优势：降成本、简化运维、打造更好的团队](https://grafana.com/blog/2020/09/09/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text)

如果你想试试 Loki，可以[自己安装](https://grafana.com/docs/loki/latest/installation/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text)，也可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=video-tutorial-effective-troubleshooting-queries-with-grafana-loki&plcmt=in-text) 上几分钟内跑起来。我们刚刚发布了新的 Grafana Cloud 免费版与付费版，覆盖各种使用场景——[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- **换一种检索模型，而不是省掉检索**：Loki 用 label 索引 + 并行过滤替代倒排索引，写入和存储成本大幅下降，查询成本则转移到了过滤器的质量上。
- **排障场景正好吃这套模型**：线上排障通常已经知道时间窗口、服务名、环境，这些恰好都是 label，能先把候选集压到很小，再靠 `|=`、`!=`、`|~` 逐行筛。
- **3 分钟的视频看的是手法，不是功能清单**：真正要带走的是「先收窄、再过滤、最后解析」这个顺序。
- **延伸阅读有明确的进阶路径**：转义特殊字符 → 快速过滤查询 → 查询期转换与告警，正好对应从「查得到」到「查得快」再到「查出来就能用」。
- 一句话：不建索引不是缺陷，是把成本从写入侧挪到了查询侧的自觉选择。
