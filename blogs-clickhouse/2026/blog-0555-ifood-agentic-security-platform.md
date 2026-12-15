# iFood 如何基于 ClickHouse Cloud 构建 Agent 化安全平台

> 原文标题：How iFood built its agentic security platform on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/ifood-agentic-security-platform
> 发布日期：2026-09-25
> 原文作者：ClickHouse

---

## 核心要点

- iFood 把 ClickHouse 作为自建安全平台的底座，支撑所有业务部门的安全检测、调查与长期日志留存。
- 安全团队原先建在公司自管的 Lakehouse 上，但平台超过 130 TB 后扩容成本成为天花板，查询超时被一路压到 10 分钟。
- 用一个月真实生产数据做 POC 后，ClickHouse Cloud 带来 **9–16 倍**查询提速、成本降到原方案的 **40–50%**，数据新鲜度从小时级批处理变成近实时。
- 端到端日志链路为 S3 → ClickPipes → ClickHouse，落地新鲜度 **2–10 分钟**；需要亚分钟级时可换用 Kafka。
- Agent 化威胁狩猎把原来分析师一周的工作压到约 **2 小时**：并行起 5 个子 agent，单次狩猎扫描 50 TB 以上数据（仅 EDR 日志每天就产出 1.6 TB 原始数据）。

## 导读

这是一篇客户案例，讲拉丁美洲最大外卖平台 iFood 的安全团队为什么把自建安全平台从公司自管的 Lakehouse 迁到 ClickHouse Cloud。文章回答的问题是：当一个安全运营中心（CSIRT）要留存 6 到 12 个月、每天新增 TB 级日志、还要在事故发生时几分钟内翻历史，什么样的引擎才撑得住成本与延迟的双重约束。结论是自建 + ClickHouse：POC 拿到 9–16 倍提速与减半成本，随后解锁了此前根本做不到的 agent 化威胁狩猎——多个 AI 子 agent 并行扫几十 TB 日志。读完能拿到的是这套平台的分层架构、POC 方法，以及 agent 化狩猎在真实数据量下的具体参数。

---

[iFood](https://www.ifood.com.br/) 是拉丁美洲领先的外卖平台。公司成立于 2011 年，在巴西外卖市场占有超过 80% 的份额，并已拓展到生鲜杂货、药房、宠物用品、金融服务等领域。

Jesus Santos 负责公司的安全事件响应团队，隶属于一个约 100 人的网络安全组织，服务所有业务部门。

我们和 Jesus 聊了聊 iFood 的 ClickHouse 之旅。他们自管的 Lakehouse 平台仍然是 iFood 的数据底座，但安全事件响应团队在 ClickHouse 里找到了一个能融入该架构、并满足自身要求的引擎：高吞吐日志接入、长期留存，以及最重要的——能快速访问数据，以便迅速响应安全事件。

下面就是为什么基于 AWS 的 ClickHouse Cloud 是正确的选择：它在大规模下提供了所需的性能与成本效率，并解锁了此前不可能实现的 agent 化威胁狩猎工作流。

## 撞上成本天花板

iFood 的网络安全团队成立时，没有采购打包的 SIEM 产品，而是围绕公司已经在用的自管 Lakehouse 自建了一套。

Jesus 解释说，问题在于 iFood 的安全工作对日志量、留存时长要求都很高，而且事故进行中需要能快速拉取数月历史。当运营规模超过 130 TB 之后，满足这些需求的扩容成本变得很高。

为了控制开支，公司管理层与平台管理员引入了查询超时，先把查询限制在 20 分钟，后来又压到 10 分钟。对 Jesus 的团队来说，构建新检测规则往往需要扫描三到六个月的日志，这些超时让工作几乎无法开展。「随着 iFood 规模和体量增长，我们根本没法在这些参数下干活，」他说。

预算约束还带来了额外限制。「在既定的支出上限内，我们能创建的告警数量是受限的，」Jesus 说。「所以我们的目标被卡住了，卡住我们的是平台成本。」

他们需要的，是一个能满足安全团队要求、成本不再是天花板的平台。「这就是 ClickHouse 进来的地方，」他说。

## 用 ClickHouse Cloud 做到更便宜也更快

ClickHouse 对 iFood 并不陌生，团队此前就用开源版 ClickHouse 拉日志文件做临时查询。

对安全事件响应团队而言，[ClickHouse Cloud](https://clickhouse.com/cloud) 是自然的选择。他们用一个月真实生产数据，在 ClickHouse 和自管 Lakehouse 上各跑了一次 POC。「我们尽量做到公平，给两边相同的 schema、几乎相同的查询，」Jesus 说。

> 「ClickHouse 的性价比是现象级的。我们看到了 9–16 倍的性能提升，而成本只有原方案的一半。」
>
> —— Jesus Santos，iFood 安全事件响应团队负责人

方案确定后，Jesus 和团队开始重建他们的安全工具链，从调度与告警，到去重、关联分析、值班升级。「我们把所有经验教训和踩过的问题都收进来，做了一套更适合我们的工具，」他说。

借助 ClickHouse Cloud，iFood 预计可把成本降低 40% 到 50%，同时获得更快的性能。数据新鲜度也改善了：此前大部分数据是按小时批量进入的，现在接近实时到达，调查因此能快很多。「整套东西跑得更快、更顺，」他说。「我们对现在的结果挺满意。」

## iFood 新的 ClickHouse 架构

在 iFood 的安全平台里，日志来自四面八方：基础设施与文件系统、Kubernetes 工作负载、云管理控制台。「凡是产生我们审计数据的地方，那些数据我们大概都需要，」Jesus 说。这些数据全部落到 AWS S3，再经 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——ClickHouse Cloud 的原生接入层——写入 ClickHouse。最终端到端的新鲜度落在 2 到 10 分钟之间，Jesus 说这已经足够快，为了 ClickPipes 带来的可靠性与易用性，这点延迟是值得的。如果将来确实需要亚分钟级新鲜度，Kafka 仍是备选，ClickPipes 除了 Kafka 还支持许多其他数据源。

![iFood 安全平台的日志接入链路](https://clickhouse.com/uploads/ifood_log_ingestion_pipeline_clickhouse_1_5631097939.jpg)

*iFood 安全平台的日志接入管线架构。*

查询方面，团队全程使用 SQL（这也是当初吸引他们选择 ClickHouse 的原因之一）。在调查侧，分析师习惯了此前自管 Lakehouse 原生的 notebook：调查展开时可以不断追加 cell，并保留「谁在什么时候看了什么」的连续记录。为了保住这个工作流，团队引入了开源 notebook 平台 [Querybook](https://www.querybook.org/)，并在其上自建调查工具，与公司正在向各团队推广的 AI 工作流更紧密地集成。

在 UI 方面，团队正在搭建 [ClickStack](https://clickhouse.com/clickstack)，即 ClickHouse 的可观测性技术栈。Jesus 希望把它作为呈现运维 KPI 的主要入口：产生了多少告警、接入了多少日志、多少转成了调查、多少升级为事故。用他的话说，就是「一块单窗格玻璃」，让任何人都能看到运营状况。

## 用 ClickHouse 与 Langfuse 做 agent 化威胁狩猎

迁移之后，ClickHouse Cloud 已成为 iFood 网络安全团队做 AI 工作的中心。用 Jesus 的话说：「ClickHouse 是我们整个 CSIRT 的 AI 战略核心。」

最典型的例子是 agent 化威胁狩猎。过去六个月里，团队构建了自动执行威胁狩猎的工具。分析师提出一个假设（例如「我们在 AWS 基础设施侧是否已被攻陷？」），AI agent 便在日志中横扫，以确认或排除它。原本需要分析师约一周的工作，现在大约两小时就能完成。

Jesus 提到，仅端点检测与响应（EDR）日志每天就产生 1.6 TB 原始数据。一次狩猎通常要看一个月以上的数据，也就是单次 50 TB 以上。目标留存期是 6 个月到 1 年，而这只有在 ClickHouse 上才可能。

在狩猎的早期阶段，团队会生成 10 到 15 个假设，并并行调查其中几个。他们同时起 5 个子 agent，每个 agent 跑自己的查询。因为 ClickHouse 的查询又快又省，这些 agent 可以自由迭代，产出更好的结果。早期测试结果令人期待：过去需要分析师整整一周手工完成的狩猎，现在由跑在 ClickHouse 上的 AI agent 工作流在约两小时内完成。

> 「把安全数据放在 ClickHouse 里，我们的 agent 能调用数月的历史上下文；又因为查询足够快，它们可以大规模地快速验证多个假设。」
>
> —— Jesus Santos，iFood 安全事件响应团队负责人

为了理解 agent 在做什么、并调优它们以更好地狩猎，团队使用了 [Langfuse](https://langfuse.com/)——这个开源 AI 可观测性与评估平台已被 [ClickHouse 于 2026 年收购](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)——来观察每次分析在哪里成功、哪里不足，并据此调整 agent。「Langfuse 对我们很重要，它能让我们细致地看到分析侧发生了什么，以及如何把 agent 调得更好，」Jesus 说。其采用范围早已超出安全团队：iFood 已培训 500 多人使用 Langfuse 做 agent 遥测与分析。

> 💡 **译注**：为什么「agent 化狩猎」必须建立在快查询上？因为 agent 的本质是「试错循环」——生成假设、写查询、看结果、修正假设。这个循环的成本等于「单次查询延迟 × 迭代次数 × 并行分支数」。旧平台上一次查询要跑十几分钟、还可能被 10 分钟超时掐断，一次狩猎只能试一两次；换成秒级返回后，同样是两小时，agent 能跑完过去一周的迭代量。**决策质量的上限，是被单次查询延迟决定的**——这才是 9–16 倍提速真正的意义，而不是「同样的报表跑得更快」。

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2302-get-started-today-sign-up&utm_blogctaid=2302)

---

## 更快的检测，以及一个正在扩散的平台

对 Jesus 的团队来说，ClickHouse 的影响直接体现在平均检测时间（MTTD）这类 KPI 上。「过去每小时最多只能跑一次的告警，现在平均每 10 分钟就能跑一次。之所以能做到，是因为单次告警执行只要几秒，」他说。得益于更新的数据和更快的查询，平均响应时间（MTTR）也在改善。

往前看，团队计划把 CDN 与 API 日志从 OpenSearch 迁到 ClickHouse，把留存期从 7 天延长到 6 个月，成本还只有原来的四分之一。「等 API 日志迁完，我们就能做以前不敢想的分析，」Jesus 说。他指出，事故的根因往往追溯到一周以前，团队确实遇到过可疑行为在被拉进来之前一个月甚至更早就已开始的情况。目标是捕获打到 iFood 应用上的每一个请求。

在 Jesus 看来，「我们在这里做到的事，展示了 ClickHouse 有朝一日能给整个公司带来的潜力、节省和性能。」

## 总结

- **成本天花板才是迁移动因**：130 TB 之后，自管 Lakehouse 的扩容成本逼出了 20 分钟 → 10 分钟 → 无路可走的查询超时，安全团队连「扫三个月日志建检测」都做不到。换引擎先解决的是预算约束，其次才是速度。
- **POC 方法值得抄**：同一份 schema、几乎相同的查询、一个月真实生产数据，两边各跑一遍——这样得到的 9–16 倍与减半成本才站得住。
- **架构选择很朴素**：日志统一落 S3，由 ClickPipes 灌入 ClickHouse，端到端 2–10 分钟新鲜度。作者明确说了不追亚分钟级，因为对安全场景「够用」，可靠性和易用性更值钱；真要亚分钟再上 Kafka。
- **自建而非买 SIEM**：从调度、告警、去重、关联到值班升级全部自研，代价是工程量，回报是能按自己的数据模型和安全语义定制。
- **agent 化是规模效应的产物**：5 个并行子 agent、单次 50 TB、EDR 每天 1.6 TB——这些数字只有配上秒级查询才成立，否则并行的成本会直接超预算。
- **下一步仍是降本增效**：CDN 与 API 日志从 OpenSearch 迁出，7 天变 6 个月、成本降到四分之一，说明这套架构的复用空间还很大。
