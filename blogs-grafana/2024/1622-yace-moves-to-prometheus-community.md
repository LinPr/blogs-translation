# CloudWatch 指标导出器 YACE 成为 Prometheus 社区项目

> 原文标题：CloudWatch metrics exporter YACE is now a Prometheus community project
> 原文链接：https://grafana.com/blog/yace-moves-to-prometheus-community/
> 发布日期：2024-11-20

---


## 核心要点

- 自 2021 年我们开始扩展 AWS 监控能力以来，Grafana Labs 的工程师贡献了数百个 PR，并为 YACE 实现了重大功能与改进
- 这包括更好地把 CloudWatch 指标与 AWS 资源匹配、支持 AWS SDK v2，以及性能与文档方面的改进
- Yace 由 Thomas Peitz 于 2018 年发起，此后他一直主导这个 CloudWatch 指标导出器的大幅演进
- Grafana Labs 的工程师将以无缝的方式继续贡献；随着时间推移，我们会提供文档甚至工具，帮助从 cloudwatch\_exporter 迁移到 YACE
- 开源项目 Yet Another CloudWatch Exporter（YACE）现在已成为 prometheus-community 项目！

## 导读

我们很高兴分享：开源项目 [Yet Another CloudWatch Exporter](https://github.com/prometheus-community/yet-another-cloudwatch-exporter)（YACE）现在已成为 [prometheus-community](https://github.com/prometheus-community) 项目！这一步是 YACE 发展历程中的一个激动人心的里程碑，也印证了该项目对 Prometheus 生态的贡献。（全文分 2 个小节展开。）

---

Yace 由 [Thomas Peitz](https://github.com/thomaspeitz) 于 2018 年发起，此后他一直主导这个 CloudWatch 指标导出器的大幅演进。加入 prometheus-community 将给 YACE 带来更高的可见度，并有助于确保其长期可持续性。该项目还将受益于更广泛的社区监督与贡献，并与 Prometheus 的最佳实践和标准更一致。

## Grafana Labs 对 YACE 的持续支持

近年来，Grafana Labs 一直是 YACE 的重度用户和贡献者，我们很高兴能为项目的持续成长出力。

自 2021 年我们开始扩展 AWS 监控能力以来，Grafana Labs 的工程师贡献了数百个 PR，并为 YACE 实现了重大功能与改进。这包括更好地把 CloudWatch 指标与 AWS 资源匹配、支持 AWS SDK v2，以及性能与文档方面的改进。

今天，YACE 是我们 [AWS Observability 应用](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)的核心，因为它具备一项独特能力：为某个 AWS 服务发现其所有资源，并把这些资源关联到对应的 CloudWatch 指标。

不止于此，作为我们「big tent」理念的一部分，我们[提供多种方式](https://grafana.com/blog/2024/05/22/how-to-visualize-amazon-cloudwatch-metrics-in-grafana/?pg=yace-moves-to-prometheus-community&plcmt=in-text)把你的 CloudWatch 指标送进 Grafana Cloud。其中大多数方式都建立在运行 YACE 之上：要么作为独立 exporter，要么作为 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 的一部分，要么托管在 Grafana Cloud 内。

Grafana Labs 的工程师将以无缝的方式继续贡献；随着时间推移，我们会提供文档甚至工具，帮助从 [cloudwatch\_exporter](https://github.com/prometheus/cloudwatch_exporter) 迁移到 YACE。

## 由衷的感谢

最后，我要向 Thomas 致以极大感谢——感谢他创造了 YACE，并给其他人继续演进这个项目的机会。去读读他的故事吧，在这篇 [Prometheus 博客文章](https://prometheus.io/blog/2024/11/19/yace-joining-prometheus-community/)里可以了解更多。

在 Grafana Labs，[开源在我们的 DNA 里](https://grafana.com/oss/?pg=blog&plcmt=body-txt)。我们真心期待 YACE 在其 prometheus-community 新家迎来的下一个重大里程碑，成为 AWS 可观测性格局中更加不可或缺的工具。为 YACE 光明的未来干杯！

下图示意 YACE 在 CloudWatch 指标采集链路中的位置：

```
         AWS
  ┌──────────────────────────────┐
  │  CloudWatch API              │
  │   metrics / dimensions       │
  └──────────────┬───────────────┘
                 │ ListMetrics / GetMetricData
                 ▼
  ┌──────────────────────────────┐
  │  YACE                        │
  │   ① 发现某服务的全部资源      │
  │   ② 资源 ── 关联 ──▶ 指标     │
  │   ③ 按配置做维度过滤/聚合     │
  └──────────────┬───────────────┘
                 │ /metrics（Prometheus 格式）
     ┌───────────┼────────────┐
     ▼           ▼            ▼
  独立运行   Alloy 内运行   Grafana Cloud 托管
     └───────────┴────────────┘
                 │
                 ▼
        Prometheus / Mimir ──▶ Grafana 仪表盘
```

> 💡 **译注**：YACE 与更早的 `cloudwatch_exporter` 的核心差别，就在文中所说的「发现某 AWS 服务的所有资源，并把它们关联到各自的 CloudWatch 指标」。`cloudwatch_exporter` 采用「你显式列出要抓的指标和维度」的模式，资源一多，配置就爆炸；YACE 则先调 AWS API 枚举资源，再用打上的 tag 做过滤，这也正是它能撑起 AWS Observability 应用那种「开箱即用」体验的原因。加入 prometheus-community 的实际意义在于治理：exporter 的指标命名和 label 约定从此要遵循 Prometheus 的社区规范，对下游使用者是好事。

---

## 总结

**关键结论**

- 自 2021 年我们开始扩展 AWS 监控能力以来，Grafana Labs 的工程师贡献了数百个 PR，并为 YACE 实现了重大功能与改进
- 这包括更好地把 CloudWatch 指标与 AWS 资源匹配、支持 AWS SDK v2，以及性能与文档方面的改进
- Yace 由 Thomas Peitz 于 2018 年发起，此后他一直主导这个 CloudWatch 指标导出器的大幅演进

**行文脉络**

- Grafana Labs 对 YACE 的持续支持
- 由衷的感谢

*（本段由正文结构与核心要点自动整理。）*
