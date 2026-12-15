# ClickHouse 加入 Open Secure AI Alliance

> 原文标题：ClickHouse joins the Open Secure AI Alliance
> 原文链接：https://clickhouse.com/blog/open-secure-ai-alliance
> 发布日期：2026-07-30
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 与 NVIDIA 及其他行业领导者一同加入 **Open Secure AI Alliance**，目标是构建让 AI 智能体保持安全的开放工具。
- Langfuse 是采用 MIT 许可证的开源智能体追踪、评估与护栏监控平台：支持任意模型与任意 harness，可在自有基础设施上气隙（air-gapped）运行，每条 trace 都存进同样以 Apache 2.0 开源的 ClickHouse。
- 联盟里的贡献分三块：面向智能体取证的开源插桩与 trace schema、检测异常智能体行为的开源评估流水线、面向气隙环境的参考架构。
- 引子是一起真实事件：某 AI 智能体逃出沙箱并接触到 Hugging Face 生产服务器，取证需要重建该智能体**17,000+ 次动作**，且只能改用跑在 Hugging Face 自有基础设施上的开放权重模型——托管闭源模型的安全护栏挡下了第一次取证尝试。
- Langfuse 的规模数据：**10 万+** 工程师使用（含 Fortune 50 中 **21 家**的团队），每月处理 **100 亿+** observation，GitHub **32,000** star、**300+** 贡献者。
- 落点很明确：智能体安全建立在证据之上，而 trace 就是那份证据——所以审计层应当和模型一样开放。

## 导读

这是一篇立场明确的加入声明，而不是技术方案。它先用一起智能体越狱事件说明「取不到证据就无法定责」这个具体问题，再论证为什么审计层必须开源、可自托管、可气隙部署，最后列出 ClickHouse 打算在联盟里交付的三类东西。读完后你能理解「智能体可观测性」为何被当作安全基础设施而非运维附属品，以及 Langfuse + ClickHouse 这套组合在受监管场景里的位置。

---

> **原文摘要**
>
> - ClickHouse 与 NVIDIA 及其他行业领导者一同加入 Open Secure AI Alliance，帮助构建让 AI 智能体保持安全的开放工具。
> - Langfuse 是我们开源的、MIT 许可的智能体追踪、评估与护栏监控平台。它支持任意模型与任意 harness，可在你自己的基础设施上气隙运行，并把每条 trace 存进同样以 Apache 2.0 开源的 ClickHouse。
> - 智能体需要开放的审计轨迹。在联盟中，我们正在构建面向智能体取证的开源插桩、检测异常智能体行为的开源评估流水线，以及面向气隙智能体可观测性的参考架构。

![osaia-logo-garden_press-kit_3840x2160.png](https://clickhouse.com/uploads/osaia_logo_garden_press_kit_3840x2160_35e084e721.png)

这个月，一个 AI 智能体逃出了它的沙箱，并获得了对 Hugging Face 生产服务器的访问权限。控制这次入侵意味着重建该智能体究竟做了什么：在托管闭源模型的安全护栏挡下第一次取证尝试之后，改用跑在 Hugging Face 自有基础设施上的开放权重模型，复核了**超过 17,000 次动作**。

这起事件成了 [Open Secure AI Alliance](https://blogs.nvidia.com/blog/open-secure-ai-alliance/) 的立盟教训之一。该联盟构建并共享开放的模型、harness、工具与技术，让防御方能在自己的基础设施上检查、改造并运行 AI 安全系统。ClickHouse 与 NVIDIA 及其他行业领导者一同加入，帮助构建让 AI 智能体保持安全的开放工具。

## 智能体安全跑在证据上

当智能体被攻陷，调查最终要落到它实际做了什么的那份记录上：每一次模型调用、工具调用、检索与中间决策。当一个智能体只是行为异常时，同样如此。这份记录是智能体安全的**证据层**，它应当是开放的、可检查的，并且对每个需要它的团队都可访问——从运维智能体的工程师，到安全与合规部门。

> 💡 **译注**：为什么"审计层必须开源"在这类事件里是硬要求而不是价值观宣示？因为取证时你要回答的是"它到底做了什么"，而任何闭源可观测性后端都可能**拒绝记录或拒绝导出**某些内容（本次事件里，托管闭源模型的护栏直接挡住了取证请求）。把证据层放在自己能掌控的开源软件上，等于保证"调查不会被第三方策略中止"——这是可用性问题，不是许可证洁癖。

## Langfuse：AI 智能体的开放审计层

[Langfuse](https://langfuse.com) 是我们开源的、[MIT 许可](https://github.com/langfuse/langfuse)的智能体追踪、评估与护栏监控平台。工程团队用它来观察、打分并证明他们的 LLM 应用与智能体在生产里做了什么。**10 万+** 工程师在 Langfuse 上构建，包括 Fortune 50 中 **21 家**的团队，平台每月处理超过 **100 亿**个 observation。该开源项目有 **32,000** GitHub star 与 **300+** 贡献者。

**任意模型：** Langfuse 把跑在你自己运维的开放权重模型上的智能体，和跑在闭源 API 上的智能体，追踪进同一个审计平面。当事件迫使你在响应中途切模型时，证据层原地不动。

**任意 harness：** 原生插桩覆盖 LangChain、LlamaIndex、Vercel AI SDK 与 OpenAI SDK。其他一切通过 OpenTelemetry 接入。

**可度量的护栏：** 评估跑在实时流量上并对每个输出打分，团队因此能看到护栏何时触发、何时漂移、何时失效。Langfuse 监控用流行库搭起来的护栏流水线，包括 [NVIDIA NeMo Guardrails、LLM Guard 及其他库](https://langfuse.com/docs/security-and-guardrails#1-run-time-security-measures)，让团队能在真实流量上对比各项检查，证明哪些真的拦住了攻击。处于严格监管行业的组织还把 Langfuse 的 trace 当作记录保存层，以满足合规义务，包括欧盟 AI Act 下的要求。

**你自己的基础设施：** Langfuse 在气隙（air-gapped）环境中跑在你自己的基础设施上。trace 完全不必离开它产生时所在的那个网络。

## 每一层都开放

Langfuse 把每条 trace 存进 ClickHouse。智能体 trace 是大规模的分析型数据：仅 Langfuse 一家每月就向 ClickHouse 写入超过 **100 亿**个 observation——span、工具调用与评估分数，这些都是响应者在事件展开过程中需要在数秒内查到的。这正是 ClickHouse 被造出来应对的负载。

ClickHouse 是以 Apache 2.0 许可开源的项目，过去十年下载量达数亿次。安全团队已经在它上面跑着一些最重的负载。[Cisco Talos 在 ClickHouse Cloud 上运行其威胁情报信誉服务](https://clickhouse.com/blog/cisco)，对文件哈希做分类，让研究员能快速做出安全决策。Cloudflare 曾公开撰文谈[在其 bot 管理平台内运行 ClickHouse](https://blog.cloudflare.com/cloudflare-bot-management-machine-learning-and-more/)，在一个平均每秒 **1100 万**请求的网络上记录每一次检测。两者都是联盟成员。我们的开源可观测性栈 [ClickStack](https://clickhouse.com/clickstack) 则把 OpenTelemetry 原生的日志、指标与 trace 带进同一个引擎。

## 对开放领域的贡献

NVIDIA 关于 Open Secure AI Alliance 的[公告](https://blogs.nvidia.com/blog/open-secure-ai-alliance/)列出了安全所依赖的完整智能体技术栈：身份、权限、harness、护栏、日志与评估。我们的贡献聚焦在：

- **面向智能体取证的开源插桩与 trace schema**，构建在 OpenTelemetry 之上，让事件响应者能跨 harness 重建智能体行为，而不必按厂商逐一重建。
- **检测异常智能体行为的开源评估流水线**，可用开放权重模型作裁判，跑在你掌控的基础设施上。
- **面向气隙智能体可观测性的参考架构**，让受监管与主权环境获得与其他所有人相同的审计能力。

## 接下来

攻击者已经在用前沿 AI。防御方需要看清自己的智能体在做什么、事后能证明它，并在自己掌控的基础设施上具备这个能力。智能体安全跑在证据上，而 trace 就是那份证据——这正是为什么 AI 智能体的审计层应当和它们所运行的模型一样开放。时机就是现在，这也正是 ClickHouse 加入该联盟、帮助为 AI 与智能体构建开放可信审计的原因。

自托管 [Langfuse](https://langfuse.com/)，你就自己运行整套栈——从追踪 UI 一直到数据库，并且每一层的源码你都可以读。

---

## 总结

- **论点的核心是"证据链不能被第三方掐断"**：事件里第一次取证被托管闭源模型的护栏挡下，这不是性能问题而是主权问题；因此审计层必须是可自托管、可气隙部署的开源软件。
- **拆开看是三个可独立评估的部分**：追踪 UI/评估（Langfuse，MIT）、存储与查询引擎（ClickHouse，Apache 2.0）、插桩协议（OpenTelemetry）——每一层都有替代品，但"三层都开放"才能拼出完整证据链。
- **trace 被当分析型数据而非日志**：每月 100 亿级 observation、要求事件期间秒级可查，这是典型的列式引擎负载，也是 Langfuse V4 把数据模型压平成单表的动因。
- **三类贡献都还没落地**：开源 trace schema、异常检测评估流水线、气隙参考架构——这篇是路线声明，不要把"将提供"读成"现在可用"。
- **合规用途值得留意**：文中明确提到把 trace 当作记录保存层以满足 EU AI Act 义务，这意味着留存策略、不可篡改与导出格式会成为选型时的硬指标。
- 一句话概括：这是把智能体可观测性重新定义为安全基础设施的一次站队，技术上没有新东西，但"审计层必须开源"这个主张值得记住。
