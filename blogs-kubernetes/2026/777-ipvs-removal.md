# 安排 kube-proxy IPVS 后端的移除

> 原文标题：Scheduling the removal of the kube-proxy IPVS backend
> 原文链接：https://kubernetes.io/blog/2026/11/16/ipvs-removal/
> 发布日期：2026-11-16
> 原文作者：Dan Winship (Red Hat)

---

## 核心要点

- kube-proxy 的 `ipvs` 后端在目标上成功了（比 `iptables` 快），但内核 IPVS API 与 Kubernetes Services API 的语义错配，导致它**始终没能正确实现全部边缘场景**。
- `nftables` 后端在 1.29 引入、1.33 GA，设计上就要取代 `iptables` 与 `ipvs`；SIG Network 已在 **1.35 正式弃用 `ipvs`**，并计划在 **1.40 移除**。
- `ipvs` 解决的是 `iptables` 的两个扩展性瓶颈：数据面每个 Service IP 一条规则（新连接匹配是 **O(n)**），以及控制面任何改动都全量重写规则集（大集群会吃掉一整个 CPU 核）。
- 但 IPVS API 没有批量更新，改动量大时 `ipvs` 反而更慢；功能表达力不足的部分又回退到 iptables + ipset，把老问题带了回来。
- 那些为 IPVS「scheduler」而来的人要失望：kube-proxy 在每个节点独立决策、不共享 scheduler 状态，连 Maglev Hashing（`mh`）这类分布式调度器也发挥不出优势，实际效果不比随机选择更好。
- 迁移路径：Kubernetes ≥ 1.36 且内核 ≥ 5.13 建议切 `nftables`（改 kube-proxy 配置后重启即生效）；否则用 `iptables`——2026 年的 `iptables` 后端比 2017 年快得多，切换后建议**重启节点**而不是只重启 kube-proxy。

## 导读

`ipvs` 是 kube-proxy 三个后端里最尴尬的一个：它确实解决了 `iptables` 的性能问题，却因为内核 IPVS API 与 Kubernetes Service 语义不匹配，十几年都没做到 100% 功能对齐，最终被 `nftables` 取代。本文由 SIG Network 的 Dan Winship 撰写，按「为什么写它 → 为什么弃用它 → 怎么迁移」三段把前因后果讲透，并特别澄清了一个流传很广的误解：IPVS scheduler 在 kube-proxy 的架构里根本用不上。

---

kube-proxy 的 `ipvs` 后端当初是一项实验：提供一个性能优于 `iptables` 后端的 service proxy 实现。虽然它达成了这个目标，但内核 IPVS API 与 Kubernetes Services API 的匹配度很差，`ipvs` 后端始终没能正确实现 Kubernetes Service 功能的全部边缘场景。

在 Kubernetes 1.29 中，项目为 kube-proxy 引入了 `nftables` 后端，它在 1.33 晋升 GA。加入 `nftables` 后端背后的部分计划，就是它最终会同时取代 `iptables` 与 `ipvs` 两个后端。由于 `ipvs` 后端尤其复杂、并非 100% 功能完整，并且在架构上与其他两个后端差异很大（因而维护成本更高），Kubernetes SIG Network 决定[自 Kubernetes 1.35 起正式弃用它](https://kubernetes.io/blog/2025/12/17/kubernetes-v1-35-release/#deprecation-of-ipvs-mode-in-kube-proxy)。尽管它目前在 kube-proxy 中仍然可用（会带上一条关于弃用的告警），我们（Kubernetes SIG Network）现在计划在 Kubernetes 1.40 中移除它。因此所有 `ipvs` 用户都应当开始计划迁移到 `nftables` 或 `iptables` 后端。

{{< figure src="/images/posts/kubernetes/777-ipvs-removal/01-timeline.svg"
    caption="kube-proxy 后端的时间线：ipvs 在 1.35 弃用、计划在 1.40 移除，nftables 从 1.29 引入到 1.33 GA，1.36 起才收齐规模相关的性能修复。" >}}

## 为什么要写 `ipvs` 后端？

`ipvs` 后端最初是为了修掉 `iptables` 后端的两种不同性能问题：

- 第一，`iptables` 在*数据面*延迟上有问题（即客户端与服务建立新连接的速度），因为 kube-proxy 会为每个 service IP 写一条单独的 iptables 规则，于是每个新连接都需要依次匹配一长串规则，其规模是集群中 Service 数量的 **O(n)**。
- 第二，它在*控制面*延迟上的问题更大（即 kube-proxy 处理 Service 与 Endpoint 变更、并更新数据面规则的速度），因为只要任何 Service 或 Endpoint 发生变更，kube-proxy 就会重写整个 iptables 规则集。规则列表本身相对 Endpoint 总数只是 **O(n)**，但处理更新后规则集所需的时间、RAM 和 CPU 增长得比这更快。在非常大的集群里，kube-proxy 会一直占满一个 CPU 核，只为了处理 iptables 更新。（事实上，控制面的扩展性问题足够严重，以至于对大多数用户来说，根本不可能把集群长到数据面扩展性问题变得可见的规模。）

`ipvs` 后端解决了这两个扩展性问题。数据面问题基本是自动解决的，因为内核 IPVS 子系统使用哈希表而不是线性查找。控制面问题的解法是**不**在每次更新时重写整个规则集。（内核 IPVS API 本来也没有批量更新的能力，所以这某种程度上是被迫的。）

{{< figure src="/images/posts/kubernetes/777-ipvs-removal/02-iptables-vs-ipvs.svg"
    caption="ipvs 当年要修的两个问题：iptables 的线性匹配与全量重写，ipvs 用哈希表和增量更新化解——但也付出了「表达能力不足、得回退 iptables」的代价。" >}}

## 为什么现在要弃用 `ipvs` 后端？

几乎从一开始，`ipvs` 后端就问题不断。

第一版与 `iptables` 后端并非 100% 兼容，但当时的设想是这会在后续逐步修好。不幸的是，原作者转去做 Kubernetes 生态之外的其他事情了（在开源世界里这种事难免发生），而找到愿意维护这份代码的新人花了不少时间。

与此同时，随着人们在越来越大的集群里使用 `ipvs` 后端，它自身的扩展性问题也开始显现。特别是 IPVS API 缺少批量更新操作，这意味着虽然 `ipvs` 后端在做少量小改动时比 `iptables` 更快，但在一次做大量改动时可能更慢。而且由于 IPVS API 能力相当有限，kube-proxy 的 `ipvs` 后端不得不回退到用 iptables 来实现 Kubernetes Service 超出基本「负载均衡」之外的诸多特性，于是又撞上了 `iptables` 后端那些同样的扩展性问题。虽然 `ipvs` 后端试图通过为部分规则使用 `ipset` 来缓解，但这又一次撞上没有批量更新 API 的问题。此外，`ipvs` 后端使用 iptables 这一事实，意味着它继承了与 `iptables` 后端相同的长期支持问题：Red Hat 计划从 Red Hat Enterprise Linux 中彻底移除 iptables API，这也就意味着 `ipvs` kube-proxy 后端将不再对 RHEL 上的 Kubernetes 用户可用。

### IPVS scheduler 怎么办？

除了性能，一些用户对 `ipvs` 后端兴奋的另一个原因，是有望从多种 IPVS「scheduler」中选择一种，来把流量分发给 endpoint，而不是依赖 `iptables`（以及 `nftables`）所用的简单随机选择。

不幸的是，kube-proxy 使用 IPVS 的方式，使它无法以*有用的*方式使用大多数 IPVS scheduler。问题在于 kube-proxy 是一个运行在集群所有节点上的分布式服务，但不同节点上的 kube-proxy 进程并不共享它们的 IPVS scheduler 状态，因此每个节点在挑选 endpoint 时，都不知道其它节点上的客户端在发生什么。即便是那些设计为以分布式方式工作的 scheduler，在 kube-proxy 的语境里通常也不会比随机选择更好。例如 `mh` scheduler 使用 Maglev Hashing 来选择 endpoint，理论上允许极其高效的分布式负载均衡。但那种效率只在[某种特定的两层负载均衡器设计](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/44824.pdf)语境下成立，而 kube-proxy 没有合适的架构去扮演那种设计里的*任何*一层。

{{< figure src="/images/posts/kubernetes/777-ipvs-removal/03-scheduler-blind.svg"
    caption="IPVS scheduler 为什么用不起来：kube-proxy 在每个节点各有一份独立状态，谁也不知道别的节点上客户端的分布，任何需要全局视野的调度算法都失去了输入。" >}}

> 💡 **译注**：这一点值得单独强调，因为「IPVS 支持多种调度算法」是 `ipvs` 模式最常见的推荐理由。调度算法的价值取决于它能看到的信息——`mh`（Maglev）之所以高效，是因为 Google 的 Maglev 里存在一个掌握全局的前端层，由它做一致性哈希。而 kube-proxy 是**每个节点本地**做 DNAT 决策的，节点之间没有共享状态也没有一致性哈希环，等于把全局调度问题拆成了 N 个互不知情的局部决策。这也解释了为什么另外两个后端干脆只用随机选择：在缺少全局信息时，随机是简单且接近最优的选择。

## 迁移离开 `ipvs`

### 切换到 `nftables`

如果你运行的是 Kubernetes 1.36 或更高版本，节点上的 Linux 发行版使用内核 5.13 或更高，并且你在用 `ipvs` proxy mode，那么 Kubernetes 建议切换到 kube-proxy 的 `nftables` 模式。（尽管 `nftables` 后端自 Kubernetes 1.33 起已经 GA——并且完全可用——但此后还有一些与性能和规模相关的修复，没有回合到 1.36 之前的版本。）

`nftables` 后端得到完整支持、功能完备，性能甚至*略*优于 `ipvs`：

（更高的柱代表更长的延迟。「p50」这一组是平均连接建立延迟。注意这张图里即使最大的数字也相当小；重点不是声称 `nftables` 比 `ipvs`（明显地）更快，只是说明它不像 `iptables` 那样*更慢*。）

切换的简单程度不亚于修改 kube-proxy 配置并重启 kube-proxy。例如在通过 kubeadm 部署的集群里，把 `kube-proxy` ConfigMap 中的 `mode: ipvs` 改成 `mode: nftables`，然后重启 kube-proxy Pod，具体做法见[重新配置 kubeadm 集群](/docs/tasks/administer-cluster/kubeadm/kubeadm-reconfigure/#applying-kube-proxy-configuration-changes)的文档。（如果你还覆盖了其它 `ipvs` 专属的 kube-proxy 配置，也需要把它们改成[对应的 `nftables` 选项](/docs/reference/config-api/kube-proxy-config.v1alpha1/#kubeproxy-config-k8s-io-v1alpha1-KubeProxyNFTablesConfiguration)。）

### 切换到 `iptables`：「它没有你想的那么慢！」

如果你无法切换到 `nftables`——要么因为你在用较老版本的 Kubernetes，要么因为集群跑在不够新、不支持 `nftables` 后端的旧 Linux 发行版上——你可能可以直接切到 `iptables` 后端，它自 2017 年 `ipvs` 后端被创造出来以来已经大幅改进：

- 生成的规则集经过优化，去掉了冗余与无关的规则（[#57461](https://github.com/kubernetes/kubernetes/pull/57461)、[#60306](https://github.com/kubernetes/kubernetes/pull/60306)、[#96959](https://github.com/kubernetes/kubernetes/pull/96959)、[#108251](https://github.com/kubernetes/kubernetes/pull/108251/changes/37ada4b04f4a21daf0e3628c63226531b51ee6bf)），从而降低了数据面延迟。
- 生成规则集的代码经过优化，做了更少的内存分配，并避免不必要地重复计算相同信息（[#65755](https://github.com/kubernetes/kubernetes/pull/65755)、[#65902](https://github.com/kubernetes/kubernetes/pull/65902)、[#67948](https://github.com/kubernetes/kubernetes/pull/67948)、[#85617](https://github.com/kubernetes/kubernetes/pull/85617)、[#90103](https://github.com/kubernetes/kubernetes/pull/90103)、[#97238](https://github.com/kubernetes/kubernetes/pull/97238/changes/4c8b190372aaf6eb6ccce07d1763d2d4e26eb98d)），从而降低了 resync 时的 CPU 与内存占用。
- `iptables` kube-proxy 现在不再做「先检查规则当前状态，再更新到新状态」，而是「假定当前状态是正确的，基于该假定更新到新状态，只有更新失败时才显式检查当前状态」。这大幅提升了 resync 速度，因为在大型集群里，即便是*读取* iptables 规则集也是极其缓慢的（[#81517](https://github.com/kubernetes/kubernetes/pull/81517)、[#110334](https://github.com/kubernetes/kubernetes/pull/110334)、[#114181](https://github.com/kubernetes/kubernetes/pull/114181)）。
- 在 iptables API 的限制范围内尽可能做到：kube-proxy 的 iptables 后端现在只为自上次同步以来发生变更的 Service/Endpoint 更新 iptables 规则，而不是每次都重写整个规则集（[#110268](https://github.com/kubernetes/kubernetes/pull/110268) / [KEP-3453](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/3453-minimize-iptables-restore/README.md)）。

这样做的净结果是：2026 年的 `iptables` 后端虽然仍不如 `ipvs` 后端，但至少比 2017 年的 `iptables` 后端**好得多**，许多过去认为 `iptables` 不可用的人，现在用它不会有问题。

和切换到 `nftables` 一样，切换到 `iptables` 主要只是更新 kube-proxy 配置的事，不过出于技术原因，这种情况我们建议在修改 kube-proxy 配置后重启每个节点，而不只是重启 kube-proxy。

## 延伸阅读

- [KEP-5495](https://github.com/kubernetes/enhancements/blob/master/keps/sig-network/5495-deprecate-ipvs-mode-in-kube-proxy/README.md) 给出了 kube-proxy IPVS 弃用的完整时间线与计划。
- 博文 [「NFTables mode for kube-proxy」](/blog/2025/02/28/nftables-kube-proxy/) 提供了更多关于 `nftables` 模式、以及它相对 `ipvs` 与 `iptables` 的性能信息。

---

## 总结

- **1.35 弃用、1.40 移除**：`ipvs` 目前仍可用但会告警，留出的迁移窗口就是 1.36–1.39 这几个版本，越早迁移越安全。
- **首选 `nftables`**：功能完备、属于长期方向，性能略优于 `ipvs`；条件是 Kubernetes ≥ 1.36、内核 ≥ 5.13，且把 `ipvs` 专属配置一并改成对应的 `nftables` 选项。
- **退路是 `iptables`**：2026 年的 `iptables` 后端经过规则集精简、resync 假说式更新、按变更增量写入等多项优化（KEP-3453），已远好于 2017 年；切换后建议重启节点。
- **别再为 scheduler 留恋 `ipvs`**：kube-proxy 是每节点独立决策的分布式实现，缺少全局视野，Maglev 这类算法发挥不出设计优势。
- **还有一个外部约束**：RHEL 移除 iptables API 的计划会让 `ipvs` 后端在 RHEL 上消失，这不是 Kubernetes 侧的选择题。
