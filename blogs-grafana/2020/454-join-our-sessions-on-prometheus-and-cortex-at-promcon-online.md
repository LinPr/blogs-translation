# PromCon Online 上的 Prometheus 与 Cortex 演讲：来听我们的场次

> 原文标题：Join our sessions on Prometheus and Cortex at PromCon Online
> 原文链接：https://grafana.com/blog/join-our-sessions-on-prometheus-and-cortex-at-promcon-online/
> 发布日期：2020-07-15

---

## 核心要点

- PromCon Online 于 2020-07-15 15:45 UTC 开始，注册免费，Grafana Labs 有三位团队成员演讲。
- Marco Pracucci（Cortex 维护者）与 Red Hat 的 Bartłomiej Płotka（Thanos 共同作者）在 7 月 15 日 17:15 UTC 讲两个「潜在竞争」的 CNCF 项目如何从各自独立的扩容方案走向互相借鉴。
- 7 月 16 日 16:30 UTC，Prometheus 维护者 Ganesh Vernekar 讲 TSDB 一年的改进：隔离（isolation）、head block 全 chunk 的内存映射（内存占用最多降低 40%），以及加载 block 与 compaction 的内存优化。
- 7 月 16 日 17:15 UTC，Richard 'RichiH' Hartmann 讲 Prometheus 生态的现状与未来，包括上一周的 Prometheus dev summit 的结论。

## 导读

这是一份会议预告，回答的是「PromCon Online 第一天到第二天，哪三场值得排进日程」，顺带给出了每场的主题与时间。三场恰好覆盖了 Prometheus 生态的三个层面：单个 TSDB 引擎的性能优化（Ganesh Vernekar）、多个 Prometheus 副本如何共同承担长期存储（Marco Pracucci 与 Bartłomiej Płotka 讲 Cortex 与 Thanos 的协作）、以及整个项目与社区的方向（RichiH）。读完你会知道这三场各自解决什么问题，也能顺带理解 2020 年 Cortex 与 Thanos 这对「同类方案」的竞合关系——它们面对的是同一个目标：让 Prometheus 的指标能横向扩展并且长期保存。

---

PromCon Online——专注于 [Prometheus](https://grafana.com/oss/prometheus/?pg=join-our-sessions-on-prometheus-and-cortex-at-promcon-online&plcmt=in-text) 监控系统的会议——今天 15:45 UTC 开始。你可以[在这里注册（免费）并观看演讲](https://promcon.io/2020-online/register/)。

Grafana Labs 有三位团队成员将发表演讲。欢迎收看！

### [Sharing Is Caring: Leveraging Open Source to Improve Cortex & Thanos](https://promcon.io/2020-online/talks/sharing-is-caring--leveraging-open-source-to-improve-cortex---thanos/)

**7 月 15 日（周三）17:15 UTC**

Grafana Labs 的 Marco Pracucci（Cortex 维护者）与 Red Hat 的 Bartłomiej Płotka（Thanos 共同作者）联手，讲述这两个「潜在竞争」的 CNCF 项目多年来如何建立起紧密的合作。它们最初为了解决同一个目标——横向扩展 Prometheus——而采用了完全不同的设计，后来开始互相学习、甚至互相影响，这一切都得益于开源。

> 💡 **译注**：Cortex 与 Thanos 的分歧不在「要不要扩展」，而在扩展的边界画在哪。Thanos 保留每个 Prometheus 实例的本地 TSDB，通过 sidecar 把 block 上传到对象存储，再由 querier 在查询时把多个来源合并——Prometheus 仍是主体，只是存储被外置；Cortex 则把 Prometheus 拆成 distributor、ingester、querier、compactor 等微服务，写入路径本身就被重写，目标是多租户的托管服务。前者改动小、保留单机语义，后者能承载任意规模的租户隔离，代价是运维复杂度高得多。理解了这条分界线，才能看懂「两个项目互相借鉴」具体借的是什么：Thanos 借的是索引与 compaction 的经验，Cortex 借的是块存储布局与查询下推的实践。

### [TSDB: Year in Review](https://promcon.io/2020-online/talks/tsdb--year-in-review/)

**7 月 16 日（周四）16:30 UTC**

Prometheus 维护者 Ganesh Vernekar 将概述过去一年里对 TSDB（Prometheus 的存储引擎）所做的改进与优化，包括：隔离（isolation）、[head block 全 chunk 的内存映射](https://grafana.com/blog/2020/06/10/new-in-prometheus-v2.19.0-memory-mapping-of-full-chunks-of-the-head-block-reduces-memory-usage-by-as-much-as-40/?pg=join-our-sessions-on-prometheus-and-cortex-at-promcon-online&plcmt=in-text)（内存占用最多降低 40%），以及加载 block 与 compaction 的内存优化。

### [The Future of Prometheus and Its Ecosystem](https://promcon.io/2020-online/talks/the-future-of-prometheus-and-its-ecosystem/)

**7 月 16 日（周四）17:15 UTC**

Prometheus 维护者 Richard "RichiH" Hartmann 将梳理自上一届 PromCon 以来发生了什么、近期会有什么、上周的 Prometheus dev summit 得出了什么结论，以及这些对 Prometheus 周边生态意味着什么。

## 总结

- **三场演讲对应三层问题**：单机引擎（TSDB 的内存与 compaction）、横向扩展（Cortex / Thanos 如何把 Prometheus 的存储拉成集群）、社区方向（RichiH 的生态综述）。想系统了解 Prometheus 的演进，按这个顺序看收益最大。
- **Cortex 与 Thanos 不是非此即彼**：原文用的是「potentially competing」，重点在「如何协作」——两者都在解决 Prometheus 长期存储与水平扩展，设计路径不同但共享了大量经验与代码层面的启发。
- **TSDB 那场有可量化的收益**：head block 全 chunk 内存映射让内存占用最多下降 40%，这条数字比「性能优化」这类笼统说法有用得多，值得对着那篇 6 月的技术博客一起看。
- **注意这是预告而非纪要**：文中只有主题与时间，没有任何演讲内容、结论或幻灯片，想看细节要去 PromCon 的 talk 页面或录播。
- 一句话：这是一份 2020 年 Prometheus 生态「引擎—扩展—社区」三条线的会议日程索引。
