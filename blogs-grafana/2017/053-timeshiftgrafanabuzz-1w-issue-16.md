# timeShift(GrafanaBuzz, 1w) 第 16 期：GrafanaCon EU 早鸟票开卖，Azure Monitor 插件接住 Cosmos DB 指标

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 16
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-16/
> 发布日期：2017-10-07

---

## 核心要点

- **GrafanaCon EU 早鸟票开卖**，数量有限，普通票开售前售完即止；CFP 收到 10 月底，入选讲师可获赠票。
- 微软开放了 **Azure Cosmos DB 部分指标**的 Azure Monitor API 查询，Grafana Labs 为此做了 **Azure Monitor 插件**（Grafana 4.5 可用）。
- **PNP for Nagios** 数据源修复若干问题并新增数学系数（mathematical factor）选项。
- **Google Calendar** annotation 数据源本周是小 bug 修复；**BT 的四个面板插件**（Status Dot / Peak Report / Trend Box / Alarm Box）全部更新，其中 Peak Report 不再支持点击排序。
- 本周 MVC 是 **Alin Sinpalean**：他的 Prometheus PR 让 `step` 与 `interval` 参数对齐，前后花了大量时间与 Prometheus 社区解释、辩论、迭代。

## 导读

这是 2017 年 10 月初的一期周报。最值得注意的不是插件更新，而是 Azure 那条：微软把 Cosmos DB 的一部分指标开放到 Azure Monitor API，Grafana 用插件把这条路接通了——这意味着「云厂商托管服务的黑盒指标」开始能进自建 dashboard。本期另一条线是 Prometheus：一个看起来只是「参数对齐」的 PR，背后是两个系统对采样步长语义的不同理解。读完你能知道早鸟票的时间窗口、Azure Monitor 插件在当时的定位，以及为什么 `step` 和 `interval` 这种细节值得社区吵上好几轮。

---

欢迎来到新一期 TimeShift。除了文章和插件的更新之外，这周我们还有一个大消息——**GrafanaCon EU 的早鸟票已经开卖了**！CFP 也会一直开放到 10 月底，如果你心里已经有题目，别拖到最后一刻，请尽早投过来。被选中的讲师会拿到一张免费参会票。

```
    早鸟票现已开卖
    在普通票开售之前，我们放出了一批数量有限的早鸟票。趁折扣还在、票还没卖完，赶紧下手！

        立即购买早鸟票

        想在 GrafanaCon 演讲？技术类与非技术类、长短不限。
        立即提交 CFP。
```

#### 博客圈

[**深入了解你的 Azure Cosmos DB：分区热力图、OMS 以及更多**](https://azure.microsoft.com/en-us/blog/get-new-insights-into-your-azure-cosmos-db-partition-heatmaps-azure-monitor-oms-and-audit-log/)：微软最近宣布可以通过 Azure Monitor API 访问 Azure Cosmos DB 的一部分指标。Grafana Labs 为 Grafana 4.5 做了 [Azure Monitor 插件](https://grafana.com/plugins/grafana-azure-monitor-datasource?utm_source=blog&utm_campaign=timeshift_16&pg=timeshiftgrafanabuzz-1w-issue-16&plcmt=in-text)来可视化这些数据。

这条消息的链路值得展开看一眼，因为它和「自己插桩、自己推指标」的路径形状完全不同：

![托管服务指标的取数链路：Cosmos DB 自身不暴露 Prometheus 端点，Grafana 只能作为 Azure Monitor API 的客户端，按订阅和资源 ID 去「拉」已经聚合好的指标。](/images/posts/grafana/053-timeshiftgrafanabuzz-1w-issue-16/01-azure-path.svg)

> 💡 **译注**：为什么这类「云厂商指标」必须走插件而不是直接抓端点？因为托管数据库不给你装 exporter 的位置，也不允许你自己跑 scrape。Azure Monitor 走的是另一套模型：你注册一个服务主体（service principal），Grafana 用它的凭据调 Azure Monitor API，按 subscription / resource group / resource 三级去查，拿回来的是云侧已经算好的指标，粒度和保留期都由云厂商决定。所以这条链路能看什么、能看多久，不取决于 Grafana，而取决于 Azure Monitor 那边开放了哪些 namespace 和 time grain——插件再更新也突破不了这个上限。

[**如何监控 Docker for Mac/Windows**](https://www.brianchristner.io/how-to-monitor-docker-for-mac-windows/)：Brian 受够了靠猜来判断开发机和测试环境的性能。这篇文章讲如何用 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-16&plcmt=in-text) 监控 Docker，从而更好地理解开发环境——毕竟他的目标是「监控一切」。

[**用 Prometheus 和 Grafana 监控 10000 台服务器**](https://blog.nagisa-inc.jp/archives/1405)：这篇讲的是 enokido 选择监控平台的过程。他列出了三个候选方案，逐一说明优缺点，并解释了为什么最后选了 Prometheus。

[**GitLab 的监控**](http://monitor.gitlab.net/?orgId=1)：看到世界各地公司用 Grafana 展示生产数据的 dashboard，总是很有意思。比如我们之前介绍过 [Wikimedia](https://grafana.wikimedia.org/?orgId=1) 公开分享的大量 dashboard。这一周我们发现 GitLab 也有公开的 dashboard 可以逛。

[**用 cAdvisor、InfluxDB 和 Grafana 监控 Docker Swarm 集群**](https://www.youtube.com/watch?v=Mhzm9w055nc)：在 Docker Swarm 这类可伸缩环境里，搞清楚应用处于什么状态很重要。这个视频讲了 Docker 概览、虚拟机与容器的对比、编排，以及如何监控 Docker Swarm。

[**Telemetry 入门：从 counter 得到可行动的时序数据**](http://blog.metamako.com/introducing-telemetry-time-series-data-from-counters)：学习如何使用来自各种不同来源、设备、操作系统和应用的 counter，生成可行动的时序数据。

[**ofp_sniffer 1.2 分支（docker/influxdb/grafana）即将到来的特性**](https://www.forwardingflows.net/ofp_sniffer_12_demo/#.WdGAdMv2hHw.twitter)：这个视频 demo 演示了 OFP_sniffer 即将推出的一些特性——它是一个 OpenFlow sniffer，用于生产网络的故障排查。

#### Grafana 插件

插件作者一直在加新功能、修 bug，所以让插件保持最新很重要。自建 Grafana 用 `grafana-cli` 更新；如果你用的是 Hosted Grafana，一键就能更新！有疑问或需要帮助，去我们的社区站点，Grafana 团队和社区成员都很乐意帮忙。

```
            插件更新

            PNP for Nagios Data Source —— PNP 数据源的最新版本修了一些问题，
            并新增了数学系数（mathematical factor）选项。

            更新

            插件更新

            Google Calendar Data Source —— 这一周 Google Calendar annotations
            数据源有一个小 bug 修复。

            更新

            插件更新

            BT Plugins —— 我们在 BT 的朋友很忙。目录里所有 BT 插件这周都更新了，
            包括 Status Dot Panel、Peak Report Panel、Trend Box Panel 和 Alarm Box Panel。

            变更包括：

            Internet Explorer 下自定义 dashboard 链接现在可以正常工作了。
            Peak Report 面板不再支持点击排序。
            Status Dot 面板的 tooltip 现在长得和 Grafana 原生 tooltip 一样了。
```

这四条更新里，`custom dashboard links now work in Internet Explorer` 这条容易被略过，但它其实是这套插件的核心使用场景之一：这些 BT 面板是装在「值班大屏」上的，而大屏背后的机器往往锁死在旧版浏览器上——所以「IE 能用」对这类部署是一等需求，不是兼容性洁癖。

#### 本周 MVC（Most Valuable Contributor）

每周我们都会介绍一些来自优秀开源社区的重要贡献。这一周，我们要感谢一位为改进 Prometheus 支持做了大量工作的贡献者。

```
                    pdoan017

                    感谢 Alin Sinpalean 的 Prometheus PR——它让 step 和 interval
                    两个参数对齐了。Alin 从 Prometheus 社区收到了大量反馈，
                    在 PR 就绪之前花了大量时间和精力去解释、辩论和迭代。
```

谢谢你！

```
Grafana Labs 在招人！
我们热爱开源软件，也乐于挑战复杂问题去构建未来。我们的代码从世界各地发出，并且热爱与社区协作。
如果这听起来让你兴奋，那你运气不错——我们正在招人！
查看开放职位

        本周推文
        我们每周都会翻一遍 Twitter，找一张有趣／好看的 dashboard 展示出来！#monitoringLove
        @grafana 正被 @FIWARE 用来构建智慧城市 dashboard，合作方是 @InfotecMexico 和 @ubiwhere，
        服务于 @SmartSDK 中的墨西哥城 #iot — Antonio Jara (@Antonio_Jara) 2017 年 10 月 5 日

        哇——很高兴能参与探索数据、看看墨西哥城正在如何演变。

        我们需要你的帮助！
        你手上有没有一张图，是因为数据本身漂亮、或者因为它提供了有意思的信息而让你喜欢？
        请联系我们。发推或者发邮件附上截图，我们会告诉你这个有趣的实验是什么。

        告诉我更多
```

#### 你怎么看？

本期就到这里！我们做得怎么样？欢迎在本文下方留言，或者去我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_16&pg=timeshiftgrafanabuzz-1w-issue-16&plcmt=in-text)发帖。帮我们把这本周报越做越好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_16&pg=timeshiftgrafanabuzz-1w-issue-16&plcmt=in-text)。

## 总结

- **Azure Monitor 插件是「云厂商指标」的标准姿势**：不装 exporter、不做 scrape，凭服务主体凭据向云 API 拉取，粒度和保留期由云侧决定，Grafana 只是展示层。
- **早鸟票 + CFP 是本期唯一有时效性的信息**：早鸟票在普通票开售前售完即止，CFP 截到 10 月底，入选讲师获赠票。
- **插件更新要看「谁在用」**：BT 那四个面板的改动里有 IE 兼容和 tooltip 对齐这种「面向大屏部署」的细节，脱离使用场景单看会觉得琐碎。
- **`step` 与 `interval` 对齐是个语义问题而非参数问题**：两个系统对采样步长、查询区间边界的理解不同，PR 的难点在说服社区接受哪种语义，这类改动通常比它看起来的影响面更大。
