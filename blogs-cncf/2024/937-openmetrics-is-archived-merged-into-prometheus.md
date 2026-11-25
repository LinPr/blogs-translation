# OpenMetrics 已归档，并入 Prometheus

> 原文标题：OpenMetrics is archived, merged into Prometheus
> 原文链接：https://www.cncf.io/blog/2024/09/18/openmetrics-is-archived-merged-into-prometheus/
> 发布日期：2024-09-18
> 原文作者：Dotan Horovits

---

## 核心要点

- 2024 年 7 月，CNCF TOC 通过 issue #1364，正式批准 OpenMetrics 归档并将其迁回 Prometheus 名下，一个「把 Prometheus exposition format 拆成独立标准」的实验就此结束。
- OpenMetrics 最初的目标是做工具无关的开放规范，甚至一度推动成为 IETF 标准（RFC2119），但从未落地。
- 失败的根本原因是格式与存储耦合：Prometheus 之外的工具有自己的格式，而抽象通用格式在现实中很难与各工具内部的数据表示解耦。
- 副作用是让 Prometheus 用户困惑——OpenMetrics 与 Prometheus 格式高度相似又有分歧点，到底该用哪个导出、该收哪种格式，一直说不清。
- 作者结论：一个项目可以同时是工具和规范，正如 OpenTelemetry 那样，不必为此拆成两个项目；合并会简化生态、减少困惑与额外开销。

## 导读

这是一篇「讣告 + 复盘」，但作者 Dotan Horovits 的立场并非惋惜。OpenMetrics 从 2017 年前后独立出去，想做一件很漂亮的事：把 Prometheus 的指标暴露格式变成任何监控工具都能实现的开放标准，最好还能进 IETF。几年下来，这件事没成，2024 年 7 月被 CNCF TOC 正式归档并合回 Prometheus。文章解释了它为什么失败，以及为什么「失败并合回去」其实是好事——顺带点出一个更普遍的问题：抽象统一格式的野心，往往败给格式与存储的耦合。

---

上个月，[OpenMetrics 项目被正式归档](https://github.com/cncf/toc/issues/1364)并并入 Prometheus。一个开源项目的旅程就此结束，而终点恰好是它的起点。

（原文此处附有一张 CNCF TOC GitHub Issue #1364 的截图。）

这段历史挺有意思。[OpenMetrics](https://github.com/OpenObservability/OpenMetrics) 最初诞生时，是想把 [Prometheus 的暴露格式（exposition format）](https://prometheus.io/docs/instrumenting/exposition_formats/)拆出来，做成一个独立、与具体工具无关的开放规范。

它甚至被放到了 GitHub 上一个新的独立伞形仓库里，叫 *OpenObservability*（与我的播客 [OpenObservability Talks](https://podcasters.spotify.com/pod/show/openobservability) 没有关系 😊）。

图片来源：[openmetrics.io](https://openmetrics.io/)

几年前还有过一段时间，有人尝试把它变成正式的 IETF 开放标准（RFC2119），但这件事没有结果。

> 对开放标准和监控领域来说都是好消息。[#OpenMetrics](https://twitter.com/hashtag/OpenMetrics?src=hash&ref_src=twsrc%5Etfw) 的目标是把 Prometheus 的暴露格式变成 IETF 下的标准。
> 有意思的是，它和 OpenTelemetry 会怎么并存 [#opensource](https://twitter.com/hashtag/opensource?src=hash&ref_src=twsrc%5Etfw) [#observability](https://twitter.com/hashtag/observability?src=hash&ref_src=twsrc%5Etfw) [#devops](https://twitter.com/hashtag/devops?src=hash&ref_src=twsrc%5Etfw) [@PrometheusIO](https://twitter.com/PrometheusIO?ref_src=twsrc%5Etfw) <https://t.co/wyfrwVNpQI>
>
> — 𝙳𝚘𝚝𝚊𝚗 𝙷𝚘𝚛𝚘𝚟𝚒𝚝𝚜 ✈️ DevTalks Cluj 🇷🇴 (@horovits) [2020 年 11 月 18 日](https://twitter.com/horovits/status/1329055658663096327?ref_src=twsrc%5Etfw)

但归根结底，[Prometheus 今天已经是事实标准](https://horovits.medium.com/prometheus-roadmap-and-latest-updates-fbede9b5cc9)，至少在云原生领域是如此。如今很多工具开箱就支持[按 Prometheus 格式导出指标](https://prometheus.io/docs/instrumenting/exporters/)。

至于 Prometheus 生态之外的工具，它们有自己的格式，也没有要切换的意思。原因很直接：抽象通用暴露格式这个想法虽然优雅，但现实里这些格式与工具内部存储、表示数据的方式是高度耦合的。

为了把 OpenMetrics 做得比「就是 Prometheus 格式」更大，它还在 Prometheus 用户中造成了一些困惑——导出和接收指标时间序列时到底该用哪种格式？两者相当相似、却又存在分歧点，这让事情更加混乱。

更不用说整个社区里[层出不穷的 Open<X> 项目](https://horovits.medium.com/quick-dictionary-to-open-x-projects-in-observability-e9e48f0113de)带来的困惑了。

## OpenMetrics 终于回到了它一直属于的地方——Prometheus 格式

上个月，也就是 2024 年 7 月，[云原生计算基金会](https://horovits.medium.com/a-fireside-chat-with-cncfs-cto-on-opentelemetry-and-more-8badb90d945)（简称 CNCF）的技术监督委员会（TOC）批准并签署了 OpenMetrics 的归档，以及将其迁移到 Prometheus 名下。

归根到底这是件好事。一个项目可以既是工具又是规范，就像我们对 [OpenTelemetry](https://logz.io/learn/opentelemetry-guide//) 做的那样，没有必要在这里拆成两个项目。这次合并会让围绕 Prometheus 的各项工作重新对齐，简化结构，减少困惑与额外开销。

> 💡 **译注**：为什么「一个项目同时是工具和规范」比「工具 + 独立规范」更有效？因为规范的实现者、受益者和维护者如果是同一批人，格式演进时不需要跨项目协调：Prometheus 每加一个特性（如原生直方图、exemplar），不需要再等一个独立规范组织走一遍提案流程。OpenMetrics 的困境正在于此——它想定义「比 Prometheus 更通用」的格式，但除 Prometheus 之外没有足够多的实现者愿意跟进，规范就失去了一致的落地反馈，最终变成一个和 Prometheus 格式「相似但不同」的第三选项，反而增加了选择成本。

**OpenMetrics 已死，OpenMetrics 万岁（以 Prometheus 格式的身份）。**

关于可观测性领域的开放规范，可以在这里继续阅读：[open specifications in observability here](https://medium.com/@horovits/the-rise-of-open-standards-in-observability-highlights-from-kubecon-13694e732c97)。

---

## 总结

- **这是一次「拆出去再合回来」的闭环**：OpenMetrics 因不满 Prometheus 格式被绑定在单一工具上而生，最终因无法形成独立生态而回归。
- **失败点不在技术，而在协调成本**：规范要活下去必须有多个独立实现者，而指标格式与各工具内部存储强耦合，跨工具的统一格式很难获得真实落地。
- **「相似但不同」是最坏的选项**：OpenMetrics 与 Prometheus 格式的细微分歧，让用户在选择导出格式时多了一层无谓的判断成本。
- **判断标准可以复用**：当你想把一个项目拆成「工具 + 独立规范」时，先问「除了原生实现者，还有谁会照着这个规范写实现」。
- **对现有用户的实际影响很小**：绝大多数人在用的本来就是 Prometheus 格式，归档只是把名字和归属理清。
- 一句话概括：开放标准的成败不只取决于设计是否优雅，更取决于有没有足够多的独立实现者愿意跟进。
