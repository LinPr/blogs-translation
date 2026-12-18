# 用一款大战略游戏学 OpenTelemetry 追踪：Game of Traces 介绍

> 原文标题：Learn OpenTelemetry tracing through a grand strategy game: introducing Game of Traces
> 原文链接：https://grafana.com/blog/learn-opentelemetry-tracing-through-a-grand-strategy-game-introducing-game-of-traces/
> 发布日期：2025-08-11

---


## 核心要点

- 1. 首都（Capitals） 是游戏中的权力中枢
- 2. 村庄（Villages） 本质上是小型首都，但有几个关键差异
- 3. 战争地图（war map） 是玩家与这一系列 Flask 服务器交互的入口
- 4. AI 是另一个 Flask 服务器，它充当自己的战争地图
- 5. 最后但同样重要：OpenTelemetry 与开源 Grafana LGTM Stack

## 导读

1. 首都（Capitals） 是游戏中的权力中枢；2. 村庄（Villages） 本质上是小型首都，但有几个关键差异；3. 战争地图（war map） 是玩家与这一系列 Flask 服务器交互的入口。全文分 8 个小节展开。

---

追踪（trace）永远记得！

好吧好吧，我会尽量在这篇文章里少用《权力的游戏》的梗，但这句话确实很有道理。

在可观测性中，trace 是遥测信号的"何时"与"何地"，让我们能跟踪微服务架构内服务之间交互的状态。这使 trace 成为发现瓶颈与互连问题的理想可观测性信号。

然而 trace 的挑战在于，它往往伴随着陡峭的学习曲线——尤其是对刚接触可观测性的人。主要原因在于，除非我们谈物流或自驾旅行，否则很难把 trace 与现实世界的概念联系起来。但那有什么意思呢？

在 Grafana Labs，我是一名开发者布道师（developer advocate），工作中很大一部分就是向我们的最终用户学习和教授可观测性的支柱。在个人生活中，我也热爱大战略游戏：《全面战争：战锤 III》、《文明》系列、《太阳帝国的原罪》（这个更偏混合类型）。你说得出名字的，我都在玩。

最近，我一直在把这两件事融合起来，创造能教工程师可观测性基础的战略游戏。去年我（与同为开发者布道师的 Tom Glenn 一起）做了 [Quest World](https://grafana.com/blog/2024/11/20/metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel/?pg=learn-opentelemetry-tracing-through-a-grand-strategy-game-introducing-game-of-traces&plcmt=in-text)——一个用 [OpenTelemetry](https://opentelemetry.io/)、[Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 与 Grafana LGTM（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）的互动游戏。

而现在，我把同样的方式用到追踪上。

本文中，我会带你走过 Game of Traces——一款你可以玩着学 OpenTelemetry 追踪关键概念的大战略游戏，当然，顺路还要英勇地保卫几个王国。

![Game of Traces logo](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F350x350%2F55b219645d%2Fgame-of-traces-logo_2.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=1024&q=75)

## 但首先，它是怎么运作的？

在大战略游戏里，你在定居点内积攒兵力，然后派它们去攻占新的城镇与领土，一路征服直到敌方首都。这让我想到：如果我们做一款大战略游戏，把每个首都与村庄都做成一个 service，并给每一个都用 OpenTelemetry（OTel）追踪插桩，会怎样？我们就能跟踪战斗展开的过程：胜与负，以及与 AI 对手的交互。于是，Game of Traces 诞生了！

我通常把"它如何运作"留到文章末尾讲，但在这里理解底层机制很重要，才能看懂 trace 是如何跟踪游戏状态的。

![Game of Traces 玩法示意图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1000x1000%2F767ff12b11%2Fgame-of-traces-diagram.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

我们来拆解各个组件：

1. **首都（Capitals）** 是游戏中的权力中枢。玩家在这里收集资源、消耗资源来创建军队。在这个游戏里，只有首都才能造军队。一个首都本质上就是一个 [Python Flask 服务器](https://github.com/grafana/alloy-scenarios/blob/main/game-of-tracing/app/location_server.py)，带有一系列 API 端点，与之交互就能制造不同的游戏事件（后面会详细讲）。首都通过一系列 API 端点与若干村庄相连，这些端点构成了我们的游戏地图。一旦首都被攻占，该玩家的游戏就结束了。
2. **村庄（Villages）** 本质上是小型首都，但有几个关键差异。它们初始中立，带一支预定义的军队。一旦被占领，它们会自动产出资源，可以送回首都（你玩的时候就能看到这个机制如何运作）。它们不能造军队，但可以驻留从首都来的玩家军队作为防御。它们同样是互相连接的 Flask 服务器——事实上，它们由同一份源码构建。我们用[游戏配置](https://github.com/grafana/alloy-scenarios/blob/main/game-of-tracing/app/game_config.py)来定义一个 Flask 服务器扮演的角色。
3. **战争地图（war map）** 是玩家与这一系列 Flask 服务器交互的入口。它本身也是一个 Flask 服务器，承载[大地图 UI](https://github.com/grafana/alloy-scenarios/tree/main/game-of-tracing/war_map)。战争地图支持一对一的人类对战，以及人类与 AI 对手的一对一对战。
4. **AI** 是另一个 [Flask 服务器](https://github.com/grafana/alloy-scenarios/tree/main/game-of-tracing/ai_opponent)，它充当自己的战争地图。它赋予 AI 与自己的首都及村庄交互的能力，并基于一棵加权决策树与你对局，权重取决于游戏进行到多深。
5. 最后但同样重要：OpenTelemetry 与开源 Grafana LGTM Stack。我们手工为架构内每个 Flask 服务器插桩，以 [OpenTelemetry 协议（OTLP）](https://opentelemetry.io/docs/specs/otel/protocol/)格式生成 metrics、logs 与 traces。我们用这些遥测信号监控游戏的关键环节，比如军队行军、资源送回首都、以及与 AI 的交互。剧透一下：你会学到的是，**trace 把这些信号串在一起**，正如我们监控自己军队的进展。

## 游戏搭建

要在本地玩这个游戏，你只需要 Docker。搭建说明在[这里](https://github.com/grafana/alloy-scenarios/blob/main/game-of-tracing/README.md#running-the-demo)。或者，如果你不想在本地部署，可以用 [Killercoda](https://killercoda.com/grafana-labs/course/workshops/game-of-traces) 在线运行。

**无论你是在本地玩还是通过 Killercoda 玩，都要确保导入随附的 V2 Dashboard。** 它在一个界面里展示所有遥测信号，同时也演示了 [Grafana 12](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=learn-opentelemetry-tracing-through-a-grand-strategy-game-introducing-game-of-traces&plcmt=in-text) 引入的一些新[动态 dashboard 特性](https://grafana.com/blog/2025/05/07/dynamic-dashboards-grafana-12/?pg=learn-opentelemetry-tracing-through-a-grand-strategy-game-introducing-game-of-traces&plcmt=in-text)。

![v2 dashboard 截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1239%2F089175af40%2Fgame-of-traces-v2-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

## 开始游戏

好，趁冬天还没到，我们最好赶紧开打。有两个主要界面：

1. 游戏本体，运行 `docker compose` 之后可在 [http://localhost:8080](http://localhost:8080/) 访问（确保你已经按"游戏搭建"的步骤做过）。
2. 你在搭建时安装的 Grafana dashboard。

我们先聚焦游戏 UI。系统会要求你选择阵营。

![选择阵营步骤截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1255%2F7f7268bbaf%2Fgame-of-traces-choose-your-faction.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

选定之后你就能进入游戏，迎面而来的是战争地图。

![战争地图截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1070%2Fcc29414784%2Fgame-of-traces-war-of-kingdoms-map.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

如果你是单人玩，我建议启用 AI 对手。

该开始玩了：

1. 收集资源
2. 创建军队
3. 把军队移动到村庄以占领它们
4. 把资源送回首都，造更多军队
5. 在首都攒够足够的军队后使用全面进攻（all-out attack），把部队送上通往敌方首都的战争之路（我个人最喜欢这个，因为能生成有意思的 trace）

等你赢过或输过之后，回来读本文的下一节！

## 我说过这是一场 trace 的游戏！

你回来了！你要么是南北王国大战的胜者，要么是败者。我们来看看如何用战斗来理解追踪是怎么运作的。

你常做的一个动作是把军队移去占领村庄。在幕后，这个动作被表示为一条 trace。我们在 Player Decisions 表里找一条这样的动作。选中那个 trace ID，它会带你到 [Grafana traces 视图 panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/traces/?pg=blog&plcmt=body-txt)。

![traces panel 截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x893%2F97ec5804d5%2Fgame-of-traces-view-panel.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

这条 trace 让我们理解发起这次移动时，底下的服务是按什么流程被调用的。trace 由一组 [span](https://grafana.com/blog/2024/08/15/all-about-span-events-what-they-are-and-how-to-query-them/?pg=learn-opentelemetry-tracing-through-a-grand-strategy-game-introducing-game-of-traces&plcmt=in-text) 构成。

我们从最顶端开始，也就是所谓的**父 span（parent span）**。父 span 来自我们的 `war_map` service，它向 `northern-capital` 发请求，指令其向 `village-2` 发起移动。我们可以看到 `northern-capital` 调用了 `village-2` 的 `receive_army` 端点来完成这次移动。span 的颜色表示它属于哪个 service。如你所见，**上下文（context）** 在填充 trace 内的 span 时非常重要。如果当前 span 没有前一个 span 的上下文，事件链就断了，我们就失去了跨服务跟踪 API 调用与函数调用的能力。

好，我们能看到一支军队移动到了 `village-2`，但那场战斗里到底发生了什么？这就轮到 **span 属性（span attributes）** 出场了。要查看 span 属性，选中 `village-2` 的 `receive_army` 并展开 span attributes 下拉框。

![span 属性截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1172x754%2Ffc0afc8fc2%2Fgame-of-traces-span-attributes.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

span 属性是键值对，为某个特定 span 提供进一步上下文。span 属性是可选的，但在判断特定变量或 API 调用的状态时极其有用。在我们的场景中，它让我们能跟踪发生的那场战斗。可以看到北方首都派出了一支 4 人的军队，击败了 `village-2` 的 3 人军队。这是一次成功的进攻，留下 1 支军队驻守被占领的村庄。

一条 trace 还能让你生成节点图（node graph）来理解服务流转，也能汇总[速率、错误与持续时间（RED）指标](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/investigate/choose-red-metric/?pg=blog&plcmt=body-txt)。

![节点图截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1882x462%2F266b9efef7%2Fgames-of-traces-node-graph.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

在我们的游戏语境中，我们通过把 span 类型设为 error 来表示失败的战斗。这样就能看到一局游戏里有多少场战斗成功、多少失败。

![用 RED 指标跟踪战斗的截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1071%2F1ae710a2a6%2Fgame-of-traces-set-span-type-to-error.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

## 借三光之光！

OpenTelemetry 最大的优势之一，是遥测信号之间的关联（在我们的例子里是 traces、logs 与 metrics），而这种能力基本上是开箱即用的。如果你在一个 span 的上下文中生成日志，这些日志会自动把 trace ID 与 span ID 作为属性带上。metrics 有类似的关联方法，但我们先聚焦 trace 到日志。

![trace 到 logs 关联的截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x991%2Fe7b2a0945c%2Fgame-of-traces-to-logs.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

在 LGTM stack 中，我们提供了[在 Tempo 中存储的 trace 与 Loki 中存储的日志之间做关联](https://grafana.com/docs/grafana-cloud/send-data/traces/use-traces-with-grafana/?pg=blog&plcmt=body-txt#link-traces-and-logs)的能力。以我们的战斗 span 为例（从没想过我会在一句话里这么说），我们可以为该 span 选择日志。这会自动用 span ID 或 trace ID（或两者，取决于你的数据源配置）去查询 Loki，从而给出战斗 span 发生那一刻 `village-2` 的日志。我们能看到那场战斗的历史日志记录。

最后，我们看看 [trace 到指标](https://grafana.com/docs/grafana-cloud/send-data/traces/use-traces-with-grafana/?pg=learn-opentelemetry-tracing-through-a-grand-strategy-game-introducing-game-of-traces&plcmt=in-text#link-traces-and-metrics)。这在 OpenTelemetry 与 Prometheus 里是通过 **exemplar** 实现的。一个 [exemplar](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=blog&plcmt=body-txt) 是某个时间区间内某次测量所对应的、具体的代表性 trace。metrics 擅长给你系统的聚合视图，traces 擅长给你单次请求的细粒度视图；exemplar 就是把两者连起来的手段。

![exemplar 截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x735%2F7a8f2dcd19%2Fgames-of-traces-exemplar.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

在我们的场景里，随着战斗发生，我们会生成每个村庄的战斗总数。这个指标是在 `receive_army` 战斗 span 的作用域内更新的。于是当读取该指标时，我们就能得到 trace ID 与 span ID，作为 exemplar 存入 Prometheus/Mimir。Grafana 允许我们把 exemplar 叠加在折线图上，这样就能看到每个村庄战斗总数的时间线，然后下钻到某条具体 trace 去理解那场战斗里究竟发生了什么。

连续剖析（Continuous profiles）是这里唯一缺失的信号，但我打算用 [Grafana 的 OpenTelemetry Profiling 库](https://github.com/grafana/otel-profiling-python)把这部分加上。敬请期待！

## 一场战斗是一连串因果

我们引入的最后一个特性（我说"我们"，是因为这个点子来自我们常驻的追踪专家之一 Hedley Simons）是 [span link](https://opentelemetry.io/docs/concepts/signals/traces/#span-links)。link 是可选的，实现起来可能更有挑战。本质上，它们的作用是在**不处于直接父子层级**的 span 之间建立关系。与父子关系（同步且层级化）不同，link 更灵活，可以跨越不同 trace 或不同时间段连接 span。这在我们的场景中尤为有用，因为它通过把玩家在整个游戏过程中的动作串起来，让玩法成为一个整体。

我们先看看 link 在 Grafana 里如何呈现。

![span link 截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1008%2F461a5a2616%2Fgame-of-traces-span-links.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

如你所见，我们最后那次全面进攻带有一个 span link。它引用的是玩家在游戏序列中的上一个动作。于是我们可以逆序把整局游戏追溯到最开始的那步。

那么这让我们能做什么？嗯，这不是 Tempo 查询 API 的实际用法，但它让我们做出了一个**回放（replay）** 特性。

![可视化游戏回放截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1098%2F2a8b5c6025%2Fgame-of-traces-visual-game-replay.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

战争地图会在 Tempo 中搜索某个特定的 game session ID（它作为属性存在每个 span 上）。然后它用 span link 从 Tempo 逆序取出 link 里的每一条 trace，再把这个顺序反转过来。这样我们就能逐步回放玩家在这局游戏中的动作。

## 尘埃落定，正好反思

构建这个 demo 时，我自己的"啊哈！"时刻出现在设计游戏 AI 以及它如何与游戏机制交互的过程中。当时很难知道那组决策权重会如何影响 AI 的行为——AI 会不会卡在重复同一个机制上，或者无法与某个 Flask 服务器（首都或村庄）交互。

![表示 AI 决策周期的 trace 截图](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1050%2F905555623f%2Fgame-of-traces-ai-decision-cycle.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

trace 让我能跟踪 AI 对手在我们对局中的决策。我很早就发现，我第一版 AI 对手对玩家的迫近威胁反应不够快。如果它没能识别出一次全面进攻，或某个村庄在其首都附近被占领，它就会继续被动地收集资源、攻占村庄。修改 AI 行为之后，我能看到它在敌人接近时采取更偏防御的姿态——决策上表现为少花时间收集资源、多在首都造军队。

## 游戏结束……暂时

做这个游戏我玩得很开心。它让我真正钻进 OpenTelemetry 的 Python SDK，理解 trace 与 span 是如何创建的、上下文如何从一个 span 传到另一个 span、metrics 与 logs 又如何绑定到某个 span 上。

我**故意没有**对 [Game of Traces](https://github.com/grafana/alloy-scenarios/tree/main/game-of-tracing) 做自动插桩，这样这套插桩技巧就能适用于各种编程语言。我打算再写一篇后续文章，更深入地讲代码库，覆盖游戏是如何被插桩的。

与此同时，我希望这个游戏能提供一种自下而上学习可观测性及其价值的新方式。下次见，为了北方！

---

下图示意游戏组件与遥测信号如何汇入 LGTM Stack：

```
                       玩家 / 浏览器
                            │
                            ▼
              ┌──────────────────────────┐
              │  war_map（Flask）         │ ← 大地图 UI，玩家入口
              │  父 span 的起点            │   也是 AI 对手的入口
              └────────────┬─────────────┘
                           │ 发起"移动"指令
                           ▼
              ┌──────────────────────────┐
              │  capital（Flask）         │ 造军队、收资源
              │  只能造军队                │
              └────────────┬─────────────┘
                           │ 调用 receive_army
                           ▼
              ┌──────────────────────────┐
              │  village（Flask）         │ 中立起手，被占领后产资源
              │  同一份源码 + game_config  │ 不能造军队，可驻防
              └──────────────────────────┘

  每台 Flask 都被手工插桩，通过 OTLP 输出三类信号
        ┌──────────┬──────────┬──────────┐
        ▼          ▼          ▼
     traces      logs       metrics
    （Tempo）   （Loki）   （Mimir，含 exemplar）
        └──────────┴──────────┘
                   │
                   ▼
        ┌──────────────────────┐
        │  Grafana（统一查询）   │
        │  trace→logs：按 span ID 查 Loki
        │  metrics→trace：exemplar 下钻
        │  span link：跨 trace 串连续动作
        └──────────────────────┘
```

> 💡 **译注**：**这个 demo 最聪明的设计是"每个村庄都是一个独立 service"**。用游戏讲追踪，难点从来不是"trace 长什么样"，而是"为什么需要跨服务追踪"。当你的系统只有一块代码时，一个调用栈就够了，trace 显得多余。而把"首都 → 村庄 A → 村庄 B"这样的游戏动作拆成多个真实 HTTP 服务之后，**同一个用户动作被切碎到多个进程里，调用栈再也连不起来**——此时 trace 的价值变成不言自明的，而不是需要被说服的。这也是为什么原作者说学习曲线陡峭：不是概念难，而是**没有场景**。

> 💡 **译注**：**"上下文（context）断了，事件链就断了"这句话是理解 trace 的核心**。一次移动指令要穿过 `war_map → northern-capital → village-2` 三层，三层各自是个独立进程，彼此只能通过 HTTP 头传递一点信息（`traceparent`）。如果某一层不把收到的 header 继续往下传，或者新建了一个"孤立"的 span，那么在 Grafana 里看到的就不是一条完整的瀑布图，而是**几条互不相干的短链**。排障时这会带来灾难性后果：你看到 `village-2` 慢了 800ms，却不知道这个请求是从哪来的、属于哪个用户的哪次操作。所以"上下文传播"不是可选优化，而是 trace 能不能用的前提。

> 💡 **译注**：**span 属性这段是全文最实用的教学点**。文章说"4 人的军队击败了 3 人的军队，剩 1 支驻守"——这句话的信息**不在任何一条日志里，也不在指标里**，它只存在于 span 的 attributes 中（比如 `attacker_count=4`、`defender_count=3`、`remaining=1`）。这正好点出了三者的分工：**trace 记录"路径与因果"，span 属性记录"这一步的具体参数"**。落到生产环境上，这就是为什么在 span 上加业务字段（订单 ID、重试次数、用户等级、缓存命中与否）极其值得——因为排查一个"为什么这次请求慢"时，你最终要看的往往就是这几个数字。

> 💡 **译注**：**"失败的战斗 = 把 span 状态设为 error"是一个极好的类比，值得迁移到生产实践**。在真实系统里，"业务上的失败"（支付被拒、库存不足、校验未通过）和"技术上的失败"（超时、5xx）常常不是一回事。如果你只依赖 HTTP 状态码，那么"支付被拒但返回 200"这类业务失败在 trace 里就是"成功"的，RED 指标里的 error 率永远是 0。这个游戏的做法提示了一个通用手法：**用 span status / 属性显式标记业务失败**，这样你才能在一张图上同时看到"接口健康"和"业务健康"两条曲线——而这两条曲线的偏离往往才是真问题。

> 💡 **译注**：**span link 那段藏着全文最有工程价值的思路**：怎么用不可变的、只追加的 trace 数据，做出一个"可以倒着走"的回放。做法是：每个 span 都带 `session_id` 属性 → 每一步动作的 span 用 link 指向上一步的 trace → 回放时先按 session ID 找到所有 trace，再沿 link 逆序反查，最后把顺序反转成播放序列。注意作者的坦白——"**这不是 Tempo 查询 API 的实际用法**"。这句话很值得留意：它说明**把追踪数据当"事件日志"来用是一种越界但有效的技巧**。真实排障中偶尔也会这样用（比如用 trace 的父子结构反推"这个用户的操作序列是什么"），但要清楚它的代价：每次回放都是一次 N+1 式的查询链，规模一大就顶不住。

> 💡 **译注**：最后一段的 **"故意不做自动插桩"** 是全文最容易被略过、但对学习者最重要的一句话。自动插桩能让你三分钟就看到漂亮的瀑布图，但也让你**永远不知道那些 span 是怎么被创建出来的**——上下文在哪传、属性谁加的、错误状态谁设的，全都是黑盒。手动插桩一遍（哪怕是像这个游戏一样简单的 Flask 应用），你就会对这些问题有直觉：为什么某个调用没出现在 trace 里（漏了 context 传递）、为什么 span 时间是嵌套的而不是并行的（阻塞调用）、为什么属性丢了（在错误的线程/协程里读 context）。**先把自动化的东西手工做一遍，是理解它的最快路径。**

---

## 总结

**关键结论**

- 1. 首都（Capitals） 是游戏中的权力中枢
- 2. 村庄（Villages） 本质上是小型首都，但有几个关键差异
- 3. 战争地图（war map） 是玩家与这一系列 Flask 服务器交互的入口

**行文脉络**

- 但首先，它是怎么运作的？
- 游戏搭建
- 开始游戏
- 我说过这是一场 trace 的游戏！
- 借三光之光！
- 一场战斗是一连串因果
- 尘埃落定，正好反思
- 游戏结束……暂时

*（本段由正文结构与核心要点自动整理。）*
