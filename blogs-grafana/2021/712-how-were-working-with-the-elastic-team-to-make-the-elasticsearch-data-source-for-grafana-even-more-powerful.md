# 我们如何与 Elastic 团队合作，让 Grafana 的 Elasticsearch 数据源更强

> 原文标题：How we’re working with the Elastic team to make the Elasticsearch data source for Grafana even more powerful
> 原文链接：https://grafana.com/blog/how-were-working-with-the-elastic-team-to-make-the-elasticsearch-data-source-for-grafana-even-more-powerful/
> 发布日期：2021-07-30

---

## 核心要点

- Grafana 8.1.0（当时处于 beta）起，Elasticsearch 数据源的支持目标从「只管 OSS Elasticsearch 特性」扩大到包含仍免费的 X-Pack 特性。
- 8.1.0 新增三项能力：支持搜索 frozen indices、`rate` 聚合、`top_metrics` 聚合；其中 `rate` 与 `top_metrics` 都是 Elasticsearch 7.10.0 引入的聚合。
- frozen indices 的搜索需要在数据源级别手动开启，因为 Elasticsearch 不在内存中保留 frozen indices 信息，查询会给集群带来比平时更高的负载。
- 双方合作最重要的一步是逐步移除 query builder 的前端实现——用户看不见，但两套实现并存是当前 Elasticsearch 数据源 bug 与开发缓慢的主因。
- 后续计划包括 Lucene 查询的语法高亮与自动补全、SQL 支持、更多聚合，以及像 Kibana（Elastic APM）那样可视化存放在 Elasticsearch 里的 trace。

## 导读

这篇文章回答的是「Grafana 的 Elasticsearch 数据源在 2021 年往哪走」。结论是双轨并行：一边补功能（frozen indices、`rate`、`top_metrics`），一边还技术债（把 query builder 的两套实现合并成一套），因为在双方看来「先稳定、再加功能」的次序不能颠倒。读完你能知道 Grafana 8.1.0 到底多了什么、frozen indices 为什么必须手动打开、以及官方承认的技术债具体是哪一处。

---

今年 3 月，我们宣布 [Grafana Labs 与 Elastic 合作](https://grafana.com/blog/2021/03/04/why-were-partnering-with-elastic-to-build-the-elasticsearch-plugin-for-grafana/?pg=how-were-working-with-the-elastic-team-to-make-the-elasticsearch-data-source-for-grafana-even-more-powerful&plcmt=in-text)，为 Grafana 构建官方的 Elasticsearch 插件。正如我们的 CEO Raj Dutt 当时所写，我们的「大帐篷」（big tent）理念「意味着我们想支持用户真正热爱的数据源。Elasticsearch 是能在 Grafana 里可视化最流行的数据平台之一。」

事实上，Grafana Labs 与 Elastic 的合作在那一则公告之前就开始了。年初发布的 Grafana 7.4.0 里，我们用 React 完全重写了 Elasticsearch 查询编辑器，其中大量宝贵反馈来自 Elastic 的同事。与此同时，Elastic 的工程师也开始向 Grafana 提交 bug 修复和功能实现。也正是那时，我们开始在公开的 Slack 上联系，并讨论一份共同的 roadmap。

## 一起制定 roadmap

合作正式官宣后的头几周，我们讨论了插件的未来、如何清除技术债以便走得更快，以及该把注意力放在哪里才能让这些事发生。

其中最重要的一步，是缓慢但稳定地摆脱 query builder 的前端实现。这对用户完全不可见，但到目前为止，两套实现并存正是 Elasticsearch 数据源 bug 频发、开发缓慢的主要原因。双方团队都认为，在实现新功能之前，这是让数据源更可靠所必需的一步。

## Grafana 8.1 的新东西

到目前为止，Grafana 只打算支持 OSS Elasticsearch 的特性；但从 Grafana 8.1.0（当时是 beta）开始，目标已经转向把[仍然免费可用的 X-Pack 特性](https://www.elastic.co/subscriptions)也纳入进来。

基于这个思路，我们与 Elastic 团队合作，在 8.1.0 中加入了以下特性。

### 增加对搜索 frozen indices 的支持

在基于时间的索引里做数据切片，是 Elasticsearch 用户常见的选择；通常较旧的索引（或含较旧数据的索引）被访问的频率更低，也不会有新数据写入。

但旧数据对长期分析仍然有用，只是这类分析对响应时间没有即时性要求。在这种场景下，把这些旧索引冻结（freeze）可以让 Elasticsearch 降低资源占用。

允许在 [frozen indices](https://www.elastic.co/guide/en/elasticsearch/reference/current/frozen-indices.html) 上执行搜索是一个呼声很高的需求，它解开了 Elasticsearch 用户的限制，让他们能在 Grafana dashboard 里更好地用上这些数据。

由于 Elasticsearch 不在内存中保留 frozen indices 的信息，在这些索引上执行搜索可能给集群带来比平时更高的负载。因此，用户需要在数据源级别手动开启这个特性：

![Elasticsearch 数据源配置中的 frozen indices 开关](https://a-us.storyblok.com/f/1022730/08ccd30703/elasticsearch_plugin_frozen_indices.png)

### rate 聚合

`rate` 聚合计算在 `date_histogram` 桶中出现的文档或字段的速率。这是 Elasticsearch 里一个[被强烈需求的特性](https://github.com/elastic/elasticsearch/issues/60674)，在 7.10.0 版本引入，能让 Grafana 用户从数据中挖出更多信息。

它有助于回答这类问题：「我的应用每秒产生多少条日志？」或者「我的电商应用每天产生多少笔销售？」

![在 Grafana 的 Elasticsearch 查询编辑器里使用 rate 聚合](https://a-us.storyblok.com/f/1022730/5dc9490d79/elasticsearch_plugin_rate_aggregation.png)

### top_metrics 聚合

与 [top_hits 聚合](https://www.elastic.co/guide/en/elasticsearch/reference/7.13/search-aggregations-metrics-top-hits-aggregation.html)类似，`top_metrics` 聚合允许用户按最高（或最低）的排序值，从文档中挑选指标。`top_metrics` 通常更高效，所以我们选择在这个版本里实现它。关于这个聚合的更多内容可以看 [Elasticsearch 文档](https://www.elastic.co/guide/en/elasticsearch/reference/7.13/search-aggregations-metrics-top-metrics.html)。

### 其他修复与改进

这个版本及更早的版本里还有大量修复与改进，例如对模板变量更好的支持——现在每个输入框里都可以引用模板变量。

## 未来计划

接下来，我们想让这个数据源更好用：为 lucene 查询引入语法高亮和自动补全、支持 SQL，以及一批新的聚合。我们也希望能支持更进阶的可观测性场景，比如像 Kibana（Elastic APM）那样，把存放在 Elasticsearch 里的 trace 可视化出来。

我们很高兴能继续与 Elastic 团队合作，让 Elasticsearch 与 Grafana 一起用起来更好。特别感谢 Ester、Chris 和 Dimitri 的所有贡献与宝贵反馈！

> 💡 **译注**：为什么「两套 query builder 实现」会变成 bug 的主要来源？因为 Grafana 的 Elasticsearch 插件历史上前端和后端各有一套查询构造逻辑：面板上的输入框（React）生成一份查询，同时 Go 后端还有一份用于告警、以及旧版编辑器的构造逻辑。两边都要跟着 Elasticsearch 的 DSL 演进，任何一次改动只要有一边漏掉，就会表现为「面板能查出数据、但告警查出来是空的」这类难以复现的差异。所以官方选择先合并实现再加新功能——这不是重构洁癖，而是 bug 数量与语言特性数成正比时的必然选择。同样地，frozen indices 需要手动开启也说明了可观测性产品的一条通用取舍：**默认安全**，把可能压垮集群的能力交给用户显式打开。

---

## 总结

- **8.1.0 的实质变化是支持范围扩大**：从只支持 OSS Elasticsearch 特性，扩展到包含仍免费的 X-Pack 特性，frozen indices、`rate`、`top_metrics` 都是这条线上的产物。
- **frozen indices 要手动开**：Elasticsearch 不把这些索引的元信息留在内存里，查询代价高于普通索引，所以默认关闭是安全设计而非遗漏。
- **`rate` 与 `top_metrics` 来自 Elasticsearch 7.10.0**：如果你对接的集群版本更老，这两个聚合在 Grafana 里也用不了——这是容易被忽略的版本前置条件。
- **技术债先于新功能**：移除 query builder 的前端实现是双方共识的第一步，用户看不到，但它决定了之后加功能的成本。
- 一句话：这是一次「合作 + 补功能 + 还债」三件事同时推进的状态汇报，而不是功能发布公告。
