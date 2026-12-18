# timeShift（GrafanaBuzz，周报）第 48 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 48
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-48/
> 发布日期：2018-06-09

---

## 核心要点

- **Grafana 5.2.0-beta1** 发布，最大变化是 **Elasticsearch 告警**正式落地，其余为 ARM / Mac 平台下载包、改进的 Docker 镜像、Prometheus 相关改进、Discord 告警通知和面板层面的优化。
- 本期是 2018 年 Monitorama 波特兰站的现场周报，作者在现场与社区交流，并预告了 9 月的 Monitorama AMS。
- 插件侧 4 个变动：新增 **Status Group By Panel**，Breadcrumbs Panel 适配 Grafana 5.0 的新 URL 结构，KairosDB Data Source 回归更新，Clickhouse Data Source 支持默认库、通配符 ad-hoc 过滤与 `GROUP BY` 维度解析。
- 博客圈 6 篇里最值得看的是 GitLab 公开 dashboard——它把微软收购 GitHub 之后项目外流的曲线直接画了出来，是「用 Grafana 观察行业事件」的样本。
- 两场活动值得留意：InfluxDays London 上 David Kaltschmidt 讲 Grafana 的新 Flux 查询语言支持，TimeSeries Boston 上 Jacob Lisi 讲 Kubernetes 监控该采哪些指标。

## 导读

这是 timeShift 周报第 48 期，发布时 Grafana Labs 团队正在波特兰参加 Monitorama。这一期的主线是 5.2.0-beta1：Elasticsearch 告警是这个 beta 最实质的新能力，意味着告警不再只绑定 Graphite、Prometheus、InfluxDB 这类时序数据源。插件板块则体现出 5.0 带来的连锁反应——新 URL 结构逼着 Breadcrumbs 这类面板插件跟着改，而 KairosDB 数据源从核心代码里被移出后终于有了社区维护。读完这一期，你能知道 5.2 该不该升级、哪些插件在动，以及 2018 年 6 月监控社区正在讨论什么。

---

### 欢迎回到 TimeShift

这周我们在波特兰参加 Monitorama——我们最喜欢的年度会议之一。我们借机跟老朋友叙旧、认识了新朋友，也成为这个由热爱数据与监控的极客组成的社区的一部分。期待 9 月的 Monitorama AMS！

同样在这周，我们发布了 Grafana v5.2.0-beta1，而且……**Elasticsearch 告警来了**！今天就可以下载试用，并告诉我们你的想法。这个 beta 版本的具体内容见下。

#### 最新 beta 版本：Grafana 5.2.0-beta1

除 Elasticsearch 告警之外，我们还带来了一批其他增强：

- 下载包现已支持 ARM 与 Mac 平台
- 改进的 Docker 镜像
- Prometheus 相关改进
- Discord 告警通知
- Dashboard 与面板改进

我们非常期待发布这个新的 beta 版本，欢迎试用并告诉我们你的想法。看看 Grafana v5.2.0-beta1 还有哪些新东西。

**立即下载 Grafana 5.2.0-beta1**

#### 博客圈精选

[**GitLab 的 Github Importer Dashboard**](https://monitor.gitlab.net/dashboard/db/github-importer?orgId=1&from=now-30d&to=now)：看 GitHub 社区对微软收购一事的反应很有意思。在 GitLab 的公开 dashboard 里，你能看到公告之后 GitHub 项目迁往 GitLab 的初始尖峰。看起来它正在回归常态，但持续盯一段时间会更有趣。

[**Prometheus 与 Grafana**](https://xincto.me/2018/05/prometheus-et-grafana.html)：这是「搭建自己的 Grafana 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-48&plcmt=in-text) 监控栈」系列的第 3 篇。第 1 篇讲 [Prometheus 的工作原理](https://xincto.me/2018/05/prometheus-concepts-de-base.html)，第 2 篇演示[如何给 Python 代码做埋点](https://xincto.me/2018/05/prometheus-bien-demarrer-en-python.html)。

[**Grafana 5 的数据源自动配置**](https://www.unixdaemon.net/sysadmin/automatic-datasource-config-grafana-5/)：一篇短文，介绍 Grafana 5 里新加入的数据源 provisioning 功能，能省掉手工点选。

[**快速安装 Prometheus、node\_exporter 与 Grafana**](https://fritshoogland.wordpress.com/2018/06/06/quick-install-of-prometheus-node_exporter-and-grafana/)：用 Ansible 分三步装好 Prometheus、node\_exporter 和 Grafana 的简短教程。

[**如何在 Ubuntu 18.04 与 Debian 9 上安装 Grafana**](https://computingforgeeks.com/how-to-install-grafana-on-ubuntu-18-04-debian-9/)：一份快速指南，覆盖几种不同的安装与配置方式：从 APT 仓库装，以及用 .deb 包装。

[**用 Docker、MQTT、Grafana、InfluxDB、Python 和 Arduino 玩起来**](https://gonzalo123.com/2018/06/04/playing-with-docker-mqtt-grafana-influxdb-python-and-arduino/)：Gonzalo 想借着玩 Grafana 和 InfluxDB 的机会做个传感器监控原型（例子用的是简单电位器）。他给出了完整步骤、源码，以及原型跑起来的视频，你可以照着做一个类似的东西。

#### Grafana 插件

每周我们都会介绍 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-48&plcmt=in-text) 上新增和更新的插件。保持插件更新很重要，因为作者们一直在提交 bug 修复和新功能。更新 Grafana 插件很简单——自建 Grafana 用 grafana-cli 工具，Hosted Grafana 一键更新。

**新插件**

- **Status Group By Panel** —— 这个新面板是 Vonage Status Panel 插件的一个 fork。区别在于它能从同一个数据源承载多个值、对不同的序列分组，并选定其中一个指标作为面板的整体状态。

**更新插件**

- **Breadcrumbs Panel** —— 更新以适配 Grafana 5.0 的新 URL 结构。

- **KairosDB Data Source** —— 它以前是 Grafana 核心内置的，所以看到它重新有动作、有新更新是件好事。这次更新包含若干 bug 修复，以及对 KairosDB 移动平均聚合器（SmaAggregator）的支持。

- **Clickhouse Data Source** —— 这个数据源有一批新变化：
  - 新增数据源设置项「默认数据库」。设置之后，query builder 会自动填好，也让 ad-hoc 过滤更方便（感谢 @vavrusa）
  - 支持多表 dashboard 的通配符 ad-hoc 过滤（感谢 @vavrusa）
  - 从 `GROUP BY` 中解析维度以简化查询（参见饼图与 worldmap 的示例）（感谢 @vavrusa）
  - `$timeCol` 更名为 `$dateCol`，以更清晰地表达列类型（感谢 @simPod）

#### 我们在招人！

我们正在纽约 / 斯德哥尔摩以及远程岗位招聘有热情、有才华的工程师！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**InfluxDays London 2018 | 英国伦敦 - 2018 年 6 月 14–15 日**

David Kaltschmidt —— *Grafana 与 Flux*

新的 Influx 函数式查询语言（现在叫 Flux）为分析类与数据科学类查询大幅提速。David 会简要介绍这门语言的特性和一个可用部署需要哪些部件。Grafana 是一个开源 dashboard 方案，与 InfluxData 一样热爱分析与数据科学。正因如此，他们非常期待展示 Grafana 里对 Flux 的新支持，以及几个常见分析场景，帮你把数据用出最大价值。

我们同时是 InfluxDays London 的赞助商——为期两天的技术演讲，围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术。

**TimeSeries Boston | 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群健康与性能至关重要，但哪些指标最该放进 dashboard、最该拿来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当作数据源，让你的 Grafana dashboard 更上一层；(3) 管理多集群时该怎么办。这些话题都会展开，帮大家把 Kubernetes 监控做到位。

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们很自豪赞助今年的 Sensu Summit！来波特兰过夏天，向监控领域最敏锐的运维工程师们学一手！

> 💡 **译注**：Elasticsearch 告警这件事在 2018 年的意义比今天大得多。当时 Grafana 的告警统一走「告警规则 + 通知渠道」这条链路，但可用的数据源长期只有 Graphite、Prometheus、InfluxDB 这几个时序库；Elasticsearch 里存的是日志和事件，形态是索引文档而不是数值时间序列，要在上面做告警得单独写一套查询与聚合逻辑。所以这条 beta 发布意味着 Grafana 的告警从「时序专属」变成了「数据源无关」，也解释了为什么同期 Clickhouse、KairosDB 这些非主流数据源也在密集跟进——数据源越多样，告警层统一的价值越大。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 我知道这对绝大多数人来说肯定太冷门/太无聊了，我也知道这只是「宝宝的第一个监控系统」，但看看这个 grafana dashboard 👌 —— Cait (@CaitlinDelia) 2018 年 6 月 6 日

干得漂亮 Caitlin！如果需要任何帮助，一定要告诉我们。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_48&pg=timeshiftgrafanabuzz-1w-issue-48&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_48&pg=timeshiftgrafanabuzz-1w-issue-48&plcmt=in-text)。

## 总结

- 5.2.0-beta1 的核心是 Elasticsearch 告警，它把 Grafana 告警从「只认时序库」推进到「多数据源告警」，是这一版真正的分水岭。
- 插件板块里的 Breadcrumbs 更新提醒了一件事：Grafana 5.0 改了 URL 结构，凡是硬编码旧路由的插件都会失效，升级主版本时要顺带盘一遍在用插件。
- Clickhouse 数据源那组改动（默认库、通配符 ad-hoc 过滤、`$timeCol` → `$dateCol`）属于「查询体验」而非「能力」层面的改进，对多表 dashboard 的日常使用帮助最大。
- GitLab 那个公开 dashboard 说明 dashboard 不只是运维工具：把外部事件（收购公告）和内部指标（项目迁移量）叠在同一张时间轴上，本身就是一种叙事。
- 周报里的活动和招聘信息时效性极强，只有 2018 年年中有效，不要当作长期参考。
