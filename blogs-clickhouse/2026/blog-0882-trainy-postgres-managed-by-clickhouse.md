# Trainy 为何从 Amazon RDS Postgres 迁到 ClickHouse Managed Postgres

> 原文标题：Why Trainy migrated from Amazon RDS Postgres to ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/trainy-postgres-managed-by-clickhouse
> 发布日期：2026-07-15
> 原文作者：ClickHouse

---

## 核心要点

- Trainy 把开源实验跟踪器 Pluto 的指标分析放在 ClickHouse Cloud，把 run 相关的元数据放在 ClickHouse 托管的 Postgres；从 Amazon RDS 迁过来之后，首屏加载快了 **2–3 倍**。
- 迁移的核心收益是**成本**与**延迟**两项：RDS 的默认配置对当时的量级来说太贵，而首屏加载必须先查 run 元数据，元数据慢就直接体现为页面慢。
- ClickHouse Managed Postgres 跑在**本地 NVMe** 上，而不是多数托管 Postgres 用的网络存储；磁盘访问没有网络跳数，这是延迟改善的硬件层原因。
- 迁移时元数据规模约 **40–50 GB**，迁完后两个库同账号、同厂商，OLAP 与 OLTP 收在同一个屋檐下。
- 性能收益可量化：Pluto 可视化查询在 P50 只要 **50–100 ms**（单次 run 常有几十万个 step）；某客户一条判断 run 是完成还是崩溃的复杂查询，从 **10–15 分钟**降到 **5 秒**。
- 写入侧从第一个客户上线至今**零丢点**，这对实验跟踪器是硬要求。

## 导读

这是一篇客户访谈，讲的是 Trainy（Y Combinator 公司）在 Pluto 这个开源实验跟踪器上做的一次数据库拆分与再合并：指标类数据天生适合 OLAP，放 ClickHouse Cloud；run 的创建时间、超参数等关系型元数据放 Postgres。原本 Postgres 跑在 Amazon RDS 上，贵且慢；ClickHouse 推出托管 Postgres 之后，他们因为已经在用 ClickHouse Cloud，顺理成章地把元数据层也搬了过去。文中给出了迁移前后的具体数字，也解释了为什么「本地 NVMe」这种看似底层的细节会直接影响用户体验。读完你能判断：什么情况下值得把 OLTP 也交给同一个厂商，以及实验跟踪这类应用对延迟的敏感点到底在哪。

---

在创办 [Trainy](https://www.trainy.ai/)（一家 Y Combinator 公司）之前，Roanak Baviskar 和 Andrew Aikawa 是同一个团队的 ML 工程师。他们和另外约 20 名工程师共用 100 多台 GPU 机器的资源池，分配方式「基本就是靠一块白板加上先到先得」。每个工程师都有自己的 deadline 和算力需求。用 Roanak 的话说，「要把公司需要的东西和算力实际怎么分配对上，变得非常困难。」

Roanak 和 Andrew 创办 Trainy 就是为了解决这个问题。两个核心产品中的第一个是 Konduktor，一个 CLI，工程师用它把 AI 负载调度到自己的机器上。它负责 GPU 健康、网络健康、日志和调试之类的事情，让 ML 工程师——按 Roanak 的说法——「可以纯粹专注在 ML 工程上，而不是 DevOps。」

我们和 Roanak、Andrew 聊了聊 Trainy 最新的产品 Pluto，以及从 Amazon RDS 迁到 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 如何让这个产品跑得更快、更便宜，同时还把两套系统收进了同一个屋檐下。

## Pluto：一个开源的实验跟踪器

ML 工程师的工作基本分两半。一半是训练模型、搭建训练用的算力，这是 Konduktor 负责的。另一半是分析结果——梳理那些 run、指标和对比，从中判断下一步该改什么。

多年来，这后半件事最好的工具是 Neptune AI。但 2025 年底，Neptune 被 OpenAI 收购，产品关停。这让 Trainy 的很多客户失去了原本工作流所依赖的实验跟踪器。他们试过主要的替代品 Weights & Biases，但在他们的规模下拿不到同样的性能。

于是 Trainy 自己做了 [Pluto](https://www.trainy.ai/pluto)，一个开源实验跟踪器。开源这一点对客户极其重要。「这基本上让 Neptune 那种情况不可能再发生，」Roanak 说，「就算我们被收购了，这东西也没法从他们手里拿走。」

性能同样关键。ML 工程师会同时看几十个训练 run，每个都带着上千个指标，寻找那个能让模型前进的架构改动或超参数改动。「你整天都在看一大堆不同的仪表盘，」Roanak 说，「你期望这些仪表盘加载得非常快，期望它们更新得非常快，也期望能非常快地吃进大量数据。」

对于同时运行 Konduktor 的团队，这两个产品作为一个系统协同工作，Trainy 也在其上构建更多集成。有个客户通过一层 MCP 把 Pluto 接到了 Linear 上，于是他们可以通过 Konduktor 启动 GPU 任务，并在 Claude Code 里总结实验结果，全程不用打开 Web UI。

## 为实验跟踪选择 ClickHouse Cloud

Pluto 的核心功能之一，是在大量 run 和大量 step 之上给出汇总视图。Andrew 说，仅这一条需求就把他们指向了 OLAP 数据库。他们从人脉圈里许多可观测性领域的先行者那里知道 ClickHouse 的口碑，而这些人都已经在依赖它。「这背后一定有原因，」Roanak 说。

他们从 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 起步。「上手真的很容易，」Andrew 说。几个小时内，他就从控制台起了一个实例，取出数据库连接串，并以环境变量的形式接进了他们的 EKS 部署。

他们最早感受到的好处之一是[扩缩容非常省心](https://clickhouse.com/docs/manage/scaling)。这在早期尤其有用——那时流量是突发式的，两次高峰之间服务基本闲着。「从早期控制成本的角度看这很好，」Andrew 说，「我们不用自己去考虑 ClickHouse 实例怎么扩，开箱就有。」

随着规模增长，[query insights](https://clickhouse.com/docs/cloud/get-started/query-insights) 成了另一个重要功能。Andrew 解释说，找出性能瓶颈、并判断瓶颈到底来自自己的服务还是来自没优化好的查询，是构建这个应用里比较难的部分之一。「控制台上有 query insights，让我们在搞清楚查询为什么慢这件事上走完了 80–90% 的路，迭代速度比自己造这套工具快得多。」

从第一天起，写入就是 100% 可靠的，Roanak 说这对实验跟踪器「极其重要」。「从第一个客户被记录以来，我们一个数据点都没丢过，」他说，「这肯定是 ClickHouse 让它成为可能的。」

对使用 Pluto 的 ML 工程师来说，一切最终还是要落到性能上。「既然这是个实验跟踪应用，那查询速度就是一切，」Roanak 说。客户的一次 run 常常带着几十万个 step，而 Pluto 可视化背后的查询在 P50 通常在 50 到 100 毫秒内返回。这个速度「对应用来说是生死攸关的」，Roanak 说，而 ClickHouse Cloud 正是让他们能交付这个速度的原因。

## 从 RDS Postgres 迁走

Pluto 的数据并非全都该放进 OLAP 存储。Andrew 解释说，指标的行为像可观测性数据，你要的是随时间做平均、取 min/max。这些放 ClickHouse。其余都是关系型的，放 Postgres——从 run 的创建时间，到启动它的超参数，再到用户想追踪的任何其他元数据。

Trainy 最初把这个 Postgres 层建在 Amazon RDS 上，但它在两个方面成了问题。第一是成本。「我们一开始用的 RDS 默认配置，对我们当时的量级来说实在是太贵了，」Andrew 说。另一个问题是速度。「我们看到加载变慢了，因为用户首次打开页面时，应用得去 RDS 请求他们实验的元数据。」

他们本来就是满意的 ClickHouse Cloud 用户，所以当 [ClickHouse 发布托管 Postgres 服务](https://clickhouse.com/blog/postgres-managed-by-clickhouse)时，这立刻就打动了他们。「因为我们已经在用 ClickHouse Cloud，所以试起来很容易，而且就在同一个账号里干活，」Roanak 说。

最大的吸引力之一是存储。ClickHouse Managed Postgres 跑在本地 NVMe 上，而不是多数托管 Postgres 服务使用的网络挂载存储。因为存储紧挨着计算、不需要跨一次网络跳数，磁盘访问更快。「NVMe 存储是个巨大的加分项，而且最终对我们 Web 应用的真实用户来说也是个巨大的加分项，」Andrew 说。

> 💡 **译注**：这里值得停一下。托管 Postgres 之所以普遍用网络存储（EBS 之类的块设备），是因为它把「计算节点无状态化」——节点挂了可以换一台挂上同一个卷。代价是每次读盘都要走一次网络，随机 I/O 的尾延迟被抬高。首屏加载恰好是这种模式：几十次点查、每次都要读索引页，延迟被逐次累加。换成 NVMe 本地盘，这一项成本直接归零，但代价是失去「换机器不丢盘」的能力，只能靠副本与备份。所以这是一个明确的取舍，不是免费的优化。

由于 Pluto 的分析本来就跑在 ClickHouse Cloud 上，把元数据层也搬过来之后，两个数据库就在同一个账号、同一个厂商之下。这些元数据并不算小——迁移时大约 40 到 50 GB，而且随着平台扩展预计还会增长。

## 用 ClickHouse Managed Postgres 首屏快达 3 倍

对比迁移前后的 session 数据，ClickHouse 托管 Postgres 上的首屏加载比 Amazon RDS 快 **2 到 3 倍**。由于首屏加载依赖拉取 run 元数据，更快的存储就意味着用户感受到更快的应用。「整体上响应性好太多了，」Andrew 说。「这些毫秒对客户体验是实打实有意义的，因为用户一天要刷新仪表盘 300 次，累积起来影响很大，」Roanak 补充道。

![exec-1212310f-a6be-4b1b-8256-ab61edc191da.png](https://clickhouse.com/uploads/exec_1212310f_a6be_4b1b_8256_ab61edc191da_4bc9a9f3c3.png)

*迁移完成后 Andrew 发给 ClickHouse 团队的一条 Slack 消息。*

Trainy 通过遥测跟踪页面加载性能，并在每个版本中持续改进。迁到 ClickHouse 托管 Postgres 之后，用户确实感觉到了差别。有位用户评价说：「这是它看起来最快的一次。」

另一位用户依赖一条复杂查询来判断哪些 run 完成了、哪些崩溃了。以前这条查询要跑 10–15 分钟。现在只要 5 秒就能返回结果。

> 把性能推上去、把延迟降下来，是改善 Pluto 侧客户体验的头号要事。所以当我们看到 ClickHouse 托管 Postgres 给出的结果时，这个决定根本不用想。
>
> —— Roanak Baviskar，联合创始人兼 CEO

## Trainy 与 ClickHouse 的下一步

Trainy 接下来的优先事项之一，是加深对 Pluto 中数据的 agentic 访问能力，横跨 ClickHouse 和 Postgres。在他们已经开始的 MCP 集成之上，工程师可以自动化实验、让 agent 去优化模型，类似 Andrej Karpathy 在他的 [autoresearch](https://github.com/karpathy/autoresearch) 项目里展示的那种做法。

另一个是财务运营。ML 工程负责人会想知道上个月或上个季度每个项目花了多少钱。这意味着要把 ClickHouse 里的 GPU 小时数和系统级指标，与 Postgres 里的 run 操作记录 join 起来。今天这些数据分处两个存储，但把查询统一起来之后，就能得到单一视图：哪个研究员、哪个项目花了多少 GPU 小时——用 Andrew 的话说，「让人知道该把 GPU 预算优先投向哪里。」

这两个优先事项都正好对应 ClickHouse Cloud 原生提供的能力。[ClickHouse 的远程 MCP server](https://clickhouse.com/docs/cloud/features/ai-ml/remote-mcp) 给 agent 提供了一条受治理、按权限限定范围的途径进入 ClickHouse 数据；而平台自带的托管摄取服务 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 可以通过 CDC 把 Postgres 数据复制进 ClickHouse，于是指标和元数据可以放在一起查询。

三年前创办 Trainy、为了解决算力分配混乱且不匹配的问题，如今 Roanak 和 Andrew 在形容 ClickHouse Cloud 时说法完全一致：「可靠、简单、快。」

---

## 试用 ClickHouse 托管 Postgres

ClickHouse + Postgres 已经成为规模化应用统一的数据栈。随着 Managed Postgres 在 ClickHouse Cloud 中可用，这套栈已经变成一个第一天就该做的决定。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-1326-try-postgres-managed-by-clickhouse-sign-up&utm_blogctaid=1326)

## 总结

- **按数据形态拆库，而不是按习惯拆库**：指标是 OLAP（要随时间做平均、取 min/max），run 元数据是 OLTP（点查、关系约束）——这是 Trainy 一开始就分对了的部分，迁移只是换了一个更合适的承载方。
- **托管服务的真实价值常在硬件层**：2–3 倍的首屏改善并非来自 SQL 调优，而是 NVMe 本地盘相对于网络存储省掉的那次网络跳数，对「一天刷 300 次仪表盘」的交互式场景会被放大。
- **同厂商合并降低的是隐性成本**：同账号、同厂商意味着不必为两套计费、两套网络出口、两套支持流程付出运维注意力成本，40–50 GB 的元数据量级下尤其划算。
- **规模化的判断标准是 P50**：几十万个 step 的可视化查询能在 50–100 ms 返回，才算「实验跟踪器可用」，这是这类应用区别于普通 CRUD 的硬指标。
- **留意 ClickHouse 之外的配套**：文末提到的远程 MCP server 与 ClickPipes（CDC 复制 Postgres 进 ClickHouse）才是「OLAP + OLTP 同一屋檐」真正闭环的地方——单靠迁移本身，跨库 join 仍然是分离的。
