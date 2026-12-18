# 在 Kubernetes 上对 gRPC 服务做健康检查

> 原文标题：Health checking gRPC servers on Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/10/01/health-checking-grpc-servers-on-kubernetes/
> 发布日期：2018-10-01
> 原文作者：Ahmet Alp Balkan（Google）

---

## 核心要点

- 2018 年时 Kubernetes 的内建探针只有 `httpGet`、`tcpSocket`、`exec` 三种，**都不能直接判断 gRPC 服务的健康状态**；内建 gRPC 探针要到 v1.23（2021 年 12 月）才有。
- 唯一可行的做法是 `exec` 探针 + 一个实现了 gRPC 标准健康协议的客户端工具，也就是 `grpc-health-probe`。
- `grpc-health-probe` 走的是同 Pod 内的 `localhost`，调用 `grpc.health.v1.Health/Check`，因此不需要对应用做任何改造，也不需要额外端口。
- 落地只有三步：服务端启用 gRPC 的 health 模块、把 `grpc_health_probe` 二进制随镜像发布、把 exec 探针指向它。
- 工具本身还支持连接 TLS 服务器、可配置的连接超时与 RPC 超时，适合把同一套探针配置复制到所有 gRPC 应用。
- 这套方案的意义在于「协议标准化」：健康检查协议由 gRPC 生态统一，检查工具就可以通用，不必每个团队各写一个健康 RPC 客户端。

## 导读

这篇是 Kubernetes 官方博客里一篇典型的「补位」文章：gRPC 已经是云原生微服务的通用协议，但 Kubernetes 的三种内建探针没有一个能真正验证 gRPC 服务是否可用——`httpGet` 需要另外暴露 HTTP/1.1 端点，`tcpSocket` 只能确认端口能连通，`exec` 则要求你自己写一个健康检查客户端。作者的解法是把「协议」和「工具」拆开标准化：服务端实现 gRPC 官方定义的 Health Checking Protocol，客户端用通用的 `grpc-health-probe` 二进制，最后用 `exec` 探针在容器内调用它。读完之后你会明白为什么 `tcpSocket` 在这里是不够的、这套组合为什么能复用同一份探针配置，以及为什么它后来被 v1.23 的内建 gRPC 探针取代。

---

**更新（2021 年 12 月）**：从 v1.23 起，Kubernetes 已经内建了 gRPC 健康探针。要了解更多，见[配置 Liveness、Readiness 与 Startup 探针](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/#define-a-grpc-liveness-probe)。本文最初写的是用外部工具完成同一件事。

[gRPC](https://grpc.io) 正在成为云原生微服务之间通信的通用语言（lingua franca）。如果你今天要把 gRPC 应用部署到 Kubernetes，可能会琢磨健康检查该怎么配才最合适。本文介绍 [grpc-health-probe](https://github.com/grpc-ecosystem/grpc-health-probe/)，一种 Kubernetes 原生的 gRPC 应用健康检查方式。

如果你还不熟悉：Kubernetes 的[健康检查](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-probes/)（liveness 与 readiness 探针）就是那个在你睡觉时仍然保证应用可用的东西。它们发现无响应的 Pod，把它标记为不健康，并让这些 Pod 被重启或重新调度。

Kubernetes [并不原生支持](https://github.com/kubernetes/kubernetes/issues/21493) gRPC 健康检查。这就让部署到 Kubernetes 的 gRPC 开发者只剩下三种做法：

1. **httpGet 探针**：无法直接用于 gRPC。你需要改造应用，让它同时提供 gRPC 与 HTTP/1.1 两种协议（跑在不同的端口上）。
2. **tcpSocket 探针**：对 gRPC 服务器开一个 socket 没有意义，因为它读不到响应体。
3. **exec 探针**：它会周期性地在容器环境里调起一个程序。对 gRPC 来说，这意味着你得自己实现一个健康 RPC，再写一个客户端工具、随容器一起发布。

能不能做得更好？当然能。

> 💡 **译注**：这三种探针的差别不在「能不能连上」，而在「能验证到哪一层」。`tcpSocket` 只完成三次握手就断开，服务端即使是卡在死锁里的状态，只要监听 socket 还在、内核 backlog 还没满，探针依然会返回成功——它验证的只是「端口有人守着」。而 liveness/readiness 真正想回答的是「这个进程还能处理业务请求吗」，这是应用层语义，必须由应用自己回答。这也是为什么 gRPC 生态要把 Health Checking Protocol 做成协议（而不是某个库的私有实现）：只有探针能问到应用层，重启和摘流量的决策才是可信的。

下图对比三种内建探针在 gRPC 场景下的能力边界：

![三种内建探针各自能验证到的层次：httpGet 需要另起 HTTP/1.1 端点，tcpSocket 只到内核握手，exec 才能真正问到应用层。](/images/posts/kubernetes/239-health-checking-grpc-servers-on-kubernetes/01-probe-options.svg)

## 引入 grpc-health-probe

要把上面提到的「exec 探针」做法标准化，我们需要两样东西：

- 一个**标准的**健康检查「协议」，任何 gRPC 服务器都能轻易实现。
- 一个**标准的**健康检查「工具」，能轻易查询这个协议。

幸好 gRPC 已经有[标准的健康检查协议](https://github.com/grpc/grpc/blob/v1.15.0/doc/health-checking.md)。任何语言都能方便地使用它。几乎所有 gRPC 语言实现都自带生成的代码，以及设置健康状态的工具函数。

如果你在自己的 gRPC 应用里[实现](https://github.com/grpc/grpc/blob/v1.15.0/src/proto/grpc/health/v1/health.proto)了这个健康检查协议，就可以用一个标准/通用的工具调用 `Check()` 方法来判断服务器状态。

接下来你需要的就是那个「标准工具」，也就是 [**grpc-health-probe**](https://github.com/grpc-ecosystem/grpc-health-probe/)。

用这个工具，你可以在所有 gRPC 应用里沿用同一套健康检查配置。这个做法要求你：

1. 在你喜欢的语言里找到 gRPC 的 "health" 模块并开始使用（示例：[Go 库](https://godoc.org/github.com/grpc/grpc-go/health)）。
2. 把 [grpc\_health\_probe](https://github.com/grpc-ecosystem/grpc-health-probe/) 二进制随容器一起发布。
3. [配置](https://github.com/grpc-ecosystem/grpc-health-probe/tree/1329d682b4232c102600b5e7886df8ffdcaf9e26#example-grpc-health-checking-on-kubernetes) Kubernetes 的 "exec" 探针，在容器内调用 "grpc\_health\_probe" 工具。

这种情况下，执行 "grpc\_health\_probe" 会通过 `localhost` 调用你的 gRPC 服务器，因为它们处在同一个 Pod 里。

下图是这套 exec 探针的调用路径——探针不经过网络，只在 Pod 内部闭环：

![kubelet 的 exec 探针在容器内拉起 grpc_health_probe，后者通过 localhost 调用同 Pod 的 gRPC 服务，读的是应用自己上报的健康状态。](/images/posts/kubernetes/239-health-checking-grpc-servers-on-kubernetes/02-exec-probe-flow.svg)

## 下一步

**grpc-health-probe** 项目还很早期，需要你的反馈。它支持多种特性，比如与 TLS 服务器通信，以及可配置的连接超时和 RPC 超时。

如果你今天正在 Kubernetes 上跑 gRPC 服务器，可以试试 gRPC Health Protocol，在部署里用上 grpc-health-probe，并[给出反馈](https://github.com/grpc-ecosystem/grpc-health-probe/)。

## 延伸阅读

- 协议：[GRPC Health Checking Protocol](https://github.com/grpc/grpc/blob/v1.15.0/doc/health-checking.md)（[health.proto](https://github.com/grpc/grpc/blob/v1.15.0/src/proto/grpc/health/v1/health.proto)）
- 文档：[Kubernetes liveness and readiness probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-probes/)
- 文章：[Advanced Kubernetes Health Check Patterns](https://ahmet.im/blog/advanced-kubernetes-health-checks/)

---

## 总结

- **探针能力分三层**：端口连通（`tcpSocket`）、HTTP 语义（`httpGet`）、应用自定义协议（`exec`）。gRPC 的健康语义只有第三层能覆盖，所以在 2018 年没有内建 gRPC 探针时，`exec` 是唯一不自欺欺人的选项。
- **标准化的是协议，不是实现**：gRPC 的 Health Checking Protocol 定义了 `Check()` 的输入输出，服务端只要实现它（各语言都有现成模块），客户端工具就可以通用；`grpc-health-probe` 是这个协议的一个通用客户端。
- **落地三步**：启用 health 模块 + 把 `grpc_health_probe` 打进镜像 + 用 exec 探针调用。因为探针和业务进程同 Pod，调用走 `localhost`，不需要 Service、不需要额外端口，也不受 NetworkPolicy 影响。
- **代价与边界**：每个镜像里多一个二进制，exec 探针会在容器内额外起进程（有 fork 开销，也被某些安全策略限制）；而且探针的语义完全取决于应用回报的状态，服务端如果永远返回 `SERVING`，探针也不会变聪明。
- **历史位置**：v1.23 起 Kubernetes 内建了 gRPC 探针，`grpc-health-probe` 的角色从「唯一方案」退成「老集群兼容方案」；但「协议统一 → 工具通用」这条思路仍然是理解所有健康检查设计的钥匙。

一句话概括：当平台没有提供你需要的探针类型时，先找一个标准协议，再找一个实现该协议的通用客户端，最后用 `exec` 把它挂进 kubelet。
