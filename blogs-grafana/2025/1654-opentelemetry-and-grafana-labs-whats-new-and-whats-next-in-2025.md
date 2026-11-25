# OpenTelemetry 与 Grafana Labs：2025 年有什么新东西、接下来做什么

> 原文标题：OpenTelemetry and Grafana Labs: what's new and what's next in 2025
> 原文链接：https://grafana.com/blog/opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025/
> 发布日期：2025-01-08

---


## 核心要点

- 2023 年，OpenTelemetry 让 logs、metrics 和 traces 达到稳定；2024 年，OTel 社区又发布了一项重大公告：支持 profiling
- 最后但同样重要的一点是，2024 年 OpenTelemetry 申请成为 CNCF 毕业项目——这一举动凸显了这个开源项目这些年来成熟了多少
- 2024 年你有哪些值得一提的成就？
- 2025 年你的目标是什么？
- 借新年之机，我们回顾一下 OpenTelemetry 项目去年的主要演进，并展望 2025 年

## 导读

*注：我们在 2026 年 1 月发布了[这篇博文的更新版](https://grafana.com/blog/opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2026/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)，以涵盖更新的 OpenTelemetry 项目进展与里程碑。*（全文分 2 个小节展开。）

---

新年到来，正是回顾与畅想的好时机。2024 年你有哪些值得一提的成就？2025 年你的目标是什么？我们在个人生活中常常这样做——但为什么不把同样的思路用到可观测性上？

可观测性持续是热门话题，而 OpenTelemetry 尤其保持着强劲势头。作为云原生领域增长最快的开源项目之一，根据[最近一份 OpenTelemetry 报告](https://grafana.com/opentelemetry-report/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)，2024 年 OpenTelemetry 在 GitHub 上的代码提交同比增加了 45%，Google 搜索量增长了 100%。这个开源项目也是各大行业活动的热门话题，包括 [Monitorama](https://monitorama.com/2024/pdx.html#schedule)、[PromCon](https://promcon.io/2024-berlin/schedule/)、KubeCon [北美](https://kccncna2024.sched.com/)与[欧洲](https://kccnceu2024.sched.com/)，以及 [ObservabilityCON](https://grafana.com/events/observabilitycon/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)。

Grafana Labs 依然全力投入 OpenTelemetry，多位 Grafanista——包括我本人——在积极维护和贡献这个项目。借新年之机，我们回顾一下 OpenTelemetry 项目去年的主要演进，并展望 2025 年。

## OpenTelemetry 项目近期里程碑

### 支持 profiling

2023 年，OpenTelemetry 让 [logs、metrics 和 traces](https://www.cncf.io/blog/2023/11/07/opentelemetry-at-kubecon-cloudnativecon-north-america-2023-update/) 达到稳定；2024 年，OTel 社区又发布了一项重大公告：[支持 profiling](https://www.cncf.io/blog/2024/03/19/opentelemetry-announces-support-for-profiling/)。OpenTelemetry 的 [profiling signal](https://github.com/open-telemetry/oteps/blob/main/text/profiles/0239-profiles-data-model.md)让用户能轻松从 resource 遥测数据跳到对应的 profile，从而把例如 CPU 使用率的尖峰与消耗该资源的具体代码组件关联起来。

新的 [profiles 数据模型](https://github.com/open-telemetry/oteps/blob/main/text/profiles/0239-profiles-data-model.md)目前已稳定，正在被用来为生产可用的实现打基础。

### Spring Boot starter 达到稳定

Spring Boot starter 是一个强大的工具，用于简化给 Spring Boot 应用做 OpenTelemetry 插桩的过程，它现在也[稳定](https://opentelemetry.io/blog/2024/spring-starter-stable/)了，让用户更容易观测自己的 Spring Boot 应用。Spring Boot 稳定版的主要特性包括开箱即用的插桩、声明式 SDK 自动配置，以及编程式 SDK 自动配置。

### Semantic Conventions 的更新

2024 年出现了若干新的 [Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/) 组，包括 Databases、Messaging、RPC、System、AI/LLM 和 Contributor Experience——所以可以预期这些领域会有进展。

说到 Databases，相关 Semantic Conventions 正在走向稳定，已有若干 SDK 完成实现，包括 JavaScript SDK 的 Postgres 和 .NET SDK 的 MySQL。

顺便说一句，如果你对这些领域感兴趣，欢迎直接联系相应的 Semantic Conventions 小组。你可以在 [GitHub](https://github.com/open-telemetry/community) 上了解如何参与。

### Datadog receiver 更新

去年六月，我们发布了[用于 OpenTelemetry Datadog receiver 的新开源代码](https://grafana.com/blog/2024/06/18/translate-datadog-metrics-into-otlp-with-the-opentelemetry-collector-and-grafana-alloy/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)，让用户能把 Datadog 指标格式转换为原生 OpenTelemetry 协议（OTLP）格式。这些 metrics 随后可以发送到任何 OpenTelemetry 兼容的指标系统，无论是 Prometheus、Grafana Mimir 还是其他后端数据库。

我们已把这段代码公开，并在 [Grafana Alloy](https://github.com/grafana/alloy) 中标记为实验性——Alloy 是我们对 OpenTelemetry Collector 的发行版，独特地为 [OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text) 与 Prometheus 两种格式都提供原生 pipeline。

### 其他值得注意的更新与改进

我们正带着 OpenTelemetry 的更多新能力开启新的一年。

现在可以[直接从文件采集符合 OTel 规范的 Java 日志](https://opentelemetry.io/blog/2024/collecting-otel-compliant-java-logs-from-files/)，这在因组织或可靠性要求而需要把日志输出到文件或 stdout 的场景中很有帮助。

OTel 社区还宣布了其他若干改进与新特性，包括：

- 针对 `host.id`、`service.instance.id`、`service.name`、`service.version` 的 resource detector
- 为 [openai-php 加入自动插桩](https://github.com/open-telemetry/opentelemetry-php-contrib/pull/228)，帮助理解与 OpenAI 兼容服务的交互
- 加入 Node.js 运行时的 metrics

同时，本地化团队正在把 [OpenTelemetry 网站](https://opentelemetry.io/)翻译成中文、法语、日语、葡萄牙语和西班牙语，让内容对非英语使用者更易获取。

最后但同样重要的一点是，2024 年 OpenTelemetry [申请](https://github.com/cncf/toc/pull/1271)成为 [CNCF 毕业项目](https://www.cncf.io/projects/)——这一举动凸显了这个开源项目这些年来成熟了多少。

## Grafana Labs 中的 OpenTelemetry

根据[我们第二届年度可观测性调查的结果](https://grafana.com/observability-survey/2024/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)，绝大多数受访者都在采用多种可观测性方案，89% 投入 Prometheus、85% 投入 OpenTelemetry——其中 40% 同时使用两者。Grafana Labs 是少数同时作为 OpenTelemetry 与 Prometheus 领先贡献者的公司之一，其工程师在这两个项目的推进与采用中发挥了关键作用。

我们持续把与 Prometheus 和 OpenTelemetry 的兼容性构建进产品和开源项目中。下面看看 2024 年我们围绕 OTel 做的一些事。

### OpenTelemetry + eBPF

在 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text) 中，我们为 HTTP 加入了通用 trace context 传播支持，使我们基于 eBPF 的自动插桩能与 OTel 插桩的服务协同工作。我们还加入了对服务内 OTel 插桩的探测支持，避免遥测数据被重复计算。

### OpenTelemetry Collector + Grafana Alloy

Grafana Alloy 现在支持大量 OpenTelemetry Collector 组件，例如 Datadog receiver、interval processor 和 syslog exporter。这些组件与 Alloy 的新特性集成，例如[实时调试](https://grafana.com/docs/alloy/latest/troubleshoot/debug/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text#live-debugging-page)，以及通过 [modules](https://grafana.com/docs/alloy/latest/get-started/modules/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)远程加载配置。

### OpenTelemetry + 应用可观测性

[Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)是一个开箱即用、用于监控应用并缩短 MTTR（平均解决时间）的方案，原生同时支持 Prometheus 与 OpenTelemetry。2024 年我们持续为 Application Observability 增加新特性，帮助你快速轻松地可视化数据、加速根因分析。想了解这些更新，请看[这篇博文](https://grafana.com/blog/2024/06/13/improved-anomaly-detection-and-faster-root-cause-analysis-the-latest-features-in-grafana-cloud-application-observability/?pg=opentelemetry-and-grafana-labs-whats-new-and-whats-next-in-2025&plcmt=in-text)。

下图梳理了 Grafana Labs 在 OTel 生态中的位置：

```
                    OpenTelemetry 项目
   ┌──────────────────────────────────────────────────────┐
   │  Specification │ API/SDK │ Collector │ SemConv      │
   └───────┬────────────────────┬─────────────┬───────────┘
           │                    │             │
           │ 贡献/维护          │ 发行版      │ 实现
           ▼                    ▼             ▼
   ┌──────────────────────────────────────────────────────┐
   │                  Grafana Labs                        │
   │  ┌────────────┐  ┌────────────┐  ┌────────────────┐  │
   │  │ Alloy      │  │ Beyla      │  │ Application    │  │
   │  │ OTel       │  │ eBPF 自动  │  │ Observability  │  │
   │  │ Collector  │  │ 插桩 +     │  │ 原生双协议     │  │
   │  │ 发行版     │  │ 上下文传播 │  │ 支持           │  │
   │  └────────────┘  └────────────┘  └────────────────┘  │
   │  ┌────────────────────────────────────────────────┐  │
   │  │ Datadog receiver：Datadog 格式 → OTLP          │  │
   │  └────────────────────────────────────────────────┘  │
   └──────────────────────────────────────────────────────┘
           │                              ▲
           │ 同时是 Prometheus 主要贡献者 │
           └──────────────────────────────┘
              89% 用户用 Prometheus，85% 用 OTel
```

> 💡 **译注**：文中「89% 投入 Prometheus、85% 投入 OpenTelemetry、40% 同时使用」这组数字比单看任何一个都更有信息量。它说明这两套体系并非替代关系，而是并行共存的：Prometheus 生态的指标抓取与查询（PromQL、exporter、Recording Rules）积累深厚，OTel 则在跨 signal 统一和跨语言插桩上更强。也正因如此，Grafana Labs 同时押注两条线才说得通——Alloy 之所以要提供「原生双 pipeline」，不是在技术炫技，而是因为真实用户环境里这两种格式必须同时被接受。另外值得注意 Beyla 那条「探测到已有的 OTel 插桩就避免重复计算」——这是 eBPF 方案和 SDK 方案共存的必要条件，否则同一个请求会被记两份。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 2023 年，OpenTelemetry 让 logs、metrics 和 traces 达到稳定；2024 年，OTel 社区又发布了一项重大公告：支持 profiling
- 最后但同样重要的一点是，2024 年 OpenTelemetry 申请成为 CNCF 毕业项目——这一举动凸显了这个开源项目这些年来成熟了多少
- 2024 年你有哪些值得一提的成就？

**行文脉络**

- OpenTelemetry 项目近期里程碑
- Grafana Labs 中的 OpenTelemetry

*（本段由正文结构与核心要点自动整理。）*
