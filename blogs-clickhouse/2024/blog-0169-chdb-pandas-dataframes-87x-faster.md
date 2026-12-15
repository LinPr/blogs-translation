# 我们如何让 chDB 查询 Pandas DataFrame 快了 87 倍

> 原文标题：How we made querying Pandas DataFrames with chDB 87x faster
> 原文链接：https://clickhouse.com/blog/chdb-pandas-dataframes-87x-faster
> 发布日期：2024-08-28

---

## 核心要点

- chDB v1 查 DataFrame 要经过「序列化 → 写临时文件 → File 表引擎 → 再序列化回 Parquet → 转 DataFrame」四步，**ClickBench 里几乎每条查询都超过 30 秒**。
- chDB v2（2024 年 6 月）新增 `Python` 表引擎，`chdb.query("SELECT * FROM Python(df)")` 直接按变量名发现 DataFrame，无需注册、无需临时文件。
- 两处关键优化：**把 CPython API 调用全部提前到流水线构建期**（运行期不再抢 GIL），以及**用 C++ 重写 Python 字符串编解码**（原实现每次都要拿 GIL）。
- 实测 Q23（`WHERE URL LIKE '%google%'`）从 30 秒级降到 **8.6 秒**，字符串编码改完后进一步降到 **0.56 秒**，合计约 15 倍提升。
- 对照 DuckDB 查 1000 万行 ClickBench DataFrame，chDB v2 整体领先，**综合提速 87 倍**（相对 chDB v1）。
- 新增 `chdb.PyReader`：继承它并实现 `read()`，就能用 Python 自定义任意数据源作为 ClickHouse 表——文中用它把 Google Calendar API 变成了可 SQL 查询的表。

## 导读

这是一篇由 chDB 作者 Auxten 亲自写的性能复盘，回答的问题是：ClickHouse 引擎本身极快，为什么放进 Python 进程后查一个 DataFrame 却要 30 秒？答案不在计算，而在数据进出引擎的四次序列化往返。文章按「原始实现 → Python 表引擎 → 两个 Python 侧瓶颈（GIL 与引用计数）→ 字符串编码重写」的顺序，一层层剥掉开销，最后给出相对 DuckDB 的实测。读完你能理解进程内引擎做零拷贝的真实难点在哪里，也能拿到 `Python(df)` 与 `PyReader` 这两个把任意 Python 数据源变成 SQL 表的用法。

---

从我着手做 chDB——一个运行在进程内的 ClickHouse 嵌入式版本——到现在已近两年，距离 [chDB 加入 ClickHouse](https://clickhouse.com/blog/chdb-joins-clickhouse-family) 也过了半年。在这篇博客里，我想分享最近几个月做的一些性能改进。

我开始做 chDB 时，最早的挑战之一就是在 [ClickHouse Local](https://clickhouse.com/docs/en/operations/utilities/clickhouse-local) 支持零性能损失查询各种数据源的基础上继续构建。需要记住的一点是，ClickHouse Local 的所有输入输出都通过文件描述符完成，如下图所示。

![0_ChDB v2 Diagrams Banner.png](https://clickhouse.com/uploads/0_Ch_DB_v2_Diagrams_Banner_9ed17c6ab3.png)

这对 ClickHouse Local 不是问题，但对 chDB 这样的进程内引擎就是问题——我们想直接处理由 Pandas、Numpy 或 PyArrow 这类库读出或生成的数据。

为了对这类数据做高效的 SQL 查询，chDB 需要满足以下要求：

1. 零拷贝，即利用 Python 的 `memoryview` 在 ClickHouse 与 Python 之间做直接的内存映射。
2. 向量化读取，在考虑 CPU 与内存硬件特性的同时充分利用已有的统计信息。

chDB 的初始版本以简洁为设计目标。以 Pandas DataFrame 为例，处理内存数据的初版实现是这样的：

1. 把内存中的 DataFrame 序列化成 Parquet，写入临时文件或 [memfd](https://man7.org/linux/man-pages/man2/memfd_create.2.html)。我们最初考察过把数据序列化到 Arrow Buffer，但测试显示 Parquet 更快。
2. 修改 SQL 语句里的数据源 Table，替换成 ClickHouse 的 File 表引擎，并传入临时文件的文件描述符。
3. 运行 ClickHouse 引擎，把输出格式设为 Parquet。
4. 读取 Parquet Buffer，转换成 DataFrame。

![1_Simplicity.png](https://clickhouse.com/uploads/1_Simplicity_dbb604e73f.png)

这个实现导致大部分时间花在序列化、反序列化和内存拷贝上。即使使用了 [memfd](https://man7.org/linux/man-pages/man2/memfd_create.2.html)，性能依然不理想。

下图对比了 v1 的「落盘往返」与 v2 的「进程内直读」两条数据通路——前者每一步都要完整走一遍编解码，后者的编解码次数是零。

{{< figure src="/images/posts/clickhouse/blog-0169-chdb-pandas-dataframes-87x-faster/01-flow.svg" caption="chDB v1 与 v2 的数据通路对比：v1 把 DataFrame 序列化成 Parquet 落到临时文件再读回，v2 由 Python 表引擎在流水线构建期取好列指针，运行期直接按列拷贝。" >}}

如下图所示，[ClickBench 基准测试](https://benchmark.clickhouse.com/)里几乎每条查询都要让 chDB 跑 30 秒以上。

![2_SQL on Dataframe benchmak results (1).png](https://clickhouse.com/uploads/2_SQL_on_Dataframe_benchmak_results_1_f223838832.png)

## 引入 Python 表引擎

2024 年 6 月，chDB v2 引入了「SQL on DataFrame」，让你可以像这样轻松地把一个 DataFrame 变量当作表来跑 SQL：

```python
import chdb

df = pd.DataFrame({"a": [1, 2, 3], "b": ["one", "two", "three"]})
chdb.query("SELECT * FROM Python(df)").show()
```

Numpy Array、PyArrow Table 以及 Python Dict 变量也可以用类似方式当作表来查询：

```python
import chdb
import pandas as pd
import pyarrow as pa

data = {
    "a": [1, 2, 3, 4, 5, 6],
    "b": ["tom", "jerry", "auxten", "tom", "jerry", "auxten"],
}
chdb.query("""
SELECT b, sum(a)
FROM Python(data)
GROUP BY b
""").show()

arrow_table = pa.table(data)
chdb.query("""
SELECT b, sum(a) FROM
Python(arrow_table)
GROUP BY b
""").show()

```

下一节我会分享我们是如何一行一行地解决上面那些效率难题，把 chDB 做成世界上最快的 SQL on DataFrame 引擎的。

## 我们是怎么做出 Python 表函数的

我发现给 ClickHouse 添加一个新的表函数相当容易。整个过程分三步，其中没有任何复杂的 C++ 逻辑：

1. 声明并注册 [TableFunctionPython](https://github.com/chdb-io/chdb/blob/main/src/TableFunctions/TableFunctionPython.cpp#L133)。
2. 定义 [StoragePython](https://github.com/chdb-io/chdb/blob/main/src/Storages/StoragePython.h#L142) 的逻辑，重点是「怎么读数据」和「怎么拿到表结构」。
3. 定义 [PythonSource](https://github.com/chdb-io/chdb/blob/main/src/Processors/Sources/PythonSource.h#L24) 的逻辑，重点是「怎么为并发流水线返回数据块」。

首先，我们需要声明并注册一个 [TableFunctionPython](https://github.com/chdb-io/chdb/blob/main/src/TableFunctions/TableFunctionPython.cpp#L133)。这样在 ClickHouse 的解析器把 SQL 解析成 AST 之后，它就知道有一个叫 `Python` 的表引擎：

![3_unnamed (4).png](https://clickhouse.com/uploads/3_unnamed_4_532975b54a.png)

注册过程也非常直接，主要是提供必要的描述与示例，然后声明 `Python` 是大小写不敏感的：

![4_unnamed (4).png](https://clickhouse.com/uploads/4_unnamed_4_87ae2f34cc.png)

`StoragePython` 类的主要职责是接入 ClickHouse 的数据流水线，绝大部分数据处理发生在下面要讲的 `PythonSource` 类里。在较早版本的 ClickHouse 中，实际的数据处理由 `IStorage.read` 函数负责；现在它已经是物理执行计划的一部分了。

![5_362244772-841a19fd-ffd5-4b9c-8e14-597bd7d328b0.png](https://clickhouse.com/uploads/5_362244772_841a19fd_ffd5_4b9c_8e14_597bd7d328b0_2ee4b997af.png)

`PythonSource` 继承自 `ISource`，流水线开始运行之后，由 `ISource.generate` 负责生成数据。

![6_362244806-caf68b68-86e5-4b07-aa8f-a44f3331282b.png](https://clickhouse.com/uploads/6_362244806_caf68b68_86e5_4b07_aa8f_a44f3331282b_b97766e5aa.png)

## 实现 Python 表函数时遇到的挑战

尽管 chDB Python 表引擎的整体代码框架相对简单，我们一路上还是遇到了很多没预料到的问题。大部分问题都来自 C++ 与 Python 交互时的性能。

举例来说，当 chDB 读取内存中的 Pandas DataFrame 时，不可避免地要调用 CPython（Python 的 C 实现，也是主流的 Python 实现）的部分功能。这引出两个重大挑战：GIL 与对象引用计数。

### 与 GIL 共舞

由于 Python GIL（全局解释器锁）的存在，任何 CPython 函数调用都必须先获取 GIL。如果 GIL 的粒度太大，会直接导致 ClickHouse 的多线程引擎在 GIL 的约束下退化为串行执行；如果 GIL 的粒度太小，线程之间又会频繁发生锁竞争，甚至可能让执行比单线程程序还慢。


> 在 CPython 中，**全局解释器锁**（**GIL**）是一个互斥锁，用于保护对 Python 对象的访问，阻止多个线程同时执行 Python 字节码。GIL 防止了竞态条件并保证了线程安全。[关于 Python GIL 在这些方面如何起作用，这里有一个很好的解释](https://python.land/python-concurrency/the-python-gil)。简而言之，这个互斥锁之所以必要，主要是因为 CPython 的内存管理不是线程安全的。
>
> --- 引自 [https://wiki.python.org/moin/GlobalInterpreterLock](https://wiki.python.org/moin/GlobalInterpreterLock)

> 💡 **译注**：这里的取舍不是「GIL 快还是慢」，而是「每条数据都要过一次 GIL 吗」。ClickHouse 的流水线按 block 为单位并行处理，一个 block 通常是几万行；如果每读一列值都调一次 CPython API，那就是把「按 block 并行」拆成了「按标量串行」，多核完全用不上。所以唯一的出路是：在流水线启动**之前**，一次性把要读的对象、列名、类型、缓冲区都拿好，之后引擎内部只碰裸内存，再也不进 Python。下文所有优化本质上都在扩大这个「不进 Python 的区间」。

### 避免引用计数

Python 有自动垃圾回收，这让写 Python 代码非常轻松。但如果你无意间引用了内存中已有的 Python 对象，或创建了一个新对象，就必须控制引用计数；否则可能导致 double-free 错误或内存泄漏。

因此对 chDB 来说，唯一可行的做法就是尽可能避免调用 CPython API 函数去读 CPython 对象。听起来是不是有点疯狂？！

让我简单解释一下我们做了什么，让 chDB 在 Python 拖后腿的情况下依然成为 Pandas DataFrame 上最快的 SQL 引擎之一。

## 性能优化

在文章开头我们提到，chDB v1 至少需要四次额外的序列化与反序列化步骤，导致 ClickBench 里每条查询都要 30 秒以上。

第一个优化就是削减这部分开销，直接读取 Python 对象。这大幅缩短了 ClickBench 里大多数查询的耗时。对于最耗时的 Q23，耗时几乎缩短到原来的四分之一，降到 8.6 秒。

![7_Getting to parity (1).png](https://clickhouse.com/uploads/7_Getting_to_parity_1_e8fb586ab5.png)

但我们还想更快，想在 Python 的 GIL 与 GC 存在的前提下依然保住 ClickHouse 的性能。我们通过以下三件事做到了：

1. 把 CPython API 函数调用次数降到最低。无法避免时，集中一次性处理，以保证流水线构建完成并开始运行之后不再调用任何 CPython 函数。
2. 尽可能批量拷贝数据，利用 ClickHouse 里 SIMD 优化的 memcpy。
3. 用 C++ 重写 Python 字符串的编码与解码逻辑。

最后一点可能不太好理解，让我展开说说：

### Python 字符串编码

由于历史原因，Python `str` 的数据结构极其复杂。它可以用 UTF-8、UTF-16、UTF-32，甚至更冷门的编码来存储。当用户进一步操作 `str` 时，Python 运行时可能把它们全部转成 UTF-8，并可能缓存在 `str` 结构里。

这导致需要处理的分支非常多。如前所述，任何对 CPython 函数的调用都必须先获取 GIL。如果沿用 Python 的内部实现去转 UTF-8，那么同一时刻只有一个线程能干活。所以出于必要，我们用 C++ 重新实现了 `str` 的编码转换逻辑。

这份努力直接让 Q23 又跃升了一个台阶，耗时从 8.6 秒降到 0.56 秒——15 倍提升！

```
┌─────────────────────────────────────────────────────────────────┐
│              String Encoding Performance Impact                 │
│                                                                 │
│   Q23 Query Time (seconds)                                      │
│                                                                 │
│   Python API Encoding:  ████████████████████████████████ 8.6s   │
│   C++ Native Encoding:  ██ 0.56s                                │
│                                                                 │
│   15x faster!                                                   │
└─────────────────────────────────────────────────────────────────┘
```

现在这些问题都解决了，我们觉得该看看 chDB 相对 DuckDB——一个流行的进程内分析数据库——表现如何。

下图展示了两者在查询包含 1000 万行 ClickBench 数据的 DataFrame 时的性能：

![8_SQL on Dataframe benchmak results after improvements (1).png](https://clickhouse.com/uploads/8_SQL_on_Dataframe_benchmak_results_after_improvements_1_aa4d1adc6f.png)

注意：1. 上述基准测试在 EPYC 9654 + 128G + HP FX900 4TB NVMe 的硬件上完成，使用 3000 万行 [ClickBench](https://github.com/ClickHouse/ClickBench?tab=readme-ov-file#data-loading) 数据。相关代码见 [pd_zerocopy.ipynb](https://github.com/chdb-io/chdb/blob/readPyObj/tests/pd_zerocopy.ipynb)。

用一张图总结上述结果：

![Prometheus presentation (1).png](https://clickhouse.com/uploads/Prometheus_presentation_1_e5fdca9aa3.png)

当然，性能不是数据库的全部。chDB v2 这 87 倍的性能提升确实很酷，但这条路并没有覆盖 Python 世界里多样而复杂的数据查询需求。

因此，我开始考虑做一个机制，让用户自己定义返回表数据的逻辑。这样 chDB 用户就能把 Python 的灵活性与 ClickHouse 的高性能结合起来，查询任意他们想要的数据集。


## 用户自定义 Python 表函数

经过几周的开发，我们现在有了 `chdb.PyReader`。你只需要继承这个类并实现 `read` 函数，就能用 Python 定义 ClickHouse 表函数返回的数据。像这样：


```python
import chdb

class MyReader(chdb.PyReader):
    def __init__(self, data):
        # some basic init

    def read(self, col_names, count):
        # return col_names*count block
```


然后我们就可以这样使用新的 reader：


```python
# Initialize reader with sample data
reader = MyReader({
    "a": [1, 2, 3, 4, 5, 6],
    "b": ["tom", "jerry", "auxten", "tom", "jerry", "auxten"],
})

# Execute a query on the Python reader and display results
chdb.query("SELECT b, sum(a) FROM Python('reader') GROUP BY b").show()
```


### SQL on API

有了 `chdb.PyReader`，你就可以用 Python 定义自己的数据返回逻辑。于是我做了个[用 SQL 查 Google Calendar 的 demo](https://github.com/auxten/SQL-On-Everything/tree/main/google-calendar)。运行：

```bash
python google_cal.py \
  "SELECT summary, organizer_email, parseDateTimeBestEffortOrNull(start_dateTime) WHERE status = 'confirmed';"
```

就能取回你所有已接受的会议邀请：

![9_unnamed (4).png](https://clickhouse.com/uploads/9_unnamed_4_98dcb65087.png)

通过 chDB 提供的 API，你可以轻松地把许多返回 JSON 数组的 API 当成 ClickHouse 表来做 SQL 查询。你不需要额外存储数据，也不需要手工定义表结构。

以上所有功能在 [chDB v2.0.2](https://github.com/chdb-io/chdb/releases/tag/v2.0.2) 及之后的版本中都可用，可以通过下面的命令安装：

```bash
pip install "chdb>=2.0.2"
```

 如果你有兴趣用 chDB 构建自己的应用，欢迎加入我们的 [Discord](https://discord.gg/D2Daa2fM5K)。
 别忘了给 [chDB](https://github.com/chdb-io/chdb) 点个 GitHub star。
 也请看看 [chDB 文档](https://clickhouse.com/docs/en/chdb)。

## 总结

- **瓶颈从来不是算力**：30 秒里有大半耗在「DataFrame → Parquet → 文件描述符 → Parquet → DataFrame」这条路径上。去掉它，剩下的才是引擎真正的执行时间。
- **零拷贝的关键是划边界**：把 Python 侧的工作压到流水线启动前一次做完，引擎运行期只读裸内存。GIL 与引用计数这两个难题不是被「绕过」，而是被移出了热路径。
- **字符串是最贵的类型**：`str` 的编码不固定，走 Python API 转 UTF-8 就等于每次都要 GIL。用 C++ 重写这一步，单点带来了 15 倍收益，是整个项目里性价比最高的改动。
- **87 倍的口径要说清**：它相对的是 chDB v1 的原始实现，并且是 ClickBench 这一类分析查询的整体表现；具体到某一条查询差异极大（Q23 是 15 倍，简单聚合的差距小得多）。
- **`PyReader` 把思路推广了**：既然引擎只依赖 `read()` 返回的列式数据块，那么任何 Python 能读的东西——REST API、SDK、内存里的结构——都能变成一张 SQL 表。SQL-on-Everything 这条路线在 v4.0 的零拷贝输出里走到了闭环。
