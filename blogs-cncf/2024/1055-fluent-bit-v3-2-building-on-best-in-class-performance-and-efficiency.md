# Fluent Bit v3.2：在性能与效率的顶级水准上继续前进

> 原文标题：Fluent Bit v3.2: Building on best-in-class performance and efficiency
> 原文链接：https://www.cncf.io/blog/2024/12/04/fluent-bit-v3-2-building-on-best-in-class-performance-and-efficiency/
> 发布日期：2024-12-04

---

## 核心要点

- v3.2 把 **SIMD** 变成日志处理与解析的默认能力，用户无需任何配置即可获得性能提升，同时输入、输出与处理环节继续默认多线程。
- 新增 **blob** 信号类型：Fluent Bit 从「只搬机器与可观测性数据」扩展到能搬图片、视频、文件这类二进制大对象，典型场景是 AI 训练数据收集。
- 新增 **eBPF** 输入能力：可直接跑 eBPF 程序（tracepoints、syscall、uprobes、xdp/socket、性能计数器）把数据注入管道，并可与 Falco、Tracee 等 CNCF eBPF 项目集成。
- OTel 侧补上两块拼图：**OpenTelemetry Envelope processor** 让任意日志源自动转成 OTel schema，**Content Modifier** 开始识别 OTel 的 resource 与 scope，可在 OTel 日志模型下做富化与改写。
- **YAML 支持补全**：解析器、配置、processor、settings 全链路支持 YAML，与 Kubernetes 资源共用一套配置语言。
- 项目累计下载量从 2022 年的 10 亿增长到今天的 **150 亿+**。

## 导读

Fluent Bit 最初是 Fluentd 的「轻量版」——为那些资源太紧张、跑不动 Fluentd 的 IoT 设备与容器而做。六年之后，它已经长成一个能采集日志、指标、链路，并做流内处理与多路路由的通用数据管道。v3.2 这个版本的四个看点很清晰：SIMD 与多线程带来的默认性能提升、blob 信号类型、eBPF 输入、以及与 OTel 和 YAML 的互操作能力。对正在把采集层从「自家 Agent」迁向「标准协议」的团队来说，最后一组能力可能比性能数字更重要。

---

## 新版本：Fluent Bit v3.2

本周 Fluent Bit 的维护者们宣布发布 Fluent Bit v3.2。这个版本带来大幅的性能改进、更高的效率、新的信号类型支持，以及针对 OpenTelemetry、YAML 与 eBPF 的新能力。借助 v3.2，Fluent Bit 项目继续创新，交付可观测性与安全团队应对复杂需求所需的新能力与生态集成。

Fluent Bit 基于 Fluentd 的最佳实践与经验构建，诞生目标是做一个轻量版本，能够从物联网（IoT）设备与容器中采集并转发日志——在这些场景里，由于系统资源有限，部署 Fluentd 并不现实。

自诞生以来，Fluent Bit 不断扩展能力：采集日志、指标与链路，提供流内处理与多路路由能力，等等。

在 2019 年成为 CNCF 毕业项目之后，Fluent Bit 于 2022 年达到 10 亿次下载；此后采用量一路飙升，从 10 亿增长到今天的 150 亿次以上。这一增长在很大程度上由 Kubernetes 的普及以及 Fluent Bit 对云原生环境的兼容性推动。

**Fluent Bit 在全球被广泛采用的主要驱动因素包括：**

- **为云原生而设计**：微服务如今是交付云原生应用事实上的架构。凭借低内存与低 CPU 占用，[Fluent Bit](https://docs.chronosphere.io/pipeline-data/route/plugins/source-plugins/fluent-bit) 针对这类环境做了优化。
- **为 Kubernetes 与容器而构建**：Fluent Bit 能高效处理大量数据。由于其可伸缩性，Fluent Bit 被内嵌进主流 Kubernetes 发行版，包括来自 AWS、GCP 与 Azure 的发行版。
- **可观测性与安全数据比以往更重要**：企业越来越多地存储与分析事件数据，作为可观测性与安全工作的一部分，以降低应用停机时间与事件响应时长。

## 先看 Fluent Bit v3.2 的 TLDR：

1. 借助 SIMD 与多线程带来性能改进
2. 新增 Blob 信号类型支持
3. Fluent Bit + eBPF
4. 通过新的 OTel 与 YAML 能力构建可互操作的生态

### 1. 借助 SIMD 与多线程带来性能改进

Fluent Bit 的吞吐与资源占用本已是同类最佳，v3.2 又引入了内部增强来优化日志文件的处理，并调整了默认配置，确保开箱即获得最佳性能。

![Fluent Bit v3.2 性能概览](https://chronosphere.io/wp-content/uploads/2024/11/1FluentBitv3.2-1024x538.png)

在 v3.2 中，Fluent Bit 默认就带上了面向日志处理与解析的 **SIMD**（Single Instruction Multiple Data，单指令多数据）支持，用户无需做任何额外工作，就能从这个版本立即获得性能收益。

此外，3.2 在既有基础上延续了默认多线程：输入、输出，以及对日志、指标、链路等可观测性信号类型的处理都走多线程。

> 💡 **译注**：SIMD 对日志管道特别有效的根本原因是——日志解析是典型的「对同一个分隔符/正则反复做逐字节比较」，天然可以并行成 16 字节或 32 字节一批。但要拿到收益，前提是编译产物真的启用了这些指令集；在 ARM64 或较老的 x86 机器上，官方镜像可能走了不同的编译路径，所以升级后建议用自己的真实日志做一次吞吐对比，而不是默认「版本升了就一定更快」。

### 2. 新增 Blob 信号类型支持

Fluent Bit 3.2 包含两类新信号：**blob** 与 **eBPF**。Fluent Bit 传统上被用来搬运 PB 级的机器数据与可观测性数据，而用户的新需求里出现了照片、视频、文件这类二进制数据。一个常见场景是——AI 公司需要搬运大量图片与视频，用来训练它们的模型。

![Blob 信号类型示意](https://chronosphere.io/wp-content/uploads/2024/11/2FluentBitv3.2-1024x571.png)

有了 blob 信号支持，Fluent Bit 可以用于把海量文件搬到 Azure Blob 这类存储目的地。这对需要收集与处理照片、视频文件的应用尤为重要。除 AI 之外，这类场景还包括自动驾驶、交通、医疗、零售、工业自动化等。Fluent Bit 为企业提供了一种开箱即用的方式来收集这些数据，并能把它们发送到多个后端。

### 3. Fluent Bit + eBPF

**eBPF**（Extended Berkeley Packet Filter）为 Fluent Bit 带来了安全与高级可观测性方面的新能力。在 v3.2 中，Fluent Bit 增加了运行 eBPF 程序把数据注入管道的能力。

## Fluent Bit 如何从 eBPF 中获益

- 利用内核中已有的 tracepoint 与 tracing hook 来扩展输入事件生成器的种类
  - `in_docker_events`
  - `in_kubernetes_events`
  - […]
- 追踪来自所有系统调用的事件
- 通过 uprobes 与 ftrace tracing point 追踪来自其他用户态程序的事件
- 追踪并洞察 xdp/socket 信息
- 追踪并洞察性能计数器
- 允许用户加载自定义 eBPF 程序以满足定制需求
- 不依赖外部追踪工具

这包括开箱即用的 eBPF 能力，让用户接入自己的 eBPF 程序。新的 eBPF 能力还提供集成，让开发者能接入其他 CNCF eBPF 项目，例如 Falco 与 Tracee，以支持安全场景。

下图示意 v3.2 的管道结构：

{{< figure src="/images/posts/cncf/1055-fluent-bit-v3-2-building-on-best-in-class-performance-and-efficiency/01-v32-pipeline.svg"
    caption="Fluent Bit v3.2 的 pipeline：输入端新增 eBPF 与 blob 两类来源，处理端新增 OTel Envelope 与 Content Modifier，输出端可发往 OTel 后端或 Azure Blob 这类对象存储。" >}}

### 4. 通过新的 OTel 与 YAML 能力构建可互操作的生态

自诞生以来，Fluent Bit 就被设计为可扩展、并能与该领域最好的技术互操作。

Fluent Bit 的原始作者 Eduardo Silva 表示：「从一开始，Fluent Bit 就是为集成业界顶级技术与开源标准而构建的，让用户能搭出最适合自己的技术栈。」

随着 OpenTelemetry 协议成为可观测性的标准，Fluent Bit 也在持续与 OTel 做集成与标准化，包括提升在日志、指标与链路上的兼容性。

Fluent Bit 与 OTel 的互操作性意味着团队可以为自己的需求挑选最合适的技术。例如，假设某位开发者需要一个比 OTel Collector 更轻、性能更好的 Agent，但同时需要能把数据转成 OTel 格式。

现在，这位用户可以用 Fluent Bit Agent 采集数据，然后借助 OTel Envelope processor 把日志转换成 OTel 后端所需的正确格式。

![Fluent Bit 与 OTel 后端的关系](https://chronosphere.io/wp-content/uploads/2024/11/4FluentBitv3.2-1024x391.png)

对于（1）正在迁移到开源标准，以及（2）正在落地 OpenTelemetry 协议的用户来说，Fluent Bit 与 OTel 的互操作性尤其重要。Fluent Bit v3.2 引入了以下 OTel 能力：

1. **OpenTelemetry Envelope processor**。Envelope processor 增强了对非原生 OpenTelemetry 数据的处理。新的 OpenTelemetry Envelope processor 让任意 Fluent Bit 日志源都能自动转换成 OTel schema，用户侧无需额外工作。这使得用户能够把非 OpenTelemetry 的日志发送到 OpenTelemetry 后端。
2. **面向 OpenTelemetry 日志的 Content Modifier**。通过 Content Modifier 的增强，用户现在能识别更多 OTel 数据，包括 resource 与 scope。用户因此可以管理 OpenTelemetry 的日志、resource 与 scope，并在 OTel 日志 schema 下对日志做富化或转换。

YAML 方面的新增能力也让开发者更容易采用并利用 Fluent Bit。很多开发者都知道，多年来 YAML 一直是 Kubernetes 配置以及许多其他应用的标准。

![Fluent Bit 的 YAML 配置能力](https://chronosphere.io/wp-content/uploads/2024/11/5FluentBitv3.2-1024x801.png)

此前的 Fluent Bit 版本已经具备一定的 YAML 兼容性，而 Fluent Bit v3.2 现在在管道的每个环节都完整支持 YAML，包括解析器、配置、processor 与 settings。

这让 Fluent Bit 与 Kubernetes 资源可以共用同一种统一的配置语言，意味着开发者不需要在 Fluent Bit 里重新做一遍工作。

> 💡 **译注**：OTel Envelope processor 解决的是一个很实际的「最后一公里」问题：大量存量日志采集配置是 Fluent Bit 的 `[PARSER]`/`[OUTPUT]` 格式，要迁到 OTel 后端不可能一夜之间重写。Envelope processor 在**不改变采集侧配置**的前提下，把记录包装成 OTel 的 `resourceLogs`/`scopeLogs` 结构——注意它做的是「schema 语法层面的适配」，而不是语义映射：日志字段叫什么，仍然取决于你原本的 parser。真正的 SemConv 对齐还得自己加 processor。

## 结论

Fluent Bit v3.2 在云原生可观测性领域推进了性能、通用性与互操作性的边界。凭借 SIMD 支持、eBPF 集成以及完整的 OpenTelemetry 兼容性这类重要增强，这个版本确保 Fluent Bit 继续满足当今可观测性与安全团队不断演变的需求。无论你是在搬运大规模数据集，还是优化 Kubernetes 工作流，Fluent Bit v3.2 都能帮你用更少的资源做成更多的事。

## 准备开始了吗？

- [升级到 Fluent Bit v3.2](https://docs.fluentbit.io/manual/installation/getting-started-with-fluent-bit)
- [通过 Fluent Bit Academy 了解更多](https://chronosphere.io/fluent-bit-academy)
- [为项目做贡献](https://github.com/fluent/fluent-bit)

Chronosphere 是一家领先的可观测性公司，帮助客户降低数据复杂度与数据量、优化成本、更快地修复问题。访问：[chronosphere.io](https://chronosphere.io)。

---

## 总结

- **默认配置的变化往往比新功能影响更大**：SIMD 与多线程变成默认，意味着大多数用户只要升级镜像就能获得收益，同时也意味着升级前应该重跑一次基准测试，确认自己的机器架构与日志形态确实吃到了这部分收益。
- **blob 支持是一次定位转变**：从「日志/指标/链路的搬运工」扩展到「任意二进制对象的搬运工」，直接把 Fluent Bit 放到了 AI 数据准备管道上，这是 v3.2 里最容易被低估的一条。
- **eBPF 输入补上了「无侵入采集」**：不再依赖应用侧埋点或外部 strace，就能拿到系统调用、socket 与内核事件；与 Falco/Tracee 的集成让安全团队可以复用同一个采集层。
- **OTel 互操作的关键是「不要求重写」**：Envelope processor + Content Modifier 的组合，让存量 Fluent Bit 配置可以平滑对接 OTel 后端，这是迁移项目能否推进的决定性因素。
- **YAML 全链路支持降低的是「认知切换成本」**：一套配置语言同时描述 Fluent Bit 管道与 Kubernetes 资源，Helm chart 里不用再混两种语法。
- 一句话：v3.2 的四个变化分别对应性能、数据类型、采集方式、生态标准——前者省资源，后三者扩大适用面。
