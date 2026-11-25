# 如何通过持续剖析与 Grafana Drilldown 提升可观测性 ROI

> 原文标题：How to boost observability ROI with continuous profiling and Grafana Drilldown
> 原文链接：https://grafana.com/blog/how-to-boost-observability-roi-with-continuous-profiling-and-grafana-drilldown/
> 发布日期：2025-09-30

---


## 核心要点

- 然后 CPU 降低了 20% 以上——在那个规模下，这是他们在基础设施上省下的巨大一笔钱
- 在 Perry 自己承认可能有偏见的看法里，能看清应用究竟把资源花在什么上，「为了解你另外 99% 的资源在干什么，付出这 1% 的开销永远是值得的」
- 在黑色星期五，Shopify 平台上流转的资金量之大，意味着一分钟的宕机几乎就等于 300 万美元的收入损失
- 「这个 profiler 只是简单地每秒采样 100 次调用栈，从而理解你的应用在干什么，然后再把数据发给任意后端
- 他们砍掉了 10,000 多个核，「在基础设施上省了一大笔钱」

## 导读

很长一段时间里，可观测性都围绕 logs、metrics、traces 三件套展开，但随着系统复杂度不断上升，持续剖析（continuous profiling）已经成为维护系统健康不可或缺的另一块拼图。它能一直下钻到代码级别去观察资源使用与延迟，从而给出改善性能的关键线索。（全文分 5 个小节展开。）

---

尽管持续剖析的热度在不断攀升，但并非所有人都意识到：它的价值不亚于——甚至可能超过——那些更成熟的观测工具。在 [GrafanaCON 2025 的一场演讲](https://grafana.com/events/grafanacon/2025/continuous-profiling-with-profiles-drilldown/?pg=how-to-boost-observability-roi-with-continuous-profiling-and-grafana-drilldown&plcmt=in-text)中，[Ryan Perry](https://grafana.com/author/ryan-perry/?pg=how-to-boost-observability-roi-with-continuous-profiling-and-grafana-drilldown&plcmt=in-text)——[Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt) 的创始人之一，而 Pyroscope 正是 Grafana Labs 的剖析产品 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=blog&plcmt=body-txt) 背后的开源数据库——试图改变大家的想法。他重点讲了 [Profiles Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/profiles/?pg=blog&plcmt=body-txt)（面向 Pyroscope 的免查询式探索体验）的好处，以及为什么持续剖析值得关注。其中一个大理由：**它能省钱**。

Perry 也认为，可观测性在你手头有一整套工具时效果最好，因为「你会为当前任务挑到最合适的工具——有时是 profiling，有时是 traces、logs、metrics、压测，视情况而定」。

剖析这件事正在发生转变。在 GrafanaCON 期间，Perry 注意到很多人提到自己在做某种形式的剖析——可能是在 Amazon S3 上对数据做剖析，也可能只是对桌面上的一个 pprof 文件做剖析。

> 💡 **译注**：**pprof** 是 Go 语言内置的性能剖析数据格式（`go tool pprof` 生成/消费），包含 CPU、内存、goroutine 等维度的采样数据。它能被 Pyroscope 直接摄入，所以「桌面上一个 pprof 文件」指的是最原始、最手工的剖析形态。

「我们看到，从这个级别的剖析，正快速转向更『持续』的形态：生产环境出问题时，你不必再费力去复现它、才能拿到对应的 profile」Perry 说，「你直接查 Pyroscope 数据库，就能拉到应用在性能层面的现状，或者拉出 [flame graphs](https://grafana.com/docs/plugins/grafana-pyroscope-app/latest/concepts/flame-graphs/?pg=blog&plcmt=in-text)（火焰图）。」

## 剖析的 ROI 价值

谈到可观测性数据，Perry 说有一个大问题主导了大量讨论：**你采集了多少数据，又从这些数据里拿回了多少价值**？

Perry 认为剖析与其他信号不同的一个原因是：「**它是唯一一个能同时直接优化 ROI 等式两边的工具**」——一边是收益，一边是成本。

Perry 说，火焰图给你的信息能帮你提升吞吐、改善用户体验、降低延迟——这些都能增加你的应用所带来的收入。

![剖析 ROI 信息图：性能提升、延迟降低、更好的 UX 带来收入；以及成本侧。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F960x540%2Fe39e9625da%2Fprofiling-roi.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

而成本侧的收益则是剖析独有的，Perry 说，因为「你基本上能看到你的钱花在哪儿了」。它通常被用于内存和 CPU，但其实任何资源都可以用它看清成本花销，从而帮你优化并压低这些成本。

「很多时候——我们在很多使用者身上都看到了这一点」Perry 补充道，「往往是一些很轻松、伸手就能摘到的果子：那些你压根没意识到它们占用了那么多资源的东西。」

## 主动使用 vs. 被动使用

Perry 还讲到剖析的另一个好处：它既可以作为**主动**信号，也可以作为**被动**信号。

「对于 metrics、logs、traces，很多时候你的大部分价值来自它们。当某处着火时，你能收到告警，然后顺着路子去排查。」

另一方面，只要把剖析打开，你就能主动发现一些本来无从知晓的事，比如：应用里最大的瓶颈是什么；流量突增时，第一个撑不住、导致内存耗尽的东西会是什么。

「反过来」Perry 解释道，「当问题真的发生了，你已经对它很熟悉了。」于是你可以应对故障、延迟问题或客户请求，按需把剖析用起来。

## 剖析与降本

据 Perry 说，人们第一次尝试用 Pyroscope 时，Grafana Labs 团队听到的第一号问题是：「**开销有多大，会让我花多少钱**」？

答案是：「我们通常说的——也是事实——是它的开销非常低，因为我们用的是**采样型 profiler**（sampling profiler）。」

对于那些过去曾被剖析带来的应用开销坑过的人，Perry 说他们很可能用的是另一种 profiler。「这个 profiler 只是简单地每秒采样 100 次调用栈，从而理解你的应用在干什么，然后再把数据发给任意后端。」

它运行在一个独立进程中，这与 metrics、logs、traces 或其他信号不同——后者通常要把代码插进应用的处理路径里。他解释说，默认情况下，那种做法的应用开销远高于剖析。

Perry 提到，人们第一次加上剖析并开始用 Pyroscope 时，最常见的发现之一是：自己可能不小心把 10% 的 CPU 花在记录一些本不该记录的、毫无用处的日志上；又或者 trace span 太多，正在造成问题。

在 Perry 自己承认可能有偏见的看法里，能看清应用究竟把资源花在什么上，「**为了解你另外 99% 的资源在干什么，付出这 1% 的开销永远是值得的**」。

如上方的条形图所示，可观测性只是剖析能带来的总节省中的一小片。**消息与队列系统**是剖析最能省钱的领域之一。「如果你有堆积的队列、Kafka consumer、sidekick worker——不管你的队列系统是什么——profiling 永远是个非常好的工具，因为这块是出了名的『只要往异步那边一扔就可以不管了』的地方。」那会带来大量臃肿和问题，「而 profiling 会帮你把这些修好」Perry 说。

![条形图，展示持续剖析带来的成本节省。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F960x540%2F277e65c530%2Fprofiling-cut-costs.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 真实案例

为了更清楚地说明剖析在性能与省钱上的收益，Perry 谈了两家成功使用它的公司：**Uber** 和 **Shopify**。

关于 Shopify，Perry 引用了该公司的一位工程总监 Elijah McPherson 的话：「**我不知道在持续剖析之前我是怎么干活的。**」McPherson 关注效率与性能，而在为 Shopify 客户提供快速、可靠的体验、以及关系公司自身盈利时，这两点至关重要。在黑色星期五，Shopify 平台上流转的资金量之大，意味着一分钟的宕机几乎就等于 300 万美元的收入损失。

为了给某一个假日购物季做准备，他们开始使用剖析，目标是做到零宕机，或者把已经发生的宕机尽快解决。「他们其实找到了一些非常酷的例子，用的就是 Pyroscope 和剖析」Perry 说，「他们对各种 Rails 库、系统库之类做了优化。然后 CPU 降低了 20% 以上——在那个规模下，这是他们在基础设施上省下的**巨大**一笔钱。」

Uber 则是用剖析减少了自己所需的核数，并且把它铺到了整个基础设施上。回报呢？他们砍掉了 10,000 多个核，「在基础设施上省了**一大笔钱**」。

## 用 Grafana Drilldown 从 profile 里榨出更多价值

Perry 接下来讲了如何用 Profiles Drilldown 从持续剖析里获得更多价值——「下钻到问题的根因」，帮用户省时间、更快解决问题，而且**不用写任何查询**。

虽然你是从高层视图开始，但可以很轻松地按 profile 类型、或按某个服务的标签逐层下钻。比如某个瓶颈可能在火焰图里一眼就看出来了，但还有其他可以查看的地方。

事实上，profile 能让你看到的不止 metrics 能给你的那些。比如你发现某个东西占了很多 CPU，你可以知道它关联了哪些函数，而这能告诉你「**具体为什么**你会 CPU 不够用——而不只是告诉你『你在用很多 CPU』」Perry 解释道，「你能精确到代码行。」

他还讲了如何把 function details 区域接到 GitHub 上，去看真正在运行的那个函数、以及它正在发生什么。他还指出，如果你在用 traces，可以给它们排序、看看哪条 trace 最慢，然后检查与某个具体 trace span 关联的 profile。「你比只用 tracing 知道得更多」Perry 说。

想了解更多，请看 Perry 的演讲《[为什么你该关注持续剖析，以及如何在 Grafana 中上手 Profiles Drilldown](https://grafana.com/events/grafanacon/2025/continuous-profiling-with-profiles-drilldown/?pg=blog&plcmt=body-txt)》。除了上文列出的收益，Perry 还讲了 profile 数据是如何被高效地转换成火焰图的，并用一个[示例 rideshare 应用的 demo](https://youtu.be/fMkoJpSByV8?si=qbnEPum6Uicm0lLQ&t=1045) 演示了 Grafana Drilldown 应用长什么样、以及你会如何在 UI 里解决一个问题。

---

下面的图把这场演讲的论证结构画出来——**它其实是一条闭环：剖析同时拉高"收益"、压低"成本"，而两边最终都落回 ROI**：

```
   ┌──────────────────────── 持续剖析（sampling profiler）────────────────────────┐
   │  独立进程，每秒采样 100 次调用栈 → 上报 Pyroscope 后端                        │
   │  额外开销 ≈ 1%                                                                │
   └───────────────┬──────────────────────────────────────┬───────────────────────┘
                   │                                      │
        ┌──────────▼──────────┐                  ┌────────▼─────────┐
        │   ROI 等式：收益侧   │                  │ ROI 等式：成本侧  │
        ├─────────────────────┤                  ├──────────────────┤
        │ ↑ 吞吐              │                  │ 看清钱花在哪     │
        │ ↓ 延迟              │                  │ ↓ 内存 / CPU     │
        │ ↑ 用户体验          │                  │ ↓ 核数           │
        └──────────┬──────────┘                  └────────┬─────────┘
                   │                                      │
                   │         ┌────────────────┐           │
                   └────────▶│  整体 ROI ↑     │◀──────────┘
                             └────────┬───────┘
                                      │
                             ┌────────▼──────────────────────────────┐
                             │  Drilldown 放大：Profiles Drilldown   │
                             │  免查询下钻 → profile 类型 / label     │
                             │  → 火焰图 → function details → GitHub  │
                             │  精确到「代码行为什么慢」              │
                             └───────────────────────────────────────┘
```

关键在于：其他信号通常只优化等式的一边（metrics/logs/traces 主要帮你"少出事、快恢复"），而剖析同时能证明"你变快了"和"你变便宜了"，这让它在向管理层要预算时特别好讲。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：**「采样型 profiler」和「插桩型 profiler」的开销差了一个数量级，这个区别是理解全文的关键，也是很多人对 profiling 心存恐惧的根源**。**插桩（instrumentation）型 profiler 会在每个函数入口/出口插代码，记录每次调用的开始/结束时间——它能给你精确的调用次数和耗时，但它让每个函数都变慢，整体开销可能到几十个百分点，生产环境根本不敢开**。**而采样（sampling）型 profiler 完全不改你的代码**：**它由一个独立的进程（或独立线程）每秒中断 100 次、抓一下当前所有线程的调用栈，攒够一段时间后按"某个函数出现在栈顶的次数比例"来估算它占用的 CPU 比例**。**因为是统计推断，所以它的精度是概率性的——采样 100 次/秒跑 60 秒，一个占 1% CPU 的函数大约会被抓到 60 次，信噪比够用；但一个只占 0.001% 的函数可能一次都抓不到**。**这就是「1% 开销换 99% 的可见性」这句话的技术依据**：**付出的代价是"少量抽样误差 + 约 1% 的 CPU"，换来的是"生产环境可以常年开着"**。**作者说"过去被 profiling 坑过的人大概用错了 profiler"就是这个意思**——**2010 年代很多商业 APM 的 profiler 确实是插桩式的，一开就掉性能，所以行业里留下了"profiling 不能上生产"的印象**。**顺带一个实践提醒**：**正因为是采样，"profile 里没有出现某个函数"不等于"它没被执行"，只是"它占用太少没被抓到"**——**别拿火焰图当调用链用**。

> 💡 **译注**：**「主动 vs. 被动」这一段看似平淡，其实点出了 profiling 相对三件套的结构性优势，值得展开**。**metrics / logs / traces 本质上是"事件驱动"的**：**有请求才有 trace，有日志语句才有 log，有采样周期才有 metric 点**——**所以它们天然回答的是"已经发生了什么"**。**这意味着你只能在问题**发生之后**才开始调查，而且调查对象只能是"你事先决定要观测的东西"**（你三个月前没埋的那个 metric，今天不可能凭空出现）。**profiling 不一样，它是"状态驱动"的**：**它不管你业务上有没有请求进来，它都在按固定频率抓当前 CPU 在干什么**。**于是它能在"一切正常"的时候告诉你"如果流量翻三倍，第一个塌的会是这个函数"**——**这是一种预测能力，其他信号给不了**。**更进一步，Perry 说的"当问题真发生时你已经熟悉它了"其实指向一个很实际的运维收益**：**故障时的认知负担**。**on-call 最怕的不是"有个指标超了"，而是"这个指标超了，但我不知道它是怎么被算出来的、它背后是哪段代码"**——**而这个知识如果是在凌晨三点第一次建立，代价极高**。**profiling 把这份认知提前到了平时**。**这也解释了一个反直觉的建议**：**profiling 的价值不在于"出事时打开"，而在于"平时就开着"**——**如果你只在出事时才开，你既拿不到基线、也无法对比"正常长什么样"，火焰图的可解释性会大打折扣**。

> 💡 **译注**：**Shopify 和 Uber 这两个案例的"数量级感"值得单独点出来，因为它们是说服决策者的最强论据，也是最容易被误读的地方**。**Shopify 说"CPU 降低 20%+"**。**20% 听起来不算夸张，但要理解它是在什么基础上取得的**：**这不是"优化一个新写的、还没调过的服务"，而是"优化一个已经跑了多年、有专职性能团队盯着的核心系统"**。**在这种系统上，单点优化能撬动 20% 的整体 CPU，说明之前那 20% 是"结构性浪费"**——**即某个库的默认配置、某段被所有人共用却从没人审视的代码路径**。**Perry 提到他们改的是「各种 Rails 库、系统库」——这恰好印证了这一点**：**越是被广泛复用的底层依赖，它的浪费就被放大得越多（乘以所有调用方）**。**Uber 那边"砍掉 10,000 多个核"更直观**：**按云上单核每月几十美元粗算，这就是每月数十万美元级别的固定支出**。**但这里有个必须说清的限定条件**：**Uber 能做到"全基础设施铺开并砍核数"，前提是他们有统一的、跨服务的 profiling 采集**——**如果每个团队各自用不同工具、数据散在各处，你根本没法回答"全局最热的 100 个函数是哪些"**。**所以这类收益的真正门槛不是 profiling 技术本身，而是"数据能不能聚到一起"**——**这也是为什么 Grafana 这类平台要强调 "Profiles 只是 Four Pillars 之一、且能和 traces/metrics 关联"**。

> 💡 **译注**：**「消息队列是省钱重灾区」这句话里有个很精准的洞察，值得拆开：为什么异步系统特别容易积累浪费**？**因为同步调用链有一个天然的"痛感反馈"**：**下游慢了，上游立刻超时、用户立刻抱怨、你立刻就知道了**。**而异步链路把这个反馈彻底切断了**：**生产者把消息扔进 Kafka 就返回成功，消费者慢了五秒还是慢了五小时，生产侧一无所知**。**于是系统在"看起来一切正常"的状态下悄悄积累问题**：**消费者越堆越多（每次加机器都是"先加上再说"）、每条消息的处理逻辑越来越重（每加一个功能就往 consumer 里塞一段）、序列化/反序列化在无谓地重复**。**Perry 用的是 "send something to your asynchronous land and just forget about it"——"异步之地"，一去不返**。**而 profiling 恰好擅长这个场景，是因为这类浪费的特征是「CPU 花在一段你以为很便宜的代码上」**：**比如一个每处理一条消息都要做的 JSON 序列化、一个每次都重新算的正则、一个深拷贝**——**这些在 metrics 上只表现为"CPU 使用率随流量线性上升"，看着非常"正常"**；**在 traces 上表现为"consumer 的 span 有点长"，但你看不出长在哪**。**而火焰图会直接把这些函数的占比画出来**。**实践上的建议是**：**给所有 consumer、worker、定时任务都开 profiling，并且专门看"每条消息的 CPU 成本"这个派生指标**（CPU 时间 ÷ 处理消息数）**——**它比"总 CPU 使用率"敏感得多，因为总 CPU 会随流量波动掩盖问题**。

> 💡 **译注**：**「连到 GitHub 看函数」和「按最慢的 trace 找到对应 span 的 profile」这两个功能，是把 profiling 从"独立工具"变成"可观测性体系一员"的关键，值得说明它们解决了什么痛点**。**单独看火焰图时，你看到的是一个函数名，比如 `OrderService.calculateTax`**——**然后你要做的是：切到 IDE、搜这个符号、找到定义、读代码、猜是哪一行慢**。**这个"跨工具跳转"每次都要几十秒到几分钟，而且极易中断思路**。**"function details 连 GitHub"把这个跳转变成一次点击**，**它把火焰图上的一个色块，直接落到某次 commit 的某一行代码上**——**本质上是给 profile 数据补上了"代码版本"这个维度，从此 profile 不再是"某个函数慢"，而是"这个版本的这行代码慢"**。**第二个功能更有意思**：**从 trace 反向找 profile**。**trace 告诉你"这个请求在 DB 调用上花了 800ms"，但它不会告诉你"这 800ms 里 CPU 在干什么"**（**很可能根本没在干——是在等 IO**）。**把 trace span 和同一时间窗、同一 service 的 profile 交叉起来，你才能区分"慢是因为在算"还是"慢是因为在等"**——**这两种情况的修法完全不同**（**前者优化算法，后者加缓存/改连接池**）。**Perry 说「你比只用 tracing 知道得更多」，指的就是这个"从『慢』到『为什么慢』"的层级跃迁**。**这也是 Grafana 把 Profiles 做成 Drilldown 而不是单独一个 Explore 页面的原因**：**它要让"metrics → traces → profiles → logs"这几次跳转都保留上下文（同一个时间范围、同一个 service、同一个 span）**，**而不是每跳一次就重新输入一遍查询条件**。

**Tags**：[Continuous profiling](https://grafana.com/tags/continuous-profiling?pg=how-to-boost-observability-roi-with-continuous-profiling-and-grafana-drilldown)

---

## 总结

**关键结论**

- 然后 CPU 降低了 20% 以上——在那个规模下，这是他们在基础设施上省下的巨大一笔钱
- 在 Perry 自己承认可能有偏见的看法里，能看清应用究竟把资源花在什么上，「为了解你另外 99% 的资源在干什么，付出这 1% 的开销永远是值得的」
- 在黑色星期五，Shopify 平台上流转的资金量之大，意味着一分钟的宕机几乎就等于 300 万美元的收入损失

**行文脉络**

- 剖析的 ROI 价值
- 主动使用 vs. 被动使用
- 剖析与降本
- 真实案例
- 用 Grafana Drilldown 从 profile 里榨出更多价值

*（本段由正文结构与核心要点自动整理。）*
