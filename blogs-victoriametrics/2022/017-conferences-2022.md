# 在 KubeCon NA、OSMC 与 OSA Con 2022 与 VictoriaMetrics 团队见面

> 原文标题：Meet the VictoriaMetrics team at KubeCon NA, OSMC & OSA Con 2022
> 原文链接：https://victoriametrics.com/blog/conferences-2022/
> 发布日期：2022-10-23

---


## 核心要点

- 本次演讲将介绍我们如何以及为何从零构建一个新的开源时间序列数据库，为了满足新的期望、用 VictoriaMetrics 处理每秒 1 亿条指标，我们做了哪些架构决策、必须接受哪些取舍
- 如果你查看我们的 Offers，会找到在 AWS 上使用 VictoriaMetrics Cloud 的 200 美元入门包链接！
- Cloud Native Computing Foundation 的旗舰大会将于 2022 年 10 月 24 日至 28 日在密歇根州底特律汇聚来自领先开源与云原生社区的采用者与技术专家
- 演讲时间为 11 月 15 日 10:30 CET
- 在此分享细节，希望能与你们中的一些人在线下见面、交流——线上也可以！

## 导读

本次演讲将介绍我们如何以及为何从零构建一个新的开源时间序列数据库，为了满足新的期望、用 VictoriaMetrics 处理每秒 1 亿条指标，我们做了哪些架构决策、必须接受哪些取舍；如果你查看我们的 Offers，会找到在 AWS 上使用 VictoriaMetrics Cloud 的 200 美元入门包链接！；Cloud Native Computing Foundation 的旗舰大会将于 2022 年 10 月 24 日至 28 日在密歇根州底特律汇聚来自领先开源与云原生社区的采用者与技术专家。全文分 3 个小节展开。

---

# 在 KubeCon NA、OSMC 与 OSA Con 2022 与 VictoriaMetrics 团队见面

我们将以参加三场大型会议来结束这一年，在此分享细节，希望能与你们中的一些人在线下见面、交流——线上也可以！

到年底之前我们会参加以下会议：

- [KubeCon 2022](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)，10 月 24 日至 28 日
  - 我们已经在底特律现场，同时也在[线上 KubeCon](https://kubecon-cloudnativecon-na.com/login/) 展位，如果你参加，我们期待与你见面
- [OSMC](https://osmc.de)——The Open Source Monitoring Conference，11 月 14 日至 16 日
- [OSA Con 2022](https://events.zoom.us/ev/AnOw0Lh3tcaRFG5d-A434hLZU6uq6vss4nOhTNYUVeaSALooyD-G~AggLXsr32QYFjq8BlYLZ5I06Dg)——The Open Source Analytics Conference，11 月 15 日（线上）

继续阅读，了解我们参加每场会议的细节、在哪里能找到我们、演讲内容、团队哪位成员会到场、如何注册等等。

下图示意这三场会议的时间与形式：

```
   10 月                11 月
   ┌──────────────┐     ┌──────────────────────────────────────┐
   │ 24-28        │     │ 14-16          15                    │
   │ KubeCon NA   │     │ OSMC           OSA Con                │
   │ Detroit      │     │ Nuremberg      virtual                │
   │ 展位 S124    │     │ Alex 演讲      Roman 演讲             │
   │ 现场 + 线上  │     │ 10:30 CET      16:00 CET              │
   └──────────────┘     └──────────────────────────────────────┘
        │                     │                  │
        └─────────────────────┴──────────────────┘
                              ▼
                  与 VictoriaMetrics 团队面对面交流
```

## *KubeCon 2022*

底特律，10 月 24 日至 28 日

展位 S124

[Cloud Native Computing Foundation](http://cncf.io/) 的旗舰大会将于 2022 年 10 月 24 日至 28 日在密歇根州底特律汇聚来自领先开源与云原生社区的采用者与技术专家。

我们会在展区 S124 展位，找那个宇航员标志，我们会分享 VictoriaMetrics 巧克力，以及我们在开源监控与时间序列数据库各方面的心得。

[](https://victoriametrics.com/blog/conferences-2022/image2.webp)

注册参会：<https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/>

我们也会在虚拟 KubeCon 展位（见下图）在线，期待在那里与参会者线上交流。

如果你查看我们的 Offers，会找到在 AWS 上使用 VictoriaMetrics Cloud 的 200 美元入门包链接！

[](https://victoriametrics.com/blog/conferences-2022/image3.webp)

底特律见，或者线上见！

## *OSMC - The Open Source Monitoring Conference*

纽伦堡，11 月 14 日至 16 日

VictoriaMetrics 创始人 Aliaksandr Valialkin 将在今年的 OSMC 上演讲，我们非常高兴收到邀请让 Alex 做分享。

*VictoriaMetrics: scaling to 100 million metrics per second（[视频](https://www.youtube.com/watch?v=xfed9_Q0_qU)、[幻灯片](https://www.slideshare.net/NETWAYS/osmc-2022-victoriametrics-scaling-to-100-million-metrics-per-second-by-aliaksandr-valialkin)）（英文）*

可观测性趋势的成长与 Kubernetes 的普及，对监控系统提出了更高要求。时间序列数据量呈指数增长，而旧方案已经跟不上节奏。本次演讲将介绍我们如何以及为何从零构建一个新的开源时间序列数据库，为了满足新的期望、用 VictoriaMetrics 处理每秒 1 亿条指标，我们做了哪些架构决策、必须接受哪些取舍。本演讲适合熟悉可观测性与现代监控系统的软件工程师与 DevOps，也适合对构建可扩展高性能时间序列数据库感兴趣的听众。

演讲时间为 11 月 15 日 10:30 CET。

[](https://victoriametrics.com/blog/conferences-2022/image4.webp)

## *OSA Con 2022 - The Open Source Monitoring Conference*

我们很高兴今年再次参加 OSA Con，既是演讲者也是赞助商！

VictoriaMetrics 联合创始人 Roman Khavronenko 将在欧洲中部时间 16:00 就以下主题演讲：

*[Specifics of data analysis in Time Series Databases](https://events.zoom.us/ev/AnOw0Lh3tcaRFG5d-A434hLZU6uq6vss4nOhTNYUVeaSALooyD-G~AggLXsr32QYFjq8BlYLZ5I06Dg)*

时间序列数据很特殊——不仅是它的本质，还有我们存储它与与它交互的方式。本次演讲将覆盖在经典关系型数据库中存储时间序列数据，与在 VictoriaMetrics、Prometheus 这类新一代时间序列数据库中存储之间的差异。

> 💡 **译注**：这里说的特殊之处在于「写入是追加、查询是范围扫描」，而不是「按主键随机读写」。关系型数据库的 B-tree 索引针对点查优化，一旦面对「按 series + 时间区间取出几百万个 sample 并做聚合」就会严重失配；TSDB 因此改用 LSM/类 LSM 的列式存储、按 series 建立倒排索引、并对时间戳做 delta 编码。理解这个错配，是理解 VictoriaMetrics 为何自研存储引擎的前提。

[](https://victoriametrics.com/blog/conferences-2022/image5.webp)

期待在路上、以及在这三场会议的线上与你相见！

---

## 总结

**关键结论**

- 本次演讲将介绍我们如何以及为何从零构建一个新的开源时间序列数据库，为了满足新的期望、用 VictoriaMetrics 处理每秒 1 亿条指标，我们做了哪些架构决策、必须接受哪些取舍
- 如果你查看我们的 Offers，会找到在 AWS 上使用 VictoriaMetrics Cloud 的 200 美元入门包链接！
- Cloud Native Computing Foundation 的旗舰大会将于 2022 年 10 月 24 日至 28 日在密歇根州底特律汇聚来自领先开源与云原生社区的采用者与技术专家

**行文脉络**

- *KubeCon 2022*
- *OSMC - The Open Source Monitoring Conference*
- *OSA Con 2022 - The Open Source Monitoring Conference*

*（本段由正文结构与核心要点自动整理。）*
