# VictoriaMetrics 在 KubeCon 阿姆斯特丹：社区亮点

> 原文标题：VictoriaMetrics at KubeCon Amsterdam: Community Highlights
> 原文链接：https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/
> 发布日期：2026-04-23

---


## 核心要点

- 今年在阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe 汇聚了约 13,500 名参会者，是迄今规模最大的一届
- 重点是清晰——该测什么、如何组织 metrics、如何避免在早期引入不必要的复杂度，并配有来自 VictoriaLogs 与 Kubernetes 可观测性的示例
- 这场分享介绍了基于 OpenTelemetry 的回溯采样（retroactive sampling）技术，展示团队如何在不丢失有用数据的前提下显著降低追踪带宽
- 这场演讲引起了观众强烈兴趣，反映了业界对控制遥测成本的普遍关注，以及对降低分布式追踪开销的实用策略日益增长的需求
- 官方视频已发布，可以在这里观看

## 导读

今年在阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe 汇聚了约 13,500 名参会者，是迄今规模最大的一届；重点是清晰——该测什么、如何组织 metrics、如何避免在早期引入不必要的复杂度，并配有来自 VictoriaLogs 与 Kubernetes 可观测性的示例；这场分享介绍了基于 OpenTelemetry 的回溯采样（retroactive sampling）技术，展示团队如何在不丢失有用数据的前提下显著降低追踪带宽。全文分 6 个小节展开。

---

# VictoriaMetrics 在 KubeCon 阿姆斯特丹：社区亮点

今年在阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe 汇聚了约 13,500 名参会者，是迄今规模最大的一届。这个规模本身就说明云原生领域成长了多少，也说明可观测性、平台工程与成本控制已经变得多么核心。

对 [VictoriaMetrics](https://victoriametrics.com/products) 来说，今年的活动由演讲、展台交流以及大量来自用户的直接反馈组成。我们派出了 15 人的团队，这让我们能与正在处理各种不同规模与可观测性问题的人做深入交流。

## 来自 VictoriaMetrics 团队的演讲

我们带来了几场演讲，每一场都从不同角度切入平台与可观测性问题。

**「用 OpenTelemetry 做回溯采样：砍掉 90% 的分布式追踪带宽」**

周二晚些时候，[Roman Khavronenko](https://x.com/hagen1778) 与 [Zhu Jiekun](https://x.com/ReadTheDuck) 做了一场关于分布式追踪的技术深潜。这场分享介绍了基于 OpenTelemetry 的回溯采样（retroactive sampling）技术，展示团队如何在不丢失有用数据的前提下显著降低追踪带宽。

这场演讲呼应了整个大会的一个更宏观趋势：团队不只是采集更多遥测数据，也在变得更挑剔、更有意识地处理「如何存储与加工」这些数据。

> 💡 **译注**：回溯采样（retroactive sampling）的要点是「**先分流、后取全量**」——边缘 agent 只把采样决策所需的极少量属性（trace_id、start/end_time、status_code 等）发往中心 collector，完整 span 留在本地；等 collector 判定某条 trace 需要保留，再回传 trace_id，agent 才把完整数据捞出来发往存储。相比 tail sampling 必须先把 100% 数据汇聚到一个 collector 再丢掉大部分，它省掉的是「为最终会被丢弃的数据支付的跨节点带宽与内存」。这与「采样越靠后，浪费越多」的直觉是一致的。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/1image.webp)

这场演讲引起了观众强烈兴趣，反映了业界对控制遥测成本的普遍关注，以及对降低分布式追踪开销的实用策略日益增长的需求。这场演讲的官方视频可以在 CNCF YouTube 频道[这里](https://www.youtube.com/watch?v=ehKzt_kGEeM)观看。关于这场演讲的技术细节，可以读我们的博客[文章](https://victoriametrics.com/blog/kubecon-eu-2026-sampling/)。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/2image.webp)

**「谁造了这个平台？关于平台设计的另类视角」**

这场由 VictoriaMetrics 的 Diana Todea 与 [Elif Samedin](https://www.linkedin.com/in/elifsamedin/) 带来的分享，在周一的 Platform Engineering Day 上午为大会开场。它聚焦于组织内不同角色如何塑造平台设计决策，以及这些视角有时会如何冲突。

演讲探讨了开发者体验、运维约束与业务优先级之间的张力，给出了一个更细致的视角：平台在实践中（而不是在图里）是如何演进的。官方视频已发布，可以在[这里](https://youtu.be/Fn2gSOsp9TA?si=qO1NnwunK53XTGgc)观看。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/3image.webp)

**「圆桌：以归属感为基石的平台韧性」**

当天稍晚，Diana Todea 加入了与 Merge-Forward 成员的圆桌讨论，探讨技术系统之外的韧性。对话把平台可靠性与团队动态联系起来，主张可持续的系统往往反映了其背后团队的包容性与支持度。

圆桌汇集了多方观点，强调韧性不仅关乎架构，也关乎协作与文化。官方视频已发布，可以在[这里](https://youtu.be/dVCN3bwumTg?si=YjgTZ_Rno-FLUthy)观看。

**「Kubernetes 可观测性的简单实用指南」**

这场在 Cloud Native Theater 进行的分享，聚焦于让 Kubernetes 中的可观测性更平易近人。它没有引入新的抽象层，而是走了几条团队可以立刻上手、并逐步改进的实用路径。重点是清晰——该测什么、如何组织 metrics、如何避免在早期引入不必要的复杂度，并配有来自 [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 与 Kubernetes 可观测性的示例。官方视频已发布，可以在[这里](https://www.youtube.com/watch?v=nNDNw84Uuqg)观看。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/4image.webp)

## 用 VictoriaMetrics 构建的真实架构

除了 VictoriaMetrics 自己主导的分享，同样有价值的是看到终端用户如何在生产环境使用这套系统。

**「削减指标流量、削减成本：AZ 感知的可观测性蓝图」**

在这场分享中，来自 Miro 的 Iris Dyrmishi 与 Rodrigo Fior Kuntzer 详细展示了他们基于 VictoriaMetrics 构建的可观测性架构。演讲聚焦于一个常被低估的成本维度：可用区之间的流量。

他们没有只优化存储或计算，而是引入了一套 AZ 感知的分片策略，尽量把跨区指标传输降到最低。通过让 agent 抓取同一可用区内的目标，并在 Prometheus、OpenTelemetry 与 VictoriaMetrics 之间应用标准 relabeling，他们显著降低了网络成本。完整录像可以在[这里](https://youtu.be/ycnDgULCHTA?si=5amQozVLY_hRVpIF)观看。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/5image.webp)

这场分享尤其有价值的地方在于它的实用性。这套架构并不依赖专有组件或复杂抽象，而是有纪律地使用既有机制。结果不只是更低的云支出，还有一条更可预期、更有韧性的指标流水线，形成了一份可观测性蓝图。

下图示意 AZ 感知抓取与跨区流量的对比：

```
  改造前：跨区抓取                   改造后：AZ 感知
    ┌────────────────────────────────┐       ┌────────────────────────────────┐
    │ AZ-a 的 vmagent                │       │ AZ-a 的 vmagent                │
    │   同时抓 AZ-b 的目标           │       │   只抓 AZ-a 的目标             │
    │   ↕ 指标跨区传输（$$）         │       │   AZ-b 由本地 vmagent 抓       │
    └────────────────────────────────┘       └────────────────────────────────┘

  两侧都按 region/AZ label 做 relabeling，
  同一套抓取配置在 Prometheus / OpenTelemetry / VictoriaMetrics 通用。
```

## 展台上的对话

在既定演讲之外，大多数互动发生在展台。络绎不绝的来访者中既有现有用户，也有在评估改造自家可观测性栈的团队；整个活动期间，对 VictoriaMetrics 各项技术的兴趣都很强。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/6image.webp)

最有用的对话大多发生在展台。人们带着关于 cardinality、retention、基础设施成本和查询性能的实际问题而来，而这些话题在不同规模的团队中反复出现。

这些对话也清楚地说明了一件事：很多团队想的是简化，而不是加更多东西。他们在重新审视关于遥测数据量与保留期的旧假设，寻找让可观测性更便宜、更易运维的办法。这场分享特别有用之处在于其实用性。团队没有依赖自定义工具或聪明的抽象，而是谨慎地使用标准机制，最终得到一套降低云支出、让指标流水线更可预期的方案。在经典的可观测性信号之外，团队也越来越关注异常检测、AI 工具、OpenTelemetry 集成与 FinOps。

## After Deploy：我们的首个社区活动

在大会之外，我们举办了首场 after-party——**「After Deploy」**，与 [Varnish](https://www.varnish-software.com) 和 [Shipfox](https://www.shipfox.io) 共同组织。活动在更轻松的氛围里把参会者聚到一起，也延续了白天开启的许多对话。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/7image.webp)

到场人数与参与热度清楚地表明，围绕可观测性与平台工程建立更多社区驱动的空间，有着强烈需求。首届活动很成功，我们计划在未来的活动中继续把它做下去。

## 支持云原生与弱势群体社区

KubeCon 也凸显了技术议程之外社区的重要性。就我个人而言，我与 [Cloud Native Days Romania](https://cloudnativedays.ro/) 的长期联系，以及 CNCF [Merge Forward](https://community.cncf.io/merge-forward/) 这类支持科技领域弱势群体的倡议，让我更确信培育这些空间有多么关键。鼓励多元参与能强化生态、带来更多解决问题的视角，并确保开源与云原生技术从更广泛的协作中受益。支持这些社区，与构建工具本身同样重要。

## 社区优先

KubeCon 阿姆斯特丹清楚地表明：可观测性不再被视为次要问题。它现在已成为团队从一开始就思考系统设计的一部分。

对 VictoriaMetrics 来说，这场活动的价值更多来自直接反馈，而不是曝光度。演讲与面对面交流的结合，帮助浮现出社区中反复出现的问题与正在形成的新模式。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/8image.webp)

作为一家 remote-first 公司，像 KubeCon 这样的活动给了团队面对面连接的机会。它们创造了更好的对话空间、更强的协作，以及更清楚地了解社区真正需要什么。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/9image.webp)

在 Observability Day 与 KubeCon 阿姆斯特丹期间，团队的努力十分亮眼——从现场动手 demo，到与用户就真实世界的可观测性挑战展开有意义、有深度的对话。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/10image.webp)

我们还会出现在 KubeCon 盐湖城。在那之前，我们期待继续这些对话、向社区学习，并帮助团队建立更高效、更可持续的可观测性实践。

你可以通过我们的开源项目探索这套可观测性栈——[VictoriaMetrics](https://github.com/victoriametrics/VictoriaMetrics)、[VictoriaLogs](https://github.com/victoriametrics/Victorialogs) 和 [VictoriaTraces](https://github.com/victoriametrics/Victoriatraces)——以及我们的企业版产品：[VictoriaMetrics Enterprise](https://victoriametrics.com/products/enterprise/)、[异常检测](https://victoriametrics.com/products/enterprise/anomaly-detection/)和 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)。

[](https://victoriametrics.com/blog/victoriametrics-at-kubecon-amsterdam/11image.webp)

---

## 总结

**关键结论**

- 今年在阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe 汇聚了约 13,500 名参会者，是迄今规模最大的一届
- 重点是清晰——该测什么、如何组织 metrics、如何避免在早期引入不必要的复杂度，并配有来自 VictoriaLogs 与 Kubernetes 可观测性的示例
- 这场分享介绍了基于 OpenTelemetry 的回溯采样（retroactive sampling）技术，展示团队如何在不丢失有用数据的前提下显著降低追踪带宽

**行文脉络**

- 来自 VictoriaMetrics 团队的演讲
- 用 VictoriaMetrics 构建的真实架构
- 展台上的对话
- After Deploy：我们的首个社区活动
- 支持云原生与弱势群体社区
- 社区优先

*（本段由正文结构与核心要点自动整理。）*
