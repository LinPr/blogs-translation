# timeShift(GrafanaBuzz, 1w) 第 32 期：GitHub 破 2 万星、Grafana 5.0 下周发布与「仪表盘即代码」实践

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 32
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-32/
> 发布日期：2018-02-03

---

## 核心要点

- Grafana 在 GitHub 上突破 20,000 stars；Grafana 5.0 定于下周发布，官方同时公开征求反馈——发布时点从「正在准备」第一次变成了具体的一周。
- 本期最实用的一篇是 Weaveworks 的 Jonathan Lange 写的「Dashboards as Code」：把仪表盘与配置纳入版本控制，像对待其他代码与配置一样对待它们；他也会在 GrafanaCon EU 上就这个主题演讲。
- 另外四篇社区文章覆盖：在 OpenShift 原生 Prometheus 上配邮件告警并接 Grafana、MakeMyTrip 大规模电商监控栈系列、用 Logstash/Elasticsearch/Grafana 分析 OpenSMTPD 流量、用 Mesos + Spark + Kafka 在树莓派集群上可视化 IoT 数据。
- 插件栏本期缺失，取而代之的是 GrafanaCon 与 5.0 发布会的门票权益说明：30+ 讲者、两天餐饮、会后派对，以及 5.0 launch party 的入场资格。
- FOSDEM 上 Grafana 创造者 Torkel Odegaard 将讲「Grafana 技巧与 v5 新东西」，是 5.0 正式发布前唯一一次公开演示。

## 导读

这一期处在发布前的临界点上：4.6.3 仍是稳定版，但所有人都在等下周的 5.0，Torkel 的 FOSDEM 演讲成了事实上的「预发布演示」。内容侧最值得读的是「Dashboards as Code」——它提出的问题在 2018 年还很新：仪表盘是点击出来的 JSON，那它该不该进 Git？这篇文章给出的答案是「该」，而这条思路后来演变成了 Grafana 的 provisioning 与 as-code 生态。其余四篇分别展示了监控栈在电商、邮件服务器、树莓派集群这三类完全不同的负载下的形态。读完你还会知道 5.0 发布的时间点，以及为什么那场发布派对值得买票。

---

### 欢迎来到 TimeShift

这一周 Grafana 在 [GitHub 上突破了 20,000 stars](http://github.com/grafana/grafana)！非常感谢 Grafana 社区！

我们正在为下周计划发布的 Grafana 5.0 紧张工作，也很想听到你的反馈。

另外——接下来一周行程很满，有好几个我们要演讲的会议和 meetup，从 2 月 3–4 日在布鲁塞尔的 [FOSDEM](https://fosdem.org/2018/schedule/track/monitoring_and_cloud/) 开始，Grafana 创造者 Torkel Odegaard 会在那里展示 Grafana v5 的新东西。FOSDEM 之后，Carl Bergquist 和 Leonard Gram 会在 2 月 5–7 日斯德哥尔摩的 [Jfokus](http://www.jfokus.se/jfokus/register.jsp) 上聊监控与 devops。这一周收尾的是 2 月 7 日的 Stockholm Metrics and Monitoring，[Adrian Cole](https://twitter.com/adrianfcole) 会讲日志、指标与分布式追踪。该 meetup 目前已满员，但你仍然可以加入[候补名单](https://www.meetup.com/Stockholm-metrics-and-monitoring/events/246716166/)。

#### 最新稳定版本

```
        Grafana 4.6.3 已发布。

        查看完整发布说明以了解新特性与修复。

    立即下载 Grafana 4.6.3
```

#### 博客圈

[**仪表盘即代码**](https://www.weave.works/blog/grafana-dashboards-as-code/)：来自 Weaveworks 的 Jonathan Lange 带你一步步把仪表盘和配置纳入版本控制，让你能像对待其他代码或配置一样对待它们。他也会在即将举行的 [GrafanaCon EU](https://grafanacon.org) 上就此主题做演讲。

[**OpenShift 上的 Prometheus 告警**](https://blog.openshift.com/prometheus-alerts-on-openshift/)：[Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-32&plcmt=in-text) 现在是 OpenShift 技术栈中的原生产品。这份指南会帮你配置 OpenShift 的 Prometheus 发送邮件告警，并带你完成 Grafana 侧的设置，以可视化集群指标。

[**MakeMyTrip 的大规模电商网站监控**](https://medium.com/makemytrip-engineering/monitoring-large-scale-e-commerce-websites-at-makemytrip-part-1-ce50499b90ee)：看看各种规模的公司如何实现监控、以及他们为什么做出某些决定，总是很有意思。这个仍在更新的系列聚焦在线旅游公司 MakeMyTrip，深入他们监控栈的每一个方面。

[**用 Logstash 和 Grafana 监控 OpenSMTPD**](https://www.tumfatig.net/20180129/monitor-opensmtpd-using-logstash-grafana/)：了解如何用 Logstash/Elasticsearch/Grafana 洞察你的 OpenSMTPD 流量。正如开篇那句所说——日志有用，图表性感。

[**用 Mesos、Spark 和 Kafka 在树莓派集群上可视化 IoT 数据**](http://data.andyburgin.co.uk/post/170339232253/visualising-iot-data-on-a-pi-cluster-using-mesos)：我们看到越来越多的 IoT 爱好者用 Grafana 可视化实时传感器数据。跟着 Andy 一起，看他如何用 Spark、Mesos、Kafka 和 Scala 采集传感器指标并在 Grafana 中展示。

把这条思路画成链路，它其实是在「人写的东西」与「实例里的东西」之间插了一层可审查的中转：

![「仪表盘即代码」在工具链上的位置：仪表盘 JSON 与变量从 Git 出发，经 CI 校验与 diff 后推送到 Grafana 的 provisioning 接口，最终才变成人眼看到的面板；反向则可以从实例导出快照回仓库做回滚。](/images/posts/grafana/074-timeshiftgrafanabuzz-1w-issue-32/01-dashboards-as-code.svg)

> 💡 **译注**：为什么仪表盘值得进 Git？因为「点击出来的 JSON」有两个致命属性：一是**不可复现**——没人记得住当初那 40 个面板的查询是怎么改的；二是**不可审阅**——一个人悄悄改了告警阈值，没有 diff 也没有 review。把它纳入版本控制之后，仪表盘的变更就获得了和代码一样的待遇：可以 code review、可以回滚、可以把「新集群上线」变成一次 `apply`。代价也存在：Grafana 的 UI 编辑与文件内容之间会形成两个真相源，所以实践中通常要约定「生产环境只读，改动必须走 PR」，否则下一次有人在界面上顺手改一格，Git 里的版本就成了谎言。这条思路后来在 Grafana 里被固化成 provisioning 与 as-code 相关能力。

```
    GrafanaCon 与 Grafana v5.0 发布

        来阿姆斯特丹，参加 Grafana v5.0 的发布，并参与为期两天、围绕 Grafana
        与开源监控生态的演讲。可以看到来自 Google、Bloomberg、CERN、Tinder、
        eBay 等的分享！每张门票包含：

            30 位以上讲者，覆盖 Graphite、Prometheus、InfluxDB、Kubernetes、IoT 等
            两天会议的早餐、午餐与茶点
            会后派对，含晚餐与饮品
            会后派对之后的 Grafana 5 发布派对入场资格
            一辈子的朋友！

        立即购票
```

#### 即将举行的活动

在写代码的间隙，我们喜欢去各种会议和 meetup 上演讲、赞助和参会。我们也乐于把世界各地其他与 Grafana 相关的活动列出来。如果你正在组织这样的活动，告诉我们，我们会把它列在这里。

**FOSDEM**｜比利时布鲁塞尔，2018 年 2 月 3–4 日

Torkel Odegaard —— Grafana 技巧与诀窍，以及 v5 的新东西

FOSDEM 是免费活动，欢迎所有人参加，无需报名。

欢迎所有人！

**Jfokus**｜瑞典斯德哥尔摩，2018 年 2 月 5–7 日

Carl Bergquist —— 快速演讲：监控？不是运维的问题

我们为什么要监控自己的系统？为什么不能再依赖运维团队了？他们以前是能做到的。现在正在发生什么变化？演讲内容：为什么我们要监控系统；过去是怎么运作的；正在改变的是什么；为什么需要转移关注点；每个人都应该 on-call；韧性才是目标（让人对质量负责的最好方式，就是把质量交给他负责）。

Leonard Gram —— 演讲：DevOps 拆解

什么是 Site Reliability Engineer，这个角色和我老板想招的 DevOps 工程师有什么不同？我真的不想 on-call，我有得选吗？Docker 是我的代码该待的地方，还是我应该直接上 Serverless？以及，我为什么要关心这些？我会在梳理「DevOps 到底是什么」、以及服务器如何通过「云」被商品化的过程中，尝试回答其中一些问题。这是一场有观点的分享，来自一个已经 on-call 了六年的开发者，他想说服你也至少试一次。

加入候补名单

**Stockholm Metrics and Monitoring**｜瑞典斯德哥尔摩，2018 年 2 月 7 日

可观测性的三种方式 —— Logging、Metrics 与分布式追踪，讲者 Adrian Cole

来聊聊那些经常被混淆的遥测工具：Logging、Metrics 和分布式追踪。我们会展示如何用每一种工具捕获延迟，以及它们的工作方式有何不同。通过示例与讨论，我们会指出某些工具在特定边界场景下更具优势。讲完之后，我们会更清楚 Logging、Metrics 和分布式追踪各自以什么方式帮助我们理解应用。

立即报名

**InfluxDays NYC**｜美国纽约，2018 年 2 月 13 日

Jacob Lisi —— Kubernetes 长什么样？用 Grafana 做性能监控与可视化

监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标才是最该放进仪表盘并告警的？Jacob 会讨论如何用 Grafana Kubernetes 插件和 PromQL 最高效地监控与可视化你的 Kubernetes 集群。

立即报名

**OpenNMS —— 「Grafana」入门**｜网络研讨会，2018 年 2 月 21 日

IT 监控能在硬件损坏或性能瓶颈造成实际业务损失或中断之前就发现问题。强大的开源软件 OpenNMS 可以监控网络，包括所有接入设备，并记录各类数据供分析与规划使用。在 2018 年 2 月 21 日的下一场 OpenNMS 网络研讨会上，我们会介绍「Grafana」——一个基于 Web、可从多种数据源创建并展示仪表盘的工具，它可以和 OpenNMS 完美组合。

立即报名

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

> 那时是那样，现在是这样……发现了 collectd、influxdb 和 Grafana 的组合，现在正把我那几个树莓派的监控从 MRTG 迁到 Grafana。看起来利落、调起来容易，而且现在能 7×24 盯着车库/工作室的温度了！pic.twitter.com/HKs2x1UmIm
>
> —— Andy G7UHN (@G7UHN) 2018 年 2 月 1 日

天壤之别！欢迎加入 Grafana 社区。小心——做仪表盘是会上瘾的！

#### Grafana Labs 在招人！

我们热爱开源软件，也享受攻克复杂挑战、构建未来的过程。我们的代码从全球各个角落发出，并且乐于与社区协作。如果这些让你心动，那你运气不错——我们在招人！

查看我们的开放职位

#### 我们做得怎么样？

你怎么看？还有别的类型的内容希望在这里看到吗？可以在下方本文评论区留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_31&pg=timeshiftgrafanabuzz-1w-issue-32&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_31&pg=timeshiftgrafanabuzz-1w-issue-32&plcmt=in-text)。

---

## 总结

- **20,000 stars 与 5.0 一起构成一次叙事切换**：社区规模跨过某个量级之后，发布节奏也随之从「小版本修补」转向「大版本 + 大会 + 发布派对」，这一期正是切换点。
- **「Dashboards as Code」是本期唯一有长期价值的方法论**：它把仪表盘从「某人点出来的结果」变成「可审阅、可回滚的产物」，代价是必须约定单一真相源（Git），否则 UI 编辑会让版本失效。
- **OpenShift 的 Prometheus 是「原生产品」而非「陪跑组件」**：这意味着告警配置走平台自己的 CRD / 配置体系，而不是在 Grafana 里配阈——Grafana 在这种分工里只负责可视化。
- **五篇文章覆盖了五种截然不同的数据规模**：单台邮件服务器的日志、一家电商的指标、一个树莓派集群的 IoT 流；它们的共同点只有「最终都汇入时序或日志存储，由同一个面板层呈现」。
- **容易踩的坑**：把日志塞进 Elasticsearch 再用 Grafana 画（OpenSMTPD 那篇）时，注意日志字段是高基数文本，直接做聚合会拖垮查询；这正是后来 Loki 这类「只索引标签」的方案要解决的问题。
- 一句话：发布前一周，Grafana 用 20,000 stars 证明了自己有社区，用 5.0 证明了自己有下一步。
