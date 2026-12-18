# timeShift（GrafanaBuzz，周报）第 53 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 53
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-53/
> 发布日期：2018-07-21

---

## 核心要点

- 本期重点是一条案例：PingCAP 用 Grafana 排障 TiDB 集群的**上千个指标**——这是「指标多到看不过来」这一问题的早期公开实践样本。
- 插件侧 2 新 1 更新：新增 **Akumuli** 时序数据库数据源（带完整查询编辑器、支持 templating）与 **TrafficLight Panel**（每个 query 一盏灯，可叠加在图片背景上），**Clickhouse** 数据源优化了 range time series 的内存占用。
- 自建 Grafana 用 `grafana-cli` 更新插件，Hosted Grafana 一键更新——两条路径的区分从这时起就是周报的标准提示。
- 社区文章主线是「用 Grafana 接非典型数据源」：Azure Stream Analytics、ArangoDB + collectd、Philips Hue 智能灯测室温、Raspberry Pi + InfluxDB + Home Assistant。
- 稳定版本仍是 **5.2.1**，本期没有新版本发布，内容重心完全在生态。

## 导读

这是 timeShift 周报第 53 期。它回答的是一个具体的问题：当监控对象从「一台机器」变成「上千个指标」时，Grafana 该怎么用？PingCAP 的 TiDB 案例给出了一种答案——不是把指标砍掉，而是靠 dashboard 组织与下钻。其余内容偏生态扫描：两个新插件把 Grafana 的触角伸向 Akumuli 这种小众时序库和「状态灯」这种非曲线表达，四条社区文章则展示了家庭自动化、Azure、ArangoDB 这些边缘场景。读完你能知道 2018 年 7 月插件生态的边界在哪，也能理解为什么「插件即数据源适配器」是 Grafana 长期的核心竞争力。

---

### 欢迎回到 TimeShift

本周我们展示两个全新的插件，外加一个案例研究，讲 PingCAP 如何排障他们 TiDB 集群里上千个指标。另外，本周推文回归，用一张图庆祝法国队夺得世界杯。请享用！

有想在后续 TimeShift 里推荐的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版本：Grafana 5.2.1

**新特性**

- Elasticsearch 告警终于来了！
- ARM 原生构建——Grafana 现在为更多平台提供 ARM 原生构建！
- 改进 Docker 镜像，支持 docker secrets
- 安全——让你的 Grafana 实例更安全
- Prometheus——对齐（alignment）方面的增强
- InfluxDB——支持一个新函数
- 告警——新增 Discord 类型的告警通知渠道
- Dashboard 与面板——保存与导入方面的增强

查看 Grafana v5.2.1 的全部新内容。

**立即下载 Grafana 5.2.1**

#### 博客圈精选

[**Grafana 如何帮助 PingCAP 排障 TiDB 部署**](https://grafana.com/grafana/ping-cap-case-study?utm_source=blog&utm_campaign=timeshift_53&pg=timeshiftgrafanabuzz-1w-issue-53&plcmt=in-text)：一份案例研究，讲 PingCAP 如何用 Grafana 诊断并排障他们开源 TiDB 集群上的上千个指标。

[**用 Stream Analytics job 把 Azure 日志送进 Grafana**](https://www.linkedin.com/pulse/azure-log-grafana-using-stream-analytics-jobs-matthieu-rossi/)：学习如何用 Azure Stream Analytics job 把数据导出到 Azure SQL，并在 Grafana 里可视化。

[**如何用 collectd、Prometheus 和 Grafana 监控 ArangoDB**](https://www.arangodb.com/tutorials/monitoring-collectd-prometheus-grafana/)：ArangoDB 的团队整理了一份教程，讲如何为 ArangoDB 安装、配置并可视化指标。

[**用 Philips Hue、Node-RED 和 Grafana 监控室温**](https://www.linkedin.com/pulse/room-temperature-monitoring-philips-hue-node-red-j%C3%BCrgen-breitenbaumer/)：这份操作指南讲如何用 Philips Hue 智能家居照明系统测量房间温度，并在 Grafana dashboard 里可视化这些数据。

[**用 Grafana 可视化数据**](https://selfhostedhome.com/visualizing-data-using-grafana/)：我们看到用 Grafana 做家庭自动化数据可视化的兴趣爆发式增长。这个教程演示如何在 Raspberry Pi 上配合 InfluxDB 与 Home Assistant 安装并运行 Grafana。

#### Grafana 插件

本周我们有一个 Clickhouse 数据源的更新，以及两个新插件要分享。取决于你的安装方式，更新插件有两种路径——自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 用一键更新。

**新插件**

- **Akumuli Data source** —— Akumuli 时序数据库现在有了已发布的 Grafana 数据源插件。它包含一个功能完整的查询编辑器，并支持 templating。

**新插件**

- **TrafficLight Panel** —— 一个带交通灯的新状态面板已发布。TrafficLight Panel 允许你为每个 query 添加一盏交通灯，并把它放在一张图片背景上。

**更新插件**

- **Clickhouse Data source** —— 增加了一项性能改进，优化 range time series 的内存使用。详见这个 PR。

**本周推文**

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 当你支持法国但手里只有 Grafana #FRA —— Louis (@lpoinsig) 2018 年 7 月 16 日

让美好时光流转！（Laissez le bon temps rouler!）

> 💡 **译注**：TrafficLight Panel 这种「非曲线面板」为什么在 2018 年值得单列？因为当时 Grafana 的面板生态几乎全被「时间序列曲线」占据，而大量运维判断其实是**离散状态**——服务是绿的还是红的、队列是堵的还是通的。把状态映射成一盏灯，等于承认「不是所有监控结论都需要一张折线图」。这也是后来 Grafana 里 Stat、State timeline、Status history 等面板出现的同一条线索：可视化的目标从「展示数值」转向「展示判断」。而「把灯放到图片背景上」这种能力，实际上是给工厂产线、机房平面图这类**空间化布局**留了一个入口。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**PromCon 2018 | 德国慕尼黑 - 2018 年 8 月 9–10 日**

Tom Wilkie：*Prometheus Monitoring Mixins：用 Jsonnet 打包 Dashboard、告警与 Exporter* —— Prometheus 提供了强大的开源监控与告警能力，但随之而来的是更高的自由度，使得预配置的监控「包」很难做。同时，一种共识正在形成：某个软件包的开发者，最适合来运维这套软件，至少是最适合构建基础监控配置的人。

在这个演讲里，我们介绍一种用 Jsonnet（Google 推出的一门配置语言）来打包和部署「Monitoring Mixins」的技术——Mixins 是 dashboard、告警定义与 exporter 的可扩展、可定制的组合。这项技术让开源项目的开发者可以在发布代码的同时发布最佳实践监控配置，也让用户可以消费、定制并保持更新。我们会给出 Kubernetes 以及 Consul、Vault、Cassandra 等服务的 Mixin 示例。

David Kaltschmidt：*在 Grafana 里探索你的 Prometheus 数据* —— Grafana 是 Prometheus 事实上的 dashboard 方案。现在想象你收到了一条告警寻呼。Grafana 往往是你事件响应的起点：你看一个时间序列面板，形成一个假设，然后想继续深挖。我们构建了一个全新的区域来满足这件事——让你在不破坏 dashboard 的前提下快速迭代 Prometheus 查询。我会演示新的 Explore UI，以及它如何融入你排障与数据探索的工作流。

我们也是 PromCon 2018 晚宴社交活动与 diversity scholarship 的骄傲赞助方。希望能见到你！

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们很自豪赞助今年的 Sensu Summit！来波特兰过夏天，向监控领域最敏锐的运维工程师们学一手！

**CloudNative London 2018 | 英国伦敦 - 2018 年 9 月 26–28 日**

Tom Wilkie：*用 Prometheus 监控 Kubernetes* —— 在这个演讲里，Tom 会梳理一套能跑起来的 Prometheus-on-Kubernetes 监控系统的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 与 Grafana。你会了解到搭起这套环境的几种方法：手工方式、使用 CoreOS 的 Prometheus Operator，或者使用 Prometheus Ksonnet Mixin。

Tom 还会分享一些把 Prometheus 监控榨出最大价值的小技巧，包括常见的坑以及你应该针对什么做告警。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_53&pg=timeshiftgrafanabuzz-1w-issue-53&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_53&pg=timeshiftgrafanabuzz-1w-issue-53&plcmt=in-text)。

## 总结

- 「上千个指标」不是靠砍指标解决的，PingCAP 的做法是靠 dashboard 分层与下钻组织信息量——这套思路在今天的「指标太多」场景里依然是默认答案，只是工具从手工 dashboard 换成了 SLO 视图与 exemplar 跳转。
- 两个新插件说明 Grafana 的插件模型在 2018 年已足够通用：Akumuli 需要自定义查询语言（它自己的 HTTP API 而非 PromQL），TrafficLight 需要自定义渲染（不走时间序列），两者都能在不改核心的前提下接入。
- Clickhouse 数据源的「优化 range time series 内存使用」值得留意：列式数据库一次返回大范围序列时，客户端侧的内存与反序列化开销往往才是瓶颈，这类改动通常比新增函数更能改善真实体验。
- 四条社区文章的共性是把 Grafana 当成「最后一百米的展示层」——数据来自 Azure、ArangoDB、智能灯泡、Raspberry Pi，各不相同，但都只需要一个能画时间序列的通用前端。
- 周报里「自建用 grafana-cli、Hosted 用一键更新」这句提示长期重复出现，它其实暗示了一个运维现实：插件版本与 Grafana 主版本之间存在兼容矩阵，跨版本升级插件前应先确认目标实例的版本下限。

