# GitLab 如何为 5000 万用户提供亚秒级分析

> 原文标题：How GitLab serves sub-second analytics to 50 million users
> 原文链接：https://clickhouse.com/blog/how-gitlab-uses-clickhouse-to-scale-analytical-workloads
> 发布日期：2026-07-14

---

## 核心要点

- GitLab 需要的是**面向终端用户的产品分析**（不是内部 BI），服务对象是平台上 **5000 万注册用户**；此前分析负载跑在 Postgres 上，大量仪表盘贴着内部 **15 秒**性能红线，而 GitLab 的规则是「超过就不发布」。
- 选型测试中 ClickHouse 在三个维度胜出：摄取速度**快几个数量级**、同等数据集磁盘占用**少近 10 倍**、P95 查询延迟**远低于**其他候选，并且是单二进制、可跑在笔记本上、开源。
- 同一批 **1 亿行以上**的查询，在 Postgres 上要 **30–40 秒**，迁移后**不到 1 秒**；一个穿越组织、群组、子群组、项目四层嵌套模型的层级查询从 30–40 秒降到 **0.24 秒**。
- GitLab 自己写过 [ClickHouse operator](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/clickhouse-operator?ref_type=heads)（至今开源）把 ClickHouse 跑在对象存储上并水平扩展，但运维负担巨大，最终转向 **ClickHouse Cloud** + 自建 OSS 供气隙环境的混合模式。
- 摄取走 **TSV over HTTP**，配合自研 CDC 框架 [Siphon](https://handbook.gitlab.com/handbook/engineering/architecture/design-documents/siphon/)，准备把**每小时 100 GB 以上**的运维分析数据流入 ClickHouse；查询侧用「混合数据访问层」按数据范围把请求路由到 Postgres 或 ClickHouse。
- 踩坑清单：`ALTER`/删除这类 **mutation 在后台跨 part 处理**，何时真正完成不直观，需要自建「活跃 mutation」看板；**物化视图**成了主力优化手段，字典与 projection 还在路线图上。

## 导读

这是一篇客户案例，但它回答的是一个结构性问题：当「用户看得见的分析」变成产品的一部分，把分析负载压在 OLTP 数据库上会发生什么。GitLab 的答案很具体——同一个代码库要同时服务 SaaS、Dedicated 与自管理/气隙部署，所以任何技术选型都必须能在任何环境里跑起来，这条约束把「托管服务」和「单二进制」同时推到了台前。文章从瓶颈、基准测试、自研 operator 的教训，一直讲到最终把 ClickHouse 定为全公司默认 OLAP 引擎，并给出了几条踩过的坑。读者能拿到一份「何时该自建、何时该用云」的判据，以及一组可复用的迁移经验（TSV over HTTP、CDC、物化视图、混合路由层）。

---

> **TL;DR**：GitLab 需要能扛住巨大体量、并能给出亚秒级洞察的专业分析能力，于是把产品分析平台建在了 ClickHouse 上。
>
> 本文梳理了这段历程：从早期的瓶颈、与其他数据库管理系统的基准对比，一直到全面切换——如今 GitLab.com、GitLab Dedicated 以及自管理部署上的洞察都由 ClickHouse Cloud 支撑。
>
> 结果本身就说明问题：**超过 1 亿行**的查询，过去要 30–40 秒，现在**不到 1 秒**就能返回。ClickHouse 目前支撑着 Contribution Analytics、GitLab Duo 以及 SDLC 趋势等关键功能，让 GitLab 能在把分析能力全公司标准化的同时，实时跟踪工程产出与 AI 采用度。

## 引言

[Dennis Tang](https://www.linkedin.com/in/dennis-tang) 从 2018 年起就在 GitLab，起初是做平台能力的工程师，后来进入 Analytics 团队的管理层。今天，作为 Analytics 阶段的高级工程经理，他负责多个团队，覆盖从埋点到面向客户洞察的完整分析生命周期。

> 在 GitLab 内部，面向产品的分析和内部商业智能是分开的。内部工作流由另一个团队负责，Dennis 的团队专注于埋点，并把分析能力交付到平台上[他们的 5000 万注册用户](https://about.gitlab.com/)面前。

随着 GitLab 共享的 SaaS 与本地部署代码库不断演进，对实时、可扩展、面向用户的分析需求显著增长。历史上，GitLab 用 Postgres 同时承担分析与事务两类负载。Postgres 在后一类上依然出色，但团队意识到，要交付用户所要求的性能与可扩展性，他们需要为分析负载专门优化的技术。

ClickHouse 就在这时进入了视野。Postgres 与 ClickHouse 各自成为了自己领域的领先者，组成了一对强有力的搭档——Postgres 是那个因可靠性与功能完备而被信任的事务数据库，ClickHouse 则是为规模而生的高性能实时分析引擎。

本文梳理 GitLab 从 2022 年至今与 ClickHouse 的故事。它始于一次实验，很快变成了平台的基础组成部分。今天，ClickHouse 支撑着 GitLab.com 上的关键负载，包括 Contribution Analytics、GitLab Duo 和 SDLC 趋势报表。这就是 ClickHouse 如何从一个副项目，演变为 GitLab 分析业务默认 OLAP 数据库的故事。

## 从增长的需求到新的分析基座

GitLab.com 跑的是和自管理部署完全相同的软件。这个架构决策保证了「一致性」，但也意味着技术栈里的任何限制都会影响每一个用户。分析数据的规模需要专用基础设施——即使在 Postgres 里为特定功能做了[专用分片](https://about.gitlab.com/blog/2022/06/02/splitting-database-into-main-and-ci/)这类优化，很多仪表盘仍然贴着 GitLab 内部 **15 秒**的性能红线。**超过这个数字就不发布。** 一个典型例子是 CI 数据库，它记录了平台上所有与持续集成相关的用户活动。

Dennis 和他的团队清楚，如果 GitLab 想给用户交付快速、可扩展的分析——尤其是在 SaaS 与本地部署混合的环境里——他们需要一个明确为分析负载构建的新基座。

在评估中，ClickHouse 显得格外突出。它不只是在基准测试里更快——它与 GitLab 的架构原则一致。作为单个二进制，它可以跑在任何地方。它毫不费力地横向扩展。而且它是开源的。这些组合让 ClickHouse 成为推进 GitLab 分析能力的明确选择。

结果本身就说明问题：**超过 1 亿行**的查询，过去要 **30–40 秒**，现在**不到 1 秒**就能返回。

## 评估分析方案

等 Dennis 加入评估 GitLab 下一代分析架构的内部工作组时，「需要专门的分析技术」这件事已经形成共识。团队早已开始探索能处理高摄取速率、海量历史数据、快速灵活查询的替代方案，而且都不能增加运维复杂度。

GitLab 的评估聚焦在「能否满足他们的具体需求」。在测试中，ClickHouse 在几乎每个维度上都明显优于其他选项：

- **摄取速度**：ClickHouse 加载指标的**速度快几个数量级**，这对 GitLab 的高吞吐环境至关重要。
- **存储占用**：同样的数据集，ClickHouse 用的磁盘空间**少近 10 倍**。
- **查询延迟**：在 P95 分位上，ClickHouse 返回结果**远快于**其他方案，长尾也更少。

团队需要的系统要能水平扩展、把运维开销压到最低，并且能在云和自管理部署中无缝工作。

**ClickHouse 不只是更快——它更简单。** 如 Dennis 所说：「我们希望系统需要时能跑在笔记本上。」

ClickHouse 用单个二进制提供了列式分布式数据库的能力。它开源、部署简单，契合 GitLab 的「卫星服务」模型——自包含的组件独立扩展，自然地嵌入既有架构。更关键的是，它不只支持指标，还支持更广泛的可观测性与分析数据：日志、事件等等。

性能、灵活性与部署可移植性的组合，让 ClickHouse 成为明确的选择。GitLab 找的不只是一个数据库——他们在投资一个能支撑整个平台、任意规模高级分析的架构基座。

## 从验证到生产

把 ClickHouse 推到台前的那次分析计划，并不只是基础设施升级，而是一次产品计划。Dennis 的团队被要求：在 GitLab 内部构建一个统一的分析平台，让客户能清楚地看到自己是如何使用产品的。目标是帮用户找到优化工作流的机会，并在采用度加深时释放价值——而这一切都要跑在 GitLab 客户已经在用的同一套代码库里。ClickHouse 是唯一通过全部评估标准的选项。[GitLab 的 Data Insights Platform](https://handbook.gitlab.com/handbook/engineering/architecture/design-documents/data_insights_platform/) 描述了这项工作的架构。

但从一个漂亮的基准测试走向生产，并不是换个数据库那么简单。GitLab 需要确保 ClickHouse 不仅对 GitLab.com 可用，也能用在企业客户和政府客户使用的自管理与气隙环境里。

要在这种规模上交付，GitLab 必须自己解决部署问题。在采用 ClickHouse Cloud 之前，团队构建并维护了自己的 [ClickHouse operator，至今仍然开源](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/clickhouse-operator?ref_type=heads)。这套方案能与对象存储配合并水平扩展，但带来了可观的运维负担。在生产里管它并不轻松；这段经历塑造了 GitLab 后来的路线。

教训是：

> 「除非真的别无选择，不要自管。我们确实自己写了 operator，把 ClickHouse 跑在对象存储上，还做到了水平扩展——但那是巨大的运维负担。对多数团队来说，除非你必须完全掌控环境，否则这点开销不值得。」
>
> Dennis Tang，GitLab

ClickHouse Cloud 提供了同样的性能，却省下大量力气，加速了 GitLab 的交付。工程师可以在本地做原型，然后把负载扩到生产，无需操心基础设施。团队开始转向混合模式：SaaS 环境用 ClickHouse Cloud，同时保留对气隙与本地客户运行 OSS ClickHouse 的能力。

借助 ClickHouse，GitLab 的分析栈正在被重构。[Contribution Analytics](https://docs.gitlab.com/user/group/contribution_analytics/#contribution-analytics-with-clickhouse) 这类功能现在能在数据集上提供亚秒级性能。该功能呈现团队活动与个人表现的洞察，支撑诸如负载均衡、识别高绩效者或需要支持的人、评估协作模式、发现培训需求，以及用真实数据丰富回顾会议等场景。这些场景在理论上一直可行，但只有 ClickHouse 让它们在大规模下可用，同时还降低了运维开销。

![contribution_analytics.png](https://clickhouse.com/uploads/contribution_analytics_ce9bc636b7.png)

更近一些，GitLab 上线了由 ClickHouse 驱动的 GitLab Duo 与 SDLC 趋势，提供关于 AI 如何影响软件交付性能的即时洞察。该看板既跟踪传统的 DORA 指标——部署频率、变更前置时间、变更失败率、服务恢复时间——也跟踪 AI 相关指标，例如 Duo 席位采用率、代码建议采纳率、Duo Chat 使用量。通过把 AI 采用度与工程产出关联起来，GitLab 帮团队量化 GitLab Duo 的价值、优化许可证利用率，并在规模上衡量 AI 对开发速度与可靠性的真实影响。

![ai_impact_analysis.png](https://clickhouse.com/uploads/ai_impact_analysis_1ac0f26728.png)

> 「我们一直撞上扩展性与性能瓶颈，这限制了我们交付用户所需分析功能的能力。ClickHouse 给了我们所需的突破，让我们能交付那些一直被压着没发的功能。」
>
> Dennis Tang，GitLab

所有这些改进都不是渐进式的——它们是「发得出去」与「只能搁置」之间的差别。ClickHouse 让团队能够在不妥协的前提下满足 GitLab 严格的性能红线。一个例子是一个[层级查询](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/12893/diffs)：它要穿越 GitLab 深度嵌套的数据模型，其中包括组织、群组、子群组和项目——每一层都共享 issue、merge request、用户这类业务对象。这类多层 join 很难优化到亚秒级，在 Postgres 上处理 1 亿多行通常要 30–40 秒。用 ClickHouse，同一查询现在 **0.24 秒**就跑完——把一个运维瓶颈实质性地变成了实时能力。

随着信心增长，团队做了一个战略转向：ClickHouse 将成为 GitLab 所有部署中分析的默认 OLAP 引擎，Postgres 继续聚焦它的专长——OLTP 负载。

GitLab 的内部基准测试印证了这次转向的价值。在一次 POC 中，团队对比了完全相同的查询，执行时间从分钟级掉到毫秒级，而且并不需要大量调优。这个差别不只是「能感觉到」；它重新定义了团队能发布什么。

ClickHouse Cloud 的 SharedMergeTree 把这一点又推了一步：借助对象存储实现存储与计算分离，在提供这种性能的同时给出近乎无限的扩展能力。

> 💡 **译注**：GitLab 把 Postgres 和 ClickHouse 并列而不是替换，是因为两者的物理布局决定了各自的强项。Postgres 按行存储，一次事务要读写整行，适合点查、更新和强一致约束；ClickHouse 按列存储，一次扫描只读涉及的列，适合「几列 × 上亿行」的聚合。GitLab 那个 0.24 秒的层级查询正属于后者：它要跨四层嵌套做聚合，但真正需要的列很少。把它们硬塞进一个引擎，就意味着要么牺牲事务语义，要么牺牲扫描效率——这才是「OLTP 归 Postgres、OLAP 归 ClickHouse」这个分工的实际理由。

## 让每个人都能用上 ClickHouse

在 GitLab 内部推广 ClickHouse，从来不只是开启一个功能或解决一个性能瓶颈，而是要赋能整个组织。Dennis 的长期愿景更有野心：让 ClickHouse 不只是「可用」，而是成为 GitLab 每一种部署——GitLab.com、GitLab Dedicated、自管理实例——上分析业务的默认选择。

为此，GitLab 着力让 ClickHouse 在内部「傻瓜式」可采纳。配置完成后，由 ClickHouse 驱动的功能「直接就能用」，不需要额外设置。这对云端与自管理用户同样适用。

一个混合数据访问层会把查询动态路由到既有事务数据库或 ClickHouse，取决于数据范围或使用场景。这层抽象为既有功能保证了平滑过渡，让 GitLab 能在维持用户体验的同时逐步迁移负载。

所有这些都体现了一种刻意的努力：不止步于零散的单点胜利。GitLab 在把 ClickHouse 当作平台级的分析基座来投资。目标：给每一个客户交付快速、可扩展的洞察，无论他们如何、在何处运行 GitLab。

## 战略转向

在 GitLab 起步于一次性能改进的东西，变成了一个新架构的基座——以 ClickHouse 为核心，围绕规模、灵活性，以及分析产品每一部分的实时洞察。

这场变革现在支撑着一次更广泛的转向：走向事件驱动、分析优先的平台。GitLab 正在把分析构建进产品运转与演进的核心。

ClickHouse 的灵活性对这次推广至关重要。GitLab 用 **TSV over HTTP** 做摄取——一种轻量做法，让工程师无需专门工具就能上手。借助团队自研的 [CDC 框架 Siphon](https://handbook.gitlab.com/handbook/engineering/architecture/design-documents/siphon/)，GitLab 准备把**每小时 100 GB 以上**的运维分析数据流式写入 ClickHouse。与 HTTP 端点结合，这使接入变得直接。随着 GitLab 分析覆盖面扩大，韧性与可运维性这类基础设施关切变得越来越重要。ClickHouse Cloud 的内置能力——自动扩缩容、多可用区支持、无缝备份——帮团队跑得更快，同时降低了运维负担。更近的发展，比如 [make before break](https://clickhouse.com/blog/make-before-break-faster-scaling-mechanics-for-clickhouse-cloud) 的 pod 轮换，同时改善了稳定性与成本效率。

这次事件驱动的战略转向，打开了一种未来：每一个功能——无论是 DORA 看板、产品使用图表，还是 AI 使用审计——都由同一个一致、可扩展、极快的分析引擎驱动。

**通过把分析标准化到 ClickHouse，GitLab 给工程师提供了一个可以放心构建的平台：他们知道它能在客户所在的任何环境中运行、扩展并保持性能。**

## 经验

GitLab 自己写了 operator，把 ClickHouse 跑在对象存储上并水平扩展。虽然有效，但运维开销巨大。对多数团队来说，ClickHouse Cloud 用远低的复杂度提供了同样的性能，把工程师从基础设施里解放出来去做功能。

运维成熟度同样重要。虽然 GitLab 的数据大多不可变，**删除与更新这类 mutation 仍然需要仔细考虑**。比如，一次大批量删除何时彻底完成并不总是显而易见。ClickHouse 在后台跨 part 与 block 处理 mutation。目前通过查系统表或日志来观测是可行的，但不直观。一个专门的「活跃 mutation」看板会大幅改善 GitLab 在这方面的可见性。

话虽如此，产品的成熟度仍在快速演进。对 GitLab 来说，一个亮点是**内置备份能力**的加入。功能发布时，团队已经开始自建备份工具，这立刻省下了时间与精力，也消除了对自定义脚本的需求。

在性能方面，**物化视图**已成为首选的优化工具。GitLab 有内部规范，规定何时、如何使用它们，尤其是在聚合大量数据时。更高级的特性，如**字典和 projection**，尚未大量使用，但已在路线图上。

总体而言，ClickHouse 提供了惊人的速度与灵活性，但团队在建模、运维和演进分析架构时仍然必须保持思考。

## 展望

随着 GitLab 继续扩展其分析基础设施，团队正在探索更广的覆盖面：更丰富的看板、更深的可观测性，以及更细粒度的产品分析。这次转向将使 GitLab 能交付那些在旧技术栈上根本不可行的洞察与功能。

例如，AI agent 需要低延迟的分析查询响应，而且往往会产生高并发的请求量——这是传统事务数据库无法高效支撑的负载形态。满足这些需求需要一个列式实时 OLAP 数据库，例如 ClickHouse。随着 GitLab 继续构建统一的分析能力，这些功能将为整个产品打开更深入的 AI 原生洞察生成之门。

---

## 总结

- **把「面向用户的分析」压在 OLTP 库上，迟早会撞上产品红线。** GitLab 的内部阈值是 15 秒，超过就不发布；在 Postgres 上超过 1 亿行的聚合要 30–40 秒，这不是调优能解决的量级差距，而是存储布局决定的。
- **选型的三个硬指标比跑分更有说服力**：摄取速度、存储占用（同等数据集少近 10 倍）、P95 延迟。再加两条工程约束——单二进制可在任何环境运行、开源——才让它同时覆盖 SaaS、Dedicated 与气隙部署。
- **自研 operator 是可行的，但通常不划算。** GitLab 确实把 ClickHouse 跑在了对象存储上并实现了水平扩展，代价是持续的运维负担；最终形态是 SaaS 用 ClickHouse Cloud、气隙环境保留 OSS 的混合模式。
- **摄取侧用最轻的协议往往最快见效。** TSV over HTTP 让工程师无需专用工具即可接入，配合自研 CDC 框架 Siphon 可以把每小时 100 GB 以上的变更流进 ClickHouse。
- **mutation 是 ClickHouse 上最容易低估的运维面。** 删除和更新在后台跨 part 处理，完成时机不直观；上线前就该准备好活跃 mutation 的观测手段，而不是等出了问题再查系统表。
- **一句话**：OLTP 交给 Postgres，OLAP 交给 ClickHouse，中间用一层按数据范围路由的抽象层过渡，是这类「同一代码库服务多种部署形态」的产品最省事的收敛路径。
