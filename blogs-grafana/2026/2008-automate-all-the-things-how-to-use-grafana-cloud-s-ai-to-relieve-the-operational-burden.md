# 自动化一切：如何用 Grafana Cloud 的 AI 减轻运营负担

> 原文标题：Automate all the things: How to use Grafana Cloud's AI to relieve the operational burden
> 原文链接：https://grafana.com/blog/automate-all-the-things-how-to-use-grafana-cloud-s-ai-to-relieve-the-operational-burden/
> 发布日期：2026-07-29

---


## 核心要点

- DORA 2025 年的研究把 AI 描述为放大器：它可以提升软件交付吞吐量，但也会放大薄弱的反馈回路与下游瓶颈
- 这其实有很好的理由：当失败原因模糊时，开发者必须停下手上正在做的事，去判断它是无害的噪声，还是应当暂缓发布的原因
- 而如果没有强健的测试、清晰的反馈与可靠的控制，它实际上可能导致更多不稳定
- 你在发布前执行同样的检查、每天早上汇总同样的状态更新、或在测试套件跑完后复查同一组信号
- 借助现已正式发布（GA）的 Assistant Automations，你可以保存一个 Assistant prompt，并手动运行或按周期调度运行

## 导读

持续集成与持续交付（CI/CD）极大地改变了我们交付软件的方式。但一旦代码到达生产环境，运营工作依然出人意料地手工化。工程师持续监控系统、调查异常行为、判断哪些问题需要行动。（全文分 1 个小节展开。）

---

而这正是 AI 驱动自动化的下一个机会所在。

例如，在今天的 CI/CD 工作流里，有人刷新流水线页面看队列有没有前进。另一个人重跑一个失败的测试，因为"大概是 flaky"。团队里还有第三个人在比较今天的构建时间与上周的。然后第四个人去读日志、检查最近的 pull request，并在 Slack 里发一条更新。

这其实有很好的理由：当失败原因模糊时，开发者必须停下手上正在做的事，去判断它是无害的噪声，还是应当暂缓发布的原因。问题在于，我们把流水线自动化了，但没有自动化它所索取的**注意力**。

这个缺口在今天更加重要，因为团队正用 AI 更快地产出变更。[DORA 2025 年的研究](https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report)把 AI 描述为放大器：它可以提升软件交付吞吐量，但也会放大薄弱的反馈回路与下游瓶颈。本质上，更多代码进入交付系统并不会自动产生更多价值。而如果没有强健的测试、清晰的反馈与可靠的控制，它实际上可能导致更多不稳定。

因此，自动化的下一个机会不是又一个执行已知步骤的脚本。而是一个**自适应的交付回路**：它观察正在发生什么、理解什么是正常、调查有意义的异常，并把人采取行动所需的证据交到人手里。

Grafana Cloud 的 AI 能力可以帮你构建这个回路。它们可以：

- 自动化重复性的运营检查
- 持续观察生产遥测
- 跨你的可观测性数据与已连接的开发工具调查异常
- 把结果带回你的团队

目标不是把运维生产系统的责任交出去。而是卸载监控、分诊与调查这些重复工作——同时不失去问责制。本文中我将展示如何借助 [Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=automate-all-the-things-how-to-use-grafana-cloud-s-ai-to-relieve-the-operational-burden&plcmt=in-text) 的一些最新更新（包括新的 Automations、Watchers 与 Workspace 特性）、[Assistant Investigations](https://grafana.com/products/cloud/investigations/?pg=automate-all-the-things-how-to-use-grafana-cloud-s-ai-to-relieve-the-operational-burden&plcmt=in-text) 与 [Agent Observability](https://grafana.com/products/cloud/agent-observability/?pg=automate-all-the-things-how-to-use-grafana-cloud-s-ai-to-relieve-the-operational-burden&plcmt=in-text) 来做到这一点。

## 把重复的发布检查变成 automation

许多交付任务是可预测的。你在发布前执行同样的检查、每天早上汇总同样的状态更新、或在测试套件跑完后复查同一组信号。输入可能会变，但流程永远不变。

借助现已正式发布（GA）的 [Assistant Automations](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/guides/automations/?pg=automate-all-the-things-how-to-use-grafana-cloud-s-ai-to-relieve-the-operational-burden&plcmt=in-text)，你可以保存一个 Assistant prompt，并手动运行或按周期调度运行。每次运行都有专属的对话与历史，于是你可以检查输出，而不是让它消失在一个临时任务日志里。你还可以设置一个 automation，在它完成、失败或需要批准时通知某个 Slack channel 或给你发私信。

举个例子，假设你在一个平台团队。你可以把一份发布就绪简报安排在每天工作日开始时运行，prompt 大致如下：

> *总结 checkout 服务过去 24 小时的运营健康度。强调新增事故、反复出现的告警、延迟回退、异常错误模式，以及任何未解决的调查。结果控制在 250 词以内，并把今天最可能需要关注的问题放在最前面。*

具体能拿到哪些数据，取决于你的 CI/CD 系统与开发工具如何连接到 Grafana Cloud。但一旦相关的 metrics、logs 与上下文对 Assistant 可用，你的团队就不再需要记得那份清单、逐个系统去访问、再为其他人重写结果。

这是一个小改动却有大效果，因为它给了你开始一天所需的一切，并让你不必自己去汇总所有数据。而这里的目标不是取代工程判断。有了 Automations，你可以确保判断从一个准备好的简报开始，而不是从一个空白浏览器标签页和一场翻箱倒柜式的搜寻开始。

下图示意"手工注意力"与"自适应交付回路"的差别：

```
   今天：流水线自动了，注意力没有
   ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐
   │ 人 A    │  │ 人 B    │  │ 人 C    │  │ 人 D    │
   │ 刷队列  │  │ 重跑    │  │ 比构建  │  │ 读日志  │
   │ 页面    │  │ flaky   │  │ 时间    │  │ 发 Slack│
   └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘
        └────────────┴─────┬──────┴────────────┘
                           ▼
              失败模糊 → 开发者必须停下手上的活
              判断：无害噪声 还是 暂缓发布
              （瓶颈 = 人的注意力，不是流水线）

   目标：自适应交付回路
   ┌──────────────────────────────────────────────────────────┐
   │ ① 观察   持续看生产遥测                                  │
   │ ② 理解   知道"正常"长什么样                              │
   │ ③ 调查   对有意义的异常做跨数据源/开发工具的排查         │
   │ ④ 交付   把结论与证据带回团队（Slack / DM / 审批）       │
   └──────────────────────────────────────────────────────────┘
              │                                    ▲
              │  Automations（prompt + 周期调度）  │
              │  Watchers（持续观察）              │ 仍然是人的判断
              │  Investigations（深度调查）        │ 只是起点已备好
              └────────────────────────────────────┘
```

> 💡 **译注**：这篇的关键论点浓缩在一句话里：**"我们把流水线自动化了，但没有自动化它所索取的注意力"**（we automated the pipeline, but we didn't automate the attention it demands）。这是一个很值得记住的区分——CI/CD 自动化的是**执行**（跑测试、构建、部署这些已知步骤），而没自动化的是**判断**（这次失败重要吗？要不要拦发布？）。文中四个人的例子把这个成本具象化了：刷页面、重跑 flaky、比构建时间、读日志发 Slack，这四件事没有一件是"难"的，但都需要同一种稀缺资源：人的注意力。所以它提出的自动化形态不是"再写一个脚本"，而是**自适应交付回路**——注意这四步的顺序：观察 → 理解正常 → 调查异常 → 交付证据，重点是第②步"理解什么是正常"，没有基线就无从判断异常，这也是为什么它必须建立在已有遥测之上。另一个值得记住的引用是 DORA 2025 把 AI 称为 **amplifier（放大器）**：它放大吞吐，也同样放大薄弱的反馈回路和下游瓶颈——这意味着引入 AI 后，**测试与反馈的质量**变得比之前更关键，而不是更不重要。实操层面，Automations 有个容易被忽视的设计价值：**每次运行都有独立对话与历史**，所以输出可追溯可复查，而不是像 cron 脚本那样结果烂在日志里；再加上"完成/失败/需批准"三种通知时机，才让它真正能被纳入流程。

---

## 总结

**关键结论**

- DORA 2025 年的研究把 AI 描述为放大器：它可以提升软件交付吞吐量，但也会放大薄弱的反馈回路与下游瓶颈
- 这其实有很好的理由：当失败原因模糊时，开发者必须停下手上正在做的事，去判断它是无害的噪声，还是应当暂缓发布的原因
- 而如果没有强健的测试、清晰的反馈与可靠的控制，它实际上可能导致更多不稳定

**行文脉络**

- 把重复的发布检查变成 automation

*（本段由正文结构与核心要点自动整理。）*
