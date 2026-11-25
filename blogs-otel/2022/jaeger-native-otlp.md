# 用原生 OTLP 支持 Jaeger

> 原文标题：Supporting Jaeger with native OTLP
> 原文链接：<https://opentelemetry.io/blog/2022/jaeger-native-otlp/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 计划废弃（deprecate）Jaeger exporters，推动用户统一使用 OTLP 协议向 Jaeger 发送追踪数据
- 这一变化旨在简化用户选择、减少维护负担、推进协议标准化
- 用户需要迁移到 OTLP（HTTP 或 gRPC）

## 导读

早在 2022 年 5 月，Jaeger 项目[宣布原生支持 OpenTelemetry Protocol](https://medium.com/jaegertracing/introducing-native-support-for-opentelemetry-in-jaeger-eb661be8183c)（OTLP）。此前，Jaeger 客户端库在多种语言上经历了一段[宽裕的弃用周期](https://twitter.com/YuriShkuro/status/1455170693197402119)。有了这些变更，OpenTelemetry 用户现在能够用业界标准的 OTLP 将 trace 发送到 Jaeger，而 Jaeger 客户端库仓库也已最终归档。（全文分 2 个小节展开。）

---

我们打算在不久的将来**从 OpenTelemetry 中弃用 Jaeger exporter**，并正在征求你的反馈以确定弃用阶段的长度。提供反馈的最佳方式是[填写一份 4 题问卷](https://forms.gle/aUuJg5DQwNzncJ4s8)，或在[现有 draft pull request](https://github.com/open-telemetry/opentelemetry-specification/pull/2858) 上评论。

> 💡 **译注**：**OTLP（OpenTelemetry Protocol）** 是 OTel 的标准数据传输协议，基于 gRPC/HTTP，定义了 traces/metrics/logs 的编码与传输方式。过去各后端（Jaeger、Zipkin 等）各有自己的 exporter 与协议，OTLP 的目标是统一这些，让应用只发一种协议、后端各自适配。下图示意迁移前后：
>
> ```
> 迁移前：                           迁移后：
> 应用 ─┬─ Jaeger exporter ─▶ Jaeger   应用 ── OTLP ─▶ Jaeger（原生接收）
>       └─ Zipkin exporter ─▶ Zipkin                    ▶ Zipkin（适配）
>       └─ OTLP exporter ─▶ ...                         ▶ ...
> （多种 exporter，配置繁杂）            （单一 OTLP 协议）
> ```

## OpenTelemetry 支持

这种互操作性对 Jaeger 用户和 OpenTelemetry 用户都是一场胜利。然而，我们还没完。OpenTelemetry 规范仍要求各语言支持 Jaeger 客户端 exporter。

这给 Jaeger 用户和 OpenTelemetry 维护者都带来了挑战：

1. **令人困惑的选择**

   目前，用户面临 exporter 的选择（Jaeger 还是 OTLP），这可能造成困惑。用户在向 Jaeger 导出遥测时，可能仅因名字匹配就选 Jaeger exporter（尽管 Jaeger 现在主动鼓励使用 OTLP）。

   如果能消除这个潜在令人困惑的选择，我们就能改善用户体验，并继续标准化到单一可互操作协议。我们喜欢 "开箱即用" 就能跑通的感觉！

2. **维护与重复**

   由于 Jaeger 客户端库现已归档，它们不会再收到更新（包括安全补丁）。要继续妥善支持 Jaeger 客户端 exporter，OpenTelemetry 作者将不得不重新实现此前从 Jaeger 客户端借用的部分功能。

   既然 Jaeger 已支持 OTLP，这感觉是倒退一步：它增加了维护负担却几乎无收益。

### 用户影响

提议是弃用以下 OpenTelemetry exporter，转而使用向 Jaeger 发送原生 OTLP：

- Jaeger Thrift over HTTP
- Jaeger protobuf via gRPC
- Jaeger Thrift over UDP

除应用配置变更外，可能还有其他架构层面的考量。HTTP 和 gRPC 应是直接的替换，尽管若端口 4317 和 4318 尚未开放，可能需要暴露它们。

> 💡 **译注**：4317 是 OTLP over gRPC 的标准端口，4318 是 OTLP over HTTP 的标准端口——这是 OTel 社区约定的接收端口，类似 Prometheus 的 9090。

Thrift over UDP 意味着使用 [Jaeger agent](https://www.jaegertracing.io/docs/1.24/architecture/#agent)。采用此部署配置的用户需要做稍复杂的变更，通常为以下之一：

1. 直接摄入。应用从 Thrift+UDP 改为直接向其 `jaeger-collector` 实例发送 OTLP trace。这也可能带来采样（sampling）方面的影响。
2. 用 sidecar [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector) 实例替换 Jaeger agent。这可能带来采样影响，并需要修改基础设施部署代码。

> 💡 **译注**：**采样（sampling）** 决定哪些 trace 被采集与存储，以控制成本。Head Sampling 在入口处按概率决定，简单但可能丢掉出错请求；Tail Sampling 在 trace 完成后按规则（如是否出错、慢请求）决定，更智能但需要汇聚完整链路。

```
旧部署（Thrift over UDP）：         新部署（OTLP 直连）：
应用 ──Thrift/UDP──▶ Jaeger agent   应用 ──OTLP(gRPC/HTTP)──▶ jaeger-collector
                         │                                        │
                         ▼ Thrift                                 ▼
                    jaeger-collector                         (后端存储)
```

## 意图弃用——我们希望听到你的反馈！

为更好支持用户以及 OpenTelemetry 与 Jaeger 之间的互操作，我们打算弃用并最终移除 OpenTelemetry 中的 Jaeger 客户端 exporter 支持。

我们希望你的反馈！我们想听到可能受此变更影响的用户的声音。为更好地做出数据驱动的决策，[我们准备了一份简短的 4 题问卷](https://forms.gle/aUuJg5DQwNzncJ4s8)。

你的意见将帮助我们选择弃用多久后再移除。

已在规范中创建了一份[draft PR](https://github.com/open-telemetry/opentelemetry-specification/pull/2858) 来支持此次弃用。如想贡献并提反馈，请访问上述链接并留言。我们想听到你的声音。

---

## 总结

**关键结论**

- OpenTelemetry 计划废弃（deprecate）Jaeger exporters，推动用户统一使用 OTLP 协议向 Jaeger 发送追踪数据
- 这一变化旨在简化用户选择、减少维护负担、推进协议标准化
- 用户需要迁移到 OTLP（HTTP 或 gRPC）

**行文脉络**

- OpenTelemetry 支持
- 意图弃用——我们希望听到你的反馈！

*（本段由正文结构与核心要点自动整理。）*
