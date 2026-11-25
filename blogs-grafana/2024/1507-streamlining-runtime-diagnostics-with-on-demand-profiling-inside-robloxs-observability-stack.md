# 用按需 profiling 简化运行时诊断：走进 Roblox 的可观测性栈

> 原文标题：Streamlining runtime diagnostics with on-demand profiling: Inside Roblox’s observability stack
> 原文链接：https://grafana.com/blog/streamlining-runtime-diagnostics-with-on-demand-profiling-inside-robloxs-observability-stack/
> 发布日期：2024-06-08

---


## 核心要点

- 除了 7150 万日活用户，Roblox 还拥有 240 万开发者，他们共同构建了 440 万个数字体验，使之成为地球上最大的社交与元宇宙平台之一
- 另一个例子中，一个 Roblox 工程师团队在优化与加固一个新服务时使用按需 profiling，找到了一个性能问题的根因，实现了吞吐量 10 倍的提升
- 每天有超过 7000 万活跃用户登录 Roblox，通过虚拟体验创作、游玩与互动
- 举例来说，一个工程师团队得以识别并替换了一个性能糟糕的 JSON 库，使 CPU 使用率下降 36%
- 同样地，按需 profiling 引导团队把一个正则表达式匹配模式换成简单的数组查表——这又是一个相当简单的改动，却让 CPU 使用率下降 40%

## 导读

每天有超过 7000 万活跃用户登录 Roblox，通过虚拟体验创作、游玩与互动。无论这些体验具体是什么——领养一只宠物、跑完一场障碍赛，还是在虚拟披萨店里完成订单——Roblox 可观测性团队都致力于让它们始终顺畅无缝。（全文分 3 个小节展开。）

---

「你们中有多少人，能让孩子或自己毫无中断地在 Roblox 上和朋友们一起玩、一起开心，会觉得很满意？」在旧金山湾区近期的一场 [ObservabilityCON on the Road](https://grafana.com/events/observabilitycon-on-the-road/?pg=streamlining-runtime-diagnostics-with-on-demand-profiling-inside-robloxs-observability-stack&plcmt=in-text) 活动上，这个社交与游戏平台的可观测性负责人 Xiaofeng Han 这样问道。

看到满场观众举手，Han 点了点头：「对，可靠性非常重要。」

在他们的演讲 *[用 Grafana Pyroscope 扩展 Roblox 的运行时诊断系统](https://grafana.com/events/observabilitycon-on-the-road/2024/san-francisco-bay-area/scaling-robloxs-runtime-diagnosis-system-with-grafana-pyroscope/?pg=blog&plcmt=body-txt)* 中，Han 与同事、Roblox 首席工程师兼工程经理 Jialin Jiao 探讨了团队在生产环境调试时面临的挑战，以及他们用 [Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt) 构建的按需 profiling（on-demand profiling）工作流如何帮助他们克服这些挑战，为 Roblox 的全球用户群提供连续、不中断的体验。

*注：Roblox 在 ObservabilityCON on the Road 2024 的演讲现在可以点播观看。你可以在下方 YouTube 观看完整场次。*

## 挑战：大规模调试

说 Roblox 很受欢迎都是保守的说法。

除了 7150 万日活用户，Roblox 还拥有 240 万开发者，他们共同构建了 440 万个数字体验，使之成为地球上最大的社交与元宇宙平台之一。

毫不意外，支撑这所有互动体验的是相当复杂的 IT 基础设施。

「Roblox 目前仍主要跑在自建机房（on premises）。」Han 解释说，「我们的主要数据中心在美国，边缘数据中心分布在全球。合计有 1000 多个微服务，运行在数十万台机器上。所以你能想象，围绕如何监控、调试并保持系统可用，我们面临很多挑战。」

尤其是团队处理运行时诊断的方式充满挑战。以 profiling 为例，Jiao 向听众讲了过去那套（繁琐的）流程。

首先，出现服务故障时，工程师必须申请对生产环境的临时访问权限（需要管理员审批），然后登录到生产实例。接着，工程师安装并运行一个 profiling 工具、下载 profiling 数据，再在本地做可视化与分析。最后，工程师找到所需信息后，管理员还得撤销其生产访问权限。任何新的故障都要重复这一循环。

「痛点太多了。」Jiao 说，「既手工又低效，而且当有人登录生产服务器时，确实存在安全与隐私问题。」

## 解决方案：用 Grafana Pyroscope 做按需 profiling

面对这些挑战，Roblox 可观测性团队开始寻找一种能扩展并简化其运行时诊断流程的方式。

去年，在对 .NET 与 Go 做了若干概念验证与性能评估之后，团队决定用 Grafana Pyroscope 构建端到端的按需 profiling 工作流。

「我们对 Pyroscope 做了全面的性能评估，测量了性能影响，证明它对我们来说完全可接受。」Jiao 对听众说。

把 Grafana Pyroscope 加入工具链后，Roblox 工程师开始改变他们在生产环境调试的方式。

「我们把 Profiler 打包进基于容器的镜像。我们的服务框架持续监听运行时配置服务，以了解何时需要为哪些实例如、开启多久、何时关闭。」Jiao 说，「一旦收到信号，它们就调用 Pyroscope SDK 动态控制 Profiler。」

Jiao 补充说，Roblox 工程师用一个内部的 Web UI 更新运行时配置，所有 profiling 数据都上传到 Grafana Cloud Profiles。

下图示意这套按需 profiling 的控制链路：

```
  ┌───────────────────────────┐
  │ 内部 Web UI               │
  │ (更新运行时配置)          │
  └────────────┬──────────────┘
               ▼
  ┌───────────────────────────┐
  │ Runtime Config Service    │
  │ 哪个服务 / 哪些实例 / 多久│
  └────────────┬──────────────┘
               │ 轮询 / 监听
               ▼
  ┌────────────────────────────────────────┐
  │ 业务容器（镜像内已打包 Profiler）      │
  │  Service Framework                     │
  │    ├─ 收到开启信号 → 调用 Pyroscope SDK│
  │    └─ 收到关闭信号 → 停止              │
  └────────────┬───────────────────────────┘
               │ 上报 profile
               ▼
  ┌───────────────────────────┐
  │ Grafana Cloud Profiles    │
  │ (Grafana Pyroscope)       │
  └───────────────────────────┘
```

展望未来，团队计划采用 Jiao 所说的*基于事件的 profiling（event-based profiling）*来进一步推进这套系统。在这种模式下，服务关键事件——例如一次新部署，或 CPU、内存问题——会立即自动触发 profiling。

Jiao 说，他把 Roblox 当前的按需 profiling 系统以及基于事件的 profiling 视为最终实现*持续 profiling（continuous profiling）*的「垫脚石」——这是一种面向生产环境的现代化、高可扩展 profiling 方式。

「Pyroscope 从一开始就是为持续 profiling 而构建的。」Jiao 说，「这也是为什么我们在（启用按需 profiling 时）确实需要一些深入的技术支持，以及 SDK 提供新的 API。幸运的是，我们有 Grafana Labs 团队这样出色的伙伴；他们的技术支持非常棒。」

下图示意这三个阶段的关系：

```
  ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐
  │ 按需 profiling   │──▶│ 事件驱动 profiling│──▶│ 持续 profiling   │
  │ 人工触发         │   │ 部署/CPU/内存异常│   │ 常开、全量采样   │
  │ 指定实例 + 时长  │   │ 自动触发         │   │ 始终可回溯       │
  └──────────────────┘   └──────────────────┘   └──────────────────┘
      已落地                规划中                 长期目标
```

## （目前的）成果：识别并消除瓶颈

即便长期目标是持续 profiling，Roblox 已经从迁移到 Grafana Pyroscope 中显著受益。Jiao 说，自实施按需 profiling 与改造后的诊断系统以来，他们收到了工程师「压倒性的正面反馈」。

尤其是，工程师们很高兴现在能更快、更高效地发现并解决瓶颈。举例来说，一个工程师团队得以识别并替换了一个性能糟糕的 JSON 库，使 CPU 使用率下降 36%。同样地，按需 profiling 引导团队把一个正则表达式匹配模式换成简单的数组查表——这又是一个相当简单的改动，却让 CPU 使用率下降 40%。

另一个例子中，一个 Roblox 工程师团队在优化与加固一个新服务时使用按需 profiling，找到了一个性能问题的根因，实现了吞吐量 10 倍的提升。

Han 在演讲结尾指出，传统上日志、指标与 trace 被视为可观测性的三大支柱。但借助 Grafana Pyroscope 以及与 Grafana Labs 团队的合作，Roblox 得以拥抱第四根（也是关键的）支柱：用 profiling 做运行时诊断。

「我们一起努力利用手上的所有数据，持续提升 Roblox 系统的可靠性、生产力与效率，并希望能为客户提供连续、不中断、零停机的体验。」他说。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手持续 profiling、指标、日志、trace 与仪表盘最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：on-demand profiling 的关键设计是「Profiler 常驻但采样可开关」：库已经在进程里，只需要运行时配置下发一个「对哪些实例开启、开多久」的指令就能开始采集，不必重新部署。这既避免了「为了 profile 而重启服务」的代价，也解决了一个老问题——故障已经发生后才登录机器抓 profile，往往什么都抓不到，因为症状已经过去了。

---

## 总结

**关键结论**

- 除了 7150 万日活用户，Roblox 还拥有 240 万开发者，他们共同构建了 440 万个数字体验，使之成为地球上最大的社交与元宇宙平台之一
- 另一个例子中，一个 Roblox 工程师团队在优化与加固一个新服务时使用按需 profiling，找到了一个性能问题的根因，实现了吞吐量 10 倍的提升
- 每天有超过 7000 万活跃用户登录 Roblox，通过虚拟体验创作、游玩与互动

**行文脉络**

- 挑战：大规模调试
- 解决方案：用 Grafana Pyroscope 做按需 profiling
- （目前的）成果：识别并消除瓶颈

*（本段由正文结构与核心要点自动整理。）*
