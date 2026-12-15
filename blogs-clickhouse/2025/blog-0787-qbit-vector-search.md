# 我们做了一个向量搜索引擎，让你在查询时决定精度

> 原文标题：We built a vector search engine that lets you choose precision at query time
> 原文链接：https://clickhouse.com/blog/qbit-vector-search
> 发布日期：2025-10-27
> 原文作者：Raufs Dunamalijevs

---

## 核心要点

- ClickHouse 新增 **QBit** 列类型：把浮点数按位平面（bit plane）存储，向量检索时只读所需精度的前 N 层位，用 `L2DistanceTransposed(vec, [...], 16)` 的第三个参数在**查询时**决定精度，落盘数据完全不变。
- 传统量化要么存两份数据（翻倍存储），要么一次性降位（不可逆）；HNSW 则是内存索引，数据集变大就要等量加 RAM。QBit 避开这两个代价：不存副本、不建内存索引，直接在存储数据上算。
- HackerNews 数据集（约 **2900 万**条 `Float32` embedding）上的实测：QBit 在保持不错召回率的前提下带来接近 **2× 加速**，且速度与精度的平衡可以随时按负载调。
- I/O 层面同样省：`Float64` 有 64 位，精度设 16 就只读前 16 个位平面，**跳过 75% 的数据**。
- 局限也很明确：QBit 的计算复杂度仍是 **O(n)**——如果数据集小到 HNSW 索引能舒服地装进内存，那 HNSW 依然是最快的选择。

## 导读

这篇是 ClickHouse 团队对新列类型 QBit 的技术说明，回答的问题是：向量检索里「精度 vs 速度」这个必须提前定死的取舍，能不能推迟到查询时再决定。QBit 的做法是利用浮点数本身就是位序列这一事实，把数据按位转置成 64 个 `FixedString(1)` 的 Tuple，于是「读多少位」就等于「用多少精度」，不需要存第二份数据、也不需要建内存索引。文中除了数据结构，还讲了两个工程细节：为什么反转置必须手写 SIMD intrinsic（编译器无法自动向量化），以及为什么从 `Float32` 降到 `BFloat16` 可以靠位切片白捡、而从 `Float64` 降到 `Float32` 不行。读完你能判断 QBit 适合什么规模的数据，以及它与 HNSW、传统量化各自的边界。

---

> **TL;DR**
> 我们给 ClickHouse 加了 **QBit**：一种把浮点数按位平面存储的列类型。它让你在向量检索时选择读多少位，从而在不改动数据的前提下调节召回率与性能。

向量检索现在无处不在。它支撑着[音乐推荐](https://engineering.atspotify.com/2023/10/introducing-voyager-spotifys-new-nearest-neighbor-search-library)、[大语言模型的检索增强生成（RAG）](https://help.openai.com/en/articles/8868588-retrieval-augmented-generation-rag-and-semantic-search-for-gpts)（即取外部知识来改进答案），甚至在某种程度上连 Google 搜索也[由向量检索驱动](https://en.wikipedia.org/wiki/RankBrain)。许多专用数据库就是为把向量检索做得很好而生的。不过，这些系统在存储和查询结构化数据方面很少是理想选择。结果就是我们常常看到[用户宁可要带临时向量能力的普通数据库](https://youtu.be/jmVxfGEN0QQ?si=utgs-siTTUjAhYoV&t=1069)，也不要完全专用化的向量存储。

在 ClickHouse 里，暴力向量检索已经支持[好几年](https://clickhouse.com/blog/vector-search-clickhouse-p1)了。最近我们又加入了近似最近邻（ANN）检索的方法，包括 **HNSW**——目前快速向量检索的标准做法。我们还重新审视了量化，并造了一个新的数据类型：**QBit**。

每种向量检索方法都有自己的参数，用来决定召回率、准确率与性能之间的取舍。通常这些参数必须提前选定。一旦选错，大量时间和资源就白费了，而中途改方向会很痛苦。

有了 QBit，就不需要在早期做决定。你可以在查询时直接调整精度与速度的取舍，边用边摸索出合适的平衡点。

## 向量检索入门

先从基础开始。向量检索用来在数据集中找到最相似的那条文档（文本、图像、歌曲等等）。首先，所有条目都用 embedding 模型转换成高维向量（浮点数数组）。这些 embedding 捕捉了数据的**语义**。通过比较向量之间的距离，我们就能看出两个条目在语义上有多接近。

这里有个小例子。假设我们有水果和动物的 embedding。你觉得哪一个离 *lemon* 最近？🍋

![Diagram 4.jpg](https://clickhouse.com/uploads/Diagram_4_285d6bf2af.jpg)

是 apple！有人可能会说这个例子有点蠢。毕竟，柠檬在概念上感觉更接近橙子，或者香蕉，因为后两者都是黄色的。不过，这确实是在维度只有 5 的、相当小的 embedding 上做暴力检索的真实例子。

```sql
CREATE TABLE fruit_animal
ENGINE = MergeTree
ORDER BY word
AS SELECT *
FROM VALUES(
  'word String, vec Array(Float64)',
  ('apple', [-0.99105519, 1.28887844, -0.43526649, -0.98520696, 0.66154391]),
  ('banana', [-0.69372815, 0.25587061, -0.88226235, -2.54593015, 0.05300475]),
  ('orange', [0.93338752, 2.06571317, -0.54612565, -1.51625717, 0.69775337]),
  ('dog', [0.72138876, 1.55757105, 2.10953259, -0.33961248, -0.62217325]),
  ('horse', [-0.61435682, 0.48542571, 1.21091247, -0.62530446, -1.33082533])
);
```

```sql
SELECT word, L2Distance(
  vec, [-0.88693672, 1.31532824, -0.51182908, -0.99652702, 0.59907770]
) AS distance
FROM fruit_animal
ORDER BY distance
LIMIT 5;
```

```text
   ┌─word───┬────────────distance─┐
1. │ apple  │ 0.14639757188169716 │
2. │ banana │  1.9989613690076786 │
3. │ orange │   2.039041552613732 │
4. │ horse  │  2.7555776805484813 │
5. │ dog    │   3.382295083120104 │
   └────────┴─────────────────────┘
```

更高维的 embedding 可以表示更复杂的关系，给出更丰富的结果。但希望大家都同意：*horse* 和 *dog* 排在列表最后，感觉是对的。

## 近似最近邻（ANN）

精确向量检索很强大，但慢，因此也贵。很多应用可以容忍一点灵活度。比如听完 Eminem 之后给你推荐 Snoop Dogg 或者 Tupac，没问题。但如果下一个推荐是[这个](https://www.youtube.com/watch?v=dQw4w9WgXcQ)，那就出大问题了。

这就是近似最近邻（ANN）技术存在的原因。它们以牺牲完美准确率为代价，换来更快、更便宜的检索。最常见的两种做法是**量化**和 **HNSW**。

我们简要看一下这两种，再看 QBit 怎么嵌进这幅图。

### 量化

假设我们存下来的向量是 `Float64` 类型，而我们对性能不满意。自然的问题是：*如果我们把数据向下转型到更小的类型呢？*

更小的数值意味着更小的数据，而更小的数据意味着更快的距离计算。ClickHouse 的向量化查询执行引擎每次操作能把更多值塞进处理器寄存器，从而直接提高吞吐。此外，从磁盘读更少的字节也减少了 I/O 负载。这个想法就是**量化**。

做量化时，我们必须决定数据怎么存。有两种选择：

1. 把量化后的副本和原始列并排存着，或者
2. 完全替换原始值（插入时就向下转型）。

第一种方案让存储翻倍，但安全，因为随时可以回退到完整精度。第二种方案省空间、省 I/O，但它是一扇单向门。如果后来发现量化太激进、结果不准，那就没有回头路。

### 分层可导航小世界（HNSW）

有很多数据结构专门设计用来在不扫描全部候选的情况下找到最近邻。我们称它们为*索引*。其中 **HNSW** 常被视为王者。

![Diagram 1.jpg](https://clickhouse.com/uploads/Diagram_1_69207f0b0f.jpg)

HNSW 由多层节点（向量）构成。每个节点被随机分配到一层或多层，出现在更高层的概率呈指数下降。

执行搜索时，我们从顶层的一个节点开始，贪心地朝最近的邻居移动。一旦找不到更近的节点，就下沉到下一层更稠密的层，继续这个过程。高层提供长距离连接，避免陷在局部最优；低层则保证精度。

因为这种分层设计，HNSW 的搜索复杂度相对于节点数量是对数级的。这比暴力检索或基于量化的方法所用的线性扫描快得多。

主要瓶颈是内存。ClickHouse 用的是 HNSW 的 [usearch](https://github.com/unum-cloud/usearch) 实现，这是一个内存数据结构，不支持分裂。因此，数据集越大，需要的 RAM 就等比例增加。在建索引之前先量化数据有助于缩小这个占用，但 HNSW 的许多参数仍然必须提前选定，包括量化级别本身。而 QBit 想要解决的正是这种刚性。

### 量化位（QBit）

QBit 是一种新的数据结构，它能存储 `BFloat16`、`Float32` 和 `Float64` 值，靠的是利用浮点数本身的表示方式——按位表示。QBit 不把每个数整体存储，而是把值拆成*位平面*：每一个第一位、每一个第二位、每一个第三位，依此类推。

执行搜索时，ClickHouse 可以只读所需的子列，把数据重建到用户指定的精度。

![Updated Diagram 2.jpg](https://clickhouse.com/uploads/Updated_Diagram_2_980e31551a.jpg)

这种方法解决了传统量化的主要局限。既不需要存储重复数据，也不必冒着让数值失去意义的险。它同时避开了 HNSW 的 RAM 瓶颈，因为 QBit 直接在存储的数据上工作，而不维护内存索引。

最重要的是，**不需要任何前置决定**。精度和性能可以在查询时动态调整，让用户以最小的摩擦去探索准确率与速度之间的平衡。

尽管 QBit 加速了向量检索，它的计算复杂度仍然是 *O(n)*。换句话说：*如果你的数据集小到 HNSW 索引能舒服地装进内存，那它依然是最快的选择*。

| 类别 | 暴力检索 | HNSW | QBit |
|-----------|--------------|------|------|
| **精度** | 完美 | 很好 | 可调 |
| **速度** | 慢 | 快 | 可调 |
| **其他** | 量化：要么更占空间，要么精度不可逆 | 索引必须装进内存，且必须预先构建 | 仍是 O(#records) |

{{< figure src="/images/posts/clickhouse/blog-0787-qbit-vector-search/01-flow.svg" caption="QBit 的写入与查询路径：插入时把向量按位转置成 64 个 FixedString(1) 并打包成 Tuple，查询时只读前 N 组位平面即可得到 N 位精度的数值，落盘数据本身始终不变。" >}}

## QBit 深入

我们再回到那个熟悉的例子，不过这次进到 QBit 的世界里。

```sql
CREATE TABLE fruit_animal
(
    word String,
    vec QBit(Float64, 5)
)
ENGINE = MergeTree
ORDER BY word;

INSERT INTO fruit_animal VALUES
('apple',  [...]),
('banana', [...]),
('orange', [...]),
('dog',    [...]),
('horse',  [...]);
```

现在我们可以跑查询了：

```sql
SELECT
  word,
  L2DistanceTransposed(vec, [...], 16) AS distance
FROM fruit_animal
ORDER BY distance;
```

```text
   ┌─word───┬────────────distance─┐
1. │ apple  │ 0.14639757188169716 │
2. │ banana │   1.998961369007679 │
3. │ orange │   2.039041552613732 │
4. │ cat    │   2.752802631487914 │
5. │ horse  │  2.7555776805484813 │
6. │ dog    │   3.382295083120104 │
   └────────┴─────────────────────┘
```

与 QBit 的交互可以分成两部分：

1. 数据类型本身：它的创建与数据摄入。
2. 距离计算。

我们逐一来看。

### 数据类型

![Diagram 5.jpg](https://clickhouse.com/uploads/Diagram_5_7dc7fd77d8.jpg)

当数据插入 QBit 列时，它会被转置，使得所有第一位排在一起、所有第二位排在一起，依此类推。我们把这些称为*组*。

每个组都存在单独的 [`FixedString(N)`](https://clickhouse.com/docs/sql-reference/data-types/fixedstring) 列里：长度为 `N` 字节的定长字符串，在内存中连续存储，之间没有分隔符。所有这样的组随后被打包进一个 [Tuple](https://clickhouse.com/docs/sql-reference/data-types/tuple)，这就构成了 QBit 的底层结构。

如果从一个 8×`Float64` 元素的向量开始，每个组会包含 8 位。因为一个 `Float64` 有 64 位，我们最终得到 64 个组（每位一组）。因此，`QBit(Float64, 8)` 的内部布局看起来就像一个 64×`FixedString(1)` 列的 Tuple。

如果原始向量长度不能被 8 整除，结构会用不可见的元素补齐，使其对齐到 8。这是为了保证与 `FixedString` 的兼容性，因为后者严格按整字节操作。例如上图中，向量包含 5 个 `Float64` 值。它会被三个零补齐成 8×`Float64`，然后转置成一个 64×`FixedString(1)` 的 Tuple。或者，如果是从 76×`BFloat16` 元素开始，我们会把它补齐到 80×`BFloat16`，再转置成一个 16×`FixedString(10)` 的 Tuple。

### 距离计算

```sql
SELECT
  word,
  L2DistanceTransposed(vec, [...], 16) AS distance
FROM fruit_animal
ORDER BY distance;
```

#### I/O 优化

在算距离之前，所需数据必须从磁盘读出，然后**反转置**（从分组后的位表示转换回完整向量）。因为 QBit 按精度级别对值做了位转置存储，ClickHouse 可以**只读前几个位平面**，就足以把数字重建到期望的精度。

在上面的查询里，我们用的精度级别是 16。由于一个 `Float64` 有 64 位，我们只读前 16 个位平面，跳过了 75% 的数据。

![Diagram 3.jpg](https://clickhouse.com/uploads/Diagram_3_211329e344.jpg)

读完之后，我们只从加载的位平面重建每个数字的高位部分，未读的位保持为零。

![Diagram 6.jpg](https://clickhouse.com/uploads/Diagram_6_ec1c4364a9.jpg)

#### 计算优化

有人可能会问：既然有一段数据没用上，那转型到更小的类型（比如 `Float32` 或 `BFloat16`）能不能把这段剪掉？确实可以，但显式转型作用在每一行上时非常昂贵。换个思路，我们只把参考向量向下转型，然后把 QBit 数据当作它本来就装着更窄的值（「忘掉」某些列的存在），因为它的布局往往正好对应那些类型的截断版本。但并非总是如此！

![Diagram 7.jpg](https://clickhouse.com/uploads/Diagram_7_d2613e3963.jpg)

先从简单情况开始：原始数据是 `Float32`，选的精度是 16 位或更少。[`BFloat16`](https://en.wikipedia.org/wiki/Bfloat16_floating-point_format) 就是把 `Float32` 截掉一半。它保留相同的符号位和 8 位指数，但只保留 23 位尾数中的高 7 位。正因为如此，从 QBit 列读前 16 个位平面，实际效果就是复现了 `BFloat16` 值的布局。所以在这种情况下，我们可以（[也确实这么做了](https://github.com/ClickHouse/ClickHouse/pull/88243)）安全地把参考向量（QBit 里所有数据都拿来跟它比较的那个向量）转换为 `BFloat16`，并把 QBit 数据当作它从一开始就是这么存的。

但 `Float64` 是另一回事。它用 11 位指数和 52 位尾数，意味着它并不是简单地把 `Float32` 的位数翻倍。它的结构和指数偏置完全不同。把 `Float64` 向下转型成 `Float32` 这样更小的格式，需要一次真正的 IEEE-754 转换，其中每个值都要**舍入**到最接近的可表示 `Float32`。这个舍入步骤在计算上很昂贵，无法用简单的位切片或置换替代。

当精度是 16 或更小时，情况同样如此。从 `Float64` 转到 `BFloat16` 实质上等同于先转成 `Float32`、再截断成 `BFloat16`。所以这里也一样，位级的小技巧帮不上忙。

#### 来做向量化

##### 什么是向量化

普通量化列与 QBit 列的主要性能差异，在于搜索时需要把按位分组的数据反转置回向量形式。高效地做这件事至关重要。ClickHouse 有向量化的查询执行引擎，所以利用它是合理的。想了解更多向量化的内容，可以读 ClickHouse 的[这篇](https://clickhouse.com/blog/cpu-dispatch-in-clickhouse)博客。

简而言之，**向量化**让 CPU 能用 **SIMD**（单指令多数据）寄存器在一条指令里处理多个值。这个术语的由来，是因为 SIMD 指令操作的是小批量（向量）的数据。这些向量中的单个元素长度固定，通常被称为*通道*（lane）。

向量化算法有两条常见路径：

1. **自动向量化**。把算法写成一个样子，让编译器自己推导出具体的 SIMD 指令。由于编译器只能在非常直白简单的函数上做到这一点，通常*这种写法*只有在你的系统架构围绕自动向量化算法精心设计时才可行，就像[这里](https://dl.acm.org/doi/10.1145/3725333)那样。

2. **Intrinsic**。用显式 [intrinsic](https://en.wikipedia.org/wiki/Intrinsic_function) 写算法：这些特殊函数会被编译器直接映射为 CPU 指令。它们与平台相关，但提供完全的控制权。

##### 通用算法

SIMD 反转置对编译器来说太复杂，无法自动向量化，所以我们走了第二条路，下面带你过一遍。先看算法背后的想法，再看它怎么嵌进向量化的世界。

![Diagram 8.jpg](https://clickhouse.com/uploads/Diagram_8_fa2abe95fa.jpg)

![Diagram 9.jpg](https://clickhouse.com/uploads/Diagram_9_544ae9ea68.jpg)

![Diagram 10.jpg](https://clickhouse.com/uploads/Diagram_10_874d6bf97d.jpg)

![Diagram 11.jpg](https://clickhouse.com/uploads/Diagram_11_e0fcfb28e9.jpg)

我们遍历 QBit 的所有 `FixedString` 列（`Float64` 有 64 个）。在每一列里，我们遍历 `FixedString` 的每个字节，再在每个字节里遍历每一位。

如果某位是 **0**，我们在目的地的对应位置应用一个零掩码。如果某位是 **1**，我们应用一个取决于该位在字节内位置的掩码。例如处理第一位时，掩码是 `10000000`；处理第二位时变为 `01000000`，依此类推。我们执行的操作是**逻辑或**，把源中的这一位并进目的字节。

##### 向量化算法

现在我们用 **AVX-512**（现代 CPU 上很常见的一套指令集）来看第二次迭代（上面步骤 3 和 4）。在这个例子里，我们正在解包第二个 `FixedString(1)` 组，这里的每一位都贡献到八个结果 `Float64` 值的*第二位*。

![Diagram 12.jpg](https://clickhouse.com/uploads/Diagram_12_80c9d0b961.jpg)

处理 SIMD 时，用*通道*来思考更容易。AVX-512 操作 512 位寄存器，对应八个 64 位通道。我们把这些定长字符串映射到通道上，来可视化数据布局。

![Diagram 13.jpg](https://clickhouse.com/uploads/Diagram_13_b2583d8ae5.jpg)

由于我们解包的是每个 `Float64` 的**第二位**，位掩码现在把它第二位设为 1。
我们把这个掩码应用到所有通道上。

![Diagram 14.jpg](https://clickhouse.com/uploads/Diagram_14_1e9ddccd54.jpg)

目的地（`dst`）里已经装着上一轮迭代的结果。我们现在的任务是把第二位也并进去。

![Diagram 15.jpg](https://clickhouse.com/uploads/Diagram_15_1ce1ce3211.jpg)

接下来是有意思的部分。如果掩码全是 1，我们就直接把新的位或进目的地（这种情况我们称之为 `upd`）。如果掩码全是 0，目的地就保持不变。实践中，掩码的每一位决定更新哪个通道：掩码为 `1` 的地方从 `upd` 取值，为 `0` 的地方保留旧值。幸运的是，AVX-512 正好提供了这样一条 intrinsic：它按掩码位在通道内条件性地合并元素，在 `upd` 与 `dst` 之间选择。

![Diagram 16.jpg](https://clickhouse.com/uploads/Diagram_16_9486d1cabb.jpg)

恭喜，我们刚刚在**一次迭代里解包了八个值**！

数据准备好了，就可以算距离了。为此我们用了 [SimSimd](https://github.com/ashvardanian/SimSIMD)，一个很棒的库，能在几乎所有硬件上做向量化距离计算。

## 基准测试

我们在 [HackerNews 数据集](https://clickhouse.com/docs/getting-started/example-datasets/hackernews-vector-search-dataset)上跑了基准测试，其中包含约 **2900 万条**表示为 `Float32` embedding 的评论。我们测量了搜索一条新评论（用它自己的 embedding）的速度，并基于 10 条新评论计算召回率。

这里的*召回率*是指真正的最近邻中出现在 top-k 结果里的比例（在我们的例子里，*k = 20*）。*粒度*是我们读取了多少个位组。

![Diagram 17.jpg](https://clickhouse.com/uploads/Diagram_17_56c83fcb80.jpg)

我们在保持不错召回率的同时实现了接近 **2× 的加速**。更重要的是，我们现在可以直接控制速度与准确率的平衡，把它调到与负载匹配。

*`Float64` 的召回结果请谨慎看待：这些 embedding 只是 `Float32` 向上转型的版本，所以 `Float64` 位的下半部分携带的信息很少甚至为零，因此去掉它们对召回率的影响没有理论上那么大。不过，加速倍数在两种情况下都是完全可信的。*

但基准测试很无聊。我们来点好玩的！

## 好玩的部分

建一张表，下载 [DBpedia](https://clickhouse.com/docs/getting-started/example-datasets/dbpedia-dataset) 的数据。它包含 100 万篇表示为 `Float32` embedding 的维基百科文章。现在，加一个 QBit 列：

```sql
set allow_experimental_qbit_type = 1;
ALTER TABLE dbpedia ADD COLUMN qbit QBit(Float32, 1536);
ALTER TABLE dbpedia UPDATE qbit = vector WHERE 1;
```

先从暴力检索开始。我们要找与所有太空相关搜索词最相关的概念：*Moon、Apollo 11、Space Shuttle、Astronaut、Rocket*。或者，如果想说人话一点：

*为这五个概念中的每一个搜索语义最相似的前 1000 条条目。返回在至少三个结果中出现的条目，按它们匹配的概念数量以及到其中任一概念的最小距离排序（排除原始概念本身）。*

完整查询放在 [Pastila](https://pastila.nl/?005296a4/c7c566aaf92e1ecb01a4cea9e0d7caf0#JhKPcxczyUs3JutAvPkf8Q==) 上，因为它太长了。结果如下：

```text
Row 1:
──────
title:                Apollo program
text:                 The Apollo program, also known as Project Apollo, was the third United States human spaceflight program carried out by the National Aeronautics and Space Administration (NASA), which accomplished landing the first humans on the Moon from 1969 to 1972. First conceived during Dwight D. Eisenhower's administration as a three-man spacecraft to follow the one-man Project Mercury which put the first Americans in space, Apollo was later dedicated to President John F.
num_concepts_matched: 4
min_distance:         0.82420665
avg_distance:         1.0207901149988174

Row 2:
──────
title:                Apollo 8
text:                 Apollo 8, the second human spaceflight mission in the United States Apollo space program, was launched on December 21, 1968, and became the first manned spacecraft to leave Earth orbit, reach the Earth's Moon, orbit it and return safely to Earth.
num_concepts_matched: 4
min_distance:         0.8285278
avg_distance:         1.0357224345207214

Row 3:
──────
title:                Lunar Orbiter 1
text:                 The Lunar Orbiter 1 robotic (unmanned) spacecraft, part of the Lunar Orbiter Program, was the first American spacecraft to orbit the Moon.  It was designed primarily to photograph smooth areas of the lunar surface for selection and verification of safe landing sites for the Surveyor and Apollo missions. It was also equipped to collect selenodetic, radiation intensity, and micrometeoroid impact data.The spacecraft was placed in an Earth parking orbit on August 10, 1966 at 19:31 (UTC).
num_concepts_matched: 4
min_distance:         0.94581836
avg_distance:         1.0584313124418259

Row 4:
──────
title:                Apollo (spacecraft)
text:                 The Apollo spacecraft was composed of three parts designed to accomplish the American Apollo program's goal of landing astronauts on the Moon by the end of the 1960s and returning them safely to Earth.  The expendable (single-use) spacecraft consisted of a combined Command/Service Module (CSM) and a Lunar Module (LM).
num_concepts_matched: 4
min_distance:         0.9643517
avg_distance:         1.0367188602685928

Row 5:
──────
title:                Surveyor 1
text:                 Surveyor 1 was the first lunar soft-lander in the unmanned  Surveyor program of the National Aeronautics and Space Administration (NASA, United States). This lunar soft-lander gathered data about the lunar surface that would be needed for the manned Apollo Moon landings that began in 1969.
num_concepts_matched: 4
min_distance:         0.9738264
avg_distance:         1.0988530814647675

Row 6:
──────
title:                Spaceflight
text:                 Spaceflight (also written space flight) is ballistic flight into or through outer space. Spaceflight can occur with spacecraft with or without humans on board. Examples of human spaceflight include the Russian Soyuz program, the U.S. Space shuttle program, as well as the ongoing International Space Station. Examples of unmanned spaceflight include space probes that leave Earth orbit, as well as satellites in orbit around Earth, such as communications satellites.
num_concepts_matched: 4
min_distance:         0.9831049
avg_distance:         1.060678943991661

Row 7:
──────
title:                Skylab
text:                 Skylab was a space station launched and operated by NASA and was the United States' first space station. Skylab orbited the Earth from 1973 to 1979, and included a workshop, a solar observatory, and other systems. It was launched unmanned by a modified Saturn V rocket, with a weight of 169,950 pounds (77 t).  Three manned missions to the station, conducted between 1973 and 1974 using the Apollo Command/Service Module (CSM) atop the smaller Saturn IB, each delivered a three-astronaut crew.
num_concepts_matched: 4
min_distance:         0.99155205
avg_distance:         1.0769911855459213

Row 8:
──────
title:                Orbital spaceflight
text:                 An orbital spaceflight (or orbital flight) is a spaceflight in which a spacecraft is placed on a trajectory where it could remain in space for at least one orbit. To do this around the Earth, it must be on a free trajectory which has an altitude at perigee (altitude at closest approach) above 100 kilometers (62 mi) (this is, by at least one convention, the boundary of space).  To remain in orbit at this altitude requires an orbital speed of ~7.8 km/s.
num_concepts_matched: 4
min_distance:         1.0075209
avg_distance:         1.085978478193283

Row 9:
───────
title:                Dragon (spacecraft)
text:                 Dragon is a partially reusable spacecraft developed by SpaceX, an American private space transportation company based in Hawthorne, California. Dragon is launched into space by the SpaceX Falcon 9 two-stage-to-orbit launch vehicle, and SpaceX is developing a crewed version called the Dragon V2.During its maiden flight in December 2010, Dragon became the first commercially built and operated spacecraft to be recovered successfully from orbit.
num_concepts_matched: 4
min_distance:         1.0222818
avg_distance:         1.0942841172218323

Row 10:
───────
title:                Space capsule
text:                 A space capsule is an often manned spacecraft which has a simple shape for the main section, without any wings or other features to create lift during atmospheric reentry.Capsules have been used in most of the manned space programs to date, including the world's first manned spacecraft Vostok and Mercury, as well as in later Soviet Voskhod, Soyuz, Zond/L1, L3, TKS, US Gemini, Apollo Command Module, Chinese Shenzhou and US, Russian and Indian manned spacecraft currently being developed.
num_concepts_matched: 4
min_distance:         1.0262821
avg_distance:         1.0882147550582886

```

用暴力检索跑出来结果完美（Apollo、Lunar Orbiter、Surveyor……）。
但资源消耗很可观：

`10 rows in set. Elapsed: 1.157 sec. Processed 10.00 million rows, 32.76 GB (8.64 million rows/s., 28.32 GB/s.)`
`Peak memory usage: 6.05 GiB.`

这不是一次受控的基准测试——只是我自己的机器在跑我的查询。现在我们在 QBit 上用精度 5（1 个符号位、4 个指数位、完全没有尾数）做同样的事。查询见 [Pastila](https://pastila.nl/?02121b08/d2294636e76f1498299b9ffc18530250#dkO5BZbTOyw+jpt4glLeOA==)。

```text
Row 1:
──────
title:                Apollo 8
text:                 Apollo 8, the second human spaceflight mission in the United States Apollo space program, was launched on December 21, 1968, and became the first manned spacecraft to leave Earth orbit, reach the Earth's Moon, orbit it and return safely to Earth.
num_concepts_matched: 4
min_distance:         0.9924246668815613
avg_distance:         0.9929515272378922

Row 2:
──────
title:                Apollo program
text:                 The Apollo program, also known as Project Apollo, was the third United States human spaceflight program carried out by the National Aeronautics and Space Administration (NASA), which accomplished landing the first humans on the Moon from 1969 to 1972. First conceived during Dwight D. Eisenhower's administration as a three-man spacecraft to follow the one-man Project Mercury which put the first Americans in space, Apollo was later dedicated to President John F.
num_concepts_matched: 4
min_distance:         0.9924481511116028
avg_distance:         0.9929344654083252

Row 3:
──────
title:                Apollo 5
text:                 Apollo 5 was the first unmanned flight of the Apollo Lunar Module (LM), which would later carry astronauts to the lunar surface. It lifted off on January 22, 1968, with a Saturn IB rocket on an Earth-orbital flight.
num_concepts_matched: 4
min_distance:         0.9925317764282227
avg_distance:         0.9930042922496796

Row 4:
──────
title:                Apollo (spacecraft)
text:                 The Apollo spacecraft was composed of three parts designed to accomplish the American Apollo program's goal of landing astronauts on the Moon by the end of the 1960s and returning them safely to Earth.  The expendable (single-use) spacecraft consisted of a combined Command/Service Module (CSM) and a Lunar Module (LM).
num_concepts_matched: 4
min_distance:         0.9926576018333435
avg_distance:         0.9928816854953766

Row 5:
──────
title:                Lunar Orbiter 1
text:                 The Lunar Orbiter 1 robotic (unmanned) spacecraft, part of the Lunar Orbiter Program, was the first American spacecraft to orbit the Moon.  It was designed primarily to photograph smooth areas of the lunar surface for selection and verification of safe landing sites for the Surveyor and Apollo missions. It was also equipped to collect selenodetic, radiation intensity, and micrometeoroid impact data.The spacecraft was placed in an Earth parking orbit on August 10, 1966 at 19:31 (UTC).
num_concepts_matched: 4
min_distance:         0.9926905632019043
avg_distance:         0.9929626882076263

Row 6:
──────
title:                Spaceflight
text:                 Spaceflight (also written space flight) is ballistic flight into or through outer space. Spaceflight can occur with spacecraft with or without humans on board. Examples of human spaceflight include the Russian Soyuz program, the U.S. Space shuttle program, as well as the ongoing International Space Station. Examples of unmanned spaceflight include space probes that leave Earth orbit, as well as satellites in orbit around Earth, such as communications satellites.
num_concepts_matched: 4
min_distance:         0.9927355647087097
avg_distance:         0.992923766374588

Row 7:
──────
title:                Surveyor 1
text:                 Surveyor 1 was the first lunar soft-lander in the unmanned  Surveyor program of the National Aeronautics and Space Administration (NASA, United States). This lunar soft-lander gathered data about the lunar surface that would be needed for the manned Apollo Moon landings that began in 1969.
num_concepts_matched: 4
min_distance:         0.9927787184715271
avg_distance:         0.9931300282478333

Row 8:
──────
title:                Orbital spaceflight
text:                 An orbital spaceflight (or orbital flight) is a spaceflight in which a spacecraft is placed on a trajectory where it could remain in space for at least one orbit. To do this around the Earth, it must be on a free trajectory which has an altitude at perigee (altitude at closest approach) above 100 kilometers (62 mi) (this is, by at least one convention, the boundary of space).  To remain in orbit at this altitude requires an orbital speed of ~7.8 km/s.
num_concepts_matched: 4
min_distance:         0.9927811026573181
avg_distance:         0.9929587244987488

Row 9:
───────
title:                DSE-Alpha
text:                 Deep Space Expedition Alpha (DSE-Alpha), is the name given to the mission proposed in 2005 to take the first space tourists to fly around the Moon. The mission is organized by Space Adventures Ltd., a commercial spaceflight company. The plans involve a modified Soyuz capsule docking with a booster rocket in Earth orbit which then sends the spacecraft on a free return circumlunar trajectory that circles around the Moon once.
num_concepts_matched: 4
min_distance:         0.9928749799728394
avg_distance:         0.9931814968585968

Row 10:
───────
title:                Luna programme
text:                 The Luna programme (from the Russian word Луна "Luna" meaning "Moon"), occasionally called Lunik or Lunnik by western media, was a series of robotic spacecraft missions sent to the Moon by the Soviet Union between 1959 and 1976. Fifteen were successful, each designed as either an orbiter or a lander, and accomplished many firsts in space exploration.
num_concepts_matched: 4
min_distance:         0.9929065704345703
avg_distance:         0.9930566549301147
```

`10 rows in set. Elapsed: 0.271 sec. Processed 8.46 million rows, 4.54 GB (31.19 million rows/s., 16.75 GB/s.)`
`Peak memory usage: 739.82 MiB.`

结果如何？不只是好。是*出乎意料地*好。浮点数被剥掉整个尾数和一半指数之后仍然保留有意义的信息，这一点并不显然。QBit 背后的关键洞察是：如果我们忽略*不重要的*位，也就是那些对向量整体方向贡献很小的位，向量检索依然有效。

> 💡 **译注**：为什么「只读前几个位平面」不会毁掉距离计算？因为浮点数的位平面按重要性排列——符号位与高位指数决定数量级，尾数决定细微差别。距离函数（L2 / 内积）在大量样本上是求和再排序，而舍入带来的误差在同一个向量上是同向累积的，所以 top-k 的**相对顺序**在低精度下仍能保持，即便绝对距离数值已经变了。反过来说，这也是为什么文中反复强调 `Float64` 降精度要小心：它的指数位多、偏置不同，粗暴截位会跨过数量级边界。

## 结果

我们造了一个新的数据类型 [QBit](https://clickhouse.com/docs/sql-reference/data-types/qbit)，它让你控制向量检索中一个浮点数有多少位参与距离计算。这意味着你现在可以在运行时调整精度与速度的取舍——不需要提前做决定。

实践中，这既减少了向量检索查询的 I/O，也减少了计算时间，同时把准确率保持在惊人地高的水平。而且如我们所见，哪怕只有 5 位，也足够*飞到月球* 🚀

---

## 总结

- **QBit 把「精度」从一个建表时的决定变成一个查询参数。** `L2DistanceTransposed(vec, [...], 16)` 的第三个参数就是读取的位平面数量，想更准就多读几层，想更快就少读几层，不用重建索引、也不用重新灌数据。
- **它同时绕开了传统量化的两个坑。** 不存量化副本，所以存储不翻倍；也不做不可逆的向下转型，所以不存在「当初量化太狠、现在回不去」的问题。
- **但它不是 HNSW 的替代品。** 计算复杂度仍是 *O(n)*，数据量大到 HNSW 装不进内存时才轮到它发挥价值；反过来说，如果 HNSW 索引能舒服装下，那它还是更快的选择。
- **省下的是 I/O，不只是 CPU。** `Float64` 精度设 16 时跳过 75% 的位平面，这个收益随列宽线性放大；维度越高、类型越宽，相对收益越明显。
- **工程上的关键取舍是手写 SIMD。** 反转置太复杂，编译器无法自动向量化，所以用 AVX-512 intrinsic 把「八次迭代解包成一个」；代价是必须为不同指令集分别实现。
- **容易踩的坑：** QBit 仍是实验特性（需要 `set allow_experimental_qbit_type = 1`），且 `Float64` 场景的召回率数字会被「embedding 本身是 Float32 上转来的」这一点美化，选型时别直接套用。
