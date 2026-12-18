# Flexcity 如何借助 Grafana Cloud 帮助平衡法国国家电网

> 原文标题：How Flexcity used Grafana Cloud to help balance the national power grid in France
> 原文链接：https://grafana.com/blog/how-flexcity-used-grafana-cloud-to-help-balance-the-national-power-grid-in-france/
> 发布日期：2023-10-21

---


## 核心要点

- 作为俄罗斯入侵乌克兰的连带后果，2022 年欧盟能源价格飙升
- %3Aquality(90)%2F&w=3840&q=75)
- 「我们自研的监控系统已经到达极限，在那个格外苛刻的冬天，它会成为压力来源
- Grafana 的支持真的非常棒 —— 响应极快、很有帮助
- 去年冬天，电力灵活性（electric flexibility）领域的市场领导者 Flexcity 面临前所未有的挑战：在笼罩欧洲的能源危机之中，帮助稳定法国国家电网

## 导读

去年冬天，电力灵活性（electric flexibility）领域的市场领导者 Flexcity 面临前所未有的挑战：在笼罩欧洲的能源危机之中，帮助稳定法国国家电网。（全文分 4 个小节展开。）

---

作为俄罗斯入侵乌克兰的连带后果，2022 年[欧盟能源价格飙升](https://commission.europa.eu/strategy-and-policy/priorities-2019-2024/european-green-deal/eu-action-address-energy-crisis_en)。而法国那个冬天又遭遇了[核电站停运](https://www.reuters.com/business/energy/why-nuclear-powered-france-faces-power-outage-risks-2022-12-09/)，威胁到严重扰乱其能源供应，并加大电力短缺风险。

「当时法国的气氛非常紧张。」Flexcity 的 CTO [Mathias Deshayes](https://www.linkedin.com/in/mathias-deshayes-aa2654105/) 回忆道。Flexcity 的业务遍及多个欧洲国家，包括法国、比利时、意大利与荷兰。

最终，法国电网运营商 [RTE](https://www.rte-france.com/en/home) 找到 Flexcity，希望其帮助平衡电力供需、把短缺风险降到最低。随着公司因这些努力登上新闻头条，Flexcity 的技术团队把功劳归于 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) —— 它帮助法国度过了那个格外艰难的冬天。

> ### Flexcity 与电力灵活性是怎么回事
>
> Flexcity 是水务、废弃物管理与能源服务公司 Veolia 的子公司，专精于所谓的[电力灵活性](https://www.flexcity.energy/en/flexcipedia/glossary)。他们与各类规模的企业合作，实现并变现[需求响应（demand response）](https://www.energy.gov/oe/demand-response#:~:text=Demand%20response%20provides%20an%20opportunity,other%20forms%20of%20financial%20incentives.)，也就是让用电设备能根据电网整体电力需求调整自身功耗。例如，电机或供暖设备这样的装置，会在电网整体电力短缺时降低功耗，在电网电力过剩时提高功耗。想了解更多，请访问 [Flexcity 官网](https://www.flexcity.energy/en)。

按 Deshayes 的说法，Flexcity 从自研监控工具迁移到 Grafana OSS、再迁移到 Grafana Cloud 的过程，在帮助稳定法国电网中发挥了不可或缺的作用。借助 Grafana dashboard，他的团队能实时跟踪客户的能耗指标 —— 这反过来又在电网最需要的关键时刻，帮助削减了数 GWh（吉瓦时）的用电量。

「我们自研的监控系统已经到达极限，在那个格外苛刻的冬天，它会成为压力来源。」Deshayes 说，「我们可能会对自己客户组合中的一部分完全失明。」

Deshayes 最近与 Grafana Labs 坐下来聊了 Flexcity 的 Grafana 之旅，以及他的团队究竟如何用 Grafana Cloud 帮助法国保持供电。

*注意：为篇幅与清晰起见，本次访谈经过编辑。*

## 先给我们交代背景：去年冬天你的 Flexcity 团队是什么状态？

**Deshayes：** 当时有欧洲能源危机，但在法国，我们还有核电站停运。法国政府公开宣布法国存在很高的能源短缺风险。所以 Flexcity 受到了大量关注。甚至在这段时间开始之前，我们在维持电网稳定中即将扮演的角色就通过 Veolia 的多个传播渠道被突出了，传递的信息是：「这个冬天，Flexcity 将帮助法国国家电网避免中断。」

电价变得非常高，所以对我们来说存在很大的财务风险。如果我们漏掉电网运营商的一次请求，影响将是巨大的。财务赌注很高，这让我们在那个时期的运营对我们和电网都至关重要。

## Grafana 究竟如何帮你度过这一挑战？

**Deshayes：** 当我们收到电网运营商的请求时，我们用 Grafana dashboard 实时查看客户群的能耗与发电水平。

我们在客户现场安装小盒子，每四秒把他们的用电量发送到我们平台，并展示在 Grafana 里。因此我们在 Grafana 里拥有整个客户组合的总和，在「激活（activation）」期间可以跟踪用电变化 —— 激活就是电网运营商要求某个设备上调或下调功率以帮助平衡电网。

而且如果客户现场的盒子停止工作，我们在 Grafana 里能直接看到。所以如果我们看到数据在某个时刻中断了，就能直接打电话给客户，请他们比如重启一下盒子。

%3Aquality(90)%2F&w=3840&q=75)

## 是什么促使 Flexcity 从 Grafana OSS 迁移到 Grafana Cloud？它又如何让你们为那个艰难的冬天做好准备？

**Deshayes：** Grafana Cloud 对我们的优势在于它是完全托管的，安全更新经常进行，需要时即刻进行。用 OSS 版本时，我们得自己维护服务器并应用更新。

我们也开始与客户分享一些 dashboard，而在 Grafana Cloud 上我们可以做白标（white-label），客户就能拥有带自己品牌的 dashboard。然后他们可以实时跟踪我们用他们的资产做了什么。

还有一个重要方面是单点登录。我们在 Veolia 使用的 Google 单点登录在云版本上可用。所以现在用户管理非常容易。

我们还在签约 Grafana Cloud 之后发现，Grafana 的支持真的非常棒 —— 响应极快、很有帮助。我们在巴黎有一位专属客户支持联系人。我们每两周与他开一次会，非常有用。我们现在正探索如何使用 Grafana Cloud 的新特性，比如告警。

## 你对即将到来的冬天有什么感受？

**Deshayes：** 冬天对我们来说总是一个特别的季节。它总是我们激活次数最多的季节。过去，我们自研的监控系统在难熬的冬季月份里带来了额外的复杂度。现在有了 Grafana，激活期间整体压力更小、信心更足。

下图示意 Flexcity 从客户现场到电网的调节闭环：

```
   客户现场（工厂/楼宇）                      Flexcity 平台
  ┌───────────────────┐   每 4 秒采集     ┌──────────────────────┐
  │ 电机 / 供暖 / 制冷 │──────────────────▶│ 数据接入 + 聚合       │
  │  └─ 小巧控制盒     │                   │        │             │
  └─────────┬─────────┘                   │        ▼             │
            │ 执行上调/下调指令            │  Grafana dashboard    │
            │◀─────────────────────────────│  实时看板（Grafana   │
            │                              │  Cloud，可白标）      │
            │                              └──────────┬───────────┘
            │                                         │
            │     ① 电网紧张                          │ ④ 观察响应
            ▼                                         ▼
  ┌───────────────────┐   ② 激活请求     ┌──────────────────────┐
  │   RTE 法国电网     │─────────────────▶│ Flexcity 调度        │
  └───────────────────┘                  └──────────────────────┘
                                     ③ 下发到客户设备 → 削峰/填谷
```

关键在「闭环速度」：盒子每四秒上报一次，Grafana 实时呈现聚合曲线，一旦某台设备掉线也能立刻发现并致电客户重启。

> 💡 **译注**：这里的「activation」是需求响应行业术语，指电网运营商在供需紧张（或电力过剩）时，按合同调用聚合资源调整负荷的一次事件。Flexcity 这类聚合商（aggregator）把大量分散的小型负荷聚合成可调容量，卖给电网作为平衡服务 —— 也因此，监控数据的实时性与完整性命关重大。

---

## 总结

**关键结论**

- 作为俄罗斯入侵乌克兰的连带后果，2022 年欧盟能源价格飙升
- %3Aquality(90)%2F&w=3840&q=75)
- 「我们自研的监控系统已经到达极限，在那个格外苛刻的冬天，它会成为压力来源

**行文脉络**

- 先给我们交代背景：去年冬天你的 Flexcity 团队是什么状态？
- Grafana 究竟如何帮你度过这一挑战？
- 是什么促使 Flexcity 从 Grafana OSS 迁移到 Grafana Cloud？它又如何让你们为那个艰难的冬天做好准备？
- 你对即将到来的冬天有什么感受？

*（本段由正文结构与核心要点自动整理。）*
