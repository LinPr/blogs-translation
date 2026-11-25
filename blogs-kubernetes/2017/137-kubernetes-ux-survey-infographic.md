# Kubernetes UX 调查信息图

> 原文标题：Kubernetes UX Survey Infographic
> 原文链接：https://kubernetes.io/blog/2017/01/kubernetes-ux-survey-infographic/
> 发布日期：2017-01-09
> 原文作者：Dan Romlein（UX Designer）

---

## 核心要点

- Dashboard 团队在 2016 年 11 月的 KubeCon 上投放了一份 UX 问卷，随后两周在 Twitter 与多个 Slack 频道推广，回收了 100 多份回复。
- 受访者认可 Dashboard 的迭代速度、贡献者活跃度，以及它对第一次接触 Kubernetes 的用户带来的探索价值。
- 主要不满集中在能力边界：缺少 RBAC，以及对集群对象及其关系的可视化不足。
- 「排障与调试」是需求排名第一的功能域，与上一次 KubeCon 调查的结论一致，已成为团队投入重点：先做 exec 进 Pod，再做跨对象的聚合日志视图。
- RBAC / IAM 在功能域排名里只列第 4，但 KubeCon 现场反馈显示它是很多公司的准入条件（deal-breaker），是团队当前另一个投入重点。

## 导读

这篇是 Kubernetes 官方 Web UI——Dashboard——在 2017 年初发布的一份用户调查总结。它回答的问题是：一个上线不到一年、功能还很基础的官方 UI，用户到底在用它做什么、最缺什么？结论很清楚：人们已经在生产环境用它，最想要的是排障与调试能力，而最卡住企业采用的是 RBAC 与集群对象关系的可视化。读完你能看到 Dashboard 早期路线图的决策依据，也能理解「功能优先级排名」和「准入条件」为什么是两件不同的事。

---

下面这张信息图总结了 [Dashboard](https://github.com/kubernetes/dashboard) 团队所做一次调查的结论。Dashboard 是 Kubernetes 官方的 Web UI。这份问卷在 2016 年 11 月的 KubeCon 期间发出，随后两周在 Twitter 和多个 Slack 频道上推广，共回收了 100 多份回复。我们对这些数据非常满意，因为它让我们在制定功能与路线图决策时，能更贴合你们——我们的用户——的需求。

> 💡 **译注**：原文的四张信息图托管在外部图床（Blogspot）上，链接如今已失效，因此这里保留原始链接供追溯，正文的结论按原文文字叙述。看不到图不影响理解：这一节真正的信息量在「排名」与「现场反馈」的差异上——排障与调试排第一，说明它是增量价值最大的方向；RBAC 只排第 4，却决定了企业能不能把 Dashboard 放进生产。

**对 Dashboard 的满意度**

[信息图：对 Dashboard 的满意度](https://1.bp.blogspot.com/-aSAimiXhbkw/WHPgEveTIzI/AAAAAAAAA5s/BMa-6jVzW4Ir-JExg-njJJge2tQg6QSOwCLcB/s1600/satisfaction-with-dashboard.png)

Dashboard 上线还不到一年，仍处在非常早期的开发阶段，我们清楚它还有很长的路要走；但听到它正沿着 MVP 的轴线前进、即便功能基础也仍在为人创造价值，这很令人鼓舞。受访者表示，他们喜欢 Dashboard 项目推进的速度，以及贡献者的活跃程度。特别被赞赏的是 Dashboard 为初次接触 Kubernetes 的用户带来的价值，以及它对探索的鼓励。围绕 Dashboard 的抱怨则集中在它有限的能力上：尤其是缺少 RBAC，以及对集群对象及其关系的可视化有限。

**受访者构成**

[信息图：受访者构成](https://2.bp.blogspot.com/-f4lRiYxQ6Pg/WHPggSKpt7I/AAAAAAAAA5w/uThW4NAPiokHJ_Av721SRN4FThd2THAIQCLcB/s1600/respondent-demographics.png)

**Kubernetes 使用情况**

[信息图：Kubernetes 使用情况](https://4.bp.blogspot.com/-iQD8MEPL7nA/WHPgEensPbI/AAAAAAAAA5o/nRAVMQpcxmM9llFJyC-pVD16emtagnxgwCEw/s1600/kubernetes-usage.png)

人们正在生产环境里使用 Dashboard，这非常好；而团队专注优化的正是这个场景。

**功能优先级**

[信息图：功能优先级](https://1.bp.blogspot.com/-gGKQKRwgOto/WHPgEdVMqQI/AAAAAAAAA5k/MiTVQtKLuHkAMmSjpvAsmiBezAdQV4zCwCEw/s1600/feature-priority.png)

在构建 Dashboard 的过程中，我们希望不断让 Kubernetes 用户的需求与我们的产品对齐。功能域被有意保持得尽可能高层，这样 Dashboard 团队的 UX 设计师才能创造性地把这些用例转化为具体功能。虽说「[更快的马](http://www.goodreads.com/quotes/15297-if-i-had-asked-people-what-they-wanted-they-would)」没什么不好，但我们希望确保自己创造的是一个能让最好的创新蓬勃发展的环境。

排障与调试（Troubleshooting & Debugging）作为需求最高的功能域遥遥领先，这与[上一次 KubeCon 调查](http://static.lwy.io/img/kubernetes_dashboard_infographic.png)的结论一致，而它现在是我们投入最多的领域。目前正在做的是 exec 进入 Pod 的能力，接下来会提供跨对象的聚合日志视图。UI 相对于 CLI 的优势之一，就是它「能把东西展示出来」，而排障与调试这个功能域正是这种能力的最佳应用场景。

除了持续投入排障与调试功能之外，Dashboard 团队当前另一个重点是其内部的 RBAC / IAM。虽然在功能域排名中只列第 4，但在 KubeCon 期间及之后几天的各种对话里，它成为 Dashboard 最被期待的功能，也是人们最有热情的那一个。对很多公司来说这是一个 deal-breaker，我们相信它的落地将为 Dashboard 在生产环境中的使用打开很多扇门。

**结语**

拿到 Kubernetes 用户关于他们如何用 Dashboard、以及 Dashboard 服务其需求程度的数据，是非常宝贵的。如果你错过了问卷窗口但仍想分享些什么，我们很乐意与你交流、听取反馈或回答问题：

- 发邮件到 [SIG-UI 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-ui)
- 在 Kubernetes Slack 的 [#SIG-UI 频道](https://kubernetes.slack.com/messages/sig-ui/)与我们聊
- 参加我们每周 CEST 下午 4 点的会议，详情见 [SIG-UI 日历](https://calendar.google.com/calendar/embed?src=google.com_52lm43hc2kur57dgkibltqc6kc%40group.calendar.google.com&ctz=Europe/Warsaw)

## 总结

- 调查规模不大但方向明确：两周、100 多份回复，足以支撑路线图排序，也说明早期社区反馈的成本并不高。
- 「排障与调试」排第一，本质上是在补 UI 相对 CLI 的短板——exec 进 Pod、聚合日志都是把「看」的能力做实。
- RBAC 只排第 4 却最关键：排名衡量的是增量价值，准入条件衡量的是「没有它就不能用」，两者不能混在一张榜单里读。
- 用户已经在生产环境用 Dashboard，这决定了团队必须优先补安全与可视化，而不是继续堆功能点。
- 这篇文章也示范了一种产品沟通方式：把原始信息图、结论与后续动作一起公开，让社区能验证路线图是否回应了反馈。
