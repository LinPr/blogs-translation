# Kubernetes v1.26：流量工程的三项进展

> 原文标题：Kubernetes v1.26: Advancements in Kubernetes Traffic Engineering
> 原文链接：https://kubernetes.io/blog/2022/12/30/advancements-in-kubernetes-traffic-engineering/
> 发布日期：2022-12-30
> 原文作者：Andrew Sy Kim (Google)

---

## 核心要点

- v1.26 一次推进三个流量工程特性：Service `internalTrafficPolicy` 支持与 EndpointSlice 终止条件一同 GA，kube-proxy 的 `ProxyTerminatingEndpoints` 转 Beta 并默认启用。
- `ProxyTerminatingEndpoints` 解决的是 `externalTrafficPolicy: Local` 下滚动更新丢流量的问题：节点只剩终止中 Pod 时，kube-proxy 按 readiness 继续转发，同时主动让健康检查 NodePort 失败。
- EndpointSlice 新增 `serving` 与 `terminating` 两个条件：`serving` 在 Pod 终止期间仍可为 `true`，而 `ready` 出于兼容性对终止中 Pod 恒为 `false`。
- EndpointSlice API 的消费者（kube-proxy、Ingress Controller）可据此区分「正在退出但仍能服务」和「已不可用」，实现连接排空。
- `internalTrafficPolicy: Local` 让集群内访问 ClusterIP 的流量只走本节点端点，代价是**没有本地端点时 kube-proxy 直接丢包**。

## 导读

这篇文章讲的是「滚动更新时为什么还会丢请求」这个老问题，以及 Kubernetes 1.26 用什么机制把它补上。答案不是简单地把流量继续发给正在终止的 Pod，而是同时做两件事：按 readiness 继续转发既有流量，主动让健康检查端口失败、把新连接从该节点引开。支撑这个能力的，是 EndpointSlice 新增的 `serving` / `terminating` 条件——它们第一次让 API 能表达「Pod 正在退出，但此刻还能服务」。文章还顺带把「节点本地流量」的对称优化 `internalTrafficPolicy` 讲完，以及它那个必须警惕的前提。

---

Kubernetes v1.26 在网络流量工程上有重大进展：两个特性（Service 内部流量策略支持、EndpointSlice 终止条件）转为 GA，第三个特性（Proxy 处理终止端点）转入 Beta。这些增强的组合旨在解决当下人们在流量工程中遇到的短板，并为未来解锁新能力。

## 滚动更新期间负载均衡器造成的流量丢失

在 Kubernetes v1.26 之前，当把 `externalTrafficPolicy` 字段设为 `Local` 时，集群可能在滚动更新期间经历来自 Service 负载均衡器的[流量丢失](https://github.com/kubernetes/kubernetes/issues/85643)。这里牵涉的部件很多，所以先快速概览一下 Kubernetes 如何管理负载均衡器会有帮助。

在 Kubernetes 中，可以创建 `type: LoadBalancer` 的 Service，用负载均衡器把应用暴露到外部。负载均衡器的具体实现因集群和平台而异，但 Service 提供了一个通用的抽象来表示该负载均衡器，在所有 Kubernetes 安装中保持一致。

```
apiVersion: v1
kind: Service
metadata:
  name: my-service
spec:
  selector:
    app.kubernetes.io/name: my-app
  ports:
    - protocol: TCP
      port: 80
      targetPort: 9376
  type: LoadBalancer
```

在底层，Kubernetes 会为该 Service 分配一个 NodePort，kube-proxy 随后用它来提供从 NodePort 到 Pod 的网络数据通路。之后，某个控制器会把集群中所有可用节点加入负载均衡器的后端池，并以该 Service 指定的 NodePort 作为后端的 target port。

{{< figure src="/images/posts/kubernetes/485-advancements-in-kubernetes-traffic-engineering/01-lb-path.svg"
    caption="LoadBalancer 型 Service 的典型数据通路：外部负载均衡器把节点 NodePort 当作后端，再由 kube-proxy 转发到 Pod。" >}}

为 Service 设置 `externalTrafficPolicy: Local` 往往是有益的，可以避免流量在「没有健康 Pod 的节点」与「有健康 Pod 的节点」之间多跳。使用 `externalTrafficPolicy: Local` 时，会额外分配一个 NodePort 用于健康检查，从而把不含健康 Pod 的节点排除在负载均衡器的后端池之外。

流量丢失的一种典型场景是：某个节点上该 Service 的所有 Pod 都没了，但外部负载均衡器还没探测过健康检查 NodePort。这种情况发生的概率很大程度上取决于负载均衡器配置的健康检查间隔。间隔越大，越容易发生——即使 kube-proxy 已经移除了该 Service 的转发规则，负载均衡器仍会继续把流量发到该节点。当 Pod 在滚动更新期间开始终止时也会出现同样的情况。由于 Kubernetes 不把终止中的 Pod 视为「Ready」，滚动更新期间某个节点上只剩终止中 Pod 时，流量就可能丢失。

从 Kubernetes v1.26 开始，kube-proxy 默认启用 `ProxyTerminatingEndpoints` 特性，在「流量本来会被丢弃」的场景下，自动为终止中的端点提供故障转移与路由。更具体地说，在滚动更新中、某节点只剩终止中 Pod 时，kube-proxy 会依据这些 Pod 的 readiness 把流量路由过去。此外，如果只剩终止中的 Pod 可用，kube-proxy 会主动让健康检查 NodePort 失败。这样一来，kube-proxy 就告知外部负载均衡器：不应再向该节点发送新连接，但已有连接的请求会被优雅处理。

下图对比启用前后的行为差异：

{{< figure src="/images/posts/kubernetes/485-advancements-in-kubernetes-traffic-engineering/02-terminating-endpoints.svg"
    caption="ProxyTerminatingEndpoints 的双重动作：一边把流量继续送给终止中的 Pod，一边让健康检查失败，把新连接从该节点引开。" >}}

### EndpointSlice 条件

为了支撑 kube-proxy 的这一新能力，EndpointSlice API 为端点引入了新的条件：`serving` 与 `terminating`。

`serving` 条件在语义上等同于 `ready`，区别在于它在 Pod 终止期间可以是 `true` 或 `false`；而 `ready` 出于兼容性原因，对终止中的 Pod 始终为 `false`。`terminating` 条件对正在终止的 Pod（`deletionTimestamp` 非空）为 true，否则为 false。

这两个条件的加入，让该 API 的使用方能够理解此前无法表达的 Pod 状态。例如，我们现在可以跟踪「处于 ready / not ready 状态、同时正在终止」的 Pod。

EndpointSlice API 的消费者（如 kube-proxy 与 Ingress Controller）现在可以利用这些条件来协调连接排空事件：继续为既有连接转发流量，同时把新连接改路由到其他未终止的端点。

> 💡 **译注**：为什么不能直接把终止中 Pod 的 `ready` 改成 `true` 了事？因为 `ready` 是一个被广泛依赖的既有语义——Service 的端点筛选、就绪探针驱动的编排、大量第三方控制器都假设「terminating ⇒ not ready」。改动它等于悄悄改变无数系统的行为。所以新增 `serving` 来承载更精确的语义，把兼容性包袱留在旧字段上。这也解释了为什么 v1.26 的三项改动必须一起看：`serving` / `terminating` 是数据模型，`ProxyTerminatingEndpoints` 是消费该模型的行为，缺一半都不成立。

## 优化节点内部流量

与 Service 可以通过 `externalTrafficPolicy: Local` 为外部来源的流量省掉多余跳转类似，Kubernetes 现在支持 `internalTrafficPolicy: Local`，为集群内发起的流量提供同样的优化，具体是指以 Service Cluster IP 为目的地址的流量。该特性在 Kubernetes v1.24 转入 Beta，在 v1.26 转为 GA。

Service 的 `internalTrafficPolicy` 字段默认为 `Cluster`，此时流量被随机分发到所有端点。

当 `internalTrafficPolicy` 设为 `Local` 时，只有当存在与同一节点本地可用的端点时，kube-proxy 才会转发该 Service 的内部流量。

{{< figure src="/images/posts/kubernetes/485-advancements-in-kubernetes-traffic-engineering/03-internal-traffic-policy.svg"
    caption="internalTrafficPolicy 的两种取值：Cluster 随机分发到全部端点，Local 只走本节点端点且在无本地端点时丢包。" >}}

#### 注意：

使用 `internalTrafficPolicy: Local` 时，如果没有可用的本地端点，kube-proxy 会丢弃流量。

## 参与其中

如果你对 Kubernetes 流量工程未来的讨论感兴趣，可以通过以下方式参与 SIG Network：

- Slack：[#sig-network](https://kubernetes.slack.com/messages/sig-network)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-network)
- [开放的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnetwork)
- [双周例会](https://github.com/kubernetes/community/tree/master/sig-network#meetings)

---

## 总结

- **三个特性是一套组合拳**：EndpointSlice 的 `serving` / `terminating` 提供数据模型，`ProxyTerminatingEndpoints` 消费它完成滚动更新期间的故障转移，`internalTrafficPolicy` 把同样的「不跨节点」优化带到集群内部。
- **`serving` 不是 `ready` 的别名**：`ready` 对终止中 Pod 恒为 `false` 是契约，`serving` 才是能表达「正在退出但仍能服务」的新字段。
- **v1.26 起 `ProxyTerminatingEndpoints` 默认开启**，`externalTrafficPolicy: Local` 的滚动更新丢流量问题在默认配置下即被缓解，不必额外操作。
- **`Local` 策略永远伴随可用性权衡**：外部流量依赖健康检查排除节点，内部流量则干脆「无本地端点即丢包」——用之前确认你的拓扑里总有本地副本。
- **健康检查间隔仍是外部流量丢包的主因**：即使有 `ProxyTerminatingEndpoints` 兜底，缩短 LB 的探测间隔依然是最直接的保险。
