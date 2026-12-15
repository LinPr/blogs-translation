# 我们安全团队怎么用 ClickHouse Cloud + RunReveal

> 原文标题：How our security team uses ClickHouse Cloud + RunReveal
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-runreveal
> 发布日期：2024-09-25
> 原文作者：Julio Jimenez、Evan Johnson

---

## 核心要点

- ClickHouse 内部安全团队用 ClickHouse Cloud 做 **SIEM**（安全信息与事件管理）的数据底座，把原本为每个日志源手写一条 ETL Lambda 的架构，换成 RunReveal 的单一采集引擎。
- 换掉自建 ETL 的直接原因是成本与复杂度随数据源数量**线性增长**：每个函数都对应一个特定日志源，且采集到的数据没有统一归一化，「写好检测规则」本身变成了一次威胁建模。
- RunReveal 的 **Destinations** 特性让他们可以继续写入自己的 ClickHouse Cloud 服务，从而保留数据的完全所有权——这是选型时的硬条件。
- 收益具体体现在两处：新增数据源从「n 条 ETL 管道」变成「登记一个源」，于是团队能对基础设施的 VPC flow log 做大量细分配置以优化信噪比；检测规则本身用 SQL 写，可从 Explore 界面任意查询或 Sources 直接生成。
- RunReveal 自带一批开箱检测规则，团队在此基础上把精力放在 ClickHouse 业务特有的安全边界上，并用 correlation 功能聚合信号、用 git 做 detection as code。

## 导读

这是一篇内部实践分享：一家数据库公司怎么给自己搭安全日志系统，以及为什么最后没有自建。文章从「ClickHouse 天生适合当 SIEM 存储」的五个理由讲起，然后坦白自建 ETL 阶段踩的坑——每条数据源一个 Lambda、数据不归一化、检测规则难写。接着讲引入 RunReveal 之后的架构变化与具体收益，最后用两个客户（Temporal、Lumos）的引言收尾。读完你能拿到的不只是一次工具选型记录，还有一个判断标准：当「采集与归一化」的成本开始吃掉「写检测」的精力时，就该把那部分外包出去。

---

## 引言

安全日志是 ClickHouse 稳健的企业安全体系的基石。它指的是对组织 IT 环境中各类系统、应用与设备产生的日志数据做系统性的收集、存储与分析。这些日志提供了活动的时间顺序记录，对监控、发现和响应安全事件，或处理一般的排查请求来说都是必需的。

## 把 ClickHouse 当 SIEM（CHaaS？）

对 ClickHouse 安全团队来说，选择 ClickHouse 作为[安全信息与事件管理（SIEM）](https://clickhouse.com/engineering-resources/siem)的底层技术是显而易见的决定：

* 我们团队本身对 ClickHouse 已有从基础到中级的了解。
* ClickHouse 支持来自我们所有安全日志源的任何数据格式。
* 告警与可视化可以通过官方的 ClickHouse Grafana Plugin 实现。
* 许多安全日志的体量极其庞大，意味着我们需要一个能有效压缩日志、同时保持快速查询访问的解决方案，从而让我们能快速高效地响应安全事件。我们从[内部](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)和[外部用例](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/)都知道，ClickHouse 是这类数据的优秀存储引擎，能满足这些要求。
* 作为托管版 ClickHouse 服务，用 ClickHouse Cloud 做 SIEM 是个省心的方案，比传统 SIEM 更快、更可靠。
* 与我们的社区和客户一样，在线支持只有一步之遥。

有了一批很有说服力的客户参考（包括 Temporal 和 Lumos，他们证明了易用性、部署与成本效益），我们确信 RunReveal + ClickHouse 能解决我们现有的挑战，是最佳组合。

> "RunReveal（由 ClickHouse 支撑）让 Temporal 快速上线，方案能随我们的数据量轻松扩展，而且与我们可观测性栈里其他地方用的工具风格一致。这让我们可以把精力放在写检测规则和自动化响应上。"
>
> —— Dave Green，Temporal 安全工程师

## 遗留的 ETL

我们最早把 ClickHouse Cloud 当 SIEM 用的架构，是从每个数据源到 ClickHouse 各写一个显式的 ETL（Extract Transform Load）Lambda 函数，如下图所示。

![runreveal_arch.jpg](https://cms.clickhouse-dev.com:1337/uploads/runreveal_arch_5403c8ce36.jpg)

每个函数都专属于它要抽取并加载到 ClickHouse 的那个数据源，从这张图里一眼就能看出来。结果是，数据源数量的增长会对成本和工程复杂度产生按比例的影响。Lambda 函数有可扩展、搭建快的优点，但它们很快就变得笨重、难以维护。新增数据源不是开箱即用的过程，因为采集到的数据并没有统一归一化。这让「开发好的检测规则」本身就变成了一次威胁建模练习。

尽管 ClickHouse Cloud 服务从来不是瓶颈，但如果我们想专注于检测，就需要一个不同的方案来采集和归一化日志。

## RunReveal 登场

RunReveal 是一个安全数据平台，用来从 SaaS 与云服务采集原始日志、把它们摄入 ClickHouse Cloud，并自动检测你环境中的异常与失陷。他们让采集、检测、富化和搜索都比任何传统 SIEM 更简单，同时也解决了我们自己用 Lambda 函数实现大部分功能时遇到的挑战。

一开始和 RunReveal 合作，我们就感觉在云安全的思路上一拍即合。他们始终是一个重视技术协作、把安全看作数据、把检测看作代码的伙伴。

我们迁移了整个内部安全日志项目，并在 POC 阶段就新增了几个高价值数据源。RunReveal 的 Destinations 特性让我们可以使用自己的 ClickHouse Cloud 服务，确保我们对数据有完整的所有权。

对我们团队来说，最大的效率放大器是新增数据源竟然如此简单。我们从 n 条（甚至更多）ETL 管道，变成 RunReveal 里一个单一的、抽象化的摄入引擎（ETLaaS？），还附带健康检查和通知！

![explore_runreveal.png](https://cms.clickhouse-dev.com:1337/uploads/explore_runreveal_1cd7e7c9d9.png)

部署新数据源的便捷与速度，让安全团队对我们基础设施的 VPC flow log 获得了极好的可见性。为了优化成本，团队必须最大化其打算监控的网络流量的信噪比。这不可避免地导致大量不同的 flow log 配置。在基础设施即代码和 RunReveal 的加持下，这不成问题。

![runreveal_alerts_sources.jpg](https://cms.clickhouse-dev.com:1337/uploads/runreveal_alerts_sources_e204341544.jpg)

RunReveal 通过与我们关心的每个日志提供方深度集成，让连接各个数据源变得简单。当 RunReveal 集成一个日志源时，会归一化原始日志，并用有用的安全上下文富化日志，让配置变得轻而易举。任何数据源变得不健康时 RunReveal 会告警，并且记录我们写入的每一个字节。重要的是，RunReveal 集成了我们在意的工具，所以我们能在 Slack 里收到告警、用 GitHub 管理检测规则、并用 Security Orchestration, Automation and Response（SOAR）工具搭建自动化响应。

> 💡 **译注**：为什么「归一化」这件事比「能不能存」更决定成败？安全检测的本质是「跨源关联」——比如「Okta 里新建了一个用户，五分钟后这个用户从没出现过的国家登录了 AWS」。如果两个日志源的字段名、时间语义、实体标识各不相同，写这条规则的代价就从一句 SQL 变成一堆 ETL 映射代码。所以 SIEM 里真正贵的不是存储和查询，而是让不同来源的数据在 schema 层面可对齐；一旦把这块交给平台，团队写的每一条检测都能复用同一套字段假设。

## 检测

作为数据检测平台、下一代 SIEM，RunReveal 处于有利位置，能胜过那些使用较慢的分析型或 OLTP 数据库的竞品。因为构建在 ClickHouse 之上，RunReveal 能通过 Web UI 和 CLI 暴露 SQL，从而发挥它作为查询引擎的速度优势。

开箱即用，RunReveal 为所有支持的数据源自带大量（且持续增加）的检测规则。用户可以查看和编辑那些最终在 ClickHouse 上运行、构成检测的 SQL 查询，以更好地贴合自己的具体需求。

RunReveal 用整体化的方式，扫描存储在 ClickHouse 里的所有日志，既能识别攻击模式，也能识别单个信号。只有在发现紧急情况时我们才会被通知，否则我们收到的是一份每日可配置报告。

编写检测和添加数据源一样简单。一条检测用 SQL 写，可以凭空创建，也可以从 Explore 界面里的任何查询创建。它们还能从平台里的其他产物（比如 Sources）生成。举例来说，如果你有一个数据源有问题，你可以查询该数据源的错误并在当场创建一条检测。

下面这条是我们第一条检测规则，用于在某个 Okta 应用向另一个应用推送 profile 失败时告警。这算不上什么 1337c0d3 级别的安全工作，但当根因只是一个简单的 profile 推送错误时，它缩短了定位和调试访问管理问题所需的时间。

![runreveal_detection.png](https://cms.clickhouse-dev.com:1337/uploads/runreveal_detection_4c6c4a616d.png)

RunReveal 开箱即用的检测规则帮我们快速轻松地搭起了安全监控项目，让我们能专注于构建那些贴合 ClickHouse 业务独有安全边界的检测规则。

为了做到这点，我们正在利用 RunReveal 的 correlation 功能来收集和聚合信号，并开始用 detection as code 的工作流把检测规则维护在 git 里。ClickHouse Cloud 与 RunReveal 无缝协作，管理我们的安全数据并把它投入运营，而不带来头痛。

## 结论

相比可观测性用例，ClickHouse 在安全领域的应用可能没那么广为人知，但它无可否认地已经成为我们安全项目的关键组件。引入 RunReveal 巩固了我们在安全场景使用 ClickHouse 的道路，并以可扩展的方式改善了我们对日志和检测的处理方式。Lumos 的安全团队完美地概括了我们使用 RunReveal 的体验。

> "RunReveal（跑在 ClickHouse 上）对我们这个小安全团队起到了关键作用，让我们能轻松地跨整个基础设施和 SaaS 栈创建可执行的检测规则。"
>
> —— Ethan Houston，Lumos 高级安全工程师

## 总结

- **ClickHouse 当 SIEM 的核心优势是压缩与查询速度的组合**：安全日志体量大、查询又要快，这两点同时成立的引擎不多，而按 `system.query_log` 那种「先存下来再查」的思路，压缩率直接决定你能保留多久的原始日志。
- **自建 ETL 的失败模式是「数据源数量 × 每条管道」**：Lambda 本身很好写，坏在每个源一个函数、一个映射，新增源的边际成本不下降。判断该不该换方案的信号，就是这条线开始吃掉写检测的精力。
- **数据所有权是选型硬条件**：RunReveal 的 Destinations 让日志仍然落在自己的 ClickHouse Cloud 服务里，而不是进厂商的黑盒存储。对安全数据来说这条几乎不可让步，因为取证与合规都要求你能自己查原始行。
- **「检测即 SQL + 开源可编辑」降低了两类成本**：一是写规则的门槛（从 DSL 变成 SQL），二是调规则的成本（能直接看、直接改平台最终执行的那条查询）。
- **开箱规则解决「冷启动」，自研规则解决「差异化」**：现成规则让监控项目几天内就能跑起来，真正该投入的是贴合自家业务边界的那部分检测，以及用 correlation 把单点信号聚成事件。
