# DENIC 借助 ClickHouse 把查询时间提升 10 倍

> 原文标题：DENIC Improves Query Times By 10x with ClickHouse
> 原文链接：https://clickhouse.com/blog/denic-improves-query-times-by-10x-with-clickhouse
> 发布日期：2022-07-11
> 原文作者：Christian Petrasch and Robin Gontermann

---

## 核心要点

- DENIC 运营 `.de` 顶级域，管理超过 **1720 万**个域名，以**非营利**方式运营；数据科学团队用 ClickHouse 搭建了统一的分析集群。
- 选型先试过 Hadoop 与 Spark：性能尚可但**运维负担过重**；云方案因数据隐私保护不可选；最终因「单机占用小、集群可扩」而选 ClickHouse。
- 数据模型是**去规范化 + 数组列**：一行承载一个域名的状态，最多 5 个 holder 存进 `Array(String)`；`>2000 万`个域名、每个域名 `<1000` 个时间戳。
- 表结构用 `ReplicatedMergeTree`，按 `substring(domain, 1, 1)` 分区、按 `(domain, timestamp)` 排序，保证同一域名落在同一分片。
- 用「当前状态表 + `LIMIT 1 BY domain`」替换「全历史表的 `max(timestamp)` 子查询」，配合 `ARRAY JOIN` 把 `hasAny` 换成更高效的 `IN`，查询从 **5 分钟降到约 30 秒**。
- 两个被放弃的方案值得记住：`AggregatingMergeTree` + `argMaxState` 全列版本连 **128 GB 内存**都不够；`ReplacingMergeTree` 物化视图有效，但最终改用普通表 + 插入维护，效果相当。

## 导读

这是一篇少见的「查询优化踩坑记」：德国域名管理机构 DENIC 要把约 2000 万个域名的历史状态按时序做去规范化存储，最初一条「选出被更新 holder 对应的最新域名状态」的查询要跑 5 分钟。文章完整记录了三次失败的尝试（物化视图内存炸掉、ReplacingMergeTree 的异步去重边界）和最终奏效的两步改写——用当前状态表替代全历史扫描、用 `ARRAY JOIN` 把数组 `hasAny` 变成集合 `IN`。读完你能拿到一条可复用的诊断路径：先定位「扫了全表的子查询」，再把「逐事件过滤」换成「整条时序过滤」。

---

_我们欢迎 DENIC 的数据科学产品负责人 Christian Petrasch 与业务数据分析师 Robin Gontermann 作为客座作者来到本博客。往下读，了解 DENIC 为什么选择 ClickHouse 来支撑他们的数据科学平台，从而能够分析来自广泛来源的数据。_

DENIC eG [（Deutsches Network Information Center）](https://www.denic.de/) 管理并运营 `.de`——互联网上的德国命名空间。凭借超过 1720 万个域名的组合，它是全球最大的顶级域注册管理机构之一。DENIC 以非营利方式运营，提供支持 `.de` 顶级域下网站与 Web 服务快速、安全、可靠访问的服务。DENIC 运营的东西包括一个全球分布的域名服务器网络，并负责 `.de` 域名的注册管理，含域名数据库、注册系统和信息服务。

为了持续改善互联网社区的用户体验，DENIC 越来越聚焦于数据分析。数据科学团队搭建了一个专门的数据分析集群，能够组合并分析来自广泛信息源的数据。

## 背景

与我们分析相关的数据目前分散在关系型数据库、服务器日志数据和各种其他来源中。这些来源本来已用于监控与系统改进。但这些工具的分析能力有限，跨大量来源的交叉评估代价高昂、甚至完全不可行，因为它们往往得靠人工执行和解读。

在开发数据科学平台的头几步，我们用的是基于关系型 DBMS 的数据库。来自不同数据源的数据由运行在 Kubernetes 上的容器里的 Python agent 汇总，结果写入数据库的目标表，再作为 Grafana 仪表盘的数据源。

这种做法导致了相当多的目标表和容器：一方面难以管理，另一方面也变得有些过度复杂。

关系型数据库在较大数据量下也只适用到有限的程度，因为一条查询的处理时间可能长达几分钟到几小时。这对仪表盘来说显然太久了，而且会给注册数据库带来压力，可能导致生产环境受限。

## 试过 Hadoop 和 Spark 之后，我们选了 ClickHouse

由于 DENIC 的数据科学平台当时还处在早期，团队也很小、只有三个人，所以必须同时考虑运维投入和方案性能。最初用基于文件的数据库（如 Hadoop）和分布式数据处理系统（如 Spark）做的测试显示性能扎实，但运维投入太大。云方案运维投入较小，但由于数据隐私保护而无法考虑。

因此必须新建一个平台，既要高效、运维投入小，同时运行成本也要低。

网络调研显示，列式数据库可能走得通。这类数据库就是为在大数据量上做快速查询而生的，看起来非常契合我们的目的。通过若干案例研究和会议演讲，数据科学团队注意到了 ClickHouse。

初步测试与一个 PoC 表明，ClickHouse 在集群运行模式下很好地满足了 DENIC 的要求，而且只需要很小的服务器占用，这使它具备成本效益。

Datascience@DENIC 的部署结构如下：

![Untitled.png](https://clickhouse.com/uploads/Untitled_5d98810565.png)

## 我们的一个用例与挑战

我们的用例之一是设计一张 ClickHouse 表，由 DENIC 注册数据库中的多个实体喂数据。数据（`<1,000,000` 条/天）由注册数据库的 REST 接口以时序事件形式提供，一个 Python agent 每天拉取、处理并写入 ClickHouse 集群。

按照注册数据库的数据结构，域名和关联的 holder 数据是由 REST 接口分别提供的。但为了更好地利用 ClickHouse 集群的优势，域名与 holder 信息被去规范化写入同一张表。每个域名最多有 5 个 holder，而任意数量的域名都属于同一个 holder。由于一个事件中与域名相关的信息要映射到一行里，关联的 holder 信息必须以数组形式存储。只有当域名或其 holder 属性发生变化时，才会为这个域名写入一行新记录。

这意味着每个域名都有自己独立的时间戳，因而构成自己的一条时间序列。与常见的时间序列问题（少量不同序列、大量时间戳）相反，DENIC 的时间序列建模是这样的：

大量不同的域名（`>20,000,000`），每个域名的时间戳相对很少（`<1000`）。总体上，ClickHouse 集群中这张表的数据结构如下：

```
CREATE TABLE IF NOT EXISTS database.domain_table ON CLUSTER ds_cluster
(
  domain String,
  reg_acc_id Nullable(Int32),
  previous_reg_acc_id Nullable(Int32),
  contact_code Array(String),
  denic_code Array(String),
  holder_country_code Array(String),
  holder_city Array(String),
  holder_address Array(String),
  holder_postal_code Array(String),
  holder_name Array(String),
  holder_person_type Array(String),
  holder_person_type_was_incorrect Array(UInt8),
  holder_company_type Array(String),
  addresscheck_correction_code Array(String),
  addresscheck_address Array(String),
  addresscheck_postal_code Array(String),
  addresscheck_city Array(String),
  domain_ace String,
  domain_category Array(String),
  is_idn_domain UInt8,
  is_locked UInt8,
  is_vchecked UInt8,
  verified_by Int32,
  registration_status LowCardinality(String),
  event LowCardinality(String),
  business_operation Array(String),
  rr_dnskey_algorithm Array(Int16),
  rr_dnskey_flags Array(Int16),
  rr_dnskey_protocol Array(Int16),
  rr_mx_owner Array(String),
  rr_mx_dname Array(String),
  rr_mx_preference Array(Int16),
  rr_a_owner Array(String),
  rr_a_address Array(String),
  rr_aaaa_owner Array(String),
  rr_aaaa_address Array(String),
  rr_ns_dname Array(String),
  rr_ns_address Array(String),
  rr_ns_ip_type Array(Int16),
  timestamp DateTime64(6,'Europe/Berlin')
)
 ENGINE ReplicatedMergeTree('/ch/database/tables/{layer}-{shard}/event_data', '{replica}')
 PARTITION BY substring(domain, 1, 1)
 ORDER BY (domain, timestamp);
```

为了创建这个数据结构，Python agent 必须把域名和 holder 这两个实体关联起来。当 holder 信息发生变化时，必须从 ClickHouse 集群里选出相应有效的域名状态，并以更新后的 holder 信息作为新记录写回数据库。这条查询很耗时，占掉了 agent 总运行时的一大部分。

```
SELECT *
FROM database.domain_table_distributed
WHERE hasAny(denic_code, ['id1','id2',...]) AND ((domain, timestamp) GLOBAL IN (
    SELECT
        domain,
        max(timestamp)
    FROM database.domain_table_distributed
    GROUP BY domain
))
```

_`hasAny` 过滤器里的 `'id1'`… 覆盖的是当天被更新的 holder 的 id。每天最多有几千个 holder 被更新。_

为了不给注册数据库施加如此重的负载，ClickHouse 集群的初始填充必须以逐日迁移的方式进行。

## 艰难地学习

在存下几百万条数据记录之后，第一批明显的问题出现了。处理 REST 接口送来的数据变得明显更慢。那条「选出与 holder 更新相关的域名状态」的查询大约要花 5 分钟。调查这个行为后可以确定：随着数据量增长，耗时会越来越长，这在未来不可持续。

寻找对策时我们试了各种选项，比如用不同的 ClickHouse 引擎配合物化视图来支撑我们的用例。这条学习曲线相当陡峭、也相当难，因为物化视图有一些需要留意的怪癖，最终导致我们放弃了这个选项。

于是有了一个想法：创建一个物化视图，让查询在其上变快。

第一次试验用 `AggregatedMergeTree` 引擎建物化视图，结合所需列上的 `argMax`。在缩减列数的情况下做初步测试，带来了显著的性能提升（2 倍）。

```
CREATE MATERIALIZED VIEW database.aggregated_mv_test on cluster ds_cluster
ENGINE = ReplicatedAggregatingMergeTree('/ch/database/tables/{layer}-{shard}/aggregated_mv_test', '{replica}')
PARTITION BY substring(domain, 1, 1)
ORDER BY (domain)
POPULATE
AS
SELECT
  argMaxState(reg_acc_id, toFloat64(timestamp)) as reg_acc_id,
  argMaxState(contact_code,toFloat64(timestamp)) as contact_code,
  argMaxState(denic_code,toFloat64(timestamp)) as denic_code,
  argMaxState(holder_country_code,toFloat64(timestamp)) as holder_country_code,
  domain,
  argMaxState(domain_ace,toFloat64(timestamp)) as domain_ace,
  maxState(toFloat64(timestamp)) as latest_timestamp
 from
database.domain_table
group by domain;
```

然而用上全部所需列来测试时，资源开销太大。即便 128 GB 内存也不够，所以这个选项被放弃了。

第二次尝试用了 `ReplicatedReplacingMergeTree` 引擎。它按域名排序、按时间戳做版本控制。较旧的、完全相同的记录版本（也就是非当前的域名记录）会被引擎自动删除。这样就得到一个大部分只含当前数据的物化视图。由于删除过程是异步在后台跑的，查询里仍然需要做状态判定。另外还必须确保数据不再由 Distributed 表引擎随机分布，而是让相同的域名存到同一个分片上，因为替换过程只在同一分片内生效。结果是同样的性能提升（2 倍），得益于记录数量大幅减少。此外整体资源占用也少得多。

最后我们得出结论：用一张普通表，引擎为 `ReplicatedReplacingMergeTree`，靠插入来维护。它同样按域名排序、按时间戳做版本控制。同一域名较旧的时间序列记录会被筛掉。如果导入数据时出错，Python agent 会删掉该天错误插入的数据，并重启那一天的集成流程。

这让查询运行时间从 5 分钟改善到 3 分钟。

已经是很好的改善了，但按 ClickHouse 的标准看仍然很久，尽管查询本身很复杂。不过，随着数据持续填充，查询运行时间的增长变得比以前平缓得多。

## 从某处伸来的援手

我们直接通过 LinkedIn 联系了 ClickHouse，因为他们对各种用例都感兴趣。我们就这样接触到了 ClickHouse 的支持团队，并与他们一起定位到了查询中代价高昂的部分。

尤其是子查询结合 `GLOBAL IN` 的部分非常耗时，因为它们不带过滤条件扫了整张表。

ClickHouse 的想法是：在子查询里不再过滤单个时间序列事件，而是**过滤出完整的整条时间序列**，只选出那些至少有一次涉及受影响 holder 的序列。此外，不用 `max(timestamp)`，改用 `LIMIT 1 BY domain` 还能进一步节省查询时间。

```
WITH current_domains AS
    (
        SELECT *
        FROM database.current_domain_table_distributed
        WHERE domain GLOBAL IN (
            SELECT DISTINCT domain
            FROM database.current_domain_table_distributed
            WHERE hasAny(denic_code, [id1,...])
        )
        ORDER BY
            domain ASC,
            timestamp DESC
        LIMIT 1 BY domain
    )
SELECT *
FROM current_domains
WHERE hasAny(denic_code, [id1,...])
```

运行时间显著改善到约 1 分钟。

在后续处理中又定位到：现在内置的域名过滤成了查询运行时间的瓶颈。尤其是 `denic_code` 的数组过滤贡献很大。最终我们借助一个 `ARRAY JOIN` 解决了这个问题，从而能用更高效的 `IN` 操作替代 `hasAny`。

```
WITH current_domains AS
    (
        SELECT *
        FROM database.current_domain_table_distributed
        WHERE domain GLOBAL IN (
            SELECT DISTINCT domain
            FROM database.current_domain_table_distributed
            ARRAY JOIN denic_code as id
            WHERE id in [id1,... ]
        )
        ORDER BY
            domain ASC,
            timestamp DESC
        LIMIT 1 BY domain
    )
SELECT *
FROM current_domains
WHERE hasAny(denic_code, [id1,...])
```

总结一下，查询运行时间从 5 分钟优化到了约 30 秒。即使导入了数亿条数据记录、每天有数千个 holder 更新，这个水平也能保持得同样好。

{{< figure src="/images/posts/clickhouse/blog-0441-denic-improves-query-times-by-10x-with-clickhouse/01-flow.svg" caption="DENIC 查询优化的四步收敛：先消除不带过滤扫全表的子查询，再替换数组过滤的实现，5 分钟降到约 30 秒。" >}}

## 结语

ClickHouse 及其性能（即便在小集群上）在 DENIC 建设数据科学平台的过程中提供了广泛支持，而它的可扩展性也保证这套方案未来是可持续的。我们借这个机会感谢 ClickHouse 及其支持团队给予的出色帮助。

> 💡 **译注**：为什么把 `hasAny(denic_code, [...])` 改成 `ARRAY JOIN` + `IN` 会有数量级的差别？`hasAny` 是一个**数组标量函数**，它对每一行都要把数组里的每个元素与待查 id 列表逐项比较，无法利用主键排序，也基本无法向量化成一次集合查找；而 `ARRAY JOIN` 把数组列**展开成多行**，`id in [id1,...]` 就变成了对单值列做集合判断，可以走哈希集合查找，代价与数组长度近似线性而常数极小。更关键的是这一步发生在子查询里——它决定了「要扫多少行」，而不是「每行花多少时间」，所以收益被放大到了整条外层查询上。反过来说，这个改写能成立的隐含前提是：`ARRAY JOIN` 会让 `DISTINCT domain` 前的行数变多，如果不是先按 `domain` 去重再展开，中间结果反而会膨胀。这也解释了为什么他们是分两步改的——先改「过滤整条时序」的语义，再改「如何过滤」的实现。

## 总结

- **平台选型要算总账**：Hadoop/Spark 性能够但运维太重，云方案运维轻但隐私不允许；ClickHouse 的胜出理由是「集群模式下满足需求 + 服务器占用小」，而不是单一维度的性能。
- **去规范化换查询性能**：把最多 5 个 holder 压进数组列、让一行等于一个域名的一次状态，代价是写入侧要由 Python agent 做实体关联，收益是查询不用跨表 join。
- **分区键与排序键要服务分片策略**：按 `substring(domain, 1, 1)` 分区、按 `(domain, timestamp)` 排序，配合 Distributed 表按域名分布，才能保证同一域名总落在同一分片——这是 `ReplacingMergeTree` 去重能生效的前提。
- **物化视图不是万能药**：`AggregatingMergeTree` + `argMaxState` 的全列版本连 128 GB 内存都吃不消；`ReplacingMergeTree` 物化视图有效，但异步删除意味着查询里仍要保留状态判定，最终他们选择用普通表 + 插入维护，拿到同样的 2 倍提升。
- **优化的顺序比技巧更重要**：先消除「不带过滤扫全表」的子查询（5 分钟 → 3 分钟 → 1 分钟），再替换过滤实现（1 分钟 → 30 秒）。跳过第一步直接调函数写法，收益会小得多。
- **人工排查是最后手段**：前三轮改写都只拿到 2 倍，真正的突破口来自与 ClickHouse 支持团队一起把「昂贵的部分」精确定位到那个 `GLOBAL IN` 子查询。
