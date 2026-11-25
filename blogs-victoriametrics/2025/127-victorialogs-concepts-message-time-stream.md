# VictoriaLogs 实用写入指南：Message、Time 与 Stream

> 原文标题：VictoriaLogs Practical Ingestion Guide for Message, Time and Streams
> 原文链接：https://victoriametrics.com/blog/victorialogs-concepts-message-time-stream/
> 发布日期：2025-08-08

---


## 核心要点

- 如果我们只把 service 作为 stream field，而 payments 服务每秒有 1 万条日志，这个单字段选择很快就会暴露第一个弱点
- 现在只有包含 stream {service="payments", pod="payments-6c7df89kx"} 的块会被扫描，扫描时间显著减少
- VictoriaLogs 会把第一条日志（127.0.0.1 - frank...）变成这样的结构化日志
- 这两个查询会检查过去一小时（_time:1h）的所有块头，但只会打开包含 stream {service="payments"} 或 {service="gateway"} 的块
- 如果 _time 字段缺失，或者等于 0，或者等于 -，那么会使用数据写入时间作为日志条目的时间戳

## 导读

这篇 VictoriaLogs 文章是一份快速抓手，帮你掌握 VictoriaLogs 乃至通用日志系统的核心概念。它只涵盖文档中最重要的内容，并补充了在排查大量真实场景后总结出的常见案例。（全文分 3 个小节展开。）

---

如果你刚开始接触 VictoriaLogs，这里是很好的起点。更深入或更高级的细节请参考[官方文档](https://docs.victoriametrics.com/victorialogs/)。

## VictoriaLogs 概念

### Message 与 Time

VictoriaLogs 既能接收结构化日志，也能接收非结构化日志。假设你在发送这些非结构化日志：

```
127.0.0.1 - frank [28/Jul/2025:10:12:07 +0000] "GET /apache.gif HTTP/1.0" 200 2326

Jul 28 10:12:04 web-01 sshd[987]: Accepted publickey for root from 192.0.2.7 port 51122 ssh2

2025-07-28 10:15:09,123 ERROR main MyApp - java.lang.NullPointerException: Foo.bar(Foo.java:42)
```

这几行都没有被拆成明显的键值对，所以在日志术语里，它们是「非结构化」的。

VictoriaLogs 会把第一条日志（`127.0.0.1 - frank...`）变成这样的结构化日志：

```
{
  "_msg": "127.0.0.1 - frank [28/Jul/2025:10:12:07 +0000] \"GET /apache.gif HTTP/1.0\" 200 2326",
  "_time": "2025-07-28T10:12:07Z"
}
```

日志系统有三个重要概念：message、time 和 stream。上面已经涉及了其中两个。

每条日志至少必须包含 `_msg` 字段，它是一个描述事件的人类可读字符串。VictoriaLogs 原生支持该字段，开箱即用：

- 你可以运行简单查询而不指定字段名，因为它默认为 `msg`。
- Web UI 会自动显示 `_msg` 字段以便快速排查问题，而不是显示可能很长、难以阅读的完整日志行。

你可以展开日志查看完整 JSON。附加在 message 上的所有其他字段都是帮助用户理解事件的元数据。如果日志消息中没有指定 `_time` 字段，VictoriaLogs 会改用日志写入时间。

> 💡 **译注**：VictoriaLogs 的日志模型只有三类字段：**message**（`_msg`，必填）、**time**（`_time`，缺失时用写入时刻）、**stream fields**（决定数据在磁盘上的物理分组）。其余全部是普通 field。理解这一点很关键——stream fields 不是「标签」这种装饰性元数据，而是**物理存储分块（block）的划分依据**，选错会直接放大查询成本。

### Stream

VictoriaLogs 中的 stream 是逻辑上的「桶」，包含所有彼此相关的日志。考虑这样一条支付服务的日志：

```
{
  "service": "payments",
  "_time": "2025-07-28T10:20:14Z",
  "_msg": "received transfer request id=12345"
}
```

你会选择 `service` 字段作为 *stream field*。于是来自该服务的每条日志都会被放进同一个桶（log stream）。数据库为什么要这样做？

因为它会把同一个 stream 的日志一起写到磁盘，并压缩成块：

按服务组织的日志块

查询时，这能让系统跳过整个不属于目标 stream 的块。VictoriaLogs 读取块头就能立刻判断你要查询的 log stream 与块内容不匹配，从而跳过整块：

当你用 `service` 这个 stream field 查询时，结果会非常快。你可以用 LogsQL 的 [stream filter](https://docs.victoriametrics.com/victorialogs/logsql/#stream-filter) 查找支付服务或网关服务的日志：

```
$ _time:1h {service="payments"} level:="error" "paid"

$ _time:1h {service="gateway"} level:="warn" "timeout"
```

这两个查询会检查过去一小时（`_time:1h`）的所有块头，但只会打开包含 stream `{service="payments"}` 或 `{service="gateway"}` 的块。

查询只命中相关服务的块

然后它们在那些块内扫描，按查询中的其他过滤条件找出相关日志。

下图示意「先跳块、再扫描」的两阶段查询：

```
                  磁盘上的 block 集合（按 _time 排序）
   ┌──────────┬──────────┬──────────┬──────────┬──────────┐
   │ block #1 │ block #2 │ block #3 │ block #4 │ block #5 │
   │ gateway  │ checkout │ payments │ payments │ search   │
   └────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┘
        │          │          │          │          │
   查询 {service="payments"}  │          │          │
        │          │          │          │          │
        ▼          ▼          ▼          ▼          ▼
   ① 读块头   命中      跳过      命中      跳过      跳过
        │                     │
        ▼                     ▼
   ② 只扫描命中的块，按 level:="error" "paid" 过滤，返回结果
```

选择 stream field 时，应包含你最常用于过滤日志的字段，例如 `app`、`instance` 或 `namespace`，前提是它们的值不要变化太频繁。这对大多数场景都适用，但也有一些边界情况需要考虑。

#### 问题 1：胖 stream（Fat Stream）

如果我们只把 `service` 作为 stream field，而 `payments` 服务每秒有 1 万条日志，这个单字段选择很快就会暴露第一个弱点。

一小时内 `payments` 服务就有 3600 万条日志，在 1 小时范围内扫描这 3600 万条日志找目标，既耗 CPU 又慢。

来自 `payments` stream 的日志会在数据库块中压过其他 stream：

单一服务 stream 产生大量块

这就是「胖 stream」问题。解决办法是增加更多 stream field 来拆分它。例如把 `pod` 加入 stream field，查询会变成：

```
$ _time:1h {service="payments", pod="payments-6c7df89kx"} level:="error" "paid"
```

现在只有包含 stream `{service="payments", pod="payments-6c7df89kx"}` 的块会被扫描，扫描时间显著减少。

如果你了解自己的服务，还可以选择更多与「操作」相关的字段作为 stream，例如 `feature`：

```
$ _time:1h {service="payments", feature="refund"} level:="error"
```

性能提示

我们在文档中有专门一节指导你如何[排查慢查询](https://docs.victoriametrics.com/victorialogs/logsql/#troubleshooting)。

#### 问题 2：高基数 stream（High Cardinality Stream）

但等一下——为了修复「胖 stream」问题而随意增加字段，可能制造第二个也危险得多的问题：**high cardinality**。

假设你为每个用户在日志 stream 里加上 `user_id` 字段：

```
$ _time:1h {service="payments", user_id="johndoe"} level:="error"
```

`{}` stream 中每一个不同的细粒度值组合都会派生出一个全新的 stream，于是一个繁忙的支付服务每小时处理数百万用户，很快就会爆炸成数百万个微 stream（micro-block）。

要找到 `{service="payments", user_id="johndoe"}` 的日志，它需要遍历那数百万个块头，然后再扫描符合条件的块：

高基数：大量唯一的用户 stream

最坏情况下，每个符合条件的块里只包含每个用户的少量日志。

总结一下，最佳平衡点在两个极端之间：选择那些在单个生产者实例生命周期内保持不变的标识符，同时粒度又足够粗，以免 stream 增长率变得过于不可预测。

下图对比两种极端：

```
  ┌─────────────────────────────┐        ┌─────────────────────────────┐
  │  过粗：胖 stream            │        │  过细：高基数 stream        │
  │  {service="payments"}       │        │  {service,user_id}          │
  ├─────────────────────────────┤        ├─────────────────────────────┤
  │ ███████████████████████████ │        │ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ │
  │ ████ 3600 万条/小时 ███████ │        │ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ │
  │ ███████████████████████████ │        │ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ ▁ │
  ├─────────────────────────────┤        ├─────────────────────────────┤
  │ 块很少但每块巨大            │        │ 块极多且每块极小            │
  │ 扫描慢（CPU 密集）          │        │ 块头遍历慢（IO 密集）       │
  └─────────────────────────────┘        └─────────────────────────────┘
                    ╲                            ╱
                     ╲  最佳点：生命周期内稳定、 ╱
                      ▶ 粒度适中（如 pod、     ◀
                         namespace、feature）
```

#### 问题 3：高基数 field 名（High Cardinality Field Names）

高基数还有第二种更隐蔽的变体：*字段名本身*在**无休止地变化**的工作负载。

问题不在于字段名的数量，因为 VictoriaLogs 能高效处理包含数百个字段的宽事件。真正的问题在于字段名过于易变、且以高速率动态增长。我们在许多用户场景中见到的一个常见模式是：把 user ID、product ID、span ID、trace ID 等放进日志**字段名**里。

考虑一个大型零售平台，它允许每个区域营销团队为每个商品挂上实时性能计数器，并随意命名这些计数器：

```
{
    "_msg": "page viewed",
    "user_id": "u-347912",
    "campaign": "summersizzle",
    "sku_00000001.clicks": 1,
    "sku_00000001.hover_ms": 83,
    "sku_00000002.clicks": 0,
    "sku_00000002.hover_ms": 12,
    ...
    "sku_00100000.clicks": 3,
    "sku_00100000.hover_ms": 57
}
```

这会极大增加数据库中唯一字段名的数量。由于 VictoriaLogs 会为每个字段建索引，这会导致查询和写入性能都很差，因为它在磁盘上的数据存储效率会变低。

建议把日志拆解成这样：

```
{
  "_msg": "perf",
  "user_id": "u-347912",
  "campaign": "summersizzle",
  "sku": "00000001",
  "clicks": 1,
  "hover_ms": 83
}
```

VictoriaLogs 的这些核心概念，比你能在 VictoriaLogs 节点上设置的任何调优 flag 都更重要。拥有良好的 stream 与日志模式，本身就已经是巨大的胜利。

## 写入是如何工作的

### Message

VictoriaLogs 始终要求每条日志都有一个 message 字段（`_msg`）：

```
{
  "_msg": "page viewed",
  "user_id": "u-347912",
  ...
}
```

如果你的日志本身已经有名为 `_msg` 的字段，VictoriaLogs 会自动把它识别为 message 字段。然而，总有一个常见问题会被提出：「为什么我的日志长这样？」

```
{
  "_msg": "missing _msg field; see https://docs.victoriametrics.com/victorialogs/keyconcepts/#message-field",
  "user_id": "u-347912"
}
```

默认情况下，如果你的日志没有 `_msg` 字段，同时你也没有指定哪个字段是 message 字段，VictoriaLogs 就会使用上面片段里看到的默认值。

要在通过 HTTP 请求发送日志时告诉 VictoriaLogs 用哪些字段作为 `_msg`，你可以指定一个 query 参数：

```
POST /insert/jsonline?_msg_field=message,log,text
```

或者用 HTTP header：

```
VL-Msg-Field: message,log,text
```

### Time

VictoriaLogs 期望每条日志都有一个时间戳，称为 `_time` 字段。

默认情况下，VictoriaLogs 会在日志行中查找名为 `_time` 的字段。如果你的日志用其他字段，例如 `@timestamp`、`event_time` 或 `created_at`，你可以告诉 VictoriaLogs 用这些字段作为时间戳。与 `_msg` 类似，你可以通过 query 参数实现：

```
POST /insert/jsonline?_time_field=@timestamp,event_time,created_at
```

或者设置 `VL-Time-Field` HTTP header：

```
VL-Time-Field: @timestamp,event_time,created_at
```

你可以列出多个字段名，VictoriaLogs 会使用它找到的第一个有值的字段。

如果 `_time` 字段缺失，或者等于 0，或者等于 `-`，那么会使用数据写入时间作为日志条目的时间戳。

VictoriaLogs 支持很广泛的时间戳格式。最典型的是 ISO8601 或 RFC3339，例如 `"2023-06-20T15:32:10Z"`，但你也可以使用其他变体，带或不带小数秒、带或不带显式时区。

你也可以提供一个数字（Unix 时间戳），它会根据长度自动判断是秒、毫秒、微秒还是纳秒。值 `1686026893` 被解释为秒，`1686026893735` 被解释为毫秒，以此类推直到完整的纳秒精度。

如果你的时间戳字符串不包含时区，VictoriaLogs 会假定使用服务器的本地时区。

### Stream

与 message 和 time 字段不同，stream field **不会**被自动探测。

如果你发送的日志带有 `_stream` 字段，但没有指定哪些字段是 stream field，VictoriaLogs 会把 `_stream` 当作一个普通字段。要使用 stream field，你必须通过以下两种方式之一显式设置：

通过 query 参数：

```
POST /insert/jsonline?_stream_fields=_stream,app_name,environment
```

或通过 HTTP header：

```
POST /insert/jsonline
VL-Stream-Fields: _stream,app_name,environment
```

如果你跳过这一步，VictoriaLogs 会直接忽略你以为能定义 stream 的那些字段，不会发生任何特殊分组或 stream 索引。它不会抛出任何错误，但这会导致存储效率更低、查询更慢，并错失按应用逻辑结构组织日志的机会。

在实践中，这意味着如果你不指定任何 stream field，你所有的日志都会被视作属于同一个大 stream。

使用其他协议（例如 syslog）时还有第三种方式。

```
// Syslog automatically uses these as stream fields:
streamFields = []string{
    "hostname",
    "app_name",
    "proc_id",
}
```

#### Stream ID 与 Stream Field

每条日志都会自动被赋予两个与 stream 相关的特殊字段：`_stream_id` 和 `_stream`：

- `_stream_id` 是把选定的 stream field 一起哈希后生成的唯一标识符，确保这些字段值相同的所有日志共享同一个 stream ID。该 ID 按 tenant 唯一，并不打算做成人类可读的。
- `_stream` 是一个 label 字符串，以类 Prometheus 的格式表示该 stream，展示定义该 stream 的字段/值对集合。

```
{
  "_stream_id": "0000000000000000c56bebb8b0c9bda967541bf348deb44c",
  "_stream": "{kubernetes.container_name=\"oauth2-proxy\",kubernetes.pod_name=\"vmlogs-single-victoria-logs-single-server-0\",kubernetes.pod_namespace=\"vmlogs\",stream=\"stdout\"}"
  ...
}
```

`_stream` 和 `_stream_id` 被暴露出来，是因为它们为我们提供了一种快速可靠的方式来处理「log stream」——即来自同一逻辑源（一个 `container`、`host`、`function` 等）的所有日志行。

现在你可以用单个过滤器定位精确的来源：

```
_stream_id:0000000000000000c56bebb8b0c9bda967541bf348deb44c
```

而不必重复每一个 label：

```
{kubernetes.container_name="oauth2-proxy",kubernetes.pod_name="vmlogs-single-victoria-logs-single-server-0",kubernetes.pod_namespace="vmlogs",stream="stdout"} error
```

此外，看到显式的 `_stream` 字段，有助于你验证 `_stream_fields=...` 写入设置是否产出了预期的 label，并让你确切知道这条日志属于哪个桶。

#### Stream 是如何确定的

当你告诉 VictoriaLogs 哪些字段构成一个 stream，例如 `_stream_fields=namespace,pod,container`，每条传入的日志行都会被检查这三个名字。

如果该行全部包含它们，它们的值会被组合成 stream label 集合：

```
{namespace="...",pod="...",container="..."}
```

该条目就被存储在这个 stream 下。

如果某条日志到达时没有 `container` 字段，剩余两个仍会被采用，该行被保存到一个看起来像这样的不同 stream：

```
{namespace="...",pod="..."}
```

只带 namespace 的一行则会落到另一个 stream：

```
{namespace="..."}
```

由于每个唯一组合都被视为独立 stream，遗漏字段或允许字段为空会迅速放大你创建的 stream 数量。

简而言之，VictoriaLogs 会悄悄从你提供的列表中丢掉缺失或为空的字段，再用剩下的部分构建 stream。

下图示意同一组 `_stream_fields` 下三种不同的日志行如何分裂成三个 stream：

```
  _stream_fields = namespace, pod, container

  ┌───────────────────────────────┐
  │ {ns=prod, pod=api-0, c=api}   │──▶ stream A {namespace,pod,container}
  └───────────────────────────────┘
  ┌───────────────────────────────┐
  │ {ns=prod, pod=api-0}          │──▶ stream B {namespace,pod}
  └───────────────────────────────┘
  ┌───────────────────────────────┐
  │ {ns=prod}                     │──▶ stream C {namespace}
  └───────────────────────────────┘
        缺失字段被静默丢弃 ⇒ stream 数量被放大
```

### Field

VictoriaLogs 中的普通字段就是日志条目里用户自定义的字段，例如 `level`、`user_id`、`service`，或你发送的任何自定义键。

当一条日志被接收时，VictoriaLogs 只是按到达顺序添加每个字段。这一行随后完全按原样存储，所以如果你有两个同名且值不同的字段，它们**不会**被去重：

```
{
  "level": "info",
  "user_id": "alice",
  "user_id": "bob",
  "_msg": "paid"
}
```

VictoriaLogs 也不会删除空日志。所有日志的修改和丢弃都应由日志采集器或分发器处理。允许每个 VictoriaLogs 实例各自做修改只会带来混乱。换句话说，最好在源头层解决这些问题，而不是在目标（存储）层。

#### 压缩

VictoriaLogs 中的压缩是指减少磁盘上已存储日志数据的物理大小。要衡量日志系统压缩的有效性，看压缩比 metrics。

它比较写入日志的数据量与磁盘上存储的数据量：

```
ratio = vl_uncompressed_data_size_bytes / vl_compressed_data_size_bytes
```

影响压缩效率的最大因素之一是字段的值。值越唯一，压缩比越差。

除这一原则外，VictoriaLogs 对以下几类字段的压缩效率非常高：

1. 单值字段，例如常量。
2. 至多 8 个值的字段，例如 `level`（如 `DEBUG`、`INFO`、`WARN`、`ERROR`）。
3. 数值字段。
4. IPv4 地址/掩码字段（如 `255.255.255.0`）。
5. 时间戳字段，例如 ISO8601、RFC3339 格式的时间戳（如 "2024-01-15T10:30:00Z"）。
6. 时长字段（如 `5s`、`100ms`、`2h30m`）。
7. 数据大小字段（如 `1GB`、`512MB`、`100KB`）。

这就是为什么最好把你那个包含了很多信息的 message 字段：

```
{
  "_msg": "User u123 performed LOGIN action at 2024-01-15T10:30:00Z with status SUCCESS in 50ms from 192.168.1.5, used 10MB"
}
```

拆成：

```
{
  "_msg": "User performed login",
  "user_id": "u123", // constant or low cardinality
  "action": "LOGIN", // ≤ 8 values
  "status": "SUCCESS", // ≤ 8 values
  "timestamp": "2024-01-15T10:30:00Z", // ISO8601 timestamp
  "duration": "50ms", // duration
  "ip": "192.168.1.5", // IPv4 address
  "file_size": "10MB" // file size
}
```

这对数据写入和查询都高效得多。

#### 嵌套字段

对普通字段的一个良好实践是只添加「查询需要」的字段，避免字段过多。Go 中一个常见错误是这样写：

```
log.Info().Any("product", product).String("user_id", userID).Msg("paid")
```

这不是好主意，问题出在 `product` 字段。它通常包含很多不相关的字段，但因为用起来方便，我们仍然这么做，结果把日志大小撑大了：

```
{
  "level": "info",
  "user_id": "alice",
  "product": {
    "id": 123,
    "name": "Super Widget",
    "category": "widgets",
    "attributes": {
      "color": "red",
      "size": "large"
    },
    "price": 2999
  },
  "_msg": "paid"
}
```

想象一下数百个服务、数万个模型、高写入速率的场景。相反，试着有选择地记录：

```
log.Info().
  Any("product_id", product.id).
  Int("price", price).
  String("user_id", userID).
  Msg("paid")
```

尽管只要字段名是有界的，VictoriaLogs 在存储和查询每条数百个字段方面都非常高效，但滥用日志、添加过多字段仍然不是好主意——这会因为看到过多冗余信息而拖慢排查时间。

不过，假设你的使用场景确实需要嵌套结构，并且搜索也需要它，VictoriaLogs 会在幕后把它们摊平：

```
{
  "level": "info",
  "user_id": "alice",
  "product.id": "123",
  "product.name": "Super Widget",
  "product.category": "widgets",
  "product.attributes.color": "red",
  "product.attributes.size": "large",
  "product.price": "2999",
  "_msg": "paid"
}
```

这需要小心处理，因为 VictoriaLogs 中字段名有 128 字节的硬性限制。遇到会超限的嵌套对象时，VictoriaLogs 不会继续摊平，而是把整个嵌套对象转换成 JSON 字符串，并用父级前缀作为字段名。

举个例子：

```
{
  "very.deeply.nested.object.with.many.levels.of.nesting.that.exceeds.the.limit": "value"
}
```

会被转换成

```
{
  "very.deeply.nested.object.with.many.levels.of.nesting.that.exceeds.the": "{\"limit\":\"value\"}"
}
```

这确保没有任何字段名超过配置的最大长度，也不丢失数据——只是把子对象表示成了一个字符串。

## 关于我们

我们是 VictoriaMetrics，一个提供开源、高可扩展且高性价比的监控、日志与追踪解决方案的团队，全球用户信赖我们以降低他们的可观测性成本。查看 [VictoriaMetrics](https://docs.victoriametrics.com/)、[VictoriaLogs](https://docs.victoriametrics.com/victorialogs/)、[VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/) 了解更多。

---

## 总结

**关键结论**

- 如果我们只把 service 作为 stream field，而 payments 服务每秒有 1 万条日志，这个单字段选择很快就会暴露第一个弱点
- 现在只有包含 stream {service="payments", pod="payments-6c7df89kx"} 的块会被扫描，扫描时间显著减少
- VictoriaLogs 会把第一条日志（127.0.0.1 - frank...）变成这样的结构化日志

**行文脉络**

- VictoriaLogs 概念
- 写入是如何工作的
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
