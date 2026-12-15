# 在 ClickHouse 中加速 LZ4

> 原文标题：Speeding up LZ4 in ClickHouse
> 原文链接：https://clickhouse.com/blog/lz4-compression-in-clickhouse
> 发布日期：2023-04-11
> 原文作者：Alexey Milovidov

---

## 核心要点

- LZ4 解压之所以常出现在 profiler 顶部，不是因为它慢（单核 1–3 GB/s），而是因为它的 CPU 开销几乎正比于**解压后**的数据量，而 ClickHouse 又要按列解压大量数据。
- ClickHouse 试验了三处改造：拷贝粒度从 8 字节提升到 16 字节、`offset < 16` 的重叠拷贝改用 SSSE3 的 `pshufb` 指令、去掉一次边界检查；在现代 x86 上解压速度提升 **12–20%**，个别数据集翻倍。
- 四种变体（8/16 字节 × 是否 shuffle）的最优选择**取决于 CPU 型号与压缩比**，因此最终用「多臂老虎机」（Thompson Sampling）在运行时随机试探并逐步收敛到最优变体。
- 在 12 种 x86 CPU 加 Cavium ThunderX2（AArch64）共 13 台服务器、每台 256 个 100 MB 数据集、6 种变体、跑 10 轮，共得到 199,680 个结果；自适应（bandit）变体在所有现代 CPU 上都优于预先选定的最佳固定变体。
- 作者对实用价值的判断很克制：查询整体只快几个百分点；对冷数据的热点查询，把 LZ4 换成 ZStandard level 1 往往比优化解压更划算。

## 导读

这篇文章在回答一个很具体的困惑：既然 LZ4 号称单核每秒能解压 1–3 GB，为什么 ClickHouse 的 profiler 里 `LZ_decompress_fast` 还总是排在前列？作者从 LZ4 的块格式讲起，一路拆到 SIMD 指令 `pshufb` 和哈希表（cache table）层面，解释「拷贝 8 字节还是 16 字节」这种看似微小的选择为什么依赖 CPU 型号。真正有价值的部分不是那 12–20% 的提升数字，而是作者如何用多臂老虎机在无法预先确定最优解的情况下做运行时自适应，以及他最后为什么仍然承认这项工作的实际收益有限。读者能拿到的是：压缩算法选型的判断框架、`memcpy` 为什么不能直接用的底层原因，以及「优化对了地方也未必加速查询」这个经常被忽略的结论。

---

> **注**：这篇博客最初发表于 2019 年。我们重新发布，是为了纪念 LZ 系列算法的作者 [Abraham Lempel](https://en.wikipedia.org/wiki/Abraham_Lempel) 与 [Jacob Ziv](https://en.wikipedia.org/wiki/Jacob_Ziv)——他们不久前相继离世。

> **注**：人们很容易以为每个新特性都是独创的，每个新版本都将改变市场。然而作为一个行业，我们站在巨人的肩上。Jacob 对信息论的贡献（远不止压缩算法）过去是、将来也仍是一代代从业者与研究者的灵感来源。

## 引言

当你在 ClickHouse 里跑查询时，可能会注意到 profiler 经常把 `LZ_decompress_fast` 函数显示在靠前的位置。这是怎么回事？这个问题让我们开始琢磨：怎样选出最好的压缩算法。

ClickHouse 以压缩形式存储数据。执行查询时，ClickHouse 会尽量少做事，以节省 CPU 资源。在很多情况下，所有可能耗时的计算都已经充分优化过了，而且用户还写了一条考虑周到的查询。那么剩下的就只有解压。

![lz4_resources.png](https://clickhouse.com/uploads/lz4_resources_95ea1ddc5c.png)

那么为什么 LZ4 解压会变成瓶颈？LZ4 看起来是个[极其轻量的算法](https://github.com/lz4/lz4/)：每个处理器核心的数据解压速率通常在 1 到 3 GB/s 之间，具体取决于数据。这比典型的磁盘子系统快得多。而且我们会用上所有可用 CPU 核心，解压能在全部物理核心上线性扩展。

然而有两点需要记住。第一，压缩数据是从磁盘读的，但解压速度是按**未压缩**数据量给出的。如果压缩比足够大，从磁盘上几乎读不到什么数据；但解压出来的数据会很多，这自然影响 CPU 利用率——就 LZ4 而言，解压所需的工作量几乎正比于解压后数据本身的体积。

第二，如果数据被缓存了，你可能根本不需要从磁盘读。你可以依赖 page cache，也可以用自己的缓存。在列式数据库里缓存效率更高，因为只有常用列会留在缓存中。这就是为什么在 CPU 负载层面，LZ4 常常显得是瓶颈。

这又引出两个问题。第一，既然解压拖慢了我们，那到底还值不值得压缩？但在实践中这个揣测并不成立。ClickHouse 提供若干压缩选项，主要是 LZ4 和 [Zstandard](https://github.com/facebook/zstd/)。默认使用 LZ4。切到 Zstandard 会让压缩更强也更慢。但当时并没有完全关闭压缩的选项，因为 LZ4 被认为提供了「可以一直用下去」的合理最小压缩。（这也正是我喜欢 LZ4 的原因。）

后来 [ClickHouse telegram 支持群](https://t.me/clickhouse_en)里出现了一位神秘陌生人，他说自己有非常快的磁盘子系统（NVMe SSD），解压是唯一拖慢他查询的因素，所以如果能不以压缩形式存数据就好了。我回复说我们没有这个选项，但加上去很容易。几天后我们收到一个 pull request，实现了 `none` 压缩方法。我请这位贡献者回报这个选项到底帮他加速了多少查询。回复是：这个新特性在实践中毫无用处，因为未压缩数据占用的磁盘空间太大，那些 NVMe 盘根本装不下。

随之而来的第二个问题是：既然有缓存，为什么不干脆用缓存来存已经解压的数据？这是一个可行的方案，在很多情况下能免掉解压。ClickHouse 确实有这样的缓存：[解压块缓存](https://clickhouse.com/docs/en/operations/settings/settings#setting-use_uncompressed_cache)。但可惜的是，为此浪费大量 RAM 并不划算。所以通常只有在小的、顺序执行的、使用几乎相同数据的查询上才有意义。

因此我们的结论是：始终优先以压缩格式存储数据。永远以压缩格式把数据写到磁盘上。通过网络传输数据时也开压缩。在我看来，即使是在没有超售的 10 GB 单数据中心网络内部传输数据，默认压缩也是合理的；而跨数据中心传输不加压缩则是完全不可接受的。

> 💡 **译注**：这里的关键不是「压缩对不对」，而是「该为多少次解压付出一次压缩的代价」。在 ClickHouse 里，同一份列数据会被反复扫描成百上千次，压缩省下的不仅是磁盘空间，更是每次扫描要搬进 CPU 的字节数——省 IO 就等于省 CPU。反过来，当一份数据只被读一次（比如冷数据扫一次就丢），压缩就变成了纯粹的额外开销，这也是后文作者建议对冷数据换 ZStandard、甚至考虑别的策略的原因。

## 为什么选 LZ4？

为什么选 LZ4？难道不能选更轻量的？理论上可以，这个想法不错。但先看看 LZ4 属于哪一类算法。

首先，它是通用算法，不针对数据类型做适配。比如你事先知道要处理一个整数数组，可以用某个 VarInt 算法，这样能更有效地利用 CPU。其次，LZ4 并不过度依赖对数据模型的假设。假设你有一串有序的传感器数值时间序列和一个浮点数数组，如果你把这一点考虑进去，就可以先算这些数之间的 delta，然后再用通用算法压缩，从而得到更高的压缩比。

用 LZ4 处理任何字节数组或文件都不会有问题。当然它确实有专门化（后面会讲），在某些情况下用它也毫无意义。但如果把它称为通用算法，那也基本符合事实。需要指出的是，得益于其内部设计，LZ4 自动把 [RLE](https://en.wikipedia.org/wiki/Run-length_encoding) 算法作为特例实现了。

然而更重要的问题是：在综合速度与压缩强度上，LZ4 是不是这一类里最最优的算法。最优算法被称为帕累托前沿（Pareto frontier），意思是没有任何其他算法在某一方面确定更好而在其他方面不更差（并且在各种数据集上也是如此）。有些算法更快但压缩比更小，另一些压缩更强但压缩或解压更慢。

老实说，LZ4 并不真正在帕累托前沿上——有些选项就是比它好上一点点。例如看看一位昵称为 [powturbo](https://github.com/powturbo) 的开发者做的 [LZTURBO](https://sites.google.com/site/powturbo/)。多亏了 [encode.su](https://encode.su/) 社区（最大、可能也是唯一的数据压缩论坛），这些结果可靠性毋庸置疑。可惜这位开发者不分发源码或二进制，只有少数人能拿到用于测试，或者要花很多钱。另外还可以看看 [Lizard](https://github.com/inikep/lizard/)（以前的 LZ5）和 [Density](https://github.com/centaurean/density)。在选定某个压缩级别时，它们可能比 LZ4 略好。还有一个非常有意思的选项是 [LZSSE](https://github.com/ConorStokes/LZSSE/)。但请先把本文读完再去看它。

## LZ4 如何工作

我们大体看一下 LZ4 是怎么工作的。它是 LZ77 算法的一种实现。L 和 Z 代表两位开发者的名字（Lempel 和 Ziv），77 指 1977 年，该算法在那一年发表。它还有许多其他实现：QuickLZ、FastLZ、BriefLZ、LZF、LZO，以及使用低压缩级别的 gzip 和 zip。

用 LZ4 压缩后的数据块由一系列两种类型的条目（命令或指令）组成：

1. Literal（字面量）："把接下来的 N 个字节原样拷贝到结果里"。
2. Match（匹配）："从解压结果中、相对当前位置的 offset 处开始，取 N 个字节"。

示例。压缩前：

```
Hello world Hello
```

压缩后：

```lang-none
literals 12 "Hello world " match 5 12
```

如果我们取一个压缩块，让游标在其中迭代并执行这些命令，就会得到原始的未压缩数据。

所以数据基本上就是这样被解压的。基本思路很清楚：为了做压缩，算法用 match 来编码重复出现的字节序列。

一些特性也清楚了。这个面向字节的算法并不解剖单个字节，它只整体拷贝字节。这就是它与熵编码的区别。例如 [zstd](https://github.com/facebook/zstd/) 是 LZ77 与熵编码的组合。

注意压缩块的大小不应太大。选择这个大小的目的是：避免解压时浪费大量 RAM、避免过度拖慢压缩文件中的随机访问（压缩文件由大量压缩块组成），有时还为了块能塞进 CPU 缓存。例如你可以选 64 KB，这样压缩数据与解压数据的缓冲区能放进 L2 缓存并且还剩一半空间。

如果我们需要压缩更大的文件，可以把压缩块拼接起来。这对在每个压缩块旁存储额外数据（比如校验和）也很方便。

match 的最大 offset 是有限制的。在 LZ4 中这个限制是 64 KB。这个量被称为滑动窗口（sliding window）。这意味着 match 只能从游标之前 64 KB 的窗口里找，而窗口会随游标前进一起滑动。

现在看看怎么做压缩，换句话说，怎么在文件里找到匹配的序列。你总是可以用后缀树（suffix trie）——如果你真的听过这玩意那很棒。有些方法保证在压缩后于前面的字节中找到最长匹配。这叫最优解析（optimal parsing），对固定格式的压缩块来说它能给出接近最佳的压缩比。但还有更好的做法，比如找一个「足够好」而不必是最长的匹配。最高效的找法是使用哈希表。

为此，我们让游标遍历原始数据块，取游标之后的几个字节（比如 4 个字节）。对它们做哈希，把「从块起始处开始的偏移」（也就是这 4 个字节的出处）放进哈希表。数值 4 被称为「min-match」——用这个哈希表，我们至少能找到 4 字节的匹配。

如果我们查哈希表，发现里面已经有一条匹配记录，且 offset 不超过滑动窗口，就去检查那 4 个字节之后还有多少字节能匹配上。也许还能匹配更多。也有可能哈希表里发生了冲突、什么都没匹配上，但这没什么大不了的。你只要用新值替换哈希表里的值就行。哈希表冲突只会导致压缩比略低，因为可用的匹配变少了。顺便说一下，这种哈希表（大小固定、不解决冲突）被称为「cache table」。这个名字很贴切，因为发生冲突时 cache table 就直接把旧条目忘掉了。

> **注**：留一道题给细心的读者。假设数据是一个小端格式的 UInt32 数组，表示自然数序列的一部分：0、1、2……请解释为什么这份数据用 LZ4 压缩后并不变小（压缩后的大小于未压缩数据相比并没有减小）。

> 💡 **译注**：这道题的答案藏在 LZ4 的匹配规则里。自然数序列的小端表示中，相邻元素的低字节变化很快、高位字节大量重复，但 LZ4 的匹配是**字节级**的、且要求连续 4 字节以上完全一致——在 4 字节对齐的定长编码里，这种「跨元素的部分重复」很难形成长度 ≥ 4 且落在 64 KB 窗口内的连续匹配。于是就变成了「几乎全是 literal」，而 literal 还要额外承担长度与 offset 的编码开销，结果自然不比原数据小。这也解释了为什么 ClickHouse 的列压缩对整数列会先做 delta / T64 之类的变换，而不是直接把原始字节丢给 LZ4。

## 如何把一切加速

所以我想加速 LZ4 解压。先看看解压循环长什么样。伪代码如下：

```
while (...)
{
    read(input_pos, literal_length, match_length);

    copy(output_pos, input_pos, literal_length);
    output_pos += literal_length;

    read(input_pos, match_offset);

    copy(output_pos, output_pos - match_offset,
        match_length);
    output_pos += match_length;
}
```

LZ4 格式的设计让压缩文件里 literal 与 match 交替出现。显然 literal 总是排在最前（因为一开始根本没地方可以取 match）。因此它们的长度被一起编码。

实际上比这还要复杂一点。先从文件里读一个字节，然后把它拆成两个 nibble（半字节），其中装着 0 到 15 的编码数值。如果对应的数值不是 15，就认为它分别是 literal 和 match 的长度。如果正好是 15，说明长度更长，会在后续字节里编码：再读一个字节，把它的值加到长度上；如果它等于 255，就对下一个字节重复同样操作。

注意 LZ4 格式的最大压缩比到不了 255。另一个没用的观察是：如果你的数据冗余度很高，用 LZ4 压两次会提高压缩比。

当我们读出一个 literal 的长度（以及随后的 match 长度和 match offset）后，只要拷贝两块内存就足以完成解压。

### 如何拷贝一块内存

看起来你只要用专门拷贝内存块的 `memcpy` 函数就行。但这不是最优做法，也不太合适。

用 `memcpy` 不够最优，原因在于：

1. 它通常位于 libc 库中（而 libc 通常是动态链接的，所以 `memcpy` 调用要通过 PLT 间接进行）。
2. 如果长度参数在编译期未知，编译器不会内联它。
3. 为了正确处理「不是机器字长或寄存器长度整数倍」的剩余部分，它会花很大力气。

最后一点最重要。假设我们让 `memcpy` 函数精确拷贝 5 个字节。如果能直接用两条 `movq` 指令一次拷 8 字节，那就太好了。

```
Hello world Hello wo...
^^^^^### - src
            ^^^^^### - dst
```
（`^` 是实际需要拷贝的 5 字节，`#` 是多拷的 3 字节）

但这样一来我们会多拷 3 个字节，也就是说会写到缓冲区边界之外。`memcpy` 函数没有权限这么做，因为它可能覆盖程序中的其他数据，导致内存踩踏（memory stomping）缺陷。而且如果我们写到未对齐的地址，这些多余字节可能落到未分配的虚拟内存页上，或落到没有写权限的页上。那会给我们一个段错误（这是好事）。

但在我们的场景里，几乎总是可以多写几个字节。只要多余字节完全落在输入缓冲区内部，我们就可以多读它们。在同样条件下，我们也可以把多余字节写到输出缓冲区，因为下一轮迭代反正会覆盖它们。

这个优化已经在 LZ4 的原始实现里了：

```c++
inline void copy8(UInt8 * dst, const UInt8 * src)
{
    memcpy(dst, src, 8);    /// Note that memcpy isn't actually called here.
}

inline void wildCopy8(UInt8 * dst, const UInt8 * src, UInt8 * dst_end)
{
    do
    {
        copy8(dst, src);
        dst += 8;
        src += 8;
    } while (dst < dst_end);
}
```

要利用这个优化，我们只需要确保离缓冲区边界足够远。这不应该有额外成本，因为我们本来就在检查缓冲区是否越界。而最后几个字节——也就是「剩余」数据——可以在主循环之后处理。

不过还有几个细微之处。循环中出现两次拷贝：一次 literal、一次 match。但当使用 `LZ4_decompress_fast` 函数（而非 `LZ4_decompress_safe`）时，检查只在需要拷贝 literal 时执行一次。拷贝 match 时不检查，但 [LZ4 格式规范](https://github.com/lz4/lz4/blob/master/doc/lz4_Block_format.md)提供了可以避开检查的条件：

- 最后 5 个字节永远是 literal。
- 最后一个 match 必须至少从块结束前 12 字节处开始。
- 因此，小于 13 字节的块无法被压缩。

经过特别构造的输入数据可能导致内存破坏。如果你使用 `LZ4_decompress_fast` 函数，就需要针对坏数据的防护。至少应该为压缩数据计算校验和。如果你需要防黑客，就用 `LZ4_decompress_safe` 函数。其他选择：拿密码学哈希函数当校验和（虽然这很可能毁掉性能）；为缓冲区分配更多内存；用单独的 `mmap` 调用分配缓冲区内存并创建 guard page。

当我看到拷贝 8 字节数据的代码时，立刻会想：为什么偏偏是 8 字节。你可以用 SSE 寄存器一次拷 16 字节：

```c++
inline void copy16(UInt8 * dst, const UInt8 * src)
{
#if __SSE2__
    _mm_storeu_si128(reinterpret_cast<__m128i *>(dst),
        _mm_loadu_si128(reinterpret_cast<const __m128i *>(src)));
#else
    memcpy(dst, src, 16);
#endif
}

inline void wildCopy16(UInt8 * dst, const UInt8 * src, UInt8 * dst_end)
{
    do
    {
        copy16(dst, src);
        dst += 16;
        src += 16;
    } while (dst < dst_end);
}
```

同样的道理对 AVX 的 32 字节拷贝、AVX-512 的 64 字节拷贝也成立。此外你还可以把循环展开若干次。如果你看过 `memcpy` 的实现，用的正是这种做法。（顺便说，编译器在这种情况下不会自动展开或向量化循环，因为那需要插入笨重的检查。）

为什么 LZ4 的原始实现没这么做？首先，不确定这是更好还是更差。实际收益取决于要拷贝的块大小，如果都很短，那就是白费力气。其次，这会破坏 LZ4 格式中那些帮助内层循环省掉不必要的分支的约定。

不过我们先把这个选项记在心里。

### 棘手的拷贝

回到那个问题：是否总能用这种方式拷数据。假设我们要拷贝一个 match，也就是从输出缓冲区里取一段位于游标之后某个 offset 处的内存，拷到游标位置。

想象一个简单情形：需要从 offset 12 处拷贝 5 个字节：
```
Hello world ...........
^^^^^ - src
            ^^^^^ - dst

Hello world Hello wo...
^^^^^ - src
            ^^^^^ - dst
```

但还有个更难的情形：需要拷贝的内存块比 offset 更长。换句话说，它包含了尚未写入输出缓冲区的数据。

从 offset 3 处拷贝 10 个字节：
```
abc.............
^^^^^^^^^^ - src
   ^^^^^^^^^^ - dst

abcabcabca...
^^^^^^^^^^ - src
   ^^^^^^^^^^ - dst
```

在压缩过程中我们手里有全部数据，所以这样的 match 完全可能被找到。`memcpy` 函数不适合拷贝它，因为不支持内存块范围重叠的情况。`memmove` 也不行，因为要取数据的那块内存还没有被完全初始化。我们必须像逐字节拷贝那样来拷。

```
op[0] = match[0];
op[1] = match[1];
op[2] = match[2];
op[3] = match[3];
...
```

它是这样工作的：

```
abca............
^ - src
   ^ - dst

abcab...........
 ^ - src
    ^ - dst

abcabc..........
  ^ - src
     ^ - dst

abcabca.........
   ^ - src
     ^ - dst

abcabcab........
    ^ - src
       ^ - dst
```

换句话说，我们必须造出一个重复的序列。LZ4 的原始实现用了一段出奇古怪的代码来做这件事：

```c++
const unsigned dec32table[] = {0, 1, 2, 1, 4, 4, 4, 4};
const int dec64table[] = {0, 0, 0, -1, 0, 1, 2, 3};

const int dec64 = dec64table[offset];
op[0] = match[0];
op[1] = match[1];
op[2] = match[2];
op[3] = match[3];
match += dec32table[offset];
memcpy(op+4, match, 4);
match -= dec64;
```

它先逐字节拷前 4 个字节，然后按某个魔法数字往前跳，再整体拷接下来的 4 个字节，最后用另一个魔法数字把游标移回 match 处。这段代码的作者（[Yan Collet](http://fastcompression.blogspot.com/)）不知怎么忘了留注释说明这是什么意思。此外变量名也很迷惑人：两个都叫 `dec...table`，但一个是加、一个是减。而且一个是 unsigned，另一个是 int。不过作者最近改进了这段代码。

它实际是这样工作的。我们先一次一个字节地拷前 4 个字节：

```
abcabca.........
^^^^ - src
   ^^^^ - dst
```

现在我们可以一次拷 4 个字节了：

```
abcabcabcab.....
 ^^^^ - src
       ^^^^ - dst
```

然后可以照常继续，一次拷 8 个字节：

```
abcabcabcabcabcabca.....
  ^^^^^^^^ - src
           ^^^^^^^^ - dst
```

正如我们从经验中都知道的，有时理解代码最好的方式就是重写它。这是我们重写出来的版本：

```c++
inline void copyOverlap8(UInt8 * op, const UInt8 *& match, const size_t offset)
{
    /// 4 % n.
    /// Or if 4 % n is zero, we use n.
    /// It gives an equivalent result, but is more CPU friendly for unknown reasons.
    static constexpr int shift1[] = { 0, 1, 2, 1, 4, 4, 4, 4 };

    /// 8 % n - 4 % n
    static constexpr int shift2[] = { 0, 0, 0, 1, 0, -1, -2, -3 };

    op[0] = match[0];
    op[1] = match[1];
    op[2] = match[2];
    op[3] = match[3];

    match += shift1[offset];
    memcpy(op + 4, match, 4);
    match += shift2[offset];
}
```

如预期，这完全没有改变性能。我只是真的很想试试一次拷 16 字节的优化。

然而这会让「特殊情况」变复杂，也会让它被调用得更频繁（`offset < 16` 这个条件的判定频率至少和 `offset < 8` 一样高）。用 16 字节拷贝处理重叠范围看起来是这样（只展示开头）：

```c++
inline void copyOverlap16(UInt8 * op, const UInt8 *& match, const size_t offset)
{
    /// 4 % n.
    static constexpr int shift1[]
        = { 0,  1,  2,  1,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4 };

    /// 8 % n - 4 % n
    static constexpr int shift2[]
        = { 0,  0,  0,  1,  0, -1, -2, -3, -4,  4,  4,  4,  4,  4,  4,  4 };

    /// 16 % n - 8 % n
    static constexpr int shift3[]
        = { 0,  0,  0, -1,  0, -2,  2,  1,  8, -1, -2, -3, -4, -5, -6, -7 };

    op[0] = match[0];
    op[1] = match[1];
    op[2] = match[2];
    op[3] = match[3];

    match += shift1[offset];
    memcpy(op + 4, match, 4);
    match += shift2[offset];
    memcpy(op + 8, match, 8);
    match += shift3[offset];
}
```

这个函数能实现得更高效吗？我们很想为这种复杂代码找到一条魔法 SIMD 指令，因为我们想做的只是写出 16 个字节，而它们完全由几个输入字节（1 到 15 个）组成，只需要按正确顺序重复即可。

确实有这样一条指令，叫 `pshufb`（packed shuffle bytes），属于 SSSE3（三个 S）。它接受两个 16 字节寄存器。其中一个装源数据，另一个装「选择器」：每个字节里是 0 到 15 的数值，决定结果的对应字节从源寄存器的哪个字节取。如果选择器的字节值大于 127，结果对应字节就被填零。

举例：

```assembly
xmm0: abc.............
xmm1: 0120120120120120

pshufb %xmm1, %xmm0

xmm0: abcabcabcabcabca
```

结果中的每个字节都由源数据中选定的字节填充——这正是我们要的！最终代码长这样：

```c++
inline void copyOverlap16Shuffle(UInt8 * op, const UInt8 *& match, const size_t offset)
{
#ifdef __SSSE3__

    static constexpr UInt8 __attribute__((__aligned__(16))) masks[] =
    {
        0,  1,  2,  1,  4,  1,  4,  2,  8,  7,  6,  5,  4,  3,  2,  1, /* offset = 0, not used as mask, but for shift amount instead */
        0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, /* offset = 1 */
        0,  1,  0,  1,  0,  1,  0,  1,  0,  1,  0,  1,  0,  1,  0,  1,
        0,  1,  2,  0,  1,  2,  0,  1,  2,  0,  1,  2,  0,  1,  2,  0,
        0,  1,  2,  3,  0,  1,  2,  3,  0,  1,  2,  3,  0,  1,  2,  3,
        0,  1,  2,  3,  4,  0,  1,  2,  3,  4,  0,  1,  2,  3,  4,  0,
        0,  1,  2,  3,  4,  5,  0,  1,  2,  3,  4,  5,  0,  1,  2,  3,
        0,  1,  2,  3,  4,  5,  6,  0,  1,  2,  3,  4,  5,  6,  0,  1,
        0,  1,  2,  3,  4,  5,  6,  7,  0,  1,  2,  3,  4,  5,  6,  7,
        0,  1,  2,  3,  4,  5,  6,  7,  8,  0,  1,  2,  3,  4,  5,  6,
        0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  0,  1,  2,  3,  4,  5,
        0,  1,  2,  3,  4,  5,  6,  7,  8,  9, 10,  0,  1,  2,  3,  4,
        0,  1,  2,  3,  4,  5,  6,  7,  8,  9, 10, 11,  0,  1,  2,  3,
        0,  1,  2,  3,  4,  5,  6,  7,  8,  9, 10, 11, 12,  0,  1,  2,
        0,  1,  2,  3,  4,  5,  6,  7,  8,  9, 10, 11, 12, 13,  0,  1,
        0,  1,  2,  3,  4,  5,  6,  7,  8,  9, 10, 11, 12, 13, 14,  0,
    };

    _mm_storeu_si128(reinterpret_cast<__m128i *>(op),
        _mm_shuffle_epi8(
            _mm_loadu_si128(reinterpret_cast<const __m128i *>(match)),
            _mm_load_si128(reinterpret_cast<const __m128i *>(masks) + offset)));

    match += masks[offset];

#else
    copyOverlap16(op, match, offset);
#endif
}
```

这里的 `_mm_shuffle_epi8` 是一个 [intrinsic](https://software.intel.com/sites/landingpage/IntrinsicsGuide/#text=_mm_shuffle_epi8)，会编译成 `pshufb` CPU 指令。

我们能不能用更新的指令一次处理更多字节？毕竟 SSSE3 是很老的指令集，2006 年就有了。AVX2 有一条指令能一次处理 32 字节，但它是按 16 字节的 lane 分别处理的。它叫 vector permute bytes，而不是 packed shuffle bytes——词不一样，意思相同。AVX-512 VBMI 还有一条能一次处理 64 字节的指令，但支持它的处理器最近才出现。ARM NEON 有类似的指令叫 `vtbl`（vector table lookup），但它们一次只允许写 8 字节。

此外，`pshufb` 还有使用 64 位 MMX 寄存器的版本，用来生成 8 字节。它正好可以替换原始版本的代码。但我决定改用 16 字节的版本（有严肃的理由）。

在 Highload++ Siberia 大会上，一位参会者在我演讲之后过来跟我说：对 8 字节的情形，你只要乘以一个特别选定的常数就行（还需要一个偏移量）——这我之前完全没想到！

### 如何去掉一个多余 if 语句

假设我想用拷贝 16 字节的变体。怎么避免额外做一次缓冲区溢出检查？

我决定干脆不做这个检查。函数的注释会写明：开发者必须按比所需字节数多出指定数量的方式分配内存块，以便我们能在那里读写无用的垃圾。函数的接口会变得更难用，但还有另一个问题。

实际上可能带来负面后果。假设我们要解压的数据是由每块 65,536 字节的块组成的。那么用户给我们一块 65,536 字节的内存用于解压结果。但在新的函数接口下，用户将被要求分配例如 65,551 字节的内存块。这时分配器可能被迫实际分配 96 甚至 128 KB，具体取决于其实现。如果分配器非常糟糕，它可能突然不再缓存「堆」内存，而是每次分配都用 `mmap` 和 `munmap`（或用 `madvise` 释放内存）。由于 page fault，这个过程会极其缓慢。结果就是，这一点点优化可能最终把一切都拖慢。

## 有加速吗？

于是我写了一个用上三处优化的代码版本：

1. 拷 16 字节而不是 8 字节。
2. 对 `offset < 16` 的情形使用 shuffle 指令。
3. 去掉一个多余的 if。

我开始在不同数据集上测试这段代码，得到了意外的结果。

```
Example 1:
Xeon E2650v2, Browser data, AppVersion column.
Reference: 1.67 GB/sec.
16 bytes, shuffle: 2.94 GB/sec (76% faster).

Example 2:
Xeon E2650v2, Direct data, ShowsSumPosition column.
Reference: 2.30 GB/sec.
16 bytes, shuffle: 1.91 GB/sec (20% slower).
```

一开始看到所有东西都提升了这么大比例，我非常高兴。然后我发现其他文件上一点都没变快，有些甚至略慢。我得出结论：结果取决于压缩比。文件压缩得越狠，切到 16 字节的优势就越大。这感觉是自然的：压缩比越大，拷贝片段的平均长度就越长。

为了深入调查，我用 C++ 模板为四种情形分别生成了代码变体：使用 8 字节还是 16 字节块，以及用不用 shuffle 指令。

```c++
template <size_t copy_amount, bool use_shuffle>
void NO_INLINE decompressImpl(
    const char * const source,
    char * const dest,
    size_t dest_size)
```

完全不同的代码变体在不同文件上表现更好，但在桌面机上测试时，带 shuffle 的版本总是赢。在桌面机上测试很不方便，因为你得这么做：

```bash
sudo echo 'performance' | tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor
kill -STOP $(pidof firefox) $(pidof chromium)
```

之后我上了某台旧的「开发」服务器（Xeon E5645 处理器），取了更多数据集，结果几乎是相反的，把我彻底搞晕了。原来最优算法的选择除了压缩比之外还取决于处理器型号。处理器决定了什么时候最适合用 shuffle 指令，也决定了什么时候该开始用 16 字节拷贝。

顺便说一下，在我们服务器上测试时，这样做是有意义的：

```bash
sudo kill -STOP $(pidof python) $(pidof perl) $(pgrep -u skynet) $(pidof cqudp-client)
```

否则结果会不稳定。另外还要注意热降频（thermal throttling）和功耗封顶（power capping）。

## 如何选择最优算法

现在我们有了四种算法变体，需要针对具体条件挑出最好的那个。我们可以造一个有代表性的数据集和硬件集合，然后做严肃的负载测试、选出平均表现最好的方法。但我们并没有有代表性的数据集。测试时我用了 [Web Analytics 数据](http://getting) 和[美国航班数据](https://clickhouse.com/docs/en/getting-started/example-datasets/ontime)的样本。但这还不够，因为 ClickHouse 被全世界数百家公司使用着。过度优化某一个数据集，可能会让其他数据上的性能下降，而我们甚至都意识不到。而且如果结果取决于处理器型号，我们就得在代码里显式写出条件并在每个型号上测试（或者去查指令时序的参考手册，你觉得呢？）。无论哪种做法都太费时间。

所以我决定用另一种方法，这个方法对我们数据分析学校（School of Data Analysis）的同事来说是显而易见的：["多臂老虎机"](https://learnforeverlearn.com/bandits/)（multi-armed bandits）。要点是：算法变体随机选择，然后用统计方法逐步选出表现更好的变体。

需要解压的数据块很多，所以我们需要独立的函数调用来解压数据。我们可以为每个块选四种算法之一，并测量其执行时间。与处理一个数据块相比，这样的操作通常不花什么成本，而且在 ClickHouse 中一个未压缩数据块至少是 64 KB。（关于测时间可以读读[这篇文章](http://btorpey.github.io/blog/2014/02/18/clock-sources-in-linux/)）。

为了更好地理解「多臂老虎机」算法怎么工作，我们来看看这个名字从哪来。它是对赌场老虎机的类比：老虎机有若干个拉杆，玩家可以拉动它们来得到某个随机金额。玩家可以任意顺序多次拉动拉杆。每个拉杆给出的金额都有固定概率，但玩家不知道其机制，只能通过玩游戏的经验来学习。一旦搞明白了，玩家就能最大化收益。

最大化收益的一种方法是：根据之前各步的游戏统计，在每一步评估每个拉杆的概率分布；然后我们基于得到的分布，为每个拉杆「推演」出一份随机收益；最后拉动在我们推演中结果最好的那个拉杆。这种方法叫做 Thompson Sampling（汤普森采样）。

但我们要选的是解压算法。结果是每字节的执行时间（皮秒）：越小越好。我们把执行时间视为随机变量，用数理统计估计它的分布。这类任务常用贝叶斯方法，但把复杂公式塞进 C++ 代码会很笨重。我们可以用参数化方法：假定随机变量属于某个参数族，然后估计它的参数。

怎么选随机变量族？举例来说，我们可以假设代码执行时间服从正态分布。但这完全错误。第一，执行时间不可能是负数，而正态分布在整个数轴上都取值。第二，我认为执行时间在右端会有很重的「尾巴」。

不过有些因素使得「仅为了 Thompson Sampling 而只估计正态分布」也算个好主意（尽管目标变量的分布未必是正态的）。原因是数学期望和方差非常容易计算，而且在足够多次迭代之后，正态分布会变得相当窄，与其他方法得到的分布类似。如果我们不太在意前几步的收敛速度，这些细节就可以忽略。

这看起来可能有点无知。经验告诉我们，查询平均执行时间、网站页面加载时间等等都是不值得计算的「垃圾」，最好去算中位数，因为它是[稳健统计量](https://en.wikipedia.org/wiki/Robust_statistics)。但这稍微难一点，而且正如我后面会展示的，所描述的方法对实际目的而言是站得住脚的。

起初我实现了数学期望和方差的计算，后来觉得这太好了，需要把代码简化一下让它「更差」：

```c++
/// For better convergence, we don't use proper estimate of stddev.
/// We want to eventually separate the two algorithms even in cases
///  when there is no statistical significant difference between them.
double sigma() const
{
    return mean() / sqrt(adjustedCount());
}

double sample(pcg64 & rng) const
{
    ...
    return std::normal_distribution<>(mean(), sigma())(rng);
}
```

我写成忽略前几次迭代，以消除内存延迟带来的影响。

结果就是一个测试程序，能为输入数据选出最优算法，并可选地使用 LZ4 的参考实现或某个特定版本的算法。

于是有六种选项：

- Reference（基线）：未做我们修改的原始 LZ4
- 变体 0：一次拷 8 字节，不用 shuffle。
- 变体 1：一次拷 8 字节，用 shuffle。
- 变体 2：一次拷 16 字节，不用 shuffle。
- 变体 3：一次拷 16 字节，用 shuffle。
- "bandit" 选项，在四个优化变体中选出最好的。

## 在不同 CPU 上测试

如果结果强烈依赖 CPU 型号，那弄清楚它到底受什么影响会很有意思。某些 CPU 上可能会有异常大的差异。

我用 ClickHouse 中不同表的真实数据准备了一组数据集，总共 256 个文件，每个含 100 MB 未压缩数据（256 这个数字纯属巧合）。然后我看了看能跑基准测试的服务器都用什么 CPU。我找到了装有以下 CPU 的服务器：

- Intel® Xeon® CPU E5-2650 v2 @ 2.60GHz
- Intel® Xeon® CPU E5-2660 v4 @ 2.00GHz
- Intel® Xeon® CPU E5-2660 0 @ 2.20GHz
- Intel® Xeon® CPU E5645 @ 2.40GHz
- Intel Xeon E312xx (Sandy Bridge)
- AMD Opteron(TM) Processor 6274
- AMD Opteron(tm) Processor 6380
- Intel® Xeon® CPU E5-2683 v4 @ 2.10GHz
- Intel® Xeon® CPU E5530 @ 2.40GHz
- Intel® Xeon® CPU E5440 @ 2.83GHz
- Intel® Xeon® CPU E5-2667 v2 @ 3.30GHz

接下来是最有意思的部分——下面这些处理器也被提供了出来：
- AMD EPYC 7351 16-Core Processor，当时新出的 AMD 服务器处理器。
- Cavium ThunderX2，它是 AArch64 而非 x86。对这些机器，我的 SIMD 优化需要稍作改造。这台服务器有 224 个逻辑核、56 个物理核。

总共 13 台服务器，每台在 256 个文件、6 种变体（reference、0、1、2、3、adaptive）上跑测试。测试运行十次，各选项之间以随机顺序交替。输出的 199,680 个结果可供我们比较。

例如，我们可以把不同的 CPU 相互比较。但不该从这些结果里匆忙下结论，因为我们只测了单核上的 LZ4 解压算法（这是一个很窄的场景，只能得到微基准）。比如 Cavium 的单核性能最低，但我亲自在它上面测过 ClickHouse，在重查询上它胜过 Xeon E5-2650 v2，原因是核数更多——尽管它缺少很多 ClickHouse 专门为 x86 做的优化。

```markdown
┌─cpu───────────────────┬──ref─┬─adapt─┬──max─┬─best─┬─adapt_boost─┬─max_boost─┬─adapt_over_max─┐
│ E5-2667 v2 @ 3.30GHz  │ 2.81 │  3.19 │ 3.15 │    3 │        1.14 │      1.12 │           1.01 │
│ E5-2650 v2 @ 2.60GHz  │ 2.5  │  2.84 │ 2.81 │    3 │        1.14 │      1.12 │           1.01 │
│ E5-2683 v4 @ 2.10GHz  │ 2.26 │  2.63 │ 2.59 │    3 │        1.16 │      1.15 │           1.02 │
│ E5-2660 v4 @ 2.00GHz  │ 2.15 │  2.49 │ 2.46 │    3 │        1.16 │      1.14 │           1.01 │
│ AMD EPYC 7351         │ 2.03 │  2.44 │ 2.35 │    3 │        1.20 │      1.16 │           1.04 │
│ E5-2660 0 @ 2.20GHz   │ 2.13 │  2.39 │ 2.37 │    3 │        1.12 │      1.11 │           1.01 │
│ E312xx (Sandy Bridge) │ 1.97 │  2.2  │ 2.18 │    3 │        1.12 │      1.11 │           1.01 │
│ E5530 @ 2.40GHz       │ 1.65 │  1.93 │ 1.94 │    3 │        1.17 │      1.18 │           0.99 │
│ E5645 @ 2.40GHz       │ 1.65 │  1.92 │ 1.94 │    3 │        1.16 │      1.18 │           0.99 │
│ AMD Opteron 6380      │ 1.47 │  1.58 │ 1.56 │    1 │        1.07 │      1.06 │           1.01 │
│ AMD Opteron 6274      │ 1.15 │  1.35 │ 1.35 │    1 │        1.17 │      1.17 │              1 │
│ E5440 @ 2.83GHz       │ 1.35 │  1.33 │ 1.42 │    1 │        0.99 │      1.05 │           0.94 │
│ Cavium ThunderX2      │ 0.84 │  0.87 │ 0.87 │    0 │        1.04 │      1.04 │              1 │
└───────────────────────┴──────┴───────┴──────┴──────┴─────────────┴───────────┴────────────────┘
```

- ref、adapt、max —— 速度，单位为 GB/s（该值是所有数据集上所有运行时间的算术平均值的倒数）。
- best —— 优化变体中最佳算法的编号，取值 0 到 3。
- adapt_boost —— 自适应算法相对基线的优势倍数。
- max_boost —— 非自适应变体中最佳者相对基线的优势倍数。
- adapt_over_max —— 自适应算法相对最佳非自适应变体的优势倍数。

结果显示，在现代 x86 处理器上我们能把解压加速 12–20%。即使在 ARM 上我们也看到了 4% 的提升——尽管我们并没怎么针对该架构做优化。同样清楚的是，平均而言在不同数据集上，「bandit」算法在所有处理器上都优于预先选定的最佳变体（只有非常老的 Intel CPU 例外）。

{{< figure src="/images/posts/clickhouse/blog-0635-lz4-compression-in-clickhouse/01-flow.svg" caption="LZ4 解压内层循环：literal 与 match 交替读出长度和 offset，改造后的 wildCopy16 一次拷贝 16 字节，碰到 offset &lt; 16 的重叠拷贝则交给 pshufb 用掩码生成重复序列，越界写出的多余字节由下一轮覆盖。" >}}

> 💡 **译注**：为什么重叠拷贝必须走 `pshufb` 这样的特殊路径，而不能一直用 `wildCopy16`？因为当 match 长度大于 offset 时，源区间和目的区间是重叠的，而目的区间的后半段还没被写入——用 16 字节整体加载源，会把「尚未生成」的字节读进来，拷贝结果就错了。旁边的 `adapt_over_max` 列也说明了为什么值得费劲做自适应：它基本都大于 1，意味着运行时试探比「事先拍脑袋选一个变体」更稳，尤其在 CPU 型号不可控的云环境里。

## 结论

在实践中，这项工作的用处值得怀疑。是的，LZ4 解压平均加速了 12–20%，在某些数据集上性能甚至翻倍。但总体而言，这对查询执行时间没有太大影响。很难找到真实查询能因此获得超过几个百分点的速度提升。

当时我们在几个用于执行长查询的集群上决定用 ZStandard level 1 替换 LZ4，因为在冷数据上节省 IO 和磁盘空间更重要。如果你的负载类似，请记住这一点。

我们在高度可压缩的数据上观察到了优化解压的最大收益，比如大部分值重复的字符串列。不过我们已经专门针对这种场景开发了另一个方案，能显著加速这类数据上的查询。

另一点要记住的是，解压速度的优化常常受限于压缩数据的格式。LZ4 用了很好的格式，但 Lizard、Density 和 LZSSE 有别的格式，可能跑得更快。也许与其试图加速 LZ4，不如干脆把 LZSSE 集成进 ClickHouse。

这些优化不太可能被合入 LZ4 主流库：要用它们就必须修改库接口。事实上，改进算法时这经常发生——优化放不进旧抽象里，只能把抽象改一遍。不过原始实现里的变量名已经被修正了，比如 `inc` 和 `dec` 表已经[改好](https://github.com/lz4/lz4/blob/dev/lib/lz4.c#L313)了。此外，原始实现通过拷 32 字节而不是 16 字节，把解压加速了差不多的 12–15%，如前所述。我们自己也试了 32 字节的版本，结果没那么好，但仍然[更快](https://habrastorage.org/webt/d0/jn/ia/d0jniaidtjaqnnu2ek3fbznv8ji.png)。

如果回看文章开头的那张 profile，你可能会注意到我们本可以从 page cache 到用户空间少做一次拷贝（要么用 `mmap`，要么用 `O_DIRECT` 加用户空间 page cache，但两种方案都有问题）。我们也可以稍微改进校验和计算（目前用的是不带 CRC32-C 的 CityHash128，但可以用 HighwayHash、FARSH 或 XXH3）。加速这两处操作对弱压缩数据有用，因为它们是在压缩数据上执行的。

无论如何，这些改动已经进入 master，而这项研究催生的想法也被应用到了其他任务里。

---

## 总结

- **LZ4 出现在 profiler 顶部是结构性的，不是实现问题**：它的 CPU 开销几乎正比于解压后的数据量，而压缩比越高、磁盘读得越少，解压的相对占比就越高。想省 CPU 只能减少解压的字节数，也就是提高压缩比或换更强的编码。
- **`memcpy` 不能用，是因为它没有越界写入的许可**：LZ4 的 `wildCopy` 敢多写几个字节，是因为下一轮迭代会覆盖它们，且格式规范保证最后 5 字节必为 literal、最后一个 match 至少提前 12 字节开始。自己写类似优化时，这两条前提必须自己保证。
- **重叠拷贝不能靠整体加载**：match 长度大于 offset 时源区间与目的区间重叠、后半段尚未生成，必须走逐字节或 `pshufb` 掩码这类「按周期重复」的路径。
- **最优变体依赖 CPU 型号**：8/16 字节 × 是否 shuffle 四种组合在不同处理器上排序不同，这是用多臂老虎机在运行时自适应、而非编译期写死条件的原因；在这组 13 台机器的测试里，自适应版本在除极老 Intel 外的所有 CPU 上都领先。
- **加速了算法不等于加速了查询**：整体只有几个百分点收益。对冷数据或长查询集群，把 LZ4 换成 ZStandard level 1 以换取 IO 和磁盘空间，往往是更划算的选择；而对高度重复的字符串列，ClickHouse 另有专用编码方案。
