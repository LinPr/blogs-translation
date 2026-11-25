# 开启一段职业成长之旅：我在 LitmusChaos 的 LFX 导师计划中的收获

> 原文标题：Embarking on a professional growth adventure: insights from my LFX Mentorship Program with LitmusChaos
> 原文链接：https://www.cncf.io/blog/2023/12/27/embarking-on-a-professional-growth-adventure-insights-from-my-lfx-mentorship-program-with-litmuschaos/
> 发布日期：2023-12-27
> 原文作者：Magnim Thibaut Freedisch Batale

---

## 核心要点

- Linux Foundation 导师计划是三个月带薪实习，项目在申请开放前就已确定，mentee 可以按自己的兴趣与技术栈挑项目。
- 作者第一次申请并未入选；Fall 2023 那一期他拿到第一志愿项目，方向正是他想补齐的单元测试能力。
- 整个项目期他提交了 9 个 PR，其中 8 个已合并、1 个在评审中。
- 产出是可度量的覆盖率：Chaoscenter 后端从 0 提升到 **25.48%**，前端从 0 提升到 **14.56%**。
- 他还建议并落地了一条跟踪覆盖率的新 workflow，并用 `go-swagger` + `swaggo` 基于 OPENAPI spec 生成了认证服务的文档页。
- 最值得记住的一条经验：卡住时去社区提问是被允许的——他正是靠社区给的 GIN mock 资料才写通了正向测试用例。

## 导读

这是一篇 LFX 导师计划参与者的一手复盘，回答的是「三个月的开源实习到底能给人带来什么」这个问题。作者从最初申请失败讲起，说到如何在多个开源社区里打基础、Fall 2023 拿到第一志愿，再逐月交代在 LitmusChaos 做的具体工作：把 handler 改造为接口以便测试、给认证服务的 REST/gRPC 加单测、转向前端补 React 测试。中间也有卡壳的时候——写正向测试用例 mock 不通，最后靠社区的资料解决。文章的落点是可迁移的经验：从小处着手、把测试写简单、以及敢于开口求助。

---

Linux Foundation 导师计划提供为期三个月的动态实习：参与者在拿到津贴的同时，投入真实项目的动手实践。我第一次申请 LFX 导师计划时，在这个领域还是个新手，完全不知道这段经历会怎样影响我的职业成长。如今回头看，我可以很有把握地说，我在 LFX 计划里的这段旅程是脱胎换骨的——它教会了我坚持与学习的威力。

我之所以被 LFX 导师计划吸引，一个主要原因是：mentee 要做的项目在申请流程开始之前就已经确定。这让我可以挑一个既符合兴趣、又匹配技能栈的项目。

**早期的挑战以及如何克服它们**

我最初几次申请 LFX 计划都没成功，这算是这个领域竞争激烈的直接提醒。但我不愿让这些挫折把自己挡住，于是投入到各个开源社区里。那段时间对我至关重要：我打磨技能、扩展理解，也逐渐变得能快速扎进任何一个代码库。正是这些基础工作，让我能为 2023 年秋季那一期写出有说服力的提案，并最终被第一志愿项目录取——那个项目正好对应我想提升的技能。

**导师制的体验**

我的导师 Sayan Mondal 和 Saranya Jena 在这段旅程中起了关键作用，他们在整个计划期间给予我指导与支持。每周例会成了我学习过程里的基石：我在会上分享进展、讨论遇到的困难，并领取下一周的任务。这些任务主要围绕补充单元测试，让我获得了动手经验，也把技能磨得更利。

在熟悉代码库、把项目在本地搭起来之后，我在第二周拿到了第一个任务：把[环境服务包](https://github.com/litmuschaos/litmus/blob/master/chaoscenter/graphql/server/pkg/environment/handler/handler.go)的代码架构改造成面向接口的模型，并为其编写测试用例。我顺利完成了。第一次贡献被合并带来的满足感无可比拟。

十月是参与度加深的阶段，我着手为认证服务器的 [REST 与 GRPC handler](https://github.com/litmuschaos/litmus/pull/4189) 补充单元测试。这些地方原本完全没有测试，这让我的贡献显得更有意义。导师和维护者的反馈是我学习曲线中非常关键的一部分。我收到了很重要的建议：尽量把测试用例写得简单，这样将来这些测试失败时，其他贡献者也能维护。

十一月重心转向了前端，我为认证 API 补充了测试用例，并编写了新的文档。写前端测试用例对我来说是全新的，所以在写提案的同时，我就已经在学怎么用 [React Testing Library](https://testing-library.com/docs/react-testing-library/intro/)，以便一旦入选就能上手——而我确实入选了 😉

那段时间，我对如何使用[测试包装器](https://github.com/litmuschaos/litmus/blob/master/chaoscenter/web/src/utils/testUtils.tsx)来让测试变得简单易懂有了很多体会。

**成果与领悟**

整个计划期间，我提了九个 PR，[其中八个成功合并、一个在评审中](https://github.com/litmuschaos/litmus/pulls?q=is%3Apr+author%3AFreedisch+is%3Aclosed)。我的工作不仅把后端覆盖率从 0 提升到 25.48%，也把前端覆盖率从 0 提升到 14.56%。

> 💡 **译注**：为什么开源项目会把「补单元测试」当作实习生的第一份活？因为覆盖率本身不是质量指标，但它是「有人真的为这段代码写过测试」的最低证据。把后端从 0 推到 25.48% 的价值不在数字好看，而在于 `go test -cover` 从此进入 CI：后续贡献者提 PR 时会自然看到这条门槛，重构时也有了一层安全网。对 mentee 来说，这也是风险最低的切入点——不改变行为，只固定行为。我提出的一条重要建议是：新增一条 workflow 来跟踪 Chaoscenter 认证服务器的测试覆盖率。我的贡献为其他贡献者后续的增强打下了基础。

此外，我还新增了一个基于 OPENAPI spec 的认证文档页。这样一来，当有新 endpoint 创建时，贡献者只需修改注解就能轻松更新文档。为此我用 [go-swagger](https://goswagger.io/) 库生成文档，用另一个库 [swaggo](https://github.com/swaggo/swag) 来写注解并生成 API spec 文件。这简化了文档流程，也让新人和现有贡献者都更容易上手。想进一步了解 Litmus Chaoscenter 的新 API 文档，[点这里](https://github.com/litmuschaos/litmus/blob/master/chaoscenter/authentication/DOC_SETUP.md)。

**遇到的挑战**

这段旅程并非没有波折。那段时间我遇到的一个主要问题是编写正向测试用例：为 GRPC 和 environment handler 写正向测试时我卡住了。我试了不同的办法去 mock handler 用到的大多数服务，在网上查了一圈却没什么结果，于是我向社区求助。有人给我推荐了几份关于[如何用 GIN mock handler](https://semaphoreci.com/community/tutorials/test-driven-development-of-go-web-applications-with-gin)的资料。这些资料非常有用，帮我写出了正向测试用例，也[关掉了那个 PR](https://github.com/litmuschaos/litmus/pull/4175)。这件事教会我：开口求助是没问题的。那是我第一次为大型项目写这种规模的单元测试，但我边学边查，也向导师求助。

**接下来做什么**

整个秋季都投入这个项目之后，我打算继续为 LitmusChaoscenter 的测试策略做贡献，帮助那些想参与这个项目的新贡献者。目前我有一个 PR 在等待，还要补一份 Chaoscenter 前端的测试策略文档。之后我会维护现有的测试用例，并开发新的测试用例。

**结论**

LFX 导师计划是我这一年里最有收获的经历。它把我从一个开源新手，变成了能够做出有意义改进的自信贡献者。这段经历加深了我对编写测试用例的技术理解，也让我对自己的代码有了更深的洞察。我学到的是：只要有足够的精力与时间，任何事都能做成。不要犹豫，去[提交](https://mentorship.lfx.linuxfoundation.org/#projects_all)你下一季度的提案吧。

感谢阅读。

作者：Magnim Thibaut Freedisch Batale

[LinkedIn](https://www.linkedin.com/in/magnim-thibaut-batale-905843208/) | [GitHub](https://github.com/Freedisch)

LFX'23 Mentee at [Litmus](https://litmuschaos.io/)

---

## 总结

- **先有基础，再有提案**：作者第一次申请落空后并没有反复投递，而是先去几个开源社区里泡着，练到「能快速扎进任何代码库」，第二期才写出有说服力的提案。这个顺序值得借鉴。
- **导师计划的实际产出是可度量的**：9 个 PR、8 个合并、后端覆盖率 0 → 25.48%、前端 0 → 14.56%。面试里讲「参与过开源」远不如讲清这几个数字。
- **把测试写简单是给未来的人留路**：维护者给出的反馈不是「多写」，而是「写简单」，因为测试失败时来处理的人是别的贡献者。
- **「问」是一种技能**：卡在 GIN handler 的 mock 上时，作者选择向社区求助而不是硬扛，这正是从个人练习转向协作开发的分水岭。
- **收尾要有交接**：他计划补测试策略文档、维护既有用例、带新贡献者——这些动作决定了他的工作是不是一次性的。
- 一句话：LFX 这类导师计划的价值，一半在项目本身，一半在「第一次以贡献者身份被真实项目接纳」这件事。
