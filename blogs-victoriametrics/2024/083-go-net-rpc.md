# 从 net/rpc 到 Go 应用中的 gRPC

> 原文标题：From net/rpc to gRPC in Go Applications
> 原文链接：https://victoriametrics.com/blog/go-net-rpc/
> 发布日期：2024-12-20

---


## 核心要点

- 它在 8080 端口监听 TCP 连接，并通过 net/rpc 包提供 Service
- gRPC 使用 HTTP/2 作为底层协议，这让在单条连接上并发发送多个请求变得更容易
- 用 HTTP/1.1 时，浏览器通常会打开多条「电话线」（TCP 连接）来同时处理多个请求，比如抓取网页里的图片、文字、代码
- HTTP/2 改变了这一局面：用一条连接同时发送所有请求，这个聪明的技巧叫做「多路复用」（multiplexing）
- 它使用自己定制的二进制协议，跑在 HTTP 或裸 TCP 之上，没有 HTTP/2 那些高级特性或性能优势

## 导读

它在 8080 端口监听 TCP 连接，并通过 net/rpc 包提供 Service；gRPC 使用 HTTP/2 作为底层协议，这让在单条连接上并发发送多个请求变得更容易；用 HTTP/1.1 时，浏览器通常会打开多条「电话线」（TCP 连接）来同时处理多个请求，比如抓取网页里的图片、文字、代码。全文分 3 个小节展开。

---

本文开启了围绕 gRPC 的一系列通信协议文章：

1. 从 net/rpc 到 Go 应用中的 gRPC（就是本篇）
2. [HTTP/2 如何工作，以及如何在 Go 中启用它](https://victoriametrics.com/blog/go-http2/)
3. [Practical Protobuf——从基础到最佳实践](https://victoriametrics.com/blog/go-protobuf-basic/)
4. [Protobuf 如何工作——数据编码的艺术](https://victoriametrics.com/blog/go-protobuf/)
5. [Go 中的 gRPC：Streaming RPC、Interceptor 与 Metadata](https://victoriametrics.com/blog/go-grpc-basic-streaming-interceptor/)

开篇我们保持简单：先讲 gRPC 与 Protobuf 的基础，然后动手搭一套 RPC 方案（还不是 gRPC，gRPC 只是实现 RPC 的典型方式）。我们会用 Go 内置的 `net/rpc` 包，体会底层到底怎么运转，以及为什么我们需要 gRPC。

> 💡 **译注**：RPC（Remote Procedure Call，远程过程调用）的目标是让你像调用本地函数一样调用远端服务。`net/rpc` 是 Go 标准库里的**老式**实现，使用自定义二进制协议加 `gob` 编码，只对 Go 友好；gRPC 则是 Google 的现代实现，用 HTTP/2 + Protobuf 做传输与编码，天然跨语言、支持流式与多路复用。理解 `net/rpc` 有助于看清 gRPC 到底替你多做了哪些事。

## 什么是 gRPC 与 Protobuf？

简而言之，gRPC（Google Remote Procedure Call）是一种让不同服务之间更快、更高效地通信的方式。代价是，它比常见的 REST 方案要稍微不那么直白。

用 JSON 的 API，你会在 Swagger 之类的文档里定义 API 契约。gRPC 采取了不同的策略：一切从 `.proto` 文件开始——这些文件是服务之间如何通信的蓝图。它们定义了数据类型、字段以及交换消息的规则。从这个文件出发，gRPC 可以为你生成客户端与服务端代码，你不必从头手写。

下图示意单一 schema 如何驱动多语言兼容：

```
                     ┌──────────────────────┐
                     │   user.proto (schema) │
                     │   message / service   │
                     └───────────┬──────────┘
                                 │ protoc 代码生成
        ┌──────────────┬─────────┴─────────┬──────────────┐
        ▼              ▼                   ▼              ▼
   ┌─────────┐   ┌─────────┐        ┌─────────┐    ┌─────────┐
   │   Go    │   │ Python  │        │  Java   │    │   C++   │
   │ client  │   │ client  │        │ client  │    │ client  │
   │ server  │   │ server  │        │ server  │    │ server  │
   └─────────┘   └─────────┘        └─────────┘    └─────────┘
        同一份 schema，各语言生成各自的桩代码，wire 格式一致
```

下面是一个简单 `.proto` 文件的例子。它定义了一个用户服务，以及让各服务用 Protobuf（Protocol Buffers）互相通信的消息：

```
syntax = "proto3";  // Using the latest Protobuf version

package example.app;  // Namespace for generated code

// Import another .proto file
import "google/protobuf/timestamp.proto";

// Enum
enum UserRole {
  USER = 0;
  ADMIN = 1;
  SUPER_ADMIN = 2;
}

// Message for a user
message User {
  int32 id = 1;
  string name = 2;
  optional string email = 3;
  UserRole role = 4;
  google.protobuf.Timestamp created_at = 5;
}

message GetUserRequest {
  int32 user_id = 1;
}

message GetUserResponse {
  User user = 1;
}

// Service definition
service UserService {
  rpc GetUser (GetUserRequest) returns (GetUserResponse);  // Fetch a single user
  rpc CreateUser (User) returns (GetUserResponse);         // Create a new user
}
```

要拆解的东西不少，但别担心——它基本上就是 Protobuf 语法：导入、enum、message、service 和 rpc 这些东西。多看几遍就通了。我们后面还会回到这一节。

gRPC 使用 HTTP/2 作为底层协议，这让在单条连接上并发发送多个请求变得更容易。

*「为什么？」*

用 HTTP/1.1 时，浏览器通常会打开多条「电话线」（TCP 连接）来同时处理多个请求，比如抓取网页里的图片、文字、代码。否则就只能一个接一个地处理。HTTP/2 改变了这一局面：用一条连接同时发送所有请求，这个聪明的技巧叫做「多路复用」（multiplexing）。

下图对比两种连接的差异：

```
  HTTP/1.1：多条连接，队头阻塞                HTTP/2：单连接多路复用
  ─────────────────────────────              ──────────────────────────
  TCP#1 ──▶ req A ──▶ resp A                 ┌──────────────────────────┐
  TCP#2 ──▶ req B ──▶ resp B                 │  TCP (一条连接)           │
  TCP#3 ──▶ req C ──▶ resp C                 │  stream 1: req A / resp A│
  TCP#4 ──▶ req D (等……)                      │  stream 3: req B / resp B│
                                             │  stream 5: req C / resp C│
                                             └──────────────────────────┘
```

而它和你平常的 REST 感觉不同的地方在于：你不再以「端点」的思维思考。

相反，你调用服务端的函数，就像它们是你自己代码的一部分。这正是远程过程调用（RPC）的核心。服务端在幕后把所有重活干完，而对你来说，只不过像调用一个普通函数。

*「好吧，那为什么不干脆所有东西都用 gRPC？」*

这全是权衡。gRPC 带来了速度、一致性和健壮的类型系统，但它没有 JSON API 那样的简单与灵活。

- **用 gRPC**：如果你在意性能、低延迟、实时通信，或者需要跨不同语言（如 Python、Java、C++）良好工作。
- **继续用 REST**：如果你看重简单、易读易写、灵活（比如 API 变更时不必更新客户端），或者你在做浏览器端的东西。

本篇先到这里！我们不会立刻跳进 gRPC、HTTP/2 或 Protobuf，而是从 Go 的 net/rpc 包自底向上，打一个扎实的地基。

## net/rpc

先说一句提醒：`net/rpc` 和 gRPC 并不是一回事。它使用自己定制的二进制协议，跑在 HTTP 或裸 TCP 之上，没有 HTTP/2 那些高级特性或性能优势。但它属于 Go 标准库，因此是演示 RPC 思想的一个简单方式。

别把它复杂化。下面这个例子能让你快速抓住它的用法：

```
// Service is the struct defining the service.
type Service struct{}

// Hello is the method exposed to RPC clients.
func (h *Service) Hello(request string, reply *string) error {
  *reply = "Hello, " + request + "!"
  return nil
}

func main() {
	_ = rpc.Register(new(Service))

	listener, _ := net.Listen("tcp", ":8080")
	defer listener.Close()

	// Accept connections and serve them in separate goroutines.
	for {
		conn, _ := listener.Accept()
		go rpc.ServeConn(conn)
	}
}
```

*为了聚焦重点，这里省略了错误处理。*

这段代码搭起了服务端。它在 8080 端口监听 TCP 连接，并通过 `net/rpc` 包提供 Service。关于服务及其方法，有几点要记住：

- 服务类型必须导出（exported）。
- 方法也必须导出。
- 方法必须恰好有两个参数：第一个是值类型（输入），第二个是指针（输出），服务端通过它把结果写回客户端。
- 方法只能返回一个值，即 error。真正的数据通过第二个参数返回给客户端。

所以，一个合法 RPC 方法的签名长这样：

```
func (t *Type) MethodName(argType Argument, replyType *Reply) error
```

另外，RPC 的本质就是在客户端与服务端之间传递数据，比如函数参数或返回值。要让这件事成立，数据必须被编码成可以在网络上传输的格式，然后在另一端解码。用 net/rpc 时，这种编解码默认通过 `gob` 格式自动完成。

*「`gob` 格式又是什么？」*

`gob` 是 Go 原生的数据序列化方式。它把 Go 数据结构转换成紧凑的二进制格式，方便通过网络发送或存入文件。问题在于它高度以 Go 为中心，所以当客户端和服务端都用 Go 写时非常合适，但一旦混用语言就不太好用。

现在看看如何创建一个客户端来调用 `Service` 的 `Hello` 方法：

```
func main() {
	// Connect to the server at localhost:8080.
	client, _ := rpc.Dial("tcp", "localhost:8080")
	defer client.Close()

	// Make a remote call to the Service.Hello method.
	var reply string
	_ = client.Call("Service.Hello", "World", &reply)

	fmt.Println(reply)
}

// Output:
// Hello, World!
```

下面是逐步发生了什么：

下图示意客户端把方法信息与参数发给服务端的全过程：

```
  client                                        server
    │                                             │
    │──── TCP 三次握手 (SYN/SYN-ACK/ACK) ────────▶│
    │                                             │
    │  构造请求:                                   │
    │   service="Service"                         │
    │   method ="Hello"                           │
    │   args   ="World"                           │
    │   seq    = 0                                │
    │──── gob 编码后的二进制 + seq ───────────────▶│
    │                                             │ 解码 → 查注册表
    │                                             │ → 开 goroutine
    │                                             │   反射调用方法
    │◀─── gob 编码的 result (seq=0) ───────────────│
    │  按 seq 匹配到原请求 → 返回给调用方            │
```

客户端先 dial 服务端。TCP 握手就发生在这里（SYN、SYN-ACK、ACK，你懂的）。这里看到的 `rpc.Dial` 底层其实就是 Go 的 `net.Dial`，没有魔法。

接下来，客户端构造一个请求。请求包含：服务名（`Service`）、方法名（`Hello`）以及传入的参数（`"World"`）。所有内容随后被打包成整齐的二进制格式（用 `gob`）。同时，请求会带上一个序列号（sequence number）——一个从 0 开始、每个请求递增的数字。

*「为什么需要序列号？」*

这是为了让一切井然有序。我们来聊聊这条连接。

客户端连上服务端后，双方建立一条 TCP 连接。这条连接会一直保持打开，直到你显式关闭它，或者出了岔子（比如服务端关闭、网络中断）。你可以在同一条连接上发送多个请求，而不用从头再来。不必每次调用都重新握手。

下图示意每个 RPC 请求都带有唯一 ID，响应可以乱序返回：

```
  client ──seq=0──▶ ┐
  client ──seq=1──▶ ├──▶ 同一条 TCP 连接 ──▶ server
  client ──seq=2──▶ ┘
                                          │

  client ◀──seq=2──── resp ┐              各自处理完就回
         ◀──seq=0──── resp ├──────────────┘
         ◀──seq=1──── resp ┘
     按 seq 归位，与请求一一对应
```

你甚至可以一次发出多个 RPC 请求，一个接一个，或者并行发出。响应可能以任意顺序返回，取决于服务端处理的速度。序列号确保每个响应都能与对应的请求精确匹配。

在服务端，当一个请求到达时，服务端会解码它，弄清楚目标是哪个服务和哪个方法。它会查询自己的服务注册表（还记得我们之前注册了 `Service` 吗），并开一个 goroutine 来处理这次调用。请求、响应以及那个保持同步的序列号，就是这样串起来的。

*「它用了反射吗？我们并没有给服务端显式提供方法，它怎么知道的？」*

是的，反射在这里承担了大量工作。它用在多个阶段：注册服务时弄清楚有哪些方法可用；处理请求时创建正确的参数类型；最后真正调用方法时。这种对反射的大量使用，正是 gRPC 借助预生成代码可以比 `net/rpc` 更高性能的原因之一。

方法执行完毕拿到结果后，服务端用 codec（同样是默认的 `gob`）把结果和可能的错误一起编码，再通过同一条连接发回客户端。

回到客户端，响应到达并被解码。前面提到的序列号确保响应被匹配到正确的请求。对于同步调用（如 `client.Call`），结果或错误直接交还给调用方。如果是异步调用（`client.Go`），结果则通过 channel 返回。

*「好，可 `gob` 只能和 Go 服务通信。如果我想连一个别的语言写的东西呢？」*

好问题。`gob` 确实是 Go 专用的，如果你的整个系统都是 Go，那没问题；但如果需要跨语言通信，就帮不上忙了。幸运的是，`net/rpc` 支持替换 codec，它甚至内置了对基于 JSON 的 codec 的支持：

```
// Server
go rpc.ServeCodec(jsonrpc.NewServerCodec(conn))

// Client
conn, _ := net.Dial("tcp", "localhost:8080")
defer conn.Close()
client := rpc.NewClientWithCodec(jsonrpc.NewClientCodec(conn))
```

我们不再用 `rpc.ServeConn`，而是改用 `rpc.ServeCodec`，这样可以指定自定义 codec。这里的例子是 JSON。这样一来，如果你把请求和响应打日志，可读性会好得多。请求可能长这样：

```
{ "method": "Service.Hello", "params": ["World"], "id": 0 }
```

服务端的响应：

```
{ "id": 0, "result": "Hello, World!", "error": null }
```

如果出错，比如调用一个不存在的方法，你会看到类似这样的内容：

```
{
  "id": 0,
  "result": null,
  "error": "rpc: can't find service Service.HelloFake"
}
```

值得一提的是，`net/rpc` 被认为是「冻结」（frozen）的。这意味着它稳定、能很好地满足基本用途，但已不再积极开发。对于现代应用，gRPC 往往是更好的选择——它提供更多特性，开箱即支持多语言，并带有高级的性能优势。

本篇到此结束！如果你对更常见的 gRPC 用例好奇，我们会在接下来的文章里继续探讨。

## 我们是谁

如果你想监控服务、跟踪指标、了解各项表现，不妨看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**、省成本的方式来守护你的基础设施。

而我们是一群 Gopher，热爱研究、实验和分享关于 Go 及其生态的知识。如果你发现任何过时的内容，或者有问题想问，别客气，随时联系我。可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [VictoriaMetrics 的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及 for-range 的坑](https://victoriametrics.com/blog/go-array/)
- [Go 的切片：要么长，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go map 揭秘：键值对到底是怎么存的](https://victoriametrics.com/blog/go-map/)
- [Go 的 defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring，或者说 go mod vendor：那是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [RPC](https://victoriametrics.com/blog/tags/rpc/)
- [GRPC](https://victoriametrics.com/blog/tags/grpc/)

---

## 总结

**关键结论**

- 它在 8080 端口监听 TCP 连接，并通过 net/rpc 包提供 Service
- gRPC 使用 HTTP/2 作为底层协议，这让在单条连接上并发发送多个请求变得更容易
- 用 HTTP/1.1 时，浏览器通常会打开多条「电话线」（TCP 连接）来同时处理多个请求，比如抓取网页里的图片、文字、代码

**行文脉络**

- 什么是 gRPC 与 Protobuf？
- net/rpc
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
