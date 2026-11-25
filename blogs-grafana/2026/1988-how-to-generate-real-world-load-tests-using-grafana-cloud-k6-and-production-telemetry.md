# 如何用 Grafana Cloud k6 与生产遥测生成真实世界的负载测试

> 原文标题：How to generate real-world load tests using Grafana Cloud k6 and production telemetry
> 原文链接：https://grafana.com/blog/how-to-generate-real-world-load-tests-using-grafana-cloud-k6-and-production-telemetry/
> 发布日期：2026-06-03

---


## 核心要点

- 你选 100 个虚拟用户，因为这个数字听起来合理
- 你把爬坡设为 30 秒，因为教程里就是这么演示的
- 你把阈值设成 500ms，因为这感觉像个好目标
- 不是猜的，也不只是平均值的 2 倍，而是你的系统实际扛过（或需要扛住）的真实峰值
- 它返回什么（比如 280ms），那就是你的阈值

## 导读

你选 100 个虚拟用户，因为这个数字听起来合理；你把爬坡设为 30 秒，因为教程里就是这么演示的；你把阈值设成 500ms，因为这感觉像个好目标。全文分 3 个小节展开。

---

对许多开发团队来说，负载测试始于一堆假设。

你选 100 个虚拟用户，因为这个数字听起来合理。你把爬坡设为 30 秒，因为教程里就是这么演示的。你把阈值设成 500ms，因为这感觉像个好目标。测试通过了，你发布了版本，然后生产环境在周二傍晚 6 点崩了——因为你的合成负载从来没有接近真实用户与应用交互的方式。

好消息是：如果你在跑 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-generate-real-world-load-tests-using-grafana-cloud-k6-and-production-telemetry&plcmt=in-text)，你手里已经有跑真实负载测试所需的数据。你的 dashboard 记录了用户行为，包括请求速率、延迟分布以及随时间变化的流量模式。信号早就在那里了；你只需要把它接到你的测试配置上。

用生产遥测来塑造测试，会让结果有意义得多。你不是在对照一个假想的工作负载做验证，而是在对照你系统已经经历过的模式做测试，从而得到更可靠的基线、更好的阈值，以及生产环境中更少的意外。

本文将演示如何做到这一点：从 Grafana Cloud 拉取真实遥测信号，并把它们翻译成一个反映生产环境（而不是假设）的 [Grafana Cloud k6](https://grafana.com/products/cloud/performance-load-testing-k6/?pg=how-to-generate-real-world-load-tests-using-grafana-cloud-k6-and-production-telemetry&plcmt=in-text) 测试场景。

## VU 数量不是唯一的起点

[虚拟用户（VU）](https://grafana.com/docs/k6/latest/reference/glossary/?pg=how-to-generate-real-world-load-tests-using-grafana-cloud-k6-and-production-telemetry&plcmt=in-text#virtual-user)数量是 Grafana Cloud k6（由 k6 OSS 驱动的全托管性能测试平台）运行测试的重要部分。然而，VU 数量并不总该是你最先拨动的杠杆。当你的目标是测试某个服务在**已知请求速率**下的行为时，arrival-rate executor 能更直接地表达这个意图。

你可能真正关心的是*到达率*，即你的系统每秒处理多少请求。VU 数量是到达率与响应时间的副产物。如果你的 p95 延迟翻倍，要维持同样吞吐你就需要两倍的 VU。从 VU 出发，你调的是错误的变量。

这个区别往往归结为 API 测试 vs. 网站测试。模拟一批"真实用户"——包括他们的动作、停顿，以及这些如何转换为后端容量——与模拟 API endpoint 上的一定量吞吐，通常是两回事。虽然底层测试最终是相似的，但你如何推导这些流量水平，取决于你手头是什么类型的遥测数据。例如，分析和模拟完整用户会话更贴近 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=how-to-generate-real-world-load-tests-using-grafana-cloud-k6-and-production-telemetry&plcmt=in-text)，而下面描述的 metrics 则聚焦于推导你 API endpoint 的流量水平。

k6 有两种 executor 类型，直接对应真实流量如何运作：

- `constant-arrival-rate`：每秒固定次数的迭代，不管每次迭代花多久。当你想保持稳定请求速率并观察该压力下的延迟变化时使用它。
- `ramping-arrival-rate`：到达率随时间按你定义的 stage 变化。当你的流量有形状时使用它：早晨爬坡、傍晚高峰、中午低谷。

这两者都需要真实数字才有用。下面讲怎么拿到它们。

## **第 1 步：找出你真实的请求速率**

打开 Grafana Cloud，对你的 [Prometheus](https://prometheus.io/) 或 [Mimir](https://grafana.com/oss/mimir/?pg=how-to-generate-real-world-load-tests-using-grafana-cloud-k6-and-production-telemetry&plcmt=in-text) 数据源运行这条查询。把服务名换进去：


```
sum(rate(http_server_requests_total{app="leaderboard-api"}[$__rate_interval]))
```

在一个有代表性的窗口上看这个值。一整周比单独一天更好。你要看两件事：

1. **你的基线速率**，正常运行时（每秒请求数）
2. **你的峰值速率**，即你实际见过的最高持续负载

那个峰值数字就是你的负载测试目标。不是猜的，也不只是平均值的 2 倍，而是你的系统实际扛过（或需要扛住）的真实峰值。

如果你的基线是 120 req/s、峰值是 340 req/s，你现在就有了可用的真实数字。

## **第 2 步：取得你的延迟基线**

这会变成你的阈值。运行这条查询，取得正常生产负载下的 p95 延迟：


```
histogram_quantile(
 0.95,
 sum(rate(http_server_request_duration_seconds_bucket{app="leaderboard-api"}[5m])) by (le)
)
```

这个值会成为你 Grafana Cloud k6 脚本中的检查项，例如：`http_req_duration: ["p(95)<280"]`。

它返回什么（比如 280ms），那就是你的阈值。如果负载测试把 p95 推高到 280ms 以上，测试就应该失败。

顺便也把 p99 拉出来。p95 与 p99 之间的差距会告诉你一些关于尾延迟行为的信息，这在负载下会变得重要。

下图示意"从遥测到测试配置"的映射关系：

```
   生产遥测（Grafana Cloud 已有）             k6 测试配置
   ┌──────────────────────────────┐        ┌──────────────────────────┐
   │ sum(rate(                    │        │ 目标到达率               │
   │   http_server_requests_total │───────▶│ · baseline ≈ 120 req/s   │
   │   [$__rate_interval]))       │        │ · peak     ≈ 340 req/s   │
   │ 取一周窗口 → 基线 + 峰值     │        │ executor:               │
   └──────────────────────────────┘        │  constant-arrival-rate   │
                                           │  或 ramping-arrival-rate │
   ┌──────────────────────────────┐        ├──────────────────────────┤
   │ histogram_quantile(0.95,     │───────▶│ 阈值                     │
   │   ..._bucket[5m]) by (le)    │        │  thresholds:             │
   │ 顺便取 p99 看尾部行为        │        │  http_req_duration:      │
   └──────────────────────────────┘        │   ["p(95)<280"]          │
                                           └──────────────────────────┘

   ⚠ 反模式：先定 VU 数再测
      VU = f(到达率, 响应时间) —— p95 翻倍则同吞吐需 2x VU
```

> 💡 **译注**：这篇最有价值的是那个看似常识但常被搞反的因果关系：**VU 数是结果，不是输入**。文中一句话说透了："如果你的 p95 延迟翻倍，要维持同样吞吐你就需要两倍的 VU"——也就是说用固定 VU 数去压测，系统越慢你压出的实际流量反而越小，测试变成"系统越差压力越轻"的荒谬局面，这正是用 VU 做起点最致命的缺陷。`constant-arrival-rate` 反过来锁住"每秒多少次请求"，让延迟的变化纯粹体现在测量结果里，而不污染输入。第二个要点是"峰值而非平均值 ×2"：文中强调用**实际已扛过的最高持续负载**作为目标（120 → 340 req/s 的例子），因为 p99 事故往往就发生在峰值附近，用平均值乘以一个拍脑袋的系数测不出真实风险。第三点是阈值的来源：`p(95)<280` 这个 280 不是猜的，是从生产 p95 的历史值取来的——这让"测试通过"有了明确的业务含义（不比平时更差），而不是一个感觉合理的数字。那个提醒"顺便拉 p99"也很关键：p95 与 p99 的差距（尾部有多肥）决定了系统在高负载下的崩溃方式，差距大的系统往往不是慢慢劣化而是突然雪崩。

---

## 总结

**关键结论**

- 你选 100 个虚拟用户，因为这个数字听起来合理
- 你把爬坡设为 30 秒，因为教程里就是这么演示的
- 你把阈值设成 500ms，因为这感觉像个好目标

**行文脉络**

- VU 数量不是唯一的起点
- **第 1 步：找出你真实的请求速率**
- **第 2 步：取得你的延迟基线**

*（本段由正文结构与核心要点自动整理。）*
