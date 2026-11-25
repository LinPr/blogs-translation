# 聚焦日本 Kubernetes Upstream Training

> 原文标题：Spotlight on Kubernetes Upstream Training in Japan
> 原文链接：https://kubernetes.io/blog/2024/10/28/k8s-upstream-training-japan-spotlight/
> 发布日期：2024-10-28
> 原文作者：Junya Okabe（筑波大学）/ Kubernetes Upstream Training in Japan 组织团队

---

## 核心要点

- 日本 Kubernetes Upstream Training 自 **2019 年**开办，每年 **1–2 次**，2020 年起全部转为线上。
- 课程覆盖社区结构、SIG / Working Group、Member→Reviewer→Approver→Tech Lead→Chair 的角色路径、代码库结构、用 Prow 走通 PR 与 CI/CD、以及本地开发环境搭建。
- 每个学员都会在 `kubernetes-sigs/contributor-playground` 上真正提一个简单 PR，把「第一次」留在受控环境里完成。
- 受访者 Keita Mochizuki 参加了 2020 与 2022 两届，他直言训练的价值高度取决于学员自己的准备程度；他把贡献可持续性的最大障碍归结为「上游成果难以直接计入绩效」。
- 受访者 Yoshiki Fujikane 现为 CNCF Sandbox 项目 PipeCD 的 maintainer，他认为训练真正的产出不是代码，而是学会「读一手资料」。
- 下一期课安排在 **2024 年 11 月底**的 [CloudNative Days Winter 2024](https://event.cloudnativedays.jp/cndw2024) 期间。

## 导读

这是一篇社区组织者写的项目介绍加访谈，讲的是一件很小但很关键的事：怎么让一个日语母语的人迈出给 Kubernetes 提第一个 PR 的那一步。文章先说明训练的内容与三个阶段（讲社区、讲代码库与 PR 流程、上手实操），再通过两位学员的访谈回答一个更真实的问题——训练本身能不能直接把人变成长期贡献者。结论是：不能，它只负责把门槛降到「可以跨过去」，剩下的取决于参与者是否带着具体问题来。对中文社区的组织者来说，这里面的做法几乎可以原样搬走。

---

我们是[日本 Kubernetes Upstream Training](https://github.com/kubernetes-sigs/contributor-playground/tree/master/japan) 的组织者。团队由活跃参与 Kubernetes 贡献的成员组成，其中包括 member、reviewer、approver 和 chair 等不同角色。

我们的目标是增加 Kubernetes 贡献者数量、推动社区成长。Kubernetes 社区虽然友好且乐于协作，但新人往往会觉得贡献的第一步有点难迈。我们的训练项目就是为了降低这道门槛，创造一个连初学者也能顺利参与的环境。

## 什么是日本 Kubernetes Upstream Training？

我们的训练始于 2019 年，每年举办 1 到 2 次。最初 Kubernetes Upstream Training 是作为 KubeCon（Kubernetes Contributor Summit）的同期活动举办的，我们则是在日本举办类似活动，以提高日本贡献者的数量。

疫情之前训练是线下进行的，2020 年起转为线上。训练面向尚未给 Kubernetes 做过贡献的人，内容包括：

- Kubernetes 社区介绍
- Kubernetes 代码库概览，以及如何创建你的第一个 PR
- 降低参与门槛（例如语言）的技巧与鼓励
- 如何搭建开发环境
- 使用 [kubernetes-sigs/contributor-playground](https://github.com/kubernetes-sigs/contributor-playground) 的实操环节

课程开始时会解释为什么给 Kubernetes 做贡献很重要、谁可以参与。我们强调：给 Kubernetes 做贡献可以产生全球性的影响，而 Kubernetes 社区正期待着你的贡献！

我们还会介绍 Kubernetes 社区、SIG 与 Working Group。接着说明 Member、Reviewer、Approver、Tech Lead、Chair 各自的角色与职责。此外还会介绍我们主要使用的沟通工具，例如 Slack、GitHub 和邮件列表。对一部分日语使用者来说，用英语交流可能是一道门槛；而对社区新人来说，还需要先搞清楚沟通发生在哪里、以什么方式进行。我们强调迈出第一步的重要性——这正是训练最看重的部分。

之后我们会过一遍 Kubernetes 代码库的结构、主要仓库、如何创建 PR，以及使用 [Prow](https://docs.prow.k8s.io/) 的 CI/CD 流程。从提交 PR 到最终合并的每一步，我们都会详细解释。

几轮讲授之后，参与者使用 [kubernetes-sigs/contributor-playground](https://github.com/kubernetes-sigs/contributor-playground) 做实操，亲手创建一个简单的 PR。目标是让参与者对「给 Kubernetes 做贡献」这件事有具体的体感。

课程最后，我们还会详细讲解如何为 `kubernetes/kubernetes` 仓库搭建贡献用的开发环境，包括在本地构建代码、高效地跑测试，以及搭建集群。

> 💡 **译注**：为什么这个训练要把「提一个 PR」放在课堂里做，而不是让学员回去自己试？因为第一次贡献失败的原因几乎从不在于技术难度，而在于流程的隐形门槛——fork 哪一层、commit 要不要 sign-off、CLA 什么时候签、Prow 的 `/lgtm` 与 `/approve` 由谁给出、CI 挂了该看哪个链接。这些知识散落在 CONTRIBUTING.md、Slack 和历史 PR 里，新人独自摸索时会不断撞墙然后放弃。把这一步搬进有人陪跑的课堂，等于用一小时换掉新人可能花掉的两周挫败感。

## 学员访谈

我们采访了参加过训练项目的学员，询问他们参训的原因、感受以及未来的目标。

### [Keita Mochizuki](https://github.com/mochizuki875)（[NTT DATA Group Corporation](https://www.nttdata.com/global/en/about-us/profile)）

Keita Mochizuki 是一位持续为 Kubernetes 及相关项目做贡献的开发者。他也是容器安全领域的专业人士，近期出版了一本书。此外他还公开了一份[新贡献者路线图](https://github.com/mochizuki875/KubernetesFirstContributionRoadMap)，对刚接触贡献的人非常有帮助。

**Junya：** 你当初为什么决定参加 Kubernetes Upstream Training？

**Keita：** 其实我参加过两次，2020 年和 2022 年。2020 年我刚起步学 Kubernetes，想尝试工作之外的活动，偶然在 Twitter 上看到这个活动就报名了。但那时我的知识储备不够，觉得给 OSS 做贡献是遥不可及的事。结果训练结束后我的理解依然很浅，带着「嗯，好吧」的感觉离开。

2022 年我再次参加时，已经处在认真考虑开始贡献的阶段。这一次我事先做了功课，能在课程中把疑问解决掉，收获非常大。

**Junya：** 参加之后感觉如何？

**Keita：** 我觉得这项训练的意义很大程度上取决于参与者自己的心态。训练本身由通用讲解和简单的实操组成，但这并不意味着参加完训练就会立刻开始贡献。

**Junya：** 你做贡献的目的是什么？

**Keita：** 我最初的动机是「深入理解 Kubernetes 并积累业绩」，也就是说「贡献本身就是目的」。现在我也会为了修复工作中发现的 bug 或限制去做贡献。此外，通过贡献，我不再那么害怕直接从源码去分析没有文档的特性了。

**Junya：** 做贡献的过程中，什么最有挑战？

**Keita：** 最难的是迈出第一步。给 OSS 做贡献需要一定水平的知识，借助这样的训练和他人的支持是必不可少的。有一句话我一直记着：「一旦迈出第一步，往前走就会容易起来。」另外，如果要把贡献持续作为工作的一部分，最难的方面是把成果呈现为业绩。要长期坚持贡献，就需要让它与业务目标和战略对齐，但上游贡献并不总能马上产出可以直接挂钩绩效的结果。因此，与管理者达成共识、获得他们的支持至关重要。

**Junya：** 你未来的目标是什么？

**Keita：** 我的目标是向影响面更大的领域做贡献。到目前为止，我主要靠修一些小 bug 来积累业绩，但接下来我想挑战对 Kubernetes 用户影响更大的贡献，或者解决与我的工作相关的问题。最近我也在把对代码库所做的改动反映到官方文档里，我把这看作通往目标的一步。

**Junya：** 非常感谢！

### [Yoshiki Fujikane](https://github.com/ffjlabo)（[CyberAgent, Inc.](https://www.cyberagent.co.jp/en/)）

Yoshiki Fujikane 是 CNCF Sandbox 项目 [PipeCD](https://pipecd.dev/) 的 maintainer 之一。除了为 PipeCD 开发 Kubernetes 支持相关的新特性，Yoshiki 还积极参与社区运营，并在多个技术会议上演讲。

**Junya：** 你当初为什么决定参加 Kubernetes Upstream Training？

**Yoshiki：** 我参加的时候还是学生。我只短暂用过 EKS，但觉得 Kubernetes 看起来复杂又很酷，就随手关注了一下。那时 OSS 对我来说是够不着的东西，Kubernetes 的上游开发更是令人望而生畏。我一直对 OSS 感兴趣，却不知道从哪里开始。就在这时候我了解到 Kubernetes Upstream Training，决定接受「给 Kubernetes 做贡献」这个挑战。

**Junya：** 参加之后你的印象如何？

**Yoshiki：** 我觉得它作为理解「身处 OSS 社区是什么感觉」的途径极有价值。当时我的英语不太好，访问一手信息源对我是一道很高的坎。Kubernetes 是一个非常庞大的项目，我连整体结构都不清楚，更别说做贡献需要什么了。上游训练用日语解释了社区结构，还让我亲手体验了真实的贡献流程。多亏了这些指导，我学会了如何接近一手资料、并把它当作进一步调研的入口，这对我帮助极大。这段经历让我意识到整理和查阅一手资料的重要性，现在只要有什么勾起我的兴趣，我常常会直接扎进 GitHub issue 和文档里。结果是，虽然我现在已经不再给 Kubernetes 本身做贡献，但这段经历为我给其他项目做贡献打下了很好的基础。

**Junya：** 你目前在为哪些领域做贡献，还参与了哪些其他项目？

**Yoshiki：** 现在我主要不做 Kubernetes 了，而是 CNCF Sandbox 项目 PipeCD 的 maintainer。PipeCD 是一个 CD 工具，支持多种应用平台的 GitOps 风格部署。这个工具最初是 CyberAgent 的内部项目。由于不同团队采用了不同的平台，PipeCD 的开发目标就是提供一个统一的 CD 平台与一致的用户体验。目前它支持 Kubernetes、AWS ECS、Lambda、Cloud Run 和 Terraform。

**Junya：** 你在 PipeCD 团队中承担什么角色？

**Yoshiki：** 我在团队中全职负责改进和开发与 Kubernetes 相关的特性。由于我们在内部把 PipeCD 作为 SaaS 提供，我的主要精力放在为此新增特性和改进既有特性上。除了代码贡献，我也会在各种活动上演讲、组织社区会议，帮助 PipeCD 社区成长。

**Junya：** 能否介绍一下你在 Kubernetes 相关方面正在做的改进或开发？

**Yoshiki：** PipeCD 为 Kubernetes 支持 GitOps 与 Progressive Delivery，所以我参与这些特性的开发。最近我在做的是简化跨多集群部署的特性。

**Junya：** 在给 OSS 做贡献的过程中，你遇到过什么挑战？

**Yoshiki：** 一个挑战是开发既保持通用性、又能满足用户场景的特性。在运营内部 SaaS 时收到功能请求，我们首先会考虑新增特性来解决问题。同时我们又希望 PipeCD 作为 OSS 工具被更广泛的用户使用。所以我总在思考：为某个场景设计的功能能否也适用于另一个场景，从而确保软件保持灵活、可被广泛使用。

**Junya：** 你接下来的目标是什么？

**Yoshiki：** 我想聚焦于扩展 PipeCD 的功能。目前我们在「One CD for All」的口号下开发 PipeCD。如前所述，它支持 Kubernetes、AWS ECS、Lambda、Cloud Run 和 Terraform，但外面还有很多其他平台，未来也可能出现新的平台。为此我们正在开发插件系统，让用户可以自行扩展 PipeCD，我希望能把这项工作推得更远。我也在做 Kubernetes 多集群部署相关的特性，目标是持续做出有影响力的贡献。

**Junya：** 非常感谢！

## 日本 Upstream Training 的未来

我们计划继续在日本举办 Kubernetes Upstream Training，并期待迎接更多新贡献者。下一期课程安排在 11 月底，作为 [CloudNative Days Winter 2024](https://event.cloudnativedays.jp/cndw2024) 的一部分。

此外，我们的目标是把这类训练项目从日本扩展到全世界。[Kubernetes 今年迎来了十周年](https://kubernetes.io/blog/2024/06/06/10-years-of-kubernetes/)，要让社区更加活跃，关键在于全球各地的人持续参与贡献。Upstream Training 已经在若干地区举办，我们希望把它带到更多地方。

我们期待随着更多人加入 Kubernetes 社区并做出贡献，社区变得更加充满活力！

---

## 总结

- **训练解决的是「第一步」**：社区结构、角色路径、PR 与 Prow 流程、本地开发环境，配上在 `contributor-playground` 上真提一个 PR，把隐形门槛显性化。
- **它不解决「留下来」**：两位受访者都明确表示，训后能否持续贡献取决于个人动机与准备程度，训练只是把拒绝前移的摩擦力降到最低。
- **公司支持是长期贡献的隐含前提**：Keita 指出上游成果难以直接计入绩效，需要与管理者就目标对齐；这一点对任何企业内部的 OSS 贡献者都成立。
- **副作用往往比主产物更有价值**：Yoshiki 最终没有留在 Kubernetes，但学会了读一手资料、追 GitHub issue，这直接支撑了他后来成为 PipeCD maintainer。
- **可复制的做法**：一年 1–2 次、与 KubeCon / CloudNative Days 同期、由现任 reviewer / approver 授课、理论后立刻实操。

一句话概括：Upstream Training 不是培训课，而是一次「陪跑式入职」——把新人从旁观者变成提交者，剩下的交给他自己的问题意识。
