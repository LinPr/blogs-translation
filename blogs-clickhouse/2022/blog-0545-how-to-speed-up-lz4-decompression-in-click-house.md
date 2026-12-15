# 如何加速 ClickHouse 中的 LZ4 解压？

> 原文标题：How to speed up LZ4 decompression in ClickHouse?
> 原文链接：https://clickhouse.com/blog/how-to-speed-up-lz4-decompression-in-click-house
> 发布日期：2022-07-12

---

## 核心要点

- 这是一条**引子式短文**：官方博客只留了两段与一个「Read further」外链，完整分析在 Habr 的 Yandex 公司博客上。
- 现象：在 ClickHouse 里跑查询，profiler 里 `LZ_decompress_fast` 经常排在前列，也就是说大量 CPU 时间花在解压而不是计算上。
- 原因：ClickHouse 以压缩形式存数据，查询时其它环节都已被优化到接近极限，剩下的开销自然显形为解压。
- 由此引出真正的问题：面对不同数据特征，如何挑选最合适的压缩算法。

## 导读

分析型查询的性能瓶颈往往不在 SQL 本身，而在「把数据从磁盘搬进内存」这一段。ClickHouse 的存储是压缩的，查询路径上其他环节都优化得很充分之后，解压就成了 profiler 里最显眼的那个函数。这篇短文只提出了问题——为什么 `LZ_decompress_fast` 会排到前面，以及该怎样为不同数据选压缩算法。完整推导与基准测试在 Habr 原文里，这里如实呈现导语，不代为补全。

---

在 [ClickHouse](https://clickhouse.com/) 里执行查询时，你可能会注意到 profiler 经常把 `LZ_decompress_fast` 这个函数排在前列。这是怎么回事？这个问题让我们开始思考：怎样才能选出最好的压缩算法。

ClickHouse 以压缩形式存储数据。执行查询时，ClickHouse 会尽量少做事情，以便节省 CPU 资源。在许多情况下，所有可能耗时的计算都已经被很好地优化过，而且用户写的查询本身也经过了深思熟虑。那么剩下的就只有解压了。

[继续阅读](https://habr.com/en/company/yandex/blog/457612/)

> **Note**
> 原文正文到此为止：ClickHouse 官方博客上的这一篇只保留了问题描述，完整的分析、算法对比与基准数据通过上方链接跳转到 Habr（Yandex 公司博客）。本站不对该外链内容做转述或补写。

> 💡 **译注**：为什么解压会成为瓶颈？因为列式存储把压缩做到了极致——同一列的数据类型一致、重复度高，压缩率可以做到很高，代价是所有读取都必须先解压。于是查询的总耗时约等于「解压 + 计算」，当 SQL 写得足够简单、向量化执行又把计算压到极低时，解压的占比自然上升，profiler 就会把它顶到最前面。这也解释了 ClickHouse 为什么提供可选的 `CODEC`：对常被全量扫描的列，用更快的算法（LZ4、ZSTD 低等级）换 CPU；对冷数据或解压次数少的列，用 `ZSTD(高等级)`、`Delta`、`DoubleDelta`、`Gorilla` 这类编码换磁盘空间和 IO。选算法的依据不是「哪个压缩率最高」，而是「这一列会被解压多少次」。

## 总结

- 本文是一条入口：它记录的现象（`LZ_decompress_fast` 排在 profiler 前列）比结论更有价值。
- 现象背后的机制是列式存储的固有取舍——压缩率越高，读取时解压开销越大，热列尤其明显。
- 推论是压缩算法要按列的访问模式来选，而不是全局统一；ClickHouse 用列级 `CODEC` 支持这种细粒度选择。
- 排查方向：先看 profiler 里解压占比，再针对该列的 `CODEC` 做 A/B，而不是盲目升级硬件。
- 完整分析在 [Habr 原文](https://habr.com/en/company/yandex/blog/457612/)，值得顺着读完再做调优。
