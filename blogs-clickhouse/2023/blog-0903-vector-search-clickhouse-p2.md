# 用 ClickHouse 做向量检索（下）：20 亿条嵌入的实测

> 原文标题：Vector Search with ClickHouse - Part 2
> 原文链接：https://clickhouse.com/blog/vector-search-clickhouse-p2
> 发布日期：2023-05-31
> 原文作者：Dale McDiarmid

---

## 核心要点

- 判断标准很明确：**只要你的向量查询还需要配合元数据过滤、聚合、join，或者数据集大到装不进内存，ClickHouse 就是合适的**；反过来，纯内存小数据集 + 几千 QPS 以上，专门的向量索引更合适。
- 用 LAION 5B 的英文子集跑了真实测试：**22 亿行、44 亿个 768 维向量**，单节点 60 核 / 240 GB 内存，在 1000 万行上做一次全表 `L2Distance` 扫描只需 **1.5 秒**（每秒 654 万行、21.45 GB/s）。
- 浮点向量很难压：`Array(Float32)` 用 ZSTD 只能压到 **1.56 倍**，把 level 提到 3 也只到 1.71；改用 **bfloat16 截断**（保留高 16 位、低位补零）后压缩比升到 **2.11**，冷查询从 111.857 秒降到 71.362 秒。
- SQL 才是真正的差异点：同一个查询里，元数据条件把 1 亿行的距离计算砍到 **不到 700 万行**（2 秒完成）；倒排索引再加一层过滤，把候选从 9382 万行压到 3296 万行，耗时从 **6.19 秒降到 3.55 秒**。
- 实验性的 **Annoy 索引**能把查询从约 24 秒降到 **1.4 秒**，代价是建索引时插入 1 亿行要多花 17 分钟（27 分钟 vs 10 分钟），并且召回率不再有保证。
- **UDF** 可以把 CLIP 模型封装成 SQL 函数：`embedText('a sleepy ridgeback dog')` 和 `embedImage('https://...')` 直接写在 `SELECT` 里；配合 `executable_pool`，首次调用 13.4 秒，之后只要 0.317 秒。

## 导读

这是 ClickHouse 向量检索系列的下半篇，把上半篇的概念全部落到实处。作者用公开的 LAION 5B 英文子集建了一张 22 亿行的表，从下载、准备 Parquet、建表、灌数据、选距离函数一路做到查询与调优，中间每一步都给了可复现的 SQL 和真实耗时。文章最有价值的部分不是「ClickHouse 能存向量」这个事实，而是它揭示了向量数据库的一个隐含成本：一旦你要把向量和业务元数据一起过滤，专门索引往往就无能为力了。而 ClickHouse 的答案朴素得多——把距离计算当成一个普通的 SQL 函数，剩下的交给列存、压缩和并行。文中也诚实交代了实验性 Annoy 索引的边界、bfloat16 精度损失的验证方式，以及 UDF 该怎么配。

---

## 目录

- [引言](#introduction)
- [什么时候该用 ClickHouse 做向量检索？](#when-should-i-use-clickhouse-for-vector-search)
- [搭一个示例](#setting-up-an-example)
  - [LAION 数据集](#the-laion-dataset)
  - [用 CLIP 模型生成嵌入](#using-the-clip-model-to-generate-embeddings)
  - [准备待加载的数据](#preparing-the-data-for-loading)
- [在 ClickHouse 中存储向量](#storing-vectors-in-clickhouse)
  - [Schema 与加载过程](#schema-and-loading-process)
  - [压缩带来的存储表现](#storage-performance-with-compression)
- [在 ClickHouse 中检索向量](#searching-vectors-in-clickhouse)
  - [选择距离函数](#choosing-a-distance-function)
  - [生成输入向量](#generating-an-input-vector)
  - [串起来](#putting-it-all-together)
- [SQL 带来的好处](#the-benefits-of-sql)
  - [用元数据过滤](#filtering-with-metadata)
  - [用元数据聚合](#aggregating-with-metadata)
  - [使用倒排索引](#using-inverted-indices)
- [进阶特性](#advanced-features)
  - [近似最近邻（Annoy）](#approximate-nearest-neighbour-annoy)
  - [用户自定义函数（UDF）](#user-defined-functions-udfs)
  - [进一步压缩](#improving-compression)
  - [向量数学的彩蛋](#bonus-vector-fun)
- [结论](#conclusion)

## 引言 {#introduction}

本文继续我们的向量检索系列，建立在[上一篇](https://clickhouse.com/blog/vector-search-clickhouse-p1)之上——那一篇概述了什么是向量检索、它与历史上基于倒排索引的做法有何关系、目前在哪些用例中能带来价值，以及一些高层次的实现方案。本文则通过实践示例，详细探讨向量检索与 ClickHouse 的关系，并回答一个问题：「什么时候该用 ClickHouse 做向量检索？」

示例使用一个 ClickHouse Cloud 集群，共 60 核，每个节点 240GB 内存。不过这些示例在同等规模的自管理集群上也应当可以复现。或者，现在就[开通你的 ClickHouse Cloud](https://clickhouse.cloud/signUp) 集群，领取 300 美元额度——基础设施交给我们，你只管查询！

## 什么时候该用 ClickHouse 做向量检索？ {#when-should-i-use-clickhouse-for-vector-search}

ClickHouse 是一个实时 OLAP 数据库，提供完整 SQL 支持和大量函数来帮助用户编写分析型查询。其中一些函数和数据结构能执行向量之间的距离运算，这让 ClickHouse 可以作为向量数据库使用。

得益于完全并行化的查询流水线，ClickHouse 能非常快地处理向量检索操作——尤其是在对所有行做线性扫描的精确匹配时，处理速度可与专门的向量数据库比肩。

压缩率高，且可通过自定义压缩编解码器调节，使超大数据集得以存储与查询。ClickHouse 不受内存限制，因而可以查询包含嵌入的多 TB 级数据集。

计算两个向量距离的能力只是另一个 SQL 函数，可以与更传统的 SQL 过滤和聚合能力有效结合。这样一来，向量就能和元数据、甚至富文本存于一处、一同查询，从而支撑起广泛的应用场景。

最后，ClickHouse 的近似最近邻（ANN）索引等实验性能力支持更快的近似向量匹配，这是一个很有前景的方向，旨在进一步增强 ClickHouse 的向量匹配能力。

总结来说，只要满足以下任一条件，ClickHouse 就是一个有效的向量检索平台：

* 你希望把向量匹配与元数据过滤、和/或聚合、join 能力结合起来
* 你需要在超大向量数据集上做线性距离匹配，并希望把这项工作并行、分布到众多 CPU 核上，而不需要额外的开发或配置
* 你的向量数据集规模使得「只靠内存索引」在成本或硬件可得性上都不可行
* 你希望在查询向量时享有完整的 SQL 支持
* 你已经有现成的嵌入生成流水线来产出向量，不需要存储引擎原生具备这个能力
* 你的相关数据已经在 ClickHouse 里，不想为了几百万个向量去承担学一个新工具的开销与成本
* 你主要需要的是快速、并行化的精确向量匹配，而（暂时！）不需要生产级的 ANN 实现
* 你是经验丰富或充满好奇的 ClickHouse 用户，相信我们会不断改进向量匹配能力，并愿意参与这段旅程

尽管这覆盖了广泛的用例，但在某些情况下 ClickHouse 可能不是合适的向量存储引擎，你或许该考虑 [Faiss](https://github.com/facebookresearch/faiss) 或专门的向量数据库这类替代方案。目前来看，如果满足以下情况，ClickHouse 作为向量检索引擎可能收益较小：

* 你的向量数据集很小，能轻松装进内存。ClickHouse 处理小数据集的向量检索当然毫无问题，但可能比你实际需要的能力更强。
* 你的向量之外没有附带元数据，只需要距离匹配与排序。如果拿向量检索结果去 join 其他元数据没有意义，而数据集又小，那么如上所述，ClickHouse 可能强过你真正所需。
* 你的 QPS 非常高，超过每秒几千次。这类场景通常数据集能装进内存，且要求匹配时间在几毫秒级。ClickHouse 能承接这类负载，但一个简单的内存索引大概就够了。
* 你需要开箱即用的嵌入生成能力，即在插入和查询时都集成了模型。Weaviate 这类向量数据库正是为此类需求专门设计的，可能更合适。

带着这些认识，我们来探索 ClickHouse 的向量能力。

## 搭一个示例 {#setting-up-an-example}

### LAION 数据集 {#the-laion-dataset}

如上一篇所述，向量检索作用于嵌入——即表示上下文含义的向量。嵌入的生成方式是把图片或文本等原始内容送进预训练的机器学习模型。

本文使用一套公开可下载的现成嵌入，名为 [LAION 50 亿测试集](https://laion.ai/blog/laion-5b/)。我们选它，是因为在撰写本文时，我们认为它是可用于测试的最大公开预计算嵌入数据集。它包含互联网上数十亿张公开图片及其描述的 768 维嵌入，这些数据来自一次公开的网络爬取。该数据集明确以「大规模测试向量检索」为目的而创建，同时附带元数据，而这些元数据恰好能说明如何把 ClickHouse 的通用分析能力与向量检索结合起来。

在 LAION 数据集中，每张图片和它的描述各生成了一个嵌入——也就是说每个对象有两个嵌入。本文只聚焦英文子集，它被裁剪到 22 亿个对象。虽然每个对象有两个嵌入（分别对应图像和描述），但我们把每对嵌入作为 ClickHouse 中的一行存储，于是总共接近 22 亿行、44 亿个向量。对每一行，我们把元数据作为列一并存入，记录图像尺寸、图像相似度以及描述嵌入等信息。这个相似度是余弦距离，可用来找出「描述与图像在概念上不匹配」的对象，从而在查询时把这些对象过滤掉。

我们要感谢原作者在整理这份数据集、为公众产出嵌入上所付出的努力。建议大家读一读这份数据集的完整[生成过程](https://laion.ai/blog/laion-5b/)，它克服了不少颇具挑战的数据工程难题，比如在合理的时间、可接受的成本下高效地下载并缩放数十亿张图片。

### 用 CLIP 模型生成嵌入 {#using-the-clip-model-to-generate-embeddings}

这些 LAION 嵌入由 ViT-L/14 模型生成，该模型由 LAION 用 [openCLIP](https://laion.ai/blog/large-openclip/) 训练，后者是 [OpenAI 开发的 CLIP 模型](https://openai.com/research/clip)的开源实现。这不是个便宜的过程！在 4 亿张图片上，它花了大约 30 天，需要 592 张 V100 GPU（在 AWS 按需实例上约 100 万美元）。

CLIP（Contrastive Language–Image Pre-training，对比语言-图像预训练）是一个多模态模型，意味着它被设计用于训练多种相互关联的数据类型，例如图像与关联文本。CLIP 在学习「文本的视觉表示」方面被证明有效，在 OCR、地理位置识别、动作识别上都有不错的表现。在图像编码上，CLIP 的作者使用了 Resnet50 和 Vision Transformer（ViT）；在文本编码上使用了一个类似 GPT-2 的 transformer。产出的嵌入表现为两组彼此分开的向量。

训练过程的关键结果是：这两种数据类型的嵌入是可比较的——如果一张图像的向量与一段描述的向量彼此接近，就可以认为它们在概念上相似。对于一个像 CLIP 这样的好模型，一张图像向量与它关联的描述向量之间，距离会很近，或者说余弦相似度会很高、接近 1。下面的图展示了这一点：T1 是第一张图像描述的嵌入表示，I1 是图像本身的编码。这意味着在训练过程中，我们想要最大化这个矩阵的对角线，即图像与文本重合的位置。

作为后处理步骤，作者丢弃了与文本描述余弦相似度低于 0.28 的图像，从而过滤掉描述与图像不对应的低质量结果。再按图像尺寸、描述长度、可能的违规内容做进一步过滤，并去除重复，最终把超过 50 亿条的数据集裁到了 22 亿条。

![CLIP 预训练中图文嵌入的对齐](https://clickhouse.com/uploads/clip_pretrain_6be92ed159.png)
_图源：https://openai.com/research/clip_

### 准备待加载的数据 {#preparing-the-data-for-loading}

LAION 数据集可以从多个来源下载。我们选择英文子集，使用 [Hugging Face 托管的版本](https://huggingface.co/datasets/laion/laion2b-en-vit-l-14-embeddings)。该服务依赖 Git Large File Storage（LFS），需要先安装客户端才能下载文件。装好之后，下载只需要一条命令。为此请确保至少有 20TB 可用磁盘空间。

```sql
git lfs install
git clone https://huggingface.co/datasets/laion/laion2b-en-vit-l-14-embeddings
```

下载下来包含三个文件夹：其中两个以 `npy` 格式（本质上是一种多维数组格式）存放图像和描述的嵌入，第三个目录包含 Parquet 文件，存放每对图像与描述的元数据。

```bash
ubuntu@ip-172-31-2-70:/data$ ls -l ./laion2b-en-vit-l-14-embeddings
total 456
drwxrwxr-x 2 ubuntu ubuntu  77824 May 16 12:28 img_emb
drwxrwxr-x 2 ubuntu ubuntu 110592 May 16 12:27 metadata
drwxrwxr-x 2 ubuntu ubuntu 270336 May 16 12:28 text_emb
```

要把这些数据加载进 ClickHouse，我们希望每个嵌入对产出一行，并带上元数据做补充。这需要一个流程，把每个对象各自的嵌入与元数据合并起来。考虑到 ClickHouse 里的向量可以表示为一个 Float 数组，这个流程产出的一行 JSON 可能长这样：

```json
{
 "key": "196060024",
 "url": "https://cdn.shopify.com/s/files/1/1194/1070/products/s-l1600_16_-_Copy_110x110@2x.jpg?v=1477414012",
 "caption": "MERCEDES BENZ G65 RIDE-ON TOY CAR WITH PARENTAL REMOTE |  CHERRY",
 "similarity": 0.33110910654067993,
 "width": "220",
 "height": "147",
 "original_width": "220",
 "original_height": "147",
 "status": "success",
 "NSFW": "UNLIKELY",
 "exif": {
   "Image Orientation": "Horizontal (normal)",
   "Image XResolution": "72",
   "Image YResolution": "72",
   "Image ResolutionUnit": "Pixels/Inch",
   "Image YCbCrPositioning": "Centered",
   "Image ExifOffset": "102",
   "EXIF ExifVersion": "0210",
   "EXIF ComponentsConfiguration": "YCbCr",
   "EXIF FlashPixVersion": "0100",
   "EXIF ColorSpace": "Uncalibrated",
   "EXIF ExifImageWidth": "220",
   "EXIF ExifImageLength": "147"
 },
 "text_embedding": [
   0.025299072265625,
   ...
   -0.031829833984375
 ],
 "image_embedding": [
   0.0302276611328125,
   ...
   -0.00667572021484375
 ]
}
```

预处理数据集的完整代码可以在[这里](https://github.com/clickHouse/laion)找到。这个流程最终产出 2313 个 Parquet 文件，占用约 5.9TB 磁盘空间。我们把它们合并成一个 6TB 的 Parquet 数据集，用户可以[从 s3://datasets-documentation/laion/](s3://datasets-documentation/laion/) 使用它来复现示例。

## 在 ClickHouse 中存储向量 {#storing-vectors-in-clickhouse}

把产出的 Parquet 文件加载进 ClickHouse 只需几步。

### Schema 与加载过程 {#schema-and-loading-process}

下面是我们的表结构，嵌入以 [`Array(Float32)`](https://clickhouse.com/docs/en/sql-reference/data-types/array) 列存储。

```sql
CREATE TABLE laion
(
	`_file` LowCardinality(String),
	`key` String,
	`url` String,
	`caption` String,
	`similarity` Float64,
	`width` Int64,
	`height` Int64,
	`original_width` Int64,
	`original_height` Int64,
	`status` LowCardinality(String),
	`NSFW` LowCardinality(String),
	`exif` Map(String, String),
	`text_embedding` Array(Float32),
	`image_embedding` Array(Float32),
	`orientation` String DEFAULT exif['Image Orientation'],
	`software` String DEFAULT exif['Image Software'],
	`copyright` String DEFAULT exif['Image Copyright'],
	`image_make` String DEFAULT exif['Image Make'],
	`image_model` String DEFAULT exif['Image Model']
)
ENGINE = MergeTree
ORDER BY (height, width, similarity)
```

`exif` 列包含我们后面可用于过滤和聚合的元数据。为了灵活和 schema 简洁，我们把它映射为 `Map(String,String)`。这一列包含超过 10 万种不同的元数据标签。访问某个子键时，需要把该列所有键都加载进来，这可能拖慢部分查询，所以我们用 [`DEFAULT` 语法](https://clickhouse.com/docs/en/sql-reference/statements/create/table#default)把五个关心的属性提取到了根层级，供后续分析使用。对想了解完整可用元属性列表的用户，可以用下面的查询找出可用的 Map 键及其出现频次：

```sql
SELECT
	arrayJoin(mapKeys(exif)) AS keys,
	count() AS c
FROM laion
GROUP BY keys
ORDER BY c DESC
LIMIT 10
```

我们的 schema 里还有一个 `_file` 列，标明这行数据来自哪个原始 Parquet 文件。这样一来，如果某个文件在插入 ClickHouse 时失败，就可以只重启那一个文件的加载。

为便于后续使用，我们把这份数据加载进了一个公开的 S3 bucket。要把这份数据插入 ClickHouse，用户可以执行下面的查询：

```sql
INSERT INTO laion SELECT * FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/laion/*.parquet')
```

这是一份相当可观的数据量，未经优化的加载要花好几个小时。我们建议用户分批加载，以免受到网络连通性等中断的影响。用户可以用 glob 模式圈定特定子集，例如 `s3(https://datasets-documentation.s3.eu-west-3.amazonaws.com/laion/00*.parquet)`。`_file` 列可用来核对加载问题——把 ClickHouse 中的行数与原始 Parquet 文件中的行数对一下即可。

在下面的示例中，我们建了若干不同大小的表，后缀表示行数；例如 `laion_100m` 包含 1 亿行。它们用合适的 glob 模式创建。

```sql
INSERT INTO laion_sample (_file, key, url, caption, similarity, width, height, original_width, original_height, status, NSFW, exif, text_embedding, image_embedding) SELECT
    _file,
    key,
    url,
    caption,
    similarity,
    width,
    height,
    original_width,
    original_height,
    status,
    NSFW,
    exif,
    text_embedding,
    image_embedding
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/laion/*.parquet')
```

### 压缩带来的存储表现 {#storage-performance-with-compression}

ClickHouse 的列式结构意味着同一列的值会被排序、按顺序写出。相同与相似的值在磁盘上聚在一起，通常能带来很高的压缩率。ClickHouse 甚至提供了若干[压缩 schema 与编解码器](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)，让用户根据数据特性来调节配置。对浮点数数组而言，高压缩率更难达到，因为嵌入里的数值没有任何可跨领域利用的性质：整个 32 位范围都会被用到，而对大多数编解码器来说，嵌入中相邻值之间的关系是随机的。出于这个原因，我们推荐用 ZSTD 编解码器来压缩嵌入。下面展示了四个规模递增的表（1m、10m、100m、2b 行）中向量列的压缩比。

```sql
SELECT
	table,
	name,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE (table IN ('laion_100m', 'laion_1m', 'laion_10m', 'laion_2b')) AND (name IN ('text_embedding', 'image_embedding'))
GROUP BY
	table,
	name
ORDER BY table DESC

┌─table──────┬─name────────────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ laion_1m   │ text_embedding  │ 1.60 GiB    	│ 2.50 GiB      	 │  1.56 │
│ laion_1m   │ image_embedding │ 1.61 GiB    	│ 2.50 GiB      	 │  1.55 │
│ laion_10m  │ text_embedding  │ 18.36 GiB   	│ 28.59 GiB     	 │  1.56 │
│ laion_10m  │ image_embedding │ 18.36 GiB   	│ 28.59 GiB     	 │  1.56 │
│ laion_100m │ text_embedding  │ 181.64 GiB  	│ 286.43 GiB    	 │  1.58 │
│ laion_100m │ image_embedding │ 182.29 GiB  	│ 286.43 GiB    	 │  1.57 │
│ laion_1b   │ image_embedding │ 1.81 TiB    	│ 2.81 TiB      	 │  1.55 │
│ laion_1b   │ text_embedding  │ 1.81 TiB    	│ 2.81 TiB      	 │  1.55 │
└────────────┴─────────────────┴─────────────────┴───────────────────┴───────┘

6 rows in set. Elapsed: 0.006 sec.
```

尽管压缩率[通常可以受主键选择影响](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)，但这个恒定的 1.56 压缩比不太可能因为数据排序方式而改变。在 ClickHouse Cloud 中，ZSTD 编解码器的压缩级别可以从默认值 1 往上调。这会带来约 10% 的提升，在 1000 万行样本上把压缩比提到 1.71：

```sql
SELECT
	table,
	name,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE (table IN ('laion_10m_zstd_3')) AND (name IN ('text_embedding', 'image_embedding'))
GROUP BY
	table,
	name
ORDER BY table DESC

┌─table────────────┬─name────────────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ laion_10m_zstd_3 │ text_embedding  │ 16.68 GiB   	   │ 28.56 GiB     	   │  1.71 │
│ laion_10m_zstd_3 │ image_embedding │ 16.72 GiB   	   │ 28.56 GiB     	   │  1.71 │
└──────────────────┴─────────────────┴─────────────────┴───────────────────┴───────┘

2 rows in set. Elapsed: 0.026 sec.
```

注意，ZSTD 级别越高，压缩和数据插入都会变慢，而解压速度应当基本保持恒定（波动约 [20%](https://engineering.fb.com/2016/08/31/core-data/smaller-and-faster-data-compression-with-zstandard/)）。

浮点数的压缩是一个研究领域，有若干基于量化的有损方案（例如 SZ 算法）有可能被加入 ClickHouse。另一种选择是把浮点精度降到 16 位。我们在下面「进一步压缩」一节讨论这一点。

## 在 ClickHouse 中检索向量 {#searching-vectors-in-clickhouse}

如[本系列第一篇](https://clickhouse.com/blog/vector-search-clickhouse-p1)所述，执行向量检索意味着把一个输入向量与一批向量比较，找出最接近的匹配。

输入向量代表你关心的概念。在我们的场景里，它是一张被编码的图片或一段被编码的描述。那批向量则代表我们想拿来做比较的其他图片及其描述。

检索时，比较向量之间的接近程度或距离。距离接近的两个向量代表相似的概念。在集合中距离**_最接近_**的两个向量，就是最相似的两个。

{{< figure src="/images/posts/clickhouse/blog-0903-vector-search-clickhouse-p2/01-flow.svg" caption="向量检索的端到端链路：原始素材在 ClickHouse 之外被 CLIP 编码成 768 维向量，落表后一次查询就是把输入向量与整列做并行距离计算并取 Top-K。" >}}

### 选择距离函数 {#choosing-a-distance-function}

鉴于向量维度很高，比较距离的方式有很多种。这些不同的机制被称为_距离函数_。

ClickHouse 支持多种距离函数——你可以根据自己的用例选择最合适的。本文聚焦两个在向量检索中极常用的：

* **余弦距离**——`cosineDistance(vector1, vector2)`——给出两个向量之间的余弦距离（1 减去余弦相似度）。更具体地说，它度量两个向量夹角的余弦，即点积除以模长。结果落在 -1 到 1 之间，其中 1 表示两个嵌入[成比例](https://en.wikipedia.org/wiki/Proportionality_(mathematics))，因而在概念上等同。列名和输入嵌入都可以作为向量检索的输入。这个函数在向量未归一化时尤其合适，而且有界区间对过滤很有用。
* **L2 距离**——`L2Distance(vector1, vector2)`——度量两点之间的 L2 距离。它实际上就是两个输入向量之间的[欧氏距离](https://en.wikipedia.org/wiki/Euclidean_distance)，即向量所代表的两点之间连线的长度。距离越小，源对象在概念上越相似。

两个函数都会算出一个用于比较向量嵌入的得分。对我们这个预训练 CLIP 模型来说，**L2 距离**是[官方示例](https://codeandlife.com/2023/01/26/mastering-the-huggingface-clip-model-how-to-extract-embeddings-and-calculate-similarity-for-text-and-images/)内部打分所对应的最合适的距离函数。

完整的距离函数与向量归一化函数列表见[此处](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions)。我们很想知道你是如何用它们来检索自己的嵌入的！

### 生成输入向量 {#generating-an-input-vector}

现在我们已确定了要用哪个_距离函数_，接下来需要把输入（想检索的图片或描述）转换成一个向量嵌入。

这需要调用 CLIP 模型，用一个简单的 Python 脚本即可完成。安装该脚本依赖的说明见[此处](https://github.com/clickHouse/laion)。脚本如下：

```python
#!/usr/bin/python3
import argparse
from PIL import Image
import clip
import torch

if __name__ == '__main__':
	parser = argparse.ArgumentParser(
    	prog='generate',
    	description='Generate CLIP embeddings for images or text')
	group = parser.add_mutually_exclusive_group(required=True)
	group.add_argument('--text', required=False)
	group.add_argument('--image', required=False)
	parser.add_argument('--limit', default=1)
	parser.add_argument('--table', default='laion_1m')
	args = parser.parse_args()
	device = "cuda" if torch.cuda.is_available() else "cpu"
	print(f"using {device}")
	device = torch.device(device)
	model, preprocess = clip.load("ViT-L/14")
	model.to(device)
	images = []
	if args.text:
    	inputs = clip.tokenize(args.text)
    	with torch.no_grad():
        	print(model.encode_text(inputs)[0].tolist())
	elif args.image:
    	image = preprocess(Image.open(args.image)).unsqueeze(0).to(device)
    	with torch.no_grad():
        	print(model.encode_image(image)[0].tolist())
```

这个版本的脚本接受文本或图片路径作为输入，把嵌入输出到命令行。注意，如果存在支持 CUDA 的 GPU，它会予以利用。这对生成时间影响很大——在 2021 年的 Mac M1 上测试时，生成 100 条描述需要约 6 秒，而在带 1 个 GPU 核的 [p3.2xlarge](https://aws.amazon.com/ec2/instance-types/p3/) 上只要 1 秒。

举例来说，我们把文本 "a sleepy [ridgeback dog](https://en.wikipedia.org/wiki/Rhodesian_Ridgeback)"（一只困倦的罗得西亚脊背犬）转成嵌入。为简洁起见，完整嵌入结果做了裁剪，可在[此处](https://pastila.nl/?ffffffff/ac5c42ab3cac40415c015dcae8650cff)查看。

```bash
python generate.py --text "a sleepy ridgeback dog"

[0.5736801028251648, 0.2516217529773712, ...,  -0.6825592517852783]
```

现在我们有了一个表示文本 "a sleepy ridgeback dog" 的向量嵌入，这就是我们的检索输入向量。接下来就可以拿它跟我们的向量嵌入库比较，找出概念上相似的图片及其描述。

### 串起来 {#putting-it-all-together}

下面的查询检索概念上相似的嵌入，并按距离排序。嵌入存在 `image_embedding` 列中，距离存为 `similarity`。我们把距离大于 0.2 的过滤掉以减少噪声。

```sql
SELECT
	url,
	caption,
	L2Distance(image_embedding, [0.5736801028251648, 0.2516217529773712, ...,  -0.6825592517852783]) AS score
FROM laion_10m WHERE similarity >= 0.2
ORDER BY score ASC
LIMIT 2
FORMAT Vertical

Row 1:
──────
url: 	https://thumb9.shutterstock.com/image-photo/stock-photo-front-view-of-a-cute-little-young-thoroughbred-african-rhodesian-ridgeback-hound-dog-puppy-lying-in-450w-62136922.jpg
caption: Front view of a cute little young thoroughbred African Rhodesian Ridgeback hound dog puppy lying in the woods outdoors and staring.
score:   12.262665434714496

Row 2:
──────
url: 	https://m.psecn.photoshelter.com/img-get2/I0000_1Vigovbi4o/fit=180x180/fill=/g=G0000x325fvoXUls/I0000_1Vigovbi4o.jpg
caption: SHOT 1/1/08 3:15:27 PM - Images of Tanner a three year-old male Vizsla sleeping in the sun on the couch in his home in Denver, Co. The Hungarian Vizsla, is a dog breed originating in Hungary. Vizslas are known as excellent hunting dogs, and also have a level personality making them suited for families. The Vizsla is a medium-sized hunting dog of distinguished appearance and bearing. Robust but rather lightly built, they are lean dogs, have defined muscles, and are similar to a Weimaraner but smaller in size. The breed standard calls for the tail to be docked to two-thirds of its original length in smooth Vizslas and to three-fourths in Wirehaired Vizslas..(Photo by Marc Piscotty/ (c) 2007)
score:   12.265194306913513

2 rows in set. Elapsed: 1.595 sec. Processed 9.92 million rows, 32.52 GB (6.22 million rows/s., 20.38 GB/s.)
```

结果说明，我们输入的向量 "a sleepy ridgeback dog" 在概念上与数据集中一张非洲罗得西亚脊背犬的照片最相似，同时也与一张睡着的猎犬图片在概念上非常相似。

![我的狗 Kibo](https://clickhouse.com/uploads/kibo_b84961c31e.png)

*我的狗 Kibo*

为了进一步展示这些模型的用处，除了用文本检索，我们也可以从一张睡着的狗的[图片](https://github.com/ClickHouse/laion/blob/main/images/ridgeback.jpg)出发，用这种方式找出相似图片。我们为这张照片生成输入向量，然后检索概念上相似的结果。

为此，我们用 `text_embedding` 列重复上面的查询。完整嵌入见[此处](https://pastila.nl/?ffffffff/c764acc01aa4ab87b3a8fe5e40f8b4bc)。

```bash
python generate.py --image images/ridgeback.jpg

[0.17179889976978302, 0.6171532273292542, ...,  -0.21313616633415222]
```

```sql
SELECT
	url,
	caption,
	L2Distance(text_embedding, [0.17179889976978302, ..., -0.21313616633415222]
) AS score
FROM laion_10m WHERE similarity >= 0.2
ORDER BY score ASC
LIMIT 2
FORMAT Vertical

Row 1:
──────
url: 	https://i.pinimg.com/236x/ab/85/4c/ab854cca81a3e19ae231c63f57ed6cfe--submissive--year-olds.jpg
caption: Lenny is a 2 to 3 year old male hound cross, about 25 pounds and much too thin. He has either been neglected or on his own for a while. He is very friendly if a little submissive, he ducked his head and tucked his tail a couple of times when I...
score:   17.903361349936052

Row 2:
──────
url: 	https://d1n3ar4lqtlydb.cloudfront.net/c/a/4/2246967.jpg
caption: American Pit Bull Terrier/Rhodesian Ridgeback Mix Dog for adoption in San Clemente, California - MARCUS = Quite A Friendly Guy!
score:   17.90681696075351

2 rows in set. Elapsed: 1.516 sec. Processed 9.92 million rows, 32.52 GB (6.54 million rows/s., 21.45 GB/s.)
```

为方便起见，我们提供了一个简单的结果生成器 [search.py](https://github.com/ClickHouse/laion/blob/main/search.py)，它把传入的图片或文本编码后执行查询，把查询结果渲染成本地 HTML 文件，然后自动在本地浏览器中打开。上面查询的结果文件如下：

```bash
python search.py search --image images/ridgeback.jpg --table laion_10m
```

![检索结果](https://clickhouse.com/uploads/ridgebacks_25a29f60f3.png)

在这两个例子里，我们都是拿不同[模态](https://en.wikipedia.org/wiki/Multimodal_learning)的嵌入做匹配，也就是从图片输入得到的嵌入去匹配 `text_embedding` 列，反之亦然。这与前面描述的原始模型训练方式一致，也是预期的用法。虽然也有人尝试过用同类型的输入嵌入去匹配同类型的列，但历史上的尝试结果[参差不齐](https://github.com/openai/CLIP/issues/1)。

> 💡 **译注**：这里说的「跨模态匹配」不是可选项，而是 CLIP 训练目标的直接后果——训练时最大化的是「第 i 张图与第 i 段描述」这个对角线的相似度，模型从未被要求让「两张相似的图」靠近。所以拿图像嵌入去查图像列，等于在用一个没见过该任务的模型；而拿图像嵌入查文本列，用的正是训练时对齐的那个空间。这也是为什么在向量库里存两列（图 + 文）看着冗余，实际上是必要的。

## SQL 带来的好处 {#the-benefits-of-sql}

实践中做向量检索，往往不只是在嵌入之间检索。很多时候，把检索与元数据上的过滤或聚合结合起来还有额外价值。

### 用元数据过滤 {#filtering-with-metadata}

举个例子，假设我们只想在非版权图片上做向量检索。这类查询就是把向量检索和对版权元数据的过滤结合起来。

再举一例，假设我们想把检索范围限定为大图——至少 300px\*500px，并且描述相似度要达到更高的余弦相似度 0.3。这个例子我们以 "great animal migrations"（伟大的动物迁徙）作为检索起点。所幸，把它写成 SQL 查询很简单。下面我们在 1 亿张图片上执行这个查询。

```sql
SELECT
	url,
	caption,
	L2Distance(image_embedding, [<embedding>]) AS score
FROM laion_100m
WHERE (width >= 300) AND (height >= 500) AND (copyright = '') AND similarity > 0.3
ORDER BY score ASC
LIMIT 10
FORMAT Vertical


Row 1:
──────
url: 	https://aentcdn.azureedge.net/graphics/items/sdimages/a/500/3/6/5/4/1744563.jpg
caption: Great Migrations
width:   366
height:  500
score:   16.242750635008512

Row 2:
──────
url: 	https://naturefamiliesdotorg.files.wordpress.com/2017/01/on-the-move.jpg?w=418&h=557
caption: on-the-move
width:   384
height:  512
score:   16.26983713529263

10 rows in set. Elapsed: 2.010 sec. Processed 6.82 million rows, 22.52 GB (3.39 million rows/s., 11.20 GB/s.)
```

这展示了用 SQL 和元数据把向量比较限定到子集的好处。在这个具体例子里，我们查询了 1 亿多个向量，但由于元数据的限制，实际做距离匹配的不到 700 万。

为方便起见，我们也给 [search.py](https://github.com/ClickHouse/laion/blob/main/search.py) 加上了传入额外过滤条件的能力，以便验证上述匹配的质量：

```bash
python search.py search --filter "(width >= 300) AND (height >= 500) AND (copyright = '') AND simularity > 0.3" --text "great animal migrations"
```

![迁移结果](https://clickhouse.com/uploads/migrations_a577ca8b66.png)

### 用元数据聚合 {#aggregating-with-metadata}

除了过滤，我们还可以对元数据做聚合。作为一个列式数据库，ClickHouse 很适合这项任务。

举例来说，假设我们想找出拍摄「野生动物照片」所用的主要相机型号。检索如下：

```sql
WITH results AS
	(
    	SELECT
        	image_make,
        	image_model,
        	L2Distance(image_embedding, [<embedding>]) AS score
    	FROM laion_100m
    	WHERE (image_make != '') AND (image_model != '')
    	ORDER BY score ASC
    	LIMIT 1000
	)
SELECT
	image_make,
	image_model,
	count() AS c
FROM results
GROUP BY
	image_make,
	image_model
ORDER BY c DESC
LIMIT 10

┌─image_make────────┬─image_model───────────┬──c─┐
│ Canon         	│ Canon EOS 7D      	│ 64 │
│ Canon         	│ Canon EOS-1D X    	│ 51 │
│ Canon         	│ Canon EOS 5D Mark III │ 49 │
│ NIKON CORPORATION │ NIKON D700        	│ 26 │
│ NIKON CORPORATION │ NIKON D800        	│ 24 │
│ Canon         	│ Canon EOS 5D Mark II  │ 23 │
│ NIKON CORPORATION │ NIKON D810        	│ 23 │
│ NIKON CORPORATION │ NIKON D7000       	│ 21 │
│ Canon         	│ Canon EOS 40D     	│ 18 │
│ Canon         	│ Canon EOS 60D     	│ 17 │
└───────────────────┴───────────────────────┴────┘

10 rows in set. Elapsed: 23.897 sec. Processed 100.00 million rows, 286.70 GB (4.18 million rows/s., 12.00 GB/s.)
```

显然，下次去野生动物摄影，_Canon_ 该是你的首选。注意这里我们只用了前 1000 条结果。与有界的余弦距离不同，欧氏距离没有上限——这使得设定阈值变得困难。

### 使用倒排索引 {#using-inverted-indices}

**_注：倒排索引在 ClickHouse 中是实验性特性。_**

ClickHouse 的实验性二级索引特性在处理向量时同样有用。

举例来说，我们可能想加一个过滤条件，把野生动物照片限定为含狮子的那些。为此可以施加一个 token 限制——要求 `caption` 列包含字符串 `lions`。

没有倒排索引时，我们的检索大概是下面这样。这里我们使用[下面这张图片](https://github.com/ClickHouse/laion/blob/main/images/safari.jpg)的[嵌入](https://pastila.nl/?ffffffff/05320db5bdd2d060002cf1f3f3bb6047)，在 1 亿个向量上检索。

![野生狮子](https://clickhouse.com/uploads/safari_b8ca7295f7.png)

```sql
SELECT
	url,
	caption,
	L2Distance(text_embedding, [-0.17659325897693634, …, 0.05511629953980446]) AS score
FROM laion_100m
WHERE hasToken(lower(caption), 'lions')
ORDER BY score ASC
LIMIT 10
FORMAT Vertical

Row 1:
──────
url: 	https://static.wixstatic.com/media/c571fa_25ec3694e6e04a39a395d07d63ae58fc~mv2.jpg/v1/fill/w_420,h_280,al_c,q_80,usm_0.66_1.00_0.01/Mont%20Blanc.jpg
caption: Travel on a safari to Tanzania, to the rolling plains of the Serengeti, the wildlife-filled caldera of the Ngorongoro Crater and the lions and baobabs of Tarangire; Tanzania will impress you like few other countries will.  This tailor-made luxury safari will take you to three very different parks in northern Tanzania, each with their own scenery and resident wildlife.   As with all our private tours, this sample itinerary can be completely tailored to create the perfect journey of discovery for you.
score:   18.960329963316692

Row 2:
──────
url: 	https://thumbs.dreamstime.com/t/jeepsafari-ngorongoro-tourists-photographers-watching-wild-lions-who-walk-jeeps-79635001.jpg
caption: Jeep safari in Ngorongoro3. Tourists and photographers are watching wild lions, who walk between the jeeps Stock Image
score:   18.988379350742093

10 rows in set. Elapsed: 6.194 sec. Processed 93.82 million rows, 79.00 GB (15.15 million rows/s., 12.75 GB/s.)
```

为了加速这类元数据查询，我们可以[利用倒排索引](https://clickhouse.com/blog/clickhouse-search-with-inverted-indices)，给 `caption` 列加一个倒排索引。

```sql
SET allow_experimental_inverted_index=1
ALTER TABLE laion_100m ADD INDEX caption_idx(lower(caption)) TYPE inverted;
ALTER TABLE laion_100m MATERIALIZE INDEX caption_idx;
```

重复之前的查询，可以看到查询时间有显著改善。倒排索引把需要做距离比较的行数限制到 3000 万，把耗时从 6 秒降到 3 秒。

```sql
SELECT
	url,
	caption,
	L2Distance(text_embedding, [-0.17659325897693634, ..., 0.05511629953980446]) AS score
FROM laion_100m
WHERE hasToken(lower(caption), 'lions')
ORDER BY score ASC
LIMIT 10
FORMAT Vertical

Row 1:
──────
url: 	https://static.wixstatic.com/media/c571fa_25ec3694e6e04a39a395d07d63ae58fc~mv2.jpg/v1/fill/w_420,h_280,al_c,q_80,usm_0.66_1.00_0.01/Mont%20Blanc.jpg
caption: Travel on a safari to Tanzania, to the rolling plains of the Serengeti, the wildlife-filled caldera of the Ngorongoro Crater and the lions and baobabs of Tarangire; Tanzania will impress you like few other countries will.  This tailor-made luxury safari will take you to three very different parks in northern Tanzania, each with their own scenery and resident wildlife.   As with all our private tours, this sample itinerary can be completely tailored to create the perfect journey of discovery for you.
score:   18.960329963316692

Row 2:
──────
url: 	https://thumbs.dreamstime.com/t/jeepsafari-ngorongoro-tourists-photographers-watching-wild-lions-who-walk-jeeps-79635001.jpg
caption: Jeep safari in Ngorongoro3. Tourists and photographers are watching wild lions, who walk between the jeeps Stock Image
score:   18.988379350742093

10 rows in set. Elapsed: 3.554 sec. Processed 32.96 million rows, 74.11 GB (9.27 million rows/s., 20.85 GB/s.)
```

这个查询的结果如下：

```bash
python search.py search --image ./images/safari.jpg --table laion_100m --filter "hasToken(lower(caption), 'lions')"
```

![狮子 safari 结果](https://clickhouse.com/uploads/lion_safari_7563141959.png)

## 进阶特性 {#advanced-features}

### 近似最近邻（Annoy） {#approximate-nearest-neighbour-annoy}

**_注：Annoy 索引在 ClickHouse 中是高度实验性的特性。_**

Annoy 索引旨在提升大规模最近邻向量检索的效率，随之而来的是准确度与计算效率之间的取舍。

具体来说，Annoy 索引是一种用于在高维空间中寻找近似最近邻的数据结构。它的做法是把向量组织成树结构，用随机超平面（在二维空间里是线、三维里是面，以此类推）把高维空间划分成若干分区。这些超平面把空间切分成更小的区域，每个区域只包含一部分数据点。这些分区又被用来构建树结构（通常是二叉树），其中每个节点代表一个超平面，子节点代表被该平面切分出的区域，叶子节点则包含实际的数据点。平衡与优化技巧（例如随机化插入顺序，以及用启发式方法确定最佳划分超平面）确保这棵树高效且平衡。

Annoy 索引构建好之后即可用于检索。给定一个向量，通过把该向量与每个内部节点的超平面比较来遍历这棵树。在每一层，Annoy 估算查询向量与子节点所代表区域之间的距离，由距离度量决定继续探索哪个子节点。当抵达根节点或某个指定节点时，返回它沿途遇到的那组节点。结果是一个近似的结果集，检索速度可能比线性扫描快得多。

![Annoy 的超平面划分](https://clickhouse.com/uploads/annoy_cd47ba916f.png)
_Annoy 划分的超平面示意_

为 ClickHouse 创建 Annoy 索引时，我们可以同时指定 NumTree 和 DistanceName。后者代表所用的距离函数，默认为 `L2Distance`，对我们的 LAION 数据集正合适。前者代表算法会创建多少棵树。树越多，运行越慢（`CREATE` 和 `SELECT` 请求都受影响），但准确度越好（在随机性之下而言）。默认 NumTree 为 100。

下面展示了 LAION 数据集的 schema，每个嵌入字段都带一个 Annoy 索引。我们使用索引的默认值，并向表中灌入 1 亿行。

```sql
SET allow_experimental_annoy_index = 1

CREATE TABLE default.laion_100m_annoy
(
   `_file` LowCardinality(String),
   `key` String,
   `url` String,
   `caption` String,
   `similarity` Float64,
   `width` Int64,
   `height` Int64,
   `original_width` Int64,
   `original_height` Int64,
   `status` LowCardinality(String),
   `NSFW` LowCardinality(String),
   `exif` Map(String, String),
   `text_embedding` Array(Float32),
   `image_embedding` Array(Float32),
   `orientation` String DEFAULT exif['Image Orientation'],
   `software` String DEFAULT exif['Image Software'],
   `copyright` String DEFAULT exif['Image Copyright'],
   `image_make` String DEFAULT exif['Image Make'],
   `image_model` String DEFAULT exif['Image Model'],
   INDEX annoy_image image_embedding TYPE annoy(1000) GRANULARITY 1000,
   INDEX annoy_text text_embedding TYPE annoy(1000) GRANULARITY 1000
)
ENGINE = MergeTree
ORDER BY (height, width, similarity)

INSERT INTO laion_100m_annoy SELECT * FROM laion_100m

0 rows in set. Elapsed: 1596.941 sec. Processed 100.00 million rows, 663.68 GB (62.62 thousand rows/s., 415.59 MB/s.)
```

如上所示，Annoy 索引在插入时的开销相当可观：上面这次插入 1 亿行花了约 27 分钟，而没有这些索引的表只需 10 分钟。下面我们重复[之前那个查询](https://gist.github.com/gingerwizard/dce9cecb59213a7b4911c0afccf98141)，它大约花了 24 秒（热查询）。

```sql
SELECT
	url,
	caption,
	L2Distance(image_embedding, [embedding]) AS score
FROM laion_100m_annoy
ORDER BY score ASC
LIMIT 10 FORMAT Vertical

Row 1:
──────
url: 	https://i.dailymail.co.uk/i/pix/2012/04/26/article-2135380-12C5ADBC000005DC-90_634x213.jpg
caption: Pampered pets: This hammock-style dog bed offers equal levels of pet comfort
score:   12.313203570174357

Row 2:
──────
url: 	https://i.pinimg.com/originals/15/c2/11/15c2118a862fcd0c4f9f6c960d2638a0.jpg
caption: rhodesian ridgeback lab mix puppy
score:   12.333195649580162

10 rows in set. Elapsed: 1.456 sec. Processed 115.88 thousand rows, 379.06 MB (79.56 thousand rows/s., 260.27 MB/s.)
```

Annoy 索引在查询性能上带来了显著提升，这个查询只要 1 到 2 秒，代价是牺牲一部分检索质量。

这里的测试嵌入对应 "a sleepy ridgeback dog" 这段文本。下图可以看到图像结果。

```bash
python search.py search --text "a sleepy ridgeback dog" --table laion_100m_annoy
```

![Annoy 检索结果](https://clickhouse.com/uploads/ridgeback_annoy_9ac9400f61.png)

在 ClickHouse 中要注意：Annoy 索引只能加速使用 `ORDER BY DistanceFunction(Column, vector)` 或 `WHERE DistanceFunction(Column, Point) < MaxDistance` 其中一种的查询，不能同时用两者。查询必须带上 `LIMIT`，以返回前 N 个匹配。为返回最佳匹配，ClickHouse 使用一个基于优先队列的缓冲区来收集匹配到的向量；缓冲区满了之后停止收集，并对缓冲区排序。这个缓冲区的大小受 `max_limit_for_ann_queries` 设置限制（默认 1000000）。

### 用户自定义函数（UDF） {#user-defined-functions-udfs}

ClickHouse 的_用户自定义函数_，即 [UDF](https://clickhouse.com/blog/user-defined-functions-clickhouse-udfs)，允许用户通过创建可利用 SQL 结构与函数的 lambda 表达式来扩展 ClickHouse 的行为。这些函数随后可以在查询中像任何内置函数一样使用。

到目前为止，我们一直依赖在 ClickHouse 之外生成向量，并在查询时从 `search.py` 脚本把生成的嵌入传进去。这样虽然够用，但更理想的做法是能直接在 SQL 查询里传文本或图片路径（甚至 URL！）。

我们可以用 UDF 实现这件事。下面定义的 UDF 分别叫 `embedText` 和 `embedImage`。

```sql
SELECT
	url,
	caption,
	L2Distance(image_embedding, embedText('a sleepy ridgeback dog')) AS score
FROM laion_10m
ORDER BY score ASC
LIMIT 10

SELECT
	url,
	caption,
	L2Distance(text_embedding, embedImage("https://dogpictures.com/ridgeback.jpg")) as score
FROM laion_100m
ORDER BY score ASC
LIMIT 10
```

为了定义 `embedText` UDF，我们先改造用于生成嵌入的 `generate.py`，变成下面的 [embed_text.py](https://github.com/ClickHouse/laion/blob/main/udfs/embed_text.py)。

_注：这个文件应当保存在 ClickHouse 的 `user_scripts` 目录下。_

```python
#!/usr/bin/python3
import clip
import torch
import sys

device = "cuda" if torch.cuda.is_available() else "cpu"
model, preprocess = clip.load("ViT-L/14", device=device)

if __name__ == '__main__':
	for text in sys.stdin:
    	inputs = clip.tokenize(text)
    	with torch.no_grad():
        	text_features = []
        	text_features = model.encode_text(inputs)[0].tolist()
        	print(text_features)
        	sys.stdout.flush()
```

这个 [embed_text.py](https://github.com/ClickHouse/laion/blob/main/udfs/embed_text.py) 脚本随后可以通过自定义函数 `embedText` 暴露出来。下面的配置可以放在 ClickHouse 配置目录（默认 `/etc/clickhouse-server/`）下，命名为 `embed_text__function.xml`。

_注：用户应确保该脚本的依赖已为 `clickhouse` 用户安装好——步骤见[此处](https://github.com/clickHouse/laion)。_

```xml
<functions>
	<function>
    	<type>executable</type>
    	<name>embedText</name>
    	<return_type>Array(Float32)</return_type>
    	<argument>
        	<type>String</type>
        	<name>text</name>
    	</argument>
    	<format>TabSeparated</format>
    	<command>embed_text.py</command>
    	<command_read_timeout>1000000</command_read_timeout>
	</function>
</functions>
```

函数注册好之后，我们就可以像前面示例那样使用它了：

```sql
SELECT
	url,
	caption,
	L2Distance(image_embedding, embedText('a sleepy ridgeback dog')) AS score
FROM laion_10m
ORDER BY score ASC
LIMIT 10
```

对于类似的 `embedImage` 函数，我们基于下面这个 Python 脚本 [embed_image.py](https://github.com/ClickHouse/laion/blob/main/udfs/embed_image.py) 再加一个 UDF。

```python
#!/usr/bin/python3
from io import BytesIO
from PIL import Image
import requests
import clip
import torch
import sys

device = "cuda" if torch.cuda.is_available() else "cpu"
model, preprocess = clip.load("ViT-L/14", device=device)

if __name__ == '__main__':
	for url in sys.stdin:
    	response = requests.get(url.strip())
    	response.raise_for_status()
    	image = preprocess(Image.open(BytesIO(response.content))).unsqueeze(0).to(device)
    	with torch.no_grad():
        	print(model.encode_image(image)[0].tolist())
        	sys.stdout.flush()
```

```xml
<functions>
	<function>
    	<type>executable_pool</type>
    	<name>embedImage</name>
    	<return_type>Array(Float32)</return_type>
    	<argument>
   	 <type>String</type>
    	</argument>
    <format>TabSeparated</format>
    	<command>embed_image.py</command>
    	<command_read_timeout>1000000</command_read_timeout>
	</function>
</functions>
```

当 UDF 的类型设为 `executable_pool` 时，ClickHouse 会维护一个预先加载好的 Python 实例池，随时接收输入。对我们的函数来说这很有益，因为它减少了首次执行之后的模型加载时间，使后续调用快得多。关于如何控制池大小以及其他配置参数的更多细节，见[此处](https://clickhouse.com/docs/en/sql-reference/functions/udf)。

两个 UDF 都配好之后，就可以这样查询：

```sql
SELECT embedImage('https://cdn.britannica.com/12/236912-050-B39F82AF/Rhodesian-Ridgeback-dog.jpg')
...
1 row in set. Elapsed: 13.421 sec.

SELECT embedImage('https://cdn.britannica.com/12/236912-050-B39F82AF/Rhodesian-Ridgeback-dog.jpg')
...
1 row in set. Elapsed: 0.317 sec.

SELECT
	url,
	caption,
	L2Distance(image_embedding, embedImage('https://cdn.britannica.com/12/236912-050-B39F82AF/Rhodesian-Ridgeback-dog.jpg')) AS score
FROM laion_10m
ORDER BY score ASC
LIMIT 10
```

做完这些，我们可以用一个 [embed_concept.py](https://github.com/ClickHouse/laion/blob/main/udfs/embed_concept.py) 脚本和 `embedConcept` 函数，把前面提到的概念运算能力也暴露出来。

```sql
select embedConcept('(berlin - germany) + (uk + bridge)')

SELECT
	url,
	caption,
	L2Distance(image_embedding, embedConcept('(berlin - germany) + (uk + bridge)')) AS score
FROM laion_10m
ORDER BY score ASC
LIMIT 10
```

注意，上面的示例没有包含错误处理与输入校验。我们把这个作为练习留给读者。希望这些示例能给你一些启发，去把 UDF、嵌入模型和向量检索组合起来用！

### 进一步压缩 {#improving-compression}

更强的压缩技术有助于控制整体数据量与存储需求。举例来说，我们之前的 schema 和相应的压缩统计基于把向量存为 `Array(Float32)` 类型。不过对某些模型来说，32 位浮点精度并非必需，把精度降到 16 位也能达到相近的匹配质量。

虽然 ClickHouse 没有原生的 16 位浮点类型，我们仍然可以把精度降到 16 位并复用 `Float32` 类型，只是每个数值末尾都补零。这些零会被 ZSTD 编解码器（ClickHouse Cloud 中的标准配置）高效压缩，从而降低压缩后的存储需求。

要做到这一点，我们需要确保 16 位浮点值的编码是正确的。所幸，[Google 为机器学习用例提出的 bfloat16 类型](https://cloud.google.com/tpu/docs/bfloat16)恰好适用，它只需要把 32 位浮点数（假定采用 IEEE-754 编码）的最后 16 位截掉。

![bfloat16](https://clickhouse.com/uploads/Bfloat16_a2059b234a.png)
_图源：[https://cloud.google.com/tpu/docs/bfloat16](https://cloud.google.com/tpu/docs/bfloat16)_

虽然 bfloat16 [目前在 ClickHouse 中还不是原生类型](https://github.com/ClickHouse/ClickHouse/issues/44206)，但很容易用其他函数复刻。下面我们对 `image_embedding` 和 `text_embedding` 两列这么做。

做法是把表 `laion_100m`（1 亿行）的所有行选出，用 `INSERT INTO SELECT` 子句插入 `laion_100m_bfloat16` 表。在 `SELECT` 期间，我们把嵌入中的数值转换成 BFloat16 表示。

这个 bfloat16 转换用 `arrayMap` 函数完成，即 `arrayMap(x -> reinterpretAsFloat32(bitAnd(reinterpretAsUInt32(x), 4294901760)), image_embedding)`。

它会遍历向量嵌入中的每一个值 `x`，执行变换 `reinterpretAsFloat32(bitAnd(reinterpretAsUInt32(x), 4294901760))`——先用 `reinterpretAsUInt32` 函数把二进制序列解释为 Int32，再与数值 `4294901760` 做 `bitAnd`。后者对应的二进制序列是 `000000000000000000000000000000001111111111111111`，因此这个操作会把末尾 16 位置零，实现有效的截断。得到的二进制值再被重新解释为 float32。

下面我们演示这个过程：

```sql
INSERT INTO default.laion_1m_bfloat16 SELECT
	_file,
	key,
	url,
	caption,
	similarity,
	width,
	height,
	original_width,
	original_height,
	status,
	NSFW,
	exif,
	arrayMap(x -> reinterpretAsFloat32(bitAnd(reinterpretAsUInt32(x), 4294901760)), text_embedding) AS text_embedding,
	arrayMap(x -> reinterpretAsFloat32(bitAnd(reinterpretAsUInt32(x), 4294901760)), image_embedding) AS image_embedding,
	orientation,
	software,
	copyright,
	image_make,
	image_model
FROM laion_1m
```

![bfloat16 转换过程](https://clickhouse.com/uploads/bfloat16_process_ea6a655b7b.png)

如下所示，这使我们的压缩数据减少了超过 35%——0 压缩得非常好。

```sql
SELECT
   table,
   name,
   formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
   formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
   round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE (table IN ('laion_100m', 'laion_100m_bfloat16', 'laion_10m', 'laion_10m_bfloat16')) AND (name IN ('text_embedding', 'image_embedding'))
GROUP BY
   table,
   name
ORDER BY table DESC

┌─table───────────────┬─name────────────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ laion_10m_bfloat16  │ text_embedding  │ 13.51 GiB       │ 28.46 GiB         │  2.11 │
│ laion_10m_bfloat16  │ image_embedding │ 13.47 GiB       │ 28.46 GiB         │  2.11 │
│ laion_10m           │ text_embedding  │ 18.36 GiB       │ 28.59 GiB         │  1.56 │
│ laion_10m           │ image_embedding │ 18.36 GiB       │ 28.59 GiB         │  1.56 │
│ laion_100m_bfloat16 │ image_embedding │ 134.02 GiB      │ 286.75 GiB        │  2.14 │
│ laion_100m_bfloat16 │ text_embedding  │ 134.82 GiB      │ 286.75 GiB        │  2.13 │
│ laion_100m          │ text_embedding  │ 181.64 GiB      │ 286.43 GiB        │  1.58 │
│ laion_100m          │ image_embedding │ 182.29 GiB      │ 286.43 GiB        │  1.57 │
└─────────────────────┴─────────────────┴─────────────────┴───────────────────┴───────┘

8 rows in set. Elapsed: 0.009 sec.
```

精度降到 16 位之后，继续提高 ZSTD 压缩级别带来的影响，会比 32 位表示时更小。如下所示，ZSTD(3) 对我们压缩后的 bfloat16 几乎没有区别。

```sql
SELECT
	table,
	name,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE (table IN ('laion_100m_bfloat16', 'laion_100m_bfloat16_zstd_3')) AND (name IN ('text_embedding', 'image_embedding'))
GROUP BY
	table,
	name
ORDER BY table DESC

┌─table──────────────────────┬─name────────────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ laion_100m_bfloat16_zstd_3 │ text_embedding  │ 128.12 GiB  	 │ 286.85 GiB    	 │  2.24 │
│ laion_100m_bfloat16_zstd_3 │ image_embedding │ 127.28 GiB   	 │ 286.85 GiB    	 │  2.25 │
│ laion_100m_bfloat16    	 │ image_embedding  │ 133.80 GiB  	 │ 286.75 GiB    	 │  2.14 │
│ laion_100m_bfloat16    	 │ text_embedding   │ 134.59 GiB  	 │ 286.75 GiB    	 │  2.13 │
└────────────────────────────┴─────────────────┴─────────────────┴───────────────────┴───────┘
```

压缩率的提升除了节省磁盘空间，还有其他潜在好处。我们用 1000 万行和 1 亿行两张表的查询性能来演示——分别使用 float32 和 bfloat16 编码的嵌入。结果基于[前面同一个查询](https://gist.github.com/gingerwizard/dce9cecb59213a7b4911c0afccf98141)。

|    Table   | Encoding    | Cold (secs) | Hot (secs) |
|:----------:|-------------|-------------|------------|
| laion_10m  | Float32     | 12.851s     | 2.406s     |
| laion_10m  | bfloat16    | 7.285s      | 1.554s     |
| laion_100m | Float32     | 111.857s    | 24.444s    |
| laion_100m | bfloat16    | 71.362s     | 16.271s    |

这里线性扫描速度的提升是可观的：在 1 亿行数据集上，bfloat16 变体把冷查询从 111 秒降到 71 秒。

一个显而易见的问题是：精度降低会不会影响向量表达概念的能力，从而导致检索质量下降？毕竟我们确实减少了多维空间中编码的信息量，相当于把向量彼此「压近」了。下面是用新表 `laion_100m_bfloat16` 配合 `search.py` 脚本，对之前 "a sleepy ridgeback dog" 查询的结果。

```bash
python search.py search --text "a sleepy ridgeback dog" --table laion_100m_bfloat16
```

![bfloat16 检索结果](https://clickhouse.com/uploads/bfloat16_ridgebacks_4d8e02c76d.png)

对这次检索来说，检索质量没有明显下降；但这很可能需要在更广的查询样本上做相关性测试。用户需要在自己特定的模型和数据集上验证这种精度降低的技术，结果大概会因案例而异。

### 向量数学的彩蛋 {#bonus-vector-fun}

读了一篇[有趣的博文](https://x.st/fooling-around-with-word-embeddings/#What-are-the-300-dimensions)之后——讲向量数学如何在高维空间中「移动」——我们觉得看看同样的概念能否套用到我们由 CLIP 生成的嵌入上，会很有意思。

举例来说，假设我们有 `Berlin`、`Germany`、`United Kingdom`、`Bridge` 四个词的嵌入，可以对它们的向量做下面这个数学运算：

`(berlin - germany) + ('united kingdom' + bridge)`

如果我们对上述概念做逻辑上的加减，可以假设结果会表示伦敦的一座桥。

为了验证这个想法，我们增强了那个简单的 `search.py` 脚本，让它支持一个基础解析器，可以接受类似上面的输入。该解析器支持 `+`、`-`、`*`、`/` 四种运算，以及用 `'` 表示多词输入，并通过 `concept_math` 命令暴露出来。

多亏了出色的 `pyparsing` 库，为这套语法构建解析器轻而易举。概括地说，上面那句话会被解析成下面这棵语法树：

![概念合并语法树](https://clickhouse.com/uploads/merging_concepts_aae205d269.png)

反过来，我们可以递归地计算上面这棵树中文本项（叶子节点）的向量，再用 ClickHouse 中等价的向量函数、按指定的数学运算符合并各个分支。这个过程是深度优先的，最终把整棵树归约成一个查询（它应当代表等价的概念）。

最后，这个结果会按与标准检索相同的过程去匹配 `image_embedding` 列。因此上面的表达式会归约成下面这个查询：

```sql
SELECT url, caption,
L2Distance(image_embedding,
	arrayMap((x,y) -> x+y,
    	arrayMap((x,y) -> x-y, [berlin embedding], [germany embedding]),
    	arrayMap((x,y) -> x+y, ['united kingdom' embedding], [bridge embedding])
	)
) AS score FROM laion_10m ORDER BY score ASC LIMIT 10
```

注意我们用了 [arrayMap](https://clickhouse.com/docs/en/sql-reference/functions/array-functions#arraymapfunc-arr1-) 函数来实现逐点加减（对 `+` 和 `-` 运算符作为逐点运算的支持[正在考虑中](https://github.com/ClickHouse/ClickHouse/issues/49939)）。

下面展示在 1000 万行样本上做匹配的结果：

```bash
python search.py concept_math —-text "(berlin - germany) + ('united kingdom' + bridge)"
```

![伦敦的桥](https://clickhouse.com/uploads/london_bridges_a80573b9b3.png)

漂亮！它成功了！注意输入文本里完全没提伦敦桥——第一张图是 [Claude Monet 的滑铁卢桥](https://en.wikipedia.org/wiki/Waterloo_Bridge_(Monet_series))系列画作之一。

最后，我们觉得让语法解析器支持整型常量也许有用。具体来说，我们想看看两个对比概念的中点会不会产生什么有趣的结果。例如，`cubism` 与 `surrealism` 两个概念之间的「艺术」会是什么样？这在数学上可以表示为 `(cubism+surrealism)/2`。执行这个检索确实产出了有意思的东西：

![立体主义与超现实主义之间](https://clickhouse.com/uploads/cubism_surrealism_8f47c8e4f4.png)

至于相关性如何、准不准确，就留给我们读者中的艺术家来评论了。

这展示了组合向量的又一种有趣可能。毫无疑问，这种基础向量数学还有其他有用的场景。我们很想听听你的例子！

## 结论 {#conclusion}

本文展示了如何把一个 22 亿行的向量数据集转成 Parquet 格式并加载进 ClickHouse。我们证明了它有不错的压缩效果，线性扫描可以通过 CPU 横向扩展，并能借助元数据与完整的 SQL 分析能力互补。最后，我们展示了 ClickHouse 一些较新的 ANN 特性，并探索了如何用 UDF 提供优雅的函数来生成嵌入。

---

## 总结

- **选型的分界线是「配套查询」，不是「向量数量」。** 只要向量检索要和元数据过滤、聚合、join 放在一起，或者数据集大到内存索引在成本上不可行，ClickHouse 就是合适选择；反之，小数据集 + 几千 QPS 以上的纯内存场景，专门的向量数据库或 Faiss 更合适。
- **线性扫描在 ClickHouse 里比想象中快。** 1000 万行全表 `L2Distance` 加排序只要 1.5 秒（每秒 654 万行、21 GB/s），这是完全并行化的查询流水线带来的，不需要额外配置或分布式的调优。
- **浮点向量是压缩的硬骨头，但仍有手段。** `Array(Float32)` 用 ZSTD 只有 1.56 倍，提高 level 到 3 也才 1.71；截断成 bfloat16 后升到 2.11，冷查询从 111.857 秒降到 71.362 秒。代价是精度损失需要在自己的模型和数据集上验证相关性，不能直接照搬。
- **SQL 的过滤能力是这里真正的杠杆。** 元数据条件把 1 亿行的距离计算砍到不足 700 万行、2 秒完成；倒排索引再把候选从 9382 万行压到 3296 万行，耗时从 6.19 秒降到 3.55 秒。省下的不是「算得快」，而是「不用算」。
- **实验性特性要留余量。** Annoy 索引把查询从约 24 秒降到 1.4 秒，但插入 1 亿行从 10 分钟变成 27 分钟，且只能加速 `ORDER BY` 或 `WHERE ... < MaxDistance` 其中一种形式，必须有 `LIMIT`，缓冲区受 `max_limit_for_ann_queries`（默认 1000000）限制。倒排索引同样带着 `allow_experimental_inverted_index` 开关。
- **UDF 把编码这一步也搬进了 SQL。** `executable_pool` 让 Python 实例常驻，首次调用 13.4 秒、之后 0.317 秒；`embedText`、`embedImage`、`embedConcept` 三种函数让「文本 → 向量 → 距离」整条链路都写在一个 `SELECT` 里。示例代码没有错误处理和输入校验，上生产前需要自己补。
