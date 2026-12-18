# 工程师的 on-call 体验：误解、教训与如何准备

> 原文标题：The engineering on-call experience: misconceptions, lessons learned, and how to prepare
> 原文链接：https://grafana.com/blog/the-engineering-on-call-experience-misconceptions-lessons-learned-and-how-to-prepare/
> 发布日期：2024-03-15

---


## 核心要点

- 而在这 12 小时里，你要么在家，要么在离家足够近的距离内，以便需要时能帮上忙
- 那种「不停救火、凌晨 3 点被叫醒」的印象真的写实吗？
- 这对我们的班次影响很大 —— 否则我们很可能要 24x7 连续值几天，我猜那会带来多得多的麻烦
- 你必须快速做决定，并且对很多方面都了解得足够多，才能去调查问题，或者至少找到对的人去调查问题
- 你必须把自己切换到另一种心态

## 导读

对软件工程师来说，on-call（值班待命）有时是件令人恐惧的事。毕竟深夜里响起的告警和慌乱的 Slack 消息听起来可不太愉快。但 on-call 班次*究竟*是什么样的？那种「不停救火、凌晨 3 点被叫醒」的印象真的写实吗？

---

Grafana Labs 的两位资深软件工程师 Michael Mandrus 与 Owen Smallwood 想把这个印象纠正过来。

Michael 与 Owen 所在团队主要做 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt)，开发新功能并支撑底层基础设施。他们都在 2022 年加入公司，2023 年开始第一次 on-call 班次。尽管经过了数月的培训并跟着有经验的 on-call 工程师见习，他们还是有些顾虑。

「作为一个旁观者看值班的人，他们好像什么都知道，」Michael 说。「他们知道所有能看的日志和指标，他们知道告警来时可能是哪些集成点出了问题 —— 我当时就想，『我根本做不到这个。』」

快进到今天，Michael 与 Owen 已成功完成了数十个 on-call 班次。他们常驻北美，但与南美和欧洲的 Grafana Labs 工程师共享 on-call 轮值。总体而言，他们大约每四周有一个班次，在这期间连续五天、每天 12 小时待命。值班期间，他们会暂时放下日常开发工作，专注于确保 Grafana Cloud 尽可能好的用户体验。

随着时间推移，Michael 与 Owen 对 on-call 体验有了很多认识，包括它并不像有时被描述的那样可怕。他们想在这里分享对 on-call 最大的几个误解、一路上学到的技巧，以及为什么这个体验可以很有收获 —— 而且，他们甚至敢说，挺有意思。

%3Aquality(90)%2F&w=3840&q=75)

*注：以下摘录为清晰与篇幅起见做过编辑。*

**刚开始 on-call 班次时，你们面临的最大挑战是什么？**

**Michael：** 我们俩都是从 Grafana 开发者起步的，之前从没参与过 on-call 轮值。我觉得传统上，很多开发者做完一个功能、部署到某处，然后维护它就变成别人的事了。那是我习惯的工作心态。

然后当我开始 on-call，一切都变了。首先，这是一整类全新的工作。你必须快速做决定，并且对很多方面都了解得足够多，才能去调查问题，或者至少找到对的人去调查问题。

你必须连续五天、每天 12 小时在班。而在这 12 小时里，你要么在家，要么在离家足够近的距离内，以便需要时能帮上忙。此外还有大量工具要学，而且我们得对 Grafana Cloud 基础设施了解得足够多，才能有效调查问题。

**on-call 体验中最让你们意外的是什么？**

**Michael：** 值班时，你的工作不只是修东西。如果你能修、并且有时间修，那很好。但它真正关乎的是组织、沟通，以及尽力而为。一旦你意识到自己到了极限，或者有更紧急的事冒出来，你就需要找别人交接。这里面有大量的权衡取舍。事故期间你会收到告警，会因为升级（escalation）被 ping，然后内部同事还会 @ 你帮忙看东西。这是一个很大的平衡术。但期望并不是你要懂一切，而是让船继续往前走。

> 期望并不是你要懂一切，而是让船继续往前走。
>
> —— Michael Mandrus，Grafana Labs 资深软件工程师

另一个很大的意外是它有多协作。告警团队也在值班，然后还有客户支持团队 —— 所有这些人在同一周值班。所以你有了一个小小的 on-call 社群，与同一批人建立起默契。我原以为自己会是一座孤岛，但实际上牵涉到很多人，这种社群感很酷。

最后，让我意外的是被打断的程度真的取决于那一周。你会遇到几乎什么都没发生的一周，也会遇到非常忙的一周。幸运的是，Grafana Labs 鼓励弹性工时，所以如果你确实忙了一整周，可以在不值班的时候把时间补回来。

**对一个即将开始第一个 on-call 班次的工程师，你会给什么建议？**

**Owen：** 你必须换一种工作方式。值班时，如果没有收到任何 page，我会努力从电脑前走开，比如带狗去街区转一圈。我随身带着手机以防被 page，但短暂休息一下真的很重要。

还有很多小办法能让生活更轻松。例如，最初我手机收到 page 时，它发的是普通短信的提示音。后来发展到我从家人或朋友那里收到短信，都会立刻以为是工作上的事。[Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt) —— 我们内部也在用的 on-call 管理工具 —— [有移动端 app](https://grafana.com/blog/2023/06/12/on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app/?pg=the-engineering-on-call-experience-misconceptions-lessons-learned-and-how-to-prepare&plcmt=in-text)，告警有独特的铃声；它甚至能在手机静音时把告警推送出来。听起来是小事，但对我的生活质量影响很大。

对我来说 on-call 体验的另一大重点是，在压力下处理事情。有时（尤其刚开始时），出了事故我会发现自己有点慌乱。你必须把自己切换到另一种心态。是的，快速反应很重要，但没有人会因此受伤。同样重要的是，要能坦然摊手说：「我完全不知道这是什么。」去求助，而不是自己死磕、非要一个人搞明白。

**Michael：** 对，与同侪协作真的很重要。如果你觉得 on-call 体验很难，你很可能并不孤单。我们会一起想办法改进班次 —— 例如，我们开始定期审视与优化告警以减少噪音，现在还在尝试不同的 on-call 排班，希望能减少每个班次的天数。

**再多讲讲你们用来管理和简化 on-call 体验的工具吧。**

**Michael：** 就像 Owen 说的，我们用 Grafana OnCall，而且内部吃自己的狗粮吃得很凶。我们用 OnCall 管理排班、override、[换班](https://grafana.com/blog/2023/09/28/introducing-grafana-oncall-shift-swaps-a-simpler-way-to-exchange-on-call-shifts-with-teammates?pg=the-engineering-on-call-experience-misconceptions-lessons-learned-and-how-to-prepare&plcmt=in-text)以及 paging。你可以专门为你的团队配置它。我们所有的事故响应都用 [Grafana Incident](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/?pg=blog&plcmt=body-txt)，它把开销降到最低，让我们专注于找到解决方案。

OnCall 与 Incident 两个 app 与 Slack 紧密集成，所以你可以从 OnCall 或 Slack 声明任何事故，二者会互相同步。因此我们有了一些让沟通与交接更好的工具。

Runbook 也非常有帮助。我们收到的每个告警都会把我们引向一份分步指南，说明如何调试与解决该告警。如果你的 runbook 清晰且最新，你就能轻松照着做。

**Owen：** 我们还做了一个内部 [Hackathon](https://grafana.com/blog/2024/03/01/grafana-labs-hackathon-projects-where-are-they-now/?pg=the-engineering-on-call-experience-misconceptions-lessons-learned-and-how-to-prepare&plcmt=in-text) 项目，专注于把值班时常用的命令记录下来 —— 因为解决问题时会用到的命令种类实在太多。我们想要一个统一的仓库来放这些命令，附带描述与各种参数。我们用得很多。

**Grafana Labs 的 on-call 文化或体验中，有没有什么是你们觉得特别有价值的？**

**Michael：** 我们有一个见习（shadowing）项目，非常有帮助。有一个 primary on-call 工程师，还有一个 secondary。secondary 就像一个有经验的备份；所有告警都会发给它，你需要时它就在，但它不是主要责任人。培训期间跟着不同的工程师见习，让我见识了多种 on-call 方式，帮我形成了自己喜欢的一套风格。

**Owen：** 我们团队的动态也是一点。在 Grafana Cloud 早期，我们开发完功能就「翻墙」丢给另一个团队去保证它跑着。但我们正在转向一种「团队完全拥有自己构建的东西」的范式。他们构建、他们运行、他们维护，保证它跑着是他们的职责。这意味着大多数工程团队最终都会有 on-call 轮值 —— 如果现在还没有的话。

我们还非常幸运，因为团队的另一半在欧洲。这对我们的班次影响很大 —— 否则我们很可能要 24x7 连续值几天，我猜那会带来多得多的麻烦。

**on-call 如何帮助你作为工程师成长？**

**Michael：** 每次值班你都会学到新东西。比如这一周你可能学会怎么修滚动发布通道，下一周学会怎么扩数据库。我们在开始 on-call 之前还上过一门 Kubernetes 培训课，这对我工作的其他方面也有帮助，包括教用户如何在本地部署我们的软件。这有点像你在学习「上一层」的东西 —— 你对应用已经了解很多，但你在学习应用运行所处的环境。这让你成为更好的开发者。

我还想强调，总体而言我觉得它挺有意思，即便偶尔有很长的日子。是的，它会累，但它也真的很有趣、很吸引人。

下图把 on-call 的「被误解的形象」与「实际的运作方式」并排对比：

```
 ┌──────────────────────────────┬──────────────────────────────────────┐
 │ 常见印象                      │ 实际运作                              │
 ├──────────────────────────────┼──────────────────────────────────────┤
 │ 一个人扛全部                  │ primary + secondary + 告警团队 +      │
 │                              │ 客户支持，同一周一起值班               │
 ├──────────────────────────────┼──────────────────────────────────────┤
 │ 必须什么都懂                  │ 懂「足够多」+ 知道该找谁                │
 │                              │ 目标是 keep the ship moving          │
 ├──────────────────────────────┼──────────────────────────────────────┤
 │ 每周都是火海                  │ 差异极大：几乎无事的一周 ↔ 极忙的一周   │
 │                              │ 忙完可用弹性工时补回来                 │
 ├──────────────────────────────┼──────────────────────────────────────┤
 │ 修好一切才算完成任务           │ 组织、沟通、交接也是核心工作            │
 │                              │ 撑不住就 hand off                    │
 └──────────────────────────────┴──────────────────────────────────────┘

 支撑这一切的工具：
   Grafana OnCall ── 排班 / override / 换班 / paging（移动端专属铃声）
   Grafana Incident ─ 事故声明与响应，与 Slack 双向同步
   Runbook ──────── 每个告警都链到分步处置指南
```

表格左侧几乎每一条，都能在右侧找到对应的机制 —— 误解往往来自「只看见了告警声，没看见支撑体系」。

> 💡 **译注**：几个术语与要点。**primary / secondary** 是轮值里的「主值班 / 备值班」，secondary 全程跟随但不承担主责，这是让新人低风险上手的关键设计。**shadowing**（见习）和 **dog fooding**（吃自己的狗粮，即内部先用自家产品）是这篇文章里反复出现的两种工程文化实践。**runbook** 不是「运维手册」这种笼统概念，而是与具体告警一一对应、可照着执行的分步处置文档 —— 它的时效性比完备性更重要。另外注意 Owen 说的「团队拥有自己构建的东西」（you build it, you run it）会直接导致 on-call 轮值扩散到几乎所有工程团队，这是组织层面的因果，而不是个人偏好。

*想了解更多 Grafana Labs 的工程与工作文化，可以看这些[近期博客文章](https://grafana.com/categories/culture/?pg=the-engineering-on-call-experience-misconceptions-lessons-learned-and-how-to-prepare&plcmt=in-text)。关于上文提到的一些 on-call 工具，你可以阅读 [Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt) 与 [Grafana Incident](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/?pg=blog&plcmt=body-txt) 的技术文档 —— 它们都属于 [Grafana Incident Response & Management (IRM) 方案](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- 而在这 12 小时里，你要么在家，要么在离家足够近的距离内，以便需要时能帮上忙
- 那种「不停救火、凌晨 3 点被叫醒」的印象真的写实吗？
- 这对我们的班次影响很大 —— 否则我们很可能要 24x7 连续值几天，我猜那会带来多得多的麻烦

*（本段由正文结构与核心要点自动整理。）*
