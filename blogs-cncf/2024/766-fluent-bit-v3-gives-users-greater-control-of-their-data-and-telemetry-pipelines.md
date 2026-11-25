# Fluent Bit v3 让用户对自己的数据与遥测管道拥有更强掌控力

> 原文标题：Fluent Bit v3 gives users greater control of their data and telemetry pipelines
> 原文链接：https://www.cncf.io/blog/2024/03/19/fluent-bit-v3-gives-users-greater-control-of-their-data-and-telemetry-pipelines/
> 发布日期：2024-03-19

---

## 核心要点

- Fluent Bit v3 在 KubeCon + CloudNativeCon EU（巴黎）期间发布，三大新增能力是：Windows／MacOS 指标过滤、基于 SQL 的流式解析、HTTP/2 支持。
- metrics 首次可以在**路由之前**被过滤和处理——过去 Fluent Bit 只对日志做这件事，现在 Prometheus／OTel 端点收到的指标已经是筛过的。
- SQL 支持（`SELECT` 语句）被定位为 RegEx 的替代路径：能力相当，但新开发者更容易上手；结果可用 AVG、COUNT、MIN、MAX、SUM 聚合。
- 支持 HTTP/2 意味着 Fluent Bit 能够接收通过该协议发来的 Prometheus Remote-Write 与 OTLP 信号；输出侧 HTTP/2 在近期路线图上。
- 项目本月在 DockerHub 的累计下载量突破 130 亿次，两年前这个数字是 10 亿。
- Fluent Bit 已内置于 AWS、GCP、Azure 的主流 Kubernetes 发行版中，定位是「单一 agent 同时处理 logs、metrics、traces」。

## 导读

Fluent Bit v3 不是一次「性能再优化」的常规发布，它补的是能力边界：metrics 终于也能像日志那样在管道内被过滤和改写，SQL 给了不熟 RegEx 的人第二条路，HTTP/2 让 OTLP 与 Prometheus Remote-Write 能直接进来。这篇文章是发布公告，但顺着读下来能看清项目的取舍逻辑——它一直在往「一个轻量 agent 处理全部遥测信号」的方向走。如果你正在评估用 Fluent Bit 收敛边缘与集群里的采集链路，这三个变化值得逐条对照自己的场景。

---

本周在巴黎的 KubeCon + CloudNativeCon EU 上，我们宣布发布 Fluent Bit v3，其中包含若干新特性以及性能增强。本次发布新增了对以下内容的支持：

- 针对 Windows 与 MacOS 指标的新过滤器。
- 新的基于 SQL 的解析器，用于在日志被路由到存储与分析之前，在流中搜索和转换日志。
- 新的与新兴的标准，例如 HTTP/2。

衷心感谢 GitHub、SAP、IBM、Microsoft、Amazon、Google 以及其他维护者对 Fluent Bit v3 发布的贡献。我们很高兴继续践行这一愿景：构建性能最强、最通用的开源 agent，用于采集、处理、转换和路由遥测数据。

本月早些时候，Fluent Bit 在 DockerHub 上的下载量突破了 130 亿次——这是一项巨大的成就，说明自两年前达到 10 亿次以来，采用正在加速。Fluent Bit 已内置于主流 Kubernetes 发行版中，包括来自 AWS、GCP 和 Azure 的发行版。

下面我们更详细地看看部分新特性。

## 指标过滤让 DevOps 团队对自己的数据拥有更强控制力

2022 年，Fluent Bit 增加了指标兼容能力，包括抓取 Prometheus 指标、从主机采集指标，并以 Prometheus 或 OpenTelemetry 格式路由这些指标。此后，随着企业希望把边缘的日志与指标采集收敛到单一 agent，我们看到它被广泛采用。

有了 Fluent Bit v3，用户现在可以在把指标路由到 OpenTelemetry 或基于 Prometheus 的端点之前，先对指标做过滤和处理，从而更好地控制哪些指标被优先上报。

Fluent Bit 以其在流中处理与过滤日志的强大能力著称，包括富化、转换和裁剪（例如去掉不必要的信息）。在 Fluent Bit v3 中，用户可以把这套过滤与处理能力的部分特性同样应用到指标上。

采集和处理 Windows 与 MacOS 指标是开发者的主要痛点，尤其是在规模化处理这些指标时。Fluent Bit v3 通过减少工具数量和降低复杂度来缓解这一痛点。借助 Fluent Bit 对 Windows 操作系统指标、MacOS 系统指标以及进程指标的支持，从业者现在可以在所有客户端、服务器和边缘部署上使用同一套配置模式、同一个 agent。

{{< figure src="/images/posts/cncf/766-fluent-bit-v3-gives-users-greater-control-of-their-data-and-telemetry-pipelines/01-pipeline.svg"
    caption="Fluent Bit 的管道结构：v3 把过滤能力从日志扩展到 metrics，并在同一处提供 SQL 解析与 HTTP/2 传输。" >}}

## SQL 支持为处理数据提供更多选择

Fluent Bit 通过强大的插件对日志数据的处理提供细粒度控制。其中许多插件使用正则表达式（RegEx）来解析数据，而 RegEx 的复杂度使其难以掌握。在版本 3 中，[Fluent Bit 增加了对 SQL 的支持](https://docs.fluentbit.io/manual/stream-processing/getting-started/fluent-bit-sql)，它的能力可以与 RegEx 相媲美，但通常更容易学习，尤其是对新手开发者。

用户将能够用 `SELECT` 语句的结果创建新的数据流，从而保证原始数据流的完整性。此外，结果还可以用 AVG、COUNT、MIN、MAX 和 SUM 等标准函数进行聚合。

去年，Fluent Bit 增加了用 Lua 脚本或 WebAssembly（Wasm）编写自定义处理插件的能力。SQL 的加入是又一步，朝着为用户提供他们想要的选项与灵活性迈进。

> 💡 **译注**：为什么 SQL 在流式管道里是个实用的选择？因为「从 record 里挑字段、改字段、按字段聚合」这类操作占日志处理的绝大多数，用 RegEx 写既难读也难维护，而 SQL 的 `SELECT ... FROM STREAM` 语义天然贴合「逐条记录变换」的心智模型。更关键的是「结果生成新流、原始流保持不变」这个设计——它让处理链可以叠加而不会互相污染，回滚某条规则时也不必担心上游数据已被改写。

## HTTP/2 意味着更强的互操作性

Fluent Bit 的维护者致力于支持开放标准，在 v3 中我们增加了对 HTTP/2 的支持。因此，Fluent Bit 现在能够接收通过 HTTP/2 协议发出的信号，包括 Prometheus Remote-Write 和 OTLP。

随着组织越来越多地采用开放标准，Fluent Bit 对开放标准的支持有助于确保整个可观测性技术栈协同工作，并让组织能够选择最贴合自身需求的工具。Fluent Bit 对 HTTP/2 输出的支持已在近期路线图上。

## Fluent Bit 成功背后的原因

Fluent Bit 是一个轻量、高可扩展的日志、指标与链路处理器和转发器。它为云与容器化环境而构建，能够处理云原生环境中产生的海量遥测数据。随着云原生应用成为常态，Fluent Bit 的采用率也急剧增长。

Fluent Bit 的普及可以归因于几个因素：

- **为云原生而设计**：微服务如今已是交付云原生应用的事实标准架构。凭借极小的内存与 CPU 占用，Fluent Bit 从一开始就是针对这类环境打造的。

- **为 Kubernetes 与容器而构建**：Fluent Bit 已经证明自己能够以极快、轻量、高可扩展的占用高效处理大量数据。如今，组织每天用 Fluent Bit 处理数 TB 的数据。

- **遥测数据比以往任何时候都重要**：企业为了降低应用停机时间与事件响应时间，正在存储和分析越来越多的数据。

- **受主流云厂商信赖**：Fluent Bit 已部署在主流 Kubernetes 发行版中，包括 Google Kubernetes Engine（GKE）、AWS Elastic Kubernetes Service（EKS）和 Azure Kubernetes Service（AKS）。

## Fluent Bit 的一点历史

Fluent Bit 是 [CNCF 毕业项目](https://www.cncf.io/projects/)，隶属于 Fluentd 旗下，与 Kubernetes、Prometheus 等其他基础技术并列。它最初是作为 Fluentd 的轻量版本而创建的，用于从嵌入式或边缘设备采集并转发日志——在这些设备上，由于系统资源有限，部署 Fluentd 不切实际甚至不可能。此后它不断演进，如今已能够采集日志、指标与链路，在流中进行处理，并把它们路由到任意数量的后端。

## 了解更多

要了解更多关于 Fluent Bit 的信息，请访问[项目官网](https://fluentbit.io/)或最近上线的 [Fluent Bit Academy](https://calyptia.com/on-demand-webinars)，那里有数小时的按需培训视频，涵盖最佳实践以及高级处理、路由等各方面的操作指南。下面是其中的一些示例：

- [Fluent Bit for Windows](https://calyptia.com/on-demand-webinars/on-demand-fluent-bit-for-windows?utm_campaign=Monthly%20Newsletter&utm_source=hs_email&utm_medium=email&_hsenc=p2ANqtz-831Ig-GQT_HdCYzE8VOFU36Qjed_MLIOgpbD7FmV_CqEG6vQdzqJpZAvBQ0Ux5-v4CqizQ)
- [Getting Started with Fluent Bit and OpenSearch](https://calyptia.com/on-demand-webinars/getting-started-with-fluent-bit-and-opensearch?utm_campaign=Monthly%20Newsletter&utm_source=hs_email&utm_medium=email&_hsenc=p2ANqtz-831Ig-GQT_HdCYzE8VOFU36Qjed_MLIOgpbD7FmV_CqEG6vQdzqJpZAvBQ0Ux5-v4CqizQ)
- [Getting Started with Fluent Bit and OpenTelemetry](https://calyptia.com/on-demand-webinars/getting-started-with-fluent-bit-and-opentelemetry?utm_campaign=Monthly%20Newsletter&utm_source=hs_email&utm_medium=email&_hsenc=p2ANqtz-831Ig-GQT_HdCYzE8VOFU36Qjed_MLIOgpbD7FmV_CqEG6vQdzqJpZAvBQ0Ux5-v4CqizQ)

我们也邀请你加入充满活力的 Fluent 社区。访问[项目的 GitHub 仓库](https://github.com/fluent/fluent-bit)了解如何成为贡献者，或者加入 [Fluent Slack](https://launchpass.com/fluent-all)，与成千上万名 Fluent Bit 与 Fluentd 用户交流、互相帮助解决问题并讨论项目路线图。

## 总结

- **v3 的核心变化是「metrics 获得了日志同等的处理待遇」**：可以在路由前过滤、裁剪，决定哪些指标值得占用后端存储与网络带宽。
- **SQL 与 RegEx 是互补而非替代**：SQL 适合字段变换与聚合，语义更直观；RegEx 仍适合复杂文本模式匹配，两者按场景选用。
- **HTTP/2 补的是接收侧**：Prometheus Remote-Write 与 OTLP 可以直接送进 Fluent Bit，输出侧支持仍在路线图上——部署时要以当前文档为准。
- **跨平台统一配置是实用收益**：Windows 系统指标、MacOS 系统指标与进程指标共用一套 schema，客户端、服务器、边缘不必维护多套采集配置。
- **规模数据支撑定位**：130 亿次 DockerHub 下载、内置进 AWS／GCP／Azure 的 Kubernetes 发行版，说明它已是采集层的事实标准之一。
- 一句话：v3 让 Fluent Bit 从「日志转发器」进一步变成「可编程的遥测管道」。
