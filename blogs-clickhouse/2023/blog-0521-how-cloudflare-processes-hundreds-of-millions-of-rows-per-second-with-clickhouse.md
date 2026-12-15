# 伦敦 Meetup 纪实：Cloudflare 如何用 ClickHouse 每秒处理数亿行

> 原文标题：London Meetup Report: How Cloudflare Processes Hundreds of Millions of Rows per Second with ClickHouse
> 原文链接：https://clickhouse.com/blog/how-cloudflare-processes-hundreds-of-millions-of-rows-per-second-with-clickhouse
> 发布日期：2023-10-20
> 原文作者：Elissa Weve

---

## 核心要点

- Cloudflare 是 ClickHouse 最早的用户之一：**2016 年 ClickHouse 开源，同年年底 Cloudflare 就已上生产**。
- 2023 年其 ClickHouse 部署**活跃副本数突破 1000 个**，每秒处理**数亿行插入**；因为大量使用采样，对应的真实事件数还远高于这个插入行数。
- 用途覆盖 HTTP/DNS 分析、日志与流量及机器人管理、Workers 运行时分析、内部分析负载、客户仪表盘，以及 Firewall Analytics 与 Cloudflare Radar。
- 字典（Dictionary）已部署 **184 个**；最大单个字典**超过 20 GiB 内存**，所有字典总开销**超过 15 TiB**。
- 把字典布局从 `hashed` 换成 `hashed array`，**内存占用降低 4 倍以上**。
- 自研 **ClickHouse Dictionary Dumper** 把数据生产与消费解耦：用 Cronjob 与 Kubernetes 产出字典包，各副本由定时器从对象存储拉取并解压到本地磁盘，从而摆脱对上游系统的实时依赖。

## 导读

这是 2023 年 9 月 19 日伦敦 ClickHouse 社区 meetup 的纪要，讲者是 Cloudflare 系统工程师 James Morrison。文章回答的问题是：当一个 ClickHouse 部署长到一千多个副本、每秒数亿行插入、还挂着 184 个字典时，真正会把人卡住的瓶颈在哪。答案不在查询本身，而在字典——它既是加速 JOIN 的关键手段，又是内存黑洞和上游依赖来源。读者能从中拿到两组可直接对照的数字（字典布局换一下省 4 倍内存、单个字典 20 GiB 与总量 15 TiB 的量级关系），以及一个把"字典从上游实时拉"改成"从对象存储拉包"的工程解法。

---

（原文此处嵌入了一段视频：[YouTube 视频播放器](https://www.youtube.com/embed/0A8nTASRERo)）

2023 年 9 月 19 日，我们再次有幸由 Cloudflare 在伦敦市中心漂亮的办公室里主办 ClickHouse 社区 meetup。我们听到了 Cloudflare 系统工程师 James Morrison 的分享，他介绍了他们与 ClickHouse 的漫长历史、管理字典的种种细节，以及一路遇到的挑战与解法。

Cloudflare 是 ClickHouse 最早的采用者之一。正如 James 所说："ClickHouse 在 2016 年开源，而我们在当年年底就已经跑在生产上了。"Cloudflare 不仅从早期就信任并采用 ClickHouse，还对其发展做出了贡献。

Cloudflare 将 ClickHouse 用于多个场景，包括：

- **HTTP 与 DNS 分析：** 对于监控和理解 Cloudflare 每天承载的海量 Web 流量至关重要。

- **日志分析、流量与机器人管理：** 在开始机器人分析与分类之前，Cloudflare 就依赖 ClickHouse 做高效的日志收集。借助其实时分析能力，Cloudflare 能有效管理和过滤 Web 流量，区分合法用户与机器人流量。

- **Cloudflare Worker 运行时分析：** Cloudflare Workers 让开发者能把无服务器应用跑在离终端用户更近的地方。ClickHouse 提供关键的运行时分析，保证性能处于最优。

- **内部分析负载：** ClickHouse 是驱动 Cloudflare 内部数据分析的关键组件。

- **客户仪表盘：** ClickHouse 确保 Cloudflare 的客户仪表盘能提供实时、全面的数据视图，这得益于其海量存储与快速取数能力。

- **防火墙分析与 Cloudflare Radar：** Firewall Analytics 与 Cloudflare Radar 这类关键工具依赖 ClickHouse 存储海量数据，并在需要时迅速取回。

## 运营规模

James 分享了 Cloudflare 的 ClickHouse 部署规模："今年我们的活跃副本数实际上超过了一千个。这相当于每秒处理数亿行的插入。"他提到，针对从 HTTP 请求到 DNS 查询的各类数据集，他们充分利用了 ClickHouse 强大的采样功能。

> "ClickHouse 在 2016 年开源，我们在当年年底就上了生产，所以我们是长期用户。自那以后我们的规模是指数级增长的。今年我们的活跃副本数超过了一千个。这相当于每秒处理数亿行插入，而由于我们大量使用采样，对应的真实事件数量还要大得多。"

> 💡 **译注**：为什么"插入行数"和"事件数"要分成两个数字讲？因为采样发生在写入之前——原始事件先按比例抽样，只有被抽中的才落库。这样存储与查询成本按采样率线性下降，而统计类查询仍能靠 `SAMPLE` 子句把结果按权重放大回全量。代价是：采样列的选择必须与查询模式对齐，且 `ORDER BY` 里没覆盖的高基数维度做精确去重时会失真。看到"每秒数亿行"这种数字时，先问一句"这是采样前的还是采样后的"，结论会完全不同。

## 解读 ClickHouse 字典

[ClickHouse 中的字典](https://clickhouse.com/docs/en/sql-reference/dictionaries)支持高效的键值查找，能[加速那些本来需要昂贵 JOIN 的查询](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4#direct-join)。在 Cloudflare 产品所依赖的实时分析场景里，它们是关键。"字典让我们可以在查询里做键值查找，通常把数据存在内存里，从而能更高效地做类似 join 的查询，"James 说。

![Cloudflare1.png](https://clickhouse.com/uploads/Cloudflare1_9575742cf5.png)

这些年来字典的使用量大幅增长，已在各处部署了 184 个字典。

## 内存消耗带来的挑战

James 讨论了他们面对的问题，尤其是内存消耗。他们最大的单个字典超过 20 GiB 内存，而所有字典的总开销超过了 15 TiB。

![Cloudflare2.png](https://clickhouse.com/uploads/Cloudflare2_588746cb5f.png)

随后他重点讲了他们从 ['hashed' 布局切换到 'hashed array' 布局](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse#choosing-a-layout)的过程，这使内存占用显著降低了 4 倍以上。

![Cloudflare3.png](https://clickhouse.com/uploads/Cloudflare3_597bb5f744.png)

另一个重要顾虑是字典对外部系统的依赖种类繁杂。这让字典的维护变得困难——对下游系统的可见性有限；同时这些系统还要承受来自 ClickHouse 的请求，往往给它们带来额外的、并不受欢迎的负载。

Cloudflare 的解法是 "ClickHouse Dictionary Dumper"，它有效缓解了这些问题。它把数据生产与数据消费分离开，使他们能够从容应对上游可能出现的故障。James 解释："我们在 Cronjob 和 Kubernetes 里生产数据……在每一台 ClickHouse 副本上，我们有一个 timer，只负责把字典包从对象存储取出来、解压到磁盘上。"

> 💡 **译注**：这个改动看起来只是"换个数据来源"，实际解决的是两个不同性质的问题。第一是**可用性**：原来上游系统挂了，字典刷新就失败，甚至查询会因为字典加载不到而报错；改成从对象存储拿包之后，对象存储是最终一致但高可用的，上游短时故障只是让字典版本变旧。第二是**负载隔离**：原来 1000 多个副本各自定时向上游系统发起请求，等于把读放大了一千倍；现在生产端只生成一份包，消费端各自从对象存储拉，上游压力从 N 降到 1。这也是"用对象存储当分发总线"的经典手法。

## 持续演进

在讨论潜在改进时，James 暗示可以进一步优化内存使用，可能的方向是内存内压缩。他还谈到了字典的动态性，认为一些静态字典未来可能变成动态的，尤其是随着 'clickhouse-dictionary-dumper' 的引入。

## 更多信息

- 本演讲于 2023 年 9 月 19 日在伦敦的 [ClickHouse 社区 Meetup](https://www.meetup.com/clickhouse-london-user-group/events/295026299/) 上进行
- 演讲材料见 [GitHub](https://github.com/ClickHouse/clickhouse-presentations/tree/master/meetup84)

## 延伸阅读

- [用 ClickHouse 支撑每秒 600 万请求的 HTTP 分析](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/)（Cloudflare 博客）
- [用 ClickHouse 做日志分析](https://blog.cloudflare.com/log-analytics-using-clickhouse/)（Cloudflare 博客）
- [ClickHouse 容量估算框架](https://blog.cloudflare.com/clickhouse-capacity-estimation-framework/)（Cloudflare 博客）

---

## 总结

- **规模的分水岭在副本数而非单机规格**：1000+ 活跃副本意味着任何"每副本各自去访问外部系统"的设计都会被放大一千倍，架构决策必须按这个乘数来算。
- **字典是加速 JOIN 的主要杠杆，也是最容易被低估的内存开销**：单字典 20 GiB、总量 15 TiB 的量级，说明这里的优化收益远超常规调参。
- **先换布局，再谈压缩**：`hashed` → `hashed array` 一步就省 4 倍内存，属于零风险的配置级改动，应当优先于"上内存压缩"这类更复杂的方案。
- **把字典生产与消费解耦**能同时改善可用性与上游压力：对象存储做分发总线，生产端只产一份，消费端各自拉取。
- **采样是规模化的前提，但要留意口径**：采样让成本线性下降，代价是精确去重类查询会失真，报数字时必须讲清是采样前还是采样后。
