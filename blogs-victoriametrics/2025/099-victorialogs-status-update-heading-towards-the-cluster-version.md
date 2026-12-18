# VictoriaLogs 状态更新：走向集群版

> 原文标题：VictoriaLogs Status Update: Heading Towards the Cluster Version
> 原文链接：https://victoriametrics.com/blog/victorialogs-status-update-heading-towards-the-cluster-version/
> 发布日期：2025-02-26

---


## 核心要点

- 相比 Elasticsearch 和 Grafana Loki 这类替代方案，它最多少用 30 倍内存、最多少用 15 倍磁盘空间
- 自首次发布以来，VictoriaLogs 一直走在 VictoriaMetrics 的脚印上，致力于在不提出苛刻资源需求的前提下提供顶尖性能
- 它还支持 wide events——即拥有数百个字段的日志——并提供多租户支持，可在单个实例中管理多个用户或项目
- 借助 bloom filter，VictoriaLogs 大幅减少磁盘 I/O 与 CPU 使用，避免不必要的数据处理
- 对于需要强大查询能力的人，VictoriaLogs 提供 LogsQL——一门既用户友好又强大的查询语言

## 导读

今天，我们很激动地分享 VictoriaLogs 的最新进展——这是你信赖的开源方案，用于高效且用户友好的日志管理。无论你刚刚发现 VictoriaLogs，还是已经用了一段时间，本文都会带你了解近期的增强，并让你先窥一眼正在地平线上、备受期待的集群版。（全文分 9 个小节展开。）

---

自首次发布以来，VictoriaLogs 一直走在 VictoriaMetrics 的脚印上，致力于在不提出苛刻资源需求的前提下提供顶尖性能。相比 Elasticsearch 和 Grafana Loki 这类替代方案，它最多少用 30 倍内存、最多少用 15 倍磁盘空间。这种效率意味着 VictoriaLogs 可以顺畅运行在从树莓派到拥有数百 CPU 核与数 TB 内存的高端服务器的各种环境上。

## 为什么选择 VictoriaLogs？

VictoriaLogs 最突出的特性之一是它的简洁。搭建轻而易举，所需配置极少。这意味着你可以直接投入日志管理，而不被复杂的调参过程拖住。此外，VictoriaLogs 与[主流日志采集器](https://docs.victoriametrics.com/victorialogs/data-ingestion/)无缝集成，非常适合你现有的部署。

对于需要强大查询能力的人，VictoriaLogs 提供 LogsQL——一门既用户友好又强大的查询语言。借助覆盖所有日志字段的全文搜索能力，LogsQL 让从日志中提取有意义的洞见变得容易。内置 Web UI 与 Grafana 插件进一步增强了你探索与可视化日志的能力，而交互式命令行工具则带来额外的灵活性。

VictoriaLogs 天生就能处理含高基数字段的日志，例如 trace ID、user ID 和 IP 地址，这使它成为复杂日志分析的理想选择。它还支持 wide events——即拥有数百个字段的日志——并提供多租户支持，可在单个实例中管理多个用户或项目。

> 💡 **译注**：这里提到的 bloom filter（布隆过滤器）是 VictoriaLogs 区别于 Loki/Elasticsearch 的技术核心。传统倒排索引要记录「词 → 文档列表」的完整映射，写入成本高、索引体积大；bloom filter 则只回答一个概率问题：「这个词**可能**在这个 block 里吗？」答「否」时一定正确，答「是」时可能误判。对日志这种「绝大多数 block 都不含关键词」的场景，这一句「否」就能跳过整个 block，省掉读取和解压——这就是它能在高基数下依然便宜的原因。代价是不能做精确的 term 频率统计和排序。

下图示意 bloom filter 如何跳过无关 block：

```
   查询：error AND "timeout"
   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
   │ block 1  │  │ block 2  │  │ block 3  │  │ block 4  │
   │ bloom:   │  │ bloom:   │  │ bloom:   │  │ bloom:   │
   │ error? 否│  │ error? 是│  │ error? 否│  │ error? 是│
   └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘
        │             │             │             │
        ▼             ▼             ▼             ▼
      跳过          读+解压        跳过          读+解压
   （不碰磁盘）    （进一步匹配） （不碰磁盘）  （进一步匹配）
                    ▲                           ▲
                    └── 只有「可能命中」的 block 才付出 I/O 代价
```

## 技术洞见

VictoriaLogs 与 Elasticsearch、Grafana Loki 等竞争者不同——它默认使用 bloom filter 而非倒排索引。bloom filter 是一种高效的数据结构，可快速判断某个特定词（例如「error」）是否存在于一块日志中。这让 VictoriaLogs 能跳过无关的 block，节省时间与资源，尤其是在日志中搜索罕见词时。

## 效率与成本节省

借助 bloom filter，VictoriaLogs 大幅减少磁盘 I/O 与 CPU 使用，避免不必要的数据处理。这带来可观的成本节省，尤其是在处理海量日志时。与其他可能在高基数字段（如 IP 地址或 trace ID）上挣扎的方案不同，VictoriaLogs 能高效处理它们，确保最优性能。

## Log Stream 与索引

VictoriaLogs 采用由 Grafana Loki 推广开来的 log stream 概念。log stream 把来自单一来源的日志分组，让探索特定应用的日志更容易。VictoriaLogs 在此之上做了改进——它不要求用户配置索引，而在 Elasticsearch 这类系统中配置索引可能既复杂又耗时。这种简洁性让 VictoriaLogs 开箱即高效，自动为收到的所有日志字段建立索引。

下图对比两者的索引策略：

```
   Elasticsearch / Loki（倒排索引 + 显式配置）
   ┌─────────┐   写索引    ┌──────────────────────┐
   │ 日志    │───────────▶│ 倒排索引              │
   └─────────┘            │ 词 → [doc1, doc2,…]  │
                          │ 体积大、写入贵        │
                          └──────────────────────┘
                            ▲ 需要预先定义 mapping / label

   VictoriaLogs（bloom filter + 全字段自动索引）
   ┌─────────┐  分块+布隆   ┌──────────────────────┐
   │ 日志    │───────────▶│ 每个 block 的 bloom    │
   └─────────┘            │ 「可能在吗？」         │
                          │ 体积小、写入快        │
                          └──────────────────────┘
                            ▲ 零配置，所有字段自动覆盖
```

## 查询语言与性能

VictoriaLogs 中的查询语言 LogsQL 专为简洁与强大而设计。用户可以轻松执行简单搜索或复杂查询。系统支持数据提取函数与分析计算，并针对速度与性能做了优化。受 ClickHouse 启发，VictoriaLogs 使用能确保快速查询处理的技术，即便面对大数据集。我们甚至可以说，LogsQL 在几乎所有方面都优于 SQL：它更易写、更易读易跟随，而且更强大：[详见我们的文档](https://docs.victoriametrics.com/victorialogs/sql-to-logsql/)。

## 并行处理

VictoriaLogs 会在所有可用 CPU 核上并行执行重查询。这意味着当查询在大批量日志上执行时，系统会并行读取与处理这些日志，显著缩短查询时间。这一能力让 VictoriaLogs 能在单节点上纵向扩展，对大规模日志分析非常高效。

## 进阶功能与使用场景

VictoriaLogs 提供了一个用于追踪与分析日志的强大平台，其功能覆盖广泛的使用场景。例如，如果你想追踪提到某个特定词（比如「DeepSeek」）的新 GitHub issue，[VictoriaLogs playground](https://play-vmlogs.victoriametrics.com/select/vmui/?#/?query=%7Btype%3DIssuesEvent%7D+payload.issue.body%3ADeepSeek+-repo.name%3ADeepSeek+payload.action%3A%3Dopened+%7C+sort+%28_time%29+%7C+keep+_time%2C+payload.issue.html_url&g0.range_input=1d&g0.end_input=2025-02-10T23%3A00%3A00&g0.relative_time=none&view=table&limit=100) 就能满足你。你可以用简单的查询界面探索某个特定日期开启的 issue。

[](https://victoriametrics.com/blog/victorialogs-status-update-heading-towards-the-cluster-version/victorialogs-playground.webp)

此外，如果你好奇哪些 GitHub issue 获得的评论最多，VictoriaLogs 让你[毫不费力地深入这批数据](https://play-vmlogs.victoriametrics.com/select/vmui/?#/?query=%7Btype%3DIssueCommentEvent%7D+payload.issue.html_url%3A%22%2Fissues%2F%22%7C+by+%28payload.issue.html_url%29+max%28payload.issue.comments%29+comments+%7C+comments%3A%3E100+%7C+first+50+%28comments+desc%29&g0.range_input=1d&g0.end_input=2025-01-29T23%3A00%3A00&g0.relative_time=none&view=json)。该平台直观的查询能力让识别大数据集中的趋势与洞见变得容易。

最近，VictoriaLogs 引入了诸如 `histogram` stats 函数（用于 Grafana 中的热力图可视化）和 `union` pipe（用于合并多个查询的结果）这类实用功能。这些增强进一步巩固了 VictoriaLogs 作为通用日志分析工具的地位。

对于处理大规模日志数据的人，VictoriaLogs 提供 `collapse_nums` pipe 这类工具来分析与识别模式，例如判断哪些来源对你的日志量贡献最大。这在管理与理解「大数据」环境时特别有用——单个节点就能高效处理海量数据。

VictoriaLogs 还支持[告警功能](https://docs.victoriametrics.com/victorialogs/vmalert/)，让用户基于日志数据设置通知，确保关键问题被及时处理。此外，借助[对 join 的支持](https://docs.victoriametrics.com/victorialogs/logsql/#join-pipe)，用户可以执行组合多个来源数据的复杂查询，增强平台的分析能力。

最近，VictoriaLogs 展示了它[高效写入与查询 wide events](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/7006#issuecomment-2448533960) 的能力——即拥有数百个高基数字段的日志。通过成功处理来自 GitHub Archive 的事件，VictoriaLogs 展示了它高速管理与分析复杂数据集的能力。

## VictoriaLogs 即将到来的集群版

我们很高兴地宣布关于即将到来的 VictoriaLogs 集群版的更新：

- **无缝迁移**：从单节点 VictoriaLogs 迁移到集群版将是无缝的。用户可以把单节点可执行文件替换为存储节点可执行文件，因为两个版本共享完全相同的数据存储格式。这允许用户从单节点版本起步，并在 VictoriaLogs 集群可用时立即切换过去。
- **全局查询**：VictoriaLogs 集群的「select」组件将提供跨多个单节点实例的全局查询视图。用户可以先把不同日志采集到多个单节点实例中，等 VictoriaLogs 集群版发布后，再通过单次查询探索所有这些日志。

下图示意单节点到集群版的平滑演进：

```
   现在：多个单节点实例，各自独立查询
   ┌──────────┐   ┌──────────┐   ┌──────────┐
   │ 单节点 1 │   │ 单节点 2 │   │ 单节点 3 │
   │ 日志 A   │   │ 日志 B   │   │ 日志 C   │
   └────┬─────┘   └────┬─────┘   └────┬─────┘
        │ 查询 A       │ 查询 B       │ 查询 C
        ▼              ▼              ▼
      三个视图，需要分别查

   集群版发布后：同一份数据格式，加一层全局 select
   ┌──────────┐   ┌──────────┐   ┌──────────┐
   │vlstorage1│   │vlstorage2│   │vlstorage3│   ← 用存储节点替换单节点
   └────┬─────┘   └────┬─────┘   └────┬─────┘
        └──────────────┼──────────────┘
                       ▼
                 ┌───────────┐
                 │vlselect   │  全局查询视图
                 └───────────┘
                       │
                       ▼
              一条 LogsQL 查全部日志
```

## VictoriaLogs 状态更新：我们才刚刚开始！

VictoriaLogs 代表着可观测性上的一次重大进步，把效率、简洁与性能结合在一起。随着我们持续创新，我们的焦点始终是为用户提供有效管理与分析数据所需的工具。凭借处理高基数字段的能力、高效的查询处理，以及对 wide events 和 trace 的支持，VictoriaLogs 必将成为工程师、开发者和企业不可或缺的工具。

敬请期待更多更新，并[从这里开始使用 VictoriaLogs](https://docs.victoriametrics.com/victorialogs/quickstart/)！

- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [cluster](https://victoriametrics.com/blog/tags/cluster/)
- [logs query language](https://victoriametrics.com/blog/tags/logs-query-language/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [elasticsearch](https://victoriametrics.com/blog/tags/elasticsearch/)
- [grafana loki](https://victoriametrics.com/blog/tags/grafana-loki/)

---

## 总结

**关键结论**

- 相比 Elasticsearch 和 Grafana Loki 这类替代方案，它最多少用 30 倍内存、最多少用 15 倍磁盘空间
- 自首次发布以来，VictoriaLogs 一直走在 VictoriaMetrics 的脚印上，致力于在不提出苛刻资源需求的前提下提供顶尖性能
- 它还支持 wide events——即拥有数百个字段的日志——并提供多租户支持，可在单个实例中管理多个用户或项目

**行文脉络**

- 为什么选择 VictoriaLogs？
- 技术洞见
- 效率与成本节省
- Log Stream 与索引
- 查询语言与性能
- 并行处理
- 进阶功能与使用场景
- VictoriaLogs 即将到来的集群版

*（本段由正文结构与核心要点自动整理。）*
