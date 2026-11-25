# CommunityBridge 聚光灯：如何从 CommunityBridge 项目里拿到最多收获

> 原文标题：CommunityBridge Spotlight: Get the most out of the CommunityBridge Program
> 原文链接：https://www.cncf.io/blog/2020/09/21/communitybridge-spotlight-get-the-most-out-of-the-communitybridge-program/
> 发布日期：2020-09-21
> 原文作者：Sonia Singla（CommunityBridge 学员）

---

## 核心要点

- 申请阶段最关键的动作是「早开始」：让导师在截止日期前很久就认识你，他们的选择会比截止前几天才出现的申请者有依据得多。
- 项目选择上聚焦 2–3 个而不是广撒网，把精力投在能把「你适合这个项目」证明出来的任务上；多次贡献比单次贡献更能让 profile 显眼。
- 提交申请前一定要主动向导师要反馈——这件事难开口但极重要，而且这段经历本身就是收获：申请期的贡献与人脉可以成为下一次机会的项目背书。
- 实习期间的核心是沟通节奏：每周同步、准备好议程、透明地汇报进展与阻塞，比闷头写代码更能决定体验好坏。
- 作者在 Thanos 项目上做的是「完善 Katacoda 教程」（对应 [thanos-io/thanos#2041](https://github.com/thanos-io/thanos/issues/2041)），由 Bartek Płotka 与 Povilas Versockas 指导。
- 实习最后一天不是学习的终点：开源项目在校外继续演进，实习产出的代码只是更大项目的一部分。

## 导读

这是一篇学员视角的复盘，作者 Sonia Singla 从 Linux Foundation 的 CommunityBridge 项目（导师是 Thanos 社区的 Bartek Płotka 与 Povilas Versockas）毕业后，把申请与实习两个阶段拆成了各 5 条和 9 条可操作的建议。它的价值不在技术深度，而在于把「开源导师制」这个流程里那些没人明说、但真正决定成败的细节讲出来了：什么时候联系导师、怎么选项目、怎么要反馈、每周同步该谈什么。文章后半段还顺带给了 Thanos 的架构速览和一份她觉得有用的 Golang / Thanos 学习材料清单，对准备进入云原生开源的初学者有直接参考价值。

---

大家好，我是 Sonia 👱‍♀️，目前正在印度昌迪加尔的 Panjab 大学攻读信息技术学士学位。我已经从 Linux Foundation 的 [Community Bridge 项目](https://communitybridge.org/)顺利毕业，所在的社区是 [Thanos](https://thanos.io/)。这篇博客里，我要写下自己的经历，并给未来的 Community Bridge 实习生一些建议，帮你从实习里拿到最多收获 😻

### 每个人都有自己的旅程，这是我的👩🏻‍💻

## 申请流程：

1. 尽早开始 🕓
2. [项目选择 🤔](https://soniasingla.com/most-cb-program/#2-project-selection)
3. [设定目标/目的 🎯](https://soniasingla.com/most-cb-program/#3-set-goals)
4. [社区参与 🤝](https://soniasingla.com/most-cb-program/#4-community-engagement)
5. [主动要反馈 🙌🏻](https://soniasingla.com/most-cb-program/#5-ask-for-feedback)

申请 [Community Bridge 项目](https://communitybridge.org/)是一个需要高度参与的过程。它要求你做很多决定，并承诺投入做出贡献的努力，作为被录取的条件之一。

**1. 尽早开始 🕓：** 建议尽早启动这个流程，这样你才有时间与项目导师、维护者和其他社区成员互动。这能确保你理解组织的工作方式，并在实习真正开始时更好地适应它。

如果导师能更早、更久地认识你，他们选择你的决定就会比你在截止日期前几天才出现时更有依据。

**2. 项目选择 🤔：** [Community Bridge 项目](https://communitybridge.org/)有一份不同组织的名单，其中大多数都有你会很想参与的有趣项目。始终试着聚焦在 2–3 个项目上，而不是到处撒网。明智地选择项目。这能帮你集中精力成为那个项目的有力候选人。你需要投入努力去完成任务。这也是个很好的检验点：确认你真的想学、想投入某个特定想法。

**3. 设定目标/目的 🎯：** 一旦把项目选项缩小，就去联系导师，寻求指导、可做的任务以及适合上手的 good first issue。为你想要做的事设定一些目标，然后开始贡献。不要只做一次贡献就停下。多次贡献会让你的 profile 从其他人里凸显出来。

另外最重要的一点是：这不该是和其他申请者的竞争。带着你设定的目标，专注在自己身上，和自己的目标竞争。

**4. 社区参与 🤝：** 想更多地了解组织文化、贡献流程/沟通渠道，以及关于项目的初步讨论，与社区沟通就很重要。项目导师会是影响你实习体验的最大因素之一。因此，你应该确保你们相处得来！问他们挑实习生时看重什么。如果有每周或每月的社区会议，尽量参加，让自己跟上最新动态，有疑问就问。

如果你正在做一个新功能或 pull request，最好先在频道里提问，并详细解释你的改动，让评审过程又快又容易。

**5. 反馈 🙌🏻：** 在截止日期前，就提案或申请表征求反馈。开口要反馈可能是件难事，但它是申请流程里非常重要的一部分。如果你想知道自己哪里做得好、哪些点还需要改进，就得准备好向导师询问对你工作的反馈。

申请流程是强制性的，每个人都要努力去试一次。无论是否被录取，它都算一种赢。你在申请过程中做的贡献和建立的联系，可能成为下一次机会的项目背书，谁知道呢？😉

如果你是开源世界的新手，不要灰心。至少你已经通过这个流程开始了开源之旅，并学到了很多新东西。FOSS 的导师们是世界上最善良的人，他们总是愿意指导你、帮助你继续贡献。

***注：如果没有被录取，你随时可以申请下一轮。从错误中学习，并在下一轮改进。***

## 实习指南：

1. [与导师同步 👾](https://soniasingla.com/most-cb-program/)
2. [沟通 👋🏻](https://soniasingla.com/most-cb-program/)
3. [保持诚实 😇](https://soniasingla.com/most-cb-program/)
4. [保持好奇、挑战自己 💪🏻](https://soniasingla.com/most-cb-program/)
5. [善用导师 👤](https://soniasingla.com/most-cb-program/)
6. [管理项目 👩🏻‍💻](https://soniasingla.com/most-cb-program/)
7. [加入同期实习生的群体 👥](https://soniasingla.com/most-cb-program/)
8. [在路上享受乐趣 😉](https://soniasingla.com/most-cb-program/)
9. [说声谢谢 ❤️](https://soniasingla.com/most-cb-program/)

我在 [Thanos](https://thanos.io/) 项目上完成了实习，指导人是 [Bartek Plotka](https://www.bwplotka.dev/) 和 [Povilas Versockas](https://povilasv.me/)，我做的项目是[完善 Katacoda 教程](https://github.com/thanos-io/thanos/issues/2041)。

## Thanos：简介

[Thanos](https://github.com/thanos-io/thanos) 这个项目把你的 [Prometheus](https://prometheus.io/docs/prometheus/latest/installation/) 安装变成一个高可用、存储容量无限的指标系统。从很高的层面看，它的做法是给 Prometheus 部署一个 sidecar，把数据块上传到任意对象存储。一个 store 组件再把数据块下载回来，让它们能被一个 query 组件访问，而这个 query 组件拥有和 Prometheus 本身相同的 API。由于 API 相同，它与 [Grafana](https://grafana.com/) 配合得天衣无缝。于是不用费什么力气，你就能在 Prometheus 监控栈配置的保留期之外继续查看那些漂亮的仪表盘图表，得到一个几乎无限的时间轴，只受对象存储容量的限制。[Thanos](https://github.com/thanos-io/thanos) 还提供已存指标的降采样（downsampling）、数据点去重等等。

由于我此前完全没有 Golang 基础，我决定多学一些 Golang，同时开始做 good first issue，以便更了解 Thanos 的各个组件。

> 💡 **译注**：为什么「对象存储 + sidecar」就能绕过 Prometheus 的保留期限制？关键是 Prometheus 的本地存储以 2 小时为一个 block 落盘，block 一旦生成就是不可变的一批文件（chunks、index、meta.json）。sidecar 做的事情就是盯着这个目录，发现新 block 就原样上传到对象存储，因此不需要理解 Prometheus 的内部格式，也不会干扰本地 TSDB 的读写。查询时 Store Gateway 按时间范围和标签匹配把这些 block 的索引拉回来，Querier 再把来自多个 sidecar 与 Store Gateway 的结果合并、去重（靠 replica label 区分副本）。代价是查询要跨网络读对象存储，所以 Thanos 还会对老 block 做降采样（5 分钟、1 小时粒度）来压住大范围查询的开销。

下图是 Thanos 的数据路径：

{{< figure src="/images/posts/cncf/087-communitybridge-spotlight-get-the-most-out-of-the-communitybridge-program/01-flow.svg" caption="关键机制是 Prometheus 本地 TSDB 只保留短期数据，sidecar 把已落盘的 block 推给对象存储；查询时 Store Gateway 按需把这些 block 拉回来，Querier 汇总后仍以 Prometheus 兼容 API 暴露，所以 Grafana 的仪表盘不用改。" >}}

**以下是我找到的、确实很有帮助的在线教程清单*（非常感谢 Khyati）***：

1. <https://www.youtube.com/watch?v=YS4e4q9oBaU>
2. <https://play.golang.org/>
3. <https://gobyexample.com/>

**以下是理解 Thanos 项目时确实很有帮助的博客、教程和视频清单：**

1. https://katacoda.com/thanos/courses/thanos/1-globalview
2. https://thanos.io/getting-started.md/
3. [Thanos Introduction, PromCon 2018](https://www.youtube.com/watch?v=Fb_lYX01IX4)
4. [Thanos - Transforming Prometheus to a Global Scale in a Seven Simple Steps, GrafanaCon LA 2019](https://youtu.be/Iuo1EjCN5i4)

**1. 与导师同步 👾：** 我和导师每周开 hangout 会议，会前准备好议程，用来讨论卡住的地方、更新 pull request、讨论项目提案及其实现。向导师要反馈，也许每周一次？如果有不清楚的地方就坦白说出来，把自己正在做的事透明地同步给导师，长远来看对你很有帮助。

**2. 沟通 👋🏻：** 正如我上面提到的，与导师、同期学员以及社区其他成员保持定期沟通是最重要的事情之一。这能确保你理解组织的工作方式，并在实习真正开始时更好地适应。

我们几个 Thanos 学员发起了一项行动：把所有学员聚起来，并邀请讲者参加我们每周的电话会议，让讨论更开放、更包容、更具互动性。这里是[那个 GitHub 仓库](https://github.com/soniasingla/thanos-mentees-meeting-notes)，里面记录了所有笔记和有用材料。

**3. 保持诚实 😇：** 请诚实地说明你过去的经历、你构建或创造过什么、贡献过什么、取得过什么成就。作为开发者，跟上技术的最新趋势既令人兴奋也充满挑战。

每天都有新的语言、框架和设备吸引我们的注意力，在聚会、论坛和聊天中激起讨论。然而我们的开发者社区是由人组成的，不是由工具组成的，探索它的社会政治层面很有意思。软件工程师永远学不完，因为这个领域一直在变。我们在某些事情上永远是初学者，在另一些事情上是专家。

**4. 保持好奇、挑战自己 💪🏻：** 你会犯错，也一定要问大量问题。但你肯定会学到很多，我们本来就是这样学的，不是吗？我开始做 Thanos 时没有 Golang 经验，也不太用得惯 Docker，但我知道我可以在过程中学会。提问之前，一定要做足调研和功课。

**5. 善用导师 👤：** 我的导师 Bartek 和 Povilas 耐心地教会我如何写可读的代码、如何自动化、如何让自己写的东西清晰透明、如何使用工具并让别人更省事——这一切都是通过严格的代码评审实现的。这很棒，不是吗？

我很幸运能有他们做导师，他们不仅在技术上指导我，也展示了如何成为一个好的软件工程师和一个好人。

**6. 管理项目 👩🏻‍💻：** 是的，你听得没错！因为它是开源的，实习结束后我们仍然可以继续为项目做贡献。实习项目会成为更大项目的一部分，所以实习的最后一天不是你学习的终点。

**7. 加入同期实习生的群体 👥：** 和同期实习生以及社区里的其他人互动。这会让你的旅程更有趣、更轻松。Thanos 学员团队发起了一项行动：每周五组织一次 hangout 会议，讨论每周目标、评审博客文章、听有趣的故事、互相学习与交流。所有这些会议都对所有人开放。随着时间推移，一些其他 CNCF 项目的实习生和往届实习生也加入了会议，我们真的度过了很好的时光。

与人、与组织协作的方式有很多。鼓励拥有共同经历（Thanos）的公司之间沟通，对「为未来实习生持续提供强大支持基础」这个更大的目标真的很有帮助。

**8. 享受乐趣 😉：** 在工作中享受乐趣太重要了。创造你自己的幸福感，因为总会有快乐和沮丧的时刻。有了耐心和练习，你一定会把工作做得更好，所以让它成为你期待的事，而不只是一份责任。

**9. 说声谢谢 ❤️：** 在结束这篇帖子之前，我想花一点时间感谢我的导师 [Bartek Plotka](https://www.bwplotka.dev/) 和 [Povilas Versockas](https://povilasv.me/)。我真的很感激你们。在繁忙的日程中仍挤出时间来建议和指导他人，绝非易事！

如果没有 [Ihor Dvoretskyi](https://github.com/idvoretskyi) 和 [CNCF 社区成员](https://github.com/cncf/mentoring)的辛勤付出，这个项目永远不会完成，非常感谢你们的一切。

我还要感谢一路上帮助过我的一些人：[Ben Ye](https://github.com/yeya24)、[Harshitha Chowdary Thota](https://twitter.com/ThotaHarshitha)、[Uche Obasi](https://twitter.com/Thisisobate)、[Yash Sharma](https://twitter.com/yashrsharma44) 和 [Prem Kumar](https://twitter.com/prmsrswt)。祝贺他们成功完成项目。非常感谢你们在力所能及时提供帮助，一路给予支持与指导。这段实习期间和你们所有人共事我非常享受。谢谢。

如果我漏掉了重要细节，或者你想给这篇博客补充什么，请随时联系我。我期待听到反馈。我们就是这样学习的 🤗

## 总结

- 这篇文章讲的是开源导师制的**流程性技巧**，而不是技术内容。最可复用的三条是：提前联系导师、聚焦少数项目、主动要反馈。这三条的共同点是都在「证明自己」之前先建立信息对称。
- 作者反复强调「这不是和他人的竞争」，这句在实践中很关键：CommunityBridge / GSoC 这类项目按项目录取，你在自己选的项目上做到足够好即可，横向比较其他申请者只会分散精力。
- Thanos 的架构描述值得单独记住：sidecar 上传 block → 对象存储 → Store Gateway 回读 → Querier 以 Prometheus 兼容 API 暴露。理解「API 兼容」这一点，就理解了为什么 Grafana 仪表盘无需改动。
- 一个容易忽略的点：作者做的是**教程**（Katacoda）而非核心代码。这说明入门贡献不一定要改引擎代码，文档、教程、可复现实验环境同样是被需要的工作，而且对新人更友好。
- 文中的时间信息属于 2020 年：CommunityBridge 后来更名为 LFX Mentorship，文中链接与项目名称反映的是当时的形态，按现在的项目页面为准。
