# 宣布 ClickHouse 全文搜索正式可用（GA）

> 原文标题：Announcing General Availability of ClickHouse Full-text Search
> 原文链接：https://clickhouse.com/blog/full-text-search-ga-release
> 发布日期：2026-03-10
> 原文作者：Melvyn Peignon

---

## 核心要点

- **全文搜索（Full-text Search）在 ClickHouse 中正式 GA**，以原生倒排索引的形式提供，面向大文本数据集做快速、可扩展的 token 搜索。
- **性能提升 7–10 倍**：冷查询相比传统做法快 7–10 倍，命中缓存的热查询还要更快。
- **实测数据**：GitHub Events（105 亿行）上，线性扫描 **193 秒**、Bloom filter **143 秒**、text 索引 **0.422 秒**。
- **在文本场景取代 Bloom filter**：Bloom filter 是概率型、granule 级、会误报、不支持多 token；text 索引是确定性的倒排索引，做行级精确匹配，官方明确称其为「大规模字符串匹配的推荐方案」。
- **代价明确**：写完索引后插入吞吐下降约 **50%**，索引体积远大于 Bloom filter（GitHub 数据集上 **215.84 GiB vs 7.04 GiB**），整体压缩率从约 9x 降到约 6x。
- **它不是相关性引擎**：不实现 TF-IDF、BM25，也不存位置信息，不做短语排名——要这些能力应继续用专门的搜索引擎。

## 导读

这篇文章宣布 ClickHouse 全文搜索结束 beta、正式可用于生产，并用一组可复现的数字说明它到底解决了什么问题。核心问题是：在数百亿行的日志/事件文本上做「按词过滤再立刻聚合」，过去只能靠线性扫描或 Bloom filter 跳过索引，前者太慢、后者会误报且只支持单 token。ClickHouse 的答案是在 MergeTree 里引入原生倒排索引（text 索引），把 token→行号的映射持久化，查询时先精确缩候选 granule 再聚合。文中给出 GitHub Events 上的三段对照实验、一份 50 TB 日志的基准（59 vCPU / 256 GB），以及 Ryft.io 与 Icite 两家客户的实测反馈，并划清了它与 Elasticsearch 这类相关性引擎的边界。

## TLDR; {#tldr}

* **ClickHouse 中的全文搜索现已 GA**，提供原生倒排索引，可在大型文本数据集上做快速、可扩展的基于 token 的搜索。
* **性能大幅提升**：冷查询相比传统做法最高快 **7–10 倍**，热查询提升更多。
* **为分析与可观测性而造**：在数十亿乃至数万亿行上做多 token 搜索并立刻聚合。
* **在文本负载上比 Bloom filter 更强**：结果确定性、可扩展性更好、规模化后查询性能显著更快。

> "借助 ClickHouse 全文搜索，与不带索引的查询相比，我们扫描的 granule 数量减少了 96%。在我们的基准工作负载上，查询延迟稳定地改善了近 7 倍。"

## 引言 {#introduction}

我们很高兴地宣布，ClickHouse 中的全文搜索现已正式可用，可用于生产环境。

这个里程碑标记着一段旅程的收官：把强大的原生文本搜索能力带进 ClickHouse。从最初构想开始，实现经历了多次迭代，每一轮都在改进性能、易用性，以及与 ClickHouse 整体架构的集成。

最近一段时间，我们的重点是确保在对象存储上也有足够强的性能，让 ClickHouse Cloud 用户能享受到开源用户早已习惯的速度与效率。为此我们做了一系列针对性优化，后续会另写一篇文章详细展开，并附上完整的基准结果。

在这篇公告里，我们会介绍全文搜索的核心收益、说明什么时候该用它，并演示它在真实场景中的表现。

## ClickHouse 全文搜索是什么？ {#what_is_full_text_search_in_clickhouse}

ClickHouse 的全文搜索以倒排索引的形式实现，思路类似 Lucene 等搜索技术。粗略地说，文本索引存储的是「token → 包含该 token 的行号」的映射。有了这个结构，ClickHouse 就能快速判断哪些行可能匹配某个（本身也由 token 组成的）搜索条件，而不必扫描一列里的每一个值。从根本上讲，这些索引加速的是**基于文本的过滤**。

Token 由称为「分词（tokenization）」的过程产生。在分词之前，还可以对字符串值施加预处理函数，改变字符串内容，从而改变最终的搜索行为，例如统一转小写以实现大小写不敏感搜索。举个例子：

![](https://clickhouse.com/uploads/fts_mar2026_image9_af8055e387.png)

当在某一列上定义了文本索引，这个分词过程会在**插入时**（或索引物化时）作用于该列的值，得到的 token→行映射被持久化存下来。查询时，同一套分词逻辑会作用于搜索字符串，随后用倒排索引高效地定位包含所需 token 的候选行。

因此，文本索引让字符串列上的单 token 与多 token 搜索都变得很快。除了普通字符串，文本索引也可以用在字符串数组、以及 map 的键和值上。

> 目前，文本索引还不能直接加速短语搜索——也就是一个 token 必须紧跟在另一个之后的场景。不过多 token 搜索仍可用于先把候选集收窄，再在剩余的 granule 上用常规的线性扫描做短语匹配。这样短语搜索也能间接受益。对短语搜索的直接加速已列入后续迭代计划。

如下面的例子所示，ClickHouse 中的分词与预处理可以用标准 SQL 表达式配置。用户可以控制被索引的数据和查询文本各自如何切分成 token，这会影响匹配行为和性能。例如可以用 n-gram 或 sparse n-gram 分词器来支持子串式匹配。不同的分词策略让用户能针对具体场景做取舍和调优。

后续会有一篇偏工程的博客，更详细地讲解这套机制如何实现在 ClickHouse 的列式架构之上，并给出与 ClickHouse 以往技术、以及其他更传统搜索引擎的基准对比。

## 什么时候该用全文搜索索引？ {#when_should_i_use_full_text_search_indices}

ClickHouse 的全文搜索是为规模化加速基于字符串的过滤而设计的。它对「在海量文本数据中搜索 token」的查询尤其有效——这类负载过去可能要靠[用 Bloom filter 跳数索引加速字符串匹配](https://clickhouse.com/docs/optimize/skipping-indexes#bloom-filter-types)。有了文本索引，用户可以在 `String` 列、字符串数组、以及 map 的键和值上高效搜索。对更多半结构化类型的支持还会继续演进。

> 历史上，用户在 ClickHouse 里加速字符串搜索用的是[基于 Bloom filter 的跳过索引](https://clickhouse.com/docs/optimize/skipping-indexes)。它确实有用，但 Bloom filter 是**概率型**的，工作在 granule 级别，意味着会产生误报，且只能回答很粗的集合归属问题——比如「某个 token 是否可能出现在这段数据里」。它还需要仔细调参，并且原生不支持多 token 搜索。文本索引走的是完全不同的路线：它在 token 之上构建**确定性的**倒排索引，存储行级信息，从而实现精确的 term 查找，索引本身不会带来误报。文本索引虽然比 Bloom filter 大，但在大规模文本语料上提供了显著更好的可扩展性与性能，现在已是**大规模字符串匹配的推荐方案**。

这让全文搜索非常适合「先过滤、再在超大数据集上聚合」的分析型负载。ClickHouse 的独特优势之一，就是能在数十亿甚至数万亿行上先搜索、然后立刻聚合。在同一个查询里搜索 PB 级数据并计算聚合，完全契合 ClickHouse 作为高性能分析数据库的核心长处。

可观测性是个自然的例子。在 ClickStack 里，[全文搜索已经被集成进来加速日志搜索](https://clickhouse.com/blog/whats-new-in-clickstack-january-2026#supporting-text-indices)。这类负载通常是先按特定词过滤日志，再做聚合、分组和可视化。日志数据不过是「恰好含有大量文本」的另一种分析数据。快速的 token 匹配加上实时分析，正是全文搜索为之而生的场景。

有一点必须说清楚：ClickHouse 的全文搜索**不是**什么。它不是相关性引擎，不实现 TF-IDF 或 BM25 之类的打分模型，也不存储位置信息来做高级短语排名。它的目的是加速基于 token 的过滤，而不是取代那些为丰富 NLP 和相关性驱动场景打造的专用搜索引擎。如果你需要复杂的排序和语言学特性，传统搜索引擎可能更合适；如果你需要在 TB 到 PB 级数据上做极快的 token 与字符串匹配，并叠加实时聚合与分析，ClickHouse 全文搜索就是为此专门打造的。

### 用户案例——Ryft.io {#user_story_ryftio}

在 beta 阶段，ClickHouse Cloud 用户已经开始在既有的生产负载上启用全文搜索，以验证规模化下的性能与易用性。

其中一家客户是 [Ryft.io](http://Ryft.io)，这个平台基于真实使用模式自动完成 Apache Iceberg 表的维护与合并（compaction），帮助团队保持湖仓高效、持续优化。客户提供查询日志，Ryft 分析表是如何被访问的，从而长期管理和优化它们。

![](https://clickhouse.com/uploads/fts_mar2026_image2_83f710867d.png)

在这套流程里，Ryft 现在用 ClickHouse 全文搜索来支撑对数亿条历史查询的自由文本搜索：

> "借助 ClickHouse 全文搜索，与不带索引的查询相比，我们扫描的 granule 数量最多减少了 96%。在我们的基准工作负载上，查询延迟改善了近 7 倍。这从根本上改变了自由文本搜索在我们查询分析引擎里的可用性。现在我们可以提供无缝的搜索体验，并清晰地展示 Ryft 长期带来的性能收益与优化价值。"
>
> Guy Gadon，Ryft 联合创始人兼研发副总裁

### 用户案例——Icite {#user_story_icite}

[Icite](https://icite.io) 为安全运营（Security Operations）而建，让团队获得针对身份的具体上下文，从而实现可靠、可扩展的威胁响应。它清晰呈现一个用户是谁、能访问什么、这种访问允许哪些操作、以及用户实际做了什么。最重要的是，它让团队能快速隔离并封堵访问，实时降低风险。

![](https://clickhouse.com/uploads/fts_mar2026_image10_8be51f0593.png)

> "ClickHouse 里的全文搜索从根本上改变了我们在日志数据上做搜索的方式。我们从多种来源摄入数百万条事件，把原始载荷存在一个 `String` 列里，过去用线性扫描做多词搜索要花 30 到 45 秒。有了新的倒排索引，同样的查询现在大约 400 毫秒就完成。这让我们无需引入额外基础设施、也无需在 ClickHouse 之外复制数据，就能在整个日志语料上提供快速、可交互的搜索体验。"
>
> Kevin Manson，Icite 首席云工程师

全文搜索现在正式可用，我们也期待更多客户在分析与可观测性负载上获得同样的收益。

## 我该怎么用全文搜索？ {#how_do_i_use_full_text_search}

启用全文搜索的方式，是在表上声明一个 text 索引。你选择要索引的列，然后指定一个 tokenizer 和一个可选的 preprocessor。tokenizer 控制值如何切分成 token；preprocessor 让你在分词之前转换输入，例如统一转小写以实现大小写不敏感搜索。索引还有一些高级调优选项，包括缓存，详见[文档](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes)。

（原文此处嵌入了一段 YouTube 视频：`https://www.youtube.com/embed/9zPmf1a_heU`）

在下面的例子里，我们给 GitHub Events 数据集加上 text 索引，该数据集在[我们的公开演示环境](https://sql.clickhouse.com/?query_id=6E6DUMHGX1TMG8XFCBRSE4)里可以访问。它有 100 亿行以上，每一行代表一次公开的 GitHub 事件，例如某个 issue、评论、watch 或跨所有仓库的 pull request。我们此前发表过[分析这个数据集的例子](https://clickhouse.com/demos/explore-github-with-clickhouse-powered-real-time-analytics)，但那是结构化分析；在这个体量上做文本密集的分析，历来要难得多。

```sql
CREATE TABLE github.github_events(
    ...
    body String,
    ...
    INDEX fts_body body TYPE text(
        tokenizer = splitByNonAlpha,
        preprocessor = lowerUTF8(body)
    ),
    INDEX bloom_body tokens(lower(body)) TYPE bloom_filter(0.01) GRANULARITY 8
)
ENGINE = MergeTree
ORDER BY (repo_id, event_type, created_at);
```

完整的建表语句见[这里](https://sql.clickhouse.com/?query=U0hPVyBDUkVBVEUgVEFCTEUgZ2l0aHViLmdpdGh1Yl9ldmVudHM)。

现在我们能很快回答一个问题：随着时间推移，"ClickHouse" 在 GitHub 评论里被提到的频率是多少？

> 这里所有查询都取 3 次运行中最快的一次（相当于热的文件系统缓存）。查询在 ClickHouse Cloud 的 32 核节点上执行。

首先，把 text 索引和 Bloom filter 都关掉，强制走线性扫描。即便有 ClickHouse 的并行能力，扫描数 GB 文本对交互式分析来说也还是太慢：

```sql
SELECT
    toStartOfMonth(created_at) AS month,
    count() AS count
FROM github.github_events
WHERE hasTokenCaseInsensitive(body, 'ClickHouse')
GROUP BY month
ORDER BY month ASC
SETTINGS enable_full_text_index = 0, use_skip_indexes = 0;
```

```shell
┌──────month─┬─count─┐
│ 2015-02-01 │     1 │
│ 2016-06-01 │    68 │
│ 2016-07-01 │    60 │
│ 2016-08-01 │    53 │
│ 2016-09-01 │    42 │
—omitted for brevity

119 rows in set. Elapsed: 193.018 sec. Processed 10.50 billion rows, 2.96 TB (54.40 million rows/s., 15.34 GB/s.)
```

> 注意我们用 [`hasTokenCaseInsensitive`](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#hasTokenCaseInsensitive) 函数来实现大小写不敏感匹配。

接下来，启用 Bloom filter 索引，仍然关掉 text 索引。这让性能有所改善，大约剪掉 80% 的 granule。

```sql
SELECT
    toStartOfMonth(created_at) AS month,
    count() AS count
FROM github.github_events
WHERE hasAny(tokens(lower(body)), ['clickhouse'])
GROUP BY month
ORDER BY month ASC
SETTINGS enable_full_text_index = 0, use_skip_indexes = 1, use_query_condition_cache = 0;
```

```shell
119 rows in set. Elapsed: 143.293 sec. Processed 2.16 billion rows, 729.00 GB (15.05 million rows/s., 5.09 GB/s.)
```

> 目前，要让 Bloom filter 索引起作用，查询里的表达式必须与索引定义中写的完全一致，即 `tokens(lower(body))`。

这里 Bloom filter 的开销有点出人意料。虽然扫描的数据量显著变少，性能改善却没那么戏剧化。虽然我们还能继续优化，但要拿到好结果需要调参。

最后，启用全文搜索索引。现在 ClickHouse 可以用倒排索引高效识别匹配的行，大幅减少需要读取的数据量：

```sql
SELECT
    toStartOfMonth(created_at) AS month,
    count() AS count
FROM github.github_events
WHERE hasToken(body, 'ClickHouse')
GROUP BY month
ORDER BY month ASC
SETTINGS use_query_condition_cache = 0;
```

```shell
119 rows in set. Elapsed: 0.422 sec. Processed 334.92 million rows, 1.36 GB (794.41 million rows/s., 3.23 GB/s.)
```

在这个例子里，查询既更简单又明显更快：我们写出自然的谓词，让索引去处理分词和预处理。结果是扫描的 granule 大幅减少、查询延迟发生量级跃变——把过去一次沉重的扫描，变成即使在数十亿行规模下也像交互一样的东西。

关于匹配支持的查询语法、以及 preprocessor 和 tokenizer 的更多细节，见[文档](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes)。

> 💡 **译注**：这三段对照实验的价值在于**它把「快多少」拆成了两个独立的量**——扫描的数据量和单行处理的成本。Bloom filter 把扫描量从 2.96 TB 压到 729 GB（约 1/4），耗时却只从 193 秒降到 143 秒（约 1/4 不到），因为每次命中都要把候选 granule 重新解压、逐行跑 `tokens(lower(body))` 这个表达式；而 text 索引直接把候选压到 1.36 GB，且无需再对每行求值，于是耗时降到 0.4 秒。所以评估跳数索引时，光看「剪枝率」是不够的——剪完之后每行还要付多少计算代价，往往才是决定性因素。

## 全文搜索到底快多少？ {#how_much_faster_is_full_text_search}

如上所示，全文搜索带来的性能提升可以非常可观。虽然这个例子只聚焦单个数据集上的单个词，具体结果也会随负载而变，但我们稳定观察到有意义的改善。对大多数真实场景的搜索查询，冷查询可以期待 7 到 10 倍的加速，热查询更快。

![](https://clickhouse.com/uploads/fts_mar2026_image5_b7f77b503c.png)

![](https://clickhouse.com/uploads/fts_mar2026_image8_f920b500b3.png)

![](https://clickhouse.com/uploads/fts_mar2026_image4_daa32d2b11.png)

为了更广泛地验证，我们在 ClickHouse Cloud 上用 59 vCPU、256 GB 内存，对 **50 TB 日志数据**做了全文搜索基准。除查询延迟外，我们还测量了存储开销和插入性能。索引引入了额外的写入成本，与不建索引相比，插入吞吐下降约 **50%**。但查询侧的收益是巨大的：冷查询最高快 10 倍，数据被缓存[到本地节点](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)时提升更大。与基于 Bloom filter 的方案相比，全文搜索在插入上通常略慢，但在查询时快出数倍。

下面的动画展示了在代表性负载上对端到端查询延迟的影响。

（原文此处是一段演示视频：`https://clickhouse.com/uploads/o11y_fts_aed2920d33.mp4`）

还有存储上的取舍。全文搜索索引比 Bloom filter 大，而两者都比不建索引大。直接对比 GitHub 数据集上的索引大小就能看出差别：

```sql
SELECT
    name,
    type,
    formatReadableSize(data_compressed_bytes) AS compressed_bytes,
    formatReadableSize(data_uncompressed_bytes) AS uncompressed_bytes
FROM system.data_skipping_indices
WHERE (`table` = 'github_events') AND (database = 'github') AND ((name = 'bloom_body') OR (name = 'fts_body'));
```

```shell
   ┌─name───────┬─type─────────┬─compressed_bytes─┬─uncompressed_bytes─┐
1. │ fts_body   │ text         │ 215.84 GiB       │ 223.13 GiB         │
2. │ bloom_body │ bloom_filter │ 7.04 GiB         │ 7.24 GiB           │
   └────────────┴──────────────┴──────────────────┴────────────────────┘

2 rows in set. Elapsed: 0.003 sec.
```

话虽如此，在 ClickHouse Cloud 里，存储成本通常只占基础设施总开销的一小部分。按约 **$25 / TB / 月**计算，即便索引相当大，在大规模分析负载里也很少成为成本主导项，而且整体压缩率依然很强。

举个例子，GitHub 这张表的压缩率在不计 text 索引时约为 **9x**，把 text 索引算进去后降到约 **6x**。

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS un_compressed_size
FROM system.columns
WHERE (`table` = 'github_events') AND (database = 'github');
```

```shell
┌─compressed_size─┬─un_compressed_size─┐
│ 477.09 GiB      │ 4.23 TiB           │
└─────────────────┴────────────────────┘

1 row in set. Elapsed: 0.004 sec.
```

在某些场景下仍有未解的问题，尤其是索引在可观测性负载中如何与节点级缓存、分布式缓存层相互作用。正因如此，我们还没有在 ClickStack 中把它设为默认，但我们预计不久会解决这些考量并扩大默认使用范围。

## GitSearch——一个全文搜索 demo {#gitsearch_a_full_text_search_demo}

上面的例子说明了机制和性能特征，但要真正理解全文搜索，最好的方式是亲手试。为方便起见，我们在同一个 GitHub Events 数据集上做了一个可交互的公开 demo：[GitTrends](https://gittrends.clickhouse.com/)。

![](https://clickhouse.com/uploads/fts_mar2026_image7_520bc9d605.png)

在 demo 里，你可以搜索任意技术名词，立刻看到它在所有公开 GitHub 仓库里被提及的趋势随时间如何变化。

（原文此处是一段演示视频：`https://clickhouse.com/uploads/Git_Trends_v2_354fb37e2f.mp4`）

你还可以进一步下钻到该技术出现的具体仓库，分析它在 issue 和 pull request 里如何出现，探索某个项目的关注度如何演变。你甚至能并排比较多种技术，作为理解开发者生态活跃度与势头的一个轻量替代品，类似 Google Trends。

![](https://clickhouse.com/uploads/fts_mar2026_image1_3870d680a5.png)

![](https://clickhouse.com/uploads/fts_mar2026_image6_9bdf472d6f.png)

这一切都由全文搜索驱动。对于想直接体验性能差异的人，UI 里还能在全文搜索、基于 Bloom filter 的搜索、以及线性扫描之间切换，让你实时看到每种方式的影响。

和我们所有公开 demo 一样，我们会持续更新数据集（每小时），让用户免费享受 GitHub 分析。

## 结语 {#conclusion}

我们很高兴地宣布，ClickHouse 中的全文搜索现已正式可用，可用于生产环境。经过多轮迭代和大量性能工作——包括针对 ClickHouse Cloud 对象存储的优化——我们期待用户开始享受规模化的、快速的原生文本搜索。

为庆祝 [GA 发布，我们将在 3 月 11 日与工程团队一起举办一场网络研讨会](https://clickhouse.com/company/events/202602-EMEA-AMER-Webinar-FullTextSearch)，更深入地拆解全文搜索的内部实现、设计决策和基准结果。

我们期待看到社区如何把这项强大的新能力应用到分析、可观测性以及更多领域，也期待听到随之而来的成功故事。

---

## 立即上手

想知道 ClickHouse 在你的数据上跑起来是什么样？几分钟就能开始使用 ClickHouse Cloud，并获赠 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-95-get-started-today-sign-up&utm_blogctaid=95)

---

## 总结

1. **GA 的标志是「能在对象存储上跑出同样速度」**：开源版早就可用，真正卡住生产落地的是 S3 上的延迟；这次 GA 的重点正是那批针对性优化，因此 Cloud 用户的体验才是判断标准。
2. **该用它替换 Bloom filter 的地方**：文本列上的等值/多 token 过滤，尤其是「过滤 + 聚合」写在同一个查询里的分析负载。确定性、无假阳性、支持多 token 是三个关键差异。
3. **别指望它做相关性排序**：没有 TF-IDF / BM25、不存位置信息，短语搜索目前只能靠多 token 收窄候选后再线性扫描。需要排名与语言学特性时，Elasticsearch/OpenSearch 仍是正确工具。
4. **写入与存储的代价要提前算**：插入吞吐约降 50%，GitHub 数据集上 text 索引 215.84 GiB，是 Bloom filter 的 30 倍以上，整体压缩率从 9x 降到 6x。按 $25/TB/月，存储通常不是瓶颈，但摄取链路的余量必须留够。
5. **一个容易踩的坑**：Bloom filter 需要查询表达式与索引定义逐字一致（`tokens(lower(body))`）才生效，而 `hasTokenCaseInsensitive` 这类函数写法会直接绕过索引——同一份数据，写法不同结果就差 300 倍。
