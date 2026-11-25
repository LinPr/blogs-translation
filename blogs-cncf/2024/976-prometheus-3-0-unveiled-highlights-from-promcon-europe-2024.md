# Prometheus 3.0 揭幕：PromCon Europe 2024 亮点回顾

> 原文标题：Prometheus 3.0 unveiled: highlights from PromCon Europe 2024
> 原文链接：https://www.cncf.io/blog/2024/10/17/prometheus-3-0-unveiled-highlights-from-promcon-europe-2024/
> 发布日期：2024-10-17

---

## 核心要点

- Prometheus 3.0 在 PromCon Europe 2024 现场按下合并按钮，这是 v2 之后约 **7 年、54 个 patch 版本**的第一次大版本跃迁。
- 大版本升级对多数用户**不会造成破坏性变更**：3.0 主要清理的是长期废弃的实验特性开关，向后兼容承诺继续有效。
- 3.0 的战略主题是与 **OpenTelemetry** 互操作，原生支持 OTel 指标体系，目标是把 Prometheus 变成 OTel 的默认后端。
- **Remote Write 2.0** 大幅降低网络中断或停机期间的数据丢失概率；**OpenMetrics 已正式归档**并并回 Prometheus。
- 原生直方图（native histograms）在 3.0 支持**乱序写入**，补齐了 OTel 与网络抖动造成的指标空洞；UI 则用 **Mantine**（React 组件库）重写，带 PromLens 风格树状视图、更强的 metrics explorer 和 Explain 页签。
- 3.0 GA 预期在 **2024 年 11 月的 KubeCon North America** 前后发布。

## 导读

这篇是 CNCF Ambassador Dotan Horovits 在 PromCon Europe 2024 结束后与 Prometheus 创始人 Julius Volz 的对谈实录整理。它回答的是同一个问题：3.0 到底意味着什么——是一次清理历史包袱的例行大版本，还是一次定位转变？结论偏向后者：破坏性变更很少，但 Prometheus 正在从「纯拉模式的指标数据库」转向「OpenTelemetry 指标的可落地后端」。文章按破坏性变更、UI 重构、Remote Write 2.0、原生直方图、生态（Thanos / Perses）、治理结构六块展开，最后给出 3.0 的发布节奏。读完你能判断自己该不该现在升级，以及升级后能拿到哪些实际收益。

---

## TL;DR 关键更新

- *破坏性变更与 OpenTelemetry 兼容性*
- *Prometheus UI 换新颜*
- *Remote Write 2.0 与 OpenMetrics 归档*
- *新治理模型：让 Prometheus 更包容*
- *原生直方图与性能改进*
- *Prometheus 生态更新：Thanos、Perses 等*

PromCon Europe 2024 刚刚在柏林落幕，今年这一届分量很重。不仅因为 Prometheus 社区全员到齐，更因为大家等了大半年的 **Prometheus 3.0 终于揭幕**——维护者们真的是在台上按下了 3.0-Beta 的「merge」按钮。

借这个契机，我和 Prometheus 的创造者 Julius Volz 坐下来聊了聊，把重大公告逐一过了一遍，也聊了它们对 Prometheus 生态未来的意义。本文做要点复盘，完整对谈可以在 [OpenObservability Talks 最新一期](https://podcasters.spotify.com/pod/show/openobservability/episodes/Prometheus-3-0-Unveiled-PromCon-Highlights-with-Julius-Volz---OpenObservability-Talks-S5E04-e2o0455) 收听。

## 大版本发布：破坏性变更与 OpenTelemetry 兼容性

Prometheus v2 已经存在将近 7 年，其间发布了不下 54 个小版本。是时候把大版本号往前推一格了。大版本通常也意味着破坏性变更，Julius 说这确实是这次发大版本的动因之一。那么从 2.x 升到 3.0，我们该预期哪些东西会坏掉？

按 Julius 的说法，好消息是：对大多数人而言，从 2.x 升到 3.0 不会有太多东西坏掉。他说这次主要是清掉「一些老掉牙的机巧玩意」，核心是移除那些早已废弃的实验性特性开关，所以绝大多数用户不会遇到破坏性变更。别担心，Prometheus 对用户的长期向后兼容承诺依然有效。

这次大版本不只是增量改动——它代表 Prometheus 未来使用方式的一次转向。Julius 解释说，v3.0 的主题之一就是 **OpenTelemetry（OTel）兼容性**。这件事并不轻松，因为[两个项目在指标命名（用点还是下划线？带不带单位？）与编码（Prometheus v3 现已支持 UTF-8）、拉模式与推模式、delta 与 cumulative 时序性等方面的设计原则本就不同](https://www.linkedin.com/feed/update/urn:li:share:7233510791277142016)。但收益是明确的。

> 💡 **译注**：两套体系的差异不止命名。Prometheus 的远端写入历史上默认只接受累积型（cumulative）计数器，而 OTel 的 delta temporality 允许只上报区间增量，这对高基数、短生命周期的工作负载更省带宽；再加上 OTel 允许指标名含点和单位后缀，Prometheus 侧必须做一次「音译」（translation）才能落库。这也是为什么 3.0 要引入 UTF-8 名称支持和 OTLP 接收能力——不做这些，互操作就只能停留在导出器层面。

Horovits 关于 OpenTelemetry-Prometheus 工作组近期在 CNCF 所做调研的文章

Prometheus 一直以稳健的指标采集著称，而在[支持原生 OpenTelemetry 指标](https://medium.com/p/83f85878e46a)之后，维护者们希望把它定位成 OpenTelemetry 的首选后端。随着 OpenTelemetry 在业界持续普及，这是一步让 Prometheus 更易互操作、更具前瞻性的战略棋。

下图给出 3.0 时代指标从应用到底层存储的路径：

{{< figure src="/images/posts/cncf/976-prometheus-3-0-unveiled-highlights-from-promcon-europe-2024/01-remote-write.svg"
    caption="Prometheus 3.0 的指标链路：应用侧既可被 scrape 也可通过 OTLP 推送，本地只做短期存储，长期存储由 Remote Write 2.0 推给 Thanos / Mimir 这类远端系统。" >}}

## Prometheus UI 换新颜

我们还聊到了 *Prometheus UI* 的翻新。Prometheus 传统上以后端性能和灵活性赢得口碑，前端则时常落后。Julius 带我们过了一遍 3.0 的新 UI——这套界面是他自己写的——在不牺牲用户所看重的核心简洁性的前提下提升可用性。它基于 **Mantine** 这个现代 React 组件库，观感干净利落。

新 UI 还带来了新功能，包括 PromLens 风格的树状视图、更好的 metrics explorer，以及一个「Explain」页签。翻新后的 metrics explorer 可以方便地对指标及其标签、基数等做可视化探索。树状视图的灵感来自 PromLens——一个[最近被捐赠给 Prometheus 的 PromQL 查询构建工具](https://horovits.medium.com/fbede9b5cc9#4951)。

> 刚把 PromLens 里的指标与标签浏览器搬进了新的 [@PrometheusIO](https://twitter.com/PrometheusIO?ref_src=twsrc%5Etfw) UI：[pic.twitter.com/7jfDB6NdDt](https://t.co/7jfDB6NdDt)
>
> — Julius Volz (@juliusvolz) [2024 年 9 月 2 日](https://twitter.com/juliusvolz/status/1830575287362339280?ref_src=twsrc%5Etfw)

就我提出的问题，Julius 表示 Alertmanager 的 UI 暂时不动，他也不确定什么时候会动。但他确认目标是让它采用同一套 UI 框架（目前它甚至不是基于 React 的）和同一套视觉语言，与新 Prometheus UI 对齐。想了解更多新 UI 的细节，可以看 [Julius 的博客文章](https://promlabs.com/blog/2024/09/11/a-look-at-the-new-prometheus-3-0-ui/)。

## Remote Write 2.0 与 OpenMetrics 归档

Prometheus 3.0 最亮眼的功能之一是 **Remote Write 2.0**。Remote Write 格式用于把大批量指标从 Prometheus 传输到分析型后端。Julius 分享了这个新版本如何改善 Prometheus 处理长期存储的方式。Prometheus 在设计上就是做短期、高性能指标采集的，但生态已经演化出 Thanos、Cortex、Mimir 这类与 Prometheus 集成的长期存储方案。

Remote Write 2.0 的重点是可靠性与效率。它大幅降低了网络中断或停机期间数据丢失的概率，也让数据流式写入远端存储的效果更好。对依赖 Prometheus 做关键监控、要求数据管道万无一失的团队来说，这是很大的进步。

同样重要的还有 exposition 格式——它定义了各组件如何暴露指标供 Prometheus 抓取。此前这个格式被拆分出去成为独立项目 OpenMetrics，本意是做成一个独立标准。这件事没成功，反而让 Prometheus 生态变得凌乱。现在 [OpenMetrics 已正式归档，并并回 Prometheus](https://horovits.medium.com/openmetrics-is-archived-merged-into-prometheus-d555598d2d04)，回到它本该待的地方。

## 原生直方图与性能改进

Prometheus 3.0 另一个令人兴奋的特性是[引入原生直方图](https://horovits.medium.com/fbede9b5cc9#aa64)。这个特性显著增强了 Prometheus 处理高基数数据的能力，让管理大规模数据集时不必牺牲性能。

在 v3.0 中，原生直方图开始支持**乱序写入**，这解决了 OpenTelemetry 提出的一系列场景，更广泛地说也解决了网络类场景中指标数据断开或短暂缺失的问题——这些空洞现在可以被补上了。

通过原生支持直方图，Prometheus 3.0 降低了指标聚合的复杂度，让查询更快更高效。这类改进属于「藏在引擎盖下」的类型，未必上头条，但对上规模的用户影响很大。

## Prometheus 生态更新：Thanos、Perses 等

聊 Prometheus 不能不谈更大的生态。Prometheus 生态里一个重要的开源项目是 Thanos，它为 Prometheus 提供可扩展的长期存储。与 Cortex、Mimir 类似，Thanos 正在引入**原生多租户**支持，可以把不同租户的数据发进来，再按租户追踪与控制访问。

Thanos 另一个有意思的进展是**分布式查询执行**，它以 hub-and-spoke（或 map-reduce）的方式把部分处理下推到叶子节点，从而提升查询性能。

在可视化侧，今年 PromCon 上冒出来的有趣进展之一是[最近加入 CNCF 的 Perses 项目](https://horovits.medium.com/unveiling-perses-the-gitops-friendly-metrics-visualization-tool-f05b5324d7da)。Julius 提到，Grafana 虽然是很多人的默认选择，但 Perses 提供了一种轻量、Prometheus 原生的看板体验，还带 GitOps 能力和基础性的开源理念。Perses 仍处在早期，但随着它演进值得关注。

## 新治理：让 Prometheus 更包容

随着 Prometheus 持续成长，治理模型也发生了变化。我们谈到了项目向**更正式的治理结构**转变：降低参与门槛，让贡献者更容易走到项目的关键位置，共同参与 Prometheus 的未来。这一举措与其他走向成熟、拥抱更结构化、分层、透明治理模型的 CNCF 项目保持一致。

Julius 指出，Prometheus 如今被无数组织使用，确保关于它方向的决策以包容的方式做出变得很重要。新的治理框架会提供更多层级，让更广泛的社区获得更多责任、问责与权限，最终能够影响路线图，同时维持那些让 Prometheus 成为可观测性领域基石的高标准。

## 展望：Prometheus 与生态的未来

PromCon 上满是更新，比如 Prometheus 配置的自动重载、正则与查询能力、新的 Service Discovery Manager、以及 Agent 模式进入稳定阶段，我们无法在这里全部覆盖。

[3.0 Beta 已经发布](https://github.com/prometheus/prometheus/releases/tag/v3.0.0-beta.0)，欢迎试用并查阅 release notes。根据 PromCon 之后 Prometheus 维护者 DevSummit 的结论，Prometheus 3.0 的 GA 版本预计在 **2024 年 11 月 KubeCon North America** 前后发布。

在对谈收尾时，Julius 强调：Prometheus 3.0 是一个巨大的里程碑，但工作远未结束。团队已经在看下一步，包括可伸缩性改进、与 OpenTelemetry 更深的集成，以及整体用户体验的持续增强。

PromCon Europe 2024 提醒我们 Prometheus 已经走了多远。随着 Prometheus 3.0 的推出，这个项目有望在未来多年继续作为可观测性生态中的主导力量。

想了解更多？可以收听 OpenObservability Talks 的这一期：[*Prometheus 3.0 Unveiled: PromCon Highlights with Julius Volz*](https://podcasters.spotify.com/pod/show/openobservability/episodes/Prometheus-3-0-Unveiled-PromCon-Highlights-with-Julius-Volz---OpenObservability-Talks-S5E04-e2o0455)。

---

## 总结

- **升级风险很低，但别当成无痛**：3.0 移除的是废弃实验开关，绝大多数 2.x 配置可以直接跑；但如果你依赖过某些已删除的 flag 或旧版 UI 行为，升级前先过一遍 release notes。
- **真正的看点不是 3.0 本身，而是定位转变**：UTF-8 指标名、OTLP 接收、OTel 指标原生支持，这三件事合起来才是「Prometheus 成为 OTel 默认后端」的完整拼图。
- **长期存储的瓶颈在传输层**：Remote Write 2.0 提升的是断网、停机期间的可靠性，而不是查询能力；本地存储仍是短期定位，远端仍交给 Thanos / Cortex / Mimir。
- **原生直方图解决的是高基数成本**：它用桶结构的原生编码替代了传统的 `_bucket` 序列膨胀，再配合乱序写入，才真正适配 OTel 这类可能迟到上报的数据源。
- **OpenMetrics 归档是「减法」**：独立标准没做成，反而增加了生态分裂；并回 Prometheus 后，exposition 格式的演进重新回到单一源头。
- 一句话：3.0 是一次清理包袱并完成 OTel 对齐的版本，功能增量有限，方向意义更大。
