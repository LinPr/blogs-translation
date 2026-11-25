# 我在 CNCF 项目 Thanos 的实习经历

> 原文标题：My Internship with Thanos: A CNCF Project
> 原文链接：https://www.cncf.io/blog/2020/03/20/my-internship-with-thanos-a-cncf-project/
> 发布日期：2020-03-20
> 原文作者：Khyati Soneji（原文发布于 Medium）

---

## 核心要点

- 这是通过 CNCF 在 CommunityBridge 平台上的带薪实习项目完成的，周期为 12 月到次年 3 月，作者当时是计算机工程专业本科生。
- 作者选的项目是「改进对象存储的读写协调」（Improved Read Write Coordination for Object Storage），动机是对象存储可能只有最终一致性，需要为读写双方定义一致的访问方式。
- 一个 PR 从几个小改动膨胀到 27 个文件变更、383 条 GitHub 讨论、30 多天开发周期、400 多条 Slack 讨论消息，成为整段实习最大的教训。
- 四条可复用的 PR 纪律：变更尽量聚焦单一目的、大改拆成多个小 PR、提交评审前补齐多场景单测、逐条回应上一轮评审意见再请求新一轮。
- 导师制的具体做法：每周四固定同步会、会前先发议程、技术讨论统一在 CNCF Slack 的 `#thanos-dev` 频道留痕。
- 作者的结论是文档化自己的理解回报最高——不确定某个函数该放哪、该遵循什么约定时，这些笔记直接派上用场。

## 导读

这是一篇实习复盘，回答的是「一个几乎没有 Go 经验的学生，怎么进入 CNCF 毕业项目的代码库并真正交付东西」。作者记录了她从得知项目、投递、面试问答、学习 Go 与 Thanos 组件，到与两位导师协作、最后被一个巨型 PR 教育了一顿的完整过程。技术细节不多，但有价值的部分很具体：那个 27 文件、383 条讨论的 PR 是怎么一步步失控的，以及她从中提炼出的四条 PR 纪律。读完你拿到的不是「实习很美好」的感想，而是一份开源新人参与项目的操作手册——怎么问、怎么拆 PR、怎么留痕。

---

我在 Thanos 的实习经历。Thanos 是一个旨在解锁 Prometheus 高可用与长期存储能力的项目。

本文讲述我作为实习生参与 [Thanos 项目](https://thanos.io/)的整段旅程，期间得到了导师 [**Bartłomiej Płotka**](https://twitter.com/bwplotka) 和 [**Giedrius Statkevičius**](https://twitter.com/stag1e) 的帮助。

我是 Khyati Soneji，目前正在 [Gandhinagar](https://en.wikipedia.org/wiki/Gandhinagar) 的 [Pandit Deendayal Petroleum University](http://pdpu.ac.in/) 攻读计算机工程学士学位。

作为 [CommunityBridge](https://people.communitybridge.org/) 平台的一部分，CNCF 正在鼓励开源贡献者在参与 Kubernetes、Prometheus、Thanos、Fluentd 等各类云原生项目时获得报酬。申请流程在[这里](https://github.com/cncf/soc/tree/master/communitybridge)有详细说明。

在这篇博客里，我想分享以下几点：

a. 我是怎么知道 CNCF 并成为实习生的
b. 我是怎么开始深入了解 Thanos 项目的
c. 与导师的同步
d. 项目中的主要收获

# 进入这个项目

我是从我哥哥那里知道 CNCF 的，他也是一名软件开发者。他其实有一张 Prometheus 贴纸（他笔记本上唯一一张贴纸）。我问他 Prometheus 是什么，于是他给我讲了云原生技术和可观测性的世界。

我最初的计划是在 [Google Summer of Code](https://summerofcode.withgoogle.com/) 期间申请一个 CNCF 组织。CNCF 把所有项目想法都放在一个 [git 仓库](https://github.com/cncf/soc)里，后续实习项目的新想法也都加在这里。
我订阅了这个仓库的变更，就这样知道了他们正在提供一个 12 月到 3 月的实习项目。

项目列在 [CommunityBridge 平台](https://people.communitybridge.org/)上。要申请这些项目，需要回答一些关于个人背景的问题，你可以在那里列出自己在软件项目上的经验。我申请了 Thanos、Prometheus、Cortex 和 Fluentd 四个项目。我的动机是申请监控方向的项目。我并不执着于某个具体项目，能参与其中任何一个我都会很高兴。

提交申请后，我收到 Thanos 项目 maintainer 的邮件，问了以下几个问题：

a. 你为什么专门申请 Thanos 项目？
b. 你过去做过哪些类似的项目？
c. 在可选的想法里，你想做 Thanos 的哪个方向？
d. 你能为这个项目投入多少小时？

我强烈建议每位申请者尽可能诚实地回答这些问题。对这几个问题的回答会为导师设定关于你进度的预期，也有助于正确设定对你知识水平与时间投入的预期。
在我的回答里，我提到自己很兴奋能参与 Prometheus 和 Thanos 这样的云原生监控方案，想更深入地了解分布式系统，而这个项目会是我学习并同时贡献开源的好机会。

我想做的项目是「改进对象存储的读写协调」（Improve Read Write Coordination for Object Storage）。这个项目的目标是：由于对象存储可能只有最终一致性（eventually consistent），需要为读者和写者定义一种一致的访问方式。
关于这个项目的更多信息可以在[这里](https://github.com/cncf/soc/tree/master/communitybridge#improved-read-write-coordination-for-object-storage)找到。

不久之后，我收到了项目导师的确认邮件，说我被选为实习生，他们还补充了如何开始项目的详细信息。

# 深入了解这个项目

由于我此前对 Go 语言的经验接近于零，我首先决定多学 Go，并专注于了解 Thanos 项目里的各个组件。

以下是我觉得非常有帮助的在线教程清单：

[https://www.youtube.com/watch?v=YS4e4q9oBaU](https://www.youtube.com/watch?v=YS4e4q9oBaUhttps://play.golang.org/https://gobyexample.com/)
[https://play.golang.org/](https://www.youtube.com/watch?v=YS4e4q9oBaUhttps://play.golang.org/https://gobyexample.com/)
[https://gobyexample.com/](https://www.youtube.com/watch?v=YS4e4q9oBaUhttps://play.golang.org/https://gobyexample.com/)

我决定把自己的理解记录下来，以便日后回看。当我犹豫某个函数该放在哪里、该遵循哪些约定时，这些笔记真的帮了大忙。
我很快会发布一份关于 Thanos 的笔记文档。

为了更深入地动手接触代码库，我被分配了一个入门级 issue，它让我有机会理解一些基础实现细节。提交第一个 PR 时，我真的很开心，因为我能够理解并为一个项目做出贡献了。

> 刚向 [@ThanosMetrics](https://twitter.com/ThanosMetrics?ref_src=twsrc%5Etfw) 项目提交了我的第一个 PR[#AchievingNewYearGoals](https://twitter.com/hashtag/AchievingNewYearGoals?src=hash&ref_src=twsrc%5Etfw) [#CNCF](https://twitter.com/hashtag/CNCF?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/oOEO1GqKEL](https://t.co/oOEO1GqKEL)
>
> — Khyati Soneji (@ksoneji99) [2020 年 1 月 11 日](https://twitter.com/ksoneji99/status/1216020670787674112?ref_src=twsrc%5Etfw)

# 与导师同步

这是一段很棒的学习经历，我从导师 [Bartłomiej Płotka](https://twitter.com/bwplotka) 和 [Giedrius Statkevičius](https://twitter.com/stag1e) 那里了解了更多项目细节。

我们约定每周四开一次同步会，看看我是否遇到阻塞，并做一次总体对焦。他们也鼓励我在遇到问题需要帮助时主动组织同步会。
我们会在会前先列好议程，每个讨论点都会被充分讨论，包括有哪些不同方案、以及为什么某个方案更好。

除了大量的技术收获，他们对「如何整体上成为一名更好的开源贡献者」的反馈让我格外感动。
我推荐每位开源开发者都读一读 [Bartek 关于如何成为更好的 OSS maintainer 的博客](https://www.bwplotka.dev/2020/how-to-became-oss-maintainer/)。

我的两位导师都非常平易近人，他们确保抽出时间帮我推进项目。他们总能很快给出详细的反馈意见让我改进，也乐于接受我的建议。他们的支持是我在这个项目上越来越有信心的驱动因素。我非常感谢他们对项目的贡献与帮助。

# 项目中的主要收获

在这个项目里，我有很多重要的收获与心得，它们必定会帮我成为更好的开源贡献者。

首先，我意识到了文档的重要性，因为把内容记录下来能让我在需要时重新审视那些概念。我们一直在记录我对 Thanos 各组件的理解、会议议程和讨论要点。导师们也确保所有技术对话和与项目相关的疑问都提到 [CNCF Slack](https://cloud-native.slack.com/) 的 `#thanos-dev` 频道，这样其他社区成员也能参与讨论，而我们也有一处地方能找到关于项目的所有决策。

我学到了很多 Go 的机制，比如 channel、goroutine、错误处理、slice、interface、单元测试、表驱动测试、benchmark 等。
我也学到了很多分布式系统中的实际挑战。这个学期我正好有一门分布式系统的课，能够亲手体验最终一致性、容错、分区这些问题真的很有帮助。我也看到了在一个像 Thanos 这样庞大的项目上工作有哪些挑战。

人确实最能从错误中学习。我们也有过错误。我曾接手一个任务：为待删除的 block 安排删除计划，而不是直接把它们删掉。这个 PR 一开始确实很小，只有几处修改和一些被要求的变更。

**问题在于改动慢慢不断增长，最后我们面对的是一个涉及 27 个文件变更、GitHub 上 383 条讨论、开发超过 30 天、`#thanos-dev` 频道上 400 多条讨论消息的 PR。这个 PR 的活跃开发期正好赶上我期中考试，有一整周时间我完全没法推进它。**

我发现回应这个 PR 上的反馈意见真的很吃力。我也很难受，因为我知道导师审这个 PR 也会非常痛苦。

甚至有一次，我的导师 Bartek 也没能给出针对这个 PR 的反馈意见。

确实是解锁了一项成就。

从这个 PR 里有很多很好的教训：

- 让单个 PR 里的变更尽可能聚焦。如果变更很大，就把 PR 拆成多个更小的 PR。
- 为各种场景补上单元测试，这有助于在进入评审之前捕获可能的 bug。
- 在请求新一轮 PR 评审之前，先逐条处理上一轮评审中的关切。即使某个意见已经被处理、或者必须以另一种方式处理，也要在解决该讨论之前说明。
- 检查代码库中遵循的约定。如果你不确定该遵循哪些约定、或该采用哪种方案，最好先看看当前的约定，再判断同样的约定是否适用于你的情况。

# 最后感想

与 Thanos 项目一起工作是一段很棒的学习与有趣的经历。这个项目给了我很多关于分布式系统、Go 以及云原生监控方案的知识。

我要感谢我的导师 [Bartłomiej Płotka](https://twitter.com/bwplotka) 和 [Giedrius](https://twitter.com/stag1e) [Statkevičius](https://twitter.com/stag1e)，他们非常乐于助人、有耐心，也乐于接受反馈。

没有他们的投入，这个项目不可能完成，我由衷感谢他们为帮助我所付出的努力。

> 💡 **译注**：为什么那个 PR 会失控？根因是这个任务的边界天然模糊：「把 block 直接删除」改成「先安排删除计划」听起来只多一个状态字段，但一旦引入「计划」这个概念，就要考虑计划如何持久化、多个组件（compactor、store gateway）如何感知、计划与对象存储的最终一致性如何协调、以及失败重试如何避免重复删除——每一项都会扩散到新的文件和新的测试。这不是作者能力问题，而是分布式存储里「删除」本身就是跨组件的协议变更。对应的可操作建议是：接到这类任务时，先在 issue 里写出一页设计（涉及哪些组件、需要哪些状态、失败如何恢复），拿导师确认边界之后再开 PR，而不是让设计在 review 评论里逐步长出来。

## 总结

- 进大项目代码库的第一步不是读源码，而是补语言基础 + 记录自己的理解。作者几乎零 Go 经验，靠 Go 教程加组件笔记撑过了最初阶段；这类笔记在「函数该放哪、该遵循什么约定」这种日常判断上回报最高。
- 入门级 issue 的价值被低估了：它是唯一能让你在不背负设计责任的前提下走通「改代码 → 提 PR → 过评审」全流程的机会，第一个 PR 就该选这种。
- 巨型 PR 的成因往往不是能力问题，而是任务边界没提前划定。「直接删除 block」改成「先安排删除计划」牵动持久化、多组件感知、最终一致性与幂等重试，属于协议级变更，应当在 issue 里先写设计再开 PR。
- 四条 PR 纪律可以当作硬规则：一变更一目的、大改必拆、评审前补多场景单测、逐条回应上一轮意见（即使已解决也要说明如何解决）。
- 沟通留痕是分布式协作的前提：固定节奏的同步会 + 会前议程 + 统一在公开频道讨论，使得「为什么这么决定」可被社区检索，而不是散落在私聊里。
- 适用边界要说清：这段经历的前提是有导师投入固定时间、且项目方愿意为实习生改 CI/CD 与 review 成本买单；没有这种支持的纯自助贡献，节奏应当更慢、PR 应当更小。
