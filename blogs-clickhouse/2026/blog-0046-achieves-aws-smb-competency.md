# ClickHouse 获得 AWS 中小企业（SMB）能力认证

> 原文标题：ClickHouse achieves AWS Small and Medium Business Competency
> 原文链接：https://clickhouse.com/blog/achieves-aws-smb-competency
> 发布日期：2026-07-23

---

## 核心要点

- ClickHouse 通过 **AWS Small and Medium Business (SMB) Competency** 认证；AWS 对 SMB 的定义是年化营收低于 **1 亿美元**的公司。
- 门槛是硬的：合作伙伴必须在自家 AWS 托管的 SaaS 产品上拥有超过 **100 家**活跃 SMB 客户的持续基数。
- SMB 分析需求几乎都从同一个剧本开始——PostgreSQL 起步、业务增长、当初毫秒返回的查询变成分钟级。
- ClickPipes 通过 CDC 在几次点击内复制 PostgreSQL 数据；计算与计算分离让写入与面向客户的查询在共享存储上互不干扰。
- SewerAI 用可刷新物化视图把 **40 多张表**join 成一张数千亿行的宽表，数据量翻三倍、读写操作增长 **10 倍**，计算用量却持平。
- m3ter 要求「不预聚合地存全部原始用量事件」，在 ClickHouse Cloud 上查询均值 **低于 100 ms**、压缩率 **11.4 倍**、评分负载的数据库成本降约 **85%**。

## 导读

这篇文章回答的是「小团队遇到大数据问题时该选什么」——答案不是更强的手工调优，而是把运维负担外包出去。它先讲清 SMB 的三条常见出路（招数据工程团队、预聚合、自建分析集群）为什么都不划算，再逐一对应 ClickHouse Cloud 的设计：全托管、CDC 复制、计算隔离、Marketplace 采购。后面六个客户案例分别给出量级：从每天 500 GB 原始数据到 1770 亿行主表，读完你能判断自己的数据体量落在哪一档，以及哪一步最该先做。

---

我们很高兴宣布：ClickHouse 已获得 **AWS Small and Medium Business (SMB) Competency** 认证。

这项认定授予那些技术专长经过验证、并在服务中小企业方面有客户成功案例支撑的 AWS Partner。AWS 对中小企业的定义是年化营收低于 **1 亿美元**的公司。合作伙伴必须证明其 AWS 托管 SaaS 产品上拥有超过 **100 家**活跃 SMB 客户的持续基数。

拿到它意味着 AWS 审查了我们的生产架构、安全与运维实践，以及客户成果；它也反映了我们与那些用精简团队、在 ClickHouse Cloud 上打出远超自身体量成绩的客户所做的工作。

## 应对 SMB 数据的独特要求

几乎每个 SMB 的分析故事都这样开头：产品在 PostgreSQL 上上线，业务增长，而上线时毫秒返回的分析查询现在要跑几分钟。通常的解法对小公司都不适用：招一支数据工程团队太贵；预聚合会丢掉业务以后会想要的原始数据；自建分析集群只是把一种运维负担换成另一种。

ClickHouse Cloud 就是为处于这个位置的团队准备的。它是全托管服务，没有数据库要安装、打补丁或做容量规划；[ClickPipes](https://clickhouse.com/cloud/clickpipes) 通过变更数据捕获（CDC）几次点击就能复制 PostgreSQL 数据，于是业务库继续做它该做的事，分析搬到为分析而设计的引擎上。[计算与计算分离](https://clickhouse.com/docs/cloud/reference/warehouses) 在共享存储上把写入与面向客户的查询隔离开，每种负载只为它实际使用的部分付费。定价从 300 美元免费试用开始，之后按量付费。采购可以走 [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-p4gwofrqpkltu)，SMB 可以用上已有的 AWS 承诺额度并保持账单统一，等数字确实划算时再转成承诺合同。而对于宁愿只运营一个平台而不是两个的团队，ClickHouse Cloud 还提供由 ClickHouse 托管的 Postgres——于是开启整个故事的事务数据库和把它撑起来的分析引擎并排运行，CDC 内置。

> 💡 **译注**：「由 ClickHouse 托管的 Postgres」这个选项容易被忽略，但它改变的其实是架构师的选择顺序。传统做法是「先选事务库，再想办法把数据搬出去」，两边各自扩容、各自备份、各自打补丁；把两者放在同一平台后，扩容与账单是同一份，CDC 也不再是自己维护的一条管道。对小团队来说，省下的不是钱，而是「多一个需要值班的系统」这件事。

---

## 立即开始

想看看 ClickHouse 在你自己数据上的表现？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1383-get-started-today-sign-up&utm_blogctaid=1383)

---

## 从下水管道到新闻通讯的客户成功

[SewerAI](https://clickhouse.com/blog/sewerai-sewer-management-at-scale) 用计算机视觉为城市、水务公司和工程公司检测下水道与雨水管巡检影像中的缺陷。它的分析跑在 ClickHouse Cloud 上，由 ClickPipes 通过变更数据捕获复制 Amazon RDS for PostgreSQL，再用可刷新物化视图（refreshable materialized view）把 40 多张表 join 成一张数千亿行的反规范化表。过去在 Postgres 上要几分钟的市政查询，现在几秒返回；当数据量翻三倍、读写操作在三个月内增长十倍时，计算用量却保持持平。「我们不再有失败的更新了。正因为如此，我们也没有积压。分析是最新的，客户是满意的。」SewerAI 高级软件工程师 Sabrina Kell 说。

[Rapid Delivery Analytics](https://clickhouse.com/blog/rda-tracks-real-time-cpg-performance-with-clickhouse) 是一个面向即时零售的数字货架分析平台，不到 25 人的团队为 PepsiCo、Unilever 这类 CPG 品牌服务，覆盖 100 多个国家的 40 多个配送应用。AWS 上的 ClickHouse Cloud 每天摄取超过 500 GB 原始数据，搜索查询在 1 秒内返回，跨数十亿行的每日聚合在 1 小时内完成。「ClickHouse Cloud 是我们方案的核心。它给了你那种只有更大、更有名的公司才拿得出来的能力和基础设施，同时又让我们保持精简。」联合创始人兼 CEO Andrey Dyatlov 说。

[m3ter](https://clickhouse.com/blog/why-m3ter-clickhouse-cloud) 是用量计费平台，它有一个多数数据库满足不了的要求：不预聚合地存储每一条原始用量事件，因为客户会在计费周期中途改价格并重新计算账单，然后还要把每月数亿条事件聚合得足够快，以支撑准实时的发票。在 ClickHouse Cloud 上，查询均值低于 **100 ms**，压缩率达到 **11.4 倍**，评分负载的数据库成本相比上一套方案下降约 **85%**。存储卸载到 Amazon S3，AWS PrivateLink 让账单数据不出公网，整套部署通过 AWS Marketplace 采购。

[beehiiv](https://clickhouse.com/blog/data-hive-the-story-of-beehiivs-journey-from-postgres-to-clickhouse) 是每月发送数十亿封邮件的新闻通讯平台，当团队花在救扩容火情上的时间超过做功能的时间时，它把分析从 PostgreSQL 上迁了出来。Amazon MSK 现在把每一次发送、打开、点击和 Web 会话流进 ClickHouse Cloud，同时由 Postgres CDC ClickPipes 同步运营侧上下文。过去要在群发邮件后等上几小时的发布方，现在几秒就能看到表现数据，查询延迟中位数是 **22 ms**，主分析表已经增长到超过 **1770 亿行**。

这个模式在整个 SMB 客户群里反复出现。[Padlet](https://clickhouse.com/blog/padlet) 在 ClickHouse Cloud 上一个月摄入了近 **80 亿**条课堂事件，延迟中位数 **45 ms**。[Mintlify](https://clickhouse.com/blog/mintlify) 用 ClickHouse Cloud 替换了 PostHog，把看板加载时间压到 1 秒以内、成本降低 **60%**，并估计 NPS 提升了 **30%**。更多案例见我们的 [AWS 用户故事](https://clickhouse.com/user-stories?cloudProvider=aws)。

## 展望

SMB 采用 AI 的速度快于他们招数据团队的速度，而这两件事只有在数据层撑得住时才能一起成立。我们会持续在这里投入，从 ClickPipes、Postgres CDC 摄取，到让 AI agent 直接查询业务数据的 [ClickHouse MCP server](https://clickhouse.com/ai)——全部在一个从 300 美元额度起步、增长到承诺合同都不需要重新平台化的服务上。如果你是在 AWS 上带着大数据问题的小团队，我们很乐意与你合作。

现在就[开始使用](https://clickhouse.cloud/signUp?loc=blog-cta-footer&utm_source=clickhouse&utm_medium=web&utm_campaign=blog) ClickHouse Cloud，并获得 300 美元额度。30 天试用结束后，可以继续使用按量付费方案，或[联系我们](https://clickhouse.com/company/contact?loc=blog-cta-footer)了解基于用量的折扣。详情见[定价页](https://clickhouse.com/pricing?loc=blog-cta-header)。

## 总结

- **SMB 的真实瓶颈不是查询速度，是「没人可养」**：三条常见出路（招团队、预聚合、自建集群）都在消耗本来就不多的人力，托管服务换掉的正是这部分。
- **CDC 是这套方案的关键接缝**：Postgres 继续承担事务，ClickPipes 负责把变更搬过去，业务不用在「迁库」和「保留原库」之间做一次性抉择。
- **「不预聚合」是可以负担的**：m3ter 的案例说明原始事件全留存与 100 ms 级查询并不冲突，代价被压缩率（11.4 倍）和对象存储吸收掉了。
- **计算与计算分离在 SMB 里同样重要**：SewerAI 的数据量翻三倍、读写增长十倍而计算用量持平，靠的是隔离而不是扩容。
- **适用边界**：这是认证公告加案例集，不含迁移步骤、调优参数与成本明细；真正的选型判断应落在自己的数据量级与查询形态上。
- 一句话概括：小团队该买的不是一个更快的数据库，而是一个不用自己值夜班的数据层。
