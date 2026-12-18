# Grafana 与 Grafana Enterprise 的 ARMv6 / ARMv7 更新将暂时暂停

> 原文标题：Grafana and Grafana Enterprise updates for ARMv6 and ARMv7 will be temporarily paused
> 原文链接：https://grafana.com/blog/grafana-and-grafana-enterprise-updates-for-armv6-and-armv7-will-be-temporarily-paused/
> 发布日期：2023-09-30

---


## 核心要点

- 四月时，由于该问题，我们决定停止分发 Grafana Agent 的 32 位 ARM 构建
- 在此期间，你仍然可以使用我们的 Grafana 下载页面上提供的最新 ARMv6 与 ARMv7 构建
- 由于 Go 编译器中一个 ARM 相关的 bug，我们将暂时停止分发任何新的 32 位 ARM 版本 Grafana 或 Grafana Enterprise，直至另行通知
- 九月初，这个 Go 编译器 bug 开始影响 Grafana 构建 —— 我们在为 ARMv6 与 ARMv7 构建 Grafana 时开始注意到 CI 失败
- 该 Go 编译器 bug 于今年二月被引入

## 导读

由于 Go 编译器中一个 ARM 相关的 bug，我们将暂时停止分发任何新的 32 位 ARM 版本 Grafana 或 Grafana Enterprise，直至另行通知。我们已将该 bug 上报给 Go 团队，并正与他们合作尽快解决。我们同时也在研究可以在我们这一侧实施的替代方案。本文将随进展持续更新。

---

该 [Go 编译器 bug](https://github.com/golang/go/issues/58425) 于今年二月被引入。四月时，由于该问题，我们决定[停止分发 Grafana Agent](https://github.com/grafana/agent/pull/3490) 的 32 位 ARM 构建。九月初，这个 Go 编译器 bug 开始影响 Grafana 构建 —— 我们在为 ARMv6 与 ARMv7 构建 Grafana 时开始注意到 CI 失败。这种失败会因各种良性因素而出现（或消失），并[被描述为](https://github.com/golang/go/issues/58425#issuecomment-1717748885)「对二进制大小和代码布局非常敏感」。

值得为 Go 团队说句公道话：这个 bug 的性质很难复现。在 Go 团队持续努力解决该问题的同时，我们决定暂停面向 32 位 ARM 版本的 Grafana 与 Grafana Enterprise 发布，以免中断我们的自动化测试与发布流程。

在此期间，你仍然可以使用[我们的 Grafana 下载页面](https://grafana.com/grafana/download?platform=arm&pg=grafana-and-grafana-enterprise-updates-for-armv6-and-armv7-will-be-temporarily-paused&plcmt=in-text)上提供的最新 ARMv6 与 ARMv7 构建。这些版本的 Grafana 与 Grafana Enterprise 是稳定的，并将继续正常工作。

下图示意这次暂停的范围：

```
   ┌────────────────────────────────────────────────────┐
   │  受影响的构建            不受影响的构建            │
   ├────────────────────────────────────────────────────┤
   │  Grafana (OSS)          Grafana (amd64)            │
   │   · linux-armv6         Grafana (arm64)            │
   │   · linux-armv7         Grafana Enterprise(amd64)  │
   │  Grafana Enterprise     Grafana Enterprise(arm64)  │
   │   · linux-armv6                                     │
   │   · linux-armv7                                     │
   ├────────────────────────────────────────────────────┤
   │  已发布的旧版本仍可下载使用，只是不再有新版本      │
   └────────────────────────────────────────────────────┘
```

注意暂停的只是「新版本产出」，存量 32 位 ARM 版本仍可正常下载与运行。

> 💡 **译注**：ARMv6 / ARMv7 是 32 位 ARM 架构（常见于树莓派早期型号、部分嵌入式网关），而 arm64 是 64 位。Go 编译器在该架构上的代码布局敏感性问题会导致编译产物出现难以复现的运行时异常，因此上游选择了「先停发布、不冒风险」的处理方式。

如有任何问题，可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-and-grafana-enterprise-updates-for-armv6-and-armv7-will-be-temporarily-paused&plcmt=in-text) 的 #grafana-arm-paused 频道找到我们。

---

## 总结

**关键结论**

- 四月时，由于该问题，我们决定停止分发 Grafana Agent 的 32 位 ARM 构建
- 在此期间，你仍然可以使用我们的 Grafana 下载页面上提供的最新 ARMv6 与 ARMv7 构建
- 由于 Go 编译器中一个 ARM 相关的 bug，我们将暂时停止分发任何新的 32 位 ARM 版本 Grafana 或 Grafana Enterprise，直至另行通知

*（本段由正文结构与核心要点自动整理。）*
