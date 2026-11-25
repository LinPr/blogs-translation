# 读懂文档这件小事：一位 SIG Docs 新贡献者的十条观察

> 原文标题：Grokkin' the Docs
> 原文链接：https://kubernetes.io/blog/2019/11/05/grokkin-the-docs/
> 发布日期：2019-11-05

---

## 核心要点

- 作者 2019 年 8 月才开始参与 SIG Docs，她把自己头三个月的挫败逐条记下来，形成 **10 条观察**，从 fork 工作流一直讲到评审门槛。
- 最大的坑在入门页：**Start contributing** 页教人用 GitHub UI 提 PR，却没提 Kubernetes 组织要求 squash commit——结果只能用命令行把 PR 拉回本地重做。
- 两份贡献指南（[代码版](https://github.com/kubernetes/community/tree/master/contributors/guide)与[文档版](https://kubernetes.io/docs/contribute/)）对同一件事给出**互相冲突**的 GitHub 工作流，新贡献者不知道该信哪个。
- 评审不是「路过看一眼」：SIG Docs 的评审者会检查 commit message、语法、对非母语读者是否友好、渲染是否正确、技术是否准确，一个大 PR 从提交到批准可能耗**数周**。
- 人力是硬约束：2019 年文档有 **750 多页**、累计 **5300 万**次独立页面浏览（来自 229 个国家）、`kubernetes/website` 仓库积压 **470** 个 open issue，而真正受过技术写作训练的人只有一小撮。

## 导读

这不是一篇产品公告，而是一份「新人生存报告」。作者有 22 年开发与技术写作经验，却在 Kubernetes 的文档贡献流程里连续踩坑，于是把踩过的坑按观察编号写了出来。它有价值的地方在于：每一条抱怨后面几乎都跟着一个具体、可执行的改进动作，并且她真的去改了文档。读完你会知道在一个大型开源项目里提第一个 PR 会遇到什么、评审为什么慢、以及为什么「技术写作比写代码更吃综合能力」这句话并不夸张。

---

## 引言——一位 SIG Docs 新贡献者的观察

我从 2019 年 8 月开始为 SIG Docs 社区做贡献。有时我觉得自己像是一个身处陌生国度的异乡人，正在适应一个新社区：研究它的组织结构、理解贡献者之间的相处方式、学新的功课、把新的行话装进脑子。我既是观察者，也是贡献者。

*（原文此处给出 Merriam Webster 在线词典对 “grok” 的定义。）*

> 💡 **译注**：标题里的 grok 出自海因莱因的小说《异乡异客》，意思是「理解到融为一体的程度」，远不止「读懂」。作者用它做标题是自嘲：三个月过去，她仍然没有完全 grok SIG Docs 这个社区——这也正是全文的基调，写的不是文档本身，而是**围绕文档运转的那套人和流程**。

## 观察一：把 *Contribute* 页面读完！

我以前给 OpenStack、OPNFV 和 Acumos 贡献过代码和文档，所以以为给 Kubernetes 文档做贡献也是一回事。我错了。我本该**通读**[向 Kubernetes 文档做贡献](https://kubernetes.io/docs/contribute/)这一组页面，而不是快速扫一眼。

我对 git/gerrit 工作流非常熟悉。用那套工具时，贡献者克隆 `master` 仓库，然后在本地建分支。Kubernetes 用的是另一种方式，叫 *Fork and Pull*：每位贡献者先 `fork` 主仓库，把工作推到自己的 fork，再创建 pull request。我照着 **Start contributing** 页面里 [Submit a pull request](https://kubernetes.io/docs/contribute/start/#submit-a-pull-request) 一节的说明，提了一个简单的 PR。这一节讲的是如何用 GitHub UI 修改文档。我从中了解到：这种方式适合「一个 commit 就能改完」的改动；可一旦你需要对 PR 做后续更新，它就变得很麻烦。用 GitHub UI 每改一次，GitHub 就会新建一个 commit，而 Kubernetes 的 GitHub 组织要求把 commit squash 掉。**Start contributing** 页面压根没提 squash commit 这回事，于是我只好去翻 GitHub 和 git 的文档。我没法在 GitHub UI 里 squash，只能本地 `git fetch` 和 `git checkout` 把这个 PR 拉下来，用命令行 squash，再推上去。如果 **Start contributing** 页面提过 squash commit，我一开始就会从本地克隆开始干，而不是用 GitHub UI。

> 💡 **译注**：为什么 Kubernetes 一定要 squash？因为项目用 GitHub 的 `lgtm` / `approve` 标签做门禁，合并策略是保留主干线性历史。一个 PR 里塞十几个「修个错别字」「再试一次」的 commit，会让 `git log` 和后续的 cherry-pick、回溯定位全部失效。对贡献者来说，这个约束的直接后果是：**用 GitHub 网页版改文档，几乎必然要返工**。

## 观察二：开口问人

在做最初几个 PR 时，我有两个疑问：怎么从本地克隆干活，以及怎么让我的 fork 跟 `upstream master` 保持同步。我没去 [Kubernetes Slack](http://slack.k8s.io/) 的 #sig-docs 频道问，而是转去搜互联网。我用错了更新 fork 的流程，于是不得不对自己的 PR 做 `git rebase`，结果一塌糊涂。最后我关掉那些 PR，重新提了新的。等我在 #sig-docs 频道求助时，贡献者们贴出了有用的链接、我的本地 git config 应该长什么样、以及该跑的完整 git 命令清单。他们用的流程和 **Intermediate contributing** 页面里写的并不一样。如果我当初直接问该用哪套 GitHub 工作流，能省下大把时间。**社区知识被记录下来的越多，新贡献者就能越快产出。**

## 观察三：别让互相矛盾的信息毁掉你的一天

Kubernetes 社区有一份面向[代码](https://github.com/kubernetes/community/tree/master/contributors/guide)的贡献者指南，还有另一份面向[文档](https://kubernetes.io/docs/contribute/)的指南。两份指南在同一件事上给出了互相冲突的信息。举例来说，SIG Docs 的 GitHub 流程建议基于 `upstream/master` 创建本地分支；而 [Kubernetes Community Contributor Guide](https://github.com/kubernetes/community/blob/master/contributors/guide/github-workflow.md) 主张先从 upstream 更新自己的 fork，再基于 fork 创建本地分支。新贡献者该照哪个做？这两套流程可以互换吗？遇到这类冲突，最好的提问去处是 #sig-docs 或 #sig-contribex 频道。我在 #sig-contribex 频道问了 GitHub 工作流的疑问，@cblecker 给了一份极其详细的答复，我据此更新了 **Intermediate contributing** 页面。

## 观察四：信息可能是散落的

对大型开源项目来说，信息散落在各个仓库、或在多个仓库之间重复，是很常见的。有时是各小组各自为战、信息不互通；有时是某个人转去做别的项目，却没把手上的专门知识交接出去。文档缺口确实存在，而且可能因为优先级更高的杂事永远补不上。于是新贡献者连「会议在哪开」这种基本信息都可能找不到。

参加 SIG Docs 会议是参与进来的好办法。然而人们一直很难找到会议链接。大多数新贡献者在 #sig-docs 频道里问，而我决定自己在文档里找。这需要在多个页面之间点好几下。**有多少新贡献者是因为找不到会议信息而错过了会议？**

> 💡 **译注**：这条观察后来催生了 Kubernetes 社区一个沿用到今天的惯例：每个 SIG 的 `README.md` 顶部必须写明例会时间、时区、Zoom/Meet 链接与会议纪要归档位置。原因就在这里——会议信息如果只存在于日历邀请或某个人脑子里的书签，它对新人就等于不存在。

## 观察五：耐心是一种美德

一个较大的 PR，贡献者可能要等上几天才能拿到反馈；从提交到最终批准，耗时可能是数周而不是数天。原因有两个：一、大多数评审者是**兼职**做 SIG Docs 的；二、评审者希望给出有意义的评审。SIG Docs 里不存在「路过式评审」！评审者会检查这些内容：

- commit message 和 PR 描述是否充分说明了这次改动？
- PR 是否遵守了风格指南和内容指南？

  - 整体上，语法和标点是否正确？
  - 内容是否清晰、简洁，并且对非母语读者友好？
  - 内容在风格上是否与文档其余部分一致？
  - 内容的行文逻辑是否说得通？
  - 有没有可以改进的地方，比如改用某个 Hugo shortcode？
  - 内容渲染是否正确？
- 内容在技术上是否正确？

有时评审过程让我感到防御、恼火和沮丧。我相信其他贡献者也有过同样的感受。贡献者需要耐心！写出优秀文档是一个反复迭代的过程。评审者仔细审 PR，是因为他们想维持文档的高质量，而不是因为他们想惹贡献者生气！

## 观察六：让每个字都有分量

读 Kubernetes 文档、给 Kubernetes 文档做贡献的人里有大量非英语母语者。写内容时，请使用简单、直接的语言，句子要清晰简洁。你写的每一句话都可能被翻译成另一种语言，所以删掉那些不增加实质信息的词。我承认，真正落实这些准则有时候挺难的。

Issue 和 pull request 不会被翻译成其他语言。不过，在写 issue 或 pull request 的描述时，你仍然应该遵守上述准则。你应该在 issue 里补充细节和背景信息，这样负责分诊（triage）的人就不必打上 `triage/needs-information` 标签。同样，创建 pull request 时，你应该提供足够的内容变更信息，让评审者不必自己猜这个 PR 的来由。用清晰简洁的语言给出细节，能加快整个流程。

## 观察七：issue 分诊比它本该有的难度更高

在 SIG Docs 里做 issue 分诊，需要有能力区分支持请求、bug 和功能请求——而且不只针对文档，也要针对 Kubernetes 的代码项目。该把 issue 路由给谁、打什么标签、怎么排优先级，一周比一周清楚了。但直到现在，我也不是百分百清楚哪个 SIG 和/或哪个项目对文档的哪一部分负责。SIG 与工作组[列表页](https://github.com/kubernetes/community/blob/master/sig-list.md)有帮助，但还不够。在文档的页面层面，你并不总能一眼看出哪个 SIG 或项目拥有该领域的专业知识。页面的 front matter 有时会列出 reviewer，但从没列出 SIG 或项目。**每个页面都应该标明谁对该内容负责**，这样 SIG Docs 的分诊者才知道该把 issue 转给谁。

## 观察八：SIG Docs 人手不足

文档是软件被采用的第一驱动力<sup>1</sup>。

许多贡献者只投入很少的时间在 SIG Docs 上，而其中真正受过技术写作训练的人屈指可数。很少有公司会雇技术写作者，让他们至少投入一半工时来做 Kubernetes 文档。对于一份 2019 年迄今为止已被来自 **229 个国家**的读者浏览超过 **5300 万**次独立页面的在线文档来说，这实在令人沮丧。

由于缺少技术写作者，SIG Docs 面临以下挑战：

- **维持 Kubernetes 文档的高质量**：
  这里有超过 **750 页**文档。也就是说，要定期排查 *750 页* 里有没有过期内容。这远不止是对 `kubernetes/website` 仓库跑一个链接检查器。它需要人真正理解 Kubernetes 的技术细节、知道哪些代码版本的改动会影响文档、并且知道内容在文档里的位置，这样才能**及时**更新所有受影响的页面与示例代码文件。其他 SIG 会帮忙，但从读者创建的 issue 数量来看，投入在内容保鲜上的人力还不够。
- **缩短 PR 的评审与合并时间**：
  PR 越大，拿到 `lgtm` 标签乃至最终批准的时间就越长。我的 `size/M` 及以上规模的 PR，用了五到三十天才获批。有时我礼貌地催评审者在我推送更新后再看一遍；有时我在 #sig-docs 频道里请*任何一位 approver* 来看一眼并批准。大家都很忙，会休假，也会转岗到不再涉及 SIG Docs 的新角色上，然后忘了把自己从 reviewer / approver 指派文件里删掉。合并周期长，很大一部分原因是评审者和批准者不够；另一部分是成为 reviewer 或 approver 的[门槛很高](https://github.com/kubernetes/community/blob/master/community-membership.md#reviewer)，比我在其他开源项目里见到的都高。有经验的开源技术写作者想为 SIG Docs 做贡献，却不会被快速通道送进 approver / reviewer 角色。一方面，高门槛保证了这些角色至少具备基本的 Kubernetes 文档知识；另一方面，它可能会把有经验的技术写作者挡在门外，或者让公司不愿意派技术写作者来投入 SIG Docs。也许 SIG Docs 应该考虑在个案评估的基础上，偏离 Kubernetes 社区的统一要求，降低成为 reviewer 或 approver 的门槛。
- **保证所有页面的命名一致**：
  术语应当与 **Standardized Glossary**（标准化术语表）中的用法完全一致。保持一致可以减少困惑。把这些不一致的地方找出来并修掉很费时间，但对读者是值得的。
- **与指导委员会合作制定项目文档指南**：
  [Kubernetes Repository Guidelines](https://github.com/kubernetes/community/blob/master/github-management/kubernetes-repositories.md) 里完全没提文档。在项目的 GitHub 文档与 Kubernetes 官方文档之间，有些项目的内容几乎重复，另一些则互相冲突。应当制定清晰的指南，让各项目知道：roadmap、里程碑和完整的功能细节应放在 `kubernetes/<project>` 仓库，安装、配置、用法细节与教程应放在 Kubernetes 官方文档。
- **删除重复内容**：
  Kubernetes 用户会安装 Docker，所以重复内容的好例子就是 Docker 安装说明。与其复述 Docker 文档里已有的内容，不如说明哪个版本的 Docker 与哪个版本的 Kubernetes 兼容，并链到 Docker 文档去做安装；然后只详述 Kubernetes 特有的配置。对 Kubernetes 支持的各种容器运行时，思路是一样的。
- **删除第三方厂商内容**：
  这与删除重复内容紧密相关。有些第三方内容是罗列外部产品的列表或表格，另一些则夹在 **Tasks** 和 **Tutorials** 章节里。SIG Docs 不该负责验证第三方产品是否能配合最新版 Kubernetes 工作，也不该负责维护培训课程或云厂商的清单。此外，Kubernetes 文档不是推销厂商产品的地方。如果 SIG Docs 被迫反转「不允许第三方内容」的政策，可能会出现一波厂商或商业导向 PR 的洪流。维护这类内容会给 SIG Docs 带来不必要的负担。
- **标明每个 task 与 tutorial 适用哪个 Kubernetes 版本**：
  这意味着每个版本发布时都要把每个 task 和 tutorial 过一遍。读者会默认：如果一个 task 或 tutorial 出现在最新版文档里，它就能在最新版 Kubernetes 上跑通。
- **处理 issue**：
  `kubernetes/website` 仓库里有 **470** 个 open issue，要跟上所有新开的 issue 很难。我们鼓励提简单 issue 的人顺手提 PR：有些人会这么做，大多数人不会。
- **产出更详细的内容**：
  读者已经[表明](https://kubernetes.io/blog/2019/10/29/kubernetes-documentation-end-user-survey)希望文档的所有章节（包括教程）都更详细。

Kubernetes 自 2015 年首个版本发布以来的增长是空前的。和任何高速成长的项目一样，它也有成长的烦恼。持续提供高质量的文档就是其中之一，而它对一个开源项目而言极其重要。SIG Docs 需要一个更大的、核心的技术写作者团队，且投入时间至少达到 50%。有了这样的团队，SIG Docs 才能更好地达成目标、推进新内容、更新既有内容，并及时处理积压的 issue。

## 观察九：做技术文档项目，平均而言比开发软件需要更多技能

我把这话说给以前的同事听时，收获的是一大把怀疑和一阵大笑。看来很多开发者——以及管理者——并不真正了解为开源项目做贡献的技术写作者到底在干什么。我在 22 年职业生涯的大部分时间里同时做开发和写文档，我发现：与水平相当的软件开发者相比，技术写作者得到的重视远远偏低。

SIG Docs 核心团队的成员做的事，远不止按需求写内容：

- 我们使用与开发者部分相同的流程和工具，比如终端、git 工作流、GitHub，以及 Atom、Golang、Visual Studio Code 这类 IDE；我们还会用文档专用的插件和工具。
- 我们既有对细节的敏锐眼光，也有设计与组织能力：既看得到大图，也看得到小图。
- 我们提供的文档有逻辑主线；它不只是页面上堆着的内容，而是页面如何构成章节、章节又如何构成整体结构。
- 我们写出的内容全面完整，并且使用英语不流利的读者也能理解的语言。
- 我们熟练掌握英语写作，并使用多种标记语言。
- 我们懂技术，有时能到 Kubernetes 管理员的水平。
- 我们会阅读、理解代码，偶尔也会写代码。
- 我们是项目经理，既能规划新工作，也能把 issue 分配到各个发布版本。
- 我们是教育者，也是外交官——每一次评审、每一条留在 issue 上的评论都是如此。
- 我们用站点分析来决定工作优先级：哪些页面读者访问最多，哪些页面读者说没用。
- 我们是调查员，定期向社区征集反馈。
- 我们整体地分析文档，根据可用资源与读者需求决定什么内容该留、什么内容该删。
- 我们具备 Hugo 及其他在线文档框架的实用知识；我们知道如何创建、使用和调试 Hugo shortcode，让内容比纯 Markdown 更强大。
- 我们排查性能问题，不只是 Hugo 的，还有 Netlify 的。
- 我们要啃 API 文档这块复杂的硬骨头。
- 我们致力于提供力所能及的最高质量文档。

如果你对 Kubernetes 文档项目的复杂度还有疑虑，可以看看 SIG Docs 主席 Zach Corleissen 的几场演讲：

- [Multilingual Kubernetes](https://archive.fosdem.org/2019/schedule/event/multikuber/) —— kubernetes.io 的技术栈、我们如何走到这一步，以及为此付出了什么
- [Found in Translation: Lessons from a Year of Open Source Localization](https://youtu.be/GXkpHAruNV8)

另外，[Docs as Code: The Missing Manual](https://youtu.be/JvRd7MmAxPw)（Jennifer Rondeau、Margaret Eker，2016）是一场关于文档项目普遍复杂度的极佳演讲。

Write the Docs 的[网站](http://www.writethedocs.org/)和 [YouTube 频道](https://www.youtube.com/channel/UCr019846MitZUEhc6apDdcQ)是深入了解技术写作之光鲜、难堪与不堪的好去处。

想想看，一个开源项目如果没有才华横溢、全心投入的技术写作者，会是什么样子！

## 观察十：社区就是一切

SIG Docs 社区，以及更大的 Kubernetes 社区，是专注的、聪明的、友善的、有才华的、有趣的、乐于助人的，还有一长串其他正面形容词！人们张开双臂欢迎我，而且不只因为 SIG Docs 需要更多技术写作者。我从未感到自己的想法和贡献因为我是个新人而被轻视。谦逊与尊重能走很远。社区成员有大量知识愿意分享。去参加会议、提问、提出改进建议、向人致谢，并以你能做到的每一种方式参与贡献！

特别感谢在我适应期帮助过我、也忍受过我（笑）的人：@zacharaysarah、@sftim、@kbhawkey、@jaypipes、@jrondeau、@jmangel、@bradtopol、@cody\_clark、@thecrudge、@jaredb、@tengqm、@steveperry-53、@mrbobbytables、@cblecker 和 @kbarnard10。

## 结语

我 grok SIG Docs 了吗？还没有完全做到。但我确实明白了：SIG Docs 需要更多专职投入的资源，才能继续成功下去。

## 引用

1 @linuxfoundation. "Megan Byrd-Sanicki, Open Source Strategist, Google @megansanicki - documentation is the #1 driver of software adoption. #ossummit." *Twitter*, Oct 29, 2019, 3:54 a.m., twitter.com/linuxfoundation/status/1189103201439637510.

## 总结

- **先读流程，再动手**：Kubernetes 用 fork-and-pull 加 squash commit，和 gerrit 那套习惯完全不同；照着「Start contributing」用网页 UI 改文档，几乎一定要返工。
- **矛盾的信息要问，不要猜**：代码贡献指南与文档贡献指南在分支策略上互相冲突，正确做法是去 #sig-docs / #sig-contribex 问清楚，再把答案写回文档——作者自己就是这么修好 Intermediate contributing 页面的。
- **慢不等于被忽视**：评审者是兼职志愿者，一个大 PR 五到三十天获批是常态；评审深度（语法、可读性、渲染、技术准确性）也是质量门槛的一部分。
- **瓶颈在人力结构，不在流程**：750 多页文档、5300 万次浏览、470 个积压 issue，对上的是极少数受过训练的技术写作者；这也是作者主张「至少 50% 投入的核心团队」的依据。
- **技术写作是复合技能**：写作、设计、项目管理、代码阅读、Hugo/Netlify 运维、数据分析同时在场，把它当成「写字的」是低估。
- **最后仍是人的问题**：流程可以改、文档可以补，但社区是否欢迎新人、是否愿意分享知识，决定了这些改动能不能持续发生。
