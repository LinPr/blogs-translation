# 从构想到落地：组织 KCD Sri Lanka 2023 的完整复盘

> 原文标题：From inception to success: organizing KCD Sri Lanka 2023
> 原文链接：https://www.cncf.io/blog/2023/10/02/from-inception-to-success-organizing-kcd-sri-lanka-2023/
> 发布日期：2023-10-02
> 原文作者：Chamod Shehanka Perera

---

## 核心要点

- 2023 年 9 月 9 日，KCD Sri Lanka 2023 在科伦坡 Trace Experts City 举办，单日会议，售出 300 张门票，含 15 场演讲与 1 场圆桌讨论。
- 组织团队按「微服务架构」拆分：Core、Program、Dev & Registration、Finance、PR、Logistics 六个松耦合小组，核心组做决定但基于全体共识。
- 任务管理全部落在 GitHub Project 看板上，讨论直接在对应 issue 里进行，避免另开沟通渠道。
- 2022 年因疫情不确定性只办了线上场次；2023 年是首次线下举办，也是首次真正意义上「从零到落地」。
- 最大的三个坑：全球通胀导致赞助难找、周边预售需退款、制作问题使开场延迟 1.5 小时；多名通过 CFP 的海外讲师因差旅预算退出。
- 常态化运营靠 Kubernetes Sri Lanka meetup 群的月度活动维持，KCD 2024 已在筹备。

## 导读

这是一篇社区活动组织者的复盘，主角不是技术而是流程。作者把软件工程里的「微服务拆分」直接搬到活动组织上：六个小组各自负责一块、接口清晰、核心组只做协调与最终裁决，再用 GitHub Project 板把跨组协作串起来。文章没有回避失败——赞助难找、周边退款、开场延迟、海外讲师退出，都一条条列了出来。对想在自己城市办 KCD 或 meetup 的人，这篇的价值在于它给出了一个可直接照抄的组织骨架，以及一份真实的坑清单。

---

> 💡 **译注**：KCD（Kubernetes Community Days）是 CNCF 与 Kubernetes 社区共同支持的本地化会议品牌，由各地社区自行申办、自行组织。它和 KubeCon 的区别在于：KubeCon 由 CNCF 官方主办、面向全球，KCD 则由本地志愿者团队主办，CNCF 只在品牌与流程上提供支持。这也解释了为什么本文的复盘重点全在「找人、找钱、排期」这类组织工作上，而非议程内容本身。

KCD Sri Lanka 2023 于 9 月 9 日在科伦坡的 Trace Experts City 举办。这是一场单日会议，来自斯里兰卡各地的云原生爱好者在这里学习与交流。我有幸与 [Kanchana Wickremasinghe](https://medium.com/u/6e7ee6b66ccd?source=post_page-----8783a71abe3f--------------------------------) 和 [Kemila De Silva](https://medium.com/u/67b1816105b4?source=post_page-----8783a71abe3f--------------------------------) 一起带领组织团队，这里分享我们筹办这场活动的经验。

2022 年我们办的是线上活动，很大程度上是因为当时疫情的走向仍不确定，另一方面也是因为那是我们的第一场活动。当时大家一致认为，线上形式对所有人都最合适。

## KCD Sri Lanka 的起点

我们一直在 Kubernetes Sri Lanka meetup 群里做月度聚会和线上研讨会。从 2020 年起，我们的主要组织者 [Kanchana Wickremasinghe](https://medium.com/u/6e7ee6b66ccd?source=post_page-----8783a71abe3f--------------------------------) 就想办一场 KCD Sri Lanka，因为我们已经积累起一个社区，而一场 KCD 会让所有社区成员受益：大家能提升知识、与其他成员建立联系、找到或分享工作机会，还能在活动上玩得开心。我们曾希望 2021 年就办成，但没能实现，不过 2022 年我们成功办了一场线上 KCD。

## 走向 2023：组织上的胜利

今年开始筹备时，我们先招募了有经验的社区组织者和志愿者，让事情变简单些。然后，我们把整个团队按软件工程里的微服务架构来组织——按照各自的专长拆成松耦合的小组。于是有了下面这些团队：

**核心团队（Core Team）** —— 核心团队做最终决定，但决定始终建立在全体团队的共识之上。

**议程团队（Program Team）** —— 负责策划会议议程。

**开发与注册团队（Dev & Registration Team）** —— 开发网站并处理注册流程。

**财务团队（Finance Team）** —— 负责管理我们所有的支出。

**公关团队（Public Relation Teams）** —— 负责社交媒体等事务。

**后勤团队（Logistics Team）** —— 负责会议的所有后勤环节。

### 我们如何看全局、如何排优先级

我们用 GitHub Project 看板管理和追踪所有任务，效果非常好：需要讨论某个具体事项时，可以直接在对应的 GitHub issue 里讨论，追踪起来也很简单。

### 活动推广，同时展示斯里兰卡的美

我们想到用视频短片来宣传这场活动，同时突出斯里兰卡的美景；大部分组织者和志愿者都参与了这个过程。

欢迎观看我们制作的全部短片：<https://www.instagram.com/kcdsrilanka/reels/>

## KCD Sri Lanka 2023 上难忘的时刻

基本上，我们玩得很开心！我们很高兴能为社区提供高质量的内容。2023 这一届卖出了 300 张门票，堪称巨大成功。
我们有 15 位讲师做了精彩的分享，以及 1 场圆桌讨论。

[这里看更多照片](https://www.facebook.com/media/set/?vanity=pulse.lk&set=a.300879222639004&__cft__%5B0%5D=AZV8ZHGlfWEaQQ9nNCNZdPR7UD-C3Aig6FBEylZbwlCysoJOZ6_uYzICoX7IkuakCik0mH1Z1FvdJUHW7DSLdg5PJtDYKSy897Tbvj6lrnkZnXYo-AN9w6SL-ej5mJSzwawNT_AvMR_mUM8w8N_RWAPRyNxzkqCHsn0vIGkFXZ7FzQ&__tn__=-R)

## 面对并克服困难

把这些藏起来没有意义。

与去年相比，我们今年找赞助更难。由于全球通胀，这次拉到赞助很不容易。此外，由于后勤方面的原因，我们不得不为购买了预售周边的参会者退款；还有，由于一个制作问题，我们不得不把活动开始时间推迟 1.5 小时——这出乎意料，但在活动当天这类事情是躲不掉的。

多数通过 CFP 审核的海外讲师，因差旅费用上的财务约束撤回了演讲。

## 下一步

在下一届 KCD Sri Lanka 组织起来之前，我们会继续在 [Kubernetes Sri Lanka](https://community.cncf.io/kubernetes-sri-lanka/) meetup 群里举办月度聚会和线上研讨会。如果你想在即将到来的 KCD Sri Lanka 2024 或 Kubernetes Sri Lanka 上演讲，或者想赞助我们的活动，请联系我们。

请联系我们。我们张开双臂欢迎你。

[KCD Sri Lanka Bevy](https://community.cncf.io/kcd-sri-lanka/)

[Kubernetes Sri Lanka](https://community.cncf.io/kubernetes-sri-lanka/)

---

## 总结

- **组织架构照抄工程架构是可行的。** 六个松耦合小组各管一段（议程、开发注册、财务、公关、后勤），核心组只做协调与裁决，边界清晰就避免了「人人都在开会」。
- **单一事实来源比多沟通渠道更重要。** 所有任务和讨论都收敛到 GitHub Project 的 issue 上，跨组协作的信息不再散落在聊天工具里。
- **赞助是通胀环境下最脆弱的一环。** 作者明确说今年比去年更难找赞助，且海外讲师因差旅预算撤回——依赖跨境讲师的活动应提前准备本地备选。
- **活动当天的延迟几乎必然发生，预案比道歉有用。** 1.5 小时的制作问题延迟属于「躲不掉」的一类，真正能控制的是提前演练与现场沟通。
- **社区活动的连续性靠月度 meetup 兜底。** KCD 一年一次，日常活跃度由 Kubernetes Sri Lanka 的月度聚会维持，这也是下一届的讲师与志愿者来源。

一句话：把活动当软件项目拆模块、把任务当 issue 管，剩下的就是接受现场总会有意外。
