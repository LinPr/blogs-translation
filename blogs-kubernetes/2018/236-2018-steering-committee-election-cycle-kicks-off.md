# 2018 届指导委员会选举启动

> 原文标题：2018 Steering Committee Election Cycle Kicks Off
> 原文链接：https://kubernetes.io/blog/2018/09/06/2018-steering-committee-election-cycle-kicks-off/
> 发布日期：2018-09-06
> 原文作者：Paris Pittman（Google）、Jorge Castro（Heptio）、Ihor Dvoretskyi（CNCF）

---

## 核心要点

- 2018 届 Kubernetes 指导委员会（Steering Committee）选举启动，今年改选 **3 个席位**。
- 投票于 **9 月 19 日**开始，符合条件的选民会收到由 [CIVS](https://civs.cs.cornell.edu) 发出的邮件投票邀请。
- 选举结果将在 **10 月 4 日 17:00 UTC** 的每周社区会议上公布。
- 提名是**可选**的：可以自荐、提名他人，也可以只表达对某位候选人的支持。
- 选举规则与资格写在 [elections.md](https://github.com/kubernetes/steering/blob/master/elections.md)，候选人简介与日程在[选民指南](https://git.k8s.io/community/events/elections/2018)里滚动更新。
- 这一届委员会的核心议题是 SIG 治理——Kubernetes 不是单体组织，而是由 SIG 与 WG 这些「原子社区单元」构成的分布式社区。

## 导读

这是一篇流程公告，但它背后是 Kubernetes 治理模型的一次例行运转：7 人 bootstrap 委员会完成了立章、办完第一届选举后，把席位交给社区投票产生的新成员，此后每年轮换一部分。文章交代了三件事——为什么治理结构对一个高速项目是必需品、今年改选几个席位、以及贡献者具体要在什么时间做什么（提名、投票、看结果）。想参选或想投票的人，读这一篇就够定位到所有正式文档。

---

拥有清晰、可定义的治理模型，对开源项目的健康至关重要。对于世界上迭代速度最快的开源项目之一而言，治理更是关键——Kubernetes 这样规模庞大且活跃的项目尤甚。清晰的结构能帮助用户相信项目会被持续培育、向前推进。最初，这一结构由前 7 人 bootstrap 委员会搭建，成员来自创始人及资深贡献者，目标是建立治理的基础积木。

[初始章程](https://git.k8s.io/steering/charter.md)，以及通过选举产生完整指导委员会的流程，就是这些最初积木的一部分。去年，bootstrap 委员会[启动](https://groups.google.com/d/msg/kubernetes-dev/piPuoqFkJwA/mCjwLH81BgAJ)了第一届 Kubernetes 指导委员会选举，由贡献者投票产生了 6 位来自社区的新成员。这些新成员加上 bootstrap 委员会，构成了[今天我们知道的指导委员会](https://github.com/kubernetes/steering)。这种年度选举周期将持续保证新代表轮换进来，为 Kubernetes 项目战略带来不同的声音与想法。

委员会一直在努力推进能精简项目及其运作方式的话题。SIG（特别兴趣小组）治理是今年贯穿始终的主题：Kubernetes 社区不是一个单体组织，而是一个庞大、分布式的社区，其中[特别兴趣小组（SIG）与工作组（WG）](https://github.com/kubernetes/community/blob/master/sig-list.md)是原子的社区单元，正是它们从底层让 Kubernetes 如此成功。

### 贡献者们——这里是你们要参与的地方

今年有 3 个席位开放选举。[选民指南](https://git.k8s.io/community/events/elections/2018)会帮你快速掌握今年选举的细节，包括实时更新的候选人简介。[选举流程文档](https://github.com/kubernetes/steering/blob/master/elections.md)会指引你了解资格、操作方式与细则。

1. 提名你自己、提名别人，和/或表达你对其他人的支持。

想帮助规划我们的航向？对治理与社区话题感兴趣？把你的名字加上！*提名流程是可选的*。

2. 投票。

9 月 19 日，符合条件的选民将收到由 [CIVS](https://civs.cs.cornell.edu) 主持的邮件投票邀请。新当选者将在 10 月 4 日（周四）17:00 UTC 的[每周社区会议](https://github.com/kubernetes/community/tree/master/communication#weekly-meeting)上公布。

致各位参选者：

> 💡 **译注**：这里用 CIVS（Cornell Internet Voting Service）而不是简单的「一人一票点选」，是因为指导委员会选举要在多个席位、多名候选人之间做偏好排序。CIVS 默认支持 Condorcet 类方法（如 Schulze），能避免「赞成票分散导致少数派当选」的问题，同时保留匿名性与可验证性——这对一个跨国、跨公司的开源项目来说是降低争议成本的关键。

### 有用的资源

- [指导委员会](https://github.com/kubernetes/steering) —— 谁在委员会里、任期、他们的项目与会议信息
- [指导委员会章程](https://git.k8s.io/steering/charter.md) —— 如果你打算参选（或想评估谁是最佳人选），这是必读材料
- [选举流程](https://git.k8s.io/steering/elections.md)
- [选民指南！](https://git.k8s.io/community/events/elections/2018) —— 滚动更新。在整个选举周期里，这份指南始终提供最新信息；完整日程与候选人简介都会放在这里。

---

## 总结

- **这是一次例行轮换，不是危机应对**：指导委员会每年改选部分席位，目的就是让不同声音持续进入项目战略层，避免治理层固化。
- **时间点很硬**：9 月 19 日发投票邀请，10 月 4 日 17:00 UTC 在社区周会上公布结果，错过就没有补投。
- **提名可选，投票是权利**：不参选也应当关注候选人简介——投票门槛（资格）写在 elections.md 里，先确认自己是否在选民名单上。
- **今年议题是 SIG 治理**：这说明社区规模的扩张已经把「SIG 之间怎么协作、怎么被治理」推到了台面上，下一届委员会的工作重心也会落在这里。
- **治理文档本身就是参与入口**：charter、elections.md、voters guide 三份文档构成了完整的规则闭环，任何人想影响项目方向，第一步都是读懂它们。
