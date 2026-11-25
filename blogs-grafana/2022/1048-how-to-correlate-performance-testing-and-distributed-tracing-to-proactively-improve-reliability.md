# 如何把性能测试与分布式追踪关联起来，主动提升可靠性

> 原文标题：How to correlate performance testing and distributed tracing to proactively improve reliability
> 原文链接：https://grafana.com/blog/how-to-correlate-performance-testing-and-distributed-tracing-to-proactively-improve-reliability/
> 发布日期：2022-11-04

---

## 核心要点

- **k6 x Tempo** 是 Grafana k6 负载测试与 Grafana Tempo 追踪的业界首个原生集成，把性能测试的「黑盒」数据与被测系统的「白盒」数据接起来。
- 机制是**让 k6 在压测时主动发起 trace 并向下游传播**，服务端 span 因此带上测试 ID、测试场景、测试分组与 HTTP 请求等测试运行身份。
- 由此可以精确定位「在 Y 流量下、测试的 X 阶段，某个内部操作（比如数据库调用）是否变慢或开始失败」。
- trace 数据会**聚合生成实时指标**（调用频率、错误率、延迟分位），可用 PromQL 查询，并通过 exemplar 从指标异常点直接跳到具体 trace。
- 目标是降低 MTTR——在测试阶段而非生产环境发现可靠性问题；当时以 private beta 形式向 Grafana Cloud Traces 与 k6 Cloud 客户开放，为期两个月。

## 导读

性能测试与分布式追踪长期是两套互不相通的数据：压测工具告诉你「P99 是 800ms」，追踪告诉你「某个数据库调用慢了」，但把两者对上需要靠人脑和运气。k6 x Tempo 做的事很具体——让压测流量本身就是带 trace context 的流量，于是「测试的第几分钟、第几组请求、在多少并发下」这些维度自动落在服务端 span 上；再把 trace 聚合成指标，用 exemplar 把指标异常点接回原始 trace。这篇文章交代了这条链路的动机、机制和两个可直接使用的分析动作，篇幅不长，但把「为什么以前对不上」讲清楚了。

---

> 更新：Grafana k6 负载与性能测试现已在 Grafana Cloud 中原生提供。现有 k6 Cloud 客户不会受影响，他们将在稍后迁移到新的体验。[开始使用 Grafana Cloud k6 →](https://grafana.com/auth/sign-up/create-user)

## 理解并基于性能测试结果行动，难在哪里

[可靠性很重要](https://sre.google/workbook/reaching-beyond/)。终端用户在意的服务是否可靠，因为这直接关系到他们获得的服务质量。遗憾的是，做到可靠并不容易。而且可靠性是一段旅程而非终点，不同成熟度的公司处在不同阶段。

你可以采用的一种提升可靠性的实践，就是性能测试。

在 Grafana Labs，我们维护 [Grafana k6](https://k6.io/)——一个前沿的开源性能测试工具，由开发者构建、也为开发者构建，让建立与维护测试套件的过程既简单又高效。然而，分析性能测试的结果并不总是愉快的体验。它常常令人望而生畏、容易出错且耗时。

我们一直在努力打磨 [k6 Cloud](https://grafana.com/products/cloud/k6/) 这个 SaaS 产品，通过新增特性与工具（例如 [Performance Insights](https://k6.io/docs/cloud/analyzing-results/performance-insights/)）让分析过程尽可能平滑无缝，显著缩短理解底层究竟发生了什么所需的时间。

但仍有一些问题存在。性能测试工具所看到的，与被测系统内部真正发生的，之间隔着一堵墙。为了理解发生了什么，你必须在多个工具之间来回跳转，在脑子里把东西关联起来，再加上一点想象力和魔法。而且过去几年，随着内部复杂度飙升——无论从技术角度（例如微服务与分布式系统）还是组织角度（例如更多更小的敏捷团队）——分析测试结果变得越来越有挑战。

这就是我们构建 k6 x Tempo 的原因：分布式追踪与性能测试之间的业界首个集成。

## 认识 k6 x Tempo

k6 x Tempo 原生构建在 Grafana Cloud 这个开放、可组合的可观测性平台之内，它弥合了性能测试的黑盒数据与被测系统内部白盒数据之间的缺口。该集成从用户的追踪数据中生成有用的聚合、关联与可行动的洞察，帮助用户理解自己的性能测试、降低 MTTR，最终避免可靠性问题影响到终端用户。

### 关联 k6 测试运行数据与服务端追踪数据，实现有效的根因分析

k6 x Tempo 的工作方式是：让 k6 在性能测试期间发起 trace，并向下传播到用户的后端服务。追踪数据随后与 k6 测试运行数据（例如测试 ID、测试场景、测试分组与 HTTP 请求）关联，于是用户可以理解自己的服务与操作在整个测试运行期间表现如何。例如，用户可以轻松定位到：某个内部操作（比如一次数据库调用）是否在 Y 流量下、测试的 X 阶段耗时过长或开始失败。

{{< figure src="/images/posts/grafana/1048-how-to-correlate-performance-testing-and-distributed-tracing-to-proactively-improve-reliability/01-trace-propagation.svg"
    caption="k6 在压测时创建 trace 并注入 context，被测服务的 span 因此继承测试运行身份，一路传播到 Tempo，使压测侧的「第几组请求、多少并发」与服务端的「哪次调用慢」落在同一条 trace 上。" >}}

### 从追踪数据生成有用的指标，加速异常发现

收集到的追踪数据会被聚合，生成实时指标，例如调用频率、错误率与延迟分位，帮助用户缩小搜索空间、快速发现异常行为。进一步地，用户可以用 PromQL 查询这些基于 trace 的指标，或利用附带的 exemplar 从指标跳到相关的 trace 做根因分析，从而快速解决性能问题。

{{< figure src="/images/posts/grafana/1048-how-to-correlate-performance-testing-and-distributed-tracing-to-proactively-improve-reliability/02-trace-to-metrics.svg"
    caption="指标负责发现异常、exemplar 负责回跳：trace 先聚合成频率 / 错误率 / 延迟分位，再用 PromQL 缩小范围，最后从异常点上的 exemplar 下钻回具体那条 trace。" >}}

> 💡 **译注**：为什么这里必须靠 exemplar，而不能只靠「时间戳对齐」去猜 trace？因为一次压测会产生几十万条 trace，单看某个时间点的 P99 飙升，你不知道是哪一类请求贡献的。exemplar 是写指标时**顺带记下的一个真实 trace ID**，它把「这个桶里的异常样本」变成了确定的指针——所以从图上某根柱子点进去，落到的是当时喂给那个直方图桶的那条 trace，而不是随机抽一条。这也是为什么 k6 x Tempo 把「trace 转指标」当成第一步而不是把 trace 全量存起来慢慢查：指标的存储与查询成本比 trace 低一到两个数量级，先用它做筛，再用 exemplar 精确定位，是成本与效率的折中。

## 加入 k6 x Tempo private beta 计划

k6 x Tempo 最初以 private beta 形式向现有 Grafana Cloud Traces 与 Grafana k6 Cloud 客户开放，以从我们的用户社区获得更多反馈。我们会挑选少量早期采用者参与为期两个月的 beta 计划，期间他们将在 Grafana Labs 团队的动手支持下完成一次针对该集成的概念验证。

如果你有兴趣参与，请填写 [k6 x Tempo private beta 计划表单](https://forms.gle/SRizDyPinq3bTvn9A)，帮助我们理解你的用例。不必担心：如果没有入选，等集成进入 public beta 时我们一定会通知你。感谢你对 k6 x Tempo 的关注！

*[Grafana Cloud](https://grafana.com/products/cloud/) 是上手指标、日志、trace 与 dashboard 最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的付费方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user)。*

---

## 总结

- **问题的本质是两套数据没有共同的锚点**：压测工具看到的是「客户端视角的耗时」，追踪看到的是「服务端内部的调用树」，过去只能靠时间戳大致对，k6 x Tempo 用 trace context 给出了确定性的锚点。
- **关键设计是让压测流量本身被追踪**：k6 起 trace 并向下游传播，代价很低（复用已有的 OpenTelemetry 生态），收益是把测试 ID、场景、分组这些压测维度直接挂到了服务端 span 上。
- **两个可立即使用的分析动作**：一是按测试阶段/流量区间看内部操作的表现，二是用 trace 派生指标的 exemplar 从异常点下钻到具体 trace。
- **它的定位是「预防」而不是「救火」**：在测试环境就把可靠性问题找出来，比在生产环境降 MTTR 更便宜——降低 MTTR 是它的中间目标，避免问题影响终端用户才是终点。
- **适用前提**：你的服务已经上报 trace 到 Grafana Cloud Traces，且压测跑在 Grafana k6 Cloud 上（早期是 private beta 且只面向这两类现有客户）；纯自建的 k6 + 自建 Tempo 组合无法直接享受这套关联。
