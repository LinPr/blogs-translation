# 在 Kubernetes Monitoring 中从面板创建告警：一个被忽视的强力功能

> 原文标题：Creating alerts from panels in Kubernetes Monitoring: an overlooked, powerhouse feature
> 原文链接：https://grafana.com/blog/creating-alerts-from-panels-in-kubernetes-monitoring-an-overlooked-powerhouse-feature/
> 发布日期：2024-11-05

---


## 核心要点

- 1. 选一个面板：选择一个符合你需要的面板，无论是追踪资源使用、网络健康还是成本管理
- 2. 创建告警规则：点击面板右上角，选择 New alert rule
- 3. 自定义你的告警：会出现一个已预填好相关查询的模板
- 1. 设置好你的 Kubernetes limits 和/或 requests
- 但当其中某颗隐藏的宝石突然成为全场主角时，会发生什么？

## 导读

作为 Grafana Labs 的产品经理，我学到的一课是：有时最强大的功能会悄悄溜过你的视线，藏面板边上那三个小点里。但当其中某颗隐藏的宝石突然成为全场主角时，会发生什么？（全文分 5 个小节展开。）

---

最近我们在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 里发布了一项新的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 功能——一套告警系统，你可以用它从应用内的面板直接创建告警。它会取出面板背后的查询，让你设置阈值，并在超过阈值时通知你。

简单，对吧？我也这么觉得。事实上，虽然我很高兴看到它，但我并没有多想。毕竟它只是众多功能之一——还有查看已删除对象、监控能耗、网络可观测性等——都嵌在我们的 [Scenes 能力](https://grafana.com/docs/grafana-cloud/whats-new/2024-05-14-scenes-powered-dashboards/?pg=blog&plcmt=body-txt)里。我一开始并没有意识到它的意义。直到我在给我们最大客户之一做的一次现场演示中，正讲到一半。

## 小功能，大潜力

在聊那场令人紧张的演示以及它带来的好处（对他们和我都是）之前，我们先快速看看你怎么从这套告警系统获益。

现在你可以在 Kubernetes Monitoring 应用内某些类型的面板上直接设置告警，让事件管理比以往更顺畅。借助我们预配置的面板——它们突出了关键要点，比如 CPU limit、网络饱和、容器资源建议、功耗、节省成本阈值——你可以轻松监控和管理你的 Kubernetes 基础设施。

### 设置告警的步骤

1. **选一个面板**：选择一个符合你需要的面板，无论是追踪资源使用、网络健康还是成本管理。
2. **创建告警规则**：点击面板右上角，选择 **New alert rule**。
3. **自定义你的告警**：会出现一个已预填好相关查询的模板。接下来只需指定：

   - 阈值（例如 CPU 使用率百分比）
   - Runbook 和接收方

就这些！当阈值被触发时，你的告警系统就会通知对应的人。

### 为什么要用告警？

这些告警帮你主动管理资源。例如它们可以：

- 当成本接近季度预算时通知你的财务团队。
- 就网络饱和或空闲集群成本给你的 DevOps 团队触发告警。

从少量关键告警开始，你就能立刻获得洞察。之后逐步扩展你的告警，以契合公司的最佳实践，并充分优化 Kubernetes 运维。

## 意外的聚光灯

好，回到那场演示。我当时正在给一个顶级客户做展示——这是一家非常关注成本控制的公司。他们希望从云厂商一直到容器层都能获得洞察和告警。你可以想象到场的角色：CFO、财务分析师、云管理员、DevOps 工程师——基本上凡是需要知道「哪里出了岔子」的人都在。

于是，我在那里翻着幻灯片，感觉还不错。然后就到了现场演示环节。如果你做过现场演示，你懂那种感觉——一切可能完美，也可能彻底翻车。

于是我深吸一口气，开始了。

我打开[成本监控视图](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=blog&plcmt=body-txt#:~:text=Kubernetes%20Monitoring%20uses%20an%20OpenCost,infrastructure%20costs%20in%20real%20time.)，展示月度变化，然后很随意地演示了怎么就在这个面板上创建告警。点几下、设个阈值——砰！如果月度成本突然飙升，系统就会通知他们。

## 灵光一闪

突然，整个会议室都热络起来了。我们开始设置更多告警——一个针对下个月的预测，一个针对[利用率不足的节点](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/optimize-resource-usage/?pg=blog&plcmt=body-txt)以节省云开销，还有一个针对[资源配给不足的容器](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/optimize-resource-usage/cpu-throttling/?pg=blog&plcmt=body-txt)。

到这时，兴奋已经肉眼可见。他们现在可以拥有自动化的预算护栏，并有能力通过主动控制支出来省钱。

他们还分享了自家一些新来的开发者如何在[不设 limit 的情况下启动 CPU 密集型容器](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/optimize-resource-usage/container-requests-limits-cpu/?pg=blog&plcmt=body-txt)——这些代价高昂的错误一直从雷达下溜过。于是我们设了一个告警：只要任何容器的 limit 过高、或者更糟——根本没设，它就会大声叫出来。

## 后续影响

会议结束时，每个人都跃跃欲试，准备在自家基础设施上铺开这些告警。我靠回椅背，在脑中回放整个过程。就在那时我意识到——如果我当时没做这次通话呢？如果我没给他们展示这个功能呢？

这个极其有用的工具，藏在面板的一个角落里，很容易被错过。而如果他们没看到它实际运行，它可能永远不会被用出全部潜力。

## 结论（以及你可以学到什么）

那么我从这次经历学到什么？这是我的三大收获：

1. **设置好你的 Kubernetes limits 和/或 requests。** 说真的，这是省钱和避免运维头疼的黄金法则。这是能防止巨额超支和性能不足的一小步。（想了解更多，请看我们为 Kubernetes 博客写的[这篇文章](https://kubernetes.io/blog/2023/11/16/the-case-for-kubernetes-resource-limits/)。）
2. **告警是关键。** 就算你有最花哨的可视化或自定义抓取配置，没有告警，你在主动省钱这件事上可能就错过了关键一环。
3. **多试试新功能！** 有时你以为「只是又一个版本发布」的东西，最后会成为你们团队的*下一个大事件*。给自己时间去探索，去解锁它的全部潜力。

所以下次当你深陷某个产品发布的细节时，请记住：即便是最小、最「被埋起来」的功能，也可能是你平台的隐形英雄。而你？你可能正是那个把它挖出来的人。

下图示意「面板查询 → 告警规则」的复用关系：

```
  ┌──────────────────────────────────────────────────────────┐
  │ Kubernetes Monitoring 应用（Scenes 驱动）                 │
  │                                                          │
  │  ┌────────────────────────────────────┐  ⋮  ← 右上角菜单  │
  │  │  Monthly cluster cost              │      New alert   │
  │  │  ┌──────────────────────────────┐  │      rule        │
  │  │  │  ╱╲    ╱╲                    │  │                  │
  │  │  │ ╱  ╲__╱  ╲___                │  │                  │
  │  │  └──────────────────────────────┘  │                  │
  │  └──────────────┬─────────────────────┘                  │
  └─────────────────┼────────────────────────────────────────┘
                    │ 复制面板背后的查询
                    ▼
  ┌──────────────────────────────────────────────────────────┐
  │ 预填好的 alert rule 模板                                  │
  │   query : 面板同一条 PromQL / OpenCost 查询               │
  │   condition: > 阈值（如 CPU 使用率 80%）                  │
  │   runbook : <链接>                                       │
  │   contact point: 财务 / DevOps                           │
  └─────────────────┬────────────────────────────────────────┘
                    │ 周期性求值
                    ▼
  ┌──────────────────────────────────────────────────────────┐
  │ Grafana Alerting → 通知渠道                               │
  └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这个功能的核心价值是「消除从看板到告警的翻译成本」。以往从面板看到异常，到写出等价告警规则，中间要手工抄一遍查询、再重新组织成 alert rule 的表达式——这一步极易出错，也常常被跳过。代价是：面板查询往往是「给人看」的（带 `$var` 模板变量、按时间范围聚合），而告警需要「对每个对象求值」，所以从面板复制出来的查询常常还需要调整聚合粒度与 `for` 持续时间，不能直接照搬。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 1. 选一个面板：选择一个符合你需要的面板，无论是追踪资源使用、网络健康还是成本管理
- 2. 创建告警规则：点击面板右上角，选择 New alert rule
- 3. 自定义你的告警：会出现一个已预填好相关查询的模板

**行文脉络**

- 小功能，大潜力
- 意外的聚光灯
- 灵光一闪
- 后续影响
- 结论（以及你可以学到什么）

*（本段由正文结构与核心要点自动整理。）*
