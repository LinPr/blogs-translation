# Kubernetes、Kepler 与碳足迹：优化可观测性的最新工具与策略

> 原文标题：Kubernetes, Kepler, and carbon footprints: the latest tools and strategies to optimize observability
> 原文链接：https://grafana.com/blog/kubernetes-kepler-and-carbon-footprints-the-latest-tools-and-strategies-to-optimize-observability/
> 发布日期：2024-12-07

---


## 核心要点

- 上线全域 profiling 后 10 分钟内，工程师就能找到可以优化的东西
- 把千瓦时换算成 CO2 才是麻烦的地方，所以我们采用的办法是取某个地区每千瓦时的平均碳强度，再乘出去
- 我也希望我们能推动云厂商提供更精确的用电测量方式，并做出安排，让大客户能拿到大致功耗估计
- 从全域 profiling 到 Kepler、Karpenter 这类前沿工具，这一集覆盖了优化可观测性的所有最新策略
- 但请一定听完整集，了解 Grafana 如何对待碳指标、以及 Bryan 为什么最近让 Grafana Labs 工程总监 Mat Ryer 管他叫「船长」的更多细节

## 导读

如果你从没听过有人用希腊语念 Kubernetes，也没听过一段把餐厅订座和资源利用率串起来的超长比喻，那你绝不能错过本周「Grafana's Big Tent」播客这期关于优化的一切的节目。（全文分 5 个小节展开。）

---

Grafana Labs CTO Tom Wilkie 与几位嘉宾一起深入讨论了如何减少资源浪费、跟踪碳指标，包括 [Optimyze](https://www.elastic.co/about/press/elastic-and-optimyze-join-forces-to-deliver-continuous-profiling-of-infrastructure-applications-and-services) 前联合创始人兼 CEO Thomas Dullien、Grafana Labs 杰出工程师兼 [Prometheus](https://prometheus.io/) maintainer Bryan Boreham，以及 Grafana Labs 高级软件工程师、CNCF 环境可持续性技术咨询组（[TAG ENV](https://tag-env-sustainability.cncf.io/)）贡献者 Niki Manoledaki。

从全域 profiling 到 [Kepler](https://www.cncf.io/projects/kepler/)、[Karpenter](https://karpenter.sh/) 这类前沿工具，这一集覆盖了优化可观测性的所有最新策略。

下面是本集的一些精彩片段，但请一定听完整集，了解 Grafana 如何对待碳指标、以及 Bryan 为什么最近让 Grafana Labs 工程总监 Mat Ryer 管他叫「船长」的更多细节。

*注：以下内容是「Grafana's Big Tent」播客第二季第 8 集的精彩摘录。为篇幅与清晰起见，下面的文字稿经过编辑。*

## 优化始于移除最大的「愚蠢」

**Tom Wilkie：** Bryan，你是怎么把 Prometheus 的 CPU 和内存占用砍掉一半的？

**Bryan Boreham：** Profiling 是我最喜欢的工具之一，用来看清 CPU 或内存到底被什么占用了。对 Prometheus 来说，它显示出内存中有极大量花在了 metadata 上。但真正的收益不只是找出同一字符串的多份拷贝并合并成一份。真正的收获来自削减 Go 里的开销。这是个苦活——不断追问「我们为什么需要这个？」最终，一个个小改动累积起来。

**Niki Manoledaki：** 你用了哪些反馈回路来评估改动的效果？

**Bryan：** 我有两三个，但说到底，真正的检验是放到 Grafana Labs 的生产环境里。那是终极反馈回路，我们每天要跑着万亿级数据点。但在上生产之前，你可以先放到开发环境里。那是我通常做的酸性测试。

**Thomas Dullien：** 优化是一门实证科学。你找出最大的低效之处——我称之为「最大的愚蠢（the biggest stupid）」——然后修掉它。

我说「愚蠢」不是在责怪开发者。他们的工作是让它跑起来，然后才让它跑得快。所以当你第一次审视一个系统时，你会发现有一大块可以优化的东西。

但如果不放到生产里，你很难量化改动的效果，因为现代系统太复杂了，会有那么多次级效应。这也让优化很有成就感，因为它非常可度量。你知道，在 Google，每个想升职的人都想有可量化的影响力。没有什么比全域 profiling 加优化更能带来可量化的影响力了。

**Bryan：** 理想做法是改一处、测一处，再改一处、再测一处，如此往复。这就是为什么我手头总同时有大约 10 个球在空中抛着！

## 用 Kubernetes 实现平台级收益

**Tom：** 我们刚开始在 Grafana 关注优化时，浪费了将近 40% 的资源。Niki，我们做了什么来改善？

**Niki：** 我们在 [Cluster Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/cluster-autoscaler#cluster-autoscaler) 上反复试错，然后转向 [Karpenter](https://karpenter.sh/)，并部署了 [Vertical Pod Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler#vertical-pod-autoscaler) 这类工具。Karpenter 的 consolidation 算法帮我们把空闲率降到平均 20%，也就是分配率达到 80%。

**Tom：** 让我们解释一下 allocation 和 utilization 的区别。

**Thomas：** 假设你去餐厅订了一张 10 人的桌子。那是你的 allocation（分配）。然后任一时刻实际坐在这张桌子上的人数，就是 utilization（利用）。

**Niki：** 我们用 [Kubernetes descheduler](https://github.com/kubernetes-sigs/descheduler?tab=readme-ov-file#descheduler-for-kubernetes) 在节点层面显著提升了利用率——它按特定配置驱逐工作负载。

**Thomas：** 有意思的是 Kubernetes 加进了 descheduler。我刚才说优化始于寻找最大的「愚蠢」，而这恰好说明你发现的所有大「愚蠢」在当初做出时并不愚蠢。因为没有任何软件跑在它被设计时的硬件上，也没有任何配置参数真正针对它运行的机器调优过。事物随时间演化，而很多优化工作在一定程度上其实是打扫卫生——你在清扫多年来堆积的油泥。

## 可持续性指标：度量影响

**Niki：** Thomas，你如何对待计算领域的可持续性？

**Thomas：** 我们的碳指标并不精确，但有指标总好过没有指标。我们可以从 profiling 数据算出碳影响，但目前这很大程度上是个量级估计。

为了估算能耗，我们跟踪每个软件每天用了多少 CPU 核秒，据此算出满负载下每核的大致功耗。工作负载虽会有变化，但这能给我们一个千瓦时用量的范围。把千瓦时换算成 CO2 才是麻烦的地方，所以我们采用的办法是取某个地区每千瓦时的平均碳强度，再乘出去。碳强度数据是公开可得的。

当然我们拿到的数据并不精确。但这种不精确性大体上是恒定的，所以如果我做了个大优化、把指标显著压下去，我就能看到影响。

我也希望我们能推动云厂商提供更精确的用电测量方式，并做出安排，让大客户能拿到大致功耗估计。

**Niki：** 新的 [CNCF 项目 Kepler](https://www.cncf.io/projects/kepler/) 用 [eBPF](https://ebpf.io/) 和机器学习，为云基础设施中的 Kubernetes 工作负载提供能耗指标，这非常令人兴奋。我们在 CNCF 可持续性 TAG 中与他们紧密合作，把能耗指标也纳入基准测试和 profiling。

**Thomas：** 太好了。随着新微架构面世，收集它们的功耗特征这种事，由社区来做比任何单个厂商做都更好，所以我期待看到 Kepler 的发展。

## 全域 profiling：破解「凶案谜题」

**Tom：** 我们是从什么时候开始能持续、不断地从成千上万台机器收集 CPU profile 的？

**Thomas：** 我们在 2021 年 8 月发布了 Optimyze 产品，让人人都能用上全域 profiling。但 Google 从 2010 年起就有了 [Google-Wide Profiler（GWP）](https://research.google/pubs/google-wide-profiling-a-continuous-profiling-infrastructure-for-data-centers/)。Google 只需要度量 C++ 的 CPU 消耗，但在 Optimyze，我们意识到 eBPF 可以用于高级语言的栈展开（stack unwinding），于是我们在 eBPF 里为其他语言加上了这些 unwinder：Java、Python 等等。那是相当脏的活！但它在 2021 年 8 月面世了，几个月前还被并入了 OpenTelemetry。

**Tom：** 那用这些全域持续 profile 能做什么？

**Thomas：** 最重要的是，你能看到谁在吃你的 CPU、吃在哪里、怎么吃的、什么时候吃的。你会发现一大堆凶案谜题！就像在黑暗的地下室里打开了灯。

你会认识到分配器（allocator）的重要性，因为垃圾回收的内存分配在任何大规模集群里都是相当大的一块。你会发现某些开源库有多重要，因为在足够大的基础设施里，最大的几个开源库的影响会盖过最大的单个进程。

我最喜欢那种破解凶案谜题的感觉，因为任何大基础设施里你都能找到些奇怪的东西，而那是容易摘的果子。我们其实有一条产品设计准则——10 分钟就能获得多巴胺。上线全域 profiling 后 10 分钟内，工程师就能找到可以优化的东西。

**Niki：** 我觉得这次对话的论点是：虽然我们可以在集群层面、节点层面、资源请求层面做优化，但归根结底，谈到云环境时真正不该被忘记的是工作负载层面本身，因为大规模的降本与资源优化正是在那里发生。

**Thomas：** 我是持续 profile 一切的超级粉丝，因为开销相当可控，而你能得到的洞见绝对迷人。某个周日早上出了点怪事、CPU 利用率飙升，你可以回溯去看当时在发生什么。这挺棒的。

下图示意这期节目串起来的优化层次，从最大颗粒度到最细颗粒度：

```
┌──────────────────────────────────────────────────────────────┐
│ ① 集群层面    Cluster Autoscaler → Karpenter（consolidation）│
│               空闲率 40% → 20%                               │
├──────────────────────────────────────────────────────────────┤
│ ② 节点层面    descheduler 驱逐并重排 Pod                     │
├──────────────────────────────────────────────────────────────┤
│ ③ 资源请求层面 Vertical Pod Autoscaler 调整 request/limit    │
├──────────────────────────────────────────────────────────────┤
│ ④ 工作负载层面 全域连续 profiling（eBPF 栈展开）             │
│               → 看清「谁在吃 CPU」→ 修「最大的愚蠢」         │
├──────────────────────────────────────────────────────────────┤
│ ⑤ 能耗与碳      Kepler（eBPF + ML）→ core-seconds → kWh     │
│               → × 地区碳强度 = CO2e                          │
└──────────────────────────────────────────────────────────────┘
      allocation（订了 10 人桌） vs utilization（实际坐下几人）
```

*「Grafana's Big Tent」播客想听听你的声音。如果你有精彩故事要分享、想参与对话，或有任何反馈，请联系 Big Tent 团队：[bigtent@grafana.com](https://grafana.com/blog/2024/08/23/grafanas-big-tent-podcast-season-2-is-here/bigtent@grafana.com?pg=kubernetes-kepler-and-carbon-footprints-the-latest-tools-and-strategies-to-optimize-observability&plcmt=in-text)。你也可以在 [Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129) 和 [Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615) 上补听「Grafana's Big Tent」第一季和第二季。*

> 💡 **译注**：这期节目最有价值的概念是 allocation 与 utilization 的区分——餐厅订座的比喻讲得很清楚。`kubectl` 里你设的 `requests` 是「订位」，实际用量才是「到场人数」。绝大多数集群浪费的根源就是把「订位」按峰值 + 安全系数来设，而这些位置长期空着。文中 Grafana 从 40% 浪费降到 20%，靠的不是某个魔法工具，而是 Karpenter consolidation（把零散小节点合并）+ descheduler（把 Pod 重新打散以腾空节点）这类「打扫卫生」式的持续整理。至于碳指标，值得记住的是「不精确但恒定」这个论点：绝对值不准，但相对变化可信，所以它足以用来验证一次优化是否奏效。

## 延伸：Kepler 的定位

Kepler（Kubernetes Efficient Power Level Exporter）在链路中扮演的角色，是把内核侧的能耗数据变成 Prometheus 可抓取的指标：

```
  节点内核 / RAPL / cgroup 统计
        │
        ▼
  ┌─────────────┐   eBPF 采集 + ML 模型估算
  │   Kepler    │
  └──────┬──────┘
         │ /metrics（Prometheus 格式）
         ▼
  ┌─────────────┐        ┌──────────────┐
  │ Prometheus  │───────▶│   Grafana    │
  │  / Mimir    │        │ dashboard    │
  └─────────────┘        └──────────────┘
         │
         └──▶ 按 namespace / Pod 归因能耗，进而换算碳排
```

---

## 总结

**关键结论**

- 上线全域 profiling 后 10 分钟内，工程师就能找到可以优化的东西
- 把千瓦时换算成 CO2 才是麻烦的地方，所以我们采用的办法是取某个地区每千瓦时的平均碳强度，再乘出去
- 我也希望我们能推动云厂商提供更精确的用电测量方式，并做出安排，让大客户能拿到大致功耗估计

**行文脉络**

- 优化始于移除最大的「愚蠢」
- 用 Kubernetes 实现平台级收益
- 可持续性指标：度量影响
- 全域 profiling：破解「凶案谜题」
- 延伸：Kepler 的定位

*（本段由正文结构与核心要点自动整理。）*
