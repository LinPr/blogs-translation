# 借助 Grafana Cloud k6 的分布式追踪更快排查失败的性能测试

> 原文标题：Troubleshoot failed performance tests faster with Distributed Tracing in Grafana Cloud k6
> 原文链接：https://grafana.com/blog/troubleshoot-failed-performance-tests-faster-with-distributed-tracing-in-grafana-cloud-k6/
> 发布日期：2023-09-20

---


## 核心要点

- 由此你会发现：在 stressDispatch 场景下、系统负载更高时，请求响应时间显著上升，最大响应时间达到 12 秒
- 最后，通过检查这条具体 trace，你能查明 HTTP GET /dispatch 为何耗时如此之久：下游的 mysql 操作花了 11 秒处理
- 借助 Grafana Cloud k6 的分布式追踪，你可以把性能测试结果与服务端 trace 数据关联起来，以最快的速度调试失败的性能测试 —— 进而主动提升应用可靠性
- 今天，我们很高兴宣布 Grafana Cloud k6 中的分布式追踪正式 GA
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

性能测试对应用可靠性至关重要。它让开发者与工程团队能在问题进入生产环境、影响终端用户体验之前就抓到它们。（全文分 4 个小节展开。）

---

然而，理解性能测试结果并据此行动，一直是个难题。原因在于性能测试产生的黑盒数据与被测系统的内部白盒数据之间存在可见性鸿沟。

今天，我们很高兴宣布 [Grafana Cloud k6 中的分布式追踪](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)正式 GA。这是 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)（我们高可扩展的托管追踪后端，由 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 驱动）与 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)（我们完全托管的性能测试平台，由 [Grafana k6](https://k6.io/) 驱动）的原生集成。借助 Grafana Cloud k6 的分布式追踪，你可以把性能测试结果与服务端 trace 数据关联起来，以最快的速度调试失败的性能测试 —— 进而主动提升应用可靠性。

## 调试失败性能测试的挑战

工程团队常常花大量时间去理解性能测试结果、排查失败的测试。原因往往在于他们对被测系统缺乏完整可见性。

使用传统负载测试方案时，团队做的是黑盒测试 —— 也就是把一些测试用例作为输入，输出高层性能指标。这些指标也许能暴露性能问题，但工程师仍需深入应用与基础设施内部去找并解决根因。这要求他们在多个监控与测试工具之间来回切换，导致 MTTR 偏高。

%3Aquality(90)%2F&w=3840&q=75)

## 用 Grafana Cloud k6 的分布式追踪填补可见性鸿沟

这正是我们构建 [Grafana Cloud k6 分布式追踪](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)的原因。现在，工程团队可以打通黑盒数据与白盒数据之间的缺口，把慢请求与失败性能测试的排查时间压到最低。

Grafana Cloud k6 分布式追踪的工作方式是：当用户运行测试时，k6 自动向发往后端服务的请求中注入追踪元数据。目前我们支持两种主流 propagator：[W3C（OpenTelemetry）](https://opentelemetry.io/)与 [Jaeger](https://www.jaegertracing.io/)。随后追踪数据会与 k6 测试运行数据（例如 test ID、test scenario、test group、http request）关联，让用户理解服务与操作在整次测试运行期间的表现。采集到的追踪数据会被聚合成实时指标，例如调用频次、错误率、分位延迟，帮助用户缩小搜索范围并快速发现异常。

最后，用户可以借助 [exemplar](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=blog&plcmt=body-txt)从指标跳转到具体的 trace 进行根因分析，快速解决问题。

## 分布式追踪与性能测试如何在 Grafana Cloud 中协同

设想你有一个名为 Hot R.O.D. 的出租车服务应用，用户可以叫车前往四个不同地点。为了确保良好的客户体验，你针对这个应用[运行一次 k6 性能测试](https://grafana.com/docs/grafana-cloud/k6/get-started/run-your-first-tests/?pg=blog&plcmt=body-txt)，模拟不同类型的负载，并组合多个请求与场景。

%3Aquality(90)%2F&w=3840&q=75)

你的测试包含一个 `dispatch` 场景：最多 10 个虚拟用户在 1.5 分钟内叫车；随后是一个 `stressDispatch` 场景：最多 50 个虚拟用户在 4.5 分钟内发起请求。

Grafana Cloud k6 会自动展示本次测试的高层性能指标（例如 P95 响应时间、请求速率、失败率），以及按场景组织的具体 HTTP 请求数据集（例如状态码、请求数、响应时间分位数）。由此你会发现：在 `stressDispatch` 场景下、系统负载更高时，请求响应时间显著上升，最大响应时间达到 12 秒。

性能测试结果说明应用在负载下有延迟问题，但由于缺乏对被测系统的可见性，你并不知道延迟究竟是什么造成的。这就是 Grafana Cloud k6 分布式追踪的用武之地。

%3Aquality(90)%2F&w=3840&q=75)

有了 Grafana Cloud k6 分布式追踪，你现在可以直接在 Grafana Cloud k6 中查看并调查 `stressDispatch` 场景下 k6 请求产生的服务端 trace，从而定位根因。这项与 Grafana Cloud Traces 的新集成带来了 **Traces** 标签页，提供系统受测期间产生的所有 span 的汇总视图。你可以快速识别组成分布式系统的各个服务以及它们执行的操作，还能按数量与耗时查看每个操作的聚合表现以及随时间的变化。按耗时对操作排序后，你会发现 `HTTP GET /dispatch` 操作耗时最长，于是搜索范围进一步缩小。

%3Aquality(90)%2F&w=3840&q=75)

进一步地，由于 `HTTP GET /dispatch` 操作的指标图表带有 exemplar（也就是代表单次请求的小绿点），你可以直接点击 **Query with Tempo** 按钮，从聚合数据快速跳转到 Explore 中的具体 trace 深入分析。

%3Aquality(90)%2F&w=3840&q=75)

最后，通过检查这条具体 trace，你能查明 `HTTP GET /dispatch` 为何耗时如此之久：下游的 `mysql` 操作花了 11 秒处理。附加在 `mysql` span 上的事件揭示了更多细节，包括这些消息：「Waiting for lock behind 36 transactions」与「Acquired lock with 34 transactions waiting behind」。

所有这些细节都指向应用延迟的根因：MySQL 中存在锁问题，拖慢了所有上游操作。有了这个洞察，你就可以与团队一起在问题影响客户和营收之前快速修复。

下图示意从测试指标到根因的排查路径：

```
   k6 测试运行
   ┌──────────────┐   注入 W3C / Jaeger traceparent
   │ VU 发起请求  │────────────────────────────────┐
   └──────────────┘                                ▼
                                            ┌──────────────┐
                                            │ 被测服务     │
                                            │  /dispatch   │
                                            └──────┬───────┘
                                                   │ span
   ┌───────────────────────────────────────────────▼──────┐
   │ Grafana Cloud Traces（Tempo）                        │
   │  span: HTTP GET /dispatch  ──▶ mysql（11s，锁等待）  │
   └───────────────────────────┬──────────────────────────┘
                               │ exemplar 跳转
                               ▼
   P95 延迟指标 ──▶ 单条 trace ──▶ span events ──▶ 根因（锁争用）
```

关键在于 k6 会把 trace context 注入每个虚拟用户请求，因此测试侧的「慢」能一路对应到服务端具体某个 span 的耗时。

%3Aquality(90)%2F&w=3840&q=75)

## 开始使用 Grafana Cloud k6 分布式追踪

[Grafana Cloud k6 分布式追踪](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)现已对所有 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 用户 GA，包括我们慷慨的[永久免费版](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)用户。

要开始使用这项集成，只需两步：

1. 把你的服务追踪数据发送到 Grafana Cloud Traces
2. 在你的 Grafana Cloud k6 测试中启用 tracing 功能

完整的实现细节与最佳实践请见[与 Grafana Cloud Traces 集成文档](https://grafana.com/docs/grafana-cloud/k6/analyze-results/integration-with-grafana-cloud-traces/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：exemplar 是 Prometheus 生态中的一种机制：在直方图指标的每个 bucket 上附带一个示例 trace ID，从而把聚合指标与具体请求联系起来。这里它充当了「指标 → trace」的跳板，是打通黑盒与白盒数据的关键一环。注意 k6 侧注入的 trace context 需要服务端 SDK 正确接收与续传，否则 trace 会断在服务入口。

*还不是 Grafana Cloud 用户？[注册免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=distributed-tracing-grafana-cloud-k6-announcement)，每月包含 500 k6 虚拟用户小时（VUh）与 50GB traces，或者[联系我们](https://grafana.com/contact?about=k6&pg=blog&plcmt=distributed-tracing-grafana-cloud-k6-announcement)。*

---

## 总结

**关键结论**

- 由此你会发现：在 stressDispatch 场景下、系统负载更高时，请求响应时间显著上升，最大响应时间达到 12 秒
- 最后，通过检查这条具体 trace，你能查明 HTTP GET /dispatch 为何耗时如此之久：下游的 mysql 操作花了 11 秒处理
- 借助 Grafana Cloud k6 的分布式追踪，你可以把性能测试结果与服务端 trace 数据关联起来，以最快的速度调试失败的性能测试 —— 进而主动提升应用可靠性

**行文脉络**

- 调试失败性能测试的挑战
- 用 Grafana Cloud k6 的分布式追踪填补可见性鸿沟
- 分布式追踪与性能测试如何在 Grafana Cloud 中协同
- 开始使用 Grafana Cloud k6 分布式追踪

*（本段由正文结构与核心要点自动整理。）*
