# Kubernetes 出站（egress）网络策略指南

> 原文标题：Guide to Kubernetes egress network policies
> 原文链接：https://www.cncf.io/blog/2020/02/10/guide-to-kubernetes-egress-network-policies/
> 发布日期：2020-02-10
> 原文作者：Viswajith Venugopal（原文发布于 StackRox）

---

## 核心要点

- NetworkPolicy 是白名单模型：一个 Pod 一旦被任何 egress 策略选中就进入「隔离」状态，此后只有被某条 egress 规则显式放行的流量才能出去。
- 先做 ingress 再做 egress：同时上手时无法区分连接被哪一侧拦下；且 egress 更难运维，因为「Pod 会连到哪些外部端点」在实践中远比「谁会连进 Pod」难枚举。
- 起手式是每个 namespace 一条 `default-deny-all-egress`，但示例策略默认放行任意 IP 的 53 端口以保 DNS——这也意味着它防不住走 53 端口的数据外泄。
- 只放行必要出站：用 `networking/allow-internet-egress: "true"` 这类标签定向给需要的 Pod 开 Internet，再按 CIDR 与端口逐步收紧。
- 每条 ingress 规则都要在 egress 方向补一条镜像规则：把 `podSelector` 搬到 `egress.to.podSelector`，把 `ingress.from.podSelector` 提为新的 `podSelector`；跨 namespace 场景还要交换 `namespaceSelector` 与 `metadata.namespace`。

## 导读

这篇回答的是「已经做完入站策略之后，怎么做才能把出站也管住而不把应用弄挂」。作者先讲清 NetworkPolicy 的隔离语义（白名单、单向、ingress 与 egress 独立评估），再指出为什么出站比入站难：部署会调一堆外部服务、且必须能连 DNS。然后给出三步落地法——默认拒绝全部出站、按标签显式放行 Internet、为每条 ingress 规则构造镜像的 egress 规则。读完你能照着写出第一套 egress 策略，也知道它在数据外泄防护上的边界在哪。

---

几个月前我们发布了一份[设置 Kubernetes 网络策略的指南](https://www.stackrox.com/post/2019/04/setting-up-kubernetes-network-policies-a-detailed-guide/)，那份指南只聚焦入站（ingress）网络策略。这篇续篇讲如何增强网络策略，把允许的出站（egress）也一并控制起来。

### 简要回顾：什么是网络策略

网络策略在 Kubernetes 中用于规定各组 Pod 之间、以及 Pod 与外部网络端点之间允许如何通信。可以把它们理解为 Kubernetes 版的防火墙。与大多数 Kubernetes 对象一样，网络策略极其灵活且强大——如果你确切知道应用中各服务的通信模式，就能用网络策略把通信限制到「刚好够用、不多一条」。

### 入站与出站

网络策略既能规定允许进入 Pod 的流量，也能规定允许从 Pod 出去的流量。这些规则的行为符合直觉：

- 从集群外部网络端点*到*某个 Pod 的流量，若允许该端点入站到该 Pod，则放行。
- 从某个 Pod *到*集群外部网络端点的流量，若允许该 Pod 出站到该端点，则放行。
- 从一个 Pod（A）到另一个 Pod（B）的流量，当且仅当允许 **从** A **到** B 出站、且允许 **到** B **从** A 入站时才放行。注意控制是单向的——若希望 B 能主动向 A 发起连接，则必须允许 **从** B **到** A 出站、以及 **到** B **从** A 入站。

> 💡 **译注**：为什么「单向」这一点最容易错？很多人以为给 A、B 之间写了策略就是双向放行，实际上 NetworkPolicy 描述的是「这条连接的方向」，而 TCP 连接虽然由发起方单向建立，之后的数据是双向流动的。所以在 A→B 的场景里只需 A 的 egress + B 的 ingress；一旦 B 也要主动连 A（比如回调、gRPC 双向流），就必须再补一组反方向的规则。返回包不算新的连接，不需要额外放行。

### 先设置入站策略！

先说最要紧的：我们建议先把入站网络策略配好、跑顺，再来设置出站网络策略。

为什么？第一，不同时做两件事更简单，否则一旦某个网络连接被拦，你很难判断是入站还是出站配置导致的。第二，也是更重要的一点，出站网络策略通常更难运维——限制出站常常会以意想不到的方式弄挂应用。搞清楚「我们预期哪些网络端点会连进某个 Pod」通常相对直接，但实践中搞清楚「某个 Pod 会连到哪些网络端点」要难得多。这个挑战来自两方面：

1. 部署往往会在正常运作中查询一堆外部服务。取决于它们访问这些服务时如何处理超时（例如是尽力而为还是硬失败），功能可能以细微且难以观测的方式受影响。
2. 部署必须能访问 DNS 服务器，才能访问其他任何东西——除非它们直接用 IP 访问服务。

要设置入站策略，可以参考我们前面提到的那份[指南](https://www.stackrox.com/post/2019/04/setting-up-kubernetes-network-policies-a-detailed-guide)。

### 为出站隔离你的 Pod

每条网络策略都有一个 `podSelector` 字段，用于选中一组（零个或多个）Pod。当一个 Pod 被某条网络策略选中时，我们就说这条策略作用于它。

进一步说，每条网络策略可以作用于入站、出站或两者，取决于 `policyTypes` 字段的取值（如果 YAML 里没写这个字段，它的值会根据策略中是否存在 ingress 与 egress 规则来推导；由于推导逻辑比较微妙，我们建议始终显式写出）。

下文我们用「出站网络策略」指代任何作用于出站的网络策略（不论它是否同时作用于入站）。

默认情况下，如果*没有*任何出站网络策略作用于某个 Pod，该 Pod 在出站方向上是*非隔离*的。（注意隔离状态对入站和出站是分别评估的；一个 Pod 可能两者都不隔离、只隔离其一，或两者都隔离。）当 Pod 在出站方向非隔离时，允许从该 Pod 发出所有出站流量。

一旦有一条出站网络策略作用于某个 Pod，该 Pod 在出站方向上就变为*隔离*。对于被隔离的 Pod，只有当作用于它的至少一条出站网络策略允许时，出站流量才被放行（也就是说，网络策略是纯白名单模型）。

因此，设置出站网络策略的第一步，就是为出站隔离你的 Pod。我们建议从应用一条「默认全部拒绝」策略开始，它会为出站隔离*所有* Pod。

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all-egress
spec:
  podSelector: {}
  egress:
  - to:
    ports:
    - protocol: TCP
      port: 53
    - protocol: UDP
      port: 53
  policyTypes:
  - Egress
```

注意这条策略默认允许连接任意 IP 的 53 端口，以便完成 DNS 查询。因此，它能防住意外的非预期出站，但并不是对抗数据外泄的通用防护——攻击者完全可以把数据外泄到 53 端口。

如果你确切知道 Pod 会使用哪些 DNS 服务器，可以进一步收窄这个访问范围。

例如，要把 DNS 限定为只用 `kube-dns` 服务，可以这样做：

1. 给 `kube-system` namespace 打**标签**：`kubectl label namespace kube-system networking/namespace=kube-system`
2. **应用**以下网络策略：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all-egress
spec:
  podSelector: {}
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          networking/namespace: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: TCP
      port: 53
    - protocol: UDP
      port: 53
  policyTypes:
  - Egress
```

**重要提示**：由于网络策略是 namespace 级资源，你需要为每个 namespace 分别创建这条策略。可以逐个 namespace 执行

```bash
kubectl -n <namespace> create -f <filename>
```

来完成。**除非你很清楚自己在做什么，否则不要把它应用到 kube-system namespace，那可能破坏集群功能。**

### 为需要访问 Internet 的 Pod 显式放行出站

如果每个 namespace 里只放了一条 `default-deny-all-egress`，那么你的所有 Pod 都无法访问 Internet；但大多数应用里至少有一部分 Pod 需要访问。要允许这种需求，一种做法是约定一些标签，把它们打到允许访问 Internet 的 Pod 上，再创建一条针对这些标签的网络策略。例如下面这条网络策略允许带 `networking/allow-internet-egress=true` 标签的 Pod 访问所有网络端点（包括集群外部的端点）。同样要注意，和上一节一样，你必须为每个 namespace 都创建这条策略：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: internet-egress
spec:
  podSelector:
    matchLabels:
      networking/allow-internet-egress: "true"
  egress:
  - {}
  policyTypes:
  - Egress
```

如果要一套更严格锁定的策略，理想情况下你还会指定更细粒度的 CIDR 段，并显式列出允许的端口和协议。不过这条策略已经是个不错的起点，安全性远高于默认状态。

### 显式放行必要的 Pod 间通信

如果你先为入站隔离了 Pod，然后通过逐条显式放行 Pod 间通信把应用跑通，那么你很可能发现：应用 `default-deny-all-egress` 的那一刻，所有这些通信都被拦住了。这是预期行为：凡是你之前在入站方向加入白名单的连接，现在都需要在出站方向也加一遍。无论你采用的是我们建议的哪种方式（例如[放行同一 namespace 内的全部通信](https://www.stackrox.com/post/2019/04/setting-up-kubernetes-network-policies-a-detailed-guide/#if-you-don-t-know-which-pods-need-to-talk-to-each-other)、[source-sink 方式](https://www.stackrox.com/post/2019/04/setting-up-kubernetes-network-policies-a-detailed-guide/#if-you-know-the-sources-and-sinks-for-communication)，还是[在单个 Pod 之间加白名单](https://www.stackrox.com/post/2019/04/setting-up-kubernetes-network-policies-a-detailed-guide/#if-you-know-exactly-which-connections-should-be-allowed)），或者完全自定义，只要对每条已构造的入站策略套用下面的算法，就能构造出对应的出站策略。

{{< figure src="/images/posts/cncf/055-guide-to-kubernetes-egress-network-policies/01-compare.svg" caption="同一对 Pod 之间的通信需要两个方向的策略各自成立：A→B 由 A 的 egress 与 B 的 ingress 共同决定，B→A 则要另一组完全独立的规则。隔离状态也分别评估，所以只写一侧时连接会被静默丢弃。" >}}

#### 构造互补的出站策略

对于一条「允许某组 Pod 与另一组 Pod 通信」的入站策略，构造互补的出站策略相当直接。首先，把 `policyTypes` 字段改成只含 `Egress` 的数组。取出 `spec.podSelector`，放进 `spec.egress.to.podSelector` 块。删掉 `ingress.from` 段，但把其中的 `ingress.from.podSelector` 取出来，作为新出站策略的 `spec.podSelector`。如果这条入站策略是同 namespace 策略，到此就完成了！

对于跨 namespace 策略，假设你已经按我们在入站指南中的建议给每个 namespace 打了 `network/namespace: <ns-name>` 标签（回顾一下，可以执行

```bash
kubectl label namespace <name> networking/namespace=<name>
```

来完成），你需要把入站策略里 `ingress.from.namespaceSelector` 选中的 namespace 写成出站策略的 `metadata.namespace`，并在出站策略的 `egress.to.namespaceSelector` 字段里选中入站策略 `metadata.namespace` 指定的那个 namespace。

### 小结

正如我们在入站文章中所说，这些建议是个不错的起点，但网络策略本身要复杂得多。如果你想更深入地探索，务必看看 [Kubernetes 教程](https://kubernetes.io/docs/tasks/administer-cluster/declare-network-policy/)以及一些[好用的网络策略配方](https://github.com/ahmetb/kubernetes-network-policy-recipes)。

## 总结

- 判定顺序记住一句话：先看 Pod 是否被 egress 策略选中（隔离与否），再看有没有规则放行；没有策略 = 全放行，有策略 = 全拒绝后再白名单。
- 上 egress 之前先上 ingress，否则同时出问题时无法归因；排障时先确认是哪一侧拦的。
- `default-deny-all-egress` 必须留 DNS（53 端口），这是可用性与安全性之间不得不做的妥协；要防外泄得把 53 限定到具体的 kube-dns Pod 并考虑出站代理。
- 每条 ingress 规则都要配一条镜像 egress 规则，跨 namespace 时还要在 `metadata.namespace` 与 `egress.to.namespaceSelector` 之间做一次「交换」。
- 用 `networking/allow-internet-egress: "true"` 这类标签做定向放行，比逐 Pod 维护 IP 列表可维护得多；后续应按 CIDR 与端口收紧。
