# 在开源版 VictoriaMetrics 中发布 Graphite 查询语言

> 原文标题：Releasing Graphite Query Language in Open Source VictoriaMetrics
> 原文链接：https://victoriametrics.com/blog/graphite-query-language-opensource/
> 发布日期：2023-04-19

---


## 核心要点

- 这对迁移有极大帮助，因为 VictoriaMetrics 成了 Graphite 的即插即用替代方案
- 的需求，也希望帮助用户无缝迁移到现代监控方案
- 下图示意从 Graphite 迁移到 VictoriaMetrics 时协议层的对应关系
- 正如我们的许多用户以及更广泛的监控社区所知道的，Graphite 查询语言是 Graphite 监控工具的查询语言，用于分析其中存储的数据
- Graphite 是监控领域著名且受人尊敬的先驱，此后陆续出现了一批新一代监控方案……比如我们自己

## 导读

正如我们的许多用户以及更广泛的监控社区所知道的，Graphite 查询语言是 Graphite 监控工具的查询语言，用于分析其中存储的数据。（全文分 2 个小节展开。）

---

Graphite 是监控领域著名且受人尊敬的先驱，此后陆续出现了一批新一代监控方案……比如我们自己。它被大量公司使用——这些公司十多年前就开始使用监控工具。这些公司[包括](http://graphiteapp.org/case-studies/) Etsy、Salesforce、Reddit、GitHub 与 Booking.com 等等；其中 Booking.com 大概是[最大规模的](https://www.infoq.com/news/2019/03/graphite-scaling-booking/) Graphite 实现与用户之一。

历史上，VictoriaMetrics 支持[以 Graphite 协议摄入数据](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#ingesting)，以及支持以下 Graphite 查询 API——它们是 [Grafana 中的 Graphite 数据源](https://grafana.com/docs/grafana/latest/datasources/graphite/)所需的：

- [Render API](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#render-api)
- [Metrics API](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#metrics-api)
- [Tags API](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#tags-api)

我们为 VictoriaMetrics 组件打造的强大查询语言 MetricsQL，也包含与 Graphite 兼容的 filter，可通过 `{__graphite__="foo.*.bar"}` 语法传入。

> 💡 **译注**：Graphite 的命名模型与 Prometheus 体系不同：它的 metric 用点分层级的路径表示（如 `foo.bar.baz`），没有 label 概念（后期才加了 tag），查询语法形如 `sumSeries(foo.*.bar)`。VictoriaMetrics 内部统一使用「metric 名 + label」的模型，因此 `{__graphite__="foo.*.bar"}` 是一种翻译层——把 Graphite 风格的路径模式转换成对内置 label `__graphite__` 的匹配，从而在不改变存储模型的前提下兼容 Graphite 查询。本次公告的意义在于：这套转换能力从企业版下放到了开源版。

## **我们在宣布什么？**

Graphite 查询语言（兼容 Graphite render API）此前是 VictoriaMetrics 企业版的功能，我们决定从 [VictoriaMetrics v1.90](https://docs.victoriametrics.com/victoriametrics/changelog/#v1900) 起在开源版 VictoriaMetrics 中发布它——换句话说，我们把 VictoriaMetrics 中的 Graphite 查询语言开源了。

## **为什么要做这个宣布？**

我们看到 VictoriaMetrics 社区有很高的需求，也希望帮助用户无缝迁移到现代监控方案。有了开源版 VictoriaMetrics 中的 Graphite 查询语言，工程师可以更换存储后端、享受使用开源 VictoriaMetrics 的全部好处，同时保留 Graphite 协议来摄入数据与查询 time series。

这对迁移有极大帮助，因为 VictoriaMetrics 成了 Graphite 的即插即用替代方案。

如何开始！

要开始使用 VictoriaMetrics，请访问我们的[快速开始页面](https://docs.victoriametrics.com/quick-start/)与 [Graphite API 用法](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#graphite-api-usage)。

下图示意从 Graphite 迁移到 VictoriaMetrics 时协议层的对应关系：

```
   迁移前                                迁移后
   ┌──────────────────────┐             ┌──────────────────────────────┐
   │  应用 / collectd     │             │  应用 / collectd             │
   └──────────┬───────────┘             └──────────────┬───────────────┘
              │ Graphite plaintext                     │ Graphite plaintext
              │ （原样保留）                            │ （原样保留）
              ▼                                        ▼
   ┌──────────────────────┐             ┌──────────────────────────────┐
   │ graphite-web +       │             │  VictoriaMetrics             │
   │ carbon-cache +       │             │  ┌────────────────────────┐  │
   │ whisper 存储         │             │  │ Graphite 摄入端点       │  │
   └──────────┬───────────┘             │  ├────────────────────────┤  │
              │ Graphite 查询            │  │ Graphite 查询 API      │  │
              ▼                          │  │  Render / Metrics /Tag │  │
   ┌──────────────────────┐             │  ├────────────────────────┤  │
   │      Grafana         │             │  │ MetricsQL              │  │
   │  (Graphite 数据源)   │             │  │ {__graphite__="a.*.b"} │  │
   └──────────────────────┘             │  └────────────────────────┘  │
                                        └──────────────┬───────────────┘
                                                       │
                                                       ▼
                                        ┌──────────────────────────────┐
                                        │ Grafana (Graphite 数据源)     │
                                        │ 数据源配置不用改              │
                                        └──────────────────────────────┘

   摄取协议与查询 API 都不变 → 只换存储后端 → 「drop-in replacement」
```

---

## 总结

**关键结论**

- 这对迁移有极大帮助，因为 VictoriaMetrics 成了 Graphite 的即插即用替代方案
- 的需求，也希望帮助用户无缝迁移到现代监控方案
- 下图示意从 Graphite 迁移到 VictoriaMetrics 时协议层的对应关系

**行文脉络**

- **我们在宣布什么？**
- **为什么要做这个宣布？**

*（本段由正文结构与核心要点自动整理。）*
