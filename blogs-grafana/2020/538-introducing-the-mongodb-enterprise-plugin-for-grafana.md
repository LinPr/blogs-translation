# 介绍 Grafana 的 MongoDB Enterprise 插件

> 原文标题：Introducing the MongoDB Enterprise plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-mongodb-enterprise-plugin-for-grafana/
> 发布日期：2020-11-03

---

## 核心要点

- Grafana 新增 MongoDB 数据源插件（Enterprise 插件），既能把 MongoDB 里存的业务数据直接画成面板，也能采集 MongoDB 自身的诊断指标用于监控与告警。
- 插件对查询语法做了一层封装，把多行 mongo shell 写法压成单行：`sample_mflix.movies.find()` 直接替代 `use` + `db.movies.find()` 两步。
- 支持聚合管道，示例用 `$match` / `$group` / `$project` 统计 2000 年以后的影片产量，并能用 `$dateFromParts` 把年份构造成时间字段，从而在 Grafana 里画成时间序列。
- 支持 Grafana 模板变量，可以做「下拉选一部电影、整块面板跟着变」的交互式 dashboard。
- 可监控的诊断指标覆盖连接数（available/current/total）、网络字节与请求数、内存、认证用户、连接池状态、库级统计（collections、data size、indexes）。
- 插件随 Grafana Cloud 账户或 Grafana Enterprise 许可证提供；Grafana Cloud Pro 试用期可无限制使用指标、日志、trace 与用户，并可访问一个 Enterprise 插件。

## 导读

这篇是 MongoDB 数据源插件的发布介绍，回答的是「Grafana 能不能直接读 MongoDB」这个问题——答案分两层：业务数据可以读（借助单行查询语法与聚合管道），运维数据也可以读（诊断指标直接进面板和告警）。文章用一个公开数据集 `sample_mflix` 走了完整流程：先查时间序列，遇到 2014 年后产量下滑的异常，再用一条查询验证是数据集本身只到 2015 年，最后把结果做成带模板变量的电影详情面板。读完你能判断这个插件适不适合替掉你手写的导出脚本，以及它能监控 MongoDB 的哪些健康指标。

---

> *本文已更新，以反映 MongoDB 数据源插件对 Grafana Cloud 用户可用性方面的变化。*

MongoDB 是世界上最流行的 NoSQL 数据库之一，数百万开发者在用它存放应用数据——从电商交易到医院设备库存，从用户登录记录到[第一次世界大战的日记](https://www.mongodb.com/customers/national-archives?c=06a5dec49e)。MongoDB 数据库里堆着海量信息，SRE、软件工程师和高管都可以把它们可视化出来，从而更有效地经营业务。

[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) dashboard 在叠加了上下文之后效果最好。举例来说，如果我能在看请求延迟上升的同时，把电商平台的交易量和交易时长、此前的那次软件发布、以及由此产生的支持工单并排放在一起，理解这次延迟上升的影响就会容易得多。

在 Grafana Labs，我们一直在努力通过新的数据源帮你构建丰富的上下文，比如 [ServiceNow](https://grafana.com/blog/2020/10/01/new-features-in-the-servicenow-plugin-for-grafana-table-query-annotations-and-more/?pg=introducing-the-mongodb-enterprise-plugin-for-grafana&plcmt=in-text)、[GitHub](https://grafana.com/blog/2020/09/21/how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/?pg=introducing-the-mongodb-enterprise-plugin-for-grafana&plcmt=in-text) 和 [Snowflake](https://grafana.com/blog/2020/10/23/introducing-the-snowflake-enterprise-plugin-for-grafana/?pg=introducing-the-mongodb-enterprise-plugin-for-grafana&plcmt=in-text)，而我们很高兴能进一步扩充你可用的数据。我们[新的 MongoDB 数据源插件](https://grafana.com/grafana/plugins/grafana-mongodb-datasource/?pg=blog&plcmt=body-txt)把 MongoDB 中存储的所有数据——包括用于监控 MongoDB 自身的诊断指标——开放给 Grafana 做可视化、探索和告警。

下面看看用这个 MongoDB 数据源能做些什么：

### 观测并可视化你的 MongoDB 数据

我们来看一些示例数据，来自一个叫 **sample\_mflix** 的数据库，由 [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)（MongoDB 的云服务商，你可以免费试用）提供。

MongoDB 插件提供了一个编辑器，你可以在里面写或粘贴 MongoDB 查询。我们扩展了标准 MongoDB 查询语法，使其支持单行查询。

不用这么写：

```
use sample_flix
db.movies.find()
```

你可以直接写：

```
sample_mflix.movies.find()
```

好，现在看点时间序列数据！用下面这条查询，我们可以看过去二十年的电影产量。

*排序通常是聚合管道的一部分。这里额外的 sort 函数是另一处扩展，用来绕过 Atlas 免费层的排序限制。*

```
sample_mflix.movies.aggregate([
{"$match": { "year": {"$gt" : 2000} }},
{"$group": { "_id": "$year", "count": { "$sum": 1 }}},
{"$project": { "_id": 0, "count": 1, "time": { "$dateFromParts": {"year": "$_id", "month": 2}}}}
]).sort({"time": 1})
```

你大概立刻就注意到，电影产量一直在稳步上升，2014 年之后却掉了下来。看着有点怪？我们可以进一步查一查到底发生了什么。跑一条查询看看更近一些的电影：

```
sample_mflix.movies.find({year: {$gt:2010}, released: {$ne: null}},{"released":1,"_id":0,title: 1, year: 1, rated: 1}).limit(1000).sort({"year": -1})
```

可以看到，这个数据集不含 2015 年之后的任何电影，这就解释得通了。用这个插件，我们可以快速识别数据中的异常，甚至可以加上告警，在出现异常时收到通知！

如果能一眼看到关于某部电影你想知道的一切，是不是很酷？海报、评分、获奖、评论、剧情、编剧、导演等等。我们可以做到！下面是一个 dashboard，只用了 Grafana 提供的标准面板。

![插件的查询路径：Grafana 面板发出一条单行 MongoDB 查询，插件把它翻译成对数据库（或 Atlas）的 aggregate/find，再把结果按面板需要的时间序列或表格返回。](/images/posts/grafana/538-introducing-the-mongodb-enterprise-plugin-for-grafana/01-query-path.svg)

你可能注意到有一个用来选电影的下拉框。插件支持[模板变量](https://grafana.com/docs/grafana/latest/variables?pg=blog&plcmt=body-txt)，这个功能就是靠它实现的。关于在 MongoDB 里使用模板变量，可以看我们的[文档](https://grafana.com/grafana/plugins/grafana-mongodb-datasource?pg=blog&plcmt=body-txt)。

上面这些其实只碰到了「怎么可视化和观测数据」的表面，可能性是无穷的。接下来我们聊诊断。

### MongoDB 诊断

如果能监控你的 MongoDB，一眼看清**底层**正在发生什么，岂不是很棒？再配上告警，让你能提前知道哪里可能出问题？

有哪些东西值得监控？

- **服务器连接**：可用连接、当前连接、总连接
- **网络**：流入/流出的字节数与请求数
- **内存使用**
- **已认证用户**
- **连接池统计**：状态、已创建、可用、使用中
- **数据库统计**：collections、数据大小、索引等

这些都能采到。我们来看一个诊断类的「大杂烩」dashboard，感受一下它的能力边界。

这里我们塞了很多东西。Grafana 的好处在于，你可以按自己的喜好构建自己的 dashboard。

### 结论

借助 Grafana 的 MongoDB 插件，我们已经展示了不仅能快速可视化和观测 MongoDB 的数据，还能观测它的诊断指标。这样你就可以诊断问题、设置告警，在需要做调整之前提前知道——不只是让 MongoDB 保持运行，还要让它高效运行。

MongoDB Enterprise 插件面向拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账户或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 许可证的用户。想了解更多、想上手，请看 [MongoDB 解决方案页](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=MongoDB&pg=blog&plcmt=body-txt)。

> 💡 **译注**：为什么一个「数据库插件」要同时做业务数据和诊断指标？因为排障时这两者必须在同一时间轴上。业务侧看到的就是「某天的订单查询慢了」，而原因往往藏在诊断侧的连接池耗尽、内存压力或索引缺失上；如果诊断指标在另一套监控系统里、业务数据在 Grafana 里，两者只能靠肉眼对时间。插件把 `find`/`aggregate` 的结果和 `serverStatus`、`dbStats` 这类运维指标放进同一份数据源定义里，才让「同屏对比」这件事成立——这也是 Grafana 那套「dashboard 的价值来自上下文叠加」逻辑的具体落点。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册即可免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=MongoDB)**，享受无限指标、日志、trace 与用户数，长期留存，并可访问一个 Enterprise 插件。*

---

## 总结

- **插件的价值是「少一跳」**：不用先把 MongoDB 数据导出成 CSV 或写一层 API，Grafana 面板直接发查询，改一次聚合逻辑就是改一次查询文本。
- **单行语法是可用性设计，不是语法糖**：把 `use` + `db.collection.find()` 压成 `db.collection.find()`，本质是让「数据源 + 集合」在 UI 里可配置，而不是写死在查询正文里。
- **时间序列要靠自己做出来**：MongoDB 的年份字段是整数，必须用 `$dateFromParts` 投影出一个真正的 time 字段，Grafana 才会按时间轴渲染——这是把文档数据库接进时序面板时最容易踩的坑。
- **诊断指标是这套方案的另一半**：连接池、内存、网络、库级统计都能进面板，也就能进告警规则；只看业务数据，等于放弃了提前发现容量问题的机会。
- **注意版本与授权边界**：它是 Enterprise 插件，需要 Grafana Cloud 账户或 Enterprise 许可证；社区版 Grafana 无法直接使用。
- 一句话：这个插件让 MongoDB 从「另一个要单独查的数据库」变成 Grafana 面板上的一块数据源，业务与运维数据终于能同屏。
