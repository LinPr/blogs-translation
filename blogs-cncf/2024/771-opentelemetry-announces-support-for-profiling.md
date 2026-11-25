# OpenTelemetry 宣布支持 profiling

> 原文标题：OpenTelemetry announces support for profiling
> 原文链接：https://www.cncf.io/blog/2024/03/19/opentelemetry-announces-support-for-profiling/
> 发布日期：2024-03-19

---

## 核心要点

- OpenTelemetry 把 **profiling 数据模型合并进规范**（OTEP 0239），并计划在 2024 年内推进到稳定实现；Profiling SIG 成立于 2022 年 KubeCon EU（Valencia），恰好两年。
- 2023 年 logs、metrics、traces 三个信号已完成稳定，profiling 是第四个。
- 关键差异点是**双向关联**：profiles 可以与其他信号互链，从 CPU/内存尖刺直接下钻到具体函数或代码行，反之亦然。
- Elastic [承诺捐出](https://github.com/open-telemetry/community/issues/1918)其基于 eBPF 的专有 profiling agent；Splunk 已启动[捐出 .NET profiler](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/pull/3196)的流程。
- 社区规模：每月**超过 1000 名**独立开发者贡献，来自**超过 180 家公司**；最流行的仓库月下载量超过 **3000 万**次。
- 已采纳 OTel 标准的项目包括 Apache Kafka（KIP-714）等，并与 OpenFeature、OpenSearch 加深集成。

## 导读

这篇文章讲的是 OpenTelemetry 在打通「第四种信号」上的一个里程碑：profiling 的数据模型进入规范，稳定实现被排在当年。它要回答的问题是——当 traces 告诉你哪个服务慢了、metrics 告诉你哪个资源被打满了，为什么还不够？答案是你仍然不知道具体是哪几行代码在消耗资源。profiling 补的正是这一段，而 OTel 的做法不是另造一套孤立的采集体系，而是让 profile 与既有的 resource、trace、log 建立双向链接。文章同时交代了两家厂商的代码捐赠和社区规模数据，这些是判断「这件事会不会真的落地」的关键依据。

---

2023 年，OpenTelemetry 宣布 [logs、metrics 和 traces](https://www.cncf.io/blog/2023/11/07/opentelemetry-at-kubecon-cloudnativecon-north-america-2023-update/) 已达到稳定状态。虽然这是项目成立之初的目标，但要兑现「为云原生应用提供内建可观测性」的愿景，我们需要持续与社区一起演进。今年，我们很荣幸地宣布：恰好在 Profiling SIG 于 2022 年瓦伦西亚 KubeCon + CloudNativeCon Europe 上成立两年之后，我们朝这个目标迈出了一大步——把 profiling 数据模型合并进规范，并在今年推进到稳定实现！

## 什么是 profiling？

Profiling 是一种在运行时动态检视应用代码行为与性能的方法。持续 profiling 让你获得代码层面的资源使用洞察，并允许这些 profiling 数据被长期存储、查询与分析，且可以跨不同属性进行。对开发者与性能工程师而言，这是理解代码中究竟发生了什么的重要手段。OpenTelemetry 的 [profiling 信号](https://github.com/open-telemetry/oteps/blob/main/text/profiles/0239-profiles-data-model.md)在这一领域既有工作的基础上做了扩展，并且是业界首次把 profiles 与应用和基础设施的其他遥测信号连接起来。这让开发者与运维人员能够把服务中的资源耗尽或糟糕的用户体验，关联到不仅仅是受影响的具体服务或 Pod，而是最该为此负责的函数或代码行。

我们很高兴看到业界对这一愿景的接纳，许多组织走到一起共同定义 profiling 信号。具体来说：

- Elastic [承诺捐出](https://github.com/open-telemetry/community/issues/1918)其基于 eBPF 的专有 profiling agent
- Splunk 已启动[捐出基于 .NET 的 profiler](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/pull/3196)的流程

这些捐赠都进入本项目，以加速 OpenTelemetry profiling 的交付与实现。

## 这对用户意味着什么？

Profiles 将支持自身与 logs、metrics、traces 等其他信号之间的双向链接。你可以轻松地从资源遥测跳到对应的 profile。例如：

- 从 metrics 到 profiles：你可以从 CPU 或内存使用量的尖刺，跳到正在消耗该资源的具体代码片段
- 从 traces 到 profiles：你不仅能看到延迟发生在服务中的什么位置，当该延迟由某些代码引起时，它也会反映在挂到 trace 或 span 上的 profile 里
- 从 logs 到 profiles：日志通常给出「出问题了」的上下文，而 profiling 让你从「只是记录到某件事」（比如 Out Of Memory 错误）走到「看到究竟是哪部分代码在吃内存」

这些只是几个例子，而且这些链接是双向的。更一般地说，profiling 让用户能以极少的额外代码与投入，查询并理解应用的一个全新维度，从而兑现可观测性的承诺。

下面的示意图展示了 profile 与三种既有信号之间的双向关联：

{{< figure src="/images/posts/cncf/771-opentelemetry-announces-support-for-profiling/01-profile-correlation.svg"
    caption="Profiles 与 metrics、traces、logs 的双向关联：任一信号都可以作为起点，指向同一份按 resource 与时间戳定位的 profile 数据。" >}}

> 💡 **译注**：这里的关键不是「多了一种信号」，而是「多了一个能定位到代码行的维度」。traces 和 metrics 都止步于「服务 / Pod / 接口」这一层抽象，它们是分布式视角的；profiling 是单进程内视角的，天然知道栈帧和行号。两者通过 resource 属性（服务名、Pod、进程）对齐，才有了从「哪个服务慢」跳到「哪一行慢」的可能。反过来说，如果 profile 不带上统一的 resource 标识，它就只是一份孤立的性能采样文件——所以 OTel 把 profile 定义成带 resource 的信号，而不是新增一种独立格式。

## 一个正在运转的社区

如果没有每天投入 OpenTelemetry 的贡献者，这项工作不可能实现。我们最近达成了一个新里程碑：每月有超过 1000 名独立开发者为本项目贡献，代表超过 180 家公司。在我们最流行的若干仓库上，OpenTelemetry 每月有超过 3000 万次下载，并且不断有新的开源项目采纳我们的标准，包括 [Apache Kafka](https://cwiki.apache.org/confluence/display/KAFKA/KIP-714%3A+Client+metrics+and+observability) 以及[几十个其他项目](https://opentelemetry.io/ecosystem/integrations/)。除既有的与 Kubernetes、Thanos、Knative 等项目的集成之外，我们还在加深与 CNCF 内外其他开源项目的集成，例如 [OpenFeature](https://openfeature.dev) 和 [OpenSearch](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/23611)。

随着我们继续实现并稳定既有的 tracing、metrics 和 log 信号，同时增加对 profiling、客户端 RUM 等的支持，2024 年有望成为 OpenTelemetry 又一个重要年份。现在正是参与进来的好时机——访问我们的[网站](https://opentelemetry.io)了解更多！

---

## 总结

- **profiling 补的是 traces/metrics 的最后一公里**。前两者能定位到服务和接口，但要落到函数与代码行，必须有进程内的采样数据；双向关联让这个跳转成为可能。
- **规范合并 ≠ 实现稳定**。这次公布的是数据模型进入规范 + 年内推进稳定实现，评估生产可用性时要区分「规范存在」与「SDK/Collector 有稳定实现」两件事。
- **厂商捐赠是落地速度的关键变量**。Elastic 的 eBPF agent 与 Splunk 的 .NET profiler 直接决定了 Linux 与 .NET 两条主流路径上有没有成熟实现可用。
- **resource 标识是关联的前提**。profile 必须携带统一的 resource 属性，否则无法与其它信号对齐——这也是它被定义成 OTel 信号而非独立格式的原因。
- **社区规模是判断生态成熟度的硬指标**。每月 1000+ 贡献者、180+ 公司、3000 万+ 月下载量，说明这个标准已经越过了「实验性」的门槛。
