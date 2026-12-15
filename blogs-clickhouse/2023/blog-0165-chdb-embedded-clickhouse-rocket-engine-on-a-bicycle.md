# chDB —— 自行车上的火箭发动机

> 原文标题：chDB - A Rocket Engine on a Bicycle
> 原文链接：https://clickhouse.com/blog/chdb-embedded-clickhouse-rocket-engine-on-a-bicycle
> 发布日期：2023-09-21

---

## 核心要点

- chDB 的目标是把 ClickHouse 引擎做成「开箱即用」的 Python 模块；Alexey Milovidov 和团队在 ClickHouse 上投入了 **14 年**，chDB 要做的就是把这台发动机装到自行车上。
- 直接包一个 `clickhouse-local` 二进制走 `popen` 的路线被否掉了：每次查询起独立进程、二进制约 500MB、结果要经管道二次拷贝、且难以实现 Python UDF 与 DataFrame 查询。
- 最终实现用 `WriteBufferFromVector` 接收 SQL 结果，避免并行输出管线被阻塞，并用 Python `memoryview` 直接映射内存，做到从 C++ 到 Python 的零拷贝。
- 原型在春节期间写成，靠的是 ClickHouse 结构良好的代码库：`BufferBase` 体系（`ReadBuffer` / `WriteBuffer`）对应 C++ 的 `istream` / `ostream`，还能基于 vector 创建 Buffer 而不复制内存。
- 把 jemalloc 移植进 `.so` 是整个过程最难的一步：Python 运行时自带 libc，`@plt` 会把本该走 jemalloc 的 malloc 绑到 glibc；用 `-Wl,-wrap,malloc` 绕过之后，又撞上 glibc 的 `getcwd()` 会返回由 glibc malloc 分配的内存、却被 `je_free` 释放导致崩溃。
- 解法是给 jemalloc 提交补丁（[#2424](https://github.com/jemalloc/jemalloc/pull/2424) 让 `arenas.lookup` 可被探询），已被官方合并，作者因此成为 jemalloc 贡献者；这一系列工作让 chDB 的内存占用下降 **50%**，并在 ClickBench 上成为当时最快的无状态、无服务器数据库与最快的 Parquet 上 SQL 实现。

## 导读

这是一位作者回顾自己如何把 ClickHouse 塞进 Python 进程的第一人称故事，也是 chDB 这个项目的起点文献。文章前半段讲「为什么不包二进制而是改源码」以及零拷贝的技术路径，中段讲 jemalloc 在 `.so` 里引发的两个层次的内存分配器问题——从 `@plt` 到 glibc 遗留的 `getcwd` 陷阱，后半段给出性能数据与 v0.12–v0.14 的功能进展。它同时也是一份开源协作的记录：一个 issue 让 chDB 去掉了 AVX2 依赖，进而催生了 Golang / NodeJS / Rust 绑定和 fly.io 上的 demo。读完你会明白「嵌入式 OLAP」这件事真正的难点不在查询引擎，而在内存分配器与运行时边界。

---

> 这篇客座博客最初发表在 [Auxten](https://twitter.com/auxten) 的[个人博客](https://auxten.com/the-birth-of-chdb/)上。此处已随近期进展做了更新。

## 引言

在正式踏上 chDB 的旅程之前，我想最好先简要介绍一下 ClickHouse。近几年，「向量化引擎」在 OLAP 数据库社区特别流行。主要原因是 CPU 里加入了越来越多的 SIMD 指令，极大加速了 OLAP 场景下对大数据的聚合、排序和 Join 操作。ClickHouse 在「向量化」等多个方面做了非常细致的优化，这从它对 [lz4 和 memcpy 的优化](https://habr.com/en/companies/yandex/articles/457612/)就能看出来。

如果说「ClickHouse 是不是性能最好的 OLAP 引擎」还有争议，那么至少按[基准测试](https://benchmark.clickhouse.com/)看它属于第一梯队。除了性能，ClickHouse 还拥有让它成为数据库世界瑞士军刀的强大特性：

1. 直接查询存储在 S3、GCS 等对象存储上的数据。
2. 用 ReplacingMergeTree 简化对变化数据的处理。
3. 不依赖第三方工具就能完成跨库数据查询甚至表 Join。
4. 甚至能自动做谓词下推（Predicate Pushdown）。

开发并维护一个生产可用且高效的 SQL 引擎需要人才和时间。作为领先的 OLAP 引擎之一，Alexey Milovidov 和他的团队在 ClickHouse 开发上投入了 14 年。既然 ClickHouse 已经在 SQL 引擎上做了这么多工作，为什么不考虑把它的引擎抽取成一个 Python 模块？这感觉就像把一台火箭发动机装到自行车上！

2023 年 2 月，我开始开发 chDB，主要目标是让强大的 ClickHouse 引擎成为一个「开箱即用」的 Python 模块。ClickHouse 已经有一个叫 `clickhouse-local` 的独立版本，可以从命令行独立运行；这让 chDB 更加可行。

## 改造 ClickHouse

要把 ClickHouse 嵌进 Python 模块，有一个非常简单的直接实现：把 `clickhouse-local` 二进制直接打进 Python 包，然后用 `popen` 之类的方式把 SQL 传给它，通过管道取回结果。

![python_clickhouse.png](https://clickhouse.com/uploads/python_clickhouse_c3fb59e96d.png)

然而这个做法带来几个问题：

1. 每次查询都启动一个独立进程会严重影响性能，尤其当 `clickhouse-local` 二进制文件大小约 500MB 时。
2. SQL 查询结果不可避免地会有多份拷贝，因为我们需要既从管道读取，又把它复制到 Python 进程的缓冲区里。
3. 与 Python 的集成程度有限，难以实现 Python UDF 和支持对 Pandas DataFrame 做 SQL 查询。
4. 最重要的是，它不够优雅 ????

{{< figure src="/images/posts/clickhouse/blog-0165-chdb-embedded-clickhouse-rocket-engine-on-a-bicycle/01-compare.svg" caption="两条实现路线的取舍：包二进制让每次查询都付出进程启动与管道拷贝的代价，编进 so 才能做到零拷贝并支持 UDF 与 DataFrame。" >}}

得益于 ClickHouse 结构良好的代码库，我在春节期间——要么在吃饭，要么在啃 ClickHouse 那 90 万行代码——成功做出了一个原型。

ClickHouse 里有一系列叫 `BufferBase` 的实现，包括 `ReadBuffer` 和 `WriteBuffer`，大致对应 C++ 的 `istream` 和 `ostream`。为了高效地从文件读取并输出结果（例如读 CSV 或 JSONEachRow、输出 SQL 执行结果），ClickHouse 的 Buffer 还支持对底层内存的随机访问。它甚至可以基于一个 vector 创建新的 Buffer 而不复制内存。ClickHouse 内部使用 `BufferBase` 的派生类来读写压缩文件以及远端文件（S3、HTTP）。

为了在 ClickHouse 层面实现 SQL 执行结果的零拷贝获取，我用内置的 `WriteBufferFromVector` 而不是 stdout 来接收数据。这保证了并行输出管线不会阻塞，同时又能方便地拿到 SQL 执行输出的原始内存块。

为了避免从 C++ 到 Python 对象的内存拷贝，我用了 Python 的 `memoryview` 做直接内存映射。

![clickhouse_local_py_bind.png](https://clickhouse.com/uploads/clickhouse_local_py_bind_abdde8e919.png)

由于 Pybind11 已经成熟，现在很容易把 C++ 类的构造和析构与 Python 对象的生命周期绑定起来。只需要一个简单的类模板定义就能做到：

```c++
class __attribute__((visibility("default"))) query_result {
public:
		query_result(local_result * result) : result(result);
    ~query_result();
}
py::class_<query_result>(m, "query_result")
```

> 💡 **译注**：这段看起来只是语法，其实是整个零拷贝设计的收口。真正的成本从来不是「构造一个 Python 对象」，而是**数据在 C++ 与 Python 之间搬了几次**：走 `popen` 的路线要经过「ClickHouse 写管道 → Python 读管道 → 拷进 bytes → 拷成 str/DataFrame」，四份数据在内存里同时存在；走 `WriteBufferFromVector` + `memoryview` 则是「ClickHouse 直接写进一块 vector → Python 拿到指向同一块内存的视图」，一次拷贝都没有。而 `py::class_` 与 C++ 析构绑定，保证这块 vector 的生命周期跟着 Python 对象走，不会被提前释放。也正因为这个组合，后面才能在同一个进程里做 Python UDF 和 DataFrame 上的 SQL。

就这样，chDB 很快跑了起来，我非常兴奋地发布了它。chDB 的架构大致如下图所示：

![chdb_arch.png](https://clickhouse.com/uploads/chdb_arch_8565828327.png)

## 组队

最初我开发 chDB 的唯一目的，是造一个能在 Jupyter Notebook 里独立运行的 ClickHouse 引擎。这样我在用 Python 训练 CV 模型时，就能方便地访问大量标注信息，而不必依赖缓慢的 Hive 集群。令人意外的是，独立版的 chDB 在大多数场景下竟然胜过了由数百台服务器组成的 Hive 集群。

![chdb_fly_dev.png](https://clickhouse.com/uploads/chdb_fly_dev_7dc6616f40.png)

chDB 发布后，来自 QXIP 的 [Lorenzo](https://github.com/lmangani) 很快联系了我。他提了一个 [issue](https://github.com/chdb-io/chdb/issues/7)，建议去掉对 AVX2 指令集的依赖，这样 chDB 在 Lambda 服务上跑起来会更方便。我很快实现了这个特性，随后 Lorenzo 做了一个 [chDB 在 fly.io 上的 demo](https://chdb.fly.dev/?user=default%23U0VMRUNUCiAgICB0b3duLAogICAgZGlzdHJpY3QsCiAgICBjb3VudCgpIEFTIGMsCiAgICByb3VuZChhdmcocHJpY2UpKSBBUyBwcmljZQpGUk9NIHVybCgnaHR0cHM6Ly9kYXRhc2V0cy1kb2N1bWVudGF0aW9uLnMzLmV1LXdlc3QtMy5hbWF6b25hd3MuY29tL2hvdXNlX3BhcnF1ZXQvaG91c2VfMC5wYXJxdWV0JykKR1JPVVAgQlkKICAgIHRvd24sCiAgICBkaXN0cmljdApMSU1JVCAxMA%3D%3D&sa=D&source=docs&ust=1695312625125641&usg=AOvVaw1NK0jvQaG-2chE5kS1MIm-)。说实话，我之前从没想到过这种用法。

随后，Lorenzo 和他的团队开发了 chDB 的 Golang、NodeJS 和 Rust 绑定。为了把这些项目聚在一起，我在 GitHub 上创建了 [chdb.io](https://github.com/chdb-io) 组织。

对！我们还做了一个实验性的、面向 Linux 上 Bun 的 chDB FFI 绑定。

![chdb_bun.png](https://clickhouse.com/uploads/chdb_bun_279f9b9df1.png)

后来，@[laodouya](https://github.com/laodouya) 为 chDB 贡献了 Python DB API 2.0 接口的实现。@[nmreadelf](https://github.com/nmreadelf) 为 chDB 增加了对 Dataframe 输出格式的支持。@[dchimeno](https://github.com/dchimeno)、@[Berry](https://github.com/xbsura)、@[Dan Goodman](https://github.com/danthegoodman1)、@[Sebastian Gale](https://github.com/seblz432)、@[Mimoune](https://github.com/djouallah)、@[schaal](https://github.com/schalekamp) 和 @[alanpaulkwan](https://github.com/alanpaulkwan) 等朋友也为 chDB 提了许多有价值的 issue。

## 把 jemalloc 塞进 so

chDB 有大量性能优化，其中包括把 jemalloc 移植到 chdb 的共享库这一极度困难的任务。

在 [Clickbench](https://benchmark.clickhouse.com/) 上仔细[分析 chDB 的性能](https://github.com/chdb-io/chdb/issues/19)之后：

ClickHouse 引擎包含数百个子模块，其中包括 Boost 和 LLVM 这样的重量级库。为了保证良好的兼容性并实现 JIT 执行引擎，ClickHouse 静态链接了自己版本的 LLVM 以及 libc 和 libc++。这样 ClickHouse 的二进制文件就能轻松保证整体的链接安全性。然而对 chDB 来说，作为一个共享对象（so），这一部分变得格外具有挑战，原因有几条：

1. Python 运行时自带 libc。加载 chdb.so 之后，许多本该在 ClickHouse 二进制里链接到 jemalloc 的内存分配与管理函数，会不可避免地通过 [@plt](https://stackoverflow.com/questions/5469274/what-does-plt-mean-here) 连到 Python 内置的 libc 上。
2. 要解决上述问题，一个办法是修改 ClickHouse 源码，让所有相关函数都显式用 `je_` 前缀调用，比如 `je_malloc`、`je_free`。但这个做法带来两个新问题；其中一个很容易解决。修改第三方库的 malloc 调用代码会是一个巨大的工程，所以我改用了一个技巧：在用 clang++ 链接时加 `-Wl,-wrap,malloc`。例如在链接阶段，所有对 malloc 符号的调用都会被重定向到 `__wrap_malloc`。可以参考 chDB 里的这段代码：[mallocAdapt.c](https://github.com/chdb-io/chdb/blob/main/src/Common/mallocAdapt.c#L23)。

看起来问题已经解决了，但真正的噩梦浮现出来。chDB 仍会在某些 `je_free` 调用上偶发崩溃。经过不懈的排查，最终发现这是 libc 的一个古老遗留问题：

写 C 代码时，malloc/calloc 一般与 free 配对使用。我们会尽力避免在函数内部把 `malloc` 在堆上分配的内存返回出去。因为那很容易导致调用方忘记调用 `free`，从而造成内存泄漏。

然而由于历史遗留问题，GNU libc 里有某些函数——比如 [getcwd() 和 get_current_dir_name()](https://man7.org/linux/man-pages/man3/getcwd.3.html)——内部会调用 `malloc` 分配自己的内存并返回它。

而这些函数在 STL 和 Boost 这类库里被广泛用于实现路径相关功能。于是我们遇到这样一种情形：`getcwd` 返回的是由 glibc 版本 malloc 分配的内存，而我们却试图用 `je_free` 去释放它。于是……崩溃！

![chdb_jemalloc.png](https://clickhouse.com/uploads/chdb_jemalloc_b7ea61812f.png)

理想情况下，jemalloc 应该提供一个接口，用来查询某个指针指向的内存是不是 jemalloc 分配的。我们只需在调用 `je_free` 之前检查一下即可，就像下面这样。

```c++
void __wrap_free(void * ptr)
{
    int arena_ind;
    if (unlikely(ptr == NULL))
    {
        return;bun
    }
    // in some glibc functions, the returned buffer is allocated by glibc malloc
    // so we need to free it by glibc free.
    // eg. getcwd, see: https://man7.org/linux/man-pages/man3/getcwd.3.html
    // so we need to check if the buffer is allocated by jemalloc
    // if not, we need to free it by glibc free
    arena_ind = je_mallctl("arenas.lookup", NULL, NULL, &ptr, sizeof(ptr));
    if (unlikely(arena_ind != 0)) {
        __real_free(ptr);
        return;
    }
    je_free(ptr);
}
```

但不幸的是，jemalloc 的 `mallctl` 在用 `arenas.lookup` 查询一块并非由 jemalloc 分配的内存时，会触发 assert 失败……

查询就导致 assert 失败？这显然不理想，于是我给 jemalloc 提交了一个补丁：[#2424 Make arenas_lookup_ctl triable](https://github.com/jemalloc/jemalloc/pull/2424)。官方仓库已经合并了这个 PR。因此，我现在成了 jemalloc 的贡献者。

## 见真章

经过在 ClickHouse 和 jemalloc 上几周的努力，chDB 的内存占用显著下降了 50%。

![chdb_memory.png](https://clickhouse.com/uploads/chdb_memory_16189b1b51.png)

根据 ClickBench 上的数据，chDB 目前是[最快的无状态与无服务器数据库](https://benchmark.clickhouse.com/)。

![clickbench_chdb.png](https://clickhouse.com/uploads/clickbench_chdb_ff49eaa425.png)

chDB 目前也是[最快的 Parquet 上 SQL 实现](https://benchmark.clickhouse.com/)。

![chdb_vs_duck.png](https://clickhouse.com/uploads/chdb_vs_duck_3be07cef22.png)

## 近期工作

随着 chDB v0.14 的发布，回顾一下最近都发生了什么：

* v0.12 —— 支持在多个 Pandas DataFrame 上查询。你甚至可以把 [Parquet 与 DataFrame 做 join](https://colab.research.google.com/drive/1-zKB6oKfXeptggXi0kUX87iR8ZTSr4P3#scrollTo=bdMr7UxHtunF&line=1&uniqifier=1)！

   ```python
   df1 = pd.DataFrame({'a': [1, 2, 3], 'b': ["one", "two", "three"]})
   df2 = pd.DataFrame({'c': [1, 2, 3], 'd': ["ONE", "TWO", "THREE"]})
   # Save df2 to Parquet file
   df2.to_parquet('df2.parquet')

   print("\n# Join DataFrame and Parquet:")
   print(cdf.query(sql="select * from __tbl1__ t1 join __tbl2__ t2 on t1.a = t2.c",
   tbl1=df1, tbl2=cdf.Table(parquet_path='df2.parquet')))
   ```
* v0.13 —— 获取[查询统计信息](https://colab.research.google.com/drive/1-zKB6oKfXeptggXi0kUX87iR8ZTSr4P3#scrollTo=d8pjAns0q7cg&line=1&uniqifier=1)，比如 `rows_read`、`bytes_read`、`time elapsed`。

   ```python
   # Query read_rows, read_bytes, elapsed time
  data = "file('hits_0.parquet', Parquet)"
  sql = f"""SELECT RegionID, SUM(AdvEngineID), COUNT(*) AS c,    AVG(ResolutionWidth), COUNT(DISTINCT UserID)
  FROM {data} GROUP BY RegionID ORDER BY c DESC"""
  res = chdb.query(sql)
  print(f"\nSQL read {res.rows_read()} rows, {res.bytes_read()} bytes, elapsed {res.elapsed()} seconds")
   ```

* v0.14 —— Python [UDF](https://colab.research.google.com/drive/1-zKB6oKfXeptggXi0kUX87iR8ZTSr4P3#scrollTo=P9G5gyu4szQS&line=1&uniqifier=1)（用户自定义函数）

  ```python
  from chdb.udf import chdb_udf
  from chdb import query

  @chdb_udf()
  def sum_udf(lhs, rhs):
    return int(lhs) + int(rhs)

  print(query("select sum_udf(12,22)"))
  ```

## 展望

chDB 在 v0.11 升级到了 ClickHouse 23.6，Parquet 上跑 SQL 的性能有了明显提升。但这还没完！就在几天前，我们兴奋地发现 ClickHouse 23.8 用「[Parquet filter pushdown](https://github.com/ClickHouse/ClickHouse/pull/52951)」进一步优化了 Parquet 性能。所以，基于 ClickHouse 23.8 的 chDB 正在路上！

我们还在以下方面与 ClickHouse 团队紧密协作：

1. [尽可能减小 chDB 安装包的整体体积](https://github.com/chdb-io/chdb/issues/53)（目前已压缩到 100MB 左右，我们希望今年能瘦身到 80MB）
2. 为 chDB 提供 Table Function 和 UDAF（[用户自定义聚合函数](https://github.com/chdb-io/chdb/issues/51)）
3. chDB 已经支持把 [Pandas Dataframe 作为输入和输出](https://github.com/chdb-io/chdb#%EF%B8%8F-query-on-table)，我们会继续优化这方面性能。

欢迎大家使用 [chDB](https://github.com/chdb-io/chdb)，也感谢你在 GitHub 上给我们点一个 [Star](https://github.com/chdb-io/chdb) 支持我们。

在这里我要感谢 ClickHouse CTO @[Alexey](https://github.com/alexey-milovidov) 和产品负责人 @[Tanya](https://twitter.com/tbragin) 的支持与鼓励。没有你们的帮助，就不会有今天的 chDB！

目前 chdb.io 有 10 个项目，每个人都是 ClickHouse 的忠实粉丝。我们是一群「用爱发电」的 hacker！我们的目标是打造世界上最强大、最高性能的嵌入式数据库！

## 总结

- **「嵌入式」的难点在边界，不在引擎**。查询引擎已经写好了 14 年，真正要解决的是进程边界（不要起子进程）和内存边界（不要来回拷贝）。
- **零拷贝靠的是 `WriteBufferFromVector` + `memoryview` 这一对组合**，再配 Pybind11 让 vector 的生命周期跟着 Python 对象走，三者缺一不可。
- **共享库里的 malloc 是个陷阱**。`@plt` 会让本该走 jemalloc 的分配落到 Python 自带的 libc 上，`-Wl,-wrap,malloc` 只能解决一半问题。
- **glibc 的遗留 API 会打破「谁分配谁释放」**。`getcwd()` 这类函数会返回 glibc malloc 的内存，用 `je_free` 释放必然崩溃——这是需要用 arena 查询在运行时判定的，而不能靠静态分析。
- **上游优先的收益是复利**。为 jemalloc 提的 `arenas.lookup` 可用性补丁被合并后，chDB 的内存占用降了一半，同时作者也成了上游贡献者。
- **一个 issue 可以改变项目走向**。去掉 AVX2 依赖这个建议直接让 chDB 跑进了 Lambda 与 fly.io，并催生了 Golang / NodeJS / Rust 三条绑定线。
