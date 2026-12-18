# 探索大型机（Mainframe）的 OpenTelemetry 优先级——来自问卷回复的洞察

> 原文标题：Exploring OpenTelemetry Priorities for Mainframes - Insights from Survey Responses
> 原文链接：https://opentelemetry.io/blog/2025/mainframe-survey/
> 发布日期：2025

---

## 核心要点

- 调研共收到 45 份回复，尽管样本量不足以进行统计代表性分析，但提供了重要的初步洞察
- z/OS：几乎所有受访者（44/45）使用的主流大型机操作系统
- Linux on IBM Z：约三分之一受访者（17）使用
- z/VM：8 位受访者使用的虚拟化平台
- 事务处理系统：CICS 或 IMS（38 位受访者）

## 导读

用户认为哪些 [OpenTelemetry](/) 功能对提升大型机可观测性最为重要？今年早些时候，[OpenTelemetry on Mainframes 特别兴趣小组](https://github.com/open-telemetry/community/?tab=readme-ov-file#sig-mainframes)（SIG）和 [Open Mainframe Project](https://openmainframeproject.org/) 共同开展了一项[问卷](https://opentelemetry.io/blog/2025/otel-mainframe-priorities-survey/) 来回答这个问题。本文将详细呈现问卷结果。（全文分 5 个小节展开。）

---

## 背景与目的

OpenTelemetry 项目旨在通过从任意来源向任意目标提供高质量、可移植的遥测，实现有效的可观测性。该项目目前在 [GitHub](https://github.com/open-telemetry/) 上托管 90 个仓库，涵盖规范和实现。当 OpenTelemetry on Mainframes SIG 成立时，它为自己设定的使命是：为大型机启用最重要的 OpenTelemetry 组件，并聚焦三个关键领域：语义约定（Semantic Conventions）、编程语言 SDK 和 OpenTelemetry Collector 的增强。考虑到 OpenTelemetry 项目范围广泛，且大型机架构复杂，我们很快意识到，深入了解用户优先级对于在大型机上充分利用 OpenTelemetry 功能至关重要。问卷结果现已公布，SIG 将据此优先推进有针对性的活动，加速 OpenTelemetry 在大型机平台上的落地。

## 关键洞察

以下是根据问卷结果优先推进大型机 SIG 活动的关键洞察：

1. 提升大型机社区的 OpenTelemetry 专业能力。在 26 名 OpenTelemetry 初学者中，有 21 人拥有超过十年的大型机经验，但有 11 人表示对 OpenTelemetry 功能一无所知。
2. 优先制定系统性能指标的语义约定，其次是作业处理、数据库和应用。受访者中，有 30 人希望 OpenTelemetry 优先关注指标，当被问及指标类别时，约 32 人将系统指标列为首要优先级。
3. 优先为 z/OS 上的 Java 和 Python SDK 提供支持，并开发 COBOL SDK。所有希望支持 Java（25）和 Python（20）SDK 的受访者也都要求 OpenTelemetry SDK 支持 z/OS。COBOL SDK 被需求 26 次，与 Java SDK 的需求量相当。
4. 评估使用 OpenTelemetry Collector 采集系统性能和平台指标的方法。根据回复，30 位参与者希望 OpenTelemetry Collector 在以 agent 方式部署时能采集系统性能和平台指标。28 人将大型机运维（Mainframe Operations）列为主要用户，27 人将 OpenTelemetry 格式的系统性能指标评为对其组织最重要的内容。

## 如何贡献

我们邀请贡献者和组织加入 [OpenTelemetry on Mainframes SIG](https://github.com/open-telemetry/community/?tab=readme-ov-file#sig-mainframes)。认领一项问卷优先级并成为 OpenTelemetry 项目的贡献者。例如，参与我们的代码插桩与移植工作：

- 支持为 linux/s390x 集成自托管 GitHub action runner，以实现持续集成与交付，并自动验证 OpenTelemetry 组件在 s390x 平台上的表现
- 扩展 SDK 在 zos/s390x 和 linux/s390x 上的社区支持：确保选定的 OpenTelemetry SDK 在 z/OS 和 linux/s390x 上得到充分支持和维护
- 实现 SDK 在 s390x 平台上的优化：贡献性能和兼容性改进，释放 OpenTelemetry 在大型机上的全部潜力
- 启用 COBOL 的 OpenTelemetry 支持：协作开发稳健的 COBOL SDK，让遗留应用具备现代可观测能力

## 方法论

问卷分为两个部分。第一部分收集受访者的角色和背景。第二部分收集受访者所在组织在大型机上启用 OpenTelemetry 的优先级。受访者共需回答 20 个问题。问卷开放两个月（从 1 月中旬开始），通过 OpenTelemetry 和 Open Mainframe Project 的博客以及大型机会议进行推广。问卷共收到 45 份回复。所有回复都纳入结果分析。仅进行了少量数据清洗。由于只有 45 份回复，样本量过小，结果不具备统计代表性。组织不应据此做出决策。尽管如此，问卷仍提供了关于优先级的初步洞察，大型机 SIG 将据此指导部分活动。

## 详细反馈

### 问题 1：你在组织中的主要角色是什么？

受访者来自多元化的角色列表。超过一半的回复（26）来自管理者、IT 和软件架构师以及系统程序员（包括标注多重角色的回复）。其中大多数人（22）拥有超过十年的大型机工作经验。

![组织中的主要角色](https://opentelemetry.io/blog/2025/mainframe-survey/q1.png)

### 问题 2：你有多少年大型机系统工作经验？

大多数受访者（33）拥有超过十年的大型机工作经验。其中只有 4 人自称对 OpenTelemetry 具备专家或高级知识。相反，在 6 名拥有不足 4 年大型机经验的受访者中，有 4 人自认为是 OpenTelemetry 专家或高级实践者。总体来看，绝大多数回复表明受访者具有大型机背景。

![大型机系统工作经验年限](https://opentelemetry.io/blog/2025/mainframe-survey/q2.png)

### 问题 3：你所在组织的主要行业是什么？

相当多的受访者来自金融服务领域（45 份回复中有 22 份）。较小一部分来自各类物流行业（共 8 份）。13 位受访者主要从事软件和 IT 相关领域，例如软件开发、独立软件供应商（ISV）、服务提供商、IBM zStack 软件、可观测性和信息技术（IT）。

![组织主要行业](https://opentelemetry.io/blog/2025/mainframe-survey/q3.png)

### 问题 4：你使用以下哪些大型机平台？

除一位受访者（专注于 Linux for IBM Z）外，所有受访者都使用 z/OS。约三分之一的受访者（17）使用 Linux on IBM Z。8 位受访者使用 z/VM 作为虚拟化平台。一位受访者声称使用所有操作系统，包括 z/VSE 和 zTPF。

![使用中的大型机平台](https://opentelemetry.io/blog/2025/mainframe-survey/q4.png)

### 问题 5：你使用哪些 z/OS 系统软件？

大多数受访者（38）使用事务处理系统 CICS 或 IMS，或两者兼用。39 位受访者使用 Db2，31 位使用 VSAM，还有相当一部分受访者使用 ADABAS、IDMS、DVM 或 Datacom 作为数据后端。

![使用中的 z/OS 系统软件](https://opentelemetry.io/blog/2025/mainframe-survey/q5.png)

### 问题 6：你对 OpenTelemetry 的熟悉程度如何？

OpenTelemetry 采纳初学者（26）构成了受访者中最大的群体。其中 15 人对任何 OpenTelemetry 功能或组件都不熟悉。只有 3 人自评为专家，而所有具备中级知识的参与者也都声称熟悉 OpenTelemetry Collector。

![OpenTelemetry 熟悉程度](https://opentelemetry.io/blog/2025/mainframe-survey/q6.png)

### 问题 7：你熟悉 OpenTelemetry 的哪些功能和组件？

约一半受访者熟悉 OpenTelemetry Metrics（24）和 OpenTelemetry Collector（22）。就信号类型而言，指标在受访者熟悉度上领先，日志（20）和分布式追踪（17）紧随其后。作为分布式追踪的互补技术，上下文传播（Context Propagation）和采样（Sampling）的知名度稍低。代码插桩（零代码和手动）仅被约四分之一的受访者知晓。语义约定和 API 规范的情况也是如此。只有少数参与者熟悉 Kubernetes Operator 和 Open Agent Management Protocol，且他们至少具备 OpenTelemetry 中级以上知识。

![OpenTelemetry 功能和组件熟悉程度](https://opentelemetry.io/blog/2025/mainframe-survey/q7.png)

### 问题 8：你是否是可观测性或性能监控工具的用户？

四分之三的受访者声称使用可观测性或性能监控工具（35）。大多数用户对大型机平台有可见性（30）。在使用分布式和大型机平台工具的受访者组（19）中，三分之二声称将超过 20% 的时间用于可观测性和监控活动（13），其中 5 人几乎全职从事这些活动（超过 80% 的时间）。

![可观测性或性能监控工具使用情况](https://opentelemetry.io/blog/2025/mainframe-survey/q8.png)

### 问题 9：你将多少时间花在可观测性或性能监控活动上？

约四分之一的受访者（11）将超过 60% 的时间用于可观测性和性能监控活动。大多数受访者（19）参与这些活动的时间不到 20%，这可归因于其工作角色的性质。其中 12 人声称对 OpenTelemetry 的熟悉程度高于初学者水平。

![花在可观测性和性能监控活动上的时间](https://opentelemetry.io/blog/2025/mainframe-survey/q9.png)

### 问题 10：你所在组织的可观测性策略有哪些关键特征？

实时分析（35）和端到端可见性（33）是受访者组织的主要目标，其次是开放标准（26）及其所支持的能力：上下文与关联（22）、工具选择灵活性（19）和统一数据处理（19）。一位受访者明确添加了碳核算（Carbon account）。

![组织可观测性策略特征](https://opentelemetry.io/blog/2025/mainframe-survey/q10.png)

### 问题 11：你最需要 OpenTelemetry 在大型机上首先支持哪种信号类型？

受访者中，指标是 OpenTelemetry 在大型机上最需支持的信号类型（30），其次是日志（20）和 traces（18）。

![信号类型优先级](https://opentelemetry.io/blog/2025/mainframe-survey/q11.png)

> 💡 **译注**：OpenTelemetry 中的 Signal（信号）指可观测性的数据类型，主要包括 traces（追踪）、metrics（指标）、logs（日志）和 profiles（性能剖析）。大型机用户最看重指标，反映了其性能监控的传统需求。

### 问题 12：你所在组织中谁将是 OpenTelemetry 格式大型机遥测的主要用户？

受访者认为大型机运维是 OpenTelemetry 格式大型机遥测的主要用户。在优先考虑大型机运维的受访者中，80% 拥有超过 7 年的大型机工作经验。值得注意的是，22 人拥有十余年经验，这表明即便是经验丰富的平台用户也强烈倾向于以简化的方式消费大型机遥测。SRE（21）和应用开发者（19）构成第二类预期受益的用户群体，其次是组织内跨不同领域的其他角色。

![组织主要行业](https://opentelemetry.io/blog/2025/mainframe-survey/q12.png)

### 问题 13：哪些类别的指标对你所在组织以 OpenTelemetry 格式输出最为重要？

对大多数受访者而言，OpenTelemetry 对系统性能指标（32）的支持，结合各种其他工作负载和基础设施相关指标，最为重要。作业与批处理（27）、数据库（27）和应用（27）指标被受访者视为同等重要，其次是网络（24）、I/O（21）、存储（20）和容量规划（19）的基础设施指标。其他指标领域获得的选择较少，但结果也反映出对这些领域的相当关注。例如，多位受访者表示对 DevOps 与 CI/CD 指标以及环境、能源与可持续性指标感兴趣。

![各类别指标的重要性](https://opentelemetry.io/blog/2025/mainframe-survey/q13.png)

### 问题 14：在你所在组织中，以 OpenTelemetry 格式导出大型机遥测的主要用例是什么？

端到端可见性已被确认为组织可观测性战略的重要目标，当受访者列出 OpenTelemetry 支持大型机遥测的用例时，这一点再次得到印证。跨落地区的端到端可见性（28）和改进的事件管理（28）被视为主要用例。所列其他用例至少对四分之一的受访者重要，其中一些用例（如应用性能优化（22）和主动问题定位与预测性分析（21））对近一半的受访者相关。碳核算获得一票，由一位受访者作为重要用例添加。

![主要用例](https://opentelemetry.io/blog/2025/mainframe-survey/q14.png)

### 问题 15：你最需要 OpenTelemetry 为哪些应用部署模型提供插桩？

受访者希望优先为在线事务处理（30）提供 OpenTelemetry 插桩，其次是批处理（23）、以数据库为中心的应用（19）及其他应用部署模型。分析与 AI 工作负载（10）和云原生、容器化工作负载（7）受到部分受访者关注，凸显了大型机上较新应用部署模型的增长使用。

![按应用部署模型的优先级](https://opentelemetry.io/blog/2025/mainframe-survey/q15.png)

### 问题 16：你所在组织需要为哪些现有 OpenTelemetry SDK 提供大型机支持？

Java（25）和 Python（20）是为大型机平台实现 OpenTelemetry SDK 支持优先级最高的两种编程语言。20% 的受访者希望 C++ SDK 能在大型机平台上可用。

![OpenTelemetry SDK 优先级](https://opentelemetry.io/blog/2025/mainframe-survey/q16.png)

### 问题 17：你所在组织需要为哪些额外语言提供 OpenTelemetry SDK？

COBOL 是大多数受访者（26）希望为其开发 OpenTelemetry SDK 的大型机编程语言。COBOL SDK 主要由拥有超过 7 年大型机经验的受访者提出，但也有 5 位拥有不足 3 年经验的受访者提出需求。超过 40% 的受访者要求提供 REXX 和 JCL 的 SDK。超过四分之一的受访者要求提供 HLASM 的 OpenTelemetry SDK，20% 要求 PL/1 和 C 的 SDK。3 人表示对 Metal C 的 SDK 感兴趣。

![大型机语言支持需求](https://opentelemetry.io/blog/2025/mainframe-survey/q17.png)

### 问题 18：你所在组织需要为哪些大型机操作系统提供 OpenTelemetry SDK 支持？

根据受访者使用的操作系统，他们对相应平台的 OpenTelemetry SDK 表达了兴趣。z/OS 作为 OpenTelemetry SDK 支持平台对受访者最为重要（35），其次是 Linux on IBM Z（13），以及对 zTPF 的一项选择。

![支持 OpenTelemetry SDK 的操作系统优先级](https://opentelemetry.io/blog/2025/mainframe-survey/q18.png)

### 问题 19：你所在组织对 OpenTelemetry Collector 的哪些功能最感兴趣，以启用大型机遥测的处理和分发？

OpenTelemetry Collector 的数据采集功能对受访者最为重要。以 agent 部署方式在数据源本地采集（20）和通过 receiver 从任意系统采集（19）得分最高。此外，指标数据聚合（20）对受访者也是高重要性功能。数据处理（15）和导出（16）、trace 采样（14）以及网关部署（14）受到超过 30% 受访者关注。基于硬件的压缩和加密对 9 位受访者重要。

![OpenTelemetry Collector 功能优先级](https://opentelemetry.io/blog/2025/mainframe-survey/q19.png)

### 问题 20：你设想 OpenTelemetry Collector 在大型机上的系统级遥测采集和处理有哪些用例？

在评估 OpenTelemetry Collector 时，受访者将采集系统性能和平台指标列为最重要用例（30）。约一半受访者认为系统日志采集和大型机的资源检测支持重要。部分受访者关注从 Kubernetes 和容器运行时采集数据，他们对 OpenTelemetry Collector 在这些用例上的应用感兴趣。

![按类别划分的 OpenTelemetry Collector 遥测采集优先级](https://opentelemetry.io/blog/2025/mainframe-survey/q20.png)

### 总结

问卷结果显示，大多数大型机从业者对 OpenTelemetry 还很陌生，优先采纳系统性能指标。对 Java、Python 和 COBOL SDK 存在需求，同时需要 collector 支持。这些发现凸显了在教育培训、语义约定以及将 OpenTelemetry 组件移植到大型机平台方面的针对性工作需求。

加入 OpenTelemetry on Mainframe SIG，为语言 SDK、插桩和社区专业能力做贡献，加速 OpenTelemetry 在大型机上的采纳。通过 Slack 频道 [#otel-mainframes](https://cloud-native.slack.com/archives/C05PXDFTCPJ) 或每周三 10:00 PT 的 [SIG 会议](https://github.com/open-telemetry/community/?tab=readme-ov-file#sig-mainframes)与 SIG 成员联系。

_本文的一个版本[最初发布][]在 Open Mainframe Project 博客上。_

[originally posted]: <https://openmainframeproject.org/blog/exploring-opentelemetry-priorities-for-mainframes-insights-from-survey-responses/>
