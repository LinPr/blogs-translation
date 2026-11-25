# 赋能每一位用户：Schwarz IT 如何用 Grafana Enterprise 满足多样化的可观测性需求

> 原文标题：Empowering every user: How Schwarz IT harnesses Grafana Enterprise for their diverse observability needs
> 原文链接：https://grafana.com/blog/empowering-every-user-how-schwarz-it-harnesses-grafana-enterprise-for-their-diverse-observability-needs/
> 发布日期：2024-08-10

---


## 核心要点

- 总而言之，Schwarz IT 确保约 575,00 名员工、横跨 32 个国家的 IT 运营顺畅运行
- 事实上，这种通用性正是 Schwarz IT 在 2014 年决定采用 Grafana OSS、随后在 2022 年转向 Grafana Enterprise 的最主要原因之一
- Schwarz IT 内部有 100 多个组织在使用 Grafana Enterprise
- 他们拥有 6000 多个仪表盘与近 1500 名活跃用户
- 但每次培训大约 100 名用户

## 导读

在 Schwarz IT，他们有一句使命宣言：把正确的信息，在正确的时间，通过正确的渠道，交付给所有员工。为了实现这个目标，他们用了 Grafana。（全文分 5 个小节展开。）

---

「Grafana 是面向所有人的界面，」Schwarz IT 的监控专家 Felix Spitzer 说。Schwarz IT 是跨国零售集团 Schwarz Group 的内部 IT 服务提供方。「我们有些团队与 Grafana 紧密配合、技术性很强，但也有团队在用它而并非技术用户。借助 Grafana，我们触达的客户、触达的用户类型比以往任何时候都多。」

事实上，这种通用性正是 Schwarz IT 在 2014 年决定采用 [Grafana OSS](https://grafana.com/oss/?pg=empowering-every-user-how-schwarz-it-harnesses-grafana-enterprise-for-their-diverse-observability-needs&plcmt=in-text)、随后在 2022 年转向 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=empowering-every-user-how-schwarz-it-harnesses-grafana-enterprise-for-their-diverse-observability-needs&plcmt=in-text) 的最主要原因之一。没错，团队确实从「用 Grafana 集中并理顺整体监控策略」中获得了显著价值，但他们说这个平台最大的卖点是：它能赋能如此多样的用户——既有业务用户也有技术用户——去可视化对他们最重要的数据。

「我们的内部客户最清楚自己需要看什么、该如何解读，」Schwarz IT 监控与可观测性解决方案团队负责人 Michael Dallmann 说。「借助 Grafana，我们提供了一个让客户构建自己视图的工具。」

Schwarz IT 总部位于德国，负责支撑 Schwarz Group 各个事业部的 IT 基础设施与软件解决方案。这些事业部包括 Lidl 与 Kaufland 食品零售、食品生产企业 Schwarz Produktion、环境服务提供方 PreZero，以及数字创新企业 Schwarz Digits。总而言之，Schwarz IT 确保约 575,00 名员工、横跨 32 个国家的 IT 运营顺畅运行。

如今，Schwarz IT 内部有 100 多个组织在使用 Grafana Enterprise。他们拥有 6000 多个仪表盘与近 1500 名活跃用户。此外，Schwarz IT 还支持着 Lidl 与 Kaufland 使用的开源 Grafana 实例。

但监控团队所做的远不止让用户能在 Grafana 中可视化数据。凭借对知识共享的承诺与专门用于创新的时间（黑客马拉松，有人要来吗？），他们培育出一个活跃且繁荣的 Grafana 社区，如今几乎覆盖 Schwarz Group 的所有方面。

「我们没有为其他工具建立过像 Grafana 这样的社区，」Spitzer 说。「我认为这个社区很大一部分原因在于，你可以用非常多的不同方式来使用 Grafana。」

Grafana Labs 最近与 Spitzer 坐下来聊了聊 Schwarz Group 员工使用 Grafana 的多种方式、他的团队如何支撑如此大规模的采用，以及 Schwarz IT 围绕这个可观测性平台所创造出的独特文化与社区。

*说明：以下访谈为简洁清晰起见做过编辑。*

## 能多介绍一下你在 Schwarz IT 所在的团队吗？

**Felix**：在监控解决方案团队——我们目前大约 18 人——我们主要支持 Lidl 与 Kaufland 各国分支，以及内部 IT 同事在监控方面的问题。我们维护监控环境。我们有多种产品，包括 Splunk、Dynatrace、我们自己的 Open Monitoring Distribution 一体机（带 NAGIOS 分支 Naemon）、Prometheus，以及 Grafana——后者目前是其中非常非常大的一部分。我们用 Grafana Enterprise 监控系统健康，包括网络、网站与 Windows Server。

我们把 Grafana Enterprise 作为所有原始监控数据的基础，然后提供并管理开源 Grafana 实例，让其他团队也能自己使用。

## 在 Schwarz IT 或更广泛的 Schwarz Group 中，你还看到哪些其他 Grafana 用例？

**Felix**：网站团队用 Grafana 总览 JavaScript 错误。我们还有一个团队自己做了端到端网站监控程序，模拟用户输入，然后用 Grafana 作为端点展示响应时间与延迟相关的结果。

我们有一个团队用 Grafana 跟踪订单、检查 Lidl 食品零售的资源与仓库。他们的大量数据在 Oracle 与 MongoDB 里，然后把这些数据导入 Grafana，在那里他们可以跟踪比如某款商品在德国区不同门店的库存。

各个国家有不同的用例，因为他们想监控自己零售门店特有的东西。

## 你如何支撑如此大规模地推广 Grafana？

**Felix**：我们开始收到关于「在 Grafana 里怎么做某件事」的具体问题。Grafana Labs 官网有非常好的[网络研讨会与视频](https://grafana.com/videos/?pg=empowering-every-user-how-schwarz-it-harnesses-grafana-enterprise-for-their-diverse-observability-needs&plcmt=in-text)，但它们并不是针对我们环境定制的。

所以我们开始了自己的内部 Grafana 培训。我们建了一个大型 Teams 频道，在里面分享仪表盘想法、我们接下来要尝试的大动作、成功案例——每天都有新人加入。我们会去找使用 Grafana 的客户，询问他们的用例与仪表盘，并请他们在我们的 Teams 频道上分享一篇博文。

我们还每三到四个月举办一次培训。现在做一个基础版，今年开始做进阶版。但每次培训大约 100 名用户。规模很大，而我们需要更多。

## 是什么促使你举办内部 Grafana 黑客马拉松，效果如何？

**Felix**：2023 年 3 月第一届黑客马拉松的想法，源于希望帮助推动各国分支使用 Grafana。线下可以组织小型团队工作坊、面对面交流——我们想要知识传递。Schwarz Group 太大了，Lidl 各国分支就像各自独立的公司，彼此之间知识传递与沟通都不多。所以我们想：好吧，我们就是他们的连接点，那就办一场黑客马拉松。

我们有一份议程，先向他们展示我们的目标。然后我们询问他们在 Grafana 上的目标，以及他们想解决什么问题。我们与不同国家分支一起头脑风暴，然后分组为他们各自的具体问题构建仪表盘。之后每个人都分享了自己的仪表盘，大家都很兴奋；大家还分享 JSON，因为所有人都说「对，我需要这个」。

黑客马拉松之后，各国分支对 Grafana 的使用量大幅增长。几周内仪表盘数量增加了 100 多个。这是我们主要目标之一。

## 你的监控栈里有多个产品。为什么这些黑客马拉松只聚焦 Grafana？

**Felix**：因为你可以用非常多的不同方式来使用 Grafana；我们把它当作一切的可视化层。这造就了这种社区感，也是黑客马拉松效果这么好的原因。我们确实在努力把所有数据都推到 Grafana，让非技术终端用户与技术用户都能使用同一个界面。

### Schwarz IT 的下一步是什么？

Schwarz IT 最近为其索菲亚 IT hub 举办了第二届 Grafana 黑客马拉松，以进一步扩大 Grafana 的使用。

「我们还会为各国分支推行标准仪表盘，让他们使用预定义视图，并纳入业务流程监控可视化，」监控与可观测性解决方案团队负责人 Michael Dallman 说。「对各国分支，我们还会为我们所有的监控工具安排深度讲解，其中当然包括 Grafana。」

下图示意 Schwarz IT 的 Grafana 部署结构，以及社区如何驱动采用：

```
  ┌──────────────────────────────────────────────────────────────┐
  │ Schwarz Group                                                │
  │  Lidl · Kaufland · Schwarz Produktion · PreZero · Digits     │
  └───────────────────────────┬──────────────────────────────────┘
                              │
              ┌───────────────▼────────────────┐
              │ Schwarz IT（内部 IT 服务方）   │
              │  监控解决方案团队 ~18 人       │
              └───────────────┬────────────────┘
                              │
        ┌─────────────────────┴─────────────────────┐
        ▼                                           ▼
  ┌──────────────────────────┐        ┌──────────────────────────┐
  │ Grafana Enterprise       │        │ 开源 Grafana 实例        │
  │ 100+ 组织使用            │───────▶│ 提供并代为管理           │
  │ 6000+ 仪表盘             │ 作为   │ Lidl / Kaufland 各自使用 │
  │ 近 1500 活跃用户         │ 基础   └──────────────────────────┘
  └────────────┬─────────────┘
               │ 统一接入原始监控数据
  ┌────────────▼─────────────────────────────────────────────────┐
  │ Splunk · Dynatrace · Open Monitoring Distribution (Naemon)   │
  │ Prometheus · 网络 / 网站 / Windows Server                    │
  └──────────────────────────────────────────────────────────────┘

  社区驱动的采用飞轮：
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │ Teams 频道   │──▶│ 每 3-4 月    │──▶│ 黑客马拉松   │
  │ 分享仪表盘   │   │ 培训 ~100 人 │   │ 分组共建     │
  │ 想法/案例    │   │ 基础+进阶    │   │ 共享 JSON    │
  └──────▲───────┘   └──────────────┘   └──────┬───────┘
         │                                      │
         │        几周内 +100 个仪表盘          │
         └──────────────────────────────────────┘
```

> 💡 **译注**：这个案例中最可复制的做法不是工具选型，而是**用「可视化层」这个定位来化解工具碎片化**。Schwarz IT 同时运行 Splunk、Dynatrace、Naemon、Prometheus——这些工具各有归属团队和预算，强行统一到一套几乎不可能；但把 Grafana 定位成「所有数据的上层统一界面」，就能让非技术用户和技术用户看同一块屏，而不必迁移后端。另一个值得记的点是黑客马拉松的**产出形式**：分享 JSON 模型而非截图，让别人的成果可以立即导入复用——这正是「几周内 +100 个仪表盘」的直接原因。

---

## 总结

**关键结论**

- 总而言之，Schwarz IT 确保约 575,00 名员工、横跨 32 个国家的 IT 运营顺畅运行
- 事实上，这种通用性正是 Schwarz IT 在 2014 年决定采用 Grafana OSS、随后在 2022 年转向 Grafana Enterprise 的最主要原因之一
- Schwarz IT 内部有 100 多个组织在使用 Grafana Enterprise

**行文脉络**

- 能多介绍一下你在 Schwarz IT 所在的团队吗？
- 在 Schwarz IT 或更广泛的 Schwarz Group 中，你还看到哪些其他 Grafana 用例？
- 你如何支撑如此大规模地推广 Grafana？
- 是什么促使你举办内部 Grafana 黑客马拉松，效果如何？
- 你的监控栈里有多个产品。为什么这些黑客马拉松只聚焦 Grafana？

*（本段由正文结构与核心要点自动整理。）*
