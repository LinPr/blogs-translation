# HTTP/2 如何工作，以及如何在 Go 中启用它

> 原文标题：How HTTP/2 Works and How to Enable It in Go
> 原文链接：https://victoriametrics.com/blog/go-http2/
> 发布日期：2025-01-10

---


## 核心要点

- 它收录了 61 个最常见的 HTTP header
- Host header——HTTP/1.1 为虚拟主机引入的——只是另一个普通 header，并不是请求结构中的正式部分
- HTTP/2 是相对 HTTP/1.1 的一次重大升级，如今它几乎到处都是默认选项了
- HTTP/1.1 引入了 pipelining（流水线），纸面上看是个扎实的改进
- Stream ID 0 是特殊的，它只用于连接级（而非 stream 级）的、作用于整条连接的控制帧

## 导读

它收录了 61 个最常见的 HTTP header；Host header——HTTP/1.1 为虚拟主机引入的——只是另一个普通 header，并不是请求结构中的正式部分；HTTP/2 是相对 HTTP/1.1 的一次重大升级，如今它几乎到处都是默认选项了。全文分 4 个小节展开。

---

本文是 gRPC 通信协议系列的一部分：

1. [从 net/rpc 到 Go 应用中的 gRPC](https://victoriametrics.com/blog/go-net-rpc/)
2. HTTP/2 如何工作，以及如何在 Go 中启用它（就是本篇）
3. [Practical Protobuf——从基础到最佳实践](https://victoriametrics.com/blog/go-protobuf-basic/)
4. [Protobuf 如何工作——数据编码的艺术](https://victoriametrics.com/blog/go-protobuf/)
5. [Go 中的 gRPC：Streaming RPC、Interceptor 与 Metadata](https://victoriametrics.com/blog/go-grpc-basic-streaming-interceptor/)

如果你已经熟悉了上一篇文章（[从 net/rpc 到 Go 应用中的 gRPC](https://victoriametrics.com/blog/go-net-rpc/)）里的 net/rpc，那么探索 HTTP/2 大概是个不错的下一步——它是 gRPC 协议的基石。

本篇偏理论一些，提前提醒：文字量较大。我们会专注于理解 HTTP/2，然后简要涉及如何在 Go 中启用它。所以，端杯咖啡，坐稳，我们开始拆解。

## 为什么要 HTTP/2？

HTTP/2 是相对 HTTP/1.1 的一次重大升级，如今它几乎到处都是默认选项了。如果你曾打开 Chrome DevTools 查看网络请求，很可能已经见过 HTTP/2 连接在工作。

用 Chrome 检查 HTTP/2 连接

但 HTTP/2 为什么这么重要？HTTP/1.1 又有什么故事？

HTTP/1.1 引入了 pipelining（流水线），纸面上看是个扎实的改进。思路很简单：多个请求可以共享一条连接，不必等前一个完成就能发出去。

HTTP/1.1 Pipelining：顺序处理请求

问题在于，请求必须按顺序发出，响应也必须按同样的顺序返回。如果某个响应被延迟了——也许服务端需要额外时间处理它——队列里其他所有东西都得等。

如果出现网络「抖动」导致某个请求延迟，情况也一样。整个响应流水线都会卡住，直到那个被延迟的请求通过。

HTTP/1.1 中的队头阻塞

这个问题就叫做队头阻塞（Head-of-Line，HoL blocking）。

为了绕过这个限制，HTTP/1.1 客户端（比如你的浏览器）开始对同一台服务器打开多条 TCP 连接，让请求能更自由、更并发地流动。

虽然它管用，但并不算高效：

- 更多连接意味着客户端与服务端两边都消耗更多资源。
- TCP 对每条连接都要走一次握手过程，这增加了额外延迟。

*「那么，HTTP/2 解决了这个问题吗？」*

解决了……嗯，大部分解决了。

HTTP/2 把那条单一连接拆成多个独立的流（stream）。每个流有自己的唯一 ID，叫做 stream ID，这些流可以并行工作。这一机制解决了应用层（HTTP 所在的层）的队头阻塞问题。如果一个流被延迟，它不会阻止其他流继续前进。

下图示意一条连接上承载多个流的帧：

```
   ┌─────────────────── 单一 TCP 连接 ───────────────────┐
   │  stream 1  │ stream 3  │ stream 5  │ stream 7       │
   │  ┌──────┐  │  ┌──────┐ │  ┌──────┐ │  ┌──────┐      │
   │  │HEADER│  │  │HEADER│ │  │HEADER│ │  │HEADER│      │
   │  │ DATA │  │  │ DATA │ │  │ DATA │ │  │ DATA │      │
   │  └──────┘  │  └──────┘ │  └──────┘ │  └──────┘      │
   └─────────────────────────────────────────────────────┘
        帧交错发送，各自独立推进，互不阻塞
```

但 HTTP/2 仍然跑在 TCP 上，所以它并没有完全摆脱 HoL 阻塞。

在传输层，TCP 坚持要按顺序把数据包交付给应用层。如果某个包丢失或被延迟，TCP 会让其他一切都等着，直到它把缺失的那块补齐。一旦被延迟的包到了，TCP 才乐意把排队的包按正确顺序交付给 HTTP/2 层（或应用层）。

所以，即使其他所有流的数据都已经躺在 buffer 里准备就绪，服务端仍必须等被延迟的那个流的数据到达，才能处理其余部分。

如果你想彻底绕过 TCP 的限制，就得看向 QUIC 之类的东西——它构建在 UDP（User Datagram Protocol）之上，也是 HTTP/3 的底座。

下图对比三种协议的 HoL 表现：

```
   HTTP/1.1                      HTTP/2                     HTTP/3 (QUIC)
   ──────────                    ──────                     ────────────
   单连接串行                     单 TCP 连接                 基于 UDP
   ┌──────┐                      ┌──────────────┐           ┌──────────────┐
   │req A │──▶ resp A            │ TCP 层按序交付 │           │ 各 stream 独立 │
   │req B │──▶ resp B            │  ↓           │           │ 丢包重传       │
   │req C │──▶ resp C            │ stream 多路复用│           │ 只影响本 stream│
   └──────┘                      └──────────────┘           └──────────────┘
   应用层 HoL 阻塞                TCP 层仍可能 HoL 阻塞        传输层也解决
```

当然，HTTP/2 不只是修掉了 HTTP/1.1 的痛点，它还打开了新的可能性。我们再仔细看看它是怎么把这些拼在一起的。

## HTTP/2 是如何工作的？

> 💡 **译注**：HTTP/1.1 的问题在于「一个连接同时只能处理一个请求」，浏览器只能靠开 6 个并行连接勉强缓解，但每连接仍有队头阻塞（head-of-line blocking）。HTTP/2 把一条 TCP 连接切成多个并发 stream，每个 stream 内是若干带编号的 frame，因此多个请求可以真正交错传输；再配合 HPACK 头压缩（省掉重复的 header）与二进制分帧，才有了「单连接多路复用」的基础。代价是：一旦 TCP 层丢包，所有 stream 仍会被一起卡住——这正是 HTTP/3 改用 QUIC/UDP 的动机。

当客户端建立 TLS 连接时，过程以一条 `ClientHello` 消息开场。这条消息包含一个 ALPN（Application Layer Protocol Negotiation，应用层协议协商）扩展，基本上就是客户端支持的协议列表。通常它包括用于 HTTP/2 的 “h2”、作为回退的 “http/1.1”，以及其他协议。

服务端的 TLS 栈随后拿这个列表和自己支持的协议比对。如果双方都同意用 “h2”，服务端就在 `ServerHello` 响应中确认这个选择。

从那里开始，TLS 握手照常继续：建立加密密钥、验证证书等等。

### 连接前言（Connection Preface）

握手结束之后，客户端会发送所谓的连接前言（connection preface）。它以一段非常特定的 24 字节序列开场：`PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n`。这段序列确认了所使用的协议是 HTTP/2。在这个阶段，还没有压缩，也没有分帧。

紧接在连接前言之后，客户端会跟上一个 SETTINGS 帧。它不隶属于任何 stream，而是一个连接级控制帧，等于在告诉服务端：「这是我的偏好。」其中包括流控选项、最大帧大小等设置。

下图示意服务端与客户端交换 SETTINGS 帧：

```
   client                                         server
     │                                              │
     │──── ClientHello (ALPN: h2, http/1.1) ───────▶│
     │◀─── ServerHello (选定 h2) ────────────────────│
     │                                              │
     │──── connection preface:                      │
     │     "PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"       │
     │──── SETTINGS frame ─────────────────────────▶│
     │◀─── connection preface ───────────────────────│
     │◀─── SETTINGS frame ───────────────────────────│
     │                                              │
     │  ✓ 连接建立完成，可以开始发请求                  │
```

服务端识别出客户端想要什么，并回以自己的连接前言，其中包含它自己的 `SETTINGS` 帧。

一旦这轮交换完成，连接建立就准备好了。

### HEADERS 帧与 HPACK 压缩

客户端现在可以发请求了，它创建一个新 stream，带有一个唯一 ID，叫做 stream ID。客户端发起的 stream，其 ID 永远是奇数——1、3、5……

你可能好奇为什么 stream ID 是奇数，而不是像 1、2、3 那样编号。这里其实有个精巧的小规则：

- 奇数编号的 stream 用于客户端发起的请求。
- 偶数编号的 stream 用于服务端，通常用于 server push 这类服务端发起的特性。
- Stream ID 0 是特殊的，它只用于连接级（而非 stream 级）的、作用于整条连接的控制帧。

stream 就绪后，客户端发送一个 `HEADERS` 帧。

这个帧包含你预期的所有 header 信息——相当于 HTTP/1.1 的请求行加 header（想想 `GET / HTTP/1.1` 以及后面那些）。但 header 的结构与传输方式略有不同。

- **结构**：HTTP/2 引入了 pseudo-header（伪首部），用来定义 method、path 和 status 之类的东西。随后才是熟悉的 header，如 `User-Agent`、`Content-Type` 等。
- **传输**：header 用 HPACK 算法压缩，并以二进制格式发送。

*「伪首部？HPACK 压缩？这是什么情况？」*

我们一个一个拆，从伪首部开始。

如果你在 Chrome DevTools 或其他检查器里翻过，这看起来可能已经眼熟。

在 HTTP/2 中，伪首部是一种把特殊 header 与常规 header 分开的方式。这些特殊 header，比如 `:method`、`:path`、`:scheme` 和 `:status`，永远排在最前面。之后才是 `Accept`、`Host`、`Content-Type` 等常规 header，按通常格式排列。

下图对比 HTTP/1.1 与 HTTP/2 的 header 格式：

```
   HTTP/1.1                              HTTP/2
   ────────                              ──────
   GET /foo HTTP/1.1          ┌──────────────────────────────┐
   Host: example.com          │ :method   GET                │  ← 伪首部
   User-Agent: curl/8         │ :scheme   https              │
   Accept: */*                │ :path     /foo               │
                              │ :authority example.com       │
                              ├──────────────────────────────┤
                              │ user-agent curl/8            │  ← 常规 header
                              │ accept     */*               │
                              └──────────────────────────────┘
                                伪首部在前，语义不再靠约定推断
```

在 HTTP/1.1 中，这类信息散落在请求行和 header 里。这不算最干净的设置，还得靠约定或上下文来填补空白。例如：

- **scheme**（HTTP 还是 HTTPS）是由连接类型隐含的。如果是 443 端口上的 TLS，你就知道是 HTTPS。
- `Host` header——HTTP/1.1 为虚拟主机引入的——只是另一个普通 header，并不是请求结构中的正式部分。

有了 HTTP/2 的伪首部（那些以冒号开头的，比如 `:method` 或 `:path`），所有这些模糊性都消失了。

*「那 HPACK 压缩呢？」*

HTTP/1.1 的 header 是纯文本、用换行（`\r\n`）分隔的；HTTP/2 则用二进制格式编码 header。这就是 HPACK 压缩登场的地方——一个专为 HTTP/2 构建的算法。它不只是把 header 缩小以省空间，还避免重复发送相同的 header 数据。

HPACK 用两张聪明的表来管理 header：静态表（static table）与动态表（dynamic table）。

静态表就像一份客户端与服务端**都已经知道**的共享字典。它收录了 61 个最常见的 HTTP header。如果你好奇细节，可以看看 `net/http2` 包里的 [static\_table.go](https://github.com/golang/go/blob/c8244489cc4d4b8786b09ee9e84954c38cd52275/src/vendor/golang.org/x/net/http2/hpack/static_table.go#L6) 文件。

下图示意包含常见 HTTP header 的静态表：

```
   index │ name          │ value
   ──────┼───────────────┼──────────────
     1   │ :authority    │
     2   │ :method       │ GET
     3   │ :method       │ POST
     4   │ :path         │ /
     ...
    34   │ etag          │
    61   │ www-authenticate │
   ──────┴───────────────┴──────────────
   双方内置同一张表，无需在网络上传 key
```

假设你发一个 GET 请求，带 header `:method: GET`。

HPACK 可能根本不传整个 header，而只发数字 2。这个单一数字指向静态表里的键值对 `:method: GET`，所有参与者都知道它是什么意思。

如果 key 匹配但 value 不同，比如 `etag: some-random-value`，HPACK 仍然可以复用 key（本例中是 34），只发送更新后的 value。这样 header 名就不必完整重传。

*「那 `some-random-value` 怎么了？」*

它会用 Huffman 编码压缩，然后以 `34: huffman("some-random-value")` 的形式发送（伪代码）。但有意思的是，整个 header，也就是 `etag: some-random-value`，会被加入**动态表**。

动态表初始为空，随着新的 header（不在静态表中的）被发送而增长。这让 HPACK 变成有状态的，也就是说，客户端与服务端在连接存续期间各自维护自己的动态表。

每个加入动态表的新 header 都会获得一个唯一索引，从 62 开始（因为 1-61 留给静态表）。从那时起，就用这个索引代替重传 header。这个设置有几个关键特性：

- **连接级**：动态表在单条连接内的所有 stream 之间共享。服务端与客户端各自维护自己的副本。
- **大小限制**：默认情况下，动态表最大尺寸设为 4 KB（4,096 个八位组），可以通过 `SETTINGS` 帧中的 `SETTINGS_HEADER_TABLE_SIZE` 参数调整。表满时，较旧的 header 会被驱逐，为新 header 腾出空间。

### DATA 帧

如果有请求体，它会通过 `DATA` 帧发送。如果 body 超过最大帧大小（默认 16 KB），就会被拆成多个 `DATA` 帧，它们共享同一个 stream ID。

下图示意单条 TCP 连接承载多个 stream：

```
   ┌──────────────── 单一 TCP 连接 ───────────────────────────┐
   │                                                          │
   │  stream 1: [HEADERS][DATA][DATA][END_STREAM]             │
   │  stream 3:     [HEADERS][DATA][END_STREAM]               │
   │  stream 5:          [HEADERS][DATA][DATA][END_STREAM]    │
   │                                                          │
   │  ← 时间 →   帧可以交错，靠 stream ID 归属                 │
   └──────────────────────────────────────────────────────────┘
```

*「那 stream ID 在帧的哪里？」*

好问题。我们还没聊帧的结构。

HTTP/2 的帧不只是数据或 header 的容器。每个帧都包含一个 [9 字节的 header](https://github.com/golang/go/blob/18bbcffc46ce9d681190562f9430cd6727978254/src/net/http/h2_bundle.go#L1589)。这不是我们前面讨论的那种 HTTP header，而是**帧头**（frame header）。

下图示意 HTTP/2 帧头的结构：

```
   ┌─────────────────────── 9 字节帧头 ───────────────────────┐
   │  Length (24 bit)  │  Type (8)  │  Flags (8)  │ R│StreamID │
   │  载荷长度，不含帧头  │ 帧类型      │ 标志位       │1│31 bit   │
   └───────────────────────────────────────────────────────────┘
        │                  │              │            │
        │                  │              │            └─ 属于哪个 stream
        │                  │              └─ 如 END_STREAM(0x1)
        │                  └─ DATA / HEADERS / SETTINGS / PING …
        └─ payload 字节数（不含这 9 字节）
```

所以拆解一下：首先是 **length**，告诉我们帧载荷的大小（不含帧头本身）。然后是 **type**，标识这是什么类型的帧（如 DATA、HEADERS、PRIORITY 等）。接着是 **flags**，提供关于该帧的额外信息。例如 `END_STREAM` flag（0x1）表示这个 stream 上不会再有后续帧了。

最后是 **stream ID**。这是一个 32 位数字，标识该帧属于哪个 stream（最高位保留，必须始终为 0）。

*「那 stream 里帧的顺序呢？如果它们乱序到达怎么办？」*

是的，stream ID 告诉我们帧属于哪个 stream，但它并不指定帧的顺序。

答案要到 TCP 层找。由于 HTTP/2 跑在 TCP 上，协议保证数据包的顺序交付。即使数据包在网络中走了不同路径，TCP 也确保它们以发送时的确切顺序到达接收端。

*这又回到了我们前面讨论的 HoL 阻塞问题。*

当服务端收到一个 `HEADERS` 帧，它会用与请求相同的 stream ID 创建一个新 stream。

它先回自己的 `HEADERS` 帧，其中包含响应状态与 header（用 `HPACK` 压缩）。之后，响应体通过 `DATA` 帧发送。得益于多路复用，服务端可以交错多个 stream 的帧，在同一条连接上同时发送不同响应的片段。

在客户端一侧，响应帧按 stream ID 归位。客户端解压 `HEADERS` 帧，并按顺序处理 `DATA` 帧。

一切都保持对齐，即使同时有多个 stream 活跃也是如此。

### 流控（Flow Control）

当一个帧带着 `END_STREAM` flag 到达时（帧头 flags 字段的第 1 位被置为 1），这是一个信号。它告诉接收方：*「就这样了，这个 stream 上不会再有帧了。」* 此时，服务端可以返回请求的数据，并用自己响应中的 `END_STREAM` flag 收尾这个 stream。

但结束 stream 并不会关闭整条连接。连接保持打开，让其他 stream 继续做它们的事。

如果服务端自己需要关闭连接，它会使用 `GOAWAY` 帧。这是一个为优雅关闭而设计的连接级控制帧。

当服务端发送 `GOAWAY` 帧时，它会带上自己计划处理的最后一个 stream ID。这条消息本质上是在说：*「我要收尾了，ID 更大的那些 stream 不会被处理，但其他正在进行的一切可以正常完成。」* 这就是它被称为**优雅关闭**（graceful shutdown）的原因。

发送 `GOAWAY` 之后，发送方通常会稍等一会儿，让接收方处理这条消息并停止发送新 stream。这一短暂停顿有助于避免粗暴的 TCP reset（RST）——否则它会立刻杀掉所有 stream，造成混乱。

HTTP/2 工具箱里还有几件顺手的小工具。在整条连接的生命周期中，任一方都可以发送 `WINDOW_UPDATE` 帧来管理流控、发送 `PING` 帧来检查连接是否还活着、发送 `PRIORITY` 帧来微调 stream 优先级。如果出了问题，`RST_STREAM` 帧可以介入，关闭单个 stream 而不影响连接的其余部分。

HTTP/2 的故事到此结束。接下来，我们看看这一切在 Go 中如何运作。

## Go 中的 HTTP/2

你可能都没注意到，但 Go 的 `net/http` 包已经开箱支持 HTTP/2。

*「等等，所以它是默认启用的？」*

嗯，是也不是。

如果你的服务跑在 HTTPS 上，HTTP/2 很可能已在自动使用。但如果跑在纯 HTTP 上，那大概就没有。以下是一些 HTTP/2 可能不生效的常见场景：

- 你的服务跑在纯 HTTP 上，用的是简单的 `ListenAndServe`。
- 你在 Cloudflare 代理后面。这种情况下，用户到 Cloudflare 的请求可能用 HTTP/2，但 Cloudflare 到你服务（源站）的连接通常还是 HTTP/1.1。
- 你在启用了 HTTP/2 的 Nginx 后面。Nginx 充当 TLS 终止点，解密请求、加密响应，同时通过 HTTP/1.1 把所有内容转发给你的服务。

下图示意混合协议的场景：

```
   client ──── HTTP/2 (TLS) ────▶ Cloudflare / Nginx ──── HTTP/1.1 ────▶ 你的服务
                                    (TLS 终止点)                        (ListenAndServe)

   client ──── HTTP/1.1 ───────▶ 你的服务 (纯 HTTP :8080)
              （无 TLS，默认不会协商到 h2）
```

如果你想让服务直接使用 HTTP/2，需要配合 SSL/TLS 来设置。

技术上，你可以在没有 TLS 的情况下跑 HTTP/2，但对外部流量来说这不是标准做法。不过，它可以用在微服务或私有网络这类内部环境中。话虽如此，如果你好奇，值得一试。

*即使你在没有 TLS 的情况下跑 HTTP/2，客户端也可能仍然默认用 HTTP/1.1。下面的方案并不能保证客户端（外部服务）会对你的 HTTP 服务使用 HTTP/2。*

我们用一个简单例子看看实际效果。先来一个跑在 8080 端口的纯 HTTP 基础服务：

```
func getRequestProtocol(w http.ResponseWriter, r *http.Request) {
	fmt.Fprintf(w, "Request Protocol: %s\n", r.Proto)
}

func main() {
	http.HandleFunc("/", getRequestProtocol) // Root endpoint
	if err := http.ListenAndServe(":8080", nil); err != nil {
		fmt.Printf("Error starting server: %s\n", err)
	}
}
```

再来一个基础的 HTTP 客户端来测试：

```
func main() {
	resp, _ := (&http.Client{}).Get("http://localhost:8080")
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)

	fmt.Println("Response:", string(body))
}

// Response: Request Protocol: HTTP/1.1
```

*为了聚焦核心思路，这里省略错误处理。*

从输出可以看到，请求和响应都用的是 HTTP/1.1，正如预期。没有 HTTPS 或特定配置，HTTP/2 在这里不会登场。

默认情况下，Go 的 HTTP 客户端使用 `DefaultTransport`，它已经设置好能同时处理 HTTP/1.1 和 HTTP/2。甚至还有一个方便的字段叫 `ForceAttemptHTTP2`，默认就是开启的：

```
var DefaultTransport RoundTripper = &Transport{
	...
	ForceAttemptHTTP2:     true, // <---
	MaxIdleConns:          100,
	IdleConnTimeout:       90 * time.Second,
	TLSHandshakeTimeout:   10 * time.Second,
	ExpectContinueTimeout: 1 * time.Second,
}
```

「所以我们的客户端和服务端都是 HTTP/2-ready 的？那它们为什么不用 HTTP/2？」

是的，两边都准备好了用 HTTP/2——但只在 HTTPS 之上。对纯 HTTP 来说，还缺一块：对未加密 HTTP/2 的支持。下面这个小改动可以启用未加密的 HTTP/2：

```
var protocols http.Protocols
protocols.SetUnencryptedHTTP2(true)

// server
server := &http.Server{
    Addr:      ":8080",
    Handler:   http.HandlerFunc(rootHandler),
    Protocols: &protocols,
}

// client
client := &http.Client{
    Transport: &http.Transport{
        ForceAttemptHTTP2: true,
        Protocols:         &protocols,
    },
}

// Response: Request Protocol: HTTP/2.0
```

通过 `protocols.SetUnencryptedHTTP2(true)` 启用未加密 HTTP/2 后，客户端与服务端即便没有 HTTPS 也能用 HTTP/2 通信。改动很小，但一切都对上了。

有意思的是，Go 还能通过 `golang.org/x/net/http2` 包支持 HTTP/2，给你更多控制权。下面是一个配置示例：

```
// server
h2s := &http2.Server{
    MaxConcurrentStreams: 250,
}
h2cHandler := h2c.NewHandler(handler, h2s)
server := &http.Server{
    Addr:    ":8080",
    Handler: h2cHandler,
}

// client
client := &http.Client{
	Transport: &http2.Transport{
		AllowHTTP: true,
		DialTLS: func(network, addr string, cfg *tls.Config) (net.Conn, error) {
			return net.Dial(network, addr)
		},
	},
}
```

这表明 HTTP/2 其实不必依赖 TLS，它只是一个跑在 HTTP/1.1 基础之上的协议。不过在大多数情况下，如果你的服务端已经启用了 TLS，Go 默认的 HTTP 客户端会自动使用 HTTP/2，并在需要时回退到 HTTP/1.1。无需额外步骤。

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
- [http2](https://victoriametrics.com/blog/tags/http2/)
- [grpc](https://victoriametrics.com/blog/tags/grpc/)

---

## 总结

**关键结论**

- 它收录了 61 个最常见的 HTTP header
- Host header——HTTP/1.1 为虚拟主机引入的——只是另一个普通 header，并不是请求结构中的正式部分
- HTTP/2 是相对 HTTP/1.1 的一次重大升级，如今它几乎到处都是默认选项了

**行文脉络**

- 为什么要 HTTP/2？
- HTTP/2 是如何工作的？
- Go 中的 HTTP/2
- 我们是谁

*（本段由正文结构与核心要点自动整理。）*
