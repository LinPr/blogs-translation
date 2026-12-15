# 发布 chDB 4：写 Pandas，跑 ClickHouse，现已登陆 Hex

> 原文标题：Announcing chDB 4: write Pandas, run ClickHouse, now on Hex
> 原文链接：https://clickhouse.com/blog/chdb.4-0-pandas-hex
> 发布日期：2026-03-11
> 原文作者：Ryadh Dahimene and Auxten Wang

---

## 核心要点

- **chDB 4** 引入 **Data Store**：直接写 Pandas 风格的代码，执行时编译成 ClickHouse SQL 跑在 chDB 引擎上，API 无新增，`import chdb.datastore as pd` 一行即可迁移。
- 架构分**四层**：Pandas 风格 API → `LazyOp` 操作链 → `QueryPlanner` 分段 → 分派到 chDB 或 Pandas 引擎执行，执行推迟到 `print()`、`len()`、`.columns` 这类自然触发点。
- 惰性执行让**谓词下推、列裁剪、LIMIT 传播**都自动生效：示例中「filter → sort → head(100)」整条流水线编译成一条 ClickHouse 查询，中途不进入 Pandas 内存。
- ClickHouse 与 Pandas 之间走**零序列化的 `memoryview` 缓冲区交换**，数值型与定宽列不复制；变长字符串因内部表示不同仍有转换开销。
- ClickHouse 处理不了的 Pandas 操作（如 `.str.title()`）会被**自动切段回退**到 Pandas 引擎执行，再用 ClickHouse 的 `Python()` 表函数接回流水线——不写一行胶水代码。
- 默认**保持源行序**（内部 row-ID 跟踪），可用 `config.set_execution_mode("performance")` 换取更高并行度；已知语义差异只剩三处：`NaN` vs `NULL`、字符串按字节序排序、整数溢出行为。`chDB >= 4.0.0` 起可用，Hex 中已预装。

## 导读

数据分析师长期分成两派：想事情用 SQL 的，和想事情用函数链的。SQL 有几十年编译器级优化，Pandas 则是数据科学的通用语——尤其在 Hex、Jupyter 这类 notebook 环境里，几乎所有人和他们的 LLM 都只会写 Pandas。chDB 4 的 Data Store 想把这道选择题取消掉：你继续写 Pandas，但执行落在 ClickHouse 引擎上。本文讲清四层架构怎么把 Pandas 调用翻译成 SQL、为什么惰性执行能带来数量级的差别、跨引擎边界的数据交换为什么几乎免费，以及兼容性上真正会咬人的几个边界（行序、`NaN`、字符串排序）。读完你能判断自己的 notebook 工作流是否值得换这一行 import，也知道什么时候该退回 Pandas 语义优先。

---

今天，我们与 Hex 一同发布 chDB 4。在 Hex 中，chDB 4 作为原生集成提供，并带来全新的、Pandas 风格的 **Data Store** API。如果你在 Hex notebook 里工作，可以立刻开始使用 chDB 4——无需本地安装，无需管理任何基础设施。写 Pandas，跑 ClickHouse，从 Hex 直接交付。

数据从业者长期被分成两个阵营：用 SQL 思考的人，和用函数链思考的人。SQL 背后有数十年的编译器级优化——向量化 SIMD 执行、JIT 编译、逻辑与物理执行计划优化——这些都在 ClickHouse 这类引擎里被反复验证过。另一方面，Pandas 已经成为数据科学的通用语，深深嵌入 Hex、Jupyter Notebook 生态这类 notebook 环境，以及数百万数据科学家的肌肉记忆。

**如果你不必二选一呢？**

chDB 是一个由 ClickHouse 驱动的进程内 OLAP SQL 引擎。有了 chDB，你可以在自己的应用里嵌入一个强大的 SQL 引擎，而不必安装服务端。

**chDB 4 引入 Data Store**——一个新组件，让你写熟悉的 Pandas 代码，却把它执行在 ClickHouse 引擎上。没有新 API 要学。不需要手工做 SQL 翻译。就是你（和你的 LLM）早就会写的那些 Pandas 代码，跑在世界上最快的分析引擎之一上。

> 💡 **译注**：这里的关键不是"多了一个 Pandas 兼容层"，而是把执行位置从 CPython 解释器挪进了列式引擎。Pandas 的算子大多逐行/逐块在解释器里跑，Python 的对象开销和 GIL 决定了它的天花板；而同样的语义交给 ClickHouse，拿到的是向量化 + 多线程 + 列裁剪。所谓"写 Pandas 跑 ClickHouse"，本质是保住 API 不变、换掉执行器——这也是为什么迁移成本能压缩到一行 import。

## 立即执行（eager execution）的问题 {#the-problem-with-eager-execution}

考虑一个典型的 Pandas 工作流：

```python
import pandas as pd

df = pd.read_parquet("users.parquet")
df = df[df["age"] > 30]
df = df.sort_values("salary", ascending=False)
df = df.head(100)
```

看起来足够简单。但实际在底层发生的是：

1. **整个 Parquet 文件被载入内存**——取决于数据类型和压缩率，内存中的表示可能显著大于压缩后的磁盘体积。对高度压缩、字符串密集的数据，膨胀可达 4 倍甚至更多；对稠密的数值列，则更接近 1.5–2 倍。
2. 施加一次全表过滤，产生第二份副本。
3. 执行一次全量排序。
4. 最后只保留 100 行。

Pandas 会独立且立即执行每一步，对整条流水线没有全局视角。虽然 `pd.read_parquet()` 确实支持 `filters` 参数做行组级谓词下推（通过 PyArrow），也支持 `columns` 参数做列裁剪，但这些优化需要用户在读取时显式指定——它们不会从下游操作中被推断出来。像上面这样的链式流水线无法自动享受到它们。每一个中间步骤都会在内存里物化一个新的 DataFrame。

![](https://clickhouse.com/uploads/chdb4_mar2026_image4_8ad20b9096.png)

这在笔记本上处理小数据集没问题。但在生产级特征工程流水线里会迅速崩掉：数据科学家在小样本上做原型，然后交给工程师，而工程师必须重写一切才能处理全量数据——过程中往往还会在研究环境与生产环境之间引入微妙的不一致。

## Data Store 如何工作 {#how-data-store-works}

Data Store 构建在一个四层架构上，把 Pandas 风格的代码转成优化后的 ClickHouse 执行：

![](https://clickhouse.com/uploads/chdb4_mar2026_image2_c28abbd8af.png)

最上层，**第 1 层**提供熟悉的 Pandas API——`ds['col'] > 25`、`ds.filter(...)`、`ds.groupby('cat').sum()`。每次调用返回一个惰性对象，而不是立即执行。

**第 2 层**把这些操作记录成一串 `LazyOp` 对象——filter、select、assign、apply 等等——完全不触碰任何数据。

**第 3 层**等待一个自然触发点，比如 `print()`、`len()` 或 `.columns`，然后把操作链交给 `QueryPlanner`；后者还负责决定如何把流水线切成若干段，并把每一段路由到合适的引擎。

最后，**第 4 层**执行计划：每一段要么跑在 chDB（ClickHouse）引擎上，要么跑在 Pandas 引擎上，缓存的 DataFrame 通过 Python 的 `memoryview` 在两者之间流动，以最小化数据拷贝。

{{< figure src="/images/posts/clickhouse/blog-0170-chdb.4-0-pandas-hex/01-flow.svg" caption="Data Store 的四层执行模型：Pandas 风格 API 先把调用记成 LazyOp 链，到自然触发点才由 QueryPlanner 切段并分派给 chDB 或 Pandas 引擎，段间用 memoryview 零拷贝交接。" >}}

让我们看看实际效果。

### 惰性执行 {#lazy-execution}

Data Store 不会立即执行每个操作，而是把你 Pandas 风格的操作记录成一条惰性流水线，只在你真正需要结果时执行：

```python
from chdb import DataStore

ds = DataStore.from_file("users.parquet")
ds = ds[ds["age"] > 30]
ds = ds.sort_values("salary", ascending=False)
ds = ds.head(100)

# 此时还没有任何执行发生。
# 执行发生在这里——编译成优化后的 SQL，跑在 ClickHouse 上：
print(ds)
```

在执行时刻，整条流水线被编译成 ClickHouse SQL，并带上**谓词下推**、**列裁剪**、**LIMIT 传播**等优化。随后 ClickHouse 引擎用它的向量化、多线程执行管线处理这条查询——就是支撑超大规模分析负载的那个引擎。

想在它真正执行前看看会发生什么？用 `explain()`：

```python
print(ds.explain())
```

```shell
================================================================================
Execution Plan
================================================================================

 [1] 📊 File: users.parquet

Operations:
────────────────────────────────────────
 [2] 🚀 [chDB] WHERE: age > 30
 [3] 🚀 [chDB] ORDER BY: salary DESC
 [4] 🚀 [chDB] LIMIT: 100
```

每个操作都被路由到 ClickHouse 引擎。在得到最终结果之前，没有任何数据被拷贝进 Pandas。

## 低开销的 DataFrame 交换 {#low-overhead-dataframe-exchange}

![](https://clickhouse.com/uploads/chdb4_mar2026_image5_e9306bbcbb.png)

chDB 4 的关键工程成就之一是 ClickHouse 与 Pandas 之间**低开销的数据交换**。chDB 直接读写 Pandas DataFrame 结构，没有序列化与反序列化的开销。通过绕开传统的"序列化—反序列化"循环，chDB 把 ClickHouse 的内部内存缓冲区直接暴露给 Pandas，从而在处理数值列和定宽列时避免整份数据拷贝。至于字符串这类变长数据，由于 ClickHouse 与 Pandas 的内部表示不同，一部分转换开销无法避免。

对数值密集的分析负载这一常见情形来说，这意味着跨 ClickHouse 与 Pandas 边界的成本实际上是常数，与数据规模无关。这不仅对最终结果重要，对下一节要讲的分段执行模型更是关键。

### 分段执行：无缝回退到 Pandas {#segment-execution-seamless-pandas-fallback}

ClickHouse 支持 300 多个内置函数，但 Pandas 有自己庞大的操作生态——自定义 accessor、字符串方法、用户自定义变换。当你用的 Pandas 函数在 ClickHouse 里没有对应实现时会怎样？

这正是架构图里**第 4 层**的职责。查询规划器会分析你的流水线，在 ClickHouse 处理不了的操作处切分成多段，并自动把每一段路由到正确的引擎：

```python
ds = DataStore.from_file("data.parquet")
ds = ds[ds["age"] > 25]                    # → chDB 段
ds["name_upper"] = ds["name"].str.title()   # → Pandas 段（str.title）
ds = ds.sort_values("age")                  # → chDB 段

print(ds.explain())
```

```shell
Segment 1 [chDB] (from source): WHERE age > 25
Segment 2 [Pandas]: Assign name_upper = name.str.title()
Segment 3 [chDB] (via Python() table function): ORDER BY age
```

流水线被自动切成三段：

1. **chDB** 读取 Parquet 文件并施加过滤。
2. 结果（通过 `memoryview`）传给 **Pandas** 执行 `.str.title()`。
3. 结果再传回 **chDB**，通过 ClickHouse 的 `Python()` 表函数做排序。

得益于缓冲区协议，引擎之间的每次切换开销都极小。你在能用的地方拿到 ClickHouse 性能，在其他地方保住 Pandas 兼容性——而且不用写一行胶水代码。

**关于优化边界的提示：** 当 Pandas 段处在流水线中间时，ClickHouse 查询优化器无法看穿它。这意味着 Pandas 操作之后的段（比如上面的 Segment 3）操作的是内存中的中间结果而不是原始数据源，无法享受 Parquet 行组跳过这类源级优化。为了最佳性能，尽量把纯 Pandas 操作放到流水线的靠后位置。

## 统一的数据源 {#unified-data-sources}

因为 Data Store 坐落在 ClickHouse 引擎之上，它继承了 ClickHouse 广泛的数据源支持。你可以处理本地文件、对象存储或远程数据库中的数据——全部通过同一套 Pandas 风格 API：

```python
# 本地 Parquet
ds = DataStore.from_file("events.parquet")

# 远程 S3
ds = DataStore.uri("s3://bucket/path/to/data.parquet")

# 查询 PostgreSQL 表
ds = DataStore.from_sql("SELECT * FROM users", engine="postgresql://...")

# 甚至可以在 SQL 里混合多种数据源
ds = DataStore.from_sql("""
    SELECT u.name, e.event_type, e.timestamp
    FROM file('users.parquet') u
    JOIN postgresql('host:5432', 'db', 'events', 'user', 'pass') e
    ON u.id = e.user_id
""")
```

这对机器学习的**特征工程**尤其有用。你不必再写 ETL 脚本把多个系统的数据合成一个 DataFrame，而是声明式地定义流水线，让 ClickHouse 优化执行——很像物化视图，但带着 Pandas 的人体工学。

## 面向交互式工作流的智能缓存 {#smart-caching-for-interactive-workflows}

在 Hex 这类 notebook 环境里，数据科学家常常在代码中到处撒 `print()` 来检查中间结果。在惰性执行引擎里，每个 `print()` 都会触发执行。如果没有缓存，下面这样的代码会把上游流水线执行两次：

```python
ds = DataStore.from_file("data.parquet")
ds = ds[ds["value"] > 100]

print(ds)  # 触发执行

ds = ds.sort_values("value")
print(ds)  # 没有缓存的话，会重新执行一遍过滤
```

Data Store 内置**自动缓存机制**，透明地存储中间结果。第一次 `print()` 之后，过滤后的结果被缓存。当你继续在同一条流水线上构建时，缓存会被复用。当流水线变化或数据源被修改时，缓存自动失效——不需要手工调用 `cache()`。

## Hex 上的 chDB 4 {#chdb-4-on-hex}

[Hex](https://hex.tech/) 是一个 AI 分析平台，把深度分析、对话式自助服务和临时探索统一在一个体验里——并由 agent 增强。借助 [Context Studio](https://hex.tech/product/context-studio/) 观察 agent、累积上下文，让它们随时间变得更好，你就能放心地把 agent 带进生产。

Hex 的 agent 与 ClickHouse 引擎本来就是天然的一对，我们很高兴通过强化一个核心工作流来[加深这段合作](https://hex.tech/blog/announcing-clickhouse-partnership/)。Hex 用户本来就用 Pandas 做数据探索与变换，有了 chDB 4，他们已有的代码变得更快，而写法完全不用变。它在 Hex 中预装，并提供一键选项安全地连接你的 ClickHouse 实例。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/CHDB_Loop_No_Zoom_6542322aab.mp4" type="video/mp4" />
</video>

### 实践中是什么样子 {#what-this-looks-like-in-practice}

在 Hex notebook 里，工作流与上面那些示例完全一致。新建一个 Python cell，针对 Data Store 写标准的 Pandas 代码：

![](https://clickhouse.com/uploads/chdb4_mar2026_image3_38735548be.png)

结果在 Hex 的交互式表格视图中渲染，从那里你可以把它接进 Hex 内置的图表、喂给 Hex App 给干系人看，或者在下一个 cell 里继续变换。

Hex 那种交互式、逐 cell 的工作流与 Data Store 的惰性执行模型天然对应：每个 cell 都在构建流水线，执行被推迟到你访问结果时。惰性执行加上智能缓存意味着，重跑 cell 或在分析上迭代不会不必要地重扫源数据。

### 为什么是 Hex + chDB {#why-hex-chdb}

对已经在用 Hex 的数据团队来说，chDB 4 解决了一个常见摩擦点：Pandas 表达力很好但撑不住规模。在此之前，选项是改写成 SQL、迁到 Spark，或者接受大数据集上 cell 执行很慢。chDB 4 消除了这个取舍。你写 Pythonic 的函数链逻辑，重活交给 ClickHouse 引擎。

对正在评估 Hex 的团队来说，chDB 4 给了又一个采用理由：一个 notebook 环境，Pandas 代码以分析数据库的速度运行，且没有运维负担。

## Pandas 兼容性：把细节做对 {#pandas-compatibility-getting-the-details-right}

让一个由 ClickHouse 支撑的引擎表现得像 Pandas，比听起来更难。一个特别有意思的挑战是**行序**。

ClickHouse 是高度并行的引擎。当你读取一个文件时，多个线程同时处理不同的数据块。没有显式 `ORDER BY` 时，结果顺序是不确定的——哪个线程先完成，它的行就先出现。这对数据库是预期行为，但 Pandas 用户期待 `df.head(10)` 永远返回源数据的**前** 10 行。

Data Store 默认通过内部 row-ID 跟踪保持源顺序，确保 Pandas 风格的操作产出完全一致的结果，不受 ClickHouse 并行执行的影响。对更看重吞吐而非顺序保证的用户，提供了 **Performance 模式**：

```python
from chdb.datastore import config

config.set_execution_mode("performance")  # 为速度放弃顺序保持
```

这让你用严格的 Pandas 兼容性换取更高的并行度——在你自己显式控制顺序的生产流水线里很有用。

### 行为兼容性与已知差异 {#behavioral-compatibility-and-known-differences}

Data Store 追求与 Pandas 的高度行为兼容。每个 Data Store 操作都与等价的 Pandas 操作做镜像对比，比较结果——列名、数据值、数据类型和行序。话虽如此，ClickHouse 与 Pandas 语义之间有些边角差异值得留意：

* **NaN vs NULL**：Pandas 用 `NaN` 表示缺失的浮点值，而 ClickHouse 区分 `NaN` 与 `NULL`。Data Store 尽可能做归一化，但在区分两者的操作里仍可能出现细微差别。
* **字符串排序**：ClickHouse 按字节序（实际上就是 UTF-8 顺序）排序字符串，在某些边角情形下可能与 Pandas 默认的 locale 敏感排序不同。
* **整数溢出**：ClickHouse 在整数溢出时静默回绕，Pandas（NumPy 后端）也会回绕，但配合可空整数类型时行为可能不同。

对绝大多数数据科学工作流来说，这些差异是不可见的。完整的已知差异与变通方案清单见 [Pandas Differences Guide](https://clickhouse.com/docs/chdb/guides/pandas-differences)。如果你遇到清单之外的边角情况，请提 issue——我们在积极补齐剩下的缺口。

## 为 AI 辅助开发而设计 {#built-for-ai-assisted-development}

一个常被低估的优势是 Pandas 兼容性与现代 LLM 的无缝结合。因为 Pandas 作为数据科学的支柱已有十多年，像 Claude 这样的模型是专家级的 Pandas 程序员。它们能以很高的可靠性生成地道的复杂数据流水线。

有了 Data Store，所有这些生成的代码自动跑在 ClickHouse 上。你的 AI 编程助手不需要学新 API——它写它早就会的 Pandas 代码，chDB 负责优化。在 Hex 里，AI 辅助代码生成已经内建于 notebook 体验，这就形成了一个特别有力的循环：让 AI 搭一条流水线，它就以 ClickHouse 的速度运行，且零手工优化。

> 💡 **译注**：这一节其实是整个设计里最"反直觉但最划算"的部分。Pandas 兼容性带来的不只是人类迁移成本低，更重要的是**训练数据里已经存在的海量 Pandas 语料可以直接复用为提示词**。假如 chDB 4 设计的是一套全新 API，模型必须重新学、用户必须重新教，两边都付出成本；而保留 Pandas 语义等于把 LLM 的既有能力免费借过来，这也是官方把"AI 辅助"单列一节的真实原因。

## 展望：Python 自由线程与原生 UDF {#looking-ahead-python-free-threading-and-native-udfs}

分段执行模型今天已经很好用，但跨越引擎边界——即便开销极小——仍然意味着 ClickHouse 查询优化器看不穿 Pandas 操作。我们在密切关注 Python 自由线程模式（no-GIL）的发展。Python 3.14 正式支持自由线程构建（通过 PEP 779），它移除了全局解释器锁，让 Python 具备真正的多线程执行能力。

这打开了新的可能性：未来我们可以探索把 Python 函数注册为 ClickHouse UDF，让它们在向量化流水线内部执行，而不被 GIL 强制单线程串行化。要做到这一点，需要远超"移除 GIL"的大量集成工作——包括安全的 FFI 边界、内存管理协调、以及线程安全的 Python 对象访问——但 no-GIL 这个关键前置条件现在已经到位。

长期愿景是让整条流水线都留在 ClickHouse 的执行引擎里，即便使用了 Python 定义的变换——把 Python 的表达力与 ClickHouse 并行执行的完整能力结合起来。

## 开始使用 {#get-started}

```bash
pip install --upgrade chdb>=4.0.0
```

```python
import chdb.datastore as pd

df = pd.DataFrame({"name": ["Alice", "Bob", "Charlie"], "age": [25, 30, 35]})
result = df[df["age"] > 25].sort_values("name")

print(result)
```

如果你已经有 Pandas 代码，迁移只是改一处 import——把 `import pandas as pd` 换成 `import chdb.datastore as pd`，你现有的流水线就跑在 ClickHouse 上了。

你可以在 Hex 上按照[这个教程](https://app.hex.tech/partnerships/app/chDB-Tutorial-032XsQ4qoKtlXxcw49joav/latest)开始，并通过下面的链接享受延长试用：[https://app.hex.tech/signup/clickhouse-30](https://app.hex.tech/signup/clickhouse-30)

---

*chDB 是一个由 ClickHouse 驱动的进程内 SQL OLAP 引擎。它直接运行在你的 Python 进程里，没有服务端，没有网络开销，没有安装配置——只需 `import chdb`。*

---

## 总结

- **`chdb.datastore` 不是另一个 DataFrame 实现，而是执行器的替换**：API 表面仍是 Pandas，实际执行交给 ClickHouse，因此迁移成本是"改一行 import"，而不是重写流水线。
- **收益来自惰性执行，不来自语法糖**：把 `filter → sort → head` 攒成一条查询后，谓词下推、列裁剪、LIMIT 传播才能跨步骤生效；立即执行的 Pandas 只能一步步物化中间结果。
- **分段回退是可用性的关键**：ClickHouse 有 300+ 内置函数，但 Pandas 生态远大于此。能在 ClickHouse 跑的就跑，跑不了的切回 Pandas，再用 `Python()` 表函数接回来——这是"能覆盖真实代码"和"只覆盖 demo"的分界线。
- **注意优化边界**：流水线中间夹一段 Pandas，后面的段就只能操作内存中的中间结果，拿不到 Parquet 行组跳过这类源级优化。把纯 Pandas 操作尽量往后放。
- **两个必须主动决策的开关**：行序默认保真（成本是并行度），`performance` 模式反过来；`NaN`/`NULL`、字符串排序、整数溢出三处语义差异在上线前要用 `Pandas Differences Guide` 逐项核对。
- **AI 场景是隐藏红利**：LLM 已有大量 Pandas 训练语料，保留 Pandas 语义意味着生成的代码可以直接跑在被优化过的引擎上，不需要模型重新学一套 API。
