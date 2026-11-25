# 上海新贡献者工作坊

> 原文标题：New Contributor Workshop Shanghai
> 原文链接：https://kubernetes.io/blog/2018/12/05/new-contributor-workshop-shanghai/
> 发布日期：2018-12-05

---

## 核心要点

- 这是 Kubernetes 新贡献者峰会（New Contributor Summit）**首次在中国举办**，作为首届 KubeCon 中国站的一部分，**51 名学员**参加。
- 这是继哥本哈根之后第二届新贡献者工作坊（NCW），因受众原因采用**中英双语**，CNCF 赞助同声传译，双语团队成员还翻译了全部幻灯片。
- 课程按贡献路径串联：先讲「去哪儿贡献」，再介绍 SIG 体系与仓库结构，请 Docs 与 Test Infrastructure 的讲者做专题，最后在 `contributor-playground` 仓库上实操提 issue、建 PR、批 PR。
- 实操在 [`contributor-playground`](https://github.com/kubernetes-sigs/contributor-playground) 上进行，它改装了 Prow 与 Tide 自动化、沿用真实的 Owners 文件，让学员在不干扰正常开发的前提下体验真实仓库机制。
- 从中国参与 Kubernetes 开发的两道坎是「Great Firewall」与语言障碍，再叠加国内开源商业模式不成熟、员工投入开源的时间有限。
- SIG Contributor Experience 将继续在后续各站 KubeCon（西雅图、巴塞罗那、2019 年 6 月回到上海）举办 NCW。

## 导读

这是一篇活动复盘：Kubernetes 的新贡献者工作坊第一次落地中国，作者们记录了它为什么办、怎么办、学员卡在哪里、以及学员们的反馈。文章一半是课程结构说明——从「决定去哪儿贡献」到实操提 PR 的完整路径；一半是社区观察——为什么中国的工程师想参与却难起步。如果你正打算第一次给 Kubernetes 提 PR，或者想在自己所在的城市复制一场类似的活动，这篇能给出可照抄的课程骨架和几个真实的阻力点。

---

KubeCon 上海新贡献者峰会的参会者。摄影：Jerry Zhang

我们最近在中国完成了第一场新贡献者峰会，这也是中国首届 KubeCon 的一部分。看到这么多中国与亚洲的开发者（还有少数从世界各地赶来的朋友）对成为贡献者感兴趣，令人非常振奋。在整整一天的课程里，他们了解了如何、为什么、以及在哪儿为 Kubernetes 做贡献，创建了 pull request，参加了现有贡献者的圆桌讨论，并完成了 CLA 签署。

这是我们第二场新贡献者工作坊（New Contributor Workshop，NCW），建立在 SIG Contributor Experience 成员在哥本哈根创建并主持的那一场之上。出于受众的考虑，本次活动以中英双语进行，用上了 CNCF 赞助的优质同声传译服务。同样地，NCW 团队也由社区里说英语和说中文的成员共同组成：Yang Li、XiangPeng Zhao、Puja Abbassi、Noah Abrahams、Tim Pepper、Zach Corleissen、Sen Lu 和 Josh Berkus。除了授课和辅导学员，团队中的双语成员还把全部幻灯片翻译成了中文。共有 51 名学员参加。

Noah Abrahams 在讲解 Kubernetes 的沟通渠道。摄影：Jerry Zhang

NCW 会带参与者走完为 Kubernetes 做贡献的各个阶段，从「决定去哪儿贡献」开始，然后是 SIG 体系与仓库结构的介绍。我们还请来 Docs 和 Test Infrastructure 的「客座讲者」，讲解在这些领域的贡献方式。最后以实操练习收尾：提交 issue，以及创建和批准 PR。

这些实操练习使用一个叫 [contributor playground](https://github.com/kubernetes-sigs/contributor-playground) 的仓库，它由 SIG Contributor Experience 创建，专门给新贡献者在一个 Kubernetes 仓库上试用各种操作。它改装了 Prow 与 Tide 的自动化，并像真实仓库那样使用 Owners 文件。这样学员就能在不干扰正常开发的情况下，学会我们仓库的贡献机制是怎么运转的。

Yang Li 在讲如何让你的 PR 得到评审。摄影：Josh Berkus

「Great Firewall」和语言障碍，都让从中国为 Kubernetes 做贡献变得不那么直接。更进一步说，由于开源商业模式在中国尚不成熟，员工能投入开源项目的时间是有限的。

中国的工程师渴望参与 Kubernetes 的开发，但 Kubernetes 是如此庞大的项目，其中很多人不知道从哪里入手。借这场工作坊，我们希望帮助那些想贡献的人——无论他们是想修掉自己遇到的 bug、改进或本地化文档，还是工作中需要与 Kubernetes 打交道。我们很高兴看到过去几年里越来越多的中国贡献者加入社区，也希望未来能看到更多。

「我参与 Kubernetes 社区大约三年了，」XiangPeng Zhao 说。「在社区里，我注意到越来越多的中国开发者对为 Kubernetes 做贡献表现出兴趣。然而，要为这样一个项目开始贡献并不容易。我尽力帮助在社区里遇到的那些人，但我想仍有一些新贡献者在遇到困难、不知道去哪儿求助时就离开了社区。幸运的是，社区在 KubeCon 哥本哈根发起了 NCW，又在 KubeCon 上海办了第二场。被 Josh Berkus 邀请来协助组织这场工作坊，我非常兴奋。工作坊期间，我见到了社区里的朋友本人，在练习中辅导了参会者，等等。所有这些对我来说都是难忘的经历。作为一名已有多年贡献经验的贡献者，我也学到了很多。我真希望几年前刚开始为 Kubernetes 做贡献时，能参加过这样一场工作坊。」

贡献者圆桌。摄影：Jerry Zhang

工作坊以一场现有贡献者的圆桌讨论收尾，嘉宾包括 Lucas Käldström、Janet Kuo、Da Ma、Pengfei Ni、Zefeng Wang 和 Chao Xu。这场圆桌的目的，是让新老贡献者都能看到幕后的样子——来自中国和世界各地最活跃的一批贡献者与维护者，他们的日常是什么样的。嘉宾们谈了贡献者之旅该从哪儿开始，也谈了如何与评审者和维护者互动。他们进一步讨论了从中国参与贡献的主要问题，并向参会者展望了后续 Kubernetes 版本中值得期待的特性。

工作坊结束后，Xiang Peng Zhao 通过微信和 Twitter 与一些参会者聊了他们的体验。他们很高兴参加了 NCW，也就如何改进工作坊提了一些建议。一位叫 Mohammad 的参会者说：「我在工作坊上过得很愉快，也学到了很多关于 k8s 贡献者完整流程的东西。」另一位参会者 Jie Jia 说：「工作坊很棒。它系统地讲解了如何为 Kubernetes 做贡献。即使参会者此前对此一无所知，也能理解这个流程。对已经是贡献者的人来说，他们也能学到新东西。此外，我还在工作坊里交到了来自中国国内外的朋友。太棒了！」

SIG Contributor Experience 将继续在后续每一站 KubeCon 举办新贡献者工作坊，包括西雅图、巴塞罗那，以及 2019 年 6 月回到上海。如果你今年没能报上，就在未来的 KubeCon 报名一场。另外，当你遇到 NCW 的参会者时，记得欢迎他们加入社区。

> 💡 **译注**：为什么这场工作坊要用「双语 + 同声传译 + 翻译全部幻灯片」这么高的成本来做？因为 NCW 的目标不是讲清概念，而是让学员当场把 CLA 签完、把第一个 PR 提出来——这类操作型课程完全依赖实时反馈，语言一旦成为瓶颈，学员就会在「不知道去哪儿求助」的那一步流失。文章里 XiangPeng Zhao 那段话点出了真实痛点：社区并不缺愿意帮忙的人，缺的是「新人能在卡住的那一刻找到人」的机制。这也是为什么工作坊刻意把 Docs 和 Test Infrastructure 这两个低门槛领域单独拿出来讲——它们是新人最容易产出第一个被合并 PR 的入口。

链接：

- 幻灯片英文版：[PDF](https://gist.github.com/jberkus/889be25c234b01761ce44eccff816380#file-kubernetes-shanghai-english-pdf) 或[带讲者备注的 Google Docs](https://docs.google.com/presentation/d/1l5f_iAFsKg50LFq3N80KbZKUIEL_tyCaUoWPzSxColo/edit?usp=sharing)
- 幻灯片中文版：[PDF](https://gist.github.com/jberkus/889be25c234b01761ce44eccff816380#file-kubernetes-shanghai-cihinese-pdf)
- [Contributor playground](https://github.com/kubernetes-sigs/contributor-playground)

---

## 总结

- NCW 的课程骨架是可复用的：先讲「去哪儿贡献」，再讲 SIG 与仓库结构，然后请 Docs / Test Infrastructure 做专题，最后在沙箱仓库里实操提 issue 与 PR。
- 实操能安全进行的关键是 `contributor-playground` 这个仓库：它复刻了 Prow、Tide 与 Owners 文件的真实机制，但不会干扰生产开发。
- 语言与网络是这次活动专门解决的现实约束：双语授课、CNCF 同传、幻灯片全量翻译，都是为了不让学员在操作环节掉队。
- 51 人的规模说明需求真实存在，而「不知道从哪儿开始」仍是新人流失的主要原因——圆桌与辅导的意义在于把求助路径显式化。
- 这场活动不是一次性的：SIG Contributor Experience 承诺在后续每站 KubeCon 举办 NCW，包括 2019 年 6 月回到上海。
- 一句话概括：社区给新人的最大帮助不是文档，而是一条有人在旁边扶着的、从零到第一个合并 PR 的路径。
