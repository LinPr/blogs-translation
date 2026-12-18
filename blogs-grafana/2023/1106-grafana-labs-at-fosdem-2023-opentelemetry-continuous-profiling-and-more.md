# Grafana Labs 在 FOSDEM 2023：OpenTelemetry、持续性能剖析，以及更多

> 原文标题：Grafana Labs at FOSDEM 2023: OpenTelemetry, continuous profiling, and more
> 原文链接：https://grafana.com/blog/grafana-labs-at-fosdem-2023-opentelemetry-continuous-profiling-and-more/
> 发布日期：2023-01-27

---

## 核心要点

- FOSDEM 2023 于 2 月 4–5 日在布鲁塞尔 Université Libre de Bruxelles 举办，规模约 8,000 名参会者、759 场演讲、55 个 devroom，参会免费、由志愿者运营。
- Grafana Labs 连续第五年在会场设展台（K 楼一层），现场交流开源项目、顺手拿贴纸。
- 由 Fabian Stäber、Richard “RichiH” Hartmann 与本文作者共同主持的 Monitoring and Observability devroom 办到第七年，今年排在 2 月 5 日（周日）的 Lameere UB2.252A，是仅次于 Janson 的第二大房间。
- 该 devroom 的 4 场演讲集中在三条主线：OpenTelemetry、持续性能剖析（continuous profiling）与 eBPF。
- Grafana 员工另有 3 场 FOSDEM 官方议程：开幕、基础设施回顾、闭幕。

## 导读

这是一则参会通告，回答的是「Grafana 在 FOSDEM 2023 上出现几次、在哪里、讲什么」。答案分三层：K 楼一层的 Grafana Labs 展台（第五年）、周日整天的 Monitoring and Observability devroom（第七年，4 场演讲），以及 3 场 FOSDEM 官方议程。真正有信息量的是 devroom 的选题分布——OpenTelemetry、持续性能剖析、eBPF 三条线，恰好是 2023 年初可观测性社区投入最多的地方。读完你能拿到一张可以照着走的日程表，以及一个判断：这届社区关心的是「统一采集协议」和「比指标更细的成本归因」。

---

我们非常高兴能再次线下参加 [FOSDEM](https://fosdem.org/2023/)！FOSDEM 办过一些我参加过的最好的线上活动，但没有什么能比得上[线下活动](https://grafana.com/blog/2022/12/27/grafana-labs-top-10-moments-2022/?pg=grafana-labs-at-fosdem-2023-opentelemetry-continuous-profiling-and-more&plcmt=in-text)和现场观众。FOSDEM 还以它的 hallway track 闻名，而那种体验只有在现实里才有。

如果你从没听说过 FOSDEM，那我很乐意告诉你：它是地球上同类活动中规模最大的开源会议——对参会者免费，由志愿者运营。会议每年二月的第一个周末举行（今年是 2 月 4 日至 5 日），地点在布鲁塞尔的 [Université Libre de Bruxelles](https://www.ulb.be/en)。届时会有大约 8,000 名参会者、759 场演讲，以及 55 个不同的 developer room（也就是 devroom）。

> 💡 **译注**：devroom 是 FOSDEM 最有特色的组织方式——它把议程切成几十条并行分轨，每条分轨由对应社区自己征集、自己筛选演讲，而不是由大会统一排。所以看一个 devroom 的议题分布，基本就能看出这个领域当年在关心什么。本文提到的 Monitoring and Observability devroom 由 Grafana 一方主持了七年，正好是一条观察可观测性演进的纵线：早年是「怎么采集指标」，后来是「怎么统一协议」，现在轮到「怎么解释成本」。

FOSDEM 给了我们直接和用户对话、接触更广泛监控与可观测性社区、以及就「如何把监控与可观测性做得更好」交换想法的机会。Grafana 能与许多[不同的数据源](https://grafana.com/grafana/plugins/?pg=grafana-labs-at-fosdem-2023-opentelemetry-continuous-profiling-and-more&plcmt=in-text)集成，所以 FOSDEM 是一个很好的场合，让我们能在同一个地方接触各类软件的用户、贡献者和维护者。

## 来 Grafana Labs 的 FOSDEM 展台找我们

今年是我们第五年在 FOSDEM 拥有 [Grafana Labs 展台](https://fosdem.org/2023/stands/)。每年我们都能听到[关于我们的工具被如何使用的好故事](https://grafana.com/blog/2022/12/30/grafana-dashboards-in-2022/?pg=grafana-labs-at-fosdem-2023-opentelemetry-continuous-profiling-and-more&plcmt=in-text)，也直接从社区拿到很好的反馈。我个人最喜欢的 FOSDEM 故事之一，是有人用 Grafana [监控蜂箱](https://www.youtube.com/watch?v=SKwkrjGETgg)。

如果你对 Grafana Labs 的[开源软件](https://grafana.com/blog/2022/12/28/grafana-labs-open-source-projects-2022/?pg=grafana-labs-at-fosdem-2023-opentelemetry-continuous-profiling-and-more&plcmt=in-text)有任何问题或反馈，或者只是想和监控、可观测性爱好者待一会儿，别客气，来 **K 楼一层** 找我们。想要贴纸的话我们也备好了——Grafana Labs 展台上永远有贴纸！

## 进一步了解 OpenTelemetry、持续性能剖析与应用监控

Fabian Stäber、Richard “RichiH” Hartmann 和我本人主持 FOSDEM 的 Monitoring and Observability devroom 已经七年了。今年的场次在 2 月 5 日（周日），地点是 [Lameere UB2.252A（Lameere）](https://fosdem.org/2023/schedule/room/ub2252a_lameere/)——Janson 之外最大的房间。连续多年审阅投稿是件很迷人的事，能看到整个行业在怎么变。今年最大的几个方向是 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=grafana-labs-at-fosdem-2023-opentelemetry-continuous-profiling-and-more&plcmt=in-text)、[持续性能剖析](https://grafana.com/blog/2022/07/08/how-continuous-profiling-can-help-track-resource-usage-reduce-latencies-and-more/?pg=grafana-labs-at-fosdem-2023-opentelemetry-continuous-profiling-and-more&plcmt=in-text)和 eBPF。

- 周日 09:00 - 09:05 RichiH Hartmann - [Monitoring and Observability Devroom 开场](https://fosdem.org/2023/schedule/event/intro/)
- 周日 10:30 - 11:00 Fabian Stäber - [用 Grafana 和 OpenTelemetry 做应用监控](https://fosdem.org/2023/schedule/event/apm/)
- 周日 13:10 - 13:40 Christian Simon - [落地持续性能剖析：搞清你的代码如何使用 CPU 与内存](https://fosdem.org/2023/schedule/event/profiling/)
- 周日 13:50 - 14:20 Owen Diehl 与 Kaviraj Kanagaraj - [Loki：还是日志，但要云原生](https://fosdem.org/2023/schedule/event/loki/)

你也可以在下面这几场由 FOSDEM 工作人员统筹的演讲中见到 Grafanista（Grafana 员工的自称）：

- 周六 09:30 - 09:55 [欢迎来到 FOSDEM 2023](https://fosdem.org/2023/schedule/event/keynotes_welcome/)
- 周日 15:40 - 15:55 [FOSDEM 基础设施回顾](https://fosdem.org/2023/schedule/event/fosdem_infrastructure/)
- 周日 17:50 - 18:15 [FOSDEM 2023 闭幕](https://fosdem.org/2023/schedule/event/closing_fosdem/)

---

## 总结

- **先记时间与地点**：2 月 4–5 日，布鲁塞尔 ULB 校园；8,000 人、759 场演讲、55 个 devroom，全部免费。规模决定了你必须提前挑分会场，否则一天只能走两三个房间。
- **展台是低门槛入口**：K 楼一层，第五年。适合带着「我们的栈该怎么接 Grafana」这类开放问题去聊，比听演讲更容易拿到针对性答案。
- **devroom 选题就是行业温度计**：OpenTelemetry 解决采集协议统一，持续性能剖析解决「指标看不到函数级成本」，eBPF 解决「不改代码怎么拿数据」。三者的共同点是降低采集侧的人力投入。
- **4 场 devroom 演讲可按需取用**：想了解 APM 全貌看 Fabian 那场，想搞性能归因看 Christian 的 profiling 场，想理解 Loki 的设计取舍看 Owen 与 Kaviraj 那场。
- 一句话：这是一份日程通告，不是技术长文；它的价值在于让你在两天里把注意力放在「协议统一」和「成本归因」这两条主线上。
