# 《Grafana's Big Tent》播客：Prometheus 3.0、原生直方图与 metrics 的未来

> 原文标题：'Grafana's Big Tent' podcast: Prometheus 3.0, native histograms, and the future of metrics
> 原文链接：https://grafana.com/blog/-grafanas-big-tent-podcast-prometheus-3-0-native-histograms-and-the-future-of-metrics/
> 发布日期：2025-12-19

---


## 核心要点

- 在我们的测试里，早期 2.x 版本与 3.x 之间大概是 3 倍到 7 倍
- 后来我们同时做出了 protobuf 格式和文本格式，到了 Prometheus 2，protobuf 格式基本被放弃，转而采用文本格式
- 如果 2012 年是你开始做 Prometheus 的时间，那比 Kubernetes 的服务发现早了三年
- 于是就有了 Prometheus 3.0 的想法
- 我现在真的能看到双峰分布：有一组请求是 30 毫秒，另一组是 300 毫秒

## 导读

*注：以下是《Grafana's Big Tent》播客第三季第二集的精彩片段。为篇幅与清晰度，下面的文字稿经过编辑。*（全文分 7 个小节展开。）

---

## **Prometheus 的起源：一个可观测性的副业项目**

**Julius Volz：** 2012 年我从 Google 来到 SoundCloud。同一时间，Matt Proud（曾任 SoundCloud 技术基础设施/平台总监）也做了同样的转变。我们被赋予的使命是让 SoundCloud 更可靠。SoundCloud 那时老是挂、又慢又不可靠。他们已经有了一个集群调度器——自研的、非常临时拼凑的——但我们无法用开源世界现有的工具把一切好好监控起来。

Matt 和我都开始强烈怀念在 Google 时的监控工具 Borgmon。几个月里，我们不断回到同一个认识：想改善现状，就需要更好的洞察与更好的可见性。用今天的话说，就是可观测性。于是我们开始构建后来成为 Prometheus 的东西，最初是利用业余时间，后来越来越多地在 SoundCloud 的工作时间里做。

最终，Prometheus 足够成熟、文档足够完善、生态里的组件（metrics exporter 之类）也足够多，我们决定把它完整发布出去：既作为一个开源项目，也配上一篇 SoundCloud 的博客解释它是什么。

一年后，[Prometheus 加入 CNCF](https://www.cncf.io/announcements/2016/05/09/cloud-native-computing-foundation-accepts-prometheus-as-second-hosted-project/)，成为继 Kubernetes 之后的第二个项目。

## **为什么是文本？Prometheus metrics 背后刻意的简单**

**Mat Ryer**：很多年前我第一次接触 Prometheus 时，有一点让我印象深刻：它就是某种基于文本的格式。你取到 metrics，就是纯文本。这一直让我觉得要么是非常天真，要么是有人真的认真想过。Julius，是哪一种？

**Julius**：显然，是有人认真想过的。这背后有好几层历史。如果你看当时 Google 内部 Borgmon 做的事，那也是文本格式。不过有意思的是，Prometheus 最早的 pre-alpha 版本其实用的是 JSON 格式。效果不太好，因为你需要解析整个 JSON body。

后来我们同时做出了 [protobuf](https://protobuf.dev/) 格式和文本格式，到了 Prometheus 2，protobuf 格式基本被放弃，转而采用文本格式。它工作得非常好，而且在摄入路径上做了高度优化——对于已经见过的 metrics，我们尽量不分配任何内存。这个格式真正的好处是进入门槛低。你甚至可以在一个没有现代编程语言完整技术栈的环境里，从 shell 脚本直接输出它。

下图对比两种暴露格式的关键差异：

```
  JSON（早期 pre-alpha）           文本格式（Prometheus 2+）
  ┌──────────────────────┐        ┌──────────────────────┐
  │ 必须解析整个 body    │        │ 逐行解析，可流式处理 │
  │ 解析开销高           │        │ 摄入路径零分配优化   │
  │ 需要 JSON 库         │        │ shell 脚本即可输出   │
  └──────────────────────┘        └──────────────────────┘
```

文本格式不是"简陋"，而是把解析成本压到最低换取极低的接入门槛。

## **Prometheus 与 Kubernetes：理念相近，路径不同**

**Tom Wilkie：** 我认为有一个常见的误解，就是 Prometheus 和 Kubernetes 是一起长大的、来自同一个地方、并且是为彼此配合而造的。它们确实配合得非常好，但实际上 Prometheus 里的 Kubernetes 集成出现得相对较晚。

如果 2012 年是你开始做 Prometheus 的时间，那比 Kubernetes 的服务发现早了三年。对吗，Julius？

**Julius**：嗯，对，不过我们直到 2015 年 1 月才向世界宣布 Prometheus。之后很短时间内，Red Hat 的人就加上了 Kubernetes 的服务发现，再不久，Kubernetes 自身的组件——API server、etcd、kubelet——也开始原生暴露 Prometheus metrics。所以兼容性来得很快，但不是因为同源。两个系统很快就有了很好的互操作性。

Kubernetes 受 Google 的 Borg 集群调度器启发，而 Prometheus 受 Google 的 Borgmon 启发。一个是监控 Borg 上服务的工具，一个是监控 Borg 集群本身的工具。从基于 label 的数据模型和服务发现这个哲学层面看，它们配合得好是理所当然的。

## **从 2.x 到 3.0 的旅程**

**Mat**：等一下。我们有 Prometheus 3.0 了——那上一个版本是什么时候？为什么花了这么久？距 2.0 已经七年了？

**Julius**：是啊，这里真的可以说明我们有多稳定。我们是一个基础设施项目；我们希望相对保守，希望被人们采用和信任。我们实际上在 [Prometheus 2.0](https://prometheus.io/blog/2017/11/08/announcing-prometheus-2-0/) 里塞进了足够多经过深思熟虑的东西，以至于七年都不需要打破它们——这对用户来说非常好。而且我们在文档页面上非常明确地标出了 Prometheus API 表面哪些部分是稳定的。

这基本意味着过去七年里，人们只要拿一个新版本的 Prometheus，它就能继续工作。

当然，我们开始积累越来越多的小东西，以及少数大东西，是我们确实想在 Prometheus 里以破坏性方式改掉的。于是就有了 [Prometheus 3.0](https://prometheus.io/blog/2024/11/14/prometheus-3-0/) 的想法。

## **性能提升——即便世界在不断增加 metrics**

**Richi Hartmann**：就个人而言，Prometheus 3.0 里我最喜欢的部分大概是性能。尽管这是一个长期运行的程序和项目，尽管这些年来我们做过重大改进，我们仍然能够大幅提升整体性能，CPU 和内存都是。

在我们的测试里，早期 2.x 版本与 3.x 之间大概是 3 倍到 7 倍。所以与很多其他软件——尤其是面向终端用户的软件，随着时间推移只会更慢、更贵、更吃内存——相反，我们让一个对当今多数企业至关重要的东西获得了更高性能。

**Tom**：我很喜欢 Prometheus 变得更快更高效，但我也感觉人们只是在不断往里扔更多 metrics。如果我们的内存效率提升了四倍，人们就会往里扔四倍的 metrics。所以确实存在这种态度："给一切都加个 metric 吧，反正 Prometheus 扛得住。"这很棒，但也确实导致了 metrics 量的暴涨。

## **原生直方图：当你的可见性进入"高清"时代**

**RichiH**：用旧的直方图，你基本上必须了解系统的特性才能选择 bucket 边界，而[原生直方图](https://prometheus.io/docs/specs/native_histograms/)差不多就是自动做你想做的事。所以你不必再走"观察、改进、观察、改进"的循环——除非你已经是领域专家，或者对数据长什么样有大致直觉。

**Tom**：我对原生直方图超级兴奋。这是一大步，而且我认为 Prometheus 把真正高分辨率的直方图长期存储下来是一种相当独特的做法。据我理解，其他大多数系统也许在传输时用了高分辨率直方图，但它们实际上会采样，然后只存采样后的分位数。而我们把完整的原始直方图以极其高效的方式永久存下来。所以未来你可以临时进去问任意问题，比如"这一天、这个分位数的表现如何？"

原生直方图在生产中另一件我特别喜欢的事，是我们实际学到了大量关于服务行为的知识，而这些以前被过度聚合的数据掩盖了。这个比喻你们听了可能会皱眉头，但它就像从标清电视升级到高清电视。我现在真的能看到双峰分布：有一组请求是 30 毫秒，另一组是 300 毫秒。在这之前我完全不知道这些服务是这样的。我觉得这很迷人。

**Julius**：我唯一想补充的是，它不仅更易配置、分辨率更高，同时也便宜得多。它比旧直方图高效得多，因为整个直方图样本可以存在一个时间序列里，而不是很多个——比如每个 bucket 一个。而且该样本的编码是非常高效的二进制。整体管理得很好、非常高效，所以在每个维度上都更好。

下图示意两种直方图在存储上的差异：

```
  旧式（每个 bucket 一条时间序列）
  http_req_duration_bucket{le="10"}    → 序列 1
  http_req_duration_bucket{le="50"}    → 序列 2
  http_req_duration_bucket{le="100"}   → 序列 3
  http_req_duration_bucket{le="+Inf"}  → 序列 N
  边界靠人猜，存储随 bucket 数线性增长

  原生直方图（单条时间序列 + 高效二进制编码）
  http_req_duration  →  1 条序列，内含指数级分桶
  边界自动，长期保留高分辨率，可事后任取分位数
```

"每个 bucket 一条序列"是旧模型成本高、基数大的根源；原生直方图把它压成一条序列。

## **下一步是什么？**

**Tom**：那告诉我接下来会有什么。我们什么时候能期待 Prometheus 4.0？

**Julius**：我想我们还不知道。我们希望务实一些，在"每年左右升一次大版本"和"再等七年"之间取得平衡。我觉得七年可能有点太长了。但只要积累足够多的功能，或者有需要打破某些东西的改动，我们就会一起讨论，说："行，这个值得切一个 4.0。"

**Tom**：我知道团队正在大力推进的一件事是新的治理结构。Richi，那里的想法是什么？

**RichiH**：这方面我们是从 OpenTelemetry 学的。OpenTelemetry 有一套非常开放、包容的治理，成为正式成员（用 OpenTelemetry 的术语叫投票成员）的贡献门槛非常低。这就带来一个效果：基本上，你能更容易地向你的经理或配偶解释为什么要在这个东西上投入时间，因为你有一枚官方认可的印章。所以人们留下来的可能性更高，然后随着时间做更多事、贡献更多。

Prometheus 的门槛相当高。我们已经把它大幅降低了。基本上，任何东西的 maintainer 都已经是 Prometheus 团队成员了。但治理变革背后的主要目标就是——我们想真正拓宽"谁可以称自己为 Prometheus 成员"的范围，大幅扩大贡献者基础。

*《Grafana's Big Tent》播客想听听你的声音。如果你有精彩故事要分享、想加入对话，或有任何反馈，请联系 Big Tent 团队：[bigtent@grafana.com](mailto:bigtent@grafana.com)。*

> 💡 **译注**：原生直方图（native histograms，旧称 sparse histograms）用指数级分桶自动覆盖极宽的数值范围，因此不需要预先定义 bucket 边界。代价是它属于 Prometheus 的扩展数据模型，需要下游（如 Prometheus 自身、Mimir、Grafana）都支持这种样本类型才能被正确解析与查询。

---

## 总结

**关键结论**

- 在我们的测试里，早期 2.x 版本与 3.x 之间大概是 3 倍到 7 倍
- 后来我们同时做出了 protobuf 格式和文本格式，到了 Prometheus 2，protobuf 格式基本被放弃，转而采用文本格式
- 如果 2012 年是你开始做 Prometheus 的时间，那比 Kubernetes 的服务发现早了三年

**行文脉络**

- **Prometheus 的起源：一个可观测性的副业项目**
- **为什么是文本？Prometheus metrics 背后刻意的简单**
- **Prometheus 与 Kubernetes：理念相近，路径不同**
- **从 2.x 到 3.0 的旅程**
- **性能提升——即便世界在不断增加 metrics**
- **原生直方图：当你的可见性进入"高清"时代**
- **下一步是什么？**

*（本段由正文结构与核心要点自动整理。）*
