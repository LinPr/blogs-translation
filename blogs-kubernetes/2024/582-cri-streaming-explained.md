# Container Runtime Interface 的流式接口详解

> 原文标题：Container Runtime Interface streaming explained
> 原文链接：https://kubernetes.io/blog/2024/05/01/cri-streaming-explained/
> 发布日期：2024-05-01
> 原文作者：Sascha Grunert

---

## 核心要点

- `Exec`、`Attach`、`PortForward` 三个 RPC 的**响应里只有一个 `url` 字段**——gRPC 只负责协商，真正的数据走另一条 HTTP 连接。
- 这种「两段式」设计来自 2016 年的原始设计文档，比 KEP 机制还早；放弃「原生 gRPC 双向流」的理由是 kubelet 会成为网络瓶颈、且限制了运行时选择实现细节的自由。
- 客户端把该 URL 升级为 **SPDY**（现状）或 **WebSocket**（KEP-4006 正在迁移）后开始流式传输；运行时可以自行决定服务端实现，不必改 CRI。
- 远程命令协议共有 **5 个版本**（`channel.k8s.io` 到 `v5.channel.k8s.io`），v3 加入终端 resize、v4 加入 JSON 格式的退出码、v5 加入 CLOSE 信号。
- 数据帧的**第一个字节就是通道号**：`0` stdin、`1` stdout、`2` stderr、`3` stream error、`4` resize、`255` close。
- `PortForward` 没有这种带内协议，客户端直接发送裸 SPDY 帧（或用 `moby/spdystream` 解析）；`crictl` v1.30 新增 `--transport` 参数可在 `websocket` 与 `spdy` 之间选择。

## 导读

`kubectl exec` 敲下去之后，数据到底是怎么从容器里流到你的终端上的？这篇文章解释了 CRI 里三个「不寻常」的 RPC：它们不搬数据，只返回一个 URL。作者从 2016 年的设计取舍讲起——为什么不用 gRPC 原生流、为什么不让 kubelet 做代理——然后拆解 `Exec`/`Attach` 的带内协议（首字节即通道号）与 `PortForward` 的裸帧差异，最后给出运行时如何用 kubelet 提供的可复用库来实现、以及 CRI-O 把流式服务器下沉到 conmon-rs 的实验。

---

Kubernetes 的 [Container Runtime Interface（CRI）](https://kubernetes.io/docs/concepts/architecture/cri) 是 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 与[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)之间的主要连接点。这些运行时必须提供一个 [gRPC](https://grpc.io) 服务器，实现 Kubernetes 定义的 [Protocol Buffer](https://protobuf.dev) 接口。[这份 API 定义](https://github.com/kubernetes/cri-api/blob/63929b3/pkg/apis/runtime/v1/api.proto)会随时间演进，例如贡献者添加新特性，或某些字段即将被弃用。

在这篇文章里，我想深入介绍三个特别的远程过程调用（RPC）的功能与历史——它们在运作方式上确实与众不同：`Exec`、`Attach` 和 `PortForward`。

**Exec** 可用于在容器内运行指定的命令，并把输出流式传给 [kubectl](https://kubernetes.io/docs/reference/kubectl/) 或 [crictl](https://kubernetes.io/docs/tasks/debug/debug-cluster/crictl/) 这类客户端。它还允许通过标准输入（stdin）与该进程交互，例如用户想在已有负载里运行一个新的 shell 实例。

**Attach** 通过[标准 I/O](https://en.wikipedia.org/wiki/Standard_streams) 把当前正在运行的进程的输出从容器流式传给客户端，同样允许与之交互。当用户想看清容器里发生了什么、并且能对进程做交互时，这一点尤其有用。

**PortForward** 可以用来把主机上的端口转发到容器，从而借助第三方网络工具与容器交互。这样就能绕过 [Kubernetes service](https://kubernetes.io/docs/concepts/services-networking/service/) 直接访问某个工作负载的网络接口。

## 它们特殊在哪里？

CRI 的所有 RPC 要么使用 [gRPC unary 调用](https://grpc.io/docs/what-is-grpc/core-concepts/#unary-rpc)通信，要么使用[服务端流式](https://grpc.io/docs/what-is-grpc/core-concepts/#server-streaming-rpc)特性（目前只有 `GetContainerEvents`）。这意味着绝大多数 RPC 都是接收单个客户端请求、返回单个服务端响应。`Exec`、`Attach` 和 `PortForward` 也是如此，它们的[协议定义](https://github.com/kubernetes/cri-api/blob/63929b3/pkg/apis/runtime/v1/api.proto#L94-L99)长这样：

```
// Exec prepares a streaming endpoint to execute a command in the container.
rpc Exec(ExecRequest) returns (ExecResponse) {}
```

```
// Attach prepares a streaming endpoint to attach to a running container.
rpc Attach(AttachRequest) returns (AttachResponse) {}
```

```
// PortForward prepares a streaming endpoint to forward ports from a PodSandbox.
rpc PortForward(PortForwardRequest) returns (PortForwardResponse) {}
```

请求里带着服务端完成工作所需的全部信息，例如 `Exec` 场景下的 `ContainerId` 或要执行的命令（`Cmd`）。更有意思的是，它们的响应里只有一个 `url`：

```
message ExecResponse {
    // Fully qualified URL of the exec streaming server.
    string url = 1;
}
```

```
message AttachResponse {
    // Fully qualified URL of the attach streaming server.
    string url = 1;
}
```

```
message PortForwardResponse {
    // Fully qualified URL of the port-forward streaming server.
    string url = 1;
}
```

为什么要这样实现？其实这些 RPC 的[原始设计文档](https://docs.google.com/document/d/1MreuHzNvkBW6q7o_zehm1CBOBof3shbtMTGtUpjpRmY)比 [Kubernetes Enhancements Proposal（KEP）](https://github.com/kubernetes/enhancements)机制还要早，最初是在 2016 年勾勒出来的。在把该功能引入 CRI 的动议开始之前，kubelet 就已经有 `Exec`、`Attach` 和 `PortForward` 的原生实现。在那之前，一切都绑定在 [Docker](https://www.docker.com) 或后来被放弃的容器运行时 [rkt](https://github.com/rkt/rkt) 上。

这份 CRI 相关设计文档也讨论了「为 exec、attach 和 port forward 使用原生 RPC 流式」这个选项。这个方案的缺点压过了优点：kubelet 依然会成为网络瓶颈，而且未来的运行时在选择服务端实现细节时将不再自由。此外，「由 Kubelet 实现一个可移植、运行时无关的方案」这个选项也被最终方案取代了，因为那意味着又多一个需要维护、却仍然依赖具体运行时的项目。

因此，`Exec`、`Attach` 和 `PortForward` 的基本流程被提议成这样：

crictl 或 kubelet（经由 kubectl）这类客户端，通过 gRPC 接口向运行时请求一个新的 exec、attach 或 port forward 会话。运行时实现一个流式服务器，同时管理活跃会话。这个流式服务器为客户端提供一个可连接的 HTTP 端点。客户端把连接升级为 [SPDY](https://en.wikipedia.org/wiki/SPDY) 流式协议，或者（在未来）升级为 [WebSocket](https://en.wikipedia.org/wiki/WebSocket) 连接，然后开始来回传输数据。

![CRI 流式接口的两段式握手：gRPC 调用只返回一个 URL 端点，客户端再把这个端点升级为 WebSocket 或 SPDY 连接，数据才真正开始流动。](/images/posts/kubernetes/582-cri-streaming-explained/01-streaming-flow.svg)

这种实现让运行时有充分的灵活性，可以用自己希望的方式实现 `Exec`、`Attach` 和 `PortForward`，也留出了一条简单的测试路径。运行时可以改变底层实现来支持任何特性，完全不需要修改 CRI。

过去几年里，围绕这套总体方案有许多小的增强被合入 Kubernetes，但整体模式始终没变。kubelet 的源码演变成了[一个可复用的库](https://github.com/kubernetes/kubernetes/blob/db9fcfe/staging/src/k8s.io/kubelet/pkg/cri/streaming)，如今容器运行时可以直接用它来实现基础的流式能力。

## 流式传输到底是怎么工作的？

乍看之下，三个 RPC 的工作方式似乎一样，但并非如此。可以把 **Exec** 和 **Attach** 归为一类，而 **PortForward** 遵循一套独立的内部协议定义。

### Exec 与 Attach

Kubernetes 把 **Exec** 和 **Attach** 定义为*远程命令（remote commands）*，其协议定义共有[五个不同版本](https://github.com/kubernetes/kubernetes/blob/9791f0d/staging/src/k8s.io/apimachinery/pkg/util/remotecommand/constants.go#L28-L52)：

| # | Version | Note |
| --- | --- | --- |
| 1 | `channel.k8s.io` | 最初（未版本化）的 SPDY 子协议（[#13394](https://issues.k8s.io/13394)、[#13395](https://issues.k8s.io/13395)） |
| 2 | `v2.channel.k8s.io` | 解决第一版中存在的问题（[#15961](https://github.com/kubernetes/kubernetes/pull/15961)） |
| 3 | `v3.channel.k8s.io` | 增加容器终端 resize 支持（[#25273](https://github.com/kubernetes/kubernetes/pull/25273)） |
| 4 | `v4.channel.k8s.io` | 增加通过 JSON 错误传递退出码的支持（[#26541](https://github.com/kubernetes/kubernetes/pull/26541)） |
| 5 | `v5.channel.k8s.io` | 增加 CLOSE 信号支持（[#119157](https://github.com/kubernetes/kubernetes/pull/119157)） |

除此之外，还有一项整体性的工作，即作为 [KEP #4006](https://github.com/kubernetes/enhancements/issues/4006) 的一部分，用 WebSocket 替换 SPDY 传输协议。运行时必须在其生命周期内持续满足这些协议，才能跟 Kubernetes 的实现保持同步。

假设某个客户端使用了最新的（`v5`）协议版本，并且通过 WebSocket 通信。那么整体流程将是：

1. 客户端通过 CRI 请求 **Exec** 或 **Attach** 的 URL 端点。

   - 服务端（运行时）校验请求，把它插入一个连接跟踪缓存，并给出该请求对应的 HTTP 端点 URL。
2. 客户端连接该 URL，升级连接以建立 WebSocket，然后开始流式传输数据。

   - 对于 **Attach**，服务端必须把主容器进程的数据流式传给客户端。
   - 对于 **Exec**，服务端必须在容器内创建子进程命令，然后把输出流式传给客户端。

   如果需要 stdin，服务端还需要监听它，并重定向到相应进程。

按所定义的协议来解释数据相当简单：每个输入和输出包的[第一个字节](https://github.com/kubernetes/kubernetes/blob/9791f0d/staging/src/k8s.io/apimachinery/pkg/util/remotecommand/constants.go#L57-L64)指明了实际的流：

| First Byte | Type | Description |
| --- | --- | --- |
| `0` | standard input | 从 stdin 流入的数据 |
| `1` | standard output | 流向 stdout 的数据 |
| `2` | standard error | 流向 stderr 的数据 |
| `3` | stream error | 发生了流式错误 |
| `4` | stream resize | 终端 resize 事件 |
| `255` | stream close | 流应当被关闭（用于 WebSocket） |

![Exec / Attach 的带内协议：同一路连接上复用多条逻辑流，靠每个数据帧的首字节区分 stdin、stdout、stderr、错误、resize 与 close。](/images/posts/kubernetes/582-cri-streaming-explained/02-channel-byte.svg)

那么运行时如何利用 kubelet 提供的库来实现 **Exec** 和 **Attach** 的流式服务端方法？关键在于，kubelet 中的流式服务端实现[定义了一个接口](https://github.com/kubernetes/kubernetes/blob/db9fcfe/staging/src/k8s.io/kubelet/pkg/cri/streaming/server.go#L63-L68)，名为 `Runtime`；容器运行时若想使用该库，就必须实现它：

```
// Runtime is the interface to execute the commands and provide the streams.
type Runtime interface {
        Exec(ctx context.Context, containerID string, cmd []string, in io.Reader, out, err io.WriteCloser, tty bool, resize <-chan remotecommand.TerminalSize) error
        Attach(ctx context.Context, containerID string, in io.Reader, out, err io.WriteCloser, tty bool, resize <-chan remotecommand.TerminalSize) error
        PortForward(ctx context.Context, podSandboxID string, port int32, stream io.ReadWriteCloser) error
}
```

与协议解析相关的一切都已经就位，运行时只需实现实际的 `Exec` 与 `Attach` 逻辑。例如容器运行时 [CRI-O](https://github.com/cri-o/cri-o) 是[这样实现的（伪代码）](https://github.com/cri-o/cri-o/blob/2a0867/server/container_exec.go#L27-L46)：

```
func (s StreamService) Exec(
    ctx context.Context,
    containerID string,
    cmd []string,
    stdin io.Reader, stdout, stderr io.WriteCloser,
    tty bool,
    resizeChan <-chan remotecommand.TerminalSize,
) error {
    // Retrieve the container by the provided containerID
    // …

    // Update the container status and verify that the workload is running
    // …

    // Execute the command and stream the data
    return s.runtimeServer.Runtime().ExecContainer(
        s.ctx, c, cmd, stdin, stdout, stderr, tty, resizeChan,
    )
}
```

### PortForward

把端口转发到容器，与从工作负载流式传输 I/O 数据略有不同。服务端仍然必须为客户端提供一个 URL 端点去连接，但接下来容器运行时必须进入容器的网络命名空间、分配端口，并来回流式传输数据。这里没有像 **Exec** 或 **Attach** 那样简单的协议定义。这意味着客户端会流式发送裸 SPDY 帧（可能外加一层 WebSocket 连接），可以用 [moby/spdystream](https://github.com/moby/spdystream) 这类库来解析。

幸运的是，kubelet 的库已经提供了 `PortForward` 接口方法，只要运行时实现它即可。CRI-O 的做法（简化后）是：

```
func (s StreamService) PortForward(
    ctx context.Context,
    podSandboxID string,
    port int32,
    stream io.ReadWriteCloser,
) error {
    // Retrieve the pod sandbox by the provided podSandboxID
    sandboxID, err := s.runtimeServer.PodIDIndex().Get(podSandboxID)
    sb := s.runtimeServer.GetSandbox(sandboxID)
    // …

    // Get the network namespace path on disk for that sandbox
    netNsPath := sb.NetNsPath()
    // …

    // Enter the network namespace and stream the data
    return s.runtimeServer.Runtime().PortForwardContainer(
        ctx, sb.InfraContainer(), netNsPath, port, stream,
    )
}
```

> 💡 **译注**：为什么 `PortForward` 不能复用那套「首字节 = 通道号」的协议？因为 Exec/Attach 的语义是「一个进程的三条标准流 + 控制事件」，可以天然编号；而端口转发要在一个连接里承载任意多条 TCP 连接，每条连接都需要独立的建立、半关闭、重置语义——这恰好就是 SPDY/WebSocket 的 stream 概念本身。所以这里不做带内复用，直接把帧交给 `spdystream` 处理，运行时只负责把流量桥接进网络命名空间。也正因如此，Exec/Attach 能平滑迁移到 WebSocket（协议语义自己定义），而 PortForward 的迁移更依赖传输层本身的能力。

## 未来的工作

相比其他方法，Kubernetes 为 `Exec`、`Attach` 和 `PortForward` 提供的灵活性确实出众。不过，容器运行时必须跟上最新最强的实现，才能以有意义的方式支持这些特性。支持 WebSocket 的整体工作不只是 Kubernetes 单方面的事，它还需要容器运行时以及 `crictl` 这类客户端的支持。

例如，`crictl` v1.30 为 `exec`、`attach` 和 `port-forward` 子命令引入了新的 `--transport` 参数（[#1383](https://github.com/kubernetes-sigs/cri-tools/pull/1383)、[#1385](https://github.com/kubernetes-sigs/cri-tools/pull/1385)），允许在 `websocket` 与 `spdy` 之间选择。

CRI-O 走了一条实验性的路线：把流式服务器实现下沉到 [conmon-rs](https://github.com/containers/conmon-rs)（容器监控进程 [conmon](https://github.com/containers/conmon) 的替代品）。conmon-rs 是原始容器监控进程的 [Rust](https://www.rust-lang.org) 实现，可以借助所支持的库直接流式传输 WebSocket（[#2070](https://github.com/containers/conmon-rs/pull/2070)）。这种做法的主要好处是：CRI-O 甚至不必一直运行着，conmon-rs 就能把活跃的 **Exec**、**Attach** 和 **PortForward** 会话保持打开。直接使用 crictl 时的简化流程将变成这样：

![conmon-rs 方案下的会话建立时序：CRI-O 只做一次转发（Cap'n Proto）拿到端点 URL 就退出路径，真正持有连接的是 conmon-rs。](/images/posts/kubernetes/582-cri-streaming-explained/03-conmon-rs.svg)

所有这些增强都需要反复迭代的设计决策，而最初那个考虑周全的实现是它们的基础。真心希望你喜欢这段关于 CRI RPC 历史的简短旅程。有任何建议或反馈，欢迎随时通过[官方 Kubernetes Slack](https://kubernetes.slack.com/team/U53SUDBD4) 联系我。

---

## 总结

- **`Exec` / `Attach` / `PortForward` 不是流式 RPC**：它们的 proto 定义是普通的 unary 调用，响应体里只有一个 `url`，数据通道在 CRI 之外建立。
- **设计动机是解耦**：让 kubelet 不成为数据面的瓶颈，也让运行时自由选择服务端实现——代价是协议本身（SPDY/WebSocket、首字节通道号）必须由 Kubernetes 定义并被各方共同遵守。
- **协议版本是关键兼容点**：五个版本的差异集中在 resize（v3）、JSON 退出码（v4）、CLOSE 信号（v5）；运行时与客户端版本不匹配时，典型症状是终端尺寸不同步或 `kubectl exec` 拿不到退出码。
- **Exec/Attach 与 PortForward 的协议分层不同**：前者有带内通道号，实现简单但语义固定；后者是裸 SPDY 帧，通用但把复杂性推给了传输层与 `moby/spdystream`。
- **迁移到 WebSocket 是三方面同步的事**：Kubernetes（KEP-4006）、运行时（如 CRI-O）、客户端（`crictl` v1.30 的 `--transport`）必须同时支持，只升一侧就会出现协商失败。
- **conmon-rs 的收益超出性能**：流式服务器与会话不再依附于 CRI-O 进程，运行时重启不会中断已建立的 exec/attach/port-forward 会话——这对节点上运维操作的实际体验影响很大。
