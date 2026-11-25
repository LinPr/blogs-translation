# 如何用 Grafana 与 MySQL 可视化真正对业务有意义的数据

> 原文标题：How to Visualize Data that Really Matters to Business with Grafana and MySQL
> 原文链接：https://grafana.com/blog/how-to-visualize-data-that-really-matters-to-business-with-grafana-and-mysql/
> 发布日期：2019-04-26

---

## 核心要点

- Percona CEO Peter Zaitsev 在 GrafanaCon 2019 上给出的核心观点：故障率 0.01%、延迟下降这类技术指标，不转换成「一分钟多少订单、24 小时赚了多少钱」，管理层就不会买账。
- Percona 的做法是直接复用客户数据库里已有的数据，用 Grafana + MySQL 搭出业务看板，而不是另建一套指标管道。
- 开工前三条 MySQL 设置：给 Grafana 配只读用户、设置 `max_execution_time`、把重查询赶到副本上执行。
- `max_execution_time` 只在 MySQL 5.7 及以上可用，作用是给查询设一个超时，到点由系统自动终止。
- 用户把时间范围从一天拉到十年时，查询会变得极慢；人走了查询还在跑，几百条废查询足以把服务器压满。

## 导读

这是一篇会议实录，回答的问题很具体：Grafana 上的技术指标已经很漂亮了，怎么让它变成业务方真正关心的问题。Zaitsev 的答案是拿数据库里现成的订单、营收数据直接做看板，并用现场的两套数据集（电商、美国历史航班）演示。文章后半段列出的三条 MySQL 前置设置，是这类「让用户随便玩时间范围」的看板最容易踩的坑：权限、超时、主库压力。读完你能拿到一份可以直接照做的接入清单。

---

假设你的 Grafana dashboard 上写着失败率 0.01%，全公司范围内的延迟都在下降。

但你等来的不是一句夸奖，而是「你老板的老板说：别扯这些了，或者别再念经了。这对我们的业务到底意味着什么？」说这话的是 [Percona](https://www.percona.com/) 的 CEO Peter Zaitsev。这家公司为 MySQL、MariaDB、MongoDB、Postgres 及其他开源数据库提供支持、托管服务、顾问培训和定制工程等解决方案。

在洛杉矶举办的 [GrafanaCon 2019](/blog/2019/03/19/grafanacon-l.a.-recap-grafana-6.0-lgtm-and-more/?utm_source=blog&utm_campaign=timeshift_82&pg=how-to-visualize-data-that-really-matters-to-business-with-grafana-and-mysql&plcmt=in-text) 上，Zaitsev [向听众演示](https://www.youtube.com/watch?v=-xlchgoqkqY&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=33)了如何用 Percona 的监控与管理产品——它集成了 Grafana 来分析数据库性能、提供数据库监控方案——去「可视化真正对业务重要的东西」。

借助 Grafana 和 MySQL，Percona 搭了一批自定义 dashboard，展示「一分钟内产生了多少订单」「24 小时内赚了多少钱」这类指标，而数据来源就是客户数据库里本来就有的信息。「我们已经为不少客户做过这件事，其中很多人都很喜欢，」Zaitsev 说。

除了现场演示两套数据集——一个电商案例，一个展示美国历史航班数据——Zaitsev 还列出了动手之前优化 MySQL 配置的三个技巧。

## 为额外安全性使用只读用户

「错误操作或恶意企图都可能带来糟糕的后果，」Zaitsev 警告说。

> 💡 **译注**：这里的关键不是「多加一层权限检查」，而是让 Grafana 用到的这个数据库账号从一开始就没有写权限。dashboard 的用户可以随意改 SQL、拼变量，只要账号是只读的，最坏情况也只是查出一堆没用的结果，不会有人误删表或者改掉生产数据。

## 设置 max_execution_time 变量，避免超长查询

当用户不断尝试不同的变量、把时间区间从一天一路拉到十年，查询就会变得非常慢。等用户意识到这条查询要跑上几个小时，他们可能已经切到别的页面去了；但查询本身还在继续跑。

「这意味着你很容易就能用几百条烂查询把服务器彻底压满，」Zaitsev 说。

作为解决方案，Zaitsev 建议使用 `max_execution_time` 选项，它在 MySQL 5.7 或更高版本中可用。这个特性允许用户设定一个时间区间，超过之后系统会自动终止正在执行的查询。

以下图示意一次「用户乱拉时间范围」的请求是怎么打到数据库上的：

{{< figure src="/images/posts/grafana/179-how-to-visualize-data-that-really-matters-to-business-with-grafana-and-mysql/01-query-path.svg" caption="Grafana 的每个面板都是一次 SQL 查询；一个 dashboard 打开时会并行发出多条，因此重查询要导向只读副本，并用 max_execution_time 兜住最坏情况。" >}}

## 考虑用 MySQL 副本承接查询

「如果你用复制来支撑一些重查询，就把这些查询放到专用的从库上跑，」Zaitsev 说。「因为特别是那种很复杂的 dashboard，所有面板会并行地跑查询，如果你同时有 10 到 20 条重查询在跑，它们会影响到应用的实时部分。」

观看 Zaitsev 的全部现场演示：

想了解更多 [GrafanaCon 2019](https://www.grafanacon.org/) 的内容，请在 [YouTube](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=1) 上查看全部演讲。

## 总结

- 技术指标本身不能说服业务方，必须落到订单量、营收这类业务口径上；而这类数据往往已经在客户的数据库里，不需要新建采集链路。
- 权限是最便宜的防护：Grafana 用一个只读账号接 MySQL，用户再怎么折腾 SQL 也改不了数据。
- `max_execution_time`（MySQL 5.7+）是「用户随便拉时间范围」这个场景的必要保险，否则跑不完的查询会一直占着服务器。
- 复杂 dashboard 打开即并行发查询，10–20 条重查询足以影响在线业务，所以重查询应当走只读副本，而不是主库。
