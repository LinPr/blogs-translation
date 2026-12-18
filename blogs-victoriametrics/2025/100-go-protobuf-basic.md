# 实用的 Protobuf——从基础到最佳实践

> 原文标题：Practical Protobuf - From Basic to Best Practices
> 原文链接：https://victoriametrics.com/blog/go-protobuf-basic/
> 发布日期：2025-02-27

---


## 核心要点

- proto3：它破坏了 proto2 的不少东西。移除了自定义默认值，让 optional 字段默认变成隐式，扩展了对更多编程语言的支持，等等
- proto2：奠定基础的首个主要版本
- 如果你用 int32 或 int64 去编码 -1，它要占用多达 10 个字节
- 但在 edition 2023 里，这种语法不再被允许
- 在 proto3 中，extensions 被 Any 类型取代，后者允许添加动态数据

## 导读

proto3：它破坏了 proto2 的不少东西。移除了自定义默认值，让 optional 字段默认变成隐式，扩展了对更多编程语言的支持，等等；proto2：奠定基础的首个主要版本；如果你用 int32 或 int64 去编码 -1，它要占用多达 10 个字节。全文分 6 个小节展开。

---

本文是通信协议系列的一部分：

1. [从 net/rpc 到 Go 应用中的 gRPC](https://victoriametrics.com/blog/go-net-rpc/)
2. [HTTP/2 如何工作，以及如何在 Go 中启用它](https://victoriametrics.com/blog/go-http2/)
3. 实用的 Protobuf——从基础到最佳实践（我们在这里）
4. [Protobuf 如何工作——数据编码的艺术](https://victoriametrics.com/blog/go-protobuf/)
5. [Go 中的 gRPC：流式 RPC、Interceptor 与 Metadata](https://victoriametrics.com/blog/go-grpc-basic-streaming-interceptor/)

Protocol Buffers（简称 Protobuf）是 Google 的语言中立数据序列化格式。

你在 `.proto` 文件中按照它的语法规则定义消息结构。之后，Protobuf 就知道如何把这条消息转换成紧凑的二进制格式——事实上，比 JSON 或 XML 小得多。当你需要它回来时，Protobuf 可以把它反序列化为原始消息，并且保持向后兼容（除非你自己把它弄坏了）。

在定义与生成 Protobuf 消息时，有三个主要角色：

从定义到 Go 代码的 Protobuf 工作流

- **主编译器**：首先是 `protoc`。它是 Protobuf 的核心编译器，读取你的 `.proto` 文件并生成 Go、Java、Python、C++ 等各种语言的代码。但 `protoc` 并不天生懂每一种语言，对于某些语言（例如 Go、Dart），你需要特定插件来帮忙。
- **语言特定插件**：这就是 `protoc-gen-go` 或 `protoc-gen-dart` 这类插件的用武之地。它们被 `protoc` 在幕后调用以生成对应语言的代码——所以对 Go 来说你会得到一个 `.pb.go` 文件。其他语言各有套路：JavaScript 可能生成 `*_pb.js`，Python 通常生成 `*_pb2.py`。
- **运行时库**：生成的 Go 代码不能独立工作，它需要运行时库才能运转。这就是 Go Protobuf 库（`google.golang.org/protobuf`）的角色。你的 `.pb.go` 文件会依赖这个库来完成序列化、反序列化以及其间的一切。

下图串起这三段：

```
   person.proto                         编译期                       运行期
  ┌──────────────┐        ┌───────────────────────────┐    ┌──────────────────┐
  │ message      │        │ protoc（主编译器）         │    │ 你的应用         │
  │   Person {   │───────▶│   │                       │    │  ┌────────────┐  │
  │   name = 1   │        │   ├─▶ protoc-gen-go 插件   │    │  │ person.pb.go│ │
  │   id   = 2   │        │   │      └──▶ person.pb.go│───▶│  └─────┬──────┘  │
  │ }            │        └───────────────────────────┘    │        │         │
  └──────────────┘                                          │        ▼         │
                                                            │ google.golang.org│
                                                            │ /protobuf 运行时 │
                                                            └──────────────────┘
```

本文讨论的是如何编写 `.proto` 文件——以及如何带着良好实践来使用它。

> 💡 **译注**：tag 编号（也叫 field number）是 Protobuf 兼容性的真正契约。线格式（wire format）里根本不存在字段名，只有「tag 编号 + 类型 + 值」；因此改名安全、改编号则等于换了一个字段。这也是为什么删字段要用 `reserved` 锁死编号与名字——防止后来者复用编号，导致旧客户端把新数据误解为老字段。

## Message 与 Tag

在 Protobuf 中，message 是定义你在不同系统或服务之间传输数据的结构单元：

```
message Person {
  string name = 1;
  int32 id = 2;
  string email = 3;
}
```

message 内的每个字段都有两个关键部分：**类型**与**tag 编号**。两者共同构成该字段的唯一标识。

tag 编号告诉 Protobuf 在消息中的哪里找到那段数据。有趣的是，字段名——无论是 `name`、`id` 还是别的什么——在大多数情况下并不重要：

Protobuf 字段名可以安全地修改

只要 tag 编号和类型保持不变，即使你改了字段名，两个系统仍能完美通信。

话虽如此，如果你决定从消息中移除某个字段并从 `.proto` 文件中删掉它，有件重要的事要考虑。旧代码可能仍然期望该字段以相同的 tag 编号存在。为避免后续的意外问题，最好把这个 tag 编号（以及可选的字段名）保留起来，防止被误用。

这通过在 message 定义中使用 `reserved` 关键字完成：

```
message Person {
    reserved 2, 3;
    reserved "email", "id";
    string name = 1;
    int32 age = 4;
}
```

如果你不慎复用了保留的 tag 编号，protoc 会在编译时冲你大喊，类似：“Field 'email' uses reserved number 3.”

问题来了！

*“为什么要保留字段名？”*

尽管 Protobuf 主要依赖 tag 编号——而非字段名——但当它与 gRPC 这类把 Protobuf 消息转成 JSON（或其他文本格式）以实现互操作的系统配合时，就有个坑：在这些场景里，字段名确实重要。同时，避免依赖文本序列化本身也是个好习惯。

最后一件事——不要随意乱用 tag 编号。更大的 tag 编号需要更多字节来编码。理想情况下把编号保持在 1 到 15 之间，这样它们能塞进单个字节。

## 类型

### 标量类型

Protobuf 支持多种标量类型。它们看起来可能很相似，尤其在可容纳的数值范围上。但真正的差异在于它们的序列化方式。

先快速拆解一下：

1. `int32`、`int64`、`uint32`、`uint64`：标准整数类型，使用变长编码。值越小占用的字节越少。
2. `fixed32`、`fixed64`、`sfixed32`、`sfixed64`：语义上类似，但序列化方式不同。它们总是占用固定空间——`fixed32` 用 4 字节，`fixed64` 用 8 字节。
3. `sint32`、`sint64`：使用 ZigZag 编码的有符号整数——这种技术通过减少所需字节数来让负数编码更高效。
4. `float`、`double`：标准浮点数。
5. `bool`：以单字节存储，表示 `true` 或 `false`。它使用 varint 编码，与 `int32` 类似。
6. `string`：UTF-8 编码的字符串。
7. `bytes`：字节序列。

在这其中，前三组值得细看——它们在实际使用中的表现可能不那么直观。

以 `int32` 及其亲属为例——它们非常适合小数字。比如数字 `1` 用 `int32` 只占 `1` 字节，而 `fixed32` 无论如何都要占 `4` 字节。但当你开始处理更大的值时，情况就变了。

事实上，大数字用 `int32` 家族可能比直接用 `fixed32` 家族占更多空间：

```
encode_int32(1 << 28) = [128 128 128 128 1]
encode_fixed32(1 << 28) = [0 0 0 16]
```

一旦达到 `2^28`（268,435,456），`int32` 家族就开始使用 5 字节，而 `fixed32` 稳定在 4 字节。所以，如果你要存大数字——比如自 Unix 纪元以来的秒数——`fixed32` 是更好的选择。

`int32` 家族还有另一个重要的缺点：处理负数。

如果你用 `int32` 或 `int64` 去编码 `-1`，它要占用多达 10 个字节。而 `sint32` 借助 ZigZag 编码，处理同样的值只需 1 字节。

```
encode_int32(-1)  = [255 255 255 255 255 255 255 255 255 1]
encode_int64(-1)  = [255 255 255 255 255 255 255 255 255 1]
encode_sint32(-1) = [1]
```

所以，如果你不完全确定数据会覆盖的值域，默认用 `sint32` 家族是更稳妥的选择。

想深入了解编码，你可以读本系列的下一篇：[Protobuf 如何工作——数据编码的艺术](https://victoriametrics.com/blog/go-protobuf/)。

### 枚举

枚举让你定义一组具名值——本质上是给特定数字赋予可读标签的方式：

```
enum Version {
  VERSION_UNSPECIFIED = 0;
  VERSION_PROTO1 = 1;
  VERSION_PROTO2 = 2;
  VERSION_PROTO3 = 3;
  VERSION_EDITION2023 = 4;
}
```

枚举默认从值 0 开始。用一个未指定状态（类似 `VERSION_UNSPECIFIED`）来占用这个 0 是个好主意，它可作为没有设置有效值时的兜底。

在这个思路上，我们来看一个更进阶的例子：

```
enum Version {
  option allow_alias = true;
  reserved 1;
  reserved "VERSION_PROTO1";

  VERSION_UNSPECIFIED = 0;
  VERSION_PROTO2 = 2;
  VERSION_PROTO3 = 3;
  VERSION_EDITION2023 = 4;
  VERSION_LATEST = 4;
}
```

在某些情况下，你可能想让不同的名字共享同一个数值。例子中的 `VERSION_LATEST` 就与 `VERSION_EDITION2023` 共享值 4。这被称为 alias（别名）。

默认情况下 Protobuf 不允许别名，要启用该行为，你需要在枚举定义里设置 `option allow_alias = true;`。

至于序列化，枚举的表现与 `int32` 家族完全一致。也就是说它们不适合负数——所以最好让枚举值保持非负。

问题：

*“反序列化枚举值时，编译器如何知道该用哪个别名？”*

假设你把枚举值 `VERSION_LATEST` 序列化成二进制：

当这段数据被读回、Protobuf 遇到数值 4 时，它会把值赋给**第一个匹配的枚举名**。

在这个例子中，那就是 `VERSION_EDITION2023`。在多数语言里这不成问题，但根据你的使用场景，这一点值得留意。

有意思的是，`reserved` 关键字同样可以用在枚举上，就像在 message 里一样。在 message 中你保留 tag 编号；在枚举中你保留值本身。

上面的枚举定义在 `proto3` 中，可以直接用引号保留名字——例如 `reserved "VERSION_PROTO1";`。但在 edition 2023 里，这种语法不再被允许。你需要改用不带引号的 `reserved VERSION_PROTO1;`。

### Repeated

`repeated` 字段持有同类型的多个值。它的行为类似多数编程语言中的数组或列表，且元素顺序始终被保留。

```
message Person {
  string name = 1;
  repeated string emails = 16;
}
```

这段代码能跑，但不是好实践。我们已经讨论过，使用超出 1 到 15 范围的 tag 编号并不理想，因为更大的 tag 编号占用更多空间。而当它与 `repeated` 字段结合时就更糟了，因为 tag 编号会被写进**每一个元素**。

Repeated 字段为每个元素编码 tag 编号

如果你有几百个 email 的列表，那么 tag 编号 `16` 会被一遍又一遍地重复编码。这可不太高效。

所以如果你有很多字段，最好把 `repeated` 字段移到 message 的靠前位置，尽量使用较小的 tag 编号。

幸运的是，有办法避免这份开销。Packing 让任意 `repeated` 标量类型（`string` 和 `bytes` 除外）在序列化数据中只写一次 tag 编号，无论有多少元素。该特性在 `proto3` 和 `edition 2023` 中默认开启。如果你用的是 `proto2`，需要手动添加 `[packed=true]` 来启用。

当然，上面那个 `repeated string` 无法被 pack，但数字的 `repeated` 数组可以：

Packed 编码只写一次 tag 编号

这在 proto3 和 edition 2023 中默认启用，但在 proto2 中你需要显式加上 `[packed=true]`。

#### Map

map 让你存储键值对——很像多数编程语言中的字典或哈希表：

```
message Person {
  string name = 1;
  map<string, string> emails = 2;
}
```

看起来 map 像是 Protobuf 自己的特殊类型——但事实并非如此。在底层，Protobuf 通过生成一个含 key 与 value 两个字段的 message 来处理 map。

Protobuf 的 map 是一串 repeated 的键值条目

然后，它用一个 `repeated` 字段来存储该 message 的多个条目。

### Oneof

`oneof` 让你在 message 中定义多个字段，但有一条规则：任意时刻这些字段中只能有一个被设置：

```
message Notification {
  string message = 1;

  oneof notification_type {
    string email = 2;
    string sms = 3;
    string push = 4;
  }
}
```

如果你设置了 `email` 字段，`sms` 和 `push` 字段会自动被清空。只能有一个持有值——最后被设置的那个。

序列化时，只有被设置（即持有值）的字段会被包含进输出，`oneof` 中的其他字段会从 wire 格式中省略。

如果由于某种原因，同一个 `oneof` 中的两个字段都被提供了（技术上不该发生），那么序列化数据中最后出现的字段决定解析后消息里的活跃字段。那个字段会“胜出”，成为反序列化后真正持有值的字段。

### google.protobuf.\*

Protobuf 自带一套预定义消息类型，称为 well-known types，全部打包在 `google.protobuf` 下。它们为常见场景而构建，让定义标准消息结构简单许多。例如：

- `google.protobuf.Timestamp`：表示某个具体时间点，精确到纳秒。它以自 Unix 纪元以来的秒数与纳秒数存储时间。
- `google.protobuf.Duration`：表示一段时间跨度——本质上是时长——不与任何日历或时钟绑定。
- `google.protobuf.Int32Value`、`google.protobuf.Int64Value`：以及类似类型，包装 int32、int64、string、bool 等原始值。

在 `proto3` 语法的早期版本中，原始字段不支持 presence（存在性）。这意味着你无法分辨某个字段是真的被设置了，还是仅仅持有默认值（比如整数 `0`）。为绕开这点，开发者常用 wrapper 类型，因为这些 message 类型天然支持 presence 跟踪。

例如在 Go 中，这些 wrapper 表现为指针——所以你可以轻松判断某个字段是 `nil`（未设置）还是确实持有零值。

你可以在官方 [Protocol Buffers Well-Known Types](https://protobuf.dev/reference/protobuf/google.protobuf) 文档中找到所有这些 well-known types。

## 服务

Protocol Buffers（Protobuf）允许你在 `.proto` 文件中定义服务及其方法的结构。

```
service MonitoringService {
  rpc GetMetrics(MetricsRequest) returns (MetricsResponse);
}
```

这定义了一个含单个方法 `GetMetrics` 的服务，它接收 `MetricsRequest` 并返回 `MetricsResponse`。够简单。

不过，要为这些服务定义生成对应的服务端与客户端代码，你需要在编译过程中使用合适的插件。

例如在 Go 中，`protoc` 编译器需要 `--go-grpc_out=.` 标志才能从服务定义生成 gRPC 专用代码。没有这个标志（或对应目标语言的等价插件），你 `.proto` 文件中的服务定义在代码生成阶段不会产出任何与服务相关的代码。

## Extensions 与 Any

设想一下——你在一个大型系统上工作，多个团队贡献不同功能，但大家都依赖同一批核心消息。直接更新这些核心消息会变得很乱。每次改动都有为其他团队引入破坏的风险，而不断修改原始 `.proto` 文件并不现实。

Extensions 让你在不改动原始定义的前提下，为已有 message 添加新字段：

```
// monitoring/metrics.proto
package monitoring;

message MetricData {
  string service_name = 1;
  string metric_name = 2;
  double value = 3;

  extensions 100 to 199;
}
```

这里你有核心的 `MetricData` message 与一些基础字段。同时你也为未来的扩展预留了空间——从 `100` 到 `199` 的字段。

假设另一个团队想为他们的监控事件跟踪错误码与详细日志。与其修改原始 message，他们可以扩展它：

```
// monitoring/extended_metrics.proto
import "monitoring/metrics.proto";

package monitoring.extensions;

extend monitoring.MetricData {
  optional int32 error_code = 100;
  repeated string logs = 101;
}
```

那个团队可以安全地添加新字段，而不干扰其他团队或核心消息结构。一旦这些 tag 编号（`100` 与 `101`）被使用，它们对其他扩展就是禁区了。

不过，为帮助管理哪些编号已被占用，你可以直接在核心 message 中声明它们：

```
message MetricData {
  string service_name = 1;
  string metric_name = 2;
  double value = 3;

  extensions 100 to 199 [
    declaration = {
      number: 100,
      full_name: ".monitoring.extensions.error_code",
      type: "int32"
    },
    declaration = {
      number: 101,
      full_name: ".monitoring.extensions.logs",
      type: "string",
      repeated: true
    }
  ];
}
```

注意 extensions 只在 proto2 和 edition 2023 中受支持。在 proto3 中，extensions 被 `Any` 类型取代，后者允许添加动态数据。

### Any

Protobuf 引入 `Any` 类型来解决与 extensions 相同的问题——但方式简单得多。不需要提前预留字段编号并单独定义 extensions，`Any` 让你把任意 message 直接塞进另一个 message：

```
import "google/protobuf/any.proto";

message MonitoringEvent {
  string event_id = 1;
  string source = 2;
  google.protobuf.Any payload = 3;
}
```

这里的 `payload` 字段可以持有任意 message 类型。这给了各团队定义自己结构的灵活性。例如，假设 metrics 团队想在自己的 `metrics.proto` 中带上自定义 payload：

```
package metrics;

message MetricsPayload {
  string metric_name = 1;
  double value = 2;
}
```

同时，logs 团队可以这样定义他们的 payload：

```
package logs;

message LogPayload {
  string timestamp = 1;
  string message = 2;
}
```

在 Go 中，要使用 Any 类型，你依赖 `google.golang.org/protobuf/types/known/anypb` 包。下面是把 message 包装成 `Any` 类型的方法：

```
func main() {
  metricsPayload, _ := anypb.New(&MetricsPayload{
    MetricName: "test",
    Value:      123,
  })

  p := &MonitoringEvent{
    EventId: "123",
    Source:  "test",
    Payload: metricsPayload,
  }
}
```

之后，当你收到一条 message 需要弄清 payload 里装的是什么，可以用 `MessageIs` 函数检查类型。这有助于确认 payload 是否包含特定 message 类型：

```
metricsPayload2 := &MetricsPayload{}
if p.Payload.MessageIs(metricsPayload2) {
  fmt.Println("It's indeed a MetricsPayload")
}
```

## 版本

到目前为止，Protobuf 有过三个公开版本，各自带来一套变化：

- `proto2`：奠定基础的首个主要版本。
- `proto3`：它破坏了 proto2 的不少东西。移除了自定义默认值，让 optional 字段默认变成隐式，扩展了对更多编程语言的支持，等等。
- `edition 2023`：最新版本，不再在 `.proto` 文件顶部写 `syntax = "proto2"` 或 `syntax = "proto3"`，而是写 `edition = "2023"`。其思路是让这门语言随时间更平滑地演进——不必每加一个新特性就来一次大改。

最新的 edition 2023 在新旧版本之间带来了一种平衡。它重新引入了在 `proto3` 中被丢弃的特性，比如 extensions、显式默认值（`[default = value]`）、清晰的字段 presence 跟踪等。

现在来说说字段 presence——它基本上指的是你 message 中某个字段是否被设置了。一个字段可以处于三种状态之一：

- 赋一个值：它被设置并持有该值。
- 赋一个空值：它仍被设置，但持有零值。
- 什么都不赋：它根本不存在，也不等于默认值。

不同版本的 Protobuf 对此处理不同。在 proto2 中，显式字段 presence 是默认行为。你可以清楚区分未设置的字段（`nil`/`null`）与被设置但为空的字段。

但到了 proto3，事情变了。presence 默认变成隐式——意味着无法区分未设置字段与设置为空值的字段。序列化时，任何零值字段都会被从二进制输出中省略。过了一段时间，`proto3` 引入了 `optional` 关键字来让字段 presence 重新变为显式。

在 edition 2023 中，显式 presence 重新成为默认行为。这让你对字段是否被设置有了更好的控制——但它对生成代码也是一个破坏性变更。

例如，proto3 中一个普通 string 字段就是 string。但在 edition 2023 中，同样的字段在 Go 里会变成 `*string`，这样你能跟踪它是被设置了还是未被触碰。

## 关于我们

如果你想监控服务、跟踪指标并观察一切表现，你也许该看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且省钱的守护你基础设施的方式。

而我们是 Gopher，热衷于研究、实验并分享关于 Go 及其生态的知识。如果你发现任何过时内容或有疑问，别犹豫，联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [VictoriaMetrics 的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及 for-range 的坑](https://victoriametrics.com/blog/go-array/)
- [Go 中的切片：要么长，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go Map 详解：键值对究竟是如何存储的](https://victoriametrics.com/blog/go-map/)
- [Golang Defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring 或 go mod vendor：它是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

- [protobuf](https://victoriametrics.com/blog/tags/protobuf/)
- [go](https://victoriametrics.com/blog/tags/go/)

---

## 总结

**关键结论**

- proto3：它破坏了 proto2 的不少东西。移除了自定义默认值，让 optional 字段默认变成隐式，扩展了对更多编程语言的支持，等等
- proto2：奠定基础的首个主要版本
- 如果你用 int32 或 int64 去编码 -1，它要占用多达 10 个字节

**行文脉络**

- Message 与 Tag
- 类型
- 服务
- Extensions 与 Any
- 版本
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
