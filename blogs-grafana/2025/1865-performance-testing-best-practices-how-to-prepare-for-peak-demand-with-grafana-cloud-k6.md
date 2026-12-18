# 性能测试最佳实践：如何用 Grafana Cloud k6 为流量高峰做好准备

> 原文标题：Performance testing best practices: How to prepare for peak demand with Grafana Cloud k6
> 原文链接：https://grafana.com/blog/performance-testing-best-practices-how-to-prepare-for-peak-demand-with-grafana-cloud-k6/
> 发布日期：2025-11-12

---


## 核心要点

- "我们覆盖 17 个国家，而在每个国家内部，我们又横跨另外 15 个不同时区
- 为了降低脚本编写的难度，我们推出了 k6 Studio，这是一个开源桌面应用，可以通过可视化界面快速、轻松地创建 k6 测试脚本
- 对 Just Eat Takeaway.com 的站点可靠性团队而言，能够推行更灵活、更主动的性能测试策略，是使用 Grafana Cloud k6 的一大优势
- 确定要测的流程之后，下一步就是编写 k6 脚本
- 黑色星期五、产品发布、大促这类事件，会给支撑公司 Web 应用的软件与基础设施系统带来巨大压力

## 导读

对许多组织来说，客户活动量激增的时期一点也不轻松。黑色星期五、产品发布、大促这类事件，会给支撑公司 Web 应用的软件与基础设施系统带来巨大压力。如果不做主动的性能测试，这些时刻很快就会变成糟糕的用户体验和收入损失。（全文分 2 个小节展开。）

---

为了应对这些峰值负载，像 Just Eat Takeaway.com 这样的公司——一家总部位于阿姆斯特丹的领先在线外卖公司，运营着 Just Eat、Takeaway.com、Lieferando 和 SkipTheDishes 等知名品牌——会使用 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=performance-testing-best-practices-how-to-prepare-for-peak-demand-with-grafana-cloud-k6&plcmt=in-text)，这是由 Grafana k6 OSS 驱动的全托管性能测试平台。

> *还没在 Grafana Cloud 里试过性能测试？* *[立即注册](https://grafana.com/auth/sign-up/create-user?src=k6io&redirectPath=k6&pg=blog&plcmt=body-txt)* *，今天就能获得免费账号。*

"仅 2024 年一年，我们就处理了超过 5 亿笔订单，"Just Eat Takeaway.com 的高级站点可靠性工程师 Christopher Orchard 在 [ObservabilityCON 2025](https://grafana.com/events/observabilitycon/agenda/2025/just-eat-takeaway-load-testing-grafana-cloud-k6/?pg=performance-testing-best-practices-how-to-prepare-for-peak-demand-with-grafana-cloud-k6&plcmt=in-text) 上说。"我们覆盖 17 个国家，而在每个国家内部，我们又横跨另外 15 个不同时区。所以一整天里我们都在处理成千上万笔订单。可用性对我们至关重要，确保全天都能扛住峰值负载是头等大事。"

在这篇博客中，我会分享用 Grafana Cloud 做性能测试的五个最佳实践，帮你验证系统在负载下的可靠性并建立信心。*剧透：核心就是尽早测、经常测。*

下图示意这类性能测试在交付流程中的位置：

```
   开发           CI/CD              Grafana Cloud k6        观测
  ┌──────┐      ┌──────────┐       ┌────────────────┐    ┌──────────┐
  │ 代码 │─────▶│ 构建/部署│──────▶│ 负载 / 峰值测试 │───▶│ Grafana  │
  │ 变更 │      │ 流水线   │       │ · scheduled    │    │ 仪表盘   │
  └──────┘      └──────────┘       │ · on-demand    │    └──────────┘
                                   └────────────────┘
                                        ▲
                                        │ 越早执行（shift left）
                                        │ 修复成本越低
```

把测试左移，让问题在改动还"热"的时候就暴露出来，而不是等到大促前夜才发现。

## 1. 提前充分准备

和任何形式的测试一样，为测试跑完整个周期留出充足时间很重要。更关键的是，还要把"解决发现的问题并验证修复"所需的时间计入 contingency 规划。考虑到性能问题可能以各种方式显现，估算修复所需时间并不是精确科学。正因如此，尽早测试才格外重要。

"这对我们来说是关键，"Orchard 说。"我们要尽可能左移（shift left），尽可能早地发现问题。"

除了争取更多时间之外，尽早测试也意味着相关代码在负责人脑子里还是新鲜的。而且在这个阶段，还没有其他组件依赖它，改动起来通常也更容易。

对 Just Eat Takeaway.com 的站点可靠性团队而言，能够推行更灵活、更主动的性能测试策略，是使用 Grafana Cloud k6 的一大优势。

"团队可以跑定时测试，持续获得应用在自身变更以及平台层面变更下表现的反馈；团队也可以跑按需测试，"Orchard 说。"如果他们做了改动需要验证性能，直接跑就行。"

## 2. 优先覆盖最关键的 user journey

取决于应用的性质，用户可能走不同的路径或工作流，把所有路径都测一遍往往不现实。做测试时，尤其是针对高流量事件，应优先覆盖业务关键的用户流程，例如那些直接影响收入的流程。

举例来说，在电商场景中，最明显的一个就是购物车结算。如果用户在结算过程中需要注册或登录已有账号，这部分功能也应被视为高优先级。

如果你刚开始做性能测试，有几类测试的前期投入并不大。即便最简单的测试——例如对首页发 GET 请求——也能帮助发现意料之外的问题。即使这些测试没有完全模拟真实用户产生的流量，你仍然可以把它们产出的指标当作基准数据点，用来和后续更复杂的测试做对比。

确定要测的流程之后，下一步就是[编写 k6 脚本](https://grafana.com/docs/k6/latest/get-started/write-your-first-test/?pg=blog&plcmt=body-txt)。对有些团队来说，这是性能测试过程中比较难的一环，因为你实际上是在逆向还原可能极其复杂的 HTTP 交互。在我多年写脚本、跑负载测试的经历中，我注意到脚本编写难度与服务端性能之间常常存在相关性：如果脚本本身很复杂，服务端在处理同样复杂度时吃力的风险也更高。

为了降低脚本编写的难度，我们推出了 **[k6 Studio](https://grafana.com/blog/2025/03/20/an-open-source-app-for-easily-building-performance-tests-grafana-k6-studio-is-generally-available/?pg=performance-testing-best-practices-how-to-prepare-for-peak-demand-with-grafana-cloud-k6&plcmt=in-text)**，这是一个开源桌面应用，可以通过可视化界面快速、轻松地创建 k6 测试脚本。

> 💡 **译注**：k6 Studio 通过录制浏览器操作来生成 k6 脚本（基于 HAR/浏览器事件），把原本需要手工搓 HTTP 请求与关联逻辑的工作转成"点一点"，但它生成的脚本通常仍需人工校正（动态参数、鉴权 token、断言等）。

---

## 总结

**关键结论**

- "我们覆盖 17 个国家，而在每个国家内部，我们又横跨另外 15 个不同时区
- 为了降低脚本编写的难度，我们推出了 k6 Studio，这是一个开源桌面应用，可以通过可视化界面快速、轻松地创建 k6 测试脚本
- 对 Just Eat Takeaway.com 的站点可靠性团队而言，能够推行更灵活、更主动的性能测试策略，是使用 Grafana Cloud k6 的一大优势

**行文脉络**

- 1. 提前充分准备
- 2. 优先覆盖最关键的 user journey

*（本段由正文结构与核心要点自动整理。）*
