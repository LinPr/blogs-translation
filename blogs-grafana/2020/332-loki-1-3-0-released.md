# Loki 1.3.0 发布！

> 原文标题：Loki 1.3.0 Released!
> 原文链接：https://grafana.com/blog/loki-1-3-0-released/
> 发布日期：2020-01-23

---

## 核心要点

- Loki 1.3.0 的核心新功能是 Loki Query Frontend，但只对微服务模式（microservices mode）部署生效，单进程模式用户还要再等。
- Query Frontend 位于 querier 之前，按时间对大查询做分片，让多个 querier 并行执行一个原本要串行跑完的大查询。
- 顺带发布的 1.1.0 与 1.2.0 修了 Loki HTTP API 与 Prometheus API 的不兼容，并在 Promtail 和 Loki 里更换了标签指纹的哈希算法，减少哈希碰撞导致的乱序（out of order）报错。
- 压缩算法可配置：gzip 压缩率高但太慢拖慢查询，LZ4 在速度与压缩率之间平衡但输出不确定（相同数据产出不同 checksum），最终选定 Snappy——速度优于 gzip，存储效率让位于速度。
- 新增 `chunk_target_size`，当前目标是 1572864 字节（1.5MB）的 chunk，减轻了 GCS 压力但对 Memcached 不友好，团队在评估 Redis。
- 复制因子大于 1 时，跨 ingester 周期同步 chunk 让写入量从源数据的约 2.9 倍降到 1.5 倍；Promtail 新增 syslog 接收支持。

## 导读

这是 Loki 1.3.0 的发布公告，同时补记了此前低调发布的 1.1.0 与 1.2.0。文章回答了「这一版值不值得升」：如果你跑的是微服务模式，Query Frontend 是实打实的性能升级，把大查询按时间切开并行执行；如果你跑单进程模式，这版基本没有你的份。其余改动集中在写入侧的存储成本上——可配置压缩算法、更大的目标 chunk、跨 ingester 同步去重，其中去重一项就把写入量从源数据的 2.9 倍压到了 1.5 倍。读完你会明白这些数字背后的取舍，以及为什么「更快的压缩算法」有时反而会破坏去重。

---

## 1.3.0 发布了（还有 1.2.0 和 1.1.0）！

欢迎来到 2020 年！（Loki 团队在这件事上有点慢。）为开启新的一年，我们发布 Loki 1.3！任何以微服务模式运行 Loki 的人都会为这个版本兴奋，因为它引入了 Loki Query Frontend。（如果你没用微服务模式，请耐心——好东西很快也会到你那边。）

Query Frontend 位于 querier 之前，允许按时间对查询做分片。这让你的 querier 能把大查询拆成更小的片段并并行执行。

去年年底我们还发布了 1.1.0 和 1.2.0，但没怎么宣传，所以我也来讲讲那两个版本的亮点。

## 1.1.0 与 1.2.0

这两个版本主要解决了 Loki HTTP API 与 [Prometheus](/oss/prometheus/?pg=loki-1-3-0-released&plcmt=in-text) API 之间的一些不兼容问题。但我们也发现，用于计算 stream 指纹（fingerprint）的标签哈希算法比我们以为的更容易碰撞，所以在 Promtail 和 Loki 内部修改了这个行为来缓解。这一缓解应当有助于减少你从 Loki 收到的乱序（out of order）错误——这些错误可能正是哈希指纹碰撞导致的。

这两个版本里还合并了相当多的其他 PR。我建议你看看 [1.1.0](https://github.com/grafana/loki/blob/v1.1.0/CHANGELOG.md#110-2019-12-04) 和 [1.2.0](https://github.com/grafana/loki/blob/v1.2.0/CHANGELOG.md#120-2019-12-09) 的变更日志。

## 1.3.0 的性能改进！

如前所述，这个版本的亮点是 Query Frontend，我们计划很快专门写一篇更详细的文章来解释这个改动！不过，如果你想看我们现在是怎么用它，可以看看[这处 jsonnet 改动](https://github.com/grafana/loki/pull/1442/files?file-filters%5B%5D=.libsonnet)。

除了 Query Frontend，我们还做了若干提升 Loki 性能的改动：

### 可配置的压缩算法

[PR 1411](https://github.com/grafana/loki/pull/1411) 引入了选择压缩算法的能力。我们发现 gzip 的压缩效果很好但非常慢，这导致了查询响应变慢。

LZ4 在速度和压缩性能之间是个不错的折中。但我们遇到了压缩后 chunk 输出不确定的问题（两个 ingester 压缩同样的数据会产出 checksum 不同的 chunk，尽管它们解压后仍然是同样的输入数据）。这干扰了下面那项用于减少重复的 chunk 同步改动。

Snappy 目前是我们选定的压缩算法。它在速度上远胜 gzip，但存储效率不如它。对我们来说这是可接受的取舍。

> 💡 **译注**：为什么压缩算法的「输出确定性」会和去重扯上关系？Loki 的 chunk ID 由内容哈希算出（和 Cortex 一样是内容寻址），三副本各自压缩、刷盘，存储层靠 ID 相同来只留一份。LZ4 的实现允许多种合法的压缩输出对应同一份原始数据，于是两个 ingester 即使输入完全相同，算出的 checksum 也不同——去重就失效了，同一份日志被存了三份。所以这里选 Snappy 不是因为它压得更好，而是因为它输出稳定，能让去重真正生效；牺牲的那点压缩率远小于省下的重复存储。

### 目标 chunk 大小

[PR 1406](https://github.com/grafana/loki/pull/1406) 增加了 `chunk_target_size` 配置，指示 Loki 在刷盘前尽量把 chunk 填到目标大小。这让你能生成比以前更大的 chunk，有助于降低存储系统的开销以及查询的开销。我们目前的目标是 1572864 字节（1.5MB）的 chunk，这减轻了我们在 GCS 上的负担。但它也给 Memcached 带来了一些问题，Memcached 不喜欢存这么大的对象。我们很快会看看 Redis 在处理这种大小的对象时是否表现更好。

### 更好地同步已刷出的 chunk 以减少重复

如果你的复制因子大于 1，[PR 1438](https://github.com/grafana/loki/pull/1438) 会让你感兴趣。在 [Bryan Boreham](https://www.weave.works/blog/how-i-halved-the-storage-of-cortex) 为 Cortex 所做工作的基础上，我们给 Loki 增加了一套机制，周期性地在 ingester 之间同步 chunk。这让 Loki 能复用 Cortex 里的代码，在刷到后端存储时对 chunk 去重。在我们的环境里，写入的日志数据量从大约源数据大小的 2.9 倍（复制因子 3）降到了源数据大小的 1.5 倍。

我们也计划单独写一篇文章来更好地解释它是怎么工作的、以及怎么用！

{{< figure src="/images/posts/grafana/332-loki-1-3-0-released/01-write-path.svg" caption="Loki 1.3 的写入去重路径：三个 ingester 各自压缩同一份日志，周期性同步后因为内容和 checksum 一致，刷到后端存储时只落一份——这也是压缩算法必须输出确定的原因。" >}}

### Promtail 支持 syslog

感谢 Sebastian Widmer 贡献了[对 Promtail 的改动](https://github.com/grafana/loki/pull/1275)，让它能够监听 syslog 消息并发送给 Loki！

关于 Promtail agent 的职责边界一直有些争论——它是否应该只做 tail 文件之外更多的事。但我们喜欢我们的 agent，并希望人们尽可能多地使用它。很多人表达过希望把能力扩展到支持 syslog，所以在 Sebastian 的大力贡献下，Promtail 现在支持了。

我们还没有真正充分测试过这个功能，所以你可能仍然需要在 Promtail 前面放一个完整的 syslog 服务器来收集 syslog 数据，但请试一试并告诉我们它表现如何！

## 接下来是什么？

我们还有几篇与 Loki 相关的博客文章要发，聊 2020 年 Loki 会带来什么，敬请关注！

在此期间，看看这个版本的[完整变更日志](https://github.com/grafana/loki/blob/v1.3.0/CHANGELOG.md)。

---

## 总结

- **先确认部署模式**：Query Frontend 只服务微服务模式，单进程模式在这一版拿不到收益；升级前先看自己的部署形态，别指望单机版变快。
- **压缩算法的第一约束是确定性，不是压缩率**：内容寻址去重依赖相同输入产出相同 ID，任何引入非确定性的优化都会静默吃掉去重收益，表现为存储量翻倍而不是报错。
- **更大的 chunk 是双刃剑**：1.5MB 的 chunk 降低了 GCS 这类对象存储的请求数与开销，但会把压力转移给缓存层，Memcached 对单对象大小有硬约束，此时换 Redis 是常见出路。
- **去重的收益要按副本数算**：2.9 倍降到 1.5 倍对应复制因子 3，说明三副本里有两份在刷盘时被收敛掉了；复制因子为 1 时这项改动没有意义。
- **syslog 支持仍属早期**：官方自己说没有充分测试，生产环境建议仍在 Promtail 之前保留真正的 syslog 服务器做聚合。
- 一句话：这一版的主线是「把同样的日志用更少的字节存下来」，Query Frontend 只是顺带的查询侧红利。
