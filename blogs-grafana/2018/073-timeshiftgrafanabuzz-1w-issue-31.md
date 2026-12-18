# timeShift(GrafanaBuzz, 1w) 第 31 期：Grafana v5 Beta 进入收尾、Prometheus 入门演示与用树莓派追踪一条问题 ADSL

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 31
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-31/
> 发布日期：2018-01-27

---

## 核心要点

- Grafana v5 Beta 已进入发布准备阶段，本期没有新的稳定版，仍指向 4.6.3——第 29、30、31 三期用的都是同一份稳定版说明。
- 三篇社区内容分别是：Alexander 在 Java User Group Hamburg 讲「如何开始用 Prometheus 做监控平台、它与其他监控概念的区别」（幻灯片已公开、视频待发）、用 Raspberry Pi B+ 加 Telegraf 长期追踪一条不稳定 ADSL 线路的同步指标、以及一段教你把 Elasticsearch 当 Grafana 数据源用的视频讲座。
- 本期是典型的「活动重于内容」一期：GrafanaCon EU 倒计时进入最后一个月，同期列出 7 场活动（Apache Geode 网络研讨会、柏林 Go 工作坊、FOSDEM、Jfokus 两场演讲、Stockholm Metrics and Monitoring、InfluxDays NYC、OpenNMS 网络研讨会），外加 GrafanaCon EU 的售票提醒。
- 一个实用观察：ADSL 那篇用的是 Telegraf + InfluxDB + Grafana 的组合，且硬件是 Raspberry Pi B+——说明在 2018 年，这套栈已经能跑在功耗几瓦的设备上做长期历史采集。
- 本周推文是有人在 Grafana 里画出了蝙蝠侠，官方调侃「也许该找 DC Comics 谈赞助」。

## 导读

这一期的信息密度低于前几期：没有新版本、没有插件更新，主体是三篇社区链接和一张密集的活动日历。但三篇链接恰好构成一条完整的教学路径——Prometheus 是什么（概念）、指标怎么采（Telegraf 跑在树莓派上）、数据怎么进 Grafana（Elasticsearch 作为数据源）。对于正在搭第一套监控的人来说，这个顺序比任何一期专题都实用。另外值得注意的是时间点：v5 Beta 已在收尾，意味着接下来几周 Grafana 的产品叙事会从「4.6 的修补」整体切换到「5.0 的新界面与新能力」。

---

### 欢迎来到 TimeShift

这一期 TimeShift 的活动内容特别多。我们一直在忙着准备 Grafana v5 Beta 的发布，同时敲定即将到来的 GrafanaCon 的各项细节。下面你会看到一场关于 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-31&plcmt=in-text) 监控的演示、一次对问题 ADSL 线路的追踪，以及如何在 Grafana 中把 Elasticsearch 用作数据源。请享用！

#### 最新稳定版本

```
        Grafana 4.6.3 已发布。

        查看完整发布说明以了解新特性与修复。

    立即下载 Grafana 4.6.3
```

#### 博客圈

[**演示：用 Prometheus 做监控**](https://speakerdeck.com/ahus1/monitoring-with-prometheus)：Alexander 最近在 Java User Group Hamburg 的 meetup 上做了分享，讲如何上手把 Prometheus 当作监控平台，以及它与其他监控概念的区别。等他的演讲视频可用，我们会分享出来。

[**用 Telegraf、InfluxDB、Grafana 再加一点体力活监控 ADSL 同步状态**](https://blog.seboss666.info/2016/07/monitoring-de-synchronisation-adsl-avec-telegraf-influxdb-grafana-et-un-peu-dhuile-de-coude/)：这篇文章讲的是如何用一台 Raspberry Pi B+、Telegraf 和 Grafana，为一条有问题的 ADSL 线路找到长期追踪连接数据的方法。

[**视频：用 Grafana 可视化 Elasticsearch 数据/指标**](https://www.youtube.com/watch?feature=player_embedded&v=NhmBfzxbbF4)：这段视频讲座先介绍 Elasticsearch，带你起一个 ES 实例、创建索引、写入文档，然后教你如何把它当作 Grafana 的数据源使用。

这三篇正好对应「指标从哪来 → 存在哪 → 怎么画」三段。ADSL 那篇的链路最完整，可以画成一条从 DSL 调制解调器到面板的直线：

![一条问题 ADSL 线路的完整链路：modem 提供同步速率与信噪比，树莓派上的 Telegraf 用 SNMP 采集，InfluxDB 做长期存储与降采样，Grafana 按需查询区间。](/images/posts/grafana/073-timeshiftgrafanabuzz-1w-issue-31/01-adsl-pipeline.svg)

> 💡 **译注**：为什么这类「长期追踪一条线路」的需求非要用 Telegraf + InfluxDB 而不是直接看路由器的 Web 界面？因为路由器界面只给**当前值**，而 ADSL 的典型故障模式是「每隔几小时断一次、每次重连后速率掉一点」——这种缓慢劣化只能通过几个月的曲线看出来，单次快照永远看不出来。Telegraf 的价值在于它把 SNMP 之类五花八门的采集方式统一成一种输出格式，而 InfluxDB 的价值在于按时间组织的存储 + 自动降采样（retention policy / continuous query），让几个月的数据仍然查得动。这也解释了为什么这套组合在 IoT 与家用监控场景里长期占主流：它足够便宜，能跑在功耗几瓦的板子上。

#### 即将举行的活动

在写代码的间隙，我们喜欢去各种会议和 meetup 上演讲、赞助和参会。我们也乐于把世界各地其他与 Grafana 相关的活动列出来。如果你正在组织这样的活动，告诉我们，我们会把它列在这里。

**用 Grafana 可视化并分析 Apache Geode 的实时与历史指标**｜网络研讨会，2018 年 2 月 1 日

想把 Apache Geode（Pivotal GemFire）的实时指标与历史统计数据分析放进同一块仪表盘看吗？这场网络研讨会里，我们会演示如何用 Grafana 搭建一块仪表盘，为解读实时指标提供恰当的上下文——Grafana 是一个用于分析与监控的开放平台。

立即报名

**Women Who Go Berlin：Go 工作坊 —— 用 Prometheus 和 Grafana 做监控与排障**｜德国柏林，2018 年 1 月 31 日

这个工作坊要讲的是让应用达到生产可用状态时最重要的主题之一：监控。我们会用你大概已经听过很多次的工具——Prometheus 和 Grafana，并用学到的东西去排查一个 bug 特别多的 Go 应用。

立即报名

**FOSDEM**｜比利时布鲁塞尔，2018 年 2 月 3–4 日

FOSDEM 是一个免费的开发者会议，成千上万名自由及开源软件的开发者聚在一起分享想法与技术。无需报名，欢迎所有人参加。

**Jfokus**｜瑞典斯德哥尔摩，2018 年 2 月 5–7 日

Carl Bergquist —— 快速演讲：监控？不是运维的问题

我们为什么要监控自己的系统？为什么不能再依赖运维团队了？他们以前是能做到的。现在正在发生什么变化？演讲内容：为什么我们要监控系统；过去是怎么运作的；正在改变的是什么；为什么需要转移关注点；每个人都应该 on-call；韧性才是目标（让人对质量负责的最好方式，就是把质量交给他负责）。

立即报名

Leonard Gram —— 演讲：DevOps 拆解

什么是 Site Reliability Engineer，这个角色和我老板想招的 DevOps 工程师有什么不同？我真的不想 on-call，我有得选吗？Docker 是我的代码该待的地方，还是我应该直接上 Serverless？以及，我为什么要关心这些？我会在梳理「DevOps 到底是什么」、以及服务器如何通过「云」被商品化的过程中，尝试回答其中一些问题。这是一场有观点的分享，来自一个已经 on-call 了六年的开发者，他想说服你也至少试一次。

立即报名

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

#### 我们要去阿姆斯特丹！

来阿姆斯特丹市中心的 Compagnietheater，参加为期两天、围绕 Grafana 与开源监控生态的演讲。可以看到来自 Google、Bloomberg、CERN、Tinder、eBay 等的分享！趁售罄前拿下门票。

立即购票

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

> Sabes que necesitas el fin de semana cuando aparece BATMAN en tu @grafana pic.twitter.com/uxZdTMDTKE
>
> —— Bad_CRC (@badcrc) 2018 年 1 月 26 日

蝙蝠侠似乎经常出现在 graph panel 里——也许我们该试着找 DC Comics 要点赞助。

#### Grafana Labs 在招人！

我们热爱开源软件，也享受攻克复杂挑战、构建未来的过程。我们的代码从全球各个角落发出，并且乐于与社区协作。如果这些让你心动，那你运气不错——我们在招人！

查看我们的开放职位

#### 我们做得怎么样？

你怎么看？还有别的类型的内容希望在这里看到吗？可以在下方本文评论区留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_31&pg=timeshiftgrafanabuzz-1w-issue-31&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_31&pg=timeshiftgrafanabuzz-1w-issue-31&plcmt=in-text)。

---

## 总结

- **这一期的隐藏主线是 v5 Beta**：第 29–31 期连续三期都把 4.6.3 标为最新稳定版，而 v5 Beta 已在收尾，说明 4.6 之后没有计划中的 4.7，产品线直接跳到 5.0；对使用者而言，这意味着接下来几周值得预留一次升级窗口。
- **三篇内容构成一条学习路径**：Prometheus 的概念入门 → Telegraf 在边缘设备上的采集 → Elasticsearch 作为数据源的可视化。三篇用的技术栈互不相同，但都在回答「数据怎么进 Grafana」。
- **长期历史采集的关键是降采样，不是存得多**：ADSL 那篇能看出「几个月缓慢劣化」，靠的是 InfluxDB 的保留策略与连续查询把高精度原始点压成低精度长期点；只堆磁盘不做降采样，查询会随时间线性变慢。
- **Prometheus 与传统监控的概念差异值得单独理解**：拉取模型、多维标签、无事件式告警（由表达式与 `for` 时长定义），这三点是 Spring Boot / Java 用户从 JMX、Nagios 迁移过来时最容易卡住的地方。
- **活动密度本身就是信号**：2018 年初 Grafana 相关的线下活动已经遍布柏林、布鲁塞尔、斯德哥尔摩、纽约、阿姆斯特丹，说明社区规模已足以支撑一个独立大会的巡回。
- 一句话：没有新版本的一周，但「怎么把陌生数据接进来」这个问题，被三篇文章从三个方向各答了一次。
