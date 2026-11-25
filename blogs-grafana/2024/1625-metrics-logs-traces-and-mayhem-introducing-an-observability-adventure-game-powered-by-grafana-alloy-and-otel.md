# 指标、日志、trace 与混乱：介绍一款由 Grafana Alloy 和 OTel 驱动的可观测性冒险游戏

> 原文标题：Metrics, logs, traces, and mayhem: introducing an observability adventure game powered by Grafana Alloy and OTel
> 原文链接：https://grafana.com/blog/metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel/
> 发布日期：2024-11-21

---


## 核心要点

- 12 月 3 日（周二）13:00 - 14:00
- 12 月 5 日（周四）11:00 - 12:00
- 今年我们还将在 AWS re:Invent 2024 上演示这个游戏！
- 1. 打开链接 2. 注册一个免费 Killercoda 账号 3. 让安装脚本跑完 4. 按照左侧面板的说明操作 5. 点击 next 查看更多说明
- 1. Docker 与 Docker Compose（已安装且为最新） 2. Python 3.12 或更高版本

## 导读

12 月 3 日（周二）13:00 - 14:00；12 月 5 日（周四）11:00 - 12:00；今年我们还将在 AWS re:Invent 2024 上演示这个游戏！。全文分 7 个小节展开。

---

*啊，冒险者！你准备好踏上危险的旅程，穿越可观测性的险恶之地了吗？*

作为 Grafana Labs 的开发者布道师，我们日常的工作就是学习并教授可观测性的几大支柱。我们花了很多时间思考软件工程师怎样才能最好地学会基础。当然，外面已有大量优秀内容——博客、视频和文档——但我们想，是否有办法让学习过程更有互动性、更好玩？

恰好，我们俩都是铁杆玩家。我们习惯把工作上的挑战看作待踏上的任务和待斩杀的怪物。而在游戏世界里，我们觉得可观测性就像一只长着四个头的九头蛇：metrics、logs、traces 和 profiles。

于是灵光一现。

今天，我们激动地介绍 Quest World——一个我们用 OpenTelemetry、Grafana Alloy 和 Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）做出来的互动游戏，可以帮助你和你的团队学习可观测性的基础。

继续读下去，了解你今天就能怎样搭起 Quest World，以及我们在游戏结构、玩家动作和纳入不同可观测性信号方面做出的一些重大架构决策。

今年我们还将在 [AWS re:Invent 2024](https://grafana.com/events/aws-reinvent/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text) 上演示这个游戏！欢迎在以下时段到 AWS Modern Applications & Open Source Zone 找我们，来体验并拿点额外周边：

- 12 月 3 日（周二）13:00 - 14:00
- 12 月 5 日（周四）11:00 - 12:00

## Quest World：一次互动式可观测性冒险

Quest World 是一款文字冒险游戏，但有个转折：你必须用整套 Grafana LGTM 栈来完成任务，击败邪恶巫师。

在不剧透太多的前提下，你的冒险大致像这样：

1. 参观一座小镇
2. 锻造一把剑：metrics 挑战
3. 为那把剑注入力量：logs 挑战
4. 击败巫师

乍看很简单，但留意你的可观测性仪表盘，冒险者！那是你成功的秘密。

### 目标

我们做这个游戏的目标很简单：想提供至少两个必须解决的挑战，同时让你学会那种可观测性数据类型的基础。例如，metrics 帮你理解趋势、加快反应速度；而 logs 让你回顾做过的决定，也许还能发现终端里没有的隐藏线索。

这个冒险建立在开放标准之上，且高度可扩展，所以你可以改造它来满足自己的学习（与教学）需求。比如，我们最近刚把 traces 加进来，用于生成游戏结束后的排行榜（本文后面会细说）。

### 搭建

如果你想自己试试 Quest World，有两条路径可选：

#### 路径一：在线沙箱

我们用 Killercoda 做了一个在线沙箱。它会在线上启动一个自包含环境，让你无需操心依赖就能玩：

<https://killercoda.com/grafana-labs/course/workshops/adventure>

只需：

1. 打开链接
2. 注册一个免费 Killercoda 账号
3. 让安装脚本跑完
4. 按照左侧面板的说明操作
5. 点击 **next** 查看更多说明

#### 路径二：在本地运行冒险

代码完全开源，放在这个 [GitHub 仓库](https://github.com/grafana/adventure)里，所以你可以自己试，甚至扩展这个冒险。

有几个前置条件要留意：

1. Docker 与 Docker Compose（已安装且为最新）
2. Python 3.12 或更高版本

按 [README](https://github.com/grafana/adventure/blob/main/README.md) 里的步骤完成搭建。

## 构建这个冒险

那么，这一切是怎么拼起来的？其实，架构规划好之后进展相当快！我们来看看：

### [Adventure.py](http://Adventure.py)

大部分「混乱」发生在这里。要说明一下，**[adventure.py](http://adventure.py)** 实际上对应仓库里的 **[main.py](http://main.py)** 和 **[otel.py](http://otel.py)**。代码通过定义一个封装所有游戏逻辑与状态管理的 `AdventureGame` 类，做出一个文字冒险游戏。下面是这个游戏是怎么构成的：

#### 游戏结构

- 地点与动作定义在字典 ***self.locations*** 中。每个地点有描述、可用动作，以及可选的、会触发特定游戏逻辑的前置条件或效果。
- 玩家在地点之间移动，与角色和物品（比如剑和铁匠的熔炉）互动。

#### 玩家动作

- 像「*request sword*」或「*heat forge*」这样的动作绑定到以方法实现的具体效果（例如 `request_sword`、`heat_forge`）。
- 每个动作都会检查条件（前置条件），并修改游戏状态变量，比如 ***self.heat***、***self.has\_sword*** 或 ***self.blacksmith\_burned\_down***。

#### 分支剧情

- 故事线随玩家选择演进而变化，由状态变量追踪（例如 `self.quest_accepted`、`self.has_holy_sword`）。
- 决定会产生后果，比如锻出邪恶之剑或圣剑，或影响与神父、巫师、任务发布者互动的结果。

这些都在一个基础循环里串起来：显示当前地点与可用动作，并处理玩家命令。

好，那么 OpenTelemetry 在这一切里扮演什么角色？

我们决定用 OTel SDK 实现每一种遥测类型，因为它让我们能统一各遥测信号的实现方式（本质上，九头蛇的每个头都来自同一个身体）。它也让我们能大量定制这些信号，从而加入我们好玩的冒险游戏日志。

下面是它如何工作的：

#### Metrics

定义：Metrics 跟踪数值数据，比如熔炉的温度和已锻造的剑数。

实现：

`CustomMetrics` 用于定义一个 meter，创建可观测 gauge。

Metrics 包括：

- `forge_heat`：跟踪铁匠熔炉的温度。
- `swords`：跟踪已锻造的剑的总数。
- `holy_sword` 与 `evil_sword`：监控附魔剑的状态。

Gauge 使用像 `observe_forge_heat` 这样的回调函数，根据游戏状态返回动态值。

#### Logs

定义：Logs 捕获关于事件和玩家动作的文本信息，按严重级别（INFO、WARNING、ERROR、CRITICAL）分类。

实现：

`CustomLogFW` 为游戏设置日志。

日志消息分布在整个代码中，用于捕获：

- 玩家动作（例如烧热熔炉或请求一把剑）。
- 重要事件，比如烧毁铁匠铺或打造附魔剑。
- 玩家做出糟糕决定时的警告或错误，比如把熔炉烧得过热或得到一把被诅咒的剑。

#### Traces

定义：Traces 跟踪玩家所采取动作的流，为每次互动捕获上下文元数据。

实现：

`CustomTracer` 使用 OpenTelemetry 设置追踪。

一个 root span 跟踪玩家的整段旅程，而为单个动作创建 child span（例如「action: request sword」）。

Span 包含玩家姓名和当前位置这类属性，以提供额外上下文。

Span 还会加上事件，标记重要里程碑（例如锻造一把剑或杀死巫师）。

如你所见，我们可观测性九头蛇四个头里的三个，在游戏里扮演了关键的想象性角色，同时又忠于它们在现实世界中的对应物。下一个问题是：这些遥测信号都去哪了？

### Grafana Alloy

答案是：只要与 OpenTelemetry 兼容，你想送哪都行。现实中，你会把它送到某种 [OTel Collector](https://opentelemetry.io/docs/collector/) 做缓冲、也许还做进一步处理。我们选择 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text)——OTel Collector 的一个厂商中立发行版——因为它有几个特性让它成为极好的教学工具。

#### 集成 UI

像 Prometheus 一样，Grafana Alloy 自带集成 UI，让你能直观理解自己部署的配置和数据的流动。看看这张关系图：

你也可以查看组件配置项，以及 pipeline 的每个阶段是否健康。

#### 实时调试

实时调试是另一个略微更实验性的功能，非常适合教学。它让你看到遥测数据经 Alloy 处理时的实时数据流。

## 遥测存储

Quest World 使用三种存储后端：Prometheus（指标）、[Grafana Loki](https://grafana.com/oss/loki/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text)（日志）和 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text)（trace）。三个数据库共享一个关键特性：都有完全合规的原生 OTel 端点。这让我们能把 OTel 格式的数据（OTLP）直接写入所选的存储后端，剩下的交给它们处理。

最大的好处是：当数据到达我们的可观测性前端 Grafana 时，因为所有信号共享相同的属性，我们能做相当强大的分析。

三个数据库都以[单体模式](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text#monolithic-mode)运行，你可以在[这里](https://github.com/grafana/adventure/blob/main/docker-compose.yml)找到 docker-compose 部署文件。另外，这是一张包含所有配置文件的参考表：

Prometheus

<https://github.com/grafana/adventure/blob/main/prometheus.yml>

Loki

<https://github.com/grafana/adventure/blob/main/loki-config.yaml>

Tempo

<https://github.com/grafana/adventure/blob/main/tempo.yaml>

## Grafana

当然，缺了 Grafana，我们的冒险就不完整——它是我们主要的游戏界面（文字冒险本身除外）。

Grafana 充当我们的：

- 任务日志（Quest Log）：通知用户冒险过程中触发的事件。
- 熔炉监视器（Forge Monitor）：对锻造你自己的剑极其有用（眨眼、使眼色）。

你可以用我们的 [Explore Apps](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text)查看指标、日志和 trace，或使用随附的仪表盘。

> **更新：** 截至 2025 年 2 月 20 日，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

用户完成一次通关后，Grafana 还承担另一个角色：用我们的 trace 可视化面板充当记分板。

如果我让你困惑了，让我解释一下。记分板基于你完成游戏的速度。每个阶段需要一定时间完成。我们把每次通关视为一条 trace，把用户采取的每一步视为一个 span。

这也意味着我们可以留下像 Span Event 这样的漂亮元数据，让你回顾自己的冒险，并理解你所做选择的含义。

## 还有一个九头蛇的头要斩！

你可能注意到，我们还没把持续 profiling 纳入这次可观测性冒险。这里没有魔法也没有诡计——我们只是还在琢磨怎么在游戏里最好地表现 profile。

我们目前的想法是，也许把 profile 做成对抗巫师「最终 Boss 战」的机制。在游戏的这个阶段，用户有三条命和几种法术选项。某些法术可能消耗更多系统资源，尤其是连续使用时，那会让你在巫师面前变得脆弱。这就是 profile 可能介入的地方。

如果你有想法，我们很想听！请随时开 issue 或提 PR，说明你会怎样融入持续 profile。

## 刚才是有人说「周边彩蛋」吗！？

哪款复古冒险游戏会不在某个角落藏个彩蛋呢？

我们将给前 10 位找到秘密彩蛋的玩家送周边（你看到就会知道）。把那个秘密代码通过我们的 [社区 Slack](https://slack.grafana.com/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text)发给我们中任何一位即可。

下图示意从游戏进程到可观测性后端的完整链路：

```
  ┌──────────────────────────────┐
  │  adventure.py（游戏本体）      │
  │   · self.locations 状态机     │
  │   · 玩家动作 → 效果方法        │
  └───────┬──────────────────────┘
          │ OTel SDK
  ┌───────▼──────────────────────────────────┐
  │  otel.py（同一 body，三个头）             │
  │   CustomMetrics ── forge_heat / swords   │
  │   CustomLogFW   ── INFO..CRITICAL        │
  │   CustomTracer  ── root span + child span│
  └───────┬──────────────────────────────────┘
          │ OTLP
  ┌───────▼──────────────────────────────────┐
  │  Grafana Alloy（厂商中立 Collector）      │
  │   · 集成 UI：关系图 + 组件健康            │
  │   · 实时调试：看数据流过                  │
  └───┬──────────┬───────────┬───────────────┘
      │          │           │
      ▼          ▼           ▼
  Prometheus    Loki       Tempo     （均为单体模式）
      └──────────┴───────────┘
                 │ 相同属性集
                 ▼
              Grafana
       · 任务日志 / 熔炉监视器
       · 通关后：trace 面板做记分板
```

## 我们故事的结尾……暂时

那么，勇敢的冒险者，我们暂时来到故事的结尾。希望你在玩 Quest World 时获得的乐趣，和我们做它时一样多。所有伟大的故事都有个起点，我们期待这个冒险游戏能随社区的新想法和 PR 不断扩展。我们想把这个项目当作 [OTel Demo](https://github.com/open-telemetry/opentelemetry-demo) 来对待，所以请随意 fork、修改、加入你自己的创意。

最后提醒一下，我们将在 [AWS re:Invent](https://grafana.com/events/aws-reinvent/?pg=metrics-logs-traces-and-mayhem-introducing-an-observability-adventure-game-powered-by-grafana-alloy-and-otel&plcmt=in-text) 演示这个游戏。欢迎在以下时段到 AWS Modern Applications and Open Source Zone 找我们，亲手试试这场可观测性冒险：

- 12 月 3 日（周二）13:00 - 14:00
- 12 月 5 日（周四）11:00 - 12:00

> 💡 **译注**：这个项目作为教学材料，最巧妙的一处设计是「每次通关 = 一条 trace，每个步骤 = 一个 span」。这样一来，记分板不需要任何额外的评分逻辑——`duration` 最大的那条 trace 就是最慢的那次通关，`child span` 的耗时分布直接暴露玩家卡在哪一步。这就是第 2 节提到「用 traces 生成排行榜」的实现思路，也是可观测性数据一次很典型的「非监控用途」复用。另外值得注意的是「同一 body 长出多个头」的比喻：OTel SDK 里 metric、log、trace 共享同一套 Resource 和 context，所以三类信号能靠相同属性在 Grafana 里关联起来。

---

## 总结

**关键结论**

- 12 月 3 日（周二）13:00 - 14:00
- 12 月 5 日（周四）11:00 - 12:00
- 今年我们还将在 AWS re:Invent 2024 上演示这个游戏！

**行文脉络**

- Quest World：一次互动式可观测性冒险
- 构建这个冒险
- 遥测存储
- Grafana
- 还有一个九头蛇的头要斩！
- 刚才是有人说「周边彩蛋」吗！？
- 我们故事的结尾……暂时

*（本段由正文结构与核心要点自动整理。）*
