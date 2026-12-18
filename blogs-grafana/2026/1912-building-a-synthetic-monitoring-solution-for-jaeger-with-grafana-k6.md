# 用 Grafana k6 为 Jaeger 构建合成监控方案

> 原文标题：Building a synthetic monitoring solution for Jaeger with Grafana k6
> 原文链接：https://grafana.com/blog/building-a-synthetic-monitoring-solution-for-jaeger-with-grafana-k6/
> 发布日期：2026-01-23

---


## 核心要点

- 由内部专家管理的 OpenSearch 集群支撑，主集群目前每秒处理超过 70 万个 span
- 虽然服务可用性极佳（99.99%），但用户反映读路径上有明显的变慢
- 当第 75 百分位读延迟让事故分诊变得笨重时，我们维持高服务质量（QoS）的能力就从根本上受损了
- 为此，我们转向了 Grafana k6——这个帮助你验证系统在极端负载下性能的开源性能测试工具
- k6 也很适合把合成监控作为一种独立的、持续的实践来实施

## 导读

*Wilfried Roset 是一位领导 SRE 团队的工程经理，也是 Grafana Champion。Wilfried 目前在 OVHcloud 工作，专注于优先考虑可持续性、韧性与工业化，以保障客户满意度。*（全文分 2 个小节展开。）

---

作为一名 SRE 工程经理和 Grafana Champion，我相信有韧性且可持续的云体验始于强大的可观测性。这项工作要从确保内部服务满足最高运营标准开始——这就是为什么我的工程团队高度依赖 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)、[Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt)、[OpenSearch](https://opensearch.org/) 和 [Jaeger](https://www.jaegertracing.io/) 来驱动我们的可观测性策略。

这项实践的基础组件之一是分布式追踪。Jaeger 之类的工具让我们能在一个请求穿越复杂微服务架构的过程中描绘其生命周期，瞬间定位延迟瓶颈。随着微服务数量不断增长，团队迅速采用了追踪，让插桩成为标准实践。然而这种成功带来了新挑战：追踪后端本身承受了巨大压力。

我们的追踪平台依赖多个 Jaeger 后端，由内部专家管理的 OpenSearch 集群支撑，主集群目前每秒处理超过 70 万个 span。虽然服务可用性极佳（>99.99%），但用户反映读路径上有明显的变慢。这是个关键问题：如果提供深度可见性的平台自身很慢，那追踪带来的深度可见性就毫无用处。当第 75 百分位读延迟让事故分诊变得笨重时，我们维持高服务质量（QoS）的能力就从根本上受损了。

挑战不只是修好慢的问题，而是准确地测量它。我们的标准服务指标显示后端是健康的，但用户体验明显很差。关键问题是：我们如何获得一个无歧义、可验证的度量，来反映真实的用户体验，从而设定可靠的 SLO 并排定工程工作的优先级？

## 合成监控与 Grafana k6

这正是合成监控登场的地方。它把剧本翻了过来——不再被动地从可能已受损的实时流量中收集指标，合成监控让你模拟用户旅程，以收集关于服务质量的明确事实。它通过以高频间隔（例如每五分钟）运行的检查、用一个虚拟用户，帮助你从外部世界持续监控生产环境。

为此，我们转向了 **[Grafana k6](https://grafana.com/docs/k6/latest/?pg=blog&plcmt=body-txt)**——这个帮助你验证系统在极端负载下性能的开源性能测试工具。k6 也很适合把合成监控作为一种独立的、持续的实践来实施。

这种方式让我们能在真实的单用户问题发生的瞬间收到告警。通过部署轻量 k6 探针，我们可以持续查询 Jaeger 读路径，建立关于其真实延迟的独立、一致的信号，这对设定可靠的 SLO 和排定工程改进优先级至关重要。

***注**：虽然本文探讨如何用 Grafana k6 支撑合成监控用例，Grafana Labs 也提供 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt)，这是一个完全托管的云服务方案，用于主动监控关键用户旅程。Grafana Cloud Synthetic Monitoring 由 Grafana k6 OSS 驱动。*

### 对 SRE 团队的关键收益

使用 k6 带来了三个立竿见影的好处：

1. **无歧义的数据：** 我们从口口相传的用户抱怨，转向基于事实的延迟指标，从而能精确量化面向用户的问题。
2. **SLO 验证：** 来自合成检查的干净、可靠数据，让我们能为 Jaeger 的读路径设定并监控现实的 SLO。
3. **独立信号：** 通过在核心可观测性平台之外运行 k6 探针，我们获得了完全独立的健康度量，确保我们的监控不会被它所要监控的那个服务本身所牵连。

## 架构与技术设置

为了获得干净可靠的信号，我们的合成监控设置很直接，优先追求对用户体验的高保真。

**1. k6 agent**：我们把 k6 部署在 Docker 容器中。该容器被策略性地放置在能直接与我们正在调查的 Jaeger 后端交互的位置。

**2. 检查**：k6 脚本被设计为模拟真实用户交互：它先执行一次 HTTP 调用以搜索 traces（最常见的操作），随后执行若干 `GET` 请求以获取完整的 trace 数据。这个两步过程作用于 Jaeger 的读路径，从终端用户视角准确评估性能。取决于你的设置，你可能想手工触发任务，或者用 cronjob 式的方式。另一种方案是延长时长。下面是 k6 脚本逻辑的一个简化示例：

```
import http from 'k6/http';
import { URL } from 'https://jslib.k6.io/url/1.0.0/index.js';
// ... 其他 import
// ... 环境变量与常量

export const options = {
  duration: '24h',
};

export default function () {
  let service = randomItem(SERVICES);
  let lookback = randomItem(LOOKBACKS);
  searchTraces(service, lookback);
};

function searchTraces(service, lookback) {
  // ... 搜索 traces 并执行 HTTP GET 的逻辑
  // ... 错误检查
 
  // 这个循环从搜索结果中拉取各个 trace
  const responses = http.batch(batchGetTraceByID);
  for (let response=0; response < responses.length; response++){
	check(responses[response], {
  	'get traces by ID was 200': (r) => r.status === 200,
	});
  };
};
```

下图示意这套合成监控的部署位置：

```
   ┌────────────────┐        ┌──────────────────────┐
   │ k6 探针容器    │──HTTP─▶│ Jaeger 后端（读路径）│
   │ 每 5 分钟一次  │        │  主集群 70 万 span/s │
   │ 搜索 + 取详情  │        └──────────┬───────────┘
   └───────┬────────┘                   │
           │                            │ 由 OpenSearch 支撑
           │ 指标（延迟/成功）          ▼
           ▼                  ┌──────────────────────┐
   ┌────────────────────┐     │ OpenSearch 集群      │
   │ Grafana / Mimir    │     └──────────────────────┘
   │ SLO 计算与告警     │
   └────────────────────┘
   探针独立于被监控系统之外运行
```

> 💡 **译注**：这里的核心思路是"观测者与被观测对象解耦"。如果只在 Jaeger 内部埋点统计自己的延迟，一旦平台整体变慢（包括统计链路本身），你就无法判断是"服务真的慢了"还是"统计失真了"。用 k6 在外部以真实用户路径（先搜索、再按 ID 取详情）主动发起请求，得到的延迟是端到端的、可独立验证的——这正是"合成监控"与"服务端指标"的本质区别。

---

## 总结

**关键结论**

- 由内部专家管理的 OpenSearch 集群支撑，主集群目前每秒处理超过 70 万个 span
- 虽然服务可用性极佳（99.99%），但用户反映读路径上有明显的变慢
- 当第 75 百分位读延迟让事故分诊变得笨重时，我们维持高服务质量（QoS）的能力就从根本上受损了

**行文脉络**

- 合成监控与 Grafana k6
- 架构与技术设置

*（本段由正文结构与核心要点自动整理。）*
