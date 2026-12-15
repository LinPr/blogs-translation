# clickhouse.build：用 agentic CLI 加速 Postgres 应用接入 ClickHouse

> 原文标题：clickhouse.build: An agentic CLI to accelerate Postgres apps with ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-build-agentic-cli-accelerate-postgres-clickhouse-apps
> 发布日期：2026-04-17
> 原文作者：Ryadh Dahimene, Pete Hampton and Al Brown

---

## 核心要点

- `clickhouse.build` 是一个**开源、agentic 的 CLI**，目标不是替换 Postgres，而是让同一个应用里「事务走 Postgres、分析走 ClickHouse」，把现有 Postgres + TypeScript 应用的分析查询迁到 ClickHouse。
- 工作流由 **3 个主 agent + 1 个 QA 子 agent** 组成：Scanner 扫代码挑出该迁的查询，Data migrator 生成 ClickPipes Postgres CDC 的 API payload，Code migrator 改写 SQL 与 TypeScript；QA 子 agent 拿参考代码库做基线校验。
- 官方给出的时间预期是**一小时内跑通 PoC**：扫描 → 建同步 → 改代码 → 设 `USE_CLICKHOUSE=true` 切换后端对比性能。
- 覆盖面目前是 TypeScript 代码，支持直连 Postgres driver，也支持 Prisma 与 Drizzle 的 query builder；同步侧走 `curl` 调 ClickHouse Cloud API 配置 ClickPipes，**账号与实例信息仍需人工补全**。
- 改写采用「策略模式」的向后兼容做法：`lib/strategies` 下为两个数据库各生成一份实现，`lib/db.ts` 按 feature flag 切换，原有 Postgres 路径保留，可随时回退。
- 路线图上明写下一步是 MySQL、MongoDB 等其他事务型数据库，以及 Python、Go、Rust、Ruby 等 TypeScript 之外的语言。

## 导读

这篇文章发布的是 ClickHouse 官方的一个开源工具，但它真正想说服你的是数据栈的形态：单靠 Postgres 扛分析查询，要么把实例撑大，要么和复制较劲，而把分析分流到 ClickHouse 能让两边都回到各自擅长的负载上。难的不是这个结论，而是迁移本身——找出哪些查询该迁、需要同步哪些表、代码怎么改还不破坏现有功能，这几件事通常要花掉几周。clickhouse.build 把这套流程拆成三个专职 agent 加一个校验子 agent，用扫描报告和 ClickPipes API 串起来，目标是把 PoC 时间压到一小时以内。读完你能判断它适用于什么样的代码库、哪些步骤还需要人接手，以及作者为什么坚持「人在环路里」和「向后兼容」这两条设计原则。

---

[clickhouse.build](https://github.com/ClickHouse/clickhouse.build) 是一个开源、agentic 的 CLI，用来加速 ClickHouse 在你已有的、由 Postgres 支撑的 TypeScript 应用中的落地。它的目标不是取代 Postgres，而是把 ClickHouse 与 Postgres 无缝组合起来承担分析型负载，让同一个应用同时用上两个数据库各自的长处。

它使用一套多 agent 工作流：

* 扫描你的 Postgres 代码库，识别出分析型查询（无论是以内联 SQL 写死的，还是通过 ORM 构造的）
* 判断支撑这些分析查询需要哪些表，并据此生成一份计划
* 通过 ClickPipes API 帮助把相关的表自动同步到 ClickHouse Cloud
* 改写代码中相应的部分，让分析走 ClickHouse、事务走 Postgres，同时引入 feature flag 保持应用向后兼容

clickhouse.build 的定位是加速器，能帮你在**一小时内**得到一个可用的概念验证（PoC）。你可以用这个 PoC 评估应用在 Postgres + ClickHouse 组合后端下的实际表现。

已经在评估 Postgres + ClickHouse？[直接跳到它如何工作](#how-clickhousebuild-works)，或者继续往下读，看看这两个数据库为什么放在一起这么好用。

![chbuild.png](https://clickhouse.com/uploads/chbuild_8f68f3f55e.png)

---

## 今天就来试用 clickhouse.build

现在就可以配合 ClickHouse Cloud 的免费试用体验 clickhouse.build，一小时内拿到一个能跑的 PoC。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-400-try-clickhouse-build-today-sign-up&utm_blogctaid=400)

---

clickhouse.build 的工作是与 AWS Prototyping and Cloud Engineering（[PACE](https://www.linkedin.com/groups/12710205/)）团队合作启动的，使用了 Amazon Bedrock 与 [Strands Agents SDK](https://github.com/strands-agents/sdk-python)。感谢合作伙伴在这次协作中的投入。

## Postgres + ClickHouse：默认的数据栈

Postgres 与 ClickHouse 都获得了巨大的社区采用，是各自品类里最流行的开源数据库，周围各有一片繁荣的生态。这种采用让[两者成为一对难以击败的组合](https://about.gitlab.com/blog/two-sizes-fit-most-postgresql-and-clickhouse/)，而 [agentic AI 只是让这个趋势更快](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)。

### 给 Postgres 应用加上 ClickHouse

ClickHouse 并不取代 Postgres，两者是协同工作，各自承接最适合自己的负载：事务型负载交给 Postgres，分析型负载交给 ClickHouse。

很多应用后端把所有查询都发给 Postgres，无论是按 ID 取一行的 `SELECT *`，还是对 10 万行做 `SUM() … GROUP BY`。前者正是 Postgres 的强项，后者在 ClickHouse 里可以快 100–1000 倍。

![chb_pgonly_diag.jpg](https://clickhouse.com/uploads/chb_pgonly_diag_8a9fd8e7ea.jpg)

改用 Postgres + ClickHouse 之后，你的应用后端可以把查询发给真正适合它的那个数据库。你不再需要把 Postgres 的规格一味撑大，也不必和复制机制较劲，同时还能改善用户侧的性能与体验。不过搭出这个新架构的原型可能要花几周，尤其是你第一次用 ClickHouse 的时候：要找出该迁的查询、配置数据同步、改动后端集成。而搭这个原型，正是 clickhouse.build 能帮上忙的地方。

![chb_pg_and_ch_diag.jpg](https://clickhouse.com/uploads/chb_pg_and_ch_diag_b7774d3bf6.jpg)

## clickhouse.build 如何工作 {#how-clickhousebuild-works}

clickhouse.build CLI 使用多个任务专用的 agent，把 Postgres 支撑的 TypeScript 应用迁移到 Postgres + ClickHouse 架构。这些 agent 既可以单独使用，也可以通过一个 all-in-one 工作流统一调用。每次提出的代码改动都会由一个质量保证（QA）子 agent 检查，而这个子 agent 已经被高质量的参考示例增强过。

主要有 3 个 agent：

{{< figure src="/images/posts/clickhouse/blog-0226-clickhouse-build-agentic-cli-accelerate-postgres-clickhouse-apps/01-flow.svg" caption="三个主 agent 依次交接：Scanner 产出扫描报告，Data migrator 换算成 ClickPipes API 调用，Code migrator 落改代码；每一步的改动都要过 QA 子 agent。" >}}

### Scanner

Scanner agent 扫描你的 TypeScript 代码库，找出其中的 Postgres 查询。它目前既支持在代码里直接用 Postgres driver 写查询，也支持使用 Prisma 与 Drizzle ORM 的 query builder。

一旦找到查询，它会逐一检查，判断这个查询更适合 Postgres 还是 ClickHouse：单行查找和 insert/update/delete 操作通常最适合 Postgres，而 COUNT、SUM、GROUP BY 在 ClickHouse 里更优。Scanner agent 会产出一份结构化报告，列出被识别出来、应当迁移到 ClickHouse 的查询。

（原文此处嵌入一段演示视频：[scanner_agent](https://clickhouse.com/uploads/scanner_agent_edited_9c0226e9f2.mp4)。）

*Scanner agent 单独运行（不走 all-in-one 工作流）的演示*

### Data migrator

Data migrator agent 负责协助把必要的 Postgres 表同步到 ClickHouse。它根据 Scanner agent 识别出的查询，判断 ClickHouse 需要哪些表才能支撑这些查询，然后生成相应的 ClickPipes API payload，用来配置 [ClickPipes Postgres CDC connector](https://clickhouse.com/docs/integrations/clickpipes/postgres)。这个 connector 让 ClickHouse 与 Postgres 保持同步：先回填全部历史数据，之后持续维持一条从 Postgres 到 ClickHouse 的实时变更流。

（原文此处嵌入一段演示视频：[data_agent](https://clickhouse.com/uploads/data_agent_edited_09657be342.mp4)。）

*Data migrator agent 单独运行（不走 all-in-one 工作流）的演示*

### Code migrator

Code migrator agent 负责更新查询与代码。它会把 SQL 语法调整成 ClickHouse 下正确的写法（Postgres 与 ClickHouse 之间的查询常常无需改动就能兼容，但并不总是如此，尤其是使用了 ORM query builder 的时候），并把 TypeScript 代码改成通过[官方 ClickHouse JS client](https://clickhouse.com/docs/integrations/javascript) 访问 ClickHouse。这个 agent 在每一个重要步骤之后都会暂停迁移，请求人给出输入，接受或拒绝它提出的改动。你也可以用一条命令接受全部改动。

Code migrator 不会删掉你原有、正在工作的 Postgres 查询，而是采用一种向后兼容的间接层模式：两个数据库各自的查询被移到独立的工具文件里，再由一个 feature flag 让你在运行时选择使用哪个后端。这意味着在评估迁移后的应用时，你可以轻松在两种模式之间来回切换，对比性能与正确性。

#### QA agent

QA agent 是 Code migrator 的子 agent，负责校验任何被做出的改动。Code migrator 会先提出它打算做什么，再询问 QA agent 这个改动是否合适。QA agent 会扫描改动并执行检查与校验，把其中的模式与一系列已经在成功使用 Postgres + ClickHouse 的参考代码库中的模式做比对。

（原文此处嵌入一段演示视频：[code_agent](https://clickhouse.com/uploads/code_agent_edited_dcaa9e767e.mp4)。）

*Code migrator agent 单独运行（不走 all-in-one 工作流）的演示*

### All-in-one 工作流

每个 agent 都可以单独使用，但 CLI 也提供了一个 all-in-one 工作流，按正确顺序调用每个 agent（scanner → data migrator → code migrator）。这也是为 PoC 使用这个 CLI 时通常推荐的方式，不过如果你就是想自己手动调用 agent，我们也不会拦着你。

## 使用 clickhouse.build

CLI 可以从 [clickhouse.build 的 GitHub 仓库](https://github.com/ClickHouse/clickhouse.build)获取，README 里有安装与配置的详细说明。

配置好 CLI 之后，**我们建议在你的应用仓库里新建一个分支来做这件事**，然后运行 all-in-one 迁移工作流：

```py
uv run main.py migrate /path/to/your/repo --replication-mode cdc
```

这会按顺序走完所有 agent：scanner → data migrator → code migrator。**默认情况下这些 agent 并非完全自主**，CLI 会一路提示你审阅、接受或拒绝改动，当然你也可以选择“全部接受”。

Scanner agent 会通读你的代码，发现你的 Postgres 查询，并输出一份结构化的 JSON 文件，里面记录了查询本身、一段描述以及它们所在的位置。Data migrator agent 读取这份扫描文件，提取出需要复制到 ClickHouse 的表名。在设置了 `--replication-mode cdc` 选项的情况下，**Data migrator agent 会产出通过 [ClickHouse Cloud API](https://clickhouse.com/docs/cloud/manage/api/api-overview) 配置 ClickPipes Postgres CDC 所需的 `curl` 命令**。

目前 **ClickPipes 的配置命令需要一些手动输入**。随命令一起输出的还有一些环境变量，你需要补全 ClickHouse Cloud 账号与 Postgres 实例的相关细节；填好这些细节之后，`curl` 命令需要你自己执行。

（原文此处嵌入一段演示视频：[clickpipes 配置](https://clickhouse.com/uploads/clickpipes_edited_5b36b1f53f.mp4)。）

*运行 ClickPipes 配置命令，并在 ClickHouse Cloud 中验证 ClickPipes 服务在正常运行的演示*

Code migrator agent 是整条工作流的最后一块。它先加载扫描文件，用你项目的包管理器安装 [clickhouse.js driver](https://clickhouse.com/docs/integrations/javascript)。在把一些 Postgres + ClickHouse 实现的参考示例载入自己的上下文之后，这个 agent 开始分析你的代码库，制定改动计划。

这个 agent 的目标是实现「策略模式」，即把具体的后端实现抽象出去。这个模式意味着你可以用一个简单的 feature flag，在原来的 Postgres 后端和新的 ClickHouse + Postgres 后端之间切换。`lib/strategies` 下会为 Postgres 和 ClickHouse 各生成一个文件，里面分别是通过对应数据库服务查询的逻辑。agent 会尝试找出把它正确集成进你项目的方式，因此这一步的产出可能略有差异。一种常见的做法是在 `lib/db.ts` 里实现数据库配置，由它来决定切换哪个策略，然后把你现有的路由改为使用 `db.ts` 中配置的后端。

每一步你都会被要求审阅改动（除非你选择了全部接受），QA 子 agent 会自动对照参考示例检查改动的基础质量。

工作流收尾时会确保你的项目能够构建，产出一份改动摘要，并说明如何用 feature flag 在两种策略之间切换。到这里你就可以评估引入 ClickHouse 对你的应用产生了什么影响了。

### 评估结果

你可以照常运行应用，默认情况下它应该仍然使用你原有的 Postgres 实现。要使用新的 ClickHouse 实现，**把新的 feature flag 加到环境变量里：`USE_CLICKHOUSE=true`**。把它改回 `false` 就能切回去。

（原文此处嵌入一段演示视频：[PoC 评估](https://clickhouse.com/uploads/evaluate_poc_edited_1e0cd66401.mp4)。）

*把应用在 Postgres 与 ClickHouse 后端之间切换的演示，性能提升 3 倍。*

我们建议测试应用的常规流程，往 Postgres 里插入新的行来验证复制，并对比开启与不开启 ClickHouse feature flag 时各功能的性能。

很多情况下差异是立刻可见的：你应该会看到展示分析的统计、图表和表格加载快了好几倍，而且感觉不到延迟。不过加点日志把真实数字打出来会更好玩。

你看到的性能变化幅度可能不同，但总体规律是：数据量越大，性能收益越大。

## clickhouse.build 的设计原则

clickhouse.build 是一个高度有主张的实现。它的设计来自我们在构建 [data warehousing](https://clickhouse.com/blog/ai-first-data-warehouse)、[面向 SRE 的 agent](https://www.youtube.com/watch?v=og8ieNxixp4) 以及 [agentic analytics](https://clickhouse.com/blog/agent-facing-analytics) 的 agent 时积累的经验。

我们相信最好的 agentic 流程是**把人类留在环路里**，不只是让你知情，也让你参与到实际执行的动作当中。**向后兼容**则确保我们能够验证正确性、评估改动的真实影响。

> 💡 **译注**：为什么这两条被放在设计原则的第一位？因为 agent 改代码这件事的风险分布很特殊——错误往往不是「跑不起来」，而是「跑起来了但结果错了」。策略模式 + feature flag 之所以关键，在于它把迁移变成可回退、可对照的实验：同一个功能在两种后端下各跑一遍，答案不一致就立刻暴露，而如果没有这条回头路，你只能相信 agent 说它改对了。这也是为什么 QA agent 要拿真实参考代码库比对——单靠模型自评，抓不到「语法对但语义错」的那一类问题。

Agentic 工作流还很新，我们的理解仍在演进，对生产环境的改动应当保持谨慎，但**agent 在产品开发和概念验证阶段显然是加速器**。

可以通过给 agent 提供特定的上下文与指令，把它们调到适合不同任务的状态，这意味着**我们可以让一个 agent 专门负责改，让另一个 agent 专门负责验证这些改动**。我们已经看到这能有效减少错误，但并不总是完美——这也是我们仍然把人类留在身边的原因。

**评估（evaluation）也许是当今 agentic 工作流里影响最大、却最少被探索的部分**。把质量做到 80% 相对容易，但越过这道坎需要相当大的投入。我们认为这正是评估变得关键的地方，它让我们能够持续审阅、评价与改进。但评估本身也很难做，而且容易被忘掉。为了缓解这一点，我们的目标是把评估内嵌进工作流本身，并随着这个领域的发展引入新的技术与工具。

**开源是前进的方向。** clickhouse.build 背后没有什么秘密配方。多数公司在构建专有 agent，通过某个黑盒 API 提供服务，而我们决定做一个开放的、客户端侧的应用，免费用、也随便改。想要接入一个新的 LLM API？想要支持一个新的数据库？[非常欢迎你来贡献](https://github.com/ClickHouse/clickhouse.build)。

## 接下来是什么？

[用 ClickHouse 加速 Postgres](https://clickhouse.com/resources/engineering/managed-postgres-for-ai-and-real-time-apps) 只是 clickhouse.build 的起点。我们先从 Postgres 做起，是因为这个组合已经成为高性能应用的默认数据栈。但其他事务型数据库，比如 MySQL 或 MongoDB，同样能从中受益，是很自然的下一步。

同样，我们预期把支持范围扩展到 TypeScript 应用之外，下一步可能的候选是 Python、Go、Rust 或 Ruby。

我们还认为这套模式不只对应用开发者有益，对数据工程师和分析工程师同样如此——在这些场景里，ClickHouse 可以降低云数据仓库的成本并加速其负载。

clickhouse.build 是开源的，也开放贡献。欢迎反馈、建议与评论，也欢迎来我们的 [Community Slack](https://clickhouse.com/slack) 聊聊。

---

## 今天就来试用 clickhouse.build

现在就可以配合 ClickHouse Cloud 的免费试用体验 clickhouse.build，一小时内拿到一个能跑的 PoC。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-401-try-clickhouse-build-today-sign-up&utm_blogctaid=401)

---

## 总结

- **它解决的是迁移成本，不是数据库选型**：结论「分析查询该去 ClickHouse」早就成立，卡点在于找查询、配同步、改代码这几周的工程量；把这几步做成 agent 工作流，才是这个工具的价值所在。
- **三个 agent + 一个校验子 agent 的分工是有意为之**：改代码和验代码用不同的上下文与指令调优，比让一个 agent 自查更可靠，但作者也明说这不完美，所以保留了人工审阅。
- **人仍然在每一步的环路上**：默认非全自主，ClickPipes 的 `curl` 命令甚至需要你自己补全环境变量再执行，这是刻意留出的确认点，不是没做完。
- **feature flag 是这套方案的安全网**：`USE_CLICKHOUSE=true/false` 让你能对同一功能做 A/B 对照，出问题时回退成本几乎为零——评估 PoC 时务必把这一点用起来。
- **适用范围要说清**：目前是 TypeScript + 直连 driver 或 Prisma/Drizzle，PoC 定位；生产迁移的评估、回滚与数据一致性仍需自己把关。
- **下一步方向值得留意**：MySQL、MongoDB 这类事务型数据库与 Python/Go/Rust/Ruby 都在路线图上，说明思路是把「Postgres + ClickHouse」这套模式泛化，而不是绑定在某一种栈上。
