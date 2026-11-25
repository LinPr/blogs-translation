# 认识我们的贡献者：每月直播的 YouTube 导师系列

> 原文标题：Meet Our Contributors - Monthly Streaming YouTube Mentoring Series
> 原文链接：https://kubernetes.io/blog/2018/07/10/meet-our-contributors-monthly-streaming-youtube-mentoring-series/
> 发布日期：2018-07-10

---

## 核心要点

- `Meet Our Contributors` 是一个按月直播的答疑形式：每场有 3–6 名 upstream contributor 在线，按 UTC 时区分成 2:30pm 与 8pm 两场，覆盖不同时区的提问者。
- 2018 年 7 月 11 日这一期有 steering committee（指导委员会）成员参与，会在 8pm UTC 场的前 30 分钟回答社区的任意问题。
- 单场至少回答 10 个问题，截至成文已累计帮助 500 多人；录播在直播结束后即上线，错过直播不影响获取内容。
- 问题跨度从「什么是 SIG」到「我的测试为什么老是 flaky」，也可以提前几天预约一次现场的代码或文档 review。
- 提问渠道有两个：Kubernetes Slack 的 `#meet-our-contributors` 频道（想匿名可私信 `paris@`），以及 Twitter 的 `#k8smoc` 话题标签。
- 想当 mentor 但抽不出固定时间的 contributor 可以直接报名，项目方明确把「没时间」当成要解决的问题而不是拒绝理由。

## 导读

这场直播要解决的是一个很具体的错配：新贡献者想问的问题往往只需要十分钟就能被解答，却要花几天在 issue 和 Slack 里摸索，而有经验的 maintainer 又不可能随时在线。于是社区把它做成了一个固定节奏的公开答疑节目——按 UTC 时间开早晚两场，让亚洲、欧洲、美洲的人都能找到合适的时段。本文是 2018 年 7 月那一期的招募与说明，除了时间表之外，还讲清了「问题可以问多细」「如何提前提交」「mentor 侧怎么加入」。如果你正准备第一次参与 upstream 社区，这是一条比翻文档更快的入口。

---

UTC 时间 7 月 11 日 2:30pm 和 8pm，新一期 `Meet Our Contributors` YouTube 系列开播。这个月有些特别：steering committee 的成员会到场，在 8pm UTC 场次的前 30 分钟回答社区提出的任何问题。提交问题的方式见下文。

[Meet Our Contributors](https://github.com/kubernetes/community/blob/master/mentoring/meet-our-contributors.md) 的设立初衷，是让新老贡献者都有机会站到 upstream 社区面前，问出那些你平时会问导师的问题。每场直播有 3–6 名贡献者在线（按你所在的位置选择上午场或下午场），在 [YouTube 直播](https://www.youtube.com/c/KubernetesCommunity/live)中回答问题。错过了也不用紧张，直播结束后录播就会上线。可以看看[往期节目](https://www.youtube.com/watch?v=EVsXi3Zhlo0&list=PL69nYSiGNLP3QpQrhZq_sLYo77BVKv09F)。

可以想见，问题的跨度非常大：从入门级的「什么是 SIG」，到进阶的「我的测试为什么一直 flaky」。你也会听到与成长路径相关的建议型问题，比如「我成为 approver 的最佳路径是什么」。只要提前几天告知，我们很乐意在现场做一次代码或文档 review，或者讲解代码库的某一部分。

每场直播我们至少回答 10 个问题，至今已帮助 500 多人。这是一个可扩展的导师计划，让各方都能轻松地共享信息、获得建议，并推进自己想做的事情。我们鼓励你为下一期提交问题：

- 加入 Kubernetes Slack 的 `#meet-our-contributors` 频道，直接提问或获取更详细的信息。如果你希望保持匿名，可以私信 `paris@`。
- Twitter 上也可以，使用话题标签 `#k8smoc`。

如果你是正在读这篇文章的贡献者，一直想带人却实在抽不出时间——这个形式就是为你准备的。[联系我们](https://goo.gl/forms/ZcnFiqNR5EQH03zm2)。

你可以在 6 月 6 日的 2:30pm 和 8pm UTC 加入直播，之后每个月的第一个周三同一时间，我们都在 [Kubernetes Community 直播间](https://www.youtube.com/c/KubernetesCommunity/live)。期待在那里见到你！

> 💡 **译注**：文末这句「June 6th」与开头的 7 月 11 日排期对不上，8 月 1 日才是 7 月之后的第一个周三——这更像是沿用上一篇通告时留下的模板文本，而不是又一场直播。之所以值得指出，是因为这类活动通告的实际时间以 Slack 频道和 YouTube 直播页为准：日期写错的旧稿能长期留在博客上，但直播不会等人。另外，「flaky test」在 Kubernetes 里是个高频问题，原因也很具体——e2e 测试要跑升级、扩缩容、跨节点网络这些耗时且依赖真实集群状态的场景，一个与本次改动无关的偶发失败，就足以让贡献者怀疑自己刚提交的 PR。

---

## 总结

- **它是什么**：一个按月、按 UTC 时段分两场的公开答疑直播，本质是把「找个 mentor 问十分钟」的成本压到接近零。
- **信息从哪来**：问题通过 Slack 的 `#meet-our-contributors` 或 Twitter `#k8smoc` 提交，录播在直播结束后即上线，不必守时。
- **能问什么**：从 SIG 是什么、如何成为 approver，到测试 flaky、代码库某处的实现细节，提前几天还可以预约现场 review。
- **规模数字**：单场至少 10 个问题，累计 500+ 人受助，每场 3–6 名 contributor 在线。
- **双向的**：它不只服务提问者，也给想带人但没时间的贡献者一个固定投入、可预期的参与方式。
- 一句话：社区把「非正式的口头答疑」制度化了，这比再写一份 FAQ 更能缩短新人到 maintainer 的距离。
