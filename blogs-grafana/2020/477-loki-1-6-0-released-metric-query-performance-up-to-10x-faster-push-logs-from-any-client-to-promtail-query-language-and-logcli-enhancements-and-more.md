# Loki 1.6.0 发布：metric 查询性能最高提升 10 倍、任意客户端都能往 Promtail 推日志、查询语言与 LogCLI 增强，还有更多

> 原文标题：Loki 1.6.0 released: Metric query performance up to 10x faster, push logs from any client to Promtail, query language and LogCLI enhancements, and more!
> 原文链接：https://grafana.com/blog/loki-1-6-0-released-metric-query-performance-up-to-10x-faster-push-logs-from-any-client-to-promtail-query-language-and-logcli-enhancements-and-more/
> 发布日期：2020-08-14

---

## 核心要点

- metric 查询路径被重构成独立代码路径（PR 2293），metric query 性能提升 2 到 10 倍。
- query-frontend 侧三处改动叠加：label 查询可拆分并行（PR 2441）、`series` API 可按时间切分（PR 2123）、不依赖时间的 query sharding 最多把一条查询切成 16 片并发执行（PR 1927）。
- Promtail 现在能对外暴露 Loki Push API（PR 2296），任何原本推 Loki 的客户端都可以改推 Promtail，再由 Promtail 转发给另一个 Promtail 或 Loki，顺带解决多 Lambda 读同一日志流导致的 `out of order` 问题。
- Pipeline 新增 `Replace`（PR 2060）与 `Drop`（PR 2496）两个 stage：前者能对密码、邮箱等敏感字段做脱敏或哈希，后者可按正则、行长、日志年龄直接丢弃日志，避免推送注定被 Loki 限额拒绝的数据。
- 查询语言补齐 `bytes_rate`、`bytes_over_time` 与比较运算符，可以写 `count_over_time({foo="bar"}[1m]) > 10` 这样的表达式。
- LogCLI 增强：按 stream label 给日志行上色、`--analyze-labels` 拆解 label 键值组合找高基数、`--limit=` 通过 `--batch=`（默认 1000）分批突破服务端单次 limit；本版本共合并 187 个 PR，升级前务必先读 upgrade guide。

## 导读

这是一篇 Loki 1.6.0 的发布说明，但作者的写法不是罗列 PR，而是沿着 Loki 的组件一条条讲——查询语言、Loki 自身的性能、query-frontend、Promtail、Promtail Pipeline、canary、LogCLI。读完你会知道这个版本最该关注的是 metric 查询的性能重构（2–10 倍）和 query sharding 的扩容，以及 Promtail 变成「可接收 Loki 协议的服务端」之后能玩出哪些拓扑。作者也明确提醒了升级风险：跨版本变更不少，请先读升级指南。

---

Loki 项目一直很忙！我们又一次让两次发布之间的间隔拖得太长，新东西多到我没法全部列出来。但这不影响我试一试，那就开始吧。

换个节奏：这次我不按「有趣的 PR 列表」来讲，而是顺着 Loki 的各个组件，用段落的方式把改动讲一遍。看看效果如何。

先说一句：恭喜 [@adityacs](https://github.com/adityacs) 成为 Loki 团队的新成员！过去一年 Aditya 一直在稳定地为 Loki 做贡献，一次比一次好。下面清单里的很多条目都要归功于他的努力。谢谢你 Aditya，欢迎加入团队！

深入这一长串功能，从 Loki 本身说起，先聊**查询语言**的补充。[PR 2150](https://github.com/grafana/loki/pull/2150) 引入了 `bytes_rate`（计算日志流每秒的字节速率）和 `bytes_over_time`（返回日志流的字节大小）。[PR 2182](https://github.com/grafana/loki/pull/2182) 引入了一长串比较运算符，让你可以写 `count_over_time({foo="bar"}[1m]) > 10` 这样的查询。详细说明请看对应的 PR。

性能方面做了很多改进，可以归成两类。第一类是 **Loki 自身的改进**：

[PR 2216](https://github.com/grafana/loki/pull/2216)、[PR 2218](https://github.com/grafana/loki/pull/2218) 和 [PR 2219](https://github.com/grafana/loki/pull/2219) 都改进了查询过程中内存的分配与复用方式。

[PR 2239](https://github.com/grafana/loki/pull/2239) 针对某一类场景是巨大的改进：查询覆盖了大量在时间上相互重叠的日志流。当 Loki 要把所有这些流按时间顺序排好时，重叠的数据现在会在内部被缓存。

把最好的留到最后：[PR 2293](https://github.com/grafana/loki/pull/2293) 是对 Loki 内部「日志查询」与「metric 查询」处理方式的一次大重构，为 metric 查询拆出了独立的代码路径以做进一步优化。metric 查询性能现在快了 2 到 10 倍。

第二类性能改进作用于 **query-frontend**。任何运行它的人都会从这几处受益：[PR 2441](https://github.com/grafana/loki/pull/2441) 改进了 label 查询的拆分与并行查询方式；[PR 2123](https://github.com/grafana/loki/pull/2123) 允许对 `series` API 的查询按时间切分并行；最后也是最重要的 [PR 1927](https://github.com/grafana/loki/pull/1927)，让范围大得多的查询能够被 shard 并并行执行。Query sharding 本身是个大话题，粗略地说：这种 sharding 不依赖时间，而是利用 Loki 已有的数据存储方式，把一条查询拆成 16 份同时查询。

> 💡 **译注**：这里说的「不依赖时间」是理解 LogQL 查询成本的关键。Loki 按 stream（label 集合）把日志切成 chunk 存储，同一条查询在时间维度上已经天然被 index 过滤掉了大半；剩下的开销主要来自「要扫多少个 stream 的 chunk」。所以把查询按 stream 哈希拆成 16 片并行，等于把单机的 CPU/IO 压力摊到 16 个 querier 上，而不用改数据的物理布局。代价是每片都要各自做一次 label 匹配与合并，查询并发度不够时反而更慢——这也是为什么它只在 query-frontend 里按需启用。

另外还有几个值得一提的：[PR 2453](https://github.com/grafana/loki/pull/2453) 改进了查询超时时的错误信息，因为 `Context Deadline Exceeded` 实在不怎么直观。[PR 2336](https://github.com/grafana/loki/pull/2336) 提供了两个新 flag，启动时把完整的 Loki 配置对象打印出来。提醒一下：配置项非常多，很多并不适用于你的环境（比如你没在用的存储配置），但排障时这确实是个很有用的工具。还是「最好的留到最后」这个主题：[PR 2224](https://github.com/grafana/loki/pull/2224) 和 [PR 2288](https://github.com/grafana/loki/pull/2288) 改进了用 memberlist 共享 Ring 运行 Loki 的支持，不再需要 Consul 或 Etcd。这块我们很快得补一篇更好的文档或博客！

**Promtail** 也不甘示弱，有一长串令人兴奋的新功能。对我来说最兴奋的是 [PR 2296](https://github.com/grafana/loki/pull/2296)：它让 Promtail 对外暴露 Loki Push API。有了它，任何客户端都可以像推给 Loki 一样推给 Promtail，然后 Promtail 再把这些日志转发给另一个 Promtail 或 Loki。配合 Loki Docker Logging Driver 有很好的用例：如果你想用更简单的方式配置 pipeline 或暴露指标采集，把 Docker driver 指向一个 Promtail 实例就行。另一个用例是把该功能与 [PR 2282](https://github.com/grafana/loki/pull/2282) 结合——那里有一个 Amazon Lambda 示例，可以用 fan-in 的思路加上 Promtail 的摄入时间戳，绕过多个 Lambda 处理同一日志流时产生的 `out of order` 问题。这是从高基数来源取日志、又不额外增加高基数 label 的一种办法。

> 💡 **译注**：`out of order` 在 Loki 里是硬性拒绝，不是「乱序容忍」：同一 stream 的样本时间戳必须单调递增，否则整批写入失败。多个 Lambda 并发消费同一日志流时，谁先到 Loki 完全由网络和调度决定，于是必然撞上乱序。Promtail 的解法是「先聚再排」——fan-in 到单个 Promtail，由它按到达顺序重新打摄入时间戳，用时间戳的单调性换掉事件的真实发生时间。这属于典型的用写入侧的一点点失真，换掉一整类 429/400 错误。

**Promtail Pipeline** 也新增了几个很实用的 stage。[PR 2060](https://github.com/grafana/loki/pull/2060) 引入 `Replace` stage，让你在日志行内查找并替换或删除文本。结合 [PR 2422](https://github.com/grafana/loki/pull/2422) 和 [PR 2480](https://github.com/grafana/loki/pull/2480)，你现在可以在日志行里找到密码、邮箱这类敏感数据，把它替换成 `****`，或者对值做哈希——既防止被直接读取，又仍然能在日志里追踪这个值。Pipeline 新增项的最后一个是 [PR 2496](https://github.com/grafana/loki/pull/2496)，它加了 `Drop` stage，可以按若干条件丢弃日志行，包括正则匹配内容、行长、以及日志行的年龄。后两个条件很有用：你已经知道某些日志会因为 Loki 服务端配置的限额而被拒绝，那就不必再发过去。

其他客户端/agent 消息：[PR 1822](https://github.com/grafana/loki/pull/1822) 为 Loki 增加了 Logstash 输出插件。如果你已经有 Logstash 部署，现在可以用这个插件把日志发给 Loki，方便试用，或者在保留现有日志体系的同时并行使用 Loki。

接着是 **Loki Canary**：细节我不展开，将来会有博客专门讲，但 canary 现在对数据完整性的检查激进得多，包括在更长的时间窗上抽查日志、以及跑 metric 查询来验证 `count_over_time` 的准确性。细节见 [PR 2344](https://github.com/grafana/loki/pull/2344)。

最后想特别提一下**命令行查询工具 LogCLI** 的几个很妙的补充。[PR 2470](https://github.com/grafana/loki/pull/2470) 允许你按日志流的 label 给日志行上色，作为区分 stream 的直观视觉标识。

[PR 2497](https://github.com/grafana/loki/pull/2497) 扩展了 LogCLI 对 Loki `series` API 的查询，加了 `--analyze-labels` flag，可以给出 label 键值组合的详细分布。这对发现 Loki 里不规范的 label 用法、或找出高基数 label 非常有用。这个版本的收尾是 [PR 2482](https://github.com/grafana/loki/pull/2482) 带来的一个很实用的能力：LogCLI 会自动向 Loki 分批请求，从而允许用 `--limit=` 指定远大于 Loki 服务端限制的数量。LogCLI 会按 `--batch=` 参数（默认 1000）把请求拆成一系列查询依次发出，直到达到你要求的 limit。

我觉得总结到这里是个不错的停点，但这次还加了很多很棒的东西：这个版本总共合入了 187 个 PR！谢谢大家！

完整列表请看 [CHANGELOG](https://github.com/grafana/loki/blob/v1.6.0/CHANGELOG.md)。

最后一点：*请*花点时间读一下[升级指南](https://github.com/grafana/loki/blob/master/docs/sources/operations/upgrade.md)。我们一直在努力让运行 Loki 成为一件顺畅的事。但正如那个页面所说，软件很难，有时候我们需要你的帮助，才能让 Loki 不必为那些难以无缝完成的错误与改进承担后果。

---

## 总结

- **升级的最大收益在 metric 查询**：PR 2293 把日志查询和 metric 查询拆成两条代码路径，2–10 倍的提升来自不再让 metric 查询走为日志查询优化的那条路，而不是某个单点优化。
- **query sharding 是横向扩容的主力**：16 片并行不依赖时间维度，扩展的是「同一条查询能用到多少个 querier」，但要配合足够的 querier 副本，否则并行度变成排队。
- **Promtail 从 agent 变成可接收的网关**：暴露 Push API 之后，它可以在拓扑里充当 fan-in 点、协议转换点和统一的 pipeline 执行点，也顺带成为绕开 `out of order` 的手段。
- **`Drop` stage 是给限额做前置过滤的**：按行长、年龄丢弃，本质上是在客户端预演服务端的拒绝条件，省掉注定失败的写入；但丢弃发生在采集侧，事后无法补回，策略要慎重。
- **`Replace` + 哈希是脱敏的正确姿势**：直接删除会丢失可追踪性，哈希后仍能在日志里关联同一个值，这是 1.6.0 里对合规场景最实用的组合。
- **跨版本升级要读 upgrade guide**：作者本人在公告里专门点名，187 个 PR 里包含 Breaking change 与配置语义调整，直接滚动升级风险自负。
