# Google Cloud 上的 ClickHouse Cloud 现由 Google Axion 处理器驱动：查询快 30–55%，计算额度少用约 15%

> 原文标题：ClickHouse Cloud on Google Cloud Now Powered by Google Axion Processors: 30–55% Faster Queries, ~15% Fewer Compute Credits
> 原文链接：https://clickhouse.com/blog/google-axion
> 发布日期：2026-04-22
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 正在把 Google Cloud 上的机群迁移到 Axion C4A 实例，结果是 ClickBench 的 **43 条查询逐条都快了 30–55%**，生产负载的计算额度平均少用约 **15%**。
- 数据加载时间「大约减半」：迁移前 x86 N2D 上 24 GB 服务档为 **1,080 秒**、dev 档 **613 秒**；2026 年 3 月迁到 C4A 后，基准历史曲线上出现了一夜之间的断点。
- 截至 **2026 年 3 月 11 日**，Google Cloud 上的 ClickHouse Cloud 在 ClickBench 综合排名中位列第一，是该基准跟踪的所有系统与配置里的最好成绩。
- 等价 VM 规格（8 CPU、32 GiB 内存）的受控测试中，C4A-standard-8 在 1、2、3 副本下全面优于 n2d-standard-8；计算密集型分析负载的提升幅度落在 **50–100%**，同时每条查询平均少用约 15% 计算额度。
- **38 个服务**的迁移前后对照（各自至少两周稳定数据）显示每条查询的计算额度改善约 15%；这个数字保守，因为舰队里混着受 GCS 读吞吐限制而非 CPU 限制的服务。
- 对客户而言迁移是透明的：数据不动、查询不用改，服务迁完后性能自动生效，且会提前通知迁移窗口。

## 导读

这篇文章回答一个非常工程的问题：把整个 Google Cloud 机群换到 ARM 架构的 Axion 处理器上，到底能换来多少实际收益，以及这件事怎么在不打扰客户的前提下做完。作者给出的答案是两面的——面向 CPU 的 ClickBench 快了 30–55%，而真实生产流量的平均计算额度只少了约 15%，两者差距的原因是舰队里有很多服务根本不卡在 CPU 上。读完之后你能拿到的不仅是一组数字，还包括一套「怎么衡量一次大规模硬件迁移」的方法：等价规格受控对比、同时间窗前后对照、剔除不可比服务、以及为什么客户端到端指标比基准分数更保守。

## 摘要

我们正在把 Google Cloud 机群迁移到 Axion C4A 实例。结果：ClickBench 查询快 30–55%，生产负载的计算额度少用约 15%。

## 为什么是 Axion，为什么是现在 {#why_axion_and_why_now}

由 Google Axion 处理器驱动的 C4A 实例族，相比通用 x86 实例提供更高的内存带宽和更好的每瓦性能。

此外还有一个具体的运维原因。我们在 Google Cloud 上的一些最大客户已经撞上了现有节点的性能天花板。其中一位客户尤其严重：持续出现 CPU 限流，在查询峰值负载下容量不够。Axion 给我们指出了一条明确的路——更快的算力，加上[本地 SSD](https://cloud.google.com/blog/products/compute/first-google-axion-processor-c4a-now-ga-with-titanium-ssd)。

## ClickBench 结果：Google Cloud 拿下第一 {#clickbench_results_google_cloud_takes_first_place}

[ClickBench](https://benchmark.clickhouse.com/) 是我们开放的、可复现的分析查询性能基准。它使用一份来源于生产、经过匿名化的 Web 分析数据集，**1 亿行、43 条查询**，覆盖聚合、过滤、字符串操作和复杂的多列扫描。

在 Axion 迁移之前，2024 年 12 月记录的 ClickHouse Cloud Google Cloud 成绩（在上面的链接里公开可查）是：x86 的 N2D 实例上，24 GB 服务档的数据加载时间为 **1,080 秒**，dev 档为 **613 秒**。

2026 年 3 月我们把自动化的 ClickBench 测试环境迁到 Axion C4A 实例后，这次台阶式变化在基准历史里立刻可见：43 条查询每一条都提升了 30-55%，而且是整条查询集上均匀地提升。加载时间大约减半。这个变化太一致了，以至于它在基准趋势线上表现为一个清晰的「隔夜断点」。

截至 2026 年 3 月 11 日，Google Cloud 上的 ClickHouse Cloud 在综合 [ClickBench 排名](https://benchmark.clickhouse.com/#system=+%E2%98%81w%7C%EF%B8%8Fr%7CC%20c&type=-&machine=-ca2l%7C6t%7Cg4e%7C6ax%7C6ale%7C3al%7Co%E2%98%818%7Ck12%7Ck16%7Cu%EF%B8%8F4%7C0i%7C23%7C%E2%98%815&cluster_size=-&opensource=-&hardware=+c&tuned=+n&metric=combined&queries=-) 上排名第一——这是该基准跟踪的所有配置与系统里的最好成绩。你可以在 [benchmark.clickhouse.com](https://benchmark.clickhouse.com/) 看到当前的实时结果。

这与我们早前受控基准中的观察一致：我们在等价的 VM 规格上（8 CPU、32 GiB 内存）跑了 ClickBench，把 C4A-standard-8 的 Axion 实例与 n2d-standard-8 实例在 1、2、3 副本下做对比。C4A 在每一个副本数上都优于 N2D——这是稳定的优势，而不是在特定查询形状上的窄幅领先。对计算密集型分析负载，C4A 相对 N2D 的提升幅度在 50-100% 之间，同时每条查询平均少用约 15% 的计算额度。对于形态与 ClickBench 类似的分析查询，收益要大得多。

![C4A 与 N2D 在每一条 ClickBench 查询上的对比](https://clickhouse.com/uploads/axion_apr2026_image3_aa1e5c8261.png)

![不同副本数下的对比结果](https://clickhouse.com/uploads/axion_apr2026_image2_99a5e3ce49.png)

> 「我们对 Axion 迁移抱了很高期望，而它超出了期望。在峰值负载下一直是顽疾的 CPU 限流，几乎是一夜之间消失了。我们团队立刻感觉到了差别——集群就是稳，一种以前没有的稳。」
>
> —— Anders Aagaard，Nansen 首席工程师

还有一个更微妙的好处：热量与频率的稳定性。x86 实例在持续负载下经常出现时钟频率波动，在多租户环境里尤其明显。基于 Arm 的 Axion 核心倾向于维持更一致的吞吐。另一个差别是：x86 上 1 个物理核心 = 2 个逻辑 vCPU，而 Axion 是一个物理核心对应一个。对 ClickHouse 来说，查询延迟直接取决于 CPU 每秒能处理多少行，这种一致性很重要。

> 💡 **译注**：为什么「频率稳定」在分析数据库上比「峰值频率更高」更值钱？ClickHouse 的查询是长时间、满核、向量化的扫描与聚合，一条查询会连续占用 CPU 几十毫秒到几秒。若在这段时间里核心因为温度或功耗墙降频，整条查询的耗时是按降频后的平均值线性放大的；而峰值频率只在「刚启动的短查询」上体现。同理，x86 的 SMT（1 物理核 = 2 逻辑 vCPU）在向量化密集负载下两个超线程共享执行单元，拿到的是接近 2 个 vCPU 的账单、却只有约 1.2–1.4 个核心的持续算力——所以在「按 vCPU 计价、按持续吞吐受益」的分析负载上，1:1 的物理核心映射天然占优。这也解释了后面为什么「每条查询计算额度少 15%」和「查询快 30–55%」不是矛盾的数字。

## 迁移方式 {#the_migration_approach}

我们先在 staging 环境和内部集群上开始 Axion 迁移，并打造了一套自动化流程，沿途带有多道安全检查和验证。

从那里起，我们扩展到跨 Google Cloud 各区域的有控灰度，并与 Google Cloud 团队协调区域容量。这让我们能在同一时间窗内观察并对比迁移前与迁移后的服务，这对干净的性能归因是必需的。

并非所有人都在等自动化灰度。Google Cloud 上有一小批客户主动联系我们要提前迁移。其中一个是跑高频链上数据查询的大型分析平台，在大范围排期之前就要求 C4A 实例；另一个是跑大规模重负载分析的全球企业客户，把 Axion 迁移标为最高优先级，于是也在整体灰度之前被迁到了 C4A。这些提前迁移让我们在大范围铺开之前就拿到了 Axion 在规模下的生产数据。

对需要迁移的服务，流程要走几项检查：

* 服务是否跑在 [SharedCatalog](https://clickhouse.com/blog/clickhouse-cloud-stateless-compute)（我们计算存储分离的存储模型）上？仍在用旧式挂载卷（legacy attached volumes）的服务，需要先多走一步迁移存储。
* 服务的维护窗口是什么？迁移安排在低流量时段。
* 服务是否属于 Google Cloud 上流量最高的那批组织？这些最后迁，等我们在足够广的服务集上对流程建立起信心之后再说。

## 我们观察到的：舰队级效率 {#what_we_observed_fleet_wide_efficiency}

为了在规模上量化影响，我们分析了一组 **38 个已完成 x86→Axion 迁移、且迁移前后各有至少两周稳定数据**的服务。我们剔除了计算额度波动显著的服务、不随规模伸缩的服务，以及迁移日期前后流量模式异常的服务。

结果是：这一组服务里每条查询的计算额度改善约 **15%**。客户跑的是同样的查询，服务迁到 Axion 之后少花 15% 的额度。

单看这个数字可能显得平淡，但它反映的是一次保守而严格的测量。我们看的是真实生产流量，不是合成基准。负载形态多样——仪表盘、摄入管道、临时分析、API 支撑的查询。它们并非都是 CPU 受限的，有些是受 Google Cloud Storage 读吞吐主导，那里处理器架构的影响就小。因此舰队级平均值**低估**了计算密集负载的真实收益。

对那些主要受 CPU 限制的服务——复杂聚合、多表 join、重解压——改善要大得多。ClickBench 把这一点具象化了。

## 接下来 {#what_comes_next}

迁移仍在进行。我们正逐步扩展到所有有 C4A 容量的 Google Cloud 区域，在更广的舰队上积累了干净迁移的记录之后，再推进流量最高的那批组织。

更长期看，我们预计 Axion 会成为 ClickHouse Cloud 在 Google Cloud 上的标准实例类型。性能与效率的理由很清楚，迁移工具链也已经验证过。

对 Google Cloud 上的客户来说，迁移是透明的。你的数据不会移动，查询不需要改动，服务一旦迁完，性能改善就自动出现。我们会在你排定的迁移窗口之前提前通知你。

## 最后的话 {#final_thoughts}

Axion 带来的效率收益是真实的（舰队范围内每条查询少用约 15% 计算额度，ClickBench 快 30–55%），迁移是平滑的，客户感受到的影响是具体的。对 ClickHouse 这种列式、计算密集型负载，现代 ARM 处理器相对通用 x86 具备可测量的优势——而真实客户负载的数据也印证了基准的预测。

与 Google Cloud Axion 团队的紧密协作，特别是在区域容量规划和本次铺开全程的联合工程支持上，帮助加速了这次升级。

---

## 立即开始使用

想看看 ClickHouse 在你的数据上怎么跑？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-458-get-started-today-sign-up&utm_blogctaid=458)

---

## 总结

- **两个数字要用两把尺子读**：30–55% 的查询提速来自 ClickBench 这种纯 CPU 密集、形态固定的负载；约 15% 的计算额度节省来自形态混杂的真实舰队，其中一部分服务压根不受 CPU 限制，所以平均值必然低估计算密集场景。
- **「隔夜断点」是这次迁移最有力的证据**：43 条查询无一条例外地同时改善、加载时间减半，这种均匀性排除了「挑查询调优」的可能，也说明收益来自硬件层面而非 SQL 或参数。
- **受控对比比基准排名更值得看**：同规格（8 CPU/32 GiB）、同查询集，在 1/2/3 副本下 C4A 全面领先 N2D，说明优势与并发规模无关，这对扩容决策比单一分数更有指导意义。
- **迁移的工程难点不在换机器，而在可归因**：同时间窗前后对照、剔除波动服务、最后才动高流量组织，这套顺序的目的都是让「快了多少」这个结论站得住，而不是先迁完再说。
- **对客户的迁移契约很干净**：数据不动、查询不改、自动生效、提前通知窗口；需要额外一步的只有仍在用旧式挂载卷的服务，它们得先迁到 SharedCatalog 存储模型。
- **架构选择的长期含义**：如果 ClickHouse 这类按持续吞吐受益的列式引擎在 ARM 上稳定占优，那「按 vCPU 计价」的云账单模型与「物理核心持续算力」之间的错配，会继续推动分析型工作负载向 1:1 核心映射的实例族迁移。
