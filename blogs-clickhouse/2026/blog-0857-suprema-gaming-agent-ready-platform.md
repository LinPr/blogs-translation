# Suprema Gaming 如何用 ClickHouse Cloud 把数据平台变成「为 agent 而生」

> 原文标题：How Suprema Gaming made its data platform agent-ready with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/suprema-gaming-agent-ready-platform
> 发布日期：2026-08-25
> 原文作者：ClickHouse

---

## 核心要点

- 巴西游戏公司 Suprema Gaming 把分析平台从 **Snowflake** 迁到 **ClickHouse Cloud**（AWS），为全公司「以 agent 为先」的转型打底。
- 迁移后数仓成本下降约 **62%**，查询延迟从**分钟级**降到**毫秒级**，数据新鲜度从 **4 小时**提升到实时（p95 端到端延迟约 **1 分钟**）。
- 切换前每个指标都要跟参照源**对到分**（to the cent），逐月审计直到完全一致；对不上的少数情况都追到了具体原因。
- 目前 Suprema 已在生产环境早期部署 **ClickHouse Agents**，前端对话产品 Senna 背后是 **10 个专职 agent**、**6 个受版本控制管理的 skill**。
- 架构上没有任何外部 cron、独立调度器或 Airflow：dbt + GitHub Actions 一次部署完整层级结构，之后交给引擎自己跑。
- 摄取走两条实时路径：原生支持的源用 **ClickPipes** 做 CDC 直灌，其余用 **Debezium + Kafka**；不再经过 S3 批量加载。

## 导读

这是一篇客户案例，主角是拉美最大的游戏公司之一 Suprema Gaming：它有 50 万以上玩家、业务横跨 70 多个国家，原来的 Snowflake 数仓让最「新鲜」的数据也已经过去四小时。文章讲的是他们为什么换、怎么换、换完之后拿到了什么——数字上很直白（成本降 62%、延迟降到毫秒、新鲜度变成实时），但真正有价值的是「顺序」：Suprema 先把指标对到分、把治理和 PII 脱敏放进架构，然后才让 AI agent 直接坐在数仓上回答业务问题。读完能拿到的是一套可复用的迁移与验收清单，以及「agent 时代数据平台该先补哪块地基」的判断依据。

---

[Suprema Gaming](https://supremagaming.com.br/en) 是拉丁美洲最大的游戏公司之一。它由三位扑克爱好者于 2019 年创立，总部在巴西索罗卡巴（Sorocaba），从全球最大的 B2B 扑克联赛 [Suprema Poker](https://supremapoker.com.br/en) 起家，如今已发展成一个多品牌组合，其授权技术覆盖 70 多个国家的 50 万以上玩家。

2025 年时，他们能看到的最新数据已经是四小时前的了。对一家随时有数千名玩家在线的公司来说，这个滞后意味着团队没法在事情发生的当下做排查、定位故障，或者理解用户行为。

「我们的任务是给整个流程带来现代化，」数据平台架构师 Edilson Junior 说。这项任务交给了他本人和数据工程师 Aluizio Cidral Junior。对 Suprema 来说，这意味着要把集团碎片化的数据图景整合到一个实时分析平台上，同时保证安全与治理。

这项任命背后是更大的愿景：联合创始人兼 CEO Fernando Almeida 希望 Suprema 成为一家「agentic-first」的公司——人们用 AI agent 而不是静态看板来提问、并基于答案采取行动。

「让这一切跑起来所缺的那块，」Edilson 说，「就是 ClickHouse。」

## 为什么必须走出 Snowflake

Suprema 的旧技术栈跑在 Snowflake 上。数据从源系统流进 S3，经过 SQS 和 Snowpipe，进入一个 Edilson 形容为「扎实、成熟」的数据库。「虽然它很平衡、也一直能用，」他说，「但我们意识到有些东西缺了。」

第一是查询速度。在 Snowflake 上，查询经常要花几分钟，对团队想交付给终端用户的实时交互体验来说太慢了。用 Edilson 的话说，这是「等报表」和「实时分析」之间的差别。

第二是反复进行的 dbt 工作量。dbt 流水线重到一天只能做一次全量重建，所以最新的数据总是落后几小时。「我们没有用上实时数据的可能，」Edilson 说。「一切都是滞后的。」

第三是成本。用 Snowflake 时，成本会随每一个新增的 warehouse 和 consumer 线性增长。这让「把数据摆到整个 Suprema 集团面前」（内部团队、产品、合作伙伴）这个愿景，光是设想一下就很贵。Edilson 说，Snowflake 也许能带他们走更远，但代价是要多花相当多的钱。

## 为 agent 的未来选择 ClickHouse Cloud

Edilson 于 2025 年加入 Suprema 时，Snowflake 是生产分析平台，而且它运转正常。2026 年，为了在不打扰生产的前提下探索「AI 原生运营」需要什么，Fernando 拆出一个小型内部团队来验证这个模型。

转向 ClickHouse 是几个信号汇聚的结果。团队本来就已经直接接触过这个引擎：Suprema 的一个技术合作伙伴把数据库跑在 ClickHouse 上，团队因此能直接访问系统——它的速度一直让他们印象深刻。Suprema 的数据负责人也通过行业活动对 ClickHouse 有了了解。

随着信心增强，Edilson 牵头做了一次正式评估，比较 ClickHouse、Databricks 和 Snowflake 的延迟、成本与 AI 就绪度。ClickHouse 在每一项标准上都胜出。之后团队自己搭了一个完整的概念验证：Edilson 负责摄取与 agent 层，在 EC2 上用 LibreChat，并通过 Langfuse 做 trace 评估；Aluizio 则搭出完整的 dbt 转换层。

决定性的时刻在几个月后到来，Fernando 亲自接管了 agentic 计划。需求很清楚：agent 需要快速访问新鲜数据。到那时，团队工作的成果已经通过多方渠道传到他耳中。最终决定由他做，而他给出的是一张明确的信任票：「Edilson，如果你说要上 ClickHouse，我相信你的团队。」于是 Suprema 着手把 Snowflake 迁到 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud)。

![从批量报表到 agentic 运营](https://clickhouse.com/uploads/01_batch_reporting_to_agentic_operations_1_d1cdb8e6f5.jpg)

## 架构一个实时平台

「这次转型中最好的决定之一，」Edilson 说，「是 Aluizio 设计数据实时处理这件事的方式。架构给了我们地图，但还得有人定义数据在系统里流转时该怎么被处理。」

当某个源系统里发生一个事件，它流过一条团队只构建一次的流水线。dbt 与 GitHub Actions 集成，一次就部署整个结构；从那时起，引擎接手。流水线里没有外部 cron job、没有单独的 orchestrator、也没有 Airflow。只有当层级架构的设计发生变化时，团队才需要回头改流水线。

数据在数仓各层之间以秒级移动，p95 延迟约一分钟。在消费侧，从 mart 直接读取的实测结果比他们之前的方案快 **27 倍**。这个速度让用户可以在对话式 BI agent 里查一个数字，而不打断对话的流畅度。

摄取也围绕实时重建，分两条独立路径。对 ClickHouse 原生支持的源，[ClickPipes](https://clickhouse.com/cloud/clickpipes) 通过变更数据捕获（change data capture）把变更直接流进数仓。对不支持的源，团队用 Debezium 和 Kafka，后者同时兼作对外部客户可复用的数据流。Suprema 过去要把所有东西经 S3 暂存再批量加载，现在迁移过来的源是逐秒到达的，就在每个事件发生之后。

![设计一次，数据自己流动](https://clickhouse.com/uploads/02_design_structure_once_data_flows_1_0e1628aa7d.jpg)

## 安全与治理：可信 AI agent 的地基

要把数仓开放给产品、合作伙伴和外部数据流，只有底层数据始终受保护才行得通。Aluizio 把 ClickHouse 原生的安全与治理能力集成进架构，在 dbt 里重建了此前在 Snowflake 上使用的控制：为每个消费者定制的[基于角色的访问](https://clickhouse.com/docs/operations/access-rights)，以及[查询时对 PII 做脱敏](https://clickhouse.com/docs/cloud/guides/data-masking)，全程不依赖外部工具。

可访问性与保护之间的平衡是刻意设计的。数据工程团队与 Suprema 的数据保护官 Leonardo Kimura 紧密协作来定义这些控制，把受治理的访问、可追溯性、最小权限与信息保护直接嵌进架构。

> 「我们的目标从来不只是保护个人数据。从一开始，我们要建的就是一个把信息安全、隐私与治理作为架构一部分的平台。这为 AI agent 在真实数据上演进创造了地基，同时不损害保密性、合规性或信任。」——Leonardo Kimura，Suprema Gaming 数据保护官

在 Suprema，治理不止于满足监管合规，它是公司 AI 战略的核心使能项。agent 被当作受治理的消费者对待，与其他所有平台用户适用同样的标准，包括访问控制、数据最小化、PII 脱敏、可追溯性与审计。随着新 agent 进入生态，控制也随之演进，让 Suprema 能在不牺牲数据信任的前提下创新。

数仓按业务单元组织，其上再叠一层统一的跨产品客户视图。这个由 Aluizio 在 dbt 里搭的建模方法，正是 Senna「company 360」视图得以成立的原因。集团的各家公司在架构上不是需要 agent 拼凑起来的孤立烟囱，它们的数据库从一开始就被设计成可以作为一个连通系统来分析。

---

## Get started today

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-1649-get-started-today-sign-up&utm_blogctaid=1649)

---

## 业务能信任的数字

如果 Suprema 不能信任这些数字，速度就没那么值钱。Edilson 说，迁移的核心是**一致性**（parity）：每个指标在上生产之前都要跟参照源对到分。业务读到的数字，必须和后办公系统显示的数字完全相同。对目前迁移过的每个域，团队逐月审计结果，直到完全吻合；在少数对不上的情况下，他们会追到具体原因。

> 💡 **译注**：为什么这里要强调「对到分」（to the cent）而不是「大致一致」？因为一旦把 agent 直接摆在数仓前面，业务用户看到的是一个自信的、带小数点的回答，而不是一张标注了口径的报表。财务口径上差一个零头的舍入方向，就足以让一份对账表被退回，用户对 agent 的信任会一次性崩塌且很难恢复。所以迁移的验收标准不能是「查询能跑通」，而必须是「同一个指标在旧系统和新系统上逐月逐分相同」——这也是为什么校验必须自动化：人工核对撑不住这么多域。

为了在不制造人工瓶颈的前提下规模化这件事，Aluizio 设计了一套迭代式校验系统。AI agent 把新平台的结果与参照源比对、标出差异、并持续修正底层规则，直到指标对齐。每条验证过的规则随后被固化成一条受版本控制的 dbt test。每个迁移的域在上线前都要走完这个循环，把「证明对到分」这件曾经纯手工的活变成可重复的流程。

校验过程还翻出了此前看不见的问题，比如摄取空洞，以及测试账号扭曲了指标。每一个都变成了代码里可追溯的修复。

因为 ClickHouse 能在毫秒级返回查询，这种核对可以在聊天窗口里对话式地完成，而不是塞进某个缓慢、独立的报表周期。多数公司的做法是先给一个 LLM 接上从未为 agent 设计过的数据。Suprema 的地基是反过来建的：每一个架构选择都在针对「AI 作用在数据上」的常见失效模式。

数据是规范化的（canonical），降低了 agent 给出不一致答案的风险。它是实时的，所以回答反映的是现在正在发生的事，而不是昨天发生的事。查询在毫秒级返回，对话得以保持流畅。治理是内建的，PII 在查询时脱敏、每个消费者都定义了最小权限，因此 agent 可以服务合作伙伴而不暴露敏感信息。

## 驱动 Suprema 转向 agentic 运营

Senna 是 Suprema agentic 系统可见的那张脸。它给业务用户一种对话式的方式来提问、核对数字、并基于洞察采取行动，但它背后是一支 **10 个专职 agent** 组成的队伍，每个负责一项独立职能，从数据建模、dbt 开发到校验、以及数据新鲜度监控。

![AI 搭起来的地基](https://clickhouse.com/uploads/03_ai_built_foundation_1_2936e382f0.jpg)

它们的知识并不存在于一堆松散的 prompt 里，而是被编码成 **6 个受版本控制的 skill**，每个域一个，并作为代码在仓库中维护。当某个 mart 变化时，对应的 skill 在同一个 pull request 里被更新。这确保每个 agent 把问题路由到正确的结构上，而不是临场发挥，因为它的知识与流水线本身受同一套版本控制流程管理。

Suprema 这套做法特别不同的一点是：如今服务业务的 agentic 平台 Senna，本身就是用 agent 建起来的。从 Snowflake 到 ClickHouse 的迁移，包括层级架构、摄取流水线和每一个 dbt model 的规格，都是靠在整个开发过程中能直接访问 ClickHouse Cloud 的 agent 完成的。

这项工作在每条工作线路上都遵循规格驱动（spec-driven）的方法。Aluizio 主导 dbt 建模与转换，Edilson 专注于摄取。结果是一个「用 agent 建、也用来支撑不断扩大的专职 agent 生态」的平台。这种连续性——AI 帮忙造出其他 AI 系统赖以运行的地基——正是 Suprema 所说的「agentic-first」。

系统还是完全可观测的。每一段对话都会在 Langfuse 里生成受控的 trace，包括延迟、成本，以及每个答案背后的 SQL。这让 agent 层和数据流水线一样可审计。

> 「如果我没有对公司数据的完整视图，我怎么能用 AI 去说『分析这个』或者『我建议在这里采取行动』？由 ClickHouse 驱动的 Senna 把整个业务的管理信息汇集到一起，把财务与会计和市场营销、增长、人力管理连接起来。它给我们一个标准化的、360 度的公司视图，并把数据变成每天做决策的人可用的实际洞察。最终，它放大了我管理团队做出更好决策的能力。」——Fernando Almeida，Suprema Gaming 联合创始人兼 CEO

Edilson 补充说，也许最新颖的一块，是那条贯穿聊天本身的「自我强化反馈回路」。业务用户向 agent 提问，得到一个基于实时数据的答案。他们拿它去和后办公系统对照；如果数字看起来不对，就截图发回 agent，而 agent 有上下文去检查计算并标出需要改什么。用户把这轮对话分享给 Edilson 的团队，团队在正确的目标上修复，改进再流回平台。数据团队不会因为每个请求被叫起来；答案来自系统，而回路让系统每一次都更好。

![从对到分到可重复](https://clickhouse.com/uploads/04_parity_to_the_cent_repeatable_1_e674929b33.jpg)

这种 agentic-first 的心态正在整个集团蔓延。「我们围绕 agentic 分析营造出越来越多的社区心态，不只是内部团队更多地和我们合作，产品团队也开始拥有这种 agentic 的世界，」Edilson 说。「我们能创造各种动态、构建数仓，基于真实数字给决策者新的路径——而现在还能让合作伙伴通过 API，用 ClickHouse 消费这些数据。」

## 结果：更快、更新鲜、便宜 62%

Suprema 从 Snowflake 换到 ClickHouse Cloud 时，最想改善的一大块就是查询速度。结果印证了这一点。正如 Edilson 所说：「我们不再用分钟说话，开始用毫秒说话。」数据新鲜度也大幅提升。过去要四小时才能露面的数据，现在实时落地，流水线把它维持在约一分钟以内的当前状态。

而这一切的成本低得多。Edilson 提到，迁到 ClickHouse Cloud 让 Suprema 的数仓开支降低了约 **62%**。重要的是，这笔成本不再随业务每新增一个 warehouse 或 consumer 而攀升，而之前那套方案是这样。

> 「以前我花 20% 的时间做规划、80% 的时间执行，因为我必须立刻交付才能赶上截止日期。今天这个比例反过来了。我花 80% 的时间认真规划、深入理解业务，然后用 AI 工具在剩下 20% 的时间里加速执行。」——Fernando Almeida，Suprema Gaming 联合创始人兼 CEO

今天，Suprema 已经把绝大多数负载迁到了 ClickHouse。这套方法现在是一份可重复的打法：梳理源与业务规则、移植转换、对到分、切换、自动化，然后为下一个域重跑一遍。集团已有多个产品在生产环境完成了整个循环，证明这个过程可行。这就是为什么下一波不再是赌注，而是排期。数据源会变，方法不变。

这场转型也超出了数据平台。Suprema 集团的每家公司都在用同样的方法和心态走向 agentic 的世界。每有一家加入，Senna 的跨产品视图就扩展一分，agent 对业务的理解也更深入。

在 Edilson 主导、Fernando 及管理团队其他成员支持下，这场最初为了更低延迟和更低成本而起的推动，最终重塑了集团的工作方式，把 Suprema 变成一家由 AI agent 驱动、为接下来的一切做好准备的公司。

## 总结

- **先修地基，再接 agent**：Suprema 的顺序是「指标对到分 → 治理与 PII 脱敏内建 → 再接 agent」。多数公司反过来做，把 LLM 接上从未为 agent 设计的数据，于是答案的不一致和合规风险在演示之后才暴露。
- **「实时」的门槛不是查询快，而是整条链路没有批量闸门**：旧方案里 dbt 一天只能全量重建一次，所以哪怕查询再快，数据仍是四小时前。真正的改动是把摄取改成 CDC/Kafka 逐事件到达、把转换交给引擎调度，而不是缩短批处理间隔。
- **成本结构比成本数值更重要**：Snowflake 时代成本随 warehouse 和 consumer 线性增长，这让「把数据开放给全集团」在财务上不可行；ClickHouse Cloud 下这个增长关系被切断，62% 是结果而不是目标。
- **校验必须自动化，否则会成为迁移的真正瓶颈**：把「对到分」固化成 AI agent 比对 + 版本控制的 dbt test，才让迁移从一次性项目变成可对每个域重跑的打法；否则人工核对会随域的数量线性堆积。
- **agent 的知识要进版本控制，而不是留在 prompt 里**：6 个 skill 与流水线同仓、同一个 PR 一起改，是让 agent 输出可审计、可回归的关键；Langfuse 里的 trace（延迟、成本、SQL）则让 agent 层具备与数据层同等的可追溯性。
- 一句话概括：这次迁移真正换掉的不是数据库，而是**决策的时间尺度**——从「等四小时后的报表」变成「在对话里当场核对一个数字」。
