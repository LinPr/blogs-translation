# KubeCon + CloudNativeCon 北美 2023 回顾

> 原文标题：Recapping KubeCon + CloudNativeCon North America 2023
> 原文链接：https://www.cncf.io/blog/2023/11/22/recapping-kubecon-cloudnativecon-north-america-2023/
> 发布日期：2023-11-22
> 原文作者：Dotan Horovits（CNCF Ambassador）

---

## 核心要点

- **Fluent Bit 发布 v2.2**：新增 YAML 配置，并可采集 Linux、macOS、Windows 等平台的 node exporter 指标（灵感来自 Prometheus Node Exporter）；下载量达到 109 亿次，其中 80% 发生在最近 18 个月。
- **OpenTelemetry Logging 达到 GA**：logs、metrics、traces 三大支柱至此全部可用于生产；Java、.NET、C++、PHP 的客户端库已稳定。
- **OTLP 到达 1.0**：协议进入稳定基线，Jaeger 已原生集成 OTLP，Prometheus 正在跟进；HTTP semantic conventions 成为首个被宣布稳定的 OTel semconv，并与 Elastic Common Schema 做了收敛。
- **OTel 项目旅程报告**：超过 1,100 家公司、9,100 名个人贡献代码，累计数万个 commit 与 PR；从 2019 年 OpenTracing + OpenCensus 合并走到今天。
- **其他发布**：Crossplane v1.14（史上最大版本，700+ commit）、Kyverno 扩展到 Kubernetes 之外（支持对 JSON payload 施加策略）、Vitess 18 GA。
- **Istio 已从 CNCF 毕业**，本次节目还专门梳理了 service mesh 全景与 Istio Ambient 的架构与路线。

## 导读

这是一期播客的配套回顾，由 CNCF Ambassador Dotan Horovits 与 solo.io 开源总监 Lin Sun（Istio TOC 与指导委员会成员、新近被提名为 CNCF 网络技术咨询组联合主席）对谈，盘点 KubeCon + CloudNativeCon North America 2023 的主要消息。线索很清楚：可观测性一侧是 Fluent Bit 2.2、OTel Logging GA、OTLP 1.0 三件大事；平台与策略一侧是 Crossplane 1.14、Kyverno 走出 Kubernetes、Vitess 18；服务网格一侧则是 Istio 毕业与 Ambient 模式。原文是社区投稿转自 Logz.io 博客，末尾带有该公司的推广链接，译文照原文保留。

---

如果你错过了在芝加哥举办的 KubeCon North America 2023，或者你人在现场但大部分时间泡在「走廊 track」里，那你可能漏掉了展会上的一些大新闻。

我们在最新一期 OpenObservability Talks 里聊了开源云原生与可观测性领域的大事。

我是远程参加 KubeCon 的，而本月这期节目的嘉宾是亲临芝加哥现场的 Lin Sun——她是 [solo.io](https://www.solo.io/) 的开源总监，同时也是 [Istio](https://istio.io/) 指导委员会与技术监督委员会（TOC）的成员。她也是 Cloud Native Computing Foundation（CNCF）大使，并且刚被提名为 CNCF 网络技术咨询组（Technical Advisory Group for Networking）的联合主席。

在这一期里，我们梳理了 KubeCon——这个 Kubernetes 与云原生技术领域的旗舰活动——以及它几个值得注意的同场活动的最新亮点，包括 ObservabilityDay、IstioDay 和 WASMDay。从前沿创新到行业洞察，我们尽量覆盖了整个光谱。

## Fluent Bit 发布 v2.2，下载量逼近 110 亿

在 ObservabilityDay 上，Fluent Bit 宣布发布 v2.2。这个非常流行的日志投递与采集工具现在支持 YAML 配置，并且可以采集 Linux、macOS、Windows 等平台的 node exporter 指标，这一灵感来自 Prometheus Node Exporter。

令人惊讶的是，Fluent Bit 的创造者 Eduardo Silva 还在他的演讲中宣布，Fluent Bit 的下载量已达到 109 亿次——其中 80% 发生在最近 18 个月内。

Fluent Bit 计划在 2024 年 3 月巴黎的下一届 KubeCon 上推出 v3.0。想了解更多 Fluent Bit 与 FluentD 的动向，我最近请 Eduardo Silva 上了一期 OpenObservability Talks，可以在[这里](https://logz.io/blog/whats-new-with-fluentd-fluentbit/?utm_source=devrel&utm_medium=devrel)收听。

## OpenTelemetry Logging 进入正式可用

OpenTelemetry 也有大新闻——它是 CNCF 增长最快的项目，规模仅次于 Kubernetes。OTEL 的 Logging 现已达到正式可用（general availability）。这意味着可观测性遥测的三大支柱——logs、metrics、traces——用 OTEL 都已可用于生产。

这兑现了 OTEL 提供统一的云原生遥测框架的承诺。

Logging 目前已在 OTEL 的多种语言中可用，Java、.NET、C++ 和 PHP 的客户端库已稳定。

> 💡 **译注**：为什么 Logging GA 是 OTel 的转折点？在此之前，logs 是三大信号里唯一还停留在实验阶段的一块，实践中常见做法是 traces/metrics 走 OTLP、logs 另走 Fluent Bit 或厂商 agent，于是「统一遥测」实际上被切成两条管道，Resource 属性、采样策略、上下文关联都要在两个系统里各做一遍。Logging 进入稳定态后，logs 可以用与 traces 相同的 Resource 语义和 Collector pipeline 传输，才能真正把三者在同一条管道上做关联。而 OTLP 1.0 恰好是这条管道稳定下来的前提——两者是同一年里的配套事件，不是巧合。

## OpenTelemetry 协议（OTLP）到达 1.0

这一年的另一个亮点是 [OpenTelemetry 协议（OTLP）达到 1.0 版本](https://www.linkedin.com/posts/horovits_release-release-version-100-open-telemetry-activity-7081712825324216320-KDNc/?utm_source=share&utm_medium=member_desktop)。这巩固了它作为稳定基础的地位，我们也很高兴看到它在开源领域获得越来越广泛的采用。值得一提的是，Jaeger 已经原生集成 OTLP，而 Prometheus 也正在朝这个方向走。

OTEL 的其他消息还有：[其 HTTP semantic conventions 已被宣布为稳定](https://opentelemetry.io/blog/2023/http-conventions-declared-stable/)。这是 OpenTelemetry 首个稳定的语义约定，其中包含了与 Elastic Common Schema 收敛后带来的改进。我还写了一篇[关于可观测性开放标准的回顾](https://horovits.medium.com/the-rise-of-open-standards-in-observability-highlights-from-kubecon-13694e732c97)。

以下是 KubeCon NA 上另外一些值得注意的消息：

- [**CNCF 发布了 OTEL 项目旅程报告**](https://www.cncf.io/reports/opentelemetry-project-journey-report/)，其中有一些惊人的事实：超过 1,100 家公司和 9,100 名个人贡献代码，累计产生数万个代码 commit 与 pull request。OTel 从 2019 年 OpenTracing 与 OpenCensus 合并至今的跃迁，对任何规模的开源项目来说都令人惊叹。
- [**Crossplane 发布 v1.14**](https://blog.crossplane.io/crossplane-v1-14/)，这是迄今为止最大的一个版本，包含 700 多个 commit。重点放在改进开发者体验、CLI 以及其他特性上。
- [**Kyverno 走出 Kubernetes**](https://www.cncf.io/blog/2023/11/06/kyverno-expands-beyond-kubernetes/)：这个开源策略引擎原本是为 Kubernetes 而建的。现在它通过支持对 JSON payload 生效的策略，把能力扩展到非 Kubernetes 的 workload 上。这很有用，因为作为平台工程师，除了 Kubernetes 你还会用 CI/CD 系统、基础设施即代码（IaC）工具、serverless workload 和其他云服务。现在你可以用 Kyverno 的声明式策略，在所有这些系统上施加统一的治理。
- [**Vitess 18 正式可用**](https://planetscale.com/blog/announcing-vitess-18)。这个项目为 MySQL 提供分片中间件，并提供用于部署、扩缩容和管理大型集群的工具。

在这一期节目里，我们还把镜头对准了 Istio——这个流行的服务网格开源项目最近刚达到 CNCF 毕业阶段。我们画出了服务网格的全景图，然后深入 Istio 所在的星系，展开它的架构、特性，以及 Ambient 方向上的路线图。能与 Lin Sun 讨论这些是件很荣幸的事——她是《Istio Ambient Explained》的作者，也是《Istio Explained》的合著者。我正在写另一篇回顾文章来记录那部分内容，敬请期待。

此外，关于 KubeCon North America 2023 现场所见所闻，我们还有更多内容。可以在 [YouTube](https://www.youtube.com/watch?v=bxnDH6LH-cA) 上观看这期节目，也请留意它即将在你常用的播客平台上线。

想进一步了解如何最大化利用你喜欢的开源可观测性工具，[可以注册免费试用，看看 Logz.io Open 360™ 能提供什么帮助](https://logz.io/lp/free-trial/)。

## 总结

- **可观测性三件大事都发生在同一年**：Fluent Bit 2.2（日志侧补齐节点指标与 YAML 配置）、OTel Logging GA（三大信号齐备）、OTLP 1.0（传输协议固化），三者共同构成「统一遥测管道」成型的时间点。
- **Fluent Bit 的增长曲线比版本更值得注意**：109 亿次下载里 80% 集中在 18 个月内，说明日志采集层的需求在 2022–2023 年集中爆发。
- **OTLP 的采用进度决定了生态格局**：Jaeger 已原生支持，Prometheus 正在跟进——一旦主流后端都直接吃 OTLP，厂商自有的 agent 协议就会被挤压。
- **semconv 的稳定比协议稳定更难**：HTTP conventions 是第一个稳定的语义约定，与 ECS 的收敛意味着跨厂商的字段命名之争有了初步答案。
- **策略引擎正在越出 Kubernetes 边界**：Kyverno 支持 JSON payload，反映的是平台工程师的实际工作面——K8s 只是他们治理的多个系统之一。
- **Istio 毕业 + Ambient 是服务网格的下一章**：具体架构细节原文留给了另一篇回顾，本文只做提及。

一句话概括：2023 年是云原生「标准层」收口的一年——协议、语义约定、采集器都从实验态走向稳定态。
