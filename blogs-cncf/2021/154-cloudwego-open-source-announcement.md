# 开源 CloudWeGo：字节跳动的微服务通信与治理体系

> 原文标题：Open source CloudWeGo
> 原文链接：https://www.cncf.io/blog/2021/10/07/cloudwego-open-source-announcement/
> 发布日期：2021-10-07
> 原文作者：ByteDance Architecture Team

---

## 核心要点

- 字节跳动开源 CloudWeGo，首批两个项目是 Golang RPC 框架 **Kitex** 与网络库 **Netpoll**，另有 Thrift 编译器 **Thriftgo** 与基础工具库 **bytedance/gopkg**；Kitex 已在线运行一年多，字节内部 **50% 以上**的 Golang 微服务在使用它。
- 开源一个月内，Kitex 自然获得 1.2k stars、Netpoll 获得 700+ stars，期间官方没有做任何宣传——因为首要任务是让内部用户透明迁移到开源库。
- Kitex 默认支持 Thrift、Kitex Protobuf、gRPC 三种消息协议，TTHeader 与 HTTP2 两种传输协议，以及 PingPong、One-way、Bidirectional Streaming 三种消息类型。
- Netpoll 针对 RPC 场景而非 Redis 类场景，解决 Go 标准库 `net` 的「One Conn One Goroutine」上下文切换开销，以及 `net.Conn` 缺少存活检测导致连接池效率低的问题。
- 维护策略是「内外一套代码」：Netpoll 直接迁移为开源库，Kitex 拆成开源核心 + 内部封装库，对内部用户提供透明升级。
- 后续计划开源 HTTP 框架 **Hertz**、共享内存 IPC 库 **ShmIPC**，并针对社区反馈优先优化 Protobuf 性能。

## 导读

这篇文章回答的是：字节跳动把内部微服务体系开源成 CloudWeGo，究竟放出了什么、为什么选择这个时间点、以及「内部一套代码、外部一套代码」这个承诺怎么兑现。作者先交代背景——数万个 Golang 微服务、海量流量下练出来的经验——再逐个介绍 Kitex、Netpoll、Thriftgo 的定位与能力矩阵，最后说明维护模式与路线图。读完你能判断 CloudWeGo 与 gRPC-Go、Kite 这类方案的差异在哪，也能理解为什么一个已经在线跑了一年多的框架要先「静默」开源一个月才做宣传。

---

## 背景

字节跳动宣布开源 [CloudWeGo](https://github.com/cloudwego)。它聚焦微服务通信与治理，提供高性能、强扩展性与高可靠性，帮助快速构建企业级云原生架构。

字节跳动以 Golang 作为主要开发语言，支撑着数万个 Golang 微服务的可靠通信。我们在海量流量下积累了微服务实践经验，因此决定开源，以丰富社区生态。

我们构建 CloudWeGo 项目，是为了逐步把内部微服务系统开源出去，并努力让这些项目对外部用户友好；同时，我们内部项目也会把这个开源项目当作库来做迭代开发。CloudWeGo 遵循一个关键原则：**内外维护同一套代码，整体迭代**。由于需要让内部用户透明迁移到开源库，我们最初并没有做任何宣传。但令人欣慰的是，Kitex 在一个月内自然获得了 1.2k stars，Netpoll 获得了 700+ stars。

CloudWeGo 不只是一个对外开源项目，它同时也是一个真实的超大规模企业级实践项目。

我们期待通过 CloudWeGo 丰富云原生社区的 Golang 产品体系，帮助其他公司快速便捷地构建云原生架构。我们也希望吸引开源社区的开发者，共同维护和改进这个项目，为多种场景提供支持，丰富产品能力。

由于 CloudWeGo 下的项目依赖许多内部基础工具库，我们也把内部使用的 Golang 基础工具库开源出来，维护在 [bytedance/gopkg](https://github.com/bytedance/gopkg)。

## CloudWeGo

CloudWeGo 最初包含两个主要项目：[Kitex](https://github.com/cloudwego/kitex) RPC 框架与 [Netpoll](https://github.com/cloudwego/netpoll) 网络库。我们选择不提前宣传这些项目，是为了确保开源技术已经就绪，并在发布时经过充分验证。

### Kitex

Kitex [kaɪt'eks] 是一个在字节跳动内部使用的**高性能**、**强扩展性** Golang RPC 框架。在 Kitex 之前，内部使用的 Golang 框架是 Kite，它与 Thrift 强耦合——其中代码生成部分在代码中覆盖了错综复杂的逻辑。

受这些因素影响，很难从网络模型或编解码层面去优化框架。

增加新特性不可避免地会导致代码更加臃肿，也会阻碍迭代过程。因此我们设计了新框架 Kitex 来解决这些问题。虽然 Kitex 是新框架，但它已在内部在线运行一年多。目前，字节跳动 **50% 以上**的 Golang 微服务使用 Kitex。

Kitex 的特性包括：

- 高性能

Kitex 集成了 Netpoll——一个相较 [go net](https://pkg.go.dev/net) 有明显性能优势的高性能网络库。Kitex 还对 Thrift 的编解码做了一些优化，细节见[这里](https://mp.weixin.qq.com/s/Xoaoiotl7ZQoG2iXo9_DWg)。性能数据也可参考这个[仓库](https://github.com/cloudwego/kitex-benchmark)。

- 可扩展性

Kitex 采用模块化设计，提供大量带默认实现的接口供用户定制。用户可以扩展这些接口或把它们注入 Kitex 来满足自身需求。Kitex 的可扩展性请参考官方文档。在网络库方面，开发者可以自由选择 netpoll 之外的其他网络库。

- 多消息协议

在 RPC 消息协议方面，Kitex 默认支持 **Thrift**、**Kitex Protobuf** 和 **gRPC**。对于 Thrift，它支持 Buffered 与 Framed 两种二进制协议。Kitex Protobuf 是 Kitex 自定义的 Protobuf 消息协议，协议格式与 Thrift 类似。gRPC 消息协议使 Kitex 能与 gRPC 互通。此外，Kitex 允许开发者扩展自己的消息协议。

- 多传输协议

传输协议对 RPC 通信的消息协议做封装，并能够透传用于服务治理的元信息。Kitex 支持 **TTHeader** 与 **HTTP2** 两种传输协议。TTHeader 可与 Thrift、Kitex Protobuf 配合使用。目前 HTTP2 主要与 gRPC 协议组合使用，未来会支持 Thrift。

- 多消息类型

Kitex 支持 **PingPong**、**One-way** 与 **Bidirectional Streaming**。其中 One-way 目前只支持 Thrift 协议，双向 Streaming 只支持 gRPC，Kitex 未来会支持 Thrift 的双向 Streaming。

- 服务治理

Kitex 集成了服务注册、服务发现、负载均衡、熔断、限流、重试、监控、链路追踪、日志、诊断等服务治理模块。这些模块大多已提供默认扩展，用户可以选择自己需要的模块进行集成。

- 代码生成

Kitex 内置代码生成工具，支持生成 **Thrift**、**Protobuf** 与脚手架代码。原有的 Thrift 代码由 Thriftgo 生成，Thriftgo 现已开源。Kitex 对 Thrift 的优化由 Kitex Tool 以插件形式提供支持。Protobuf 代码由 Kitex 作为官方 protoc 插件生成。目前 Protobuf 的 IDL 解析与代码生成尚未单独支持。

### Netpoll

Netpoll 是字节跳动开发的高性能、非阻塞 I/O 网络框架，聚焦 RPC 场景。

RPC 通常处理逻辑繁重，包括业务逻辑与编解码，因此不能像 Redis 那样串行处理 I/O。而 Go 标准库 [net](https://github.com/golang/go/tree/master/src/net) 是为阻塞式 I/O API 设计的，导致 RPC 框架只能遵循 One Conn One Goroutine 的设计。高并发下大量 goroutine 会带来更高的上下文切换成本。此外，[net.Conn](https://github.com/golang/go/blob/master/src/net/net.go) 没有检测连接是否存活的 API，因此 RPC 框架很难做出高效的连接池，因为池中可能存在大量失效连接。

另一方面，开源社区目前缺少聚焦 RPC 场景的 Go 网络库。evio、gnet 等类似仓库聚焦的是 Redis、Haproxy 这类场景。

Netpoll 正是为解决这些问题而设计。它从 [evio](https://github.com/tidwall/evio) 与 [netty](https://github.com/netty/netty) 的设计中汲取灵感，实现了出色的[性能](https://github.com/cloudwego/netpoll#performance)，也更适合微服务架构。Netpoll 还提供了多项[特性](https://github.com/cloudwego/netpoll#features)。建议开发者把 Netpoll 作为 RPC 框架的网络库使用。

### Thriftgo

Thriftgo 是 [thrift](https://thrift.apache.org/docs/idl) 编译器的 Go 语言实现，支持完整的 Thrift IDL 语法与语义检查。

与 Apache Thrift 官方的 Golang 代码生成相比，Thriftgo 修复了一些 bug，并支持插件机制。用户可以根据需要定制生成的代码。

Thriftgo 是 Kitex 的代码生成工具。CloudWeGo 很快会开源 **thrift-gen-validator**——Thriftgo 的一个插件，支持 IDL Validator，用于字段校验，这是 Thrift 本身没有提供的能力。有了 IDL Validator，开发者不必自己实现代码校验逻辑。

虽然 Thriftgo 目前只支持生成 Golang 的 Thrift 代码，但它的定位是支持多种语言的 Thrift 代码生成。如果未来有需求，我们也会考虑支持其他编程语言的代码生成。同时，我们会尝试把 Thriftgo 贡献给 Apache Thrift 社区。

## 维护方式

完整的微服务系统建立在基础云生态之上。无论微服务如何开发——基于公有云、私有云还是自有基础设施——都需要额外服务（包括服务治理平台、监控、链路追踪、服务注册与发现、配置、服务网格等）以及一些定制标准，才能提供更好的服务治理。在字节跳动，我们有完整的内部服务支撑微服务系统，但这些服务短期内无法开源。那么 CloudWeGo 如何做到内外一套代码、整体迭代？

CloudWeGo 中的项目不与内部生态耦合。例如 Netpoll 是直接迁移为开源库的，我们内部的依赖也调整为指向开源库。

Kitex 的代码拆成两部分：Kitex 核心已迁移到开源库；内部封装的库则为内部用户提供透明升级。

对于使用 Kitex 的开源用户，他们也可以扩展 Kitex，并把它集成到自己的微服务系统中。我们希望、也预期更多开发者向 [kitex-contrib](https://github.com/kitex-contrib) 贡献自己的扩展，为更多用户提供帮助与便利。

## 未来方向

- 开源更多内部项目

我们会继续开源其他内部项目，例如 HTTP 框架 **Hertz**、基于共享内存的 IPC 通信库 **ShmIPC** 等，为微服务场景提供更多支持。

- 开源经过验证的稳定特性

CloudWeGo 的主要项目支撑着字节跳动的内部微服务。新特性通常先在内部验证，等相对成熟后我们会逐步开源，例如 **ShmIPC** 的集成、**no serialization** 与 **no code generation**。

- 结合内外需求迭代

开源之后，除了支持内部用户，我们也希望 CloudWeGo 能为外部用户提供良好支持，帮助大家快速构建自己的微服务系统。因此，我们会基于内外部用户的需求做迭代。

从最初的反馈看，用户对 Protobuf 的需求更强。虽然 Kitex 支持多种协议，但字节跳动的内部 RPC 通信协议是 Thrift。Protobuf、Kitex Protobuf 或与 gRPC 的兼容，只是为了满足少数内部用户的需求，因此（Protobuf 的）性能尚未优化。在代码生成方面我们也没有做任何优化，目前直接使用 Protobuf 官方二进制。

Gogo/protobuf 是一个出色的开源库，它基于生成的代码优化 Protobuf 序列化性能，但遗憾的是该库目前已停止维护，这也是 Kitex 没有选择 gogo 的原因。为了满足开发者不断增长的需求，我们正计划针对 Protobuf 支持开展 Kitex 的性能优化。

欢迎提交 issue 和 PR，一起构建 CloudWeGo。我们期待更多开发者加入，也期待 CloudWeGo 帮助越来越多公司快速构建云原生架构。如果有企业客户希望在自己的内部项目中使用 CloudWeGo，我们可以提供技术支持。有任何问题，欢迎在 [Github](https://github.com/cloudwego) 提 issue。

## 总结

- **「内外一套代码」是这份公告最值得记住的承诺**：Netpoll 直接整体迁移，Kitex 拆成开源核心 + 内部封装层。这意味着外部用户拿到的不是「内部代码的裁剪版」，而是内部正在使用的那一份；代价是框架必须与内部生态解耦，不能依赖内部私有服务。
- **Kitex 的能力矩阵要按三个维度读**：消息协议（Thrift / Kitex Protobuf / gRPC）、传输协议（TTHeader / HTTP2）、消息类型（PingPong / One-way / Streaming）。三者不是自由组合——One-way 只支持 Thrift，双向 Streaming 只支持 gRPC，选型时必须先确认组合是否成立。
- **Netpoll 的动机是 Go `net` 的两个具体缺陷**：阻塞式 API 逼出 One Conn One Goroutine 模型，以及 `net.Conn` 缺少存活检测导致连接池里堆着死连接。它借鉴的是 evio 与 netty，而不是为 Redis 类短平快场景设计。
- **Protobuf 路径当时是短板**：字节内部以 Thrift 为主，Protobuf 支持只服务于少数内部用户，性能与代码生成都没有优化；官方也明确因为 gogo/protobuf 停止维护而没有采用它。若你的技术栈以 Protobuf 为中心，需要自行评估当时版本的性能。
- **选型边界**：CloudWeGo 面向 Golang 微服务，与 Thrift IDL 生态结合最紧密；如果你的服务以 gRPC + Protobuf 为主、且需要成熟的跨语言互操作，官方 gRPC-Go 仍是更直接的基线。

> 💡 **译注**：为什么一个已经在线跑了一年多、内部半数微服务在用的框架，开源时反而要先「静默」？因为「内外一套代码」的代价是内部用户必须同步迁移到开源库。如果在迁移完成前就大张旗鼓宣传，外部用户会先于内部用户撞上未验证的边界情况，而这时框架的稳定性背书其实还没建立。先让内部流量把开源库跑一遍，再用自然增长的 star 数当信号，是把「开源即测试环境」的风险降到最低的做法。
