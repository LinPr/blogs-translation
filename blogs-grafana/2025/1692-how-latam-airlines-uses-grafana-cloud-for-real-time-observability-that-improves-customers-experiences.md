# LATAM 航空如何用 Grafana Cloud 实现实时可观测性，改善客户体验

> 原文标题：How LATAM Airlines uses Grafana Cloud for real-time observability that improves customers’ experiences
> 原文链接：https://grafana.com/blog/how-latam-airlines-uses-grafana-cloud-for-real-time-observability-that-improves-customers-experiences/
> 发布日期：2025-03-08

---


## 核心要点

- "在团队采用这种新的服务运营方式、形成基于我们预算的告警体系之后，我们看到噪声告警减少了 60% 以上，"他说
- 平均而言，每当有人在 UI 上点一个按钮或点一个链接，大约会调用 40 个不同的服务
- 五年前，LATAM——南美最大的航空公司之一——决定需要一种新方式，为每年依赖其航班的 7500 多万旅客避免这类"气流颠簸"
- "我们看到了 23% 的下降，这还可以，但对我们来说不够
- LATAM 引入了 Failed Customer Interaction（FCI）概念，这个概念在 2018 年曾帮过遇到类似问题的 PayPal

## 导读

出行规划从来都不容易。要考虑日期、比较价格、抢在别人之前订到座位或房间。一个会抽风的订票网站或 App 会让事情更复杂。（全文分 5 个小节展开。）

---

没人想这样，最不希望如此的，正是那些想服务好客户的航空公司与酒店。

五年前，[LATAM](https://www.latamairlines.com/us/en)——南美最大的航空公司之一——决定需要一种新方式，为每年依赖其航班的 7500 多万旅客避免这类"气流颠簸"。公司启动了数字化转型，通过采用以客户为中心的可观测性工具、用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 做实时监控，以及 SLO 驱动的运维，来改善客户的网站体验。

在最近一次 [ObservabilityCON On the Road 演讲](https://grafana.com/events/observabilitycon-on-the-road/2024/sao-paulo/how-latam-airlines-observability-strategy-took-flight-with-grafana-cloud/?pg=blog&plcmt=body-txt)中，LATAM 的云与 SRE 负责人 Carlos Hernandez 讨论了所做的改动，以及为何 SLO 对正确定义与管理可靠性目标至关重要。他还分享了这些改动如何不只让客户受益，也让航空公司的开发者受益。

*注：LATAM 在 ObservabilityCON on the Road 的分享现已可按需观看。你可以在下方 YouTube 视频中查看完整场次。*

## 一个复杂的系统

LATAM 的电商业务组（在公司把商业业务部门与部分 IT 组织合并时成立）于 2020 年 5 月前后开始改造公司的数字化体验。约五个月后，它在第一个国家厄瓜多尔上线了改动。当时 LATAM 用的是 Grafana OSS 与另一家可观测性厂商，后端团队对自己跟踪系统状态的能力有信心。然而，团队成员仍然不断收到熟人发来的消息，抱怨网站不能用、App 加载太慢。

那些小故障其实是大隐患，既让所有内部团队沮丧，也让客户沮丧。"我们意识到自己识别问题或故障的能力真的很差——那不够用，"Hernandez 说。

部分问题在于 LATAM 有一个包含 500 多个不同服务的复杂分布式系统。下图中的每个彩色方块代表一个不同服务，紫色线条代表不同的交互。

![](https://grafana.com/media/blog/2025/03/latam-airlines/latam-airlines-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

平均而言，每当有人在 UI 上点一个按钮或点一个链接，大约会调用 40 个不同的服务。"我们需要一种方式，把前端 UI 上的各种交互映射到真正造成错误的那个服务，"Hernandez 说。

## 一个有用的工具，但还不够

LATAM 引入了 Failed Customer Interaction（FCI）概念，这个概念在 2018 年曾帮过遇到类似问题的 PayPal。

在 LATAM 首页上，有一个搜索框，包含选择区域、目的地、出行日期、乘客人数等选项，还有一个搜索按钮。团队通过给每个按钮或链接分配一个已定义的动作名（例如 *flightselection.offers-search* 或 *itinerary.itinerary-search*）来映射客户交互。

数据全部摄取之后，FCI 工具在某一天的显示大致如下：

![](https://grafana.com/media/blog/2025/03/latam-airlines/latam-airlines-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

右边是所有产生失败、并影响某个动作（例如链接或按钮）的不同服务。左边的条形表示某个服务引入了多少失败。

这让领导者和开发者讨论要优先处理的问题时能用完全相同的语言。"这对团队日常互动和沟通方式是一个巨大的改变，"Hernandez 说。

但有个缺点：那些数据是几小时前的。如果有人想把代码改动推到生产，要等上几个小时 Dashboard 才能显示这次改动是否生效。

"我们需要一个能允许团队继续用 FCI 概念、但以实时方式运作的东西，"他说。

## Grafana Cloud 实时救场

LATAM 需要的是：保留 FCI 的思路，但改为基于指标采集，以实现更快的异常检测。"在这个场景里，所有数据都由不同服务生成，"Hernandez 解释说，"所有不同的服务都在发送它们在那个特定服务对象上发生的失败客户交互的数据。"

迁移到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 后，团队对正在发生的事有了更好、更有用的可视化。

例如，在下面的 panel 中，用户可以选择环境、时间跨度以及要观测的动作。绿色柱子代表成功请求，红色柱子代表失败，红线代表两者的比值。

![](https://grafana.com/media/blog/2025/03/latam-airlines/latam-airlines-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

举例来说，如果有人给两步验证服务的登录逻辑部署了一个改动，他们能很快知道这个改动是否导致了失败。"如果你看到一根巨大的红柱，你可以立刻反应并把那个改动回滚，"Hernandez 说。

不过，这些初期努力提供的信息还不够。团队不知道多大的红柱是可接受的，多大是需要立刻关注的。

"对我们而言的下一步，是真正把 SLO 引入，作为管理各个服务可靠性的核心手段。"

下面是他们 [Grafana SLO Dashboard](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/?pg=blog&plcmt=body-txt) 的一部分，LATAM 现在为许多不同服务都配有这样的看板。这个 panel 中包含 LATAM 网站上某个链接的名称——在本例中是 *search-result.itinerary.itinerary-search-availability*——站点上每个交互都有一个。

![](https://grafana.com/media/blog/2025/03/latam-airlines/latam-airlines-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

它显示 SLO 的时间窗口、目标值，以及请求成功与失败的数据。左侧显示是否存在 critical 或 warning 告警。

> 💡 **译注**：FCI（Failed Customer Interaction）与 SLO 的关系可以这样理解：FCI 是"哪个交互坏了"的归因维度，SLO 是"坏了多少算不能接受"的量化门限。前者解决定位问题，后者解决要不要叫醒人的问题，两者结合才能替代"凭感觉判断红柱够不够大"。

## 一飞冲天的成功

Hernandez 说，通过使用实时可观测性与 Grafana SLO，LATAM 团队收获了两项显著收益：

- **缩短了发现时间**

  Hernandez 表示，对于 severity 1 与 severity 2 事故，从客户受影响到团队成员发现该故障之间的时间，在约三年内于电商组织的所有 squad 中缩短了 80% 以上。"从运维角度看，这是我们见过的最重要的变化之一。"
- **告警噪声更少**

  没人想凌晨 3 点被无谓地叫醒，这一点帮着解决了。"在团队采用这种新的服务运营方式、形成基于我们预算的告警体系之后，我们看到噪声告警减少了 60% 以上，"他说。

他还强调，构建并提供 SLO 能力帮团队更好地运营服务固然很好，但他们得能做到比"点一下 UI"更多的事。"你必须思考如何简化流程，而不只是提供能力。你还必须提供让他们容易用起来的方式。"

他说，关键是打通工具、实践与流程构成的整个生态。

Hernandez 解释说，现在当开发者在其环境中获得这项能力，他们可以把改动推到自己的仓库，从这里开始，"CI/CD 工具与流程会处理这些数据。根据 CI/CD 流程在你的仓库里看到的变化，我们可以调用 Grafana API，并按需对 Grafana IRM 与 Grafana SLO 做出各种改动。这一切都是全自动且打通的。"

他说同样的思路也适用于有人在部署应用改动的时候。"应用内置了一个库，帮助团队采集所需的各类遥测数据，而这些数据同样被 Grafana Stack 拉取。"

下图示意 LATAM 打通后的自动化链路：

```
  开发者                      CI/CD                       Grafana Cloud
  ┌──────────┐   git push   ┌──────────┐                ┌──────────────────┐
  │ 改代码    │────────────▶│ pipeline │───────────────▶│ Grafana API      │
  └──────────┘              └────┬─────┘   REST 调用     │  ├ Grafana SLO   │
                                 │                      │  └ Grafana IRM   │
                                 │                      └────────┬─────────┘
                                 ▼                               │
                       仓库变更 → 决定要改哪些               SLO / 值班与
                       SLO、告警、值班表                     告警自动更新
                                 │                               │
                                 ▼                               ▼
                          应用内置遥测库 ──OTLP──▶ Grafana Stack（指标/日志/Trace）
                                                          │
                                                          ▼
                                                 实时检测 FCI，自动告警
```

关键点在于：SLO 与告警不是靠人工在 UI 上点的，而是随代码一起流转，这样"可靠性"才具备和应用同等的交付速度。

## 继续推进可观测性

尽管 LATAM 在缩短事故发现时间上取得了重大改进，Hernandez 说修复时间（time to repair）仍有优化空间。"我们看到了 23% 的下降，这还可以，但对我们来说不够。我们相信还能再降 50%。"

他说公司计划做更多改动的一个方向，是简化团队跨指标、日志、Trace 关联数据的方式。LATAM 还计划精简开发者工作流，让在指标→日志→Trace 之间的可视化跳转更容易，并把数据在视觉上串起来。

最重要的重心将是可观测性驱动开发（observability-driven development）：在应用开始被设计、构建、测试与部署之前或当时，就思考如何观测应用、服务与客户。

Hernandez 说，LATAM 经验中最大的教训是：真正的可观测性必须从客户出发。"一旦你聚焦于客户，其余你可能需要的工具、实践与技术风格都会随之而来。"

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、Dashboard 等等最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- "在团队采用这种新的服务运营方式、形成基于我们预算的告警体系之后，我们看到噪声告警减少了 60% 以上，"他说
- 平均而言，每当有人在 UI 上点一个按钮或点一个链接，大约会调用 40 个不同的服务
- 五年前，LATAM——南美最大的航空公司之一——决定需要一种新方式，为每年依赖其航班的 7500 多万旅客避免这类"气流颠簸"

**行文脉络**

- 一个复杂的系统
- 一个有用的工具，但还不够
- Grafana Cloud 实时救场
- 一飞冲天的成功
- 继续推进可观测性

*（本段由正文结构与核心要点自动整理。）*
