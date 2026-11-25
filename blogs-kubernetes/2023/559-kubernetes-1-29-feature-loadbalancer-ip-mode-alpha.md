# Kubernetes 1.29：Service 的负载均衡器 IP 模式（Alpha）

> 原文标题：Kubernetes 1.29: New (alpha) Feature, Load Balancer IP Mode for Services
> 原文链接：https://kubernetes.io/blog/2023/12/18/kubernetes-1-29-feature-loadbalancer-ip-mode-alpha/
> 发布日期：2023-12-18
> 原文作者：Aohan Yang

---

## 核心要点

- v1.29 引入 alpha 字段 `.status.loadBalancer.ingress.ipMode`，让云厂商明确声明「这个地址是集群内的 VIP，还是真正的代理入口」，默认值 `VIP` 保留现有行为。
- 取值为 `Proxy` 时，kube-proxy 在 ipvs 与 iptables 两种模式下都不再把负载均衡器 IP 绑到节点，也不重定向发往该 IP 的流量，数据包真正经过 LB。
- 该字段只能与 `.status.loadBalancer.ingress.ip` 同时设置，合法取值仅 `"VIP"` 与 `"Proxy"` 两个字符串。
- 启用需在 kube-proxy、kube-apiserver、cloud-controller-manager 三处同时打开 `--feature-gates=LoadBalancerIPMode=true`。
- 背后是 KEP-1860，修的是 kube-proxy 长期以来的隐含假设——「LoadBalancer 只是一个可以被 Pod 绕过的 VIP」，由此带来的 source IP 丢失与 LB 层能力被跳过两个问题。

## 导读

`type: LoadBalancer` 的 Service 一直被 kube-proxy 当作「集群内的 VIP」处理：不管流量从哪来，只要目的地址是这个 IP，就在节点上截获并直接送到后端 Pod。这个优化在只用 VIP 的集群里没问题，但很多云厂商的负载均衡器并不是 VIP，而是真正参与转发的代理，甚至就是流量源。于是一边是健康检查收不到回包，一边是 LB 上配置的 TLS 终止、proxy protocol 被绕过。本文说明 v1.29 新增的 `ipMode` 字段如何让云厂商把这件事讲清楚，两种取值分别对应哪条数据路径，以及怎样打开这个 alpha 特性。读完你能判断自己的集群该不该用 `Proxy`，以及升级时要在哪三个组件上改特性门。

---

## 背景

在更早的 Kubernetes 版本中，kube-proxy 会截获目的地址为 `type: LoadBalancer` 的 Service 所关联 IP 的流量。无论你把 `kube-proxy` 配成哪种模式，这个截获都会发生。

截获实现的是预期行为——流量最终会到达 Service 背后预期的 endpoint。而让这套机制生效的方式取决于 kube-proxy 的模式：在 Linux 上，iptables 模式的 kube-proxy 会把数据包直接重定向到 endpoint；ipvs 模式下，kube-proxy 则会把负载均衡器的 IP 地址配置到节点上的某个接口。

实现这种截获有两个动机：

1. **流量路径优化：** 高效地重定向 Pod 流量——当 Pod 中的容器发出一个目的地为负载均衡器 IP 的出向数据包时，绕过负载均衡器直接送到后端服务。
2. **处理负载均衡器发来的数据包：** 一些负载均衡器发出的数据包，其目的 IP 就是负载均衡器自己的 IP。因此这些数据包需要被直接路由到正确的后端（该后端可能不在本节点上），以避免环路。

## 问题

然而，上述行为带来了几个问题：

1. **[源 IP](https://github.com/kubernetes/kubernetes/issues/79783)：** 一些云厂商在向节点传输数据包时，使用负载均衡器的 IP 作为源 IP。在 kube-proxy 的 ipvs 模式下，这会导致负载均衡器发出的健康检查永远收不到回包。原因是回复数据包会被转发到本地接口 `kube-ipvs0`（负载均衡器的 IP 就绑在它上面），随后被丢弃。
2. **[负载均衡器层的特性丢失](https://github.com/kubernetes/kubernetes/issues/66607)：** 某些云厂商在负载均衡器层提供特性（例如 TLS 终止、proxy protocol 等）。绕过负载均衡器会导致这些特性在数据包到达服务时已经失效（进而引发协议错误）。

即使关闭这个新的 alpha 行为（默认即关闭），也存在一个[变通方案](https://github.com/kubernetes/kubernetes/issues/66607#issuecomment-474513060)：为 Service 设置 `.status.loadBalancer.ingress.hostname`，以此绕开 kube-proxy 的绑定。但这只是一个权宜之计。

## 解决方案

概括来说，给云厂商一个关闭当前行为的选项会非常有价值。

为此，Kubernetes v1.29 为 Service 引入了新的（alpha）字段 `.status.loadBalancer.ingress.ipMode`。该字段指定负载均衡器 IP 的行为方式，且只有在同时指定了 `.status.loadBalancer.ingress.ip` 字段时才能设置。

`.status.loadBalancer.ingress.ipMode` 有两个可能取值：`"VIP"` 和 `"Proxy"`。默认值是 `"VIP"`，意味着目的地址被设为负载均衡器 IP 与端口的、投递到节点的流量，会被 kube-proxy 重定向到后端服务。这保持了 kube-proxy 的现有行为。`"Proxy"` 值用于阻止 kube-proxy 在 ipvs 和 iptables 两种模式下把负载均衡器的 IP 地址绑定到节点。相应地，流量会被直接发送到负载均衡器，再由负载均衡器转发到目的节点。被转发数据包的目的地址设置取决于云厂商的负载均衡器如何投递流量：

- 如果流量被投递到节点、再由 DNAT 转到 Pod，目的地址会被设为节点的 IP 与 node port；
- 如果流量被直接投递到 Pod，目的地址会被设为 Pod 的 IP 与端口。

{{< figure src="/images/posts/kubernetes/559-kubernetes-1-29-feature-loadbalancer-ip-mode-alpha/01-vip-vs-proxy.svg"
    caption="两种 ipMode 的区别：VIP 模式下负载均衡器地址只是节点上的一个可被绕过的入口，kube-proxy 负责截获并直送后端；Proxy 模式下 kube-proxy 完全放手，流量经过真正的负载均衡器再落到节点或 Pod。" >}}

## 用法

启用该特性需要以下步骤：

- 下载[最新的 Kubernetes 项目](https://kubernetes.io/releases/download/)（版本 `v1.29.0` 或更高）。
- 在 kube-proxy、kube-apiserver 和 cloud-controller-manager 上用命令行参数 `--feature-gates=LoadBalancerIPMode=true` 打开特性门。
- 为 `type: LoadBalancer` 的 Service 设置合适的 `ipMode` 值。这一步大概率由你所选用的 cloud-controller-manager 在 `EnsureLoadBalancer` 过程中完成。

> 💡 **译注**：为什么在 ipvs 模式下绑 IP 会吃掉健康检查的回包？因为 ipvs 把负载均衡器 IP 加到节点上的 `kube-ipvs0` 之后，节点就认为「这个地址是我自己的」。LB 发来的探测包源地址正是这个 IP，节点回包时按本地地址处理，不会送出网卡，探测方自然永远等不到应答。`Proxy` 模式的价值不在于换一条转发路径，而在于让节点不再「冒认」这个地址——地址所有权归 LB，节点只当普通后端。

## 更多信息

- 阅读[指定负载均衡器状态的 IPMode](/docs/concepts/services-networking/service/#load-balancer-ip-mode)。
- 阅读 [KEP-1860](https://kep.k8s.io/1860) —— [Make Kubernetes aware of the LoadBalancer behaviour](https://github.com/kubernetes/enhancements/tree/b103a6b0992439f996be4314caf3bf7b75652366/keps/sig-network/1860-kube-proxy-IP-node-binding#kep-1860-make-kubernetes-aware-of-the-loadbalancer-behaviour)（原文如此）。

## 参与贡献

在 [Slack](https://slack.k8s.io/) 上找到我们：[#sig-network](https://kubernetes.slack.com/messages/sig-network)，或通过[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-network)参与。

## 致谢

非常感谢 [@Sh4d1](https://github.com/Sh4d1) 提出最初的 KEP 并完成初始实现代码。我在中途接手并完成了这项工作。同样非常感谢在特性设计、实现和评审过程中提供帮助的其他贡献者（按字母序）：

- [@aojea](https://github.com/aojea)
- [@danwinship](https://github.com/danwinship)
- [@sftim](https://github.com/sftim)
- [@tengqm](https://github.com/tengqm)
- [@thockin](https://github.com/thockin)
- [@wojtek-t](https://github.com/wojtek-t)

---

## 总结

- `ipMode` 把「负载均衡器地址的语义」从一个隐含约定变成 API 里的显式字段，云厂商不必再靠 `.status.loadBalancer.ingress.hostname` 这种偏方绕过 kube-proxy。
- `VIP` 是默认值，行为与旧版本完全一致；只有云厂商的 LB 真正参与转发、或在 LB 层提供 TLS 终止、proxy protocol 等能力时，才应该用 `Proxy`。
- 这个开关要三方同时打开（kube-proxy、kube-apiserver、cloud-controller-manager），任何一处漏掉都会出现「控制面写了值、数据面没生效」的割裂。
- 它是 alpha 特性，字段位于 `.status` 且依赖 cloud-controller-manager 写入，因此升级顺序上应先把控制面与 CCM 升到 v1.29，再考虑改值。
- 一句话：`VIP` 说「这个 IP 是我集群的」，`Proxy` 说「这个 IP 是别人的，我只负责收」。
