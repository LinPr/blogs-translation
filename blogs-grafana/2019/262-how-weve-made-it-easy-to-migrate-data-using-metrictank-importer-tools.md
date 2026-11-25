# 我们如何用 Metrictank Importer 工具让数据迁移变简单

> 原文标题：How We’ve Made It Easy to Migrate Data Using Metrictank Importer Tools
> 原文链接：https://grafana.com/blog/how-weve-made-it-easy-to-migrate-data-using-metrictank-importer-tools/
> 发布日期：2019-09-19

---

## 核心要点

- 需求来自 Metrictank 与 Grafana Cloud 客户：他们普遍需要把已有的 Graphite 数据导进来，所以 importer 工具被[重构](https://github.com/grafana/metrictank/pull/1291)成可插拔存储的形态。
- 工具拆成 reader 与 writer 两个进程：reader 跑在客户侧读取 Whisper 文件，writer 跑在 Grafana Labs 侧负责落库。
- writer 改为复用 Metrictank 标准的 Store 接口，因此**现在和未来**新增的每种后端存储都能自动支持导入，并顺带继承该存储已有的优化。
- reader 负责 schema 转换：把客户数据的 schema 自动对齐到 Metrictank 的 schema，还能把导入的指标搬进新的 namespace。
- 传输格式换成了 Metrictank 内部使用的 gorilla-tsz 编码 chunk，这既显著节省带宽，也让将来为其他数据格式写 reader 变得容易。
- writer 与数据源无关，只认 chunk 格式，所以同一套 writer 之后可以被复用来做**存储之间**的数据迁移，比如集群迁移。

## 导读

这篇是 Grafana Labs 工程师对 Metrictank importer 重构的技术说明，篇幅不长但信息密度高。它回答的问题是：当一家公司要从 Graphite 迁到 Metrictank（或 Grafana Cloud）时，历史数据怎么搬进去，而且这个搬运过程怎么才能不只服务「Whisper → Cassandra」这一种组合。答案是把导入拆成读写两端、让 writer 只依赖存储接口、让两端之间只传 Metrictank 自己的 chunk 格式。读完你能理解这个设计为什么能同时解决三个问题：新存储自动可导入、带宽成本下降、以及导入工具被复用来做存储间迁移。文末只留了一个联系入口，没有公开的 CLI 用法细节，真正要动手时仍需与官方协作。

---

我们的 [Metrictank](https://github.com/grafana/metrictank) 和 [Grafana Cloud](/cloud?pg=how-weve-made-it-easy-to-migrate-data-using-metrictank-importer-tools&plcmt=in-text) 客户里，有大量需求是希望能把已有的 Graphite 数据导入进来，所以我们[最近重构了](https://github.com/grafana/metrictank/pull/1291) importer 工具，让这个过程更简单。

几年前我写过一个把 Whisper 数据导入 Cassandra 的小工具。那时候 Cassandra 是 Metrictank 唯一支持的存储。但从那时起我们加了 Bigtable，而且很可能还会加更多存储。所以我们需要改造这些重要的工具，让它们能把数据导入 Metrictank 现在支持、以及将来支持的所有类型的存储。

有两个工具协同工作：一个 reader，一个 writer。

reader 运行在客户自己的基础设施上、也就是源数据所在的地方。它目前只支持 Graphite 的 [Whisper 格式](https://github.com/graphite-project/whisper)。importer writer 运行在我们这一侧，接收 reader 发来的数据并写入存储——而 Metrictank 也正是从那里读取数据。

下面这张图是这两个进程与存储之间的关系：

{{< figure src="/images/posts/grafana/262-how-weve-made-it-easy-to-migrate-data-using-metrictank-importer-tools/01-flow.svg" caption="reader 与 writer 分处两侧：reader 在客户环境读 Whisper 并完成 schema 转换，writer 只认内部 chunk 格式，再经由标准 Store 接口写进任意受支持的存储。" >}}

重构 writer 时，我们把它改成使用标准的 Store 接口。这意味着它可以向 Metrictank 里已有的所有存储导入数据。而且每次我们给 Metrictank 增加一种新存储，importer writer 就自动能用了。一个很大的额外好处是：由于我们复用了已经为 Metrictank 实现的存储，我们也顺带得到了这些存储里已有的那些优化。

reader 在某些情况下会转换数据的 schema。在我们的基础设施里，数据是用一套 schema 存储的。当客户想导入数据时，客户的数据往往落在另一套 schema 里，所以我们需要转换它，让它和我们的 schema 对齐。新版改进过的 reader 会自动帮我们做这件事：比较两套 schema，找出把数据从一套转成另一套的最佳方式。如果客户需要，它还能把导入的指标搬到一个新的 namespace 下。

> 💡 **译注**：为什么「schema 不同」不是个小问题？在 Graphite 体系里，一条指标的标识是一个用点号分层的路径字符串（如 `servers.web01.cpu.user`），索引与聚合都基于这个字符串；而 Metrictank 为了高效查询，会把路径拆成 name、tags、interval、unit 等字段建索引，并对不同 interval 的数据分表存放。这就意味着「导入」不是把文件字节搬过去，而是要把「一条路径」重新解释成「一组带结构的标签 + 对应的元数据」，同时还要处理原始数据的采集间隔与 Metrictank 期望的间隔不一致时的换算。schema 比较自动化做的就是这类映射推断；如果客户的命名完全没有层级结构，映射就会变得很勉强，这也是历史上大批量 Graphite 迁移最费人力的地方。

我们也改了两端之间传输数据的线上格式。现在用的就是 Metrictank 内部以及持久化存储里使用的同一种格式（gorilla-tsz 编码的 chunk）。这让将来为不同类型的数据写更多 reader 变得容易，同时也显著节省了带宽。

由于 writer 对你实际做什么非常不敏感——它基本上只是以那种格式接收数据并写入存储——我们现在也可以把它用在别的用途上。不同类型存储之间的数据迁移变得容易多了，这可以用来做集群迁移。

举例来说，如果我们想把数据从一种数据库迁到另一种数据库，我们可以用同一个 writer。我们只需要把它指向某个我们想写入的 Metrictank 存储，然后写一个 reader：它从源端读取数据，转换成我们用来把数据送进存储的那种内部格式，再通过网络发给 writer。到了那边，数据就被写进存储。

如果你是 Metrictank 或 Grafana Cloud 的客户，想使用 importer 工具，[联系我们](mailto:hello@grafana.com)寻求帮助。

## 总结

- 这个重构的核心不是「支持更多存储」，而是**把 writer 对数据源的依赖彻底去掉**：它只认一种内部 chunk 格式和一个 Store 接口，于是「支持新存储」变成了「实现 Store 接口」的自然结果，而不是每次都要改导入代码。
- 读写分离同时解决了部署边界问题：reader 必须待在客户的网络里（数据在那儿），writer 必须待在存储旁边（带宽与权限），两端用紧凑格式通信正好切在这个接缝上。
- 带宽优化不是附带的：换成 gorilla-tsz chunk 之后，导入过程中的数据传输量显著下降，这对「把几年的历史数据搬一次」这种场景是实打实的成本项。
- 一个容易被低估的复用面：同一个 writer 可以做**存储到存储**的迁移，因为对它来说源端只是一个「能产出内部格式的 reader」；这让集群迁移不必另写一套工具。
- 边界与限制：reader 当时只支持 Whisper，也就是说 Prometheus / InfluxDB 等来源还不在这条路径上；文中也没有公开 CLI 参数、并发度、断点续传等运维细节，实际使用需要联系官方。
