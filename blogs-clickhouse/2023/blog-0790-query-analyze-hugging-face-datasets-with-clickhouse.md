# 用 ClickHouse 分析 Hugging Face 数据集

> 原文标题：Analyzing Hugging Face datasets with ClickHouse
> 原文链接：https://clickhouse.com/blog/query-analyze-hugging-face-datasets-with-clickhouse
> 发布日期：2023-08-29

---

## 核心要点

- Hugging Face 把每个上传的数据集**自动转换成 Parquet**，并且用 `datasets-server.huggingface.co/parquet?dataset=<名字>` 这个 REST 接口给出文件清单，ClickHouse 因此可以完全不落地、直接用 `url` 函数查询这些数据集。
- 用 `clickhouse-local` 就能在笔记本上完成整套分析：先 `DESCRIBE` 靠类型推断拿到 21 列 schema，再 `GROUP BY` 确认 114 个流派各 1000 行（`varPop` 为 0），最后跑 `corrMatrix`、`studentTTest`、`welchTTest`、`cramersV`、`theilsU` 这些统计函数。
- 读 Hugging Face 的 Parquet 需要两个设置：`max_http_get_redirects = 1`（跟随跳转到 CDN）和 23.7 引入的 `enable_url_encoding = 0`（URL 里的 `%2F` 是有意的转义，不能解码）。
- 一行 `bar()` 加窗口函数 `max(count()) OVER ()` 就能画出直方图；范围未知时改用 `histogram(20)`，要按分组看分布则用 `sparkbar(40)`。
- 把数据集 `INSERT` 进本地 `MergeTree` 表后，同一个查询从 0.8 秒级降到 **0.016 秒**，接近 100 倍加速，而且 schema 从 Parquet 自动推断。
- 最后封装的两个 UDF —— `hugging_paths(dataset)` 与 `hf(dataset)` —— 让你只用数据集名字就能查任意 Hugging Face 数据集，多文件时自动拼成 `{a,b,c}.parquet` 通配模式。

## 导读

Hugging Face 上的数据集动辄几十万行、自带丰富的数值列（比如 Spotify 曲目数据集里就有 danceability、energy、loudness、tempo 这类音频特征），非常适合拿来做统计分析，但绝大多数人会用 pandas 写一堆 Python。这篇文章给出了另一条路：只写 SQL，用 `clickhouse-local` 直接远程读 Hugging Face 的 Parquet 文件，先做描述性统计（聚合、直方图、sparkbar），再做推断性统计（t 检验、Cramér's V、Theil's U），全程不用起服务、不用下载到本地。读完你能拿到一套可以直接抄的命令，以及两个把「用数据集名查数据」这件事变成一行调用的 UDF。

---

## 引言

在 ClickHouse，我们很看重开源社区以及它们为创新带来的价值。整个行业都在关注机器学习，最近更聚焦于大语言模型（LLM），而 Hugging Face 已经成为[推动这一领域创新与协作的关键社区](https://trends.google.com/trends/explore?date=today%205-y&q=hugging%20face&hl=en)。Hugging Face 提供了一个平台，让机器学习社区可以在模型、数据集和应用上协作。

在[之前的博客文章](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local)里，我们介绍过 clickhouse-local —— 一个专为利用笔记本或工作站本地算力做数据分析而设计和优化的 ClickHouse 版本。对任何想用 SQL 对文件做数据分析的人来说，这个工具都很合适：它提供与服务器安装完全相同的查询能力，但只有一个可执行二进制文件。Hugging Face 提供、并由社区贡献的数据集，为分析提供了很有意思的机会，而我们可以用 clickhouse-local 完成这些分析。

这篇博客展示用纯 SQL 分析 Hugging Face 托管的数据集有多容易。我们会先对一个 Spotify 曲目数据集做一些简单查询，然后探索 ClickHouse 一些更有意思的统计函数。最后，我们创建一个简单、可复用的 UDF，只凭名字就能查询任意 Hugging Face 数据集。

## Hugging Face API

Hugging Face 对提供文档完善、风格一致的 API 的坚持，是它被广泛采用、并成为共享模型与数据集事实上标准的关键。Datasets Server 提供了一个 Web API，用于可视化和探索各种类型的数据集 —— 计算机视觉、语音、文本和表格数据。

它既暴露了 REST API（因此能简单地与 clickhouse-local 集成），也会在上传时自动把所有数据集转换成 Parquet。ClickHouse 原生支持这种格式，把它当作一等公民，并[持续投入](https://www.youtube.com/live/TI1kONfON18?feature=share&t=1641)改进读写性能。

访问 Hugging Face 数据集页面的用户，可以点击页面顶部的 “Auto-converted to Parquet” 按钮查看可用的 Parquet 文件。

![parquet_hugging.gif](https://clickhouse.com/uploads/parquet_hugging_322e66e08f.gif)

这个列表正是由前面提到的 REST API 驱动的。要获取任意数据集的 Parquet 文件清单，我们只需调用下面这个端点：

```bash
https://datasets-server.huggingface.co/parquet?dataset=<dataset name>
```

在下面的例子里，我们用 curl 列出上图中数据集 [`blog_authorship_corpus`](https://huggingface.co/datasets/blog_authorship_corpus) 的文件。

```bash
curl -s 'https://datasets-server.huggingface.co/parquet?dataset=blog_authorship_corpus' | jq
{
  "parquet_files": [
	{
  	"dataset": "blog_authorship_corpus",
  	"config": "blog_authorship_corpus",
  	"split": "train",
  	"url": "https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0000.parquet",
  	"filename": "0000.parquet",
  	"size": 301216503
	},
	{
  	"dataset": "blog_authorship_corpus",
  	"config": "blog_authorship_corpus",
  	"split": "train",
  	"url": "https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0001.parquet",
  	"filename": "0001.parquet",
  	"size": 152312736
	},
	{
  	"dataset": "blog_authorship_corpus",
  	"config": "blog_authorship_corpus",
  	"split": "validation",
  	"url": "https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/validation/0000.parquet",
  	"filename": "0000.parquet",
  	"size": 24997972
	}
  ],
  "pending": [],
  "failed": [],
  "partial": false
}
```

从上面的响应可以看到，每个 Parquet 文件都是一个 JSON 对象，下载链接放在 `url` 字段里。

{{< figure src="/images/posts/clickhouse/blog-0790-query-analyze-hugging-face-datasets-with-clickhouse/01-flow.svg" caption="查询链路：数据集名先经 Datasets Server 换成 Parquet 文件清单，ClickHouse 再按清单直接从 huggingface.co 并行读 Parquet，中间不落地。" >}}

### 使用 clickhouse-local

> **Note**
>
> 我们所有示例都使用 clickhouse-local 的 console 模式。对于 Linux 管理员，或希望把 clickhouse-local 集成进脚本的用户，任何查询都可以通过 `--query` 参数传入，响应由 stdout 给出。

在查询任何 Parquet 文件之前，让我们先用 `url` 函数确认 ClickHouse 里能用上面那个 API。为了让响应一致，我们要求输出渲染成 JSON。

```sql
SELECT json
FROM url('https://datasets-server.huggingface.co/parquet?dataset=blog_authorship_corpus', 'JSONAsString')
FORMAT Vertical

Row 1:
──────
json: json: {"parquet_files":[{"dataset":"blog_authorship_corpus","config":"blog_authorship_corpus","split":"train","url":"https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0000.parquet","filename":"0000.parquet","size":301216503},{"dataset":"blog_authorship_corpus","config":"blog_authorship_corpus","split":"train","url":"https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0001.parquet","filename":"0001.parquet","size":152312736},{"dataset":"blog_authorship_corpus","config":"blog_authorship_corpus","split":"validation","url":"https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/validation/0000.parquet","filename":"0000.parquet","size":24997972}],"pending":[],"failed":[],"partial":false}

1 row in set. Elapsed: 1.220 sec.
```

仔细看这些 url，可以看到文件都位于 [https://huggingface.co/datasets/](https://huggingface.co/datasets/) 这个路径下。这一点在不同数据集之间似乎是统一的。

## 数据集

我们选用 [`maharshipandya/spotify-tracks-dataset`](https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset) 作为示例数据集。这是一个 Spotify 曲目数据集，每一行代表一首曲目，覆盖 125 个不同流派，每首曲目都带有音频特征，例如时长、流派和速度（tempo）。借助上面的 url 函数和 [JSON_QUERY](https://clickhouse.com/docs/en/sql-reference/functions/json-functions#json_queryjson-path) 函数，我们可以提取出该数据集可用 Parquet 文件的精简列表。

```sql
SELECT JSON_QUERY(json, '$.parquet_files[*].url') AS urls
FROM url('https://datasets-server.huggingface.co/parquet?dataset=maharshipandya/spotify-tracks-dataset', 'JSONAsString')

┌─urls──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ["https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet"] │
└───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

1 row in set. Elapsed: 0.908 sec.
```

只有一个文件，这属于 Hugging Face 上最容易处理的那类数据集。这种情况下，我们可以直接用 url 函数查询这个文件。

```sql
SELECT count()
FROM url('https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet')
SETTINGS enable_url_encoding = 0, max_http_get_redirects = 1

┌─count()─┐
│  114000 │
└─────────┘

1 row in set. Elapsed: 1.280 sec. Processed 77.00 thousand rows, 8.81 MB (60.16 thousand rows/s., 6.88 MB/s.)
```

我们必须指定参数 `max_http_get_redirects = 1`，这样才能跟随跳转到 Parquet 文件 url 所返回的 CDN 路径。23.7 引入的参数 `enable_url_encoding = 0` 则确保不对 URL 做任何解码 —— 路径里的转义字符是有意的，应当保留。**后续所有查询都假设会话里已设置这两个参数。**

> **Note**
>
> 除了为这篇博客[新增 `enable_url_encoding` 参数](https://github.com/ClickHouse/ClickHouse/pull/52337)，我们还发现 ClickHouse 读取 Hugging Face 的 Parquet 文件比预期慢。原因被归到 row group 太小，导致每个 row group 都要单独发一次 HTTP 请求。该问题在 issue [53069](https://github.com/ClickHouse/ClickHouse/issues/53069) 中得到解决。

为简化后续请求，我们可以创建一个 url 表引擎把 url 抽象掉。这样后续所有查询都能用 `spotify` 这张表来查数据集。这张表会存活于 `clickhouse-local` 会话的整个生命周期。

```sql
SET max_http_get_redirects = 1
SET enable_url_encoding = 0

CREATE TABLE spotify
ENGINE=URL('https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet')

SELECT count()
FROM spotify

┌─count()─┐
│  114000 │
└─────────┘

1 row in set. Elapsed: 0.838 sec. Processed 39.00 thousand rows, 4.51 MB (46.52 thousand rows/s., 5.37 MB/s.)
```

**下面的所有查询都使用上面创建的 `spotify` 表。**

> 💡 **译注**：为什么这里要 `enable_url_encoding = 0`？Hugging Face 的路径里带 `refs%2Fconvert%2Fparquet`，`%2F` 是编码后的 `/`，用来把「分支引用」表达成单个路径段。如果 ClickHouse 把它解码成 `refs/convert/parquet`，对象存储侧的路径就会变成另一条不存在的键。所以这里要的是「原样发送」，让转义保留在 HTTP 请求里，而不是解码后再发。

### 探索数据集

要弄清有哪些列，我们可以依赖 ClickHouse 的类型推断能力，发一条 [DESCRIBE](https://clickhouse.com/docs/en/sql-reference/statements/describe-table) 查询。

```sql
DESCRIBE TABLE spotify

┌─name─────────────┬─type──────────────┬
│ Unnamed: 0   	│ Nullable(Int64)      │
│ track_id     	│ Nullable(String)     │
│ artists      	│ Nullable(String)     │
│ album_name   	│ Nullable(String)     │
│ track_name   	│ Nullable(String)     │
│ popularity   	│ Nullable(Int64)      │
│ duration_ms  	│ Nullable(Int64)      │
│ explicit     	│ Nullable(Bool)	   │
│ danceability 	│ Nullable(Float64)    │
│ energy       	│ Nullable(Float64)    │
│ key          	│ Nullable(Int64)      │
│ loudness     	│ Nullable(Float64)    │
│ mode         	│ Nullable(Int64)      │
│ speechiness  	│ Nullable(Float64)    │
│ acousticness 	│ Nullable(Float64)    │
│ instrumentalness │ Nullable(Float64) │
│ liveness     	│ Nullable(Float64)    │
│ valence      	│ Nullable(Float64)    │
│ tempo        	│ Nullable(Float64)    │
│ time_signature   │ Nullable(Int64)   │
│ track_genre  	│ Nullable(String)     │
└──────────────────┴───────────────────┴

21 rows in set. Elapsed: 0.000 sec.
```

感兴趣的读者可以在[这里](https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset)找到这些列的完整说明。下文用到某一列而其含义不明显时，我们会给出说明。

## 简单查询

在用更复杂的统计函数对数据集做深入分析之前，用户通常需要先跑一些简单查询来理解数据。

### 聚合

聚合有助于理解每一列中的常见取值。下面我们找出数据集里的热门艺人：

```sql
SELECT count() AS c, artists
FROM spotify
GROUP BY artists
ORDER BY c DESC
LIMIT 20

┌───c─┬─artists─────────┐
│ 279 │ The Beatles 	│
│ 271 │ George Jones	│
│ 236 │ Stevie Wonder   │
│ 224 │ Linkin Park 	│
│ 222 │ Ella Fitzgerald │
│ 217 │ Prateek Kuhad   │
│ 202 │ Feid        	│
│ 190 │ Chuck Berry 	│
│ 183 │ Håkan Hellström │
│ 181 │ OneRepublic 	│
└─────┴─────────────────┘

20 rows in set. Elapsed: 0.828 sec. Processed 114.00 thousand rows, 13.05 MB (137.73 thousand rows/s., 15.77 MB/s.)
```

后面的分析经常要比较不同音乐流派之间的差异。理想情况下，数据在各流派间均匀分布，也就是方差为 0，这样我们才能有信心地做后续统计测量。用 varPop 函数以 SQL 确认这一点非常直接。

```sql
SELECT count(), track_genre
FROM spotify
GROUP BY track_genre
LIMIT 10

┌─count()─┬─track_genre─┐
│	1000  │ indie   	│
│	1000  │ salsa   	│
│	1000  │ new-age 	│
│	1000  │ swedish 	│
│	1000  │ j-dance 	│
│	1000  │ garage  	│
│	1000  │ latino  	│
│	1000  │ malay   	│
│	1000  │ rock    	│
│	1000  │ sad     	│
└─────────┴─────────────┘

10 rows in set. Elapsed: 0.848 sec. Processed 39.00 thousand rows, 4.48 MB (45.97 thousand rows/s., 5.28 MB/s.)

SELECT uniqExact(track_genre)
FROM spotify

┌─uniqExact(track_genre)─┐
│                	114  │
└────────────────────────┘


1 row in set. Elapsed: 0.822 sec. Processed 114.00 thousand rows, 13.05 MB (138.62 thousand rows/s., 15.87 MB/s.)

SELECT varPop(c)
FROM
(
	SELECT
    	count() AS c,
    	track_genre
	FROM spotify GROUP BY track_genre
)

┌─varPop(c)─┐
│     	0   │
└───────────┘


11 row in set. Elapsed: 0.881 sec. Processed 39.00 thousand rows, 4.51 MB (44.26 thousand rows/s., 5.11 MB/s.)
```

可以看到每个流派都是 1000 行。方差为 0 证明数据集里全部 114 个流派都是如此。

### 直方图

任何早期的数据分析通常都会构建直方图，用来展示取值分布、判断可能的概率分布。例如，考虑 `danceability` 这一列：

> **Note**
>
> [Danceability](https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset#column-description) 衡量一首曲目适合跳舞的程度，综合考虑节奏、节奏稳定性、拍子强度和整体规律性等音乐元素。0.0 表示最不适合跳舞，1.0 表示最适合跳舞。

直方图可以用 [bar 函数](https://clickhouse.com/docs/en/sql-reference/functions/other-functions#bar)轻松构建。下面我们按保留一位小数的 danceability 分组，并绘制计数。这样得到的就是取值的分布。

```sql
SELECT
	round(danceability, 1) AS danceability,
	bar(count(), 0, max(count()) OVER ()) AS dist
FROM spotify
GROUP BY danceability
ORDER BY danceability ASC

┌─danceability─┬─dist─────────────────────────────────────────────────────────────────────────────┐
│       0      │ ▍                                                                            	  │
│      	0.1    │ ████▎                                                                        	  │
│      	0.2    │ █████████████▍                                                               	  │
│      	0.3    │ ████████████████████████                                                     	  │
│      	0.4    │ ████████████████████████████████████████████▋                                	  │
│      	0.5    │ ████████████████████████████████████████████████████████████████████▊        	  │
│      	0.6    │ ████████████████████████████████████████████████████████████████████████████████ │
│      	0.7    │ ██████████████████████████████████████████████████████████████████████       	  │
│      	0.8    │ ██████████████████████████████████████████                                   	  │
│      	0.9    │ ██████████▋                                                                  	  │
│       1      │ ▌                                                                            	  │
└──────────────┴──────────────────────────────────────────────────────────────────────────────────┘

11 rows in set. Elapsed: 0.839 sec. Processed 39.00 thousand rows, 4.48 MB (46.51 thousand rows/s., 5.34 MB/s.)
```

上面我们用窗口函数 `max(count()) OVER ()` 求出各组的最大计数，这样就不必为 bar 函数手工指定一个常量作为上界。

直方图的价值之一，是帮助人快速、直观地判断某个值是否服从正态分布，从而为应用其他统计技术打开可能。下面我们用同一个查询来探索其他几列。

> **Note**
>
> Energy 是 0.0 到 1.0 的度量，表示对强度与活跃度的感知。通常，能量高的曲目听起来快、响、嘈杂。例如死亡金属的能量很高，而巴赫的前奏曲在这个尺度上得分很低。

```sql
┌─energy─┬─dist─────────────────────────────────────────────────────────────────────────────┐
│  	0    │ ███████▍                                                                     	│
│	0.1  │ ███████████████▎                                                             	│
│	0.2  │ ████████████████████▌                                                        	│
│	0.3  │ ███████████████████████████▉                                                 	│
│	0.4  │ █████████████████████████████████████▌                                       	│
│	0.5  │ ███████████████████████████████████████████████▌                             	│
│	0.6  │ █████████████████████████████████████████████████████████▎                   	│
│	0.7  │ ███████████████████████████████████████████████████████████████████▌         	│
│	0.8  │ ██████████████████████████████████████████████████████████████████████▏      	│
│	0.9  │ ████████████████████████████████████████████████████████████████████████████████ │
│  	1    │ ███████████████████████████████████████▊                                     	│
└────────┴──────────────────────────────────────────────────────────────────────────────────┘
```

> **Note**
>
> Liveliness 衡量录音中听众的存在感。liveness 值越高，说明曲目越可能是现场演出。高于 0.8 的值很可能意味着这是现场版本。

它看起来不太可能正态分布 —— 大多数音乐是在录音棚里录的，结果就是左偏。

```sql
┌─liveness─┬─dist─────────────────────────────────────────────────────────────────────────────┐
│    	0  │ ███▍                                                                         	  │
│  	  0.1  │ ████████████████████████████████████████████████████████████████████████████████ │
│  	  0.2  │ ████████████████████████▎                                                    	  │
│  	  0.3  │ █████████████████▊                                                           	  │
│  	  0.4  │ █████████▌                                                                   	  │
│  	  0.5  │ ██▉                                                                          	  │
│  	  0.6  │ ██▌                                                                          	  │
│  	  0.7  │ ██▉                                                                          	  │
│  	  0.8  │ █▊                                                                           	  │
│  	  0.9  │ ██▏                                                                          	  │
│    	1  │ █▍                                                                           	  │
└──────────┴──────────────────────────────────────────────────────────────────────────────────┘
```

这并不总是构建直方图最有效的方式。这里我们已知范围（0-1），也控制了间隔（0.1），做法是保留一位小数。这在固定尺度上效果很好，但当我们不知道范围时就比较麻烦。对那些数据范围不太明确或固定的列，我们可以用 [histogram](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/parametric-functions#histogram) 函数。这时只需指定需要的分桶数，然后复用 bar 来绘图。

举个例子，考虑 loudness。

> **Note**
>
> Loudness 是一首曲目的整体响度，单位为分贝（dB）。

```sql
WITH (
    	SELECT histogram(20)(loudness)
    	FROM spotify
	) AS hist
SELECT
	round(arrayJoin(hist).1) AS lower,
	round(arrayJoin(hist).2) AS upper,
	bar(arrayJoin(hist).3, 0, max(arrayJoin(hist).3)) AS bar
ORDER BY arrayJoin(hist).1 ASC

┌─lower─┬─upper─┬─bar──────────────────────────────────────────────────────────────────────────────┐
│   -50 │   -48 │                                                                              	   │
│   -48 │   -45 │                                                                              	   │
│   -45 │   -41 │                                                                              	   │
│   -41 │   -38 │                                                                              	   │
│   -38 │   -35 │ ▎                                                                            	   │
│   -35 │   -32 │ ▍                                                                            	   │
│   -32 │   -30 │ ▊                                                                            	   │
│   -30 │   -27 │ █                                                                            	   │
│   -27 │   -25 │ █▋                                                                           	   │
│   -25 │   -21 │ ███▎                                                                         	   │
│   -21 │   -18 │ █████▋                                                                       	   │
│   -18 │   -15 │ ██████▉                                                                      	   │
│   -15 │   -13 │ ██████████▉                                                                  	   │
│   -13 │   -11 │ ██████████████████████                                                       	   │
│   -11 │	-8  │ ████████████████████████████████████████████▏                                	   │
│	-8  │	-6  │ ████████████████████████████████████████████████████████████████▉            	   │
│	-6  │	-3  │ ████████████████████████████████████████████████████████████████████████████████ │
│	-3  │	-1  │ ██████████████████▏                                                          	   │
│	-1  │ 	2   │ █                                                                            	   │
│ 	2   │ 	5   │                                                                              	   │
└───────┴───────┴──────────────────────────────────────────────────────────────────────────────────┘

20 rows in set. Elapsed: 0.883 sec. Processed 114.00 thousand rows, 13.05 MB (129.03 thousand rows/s., 14.77 MB/s.)
```

### Sparkbars

直方图很好用，但假设我们想理解某一列的取值在**不同子集**上的分布呢？比如曲目时长如何随流派变化？我们可以为每个流派生成一个直方图再比较 —— 那相当繁琐。[sparkbar](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/sparkbar) 函数让我们在一条查询里更高效地做到这一点。

下面我们可视化每个流派的曲目长度分布。这需要按流派和曲目长度分组，长度按最近的 10 秒取整。我们用这个子查询的结果为每个流派构建一条 spark bar，包含 50 个分桶。

```sql
SELECT
	track_genre,
	sparkbar(40)(CAST(duration_ms, 'UInt32'), c) AS distribution
FROM
(
	SELECT
    	track_genre,
    	count() AS c,
    	duration_ms
	FROM spotify
	GROUP BY
    	track_genre,
    	round(duration_ms, -4) AS duration_ms
	ORDER BY duration_ms ASC
) WHERE (duration_ms >= 60000) AND (duration_ms <= 600000)
GROUP BY track_genre
ORDER BY track_genre ASC

┌─track_genre───────┬─distribution─────────────────────────────┐
│ acoustic      	│ ▁▁▁▁▁▂▃▄▅▅▇▆█▇▆▄▃▂▁▂▁▁▁▁▁ ▁  ▁     	▁  │
│ afrobeat      	│ ▁▁ ▁▁▂▂▃▄▅▆▇▇█▆▅▃▂▃▂▂▁▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁ │
│ alt-rock      	│ ▁  ▁▁▂▂▄▅▇█▇▇▅▄▃▂▂▂▁▁▁▁▁▁ ▁▁▁▁  ▁  ▁   ▁ │
│ alternative   	│ ▁ ▁▂▂▂▃▅▆▅▇▇█▆▄▅▄▂▂▂▁▁▁▁▁▁▁▁   ▁▁▁▁ ▁  ▁ │
│ ambient       	│ ▁▂▃▂▄▄▄▅▆▅█▅▅▄▅▄▅▄▂▃▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁ │
│ anime         	│ ▁▂▃▃▃▃▃▃▄▆▄▅▆▆█▆▅▄▂▂▁▂▂▁▁▁▁ ▁ ▁  ▁  ▁  ▁ │
│ black-metal   	│ ▁▁▁▁▂▂▃▂▃▄▄█▆▅▆▇▇▆▆▅▆▄▄▃▃▃▂▃▂▂▂▁▂▁▁▁▁▁▁▁ │
│ bluegrass     	│ ▁▁▁▂▃▃▅▆▇▇▇█▆▄▄▄▃▃▂▂▂▁▁▁▁▁ ▁▁▁▁▁▁▁▁▁ ▁▁▁ │
│ blues         	│ ▁▁▁▃▂▃▇█▅▅▆▄▄▄▃▃▃▂▂▁▂▁▁▁▁▁▁▁▁ ▁  ▁  ▁  ▁ │
│ brazil        	│ ▁  ▁▁▂▃▅▅▇█▆▇▆█▆▅▅▄▃▃▂▂▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁ │
│ breakbeat     	│ ▁▁ ▁▁▁▁▁▃▄▇▆▅▇▇█▆▅▅▅▃▄▂▃▃▃▂▂▂▂▁▁▂▁▁ ▁ ▁▁ │
│ british       	│ ▁▁▂▁▃▄▅▇▆▆▅█▆▆▅▃▃▃▂▁▁▁▁▂▁▁▁▁▁ ▁▁▁▁	▁▁ │
│ cantopop      	│ ▁▁▁▁▁▂▃▃▂▂▃▅▆█▆▆▄▃▂▁▁▁▁▁   	▁   	▁  │
│ chicago-house 	│ ▁ ▁ ▁▁▂▂▂▄▃▅▄▅▅▅▆▆▇▇▆▅█▆▆▆▅▄▃▃▃▃▂▃▁▂▂▁▁▁ │
│ children      	│ ▄▅▅▇▆ ▆▅▆█▆ ▅▆▅▅▄ ▄▂▃▂ ▁▁▁▁▁ ▁▁ ▁▁ ▁▁  ▁ │
│ chill         	│ ▁▁▂▃▂▅▄▇▆█▇▇▄▆▄▃▂▂▂▂▁▁▁▁▁ ▁▁▁▁▁  ▁ 	▁  │
│ classical     	│ ▇█▇▂▂▂▄▄▃▃▃▃▂▃▃▂▂▃▃▂▂▁▁▁▂▁▂▁▁▂▁▁▁▁▁▁ ▁▁▁ │
│ club          	│ ▁▁▁▂▃▃▄▄▄▆▇▇▆█▆▅▄▃▃▂▂▂▁▁▁▁▁▁▁▁▁▁▁   ▁  ▁ │
│ comedy        	│ ▄▃▄▆▆▇█▇▇▆▇▆▅▅▅▃▆▄▃▂▃▃▁▁▂▂▂▂▁▁▁▁▁ ▁▁ ▁▁▁ │
│ country       	│ ▁   ▂▂▂▄▆▆█▇▆▆▃▂▂▂▁▁ ▁▁▁▁ ▁  ▁     	▁  │
│ dance         	│ ▁   ▁▁▁▂▂▃▄▆▆█▆▅▃▂▃▃▁▁▁▁▁▁▁▁▁ ▁▁▁  ▁  ▁▁ │
│ dancehall     	│ ▁ ▁▁▁▁▁▂▄▆▆█▇▇▇▆▄▃▂▁▁▁▁▁  ▁  ▁▁▁   ▁ ▁ ▁ │
│ death-metal   	│ ▁▁▂▁▂▃▂▄▃▅▆▇█▇▆▇▅▄▄▃▂▂▁▁▁▂▁▁▁▁▁▁▁▁ ▁▁▁ ▁ │
│ deep-house    	│ ▁▂▃▅▆█▇▅▅▃▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁▁▁▁▁ │
│ detroit-techno	│ ▁▁▁▁▁▁▂▂▂▄▅▃▄▅▄▅▄▅▅▆▇▄█▅▆▇▆▅▅▄▄▃▂▃▂▁▁▁▂▁ │
│ disco         	│ ▁▁  ▁▂▃▅▆█▆▅▆▅▃▂▂▂▂▁▁▁▂▁▁▁▁▁▁▁▁▁ ▁▁▁   ▁ │
│ disney        	│ ▃▆▇▄▄▇▇▆█▅▆▇▅▅▅▄▃▃▃▂▁▂▁▁▁▁▁▁▁▁▁▁▁▁ ▁ ▁ ▁ │
│ drum-and-bass 	│ ▁ ▁▁ ▁ ▁▂▂▃▅▅▄▅▄█▅▄▄▄▃▃▂▂▁▁▁▁▁▁▁ ▁▁▁▁▁ ▁ │
│ dub           	│ ▁▁▁ ▁ ▁▂▂▂▄▃▅█▆▇▇▇▅▄▃▃▂▂▂▂▁▁▁▁▁▁▁▁▁▁▁ ▁▁ │
│ dubstep       	│ ▁▁▁▁ ▁▁▁▂▁▃▄▄▅█▆▇▇▆▅▃▃▂▂▂▁▁▁▁▁▁▁▁ ▁▁▁  ▁ │
│ edm           	│ ▁  ▁▁▁▂▂▄▅ ▇█▅▆▆▄▂▂▂ ▁▁▁▁▁▁▁▁▁  ▁▁▁   ▁▁ │
│ electro       	│ ▁▁▁▁▂▄▄▆▇▆ ▄█▃▃▂▂▁▁▁ ▁▁▁▁ ▁▁▁▁     	▁  │
│ electronic    	│ ▁▁▁▁▂▃▄▆█▇▇▆▆▄▄▃▂▂▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁▁▁▁ │
│ emo           	│ ▁▂▂▃▄▅▆█▇▇▇▇█▅▅▂▂▂▂▂▁▁▁ ▁▁▁▁▁ ▁  ▁ 	▁  │
│ folk          	│ ▁ ▁▁▁▁▂▃▃▅▇█▇▅▆▄▅▄▃▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁  ▁ │
│ forro         	│ ▁▁▁▁▂▃▅▆▆█▇▅▇▄▅▃▃▃▂▁▁▁▁▁▁▁▁ ▁▁ ▁▁	▁ ▁    │
│ french        	│ ▁▁▁▁▂▃▅▅█▇▇▆▅▃▃▂▂▁▁▂▁▁▁ ▁▁▁ ▁▁ ▁   ▁   ▁ │
│ funk          	│ ▁ ▁▁▂▂▅▇█▆▅▆▄▃▄▃▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁▁▁▁▁▁▁▁ │
│ garage        	│ ▁▁▁▁▂▃▃▄▄▅█▆▅▆▅▄▃▂▂▁▁▁▁▁▁▁ ▁▁▁▁▁▁  ▁   ▁ │
│ german        	│ ▁▂▂▁▂▄▆▆▇█▆▅▆▄▃▂▁▂▃▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁ │
│ gospel        	│ ▁ ▁▁▁▁▁▁▂▂▃▃▄▅█▇▅▅▄▃▃▂▂▂▂▂▁▁▂▁▁▁▁▁ ▁▁▁▁▁ │
│ goth          	│ ▁▁ ▁▁▂▂▄▄▅█▅▇▇▅▅▅▅▅▃▃▂▂▁▁▂▁▁▁▁▁ ▁▁  ▁▁▁▁ │
│ grindcore     	│ █▇▆▄▄▄▄▃▃▄▃▃▃▂▂▃▂▁▁▁▁▁▁▁▁▁▁▁▁ ▁▁▁   ▁  ▁ │
│ groove        	│ ▁ ▁▁▁▂▄▆▆█▆▆▆▅▅▅▃▄▃▂▂▂▁▂▂▁▁▁▁▁▁▁▁▁▁▁▁  ▁ │
│ grunge        	│ ▁▁▁▁▁▁▂▂▄▄▆▇█▅▅▅▃▂▂▁▁▁▁▁▁▁▁▁▁▁  ▁ ▁▁   ▁ │
│ guitar        	│ ▁▁▂▂▃▄▆▅▇▇█▇▇▄▃▃▃▃▃▂▁▂▂▁▂▁▁▁▁▁ ▁▁  ▁▁ ▁▁ │
│ happy         	│ ▁▁▁▁▁▂▂▃▅█▇▇▇▅▄▃▃▃▄▃▃▂▂▂▁▁▁▁▁▁ ▁  ▁▁   ▁ │
│ hard-rock     	│ ▁▂▁▂▂▂▄▇▆▆█▇▇▆▇▇▃▄▄▃▂▃▂▂▁▂▁▁▁▁▁▁▁▁ ▁▁▁▁▁ │
│ hardcore      	│ ▁▂▂▂▃▄▃▄▆▅▆▇█▇▆▄▄▃▃▂▂▁▁ ▁▁▁  ▁  ▁  	▁  │
│ hardstyle     	│ ▁ ▁▁▁▁▁▂▄▆▇█▅▆▅▅▃▂▃▂▂▁▁▁▁▂▁▁▁▁▁▁▁▁▁▁▁ ▁▁ │
│ heavy-metal   	│ ▁▁▁▁▁▁▂▂▃▄▅▆▆▆█▅▅▄▄▃▃▂▂▁▁▁▁▁▁▁▁▁▁▁  ▁  ▁ │
│ hip-hop       	│ ▁▁▁▁▁▁▁▃▃▆▅█▇▆▅▄▃▃▂▂▁▁▁▁▁▁▁▁▁▁▁ ▁	▁▁▁    │
│ honky-tonk    	│ ▁▁▁▁▁ ▂▂▄▅ ▇█▆▅ ▃▂▁▁ ▁▁▁▁ ▁▁	▁  	▁      │
│ house         	│ ▁ ▁▂▃▅▇▇ █▆▇▆▄▂▂ ▂▁▁▁▁▁▁  ▁▁▁▁▁▁ 	▁ ▁    │
│ idm           	│ ▂▁▂▂▂▂▂▄▄▅▆▆▅▆█▇▅▆▄▄▄▄▃▂▃▂▂▁▂▁▁▁▂▁▁▁▁▁ ▁ │
│ indian        	│ ▁▁▁▁▁▁▂▃▄▅▆▆▇█▆▆▅▆▆▅▄▃▂▂▁▂▁▁▁▁▁▁  ▁  ▁ ▁ │
│ indie         	│ ▁▁▁▁▁▁▃▃▅▅▅▆█▅▇▅▅▅▃▃▃▁▃▂▁▁▁▁▁ ▁▁▁▁ ▁   ▁ │
│ indie-pop     	│ ▁ ▁▁▁▄▃▄▅█▇▅▆▆▄▃▃▂▂▁▁▁▁▁ ▁▁▁▁▁▁▁ ▁ 	▁  │
│ industrial    	│ ▁▁▁▁▁▂▂▂▄▃▆█▆▆▅▅▄▄▄▃▂▂▂▂▁▁▁▁▁▁▁▁▁▁▁  ▁ ▁ │
│ iranian       	│ ▄▂▂▂▂▂▂▃▃▅▆▅▆▆▆▇▅▇█▆▇▅▅▅▄▄▅▃▂▂▃▁▂▂▁▂▁▁▂▁ │
│ j-dance       	│ ▁▁ ▁▁▁▁▁▂▄▅▆█▇▆▅▄▂▃▁▁▁▁▁▁▁▁▁▁▁▁  ▁  ▁  ▁ │
│ j-idol        	│ ▁▁▁ ▁▁▁▁▂▂▃▅▅▇█▆▆▄▄▂▂▁▁▁▁▁   ▁     	▁  │
│ j-pop         	│ ▁▁▁▁▁▁▂▂▂▄▆▆▆▆▇▆█▄▃▂▂▂▂▁▁▁▁ ▁▁ ▁▁  ▁   ▁ │
│ j-rock        	│ ▁▂ ▁▁▁▂▂▄▅▆▇█▇▇▅▄▃▂▂▃▁▁▁▁▁▁▁▁  ▁  ▁▁▁  ▁ │
│ jazz          	│ ▁▂ ▁▆▄▆▄▆█▅▄▃▃▂▂▁▁▁▁▁▁▁▁▁ ▁▁▁  ▁▁	▁▁▁    │
│ k-pop         	│ ▁▁▁▁▁▁▁▂▅▆▆█▅▇▆▄▄▃▄▃▃▂▂▁▁▁▁▁▁▁▁▁▁ ▁▁▁ ▁▁ │
│ kids          	│ ▄▄▄▅█▆▆▇▆▆▆▅▄▃▂▁▁▁▁▁ ▁▁ ▁▁▁     	▁  ▁   │
│ latin         	│ ▁	▁▂▁ ▂▃▅▄ ▇▆█ ▆▆▆▃ ▄▂▂ ▁▁▁▁ ▁▁	▁▁     │
│ latino        	│ ▁▁▁▂▂ ▁▂▄▅▄ █▆▆▆▅ ▅▃▃▂ ▂▁▁▁▁ ▁▁ ▁   ▁ ▁▁ │
│ malay         	│ ▁▁▁▁▁▂▃▃▄▅▇▆▇▆▇█▇▅▄▃▃▃▂▁▁▁▁▁▁▁▁▁▁▁  ▁▁▁▁ │
│ mandopop      	│ ▁   ▁ ▁▁▁▁▂▂▂▄▅▇▆█▇▅▄▂▂▂▁▁▁▁▁▁ ▁ ▁ 	▁  │
│ metal         	│ ▁▁▁▁▁▁▁▂▃▄▅█▆▆▄▃▃▃▂▃▁▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁▁ │
│ metalcore     	│ ▁▁▁▁▁▁▂▂▄▆▇▇█▅▄▃▃▂▁▁▁▁▁▁▁▁▁  ▁ ▁ ▁▁	▁  │
│ minimal-techno	│ ▁  ▁▁▂▂▂▂▂▄▇▄▄▄▄▅▄▄▅▄▆▆█▇▆▆▅▆▅▄▄▅▂▂▂▂▁▁▁ │
│ mpb           	│ ▁▁▁▁▁▁▂▃▄▅█▇▇▆▄▄▃▃▂▂▁▁▁▁▁▁▁▁▁ ▁ ▁	▁▁▁    │
│ new-age       	│ ▁▁▁▁▂▂▄▄▄▇▇▆█▇▇▅▄▆▄▄▄▃▃▃▃▂▂▂▂▁▂▁▁▁▂▁▁▁▁▁ │
│ opera         	│ ▁▁▂▂▂▂▃▄▄▆▆█▆▇▆▅▃▃▂▂▁▁▁▁▁▁▁▁▁▁ ▁  ▁ ▁▁▁▁ │
│ pagode        	│ ▁▁▁▁▂▄▅▆▇█▆▅▃▃▂▂▂▁▁▁▁▁▁▁▁▁▁▁ ▁▁▁▁  	▁  │
│ party         	│ ▁▁ ▁▁▁▁▂▃▄▅█▆▆▆▃▁▁▁▁▁  ▁  ▁	▁   	▁  │
│ piano         	│ ▁▁▁▂▄▄█▆▇▅▇▆▆▇▅▃▂▃▂▂▁▁▁▁▁▁▁▁▁ ▁▁   	▁  │
│ pop           	│ ▁▁▁▁▁▁▂▄█▇▇▅▆▅▄▃▂▂▂▁▁▁▁▁▁▁▁   ▁ ▁  	▁  │
│ pop-film      	│ ▁▁▁▁▁▁▁▁▂▃▄▅▅▆▇▇▇█▇▆▇▄▃▃▂▁▁▁▁▁▁▁ ▁▁ ▁  ▁ │
│ power-pop     	│ ▁▂▂▃▃▄▆▅▆▇▆█▇▅▆▆▄▄▄▃▂▁▁▁▁▁▁▁▁▁▁▁▁ ▁▁  ▁▁ │
│ progressive-house │ ▁▁▁▁▂▅▆█▇▇▇▄▂▂▁▂▁▂▁▁▁▁▁▁▁▁▁▁▁▁   ▁▁ ▁▁ ▁ │
│ psych-rock    	│ ▁▁▁▄▃▄▅█▆▄▅▄▃▃▃▃▁▁▂▂▁▁▁▁▁▁▁▁▁ ▁ ▁▁▁▁▁▁▁▁ │
│ punk          	│ ▁▁▁▁▃▂▃▅▆▆▇█▅▃▃▃▂▂▁▁▁▁▁▁▁▁▁▁  ▁▁ ▁  ▁  ▁ │
│ punk-rock     	│ ▁▁▁▁▂▂▃▄▆▆▇█▅▄▄▃▂▁▁▁▁▁ ▁▁▁▁▁▁ ▁  ▁▁ ▁  ▁ │
│ r-n-b         	│ ▁ ▁▂▃▃█▅▆▇▇▅▄▄▃▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁  ▁ ▁ ▁▁▁ │
│ reggae        	│ ▂▁▂▃▄▅▇▇█▅▆▅▃ ▃▂▂▁▁▁▁▁▁▁ ▁ ▁▁ ▁▁▁  	▁  │
│ reggaeton     	│ ▁   ▁▁▂▃ ▄▅█▇▇▅▅ ▄▃▃▁▂▁▁ ▁▁▁▁▁▁   ▁ ▁▁ ▁ │
│ rock          	│ ▁▁▁▄▁▂▂▄▃▅▆▆▆█▅▄▃▂▂▂▁▁▁▁▁▁▁▁▁ ▁  ▁▁  ▁ ▁ │
│ rock-n-roll   	│ ▁▁▁▂▄▅█▅▃▃▂▂▂▁▁▁▁▁ ▁▁▁▁ ▁          	▁  │
│ rockabilly    	│ ▁▁▁▁ ▅▅▅ ▅█▄ ▃▃▃ ▂▂▂ ▂▁▂ ▁▁▁ ▁▁  ▁▁  ▁▁▁ │
│ romance       	│ ▁▁▁▁▂▂▄▄▇█▇▇▆▄▃▄▃▂▁▂▁▁▁▁▁▁▁▁ ▁ ▁ ▁ ▁  ▁▁ │
│ sad           	│ ▁▁ ▁▂ ▄▃ ▆ ▇▇ █▆ ▅ ▅▄ ▃▂ ▂ ▁▁ ▁▁ ▁ ▁▁ ▁▁ │
│ salsa         	│ ▁ ▁▂▂▂▂▃▃▃▅▅▆█▇▇▅▃▂▂▂▁▁▁▁▁▁▁ ▁▁▁ ▁ ▁ ▁ ▁ │
│ samba         	│ ▁▁▂▂▂▂▂▃▅▄▇▆▆█▅▅▄▃▃▂▂▁▁▁▁▁▁▁▁▁  ▁▁  ▁  ▁ │
│ sertanejo     	│ ▁▁▃▅▇▇█▅▄▄▄▂▁▁▂▁▁▁▁▁▁▁▁▁▁          	▁  │
│ show-tunes    	│ ▂▂▃▃▃▄▄▆▆▄▆█▄▅▄▃▂▂▂▂▁▂▁▁▁▁▁▁▁▁ ▁▁▁▁ ▁▁▁▁ │
│ singer-songwriter │ ▁▁▁▁▁▁▂▃▄█▄▅▆▅▅▄▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁  ▁▁ ▁ │
│ ska           	│ ▁▁▁▁▂▂▃▄▅▆▇█▇▅▆▃▃▃▂▂▂▁▁▁▁▁▁ ▁▁▁ ▁ ▁   ▁▁ │
│ sleep         	│ ▄▅▅▃▇▆▄▅▆█▅▄▃▃▂▁▁▁▁▁▁ ▁▁ ▁▁ ▁   ▁ ▁  ▁▁▁ │
│ songwriter    	│ ▁▁▁▁▁▁▂▃▄█▄▅▆▅▅▄▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁ ▁  ▁▁ ▁ │
│ soul          	│ ▁▁ ▁▂▅▆▇█▅▄▄▃▃▂▂▁▁▁▁▁▁▁▁▁▁▁▁  ▁    	▁  │
│ spanish       	│ ▁▁ ▁▁▂▄▄▅█▇▇▆▅▄▂▂▂▂▁▁▁▁▁▁ ▁▁ ▁ ▁ ▁   ▁ ▁ │
│ study         	│ ▁▁ ▂▃ ▄ ▅▇ █ ▆▅ ▃ ▂▂ ▁ ▁▁ ▁ ▁▁ ▁ ▁▁ ▁ ▁▁ │
│ swedish       	│ ▁▁▁ ▁▁▂▂▄▆█▅▅▄▄▂▂▂▂▁▁▁▁▁▁▁▁▁▁ ▁▁▁  	▁  │
│ synth-pop     	│ ▁▁▁▁▁▁▁▂▄▄▅▇█▇▇▅▃▃▃▂▂▂▁▁▁▁▁▁▁ ▁▁▁▁▁▁▁▁ ▁ │
│ tango         	│ ▁▁▁▁▃▅▆█▇▆▅▃▂▂▂▁▁▁▁▁▁▁▁▁▁▁  ▁  ▁ ▁ ▁   ▁ │
│ techno        	│ ▁▁▁▁▁▁▂▃▄▅█▇▆▄▃▃▃▃▃▃▃▃▃▄▄▄▃▄▂▃▂▂▂▁▁▁▁▁ ▁ │
│ trance        	│ ▁▁▁▁▄▃▅▅▅█▇▆▅▃▃▂▃▂▂▃▂▂▂▃▂▃▂▂▂▂▂▃▂▁▁▁▁▁▁▁ │
│ trip-hop      	│ ▁▁ ▁▁▁▁▁▃▄▇▇█▇▆▆▅▆▅▄▄▃▃▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁ │
│ turkish       	│ ▁▁▁▁▁▁▃▃▃▄▆█▇▇▅▆▅▅▅▄▂▂▂▂▁▁▁▁▁▁ ▁▁▁▁ ▁  ▁ │
│ world-music   	│ ▁▁▁▁▂▁▁▁▂▂▅▅▇█▅▇▅▆▄▄▃▃▂▃▂▂▂▂▁▂▁▁▁▁▁▁▁▁▁▁ │
└───────────────────┴──────────────────────────────────────────┘

114 rows in set. Elapsed: 0.836 sec. Processed 39.00 thousand rows, 4.51 MB (46.64 thousand rows/s., 5.39 MB/s.)
```

我们留给读者去挖掘自己喜欢流派的洞见。正如你可能预料的，儿童类（kids/children）通常相当短，但它和你最初可能没想到的一个有意思的流派 —— grindcore —— 的共同点更多。

## 统计函数

对数据的属性和分布有了基本理解之后，我们现在可以用 ClickHouse 做更深入的统计分析。ClickHouse 支持一些额外的[分析函数来简化查询](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference)，否则这些查询可能相当复杂。下面我们探索其中一部分能力。

### 相关性

理解数据集中各列如何相关，是任何统计分析的第一步，它为后续的机器学习打下基础，有助于特征选择这类任务。

ClickHouse 提供了若干相关性函数来帮忙。经典做法里，相关矩阵是理解数据中线性关系的一个不错的起点。corrMatrix 函数可以简洁地做到这一点：

```sql
SELECT corrMatrix(tempo, danceability, energy, loudness, speechiness, acousticness, instrumentalness, liveness)
FROM spotify

┌─corrMatrix(tempo, danceability, energy, loudness, speechiness, acousticness, instrumentalness, liveness)───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ [[1,-0.05044987143124536,0.24785050980263046,0.21244589657950352,0.017273223330482177,-0.20822414719632454,-0.05033040132787979,0.0005997673112923729],[-0.05044987143124536,1,0.1343254834689951,0.2590767331737369,0.10862608966979727,-0.17153333095375695,-0.185606249730123,-0.13161685668572762],[0.24785050980263046,0.1343254834689951,1,0.7616899598908039,0.14250886780871763,-0.7339063209686977,-0.18187921111248384,0.18479552229595278],[0.21244589657950352,0.2590767331737369,0.7616899598908039,1,0.060826328125056596,-0.5898026667486788,-0.4334768619919035,0.07689866201094041],[0.017273223330482177,0.10862608966979727,0.14250886780871763,0.060826328125056596,1,-0.0021863357894036767,-0.08961576482389075,0.20521905734843637],[-0.20822414719632454,-0.17153333095375695,-0.7339063209686977,-0.5898026667486788,-0.0021863357894036767,1,0.10402711936289526,-0.020700360822699642],[-0.05033040132787979,-0.185606249730123,-0.18187921111248384,-0.4334768619919035,-0.08961576482389075,0.10402711936289526,1,-0.07989258226234942],[0.0005997673112923729,-0.13161685668572762,0.18479552229595278,0.07689866201094041,0.20521905734843637,-0.020700360822699642,-0.07989258226234942,1]] │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

1 row in set. Elapsed: 0.844 sec. Processed 40.00 thousand rows, 4.53 MB (47.38 thousand rows/s., 5.37 MB/s.)
```

好吧，得承认这东西相当难读！要用我们大多数人熟悉的那种漂亮网格，还需要多写一点 SQL，借助 ClickHouse 的数组函数。

```sql
WITH matrix AS
    (
        SELECT arrayJoin(arrayMap(x -> arrayPushFront(x.2, x.1), arrayZip(['tempo', 'danceability', 'energy', 'loudness', 'speechiness', 'acousticness', 'instrumentalness', 'liveness'],
        arrayMap(row -> arrayMap(col -> round(col, 3), row),  corrMatrix(tempo, danceability, energy, loudness, speechiness, acousticness, instrumentalness, liveness))::Array(Array(String))))) AS matrix
        FROM spotify
    )
SELECT
    matrix[1] AS ` `,
    matrix[2] AS tempo,
    matrix[3] AS danceability,
    matrix[4] AS energy,
    matrix[5] AS loudness,
    matrix[6] AS speechiness,
    matrix[7] AS acousticness,
    matrix[8] AS instrumentalness,
    matrix[9] AS liveness
FROM matrix
```

```sql
┌─ ────────────────┬─tempo──┬─danceability─┬─energy─┬─loudness─┬─speechiness─┬─acousticness─┬─instrumentalness─┬─liveness─┐
│ tempo            │ 1      │ -0.05        │ 0.248  │ 0.212    │ 0.017       │ -0.208       │ -0.05            │ 0.001    │
│ danceability     │ -0.05  │ 1            │ 0.134  │ 0.259    │ 0.109       │ -0.172       │ -0.186           │ -0.132   │
│ energy           │ 0.248  │ 0.134        │ 1      │ 0.762    │ 0.143       │ -0.734       │ -0.182           │ 0.185    │
│ loudness         │ 0.212  │ 0.259        │ 0.762  │ 1        │ 0.061       │ -0.59        │ -0.433           │ 0.077    │
│ speechiness      │ 0.017  │ 0.109        │ 0.143  │ 0.061    │ 1           │ -0.002       │ -0.09            │ 0.205    │
│ acousticness     │ -0.208 │ -0.172       │ -0.734 │ -0.59    │ -0.002      │ 1            │ 0.104            │ -0.021   │
│ instrumentalness │ -0.05  │ -0.186       │ -0.182 │ -0.433   │ -0.09       │ 0.104        │ 1                │ -0.08    │
│ liveness         │ 0.001  │ -0.132       │ 0.185  │ 0.077    │ 0.205       │ -0.021       │ -0.08            │ 1        │
└──────────────────┴────────┴──────────────┴────────┴──────────┴─────────────┴──────────────┴──────────────────┴──────────┘

8 rows in set. Elapsed: 0.714 sec. Processed 2.00 thousand rows, 232.29 KB (2.80 thousand rows/s., 325.17 KB/s.)
```

也许不足为奇，energy 与 loudness 正相关！稍微更有洞察力一点的，是 acousticness（“0.0 到 1.0 的置信度度量，表示曲目是否为原声；1.0 表示高度确信是原声”）与 energy 之间的负相关 —— 这说明能量越高的曲目越不原声。原声曲目听起来也更安静。

相关矩阵虽然有用，但它假设取值之间是线性关系 —— 即使在我们这个简单数据集里，这也很难成立。比如 popularity 不太可能与上述任何属性呈线性关系，但我们仍可能预期存在某种关系。相关矩阵也只适用于数值，对类别变量不适用。

### 检验零假设

假设检验是统计学的基本概念，在推断和决策中起着关键作用。零假设（null hypothesis）用样本数据来评估某个论断或研究假设是否成立。

我们用整体数据的一个子集，声明所研究的总体之间没有显著差异。这一般表述为某种相等性陈述：两个或多个组相等，或者变量之间没有关系。

通过统计检验，我们想判断样本数据中是否有足够证据来拒绝零假设、转而接受备择假设 —— 注意，这个备择假设本身并没有被定义。

#### Student t 检验

要检验一个假设，我们可以用 student t 检验。它让我们可以评估「两个总体的均值相等」这个零假设。

举个例子，我们也许这样陈述：

_音乐的 explicit 属性对它是否适合跳舞没有影响。_

更具体地说：

_explicit 音乐的平均 danceability 与非 explicit 音乐相同。_

T 检验假设数据近似正态，且方差相近。这在结果集较小（比如少于 30）时尤为重要。不过，正如前面所示，danceability 看起来确实是正态的。我们的方差也相近，而且 explicit 音乐的样本量很大：

```sql
SELECT explicit, varPop(danceability), count() AS c
FROM spotify
GROUP BY explicit

┌─explicit─┬─varPop(danceability)─┬──────c─┐
│ false	│ 0.029643285945200746    │ 104253 │
│ true 	│ 0.029892924927367216    │   9747 │
└──────────┴──────────────────────┴────────┘

2 rows in set. Elapsed: 0.840 sec. Processed 77.00 thousand rows, 8.81 MB (91.69 thousand rows/s., 10.49 MB/s.)
```

这些性质都满足之后，在 ClickHouse 里做 t 检验就很简单：

```sql
SELECT studentTTest(danceability, explicit)
FROM spotify

┌─studentTTest(danceability, explicit)─┐
│ (-41.67680374902913,0)           	   │
└──────────────────────────────────────┘

1 row in set. Elapsed: 0.841 sec. Processed 2.00 thousand rows, 232.29 KB (2.38 thousand rows/s., 276.13 KB/s.)
```

这里的关键值是元组里的第二个值，也就是 p 值。它表示在零假设成立的前提下，得到与观测结果同样极端或更极端结果的概率。

在这个例子里，我们的 p 值实际上等于 0。这意味着 explicit 与非 explicit 音乐 danceability 样本均值之间观测到的差异，不可能仅靠随机波动产生。因此我们可以拒绝「explicit 音乐与 danceability 无关」这个零假设。

#### Welch t 检验

welch t 检验提供与标准 t 检验类似的能力，但允许方差不同。用它我们可以检验这个假设：

_音乐的 explicit 属性对其 valence 没有影响。_

> **Note**
>
> Valence 描述一首曲目传达的音乐正面程度。

它同样近似正态分布，但方差不同：

```sql
┌─valence─┬─dist─────────────────────────────────────────────────────────────────────────────┐
│   	0 │ █████████████████████▌                                                       	 │
│ 	  0.1 │ █████████████████████████████████████████████████████████▎                   	 │
│ 	  0.2 │ ████████████████████████████████████████████████████████████████████████████▎	 │
│ 	  0.3 │ █████████████████████████████████████████████████████████████████████████████▎   │
│ 	  0.4 │ ████████████████████████████████████████████████████████████████████████████████ │
│ 	  0.5 │ ████████████████████████████████████████████████████████████████████████████▌	 │
│ 	  0.6 │ ████████████████████████████████████████████████████████████████████████▎    	 │
│ 	  0.7 │ ███████████████████████████████████████████████████████████████████▏         	 │
│  	  0.8 │ ████████████████████████████████████████████████████████▉                    	 │
│ 	  0.9 │ ████████████████████████████████████████████▍                                	 │
│   	1 │ ███████████████▍                                                             	 │
└─────────┴──────────────────────────────────────────────────────────────────────────────────┘
```

```sql
SELECT
	explicit,
	varPop(valence),
	count() AS c
FROM spotify
GROUP BY explicit

┌─explicit─┬──────varPop(valence)─┬──────c─┐
│ false	   │  0.06861382619038442 │ 104253 │
│ true 	   │ 0.052252604489216155 │   9747 │
└──────────┴──────────────────────┴────────┘

2 rows in set. Elapsed: 0.857 sec. Processed 2.00 thousand rows, 232.29 KB (2.33 thousand rows/s., 270.96 KB/s.)
```

Welch 的 t 检验在 ClickHouse 里同样简单：

```sql
SELECT welchTTest(valence, if(explicit, 1, 0))
FROM spotify

┌─welchTTest(valence, if(explicit, 1, 0))──┐
│ (1.2775135699871494,0.20144516672703286) │
└──────────────────────────────────────────┘

1 row in set. Elapsed: 0.839 sec. Processed 40.00 thousand rows, 4.53 MB (47.65 thousand rows/s., 5.40 MB/s.)
```

这次我们无法拒绝假设。因此我们无法断定 explicit 属性是否与正面程度相关。

### 度量关联性

在统计学里，「关联」（association）指数据集中两个或多个变量之间的关系或联系，它度量一个变量的变化如何与另一个变量的变化相关联。这对理解数据集内部的依赖与模式至关重要。

Cramer's V 和 Theil's U 都是关联性度量。[Cramer's V](https://en.wikipedia.org/wiki/Cram%C3%A9r%27s_V) 度量两个类别变量之间的关联，[Theil's U](https://en.wikipedia.org/wiki/Uncertainty_coefficient) 度量一个类别变量与一个名义或连续变量之间的关联。这两者在 ClickHouse 里都有对应的分析函数支持。

> **Note**
>
> 类别变量指以类别或分组为取值的变量。它们可以是名义型（没有内在顺序或排名）或有序型（带有自然顺序或排名）。在我们的 Spotify 数据集里，`explicit`（是否含露骨歌词，true = 是，false = 否或未知）、`track_genre`、`artists` 和 `key`（曲目所在的调，整数按标准 Pitch Class 记法映射到音高）都属于类别变量。`popularity` 取值 0（不流行）到 100（流行），属于有序变量。

下面我们为这些变量计算相对 popularity 的 Cramer's V：

```sql
SELECT
	cramersV(popularity, explicit),
	cramersV(popularity, key),
	cramersV(popularity, track_genre),
	cramersV(popularity, artists)
FROM spotify

Row 1:
──────
cramersV(popularity, explicit):	0.1111421067814236
cramersV(popularity, key):     	0.049664681157575566
cramersV(popularity, track_genre): 0.16617136848279976
cramersV(popularity, artists): 	0.6256530277850572

1 row in set. Elapsed: 0.843 sec. Processed 51.15 thousand rows, 5.87 MB (60.65 thousand rows/s., 6.96 MB/s.)
```

Cramer's V 的取值范围是 0 到 1，0 表示无关联，1 表示完全关联。如你所料，popularity 与 artists 之间明显有很强的关联。

我们鼓励用户在这里继续探索其他可能的关联。ClickHouse 还支持带偏差校正的 Cramer's V 版本（当数据不平衡或样本较小时，这是该算法常见的挑战）—— [cramersVBiasCorrected](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/cramersvbiascorrected)。这提示我们，关联可能并不像最初测得的那么强：

```sql
SELECT
	cramersVBiasCorrected(popularity, explicit),
	cramersVBiasCorrected(popularity, key),
	cramersVBiasCorrected(popularity, track_genre),
	cramersVBiasCorrected(popularity, artists)
FROM spotify
FORMAT Vertical

Row 1:
──────
cramersVBiasCorrected(popularity, explicit):	0.10712361030835567
cramersVBiasCorrected(popularity, key):     	0.03986895101010225
cramersVBiasCorrected(popularity, track_genre): 0.1632331461526432
cramersVBiasCorrected(popularity, artists): 	0.34027056010204915

1 row in set. Elapsed: 0.857 sec. Processed 40.00 thousand rows, 4.53 MB (46.67 thousand rows/s., 5.29 MB/s.)
```

Theil's U 是一种关联度量，量化一个变量能提供多少关于另一个变量的信息，更简单地说，就是因变量的随机性能被自变量解释多少。

下面我们用 [APPLY 语法](https://clickhouse.com/docs/en/sql-reference/statements/select#apply)为因变量 `artists` 与其他连续变量计算 Theil's U，看看是否存在明显的关联。我们把这些连续变量转成有序型，因为当前 Theil's U 的实现要求如此：

```sql
SELECT * EXCEPT (`Unnamed: 0`, album_name, track_id, artists, track_name, time_signature, track_genre) APPLY x -> theilsU(artists, round(x * 10))
FROM spotify
FORMAT Vertical

Row 1:
──────
theilsU(artists, round(multiply(popularity, 10))):   	-0.3001786653454836
theilsU(artists, round(multiply(duration_ms, 10))):  	-0.9276605586651611
theilsU(artists, round(multiply(explicit, 10))):     	-0.02444367883018377
theilsU(artists, round(multiply(danceability, 10))): 	-0.12620692012945478
theilsU(artists, round(multiply(energy, 10))):       	-0.15039240344091118
theilsU(artists, round(multiply(key, 10))):          	-0.14364542076020673
theilsU(artists, round(multiply(loudness, 10))):     	-0.377285103342597
theilsU(artists, round(multiply(mode, 10))):         	-0.03448619204892218
theilsU(artists, round(multiply(speechiness, 10))):  	-0.07546345974559064
theilsU(artists, round(multiply(acousticness, 10))): 	-0.14720970877815828
theilsU(artists, round(multiply(instrumentalness, 10))): -0.08060433390539239
theilsU(artists, round(multiply(liveness, 10))):     	-0.08880043710056783
theilsU(artists, round(multiply(valence, 10))):      	-0.14408203139969228
theilsU(artists, round(multiply(tempo, 10))):        	-0.524866311749112

1 row in set. Elapsed: 0.991 sec. Processed 114.00 thousand rows, 13.05 MB (115.01 thousand rows/s., 13.17 MB/s.)
```

需要强调一点：Theil's U 是不对称的，也就是说 `theilsU(X, Y)` 不一定等于 `theilsU(Y, X)`。

上面的部分关联看起来很直观。我们会预期多数艺人的音乐速度相近，而艺人会影响曲目的流行度。令人意外的是，艺人写的歌长度也相近。

> 💡 **译注**：为什么 Cramer's V 和 Theil's U 的结论会差这么多？Cramer's V 基于卡方统计量，衡量两个类别变量的列联表偏离独立的程度；当某个变量的基数很高（这里 artists 有上千个取值、每格样本很少），卡方会被严重高估，所以 0.63 掉到偏差校正后的 0.34。Theil's U 基于「条件熵能消掉多少不确定性」，对高基数变量天然更保守，还会出现负值（说明用 X 预测 Y 比不用还差）。判断 association 强弱时，看哪个指标取决于你要回答的是「两个类别是否相关」还是「X 能减少多少关于 Y 的不确定性」。

## 用 UDF 简化

之前的例子之所以简单，是因为这个 Hugging Face 数据集只有一个 Parquet 文件。对那些有多个文件的数据集，我们可以把它们列出来，在 pattern 里作为后缀选项使用。比如我们最初的 `blog_authorship_corpus` 数据集就包含 3 个文件。

```bash
https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0000.parquet
https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0001.parquet
https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/validation/0000.parquet
```

用 URL pattern，我们可以用下面这个模式捕获这 3 个文件：

```bash
https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/{train/0000,train/0001,validation/0000}.parquet
```

我们的 url 函数接受这种 pattern，从而让我们一次查询多个文件。

```sql
SELECT count() FROM url('https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/{train/0000,train/0001,validation/0000}.parquet')
```

虽然可行，但面对更长的文件清单时这显得不实用。下面我们把这段逻辑封装进一个用户定义函数（UDF），用户只需传数据集名字。这依赖我们之前提到的、Hugging Face 托管 Parquet 文件可预测的 url 格式。

我们先写一个函数，输出指定数据集名字的文件列表。

```sql
CREATE OR REPLACE FUNCTION hugging_paths AS dataset -> (
	SELECT arrayMap(x -> (x.1), JSONExtract(json, 'parquet_files', 'Array(Tuple(url String))'))
	FROM url('https://datasets-server.huggingface.co/parquet?dataset=' || dataset, 'JSONAsString')
)

SELECT hugging_paths('blog_authorship_corpus') AS paths FORMAT Vertical

Row 1:
──────
paths: ['https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0000.parquet','https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0001.parquet','https://huggingface.co/datasets/blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/validation/0000.parquet']

1 row in set. Elapsed: 1.540 sec.
```

我们可以用[字符串函数](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions)再往前一步，创建一个 UDF 调用上面的函数，输出一个能捕获该数据集全部文件的 pattern。

```sql
CREATE OR REPLACE FUNCTION hf AS dataset -> (
	WITH hugging_paths(dataset) as urls
	SELECT multiIf(length(urls) = 0, '', length(urls) = 1, urls[1], 'https://huggingface.co/datasets/{' || arrayStringConcat(arrayMap(x -> replaceRegexpOne(replaceOne(x, 'https://huggingface.co/datasets/', ''), '\\.parquet$', ''), urls), ',') || '}.parquet')
)

SELECT hf('blog_authorship_corpus') AS pattern
FORMAT Vertical

Row 1:
──────
pattern: https://huggingface.co/datasets/{blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0000,blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/train/0001,blog_authorship_corpus/resolve/refs%2Fconvert%2Fparquet/blog_authorship_corpus/validation/0000}.parquet

1 row in set. Elapsed: 1.633 sec.
```

有了这个简单的函数，我们只需把它作为 url 函数的参数调用，就能只凭名字查询任意 Hugging Face 数据集。

```sql
SELECT count() AS c,
	artists
FROM url(hf('maharshipandya/spotify-tracks-dataset'))
GROUP BY artists
ORDER BY c DESC
LIMIT 5

┌───c─┬─artists─────────┐
│ 279 │ The Beatles 	│
│ 271 │ George Jones	│
│ 236 │ Stevie Wonder   │
│ 224 │ Linkin Park 	│
│ 222 │ Ella Fitzgerald │
└─────┴─────────────────┘

5 rows in set. Elapsed: 2.917 sec. Processed 2.00 thousand rows, 232.62 KB (686.25 rows/s., 79.74 KB/s.)
```

调用 Hugging Face API 并解析响应确实给查询带来一些额外开销，但对那些以「下载并查询文件」为主的大数据集查询来说，这点开销应当可以忽略。

上面的做法还能用 url 表引擎进一步简化。下面我们为数据集创建一个表抽象。

```sql
CREATE TABLE spotify AS url(hf('maharshipandya/spotify-tracks-dataset'))

SELECT count() AS c, artists
FROM spotify
GROUP BY artists
ORDER BY c DESC
LIMIT 5

┌───c─┬─artists─────────┐
│ 279 │ The Beatles 	│
│ 271 │ George Jones	│
│ 236 │ Stevie Wonder   │
│ 224 │ Linkin Park 	│
│ 222 │ Ella Fitzgerald │
└─────┴─────────────────┘

5 rows in set. Elapsed: 1.367 sec. Processed 114.00 thousand rows, 13.05 MB (83.39 thousand rows/s., 9.55 MB/s.)
```

## 用本地表加速查询

前面所有查询都依赖 url 函数在每次查询时下载 Parquet 文件。对常见查询，可以简单地把文件下载到本地文件系统并用 [file 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/file)来加速，从而避免每次查询的 HTTP 开销，但性能仍会受 Parquet 格式限制。另一种做法是：如果某个数据集查询得比较频繁，用户可以在 clickhouse-local 会话里创建一张本地表并把数据插进去。之后就可以直接查这张表，性能会显著提升。

> **Note**
>
> 这张表与前面那个由 url 表引擎支撑的例子不同。这里我们把数据插入 ClickHouse 自己的内部格式，而前面那个例子仍然由 Parquet 文件支撑。

定义表时必须指定引擎。用户主要有两个选择 —— MergeTree 或 Memory。前者需要[定义排序键](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)，但在大多数查询上性能最优，而且面对大数据集不受内存限制。下面我们把 Spotify 数据集插入一张表，并重跑之前的简单查询。

```sql
–-allow_nullable_key allows us to use track_genre for key
–- this creates the table and inserts the data in a single query
CREATE TABLE spotify_merge
ENGINE = MergeTree
ORDER BY track_genre
SETTINGS allow_nullable_key = 1 AS
SELECT *
FROM url(hf('maharshipandya/spotify-tracks-dataset'))

0 rows in set. Elapsed: 3.038 sec. Processed 114.00 thousand rows, 13.05 MB (37.52 thousand rows/s., 4.30 MB/s.)

SELECT count() AS c, artists
FROM spotify_merge
GROUP BY artists
ORDER BY c DESC
LIMIT 5

┌───c─┬─artists─────────┐
│ 279 │ The Beatles 	│
│ 271 │ George Jones	│
│ 236 │ Stevie Wonder   │
│ 224 │ Linkin Park 	│
│ 222 │ Ella Fitzgerald │
└─────┴─────────────────┘

5 rows in set. Elapsed: 0.016 sec.
```

除了比 url 函数快了近 100 倍，还要注意建表时 schema 是从 Parquet 文件自动推断的。用这种用法，用户可以利用 ClickHouse MergeTree 的全部能力 —— 它支撑着 PB 级的实时分析应用。

> **Note**
>
> 上面我们用了 `track_genre` 作为排序键。想要在大数据集上获得最优性能、或需要针对特定访问模式优化的用户，应当仔细考虑这个键。更多信息见[这里](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#using-multiple-primary-indexes)。

具体选哪种用法，取决于用户预计查询某个 Hugging Face 数据集的频率。对不频繁的临时查询，我们推荐 url 函数加 UDF。如果你预计会频繁查询，创建表并插入数据能带来更快的查询，并在探索数据时缩短迭代周期。

> 💡 **译注**：为什么这里加速接近 100 倍，而不只是省掉一次 HTTP？因为 `url` + Parquet 每次查询都要重新建立 HTTP 连接、按 row group 拉取远端数据、再在内存里解码 Parquet；而 `MergeTree` 把数据按 `track_genre` 排序落到 ClickHouse 自己的列式格式上，`GROUP BY track_genre` 这类查询可以直接利用主键的稀疏索引跳过无关 granule，只读需要的列。省下来的是「每次查询重复付出的解压与网络成本」，而不是单次传输的带宽。

## 结论

这篇博客里，我们探索了如何用 clickhouse-local 通过 url 函数直接查询 Hugging Face 数据集。我们对一个 Spotify 数据集做了一些简单查询，并展示了如何完全不写代码、只用 SQL 完成基本的统计分析。对更大的数据集，用户依然可以利用这些统计检验，同时享受笔记本或工作站上 ClickHouse 的性能。最后，我们提供了一个简单的 UDF，读者可以用它只凭名字查询任意 Hugging Face 数据集，并展示了如何把数据集插入本地表以获得最优性能。

## 总结

- **链路很直接**：Hugging Face 的 Datasets Server 是一个 JSON API，返回 Parquet 文件清单；ClickHouse 用 `url()` 读这个 JSON、再用 `url()` 或 `URL` 表引擎读 Parquet，全程不需要中间落盘。
- **两个必须记得的设置**：`max_http_get_redirects = 1` 用于跟随到 CDN 的跳转，`enable_url_encoding = 0`（23.7+）用于保留路径里的 `%2F` 转义。缺任何一个都会读到空结果或 404。
- **描述性统计一行搞定**：`bar()` 配 `max(...) OVER ()` 画直方图，范围未知时用 `histogram(N)`，按分组比较分布用 `sparkbar(N)` —— 都比导出到 pandas 再画图快得多。
- **推断性统计也在 SQL 里**：`studentTTest` 返回 `(t, p)` 元组，p 值决定能否拒绝零假设；方差不等时换 `welchTTest`；类别变量之间的关联用 `cramersV`，高基数场景记得对照 `cramersVBiasCorrected`。
- **性能分水岭在「是否落地」**：`url()` 每次查询都要重新走 HTTP、解 Parquet，0.8 秒级；`INSERT` 进本地 `MergeTree` 后同查询降到 0.016 秒，schema 还会从 Parquet 自动推断。一次性探索用前者，反复迭代用后者。
- **UDF 把入口收成一个名字**：`hugging_paths()` 拿文件清单，`hf()` 拼出 `{a,b,c}.parquet` 通配模式，于是 `url(hf('owner/dataset'))` 就能查任意数据集 —— 代价是每次查询多一次 API 调用，对大文件下载耗时的查询可以忽略。
