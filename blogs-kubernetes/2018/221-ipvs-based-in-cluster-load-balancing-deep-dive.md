# 基于 IPVS 的集群内负载均衡深入解析

> 原文标题：IPVS-Based In-Cluster Load Balancing Deep Dive
> 原文链接：https://kubernetes.io/blog/2018/07/09/ipvs-based-in-cluster-load-balancing-deep-dive/
> 发布日期：2018-07-09
> 原文作者：Jun Du（Huawei）、Haibin Xie（Huawei）、Wei Liang（Huawei）

---

## 核心要点

- 与 iptables 相比，IPVS 用哈希表而非内核规则链来组织转发项，扩展上限从「规则数随规模线性增长」变成「近乎无限」。
- 具体数字对比：5000 节点集群里 2000 个 Service、每个 10 个 Pod，会在每个 worker 节点上留下至少 20000 条 iptables 记录；IPVS 模式下 iptables 规则数是静态的。
- 创建 ClusterIP Service 时 IPVS proxier 做三件事：确保 `kube-ipvs0` dummy 网卡存在、把 Service IP 绑到该网卡、为每个 Service IP 建 IPVS virtual server。
- 一个 Service 与 IPVS virtual server 是 `1:N`（多 IP 的 Service 会产生多个 virtual server），一个 Endpoint 与 virtual server 是 `1:1`。
- IPVS 只做负载均衡，不做 SNAT、hairpin 或包过滤，这四类场景仍回退到 iptables，并用 ipset 把规则数量压住。
- 需要显式加载 `ip_vs`、`ip_vs_rr`、`ip_vs_wrr`、`ip_vs_sh`、`nf_conntrack_ipv4`；1.11 已移除 `SupportIPVSProxyMode` feature gate，1.10 之前需手动开启。

## 导读

这是「4 Days of Kubernetes」系列的第一篇，专门解释 1.11 里 GA 的 IPVS 模式为什么值得替换 iptables。文章先讲 IPVS 是什么、iptables 在什么规模上撑不住，再逐项拆解 kube-proxy 新增的六个参数、Service 到 IPVS 对象的映射关系、端口映射与会话保持的实现细节，最后说明哪些场景必须回退到 iptables 以及 ipset 如何兜住规则爆炸。如果你正在评估要不要在生产的 kube-proxy 上开 `--proxy-mode=ipvs`，这篇是第一手依据。

---

## 引言

**编者按：本文是[深入解析 Kubernetes 1.11 新特性系列](https://kubernetes.io/blog/2018/06/27/kubernetes-1.11-release-announcement/)文章中的一篇。**

正如 [Kubernetes 1.11 发布博客](https://kubernetes.io/blog/2018/06/27/kubernetes-1.11-release-announcement/)所述，我们宣布基于 IPVS 的集群内 Service 负载均衡进入正式可用（GA）阶段。本文带你深入这个特性。

看下面的示意图：

```
                  节点（每个 worker 各有一份）
  ┌────────────────────────────────────────────────────────────────┐
  │  kube-ipvs0（dummy 网卡）                                      │
  │  10.102.128.4/32  ← Service VIP 绑在此，只为让内核愿意收包     │
  │        │                                                       │
  │        ▼                                                       │
  │  IPVS virtual server   TCP 10.102.128.4:3080  rr               │
  │        ├──▶ 10.244.0.235:8080   Masq                           │
  │        └──▶ 10.244.1.237:8080   Masq                           │
  │                                                                │
  │  iptables / ipset：规则数恒定（SNAT、hairpin、端口过滤）       │
  └────────────────────────────────────────────────────────────────┘
```

Service IP 并不存在于任何真实网卡上，它只是被绑到 `kube-ipvs0` 这张 dummy 网卡，让内核愿意接收目的地址为该 IP 的包；真正的转发决策发生在 IPVS 的哈希表里，iptables 只在需要 SNAT、hairpin 或端口过滤时兜底。

## 什么是 IPVS？

**IPVS**（**IP Virtual Server**）构建在 Netfilter 之上，在 Linux 内核里实现传输层负载均衡。

IPVS 被集成进 LVS（Linux Virtual Server），它运行在一台主机上，作为一组真实服务器前面的负载均衡器。IPVS 可以把针对 TCP 与 UDP 服务的请求调度到真实服务器，并让这些真实服务器的服务以「单个 IP 地址上的虚拟服务」的形式出现。因此，IPVS 天然支持 Kubernetes Service。

## 为什么 Kubernetes 需要 IPVS？

随着 Kubernetes 使用量增长，其资源的可扩展性变得越来越重要。尤其是 Service 的可扩展性，对运行大规模工作负载的开发者和公司采用 Kubernetes 至关重要。

kube-proxy 是 Service 路由的基石，它一直依赖久经考验的 iptables 来实现 ClusterIP、NodePort 等核心支持的 Service 类型。然而 iptables 很难扩展到数万个 Service，因为它纯粹是为防火墙目的而设计的，且基于内核中的规则列表。

尽管 Kubernetes 在 v1.6 就已经支持 5000 个节点，但用 iptables 的 kube-proxy 实际上是把集群扩展到 5000 节点的瓶颈。举个例子：在 5000 节点的集群里使用 NodePort Service，如果有 2000 个 Service、每个 Service 有 10 个 Pod，那么每个 worker 节点上至少会产生 20000 条 iptables 记录，这会让内核相当繁忙。

另一方面，基于 IPVS 的集群内 Service 负载均衡在这种情况下能帮上大忙。IPVS 专为负载均衡而设计，使用更高效的数据结构（哈希表），在底层允许近乎无限的扩展。

> 💡 **译注**：为什么 iptables 规则会“爆炸”？每条 Service 规则并不是一条，而是随 Endpoint 数量展开——一个 Service 有 10 个 Endpoint，就要为源地址、目的地址、端口组合写出多条 `DNAT` 规则，且 kube-proxy 每次同步都要整表重写。规则越多，单个包穿越 `NF_INET_*` 钩子链的线性匹配成本越高，同步一次全表也越慢。IPVS 把「选择哪个后端」从「逐条规则匹配」变成「一次哈希查找」，加 Service 只是往哈希表插一行——这才是数量级差别所在。

## 基于 IPVS 的 kube-proxy

### 参数变化

**参数：--proxy-mode**
除了已有的 userspace 与 iptables 模式，IPVS 模式通过 `--proxy-mode=ipvs` 配置。它会隐式地使用 IPVS NAT 模式做 Service 端口映射。

**参数：--ipvs-scheduler**

新增了一个 kube-proxy 参数用于指定 IPVS 负载均衡算法，参数名是 `--ipvs-scheduler`。如果不配置，则 round-robin（rr）是默认值。

- rr: round-robin（轮询）
- lc: least connection（最少连接）
- dh: destination hashing（目的地址哈希）
- sh: source hashing（源地址哈希）
- sed: shortest expected delay（最短期望延迟）
- nq: never queue（从不排队）

未来我们可以实现 Service 级别的调度器（可能通过 annotation），它具有更高优先级并覆盖该值。

**参数：`--cleanup-ipvs`**
与 `--cleanup-iptables` 参数类似，如果为 true，则清理在 IPVS 模式下创建的 IPVS 配置与 iptables 规则。

**参数：`--ipvs-sync-period`**
IPVS 规则刷新的最大间隔（例如 '5s'、'1m'），必须大于 0。

**参数：`--ipvs-min-sync-period`**
IPVS 规则刷新的最小间隔（例如 '5s'、'1m'），必须大于 0。

**参数：`--ipvs-exclude-cidrs`**
一个逗号分隔的 CIDR 列表，IPVS proxier 在清理 IPVS 规则时不应触碰这些 CIDR，因为 IPVS proxier 无法区分 kube-proxy 创建的 IPVS 规则与用户原有的 IPVS 规则。如果你在环境中使用 IPVS proxier 且有自己的 IPVS 规则，必须指定这个参数，否则你原有的规则会被清掉。

### 设计考量

#### IPVS Service 网络拓扑

创建 ClusterIP 类型的 Service 时，IPVS proxier 会做以下三件事：

- 确保节点上存在一张 dummy 网卡，默认为 `kube-ipvs0`
- 把 Service IP 地址绑定到这张 dummy 网卡
- 分别为每个 Service IP 地址创建 IPVS virtual server

示例如下：

```bash
# kubectl describe svc nginx-service
Name:			nginx-service
...
Type:			ClusterIP
IP:			    10.102.128.4
Port:			http	3080/TCP
Endpoints:		10.244.0.235:8080,10.244.1.237:8080
Session Affinity:	None

# ip addr
...
73: kube-ipvs0: <BROADCAST,NOARP> mtu 1500 qdisc noop state DOWN qlen 1000
    link/ether 1a:ce:f5:5f:c1:4d brd ff:ff:ff:ff:ff:ff
    inet 10.102.128.4/32 scope global kube-ipvs0
       valid_lft forever preferred_lft forever

# ipvsadm -ln
IP Virtual Server version 1.2.1 (size=4096)
Prot LocalAddress:Port Scheduler Flags
  -> RemoteAddress:Port           Forward Weight ActiveConn InActConn     
TCP  10.102.128.4:3080 rr
  -> 10.244.0.235:8080            Masq    1      0          0         
  -> 10.244.1.237:8080            Masq    1      0          0
```

请注意，Kubernetes Service 与 IPVS virtual server 之间的关系是 `1:N`。举例来说，考虑一个拥有多个 IP 地址的 Kubernetes Service：External IP 类型 Service 有两个 IP 地址——ClusterIP 与 External IP；此时 IPVS proxier 会创建 2 个 IPVS virtual server，一个对应 Cluster IP，另一个对应 External IP。Kubernetes Endpoint（每个 IP+Port 对）与 IPVS virtual server 的关系则是 `1:1`。

删除 Kubernetes Service 会触发删除对应的 IPVS virtual server、IPVS real server，以及绑定在 dummy 网卡上的 IP 地址。

#### 端口映射

IPVS 有三种代理模式：NAT（masq）、IPIP 与 DR。只有 NAT 模式支持端口映射。kube-proxy 利用 NAT 模式做端口映射。下面的例子展示了 IPVS 把 Service 的 3080 端口映射到 Pod 的 8080 端口：

```bash
TCP  10.102.128.4:3080 rr
  -> 10.244.0.235:8080            Masq    1      0          0         
  -> 10.244.1.237:8080            Masq    1      0
```

#### 会话保持

IPVS 支持基于客户端 IP 的会话保持（持久连接）。当 Service 指定了 session affinity 时，IPVS proxier 会在 IPVS virtual server 上设置一个超时值（默认 180 分钟 = 10800 秒）。例如：

```bash
# kubectl describe svc nginx-service
Name:			nginx-service
...
IP:			    10.102.128.4
Port:			http	3080/TCP
Session Affinity:	ClientIP

# ipvsadm -ln
IP Virtual Server version 1.2.1 (size=4096)
Prot LocalAddress:Port Scheduler Flags
  -> RemoteAddress:Port           Forward Weight ActiveConn InActConn
TCP  10.102.128.4:3080 rr persistent 10800
```

#### IPVS Proxier 中的 iptables 与 ipset

IPVS 负责负载均衡，但它无法处理 kube-proxy 中的其他技巧，例如包过滤、hairpin-masquerade、SNAT 等。

在上述场景中，IPVS proxier 会借助 iptables。具体来说，IPVS proxier 在以下 4 种场景下回退到 iptables：

- kube-proxy 以 `--masquerade-all=true` 启动
- 在 kube-proxy 启动时指定了 cluster CIDR
- 支持 LoadBalancer 类型 Service
- 支持 NodePort 类型 Service

不过我们不想创建太多 iptables 规则，因此采用 ipset 来减少 iptables 规则数量。下面是 IPVS proxier 维护的 ipset 集合表：

| 集合名 | 成员 | 用途 |
| --- | --- | --- |
| KUBE-CLUSTER-IP | 所有 Service IP + port | 为 `masquerade-all=true` 或指定了 `clusterCIDR` 的场景做 masquerade |
| KUBE-LOOP-BACK | 所有 Service IP + port + IP | 为解析 hairpin 问题做 masquerade |
| KUBE-EXTERNAL-IP | Service External IP + port | 为发往 external IP 的包做 masquerade |
| KUBE-LOAD-BALANCER | Load Balancer ingress IP + port | 为发往 LoadBalancer 类型 Service 的包做 masquerade |
| KUBE-LOAD-BALANCER-LOCAL | 带 `externalTrafficPolicy=local` 的 Load Balancer ingress IP + port | 接受发往带 `externalTrafficPolicy=local` 的 Load Balancer 的包 |
| KUBE-LOAD-BALANCER-FW | 带 `loadBalancerSourceRanges` 的 Load Balancer ingress IP + port | 丢弃发往指定了 `loadBalancerSourceRanges` 的 LoadBalancer 类型 Service 的包 |
| KUBE-LOAD-BALANCER-SOURCE-CIDR | Load Balancer ingress IP + port + 源 CIDR | 接受发往指定了 `loadBalancerSourceRanges` 的 LoadBalancer 类型 Service 的包 |
| KUBE-NODE-PORT-TCP | NodePort 类型 Service 的 TCP 端口 | 为发往 NodePort（TCP）的包做 masquerade |
| KUBE-NODE-PORT-LOCAL-TCP | 带 `externalTrafficPolicy=local` 的 NodePort 类型 Service TCP 端口 | 接受发往带 `externalTrafficPolicy=local` 的 NodePort Service 的包 |
| KUBE-NODE-PORT-UDP | NodePort 类型 Service 的 UDP 端口 | 为发往 NodePort（UDP）的包做 masquerade |
| KUBE-NODE-PORT-LOCAL-UDP | 带 `externalTrafficPolicy=local` 的 NodePort 类型 Service UDP 端口 | 接受发往带 `externalTrafficPolicy=local` 的 NodePort Service 的包 |

总的来说，对 IPVS proxier 而言，无论有多少 Service/Pod，iptables 规则数量都是静态的。

{{< figure src="/images/posts/kubernetes/221-ipvs-based-in-cluster-load-balancing-deep-dive/01-ipvs-vs-iptables.svg"
    caption="同一批 Service 在两种模式下的节点侧结构：iptables 模式规则数随 Service×Endpoint 线性增长，IPVS 模式只多一张恒定的 iptables/ipset 兜底表。" >}}

### 以 IPVS 模式运行 kube-proxy

目前，local-up 脚本、GCE 脚本与 kubeadm 都支持通过导出环境变量（`KUBE_PROXY_MODE=ipvs`）或指定参数（`--proxy-mode=ipvs`）来切换 IPVS 代理模式。在运行 IPVS proxier 之前，请确保 IPVS 所需的内核模块已经安装：

```bash
ip_vs
ip_vs_rr
ip_vs_wrr
ip_vs_sh
nf_conntrack_ipv4
```

最后，对 Kubernetes v1.10，feature gate `SupportIPVSProxyMode` 默认被设为 `true`；对 Kubernetes v1.11，该 feature gate 已被完全移除。不过在 v1.10 之前的 Kubernetes 上，你需要显式开启 `--feature-gates=SupportIPVSProxyMode=true`。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的？在我们的每周[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上，以及通过下面的渠道发出你的声音。

感谢你持续的支持与反馈。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入倡导者社区门户 [K8sPort](http://k8sport.org/)
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

---

## 总结

- **换的是数据结构，不是功能**：IPVS 与 iptables 都能实现 ClusterIP/NodePort，但前者的转发项在哈希表里、后者的在规则链里。规模上了万，匹配成本与同步成本的差距就体现出来了。
- **规则数从「随规模增长」变成「恒定」**：iptables 规则数只与是否存在 LoadBalancer/NodePort、是否开了 `masquerade-all`、是否指定 clusterCIDR 有关，与 Service 数量无关——这是把集群推向 5000 节点的关键。
- **别忽略 `--ipvs-exclude-cidrs`**：IPVS proxier 无法区分自己创建的规则与用户手写的规则，节点上本来就有 LVS 配置时不清空这个列表就会误删业务规则，这是最容易踩的坑。
- **架构上是「IPVS 主导 + iptables 兜底」**：`kube-ipvs0` 只解决「内核愿意收这个目的 IP」，NAT/hairpin/端口过滤仍交给 iptables，并用 ipset 把兜底规则压缩成几条集合匹配。
- **两种映射关系要记清**：Service 到 virtual server 是 `1:N`（多 IP 的 Service 会产生多个 VS），Endpoint 到 virtual server 是 `1:1`。这决定了排障时 `ipvsadm -ln` 的输出该怎么读。
- 一句话概括：IPVS 模式把 kube-proxy 的复杂度从「内核规则链长度」转移到了「一张可无限扩容的哈希表」。

