# ClickHouse Cloud 正式 GA

> 原文标题：ClickHouse Cloud is now Generally Available
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-generally-available
> 发布日期：2022-12-04
> 原文作者：Tanya Bragin

---

## 核心要点

- ClickHouse Cloud 从 2022 年 4 月的 private preview、10 月的 public beta 走到 **GA（General Availability）**，用时约 8 个月。
- GA 版本的合规底座是 **SOC 2 Type II**，同时上线公开 status page 与 uptime SLA，并进驻 **AWS Marketplace**，订阅即赠 $300 额度。
- 服务形态拆成两类：**Production** 跨 3 个可用区、弹性伸缩；新增 **Development** 跨 2 个可用区、固定容量，主流 AWS 区域月费**低于 $200**。
- GA 补齐了三个呼声最高的能力：**PostgreSQL / MySQL 集成引擎**（联邦查询）、**Local 与 HTTP 字典**、**SQL UDF**。
- 配套工具同时到位：内置 **SQL console**（schema 浏览、自动补全、查询历史与分享、基础可视化）、**ClickHouse Academy** 免费课程。
- 版本进度方面，云上服务统一跑 **22.11**，含 Apache Hudi 与 Delta Lake 支持。

## 导读

这是 ClickHouse Cloud 的产品里程碑公告，回答的是「云托管版能不能放心用在生产」这个问题。官方的答复由四块拼成：合规（SOC 2 Type II + Trust Center）、可用性（status page + SLA）、采购路径（AWS Marketplace）、以及成本梯度（新增 Development 服务把试错门票压到每月 200 美元以内）。文中还顺带交代了云版与开源版的差距正在如何收敛——PostgreSQL/MySQL 引擎、字典、SQL UDF 这三项此前只在自建集群里可用。如果你在为团队评估托管 ClickHouse，这篇能帮你判断 GA 时点到底补上了哪些硬缺口。

---

![ClickHouse_Cloud_GA.png](https://clickhouse.com/uploads/Click_House_Cloud_GA_6fa98fbc13.png)

又到了一年中许多人开始琢磨节日礼物、并展望新年决心的时候，在 ClickHouse 我们也不例外！今年，我们送给你的礼物是：**ClickHouse Cloud 正式 GA**；而我们永不停歇的决心，始终是打造世界上最快的数据库，并为社区和客户提供尽可能好的体验。

在聊 GA 里都有哪些好东西之前，先回顾一下：今年 4 月我们推出了 ClickHouse Cloud 的 private preview，10 月推进到 public beta 的[公告](https://clickhouse.com/blog/clickhouse-cloud-public-beta)。正因为有成千上万的用户试用这项服务并给出反馈，我们才得以走到今天的 General Availability。如果你还没机会试用 ClickHouse Cloud——**你可以[开启 30 天试用](https://clickhouse.cloud/signUp?loc=blog)，获得 $300 免费额度来探索这项服务。**

ClickHouse Cloud 让你能简单地用 ClickHouse，以惊人的速度和规模拿到你需要的洞察。它的 serverless 架构由分离的存储与计算引擎驱动，以最高效的方式使用资源，交付健壮、安全、可伸缩的性能，并随你的工作负载需求自适应：无需预先规划容量，无需事后重平衡，环境随着你的用量自动伸缩，也不会有资源空转。

ClickHouse Cloud 已完全可用于生产。它符合 SOC 2 Type II，提供 uptime SLA，并已上架 AWS Marketplace。但我们也没有忘记那数百万想先做实验、再逐步成长的开发者——我们还推出了专为起步项目打造的服务。不仅如此：我们为 ClickHouse 增加了云原生的 SQL console，以及许多让老手和新用户都愉悦的功能。

细节见下！

## SOC 2 Type II 合规

安全是 ClickHouse 的头等大事，为了 GA，我们一直在努力达成 SOC 2 Type II 合规。

这项认证表明我们在安全性、可用性、数据处理的完整性与机密性方面符合行业标准。我们一向以最大的关注与谨慎对待你的服务，但现在你可以安心地知道：独立审计方也认同这一点。关于它具体包含什么，可以看我们最近就此发布的[博客](https://clickhouse.com/blog/clickhouse-cloud-is-now-soc-2-type-ii-compliant)。

作为我们对安全持续承诺的一部分，我们还上线了 [Trust Center](http://trust.clickhouse.com)。当你想深入了解我们的安全态势以及围绕它的各类文档时，这里是该去的地方。

![GA_trust_center.png](https://clickhouse.com/uploads/GA_trust_center_0ce4694f2d.png)

## Uptime 状态与 SLA

服务再安全，如果它宕机或不可靠也没有意义。我们知道，可用性与可靠性是选择云服务时最重要的考量之一。作为 GA 的一部分，ClickHouse Cloud 现在有了[公开 status page](https://status.clickhouse.com/)。对我们来说，对服务质量与可靠性保持透明很重要。status page 展示各区域的可用性和事件（当前与历史），并支持用户订阅任何服务中断的告警。

当然，没有人希望经历中断，因此 ClickHouse 也为在 ClickHouse Cloud 上跑生产负载的用户提供 uptime SLA。请[联系我们](https://clickhouse.com/company/contact)了解我们的 SLA 政策。

![GA_status_page.png](https://clickhouse.com/uploads/GA_status_page_bb51b6d9e0.png)

## 上架 AWS Marketplace

我们知道许多用户依赖 AWS Marketplace 来减少服务之间的摩擦、并简化账单。很高兴分享：作为 GA 发布的一部分，ClickHouse Cloud 也已上架 AWS Marketplace。

开始使用时，前往 [ClickHouse Cloud 的 AWS Marketplace 页面](https://aws.amazon.com/marketplace/pp/prodview-jettukeanwrfc)。通过 AWS Marketplace 订阅，你会获得 $300 免费额度用于抵扣用量。

![GA_aws_marketplace.png](https://clickhouse.com/uploads/GA_aws_marketplace_8f4c0a08f3.png)

## 为你的用例设计的开发与生产服务

ClickHouse Cloud 始终以冗余方式部署，以确保你的分析数据高可用且安全。我们在三个可用区上运行典型的生产级服务，并在自动伸缩、idle/resume、以及 ClickHouse 版本升级操作期间都注意保证高可用。

然而我们也认识到，对某些用例来说，用户想要的是更简单、更省钱的服务。除了健壮的生产级服务，GA 版本还引入了 **Development 服务**——同样是高可用与冗余的，但为固定容量，部署在更精简的硬件上，且跨两个可用区（而非三个）。

在最常用的 AWS 区域，Development 服务每月花费**不到 $200**；对于会被 ClickHouse Cloud 自动 idle 的间歇性开发负载，费用还要低得多。有了这个新产品，ClickHouse Cloud 用户现在可以更高效地做架构设计、建模和实验，直到准备好把方案部署到生产。

查看我们的[定价页](https://clickhouse.com/pricing)，或者直接在你的云控制台里创建一个 Development 服务来了解更多。

![GA_dev_pricing.png](https://clickhouse.com/uploads/GA_dev_pricing_7082cab390.png)

## 面向 ClickHouse Cloud 用户的交互式 SQL console

ClickHouse 有一个很棒的命令行客户端，被许多人使用和喜爱。但我们知道，很多用户更喜欢用 GUI 而不是终端。

为 ClickHouse Cloud 的 GA 发布，我们也推出了新的 **SQL console**，一个功能齐备的 ClickHouse Cloud 工作台。这个界面支持数据库 schema 浏览、交互式 SQL 查询、自动补全、查询历史与分享、基础可视化等等！

新的 SQL console 让学习、管理和使用 ClickHouse 都可以在你的浏览器里轻松完成。

![GA_sql_console.png](https://clickhouse.com/uploads/GA_sql_console_4ea474d5a1.png)

## ClickHouse Academy

本着帮助更多用户学会用 ClickHouse 释放其分析数据集潜力的精神，我们推出了 **ClickHouse Academy**，一个 ClickHouse 的自学式学习中心。其中包括对所有人免费开放的课程。

访问 ClickHouse Academy 的[课程目录](http://learn.clickhouse.com/visitor_class_catalog)，查看我们免费的按需课程，以及往期线上入门工作坊的录像。

![GA_academy.png](https://clickhouse.com/uploads/GA_academy_c379fc9a73.png)

## 新增与改进的集成

我们在 Beta 阶段上线了一份精选的云原生集成清单，并在 GA 中做了扩展。

最值得注意的是，我们现在有以下新集成：

- 官方 [clickhouse-kafka-connect](https://github.com/ClickHouse/clickhouse-kafka-connect) sink 进入 Beta
- 面向 BI 用例的 [Metabase](https://clickhouse.com/docs/en/connect-a-ui/metabase-and-clickhouse/) 与 [Tableau](https://clickhouse.com/docs/en/connect-a-ui/tableau-and-clickhouse/) 连接器
- 面向数据科学家的 [HEX](https://hex.tech/integrations/clickhouse) 连接器
- 官方 [Javascript 语言客户端](https://clickhouse.com/docs/en/integrations/language-clients/nodejs/)，兼容 Node.js
- 原生支持社区的 [C# 语言客户端](https://github.com/DarkWanderer/ClickHouse.Client/wiki/Quick-start)

除了上述新集成，我们还改进了 ClickHouse Cloud 对大多数核心与合作伙伴集成的支持，包括 Airbyte、DBT、Python、Superset 和 Grafana。最后，我们也改进了集成的 UI，让导航、元数据展示与相关内容列表更易用。

![GA_integrations.png](https://clickhouse.com/uploads/GA_integrations_7dc5bbf6c8.png)

## PostgreSQL 与 MySQL 引擎、字典、SQL UDF

我们会自动把你的 ClickHouse 服务升级到最新发布版本，不造成停机或中断。ClickHouse Cloud 目前运行 **22.11**，所以务必看看[上一个版本](https://clickhouse.com/blog/clickhouse-release-22-11)公布的新特性，例如对 Apache Hudi 和 Delta Lake 的支持。

不过，开源 ClickHouse 里此前发布的一些特性还不能在 ClickHouse Cloud 中自助使用，原因要么是它们仍属实验性，要么是需要以云原生方式重新设计架构。

在 Beta 阶段，我们努力引入了对三个呼声最高的 ClickHouse 特性的支持，很高兴分享：从 GA 起，你可以在 ClickHouse Cloud 中使用以下支持：

- 用于联邦查询的 [PostgreSQL](https://clickhouse.com/docs/en/engines/database-engines/postgresql) 与 [MySQL](https://clickhouse.com/docs/en/engines/database-engines/mysql) 集成引擎
- 用于查询时快速数据查找的 [Local 与 HTTP 字典](https://clickhouse.com/docs/en/sql-reference/statements/create/dictionary)
- 用于复杂分析查询的 [SQL 用户自定义函数](https://clickhouse.com/docs/en/sql-reference/statements/create/function)（UDF）

还有更多改进在路上！请查看我们的 [Cloud Compatibility](https://clickhouse.com/docs/en/whats-new/cloud-compatibility/) 文档了解更多。

> 💡 **译注**：这三项之所以拖到 GA 才落地，根因是它们都打破了「计算与存储分离」这个云原生架构的前提。PostgreSQL/MySQL 引擎和字典都需要从服务进程直接向外发起网络连接，而云版的容器网络是收窄的、出站访问要单独开白名单；SQL UDF 则要保证函数定义随服务一起复制、并在版本升级后仍然可用。换句话说，功能本身在开源版早就写好了，卡住的是「怎么在一个多租户、可随时迁移的托管环境里安全地放出来」。

## 其他许多改进

我们要感谢每一位在 Beta 阶段试用 ClickHouse Cloud 服务并与我们交流反馈的人。我们仔细审阅了你们的全部建议，已经开始改进，并会在 GA 之后的迭代中继续倾听你们的反馈。

下面是我们就反馈所做的改进中的一些亮点，更多内容见[云版 changelog](https://clickhouse.com/docs/en/whats-new/cloud/)：

- 在云控制台引入多因素认证
- 简化自动伸缩策略
- 改进计量粒度与准确性
- 调整定价维度与价格点
- 为云控制台增加移动端导航
- 在孟买区域推出服务

## 免费试用

要开始使用 ClickHouse Cloud，在[这里](https://clickhouse.cloud/signUp?loc=blog)注册即可获得 30 天免费试用。

---

## 总结

- **GA 的本质是「可采购」而非「可用」**：从 beta 到 GA 真正新增的是 SOC 2 Type II、public status page、uptime SLA 与 AWS Marketplace 上架这四件采购要件，技术能力本身早已在 beta 期就位。
- **成本梯度被有意拉开**：Production 跨 3 个可用区支撑生产负载，新增的 Development 跨 2 个可用区、固定容量，把试错门票压到主流 AWS 区域每月 200 美元以内，且闲置时会自动 idle。
- **云版与开源版的差距在收敛**：PostgreSQL/MySQL 集成引擎、Local 与 HTTP 字典、SQL UDF 三项此前只在自建集群可用，GA 时补齐，剩余差异可在 Cloud Compatibility 文档中逐项核对。
- **版本跟随是自动的**：云上统一跑 22.11，升级无停机，因此不必自己规划版本升级窗口，但也意味着没有「停在某个旧版本」的选项。
- 适用边界：需要 PB 级实时分析、又不愿自建 ZooKeeper 集群与分片运维的团队，是这套托管版的主要受众；需要自定义 server 配置或安装未受支持扩展的场景仍应选自建。
