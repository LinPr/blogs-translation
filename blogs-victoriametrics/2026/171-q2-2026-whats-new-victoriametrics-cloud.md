# VictoriaMetrics Cloud 2026 Q2 新变化：透明的 Credits、导航改进，以及 Cluster 档位的新路径

> 原文标题：What's New in VictoriaMetrics Cloud Q2 2026? Transparent Credits, Navigation Improvements, and a New Path for Cluster Tiers
> 原文链接：https://victoriametrics.com/blog/q2-2026-whats-new-victoriametrics-cloud/
> 发布日期：2026-07-28

---


## 核心要点

- 为了 帮助用户选择，我们提供了基准数据， 以及 1 周免费 PoC 来给出容量规划建议
- 过去 30 天的日均用量
- SOC 2 任务已完成。 我们 SOC 2 认证所需的全部工作已经完成，现在等待外部评估。一有消息我们会马上分享
- 这就是为什么对 Cluster 版本， 我们对任意规模都提供免费的 7 天 Proof of Concept，按你的实际工作负载量身定制容量，而不是从通用档位去猜
- SOC 2 工作已完成、正在等待评估，我们的秘密项目很快就要进入 beta（这不只是留个免费悬念，而是想让你知道我们 在幕后相当努力）

## 导读

这一季度我们投入了大量精力改进两件事：用户如何理解并控制他们为 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 付出的费用，以及在控制台里操作这些功能时的动线体验——我们在多个区块与功能上做了大幅 UX 改进。其中最重要的一块 工作是**透明的 credits 报告**，让预付费客户可以完整看到余额、消耗与到期情况。与此同时，我们交付了**导航改进**， 包括新的可折叠侧边栏、移动端体验的第一步，以及控制台若干部分的风格统一。我们还有一些更安静但同样重要的更新： SOC 2 工作已完成、正在等待评估，我们的秘密项目很快就要进入 beta（这不只是留个免费悬念，而是想让你知道我们 在幕后相当努力）。（全文分 4 个小节展开。）

---

这一季度我们投入了大量精力改进两件事：用户如何理解并控制他们为 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)
付出的费用，以及在控制台里操作这些功能时的动线体验——我们在多个区块与功能上做了大幅 UX 改进。其中最重要的一块
工作是**透明的 credits 报告**，让预付费客户可以完整看到余额、消耗与到期情况。与此同时，我们交付了**导航改进**，
包括新的可折叠侧边栏、移动端体验的第一步，以及控制台若干部分的风格统一。我们还有一些更安静但同样重要的更新：
SOC 2 工作已完成、正在等待评估，我们的秘密项目很快就要进入 beta（这不只是留个免费悬念，而是想让你知道我们
在幕后相当努力）。

和往常一样，如果你错过了我们的 **Quarterly Live Update**，可以在这里看完整录像：

Let's go!

## Credits：完整看清你的余额

如果你以年度合同方式使用 VictoriaMetrics Cloud，或者你拿过试用赠送的 credits（以及不太幸运的场景——SLA 赔付
的 credits），现在你会看到在我们既有的 Stripe 与 AWS Marketplace 选项旁边新增了一个专门的 **Credits** 区块。
它带来采购流程繁重的团队早已习惯的预付费预算模型，但同时具备我们认为它应得的透明度。

如前所述，credits 可以来自几个地方：协商的年度合同、试用，或 SLA 违约赔付。如果你想要带预付费 credits 的
年度承诺，[联系我们](https://victoriametrics.com/contact-us/?utm_source=blog&utm_medium=blog_post&utm_campaign=q2-2026-whats-new&utm_content=credits-contact-sales)，
我们的销售团队会为你安排。

一旦 credits 在你的组织上激活，扣费会优先从 credits 里扣。只有在 credits 用尽或不可用时，计费才会回落到你选择的
支付方式——银行卡或 AWS Marketplace。你随时可以在
[Billing Usage](https://console.victoriametrics.cloud/organization/billing/usage) 页面查看当前是哪种方式在覆盖你的用量。

Billing 下新的 [Credits](https://console.victoriametrics.cloud/organization/billing/credits) 页面为你提供：

- 当前余额，以及已消耗多少
- 过去 30 天的日均用量
- 基于该日均值预测的用尽日期，让你知道什么时候该谈续充
- 按 credit package 拆分的到期日期，因为不同 package 可能在不同时间到期，例如「X 个 credits 将在 N 天后到期，
  Y 个将在 M 天后到期，Z 个没有到期日期」
- 完整导出为 CSV，方便你把数字带进自己的报表体系

每一笔 credits 的增减都会记录为事件，因此你有清晰的审计轨迹——购买、消耗、撤销与手工调整——这在财务或支持团队
需要追查某个具体变更时很有用。

*主动通知*

随着预测的用尽日期临近，用户会收到通知。

而如果 credits 完全用尽，也不会有突发状况：你的组织会走我们针对「未绑定支付方式的账户」已经采用的同一套宽限期、
警告与挂起逻辑，同时在控制台里有更清晰的提示，引导你添加支付方式或申请更多 credits。

最后同样重要的是，我们刷新了每日用量的展示方式，现在按以下维度拆分：

- **部署类型**：Metrics 或 Logs（Traces 很快也会加入！）
- **用量类型**：Compute、Storage 或 Network
- 提供**按日**条目与**按月**选择器，方便控制与理解成本

你可以在我们的 [billing FAQ](https://docs.victoriametrics.com/victoriametrics-cloud/billing/) 中读到更多，
或者[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp?utm_source=blog&utm_medium=blog_post&utm_campaign=q2-2026-whats-new&utm_content=credits-free-trial)
用一个月免费试用亲自试试，无需信用卡。

## 一艘更好开的 Cloud 之船

控制台在过去几个季度里长大了许多：metrics、logs、告警、集成、billing……所以我们觉得是时候花些精力改进导航了。
无论你是纯粹的电影爱好者，还是不喜欢被 *Nolan-splained*，在 Cloud 产品里导航都不该变成一段 *Odyssey*。

### 折叠侧边面板

当我们试图调试一个复杂问题时，其他一切都是干扰。现在 VictoriaMetrics Cloud 现代化了侧边面板，它可以折叠成
一个更窄的条，让你专注于最重要的事情。

### 首次支持移动端

我们想让 Cloud 民主化，让每个人都能在自己偏好的设备上看到它 ~~就像 Nolan 设想的那样~~（这是最后一个相关玩笑，
我保证！）。VictoriaMetrics Cloud 现在适配**移动设备**。虽然还有更多工作要做，但我们注意到越来越多用户在用
口袋里的设备访问产品，所以想搭把手。在移动途中检查一些 metrics 已经够让人焦虑了，我们希望这能让用户的生活
（稍微）轻松一点。

### Explore 改进

VictoriaMetrics 的 `Explore` 视图是用户深入数据的地方。这季度我们通过以下改动改进体验：

- **新的筛选侧边栏**：VictoriaLogs 的 `Explore` 区块已适配并从 VLUI 引入这一新能力（你可以在我们的
  [公共 playground](https://play-vmlogs.victoriametrics.com/) 中看到实际效果）。
  [Stream fields](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields)
  现在可以方便地用来做即时过滤。
- **Raw Query 标签页**：我们还更新了 VictoriaMetrics Explore UI，新增一个视图用于查询并展示来自
  VictoriaMetrics 的[原始样本（raw samples）](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#raw-samples)。
- **它在我~~笔记本~~上能用！** 与上面刚宣布的改动一起，`Explore` 视图也已适配在移动设备或小屏幕上工作。
  当然，要恰当可视化数据我们还是建议合理的屏幕尺寸（这里没有双关，说到做到）。
- **`VLUI` 现在是 `Deployment logs` 的界面**：我们拥有最强大的日志探索 UI 之一，这个变化只是时间问题。
  我们也收到用户反馈说想看到实例的全部日志，于是借这次机会既让所有日志可用，又用 `VLUI` 的易用性来呈现它们。

在这里了解 VictoriaMetrics 用户界面与可用 Playground：
[docs.victoriametrics.com/playgrounds/](https://docs.victoriametrics.com/playgrounds/)。

### 一眼区分 Metrics 与 Logs

最后，在选择部署时，部署下拉框现在会清楚区分 metrics 与 logs 部署。改动很小，但它消除了同时运行
VictoriaMetrics 与 VictoriaLogs 的账户的歧义。对那些把所有部署都命名为……`deployment` 的人来说，这很有用。

下图示意本季度控制台信息架构的变化：

```
  ┌─────────────────────────────────────────────────────────────┐
  │  VictoriaMetrics Cloud 控制台（Q2 改动）                    │
  ├──────────────┬──────────────────────────────────────────────┤
  │ 侧边栏        │  主区域                                      │
  │ （可折叠 →）  │                                              │
  │              │  ┌────────────────────────────────────────┐  │
  │  Overview    │  │ Billing                                │  │
  │  Explore     │  │  ├─ Stripe / AWS Marketplace           │  │
  │  Monitoring  │  │  └─ Credits  ← 新增                    │  │
  │  Billing     │  │      · 余额 / 已消耗                    │  │
  │   ├ Usage    │  │      · 30 天日均                       │  │
  │   └ Credits  │  │      · 预测用尽日期                    │  │
  │  Integrations│  │      · 按 package 的到期日             │  │
  │              │  │      · CSV 导出 / 事件审计             │  │
  │              │  └────────────────────────────────────────┘  │
  │              │                                              │
  │              │  ┌────────────────────────────────────────┐  │
  │              │  │ Explore                                │  │
  │              │  │  · VLUI 筛选侧边栏（stream fields）     │  │
  │              │  │  · Raw Query 标签页（raw samples）      │  │
  │              │  │  · 适配小屏 / 移动端                    │  │
  │              │  └────────────────────────────────────────┘  │
  └──────────────┴──────────────────────────────────────────────┘
```

> 💡 **译注**：这里说的「credits 优先扣费、耗尽后回落到支付方式」，在计费系统里属于典型的
> **prepaid → postpaid 瀑布式结算（waterfall billing）**。它比纯 postpaid 多了一层状态机：credit 余额、
> credit 有效期、宽限期、挂起。文中提到「每笔增减都记事件」，正是为了让这套状态机可审计——否则财务对账时
> 无法解释某一笔扣费到底来自 credit 还是卡。

## 其他更新、改进与 bug 修复

我们一直在根据你们的反馈寻找改进点。这次值得一提的有：

- **SOC 2 任务已完成。** 我们 SOC 2 认证所需的全部工作已经完成，现在等待外部评估。一有消息我们会马上分享。
- **避免部分读取。** 我们修复了一个边缘情况：某些读操作在特定时序条件下可能返回不完整结果。该改动提升了
  一致性，并避免了 `Cluster` 部署在升级或可用区不可用期间出现误报。
- **Access Token** 现在可以通过 **Terraform** 创建。在这里了解这个 `Integration`：
  [docs.victoriametrics.com/victoriametrics-cloud/integrations/terraform/](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/terraform/)。

以及若干 bug 修复，特别值得一提的是：

- 在 VictoriaLogs 的 Explore 区块之间导航时，tenant 现在会被保留
- 增加了一条说明：用户可以发送邮件写明详细信息，我们会代为创建支持工单。在这里了解如何联系支持：
  [docs.victoriametrics.com/victoriametrics-cloud/support/](https://docs.victoriametrics.com/victoriametrics-cloud/support/)
- 更新了 VXUI 中的配色，以提升跨平台的一致性
- 根据反馈改进了文档与 FAQ

## 下一步

### 面向 Cluster 与 VictoriaTraces 的基于算力模型

我们正在重新思考 VictoriaMetrics `Cluster`（其实是所有部署类型）应如何呈现给用户：从基于volume 或负载的档位
（例如 Active Time Series 或摄入速率）转向基于**实际资源消耗**的档位。对 `Single-Node` 部署，我们已经有扎实的
基准来支撑这件事——就是上一季度推出的[成本计算器](https://victoriametrics.cloud/?utm_source=blog&utm_medium=blog_post&utm_campaign=q2-2026-whats-new&utm_content=compute-model)
背后的那批基准。Cluster 是另一回事：有效配置实在太多，无法用同样的方式做基准。这就是为什么对 `Cluster` 版本，
我们对任意规模都提供**免费的 7 天 Proof of Concept**，按你的实际工作负载量身定制容量，而不是从通用档位去猜。

我们了解到用户希望对自己的部署实际在做什么有更多控制与更多可见性。这就是为什么我们也在重做 `Overview` 与
`Monitoring` 区块，让所有相关信息一眼可见，更明显地暴露哪些地方可能需要关注。这一改动会分阶段推出。第一步已经
在部署的 `Overview` 页面展示 CPU、RAM 与 Storage。

下一步改动是让 `Monitoring` 页面展示与我们团队观察开源部署时所用的那套非常接近的内容（参见这篇 old-but-gold
[文章](https://victoriametrics.com/blog/victoriametrics-monitoring/)及相关资源）。

我们知道有些人更喜欢纯 SaaS、只用多少付多少的模型，而我们基于「避免成本超支」的理念目前不提供这种模式。为了
帮助用户选择，我们提供了[基准数据](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/victoriametrics-tiers/#victoriametrics-cloud-capacity-tiers)，
以及 1 周免费 PoC 来给出容量规划建议。除此之外，我们即将推出新的档位序列，设计目标是让档位之间的过渡更平滑，
因此增长（当它发生时）是渐进的而不是跳跃的。敬请期待！

这一转变也为**VictoriaTraces**（以及最终的 VictoriaLogs 与 VictoriaTraces **Cluster**）在同一套基于算力的基础上
更快上线铺平了道路。

### 还有一件事

我们还在准备另一些东西，目前还不方便透露。关注这个空间，欢迎在评论里留下你的猜测。如果你对数据可视化替代方案
感兴趣、并愿意提供早期反馈，请告诉我们，封闭 beta 可用时我们会通知你。

*以 Nolan 设想的方式看 VictoriaMetrics Cloud*

一如既往，感谢你成为 VictoriaMetrics 社区的一员。你的反馈、bug 报告与功能请求，正是让我们朝正确方向前进的动力。

准备好试试我们这季度交付的所有东西了吗？
[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp?utm_source=blog&utm_medium=blog_post&utm_campaign=q2-2026-whats-new&utm_content=closing-free-trial)，
首月免费，无需信用卡！

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [billing](https://victoriametrics.com/blog/tags/billing/)
- [roadmap](https://victoriametrics.com/blog/tags/roadmap/)

---

## 总结

**关键结论**

- 为了 帮助用户选择，我们提供了基准数据， 以及 1 周免费 PoC 来给出容量规划建议
- 过去 30 天的日均用量
- SOC 2 任务已完成。 我们 SOC 2 认证所需的全部工作已经完成，现在等待外部评估。一有消息我们会马上分享

**行文脉络**

- Credits：完整看清你的余额
- 一艘更好开的 Cloud 之船
- 其他更新、改进与 bug 修复
- 下一步

*（本段由正文结构与核心要点自动整理。）*
