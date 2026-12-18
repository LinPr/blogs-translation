# 来 PromCon 2019 找我们！

> 原文标题：Come See Us at PromCon 2019!
> 原文链接：https://grafana.com/blog/come-see-us-at-promcon-2019/
> 发布日期：2019-10-09

---

## 核心要点

- 第四届 PromCon 于 2019 年 11 月 7–8 日在慕尼黑 Google 办公室举办，注册参会者 220 人。
- Grafana Labs 团队带来 4 场演讲：Cortex vs Thanos、Prometheus + Jaeger、TSDB 一年回顾、Prometheus 直方图的过去现在未来。
- Cortex 与 Thanos 都是 CNCF 项目，都复用大量 Prometheus 组件，但对「如何把这些部件拼起来」采取了根本不同的路线——这是 2019 年选型时最实际的权衡点。
- 用 Prometheus 承载 Jaeger 的规模实践让 Cortex 快了 10 倍，Exemplar 则让 latency dashboard 能直接跳到对应 trace。
- TSDB 那场覆盖 Prometheus 2.0 以来的具体改进：backfilling、按磁盘大小保留、WAL 压缩、读优化、compaction 的内存与分配优化、查询优化。

## 导读

这是一篇会议预告，回答的是「PromCon 2019 上值得听哪几场」。它把 Grafana Labs 四场演讲的题目、时间和问题域列清楚，同时顺手给出了每场的技术切口：Cortex 与 Thanos 的架构分歧、Prometheus 与 Jaeger 如何互相借力、TSDB 引擎一年里改了哪些地方、以及直方图这类分布型指标为什么难做对。对当时没到现场的人，这篇的价值在于它等于一份 2019 年 Prometheus 生态的技术议题索引——四场演讲覆盖的正是那个时间点上最受关注的四个方向。读完你能拿到具体的场次安排，以及每场背后要解决的实际工程问题。

---

第四届年度 [PromCon](https://promcon.io/2019-munich/) 下个月在慕尼黑举行！如果你是那 220 位已注册、将于 11 月 7 日和 8 日聚在 Google 慕尼黑办公室讨论 [Prometheus](https://prometheus.io/) 一切的参会者之一，记得去看看 Grafana Labs 团队成员做的这几场演讲。如果来不了，活动结束后回到博客看回顾。

## 演讲

**11 月 7 日（周四）16:15：** **[Two Households, Both Alike in Dignity: Cortex and Thanos](https://promcon.io/2019-munich/talks/two-households-both-alike-in-dignity-cortex-and-thanos/)**

[Cortex](https://github.com/cortexproject/cortex) 和 [Thanos](https://github.com/thanos-io/thanos) 都是 CNCF 项目，都为「把你的 [Prometheus](https://grafana.com/oss/prometheus/?pg=come-see-us-at-promcon-2019&plcmt=in-text) 部署扩展到多站点」提供方案。它们与 Prometheus 共享很多组件，但在「这些部件如何拼在一起」上走的是根本不同的路线。Grafana Labs 的 [Tom Wilkie](https://github.com/tomwilkie) 和 Red Hat 的 [Bartlomiej Plotka](https://github.com/bwplotka) 会帮你理解这两个项目各自的取舍与长处，好让你判断哪一个更适合你的组织。

**11 月 8 日（周五）11:15：** **[Prometheus and Jaeger: A Match Made in Heaven!](https://promcon.io/2019-munich/talks/prometheus-and-jaeger-a-match-made-in-heaven/)**

Prometheus 维护者、Grafanista [Goutham Veeramachaneni](https://github.com/Gouthamve) 会深入讲解 Grafana Labs 如何用 Prometheus 大规模运行 [Jaeger](https://github.com/jaegertracing/jaeger)——由 CNCF 托管的开源分布式追踪方案——从而让 [Cortex](https://github.com/cortexproject/cortex) 快了 10 倍。他还会演示 Prometheus 如何帮上忙：[提供 Exemplar](https://grafana.com/blog/2019/09/09/how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/?pg=come-see-us-at-promcon-2019&plcmt=in-text)，让你能从延迟 dashboard 直接跳到对应的 trace。

**11 月 8 日（周五）13:00：** **[TSDB: 1 Year In](https://promcon.io/2019-munich/talks/tsdb-1-year-in/)**

Grafana Labs 的 [Ganesh Vernekar](https://github.com/codesome) 会讲 [TSDB](https://github.com/prometheus/tsdb)——Prometheus 的存储引擎——自 Prometheus 2.0 发布以来加入的大量增强与新特性。他还会逐项拆解这些进展如何影响 Prometheus，以及把它们嵌进自己应用的开发者可以怎么利用：包括了 backfilling、按磁盘大小保留、WAL 压缩与读优化、compaction 的分配与内存优化、以及查询优化。

**11 月 8 日（周五）15:00：** **[Prometheus Histograms – Past, Present, and Future](https://promcon.io/2019-munich/talks/prometheus-histograms-past-present-and-future)**

在用指标搭建的监控系统里表达分布，既重要又困难；做对了能解锁很多强大的用例。Prometheus 维护者、Grafanista [Björn Rabenstein](https://github.com/beorn7) 会讲 Prometheus 在这方面已经提供了什么、histogram 与 summary 这两种指标类型的历史，以及正在进行的研究为未来准备了什么。

## 约个会吧

如果你想知道 Grafana Labs 能在你的 Prometheus 之旅上帮什么忙——包括面向自建 Prometheus 部署的支持，以及我们的 Grafana Cloud Hosted Prometheus 服务——[给我们留个信](https://grafana.com/contact?pg=come-see-us-at-promcon-2019&plcmt=in-text)，我们会在慕尼黑安排时间聊聊。

[在 PromCon 安排一次会面](https://grafana.com/contact)

> 💡 **译注**：为什么 2019 年「Cortex 还是 Thanos」会被单独拿出来讲一场？因为两者要解决的其实是同一个约束的另一半。Prometheus 单机在存储和查询上都有天花板，走出单机的办法有两种：Cortex 把 Prometheus 拆成可水平扩展的微服务（distributor / ingester / querier 等），数据写进对象存储，本地基本不留东西；Thanos 则尽量保留原生 Prometheus 不变，在它旁边加一个 sidecar 把块上传到对象存储，再用一套跨块的 querier 做全局查询。前者是「重写这条流水线」，后者是「旁挂一层」。所以选型的实际判断标准不是谁性能好，而是你愿不愿意改现有 Prometheus 的部署形态：能接受重写就选 Cortex（换更好的多租户与写入扩展性），希望 Prometheus 原样不动就选 Thanos（代价是有 sidecar 与查询层的额外复杂度）。顺带一提，TSDB 那场列出的 backfilling 和按磁盘大小保留（size-based retention）都是运维最直接的痛点——前者解决「历史数据怎么补进来」，后者解决「磁盘先满还是时间先到」这两件一直互相打架的事。

## 总结

- 四场演讲可以看作 2019 年 Prometheus 生态的四条主线：多站点扩展（Cortex/Thanos）、与追踪打通（Jaeger + Exemplar）、存储引擎演进（TSDB）、分布型指标的语义（histogram/summary）。
- 选 Cortex 还是 Thanos，本质是「是否愿意改变 Prometheus 的部署形态」，而不是单纯的性能对比；判断依据是你能接受多大的架构改造。
- Exemplar 是把指标和 trace 连起来的那个具体机制：延迟图上某个尖峰能直接跳到造成它的那条 trace，省掉的正是「先看指标再猜哪条链路」的排障时间。
- 直方图这件事之所以值得单开一场，是因为分布无法用几个 gauge 表达；bucket 如何切、summary 的分位数为何不可聚合，都是会直接影响结论正确性的设计选择。
- 读这类会议预告要注意它的时间属性：文中所有链接、时间和产品状态都停留在 2019 年 10 月，PromCon 的场次与议题只对应那一届。
