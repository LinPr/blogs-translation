# 提升游戏性能：ExitLag 寻找更好的数据管理系统之路

> 原文标题：Boosting Game Performance: ExitLag's Quest for a Better Data Management System
> 原文链接：https://clickhouse.com/blog/boosting-game-performance-exitlag-quest-for-a-better-data-management-system
> 发布日期：2023-06-26
> 原文作者：Elissa Weve

---

## 核心要点

- ExitLag 为全球 **1,700 多款游戏**、**900 多台服务器**优化连接，每天处理约 **600 万条事件**，用于用户行为分析与网络路由测绘。
- 原方案 MySQL 在用户行为分析和网络路由测绘这类分析查询上成为瓶颈，数据量上涨后查询越来越慢，最终换成 ClickHouse。
- ClickHouse 的 Materialized View 预计算并存储复杂查询结果，避免重复计算，是 ExitLag 处理不断增长数据量的关键手段。
- 收益有两块：短时间内处理**数十亿行**数据；高效压缩降低磁盘占用，从而降低基础设施成本。
- 聚合数据通过 Grafana 和 Power BI 做可视化，也可直接用即席查询分析。
- 下一步计划用 ClickHouse 的分析与机器学习能力，并探索数据复制、实时分析与预测。

## 导读

这是一篇来自 ClickHouse 官方博客的客户案例，主角是巴西游戏加速工具 ExitLag。它的业务特点是：把玩家的连接包同时从多条路由发出以提高送达率，再用地区、IP、日期、连接类型等信息决定最佳路由——这天然产生大量需要实时分析的事件流。文章讲的是 MySQL 为什么撑不住这类分析负载、迁移到 ClickHouse 之后靠 Materialized View 拿到了什么，以及迁移带来的成本收益和后续规划。篇幅不长，适合想了解"OLTP 数据库做 OLAP 会撞到什么墙"的读者快速看一遍。

---

试想玩最喜欢的在线游戏时几乎没有延迟，画面流畅，路由优化让 ping 下降、丢包绝迹。这正是 [ExitLag](http://www.exitlag.com) 正在带给全球玩家的升级版游戏体验。

ExitLag 是一个为全球 1,700 多款游戏、900 多台服务器优化游戏体验的工具，它提供更快、更不拥堵的连接，从而把延迟降到最低、优化游戏路由并消除丢包。在持续为玩家解决常见连接问题的过程中，ExitLag 遇到了 MySQL 的性能问题。在用户行为分析和网络路由测绘这类特定分析查询上，他们遭遇了瓶颈和变慢，数据量增长后尤其明显。

为了提供更好的游戏体验，ExitLag 开发了一套精细的方法来发送用户的连接包。这些包会同时经由不同路由发出，从而提高包被送达的概率。地区、IP、日期、连接类型等信息被用来决定最佳路由。

[Datacosmos Consultoria](https://www.datacosmos.com.br/) 是一家总部位于巴西的领先 IT 咨询公司，专精数据库与云服务，它在帮助 ExitLag 借助 ClickHouse 把客户体验提升到新层次的过程中发挥了关键作用。

![Exitlag_dashboard.png](https://clickhouse.com/uploads/Exitlag_dashboard_a2f4db9e3e.png)

## 从 MySQL 到 ClickHouse

Datacosmos 帮助 ExitLag 从 MySQL 迁移到 ClickHouse，选它的原因是出色的性能、可扩展性和高效的数据压缩能力。在分析查询性能上，ClickHouse 相对 MySQL 有明显优势。过去，即使某台服务器的资源与 ClickHouse 所用资源相当甚至更好，也依然无法以同样效率分析某些数据。有了 ClickHouse，ExitLag 能在很短时间内快速处理数十亿行数据，满足他们对速度和规模的要求。

ExitLag 每天处理约 600 万条事件，用 ClickHouse 分析其服务上的用户行为并测绘可能的网络路由。这些关于用户行为、游戏偏好、会话时长和网络性能的洞察，不仅为玩家提供了优化后的路由和更好的游戏体验，也提升了 ExitLag 大规模处理数据的能力。

![Exitlag_architecture.png](https://clickhouse.com/uploads/Exitlag_architecture_f36c38c856.png)

## ClickHouse 的优势

ClickHouse 的 Materialized View 是另一个改变游戏规则的功能。通过预计算并存储复杂查询的结果，Materialized View 让聚合数据可以更快被访问，减少重复计算的需要。这一功能加上 ClickHouse 的可扩展性，使 ExitLag 能高效处理不断增长的数据量，并对分析查询给出快速响应。Grafana 和 Power BI 等可视化工具以及即席查询，被用来分析和呈现这些聚合数据。

迁移到 ClickHouse 带来了显著的成本节省。ClickHouse 高效的数据压缩使海量数据只需更低的磁盘消耗，从而降低基础设施成本。此外，用 ClickHouse 做数据分析更快，资源利用率得到优化，进一步压低了运营成本。

正如 ExitLag 联合创始人兼执行董事会成员 Leandro Sandmann 所说："采用 ClickHouse 的体验是革命性的。通过落地这项创新技术，我见证了业务生产力的显著跃升。收益是即时的——数据处理更快、分析更准确，让我能自信地做出战略决策。ClickHouse 为我公司的成长与成功开辟了新的视野，把我们的管理视野提升到了前所未有的高度。"

## 与 ClickHouse 的未来规划

接下来，ExitLag 计划利用 ClickHouse 的分析与机器学习能力。他们希望更深入地理解用户行为、网络性能和游戏偏好，以持续改进服务。他们还计划探索 ClickHouse 的高级特性，例如数据复制、实时分析与预测。

ExitLag 拥抱 ClickHouse 的旅程，在 Datacosmos Consultoria 的帮助下，不仅解决了数据管理难题，也重新定义了提供卓越游戏体验的能力。从 MySQL 到 ClickHouse 的迁移说明了这样一件事：找到既契合公司具体需求、又具备可扩展性和成本效益的方案非常重要。

正如 Datacosmos 总监 Rodrigo Salviatto 所解释的："如果目标是在最短时间内分析数十亿行量级的大量数据，最合适的选择就是 ClickHouse。"

> 💡 **译注**：这里的关键不是"ClickHouse 比 MySQL 快"，而是负载类型错配。MySQL 的行存引擎与 B+ 树索引是为 OLTP 的点查和事务设计的：按主键取出几行很快，但要对几亿行做 `GROUP BY` 聚合时，它必须把整行（包括用不到的列）从磁盘读上来再过滤，I/O 放大得厉害。ExitLag 的"用户行为分析 + 网络路由测绘"恰恰是典型 OLAP 负载——少列、多行、全表扫、重聚合。换成列存 + 向量化执行后，只读用到的列、压缩率又高，同一份数据要读的字节数可以低一个数量级，这才是"数十亿行也能秒回"的物理原因。而 Materialized View 则是另一层杠杆：把聚合结果在写入时就物化好，查询时不再扫明细。

## 深入了解

访问：[www.exitlag.com](www.exitlag.com)

访问：[www.datacosmos.com.br](https://www.datacosmos.com.br/)

## 总结

- **选型要看负载形态，不看厂商宣传。** ExitLag 的业务（多路由发包决策、按地区/IP/连接类型的分析）产生的是高写入、重聚合的事件流，属于 OLAP；继续用 MySQL 做这件事，加机器也追不上。
- **Materialized View 是"用写入换读取"的核心杠杆。** 把聚合结果在插入时算好，查询就退化成读小结果集；数据量越大，这个杠杆的收益越明显。
- **压缩率直接变成成本。** 列存让同类数据相邻存放，压缩比高，磁盘占用下降，这部分收益是直接体现在账单上的。
- **可视化层的选择要匹配使用者。** 聚合数据接 Grafana / Power BI 做看板，同时保留即席查询给需要深挖的人，两者并不冲突。
- **适用边界：** 这篇是客户案例，没有给出查询延迟、压缩比、具体表结构等工程细节；如果要做自己的选型评估，这些数字还需要自己压测得到。
