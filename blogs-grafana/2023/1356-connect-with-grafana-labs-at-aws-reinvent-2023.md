# 在 AWS re:Invent 2023 与 Grafana Labs 交流互动！

> 原文标题：Connect with Grafana Labs at AWS re:Invent 2023!
> 原文链接：https://grafana.com/blog/connect-with-grafana-labs-at-aws-reinvent-2023/
> 发布日期：2023-11-28

---


## 核心要点

- 本周，来自全球的云实践者与专家正涌向拉斯维加斯参加 AWS re:Invent 2023
- 这场盛大的云计算大会于 11 月 27 日至 12 月 1 日举行，五天里包含技术演讲、动手实验、训练营、主题演讲等丰富内容
- 这套集成的价值在于把分散在各 AWS 控制台中的指标、日志与账单信息收到同一处，用统一的 Grafana dashboard 与告警规则来管
- 作为该活动的自豪赞助商，Grafana Labs 也会参与其中
- 你也可以提前预约一对一会议

## 导读

本周，来自全球的云实践者与专家正涌向拉斯维加斯参加 [AWS re:Invent 2023](https://reinvent.awsevents.com/?trk=direct)。（全文分 1 个小节展开。）

---

这场盛大的云计算大会于 11 月 27 日至 12 月 1 日举行，五天里包含技术演讲、动手实验、训练营、主题演讲等丰富内容。作为该活动的自豪赞助商，Grafana Labs 也会参与其中。

请到 AWS re:Invent Venetian 展览厅的 **#1088 展位**，观看现场演示、领点周边，并与我们的专家聊聊如何用 AWS 与 Grafana LGTM（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）栈来推进你的可观测性策略。Grafana Labs CEO/联合创始人 Raj Dutt、CTO Tom Wilkie、企业发展副总裁 Ash Mazhari、合作伙伴与渠道副总裁 Gardner Johnson 以及其他 Grafana 同事将在本周不同时段到场。

你也可以提前预约一对一会议：

[预约会议](https://go2.grafana.com/2023reInvent-meetingrequest.html)

## 进一步了解 Grafana Cloud 与 AWS

在今年的 re:Invent，我们尤其兴奋地演示如何[用 Grafana Cloud 连接 60 多个 AWS 服务](https://grafana.com/blog/2023/08/29/centralize-aws-observability-with-grafana-cloud/?pg=connect-with-grafana-labs-at-aws-reinvent-2023&plcmt=in-text) —— 包括 EC2、Lambda、EBS、RDS、S3、ECS、ELB 与 Billing —— 从而对最关键的可观测性数据获得集中化视图。我们希望你来一起进一步了解这项能力，以及其他令人兴奋的、[面向 AWS 监控的 Grafana Cloud 特性](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)。

拉斯维加斯见！

下图示意 Grafana Cloud 与 AWS 各服务的对接结构：

```
  ┌──────────────────────────────────────────────────────────┐
  │  AWS 账户                                                 │
  │  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐  │
  │  │  EC2   │ │ Lambda │ │  RDS   │ │  S3    │ │  ECS   │  │
  │  └───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘  │
  │      └──────────┴──────────┴──────────┴──────────┘       │
  │                          │ CloudWatch / 指标 / 日志        │
  │  ┌────────┐ ┌────────┐   ▼                              │
  │  │  ELB   │ │Billing │ ──────┐                          │
  │  └────────┘ └────────┘       │                          │
  └─────────────────────────────┼──────────────────────────┘
                                │ 集成（60+ AWS 服务）
                                ▼
                  ┌──────────────────────────┐
                  │     Grafana Cloud        │
                  │  Mimir · Loki · Tempo    │
                  │  + 集中化 dashboard 与告警 │
                  └──────────────────────────┘
```

这套集成的价值在于把分散在各 AWS 控制台中的指标、日志与账单信息收到同一处，用统一的 Grafana dashboard 与告警规则来管。

> 💡 **译注**：Grafana Cloud 对 AWS 的集成通常有两种路径：一是通过 CloudWatch 数据源直接查询（数据仍留在 AWS，Grafana 只做读取），二是通过 agent/collector 把数据摄入 Grafana Cloud 存储。前者几乎零摄入成本但受 CloudWatch API 限流与查询成本影响，后者查询更快、可跨源关联但按摄入量计费。选择时需按数据量与查询频率权衡。

*想了解更多与 Grafana Labs 互动的方式？访问我们的[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)，查看即将举行的线下与线上活动。*

---

## 总结

**关键结论**

- 本周，来自全球的云实践者与专家正涌向拉斯维加斯参加 AWS re:Invent 2023
- 这场盛大的云计算大会于 11 月 27 日至 12 月 1 日举行，五天里包含技术演讲、动手实验、训练营、主题演讲等丰富内容
- 这套集成的价值在于把分散在各 AWS 控制台中的指标、日志与账单信息收到同一处，用统一的 Grafana dashboard 与告警规则来管

**行文脉络**

- 进一步了解 Grafana Cloud 与 AWS

*（本段由正文结构与核心要点自动整理。）*
