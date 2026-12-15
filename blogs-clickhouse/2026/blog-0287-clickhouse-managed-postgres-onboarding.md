# ClickHouse Managed Postgres 的全新上手体验 {#a-new-getting-started-experience-for-clickhouse-managed-postgres}

> 原文标题：A new getting started experience for ClickHouse Managed Postgres
> 原文链接：https://clickhouse.com/blog/clickhouse-managed-postgres-onboarding
> 发布日期：2026-08-28
> 原文作者：Cristina Albu and Yashpreet Bathla

---

## 核心要点

- 新的引导流程压缩成**四步**：开通 Postgres 服务 → 迁移或导入数据 → 跑第一条查询 → 用 ClickHouse 做分析；走完即体验完产品的核心价值。
- 迁移路径由 **ClickPipes** 承担：用户只提供连接串，快照、publication、复制槽与持续同步都由它托管。
- 第四步的 CDC ClickPipe 先全量拷贝 Postgres 数据，再持续复制每一次变更，**延迟低于 1 分钟**。
- `pg_clickhouse` 扩展让 Postgres 用熟悉的语法直接查 ClickHouse：在 100 万行数据集上实测**快 3–7 倍**（五项聚合 555 ms → 164 ms；带聚合的 JOIN 1,246 ms → 170 ms）。
- 设计上刻意只做四步，且每一步用**结果**而不是 UI 动作来命名——引导不是文档，它的目标是让用户理解价值后自行探索。

## 导读

托管 Postgres 的对手不是其它托管 Postgres，而是"用户根本不知道它还能连 ClickHouse"。这篇文章讲的是 ClickHouse 如何重做产品里的第一公里：原来的 Overview 页面是为已经在跑的数据库设计的，新用户打开只看到一片空白。改成四步状态化流程之后，用户在十分钟内就能用自己的数据跑通事务写入、托管 CDC 与分析读取。读完你可以了解这套引导的取舍逻辑——为什么重点押在"导入数据"这一步，为什么用 `pg_clickhouse` 把 ClickHouse 藏在 Postgres 语法后面，以及为什么只做四步就停手。

---

ClickHouse Managed Postgres 不只是一个托管版 Postgres。它是一套统一数据栈的一半：NVMe 支撑的 Postgres 负责事务负载，ClickHouse 负责实时分析，中间由全托管的复制保持两者同步。两个数据库，当作一个产品来运营。

我们希望用户亲自体验这种组合的价值。于是我们问自己：**从注册到用自己的数据体验完整的 Postgres + ClickHouse 栈，最短的路径是什么？**

这个问题暴露出现有体验里的一个缺口。

创建好 Postgres 服务之后，用户会落到 **Overview** 页面。这个页面是为已经在活跃运行的数据库设计的，展示的是运维指标与活动情况。但对一个刚上手的人来说，一切都是空的：没有活动、没有可探索的数据，也几乎没有提示下一步该做什么。

与此同时，在我们的文档里，对这段旅程该长什么样其实已有成熟答案。CLI [快速上手指南](https://clickhouse.com/docs/products/managed-postgres/quickstart)会带用户走完整条流程：开通 Postgres、载入一百万行、配置 CDC ClickPipe、在 ClickHouse 里查询复制过来的表，以及通过 `pg_clickhouse` 在 Postgres 里查询。它精确、可脚本化，也是我们推荐给高级用户的路径。

但文档里的快速上手是一条并行的轨道。你在一个标签页里读，在另一个标签页里操作，而产品本身完全不知道你走到哪一步了。我们希望把同一条端到端路径放到 ClickHouse Cloud *内部*——有状态、知道用户已经做了什么，并且能把用户指向下一步真正产生价值的操作。

## 人们是怎样体验到数据库的价值的？ {#how_do_people_experience_the_value_of_a_database}

在 ClickHouse 我们觉得数据库是世上最棒的东西，但也承认它有时确实有点无聊。从过去运营 ClickHouse Cloud 的经验里我们知道一件事：人们不是靠看仪表盘体验到数据库价值的，而是靠动手处理数据。

这就让"把数据弄进 Postgres"成了自然的起点。从这里出发，用户可以跑查询、亲身感受 Postgres，然后看到同一份数据能多么容易地流入 ClickHouse 做实时分析。这成了整套引导体验的基础。

![](https://clickhouse.com/uploads/managed_postgres_aug2026_image1_75a272c778.gif)

## 产品的价值，四步之内 {#the_value_of_the_product_in_four_steps}

四步让统一数据栈真正落地：

| 步骤 | 用户做什么 | 这一步证明了什么 |
| :---- | :---- | :---- |
| 1 | 开通一个 Postgres 服务 | NVMe Postgres，几分钟内就绪 |
| 2 | 迁移或导入数据 | 通过 ClickPipes 完成全托管的 Postgres → Postgres 迁移 |
| 3 | 跑起第一条查询 | 在 SQL Console 里，对你的真实数据感受原始吞吐 |
| 4 | 用 ClickHouse 做分析 | CDC 到 ClickHouse，并用 `pg_clickhouse` 作为统一查询层 |

走完这四步，你就用到了产品的核心价值。之后的一切都属于自由探索。

## 第 1 步 —— 开通 Postgres 服务 {#step_1_spin_up_a_postgres_service}

我们刻意让开通成为最无趣的一步，它只用来确认你的服务已经成功创建。你选一个云服务商和区域、一个规格、一个 Postgres 版本，几分钟后服务就跑起来了。存储用的是 NVMe，性能的故事从这里开始。

几分钟之后，你有了一个正在运行的数据库，没有任何还要配置的东西。

![](https://clickhouse.com/uploads/managed_postgres_aug2026_image2_28aa68a27f.png)

## 第 2 步 —— 迁移或导入数据 {#step_2_migrate_or_ingest_data}

如果只能要求每个用户完成一步，那就是这一步。数据库只有在装了数据之后才变得有意思。

大多数人应该从[迁移现有的 Postgres](https://clickhouse.com/blog/clickpipes-postgres-to-postgres) 开始。没有什么比自己的表、自己的查询、自己的访问模式更有说服力。

因为这个工作流是我们认为价值最高的，我们把 **"Migrate data from your Postgres database"** 做成了引导体验里的一等公民。

[ClickPipes](https://clickhouse.com/blog/clickpipes-postgres-to-postgres) 以全托管的 Postgres-to-Postgres 工作流处理这次迁移：用户提供连接串，快照、publication、复制槽以及持续同步都由 ClickPipes 负责。

但并非每个人都准备好在第一天就接入一个现有数据库。有些用户想先探索产品，另一些只是想要一条快速试验的途径。所以我们提供了把数据弄进系统的其他方式：

* **用你熟悉的语言客户端连接** —— Postgres 就是 Postgres，用你手上已有的驱动。
* **载入样例数据集** —— 几秒之内就能开始查询。
* **从零建表** —— 用建表器，快速动手起步。

![](https://clickhouse.com/uploads/managed_postgres_aug2026_image3_504c3099c0.png)

*如果你还不想连数据库，这里有几个现成的样例数据集。*
![](https://clickhouse.com/uploads/managed_postgres_aug2026_image4_53bf7802ef.png)

## 第 3 步 —— 跑起第一条查询 {#step_3_run_your_first_query}

数据进来之后，我们直接把你带到 SQL Console，而不是让你自己去找它。在那里你可以查看自己的表，跑出第一条查询。

这是第一个真正的"啊哈"时刻。从这里开始，用户不再配置，而是开始体验产品。

如果你不想从一个空白编辑器开始，我们的 AI Assistant 可以根据你想达成的目标帮生成 SQL。当你刚迁移完数据、还不熟悉它的 schema 时，这尤其有用。

![](https://clickhouse.com/uploads/managed_postgres_aug2026_image5_80f5b33c97.png)

## 第 4 步 —— 用 ClickHouse 做分析 {#step_4_run_analytics_with_clickhouse}

这一步是其他任何托管 Postgres 都给不出的，整套统一栈在这里合拢。

![](https://clickhouse.com/uploads/managed_postgres_aug2026_image6_c0566d250c.png)

只需几次点击，你就能配置一个 **Postgres CDC ClickPipe**：它先把现有的 Postgres 数据拷贝到 ClickHouse，再持续复制每一次变更。几分钟内数据就在流入 ClickHouse，两者之间的延迟不到一分钟。于是你有了一个系统跑操作型负载、一个系统跑分析，它们保持同步，而你不需要自己搭建和维护一条管道。

{{< figure src="/images/posts/clickhouse/blog-0287-clickhouse-managed-postgres-onboarding/01-flow.svg" caption="新引导的四步路径：NVMe Postgres 承载事务写入，ClickPipes 负责迁移与 CDC，ClickHouse 承接分析，pg_clickhouse 再把两者收成一个查询层。" >}}

![](https://clickhouse.com/uploads/managed_postgres_aug2026_image7_1e1bcce0ab.png)

对更愿意完全留在 Postgres 生态里的团队，我们还把 [pg_clickhouse 扩展](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/introduction)摆到台面上。它让用户用熟悉的 PostgreSQL 语法查询 ClickHouse，从而在两个引擎之上拥有统一的查询层。

![](https://clickhouse.com/uploads/managed_postgres_aug2026_image8_0d228d14fe.png)

把 ClickHouse 的表作为 foreign table 导入之后，Postgres 就成了跨两个引擎的单一查询层——同一个连接、同一套 SQL，分析型查询在 ClickHouse 里执行。即使在 100 万行的数据集上，也[**快 3–7 倍**](https://clickhouse.com/docs/products/managed-postgres/quickstart#query-clickhouse-from-postgres)：五个聚合从 555 ms 降到 164 ms，一个带聚合的 JOIN 从 1,246 ms 降到 170 ms。规模越大，差距越明显。

到第 4 步结束时，你已经走完了整套统一栈——事务写入、托管 CDC、分析读取——而这些都不需要你自己拼装。

## 为势头而设计 {#designing_for_momentum}

我们有意把这个新引导流程做得短、可见、面向结果。每完成一步都在强化进度感，而剩下的步骤则让终点显得触手可及。

我们也选择用结果而非 UI 动作来描述每一步。我们不会告诉用户"打开 SQL Console"或"配置 CDC"，而是聚焦于我们希望他们达成的事：

* 开通一个 Postgres 服务
* 迁移或导入数据
* 跑起第一条查询
* 用 ClickHouse 做分析

我们特意停在四步。多加几步很有诱惑力，但引导不是文档。引导的职责不是教遍每一个功能，而是把用户带到足够深的位置，让他们理解价值并自己继续探索。

我们构建 ClickHouse Managed Postgres，是为了交付快速可靠的 Postgres 体验，并让 ClickHouse 的分析能力只隔几步之遥。新的引导体验就是为了帮你更快走到那里。试一下，然后告诉我们你的想法——我们很想听到你的反馈和点子。

---

## 今天就上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1688-get-started-today-sign-up&utm_blogctaid=1688)

---

## 总结

- **引导的敌人不是复杂，而是空白**。原来的 Overview 页在数据库为空时没有任何可看的东西；新方案把"让数据进来"提到第一步之后的最高优先级，因为空库无法展示任何价值。
- **文档与产品内引导是两套东西**。文档精确、可脚本化，适合 power user；产品内引导有状态、知道用户走到哪，适合第一次接触的人。两者不能互相替代，这也是文章开头那个设问的用意。
- **`pg_clickhouse` 是降低心理门槛的关键设计**。让分析查询藏在 Postgres 语法后面，团队不必先学 ClickHouse SQL，也不必改造应用连接层，就能吃到列存的性能。
- **3–7 倍这个数字有边界**：它是在 100 万行、五项聚合与一个带聚合的 JOIN 上测出来的。数据量越大、聚合越重，列存优势越明显；如果只是点查，差距会小得多。
- **"四步就停"是刻意的克制**。引导的终点不是"教会所有功能"，而是"让用户理解价值并自行探索"，多加步骤只会稀释完成率。

> 💡 **译注**：为什么这一步要押在"迁移数据"上，而不是先讲功能？因为托管 Postgres 的转化瓶颈不在功能列表，而在**用户手里没有属于自己的数据**。空库跑 `SELECT 1` 只能证明服务活着，无法证明它对你的工作负载有用。所以 ClickPipes 把 Postgres → Postgres 迁移做成一等公民：用户只要给一个连接串，快照、publication、复制槽、持续同步全部托管。这一步一旦完成，后续的查询与分析都建立在"你自己的表"上，说服力完全不同。
