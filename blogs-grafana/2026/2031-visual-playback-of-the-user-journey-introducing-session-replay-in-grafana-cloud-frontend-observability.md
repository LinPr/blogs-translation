# 用户旅程的可视化回放：Grafana Cloud Frontend Observability 中的 Session Replay

> 原文标题：Visual playback of the user journey: Introducing Session Replay in Grafana Cloud Frontend Observability
> 原文链接：https://grafana.com/blog/visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability/
> 发布日期：2026-10-14

---


## 核心要点

- 想进一步了解，请查看我们的技术文档以及我们在 ObservabilityCON 2026 上的 DEM 议题
- 误消息、最终放弃并提交支持请求
- 将由像你这样的团队如何在真实世界的调查中使用回放来决定
- 什么让你惊喜、什么让你困惑、你希望它能做什么：这些都会帮我们决定下一步
- 回放还展示了这次故障"感觉起来"如何，这是任何计数器或日志行都无法捕捉的

## 导读

想进一步了解，请查看我们的技术文档以及我们在 ObservabilityCON 2026 上的 DEM 议题；误消息、最终放弃并提交支持请求；将由像你这样的团队如何在真实世界的调查中使用回放来决定。全文分 2 个小节展开。

---

### 在上下文中理解用户行为

回放还展示了这次故障"感觉起来"如何，这是任何计数器或日志行都无法捕捉的。我们看到客户反复点击同一个按钮、拿到一条毫无帮助的错误消息、最终放弃并提交支持请求。这种摩擦本身就是一项发现。支付失败可能有一个正当理由，但错误消息没有解释它，让客户一头雾水。Session Replay 把这个观察绑定到具体的 session 上，把关于用户体验的猜测变成可以指导调查与未来 UX 工作的证据。

## 开始使用 Session Replay

在 Grafana Labs 内部使用 Session Replay 数月、并与私有预览客户合作之后，Session Replay 现在已进入[公开预览](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/session-replay/?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)。

Session Replay 适用于用 Grafana Faro Web SDK（2.8.2 或更高版本）插桩的 Web 应用。如果你的应用还没有插桩，[Frontend Observability 入门](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/frontend-observability/get-started/?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)指南会一步步覆盖 JavaScript、React 与 Next.js 应用，而[如何开始做前端可观测性：一个简短的 Grafana Faro 示例](https://grafana.com/blog/how-to-get-started-with-frontend-observability-a-quick-grafana-faro-example/?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)则完整走一遍从创建 Grafana Cloud stack 到看到第一份真实用户监控数据的全过程。

一旦你的应用已经向 Frontend Observability 上报数据，启用 Session Replay 只需两步：

**1. 给应用加入 replay 插桩**：


```
npm install @grafana/faro-instrumentation-replay
```


```
import { getWebInstrumentations, initializeFaro } from '@grafana/faro-web-sdk';
import { ReplayInstrumentation } from '@grafana/faro-instrumentation-replay';

initializeFaro({
  instrumentations: [
      ...getWebInstrumentations(), 
      new ReplayInstrumentation() // Add Session Replay instrumentation
  ],
});
```

**2. 部署并按下播放键。** 在 Grafana Cloud 中打开 **Frontend Observability**、选择你的应用、进入 **Sessions** 标签页。带录制的 session 会直接在 session 详情页上显示回放，就在该 session 的事件时间线旁边。

想进一步了解 Session Replay，包括采样控制与上文所述的隐私配置，请参考我们的[文档](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/frontend-observability/session-replay/?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)。

刚接触 Grafana Cloud？[今天就创建一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)来设置 Frontend Observability 并试用 Session Replay。

## 帮助塑造接下来的方向

Session Replay 是我们对扩展 [Grafana Cloud 的数字体验监控能力](https://grafana.com/solutions/digital-experience-monitoring/?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)这一更广泛、长期投入的一部分。想进一步了解，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/session-replay/?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)以及我们在 [ObservabilityCON 2026 上的 DEM 议题](https://grafana.com/events/observabilitycon/2026/agenda/digital-experience-monitoring-closing-the-gap/?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)。

对于 Session Replay 及相关功能此后的走向，我们有很多想法，而你的反馈会帮助塑造这个方向。我们接下来优先做什么，将由像你这样的团队如何在真实世界的调查中使用回放来决定。

在 [Grafana Community Slack 的 #faro 频道](https://slack.grafana.com?pg=visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability&plcmt=in-text)分享你对 Session Replay 的体验，或者在 GitHub 的 [Faro Web SDK 仓库](https://github.com/grafana/faro-web-sdk)开一个 issue。另外，当你在看回放时，播放器里的反馈按钮会把你的想法直接送到团队。什么让你惊喜、什么让你困惑、你希望它能做什么：这些都会帮我们决定下一步。

下图示意 Session Replay 的接入与数据落地路径：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ 浏览器（Web 应用）                                           │
   │   @grafana/faro-web-sdk  （>= 2.8.2）                        │
   │   ＋                                                         │
   │   @grafana/faro-instrumentation-replay                       │
   │        new ReplayInstrumentation()                           │
   │                                                              │
   │   隐私脱敏在客户端完成 ──▶ 敏感信息不离开浏览器              │
   └───────────────────────────┬──────────────────────────────────┘
                               │ 上报
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ Grafana Cloud — Frontend Observability                       │
   │   Sessions 标签页                                            │
   │   ┌───────────────────────────┬──────────────────────────┐   │
   │   │ 回放播放器                │ 事件时间线               │   │
   │   │ · 反复点击同一按钮        │ · 前端错误               │   │
   │   │ · 无帮助的错误消息        │ · 对应的 trace           │   │
   │   │ · 最终放弃                │                          │   │
   │   └───────────────────────────┴──────────────────────────┘   │
   │   两者并排 → "用户看到的" 与 "系统记录的" 对齐               │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   证据（而非猜测）→ 指导调查方向 + 未来 UX 改进
```

> 💡 **译注**：这篇是 Session Replay 在 Grafana Cloud Frontend Observability 中进入公开预览的公告，但开篇那段关于"摩擦本身就是一项发现"的论述才是真正有价值的观点，值得展开：① **"支付失败可能有一个正当理由，但错误消息没有解释它"**——这句话点出了可观测性数据的一个结构性盲区。从后端视角看，这次交易可能"成功"了：支付网关按规则拒绝了卡片，返回了正确的状态码，日志里记录得清清楚楚，metrics 上的失败率没有异常。所有系统指标都是绿的，但用户体验是彻底失败的。这类问题的特征是**技术层面无可指摘、体验层面完全崩溃**，传统的 traces/metrics/logs 三件套对此天然失明，因为它们是"系统视角"，而这里需要的是"用户视角"。② 注意 **Faro 与 Session Replay 的分工**：Faro Web SDK 负责采集遥测（错误、性能、网络请求），Session Replay 负责录制界面。两者结合才有意义——单独看回放你只知道"用户卡住了"，单独看遥测你只知道"有个 4xx 错误"，合起来才知道"用户在哪个操作之后遇到了哪个错误、看到了什么提示"。③ 版本门槛 **2.8.2 或更高** 值得留意，这意味着它依赖了 Faro 较新的能力，升级 Faro 是启用前提。④ 文末提到**采样控制**（sampling controls）——Session Replay 的数据量远大于普通遥测（本质上是 DOM 变更记录的连续流），所以采样是必须的，否则存储成本会失控。原文没有在本篇展开采样策略的细节，只指向了文档。⑤ 最后一个产品运营细节：播放器里内置**反馈按钮**，把意见直接送到团队。这在此类"仍在演进中"的功能上是很有效的做法——用户在看回放的当下最有表达欲，错过了这个时机，再让他去填表单或开 issue，转化率会掉到很低。

---

## 总结

**关键结论**

- 想进一步了解，请查看我们的技术文档以及我们在 ObservabilityCON 2026 上的 DEM 议题
- 误消息、最终放弃并提交支持请求
- 将由像你这样的团队如何在真实世界的调查中使用回放来决定

**行文脉络**

- 开始使用 Session Replay
- 帮助塑造接下来的方向

*（本段由正文结构与核心要点自动整理。）*
