# Coinpaprika 用 ClickHouse 聚合数百家加密货币交易所的价格数据

> 原文标题：Coinpaprika Aggregates Pricing Data Across Hundreds of Cryptocurrency Exchanges with ClickHouse
> 原文链接：https://clickhouse.com/blog/coinpaprika-aggregates-pricing-data
> 发布日期：2023-05-04
> 原文作者：Elissa Weve

---

## 核心要点

- Coinpaprika 通过开放 API 直连**近 370 家交易所**，为开发者、投资者和企业提供价格、历史趋势、市值、成交量等加密市场数据。
- 数据栈原为 **InfluxDB（时序）+ MySQL（事务）**，卡点在于：拿不到有用的指标、扩大查询时间窗就压垮服务器、合并数据块导致响应时间恶化，且开源版 InfluxDB 缺内置复制与扩展能力。
- 选型时对比了 **TimescaleDB、CockroachDB、ClickHouse**，最终选 ClickHouse，理由包括**单二进制架构**（相比 TimescaleDB 的多层架构组件更少）、存储体积与查询吞吐、成熟度、Slack 社区、以及销售团队不过度推销 Enterprise。
- 用 ClickHouse 在**三个月内**做出产品初版，随后决定把全部数据迁过来；过程中试验了不同的 codec 并优化了数据结构。
- 平台 **99% 用 Go** 编写，通过开源 ORM **Gorm** 搭配[官方 ClickHouse 客户端](https://github.com/clickHouse/clickHouse-go)接入，Gorm 的开箱支持让需求实现更快。
- 生产上需要扛住约 **150 req/s**，靠 ClickHouse 的高并发低延迟特性加上 **materialized views 与预聚合**支撑；Grafana 看板显示**平均查询时间约 7ms**。

## 导读

这是一篇简短的客户案例，讲一家加密市场数据平台如何从 InfluxDB 换到 ClickHouse。它的价值不在技术细节的深度，而在于把「选型时到底在看什么」列成了一份清单——组件的移动部件数量、存储与吞吐、训练材料、社区响应、销售是否逼你上 Enterprise——这些往往比 benchmark 数字更能决定一个团队最终能不能把系统跑起来。另外值得留意两个具体信号：三个月做出初版，以及 150 req/s 下的 7ms 平均查询时间；对一个对外提供 API 的数据平台来说，这两项直接对应「能不能上线」和「开发者体验好不好」。

---

[Coinpaprika](https://coinpaprika.com/) 是一家领先的加密货币市场数据平台，为用户提供全面的洞察——涵盖数百家交易所上众多加密货币的价格数据、历史趋势、市值、成交量及其他相关指标。通过使用开放 API 直连近 370 家交易所，并积极推进去中心化交易所的集成，Coinpaprika 致力于为加密货币领域的开发者、投资者和企业提供一个易用、透明且可靠的信息来源。

## 从 InfluxDB 迁移到 ClickHouse，以获得更好的性能与可扩展性

在采用 ClickHouse 之前，Coinpaprika 用时序数据库 InfluxDB 存放时序数据，用 MySQL 存放事务数据。但随着数据增长，他们在 InfluxDB 上遇到了若干挑战。团队很难从系统中获得有用的指标，而延长查询的时间范围常常导致服务器过载。此外，他们还因合并数据块而遭遇响应时间问题。InfluxDB 的开源版本缺少内置复制与扩展能力，而这两点对 Coinpaprika 的基础设施至关重要。

Coinpaprika 的 CEO 兼联合创始人 Radosław Wesołowski 描述了他们评估各类时序数据库以增强平台能力的过程：「我们决定看看不同的厂商，比如 TimescaleDB、CockroachDB 和 ClickHouse，但在几轮初步测试之后，我们认定 ClickHouse 是这些厂商里最好的选择。」

把 ClickHouse 选为时序数据库并非轻率之举。Coinpaprika 在决策过程中评估了多个因素，包括：

- **移动部件与组件的数量**——相比 TimescaleDB 的多层架构，Coinpaprika 更青睐 ClickHouse 的单二进制架构。
- **社交媒体上的报道**——ClickHouse 曾获得 Cloudflare、Uber 等大公司的背书。
- **培训材料的可获得性**——Coinpaprika 找到了充足的资源来支持学习。
- **Slack 上的社区**——ClickHouse 社区提供了宝贵的帮助与知识。
- **存储体积与查询吞吐**——ClickHouse 展现出符合 Coinpaprika 需求的性能指标。
- **销售团队的参与方式**——Coinpaprika 希望尽可能靠自己走得远一些，而竞争对手似乎急于跳到 Enterprise 方案。
- **技术与工具链的成熟度**——ClickHouse 提供了成熟、功能丰富的技术栈。

切换到 ClickHouse 之后，平台在性能、查询并发和可扩展性上都有显著改善。他们仅用三个月就用 ClickHouse 做出了产品的初版。在此过程中，他们试验了[不同的 codec](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema) 并优化了数据结构。初版顺利落地之后，他们决定把全部数据迁移到 ClickHouse。

> 💡 **译注**：「单二进制架构」为什么会被当作选型理由而不是细节？因为组件数量直接对应故障面和运维成本。一套多层架构意味着协调者、元数据层、计算节点各自有自己的配置、升级节奏和失效模式；出问题时你要先定位是哪一层坏了。ClickHouse 把这一切收进一个二进制、一份配置，代价是把复杂度压进内部、少了外部可调的分层——对一支没有专职 DBA 的小团队，这个交换通常很划算。

## Coinpaprika 用 Go 与 Gorm 接入 ClickHouse

Coinpaprika 基础设施的一个关键方面是编程语言与工具的选择。平台 99% 基于 Go，他们使用名为 Gorm 的开源 ORM，搭配[官方 ClickHouse 客户端](https://github.com/clickHouse/clickHouse-go)。这套组合让他们能与 ClickHouse 无缝集成，构建和维护方案都更容易。Gorm 提供的开箱支持，让团队能快速、方便地实现自己的需求。

## Coinpaprika 的架构：在公有与私有基础设施之间取得平衡

Coinpaprika 的系统设计由分布在公有云与私有基础设施上的众多服务组成。为了优化成本，大部分 CPU 与磁盘密集型部分部署在本地（on-premises）。面向消费者的接口则为了最佳用户体验（低延迟）分布在全球的公有云基础设施上。

![coinpaprika_image1_ba97a93793.png](https://clickhouse.com/uploads/coinpaprika_image1_ba97a93793_18c7487d6e.png)

## 在 Coinpaprika 用 ClickHouse 提升性能与查询并发

ClickHouse 在较高查询并发下仍能保持低延迟，这对需要高效处理约 150 req/s 的 Coinpaprika 至关重要。这样的性能水平，用市面上其他方案很难达到。ClickHouse 的高并发确保 Coinpaprika 能持续向用户交付准确、最新的数据。此外，materialized views 与预计算聚合有助于优化数据存储与检索，为寻求历史信息的免费用户和付费用户同时提升性能。

![coinpaprika_image2.png](https://clickhouse.com/uploads/coinpaprika_image2_9d9bbc4104.png)

_Grafana 看板展示了一天中典型的查询分布。平均查询时间约 7ms，这为他们的客户保证了最佳的开发者体验。_

选择把 ClickHouse 作为时序数据库，显著提升了 Coinpaprika 平台的能力。性能、查询并发与可扩展性上的优势，让 Coinpaprika 能为加密货币领域的开发者、投资者和企业提供可靠且易用的体验。与他们现有 Go 与 Gorm 基础设施的无缝集成，进一步优化了开发流程。随着加密货币市场持续演进，Coinpaprika 可以放心依赖 ClickHouse 这个健壮而灵活的数据存储方案，支撑自身增长并保持其作为领先市场数据平台的地位。

了解更多：[https://coinpaprika.com/](https://coinpaprika.com/)

## 总结

- **换掉 InfluxDB 的三个直接痛点**值得记住：指标不可得、时间窗一拉长就过载、后台合并数据块拖慢响应。这三点分别对应可观测性、资源模型和写入路径设计，是时序库选型时最该压测的三件事。
- **开源版能力边界是硬约束**：缺内置复制与扩展，意味着要么自己搭外围组件，要么换库。Coinpaprika 选了后者，这也是很多团队在数据量过某个阈值后的现实路径。
- **单二进制与少移动部件被明确列为优势**，说明这类决策不止看 benchmark；对小团队来说，运维简单度是可以直接换成开发速度的资产——三个月做出初版就是这条的注脚。
- **150 req/s、平均 7ms** 是这条链路的核心 SLA 数字。要注意它是「平均」值，P99 并未给出；对外的 API 平台真正会被投诉的往往是长尾。
- **正确的接入方式未必是绕开 ORM**：Go + Gorm + 官方 ClickHouse 客户端说明，只要客户端成熟，ORM 的便利性和 ClickHouse 的批量写入并不必然冲突——但代价是得清楚 ORM 生成的语句长什么样。
- 文章本身很简短，没有给出表结构、分区键、排序键或具体的 materialized view 定义，因此这些数字无法照搬复现，只能作为量级参考。
