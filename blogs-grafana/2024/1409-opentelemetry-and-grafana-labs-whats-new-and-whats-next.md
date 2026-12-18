# OpenTelemetry 与 Grafana Labs：新进展与下一步

> 原文标题：OpenTelemetry and Grafana Labs: What's new and what's next
> 原文链接：https://grafana.com/blog/opentelemetry-and-grafana-labs-whats-new-and-whats-next/
> 发布日期：2024-02-01

---


## 核心要点

- 再谈一点个人感受：下半年我（在社区的广泛支持下）连任 OpenTelemetry 治理委员会成员，绝对是 2023 年的一大亮点
- 具体到可观测性领域，在我眼中 2023 年的 OpenTelemetry 几乎无处不在
- 作为 OpenTelemetry 项目维护者兼 Grafana 员工，我想回顾 2023 年 OTel 的几项重大进展，并分享我个人在新一年愿望清单上的一些令人兴奋的项目
- %3Aquality(90)%2F&w=3840&q=75)
- OTel 社区成员正在制定一份公开的 OpenTelemetry 2024 路线图，重点是稳定性 —— 这是社区的首要需求

## 导读

再谈一点个人感受：下半年我（在社区的广泛支持下）连任 OpenTelemetry 治理委员会成员，绝对是 2023 年的一大亮点；具体到可观测性领域，在我眼中 2023 年的 OpenTelemetry 几乎无处不在；作为 OpenTelemetry 项目维护者兼 Grafana 员工，我想回顾 2023 年 OTel 的几项重大进展，并分享我个人在新一年愿望清单上的一些令人兴奋的项目。全文分 2 个小节展开。

---

> *注：我们在 2025 年 1 月发布了一篇* *[本文的更新版](https://grafana.com/blog/2025/01/07/opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next&plcmt=in-text)* *，涵盖更新的 OpenTelemetry 项目进展与里程碑。*

新年是回顾过去成就、思考未来愿景的天然时机。

具体到可观测性领域，在我眼中 2023 年的 [OpenTelemetry](https://opentelemetry.io/) 几乎无处不在。它在每场行业活动上都是热门话题，在 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)、[Monitorama](https://monitorama.com/2023/pdx.html#schedule)、[PromCon](https://promcon.io/2023-berlin/schedule/) 以及 KubeCon + CloudNativeCon [北美](https://kccncna2023.sched.com/)与[欧洲](https://kccnceu2023.sched.com/)站，至少都有一场专门的演讲。KubeCon 上的一大亮点是 [OpenTelemetry 宣布 GA](https://www.youtube.com/watch?v=OEGgmTNfYsU&t=295s)，这标志着该项目发展的重要里程碑。

OpenTelemetry 的广泛认可，证明市场对其一整套能力有强烈需求：插桩 API、各语言 SDK、Collector、OTLP 以及语义约定。OpenTelemetry 的厂商中立方式一直很有吸引力，尽管项目中某些方面仍有待进一步成熟。

作为 OpenTelemetry 项目维护者兼 Grafana 员工，我想回顾 2023 年 OTel 的几项重大进展，并分享我个人在新一年愿望清单上的一些令人兴奋的项目。

## 回顾 OpenTelemetry 2023 年的里程碑

Grafana Labs 全面投入 OpenTelemetry，并积极参与 OTel 社区。过去一年左右，我们有两个重点领域：[与 Prometheus 的互操作](https://grafana.com/blog/2023/07/20/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next&plcmt=in-text)以及[插桩 SDK](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/architecture/?pg=blog&plcmt=body-txt) —— 不过当然还有许多其他进展值得庆祝。

### Grafana Labs ❤️ OpenTelemetry

秉持我们的大帐篷（big tent）理念，我们主动为 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 提供厂商专属的 receiver 来支持 OTel 社区。这一举措帮助了那些想开发这些组件却缺少[赞助方](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/CONTRIBUTING.md#adding-new-components)的社区成员，尤其是当相关厂商对这些组件兴趣寥寥的时候。

[Loki Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/lokireceiver) 的创建同样符合我们的大帐篷理念，表明我们致力于帮助 [Promtail](https://grafana.com/docs/loki/latest/send-data/promtail/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next&plcmt=in-text) 用户在不推翻整套基础设施的前提下接入 OpenTelemetry Collector。

此外，借鉴我们在 Pyroscope 上的经验，我们帮助推动了 [OTel Profiling 的提案](https://github.com/open-telemetry/oteps/pull/239)（[OTEP](https://github.com/open-telemetry/oteps/pull/237)），并承诺维护多个 OpenTelemetry Collector 组件，包括 [Load Balancing exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/loadbalancingexporter#trace-idservice-name-aware-load-balancing-exporter)、[Tail Sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor#tail-sampling-processor) 以及[大部分](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/extension/basicauthextension#basic-authenticator)[认证](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/extension/bearertokenauthextension#authenticator---bearer)[扩展](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/extension/oidcauthextension#authenticator---oidc)。

特别是在与 Prometheus 社区的合作中，我们把 OTLP 支持集成进了 Prometheus Client 的 [Java](https://grafana.com/blog/2023/09/27/introducing-the-prometheus-java-client-1.0.0/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next&plcmt=in-text) 与 [Golang](https://github.com/open-telemetry/opentelemetry-go-contrib/tree/main/bridges/prometheus) 版本。反过来也一样：我们[帮助把](https://github.com/open-telemetry/opentelemetry-java/pull/6015) Prometheus 指标客户端库纳入 OpenTelemetry Java SDK，作为以 Prometheus 指标形式暴露 OTLP 的原生选项。Prometheus 如今已全面拥抱 OpenTelemetry，大量工作正在进行，以使其成为出色的 OTel 指标后端。我们还引入了 [OTLP 摄取端点](https://github.com/prometheus/prometheus/pull/12571)来摄取指标。

再谈一点个人感受：下半年我（在社区的广泛支持下）连任 [OpenTelemetry 治理委员会](https://github.com/open-telemetry/community/blob/main/community-members.md)成员，绝对是 2023 年的一大亮点。

### Grafana 生态中的 OTel

作为对 OTel 项目承诺的一部分，我们持续在开源项目与产品中构建兼容性。

2023 年我们继续开发 OTLP Gateway，增强其摄取全部三种 OTLP 信号的能力，并确保它们被存入 Grafana Cloud Logs、Grafana Cloud Metrics 与 Grafana Cloud Traces 等托管服务。作为这项工作的一部分，Grafana Cloud 的 OTLP Endpoint 就在本月 GA！

我们还发布了 [Grafana Beyla](https://github.com/grafana/beyla) —— 一个创新的、基于 eBPF 的开源自动插桩项目。Beyla 能为 C、C++、Go、Rust 等多种语言捕获并导出 HTTP/gRPC 遥测数据。

同时，[Grafana Agent](https://github.com/grafana/agent) 作为我们的 OpenTelemetry Collector 发行版，现已支持众多 OpenTelemetry Collector 组件。我们在自认为关键的方面做了定制，例如避免 Prometheus 到 Prometheus 管道中的格式转换。

为简化 OTel SDK 的使用，我们推出了 Java 与 .NET 的语言发行版（或称 starters）。它们便于把数据发送到 Loki、Mimir、Tempo，或直接发往 Grafana Cloud。

说到 Grafana Cloud，我们这套全托管平台也达成了若干里程碑：我们发布了 [Grafana Cloud Application Observability](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next&plcmt=in-text)，原生支持 Prometheus 与 OpenTelemetry，并提供一组与你的 OpenTelemetry 数据原生集成的预置 Grafana 仪表盘。在 Grafana Cloud Logs 摄取 OTLP 方面我们也取得了进展，敬请期待！

%3Aquality(90)%2F&w=3840&q=75)

## OTel 在 2024 年的前景

展望未来，我对我们计划中的举措充满期待。虽然未必能在年底前完成所有事情，但我们在 Grafana Labs 内部以及更广的 OpenTelemetry 社区中将要取得的进展令人乐观。

### 社区的重点方向

OTel 社区成员正在制定一份[公开的 OpenTelemetry 2024 路线图](https://github.com/open-telemetry/community/issues/1857)，重点是稳定性 —— 这是社区的首要需求。推进客户端插桩是另一个关键目标。我们从细化规范开始，[允许把上下文回传给调用方](https://github.com/open-telemetry/opentelemetry-specification/pull/3825)，这是把前端与后端链路关联起来的关键特性。此外，围绕采样重新展开的讨论，可能带来 Collector 在该领域能力的提升。

与 Prometheus 社区合作、并通过 [OTel 的 Prometheus 工作组](https://github.com/open-telemetry/wg-prometheus)，我们正努力让 Prometheus v3 成为最适合 OpenTelemetry 数据的开源指标数据库。

OTLP Profiles 也被广泛讨论，并已走完「draft」阶段的要求；随着 profiling 从「draft」转为「experimental」，我们预期会有重大进展。

OpenTelemetry 周边的生态正在快速扩张，像 [OTelBin](https://github.com/dash0hq/otelbin) 这样的工具赢得了社区应得的关注。我们预计会有更多工具出现，提升用户使用我们软件的体验。

此外，我们知道有两个领域是今年整个计算行业都重点关注的方向：可持续性与[生成式 AI](https://grafana.com/blog/2023/08/28/generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next&plcmt=in-text)。希望能与 CNCF 环境可持续性 TAG 合作，提升相关认知、建立关于每应用能耗与碳排放的语义约定，或采集我们软件的相关指标以减少 OpenTelemetry 用户的碳足迹。我们也预见在插桩领域可能出现 LLM 与生成式 AI 相关的实验。

最后是一个个人化但至关重要的目标：为 OpenTelemetry 社区带来更多多样性。虽然我们在某些方面已有进展，尤其是持续推进的 [Outreachy 导师计划](https://www.outreachy.org/outreachy-december-2022-internship-round/communities/cncf-tracing/)，但仍有很大的改进空间。是时候为这个重要目标采取具体行动了。

### Grafana Labs 的关键目标

在 Grafana Labs，我们知道自己在 Application Observability 上的工作才刚开始，今年会有许多创新想法落地。同时 Grafana Beyla 正处于快速迭代通道上，很可能很快就会包含对一等公民分布式链路的支持。

我们也在努力以更原生的方式在 Loki 与 Mimir 上存储 OTLP，目标是在处理高度细粒度的 OTLP 元数据时不引发 cardinality 问题。

总之，我们非常期待 2024 年在 OTel 社区中继续协作与创新！

下图把这篇文章里的「已完成」与「在路上」整理成一张对照图：

```
  ┌───────────────────── 2023 已落地 ─────────────────────┐
  │ OTel 整体 GA（KubeCon NA 宣布）                        │
  │ OTLP Gateway 支持三种信号 → Cloud Logs/Metrics/Traces  │
  │ Grafana Cloud OTLP Endpoint GA                        │
  │ Beyla（eBPF 自动插桩）/ Agent（OTel Collector 发行版）  │
  │ Java、.NET starters → 数据直送 Loki/Mimir/Tempo        │
  │ Application Observability + 预置 OTel 仪表盘            │
  │ 与 Prometheus 双向互操作（OTLP in/out、摄取端点）        │
  └───────────────────────────┬───────────────────────────┘
                              │
  ┌───────────────────────────▼───────────────────────────┐
  │                  2024 在路上                          │
  │ 社区：公开路线图（稳定性优先）、客户端插桩上下文回传     │
  │       Prometheus v3 成为最佳 OTel 指标后端             │
  │       OTLP Profiles：draft → experimental             │
  │       可持续性 SemConv（能耗/碳排放）+ GenAI 插桩实验    │
  │ Grafana：Beyla 支持一等公民分布式链路                   │
  │          Loki/Mimir 原生存储 OTLP（不炸 cardinality）  │
  └───────────────────────────────────────────────────────┘
```

左边是已经能用的东西，右边是还需要等的东西 —— 尤其 `Profiles` 与「原生 OTLP 存储」这两项，决定了第四种信号能否真正落地。

*想进一步了解 OpenTelemetry，可以看* *[我们的 Application Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt)**，以及这份* *[OTel 最佳实践全面指南](https://grafana.com/blog/2023/12/18/opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next&plcmt=in-text)**。*

> 💡 **译注**：文中反复出现的「大帐篷（big tent）」是 OpenTelemetry 社区的一种立场表述 —— 与其让各家厂商各搞一套私有 receiver/exporter，不如把厂商专属组件也收进 contrib 仓库，只要符合规范就欢迎。Grafana 主动认领 Loki Receiver、认证扩展等组件的维护，正是这个理念的具体落地。另外「OTLP Profiles 从 draft 到 experimental」这个阶段名值得留意：OTel 的 Profiles 信号长期落后于 traces/metrics/logs，直到跨过 experimental 才意味着规范与 SDK 开始有稳定形态可供实现。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路与仪表盘最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 再谈一点个人感受：下半年我（在社区的广泛支持下）连任 OpenTelemetry 治理委员会成员，绝对是 2023 年的一大亮点
- 具体到可观测性领域，在我眼中 2023 年的 OpenTelemetry 几乎无处不在
- 作为 OpenTelemetry 项目维护者兼 Grafana 员工，我想回顾 2023 年 OTel 的几项重大进展，并分享我个人在新一年愿望清单上的一些令人兴奋的项目

**行文脉络**

- 回顾 OpenTelemetry 2023 年的里程碑
- OTel 在 2024 年的前景

*（本段由正文结构与核心要点自动整理。）*
