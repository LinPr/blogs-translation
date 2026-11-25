# 导师计划 spotlight：一位 CommunityBridge 学员与 Keptn 的故事

> 原文标题：Mentorship Spotlight: CommunityBridge Mentee with Keptn
> 原文链接：https://www.cncf.io/blog/2021/01/28/communitybridge-mentee-with-keptn/
> 发布日期：2021-01-28
> 原文作者：Ankit Jain

---

## 核心要点

- 作者 Ankit Jain（Razorpay 高级 DevOps 工程师）在 2020 年秋季以 CommunityBridge（现 LFX Mentorship）学员身份参与 CNCF 沙箱项目 Keptn，用约 3 个月完成「让 Keptn CLI 支持多个 context（类似 KUBECONFIG）」这一课题。
- 该批次有 12 个毕业/孵化/沙箱项目、共 22 个项目 idea，Keptn 提出 2 个 idea，且这是 Keptn 首次进入 LFX Mentorship。
- 被选中之前他已经在 Keptn 合入 5 个以上 PR，路径是先从 `Good First Issue` 起步熟悉代码——这是入选的实际前置条件，而不是提交申请这一动作本身。
- 项目期靠三件机制推进：每周与导师例会、mentee 专用的 Slack 频道、用 issue 跟踪进度；导师还要求他先写「项目时间线与实施计划」文档。
- 他在最终 deadline 前一周完成全部交付，向导师做了完整 demo，并在 Keptn 社区会议上公开演示。

## 导读

这是一篇学员视角的复盘，回答的问题很具体：一个全职工程师要怎样在 3 个月里把一个 CNCF 项目的小课题做完并交付。答案不在「报名」这一步，而在报名**之前**——先在 issue 列表里做小改动、合入若干 PR、在社区会议里露脸，让维护者认识你，然后再提交申请。读完之后你能拿到一条可复用的路径：怎么选项目、怎么用导师例会和时间线文档管理进度、以及为什么「先贡献再申请」比「先申请再贡献」成功率高得多。

---

大家好，我是 Ankit Jain，目前在 Razorpay 做基础设施（DevOps）工程师。我已经从 CNCF 的 CommunityBridge 导师计划毕业。这篇博客里，我想分享自己作为 Linux Foundation [CommunityBridge](https://communitybridge.org/) 项目学员，为 CNCF 沙箱项目 [Keptn](https://keptn.sh/) 做贡献的经历。

> 感谢 [@linuxfoundation](https://twitter.com/linuxfoundation) 和 [@CloudNativeFdn](https://twitter.com/CloudNativeFdn) 提供 CommunityBridge 项目，我从 Keptn 导师计划毕业了。感谢我超棒的导师 [@jetzlstorfer](https://twitter.com/jetzlstorfer)、[@braeuer\_j](https://twitter.com/braeuer_j) 和 Florian，也感谢 [@keptnProject](https://twitter.com/keptnProject) 社区所有的帮助与指导 ♥️😍
>
> — Ankit jain 🐋 (@ankitjain28may)，2020 年 12 月 16 日

## 什么是 CommunityBridge 项目？

CommunityBridge 项目（现在叫 LFX Mentorship 项目）是 Linux Foundation 发起的计划，思路和 Google Summer of Code、Outreachy 类似，都是把更多人拉进开源社区。每位入选学员会在指定导师的指导与帮助下，为一个开源项目工作约 3 个月。

> 💡 **译注**：为什么这类项目的名字会从 CommunityBridge 变成 LFX？因为 Linux Foundation 后来把「社区桥接」这件事收进了统一的 LFX 平台（mentorship、mentoring、individual membership 都在同一入口），名字换了、平台换了，但机制没变：**项目由维护者出题、学员按课题投标、导师按周验收**。所以读老文章看到 CommunityBridge 时，直接按今天的 LFX Mentorship 理解即可，申请入口是同一个。

我一直在关注 CNCF 社区，因此很早就知道了这个项目，想申请已经想了一年，但每次不是错过 deadline，就是被别的事绊住。我一直在尝试为 CNCF 项目做一些有价值的上游贡献。一边是全职工作，一边还要挤出合适的时间做开源贡献，确实挺有挑战——当然工作本身也同样带劲、同样令人兴奋。

我一直盯着 CNCF 博客，跟踪 2020 年秋季 CommunityBridge 项目的状态。这一批共有来自 12 个毕业、孵化、沙箱项目的 22 个项目 idea，我把申请投给了 CNCF 沙箱项目 Keptn，因为它的 idea 最吸引我。Keptn 提出了两个 idea，其中一个直接命中了我的兴趣点。

## 为什么选 Keptn？

[Keptn](https://keptn.sh/) 是一个数据驱动的控制平面（control-plane），用于云原生应用的持续交付与自动化运维。Keptn 是 CNCF 沙箱项目，也是第一次被纳入 LFX Mentorship。

我喜欢的是这个 idea——**「[让 Keptn CLI 支持多个 context，类似 KUBECONFIG](https://github.com/keptn/keptn/issues/2300)」**，因为它和我的技能栈完全对得上。另外我也偏爱 CI/CD 工具，喜欢折腾它们。选这个项目的另一个原因，是我之前开发过一个叫 **[Ingress Concierge](https://github.com/razorpay/concierge/tree/ingress-concierge/)** 的工具，用来为进入 Kubernetes Ingress 对象的连接创建 lease。在那个项目里我加过多 context 支持的功能，所以对 Keptn 这个 idea 以及怎么落地，我算是有点底气。

> 💡 **译注**：为什么「CLI 支持多 context」值得单独立一个 3 个月的课题？因为 context 不是给命令行加个 `--context` 参数就完了。一旦要支持多 context，就必须同时定义清楚三件事：当前 context 如何持久化（写本地配置文件）、显式参数如何覆盖它（优先级高于默认值）、以及多个进程并发写同一份配置时如何不互相踩。任何一件没定义好，CI 里就会出现「本地能跑、流水线跑到另一个集群」这类不可复现的故障。KUBECONFIG 之所以被拿来当参照，就是因为它在 Kubernetes 生态里已经把这些语义固化成事实标准了。

## 我是怎么开始参与 Keptn 的？

Keptn 的文档写得很漂亮 😍，教程成体系，开发者社区也很给力，帮了我很多，让我能在本地把 Keptn 跑起来。我开始翻 [`Good First Issue`](https://github.com/keptn/keptn/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22) 列表，这样既能读懂代码，也能在提交申请之前先给社区做点贡献。我还花了一些时间研究那个项目 idea，试着在被选中之前先领几个小任务。我提交了 5 个以上 Pull Request，全部被合入，这给了我不少信心。

Keptn 每周都有开发者例会，[Jürgen Etzlstorfer](https://github.com/jetzlstorfer) 邀请我在下一次社区会议上讲一下自己的工作。我既兴奋又有点紧张，不过一切都还顺利。那时我已经提交了项目申请，正等着结果。

## 作为 CommunityBridge 学员的工作

结果终于出来了，我正式成为 Keptn 组织的 CommunityBridge 学员。

我们和所有导师开了一次启动会，在会上确定了项目结构和导师—学员之间的协作方式，因为这个项目对双方来说都是新的：与导师的每周例会、给学员单独开的 Slack 频道用于讨论、用 issue 跟踪进度，等等。导师还让我先写一份「项目时间线与实施计划」文档，这帮我用更高效的方式对齐任务、也更好地管理了时间。

经过几个月的工作、若干 Pull Request、每周例会、讨论以及导师的评审与反馈，我在最终 deadline 前一周顺利完成了项目。我向导师做了完整的 demo，也在 Keptn 社区会议上展示了自己的工作。demo 可以看[这里](https://www.youtube.com/watch?t=819&v=--NY0UakM1s&feature=youtu.be&ab_channel=keptn)。

> 我们很荣幸成为 [@CloudNativeFdn](https://twitter.com/CloudNativeFdn) community bridge 项目的导师团队。今天是「评审日」，导师 [@braeuer\_j](https://twitter.com/braeuer_j)、[@jetzlstorfer](https://twitter.com/jetzlstorfer) 和 Florian 仔细看了学员们的贡献！🧐 干得漂亮 [@ankitjain28may](https://twitter.com/ankitjain28may)！👏 很高兴你加入我们的团队 🙌
>
> — keptn (@keptnProject)，2020 年 12 月 2 日

我想感谢我的导师 [Jürgen Etzlstorfer](https://github.com/jetzlstorfer)、[Johannes Bräuer](https://github.com/johannes-b)、[Florian Bacher](https://github.com/bacherfl) 和 [Christian Kreuzberger](https://github.com/christian-kreuzberger-dtx)。真心感谢各位，这段经历对我来说是很好的学习机会 ❤️。我强烈推荐大家都去参加导师计划，也推荐新的学员选 Keptn。

欢迎留言、问我任何问题。可以在 [Twitter：@ankitjain28may](https://twitter.com/ankitjain28may) 和 [Medium](https://medium.com/@ankitjain28may) 上关注我。感谢阅读！

## 总结

- **入选靠的是申请之前的贡献**：先做 `Good First Issue`、合入 5 个以上 PR、在社区会议露面，让维护者对你的代码有印象，申请才只是把已有关系走完流程。
- **选题要看技能重叠度**：作者做过 Ingress Concierge 的多 context 功能，所以 Keptn 的 KUBECONFIG 式 context 课题对他几乎是复用经验，这也是他能在 deadline 前一周交付的原因之一。
- **时间线文档是被低估的工具**：导师要求先写「项目时间线与实施计划」，本质是把 3 个月的模糊目标切成可验收的周粒度任务，避免最后一个月才发现做不完。
- **边界要清楚**：这是个人经历复盘，不是 Keptn 的功能文档；文中提到的 22 个 idea、12 个项目、5 个 PR 都是该作者那一批的具体数字，不能当成通用门槛。
- **容易踩的坑**：把「报名」当成起点。项目期只有 3 个月，代码熟悉度必须在报名之前建立，否则大部分时间会耗在跑通本地环境和读代码上。
