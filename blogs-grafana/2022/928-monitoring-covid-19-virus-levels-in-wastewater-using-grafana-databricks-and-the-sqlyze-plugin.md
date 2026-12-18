# 用 Grafana、Databricks 和 Sqlyze 插件监测污水中的 COVID-19 病毒水平

> 原文标题：Monitoring COVID-19 virus levels in wastewater using Grafana, Databricks, and the Sqlyze plugin
> 原文链接：https://grafana.com/blog/monitoring-covid-19-virus-levels-in-wastewater-using-grafana-databricks-and-the-sqlyze-plugin/
> 发布日期：2022-05-19

---

## 核心要点

- Sqlyze Enterprise 插件以 ODBC 为核心，只要目标数据源存在 ODBC 驱动，就能在 Grafana 里用 SQL 查询它，无需学原生的查询语法。
- 把 Databricks 接进 Grafana 只需五步：装 Simba Spark 驱动、从集群的 JDBC/ODBC 标签页取连接参数、装 Sqlyze 插件、建数据源、Save & test。
- Linux 侧要额外装 unixODBC 并在 `odbcinst.ini` 里登记驱动，数据源配置里的 Driver 名字必须与 `odbcinst.ini` 中的条目名完全一致。
- CDC 的污水监测指标是「相对该站点历史水平的百分比」：0% 表示历史最低、100% 表示历史最高，趋势比绝对值更有意义。
- 用 query 类型的模板变量把州和县做成下拉，并把 `county` 变量开成多选，同一张 time series 就能横向比较多个县的曲线。

## 导读

这篇教程回答一个问题：数据躺在 Databricks 里、人坐在 Grafana 前面，中间该怎么连。作者用 Sqlyze Enterprise 插件（本质是 ODBC 的 Grafana 封装）打通了这条路，并以美国 CDC 的污水监测数据为例，一步步搭出从单厂趋势、服务人口、覆盖县列表到州/县联动的完整仪表盘。文中给出了 `odbcinst.ini` 的具体写法与两条可复用的 SQL，也交代了 `$state`、`$county` 这类变量在查询里如何被代入。读完你可以把这套链路照搬到任何有 ODBC 驱动的数据源上。

---

全新的 [Sqlyze Enterprise 插件](https://grafana.com/grafana/plugins/grafana-odbc-datasource/?pg=blog&plcmt=body-txt) 让你能把 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 实例连接到所有你常用的 SQL 数据库、许多 NoSQL 数据库，以及诸多其他非 SQL 数据源——从文档数据库到 ERP 系统，甚至 Slack。你不需要了解这些数据源的原生查询语法，直接用 SQL 就行。

Sqlyze Enterprise 插件的核心是 ODBC。市面上有数百个针对不同数据库/数据源的 ODBC 驱动。因此，只要存在对应的 ODBC 驱动，你现在就能在 Grafana 里用 SQL 查询它。

下图是从 Databricks 到 Grafana 面板的完整链路，注意每一跳的协议都在变：

![查询链路：Grafana 面板发出 SQL，Sqlyze 数据源把它交给 ODBC 驱动，由驱动翻译成 Databricks 能理解的语句，结果再原路返回。](/images/posts/grafana/928-monitoring-covid-19-virus-levels-in-wastewater-using-grafana-databricks-and-the-sqlyze-plugin/01-query-path.svg)

## 什么是 Databricks？

[Databricks](https://databricks.com/) 是一个流行的数据湖/数据仓库/AI 平台，它用 Apache Spark 高速处理海量数据，并提供非常快的指标查询。把它和 Grafana 搭配起来，我们就能做出既好看又飞快的仪表盘，从堆积如山的数据里切出有价值的洞察。

听起来不错吧？接下来看看怎样连接 Databricks 并跑一些 SQL 查询。

### 配置并连接 Sqlyze 插件与 Databricks

**第 1 步：** 安装驱动（目前需要手动安装，后续版本会更简单）。驱动可以从[这里](https://databricks.com/spark/odbc-drivers-download)获取。

*仅限 Linux 用户：*

- 用你所用 Linux 发行版的包管理器安装 unixODBC

  apt-get install unixodbc 或 yum install unixODBC
- 在 `odbcinst.ini` 文件里添加一个条目，它定义了驱动的安装位置。

  *可以用下面的命令找到你的 `odbcinst.ini`：*

  odbcinst -j

  `odbcinst.ini`（把下面的路径换成你自己的驱动路径）

```
[ODBC Drivers]
Databricks=Installed

[Databricks]
Driver=/Library/simba/spark/lib/libsparkodbc.so
```

**第 2 步：** 从 Databricks 获取驱动设置

- 进入你的集群，选择 JDBC/ODBC 标签页

![Databricks 集群的 JDBC/ODBC 连接参数页](https://a-us.storyblok.com/f/1022730/3c45668dd4/databricks-driver-settings.png/m/filters:format(webp):quality(90)/)

**第 3 步：** 在 Grafana 上安装 [Sqlyze 插件](https://grafana.com/grafana/plugins/grafana-odbc-datasource/?pg=blog&plcmt=body-txt)

**第 4 步：** 用你的驱动设置创建一个新的 Sqlyze 数据源，示例见下。注意：Driver 必须与 `odbcinst.ini` 文件中的条目名一致。

![新建 Sqlyze 数据源并填写驱动设置](https://a-us.storyblok.com/f/1022730/de8c694b91/databricks-new-sqlyze-data-source.png/m/filters:format(webp):quality(90)/)

**第 5 步：** 保存并测试

![Save & test 通过后的数据源状态](https://a-us.storyblok.com/f/1022730/054ebf427f/databricks-save-and-test-data-source.png/m/filters:format(webp):quality(90)/)

## 创建 Grafana 仪表盘并运行 SQL

在 Grafana 里创建好仪表盘和面板之后，选择你刚建的数据源。选中后，你会看到一个带 SQL 语法高亮的 SQL 编辑器。

> 💡 **译注**：这里体现的是 ODBC 这条路线的取舍。Grafana 每个数据库都要写一个独立的数据源插件，成本随数据库种类线性增长；而 ODBC 把「翻译方言」这件事下沉给驱动厂商（这里是 Simba 的 Spark 驱动），插件只需实现一次 SQL 到 ODBC 的映射。代价是驱动质量变成链路里最脆弱的一环——连接参数、字符集、并发模型都受它约束，出问题时要先怀疑驱动而不是 Grafana。

### 从 CDC 导入 COVID-19 污水监测数据

这个例子里我们挑了一个应景的主题：把美国疾病控制与预防中心（CDC）的 [COVID-19 污水监测数据](https://covid.cdc.gov/covid-data-tracker/#wastewater-surveillance)导入 Databricks，用来追踪 COVID-19 的社区传播。感染 COVID-19 的人会通过粪便排出病毒，因此污水监测成为公共卫生官员了解、监测乃至预测 COVID-19 在社区内传播的一种手段——尤其在家用检测变得流行、却更难记录和追踪之后。

这里我们要把某个污水处理厂所辖范围内的 COVID-19 病毒载量随时间变化的百分比可视化出来。首先需要说明这个「百分比」指标到底在表达什么。CDC 对该指标的定义如下：

*该指标显示某个站点的 SARS-CoV-2 病毒水平当前是高于还是低于该站点过去的历史水平。0% 表示该站点的水平处于历史最低，100% 表示处于历史最高。公共卫生官员会关注污水中病毒水平随时间上升的情况，并用这些数据辅助公共卫生决策。*

我写了一条查询（见下），展示密歇根州一家污水处理厂的百分比变化，并把时间范围调到 5 个月的窗口。

![密歇根州某污水处理厂 5 个月内的病毒载量百分比变化](https://a-us.storyblok.com/f/1022730/0e1d2b727c/dashboard-covid19-wastewater-michigan-query.png/m/filters:format(webp):quality(90)/)

这样，用 Grafana 我们就能持续监测这些变化。我们甚至可以在百分比变化越过某个阈值时设置告警。

### 如何按州和县查询 COVID-19 污水数据

这个数据集还提供了该污水厂服务范围内的人口数。再加一条查询和一个 [stat 面板](https://grafana.com/docs/grafana/latest/visualizations/stat-panel/?pg=blog&plcmt=body-txt)来展示这个指标。

![用 stat 面板展示服务人口](https://a-us.storyblok.com/f/1022730/bd6f83d496/dashboard-covid19-wastewater-population-served.png/m/filters:format(webp):quality(90)/)

我们还能看到这家污水处理厂管辖范围内的具体县。把受影响的县列出来会很有意思。由于可能涉及多个县，我们再加一个面板，用[表格](https://grafana.com/docs/grafana/latest/visualizations/table/?pg=blog&plcmt=body-txt)来展示。

![用表格展示该污水厂覆盖的多个县](https://a-us.storyblok.com/f/1022730/f564e0b819/dashboard-covid19-wastewater-counties.png/m/filters:format(webp):quality(90)/)

再加一个[文本面板](https://grafana.com/docs/grafana/latest/visualizations/text-panel/?pg=blog&plcmt=body-txt)来解释这个指标。到这里，一个完整的仪表盘已经有雏形了。

![加入文本面板说明指标含义](https://a-us.storyblok.com/f/1022730/795474bd09/dashboard-covid19-wastewater-text-panel.png/m/filters:format(webp):quality(90)/)

我此前把查询硬编码成了密歇根州。现在来加一些[模板变量](https://grafana.com/docs/grafana/latest/variables/?pg=blog&plcmt=body-txt)，让用户可以选择州和县，查看其他地方的污水处理厂——也许是离家更近的，或者他们未来要去旅行的地方——的病毒水平。

首先，添加一个[查询类型的变量](https://grafana.com/docs/grafana/latest/variables/variable-types/add-query-variable/?pg=blog&plcmt=body-txt)来获取州列表。

![用查询变量拉取州列表](https://a-us.storyblok.com/f/1022730/d68afd420e/dashboard-covid19-wastewater-state-query-type-variable.png/m/filters:format(webp):quality(90)/)

接着再加一个查询类型变量来获取县列表。在这条查询里，我们会引用 **state** 变量。

![县列表查询引用 state 变量](https://a-us.storyblok.com/f/1022730/c0bef8781c/dashboard-covid19-wastewater-county-query-type-variable.png/m/filters:format(webp):quality(90)/)

现在编辑我们的 [time series 面板](https://grafana.com/docs/grafana/latest/visualizations/time-series/?pg=blog&plcmt=body-txt)，把查询改成使用这些新变量。

```
select date_start as time, wwtp_jurisdiction, percentile
from default.nwss_public_sars_cov_2_wastewater_metric_data
where wwtp_jurisdiction = '$state'
and county_names = '$county'
order by date_start
```

同时把 stat 面板的查询也改成引用这些变量。

```
select max(population_served) from default.nwss_public_sars_cov_2_wastewater_metric_data
where wwtp_jurisdiction = '$state'
and county_names = '$county'
```

现在我们可以从仪表盘上选择 **state** 和 **county** 了。既然能选县，我就把原来那张县列表的表格面板去掉了。

![州与县都变成下拉之后的仪表盘](https://a-us.storyblok.com/f/1022730/5990dc2cee/dashboard-covid19-wastewater-state-county.png/m/filters:format(webp):quality(90)/)

这样不错，但能不能比较不同的县呢？可以！把 time series 的查询稍微改一下，并让 **county** 变量支持多选。

![多选县之后，同一张图里对比多个县的曲线](https://a-us.storyblok.com/f/1022730/bc8352d833/dashboard-covid19-in-wastewater-for-5-months.png/m/filters:format(webp):quality(90)/)

就是这样——借助 [Sqlyze 数据源插件](https://grafana.com/grafana/plugins/grafana-odbc-datasource/?pg=monitoring-covid-19-virus-levels-in-wastewater-using-grafana-databricks-and-the-sqlyze-plugin&plcmt=in-text)，我们能在 [Databricks](https://databricks.com/) 上查询 [COVID-19 污水监测数据](https://covid.cdc.gov/covid-data-tracker/#wastewater-surveillance)。

请记住，[Sqlyze 插件](https://grafana.com/grafana/plugins/grafana-odbc-datasource/?pg=blog&plcmt=body-txt)还能连接许多其他数据源，例如 [REST API](https://grafana.com/blog/2022/07/12/how-to-access-and-query-rest-apis-with-the-sqlyze-plugin-in-grafana/?pg=monitoring-covid-19-virus-levels-in-wastewater-using-grafana-databricks-and-the-sqlyze-plugin&plcmt=in-text)。更多示例敬请期待！

*Sqlyze Enterprise 插件面向拥有 Grafana Enterprise 许可证的用户提供。想了解更多信息或开始使用，请查看 **[Sqlyze 插件页面](https://grafana.com/grafana/plugins/grafana-odbc-datasource/?pg=monitoring-covid-19-virus-levels-in-wastewater-using-grafana-databricks-and-the-sqlyze-plugin&plcmt=in-text)** 或 **[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=sqlyze&pg=blog&plcmt=body-txt)**。*

---

## 总结

- **ODBC 是这条链路的枢纽**：Grafana 只发 SQL，方言差异全由驱动吸收；换数据源往往只是换一个驱动加一份连接参数。
- **驱动要先在操作系统层注册**：Linux 上 `odbcinst.ini` 的条目名就是 Grafana 数据源里 Driver 字段要填的值，两个名字对不上就会连接失败。
- **别把「百分比」当绝对值读**：CDC 的指标是相对该站点历史的百分位，0%/100% 是历史最低/最高，跨站点之间不可直接横比。
- **模板变量是仪表盘可复用的关键**：先用查询变量取州、再用州的值过滤县，`$state` 与 `$county` 在查询里按字符串代入，多选时自动展开成 `IN` 列表。
- **这套模式可以平移**：任何有 ODBC 驱动的系统（ERP、文档数据库、Slack）都能走同一条路，SQL 是统一的入口。
