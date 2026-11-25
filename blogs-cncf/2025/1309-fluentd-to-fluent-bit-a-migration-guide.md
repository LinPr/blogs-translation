# 从 Fluentd 迁移到 Fluent Bit：迁移指南

> 原文标题：Fluentd to Fluent Bit: A migration guide
> 原文链接：https://www.cncf.io/blog/2025/10/01/fluentd-to-fluent-bit-a-migration-guide/
> 发布日期：2025-10-01
> 原文作者：Anurag Gupta（Fluent Bit Maintainer、Field Architect，Chronosphere）

---

## 核心要点

- 同样资源投入下，Fluent Bit 能处理的日志量是 Fluentd 的 10–40 倍，具体倍数取决于所用插件。
- 根因是架构差异：Fluentd 用 Ruby 编写、插件以 Ruby Gem 形式后装；Fluent Bit 用 C 编写、插件全部编进核心二进制。
- 多路输出不再复制数据流：Fluent Bit 的缓冲区只存一份，多个 output 插件订阅同一份数据，因此没有 Fluentd `copy` 带来的资源翻倍与配置爆炸。
- 自定义处理从 `enable_ruby` 换成 Lua，可支撑 100+ TB/day 规模；自定义插件用 Go 编写（正在推进 WebAssembly 路线）。
- 迁移不需要一次性完成：先理解 Fluentd 的部署形态与数据流向，再逐个插件、单条路由地验证，期间两套 agent 可以共存。
- 迁移的顺带收益是架构升级的机会——把重处理下沉到中间层的 Telemetry Pipeline，agent 只负责采集。

## 导读

Fluentd 诞生 14 年，至今仍是最广泛部署的日志采集方案之一；但当遥测数据量把企业压得喘不过气时，性能与格式支持就成了硬约束。Fluent Bit 的两位维护者在这篇文章里正面回答维护者最常被问的三个问题：怎么迁、要注意什么、迁了能拿到什么业务价值。文章从两个项目的语言与插件模型讲起，逐项对比性能、路由、信号覆盖、自定义处理、监控的实现差异，然后给出按部署形态（agent、DaemonSet、aggregator）拆分的迁移步骤和配置、插件、处理逻辑三方面的检查清单。

---

Fluentd 诞生于 14 年前，至今仍是企业里部署最广泛的日志采集技术之一。它的分布式插件架构与高度宽松的许可证，使它顺理成章地进入 [Cloud Native Computing Foundation (CNCF)](https://www.cncf.io/)，并成为毕业项目。

然而，被遥测数据淹没的企业现在要求的是更高的性能、对不断演进的 schema 与格式的原生支持，以及更强的处理灵活性。[于是 Fluent Bit 登场](https://chronosphere.io/fluent-bit/)。

## 什么时候迁、为什么要迁？

[Fluent Bit](https://chronosphere.io/learn/fluent-bit-v4-0/)最初作为 [Fluent 生态](https://fluentbit.io/)里的子项目成长，后来从 Fluentd 的「日志」扩展到支持全部遥测类型——logs、metrics、traces。如今 Fluent Bit 的流行度已超过 Fluentd：部署量超过 150 亿，Amazon、Google、Oracle、Microsoft 等公司都在用（仅举几例）。

Fluent Bit 也与 OpenTelemetry 的 signal、格式与协议完全对齐，这意味着随着遥测数据形态的演进，用户可以持续处理下去。

作为这两个项目的维护者，我们被问得最多的是：

- 怎么迁移？
- 有哪些坑要小心？
- 迁移能带来什么业务价值？

本文用示例来回答这些问题。我们希望「从 [Fluentd 迁到 Fluent Bit](https://chronosphere.io/fluent-bit-academy/)」成为一个容易做出的决定。

### 为什么要迁？

用户从 Fluentd 转向 Fluent Bit，通常出于这些原因：

- 在现有资源不变的前提下获得更高性能
- 完整支持 OpenTelemetry 的 logs、metrics、traces，同时也支持 Prometheus 格式的 metrics
- 配置更简单，且能把数据路由到多个目的地
- 添加自定义处理规则的速度更快
- 内置监控，能更好地看清性能与数据流

## Fluentd 与 Fluent Bit 的差异

### 背景

要理解两个项目的全部差异，先要理解各自的背景，以及它们被造出来时面对的时代。Fluentd 主要用 Ruby 编写，最初是为了帮用户把数据推送到 Hadoop 这类大数据平台。它采用分布式架构：先安装主程序，再安装并部署插件。

Fluent Bit 则用 C 编写，专注在小型系统（容器、嵌入式 Linux）上做到极致性能。它从 Fluentd 的插件机制里吸取了教训，转而采用完全内置的插件——插件是核心二进制的一部分。

### 性能

从 Fluentd 切到 Fluent Bit，最直观的差异与主要价值就是性能。使用 Fluent Bit 后，同样的资源能处理的日志量可以达到原来的 10 到 40 倍，具体取决于你用的插件。

Fluent Bit 从零开始就是为极致性能而写的，目标是尽可能快地把数据送出、供分析使用。后来发现性能余量足够，于是又加入了更多边缘处理能力，同时没有偏离「让 agent 尽可能快」这一目标。

### 路由

Fluent Bit 的其他部分，也是从 Fluentd 遇到的问题里演化出来的，比如缓冲与路由。在 Fluentd 里，多路输出（multirouting）是后补的能力，用户需要「复制」数据流才能把数据路由到多个点。

这让配置管理成了噩梦，而且本质上让被路由的数据多了一份资源开销。

在 Fluent Bit 里，缓冲区只存一份，因此多个插件可以「订阅」同一个数据流。数据存一次、被多方订阅，于是多路输出不再需要牺牲性能，也不用被配置折磨。

{{< figure src="/images/posts/cncf/1309-fluentd-to-fluent-bit-a-migration-guide/01-fluentd-vs-fluent-bit.svg"
    caption="Fluentd 的多路输出靠复制数据流实现，每复制一份就多一份缓冲；Fluent Bit 的缓冲区只存一份，多个 output 订阅同一份数据，这是两者运维成本分化的根源。" >}}

### 遥测信号覆盖

Fluentd 最初是一个数据搬运工（data shipper），后来演变为日志 agent，被 Kubernetes 等项目、以及 Splunk 这类公司采用。Fluent Bit 则起步于嵌入式 metrics 采集器，日志文件采集是后来补上的。随着 Fluent Bit 的采用率开始超越 Fluentd 的功能边界，OpenTelemetry logs/metrics/traces、Prometheus Scrape 与 Remote Write 支持、eBPF 与 profiling 支持都被加了进来。

今天的 Fluent Bit 与 OpenTelemetry 的 schema、格式和协议对齐，定位是一个轻量且高性能的实现。

### 自定义处理

Fluentd 和 Fluent Bit 有很多同名处理器，但在自定义处理上，两者的选项差别很大。

Fluentd 的选项是 `enable_ruby`，允许在配置里跑自定义 Ruby 脚本执行操作。这对小任务有效；但逻辑一旦变复杂，代价就很大，会不断引入性能瓶颈。

Fluent Bit 的自定义处理用 Lua 编写，灵活性极高。而且与 Fluentd 不同，Fluent Bit 的 Lua 处理器性能很好，可以支撑规模化场景（100+ TB/day）。

> 💡 **译注**：`enable_ruby` 的代价不只是「Ruby 比 C 慢」。它把处理逻辑放进了与采集主循环同一个进程里，Ruby 的 GC 停顿和解释器开销会直接体现在采集吞吐上，而且一旦逻辑里出现阻塞操作，整个 agent 的处理链路都会被拖住。Lua 处理器能做到 TB 级，关键在于它是嵌入式的轻量解释器、与大块 C 处理路径的交互成本低，并且 Fluent Bit 的 buffer 与 filter 是流水线式设计的——处理慢只会造成背压，不会把内存打爆。这也是迁移时「把 Ruby filter 直接翻译成 Lua」比「原样照搬」更值得做的原因。

### 自定义插件

两个项目都允许写自定义插件来对接自己的数据源或目的地。在 Fluentd 里，自定义插件是「Ruby Gem」，可以下载并安装到现有或新的部署中。在 Fluent Bit 里，自定义插件用 Go 编写并编译；此外还有新举措，支持用任意语言编写、编译成 WebAssembly 插件。

我们从 Fluentd 的分布式插件架构里学到的一课是：插件数量会指数级增长，但质量和维护投入跟不上，导致大量插件被弃用、无人支持。Fluent Bit 的插件全部并入源码，因此每个版本都保证兼容。

自定义插件目前仍独立于主仓库，不过我们正在寻找办法，让它们也能享受主 GitHub 仓库里原生 C 插件同样的待遇。

### 监控

数据在你的环境里到底怎么流动，是部署 Fluentd 或 Fluent Bit 的用户最关心的问题之一。在 Fluentd 里，开启这些监控可能需要通过 `monitor_agent` 做复杂配置，或者使用第三方的 Prometheus exporter 插件。这些监控插件也给 Fluentd 增加了维护负担，且会影响性能。

Fluent Bit 把监控做成了核心功能的一部分：既可以通过原生插件（`fluentbit_metrics`）取到，也可以在 HTTP 端口上被抓取。Fluent Bit 的指标还包含比 Fluentd 更多的信息，让你能看清字节数、记录数、存储与连接信息。

## 如何开始一次 Fluentd → Fluent Bit 迁移

接下来回答的问题是：从哪里开始？

第一步很关键：搞清楚 Fluentd 是怎么部署的、环境里做了哪些处理、数据流向了哪里。

这些你不用操心：

- **架构支持：** 两个应用都支持 x86 与 ARM。
- **平台支持：** Fluent Bit 支持的范围与 Fluentd 相同甚至更广。遗留系统可能有差异，但要注意这些系统在两个 OSS 项目里都不再维护。
- **正则表达式：** 如果你用 Onigmo 解析库积累了庞大的正则库，可以放心——Fluent Bit 支持它。

### 部署形态

#### 以 Agent 形式部署（Linux 或 Windows 安装包）

当 Fluentd 以 agent 形式部署在 Linux 或 Windows 上时，它的主要职责是采集本地日志文件或 Windows 事件日志，并路由到特定目的地。好消息是 Fluent Bit 的本地采集能力与 Fluentd 相当，包括失败后恢复、记住最后采集到的日志行、本地缓冲。

#### 在 Kubernetes 中以 DaemonSet 部署

如果 Fluentd 以 DaemonSet 形式跑在 Kubernetes 集群里，先检查它用的镜像。由于 Fluentd 采用分布式插件，这个 DaemonSet 镜像里可能预装了特定插件，从而能直接从读取 Kubernetes 日志一路走到最终目的地。

下面这个例子里镜像内置了 OpenSearch 和 Kafka 插件，所以你要确认自己用的镜像与 Fluent Bit 有等价的插件。Fluent Bit 还支持为所有日志补全 Kubernetes 元数据，给出 namespace、pod、label 等信息。

### 以 Aggregator / Collector 形式部署

如果你的 Fluentd 是在收集 syslog、网络设备或 HTTP 请求的日志，先确认 Fluent Bit 具备相同能力。比如 Fluent Bit 有 syslog、TCP、HTTP、UDP 插件，可以覆盖其中大部分场景。

此外，Fluent Bit 还能把 OpenTelemetry HTTP1/gRPC、Prometheus Remote Write、HTTP gzip、Splunk HTTP Event Collector (HEC) 作为额外的入站信号接收。

### 增加一层 Telemetry Pipeline

从 Fluentd 迁到 Fluent Bit 时，我们还建议在 agent 与目的地之间加一层 Telemetry Pipeline。这样可以把原本压在 Fluentd agent 里的大块处理逻辑下移。

{{< figure src="/images/posts/cncf/1309-fluentd-to-fluent-bit-a-migration-guide/02-migration-pipeline.svg"
    caption="迁移后的典型链路：agent 只做采集与轻量 filter，重处理（脱敏、采样、格式转换）集中在中间层的 Telemetry Pipeline，再按 output 插件分发到各目的地。" >}}

### 配置

Fluentd 与 Fluent Bit 的配置语法差别很大。虽然两者近来都开始支持 YAML，但大多数遗留 Fluentd 配置仍会写成那种类 XML 的领域专用配置语言。

几点通用说明：

1. 先验证单个插件，再扩展到单条路由（比如系统日志到 OpenSearch）。
2. 在 Fluent Bit 里，缓冲与线程设置没那么重要。
3. 安全相关的设置应当与原来类似。

拿不准的时候，去 Fluent 社区求助，对弄清那些更细粒度的设置很有帮助。

### 自定义插件

迁移时务必确认 Fluent Bit 支持你用的全部插件（source 与 destination）。还要检查它是否支持围绕认证、授权或访问控制的特定设置。这会是手工过程，可能花些时间；但它也给了你一个机会，去重新审视过去在特定数据格式或插件设置上做的决定。

### 自定义处理逻辑

如果你在 Fluentd 里有 label、filter 或其他处理逻辑，先明确你想达到的功能是什么。看起来直接把那些 filter 换过去最省事，但你更应该考虑把它们直接迁成 [Fluent Bit 的 processor](https://chronosphere.io/learn/explaining-the-fluent-bit-processor/)。如果你有大量自定义 Ruby，可以用大语言模型（LLM）帮忙转成合适的 Lua。

### 分批迁移

你不需要一次迁完所有功能。因为 Fluent Bit 轻量且性能好，你可以让每个 agent 只承担一部分工作负载。随着时间推移，按上面的思路继续迁移，不必担心日志采集中断。

## 结论

从 Fluentd 迁到 Fluent Bit 看起来像个巨大的工程，但你有许多选择来决定从哪里下手、把力气花在哪里收益最高。当然，迁移也是重新评估某些逻辑、顺手引入新架构模式（比如 Telemetry Pipeline）的好时机。

如果你需要有人带路或协助，告诉我。我帮过很多人从 Fluentd 迁到 Fluent Bit，也协助过把部分链路现代化成 Telemetry Pipeline。

## 常见问题

### 为什么要从 Fluentd 迁到 Fluent Bit

用 Fluent Bit，你能在现有资源不变的前提下获得更高性能；完整支持 OpenTelemetry 的 logs、metrics、traces 以及 Prometheus 格式的 metrics；配置更简单、可路由到多个目的地；添加自定义处理规则的速度更快；还有内置监控，能更好地理解性能与数据流。

### Fluentd 与 Fluent Bit 有哪些差异？

Fluentd 主要用 Ruby 编写，最初是为了帮用户把数据推送到 Hadoop 这类大数据平台。Fluent Bit 用 C 编写，专注在小型系统（容器、嵌入式 Linux）上做到极致性能。

### Fluentd 和 Fluent Bit 能一起用吗？

可以。Fluent Bit 与 Fluentd 能协同工作，也就是说，你可以用 Fluentd 覆盖更多数据源，再把数据送进 Fluent Bit 部署。Forward 插件有一套两者共用的既定标准；一些外部产品也采纳了这个协议，因此能直接连到 Fluent Bit。

---

## 总结

- **性能差距来自语言与插件模型**：C 实现 + 内置插件让 Fluent Bit 在同等资源下处理量达到 Fluentd 的 10–40 倍，这是「要不要迁」这个问题的核心答案。
- **多路输出是架构级差异，不是配置差异**：Fluentd 靠复制数据流实现 multirouting，Fluent Bit 靠一份缓冲 + 多订阅者。路由目标越多，两者的运维成本差距越大。
- **迁移应按部署形态分别评估**：独立 agent、Kubernetes DaemonSet、aggregator/collector 三种形态的检查点不同，其中 DaemonSet 要特别核对镜像里预装的插件是否在 Fluent Bit 侧有等价实现。
- **别照搬 filter，改写 processor**：把 Fluentd 的 label/filter 迁成 Fluent Bit 的原生 processor 通常比翻译成 Lua 更省资源；只有确实需要复杂逻辑时才用 Lua，并用 LLM 辅助转换遗留 Ruby。
- **迁移是重构机会**：把重处理下沉到 Telemetry Pipeline，agent 保持轻量；并且可以分批迁移、新旧并存，不必担心采集中断。
- **一句话**：这更像是一次「换个更快的引擎并顺手整理管线」的改造，而不是一次全量重写。