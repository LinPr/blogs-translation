# Musinsa 如何用 ClickHouse Cloud 扩展受众引擎，把 TCO 降低 71.4%

> 原文标题：How Musinsa scaled its audience engine with ClickHouse Cloud and reduced TCO by 71.4%
> 原文链接：https://clickhouse.com/blog/musinsa-customer-data-platform
> 发布日期：2026-08-10
> 原文作者：ClickHouse

---

## 核心要点

- 韩国最大时尚平台 **Musinsa** 用 ClickHouse Cloud 支撑其客户数据平台（CDP），面向 **1640 万会员**做受众定向。
- 从自托管 ClickHouse 迁到 ClickHouse Cloud，**存储成本降低 86.5%**，**总拥有成本最多降低 71.4%**。
- 受众引擎的数据是「打散」存储的：1600 多万用户 × 2500 个受众，约 **11 亿**条 cohort-to-user 映射；最坏情况下新增一个受众就要加 **1600 万行**。
- 自托管的症结是 EBS 存储与计算绑在同一节点——加计算顺带买了用不上的存储，增减节点还可能动到数据本身。
- 存储计算分离后按 workload 分配规格，配合 **automatic idling** 与**纵向自动伸缩**，业务查询与批任务不再互相挤占。
- 入库从 **Databricks Auto Loader**（独立 Spark 集群）换成 **ClickPipes**，直接在 ClickHouse Cloud 内完成实时摄取，省下运维开销与 Databricks 费用。

## 导读

这是一篇客户案例，来自 AWS Summit Seoul 2026 上 Musinsa 后端工程师 Byeonggil Park 与数据工程师 Minyoung Choi 的分享。它回答的是一个很典型的规模化问题：当受众引擎的数据量随「用户数 × 受众数」成倍膨胀，而自托管集群把存储与计算锁在一起时，扩容为什么会同时变成成本和风险。结论是把这两层拆开，让每个 workload 拿自己的算力、闲置时自动休眠，再把摄取链路收进 ClickHouse 自己。文中给出的三个数字——86.5%、71.4%、11 亿行映射——足以让正在评估自托管与托管取舍的团队做一次量级判断。

---

## 摘要

- 韩国最大的时尚平台 Musinsa 使用 ClickHouse Cloud 支撑一个客户数据平台（CDP），面向 **1640 万会员**做受众定向。
- 从自托管 ClickHouse 迁移到 ClickHouse Cloud，帮助 Musinsa 把存储成本降低 **86.5%**、总拥有成本最多降低 **71.4%**。
- 以前摄取需要 Databricks Auto Loader 这类额外工具，现在 **ClickPipes** 把实时摄取变得既简单又可扩展。

[Musinsa](https://global.musinsa.com/) 是韩国最大的时尚平台。它 2001 年以线上球鞋社区起步，如今已成长为全功能电商平台，拥有 **1640 万会员**、**720 万月活用户**，以及约 **11000 个**合作品牌。最近它正在向海外扩张，服务已覆盖亚洲、北美与大洋洲的 **13 个国家**。

2025 年 8 月，Musinsa 上线了一个客户数据平台（CDP），收集关于用户的两类数据：他们是谁（例如年龄、性别），以及他们做了什么（例如浏览、加购、购买商品）。营销人员用这些数据按条件把用户归入不同受众（例如「30 多岁的男性」「最近七天弃购的人」），既可以手工划分，也可以让机器学习把一个群体扩展到相似用户，然后通过付费广告、定向推送等渠道触达他们。

2026 年 1 月，Musinsa 用 **MAI** 扩展了 CDP。MAI 是一个 AI 助手，让营销人员用自然语言提问就能即时拿到统计数据。这个 agent 还会展示数据分析所用的方法与口径，因此用户能看到某个数字是怎么算出来的，而不只是拿到那个数字。

在 [AWS Summit Seoul 2026](https://summitseoul.awslivestream.com/sel-prt103-s/live/) 上，后端工程师 Byeonggil Park 与数据工程师 Minyoung Choi 分享了 Musinsa 如何构建 CDP 背后的受众引擎（Audience Engine）、为什么业务增长超出了自托管 ClickHouse 的承受能力，以及迁移到 AWS 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 如何在存储、计算和实时数据管线上同时带来收益。

## 自托管的挑战

Byeonggil 说，受众引擎是「CDP 中最重要的组件」——它接收营销人员输入的条件，返回匹配该条件的用户群体。

为了做到这一点，团队以一种「打散」的格式存储数据：把每个用户映射到他所属于的每个受众，每一对映射占一行。在 Musinsa 的规模下，1600 多万用户与 2500 个受众，加起来大约是 **11 亿**条 cohort-to-user 映射。在最坏的情况下，仅仅新增一个受众就可能意味着新增多达 1600 万行。「因为数据是指数级增长的，」Byeonggil 说，「我们必须考虑如何同时扩展数据和计算资源。」

有一段时间，这种增长跑在自托管 ClickHouse 上，但维持它运行变得越来越难。「用自托管 ClickHouse 时，EBS 存储和计算绑在同一个节点上，这让扩展很困难。」Byeonggil 解释道。由于规格是固定的，重查询会给系统造成压力。「有些时候我们不得不依赖外部的计算资源。」Minyoung 补充说。自托管还意味着单个集群必须同时承担多个 workload；业务逻辑与批处理作业争夺同一份资源，某一处昂贵的查询就可能拖垮其他所有事情。

自托管的运维开销只会让问题更严重。「自己管理 ClickHouse 比预想的更费劲，」Minyoung 说，「在 Musinsa，业务变化非常快，总有很多事情要做，所以很难腾出足够的时间来改进基础设施运维。」

> 💡 **译注**：这里的「11 亿行映射」不是一张静态表，而是一张**会随受众数量线性膨胀**的表——每新增一个受众就多一整个用户群体的行数。真正的麻烦在于这类表的写入与读取高峰并不同步：营销人员白天建受众、夜里跑批出圈，用同一套固定规格的节点同时承接两种形态，任何一侧的尖峰都会变成另一侧的延迟。存储计算分离之所以能省下 71.4%，本质上是因为它把「两种峰值」从「取最大值」改成了「各自按需」。

## Musinsa 为什么选择 ClickHouse Cloud

就在 Musinsa 团队权衡是否以及如何替换自托管环境时，他们得知 [ClickHouse Cloud 已在首尔 region 可用](https://clickhouse.com/docs/cloud/reference/supported-regions)。「这正是我们需要的方案，」Minyoung 说，「我们决定迁到云上。」

Minyoung 列出了决定迁到 ClickHouse Cloud 的三个主要原因。第一是它把迁移风险降到最低。「由于我们本来就在跑自托管环境，大部分现有配置可以保留，」她说，「而且切换到另一个数据库没有学习曲线。」

第二个原因是运维自动化，包括能获得 ClickHouse 解决方案架构师的支持。用 Minyoung 的话说：「管理运维曾经是沉重的负担，但换到托管服务之后，我们把这份负载降下来了。而且只要有问题或疑问就能找到客户支持，这是巨大的优势。」

第三个原因是托管服务解决了自托管的基础设施约束。「托管服务帮我们克服了自托管的那些低效之处，」Minyoung 说，「这让我们能更有效地使用 ClickHouse，更好地适应业务。」

## ClickHouse Cloud 的三大收益

在 AWS Summit Seoul 上，Minyoung 逐条讲了 Musinsa 迁到 [ClickHouse Cloud](https://clickhouse.com/cloud) 之后看到的三个收益，归为三类：存储、计算和实时管线。

## 存储

在自托管 ClickHouse 上，计算和存储是合在一起的，Minyoung 解释说这会带来两个问题。为了获得更多计算而增加节点，同时也增加了团队并不需要的存储，推高了成本。而且由于两者耦合，增删节点可能影响到数据本身，这让变更充满风险。

![](https://clickhouse.com/uploads/musinsa_0_b81279b5d7.jpg)

*自托管 ClickHouse 通过挂载的 EBS 卷把存储绑在每一个节点上。ClickHouse Cloud 把这两层分开，计算节点使用共享的 S3 存储。*

「ClickHouse Cloud 的设计正是为了[把计算层和存储层分开](https://clickhouse.com/docs/guides/separation-storage-compute)从而解决这些缺点，」Minyoung 说，「让你可以使用共享存储，只在需要时连接计算资源，不用的时候再断开。」分层之后，Musinsa 可以可靠地保留更多数据而不必为不需要的计算付费，同时存储独立伸缩。「结果是，我们把原有的数据存储成本降低了 **86.5%**，并且能够存储和利用多得多的数据。」她说。

## 计算

存储计算分离也改变了 Musinsa 运行 workload 的方式。过去一个集群要同时处理所有事情，现在每个 workload 都拿到自己的资源，按需定规格。「按职能拆分计算资源、给每一类分配正确的规格之后，每个任务都独立运行，互不干扰，」Minyoung 说，「结果是我们的服务运行得可靠多了。」

![](https://clickhouse.com/uploads/musinsa_1_fb1e8e703a.jpg)

*每个 workload 都在共享的 Amazon S3 存储之上跑自己的计算，只在需要时活跃。*

另一个优势是 ClickHouse Cloud 的[自动空闲](https://clickhouse.com/docs/cloud/features/autoscaling/idling)（automatic idling）特性：集群不使用时自动进入空闲状态。用 Minyoung 的话说：「这个特性对批处理管线或周期性数据加载尤其有效，因为资源只在需要时使用，其余时间切到空闲模式。」[纵向自动伸缩](https://clickhouse.com/docs/cloud/features/autoscaling/vertical)则相反：当某个查询需要更多内存时抬高资源，用完再缩回去。

这些变化共同重塑了 Musinsa 的计算成本。「通过引入这一计算层，我们把原来的总拥有成本降低了最多 **71.4%**。」Minyoung 说。

## 实时管线

最后一项改进在于数据如何进入 ClickHouse。此前团队依赖 Databricks Auto Loader —— 一个跑在独立 Spark 集群上的外部 stage。借助 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 这个 ClickHouse Cloud 原生的摄取层，他们可以把数据直接集成进 ClickHouse，减少运维开销与 Databricks 成本。

![](https://clickhouse.com/uploads/musinsa_2_cfe8497013.jpg)

*迁移前后对比：跑在外部 Spark 集群上的 Databricks Auto Loader 让位给 ClickPipes，后者直接写入 ClickHouse Cloud，再交给物化视图与存储。*

「ClickPipes 支持从多种来源做实时数据摄取，」Minyoung 说，「只要一份简单配置，就能轻松搭起实时管线，不必折腾手工设置。」

> 随着我们支持的服务越来越多，这种易用性会越来越重要。有了 ClickPipes，我们可以用最小的代价轻松扩展，省下运维成本和整体摄取成本。
>
> —— Minyoung Choi，Musinsa 数据工程师

## 把时间还给真正重要的事

迁到 [ClickHouse Cloud](https://clickhouse.com/cloud) 之后，Musinsa 的存储成本大幅下降，计算按 workload 分配而不是挤在一个过载的集群上，摄取也搬到了 ClickHouse 内部。

「最终，ClickHouse Cloud 的这些改进帮我们用更少的基础设施资源，把精力放在核心业务逻辑上，」Minyoung 说，「通过简化基础设施，我们能专注于开发 CDP 的业务逻辑，把注意力从运维问题转向产品研发。」

对任何正在考虑升级数据库的人，她的建议很明确：「取决于团队自身的运维能力，如果你想减轻管理自托管 ClickHouse 的负担，ClickHouse Cloud 是个很好的选择。」

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能用上 ClickHouse Cloud，并获得 **300 美元**免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1488-get-started-today-sign-up&utm_blogctaid=1488)

## 总结

- **成本下降的来源是解耦，不是省钱技巧**：存储降 86.5%、TCO 降 71.4%，靠的是让存储按数据量独立伸缩、计算按 workload 独立伸缩，而不是在固定规格上做压缩或删数据。
- **爆炸式增长的表结构最怕耦合**：1600 万用户 × 2500 个受众 ≈ 11 亿行映射，且新增一个受众最坏要加 1600 万行。这类数据的扩容压力同时落在存储和计算上，任何一层被锁死都会立刻变成瓶颈。
- **风险最低的迁移往往是不换引擎的迁移**：团队能保留大部分现有配置、没有学习成本，这是选择 ClickHouse Cloud 的首要理由——对已经在用 ClickHouse 的组织，迁移成本主要落在运维方式而非 SQL 语义。
- **闲置即省钱，只对间歇性负载成立**：automatic idling 对批处理管线和周期性加载效果显著，因为这些任务本来就有大段空闲；对持续高并发的在线查询，收益要小得多。
- **摄取链路也是成本项**：把 Databricks Auto Loader + 独立 Spark 集群换成 ClickPipes，省下的不只是 Databricks 账单，还有一整套需要人盯的外部组件。
- **适用边界**：这是一家 20 余人数据团队在单一业务场景下的经验，结论依赖「负载可切分为多个独立 workload」这一前提。若所有查询都强耦合在同一个大集群上，分层带来的收益会明显缩水。
