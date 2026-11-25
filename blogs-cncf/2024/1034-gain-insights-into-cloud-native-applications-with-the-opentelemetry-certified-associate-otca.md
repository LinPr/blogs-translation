# 用 OpenTelemetry Certified Associate（OTCA）认证洞察云原生应用

> 原文标题：Gain insights into cloud native applications with the OpenTelemetry Certified Associate (OTCA)
> 原文链接：https://www.cncf.io/blog/2024/11/15/gain-insights-into-cloud-native-applications-with-the-opentelemetry-certified-associate-otca/
> 发布日期：2024-11-15

---

## 核心要点

- CNCF 与 Linux Foundation Education 联合推出 **OpenTelemetry Certified Associate（OTCA）**，这是 OTel 的首个官方认证，面向应用工程师、DevOps、SRE 与平台工程师。
- OTel 于 **2019 年 5 月 7 日** 被 CNCF 接纳，**2021 年 8 月 26 日** 进入孵化阶段；如今是 CNCF **活跃度第二**的项目，仅次于 Kubernetes。
- 考纲只有 **4 个领域**：可观测性基础、OTel API 与 SDK、OTel Collector、可观测性管道的维护与调试——重心明显偏向「管道运维」而非「埋点 API 背诵」。
- OTel 的厂商中立性体现在兼容 **40 多种**可观测性与监控工具，数据可导出到任何支持它的后端。
- 认证用于验证 traces / metrics / logs 三类信号的采集与关联能力，定位是 DevOps、SRE、云工程岗位的能力凭证。
- 考试内容由 Honeycomb 主导构建，Chronosphere、Elastic、Datadog、Lightstep、DBS Bank、Accenture 等公司人员参与。

## 导读

这是一篇认证发布公告，但它顺带把 OTel 的价值主张压缩成了一份清单：为什么要用它、平台工程师为什么离不开它、以及考什么。真正值得留意的是考纲的构成——「可观测性管道的维护与调试」独占一个领域，说明官方认为 OTel 落地最难的部分不在接入，而在管道跑起来之后的排障。如果你正在评估是否投入时间考这个证，或者只是想弄清 OTel 的能力边界在哪，正文里的六条平台工程师收益和四个考试领域就是最直接的答案。

---

### 宣布 OpenTelemetry 的新 CNCF 认证

[OpenTelemetry](https://opentelemetry.io/)（也称 OTel）是一个开源可观测性框架，提供工具、库、API 与 SDK，用于采集、处理和导出 traces、metrics、logs 等丰富的遥测数据到后端系统。它的设计目标是帮助开发者监控与评估云原生应用的性能与健康状况——这些应用往往分布在复杂的基础设施之上。

OTel 于 2019 年 5 月 7 日被 CNCF 接纳，2021 年 8 月 26 日进入孵化（Incubating）成熟度级别。自进入孵化阶段以来，OpenTelemetry 已成为 CNCF 最活跃的项目之一，在各行业的采用率都很高。OTel 是[活跃度第二高的 CNCF 项目](https://www.cncf.io/blog/2024/07/11/as-we-reach-mid-year-2024-a-look-at-cncf-linux-foundation-and-top-30-open-source-project-velocity/)，仅次于 Kubernetes。

CNCF CTO Chris Aniszczyk 表示：「如果组织缺乏必要的遥测数据、对其各个层次缺乏可见性，现代云原生系统会很难管理。OpenTelemetry 在成熟开源遥测技术与规范方面走了很长的路，让所有人受益。我们新推出的 OpenTelemetry 认证，支撑了我们教育和推广云原生可观测性最佳实践的目标。」

> 💡 **译注**：这里「缺乏遥测数据」和「缺乏可见性」被并列，其实指向两个不同的失效模式。前者是**没采**——应用根本没埋点，出问题时只能靠日志猜；后者是**采了但连不起来**——每个服务各有一套指标，trace 断在服务边界上。OTel 真正解决的问题是后者：它用统一的上下文传播（context propagation）把跨服务的 span 串成一条 trace，让「这个慢请求到底卡在哪个服务」变成可查询的事实而不是推断。这也是为什么认证考纲里 API/SDK 只占四分之一，剩下全是管道。

**OpenTelemetry 的优势**

OTel 提供了一个统一的、由社区支持的框架来采集可观测性数据，其关键特性与优势包括：

- **支持分布式追踪**：采集 traces，呈现一个请求跨越各个服务与组件的完整路径。
- **便于指标采集**：收集应用与基础设施的性能数据，让用户能够实时监控关键性能指标（KPI）。
- **简化日志**：让日志与 trace 的关联更容易，从而更快定位问题。
- **以通用开放标准避免厂商锁定**：数据可导出到任何支持它的后端，并兼容 40 多种不同的可观测性与监控工具。OpenTelemetry 提供了一种厂商中立、标准化的遥测数据采集方式。

**为什么 OpenTelemetry 对平台工程师很重要**

OpenTelemetry 简化了可观测性，让云原生与微服务架构这类复杂分布式系统获得更好的可见性。以下是 OTel 在他们岗位上如此有价值的原因：

1. **跨系统的可观测性**：OTel 采集并关联整个技术栈上的 traces、metrics 和 logs，提供统一视图，使诊断问题、监控应用健康状况、保障整个平台的系统可靠性都更容易。
2. **主动的事件响应与最短停机**：OTel 采集的分布式 trace 勾勒出请求在微服务之间的流转路径，让工程师能快速理解并排查问题，更快获得洞察，从而更快响应异常。
3. **自动告警与实时数据**：借助 OTel，工程师可以基于实时性能数据设置告警，在问题出现时触发扩缩容或回滚——这对大规模系统是必不可少的能力。
4. **更好的开发者体验与跨团队协作**：OTel 让工程师能够为开发者提供无侵入的插桩选项，无需编写定制的可观测性代码就能追踪微服务之间的问题。这提升了平台的可靠性，也培育了协作式的 DevOps 文化。
5. **可扩展性与灵活性**：OpenTelemetry 是为云原生与分布式架构设计的，因此能很好地跨集群扩展，应对容器化环境的需求。
6. **资源管理与成本效益**：丰富的遥测数据让资源使用模式变得可观察，从而更容易优化基础设施成本与性能。

通过提供标准化、全面的可观测性方案，OpenTelemetry 让平台工程师得以提升可靠性、效率与敏捷度，成为构建和维护现代云原生平台的必备工具。

[honeycomb.io](http://honeycomb.io/) 开源总监、OpenTelemetry 治理委员会成员 Austin Parker 表示：「OpenTelemetry 正迅速成为云原生的『必备组件』，这项认证是开发者展示其掌握程度的好方式。我们很高兴与 CNCF 一起推出这个项目，并预期它只是我们共同构建的学习项目的第一步。」

**OTel 认证的价值**

OpenTelemetry 认证能带来实实在在的好处，尤其是对身处云原生与可观测性岗位的人。认证将验证你在搭建和使用 OpenTelemetry 监控分布式系统方面的核心技能，覆盖 trace、metric、log 的采集——这些能力有助于排障与性能优化。认证还能让专业人士在争取或晋升 DevOps、SRE、云工程岗位时具备竞争优势，因为它证明了你在一个关键且被广泛采用的可观测性工具上的专业度。总体而言，对于推进云原生实践、提升组织影响力来说，这是一笔扎实的职业投资。

**宣布 OpenTelemetry Certified Associate（OTCA）**

[云原生计算基金会](https://www.cncf.io/)与 [Linux Foundation Education](https://training.linuxfoundation.org/) 很高兴宣布推出 **OpenTelemetry Certified Associate（OTCA）** 认证。该认证将帮助应用工程师、DevOps 工程师、系统可靠性工程师、平台工程师，以及任何希望在 OpenTelemetry 上建立技能——它是 tracing、metrics 和 logs 的行业标准——的 IT 从业者，提升利用分布式系统中的遥测数据来解决问题或加强团队协作的能力。

该认证覆盖的主要领域与能力如下：

- 可观测性基础（Fundamentals of Observability）
- OpenTelemetry API 与 SDK
- OpenTelemetry Collector
- 可观测性管道的维护与调试（Maintaining and Debugging Observability Pipelines）

OTCA 认证由 [Honeycomb](https://honeycomb.io) 协作构建，并有来自 Chronosphere、Elastic、Lynxmind、F1rst Digital Services、Sicredi、DBS Bank、Accenture、Datadog 和 Lightstep 的人员参与。

---

## 总结

- **认证定位**：OTCA 是 OTel 的首个官方认证，四个领域构成为「基础 → API/SDK → Collector → 管道排障」，重心在后两点。
- **项目地位**：2019 年 5 月 7 日入 CNCF、2021 年 8 月 26 日入孵化、活跃度全项目第二——这三点是它值得作为职业投资的前提。
- **技术边界**：OTel 负责采集与导出（traces/metrics/logs），不负责存储与展示；兼容 40 多种后端是它对抗厂商锁定的机制。
- **最容易被低估的部分**：考纲把「管道的维护与调试」单列为一个领域。实际落地中，Collector 的批处理、内存限制、队列与导出重试才是故障高发区，而不是 SDK 初始化。
- **一句话概括**：OTCA 考的是「把遥测数据从应用稳定运到后端」这条链路的工程能力，而不是 API 记忆。
