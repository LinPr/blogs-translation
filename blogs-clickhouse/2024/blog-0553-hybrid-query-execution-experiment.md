# 一次混合查询执行实验

> 原文标题：A Hybrid Query Execution Experiment
> 原文链接：https://clickhouse.com/blog/hybrid-query-execution-experiment
> 发布日期：2024-01-31
> 原文作者：Mark Needham

---

## 核心要点

- 「混合查询执行」在这里指的是：用 `remoteSecure` 表函数让 ClickHouse Local 在本地查询 ClickHouse Cloud，并在**一次查询里**把远端 ClickPy 数据与本地 GitHub JSON 文件 join 起来。
- 前置条件是远端一个带 `GRANT CREATE TEMPORARY TABLE, REMOTE ON *.*` 权限的用户；`remoteSecure` 会为查询在远端建临时表再读取，所以这两个权限缺一不可。
- 远端 JOIN 会留在远端做：`EXPLAIN PLAN` 只有一行 `ReadFromRemote (Read from remote replica)`，出现 `Join` 算子才说明 JOIN 被拉回本地。
- 性能差别来自**有多少数据被流到本地**：不限制行数时约 3.7–4.0 秒；把远端结果先 `LIMIT 1000` 再与本地 join，降到约 1.7 秒。
- 但 `LIMIT 1000` 有正确性风险：如果这 1000 行里有超过 990 行在 GitHub 数据里找不到匹配，最终结果会不足 10 行——这是一个「快但不严格」的近似做法。
- 作者明确说明**这不是 ClickHouse 当前优化的场景**，只是一次玩票实验；结论是它可用于探索性分析，不适合作为生产的数据搬运方案。

## 导读

这篇是一次动手实验的记录：作者手上有两块数据——ClickHouse Cloud 上 ClickPy 的 PyPi 下载统计，和本地磁盘上从 GitHub API 抓来的仓库指标——他想知道能不能不搬数据、直接在一个查询里 join。答案是可以，靠的是 `remoteSecure` 表函数加上 ClickHouse Local 的本地文件表函数。文章按步骤给出了完整 SQL、每一步的耗时，以及一个关键的工程取舍：把远端结果先裁剪到 1000 行能快一倍，但会让最终行数不再有保证。读完之后你会知道这套玩法什么时候好用、代价在哪，以及怎样用 `EXPLAIN PLAN` 确认 JOIN 到底在哪一侧执行。

---

在我了解 ClickHouse 的大部分时间里，我的理解是：它是一个传统的客户端-服务器架构的分析数据库，为高并发、低延迟的查询而设计。

直到最近几个月，我才知道有两个工具改变了我的理解：ClickHouse Local，让我们可以通过 CLI 运行一个进程内的 ClickHouse 前端；以及 chDB，一个由 ClickHouse 驱动的嵌入式 SQL OLAP 引擎。

在我为 [ClickHouse YouTube 频道](https://www.youtube.com/watch?v=Rhe-kUyrFUE&list=PL0Z2YDlm0b3gcY5R_MUo4fT5bPqUQ66ep)制作的多数视频里，我发现自己会混用这两个工具。

最明显的一个例外，是在 [ClickPy](https://github.com/ClickHouse/clickpy) 帮助下[讲解物化视图](https://www.youtube.com/watch?v=QUigKP7iy7Y&list=PL0Z2YDlm0b3gcY5R_MUo4fT5bPqUQ66ep&index=5)的那期视频。ClickPy 是托管在 ClickHouse Cloud 上的一个 ClickHouse 服务，存放 Python 的 PyPi 包管理器上各包的下载数据。这个数据集让我们能看到随时间变化下载量最高的包，并按国家、安装器、版本以及其他若干维度分组。

数据库里还存有每个包的元数据，其中包括项目主页——通常是某个 GitHub 仓库。这让我想到：把这些库的 GitHub 指标（比如 star 数、fork 数）和下载量放在一起比较，应该会很有意思。

我问了同事 [Dale](https://github.com/gingerwizard) 能不能把 GitHub 数据加到 ClickPy 服务器上，他建议我先看看 ClickHouse 的 [remote 与 remoteSecure 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/remote)。这些函数让你可以从另一个 ClickHouse 客户端即时查询远端的 ClickHouse 服务器。我们还可以把远端查询的结果与本地 ClickHouse 里的数据 join，配合 ClickHouse Local 使用，就实现了一种混合查询执行。

需要说明的是，**这并不是 ClickHouse 当前针对优化的用例**，但我觉得这个实验挺好玩，那就开始吧！

## 用 ClickHouse Local 查询 GitHub 指标

我写了一个小 Python 脚本，从 [GitHub API](https://docs.github.com/en/rest?apiVersion=2022-11-28) 下载尽可能多项目的数据，把每个项目存成机器上一个独立的 JSON 文件。比如下面是 Langchain 项目数据的一个子集：

```json
{
    "id": 552661142,
    "node_id": "R_kgDOIPDwlg",
    "name": "langchain",
    "full_name": "langchain-ai/langchain",
...
    "topics": [],
    "visibility": "public",
    "forks": 10190,
    "open_issues": 2109,
    "watchers": 69585,
    "default_branch": "master",
...
    "subscribers_count": 606
}
```

我们准备用 ClickHouse Local 来探索这些文件，先在机器上把它启动起来：

```bash
./clickhouse local -m
```

接着可以跑下面这个查询，按 GitHub star 数找出最受欢迎的 PyPi 包：

```sql
FROM file('data/*.json', JSONEachRow)
SELECT full_name, stargazers_count AS stars, forks
ORDER BY stargazers_count DESC
LIMIT 10;

┌─full_name────────────────┬──stars─┬─forks─┐
│ huggingface/transformers │ 116073 │ 23147 │
│ langchain-ai/langchain   │  69585 │ 10190 │
│ tiangolo/fastapi         │  65210 │  5519 │
│ yt-dlp/yt-dlp            │  60914 │  4994 │
│ keras-team/keras         │  59836 │ 19477 │
│ ansible/ansible          │  59352 │ 23867 │
│ openai/whisper           │  51217 │  5828 │
│ localstack/localstack    │  50301 │  3822 │
│ Textualize/rich          │  45582 │  1686 │
│ psf/black                │  35545 │  2339 │
└──────────────────────────┴────────┴───────┘


10 rows in set. Elapsed: 0.140 sec. Processed 2.08 thousand rows, 14.97 MB (14.91 thousand rows/s., 107.28 MB/s.)

Peak memory usage: 48.50 KiB.
```

Generative AI 应用里用到的库有相当一部分在 GitHub 上很受追捧，这大概并不令人意外。

## 在 ClickHouse Cloud 上查询热门 PyPi 项目

现在我们需要弄清楚，ClickPy 数据库里哪些项目的主页是 GitHub 仓库。先用只读的 _play_ 用户连上 ClickPy 数据库：

```bash
./clickhouse client -m \
  -h clickpy-clickhouse.clickhouse.com \
  --user play --secure
```

然后写一个查询，找出主页是 GitHub 仓库的最热门 PyPi 项目。做法是把 _pypi_downloads_ 和 _projects_ 两张表 join 起来。我们直接在服务器上执行：

```sql
SELECT name,
       replaceOne(home_page, 'https://github.com/', '') AS repository,
       sum(count) AS count

FROM pypi.pypi_downloads AS downloads
INNER JOIN (
  SELECT name, argMax(home_page, version) AS home_page
  FROM pypi.projects
  GROUP BY name
) AS projects ON projects.name = downloads.project
WHERE projects.home_page LIKE '%github%'
GROUP BY ALL
ORDER BY count DESC
LIMIT 10;

┌─name───────────────┬─repository─────────────────┬───────count─┐
│ boto3              │ boto/boto3                 │ 16031894410 │
│ botocore           │ boto/botocore              │ 11033306159 │
│ certifi            │ certifi/python-certifi     │  8606959885 │
│ s3transfer         │ boto/s3transfer            │  8575775398 │
│ python-dateutil    │ dateutil/dateutil          │  8144178765
│ charset-normalizer │ Ousret/charset_normalizer  │  5891178066 │
│ jmespath           │ jmespath/jmespath.py       │  5405618311 │
│ pyasn1             │ pyasn1/pyasn1              │  5378303214 │
│ google-api-core    │ googleapis/python-api-core │  5022394699 │
│ importlib-metadata │ python/importlib_metadata  │  4353215364 │
└────────────────────┴────────────────────────────┴─────────────┘

10 rows in set. Elapsed: 0.260 sec. Processed 12.28 million rows, 935.69 MB (47.16 million rows/s., 3.59 GB/s.)

Peak memory usage: 1.02 GiB.
```

我们来看一张图，它展示了各部分数据所在的位置。

![混合查询执行示意图](https://clickhouse.com/uploads/Hybrid_Query_Execution_Diagram_efa7abf8f5.png)

## 为远端查询配置权限

接下来我想把「找 PyPi 项目」的查询和「取 GitHub 指标」的查询合起来。主要挑战在于：PyPi 数据在 ClickHouse Cloud 上，而 GitHub 指标在我本机。

我不想用自己的 GitHub 数据去污染 ClickHouse Cloud 实例，所以改用 [remoteSecure](https://clickhouse.com/docs/en/sql-reference/table-functions/remote) 表函数，从本机查询 ClickHouse Cloud。要用这个函数来 join `projects` 和 `pypi_downloads`，我们需要创建一个具备以下权限的用户：

```sql
GRANT CREATE TEMPORARY TABLE, REMOTE ON *.* TO <user>
```

在 ClickPy 服务器上创建好名为 _mark_ 且带这个权限的用户后，我们回到 ClickHouse Local 会话，把密码定义成一个参数：

```sql
set param_password = 'my-password';
```

## 从 ClickHouse Local 查询 ClickHouse Cloud

现在我们把上面那个「找最热门 PyPi 项目」的查询改写一版，改用 [remoteSecure](https://clickhouse.com/docs/en/sql-reference/table-functions/remote/#parameters) 函数：

```sql
SELECT name,

       replaceOne(home_page, 'https://github.com/', '') AS repository,
       sum(count) AS count
FROM remoteSecure(
  'clickpy-clickhouse.clickhouse.com',
  'pypi.pypi_downloads',
  'mark', {password:String}
) AS pypi_downloads
INNER JOIN
(
    SELECT name, argMax(home_page, version) AS home_page
    FROM remoteSecure(
      'clickpy-clickhouse.clickhouse.com',
      'pypi.projects',
      'mark', {password:String}
    )
    GROUP BY name
) AS projects ON projects.name = pypi_downloads.project

WHERE projects.home_page LIKE '%github%'

GROUP BY ALL
ORDER BY count DESC
LIMIT 10;

┌─name───────────────┬─repository─────────────────┬───────count─┐
│ boto3              │ boto/boto3                 │ 16031894410 │
│ botocore           │ boto/botocore              │ 11033306159 │
│ certifi            │ certifi/python-certifi     │  8606959885 │
│ s3transfer         │ boto/s3transfer            │  8575775398 │
│ python-dateutil    │ dateutil/dateutil          │  8144178765 │
│ charset-normalizer │ Ousret/charset_normalizer  │  5891178066 │
│ jmespath           │ jmespath/jmespath.py       │  5405618311 │
│ pyasn1             │ pyasn1/pyasn1              │  5378303214 │
│ google-api-core    │ googleapis/python-api-core │  5022394699 │
│ importlib-metadata │ python/importlib_metadata  │  4353215364 │
└────────────────────┴────────────────────────────┴─────────────┘

10 rows in set. Elapsed: 1.703 sec.
```

不出所料，我们得到了和之前一样的结果。这个查询跑得久一点，因为尽管 JOIN 是在 ClickPy 服务器上完成的，但每次查询我们都要新建一条到 ClickPy 服务器的连接。可以用 `EXPLAIN PLAN` 给查询加前缀，确认 join 确实在远端完成，它会返回：

```sql
┌─explain───────────────────────────────────┐
│ ReadFromRemote (Read from remote replica) │
└───────────────────────────────────────────┘
```

如果 JOIN 是在本地做的，我们会在查询计划里看到一个 Join 算子。

{{< figure src="/images/posts/clickhouse/blog-0553-hybrid-query-execution-experiment/01-flow.svg" caption="混合执行的边界：远端 join 留在 ClickHouse Cloud 完成，结果集流回本地后再与 file() 读出的 GitHub JSON 做第二次 join，所以耗时由网络传输量决定。" >}}

## 把 ClickHouse Cloud 的数据与 ClickHouse Local 的数据 join 起来

接下来，把这份数据与本地 GitHub 数据集 join：

```sql
SELECT
    projects.name,
    replaceOne(home_page, 'https://github.com/', '') AS repository,
    sum(count) AS count,
    gh.stargazers_count AS stars
FROM remoteSecure(
  'clickpy-clickhouse.clickhouse.com',
  'pypi.pypi_downloads',
  'mark', {password:String}
) AS pypi_downloads
INNER JOIN
(
    SELECT name, argMax(home_page, version) AS home_page
    FROM remoteSecure(
      'clickpy-clickhouse.clickhouse.com',
      'pypi.projects',
      'mark', {password:String}
    )
    GROUP BY name
) AS projects ON projects.name = pypi_downloads.project
INNER JOIN
(
    SELECT *
    FROM file('data/*.json', JSONEachRow)
) AS gh ON gh.svn_url = projects.home_page

GROUP BY ALL
ORDER BY stars DESC
LIMIT 10;
```

得到的输出如下：

```sql
┌─projects.name────────────┬─repository───────────────┬─────count─┬──stars─┐
│ in-transformers          │ huggingface/transformers │       881 │ 116073 │
│ richads-transformers     │ huggingface/transformers │      1323 │ 116073 │
│ transformers-machinify   │ huggingface/transformers │       999 │ 116073 │
│ transformers-phobert     │ huggingface/transformers │      4550 │ 116073 │
│ transformers             │ huggingface/transformers │ 302008339 │ 116073 │
│ langchain                │ langchain-ai/langchain   │  35657607 │  69585 │
│ langchain-by-johnsnowlabs│ langchain-ai/langchain   │       565 │  69585 │
│ langchain-core           │ langchain-ai/langchain   │   2440921 │  69585 │
│ gigachain-core           │ langchain-ai/langchain   │      4181 │  69585 │
│ langchain-community      │ langchain-ai/langchain   │   1438159 │  69585 │
│ gigachain-community      │ langchain-ai/langchain   │      1914 │  69585 │
│ yt-dlp-custom            │ yt-dlp/yt-dlp            │       948 │  60914 │
│ yt-dlp                   │ yt-dlp/yt-dlp            │  86175495 │  60914 │
│ keras                    │ keras-team/keras         │ 374424308 │  59836 │
│ keras-nightly            │ keras-team/keras         │  20349029 │  59836 │
│ symai-whisper            │ openai/whisper           │       790 │  51217 │
│ test10101010101          │ openai/whisper           │        46 │  51217 │
│ whisper-openai           │ openai/whisper           │     11486 │  51217 │
│ openai-whisper           │ openai/whisper           │   2029106 │  51217 │
│ localstack               │ localstack/localstack    │   3998353 │  50301 │
└──────────────────────────┴──────────────────────────┴───────────┴────────┘
20 rows in set. Elapsed: 3.704 sec. Processed 12.28 million rows, 950.66 MB (3.31 million rows/s., 256.66 MB/s.)

Peak memory usage: 339.80 MiB.
```

_[huggingface/transformers](https://github.com/huggingface/transformers)_、_[langchain-ai/langchain](https://github.com/langchain-ai/langchain)_ 和 _[openai/whisper](https://github.com/openai/whisper)_ 都重复出现了几次。这是因为有多个不同的 PyPi 项目把同一个 GitHub 仓库当作主页。其中有些看起来确实是不同的项目，另一些则像是主项目被弃用的 fork。

这个查询要跑将近 4 秒，因为 _projects_ 与 _pypi_downloads_ join 的结果在被流式传到本机 ClickHouse Local，然后才与 GitHub 数据做 join。下图展示了这一过程：

![混合查询执行示意图（2）](https://clickhouse.com/uploads/Hybrid_Query_Execution_Diagram_2_911cd6dc49.png)

除了 keras 和 transformers，下载量最高的那些包大多没有出现在我们的列表里。我们可以把 `ORDER BY` 从按 star 排序改成按下载量排序，看看这些包有多少 star。需要把下面这行：

```sql
ORDER BY stars DESC
```

改成：

```sql
ORDER BY count DESC
```

改完再跑一次，会看到如下输出：

```sql
┌─projects.name──────┬─repository─────────────────┬───────count─┬─stars─┐
│ boto3              │ boto/boto3                 │ 16031894410 │  8440 │
│ botocore           │ boto/botocore              │ 11033306159 │  1352 │
│ certifi            │ certifi/python-certifi     │  8606959885 │   707 │
│ s3transfer         │ boto/s3transfer            │  8575775398 │   189 │
│ python-dateutil    │ dateutil/dateutil          │  8144178765 │  2164 │
│ charset-normalizer │ Ousret/charset_normalizer  │  5891178066 │   448 │
│ jmespath           │ jmespath/jmespath.py       │  5405618311 │  1975 │
│ pyasn1             │ pyasn1/pyasn1              │  5378303214 │    18 │
│ google-api-core    │ googleapis/python-api-core │  5022394699 │    98 │
│ importlib-metadata │ python/importlib_metadata  │  4353215364 │   101 │
└────────────────────┴────────────────────────────┴─────────────┴───────┘

10 rows in set. Elapsed: 3.957 sec. Processed 11.96 million rows, 941.07 MB (3.02 million rows/s., 237.81 MB/s.)

Peak memory usage: 336.19 MiB.
```

这些项目在 GitHub 上并没有得到多少爱！查询还是要 4 秒，但这一版可以加速，因为我们排序用的字段在远端表上。这意味着我们可以限制远端 join 返回的记录数，如下图所示：

![混合查询执行示意图（1）](https://clickhouse.com/uploads/Hybrid_Query_Execution_Diagram_1_787e121532.png)

我们把记录数限制到 1,000，如下所示：

```sql
WITH pypiProjects AS (
  SELECT home_page, projects.name, sum(count) AS count
  FROM remoteSecure(
    'clickpy-clickhouse.clickhouse.com',
    'pypi.pypi_downloads',
    'mark', {password:String}
  ) AS pypi_downloads
  INNER JOIN
  (
    SELECT name, argMax(home_page, version) AS home_page
    FROM remoteSecure(
      'clickpy-clickhouse.clickhouse.com',
      'pypi.projects',
      'mark', {password:String}
    )
    GROUP BY name
  ) AS projects ON projects.name = pypi_downloads.project
  GROUP BY ALL
  ORDER BY count DESC
  LIMIT 1000
)
SELECT
    name,
    replaceOne(home_page, 'https://github.com/', '') AS repository,
    count,
    gh.stargazers_count AS stars
FROM pypiProjects
INNER JOIN
(
    SELECT *
    FROM file('data/*.json', JSONEachRow)
) AS gh ON gh.svn_url = pypiProjects.home_page
GROUP BY ALL
ORDER BY count DESC
LIMIT 10;

┌─name───────────────┬─repository─────────────────┬───────count─┬─stars─┐
│ boto3              │ boto/boto3                 │ 16031894410 │  8440 │
│ botocore           │ boto/botocore              │ 11033306159 │  1352 │
│ certifi            │ certifi/python-certifi     │  8606959885 │   707 │
│ s3transfer         │ boto/s3transfer            │  8575775398 │   189 │
│ python-dateutil    │ dateutil/dateutil          │  8144178765 │  2164 │
│ charset-normalizer │ Ousret/charset_normalizer  │  5891178066 │   448 │
│ jmespath           │ jmespath/jmespath.py       │  5405618311 │  1975 │
│ pyasn1             │ pyasn1/pyasn1              │  5378303214 │    18 │
│ google-api-core    │ googleapis/python-api-core │  5022394699 │    98 │
│ importlib-metadata │ python/importlib_metadata  │  4353215364 │   101 │
└────────────────────┴────────────────────────────┴─────────────┴───────┘

10 rows in set. Elapsed: 1.758 sec. Processed 2.08 thousand rows, 14.97 MB (1.18 thousand rows/s., 8.51 MB/s.)

Peak memory usage: 448.22 MiB.
```

这次只要不到 2 秒，因为我们不再把那么多记录流到 ClickHouse Local 之后再与 GitHub 数据 join。不过这不是一个完美的方案：如果那 1,000 条记录里有超过 990 条在 GitHub 数据集里找不到匹配，最终结果就可能不足 10 条。

> 💡 **译注**：为什么 `LIMIT 1000` 能带来一倍加速？因为 `remoteSecure` 的读取是把远端结果通过网络流回本地的，而本地再与 `file('data/*.json')` 做 join 时，连接阶段的输入规模决定了网络与解析开销。先 `LIMIT` 就把 join 的左侧从 1200 万行的聚合结果压到 1000 行。代价是把「取 Top N」这个语义从事后保证变成了事前猜测——一旦匹配率低，结果集会缩水，所以只适合探索，不适合需要确定性的报表。

## 小结

目前就到这里。我很好奇大家怎么看？你们能想到这个功能的真实用例吗？如果能，请在评论区或 [ClickHouse Slack](https://clickhouse.com/slack) 告诉我们。

---

## 总结

- **混合执行靠的是表函数而非新引擎**：`remoteSecure` 负责把远端表当成一张可查询的「本地表」，`file()` 负责把本地文件当表，两者可以在同一条 SQL 里 join，SQL 引擎本身没有任何改动。
- **权限是第一条门槛**：远端用户必须有 `CREATE TEMPORARY TABLE` 和 `REMOTE` 权限，否则 `remoteSecure` 无法为查询建立临时表。
- **JOIN 在哪执行要验证而不是假设**：用 `EXPLAIN PLAN` 看有没有 `ReadFromRemote`，有 `Join` 算子说明数据已经被拉回本地。
- **性能取决于网络传输量**：3.7s → 1.7s 的差别来自「先聚合裁剪再传」而不是「先传再 join」，这是一个通用原则，不只是 ClickHouse 的特性。
- **近似切分有正确性代价**：`LIMIT 1000` 后再 join 可能让最终结果不足预期行数，需要精确结果时应改为在远端完成 join 或用 `GLOBAL JOIN` 之外的显式两阶段方案。
- **适用边界**：作者本人强调这不是 ClickHouse 优化的场景，属于「数据不动、查询过去」的探索性分析玩法。

一句话概括：这个实验的价值不在于性能，而在于演示了「把远端表函数和本地文件表函数放进同一条 SQL」这种思维方式，以及它那条清晰的性能与正确性权衡线。
