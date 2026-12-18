# Protobuf 如何工作——数据编码的艺术

> 原文标题：How Protobuf Works—The Art of Data Encoding
> 原文链接：https://victoriametrics.com/blog/go-protobuf/
> 发布日期：2025-02-07

---


## 核心要点

- Protobuf 有 5 种 wire type
- 更大的数字需要更多字节——完整的 64 位整数最多 10 个字节
- 用 varint 编码，这意味着需要 5 个字节
- 用 64 位整数则是 10 个字节
- 因此，-1 会被编码成 10 个字节

## 导读

Protobuf 有 5 种 wire type；更大的数字需要更多字节——完整的 64 位整数最多 10 个字节；用 varint 编码，这意味着需要 5 个字节。全文分 4 个小节展开。

---

本文是通信协议系列的一部分：

- [在 Go 应用中从 net/rpc 到 gRPC](https://victoriametrics.com/blog/go-net-rpc/)
- [HTTP/2 如何工作，以及如何在 Go 中启用它](https://victoriametrics.com/blog/go-http2/)
- [实用 Protobuf——从基础到最佳实践](https://victoriametrics.com/blog/go-protobuf-basic/)
- Protobuf 如何工作——数据编码的艺术（就是本篇）
- [Go 中的 gRPC：流式 RPC、拦截器与 metadata](https://victoriametrics.com/blog/go-grpc-basic-streaming-interceptor/)

Protobuf（Protocol Buffers）是一种把数据序列化成紧凑二进制格式的方法。这让数据体积更小、在网络中传输更快，代价是可读性变差。

它的工作方式是在 `.proto` 文件里定义数据结构——这份蓝图规定了有哪些字段、它们的类型、有哪些服务等等。然后，这个文件被用来生成不同编程语言的代码，让程序能够高效地编码与解码数据。

*「相比 JSON，Protobuf 的序列化与反序列化会更慢吗？」*

编译器与实现有很多种，所以这个问题没有唯一的确定答案。不过，我们跑一个简单的 benchmark，对比 Go 里 `google.golang.org/protobuf` 与 `encoding/json`。这虽然不是完全公平的比较，但确实反映了常见的选择。

我们还 benchmark 了另一个兼容 Protobuf 的方案 [easyproto](https://github.com/VictoriaMetrics/easyproto)，它面向高性能与低内存设计，并为此做了一些取舍。

`easyproto` 是一种更简单的方式，用来处理 Protobuf 编码，而不需要 `protoc` 编译器或代码生成。它遵循与 Protobuf（proto3）完全相同的 wire format。

下面的 benchmark 在一台本地机器上运行，使用 Go 1.23.5、[libprotoc 29.2](https://github.com/protocolbuffers/protobuf/releases/tag/v29.2)：

```
Protocol Buffers serialized size: 99 bytes
JSON serialized size: 214 bytes
easyproto serialized size: 99 bytes
JSON content:
{"name":"John Doe","age":30,"email":"john.doe@example.com","phone_numbers":["+1234567890","+0987654321"],"status":"ACTIVE","address":{"street":"123 Main St","city":"New York","country":"USA","postal_code":"10001"}}

Field by field comparison:
goos: darwin
goarch: arm64
BenchmarkProtobufMarshal-14    9051836  133.0 ns/op  112 B/op  1 allocs/op
BenchmarkJSONMarshal-14        4950854  248.8 ns/op  224 B/op  1 allocs/op
BenchmarkProtobufUnmarshal-14  4461856  258.8 ns/op  384 B/op  12 allocs/op
BenchmarkJSONUnmarshal-14      899058    1318 ns/op  560 B/op  18 allocs/op
easyprotoMarshal-14            16046793 74.21 ns/op    0 B/op   0 allocs/op
easyprotoUnmarshal-14          17370272 70.61 ns/op  112 B/op   3 allocs/op
```

不出所料——对同样的数据结构，Protocol Buffers 产出的结果小得多，是 99 字节，而 JSON 是 214 字节。随着数据变大，这个差距只会更明显。

再看序列化：

- `easyproto` 序列化只用 74.21 纳秒，零分配。
- Protobuf（`proto.Marshal`）用 133.0 纳秒，做一次 112 字节的内存分配。
- JSON（`encoding/json`）用 248.8 纳秒，做一次 224 字节的分配。

反序列化的差距更大：

- `easyproto` 反序列化用 70.61 纳秒，做 3 次分配，共用 112 字节。
- Protobuf（`proto.Unmarshal`）用 293.6 纳秒，做 13 次分配，共用 448 字节。
- JSON（`encoding/json`）用 1457 纳秒，做 18 次分配，共用 592 字节。

今天的讨论中，我们会拆解 Proto3 中二进制数据的组织方式，并考察 `protoc` 生成的 struct。

> 💡 **译注**：wire format（线格式）是 Protobuf 的核心抽象——它规定「字节流长什么样」。关键在于：**类型信息不在字节流里，只有 wire type（大致分 5 类）和 field number**。解码方必须靠自己的 `.proto` 定义去还原字段含义。这既带来了极致的紧凑（连类型标签都省了很多），也解释了为什么 Protobuf 强烈依赖 schema、以及为什么「改字段类型但保持 wire type 不变」会导致静默的数据错误。

## 序列化

### 字段键（Tag）编码

要编码一个字段，我们需要两样东西：字段在消息中的位置，以及它的值。我们会用下面这段代码贯穿讲解编码过程：

```
message Person {
  string name = 1;
  int32  id = 2;
  float  height = 3; // in meters
}

p := Person{
  Name:   "Phuong Le",
  Id:     300,
  Height: 1.75,
}
```

首先要弄清的是**每个字段如何被识别**。消息中的每个字段都包含两部分：一个唯一编号和一个类型（字段名本身在这里并不重要）：

- 分配给每个字段的**唯一编号**称为 **tag number**（标签号）。
- **字段类型**决定了所谓的 **wire type**（线类型），它告诉系统值应当如何被编码（以及之后如何解码）。

Protobuf 有 5 种 wire type：

- **Varint (0)**：用于编码整数（`int32`、`int64`、`uint32`、`uint64`、`sint32`、`sint64`）、布尔值（bool）和枚举（`enum`）
- **64-bit (1)**：用于定长 64 位数据类型，例如 `fixed64`、`sfixed64` 和 `double`。
- **Length-delimited (2)**：用于字符串、字节数组、内嵌消息和 packed repeated 字段。
- **Groups (3, 4)**：曾用于 groups，现已废弃。
- **32-bit (5)**：用于定长 32 位数据类型，例如 `fixed32`、`sfixed32` 和 `float`。

这两部分——字段编号与 wire type——被合并成一个单位，称为 **tag**。Protobuf 用这个 tag 来确定消息中引用的是哪个字段。wire type 占用最低有效的 3 位（最右边那几位），字段编号占据其余部分：

```
tag = (field_number << 3) | wire_type
```

这个 tag 号随后会使用一种叫变长编码（variable-length encoding）或 varint 编码的技术来编码。因为示例中的数字足够小，它们按二进制原样编码即可。因此，我们示例中这些字段的 tag 值是：

*Protobuf 如何为消息字段分配 tag*

下图示意 tag 的位布局：

```
   一个字节（8 bit）的 tag
   ┌───────┬───────────────────────────────────────┐
   │ 7 6 5 │ 4 3 2 1 0                             │
   └───┬───┴──────────────────┬────────────────────┘
       │                      │
       │                      └── wire_type（3 bit）
       │                         0=varint 1=64bit 2=len 5=32bit
       └── field_number（左移 3 位后的其余高位）

   示例：name = 1, string(len-delimited=2)
        tag = (1 << 3) | 2 = 8 | 2 = 10   → 0x0A
```

### 值编码

Protobuf 并不对每种值都使用相同的编码。它把它们分成三类：varint、length-delimited 和 fixed-width 编码。

#### wire type 0 的 varint 编码

把 1、2、3 这样的小数字用完整的 4 字节（`int32`）或 8 字节（`int64`）格式存储会很浪费——这些字节大部分都是零。于是 Protobuf 使用 varint 编码，一种字节数随值的大小而调整的技术。数字越小，占的字节越少。

不过有个代价。每个字节的最左位被保留为续位（continuation bit），用来表示数字是否还没结束：

- 如果最高有效位（MSB）是 1，则后面还有字节。
- 如果 MSB 是 0，那就是最后一个字节，数字到此结束。

*Protobuf 对数字 300 的 varint 编码过程*

更大的数字需要更多字节——完整的 64 位整数最多 10 个字节。但在大多数情况下，数字往往较小，所以节省的空间很可观。这让 varint 在值通常落在较低范围时是个好选择。

问题来了：编码一个负数，比如 -1。在 32 位整数里，-1 表示为：

```
11111111111111111111111111111111  // 32 bits
```

用 varint 编码，这意味着需要 5 个字节。用 64 位整数则是 10 个字节：

```
// 32-bit integer varint
11111111 11111111 11111111 11111111 00001111

// 64-bit integer varint
11111111 11111111 11111111 11111111 11111111 
11111111 11111111 11111111 11111111 00000001
```

这是因为 varint 把数字当作无符号数处理，导致负值最终额外占用空间。更糟的是，虽然你的 `int32` 通常只占 4–6 字节，但使用 `-1` 会让它和 `int64` 一样占 10 字节。这是因为 Protobuf 并不知道你的确切类型——它只知道 wire type，而在 wire 层面 `int32` 与 `int64` 没有区别。

`int32` 和 `int64` 使用相同的 wire type，在二进制层面没有区别。因此，`-1` 会被编码成 10 个字节。

为了避免这个问题，Protobuf 对有符号整数（`sint32`、`sint64`）走了另一条路——它使用 zig-zag varint 编码。

顾名思义，它在正负数之间「之」字跳跃：

- 正数 `n` 编码为 `2 * n`。
- 负数 `n` 编码为 `2 * |n| - 1`。

这意味着：

- `-1` 编码为 `1`
- `1` 编码为 `2`
- `-2` 编码为 `3`
- `2` 编码为 `4`

转换之后，数字照常用 varint 编码。这避免了把负数存成大字节值所带来的低效。

下图示意 zig-zag 映射：

```
   原始值    -3   -2   -1    0    1    2    3
             │    │    │    │    │    │    │
             ▼    ▼    ▼    ▼    ▼    ▼    ▼
   zigzag    5    3    1    0    2    4    6
             （小的负数也映射到小的无符号数，varint 只需 1 字节）
```

在 Go 中，你可以用 `google.golang.org/protobuf` 的 `protowire` 包，甚至标准库 `encoding/binary` 来亲自试试。Go 确实同时支持普通 varint 和 zig-zag varint 编码。`encoding/binary` 包提供了两组函数：

- 无符号整数：`binary.PutUvarint` 和 `binary.Uvarint`。
- 有符号整数：`binary.PutVarint` 和 `binary.Varint`。

这里用 `-1` 快速试一下：

```
func main() {
  var num int64 = -1

  fmt.Printf("- Binary representation of %d in varint: ", num)

  buf := make([]byte, binary.MaxVarintLen64)
  binary.PutUvarint(buf, uint64(num))
  for _, b := range buf {
    fmt.Printf("%08b ", b)
  }
  fmt.Println()

  fmt.Printf("- Binary representation of %d in zigzag varint: ", num)
  bufZigzag := make([]byte, 1)
  binary.PutVarint(bufZigzag, num)
  for _, b := range bufZigzag {
    fmt.Printf("%08b ", b)
  }
}
```

输出：

```
- Binary representation of -1 in varint: 11111111 11111111 11111111 
11111111 11111111 11111111 11111111 11111111 11111111 00000001 
- Binary representation of -1 in zigzag varint: 00000001
```

到这里，值为 300 的 `id` 字段可以用 3 个字节完整表示：

*ID 字段的 Protobuf varint 编码*

#### wire type 2 的 length-delimited 编码

length-delimited 编码用于**长度不固定**的数据类型。这包括字符串、字节数组、内嵌消息和 packed repeated 字段。

思路很直接：它把值拆成两部分，先是一个前缀，告诉你后面数据的长度（以字节计），然后是真正的数据。在二进制格式里，它长这样：`<length><data>`。

例如在我们这个例子里，`name` 字段的值是 `"Phuong Le"`，用 UTF-8 编码后是 9 个字节。这意味着编码后的值是：

*字符串字段的 Protobuf length-delimited 编码*

注意，字节长度本身也是用 varint 编码的。

这里我们不讲 UTF-8 编码如何工作，但和 varint 一样，它对多字节字符和续位有自己的处理方式。这就是大致思路。

#### wire type 1、5 的 fixed-width 编码

fixed-width 编码用于大小固定的字段，例如 `fixed32`、`sfixed32`、`fixed64`、`sfixed64` 以及浮点数（`float`、`double`）。这里没什么新东西——这些值以简单方式存储，没有额外的长度前缀或 varint 技巧。

这意味着 height 字段按常规的 IEEE 754 32 位浮点表示来编码：

*float 字段的 Protobuf fixed-width 编码*

现在把一切放在一起，最终编码后的消息长这样：

```
protobuf.encode(person) = [10 9 80 104 117 111 110 103 32 76 101 16 172 2 29 0 0 224 63]
```

最后一点，如果字段带有默认值（`""`、`0`、`false` 等），它根本不会被编码。这和 JSON 里的 `omitempty` 一样。

下图示意这条字节流的分段解读：

```
   10       9        80 104 ... 101   16   172 2    29   0 0 224 63
   │        │        │                │    │        │    │
   │        │        │                │    │        │    └─ height (fixed32, 1.75)
   │        │        │                │    │        └────── tag: field 3, wire 5
   │        │        │                │    └─────────────── 300 的 varint（2 字节）
   │        │        │                └──────────────────── tag: field 2, wire 0
   │        │        └───────────────────────────────────── "Phuong Le" 的 9 个字节
   │        └────────────────────────────────────────────── 长度 9（varint）
   └─────────────────────────────────────────────────────── tag: field 1, wire 2
```

关于 Protobuf 如何编码与解码数据的更多细节，可以参考 [Protobuf 文档](https://protobuf.dev/programming-guides/encoding/)。

#### Repeated 字段

`repeated` 字段里的元素使用我们目前讲过的技术编码。不过整个 `repeated` 字段如何序列化，取决于它的 wire type。

对于包含**原始数值类型**的 `repeated` 字段，Protobuf 使用 packed 模式（在 `proto3` 中默认启用）：

*Protobuf packed repeated 字段*

在 packed 模式下，tag 号在序列化数据中只出现一次。`repeated` 字段中的所有元素共享这一个 tag 号，让编码更紧凑。

对比之下，在 unpacked 模式下，序列化数据里每个元素都会重复 tag 号：

*Protobuf unpacked repeated 字段*

下图对比两种模式：

```
   packed（proto3 默认）
   ┌──────┬────────┬────────┬────────┐
   │ tag  │ elem0  │ elem1  │ elem2  │   tag 只写一次
   └──────┴────────┴────────┴────────┘

   unpacked
   ┌──────┬────────┬──────┬────────┬──────┬────────┐
   │ tag  │ elem0  │ tag  │ elem1  │ tag  │ elem2  │   tag 反复写
   └──────┴────────┴──────┴────────┴──────┴────────┘
```

## 反序列化（在 Go 中）

Protobuf 同时具备向后兼容（更新的系统仍能读旧消息）与向前兼容（旧的系统仍能处理新消息）。

为了看它在实践中如何工作，我们来看看 Go 中的反序列化是怎么发生的。

解码一条消息时，Protobuf 逐字节读取数据。对每个字段，它先读一个 tag，其中包含两样东西。你可能已经从编码部分知道了：

- **wire type**，告诉解码器如何解释接下来的几个字节。
- **field number**，帮解码器在消息定义中找到正确的字段。

如果 field number 与当前消息定义中的某个字段匹配，解码器就按该字段的类型正常处理。然而，当解码器遇到一个不在消息定义中的 field number 时会怎样？

Protobuf 不会失败，而是有内建的方式来处理。它把该字段视为**未知**，并用 wire type 信息判断要忽略多少字节从而跳过它。这些未知字段不会被直接丢弃——它们实际上被存储到消息的一个独立区域中。

这就是为什么你会在 unmarshal 函数里看到一个叫 `DiscardUnknown` 的选项，它让你选择是保留这些未知字段还是彻底丢弃。

*「为什么不直接丢弃未知字段？」*

如果这条消息随后被传给确实能理解这些字段的更新代码，数据还在，就能被正确解释：

```
func main() {
	p := &Person{
		Name:   "Phuong Le",
		Id:    300,
		Height: 1.75,
	}
	bytes, _ := proto.Marshal(p)

	// unmarshal but keep the unknown fields
	p2 := &PersonWithoutHeight{}
	_ = proto.Unmarshal(bytes, p2)

	// unmarshal but discard the unknown fields
	p3 := &PersonWithoutHeight{}
	opts := proto.UnmarshalOptions{DiscardUnknown: true}
	_ = opts.Unmarshal(bytes, p3)

	fmt.Println(proto.Marshal(p2))
	fmt.Println(proto.Marshal(p3))
}
```

即便我们把消息 unmarshal 进了更新的版本 `PersonWithoutHeight`，`Height` 字段也没有丢失。重新编码时，它还在：

```
[10 9 80 104 117 111 110 103 32 76 101 16 172 2 29 0 0 224 63]
[10 9 80 104 117 111 110 103 32 76 101 16 172 2]
```

现在把情况反过来：某个字段存在于当前消息定义中，但收到的消息里没有它。那么该字段就取默认值。这与 Protobuf 编码数据的方式一致：带默认值的字段本来就不会被存储。

那么我们应该从这段讨论中得到什么？

- 字段的顺序不重要。真正重要的是 **tag number**（以及 **wire type**）。
- 为了保持兼容性，不要复用或修改 tag number，也不要改变字段类型。
- 如果你删除了某个字段，保留（reserve）它的 **tag number** 以防未来被复用：`reserved 1, 2, 3;`。

*「如果我把字段类型改了，但保持 wire type 相同呢？」*

即便两种类型使用相同的 wire type，它们也不一定以相同方式解释这些字节。几个例子能让这点清晰起来：

- `int32` 和 `bool` 都使用 varint 编码，但一个非零的 `int32` 值如果被当作布尔读，可能被误读为 true。
- `int32` 和 `uint32` 也都使用 varint 编码，但 `int32` 把字节当作有符号数，`uint32` 当作无符号数。这意味着一个负的 `int32` 若被当作 `uint32` 读，会变成一个巨大的正数。

## .pb.go 文件中的消息

我们来看看 Person struct，感受一下我们讨论的一切如何开始变得熟悉：

```
type Person struct {
	state         protoimpl.MessageState `protogen:"open.v1"`
	Name          string                 `protobuf:"bytes,1,opt,name=name,proto3" json:"name,omitempty"`
	Id            int32                  `protobuf:"varint,2,opt,name=id,proto3" json:"id,omitempty"`
	Height        float32                `protobuf:"fixed32,3,opt,name=height,proto3" json:"height,omitempty"`
	unknownFields protoimpl.UnknownFields
	sizeCache     protoimpl.SizeCache
}
```

每个字段都完全符合我们基于其编码的预期：

- `Name` 使用 bytes 编码（length-delimited），字段编号 1。
- `Id` 使用 varint 编码，字段编号 2。
- `Height` 使用 fixed32 编码，字段编号 3。

然后还有 `unknownFields`，毫不意外，它存储反序列化过程中出现的任何**未知**字段。它就是一个 `[]byte`，保存当前消息定义不认识的那些字段的数据。

当你第一次对一条消息调用 `Marshal()` 时，Protobuf 会计算大小并把它存进 `sizeCache`。之后，如果你在未修改消息的情况下（使用 `UseCachedSize` 选项）再次调用 `Marshal()`，它就直接复用缓存的大小，而不是重新计算一切。

`UseCachedSize` 做什么？

这个选项告诉 Protobuf：「我们之前已经算过这条消息的大小了，直接用缓存的大小，别重新算」。
要让它正确工作，必须满足两件事：之前确实算过大小，且这条消息（以及它的任何子消息）完全没变。如果有一丝疑虑，就别用它——Protobuf 自己会正确计算大小。

缓存消息大小在两种情况下有好处：

1. 对于嵌套在其他消息中的消息字段，Protocol Buffers 需要在写入实际消息内容之前先写一个长度前缀。
2. 提前知道大小，能让 Protocol Buffers 为输出 buffer 精确分配恰好够用的内存。不知道大小的话，它就得不断扩容 buffer。

*「那 `state` 字段呢？」*

每当 Protocol Buffers 需要对你的消息做点什么（比如把它转成字节），它就使用 `state` 字段来弄清该如何处理这条消息。Go 中每条 Protobuf 消息都需要支持**反射**（在运行时内省其结构）。

`state` 字段通过借助 `unsafe` 包，提供了一种无分配的实现方式——这种技术虽然危险，但通过直接操作内存提升了性能。

当你写 `p := Message{}` 时，`state` 字段还不在；它是在你编码或解码时惰性设置和初始化的。因此第一次编码或解码时，可能会有轻微的性能开销。

那么……这也是本文讨论 Protobuf 工作原理的最后一部分。

## 我们是谁

如果你想监控服务、追踪指标、了解一切运行情况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且省钱的方式，帮你盯住基础设施。

而我们是 Gophers，热爱研究、实验并分享 Go 及其生态的知识。如果你发现任何过时内容或有疑问，随时联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上私信我。

相关文章：

- [VictoriaMetrics 的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及 for-range 的陷阱](https://victoriametrics.com/blog/go-array/)
- [Go 中的 Slice：要么长大，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go Map 详解：键值对究竟如何存储](https://victoriametrics.com/blog/go-map/)
- [Golang Defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring 或 go mod vendor：它是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [protobuf](https://victoriametrics.com/blog/tags/protobuf/)
- [rpc](https://victoriametrics.com/blog/tags/rpc/)
- [grpc](https://victoriametrics.com/blog/tags/grpc/)

---

## 总结

**关键结论**

- Protobuf 有 5 种 wire type
- 更大的数字需要更多字节——完整的 64 位整数最多 10 个字节
- 用 varint 编码，这意味着需要 5 个字节

**行文脉络**

- 序列化
- 反序列化（在 Go 中）
- .pb.go 文件中的消息
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
