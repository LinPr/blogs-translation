# 又快又省钱的事故响应：为什么这三家公司选择了 Grafana Cloud

> 原文标题：Incident response that's fast and cost-effective: Why these 3 companies chose Grafana Cloud
> 原文链接：https://grafana.com/blog/incident-response-thats-fast-and-cost-effective-why-these-3-companies-chose-grafana-cloud/
> 发布日期：2024-01-13

---


## 核心要点

- Prezi 有 133 个服务向 PagerDuty 上报，94 个个人、27 个不同团队在使用它，每个团队都有自己的升级策略
- Grafana 里的数据源数量也从 1 个增加到 22 个
- 实施 Grafana IRM 六个月后，整个 40 人的工程团队都在活跃使用 Grafana Cloud
- %3Aquality(90)%2F&w=3840&q=75)
- 「它减少了压力水平可能很高的时候的混乱，并给了每个人一个清晰、共同的流程，在推进解决的同时收集信息

## 导读

事故发生时，每一秒都很重要。值班人员需要快速把全部相关信息摆在眼前，并以易于消化的方式呈现，这样才能更成功地排查问题并与相关干系人沟通。（全文分 3 个小节展开。）

---

Grafana Cloud 的[事故响应与管理（IRM）套件](https://grafana.com/irm/?pg=incident-response-thats-fast-and-cost-effective-why-these-3-companies-chose-grafana-cloud&plcmt=in-text)正是帮团队做到这一点：它把 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt)、[Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt)、[Grafana Incident](https://grafana.com/products/incident/?pg=blog&plcmt=body-txt) 和 [Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt) 打成一个技术栈，用来发现问题、把告警升级给正确的团队、自动化关键任务，并得出可行动的洞察。而且，这一切都用你的开发者与工程师已经熟悉并喜爱的 Grafana dashboard 来呈现。

「Grafana IRM 把流程讲得很清楚，去哪里、做什么都非常明确，」Clearco 的高级基础设施工程师 Paul Shahid 说。「它减少了压力水平可能很高的时候的混乱，并给了每个人一个清晰、共同的流程，在推进解决的同时收集信息。」

下面，来自三家公司的可观测性专家分享他们如何用 Grafana IRM 改善事故响应、如何节省时间与金钱 —— 更不用说工程师们因此保住的理智。

## 1. 事故期间清晰的沟通与行动计划

事故不可避免，但全球最大的电商投资机构 Clearco 的工程师们却是以最糟糕的方式发现事故的 —— 从客户那里。意识到需要更新告警策略后，他们选择了 Grafana Cloud，因为他们已经在用 Grafana 做 dashboard，而且希望 Grafana Cloud 成为他们唯一的事实来源。

实施 Grafana IRM 六个月后，整个 40 人的工程团队都在活跃使用 Grafana Cloud。他们还建立了自动化来加速响应、降低了告警疲劳，并利用了 Grafana 把必要信息汇聚在一处的能力。

「在我们拥有 Grafana Cloud、使用 Grafana Incident 之前，当有人发现确实存在问题时会怎样并不清楚，」Shahid 说。「现在通常是这样：故障或事故开始发生，马上有人去创建 Grafana Incident 页面。它会创建 Slack 频道、Google Meet，并自动生成 postmortem。」

%3Aquality(90)%2F&w=3840&q=75)

进一步了解 [Clearco 为什么转向 Grafana IRM](https://grafana.com/blog/2023/02/16/why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident/?pg=incident-response-thats-fast-and-cost-effective-why-these-3-companies-chose-grafana-cloud&plcmt=in-text)，其中包括一个可以基于 Kubernetes labels 路由告警的「杀手级特性」。

## 2. 轻松迁移到 Grafana IRM

视频与视觉通信软件公司 Prezi 起初使用 Grafana Cloud 做[日志管理](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)，但公司的 SRE 团队很快意识到还有另一个有价值的场景 —— 事故响应与管理。更具体地说，他们得以替换原有的升级工具 PagerDuty，因为 Grafana IRM 提供了类似功能，同时据 Prezi 高级 SRE Alexander Koehler 说，每年还省下「数万美元」。

%3Aquality(90)%2F&w=3840&q=75)

Prezi 有 133 个服务向 PagerDuty 上报，94 个个人、27 个不同团队在使用它，每个团队都有自己的升级策略。尽管这么复杂，迁移到 Grafana IRM 的过程仍然顺利，Grafana Labs 的工程师也参与其中以确保无缝迁移。

除了更低的成本与功能对等，Prezi 的 SRE 现在使用 Grafana Alerting、Grafana OnCall 与 Grafana Incident，并发现于 Grafana Cloud 中处理事故更容易。

「我们还看到，借助 Grafana UI 中的集成，工作流是无缝的，处理问题时不需要多次切换上下文，」Koehler 说。

进一步了解 [Prezi 为省钱转向 Grafana IRM](https://grafana.com/blog/2023/09/15/inside-prezis-cost-saving-switch-to-grafana-alerting-grafana-oncall-and-grafana-incident-from-pagerduty/?pg=blog&plcmt=body-txt)，其中包括一些关于如何应对迁移到 Grafana Cloud 的提示。

## 3. 关联信号以加快 MTTR

客户支持自动化服务商 Ultimate 在选择迁到 Grafana Cloud 以整合可观测性策略时，已经在用 Grafana OSS。他们想要一套 IRM 套件来在 dashboard 间穿行、并排查看 metrics 与 logs，结果他们省了钱，也改善了值班团队的工作流与沟通。

「Grafana Cloud 吸引力的一部分在于，我们可以把所有这些东西放在一套套件里，这样开发者会很容易上手，」Ultimate 平台工程经理 Shashi Ravula 说。结果是，「我注意到当我值班收到告警时，我对问题出在我们这边还是我们集成的第三方服务商那里更有把握了，因为现在我们有了 logs、有了 metrics，而且大家开始构建很多 dashboard，」Ultimate 高级软件工程师 Alexander Rösel 补充道。

从原有环境迁到 Grafana Cloud 后，他们的活跃用户数（从 15 到 50）、dashboard 数量（从 20 到 70）以及日志量（从 7.8 GB 到 28 GB）都增长了。Grafana 里的数据源数量也从 1 个增加到 22 个。

%3Aquality(90)%2F&w=3840&q=75)

「我们想看看在容量规划、性能瓶颈、故障排查与根因分析方面哪里可以更高效，这些甚至会影响到我们的 MTTR 以及其他 DevOps 数字，」Ravula 说。

而这之所以可能，是因为 Ultimate 现在有了一套用 Grafana IRM 处理事故的一致方式。值班团队不再四处奔波向所有人同步流程。相反，他们自动化了申报事故、分配任务与沟通事故的流程，这极大提升了他们及时响应事故的能力。

进一步了解 [Ultimate 如何利用 Grafana IRM](https://grafana.com/blog/2023/06/30/how-ultimate-improved-workflow-adoption-and-more-with-grafana-irm/?pg=blog&plcmt=body-txt)，包括 Grafana Cloud 如何成为其工程师更大文化转变的一部分。

下图把 Grafana IRM 的四件套在事故生命周期中的分工画出来：

```
  检测                通知                协同              复盘
  ┌──────────┐      ┌──────────┐      ┌──────────┐     ┌──────────┐
  │ Grafana  │      │ Grafana  │      │ Grafana  │     │ Grafana  │
  │ Alerting │─────▶│  OnCall  │─────▶│ Incident │────▶│ Incident │
  │          │      │          │      │          │     │postmortem│
  └──────────┘      └──────────┘      └──────────┘     └──────────┘
       │                  │                 │                │
  多数据源规则      值班表/升级策略     Slack 频道      自动生成
  统一告警入口      按团队路由          Google Meet     时间线归档
       │                                                  
       └──────────────┬───────────────────────────────────┘
                      │
              ┌───────▼────────┐
              │   Grafana SLO   │  用 SLO 反推「哪些事故真的
              │                 │  影响了用户」并排序优先级
              └────────────────┘
```

四件套的价值不在于单点功能，而在于共享同一份 dashboard 与数据源上下文 —— 值班的人不需要在四个工具之间来回跳。

> 💡 **译注**：MTTR（Mean Time To Recovery / Repair）是事故响应的核心指标之一，指从事故发生到服务恢复的平均耗时。要注意它衡量的是「恢复」而非「修复」—— 先止损再修根因是标准做法，所以 MTTR 低并不等于问题被彻底解决。另外 IRM 套件里的 Grafana OnCall 与 Grafana Incident 定位不同：OnCall 解决「告警怎么找到对的人」，Incident 解决「人聚到一起之后怎么协作」，两者经常被混淆。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与 dashboard 最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Prezi 有 133 个服务向 PagerDuty 上报，94 个个人、27 个不同团队在使用它，每个团队都有自己的升级策略
- Grafana 里的数据源数量也从 1 个增加到 22 个
- 实施 Grafana IRM 六个月后，整个 40 人的工程团队都在活跃使用 Grafana Cloud

**行文脉络**

- 1. 事故期间清晰的沟通与行动计划
- 2. 轻松迁移到 Grafana IRM
- 3. 关联信号以加快 MTTR

*（本段由正文结构与核心要点自动整理。）*
