# Loki v1.5.0 发布：不再依赖独立的索引存储

> 原文标题：Loki v1.5.0 released, with no more dependency on a separate index store
> 原文链接：https://grafana.com/blog/loki-v1-5-0-released-with-no-more-dependency-on-a-separate-index-store/
> 发布日期：2020-05-21

---

## 核心要点

- 1.5.0 引入新的索引选项 `boltdb-shipper`，让 Loki 只需要一个对象存储（S3、GCS、Filesystem 等）即可运行，不再需要 DynamoDB、Bigtable、Cassandra 这类独立索引库。
- 机制是「内存中的 boltdb 索引 + 周期性把快照推到对象存储」，通过对象存储共享索引信息；官方明确说这条路还有很多 bug 和改动要做，属于**实验性**特性。
- 升级最大的坑在配置：依赖的 Cortex 库从旧版本跳到 Cortex 1.0，后者做了大规模破坏性配置变更，旧配置会直接报错。
- Docker 镜像的运行用户从 `root`（`0:0`）改为 `loki`（`10001:10001`），影响低于 1000 的非默认端口绑定，也影响 `filesystem` store 下既有文件的读写权限。
- 默认数据目录从 `/tmp/loki/index`、`/tmp/loki/chunks` 搬到 `/loki/index`、`/loki/chunks`，用 volume 持久化的 docker / docker-compose 部署必须改挂载点。
- 这个版本合计合并了近 140 个 PR。

## 导读

这篇是 Loki 1.5.0 的发布公告，回答的是一个运维层面的问题：能不能把 Loki 的依赖从「对象存储 + 一个专用索引数据库」砍成只剩对象存储。答案是能——`boltdb-shipper` 把索引做成本地 boltdb 加定期快照上传，于是 DynamoDB / Bigtable / Cassandra 这一层可以整个去掉。但公告同时给了明确的警告：特性本身是实验性的，而升级过程因为 Cortex 1.0 的配置重构会直接失败。读完你会知道这套索引怎么工作、为什么它降低了运维成本、以及升级前必须先做哪几件事。

---

今天我们发布了 Loki 1.5.0！这个版本带来了一些非常令人兴奋的消息，同时也给运行 Loki 的人一点提醒。

## 重大消息

这个版本里我最希望大家记住的特性，是引入了一个名为 `boltdb-shipper` 的新索引选项。感谢 [Sandeep Sukhani](https://grafana.com/author/sandeep/?pg=loki-v1-5-0-released-with-no-more-dependency-on-a-separate-index-store&plcmt=in-text) 和团队为这个[特性](https://github.com/grafana/loki/pull/1837)付出的巨大努力。这个新索引让你可以只用一个对象存储（S3、GCS、Filesystem 等）来运行 Loki；你不再需要一个专用的独立索引存储（DynamoDB、Bigtable、Cassandra 等）！

`boltdb-shipper` 索引使用内存中的 boltdb 索引，但会按固定间隔把快照发送到对象存储。这样就能通过对象存储来共享索引信息。这个方案还有很多挑战、要修的 bug 和要做的改动，但**这就是 Loki 前进的方向**。收益是巨大的：它极大地简化了 Loki 的部署，并进一步降低了运维成本。

**这个特性非常新，而且非常实验性**——尽管如此，它在 1.5.0 里[今天就可以试](https://grafana.com/docs/loki/latest/operations/storage/boltdb-shipper?pg=loki-v1-5-0-released-with-no-more-dependency-on-a-separate-index-store&plcmt=in-text)。所以去试试吧！告诉我们它用起来怎么样，帮我们在把它做成 Loki 未来索引存储的过程中把 bug 清干净！

![boltdb-shipper 的索引路径：ingester 在内存里维护 boltdb 索引，按周期把快照上传到对象存储，querier 从对象存储取快照再回对象存储读 chunk，独立索引库被整个移除。](/images/posts/grafana/418-loki-v1-5-0-released-with-no-more-dependency-on-a-separate-index-store/01-boltdb-shipper.svg)

> 💡 **译注**：关键在「快照」而非「复制」——每个 ingester 各自持有一份内存 boltdb，里面只装自己写入的那部分索引，上传到对象存储时按「表 + 时间窗」命名，于是不同 ingester 的快照天然互补、不会互相覆盖。查询侧因此要做两件事：先按时间范围把相关快照下载到本地（这也解释了为什么 querier 需要可写的本地盘），再合并成一份只读索引去定位 chunk。代价是索引有延迟——最新写入的数据要等到下一个快照周期才对其他组件可见，所以近期数据的查询依然要走 ingester 的实时路径。之所以敢去掉独立索引库，是因为 Loki 的索引是**按标签哈希分桶、按时间分表**的，本身就能切成互不依赖的片段；换成需要全局有序的倒排索引，这个方案立刻不成立。

## 重要升级须知

给 Loki 运维人员一句提醒。Loki 1.5.0 把 Cortex 库依赖升级到了 Cortex 1.0，而后者包含大量破坏性的配置变更。Cortex 的维护者在 1.0 里借机统一了配置项——这可能导致你当前的 Loki 配置在 1.5.0 上直接报错。

对此我们表示歉意，我们一直努力在代码简洁性与用户/运维体验之间找到合适的折中。在这个案例里，我们选择保持与 Cortex 一致的简化配置，而不是做一个更复杂、更容易出错的内部配置映射，或者为同一个功能支持多个配置名。这确实会让部分配置出现破坏性变更；不过它们会快速失败（fail fast），希望你很容易就能改好继续。

我们建议从 [GitHub release 页面](https://github.com/grafana/loki/releases/tag/v1.5.0)下载一个 Loki 1.5.0 的发布二进制，用 `-config.file=yourconfig.yaml` 跑一次，看会不会抛出配置相关的错误。任何非法的配置项都会快速失败，你可以参考这份[带注释的变更清单](https://cortexmetrics.io/docs/changelog/#config-file-breaking-changes)确认新值该写什么。

另一个需要注意的重要改动：Docker 镜像里 Loki 进程的运行用户从 `root`（`0:0`）变成了 `loki`（`10001:10001`）。如果你用低于 1000 的非默认端口（HTTP 或 GRPC）运行 Loki，这可能影响到你。

如果你用的是 `filesystem` store，Docker 用户变更也可能影响你。既有文件需要对新用户可读，同时该位置也要对新用户可写。

最后，如果你通过 docker-compose 或直接用 docker 运行 Loki，并挂载 volume 来持久化存储，那么 Loki 默认查找文件的目录已经从 `/tmp/loki/index` 变成 `/loki/index`，从 `/tmp/loki/chunks` 变成 `/loki/chunks`。你可能需要相应地调整挂载。

[升级指南](https://grafana.com/docs/loki/latest/operations/upgrade?pg=loki-v1-5-0-released-with-no-more-dependency-on-a-separate-index-store&plcmt=in-text)里有关于所有这些改动的更详细信息。

> 💡 **译注**：这次「配置破坏」的根因不是 Loki 自己改了设计，而是它在库层面跟着 Cortex 走。Cortex 1.0 为了让 OSS、Cloud、Enterprise 共用一套配置，把历史遗留的别名、拼写不一致的键、默认值所在的层级统一了——老配置里那些 `auth_enabled` 的旧位置、`chunk_store_config` 与 `storage_config` 的重叠项，都被视为非法。选择「快速失败」而非「兼容别名」是有意的：一个静默生效的错配置，比一次启动失败危险得多，后者最多耽误一次重启，前者可能让你以为限流、保留策略在生效而实际没有。所以升级的正确顺序是先跑 `-config.file` 做一次 dry run，再动生产。

## 关于 Loki 的更多内容

如果你对 Loki 的新特性和改进还意犹未尽，可以看看[完整 changelog](https://github.com/grafana/loki/blob/v1.5.0/CHANGELOG.md)里的更多亮点。这个版本实际上合入了近 140 个 PR！

如果你想听更多关于 boltdb-shipper、其他新特性乃至更令人兴奋的后续特性的内容，可以看明天（5 月 21 日周四，太平洋时间 9:30 / 美东时间 12:30 / UTC 16:30）我和 Cyril Tovena 关于 [Loki 的未来](https://grafana.com/go/grafanaconline/loki-future/?isource=blog&pg=loki-v1-5-0-released-with-no-more-dependency-on-a-separate-index-store&plcmt=in-text)的 GrafanaCONline 演讲！

---

## 总结

- **收益是运维面而非功能面**：`boltdb-shipper` 没有增加查询能力，它去掉的是 DynamoDB / Bigtable / Cassandra 这个必须单独运维、单独计费的组件。
- **它是实验性的，原文说得很直白**：「还有很多挑战、要修的 bug 和要做的改动」。1.5.0 阶段适合验证与预演，不适合把关键日志链路压上去。
- **升级的真实风险在配置，不在数据**：先下载二进制用 `-config.file` 跑一次，让非法配置项在启动时就暴露，别等到滚动重启中途才发现。
- **三个容易漏的连带改动**：镜像用户变成 `10001:10001`（低于 1000 的端口绑不上）、`filesystem` store 的既有文件权限、以及 `/tmp/loki/*` 到 `/loki/*` 的挂载点迁移。
- 一句话：1.5.0 是 Loki 把索引从「专用数据库」交给「对象存储」的起点，方向已定，但这个版本还只是可试。
