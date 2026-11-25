# 从学员到导师：我的 LFX Mentorship 之旅

> 原文标题：From mentee to mentor: my journey through LFX mentorship
> 原文链接：https://www.cncf.io/blog/2023/07/11/from-mentee-to-mentor-my-journey-through-lfx-mentorship/
> 发布日期：2023-07-11
> 原文作者：Asmit Malakannawar

---

## 核心要点

- LFX Mentorship 是 Linux Foundation 旗下为期 **12 周**的项目制导师计划，申请要交简历 + cover letter，但**只交这两样几乎必被刷**——作者 2021 年申 CNCF Buildpacks 时就栽在这里。
- 作者的翻盘动作是「提前动手」：申请期就先用 Figma 做出 ORAS 网站原型，并持续和导师 Feynman Zhou 沟通，把等待期变成参与期。
- 项目本身是把 ORAS 官网从 MkDocs 迁到 **Docusaurus** 全新重做，新站于 2023 年 4 月 26 日上线 oras.land。
- 整个学期作者提了 **13 个 PR**，其中 **11 个**被合并，2 个仍在 review；随后社区投票通过提名，他成为 oras-www 这个子项目的 owner。
- 下一学期他身份反转，成为 LFX 夏季学期的**导师**，带两个方向：ORAS Artifact Explorer 门户，以及文档结构改版。

## 导读

这是一篇经验帖，回答的是「怎么把开源参与从提交 PR 提升到能主导一个子项目」这个问题。作者把过程拆成可复制的动作：申请前先自评技能匹配度、申请期就产出设计原型、等待期持续参与而不是等着被通知、拿到项目后把 PR 做密。文末那段「别只等着被教」的建议，是他从被拒到成为导师之后给出的，比一般的申请攻略更有分量。

下图是这条路径的时间线，两次转折点都在「先动手、再申请」：

{{< figure src="/images/posts/cncf/451-from-mentee-to-mentor-my-journey-through-lfx-mentorship/01-journey.svg"
    caption="从 2021 年被拒到 2023 年夏季成为导师：关键不在申请表写得多好，而在申请前已交付原型、学期内把 PR 做密，最后身份自然从贡献者变成 owner、再变成导师。" >}}

---

你已经在积极参与开源，并想让参与程度再上一个台阶？可以参加 LFX Mentorship 项目。通过 LFX Mentorship，我找到了一位愿意支持我的导师和一个社区，他们帮我跨过了这些障碍，达成了自己的开源目标。本文想分享我从学员（mentee）成长为导师（mentor）的个人经历，以及一路学到的东西。

让我们一起看看 LFX Mentorship 的力量，看看它如何把你的开源愿望变成现实！

## 什么是 LFX Mentorship 项目，怎么申请？

[LFX Mentorship 项目](https://mentorship.lfx.linuxfoundation.org/)是一个为期 12 周的专项计划，旨在把有志贡献者与开源社区里有经验的导师连接起来。项目通过为学员提供指导、支持与有价值的洞察，促进个人与职业成长。

关于该项目的更多信息，见 [LFX Mentorship 文档](https://docs.linuxfoundation.org/lfx/mentorship)。

在 LFX 春季学期，我做的是 [CNCF – ORAS：开发 ORAS 网站](https://mentorship.lfx.linuxfoundation.org/project/7f633ade-64f5-477c-bcbe-7b6693329c63)，后文会细讲。

## 了解了项目，那怎么申请？

申请这个项目很直接。先创建一个 LFX Mentee 账户，然后申请平台上列出的项目。申请流程要求提交一份简历和一封 cover letter。但要注意，事情并不止于此。很多学生就在这里犯了错。

我当初就犯了这个天真的错误：只交了简历和一封三页的 cover letter 讲我的想法。2021 年我第一次了解到 LFX Mentorship 时，兴冲冲地申请了 [CNCF Buildpacks](https://buildpacks.io/) 项目。我提的方案是做[特性对比页的 Web 改版](https://mentorship.lfx.linuxfoundation.org/project/386ea576-b9a6-4fad-b76d-f954daefbf1f)，也就是用 Hugo 做一个 features 页面。我开始学静态站点生成器，希望能带来正面影响。结果那次申请没有通过。不过我收到了导师很有价值、很详细的反馈，这激励我按这些指导继续打磨自己的技能与知识。

## 我的经验与背景

在申请 LFX Mentorship 之前，先问自己几个关键问题：你有哪些技能？它们与项目要求匹配吗？这个社区是否友善支持？**至少具备所需技能的一半**是至关重要的，剩下的可以在参与项目的过程中学。评估自己的准备程度，选一个与能力匹配、同时留有成长空间的项目。

结束 GSoC'22 和 GSoD'22 之后，我对下一步很确定。作为一名具备较强 UI/UX 能力的中级前端开发者，我开始在 LFX 春季学期里找涉及网站重设计或从零搭建的项目。搜索过程中我看到了 [CNCF：ORAS 项目](https://github.com/oras-project)，它看起来和我的技能完美契合。ORAS 是处理 OCI Artifact 的事实标准工具。

## 参与项目

一旦定下要做哪个项目，我立刻开始翻项目仓库，并主动与导师互动。我很幸运，这个项目的导师是 [Feynman Zhou](https://github.com/feynmanzhou)，没有比他更好的引路人了。从申请期到学期结束，Feynman 在每一步都支持我。

前面说过，很多学生犯的错误是只交简历和 cover letter。为了让自己成为更有竞争力的候选人，我多做了一步：开始用 Figma 给网站做[粗略设计](https://www.figma.com/file/ZbgoDaxiQxizKvgjSbJlA6/ORAS-Concept?type=design&node-id=0%3A1&t=5eythpu7HaXRaY67-1)。虽然这不是任务要求，但它成了我提升设计能力、尽可能展示自己能力的动力。

Feynman 非常认可我在参与项目和做设计上投入的努力。

> 💡 **译注**：为什么「申请期就交原型」有效？Mentorship 的筛选本质上是在有限的导师时间里赌一个人能不能交付。简历说明「你会什么」，而一个和项目仓库对得上的 Figma 原型说明「你已经知道这个项目要做什么、并且现在就动手了」——后者才是导师真正想降低的风险。这也是为什么作者强调等待期不是空档，而是展示期。

吸取了上次被拒的教训，我明白等待期其实是主动参与的机会。我把自己的情况和 Feynman 讨论后，决定把重点放在提升设计能力、以及做其他项目页面上。这种主动的姿态不仅让我作为贡献者成长，也向社区展示了我的投入。结果，我被选为 ORAS 项目的学员！

## 关于项目

我项目的重点是为 ORAS 项目开发一个新网站。旧网站是用 MKDocs 建的，新网站则用 [Docusaurus](https://docusaurus.io/) 做了完全重新设计的界面。主要目标是为新老贡献者提供一个易用的平台，帮助他们理解 ORAS CLI 以及这个乐于助人的社区。通过简化开发者体验，新网站希望鼓励更多人参与项目。

因为我的项目是从零做一个网站，我立刻投入按导师建议打磨 Figma 设计。设计了一周之后，我开始用 Docusaurus 开发。

由于旧网站是基于 Mkdocs 的，我无法直接在它上面工作。于是我在自己的账号下建了一个新项目，开始做一个概念验证（proof of concept）。基本布局就位后，就该让站点上线了！

为了把改动合进主仓库，我提交了一个 [pull request](https://github.com/oras-project/oras-www/pull/146)。又做了若干更新与改进之后，官方的新 [ORAS 网站](https://oras.land/)于 4 月 26 日上线。看到自己的努力汇聚成形、并把更新后的网站分享给社区，那一刻很有成就感。

更棒的是，我的导师在 Twitter 上分享了我的项目！看到自己的工作被认可、触达更广的受众，非常激动。

> 新的 ORAS 网站上线了 <https://t.co/aJET4iJFzc>！这项出色的工作来自我的 LFX 学员 [@asmitbm](https://twitter.com/asmitbm?ref_src=twsrc%5Etfw)。
>
> —— Feynman Zhou (@FeynmanZhou) [2023 年 4 月 28 日](https://twitter.com/FeynmanZhou/status/1651997624852152325?ref_src=twsrc%5Etfw)

接下来几个月，我继续完善网站：加新功能、改进设计、修掉出现的问题。整个导师期里，我一共提了 [13 个 pull request](https://github.com/oras-project/oras-www/pulls?q=is%3Apr+author%3Aasmitbm)。其中 11 个成功合入项目，2 个仍在 review。

看到我持续的进展，导师建议我成为 ORAS 网站项目的维护者。社区对我的[提名](https://github.com/oras-project/oras-www/pull/181)投票通过，我成了这个子项目的 owner。这个机会让我承担起更重要的角色，继续为项目的发展与成功做贡献。

不过，旅程并没有在这里结束……

## 成为导师

由于网站完全是新的，我的导师提了一个令人兴奋的想法：做一个 ORAS Artifact Explorer 门户。此外，文档结构也需要改版。为了推进这两个项目，我有幸成为了 LFX 夏季学期的导师！对我来说，这是继续为项目成长做贡献的绝佳机会。

## 结语

从设计与开发网站，到成为活跃的维护者，参与 ORAS 项目的机会让我展示了自己的技能、为一个有意义的开源项目做出贡献，也扩展了自己在这个领域的知识。

这段经历让我认识到自我评估、坚持，以及一个支持性社区的价值。对任何考虑申请 LFX Mentorship 的人，我的建议很简单：与社区互动，尽早联系导师，用主动行动展示你的能力。不要指望每一步都有人手把手带，而要靠主动与自驱来展示自己。

不要害怕提问、寻求指导、分享想法。记住，这个项目不只是被指导，也是在为项目做出实际贡献、带来改变。

**感谢阅读，祝一切顺利！😄**

---

## 总结

- **申请不是交材料，是提前开工**：作者第一次只交简历 + cover letter 被拒，第二次在申请期就产出 Figma 原型并持续与导师沟通，才入选。
- **技能匹配度按 50% 划**：至少一半技能对口就值得申请，其余在贡献过程中补齐；完全不匹配的项目靠热情撑不过 12 周。
- **等待期是免费的展示窗口**：从投递到通知之间继续做页面、改设计，比在通知邮件里等结果更能改变结论。
- **产出会被折算成身份**：13 个 PR、11 个合并，换来社区投票通过的子项目 owner 提名——维护者身份是贡献密度的自然结果，不是申请来的头衔。
- **导师角色是同一套动作的复用**：当上导师后带的是 Artifact Explorer 门户和文档改版，仍是「先做出原型、再拉人一起做」的路子。
- 一句话概括：在 LFX 这类项目里，决定成败的不是你写了多少行申请材料，而是你在申请前后已经为项目做了什么。
