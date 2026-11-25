# Kubernetes 的 iptables 链不是 API

> 原文标题：Kubernetes's IPTables Chains Are Not API
> 原文链接：https://kubernetes.io/blog/2022/09/07/iptables-chains-not-api/
> 发布日期：2022-09-07
> 原文作者：Dan Winship (Red Hat)

---

## 核心要点

- Kubernetes 的各组件（kubelet、kube-proxy）会创建 iptables 链和规则，但这些链从来不在任何 API/ABI 保证范围内。
- v1.25 起 SIG Network 明确声明：除一个例外，Kubernetes 创建的 iptables 链仅供内部使用，第三方不应假定某个链一定存在，也不应假定其中一定有某些规则。
- 1.24 移除 dockershim 后，kubelet 已不再为自己的功能使用任何 iptables 规则，只剩历史遗留的创建动作。
- 后续版本将通过 `IPTablesOwnershipCleanup` 特性门控，分期移除 kubelet 在 `nat` 表创建的 `KUBE-MARK-DROP`、`KUBE-MARK-MASQ`、`KUBE-POSTROUTING`；该门控在 1.25 可手动启用测试，计划 1.27 默认启用。
- 依赖 `KUBE-MARK-MASQ` 的组件应改用 `-j MASQUERADE`，或自建标记链；依赖 `KUBE-MARK-DROP` 的组件应把丢弃规则从 `nat` 表移到 `filter` 表直接 `DROP`。
- 判断宿主用 `iptables-legacy` 还是 `iptables-nft` 别再数规则条数了：1.24 起 kubelet 固定创建 `KUBE-IPTABLES-HINT` 链，应改为检查它（`iptables-wrappers` 已同步更新）。

## 导读

kube-proxy 在 `nat` 表里建的那堆 `KUBE-*` 链，长期被当作事实标准：不少 CNI 插件、Service Mesh、监控工具会直接往里面插规则，或者复用 `KUBE-MARK-MASQ` 给自己的流量打标记。问题在于这些链从来没有承诺过稳定性，Kubernetes 随时可以改名字、改结构甚至删掉。1.25 这次不是改代码，而是把「这些链不对外」这件事正式说清楚，并给出迁移路径。读完你会知道哪些链即将消失、`MARK-MASQ` 原本为什么存在、以及怎样用正确的姿势判断宿主用的是哪套 iptables 实现。

---

一些 Kubernetes 组件（例如 kubelet 和 kube-proxy）在运行过程中会创建 iptables 链和规则。这些链从未打算成为任何 Kubernetes API/ABI 保证的一部分，但仍有部分外部组件在利用其中的一些链（特别是用 `KUBE-MARK-MASQ` 把数据包标记为需要 masquerade）。

作为 v1.25 发布的一部分，SIG Network 把这一立场明确表达出来：（除一个例外）Kubernetes 创建的 iptables 链只供 Kubernetes 自己内部使用，第三方组件不应假定 Kubernetes 会创建某个特定的 iptables 链，也不应假定这些链真的存在时就一定包含某些特定的规则。

随后，在未来的版本中，作为 [KEP-3178](https://github.com/kubernetes/enhancements/issues/3178) 的一部分，我们将开始逐步淘汰 Kubernetes 自己不再需要的某些链。Kubernetes 之外、使用了 `KUBE-MARK-MASQ`、`KUBE-MARK-DROP` 或其它由 Kubernetes 生成的 iptables 链的组件，现在就应该开始迁移。

## 背景

除了各种针对具体 Service 的 iptables 链之外，kube-proxy 还会创建一些通用 iptables 链，作为 Service 代理的一部分来使用。过去，kubelet 也会为少数功能（例如为 Pod 设置 `hostPort` 映射）使用 iptables，因此它也重复创建了其中一些相同的链。

然而，随着 1.24 中 [dockershim 的移除](https://kubernetes.io/blog/2022/02/17/dockershim-faq/)，kubelet 现在完全不再为自己的目的使用任何 iptables 规则；它过去用 iptables 做的事情现在一律由容器运行时或网络插件负责，kubelet 没有任何理由再创建 iptables 规则。

与此同时，尽管 `iptables` 在 Linux 上仍是 kube-proxy 的默认后端，但它不太可能永远保持默认——相关的命令行工具和内核 API 本质上已被弃用，也不再获得改进。（如果你使用 iptables API，即使是通过 `iptables-nft`，RHEL 9 也会[记录一条警告](https://access.redhat.com/solutions/6739041)。）

虽然截至 Kubernetes 1.25，iptables 模式的 kube-proxy 仍然流行，kubelet 也仍在创建它历史上创建的那些 iptables 规则（尽管已不再*使用*它们），但第三方软件不能假定 Kubernetes 核心组件未来会继续创建这些规则。

## 即将发生的变化

从几个版本之后开始，kubelet 将不再在 `nat` 表中创建以下 iptables 链：

- `KUBE-MARK-DROP`
- `KUBE-MARK-MASQ`
- `KUBE-POSTROUTING`

此外，`filter` 表中的 `KUBE-FIREWALL` 链也将不再具备目前与 `KUBE-MARK-DROP` 关联的功能（这条链最终可能会完全消失）。

这一变化将通过 `IPTablesOwnershipCleanup` 特性门控分期引入。该特性门控已经可用，可以在 Kubernetes 1.25 中手动启用来测试。目前的计划是它在 Kubernetes 1.27 中默认启用，不过也可能推迟到更晚的版本。（它不会早于 Kubernetes 1.27 发生。）

## 如果你在使用 Kubernetes 的 iptables 链

（尽管下面的讨论聚焦于仍然基于 iptables 的短期修复方案，你大概也应该开始考虑最终迁移到 nftables 或其它 API。）

### 如果你在使用 `KUBE-MARK-MASQ`……

如果你利用 `KUBE-MARK-MASQ` 链来让数据包被 masquerade，有两个选择：（1）重写你的规则，直接用 `-j MASQUERADE`；（2）创建你自己的「标记待 masquerade」链。

kube-proxy 使用 `KUBE-MARK-MASQ` 的原因是：很多情况下它需要对同一个数据包同时调用 `-j DNAT` 和 `-j MASQUERADE`，但在 iptables 里无法同时做这两件事——`DNAT` 必须在 `PREROUTING`（或 `OUTPUT`）链中调用（因为它可能改变数据包将被路由到哪里），而 `MASQUERADE` 必须在 `POSTROUTING` 中调用（因为它选择的 masquerade 源 IP 取决于最终的路由决策是什么）。

理论上，kube-proxy 可以有一组规则在 `PREROUTING`/`OUTPUT` 中匹配数据包并调用 `-j DNAT`，然后再有一组规则在 `POSTROUTING` 中匹配同样的数据包并调用 `-j MASQUERADE`。但为了效率，它只在 `PREROUTING`/`OUTPUT` 阶段匹配一次：在那里调用 `-j DNAT`，随后调用 `-j KUBE-MARK-MASQ` 在内核的数据包 mark 上置一个比特，作为给自己的提醒。之后在 `POSTROUTING` 阶段，它只有一条规则匹配所有先前被标记的数据包，并对它们调用 `-j MASQUERADE`。

下图是这条「打标记 → 稍后 masquerade」的路径：

{{< figure src="/images/posts/kubernetes/453-iptables-chains-not-api/01-mark-and-masq.svg"
    caption="为什么 kube-proxy 不能一次做完 DNAT 和 MASQUERADE：DNAT 必须发生在路由决策之前（PREROUTING/OUTPUT），而 masquerade 的源地址取决于路由结果，只能放到 POSTROUTING；中间靠数据包 mark 把两次匹配串起来。" >}}

如果你有*大量*规则，需要像 kube-proxy 那样对同一批数据包同时施加 DNAT 和 masquerade，那么你大概会想要类似的安排。但在很多情况下，使用 `KUBE-MARK-MASQ` 的组件只是因为照抄了 kube-proxy 的写法，却没有理解 kube-proxy 为什么要那样做。这些组件中的许多都可以很轻松地改写成分别使用 DNAT 规则和 masquerade 规则。（在不涉及 DNAT 的情况下，使用 `KUBE-MARK-MASQ` 就更没有意义了；直接把你的规则从 `PREROUTING` 搬到 `POSTROUTING` 并调用 `-j MASQUERADE` 即可。）

> 💡 **译注**：为什么 kube-proxy 宁可多用一个 mark 也不愿写两套匹配规则？iptables 的匹配是线性的——数据包要逐条比对规则，规则越多、每条越复杂，单包开销就越大。集群里 Service 和 Endpoint 的数量可以让 `KUBE-SERVICES` 下有几千条规则，如果 `PREROUTING` 和 `POSTROUTING` 各匹配一遍全量规则，开销直接翻倍。打一个 mark 的代价只是一次位运算，`POSTROUTING` 侧则只需一条 `-m mark --mark` 规则，这就是「把判断结果缓存进数据包」的经典做法。反过来说，第三方如果只为了对自己的一小批流量做 masquerade 就照抄这个模式，收益接近零，却平白依赖了一条随时可能消失的链。

### 如果你在使用 `KUBE-MARK-DROP`……

`KUBE-MARK-DROP` 的理由与 `KUBE-MARK-MASQ` 类似：kube-proxy 想在 `nat` 表的 `KUBE-SERVICES` 链中，把丢包决策和其他决策放在一起做，但 `-j DROP` 只能在 `filter` 表中调用。所以它改用 `KUBE-MARK-DROP` 标记数据包，稍后再丢弃。

总的来说，去掉对 `KUBE-MARK-DROP` 依赖的方法与去掉对 `KUBE-MARK-MASQ` 依赖的方法相同。在 kube-proxy 的场景里，把 `nat` 表中对 `KUBE-MARK-DROP` 的使用替换为 `filter` 表中直接的 `DROP` 调用其实很容易，因为 DNAT 规则与丢弃规则之间没有复杂的相互作用，丢弃规则可以简单地从 `nat` 表搬到 `filter` 表。

在更复杂的情况下，可能需要在 `nat` 和 `filter` 两个表中对同样的数据包「重新匹配」一次。

### 如果你靠 kubelet 的 iptables 规则来区分 `iptables-legacy` 与 `iptables-nft`……

从容器内部操作宿主网络命名空间的 iptables 规则的组件，需要某种方式来判断宿主使用的是旧的 `iptables-legacy` 二进制还是较新的 `iptables-nft` 二进制（后者底层对接的是不同的内核 API）。

[`iptables-wrappers`](https://github.com/kubernetes-sigs/iptables-wrappers/) 模块为这类组件提供了一种自动探测系统 iptables 模式的方式，但过去它的做法是假定在任何容器启动之前 kubelet 已经创建了「一大堆」iptables 规则，于是通过比较哪种模式下规则更多，来猜测宿主文件系统里的 iptables 二进制属于哪种模式。

在未来的版本中，kubelet 将不再创建大量 iptables 规则，因此基于规则条数的启发式判断可能会失效。

不过，从 1.24 起，kubelet 总会在它使用的那个 iptables 子系统的 `mangle` 表中创建一条名为 `KUBE-IPTABLES-HINT` 的链。组件现在可以查找这条特定的链，从而知道 kubelet（因而也就可以推测整个系统）使用的是哪个 iptables 子系统。

（另外，自 Kubernetes 1.17 起，kubelet 就在 `mangle` 表中创建了一条名为 `KUBE-KUBELET-CANARY` 的链。这条链未来可能会消失，但在旧版本中当然仍然存在，所以在任何较新的 Kubernetes 版本里，`KUBE-IPTABLES-HINT` 与 `KUBE-KUBELET-CANARY` 至少会有一个存在。）

`iptables-wrappers` 包[已经更新](https://github.com/kubernetes-sigs/iptables-wrappers/pull/3)采用了这套新的启发式判断，所以如果你之前在用它，只要用更新后的版本重新构建容器镜像即可。

## 延伸阅读

清理 iptables 链归属、弃用旧链的项目由 [KEP-3178](https://github.com/kubernetes/enhancements/issues/3178) 追踪。

---

## 总结

- **「能跑」不等于「有保证」**：这些链存在、能用，只是实现细节；Kubernetes 已经明确不为它们提供 API/ABI 稳定性承诺。
- **即将消失的三条链都在 `nat` 表**：`KUBE-MARK-DROP`、`KUBE-MARK-MASQ`、`KUBE-POSTROUTING`，另加 `filter` 表中 `KUBE-FIREWALL` 的 DROP 功能。由 `IPTablesOwnershipCleanup` 门控分期推进，1.25 可手动开启，计划 1.27 默认开启。
- **迁移姿势取决于你用它做什么**：只需要 masquerade 就直接 `-j MASQUERADE`（必要时把规则从 `PREROUTING` 挪到 `POSTROUTING`）；需要和 DNAT 配合才保留标记模式，但应换成自己的链；要丢弃就去 `filter` 表直接 `DROP`。
- **别再用「规则条数」判断 iptables 实现**：改用 `mangle` 表的 `KUBE-IPTABLES-HINT`（1.24+），旧集群可退回 `KUBE-KUBELET-CANARY`（1.17+）。
- **更长期的建议是换 API**：iptables 的命令行工具和内核接口本身已处于弃用状态，RHEL 9 即使走 `iptables-nft` 也会告警，nftables 才是方向。
