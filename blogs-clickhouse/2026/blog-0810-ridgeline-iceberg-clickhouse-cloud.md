# Ridgeline 如何把 Iceberg 与 ClickHouse 统一成投资管理的一层分析平台

> 原文标题：How Ridgeline unified Iceberg and ClickHouse into one analytics layer for investment management
> 原文链接：https://clickhouse.com/blog/ridgeline-iceberg-clickhouse-cloud
> 发布日期：2026-10-23

---

## 核心要点

- Ridgeline 用 ClickHouse Cloud 支撑其云原生一体化投资管理平台的业绩分析，选型标准是「先能跑，再比性能与成本的滑尺」。
- 旧架构的瓶颈是范围明确的：一次 inception-to-date（成立至今）、按日粒度、覆盖数千个组合的报表，在共享的 Postgres 集群上要么吃光整台机器，要么直接撞上硬上限。
- 新客户带来的数据量是此前的 **10–40 倍**；迁移后 Ridgeline 能服务的客户规模提升 **10 倍**，平台上线的客户数**翻了一倍以上**。
- 数据分三条路进入系统：会计数据直接写 ClickHouse；vendor 数据经 Postgres 由 **ClickPipes CDC** 同步；历史批量数据走 Spark → **Iceberg**，再由适配器按需回读。
- 每租户近期数据在 ClickHouse 里约**几百 GB**、覆盖 2–4 年；更早的历史留在 Iceberg，通过 ClickHouse 的 Iceberg connector 读取，**40 毫秒**的连接器开销被认为可接受。
- 多页 PDF 报表的批量生成从「以小时计」降到「以分钟计」，报表校验的反馈环缩到**约 1 分钟**。

## 导读

这是一篇客户案例，但它的价值不在「某公司用了 ClickHouse 所以变快了」，而在于它把一次架构换血的前后因果讲清楚了：一家以 Postgres 为主的公司，在客户规模上移一个数量级时，为什么「加内存、竖向扩容」这条路突然失效，以及为什么最终的解不是换掉一个数据库，而是把热数据、温数据和冷历史拆到两种存储上。文章还披露了一个常被忽略的细节——他们放弃自托管不是因为 ClickHouse 跑不起来，而是因为不想承担把它生产化的运维成本。读完你能看到一套「ClickHouse 做近期分析 + Iceberg 做廉价历史」的分层在真实金融场景里是怎么落地的，以及每一层的边界条件是什么。

---

多数资产管理公司把交易、会计、报表、CRM 和分析跑成彼此独立的系统，事后靠拼装和对账把它们缝起来。[Ridgeline](https://ridgeline.ai/) 把这些全部收进一个平台，共用一套统一数据模型，并内建 AI。「我们想做的就是那种无所不包的一体化产品，」业绩计量与分析（performance measurement and analytics）负责人 Hayden Hudgins 说。

在公司内部，Hayden 的团队位于交易与会计的下游，负责把原始交易数字变成投资业绩与分析结论：这个组合赚钱了还是亏钱了？原因是什么？对组合本身和其中各项权重的影响又是什么？

要让这套东西运转起来，有两件事必须同时成立。「在 Ridgeline，速度和准确性是头等大事，」技术产品经理 Erin Corrado 说。「我们必须非常快——这是市场差异化所在——同时又必须准确，因为一旦我们给出错误的报表数字或者过期的数据，客户马上就会找上门。ClickHouse 给了我们快速、准确执行这类分析查询的杠杆。」

我们和 Hayden、Erin 聊了聊他们如何重建 Ridgeline 的业绩分析：从在 Postgres 上撞到的那堵墙，到决定基于 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 来构建，再到那套让客户基数翻了一倍以上的 **10 倍架构跃迁**。

## 向上市场走，然后长出了 Postgres 的边界

Ridgeline 是「一家以 Postgres 为主的公司」，Erin 说，「Postgres 非常擅长事务；如果你有会计或交易类的负载，它在这个方向上很出色。但如果你有那种需要把大量数据拉到一起再做分析的大型复杂聚合，ClickHouse 是明显的赢家。」

两年前，Ridgeline 开始接入一类客户，其规模大约是它此前见过的任何客户的 **10 倍**。这份负载本身就已经很苛刻。Ridgeline 为系统中的每个组合推导每日盈亏（profit-and-loss）数据，产出的表很宽：**每个组合每天写入大约 40 到 80 列**。跑在这些数据之上的分析，与其说是查询，不如说更像数学。「很多报表要求我们先把数据拉进来，然后做一件本质上相当于在 SQL 里算积分的事，」Hayden 说。

在旧的客户负载下，Postgres 撑得住。但随着 Ridgeline 走向更高端的市场，要求也变大了。Hayden 回忆说：「事情发展到了这个地步：我们需要为那些可以回溯数十年的组合计算按日粒度的成立至今（inception-to-date）报表，而且要在数千个组合上做。」

在这个规模上，只会发生两种结果之一。由于 Ridgeline 运行的是共享的基础设施层，Postgres 实例由多个团队共用，业绩团队实际上会为了算一份报表而吃掉整个集群；或者任务直接撞上硬天花板。「我们会把内存容量全部用光，不停地给 Postgres 机器做竖向扩容，」Hayden 说。在原有系统上跑这些高端客户的报表，很可能要花上几个小时，甚至根本跑不完。

那年 Ridgeline 想拉上平台的这批客户，代表着 **10–40 倍**的数据量增长。现有架构的任何变体都吸收不了。「这是让这些客户上线的前提条件，」Hayden 说。「我们有一些想签约、想让其上线的客户，靠他们才能把业务往上推，而在我们看来，我们必须提供这些能力。」

## 因为安全与治理而选择 ClickHouse Cloud

在评估候选方案时，Ridgeline 的第一条标准是及格/不及格：他们到底能不能把这些报表跑出来？活下来的方案再按「性能与成本之间的滑尺」来打分，Hayden 说。「我们能拿到的、成本又合理的最快方案是哪个？」

团队看过云数据仓库服务、跑在 Iceberg 上的 Trino，也看过让 Postgres 表现得更像列存的插件。他们重新审视过：问题到底出在 Postgres 本身，还是出在他们使用它的方式上。他们甚至考虑过从零写一个内存中的计算引擎，自带一套数据类型系统。

最终，ClickHouse 在性能上胜出，而且成本也比 Ridgeline 询过价的其他分析型存储更低。

下一个决定是怎么跑它。他们先自托管 ClickHouse，在 staging 环境跑出了一个可用版本。然后他们算了把它生产化要付出什么代价。「在跟我们的首席工程师和 C-level 高管做了很多轮讨论之后，我们决定不想把精力投在搞明白怎么运行它、怎么把它运维起来上，」Hayden 说。

这样就只剩 [ClickHouse Cloud](https://clickhouse.com/cloud) 和 [Bring Your Own Cloud](https://clickhouse.com/cloud/bring-your-own-cloud) 两个选项。决定性的因素是安全。Ridgeline 是一家在 SOC 2 下运营的金融服务公司，而当时的 BYOC 意味着允许第三方在 Ridgeline 自己的 VPC 里拥有一块落脚地。（BYOC 现已在 [AWS](https://clickhouse.com/blog/announcing-general-availability-of-clickhouse-bring-your-own-cloud-on-aws) 和 [Google Cloud](https://clickhouse.com/blog/byoc-gcp-ga) 正式可用，数据平面运行在客户自己的账号内，SOC 2 Type II 的覆盖范围也延伸到了 BYOC 部署。）ClickHouse 的托管服务是更干净的选择。Ridgeline 把 ClickHouse 写进了自己的数据共享协议，并用直白的入站、出站规则来约束这层关系。

他们的隔离要求足够特殊，以至于 Ridgeline 的工程师和 ClickHouse 的工程师一起设计了这套结构。Ridgeline 需要让静态数据在彼此不允许互相访问的环境之间隔离，所以它为 staging 和生产运行了**两个独立的 ClickHouse organization**，两者共享额度，其下再按客户划分独立的 ClickHouse service。过程中，Ridgeline 要求提供能够以编程方式置备这套基础设施的 API endpoint（这些能力如今构成了所有 ClickHouse Cloud 客户都能用的 [Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs)）。「我愿意相信这是一次对双方都有帮助的合作，」Hayden 说。

ClickHouse Cloud 还接走了团队本来得自己全权负责的那部分工作。Ridgeline 运行主、备两个 region 并在其间做故障切换以保证业务连续性，他们和 ClickHouse 支持团队一起搭出了自己需要的恢复能力。「如果我们只是拿来开源版 ClickHouse、然后试着自己管一切，负担会重得多，」Erin 说。

## 通过 ClickHouse 查询 Iceberg 数据

今天，Ridgeline 内部生成的会计数据会直接写入 ClickHouse。Vendor 数据（比如托管机构的数据流、定价数据）以事务方式落在它该待的地方——Postgres——再通过 [ClickPipes CDC](https://clickhouse.com/cloud/clickpipes) 复制进 ClickHouse。而历史数据来自客户遗留的供应商，体量极大，走的是第三条路。

这第三条路本身就是个 10 倍级别的问题。Ridgeline 处理几亿行历史并不费什么力气，但随着业务上移，客户的量级开始变成十亿行，然后是二十亿行。于是团队搭了一条 Spark pipeline 来摄入这些批量上传，并把它们落到 [Iceberg](https://clickhouse.com/blog/clickhouse-is-data-lake-ready) 里——在那里存几十年的历史更经济。然后由 Erin 团队构建的适配器按需把这些 Iceberg 数据拉进 ClickHouse。

> 「我们需要完整看到从组合成立到它在 Ridgeline 系统里今天这个状态的整个过程。这正是 Iceberg 表加 ClickHouse 给我们的东西。」
>
> —— Hayden Hudgins，Ridgeline 业绩计量与分析经理

近期数据住在 ClickHouse 里，每租户几百 GB，通常覆盖两到四年。更早的数据留在 Iceberg，通过 ClickHouse 的 Iceberg connector 读取。「那个连接器 40 毫秒的开销没问题，」Hayden 说。「如果你在查 40 年的数据，人们本来就预期它会稍慢一点。」

![](https://clickhouse.com/uploads/ridgeline_oct2026_image1_3fa0bb96f5.png)

Hayden 提到，[materialized view](https://clickhouse.com/docs/concepts/features/materialized-views) 已经成为他团队所提供的价值的「骨干」。他们现在跑一系列 materialized view，把写入侧的数据转换成优化过的读取侧视图，并用 [ReplacingMergeTree 表引擎](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/replacingmergetree)在后台把一切对齐。「我们只定义 SQL，然后说：好，我们相信 ClickHouse 内部那套 MergeTree 逻辑会把数据带到它该在的位置，」他说。他补充说，性能提升固然很好，但开发的容易程度同样重要。「我们能在一天之内写出一个，并且知道它会按我们想要的方式物化出来。」

> 💡 **译注**：这里「热数据在 ClickHouse、冷历史在 Iceberg」的分层之所以成立，关键不在 Iceberg 便宜，而在 **查询接口是同一个**——应用仍然对着 ClickHouse 发 SQL，冷热边界由 connector 在引擎内部消化。如果改成让应用自己判断「这段查询该走湖还是走库」，业务代码里就会长出一整套路由逻辑，而这个团队真正想省掉的正是这类胶水。40 毫秒这个数字值得注意：它是单次连接器访问的固定开销，扫的数据越多占比越小，所以「查 40 年历史」这种大范围场景反而最容易接受它。

## ClickHouse 为 Ridgeline 解锁了什么

这个项目是否成功，最清楚的衡量方式是 Ridgeline 现在能拉上平台的客户有多大。旧架构有一个硬性的规模阈值，把业务的增长封了顶。用上 ClickHouse 之后，公司平台上运行的客户数**翻了一倍多**，同时果断地走向了更高端的市场。

> 「关键解锁在于让那些我们以前根本接不下来的客户上线。如果我们没有交付那些 10 倍的架构改动，我们最终不可能签下那些合同。」
>
> —— Hayden Hudgins，Ridgeline 业绩计量与分析经理

在日常层面，差异体现在 Ridgeline 客户依赖的业绩报表上。这些报表是成批生成的、每个受管组合一份的多页 PDF。用 ClickHouse，过去要跑几个小时的批次现在几分钟就能完成。而且重要的是，这些报表在发出之前还要被审阅、被重跑。

在旧系统下，这个循环的计量单位是「喝杯咖啡的时间」或者「等一夜」。Hayden 回忆说：「当时的情形是，好，我把这东西跑起来，然后去吃个午饭或者喝杯咖啡，回头再看结果。」现在，系统某处的一次改动大约一分钟内就会流经整条 pipeline 和 materialized view，报表重新对着 ClickHouse 跑一遍，客户就能验证数字是否如预期地变了。

正如 Erin 指出的，终端用户完全看不到这些。「他们其实不在乎底下是 ClickHouse 还是别的什么，」她说。「他们只看到一份业绩报表。」

## 为下一次 10 倍跃迁做准备

以 [ClickHouse Cloud](https://clickhouse.com/cloud) 为基础，Ridgeline 已经在考虑下一个门槛了。在内部，团队把「whale scale」客户挂在嘴边——这类客户运行的组合比 Ridgeline 现有客户又大一个数量级。「我们在一两年前做过一次 10 倍，」Hayden 说，「现在我们想再来一次。」

这也包括在平台刚刚才有能力承载的数据上做更深入的功能。正如 Hayden 解释的：「有了 Iceberg 和 ClickHouse，客户可以把大量历史业绩数据带进 Ridgeline，让这段历史与 Ridgeline 计算出的结果并列可用，从而在他们迁移到 Ridgeline 的过程中保住成立至今的业绩报表口径。」

还包括公司内部的新地盘。Ridgeline 的对账（reconciliation）团队正在评估用 ClickHouse 做一个潜在客户提出的近实时分析看板。「看起来想要真正近实时地做到这件事，唯一的办法就是 ClickHouse，」Erin 说。「用我们现有的其他工具根本做不到。」

从业绩分析开始的那个模式正在扩散。「我们发现有越来越多用例，我们那套 Postgres 的方案就是撑不下去，」她补充说。有了 ClickHouse Cloud，团队有地方安放这些负载。「Ridgeline 内部肯定还有更多在路线图上的 ClickHouse 事项，」Hayden 说。

---

## Get started today

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-2783-get-started-today-sign-up&utm_blogctaid=2783)

---

## 总结

- **换引擎的触发点是「硬上限」而非「变慢」**：Ridgeline 的旧系统在共享 Postgres 集群上要么独占整机、要么根本跑不完，这是可用性问题，不是调优问题——一旦到了这一步，加内存和竖向扩容都不再是答案。
- **数据量增长必须按量级准备**：新客户是 10–40 倍的增长，而架构只承诺了原有量级，所以团队在签约前先把分析层换掉，而不是等客户上线后再补。
- **冷热分层选择的是「同一查询接口」**：近期数据留在 ClickHouse（每租户几百 GB、2–4 年），更早历史放 Iceberg，由 ClickHouse 的 Iceberg connector 按需读取；那 40 毫秒的固定开销在大范围扫描里可以接受。
- **materialized view + ReplacingMergeTree 是把写入侧复杂度过继给引擎的手段**：团队只定义 SQL，把去重与收敛交给 MergeTree 的后台合并，代价是要接受「最终一致」而不是「写入即可见」。
- **托管还是自托管，本质是买运维能力**：他们在 staging 里已经跑通了自托管版本，但算过把它生产化的成本后选择了 ClickHouse Cloud；而选 Cloud 而非 BYOC 的决定因素是 SOC 2 下的数据边界。
- 一句话概括：这次改造的成功标志不是查询变快，而是**能签下以前签不下的合同**——10 倍的架构改动换来的是市场位置的改变。
