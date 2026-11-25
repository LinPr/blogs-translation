# timeShift(GrafanaBuzz, 1w) 第 34 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 34
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-34/
> 发布日期：2018-02-17

---

## 核心要点

- **GrafanaCon EU 的普通门票（General Admission）售罄**，只剩少量 Angel Tickets，收入 100% 捐给 Electronic Frontier Foundation（EFF）。
- **Grafana 5.0 beta 3 发布**，修掉 MySQL 索引长度问题、若干 UI bug，并改进了文档。
- 5.0 的新特性清单里最值得关注的是 **Dashboard provisioning 与 Datasource provisioning**——数据源和 dashboard 都能用配置文件声明，不再只靠 UI 点。
- **Persistent dashboard URL** 让 dashboard 可以改名而不破坏已有链接，这对被外部系统引用的 dashboard 是硬需求。
- 本期插件侧只有两个更新：Clickhouse Data Source 修了 AST 里的数组索引、加了查询编辑器自动补全；Gnocchi Data Source 在查询编辑器里加了资源类型下拉框。
- 路透社报道沃尔玛云计划时，镜头扫过其 Sunnyvale NOC，画面中心就是 Grafana dashboard。

## 导读

这一期的主线是「5.0 快发布了，beta 3 在收尾」——修 MySQL 索引长度、修 UI、补文档，都是发布前的常规动作。真正值得细看的是新特性清单里那两条 provisioning：把数据源和 dashboard 从「UI 里的对象」变成「配置文件里的声明」，这是 Grafana 走向可自动化部署的前提，也是后面所有 GitOps 式 dashboard 管理做法的起点。插件部分本期很少（团队时间都在发布上），但 ClickHouse 与 Gnocchi 的两个改动都很具体。读完你会知道 beta 3 修了什么、provisioning 为什么重要，以及为什么「持久化 dashboard URL」这种小功能其实是给别人用的 API 契约。

---

## 欢迎阅读 TimeShift

本周的大新闻是 GrafanaCon EU 的普通门票已经售罄！感谢 Grafana 社区对 GrafanaCon 的支持与热情，我们期待交付一场高价值、有意思、而且最重要的是好玩的会议。目前还有少量 Angel Tickets 在售——不要错过来阿姆斯特丹跟我们一起的最后机会！

## 最新 Beta 版本

**Grafana 5.0 beta 3 已可下载。** 最新的 beta 修掉了 MySQL 索引长度问题、消灭了一些 UI bug、改进了文档，另外还处理了若干被反馈的次要问题。如果你还完全没试过 v5，这里有一些很不错的新特性：

- **新的 Dashboard Layout Engine**：拖拽、放置、调整尺寸都容易得多，并且支持新的布局类型。
- **新的 UX**：UI 在外观和功能上都有大幅改进。新的 Light Theme 现在看起来相当不错。
- **Dashboard Folders**：帮你把 dashboard 组织起来。
- **文件夹与 dashboard 上的 Permissions**：便于管理规模较大的 Grafana 部署。
- **把用户编进 teams**，并在新的权限系统里使用。
- **Datasource provisioning**：可以通过配置文件来配置数据源。
- **Dashboard provisioning**：可以通过配置文件来配置 dashboard。
- **Persistent dashboard url**：可以给 dashboard 改名而不破坏链接。
- **Graphite Tags 与集成的函数文档。**

这两条 provisioning 特性实际上是同一条链路，只是对象不同：

{{< figure src="/images/posts/grafana/077-timeshiftgrafanabuzz-1w-issue-34/01-provisioning-flow.svg" caption="数据源与 dashboard 的声明写在文件里，Grafana 启动时扫描目录并加载成运行时对象，同时把这些对象标记为 provisioned、在 UI 里变为只读；下次启动会按文件重新覆盖。" >}}

查看完整 release notes 了解功能与修复，下方还有一段 v5 实操视频。

**立即下载 Grafana v5 Beta 3**

## 来自博客圈

[**沃尔玛上云，试图缩小与亚马逊的差距**](https://www.reuters.com/article/us-walmart-cloud/walmart-goes-to-the-cloud-to-close-gap-with-amazon-idUSKCN1FY0K7)：每次看到 Grafana 在真实场景里出现，我们都很兴奋。路透社最近写了一篇关于沃尔玛云计划的报道，并在他们位于加州 Sunnyvale 的 NOC 里拍摄了一段——画面中心正是 Grafana dashboard。

[**用 Prometheus 与 Grafana 监控 Spring Boot 应用**](https://g00glen00b.be/monitoring-spring-prometheus-grafana/)：这是一篇入门文章，讲如何让 Spring Boot 应用的监控跑起来，面向刚开始熟悉监控领域的人。它走完了安装、配置，直到你看到第一块 dashboard。

[**用预配置 dashboard 初始化 Grafana**](https://g00glen00b.be/monitoring-spring-prometheus-grafana/)：Ciro 讨论了 Grafana v5 Beta 的一个新特性——Dashboard provisioning。通过 YAML 配置文件管理 dashboard，能省掉大量必须在 UI 里手工完成的工作。这份演练为 Prometheus 搭了一块 dashboard。

## GrafanaCon EU 普通门票售罄！

但是——我们保留了一小批 Angel 门票，仍然可以购买。这些门票的收入 100% 捐给 Electronic Frontier Foundation，一家专注于在数字世界中捍卫公民自由的非营利组织。

每张门票包含：

- 30+ 位讲者，覆盖 Graphite、Prometheus、InfluxDB、Kubernetes、IoT 等
- 两天的早餐、午餐与茶点
- 会后派对（含晚餐与酒水）
- 会后派对之后 Grafana 5 发布派对的入场资格
- 一辈子的朋友！

**立即购票**

感谢我们的赞助商让这场会议成为可能！

## Grafana 插件

本周有几个插件更新。插件作者会频繁加新特性、修 bug，让你的插件表现更好——所以保持插件更新很重要。我们把更新做得很简单：自建 Grafana 用 `grafana-cli` 工具，用 Hosted Grafana 的话一键即可完成。

### 已更新的插件

**Clickhouse Data Source** —— Clickhouse 数据源收到若干更新与修复，包括：

- 修复：支持 AST 中的数组索引
- 新特性：ace-editor 中的列自动补全
- 修复：当查询里出现保留字名时正确格式化

**立即更新**

**Gnocchi Data Source** —— 收到一次小的 UX 更新。他们在查询编辑器里加了一个新的资源类型下拉框。

**立即更新**

## 即将举行的活动

在写代码的间隙，我们喜欢在各类会议和 meetup 上演讲、赞助和出席。我们也乐于介绍世界各地其他 Grafana 相关的活动。如果你正在办这样的活动，告诉我们，我们会列在这里。

**OpenNMS —— "Grafana" 入门 | Webinar，2018 年 2 月 21 日**

IT 监控能在硬件损坏或性能瓶颈对业务流程造成实质损害之前，提前发现企业网络中的这些问题。强大的开源软件 OpenNMS 可以监控网络（包括所有联网设备），并记录各类数据以供分析与规划。在 2018 年 2 月 21 日的下一场 OpenNMS webinar 上，我们会介绍 "Grafana"——一个基于 Web、用来从各种数据源创建并展示 dashboard 的工具，它和 OpenNMS 可以完美结合。

**立即注册**

**NYC Metrics and Monitoring | 纽约，2018 年 2 月 22 日**

The Modern, Open Source Metrics Stack, told in 4 Acts —— 指标领域一直在演进。团队总在评估新技术、扩展现有技术，并寻找让它们协同工作的最佳方式。

今晚会有 4 场（也许 5 场）闪电演讲，聚焦这些挑战、大家用过和正在用以及感兴趣的技术。演讲节奏很快，之后会留充足时间讨论。

**立即注册**

### 本周推文

我们每周都会翻 Twitter，找一块有意思／好看的 dashboard 展示出来！#monitoringLove

> 一个小小的传感器项目，也许能让孩子们动点 STEM 的脑筋……当然，我也可以玩玩图表之类的东西！家里各处放了 DHT22、BMP180 和 DS18B20 传感器。再加上 RPi、collectd、influxdb 和 grafana……我还给 collectd 写了个 Python 插件！pic.twitter.com/RuNiwdPC4e
> —— Andy G7UHN (@G7UHN) 2018 年 2 月 15 日

很高兴看到孩子们这么早就开始折腾这些东西！真是一项很酷的亲子活动。

### Grafana Labs 正在招聘！

我们热爱开源软件，也乐于迎战复杂挑战去构建未来。我们的代码从世界各地发出，并且热爱与社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

查看我们的开放职位

## 我们做得怎么样？

又一个本期结束。你怎么看？希望在这里看到其他类型的内容吗？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_34&pg=timeshiftgrafanabuzz-1w-issue-34&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_34&pg=timeshiftgrafanabuzz-1w-issue-34&plcmt=in-text)。

> 💡 **译注**：provisioning 值得单独解释，因为它是「dashboard 能不能进 Git」这个问题的前置条件。5.0 之前，dashboard 和数据源都是**运行时的、存在 Grafana 数据库里的对象**：你在 UI 里建、在 UI 里改，删掉就没了，换台机器重建得靠手工或用 API 写脚本。provisioning 引入的是一条单向同步链路：Grafana 启动时扫描 `provisioning/` 目录下的 YAML 和 JSON，把里面的数据源与 dashboard 加载进来并标记为 provisioned——**这些对象在 UI 里变成只读**，因为它们的真身是文件，改了下次重启就被覆盖。这既是优点也是限制：优点是多环境部署、版本回滚、code review 全部成立；限制是「临时在 UI 上调一下」这条路径被关掉了。今天基于 Terraform / Grafana Operator / file-provisioning 的整套做法，源头就是这一版。

## 总结

- 5.0 beta 3 是发布前的收尾版本：MySQL 索引长度、UI bug、文档是主要改动。
- 5.0 的组织能力（folders、permissions、teams）与自动化能力（datasource / dashboard provisioning、持久化 URL）是同一批需求的两面：多团队共用就必须能分权，也就必须能声明式创建。
- provisioning 会把这些对象在 UI 里变成只读，换来的是多环境部署与版本回滚；这个取舍需要提前和团队讲清楚。
- 插件本期只有两个：ClickHouse 的 AST 数组索引修复与 ace-editor 列补全、Gnocchi 的资源类型下拉。
- 门槛最低的上手路径仍是「安装 → 配置 → 看到第一块 dashboard」，本期博客圈的两篇入门文章都在讲这个。
