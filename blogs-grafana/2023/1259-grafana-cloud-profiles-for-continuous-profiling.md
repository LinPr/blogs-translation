# 用 Grafana Cloud Profiles 统一你的可观测性信号，现已正式可用

> 原文标题：Unify your observability signals with Grafana Cloud Profiles, now GA
> 原文链接：https://grafana.com/blog/grafana-cloud-profiles-for-continuous-profiling/
> 发布日期：2023-08-10

---


## 核心要点

- 1. 用以下任一方式为你的应用加上剖析
- 它把日志、指标与追踪的领域融合成一片相互连接的地景，为你的系统提供一个统一、全面的视图
- 多年来，这些元素被视为可观测性的「支柱」，作为系统监控的基础构件，为改善系统性能提供关键洞察
- 然而，随着系统复杂度的指数级增长，我们需要对可观测性有一个更全面、更统一的视角
- 持续剖析（continuous profiling）正好提供了这一点——它能把资源使用与延迟的洞察一直下推到代码级别

## 导读

可观测性传统上是围绕三个核心面来构想的：日志、指标与追踪。多年来，这些元素被视为可观测性的[「支柱」](https://grafana.com/blog/2019/05/27/grafana-labs-at-kubecon-what-is-the-future-of-observability/?pg=blog&plcmt=body-txt)，作为系统监控的基础构件，为改善系统性能提供关键洞察。（全文分 2 个小节展开。）

---

然而，随着系统复杂度的指数级增长，我们需要对可观测性有一个更全面、更统一的视角。持续剖析（continuous profiling）正好提供了这一点——它能把资源使用与延迟的洞察一直下推到代码级别。它并不只是又加了一根柱子——它挑战了「柱子各自独立」这个前提本身，转而提倡一种整体、集成的系统健康与性能视角。

与可观测性的这一转向相一致，我们一直在把我们完全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 可观测性技术栈中的 profiles 与指标、日志、追踪无缝集成起来。今天，我们非常高兴地宣布：由 [Grafana Pyroscope](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt) 开源项目驱动的 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=blog&plcmt=body-txt) 现已正式可用（GA）。

让团队能在 Grafana 内把 profiles 与日志、指标、追踪关联起来，进一步打破了可观测性的传统孤岛。在[金融科技创业公司 Alpaca](https://alpaca.markets/)，首席技术官 Raja Bhatia 说：「在把高吞吐、低延迟交易系统的性能推向极限时，每一纳秒都很重要。」

> 「除了 Pyroscope 提供的高度直观的临时探索能力之外，与 Grafana 的集成给了我们一个整体的可观测性平台，帮助我们把应用指标与来自 Pyroscope 的持续性能剖析洞察关联起来——全都在同一个 Grafana 仪表盘内，这对我们的性能与规模至关重要。」
>
> *—— Raja Bhatia，Alpaca 首席技术官*

## 为什么要把 profiles 与指标、日志、追踪关联起来？

「支柱」这个隐喻隐含了若干彼此独立实体的存在，每个实体各自为系统监控贡献不同的洞察。这种视角虽然有助于概念化可观测性，却没有完全刻画这些元素之间有多么相互连接、相互依赖。日志、指标与追踪并不是彼此隔绝的侧面——它们协同运作，共同影响系统的整体健康与性能。

持续剖析为资源使用带来了动态、细粒度的视角。它提供关于系统「为什么」这样行为、「哪里」性能可以改善的深度洞察。它把日志、指标与追踪的领域融合成一片相互连接的地景，为你的系统提供一个统一、全面的视图。

让我们看几个具体例子，说明把 profiles 与指标、日志、追踪关联起来，如何增强你优化基础设施开支、简化调试、改善应用性能的能力。

### 用 profiles 与指标定位 CPU 尖峰的根因

设想你已经用指标监控了服务器 CPU 使用率。你注意到 CPU 利用率突然上升，影响了应用性能。把持续剖析加入工具箱后，你可以下钻到代码中消耗 CPU 周期的具体函数级别。指标与 profiles 之间的这种关联，让你能在没有剖析就不可能达到的层级上解决根因。

### 用 profiles 与日志找出内存低效之处

另一个场景是：日志显示出频繁的 OOM（内存溢出）错误，但源头难以捉摸。借助持续剖析，你可以把内存分配追踪到具体的代码行。把这些信息与日志并排来看，能帮你快速识别内存泄漏或低效之处并修正它们，显著缩短调试时间。

无论是与 CPU 使用、内存错误还是完全另一类问题相关，Grafana Cloud Profiles 与其他可观测性数据集成之后，都能提供从「意识到有问题」到「在根上解决它」之间缺失的那一环。它是一个强大的盟友，让你能做出明智、数据驱动的决策与行动。

> 💡 **译注**：这篇文章的核心主张不是「profiles 是第四根柱子」，而恰恰相反——**它取消了「柱子」这个比喻**。理解这个区别，才能理解为什么 profiles 特别适合做「关联」的那一环：
>
> | 信号 | 回答什么问题 | 粒度 | 成本结构 |
> |------|-------------|------|---------|
> | Metrics | 出问题了吗？幅度多大？ | 聚合值，无个体 | 与基数成正比，最便宜 |
> | Logs | 发生了什么事件？ | 单条事件 | 与写入量成正比 |
> | Traces | 请求在哪个环节慢？ | 单个请求跨服务 | 与请求量 × 采样率成正比 |
> | Profiles | **为什么**这段代码耗资源？ | 函数 / 代码行 | 与采样频率 × 进程数成正比 |
>
> 前三个都是「从外部观察系统行为」，profiles 是唯一「从内部看资源被谁拿走」的信号。它之所以能当「缺失的那一环」，是因为绝大多数性能问题的最终答案都落在「某个函数」上——而指标只能告诉你 CPU 涨了，日志只能告诉你 OOM 了，trace 只能告诉你哪个 span 慢，**三者都不能说出函数名**。
>
> 所以「关联」在实践上是一条逐层收窄的路：
>
> ```
>   ① 指标：svc-checkout 的 CPU 从 40% 涨到 95%
>         │  问题：哪个实例？什么时间窗？
>         ▼
>   ② 缩小范围：pod-7f3a，14:02 起持续爬升
>         │  问题：是流量涨了，还是每请求变贵了？
>         ▼
>   ③ 追踪：p99 延迟同步上涨，热点在 db.query 这个 span
>         │  问题：为什么 db.query 变慢了？
>         ▼
>   ④ 剖析：该时段 68% 的 CPU 花在 JSON 序列化函数上
>         │  ← 前三步都不可能给出这个答案
>         ▼
>   ⑤ 修复：换成流式编码，CPU 回落到 45%
>
>   没有 ④，你可能永远停在「数据库好像变慢了」这种猜测上。
> ```
>
> 注意 ④ 的定位方式：profile 本身是**聚合的火焰图**（每个函数占多少 CPU），它没有请求 ID，无法自己告诉你「哪次请求慢」。真正让它起作用的是前三步已经把时间窗和实例范围收窄了——这也是为什么「统一平台 + 共用时间轴」比「四个工具各自好用」更重要，原文说的「打破孤岛」指的正是这个。

## 今天就试用 Grafana Cloud Profiles 的持续剖析

通过提供多种关联不同类型可观测性数据的方式，Grafana Cloud Profiles 增强了你优化基础设施开支、简化调试、改善应用性能的能力。它彰显了集成式可观测性的力量——每个组件都在补充其他组件，共同提供对系统性能一致而细致的视图。

「使用 Grafana Cloud Profiles 对 Zomato 来说是变革性的，」[Zomato](https://www.zomato.com/)（一家在线外卖平台）的 Software Engineer III Abhishek Jain 说。

> 「这个工具不仅帮我们识别并解决了那些原本难以定位的复杂生产问题，而且在保持服务质量稳定方面被证明是决定性的。无论我们服务多少单配送，Grafana Cloud Profiles 都帮助我们在任何情况下都能守住对卓越客户体验的承诺。」
>
> —— *Abhishek Jain，Zomato Software Engineer III*

### 如何开始使用 Grafana Cloud Profiles

1. 用以下任一方式为你的应用加上剖析：

   - [Grafana Agent](https://grafana.com/docs/pyroscope/latest/configure-client/grafana-agent/?pg=blog&plcmt=body-txt)（推荐）：agent 与应用一起运行，并周期性地从应用中拉取 profiles。这种方式适合你想从现有应用采集 profiles、又不想改源码的场景。
   - [Pyroscope 语言 SDK](https://grafana.com/docs/pyroscope/next/configure-client/language-sdks/?pg=blog&plcmt=body-txt)：从应用直接把 profiles 推送到 Grafana Cloud 服务端。
2. 用你的 Grafana Cloud 凭证配置客户端。
3. 刷新这个页面，开始对你的代码做持续剖析。

两种采集模式的区别在于「谁发起」：

```
  模式 A：Grafana Agent 拉取（推荐，无需改代码）
  ┌──────────────┐   应用进程 + Agent 一起跑      ┌──────────────────┐
  │ 你的应用     │                                │ Grafana Cloud    │
  │  ┌────────┐  │   ① Agent 周期性拉取 profiles  │                  │
  │  │  进程  │◀─┼──────────────┐                 │  Pyroscope 后端  │
  │  └────────┘  │              │                 │                  │
  │  ┌────────┐  │              │  ② 推送         │                  │
  │  │ Agent  │──┼──────────────┼────────────────▶│  存储 + 查询     │
  │  └────────┘  │              │                 │                  │
  └──────────────┘              │                 └────────┬─────────┘
                                │                          │
  模式 B：语言 SDK 直接推送     │                          ▼
  ┌──────────────┐              │                 ┌──────────────────┐
  │ 你的应用     │              │                 │ Grafana          │
  │  ┌────────┐  │  ② 推送      │                 │ 火焰图 + 标签    │
  │  │ SDK    │──┼──────────────┘                 │ 与指标/日志/trace│
  │  └────────┘  │                                │ 同一时间轴关联   │
  └──────────────┘                                └──────────────────┘

  A 的代价：多一个进程；收益：不改代码、可覆盖已有服务
  B 的代价：需引入 SDK 并改代码；收益：控制更细（按需启停、附加标签）
```

想了解更多，请看我们的 [Grafana Cloud Profiles 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/?pg=blog&plcmt=body-txt)或联系 [Grafana Labs 支持](https://grafana.com/contact/?pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud，我们有一个慷慨的永久免费层级，包含 50GB profiles，以及 10k 指标、50GB 日志与 50GB 追踪，供 3 个月活用户使用。* *[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 1. 用以下任一方式为你的应用加上剖析
- 它把日志、指标与追踪的领域融合成一片相互连接的地景，为你的系统提供一个统一、全面的视图
- 多年来，这些元素被视为可观测性的「支柱」，作为系统监控的基础构件，为改善系统性能提供关键洞察

**行文脉络**

- 为什么要把 profiles 与指标、日志、追踪关联起来？
- 今天就试用 Grafana Cloud Profiles 的持续剖析

*（本段由正文结构与核心要点自动整理。）*
