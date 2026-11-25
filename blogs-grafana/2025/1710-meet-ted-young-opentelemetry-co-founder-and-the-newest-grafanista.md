# 认识 Ted Young：OpenTelemetry 联合创始人，也是最新的一位 Grafanista

> 原文标题：Meet Ted Young, OpenTelemetry co-founder and the newest Grafanista
> 原文链接：https://grafana.com/blog/meet-ted-young-opentelemetry-co-founder-and-the-newest-grafanista/
> 发布日期：2025-03-28

---


## 核心要点

- 随着 KubeCon + CloudNativeCon Europe 2025 即将召开，没有人比 Ted Young 更适合聊聊 OpenTelemetry 的现状
- 实际上我正是从那里开始接触计算机运维的，比如 3D 动画与视觉特效
- 业余时间我不再做动画了，但我做真人拍摄的东西，是那种 80 年代复古奇幻风
- 如果你想让这件事真正可行，那这些系统产出的遥测数据就必须是统一的
- 短短几年间，OpenTelemetry 已成为仅次于 Kubernetes 的第二大 CNCF 项目，并正在成为采集与导出遥测数据的行业标准

## 导读

短短几年间，OpenTelemetry 已成为仅次于 Kubernetes 的[第二大 CNCF 项目](https://www.cncf.io/blog/2025/01/29/2024-year-in-review-of-cncf-and-top-30-open-source-project-velocity/)，并正在成为采集与导出遥测数据的行业标准。随着 [KubeCon + CloudNativeCon Europe 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 即将召开，没有人比 Ted Young 更适合聊聊 OpenTelemetry 的现状。

---

Ted 是 OpenTelemetry 的联合创始人，并在 [OpenTelemetry 治理委员会](https://github.com/open-telemetry/community/blob/main/community-members.md)任职。我们也很高兴地宣布，他也是最新的一位 Grafanista——本月以 Developer Programs Director 的身份加入了 Grafana Labs。

在这次问答中，你会了解更多关于 Ted 为何加入 Grafana Labs，以及他希望在这里达成什么。你还会了解到他为何对 OpenTelemetry 的未来如此兴奋、他在 KubeCon 最期待什么，甚至还能听到一些他在技术之外的兴趣——从早年做动画师，到如今拍摄受《魔幻迷宫》（Labyrinth）等儿童经典启发的影片。

**你是怎么进入技术行业的？**

我以前做动画师，非常有趣。实际上我正是从那里开始接触计算机运维的，比如 3D 动画与视觉特效。这看起来可能和互联网那套东西完全不搭，但你在我们这个圈子里遇到的所有运维问题，在那个圈子里同样会遇到。你有那些巨型服务器农场要尽可能压满利用率，有一堆互相独立的工作负载要共享同一批资源。所有东西都在争抢，随之而来的各种乱七八糟的状况，以及所有人都在问："为什么这么慢？天啊，为什么这么慢？！"

然后我转到互联网领域，遇到的问题一模一样，对吧？大系统，所有用户同时在使用。每个人都在问："为什么这么慢？为什么不好使？"

**那这又是怎么把你引向 OpenTelemetry 的？**

进入 OpenTelemetry 之前，我在做一个叫 [Cloud Foundry](https://www.cloudfoundry.org/) 的产品，它有点像 Heroku 遇上 Kubernetes——也就是容器、容器调度，以及所有那些有趣的"分布式操作系统"的东西，我到今天仍然很喜欢。但在那整个过程中，我开始对我们用来观测和调试这些系统的工具感到非常沮丧。感觉我们既没有好工具，甚至对"好工具应该长什么样"都没有一个好的模型。

正是这一点促使我投入 [OpenTracing](https://opentracing.io/)，而它后来演变成了 OpenTelemetry。现在我要来 Grafana 了——在我心里，这家公司对于"这一切应该如何工作、如何组合在一起"有着非常出色的模型。

**再多讲讲 OpenTelemetry 的历程吧——它从哪里起步，现在到了哪里。**

其中一部分是关于我们如何观测系统。人们常谈"可观测性三大支柱"，但我不喜欢这个模型，因为它听起来像是背后有什么宏大计划。我更愿意称它为可观测性的"三个浏览器标签页"，因为这听起来更接近实情：它是随着时间自然生长出来的、一种临时拼凑的东西。

传统的孤岛式做法并不是好办法，因为当我们真正观测系统时，并不是"我有个日志问题，去看看日志"，也不是"我有个指标问题，去看看指标"。我遇到的是一个系统问题，我需要看我的系统，这意味着我需要吸收所有这些数据并把它们综合起来。

作为运维者，我有一套工作流，要在所有这些不同工具之间来回穿梭，才能理解发生了什么。如果你想让这件事真正可行，那这些系统产出的遥测数据就必须是统一的。你的 Trace、指标与日志必须都彼此连接，这样才能喂给一个后端，由它综合成对"正在发生什么"的整体视图，并让你在这些不同信号之间无缝切换。那才是一个设计良好的世界——你的工具与你真正想做的事相匹配。

我们想推动行业走向这个设计良好的世界，因为这样我们才能开始利用机器学习与 AI 这类花哨东西，去承接大量人脑并不擅长的工作。我们可以用计算机去寻找相关性，而不是老派做法——用肉眼盯着那些弯弯曲曲的线条。靠肉眼加曲线你也能走得挺远，但如果有价值百万美元的算力，你能走得远得多。

**你刚才稍微提到了，那么在加入之前，你对 Grafana Labs 的印象如何？**

我注意到的主要一点是 Grafana 对开源的承诺。我一直都在开源领域工作，某些东西之所以应该开源，是有根本原因的。有些公司采用开源是被迫的，出于那些根本原因；但问题在于，当你往这些公司的食物链上游走得足够远，就会碰到一些决策者，他们本人并不特别熟悉开源怎么运作、这个领域怎么运作、这些社区怎么运作。而 Grafana 真正独特的地方在于，你可以一路走到公司最高层，发现那里的人对开源有亲身经验，且真正从骨子里理解它。

**你说"根本原因"，是指让东西能协同工作这一点，还是有更多含义？**

有一场根本性的转变已经持续一段时间了：对用户、对任何运维软件的人来说，如果要把某个库编译进自己的应用、要在自己网络上跑某个服务、要运维某个东西，仅出于安全原因，他们就需要那个软件是开源的。他们需要能够审计它。

而这正在成为任何运行软件的人越来越硬性的要求：如果我要运行你的软件，我就需要拿到源代码。所以无论你是一家认为开源很棒的公司，还是一家认为开源很邪门的公司，只要你希望别人真的去运行它，你终究还是得把它以开源形式交付出去。从这个意义上说，围绕终端用户真正自己运行的那部分软件，开源有一条硬性的根本要求。

**明白了。所以你才刚来几周，早期印象与预期相符吗？**

不只是相符，我简直印象深刻到不行。这里的人很棒，我至今遇到的每个人都很好。而且看到 Grafana 实际是如何组织的、如何鼓励大量个人主动性——它看起来是一家真正把大量决策权往下推的公司，这一点其它公司做不到。感觉在 Grafana，你职位越高，你的工作就越是给工程师、设计师与产品人员提供上下文，让他们理解什么是有价值的、理解我们共同奔向的叙事，然后每个人都成为那个更大叙事中自己的叙事者。

这对我来说很独特。我其实还没在哪个地方见过做到 Grafana 这种程度的，而且看起来对它很有效。所以我对此非常兴奋。

**那你希望在这里达成什么？**

我会继续聚焦 OpenTelemetry。我是这个项目的联合创始人，也在治理委员会里，所以你可以把我看成 OpenTelemetry 的项目管理者之一。我试着为那个项目设定方向，而我们在 OpenTelemetry 里设定方向的方式与 Grafana 类似：我不会坐在那里对社区发号施令，告诉他们该关心什么。

关键在于从社区收集所有需求，搞清楚对所有人来说最重要的是什么、我们有哪些可用资源、应该按什么顺序推进。同时改进我们用来搞清楚这些、并从社区获得反馈的机制，让我们的 roadmap 对终端用户与核心贡献者之外的人更可见一些。

这就是我为 OpenTelemetry 提供的核心价值，我也会试着在 Grafana 内部提供同样的价值——理解 Grafana 的 roadmap、理解我们要往哪里走，以及这与"OpenTelemetry 成为新的无处不在的数据标准"如何对齐，因为这个标准将支撑我们计划提供的所有这些不同产品。这才是我看到价值所在。

**有没有哪个特定领域是你特别想聚焦的？**

尽管 Grafana 是一家很棒的开源公司，但它传统上其实并没有在 OpenTelemetry 上投入很多资源，更多是作为 OpenTelemetry 的下游消费者。所以对齐正在增强，但我特别想帮忙的一件事是开始向上游贡献（upstreaming）：让更多人直接作为贡献者参与 OpenTelemetry，把我们从那个社区更紧密地编织在一起。

**我了解到你要去 KubeCon EU。你最期待什么？**

我一向是以 CNCF 项目核心维护者的身份去的。KubeCon 算是我们的主场，老实说，到这个阶段我最兴奋的就是见到朋友们。你所有的伙伴都在，而我们作为一个社区是全球分布的，KubeCon 是我能见到某些人的少数场合之一。

我要说，OpenTelemetry 有一个很大的展位，我们叫它"the Observatory"。所以如果谁要去 KubeCon，我真的很建议去展厅里找到 Observatory，那是个能让你的所有问题都得到解答的好地方。那里一直由 OpenTelemetry 核心维护者值守，我们还会有一份小组讨论之类的日程安排。

我也会在 [Grafana 展位](https://grafana.com/blog/2025/03/21/grafana-labs-at-kubecon-prometheus-opentelemetry-ai-and-more/?pg=meet-ted-young-opentelemetry-co-founder-and-the-newest-grafanista&plcmt=in-text)，所以我时间会在这两个地方之间分配。

**OpenTelemetry 有什么即将到来的东西是你最兴奋的？**

太多了，实在太多！我非常兴奋于把 profiling 加入成为一个信号，这非常重要。[OpAMP](https://opentelemetry.io/docs/specs/opamp/)——我们的控制平面协议——已经 beta 有一段时间了，但它价值巨大。这是 Grafana 在 [Fleet Management](https://grafana.com/blog/2025/03/12/telemetry-pipeline-management-at-any-scale-fleet-management-in-grafana-cloud-is-generally-available/?pg=meet-ted-young-opentelemetry-co-founder-and-the-newest-grafanista&plcmt=in-text) 与 [Adaptive Telemetry](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=meet-ted-young-opentelemetry-co-founder-and-the-newest-grafanista&plcmt=in-text) 上真正能借力的东西。我看到它能为 collector 启用 Fleet Management 的控制平面，这是一项非常有价值的能力。

随着 AI 产品走向市场，GenAI 的关注度出现了爆发式增长。我们看到一个新的社区群体，专注于观测 AI 系统并让它们更高效。这是 OTel 中一个有趣且在成长的部分。此外还有客户端遥测与 RUM。OpenTelemetry 传统上也许过于偏向服务端，但我们正在重启客户端方面的努力。所以我很期待看到这件事发生。

**真多啊。好，最后一个问题：你已经提到过动画师背景，还有什么有趣的事实值得大家知道吗？**

我是个电影制作者。业余时间我不再做动画了，但我做真人拍摄的东西，是那种 80 年代复古奇幻风。所以如果你想到《魔幻迷宫》、《黑水晶》（The Dark Crystal）、《大魔域》（The NeverEnding Story），我真的很爱那一类。所以业余时间我喜欢拍短片和电影。我有一部短片正在参加影展，叫"Felix the Fox"，希望能在网上放出，也许夏末吧。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图梳理了文中提到的 OpenTelemetry 演进脉络与 Grafana 的交汇点：

```
   OpenTracing ──合并/演进──▶ OpenTelemetry ──▶ 成为 CNCF 第二大项目
        │                          │
        │                          ├── 现有信号：traces / metrics / logs
        │                          ├── 新增中：profiles（Ted 最看重）
        │                          ├── 控制平面：OpAMP（长期 beta）
        │                          ├── 客户端/RUM（正在重启投入）
        │                          └── GenAI 语义约定与新社区
        │                          │
        ▼                          ▼
   "三个浏览器标签页"        Grafana 侧的下游应用
   （而非三大支柱）          ├── Fleet Management（借 OpAMP 做 collector 控制平面）
                             ├── Adaptive Telemetry（降噪降本）
                             └── 目标：从"下游消费者"转向"上游贡献者"
```

> 💡 **译注**：Ted 说的"三个浏览器标签页"（three browser tabs）是对"三大支柱"（three pillars）说法的反讽：pillars 暗示这是经过设计的分层架构，而现实中 logs/metrics/traces 更像是历史上各自独立演化、在工程师浏览器里并列存在的三套系统。这也解释了为什么 OpenTelemetry 的核心目标之一是**信号统一**——让不同信号共享 Resource、Context 与语义约定，从而能在后端做关联（correlation）而不是靠人肉跳转。

> 💡 **译注**：**OpAMP**（Open Agent Management Protocol）是 OpenTelemetry 的**控制平面**协议，方向与 OTLP 相反：OTLP 传的是遥测数据（数据平面），OpAMP 传的是"远端配置下发、agent 状态上报、包升级"等指令。Fleet Management 正是基于 OpAMP 实现对成千上万个 collector 的集中配置管理，因此 Ted 把它看作 Grafana 能直接受益的部分。

---

## 总结

**关键结论**

- 随着 KubeCon + CloudNativeCon Europe 2025 即将召开，没有人比 Ted Young 更适合聊聊 OpenTelemetry 的现状
- 实际上我正是从那里开始接触计算机运维的，比如 3D 动画与视觉特效
- 业余时间我不再做动画了，但我做真人拍摄的东西，是那种 80 年代复古奇幻风

*（本段由正文结构与核心要点自动整理。）*
