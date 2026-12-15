# 推出（快得惊人！）.NET 原生 TCP 客户端

> 原文标题：Introducing the (blazing fast!) native TCP client for .NET
> 原文链接：https://clickhouse.com/blog/introducing-the-blazing-fast-native-tcp-client-for-net
> 发布日期：2026-10-16
> 原文作者：Alex Soffronow Pagonidis

---

## 核心要点

- `ClickHouse.Driver` 包新增原生 TCP 客户端（实验性），走 native TCP 协议与 Native 列式格式，典型场景比 HTTP 客户端快 **1.5–2 倍**，部分场景 GC 分配下降 **99% 以上**。
- 单条流式查询从 ClickHouse Cloud 读取可达 **110 万行 / 1.15 亿个值每秒**；16 路并发插入达 **87.7 万行每秒**（走 POCO 为 83.2 万）；在中等规格机器上可跑 **3000+ 查询每秒**。
- 读 100 万行 `hits`：HTTP 客户端分配 **1.6 GB**，TCP 列式只分配 **6 MB**。列式层每次读取都是对 socket 缓冲区的一次性批量拷贝，得到 `ReadOnlySpan<T>`。
- 三个性能层级：列（`StreamAsync`/`InsertAsync`，零分配）、POCO（`QueryAsync<T>`/`InsertRowsAsync<T>`，编译映射无装箱）、`object[]`（每行一个数组一个装箱，性能收益基本丢失）。
- **不是 HTTP 客户端的平替**：无 ADO.NET（因而 Dapper/EF Core 不可用）、JSON 只以文本返回、`DateTime` 返回原始数值、块内存是借用的、只支持 .NET 8+。
- 两者同包共存，可按路径混用：分析型读取、批量插入走 TCP；ORM、文件格式、token 认证、重度 JSON 留在 HTTP。

## 导读

ClickHouse 按列存储、按列计算，而官方 .NET 客户端一直只支持 HTTP + RowBinary 这个行式格式，于是每一份结果都要在服务端被拆成行、在客户端被逐值解析一次，插入则反向再来一遍。这篇发布公告介绍新的原生 TCP 客户端：它在线上传 Native 列式块，客户端对定宽列只做一次池化缓冲区的批量读，然后用 `MemoryMarshal` 原地重解释成 `Span<T>`——不解码、不复用中间对象，连 UUID 的字节序重排和 QBit 的位平面转置都用 SIMD 做。文中给了性能数字、内存对比、三层 API 的取舍、迁移清单和明确的「不要用它」的场景，想给 .NET 分析负载提速的人可以按这篇决定是否切换。

## TL;DR {#tldr}

- 我们在 `ClickHouse.Driver` 包里发布了一个新的、实验性的 ClickHouse 客户端。它使用原生 TCP 协议和 Native 列式格式。
- 从零开始为性能打造：尽可能做到零分配、零拷贝和批量操作。典型用例比 HTTP 客户端快 1.5–2 倍，某些场景下 GC 分配减少 99% 以上。
- 对接 ClickHouse Cloud 时，单条流式查询每秒最多读取 110 万行 / 1.15 亿个值。16 路并发插入每秒最多 87.7 万行（走 POCO 为 83.2 万行）。在中等规格硬件上，客户端可以承受每秒 3000 次以上查询。
- 它不是 HTTP 客户端的可直接替换（drop-in replacement）。

## 选择你的路径 {#pick_your_path}

这里内容很多，从两分钟快速上手到 JIT 反汇编都有。从最适合你的地方开始：

- 想立刻试用？→ [快速开始](#user-content-quick_start)
- 为什么要有第二个客户端？→ [为什么用 TCP，它有什么不同？](#user-content-why_tcp_and_how_is_it_different)
- 该不该切换？→ [优缺点](#user-content-pros_and_cons_it_is_not_all_roses_and_rainbows)
- 想看数字？→ [性能](#user-content-performance)
- 想深入技术细节？→ [我们是怎么做的](#user-content-how_we_did_it)
- 想把应用从 HTTP 迁走？→ [从 HTTP 客户端迁移](#user-content-migrating_from_the_http_client)

## 快速开始 {#quick_start}

TCP 客户端随常规的 `ClickHouse.Driver` 包一起，发布在 [NuGet](https://www.nuget.org/packages/ClickHouse.Driver) 上。用 `dotnet add package ClickHouse.Driver` 安装。它是实验性的，所以它的类型会触发编译器警告 `CHTCP0001`。在项目文件里显式确认：

```xml
<PropertyGroup>
  <NoWarn>$(NoWarn);CHTCP0001</NoWarn>
</PropertyGroup>
```

接下来：

- [**TCP 客户端文档**](https://clickhouse.com/docs/integrations/language-clients/csharp/tcp)覆盖配置、类型映射、会话、可观测性，以及完整的 HTTP→TCP 迁移对照表。
- 我们还准备了 30 个[**示例**](https://github.com/ClickHouse/clickhouse-cs/tree/main/examples/Tcp)，展示所有典型用例：读、插入、类型、会话、TLS、可观测性、错误处理等等。

## 为什么用 TCP，它有什么不同？ {#why_tcp_and_how_is_it_different}

### 为什么要一个原生客户端

ClickHouse 按列存储、按列处理数据。到目前为止，官方 .NET 客户端只支持 HTTP + RowBinary，那是一种面向行的格式。这意味着每个结果都要被转换两次：服务端把它的列块变成行流，客户端再一个值一个值地解码这个流。插入则反向经过同样的两步：客户端写行，服务端再把行解析回列。

原生协议把这两次转换都省掉了。它正是 `clickhouse-client` 使用的协议，也是 ClickHouse 服务端做分布式查询时使用的协议。数据以 Native 格式、按列块在两个方向上传输。两端的工作都更少：服务端不必做格式转换，客户端可以对整列做一次批量操作，而不是一次一个值。

原生协议还不只传数据：查询运行期间，服务端会把 progress、profile events、totals 与 extremes，以及（按需的）它自己的日志消息，作为独立的数据包穿插在数据块之间。客户端把它们回传给回调。而且因为协议是有状态的，一个会话就是一个 socket：临时表和 `SET` 语句会留在同一个连接上（因而是同一个副本上），即使隔着负载均衡器也成立。

### 两种协议的区别

核心差异在线上数据的形状。RowBinary 把列交错在一起：每一行是它自己的值首尾相接，然后才是下一行。Native 则把它们分组：一个块里先是所有的 `id`，再是所有的 `name`，再是所有的 `score`，而每一列以它的名字和类型开头。

![](https://clickhouse.com/uploads/fig_reads_acf5c87d54.png)

HTTP 客户端逐值遍历流。TCP 客户端对每个块、每一列只发起一次调用。对定宽类型，这次调用就是一次读进池化缓冲区的批量读取，你拿回的列是一个 `ReadOnlySpan<T>`。一个块通常有几千行，所以这省下的调用次数是巨大的。

复合类型遵循同样的规则。一个 `Array(Float64)` 列先是它所有的行偏移量，然后是一整段连续的所有行的所有元素：

![](https://clickhouse.com/uploads/fig_array_e9f1f67fe6.png)

于是客户端一次性读完整个块的元素，而一行就是两个偏移量之间的切片。这种布局在插入时同样划算：给 `InsertAsync` 传入扁平值加上偏移量（用 `ClickHouseTcpColumn.CreateArray`，或者直接把 `SELECT` 出来的列传进去），每个元素只拷贝一次。锯齿状的 `double[][]` 也可以，代价是每行一次拷贝。

你可以选择保留多少列式特性。TCP 客户端支持三个不同层级：

| 层级 | 读 | 写 | 代价 |
| --- | --- | --- | --- |
| 列 | `StreamAsync`（借用的块） | `InsertAsync` | 没有逐行分配。定宽列按批读写。 |
| POCO | `QueryAsync<T>` | `InsertRowsAsync<T>` | 每行一个对象。映射按列编译，不装箱。 |
| `object[]` | `QueryAsync` | `InsertRowsAsync` | 每行一个数组、每个值一个装箱。插入时把行转置成列。 |

{{< figure src="/images/posts/clickhouse/blog-0583-introducing-the-blazing-fast-native-tcp-client-for-net/01-flow.svg" caption="RowBinary 与 Native 在线上数据排布的差异：行式把每行拼成一条流、客户端逐值解码；列式按列成块、客户端对整列做一次批量读取后原地重解释成 Span 视图。" >}}

## 优缺点：并不全是玫瑰和彩虹 {#pros_and_cons_it_is_not_all_roses_and_rainbows}

原生客户端很快，但它不是一次免费的升级。以下是你得到的和你放弃的。

**你得到的**

- **速度。** 没有解码的列式读取。`StreamAsync` 直接给你块，每一列的 `.Values` 是对 socket 读入缓冲区的一个 span。而列式插入基本上就是一次 memcpy。
- **无需配置的 POCO。** 映射在首次使用时编译，每列一个循环，没有装箱。
- **查询元数据。** 查询运行期间可回调 progress、profile events、服务端日志、totals 与 extremes。
- **能抵达服务端的取消。** 取消会发送一个 Cancel 数据包，服务端因此可以停掉查询。
- **会话。** 一个会话就是一个 socket，所以在负载均衡器后面的临时表、`SET` 和 `SET ROLE` 都能用，不需要 `session_id`。
- **W3C trace context** 传播到 ClickHouse。

**你放弃的**

- **它是实验性的。** 在标记为稳定之前，API 可能变化。
- **JSON 只有文本。** JSON 列以字符串形式到达，由你自己解析；HTTP 会给你 `JsonObject` 或 POCO。服务端那一步字符串序列化相对慢，如果你是 JSON 的重度用户，不要期望高性能。不过我们计划很快实现二进制 JSON 格式的支持。
- **`object[]` 层级丢掉了大部分性能收益。** 每行一个数组、每个值一个装箱，插入时还要行转列——列式格式的全部性能优势都没了。这意味着 ORM（通常用 `object[]` 方式读写对象）不会看到明显的提升。
- **`DateTime` 以数字形式返回。** 列和 `object[]` 行给你原始的 `uint`/`long`，这保持了读取的零拷贝与全精度。用 `ReadAs<DateTimeOffset>` 转换，或者用类型正确的 POCO 属性来自动转换。
- **块是借用的。** 为了避免分配，一个块只在一次循环迭代内有效，之后它的缓冲区会被复用。如果你想在循环外保留块里的任何数据，必须自己拷出来。
- **缺失的功能：**
    - 没有 ADO.NET（因此没有 Dapper 或 Entity Framework Core）。
    - 不支持 CSV、Parquet、JSONEachRow 这类替代格式。
    - 不支持 JWT 认证。
    - 只支持 `{name:Type}` 形式参数（没有无类型的 `@name`）。
- **只支持 .NET 8 或更高版本。**

**那么，选哪个？**

- 分析型读取、批量插入、性能敏感负载：试 TCP。
- ORM、不同文件格式、token 认证、重度 JSON 使用：留在 HTTP。

两者在同一个包里发布，所以可以在各自合适的地方分别使用。

## 性能 {#performance}

我们把两种 TCP 用法（块与 POCO）都和 HTTP 客户端做了基准对比。

- **环境：** 客户端在 AWS m7i.8xlarge 上，服务端是 ClickHouse Cloud（26.4），走真实网络。
- **对照臂：** HTTP 客户端（`QueryAsync<T>` / `InsertBinaryAsync<T>`）、TCP 列式（`StreamAsync` / `InsertAsync`）、TCP POCO（`QueryAsync<T>` / `InsertRowsAsync<T>`）。
- **数据：** `hits` [数据集](https://clickhouse.com/docs/get-started/sample-datasets/anon-web-analytics-metrica)（105 个标量列）的 100 万行读取与 10 万行插入，另一张带 `Array`、`Map`、`Tuple` 列的表，以及一张带单个 `JSON` 列的表。
- **数字：** 每个场景在同一进程内跑 5 次，报告 4 次预热运行的中位数。

![](https://clickhouse.com/uploads/fig_results_v3_143a1c059c.png)

几个显著的点：

**列式读取耗时不到一半**（`hits` 上 0.44×，集合类型上 0.45×），POCO 大约三分之二，这是同等条件对比的数字。

**插入全面更快。** `hits` 插入列式耗时 0.61×，POCO 0.66×。16 路并发插入时，两种方式都是 0.46×。

**JSON 更慢，这符合预期。** 这里性能更差是因为 JSON 必须序列化/反序列化到字符串再回来。

吞吐方面，单条流每秒可以读到 1.15 亿个以上的值。在一台 32 vCPU 的客户端上（取各自最好的一次预热运行）：

|  | TCP 列式，最高 | TCP POCO，最高 | HTTP，最高 |
| --- | --- | --- | --- |
| 单条流式读 `hits`（105 列） | 110 万行/秒 | 76.4 万行/秒 | 48.6 万行/秒 |
| 16 路并发插 `hits` | 87.7 万行/秒 | 83.2 万行/秒 | 40.5 万行/秒 |
| `SELECT 1`，16 个在飞 | 3100 查询/秒 | 3100 查询/秒 | 1800 查询/秒 |

**内存**

最大的改进在内存。读 100 万行 `hits`，HTTP 分配 1.6 GB，TCP 列式分配 6 MB。注意下图的 x 轴是对数刻度。

![](https://clickhouse.com/uploads/fig_alloc_c35731ed89.png)

## 我们是怎么做的 {#how_we_did_it}

三条原则驱动了 TCP 客户端里的每一个决定：

- **零拷贝。** 数据只拷贝一次，从 socket 拷进列自己的缓冲区。那次拷贝之上的一切都是对它的视图。写入方向上，你已经持有的一列从你的数组拷进发送缓冲区只拷贝一次。（默认开启的压缩会多出一次解压和再一次拷贝，细节见下面的「零拷贝做不到的地方」。）
- **零 GC 分配。** 列式层级上，除非绝对必要，每行都不分配任何东西。列的缓冲区从池里来、回到池里去，剩下的只是每块几个小对象。这就是读 100 万行 `hits` 只分配 6 MB 而不是 1.6 GB 的原因。
- **尽可能少的编码与解码。** 对大多数定宽类型，ClickHouse 的线上布局和 .NET 的内存布局是一样的。所以 `Int64` 或 `Float64` 根本不解码。`DateTime` 保持为数字，字符串保持 UTF-8，直到你要求别的形式。

为了实现这些原则，我们大量使用 [`MemoryMarshal`](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.interopservices.memorymarshal?view=net-10.0) 来**原地重解释**而不是**解码**。一个定宽列就是一个池化的 `byte[]`，由一次读取填满。它的 `Values` 属性不做任何转换，只是把字节重新解释为 `T`：

```csharp
// Reading a fixed-width column (error handling trimmed)
// Borrow the needed space from a pool
int byteCount = checked(rowCount * Unsafe.SizeOf<T>());
byte[] rented = ArrayPool<byte>.Shared.Rent(byteCount);

// A single read copies the entire column from the socket
await reader.ReadBytesAsync(rented.AsMemory(0, byteCount), cancellationToken);

// The column is built around that data
return new PrimitiveColumn<T>(columnName, columnType, rented, byteCount, pooled: true);

// PrimitiveColumn<T>: accessing the values as type T by reinterpreting in place
public ReadOnlySpan<T> Values => MemoryMarshal.Cast<byte, T>(buffer.AsSpan(byteOffset, length));
```

这就覆盖了所有整数和浮点类型、`Bool`、原始的 `DateTime` 计数值、.NET 的 `Int128`，以及我们自己的 `Int256`/`UInt256`——后者用 `[StructLayout(LayoutKind.Sequential)]` 声明为四个小端 `ulong`，所以它们的内存布局与线上一致。客户端里没有任何 `unsafe` 代码，项目甚至没有启用它。全部工作由 `Span<T>`、`MemoryMarshal` 和 `ArrayPool<T>` 完成。

**批量读取绕过缓冲区。** 小块读取，比如数据包头和长度，走一个 16 KiB 的缓冲区。列数据不走：`ReadBytesAsync` 先把已经缓冲的部分拷出，然后剩下的列直接从 socket 读进它的池化数组。一个 200 MB 的列需要一个 200 MB 的目标，而不是一个 200 MB 的读取缓冲区。

**视图，而不是值。** 其他类型也保持它们在线上形状。一个 `Nullable` 列就是原始 null map 加一个零拷贝的内层列，所以不会构造 `T?` 数组，除非显式要求。一个 `String` 列是一整块池化数据和偏移量：`GetBytes(row)` 直接给你 UTF-8 字节而不拷贝，.NET string 只在你要求时才创建。`LowCardinality(String)` 每个块只解码每个字典项一次，而不是每行一次。

**写入时同样的技巧反向用。** 由连续数组支撑的列通过 `MemoryMarshal.AsBytes` 一次输出整个切片：

```csharp
if (typed is ISpanColumn<T> contiguous)
{
    writer.WriteBytes(MemoryMarshal.AsBytes(contiguous.Span.Slice(start, length)));
    return;
}
```

复合列的机制相同。把你从 `SELECT` 读出的列直接传给 `InsertAsync`，它的 null map、偏移量或 `LowCardinality` 字典都不必重建就能写出去。

**栈上的短生命周期缓冲区。** 在确实必须编码的地方，比如一个 .NET `string` 要以 UTF-8 写出，短值用 `stackalloc`，只有更长的值才碰池子：

```csharp
int maxBytes = Encoding.UTF8.GetMaxByteCount(value.Length);
if (maxBytes <= 256)
{
    Span<byte> scratch = stackalloc byte[256];
    WriteEncodedString(value, scratch);
}
else
{
    // Rent a buffer from ArrayPool<byte>.Shared, encode, return it.
}
```

**借用内存。** `Block` 背后的缓冲区属于客户端。当你的 `await foreach` 前进到下一轮，它们回到池里，下一个块复用它们。这正是列式层级能做到零分配的原因，也是一个块只在一次迭代内有效的原因。编译器也帮了忙，因为 `ReadOnlySpan<T>` 不能跨 `await` 存活。如果你还是保留了列对象，在循环前进之后去读它会抛异常，而不是悄悄返回另一个块的数据。

**先列后行。** 借用规则必须放在最底层，所以我们先构建零分配的列式 API，然后在它之上加 POCO 和 `object[]` 行。所有权恰好转移两次：从 socket 到块（客户端拥有它），再从块到你的行或对象。

> 💡 **译注**：块「只能活一次循环迭代」不是实现偷懒，而是池化换来的代价。要让 100 万行只分配 6 MB，缓冲区就不可能是每块新申请的，只能反复复用同一批内存；一旦允许你在循环外持有块，下一次迭代就会把数据覆写掉，读出来的内容对不上。用 `ReadOnlySpan<T>` 也是同一个逻辑——它基于 `ref struct`，编译器不允许它跨 `await` 存活，于是这类悬垂引用在编译期就被挡住了。代价是：想留数据就得显式拷贝，这是流式 API 里所有人都要付的一次「显式 memcpy」。

### 无反射、无装箱的 POCO

读写 POCO 时，我们不逐行使用反射。客户端第一次看到某个 POCO 类型搭配某组列时，会为每一列构建表达式树，编译成委托，并缓存这个计划。

读取时，每一列得到一段编译好的循环，在整段行范围内填充一个属性。下面是 `DateTime64` 列映射到 `DateTimeOffset` 属性时，这棵树里包含什么、每一部分来自哪里：

![](https://clickhouse.com/uploads/fig_poco_5802a2a123.png)

值从 span 到属性 setter 全程保持类型，所以没有任何装箱，而且每批行的每列只有一次委托调用，而不是每个值一次。

转换发生在循环内部。当属性类型与列类型不同时，列的 codec 提供一个转换表达式：`DateTime64` 列把原始计数按列的时区转成 `DateTimeOffset`，`Enum8` 转成你的枚举，`Nullable` 列填充一个 `T?`。

插入是镜像。每一列得到一段编译好的循环，把每一行的某个属性读进一个池化的、有类型的缓冲区（`destination[slot] = rows[start + slot].Id`）。对定宽类型，codec 随后一次写出这个缓冲区。

一个注意点：在 NativeAOT 下，表达式树是被解释而不是被编译的，而解释执行的树无法持有 `ReadOnlySpan<T>`。那里计划改为通过列的索引器读取，每个值一次调用。

### SIMD

客户端大部分地方用不上 SIMD。当线上布局与 .NET 内存布局一致时，我们只做一次批量拷贝。只有当两种布局不一致时我们才用向量代码，因为那才是有进一步优化空间的地方。

#### UUID：字节对了，顺序错了

ClickHouse 把 UUID 存成两个小端的 64 位半边。.NET 的 `Guid` 是一个 `int`、两个 `short`，然后顺序排列的八个字节。每个字节都在，只是位置不同：

![](https://clickhouse.com/uploads/fig_uuid_50e2a177f7.png)

带常量控制向量的 `Vector128.Shuffle` 在 x86 上编译成单条 `vpshufb`（Arm64 上是 `TBL`）。读取时，我们把整列直接 shuffle 进池化的 `Guid[]`：

```csharp
ref byte src = ref MemoryMarshal.GetReference(source);
ref byte dst = ref MemoryMarshal.GetReference(destination);
for (int i = 0; i < count; i++)
{
    nuint offset = (nuint)i * UuidSize;
    Vector128.Shuffle(Vector128.LoadUnsafe(ref src, offset), control).StoreUnsafe(ref dst, offset);
}
```

在我们的微基准里，这比逐字节搬运大约快 9 倍，而且不分配任何东西。不支持向量的机器回退到普通的标量循环。

如果你自己要试，有一件事值得知道：在 .NET 8 和 9 上，只有当 JIT 能看出控制向量是常量时，`Shuffle()` 才会变成 `vpshufb`。我们的循环把控制向量作为参数传入，仍然得到了 `vpshufb`，因为 JIT 把它内联进了能看到那个 `static readonly` 字段的调用方。把一个普通参数传进一个没有被内联的方法，你得到的会是一次软件回退调用。.NET 10 对两种情况都做了加速。你可以用 `DOTNET_JitDisasm` 检查自己的代码。

#### QBit：侧着存的向量

ClickHouse 的 `QBit(T, N)` 类型是为了加速近似向量搜索而存在的。它接收 N 个浮点值，按每个比特一个平面来存储（float32 是 32 个平面），最高位在前，这样像 `L2DistanceTransposed(vec, ref, p)` 这样的距离函数可以只读每个元素的前 `p` 个比特，用精度换速度。插入时，客户端必须做这个转置：

![](https://clickhouse.com/uploads/fig_qbit_28d6ab5ed3.png)

一个比特一个比特地做，每个元素要 32 次操作。用 `Vector256`，`ExtractMostSignificantBits` 把 8 个浮点的最高位收进一个字节，正好是一个平面字节，而且已经是线上的比特顺序。把每个 lane 左移一位，下一个比特就浮到最高位：

```csharp
Vector256<uint> lanes = Vector256.LoadUnsafe(ref source, (nuint)(group << 3));
int slot = rowBase + QBitLayout.ByteOfGroup(group, BytesPerRow);
for (int wireIndex = 0; wireIndex < BitWidth; wireIndex++)
{
    scratch[(wireIndex * planeStride) + slot] = (byte)lanes.ExtractMostSignificantBits();
    lanes <<= 1;
}
```

JIT 把这个循环体变成一条 `vmovmskps` 和一条 `vpslld`。它让写入路径在 1024 维时快 11.7 倍，在 768 维时快 16.5 倍。

### 零拷贝做不到的地方

零拷贝是规则，但当线上格式与 .NET 内存布局不一致（或我们必须实例化对象）时，就做不到。

字符串是最大的例子。ClickHouse 发送原始字节（通常是 UTF-8，但可以是任何编码），而 .NET `string` 是 UTF-16，所以你要求的每个字符串都会被解码并分配。如果你能直接处理 UTF-8，`IStringColumn.GetBytes` 直接把原始字节数组给你。字符串也无法一次写出：线上的每个值都有自己的长度前缀，所以客户端逐个写。（`FixedString` 没有前缀，所以它可以一次写出。）

有些类型在被读取时会改变形状。IP 地址变成 `IPAddress` 对象、每行一个，`Date` 变成 `DateOnly`，decimal 变成 `decimal` 或我们自己的 `ClickHouseTcpDecimal`，全部在块到达时完成。而在插入时，`Nullable` 值和 tuple 字段在你的数据里没有连续的一段，所以它们是逐值写入而不是一次拷贝。

## 从 HTTP 客户端迁移 {#migrating_from_the_http_client}

你不必二选一。两个客户端都在 `ClickHouse.Driver` 里发布，所以可以把热路径迁到 TCP，同时把原生客户端还不支持的部分留在 HTTP：ORM、文件格式和 token 认证。清单如下：

**连到原生端口。** 即 9000，使用 `UseTls=true` 时是 9440。服务端设置都是字符串；在连接字符串里给它们加 `set_` 前缀（`set_max_threads=4`）。用依赖注入时，`services.AddClickHouseTcpDataSource(...)` 注册一个池化客户端并分发 `IClickHouseTcpClient`。

**映射方法。** 大多数调用有直接对应项：

| HTTP 客户端 | TCP 客户端 | 说明 |
| --- | --- | --- |
| `ExecuteNonQueryAsync` | `ExecuteAsync` | DDL 查询 |
| `ExecuteScalarAsync` | `ExecuteScalarAsync` | 单个值，第一行第一列 |
| `ExecuteReaderAsync` | `QueryAsync` / `QueryAsync<T>` / `StreamAsync` | 没有直接对应项 |
| `QueryAsync<T>` | `QueryAsync<T>` | POCO 读取 |
| `InsertBinaryAsync` | `InsertRowsAsync<T>`、`InsertRowsAsync` 或 `InsertAsync` | 插入 |
| `PingAsync` | `PingAsync` | 探活 |

**重写参数。** `@name` 占位符变成 `{name:Type}`，值移进 `ClickHouseTcpQueryOptions.Parameters`。给时间值带上时区，例如 `{t:DateTime64(3, 'UTC')}`。

**先从 POCO 开始，再把热循环换成列。** `QueryAsync<T>` 和 `InsertRowsAsync<T>` 最接近你现在用的东西：

```csharp
// HTTP
using var reader = await http.ExecuteReaderAsync("SELECT id, name FROM events");
while (reader.Read())
{
    Console.WriteLine($"{reader.GetFieldValue<ulong>(0)}: {reader.GetString(1)}");
}

// TCP
await foreach (Event e in tcp.QueryAsync<Event>("SELECT id, name FROM events"))
{
    Console.WriteLine($"{e.Id}: {e.Name}");
}
```

跑通之后，把真正重要的循环换成 `StreamAsync` 和 `InsertAsync`。

**最后，检查破坏性的行为变化：**

- `DateTime` 列在列式和 `object[]` 层级上以原始数字返回。POCO 属性会自动转换。
- 每个枚举都要走到结束或 dispose，这样它的连接才会回到池里。
- 提前跳出结果或取消，会关闭该连接而不是复用它。
- `MaxPoolSize`（默认 20）限制同时进行的操作数。
- `ReadTimeout` 衡量的是两次读取之间的静默时间，不是整个查询耗时。
- 没有自动重试。对任何可能重试的插入设置 `DeduplicationToken`。
- 临时表和 `SET` 需要 `OpenSessionAsync`，因为普通调用可能落在池里任意一条连接上。
- JSON 以文本形式到达。

文档里的[迁移指南](https://clickhouse.com/docs/integrations/language-clients/csharp/tcp#migrating-from-http)有完整细节，而 [`Tcp_004_MigratingFromHttp.cs`](https://github.com/ClickHouse/clickhouse-cs/blob/main/examples/Tcp/Core/Tcp_004_MigratingFromHttp.cs) 让两个客户端跑同一张表。

### 下一步

清单第一项是 ADO.NET：在原生协议上的 `DbConnection`，这样 Dapper、EF Core 和 linq2db 也能用。之后是二进制 JSON，让 JSON 列不必再被强制多走一层序列化与反序列化。

我们非常希望听到你的反馈。把这个客户端指向你真实的工作负载，告诉我们哪里坏了、哪里别扭、缺什么。请在 [GitHub issue](https://github.com/ClickHouse/clickhouse-cs/issues) 告诉我们。API 还是实验性的，所以现在正是你的反馈能塑造它的时候。

---

## 立即开始

想看看 ClickHouse 在你的数据上如何工作？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2725-get-started-today-sign-up&utm_blogctaid=2725)

## 总结

- **它解决的是什么问题**：ClickHouse 存列、算列，而 HTTP + RowBinary 强制结果在反序列化时变成行、再在客户端逐值解析。TCP 客户端让 Native 列块从服务端一路保持列状到你的代码里，省掉两端各一次格式转换。
- **数字量级**：典型场景 1.5–2× 提速；单流读取 110 万行/秒、1.15 亿值/秒；16 路插入 87.7 万行/秒；`SELECT 1` 3100 查询/秒；读 100 万行内存分配从 1.6 GB 降到 6 MB。
- **选哪一层**：只读定宽数据、追求极致就 `StreamAsync` + `InsertAsync`；要对象映射用 POCO（编译委托、无反射无装箱）；`object[]` 只适合过渡，它的每行数组 + 装箱会吃掉列式格式带来的收益。
- **什么时候不要用**：需要 ORM（无 ADO.NET）、需要 Parquet/CSV/JSONEachRow、需要 JWT、重度 JSON 查询、或者还在 .NET 6/7 上——这些情况留在 HTTP 客户端。
- **容易踩的坑**：块内存在一轮迭代后即失效，跨迭代保留数据必须自己拷贝；`DateTime` 在列式和 `object[]` 层级返回原始数值；无自动重试，可重试的插入要设 `DeduplicationToken`；临时表与 `SET` 必须走 `OpenSessionAsync`。
- **一句话**：把 `ClickHouse.Driver` 里两条路径看成按场景分工的两种档位，而不是新客户端取代旧客户端。
