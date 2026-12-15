# 通往零拷贝之路：chDB 如何成为 Pandas DataFrame 上最快的 SQL 引擎

> 原文标题：The Journey to Zero-Copy: How chDB Became the Fastest SQL Engine on Pandas DataFrame
> 原文链接：https://clickhouse.com/blog/chdb-journey-to-zero-copy
> 发布日期：2026-01-07

---

## 核心要点

- chDB v1 每条查询都走四次序列化/反序列化，导致**几乎任何查询都要 100ms 以上**，与「世界最快的 OLAP 引擎」的身份完全不符。
- v2 用 `Python(df)` 表函数实现了输入侧的零拷贝，引入自动变量发现、避开 GIL、用 C++ 重写 Python 字符串编解码，**整体比 v1.0 快 87 倍**。
- 单点最大收益来自字符串编码：Q23（`WHERE URL LIKE '%google%'`）从 **8.6 秒降到 0.56 秒**，15 倍，只因为不再为每个字符串去抢 GIL。
- v4.0 补完了输出侧：ClickHouse 列类型直映射到 NumPy dtype，内存缓冲尽量共享，**100 万行导出 2.64 秒，比 DuckDB 的 3.47 秒快约 24%**。
- 内置 `COUNT(*)` 聚合 chDB 用 **0.0035 秒**，Pandas 用 0.8643 秒，相差 247 倍；复杂 `GROUP BY` 场景只领先 2.8 倍——差距大小完全取决于 Pandas 能不能向量化。
- 数据量大到放不进内存时用 `conn.send_query(...)` 流式取块，逐块处理，不必担心 OOM。

## 导读

这是一篇工程复盘：同一个 ClickHouse 引擎，为什么打包成 Python 库之后反而慢了？答案与算法无关，全在数据转换的往返上。文章从 v1 的「四次序列化」讲起，到 v2 用 `Python(df)` 打通输入侧，再到 v4.0 把输出侧的 Parquet 中转也拆掉，中间穿插了 GIL 规避、Python 字符串编码重写、JSON 列自动映射这些具体手法。最后给出对 Pandas 与 DuckDB 的实测数字，以及 14 项日常操作的横评。读完你能判断什么情况下值得把 Pandas 换成 `Python(df)` 里的 SQL，以及差距到底能有多大。

---

## 问题：优秀引擎被序列化困住了

如果你用 Python 处理过数据，那这套流程你肯定熟：Pandas 无处不在。它是数据科学的通用语，是串起数据加载、清洗、分析与可视化的格式。但当数据集超过几百万行，Pandas 就开始吃力了。单线程执行、吃内存的操作、复杂聚合时笨拙的语法，都成了真实的痛点。

与此同时，ClickHouse 就在那儿——这颗星球上最快的开源 OLAP 引擎——等着帮忙。但传统上，用 ClickHouse 意味着搭服务器、把数据装进表里、管理一整套数据库基础设施。当你只是想对一个 DataFrame 跑个快速聚合时，这显然不是你想要的。

这就是我们做 **chDB** 的原因：把 ClickHouse 打包成一个简单的 Python 库。`pip install chdb` 就完事了。

但问题在于——我们的第一个版本有个见不得人的秘密。

![The Journey to Zero-Copy_ How chDB Became the Fastest SQL Engine on Pandas DataFrame #1240.jpg](https://clickhouse.com/uploads/The_Journey_to_Zero_Copy_How_ch_DB_Became_the_Fastest_SQL_Engine_on_Pandas_Data_Frame_1240_5b17faaafe.jpg)

每条查询都要经过四次序列化/反序列化步骤。结果呢？**几乎每条查询都要 100ms 以上**，与复杂度无关。我们手里握着世界上最快的引擎，它却被数据转换的开销掐住了喉咙。


## 愿景：用户真正需要的东西

从用户的视角看，他们要的很简单：

> 「我有一个 DataFrame。我想在上面跑 SQL。把 DataFrame 还给我。要快。」

不要临时文件。不要格式转换。不要内存爆炸。只要无缝的、原生的集成。

更具体地说：

- **DataFrame 进，DataFrame 出** —— 用 SQL 查任意 Pandas DataFrame，结果还是一个 DataFrame
- **零配置** —— 不用注册、不用定义 schema，在 SQL 里直接写变量名就行
- **ClickHouse 的性能** —— 多线程执行、向量化处理，所有这些好东西
- **内存高效** —— 通过流式处理应对比内存更大的数据集

这就是我们做 **chDB v2** 时定下的目标。

## 我们做出来的东西：真正的原生集成

经过数月工作，今天用 chDB 是这样的：

```python
import pandas as pd
import chdb

# Your data, wherever it comes from
the_df = pd.DataFrame({
    'user_id': range(1_000_000),
    'category': ['A', 'B', 'C'] * 333334,
    'value': [i * 0.1 for i in range(1_000_000)]
})

# SQL on DataFrame — just reference the variable name!
result = chdb.query("""
    SELECT category,
           COUNT(*) as cnt,
           AVG(value) as avg_val
    FROM Python(the_df)
    GROUP BY category
    ORDER BY cnt DESC
""", "DataFrame")

print(result)
```

就这样。不用注册，不用临时文件。DataFrame 变量会被自动发现并作为一张表可用。结果以 DataFrame 返回，可以直接接下一步 Pandas 操作或可视化。

![The Journey to Zero-Copy_ How chDB Became the Fastest SQL Engine on Pandas DataFrame #1240-1.jpg](https://clickhouse.com/uploads/The_Journey_to_Zero_Copy_How_ch_DB_Became_the_Fastest_SQL_Engine_on_Pandas_Data_Frame_1240_1_ac2e1247c8.jpg)

这是一次巨大的跃升——比 v1.0 **快 87 倍**！但我们还没做完。

## 底层发生了什么：技术历程

### 挑战 1：自动发现 DataFrame

当你在 SQL 里写 `Python(df)` 时，chDB 需要在你所处的 Python 环境中找到这个变量。我们实现了一套自动发现机制，它会：

1. **搜索**局部作用域与全局作用域里的该变量名
2. **校验**它确实是一个 Pandas DataFrame
3. **解析**列名与数据类型
4. **包装**成一个 ClickHouse 表函数

无需显式注册——给 DataFrame 起个名字就能用。

![The Journey to Zero-Copy_ How chDB Became the Fastest SQL Engine on Pandas DataFrame #1240-2.jpg](https://clickhouse.com/uploads/The_Journey_to_Zero_Copy_How_ch_DB_Became_the_Fastest_SQL_Engine_on_Pandas_Data_Frame_1240_2_0b69f97121.jpg)

### 挑战 2：GIL 问题

有意思的地方从这里开始。ClickHouse 是一个高度并行的引擎——它想用满你所有的 CPU 核心。而 Python 的全局解释器锁（GIL）说的是「一次一个线程，谢谢」。

如果我们每次访问数据都调 Python 的 C API，多线程引擎就会退化成单线程执行。解法是什么？**把 CPython API 调用降到最少**，把所有 Python 交互批量搬到并行流水线启动之前。

![The Journey to Zero-Copy_ How chDB Became the Fastest SQL Engine on Pandas DataFrame #1240-3.jpg](https://clickhouse.com/uploads/The_Journey_to_Zero_Copy_How_ch_DB_Became_the_Fastest_SQL_Engine_on_Pandas_Data_Frame_1240_3_3647a7a3dc.jpg)

### 挑战 3：Python 字符串编码噩梦

Python 的 `str` 类型……很复杂。它可能是 UTF-8、UTF-16、UTF-32，或者完全别的什么。用 Python 的 API 转成 UTF-8（也就是 ClickHouse 期望的格式）？那意味着每个字符串都要获取一次 GIL。

所以我们做了件有点疯的事：**我们用 C++ 重写了 Python 的字符串编码逻辑**。这让我们能够并行地做字符串转换，完全不碰 GIL。

结果呢？我们的测试查询 Q23（`SELECT * FROM hits WHERE URL LIKE '%google%' ORDER BY EventTime LIMIT 10`）从 **8.6 秒降到 0.56 秒**——单单这一项优化就带来 15 倍提升。

```
┌─────────────────────────────────────────────────────────────────┐
│              String Encoding Performance Impact                 │
│                                                                 │
│   Q23 Query Time (seconds)                                      │
│                                                                 │
│   Python API Encoding:  ████████████████████████████████ 8.6s   │
│   C++ Native Encoding:  ██ 0.56s                                │
│                                                                 │
│   15x faster! 🚀                                                │
└─────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：为什么「用 C++ 重写编码」能快 15 倍，而不仅仅是省掉加锁的开销？因为 CPython 的 `str` 内部并非总是 UTF-8：ASCII 串用 1 字节/字符的紧凑表示，含非 ASCII 的串可能是 2 或 4 字节/字符，只有调用 `PyUnicode_AsUTF8AndSize` 时才会触发一次「必要时转换 + 缓存」。这个函数必须持有 GIL，而且缓存本身还会修改对象状态。chDB 既然已经能直接看到 CPython 的 `PyASCIIObject` 布局，就可以自己判断当前编码、自己决定是直接 memcpy 还是就地转换，整个过程完全在线程本地内存里完成——并行度从 1 变成 N，这才是量级差异的来源。

## 半结构化数据：不止简单列

真实世界的 DataFrame 里常有杂乱无章的 `object` 列，装着嵌套字典。chDB 能自动处理：

```python
import pandas as pd
import chdb

# DataFrame with nested JSON-like data
data = pd.DataFrame({
    'event': [
        {'type': 'click', 'metadata': {'x': 100, 'y': 200}},
        {'type': 'scroll', 'metadata': {'x': 150, 'y': 300}},
        {'type': 'click', 'metadata': {'x': 200, 'y': 400}}
    ]
})

# Query nested fields directly with ClickHouse JSON syntax
result = chdb.query("""
    SELECT
        event.type,
        event.metadata.x as x_coord,
        event.metadata.y as y_coord
    FROM Python(data)
    WHERE event.type = 'click'
""", "DataFrame")
```


![The Journey to Zero-Copy_ How chDB Became the Fastest SQL Engine on Pandas DataFrame #1240-4.jpg](https://clickhouse.com/uploads/The_Journey_to_Zero_Copy_How_ch_DB_Became_the_Fastest_SQL_Engine_on_Pandas_Data_Frame_1240_4_b9f40ca068.jpg)

chDB 会对 `object` 列做采样，检测出字典结构，并自动把它们映射到 ClickHouse 原生的 JSON 类型——于是 ClickHouse 那些强大的 JSON 函数你全都能用。

## 性能：数字说话

我们用内存版 DataFrame 的 ClickBench 数据集（100 万行，Parquet 格式约 117MB）对 chDB 与 Pandas 原生操作做了基准对比。

### 简单聚合：COUNT(*)

**chDB SQL 语句**：

```sql
SELECT COUNT(*) FROM Python(df);
```

**对应的 Pandas 操作**：

```python
df.count()
```

通过 ClickHouse 的多线程执行引擎把多核 CPU 用满，chDB 执行 `COUNT(*)` 聚合的速度远超 Pandas，性能提升接近 247 倍。

| 引擎     | 耗时        | 加速比   |
| -------- | ----------- | -------- |
| Pandas   | 0.8643s     | 1x       |
| **chDB** | **0.0035s** | **247x** |

### 复杂查询：GROUP BY + 多个聚合

**chDB SQL 语句**：

```sql
SELECT
    RegionID,
    SUM(AdvEngineID),
    COUNT(*) AS c,
    AVG(ResolutionWidth),
    COUNT(DISTINCT UserID)
FROM Python(df)
GROUP BY RegionID
ORDER BY c DESC
LIMIT 10
```

**对应的 Pandas 操作**：

```python
df.groupby("RegionID")
  .agg(
      AdvEngineID=("AdvEngineID", "sum"),
      ResolutionWidth=("ResolutionWidth", "mean"),
      UserID=("UserID", "nunique"),
      c=("RegionID", "size")
  )
  .sort_values("c", ascending=False)
  .head(10)
```

得益于 ClickHouse 查询执行引擎对 Group By 的精细优化，在「分组 + 排序 + 多聚合」这类复杂场景下，chDB 依然胜过 Pandas 原生操作。

| 引擎     | 耗时        | 加速比   |
| -------- | ----------- | -------- |
| Pandas   | 0.0623s     | 1x       |
| **chDB** | **0.0219s** | **2.8x** |

## 流式处理：突破内存上限

如果你的查询结果大到放不进内存怎么办？chDB 支持流式返回结果：

```python
import chdb

# Initialize chDB connection
conn = chdb.connect()

# Construct query (generate 500,000 rows of data)
query = "SELECT number FROM numbers(500000)"

# Stream query: retrieve results by block and process
with conn.send_query(query, "DataFrame") as stream_result:
    for chunk_df in stream_result:
        # Custom business logic
        print(chunk_df)

# Close connection
conn.close()
```

![The Journey to Zero-Copy_ How chDB Became the Fastest SQL Engine on Pandas DataFrame #1240-5.jpg](https://clickhouse.com/uploads/The_Journey_to_Zero_Copy_How_ch_DB_Became_the_Fastest_SQL_Engine_on_Pandas_Data_Frame_1240_5_46732f7a49.jpg)

再也不用担心 OOM。在你的笔记本上处理 TB 级数据。

## v4.0：闭合零拷贝的环

在 v2.0 里，我们实现了输入侧的零拷贝——直接读 DataFrame，不做序列化。但输出路径仍然要走一遍 Parquet 序列化。在 **chDB v4.0** 里，我们把整个环闭上了。

![Journey to Zero-Copy Blog Image.jpg](https://clickhouse.com/uploads/Journey_to_Zero_Copy_Blog_Image_3135686cb4.jpg)

从 DataFrame 进入 `Python()` 表函数到结果回到 DataFrame，全程不再有一次 Parquet 编解码往返：

{{< figure src="/images/posts/clickhouse/blog-0167-chdb-journey-to-zero-copy/01-flow.svg" caption="chDB v4 的零拷贝生命周期：输入侧由 Python 表引擎直接读列缓冲，引擎在 GIL 之外并行执行，输出侧按列类型直映射为 NumPy dtype 返回。" >}}

### 输出侧零拷贝是怎么做的

当 ClickHouse 产出查询结果时，我们不再序列化成 Parquet 再反序列化回来，而是：

1. **直接类型映射**：把 ClickHouse 的列类型直接映射到 NumPy dtype
2. **内存共享**：尽可能共享底层内存缓冲
3. **批量转换**：用 SIMD 优化的例程把结果数据块直接转成 NumPy 数组

下面是我们实现的完整类型映射表：

| ClickHouse 类型 | Python/NumPy 类型      |
| --------------- | ---------------------- |
| Int8/16/32/64   | numpy.int8/16/32/64    |
| UInt8/16/32/64  | numpy.uint8/16/32/64   |
| Float32/64      | numpy.float32/64       |
| String          | Python str             |
| Date/DateTime   | numpy.datetime64       |
| Array           | numpy.ndarray          |
| Map             | Python dict            |
| JSON            | Python dict（递归）    |
| Nullable(T)     | numpy.ma.MaskedArray   |

### 基准测试：v4.0 的输出性能

我们用 ClickBench hits 数据集，把 chDB 把查询结果导出为 Pandas DataFrame 的性能与 DuckDB——一个类似的嵌入式分析引擎——做了对比。

**测试环境**

- **数据集**：ClickBench hits 数据集（100 万行，Parquet 格式，文件约 117MB）
- **硬件环境**：AWS EC2 c6a.4xlarge 实例
- **测试方法**：同一条查询执行 3 次，取最好结果
- **对比场景**：chDB 导出到 DataFrame vs. DuckDB 导出到 Pandas DataFrame

**测试代码：**

```python
# chDB: Query Parquet file and export to Pandas DataFrame
import chdb
chdb.query("SELECT * FROM file('hits_0.parquet')", "DataFrame")

# DuckDB: Query Parquet file and export to Pandas DataFrame
import duckdb
duckdb.query("SELECT * FROM read_parquet('hits_0.parquet')").df()
```

**导出耗时**

- chDB：**2.6418** 秒
- DuckDB：**3.4744** 秒

测试结果表明，在把 100 万行数据导出到 Pandas DataFrame 这个场景下，chDB 的耗时比 DuckDB 减少约 24%，展现出更优的数据转换性能。

### 日常 Pandas 用法基准

为了给大家一个相对完整的「可直接读写 Pandas DataFrame 的库」的性能对比，我们选了 14 个常见操作，在三种不同数据规模上对 chDB、Pandas 和 DuckDB 做了基准测试。测试硬件为 MacBook M4 Pro + 48G 内存。几个事实非常清楚：

1. 对于 Head/Limit 这类切片操作，Pandas 自己一直是最快的
2. 随着数据量增大，chDB 和 DuckDB 的优势开始显现，chDB 在大多数 100 万行与 1000 万行的比拼中保持领先
3. 大多数情况下 chDB 与 DuckDB 的性能非常接近，而得益于 v4.0.0 的改进，chDB 保持了一定优势，在 1000 万行数据量下与 Pandas、DuckDB 的战绩为 7:3:4

![Zero-Copy Benchmark.webp](https://clickhouse.com/uploads/Zero_Copy_Benchmark_149b01780c.webp)

基准测试与图表代码在 [github.com/auxten/chdb-ds](https://github.com/auxten/chdb-ds/blob/main/refs/benchmark_pandas_vs_sql.py)。

## 起点在哪，现在在哪

![Journey to Zero-Copy Blog Post (1).jpg](https://clickhouse.com/uploads/Journey_to_Zero_Copy_Blog_Post_1_2ed9008b31.jpg)

## 作为用户你得到了什么

我们来总结一下 chDB + Pandas 集成对你意味着什么：

| 能力              | 含义                                              |
| ----------------- | ------------------------------------------------- |
| **DataFrame 进**  | 用 SQL 查任意 Pandas DataFrame，无需注册          |
| **DataFrame 出**  | 结果以 DataFrame 返回，可直接做可视化             |
| **ClickHouse 速度** | 在你的数据上做多线程、向量化执行                |
| **零配置**        | `pip install chdb` 就能用                         |
| **JSON 支持**     | 自然地查询嵌套字典                                |
| **流式处理**      | 处理比内存更大的数据集                            |
| **80+ 格式**      | 也能查 CSV、Parquet、S3、MySQL、PostgreSQL……      |

## 开始使用

chDB v4 现已进入 beta！

欢迎大家测试 chDB v4 并反馈意见。`pip install "chdb>=4.0.0b2"`

```python
#pip install chdb

import pandas as pd
import chdb

# Load your data however you want
df = pd.read_csv("your_data.csv")

# Query with SQL
result = chdb.query("""
    SELECT column_a, SUM(column_b)
    FROM Python(df)
    GROUP BY column_a
""", "DataFrame")

# Use the result with any Pandas-compatible tool
result.plot(kind='bar')
```

## 加入社区

我们一直在努力让 chDB 更好。联系方式如下：

- **邮件**：<auxten.wang@clickhouse.com>
- **Discord**：[加入我们的社区](https://discord.com/invite/D2Daa2fM5K)
- **Issue**：[GitHub Issues](https://github.com/chdb-io/chdb/issues)
- **Star**：[github.com/chdb-io/chdb](https://github.com/chdb-io/chdb)

从 30 秒到 0.5 秒的这段路很长，但我们才刚开始。你会用 chDB 做出什么

## 总结

- **零拷贝要两端都做才算完成**：v2 只解决了输入侧，输出侧仍然过 Parquet，所以在导出类场景里收益被吃掉了一半；v4.0 把类型直映射补上之后，100 万行导出快过 DuckDB 约 24%。
- **收益极不均匀，要按操作看**：`COUNT(*)` 快 247 倍，是因为 Pandas 的 `df.count()` 几乎纯单线程、无法利用多核；复杂 `GROUP BY` 只快 2.8 倍，是因为 Pandas 的 `groupby.agg` 本身已经是向量化实现。指望「一律快几十倍」是不现实的。
- **Pandas 并非全输**：Head/Limit 这类切片操作 Pandas 一直最快，因为它的数据本来就在内存里连续排布，多一层引擎反而是负担。SQL-on-DataFrame 的价值在于复杂聚合、多表 join 和超出内存规模的处理。
- **两张表要看清量级差异**：输入侧 87 倍是「v2 对 v1」，输出侧 24% 是「v4 对 DuckDB」，字符串优化 15 倍是「C++ 编码对 Python API 编码」。这是三个不同基准的对比，不能相互换算。
- **流式接口是实用分界线**：`conn.send_query()` 按块返回，意味着「数据比内存大」不再是必须上服务器的理由。
- **一句话**：chDB 的演进本质上是一件事——把 Python 与 C++ 之间的边界画得越来越窄，直到这条边界只在流水线两端各出现一次。
