# OpenTelemetry 采样更新

> 原文标题：OpenTelemetry Sampling update
> 原文链接：https://opentelemetry.io/blog/2025/sampling-milestones/
> 发布日期：2025

---

## 核心要点

- 早期 TraceIdRatioBased 采样器只能安全用于根 span，无法在分布式系统中配置独立的采样策略并保证 trace 完整性
- 一致性决策：当低概率采样器（如 0.1%）决定采样时，高概率采样器（如 10%、100%）必须做出相同决策
- 56-bit 随机性要求：TraceID 最低 56 位（最后 14 个十六进制字符或最后 7 字节）必须随机
- 100% Frontend spans 被收集
- T = 0：100% 采样（0 <= R 恒成立）

## 导读

早期 TraceIdRatioBased 采样器只能安全用于根 span，无法在分布式系统中配置独立的采样策略并保证 trace 完整性；一致性决策：当低概率采样器（如 0.1%）决定采样时，高概率采样器（如 10%、100%）必须做出相同决策；56-bit 随机性要求：TraceID 最低 56 位（最后 14 个十六进制字符或最后 7 字节）必须随机。全文分 7 个小节展开。

---

## 引言

OpenTelemetry 在四年多前发布了 Tracing 规范的 1.0 版本，同年 [W3C TraceContext Level 1][TRACECONTEXT1] 作为 W3C 推荐标准发布。我们作为社区、作为可观测性行业，有了两个新的分布式追踪标准。当然，我们并未止步于此。

[TRACECONTEXT1]: https://www.w3.org/TR/trace-context-1
[JAEGERREMOTE]: https://www.jaegertracing.io/docs/1.22/architecture/sampling/

采样是 Tracing SDK 规范的重要主题，原始规范包含一组内置 Sampler：`AlwaysOn`、`AlwaysOff`、`ParentBased` 和 `TraceIdRatioBased`，以及一个允许实现新 sampler 的接口，主要是 [Jaeger Remote][JAEGERREMOTE]。

然而，1.0 Tracing 规范中留有一个[显眼的“TODO”，涉及概率采样](https://github.com/open-telemetry/opentelemetry-specification/issues/1413)，影响 `TraceIdRatioBased` sampler。该 TODO 警告规范用户会出现“不一致”的结果，即 `TraceIdRatioBased` sampler 只能安全地配置用于根 span。

这意味着 OpenTelemetry 用户无法在分布式系统中安全地配置独立的概率采样策略，因为规范没有涵盖如何实现一致性。这一功能——在一条 trace 中配置不等概率采样策略且仍能得到完整 trace 的能力——是用户所期望的；它让服务拥有者能够对系统中采集的追踪数据量配置独立的限额。

## 通过示例理解一致性

为理解一致性的重要性，考虑一个包含 Frontend 和两个后端服务（Cache 和 Storage）的系统。Frontend 处理高价值用户请求，因此 frontend 请求以 100% 采样。根 span 很重要，因为错误会直接暴露给终端用户，因此它构成 SLO 度量的基础，系统运维者愿意采集每一个 span。

Cache 服务接收的请求量相对较高，为节省可观测性成本，该服务配置为 1/1000 的采样。由于请求率高，0.1% 的策略能确保 Cache 服务产生足够多的 traces 来支撑许多可观测性场景。

Storage 服务相对 Cache 服务请求量较低，但相比 Frontend 仍然很多；Storage 配置为 1/10 采样。

当我们在分布式追踪中讨论一致性时，目标是确保当最小概率 sampler（此处为 0.1%）决定采样时，更高概率的 sampler 会做出相同决策。我们在此配置中可以依赖以下性质：

- 100% 的 Frontend span 会被采集
- 1/10 的 trace 会同时包含 Frontend 和 Storage span
- 1/1000 的 trace 会是完整的

## TraceIdRatioBased 的问题

OpenTelemetry 的 `TraceIdRatioBased` 概率 sampler 从一开始就打算保持一致，但工作组在具体细节上难以达成一致。关于采样一致性的 TODO 之所以被缓解，是因为只对根 span 采样是当时开源追踪系统的常态，也是 Jaeger 采用的模型。

名称中的“ratio-based”暗示了一致性采样问题的解决方案形式：

1. 将 TraceID 值视为 N 位随机值
2. 计算 2 的 N 次方
3. 将该 2 的次方乘以比率，得到一个“阈值”
4. 将 TraceID 与阈值比较，得到一致的决策

我们在这种方案上难以达成一致，是因为一个更大的问题：_TraceID 的哪些位可以认为是随机的？_ 没有关于随机性的基础要求，OpenTelemetry 无法规定一致的采样决策。

当缺乏明确的随机性要求时，一种常见做法是使用哈希函数。使用 `Hash(TraceID)` 产生 N 位随机性在哈希函数足够好的情况下效果尚可，但这种方案不适用于跨语言的 SDK 规范。

细节很棘手。TraceID 的多少位才够？每种语言 SDK 能否高效实现所需逻辑？

## 引入 W3C TraceContext Level 2

OpenTelemetry 带着这个更大的问题求助于 W3C Trace Context 工作组。我们能否——包括 OpenTelemetry 和非 OpenTelemetry 追踪系统——就 TraceID 有多少位是随机的达成一致？

[W3C TraceContext Level 2][TRACECONTEXT2] 规范（目前为[候选推荐草案](https://www.w3.org/standards/types/#x4-2-1-candidate-recommendation-draft)）通过新的 [`Random` Trace Flag 值](https://www.w3.org/TR/trace-context-2/#random-trace-id-flag)回答了这个问题。有了这个 flag，新 W3C 规范要求 TraceID 的最低 56 位“充分”随机。这意味着，例如，当我们[将 TraceID 表示为 32 个十六进制数字](https://opentelemetry.io/docs/specs/otel/trace/api/#retrieving-the-traceid-and-spanid)时，最后、最右边的 14 位数字是随机的。以 16 字节表示时，最后、最右边的 7 字节是随机的。

[TRACECONTEXT2]: https://www.w3.org/TR/trace-context-2

OpenTelemetry 正在采用 W3C TraceContext Level 2 草案推荐作为一致采样的基础。所有 SDK 默认都会设置 `Random` flag，并确保生成的 TraceID 具有所需的 56 位随机性。

## 用于拒绝的一致性采样阈值

回到一致的“ratio-based”逻辑，现在我们能从 TraceID 获得 56 位随机性，上面概述的决策过程需要一个用于比较的阈值。

我们还希望概率采样规范能有一项能力：让 SDK 在采样决策后，在 TraceContext 中以及 span 完成后的采集路径上彼此传达采样决策。

新规范让 OpenTelemetry 组件之间能够沟通“已对 span 应用了多少采样”。这支持许多高级采样架构：

- 对 span 数量的可靠估计
- 一致限速采样
- 自适应采样
- 一致多阶段采样

下面总结我们设计的关键要点，好奇的读者可参阅[完整规范](https://opentelemetry.io/docs/specs/otel/trace/tracestate-probability-sampling/)。

已知位数后，需要规定的内容并不多。不过，我们希望方案能够：

- 同时支持字典序和数值比较
- 尽量减少 TraceContext 开销
- 对高级 OpenTelemetry 用户可读

我们的方法基于所谓的“用于拒绝的采样阈值（sampling threshold for rejection）”。给定随机值 `R` 和拒绝阈值 `T`，当 `T <= R` 时做出正面采样决策；等价地，当 `T > R` 时做出负面采样决策。

按设计，阈值 `0` 对应 100% 采样，便于用户识别这一配置。抽象地说，`R` 和 `T` 都有 56 位取值范围，可表示为无符号整数、7 字节切片或 14 位十六进制字符串。

## OpenTelemetry TraceState

W3C TraceContext 规范定义了两个用于分布式追踪系统的 HTTP 头：`tracecontext`（包含版本、TraceID、SpanID 和 flags）和 `tracestate`（支持对上下文进行“供应商特定”扩展）。OpenTelemetry Tracing SDK 不久将开始在 `tracestate` 头中以键 “ot” 添加条目。示例：

```http
tracestate: ot=th:0
```

在 100% 采样配置中，OpenTelemetry Tracing SDK 会在 TraceState 中插入 `ot=th:0`。TraceState 值一旦进入上下文，就会被传播并记录到 OpenTelemetry span 数据中。按设计，新的 OpenTelemetry TraceState 值仅在正面采样决策时编码和传输；负面采样决策不会产生 `tracestate` 头。

在这种表示中，采样阈值逻辑上表示 14 位十六进制数字或 56 位信息。

不过，为了高效传达采样阈值，我们会去掉末尾的零（`0` 本身除外）。这让我们可以把阈值精度限制在不到 56 位，从而减少每个上下文的字节数。以下是一个表示 1% 采样、精度限制为 12 位的 tracestate 示例：

```http
tracestate: ot=th:fd7
```

我们充分考虑了向后兼容性，但同时也希望能在可靠的统计学意义上用所述采样阈值进行外推。为此，规范中还有另一种 OpenTelemetry TraceState 值：在 `tracestate` 头中提供显式随机性。

为实现一致采样并继续使用非随机 TraceID，用户可选择显式随机性：

```http
tracestate: ot=rv:abcdef01234567
```

显式随机性值还有其他用途，例如：

- 通过对独立的 trace 根应用相同的显式随机性值，在多条 trace 之间实现一致采样
- 将外部一致采样决策（例如基于哈希函数的）转换为 OpenTelemetry 一致采样决策

作为演示，我们升级了 OpenTelemetry Collector-Contrib 的 [`probabilisticsampler` processor][PROBABILISTICSAMPLERPROCESSOR]，使其保留原有的一致采样决策，并在 OpenTelemetry TraceState 中编码采样概率。它通过从所使用的哈希函数合成一个显式随机性值来实现这一点。

[PROBABILISTICSAMPLERPROCESSOR]:
  https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/549e115b28292c164eb671618c0ec8b728b69d2a/processor/probabilisticsamplerprocessor/README.md?from_branch=main

> 💡 **译注**：此规范下的一致性采样（consistent sampling）保证低概率 sampler 采样时，高概率 sampler 也必然采样，从而在分布式系统中得到完整 trace。其核心思想是基于 TraceID 的随机位与拒绝阈值比较，做到跨服务一致决策，无需各服务共享全局状态。Tail Sampling（尾部采样）在 trace 完整结束后决策；Head Sampling（头部采样）在根 span 处决策。

## 展望

本文涵盖了 OpenTelemetry Tracing 规范的一次重要升级，为 OpenTelemetry SDK 和 Collector 组件带来了新一代 sampler。

以下是一些有用的参考资料，包括规划我们路线的四份 OpenTelemetry 增强提案：

- [0168 Sampling Propagation](https://github.com/open-telemetry/opentelemetry-specification/blob/97c826b70e2f89cfdf655d5150791f3f0c2bae19/oteps/trace/0168-sampling-propagation.md?from_branch=main)
- [0170 Sampling Probability](https://github.com/open-telemetry/opentelemetry-specification/blob/97c826b70e2f89cfdf655d5150791f3f0c2bae19/oteps/trace/0170-sampling-probability.md?from_branch=main)
- [0235 Sampling Threshold in TraceState](https://github.com/open-telemetry/opentelemetry-specification/blob/02531b063da09bca753070d8071180ca2c287117/oteps/trace/0235-sampling-threshold-in-trace-state.md?from_branch=main)
- [0250 Composite Samplers](https://github.com/open-telemetry/opentelemetry-specification/blob/b72b9e1127391871eaedee841895ff9ce52d11f3/oteps/trace/0250-Composite_Samplers.md?from_branch=main)

以下是我们的主要规范文档：

- [Trace Probability Sampling](https://opentelemetry.io/docs/specs/otel/trace/tracestate-probability-sampling/)
- [Trace SDK Samplers](https://opentelemetry.io/docs/specs/otel/trace/sdk/#sampler)
- [TraceID Randomness](https://opentelemetry.io/docs/specs/otel/trace/sdk/#traceid-randomness)

---

## 总结

**关键结论**

- 早期 TraceIdRatioBased 采样器只能安全用于根 span，无法在分布式系统中配置独立的采样策略并保证 trace 完整性
- 一致性决策：当低概率采样器（如 0.1%）决定采样时，高概率采样器（如 10%、100%）必须做出相同决策
- 56-bit 随机性要求：TraceID 最低 56 位（最后 14 个十六进制字符或最后 7 字节）必须随机

**行文脉络**

- 引言
- 通过示例理解一致性
- TraceIdRatioBased 的问题
- 引入 W3C TraceContext Level 2
- 用于拒绝的一致性采样阈值
- OpenTelemetry TraceState
- 展望

*（本段由正文结构与核心要点自动整理。）*
