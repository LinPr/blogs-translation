# PostgreSQL 与 Grafana 如何共同改进监控

> 原文标题：How PostgreSQL and Grafana Can Improve Monitoring Together
> 原文链接：https://grafana.com/blog/how-postgresql-and-grafana-can-improve-monitoring-together/
> 发布日期：2019-06-04

---

## 核心要点

- TimescaleDB 是打包成 Postgres 扩展的开源时序数据库，对外看起来「就是 Postgres」，因此关系表、JSON 索引、Postgres 函数整套生态都能直接用。
- 2018 年 Timescale 向 Grafana v5.3 贡献了 PostgreSQL 查询构建器：用下拉选择和宏来拼查询，让只熟悉 PromQL 的 devops 同学也能上手，同时自动感知每个 Grafana 实例的权限。
- SQL 的规模优势是人的规模：Stack Overflow 调查里 SQL 在最流行语言中排第四，LinkedIn 上会 SQL 的约九百万、不会的约二十万，招人成本远低于 KDB 这类小众语言。
- SQL 确实不擅长时序：传统 SQL 库为事务语义优化，数据集变大后索引装不进内存，Postgres 写入会明显掉速。
- Timescale 的解法是在存储层做抽象——把大表按时间区间切成 chunk 自动分区，索引建在 chunk 上从而常驻内存；写入自动分区，时序查询走专用 planner，标准 SQL 仍走原生 planner。
- 8 核机器上可达到每秒 111 万指标，且插入不出现性能衰减。

## 导读

这是 GrafanaCon 2019 上一场演讲的整理稿，回答的是一个当时颇有争议的问题：时序监控到底该不该用 SQL？Timescale 产品负责人 Diana Hsieh 一边承认「SQL 不 scale」这个房间里的大象，一边给出反方论据：SQL 是组织里最多人会用的查询语言，选它就等于降低整个组织的用人成本；而性能问题可以在存储层用「按时间分区 + chunk 级索引」解决。读完你能理解 Grafana 那个 PostgreSQL 查询构建器到底解决了谁的痛点、TimescaleDB 凭什么在 Postgres 上做到每秒百万级指标，以及为什么「能不能 scale」的答案往往取决于你怎么建模，而不是语言本身。

---

TimescaleDB 是一个打包成 Postgres 扩展的开源数据库，它支持时序，但「看起来就像是纯 Postgres」，Timescale 产品负责人 Diana Hsieh 说。「所以你能用上整个生态：Postgres 里启用的所有函数——比如 JSON 索引、关系表、post JSON——都能和 Timescale 一起工作。」

去年，Timescale 把 PostgreSQL 查询构建器贡献给了 Grafana v5.3。[PostgreSQL 数据源](https://grafana.com/docs/features/datasources/postgres/?pg=how-postgresql-and-grafana-can-improve-monitoring-together&plcmt=in-text)的新可视化查询编辑器让用户更容易探索时序数据，因为它改善了 PostgreSQL 中所存数据的可发现性。用户可以用下拉菜单、在有效选项的约束下构造查询，也可以用宏来表达时序特有的功能。

「我们当初决定做这个东西，是因为它真的能让 SQL 水平参差不齐的人都更容易写出查询，而不只是照顾高级用户，」Hsieh 在 [GrafanaCon](https://www.grafanacon.org/) 上对听众说。

这个查询构建器允许用户自动填充不同的列，于是「那些更多做 devops、也许只会写 PromQL 的人，也能用一个看起来更眼熟的查询编辑器，」Hsieh 解释。

这个工具还会反映每个 Grafana 实例被赋予的权限。「用户可以知道自己在某个数据库里能查哪张表，而不必真的了解底层数据库里的 schema 长什么样，」Hsieh 说。（关于查询构建器的更多特性，可以看[这篇博客](https://grafana.com/blog/2018/10/15/make-time-series-exploration-easier-with-the-postgresql/timescaledb-query-editor/?pg=how-postgresql-and-grafana-can-improve-monitoring-together&plcmt=in-text)。）

但 SQL 对时序监控系统来说，到底是不是一个可行的方案？在 GrafanaCon 上，Hsieh 在她的演讲里[把围绕 SQL 的疑虑逐一驳掉了](https://www.youtube.com/watch?v=14njJrtsB_M&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=36)。

### 熟悉 SQL 的人其实很多

Hsieh 说 SQL「太棒了」的主要原因之一，是它实际上是一门非常广为人知的查询语言。

根据最近一次 Stack Overflow 调查，在编程、脚本与标记语言的流行度排行里，SQL 位列第四。「我还在 LinkedIn 上快速搜了一下『会 SQL』和『档案里没写 SQL』的人数，结果是九百万对二十来万，」Hsieh 说。「我觉得这很说明问题。」

Hsieh 还指出，业务分析师也懂 SQL。「我在开始写代码之前就会 SQL 了，」Hsieh 说。「它其实是一门广为人知的语言，横跨整个组织。」

最后，另外两个分布式的非 SQL 数据库其实也在引入 SQL。「Elastic 有类 SQL 的语言，Kafka 甚至给 KSQL 做了个小 logo，」Hsieh 说。「这说明即便是一些非 SQL 数据库，也真的很喜欢 SQL。」

### 有些新的数据库语言需要长期投入

落地 SQL 的价值不止于技术层面。

「这是一个成本考量，」Hsieh 说。「说到底，我们意识到的是：数据不只是能存下来就行，你还得能访问它，而这发生在某个架构的所有层上。」

举个微观的例子：KDB 是金融公司常用的一种特定数据库，因为 KDB 开发者更难找，他们的收入也明显更高。「如果你在考虑选哪个数据库作为组织的地基，那就想一想：请一个 SQL 开发者和请一个 KDB 开发者，成本差多少。」

如果放到更大的图景上，「如果你选的是一门没人懂的语言，你就得培训整个组织，」Hsieh 说。否则你就冒着造出不同数据孤岛的风险——一部分人知道怎么访问某些数据源，另一部分人不知道。

「碰 SQL 的不只是开发者和业务分析师，」Hsieh 说。「还有那些知道怎么管理 SQL 的人、知道怎么设计关系 schema 的人、知道怎么运维 Postgres 的人。这是一个更大的生态。所以这实际上是在投资一件能横跨整个组织、也能撑得更久的事。」

### SQL 不 scale

Hsieh 承认，这是「房间里的大象」。

「我得说，我有点同意这个说法，」Hsieh 说。

传统 SQL 数据库是为事务语义优化的，而时序数据库不是。

对时序数据来说，随时间推移会持续有新数据被摄入，也就需要更多存储。但在一台为事务场景构建的 Postgres 服务器上，CPU、内存和存储的配比会完全不同。随着数据集增长，Postgres 的写入会急剧下降，因为索引变得太大，再也装不进内存。

即便如此，Hsieh 依然坚持这门已有 20 年历史的数据库语言，因为「在数据库这件事上，我们认为『无聊』很棒」，Hsieh 说。

所以 Timescale 把 Postgres 实现放在了存储层。「Postgres 的可扩展性非常有意思，我们实际上把 schema 的管理方式整个换掉了，提供了自己的抽象层，」Hsieh 解释。「这个抽象层做的事是：拿一张存了很多时序的大表，按时间区间把里面的东西切成 chunk。也就是说，它自动对数据做分区。」

于是索引不再建在整张表上。「所以现在你插入数据时，某个 chunk 上建的那些索引其实可以全部待在内存里，」Hsieh 说。「这加速了一切，在查询规划器层面你能写得更快。」

下图对比「整表一个索引」与「按时间切 chunk」两种组织方式对写入路径的影响。

![左侧是「整表一个索引」的退化路径，右侧是按时间切 chunk 后的写入路径；差别不在语言，而在索引建在哪一级。](/images/posts/grafana/202-how-postgresql-and-grafana-can-improve-monitoring-together/01-compare.svg)

用 Timescale 时，如果用户往一张表里写，底层会自动发生分区。如果来的是时序查询，它会走一个为时序优化的查询规划器；而如果你写的是标准 SQL，它就走标准的 SQL 查询路径。

最终，「你实际上可以让关系数据库和时序数据库存在于同一个数据库里，」Hsieh 说。「用 Timescale 你能拿到好得多的性能，而且不会在插入上看到那种性能衰减……在一台 8 核机器上，我们能做到每秒 111 万指标。」

归根结底，问题不在于 SQL 能不能 scale，Hsieh 说。「人们最大的挑战之一，是把时序框架转换成『我该怎么在 SQL 里给它建模』，因为那是另一种思考 SQL 的方式。」

**想了解更多 [GrafanaCon 2019](https://www.grafanacon.org/) 的内容，可以到 [YouTube](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=1) 上看所有演讲。**

> 💡 **译注**：为什么「按时间切 chunk」就能解决「索引装不进内存」？因为 B-tree 索引的查询代价与树的深度相关，而深度取决于索引条目数——它随整表规模增长。一旦整张时序表用一个索引，数据集越大，索引的常驻工作集越大，最终超出内存，每次插入都要触发随机读盘，写入吞吐就断崖式下跌（这也是文中「索引变得太大、装不进内存」的准确含义，而不是数据本身放不下）。按时间切成 chunk 之后，写入只会命中「当前那个 chunk」的索引，历史 chunk 的索引只读、可以驱逐；于是热索引的大小由「一个时间窗口的数据量」决定，与你总共存了三年还是三个月无关。这就是 Timescale 能在 8 核机器上做到每秒百万级指标、且插入不衰减的机制来源。代价是跨大时间范围的查询需要扫描多个 chunk 并做合并，所以时序专用 planner 会负责 chunk 裁剪（chunk exclusion）。

## 总结

- 查询构建器解决的不是「SQL 难学」，而是「SQL 难写对」：下拉选项与宏把「知道 schema 才能写对」降级为「选得出来就能写对」，并顺带把权限边界暴露给用户。
- 选查询语言的成本大头在人，不在语法：SQL 的普及度意味着更低的招聘与培训成本，也意味着数据访问不会被锁在少数人手里；KDB 那类小众语言的问题是它的成本随组织规模放大。
- 「SQL 不 scale」这句批评是真实的，但它针对的是「事务型 schema 直接当时序库用」这个组合，而不是 SQL 语言本身——变量在于索引的组织方式，而不在于语法。
- Timescale 的做法本质上是「保持接口不变、替换存储组织」：对外仍是 Postgres，对内由抽象层接管分区与 planner 路由，这让已有生态和已有技能都能继续用。
- 每秒 111 万指标（8 核）这个数字有前提：写入路径被自动分区、索引热工作集被限制在单个 chunk 内；如果查询模式大量跨 chunk 扫描，性能特征会不同。
- 真正的门槛是建模思维：把时序问题映射成 SQL 表结构，需要理解分区键与查询模式的关系，这一步没有工具能替你完成。

