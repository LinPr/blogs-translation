# ClickPipes 的 Postgres CDC 连接器正式 GA

> 原文标题：Postgres CDC connector for ClickPipes is now Generally Available
> 原文链接：https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-ga
> 发布日期：2025-05-27
> 原文作者：Sai Srirampur

---

## 核心要点

- ClickPipes 的 Postgres CDC 连接器正式 GA：几次点击即可把 Postgres 复制到 ClickHouse Cloud，由 2024 年并入的 PeerDB 全面集成提供。
- Beta 期六个月里已承载**数百个关键负载**，每月搬运 **100TB+** 数据；参考客户包括 Ashby、Seemplicity、AutoNation。
- 核心能力：并行快照让初始加载与 resync **快 10 倍**（TB 级从数天缩到数小时）；复制槽持续消费不重连，端到端延迟可低到 **10 秒**。
- 支持 schema 变更自动复制（`ADD COLUMN` / `DROP COLUMN` 零人工干预）、表与列级排除、AWS PrivateLink 与 SSH 隧道、分区表、TOAST 列、数组与 JSON 等类型。
- Open API（Beta）支持以程序化方式创建与管理 pipe，Terraform 支持随后跟上。
- 定价自 **2025 年 9 月 1 日**起开始计费（新老客户一视同仁），官方称比外部 ETL 工具及同类数据库功能**成本效益高 5 倍以上**，并给出 3 个月优化窗口。

## 导读

这篇是 GA 公告，但含金量在几组可核对的数字与客户引语上：10 倍初始加载、10 秒复制延迟、每月 100TB+、5 倍成本优势。它把 Postgres + ClickHouse 这套组合从「GitLab 与 Cloudflare 们自己搭的架构」讲成了 ClickHouse 官方的默认数据栈主张，并给出了从 Beta 到 GA 的实证——数百个生产负载、三位具名客户、一张用量增长曲线。如果你正评估要不要把自建 Debezium 换掉，或者关心计费从哪天开始，这篇的定价段落值得逐字读。

---

今天我们非常高兴地宣布，ClickPipes 的 [Postgres CDC 连接器](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)正式 GA。有了它，客户只需几次点击就能把 Postgres 数据库复制到 ClickHouse Cloud。

这个发布是个重要里程碑。[PeerDB](https://www.peerdb.io/)——我们去年[携手](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database)的那家领先 Postgres CDC 公司——现在已经作为 ClickPipes 里的 Postgres CDC 连接器，全面集成进 ClickHouse Cloud。这个连接器已准备好支撑企业级 Postgres 场景。

> [今天就来注册 ClickHouse Cloud](https://console.clickhouse.cloud/signup)，试用 [ClickPipes 的 Postgres CDC 连接器](https://clickhouse.com/docs/integrations/clickpipes/postgres)！

（原文此处嵌入一段 YouTube 视频：<https://www.youtube.com/embed/pwOEYtNtk9k>）

## Postgres + ClickHouse =「默认数据栈」

过去几年，我们在各类企业身上看到一种稳定的模式，包括 [GitLab](https://about.gitlab.com/blog/2022/04/29/two-sizes-fit-most-postgresql-and-clickhouse/)、[CloudFlare](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse) 和 [Instacart](https://tech.instacart.com/real-time-fraud-detection-with-yoda-and-clickhouse-bd08e9dbe3f4)：用 Postgres 和 ClickHouse 一起解决他们大部分的数据挑战。

* **Postgres** 作为记录系统（system of record），支撑事务型 Web 应用。
* **ClickHouse** 支撑实时分析与报表负载，作为分析系统（system of analysis）。

这个模式在 AI 时代正在加速，[LangChain](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)、[LangFuse](https://langfuse.com/blog/2024-12-langfuse-v3-infrastructure-evolution) 和 [Vapi](https://neon.tech/blog/vapi-voice-agents-neon) 等公司也在采用同样的架构。我们相信 Postgres + ClickHouse 正在成为现代企业的默认数据栈。我们致力于让这个集成变得「魔法般」顺滑。Postgres CDC 连接器是**第一个重要步骤**——把你的 Postgres 数据毫不费力地带进 ClickHouse，从而实现无缝的实时分析。

下图展示了用 Postgres CDC 组合 Postgres 与 ClickHouse 的参考架构：Postgres 处理低延迟事务，ClickHouse 驱动极快的分析。

![Postgres 与 ClickHouse 的参考架构](https://clickhouse.com/uploads/Postgres_Click_House_reference_architecture_61fe52239a.png)

## 一些指标与参考客户

过去六个月，这个连接器经历了漫长的 Beta 阶段，并依据用户反馈快速演进。它现在支撑着**数百个关键业务负载**，每月把 **100TB+** 的数据搬进 ClickHouse。

几位参考客户包括：[**Ashby**](https://www.ashbyhq.com/)——美国一家头部招聘公司，[**Seemplicity**](https://seemplicity.io/)——增长最快的网络安全创业公司之一，以及 [**AutoNation**](https://www.autonation.com/)——美国知名的汽车零售商。以下是来自参考客户的几句评价。

>「ClickHouse 驱动 Ashby 面向客户的分析，提供极快的、完全动态的洞察，而 Postgres 负责核心事务。借助 ClickPipes 上的 Postgres CDC，我们无缝复制了 TB 级数据——在不打扰运营的前提下加速了实时分析。过去要花几分钟的报表，现在一秒内完成。我们企业客户的完整招聘看板，在他们做出影响组织的决策时正被实时筛选和分享，那就是他们的真相来源。用 ClickHouse 补足 Postgres，让我们能给他们完全可靠的体验，并在规模增长时处理更大的数据。」—— [Elenie Godzaridis](https://www.linkedin.com/in/elenie-godzaridis/)，工程总监，[Ashby](https://www.ashbyhq.com/)

>「我们最初试过用 Debezium 自建 Postgres CDC，但实在太复杂了。我知道一个由工程师打造、毕生目标就是把 bit 从 Postgres 变成 ClickHouse 的托管产品，会做得比我们自己弄的更好。」—— [Tal Shargal](https://www.linkedin.com/in/tal-shargal-29388671/)，首席架构师，[Seemplicity](https://seemplicity.io/)，[*阅读完整客户故事*](https://clickhouse.com/blog/seemplicity-scaled-real-time-security-analytics-with-postgres-cdc-and-clickhouse)

（原文此处嵌入一段 YouTube 视频：<https://www.youtube.com/embed/dSwT5sP1Ryw>）

![Chart.png](https://cms.clickhouse-dev.com:1337/uploads/Chart_7c2a541127.png)

**这张图展示了过去一年我们看到的 Postgres CDC 到 ClickHouse 用量的增长，**[**出处**](https://www.linkedin.com/feed/update/urn:li:activity:7310749593296588800/)**。**

## 产品亮点

（原文此处嵌入一段 YouTube 视频：<https://www.youtube.com/embed/s1hREjN02S0>）

Postgres CDC 连接器是专为 Postgres 与 ClickHouse 打造的，带来了一大套特性。以下是几个值得注意的：

1. **初始加载与 resync 快 10 倍** —— 通过[并行快照](https://blog.peerdb.io/parallelized-initial-load-for-cdc-based-streaming-from-postgres)实现，单张大表可以并行加载。TB 级数据现在几小时就能搬完，而不是几天。

2. **复制延迟低至 10 秒** —— 复制槽[持续被消费、不重连](https://clickhouse.com/blog/enhancing-postgres-to-clickhouse-replication-using-peerdb#efficiently-flush-the-replication-slot)，再加上 ClickHouse 的 [ReplacingMergeTree](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2) 保证端到端延迟最小。

3. **自动复制 schema 变更** —— [支持](https://clickhouse.com/docs/integrations/clickpipes/postgres/schema-changes) `ADD COLUMN` 和 `DROP COLUMN` 这类操作，零人工干预。

4. **表与列排除** —— 允许细粒度控制，以获得更好的安全性（例如处理 PII）并优化网络吞吐。

5. **安全连接** —— 支持 [**AWS PrivateLink**](https://clickhouse.com/docs/integrations/clickpipes/aws-privatelink) 和 [**SSH 隧道**](https://clickhouse.com/docs/integrations/clickpipes/postgres#optional-setting-up-ssh-tunneling)，与源 Postgres 数据库建立私密、安全的连接。

6. **支持 Postgres 原生特性** —— 包括[分区表](https://blog.peerdb.io/real-time-change-data-capture-for-postgres-partitioned-tables)、TOAST 列，以及数组和 JSON 等[高级数据类型](https://clickhouse.com/docs/integrations/clickpipes/postgres/faq#how-are-postgres-data-types-mapped-to-clickhouse)的复制。

7. **Open API（Beta）** —— 支持以[程序化](https://clickhouse.com/docs/integrations/clickpipes/postgres/faq#can-clickpipe-creation-be-automated-or-done-via-api-or-cli)方式创建与管理 pipe。适合部署隔离的 ClickHouse Cloud + ClickPipes 环境的 ISV 应用。[**Terraform**](https://registry.terraform.io/providers/ClickHouse/clickhouse/3.2.0-alpha1/docs/resources/clickpipe)**支持即将到来**，便于用基础设施即代码做自动化。

> 💡 **译注**：这里两个机制解决的是两件不同的事。「复制槽持续消费不重连」针对的是**延迟尖峰**：每次重连都要重新确认槽位、重跑一段追赶，这个过程往往是几十秒级的，所以官方强调「不重连」而不是「快」。`ReplacingMergeTree` 针对的是**可见性**：CDC 会把同一行的多次变更按批次写成多条记录，只有用该引擎按主键归并后，查询才看到「最新状态」。也就是说，前者压缩的是管道时间，后者压缩的是「数据看起来是几秒前」的时间。配置时如果选错引擎（比如用普通 `MergeTree`），延迟数字不会变，但你会读到重复行——这是对接 CDC 之后最常见的第一个坑。

## 定价

作为 GA 发布的一部分——也如 Beta 期间[提过](https://clickhouse.com/blog/postgres-cdc-connector-clickpipes-public-beta#pricing)的——我们为 Postgres CDC 连接器引入了定价。我们的目标是保持极强的竞争力，同时忠于核心愿景：让客户把 Postgres 数据库接到 ClickHouse 这件事变得无缝且负担得起。这个连接器比外部 ETL 工具以及其他数据库平台里的类似功能**成本效益高 5 倍以上**。

请注意，从 **2025 年 9 月 1 日**起，所有使用 Postgres CDC ClickPipes 的客户（无论新老），定价将在月度账单中开始计量。客户将有 3 个月窗口在需要时优化成本，不过我们预计大多数人不需要做任何改动。关于定价结构、示例与常见问题的详细信息，点[这里](https://clickhouse.com/docs/cloud/manage/billing/overview#clickpipes-for-postgres-cdc)。

## 如何试用 Postgres CDC 到 ClickHouse

你可以通过下面的链接把你的 Postgres 数据库接到 ClickHouse Cloud，获得极快的分析能力。

* [从 Postgres 摄取数据到 ClickHouse（使用 CDC）](https://clickhouse.com/docs/en/integrations/clickpipes/postgres)

* [ClickPipes for Postgres 常见问题](https://clickhouse.com/docs/en/integrations/clickpipes/postgres/faq)

* [免费试用 ClickHouse Cloud](https://clickhouse.com/docs/en/cloud/get-started/cloud-quick-start)

## 总结

- **GA 的真正含义是「可以按 SLA 规划」而不是「功能齐了」。** 从私有预览到 GA 用了半年，数百个生产负载、每月 100TB+ 是这段 Beta 期的主要产出，也是这个连接器区别于「demo 能跑」的证据。
- **10 倍加速来自并行快照，不是增量同步。** 受益的是初始加载和全量 resync 这类「一次性搬大量数据」的场景；稳态复制靠的是复制槽不重连 + `ReplacingMergeTree`，那是另一个优化方向（端到端 10 秒）。
- **自建 Debezium 的复杂度是这类托管产品的核心卖点。** 客户引语直接说了「太复杂」——CDC 的难点不在读 WAL，而在 schema 演进、分区表、TOAST、类型映射、槽位管理与监控告警这些长尾。评估自建成本时要把这些算进去。
- **计费从 2025-09-01 起对所有人生效，包括存量客户。** 有 3 个月优化窗口但官方预期多数人不用改；如果成本敏感，这一条应该成为当月预算复核的触发点，而不是等到账单变高才发现。
- **Open API 还只是 Beta，Terraform 尚未正式支持。** 想用 IaC 管理 pipe 的团队要接受一段时间里得靠 API 加自研脚本过渡。
