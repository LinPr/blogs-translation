# 如何把性能测试与持续 profiling 结合起来，获得更深入的应用洞察

> 原文标题：How to integrate performance testing and continuous profiling for deeper application insights
> 原文链接：https://grafana.com/blog/how-to-integrate-performance-testing-and-continuous-profiling-for-deeper-application-insights/
> 发布日期：2025-01-31

---


## 核心要点

- 现在，有了这项新集成，你可以运行 Grafana Cloud k6 性能测试来模拟峰值流量，并在问题于更关键时刻真正发生之前，找出代码中可能成为瓶颈的部分
- k6 每次请求都会带上标识测试场景与运行 ID 的 header，middleware 把它们转成 profile label，于是同一份 CPU 火焰图就能按测试维度切片
- 1. 在 Grafana Cloud k6 中运行测试： 定义场景与 ramp-up 阶段，模拟真实流量模式
- 2. 用 middleware 打标注： 我们的 SDK 会自动给 profiling 数据打上相关测试详情
- 这只是两个较常用的例子，实际上你可以添加任意 k6 元数据以便后续分析

## 导读

性能测试的一个关键目标，是确保应用在各种负载水平下都能表现良好。虽然这很关键，但这些测试往往是在对"系统在测试中*为什么*表现成这样"几乎毫无洞察的情况下进行的。Metrics、logs 与 traces 也许能说明一部分情况，却可能错过更深层的细节。（全文分 4 个小节展开。）

---

这正是持续 profiling（continuous profiling）的用武之地。Profiling 提供了无与伦比的可见性，让你看清代码在负载下的行为，精确定位 CPU 瓶颈、内存泄漏与低效的函数调用。没有它，你基本上就是在盲跑测试，寄希望于好运。

与此同时，shift left 是一种在开发生命周期更早阶段（而不是等到生产环境）解决问题的实践。通过在 CI/CD pipeline 中自动把性能测试与持续 profiling 能力结合起来，你恰好可以做到这一点：在性能回退影响用户之前就抓住它。

这就是为什么我们很高兴宣布一项新的集成，让你可以轻松连接 **[Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)**（由 Grafana k6 驱动的全托管性能测试平台）与 **[Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=how-to-integrate-performance-testing-and-continuous-profiling-for-deeper-application-insights&plcmt=in-text)**（由 Grafana Pyroscope 驱动的托管持续 profiling 工具）。借助这项集成，你能对负载下的性能获得更细致、更全面的认识。

我们的 middleware 包已内置在许多 SDK 中，会用性能测试 label 标注 profiling 数据，提供额外的清晰度与上下文。我们来仔细看看。

## 性能测试示例

性能测试——具体来说，是一类称为[负载测试（load testing）](https://grafana.com/load-testing/?pg=how-to-integrate-performance-testing-and-continuous-profiling-for-deeper-application-insights&plcmt=in-text)的性能测试——帮助组织确保系统能够处理预期工作负载，同时保持高质量的用户体验。这类测试可以覆盖很广的用例范围，以下是团队可能会测试的一些常见应用场景：

- **重大直播活动前的流媒体平台：** 确保那场大赛不会压垮你的服务器。
- **黑色星期五前的电商站点：** 让结算页面保持快速、无瑕。
- **游戏发布：** 为数百万人同时登录做好准备。

性能测试必不可少，但它只是战斗的一半。没有 profiling，你就缺少了说明"应用为何吃力"的深层洞察。

## 为什么要把性能测试与 profiling 结合

把性能测试数据与 profiling 数据结合，可以让你：

**1. 在上下文中理解代码性能：** 当 Grafana Cloud k6 发送带标注的测试数据时，Pyroscope 客户端插桩会为你的 profiling 数据添加 label。这意味着你可以把具体测试场景与 CPU 瓶颈、内存尖峰或低效函数调用关联起来。

**2. 为 CI/CD 建立信心：** 通过 shift left 并把上述实践纳入 CI/CD pipeline，你不只是在测试功能，而是在度量代码改动的真实影响。这对应用与预算都有好处，因为你在开发生命周期更早阶段发现低效，让 CI 运行尽可能高效。

**3. 保护终端用户：** 在峰值条件下，应用性能不只是速度问题，更是用户信任问题。通过把性能测试与性能数据关联起来，你能确保应用无论负载如何都提供出色体验。

## 这项集成如何工作

这项集成的关键机制在于：持续 profiling 可以基于 HTTP header 动态添加与移除 label。当 k6 向一个启用了持续 profiling 插桩的应用发送请求时，middleware 会把 k6 请求的 header 作为 profile 的 label 应用上去，随后可通过 Grafana Cloud k6 *或* Cloud Profiles UI 查询与分析。

下图示意这一链路：

```
  ┌──────────────────┐    HTTP 请求 + header    ┌────────────────────────┐
  │ Grafana Cloud k6 │─────────────────────────▶│ 被测应用               │
  │  (test run)      │  X-Pyroscope-* / k6 元数据│ ┌────────────────────┐ │
  └──────────────────┘                          │ │ Pyroscope SDK      │ │
                                                │ │ + middleware       │ │
                                                │ └─────────┬──────────┘ │
                                                └───────────┼────────────┘
                                                            │ profiles
                                                            │ (带 k6 label)
                                                            ▼
                                                ┌────────────────────────┐
                                                │ Grafana Cloud Profiles │
                                                │ 按 scenario / run id   │
                                                │ 过滤与对比             │
                                                └────────────────────────┘
```

k6 每次请求都会带上标识测试场景与运行 ID 的 header，middleware 把它们转成 profile label，于是同一份 CPU 火焰图就能按测试维度切片。

以下是步骤拆解：

1. **在 Grafana Cloud k6 中运行测试：** 定义场景与 ramp-up 阶段，模拟真实流量模式。
2. **用 middleware 打标注：** 我们的 SDK 会自动给 profiling 数据打上相关测试详情。
3. **在 Grafana Cloud 中可视化：** 用 Grafana Cloud k6 UI 查看与测试指标并排的 profiling 数据，并链回 Grafana Cloud Profiles 做更深分析。

![](https://grafana.com/media/blog/2025/01/k6-pyroscope/k6-pyroscope-ui.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 一个简短示例：为黑色星期五做准备

我们看到很多电商公司在黑色星期五之前做性能测试，主动为流量洪峰做准备，效果很好。

现在，有了这项新集成，你可以运行 Grafana Cloud k6 性能测试来模拟峰值流量，并在问题于更关键时刻真正发生之前，找出代码中可能成为瓶颈的部分。

有了这些洞察，你就能优化代码，确保在一年中最繁忙的购物日交易顺畅。

**Step 1**：使用 [Grafana Pyroscope 包](https://grafana.com/docs/k6/latest/javascript-api/jslib/http-instrumentation-pyroscope/client/?pg=how-to-integrate-performance-testing-and-continuous-profiling-for-deeper-application-insights&plcmt=in-text)在 Grafana Cloud k6 中运行测试。

![](https://grafana.com/media/blog/2025/01/k6-pyroscope/k6-pyroscope-step1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

**Step 2**：在你的应用中应用 [Pyroscope k6 middleware](https://github.com/grafana/pyroscope/blob/main/examples/language-sdk-instrumentation/golang-push/rideshare-k6/main.go#L79)。

**Step 3**：在 Grafana Cloud 中可视化结果。安排并对比测试运行，然后在 Grafana Cloud k6 或 Cloud Profiles UI 中查看数据。

![](https://grafana.com/media/blog/2025/01/k6-pyroscope/k6-pyroscope-step3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

注意 k6 相关元数据（例如 `k6_scenario` 与 `k6_test_run_id`）是如何作为 label 添加到 profile 上的。这只是两个较常用的例子，实际上你可以添加*任意* k6 元数据以便后续分析。

你也可以在 [Explore Profiles](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/profiles/?pg=how-to-integrate-performance-testing-and-continuous-profiling-for-deeper-application-insights&plcmt=in-text)或 Grafana Cloud k6 中查看两次测试运行之间的差异。

![](https://grafana.com/media/blog/2025/01/k6-pyroscope/k6-pyroscope-diff.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这样你就能密切关注测试性能，并与之前的测试运行对比，看看性能随时间如何变化。

> 💡 **译注**：持续 profiling 采样的是调用栈（stack trace），不是逐行代码。所以"对比两次测试"实际是对比两段采样窗口内各函数的 CPU/内存占比，变化显著的函数往往就是本次改动引入的热点。

## 今天就把 profile 与你的性能测试关联起来！

为性能测试加上 profiling 至关重要。Shift left 不只是一个流行词——它是一项最佳实践，为团队节省时间、金钱与资源。它让你的组织从"测试勉强通过"走向"在*任何*负载下都交付出色性能"。

想进一步了解如何连接 Grafana Cloud k6 与 Grafana Cloud Profiles，请参阅我们的[技术文档](https://grafana.com/docs/k6/latest/javascript-api/jslib/http-instrumentation-pyroscope/?pg=how-to-integrate-performance-testing-and-continuous-profiling-for-deeper-application-insights&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手持续 profiling、metrics、logs、traces 与 Dashboard 最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 现在，有了这项新集成，你可以运行 Grafana Cloud k6 性能测试来模拟峰值流量，并在问题于更关键时刻真正发生之前，找出代码中可能成为瓶颈的部分
- k6 每次请求都会带上标识测试场景与运行 ID 的 header，middleware 把它们转成 profile label，于是同一份 CPU 火焰图就能按测试维度切片
- 1. 在 Grafana Cloud k6 中运行测试： 定义场景与 ramp-up 阶段，模拟真实流量模式

**行文脉络**

- 性能测试示例
- 为什么要把性能测试与 profiling 结合
- 这项集成如何工作
- 今天就把 profile 与你的性能测试关联起来！

*（本段由正文结构与核心要点自动整理。）*
