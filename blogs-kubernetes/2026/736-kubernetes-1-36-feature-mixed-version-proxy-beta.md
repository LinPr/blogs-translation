# Kubernetes v1.36：混合版本代理（Mixed Version Proxy）晋级 Beta

> 原文标题：Kubernetes v1.36: Mixed Version Proxy Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2026/05/15/kubernetes-1-36-feature-mixed-version-proxy-beta/
> 发布日期：2026-05-15
> 原文作者：Richa Banker（Google）

---

## 核心要点

- `Mixed Version Proxy`（MVP）在 v1.36 晋级 Beta 并**默认启用**，门控仍是 `UnknownVersionInteroperabilityProxy`。
- 它解决的是滚动升级期间的真实故障：请求落到不提供该资源的旧 API server 上会返回错误的 `404 Not Found`，可能诱发误回收或命名空间删除阻塞。
- Beta 版把「谁提供哪些资源」的判断依据从 `StorageVersion API` 换成了 `Aggregated Discovery`，顺带覆盖了此前不支持的 CRD 与聚合 API。
- 新增 `Peer-Aggregated Discovery`：discovery 请求会合并所有活跃对等节点的视图，客户端看到的 API 列表与它连到哪台 API server 无关。
- `--peer-ca-file` 是**必须手动配置**的一项，缺了它代理会因 TLS 校验失败而完全走不通；`--peer-advertise-ip/-port` 在复杂网络下强烈建议显式指定。

## 导读

高可用控制面升级期间，集群里同时跑着不同版本的 API server，它们服务的 API 集合并不相同。过去请求打错了节点就只能拿到 404，而这个 404 是「骗人的」——资源明明在集群里。MVP 的出现让旧节点把请求转给有能力处理的对等节点。这篇博客讲了三件事：v1.28 的 Alpha 实现留下了哪些坑、v1.36 用聚合发现替换 StorageVersion API 之后补齐了什么、以及升级前你必须先配好哪个 flag。

---

回溯到 Kubernetes 1.28，我们曾在一篇[过往博客](/blog/2023/08/28/kubernetes-1-28-feature-mixed-version-proxy-alpha/)中，以 Alpha 特性（特性门控 `UnknownVersionInteroperabilityProxy`）的形式介绍了 `Mixed Version Proxy (MVP)`。它的目标简单却关键：让集群升级更安全，确保针对旧 API server 尚不认识的资源的请求，被正确路由到较新的对等 API server，而不是返回一个错误的 `404 Not Found`。

我们很高兴地宣布，混合版本代理在 Kubernetes 1.36 中晋级 Beta，并将默认启用！自首次发布以来，该特性已大幅演进，补齐了关键空白并现代化了架构。

下面我们来看这个特性如何演变，以及你需要了解什么才能在集群中用好它。

## 我们要解决什么问题？

在一个正在进行升级的高可用控制面中，常常会有运行不同版本的 API server。这些 server 可能服务不同的 API 集合（Group、Version、Resource）。

没有 MVP 时，如果客户端请求落在一台不提供所请求资源的 API server 上（例如升级中引入的新 API 版本），该 server 会返回 `404 Not Found`。这在技术上是不正确的，因为资源在集群里是可用的，只是不在那台特定的 server 上。这会带来严重的副作用，比如误执行垃圾回收，或阻塞命名空间删除。

MVP 通过把请求代理给能服务它的对等 API server 来解决这个问题。

下图是一次转发的完整路径：

{{< figure src="/images/posts/kubernetes/736-kubernetes-1-36-feature-mixed-version-proxy-beta/01-proxy-path.svg" caption="旧 API server 判定无法本地服务后，从发现缓存里找到有能力处理的对等节点，代理请求并转发响应。" >}}

## 自 1.28 以来它如何演变

最初的 Alpha 实现是很好的概念验证，但存在一些限制，且依赖较旧的机制。以下是我们为 Beta 做的现代化改造：

1. 从 StorageVersion API 到聚合发现（Aggregated Discovery）
   在 Alpha 版本中，API server 依靠 `StorageVersion API` 判断哪些对等节点服务哪些资源。这种做法虽然可用，但有一个显著限制：`StorageVersion API` 尚不支持 CRD 和聚合 API。
   到 Beta，我们已经用 `Aggregated Discovery` 替换了对 `StorageVersion API` 调用的依赖。API server 现在使用聚合发现数据来动态了解对等节点的能力。
2. 缺失的那块：对等聚合发现（Peer-Aggregated Discovery）
   [1.28 的博客](/blog/2023/08/28/kubernetes-1-28-feature-mixed-version-proxy-alpha/)指出了一个显著空白：虽然我们能代理资源请求，但 discovery 请求仍然只显示本地 API server 所知道的内容。
   在 1.36 中，我们加入了对 `Peer-Aggregated Discovery` 的支持！现在，当客户端执行 discovery（例如列出可用 API）时，API server 会把自己的本地视图与所有活跃对等节点的发现数据合并。这为客户端提供了整个集群范围内所有可用 API 的完整、统一视图，无论它连接到哪台 API server。

下图是合并过程：

{{< figure src="/images/posts/kubernetes/736-kubernetes-1-36-feature-mixed-version-proxy-beta/02-peer-discovery.svg" caption="API server 取本地视图与各对等节点视图，确定性排序后拼成一份统一发现文档返回给客户端。" >}}

虽然对等聚合发现将成为默认行为（注意：只有在设置了 `--peer-ca-file` flag 时对等聚合发现才会启用，否则 server 会退回到只展示本地 API），但有些场景下你需要只查看当前所连接的那台 API server 提供的资源。你可以在请求的 `Accept` 头里加上 `profile=nopeer` 参数来获得这种非聚合视图（例如 `Accept: application/json;g=apidiscovery.k8s.io;v=v2;as=APIGroupDiscoveryList;profile=nopeer`）。

> 💡 **译注**：为什么从 `StorageVersion API` 换成 `Aggregated Discovery` 是个质变，而不只是换了个数据源？`StorageVersion API` 为每个资源额外维护一份对象，只有内建资源才有；CRD 和聚合 API 从设计上就不在那个体系里，所以 Alpha 时代的 MVP 对它们等于完全失效——而恰恰是 CRD 最容易出现「新版本加了新 API，旧节点不认识」的情况。聚合发现本来就是 API server 对外暴露的发现文档机制，复用它等于把「谁有什么」的判断建立在一条既有、且对所有 API 类型都成立的通道上。

## 必需的配置

虽然特性门控会默认启用，但它需要设置若干 flag 才能让对等 API server 之间安全通信。为了正常运作，请确认你的 API server 配置了以下 flag：

- `--feature-gates=UnknownVersionInteroperabilityProxy=true`：这在 1.36 中已是默认值，但确认一下为好
- `--peer-ca-file=<path-to-ca>`：[关键] 这是必需的 flag。你必须提供 CA bundle，源 API server 将用它来验证目标对等 API server 的服务证书。没有它，代理会因 TLS 校验错误而失败。
- `--peer-advertise-ip` 和 `--peer-advertise-port`：这两个 flag 用于设置对等节点访问本 API server 时应使用的网络地址。若不设置，则使用 `--advertise-address` 或 `--bind-address` 的值。如果你的网络拓扑比较复杂、API server 之间通过特定内部网卡通信，强烈建议显式设置这两个 flag。

### 用 `kubeadm` 配置

如果你用 `kubeadm` 管理集群，可以在 `ClusterConfiguration` 文件里配置这些 flag：

```yaml
apiVersion: kubeadm.k8s.io/v1beta4
kind: ClusterConfiguration
apiServer:
  extraArgs:
    peer-ca-file: "/etc/kubernetes/pki/ca.crt"
    # peer-advertise-ip 与 port 按需设置
```

## 行动建议

如果你运行的是多 master 集群并定期升级，混合版本代理是一项重大的安全性改进。随着它在 1.36 中成为默认，我们建议你：

1. 检查你的 API server flag，确保 `--peer-ca-file` 设置正确。
2. 在准备升级到 1.36 的过程中，先在 staging 环境测试该特性。
3. 向 SIG API Machinery 反馈你的体验（[Slack](https://kubernetes.slack.com/messages/sig-api-machinery/)、[邮件列表](https://groups.google.com/g/kubernetes-sig-api-machinery)，或[参加 SIG API Machinery 会议](https://github.com/kubernetes/community/tree/master/sig-api-machinery#meetings)）。

---

## 总结

- **它修的是一个「错误的错误码」**：404 在单节点视角下没错，在集群视角下是错的；MVP 把单节点视角升级成集群视角，副作用是避免了误 GC 和卡住的名字空间删除。
- **Beta 的真正改动是发现机制**：从 `StorageVersion API` 迁到聚合发现，才让 CRD 和聚合 API 也被覆盖——而这正是最容易踩坑的一类资源。
- **发现也要跨节点**：只代理资源请求而不合并 discovery，客户端仍然会看到一个残缺的 API 列表；`Peer-Aggregated Discovery` 补上了这一半。
- **`--peer-ca-file` 是硬门槛**：不配置不只是「功能降级」，而是对等聚合发现整体退回本地视图、代理因 TLS 校验失败——升级前先查这一项。
- **需要单节点视角时用 `profile=nopeer`**：排查「为什么这台 server 认为某 API 不存在」时，非聚合视图比统一视图更有用。
- 一句话：v1.36 让「连到哪台 API server」不再影响你看到的集群 API 全貌。
