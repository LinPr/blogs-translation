# 探索 agentic 运营的下一步：AI Week 来了

> 原文标题：Explore what's next in agentic operations: Introducing AI Week
> 原文链接：https://grafana.com/blog/explore-what-s-next-in-agentic-operations-introducing-ai-week/
> 发布日期：2026-07-27

---


## 核心要点

- 可观测性传统上是在代码上线之后才被"附加"上去的，但随着 agentic 运营的兴起，这种做法已不再可持续
- Agent 极大地加快了变更速度——它们写更多代码、发布更多变更、运维更多系统——一切都以一种让规模与复杂度叠加的速度推进
- 目标是在你 AI 旅程的任何位置给予支持
- AI 的可观测性"都有哪些新东西——也期待你在我们的首个 AI Week 中亲手试用所有最新的 AI 工具
- 为帮你做好准备，下面预览一下我们将正式发布（GA）的东西、一些令人兴奋的新特性预告，以及你可以如何与 AI 团队互动了解更多

## 导读

可观测性传统上是在代码上线之后才被"附加"上去的，但随着 agentic 运营的兴起，这种做法已不再可持续；Agent 极大地加快了变更速度——它们写更多代码、发布更多变更、运维更多系统——一切都以一种让规模与复杂度叠加的速度推进；目标是在你 AI 旅程的任何位置给予支持。全文分 1 个小节展开。

---

> 关于我们公布的全部新特性清单（包含本文未列出的一些），请看我的 AI Week [回顾博客](https://grafana.com/blog/ai-week-recap/?pg=blog&plcmt=featured-ai)。

可观测性传统上是在代码上线之后才被"附加"上去的，但随着 agentic 运营的兴起，这种做法已不再可持续。

Agent 极大地加快了变更速度——它们写更多代码、发布更多变更、运维更多系统——一切都以一种让规模与复杂度叠加的速度推进。因此，可观测性需要在部署**之前**就被纳入考量：埋点与代码一起写、agent 在上线前先被评估、计划由生产数据来驱动。

AI Week 就是为了帮助你应对这一转变。我们每天都会放出关于 [Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=explore-what-s-next-in-agentic-operations-introducing-ai-week&plcmt=in-text)（Grafana Cloud 中的 agentic LLM）新 AI 能力的重大公告，以及我们不断壮大的 AI 工具套件——帮助你上线前测试代码，并调查事故、评估 agent、自动化例行的运营工作。

整周你都能找到：

- 在 [LinkedIn](https://www.linkedin.com/company/grafana-labs/)、[X](https://x.com/grafana) 以及我们所有社交平台上获取最新的 AI 资讯
- 在 [YouTube](https://www.youtube.com/grafana) 上的技术演示
- 在我们[博客](https://grafana.com/blog/?pg=explore-what-s-next-in-agentic-operations-introducing-ai-week&plcmt=in-text)上可以亲自尝试的具体用例
- 在我们新的工程博客 [Unprompted](https://medium.com/grafana-labs) 上，幕后了解我们如何构建这些工具
- 我们的 AI 团队在 [Reddit](https://www.reddit.com/r/grafana/) 上随时准备交流与回答问题

目标是在你 AI 旅程的任何位置给予支持。无论你是在为第一个 AI 驱动的应用做上线准备，还是在跨环境协调 agentic 工作流，Grafana Cloud 中的 AI 能力都能帮助软件在进入生产前就做好准备——可观测、可理解、可运营。

反过来，如果你对自己 agent 的表现感到好奇（或紧张），可以使用 Agent Observability——Grafana Cloud 中提供 agent 行为高层级洞察的方案。但它不只是观测。内置的评估会持续为 agent 响应的质量打分，同时 guard 实时运行以执行策略、拦截不受欢迎的行为，在你的客户之前捕捉到幻觉、漂移（drift）或策略违规。

我们很期待向你展示"用于可观测性的 AI"与"面向 AI 的可观测性"都有哪些新东西——也期待你在我们的首个 AI Week 中亲手试用所有最新的 AI 工具。

## 在你喜欢的每个工作日都有重磅 AI 公告

每天我们会聚焦 AI 如何改变运营与可观测性的不同侧面。为帮你做好准备，下面预览一下我们将正式发布（GA）的东西、一些令人兴奋的新特性预告，以及你可以如何与 AI 团队互动了解更多。

AI Week 的亮点之一还在于：上手并试用这一周推出的所有 AI 工具都非常容易。

- **如果你是 Grafana Cloud 用户**，你可以立即访问 Grafana Cloud 中的所有 AI 能力。如果你还没有账号，[今天就可以注册我们的免费方案](https://grafana.com/auth/sign-up/create-user/?pg=explore-what-s-next-in-agentic-operations-introducing-ai-week&plcmt=in-text)，它为我们所有产品提供了慷慨的额度。

- **如果你是 Grafana Enterprise 或 Grafana OSS 用户**，你可以创建一个 Grafana Cloud 账号，并[通过一键配置](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/on-premise/?pg=grafana-assistant-everywhere&plcmt=in-text)把它连接到你的 Grafana 安装，从而使用其中许多 AI 特性。

- **如果你是 Grafana 宇宙的新人，欢迎！** 你可以在 [Grafana Play 上试用 Grafana Assistant](https://play.grafana.org/d/to6j8mh/grafana-play-home)，无需注册。这个用于测试与学习 Grafana Cloud 特性的沙箱，让你在注册账号之前就能直接进入 Grafana Assistant 或我们开放可观测性平台上的任何方案。

下图示意 AI Week 想推动的那个转变：

```
   旧模式：可观测性是"后置附加"
   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────────┐
   │ 写代码   │──▶│ 部署     │──▶│ 上线     │──▶│ 补埋点/接监控│
   └──────────┘   └──────────┘   └──────────┘   └──────────────┘
                                    agent 加速后：变更速率↑ 规模↑ 复杂度↑
                                                 → 后置附加跟不上

   新模式：可观测性"前置内建"
   ┌────────────────────────────────────────────────────────────┐
   │  写代码时：埋点与代码一起写                                │
   │  上线前  ：agent 先被评估（evaluations 打分 + guards 拦截）│
   │  计划时  ：由生产数据来驱动决策                            │
   └────────────────────────────────────────────────────────────┘
        │
        ▼  两个方向的 AI 工具
   ┌─────────────────────────┐    ┌─────────────────────────────┐
   │ AI for observability    │    │ Observability for AI        │
   │ Assistant 调查/生成/自动化│   │ Agent Observability         │
   │                         │    │  + evaluations（质量评分）  │
   │                         │    │  + guards（实时策略拦截）   │
   └─────────────────────────┘    └─────────────────────────────┘
```

> 💡 **译注**：这篇里有几个词值得先把语义钉住。**agentic operations**（agentic 运营）指的不是"用 AI 写代码"，而是 agent 开始**参与运维**——它们发变更、动系统，于是变更来源不再只有人。文章的核心论点正是由此推出：当变更速率被 agent 放大，传统的"上线后再接监控"就来不及了，因为等你看到指标异常，agent 可能已经推了十轮变更。另一个要注意的是 Agent Observability 那三个层次的区分：**观测**（看 agent 在做什么）、**evaluations**（持续为响应质量打分，是离线/在线的质量度量）、**guards**（实时运行、执行策略、拦截行为）——前者是"事后看清"，后两者是"事先拦住"，文中"before your customers do"就是这个意思。还有一段容易被跳过的实操信息：三种身份各有不同的入口，Cloud 用户直接可用；**Enterprise / OSS 用户需要建一个 Cloud 账号再一键连回本地 Grafana**（这是常见的误解点，AI 特性并不完全跑在本地）；完全没有账号的人可以用 Grafana Play 免注册试用——这是评估这类工具最省事的方式，先玩再决定要不要注册。

---

## 总结

**关键结论**

- 可观测性传统上是在代码上线之后才被"附加"上去的，但随着 agentic 运营的兴起，这种做法已不再可持续
- Agent 极大地加快了变更速度——它们写更多代码、发布更多变更、运维更多系统——一切都以一种让规模与复杂度叠加的速度推进
- 目标是在你 AI 旅程的任何位置给予支持

**行文脉络**

- 在你喜欢的每个工作日都有重磅 AI 公告

*（本段由正文结构与核心要点自动整理。）*
