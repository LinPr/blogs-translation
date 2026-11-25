# ObservabilityCON 2024：重大新闻发布、产品更新与全新的创业计划

> 原文标题：ObservabilityCON 2024: Major news announcements, product updates, and a new startup program
> 原文链接：https://grafana.com/blog/observabilitycon-2024-announcements/
> 发布日期：2024-09-25

---


## 核心要点

- 自 2023 年收购 Asserts.ai 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成
- k6 Studio：基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）
- 今天我们宣布把 Synthetic Monitoring 与 k6 统一起来，重点是通过 Grafana Cloud 的三项新能力让编写测试变得容易
- 观看主题演讲了解更多，或继续阅读 ObservabilityCON 2024 全部新闻的速览
- 到 10 月 2 日，所有 Grafana Cloud Advanced 客户都能从 Grafana Cloud 导航菜单中访问 Asserts 与这些集成工作流

## 导读

自 2023 年收购 Asserts.ai 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成；k6 Studio：基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）；今天我们宣布把 Synthetic Monitoring 与 k6 统一起来，重点是通过 Grafana Cloud 的三项新能力让编写测试变得容易。全文分 6 个小节展开。

---

> 说明：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

今天在纽约的 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/?pg=observabilitycon-2024-announcements&plcmt=in-text) 上，我们公布了大量更新，意在简化可观测性、帮助用户节省时间、减少苦力活，并通过新的 AI 驱动能力提升整体效率与成本效益。

「今天的发布标志着我们在让可观测性更简单、更高效、更智能方面迈出了一大步，」Grafana Labs CTO Tom Wilkie 说。「我们不只是改进工具；我们在彻底改变 DevOps 团队与 SRE 和系统、数据交互的方式，简化他们的日常工作。」

观看[主题演讲](https://grafana.com/events/observabilitycon/2024/keynote/?pg=blog&plcmt=body-txt)了解更多，或继续阅读 ObservabilityCON 2024 全部新闻的速览。

## Explore apps 套件：无需写查询的用户体验

Grafana Labs 最大的目标之一，是让可观测性方案不仅强大，而且易获得、易使用。

今天我们宣布 [Explore Traces](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/?pg=observabilitycon-2024-announcements&plcmt=in-text) 与 [Explore Profiles](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/profiles?pg=observabilitycon-2024-announcements&plcmt=in-text) 进入公开预览（public preview）。它们与已正式可用的 [Explore Metrics](https://grafana.com/docs/grafana/latest/explore/explore-metrics/?pg=observabilitycon-2024-announcements&plcmt=in-text) 和 [Explore Logs](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/logs/?pg=observabilitycon-2024-announcements&plcmt=in-text) 一起，构成面向 Grafana 与 Grafana Cloud 的完整 Explore apps 套件。这些 app 通过直观的点选式 UI 简化数据探索与分析，让用户无需掌握 PromQL、LogQL 或 TraceQL 等查询语言，也能下钻并可视化数据。

要了解 Explore apps，请阅读我们的[博客](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=observabilitycon-2024-announcements&plcmt=in-text)。

## Grafana Cloud 中的上下文根因分析工作流

自 [2023 年收购 Asserts.ai](https://grafana.com/blog/2023/11/14/grafana-labs-acquires-asserts/?pg=observabilitycon-2024-announcements&plcmt=in-text) 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成。今天，我们非常兴奋地分享这些努力的成果。

我们推出了一整套统一工作流，把 Asserts 与 Grafana Cloud 方案连接起来，帮助自动化关联跨基础设施层与应用层的异常，提供更连贯的排查体验。这些工作流覆盖广泛的监控需求，包括应用性能、Kubernetes 工作负载监控、基础设施监控、真实用户监控，以及简化的 SLO 管理。这些 AI 驱动的推断让初级工程师也能更有效地理解和诊断复杂系统中的问题。

我们已开始逐步推出这些新能力，到 10 月 2 日，所有 Grafana Cloud Advanced 客户都能从 Grafana Cloud 导航菜单中访问 Asserts 与这些集成工作流。（*说明：运行 Asserts 需要启用 Grafana Cloud 中的 Kubernetes Monitoring。我们的系统会自动分析你的环境，并引导你完成接入流程。*）

更多关于这套连接 Asserts 与 Grafana Cloud 方案的新统一工作流，见我们的[博客](https://grafana.com/blog/2024/09/24/contextual-root-cause-analysis-grafana-cloud/?pg=observabilitycon-2024-announcements&plcmt=in-text)。

## 用不断扩充的 Adaptive Telemetry 能力降低成本

[Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/logs-costs/adaptive-logs?pg=observabilitycon-2024-announcements&plcmt=in-text) 今天起在所有 Grafana Cloud 档位正式可用，它通过减少不必要的日志量帮助用户降低可观测性成本。做法是识别经常被摄入的日志模式，并根据这些模式被查询的频率生成一组定制化采样建议。这样你就能剪掉低价值日志，只保留重要的那些。

Adaptive Logs 延续了 [Adaptive Metrics](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=observabilitycon-2024-announcements&plcmt=in-text) 的势头——后者已帮助用户平均降低 35% 的指标成本。Adaptive Logs 与 Adaptive Metrics 都利用 AI/ML 技术，以人工流程无法企及的规模分析可观测性数据。我们也在努力把这一概念扩展到 trace 上。

为加速 Adaptive Traces 的开发，我们很高兴宣布收购 TailCtrl——一家由资深工程师与创业者 Sean Porter 创立的早期公司，他此前联合创立了 Sensu。Sean 的专业能力与我们目前处于研究阶段（Research phase）的 Adaptive Traces 愿景高度契合。

想了解更多，请阅读我们关于 [Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=observabilitycon-2024-announcements&plcmt=in-text) 与 [收购 TailCtrl](https://grafana.com/blog/2024/09/24/grafana-labs-acquires-tailctrl?pg=observabilitycon-2024-announcements&plcmt=in-text) 的博客。

## 用 Grafana Cloud 支持下一代创业公司

我们想帮助更多组织快速上手可观测性，因此推出了 Grafana Labs Startup Program。这项计划为符合条件的创业公司提供最高 10 万美元的 Grafana Cloud 额度，有效期 12 个月或直到下一轮融资，目标是鼓励创业公司从一开始就采用 Grafana Labs 可扩展、开放、可组合的可观测性方案，避免未来被厂商锁定。

参与者将获得 Grafana Cloud 内的全部产品，包括所有企业版插件、Grafana 支持，以及接触 Grafana Labs 业务拓展团队做生态集成的机会。我们面向融资额低于 1000 万美元、员工少于 25 人的创业公司，但也可能考虑例外。

如果你有兴趣申请，请阅读我们关于 [Grafana Labs Startup Program](https://grafana.com/blog/2024/09/24/grafana-labs-startup-program/?pg=observabilitycon-2024-announcements&plcmt=in-text) 的博客了解更多。

下图是本次 ObservabilityCON 2024 公布的各项更新之间的关系：

```
                     ┌──────────────────────────────┐
                     │  ObservabilityCON 2024        │
                     └──────────────┬───────────────┘
        ┌───────────────┬───────────┼────────────┬────────────────┐
        ▼               ▼           ▼            ▼                ▼
 ┌────────────┐  ┌────────────┐ ┌─────────┐ ┌──────────┐  ┌─────────────┐
 │ Explore    │  │ Asserts    │ │Adaptive │ │ Startup  │  │ AI / LLM    │
 │ apps suite │  │ RCA flows  │ │Telemetry│ │ Program  │  │ observability│
 │ (queryless)│  │ (Cloud Adv)│ │ +TailCtrl│ │ ($100k)  │  │ (GPU, OpenLIT)│
 └────────────┘  └────────────┘ └─────────┘ └──────────┘  └─────────────┘
        │               │           │
        ▼               ▼           ▼
   降低使用门槛     降低 MTTR    降低成本
```

## 我们在可观测性中推进 AI/ML 的更多方式

LLM 在用户日常工作中越来越普遍，因此我们正在开发多种方式来监控与观测它们：

- 我们与 Nvidia 作为设计伙伴，构建了一个用于追踪 ML 实验、通过绘制模型指标（loss vs. epoch 等）与监控应用日志失败来比较性能的工具。这个[开源工具](https://github.com/grafana/ai-training-o11y)包含一个用于给训练代码插桩的 Python 库、一个用 Go 写的用于存储训练运行数据的后端，以及一个在 Grafana 中可视化数据的 Grafana 插件。
- 我们在探索用开源工具[观测 LLM](https://grafana.com/blog/2024/07/18/a-complete-guide-to-llm-observability-with-opentelemetry-and-grafana-cloud/?pg=observabilitycon-2024-announcements&plcmt=in-text) 的方式，包括 OpenLIT SDK。该 SDK 为 LLM 调用产生 OpenTelemetry trace 与指标，包括延迟、成本与生成的 token 数。这些指标与 trace 可以发送到 Grafana Cloud，并用 [AI 可观测性方案](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-ai-observability/?pg=observabilitycon-2024-announcements&plcmt=in-text)可视化。集成代码是开源的，[可在 GitHub 上获取](https://github.com/grafana/grafana-aio11y-app/)。
- 我们用 eBPF 构建了 GPU 监控，帮助 AI 开发者无需手工插桩就能获得工作负载的细粒度信息。该能力目前[以分支形式存在于 Grafana Labs 的开源 eBPF 项目 Beyla 中](https://github.com/grafana/beyla/compare/main...annanay25:beyla:cuda-tracer)。

除了观测 LLM，我们也在把 LLM 引入 Grafana Cloud，例如 Incident Rooms 为事故桥接电话提供实时转录。这是一项实验性（Experimental）能力：一个 bot 会把对话直接转录到事故时间线中，用 LLM 总结并捕捉那些本来可能被漏掉的关键洞察。

## Grafana Cloud 中增强的监控与测试能力

### 合成监控与负载测试

今年早些时候，我们推出了由 [Grafana k6](https://grafana.com/oss/k6/?pg=observabilitycon-2024-announcements&plcmt=in-text) 驱动的、焕新版的 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=observabilitycon-2024-announcements&plcmt=in-text)，让用户能模拟最复杂的事务与用户旅程。今天我们宣布把 Synthetic Monitoring 与 k6 统一起来，重点是通过 Grafana Cloud 的三项新能力让编写测试变得容易：

- **k6 Studio**：基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）
- **Scripted Monitoring**：用 JavaScript 对服务做全面的黑盒合成监控，支持复杂用户旅程模拟、自定义校验与灵活的重试策略。（Public Preview）
- **Browser Monitoring**：运行真实浏览器并渲染完整网页，采集 Web Vitals 指标、截图与耗时，从而校验完整的前端用户体验。（在 [Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/testing/k6/get-started/run-your-first-browser-tests/?pg=observabilitycon-2024-announcements&plcmt=in-text) 中已正式可用，即将进入 Synthetic Monitoring。）

### 用 Cloud Provider Observability 做多云监控

管理多云环境往往意味着每个云商各用一套监控工具，导致复杂度与运维负担上升。为应对这些挑战，我们今天宣布 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=observabilitycon-2024-announcements&plcmt=in-text) 正式可用——这是一个在 Grafana Cloud 中监控 AWS、Microsoft Azure 与 Google Cloud 服务的应用。Cloud Provider Observability 简化了多云监控，通过单一、开箱即用、易于搭建与扩展的可观测性方案，提供跨云服务更全面的洞察。

> 💡 **译注**：文中多次出现的 Experimental / Public Preview / Generally Available 是 Grafana 的功能成熟度阶梯：Experimental 可随时变更甚至下线；Public Preview 功能基本稳定但 API/UI 仍可能调整，通常不建议用于关键生产路径；GA 才有稳定的兼容性承诺。评估是否可用于生产时，请务必先确认这一档位。

*欲了解 ObservabilityCON 2024 的全部最新动态，请关注* *[Grafana Labs 的 Twitter](https://twitter.com/grafana)* *与 LinkedIn，或加入* *[Grafana Labs Community Slack](https://slack.grafana.com/?pg=observabilitycon-2024-announcements&plcmt=in-text)**。*

---

## 总结

**关键结论**

- 自 2023 年收购 Asserts.ai 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成
- k6 Studio：基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）
- 今天我们宣布把 Synthetic Monitoring 与 k6 统一起来，重点是通过 Grafana Cloud 的三项新能力让编写测试变得容易

**行文脉络**

- Explore apps 套件：无需写查询的用户体验
- Grafana Cloud 中的上下文根因分析工作流
- 用不断扩充的 Adaptive Telemetry 能力降低成本
- 用 Grafana Cloud 支持下一代创业公司
- 我们在可观测性中推进 AI/ML 的更多方式
- Grafana Cloud 中增强的监控与测试能力

*（本段由正文结构与核心要点自动整理。）*
