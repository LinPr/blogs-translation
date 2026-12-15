# ClickHouse 中的哈希表与 C++ 零开销抽象

> 原文标题：Hash tables in ClickHouse and C++ Zero-cost Abstractions
> 原文链接：https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions
> 发布日期：2023-05-16
> 原文作者：Maksim Kita

---

## 核心要点

- ClickHouse 的 `GROUP BY` 有 40 多种优化，每种背后都是为特定场景生成的哈希表，而不是「一张万能哈希表」；它们全部基于开放寻址（open addressing）。
- 哈希函数选择错了会直接压低整表吞吐：SipHash 约 1 GB/s，CityHash 约 10 GB/s，用 SipHash 就意味着整表吞吐被锁在 1 GB/s；整数类型 ClickHouse 默认用 CRC-32C，只需 2–3 个周期。
- 同一份 `WatchId` 列（约 2071 万唯一值、约 600 MB、放不进 CPU 缓存）上聚合，ClickHouse HashMap 用时 7.366 秒，`std::unordered_map` 是 44.758 秒，差 6 倍；缓存缺失数分别是 3.29 亿和 19.4 亿。
- 一旦数据能塞进缓存（`RegionID` 只有 9040 个唯一值），差距缩到 0.201 秒 vs 0.466 秒——说明 `std::unordered_map` 的主要罪状是缓存不友好，而不是算法复杂度。
- 装载因子 0.5 是 ClickHouse 与各 Google 哈希表的共同选择，Abseil 用了约 0.9；表长取 2 的幂，可用位移替换昂贵的取模。
- 框架基于 policy-based design：hash、allocator、cell、grower、HashTable 各自是模板参数，编译器为每种组合单独生成代码，换来「快速清空的表」「LRU 缓存」「定长小表」「字符串表」「两层表」而没有运行时虚函数开销。

## 导读

这篇文章从设计层面拆解哈希表——这个被称作「数据结构里的天后」（最容易在优化中被塞进 bug）的东西——在 ClickHouse 里是怎么被量产出来的。作者先说明哈希表在数据库中的两处主战场（`GROUP BY` 与 `JOIN`），再逐个讨论四个关键设计决策：哈希函数、冲突解决、扩容策略、以及单元在内存中的排布方式，并用真实数据集上的基准说明「为什么大多数网上流传的哈希表基准不可信」。最后落到 C++ 实现：一套 policy-based 模板框架如何用「零开销抽象」从同一份代码生成截然不同的哈希表。读完你会知道什么时候该用哪种结构，以及为什么「快」往往等于「缓存友好」。

---

![hash_tables_clickhouse.png](https://clickhouse.com/uploads/hash_tables_clickhouse_1dffaa82f5.png)

## 引言

哈希表是数据结构里的天后。没有哪种数据结构像它一样，在优化过程中有这么多引入 bug 的机会。本文探讨 ClickHouse 里如何使用哈希表。我们会展示现代 C++ 中零开销抽象是怎么工作的，以及如何用几个小技巧从同一份代码库里得到各种各样的数据结构。基于共同的构件，我们可以做出能快速清空的哈希表、多种 LRU 缓存、不带哈希的查找表，以及面向字符串的哈希表。我们也会说明如何在特定场景下确保最佳性能，以及在做性能测试时如何避免犯错。这些就是我们在 ClickHouse 钟爱的底层优化！

先讨论为什么需要哈希表、它在数据库里能用在哪些地方、如何把它做到最优。然后我们看看网上流传的各种哈希表基准，并解释怎样才算正确地做基准。最后介绍我们的零开销 C++ 框架——它能针对具体使用场景产出理想的哈希表。

## 在 ClickHouse 中的应用

ClickHouse 以能以闪电速度聚合海量数据著称。SQL 中的聚合通过 `GROUP BY` 子句表达。包括 ClickHouse 在内，大多数数据库都用哈希聚合算法的某个变体来实现 `GROUP BY`：输入行被存进一张哈希表，键就是分组列。选对哈希表的类型对性能至关重要，而这取决于分组列的数据类型（定长整数、变长字符串……）、唯一键的数量、总行数以及其他因素。ClickHouse 对 `GROUP BY` 子句有 40 多种不同的优化，每一种都以不同方式使用高度优化的哈希表，并利用一套强大的框架为具体任务生成最合适的哈希表！

如果说我们只有一张哈希表，那是不准确的。我们有很多哈希表，它们围绕一套灵活强大的框架构建。这些变体主要用于执行 `GROUP BY` 和 `JOIN` 操作。

![哈希表的主要方法](https://clickhouse.com/uploads/hash_table_main_methods_2fa4b9550e.png)

哈希表是一种为插入、查找、删除提供常数平均性能的数据结构。在 `GROUP BY` 聚合场景下，删除对我们并不重要。

![简单哈希表示意](https://clickhouse.com/uploads/Hash_table_simple_ba2d7c7caf.png)

来看上面的示意图。大多数开发者是在早期的计算机课程里学到哈希表结构的：取一个要插入的键，用哈希函数做哈希，再用数组长度取余算出插入位置。

## 哈希表的设计

哈希表在不同层次上需要做许多设计决策，是一种微妙而复杂的数据结构。每个决策本身都会带来重要影响，而多个决策之间的相互作用还会产生额外后果。设计阶段的失误会让实现变得低效，性能明显变慢。一张哈希表由哈希函数、冲突解决方式、扩容策略，以及单元在内存中排布的各种可能性组成。

### 选择哈希函数

先从选哈希函数开始。这是一个非常重要的设计决策，而很多人常在这里犯错，原因是[可选项太多](https://clickhouse.com/docs/en/sql-reference/functions/hash-functions)，它们看起来都能产出同样好的随机值。这里梳理一下决策过程中的主要问题。

首先，对整数类型，很多人习惯用恒等哈希（identity hash）。这是错的：真实数据的分布并不均匀，会导致大量冲突。其次，有些哈希函数是针对整数优化的，如果你的数据允许，就用它们而不是通用哈希函数。还有，除非你预期会被攻击，否则不要用各种密码学哈希函数，因为它们的计算成本更高。举例来说，假设你用密码学的 SipHash，吞吐约 1 GB/s，而 CityHash 约 10 GB/s，这意味着你整张表的吞吐会被限制在 1 GB/s。

另外，不要用 FNV1a 这类遗留哈希函数，它们又慢、分布又相对竞争对手更差。这个函数被用在 GCC 标准库里，且已被弃用。GitHub 上的 [SMHasher 仓库](https://github.com/rurban/smhasher)收录了对各种哈希函数的测试，显示 FNV1a 通不过任何严肃的测试。

在 ClickHouse 里，我们默认使用的哈希函数虽然分布相对较差，但对哈希表是合适的。例如对整数类型我们用 CRC-32C。这个函数只消耗很少的 CPU 时间，而且非常快，因为它可以用[专用指令](https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html#ig_expand=1436&text=crc)实现，只花两到三个周期。对字符串，我们用自己基于 CRC-32C 构建的哈希函数。如果你不想用它，也可以用 [Farm Hash](https://opensource.googleblog.com/2014/03/introducing-farmhash.html) 这类标准实现。

### 冲突解决

![冲突示意](https://clickhouse.com/uploads/Hash_table_simple_2_d1a5ea2784.png)

来谈冲突解决。在任何哈希表里，根据[生日悖论](https://en.wikipedia.org/wiki/Birthday_problem)，总会出现两个相同键落进同一个槽位的情况。假设我们插入了键 K1，它落在表的第三个槽位。现在尝试插入键 K2，按取余结果它也落进同一个槽位，如上图所示。接下来要决定怎么处理。有几种解决办法。

第一种是用[链地址法（chaining）](https://en.wikipedia.org/wiki/Hash_table#Separate_chaining)：表单元里放一个链表或数组，把下一个键放进同一个单元下的底层结构里。

另一种是用[开放寻址（open addressing）](https://en.wikipedia.org/wiki/Hash_table#Open_addressing)：把键放到表中后续的某个槽位。

还有更复杂的方式，比如[布谷鸟哈希（Cuckoo hashing）](https://en.wikipedia.org/wiki/Cuckoo_hashing)或双向哈希。但这些有个问题：通常难以实现，需要额外的内存访问，而且在规模上去之后一般会变慢。举例来说，热路径上哪怕多很多代码，都会显著拖慢哈希表查找。

![链地址法示意](https://clickhouse.com/uploads/Hash_table_simple_chaining_3f8470994c.png)

从最简单的方法——链地址法开始。它为哈希到同一单元的所有键维护一个链表。假设第一个键已插入，第二个键就被追加到第一个键下面的链表里。之后查找时，主单元和它的子链表都会被检查。

`std::unordered_map` 就是这么做的。这个方法为什么低效？因为它不是缓存局部的（cache-local），会造成性能不佳。它的优势在于任何情况下都能工作，而且对所选的哈希函数不太挑剔，即使[装载因子](https://en.wikipedia.org/wiki/Hash_table#Load_factor)很高也能用。但不幸的是，它会极重地压榨分配器，因为在热路径上哪怕只是调用哈希表里的任意函数都极其昂贵。结果就是，所有现代哈希表都采用开放寻址法。

![空键示意](https://clickhouse.com/uploads/Hash_table_simple_null_keys_bb6cd14678.png)

本文要讨论三张值得关注的哈希表：Google Flat Hash Map、Google Abseil Hash Map，以及 ClickHouse 里的哈希表。Abseil 是 Google 较新的框架之一，对哈希表采取了略微不同的思路。这三张表都使用开放寻址法。对这种方法，当第二个键被哈希并落到与第一个键相同的槽位时，我们把它放进数组后面的某个槽位——如上图所示。

下一个槽位的选择取决于很多因素。可以用[线性探测（linear probing）](https://en.wikipedia.org/wiki/Linear_probing)，也就是简单地选下一个槽位。也可以用[二次探测（quadratic probing）](https://en.wikipedia.org/wiki/Quadratic_probing)，以 2 的倍数选下一个槽位：1、2、4、8，依此类推。这带来理想的缓存局部性，因为数据是按缓存行从处理器取出的，这意味着一次哈希键查找只对应一次内存访问。这个方法的主要问题是需要贴合你数据的哈希函数。

设想我们选了一个糟糕的哈希函数。很容易想象会出现某些时刻，数组里形成「粘」在一起的簇。一旦发生这种情况，我们就会开始检查与目标值无关的键。这个方法也不适合大对象，因为大对象会摧毁所有缓存局部性，让它最大的优势荡然无存。那怎么解决这个问题？把大对象序列化到别处，只在哈希表里存指向它们的指针。

另一个非常重要的概念是[扩容（resizing）](https://en.wikipedia.org/wiki/Hash_table#Dynamic_resizing)。首先你要决定扩容多少倍。有两种做法。第一种是按 2 的幂扩容。这个方法好在查表时的除法开销最小，如果表在缓存里，就是纳秒级。如果你不用 2 的幂，就会发生除法，非常昂贵。而如果表长总是 2 的幂，那么为确定哈希值在哈希表中位置所需的昂贵除法（%）就可以[替换成廉价的位移](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Common/HashTable/HashTable.h#L313)（<<）。理论上还有一种做法是用接近 2 的幂同时又是质数的长度，缺点是得想办法避免除法，为此可以用某种常量分支或 `libdivide` 这样的库。

关于装载因子：ClickHouse 和除 Abseil Hash Map 之外的所有 Google 哈希表都用 0.5。这是个很好的装载因子，你自己的哈希表也可以采用。Abseil Hash Map 用了约 0.9。

![开放寻址示意](https://clickhouse.com/uploads/Hash_table_simple_open_address_7ad7589e6c.png)

最有意思的是单元在内存中的排布方式，这里的决策对保持哈希表可用至关重要。

为什么需要特别的方式来安排单元在内存中的位置？任何人第一次尝试写自己的开放寻址哈希表时，都会遇到这样的处境：你写着代码，试着插入并处理「第二个键落进第一个槽位、发生冲突」的情况。接下来要决定怎么办。

首先，我们得遍历单元，判断每个单元是空的、可以写入，还是已经被删除。假设内存已初始化，我们需要能区分单元为空（未赋值，或删除后为空）与单元真的存了一个 Null 值——例如 ClickHouse 支持可空类型。

![非线性开放寻址示意](https://clickhouse.com/uploads/Hash_table_simple_open_address_non_linear_87be12499f.png)

这种情况下有几种选项。第一种是要求哈希表使用者提供一个键值来表示空单元，再提供一个墓碑（tombstone）键表示已删除的单元。这些值永远不会被用户插入哈希表（不在真实数据里），因此可以用来标识空或已删除。

![空键标记示意](https://clickhouse.com/uploads/Hash_table_simple_null_keys_bb6cd14678.png)

Google Flat Hash Map 用的就是这个方法。它的主要缺点是必须让使用者挑一个不会出现在自己数据里的键。有时容易找，有时很难，而且总体上让 API 变复杂了。上图大致展示了这一点：哈希表里有若干槽位，一些是空键，一些是墓碑。这样我们就能安全地判断某个槽位是空的。

![Null 检查示意](https://clickhouse.com/uploads/Hash_table_simple_null_check_168201b366.png)

我们在 ClickHouse 用的是一种更高级的方法，如上图所示。我们不在哈希表里保存 Null 单元。我们为 Null 元素准备了一个特殊单元，单独存放。在插入或查找哈希表之前，先判断值是否为 Null 并单独处理。缺点是多出一个分支，但实践中 CPU 的分支预测器非常擅长隐藏这点额外开销，性能并不受影响。

![Google 版本示意](https://clickhouse.com/uploads/Hash_table_simple_google_version_a13fb37875.png)

还有一种相当复杂的方法，用在 Google 最新的哈希表里。要理解它，得从更简单的情形推起。例如，我们想在某个地方保存「单元是已删除还是空」的信息。如果把它写进哈希表本身，就会浪费额外内存。所以可以把它存在别处，比如某些元数据里。

但既然只需要两个 bit，为这点信息花掉整字节又太贵。Google 的实现里，用哈希函数的高 53 位去搜索带元数据的单元，哈希函数的低位则存在元数据里。

这有什么用？我们可以把这些数据放进寄存器，非常快地判断是否应该查看相关的单元——例如用 SSE 指令。

## 基准测试

![哈希表基准](https://clickhouse.com/uploads/hash_table_benchmarks_69ac613223.png)

如果你想知道哪张哈希表最好，会发现网上每两个人里就有一个写过「自己最快的哈希表」。但深挖下去就会发现不是这么回事。很多基准没有覆盖重要方面，也没有使用具体场景，因此根本无法判断这张表到底快不快。

基准的主要问题是什么？它们常常不是跑在真实数据上，而是跑在随机数上。随机数的分布与真实数据不符。另外，很多基准没有考虑具体场景。同样常见的是不公开基准代码，只展示各种图表，让人无法复现。

基准应该怎么做？要在真实数据、真实场景上做。在 ClickHouse 里，真实场景就是数据聚合，而数据本身取自[网络分析数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/metrica)，你可以从我们网站下载。

现在来看看基准，分析不同设计决策如何影响哈希表性能。

下面的结果基于 `WatchId` 列，其中包含约 `2,071,4865` 个唯一值。这些值放不进 CPU 缓存，占用约 600 MB，因此必然访问主存。这里的耗时是聚合所有值的总运行时间。

|      哈希表      | 耗时（秒）  |
|:------------------:|----------------|
| ClickHouse HashMap | 7,366 secs     |
|   Google DenseMap  | 10,089 secs    |
|   Abseil HashMap   | 9,011 secs     |
| std::unordered_map | 44,758 secs    |

看这个基准会发现，ClickHouse 的哈希表与其他现代哈希表远远领先于 `std::unordered_map`。为什么？因为如前所述，`std::unordered_map` 不是缓存局部的，这些数据不会落在 L1/L2 这类缓存里。可以用 `perf stat` 确认我们的假设：`std::unordered_map` 有更多缓存缺失，因此更慢。

|      哈希表      | 缓存缺失数  |
|:------------------:|---------------|
| ClickHouse HashMap | 329,644,616   |
|   Google DenseMap  | 383,350,820   |
|   Abseil HashMap   | 415,869,669   |
| std::unordered_map | 1,939,811,017 |

![延迟对比](https://clickhouse.com/uploads/hash_table_latency_4319105d3e.png)

我们也可以看一些数字，确认访问主存相比 L1/L2 缓存的代价更高。由此可以假设：一张哈希表要跑到最高速度，必须针对缓存局部性做优化。

换一个基准，让所有数据都进缓存。这种情况下 `std::unordered_map` 就没那么慢了。这里用 `RegionID` 列，其值在一组 9040 个唯一值中重复，能塞进 L1/L2 缓存。

|      哈希表      | 耗时（秒）  |
|:------------------:|-------------|
| ClickHouse HashMap | 0.201s      |
|   Google DenseMap  | 0.261s      |
|   Abseil HashMap   | 0.307s      |
| std::unordered_map | 0.466s      |

{{< figure src="/images/posts/clickhouse/blog-0511-hash-tables-in-clickhouse-and-zero-cost-abstractions/01-flow.svg" caption="哈希表的三层设计决策：哈希函数决定 CPU 成本、冲突解决方式决定缓存局部性（链地址法 vs 开放寻址）、扩容策略决定取模能否退化成位移；三者叠加决定了最终的查找吞吐。" >}}

## C++ 哈希表设计

到目前为止，我们关注的是解决方案的算法设计。但要让它真正跑得好，还需要一个灵活强大的 C++ 封装。

我们的哈希表封装采用 policy-based design，也就是每个设计选择都成为哈希表接口的独立部分。主要接口包括哈希函数、分配器、单元（表里的关键元素）、grower（扩容策略的接口），以及把所有组件组合起来的哈希表本身。

先从哈希函数开始。它用的接口与 C++11 引入的 `std::hash` 相同，没有新东西。

```c++
template <typename T>
struct Hash {
    size_t operator () (T key) const
    {
        return DefaultHash<T>(key);
    }
};
```

分配器是标准库分配器接口的轻微改动版本，因为我们的版本支持 `realloc`。为什么需要 `realloc`？在 Linux 上，大规模哈希表我们用 `mmap` 和 `mremap`。要支持这一点，接口里就必须提供 `realloc` 方法。

下面这个分配器为大块内存使用 `mmap` 和 `mremap`。

```c++
class Allocator
{
    void * alloc(size_t size, size_t alignment);
    void free(void * buf, size_t size);
    void * realloc(void * buf, size t old size, size_t new size);
};
```

还有一个分配器，在为它使用自定义策略时，会从栈上分配内存。

```c++
AllocatorWithStackMemory<HashTableAllocator, initialbytes>
```

哈希表的单元是一等公民：可以往里写哈希、从里面读哈希、判断它是否为空。单元本身还能为哈希表提供信息，也就是说它知道自己处于什么状态，因为它是按状态参数化的。

```c++
template <typename Key, typename Mapped, typename HashTableState>
struct HashTableCell {
    ...
    void setHash(size_t hash_value);
    size_t getHash(const Hash & hash) const;
    bool isZero(const State & state);
    void setZero();
    ...
};
```

下面是扩容策略的接口，包含在哈希表中获取位置、移动到下一个元素、检查插入下一个元素是否会导致表溢出，以及自身扩容这几个方法。把它们定义在代码里：

```c++
struct HashTableGrower
    size_t place(size_t x) const;
    size_t next(size_t pos) const;
    bool willNextElementOverflow() const;
    void increaseSize();
};
```

哈希表由 C++ 模板生成，通过继承把这些接口组合起来。与运行时用虚函数做组合不同，[这个做法](https://github.com/ClickHouse/ClickHouse/blob/23.4/src/Common/HashTable/HashTable.h#L444)能保证最优性能，因为编译器可以针对每一张生成的哈希表单独优化。

```c++
template
<
    typename Key,
    typename Cell,
    typename Hash,
    typename Grower,
    typename Allocator

>
class HashTable :
    protected Hash,
    protected Allocator,
    protected Cell::State;
    protected ZeroValueStorage<Cell::need_zero_value_storage, Cell>
```

举例来说，零值存储（zero-value storage）怎么用？如果某个基类不含数据，我们就不为保存它浪费额外内存。前面提到 ClickHouse 会把零值单元单独生成并放到特殊的零值存储里，但这只在某些情况下必要。假设不需要，零值存储就是一个什么都不做的特化，编译器会把多余代码删掉，不会有任何变慢。

```c++
template ‹bool need_zero_value_storage, typename Cell>
struct ZeroValueStorage;

template <typename Cell>
struct ZeroValueStorage<true, Cell>
{
    ...
};

template <typename Cell>
struct ZeroValueStorage<false, Cell>
{
    ...
};
```

自定义扩容策略能带来什么？一个定长、且不做哈希冲突解决的扩容策略，生产出的哈希表完全适合缓存最近的元素。用一个步长不等于 1 的扩容策略，就能得到比如二次探测，这在检验各种基准时很方便。

在单元里保存状态的能力，让我们能把有用信息存在单元中，比如哈希值。这有什么用？对字符串哈希表来说，可以避免重复计算哈希函数。

```c++
struct HashMapCellWithSavedHash : public HashMapCell
{

    size_t saved_hash;
    void setHash(size_t hash_value) { saved_hash = hash_value; }
    size_t getHash(const Hash &) const { return saved_hash; }

};
```

我们还可以做一张能快速清空的哈希表。当我们有一张巨大的哈希表、已经填满数据、现在想复用它时，这就很有用。要删除表里所有元素，我们把表的版本号当作状态——既存在单元里，也存在表本身。检查单元是否为空时，只比较单元的版本号和表的版本号。需要快速删除时，把表版本号加一即可。这比逐个删除单元性能更好，因为那需要遍历整张表并引发大量缓存缺失，导致性能很差。

```c++
strut FixedClearableHashMapCell
{
    strut ClearableHashSetState
    {
        UInt32 version = 1;
    };

    using State = ClearableHashSetState;

    UInt32 version = 1;

    bool isZero(const State & st) const { return version ! = st.version; }

    void setZero() { version = 0; }

}
```

另一个有趣的技巧是 LRU 缓存，即 [LRU 淘汰策略](https://www.educative.io/implement-least-recently-used-cache)的一种实现。通常它由一条双向 LRU 链表加一张哈希表实现，哈希表提供从键到链表中位置的快速映射。每次访问某个键，都要把对应值移到链表的「最近使用」端并更新哈希表里的映射。如果某个元素还不在 LRU 缓存里，就淘汰链表「最久未用」端的元素并插入新元素。链表满时从头部移除元素，这样链表里始终是最新的元素。

用独立链表加哈希表来实现 LRU 缓存并不是最优的，因为它用了两个容器。在 ClickHouse 里，我们想清楚了怎么在单个容器里做到。在哈希表单元里存指向下一个和上一个元素的指针，于是双向链表就长在哈希表内部。

```c++
struct LRUHashMapCell
{
    static bool constexpr need_to_notify_cell_during_move = true;

    static void move(LRUHashMapCell * old_loc, LRUHashMapCell * new_loc);

    LRUHashMapCell * next = nullptr;

    LRUHashMapCell * prev =  nullptr;

};
```

要实现这一点，我们存两个指针并使用 Boost Intrusive 库。下面展示其中最重要的部分。我们做一个 intrusive list 并当作链表使用：只要在单元里声明了指向下一个和上一个元素的指针，就足以在单元之上构造出 intrusive list。

```c++
using LRUList = boost:: intrusive:: list
    <
        Cell,
        boost::intrusive::value_traits<LRUHashMapCellIntrusiveValueTraits>,
        boost::intrusive::constant_time_size<false>
    >;

LRUList ru_list ;
```

针对各种场景我们还有几种专用哈希表。例如 small table 是一张「本质上是数组」的哈希表。它有什么用？它放在 L1 缓存里，并实现了哈希表接口。需要实现简单算法时很有用。

```c++
template <typename Key, typename Cell, size_t capacity>
class SmallTable : protected Cell:: State
{

    size_t m_size = 0;
    Cell buf[capacity];
    ...
}
```

还有一张更有意思的哈希表——[字符串哈希表](https://www.mdpi.com/2076-3417/10/6/1915)。它是一位来自中国的研究生贡献给我们的。它由四张面向不同长度字符串的哈希表组成，使用不同的哈希函数。具体来说：

- 面向 0–8 字节的字符串
- 面向 9–16 字节的字符串
- 面向 17–24 字节的字符串
- 面向大于 24 字节的字符串

另一张非常有意思的哈希表是两层哈希表。它由 256 张哈希表组成。如果你不是哈希表爱好者，可能会问这有什么必要？举例来说，当我们做 `GROUP BY` 操作时，希望多线程并行。因此需要先填充各自的表再合并。我们可以用无锁哈希表，但我们团队没人喜欢无锁，所以我们用两层哈希表。

它的工作方式是在每个线程里创建两层哈希表。例如有四个流，我们就得到一个 256 列（表）× 4 行（流）的矩阵。我们把数据插入其中某张表。分配逻辑如下面的公式所示。需要合并表时，我们用最小的同步开销按列合并。最终这里没有任何变慢。

```c++
size_t getBucketFromHash(size_t hash_value) {

    return (hash_value >> (32 - BITS_FOR_BUCKET)) & MAX_BUCKET;

}
```

所以，我们自己写了一套相当灵活强大的[框架](https://github.com/ClickHouse/ClickHouse/blob/master/src/Common/HashTable/HashTable.h)来构造哈希表。从它出发，[你可以](https://github.com/ClickHouse/ClickHouse/blob/master/src/Common/examples/integer_hash_tables_benchmark.cpp)得到面向不同场景的哈希表。

我想坦白一件事：我真的很喜欢哈希表。如果有人能改进我们的基准——比如做出一张比我们更快的哈希表——我们会送上独一无二的「ClickHouse 不减速」连帽衫！

> 💡 **译注**：为什么「零开销抽象」在这里不是营销词，而是硬性要求？因为哈希表是 `GROUP BY` 的内层循环，每插入一行都要走一次查找、探测、写入。如果这几个步骤通过虚函数或多态分发，每次调用都有一次无法内联的间接跳转，分支预测器也跟着失效，这在数十亿行的量级上会被放大成几倍的差距。policy-based design 把每个选择变成模板参数，编译器在编译期就知道具体类型，探测循环可以被完全内联并针对该类型重排指令——「用抽象写代码，但不为抽象付运行时成本」，代价是编译期代码量膨胀和错误信息变得难读。

## 总结

- **先看缓存，再看算法**：同一个哈希表在「数据 600 MB、放不进缓存」和「9040 个唯一值、全在缓存」两种情形下与 `std::unordered_map` 的差距分别是 6 倍和 2.3 倍。评估任何哈希表前，先确认你的数据规模落在哪个区间。
- **哈希函数是被低估的性能杠杆**：SipHash 的 1 GB/s 会成为整表吞吐上限，这是「安全」与「快」的直接交换；整数默认用 CRC-32C 是因为它可用专用指令在 2–3 个周期完成。
- **网上大多数哈希表基准不可复现**：随机数分布不等于真实分布、不给场景、不贴代码。要复现结论，请用真实数据集（作者用的是 ClickHouse 官网的 metrica 网络分析数据集）。
- **空单元 / 墓碑的表示法有三代**：使用者提供哨兵键（Google Flat Hash Map，API 复杂）→ 单独存放零值单元外加一次分支（ClickHouse，分支预测器吃掉成本）→ 把状态压到哈希高位放进元数据并用 SSE 批量检查（Google 最新实现）。
- **抽象可以零开销，但要在编译期完成**：hash、allocator、cell、grower 全是模板参数，换来快速清空表（版本号比较代替遍历删除）、单容器 LRU（单元里存前后指针）、定长小表、四段式字符串表、以及按哈希高位分桶的两层表。
- 一句话概括：哈希表的性能几乎总是「缓存局部性 + 哈希函数成本」的乘积，而这套 C++ 框架的本质是把这两个变量都变成编译期可选项。
