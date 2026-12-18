# Kubernetes 1.28：让集群升级更安全的新（Alpha）机制

> 原文标题：Kubernetes 1.28: A New (alpha) Mechanism For Safer Cluster Upgrades
> 原文链接：https://kubernetes.io/blog/2023/08/28/kubernetes-1-28-feature-mixed-version-proxy-alpha/
> 发布日期：2023-08-28
> 原文作者：Richa Banker (Google)

---

## 核心要点

- 混合版本代理（Mixed Version Proxy）在 1.28 以 Alpha 引入，解决升级期间「请求落到不知道该资源的旧 apiserver 上、返回错误 404」的问题。
- 机制是聚合层（aggregation layer）handler chain 里新增的过滤器：发现请求的 GVR 本机不认识时，按 `ServerStorageVersion` 记录的同伴地址转发。
- 新增请求头 `X-Kubernetes-APIServer-Rerouted: true` 标记「已被转发过一次」，收到该头的 apiserver 不再二次转发，防止环路。
- 同伴地址取 `--advertise-address`，未设置则退回 `--bind-address`；网络受限时可用新旗标 `--peer-advertise-ip` / `--peer-advertise-port` 显式指定。
- 启用需要三件事：`UnknownVersionInteroperabilityProxy` 门控、`--peer-ca-file`（无默认值，必填）、可被同伴访问的地址与端口。
- 转发失败（网络不可达、或注册信息尚未落到 `ServerStorageVersion` 的竞态）时返回 503 而非 404；Alpha 阶段尚不覆盖 discovery 请求。

## 导读

集群滚动升级时，总会存在一段「新旧 apiserver 并存」的窗口。这段时间里各 apiserver 认识的 API 集合并不相同，而 Service 负载均衡并不知道这一点，于是请求可能被送到一个尚未升级、根本不认识该资源的旧实例上，得到 404。404 不只是「没找到」那么简单——控制器会把 404 当作「资源已被删除」来处理，进而可能错误地阻塞 namespace 删除，或把对象误判为需要垃圾回收。这篇文章介绍的混合版本代理给 apiserver 内部加了一层「你认不出就转发给认得出的同伴」的机制，并讨论了如何避免无限转发、如何确定同伴地址，以及 Alpha 版本还缺什么。

---

本文介绍*混合版本代理*（mixed version proxy），这是 Kubernetes 1.28 中的新 Alpha 特性。当集群中存在多个不同版本的 API server 时，混合版本代理能让针对某个资源的 HTTP 请求由正确的 API server 处理。例如，这在集群升级期间很有用，在滚动更新集群控制面的运行时配置时同样有用。

## 它解决了什么问题？

集群升级时，处于不同版本的 kube-apiserver 所能提供的内置资源集合（group、version、resource）并不相同。此时发出的资源请求可能由任意一个可用的 apiserver 处理，于是可能落到一个不认识所请求资源的 apiserver 上；结果就是返回一个并不正确的 404 not found 错误。更严重的是，错误地返回 404 可能引发严重后果，例如 namespace 删除被错误地阻塞，或者对象被误判为需要垃圾回收。

## 我们怎么解决？

新特性「混合版本代理」让 kube-apiserver 具备这样的能力：把请求代理给一个认识所请求资源的同伴 kube-apiserver，由它来处理。为此，API server 的聚合层在 handler chain 中新增了一个过滤器。

1. handler chain 中的新过滤器会检查请求涉及的 group/version/resource 是否为本 apiserver 所不认识（使用已有的 [StorageVersion API](https://github.com/kubernetes/kubernetes/blob/release-1.28/pkg/apis/apiserverinternal/types.go#L25-L37) 判断）。如果是，它就把请求代理给 `ServerStorageVersion` 对象中列出的某个 apiserver。如果被选中的同伴 apiserver 未能响应（原因可能是网络连通性，也可能是「请求到达」与「控制器把该 apiserver-resource 信息注册进 `ServerStorageVersion` 对象」之间的竞态），则返回错误 503（"Service Unavailable"）。
2. 为了防止请求被无限代理下去，一旦判定请求无法由原 API server 处理，就会在原始请求上添加一个（v1.28 新增的）HTTP 头 `X-Kubernetes-APIServer-Rerouted: true`。把它置为 true 表示原 API server 无法处理该请求、因此它应当被代理。如果目标同伴 API server 看到这个头，它就绝不会再继续转发该请求。
3. 为了设定同伴 kube-apiserver 代理请求时使用的网络位置，会取 `--advertise-address` 传入的值；若未指定 `--advertise-address`，则取 `--bind-address` 旗标的值。如果用户的网络配置不允许同伴 kube-apiserver 之间用这些旗标里的地址通信，可以选择用本特性引入的 `--peer-advertise-ip` 与 `--peer-advertise-port` 旗标传入正确的同伴地址。

下图是一次「请求被转给正确 apiserver」的完整路径：

![混合版本代理的转发路径：新版 apiserver 不认识请求的 GVR 时，查询 ServerStorageVersion 找到认识的同伴，加上表示已改道的请求头再转发；带该头的请求不会被二次转发，因此不会形成环路。](/images/posts/kubernetes/532-kubernetes-1-28-feature-mixed-version-proxy-alpha/01-reroute-path.svg)

## 如何启用这个特性？

启用该特性需要以下步骤：

- 下载[最新的 Kubernetes 项目](https://kubernetes.io/releases/download/)（版本 `v1.28.0` 或更高）
- 在 kube-apiserver 上用命令行旗标 `--feature-gates=UnknownVersionInteroperabilityProxy=true` 打开特性门控
- 用 kube-apiserver 上的 `--peer-ca-file` 旗标传入 CA bundle，源 kube-apiserver 用它来认证目标 kube-apiserver 的服务证书。注意：这是该特性工作需要的一个必需旗标，该旗标没有默认值。
- 传入本机 kube-apiserver 正确的 IP 与端口，供同伴在代理请求时连接本 apiserver。启动时给 kube-apiserver 加上 `--peer-advertise-ip` 和 `peer-advertise-port` 旗标。若未设置，则使用传给 `--advertise-address` 或 `--bind-address` 的值；如果这些也都没设置，则使用宿主机的默认网卡地址。

## 还缺什么？

目前我们只在判定需要时，把资源请求代理给同伴 kube-apiserver。接下来需要解决这类场景下 discovery 请求如何处理。我们计划在 Beta 中提供以下能力：

- 跨所有 kube-apiserver 的合并 discovery
- 对发往同伴 kube-apiserver 的网络连接使用 egress dialer

> 💡 **译注**：为什么 discovery 请求要单独处理？`kubectl api-resources`、`kubectl get` 的补全、以及大量控制器启动时的 RESTMapper 初始化，都依赖 `/api`、`/apis` 这类 discovery 端点。这些端点返回的是「这个 apiserver 认识什么」的列表，本身没有 GVR 可查，所以第一步过滤器那套「认不出就转发」的逻辑根本无从触发。只有把多个版本的 discovery 结果合并成一个并集，客户端在升级窗口内才不会看到资源「时有时无」。同理，指到同伴的连接默认走集群网络，用 egress dialer 才能套上统一的出网策略与代理配置。

## 我怎样才能了解更多？

- 阅读[混合版本代理文档](https://kubernetes.io/docs/concepts/architecture/mixed-version-proxy/)
- 阅读 [KEP-4020: Unknown Version Interoperability Proxy](https://github.com/kubernetes/enhancements/tree/master/keps/sig-api-machinery/4020-unknown-version-interoperability-proxy)

## 我如何参与？

在 [Slack](https://slack.k8s.io/) 上找我们：[#sig-api-machinery](https://kubernetes.slack.com/messages/sig-api-machinery)，或通过[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-api-machinery)。

衷心感谢在本特性的设计、实现与评审中提供帮助的贡献者：Daniel Smith、Han Kang、Joe Betz、Jordan Liggit、Antonio Ojea、David Eads 和 Ben Luddy！

---

## 总结

- **它治的是 404，不是 503**。旧行为的危险在于「不认识」被表达成了「不存在」，控制器据此做出删除、回收之类的动作；新行为把「我这里没有，但别人可能有」显式表达为一次转发。
- **防止环路靠一个请求头**。`X-Kubernetes-APIServer-Rerouted: true` 相当于 TTL 只有一跳的标记，收到即停止转发，实现简单且不需要中心化的状态。
- **地址解析有三层回退**：`--peer-advertise-ip/--peer-advertise-port` → `--advertise-address` → `--bind-address` → 默认网卡。在 NAT、多网卡或 kube-apiserver 前面挂 LB 的环境里，必须显式指定，否则同伴之间连不上。
- **`--peer-ca-file` 没有默认值**，这是最容易漏掉的一步；漏了特性整体不工作。
- 边界很明确：Alpha 只管资源请求，discovery 尚未合并。升级期间 `kubectl` 看到的资源列表仍可能随所处 apiserver 不同而变化，Beta 才会解决。
