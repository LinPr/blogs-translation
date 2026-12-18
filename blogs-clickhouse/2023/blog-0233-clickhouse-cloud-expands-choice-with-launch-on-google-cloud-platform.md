# ClickHouse Cloud 登陆 Google Cloud Platform，选择更多了

> 原文标题：ClickHouse Cloud Expands Choice With Launch on Google Cloud Platform
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-expands-choice-with-launch-on-google-cloud-platform
> 发布日期：2023-06-20
> 原文作者：Nick Peart

---

## 核心要点

- ClickHouse Cloud 在 Google Cloud Platform（GCP）上正式可用（GA），覆盖亚洲、欧盟和美国，是继 2022 年 12 月 AWS 之后的第二个云平台。
- 卖点仍是 **serverless + 全托管 + 按量付费**：自动扩缩容，不用手工分片、不用预置峰值容量，也不会为闲置资源付费。
- GCP 上的用户可以把 ClickHouse 与 Google BigQuery 并排部署，让面向客户的应用查询和内部报表都更快。
- GitLab、Vimeo 两家客户在公告中为这套组合背书，Vimeo 特别提到它与既有的 Google Cloud 合作关系天然对齐。
- 服务自带网络安全隔离、流量加密、跨多个可用区自动复制，可容忍区域内任一 AZ 的故障；新用户有 30 天试用期和 300 美元额度。

## 导读

这是一份典型的云厂商上线公告：ClickHouse Cloud 从 AWS 单平台扩展到 AWS + GCP 双平台。表面上只是"多一个 region 可选"，但对用户的实际意义在于——数据可以留在自己已有云承诺（commitment）和合规边界之内，与 BigQuery、GCP 上的其他服务同区域部署也少了跨云出网延迟和流量费。文章的价值不在技术细节，而在于它把首发时的能力清单（简化运维、速度与规模、安全与可靠性、效率、生态、透明定价）完整列了一遍，可以当作那个时间点 ClickHouse Cloud 的产品定义来读。

---

![ClickHouse Cloud 在 GCP 上的公开测试](https://clickhouse.com/uploads/GCP_Public_Beta_7517389e66.png)

**旧金山——（商业电讯）**——以实时分析为设计目标、广受欢迎的开源列式数据库的创造者 ClickHouse Inc. 今日宣布，ClickHouse Cloud 在 Google Cloud Platform（GCP）上正式可用（GA）。此次 GA 覆盖亚洲、欧盟和美国，是继 2022 年 12 月 ClickHouse Cloud 在 AWS 上线之后的下一步。

> "这是我们承诺的一部分：让开发者在自己的首选云厂商里获得更多自由和灵活性，去上手并部署服务，"ClickHouse, Inc. 联合创始人兼 CEO Aaron Katz 表示。"效率与性能是主要原因——各种规模、各个行业的公司正在转向 ClickHouse，从数据中获取有价值的洞察，并在多种用例中为客户提供实时分析。"

> "很高兴看到 Google Cloud 与 ClickHouse 这样广受欢迎的开源技术展开合作，"Google Research and AI 高级研究员兼高级副总裁 Jeff Dean 表示。

> "在 GitLab 构建一个 AI 驱动的 DevSecOps 平台，意味着要回答客户涉及数十亿数据点的问题，"GitLab 工程总监 Sam Goldstein 表示。"ClickHouse 已经成为我们数据战略的关键部分，让我们能够增加实时、分析和可观测性能力，并随客户需求扩展。此外，ClickHouse Cloud 扩展到 Google Cloud，让我们能把迭代精力放在面向客户的改进上，少花时间管理自家的大规模 ClickHouse 集群。"

ClickHouse 是一个快速而强大的数据库，它以最高效的方式利用资源，交付健壮、安全且可扩展的性能，适应任意工作负载。作为一个为实时分析调优的数据库，它能在毫秒级把数据变成洞察——无论是一个用于分析用户行为的 SaaS 服务，还是一个通过仓库传感器数据观察运行与停机趋势的物联网平台。ClickHouse Cloud 于 2022 年 12 月发布，在 ClickHouse 之上提供 serverless、全托管、开箱即用的实时分析平台。

凭借透明、按量付费（pay-as-you-go）的定价，ClickHouse Cloud 用户可以几次点击就在 GCP 上开始使用。在健壮的 serverless 架构支撑下，ClickHouse Cloud 根据项目需求动态伸缩，免去了自行管理、过度预置或为闲置容量付费带来的运维负担。

> "Vimeo 是全球最具创新性的视频平台，提供强大的可观测性和视频分析能力，ClickHouse 在其中起到了关键的支撑作用，"Vimeo 首席技术官 Naren Venkataraman 表示。"ClickHouse Cloud 在 Google Cloud Platform 上可用，与 Vimeo 业已建立的 Google Cloud 合作伙伴关系完美契合，带来更好的性能和可扩展性。这一集成让 Vimeo 团队得以加快创新周期，大幅改善对客户的服务质量。"

ClickHouse Cloud 在 GCP 上的 GA，也让用户更容易把 ClickHouse 与 Google BigQuery 这个 serverless 云数据仓库的能力结合起来。把两者并排部署，可以加速那些支撑面向客户应用和内部报表的查询。

以下是本次 GCP 上线带来的额外好处：

* **简洁。** ClickHouse Cloud 用户登录后几次点击就能启动一个新服务，并在五分钟内开始分析自己的数据。用户不必操心服务配置与集群拓扑、分片与副本、备份与恢复、持久性与容错、监控告警这些运维复杂度。此外，SQL Console 让探索数据库与表、运行并保存查询、创建图表、乃至与团队成员共享查询协作都变得简单。
* **速度与规模。** ClickHouse Cloud 面向 PB 级数据集设计。它会自动伸缩，因此不需要手工分片，也不需要手工搬运数据。多层缓存以及其他云原生性能优化，确保各类工作负载都能获得出色的查询性能。
* **安全与可靠。** ClickHouse Cloud 默认内置安全最佳实践：配置了网络隔离与流量加密，用于 Cloud 的 ClickHouse 构建版本还经过额外的加固、测试与验证。服务会自动跨多个可用区复制，可容忍区域内任一可用区（AZ）的故障。
* **效率。** ClickHouse Cloud 会随当前工作负载需求自我调整，需要时扩资源、不需要时缩回去。它还利用通用对象存储作为主要存储，并把计算分离出来。这大幅提升了资源弹性与效率，带来业界最优的性价比。
* **生态。** 易用的集成让用户能顺畅地摄取数据，并与内外部系统对接。官方提供了一套经过精选、经过验证可与 ClickHouse Cloud 无缝协作的核心集成与合作伙伴集成，此外还有数百个社区构建的集成。
* **简单透明的定价。** 用户只为实际使用的资源付费，不必为峰值工作负载过度预置。

> 💡 **译注**："compute 与 storage 分离"这句在 2023 年的上下文里值得多说一句：它并不是一句营销话术，而是决定了 ClickHouse Cloud 的成本模型的物理前提。存储放在对象存储上，计算节点（计算副本）可以随时加减，空闲时甚至能缩到零——这正是"按量付费"和"不必为峰值预置"能成立的原因。代价是热数据必须靠本地缓存和对象存储的带宽去补，所以官方才会在"效率"那一条里同时强调"多层缓存"。理解这一点，就能理解为什么 ClickHouse Cloud 的查询延迟在冷启动和热缓存之间会有明显差异。

这则消息发布之前，ClickHouse Inc. 刚经历了强劲增长的一年，其中包括一轮 2.5 亿美元的 B 轮融资，投资方包括 Coatue、Altimeter、Index Ventures、Benchmark、Thrive Capital、Lightspeed 和 Redpoint 等多家领先风投机构。

ClickHouse Cloud 提供 30 天试用，包含 300 美元免费使用额度。要开始使用，请在[这里](https://clickhouse.cloud/signUp?loc=pr-gcp-ga)注册。

## 关于 ClickHouse

ClickHouse 是全球最快、资源利用效率最高的在线分析列式数据库管理系统。如今它作为安全、可扩展的 serverless 服务在云上提供，ClickHouse Cloud 让任何人都能毫不费力地享受高效的实时分析处理。

了解更多请访问 [clickhouse.com](https://clickhouse.com/cloud)。

## 媒体联系人

Nick Peart
ClickHouse 市场副总裁
+44 208 051 6775
[nick.peart@clickhouse.com](mailto:nick.peart@clickhouse.com)

## 总结

- **这是一次平台扩张，不是功能发布**：ClickHouse Cloud 从 AWS 单云走到 AWS + GCP 双云，覆盖亚洲、欧盟、美国三个大区，技术能力与 AWS 版一致。
- **对用户的实际收益是"数据不出云"**：与 GCP 上的 BigQuery 及其他服务同区域部署，能省掉跨云出网延迟和流量成本，也更容易满足合规与既有云承诺。
- **六个卖点构成了 2023 年 ClickHouse Cloud 的产品定义**：简洁（免运维）、速度与规模（PB 级、自动分片）、安全与可靠（加密、多 AZ）、效率（存算分离 + 多层缓存）、生态（核心/伙伴/社区集成）、透明定价。
- **能力边界**：serverless 意味着托管方替你决定实例规格与伸缩策略，极端定制化的调优空间小于自建集群；冷缓存查询与热缓存查询的延迟差异需要用缓存策略去消化。
- 对当时正在评估"用 BigQuery 做报表、用 ClickHouse 做实时分析"的双栈团队来说，这条公告把两者放在同一朵云里的运维摩擦降到了最低。
