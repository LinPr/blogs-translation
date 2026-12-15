# Langfuse 与 ClickHouse：面向现代 LLM 应用的新数据栈

> 原文标题：Langfuse and ClickHouse: A new data stack for modern LLM applications
> 原文链接：https://clickhouse.com/blog/langfuse-and-clickhouse-a-new-data-stack-for-modern-llm-applications
> 发布日期：2025-06-23
> 原文作者：ClickHouse

---

## 核心要点

- Langfuse 2023 年 3 月上线时是「单个 Docker 容器 + Postgres」的轻量架构，但到 2024 年中已承载数十亿行数据，同一份底层数据被单条 trace 视图、实时图表、dashboard 与聚合数亿条 trace 的 metrics API 同时访问。
- 2024 年夏天团队在「继续给 Postgres 加扩展和优化」与「直接上 OLAP 数据库」之间做出选择，最终选 ClickHouse，并得到 PostHog 与 Better Stack 同行的推荐。
- 新架构用 Redis 做缓存、S3 存大 payload、异步事件处理器扛高摄入，ClickHouse 处于中心，从 trace 存储到复杂分析都由它承担。
- 迁移不只是自家服务的事：数千个自托管部署同样要换库。团队在 2024 年 4 月开了一个 GitHub discussion，thread 最终积累 **120 多条评论**；2024 年 12 月发版时提供了带 UI 与后台脚本的引导式迁移，做到零停机。
- 截至 2025 年 3 月，已有**超过一千个自托管部署**在生产环境跑 ClickHouse，部分最大客户每月摄入数十亿行。
- 为降低采用门槛，Langfuse 按场景给出「菜单」：每月不到一百万条 trace 用 Docker Compose 单机就够，生产用 Helm chart 与 AWS/Azure/GCP 模板，托管则指向 ClickHouse Cloud 或 BYOC。

## 导读

这是一篇客户故事，讲 Langfuse 这个开源 LLM 工程平台为什么、以及怎样把数据底座从 Postgres 换成 ClickHouse。真正值得读的不是「ClickHouse 很快」，而是迁移的工程细节：一个开源项目如何在不破坏数千个自托管部署的前提下换掉存储引擎——先开公开讨论、再拉小范围用户测试、最后提供带 UI 的引导式迁移脚本；以及如何按不同规模给出分层的部署建议，而不是一句「上云吧」。读完你能拿到一份「开源基础设施项目做破坏性架构变更」的操作模板。

---

做一个 AI demo 应用很容易，但让它可靠地工作很难。开放式的用户输入、模型推理、以及 agent 式的工具调用，要求团队用一套新的工作流来反复度量、评估并改进这些系统。

[Langfuse](https://langfuse.com/) 帮开发者解决这个问题。它的开源 LLM 工程平台为团队提供追踪、评估和改进性能的工具——无论他们是在调试 prompt、测试模型回复，还是在分析数十亿次交互。

对处理敏感数据或大规模数据的公司来说，Langfuse 的吸引力之一在于灵活：它既可以自托管，也可以作为托管云服务使用。这种灵活性帮 Langfuse 在大型企业里获得了早期增长——但也带来了扩展难题。到 2024 年中，同时支撑其云服务与自托管产品的简单 Postgres 架构已经承压。平台要处理数十亿行数据、要在多个 UI 上执行复杂查询，还要跟上那些产生海量数据的、快速扩张的客户。总得改变点什么。

在 [2025 年 3 月旧金山的一场 ClickHouse meetup](https://www.youtube.com/watch?v=AnghkoucpN0) 上，Langfuse 联合创始人 Clemens Rawert 分享了团队如何[重构平台](https://langfuse.com/blog/2024-12-langfuse-v3-infrastructure-evolution)、把 ClickHouse 做成数据运营的「中心」。他还解释了如何把这次变更推给数千个自托管用户，把一次重大的基础设施调整变成了整个社区的收益。

## 数据太多、来得太快

Langfuse 于 2023 年 3 月发布，最初是一个非常轻、对开发者友好的配置：一个 Docker 容器，背后一个 Postgres 数据库。「这个简单架构让我们能快速起步，并在做 LLM 的早期证明我们做的东西确实有人想用，」Clemens 说。

虽然许多早期用户选择了 Langfuse Cloud，但团队惊讶地发现，越来越多大型企业——包括受监管行业里的那些——选择自托管开源版本。Clemens 解释说，平台的 MIT 许可证，叠加当时对 LLM 基础设施日益增长的兴趣，使 Langfuse 对那些需要可观测性、但无法把数据送出自己环境的团队很有吸引力。

![Langfuse User Story 01.png](https://cms.clickhouse-dev.com:1337/uploads/Langfuse_User_Story_01_8f94e0a3f0.png)

Langfuse 最初的 Postgres 数据架构随着需求增长而难以扩展。

但这波采用也带来了新挑战。随着越来越多公司把 Langfuse 集成进生产工作流，摄入量猛增。少数快速扩张的客户给 Postgres 后端带来越来越大的压力。「和许多数据密集型行业一样，我们这个行业非常受极端值驱动，」Clemens 说。

系统的压力在各个方向上增长。Langfuse 要处理数十亿行数据，伴随高 I/O，以及随 LLM 流程展开而频繁更新的 trace。同一份底层数据被多个 UI 访问：单条 trace 视图、实时图表、dashboard，以及一个聚合数亿条 trace 的 metrics API。随着使用模式越来越复杂，原来的架构越来越跟不上。

「我的联合创始人兼 CTO Max 开始严重失眠，」Clemens 说。「我们知道必须做点什么。」

## 以 ClickHouse 为新地基

到 2024 年夏天，团队走到了十字路口。「我们必须决定：是继续用 Postgres、靠扩展和优化硬扛，还是直接换 OLAP 数据库，」Clemens 说。

ClickHouse 很快成为理想选择。凭借[列式架构](https://clickhouse.com/docs/en/faq/general/columnar-database)，它提供了 Langfuse 处理增长负载所需的性能与可扩展性。它还得到了 PostHog 与 Better Stack 同行的高度推荐。「他们真的建议我们上 ClickHouse，」Clemens 说。「我们从没后悔这个决定。」

尽管 Clemens 早就高度信任 ClickHouse 这个「超级现代的数据库」，[ClickHouse Cloud](https://clickhouse.com/cloud) 的可用性让过渡更轻松。「我们对 ClickHouse Cloud 的体验真的很好，」他说。「支持团队很棒。」考虑到 Langfuse 的全球用户群与不断增长的企业足迹，区域化部署与托管备份尤其有价值。

在接下来的六个月里，Langfuse 围绕 ClickHouse 重建了平台。新架构用 Redis 做缓存、用 S3 存大 payload、用异步事件处理器应对高摄入负载。ClickHouse 位于这一切的中心，从 trace 存储到复杂分析都由它驱动。

> 💡 **译注**：为什么要把大 payload 挪去 S3？LLM 的 trace 里，prompt 与 completion 的原始文本动辄几十 KB，而一条 trace 的结构化字段（ID、时间戳、token 数、成本）只有几百字节。如果两者混在同一张表里，列式存储的压缩优势会被超宽的可变长字段拖垮，而且这些大字段在 99% 的分析查询里根本用不到。拆成「ClickHouse 存结构 + S3 存原文、按 key 回查」之后，聚合查询扫描的字节数能降一到两个数量级——这是 LLM 可观测性数据栈跟传统 APM 最不一样的一处设计。

![Langfuse User Story 02.png](https://cms.clickhouse-dev.com:1337/uploads/Langfuse_User_Story_02_4933d11743.png)

Langfuse 基于 ClickHouse 的新架构为性能与规模而建。

「我们走了很长的路，」Clemens 在回顾新架构时说。有了围绕 ClickHouse 建立的坚实基础，他们拥有了可扩展、可长期增长所需的架构。

{{< figure src="/images/posts/clickhouse/blog-0616-langfuse-and-clickhouse-a-new-data-stack-for-modern-llm-applications/01-ingest-path.svg" caption="Langfuse v3 的写入路径：SDK 事件先落 Redis 队列，大 payload 进 S3，异步 worker 处理后写入 ClickHouse，读取侧再由它同时服务 trace 视图、实时图表与 metrics API。" >}}

## 支持自托管社区

当然，重建自己的架构只是等式的一半。「我们不只是为自己的服务做这件事，」Clemens 解释道。换到 ClickHouse 也会对 Langfuse 的[自托管](https://langfuse.com/self-hosting)用户产生重大影响。数千个团队在自己的环境里运行 Langfuse，很多在生产环境。更换数据库后端意味着 Langfuse 必须谨慎推进，不能打断这些部署。

第一步是沟通。团队在 2024 年 4 月发布了一个公开的 [GitHub discussion](https://github.com/orgs/langfuse/discussions/1902)，说明他们的计划并邀请反馈。在接下来的几个月里，这个 thread 增长到 120 多条评论，他们持续分享进展、解释理由、回应社区问题。「我们很早就、很透明、也很频繁地沟通我们计划做什么、Langfuse 会怎么变，」Clemens 说。

他们还邀请关键用户进入一个私密焦点小组，并发布早期版本供测试。2024 年 12 月正式版发布时，Langfuse 提供了引导式的迁移体验，带 UI 和后台脚本，帮用户从 Postgres 迁到 ClickHouse 而不停机。「很多用户对此非常满意，」Clemens 说。

新版本 Langfuse v3 的采用速度很快，势头也很好。截至 2025 年 3 月，已有超过一千个自托管部署在生产环境运行 ClickHouse。「我们一些最大的用户摄入数十亿行数据，」Clemens 说。「他们告诉我们原以为这次迁移会是个噩梦，但最后非常满意。」

## 让 ClickHouse 易于采用

作为转向 ClickHouse 的一部分，Langfuse 团队还必须重新思考新用户——尤其是自托管用户——该如何上手。相比 Postgres，ClickHouse 引入了几个新的活动部件，一些团队自然对管理一套更复杂的数据库配置感到犹豫。「当你推出一个开发者不那么熟悉的数据库时，肯定会有顾虑，」Clemens 说。

为了缓解过渡，Langfuse 做了一份 Clemens 称之为「菜单」的[选项清单](https://langfuse.com/self-hosting/infrastructure/clickhouse)，针对不同场景裁剪。对于小规模或概念验证部署，他们推荐在虚拟机上用 Docker Compose 跑 Langfuse。这套配置起起来很容易，适合每月摄入不到一百万条 trace 的团队。生产用途方面，Langfuse 提供 Helm chart 以及面向 AWS、Azure 与 GCP 的部署模板。

对于想要托管体验的团队，Langfuse 会指引用户去看 ClickHouse Cloud（「它很棒，我们自己就在用，」Clemens 说），或者 ClickHouse 的 [Bring Your Own Cloud（BYOC）](https://clickhouse.com/cloud/bring-your-own-cloud)方案——由 ClickHouse 团队在客户自己的云环境内运维实例。Clemens 说，后者「对于希望把数据留在自己边界内的企业非常有吸引力」。当然，对于想要完全托管方案的客户，Langfuse Cloud 也仍是可选项。

这种灵活性让各种规模的公司都更容易上手——无论他们是在快速搭一个内部测试，还是在准备生产环境摄入数十亿行。

## 为增长而建的数据栈

Langfuse 转向 ClickHouse，标志着公司在支持其云端与自托管用户的方式上出现了转折点。通过围绕一个更快、更可扩展的数据库重建，并提供灵活的部署选项，这个平台能处理企业级 LLM 负载，同时没有丢掉当初让它流行的易用性。

以 ClickHouse 为中心，Langfuse 现在更有能力与它的社区一起成长。无论团队想要一个开箱即用的云服务，还是想要在自己环境里托管的控制权，他们都可以依赖同一套架构——它支撑着 Langfuse 自己的基础设施，为规模而建、在生产中验证过，并且准备好继续增长。

## 总结

- **架构替换的触发点是「同一份数据被多种访问模式同时打」**：单条 trace 视图要点查、实时图表要低延迟聚合、metrics API 要扫数亿条 trace，Postgres 在一个引擎里同时满足这三种访问模式的成本随数据量陡增。
- **迁移开源项目时，沟通成本要单独排进计划**：提前两个月开公开 discussion、把理由写清楚、邀请关键用户进焦点组、发布早期版本，这些动作让后来的「零停机迁移脚本」真正被信任。
- **分层部署建议比单一推荐更有用**：每月百万条 trace 以下用单机 Docker Compose，生产用 Helm chart / 三大云模板，需要托管则给 Cloud 或 BYOC。按规模给菜单，而不是一句话统一方案。
- **BYOC 是自托管与托管之间的第三档**：数据留在客户自己的云环境边界内，但由厂商运维——对受监管行业的自托管需求是个折中解。
- **别忽略旁路组件**：Redis 承担缓存与异步队列，S3 承接大 payload，ClickHouse 只负责它最擅长的分析——把 ETL 式的重活从数据库里挪出去，是这类架构的共同点。
