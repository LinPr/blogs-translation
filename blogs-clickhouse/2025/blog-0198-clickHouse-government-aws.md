# 推出运行在 AWS 上的 ClickHouse Government

> 原文标题：Introducing ClickHouse Government on AWS
> 原文链接：https://clickhouse.com/blog/clickHouse-government-aws
> 发布日期：2025-06-09
> 原文作者：Leticia Webb

---

## 核心要点

- ClickHouse Government 是专门为公共部门打包的 ClickHouse 发行版，沿用了 ClickHouse Cloud 的存算分离架构、特性集与压缩比，交付方式从「我们运营」变成「部署到你的环境里」。
- 首批只支持 AWS，部署通过 Helm chart + pull 模式分发，遵循最严格的隔离边界；后续按请求扩展到其他云或裸金属硬件。
- 默认预配置 FIPS 140-3 级加密（基于 OpenSSL）与基线安全加固，并附带 NIST RMF 文档和 NIST 800-53 控制项映射，用于满足 FedRAMP Moderate/High、IL 2/4/5/6 等 ATO 合规要求。
- 特性对齐 ClickHouse Cloud，包括 SharedMergeTree 表引擎：更高的写入吞吐、更强的后台 merge 与 mutation 吞吐、以及更轻量的强一致读。
- 官方给出的参考收益是相对其他方案 2–10 倍性能提升、3–5 倍成本节省；压缩方面部分客户报告比 Postgres 少用 50% 磁盘、比 Snowflake 压缩好 38%、比 BigQuery 好 30 倍。
- AWS 上的私有预览从 6 月 10 日开始，同期在华盛顿特区 AWS Summit 设展位；申请入口是候补名单（waitlist）。

## 导读

这是一篇偏商务的产品发布公告，回答的问题是「政府机构想用 ClickHouse，但数据和合规边界不能出自家机房，怎么办」。答案是把 ClickHouse Cloud 那套存算分离架构原样打包，做成可部署到客户 AWS 账户里的 ClickHouse Government，并把合规文档（NIST RMF、800-53 映射、FIPS 140-3 加密）一并交付。文中没有性能测试细节，只有架构复用的论证和一条打包清单，读者可以据此判断这套东西的边界：它解决的是「能不能落地」而不是「跑多快」。顺带也能看清 ClickHouse 对自己架构优势的表述方式——存算分离、SharedMergeTree、ZSTD 三件套。

---

我们非常高兴地推出 ClickHouse Government，一套专为公共部门设计的解决方案。性能、成本节省、部署便利性，还有安全性。感兴趣？继续往下读，并加入我们的[候补名单](https://clickhouse.com/government)！

## 我们的故事

ClickHouse, Inc. 成立于 2021 年，总部位于加州湾区，注册地在特拉华州。作为被广泛采用的开源数据库 ClickHouse 的创造者，公司在 2022 年 12 月推出了支撑 AWS 上 ClickHouse Cloud 的专有云原生架构。如今，ClickHouse Cloud 在全球范围运行于 AWS、GCP 和 Azure 之上，并在 AWS 上支持 Bring Your Own Cloud（BYOC）部署。

## 架构

我们的云原生架构为存算分离而构建，这显著提高了资源利用率。我们通过 Kubernetes 部署计算层，因为它自带扩缩容、调度、监控能力，并且易于与负载均衡器集成。ClickHouse Operator 则负责自动化集群配置与事件处理。ClickHouse 使用 AWS Simple Storage Service（S3）这类对象存储来获得可扩展性和成本优势，同时保持写入与查询性能。

ClickHouse Government 正是基于这套架构构建的，目的是达到与我们在自家云环境中相同的性能，只是打包方式改为部署到你那边。这个包最初在 AWS 上提供，我们同时接受对其他云或基于硬件的环境的需求。

![ClickHouse Government 架构图](https://clickhouse.com/uploads/Click_House_Government_Diagram_4d513727c3.webp)

## 功能丰富

除了我们云上享有的存算分离之外，ClickHouse Government 还将紧跟我们运行在 ClickHouse Cloud 中的版本。这带来了专有特性，比如 [SharedMergeTree](https://clickhouse.com/docs/cloud/reference/shared-merge-tree)。这个独特的表引擎提供更高的写入吞吐、更好的后台 merge 吞吐、更好的 mutation 吞吐，以及针对部分查询的更轻量级强一致。此外，随着我们增加新特性，相关功能都会经过充分测试，以确保它持续满足我们的标准。

> 💡 **译注**：这里的关键不是「功能列表和云版一样」，而是「版本节奏和云版同步」。对公共部门客户来说，这意味着安全补丁和缺陷修复能跟着云版走，而不是被锁在一个长期不动的 fork 上——后者在开源数据库的商业发行版里往往是合规环境最大的技术债来源。反过来，SharedMergeTree 这类依赖对象存储和共享元数据的引擎能进入政府包，说明它并不要求某种特殊的云基础设施，只要对象存储可用即可。

## 压缩

ClickHouse Cloud 还受益于 [ZSTD 压缩算法](https://clickhouse.com/docs/data-compression/compression-in-clickhouse#compression-in-clickhouse-cloud)，它的优势在于解压速度始终很快（波动约 20%），并且可以并行化。根据厂商和使用场景的不同，一些客户报告相比 Postgres 少用了 50% 的磁盘空间、比 Snowflake 压缩好 38%、比 BigQuery 压缩好 30 倍（详见我们的[使用场景](https://clickhouse.com/use-cases)页面）。

## 性能与成本效率

架构、特性与高效压缩比三者相互配合，帮助 ClickHouse Cloud 客户达到了近乎难以置信的速度与压缩水平，相比其他供应商带来 2–10 倍的性能提升和 3–5 倍的成本节省。在政府任务不断扩张、预算却持续收紧的当下，ClickHouse Government 用与 ClickHouse Cloud 相同的架构、特性和压缩比构建，使公共部门客户能够同时实现降本与性能提升。

![查询耗时与成本的对比示意](https://clickhouse.com/uploads/2025_06_09_10_21_04_412d17efeb.png)

## 易于实施

ClickHouse Government 预配置了基于 OpenSSL 的 FIPS 140-3 级加密，以及基线安全加固。部署最初通过 Helm chart 支持，使用 pull 模式以尊重最严格的安全边界。我们提供了构建指南来配置所需资源，后续会持续改进并自动化。

## 安全与合规

ClickHouse Government 预置了额外的安全控制，同时我们也让你满足 FedRAMP Moderate、FedRAMP High、IL 2、4、5、6 等安全要求以取得运行授权（Authorization to Operate，ATO）的过程更省力一些。这个包随附美国国家标准与技术研究院（NIST）风险管理框架（RMF）文档以及 NIST 800-53 控制项映射。

## 可用性

AWS 上的 ClickHouse Government 将从 6 月 10 日起以私有预览形式提供。6 月 10 日至 11 日在华盛顿特区的 AWS Summit 上，欢迎来我们的展位了解更多，或者加入[候补名单](https://clickhouse.com/government)，在那里你可以咨询这个产品，以及未来在云上或裸金属上的部署方案。

---

## 总结

- **定位**：ClickHouse Government 不是新产品，而是把 ClickHouse Cloud 的架构、特性集和版本节奏打包成可部署到客户 AWS 账户的发行版，解决公共部门的数据驻留与合规边界问题。
- **交付形态**：首批仅 AWS，Helm chart + pull 模式分发，需要客户侧自行准备构建指南里列出的资源；其他云与裸金属按需求排期。
- **合规是卖点而非附属品**：FIPS 140-3 加密、基线加固、NIST RMF 文档、800-53 控制映射一起交付，直接对准 FedRAMP 与 IL 2/4/5/6 的 ATO 流程。
- **技术底子没变**：存算分离 + Kubernetes + ClickHouse Operator + 对象存储，SharedMergeTree 与 ZSTD 压缩都在包内。
- **已知边界**：文中所有性能数字（2–10 倍性能、3–5 倍成本、50%/38%/30x 压缩对比）都引自其他页面或客户反馈，不是这个包自身的基准测试结果；要验证得等私有预览上手。
- 一句话概括：这是一份「把云版 ClickHouse 装进你的合规边界」的发布说明，不是一次引擎升级。
