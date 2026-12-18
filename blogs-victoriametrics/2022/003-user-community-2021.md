# Vicky 用户社区 2021：感谢所有贡献！

> 原文标题：Vicky User Community 2021: Thank You for the Contributions!
> 原文链接：https://victoriametrics.com/blog/user-community-2021/
> 发布日期：2022-01-07

---


## 核心要点

- Belm0，在 MetricsQL 细节上细致而周全
- 2021 年对 VictoriaMetrics 来说是丰收的一年！
- 关于去年全部成果，详见我们的 2021 势头博客
- 这是 2021 年 7 月由 Razorpay 工程师 Venkat Vaidhyanathan 与 Vaibhav Khurana 撰写的博客
- 希望 2022 年对我们所有人都更好！

## 导读

2021 年对 VictoriaMetrics 来说是丰收的一年！我们发布了大量[新特性](https://victoriametrics.com/blog/features-roundup-2021/)，团队规模翻倍，由 VictoriaMetrics 用户撰写的[公开案例研究](https://docs.victoriametrics.com/CaseStudies.html#case-studies-and-talks)清单也翻倍，社区对产品的贡献同样如此。关于去年全部成果，详见我们的 [2021 势头博客](https://victoriametrics.com/blog/momentum-2021/)。（全文分 2 个小节展开。）

---

这一切都离不开支持我们的社区，离不开他们的帮助、耐心与创造力。

在本文中，我们要对所有帮助 VictoriaMetrics 成长为今天模样的人说一声「谢谢！」——通过回顾这一年最有趣的用户博客、并列出顶尖社区贡献者，来表达我们的感谢。

## 顶尖社区博客

我们从未能躲过的一篇说起——2020 年 12 月由 Percona 的 [Steve Hoffman](https://www.percona.com/blog/author/steve-hoffman/) 撰写的 [Foiled by the Firewall: A Tale of Transition From Prometheus to VictoriaMetrics](https://www.percona.com/blog/2020/12/01/foiled-by-the-firewall-a-tale-of-transition-from-prometheus-to-victoriametrics/)。它不只是一篇博客，而是一个充满情感与情节转折的故事，我个人读得非常享受。如果你曾好奇为什么有人会偏爱 Push 模型而非 Pull 模型、如何在资源受限的环境中运行监控、以及网络能有多复杂——这篇文章能满足你的好奇心。

> 💡 **译注**：Pull 模型指 Prometheus 主动去 scrape 目标；Push 模型指被监控对象主动把数据推给服务端。Pull 在服务发现与目标状态判断（`up` 指标）上更直观，却要求服务端能访问所有目标；Push 更适应 NAT / 防火墙后的环境，但需要额外的可靠性设计。

下一篇是 2021 年 3 月由 [UMEZAWA Takeshi](https://github.com/umezawatakeshi) 撰写的 [使用 VictoriaMetrics 与 operator 实现 Kubernetes 集群的多租户监控系统](https://blog.kintone.io/entry/2021/03/31/175256)。文章覆盖了监控领域最热门的问题之一：高可用、多租户与长期存储。作者详细讲述了在 Kubernetes 中运行高可用监控方案的过程、使用 [VictoriaMetrics Kubernetes operator](https://github.com/VictoriaMetrics/operator) 的经验，以及通过 [Ceph](https://docs.ceph.com/) 与 [TopoLVM](https://github.com/topolvm/topolvm) 实现存储持久化的做法。

2021 年 5 月，[Thomas Ptacek](https://twitter.com/tqbf) 发表了 [Fly's Prometheus Metrics](https://fly.io/blog/measuring-fly/) 博客，讲 fly-proxy、[Borgmon](https://research.google/pubs/pub43438/)、[Prometheus](https://prometheus.io/)、[Thanos](https://thanos.io/) 以及当然少不了的 Vicky（他们就是这么称呼 VictoriaMetrics 的 :-)）。这是一篇严肃而冗长的技术文章，充满细节与架构决策，并大量引用行业标准与方案。尽管如此，我一口气读完了它，强烈推荐！

[Scaling to trillions of metric data points](https://engineering.razorpay.com/scaling-to-trillions-of-metric-data-points-f569a5b654f2)——这样的标题你根本没法忽略！这是 2021 年 7 月由 [Razorpay](https://razorpay.com/) 工程师 [Venkat Vaidhyanathan](https://medium.com/u/e9b3bbbc82dd) 与 Vaibhav Khurana 撰写的博客。内容非常丰富：用 [Prometheus](https://prometheus.io/) 取代 [Nagios](https://www.nagios.org/) 与 [Icinga](https://icinga.com/) 来监控 [Kubernetes](https://kubernetes.io/) 与应用；[Prometheus](https://prometheus.io/) 的可扩展性问题；在生产环境运行 [Thanos](https://thanos.io/) 的经验；[Cortex](https://grafana.com/oss/cortex/) 与 VictoriaMetrics 架构的对比；以及最终切换到 VictoriaMetrics 带来的成本收益。文章排版精良、配图丰富，充满技术细节，以及基于亲身经验的项目架构对比。向作者们的辛勤付出致以大大的「谢谢！」

对熟悉现代监控的人来说，「high cardinality」问题并不陌生。2021 年 9 月由 [Patrik Karlström](https://abiosgaming.com/press/author/patrikabios-se/) 撰写的 [Choosing a Time Series Database for High Cardinality Aggregations](https://abiosgaming.com/press/high-cardinality-aggregations/) 讲述了指标 cardinality 的增长如何迫使他们寻找 Prometheus 的替代品。文中包含 VictoriaMetrics 与 TimescaleDB 的性能对比，而且不是基于合成 benchmark，而是基于真实的生产场景。文章结构出色、行文流畅——绝对必读！

## 顶尖社区贡献者

排名不分先后 :-)

- [Faceair](https://github.com/faceair)，贡献了多项性能优化
- [Belm0](https://github.com/Belm0)，在 MetricsQL 细节上细致而周全
- [Patsevanton](https://github.com/Patsevanton)，维护 VictoriaMetrics 的 RPM 包
- [Johnseekins](https://github.com/Johnseekins)，为 vmctl 增加 OpenTSDB 支持，并是活跃的社区成员

我们还要感谢全部 80+ 位贡献者！

我们再次向所有社区成员说一声「谢谢」，感谢你们的坦诚与支持！

希望 2022 年对我们所有人都更好！

下图示意 VictoriaMetrics 社区与产品的互动关系：

```
     ┌──────────────────────────────────────────────────────────────┐
     │                     VictoriaMetrics 社区                     │
     └───────────────────────────┬──────────────────────────────────┘
                                 │
      ┌──────────────┬───────────┼────────────┬──────────────┐
      │              │           │            │              │
 ┌────▼────┐   ┌─────▼─────┐ ┌───▼────┐  ┌────▼─────┐  ┌─────▼──────┐
 │ 用户博客 │   │ 代码贡献  │ │ 打包   │  │ 案例研究 │  │ 问题与反馈 │
 │ 真实经验 │   │ 优化/特性 │ │ RPM 等 │  │ 生产实践 │  │ issue/PR   │
 └────┬────┘   └─────┬─────┘ └───┬────┘  └────┬─────┘  └─────┬──────┘
      │              │           │            │              │
      └──────────────┴───────────┼────────────┴──────────────┘
                                 ▼
                    ┌────────────────────────────┐
                    │  VictoriaMetrics 产品演进   │
                    │  更快 / 更省 / 更易用      │
                    └────────────────────────────┘
```

---

## 总结

**关键结论**

- Belm0，在 MetricsQL 细节上细致而周全
- 2021 年对 VictoriaMetrics 来说是丰收的一年！
- 关于去年全部成果，详见我们的 2021 势头博客

**行文脉络**

- 顶尖社区博客
- 顶尖社区贡献者

*（本段由正文结构与核心要点自动整理。）*
