# Kubernetes v1.33：继续从 Endpoints 向 EndpointSlices 迁移

> 原文标题：Kubernetes v1.33: Continuing the transition from Endpoints to EndpointSlices
> 原文链接：https://kubernetes.io/blog/2025/04/24/endpoints-deprecation/
> 发布日期：2025-04-24
> 原文作者：Dan Winship（Red Hat）

---

## 核心要点

- Endpoints API 自 v1.21（EndpointSlice 转 GA）起就基本停止演进；v1.33 起它被**正式弃用**，API Server 对读写 Endpoints 的请求返回警告。
- 双栈网络与 `trafficDistribution` 等新特性只通过 EndpointSlice 提供，所有 service proxy、Gateway API 实现都已被迫迁移。
- 关键差异是基数：带 `selector` 的 Service 恰好有 1 个同名 Endpoints，但**可以有任意多个 EndpointSlice**，因此只能靠 `kubernetes.io/service-name` 标签反查，不能按名字取。
- 一个 Service 出现多个 slice 的三类原因：IP 族不同、端口不同（滚动更新期间）、endpoint 超过 100 个被切分。
- 按 [KEP-4974](https://kep.k8s.io/4974) 的计划，未来 Conformance 认证将不再要求集群运行 *Endpoints controller*；但按弃用策略，Endpoints 类型本身大概率永远不会彻底消失。

## 导读

Endpoints 是 Kubernetes 最早期的 API 之一，简单到「一个 Service 对应一个对象、里面一个地址列表」。这套设计在双栈、大规模 endpoint、频繁滚动更新的场景下很快就撑不住了，于是有了 EndpointSlice。这篇由 Red Hat 的 Dan Winship 撰写，交代 v1.33 正式弃用 Endpoints 之后，消费方和生成方各自该怎么改：前者要学会用标签查一组 slice，后者要注意 `addressType`、`conditions` 这些结构变化。文末的 5 条迁移注意事项，基本就是改代码时的检查清单。

---

自 [EndpointSlices](https://kubernetes.io/blog/2020/09/02/scaling-kubernetes-networking-with-endpointslices/)（[KEP-752](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/0752-endpointslices/README.md)）在 v1.15 作为 Alpha 引入、随后在 v1.21 转为 GA 以来，Kubernetes 中的 Endpoints API 就一直处于被冷落的状态。新的 Service 特性，例如[双栈网络](https://kubernetes.io/docs/concepts/services-networking/dual-stack/)和[流量分布](https://kubernetes.io/docs/reference/networking/virtual-ips/#traffic-distribution)，只通过 EndpointSlice API 提供，因此所有 service proxy、Gateway API 实现以及类似的控制器，都不得不从使用 Endpoints 改成使用 EndpointSlices。走到今天，Endpoints API 存在的意义，基本上只是为了不破坏那些仍在用它的终端用户工作负载与脚本。

从 Kubernetes 1.33 起，Endpoints API 正式弃用，API Server 会对那些读写 Endpoints 资源、而非使用 EndpointSlices 的用户返回警告。

最终的计划（记录在 [KEP-4974](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/4974-deprecate-endpoints/README.md)）是修改 [Kubernetes Conformance](https://www.cncf.io/training/certification/software-conformance/) 的认证标准，不再要求集群运行 *Endpoints controller*（也就是那个根据 Service 与 Pod 生成 Endpoints 对象的控制器），从而避免在当今大多数集群里做无用的功。

因此，尽管 [Kubernetes 弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)意味着 Endpoints 这个类型本身可能永远不会彻底消失，但那些工作负载或脚本仍在使用 Endpoints API 的用户，应该开始把它们迁移到 EndpointSlices 了。

## 从 Endpoints 迁移到 EndpointSlices 的注意事项

### 消费 EndpointSlice，而不是 Endpoints

对终端用户而言，Endpoints API 与 EndpointSlice API 之间最大的变化是：每个带 `selector` 的 Service 恰好有 1 个 Endpoints 对象（与 Service 同名），而一个 Service 可以关联任意多个 EndpointSlice：

```
$ kubectl get endpoints myservice
Warning: v1 Endpoints is deprecated in v1.33+; use discovery.k8s.io/v1 EndpointSlice
NAME        ENDPOINTS          AGE
myservice   10.180.3.17:443    1h

$ kubectl get endpointslice -l kubernetes.io/service-name=myservice
NAME              ADDRESSTYPE   PORTS   ENDPOINTS          AGE
myservice-7vzhx   IPv4          443     10.180.3.17        21s
myservice-jcv8s   IPv6          443     2001:db8:0123::5   21s
```

在这个例子里，由于 Service 是双栈的，它有 2 个 EndpointSlice：1 个放 IPv4 地址，1 个放 IPv6 地址。（Endpoints API 不支持双栈，所以那个 Endpoints 对象只显示集群主地址族中的地址。）虽然任何拥有多个 endpoint 的 Service *都可能*拥有多个 EndpointSlice，但你会看到这种情况的场景主要有三类：

下图对比这两种 API 的基数差异：

![Endpoints 是「一个 Service 一个同名对象」的一对一模型；EndpointSlice 是一对多，且拆分维度由 IP 族、端口与数量决定。](/images/posts/kubernetes/630-endpoints-deprecation/01-endpoints-vs-slices.svg)

- 一个 EndpointSlice 只能表示单一 IP 族的 endpoint，所以双栈 Service 会有分别面向 IPv4 与 IPv6 的 EndpointSlice。
- 一个 EndpointSlice 内的所有 endpoint 必须指向相同的端口。举例来说，如果你有一组监听 80 端口的 endpoint Pod，然后推出一项更新让它们改听 8080，那么在滚动更新进行期间，这个 Service 需要 2 个 EndpointSlice：1 个给监听 80 的 endpoint，1 个给监听 8080 的 endpoint。
- 当一个 Service 的 endpoint 超过 100 个时，EndpointSlice 控制器会把 endpoint 切分到多个 EndpointSlice 中，而不是像 Endpoints 控制器那样把它们聚合成一个过大的对象。

![三类导致一对多的原因：IP 族、端口、以及 endpoint 数量超过 100 时由控制器主动切片。](/images/posts/kubernetes/630-endpoints-deprecation/02-multiple-slices.svg)

由于 Service 与 EndpointSlice 之间不存在可预测的一对一映射，你无法提前知道某个 Service 对应的 EndpointSlice 资源究竟叫什么名字；因此，你不该按名字去取 EndpointSlice，而是请求所有带有指向该 Service 的 `kubernetes.io/service-name` [标签](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/)的 EndpointSlice：

```
$ kubectl get endpointslice -l kubernetes.io/service-name=myservice
```

Go 代码里也需要做类似的改动。用 Endpoints 时，你会这么写：

```
// Get the Endpoints named `name` in `namespace`.
endpoint, err := client.CoreV1().Endpoints(namespace).Get(ctx, name, metav1.GetOptions{})
if err != nil {
	if apierrors.IsNotFound(err) {
		// No Endpoints exists for the Service (yet?)
		...
	}
        // handle other errors
	...
}

// process `endpoint`
...
```

用 EndpointSlices 之后，就变成：

```
// Get all EndpointSlices for Service `name` in `namespace`.
slices, err := client.DiscoveryV1().EndpointSlices(namespace).List(ctx,
	metav1.ListOptions{LabelSelector: discoveryv1.LabelServiceName + "=" + name})
if err != nil {
        // handle errors
	...
} else if len(slices.Items) == 0 {
	// No EndpointSlices exist for the Service (yet?)
	...
}

// process `slices.Items`
...
```

> 💡 **译注**：为什么「按标签查一组」比「按名字取一个」更难写却更正确？因为名字在这里不承载语义。Endpoints 时代，对象名就是 Service 名，等于把「一个 Service 只有一个后端列表」这个假设焊死进了代码；而 EndpointSlice 的名字是控制器生成的随机后缀（`-7vzhx`），换个版本、换次更新就可能变。用标签查，代码就与「到底有几个 slice」解耦了——这也正是双栈、滚动更新、上百 endpoint 这些场景能被优雅处理的前提。代价是你必须处理「零个、一个、多个」三种返回，而不是一个 `Get`。

### 生成 EndpointSlice，而不是 Endpoints

对于生成 Endpoints 的人（或控制器）来说，迁移到 EndpointSlices 反而稍微容易一些，因为大多数情况下你不必操心多个 slice 的问题。你只需要把 YAML 或 Go 代码改成使用新类型（它对信息的组织方式与 Endpoints 略有不同）。

例如，这个 Endpoints 对象：

```
apiVersion: v1
kind: Endpoints
metadata:
  name: myservice
subsets:
  - addresses:
      - ip: 10.180.3.17
        nodeName: node-4
      - ip: 10.180.5.22
        nodeName: node-9
      - ip: 10.180.18.2
        nodeName: node-7
    notReadyAddresses:
      - ip: 10.180.6.6
        nodeName: node-8
    ports:
      - name: https
        protocol: TCP
        port: 443
```

会变成类似这样：

```
apiVersion: discovery.k8s.io/v1
kind: EndpointSlice
metadata:
  name: myservice
  labels:
    kubernetes.io/service-name: myservice
addressType: IPv4
endpoints:
  - addresses:
      - 10.180.3.17
    nodeName: node-4
  - addresses:
      - 10.180.5.22
    nodeName: node-9
  - addresses:
      - 10.180.18.12
    nodeName: node-7
  - addresses:
      - 10.180.6.6
    nodeName: node-8
    conditions:
      ready: false
ports:
  - name: https
    protocol: TCP
    port: 443
```

有几点需要注意：

1. 这个例子使用了显式的 `name`，但你也可以使用 `generateName`，让 API Server 追加一个唯一后缀。名字本身并不重要：重要的是指回 Service 的 `"kubernetes.io/service-name"` 标签。
2. 你必须显式指明 `addressType: IPv4`（或 `IPv6`）。
3. 一个 EndpointSlice 类似于 Endpoints 中 `"subsets"` 数组的单个元素。一个带多个 subset 的 Endpoints 对象，通常需要表达为多个 EndpointSlice，每个有不同的 `"ports"`。
4. `endpoints` 与 `addresses` 字段都是数组，但按约定，每个 `addresses` 数组只包含一个元素。如果你的 Service 有多个 endpoint，那么 `endpoints` 数组里就需要有多个元素，每个元素的 `addresses` 数组里只有一个元素。
5. Endpoints API 把「就绪」与「未就绪」的 endpoint 分开列出，而 EndpointSlice API 允许每个 endpoint 关联自己的 conditions（例如 `"ready: false"`）。

当然，一旦你迁移到了 EndpointSlice，就可以用上 EndpointSlice 特有的能力，比如拓扑提示（topology hints）和 terminating endpoint。更多信息请参阅 [EndpointSlice API 文档](https://kubernetes.io/docs/reference/kubernetes-api/service-resources/endpoint-slice-v1)。

---

## 总结

- **需要动的只有两类代码**：直接读 Endpoints 的消费方（改成按 `kubernetes.io/service-name` 标签 List）与直接写 Endpoints 的生成方（改成写 EndpointSlice，并显式声明 `addressType`）。
- **不要按名字取 EndpointSlice**：名字由控制器生成、无法预测，正确做法是标签选择器；同时要处理返回 0 个、1 个、多个三种情况。
- **拆分是常态而非异常**：双栈、端口变更、超过 100 个 endpoint 都会让一个 Service 对应多个 slice，任何假设「只有一个」的客户端逻辑都会在多 zone 或大规模场景下失效。
- **弃用不等于移除**：Endpoints 类型受弃用策略保护，不会在某个版本里突然消失；但真正被移走的是「集群必须运行 Endpoints controller」这条 Conformance 要求，届时依赖该控制器副产物的监控与脚本会先受影响。
- **迁移之后才拿得到新能力**：拓扑提示、terminating endpoints、`trafficDistribution` 这些只在 EndpointSlice 上存在，这也是迁移的实际收益，而不只是为了消掉一条警告。
