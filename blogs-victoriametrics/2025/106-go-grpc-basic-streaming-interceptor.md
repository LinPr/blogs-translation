# Go 中的 gRPC：流式 RPC、Interceptor 与 Metadata

> 原文标题：gRPC in Go: Streaming RPCs, Interceptors, and Metadata
> 原文链接：https://victoriametrics.com/blog/go-grpc-basic-streaming-interceptor/
> 发布日期：2025-03-28

---


## 核心要点

- 在 service 定义中，每个 rpc 方法必须有且仅有 1 个输入参数与 1 个输出参数，两者都包裹在 message 类型中
- 这个例子给流式 RPC 包了一个 5 秒超时
- HTTP/2 如何工作，以及如何在 Go 中启用它
- 1. 决定生成的文件放到哪里
- END_STREAM 是 HTTP/2 表示该流不再发送数据的方式

## 导读

在 service 定义中，每个 rpc 方法必须有且仅有 1 个输入参数与 1 个输出参数，两者都包裹在 message 类型中；这个例子给流式 RPC 包了一个 5 秒超时；HTTP/2 如何工作，以及如何在 Go 中启用它。全文分 6 个小节展开。

---

本文是 gRPC 通信协议系列的一部分：

- [从 net/rpc 到 Go 应用中的 gRPC](https://victoriametrics.com/blog/go-net-rpc/)
- [HTTP/2 如何工作，以及如何在 Go 中启用它](https://victoriametrics.com/blog/go-http2/)
- [实用的 Protobuf：从基础到最佳实践](https://victoriametrics.com/blog/go-protobuf-basic/)
- [Protobuf 如何工作：数据编码的艺术](https://victoriametrics.com/blog/go-protobuf/)
- Go 中的 gRPC：流式 RPC、Interceptor 与 Metadata（我们在这里）

gRPC 是一个高性能 RPC 框架，用 protobuf 做序列化、用 HTTP/2 做传输。相比常见的基于 JSON 的 API，这套组合带来更好的延迟与带宽表现。

更多细节：

基准测试结果见 [Protobuf 如何工作](https://victoriametrics.com/blog/go-protobuf/)

话虽如此，如果网络开销并非真正的痛点，这些性能收益可能并不会带来可感知的差别。在这种情况下，gRPC/protobuf 的真正优势可能来自它基于契约的设计、可维护性与丰富的生态，而非原始速度。

在深入 gRPC 之前，先确保我们对所处位置有正确的心智模型：

`protoc` 代码生成的流程

`protoc` 工具本身只是个 protobuf 编译器——它不会自己生成 Go 代码。相反，它依赖插件来处理特定语言的代码生成。每个插件负责该过程中的不同部分。

在[前面的文章](https://victoriametrics.com/blog/go-protobuf-basic/)中，我们介绍了第一个插件 `protoc-gen-go`。现在轮到第二个：`protoc-gen-go-grpc`。

## 理解 gRPC 命令

我们先从一个简单的服务 `Echo` 开始。它接收任意字符串，返回同样的字符串，但带上前缀 *"Echo: "*。

```
syntax = "proto3";

option go_package = ".;echo";

service Echo {
	rpc EchoMessage (EchoRequest) returns (EchoReply) {}
}

message EchoRequest {
	string message = 1;
}

message EchoReply {
	string message = 1;
}
```

在 `service` 定义中，每个 `rpc` 方法必须有且仅有 1 个输入参数与 1 个输出参数，两者都包裹在 message 类型中。

所以即使我们的输入只是一个普通字符串，也要把它包进一个 message。而如果某个 RPC 方法需要多个输入，它们同样会被打包进单个 message。

那么，如果某个 RPC 方法不需要任何输入呢？通常的做法是使用空 message。gRPC 已经预定义了一个：`google.protobuf.Empty`。

要生成 gRPC 代码，运行这条命令：

```
protoc --go_out=. --go_opt=paths=source_relative \
       --go-grpc_out=. --go-grpc_opt=paths=source_relative \
       echo.proto
```

这条命令实际上做了两件独立的事，各由一个不同的插件处理：

`protoc` 用于 Go 与 gRPC 生成的标志

- `protoc-gen-go` 插件：为 protobuf *message 定义*生成 Go 代码，放在当前目录（`.`）。
- `protoc-gen-go-grpc` 插件：为 gRPC 服务定义生成额外的 Go 代码——包括服务端接口、客户端 stub 以及与 gRPC 服务交互所需的方法。

结果是两个不同的 Go 文件：`echo.pb.go` 与 `echo_grpc.pb.go`。一个处理 protobuf message，另一个处理 gRPC 服务逻辑。

### `paths=source_relative` 选项

现在来说说那个常常让人困惑的部分：`paths=source_relative` 选项。

当你用 Go 插件运行 `protoc` 时，编译器会看你 `.proto` 文件里的这一行：

```
option go_package = ".;echo";
```

该选项遵循特定格式，用分号隔开两部分：

```
option go_package = "full/import/path;packagename";
```

它做两件事：

1. 决定生成的文件放到哪里。
2. 定义生成文件中使用的 Go 包名（`package <packagename>`）。如果省略包名（`;` 之后的部分），protobuf 会自动取路径的最后一段作为包名。

命令中不带任何额外选项时，`protoc` 会把生成文件放到与 import path 匹配的目录里：

```
$ protoc --go_out=. --go-grpc_out=. proto/echo.proto
```

结果是这样：

```
├── full  
│   └── import  
│       └── path  
│           ├── echo.pb.go  
│           └── echo_grpc.pb.go  
└── proto  
    └── echo.proto
```

`protoc` 以 `full/import/path` 为基础、从 `--go_out`（以及 `--go-grpc_out`）指定的位置出发，构建出这个目录结构。

用了 `paths=source_relative`，编译器会跳过这一步，把生成文件直接放在 `.proto` 文件旁边，而不是遵循 `go_package` 中的 import path。

```
├── proto  
│   ├── echo.proto  
│   ├── echo.pb.go  
│   └── echo_grpc.pb.go
```

所以，如果你希望生成的代码使用 `package echo`，有两个选项：

```
// Option 1:
option go_package = ".;echo";  

// Option 2:
option go_package = "whatever/path/you/want/echo";
```

两者都可行，选择取决于你想如何组织代码。

## gRPC 生成的代码

### 实现 gRPC 服务端

gRPC 插件生成的代码是你服务服务端与客户端两侧的基础。但在服务端工作时，真正重要的只有两件事：

- 一个定义服务方法的**接口**。你的实现需要满足这个接口：

```
type EchoServiceServer interface {  
	Echo(context.Context, *EchoRequest) (*EchoResponse, error)  
	mustEmbedUnimplementedEchoServer()  
}
```

- 一个把实现**注册**到 gRPC server 的函数：

```
func RegisterEchoServer(s grpc.ServiceRegistrar, srv EchoServer) {  
	...
	s.RegisterService(&Echo_ServiceDesc, srv)  
}
```

在 Go 中注册 gRPC 服务端

到这里，剩下要做的就是创建一个 `EchoServer` 的实现并把它注册到 gRPC server。

```
type EchoService struct {  
	UnimplementedEchoServer  
}  

func (s *EchoService) EchoMessage(ctx context.Context, req *EchoRequest) (*EchoReply, error) {  
	return &EchoReply{Message: "Echo: " + req.Message}, nil  
}  

func main() {  
	lis, _ := net.Listen("tcp", ":9191")  

	server := grpc.NewServer()  
	RegisterEchoServer(server, &EchoService{})  

	server.Serve(lis)  
}
```

就这样，你现在有了一个能处理 `Echo` 请求的 gRPC 服务端。你甚至可以用 [grpcurl](https://github.com/fullstorydev/grpcurl) 立刻测试它：

```
$ grpcurl -plaintext -d '{"message": "Hello from grpcurl"}' -proto echo.proto localhost:9191 Echo/EchoMessage  

{  
  "message": "Echo: Hello from grpcurl"  
}
```

*有一点要记住——为清晰起见这里省略了错误处理，除非它与 gRPC 本身直接相关。*

### Unimplemented 与 Unsafe

`EchoServer` 接口要求每个实现都包含那个看起来奇怪的 `mustEmbedUnimplementedEchoServer()` 方法。当你在 struct 中嵌入 `UnimplementedEchoServer` 时，这一切会自动完成。

它有一个重要目的：**向前兼容**。

设想 `.proto` 文件中新增了一个方法 `HelloMessage`。如果你的实现里没有它，项目就无法编译。这正是 `UnimplementedEchoServer` 登场的地方——它提供一个返回 `Unimplemented` 错误的默认方法，这样即使你的服务还不支持新方法也能继续工作：

```
func (s *EchoService) HelloMessage(ctx context.Context, req *HelloRequest) (*HelloResponse, error) {  
	return nil, status.Errorf(codes.Unimplemented, "method HelloMessage not implemented")  
}
```

现在，如果有人试图调用 `HelloMessage`，他们会看到：

```
$ grpcurl -plaintext -d '{"message": "Hello from grpcurl"}' -proto echo.proto localhost:9191 Echo/HelloMessage  

ERROR:
  Code: Unimplemented  
  Message: method HelloMessage not implemented
```

由于 struct 嵌入自动完成了接线，它在后台无缝工作。

UnimplementedEchoServer 的实际作用

还有另一种处理方式。不用 `UnimplementedEchoServer`，你可以改用 `UnsafeEchoServer`：

```
type EchoService struct {  
	UnsafeEchoServer  
}
```

这意味着你承担全部责任——如果将来新增了方法，你必须自己定义它。

“Unsafe”并不意味着会导致崩溃或运行时 panic。相反，它引入严格的编译期检查。如果 `.proto` 文件变了而你缺少必需的方法，Go 编译器会在你尝试注册服务时报错，一切停下来直到修好。

> 💡 **译注**：`mustEmbedUnimplementedXxxServer()` 这个「必须嵌入」的方法是刻意设计的编译期陷阱。早期 gRPC-Go 用 `UnsafeXxxServer` 时，proto 新增方法会让旧实现**静默**地继续工作，直到线上真的调用到那个方法才炸；改成强制嵌入 `UnimplementedXxxServer` 后，缺方法在编译期就能被发现，代价是需要多写一个嵌入字段。`UnsafeXxxServer` 保留下来，是给那些明确希望编译期就强制实现全部方法的团队用的。

## Metadata

gRPC 中的 Metadata 就是附加在请求与响应上的额外信息。它不属于 protobuf 定义的消息本身——你可以把它类比成 HTTP header。

问题！

*“为什么不把这些额外数据直接放进 protobuf 消息里？”*

这是关注点分离的问题。消息处理业务逻辑，而 metadata 承载*上下文信息*，帮助处理请求而不改变核心消息结构。举例来说，如果每个请求都需要一个授权 token，你总不想为了包含它而修改每一种消息类型吧。

Metadata 适用于安全 token（JWT）、限流 header、请求追踪与日志标识等场景。

它有两种类型：header 与 trailer。

### Headers

Header 是在请求或响应开始时发送的 metadata。要理解它如何工作，回顾一下 HTTP/2 如何流式传输数据会有帮助：[HTTP/2 如何工作，以及如何在 Go 中启用它](https://victoriametrics.com/blog/go-http2/)

以下是该流程的简化版本：

1. gRPC 流总是以包含伪 header 与自定义 **header** 的 HTTP/2 `HEADERS` 帧开始。
2. 消息载荷随后在一个或多个 `DATA` 帧中发送。
3. 流以另一个 `HEADERS` 帧（带 `END_STREAM` 标志）结束，其中包含响应 **trailer**。

HTTP/2 流中的 gRPC metadata 流动

由于 header 先发出去，它们常用于授权 token、追踪 ID，或服务端在处理请求前需要知道的任何信息。

Metadata 以键值对形式存储，键是大小写不敏感的字符串，值是字符串切片：

```
type Metadata map[string][]string
```

客户端通过请求 context 把 metadata 附加到请求上：

```
func main() {  
	...

	// Prepare metadata  
	md := metadata.Pairs(  
		"authorization", "Bearer my-secret-token",  
	)  
	ctx := metadata.NewOutgoingContext(context.TODO(), md)  

	// Call RPC 
	var header metadata.MD  
	client := NewEchoClient(conn)  
	response, _ := client.EchoMessage(  
		ctx,  
		request,  
		grpc.Header(&header), // Receives headers from the server  
	)  
}
```

*相比 `NewOutgoingContext`，更推荐 `AppendToOutgoingContext`，因为它会把新 metadata 与 context 中已有的 metadata 合并。*

附加之后，metadata 随请求一起传递，并在初始的 `HEADERS` 帧中被转换成 HTTP/2 header。注意，上面例子也展示了客户端如何从服务端接收 header。

在服务端，过程是反过来的：

```
func (s *EchoService) EchoMessage(ctx context.Context, req *EchoRequest) (*EchoReply, error) {  
	// Receive headers from the client
	md, ok := metadata.FromIncomingContext(ctx)  
	if ok {  
		fmt.Printf("headers: %v\n", md)  
	}  

	// Set headers  
    header := metadata.Pairs(  
        "received-at", time.Now().Format(time.RFC3339),  
    )  
    _ = grpc.SetHeader(ctx, header)  

	return &EchoReply{Message: "Echo: " + req.GetMessage()}, nil  
}  

// Output:
// headers: map[:authority:[localhost:9191] authorization:[Bearer my-secret-token]  
// content-type:[application/grpc] user-agent:[grpc-go/1.71.0]]
```

服务端从请求 context 中提取 header，也可以把自己的 metadata 附加到响应上。

多次调用 `grpc.SetHeader` 会把新 header 与已有的合并。这些 header 随后会在响应之前自动在 `HEADERS` 帧中发送。如果显式调用 `grpc.SendHeader()`，所有之前设置的 header 会立即发送，连同你额外提供的那些。

最后一点，metadata 的键是大小写不敏感的。发送前一切都会转成小写。

### Trailers

Trailer 是在主响应完全传输之后发送的 metadata。它们通常用于只有处理结束后才知道的信息——比如校验和、额外的调试细节，或任何不属于主响应体的最后一点数据。

gRPC trailer 如何发送

需要注意的是，trailer 只由服务端发送。客户端不发送它，因为客户端不像服务端那样在结尾包含 `HEADERS` 帧。它们出现在响应完成后最终的 HTTP/2 `HEADERS` 帧里。

设置 trailer 的方式与 header 相同：

```
func (s *EchoService) EchoMessage(ctx context.Context, req *EchoRequest) (*EchoReply, error) {  
	...

    // Set trailers  
	defer func(t time.Time) {  
		_ = grpc.SetTrailer(ctx, metadata.Pairs("response-time", time.Since(t).String()))  
	}(time.Now())  

	return &EchoReply{Message: "Echo: " + req.GetMessage()}, nil  
}
```

Trailer 会在 RPC 完成时自动发送。让它发生的并不是 `defer` 语句——你可以在 handler 的任何位置设置它们。

不过，header 与 trailer 有个小差别。

对 header，gRPC 同时提供 `grpc.SetHeader()` 与 `grpc.SendHeader()`，让你控制发送时机。但对 trailer 只有 `grpc.SetTrailer()`。发送时机由 gRPC 框架决定。

在客户端，接收 trailer 与接收 header 的方式相同：

```
func main() {  
	...

	var trailer metadata.MD  
	client := NewEchoClient(conn)  
	response, _ := client.EchoMessage(  
		ctx,  
		request,  
		grpc.Trailer(&trailer), // Receives trailers  
	)  
}
```

到目前为止一切顺利。Metadata 与 interceptor 配合得非常默契，但在深入那之前，我们先看看流式传输。

## 流式传输（Streaming）

在单次 RPC 调用中发送巨大载荷会拖慢速度并浪费资源。此外，传统 RPC 并非为实时通信或持续更新而构建。

gRPC 用*流式传输*解决这个问题，它让客户端与服务端能在单条连接上发送多条消息。

流式传输有三种类型，全看你把 `stream` 关键字放在哪里。

### 服务端流式

在服务端流式中，客户端发送一个请求，服务端用一串消息而非单个响应作答。

gRPC 中的服务端流式 RPC 流程

要设置服务端流式 RPC，`stream` 关键字放在响应类型前面：

```
rpc EchoServerStreaming(MyRequest) returns (stream MyResponse);
```

客户端发出请求后，逐条读取响应，直到服务端表示发送完毕：

```
func main() {  
	...

	// Call the server streaming RPC  
	request := &EchoRequest{Message: "Hello from client!"}  
	stream, _ := client.EchoServerStreaming(ctx, request)  

	// Receive and process responses  
	for {  
		response, err := stream.Recv()  
		if err == io.EOF {  
			break  
		}  
		if err != nil {  
			log.Fatalf("error while receiving: %v", err)  
		}  

		// Process the response  
		fmt.Printf("Received: %s\n", response.GetMessage())  
	}  

	// Retrieve trailers after the stream closes  
	fmt.Printf("trailers: %v\n", stream.Trailer())  
}
```

客户端发出请求后，载荷已在 `DATA` 帧中，`END_STREAM` 标志立即被设置。

客户端与服务端如何交换流式消息

关于服务端流式（以及双向流式）有一点很重要——`stream.Trailer()` 方法只能在流结束后调用。也就是说要等到 `stream.Recv()` 返回错误，包括 `io.EOF`。

这不只是 gRPC 的规定——它与 HTTP/2 处理 trailer 的方式绑定。gRPC 会等到最后一条消息发送完毕才投递它们。

当服务端发完所有消息，客户端通过收到 `io.EOF` 错误来感知。这并不意味着服务端本身要返回 `io.EOF`，那是 gRPC 替你处理的。

在服务端，请求进来，响应被组装，消息一条条流式返回：

```
func (s *EchoService) EchoServerStreaming(req *EchoRequest, stream Echo_EchoServerStreamingServer) error {  
	msg := req.GetMessage()  

	result := "Echo: " + msg  
	for i := 0; i < len(result); i++ {  
		_ = stream.Send(&EchoReply{Message: string(result[i])})  

		time.Sleep(time.Second)  
	}  

	return nil  
}
```

这个服务端一次返回一个字符，每条消息之间停一秒。反复调用 `stream.Send()` 让流保持打开，直到函数返回。

在处理流式传输时，你可能会注意到 `stream.RecvMsg()` 与 `stream.SendMsg()` 方法。它们是 gRPC 内部机制的一部分。建议避免直接调用它们，坚持使用 `stream.Send()` 与 `stream.Recv()`，因为它们提供类型安全。

显然，关闭流只有两种方式：

- 返回 `nil` 表示成功完成。
- 返回 error，用 `status` 与 `codes` 包中的特定 gRPC 状态码表示失败。

一旦服务端成功完成流，gRPC 会发送带 `END_STREAM` 标志的 HTTP/2 帧，就像客户端那样。`END_STREAM` 是 HTTP/2 表示该流不再发送数据的方式。在客户端，(客户端的)传输层会把它转换为 `io.EOF` 错误。

*不熟悉 HTTP/2？请参阅 [HTTP/2 如何工作，以及如何在 Go 中启用它](https://victoriametrics.com/blog/go-http2/)*

在 gRPC 中处理错误时，有五种常见情况要记住：

1. `fmt.Errorf("something went wrong")` 这类标准错误被映射为 `codes.Unknown`。
2. Context 错误（来自 `context` 包）根据失败原因被映射为 `codes.Canceled` 或 `codes.DeadlineExceeded`。
3. I/O 错误（来自 `io` 包）有特殊处理——`io.EOF` 保持不变，而 `io.ErrUnexpectedEOF` 被映射为 `codes.Internal`。
4. HTTP/2 流错误根据 HTTP/2 错误码映射为对应的 gRPC 错误。[这张表](https://github.com/grpc/grpc-go/blob/75d4a606397d7977b1a91df3e266c06c4e7e0a0b/internal/transport/http_util.go#L51C2-L51C17)展示了确切的映射关系。
5. 实现了 `GRPCStatus()` 方法的错误保持不变。

这些规则不只适用于流式 RPC——在 unary RPC 中它们同样生效。

### 客户端流式

在客户端流式中，客户端通过一条流发送多条消息，然后等待服务端的单个响应。

gRPC 中的客户端流式 RPC 流程

要定义客户端流式 RPC，`stream` 关键字放在请求类型前面：

```
rpc EchoClientStreaming(stream MyRequest) returns (MyResponse);
```

那么，服务端如何知道客户端发送完毕了？

在服务端流式中，服务端通过从 RPC handler 返回 `nil`（或错误）来表示完成。但在客户端流式中，客户端并没有一个显式“结束”请求的函数。

客户端流式有自己的齿轮：客户端侧的 `CloseAndRecv` 与服务端侧的 `SendAndClose`，而不是 `Recv()` 与 `Send()`。

客户端侧看起来是这样：

```
func main() {  
	...

	// Call the client streaming RPC  
	stream, _ := client.EchoClientStreaming(context.TODO())  

	// Send messages to the server  
	for _, msg := range "Hello from client!" {  
		_ = stream.Send(&EchoRequest{Message: string(msg)})  
	}  

	// Close the stream and receive the response  
	reply, _ := stream.CloseAndRecv()  

	// Process the response  
	fmt.Printf("Received: %s\n", reply.GetMessage())  
}
```

调用 `CloseAndRecv()` 会发送一个带 `END_STREAM` 标志的空 `DATA` 帧，告诉服务端客户端已发送完毕。

gRPC 客户端到服务端的流式消息序列

在服务端，从流读取时，`END_STREAM` 标志会被转换为 `io.EOF` 错误。

```
func (s *EchoService) EchoClientStreaming(stream Echo_EchoClientStreamingServer) error {  
	msg := ""  
	for {  
		req, err := stream.Recv()  
		if err == io.EOF {  
			break  
		}  
		if err != nil {  
			return err  
		}  

		msg += req.GetMessage()  
	}  

	return stream.SendAndClose(&EchoReply{Message: "Echo: " + msg})  
}
```

收到所有消息后，服务端用 `SendAndClose()` 响应，在发送最终响应的同时关闭流。

和之前一样，`stream.RecvMsg()` 与 `stream.SendMsg()` 存在，但它们是 gRPC 内部的一部分。坚持使用我们示例中的做法——那才是处理流式 RPC 的推荐方式。

### 双向流式

在双向流式中，客户端与服务端各自独立发送消息。双方都不必等待对方，这使它非常适合实时通信——比如聊天应用、实时更新或长时间运行的任务。

gRPC 中的双向流式 RPC 流程

要设置它，`stream` 关键字同时放在请求与响应类型前面：

```
rpc EchoBidirectionalStreaming(stream MyRequest) returns (stream MyResponse);
```

通常，客户端与服务端都在独立的 goroutine 中处理发送与接收。一个持续发消息，另一个持续调用 `Recv()` 从流中读入数据。

客户端侧稍微冗长一些：

```
func main() {  
	...
	stream, _ := client.EchoBidirectionalStreaming(ctx)  

	// Start a goroutine to receive messages  
	waitc := make(chan struct{})  
	go func() {  
		defer close(waitc)  
		for {  
			resp, err := stream.Recv()  
			if err == io.EOF {  
				break  
			}  
			if err != nil {  
				break // Handle error  
			}  

			fmt.Printf("Received: %s\n", resp.GetMessage())  
		}  
	}()  

	// Send messages  
	for _, msg := range "Hello from client!" {  
		_ = stream.Send(&EchoRequest{Message: string(msg)})  
	}  

	// Signal that we're done sending  
	stream.CloseSend()  

	<-waitc  
}
```

这个例子保持简单，不过接收循环也可以派生出新的 goroutine 来处理到来的消息。这样 `Recv()` 就能持续从流中取数据，而不必等待消息处理完成。

服务端侧：

```
func (s *EchoService) EchoBidirectionalStreaming(stream Echo_EchoBidirectionalStreamingServer) error {  
	for {  
		req, err := stream.Recv()  
		if err == io.EOF {  
			// Client has finished sending  
			return nil  
		}  
		if err != nil {  
			return err  
		}  

		// Process the request and prepare a response  
		res := &EchoReply{  
			Message: "Echo: " + req.GetMessage(),  
		}  

		_ = stream.Send(res)  
	}  
}
```

双向流式就是这样工作的。

问题！

*“服务端收到消息的顺序总是可靠的吗？会不会先处理 'e' 再处理 'H'，并且乱序发送响应？”*

好消息——这不会发生。服务端收到的消息顺序与发送顺序完全一致：'H'、'e'、'l'、'l'、'o'，以此类推。

这由 HTTP/2 协议保证，而 gRPC 用它作为传输层。更多细节见 [HTTP/2 如何工作，以及如何在 Go 中启用它](https://victoriametrics.com/blog/go-http2/)。

不过，这个例子并没有完全释放双向流式的威力。

尽管客户端同时收发消息，流程仍是一种结构化的往返交换——更像是请求-响应，而不是完全独立的事件驱动通信。

真正的优势在于，服务端可以随时推送消息而无需等待客户端请求。这为通知、广播、状态更新这类实时特性打开了大门，同时让连接按需长期保持。

> 💡 **译注**：三种流式的区别只在于「`stream` 关键字加在哪一侧」，但底层语义差别不小：服务端流式本质上仍是「一次请求 → 多次响应」，客户端靠 `Recv()` 返回 `io.EOF` 判断结束；客户端流式则相反，靠 `CloseAndRecv()` / `SendAndClose()` 这对组合来显式收尾——因为客户端没有「返回 nil」这种天然结束信号；双向流式最自由，但也最需要自己管理并发的收发 goroutine 与 `CloseSend()` 时机。所有这些「结束信号」，最终都落到 HTTP/2 的 `END_STREAM` 标志上。

## Interceptor

“middleware” 这个词在 Express.js 或 Gin 这类 Web 框架中很常见，但在 gRPC 中，对应的概念叫 “interceptor”。整体思路相同，不过有一些关键差异。

Interceptor 让你切入 RPC 调用的执行流程，允许你在请求与响应到达业务逻辑之前修改或检查它们。这使它们非常适合认证、日志、监控、限流与错误处理——而无需触碰你的核心实现。

有两个侧（服务端与客户端）和两种模式（unary 与流式），组合出四种 interceptor：

- Unary 服务端 interceptor
- Stream 服务端 interceptor
- Unary 客户端 interceptor
- Stream 客户端 interceptor

每种函数签名略有不同，我们逐一来看。

### Unary Interceptor 示例

**unary 服务端 interceptor** 在服务端拦截 unary RPC：

```
func LoggingUnaryInterceptor(ctx context.Context, req any, info *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (any, error) {  
    start := time.Now()  
    fmt.Printf("Request: method=%s\n", info.FullMethod)  

    // Call the actual RPC method  
    resp, err := handler(ctx, req)  

    fmt.Printf("Response: method=%s duration=%s error=%v\n",  
        info.FullMethod, time.Since(start), err)  

    return resp, err  
}
```

```
grpc.NewServer(  
	grpc.UnaryInterceptor(LoggingUnaryInterceptor),  
)
```

当一个 unary RPC 请求到达时，会发生这些事：

1. 服务端接收请求，识别方法，并反序列化请求消息。
2. 如果注册了 unary interceptor，服务端会在运行真正的 RPC 方法前调用它。
3. interceptor 做预处理（比如日志），然后调用 `handler()` 执行 RPC 方法。
4. `handler()` 返回后，interceptor 做后处理，再发送响应。
5. 最终响应与任何错误被传回客户端。

**unary 客户端 interceptor** 在客户端侧介入 unary（请求-响应）RPC。它可以在把最终结果返回给调用方之前修改请求、检查响应或重试失败的调用：

```
func RetryUnaryInterceptor(ctx context.Context, method string, req, reply any, cc *grpc.ClientConn, invoker grpc.UnaryInvoker, opts ...grpc.CallOption) error {  
    maxRetries := 3  
    for attempt := 0; attempt < maxRetries; attempt++ {  
        err := invoker(ctx, method, req, reply, cc, opts...)  
        if err == nil || !isRetryable(err) {  
            return err  
        }  
        fmt.Printf("Retrying %s, attempt %d after error: %v\n", method, attempt+1, err)  
    }  

    return invoker(ctx, method, req, reply, cc, opts...)  
}  

func isRetryable(err error) bool {  
    code := status.Code(err)  
    return code == codes.Unavailable || code == codes.DeadlineExceeded  
}
```

```
grpc.NewClient(  
	"localhost:50051",  
	grpc.WithUnaryInterceptor(RetryUnaryInterceptor),  
)
```

在 unary 客户端调用中，响应会被直接写入 `reply` 参数。interceptor 的职责是调用 `invoker`，由它填充 `reply` 并返回发生的错误。这个例子在错误为 `Unavailable` 或 `DeadlineExceeded` 时重试失败的请求。

### 流式 Interceptor 示例

现在看 **stream 服务端 interceptor**。它们类似，但作用于流式 RPC。interceptor 的真正威力在结合 metadata 时才显现：

```
func AuthInterceptor(srv any, ss grpc.ServerStream, info *grpc.StreamServerInfo, handler grpc.StreamHandler) error {  
    // Skip authentication for public methods  
    if !info.IsClientStream && strings.HasPrefix(info.FullMethod, "/api.public.") {  
        return handler(srv, ss)  
    }  

    // Require authentication for everything else  
    md, ok := metadata.FromIncomingContext(ss.Context())  
    if !ok || len(md["token"]) == 0 {  
        return status.Errorf(codes.Unauthenticated, "method %s requires authentication", info.FullMethod)  
    }  

    // Proceed with the RPC  
    return handler(srv, ss)  
}
```

这个 interceptor 在决定是否放行请求前先检查请求 metadata。如果请求指向公共 API（`/api.public.*`），它跳过认证。否则，它在 metadata 中查找 `token`，找不到就拒绝请求。

有一点很重要——与 Web 框架中的 middleware 不同，gRPC 中的 interceptor 是全局生效的。这意味着你无法为特定 RPC 方法单独启用认证。通常的做法是检查请求 metadata，动态决定是否需要认证。

接下来是 **stream 客户端 interceptor**，它在客户端开始发送消息之前拦截流式 RPC：

```
func TimeoutStreamInterceptor(ctx context.Context, desc *grpc.StreamDesc, cc *grpc.ClientConn, method string, streamer grpc.Streamer, opts ...grpc.CallOption) (grpc.ClientStream, error) {  
	timeoutCtx, cancel := context.WithTimeout(ctx, 5*time.Second)  
	defer cancel()  

	stream, err := streamer(timeoutCtx, desc, cc, method, opts...)  
	if err != nil {  
		return nil, fmt.Errorf("failed to create %s stream: %w", desc.StreamName, err)  
	}  

	// Return the stream with timeout applied  
	return stream, nil  
}
```

这个例子给流式 RPC 包了一个 5 秒超时。如果流初始化耗时过长，它会立刻失败而不是无限挂起。

### 要点

Interceptor 在 gRPC 中解锁了极大的灵活性。以下是这些例子的要点：

1. **Unary 服务端 interceptor**：interceptor 在 RPC 方法前后运行。你可以在响应到达客户端之前记录日志、修改或替换响应。
2. **Unary 客户端 interceptor**：interceptor 在发送请求前与收到响应后获得控制权。`reply` 对象归客户端所有，所以你必须直接修改它。
3. **Stream 服务端 interceptor**：流归 gRPC 框架所有，但你可以包装 `ServerStream`，在它到达 handler 之前修改 context。
4. **Stream 客户端 interceptor**：interceptor 创建并返回流。你可以包装 `ClientStream` 来拦截 `Send()` 与 `Recv()` 这类操作。

最后两点引出了下一个问题：如何拦截流中的每一条消息？

### 拦截流中的每一条消息

到目前为止，我们讲的 interceptor 只在流创建时介入。但如果你需要拦截该流中发送或接收的每一条消息呢？

对服务端流式，关键在于拦截每次 `stream.SendMsg()` 调用，因为那才是被反复触发的地方。

为此，我们需要包装原始流并覆盖 `SendMsg()`：

```
type wrappedServerStream struct {  
    grpc.ServerStream  
}  

func (w *wrappedServerStream) SendMsg(m interface{}) error {  
    fmt.Printf("Intercepted server Send: %v\n", m)  

    // Call the original Send method  
    return w.ServerStream.SendMsg(m)  
}
```

得益于 Go 的嵌入，这个新方法（`SendMsg`）会遮蔽原有方法，所以每条外发消息都会经过它。

问题！

*“你不是说不要直接使用 `stream.RecvMsg()` 和 `stream.SendMsg()` 吗？”*

是的，但当你拦截 `SendMsg` 时，你是在更低的层次上拦截——那里才是真正的消息序列化与传输发生之处。这是正确的做法，因为所有 `Send()` 调用最终都会经过 `SendMsg()`。

我们只需在 interceptor 中包装流并把它传给 handler：

```
func streamServerInterceptor(srv interface{}, ss grpc.ServerStream, info *grpc.StreamServerInfo, handler grpc.StreamHandler) error {  
    wrappedStream := &wrappedServerStream{  
        ServerStream: ss,  
    }  

    return handler(srv, wrappedStream)  
}
```

在客户端侧思路相同，区别在于我们拦截的是 `RecvMsg()`。这对单次 `stream.Recv()` 调用与最终的 `stream.SendAndClose()` 都有效。方法完全一样：包装流、覆盖方法，并创建一个 interceptor 把它传给 handler。

### Interceptor 链

搭建 gRPC server 时，你常常想要多个 interceptor：

```
server := grpc.NewServer(  
    grpc.UnaryInterceptor(unaryInterceptor1),  
    grpc.StreamInterceptor(streamInterceptor1),  
    grpc.UnaryInterceptor(unaryInterceptor2),  
    grpc.StreamInterceptor(streamInterceptor2),  
)
```

这样不行。gRPC 只允许一个 `UnaryInterceptor` 与一个 `StreamInterceptor`。像这样直接注册多个会导致 panic。

相反，你需要用链式版本：

```
server := grpc.NewServer(  
    grpc.ChainStreamInterceptor(  
        streamInterceptor1,  
        streamInterceptor2,  
    ),  
	grpc.ChainUnaryInterceptor(  
		unaryInterceptor1,  
		unaryInterceptor2,  
	),  
)
```

这里的顺序很重要。链中第一个 interceptor 是最外层，包裹其他所有；最后一个是内层，最靠近实际 handler。

如果你有一条链 `[A, B, C]`，执行顺序是这样的：

```
A starts  
	B starts  
		C starts  
			Handler executes  
		C finishes  
	B finishes  
A finishes
```

如果链中任何一个 interceptor 返回错误，执行会立即停止，错误向上传播回去。

你也可以混用链式与非链式 interceptor：

```
server := grpc.NewServer(  
    grpc.ChainStreamInterceptor(  
        streamInterceptor1,  
        streamInterceptor2,  
    ),  
	grpc.ChainStreamInterceptor(  
		streamInterceptor3,  
	),  
	grpc.StreamInterceptor(streamInterceptor4),  
)
```

现在，你能猜到执行顺序吗？

interceptor 会按这个顺序运行：

```
streamInterceptor4 -> streamInterceptor1 -> streamInterceptor2 -> streamInterceptor3
```

这是因为任何独立的 interceptor（`StreamInterceptor`）先运行，随后才是 `ChainStreamInterceptor` 里的那些，按添加顺序执行。

### 社区 Interceptor：go-grpc-middleware

[go-grpc-middleware](https://github.com/grpc-ecosystem/go-grpc-middleware) 包提供了一整套预构建的 gRPC interceptor，让你不必什么都从头造。

在服务端，它提供用于认证、日志、panic 恢复、限流、请求校验，甚至选择性应用 interceptor 的 interceptor。

- **Auth interceptor**：让你用 `AuthFunc` 定义自定义认证逻辑。
- **Recovery interceptor**：捕获 panic 并将其转为规范的 gRPC 错误。
- **Validator 与 protovalidate interceptor**：根据 protobuf 定义自动校验到来的消息。
- **Rate limit interceptor**：控制请求速率以防过载。
- **Selector interceptor**：只对特定 RPC 方法应用特定 interceptor。

在客户端，你能得到用于重试、超时、日志与指标的 interceptor：

- **Retry interceptor**：根据响应码重试失败的请求。
- **Timeout interceptor**：确保 RPC 调用不会无限挂起。
- **Logging interceptor**：客户端与服务端都可用，支持 zap、logrus、slog 等流行日志库。

在监控方面，`go-grpc-middleware` 与 Prometheus 集成，同时提供客户端与服务端指标。它也能很好地配合 OpenTelemetry 做分布式追踪与更多指标。

以上就是你需要了解的 gRPC 全部内容。辛苦了！

下图串起 interceptor 的两个维度与流中的消息级拦截点：

```
                      客户端                                    服务端
  调用               ┌────────────────────────┐            ┌────────────────────────┐
  ──────────────────▶│ UnaryClientInterceptor │            │                        │
                     │   before: 改 req/ctx   │            │                        │
                     └───────────┬────────────┘            │                        │
                                 ▼                         │                        │
                     ┌────────────────────────┐   HTTP/2   │                        │
                     │ StreamClientInterceptor│───────────▶│                        │
                     │   包装 ClientStream    │            │                        │
                     └───────────┬────────────┘            │                        │
                                 ▼                         ▼                        │
                     ┌────────────────────────┐   ┌────────────────────────┐        │
                     │ 覆盖 RecvMsg()         │   │ StreamServerInterceptor│        │
                     │  ← 每条入站消息都经过  │   │  包装 ServerStream     │        │
                     └────────────────────────┘   └───────────┬────────────┘        │
                                                              ▼                     │
                                                  ┌────────────────────────┐        │
                                                  │ 覆盖 SendMsg()         │        │
                                                  │  → 每条出站消息都经过  │        │
                                                  └───────────┬────────────┘        │
                                                              ▼                     │
                                                  ┌────────────────────────┐        │
                                                  │ UnaryServerInterceptor │        │
                                                  │   after: 改 resp/err   │        │
                                                  └────────────────────────┘        │
```

链式顺序 `[A, B, C]` 是「A 先进入、A 最后退出」的洋葱模型；而独立 `grpc.StreamInterceptor(...)` 注册的那个永远最外层。

## 关于我们

如果你想监控服务、跟踪指标并观察一切表现，你也许该看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且省钱的方式，守护你的基础设施。

而我们是 Gopher，热衷于研究、实验并分享关于 Go 及其生态的知识。如果你发现任何过时内容或有疑问，别犹豫，联系我们。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [VictoriaMetrics 的 Golang 系列](https://victoriametrics.com/categories/go-@-victoriametrics)
- [Go 数组如何工作，以及 for-range 的坑](https://victoriametrics.com/blog/go-array/)
- [Go 中的切片：要么长，要么回家](https://victoriametrics.com/blog/go-slice/)
- [Go Map 详解：键值对究竟是如何存储的](https://victoriametrics.com/blog/go-map/)
- [Golang Defer：从基础到陷阱](https://victoriametrics.com/blog/defer-in-go/)
- [Vendoring 或 go mod vendor：它是什么？](https://victoriametrics.com/blog/vendoring-go-mod-vendor/)

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [http2](https://victoriametrics.com/blog/tags/http2/)
- [grpc](https://victoriametrics.com/blog/tags/grpc/)

---

## 总结

**关键结论**

- 在 service 定义中，每个 rpc 方法必须有且仅有 1 个输入参数与 1 个输出参数，两者都包裹在 message 类型中
- 这个例子给流式 RPC 包了一个 5 秒超时
- HTTP/2 如何工作，以及如何在 Go 中启用它

**行文脉络**

- 理解 gRPC 命令
- gRPC 生成的代码
- Metadata
- 流式传输（Streaming）
- Interceptor
- 关于我们

*（本段由正文结构与核心要点自动整理。）*
