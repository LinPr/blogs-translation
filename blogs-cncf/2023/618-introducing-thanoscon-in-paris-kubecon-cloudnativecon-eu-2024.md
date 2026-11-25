# ThanosCon 要来巴黎了：KubeCon + CloudNativeCon EU 2024 同场举办

> 原文标题：Introducing ThanosCon in Paris KubeCon + CloudNativeCon EU 2024!
> 原文链接：https://www.cncf.io/blog/2023/11/28/introducing-thanoscon-in-paris-kubecon-cloudnativecon-eu-2024/
> 发布日期：2023-11-28
> 原文作者：Thanos Team

---

## 核心要点

- Thanos 社区宣布首届 ThanosCon，作为 KubeCon + CloudNativeCon EU 2024 的同场活动（co-located event），2024 年 3 月 19 日在巴黎举办。
- 这是第一个完全聚焦 Thanos 项目的专场活动，定位是「由 Thanos 用户与贡献者办、为用户与贡献者办」。
- CFP 截止 **2023 年 12 月 3 日**，入选演讲预计在 **2024 年 1 月 8 日**前后公布。
- 征集方向覆盖生产部署与扩缩容、基准测试与资源优化、踩坑经验、成本控制 / serverless / 多区域 / 自动扩缩等特色场景、Operator 与存储等集成，以及贡献者体验。
- 赞助截止 **2024 年 1 月 17 日**，名额有限。
- 活动的最初想法诞生于柏林 PromCon——那批 Thanos 开发者与用户想为 Thanos 受众复制同样的社区氛围。

## 导读

这是一封面向 Thanos 社区的正式召集信，宣布首届 ThanosCon 落地巴黎 KubeCon EU 2024 的同场活动。内容很实在：为什么办（社区规模已经撑得起一个专场）、办成什么样（专家分享 + 维护者面对面 + 生产经验）、以及两个硬性截止日期——12 月 3 日的 CFP 和 1 月 17 日的赞助。如果你在生产上跑 Thanos，或者给它提过代码、踩过坑，这篇文章实际上是在告诉你：该投议题了。

---

Thanos 社区的朋友们好！👋

过去几年，Thanos 项目作为一个基于 Prometheus 的开源可扩展监控项目成长迅猛。不仅是技术层面——我们持续在如何更高效地存储和查询指标上做创新；社区层面同样如此，用户基数不断增长，这在我们的 Slack 频道、Docker 拉取量以及（显然！）GitHub star 上都能看出来。

代表 Thanos 背后的维护者团队，我们很感激大家对构建和改进 Thanos 投入的这份热情，也感激大家以真正开源的治理方式一起解决那些不平凡的挑战。社区带来的贡献和想法常常让我们感到兴奋。

为了延续并庆祝这份热情，我们非常高兴地宣布首届 [ThanosCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/thanoscon/#about)，它作为 [KubeCon + CloudNativeCon Europe 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 的同场活动举办（巴黎，3 月 19 日）！

ThanosCon 将是一个完全聚焦 Thanos 项目的活动，人们可以在这里向专家学习、与维护者及其它用户和社区成员交流，并进入开源可扩展监控的世界。

> 💡 **译注**：所谓 co-located event（同场活动），是指在 KubeCon 主会同期、同一城市举办但**独立售票/独立议程**的卫星会议，通常安排在 KubeCon 的「第 0 天」。Thanos 能拿到这个位置，本身就说明它在 CNCF 项目版图里的分量——同场活动一般只给生态足够大、社区足够活跃的项目或厂商办。想参会的人要注意两点：议程和主会不重叠，往往撞期；报名要单独勾选。

我们的意图是为 Thanos 用户和贡献者策划一场愉快、高质量的演讲活动。我们希望观众和社区建立连接，体验开源的那份兴奋、热爱与友善——正是这些价值观把我们带到了 Thanos 旅程的起点。

最后，我们希望你能从那些在生产环境运行 Thanos、或在它之上构建的人身上学到东西。我们希望你在离开这场活动时，对 Thanos 的未来感到兴奋，并且知道如何参与进来！

你可能在 KubeCon、FOSDEM、PromCon、Prometheus Day 或 Observability Day 这些热门大会的各种演讲中听说过 Thanos 项目。现在终于到了办一场一次性的、专门的、Thanos 主题活动的时候，用来庆祝、连接和学习！

我们为你准备了很多惊喜。会有周边（SWAG）吗？我们会庆祝可能到来的 Thanos 1.0 发布吗？Fabian Reinartz 和 Bartłomiej Płotka 这样的早期作者会来分享吗？来参加就知道了，肯定会很有趣！

## 想在 ThanosCon 演讲吗？（截止 12 月 3 日）

你在工作中用 Thanos 吗？你在用 Thanos 构建令人惊叹的平台或产品吗？你给 Thanos 贡献过代码或做过集成吗？你接受过 Thanos 团队的指导，并且对你的职业发展有正面影响吗？你在 Thanos 上遇到过有意思的事故和坑吗？

如果以上问题中至少有一个你的答案是肯定的，那你就是 ThanosCon 演讲者的绝佳人选。欢迎填写我们的[提案征集（CFP）表单](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/thanoscon/#call-for-proposals)。**抓紧时间，CFP 将于 2023 年 12 月 3 日关闭。入选演讲预计在 1 月 8 日前后公布。**

我们在寻找这些方向的精彩演讲：

- 你如何部署、运行并扩展生产环境的 Thanos。
- 对 Thanos 部署的基准测试、资源占用与优化。
- 你踩过的 Thanos 的坑。
- 有意思的 Thanos 用例，例如成本控制、serverless、多区域、自动扩缩等部署形态。
- 与 Thanos 的创新集成，例如 operator、定制 collector、proxy、存储。
- Thanos 贡献者体验与技巧。

如果你定不下题目，或者在准备 CFP / 演讲（标题、摘要、备注）时需要帮助，可以联系 `thanos-io@googlegroup.io`，或通过 [`#thanos-dev` Slack 频道](https://cloud-native.slack.com/archives/CL25937SP)找我们，我们可以帮你一起头脑风暴并准备题目。

## 想联合赞助 ThanosCon 吗？（截止 1 月 17 日）

赞助 ThanosCon 是一个绝佳机会：接触 Thanos 的开发者和用户、表达支持，并把你的品牌与云原生、完全开源的可扩展可观测性关联起来。

如果你感兴趣，请查看[赞助方案书](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/thanoscon/#sponsor)，**名额有限**！

## 结语

能与 Thanos 社区在我们的首届 ThanosCon 相聚，我们非常激动。最初的念头诞生于最近在柏林举办的 PromCon：许多 Thanos 开发者和用户参加了那场活动。体验过 PromCon 那种令人难忘的氛围与热爱、以及大家在一起的愉快时光之后，我们决定为 Thanos 受众打造类似的体验——不管他们是否用 Prometheus 把数据摄入 Thanos。

我们迫不及待想听到你用 Thanos 做的那些酷东西，也迫不及待想庆祝我们至今共同取得的成果。感谢 CNCF 帮助我们组织这样一场同场活动！

**KubeCon 见！**

**Thanos Team**

---

## 总结

- **这是公告，不是技术文**：没有架构变更信息，唯一需要行动的是两个日期——12 月 3 日 CFP 截止、1 月 17 日赞助截止。
- **ThanosCon 是 KubeCon EU 2024 的同场活动**：需要单独报名该同场活动，持 KubeCon 主会票不等于自动入场，3 月 19 日在巴黎。
- **投稿门槛被刻意放低**：官方列的六个方向里，「踩坑经验」和「贡献者体验」各占一席，说明他们并不只想要架构级演讲，一线运维视角同样被欢迎。
- **题目没想好可以直接求助**：`thanos-io@googlegroup.io` 与 `#thanos-dev` 频道是官方给出的选题辅导入口，这在多数会议的 CFP 说明里不会写得这么明确。
- **一个信号**：文末对「Thanos 1.0 发布」的暗示，说明该项目在 2023 年底已把 1.0 提上日程——这对评估长期采用风险的团队是有价值的信息。
