# timeShift(GrafanaBuzz, 1w) 第 6 期：Hawkular 新查询界面、Annunciator 面板与 Zabbix 直连数据库

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 6
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-6/
> 发布日期：2017-07-29

---

## 核心要点

- 本期是 2017-07-29 的 timeShift 周报第 6 期，插件总数达到 **80 个**，本周新增 2 个插件、更新 3 个数据源插件。
- Hawkular 数据源发布 **1.0.10**，最大的变化是全新的查询界面，并引入 tag 查询语言与可返回百分位等聚合值的 stats 查询。
- 新面板 **Annunciator** 定位类似 Singlestat，把单条序列折成一个数字，并额外显示上下告警阈值、按数值相对阈值着色；只支持简单时间序列，不支持表格数据。
- Zabbix 插件升到 **3.6.1**，最大能力是从 Grafana 4.3 起可把 MySQL 作为原生数据源，直连 Zabbix 后端数据库查询，绕开 Zabbix server。
- `SimpleJson` 升到 **1.3.4**，Direct 模式支持 With Credentials，并修复了 `/search` 端点驱动的指标下拉 typeahead。
- 本周 MVC 是 **mtanda（Mitsuhiro Tanda）**：两周内 5 个 PR 被合并、9 个 PR 在开，Cloudwatch 数据源的多数改进来自他。

## 导读

这是一封社区周报，回答的是「这一周 Grafana 生态里有什么新东西值得动手试」。内容分四块：博客圈的四篇文章（Hawkular 插件重写查询界面、Express 应用免改造出指标、搭建 Collectd/Graphite 技术栈、十篇连载的「完美仪表盘」）、五个插件与面板的增改（其中 Zabbix 直连数据库最有实操价值）、一位连续两周高频贡献的社区成员，以及一条把游戏战绩接进 InfluxDB 的推文。读完之后你至少能拿到两条可操作的信息：2017 年 Grafana 的插件机制已经把「数据源适配」这件事外包给了社区，而 Zabbix 用户从此有了一条不经过 Zabbix server 的查询路径。

---

欢迎阅读新一期 timeShift！本周除了我们在网上搜罗到的好文章之外，还有两个新插件要公布，以及三个数据源插件的更新——它们将被归入我们的 [**80 个插件**](https://grafana.com/plugins?utm_source=blog&utm_campaign=timeshift_6&pg=timeshiftgrafanabuzz-1w-issue-6&plcmt=in-text)清单。废话不多说，直接开始吧！

#### 博客圈 —— [**Hawkular 数据源：为 Grafana 打造的全新查询界面**](http://www.hawkular.org/blog/2017/07/grafana-new-query-interface.html)

Hawkular 的朋友们最近一直在给他们的 [Hawkular 数据源插件](https://grafana.com/plugins/hawkular-datasource?utm_source=blog&utm_campaign=timeshift_6&pg=timeshiftgrafanabuzz-1w-issue-6&plcmt=in-text)做大更新。其中最显著的变化之一就是全新的查询界面！很值得读一读，看看他们在这个插件上投入了多少功夫。

- [**借助 Docker 和 Grafana，毫不费力地从 Express 应用中取出指标**](https://medium.com/@chamerling/getting-metrics-from-your-express-app-without-effort-with-docker-and-grafana-ac8f6c42cbfb)：Christophe 写了一篇上手指南，讲怎么把 Express 应用的指标导出来。他把需要用到的各个部件都拆解了一遍，并给了一个非常简单的示例。虽然他提到这种过于简化的做法大概不该用于生产环境，但作为一份给应用搭监控的入门指引，它确实很好跟。
- [**Collectd、Graphite 与 Grafana 的安装（第一部分）**](https://mnt-tech.fr/blog/installation-collectd-graphite-grafana-partie-1/)：这是一组即将连载的文章的第一篇，主题是搭起一套 Graphite 技术栈。本文深入讲 Collectd 的安装和各种配置项，第二、三部分会分别聚焦 Graphite 和 Grafana。
- [**Graphite、Graphios 与 Grafana**](http://vikshinde.blogspot.co.uk/2017/07/graphite-graphios-grafana.html)：在这篇内容详尽的文章里，Vikram 带你走完每一个步骤：用 Graphios 把 Nagios 中不同主机的指标发到 Graphite。
- [**寻找完美仪表盘：InfluxDB、Telegraf 与 Grafana**](https://www.jorgedelacruz.es/2016/06/29/en-busca-del-dashboard-perfecto-influxdb-telegraf-y-grafana-parte/)：Jorge 写了一个 **十篇的连载**，讲用 InfluxDB 和 Grafana 做监控。这场跨度整整一年的旅程，记录了他为自家基础设施构建完美仪表盘的全过程。

> 💡 **译注**：这四篇文章恰好覆盖了 2017 年 Grafana 用户的三种典型起点。第一种是「应用是我自己写的」——Express 那篇的做法是让应用把指标暴露出来，再用 Docker 把应用、时序库和 Grafana 一起编排起来，本质是**尽量少改业务代码，把采集外包给基础设施**。第二种是「存量监控挪过来」——Graphios 是 Nagios 生态里一个专门把 Nagios 的性能数据转发到 Graphite 的桥接守护进程，它存在的理由很朴素：Nagios 的 check 结果本来就是标准的性能数据格式（`label=value;warn;crit;min;max`），换掉 Nagios 的前端容易，换掉几百条 check 命令很难。第三种是「从零搭一套」——Collectd + Graphite 的组合在 2017 年仍是物理机和虚拟机监控的默认答案，Collectd 负责采集、Graphite 负责存储和渲染、Grafana 只负责画图。看懂这三条路径，也就看懂了当时 Grafana 为什么必须把「数据源」做成插件。

#### 插件与仪表盘

本周我们有三个热门数据源插件的更新，以及一个全新的面板和一个全新的应用要展示。Annunciator 与 Singlestat 面板类似，但加了一些新花样；GLPi 则是一个开源的资产管理与工单系统。这些插件全部都可以轻松更新和安装：自建 Grafana 上用 grafana-cli，Grafana Cloud 上一键安装即可。

**新插件：Annunciator Panel**

和 Singlestat 一样，Annunciator Panel 让你展示**单条**序列的那一个主要摘要统计值。它把整条序列归约成一个数字（取序列中数值的 max、min、average 或 sum）。Annunciator 还会显示上限与下限告警阈值，并按当前统计值相对阈值的位置给数值着色。这个面板是为简单的时间序列数据集设计的——与 Singlestat 不同，Annunciator 不支持基于表格的数据集。

**新插件：GLPi**

GLPi 是一个法国的开源资产管理、问题跟踪系统与服务台解决方案。这个新应用让你可以在 Grafana 里直接跟踪工单、用户、设备等等。

**插件更新：Hawkular**

Hawkular 数据源插件有大更新——全新的 tag 查询语言，以及能返回百分位之类聚合数据的 stats 查询。详细内容可以读他们的发布博客。

**插件更新：SimpleJson**

本周有几处更新和修复：

- Direct 模式下增加了对 With Credentials 的支持（请求时一并发送 Grafana 的 cookie）。
- 修复了指标下拉框（`/search` 端点）上的 typeahead 组件。

**插件更新：Zabbix**

这个热门插件的更新一直没停过。最近的更新包括：

- 支持直连数据库。
- 从 4.3 版本起，Grafana 可以把 MySQL 当作原生数据源使用。Grafana-Zabbix 插件现在能用这个数据源，直接从 Zabbix 数据库里查询数据。
- 新增移动平均（moving average）函数。
- 新增 `consolidateBy` 函数，可以指定时间序列数据的聚合方式。

下面这张图对比了 Zabbix 插件在 3.6.1 里同时支持的两种查询路径：

![Zabbix 数据源的两条查询路径：路径 A 走 Zabbix server 的 API，路径 B 借 Grafana 4.3 内建的 MySQL 数据源直连 zabbix 库，少了 server 这一跳，但要自行承担 SQL 与历史表的取数逻辑。](/images/posts/grafana/042-timeshiftgrafanabuzz-1w-issue-6/01-zabbix-query-paths.svg)

> 💡 **译注**：Zabbix 直连数据库之所以值得单独拎出来说，是因为它把一条「必须经过 Zabbix server」的链路砍掉了一环。走 API 时，Grafana 的每一次面板刷新都会变成 Zabbix server 上的一次 `history.get` 调用，而 Zabbix server 本身是单进程的事件处理器——仪表盘开得越多、刷新越频繁，越容易和告警评估抢资源；此外 API 的参数模型受版本约束，插件得跟着 Zabbix 的版本做兼容。直连 MySQL 走的是另一条路：Grafana 用内建的 MySQL 数据源把面板查询翻译成 SQL，直接打 `history` / `history_uint` / `trends` 这些表。代价也很清楚——库里躺着的是原始行，聚合与去重逻辑得自己写，`consolidateBy` 这个新函数正是为这件事准备的；同时数据库账号、网络可达性、以及历史表的数据保留期（Zabbix 的 housekeeper 会定期删旧数据）都变成了你需要自己负责的部分。一句话：API 是省心的默认选项，直连是给大规模仪表盘留的后门。

#### 本周最有价值贡献者

通常我们每周会挑一位不同的贡献者，但这次我们想再次表彰一位此前的获奖者。

**mtanda（Mitsuhiro Tanda）**

在过去两周里，mtanda 有 5 个 PR 被合并，还有 9 个 PR 处于开启状态。Cloudwatch 数据源的许多新改进都要感谢他，他在 Grafana 其他部分的贡献同样很多。再次感谢！

> 💡 **译注**：这条看起来像客套话，实际上是观察开源项目健康度的一个切口。一个数据源插件能不能长期用下去，往往不取决于官方排期，而取决于有没有一两个「自己要用、于是持续提 PR」的用户。Cloudwatch 尤其如此——它的指标维度、命名空间和分页规则都很啰嗦，官方很难投入专人长期打磨，社区贡献者的存在就是这类插件的生命线。同一期里 Hawkular 插件由 Hawkular 团队自己重写查询界面，是同一个机制的另一面。

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

感谢 @matthewv 展示他的 Battlefield 仪表盘——我们特别喜欢看到大家用新的、独特的方式来用 Grafana。

另外，数据真不错——我的击杀/死亡比正好是反过来的！:p

> Nerding out tonight. Wrote a script to get my @Battlefield stats into @InfluxDB so I could graph in @grafana. #wip #bf1 #statsonstats [pic.twitter.com/f193Z3eDvT](http://pic.twitter.com/f193Z3eDvT)
>
> — matthewv (@matthewv) 2017 年 7 月 27 日

#### 告诉我们做得怎么样

我们希望你能从这些周报里获得最大的价值，所以请不要吝惜反馈。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_6&pg=timeshiftgrafanabuzz-1w-issue-6&plcmt=in-text)发帖。帮我们把它做得更好。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_6&pg=timeshiftgrafanabuzz-1w-issue-6&plcmt=in-text)。

---

## 总结

- **这一期最实用的一条是 Zabbix 直连 MySQL**：它给「仪表盘一多就把 Zabbix server 拖垮」这个具体问题提供了绕行方案，代价是聚合逻辑、保留期和数据库权限全部自理，属于典型的「灵活性换运维负担」。
- **Annunciator 补的是 Singlestat 缺的那半个功能**：告警阈值的上下限可视化 + 按相对阈值着色，让单值面板从「显示一个数」变成「显示一个人眼能立刻判断好坏的数」；但它明确不支持表格数据集，选面板前要先确认数据形态。
- **Hawkular 1.0.10 说明插件可以自己长能力**：tag 查询语言与 stats 聚合查询都由上游团队实现，Grafana 只提供契约——这是插件机制在 2017 年已经跑通的证据。
- **80 个插件这个数字本身就是结论**：数据源适配的边际成本已经被压到「写一个 HTTP 服务」的量级，`SimpleJson` 这类通用契约的存在让长尾系统不必等官方支持。
- 一句话：这一期是 Grafana 生态从「官方出功能」转向「社区出适配器」的一个截面，而 Zabbix 的直连选项是其中唯一会改变生产架构的那一条。
