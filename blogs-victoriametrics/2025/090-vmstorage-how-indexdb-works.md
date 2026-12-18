# vmstorage 的 IndexDB 是如何工作的

> 原文标题：How vmstorage's IndexDB Works
> 原文链接：https://victoriametrics.com/blog/vmstorage-how-indexdb-works/
> 发布日期：2025-02-02

---


## 核心要点

- 这个缓存有大小上限，默认使用允许内存（-memory.allowed）的大约 37%
- 在默认配置下，有 7 个主要前缀在使用中
- 只有启用 -disablePerDayIndex 时，全局版本才成为主路径，所以上面那 7 个前缀才是你通常需要关心的
- 这种情况下，IndexDB 会为 tag to metric IDs 这一族创建 3 个基础条目
- 例如，如果 vmstorage 能用 4 个 CPU 核，它就会创建 16 个 shard

## 导读

本文是我们持续更新的 VictoriaMetrics 系列的一部分，用来拆解系统不同部分如何运作：（全文分 3 个小节展开。）

---

1. [VictoriaMetrics 的 agent（**vmagent**）如何工作](https://victoriametrics.com/blog/vmagent-how-it-works/)
2. [**vmstorage** 如何处理数据写入](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)
3. [**vmstorage** 如何处理数据：retention、merge、deduplication……](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)
4. [当 metric 遇上 **vminsert**：一段数据投递的故事](https://victoriametrics.com/blog/vminsert-how-it-works/)
5. vmstorage 的 IndexDB 如何工作？（就是本篇）
6. [**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)
7. [深入 **vmselect**：VictoriaMetrics 的查询处理引擎](https://victoriametrics.com/blog/vmselect-how-it-works/)

本篇讨论假定你已经看过前面的文章，那些文章覆盖了 vmstorage 如何处理数据写入，以及它处理数据时发生了什么。

vmstorage 不会把完整的 time series 名称（比如 `node_cpu_seconds_total{mode="idle"}`）直接存进主存储。相反，每个 part 存储的是 time series 标识符（`TSID`），连同 sample 值和 timestamp。下图展示了主存储中单个 part 内部的样子：

下图示意 vmstorage 的主存储：

```
   一个 part（columnar 存放）
   ┌──────────────────────────────────────────────────────────┐
   │  TSID   │ timestamp │ value │  ← 只有数字，没有 metric 名  │
   │  1001   │ 17318928… │ 25.1  │                           │
   │  1001   │ 17318929… │ 24.8  │                           │
   │  1002   │ 17318928… │ 0.31  │                           │
   └──────────────────────────────────────────────────────────┘
        ▲
        └── 想知道 1001 是哪条 metric？去 IndexDB 查
```

> 💡 **译注**：`TSID`（Time Series ID）是 VictoriaMetrics 内部给每条 time series 分配的定长数字标识。之所以不直接存 `node_cpu_seconds_total{mode="idle"}` 这种长字符串，是因为一条 series 每秒可能产生一个 sample，一年下来是几千万个点；每个点都重复存上百字节的 metric 名和 label，存储与读取都会爆炸。改成存 8 字节的 `TSID`，主存储就变成纯数字的列式数据，压缩率极高、扫描极快。代价是必须额外维护一份「名字 ↔ ID」的字典——这就是 IndexDB 存在的意义，它本质上是一份持久化、可搜索、按时间 partition 拆分的倒排索引。

那么 vmstorage 怎么知道哪个 `TSID` 属于哪个 metric？这就是索引数据库（IndexDB）的职责。它维护的映射，让 vmstorage 能从人类可读的 metric name 及其 label 走到对应的 `TSID`。

例如，当你执行 `sum_over_time(node_cpu_seconds_total{mode="idle"}[5m])` 这样的查询时，vmstorage 主要需要找出匹配的 time series，并为请求的时间范围取出 sample。聚合本身（`sum_over_time`）是在 vmstorage 返回匹配的 sample 之后，由 vmselect 计算的。

下图示意 metric 查询流程中 vmselect 与 vmstorage 的交互：

```
   ┌──────────┐                        ┌──────────────────────────┐
   │ vmselect │                        │ vmstorage                │
   └────┬─────┘                        └────────────┬─────────────┘
        │  1. 解析查询 → 得到 label 条件              │
        │──── 2. 查 IndexDB: label ──▶ TSID ────────▶│
        │                                           │
        │◀─── 3. 返回匹配的 samples ─────────────────│ 用 TSID 读主存储
        │                                           │
        │  4. 自己算 sum_over_time(...)               │
        ▼                                           │
   最终结果                                         │
```

那么 IndexDB 的主要工作是什么？

简单说，它把人类可读的 metric 名称（如 `node_cpu_seconds_total{mode="idle"}`）翻译成 vmstorage 用来找数据的内部标识符，也就是 `TSID`。

`TSID`（Timeseries ID）从技术上讲是对 metric ID 的封装，外加几个额外字段。metric ID 本身是一个很大的唯一数字，用来标识每条 time series。从用户视角看，`TSID` 和 metric ID 之间没有太大实际差别。由于它们是一一对应的，为了便于讲解，我们会交替使用这两个术语。

一旦 `TSID` 确定，vmstorage 就用它们深入主存储，取出真正的 metric 数据。从高层看，那块存储就是一堆与各个 `TSID` 关联的 block 的集合。取到这些 block 之后，vmstorage 把它们发给 vmselect 做进一步处理。

下图示意人类可读的 metric 被转换成数字 ID：

```
   node_cpu_seconds_total{mode="idle"}   ──▶  metric ID 49  ──▶  TSID{metricID=49}
              （人类可读）                          （数字标识）
                        ▲
                        └── IndexDB 负责这段翻译
```

现在，有些东西我们还没涉及：当新 metric 被加入 vmstorage 时，IndexDB 到底怎么处理？vmstorage 在服务 vmselect 请求时又如何使用它？这就是本篇要覆盖的内容。

## IndexDB 的结构

在 vmstorage 中，每个 partition 都有自己的 IndexDB。回想一下，一个 partition 覆盖 UTC 下的一个自然月（`YYYY_MM`），所以它的 IndexDB 覆盖的也是同一个月份的时间范围。

在 VictoriaMetrics `v1.133.0` 之前，vmstorage 使用的是以 `previous`、`current`、`next` 三个索引数据库为核心的旧式三阶段 IndexDB 布局。那个模型按 retention 截止点轮转 IndexDB，而不是按时间 partition 各保留一个 IndexDB。本文聚焦于 `v1.133.0` 引入的、更新的、基于 partition 的设计。

下图示意 partition 的 retention 会连同 IndexDB 一起删除：

```
   partition 2026_01                partition 2026_02
   ┌───────────────────────┐        ┌───────────────────────┐
   │  data/  （sample）     │        │  data/                │
   │  indexdb/（索引）      │        │  indexdb/             │
   └───────────┬───────────┘        └───────────────────────┘
               │ 整个 partition 超出 retention
               ▼
        data + indexdb 一并删除
        （不会出现「数据没了索引还在」）
```

由于 IndexDB 归属于 partition，它遵循与该 partition 相同的生命周期：

- **写入**：vmstorage 按时间把每个进来的 sample 映射到某个 partition，并把索引条目写入该 partition 的 IndexDB。
- **查询**：vmstorage 查看查询时间范围，找出所有时间范围与之重叠的 partition，搜索它们的 IndexDB，并在读取数据 block 之前合并匹配到的 `TSID`。
- **Retention** 也遵循 partition 边界：当一个 partition 完全落在 retention 之外，vmstorage 会连同它的 IndexDB 一起丢弃该 partition。

IndexDB 中的每一行都以一个数字前缀开头（例如 `1`、`2`、`3` 等）。这个前缀告诉 vmstorage 它正在看的是哪种行。在默认配置下，有 7 个主要前缀在使用中。

1. **Tag to metric IDs（全局索引）**——把某个 tag 映射到 metric ID。例如 `1 status=200 67,99,100,120,130`（`1` 是前缀，`status=200` 是 tag，`67,99,100,120,130` 是该 tag 出现过的 metric ID）。这是 vmstorage 用来查找匹配 metric ID 的主要映射之一。
2. **Metric ID to TSID（全局索引）**——vmstorage 从第一个映射拿到 metric ID 之后，这个映射把每个 metric ID 关联到它的 `TSID`。例如 `2 49 TSID{metricID=49,...}`（`2` 是前缀，`49` 是 metric ID，`TSID{metricID=49,...}` 是映射到该 metric ID 的 TSID）。
3. **Metric ID to metric name（全局索引）**——把唯一的 metric ID 映射回原始 time series 名称。例如 `3 49 http_request_total{method="GET",status="200"}`（`3` 是前缀，`49` 是 metric ID，`http_request_total{method="GET",status="200"}` 是为该 metric ID 存储的 metric 名称）。
4. **Deleted metric ID**——这其实不是一个映射，而是已删除 metric ID 的标记。例如 `4 152`（`4` 是前缀，`152` 是被删除的 metric ID）。删除 time series 很耗资源，所以最好避免频繁删除。
5. **Date to metric ID（按天索引）**——把某个日期映射到 metric ID，让 vmstorage 能快速检查某个 metric 在该日期是否存在。例如 `5 2024-01-01 152`（`5` 是前缀，`2024-01-01` 是日期，`152` 是该日期存在的 metric ID）。
6. **Date with tag to metric IDs（按天索引）**——与第一个映射类似，但限定在特定日期以获得更快查找。例如 `6 2024-01-01 method=GET 152,156,201`（`6` 是前缀，`2024-01-01` 是日期，`method=GET` 是 tag，`152,156,201` 是该日期上出现该 tag 的 metric ID）。
7. **Date with metric name to TSID（按天索引）**——在特定日期上查找特定 metric 的 `TSID`。例如 `7 2024-01-01 http_request_total{method="GET",status="200"} TSID{metricID=49,...}`（`7` 是前缀，`2024-01-01` 是日期，`http_request_total{method="GET",status="200"}` 是 metric 名称，`TSID{metricID=49,...}` 是映射到的 TSID）。

你不需要记住所有这些前缀。只要记住它们分为两组：**全局（global）**与**按天（per-day）**。

- **全局索引**存储不绑定具体日期的映射，这样 vmstorage 可以解析在更大时间范围内都有效的关系。
- **按天索引**存储按日期限定的映射，这样 vmstorage 可以把搜索收窄到查询涉及的确切日期，避免扫描不必要的索引条目。

实践中，vmstorage 会同时使用两者：全局索引提供广泛覆盖，按天索引为有时间边界的查询提供更快、更有针对性的查找。

继续往下，这些索引会在写入与查询流程中自然出现，它们的角色会变得清晰得多。

还有一个前缀 `0`，用于全局的 `metric name -> TSID` 映射。但在默认配置下，vmstorage 通常改用按天的 `date + metric name -> TSID` 映射。只有启用 `-disablePerDayIndex` 时，全局版本才成为主路径，所以上面那 7 个前缀才是你通常需要关心的。

### IndexDB 在磁盘上的 part 数据

IndexDB 的组织方式与主存储类似，但存储的数据种类不同。主存储保存 sample 值与 timestamp，而 IndexDB 保存索引条目（`items`），并在 `lens` 中保存辅助数据，以便快速找到这些条目。

下面快速看一下它在磁盘上的组织：

```
/path/to/vmstorage-data/data/indexdb/
├── 2026_01/                          # Partition IndexDB (YYYY_MM)
│   ├── parts.json                    # List of IndexDB parts for this partition
│   ├── 183A9F12C4D8E001/             # IndexDB part directory
│   │   ├── metadata.json             # Part metadata
│   │   ├── items.bin                 # Index rows payload
│   │   ├── lens.bin                  # Item lengths/offset helpers
│   │   ├── index.bin                 # Block headers
│   │   └── metaindex.bin             # Top-level lookup index
│   └── ...
├── 2026_02/
│   ├── parts.json
│   ├── 183B11AA09F7007C/
│   │   ├── metadata.json
│   │   ├── items.bin
│   │   ├── lens.bin
│   │   ├── index.bin
│   │   └── metaindex.bin
│   └── ...
└── 2026_03/
    └── ...
```

`items.bin` 文件存储我们讨论过的实际索引记录，比如从 tag 到 metric ID 的映射（例如 `1 status=200 67,99,100,120,130`）。而 `lens.bin` 存储这些记录的紧凑长度数据，让 vmstorage 可以直接跳到 `items.bin` 中正确的字节范围，而不必从头扫描。

简单说，`items.bin` 存内容，`lens.bin` 帮 vmstorage 快速定位内容。

下图示意 items.bin 存行、lens.bin 存它们的长度：

```
   items.bin
   ┌────────────────────────────────────────────────────────┐
   │ row0 │ row1 │ row2 │ row3 │ row4 │ …                  │
   └────────────────────────────────────────────────────────┘
     ▲      ▲      ▲
     │      │      └── 由 lens.bin 的偏移/长度直接跳转
   lens.bin
   ┌────────────────────────────────────────────────────────┐
   │ len0 │ len1 │ len2 │ len3 │ …  → 可推导 offset        │
   └────────────────────────────────────────────────────────┘
```

不过，上面的例子只是一个帮助解释概念的概念模型。在实践中，`items.bin` 与 `lens.bin` 是逐块（block）写入的，多个连续的逻辑 item 可能落在同一个 block 里：

下图示意单个 block 可以在 items.bin 和 lens.bin 中包含多行：

```
   block（一个物理块）
   ┌──────────────────────────────────────────────┐
   │  item0  │  item1  │  item2  │  item3        │  ← items.bin 中
   └──────────────────────────────────────────────┘
   ┌──────────────────────────────────────────────┐
   │  len0   │  len1   │  len2   │  len3         │  ← lens.bin 中
   └──────────────────────────────────────────────┘
        一个 block 装多条逻辑 item，减少寻址开销
```

block 边界记录在 `index.bin` 中。VictoriaMetrics 通过另一种叫 block header 的数据结构来定位 block。实践中，`index.bin` 的一个 section 可以一次性存储多个 block header：

下图示意 IndexDB 结构：metaindex、index、items、lens：

```
   metaindex.bin ──▶ 定位 index.bin 的某个 section
                          │
                          ▼
                     index.bin（多个 block header）
                     ┌───────────────────────────────┐
                     │ header: 起始位置/大小/共享前缀   │
                     │ header: …                      │
                     └──────────┬────────────────────┘
                                │ 指向
                                ▼
                     items.bin（block 载荷） + lens.bin（长度）
```

这些 block header 存储每个 block 的元数据，比如 block 在 `items.bin` 和 `lens.bin` 中的起始位置与大小。它们还存储该 block 的共享前缀，也就是该 block 中所有 item 的公共前缀：

下图示意 index.bin 存储 block 前缀元数据：

```
   block 内排序后的 key（共享前缀 "http_"）
   ┌────────────────────────────────────────────────┐
   │ http_active_requests                           │
   │ http_connections_active                        │
   │ http_requests_total                            │
   └────────────────────────────────────────────────┘
                    │ 只存储后缀 + 值
                    ▼
   index.bin header:  prefix = "http_"
   items.bin:         "active_requests 199,301"
                      "connections_active 720,930,931,932"
                      "requests_total 88"
     读时拼回 "http_" + suffix 即为完整 key，省掉重复字节
```

在这个例子里，`http_` 是附近已排序 key 共享的文本前缀。像 `active_requests 199,301` 或 `connections_active 720,930,931,932` 这样的条目，只存储剩下的后缀与值部分。一旦读取方把它们与 header 上下文以及来自 `lens.bin` 的长度元数据组合起来，它们又变回完整的 key（`http_` + `active_requests`）。这让 vmstorage 不必在每一行重复相同的共享字节，从而节省空间；同时仍能快速寻址，因为 `index.bin` 明确告诉它该读哪个 block。

第一个 item（`firstItem`）存在 block header 本身里。原因很简单：vmstorage 可以先看 header 来比较 block 范围，从而跳过许多 block，完全不必触碰完整载荷字节。

另一方面，`metaindex.bin` 是该 part 的顶层目录。它存储轻量条目，指向 `index.bin` 内部的 section。

下图示意 metaindex.bin 指向 index.bin 中的一组 header：

```
   metaindex.bin
   ┌────────────────────────────────────┐
   │ entry: offset/size → index.bin §7  │
   │ entry: offset/size → index.bin §8  │
   └───────────────┬────────────────────┘
                   ▼
   index.bin  §7 ┌──────────────────────────┐
                │ header │ header │ header  │
                └──────────────────────────┘
```

所以，当 vmstorage 搜索 `1 status=200` 这类东西时，它先用 `metaindex.bin` 跳到 `index.bin` 的相关 section，然后在其中读取匹配的 block header，最后才从 `items.bin` 和 `lens.bin` 加载所需的 block 载荷。这让搜索保持快速，因为大多数 block 在触碰更重的数据文件之前就被跳过了。

启动时，vmstorage 要经过几个步骤把一切准备好：

- `vmstorage` 先把 `parts.json` 读进内存。这告诉它某个 IndexDB 包含哪些 part。
- 然后它打开每个 part。在这一步中，它读取 `metadata.json`，其中包含 item 与 block 数量、以及该 part 的首尾 item 等细节。这些信息让后续的快速比较成为可能。
- 在同一次启动过程中，它打开更重的文件（`index.bin`、`items.bin`、`lens.bin`），但不把它们的载荷全部预先加载进内存。
- 最后，它把每个 `metaindex.bin` 文件加载进内存。这些文件相对较小但非常重要：它们帮 `vmstorage` 在更大的 `index.bin` 文件中快速找到正确区域。

## IndexDB 如何处理数据写入

数据到达 vmstorage 时，它做的第一件事是检查该 metric 是否已经拥有唯一 ID（`TSID`）。它通过查询 **`TSID` 缓存**来做这件事。这个缓存有大小上限，默认使用允许内存（`-memory.allowed*`）的大约 37%。

下图示意 TSID 缓存命中时立即返回已有的 TSID：

```
   incoming series
        │
        ▼
   ┌───────────────┐   命中   ┌─────────────────┐
   │  TSID cache   │─────────▶│ 快路径：直接用    │
   │ （约占内存 37%）│          │ 已有 TSID 写入    │
   └───────────────┘          └─────────────────┘
```

如果 vmstorage 在 `TSID` 缓存里找到了 metric 名称，写入就走快路径。缓存未命中时，写入走较慢的路径，在匹配 sample 时间戳的那个 partition 的 IndexDB 中查找 `TSID`：

下图示意缓存未命中触发 IndexDB 查找：

```
   incoming series
        │
        ▼
   ┌───────────────┐   miss   ┌──────────────────────────────┐
   │  TSID cache   │─────────▶│ 目标 partition 的 IndexDB     │
   └───────────────┘          │ 查 date + metric name →TSID   │
                              └──────────────┬───────────────┘
                                   命中      │      未命中
                                  ┌──────────┘           │
                                  ▼                      ▼
                            回填缓存            生成新 TSID
                                               写全局 + 按天索引
```

在默认配置下，vmstorage 使用该日期的 `date + metric name -> TSID` 映射，也就是第七个映射。如果没有找到 `TSID`，vmstorage 会生成一个新的 `TSID`，并在 IndexDB 中为该 series 创建所需的全局与按天索引条目。

提示：有用的 metric

- **慢插入**（走慢速写入路径的行）：`vm_slow_row_inserts_total`
- **新 time series**（在 TSID 缓存和 IndexDB 里都没找到、因而创建了新 TSID 的行）：`vm_new_timeseries_created_total`

大多数映射为每条新 time series 增加一个条目。主要例外是 `tag to metric ID` 索引（第一个映射），因为一条 time series 可能产生多个基于 tag 的条目。

为了解释得更清楚，假设我们在 2024 年 1 月 1 日收到一条像 `http_request_total{method="GET",status="200"}` 的 time series。这种情况下，IndexDB 会为 `tag to metric IDs` 这一族创建 3 个基础条目：

- 一个给 metric 名称 `http_request_total`
- 一个给 `method`
- 一个给 `status`

然而，其中每一个都必须同时出现在全局 `tag to metric IDs` 索引（第一个映射）和按天 `tag to metric IDs` 索引（第六个映射）中。所以总共是 6 个条目。

我们看看这个假设对不对：

下图示意 metric 的全局索引与按天索引：

```
   series: http_request_total{method="GET",status="200"}   2024-01-01
        │
        ├──▶ 全局索引 (prefix 1)
        │      ├─ http_request_total → 49
        │      ├─ method=GET         → 49
        │      └─ status=200         → 49
        │
        └──▶ 按天索引 (prefix 6)  2024-01-01
               ├─ http_request_total → 49
               ├─ method=GET         → 49
               └─ status=200         → 49
                                3 + 3 = 6 条（还漏了复合索引）
```

我们刚才的讨论是对的，但仍然漏了一个重要细节。为 `tag to metric ID` 索引实际新增的行数不是 6，而是 10。为什么？因为有个东西叫**复合索引**（composite index）。

复合索引把 metric 名称与某个 tag key 组合起来。在这个例子里，这会增加两个条目：一个给 `http_request_total + method`，一个给 `http_request_total + status`。而由于它们都会被写入全局索引与按天索引，这又在原来的 6 条之上增加了 4 行，总共得到 10 条。

这进一步缩小了搜索空间。vmstorage 仍然可以只用 tag 搜索（例如 `{method="GET"}`），但当 metric 名称也属于查询的一部分时（例如 `http_request_total{method="GET",status="200"}`），复合索引给了它一条选择性高得多的路径。它就是为了加速常见查询模式而设计的。

写入期间，vmstorage 还运行两个预热机制来削峰：

- 在下一个月份边界之前（由 `-storage.idbPrefillStart` 控制，默认 1 小时），vmstorage 会为活跃 series 逐步预填下一个 partition 的 IndexDB。
- 在新一天到来前的最后一个小时，vmstorage 也会逐步创建次日的按天索引条目，以平滑午夜前后的负载尖峰。

提示：有用的 metric

- 有多少行被加入 IndexDB：`vm_indexdb_items_added_total`
- 这些行占用了多少字节：`vm_indexdb_items_added_size_bytes_total`
- 为即将到来的索引用途预创建了多少 series：`vm_timeseries_precreated_total`

### Merge 过程

从流程上看，IndexDB 的结构与主存储有很多共通之处：数据先缓存在内存中，然后被压实成磁盘上可搜索的 part。

我们刚才讨论的那些条目并不会立刻直接落盘。就像主存储在 flush 前有一个分片的 in-memory buffer 一样，IndexDB 也有自己的分片 in-memory buffer。

在当前实现中，这个 buffer 被拆成多个 shard。其中的每个 item 都是一条编码后的索引条目，后续会被归组进 in-memory block，并 flush 进 part。

那么有多少个 shard 呢？数量取决于 CPU 核数，按这个公式：

```
shard_count = cpu_cores * min(16, cpu_cores)
```

换句话说，CPU 核越多，shard 越多。例如，如果 vmstorage 能用 4 个 CPU 核，它就会创建 16 个 shard。每个 shard 最多容纳 256 个 in-memory block。一个 block 是一小批索引条目，最多可容纳 64 KB 数据。

当一个 shard 写满时，它的 block 会被移到称为「pending blocks」的中间阶段：

下图示意 shard 在 flush 前持有一批 in-memory block：

```
   ┌─────────────── IndexDB in-memory buffer ──────────────────┐
   │  shard0    shard1    shard2    shard3   … (cpu*min(16,cpu))│
   │  ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐                   │
   │  │blk… │   │blk… │   │blk… │   │blk… │  每 shard ≤256 blk │
   │  │≤64KB│   │     │   │     │   │     │                   │
   │  └──┬──┘   └─────┘   └─────┘   └─────┘                   │
   └─────┼─────────────────────────────────────────────────────┘
         │ 满了
         ▼
   ┌──────────────┐
   │pending blocks│
   └──────┬───────┘
          │ flush（每 1s 或积压过多）
          ▼
   ┌──────────────┐
   │ in-memory part│
   └──────────────┘
```

从那里，pending block 在两种情况下会被 flush 进 in-memory part：要么周期性（每 1 秒），要么内存里积压的 block 太多时。

flush 这一步并不会把那些 block 原样写入：

- 它取出被选中 flush 的 in-memory block
- 从中读取每一个 item
- 按 key 合并并排序这些 item
- 把合并排序后的结果写入一个新的 in-memory part

下图示意 IndexDB 在写新 block 之前先合并并排序行：

```
   pending blocks                 merge & sort              新 in-memory part
   ┌──────────────┐              ┌────────────┐            ┌──────────────┐
   │ status=200   │              │ status=200 │            │ status=200   │
   │ method=GET   │   ──────▶    │ method=GET │   ──────▶  │ method=GET   │
   │ status=200   │  （去重合并）  │ …          │            │ …            │
   └──────────────┘              └────────────┘            └──────────────┘
      同一 key 的多行 metric ID 列表被合并、排序、去重
```

如果有多行拥有相同的 `tag -> metric IDs` 前缀（第 1 和第 6 个映射），vmstorage 也会在这个阶段合并它们。它把这些行的 metric ID 列表合并、排序、去重，然后写入最终的行。

现在，关键问题来了：

问题！

*「为什么按天索引可以比全局索引更快？」*

有了按天索引，搜索天然按日期切分。在特定时间范围内查找 metric 时，vmstorage 只需要搜索匹配相关日期的那些条目。这大幅缩小了搜索空间，因为它只关注那些日期上活跃的 metric。

例如，如果你在 2024-01-01 的 13:00 到 14:00 之间搜索 `http_request_total{status="200"}`：

- 全局索引需要扫描相关 IndexDB partition 中每一条 `1 status=200` 条目。其中许多条目可能属于该 partition 中的其他日期，因而仍然不适用于你正在看的这一小时窗口。
- 用按天索引，IndexDB 从按日期限定的前缀 `6 2024-01-01 status=200` 开始，快速把搜索收窄到 2024 年 1 月 1 日的条目。它不会把时间浪费在同一个 partition 中其他日期的行上。

这就是按天索引在短时间、有时间边界的搜索中往往更快的原因。但它并不总是更快。在当前 vmstorage 中，如果搜索范围太宽，或者已经覆盖了整个 IndexDB 范围，vmstorage 会切回全局索引。

代价是，按天索引占用的磁盘空间明显多于全局索引，它们也可能增加内存占用，因为 vmstorage 必须让更多索引行保持可搜索状态。

举例来说，如果 time series `http_request_total{status="200"}` 每天都出现，按天的 `tag to metric IDs` 索引每天都会为它增加 3 行：

- 一行给 metric 名称 `http_request_total`
- 一行给 tag `status="200"`
- 一行复合行，把 metric 名称与 tag key 组合起来

7 天下来就是 21 行。而全局索引只需要那同样的 3 行一次，不管该 time series 出现了多少天。

下图对比两种索引的空间开销：

```
   同一 series 每天出现
   ────────────────────────────────────────────────────
   全局索引：        3 行（永久，不随天数增长）
   按天索引：        3 行 × 天数
                     1 天 →  3 行
                     7 天 → 21 行
                    30 天 → 90 行
   ────────────────────────────────────────────────────
   权衡：按天索引查得快，占空间多；范围宽时切回全局索引
```

*最后，在合并 small part、合并 big part 以及把数据 flush 到磁盘方面，IndexDB 遵循的流程几乎与[主存储](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)相同。所以这里跳过，避免重复。*

下一篇：[**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)

## 我们是谁

我们是 VictoriaMetrics，一支提供开源、高可扩展、高性价比的监控、日志与追踪方案的团队，被全球用户信赖以降低他们的可观测性成本。更多细节请查看 [VictoriaMetrics](https://docs.victoriametrics.com/)、[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 和 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/)。

- [vmstorage](https://victoriametrics.com/blog/tags/vmstorage/)
- [indexdb](https://victoriametrics.com/blog/tags/indexdb/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)

---

## 总结

**关键结论**

- 这个缓存有大小上限，默认使用允许内存（-memory.allowed）的大约 37%
- 在默认配置下，有 7 个主要前缀在使用中
- 只有启用 -disablePerDayIndex 时，全局版本才成为主路径，所以上面那 7 个前缀才是你通常需要关心的

**行文脉络**

- IndexDB 的结构
- IndexDB 如何处理数据写入
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
