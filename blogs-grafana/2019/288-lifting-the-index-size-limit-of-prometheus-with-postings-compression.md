# 用 Postings 压缩突破 Prometheus 的索引大小上限

> 原文标题：Lifting the Index Size Limit of Prometheus with Postings Compression
> 原文链接：https://grafana.com/blog/lifting-the-index-size-limit-of-prometheus-with-postings-compression/
> 发布日期：2019-11-01

---

## 核心要点

- Prometheus TSDB 把 posting 存成 32 位无符号整数并按 16 字节对齐，于是单个 block 的索引可寻址空间被硬性限制在 16×2^32 = 64 GiB。
- 这个上限在真实规模下会被打穿：800 万 series、block 限制 9 天时索引已到 18 GiB，外推到 31 天是 62 GiB，外推到 1000 万 series 是 77 GiB。
- 直接把 posting 升到 64 位解决不了问题：索引变大，且每次从磁盘读 64 位比读 32 位慢，遍历上百万条 posting 时性能会明显受损。
- 最终方案是 roaring bitmaps 的一个子集——前缀压缩：每个块存 posting 的前 48 位作为 key，块内其余 16 位按序重复存放。
- 48 位和 16 位都是字节对齐的，这是关键：它让遍历和二分查找的性能与 32 位方案基本持平。
- 该实现来自 2019 年 Google Summer of Code 项目（Alec Wang），当时的 PR 是 prometheus/prometheus#5884。

## 导读

这篇回答的是一个很具体的问题：Prometheus 的索引为什么有 64 GiB 的硬上限，以及为什么「把 32 位改成 64 位」这种看起来直白的修法行不通。作者是 Google Summer of Code 的导师，把这个夏天指导学生做的工作从问题、约束到选型讲了一遍。读完之后你会理解三件事：posting 到底是什么、索引大小是如何随 series 数量和 block 时长膨胀的、以及为什么工程上最终选了「前缀压缩」而不是 roaring bitmap 全家桶。最后一部分的 6 位示例把编码格式摊开给人看，比抽象描述有用得多。

---

[Prometheus 的 TSDB](https://github.com/prometheus/tsdb)（TimeSeries DataBase，时序数据库）把近期数据放在内存里，把较旧的数据以 block 的形式放在持久存储上。每个 block 都有自己的索引，用来把 series 映射到实际存放数据样本的 chunk。

在 2019 年的 [Google Summer of Code](https://summerofcode.withgoogle.com/) 期间，我指导 [Alec Wang](https://github.com/naivewong) 完成了这项工作，目标是解除上面提到的索引大小限制。下面描述的工作[已经进入评审](https://github.com/prometheus/prometheus/pull/5884)，应该很快就会合并。

在深入问题和方案之前，先来看看索引格式，它会带你认识「posting」这个概念。

## 索引格式

我要讲的是 Prometheus 的索引格式和「posting」这个词。TSDB 索引格式的完整细节可以在[这里](https://github.com/prometheus/prometheus/blob/master/tsdb/docs/format/index.md)找到；我只关注其中相关的部分。

下面是索引格式的高层视图：

```
┌────────────────────────────┬─────────────────────┐
│ magic(0xBAAAD700) <4b>     │ version(1) <1 byte> │
├────────────────────────────┴─────────────────────┤
│ ┌──────────────────────────────────────────────┐ │
│ │                 Symbol Table                 │ │
│ ├──────────────────────────────────────────────┤ │
│ │                    Series                    │ │
│ ├──────────────────────────────────────────────┤ │
│ │                 Label Index 1                │ │
│ ├──────────────────────────────────────────────┤ │
│ │                      ...                     │ │
│ ├──────────────────────────────────────────────┤ │
│ │                 Label Index N                │ │
│ ├──────────────────────────────────────────────┤ │
│ │                   Postings 1                 │ │
│ ├──────────────────────────────────────────────┤ │
│ │                      ...                     │ │
│ ├──────────────────────────────────────────────┤ │
│ │                   Postings N                 │ │
│ ├──────────────────────────────────────────────┤ │
│ │               Label Index Table              │ │
│ ├──────────────────────────────────────────────┤ │
│ │                 Postings Table               │ │
│ ├──────────────────────────────────────────────┤ │
│ │                      TOC                     │ │
│ └──────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────┘
```

**Series** 区是一份列表，记录了对应 block 里所有 series 的信息。每个 series 有一个 seriesID，或者说 reference，它就是该 series 信息开始处的字节偏移量。series 信息里包含它的标签值，以及它在 block 中所有 chunk 的 reference。所以随着 block 的时间范围变大（chunk 变多），单条 series 信息里的数据也会变大。

**Postings 1…N** 表示 postings 列表，每一个「标签-值」组合对应一个列表，里面是所有带有该「标签-值」组合的 series reference。这个 **series reference** 就叫 **posting**。

下图对比了旧方案与最终采用的编码：

{{< figure src="/images/posts/grafana/288-lifting-the-index-size-limit-of-prometheus-with-postings-compression/01-compare.svg" caption="直接升到 64 位会让索引变大、遍历变慢；前缀压缩把 posting 拆成「块内共享的 48 位 key」加「每条 16 位后缀」，靠字节对齐把性能拉回原水平。" >}}

## 问题所在

目前 posting 被存成 32 位无符号整数，并且按 16 字节对齐。因此总的可寻址空间被限制在 16\*2^32=64GiB。

我们见过这样的情况：一个 [Prometheus](/oss/prometheus/?pg=lifting-the-index-size-limit-of-prometheus-with-postings-compression&plcmt=in-text) 处理 800 万条 series、block 大小限制在 9 天（按保留期的十分之一与 31 天取更小值计算），索引大小达到了 18 GiB。如果外推到 31 天的上限，就是 62 GiB。如果再外推到 1000 万条 series——一个 Prometheus 完全可能达到的规模——就会摸到 77 GiB，而这个大小 Prometheus 目前处理不了。还要注意，如果每条 series 的标签值很大（或者数量更多），在更低的规模下也会撞上 64 GiB。这个上限在 [Thanos 这类软件里也很容易触达](https://github.com/prometheus/prometheus/issues/5868)，因为它要处理超大的 TSDB block。

## 解决方案

看起来很明显：解法就是用超过 32 位来表示一个 posting（顺位当然是 64 位）。简单吧？我倒希望如此。

路障：

1. 直接跳到 64 位会让索引变大。
2. 从磁盘每次读 64 位比读 32 位慢。遍历上百万条 posting 会造成令人痛苦性能损失。Prometheus 查询的一切都是性能问题，所以我们不能在这里妥协。

postings 列表变大是可以容忍的，但查询变慢不行。所以我们不得不压缩 postings（解压通常比多加载 32 位要快）。Alec 针对 64 位 posting 试验了下面这些压缩思路：

1. 存下第一个 posting，然后存相对它的差值（不是相对前一个元素的差值，而只相对第一个数）。找出存储这些差值所需的最小位数。所有差值都用这么多位，以便能做二分查找。
2. 与思路 1 相同，但把 posting 分块，比如 4KB 一块，每块之后重置第一个数、开启新块。同时仍然要能做二分查找。
3. 与思路 2 相同，但差值存成相对前一个数。先二分查到正确的块，然后在块内迭代。
4. 与思路 3 相同，但块内使用 varint。
5. Roaring bitmaps。这值得单独写一篇博客，所以[请看这里](https://www.elastic.co/blog/frame-of-reference-and-roaring-bitmaps)。

在合成数据和一部分真实数据上，对「遍历 postings 列表」和「在 postings 列表中定位取值」这两件事做了充分的性能测试之后，我们最终收敛到 roaring bitmaps 的一个子集，也就是前缀压缩（prefix compression）。它由类似思路 2 的 posting 块构成，不过在这里，每个块把 posting 的前 48 位存为 key，块的其余部分则是所有具有相同 key 的 posting 重复的 16 位。

例子（6 位 posting，key 为 4 位）：

原始 postings：

```
| 011001 | 011010 | 101100 | 101101 | 101110 | 101111 |
```

前缀压缩后的 postings：

```
| 0110 | 01 | 10 | | 1011 | 00 | 01 | 10 | 11 |
```

由于 48 和 16 都是字节对齐的，遍历 postings 列表和在其中定位取值的性能与当前的数字可比／相近。

## 后记

感谢 Alec 在 GSoC 期间做出的出色工作，也感谢 Goutham Veeramachaneni 在这个过程中的投入。

> 💡 **译注**：为什么「48 位 + 16 位」这个看似随意的切分是关键？因为这是一个被 CPU 和磁盘对齐规则逼出来的选择。解法要同时满足两个互相冲突的目标：容量上不能撞到 32 位定址的 64 GiB 天花板，速度上不能比现在的 32 位读取慢。如果把 posting 直接写成 64 位整数，容量问题解决了，但每次读取要多搬 4 个字节，而在「遍历上百万条 posting」这种场景里，多出来的 I/O 和解码开销会被放大成明显的查询延迟。前缀压缩换了个思路：同一块里绝大多数 posting 的高位是相同的（因为 series reference 本质是递增的字节偏移），所以只存一次 48 位 key，块内每条只留 16 位后缀。48 和 16 都是 8 的整数倍，意味着解压后可以直接得到按字节对齐的整数，不需要移位拼装，这才是「性能与旧版可比」的真正原因——如果选 50 位或 13 位这种非字节对齐的宽度，压缩率可能更好，但每次解码都要做位运算，性能立刻掉下来。这也是学习存储编码时最值得记住的一条经验：压缩算法的选择往往不是由压缩率决定的，而是由「解压路径能不能落在对齐边界上」决定的。

## 总结

- 64 GiB 不是配置问题，而是格式问题：32 位 posting × 16 字节对齐 = 16×2^32，写死在索引编码里，调参数绕不过去。
- 会用满这个上限的不是极端案例：800 万 series + 9 天 block 就已经到 18 GiB，31 天外推到 62 GiB，1000 万 series 到 77 GiB。
- 唯一真正的约束是查询性能，不是磁盘占用。Prometheus 团队明确说「索引变大可以忍，查询变慢不行」，这个取舍决定了后面的所有选型。
- 五个候选方案里，前四个在压缩率和二分查找能力之间反复权衡，第五个（roaring bitmaps）被公认为正确方向但过重，最终取它的一个子集。
- 前缀压缩的收益前提是「同一块内高位相同」，这依赖 series reference 的局部性；如果引用分布极度分散，块内共享 key 的比例会下降。
- 注意时间点：文中 PR 尚在评审（#5884），后来 prometheus/tsdb 的索引演进已走过多个版本，具体格式请以当前仓库文档为准。
