# ClickHouse 利马索尔 meetup：2019 年 5 月 7 日

> 原文标题：ClickHouse Meetup in Limassol on May 7, 2019
> 原文链接：https://clickhouse.com/blog/click-house-meetup-in-limassol-on-may-7-2019
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- 2019 年 5 月 7 日，首场**露天** ClickHouse meetup 在塞浦路斯第二大城市利马索尔举办，场地是 Exness Group 提供的楼顶，到场人数超过 100 人。
- 全场五场演讲覆盖查询优化实战、Exness 的日志与指标分析平台演进、新版本特性、Kubernetes 集成，以及把其他开源日志工具接进 ClickHouse。
- 活动由社区成员 [Kirill Shvakov](https://github.com/kshvakov) 促成——他同时是 native 协议 ClickHouse Go Driver 的作者。
- 完整录像在 [YouTube](https://www.youtube.com/watch?v=_rpU-TvSfZ8)，各场幻灯片也能从原文链接逐一下载。
- 活动从傍晚开到接近午夜，天气转冷后只有「最抗冻」的一批人留到最后。

## 导读

这是一条活动纪实：首场露天 ClickHouse meetup 在塞浦路斯利马索尔的楼顶办了起来，一百多人到场，五场演讲从查询优化一直排到 Kubernetes 部署。它回答的问题是「2019 年 ClickHouse 社区在欧洲的活动长什么样、大家在关心什么」——答案是：日志/指标分析平台怎么落地、怎么在 Kubernetes 上跑、以及新版本还能带来什么。读完你能拿到五场演讲各自的主题、主讲人与幻灯片入口，以及一条通往完整录像的链接。原文以现场照片为主，文字只是串场说明，本文按此如实翻译。

---

首场露天 ClickHouse meetup 在塞浦路斯第二大城市利马索尔的市中心举办，场地由 Exness Group 友情提供的楼顶。风景很惊艳，但演讲者们的表现同样出彩，成功把观众的注意力从风景上抢了回来。超过一百人参加了这场活动，这再一次印证了全球范围内对 ClickHouse 的高度兴趣。活动内容也提供[录像](https://www.youtube.com/watch?v=_rpU-TvSfZ8)。

![2019-meetup-limassol-1.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_1_6c60ff7ba1.jpeg)

[Kirill Shvakov](https://github.com/kshvakov) 在促成这次活动中起了关键作用：他联系上了塞浦路斯的 ClickHouse 社区、找到了很棒的场地，也找来了其他演讲者。世界上大多数 ClickHouse meetup 都是靠像 Kirill 这样活跃的社区成员办起来的。如果你也想在自己所在的地区帮我们组织一场 ClickHouse meetup，请通过[这个表单](https://clickhouse.com/#meet)或任何你觉得方便的方式联系 ClickHouse 团队。

![2019-meetup-limassol-2.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_2_9ca6bd94a2.jpeg)

Kirill 以他那套跑在 native 协议之上的顶级 [ClickHouse Go Driver](https://github.com/clickhouse/clickhouse-go) 闻名，不过他这次的开场演讲讲的是自己在 Integros 和 Wisebits 优化 ClickHouse 查询、解决真实业务任务的经验。[幻灯片](https://presentations.clickhouse.com/meetup22/strategies.pdf)。[完整查询清单](https://github.com/kshvakov/ClickHouse-Meetup-Exness)。

活动在傍晚开始……

![2019-meetup-limassol-3.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_3_768c2f7ae2.jpeg)

……但大自然只花了大约一个小时就切到了夜间模式。这让投影出来的幻灯片反而更好读了。

![2019-meetup-limassol-4.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_4_2f5cc0b053.jpeg)

Sergey Tomilov 与他在 Exness 平台团队的同事分享了他们日志与指标分析系统的演进过程，以及最终为什么选择依赖 ClickHouse 做长期存储（[幻灯片](https://presentations.clickhouse.com/meetup22/exness.pdf)）：

![2019-meetup-limassol-5-scaled.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_5_scaled_1728833666.jpeg)

ClickHouse 团队的 Alexey Milovidov 演示了最近几个 ClickHouse 版本中的特性，并介绍了即将到来的东西（[幻灯片](https://presentations.clickhouse.com/meetup22/new_features/)）：

![2019-meetup-limassol-6.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_6_12d41f8161.jpeg)

Altinity 的 CTO Alexander Zaitsev 概述了如何把 ClickHouse 集成进运行在 Kubernetes 上的环境（[幻灯片](https://presentations.clickhouse.com/meetup22/kubernetes.pdf)）：

![2019-meetup-limassol-7.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_7_2e29eb2b67.jpeg)

Aloha Browser 的后端工程师 Vladimir Goncharov 为这场利马索尔 ClickHouse meetup 收尾，他演示了几个可以把其他开源日志处理工具与 ClickHouse 集成起来的项目（[幻灯片](https://presentations.clickhouse.com/meetup22/aloha.pdf)）：

![2019-meetup-limassol-8.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_8_49417ca0a8.jpeg)

遗憾的是午夜将近，而且现场开始明显变冷，只有最抗冻的 ClickHouse 粉丝坚持到了整场活动结束。

![2019-meetup-limassol-9.jpeg](https://clickhouse.com/uploads/2019_meetup_limassol_9_306d67b8ce.jpeg)

更多现场照片可见 [Exness 写的简短活动后记](https://www.facebook.com/events/386638262181785/permalink/402167077295570/)。

> 💡 **译注**：为什么社区 meetup 的「演讲清单」比正文描述更有价值？因为这类早期活动的议题恰好勾勒出 ClickHouse 当时的能力边界与社区关注点。2019 年前后，日志与指标分析是 ClickHouse 最主要的落地场景（Exness 那场讲的就是从自研系统迁到 ClickHouse 做长期存储），Kubernetes 集成还在靠 Altinity 的 operator 摸索，而「把其他开源日志工具接进来」说明写入侧生态尚未成型——今天 ClickPipes 之类的托管接入还不存在。把这几条线索串起来看，就能理解 ClickHouse 后来为什么把重心放在入库链路与云服务上：瓶颈一直在「数据怎么高效进来」，而不在「查询有多快」。

---

## 总结

- 2019 年 5 月 7 日的利马索尔 meetup 是首场露天 ClickHouse meetup，场地由 Exness Group 提供，到场超过 100 人。
- 五场演讲分别是：Kirill Shvakov 的查询优化实战、Exness 平台团队的日志/指标分析演进、Alexey Milovidov 的新版本特性与路线图、Alexander Zaitsev 的 Kubernetes 集成、Vladimir Goncharov 的开源日志工具集成。
- 一手材料的入口都在原文里：完整录像在 YouTube，五份幻灯片分别有独立链接，Kirill 的查询清单单独放在 GitHub。
- 这场活动本身是社区自发组织的典型样本——世界各地的 ClickHouse meetup 多数靠活跃社区成员推动，官方提供的是表单与支持。
- 页头发布日期 2022-07-12 是博客归档时间戳，真实活动时间是 2019 年 5 月 7 日。
