# Kubernetes 1.31：流式连接从 SPDY 迁移到 WebSockets

> 原文标题：Kubernetes 1.31: Streaming Transitions from SPDY to WebSockets
> 原文链接：https://kubernetes.io/blog/2024/08/20/websockets-transition/
> 发布日期：2024-08-20
> 原文作者：Sean Sullivan (Google), Shannon Kularathna (Google)

---

## 核心要点

- 从 Kubernetes **1.31** 起，`kubectl` 默认用 WebSocket 而不是 SPDY 来做流式连接，涉及 `exec`、`attach`、`cp`、`port-forward` 四类命令。
- 动因是 SPDY/3.1 已被弃用八年、从未进入标准，大量现代代理、网关、负载均衡器不再支持它，导致经代理访问集群时上述命令直接失败。
- 服务端由两个 beta 特性门控控制：`TranslateStreamCloseWebsocketRequests`（`exec` / `attach`，v1.29 引入）与 `PortForwardWebsockets`（`port-forward`，v1.30 引入），1.31 中均为默认开启。
- 客户端由两个环境变量控制：`KUBECTL_REMOTE_COMMAND_WEBSOCKETS` 与 `KUBECTL_PORT_FORWARD_WEBSOCKETS`，1.31 的 `kubectl` 不需要显式设置。
- 协议升级仍是 HTTP 语义：请求带 `Connection: Upgrade` / `Upgrade: websocket` / `Sec-Websocket-Protocol: v5.channel.k8s.io`，服务端回 `101 Switching Protocols` 后这条 TCP 连接转为双向字节流。
- 只要集群与 `kubectl` 都在 1.29 及以上，新旧组合都能协商；连老集群则需显式打开对应服务端门控。

## 导读

一次性讲清一件正在发生的底层变化：Kubernetes 的流式 API（在容器里开 shell、拷文件、端口转发）从 SPDY 换成了 WebSocket。这件事听起来像实现细节，但对「集群在网关后面」的团队是实打实的功能差异——以前 `kubectl exec` 可能因为代理不认识 SPDY 而卡住或报错，现在走的是代理普遍支持的标准协议。文章先说明哪些端点属于流式 API、为什么必须换、握手过程长什么样，再给出 1.31 里的门控与环境变量清单。读完你能判断：自己的集群要不要动手，以及哪些版本组合下新旧协议会自动协商。

---

在 Kubernetes 1.31 中，`kubectl` 默认使用 WebSocket 协议而非 SPDY 来做流式连接。

本文说明这些改动对你意味着什么，以及这些流式 API 为什么重要。

## Kubernetes 中的流式 API

在 Kubernetes 中，一部分以 HTTP 或 RESTful 接口暴露的端点会被升级为流式连接，而流式连接需要一个流式协议。HTTP 是请求—响应式协议，流式协议则提供持久、双向、低延迟的连接，让你可以实时交互。流式协议支持在同一条连接上双向读写客户端与服务端之间的数据。这种连接在什么场景下有用？比如你从本地工作站为运行中的容器打开一个 shell，并在容器里执行命令。

## 为什么要更换流式协议？

在 v1.31 发布之前，Kubernetes 在升级流式连接时默认使用 SPDY/3.1 协议。SPDY/3.1 已经被弃用八年，并且从未标准化。许多现代代理、网关和负载均衡器不再支持该协议。结果就是：当你通过代理或网关访问集群时，可能会发现 `kubectl cp`、`kubectl attach`、`kubectl exec` 和 `kubectl port-forward` 这类命令不再工作。

从 Kubernetes v1.31 起，SIG API Machinery 把 Kubernetes 客户端（例如 `kubectl`）为这些命令使用的流式协议改成了更现代的 [WebSocket 流式协议](https://datatracker.ietf.org/doc/html/rfc6455)。WebSocket 是当前受支持的标准化流式协议，能保证不同组件、不同编程语言之间的兼容性与互操作性。相比 SPDY，现代代理与网关对 WebSocket 的支持要广泛得多。

> 💡 **译注**：换协议的关键不是「新技术更好」，而是**中间设备**。SPDY 是一套已死的事实标准，新写的 Envoy、HAProxy、云厂商 LB 的 L7 解析器基本只实现 HTTP/1.1、HTTP/2 和 WebSocket，不会为 SPDY 单独做升级隧道。所以旧协议在「客户端 → 代理 → apiserver」这条链路上会逐段失配，而 WebSocket 是代理本来就懂的东西。这也是为什么这次迁移对**没走代理**的本地集群几乎无感，对**走网关**的团队却是从不能用变成能用。

## 流式 API 如何工作

Kubernetes 通过在原始 HTTP 请求上附加特定的升级头，把 HTTP 连接升级为流式连接。例如，在一个集群内的 `nginx` 容器上执行 `date` 命令，其 HTTP 升级请求大致如下：

```
$ kubectl exec -v=8 nginx -- date
GET https://127.0.0.1:43251/api/v1/namespaces/default/pods/nginx/exec?command=date…
Request Headers:
    Connection: Upgrade
    Upgrade: websocket
    Sec-Websocket-Protocol: v5.channel.k8s.io
    User-Agent: kubectl/v1.31.0 (linux/amd64) kubernetes/6911225
```

如果容器运行时支持 WebSocket 流式协议，并且至少支持其中一个子协议版本（例如 `v5.channel.k8s.io`），服务端会返回成功的 `101 Switching Protocols` 状态，并带上协商出的子协议版本：

```
Response Status: 101 Switching Protocols in 3 milliseconds
Response Headers:
    Upgrade: websocket
    Connection: Upgrade
    Sec-Websocket-Accept: j0/jHW9RpaUoGsUAv97EcKw8jFM=
    Sec-Websocket-Protocol: v5.channel.k8s.io
```

到这里，原本承载 HTTP 协议的这条 TCP 连接已经变成流式连接。此后这次 shell 交互的 STDIN、STDOUT、STDERR 数据（以及终端尺寸变化数据和进程退出码数据）都会在这条升级后的连接上流式传输。

下图示意一次 `kubectl exec` 从客户端一路走到容器运行时的升级链路：

{{< figure src="/images/posts/kubernetes/599-websockets-transition/01-upgrade-flow.svg"
    caption="kubectl 先向 kube-apiserver 发起带 Upgrade 头的 HTTP 请求，apiserver 鉴权后把请求转发到目标节点，由 kubelet 调用 CRI 的 Exec/Attach/PortForward；握手成功后同一条 TCP 连接承载双向字节流。" >}}

## 如何使用新的 WebSocket 流式协议

如果你的集群和 `kubectl` 都是 1.29 或更高版本，那么有两个控制面特性门控和两个 `kubectl` 环境变量决定是否用 WebSockets 取代 SPDY。在 Kubernetes 1.31 中，下列所有特性门控都处于 beta 阶段并默认启用：

- [特性门控](/docs/reference/command-line-tools-reference/feature-gates/)
  - `TranslateStreamCloseWebsocketRequests`
    - `.../exec`
    - `.../attach`
  - `PortForwardWebsockets`
    - `.../port-forward`
- kubectl 特性控制环境变量
  - `KUBECTL_REMOTE_COMMAND_WEBSOCKETS`
    - `kubectl exec`
    - `kubectl cp`
    - `kubectl attach`
  - `KUBECTL_PORT_FORWARD_WEBSOCKETS`
    - `kubectl port-forward`

如果你连接的是较老的集群，但能够调整特性门控设置，请同时打开 `TranslateStreamCloseWebsocketRequests`（Kubernetes v1.29 引入）与 `PortForwardWebsockets`（Kubernetes v1.30 引入），以试用这一新行为。1.31 版本的 `kubectl` 可以自动使用新行为，但你确实需要连接到一个显式启用了服务端特性的集群。

> 💡 **译注**：这里的门控是**两侧独立**的，容易踩坑。`kubectl` 是客户端，它的行为由环境变量（或 1.31 起的默认值）决定；apiserver / kubelet 是服务端，它们认不认 WebSocket 由特性门控决定。两侧都支持时才会协商到 WebSocket，任一侧不支持就退回 SPDY——所以「升级了 kubectl 却没生效」通常不是客户端的问题，而是集群侧的 `PortForwardWebsockets` 没开（1.30 才引入）。

## 进一步了解流式 API

- [KEP 4006 - Transitioning from SPDY to WebSockets](https://github.com/kubernetes/enhancements/tree/master/keps/sig-api-machinery/4006-transition-spdy-to-websockets)
- [RFC 6455 - The WebSockets Protocol](https://datatracker.ietf.org/doc/html/rfc6455)
- [Container Runtime Interface streaming explained](https://kubernetes.io/blog/2024/05/01/cri-streaming-explained/)

---

## 总结

- **影响面**：只有流式类命令受影响——`exec`、`attach`、`cp`、`port-forward`；普通的增删改查走的是常规 HTTP 请求，与这次迁移无关。
- **默认行为**：1.31 的服务端门控已是 beta 且默认开启，1.31 的 `kubectl` 也会自动选 WebSocket，版本对齐的集群无需任何操作。
- **协商而非强制**：协议靠 `Sec-Websocket-Protocol` 协商，子协议版本号（如 `v5.channel.k8s.io`）决定数据通道语义；不支持就回退，不会直接把连接打断。
- **最大的收益在代理链路**：把 SPDY 换成 WebSocket，本质是让流式连接能被现代 L7 代理、网关、LB 正确解析和透传。
- **动手前的检查项**：确认 `kubectl` ≥ 1.29、集群侧 `TranslateStreamCloseWebsocketRequests`（1.29+）与 `PortForwardWebsockets`（1.30+）是否开启，以及 CRI 运行时是否支持 WebSocket 流式传输。
