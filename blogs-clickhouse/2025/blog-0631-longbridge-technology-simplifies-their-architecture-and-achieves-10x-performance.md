# Longbridge Technology 用 ClickHouse 简化架构，性能提升 10 倍

> 原文标题：Longbridge Technology simplifies their architecture and achieves 10x performance boost with ClickHouse
> 原文链接：https://clickhouse.com/blog/longbridge-technology-simplifies-their-architecture-and-achieves-10x-performance-boost-with-clickhouse
> 发布日期：2025-03-16
> 原文作者：Wenquan Liu, Longbridge Technology

---

## 核心要点

- Longbridge Technology 把原来的 PostgreSQL + Redis + DynamoDB 三套存储收敛为一套阿里云上的 ClickHouse，技术栈从三个系统降到一个。
- 迁移后存储成本降低 4 倍以上：原来 PostgreSQL 单个实例就有 500 GB 数据（还不含美股和期权），迁到 ClickHouse 后全市场只需 100 GB。
- 写入性能提升 10 倍：未做任何批写逻辑优化的情况下，ClickHouse 单表写入速度已是 PostgreSQL 的 10 倍，可承接美股与期权每秒数百万条记录的并发写入。
- 选型对比了 ClickHouse、TimescaleDB 和 TDengine，决定性因素是 150+ 聚合函数、原生 Decimal 类型、PostgreSQL 兼容的表结构，以及列式存储带来的 5 倍以上压缩率。
- 上线前用 13 年 A 股数据做压测：在 4 核 16 GB 单节点上先灌入 11 亿条记录，再以 10 批、每批 50 万条测试平均写入延迟，整体平均延迟约 7 秒。
- 迁移链路用阿里云 DTS：全量迁移达到 275 MB/s、137,000 RPS，增量达到 50 MB/s、200,000 RPS，并把 PostgreSQL 里 128 张分表合并成一张表。

## 导读

这是一份金融行情场景的客户案例：一家新加坡券商要把港股、美股、A 股、新加坡股的实时与历史行情统一存起来，同时满足「每秒数百万条写入」和「毫秒级返回聚合结果」两个互相拉扯的要求。文章的看点是把架构演进的过程讲清楚了——从文件存储、PostgreSQL、Redis、DynamoDB 各自顶一段，到最后收敛到单一 ClickHouse，每一步都是被具体的痛点逼出来的。读完你能对照自己的行情/时序场景，判断哪些需求真的需要 OLAP 引擎，以及存量数据迁移到 ClickHouse 时有哪些现成的加速手段。

---

![savings_longbridge.png](https://clickhouse.com/uploads/savings_longbridge_994e383ba3.png)

## Longbridge Technology

Longbridge Technology 成立于 2019 年 3 月，是一家总部位于新加坡的新一代社交型在线券商。公司致力于借助社交媒体和前沿金融科技，为投资者提供新一代在线证券服务，带来安全、稳定、多元且高效的全球投资体验。Longbridge 帮助用户打通完整的投资旅程——从资产发现、理解到交易，同时把创新的技术理念引入香港金融科技行业。

作为一家领先的金融科技公司，Longbridge Technology 为投资者提供覆盖全球市场的一站式投资服务，包括港股、美股和新加坡股票。它支持超过 32,000 种可交易金融产品，涵盖股票、美股期权、交易所交易衍生品、ETF、REITs 和基金，为投资者提供多元、高效的全球投资机会。

## 业务挑战

Longbridge 的行情数据服务为用户提供极速、稳定的全球行情数据，可通过 App、Web、桌面客户端和 OpenAPI 访问。要在多个地区、多个市场、多个资产类别上提供实时行情，历史数据的存储与清洗就会成为难题。为了确保行情展示及时且准确，底层数据库必须满足以下要求：

* **高速数据摄取与同步：** 行情成交数据和计算出的 K 线数据必须能以每秒数百万条记录的速率写入，才能保持实时可用。
* **快速高效的批量查询：** 行情服务主要需要对历史数据做批量查询与分析，以及对关键指标做简单聚合。数据库必须支持多种聚合函数，并在毫秒级返回查询结果。
* **支持计算函数与 Decimal 类型：** 不同股票市场的精度要求各不相同，数据库必须原生支持 Decimal 数据类型才能准确存储。此外，证券交易涉及时间序列数据，数据库必须对时间相关函数提供充分支持。

![longbridge_high_level.png](https://clickhouse.com/uploads/longbridge_high_level_3bdaf6a4ad.png)

## 旧架构的痛点

早期，Longbridge 引入了多种存储产品来满足不同阶段的业务与行情需求，包括文件存储、PostgreSQL、Redis 和 DynamoDB。但随着业务扩张、历史数据需求增长，原有存储模型的问题开始浮现：性能差、成本高、缺乏可扩展性。这些问题促使 Longbridge 重新设计其行情数据服务。

### 最初的存储架构

最初，Longbridge 在中国香港市场、中国 A 股市场和新加坡市场用 PostgreSQL 做数据存储。然而随着美股与期权业务增长，PostgreSQL 有限的并发写入性能暴露出来。为了承接美股与期权数据的高读写需求，Longbridge 引入了 Redis 和 DynamoDB。Redis 提升了美股盘中数据的性能，但也增加了复杂度。

最终，Longbridge 形成了一套复杂的行情存储架构，如下图所示：PostgreSQL 存历史行情数据，Redis 存实时行情数据，DynamoDB 应对高 IO 写入场景，主要承载大数据量写入操作。在这套架构里，来自不同交易所的行情被写入不同的数据库。由于各市场的数据特性和质量要求不同，每个市场、每种存储模型都需要单独做数据清洗，运维与开发成本极高。

![longbridge_legacy.png](https://clickhouse.com/uploads/longbridge_legacy_721695beb6.png)

### 识别出的问题

随着业务扩张，加上对更多国际市场和夜盘交易数据的需求增长，终端用户还要求更早的行情数据来做策略分析。这进一步暴露了原系统在性能、成本、可扩展性和运维负担上的问题：

* **Redis 存储成本高：** 数据模型不通用，需要自建工具做数据清洗和修复，且查询与分析能力弱。
* **PostgreSQL 写入性能差：** 无法支撑美股与期权数据的摄取。此外，把其他市场清洗后的数据写入其中会造成高 CPU 负载，并拖慢查询。
* **ETL 运维复杂度高：** 各市场在数据清洗、分析和存储模型上的差异越来越大，需要独立开发与适配。

为了提升存储系统的效率与可扩展性，Longbridge 决定重构存储系统。

### 为行情分析选数据库

决定重构之后，Longbridge 评估了若干主流的时序数据库，考虑因素包括行情数据的性质、性能要求，以及从现有系统迁移的工作量。公司调研了 **ClickHouse、TimescaleDB 和 TDengine**，从**功能、性能和成本**三个维度做了对比，如下表所示。

![clickhouse_comparisons.png](https://clickhouse.com/uploads/clickhouse_comparisons_f52acee8e6.png)

从对比结果看，ClickHouse 相比 TimescaleDB 和 TDengine 更全面满足了证券分析的需求。它支持 **150+ 聚合函数**、用于时间窗口计算的**原生 Decimal 类型**，以及 **PostgreSQL 兼容**的表结构。这种兼容性让 Longbridge 可以把**PostgreSQL、S3 或 OSS** 上的存量数据迁移到 **ClickHouse**，实现历史数据的统一归集。

除了功能支持和迁移兼容性，ClickHouse 还展现出**突出的性能优势**，尤其是在批量数据摄取上。它轻松承接了**美股每秒数百万笔成交**，这得益于列式存储带来的**5 倍以上压缩效率**，也使它非常适合存储低频的 A 股 K 线数据。凭借高性能的数据处理能力和云原生运维优势，Longbridge 最终选择 ClickHouse 来做架构重构。

### 验证 ClickHouse 的性能

在正式切换技术栈之前，Longbridge 用 13 年 A 股行情数据对 ClickHouse 的批量数据插入能力做了性能测试。测试所用实例规格为**单节点 4 核 CPU、16 GB 内存**。考虑到不同交易场景下资产活跃度差异很大，Longbridge 同时测试了单资产插入和批量数据插入两种场景。

测试中，先向数据库灌入 11 亿条记录，随后把 50 万条记录分批成 10 个独立批次，用来测试平均写入延迟。结果显示整体**平均延迟**约为 **7 秒**，提升明显，显著优于 PostgreSQL。

从验证测试可以看出，ClickHouse 完全能支撑 Longbridge 的行情数据业务，既满足美股与期权数据插入的性能要求，也满足时效性要求。

![longbridge_solution.png](https://clickhouse.com/uploads/longbridge_solution_ad5a300dac.png)

## 在阿里云上使用 ClickHouse

在验证了批量数据插入能力之后，Longbridge 决定重构并升级现有架构：用 ClickHouse 替掉 DynamoDB、PostgreSQL 和 Redis 这套组合，把各市场的数据存储统一起来。

### 数据迁移

在数据迁移过程中，Longbridge 使用 [ClickHouse 的外部表功能](https://clickhouse.com/docs/sql-reference/table-functions/s3)，经由阿里云 OSS 对象存储，把存放在 DynamoDB 里的历史数据迁移过来；PostgreSQL 到 ClickHouse 的数据迁移则使用了[阿里云数据传输服务 DTS](https://www.alibabacloud.com/en/product/data-transmission-service?_p_lc=1&spm=a3c0i.7911826.6791778070.260.6a323870UgfJkM)。借助 DTS 的内置能力（例如多表合并），Longbridge 得以在同步过程中完成部分业务转换。总体而言，DTS 迁移性能出色、链路稳定，校验后数据完全一致，保障了业务切换与数据同步的平稳进行：

* **无需业务改造**。DTS 创建了全量与增量同步链路，以阿里云 PolarDB MySQL 作为中转，从而实现从 AWS Aurora PostgreSQL 到阿里云 ClickHouse 的无缝数据同步；DTS 会在目标端自动创建同名表，用户不必手工修改建表语句。

* **链路稳定高效**：DTS 的全量迁移达到 **275 MB/s** 与 **137,000 RPS**，增量迁移达到 **50 MB/s** 与 **200,000 RPS**，多年、多市场的大体量历史行情数据得以稳定高效地迁移。

* **支持多表合并**：借助 DTS 内置的多表合并能力，PostgreSQL 中存放历史成交数据的 128 张分表被合并写入目标 ClickHouse 数据库的一张表中。

* **支持字段类型转换**：同步过程中 DTS 支持修改源库的字段格式。这一能力让 PostgreSQL 中的 **varchar** 字段可以升级为 ClickHouse 中的 **Decimal** 字段。

![dynamo_clickhouse_longbridge.png](https://clickhouse.com/uploads/dynamo_clickhouse_longbridge_7e1f6ff727.png)

> 💡 **译注**：为什么「128 张分表合并成 1 张表」在这个场景里是最大的收益？分表是行式数据库为了控制单表体量和写入热点不得不做的妥协——查询时要由应用层决定扫哪几张表，聚合结果也要在代码里拼装，每加一个市场就多一层适配。而 ClickHouse 的 `MergeTree` 本身就把「按时间分区 + 按排序键有序落盘」做进了引擎里，一张表就能承载数百亿行、并按时间范围跳过绝大多数数据块；于是「查 128 张表再在代码里算」变成「一条带 `WHERE` 的 SQL」，复杂度不是降低了几倍，而是从架构里消失了。

### 基于 ClickHouse 的新架构

重构后的架构如下图所示。可以看到，除了原本存放在 PostgreSQL 里的新加坡、香港和 A 股数据，所有数据都已迁到 ClickHouse。此外，原先存在 Redis 和 DynamoDB 中的美股与期权数据，也一并归集到了 ClickHouse。得益于数据存储技术栈的统一，不同行情数据写入的目标端、以及数据查询的来源端都被标准化了。结果是上游的数据写入和数据清洗流程被大幅简化。具体变化如下：

* **历史行情存储统一到 ClickHouse**：原先存放在 PostgreSQL 中的沪深市场、港交所和新加坡交易所数据，以及存放在 DynamoDB 和 Redis 中的美股、期权和历史行情数据，全部迁移到了**阿里云上的 ClickHouse**。借助 ClickHouse 的列式存储优势，存储压缩率提升约 **5 倍**，显著降低了存储成本。此外，得益于 ClickHouse 出色的写入性能，单表写入速度相比 PostgreSQL 提升了 **10 倍**，轻松支撑美股与期权数据每秒数百万条的并发写入。

* **盘中行情存储用 ClickHouse 优化**：存储方案从**纯 Redis** 升级为 **Redis + ClickHouse 混合存储**。Redis 仍然是实时行情的主要存储介质，而 ticker 级别的数据写入升级到了 ClickHouse，降低了实时行情的存储成本。

* **用 ClickHouse 做行情分析，减少开发量**：借助 ClickHouse 内置的聚合函数，原先用于统计计算的定时任务被取代。所有市场成交明细得以无缝写入、数据可回溯测试、简单分析计算也能直接完成。数据分析与清洗复杂度的下降，显著简化了业务流程。

![clickhouse_new_architecture.png](https://clickhouse.com/uploads/clickhouse_new_architecture_c6e4d796d5.png)

## 业务价值

![business_result.png](https://clickhouse.com/uploads/business_result_1d230bb49d.png)

目前，Longbridge 已经用 ClickHouse 替掉了原先由 DynamoDB、PostgreSQL、Redis 加定时任务组成的架构。这次切换同时满足了三个关键要求：高并发数据写入、低成本存储，以及对简单分析与回测的支持。技术栈被简化，开发与运维压力显著下降，同时也带来了可观的性能提升。具体结果如下：

* **存储成本降低 4 倍**：原 PostgreSQL 实例的数据量为 500 GB，这还不包含美股与期权数据。迁移到 ClickHouse 后，借助列式存储和各种压缩算法，存储所有市场的数据只需 100 GB，存储成本降低 4 倍以上。

* **写入性能提升 10 倍**：在完全没有优化批写逻辑的情况下，ClickHouse 中原单表的数据写入速度已经是 PostgreSQL 的 10 倍，轻松支撑美股期权每秒数百万条的并发写入负载。预计在优化批写逻辑后还能进一步提升。

* **业务复杂度大幅下降**：ClickHouse 内置的窗口函数和聚合函数取代了旧架构，回测与分析不再需要查询 128 张 PostgreSQL 表再用代码做统计计算。这一变化把数据管理复杂度降低了 128 倍，单次请求查询的数据量提升 300% 以上，技术栈从三个系统收敛到一个。

## 结语

借助 ClickHouse，Longbridge Technology 在其行情数据业务中实现了多市场、多资产类别基础数据的结构与存储统一。依托 ClickHouse，Longbridge 落地了丰富的数据分析与回测功能。在量化回测、数据清洗和数据分析领域，Longbridge 正在持续推出新产品与创新。公司也期待以 ClickHouse 为基础，进一步扩展实时业务分析能力。

---

## 总结

- **先按数据特性选引擎，再谈优化。** 行情的写入是纯追加的、读取是按时间窗口扫描少数几列，这正是列式引擎的主场；PostgreSQL 的并发写入上限和 Redis 的弱查询能力都不是调参能解决的。
- **「每市场一套存储」是成本黑洞。** PostgreSQL + Redis + DynamoDB 的组合让每个市场、每种存储模型都要单独做清洗链路，运维与开发成本随市场数量线性增长——统一到一套引擎后，这部分成本直接归零。
- **压缩率就是成本本身。** 500 GB → 100 GB 的差异不是「省点磁盘」，而是列式存储 + 编码方式对低频行情这种高度重复数据的必然结果，直接体现在账单上。
- **Decimal 与 150+ 聚合函数是硬门槛。** 证券场景对价格精度和时间窗口计算有原生要求，靠应用层用浮点数和自定义脚本补齐，既慢又容易出错。
- **迁移可以借 DTS 这类工具省掉大量自研。** 多表合并、字段类型转换、增量同步都在链路里完成，128 张分表并成一张表这件事不需要写代码。
- **混合存储是务实的过渡形态。** 实时行情仍留在 Redis，ticker 级数据下沉到 ClickHouse，说明「统一到 ClickHouse」不等于「把 Redis 全部下线」——按访问模式分工比一刀切更划算。
