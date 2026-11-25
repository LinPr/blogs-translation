# Kubernetes 社区会议纪要 - 20160225

> 原文标题：Kubernetes Community Meeting Notes - 20160225
> 原文链接：https://kubernetes.io/blog/2016/03/kubernetes-community-meeting-notes/
> 发布日期：2016-03-01

---

## 核心要点

- 1.2 分支前还有约 80 个 issue 待处理，原定 3 月 7 日的截止日期可能滑到当周更晚，具体取决于 flaky 测试何时被清掉。
- 1.2 稳定化期间，非 1.2 的改动会在 review/merge 环节被推迟，这是发布前的常规冻结策略。
- Scale SIG 上周五开会确定章程，并跑通了一套可用部署；会议时间改到周四 13:00。
- 动态卷供应（Dynamic Provisioning）的 PR 正在进行中，功能在 1.2 能用，但主要目标放在 1.3。
- GSoC 申请未提交；下一次会议 3 月 3 日，主题含 Weave 的 Kubernetes Anywhere demo，3 月 10 日休会。

## 导读

这是一份原始的社区周会纪要，价值不在结论而在「过程可见」：你可以看到 1.2 发布前一周项目真实的压力点——80 个阻塞 issue、flaky 测试、以及为了稳定化而对其他改动做的取舍。纪要里的每一条都是短句和待办，没有修饰，读起来像在看别人家的站会记录。读完你能理解 Kubernetes 早期是怎么靠每周公开会议协调几十个 SIG 的，也能对照后面的正式发布公告，看看 3 月 7 日这个日期最后滑了多久。

---

##### 2 月 25 日 —— Redspread demo、1.2 进展与 1.3 规划、新人介绍、SIG-networking，以及对 CoreOS 博客文章的呼应。

Kubernetes 贡献社区大多在每周四 10:00 PT 通过视频会议讨论项目状态。以下是最近一次会议的纪要。

纪要记录：Ilan Rabinovich

- 简短征集：有想分享的演示/幻灯片请提出 [JBeda]
- Demo（10 分钟）：[Redspread](https://redspread.com/) [Mackenzie Burnett, Dan Gillespie]
- 1.2 发布观察 [T.J. Goltermann]
  - 目前队列里还有约 80 个 issue 需要在切分支前处理。
    - 目前看来 3 月 7 日这个日期可能会滑到当周更晚，但在 flaky 测试解决之前都还悬着。
    - 非 1.2 的改动可能会在 1.2 稳定化工作完成之前被推迟 review/merge。
  - 1.3 发布规划
- 新人介绍
- SIG 汇报 ——
  - Networking [Tim Hockin]
  - Scale [Bob Wise]
  - 上周五的会议开得非常顺利。讨论了章程以及一套可用的部署
    - 会议时间改到周四 13:00（也就是 3 小时后！）
    - Rob 正在 TheNewStack 上发一则 Cluster Ops 公告来招募更多成员
- GSoC 参与 —— 没有提交申请。[Sarah Novotny]
- Brian Grant 表示愿意 review 1.2 中需要关注的 PR
- 动态卷供应（Dynamic Provisioning）
  - 目前与 ubernetes 的工作有一点重叠
  - PR 正在进行中
  - 在 1.2 里应该能用，但主要目标放在 1.3
- 下一次会议是 3 月 3 日
  - Weave 关于 Kubernetes Anywhere 的 demo
  - 又一次 Kubernetes 1.2 更新
  - CNCF 的更新
  - Google 对 1.3 的承诺
- 3 月 10 日不开会。

> 💡 **译注**：纪要里反复出现的「1.2 观察」和「切分支」是发布前的标准流程——先把代码冻结在 release 分支上，只往里合 bugfix，其他改动一律推迟。所谓 flaky 测试指的是结果不稳定的自动化测试（同一份代码有时过有时不过），它们会掩盖真正的回归，因此在冻结前必须清理干净，这也是日期会滑动的根本原因。

想参与 Kubernetes 社区，可以考虑加入我们的 [Slack 频道](http://slack.k8s.io/)、看看 GitHub 上的 [Kubernetes 项目](https://github.com/kubernetes/)，或者加入 [Kubernetes-dev Google 组](https://groups.google.com/forum/#!forum/kubernetes-dev)。如果你特别有热情，可以把上面这些都做一遍，然后参加我们下一次社区对话 —— 2016 年 3 月 3 日。请把你本人或你想了解的话题加到[议程](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit)里，并通过加入[这个组](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)获取日历邀请。

完整录音可在 YouTube 上不断增长的 [Kubernetes 社区会议](https://www.youtube.com/playlist?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ)存档中查看。*-- Kubernetes 社区*

## 总结

- 这份纪要最值得看的是「发布前一周的状态」：80 个阻塞 issue、待清理的 flaky 测试、非关键改动让路——这正是 1.2 从 3 月 7 日推迟的背景。
- 会议纪要里的名字和 SIG 是理解 Kubernetes 治理结构的一手材料：议题按 SIG 归属，SIG 自己定会议节奏（Scale SIG 就把会议挪到了周四 13:00）。
- Dynamic Provisioning 这种「1.2 能用、1.3 才主打」的表述很常见，说明当时的功能进入主干与功能真正可用之间还有距离。
- 纪要属于时效性文档，其中的日期、链接和待办早已失效，只宜作为历史记录阅读，不要当现行计划。
