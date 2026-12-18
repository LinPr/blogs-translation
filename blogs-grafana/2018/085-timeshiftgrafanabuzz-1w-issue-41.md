# timeShift（GrafanaBuzz，周报）第 41 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 41
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-41/
> 发布日期：2018-04-21

---

## 核心要点

- **Grafana 5.1.0-beta1** 发布，重头戏是新增 MSSQL 数据源、Heatmap 面板支持 Prometheus 直方图、告警支持 PagerDuty V2 API 与查询重试。
- 这一版修掉了一个被社区反复报的体验问题：5.0 引入的自定义滚动条组件导致整页滚动异常，5.1 改回「页面用原生滚动、dashboard 网格与面板才用自定义滚动条」。
- Docker 镜像有 **breaking change**：容器内 grafana 用户 UID 变了，5.1 之前创建的卷文件权限会不对，升级前必须按迁移文档改权限。
- Graph 面板支持左右 Y 轴零点对齐（issue #1271，躺了三年多）以及右轴门槛值（#7107）。
- 新增两个插件 Parity Report Panel（算两条序列的相对差异并设门槛）与 Boom Table Panel；另有 4 个插件更新。

## 导读

这是 timeShift 周报第 41 期，也是 Grafana 5.1 周期的起点——本期首次公布 5.1.0-beta1。它回答的问题是「5.1 相比 5.0 究竟改了什么、升级会不会踩坑」。和上一期只有插件更新的冷清相比，这一期信息量集中在 beta 的变更清单上：两个新功能（MSSQL 数据源、Prometheus 直方图进热力图）、一批查询层改进（Prometheus 支持 POST 的 query/query_range、Postgres/MySQL 缺区间可插 0 或 null、表模式时间列精度）、以及一个必须重视的破坏性变更——docker 镜像里 grafana 用户的 UID 变了。最后那条最容易在升级后炸出问题：如果你把 `/var/lib/grafana` 挂成数据卷，旧文件的属主会对不上新 UID，Grafana 起不来或写不进 sqlite。读完你能判断这版值不值得提前试用，也知道升级前该先做哪一步。

---

### 欢迎回到 TimeShift

本周的大新闻是 **Grafana v5.1.0-beta1** 的发布。这个 beta 版本新增了一批特性与增强，包括 MSSQL 支持、更多告警通知渠道、改进的 dashboard provisioning 能力，以及一些重要的 UX 修复——其中最值得一提的是最近被反复报的页面滚动问题。

Grafana Labs 团队接下来几周也要上路了：先是 4 月 23–25 日在加州圣克拉拉的 [Percona Live](https://www.percona.com/live/18/)，我们在那里演讲并赞助；然后是 5 月 2–4 日在丹麦哥本哈根的 [KubeCon + CloudNativeCon Europe 2018](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/)，同样演讲并赞助。希望能在其中某个会议上跟你打个招呼。你可以在[这里](https://grafana.com/events?pg=timeshiftgrafanabuzz-1w-issue-41&plcmt=in-text)看到我们所有即将参加的活动。

#### 最新 Beta 版本

```
        Grafana 5.1.0-beta1 is available for download. Major enhancements include:

            MSSQL: New Microsoft SQL Server data source #10093, #11298, thx @linuxchips
            Prometheus: The heatmap panel now supports Prometheus histograms #10009
            Postgres/MySQL: Ability to insert 0s or nulls for missing intervals #9487, thanks @svenklemm
            Postgres/MySQL/MSSQL: Fix precision for the time column in table mode #11306
            Graph: Align left and right Y-axes to one level #1271 & #2740 thx @ilgizar
            Graph: Thresholds for Right Y axis #7107, thx @ilgizar
            Graph: Support multiple series stacking in histogram mode #8151, thx @mtanda
            Alerting: Pausing/un alerts now updates new_state_date #10942
            Alerting: Support Pagerduty notification channel using Pagerduty V2 API #10531, thx @jbaublitz
            Templating: Add comma templating format #10632, thx @mtanda
            Prometheus: Show template variable candidate in query editor #9210, thx @mtanda
            Prometheus: Support POST for query and query_range #9859, thx @mtanda
            Alerting: Add support for retries on alert queries #5855, thx @Thib17
            Table: Table plugin value mappings #7119, thx infernix
            IE11: IE 11 compatibility #11165
            Scrolling: Better scrolling experience #11053, #11252, #10836, #11185, #11168
            Docker: Improved docker image (breaking changes regarding file ownership) grafana-docker #141, thx @Spindel, @ChristianKniep, @brancz and @jangaraj
            Folders: A folder admin cannot add user/team permissions for folder/its dashboards #11173
            Provisioning: Improved workflow for provisioned dashboards #10883

        Check out the full release notes to see the features and fixes in the beta release. We also have updated documentation for the new version.

    Download Grafana 5.1.0-beta1 Now
```

Grafana 5.1.0-beta1 已可下载。主要增强包括：

- **MSSQL**：新增 Microsoft SQL Server 数据源（#10093、#11298，感谢 @linuxchips）
- **Prometheus**：Heatmap 面板现在支持 [Prometheus](https://grafana.com/oss/prometheus/) 直方图（#10009）
- **Postgres/MySQL**：可以为缺失的时间区间插入 0 或 null（#9487，感谢 @svenklemm）
- **Postgres/MySQL/MSSQL**：修复表模式下时间列的精度问题（#11306）
- **Graph**：把左右 Y 轴对齐到同一刻度（#1271、#2740，感谢 @ilgizar）
- **Graph**：支持右侧 Y 轴的门槛值（#7107，感谢 @ilgizar）
- **Graph**：直方图模式下支持多条序列堆叠（#8151，感谢 @mtanda）
- **Alerting**：暂停/恢复告警现在会更新 `new_state_date`（#10942）
- **Alerting**：支持使用 PagerDuty V2 API 的 PagerDuty 通知渠道（#10531，感谢 @jbaublitz）
- **Templating**：新增逗号分隔的模板格式（#10632，感谢 @mtanda）
- **Prometheus**：在查询编辑器中显示模板变量的候选项（#9210，感谢 @mtanda）
- **Prometheus**：`query` 与 `query_range` 支持 POST（#9859，感谢 @mtanda）
- **Alerting**：告警查询支持重试（#5855，感谢 @Thib17）
- **Table**：Table 插件的值映射（#7119，感谢 infernix）
- **IE11**：IE 11 兼容性（#11165）
- **Scrolling**：更好的滚动体验（#11053、#11252、#10836、#11185、#11168）
- **Docker**：改进的 docker 镜像（文件属主方面有破坏性变更，grafana-docker #141，感谢 @Spindel、@ChristianKniep、@brancz 和 @jangaraj）
- **Folders**：文件夹管理员无法为文件夹及其 dashboard 添加用户/团队权限（#11173）
- **Provisioning**：改进 provisioned dashboard 的工作流（#10883）

查看完整的 release notes 了解这个 beta 版本的特性和修复。我们也更新了新版本的文档。

**立即下载 Grafana 5.1.0-beta1**

> 💡 **译注**：Docker 那条「文件属主方面的破坏性变更」是这一版最容易被忽略、也最容易在升级后炸出来的问题。容器里跑的 grafana 用户 UID 变了，而你如果按老习惯把 `/var/lib/grafana` 挂成宿主目录或数据卷，里面文件的属主还是旧 UID——新容器启动时会因为没有写权限而写不进 `grafana.db`，表现为反复重启或者 dashboard 全部消失。正确做法不是 `chmod 777`，而是在升级前按官方的 Docker 迁移文档把卷内文件 `chown` 到新 UID。同理，Prometheus「`query`/`query_range` 支持 POST」看着只是个开关，实际解决的是查询串过长被代理或网关按 URL 长度截断的问题——把大段 PromQL 塞进 GET 的 query string 在多层网关后面经常静默失败。

#### 博客圈精选

[**Grafana 与开源社区是如何走到一起的**](https://medium.com/ft-product-technology/how-grafana-and-the-open-source-community-came-together-9e0cb87cb735)：两位参会者对我们最近一次 GrafanaCon 的精彩回顾。在这篇文章里，他们聊了会议亮点，也分享了一些现场最喜欢的轶事。

[**用 Prometheus 与 Cumulus Linux 做网络监控**](https://techbloc.net/archives/2874)：学习如何监控 Cumulus Linux 交换机、把指标上报给 Prometheus，再用 Grafana 可视化。关于如何安装与配置 Prometheus 和 Grafana 的参考，可以读他的[上一篇文章](https://techbloc.net/archives/2573)。

[**用 Akka 与 Grafana 可视化 IoT 设备（ScalaUA2018）**](https://www.youtube.com/watch?v=uVzvDH3LYsE)：在这个来自 ScalaUA2018 的演讲视频里，Willem 讨论了如何用 Akka 从多个智能设备收集指标并在 Grafana 中可视化。说到监控智能设备，Erwin de Keijzer 在 GrafanaCon 上做了一场[很棒的演讲](https://www.youtube.com/watch?v=wtna51BLYMc)，讲他如何监控自家智能洗衣机的功耗。

[**TTN 网关 + 用 Resin.io 做监控**](https://www.bjoerns-techblog.de/2018/04/ttn-gateway-monitoring-mit-resin-io/)：如果你关注物联网，可能熟悉 The Things Network（TNN）。这篇文章带你了解如何用 InfluxDB 与 Grafana 监控一个 TNN 网关。

[**最佳 SecOps 工具：SecOps 军械库必备的 50 款工具**](https://www.threatstack.com/blog/best-secops-tools-50-must-have-tools-for-your-secops-arsenal/)：Threat Stack 整理了一份 SecOps 团队最有用工具的前 50 名，Grafana 在 dashboard 类别里排到了第 1 位！

#### Grafana 插件

本周有大量插件更新要分享。如果你用自建 Grafana，用 `grafana-cli` 工具安装与更新插件；Hosted Grafana 一键更新即可。

```
            NEW PLUGIN  

            Parity Report Panel - This new panel allows you to compare series, calculate the difference and set thresholds based on the difference. For example, if serie A returns 10 and serie B returns 15 then the difference is 50%. If you set the threshold to 20% then this would be visualized as an error. You can create your own advanced comparison functions using mathjs.

            Install

            NEW PLUGIN  

            Boom Table Panel - This new panel is a multistat panel for the Graphite data source. To learn more about this, check out the Boom Table site.

            Install

            UPDATED PLUGIN  

            NetCrunch App - This latest release adds support for template queries. This allows filtering of network nodes for specific Network Atlas View or Monitoring Pack.

            Update

            UPDATED PLUGIN  

            AppDynamics Datasource - The Premium plugin for AppDynamics received the following updates:

            Adds Top X functionality
            Fixes import dashboards with templates
            Adds Server Visibility Metrics support
            Adds Value/Min/Max/Sum options
            Adds Time Offset functionality

            Update

            UPDATED PLUGIN  

            Organisations Panel - This panel can be added to a dashboard and used to switch to another organization in Grafana. It received an update to make it work with Grafana 5.0.

            Update

            UPDATED PLUGIN  

            Clickhouse Datasource - The very actively maintained Clickhouse Data Source plugin has been updated with some fixes including:

            Fix broken AST when using nested SELECT without FROM statement
            Strict statement matching
            Rebuild queries from AST only if adhoc filters were applied

            Update
```

- **Parity Report Panel**（新）：这个新面板可以比较序列、计算差异，并基于差异设置门槛。例如序列 A 返回 10、序列 B 返回 15，那么差异是 50%；如果你把门槛设成 20%，这种情况就会被可视化为错误状态。你还可以用 mathjs 写自己的高级比较函数。
- **Boom Table Panel**（新）：这是面向 Graphite 数据源的多状态（multistat）面板，更多信息见 Boom Table 官网。
- **NetCrunch App**（更新）：最新版本增加了对模板查询的支持，可以按特定的 Network Atlas View 或 Monitoring Pack 过滤网络节点。
- **AppDynamics Datasource**（更新）：AppDynamics 的高级（Premium）插件获得以下更新——新增 Top X 功能、修复带模板的 dashboard 导入、新增 Server Visibility Metrics 支持、新增 Value/Min/Max/Sum 选项、新增 Time Offset 功能。
- **Organisations Panel**（更新）：这个面板可以加到 dashboard 上，用来切换到 Grafana 里的另一个 organization。本次更新让它兼容 Grafana 5.0。
- **Clickhouse Datasource**（更新）：维护非常活跃的 Clickhouse 数据源插件获得了一批修复，包括——修复嵌套 SELECT 且没有 FROM 语句时 AST 损坏的问题、更严格的语句匹配、仅在应用了 adhoc 过滤器时才从 AST 重建查询。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Percona Live 2018 | 加州圣克拉拉 - 2018 年 4 月 23–25 日**

Raj Dutt —— *metrictank：为 GrafanaCloud 构建新的时间序列引擎*

时间序列数据库正像蘑菇一样冒出来。在 Grafana Labs，我们专门为 GrafanaCloud 构建了一个新引擎。我们为什么要这么做？来听听设计考量、经验教训，以及我们在设计这个同时兼容 Graphite 与 Prometheus 的引擎时所做的权衡。

**KubeCon + CloudNativeCon Europe 2018 | 丹麦哥本哈根 - 2018 年 5 月 2–4 日**

Tom Wilkie —— *Prometheus Monitoring Mixins：用 Jsonnet 把 Dashboard、告警与 Exporter 打包在一起*

在这场演讲中，我们介绍一种用 Jsonnet（Google 的一种配置语言）打包与部署「Monitoring Mixins」的技巧——它是 dashboard、告警定义与 exporter 的可扩展、可定制的组合。这个技巧让开源项目的开发者可以把最佳实践的监控配置随代码一起发布，让用户可以消费、定制并保持更新。我们会给出 Kubernetes 以及 Consul、Cassandra 等其他服务的示例 Mixins。

Goutham Veeramanchaneni —— *The Engine behind Prometheus*

这场演讲会介绍 TSDB：它的高层用法与保证，并展示只要会一点 Go，就能把一个可靠的时间序列数据库引入自己的技术栈。

Goutham Veeramanchaneni —— *TSDB：过去、现在与未来*

TSDB 是支撑 Prometheus 2.0 的存储引擎，也是它在速度与资源利用率上全面大幅提升的主要原因。但它同时是 Prometheus 引入的一个 Go 库，任何人都可以用它当作可靠的时间序列数据库。

它正在活跃开发中，这场演讲会带你走过这段历程：基准测试、新特性、可怕的 bug 与大胆的想法。这也会帮助听众理解这个库，并希望他们用起来、贡献起来。

我们同时以 Startup Sponsor 身份赞助 KubeCon + CloudNativeCon。欢迎到我们的展台，了解如何用 GrafanaCloud 监控 Kubernetes。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**InfluxDays London 2018 | 英国伦敦 - 2018 年 6 月 14 日**

来参加我们赞助的两天技术演讲，主题围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> Beautiful waves of traffic per instance when doing rolling restart #MonitoringArt #DevOps #Prometheus #Grafana pic.twitter.com/SKHeCIPtOg

滚动重启时，每个实例的流量画出漂亮的波。#MonitoringArt #DevOps #Prometheus #Grafana —— Arne S (@A_r_n_e) 2018 年 4 月 17 日

> 我很想看到它以流式方式实时呈现。

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 下周见！

感谢你读完又一期 timeShift。你希望在这里看到什么内容？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_41&pg=timeshiftgrafanabuzz-1w-issue-41&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_41&pg=timeshiftgrafanabuzz-1w-issue-41&plcmt=in-text)。

## 总结

- 5.1.0-beta1 的两个新功能是 MSSQL 数据源与 Prometheus 直方图进 Heatmap 面板，后者让「延迟分布随时间怎么变」终于能在 Grafana 里直观看。
- 破坏性变更只有一条但很致命：docker 镜像里 grafana 用户 UID 变化，挂载旧数据卷升级前必须先按迁移文档改文件属主。
- 滚动条修复的本质是收回 5.0 过度接管：页面回归原生滚动，自定义滚动条只用在 dashboard 网格与面板容器内。
- 告警能力补齐了两块短板——PagerDuty V2 API 与告警查询重试；后者意味着查询偶发失败不再直接变成一条误报。
- 两个新插件都值得关注：Parity Report 用相对差异做门槛，适合「A/B 两份数据应当接近」的场景；Boom Table 补了 Graphite 生态缺的多状态表格。
