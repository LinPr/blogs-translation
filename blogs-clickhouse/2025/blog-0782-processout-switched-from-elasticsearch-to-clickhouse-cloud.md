# 数十亿笔交易、成本降低三分之二：ProcessOut 为什么从 Elasticsearch 迁到 ClickHouse Cloud

> 原文标题：Billions of transactions, two-thirds lower cost: Why ProcessOut switched from Elasticsearch to ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/processout-switched-from-elasticsearch-to-clickhouse-cloud
> 发布日期：2025-09-29

---

## 核心要点

- ProcessOut 用 ClickHouse Cloud 替换了原来的 Elasticsearch 分析层，分析成本下降**三分之二**，目前存储约 **35 TB** 支付数据，年覆盖数十亿笔交易。
- 端到端延迟从「cron 任务可能落后几分钟」降到约 **2 秒**，这是让团队敢于收紧需求的关键变化。
- 选型时最硬的一条约束是「低维护」：2023 年重建启动时项目只有一名后端工程师，短名单上的 Apache Pinot、Apache Druid 因为是自运维方案被排除。
- 计算与存储分离（数据落在 S3）让成本可预期，Josh 的原话是「不担心成本增长」，这比单纯的单位价格更重要。
- 因为 ClickHouse 只用 SQL，「加字段」和「建新模型」从没人愿意碰的高风险操作，变成了可以随时做的日常动作。
- 下一步是把 refreshable materialized views 用起来，用 ClickHouse 内部的异步转换替代外部编排系统。

## 导读

这是一篇客户访谈：一家支付编排平台在规模上来之后，发现 Elasticsearch 既贵又难改，于是把整个分析层重建成 ClickHouse Cloud。文章值得读的地方不在于「迁移成功了」，而在于它把决策过程讲得很具体——为什么排除自运维的 Pinot/Druid、为什么「计算存储分离」比单价更能稳定成本、为什么 SQL 这种「没技术含量」的选择反而释放了团队产能。读者能从中拿到一套可复用的判断标准：当团队只有一两个人时，维护成本和变更成本要怎么计入技术选型。

---

对大多数公司来说，支付就像水管——必需、不透明，而且经常是挫败感的来源。[ProcessOut](https://www.processout.com/) 的团队不这么看。他们用支付编排平台，致力于把支付变成业务增长的超级能力。

「我们热衷于帮助品牌优化支付流程，并借助支付实现最大胆的业务抱负。」公司 CMO Maaike Bosch 说。

ProcessOut 成立于 2015 年，提供五项核心能力——智能路由、监控（分析）、支付保险库方案、支付方式管理、资金对账——让商户能够灵活对接多家支付服务提供商（PSP）、进入新市场、提升表现，同时不背上技术债。

数据在其中占很大比重。商户用 ProcessOut 不只是处理交易，还要实时看到正在发生什么、比较各渠道的授权率、发现异常、对照匿名化的行业数据做基准比较，以及导出原始事件做更深层的分析。这一切的底座是 [ClickHouse Cloud](https://clickhouse.com/cloud)，从实时看板和自助式分析，到驱动新功能的内部实验，都跑在它上面。

我们和 Maaike 以及软件工程师 Josh Thomas 聊了聊：为什么决定替换掉基于 Elasticsearch 的数据架构、怎么落到 ClickHouse Cloud，以及目前的效果。

## Elasticsearch 不够用了

Josh 于 2022 年 1 月加入 ProcessOut，当时公司被收购已有两年。他最早的任务之一，是想办法从平台数据里榨出更多价值。「作为一个支付编排平台，我们一直在找在 PSP 之上叠加价值的办法，」他说，「而实现这一点的很大一部分靠数据。」

当时 ProcessOut 的分析层跑在 Elasticsearch 上。「它稳定运行了很久，」Josh 说，「但随着我们规模变大，无论是改东西还是扩基础设施，在钱和时间上都变得非常贵。」他解释说，再加上 Elasticsearch 的分片模型，根本没有「多砸钱」就能解决问题的简单路径。

这些限制反而成了一件更大的事的催化剂：彻底重建 ProcessOut 的数据架构。目标是让技术栈现代化、加快开发速度，并让新组建的跨职能数据团队有更容易做实验的工具。

「我们意识到，如果想要更现代的数据架构、更快的构建数据产品的方式，就得换一个存数据的方案。」Josh 说。

![po_1.png](https://cms.clickhouse-dev.com:1337/uploads/po_1_0198d16e0d.png)

## 选择 ClickHouse Cloud

2023 年重建启动时，Josh 是项目里唯一的后端工程师。这让一条需求变得不可谈判：低维护。「从一开始，新数据库就必须简单好跑，」他说，「我要尽可能少的东西可能出错。」

他们最初的短名单里有 Apache Pinot 和 Apache Druid，但用 Josh 的话说，「我们很快意识到我们肯定要托管方案。」他们看过 Tinybird 以及其他托管 ClickHouse 服务，最后选了 ClickHouse 官方的托管服务 [ClickHouse Cloud](https://clickhouse.com/cloud)。

从一开始吸引他们的就是 ClickHouse 的简单。Josh 解释说，它的[单二进制部署](https://clickhouse.com/docs/integrations/data-formats/binary-native)让原型验证变得很容易。他回忆起拉起 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 的那一刻，是「一个很酷的瞬间……你能很快摸清这个引擎的脾气。上手非常容易，用起来也很直觉。」

除了低维护，团队的需求还包括速度、可扩展性、易用的数据摄取，以及能快速做实验。成本效率同样排在前面，而 ClickHouse Cloud 的[计算存储分离](https://clickhouse.com/docs/guides/separation-storage-compute)（数据存在 S3 上）是很大一个加分项。「这让它比把数据存在磁盘上要经济得多。」Josh 说。

> 💡 **译注**：对时序/日志类分析负载来说，数据量增长往往远快于查询算力的增长。存算一体架构下，为了多存一倍数据，通常得连带升级实例规格，缩放是「捆绑」的；存算分离之后存储和计算各自独立计费与伸缩，闲时可以把计算缩到很小、冷数据仍留在 S3 上。这才是「成本可预期」的真正来源——不是单位存储便宜，而是缩放粒度变细了。

从 Elasticsearch 过来，Josh 还觉得 [ClickHouse 用 SQL](https://clickhouse.com/docs/sql-reference)这一点很「清爽」。「你真的不需要再会别的。任何人都很容易上手。」

另外，虽然 ClickHouse Cloud 在 2022 年 12 月才刚 GA，但 Josh 很受鼓舞地看到，这个开源项目的许多顶级贡献者就在 ClickHouse 工作。「这看起来就是一家配置齐全的公司。」他说。

## 速度、规模，以及省下三分之二的成本

今天，ClickHouse Cloud 存储着 ProcessOut 大约 35 TB 的支付数据。Josh 其实愣了一下才去查这个总数，因为他平时不太想这件事。「数据放在 S3 上的好处就在这儿，」他说，「我不会因为成本增长而神经紧张。」这份存储覆盖了每年数十亿笔交易，如果把批量写入算进去，事件数量还要多得多。

新架构最明显的好处之一就是成本效率。用 ClickHouse Cloud 替换 Elasticsearch 之后，ProcessOut 的分析成本下降了三分之二。

性能也是一次大跃升。以前 Elasticsearch 依赖一个 cron 任务，可能落后好几分钟；现在交易进入 ClickHouse 的端到端延迟大约是两秒。「一旦意识到在 ClickHouse 里 upsert 数据有多快，我们的需求就开始变得更严，因为我们知道大概还能再往前推。」Josh 说。

在内部，ClickHouse 支撑着 ProcessOut 日常大量用于提升商户支付表现的工作。其中很多分析仍然是靠临时查询手工完成的，Josh 认为 ClickHouse「非常适合」这种用法。团队还会用 ClickHouse 控制台直接查看数据，让排查、验证和迭代新想法都更容易。

这种迭代的轻松感打开了更多实验空间。「以前用 Elasticsearch，任何改动都很痛苦，」Josh 说，「不管是加一个字段还是建一个全新的模型，我们基本都不做，因为没人愿意碰。但 ClickHouse Cloud 就是 SQL，我们可以在实现上很灵活，同时确保满足所有合规要求。」

他补充说，这种敏捷性「提高了我们能下的注的数量」——在构建新工具和新功能时，这是一种乘数效应，最终转化为更好的客户体验。

![po_2.png](https://cms.clickhouse-dev.com:1337/uploads/po_2_cd858bac4d.png)

## 把支付变成超级能力

ProcessOut 已经在探索 ClickHouse 的更多能力，比如 [refreshable materialized views](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)。「能够异步转换数据，而不用在 ClickHouse 之外再引入一套编排系统，这真的很好。」Josh 说。团队是新的跨职能团队，但后端工程师仍然只有一位，所以把复杂度压到最低是关键。「如果某个东西能收敛在 ClickHouse 内部，对我们来说就非常有价值，这也有助于提升团队的整体技能。」

往前看，Josh 把 ClickHouse 视作更丰富分析的基础。团队计划接入「更多数据源」，并用周期性转换把它们关联起来。「这样你本质上就能对自己的支付拿到更多洞察。」而随着 ClickHouse Cloud 承担了规模与运维，团队可以把精力放在构建能力而不是管理基础设施上。

对 ProcessOut 来说，这些洞察正好指向他们使命的核心：简化支付，帮助品牌把支付变成增长引擎。用 Maaike 的话说，「支付不一定要复杂——它其实可以成为你公司的超级能力。」

想看看 ClickHouse 能如何改变你团队的数据运营？[免费试用 30 天](https://clickhouse.com/cloud)。

## 总结

- **换引擎的触发点往往不是性能极限，而是变更成本。** ProcessOut 在 Elasticsearch 上「加个字段」都要犹豫，是因为改动风险高、周期长；换成 SQL 之后同一件事变成日常动作。评估迁移收益时，应该把「过去一年因为怕出事而放弃的需求」也算进来。
- **只有一名后端工程师时，运维成本会直接决定选型结果。** Pinot 和 Druid 在功能上未必不够，但它们要求团队自己运营分布式系统，这在人力结构上就已经出局。
- **计算存储分离稳定的是成本的「可预期性」，而不只是单价。** 数据落在 S3 上意味着扩容不会同步放大存储开支，Josh「不担心成本增长」这句话背后是财务上的确定性。
- **延迟从分钟级降到秒级会反过来改变需求。** 当 Josh 说「需求开始变严」时，说明性能提升不是终点，而是解锁了新一类产品的起点。
- **把复杂度收敛在数据库内部，对小团队是复利。** refreshable materialized views 这类能力之所以重要，是因为它省掉的不是一次开发，而是长期维护一套外部编排系统的负担。
