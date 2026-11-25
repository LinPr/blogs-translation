# VictoriaLogs 如何以列式布局存储你的日志

> 原文标题：How VictoriaLogs Stores Your Logs in a Columnar Layout
> 原文链接：https://victoriametrics.com/blog/victorialogs-internals-columnar-storage-on-disk/
> 发布日期：2026-06-26

---


## 核心要点

- 因此，在 3 核机器上有 3 个 buffer shard 并行填充，每个 shard 各自独立 flush，大约每秒把自己的批次写成一个新的 in-memory part
- 在磁盘上，每个 part 都是一个目录，名字为 16 个字符的十六进制（只是一个 id），位于该 partition 的 datadb 文件夹内
- 它们的大小随 VictoriaLogs 留给 OS 做缓存的内存（至少 10 MB）而缩放；更大的数据会改写成 big part
- 一个 part 最多可有 128 个 shard（values.bin0 到 values.bin127，以及对应的 bloom.bin0 到 bloom.bin127）
- 查询几乎总是有时间范围（_time:1h、_time:5m），所以 VictoriaLogs 只需打开与你的时间范围重叠的日期 partition，其余全部忽略

## 导读

如果你在运行 VictoriaLogs，日常无非三件事：发送日志、查询日志、设置 retention 以免磁盘写满。其余的一切都在磁盘上悄然发生。（全文分 6 个小节展开。）

---

本文追随一行日志从抵达的那一刻起，直到它最终落盘的过程，帮助你想象 VictoriaLogs 在底层做了什么，并解释你观察到的现象：为什么查询很快、为什么磁盘上有时会有很多文件、以及当情况看起来不对劲时该看哪些 flag 与 metric。本文面向所有人，不需要编程背景，也不需要读 Go 代码。如果你确实想深入，[VictoriaLogs 源码](https://github.com/VictoriaMetrics/VictoriaLogs/)始终是权威参考。

## 1. 一行日志抵达

VictoriaLogs 支持通过多种协议接收日志：JSON Lines、Elasticsearch bulk、Loki push、OpenTelemetry、syslog 等（完整列表见[数据写入文档](https://docs.victoriametrics.com/victorialogs/data-ingestion/)）。

无论你用哪种，VictoriaLogs 做的第一件事都是把那条记录翻译成系统其余部分都理解的单一内部形态：一个 timestamp、一组具名字段，以及一个「stream 身份」。

下图示意多种协议都归一到同一个内部形态：

```
  JSON Lines   ─┐
  Elasticsearch│
  Loki push    │      ┌────────────────────────────────┐
  OpenTelemetry├─────▶│  统一内部形态                  │
  syslog       │      │  ┌──────────────────────────┐  │
  Splunk HEC   │      │  │ timestamp                │  │
  Datadog      │      │  │ fields: name → value ... │  │
  ...          ─┘      │  │ stream identity          │  │
                       │  └──────────────────────────┘  │
                       └───────────────┬────────────────┘
                                       ▼
                              后续统一处理（buffer → part）
```

每种协议都有自己的小处理器负责这次翻译，你可以通过查询参数或请求头来影响它：

- 用 `ignore_fields` 查询参数或 `VL-Ignore-Fields` header 丢弃不想存储的字段。
- 用 `decolorize_fields` 查询参数或 `VL-Decolorize-Fields` header 去掉值里的终端颜色码。
- 用 `extra_fields` 查询参数或 `VL-Extra-Fields` header 为每条记录附加额外字段。
- 用 `_msg_field` 查询参数或 `VL-Msg-Field` header 告诉 VictoriaLogs 哪个字段是主 message 字段（`_msg`）。
- 用 `_time_field` 查询参数或 `VL-Time-Field` header 告诉它哪个字段存放 timestamp。
- 用 `_stream_fields` 查询参数或 `VL-Stream-Fields` header 选择哪些字段定义 stream 身份。

stream 身份是本文最重要的概念。共享相同 stream 字段的日志被视为同一个 **stream**，而由你决定这个 stream 长什么样。例如设置 `_stream_fields=pod,container`，所有具有相同 pod 与 container 的日志就构成一个 stream。

VictoriaLogs 把每个 stream 的日志在磁盘上聚在一起，正是这种分组让它们压缩得极好，也让查询只需触碰它需要的 stream，而不必扫描全部数据。

下图示意 stream 字段如何决定分组（同一 pod + container 的日志归入同一 stream）：

```
   原始日志（逐条抵达）
   ┌──────────────────────────────────────────────────────┐
   │ ts  pod      container   level  msg                  │
   │ ────────────────────────────────────────────────────  │
   │ t1  api-7b9  nginx       info   GET /cart 200        │
   │ t2  api-7b9  nginx       error  upstream timeout     │
   │ t3  web-3f1  sidecar     info   probe ok             │
   │ t4  api-7b9  nginx       info   GET /pay 200         │
   │ t5  web-3f1  sidecar     warn   retry 1/3            │
   └──────────────────────────────────────────────────────┘
                     │  _stream_fields=pod,container
                     ▼
   ┌──────────────────────────────────────────────────────┐
   │ stream A：{pod="api-7b9", container="nginx"}         │
   │   t1, t2, t4                                         │
   ├──────────────────────────────────────────────────────┤
   │ stream B：{pod="web-3f1", container="sidecar"}       │
   │   t3, t5                                             │
   └──────────────────────────────────────────────────────┘
        ▲                                  ▲
        └── 同一 stream 的 block 在磁盘上相邻存储
            → 压缩率更高，查询可整段跳过无关 stream
```

作为运维者，实用规则是：让 stream 字段保持**稳定且低基数**——即只有少量不同取值，例如 `host`、`app`、`pod`、`container`；而把高基数的值（`trace_id`、`user_id` 这类取值极多的字段）当作普通字段，而不是 stream 字段。

现在，收到并归一化这些记录之后，VictoriaLogs 也不会逐条处理它们。它把它们累积在内存 buffer 中，大约每秒一次（或 buffer 写满时更早）把整批数据变成一个可搜索的小块，此时仍驻留内存（一个 **in-memory part**）。

下图示意 buffer 中的一批数据 flush 成一个 in-memory part：

```
  抵达的日志          内存 buffer                       可搜索
  ┌────────┐        ┌────────────────────┐        ┌──────────────────┐
  │ line 1 │───┐    │  累积约 1 秒的批次 │        │  in-memory part  │
  │ line 2 │───┼───▶│  （或写满即触发）  │───────▶│  可立即查询      │
  │ line 3 │───┘    └────────────────────┘        └──────────────────┘
  │  ...   │                       flush()
  └────────┘                                   尚未落盘（随后由
                                               -inmemoryDataFlushInterval
                                               保证写入磁盘）
```

那个内存 buffer 并不是一个共享队列。如果每个抵达的批次都得排同一个 buffer，它们就会互相等待浪费时间，所以 VictoriaLogs 把 buffer 拆成多个 shard，每个 CPU 核心一个，并把抵达的批次轮流分散到各个 shard。

因此，在 3 核机器上有 3 个 buffer shard 并行填充，每个 shard 各自独立 flush，大约每秒把自己的批次写成一个新的 in-memory part：

下图示意 buffer 按 CPU 拆分为多个 shard，各自 flush：

```
                       ┌───────────────────────────────┐
   抵达的批次 ────────▶│  shard 0 （CPU 0）            │──flush──┐
        │              └───────────────────────────────┘         │
        ├─────────────▶┌───────────────────────────────┐         │
        │              │  shard 1 （CPU 1）            │──flush──┼──▶ 各自的
        │              └───────────────────────────────┘         │    in-memory
        └─────────────▶┌───────────────────────────────┐         │    part
                       │  shard 2 （CPU 2）            │──flush──┘
                       └───────────────────────────────┘
                        （并行、互不阻塞）
```

**part** 是 VictoriaLogs（以及 VictoriaMetrics 其他产品）共有的核心数据结构之一：一个自包含的数据包，它是可搜索的，也就是说可查询的。

大多数情况下，buffer 中的批次被 flush 成 in-memory part，但在少数情况下，如果某个批次足够大、超过了内存大小限制，这个 part 会直接写成磁盘上的 *small part* 或 *big part*。

**Metric** `vl_insert_flush_duration_seconds`：把一个 buffered 批次转成 in-memory part 所花的时间。

## 2. 按天分区

批次 flush 时，VictoriaLogs 会把每条日志归入一个 **partition**，而一个 partition 恰好持有（UTC 下的）一个自然日的日志。它读取每条日志的 timestamp，算出它属于哪一天，然后把它路由过去。

换句话说，你的日志按日期分隔。你可以直接在磁盘上看到这一点：每天一个目录。

```
$ tree victoria-logs-data/

victoria-logs-data/
└── partitions/
    ├── 20260109
    ├── 20260110
    ├── 20260111
    └── 20260112
```

这种按天布局不只是实现细节，它正是两个日常操作很「便宜」的原因：

- **Retention** 通过删除整个日期目录实现。当日志超过 `-retentionPeriod`（默认 7 天），或基于磁盘的 retention 生效时，VictoriaLogs 会整个丢掉日期文件夹，而不是去逐条找出单行日志。
- **查询几乎总是有时间范围**（`_time:1h`、`_time:5m`），所以 VictoriaLogs 只需打开与你的时间范围重叠的日期 partition，其余全部忽略。

一个 partition 不只是磁盘上的一个文件夹。它有两面：一面在磁盘上，持有已经写出的 part；一面在内存里，持有我们刚看到的 buffer shard 与 in-memory part。

下图示意一个 partition 的内存侧与磁盘侧：

```
                    ┌──────────── partition（某一天）────────────┐
                    │                                            │
   查询 ───────────▶│  ┌──────────────┐   ┌──────────────────┐   │
                    │  │  内存侧      │   │  磁盘侧          │   │
                    │  │  buffer      │   │  small parts     │   │
                    │  │  shards      │   │  big parts       │   │
                    │  │  in-memory   │   │  indexdb（stream │   │
                    │  │  parts       │   │   catalog）      │   │
                    │  └──────┬───────┘   └────────┬─────────┘   │
                    │         │                    │             │
                    │         └───── 同时提供结果 ──┘             │
                    └────────────────────────────────────────────┘
                                     │
                                     ▼
                            需要时才从磁盘读取相关 part
```

当你查询某一天时，partition 会同时从两侧返回结果，只在需要时从磁盘取出相关 part。

**Metric** `vl_storage_parts` 统计存在多少个 part，并按它们所在位置细分：`{type="storage/inmemory"}` 表示仍在内存中的 part，`{type="storage/small"}` 与 `{type="storage/big"}` 表示磁盘上的 part。而 `vl_pending_rows{type="storage"}` 统计仍躺在 buffer 中、尚未变成 part 的行数。

> 💡 **译注**：这里 `small` 与 `big` 的划分依据是**操作系统 page cache**，而不是某个固定的数据量阈值。small part 被刻意写得很小（下限约 10 MB），因此通常能留在 page cache 里，回读时直接从内存命中；big part 可增长到约 1 TB，并且写入时**绕过** page cache，以避免一次大 merge 把最近查询依赖的热数据驱逐出去。这是「写入路径」与「读取路径」共享同一块内存资源时的一种经典权衡。

## 3. Part：VictoriaLogs 实际存储的单位

我们在第 1 节已经见过 part：它是 buffer flush 时生成的自包含、可搜索的日志包。我们没说的是，part 有三种形态，而它们本质上是同一份数据在生命周期不同阶段的样子：

- **In-memory part** 最先产生，因此刚写入的日志几乎立刻就可查询，无需等待磁盘。
- **Small part** 是为持久化而写到磁盘的 in-memory part。
- **Big part** 是 small part 随时间不断合并后的结果。

下图示意 part 的演进路径：

```
   in-memory part  ──────▶  small part  ──────▶  big part
   （RAM，秒级可查）        （落盘，防丢失）      （合并，长期存储）
        │                       │                     │
        │  约每秒 flush         │  后台合并           │  继续合并
        │  -inmemoryDataFlush   │                     │  上限约 1 TB
        │  Interval=5s 保证落盘 │                     │  写入绕过 page cache
        ▼                       ▼                     ▼
   ┌──────────┐            ┌──────────┐          ┌──────────┐
   │ 快但易失 │            │ 小、常在 │          │ 大、冷、 │
   │          │            │ page     │          │ 不挤占热 │
   │          │            │ cache 中 │          │ 数据     │
   └──────────┘            └──────────┘          └──────────┘
```

in-memory buffer 中的日志在真正接触磁盘之前先 flush 成 in-memory part，这正是写入开销低的原因。

part 只以大而低频的块形式到达磁盘，且 small part 在仍在内存时就被合并成更大的 part，因此 VictoriaLogs 的磁盘读写次数远少于此。这也是它即使在慢速、低 IOPS 的 HDD 上也能每秒吸收约 1 GiB 日志的原因。

第一种形态里藏着一个权衡。in-memory part 驻留 RAM，所以日志在数秒内就可查询，但它们尚未安全落盘。VictoriaLogs 通过保证在很短间隔内 flush 到磁盘来弥补这个缺口。控制它的 flag 是 `-inmemoryDataFlushInterval`（默认 `5s`）：即内存数据保证多久抵达磁盘一次。

在磁盘上，每个 part 都是一个目录，名字为 16 个字符的十六进制（只是一个 id），位于该 partition 的 `datadb` 文件夹内。单独的 `indexdb` 文件夹持有当天的 stream 目录：

```
$ tree victoria-logs-data/partitions/20260109/

victoria-logs-data/
└── partitions/
    └── 20260109/
        ├── indexdb/
        └── datadb/
            ├── 1882C35B4CE64498/
            ├── 1882C35B4CE664F8/
            ├── 1882C35B4CE66BDB/
            └── parts.json
```

`parts.json` 文件就是当前活跃 part 的列表，VictoriaLogs 借此知道启动时该读取哪些目录：

```
$ cat victoria-logs-data/partitions/20260109/datadb/parts.json

["1882C35B4CE64498", "1882C35B4CE664F8", "1882C35B4CE66BDB"]
```

part 是**不可变**的：一旦写入，其文件就不再改变。这正是快照与备份既安全又便宜的原因。

那么 small part 与 big part 的区别在哪？

归根结底在于操作系统的 **page cache**。简单说，它是 OS 用来缓存最近读取的文件数据的那部分 RAM，因此再次读取相同字节时来自内存而不是磁盘。机器 RAM 越大，这个缓存越大，你的日志就有越多能直接从内存提供。

small part 经过该缓存写入，并被刻意控制得很小，因此通常留在 RAM 中、回读很快。它们的大小随 VictoriaLogs 留给 OS 做缓存的内存（至少 10 MB）而缩放；更大的数据会改写成 big part。big part 可增长到约 1 TB，且写入时绕过 page cache，因此一次大 merge 不会驱逐最近查询所依赖的热数据。

在上面片段中我们看到的 `datadb` 文件夹旁边有一个 `indexdb` 文件夹。`datadb` 持有 part（实际的日志），而 `indexdb` 是每天一份的 stream 目录：有哪些 stream 存在、它们携带哪些字段。查询时，VictoriaLogs 先查这个目录，判断哪些 stream 有可能匹配，于是根本不会去看无关 stream 中的日志。这值得单独写一篇文章，我们就此打住。

## 4. VictoriaLogs 数据结构的思维模型

在打开实际文件之前，先建立一个关于 part 布局的思维模型会很有帮助。指导思想很简单：VictoriaLogs 组织数据的方式，是让之后回读时只触碰尽可能少的数据。其中两个想法承担了主要作用。

### 4.1 日志按 stream 与时间分组为 block

在一个 part 内部，日志被打包进 **block**。一个 block 持有来自单个 stream 的行，而一个 part 包含许多 block。block 先按 stream 排列，再按时间排列，每个 block 内的行按 timestamp 排序。

下图示意一个 part 内的 block 按 stream 与时间分组：

```
   part
   ┌────────────────────────────────────────────────────────────┐
   │  stream A（pod=api-7b9）                                   │
   │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐        │
   │  │ block A-0    │ │ block A-1    │ │ block A-2    │  ...   │
   │  │ t 09:00-09:05│ │ t 09:05-09:10│ │ t 09:10-09:15│        │
   │  │ ≤ 2 MiB      │ │ ≤ 2 MiB      │ │ ≤ 2 MiB      │        │
   │  └──────────────┘ └──────────────┘ └──────────────┘        │
   ├────────────────────────────────────────────────────────────┤
   │  stream B（pod=web-3f1）                                   │
   │  ┌──────────────┐ ┌──────────────┐                         │
   │  │ block B-0    │ │ block B-1    │  ...                    │
   │  │ t 09:00-09:05│ │ t 09:05-09:10│                         │
   │  └──────────────┘ └──────────────┘                         │
   └────────────────────────────────────────────────────────────┘
        ▲                    ▲
        │                    └── block 内按 timestamp 排序
        └── 同一 stream 的 block 相邻，时间递增
```

一个 block 的未压缩数据上限约为 2 MiB（part 合并时最多可扩展到近 4 MiB）。每个 block 携带一小段称为 **block header** 的 metadata，它与日志本身分开保存（位于 `index.bin`，我们在 5.8 节展开）。它记录：

- 该 block 属于哪个 stream，
- 它持有多少行，
- 以及该 block 内的最小与最大 timestamp。

由于这些 header 很小且与实际日志数据分开存放，VictoriaLogs 可以扫描它们来判断哪些 block 值得读取，而不必触碰被跳过的 block 中的任何一行日志。

这就是带过滤条件的查询很便宜的原因。当你查询某个 stream 最近一小时的数据时，VictoriaLogs 直接跳到该 stream 的 block，并利用每个 block header 的最小/最大 timestamp 跳过任何时间范围不可能与你的窗口重叠的 block。它完全不会读取无关 stream 或范围外的 block。

### 4.2 每个字段是一列，查询只读取它要的

想象几条日志的自然方式是一行一条记录：每条日志是一行，所有字段并排：

下图示意行式视角——每条日志一行：

```
   ┌──────────────┬────────────┬────────┬──────────────────────┐
   │ _time        │ pod        │ level  │ _msg                 │
   ├──────────────┼────────────┼────────┼──────────────────────┤
   │ 09:00:01     │ api-7b9    │ info   │ GET /cart 200        │
   │ 09:00:02     │ api-7b9    │ error  │ upstream timeout     │
   │ 09:00:03     │ web-3f1    │ info   │ probe ok             │
   └──────────────┴────────────┴────────┴──────────────────────┘
```

而在 block 内部，VictoriaLogs 把它翻转过来。它不把每条日志作为一个整体保存为一行，而是把每个字段存成自己的**列**，各值仍按行对齐：

下图示意同样的日志按列存储：

```
   _time 列           pod 列        level 列     _msg 列
   ┌──────────┐      ┌─────────┐   ┌────────┐  ┌──────────────────┐
   │ 09:00:01 │      │ api-7b9 │   │ info   │  │ GET /cart 200    │
   │ 09:00:02 │      │ api-7b9 │   │ error  │  │ upstream timeout │
   │ 09:00:03 │      │ web-3f1 │   │ info   │  │ probe ok         │
   └──────────┘      └─────────┘   └────────┘  └──────────────────┘
        ▲                 ▲             ▲              ▲
        └─────────────────┴─────────────┴──────────────┘
                   同一行号对应同一条日志
```

把一个字段放在自己的列里，意味着 VictoriaLogs 只需触碰请求实际用到的列，而不必读取每一行的每个字段。你的日志携带的字段越多，这一点越重要；这也是 VictoriaLogs 能从容处理字段众多、取值众多的「宽日志」的重要原因。

这也正是 LogsQL 中的 `fields` pipe 能如此廉价地加速查询的原因。默认情况下，查询会返回所有字段，这意味着读取每一列。加上 `| fields ...`（或其别名 `| keep ...`）就告诉 VictoriaLogs 只读取你指定的列，跳过其余：

```
_time:5m error | fields _time, host, _msg
```

在这里，VictoriaLogs 只读取 `_time`、`host` 与 `_msg` 三列，而不是把每条匹配行的所有字段都从磁盘取出。在包含数十个字段的宽日志上，把输出收窄到你真正需要的少数几列，可以显著减少查询读取的数据量。

把同一字段的值放在一起还有另一个好处：压缩。同一字段的值往往是同一类东西：

- `level` 总是 `info` 或 `error` 这类少数几个词之一，
- `status` 总是一个数字，
- `timestamp` 总是一个时间。

当一列中每个值都具有相同的形状或类型时，压缩效果极好，VictoriaLogs 正是利用这一点，为每列挑选合适的存储格式，例如数字、timestamp、IP 地址等。

此外，同一 stream 中的日志彼此非常相似，因此列中相邻的值重复度很高，能进一步压缩。这也是 VictoriaLogs 能把数 TiB 的原始日志压到磁盘上仅几百 GiB 甚至更少的原因之一。

## 5. Part 内部的文件

以上就是思维模型。现在我们打开一个 part，逐个查看实际文件，弄清每个文件的作用以及它如何服务于这个模型。

一个 part 就是一个文件目录。列出一个 part，你会看到类似这样的内容：

```
1882C35B4CE64498/
  ├── metadata.json
  ├── index.bin, metaindex.bin
  ├── timestamps.bin
  ├── values.bin0, values.bin1, ...
  ├── bloom.bin0, bloom.bin1, ...
  ├── message_values.bin, message_bloom.bin
  └── column_names.bin, column_idxs.bin, columns_header.bin, columns_header_index.bin
```

你不需要记住这些。它们大多可归入少数几组，而几乎每一个的存在都是为了帮助 VictoriaLogs 在读取任何真实数据之前排除掉工作。

### 5.1 metadata.json：part 级摘要

每个 part 恰有一个 `metadata.json`，且它是人类可读的，因此 VictoriaLogs 能瞬间判断这个 part 是否值得打开：

```
{
  "FormatVersion": 3,
  "CompressedSizeBytes": 537919490,
  "UncompressedSizeBytes": 6024698288,
  "RowsCount": 4240299,
  "BlocksCount": 1915,
  "MinTimestamp": 1767916800890319297,
  "MaxTimestamp": 1767946621349903397,
  "BloomValuesShardsCount": 60
}
```

仅凭这些，VictoriaLogs 就知道该 part 在 1915 个 block（`"BlocksCount": 1915`）中持有约 424 万行（`"RowsCount": 4240299`），在磁盘上约占 513 MiB（`"CompressedSizeBytes": 537919490`，源自约 5.6 GiB 原始日志，可见压缩确实在起作用），并覆盖一个特定时间范围（`MinTimestamp` 与 `MaxTimestamp`）。如果你的查询时间范围与该范围不重叠，整个 part 就会被跳过，不再读取任何东西。

### 5.2 timestamps.bin：每一行的时间

每条日志都有 timestamp，而 `timestamps.bin` 是专门存放每行 `_time` 的列。它被与字段列分开保存，是因为几乎所有查询都要按时间过滤或排序，把所有 timestamp 集中放在一处很有价值。

而且它的存储很紧凑：VictoriaLogs 并不写出每个完整的 timestamp，而是把第一个完整保留作为基准，之后只存到下一行的小间隔。一阵相隔几毫秒的日志爆发，就变成一串小数字，压缩后几乎不占空间。

下图示意 timestamp 的「基准 + 间隔」编码：

```
   原始时间戳（每行）
   ┌──────────────────────┐
   │ 1767916800890319297 │  ← 完整基准
   │ 1767916800891320144 │
   │ 1767916800892401888 │
   │ 1767916800893399012 │
   └──────────────────────┘
                │ 只保留差值
                ▼
   ┌──────────┬────────┬────────┬────────┐
   │ 基准值   │ +1000  │ +1081  │ +997   │
   │（完整）  │ 微秒   │ 微秒   │ 微秒   │
   └──────────┴────────┴────────┴────────┘
        │
        ▼
   一串小整数 → 压缩后几乎为 0
```

上图只展示了一个 block 范围内的 timestamp。在整个文件中，timestamp 的组织方式与日志一致：block 先按 stream 排序，同一 stream 内按时间排序，每个 block 内的行也按时间排序。

下图示意文件为每个 block 保存一段独立的间隔序列：

```
   timestamps.bin
   ┌─────────────────────────────────────────────┐
   │ block A-0：基准 + 间隔 + 间隔 + ...          │
   │ block A-1：基准 + 间隔 + 间隔 + ...          │
   │ block A-2：基准 + 间隔 + 间隔 + ...          │
   │ block B-0：基准 + 间隔 + 间隔 + ...          │
   └─────────────────────────────────────────────┘
       每个 block 一段，互不干扰、可独立解码
```

接下来的几个文件都围绕一件事：存储每个字段的值并快速找到它们。回到 4.2 节，我们说每个字段是自己的列，但在磁盘上这一列并不是一个整齐的单个文件。跟踪一个字段（比如 `pod`）穿过这些文件，是理解它们如何配合的最简单方式。

### 5.3 column\_names.bin：列名的短 ID

字段名往往很长且重复。想想 `kubernetes.pod.name` 或 `kubernetes.labels.app`，并记住一个 part 可以持有数千甚至数百万个 block。如果每个 block 都得在自己的 metadata 里拼出这些名字，同样的长字符串就会被反复复制，光是名字就会让 part 变大、读取变慢。

所以 VictoriaLogs 为 part 中每个不同的字段名分配一个短数字 **column ID**。`column_names.bin` 就是这份映射所在之处：它只是该 part 中除 `_msg` 之外所有字段名的有序列表（`_msg` 有自己的文件），名字在列表中的位置**就是**它的 ID。

下图示意名字位置即 column ID：

```
   column_names.bin
   ┌────┬──────────────────────┐
   │ 位 │  字段名              │
   ├────┼──────────────────────┤
   │ 0  │  pod                 │
   │ 1  │  level               │
   │ 2  │  status              │
   │ 3  │  host                │
   │ 4  │  kubernetes.pod.name │
   └────┴──────────────────────┘
         ▲
         └── 位置 = column ID，别处只存这个小整数
```

此后，part 中再没有别的地方需要重复完整名字。block 及其 column header 都用 ID 引用列，因此 `kubernetes.pod.name` 在这里只存一次，在其他地方都变成一个小整数。

### 5.4 column\_idxs.bin：列位于哪个 shard

接下来的问题是：一列的数据实际去了哪里。VictoriaLogs 不会把所有字段值堆进一个巨大的文件，而是把它们分散到多个 **shard**，每个 shard 是一对文件：

- `values.binN` 存放值，
- `bloom.binN` 存放 bloom filter（稍后细说 bloom filter）。

每一列的值都留在同一个 shard 里，但不同的列被分散到不同 shard，因此字段很多的 part 最终会把列分布到许多 shard 文件，而不是挤在一个文件里。

下图示意一列的数据进入一个 shard（一对文件）：

```
   column ID 0 (pod) ─────▶ shard 1 ──▶ values.bin1 + bloom.bin1
   column ID 1 (level) ───▶ shard 2 ──▶ values.bin2 + bloom.bin2
   column ID 2 (status) ──▶ shard 2 ──▶ values.bin2 + bloom.bin2
   column ID 3 (host) ────▶ shard 3 ──▶ values.bin3 + bloom.bin3
                              ...
   同列的值始终同 shard，不同列尽量分散
```

对 part 中每个不同的字段名，VictoriaLogs 挑一个 shard 编号，并把这份「列→shard」映射记录在 `column_idxs.bin` 中。该分配在整个 part 内是稳定的，因此同一字段总落到同一 shard。

如果 `pod` 被分配到 shard 1，那么每个 block 的 `pod` 值都写入 `values.bin1`，每个 block 在各自的位置（文件中自己的那块）。

下图示意按 block 依次追加到固定 shard：

```
   values.bin1
   ┌──────────────┬──────────────┬──────────────┬─────────────┐
   │ block A-0    │ block A-1    │ block A-2    │ block B-0   │
   │ 的 pod blob  │ 的 pod blob  │ 的 pod blob  │ 的 pod blob │
   └──────────────┴──────────────┴──────────────┴─────────────┘
         ↑ 每个 block 在固定 shard 文件中占一段连续字节
```

一个 part 最多可有 128 个 shard（`values.bin0` 到 `values.bin127`，以及对应的 `bloom.bin0` 到 `bloom.bin127`）。它们随着新字段名的出现而创建，因此小的 part 可能只有几个。如果一个 part 有超过 128 个不同字段，shard 编号会回绕到 0：第 129 个字段进入 `values.bin0` 与第一个字段并列，第 130 个进入 `values.bin1`，依此类推；因此超过 128 个字段后，有些字段就共享 shard。

确切的数目就是我们曾在 `metadata.json` 中看到的 `BloomValuesShardsCount`，这里再贴一次，免得你往上翻：

```
{
  "FormatVersion": 3,
  "CompressedSizeBytes": 537919490,
  "UncompressedSizeBytes": 6024698288,
  "RowsCount": 4240299,
  "BlocksCount": 1915,
  "MinTimestamp": 1767916800890319297,
  "MaxTimestamp": 1767946621349903397,
  "BloomValuesShardsCount": 60
}
```

高亮那一行就是这个 part 的 shard 数。`60` 表示 VictoriaLogs 在此创建了 60 对 shard，即 `values.bin0` 到 `values.bin59`，各配有 `bloom.bin0` 到 `bloom.bin59`。这个数字就是该 part 见过的不同字段名数量：第一个字段落在 shard 0，第二个落在 shard 1，依此类推。

这样分散列，可以避免任何单个文件成为瓶颈，并让 VictoriaLogs 并行读取不同字段——因为它们常常位于不同的 shard 文件中。

### 5.5 values.binN 与 message\_values.bin：字段值

日志数据本身最终就在这里。每个 block 把某个字段的值编码成一个 **blob**，即一段连续的字节，并追加到该字段所属的 shard 文件。

由于 shard 是按字段固定的，单个 `values.binN` 最终会容纳许多小 blob，每个映射到它的 (block, 字段) 组合一个：

下图示意 shard 文件由多个 block 的 blob 拼成，不同 block 可能写入不同 shard：

```
    block A-0 ──┬── pod    → values.bin1 的 blob #0
                ├── level  → values.bin2 的 blob #0
                └── status → values.bin2 的 blob #1
    block A-1 ──┬── pod    → values.bin1 的 blob #1
                └── level  → values.bin2 的 blob #2
   
   注意：同一 block 可写入多个 shard；
         某 block 也可能在某个 shard 中完全没有列。
```

每个 blob 内部就是该列在这个 block 中的值，一行一个，按最适合该列内容的方式打包——正如 4.2 节所述。

- 重复词的列被存成一个小字典加对它的引用；
- 数字按数字存；
- 全都相同的值变成一个常量；
- timestamp 或 IP 地址这类类型有自己的紧凑形式。

现在只需知道：每种值类型都以最适合它的方式压缩，因此我们在此不深入每种格式的细节。

message 字段是个特例。内部 VictoriaLogs 把 `_msg` 视为「主列」（其列名实际是空字符串，在查询中显示为 `_msg`），并把 message 数据放在自己的文件 `message_values.bin` 中，而不混入共享的 shard。

message 通常是最大、读取最频繁的字段，因此给它单独的文件，让 VictoriaLogs 可以把它与较小的字段独立读取、独立解码。

下图示意 `_msg` 列自成一档：

```
   ┌─────────────────────────┐      ┌──────────────────────────────┐
   │ values.bin0 … binN      │      │ message_values.bin           │
   │  pod / level / status / │      │  _msg                        │
   │  host / ...             │      │  每个 block 一个 blob        │
   │  每 block 一个 blob     │      └──────────────────────────────┘
   └─────────────────────────┘
         普通字段：分片共享           主列：独立文件
```

### 5.6 Bloom filter：bloom.bin 与 message\_bloom.bin

在这些值文件旁边就是 bloom filter，同样以完全一样的方式分片（`bloom.binN` 与 `values.binN` 配对，`message_bloom.bin` 覆盖 message 列）。它们的职责是作为廉价的**预过滤器**：在 VictoriaLogs 读取任何真实值**之前**先做一次快速的「是/否」检查，从而让大多数 block 在从未被打开的情况下就被排除。

**bloom filter** 是一个 block 某列中所有词的一份微型指纹。它不存储词本身，只存足够的 bit 来回答一个问题：「这个词可能在这个 block 里吗？」

答案只有两种：**「肯定不在」**（确定的）或**「可能在」**。它可能：

- 当词实际不存在时偶尔回答「可能在」，
- 但当词确实存在时绝不会回答「不在」。

这种单向保证正是过滤器所需要的。因此当你搜索 `error` 时，VictoriaLogs 先问每个 block 的 bloom filter，跳过所有回答「肯定不在」的 block，只从少数回答「可能在」的 block 中读取实际值。

下图示意 bloom filter 作为前置闸门：

```
   查询 token: "error"
        │
        ▼
   ┌──────────────────────────────────────────────────┐
   │  block A-0 ──▶ bloom.bin1 ──▶ "肯定不在" ──▶ 跳过│
   │  block A-1 ──▶ bloom.bin1 ──▶ "可能在"   ──┐     │
   │  block A-2 ──▶ bloom.bin1 ──▶ "肯定不在" ──▶ 跳过│
   │  block B-0 ──▶ bloom.bin2 ──▶ "可能在"   ──┤     │
   └──────────────────────────────────────────────────┘
                                                │
                            只有这些才读 values.binN
                                                ▼
                                    精确比对实际值 → 出结果
```

要构建它，VictoriaLogs 取一个 block 的某一列，比如 `_msg` 字段，把其中每个值拆成 **token**，token 是一串字母、数字或下划线。

对于 `GET /cart 200` 与 `POST /pay 200` 这样的 message，token 是 `GET`、`cart`、`200`、`POST`、`pay` 等。然后它把整个 block 的**去重** token 记录进该 block 的 bloom filter。之后你搜索 `error` 时，VictoriaLogs 用同样的方式把你的查询拆成 token，并问 bloom「这些 token 在吗？」。

每个去重 token 只占约 2 字节，因此大小很容易推算：一个含 1,000 个去重词的 block 列需要约 2 KB 的 bloom，含 20,000 个去重 token 的约需 40 KB。这就是对非常「啰嗦」的日志做全文搜索依然便宜的原因。

你可以在自己的数据上测量这一点。你的 message 里有多少去重词（一个昂贵的查询）：

```
* | unpack_words as words drop_duplicates | unroll words | stats count_uniq(words) as unique_words
```

每条 message 的词数 99 分位（一个更便宜的查询）：

```
* | unpack_words as words drop_duplicates | json_array_len(words) as words_count | stats quantile(0.99, words_count) as p99_words_per_msg
```

*你可以在 [VictoriaLogs playground](https://play-vmlogs.victoriametrics.com/select/vmui/?#/?step=5s&query=*+%7C+unpack_words+as+words+drop_duplicates+%7C+unroll+words+%7C+stats+count_uniq%28words%29+as+unique_words&g0.range_input=5m&g0.end_input=2026-06-05T10%3A12%3A55&g0.relative_time=last_5_minutes) 里立刻试这两个查询。*

现在，bloom filter 的分割方式与值完全一样：每个 (block, 列) 组合对应一个 bloom blob，即该 block 中整列的指纹。

下图示意 bloom blob 与 values blob 一一配对：

```
   values.bin1                      bloom.bin1
   ┌──────────────┐                 ┌──────────────┐
   │ block A-0 值 │◀─── 一对 ──────▶│ block A-0    │
   ├──────────────┤                 ├──────────────┤
   │ block A-1 值 │◀─── 一对 ──────▶│ block A-1    │
   ├──────────────┤                 ├──────────────┤
   │ block A-2 值 │◀─── 一对 ──────▶│ block A-2    │
   └──────────────┘                 └──────────────┘
        「可能在」一出现，对应值 blob 就在配对文件里等着被读
```

而两者一一对齐：`bloom.binN` 与 `values.binN` 共享同一 shard 编号，因此某个 block 的 bloom 一回答「可能在」，对应的 values blob 就躺在配对文件中，随时可读。

### 5.7 columns\_header.bin 与 columns\_header\_index.bin：在 block 中定位一列

现在除了最后一环，我们几乎什么都有了。我们有了字段名的短 ID（5.3），知道字段位于哪个 shard（5.4），也知道它的值与 bloom filter 作为配对 blob 分别位于 `values.binN` 与 `bloom.binN`（5.5、5.6）。

还有一个问题没有答案：单个 `values.binN` 里挤着许多首尾相接的 blob，那么某个 block 的 `pod` blob 究竟**从哪**开始、有多长？指向这个确切字节范围（让 VictoriaLogs 无需扫描整个文件就能读取它）的，就是 **column header** 的职责。

column header 是描述「某 block 内某字段」的小记录，因此每个 (block, 列) 组合对应一个。它是一份映射而非数据，携带的信息刚好够在不盲读的情况下对该列动手：

- **值类型**（string、dictionary、number、timestamp、IP 等），告诉 VictoriaLogs 如何读取字节，
- 对 numeric、timestamp、IP 列可选的**最小值与最大值**，让范围过滤能在不触碰 block 的情况下将其排除，
- 以及该列值 blob 的**字节偏移与大小**，外加其 bloom blob 的偏移与大小。

下图示意 column header 如何指向 values 与 bloom 文件：

```
              columns_header.bin
              ┌─────────────────────────────────────────┐
   block A-0  │ 列 status                               │
              │   type        = uint16                  │
              │   min / max   = 200 / 504               │
              │   value off   = 4096                    │
              │   value size  = 312   ──────────────┐   │
              │   bloom off   = 880                 │   │
              │   bloom size  = 64    ────────┐     │   │
              └───────────────────────────────┼─────┼───┘
                                              │     │
                                              ▼     ▼
                              bloom.bin2      values.bin2
                            ┌───────────┐   ┌───────────┐
                            │ @880,64   │   │ @4096,312 │
                            └───────────┘   └───────────┘
                              （字节范围直指，不需扫描）
```

上图就是某 block `status` 列的一个 header。它说明：

- 值是小的整数（`uint16` 类型），
- 范围从 `200` 到 `504`，
- 值 blob 在 `values.bin2` 中从偏移 `4096` 开始、长 `312` 字节，
- 其 bloom blob 在 `bloom.bin2` 中从偏移 `880` 开始、长 `64` 字节。

这就是 VictoriaLogs 做范围过滤时跳过该 block、或直接 seek 到这两个字节范围而不读其他内容的全部依据。

一个 block 通常持有许多列，因此它的所有 header 被打包成一个 blob，每个 block 一个 blob，写入 `columns_header.bin`。该文件按 block 顺序布局，且由于不同 block 可包含不同字段，每个 block 的 blob 恰好只持有该 block 所拥有列的 header。

下图示意每个 block 一个 blob、内含该 block 各列 header：

```
   columns_header.bin
   ┌─────────────────────────────────────────────┐
   │ block A-0：pod / level / status / host      │
   ├─────────────────────────────────────────────┤
   │ block A-1：pod / level / status             │
   ├─────────────────────────────────────────────┤
   │ block B-0：pod / level / host               │
   └─────────────────────────────────────────────┘
        不同 block 字段集不同 → blob 大小/内容各异
```

这种打包带来一个小问题。假设你只想从 block 0 取 `status`，而该 block 依次存储 `pod`、`level`、`status`、`host`。手工查找的话，你得从第一个 header 开始，先读 `pod` 有多长才知道 `level` 从哪开始，再读 `level` 才能找到 `status` 的位置，如此下去，触碰每一个恰好排在你想要的那个之前的 header。

`columns_header_index.bin` 免去了这次遍历。对每个 block，它存一张极小的查找表，把 column ID 映射到该列 header 在 blob 内的确切字节偏移。于是 VictoriaLogs 不用扫描，直接读表、看到 `status`（column 2）位于偏移 96，然后跳过去。

下图示意按 block 的索引直接跳到某列 header，再由后者指向 values 文件：

```
   columns_header_index.bin                columns_header.bin
   ┌──────────────────────────┐          ┌───────────────────────┐
   │ block A-0                │          │ @0    pod header      │
   │   col 0 (pod)    → 0     │─────────▶│ @48   level header    │
   │   col 1 (level)  → 48    │──┐       │ @96   status header ──┼──┐
   │   col 2 (status) → 96    │──┼──────▶│ @160  host header     │  │
   │   col 3 (host)   → 160   │  │       └───────────────────────┘  │
   └──────────────────────────┘  │                                  │
                                 └── 不用逐个读前序 header ─────────┘
                                                    │
                                                    ▼
                                          values.bin2 @4096, 312
```

因此，为一个 block 读取 `status` 走一条简短直接的链：在该 block 于 `columns_header_index.bin` 的条目中查 `status` 的偏移，从 `columns_header.bin` 只读那一个 header，然后依其中的偏移与大小直达 `values.bin2`。唯一还未解释的是 VictoriaLogs 如何知道某 block 的 header blob 位于何处，这就轮到最后一个文件了。

### 5.8 index.bin 与 metaindex.bin：找到 block 的索引

以上一切都有一个前提：VictoriaLogs 已经知道它关心哪些 block。索引就是把它带到那里。回忆 4.1 节，每个 block 都有一个小的 **block header**：它的 stream、时间范围、行数，以及指向该 block 的 timestamp 与 column header 存放位置的链接。

`index.bin` 就是一个 part 所有 block header 所在之处，因此每个 block 对应一个 block header。它们被分组到称为 **index block** 的 chunk 中：

下图示意 block header 分组为 index block：

```
   index.bin
   ┌─────────────────────────────┐
   │ index block 0               │
   │   block header A-0          │
   │   block header A-1          │
   │   block header B-0          │
   ├─────────────────────────────┤
   │ index block 1               │
   │   block header B-1          │
   │   block header B-2          │
   └─────────────────────────────┘
```

还没结束。到这儿你大概已经注意到，VictoriaLogs 与其他 VictoriaMetrics 产品一样，反复使用同一个技巧：绝不在「小东西能先把你指到正确位置」时去扫描「大东西」。

index block（`index.bin`）也不例外。在一个拥有数千 block 的大 part 上，扫描每个 block header 去找匹配查询的少数几个 block 本身就会很慢，所以还有一层——索引之上的索引，`metaindex.bin`。

`metaindex.bin` 为每个 index block 保留一条小记录，每条记录存储该 index block 在 `index.bin` 中的位置，以及它所覆盖的 stream 与时间范围的摘要。整个东西足够小，VictoriaLogs 直接把它放在内存里。

下图示意两层结构在读取任何 block header 之前先缩小范围：

```
   metaindex.bin（常驻内存，很小）
   ┌─────────────────────────────────────────────┐
   │ streams  a–f │ 09:00–09:20 │ off 0    │ 4096 │──┐
   │ streams  g–m │ 09:20–09:40 │ off 4096 │ 4096 │  │
   │ streams  n–z │ 09:40–10:00 │ off 8192 │ 3072 │  │
   └─────────────────────────────────────────────┘  │
        │ 只保留 stream 与时间范围可能重叠的条目     │
        ▼                                            ▼
   ┌──────────────────────────────┐          index.bin
   │ 查询：stream g, 09:25–09:30  │          ┌──────────────────┐
   └──────────────────────────────┘          │ 只读命中的 chunk │
                                             └────────┬─────────┘
                                                      ▼
                                         取出相关 block header
                                                      │
                      ┌───────────────┬───────────────┴────────┐
                      ▼               ▼                        ▼
                 timestamps.bin   bloom.binN            columns_header.bin
                      │               │                        │
                      └───────────────┴────────────┬───────────┘
                                                   ▼
                                          最终只读几个字节
```

正是这种两层结构让查询从第一次读取起就有目标。VictoriaLogs 扫描内存中的 `metaindex.bin`，其中每条记录只是一个 stream 范围、一个时间范围和一个指向 `index.bin` 的链接：

```
metaindex.bin
  streams   time range       index.bin offset   size
  a–f       09:00 – 09:20    0                  4096
  g–m       09:20 – 09:40    4096               4096
  n–z       09:40 – 10:00    8192               3072
```

由此，它只保留 stream 与时间范围可能与查询重叠的 index block，从 `index.bin` 只读取这些内容以取得相关的 block header，再从每个 block header 沿着我们已经见过的链接，进入 timestamps、bloom filter 与 column header，直至它需要的确切字节。part 中的每个文件，都是为了保持这条路径足够短。

## 需要记住什么

即使完全不了解上面这些文件级细节，你也能把 VictoriaLogs 运行得很好；但在调优或排障时，这个思维模型会带来回报。part 中的每个文件都出于同一个理由存在：读一小块、跳过大块，让查询只触碰它真正需要的字节。

下图示意查询逐层收窄的路径：

```
   整个 part ──▶ 少数 block ──▶ 少数 column ──▶ 少数 blob ──▶ 几个字节
        │             │              │              │            │
        ▼             ▼              ▼              ▼            ▼
   metadata.json   index.bin     columns_       bloom.binN   values.binN
   （时间范围）    metaindex.bin   header         （先否决）   （最终读取）
                   （stream+时间）  .bin
```

- 日志先按 **stream** 分组，再存入**按天 partition**。让 stream 字段稳定且低基数。
- Retention 删除整天，查询只触碰你时间范围内的那些天，因此有时间范围的查询很便宜。
- 一天由**不可变的 part** 构成，看到多个 part 是正常的。
- 查询之所以快，是因为 VictoriaLogs 在每一层都跳过工作：按时间范围跳过整个 part，按 stream 与时间跳过 block，按你查询的字段跳过列，按 bloom filter 跳过关键词。

---

## 总结

**关键结论**

- 因此，在 3 核机器上有 3 个 buffer shard 并行填充，每个 shard 各自独立 flush，大约每秒把自己的批次写成一个新的 in-memory part
- 在磁盘上，每个 part 都是一个目录，名字为 16 个字符的十六进制（只是一个 id），位于该 partition 的 datadb 文件夹内
- 它们的大小随 VictoriaLogs 留给 OS 做缓存的内存（至少 10 MB）而缩放；更大的数据会改写成 big part

**行文脉络**

- 1. 一行日志抵达
- 2. 按天分区
- 3. Part：VictoriaLogs 实际存储的单位
- 4. VictoriaLogs 数据结构的思维模型
- 5. Part 内部的文件
- 需要记住什么

*（本段由正文结构与核心要点自动整理。）*
