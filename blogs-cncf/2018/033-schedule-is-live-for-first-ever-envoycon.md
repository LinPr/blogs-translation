# 首届 EnvoyCon 日程正式公布

> 原文标题：Schedule is LIVE for First-Ever EnvoyCon
> 原文链接：https://www.cncf.io/blog/2018/10/01/schedule-is-live-for-first-ever-envoycon/
> 发布日期：2018-10-01
> 原文作者：Kristen Evans

---

## 核心要点

- 首届 EnvoyCon 于 2018 年 12 月 10 日在西雅图举办，作为 KubeCon + CloudNativeCon 北美站的 Community Events Day 同场活动，日程已发布在 envoyconna18.sched.com。
- 议程形式只有两种：30 分钟常规演讲与 10 分钟 lightning talk，覆盖从入门到专家的经验层级。
- 内容结构上以终端用户故事为主，辅以技术深潜（deep dive），而不是产品发布或厂商宣讲。
- 可查的讲者阵容包括 Turbine Labs、Square、Pinterest、Yelp、Solo.io、Groupon——都是当时在生产上跑 Envoy 的公司。
- Envoy 主力维护者 Matt Klein（Lyft）的表态是社区投稿量「远超预期」，这也是为什么一个单一代理项目能撑起一场独立大会。

## 导读

这篇是纯活动公告，不含技术内容，但它的信息量在于「议程构成」这一项：一个只有单个开源项目的会议，靠什么填满一天？答案是从业者视角的生产实践。文章列出了 6 个演讲题目，每一个都对应一个真实的工程问题——服务发现怎么组织、边缘怎么跑、迁移踩了什么坑、混合云边界怎么划。读这篇的收益不是学到新技术，而是知道 2018 年 Envoy 社区关注的问题清单长什么样，以及这些题目在今天是否仍然成立。

---

在为 KubeCon + CloudNativeCon 西雅图站做准备吗？首届 [EnvoyCon](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/co-located-events/envoycon/) 将于 12 月 10 日在西雅图举办，作为 [KubeCon + CloudNativeCon Community Events Day](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/) 的一部分——它刚刚公布了排得满满的[讲者阵容](https://envoyconna18.sched.com/)！

议程包含 30 分钟的演讲与 10 分钟的 lightning talk，经验层级从入门到专家，主体由终端用户故事构成，另配一组高质量的技术深潜。以下只是部分不容错过的演讲：

- Lightning Talk：Discovering the Discovery Services —— Brook Shelley，Turbine Labs
- Envoy at Square —— Snow Petteren，Square, Inc.
- Running Envoy at the Edge —— Derek Argueta，Pinterest
- How to DDOS yourself with Envoy（以及其它迁移恐怖故事）—— Ben Plotnick，Yelp + John Billings，Yelp
- Lightning Talk：用 Envoy + Squash 调试微服务应用 —— Idit Levine，Solo.io
- 弥合本地与云之间的鸿沟：一个关于 Envoy 与混合边界的故事 —— Tristan J Blease，Groupon + Michael Chang，Groupon

> 💡 **译注**：这份议程值得留意，因为它暴露了 Envoy 在当时生态里的真实定位。六个题目里有四个（Square、Pinterest、Yelp、Groupon）是企业自述部署经历，而不是核心开发者讲功能。这与今天可观测性或数据库类项目的会议不同：那些会议常常由厂商讲新特性；Envoy 这类数据平面项目的会议，价值恰恰在「别人在什么规模、什么网络条件下用它，踩了什么坑」。另外要注意 Yelp 那个题目「How to DDOS yourself with Envoy」——迁移期最常见的故障不是 Envoy 本身有 bug，而是重试、超时、连接池这些策略配置组合起来把自己的上游打挂，这类「自我 DDoS」在后来几年的 service mesh 实践中反复出现。

[Envoy 主力维护者](https://twitter.com/mattklein123?lang=en)、Lyft 软件工程师 [Matt Klein](https://twitter.com/mattklein123?lang=en) 表示：「对首届 EnvoyCon 我感到无比兴奋。Envoy 社区在提交提案这件事上远远超出了预期，提交了数量惊人的优秀提案。我相信参会者会度过精彩的一天，我已经等不及到 12 月了！」

EnvoyCon 将是第一个聚焦于当时蓬勃发展的 #serviceproxy / #servicemesh 领域的会议，专门把 Envoy 终端用户与系统集成商聚到一起。

## 总结

- 会议定位：单一开源项目的垂直会议，靠终端用户的生产故事支撑议程，而非厂商的产品发布。
- 议程构成是判断项目社区健康度的窗口——六个已知题目里，四个来自自建部署的企业，说明当时已有足够的规模化用户愿意公开讲。
- 「Running Envoy at the Edge」与「混合边界」两个题目指向同一个现实：Envoy 的部署位置从数据中心内部往边缘和云边界推，网络拓扑的复杂度才是主要挑战。
- 「How to DDOS yourself」是迁移期最容易踩的坑：重试、超时、连接池这些策略单独看都合理，组合起来会把自己的上游打挂，评估数据平面配置时得按整体而非单项来算。
