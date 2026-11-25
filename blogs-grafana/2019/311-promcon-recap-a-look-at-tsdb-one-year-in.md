# 【PromCon 回顾】一年之后的 TSDB

> 原文标题：\[PromCon Recap\] A Look at TSDB, One Year In
> 原文链接：https://grafana.com/blog/promcon-recap-a-look-at-tsdb-one-year-in/
> 发布日期：2019-12-06

---

## 核心要点

- TSDB 是 Prometheus 2.x 的存储引擎，基于 Gorilla 压缩；独立 repo 累计 60+ 贡献者、771 star，Prometheus 2.0 发布后有 500+ commit，2019 年 8 月归档并并入 `tsdb` 目录。
- backfilling 的前置条件是允许 block 重叠：PR #370 让查询和 compaction 支持重叠 block，之后再由 compaction 收敛成不重叠。
- WAL 用 Snappy 压缩后体积最多减少 50%，性能无明显影响，但默认关闭、需显式开 flag。
- WAL 回放先后两次提速：早期优化达到 3.75x 墙钟时间、4.25x CPU 时间；2019 年的异步解码优化在真实测试中把回放时间再降 23%，随 v2.15.0 发布。
- compaction 复用已打开的 block，把内存需求大致减半；后续四个 PR 又分别降了 35%、19%、6.5% 和少量对象分配。
- index 因 32 位 postings 与 16 字节对齐被卡在 64GiB；实测 8M series、跨 9 天的 block 索引已达 20GB。

## 导读

这是作者在 PromCon 2019 演讲的文字版，回答的是「TSDB 成为 Prometheus 2.x 存储引擎一年后，到底改进了什么、还差什么」。前半部分按主题拆解一年来的七项改动：backfilling、WAL 压缩、WAL 回放优化、compaction 内存、查询路径优化、`analyse` 命令、只读 TSDB；后半部分给出三个待办：ACID 里缺的隔离性、64GB 索引上限、WAL checkpoint 的重放方式。读完你不仅能知道每个 PR 解决了什么问题，还能理解 TSDB 的设计约束为什么会导致这些瓶颈——尤其是「postings 用 32 位」这一个决定如何同时决定了索引上限和优化方向。

---

*本文是我在 [PromCon 2019 演讲](https://promcon.io/2019-munich/talks/tsdb-1-year-in/)的文字整理。*

TSDB 是 [Prometheus](/oss/prometheus/?pg=promcon-recap-a-look-at-tsdb-one-year-in&plcmt=in-text) 2.x 的存储引擎。它基于 [Gorilla 压缩](http://www.vldb.org/pvldb/vol8/p1816-teller.pdf)，最初放在一个独立的 [repo](https://github.com/prometheus/tsdb) 里，后来吸引了 60 多位贡献者和 771 个 star。Prometheus 2.0 发布之后，那里有 500 多个 commit。该 repo 于 2019 年 8 月归档，现在它是 Prometheus repo 的一部分，位于 [tsdb 目录](https://github.com/prometheus/prometheus/tree/master/tsdb)下。

想用它，只要 import [github.com/prometheus/prometheus/tsdb](https://github.com/prometheus/prometheus/tree/master/tsdb)，就能把它当包来用。

以下是过去一年开发中的一些亮点。

## 增强与特性

**1. Backfilling（回填）**

在下面这项工作之前，backfilling 有一个阻塞点：不能有重叠的 TSDB block。通过[这个 pull request](https://github.com/prometheus/tsdb/pull/370)，查询和 compaction 得以支持重叠 block，从而让 backfilling 成为可能。block 会被 compact，最终变成不重叠的。Prometheus 目前还没有推荐的 backfill 方式，但社区正在[推动这件事往前走](https://github.com/prometheus/prometheus/pull/5887)。

**2. WAL 压缩**

WAL 压缩由 [Chris Marchbanks 加入](https://github.com/prometheus/tsdb/pull/609)，使用 Google 的 Snappy 算法。性能上看不出影响，而 WAL 体积最多能减少 50%。这个选项默认关闭，可以通过 flag 打开。

**3. WAL 读取优化**

大约一年前，Brian Brazil 在[这个 PR](https://github.com/prometheus/tsdb/pull/440) 里通过更好的对象复用和并行化，把 WAL 处理改进了最多 3.75x 的墙钟时间和 4.25x 的 CPU 时间。

最近，Chris [又加了一项优化](https://github.com/prometheus/prometheus/pull/6230)：在一个 goroutine 里从磁盘解码 WAL 记录，在另一个 goroutine 里处理它们。在一些真实环境测试中，WAL 回放时间改善了 23%。这会包含在 v2.15.0 里。

**4. Compaction 的分配/内存优化**

在这项优化之前，每次要 compact 时，我们都会重新打开持久化的 block。这会导致内存使用出现尖峰，因为我们持有重复的 block 索引副本。通过[这个 PR](https://github.com/prometheus/tsdb/pull/441)，我们复用数据库中已经打开的 block，把 compaction 的内存需求大致减半。

最近我在尝试通过改变写索引的方式来降低 compaction 的内存需求。虽然那是一次失败的尝试，但它带来了下面这些 compaction 分配上的改进。（数字指的是分配的*对象*数量。）

- [PR 654](https://github.com/prometheus/tsdb/pull/654)（降低 35%）
- [PR 653](https://github.com/prometheus/tsdb/pull/653)（降低 19%）
- [PR 643](https://github.com/prometheus/tsdb/pull/643)（降低 6.5%）
- [PR 645](https://github.com/prometheus/tsdb/pull/645)（降低幅度很小）

**5. 查询路径的各项优化**

当你的查询命中多个 TSDB block 时，来自这些 block 的 postings 必须求交集。通过[这个 PR](https://github.com/prometheus/tsdb/pull/616)，该交集运算得到了优化。

[这一项优化](https://github.com/prometheus/tsdb/pull/602)把形如 `{foo="bar|baz"}` 的正则查询转换成 `{foo="bar"} or {foo="baz"}`。正则查询通常比直接给出固定 label 值更昂贵，所以这样拆开能加快查询。这类查询常见于 Grafana dashboard，因此这项优化能让 dashboard 加载得稍快一点。

查询过程中，我们必须遍历所有 chunk 来处理样本。为此我们过去会为每个 chunk 创建一个 Iterator 对象。有时需要处理的 chunk 可能上百万个。通过[这项优化](https://github.com/prometheus/tsdb/pull/642)，我们现在复用 Iterator，减少了查询所需的分配。对某些重查询来说，这能带来可观的内存和 CPU 下降，同时查询执行也稍快一些。

感谢 Krasi Georgiev 和一群 GSoC 学生，我们现在有了 Prombench，用它在每个 release 上跑重度压测，并与上一个 release 做比较。我恰好有[上面那项优化](https://github.com/prometheus/tsdb/pull/642)的图表，你可以在下面看到。

**6. TSDB 的 Analyse 命令**

`analyse` 命令在[这个 PR](https://github.com/prometheus/tsdb/pull/478) 里被加入 TSDB CLI。它能帮你找到关于 churn 和 cardinality 的有用信息。

**7. 只读 TSDB**

这是只读模式 TSDB 的一个接口/实现。把这个接口用在正在运行的 tsdb 上是安全的。TSDB CLI 已经在用它了。

{{< figure src="/images/posts/grafana/311-promcon-recap-a-look-at-tsdb-one-year-in/01-write-path.svg" caption="TSDB 的写入路径：样本先进内存 Head 并同时追加 WAL，每 2 小时切出一个持久化 block，compaction 再把小块合并、消解重叠。" >}}

## 接下来做什么

**1. 隔离性（Isolation）**

TSDB 具备 ACID 中的 A、C、D，但没有 I。Brian Brazil 和 Goutham Veeramachaneni 过去在这上面有一些进展，但没有完成。计划是 rebase 并继续他们的工作，在 2020 年初加进来。

> 💡 **译注**：隔离性缺失在这里不是"事务不够严谨"这种抽象抱怨，而有具体后果：一次查询会看到跨多个 block 的混合视图，而写入、compaction 又在同时改变磁盘上的 block 集合，于是查询可能读到"一半旧 block + 一半新 block"的中间状态。工程上用「打开时快照 block 列表、旧 block 延迟删除」绕过去，代价是长查询会占住磁盘文件；真正实现隔离性才能让「查询一致性」不再依赖调用方的小心。

**2. 解除索引大小限制**

TSDB 把近期数据放在内存里，把旧数据以 block 形式放在持久化存储上。每个 block 有自己的索引，把 series 映射到真正包含数据样本的 chunk。目前索引大小被限制在 64GB，原因是可寻址空间的限制。我们对 postings（索引中 series 的字节序列）使用 32 位，而 posting 按 16 字节对齐（因此是 16\*2^32=64GiB）。撞上 64GB 限制并不常见，但也不难撞上。我们见过 8M series、block 跨度 9 天的索引占到 20GB。

在 2019 年的 [Google Summer of Code](https://summerofcode.withgoogle.com/) 期间，我指导 [Alec Wang](https://github.com/naivewong) 完成了[这项工作](/blog/2019/10/31/lifting-the-index-size-limit-of-prometheus-with-postings-compression/?pg=promcon-recap-a-look-at-tsdb-one-year-in&plcmt=in-text)，以解除索引的大小限制。我在演讲中提到的该方案的所有细节，都写在链接的那篇博客里。

**3. 改进 WAL 的 Checkpointing**

目前 WAL 会按固定间隔做 checkpoint，把所有记录打包在一起。但重放 checkpoint 时，仍然是逐条重放 WAL 记录。在[这个 PR](https://github.com/prometheus/prometheus/pull/6059) 里，我尝试参照 [Cortex](https://github.com/cortexproject/cortex/) 正在进行的 WAL 工作，直接对 Head block（内存块）中实际存在的 chunk 做 checkpoint。这样重放 checkpoint 就只需要加载 chunk 并放进 Head，而不需要逐条摄取每个样本。

{{< figure src="/images/posts/grafana/311-promcon-recap-a-look-at-tsdb-one-year-in/02-checkpoint.svg" caption="当前 checkpoint 仍是「打包记录」而非「打包 chunk」，所以重启时要逐条 ingest 样本；提案把 checkpoint 换成 Head 中的 chunk 目录。" >}}

额外收获：我们把这个思路扩展了一步，不仅让 checkpoint 和重启更快，还通过对将要写入磁盘的 chunk 做 m-map、不把它们放在内存里，来降低 Head block 的内存占用。你可以订阅[这个 GitHub issue](https://github.com/prometheus/prometheus/issues/6377) 跟进进展，设计文档很快就会发出。

## 总结

- **一年里最实在的收益在 WAL 与 compaction**：WAL 体积最多降 50%、回放时间降 23%，compaction 内存大致减半，这些直接决定大规模实例的重启时间与内存曲线。
- **backfilling 的关键是允许重叠 block**：先让查询和 compaction 容忍重叠，再靠 compaction 收敛，这比"禁止重叠"更符合离线补数据的实际形态。
- **索引上限是设计决定的，不是调参能解决的**：32 位 postings + 16 字节对齐 = 64GiB 硬顶，解除它必须改索引格式（postings 压缩），这也是 GSoC 项目的方向。
- **查询优化最容易忽略的两处**：正则标签匹配改写为 or 表达式、Iterator 复用，前者直接影响 Grafana dashboard 加载速度，后者影响百万级 chunk 的查询内存。
- **ACID 里缺的是 I**：没有隔离性时，长查询与 compaction/写入并发会看到混合视图，当前靠快照 block 列表绕开，属于工程妥协而非解决。
- 一句话：TSDB 这一年的工作几乎都在「让重启更快、让内存更省、让查询更轻」，而结构性的天花板（索引上限、隔离性）被留给了下一年。
