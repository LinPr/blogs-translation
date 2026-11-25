# 在 Google Cloud Next 2025 与 Grafana Labs 交流

> 原文标题：Connect with Grafana Labs at Google Cloud Next 2025
> 原文链接：https://grafana.com/blog/connect-with-grafana-labs-at-google-cloud-next-2025/
> 发布日期：2025-04-05

---


## 核心要点

- 到 2994 展位找我们，了解开源可观测性的最新特性、与我们产品背后的技术专家交流，当然，还能拿到一些 Grafana Labs 周边
- 所以今天就安排一场会议，或者下周到 2994 展位来找我们，就该方案或我们其它任何开源项目与 Grafana Cloud 产品提出反馈与特性需求
- 你也可以探索新的用例，并获得针对能帮助贵组织的新特性的个性化建议
- - 你也可以申请会议，与我们的可观测性专家安排一对一交流

## 导读

Google Cloud Next 重回拉斯维加斯，Grafana Labs 也一样！（全文分 1 个小节展开。）

---

Google Cloud Next 重回拉斯维加斯，Grafana Labs 也一样！

来 [Google Cloud Next 2025](https://cloud.withgoogle.com/next/25) 找我们吧——活动将于 4 月 9 日至 11 日在拉斯维加斯的 Mandalay Bay Convention Center 举行。到 **#2994 展位**找我们，了解开源可观测性的最新特性、与我们产品背后的技术专家交流，当然，还能拿到一些 Grafana Labs 周边。你也可以申请会议，与我们的可观测性专家安排一对一交流。

[申请会议](https://go2.grafana.com/GoogleCloudNext-meetingrequest.html?pg=blog&plcmt=body-tx)

这场年度大会汇聚了来自世界各地的技术专家与从业者，[我们也会到场](https://grafana.com/events/google-cloud-next/?pg=connect-with-grafana-labs-at-google-cloud-next-2025&plcmt=in-text)，一起讨论日志、指标、Trace、profile、事故响应、应用可观测性、性能测试——以及如何把所有这些数据集中到 Grafana Cloud，从而省钱并获得更有意义的洞察与可视化。

## 进一步了解 Grafana Cloud 与 Google Cloud

大会也会给你机会深入了解 Grafana Cloud 中的 [Google Cloud Observability](https://grafana.com/solutions/cloud-monitoring-google-cloud/?pg=blog&plcmt=body-txt)——这是我们提供的统一、可扩展方案，旨在简化监控、增强可见性并优化成本。它也是我们 Cloud Provider Observability 套件的一部分，让你用一个 UI 就能监控 AWS、Microsoft Azure 与 Google Cloud 环境。

所以今天就[安排一场会议](https://go2.grafana.com/GoogleCloudNext-meetingrequest.html?pg=blog&plcmt=body-tx)，或者下周到 #2994 展位来找我们，就该方案或我们其它任何开源项目与 Grafana Cloud 产品提出反馈与特性需求。你也可以探索新的用例，并获得针对能帮助贵组织的新特性的个性化建议。我们期待在那里见到你！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意 Cloud Provider Observability 套件的定位：

```
                    Grafana Cloud（统一 UI / 统一查询 / 统一告警）
   ┌──────────────────────────────────────────────────────────────┐
   │  Cloud Provider Observability 套件                           │
   │  ┌────────────────┬────────────────┬──────────────────────┐  │
   │  │ AWS            │ Microsoft Azure│ Google Cloud         │  │
   │  │ Observability  │ Observability  │ Observability        │  │
   │  └────────────────┴────────────────┴──────────────────────┘  │
   │         ▲                ▲                    ▲              │
   └─────────┼────────────────┼────────────────────┼──────────────┘
             │                │                    │
        CloudWatch      Azure Monitor      Cloud Monitoring API
        + X-Ray         + App Insights     + Cloud Logging
             │                │                    │
             ▼                ▼                    ▼
        AWS 资源         Azure 资源          GCP 资源（含 Next 现场演示的
                                              Compute Engine / Cloud Run / SQL）
```

> 💡 **译注**：这个套件的价值不在"能采集"，而在"采集后的统一"。各云厂商的监控体系各有自己的指标命名、维度模型与查询语言（CloudWatch 的 namespace/metric vs. Azure Monitor 的 resource provider/namespace vs. GCP 的 metric type），Grafana Cloud 的做法是把它们统一映射为 Prometheus 风格的标签集与指标名，从而能在一张 dashboard 上跨云对比，并复用同一套 PromQL 告警规则。

---

## 总结

**关键结论**

- 到 2994 展位找我们，了解开源可观测性的最新特性、与我们产品背后的技术专家交流，当然，还能拿到一些 Grafana Labs 周边
- 所以今天就安排一场会议，或者下周到 2994 展位来找我们，就该方案或我们其它任何开源项目与 Grafana Cloud 产品提出反馈与特性需求
- 你也可以探索新的用例，并获得针对能帮助贵组织的新特性的个性化建议

**行文脉络**

- 进一步了解 Grafana Cloud 与 Google Cloud

*（本段由正文结构与核心要点自动整理。）*
