# Kubernetes 集群 DNS：CoreDNS 正式 GA

> 原文标题：CoreDNS GA for Kubernetes Cluster DNS
> 原文链接：https://kubernetes.io/blog/2018/07/10/coredns-ga-for-kubernetes-cluster-dns/
> 发布日期：2018-07-10
> 原文作者：John Belamaric（Infoblox）

---

## 核心要点

- Kubernetes 1.11 里 CoreDNS 作为 kube-dns 的替代品达到 GA，kubeadm 团队从 1.11 起直接把它设为默认 DNS。
- kube-dns 一个 Pod 跑 `kubedns`、`dnsmasq`、`sidecar` 三个容器；CoreDNS 用一个 Go 进程 + 插件链取代，消除跨容器职责割裂。
- 安全面有两处变化：`dnsmasq` 的历史安全漏洞曾迫使 Kubernetes 发过安全补丁版本；kube-dns 则至今无法以非 root 用户运行，CoreDNS 已可用非默认镜像做到，未来会成为默认行为。
- kube-dns 的 6 个长期 issue 在 CoreDNS 里被修掉，其中 dns#116、dns#131 无需额外配置即修复。
- 三个值得开的扩展：`pods verified` 模式让 `a-b-c-d.namespace.pod.cluster.local` 不再返回假 IP；`endpoint_pod_names` 让 SRV 记录使用 Pod 名；`autopath` 把搜索域的多次往返搬到服务端，省掉 3 次无效查询。
- 迁移时用 `kubeadm`，现有 ConfigMap 会被自动翻译成 Corefile，包含 stub domain、federation 与 upstream nameserver 配置。

## 导读

这篇文章是「4 Days of Kubernetes」系列的第二篇，讲 CoreDNS 为什么能在 1.11 取代 kube-dns。它不铺陈功能列表，而是从实现差异切入：三容器架构带来了哪些具体问题，单进程插件链又如何把这些问题的根因去掉。接着逐条说明配置方式的变化（ConfigMap → Corefile）、监控指标的差异（指标名字全变了）、以及三个必须知道的行为变更，最后指向扩展机制。运维同学最该留意的是「指标不兼容」和「非 root 运行」这两条实操细节。

---

## 引言

**编者按：本文是[深入解析 Kubernetes 1.11 新特性系列](https://kubernetes.io/blog/2018/06/27/kubernetes-1.11-release-announcement/)文章中的一篇。**

在 Kubernetes 1.11 中，[CoreDNS](https://coredns.io) 作为基于 DNS 的服务发现方案已达到正式可用（GA）状态，可作为 kube-dns addon 的替代品。这意味着在后续各版本的各种安装工具中，CoreDNS 都会作为一个选项被提供。事实上，kubeadm 团队从 Kubernetes 1.11 起就选择把它设为默认选项。

基于 DNS 的服务发现通过 kube-dns 集群 addon 早已是 Kubernetes 的一部分。这套方案总体运行得还不错，但围绕其可靠性、灵活性与安全性一直存在一些担忧。

CoreDNS 是一个通用的权威 DNS 服务器，它与 Kubernetes 的集成向后兼容且可扩展。它解决了 kube-dns 中出现的那些问题，并提供了一批独特特性，覆盖更广泛的用例。

在本文中，你将了解 kube-dns 与 CoreDNS 在实现上的差异，以及 CoreDNS 提供的一些有用扩展。

## 实现差异

在 kube-dns 中，单个 Pod 内会用到多个容器：`kubedns`、`dnsmasq` 与 `sidecar`。`kubedns` 容器 watch Kubernetes API，并依据 [Kubernetes DNS 规范](https://github.com/kubernetes/dns/blob/master/docs/specification.md)提供 DNS 记录；`dnsmasq` 提供缓存与 stub domain 支持；`sidecar` 提供指标与健康检查。

这套结构随着时间推移暴露出一些问题。其中之一是 `dnsmasq` 的安全漏洞曾导致 Kubernetes 需要一个安全补丁版本。另一个问题是，由于 `dnsmasq` 负责处理 stub domain、而 `kubedns` 负责处理 External Service，你就无法在 external service 中使用 stub domain，这对该功能是很大的限制（见 [dns#131](https://github.com/kubernetes/dns/issues/131)）。

在 CoreDNS 中，所有这些功能都在单个容器内完成，运行的是一个用 Go 编写的进程。启用的不同插件复现（并增强）了 kube-dns 中的功能。

{{< figure src="/images/posts/kubernetes/222-coredns-ga-for-kubernetes-cluster-dns/01-kubedns-vs-coredns.svg"
    caption="两种实现的容器边界：kube-dns 把缓存、权威应答、指标拆在三个容器里，跨边界的能力组合做不到；CoreDNS 把它们编成同一进程内的插件链。" >}}

## 配置 CoreDNS

在 kube-dns 中，你可以[修改 ConfigMap](https://kubernetes.io/blog/2017/04/configuring-private-dns-zones-upstream-nameservers-kubernetes/) 来改变服务发现的行为。这样可以增加诸如提供 stub domain、修改 upstream nameserver 以及启用 federation 等能力。

在 CoreDNS 中，你同样可以修改 ConfigMap 来调整 CoreDNS 的 [Corefile](https://coredns.io/2017/07/23/corefile-explained/)，从而改变服务发现的工作方式。这份 Corefile 配置提供的选项远超你在 kube-dns 中能见到的，因为它是 CoreDNS 用来配置所有功能的主配置文件，甚至包括那些与 Kubernetes 无关的功能。

用 `kubeadm` 从 kube-dns 升级到 CoreDNS 时，你现有的 ConfigMap 会被用来为你生成定制化的 Corefile，其中包含 stub domain、federation 与 upstream nameserver 的全部配置。详见[使用 CoreDNS 做服务发现](/docs/tasks/administer-cluster/coredns/)。

## Bug 修复与增强

kube-dns 有若干未解决的 issue 在 CoreDNS 中被解决，有的在默认配置下即解决，有的需要一些定制配置。

- [dns#55 - 为 kube-dns 提供自定义 DNS 记录](https://github.com/kubernetes/dns/issues/55) 可以用 [kubernetes 插件](https://coredns.io/plugins/kubernetes)的 "fallthrough" 机制、用 [rewrite 插件](https://coredns.io/plugins/rewrite)、或者干脆用 [file 插件](https://coredns.io/plugins/file)之类的不同插件来服务一个子 zone。
- [dns#116 - headless service 中 Pod 只有单主机名时只返回一条 A 记录](https://github.com/kubernetes/dns/issues/116)。该问题无需任何额外配置即被修复。
- [dns#131 - externalName 未使用 stubDomains 设置](https://github.com/kubernetes/dns/issues/131)。该问题无需任何额外配置即被修复。
- [dns#167 - 启用 skyDNS 的轮询 A/AAAA 记录](https://github.com/kubernetes/dns/issues/167)。等效功能可以用 [load balance 插件](https://coredns.io/plugins/loadbalance)配置。
- [dns#190 - kube-dns 无法以非 root 用户运行](https://github.com/kubernetes/dns/issues/190)。今天可以通过使用非默认镜像解决，未来这会成为 CoreDNS 的默认行为。
- [dns#232 - 修复 DNS SRV 记录中 Pod 主机名应为 Pod 名](https://github.com/kubernetes/dns/issues/232) 是一项增强，通过下文所述的 `endpoint_pod_names` 特性支持。

## 指标

CoreDNS 默认配置的功能行为与 kube-dns 相同。但有一处差异需要你注意：对外发布的指标并不相同。在 kube-dns 中，`dnsmasq` 与 `kubedns`（skydns）各有独立的指标；而在 CoreDNS 中指标集完全不同，因为它是一个单一进程。更详细的信息见 CoreDNS 的 [Prometheus 插件](https://coredns.io/plugins/metrics/)页面。

> 💡 **译注**：这一条在迁移时最容易翻车。很多集群的 DNS 告警和看板是按 `coredns_dns_*` 之前的老名字（`kubedns` 系列）写死的指标名，切到 CoreDNS 之后曲线不是“变差”，而是直接变成 no data——告警静默失效比告警误报更危险。迁移前先把看板里引用 DNS 指标的面板逐条替换，再上 CoreDNS。

## 一些特殊特性

标准的 CoreDNS Kubernetes 配置设计上与之前的 kube-dns 行为向后兼容。但经过一些配置改动，CoreDNS 可以让你修改集群里 DNS 服务发现的工作方式。其中不少特性在设计上仍遵循 [Kubernetes DNS 规范](https://github.com/kubernetes/dns/blob/master/docs/specification.md)；它们增强了功能但保持向后兼容。由于 CoreDNS 并非*只*为 Kubernetes 而生，而是一个通用 DNS 服务器，因此你能做的事情远超那份规范。

### Pods verified 模式

在 kube-dns 中，Pod 名称记录是“假的”。也就是说，任何 `a-b-c-d.namespace.pod.cluster.local` 查询都会返回 IP 地址 `a.b.c.d`。在某些情况下，这会削弱 TLS 提供的身分保证。因此 CoreDNS 提供了 “pods verified” 模式，只有在指定 namespace 中确实存在持该 IP 地址的 Pod 时，才会返回该 IP 地址。

### 基于 Pod 名的 Endpoint 名称

在 kube-dns 中，使用 headless service 时可以用 SRV 请求拿到该 Service 所有 Endpoint 的列表：

```bash
dnstools# host -t srv headless
headless.default.svc.cluster.local has SRV record 10 33 0 6234396237313665.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 10 33 0 6662363165353239.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 10 33 0 6338633437303230.headless.default.svc.cluster.local.
dnstools#
```

然而这些 Endpoint 的 DNS 名（实际上）是随机的。在 CoreDNS 中，默认你会得到基于 Endpoint IP 地址的 Endpoint DNS 名：

```bash
dnstools# host -t srv headless
headless.default.svc.cluster.local has SRV record 0 25 443 172-17-0-14.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 0 25 443 172-17-0-18.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 0 25 443 172-17-0-4.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 0 25 443 172-17-0-9.headless.default.svc.cluster.local.
```

对于某些应用，使用 Pod 名而非 Pod IP 地址是更理想的做法（参见 [kubernetes#47992](https://github.com/kubernetes/kubernetes/issues/47992) 与 [coredns#1190](https://github.com/coredns/coredns/pull/1190)）。要在 CoreDNS 中启用这一行为，在 Corefile 里指定 `endpoint_pod_names` 选项，结果如下：

```bash
dnstools# host -t srv headless
headless.default.svc.cluster.local has SRV record 0 25 443 headless-65bb4c479f-qv84p.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 0 25 443 headless-65bb4c479f-zc8lx.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 0 25 443 headless-65bb4c479f-q7lf2.headless.default.svc.cluster.local.
headless.default.svc.cluster.local has SRV record 0 25 443 headless-65bb4c479f-566rt.headless.default.svc.cluster.local.
```

### Autopath

CoreDNS 还有一个特殊特性，用于降低外部域名 DNS 请求的延迟。在 Kubernetes 中，Pod 的 DNS 搜索路径指定了一长串后缀。这让你在请求集群内服务时可以使用短名——例如上面的 "headless"，而不是 "headless.default.svc.cluster.local"。然而在请求外部域名时——比如 "infoblox.com"——客户端会发出若干次无效的 DNS 查询，每次都需要客户端到 kube-dns 的一次往返（实际上是先到 `dnsmasq` 再到 `kubedns`，因为[负缓存被禁用了](https://github.com/kubernetes/dns/issues/121)）：

- infoblox.com.default.svc.cluster.local -> NXDOMAIN
- infoblox.com.svc.cluster.local -> NXDOMAIN
- infoblox.com.cluster.local -> NXDOMAIN
- infoblox.com.your-internal-domain.com -> NXDOMAIN
- infoblox.com -> 返回有效记录

在 CoreDNS 中，可以启用一个名为 [autopath](https://coredns.io/plugins/autopath) 的可选特性，让这条搜索路径在*服务端内部*被走完。也就是说，CoreDNS 会根据源 IP 地址判断客户端 Pod 属于哪个 namespace，然后按这份搜索列表逐项尝试直到拿到有效答案。由于其中前 3 项在 CoreDNS 内部就解析掉了，客户端与服务器之间的来回被完全消除，从而降低了延迟。

下图对比两者的查询次数：

```
解析外部域名 infoblox.com：查询次数决定延迟

kube-dns：客户端逐项试错，前 4 次都是 NXDOMAIN，每次都要跨进程往返
  客户端 ──①  infoblox.com.default.svc.cluster.local              ──▶ dnsmasq ──▶ kubedns   ✗
  客户端 ──②  infoblox.com.svc.cluster.local                      ──▶ dnsmasq ──▶ kubedns   ✗
  客户端 ──③  infoblox.com.cluster.local                          ──▶ dnsmasq ──▶ kubedns   ✗
  客户端 ──④  infoblox.com.<internal-domain>                      ──▶ dnsmasq ──▶ kubedns   ✗
  客户端 ──⑤  infoblox.com                                        ──▶ dnsmasq ──▶ kubedns   ✓

CoreDNS + autopath：客户端只发 1 次，搜索列表在服务端内部走完
  客户端 ──①  infoblox.com                                        ──▶ CoreDNS（前 3 个后缀内部判 NXDOMAIN，第 4 次命中）──▶ ✓
```

### 其他一些 Kubernetes 相关特性

在 CoreDNS 中，你可以使用标准 DNS zone transfer 导出整个 DNS 记录集。这对调试你的服务很有用，也便于把集群 zone 导入其他 DNS 服务器。

你还可以按 namespace 或 label selector 过滤。这让你可以运行特定的 CoreDNS 实例，只提供匹配过滤条件的记录，从而仅通过 DNS 暴露有限的一组服务。

## 可扩展性

除了上面描述的特性，CoreDNS 也很容易扩展。你可以构建包含自己特性的自定义 CoreDNS 版本。例如，已有实践用 [unbound 插件](https://coredns.io/explugins/unbound)把 CoreDNS 扩展为支持递归解析，用 [pdsql 插件](https://coredns.io/explugins/pdsql)直接从数据库提供记录，用 [redisc 插件](https://coredns.io/explugins/redisc)让多个 CoreDNS 实例共享同一份二级缓存。

还有许多其他有意思的扩展，你可以在 CoreDNS 站点的 [External Plugins](https://coredns.io/explugins/) 页面找到。对 Kubernetes 与 Istio 用户特别有意思的一个是 [kubernetai 插件](https://coredns.io/explugins/kubernetai)，它让单个 CoreDNS 实例连接多个 Kubernetes 集群，并为它们全部提供跨集群的服务发现。

## 接下来做什么？

CoreDNS 是一个独立项目，因此它正在开发许多与 Kubernetes 不直接相关的特性。不过其中不少会在 Kubernetes 内部有应用。例如，即将到来的与策略引擎的集成将让 CoreDNS 在请求 headless service 时能智能地选择返回哪个 Endpoint。这可以用来把流量导向本地 Pod，或者导向响应更快的 Pod。还有许多其他特性在开发中，当然作为一个开源项目，我们欢迎你提出并贡献自己的特性！

上面描述的特性与差异只是几个例子。用 CoreDNS 你能做的事情还有很多。更多内容可以在 [CoreDNS Blog](https://coredns.io/blog) 上找到。

### 参与 CoreDNS

CoreDNS 是 [CNCF](https://cncf.io) 的孵化项目。

我们在 Slack 和 GitHub 上最活跃：

- Slack：<https://slack.cncf.io> 上的 #coredns
- GitHub：<https://github.com/coredns/coredns>

更多资源：

- 网站：<https://coredns.io>
- 博客：<https://blog.coredns.io>
- Twitter：[@corednsio](https://twitter.com/corednsio)
- 邮件列表/群组：[coredns-discuss@googlegroups.com](mailto:coredns-discuss@googlegroups.com)

---

## 总结

- **架构差异决定能力边界**：kube-dns 的三容器分工（`dnsmasq` 管 stub domain、`kubedns` 管 external service）导致两者无法组合使用；CoreDNS 把功能编成同一进程的插件链，能力可以自由叠加，dns#131 因此「无需配置即修复」。
- **安全面收窄**：`dnsmasq` 的历史漏洞曾迫使 Kubernetes 发安全补丁版本；CoreDNS 是 Go 写的单进程，且能非 root 运行，这一条对合规环境意义大于性能。
- **迁移有三件事必须做**：改 ConfigMap（变成 Corefile）、换指标看板（指标集完全不同）、确认 `kubeadm` 已帮你翻译 stub domain 与 upstream nameserver 配置。
- **三个按需开启的开关**：`endpoint_pod_names` 让 SRV 记录可读且稳定；`pods verified` 把 Pod 名记录的「假 IP」变成真实校验，避免 TLS 身份被削弱；`autopath` 消掉外部域名解析时客户端的多次无效往返。
- **它不只是 Kubernetes DNS**：CoreDNS 是通用权威 DNS 服务器，zone transfer、按 namespace/label 过滤、递归解析（unbound）、多集群聚合（kubernetai）都能通过插件拼出来。
- 一句话概括：CoreDNS 取代 kube-dns 的实质不是「换了个 DNS 软件」，而是把服务发现从「多进程分工」重构成「单进程可组合插件链」。

