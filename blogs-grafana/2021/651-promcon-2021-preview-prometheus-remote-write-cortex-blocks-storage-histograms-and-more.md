# PromCon 2021 前瞻：Prometheus remote write、Cortex blocks storage、histogram 等议题

> 原文标题：PromCon 2021 preview: Prometheus remote write, Cortex blocks storage, histograms, and more
> 原文链接：https://grafana.com/blog/promcon-2021-preview-prometheus-remote-write-cortex-blocks-storage-histograms-and-more/
> 发布日期：2021-05-01

---

## 核心要点

- PromCon Online 2021 于 5 月 3 日（周一）全天线上举行，是 KubeCon + CloudNativeCon 的同期活动。
- Grafana Labs 团队共带来 5 场分享，时间跨度从 10:10 CEST 到 17:35 CEST，由 Richard “Richi” Hartmann 以开场（10:00）与闭幕（17:55）致辞首尾串起。
- 议题覆盖 Prometheus 社区治理、数百 TB Cortex 数据转 TSDB blocks、remote write 的适用边界与 v2 设想、稀疏高分辨率 histogram、以及 Alertmanager 新增的 matcher。
- Tom Wilkie 会讲清 remote write「适合什么、不适合什么」，并抛出 v2 可能的方向：streaming、metadata、exemplar。
- Peter Štibraný 会分享把 Grafana Labs 数百 TB Cortex 数据转成 TSDB blocks 的可扩展工具链，以及用 Go 生成 block 的坑。

## 导读

这是一份会议日程预告，回答的是「PromCon 2021 上跟 Prometheus 存储与协议相关的内容有哪些、值不值得蹲直播」。五个议题其实指向同一条主线：Prometheus 正在从单机 TSDB 走向「remote write 作为通用写入协议 + 对象存储 blocks 作为长期底座」的形态，而 histogram 与 Alertmanager matcher 则是这条主线上的两个具体痛点。读完你能拿到每场分享的时间、讲者与要点，也能判断哪些议题与自己的集群规模、查询跨度最相关。

---

准备好一头扎进 [Prometheus](https://grafana.com/oss/prometheus/) 的世界了吗？

[PromCon Online 2021](https://promcon.io/2021-online/) 将是一场全天线上活动，专注 [Prometheus 监控系统](https://prometheus.io/)，时间是 5 月 3 日（周一），作为 [KubeCon + CloudNativeCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/) 的同期活动举办。

Grafana Labs 团队的贡献者与维护者，会和成千上万的活跃 Prometheus 用户与爱好者一起在线观看这场大会，多位 Grafanista 也[已排入日程](https://promcon.io/2021-online/schedule/)，分享他们关于 Prometheus 与监控的最新心得。（别错过！现在[报名](https://promcon.io/2021-online/register/)还来得及。）

Grafana Labs 社区总监（同时也是 PromCon 组织者）Richard “Richi” Hartmann 将为这排得满满的一天加上首尾：开场致辞 10:00 CEST 开始，闭幕致辞 17:55 CEST 开始。以下是 Grafana Labs 团队在中间时段要讲的全部内容预览：

**Making Prometheus more open**（10:10–10:40 CEST）
Grafana Labs 社区总监、Prometheus 维护者 [Richard “Richi” Hartmann](https://grafana.com/blog/2020/01/31/meet-the-grafana-labs-team-richard-richih-hartmann/) 将概述 Prometheus 团队如何积极让社区变得更开放、更友好。

**How we converted our Cortex data to TSDB blocks**（11:45–12:15 CEST）
Grafana Labs 软件工程师 [Peter Štibraný](https://grafana.com/blog/2020/03/13/meet-the-grafana-labs-team-cortex-maintainer-peter-%C5%A1tibran%C3%BD/) 将介绍他的团队如何编写可扩展的工具，把 Grafana Labs 存放在 Cortex 里的数百 TB 数据转换成 TSDB blocks。Štibraný 还会分享 Prometheus TSDB 内部实现的一些细节，说明用 Go 代码生成 TSDB block 有多简单——以及要避开哪些坑。

**The future is bright, the future is Prometheus remote write**（13:55–14:25 CEST）
Grafana Labs 产品副总裁、Prometheus 维护者 [Tom Wilkie](https://grafana.com/author/tom/) 将讨论通过 remote write 把数据推给 Prometheus 的用例——更重要的是，它*不*适用于哪些场景。他还会给出该协议更完整的规范说明，以及一些未来计划，包括 remote write v2 可能长什么样。（Streaming？Metadata？Exemplar？）

> 💡 **译注**：remote write 常被当成「Prometheus 的通用写入接口」来用，但它最初的设计目标是让 Prometheus 把本地抓到的数据复制到远端（长期存储、另一套 Prometheus），而不是让任意客户端把它当数据库写入。这个区别决定了 v2 的核心矛盾：协议要携带多少元数据（metadata、exemplar、native histogram）才能让接收端正确重建语义，同时又不能把每条样本的开销推高到难以承受。会上那三个问号，问的其实是「元数据放在流里还是放在旁路」。

**A new kid in histogram town**（15:05–15:35 CEST）
Grafana Labs 工程师、Prometheus 维护者 [Björn “Beorn” Rabenstein](https://grafana.com/blog/2019/08/02/meet-the-grafana-labs-team-bj%C3%B6rn-beorn-rabenstein/) 将讨论他让 Prometheus 拥有更好 histogram 的工作。在一份题为「Sparse high-resolution histograms for Prometheus」的[设计文档](https://docs.google.com/document/d/1cLNv3aufPZb3fNfaJgdaRBZsInZKKIHo9E6HinJVbpM/edit?usp=sharing)指引下，Rabenstein 会说明团队当前如何改进 histogram，告诉你哪些已经可用、下一步是什么。

**New matchers in the Alertmanager config and silences**（17:30–17:35 CEST）
前 Grafana Labs 软件工程实习生 [Atibhi Agrawal](https://grafana.com/author/atibhiagrawal/) 将带来一场闪电演讲，讲解 Prometheus Alertmanager 中新增的 matcher。

> 💡 **译注**：把这场「5 分钟闪电演讲」和前面 30 分钟的分享放在一起看，恰好说明 Alertmanager 的 matcher 变化为什么值得关注：silence 匹配的是标签，而 matcher 的语义（是否支持正则、是否区分空标签）决定了「这条告警到底会不会被静音」。静音匹配写错时不会报错，只会安静地不生效——这是排障时最费时间的一类问题。

期待在 PromCon 2021 与你（在线）相见！想了解 Grafana Labs 上所有最新的 Prometheus 相关动态，请看[我们的博客](https://grafana.com/categories/prometheus/)。

---

## 总结

- **五个议题有一条共同主线**：remote write 作为写入通道、blocks 作为长期存储底座，这正对应当时 Cortex/GEM 这类系统的架构演进方向。
- **最值得关注的不是产品宣讲，而是边界讨论**：Tom Wilkie 那场明确讲「remote write 不适合什么」，这类反面清单比功能列表更有决策价值。
- **TSDB blocks 那场是实战经验**：数百 TB 数据在线转换、用 Go 生成 block 的坑，对做过 Cortex 迁移的团队直接可复用。
- **histogram 是当时最活跃的改造点**：稀疏高分辨率 histogram 直接关系到 native histogram 的可行性与存储成本。
- 一句话：这是 2021 年 Prometheus 生态从「单机抓取」转向「协议化写入 + 对象存储」的现场切片。
