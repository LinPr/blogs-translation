# Loki 2020 年度回顾

> 原文标题：Loki 2020 year in review
> 原文链接：https://grafana.com/blog/loki-2020-year-in-review/
> 发布日期：2020-12-25

---

## 核心要点

- Loki 在 2020 年连发 1.3.0、1.4.0、1.5.0、1.6.0、2.0 五个版本，年底 12 月 25 日又直接放出 2.1（自 2.0 起合入 100 多个 PR）。
- 1.3.0 引入 Query Frontend：按时间切分查询、让 querier 并行执行，并提供按租户的查询调度以抵御 DoS。
- 1.4.0 的正则化简把这类查询性能提升最多 300 倍；该版本有 40 多位贡献者的 130 多个 PR。
- 1.5.0 的 boltdb-shipper 让 Loki 只依赖对象存储即可运行，不再需要单独的索引库（DynamoDB/Bigtable/Cassandra）。
- 1.6.0 为 metric 查询拆出独立代码路径，性能提升 2–10 倍；Promtail 开始能对外提供 Loki Push API。
- 2.0 彻底告别外部索引，并支持在查询时从日志行提取标签（LogQL 解析器），以及直接在 Loki 内生成告警发给 Prometheus Alertmanager。

## 导读

这篇是 Loki 的年度复盘，回答的是「日志系统凭什么又要便宜又要快」。两条主线贯穿全年：一是把索引做小到极致——1.5.0 的 boltdb-shipper 让索引跟着对象存储一起走，2.0 干脆只保留单一存储；二是让查询变快而不加索引——Query Frontend 靠按时间切分并行，1.4.0 靠正则化简，1.6.0 靠给 metric 查询单独开一条代码路径。读完你会知道这五个版本各自解决了哪个具体瓶颈，以及为什么「查询时才提取标签」是 2.0 最根本的变化。

---

2020 年对 [Grafana Loki](https://grafana.com/oss/loki/?pg=loki-2020-year-in-review&plcmt=in-text) 来说是怎样的一年啊！就在一年多以前，我们宣布了 Loki 1.0.0 GA 发布。我们很高兴地报告：2020 年它的采用量大幅上升（用户很快意识到小索引的优势——而且 Loki 还有[非技术层面的优势](https://grafana.com/blog/2020/09/09/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/?pg=loki-2020-year-in-review&plcmt=in-text)）；性能显著提升；以及最近的 [Loki 2.0 发布](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=loki-2020-year-in-review&plcmt=in-text)。Loki 现在拥有一组查询语言特性，支持在查询时提取标签，解除了此前查询能力的限制。

让我们回顾一下我们是怎么走到这里的（务必读到最后，有一份特别的节日礼物！）：

## 更上一层楼的查询

今年 1 月，Grafana Labs [发布了 Loki 1.3.0](https://grafana.com/blog/2020/01/22/loki-1.3.0-released/?pg=loki-2020-year-in-review&plcmt=in-text)，对任何以微服务模式运行 Loki 的人来说，这都是个好消息。它引入了 [Loki Query Frontend](https://grafana.com/blog/2020/02/05/new-feature-in-loki-v1.3-the-query-frontend/?pg=loki-2020-year-in-review&plcmt=in-text)，它位于 querier 之前，允许按时间对查询分片。这让 querier 能把大查询拆成小块并行执行。Query Frontend 还通过按租户的查询调度提供拒绝服务攻击防护，实现了自动重试与 metric 查询的步长对齐（step alignment），并且与下游 querier 之间采用拉（pull）而非推（push）模型。

同期还引入了若干改进：可配置的压缩算法；`chunk_target_size` 配置项；更好地同步已刷写的 chunk 以减少重复；以及[对 Promtail 的一处改动](https://github.com/grafana/loki/pull/1275)，让它能监听 syslog 消息并发给 Loki。

下图是 Query Frontend 在读写链路中的位置：

![Query Frontend 位于 querier 之前：把一条大查询按时间切成子查询下发给多个 querier 并行执行，再把结果合并；querier 侧是 pull 模型，因此前端可以按租户限流和排队。](/images/posts/grafana/567-loki-2020-year-in-review/01-query-frontend.svg)

> 💡 **译注**：Query Frontend 是 Loki 从「能用」走向「能多租户托管」的分水岭。它做的是三件在单机 Loki 里没处安放的事：一是**切分**——把 `[now-7d, now]` 拆成 7 个一天的子查询，每个 querier 只扫自己那段时间的 chunk，横向扩展才有意义；二是**排队与限流**——所有查询先在前端按租户进队列，某个租户刷爆查询也不会把共享的 querier 打死，这是多租户系统的基本礼貌；三是**重试与步长对齐**——子查询失败可以在前端重试，metric 查询的 step 由前端统一对齐，否则各 querier 返回的时间戳对不齐、合并出来的曲线会抖。用 pull 而非 push 的原因也很实际：push 模型下前端得知道每个 querier 的地址和负载，querier 扩缩容就要改配置；pull 模型下 querier 自己来取任务，扩缩容对前端透明。

## 激进的正则

几个月过去，Loki 社区成员对这个日志聚合系统的投入变得非常明显。[Loki v1.4.0 在 4 月发布](https://grafana.com/blog/2020/04/01/loki-v1.4.0-released-with-query-statistics-and-up-to-300x-regex-optimization/?pg=loki-2020-year-in-review&plcmt=in-text)，这部分要归功于 40 多位贡献者提交的 130 多个 PR。新特性包括查询统计（query statistics）、LogQL 中的二元运算符与数值字面量，以及正则优化。[正则化简把性能提升最多 300 倍！](https://grafana.com/blog/2020/06/08/how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/?pg=loki-2020-year-in-review&plcmt=in-text)

## 索引登场

5 月发布的 [Loki v1.5.0](https://grafana.com/blog/2020/05/20/loki-v1.5.0-released-with-no-more-dependency-on-a-separate-index-store/?pg=loki-2020-year-in-review&plcmt=in-text) 引入了一个新的索引选项，名为 boltdb-shipper。结果是，Loki 可以只靠对象存储（S3、GCS、Filesystem 等）运行——不再需要单独的专用索引库（DynamoDB、Bigtable、Cassandra 等）。好处巨大：大幅简化了 Loki 的部署，并进一步降低了运营成本。

> 💡 **译注**：boltdb-shipper 的思路是「把索引也当成日志一样对待」：每个 ingester 在本地用 BoltDB 维护一小段索引，按周期把这段只读的索引文件上传到对象存储，querier 查询时再从对象存储把需要的索引下载下来。为什么这很重要——在此之前，Loki 的索引必须落在 DynamoDB 或 Cassandra 上，这两个东西要么按容量计费昂贵、要么需要专门的运维团队；而对象存储是每个云账号里最便宜、最不需要担心的东西。代价是索引有了「延迟可见」：刚写入的数据要么在 ingester 内存里、要么在还没被下载的索引文件里，所以查询要同时照顾「最近」和「历史」两条路径——这也是 Loki 后来把 `querier` 拆出 `ingester` 查询分支的原因。

## 自我改进

8 月发布的 [Loki v1.6.0](https://grafana.com/blog/2020/08/13/loki-1.6.0-released-metric-query-performance-up-to-10x-faster-push-logs-from-any-client-to-promtail-query-language-and-logcli-enhancements-and-more/?pg=loki-2020-year-in-review&plcmt=in-text) 带来了一些让 Loki 本身更好的改动。其中包括改进查询内存的分配与复用方式，以及改变 Loki 内部处理日志查询与 metric 查询的方式。为 metric 查询单独开辟代码路径，使[metric 查询性能比之前快 2 到 10 倍](https://grafana.com/blog/2020/08/13/loki-1.6.0-released-metric-query-performance-up-to-10x-faster-push-logs-from-any-client-to-promtail-query-language-and-logcli-enhancements-and-more/?pg=loki-2020-year-in-review&plcmt=in-text)。

Query Frontend 也有许多改动，但最大的亮点是：范围大得多的查询现在可以被分片并并行执行了。

Promtail 也没被落下：最令人兴奋的新特性之一，是让 Promtail 对外暴露 Loki Push API。这样一来，你可以从任何客户端把日志推给 Promtail，就像它是 Loki 一样，然后 Promtail 可以把这些日志转发给另一个 Promtail 或 Loki。

另一个大亮点是命令行查询工具 LogCLI 的新增能力：可以按日志行的 stream 标签给它们上色，为不同 stream 提供直观的视觉标识（原文附了一张带颜色标记的日志行截图）。

## 下一代的消息

[10 月发布的 Loki 2.0](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=loki-2020-year-in-review&plcmt=in-text) 向外部索引说再见，向单存储 Loki 说你好。其他亮点（还有很多）包括更强大的过滤能力（现在可以在查询时从日志行提取标签）、一种减轻眼睛疲劳的日志查看格式，以及把日志可视化为 metric 的新方式。

2.0 的另一项改进：可以直接在 Loki 里从日志生成告警，并发送到 [Prometheus](https://grafana.com/oss/prometheus/?pg=loki-2020-year-in-review&plcmt=in-text) Alertmanager。

解决方案工程团队的 Ward Bekker 在这个视频里探索并讲解了他[最喜欢的 2.0 特性](https://grafana.com/blog/2020/11/04/video-top-three-features-of-the-new-loki-2.0/?pg=loki-2020-year-in-review&plcmt=in-text)：

## 接下来

我们目前正在测试预写日志（write-ahead log），为日志消息增加耐久性；正在设计如何移除对传入日志的顺序约束；也在思考 Loki 如何开始支持自定义的日志保留与删除。我们一直在努力提升性能，2021 年也不例外。在我们寻找从对象存储里再榨出一点速度的同时，也请留意查询 API 的一些改进——也许是能流式返回日志的某种东西 :)

如果你等不及这些特性，这里有一份节日礼物让你撑过这段时间：[Loki 2.1](https://github.com/grafana/loki/releases/tag/v2.1.0) 今天发布！自 2.0 以来合入了远超 100 个 PR，2.1 为 2.0 新增的代码带来了一些重要修复与性能改进。看看[发布页](https://github.com/grafana/loki/releases/tag/v2.1.0)吧！

顺带提醒，[Loki OSS 支持正在慢慢从 Slack 上的 #loki 迁移](https://grafana.com/blog/2020/11/19/loki-oss-support-moving-from-slack-to-grafana.com-community-forums/?pg=loki-2020-year-in-review&plcmt=in-text)到 [community.grafana.com](https://community.grafana.com/?pg=loki-2020-year-in-review&plcmt=in-text)。这样做有[很多好理由](https://grafana.com/blog/2020/11/19/loki-oss-support-moving-from-slack-to-grafana.com-community-forums/?pg=loki-2020-year-in-review&plcmt=in-text)，其中包括：热门话题会指引 Grafana Labs 团队去改进哪些文档。

Loki 能有这么好的一年，全靠社区提供的帮助与支持。感谢这一切——干杯，祝 2021 年高产！

## Loki 资源

**演讲与网络研讨会**

[GrafanaCONline：Loki 的未来](https://grafana.com/go/grafanaconline/loki-future/?isource=blog&pg=loki-2020-year-in-review&plcmt=in-text)

[用 Loki 做日志：关键配置项](https://grafana.com/go/webinar/logging-with-loki-essential-configuration-settings/?pg=blog&plcmt=body-txt&cta=upcoming-webinars)

[ObservabilityCON：用日志做可观测性与 Grafana](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?pg=blog&plcmt=in-text)

**博客文章**

[如何用 Loki 的 LogQL 写出快查询，在几秒内过滤 TB 级日志](https://grafana.com/blog/2020/12/08/how-to-create-fast-queries-with-lokis-logql-to-filter-terabytes-of-logs-in-seconds/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki OSS 支持从 Slack 迁移到 grafana.com 社区论坛](https://grafana.com/blog/2020/11/19/loki-oss-support-moving-from-slack-to-grafana.com-community-forums/?pg=loki-2020-year-in-review&plcmt=in-text)

[视频：新版 Loki 2.0 的三大特性](https://grafana.com/blog/2020/11/04/video-top-three-features-of-the-new-loki-2.0/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 2.0 发布：在查询时转换日志，并在 Loki 内设置告警](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=loki-2020-year-in-review&plcmt=in-text)

[我们如何让 Loki 日志系统更易用于 AWS Lambda 和其他短生命周期服务](https://grafana.com/blog/2020/09/16/how-were-making-it-easier-to-use-the-loki-logging-system-with-aws-lambda-and-other-short-lived-services/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 的全部非技术优势：降低成本、精简运维、建设更好的团队](https://grafana.com/blog/2020/09/09/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 标签简明指南](https://grafana.com/blog/2020/08/27/the-concise-guide-to-labels-in-loki/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 1.6.0 发布：metric 查询性能最高快 10 倍、从任意客户端推日志到 Promtail、查询语言与 LogCLI 增强等](https://grafana.com/blog/2020/08/13/loki-1.6.0-released-metric-query-performance-up-to-10x-faster-push-logs-from-any-client-to-promtail-query-language-and-logcli-enhancements-and-more/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 教程：如何把 Amazon ECS 的日志发送到 Loki](https://staging.grafana.com/blog/2020/08/06/loki-tutorial-how-to-send-logs-from-amazons-ecs-to-loki/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 教程：如何用 Promtail 发送 EKS 日志，在 Grafana 中获得完整可见性](https://grafana.com/blog/2020/07/21/loki-tutorial-how-to-send-logs-from-eks-with-promtail-to-get-full-visibility-in-grafana/?pg=loki-2020-year-in-review&plcmt=in-text)

[Gardener——SAP 的 Kubernetes-as-a-service 开源项目——正在把日志栈迁到 Loki](https://grafana.com/blog/2020/07/15/gardener-saps-kubernetes-as-a-service-open-source-project-is-moving-its-logging-stack-to-loki/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 教程：如何在 AWS EC2 上配置 Promtail 来查找和分析日志](https://grafana.com/blog/2020/07/13/loki-tutorial-how-to-set-up-promtail-on-aws-ec2-to-find-and-analyze-your-logs/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 里的一次正则化简如何把性能提升最多 300 倍](https://grafana.com/blog/2020/06/08/how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki v1.5.0 发布：不再依赖单独的索引库](https://grafana.com/blog/2020/05/20/loki-v1.5.0-released-with-no-more-dependency-on-a-separate-index-store/?pg=loki-2020-year-in-review&plcmt=in-text)

[一份（只稍微偏技术的）Loki 介绍：这个受 Prometheus 启发的开源日志系统](https://grafana.com/blog/2020/05/12/an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 里的标签如何让日志查询更快更简单](https://grafana.com/blog/2020/04/21/how-labels-in-loki-can-make-log-queries-faster-and-easier/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 小技巧：如何在 Grafana dashboard 里使用 Loki 数据源](https://grafana.com/blog/2020/04/15/loki-quick-tip-how-to-use-a-loki-datasource-in-your-grafana-dashboard/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 小技巧：如何创建一个用 Loki 和 Prometheus 搜索日志的 Grafana dashboard](https://grafana.com/blog/2020/04/08/loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki v1.4.0 发布：查询统计与最多 300 倍的正则优化](https://grafana.com/blog/2020/04/01/loki-v1.4.0-released-with-query-statistics-and-up-to-300x-regex-optimization/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 如何降低日志存储成本](https://grafana.com/blog/2020/02/19/how-loki-reduces-log-storage/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki v1.3 新特性：Query Frontend](https://grafana.com/blog/2020/02/05/new-feature-in-loki-v1.3-the-query-frontend/?pg=loki-2020-year-in-review&plcmt=in-text)

[Loki 1.3.0 发布！](https://grafana.com/blog/2020/01/22/loki-1.3.0-released/?pg=loki-2020-year-in-review&plcmt=in-text)

---

## 总结

- **这一年真正的主题是「把索引变小」**：1.5.0 的 boltdb-shipper 让索引随对象存储走，2.0 只剩单一存储。省下的不是磁盘，而是 DynamoDB/Cassandra 这一整类有状态索引组件的采购与运维。
- **提速的三种手段不要混为一谈**：Query Frontend 是并行度（把大查询切小），1.4.0 是单次匹配的常数（正则化简），1.6.0 是路径隔离（metric 与 log 查询分开优化）。三者互不替代，可以叠加。
- **`chunk_target_size` 与压缩算法这类参数值得单独调**：它们直接决定「一次查询要下载多少个 chunk 的解压量」，是 Loki 成本/延迟曲线最敏感的两个旋钮。
- **2.0 的能力分界线是「查询时提取标签」**：此前标签必须在写入时定好，提取字段只能靠正则后处理；LogQL 的解析器（`| json`、`| logfmt`、`| regexp`）把这件事挪到查询期，代价是扫描量变大——所以它和 Bloom filter 这类索引加速手段是配套的。
- **告警进 Loki 改变了定位**：日志系统原本只回答「发生了什么」，能直接产出告警后，它开始承担「持续盯着某类日志」的职责，与 Prometheus 的分工变成「指标看趋势、日志看细节」。
- 一句话：2020 年 Loki 把「便宜的日志存储」升级成了「便宜且查询能力完整的日志系统」。
