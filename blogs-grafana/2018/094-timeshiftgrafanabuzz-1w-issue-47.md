# timeShift（GrafanaBuzz，周报）第 47 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 47
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-47/
> 发布日期：2018-06-02

---

## 核心要点

- 稳定版仍是 **Grafana 5.1.3**，本期无新补丁；重点仍是修复 Firefox 下图例随滚动条位移（#11830）那个问题。
- 推荐了 **CERN 的开源实践**：CERN 不复造轮子，而是复用已有开源方案并回馈社区，是 Grafana 的重度用户，并在 GrafanaCon 上讲过「Monitoring at CERN」。
- 指出了一条产品趋势：客户不愿再多一个可视化 UI，而是要求厂商直接对接他们已在用的开源工具（如 Grafana），这正是 Grafana 插件架构的立足点。
- 汇总多篇实践：Cloudprober 黑盒监控、Grafana 4.0 起支持的邮件告警配置、以及两例智能家居/无线传感器的数据可视化。
- 本期是 Monitorama PDX（6 月 4–6 日）的赞助方，活动区与上一期高度重合。

## 导读

这是 Grafana 周报 timeShift 的第 47 期，属于典型的「生态速览」：七篇社区文章导语、一条版本说明、一份与上期重合的活动日程。它回答的问题是「这一周生态里哪些文章值得读、行业在往哪个方向走」。最值得留意的不是某一篇文章，而是 REDtalks 那段观察——客户开始拒绝「又一个可视化界面」，转而要求厂商对接 Grafana 这类开源工具；这句话解释了 Grafana 插件架构为什么在 2018 年之后成为它的护城河。另外 Cloudprober 那条补上了黑盒监控这一层，CERN 那条则给出「大型机构如何消费开源」的样本。读完你能判断自己该补哪一层监控，也能理解 Grafana 在数据源生态里的位置。

---

### 欢迎回到 TimeShift

这一周我们覆盖面很广：通用监控原则、家庭自动化、CERN 如何在粒子加速器工作中使用开源项目，还有更多。有想在这里推荐的文章？[联系我们](mailto:hello@grafana.com)。

我们很高兴成为 [Monitorama PDX](http://monitorama.com)（6 月 4–6 日）的赞助方。如果你也去，记得来打个招呼！

#### 最新稳定版本：Grafana 5.1.3

这个补丁版本修复了一个在 Firefox 中被报告过的滚动问题：在 Graph 面板里，每移动一次滚动条，图例文字就会跟着位移（#11830）。Grafana v5.1 的其他新内容见 release notes。

**立即下载 Grafana 5.1.3**

#### 博客圈精选

[**［视频］用 Azure 与 Grafana 做监控**](https://grafana.com/blog/2018/05/31/monitoring-with-azure-and-grafana/?utm_source=blog&utm_campaign=timeshift_47&pg=timeshiftgrafanabuzz-1w-issue-47&plcmt=in-text)：Grafana Labs 首席工程师 Daniel Lee 最近做了一场演讲，回答了几个问题：我们为什么要监控系统？什么是白盒监控？Azure Monitor 插件是什么，我该怎么用它监控自己的 Azure 资源？在讲完一些监控基本原则之后，他深入介绍了新的 Azure Monitor 插件，并演示如何创建你自己的 Grafana 插件。

[**CERN 如何使用 Linux 与开源**](https://www.linux.com/blog/2018/5/how-cern-using-linux-open-source)：欧洲核子研究组织（CERN）是开源软件的拥护者。他们不自己发明并维护一套方案，而是复用那些已经在解决类似挑战的开源项目的既有成果，并回馈项目以壮大社区。CERN 是 Grafana 的重度用户，也在我们最近的大会上做过分享。可以看看那场[「Monitoring at CERN」](https://www.youtube.com/watch?v=ksjDBjApl6Q)演讲。

[**REDtalks.live #32 —— 统计与 Dashboard**](https://redtalks.live/2018/05/25/redtalks-live-32-stats-dashboards/)：你的数据大概不会只存在一处；它来自不同厂商，住在不同数据库里。Grafana 之所以变得如此流行，原因之一就是它能在同一个 dashboard、甚至同一张图上可视化来自不同数据源的数据。借助 Grafana 的插件架构，Grafana 可以被扩展以可视化新数据源与新型图表面板的数据。在这段视频里，Nathan 谈到他观察到的一种动向：客户不想再多一个用来可视化数据的 UI，他们希望厂商去对接自己已经在用的开源工具，比如 Grafana。

[**Grafana 告警与邮件通知**](https://dzone.com/articles/grafana-alerting-and-email-notifications)：告警功能在 Grafana 4.0 中加入，允许你给 dashboard 面板挂上规则，在预设阈值被越过时通知你。可用的通知渠道很多，包括 Slack、Pager Duty、邮件等。这篇文章带你走完在 Grafana 里配置邮件告警的整个过程。

[**用开源组件搭建家庭自动化**](https://www.hackster.io/stefaanv/building-automation-with-open-source-components-327b68)：我们看到用 Grafana 追踪智能家居数据的文章越来越多（我们甚至在 GrafanaCon EU 上有一场[演讲](https://www.youtube.com/watch?v=wtna51BLYMc)专门讲这个）。Stefaan 记录了他用开源软件打磨自家家庭自动化系统的过程，动机是省钱也省资源。

[**LoRa-Tooth：小型无线传感器**](http://www.instructables.com/id/LoRa-Tooth-Small-Wireless-Sensors/)：又一篇关于家庭自动化与 Grafana 数据可视化的文章。这篇细节丰富的文章会介绍各种传感器（门窗开合传感器、温湿度传感器、信标定位传感器、简单按钮等），并演示它们配合 dashboard 实时更新的效果。挺有意思。上周我家发现给狗喂了两遍食的时候，那个狗粮余量传感器就派上用场了（狗好像并不介意）。

[**Cloudprober：开源的黑盒监控软件**](https://opensource.googleblog.com/2018/03/cloudprober-open-source-black-box.html)：一篇讲如何上手 Google 开源项目 Cloudprober 的文章，它监控系统各组件是否可用以及性能如何。Cloudprober 会构建并导出标准指标，并提供一种简单方式把它们接入你现有的监控栈。

> 💡 **译注**：Cloudprober 这类工具补的是「黑盒监控」这一层，值得说清它为什么不能被白盒替代。白盒监控靠应用自己上报指标，一旦应用整体挂掉、或者上报通道（比如 Collector、Agent）本身故障，你会失去信号——最严重的故障往往伴随最彻底的监控静默。黑盒监控从外部发起探测（HTTP、TCP、ICMP、DNS 等），用的路径和真实用户接近，所以它能回答「用户现在能不能访问」。代价是它只知道结果、不知原因：探测失败后，你还得靠日志、trace、平台指标去定位。实践中的做法是让两者共存并交叉验证——黑盒报故障而白盒指标正常，往往意味着网络、DNS 或证书这类「链路中间」的问题。

#### Grafana Labs 正在招人！

我们在纽约/斯德哥尔摩以及远程都有职位，正在找有热情、有才华的工程师！你热爱开源软件吗？你享受攻克复杂挑战、构建未来的过程吗？想和一群很棒的人一起工作吗？来做下一个加入我们团队的人。

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Monitorama 2018 PDX | 俄勒冈州波特兰 —— 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**InfluxDays London 2018 | 英国伦敦 —— 2018 年 6 月 14 日**

David Kaltschmidt —— Grafana 与 IFQL

新的 Influx 函数式查询语言（IFQL）为分析与数据科学场景的查询强力加速。David 会简要介绍这门语言的特性和一个可用部署需要哪些组件。Grafana 是一款开源 dashboard 方案，与 IFQL 一样热衷于分析与数据科学。正因如此，我们非常期待展示 Grafana 内新增的 IFQL 支持，以及几个常见的分析用例，帮你把数据用出最大价值。

我们也是 InfluxDays London 的赞助方——两天的技术演讲围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术展开。

**TimeSeries Boston | 2018 年 7 月 17 日**

Jacob Lisi：Kubernetes 长什么样？用 Grafana 做性能监控与可视化 —— 监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标最该放进 dashboard、最该用来告警？Jacob 会讨论如何用 Grafana Kubernetes 插件与 PromQL 最有效地监控并可视化你的 Kubernetes 集群。议题包括：(1) 监控 Kubernetes 时该采集什么、怎么采集；(2) 如何把 Kubernetes 当作数据源，让你的 Grafana dashboard 更上一层；(3) 管理多个集群时该怎么办。

**2018 Sensu Summit | 俄勒冈州波特兰 —— 2018 年 8 月 22–23 日**

我们是今年 Sensu Summit 的赞助方！来夏天的波特兰，向监控领域最敏锐的运维工程师们学上一大堆。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 家酿与代码：这张 grafana 图显示的是发酵罐气闸处二氧化碳气泡逸出的速率，由红外传感器检测。#homebrewing #code #wemos —— Jonathan (@Jonathan_JFR) 2018 年 5 月 28 日
>
> 太棒了！我觉得这能让我的家酿效率高得多。

#### 感谢阅读

你希望在这里看到什么内容？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_47&pg=timeshiftgrafanabuzz-1w-issue-47&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_47&pg=timeshiftgrafanabuzz-1w-issue-47&plcmt=in-text)。

## 总结

- REDtalks 那段观察是本期信息量最大的一句：厂商被要求「对接客户已有的 Grafana」而不是「再提供一个新 UI」，这是插件/数据源模型能长期成立的商业理由，而不只是技术选择。
- Cloudprober 补黑盒监控，Grafana 告警补「阈值越界后通知谁」——这两块常被混为「监控都做了」，实际分属完全不同的故障发现路径。
- 邮件告警这条要留意 Grafana 4.0 的时间点：告警能力是 4.0 引入的，2018 年的实践文章大多还在讲通知渠道配置，而不是告警规则本身的可靠性（分组、抑制、去重）。
- CERN 的案例说明大型机构消费开源的方式是「复用 + 回馈」，而不是「自研替代」，这对评估内部造轮子的必要性是个参照。
- 7 篇文章里有 2 篇是智能家居场景，反映出 Grafana 在 2018 年已经不只是运维工具，而是通用的时序数据展示层——这个定位既扩大了用户面，也埋下了「专业监控需求」与「通用可视化需求」的张力。
