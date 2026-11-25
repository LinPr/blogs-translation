# Grafana Cloud Synthetic Monitoring 的演进：新功能、定价更新及更多

> 原文标题：The evolution of Grafana Cloud Synthetic Monitoring: new features, pricing updates, and more
> 原文链接：https://grafana.com/blog/the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more/
> 发布日期：2024-12-03

---


## 核心要点

- 除非你需要高频监控，否则从每分钟一次改成每五分钟一次可降低成本 80%，而保真度损失很小
- 例如，从六个探针减到三个，成本可降低约 50%，影响很小
- 3. 减少探针位置：对大多数用例，我们建议使用三个公共探针
- 仅靠 blackbox exporter 无法提供这种能力，但用 Grafana k6 可以
- 2. 降低执行频率：最省事也最有效的省钱方式是降低 check 执行频率

## 导读

2024 年即将结束，正是回顾 Grafana Cloud 这一年如何演进的好时机——而合成监控（synthetic monitoring）恰恰是我们投入重点最多的领域之一。（全文分 3 个小节展开。）

---

5 月，我们推出了[全新改版的 Grafana Cloud Synthetic Monitoring](https://grafana.com/blog/2024/05/01/grafana-cloud-synthetic-monitoring-all-the-latest-features/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text)，总体目标是让你的监控流程不仅更高效，而且更有影响力。[Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text) 现在能让你模拟哪怕最复杂的事务与用户旅程，从而确保应用获得尽可能好的终端用户体验。

但我们没有止步于此。此后我们又做了许多更新，继续推进 Synthetic Monitoring 的演进，帮你从产品中获得更多价值。

如果你错过了，下面是亮点回顾。

## Synthetic Monitoring：由 Grafana k6 驱动，比以往更好

从一开始，Synthetic Monitoring 就用 [Prometheus blackbox exporter](https://github.com/prometheus/blackbox_exporter) 在协议层面做测试。这对健康与正常运行时间监控很有效，但没有覆盖合成监控的全部用例。

为确保系统可靠性，如今的工程团队需要监控并校验终端用户旅程中日益复杂的步骤序列。仅靠 blackbox exporter 无法提供这种能力，但用 [Grafana k6](https://grafana.com/oss/k6/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text) 可以。

k6 性能测试平台具备一些非常适合合成监控用例的能力，包括：

- 用 Go 编写的高性能 JavaScript 引擎
- 为模拟和测试真实应用流量而设计的脚本 API
- 对 HTTP、WebSockets 和 gRPC 的协议支持
- 内置指标，并可以添加自定义指标与日志以协助排障

正因如此，我们今年早些时候把 k6 集成进了 Synthetic Monitoring 架构——这一动作带来了如今可用的两种新 check 类型。

### MultiHTTP 与 k6 脚本化 check

HTTP check 一直是 Grafana Cloud Synthetic Monitoring 的核心功能，让用户可以测试某个 HTTP endpoint 来衡量正常运行时间与延迟。这些单次 HTTP check 是对网站做基础健康检查、或监控特定 API endpoint 响应时间的有效方式。

然而在许多情况下，测试场景变得更复杂了。例如可能需要校验多步骤的 API 交互，或确保数据在应用的各个部分之间正确流转。这正是我们两种新 check 类型——multiHTTP 与 k6 脚本化 check——要解决的场景。

1. **[MultiHTTP check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/multihttp/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text)**：让你在单个 check 中测试多个 URL，同时测量正常运行时间与响应延迟。底层会生成一个 k6 脚本，因此你不必写代码。
2. **[k6 脚本化 check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text)**：让你用 JavaScript 定义工作流测试，借助 [k6 API](https://grafana.com/docs/k6/latest/javascript-api/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text) 高效编写测试，强大且灵活。

额外好处：你可以在开发生命周期的其他环节复用这些 k6 脚本，团队因此无需维护多套测试场景。例如，同一个用于 Synthetic Monitoring 的脚本，开发者可以在 CI pipeline 里用来做回归测试。

两种新 check 类型与原有 HTTP check 的能力对比如下：

```
┌──────────────────┬─────────────┬──────────────────┬──────────────────┐
│ check 类型       │ 底层实现    │ 能否跨多个请求   │ 是否需写代码     │
├──────────────────┼─────────────┼──────────────────┼──────────────────┤
│ HTTP             │ blackbox    │ 单次请求         │ 否               │
│                  │ exporter    │                  │                  │
│ MultiHTTP        │ 生成 k6 脚本│ 多 URL / 多步骤  │ 否（UI 配置）    │
│ k6 scripted      │ 你的 JS 脚本│ 任意（含浏览器） │ 是（k6 API）     │
└──────────────────┴─────────────┴──────────────────┴──────────────────┘
                        同一份 k6 脚本可在 CI 中复用 → 无需维护两套场景
```

## 精简的 UI

我们也对 Synthetic Monitoring 的 UI 做了迭代改动，其中很多你可能已经注意到。我们希望让设置和理解运行中的 check 变得轻松，因此改进了 check 创建流程、更新了探针（probe）列表，并让 check 的 dashboard 更以错误为驱动。

我们把应用内的 check 创建流程压缩成五个简单步骤，如截图所示。

## Synthetic Monitoring 的新定价

在这些增强之外，我们还更新了 Grafana Cloud Synthetic Monitoring 的定价模型。

Synthetic Monitoring 已从基于遥测的定价模型转为基于执行的模型。这意味着定价现在基于你的 check 每月运行的执行次数（executions）。

这一变化反映了我们对产品本身的投入、以及为客户提供的价值，也与市场上其他 Synthetic Monitoring 产品的定价方式一致。

*注：「一次执行」定义为合成 check 运行一分钟乘以所用位置（location）数量。我们的 Cloud 免费层每月包含 10 万次执行。*

### 优化你的 Synthetic Monitoring 支出

如果你是受此次定价变化影响的现有客户，我们过去几个月已通过邮件联系过你。请查收邮箱并联系客户支持，我们可以带你梳理这些变化并帮你优化支出。

我们也建议你按下述几点评估你的 Synthetic Monitoring 配置以降低成本：

1. **审视用量**：你可以在 [Billing and Usage dashboard](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text#billing-and-usage-dashboard) 的 Synthetic Monitoring Usage Details 面板查看用量。你还可以从 Billing and Usage dashboard 上展示的面板配置[用量告警](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/set-up-usage-alerts/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text)，在活动超出预期水平时通知你的团队。
2. **降低执行频率**：最省事也最有效的省钱方式是降低 check 执行频率。除非你需要高频监控，否则从每分钟一次改成每五分钟一次可降低成本 80%，而保真度损失很小。
3. **减少探针位置**：对大多数用例，我们建议使用三个[公共探针](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text)。如果你用的探针超过三个，应当有独特的用例来支撑这个需求——否则可以减少探针数量来降本。例如，从六个探针减到三个，成本可降低约 50%，影响很小。

想了解更多这些以及其他优化技巧，请参阅我们的[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/synthetic-monitoring-costs/?pg=the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more&plcmt=in-text)。

我们期待听到你的反馈，也期待 Synthetic Monitoring 在 2025 年继续演进。

> 💡 **译注**：从「基于遥测」改为「基于执行」这个定价变化，实际影响要按公式算：成本 ∝ 频率 × 位置数 × check 数。所以文中的三条建议正好对应公式里的三个因子，其中第 2 条的杠杆最大——频率从 1 分钟改到 5 分钟是 5 倍差距（-80%），而探针从 6 个减到 3 个是 2 倍（-50%）。值得注意的是文中说「保真度损失很小」：合成监控本质是抽样探测，1 分钟与 5 分钟的差别更多体现在故障发现延迟（MTTD）上，而非能否发现故障。如果你的 SLO 对分钟级中断敏感，那就该保留高频；否则降频是纯赚。

*想了解 Grafana Cloud？[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)* *即可获得永久免费层。*

---

## 总结

**关键结论**

- 除非你需要高频监控，否则从每分钟一次改成每五分钟一次可降低成本 80%，而保真度损失很小
- 例如，从六个探针减到三个，成本可降低约 50%，影响很小
- 3. 减少探针位置：对大多数用例，我们建议使用三个公共探针

**行文脉络**

- Synthetic Monitoring：由 Grafana k6 驱动，比以往更好
- 精简的 UI
- Synthetic Monitoring 的新定价

*（本段由正文结构与核心要点自动整理。）*
