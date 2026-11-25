# 数字背后：KubeCon + CloudNativeCon Europe 2024 的议题筛选过程

> 原文标题：Inside the Numbers: The KubeCon + CloudNativeCon selection process for Europe 2024
> 原文链接：https://www.cncf.io/blog/2024/01/30/inside-the-numbers-the-kubecon-cloudnativecon-selection-process-for-europe-2024/
> 发布日期：2024-01-30

---

## 核心要点

- Europe 2024 收到 **2541** 份投稿（来自 **1228** 家公司的 **2746** 位讲者），录用 **223** 场演讲、**377** 位讲者，录用率 **9%**，低于 Europe 历史均值 10%。
- 三地 CFP 的长期均值是：Europe 1800 份 / 10%、China 500 份 / 17%、North America 1500 份 / 11%。
- 投稿来源以厂商为主（**58%**），最终用户占 **41%**；但录用讲者中厂商升到 **74%**、最终用户降到 **24%**。
- 另有 **90** 个场次预留给 SIG 组，不计入 223 这个数字。
- 对比 Europe 2023：投稿 **1761** 份、录用率 **11%**、讲者 **347** 位——投稿量涨了约 44%，录用率降了 2 个百分点。

## 导读

这篇是 KubeCon 主办方例行的「透明度报告」，回答一个投稿者最关心的问题：我的提案到底在和多少人竞争、评审怎么打分、为什么被拒。文章给的是完整的漏斗数据——投稿量、公司数、讲者数、录用数，并按「厂商 / 最终用户 / 其他」三类拆开对比投稿结构与讲者结构。最有信息量的地方是后一个对比：厂商的录用占比明显高于投稿占比，说明评审在「产品介绍」和「实践分享」之间的取向。读完你能判断自己的提案属于哪一类、处在什么竞争位置，以及被拒之后该怎么改。

---

*本文为 CNCF 官方博客文章。*

作为对云原生社区透明承诺的一部分，我们公开 KubeCon + CloudNativeCon 议程诞生过程背后的工作细节。需要说明的是，我们办的每一场会议都会发布一份会后透明度报告，涵盖下面提到的诸多信息。我们承诺在每场会议后改进流程，也欢迎社区的任何反馈。下面的数据聚焦于即将举行的 [KubeCon + CloudNativeCon Europe 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)，会期是 2024 年 3 月 19–22 日。你现在就可以在[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/)注册。

议程由 KubeCon + CloudNativeCon Program Committee 策划，这是一个志愿者团体，成员是会议议题与 track 方面的主题专家，由会议联合主席领导。

KubeCon + CloudNativeCon 的竞争已经非常激烈，投稿量巨大，平均录用率在百分之十几出头到中间段之间。

KubeCon + CloudNativeCon 的 CFP 均值：

- Europe：1,800 份（平均录用率 10%）
- China：500 份（平均录用率 17%）
- North America：1500 份（平均录用率 11%）

我们最近这轮 CFP 也不例外，录用率是 **9%**。共有来自 **1228** 家公司、**2746** 位不同讲者的 **2541** 份投稿。其中我们录用了 **223** 场演讲，涉及 **377** 位讲者。下面是 KubeCon + CloudNativeCon Europe 2024 投稿数据的拆解。

**377** 位录用讲者——按公司类型拆解

- 74% 来自厂商（Vendors）
- 24% 来自最终用户（End Users）
- 2% 来自其他\*

**223** 场录用演讲\*\*——按公司类型拆解

- 53% 来自厂商（Vendors）
- 45% 来自最终用户（End Users）
- 2% 来自其他\*

**2541** 份投稿总量——按投稿公司类型拆解

- 58% 来自厂商（Vendors）
- 41% 来自最终用户（End Users）
- 1% 来自其他\*

**1228** 家提交投稿的公司——按公司类型拆解

- 40% 是厂商（Vendors）
- 59% 是最终用户（End Users）
- 1% 是其他\*

*\*其他：无公司隶属关系的个人、非营利组织，以及培训机构*

*\*\*不包含为 SIG 组预留的演讲场次，本次会议我们预留了 90 个*

下图是这轮 CFP 从投稿到上台的完整漏斗：

{{< figure src="/images/posts/cncf/690-inside-the-numbers-the-kubecon-cloudnativecon-selection-process-for-europe-2024/01-cfp-funnel.svg"
    caption="Europe 2024 的 CFP 漏斗：2541 份投稿经 Program Committee 按 track 评审，录用 223 场演讲、377 位讲者，另有 90 个 SIG 场次单独预留。" >}}

值得单独指出的是投稿结构与讲者结构之间的偏移：厂商在投稿中只占 58%，在录用讲者里却占到 74%；最终用户从 41% 降到 24%。

{{< figure src="/images/posts/cncf/690-inside-the-numbers-the-kubecon-cloudnativecon-selection-process-for-europe-2024/02-vendor-shift.svg"
    caption="左侧是 2541 份投稿的公司类型构成，右侧是 377 位录用讲者的构成；厂商占比从 58% 升到 74%，最终用户从 41% 降到 24%。" >}}

> 💡 **译注**：两组比例之所以对不上，是因为口径不同——「投稿」算的是提案，「录用讲者」算的是人，而一场被录用的演讲往往带来多位讲者。擅长「厂商工程师 + 用户侧案例」联合投稿的群体，会在讲者口径上被结构性放大；把口径换回「演讲场次」，两类主体的比例就与投稿结构接近了。引用这组数字时先确认口径，否则很容易得出「评审偏向厂商」的错误结论。

此前，KubeCon + Cloud NativeCon Europe 2023 收到 **1761** 份投稿、录用率 **11%**，最终有 **347** 位讲者参与。

想进一步了解 Program Committee 与联合主席，请阅读[这篇博客](https://www.cncf.io/blog/2021/03/08/a-look-inside-the-kubecon-cloudnativecon-schedule-selection-process/)。

如果你的演讲没有被录用，那并不意味着它不够好！Program Committee 成员必须做出艰难的决定，而它没能通过筛选可能有各种原因。很多委员会成员非常愿意和你聊聊，为你的投稿提供反馈。你也可以读读[如何让你的演讲被录用](https://www.cncf.io/blog/2018/11/16/kubecon-barcelona-2019-call-for-proposals-cfp-is-open/)，我们甚至见过有外部社区会议专门办起来，用来「回收」落选的投稿！

最后，我们无比感谢整个全球社区，是大家共同让 KubeCon + CloudNativeCon 每一次都取得成功。

## 总结

- **竞争强度的基准线已经清楚**：Europe 的投稿量从 2023 年的 1761 涨到 2541，录用率从 11% 降到 9%，讲者数从 347 升到 377。投稿涨幅远大于录用涨幅，意味着单位提案的中签概率在下降。
- **看数据要盯口径**：223 场演讲按公司类型是 53% 厂商 / 45% 最终用户，与投稿结构（58% / 41%）接近；但 377 位讲者的口径是 74% / 24%。两者差别的来源是「一场演讲几位讲者」，而不是评审偏向。
- **SIG 场次是隐藏配额**：本次另有 90 个场次预留给 SIG 组，不进入 223 这个数字；评估「我有多大机会」时应把这块算进总议程规模。
- **被拒不等于质量差**：主办方明确表示 Program Committee 成员愿意给反馈，且社区已有「落选投稿再利用」的会议形态，这是比反复重投更有效的路径。
- 一句话：投稿策略应当把「多人联合、带真实用户案例」纳入考虑，因为讲者口径上的放大效应是结构性的，而不是运气。
