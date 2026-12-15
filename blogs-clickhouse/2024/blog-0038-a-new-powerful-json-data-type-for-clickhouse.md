# 我们如何为 ClickHouse 打造一个强大的新 JSON 数据类型

> 原文标题：How we built a new powerful JSON data type for ClickHouse
> 原文链接：https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse
> 发布日期：2024-10-22

---

## 核心要点

- ClickHouse 在 **24.8 版本**把新 `JSON` 类型以实验特性发布，目标是取代已废弃的 `Object('json')`，同时解决四个难点：真列式存储、不合并类型、避免列文件雪崩、稠密存储。
- 新类型是两个可独立使用的构件叠出来的：**24.1 引入的 `Variant`** 与 **24.5 引入的 `Dynamic`**；`Variant` 的判别值 255 保留给 `NULL`，因此至多支持 **255** 种具体类型。
- `JSON` 声明支持三个关键参数：`max_dynamic_paths` 默认 **1024**、`max_dynamic_types` 默认 **32**（取值 0–254），以及 `SKIP` / `SKIP REGEXP` 解析期跳过路径。
- 超出限额的路径不会丢，而是落进共享数据区，每条记录是 `<二进制编码类型><二进制值>` 拼成的 `String`；共享数据区目前只为前 **10000** 条路径保存非空统计。
- 路径读取语法有两套：`C.a.b` 读字面值，`C.^a` 读整个子对象（返回 `JSON` 类型），`C.a.d.:Int64` 读 `Dynamic` 子列里的指定类型；点号语法不读嵌套对象是出于性能取舍。
- 判别列有两种序列化格式，当一个 granule（默认 **8192** 行）内判别值全相同时只写 **3** 个值而不是 8192 个，由 `use_compact_variant_discriminators_serialization` 控制（默认开启）。

## 导读

JSON 是现代数据系统里的通用语，但要在列式数据库里高效支持它并不容易。这篇是 ClickHouse 官方对实现思路的一手复盘，回答的是「为什么不能简单地把 JSON 塞进一个 String 列再解析」。作者按四条挑战组织：真列式存储、路径上类型会变、唯一 key 太多会让磁盘列文件爆炸、稀疏路径的稠密存储。有意思的是，解法不是直接写一个 JSON 类型，而是先造 `Variant` 和 `Dynamic` 两个通用构件，再把它们组合成 `JSON`——这也顺带为 XML、YAML 之类的半结构化类型铺了路。读完你能理解磁盘上那些 `.bin` 文件各自负责什么、三个限额参数分别挡住哪种爆炸，以及为什么读嵌套对象要用 `^` 而不能用点号。

## 引言

[JSON](https://www.json.org/json-en.html) 已经成为现代数据系统中处理半结构化和非结构化数据的通用语。无论是在日志与[可观测性](https://clickhouse.com/blog/the-state-of-sql-based-observability)场景、实时数据流、移动应用存储，还是机器学习流水线里，JSON 灵活的结构都让它成为在分布式系统之间捕获和传输数据的首选格式。

在 ClickHouse，我们很早就[意识到](https://github.com/ClickHouse/ClickHouse/issues/23516)无缝支持 JSON 的重要性。但 JSON 看似简单，要在规模上有效利用它却会带来独特的挑战，下面简要说明。

### 挑战 1：真正的列式存储

ClickHouse [是](https://benchmark.clickhouse.com/)市场上[最快](https://www.vldb.org/pvldb/vol17/p3731-schulze.pdf)的分析型数据库之一。这样的性能水平只有靠正确的数据「朝向」才能达到。ClickHouse 是一个[真正的](https://clickhouse.com/docs/en/about-us/distinctive-features#true-column-oriented-database-management-system)[列式数据库](https://clickhouse.com/engineering-resources/what-is-columnar-database)，它把表以一组列数据文件的形式存储在磁盘上。这带来了最优的[压缩](https://clickhouse.com/docs/en/data-compression/compression-in-clickhouse)，以及在硬件上高效、极快的[向量化](https://clickhouse.com/docs/en/development/architecture)列操作，比如过滤或[聚合](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations)。

要让 JSON 数据获得同等水平的性能，我们必须为 JSON 实现[真正的](https://clickhouse.com/docs/en/about-us/distinctive-features#true-column-oriented-database-management-system)列式存储，让 JSON 路径能像数值等所有其他列类型一样被高效地压缩和处理（例如以向量化方式过滤与聚合）。

因此，我们不想盲目地把 JSON 文档倒进一个 String 列（之后再[解析](https://clickhouse.com/docs/en/sql-reference/functions/json-functions))，就像下图示意的那样：

![JSON-01.png](https://clickhouse.com/uploads/JSON_01_1b40b01231.png)

我们希望把每个唯一 JSON 路径的值以真正的列式方式存储：

![JSON-02.png](https://clickhouse.com/uploads/JSON_02_c5811c3a53.png)

### 挑战 2：数据动态变化，且不做类型统一

如果能把 JSON 路径以真正的列式方式存储，下一个挑战是 JSON 允许同一个 JSON 路径下的值有不同的数据类型。对 ClickHouse 来说，这些不同的数据类型可能互不兼容，而且事先无法得知。此外，我们还必须找到办法保留所有数据类型，而不是把它们统一成最小公共类型。举例来说，如果同一个 JSON 路径 `a` 下有两个整数和一个浮点数，我们不希望把这三个值都按浮点存到磁盘上，就像下图这样：

![JSON-03.png](https://clickhouse.com/uploads/JSON_03_d34ab653ae.png)

这样做既无法保持混合类型数据的完整性，也无法支持更复杂的场景，比如同一个路径 `a` 下接下来存的值是一个数组：

![JSON-04.png](https://clickhouse.com/uploads/JSON_04_85b5392a1b.png)

### 挑战 3：防止磁盘上列数据文件雪崩

以真正的列式方式存储 JSON 路径对数据压缩和向量化处理都有好处。然而，在唯一 JSON key 数量很多的情况下，盲目地为每一个新的唯一 JSON 路径创建一个新的列文件，最终会导致磁盘上列文件数量雪崩：

![JSON-05.png](https://clickhouse.com/uploads/JSON_05_8c3f9a39b4.png)

这会带来性能问题，因为它需要大量[文件描述符](https://en.wikipedia.org/wiki/File_descriptor)（每个都要占用内存），并且由于要处理的文件太多，还会影响 merge 的性能。因此，我们必须对列的创建引入限制。这样才能让 JSON 存储有效扩展，确保在 PB 级数据集上做高性能分析。

### 挑战 4：稠密存储

在唯一但稀疏的 JSON key 数量很多的场景下，我们希望避免为那些在某个 JSON 路径上没有真实值的行冗余地存储（并处理）NULL 或默认值，如下图所示：

![JSON-06.png](https://clickhouse.com/uploads/JSON_06_81504bcb8e.png)

我们要的是把每个唯一 JSON 路径的值以稠密、无冗余的方式存储。这同样让 JSON 存储能够扩展到 PB 数据集上的高性能分析。

### 我们全新且显著增强的 JSON 数据类型

我们很高兴推出全新且显著增强的 [JSON 数据类型](https://clickhouse.com/docs/en/sql-reference/data-types/newjson)。它是专门为高性能处理 JSON 数据而打造的，避开了传统实现经常遇到的瓶颈。

在这第一篇里，我们会深入讲这个特性是如何构建的——它解决了上面提到的所有挑战（以及[过去的限制](https://github.com/ClickHouse/ClickHouse/issues/54864)），同时向你展示为什么我们的实现是建立在列式存储之上的最佳 JSON 实现，它支持：

* **动态变化的数据**：允许同一个 JSON 路径下的值拥有不同的数据类型（可能互不兼容、事先未知），而不统一成最小公共类型，从而保持混合类型数据的完整性。

* **高性能与稠密的真列式存储**：把任意写入的 JSON key 路径作为原生、稠密的子列来存储和读取，实现高数据压缩，并保持经典类型上看到的查询性能。

* **可扩展性**：允许限制单独存储的子列数量，让 JSON 存储能扩展到 PB 数据集上的高性能分析。

* **可调优**：允许为 JSON 解析提供提示（为 JSON 路径指定显式类型、指定解析时应跳过的路径等）。

本文余下部分会先讲我们如何构建两个基础构件，它们的应用范围超出了 JSON 本身，然后再讲如何用它们做出新的 JSON 类型。

## 构件 1 - Variant 类型

[Variant 数据类型](https://clickhouse.com/docs/en/sql-reference/data-types/variant)是实现新 JSON 数据类型的第一个构件。它被设计成一个完全独立的特性，[可以在 JSON 之外使用](https://clickhouse.com/blog/clickhouse-release-24-01#variant-type)，能高效地在同一个表列里存储（并读取）具有不同数据类型的值，而不做任何到最小公共类型的统一。这解决了我们的[第一个](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-1-true-column-oriented-storage)和[第二个](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-2-dynamically-changing-data-without-type-unification)挑战。

### ClickHouse 中的传统数据存储

在引入新的 Variant 数据类型之前，ClickHouse 表的所有列都有固定类型，所有插入的值要么必须符合目标列的数据类型，要么被隐式转换成所需类型。

为了更好地理解 Variant 类型的工作方式，下面这张图先展示 ClickHouse 传统上如何在磁盘上存储一张 [MergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family) 家族、列类型固定的表的数据（按[数据 part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)）：

![JSON-07.png](https://clickhouse.com/uploads/JSON_07_c5da8ca64b.png)

用于复现上图示例表的 SQL 代码在[这里](https://gist.github.com/tom-clickhouse/558b82bb6e7dbb00dbbf0f669012b64a)。注意我们给每一列都标注了数据类型，例如列 `C1` 的类型是 `Int64`。由于 ClickHouse 是[列式数据库](https://clickhouse.com/docs/en/faq/general/columnar-database)，每个表列的值都存储在磁盘上单独的（高度[压缩](https://clickhouse.com/docs/en/data-compression/compression-in-clickhouse)的）列文件里。因为列 `C2` 是 [Nullable](https://clickhouse.com/docs/en/sql-reference/data-types/nullable)，ClickHouse 在存放值的普通列文件之外，[还会使用](https://clickhouse.com/docs/en/sql-reference/data-types/nullable#storage-features)一个单独的 NULL 掩码文件，用来区分 NULL 与空（默认）值。对于表列 `C3`，上图展示了 ClickHouse 如何原生支持存储 [Array](https://clickhouse.com/docs/en/sql-reference/data-types/array)：它在磁盘上用一个单独的文件存放每一行中每个数组的长度。这些长度值用来计算访问数据文件中数组元素所需的偏移量。

### 为动态变化的数据扩展存储

有了新的 Variant 数据类型，我们可以把上表中所有列的所有值都存进同一个列里。下一张图（可以点击放大）示意了这样一个列是如何工作的，以及它如何在 ClickHouse 磁盘上的列式存储之上实现（按数据 part）：

<a href="/uploads/JSON_08_c04e3510ad.png" target="_blank"><img src="/uploads/JSON_08_c04e3510ad.png"/></a>

[这里](https://gist.github.com/tom-clickhouse/c4f3da235843252b7b5c38472bdeba5d)是重建上图示例表的 SQL 代码。我们给 ClickHouse 表列 `C` 标注了它的 Variant 类型，[指定](https://clickhouse.com/docs/en/sql-reference/data-types/variant) `C` 的值要存储整数、字符串和整数数组的混合。对于这样的列，ClickHouse 把所有具有相同具体数据类型的值存进单独的子列（类型变体列数据文件，它们本身看起来与[上一个](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#traditional-data-storage-in-clickhouse)例子里的列数据文件几乎一样）。例如所有整数值都存放在 `C.Int64.bin` 文件里，所有 String 值都存放在 `C.String.bin` 里，以此类推。

### 用于在子类型之间切换的判别列

为了知道 ClickHouse 表的每一行用的是哪个类型，ClickHouse 给每个数据类型分配一个判别值，并把这些判别值存进一个对应的额外（`UInt8`）列数据文件（上图中的 `C.variant_discr.bin`）。每个判别值是一个索引，指向一个存放已使用类型名的有序列表。判别值 255 保留给 `NULL`，这意味着按设计一个 Variant 最多可以有 255 种不同的具体类型。

注意我们不需要单独的 [NULL 掩码文件](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#traditional-data-storage-in-clickhouse)来区分 NULL 与默认值。

此外，判别值的序列化还有一种[特殊的紧凑形式](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#one-more-detail---compact-discriminator-serialization)（针对典型 JSON 场景做的优化）。

### 稠密的数据存储

各个类型变体列数据文件是稠密的。我们不把 `NULL` 值存进这些文件。在唯一但稀疏的 JSON key 数量很多的场景下，对于在某个 JSON 路径上没有真实值的行，我们不存默认值——就像上面[这张](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-4-dense-storage)图作为反例示意的那样。这解决了我们的[第四个](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-4-dense-storage)挑战。

由于类型变体是稠密存储的，我们还需要一个从判别列中的行到对应类型变体列数据文件中的行的映射。为此我们使用一个额外的 `UInt64` 偏移列（见上图中的 `offsets`），它只存在于内存中，不写盘（内存中的表示可以从判别列文件即时生成）。

举例来说，要取上图中 ClickHouse 表第 6 行的值，ClickHouse 检查判别列的第 6 行，确定包含所请求值的类型变体列数据文件是 `C.Int64.bin`。接着 ClickHouse 通过检查 `offsets` 文件的第 6 行（偏移量 2）得知所请求值在 `C.Int64.bin` 文件中的具体偏移。因此 ClickHouse 表第 6 行所请求的值是 44。

### Variant 类型的任意嵌套

Variant 列中嵌套类型的顺序无关紧要：`Variant(T1, T2)` = `Variant(T2, T1)`。此外，Variant 类型允许任意嵌套，例如你可以把 Variant 类型用作某个 Variant 类型内部的类型变体之一。我们用另一张图来演示（可以点击放大）：

<a href="/uploads/JSON_09_ceb9570915.png" target="_blank"><img src="/uploads/JSON_09_ceb9570915.png"/></a>

复现上图示例表的 SQL 代码可以在[这里](https://gist.github.com/tom-clickhouse/56b56271239eb2b7c9a8ca970f62611f)找到。这一次我们指定 Variant 列 `C` 用来存储整数、字符串，以及包含 Variant 值（整数与字符串的混合）的数组。上图示意了 ClickHouse 如何在数组列数据文件内部嵌套使用前面解释过的 Variant 存储方式，来实现嵌套的 Variant 类型。

### 把 Variant 的嵌套类型当子列读取

Variant 类型[支持](https://clickhouse.com/docs/en/sql-reference/data-types/variant#reading-variant-nested-types-as-subcolumns)用类型名作为子列，从 Variant 列中读取某个嵌套类型的值。例如，你可以用 `C.Int64` 语法从上表中读出 `C` 列 `Int64` 子列的所有整数值：

```
SELECT C.Int64
FROM test;

   ┌─C.Int64─┐
1. │      42 │
2. │    ᴺᵁᴸᴸ │
3. │    ᴺᵁᴸᴸ │
4. │      43 │
5. │    ᴺᵁᴸᴸ │
6. │    ᴺᵁᴸᴸ │
7. │      44 │
8. │    ᴺᵁᴸᴸ │
9. │    ᴺᵁᴸᴸ │
   └─────────┘
```

## 构件 2 - Dynamic 类型

在 Variant 类型之后，下一步是在它之上实现 [Dynamic](https://clickhouse.com/docs/en/sql-reference/data-types/dynamic) 类型。和 Variant 类型一样，Dynamic 类型也是作为独立特性实现的，[可以单独使用](https://clickhouse.com/blog/clickhouse-release-24-05#dynamic-data-type)，脱离 JSON 语境。

Dynamic 类型可以看作 Variant 类型的增强版，引入了两个关键的新特性：

1. 可以在单个表列中存储任意数据类型的值，而不需要事先知道并指定所有类型。

2. 可以限制存储为单独列数据文件的类型数量。这（[部分地](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#preventing-an-avalanche-of-column-files)）解决了我们的[第三个](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-3-prevention-of-avalanche-of-column-data-files-on-disk)挑战。

下面我们简要介绍这两个新特性。

### 不必指定子类型

下一张图（可以点击放大）展示了一张只有一个 Dynamic 列的 ClickHouse 表及其磁盘上的存储（按数据 part）：

<a href="/uploads/JSON_10_92f1907815.png" target="_blank"><img src="/uploads/JSON_10_92f1907815.png"/></a>

你可以用[这段](https://gist.github.com/tom-clickhouse/cba68ca35a5926d2145a186bec695d73) SQL 代码重建上图所描绘的表。我们可以往 Dynamic 列 `C` 里插入任意类型的值，而不需要像在 Variant 类型里那样事先指定类型。

在内部，Dynamic 列在磁盘上以与 Variant 列[相同](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#storage-extension-for-dynamically-changing-data)的方式存储数据，只是多了些关于该列所存类型的信息。上图显示，它与 Variant 列在存储上的区别仅在于多了一个 `C.dynamic_structure.bin` 文件，其中包含作为子列存储的类型列表信息，以及各类型变体列数据文件大小的统计。这些元数据用于子列读取和数据 part 合并。

### 防止列文件雪崩

Dynamic 类型还支持通过在类型声明中指定 `max_types` 参数，来限制存储为单独列数据文件的类型数量：`Dynamic(max_types=N)`，其中 0 &lt;= N &lt; 255。`max_types` 的默认值是 32。当达到这个限制后，其余所有类型都被存进一个具有特殊结构的列数据文件。下图展示了一个例子（可以点击放大）：

<a href="/uploads/JSON_11_c3698916bb.png" target="_blank"><img src="/uploads/JSON_11_c3698916bb.png"/></a>

生成上图示例表的 SQL 脚本在[这里](https://gist.github.com/tom-clickhouse/c30b287d0a4a514b1019fcbed1584467)。这次我们用一个 Dynamic 列 `C`，把 `max_types` 设为 3。

因此只有前三个使用到的类型被存进单独的列数据文件（这对压缩和分析查询很高效）。额外用到的类型的所有值（在上面的示例表中用绿色高亮标出）一起存进一个类型为 `String` 的列数据文件（`C.SharedVariant.bin`）。SharedVariant 的每一行包含一个字符串值，其内容是：&lt;[binary_encoded_data_type](https://clickhouse.com/docs/en/sql-reference/data-types/data-types-binary-encoding)>&lt;binary_value>。借助这种结构，我们可以在单个列里存储（并取回）不同类型的值。

### 把 Dynamic 的嵌套类型当子列读取

和 Variant 类型一样，Dynamic 类型[支持](https://clickhouse.com/docs/en/sql-reference/data-types/dynamic#reading-dynamic-nested-types-as-subcolumns)用类型名作为子列，从 Dynamic 列中读取某个嵌套类型的值：

```
SELECT C.Int64
FROM test;

   ┌─C.Int64─┐
1. │      42 │
2. │    ᴺᵁᴸᴸ │
3. │    ᴺᵁᴸᴸ │
4. │      43 │
5. │    ᴺᵁᴸᴸ │
6. │    ᴺᵁᴸᴸ │
7. │      44 │
8. │    ᴺᵁᴸᴸ │
9. │    ᴺᵁᴸᴸ │
   └─────────┘
```

## ClickHouse 的 JSON 类型：把一切串起来

在实现 Variant 和 Dynamic 类型之后，我们有了实现一个新的强大 JSON 类型所需的全部构件，它构建在 ClickHouse 的列式存储之上，克服了我们所有的[挑战](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#introduction)，并支持：

* **动态变化的数据**：允许同一个 JSON 路径下的值拥有不同的数据类型（可能互不兼容、事先未知），而不统一成最小公共类型，从而保持混合类型数据的完整性。

* **高性能与稠密的真列式存储**：把任意写入的 JSON key 路径作为原生、稠密的子列来存储和读取，实现高数据压缩，并保持经典类型上看到的查询性能。

* **可扩展性**：允许限制单独存储的子列数量，让 JSON 存储能扩展到 PB 数据集上的高性能分析。

* **可调优**：允许为 JSON 解析提供提示（为 JSON 路径指定显式类型、指定解析时应跳过的路径等）。

我们的新 [JSON 类型](https://clickhouse.com/docs/en/sql-reference/data-types/newjson)支持存储任意结构的 JSON 对象，并支持用 JSON 路径作为子列读取其中每一个值。

### JSON 类型声明

新类型在声明中有若干可选参数和提示：

```
<column_name> JSON(
  max_dynamic_paths=N,
  max_dynamic_types=M,
  some.path TypeName,
  SKIP path.to.skip,
  SKIP REGEXP 'paths_regexp')
```

其中：

* `max_dynamic_paths`（默认值 `1024`）指定有多少条 JSON key 路径被单独作为子列存储。超过这个限制后，其余所有路径都会被一起存进一个具有特殊结构的子列。

* `max_dynamic_types`（默认值 `32`）取值在 `0` 到 `254` 之间，指定对于类型为 `Dynamic` 的单个 JSON key 路径列，有多少种不同的数据类型被存成单独的列数据文件。超过这个限制后，所有新类型都会被一起存进一个具有特殊结构的列数据文件。

* `some.path TypeName` 是针对某个特定 JSON 路径的类型提示。这类路径总是以指定类型作为子列存储，从而提供性能保证。

* `SKIP path.to.skip` 是针对某个特定 JSON 路径的提示，表示在 JSON 解析时应跳过它。这类路径永远不会被存进 JSON 列。如果指定的路径是一个嵌套 JSON 对象，整个嵌套对象都会被跳过。

* `SKIP REGEXP 'path_regexp'` 是一个带正则表达式的提示，用于在 JSON 解析时跳过路径。所有匹配该正则表达式的路径永远不会被存进 JSON 列。

### 真正的列式 JSON 存储

下图（可以点击放大）展示了一张只有一个 JSON 列的 ClickHouse 表，以及该列的 JSON 数据如何在 ClickHouse 磁盘上的列式存储之上高效实现（按数据 part）：

<a href="/uploads/JSON_12_f4326293fb.png" target="_blank"><img src="/uploads/JSON_12_f4326293fb.png"/></a>

用[这段](https://gist.github.com/tom-clickhouse/c52ab757aca15723427032f305c73656) SQL 代码重建上图所描绘的表。示例表的列 `C` 类型是 `JSON`，我们提供了两个类型提示，为 JSON 路径 `a.b` 和 `a.c` 指定类型。

我们的表列包含 6 个 JSON 文档，每个唯一 JSON key 路径的叶子值在磁盘上要么存为普通的列数据文件（针对有类型的 JSON 路径——即带类型提示的路径，见上图中的 `C.a.b` 和 `C.a.c`），要么存为动态子列（针对动态 JSON 路径——即数据可能动态变化的路径，见上图中的 `C.a.d`、`C.a.d.e` 和 `C.a.e`）。对后者，ClickHouse 使用 [Dynamic 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#building-block-2---dynamic-type)。

此外，JSON 类型还使用一个特殊文件（`object_structure`），其中包含关于动态路径的元数据信息，以及每条动态路径非空值的统计（在列序列化时计算）。这些元数据用于读取子列和合并数据 part。

### 防止列文件雪崩

为了防止在以下两种场景下磁盘上列文件数量爆炸——(1) 单个 JSON key 路径内存在大量动态类型，(2) 唯一动态 JSON key 路径数量巨大——JSON 类型允许：

(1) 用 `max_dynamic_types` 参数（默认值 `32`）限制单个 JSON key 路径有多少种不同的数据类型被存成单独的列数据文件。

(2) 用 `max_dynamic_paths` 参数（默认值 `1024`）限制有多少条 JSON key 路径被单独作为子列存储。

这解决了我们的[第三个](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-3-prevention-of-avalanche-of-column-data-files-on-disk)挑战。

(1) 的例子我们已在[上面](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#preventing-column-file-avalanche)给出。(2) 我们用另一张图来演示（可以点击放大）：

<a href="/uploads/JSON_13_846ce6ca7c.png" target="_blank"><img src="/uploads/JSON_13_846ce6ca7c.png"/></a>

[这段](https://gist.github.com/tom-clickhouse/c02b49fc5ec275aaa6e9d463311048ba) SQL 代码用于复现上图中的表。与前一个例子一样，ClickHouse 表的列 `C` 类型是 `JSON,`，我们也提供了相同的两个类型提示，为 JSON 路径 `a.b` 和 `a.c` 指定类型。

此外，我们把 `max_dynamic_paths` 参数设为 3。这让 ClickHouse 只把前三条动态 JSON 路径的叶子值作为动态子列存储（使用 Dynamic 类型）。

所有额外的动态 JSON 路径及其类型信息和值（在上面的示例表中用绿色高亮标出）都作为共享数据存储——见上图中的 `C.object_shared_data.size0.bin`、`C.object_shared_data.paths.bin` 和 `C.object_shared_data.values.bin`。注意共享数据文件（`object_shared_data.values`）的类型是 `String`。每条记录是一个字符串值，包含以下内容：&lt;[binary_encoded_data_type](https://clickhouse.com/docs/en/sql-reference/data-types/data-types-binary-encoding)>&lt;binary_value>。

对于共享数据，我们还会在 `object_structure.bin` 文件里额外保存统计信息（用于读取子列和合并数据 part）。我们为共享数据列中存储的（目前是前 10000 条）路径保存非空值统计。

### 读取 JSON 路径

JSON 类型[支持](https://clickhouse.com/docs/en/sql-reference/data-types/newjson#reading-json-paths-as-subcolumns)用路径名作为子列读取每条路径的叶子值。例如，上面示例表中 JSON 路径 `a.b` 的所有值都可以用 `C.a.b` 语法读取：

```
SELECT C.a.b
FROM test;

   ┌─C.a.b─┐
1. │    10 │
2. │    20 │
3. │    30 │
4. │    40 │
5. │    50 │
6. │    60 │
   └───────┘
```

如果所请求路径的类型没有在 JSON 类型声明里通过类型提示指定，那么该路径的值总是 `Dynamic` 类型：

```
SELECT
    C.a.d,
    toTypeName(C.a.d)
FROM test;

   ┌─C.a.d───┬─toTypeName(C.a.d)─┐
1. │ 42      │ Dynamic           │
2. │ 43      │ Dynamic           │
3. │ ᴺᵁᴸᴸ    │ Dynamic           │
4. │ foo     │ Dynamic           │
5. │ [23,24] │ Dynamic           │
6. │ ᴺᵁᴸᴸ    │ Dynamic           │
   └─────────┴───────────────────┘
```

也可以用特殊的 JSON 语法 `JSON_column.some.path.:TypeName` 读取 Dynamic 类型的子列：

```
SELECT C.a.d.:Int64
FROM test;


   ┌─C.a.d.:`Int64`─┐
1. │             42 │
2. │             43 │
3. │           ᴺᵁᴸᴸ │
4. │           ᴺᵁᴸᴸ │
5. │           ᴺᵁᴸᴸ │
6. │           ᴺᵁᴸᴸ │
   └────────────────┘
```

此外，JSON 类型[支持](https://clickhouse.com/docs/en/sql-reference/data-types/newjson#reading-json-sub-objects-as-subcolumns)用特殊语法 `JSON_column.^some.path` 把嵌套 JSON 对象作为 JSON 类型的子列读取：

```
SELECT C.^a
FROM test;

   ┌─C.^`a`───────────────────────────────────────┐
1. │ {"b":10,"c":"str1","d":"42"}                 │
2. │ {"b":20,"c":"str2","d":"43"}                 │
3. │ {"b":30,"c":"str3","e":"44"}                 │
4. │ {"b":40,"c":"str4","d":"foo","e":"baz"}      │
5. │ {"b":50,"c":"str5","d":["23","24"]}          │
6. │ {"b":60,"c":"str6","d":{"e":"bar"},"e":"45"} │
   └──────────────────────────────────────────────┘
```

```
SELECT toTypeName(C.^a)
FROM test
LIMIT 1;

   ┌─toTypeName(C.^`a`)───────┐
1. │ JSON(b UInt32, c String) │
   └──────────────────────────┘
```

> 目前，出于性能原因，点号语法不会读取嵌套对象。数据被组织成按路径读取字面值非常高效，但按路径读取所有子对象需要读取多得多的数据，有时会更慢。因此当我们想返回一个对象时，需要用 `^` 而不是点号。我们[计划](https://github.com/ClickHouse/ClickHouse/issues/68428)统一这两种不同的 `.` 语法。

{{< figure src="/images/posts/clickhouse/blog-0038-a-new-powerful-json-data-type-for-clickhouse/01-layers.svg" caption="JSON 列在磁盘上的分层：有类型提示的路径落到普通列文件，其余路径落到 Dynamic 子列，再往下是 Variant 的类型变体文件与判别列，超出限额的部分进 SharedVariant。" >}}

## 还有一个细节——判别值的紧凑序列化

在很多场景下，动态 JSON 路径的值大多是同一个类型。此时 Dynamic 类型的[判别值文件](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#discriminator-column-for-switching-between-subtypes)将主要包含相同的数字（类型判别值）。

类似地，当存储大量唯一但稀疏的 JSON 路径时，每条路径的判别值文件将主要包含值 255（表示 NULL 值）。

在这两种情况下，判别值文件都能被很好地压缩，但当所有行都拥有相同的值时，它仍然可能相当冗余。

为了优化这一点，我们实现了一种特殊的判别值紧凑序列化格式。当[目标 granule](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)内所有判别值都相同时，我们不再像[通常](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#discriminator-column-for-switching-between-subtypes)那样把判别值写成 `UInt8` 值，而是只序列化 3 个值（而不是 [8192](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#index_granularity) 个）：

1. 紧凑 granule 格式的标记
2. 该 granule 中值数量的标记
3. 判别值本身

这个优化可以通过 MergeTree 设置 `use_compact_variant_discriminators_serialization` 控制（默认启用）。

> 💡 **译注**：为什么这个优化值得单独做？因为 JSON 里最常见的两种分布恰好都是「判别值极度单一」：一是某路径上几乎所有值都是同一类型（比如时间戳字段恒为 `String`），二是稀疏路径上绝大多数行都是 NULL（判别值 255）。默认 granularity 是 8192 行，为一个全 255 的 granule 写 8192 个字节只是为了表达「这 8192 行都没有值」。压缩算法虽然也能把这些重复字节压掉，但在 merge 和子列读取时仍要逐 granule 解码；直接写 3 个值等于在序列化层就把这种一致性声明出来，省掉的是解码路径上的开销而不只是磁盘空间。

## 我们才刚刚开始

在这篇文章里，我们概述了如何从零构建新的 JSON 类型：先创建两个基础构件，它们的应用范围也超出了 JSON 本身。

这个新的 JSON 类型旨在取代现已废弃的 [Object('json')](https://clickhouse.com/docs/en/sql-reference/data-types/object-data-type) 数据类型，解决它的限制并改进整体功能。

新实现目前已经[发布](https://clickhouse.com/blog/clickhouse-release-24-08#json-data-type)，作为实验特性供测试使用，而且我们的特性集还没有做完。我们的 [JSON 路线图](https://github.com/ClickHouse/ClickHouse/issues/68428)包含一些强大的增强，比如在表的主键或数据跳过索引中使用 JSON key 路径。

最后但同样重要的是，我们为了最终实现新 JSON 类型而创建的这些构件，也为把 ClickHouse 扩展到支持更多半结构化类型（如 XML、YAML 等）铺平了道路。

请继续关注后续文章，我们会用真实数据展示新 JSON 类型的主要查询特性，并给出数据压缩与查询性能的基准测试。我们也会更深入地探讨 JSON 实现的内部机理，揭示数据如何被高效地合并与在内存中处理。

如果你正在使用 ClickHouse Cloud 并想测试我们的新 JSON 数据类型，请[联系我们的支持团队](https://clickhouse.com/docs/en/cloud/support)获取 private preview 访问权限。

---

## 总结

- **先造构件再造类型**：`Variant`（24.1）解决「同列多类型、不合并」与「类型子列稠密存储」，`Dynamic`（24.5）在其上加「不必预先声明类型」与「限制类型数量」。`JSON` 本身只是个把这些能力按路径组织起来的容器——这也是它能顺手扩展到 XML、YAML 的原因。
- **三个限额各挡一种爆炸**：`max_dynamic_types`（默认 32）挡「一条路径内类型太多」，`max_dynamic_paths`（默认 1024）挡「路径太多」，两者超出部分都进 SharedVariant 而不会丢数据。调参前先确认你的爆炸是类型维度还是路径维度。
- **稠密存储靠判别列 + offsets 换取**：类型变体文件里不存 NULL，代价是需要一个 `UInt8` 判别列和一个内存态的 `UInt64` offsets 映射。判别列的两个极端分布（全同类型、全 NULL）正是紧凑序列化的优化目标。
- **读嵌套对象必须用 `^`**：点号语法只读字面值路径，`C.^a` 才返回完整子对象（类型是 `JSON`，且只保留声明的类型提示，如 `JSON(b UInt32, c String)`）。这是性能取舍不是缺陷，官方计划后续统一语法。
- **别忽略 `SKIP` / `SKIP REGEXP`**：对确定不需要的字段（比如超长的 trace 上下文、二进制附件），在解析期跳过比事后存下来再删更省——路径永远不会进 JSON 列。
- **当前仍是实验特性**：24.8 起以实验状态发布，主键和 data-skipping index 里用 JSON 路径还在路线图上，生产使用前应确认版本与开关。
