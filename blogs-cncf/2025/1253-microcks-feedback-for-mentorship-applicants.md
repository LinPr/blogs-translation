# Microcks 给 LFX 导师制申请者的反馈：从 120 份申请里看到的五条建议

> 原文标题：Microcks feedback for mentorship applicants!
> 原文链接：https://www.cncf.io/blog/2025/07/30/microcks-feedback-for-mentorship-applicants/
> 发布日期：2025-07-30

---

## 核心要点

- Microcks 入选 LFX Mentorship 计划，一口气开出 7 个项目，最终迎来 7 位学员；7 个项目一共收到 120 份申请。
- 竞争最激烈的是 Microcks CLI 改进项目：单个项目收到 40 份申请，占比三分之一，只有 2 位 maintainer 参与筛选。
- 落选者最常问的问题是「我该怎么改」，于是作者把评审时的判断标准写成了这篇文章，而不是让反馈停留在私信里。
- 五条建议都指向同一件事：把「我很有热情」变成「你已经能证明自己在这个项目里做过事」——提前参与、理解开源文化、材料完整、会 Git、站在评审者角度改写申请。
- 明确的减分项：没有 GitHub 账号、跨材料姓名不一致、不看上下文乱开 issue、群发式 @ maintainer 求派活。

## 导读

开源导师制（mentorship）的申请季有个固定现象：几百份申请涌进来，最后只有个位数的人被选中，剩下的人几乎拿不到任何解释。Microcks 这次就是这样一个案例——7 个项目、120 份申请，其中 40 份挤在同一个项目上。两位 maintainer 筛完之后，被拒的申请者纷纷来问「我差在哪」，于是有了这篇复盘。它不谈情怀，只讲评审桌上的实际操作：什么样的申请一眼就能过、什么样的申请会立刻被划掉。

---

我们很高兴地宣布，[Microcks](https://www.linkedin.com/company/microcks/) 已被 [LFX Mentorship 计划接纳，共 7 个项目](https://www.linkedin.com/feed/update/urn:li:activity:7295105607424987136/)！这是一个极好的机会：既能加强贡献与协作，也能帮助培养未来的开源领导者，壮大 [Cloud Native Computing Foundation（CNCF）](https://www.linkedin.com/company/cloud-native-computing-foundation/) / [The Linux Foundation](https://www.linkedin.com/company/the-linux-foundation/) 的社区。

借着这个里程碑，我们欢迎 [7 位 LFX 学员](https://www.linkedin.com/feed/update/urn:li:activity:7302340683829268480)加入 Microcks 社区。他们将按[开源的方式](https://www.theopensourceway.org/)贡献，推进 Microcks 的 API mock 与测试能力。项目细节可以在这里查看：[LFX Mentorship Projects](https://mentorship.lfx.linuxfoundation.org/#projects_all)。

### 挑战：从 120 份申请里选出学员

LFX 导师制总会给开源社区带来一阵兴奋。新贡献者涌进来，急着证明自己、做出贡献，并且（希望）拿到一个名额。这种热情非常好！

对 Microcks 来说，我们 7 个项目一共收到 120 份申请，其中单个聚焦 Microcks CLI 改进的项目就有 40 份，比例相当惊人。对两位 maintainer 而言，筛选过程既漫长又艰难，因为我们要保证公平，并为每个项目挑出最合适的人。

筛选结束后，不少没被选中的申请者主动联系，询问对自己申请书的反馈，以及未来怎样才能提高入选概率。

这篇文章就是我们基于这段经历给出的指导。我们也欢迎不同的视角和建议，帮助未来的学员把申请做得更好。

### 学员申请成功的关键要点

### 1. 尽早参与项目 🚀

一个申请者能拿到的最大优势之一，是在导师制申请开放之前就已经参与项目。提前参与能让你：

- 在社区里获得可见度。
- 展示你对这个项目的动机。
- 展示你协作与贡献的能力。
- 证明你愿意学习开源的工作方式。

不过，这不意味着你应该急着乱开 issue、在没有上下文的情况下提交 PR，或者过度地 @ maintainer。刷存在感不会提高你的概率！更可取的是有思考的做法：

- 开有意义的 issue，并主动邀请讨论与协作。
- 在提 PR 之前先参与讨论。
- 理解项目的需求，找出真正有效的贡献方式。

我们的朋友 [Lukasz Gornicki](https://www.linkedin.com/in/lukasz-gornicki-a621914/) 就这个话题、以及新贡献者最常提的一个请求，写过一段[很到位的分享](https://www.linkedin.com/posts/lukasz-gornicki-a621914_ive-seen-this-like-100s-of-times-and-yet-activity-7295834558405431298-o7JP)：「请把这个 issue 分配给我……」——这句话正好说明了上面那些点 😎

> 💡 **译注**：为什么「请把这个 issue 分配给我」是反模式？因为在 maintainer 眼里，分配 issue 意味着「我已经相信你能把它做完」，而信任只能来自你此前在项目里留下的痕迹。这句话把判断成本全部推给了对方，还暗示你要的是任务而不是问题。更有用的替代写法是先复现问题、贴出你的排查过程，然后说「我打算这样改，如果你同意我就提 PR」——评审者只需点头，而不是替你决定该不该开始。

### 2. 理解开源文化与原则

开源不只是代码，它关乎协作、透明和持续学习。如果你刚接触开源，花点时间理解它的核心原则。

一个不错的起点是 [Red Hat](https://www.linkedin.com/company/red-hat/) 的这篇文章：[Open Source Culture: 9 Core Principles and Values](https://www.redhat.com/en/blog/open-source-culture-9-core-principles-and-values#:~:text=Open%20source%20has%20long%20held,based%20on%20quality%20and%20impact)。也可以看 CNCF 的这篇：[Do you want to start contributing to open source and need help figuring out where to begin](https://contribute.cncf.io/contributors/getting-started/)？

### 3. 让导师容易审阅你的申请

导师要看成百上千份申请，所以把材料写清楚、写完整至关重要。几条关键建议：

- 一定附上你的 GitHub 主页。大多数开源项目托管在 GitHub 上，没有 GitHub 账号是明显的减分项。
- 提供过往贡献或相关经验的链接。
- 写上所有相关的社交账号（LinkedIn、Bluesky、X 等），方便导师多了解你。
- 在所有材料（cover letter、简历等）里使用一致的姓名。当姓名和标识对不上、或在某些材料里干脆省略时，追踪申请会比想象中困难得多！

### 4. 掌握 GitHub（至少基础）

[Git](https://git-scm.com/) 是开源里的基础技能。如果你申请的是技术类导师项目，很可能会天天用 Git。你不需要成为 Git 专家，但基础理解会让你与众不同。

- 学会 fork 仓库、创建分支、提交改动、发起 pull request。
- 熟悉 rebase 和解决 merge conflict。
- 找一些免费的 Git 资料来提升。

即便作为 maintainer，我也每天都在学 Git！如果你是 Git 新手，别担心，只要表现出你愿意学就好。

**5. 让申请更有针对性，站在评审者的角度**

开源导师项目的申请通常刻意留得比较开放，让候选人自己提供他认为最相关的信息。这意味着让申请脱颖而出，是你自己的责任。

一个很好用的经验法则是换位思考：

- 什么才能让他们相信你是合适的人选？
- 你有没有展示出自己的热情、技能和贡献能力？
- 你有没有让他们更容易评估你的经验和潜力？

### 最后的话

申请 [LFX](https://lfx.linuxfoundation.org/tools/mentorship/) 这样的开源导师计划（甚至 [Google Summer of Code](https://summerofcode.withgoogle.com/)）是成长为开发者、参与有影响力项目的绝佳机会。但竞争很激烈，一份扎实、准备充分的申请可能就是全部差别。

通过提前参与、理解开源文化、优化申请材料、掌握 Git 这类基础工具，你可以显著提高被选中的概率。

这次没被选中的同学也不要气馁！继续贡献、继续学习、继续在开源里建立关系，属于你的机会会来的 🙌

希望这些经验能帮到未来的学员。你还有别的建议或想法？欢迎在评论里分享！

祝所有未来的申请者好运！🚀

---

## 总结

- **提前参与是最高杠杆的一步**：它同时解决「社区可见度」和「能力证明」两个问题，而这两点正是评审时最难伪造的信息。
- **材料完整度决定评审成本**：GitHub 链接、贡献记录、社交账号、一致的姓名——缺一项，评审就要多花几分钟确认你是谁，而这几分钟往往就是被划掉的原因。
- **社区礼仪本身就是考核项**：乱开 issue、无上下文的 PR、群发 @ maintainer，会被当成「不理解开源协作」的直接证据。
- **不要把开放式的申请表当成负担**：留白是给你组织论据的空间，按「评审者想知道什么」来排段落，比按时间顺序罗列经历有效。
- **落选不是终点**：文章最后强调继续贡献与建立关系，因为导师制看的是长期轨迹，不是单次文书质量。
