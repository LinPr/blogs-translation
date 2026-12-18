# 如何关联 Graphite 指标与 Loki 日志

> 原文标题：How to correlate Graphite metrics and Loki logs
> 原文链接：https://grafana.com/blog/how-to-correlate-graphite-metrics-and-loki-logs/
> 发布日期：2021-05-14

---

## 核心要点

- Grafana 8.0 把「指标跳日志」的关联能力从 Prometheus 扩展到 Graphite：在 Explore 里点一下就能从 Graphite 指标跳到对应的 Loki 日志。
- Prometheus 和 Loki 查询语法几乎一致，转换是天然的；Graphite 语法不同，必须先在数据源里配置 **label mappings** 才能完成映射。
- mapping 的写法是「把 Graphite 指标名里的某几个 node 换成括号里的 label 名」，例如 `apps.(environment).(application).requests.count`。
- 查询里带函数不影响映射：Grafana 会跳过函数只取指标路径，`movingAverage(aliasByNode(..., 1, 2), 10)` 仍能提取出 `apps.prod.application1.requests.count`。
- 如果用 Graphite tags（`seriesByTag("environment=prod", ...)`），名字和值都在查询里，无需任何 mapping 配置即可直接转成 Loki 的 `{environment="prod", ...}`。

## 导读

指标告诉你「出问题了」，日志告诉你「为什么」，但在 Graphite + Loki 的组合里，这两者原本是断开的：Graphite 的指标名是一串用点分隔的层级路径，Loki 的查询却是 label selector，两者没有天然对应关系。这篇文章讲的是 Grafana 8.0 如何用一份 label mapping 声明把这条链路接上，包括 mapping 的语法、函数怎么被跳过，以及为什么 Graphite tags 能让配置省掉。读完你会知道要改的是数据源配置里的哪一段、映射不配会退化成什么样子，以及在什么情况下 tags 比层级指标名更适合做关联。

---

Grafana 的 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=how-to-correlate-graphite-metrics-and-loki-logs&plcmt=in-text) 让关联指标和日志变得很容易。[Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-correlate-graphite-metrics-and-loki-logs&plcmt=in-text) 查询会被自动转换成 [Loki 查询](https://grafana.com/blog/2020/03/31/how-to-successfully-correlate-metrics-logs-and-traces-in-grafana/?pg=how-to-correlate-graphite-metrics-and-loki-logs&plcmt=in-text)。而在 Grafana 8.0 里，我们会把这个能力扩展出去，让日志关联不仅支持 Prometheus，也支持 [Graphite](https://grafana.com/oss/graphite/?pg=how-to-correlate-graphite-metrics-and-loki-logs&plcmt=in-text) 指标。

Prometheus 和 [Loki](https://grafana.com/oss/loki/?pg=how-to-correlate-graphite-metrics-and-loki-logs&plcmt=in-text) 的查询语法几乎一样，所以两者之间的转换非常自然。但 Graphite 的查询语法不同，要把它映射到 Loki，就得多做一点配置。听起来很简单：你只需要决定 Graphite 指标名里的哪一部分应该变成 Loki 的 label 值。

有点困惑？来看个例子。

下面是用来衡量两个应用各自处理请求总数的 Graphite 指标，两个应用都部署在两个不同环境（test 和 production）里：

```
apps.prod.application1.requests.count
apps.prod.application2.requests.count
apps.test.application1.requests.count
apps.test.application2.requests.count
```

Graphite 的指标名按层级结构组织。名字被拆成若干部分，也叫「node」，node 之间用句点（`.`）分隔。

有些 node 可能代表一组被监控对象的命名空间（比如 `apps`），或者系统中某个特定部分（比如 `application1`、`application2`）。指标名末尾的 node 通常定义被度量的是什么（比如 `requests.count`）。

这只是一个例子。Graphite 指标名非常灵活，可以遵循不同的约定。如果你对如何组织 Graphite 指标的最佳实践感兴趣，可以看看 [Graphite 的文档](https://graphite.readthedocs.io/en/latest/feeding-carbon.html#getting-your-data-into-graphite)。

在上面的例子里，每个指标名有 5 个 node：

1. `apps` —— 与所有应用相关指标的命名空间
2. `prod`、`test` —— 环境名
3. `application1`、`application2` —— 应用的唯一标识
4. `requests` —— 被度量的是什么
5. `count` —— 度量的值。例子里是给定环境和应用的请求总数，但它也可以用来跟踪均值、中位数或分位值

指标只讲了故事的一部分。应用（`application1` 和 `application2`）会产生日志，为指标值提供更多信息。假设应用日志由 Loki 收集，并用 label 存储元数据，例如：

`{environment="prod", application="application2"} Request handled!`

注意 label 与 Graphite 指标 node 里的唯一名字关系非常紧密。label 值（比如 `prod`、`application1`）本身就是 Graphite 指标名的一部分。但 label 名（`environment`、`application`）并不在指标名里，它属于你所选的那套约定。

那么，怎么让 Loki 知道这套约定，从而把 label 名和来自 Graphite 查询的值正确对应起来？这些信息填在 Graphite 数据源配置的 *label mappings* 区域：

一条 mapping 定义 Graphite 查询里的哪个 node 被捕获为 label 值。该 node 会被替换成括号里的 label 名。当数据源从 Graphite 切换到 Loki 时，mapping 里的 label 名会与从查询中提取出的 label 值配对，如下例：

- Mapping：`apps.(environment).(application).requests.count`
- Graphite 查询：`apps.prod.application1.requests.count`
- Loki 查询：`{environment="prod", application="application1"}`

下图示意这次转换：

![label mapping 的作用：Graphite 指标名按 node 位置切分，映射模板把第 2、3 个 node 声明为 environment 与 application，点「日志」时用这两个值拼出 Loki 的 label selector。](/images/posts/grafana/658-how-to-correlate-graphite-metrics-and-loki-logs/01-label-mapping.svg)

> 💡 **译注**：为什么必须要有 mapping，而不能像 Prometheus 那样直接转？因为 Prometheus 的 series 本身就带 label 字典（`{__name__="x", job="api"}`），转 Loki 只是把字典换个消费方，语义没变；而 Graphite 的指标名是一段扁平字符串 `apps.prod.application1.requests.count`，里面没有任何「哪个位置是 environment」的声明——`prod` 既可以理解为环境，也可以理解为集群代号。mapping 的存在就是把这份隐含约定显式化：它在数据源层写一次，所有查询复用。副作用是映射按位置生效，指标命名里多插一级或调换顺序都会让映射静默失配，这是层级命名本身的可维护性代价，也正是 tags 那一节给出的替代方案。

Graphite 查询里可能包含函数，但函数不写进 mapping 配置。指标路径是从查询里跳过函数提取出来的，比如：

`movingAverage(aliasByNode(apps.prod.application1.requests.count, 1, 2), 10) → apps.prod.application1.requests.count`

就这样！如果用 [Graphite tags](https://graphite.readthedocs.io/en/latest/tags.html)，会更简单。带 tags 的查询同时包含名字和值，因此 Graphite 查询可以不做任何额外 mapping 配置就转换成 Loki。例如：

- Graphite 查询：`seriesByTag("environment=prod", "application=application1")`
- Loki 查询：`{environment="prod", application="application1"}`

敬请期待更多「让指标更民主化」的功能！如果你想开始用 Grafana、Graphite 和 Loki，可以看看 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-correlate-graphite-metrics-and-loki-logs&plcmt=in-text)。我们有免费和付费的 Grafana Cloud 方案，适配各种场景——[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

另外，想了解更多即将发布的 Grafana 8.0 新功能——更别说还有来自世界各地 70 位讲者的 30 多场分享——请报名 [GrafanaCONline](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=body-txt)，活动将在 6 月 7 日至 17 日举行。

---

## 总结

- **这条路解决的是「跳转」而不是「查询」**：关联能力来自 Explore 的指标到日志按钮，本质是拿当前指标的某些维度值拼一条 Loki 查询，不会改变指标或日志各自的存储方式。
- **Graphite 需要额外配置，根源在命名约定缺少声明**：Prometheus 的 label 是自描述的，Graphite 的 node 只有位置没有语义，所以必须用 label mapping 补上这一层。
- **mapping 按位置匹配，脆弱点就在位置**：指标名中间插一层、或者函数嵌套改变了参数位置，都可能让映射对不上；改命名约定要同步改 mapping。
- **能用 tags 就别用层级名**：`seriesByTag` 把键值对直接写在查询里，不需要任何映射配置，这是 Graphite 侧做指标-日志关联阻力最小的路径。
- **先确认版本**：这篇文章讲的是 Grafana 8.0 的行为，更早版本在 Graphite 数据源上不会出现这段关联入口。
- 一句话：把 Graphite 的点分路径翻译成 Loki 的 label selector，靠的是数据源里那几行 `(label)` 声明。
