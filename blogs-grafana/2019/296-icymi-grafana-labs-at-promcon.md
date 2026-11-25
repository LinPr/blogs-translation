# 回顾：Grafana Labs 在 PromCon 的这一年

> 原文标题：ICYMI: Grafana Labs at PromCon
> 原文链接：https://grafana.com/blog/icymi-grafana-labs-at-promcon/
> 发布日期：2019-11-14

---

## 核心要点

- PromCon 2019 重回慕尼黑，Grafana Labs 在主会场讲了 **4 场**、还讲了 **6 场** lightning talk，合计 10 场。
- 主会场四场分别是：Cortex 与 Thanos 对比、Prometheus 与 Jaeger 结合、Prometheus TSDB 一周年进展、Prometheus histogram 的过去现在与未来。
- Grafana Labs 为全体参会者抵消了差旅和餐饮的碳排放，并且是 200% 抵消，不只是「碳中和」。
- Lightning talk 覆盖 LogQL、remote write 修复、Tanka、PromQL 聚合分片、PromQL 查询缓存等具体工程议题。
- 官方推荐的额外一场是 Matthias Loibl 的 `slo.libsonnet`，对应 Grafana Labs 内部正在迁移的 SLO 式告警。

## 导读

这是一篇大会 recap，回答的是「Grafana Labs 在 PromCon 2019 讲了什么、讲了多深」。它的信息密度比普通会议总结高：10 场演讲的题目本身就勾勒出 2019 年下半年的几个技术焦点——Cortex/Thanos 的长期存储之争、Prometheus TSDB 的性能与稳定性、histogram 的演进方向、以及 PromQL 在大规模下的分片与缓存。读完之后你既能挑出值得回看的视频，也能看清当时 Prometheus 生态的主要矛盾在哪里。

---

PromCon 今年又一次在慕尼黑举办，而且是历届最好的一届。我见到了许多老朋友，也和出色的 [Prometheus](https://grafana.com/oss/prometheus/?pg=icymi-grafana-labs-at-promcon&plcmt=in-text) 社区做了很多交流，非常开心。我要特别感谢组织者 Richi H，也感谢每一位到场者——你们是很棒的听众！

今年 [Grafana Labs 抵消了 PromCon 的碳排放](https://grafana.com/blog/2019/11/07/why-we-offset-200-of-carbon-emissions-for-all-promcon-attendees/?pg=icymi-grafana-labs-at-promcon&plcmt=in-text)——包括差旅和餐饮——不过这篇不是讲这个。Grafanista 们在主会场讲了 4 场，另外还有 6 场 lightning talk。下面给出简要总结，以及视频和 slides 的链接。

## Two Households, Both Alike in Dignity: Cortex and Thanos

我和 Thanos 的原始作者之一 Bartek Plotka 合作，为听众做了一场对比 Cortex 与 Thanos 的演讲。完整文字稿会在一周左右之后发布，这里先给出 slides 和直播回放链接：

[Slides](https://promcon.io/2019-munich/slides/two-households-both-alike-in-dignity-cortex-and-thanos.pdf)

## Prometheus and Jaeger: A Match Made in Heaven

我们在 Grafana Labs 是 [Jaeger 的重度用户](https://grafana.com/blog/2019/09/09/how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/?pg=icymi-grafana-labs-at-promcon&plcmt=in-text)，看到它在 [CNCF 毕业](https://www.cncf.io/announcement/2019/10/31/cloud-native-computing-foundation-announces-jaeger-graduation/) 非常兴奋。在这场演讲里，Goutham Veeramachaneni 讲了我们的一些经验和部署细节。

[Slides](https://docs.google.com/presentation/d/1oS2mmq_Klt0rSya_Fz8fv2Tn2LZZIm9I4cR9Mvs1NDQ/edit?usp=sharing)

## TSDB 1 Year In

过去一年里，Ganesh Vernekar 和社区在 Prometheus 的 TSDB 上做了大量出色的工作。在这场演讲中，他快速介绍了我们取得的诸多性能和稳定性改进。

[Slides](https://docs.google.com/presentation/d/1q7wpZEeOSPXIkkt4LIvQdSgZC5Q3psLsv6Wo36TRZ20/edit?usp=sharing)

## Prometheus Histograms: Past, Present and Future

Björn Rabenstein 讲了一场关于 Prometheus histogram 的精彩演讲——必看。我个人尤其期待将来那场「Prometheus histogram 秘史」。

[Slides](https://promcon.io/2019-munich/slides/prometheus-histograms-past-present-and-future.pdf)

## Lightning Talks

Lightning talk 是我最喜欢 PromCon 的部分之一。它让我们能听到比常规议程多得多的讲者，再加上大会是单轨制的，整体就有一种随性、聊天的氛围。

今年 Grafanista 们讲了 6 场 lightning talk：

- Cyril Tovena：LogQL in 5 Minutes [视频](https://youtu.be/4vZ1PqZ_Foc?t=25044)、[slides](https://docs.google.com/presentation/d/1oCg_wlhQejGa7mIljr9Ws_HzdTZMi9D58ThBVExz1tc/edit?usp=sharing)
- Callum Styan：「修复」Remote Write [视频](https://youtu.be/4vZ1PqZ_Foc?t=26058)
- Tom Braack：Tanka：灵活、可复用、简洁的 Kubernetes 配置 [视频](https://youtu.be/4vZ1PqZ_Foc?t=26297)
- Manuel Craciun：Prometheus 与 Grafana 背后的数字 [视频](https://youtu.be/bbIE9VyVgaY?t=24562)、[slides](https://docs.google.com/presentation/d/1H4Moc-sMOm1De_n2RM_zYKDoJXVXMqCB5c8UbxWEobY/edit)
- Tom Wilkie：PromQL Aggregation Sharding [视频](https://youtu.be/bbIE9VyVgaY?t=26265)、[slides](https://docs.google.com/presentation/d/1IiJfL5rueRkK8G3jGvL_748Ghim09Kgr-qRxf6ej91Q/edit#slide=id.p)
- Björn Rabenstein：Cacheability of PromQL queries [视频](https://youtu.be/bbIE9VyVgaY?t=28228)

## Don't Miss

***slo.libsonnet by Matthias Loibl*** [视频](https://youtu.be/4vZ1PqZ_Foc?t=24009)

我们最近在 Grafana Labs 转向了 SLO 式的告警，非常喜欢这种方法，也要特别感谢 Matthias 让这种风格更容易上手、更容易维护。非常酷！

**喜欢这些演讲？** **[来圣地亚哥的 KubeCon](https://grafana.com/blog/2019/10/22/kubecon--cloudnativecon-north-america-preview-come-see-grafana-labs-in-san-diego/?pg=icymi-grafana-labs-at-promcon&plcmt=in-text)** **听更多来自 Grafana Labs 的内容。**

---

## 总结

- 10 场演讲里技术含量最高的两场是「Cortex vs Thanos」和「TSDB 1 Year In」，前者是架构选型，后者是 Prometheus 自身存储层的性能与稳定性复盘。
- PromQL 相关的三场（聚合分片、查询缓存、LogQL）指向同一个现实：查询侧才是大规模部署的瓶颈，写入侧反而更容易靠水平扩展解决。
- Lightning talk 值得优先看的是 Tom Wilkie 的 PromQL Aggregation Sharding——它讲的是怎么把一次聚合拆到多台机器上算，直接影响查询延迟和资源成本。
- 文章里的 slides 和视频链接大多指向 Google Docs 与 YouTube，跨越多年后仍可访问，但 Google Slides 链接可能要求登录。

> 💡 **译注**：文中把 SLO 式告警称作一次「迁移」（"Having recently moved to SLO-style alerting"），而不是新增一种告警。原因是传统阈值告警回答的是「某个指标是否越线」，而 SLO 告警回答的是「错误预算是否烧得太快」，后者的告警数量和噪声通常低一个数量级，代价是你必须先定义 SLI 和错误预算。`slo.libsonnet` 之所以被专门点名，是因为它把这一套 SLO/错误预算规则用 Jsonnet 模板化了，避免每个服务手写一遍。
