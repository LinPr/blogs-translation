# timeShift（GrafanaBuzz，周报）第 38 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 38
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-38/
> 发布日期：2018-03-31

---

## 核心要点

- **Grafana 5.0.4** 发布，修掉了一批具体问题：Kubernetes 1.7.14 / 1.8.9 / 1.9.4 上 Docker 无法启动、折叠面板无法直接链接或渲染、带告警规则的 provisioning dashboard 不生成告警等。
- 该版本还修了 `root_path` 带子路径时告警通知里回跳 Grafana 的链接错误，以及告警通知器「上传图片」设置默认值错误。
- 因长周末，这期是精简版，只保留版本说明、博客圈精选和即将举行的活动。
- 活动部分给出四个近期会议：Percona Live、KubeCon + CloudNativeCon EU、Monitorama、InfluxDays London。
- CNCF 用公开 Grafana 实例展示旗下所有项目的 GitHub 统计与趋势，是「用 dashboard 看组织级数据」的典型样本。

## 导读

这是 Grafana 周报 timeShift 的第 38 期，因长周末而做了精简：正文主体是 5.0.4 的 bug 修复清单、几篇社区文章推荐，以及一份会议日程。它回答的问题是「5.0.4 到底修了什么、接下来生态里有什么值得关注」。最有实用价值的是那份修复清单——每一条都对应一个具体的 issue 编号，从 Kubernetes 上启动失败到折叠面板无法渲染，都是升级到 5.x 之后容易踩到的真实故障。活动部分则给出了 Grafana Labs 在 2018 年上半年的演讲路线，其中 Time Series Engine 和 Monitoring Mixins 两场能帮你理解 GrafanaCloud 当时的技术选择。读完你能判断自己是否该升到 5.0.4，也能顺带了解 2018 年春可观测性社区的关注点。

---

### 欢迎回到 TimeShift

由于长周末假期，这周的 timeShift 是精简版。本周早些时候我们发布了 **Grafana v5.0.4**，包含对告警、快照、在 K8s 上启动 Grafana 等问题的修复。具体 bug 修复见下面一节。祝你阅读愉快，下周见！

#### 最新稳定版本

本周我们推出了 Grafana 5.0.4。最新版本中的 bug 修复包括：

- **Docker**：在 Kubernetes 1.7.14、1.8.9 或 1.9.4 上无法启动 Grafana（grafana-docker 仓库 #140，感谢 @suquant）
- **Dashboard**：修复了折叠面板无法被直接链接/渲染的问题（#11114、#11086、#11296）
- **Dashboard**：带告警规则的 provisioning dashboard 应当创建告警（#11247）
- **Snapshots**：在快照中，Graph 面板在右侧错误地渲染了图例（#11318）
- **Alerting**：当 `root_path` 包含子路径时，回跳 Grafana 的链接不正确（#11403）
- **Alerting**：告警通知器的「上传图片」设置默认值不正确（#11413）

查看完整的 release notes 了解 Grafana v5.0.4 的特性与修复。

**立即下载 Grafana 5.0.4**

#### 博客圈精选

[**用 Grafana 监控 AWS CloudWatch**](http://www.blog.labouardy.com/aws-cloudwatch-monitoring-with-grafana/)：学习如何用 Grafana 原生的 CloudWatch 支持，为 CloudWatch 指标搭建可交互的动态 dashboard。这篇文章帮你设置数据源、创建 dashboard，并利用变量把 dashboard 扩展到展示不同的 AWS region 与实例。

[**Instana APM 的 Grafana 插件**](https://www.instana.com/blog/grafana-plugin-for-instana-apm/)：几周前我们欢迎新的 [Instana 数据源插件](https://grafana.com/plugins/instana-datasource/installation?pg=timeshiftgrafanabuzz-1w-issue-38&plcmt=in-text) 加入不断增长的集成列表。这周 Jim 展示了把 Instana 数据接进 Grafana 有多简单。

[**Bit v. Byte：第 17 集**](https://www.bitvbyte.com/)：Bit v. Byte 是一档播客，不只聊监控相关的工具与技巧，也覆盖广泛的互联网话题。在最新一期里，Adam 提到了 Grafana，讲到了新的 v5 版本并讨论了其中一些新特性。谢谢 Adam！

[**CNCF 公开 Dashboard**](https://k8s.devstats.cncf.io/d/12/dashboards?refresh=15m&orgId=1)：Cloud Native Computing Foundation 的公开 Grafana 实例我们之前推荐过，但值得再分享一次。看着他们旗下所有项目的 GitHub 统计与趋势集中在一处、用 Grafana 呈现，非常有意思。

> 💡 **译注**：这份修复清单里，「在 Kubernetes 1.7.14 / 1.8.9 / 1.9.4 上无法启动」这条值得多看一眼。它修在 grafana-docker 仓库而不是 Grafana 主仓库，说明问题出在镜像的启动脚本或基础镜像，而非 Grafana 本体——这类「升级 Grafana 之后容器起不来」的故障，排查时应该先看镜像 tag 和 entrypoint，而不是去翻 Grafana 的 changelog。同理，`root_path` 那条也是典型的多级代理场景坑：当 Grafana 挂在 nginx 的某个子路径下时，告警通知里的链接需要把前缀拼回去，否则点开就是 404。

#### GrafanaCon 视频与演示文稿已可用

如果你还没听说：所有视频都已上线，演示幻灯片链接也在 Grafana 官网上。感谢所有演讲者与赞助商帮我们把这场活动办得如此精彩；我们已经在为年底的 GrafanaCon US 2018 物色场地。请留意 Twitter 上的公告！

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Percona Live 2018 | 加州圣克拉拉 - 2018 年 4 月 23–25 日**

Raj Dutt —— *metrictank：为 GrafanaCloud 构建新的时间序列引擎*

时间序列数据库正像蘑菇一样冒出来。在 Grafana Labs，我们专门为 GrafanaCloud 构建了一个新引擎。我们为什么要这么做？来听听设计考量、经验教训，以及我们在设计这个同时兼容 Graphite 与 Prometheus 的引擎时所做的权衡。

**KubeCon + CloudNativeCon Europe 2018 | 丹麦哥本哈根 - 2018 年 5 月 2–4 日**

Tom Wilkie —— [Prometheus](https://grafana.com/oss/prometheus/) *Monitoring Mixins：用 Jsonnet 把 Dashboard、告警与 Exporter 打包在一起*

在这场演讲中，我们介绍一种用 Jsonnet（Google 的一种配置语言）打包与部署「Monitoring Mixins」的技巧——它是 dashboard、告警定义与 exporter 的可扩展、可定制的组合。这个技巧让开源项目的开发者可以把最佳实践的监控配置随代码一起发布，让用户可以消费、定制并保持更新。我们会给出 Kubernetes 以及 Consul、Cassandra 等其他服务的示例 Mixins。

我们同时以 Startup Sponsor 身份赞助 KubeCon + CloudNativeCon。欢迎到我们的展台，了解如何用 GrafanaCloud 监控 Kubernetes。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**InfluxDays London 2018 | 英国伦敦 - 2018 年 6 月 14 日**

来参加我们赞助的两天技术演讲，主题围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 我喜欢了 @YouTube 的一个视频（https://t.co/9npR2boXnQ —— Evolution of grafana（Gource Visualization）[2017-10-18]）。—— Droguerías Galáctica (@DroGalactica) 2018 年 3 月 26 日
>
> 有趣的代码贡献可视化，展示了 Grafana 自首次提交以来的成长。

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 我们做得怎么样？

感谢你读完又一期 timeShift。请告诉我们你的想法！还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_38&pg=timeshiftgrafanabuzz-1w-issue-38&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_38&pg=timeshiftgrafanabuzz-1w-issue-38&plcmt=in-text)。

## 总结

- 5.0.4 是一次纯修复版本，六条修复各自对应明确的 issue 编号；升级前值得逐条对照自己是否命中了这些问题。
- 其中「Kubernetes 上无法启动」修在 grafana-docker 仓库而非 Grafana 本体，提示这类故障要先查镜像与启动脚本。
- `root_path` 与告警链接的修复说明：把 Grafana 挂在反向代理子路径下时，所有对外生成的绝对 URL 都要带上前缀，否则告警通知里的链接会失效。
- 活动清单里的 metrictank 与 Monitoring Mixins 两场演讲，分别对应 GrafanaCloud 的存储引擎选型和「监控配置即代码」的打包思路，是理解当时技术路线的两个入口。
- 周报的活动信息具有强时效性，日期与场地只在 2018 年上半年有效，引用时别当作长期参考。
