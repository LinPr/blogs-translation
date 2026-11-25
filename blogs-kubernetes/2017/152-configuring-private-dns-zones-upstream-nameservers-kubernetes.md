# 在 Kubernetes 中配置私有 DNS 区域与上游 Nameserver

> 原文标题：Configuring Private DNS Zones and Upstream Nameservers in Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/04/configuring-private-dns-zones-upstream-nameservers-kubernetes/
> 发布日期：2017-04-04
> 原文作者：Bowei Du、Matthew DeLio（Google）

---

## 核心要点

- Kubernetes 1.6 的 kube-dns 新增两项可配置能力：私有 DNS 区域（stub domain）和外部上游 nameserver，都通过 kube-dns 的 ConfigMap 下发。
- 在此之前想让集群内解析 `*.corp` 这类内网域名，通常得把上游 DNS 整个换成一个自定义 resolver，这会把它变成 DNS 解析的关键路径。
- 现在可以按后缀分流：`.cluster.local` 交给 kube-dns，`.acme.local` 交给指定的自定义 resolver（如 `1.2.3.4`），其余转发给上游（如 `8.8.8.8`）。
- `stubDomains` 是「DNS 后缀 → DNS IP 数组」的 JSON map，`upstreamNameservers` 是 DNS IP 数组；`upstreamNameservers` 一旦指定就**替换**节点 `/etc/resolv.conf` 里继承来的值。
- 已知边界有两条：上游 nameserver 最多 3 个；`stubDomains` 的目标本身可以是 Kubernetes Service，因此可以自己跑一份 dnsmasq 把自定义域名导出到集群 DNS 命名空间。
- 特性不能与 `dnsPolicy: "Default"` 并用——继承节点 DNS 配置的 Pod 走不到 kube-dns 的分流逻辑。

## 导读

这篇文章解决的是混合云用户最常遇到的一个具体麻烦：集群里要解析企业内网的 `.corp`、`*.consul.local` 这类域名，但 Kubernetes 自带的 `cluster.local` 之外它一概不管。作者先讲清楚默认的 DNS 查询流向——`dnsPolicy` 的两种取值分别把查询送到哪里，再指出旧做法的风险：为了让集群认得内网域名，你得把上游解析器整个换掉，于是这个自定义 resolver 成了所有域名解析的单点。1.6 给出的办法是在 kube-dns 里加一层按后缀分流的转发规则，用 ConfigMap 声明 stub domain 和上游 nameserver，不必接管整条解析路径。文中给了完整的 YAML 示例、一张查询走向表和两个典型场景（接入 Consul、强制走自己的 nameserver）。读完你能直接照着配，也能判断哪些边界条件会让配置不生效。

---

**编者按**：本文是介绍 Kubernetes 1.6 新特性的[系列深度文章](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)之一。

很多用户已经有现成的域名区域，希望把它集成进 Kubernetes 的 DNS 命名空间。例如混合云用户可能想在集群内解析内部 ".corp" 域的地址；另一些用户的区域由非 Kubernetes 的服务发现系统（比如 Consul）填充。我们很高兴地宣布，在 [Kubernetes 1.6](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale) 中，[kube-dns](/docs/concepts/services-networking/dns-pod-service/) 增加了对可配置私有 DNS 区域（通常称为 "stub domain"）和外部上游 DNS nameserver 的支持。本文介绍如何配置和使用这个特性。

**默认的查询流程**

Kubernetes 目前支持两种按 Pod 指定的 DNS 策略，用 `dnsPolicy` 标志设置："Default" 和 "ClusterFirst"。如果未显式指定 `dnsPolicy`，则使用 "ClusterFirst"：

- 如果 `dnsPolicy` 设为 "Default"，那么域名解析配置继承自 Pod 所在的节点。注意：该特性不能与 `dnsPolicy: "Default"` 一起使用。
- 如果 `dnsPolicy` 设为 "ClusterFirst"，DNS 查询会被发送到 kube-dns 服务。对于以所配置集群域名后缀为根的域名（在上面的例子里是任何以 ".cluster.local" 结尾的地址），由 kube-dns 服务应答；其他所有查询（例如 [www.kubernetes.io](https://www.kubernetes.io)）转发给从节点继承来的上游 nameserver。

在这个特性出现之前，引入 stub domain 的常见做法是把上游 DNS 换成一个自定义 resolver。但这样一来，自定义 resolver 自身就成了 DNS 解析的关键路径：它一旦在可伸缩性或可用性上出问题，整个集群就会失去 DNS 功能。新特性允许用户引入自定义解析，而不必接管整条解析路径。

**自定义 DNS 流向**

从 Kubernetes 1.6 开始，集群管理员可以通过为 kube-dns 提供 ConfigMap 来指定自定义 stub domain 和上游 nameserver。例如下面的配置插入了一个 stub domain 和两个上游 nameserver：按此配置，后缀为 ".acme.local" 的 DNS 请求会被转发给监听在 1.2.3.4 的 DNS，此外 Google Public DNS 将承接上游查询。数据格式的几点说明见本节末尾的「ConfigMap 配置说明」。

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: kube-dns
  namespace: kube-system
data:
  stubDomains: |
    {"acme.local": ["1.2.3.4"]}
  upstreamNameservers: |
    ["8.8.8.8", "8.8.4.4"]
```

下图展示了上面这份配置所指定的 DNS 查询流向。当 `dnsPolicy` 设为 "ClusterFirst" 时，DNS 查询首先被送到 kube-dns 中的 DNS 缓存层；在这里检查请求的后缀，然后转发到相应的 DNS。在本例中，带集群后缀的名字（例如 ".cluster.local"）被送到 kube-dns；带 stub domain 后缀的名字（例如 ".acme.local"）被送到所配置的自定义 resolver；最后，不匹配任何后缀的请求转发给上游 DNS。

{{< figure src="/images/posts/kubernetes/152-configuring-private-dns-zones-upstream-nameservers-kubernetes/01-dns-flow.svg"
    caption="三路分流：kube-dns 缓存层按请求后缀决定由自己应答、交给 stub domain 的自定义 resolver，还是转发给上游 nameserver。" >}}

> 💡 **译注**：为什么「不接管整条解析路径」这么重要？旧做法是把上游 DNS 换成一个自定义 resolver，于是集群里**所有**外部域名的解析都要经过它——它一旦变慢或不可用，集群就整体失去 DNS。新的分流设计里，自定义 resolver 只承接自己声明的那个后缀，其余请求仍走 kube-dns 与节点继承的解析链，故障域被限制在一个后缀之内。反过来说，也正因为按后缀分流，不要把 `local` 这类过宽的键配进 `stubDomains`，否则等于把这个故障域放大回全集群。

下面是示例域名及其查询目的地的对照表：

| 域名 | 应答查询的服务器 |
| --- | --- |
| kubernetes.default.svc.cluster.local | kube-dns |
| foo.acme.local | 自定义 DNS（1.2.3.4） |
| widget.com | 上游 DNS（8.8.8.8 或 8.8.4.4 之一） |

**ConfigMap 配置说明**

- `stubDomains`（可选）

  - 格式：一个 JSON map，键是 DNS 后缀（例如 "acme.local"），值是由 DNS IP 组成的 JSON 数组。
  - 注意：目标 nameserver 自身也可以是 Kubernetes Service。例如你可以跑一份自己的 dnsmasq，把自定义 DNS 名字导出到 ClusterDNS 命名空间里。
- `upstreamNameservers`（可选）

  - 格式：由 DNS IP 组成的 JSON 数组。
  - 注意：一旦指定，这些值会**替换**默认从节点 `/etc/resolv.conf` 继承的 nameserver。
  - 限制：最多可以指定三个上游 nameserver。

**示例 1：添加一个 Consul DNS Stub Domain**

在这个例子里，用户有一套 Consul DNS 服务发现系统，希望与 kube-dns 集成。Consul 的域名服务器位于 10.150.0.1，所有 Consul 名字都带后缀 ".consul.local"。要配置 Kubernetes，集群管理员只需创建一个如下所示的 ConfigMap 对象。注意：本例中集群管理员不希望覆盖节点的上游 nameserver，因此无需指定可选的 `upstreamNameservers` 字段。

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: kube-dns
  namespace: kube-system
data:
  stubDomains: |
    {"consul.local": ["10.150.0.1"]}
```

**示例 2：替换上游 Nameserver**

在这个例子里，集群管理员想显式地强制所有非集群域名的 DNS 查询都走自己的 nameserver 172.16.0.1。这同样简单：只需创建一个 `upstreamNameservers` 字段指明目标 nameserver 的 ConfigMap。

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: kube-dns
  namespace: kube-system
data:
  upstreamNameservers: |
    ["172.16.0.1"]
```

**参与进来**

如果你想贡献，或者只是想提供反馈、推动路线图，请[加入我们的社区](https://github.com/kubernetes/community#kubernetes-community)。具体到网络相关的讨论，可通过以下渠道之一参与：

- 在 Kubernetes Slack 的 [network 频道](https://kubernetes.slack.com/messages/sig-network/)与我们交流
- 加入我们的特别兴趣小组 [SIG-Network](https://github.com/kubernetes/community/wiki/SIG-Network)，会议时间为太平洋时间每周二 14:00

感谢大家的支持与贡献。关于 Kubernetes 1.6 新特性的更多深度文章见[这里](https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6)。

还有这些参与方式：

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- [下载](http://get.k8s.io/) Kubernetes

---

## 总结

- **这个特性把「全接管」换成了「按后缀分流」。** 旧方案要求你把上游 DNS 整体换成自定义 resolver，于是它成了整个集群解析的关键路径；新方案只在 kube-dns 内部加一层后缀匹配，自定义解析只承接它该管的那部分后缀，故障域被限制在一个后缀之内，而不是整个集群。

- **两种字段的语义完全不同，别混用。** `stubDomains` 是「额外挂一个委派」，不影响其他域名的解析；`upstreamNameservers` 是「整体替换」节点继承来的 nameserver，一旦写了，原先 `/etc/resolv.conf` 里的值全部失效。只想接 Consul 就只写前者，这点在示例 1 里被特意强调。

- **生效范围受 `dnsPolicy` 约束。** 分流逻辑位于 kube-dns 内部，所以只对 `ClusterFirst`（含未显式指定时的默认行为）的 Pod 有效；`dnsPolicy: "Default"` 的 Pod 直接继承节点配置，走不到这一层。

- **三条容易踩的边界**：上游 nameserver 最多 3 个；`stubDomains` 的目标本身可以是 Service，所以「自己跑一份 dnsmasq 导出域名」是被明确支持的用法；ConfigMap 必须放在 `kube-system` 且名为 `kube-dns`，改完要让 kube-dns 重新读取配置才生效。

一句话：DNS 分流本质上是一张「后缀 → 目的地」的路由表，理解了这一点，剩下的都只是写好 ConfigMap。
