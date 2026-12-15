# 从 Neon Postgres 迁到 ClickHouse Managed Postgres

> 原文标题：From Neon Postgres to ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/neon-to-clickhouse-managed-postgres
> 发布日期：2026-09-15

---

## 核心要点

- 四支团队把生产 Postgres 负载从 Neon 迁到了 ClickHouse Managed Postgres，动因集中在四点：高负载下的可靠性、负载增长后性能变得不可预测、基础设施成本上升、以及网络传输费用。
- 迁移后共性收益：**零连接掉线 / 零重启**、缓存命中率约 **99%**、峰值负载只占约 **10% CPU**、部分查询快 **5 倍**（一条关键查询 42 ms → 22 ms）。
- Infinitas Learning 在**完全相同的 schema** 下，p99 查询延迟从「秒级」降到「个位数毫秒」。
- 规模账本很直接：**750 GB** 库在 **16 小时**内迁完；作为对比，之前把更小的 **250 GB** 库迁到 Neon 花了 **3 天**，还需要大量人工介入。
- 四家里三家用内置的 **ClickPipes**（schema 迁移 + 并行快照初始加载 + CDC），0.5 TB 几小时迁完；第四家因为多租户数据面散落在许多 Neon 项目里，用 `pgcopydb` + 逻辑复制自建了迁移服务。
- 迁移的三个约束值得先记账：Neon 的写时复制分支是瞬时的，而 Managed Postgres 的分支走 PITR，通常要几分钟到几十分钟；`@neondatabase/serverless` 要换成标准驱动；CDC 只覆盖 `INSERT`/`UPDATE`/`DELETE`/`ADD COLUMN`，其余 DDL 得手工应用。

## 导读

这是一篇用户访谈，但它回答的问题很具体：一支团队什么时候应该把 Postgres 从 Neon 搬走，搬的时候会付出什么代价。四家受访团队规模差异极大——从两人创业公司到欧洲大型教育出版集团——但抱怨的形状惊人一致：随着数据量涨到几百 GB，连接掉线、性能抖动、账单上升这三件事会同时出现。文章最有价值的部分是迁移过程的数字对比：750 GB 用 ClickPipes 16 小时迁完，而当年 250 GB 迁进 Neon 花了 3 天。最后一部分给出了可执行的迁移清单，包括分支语义差异、驱动替换、以及 CDC 到底覆盖哪些 DDL 这类容易在切换当天才发现的细节。

---

**TL;DR：** 过去几个月，越来越多的团队把生产环境的 Postgres 负载从 Neon 迁到了 ClickHouse Managed Postgres。原因各不相同，但在我们的对话里反复出现几个共同主题：高负载下的可靠性问题、随负载增长而变得不可预测的性能、上涨的基础设施成本，以及网络传输费用。迁移之后，这些团队告诉我们他们看到了更好的可靠性、更快更一致的查询性能、更少的运维问题，以及更低的成本。多数团队用 [ClickPipes](https://clickhouse.com/docs/products/managed-postgres/migrations/clickpipes) 在几小时内就完成了数据迁移；还有一家用原生逻辑复制自建了迁移工具。

我们与其中四支团队聊了聊，了解他们的经历。他们所处的阶段差异很大：[Shipsidekick](https://www.shipsidekick.com/) 是一家 AI 驱动的物流初创公司，[socialpruf.](https://socialpruf.com/) 是一个快速增长的实时社交情报平台，[Infinitas Learning](https://www.infinitaslearning.com/) 是欧洲领先的教育出版机构之一，还有一家隐身阶段的初创公司正在多租户平台上构建 AI 数据产品。我们向每家提了同样四个问题，以下是他们的回答。

> “在完全相同的 schema 下，我们 p99 的 Postgres 查询延迟从秒级降到了个位数毫秒。”
>
> — Jerome van den Heuvel，Infinitas Learning 工程经理

## 你们公司做什么，Postgres 如何支撑你们的产品？ {#what-does-your-company-do-and-how-does-postgres-support-your-product}

**Sawyer Bateman，Shipsidekick 创始人兼 CTO：** “我们把 Shopify 与物流服务商连接起来，让发货和仓储变得无缝。Postgres 支撑了一切——从部署在 Vercel 上的 Next.js 应用，到我们的后端运营。”

**Semyon Khlavich，socialpruf. 创始人：** “我们把社交数据变成面向品牌、人才经纪公司和体育媒体公司的实时洞察。Postgres 是我们的记录系统，ClickHouse 支撑我们面向客户的分析。”

**Jerome van den Heuvel，Infinitas Learning 工程经理：** “Infinitas Learning 是欧洲最大的教育出版机构之一。我们的 Results & Insights 团队用 Postgres 和 ClickHouse 处理和分析在各类数字学习平台上完成的练习。”

**隐身阶段初创公司：** “我们构建的数据产品用 AI 自动化企业内部数据、工具和系统中的工作。我们的平台让现场部署工程师能快速搭建定制化的全栈方案，ClickHouse Managed Postgres 支撑我们的多租户控制面和客户数据面，同时与 ClickHouse 数仓原生集成以做分析。”

四家不同的产品、四种不同的规模，但底下是同一个模式：Postgres 是记录系统，而其中三家的分析侧已经有 ClickHouse 在旁边。

## 你们在 Neon 上遇到了什么挑战？ {#what-challenges-did-you-experience-with-neon}

具体细节各异，但主题相同。Neon 在这些团队起步阶段表现不错，但随着负载与生产要求增长，每家都遇到了麻烦。

对 **Shipsidekick** 来说，这成了直接影响客户的问题。Sawyer 告诉我们：“Neon 成了客户不满的来源。我们遇到频繁的崩溃、高峰期超过 10 分钟的中断，以及共享网关上连接池耗尽。即便用满了 16 个计算单元，CPU 使用率依然很高，缓存命中率却很低。”

**socialpruf.** 随着数据增长同时撞上了可靠性和成本两道墙。用 Semyon 的话说：“当我们扩到几百 GB 时，Neon 变得不可靠而且更贵。连接掉线和重启让我们的数据管道停摆，还得人工介入。更糟的是，把数据传输到 ClickHouse 的网络费用涨到了我们计算成本的一半以上。”

**Infinitas Learning** 遇到的则是运维与平台问题的组合。Jerome 说：“我们在 Neon 上遇到了几个问题：

- 支持响应变慢、变得不那么及时。
- CPU 和内存使用率在没有明确解释的情况下上升。
- Neon 弃用其 Azure 区域，迫使我们迁移。
- 在主版本之间升级 Postgres，意味着要迁到一台全新的服务器上。”

对那家**隐身阶段初创公司**来说，问题不在于故障，而在于不匹配：“Neon 的开发者体验很好，但我们的生产负载需要常开计算、逻辑复制和可预测的性能，所以它很多 serverless 的卖点对我们并不适用。换成常开 Postgres 后，API 延迟从秒级降到亚秒级，也让我们有了更简单的路径去承载 OLAP 与审计日志类负载。

当时我们的 Neon 配置也缺少我们想要的、直接可用的 FDW 与 OLAP 扩展集成。`pg_mooncake` 需要额外的、我们不愿意自己维护的基础设施，而 `pg_clickhouse` 是我们决定评估 ClickHouse Managed Postgres 的关键因素之一。现在 Postgres 加上 ClickHouse 数仓已经满足了我们大部分应用与分析需求，剩下的由控制面和托管服务承担。”

## 迁到 ClickHouse Managed Postgres 之后你们看到了什么价值？ {#what-value-have-you-seen-since-moving-to-clickhouse-managed-postgres}

每支团队都形容改善是即时发生的，而且仅仅来自平台切换，而不是重写查询或 schema。

**Shipsidekick：** “差别是即时的：零停机、99% 的缓存命中率，峰值负载在同等规格的计算上只用了大约 10% 的 CPU。我们现在付得更少，而且还有进一步缩容的空间。”

**socialpruf.：** “效果是即时的：零连接掉线、零重启，整体查询快约 30%，某些查询最多快 5 倍。一条关键查询从 42 ms 降到 22 ms。我们还消除了网络传输成本，现在能通过 PgBouncer 可靠地承载数千个并发连接。”

**Infinitas Learning：** “在完全相同的 schema 下，我们 p99 的 Postgres 查询延迟从秒级降到了个位数毫秒。我们也看到了更可靠、更可预测的性能。”

**隐身阶段初创公司：** “客户立刻感觉到了更快的 API 和应用渲染，我们团队花在绕开 SSR 查询瀑布之类优化上的时间也少了。可靠性从来不是我们在 Neon 上的主要顾虑；最大的收益在于持续强劲的性能、对基础设施更强的掌控，以及一条从 Postgres 直达 ClickHouse 的分析路径。”

这里有两件事值得拎出来说。第一，这些结果与 ClickHouse Managed Postgres 架构的优势一致——它用本地 NVMe 存储消除了网络附加存储的瓶颈，这有助于带来更快、而且同样重要的更可预测的查询性能。第二，对已经在用 ClickHouse 做分析的团队来说，两套系统现在位于同一个平台上，于是把变更从 Postgres 流式传输到 ClickHouse 的网络传输费直接就消失了，而 [pg\_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/introduction) 又给了他们一条从 Postgres 查询直达 ClickHouse 数仓的路径。

> “换成常开 Postgres 后，API 延迟从秒级降到亚秒级，也让我们有了更简单的路径去承载 OLAP 与审计日志类负载。”
>
> — 隐身阶段初创公司

## 你们是怎么做迁移的，整体体验如何？ {#how-did-you-approach-the-migration-and-what-was-the-overall-experience}

这是我最关心的部分，因为迁移风险通常是团队留在一个已经不够用的平台上的原因。四家里有三家用了 [ClickPipes](https://clickhouse.com/docs/products/managed-postgres/migrations/clickpipes)——它内置于 ClickHouse Managed Postgres，负责 schema 迁移、用并行快照做优化的初始加载，以及变更数据捕获（CDC），在切换前保持两个数据库同步。第四家的多租户数据面散落在许多 Neon 项目里，所以在原生 Postgres 工具之上自建了迁移服务。

> “我们 750 GB 的数据库在 16 小时内迁完了。相比之下，把一个更小的 250 GB 数据库迁到 Neon 花了三天，还需要大量人工介入。”
>
> — Jerome van den Heuvel，Infinitas Learning 工程经理

**Shipsidekick** 照着指南做，用了一个周末完成切换。Sawyer 说：“迁移又快又直接。我们照着 Neon 迁移指南，用 ClickPipes 在四到五个小时里搬完了数据，然后周末无缝切到 ClickHouse Managed Postgres。”

**socialpruf.** 先试了手工方案，之后才转向 ClickPipes。Semyon 说：“原生逻辑复制失败之后，ClickHouse 团队帮我们用 ClickPipes 在几个小时内迁完了 0.5 TB。我们让两个数据库保持同步一周，用数据库分支做了测试，然后平稳完成了生产切换。”

**Infinitas Learning** 因为之前迁入过 Neon，有一个直接的对比点。Jerome 说：“用 ClickPipes 的迁移很直接。我们开好服务器、建好 schema，然后用 ClickPipes 传输数据。750 GB 的数据库在 16 小时内迁完了。相比之下，把一个更小的 250 GB 数据库迁到 Neon 花了三天，还需要大量人工介入。”

> “原生逻辑复制失败之后，ClickHouse 团队帮我们用 ClickPipes 在几个小时内迁完了 0.5 TB。”
>
> — Semyon Khlavich，socialpruf. 创始人

那家隐身阶段初创公司迁移的是散落在许多 Neon 项目里的多租户数据面：“这次迁移很复杂，因为我们的数据面同时支持共享、性能和独占三种租户模式。我们用 `pgcopydb`、逻辑复制、受控的写入暂停、对账和连接排空，构建了一个自动化迁移服务。这个工具也被用来把大量 Neon 项目迁进我们的生产 ClickHouse 实例，配以计划内的停机和切换窗口。这项投入现在支撑着跨实例、跨数据库、跨 schema、跨区域的迁移。切换以来，性能和可用性都非常好，负载监控与扩缩容的可预测性也强多了。”

共同的主线是：无论是通过 ClickPipes 还是自有工具，初始加载都在数小时内完成，复制在团队测试期间保持目标库最新，切换则按团队自己的节奏进行。

## 迁移路径 {#the-migration-path}

如果你也在考虑同样的迁移，这里是简要版本。完整的 [Neon 迁到 ClickHouse Managed Postgres 迁移指南](https://clickhouse.com/docs/products/managed-postgres/migrations/neon)有每一步的说明。

**1\. 准备 Neon。** 创建一个具有读与复制权限的专用用户，并在 Neon 控制台的 **Settings → Logical Replication** 中启用逻辑复制。每一张需要复制的表都必须有主键或 `REPLICA IDENTITY FULL`。如果你用了 IP 白名单，需要放行 ClickPipes 的静态 IP。[Neon 源端配置指南](https://clickhouse.com/docs/integrations/clickpipes/postgres/source/neon-postgres)逐步讲解了这些。

**2\. 用 ClickPipes 迁移。** 在 ClickHouse Cloud 控制台里进入你的 Managed Postgres 服务，依次打开 **Data sources → Start import**，指向 Neon，选择 **Initial load + CDC**。ClickPipes 会把 schema 迁移到空的目库，执行并行初始加载，然后保持目标库与 Neon 同步。你可以在控制台里观察每张表的进度和复制滞后。

**3\. 切换。** 当复制滞后接近零后：停止 Neon 上的写入，校验行数与 schema，重置序列，更新应用的连接串。让 Neon 在短时间内保持只读，以便需要时回滚，然后删除 ClickPipe 及其复制槽。

有几件事需要记住：

- **分支。** Neon 的写时复制分支是瞬时的。在 ClickHouse Managed Postgres 里，分支是通过[按时间点恢复](https://clickhouse.com/docs/products/managed-postgres/backup-and-restore)创建的独立部署，通常在几分钟到几十分钟内可用，具体取决于数据库大小。很多团队会保留一个小型、数据已脱敏的开发库，从它来建分支。参见[分支文档](https://clickhouse.com/docs/products/managed-postgres/branching)。
- **Neon Serverless Driver。** 如果你的应用使用 `@neondatabase/serverless`（在 Vercel 上很常见），要换成标准驱动，比如 [node-postgres](https://node-postgres.com/)。对于大量短连接，使用[内置的 PgBouncer](https://clickhouse.com/docs/products/managed-postgres/connection#pgbouncer)，它以事务级连接池模式运行。
- **连接数限制。** 默认可直连 500 个连接；PgBouncer 最多支持 5,000 个客户端连接，`max_connections` 可以在 **Settings → Edit parameters** 里调高。
- **迁移期间的 schema 变更。** CDC 会复制插入、更新、删除和 `ADD COLUMN`。其他 DDL（索引、触发器、枚举变更、约束、函数）必须在切换前手工应用到目标库。把从启动 ClickPipes 到切换之间的窗口尽量压短。[迁移 FAQ](https://clickhouse.com/docs/products/managed-postgres/migrations/faq)覆盖了常见错误。
- **大量数据库或租户。** 如果你像那家隐身阶段初创公司一样在整合许多 Neon 项目，可以用 `pgcopydb` 这类原生工具加逻辑复制按项目写脚本；[逻辑复制指南](https://clickhouse.com/docs/products/managed-postgres/migrations/logical-replication)覆盖了手工路径。

> 💡 **译注**：为什么迁移窗口要「尽量压短」，而不是慢慢来？因为 CDC 阶段只搬运数据变更，不搬运 DDL。窗口越长，业务侧越可能在生产库上执行一次 `CREATE INDEX`、改个枚举或者加个触发器——这些都不会自动同步到目标库，切换时就会出现「数据全对、schema 不一致」的隐性故障，而且往往要等应用报错才发现。压短窗口本质上是把「必须手工对齐的 DDL 种类」限制在可控范围内。

## 开始使用 {#get-started}

> “我们现在付得更少，而且还有进一步缩容的空间。”
>
> — Sawyer Bateman，Shipsidekick 创始人

Sawyer、Semyon 和 Jerome 都把这次迁移形容为快速且低风险，三人现在都跑在更快、更可预测、成本更低的 Postgres 上。那家隐身阶段初创公司的多租户架构更复杂，据其反馈，切换以来性能和可用性都很好，并且拿到了从 Postgres 直达 ClickHouse 的分析路径。

如果你在考虑从 Neon 迁走，[ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 只差几个小时的工作量。我们的[迁移指南](https://clickhouse.com/docs/products/managed-postgres/migrations/neon)会带你走完整个流程；如果需要帮忙，[联系我们](https://clickhouse.com/company/contact)，我们一起过一遍。

---

## 今天就上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟就能用上 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1989-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1989)

---

## 总结

- **替换的动机往往不是「Neon 坏了」，而是「规模上来后它的取舍不再匹配」。** 常开计算、逻辑复制、可预测性能这三点是四家团队共同的诉求，而 serverless 弹性在它们的使用形态下不再是优点。
- **成本结构里有一项容易被忽略：跨系统网络传输费。** socialpruf. 的例子很典型——搬 Postgres 到 ClickHouse 的数据传输费涨到了计算成本一半以上，而同平台部署直接把这笔费用归零。
- **迁移时间可以差一个数量级，取决于工具。** 750 GB 用 ClickPipes 16 小时 vs 250 GB 手工迁入 Neon 用了 3 天；四家里三家选 ClickPipes，只有多租户散落场景需要自建 `pgcopydb` + 逻辑复制服务。
- **切换前必须逐项核对五个非数据项**：分支语义（瞬时 vs PITR）、Serverless 驱动替换、连接数与 PgBouncer、序列重置、以及 CDC 不覆盖的 DDL 清单。这些都不影响「数据对不对」，但都会影响「切换后能不能跑」。
- **可复用的验证节奏**：初始加载 → 双向同步一段时间（有人一周）→ 用数据库分支做测试 → 停写 → 校验行数与 schema → 切连接串 → 源库保留只读作为回滚窗口。切换按团队自己的时间窗进行，而不是被工具倒逼。
