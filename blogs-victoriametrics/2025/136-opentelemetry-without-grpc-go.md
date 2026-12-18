# 舍弃 gRPC-Go：VictoriaTraces 支持 OTLP/gRPC 背后的故事

> 原文标题：Discarding gRPC-Go: The Story Behind OTLP/gRPC Support in VictoriaTraces
> 原文链接：https://victoriametrics.com/blog/opentelemetry-without-grpc-go/
> 发布日期：2025-10-27

---


## 核心要点

- 只需知道，当前实现也支持 gRPC over HTTP/1.1
- 2. 从发布页面下载最新版本的 protoc
- 问题 2 可能提供更多线索，不过需要先说明：鉴于其独特背景，它只适用于 VictoriaTraces
- 3. 还有没有其他方案，能复用 easyproto 而不引入新依赖包？
- 因此完全可以实现一个 HTTP/2 server，在特定 endpoint 上处理请求

## 导读

先说结果：我们舍弃用 [gRPC-Go](https://github.com/grpc/grpc-go) 来构建 OTLP/gRPC 的 gRPC server 之后，获得了这样的收益：（全文分 4 个小节展开。）

---

- 二进制体积：**-25%**
- CPU 占用：**-36%**

## 背景

在任意被 OpenTelemetry 插桩的应用与 OpenTelemetry（兼容）collector/后端之间交换遥测数据时，OpenTelemetry 协议（OTLP）非常流行。

假设你有一个应用/collector 想把数据导出给另一个 collector，可以把它配置成用以下方式发送：

- OTLP/gRPC exporter
- OTLP/HTTP exporter，其中 protobuf payload 编码为：
  - binary 格式
  - JSON 格式

目前 VictoriaTraces 只暴露了一个 HTTP endpoint，用于接收后两种格式的数据：OTLP/HTTP binary 与 JSON。
但大量应用**只支持通过 OTLP/gRPC 发送数据**，一个典型例子是 [kube-apiserver](https://kubernetes.io/docs/concepts/cluster-administration/system-traces/#kube-apiserver-traces)。
因此覆盖这些场景也很重要。

下图示意 VictoriaTraces 支持的各种 OTLP 接入方式：

```
        被插桩应用 / Collector
        ┌──────────────┐
        │ OTLP/gRPC    │──┐
        │ (4317)       │  │
        ├──────────────┤  │        ┌────────────────────────┐
        │ OTLP/HTTP    │  ├───────▶│ VictoriaTraces         │
        │ binary (4318)│  │        │  vlinsert              │
        ├──────────────┤  │        │  → vlstorage → vlselect│
        │ OTLP/HTTP    │──┘        └────────────────────────┘
        │ JSON   (4318)│
        └──────────────┘
              │
              └─ 本次新增：gRPC 帧在 HTTP/2 server 上自行解析，
                 不引入 gRPC-Go 依赖
```

## 支持 OTLP/gRPC

### 目标

我们的目标是**提供一个 gRPC server**，它可以作为 `TraceService` 并**提供 `Export` 方法**供调用，正如 [OpenTelemetry 的 proto](https://github.com/open-telemetry/opentelemetry-proto/blob/v1.8.0/opentelemetry/proto/collector/trace/v1/trace_service.proto) 所定义的那样。

```
// Service that can be used to push spans between one Application instrumented with
// OpenTelemetry and a collector, or between a collector and a central collector (in this
// case spans are sent/received to/from multiple Applications).
service TraceService {
  rpc Export(ExportTraceServiceRequest) returns (ExportTraceServiceResponse) {}
}
```

是什么让我们考虑不用 gRPC-Go，更具体地说，不用 `protoc` 工具链？

### 问题 1：`protoc` 工具链不够友好

构建 gRPC server 的常见做法是：

- 用 `protoc` 与 `protoc-gen-go` 生成 `.proto` 中定义的**消息**的 `struct`。
- 用 `protoc` 与 `protoc-gen-go-grpc` 生成 `.proto` 中定义的**服务接口**。

但是等等，让我们回顾一下这到底要怎么做。假设我（一个 Protobuf 新手）刚克隆了项目，想往 `.proto` 里添加新的消息/方法：

1. 发现 `protoc` 工具链并不在我的 Ubuntu/MacOS 上。
2. 从[发布页面](https://github.com/protocolbuffers/protobuf/releases)下载最新版本的 `protoc`。
3. 哎呀，如果我想生成 Go 代码，光有 `protoc` 跑不起来。我还需要 `go install protoc-gen-go` 和 `go install protoc-gen-go-grpc`。
4. 都准备好了，那么生成它们的命令和标志是什么？Google 搜 [「gRPC compile Go」](https://grpc.io/docs/languages/go/quickstart/#regenerate-grpc-code)找教程。
5. 终于，我准备好了命令并在本地运行。砰，报依赖错误，因为我的 `.proto` 里有一些 `import`，我必须指定路径。
6. 修好之后重跑命令，成功生成（几千行）Go 代码。

但先别急着欢呼，因为 `protoc` 可能还给你准备了意想不到的「惊喜」。

「为什么新生成的代码和以前的看起来不一样？」

新的看起来是这样：

```
type TracesData struct {
	state protoimpl.MessageState `protogen:"open.v1"`

	ResourceSpans []*ResourceSpans `protobuf:"bytes,1,rep,name=resource_spans,json=resourceSpans,proto3" json:"resource_spans,omitempty"`
	unknownFields protoimpl.UnknownFields
	sizeCache     protoimpl.SizeCache
}
```

而以前的看起来是这样：

```
type TracesData struct {
    ResourceSpans        []*ResourceSpans `protobuf:"bytes,1,opt,name=resource_spans,proto3" json:"resource_spans,omitempty"`
    XXX_NoUnkeyedLiteral struct{}         `json:"-"`
    XXX_unrecognized     []byte           `json:"-"`
    XXX_sizecache        int32            `json:"-"`
}
```

7. Google 搜[原因](https://github.com/golang/protobuf/issues/276)，然后用另一个版本的 `protoc` 工具链把第 2–6 步重做一遍。（有时你甚至需要 `git log` 才能找出这段代码的作者是谁。）

所有这些步骤都说明：编译 protobuf 相关的东西并不像写简单的 HTTP JSON API 那样直截了当。

如果你这样做，它可能变简单：

1. 把命令写进 `Makefile`。
2. 用 [Buf CLI](https://buf.build/product/cli) 编译，摆脱 `protoc` 工具链。

但很多开发者仍然选择 HTTP JSON API。

话虽如此，这还不足以说服我们舍弃 `protoc` 工具链。还有什么？

### 问题 2：已经在用 `easyproto` 而不是 `golang/protobuf`

问题 2 可能提供更多线索，不过需要先说明：鉴于其**独特背景**，它**只适用于 VictoriaTraces**。

在 VictoriaMetrics、VictoriaLogs 和 VictoriaTraces 中，我们使用 `easyproto` 来 marshal 与 unmarshal protobuf 消息。原因写在它的 [`README`](https://github.com/VictoriaMetrics/easyproto) 里：

- `easyproto` **不需要 `protoc` 或 `go generate`**。
- 与传统的 protoc 编译代码不同，`easyproto` **不会增大二进制体积**。
- `easyproto` **允许编写零分配（zero-alloc）代码**。

然而，要增加 OTLP/gRPC 支持，我们需要考虑以下几点：

1. 如果我们直接用 `protoc` 生成的代码构建 gRPC server，应用的**二进制体积**会增加多少？
2. 能否把 `easyproto` 与 gRPC 结合？这样 `protoc` 只需为 gRPC service 生成代码，而不必为 protobuf message 的 `struct` 生成代码。
   - 注意，这仍然需要引入 gRPC 相关包，从而削弱了使用 `easyproto` 的第二个理由（旨在减小二进制体积）。
3. 还有没有其他方案，能复用 `easyproto` 而**不引入新依赖包**？

## 非主流做法：一个 HTTP/2 server

### 原理

gRPC 是使用 HTTP/2 的协议。因此完全可以实现一个 HTTP/2 server，在特定 endpoint 上处理请求。

gRPC 也可以使用 HTTP/3（QUIC）与 HTTP/1.1，不过我们先不深究这些。
只需知道，当前实现也支持 gRPC over HTTP/1.1。
更重要的是，得益于其非常直白的设计，OTLP/gRPC 的 JSON 格式也能非常容易地支持。
但由于 JSON 格式目前只与 OTLP/HTTP 配合使用，我们还没在它上面额外投入精力。

这部分就留给读者自行探索了。

根据 [gRPC over HTTP2](https://grpc.github.io/grpc/core/md_doc__p_r_o_t_o_c_o_l-_h_t_t_p2.html)，数据帧格式如下：

```
// +------------+---------------------------------------------+
// |   1 byte   |                 4 bytes                     |
// +------------+---------------------------------------------+
// | Compressed |               Message Length                |
// |   Flag     |                 (uint32)                    |
// +------------+---------------------------------------------+
// |                                                          |
// |                   Message Data                           |
// |                 (variable length)                        |
// |                                                          |
// +----------------------------------------------------------+
```

而 `TraceService` 中 `Export` 方法的 HTTP endpoint 是：`/opentelemetry.proto.collector.trace.v1.TraceService/Export`。

下面的代码块展示了实现的样子：

```
// Init initializes an HTTP server.
func Init() {
	logger.Infof("starting OTLP gPRC server at :4317...")
	go httpserver.Serve(
		[]string{":4317"},
		OTLPGRPCRequestHandler,
		httpserver.ServeOptions{UseProxyProtocol: nil, DisableBuiltinRoutes: true, EnableHTTP2: true},
	)
}

// OTLPGRPCRequestHandler is the router of gRPC requests.
func OTLPGRPCRequestHandler(r *http.Request, w http.ResponseWriter) bool {
	switch r.URL.Path {
	case `/opentelemetry.proto.collector.trace.v1.TraceService/Export`:
		otlpExportTracesHandler(r, w)
	default:
		grpc.WriteErrorGrpcResponse(w, grpc.StatusCodeUnimplemented, fmt.Sprintf("gRPC method not found: %s", r.URL.Path))
	}
	return true
}

// otlpExportTracesHandler handles OTLP export traces requests.
func otlpExportTracesHandler(r *http.Request, w http.ResponseWriter) {
	// decompression with gzip
    ...

    // verify headers (5 bytes), and unmarshalling the rest bytes with easyproto
    ...

    // presisting data, and more
    ...

	writeExportTraceServiceResponse()
}
```

完整代码可以在 [VictoriaTraces #59](https://github.com/VictoriaMetrics/VictoriaTraces/pull/59) 中找到。

下图示意一次 OTLP/gRPC 请求在这条自建路径上的处理流程：

```
  OTLP/gRPC client
        │  HTTP/2 POST /opentelemetry.proto.collector.trace.v1.TraceService/Export
        ▼
  ┌──────────────────────────────────────────────────┐
  │ httpserver（EnableHTTP2: true）                  │
  │   │                                              │
  │   ├─▶ 路由：URL.Path 匹配 TraceService/Export    │
  │   │                                              │
  │   ▼                                              │
  │ gzip 解压                                        │
  │   │                                              │
  │   ▼                                              │
  │ 校验 5 字节头（Compressed Flag + Message Length）│
  │   │                                              │
  │   ▼                                              │
  │ easyproto unmarshal 剩余字节（零分配）           │
  │   │                                              │
  │   ▼                                              │
  │ 落盘 / 写入 vlstorage                            │
  │   │                                              │
  │   ▼                                              │
  │ writeExportTraceServiceResponse()                │
  └──────────────────────────────────────────────────┘
```

### 代价是什么

虽然实现看起来直白简单，但一定有代价。

到目前为止，这种方式只针对 [unary RPC](https://grpc.io/docs/what-is-grpc/core-concepts/#unary-rpc) 测试过。对于 streaming RPC，我们没有场景，也没有动机去进一步测试。

这种方式可以覆盖我们对 OTLP/gRPC 的需求，但可能不适用于其他情形。如果你了解更多，欢迎留言评论！

### 对比

我们针对 VictoriaTraces 中支持 OTLP/gRPC 的不同方式，在二进制体积与资源占用上做了基准测试：

1. 写一个 HTTP/2 server，用 `easyproto` 做 unmarshal。
2. 用 `protoc` 编译一个 gRPC server，用原生 gRPC decoder 做 unmarshal。

此外，编译出的 gRPC server 确实支持通过下面的代码示例自定义 encoder 与 decoder。我们也把它加入了对比。

```
import (
	"google.golang.org/grpc/encoding"
)

func init() {
	encoding.RegisterCodec(&easyProtoCodec{})
}
```

结果如下。

构建体积方面：

请求处理性能方面（CPU 占用，no-op：请求在解压与 unmarshal 后立即返回）：

监控快照见[这里](https://snapshots.raintank.io/dashboard/snapshot/9U4rWHfXx91AHwiaatmmF75XkmtOyiUH?orgId=0)。CPU 与内存 profile 见[这里](https://victoriametrics.com/blog/opentelemetry-without-grpc-go/profiles.zip)。

从基准测试结果可以明显看出，**HTTP/2 结合 easyproto 确实展现出清晰的优势**。

> 💡 **译注**：这里的关键在于「谁来解析 protobuf」。传统 gRPC-Go 方案中，protoc 生成的代码自带 message 编解码与反射元数据，这些都会进入二进制；而 `easyproto` 是手写的极简解析器，直接读取 wire format，不生成结构体、不依赖反射，还能做到零分配，因此体积与 CPU 都更省。代价是你要自己处理 frame 头、长度前缀与压缩。

## 结论

本文分享了**为什么 VictoriaTraces 要用 HTTP/2 + `easyproto` 的方式来实现 OTLP/gRPC 的 gRPC server** 的故事。
核心实现由 [@JayiceZ](https://github.com/JayiceZ) 完成，最初的想法来自 [@makasim](https://github.com/makasim)。

这背后有其特定的上下文原因，我们并不是要劝你也这么做。但我们看到了这种方式巨大的潜力与价值，以及更好的开发者体验。

由于 VictoriaMetrics Stack 追求高性能与成本效益，每一点省下来的 CPU、内存与网络流量都意义重大。
二进制体积、Docker 镜像体积等方面同样如此，正如 VictoriaMetrics 创始人 [Aliaksandr Valialkin](https://github.com/valyala) 在[这篇博客](https://valyala.medium.com/stripping-dependency-bloat-in-victoriametrics-docker-image-983fb5912b0d)中所说，这些在当时很关键，今天依然关键。

---

## 总结

**关键结论**

- 只需知道，当前实现也支持 gRPC over HTTP/1.1
- 2. 从发布页面下载最新版本的 protoc
- 问题 2 可能提供更多线索，不过需要先说明：鉴于其独特背景，它只适用于 VictoriaTraces

**行文脉络**

- 背景
- 支持 OTLP/gRPC
- 非主流做法：一个 HTTP/2 server
- 结论

*（本段由正文结构与核心要点自动整理。）*
