# KubeCon + CloudNativeCon 北美 2024 同场活动深度解析：Data on Kubernetes Day

> 原文标题：Kubecon + CloudNativeCon North America 2024 co-located event deep dive: Data on Kubernetes Day
> 原文链接：https://www.cncf.io/blog/2024/09/20/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-data-on-kubernetes-day/
> 发布日期：2024-09-20

---

## 核心要点

- Data on Kubernetes Day 于 2024 年 11 月 12 日在美国犹他州盐湖城与 KubeCon + CloudNativeCon 北美 2024 同场举办，面向在 Kubernetes 上运行数据库、流处理、AI/ML、分析与 CI/CD 的团队。
- 该活动 2021 年由 Data on Kubernetes Community（DoKC）以虚拟形式发起，2023 年才成为 KubeCon 官方同场活动，往届内容在 DoK Events 播放列表可完整回看。
- 今年新增 DBaaS（数据库即服务）专题，并因 AI/ML 投稿量激增而加排了对应议题；组委称这是历届投稿者与入选讲者多样性最高的一次。
- 开场会发布 2024 年 Data on Kubernetes 调研的新数据，是判断 DoK 落地现状的一手材料。
- 刚接触有状态负载的读者有现成起点：去年的《Stateful Workloads in Kubernetes: A Deep Dive》视频、CNCF Storage TAG 的数据库模式白皮书、DoK SIG 的 Getting Started Guide。

## 导读

把数据库、消息流、AI/ML 训练任务搬到 Kubernetes 上，几年前还被视为异端，如今已是 Etsy、Grab、Dish Network、Chick-fil-A 等公司的标准做法。本文是 Data on Kubernetes Day 联合主席为该同场活动写的导览，回答了三个实际问题：谁适合来、今年有什么不一样、来之前该做什么功课。文末还给出了三个可直接上手的入门材料，以及加入 DoKC 社区的方式。如果你正在为「有状态负载该不该上 K8s」犹豫，这篇文章给的是别人的踩坑清单和可复用的参考路径。

---

*联合主席：Melissa Logan、Adam Durr*
*2024 年 11 月 12 日*
*美国犹他州盐湖城*

[Etsy](https://www.youtube.com/watch?v=WK0MPyzqIl8)、[Grab](https://www.youtube.com/watch?v=4ohRSvyaLPs&list=PLHgdNuGxrJt0cdLdjDQtJrIPK40zo-xt4&index=19)、[Dish Network](https://www.youtube.com/watch?v=sr1yHhckaQ0&list=PLHgdNuGxrJt0cdLdjDQtJrIPK40zo-xt4&index=21) 和 [Chick-fil-A](https://www.youtube.com/watch?v=iKASvyPwHmg) 等组织已经把 Kubernetes 作为标准平台，并公开分享了运行各类有状态负载的最佳实践。我们办 [Data on Kubernetes Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/data-on-kubernetes-day/) 的目标，就是把你在 DoK（Data on Kubernetes）之路上起步或进阶所需的资源集中送到你手上。

在 Kubernetes 上跑数据负载曾经是不可想象的，但过去几年这项技术成熟了很多，已经能安全承载数据库、流处理、AI/ML、分析以及 CI/CD 这类数据与有状态负载。Computer Weekly 的[这组六篇系列文章](https://www.computerweekly.com/feature/Kubernetes-at-10-Persistent-storage-matures-helped-by-operators)里有更详细的梳理。

Data on Kubernetes Day 最初是 2021 年由 Data on Kubernetes Community 主办的虚拟活动，时间上与欧洲和北美的 KubeCon 对齐；到 2023 年它才成为官方同场活动。往届全部内容都可以在 [DoK Events 播放列表](https://www.youtube.com/@DoKcommunity) 上观看。

**谁最适合参加？**

如果你在 Kubernetes 上管理数据库、AI/ML 应用、大数据或流式应用，这场活动能让你看到别人是怎么管有状态负载的、哪些坑要绕开。你会听到技术层面的最佳实践，也会听到一些有意思的想法，比如[把 Kubernetes 当作你的 DBA](https://colocatedeventsna2024.sched.com/event/1izrY/cl-lightning-talk-kubernetes-as-your-dba-karen-jex-crunchy-data)。我们还专门留了一场圆桌，讨论[金融服务业中 AI 相关的 Kubernetes 与 GPU 趋势](https://colocatedeventsna2024.sched.com/event/1izqy/panel-kubernetes-and-gpu-trends-for-ai-in-financial-services-olyvia-rakshit-avesha-prasad-dorbala-the-hartford-toshal-khawale-jp-morgan-chase-bijit-ghosh-deutsche-bank-manoj-agrawal-royal-bank-of-canada)，嘉宾阵容相当豪华，来自 The Hartford、JP Morgan Chase、Deutsche Bank 和 Royal Bank of Canada。

DoKC 社区成员还会在 KubeCon 第一天主持一场圆桌：[Kubernetes 上 DBaaS 的未来](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)。

**今年有什么新东西？**

今年我们加入了 DBaaS 相关内容，这是 Kubernetes 领域越来越热的话题。AI/ML 演讲我们一直都在排，但今年收到的 AI/ML 相关投稿明显变多，于是又多加了几场进议程。另外让我们非常高兴的是，来自女性和有色人种群体的投稿非常多。这是我们组织过的投稿人群与入选讲者最多样的一届。

**这一天会是什么样？**

[完整议程在这里](https://colocatedeventsna2024.sched.com/overview/type/Data+on+Kubernetes+Day)。开场我们会分享正在进行的 2024 年 Data on Kubernetes 调研的新数据。（[了解详情并参与调研](https://dok.community/blog/data-on-kubernetes-survey-contribute-to-the-collective-knowledge-of-our-community/)。）

[DoKC 大使](https://dok.community/ambassadors/)会现场驻场，欢迎随时来提问。

活动结束时我们会送出全新的 DoK T 恤，贴纸则是所有到场者都有。现在的这款 T 恤是在致敬我们最喜欢的 80 年代嘻哈组合之一 Run DMC（衣服上印着 "RUN DOK"）。延续这个音乐周边的主题，今年我们从说唱换到了摇滚。

**需要先做点功课吗？**

如果你才刚开始了解有状态负载，可以先看去年那场 [Stateful Workloads in Kubernetes: A Deep Dive](https://www.youtube.com/watch?v=688K9UlEbPk) 建立整体认知。DoKC 还与 CNCF Storage TAG 合作产出了 [Database Patterns – Data on Kubernetes Whitepaper（GitHub）](https://github.com/cncf/tag-storage/blob/master/data-on-kubernetes-whitepaper/data-on-kubernetes-whitepaper-databases.md)。这两份材料对新手来说是很好的起点。

DoK Special Interest Group 最近也启动了一个新项目：[Getting Started Guide](https://github.com/dokc/Get-Started/blob/main/data-on-kubernetes-get-started-guide.md)。它还在完善中，但已经包含一些很不错的入门资源。如果你想参与贡献，可以加入 DoK Slack 的 #dok-sig 频道。

**找到你的社区！**

[Data on Kubernetes Community](https://dok.community/) 是一个开放、包容的社区，任何人都可以加入。我们每月办线上 meetup、维护 Slack 频道和资源库，也组织 Data on Kubernetes Day 和线下聚会等活动。期待在 Slack 上见到你！

*本文由联合主席提交。*别忘了[注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) KubeCon + CloudNativeCon 北美 2024。

> 💡 **译注**：为什么这场活动值得单独关注？DoK 的难点从来不在「能不能跑起来」，而在**有状态**二字带来的运维约束：持久卷的拓扑感知、StatefulSet 的滚动顺序、备份恢复的 RPO/RTO、以及存储层与调度层的耦合。KubeCon 主会场的议题大多按技术栈切分（存储、运行时、网络），而 DoK Day 按**负载类型**切分，把数据库、流、AI/ML 各自的约束放在一起对比——这恰好是平台团队做技术选型时最需要的那张对照表。它从虚拟活动升格为官方同场活动，也说明 CNCF 认可了「有状态负载」已经是 K8s 的主流用法而非边缘实验。

---

## 总结

- **定位**：Data on Kubernetes Day 是 KubeCon 的同场活动，服务对象是在 Kubernetes 上跑数据库、流、AI/ML 的平台与数据团队，不是泛泛的入门科普。
- **时间线可查**：2021 年虚拟起步，2023 年转为官方同场活动，本届为 2024 年 11 月 12 日盐湖城；往届录像与本届议程都有公开链接，可先看录像再决定去不去。
- **今年的增量**：DBaaS 成为独立话题，AI/ML 投稿量上升；同时开场会放出 2024 年 DoK 调研数据，这是少有的、横向对比社区采纳度的公开数据源。
- **起步路径清晰**：视频《Stateful Workloads in Kubernetes》建立心智模型 → CNCF Storage TAG 的数据库模式白皮书看设计取舍 → DoK SIG 的 Getting Started Guide 上手实操。
- **一句话**：状态化负载在 K8s 上已经从「能不能」变成「怎么做才不出事」，这场活动的价值在于把别人已经踩过的坑提前摊开。
