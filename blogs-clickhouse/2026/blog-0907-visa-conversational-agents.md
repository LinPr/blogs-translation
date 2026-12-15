# Visa 如何用 ClickHouse Cloud 与 LibreChat 把「数天报表」变成对话式分析 Agent

> 原文标题：How Visa went from multi-day reporting to conversational analytics agents with ClickHouse Cloud and LibreChat
> 原文链接：https://clickhouse.com/blog/visa-conversational-agents
> 发布日期：2026-10-07
> 原文作者：ClickHouse

---

## 核心要点

- Visa 用 [ClickHouse Cloud](https://clickhouse.com/cloud) 在 Authorize.net 支付数据上构建对话式 BI agent，团队可以用自然语言提问，而不必写 SQL。
- 方案把 [LibreChat](https://www.librechat.ai/) 与 ClickHouse 通过 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 接起来，把原本 **2–3 天**的报表变成**亚秒级**答案，底层是约 **40 PB**、单查询扫描数百万行的数据。
- 物化视图带来约 **50–70 倍**的分析加速：某营收分析从扫描 50 万行（2–3 秒）变成读 624 行的视图（100 毫秒）。
- 每个用户每周回收 **8–10 小时**，团队合计每月节省数千小时。
- 数据始终经由 PGP 加密文件 → Amazon S3 → VPC PrivateLink 的私有通路进入 ClickHouse Cloud，合规与治理控制没有被牺牲。
- 起点其实是 2025 年把应用日志从 Splunk 迁到 ClickHouse 的那次可观测性改造。

## 导读

这是一篇金融科技方向的客户案例，主角是 Visa 的 Authorize.net 支付业务。它的看点不在「用了 LLM 做 BI」这个流行叙事，而在于一条完整的、能过企业合规的落地链路：数据如何用 PGP 加密文件经 S3 和 PrivateLink 私有地进入 ClickHouse Cloud、物化视图如何把 50 万行的扫描压到 624 行、以及 LibreChat + ClickHouse MCP 如何把 join 和反规范化的复杂度挡在用户视野之外。文中的三组加速数字（约 50 倍、70 倍、30 倍）来自同一套机制，读完你能判断自己的报表场景是否适合用物化视图来接管。

---

「在 Visa，我们共享对超大规模数据分析的热爱，」Rafeeq Abdul 说，他是公司 Authorize.net 支付解决方案的高级工程总监。「过去一年多，我们和 ClickHouse 建立了非常牢固的合作关系，去实现一个愿景、交付一个强大的分析平台，支撑业务洞察、驱动业务成果。」

这段合作始于 2025 年，当时 Visa 的可观测性团队成功把一个大型的[应用日志场景](https://clickhouse.com/resources/engineering/log-monitoring)从 Splunk 迁到了 ClickHouse。那次早期胜利跑的是本地部署的开源 ClickHouse，证明了这套数据库能在 Visa 的标准下处理 PB 级负载。他们 ClickHouse 之旅的下一步，是从日志走向业务数据本身。

Rafeeq 来到我们在旧金山举办的 [2026 Open House 用户大会](https://clickhouse.com/openhouse/)，分享了 Visa 如何用 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 加 LibreChat，构建一个对话式 AI 智能层——在 Visa 生态内既守住关键控制与治理原则，又能大规模交付亚秒级洞察。

[在 YouTube 上观看](https://youtube.com/watch?v=EDBvYTsvXXg)

## 从数据中提炼信号

Authorize.net 是 Visa 旗下的一项解决方案，让中小企业能在线上接受信用卡和电子支付。这个平台分析的年度营收约 **2.5 亿美元**，涉及 **200 万**次授权事件和 **50 万**笔原始交易，数据体量约 **40 PB**，而且每天都在增长。

「这些数字说明了体量，」Rafeeq 说，「但它们藏着一个故事。」

按 Rafeeq 的讲述，这个故事是这些数字让什么成为可能。「数据是燃料，」他说。价值不来自任何单张表，而来自跨表浮现出来的信号。商户、网关、用量、API、分群、推荐、流失、营收……每一个都是对同一批支付活动的不同视角，而它们全都散落在多数据库拓扑下的数百张源表里，单条查询要扫描数百万行。

Rafeeq 补充说，每个信号又对应不同的受众。产品经理需要客户、用量和流失信号，以理解产品的采纳情况；Visa 的高管想要简洁的营收与趋势摘要；而产品本身也依赖同一批数据来驱动功能、为客户浮现洞察。

## Visa 为什么选 ClickHouse Cloud

按 Rafeeq 的解释，Visa 长期以来的挑战与其说是拿不到数据，不如说是拿到得不够快、来不及做任何事。遗留流水线低效地处理大体量数据，所以日、周、月报表可能要两到三天才能产出。而想拿到一个答案，通常还得把问题转给专门的数据分析师，周转又要好几天。等报表落地，能行动的时间窗口早就关了。

「这就是为什么我们挑战自己去建一个实时平台，通过把数据分析栈彻底现代化、全面云原生，来提炼业务价值、驱动业务成果，」Rafeeq 说。

他们选择 [ClickHouse Cloud](https://clickhouse.com/cloud) 有若干理由。其一是，Rafeeq 说，它「彻底卸载」了管理规模的负担，让团队能以小得多的摩擦把基础设施开起来，并把注意力留在结果上。[存储与计算分离](https://clickhouse.com/docs/guides/separation-storage-compute)也给了他们对成本的细粒度控制，可以按实际需求来确定单位成本。

在性能和功能上，ClickHouse 在数百列的扁平表扫描上表现优异，在包括 Power BI 在内的 BI 集成上被证明企业可用，并提供了最先进的加密与 CMEK 支持。Rafeeq 还特别提到 ClickHouse 出色的[压缩与存储效率](https://clickhouse.com/docs/data-compression/compression-in-clickhouse)，以及它[活跃而成熟的社区](https://clickhouse.com/community)——这些加起来给了平台一个「非常扎实的基础」。

## 用 LibreChat 与 ClickHouse MCP 构建对话式分析 Agent

以 ClickHouse Cloud 为骨架，团队做了一个让所有人都能用的界面。方案把 LibreChat——一个[被 ClickHouse 收购](https://clickhouse.com/blog/clickhouse-acquires-librechat)的开源对话式 AI 界面——和 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 配在一起，后者让 AI agent 能探索 ClickHouse Cloud 里的数据并对其执行查询。

用 Rafeeq 的话说，效果是「把知识均匀地分发给所有用户」。Visa 的内部团队不必是资深的 SQL 工程师；他们可以用自然语言提问（比如「按商户分群展示营收风险」），而 join 和反规范化的所有复杂度都留在幕后。

结果不言自明：对数百万行数据的查询达到亚秒级。正如 Rafeeq 所说，「把原始数据变成有用洞察的多日流程，被压缩到了毫秒级。」

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/visa_librechat_B_fullres_crf32_c8c5d3438e.mp4" type="video/mp4" />
</video>

ClickHouse 的[物化视图](https://clickhouse.com/docs/materialized-views)会预计算并在新数据到达时增量更新结果，这是那份性能的一大来源。与其他数据库里的类似做法不同，ClickHouse 的物化视图是在插入发生时处理的，而不是按固定的时间间隔。举一个例子：一个扫描 50 万行的营收分析原本要 2–3 秒，现在只需读取一张 624 行的物化视图，100 毫秒完成，快了约 50 倍。按卡组织维度的授权分析从读取 200 万行、耗时 3–5 秒，降到读一张 29,000 行的视图、100 毫秒完成，快了约 70 倍。而一个需要多表 join 的商户风险分析原本要 5–8 秒，现在从一张预 join 的视图读取，200 毫秒完成，快了约 30 倍。

> 💡 **译注**：这三个数字（50×/70×/30×）看起来夸张，但机制很朴素：加速比 ≈ 原始扫描行数 ÷ 视图行数。50 万 → 624 是 800 倍的行数削减，实际只快了 50 倍，说明剩下的时间花在了固定的查询开销上；200 万 → 2.9 万是 69 倍削减，正好对应 70 倍加速。真正省掉的不是「算得快」，而是「读得少」——列式存储下扫描成本几乎与读取的字节数线性相关，所以把聚合结果预先物化成一张小表，等价于把每次查询的数据量砍掉一到两个数量级。第三例（多表 join → 预 join 视图）省掉的则是 join 的构建成本，这也是「反规范化」在 ClickHouse 里最实际的收益。

> 「每一个信号都关乎某个正在做关键业务决策的人，而那些决策等不起几天才拿到答案。ClickHouse Cloud 与 LibreChat 把实时洞察送到对的人手里，帮我们识别高风险商户，浮出数百万美元的潜在营收风险。」
>
> —— Rafeeq Abdul，Visa 高级工程总监

## 数据新鲜，且安全可控

Rafeeq 很快强调，这些结果没有一项是以牺牲安全为代价换来的。「Visa 数据合规与治理的关键原则是严格的，并且得到了遵守，」他说。

ClickHouse 提供了部署上的灵活性，能在安全与合规要求上贴合 Visa 的现状。在新流水线里，数据从本地的 SQL 数据库出发，那些库保持原位。文件在传输过程中做 PGP 加密，交给 Amazon S3 作为受保护的原始数据存储。从那里，一条 VPC PrivateLink 连接把数据送入一条自定义 ETL 流水线，最终进入 ClickHouse Cloud——也就是说，数据面是通过私有连接访问的，而不是公网。

{{< figure src="/images/posts/clickhouse/blog-0907-visa-conversational-agents/01-flow.svg" caption="Visa 的接入链路：本地 SQL 库导出 PGP 加密文件落到 S3，再经 VPC PrivateLink 由自定义 ETL 送入 ClickHouse Cloud，数据面全程不过公网。" >}}

![Visa User Story Diagram (1).jpg](https://clickhouse.com/uploads/Visa_User_Story_Diagram_1_25b4bd037b.jpg)

Rafeeq 解释说，这套架构同时交付了新鲜度与控制力。变更数据捕获和物化视图让数据保持最新、并按团队消费数据的方式整形，而联邦访问控制则管住谁能看到什么。结果是更少的交接、更简单的管理，在严格、企业级的控制下交付实时洞察。

## 业务影响：营收与时间双省

延迟和性能上的成绩固然亮眼，但对 Visa 来说，真正的回报是这些东西为业务带来了什么。通过实时标记高风险商户，他们浮出了数百万美元的营收风险，而且快到足以采取行动。在旧系统里，这类信号往往要晚几天才出现。

从生产力角度看，过去要占用分析师每周数小时的工作，实际上已经归零。手工做看板、跨数百张表查数据、为受理与入驻准备报表，现在全部自助，用平实的英语按需生成，几秒钟出结果，而不是 2–3 天。「现在在自然语言的场景里，一切都在他们指尖，」Rafeeq 说。总体算下来，他估计这个平台帮 Visa 每个用户每周回收 8 到 10 小时，各团队合计每月节省数千小时。

有了 [ClickHouse Cloud](https://clickhouse.com/cloud)、[LibreChat](https://www.librechat.ai/) 和 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse)，一件起初只是把日志从 Splunk 迁走的事，变成了 Visa 业务团队直接审问支付数据的方式——不必再等 SQL 专家。展望未来，Rafeeq 说团队计划「继续扩展合作、在平台上继续构建」，让 Visa 里任何人都能用自然语言、实时地回答更多问题。

---

## 即刻开始

想看看 ClickHouse 在你的数据上跑得怎么样？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2545-get-started-today-sign-up&utm_blogctaid=2545)

---

## 总结

- **对话式分析的真正瓶颈不是 LLM，而是底层查询延迟**：如果一条 SQL 要 5 秒，agent 再聪明也只能给出 5 秒的答案；物化视图把查询压到 100 毫秒，才让「自然语言 → 亚秒结果」这条链路成立。
- **物化视图的加速来自「读得少」而非「算得快」**：50 万行 → 624 行、200 万行 → 2.9 万行、多表 join → 预 join 视图，三组数字对应的都是扫描量或 join 成本的量级削减。
- **MCP 是「把复杂度藏起来」的那一层**：用户只需问「按商户分群展示营收风险」，join 和反规范化由 agent 通过 MCP 生成的 SQL 承担，这正是能力从少数专家扩散到全体业务人员的关键。
- **企业级落地靠的是数据通路而非模型**：PGP 加密文件 → S3 → VPC PrivateLink → 自定义 ETL，数据面不过公网；再叠加 CDC、物化视图和联邦访问控制，才能同时满足新鲜度与治理要求。
- **收益要按人时算**：每人每周 8–10 小时、团队每月数千小时，比「快了多少倍」更能说服业务方。
- **迁移可以从边缘场景切入**：Visa 的第一步是把应用日志从 Splunk 迁走，用开源版本地部署验证 PB 级能力，再逐步推进到核心业务数据。

一句话概括：Visa 的路径是先证明数据库能扛 PB 级日志，再用物化视图把支付数据压成「小到能秒答」的形状，最后用 LibreChat + MCP 把问数能力发给每个人。
