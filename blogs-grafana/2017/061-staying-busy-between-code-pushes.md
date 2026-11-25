# 代码推送之间的空档，Grafana Labs 在忙什么

> 原文标题：Staying Busy Between Code Pushes
> 原文链接：https://grafana.com/blog/staying-busy-between-code-pushes/
> 发布日期：2017-11-17

---

## 核心要点

- **发布节奏只是基线**：写代码、发版本、修 bug、盯 support 是任何软件活下去的前提，但开源项目的节奏更快，光靠这条线不够。
- **2017 年下半年 Grafana Labs 跑了 7 场活动**：Øredev、InfluxDays、PromCon、CNCF Meetup、Percona Live、Big Monitoring Meetup，外加一场与 Weaveworks 的 webinar。
- **每场活动都留下了可回收的材料**：Øredev 的演讲视频、InfluxDays 与 Percona Live 的幻灯片、webinar 的演示文稿全部公开，讲过的内容不会随会场散场而消失。
- **演讲主题集中在两件事**：Grafana 5.0 的预告（尤其是原生 MySQL 支持），以及「监控该从哪儿开始」这套方法论。
- **2017 年 12 月到 2018 年 3 月的日程已经排满**：KubeCon（奥斯汀）、一场性能监控 webinar、FOSDEM（布鲁塞尔）、GrafanaCon EU（阿姆斯特丹）。
- **「post-geographic」的组织形态是这些活动能跑起来的前提**：团队分布在全球，谁离会场近谁去讲，而不是所有人从一个总部出发。

## 导读

这篇不是产品公告，而是 Grafana Labs 对自己「代码之外在干什么」的一次盘点：2017 年下半年，团队在全球跑了七场活动，从瑞典马尔默的 Øredev 到爱尔兰都柏林的 Percona Live，从慕尼黑的 PromCon 到圣彼得堡的 Big Monitoring Meetup。结论也很清楚——对一个分布式团队来说，会议不是市场部的差事，而是把「怎么用 Grafana」讲清楚、再从 Q&A 里把需求收回来的一条固定通路；官方还刻意把每场演讲的视频或幻灯片都公开，让没到场的人也能拿到同样的信息。读完你能看到 2018 年 3 月 GrafanaCon EU 之前整个社区日程的形状，也能理解为什么那个年代的 Grafana 更新节奏和社区活动是绑在一起推的。

---

## 代码推送之间的空档

对任何软件来说，保持稳定的发布节奏——推版本、加新特性、修 bug、及时处理 support 请求——都是它能否繁荣的关键；对开源软件尤其如此，因为它的节奏更快。人很容易一头扎进代码里，忘了世界上每个角落都在不停发生各种活动：我们可以在那里学习、分享知识、遇见志同道合的人，一起把软件做得更好。想参加的活动太多了，但时间（和预算）根本装不下。下面就是我们最近在代码推送之间忙的事。

下图把这些活动按时间铺开，可以看出它们并不是零散的出差，而是一条从 2017 年 8 月一直连到 2018 年 3 月 GrafanaCon EU 的连续线。

{{< figure src="/images/posts/grafana/061-staying-busy-between-code-pushes/01-events-timeline.svg" caption="2017 年 8 月至 2018 年 3 月的活动时间轴：已结束的六场集中在 Grafana 5.0 与新数据源的预告上，接下来的四场则把重心转向 cloud native 与 GrafanaCon EU。" >}}

> 💡 **译注**：为什么一家做开源监控的公司要把「跑会」当成一项正式工作来汇报？因为开源项目的增长路径和商业软件不一样——它没有销售去客户现场，用户是靠文档、博客、会议演讲和社区问答自己摸进来的。一场 40 分钟的演讲，实际承担的是「产品文档 + 用户教育 + 需求收集」三件事：讲之前要被迫把功能想清楚，讲的时候能直接看到哪一页听众在拍照、哪一页在低头，讲完的 Q&A 又会把「你们这个面板为什么不支持 X」变成 issue。这也解释了为什么文章末尾要把每场的视频和幻灯片链接都列出来——线下的价值只有被记录下来，才能摊到没到场的人身上。

## 最近的活动

**[Øredev 大会 | 瑞典马尔默](https://vimeo.com/241968477)**：Øredev 是斯堪的纳维亚最大的开发者会议之一，Grafana Labs 抓住机会参与其中。11 月初，Grafana Labs 首席开发者 Carl Bergquist 做了一场很棒的演讲「Monitoring for Everyone」，讲了监控的概念、为什么每个人都该关心它、监控系统的不同方式、如何把监控延伸到容器与微服务，以及最后该监控什么、对什么告警。演讲视频见下方。

**[InfluxDays | 加州旧金山](http://influxdays.com)**：我们的平台服务总监 Dan Cech 于 11 月 14 日在旧金山 InfluxDays 演讲，Grafana Labs 是这场活动的赞助方。InfluxDB 是 Grafana 上很受欢迎的数据源，所以我们想接触 InfluxDB 社区，告诉他们如何从数据里榨出最多价值。Dan 讲了如何搭建 dashboard、如何为你的数据挑选最合适的面板、如何在 Grafana 里配置告警，还剧透了一些即将到来的 Grafana 5.0。他的演讲视频稍后发布，但[演示文稿](https://docs.google.com/presentation/d/1EjMdTXEz9LLymizJOI0xmHLPzZpwqqnX05zEzWGxrOo/edit?usp=sharing)已经可以看了。

**[PromCon | 德国慕尼黑](http://promcon.io)**：PromCon 是这一年里**最**聚焦 Prometheus 的活动。8 月，Carl Bergquist 有机会在 PromCon 演讲，深入讲了 Grafana 与 Prometheus。PromCon 的很多参会者早就熟悉 Grafana——它本来就是 Prometheus 的默认 dashboard 工具——但 Carl 还是分享了一大堆技巧与优化，也讲了一些重大改动以及我们当时正在做的事。

**[CNCF Meetup | 纽约州纽约市](https://www.eventbrite.com/e/cloud-native-in-the-datacenter-why-how-and-who-tickets-38444092315#)**：Grafana 联合创始人兼 CEO Raj Dutt 与 Packet、Cloud Native Computing Foundation 的人一起参加了一场圆桌讨论。讨论聚焦在私有或非「公有云」数据中心（裸金属、托管机房、私有云、特殊硬件或网络环境、以合规与安全为目标的部署）里跑 cloud native 的成功案例、失败教训、动机以及真刀真枪的挑战。

**[Percona Live | 爱尔兰都柏林](https://www.percona.com/live/e17/)**：Daniel Lee 今年秋天飞往爱尔兰都柏林，在数据库会议 Percona Live 上演讲。他在那里展示了新的原生 MySQL 支持，以及 Grafana 5.0 的一批即将到来的特性。他的[演示文稿](https://docs.google.com/presentation/d/1M8phmvC402p67MUr9uiTsMOTDMPmn9UiCVr4F4Z1_kE/edit?usp=sharing)可以下载。

**[Big Monitoring Meetup | 俄罗斯联邦圣彼得堡](https://www.eventbrite.com/e/big-monitoring-meetup-tickets-35685900489#)**：我们常驻俄罗斯的开发者 Alexander Zobnin 是我们广受欢迎的 Zabbix 插件的主要维护者。他参加了 Big Monitoring Meetup，聊监控、Grafana dashboard，以及指标的民主化。

**[Why observability matters - now and in the future | Webinar](https://docs.google.com/presentation/d/1_PNMPHH5H6qHLaD-8UDn6fB41R6IJtdFBtB9Vj1voZo/edit?usp=sharing)**：我们自己的 Carl Bergquist 与 Weaveworks 产品总监 Neil Gehani 一起，聊了同时开始监控应用与基础设施的最佳实践：开始采集真正重要的指标，以有用的方式聚合与可视化它们，从而识别瓶颈、主动预防故障。[查看 Carl 的演示文稿](https://docs.google.com/presentation/d/1_PNMPHH5H6qHLaD-8UDn6fB41R6IJtdFBtB9Vj1voZo/edit?usp=sharing)。

## 即将到来的活动

我们会保持这个势头，接下来还有一系列活动，希望你能加入我们。

**KubeCon | 德州奥斯汀 - 2017 年 12 月 6–8 日**：我们赞助 KubeCon 2017！这是云原生计算从业者必须参加的会议。KubeCon + CloudNativeCon 汇集了以下领域的领先贡献者：

- Cloud native 应用与计算
- 容器
- 微服务
- 中心化编排处理
- 以及更多

**购票**

**How to Use Open Source Projects for Performance Monitoring | Webinar**

11 月 29 日东部时间下午 1 点：来看看如何用流行的开源项目，更快、更容易、可扩展地对你的基础设施、应用与云做性能监控。在这场 webinar 里，Grafana Labs 的 Daniel Lee 与 InfluxData 的 Chris Churilo 会一步步带你走：从下载与配置，到采集指标、搭建 dashboard 与告警。

**立即报名**

**FOSDEM | 比利时布鲁塞尔 - 2018 年 2 月 3–4 日**：FOSDEM 是一场免费的开发者大会，成千上万的开源软件开发者聚在一起分享想法与技术。Carl Bergquist 负责 Cloud and Monitoring Devroom，CFP 现在已经开放。无需注册，欢迎所有人。如果你有兴趣在 FOSDEM 演讲，现在就提交你的演讲！

## GrafanaCon EU

最后但同样重要：下一届 GrafanaCon 已经近在眼前。GrafanaCon EU（2018 年 3 月 1–2 日，荷兰阿姆斯特丹）是一场为期两天的大会，演讲围绕 Grafana 与它周边的生态展开。除了 Grafana 最新的特性与功能，你还将看到并听到来自监控社区的声音——Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等等。前往 [grafanacon.org](http://grafanacon.org) 查看已经确认的讲者。我们有来自 Automattic、Bloomberg、CERN、Fastly、Tinder 等公司的讲者！

## 结语

Grafana Labs 的团队分布在全球各地。「post-geographic」的公司结构让我们有机会参与到世界任何地方举办的活动里。随着团队继续成长，我们希望能参加更多活动，也希望你能抽出时间加入我们。

下图是这种组织形态的另一面：代码推送只是四个工作面中的一层，其余三层都在把用户、贡献者与生态伙伴拉进同一个循环。

{{< figure src="/images/posts/grafana/061-staying-busy-between-code-pushes/02-team-surfaces.svg" caption="分布式团队的四个工作面：发布节奏保证产品在动，会议负责知识输出，反馈把问题带回需求池，GrafanaCon 则把整个生态放在同一个会场里。" >}}

> 💡 **译注**：「post-geographic」这个词在这篇里不是修辞。文章提到的活动分布在瑞典、美国西海岸与东海岸、德国、爱尔兰、俄罗斯，而讲者分别常驻这些地方——公司没有把「谁能出差」当成筛选条件，而是让离会场最近的人去讲。这种结构的好处是差旅成本和学习成本都低：讲者讲的是自己那一块的代码，不需要总部派人飞过去背稿。代价也很实在：活动之间缺少统一的排期，内容容易重复，所以才会出现「一场演讲的视频和幻灯片都必须公开」这种约定——它是对分布式的一种补偿，把一次性的线下分享变成可复用的资产。

## 总结

- **这篇文章回答的是「开源项目除了写代码还该做什么」**：答案是持续地讲——讲概念、讲用法、讲踩过的坑，并且把讲出来的材料公开，让信息不被会场容量限制。
- **2017 年下半年的演讲主线是 Grafana 5.0**：MySQL 原生支持在 Percona Live 首次亮相，InfluxDays 上又剧透了 5.0 的其他特性，说明 5.0 的信息是分批、分场合释放的，而不是一次发布会讲完。
- **活动主题的选择跟着用户走，不跟着产品走**：PromCon 讲 Prometheus 优化、InfluxDays 讲 InfluxDB 用法、Big Monitoring Meetup 讲 Zabbix 插件与「指标民主化」——每一场都对准了当地那批人手里正在用的东西。
- **日程的重心在 2017 年底转向 cloud native**：KubeCon 赞助、FOSDEM 的 Cloud and Monitoring Devroom、GrafanaCon EU 讲者里的 Kubernetes 相关议题，都指向同一个判断——容器化之后，监控的边界要重画。
- 一句话：对一个分布式团队来说，会议不是市场开销，而是产品文档、用户教育和需求收集三件事叠在一起的固定通路。
