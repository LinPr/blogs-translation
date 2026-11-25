# 用 Office Hours 扩大用户支持

> 原文标题：Expanding User Support with Office Hours
> 原文链接：https://kubernetes.io/blog/2018/03/expanding-user-support-with-office-hours/
> 发布日期：2018-03-14

---

## 核心要点

- Kubernetes Office Hours 是一个**每月一次、每次 1 小时**的直播答疑，按欧洲与美洲两个时区各开一场。
- 形式是「观众提问 + 贡献者/专家小组现场回答」，问题可以提前发到 Slack 的 `#office-hours` 频道。
- 目标是补文档覆盖不到的部分：让用户实时拿到答案，至少也被指向最合适的文档或代码示例。
- 每次只占用专家 1 小时，并通过轮换分摊负担——这是它可持续的关键设计。
- 固定时间：**每月第三个周三**，在 Kubernetes YouTube 频道直播；时区与议题说明见 `kubernetes/community` 仓库的 `events/office-hours.md`。
- 直播搭建方法被写成公开指南，任何 CNCF 项目或区域（例如亚太时区）都能照着自己办一场。

## 导读

文档、StackOverflow、Slack、邮件列表——Kubernetes 的学习资源从来不少，难的是让这些资源保持「对得上用户当前问题」。Office Hours 是这个问题的另一种解法：不写更多文档，而是把专家和用户放进同一场直播里，用问答把模糊的困惑变成具体答案。这篇 2018 年 3 月的短文交代了它的动机、组织形式、参与方式，以及为什么这种形式比「请开发者写一篇长文」更划算。读完你会知道怎么提问、什么时候开播，以及如果想给别的项目办一场该从哪里抄。

---

**今天的文章讲 Kubernetes office hours。**

如今的开发者手边的学习资源多得几乎让人无所适从。Kubernetes 开发团队用 [StackOverflow](https://stackoverflow.com/questions/tagged/kubernetes)、[用户文档](https://kubernetes.io/docs/home)、[Slack](http://slack.k8s.io/) 和[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-users)。此外，社区本身还在不断积累一份[资源大全](https://github.com/ramitsurana/awesome-kubernetes)。

大型项目面临的挑战之一，是让用户资源保持相关、有用。文档固然有用，但优秀的学习也发生在会议上的问答环节，或者发生在「某个人的讲解方式正好对上你的学习方式」的时候。想想看：跟 Morpheus 学功夫，肯定比读一本讲功夫的书有趣得多！

作为 Kubernetes 开发者，我们想创造一种互动体验：Kubernetes 用户能实时从专家那里得到答案，或者至少被引导到已知最好的文档或代码示例。

讨论过几个大致思路后，我们最终决定把 [Kubernetes Office Hours](https://github.com/kubernetes/community/blob/master/events/office-hours.md) 做成直播：从观众那里收集问题，交给由贡献者和资深用户组成的小组来回答。我们开两场：一场面向欧洲时区，一场面向美洲。这份[直播搭建指南](https://docs.google.com/document/d/1jHSnRzoOxwd1urgxwbANhNgXjMV8fb0B4NS3ZUL10IY/edit)让 office hours 可以被复制——比如有人想为亚太时区、或为另一个 CNCF 项目办一场，照着做就行。

为了让你对 Kubernetes office hours 的样子有个概念，下面是 Josh Berkus 回答「能不能在 Kubernetes 上跑数据库」的片段。这个话题虽然很热，但新用户仍然很难拿到一个有建设性的答案。Josh 的回答很精彩：

[视频：Josh Berkus 回答「如何在 Kubernetes 上运行数据库」](https://www.youtube.com/embed/Aj0yozuQ0ME?ecver=2)

> 💡 **译注**：为什么用直播答疑而不是写博客？因为「在 Kubernetes 上跑数据库行不行」这类问题的答案高度依赖提问者的上下文（数据量、可用性要求、团队运维能力），写成通用文章要么失之笼统、要么篇幅失控。直播的带宽优势在于可以现场追问，而 1 小时的固定投入又能被排进专家的日程表——这正是它比「让开发者写长文」更可持续的原因。

这类问题在 office hours 里往往比请开发者写一篇长文更容易处理。［编者注：这话没毛病！］因为我们没有无限多、无限时间的开发者，这种聚焦的沟通方式能提供高带宽的帮助，同时把开发者的承诺限制在每月 1 小时。这样就能让一组轮换的专家分担负荷，而不会把任何一个人压垮。

我们在每月第三个周三，于 [Kubernetes YouTube 频道](https://www.youtube.com/c/kubernetescommunity)举行 office hours。你可以在 Slack 的 [#office-hours 频道](https://kubernetes.slack.com/messages/office-hours)提问，也可以把问题发到 Stack Overflow 再在 Slack 上贴链接。如果你提前提问，可能会得到更好的答案，因为志愿者有更多时间研究和准备。如果某个问题无法在直播中完全解决，团队会尽力把你引向正确方向，和/或在社区里找其他人来看。关于哪些话题在范围内、哪些不在，以及你所在时区的会议信息，请看[这个页面](https://github.com/kubernetes/community/blob/master/events/office-hours.md)。期待很快听到你的问题！

特别感谢 Amazon、Bitnami、Giant Swarm、Heptio、Liquidweb、Northwestern Mutual、Packet.net、Pivotal、Red Hat、Weaveworks 和 VMWare 为 office hours 捐出工程时间。

也感谢 Alan Pope、Joe Beda 和 Charles Butler 为改进我们的直播提供的技术支持。

---

## 总结

1. **Office Hours 解决的是「文档与环境之间的缝隙」**。文档描述通用行为，用户卡住的地方往往是他那套环境里的具体组合；问答环节用最少的文字成本把缝隙补上。
2. **可持续性来自「1 小时 × 轮换」这个约束**。没有固定时长和轮换名单，专家支援就会变成无底洞，项目也就办不下去。
3. **提前提问是被鼓励的做法**。问题提前进入 Slack 频道，志愿者有时间准备，回答质量明显更高——这一点对参与者的实际收益影响最大。
4. **模式被刻意设计成可复制**。直播搭建指南公开、议题范围写明，所以别的时区或别的 CNCF 项目可以直接沿用，而不必从零摸索流程。
5. **边界也要说清**：office hours 不是 7×24 支持渠道，也无法保证当场解决；它的承诺是「给出方向或找到能看的人」。
