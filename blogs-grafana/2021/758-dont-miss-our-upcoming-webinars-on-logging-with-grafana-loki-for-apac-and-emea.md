# 别错过我们即将举办的 Grafana Loki 日志系列网络研讨会（APAC 与 EMEA 场）

> 原文标题：Don’t miss our upcoming webinars on logging with Grafana Loki for APAC and EMEA
> 原文链接：https://grafana.com/blog/dont-miss-our-upcoming-webinars-on-logging-with-grafana-loki-for-apac-and-emea/
> 发布日期：2021-10-05

---

## 核心要点

- 两场 Loki 直播研讨会分别按 EMEA 与 APAC 时区排期，方便全球社区参与直播与 Q&A。
- EMEA 场「Getting started with Loki」：2021 年 10 月 21 日 10:00 CET / 08:00 UTC。
- APAC 场「Managing privacy in log data with Grafana Loki」：2021 年 10 月 20 日 13:00 AET / 03:00 UTC。
- 入门场涵盖查询期提取标签的新查询语言能力、从日志生成指标，以及 Prometheus 风格的日志告警规则。
- 隐私场聚焦 GDPR、CCPA 这类法规：日志聚合平台被视作数据存储，必须纳入合规就绪评估。

## 导读

这是一篇会前排期通告，但两场的选题差别本身就是信息：一场讲能力（查询期抽标签、日志转指标、日志告警），一场讲合规（日志平台按数据存储来管）。合起来正好覆盖了「Loki 能做什么」与「用 Loki 要背什么责任」这两面。读完你能决定报哪一场，也能先把两个主题的关键词记住，方便对照后续文档。

---

想进一步了解 [Grafana Loki](https://grafana.com/oss/loki/?pg=dont-miss-our-upcoming-webinars-on-logging-with-grafana-loki-for-apac-and-emea&plcmt=in-text) —— 我们受 [Prometheus](https://grafana.com/oss/prometheus/?pg=dont-miss-our-upcoming-webinars-on-logging-with-grafana-loki-for-apac-and-emea&plcmt=in-text) 启发而做的开源日志聚合方案 —— 吗？请务必报名参加我们即将举办的两场直播研讨会，它们被安排在 EMEA 与 APAC 友好的时段。我们知道社区成员遍布全球，也很高兴能在不同时间举办这些研讨会，让更多人参与直播与问答环节。

## [Loki 入门（EMEA）](https://grafana.com/go/webinar/loki-getting-started-emea/?pg=blog&plcmt=in-text)

**10 月 21 日（周四），10:00 CET / 08:00 UTC**

在这场研讨会中，你会听到 Loki 的关键优势，并观看一组新的查询语言特性的现场演示 —— 这些特性让你能在查询时提取更多标签，从而实现只受你想象力限制的查询可能。你还会学到如何从日志生成指标，以及如何用强大的 Prometheus 风格告警规则对日志做告警。

[在此报名参加该场研讨会](https://grafana.com/go/webinar/loki-getting-started-emea/?pg=blog&plcmt=in-text)。

## [用 Grafana Loki 管理日志数据隐私（APAC）](https://grafana.com/go/webinar/apac-managing-log-privacy-with-loki/?pg=blog&plcmt=in-text)

**10 月 20 日（周三）13:00 AET，03:00 UTC**

数据隐私相关的法律既复杂又在快速变化。组织往往难以弄清自己的责任、落地正确的隐私策略，也难以界定哪些数据必须纳入其中。GDPR、CCPA 等法规把日志聚合平台视为数据存储（data store），因此它们必须被纳入合规就绪评估。在这场研讨会中，我们将会看到 Grafana Loki 如何帮助组织满足这些要求。

[在此报名参加该场研讨会](https://grafana.com/go/webinar/apac-managing-log-privacy-with-loki/?pg=blog&plcmt=in-text)。

> 💡 **译注**：这里的分野值得留意。Loki 的设计取向是「只索引标签、不索引全文」，日志内容本身按块压缩存放在对象存储里 —— 从数据治理角度看，这意味着整条原始日志会被长期保留，因此它确实是一个 data store，而不是一个「查完即弃的临时视图」。GDPR 的「被遗忘权」、CCPA 的「删除请求」都会直接落到「你能不能按用户维度定位并删除一批日志」这个问题上，而 Loki 的标签体系恰好是定位这些日志的主要抓手。所以「能从日志生成指标」和「能按需删除日志」看似是两件事，实际共用同一套 label 设计。

---

## 总结

- **两场互补，不是重复**：EMEA 场是能力入门（查询、指标、告警），APAC 场是合规视角（隐私法规对日志平台的要求）。
- **查询期提取标签是关键新能力**：它把「该打哪些标签」这个事前决策的一部分挪到了查询时，降低了前期标签设计失误的代价。
- **日志生成指标是桥**：把 Loki 接入 Prometheus 风格的告警链路，意味着日志可以复用已有的指标告警体系。
- **合规是日志平台的固有属性**：一旦日志被长期存储，它就是 data store，GDPR / CCPA 的评估清单上必须有它。
- **时区排期本身是产品决策**：把同一主题安排在不同时段，是为了让直播与 Q&A 真正覆盖全球社区。
- 一句话：看能力选 EMEA 场，看责任选 APAC 场，两者其实是同一个系统设计问题的两面。
