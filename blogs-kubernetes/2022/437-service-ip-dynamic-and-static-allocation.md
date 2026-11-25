# Kubernetes 1.24：避免 Service IP 地址分配冲突

> 原文标题：Kubernetes 1.24: Avoid Collisions Assigning IP Addresses to Services
> 原文链接：https://kubernetes.io/blog/2022/05/23/service-ip-dynamic-and-static-allocation/
> 发布日期：2022-05-23
> 原文作者：Antonio Ojea (Red Hat)

---

## 核心要点

- Kubernetes 1.24 新增 `ServiceIPStaticSubrange` 特性门控，把 ClusterIP 地址池切成「静态段」与「动态段」，从机制上避免静态 IP 被自动分配抢先占用。
- 静态段大小按 `min(max(16, cidrSize / 16), 256)` 计算：`/24` 只有 16 个，`/20` 与 `/16` 都是 256 个。
- 动态分配默认从**高位段**开始用，用尽后才回落到低位段；因此低位段在集群生命周期早期几乎不会被自动分配碰到。
- 典型收益对象是按约定 IP 部署的集群 DNS（如 Service 网段第 10 个地址 `10.96.0.10`），过去它可能因并发分配而创建失败。
- 该特性只降低冲突概率，不提供真正的「预留」语义；静态段内的地址仍可能被显式指定造成重复。
- 它只改变地址分配策略，不引入新的 API 字段；固定 IP 仍照旧通过 `spec.clusterIP` 指定。

## 导读

给集群 DNS 指定 `10.96.0.10` 这种「约定地址」，在老版本里是件靠运气的事：地址没有被预留，只要在这之前有别的 Service 被动态分配到这个 IP，DNS 服务就永远创建不出来。1.24 的做法很克制——不动分配算法，只把地址池划成两段，让动态分配到高位、静态预留留在低位。这篇文章把分段公式、三种典型网段的实际数字都算了一遍。读完你能判断自己的网段够不够用，以及为什么这个特性只是「大幅降低」而非「彻底消除」冲突。

---

在 Kubernetes 中，[Service](/docs/concepts/services-networking/service/) 是对一组 Pod 上运行的应用进行暴露的抽象方式。Service 可以拥有一个集群作用域的虚拟 IP 地址（使用 `type: ClusterIP` 的 Service）。客户端可以用这个虚拟 IP 连接，Kubernetes 随后会把流量负载均衡到该 Service 背后不同的 Pod 上。

## Service ClusterIP 是如何分配的？

Service 的 `ClusterIP` 可以按两种方式分配：

- **动态分配**：集群控制面从 `type: ClusterIP` Service 所配置的 IP 段中，自动挑选一个空闲 IP 地址。
- **静态分配**：你从 Service 所配置的 IP 段中，自行指定一个 IP 地址。

在整个集群范围内，每个 Service 的 `ClusterIP` 必须唯一。若试图创建一个指定了 `ClusterIP` 但该地址已被分配的 Service，就会返回错误。

## 为什么需要预留 Service Cluster IP？

有时你可能希望 Service 运行在众所周知的 IP 上，以便集群里其他组件和用户使用它们。

最好的例子是集群的 DNS Service。某些 Kubernetes 安装器会把 Service IP 段中的第 10 个地址分配给 DNS 服务。假定你的集群配置的 Service IP 段是 `10.96.0.0/16`，而你想让 DNS Service 的 IP 是 `10.96.0.10`，你就得这样创建 Service：

```
apiVersion: v1
kind: Service
metadata:
  labels:
    k8s-app: kube-dns
    kubernetes.io/cluster-service: "true"
    kubernetes.io/name: CoreDNS
  name: kube-dns
  namespace: kube-system
spec:
  clusterIP: 10.96.0.10
  ports:
  - name: dns
    port: 53
    protocol: UDP
    targetPort: 53
  - name: dns-tcp
    port: 53
    protocol: TCP
    targetPort: 53
  selector:
    k8s-app: kube-dns
  type: ClusterIP
```

但正如我前面解释的，IP 地址 `10.96.0.10` 并没有被预留；如果在这个 DNS Service 之前、或与它并行地创建了其他 Service 并触发动态分配，那么它们就有机会占用这个 IP，于是你的 DNS Service 会因冲突错误而创建失败。

> 💡 **译注**：冲突的根源是「静态指定」和「动态分配」共享同一份空闲地址空间，而分配器并不知道某个地址即将被某个还没创建出来的 Service 占用。在集群初始化阶段这个窗口尤其危险——各种 addon 是并发创建的，谁先被分配完全取决于时序。所以 Kubernetes 没有去做「预占」这种需要额外状态的机制，而是用空间分区把两类需求物理隔开，实现简单且无需额外 API。

## 如何避免 Service ClusterIP 冲突？

在 Kubernetes 1.24 中，你可以启用新的特性门控 `ServiceIPStaticSubrange`。开启后，Service 会使用另一种 IP 分配策略，从而降低冲突风险。

`ClusterIP` 段会按下述公式被分割：`min(max(16, cidrSize / 16), 256)`，即「永远不小于 16、也不大于 256，两者之间按比例递进」。

开启了该特性后，动态 IP 分配默认使用高位段，一旦高位段耗尽，才会使用低位段。这样用户就可以在低位段上做静态分配，而冲突风险很低。

下图对比三种典型网段下静态段与动态段的实际切分结果：

{{< figure src="/images/posts/kubernetes/437-service-ip-dynamic-and-static-allocation/01-static-vs-dynamic-band.svg"
    caption="ClusterIP 地址池的分段：静态段固定从段首开始，长度按 min(max(16, cidrSize/16), 256) 计算，其余全部留给动态分配。" >}}

示例如下：

#### Service IP CIDR 段：10.96.0.0/24

段大小：2^8 - 2 = 254
段偏移：`min(max(16, 256/16), 256)` = `min(16, 256)` = 16
静态段起点：10.96.0.1
静态段终点：10.96.0.16
段末尾：10.96.0.254

静态地址 16 个，动态地址 238 个。

#### Service IP CIDR 段：10.96.0.0/20

段大小：2^12 - 2 = 4094
段偏移：`min(max(16, 4096/16), 256)` = `min(256, 256)` = 256
静态段起点：10.96.0.1
静态段终点：10.96.1.0
段末尾：10.96.15.254

静态地址 256 个，动态地址 3838 个。

#### Service IP CIDR 段：10.96.0.0/16

段大小：2^16 - 2 = 65534
段偏移：`min(max(16, 65536/16), 256)` = `min(4096, 256)` = 256
静态段起点：10.96.0.1
静态段终点：10.96.1.0
段末尾：10.96.255.254

静态地址 256 个，动态地址 65278 个。

> 💡 **译注**：分段公式里的 `/ 16` 是拿整个 CIDR 的大小去除，而不是拿可用地址数。所以 `/20` 的 4096 除以 16 得到 256，恰好撞上 256 这个上限；而 `/16` 的 65536 除以 16 得到 4096，被上限截到 256。这也意味着无论网段多大，静态段最多只占 256 个地址——对绝大多数集群来说，够放 DNS、Ingress 之类的固定入口，但不足以当作通用的地址预留池。

## 参与 SIG Network

当前 SIG-Network 在 GitHub 上的 [KEP](https://github.com/orgs/kubernetes/projects/10) 与 [issue](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue+label%3Asig%2Fnetwork) 体现了该 SIG 的关注重点。

[SIG Network 例会](https://github.com/kubernetes/community/tree/master/sig-network)是一个友好、开放的场合，你可以在这里与社区建立联系、分享想法。期待听到你的声音！

---

## 总结

- **问题的本质是地址空间竞争**：静态指定与动态分配共用一份空闲池，而分配器无法预知「即将创建」的 Service，于是只能靠时序碰运气。
- **解法是空间分区而不是预留**：把地址池切成静态段与动态段，动态分配优先用高位段，冲突从「随时可能发生」降到「高位段耗尽后才可能发生」。
- **静态段大小有硬上限**：公式 `min(max(16, cidrSize / 16), 256)` 保证无论网段多大，静态段最多 256 个地址、最少 16 个。
- **小网段要留意**：`/24` 只有 16 个静态地址，如果集群里有多个按约定 IP 部署的组件（DNS、Ingress、监控），很容易不够用，此时应考虑换更大的 Service 网段。
- **它不是严格的预留语义**：静态段内的地址仍可能被另一个显式指定同 IP 的 Service 撞上，也仍可能在高位段耗尽后被动态分配取用。
- 一句话概括：用一条公式把 ClusterIP 池分成「人用的低段」和「机器用的高段」，让约定好的服务地址在集群启动的并发风暴里也能稳稳拿到。
