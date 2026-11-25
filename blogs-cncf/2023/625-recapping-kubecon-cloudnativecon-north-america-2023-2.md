# 回顾 KubeCon + CloudNativeCon North America 2023

> 原文标题：Recapping KubeCon + CloudNativeCon North America 2023
> 原文链接：https://www.cncf.io/blog/2023/12/04/recapping-kubecon-cloudnativecon-north-america-2023-2/
> 发布日期：2023-12-04
> 原文作者：Dotan Horovits

---

## 核心要点

- OpenTelemetry 的 Logging 信号在本次大会上宣布 GA，至此 logs、metrics、traces 三大信号全部可用于生产环境。
- OTLP 升到 1.0，Jaeger 已原生接入，Prometheus 正在跟进；HTTP 语义约定成为首个宣布稳定的 OTel SemConv。
- Fluent Bit 发布 v2.2，新增 YAML 配置与仿 Prometheus Node Exporter 的节点指标采集，累计下载量 109 亿次，其中 80% 来自最近 18 个月。
- Kyverno 的策略引擎开始支持非 Kubernetes 负载（直接作用于 JSON payload），把治理范围从集群扩到 CI/CD、IaC 与 serverless。
- 其余值得记的版本：Crossplane v1.14（700+ commit）、Vitess 18 GA、Istio 完成 CNCF 毕业。

## 导读

KubeCon NA 2023 在芝加哥办完，真正重要的消息往往不在 keynote 里，而在同期的 ObservabilityDay、IstioDay、WASMDay 以及各个项目的发布公告里。这一期 OpenObservability Talks 由远程参会的 Dotan Horovits 与线下到场的 Lin Sun（solo.io 开源总监、Istio TOC 成员）对谈，把可观测性与服务网格两条线的重点捞了一遍。文中给出的是带版本号的清单：哪个信号 GA 了、哪个协议到 1.0 了、哪个工具下载量到了什么量级。对想知道「这一年云原生地基发生了什么变化」的读者，这是一份足够具体的快照。

---

如果你错过了芝加哥的 KubeCon North America 2023，或者你人到了现场却把更多时间花在了「走廊交流」上，那你可能漏掉了这场展会放出来的一些重要消息。

我们在最新一期的 OpenObservability Talks 里，盘了一遍开源云原生与可观测性领域的重大事件。

我是远程参会的，而这一期的嘉宾是线下到芝加哥现场的：Lin Sun，[solo.io](https://www.solo.io/) 的开源总监，同时是 [Istio](https://istio.io/) 指导委员会与技术监督委员会（TOC）成员。她也同样是 Cloud Native Computing Foundation（CNCF）大使，并且刚刚被提名 CNCF 网络技术咨询组的联合主席。

在这一期里，我们梳理了 KubeCon——Kubernetes 与云原生技术领域的旗舰活动——以及它那些值得注意的同址活动的最新亮点，包括 ObservabilityDay、IstioDay 和 WASMDay。从最前沿的创新到行业洞察，覆盖面拉得比较宽。

## Fluent Bit 发布 v2.2，下载量逼近 110 亿

在 ObservabilityDay 上，Fluent Bit 宣布发布 v2.2。这个非常流行的日志发送与采集工具，现在支持 YAML 配置，并且能够从 Linux、MacOS、Windows 等平台采集 node exporter 指标——灵感来自 Prometheus Node Exporter。

令人惊讶的是，Fluent Bit 的作者 Eduardo Silva 还在他的演讲中宣布，Fluent Bit 的下载量已达到 109 亿次，其中 80% 发生在最近 18 个月内。

Fluent Bit 计划在 2024 年 3 月巴黎的下一届 KubeCon 上发布 v3.0。想了解 Fluent Bit 和 FluentD 的更多动态，我最近请 Eduardo Silva 上了一期 OpenObservability Talks，可以在[这里](https://logz.io/blog/whats-new-with-fluentd-fluentbit/?utm_source=devrel&utm_medium=devrel)找到。

> 💡 **译注**：为什么 Fluent Bit 支持 YAML 配置值得单独说一句？Fluent Bit 历史上的配置格式是自定义的、类 INI 的 `[SECTION]` 语法，表达能力够用但难以程序化生成和校验——而 Kubernetes 生态里几乎一切配置都是 YAML。改成 YAML 之后，配置可以被 Helm chart、Kustomize、ConfigMap 以及各类策略引擎直接处理，也才能纳入 GitOps 的校验链路。这类「配置格式对齐」的改动看起来不起眼，实际决定了工具能不能融进现代交付流水线。

## OpenTelemetry Logging 达到通用可用

OpenTelemetry 那边也有大新闻——它是 CNCF 增长最快的项目，规模仅次于 Kubernetes。使用 OTel 的 Logging 现在已达到通用可用（GA）。这意味着可观测性遥测的三大支柱——logging、metrics、traces——现在都可以用 OTel 上生产了。

这是 OTel 对「提供统一云原生遥测框架」这一承诺的兑现。

Logging 目前在 OTel 中已支持多种语言，Java、.Net、C++ 和 PHP 的客户端库均已稳定。

## OpenTelemetry Protocol（OTLP）达到 1.0

这一年的另一个亮点是 [OpenTelemetry Protocol（OTLP）达到 1.0 版本](https://www.linkedin.com/posts/horovits_release-release-version-100-open-telemetry-activity-7081712825324216320-KDNc/?utm_source=share&utm_medium=member_desktop)。这巩固了它作为稳定基础的地位，我们也很高兴看到它在开源世界里的采用度持续上升。值得注意的是，Jaeger 已经原生集成了 OTLP，Prometheus 也在朝这个方向走。

在 OTel 的其他消息里，[它的 HTTP 语义约定已被宣布为稳定](https://opentelemetry.io/blog/2023/http-conventions-declared-stable/)。这是 OpenTelemetry 首个达到稳定状态的语义约定，其中包含了与 Elastic Common Schema 收敛之后带来的增强。[这里还有一篇我写的可观测性开放标准综述](https://horovits.medium.com/the-rise-of-open-standards-in-observability-highlights-from-kubecon-13694e732c97)。

> 💡 **译注**：把三大信号 + 一个协议放在一起看，意义才清楚：过去 traces 一套 SDK、metrics 一套 SDK、logs 又是一个独立 agent，字段命名各说各话，跨信号关联只能靠时间戳硬对。OTLP 1.0 的意义不在于「又多了一个协议」，而在于它把三种信号收敛到同一条传输通道、同一套 Resource 语义上——一条 trace 和它对应的日志、指标因此可以共享同一组 `service.name`、`k8s.pod.name` 属性，关联从「猜」变成了「查」。这也是 Jaeger、Prometheus 这类既有后端愿意原生接入 OTLP 的根本原因：接入一次，三种信号全通。

以下是 KubeCon NA 其他值得注意的消息：

- [**CNCF 发布了 OTel 项目历程报告**](https://www.cncf.io/reports/opentelemetry-project-journey-report/)，其中有一些惊人的数字：超过 1.1k 家公司、9.1k 名个人贡献代码，累计产生数万次 commit 与 pull request。从 2019 年 OpenTracing 与 OpenCensus 合并至今，OTel 的跃升放到任何开源项目的尺度上都是惊人的。
- [**Crossplane 发布 v1.14**](https://blog.crossplane.io/crossplane-v1-14/)，这是迄今最大的一个版本，超过 700 次 commit。团队重点改善了开发者体验、CLI 以及更多特性。
- [**Kyverno 走出 Kubernetes**](https://www.cncf.io/blog/2023/11/06/kyverno-expands-beyond-kubernetes/)：这个开源策略引擎最初是为 Kubernetes 构建的。现在它通过支持作用于 JSON payload 的策略，扩展到了非 Kubernetes 负载。这一点很有用，因为作为平台工程师，除了 Kubernetes 你还会用到 CI/CD 系统、基础设施即代码（IaC）工具、serverless 负载以及其他云服务。现在你可以用 Kyverno 的声明式策略，在所有这些系统上施加统一的治理。
- [**Vitess 18 正式 GA**](https://planetscale.com/blog/announcing-vitess-18)。这个项目为 MySQL 提供分片中间件，也提供用于部署、扩缩容和管理大型集群的工具。

在这一期里，我们还把镜头对准了 Istio——这个流行的服务网格开源项目最近刚完成 CNCF 毕业。我们先画出服务网格的版图，再钻进 Istio 的星系，梳理它的架构、特性，以及 Ambient 的路线图方向。能和 Lin Sun 讨论这些是一种荣幸——她是《Istio Ambient Explained》的作者，也是《Istio Explained》的合著者。这部分我单独写成了一篇[博客](https://logz.io/blog/istio-abmient-mesh-service-mesh/)。

此外，关于 KubeCon North America 2023 的所见所闻还有更多内容。可以在 [YouTube](https://www.youtube.com/watch?v=bxnDH6LH-cA) 上看这一期，播客版本也很快会在你常用的播客平台上线。

想了解更多？收听 OpenObservability Talks 最新一期的完整讨论：*[KubeCon NA Highlights and Istio Spotlight](https://podcasters.spotify.com/pod/show/openobservability/episodes/KubeCon-NA-Highlights-and-Istio-Spotlight-with-Lin-Sun---OpenObservability-Talks-S4E06-e2c4j9l)*。

想了解如何把常用的开源可观测性工具用得更充分，[看看 Logz.io Open 360™ 能帮上什么忙，今天就注册免费试用](https://logz.io/lp/free-trial/)。

---

## 总结

- **2023 年是 OTel 的「收口年」**：三大信号全部 GA、OTLP 到 1.0、首个 SemConv 稳定，三件事叠在一起才构成「可以用一套东西上生产」的完整答案，单独看任何一条都不够。
- **协议稳定比功能丰富更关键**：OTLP 1.0 之后 Jaeger 原生接入、Prometheus 跟进，说明生态的分歧点在传输与语义层，而不在采集能力上。
- **Fluent Bit 的 YAML 支持是生态对齐的典型动作**：配置能进 Git、能被策略引擎校验，比多一个采集器功能更能决定它在流水线里的位置。
- **Kyverno 的边界扩张值得平台团队注意**：策略引擎作用于 JSON payload，意味着治理对象从「集群里的资源」变成「所有能产出 JSON 的交付环节」，治理点因此前移。
- **版本号要落到具体收益上**：Crossplane 700+ commit 指向开发者体验，Vitess 18 指向 MySQL 分片运维，Istio 毕业指向服务网格的生产成熟度——把版本号和它改善的那件事对上，才算真的读懂了发布说明。
- 一句话：这一年的云原生变化大多不是新东西冒出来，而是旧东西终于稳下来、并开始互相接上。
