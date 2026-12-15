# ClickHouse 获得 AWS Retail Competency 零售行业能力认证

> 原文标题：ClickHouse achieves AWS Retail Competency
> 原文链接：https://clickhouse.com/blog/achieves-aws-retail-competency
> 发布日期：2026-06-12

---

## 核心要点

- ClickHouse 在 **Advanced Data Insights** 类别通过了 **AWS Retail Competency**，成为少数被 AWS 认定具备零售实时分析专长的合作伙伴之一。
- 认证不是自我声明：AWS 审了生产架构、安全与运维实践、客户实际成果三样东西。
- 零售负载的共性是高吞吐、高基数、高并发，且新鲜度是硬指标——列存压缩、并行查询引擎、ClickPipes 持续摄取、计算与计算分离，正是为这组约束准备的。
- Mercado Libre 每天摄取约 **90 TB** 新数据，追踪查询从 **15–20 分钟**降到约 **2 秒**。
- Picnic 在 ClickHouse Cloud 上跑着**数千个** Grafana 视图，数据模型全部用 dbt 以代码管理；Datavations 云支出降到原来的 **1/15**，处理速度提升 **18 倍**。
- 下一阶段投入指向 ClickPipes、Postgres CDC 与 ClickHouse MCP server——让 AI agent 直接查零售数据。

## 导读

零售的数据窗口极窄：一小时前的库存数字到午饭时就已经错了，促销要跟着需求走，Black Friday 又把流量峰值压在「仪表盘最不能慢」的那一刻。这篇公告说明 ClickHouse 为什么能通过 AWS 的零售行业认证——不是讲功能清单，而是把零售负载的四个硬约束（高吞吐、高基数、高并发、强新鲜度）对上引擎的四个设计选择。文中列了 Mercado Libre、Picnic、Datavations、RDA 等一串真实数字，可以直接当作「这套组合在什么量级上被验证过」的参照。

---

ClickHouse 已获得 **AWS Retail Competency** 认证，跻身少数被 AWS 认可、在零售实时分析领域具备深厚专长的 AWS Partner 之列。

我们很高兴宣布：ClickHouse 在 **Advanced Data Insights** 类别中通过了 **AWS Retail Competency**。

这项认定授予那些技术专长经过验证、并有客户成功案例支撑的 AWS Partner，帮助零售商打通数据孤岛，把实时运营数据变成决策。

拿到它意味着 AWS 审查了我们的生产架构、安全与运维实践，以及客户成果；它也反映了我们与一批运行在 AWS 上的大型零售商、市场平台和电商平台所做的工作。

## 应对零售数据的独特要求

一小时前还准确的库存状态，到午饭时就已经错了；价格和促销必须跟着需求的迁移走；一条横跨数千家门店、数百万 SKU 的供应链，其变化速度超过任何夜间批处理能吸收的上限。个性化与零售媒体进一步压缩了时间窗口，因为真正有意义的信号是顾客 30 秒前做了什么。日历又把这切叠加了一层：Black Friday 和年末高峰会恰好在「仪表盘变慢代价最大」的那一刻把流量翻倍。

底下这层负载是高吞吐、高基数、高并发的，并且把新鲜度当作硬性要求——这正是 ClickHouse 天生要处理的负载。带强压缩的列式存储让完整事件历史变得可负担，并行查询引擎在数千并发用户下仍返回亚秒级答案，[ClickPipes](https://clickhouse.com/cloud/clickpipes) 从 Kafka 和 Amazon S3 持续流式摄入数据，[计算与计算分离](https://clickhouse.com/docs/cloud/reference/warehouses) 则让写入不会拖慢采购、运营和顾客所依赖的那些查询。在 AWS 上，这一切都跑在私有网络、多区域部署和 AWS Marketplace 计费之下。

> 💡 **译注**：这里说的「计算与计算分离」（compute-compute separation）值得单独理解一下：ClickHouse Cloud 把存储放在共享对象存储上，读写各自起独立的计算组。好处不是「弹性」这种空话，而是**隔离**——批量导入时那几千个 part 的合并、排序、去重开销被关在自己的计算组里，不会去抢查询组的 CPU 和内存。零售场景里这几乎是必需品：大促当天既有成倍增长的埋点写入，又有运营实时盯的看板，两者必须互不干扰地各自伸缩。

---

## 立即开始

想看看 ClickHouse 在你自己数据上的表现？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-883-get-started-today-sign-up&utm_blogctaid=883)

---

## 从市场平台到履约中心的客户成功

[Mercado Libre](https://clickhouse.com/videos/mercado-libre-meetup) 是拉丁美洲最大的电商与金融科技公司，运行着超过 35,000 个微服务，每秒处理逾 1,500 万次请求。它跑在 ClickHouse Cloud 上的可观测性事件平台，为支付、物流这类关键业务流采集了 **100%** 的 trace，每天摄取大约 **90 TB** 新数据；过去要 15 到 20 分钟的 trace 查询，现在约 **2 秒**返回。

[Picnic](https://clickhouse.com/blog/picnic-real-time-analytics) 是一家把自己描述为「一百万个小超市，每位顾客一个」的在线生鲜零售商，通过跑在 ClickHouse Cloud 上的实时洞察平台，让 20 多个高度自动化的履约中心按班次看清订单、库存与人力状况。分析师和现场团队自己搭仪表盘，生产环境里有数千个 Grafana 视图，每个数据模型都在 dbt 里以代码管理。「ClickHouse 非常好运维、非常划算，用 ClickHouse Cloud 扩容真的很简单。我们很满意。」Picnic 软件工程师 Max Sumrall 说。

AWS 上一些最大的零售平台在幕后跑着 ClickHouse。某大型直播购物市场通过 ClickPipes 从 Kafka 摄取 PB 级事件流，峰值时每小时服务超过 50 万次查询，计算与计算分离让运营看板在 Black Friday 期间依然流畅。某全球最大时尚零售商之一把 ClickHouse Cloud 部署在两个欧盟区域——爱尔兰跑运营分析，法兰克福跑财务报表——既满足数据驻留要求，又在其多品牌组合的持续写入之外隔离出高并发 BI。

零售智能服务商也在 ClickHouse 上构建自己的产品。[Datavations](https://clickhouse.com/blog/18x-faster-15x-cheaper-datavations-clickhouse-story) 为家装行业提供市场情报，它在 ClickHouse Cloud 上重建了数据管道。「我们看到云支出降到了原来的 1/15，处理速度提升 18 倍，分析师效率提升 5 倍。」联合创始人兼工程负责人 Jacob Lucas 说。[Rapid Delivery Analytics](https://clickhouse.com/blog/rda-tracks-real-time-cpg-performance-with-clickhouse) 为 PepsiCo、Unilever 这类 CPG 品牌追踪 100 多个国家、40 多个即时配送应用上的数字货架表现，在 AWS 上的 ClickHouse Cloud 中每天摄取超过 **500 GB** 原始数据。「ClickHouse Cloud 是我们方案的核心。它给了你那种只有更大、更有名的公司才拿得出来的能力和基础设施，同时又让我们保持精简。」联合创始人兼 CEO Andrey Dyatlov 说。

电商团队则按可衡量的价值来选择 ClickHouse。[Adevinta](https://clickhouse.com/blog/serving-real-time-analytics-across-marketplaces-at-adevinta) 为面向卖家的分析看板对托管云数据库做了基准测试，发现在所测负载上，替代方案分别贵出 **2 倍**和 **6 倍**，于是 ClickHouse Cloud 成为其各市场平台的选择。Minted 在 ClickHouse Cloud 上监控数百万个实时 Web 性能数据点，以保证电商体验足够快。[Artly](https://clickhouse.com/blog/artly-clickhouse-barista) 把机器人咖啡师车队的遥测跑在 ClickHouse 上，每台机器人有数百个指标输入饮品质量与运营判断。[AMP](https://clickhouse.com/blog/amp-clickhouse-oss-to-clickhouse-cloud) 则把数千家 Shopify 店铺的事件经 Amazon EventBridge 和 Kinesis Data Firehose 流进 ClickHouse Cloud，为商家报表提供支撑。更多案例见我们的[零售与电商用户故事](https://clickhouse.com/user-stories?vertical=3&cloudProvider=aws)。

## 展望

零售正在进入 agent 时代：需求预测、动态定价、AI 购物助手，其效果上限都取决于底层数据有多新鲜。我们会持续在这里投入，从 ClickPipes、Postgres CDC 摄取，到让 AI agent 直接查询零售数据的 [ClickHouse MCP server](https://clickhouse.com/ai)。如果你正在 AWS 上构建零售分析，并想从批量报表转向实时决策，我们很乐意与你合作。

现在就[开始使用](https://clickhouse.cloud/signUp?loc=blog-cta-footer&utm_source=clickhouse&utm_medium=web&utm_campaign=blog) ClickHouse Cloud，并获得 300 美元额度。30 天试用结束后，可以继续使用按量付费方案，或[联系我们](https://clickhouse.com/company/contact?loc=blog-cta-footer)了解基于用量的折扣。详情见[定价页](https://clickhouse.com/pricing?loc=blog-cta-header)。

## 总结

- **认证考的是「跑过生产」，不是功能表**：AWS 看生产架构、安全与运维实践、客户成果三样，所以这类公告里的客户数字比技术描述更有信息量。
- **零售负载的四个约束决定了技术选型**：高吞吐（PB 级事件流）、高基数（actor/SKU 维度）、高并发（数千用户同时查询）、强新鲜度（秒级可见）。列存压缩、并行查询、ClickPipes 持续摄取分别对应前三个，计算与计算分离对应「写入不拖慢查询」这个交叉约束。
- **数字可以作为量级参照**：90 TB/天摄取、35,000 微服务、50 万查询/小时、500 GB/天、177 亿行级表——判断自己的负载是否需要这套架构时，可以直接对标。
- **适用边界**：这是一篇公告，不涉及迁移方法、成本模型细节或与其他引擎的对比；想评估是否该迁，应看它引用的那些用户故事。
- **方向性信号**：ClickPipes + Postgres CDC + MCP server 的组合说明官方把「让 agent 查实时数据」当作下一阶段的主线，而不是把 BI 看板当作终点。
