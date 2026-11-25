# 用全新的 Amazon Athena 插件查询与分析 Amazon S3 数据

> 原文标题：Query and analyze Amazon S3 data with the new Amazon Athena plugin for Grafana
> 原文链接：https://grafana.com/blog/query-and-analyze-amazon-s3-data-with-the-new-amazon-athena-plugin-for-grafana/
> 发布日期：2021-12-14

---

## 核心要点

- Grafana 与 AWS 团队合作发布了 Athena 数据源插件，可以用标准 SQL 直接查询 S3 上的数据并在 Grafana 中可视化，无需为查询单独搭服务器。
- Athena 是交互式 serverless 服务，支持 CSV、JSON、ORC、Arvo、Parquet 等格式，并集成 AWS Glue Data Catalog，能直接查询 CloudFront、ELB 等多个 AWS 服务写入 S3 的数据。
- 插件自带精选仪表盘，开箱即读 AWS Cost & Usage Report（CUR），可直接查看按区域、数据源、数据库拆分的成本。
- 查询编辑器支持 SQL 语法高亮与宏：`$_timeFilter` 跟随 Grafana 时间选择器动态过滤，`$_table` 和 `$_column` 下拉宏用于按库表结构拼动态查询。
- 除查询外还支持模板变量、注解与告警：样板仪表盘里用注解在月度成本超过 850 美元时画出虚线标记。
- 插件基于开源实现，代码与完整宏列表都在 [grafana/athena-datasource](https://github.com/grafana/athena-datasource) 仓库。

## 导读

这篇介绍的是 Grafana 与 AWS 合作推出的 Athena 数据源插件，回答「我 S3 里堆了一堆日志和账单数据，能不能不搬进时序库就直接在 Grafana 里看」。结论是可以：Athena 负责用 SQL 扫 S3，插件负责把 SQL 编辑体验、时间过滤、变量、注解和告警补齐，成本数据这类「存在 S3、偶尔查一次」的场景因此不必再走 ETL。读完你会知道插件的四块能力各自解决什么，以及为什么 `$_timeFilter` 这类宏在扫大表时不是可选项。

---

*本文由 Grafana 研发部软件工程师 Sarah Zinger 与 Amazon Managed Grafana 团队软件开发工程师 Robbie Rolins 共同撰写。Sarah 隶属于云数据源小组，该小组负责构建把 Grafana 与各大云厂商连接起来的开源数据源插件。*

我们与 AWS 团队合作，最近发布了全新的 Athena 数据源插件。

[Athena](https://aws.amazon.com/athena/) 是一个交互式 serverless 服务，可以方便地用标准 SQL 分析 Amazon S3 中的数据。Athena 支持多种数据格式，包括 CSV、JSON、ORC、Arvo 和 Parquet。Athena 还与 AWS Glue Data Catalog 集成，让你可以基于一个集中的元数据存储来建表、查询数据，而这个元数据库覆盖了[众多 AWS 服务](https://docs.aws.amazon.com/athena/latest/ug/athena-aws-service-integrations.html)，比如 CloudFront、ELB 等。想对 S3 里的数据跑临时查询，Athena 是最省事的方式：不用配置和管理任何服务器。

现在有了这个插件，用户可以在 Grafana 里可视化所有的 Athena 查询，充分利用 Grafana 丰富的可视化选项，并在同一个 Grafana 仪表盘里把 Athena 的数据与其他多个来源的数据组合起来。

{{< figure src="/images/posts/grafana/813-query-and-analyze-amazon-s3-data-with-the-new-amazon-athena-plugin-for-grafana/01-query-path.svg"
    caption="Athena 插件的查询链路：Grafana 发出带宏的 SQL，插件负责编辑体验，Athena 经 Glue Data Catalog 定位 S3 上的对象并扫描。" >}}

> 💡 **译注**：理解这个插件的关键，是分清「谁在算什么」。Grafana 本身不执行 SQL，它只负责把查询文本、时间范围、变量取值拼好后发给 Athena；真正扫数据的是 Athena，按扫描的数据量计费。这意味着仪表盘上每多一个面板、每次刷新，都可能产生一次 S3 扫描开销——这也是后文强调 `$_timeFilter` 和注解（低频、按条件触发）的原因：在 Athena 上，查询成本与「扫了多少字节」直接挂钩，而不是与「返回了多少行」挂钩。

## Athena 插件特性

安装 Athena 数据源插件后，在配置页的 Dashboards 标签页里你会看到，这个插件自带一个精心制作的仪表盘，它被配置为读取 [AWS Cost Usage Reports（CUR）](https://docs.aws.amazon.com/cur/latest/userguide/cur-query-athena.html) 数据。

### 带宏的查询编辑器

当我们从 CUR 仪表盘里编辑某个面板时，可以看到插件的查询编辑器自带 SQL 语法高亮，并允许我们按区域、按数据源、按数据库发起查询，也可以使用插件配置页里设定的默认选项。

编辑器里还提供了一组可在查询中使用的宏，它们都记录在[插件的 readme](https://github.com/grafana/athena-datasource/#query-athena-data) 里。上面的例子里我们用了 `$_timeFilter` 宏，它会根据你在 Grafana 里选择的时间范围动态筛选数据。

`$_table` 与 `$_column` 这两个下拉宏让你可以浏览数据的表和列，并基于你的选择编写动态查询。

### 模板变量

在 Athena Cost & Usage Report 仪表盘里可以看到，我们用了好几个模板变量，让在不同数据源和服务之间浏览变得更容易。比如这里我们用了一个模板变量来选择所有服务，从而能下钻到某个具体服务的成本。

这个模板变量是在仪表盘设置页的 Variables 标签里、用它自带的查询编辑器创建的。

### 注解

我们还在样板仪表盘里提供了一个名为“Budget exceeded”的注解示例。把它打开后，每当月度成本超过 850 美元的预算，图上就会出现一条虚线。

它的配置方式与变量基本相同：进入仪表盘设置页的 Annotations 标签，用那里的查询编辑器来设置。

### 告警

插件同样支持告警：只需创建一个查询，切到 Alert 标签，配置你希望触发告警的条件即可。

## 进一步了解 Athena 插件

想进一步了解 Grafana 的 Athena 插件，可以查看项目的 [readme](https://github.com/grafana/athena-datasource)。想进一步了解 Athena 本身的用法，可以访问[亚马逊的概览文档](https://aws.amazon.com/athena)。

---

## 总结

- **适用场景是「数据已在 S3、查询频率不高」**：账单、审计日志、CloudFront 访问日志这类体量大但不需要秒级刷新的数据，用 Athena 直查比分出一套 ETL 进时序库更省事。
- **成本模型与传统数据源不同**：Athena 按扫描字节计费，面板刷新频率和查询范围直接决定开销；`$_timeFilter` 宏把 Grafana 的时间选择器下推到 SQL，是控制扫描量的第一道闸门，别写死时间条件。
- **Glue Data Catalog 是隐式前置条件**：Athena 靠它拿表结构，如果 S3 上的数据没有在 Glue 里登记，SQL 就没有可查的表——这一步经常被忽略，误以为是插件连不上。
- **样板 CUR 仪表盘可直接当模板用**：按区域/数据源/数据库三维下钻、服务级模板变量、预算注解、告警条件这四样，基本覆盖了成本类仪表盘的常见需求。
- **告警注意与 Athena 的计费组合**：告警会按规则评估周期反复执行查询，等于持续产生扫描成本，配置时要把评估间隔和查询范围一起算进去。
