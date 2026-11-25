# kube-proxy 的 nftables 模式

> 原文标题：NFTables mode for kube-proxy
> 原文链接：https://kubernetes.io/blog/2025/02/28/nftables-kube-proxy/
> 发布日期：2025-02-28
> 原文作者：Dan Winship (Red Hat)

---

## 核心要点

- kube-proxy 的 nftables 模式在 1.29 以 Alpha 引入，当前是 Beta，预计 1.33 GA；即便 GA，iptables 仍是默认后端。
- 数据面延迟：iptables 模式下每个 Service 一条顶层规则，包匹配是 **O(n)**；nftables 用一张 verdict map 加一条规则，查表近似 **O(1)**。
- 控制面延迟：nftables 每次同步的更新量只与「变化了的」Service/endpoint 数量成正比，而 `iptables-restore` 每次仍需要提交 O(n) 大小的更新。
- 门槛：需要 **5.13 或更新** 的内核，宿主 `nft` 命令行工具需 ≥ 1.0.0，否则可能干扰系统上其他 nftables 使用者。
- 有意的不兼容：nftables 模式下 NodePort 服务只在其节点的默认 IP 上可达，不再像 iptables 模式那样在所有 IP（含 `127.0.0.1`）上可达。
- IPVS 模式的长期前景暗淡：它的性能优势已被 nftables 追平且略胜，却没有 `kube-ipvs0`、本地/远端 endpoint 差异这些包袱。

## 导读

这篇文章回答的是「几万个 Service 的集群里，kube-proxy 为什么撑不住，nftables 又为什么能撑住」。答案分两层：数据面上，iptables 的 `KUBE-SERVICES` 链要求逐条匹配 Service IP，首包延迟随 Service 数量线性增长；控制面上，`iptables-restore` 作为 API 的粒度太粗，每次同步都必须提交与 Service 总量同阶的更新，于是 kube-proxy 不得不用 `minSyncPeriod` 限流。nftables 用 verdict map 把匹配压成一次哈希查找，并把更新粒度缩小到「变化量」，顺带消除了组件间的全局锁竞争。作者也诚实列出了现阶段不该上的理由，以及对 IPVS 后端的最终判断。

一个新 nftables 模式在 Kubernetes 1.29 中作为 Alpha 特性引入。它目前处于 Beta，
预计在 1.33 转为 GA。新模式修复了 iptables 模式长期存在的性能问题，所有运行在
较新内核上的用户都值得试一试。（出于兼容性考虑，即使 nftables 转 GA，iptables
仍将是**默认**后端。）

## 为什么需要 nftables？第一部分：数据面延迟

iptables 的 API 是为实现简单防火墙而设计的，在支撑大型 Kubernetes 集群（数万个
Service）的 Service 代理时存在扩展性问题。

一般来说，kube-proxy 在 iptables 模式下生成的规则集，其 iptables 规则条数与
Service 数量加上 endpoint 总数成正比。尤其是在规则集顶层，会为每个可能的
Service IP（和端口）各准备一条规则，用于测试包的目的地址是否是它：

```
# If the packet is addressed to 172.30.0.41:80, then jump to the chain
# KUBE-SVC-XPGD46QRK7WJZT7O for further processing
-A KUBE-SERVICES -m comment --comment "namespace1/service1:p80 cluster IP" -m tcp -p tcp -d 172.30.0.41 --dport 80 -j KUBE-SVC-XPGD46QRK7WJZT7O

# If the packet is addressed to 172.30.0.42:443, then...
-A KUBE-SERVICES -m comment --comment "namespace2/service2:p443 cluster IP" -m tcp -p tcp -d 172.30.0.42 --dport 443 -j KUBE-SVC-GNZBNJ2PO5MGZ6GT

# etc...
-A KUBE-SERVICES -m comment --comment "namespace3/service3:p80 cluster IP" -m tcp -p tcp -d 172.30.0.43 --dport 80 -j KUBE-SVC-X27LE4BHSL4DOUIK
```

这意味着，当一个包到达时，内核把它与所有 Service 规则逐一比对所花的时间，在
Service 数量上是 **O(n)**。随着 Service 数量增长，新连接首包的平均延迟和最坏
延迟都会上升（最好、平均、最坏三者之间的差距，主要取决于某个 Service IP 在
`KUBE-SERVICES` 链中出现得靠前还是靠后）。

相比之下，在 nftables 里，写这类规则集的常规做法是用**一条**规则，配合一张
「verdict map」完成分发：

```
table ip kube-proxy {

        # The service-ips verdict map indicates the action to take for each matching packet.
	map service-ips {
		type ipv4_addr . inet_proto . inet_service : verdict
		comment "ClusterIP, ExternalIP and LoadBalancer IP traffic"
		elements = { 172.30.0.41 . tcp . 80 : goto service-ULMVA6XW-namespace1/service1/tcp/p80,
                             172.30.0.42 . tcp . 443 : goto service-42NFTM6N-namespace2/service2/tcp/p443,
                             172.30.0.43 . tcp . 80 : goto service-4AT6LBPK-namespace3/service3/tcp/p80,
                             ... }
        }

        # Now we just need a single rule to process all packets matching an
        # element in the map. (This rule says, "construct a tuple from the
        # destination IP address, layer 4 protocol, and destination port; look
        # that tuple up in "service-ips"; and if there's a match, execute the
        # associated verdict.)
	chain services {
		ip daddr . meta l4proto . th dport vmap @service-ips
	}

        ...
}
```

由于只有一条规则、且是一次大致 **O(1)** 的映射查找，包的处理时间几乎恒定，
与集群规模无关，最好/平均/最坏三种情况也非常接近。下图把单个包的处理链路拆开：

{{< figure src="/images/posts/kubernetes/620-nftables-kube-proxy/02-packet-path.svg"
    caption="nftables 模式的单包路径：目的 IP、L4 协议、目的端口组成元组后一次性查 verdict map，命中即 goto 到对应 Service 链完成 DNAT。" >}}

但请注意 iptables 与 nftables 两张图的纵轴刻度差异巨大！在 5000 和 10000 个
Service 的集群里，nftables 的 p50（平均）延迟大致等于 iptables 的 p01（近似
最好情况）延迟。在 30000 个 Service 的集群里，nftables 的 p99（近似最坏情况）
延迟甚至比 iptables 的 p01 延迟还快上几微秒！下面是两组数据放在一起的样子，
不过你可能得眯着眼睛才能看清 nftables 的结果：

{{< figure src="/images/posts/kubernetes/620-nftables-kube-proxy/01-iptables-vs-nftables.svg"
    caption="两种后端的信息组织方式：iptables 靠规则条数表达 N 个 Service，nftables 把 N 个 Service 收进一张映射表、只留一条匹配规则。" >}}

> 💡 **译注**：这里的关键不是「快了几微秒」，而是延迟曲线的**形状**变了。iptables
> 的 P50/P99 会随 Service 数量整体上移、且尾部越拉越长，扩容时 SLO 会被悄悄吃掉；
> nftables 的曲线几乎是水平的，意味着集群规模不再是一个容量规划变量。原文的两组
> 对比图未能随正文抓取下来，数据出处见文末 "From Observability to Performance"。

## 为什么需要 nftables？第二部分：控制面延迟

大集群里数据面延迟的改善固然很好，但 iptables 版 kube-proxy 还有另一个问题，它
往往让用户连把集群扩到那个规模都做不到：当 Service 及其 endpoint 发生变化时，
kube-proxy 编写新 iptables 规则所花的时间。

无论 iptables 还是 nftables，规则集整体的大小（实际规则加上关联数据）在 Service
与 endpoint 的总数上都是 **O(n)**。最初，iptables 后端在每次更新时都会重写每一条
规则，在数万个 Service 的情况下，这会膨胀成几十万条 iptables 规则。从 Kubernetes
1.26 开始，我们着手改进 kube-proxy，让它能在每次更新时跳过**大部分**未变的规则，
但 `iptables-restore` 作为 API 的局限意味着，仍然总是必须提交一个在 Service 数量上
为 **O(n)** 的更新（尽管常数比过去明显小了）。即便有了这些优化，仍可能需要动用
kube-proxy 的 `minSyncPeriod` 配置项，以确保它不会把醒着的每一秒都花在推送 iptables
更新上。

nftables 的 API 允许做细得多的增量更新，当 nftables 模式的 kube-proxy 执行一次更新时，
更新的大小只与「自上次同步以来发生变化的 Service 和 endpoint 数量」成正比，
与 Service 与 endpoint 的总数无关。nftables API 还允许每个使用 nftables 的组件拥有
自己私有的 table，这也意味着不存在 iptables 那种组件之间的全局锁竞争。因此，
kube-proxy 的 nftables 更新可以比 iptables 高效得多。

（很遗憾，这部分我没有漂亮的图表。）

## 为什么不（现在）用 nftables？

话虽如此，眼下还是有几点理由让你不要立刻切换到 nftables 后端。

第一，代码还比较新。虽然它有大把单元测试、在我们的 CI 系统里表现正常，也已经被
多位用户在真实环境中使用，但它积累的真实使用量远不及 iptables 后端，所以我们不能
保证它同样稳定、没有 bug。

第二，nftables 模式无法在较旧的 Linux 发行版上运行；目前它要求 5.13 或更新的内核。
此外，由于早期版本的 `nft` 命令行工具存在 bug，你不应在宿主机文件系统中装有旧版
（早于 1.0.0）`nft` 的节点上以 nftables 模式运行 kube-proxy（否则 kube-proxy 对
nftables 的使用可能干扰系统上其他使用 nftables 的地方）。

第三，你的集群里可能有其他网络组件，例如 Pod 网络或 NetworkPolicy 实现，尚不支持
nftables 模式的 kube-proxy。你应当查阅这些组件的文档（或论坛、bug tracker 等），
看它们是否与 nftables 模式存在冲突。（多数情况下不会有问题：只要它们不试图直接
操作或覆盖 kube-proxy 的 iptables 规则，就不关心 kube-proxy 用的是 iptables 还是
nftables。）另外，尚未更新的可观测性与监控工具，在 nftables 模式下报告的 kube-proxy
数据可能比 iptables 模式少。

最后，nftables 模式的 kube-proxy 有意没有做到与 iptables 模式 100% 兼容。有几个
kube-proxy 的老特性，其默认行为在安全性、性能或直觉性上不如我们所愿，但我们认为
修改默认值会造成兼容性破坏。既然 nftables 模式是可选加入的，这就给了我们一个机会
去修正那些糟糕的默认值，同时又不破坏那些没预期会有变化的用户。（具体来说，在
nftables 模式下，NodePort 服务现在只能通过其节点的默认 IP 访问，而 iptables 模式下
可以通过所有 IP 访问，包括 `127.0.0.1`。）
[kube-proxy 文档](https://kubernetes.io/docs/reference/networking/virtual-ips/#migrating-from-iptables-mode-to-nftables)
对此有更多信息，包括你可以查看哪些指标来判断自己是否依赖了被改变的功能，以及有哪些
配置项可以换取更向后兼容的行为。

## 试用 nftables 模式

准备好试了吗？在 Kubernetes 1.31 及之后，你只需给 kube-proxy 传
`--proxy-mode nftables`（或在 kube-proxy 配置文件中设置 `mode: nftables`）。

如果你用 kubeadm 搭建集群，kubeadm 文档说明了
[如何把 `KubeProxyConfiguration` 传给 `kubeadm init`](/docs/setup/production-environment/tools/kubeadm/control-plane-flags/#customizing-kube-proxy)。
你也可以
[用 `kind` 部署基于 nftables 的集群](https://kind.sigs.k8s.io/docs/user/configuration/#kube-proxy-mode)。

你还可以把现有集群从 iptables（或 ipvs）模式转换为 nftables：更新 kube-proxy 配置
并重启 kube-proxy Pod 即可。（不需要重启节点：以 nftables 模式重启时，kube-proxy
会删除已有的 iptables 或 ipvs 规则；同样地，如果你之后回退到 iptables 或 ipvs 模式，
它会删除已有的 nftables 规则。）

## 未来计划

如前所述，虽然 nftables 现在是 kube-proxy **最好**的模式，但它不是**默认**模式，
我们目前也还没有改变这一点的计划。我们会长期继续支持 iptables 模式。

IPVS 模式的未来则不那么确定：它相对 iptables 的主要优势是更快，但 IPVS 架构与 API
的某些方面对 kube-proxy 的用途来说很别扭（例如 `kube-ipvs0` 设备上必须挂上**每一个**
Service IP 地址），而且 Kubernetes Service 代理语义的某些部分很难用 IPVS 实现
（特别是有些 Service 必须根据客户端是本地还是远端而给出不同的 endpoint）。而现在，
nftables 模式拥有与 IPVS 模式相同的性能（实际上还略好一点），却没有任何这些缺点：

（理论上 IPVS 模式还有另一个优势：可以使用 IPVS 的其他功能，比如用于均衡 endpoint
的另一种「schedulers」。实践中这并不太有用，因为 kube-proxy 在每台节点上独立运行，
各节点上的 IPVS scheduler 无法与其他节点上的代理共享状态，于是「更聪明地均衡流量」
这件事也就无从谈起。）

尽管 Kubernetes 项目没有立即弃用 IPVS 后端的计划，但它在长期看大概是注定要被淘汰的，
目前正在使用 IPVS 模式的人应该转而试试 nftables 模式（如果你认为 nftables 模式缺少
某些无法绕开的功能，请提 bug）。

## 了解更多

- 「[KEP-3866: Add an nftables-based kube-proxy backend](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/3866-nftables-proxy/README.md)」
  记录了这个新特性的历史。
- 「[How the Tables Have Turned: Kubernetes Says Goodbye to IPTables](https://youtu.be/yOGHb2HjslY?si=6O4PVJu7fGpReo1U)」，
  来自 KubeCon/CloudNativeCon North America 2024，讲的是把 kube-proxy 和 Calico 从
  iptables 移植到 nftables。
- 「[From Observability to Performance](https://youtu.be/uYo2O3jbJLk?si=py2AXzMJZ4PuhxNg)」，
  来自 KubeCon/CloudNativeCon North America 2024。（本文的 kube-proxy 延迟数据出自这里；
  [图表的原始数据](https://docs.google.com/spreadsheets/d/1-ryDNc6gZocnMHEXC7mNtqknKSOv5uhXFKDx8Hu3AYA/edit)
  也可获取。）

## 总结

- **两条延迟曲线，两种病因**：数据面是「匹配次数」问题（每条规则一次比对 → 一次查表），控制面是「更新粒度」问题（全量 O(n) 重写 → 只提交变化量）。只优化其中一个，大集群仍然会卡。
- **默认后端短期不会变**：nftables 是「最好」但不是「默认」，iptables 会被长期支持；迁移是显式 opt-in 的动作，不是版本升级的自然结果。
- **迁移有硬门槛，要先查内核和 `nft` 版本**：内核 ≥ 5.13、宿主 `nft` ≥ 1.0.0，且需确认 Pod 网络、NetworkPolicy 实现与监控工具都认得这个新后端。
- **NodePort 的可达范围变了**：从「所有 IP 含 `127.0.0.1`」收窄为「节点默认 IP」，这是有意为之的默认值修正，靠 `127.0.0.1` 访问 NodePort 的用法会直接失效。
- **切换不需要重启节点**：改配置后重启 kube-proxy Pod 即可，它会自行清理另一种模式留下的规则；回退同理。
- **IPVS 的时代基本结束**：性能优势被追平、架构包袱（`kube-ipvs0`、本地/远端 endpoint 语义）却一个没少，现有 IPVS 用户应尽快试 nftables。
