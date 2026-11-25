# 本地也能有云一样的 Kubernetes 负载均衡器吗？

> 原文标题：A cloud-like on-prem load balancer for Kubernetes?
> 原文链接：https://www.cncf.io/blog/2022/02/21/a-cloud-like-on-prem-load-balancer-for-kubernetes/
> 发布日期：2022-02-21
> 原文作者：Alex Saroyan

---

## 核心要点

- 云上给 Kubernetes 应用暴露公网入口，写一行 `type: LoadBalancer` 就够了；本地要复刻这套体验，难点不在负载均衡算法，而在「谁来按需、自动地配置网络」。
- 以太网交换机的 ECMP 只能按 IP／端口做哈希选路，无法按目的 TCP 端口挑不同后端，用它做 L4 负载均衡就只能让每个应用独占一个公网 IP，资源浪费极大。
- 把 L4 负载均衡器跑在 Kubernetes 节点上（MetalLB、KubeVIP、Cilium）要面对静态路由单点、BGP 与 Calico CNI 争抢配置、节点上直接持有公网 IP 三类问题。
- 网络网关本来就要为每个进出包改写信头来完成路由，在这里再叠一层 L4 负载均衡几乎不改变网络架构，额外开销极小，是功能最「有机」的落点。
- 专用负载均衡设备（如 F5）对「只想把 K8s 应用暴露出去」属于过杀：它的价值在 L7 能力，而路由／NAT 往往还得另配一台设备。
- Linux 上的 FRR + nftables 已经凑齐全部积木，配合 DPDK／SmartNIC 可做到单节点 100Gbps 级别的路由与 L4 负载均衡。

## 导读

这篇文章要回答的是：在私有云里，Kubernetes 的 `LoadBalancer` 型 Service 该由哪一层设备来兑现。作者以自己早年做网络运维的经历开场——过去配一个负载均衡器要开单、等好几天，而云上这件事是「立等可取」，于是问题变成「本地怎么做出同样的自助体验」。文章把候选位置逐一摆上桌：以太网交换机、Kubernetes 节点、网络网关，分别给出适用边界和不适用理由，最后落到「Linux 网关 + FRR + nftables + Netris Operator」这套具体实现。读完你能拿到一张判断表：你的环境该把 L4 负载均衡放在哪里，以及为什么放在那里。

---

## 云从业者希望从四层负载均衡器那里得到什么体验？

公有云厂商通过自动开通并配置应用所需的服务，提供了极大的便利。

所有主流公有云厂商都提供按需的负载均衡器服务，你用它把 Kubernetes 应用暴露到公网；或者你用 Ingress controller，由 Ingress controller 使用这个按需负载均衡器，把它自己的公网 TCP 端口暴露到互联网。

### 怎么在本地私有云里拿到同样的云式体验？

**一个现代四层负载均衡器（L4LB）的最低期望：**

- 与 Kubernetes 原生集成
- 立即、按需开通
- 可管理：K8s CRD、Terraform、RestAPI、直观的 GUI
- 高可用
- 可横向扩展
- TCP/HTTP 健康检查
- 易安装、易使用（L4LB 不是什么火箭科学）

**一个现代四层负载均衡器（L4LB）的加分项：**

- 跑在通用硬件上
- 支持 DPDK／SmartNIC 硬件加速
- 基于广为人知的开源生态与标准协议（不要封闭的黑盒）

## 在我的架构里，四层负载均衡功能放在哪里最实际？

### 以太网交换机可以负载均衡流量，但这适合 Kubernetes 吗？

以太网交换机的主要职责，是在私有云内的应用服务器之间提供最高性能的通信。现代以太网交换机能够基于 IP 地址与 TCP/UDP 端口号做哈希算法，从而对网络流量做负载均衡。这种负载均衡手法常见于二层（例如 LAG 接口的均衡）和三层（例如跨 switch fabric 的 ECMP）。基于 ECMP 的三层负载均衡也可以用于服务器流量的均衡，在 ROH（routing-to-host，路由到主机）这类高性能内容分发架构里很常见。这种做法的好处是性能极高，坏处是**无法区分不同的 TCP 端口**。因此每个应用、每个 TCP 端口都需要一个专属的公网 IP 地址，等于白白消耗这种稀缺资源。

> 💡 **译注**：ECMP 的哈希结果只决定「这条流走哪条等价路径」，它是一次选路计算，而不是一次服务选择计算。哈希键（五元组）和哈希函数都由交换芯片固定下来，不可编程；而 L4 负载均衡要的是「目的端口 80 → 后端 A 组，目的端口 3306 → 后端 B 组」，这需要按端口查表、再改写目的地址。交换机 ASIC 不为这件事设计，所以只能退化成「一个公网 IP 对一个应用」，于是本节说的浪费就发生了。

#### 结论：以太网交换机适合三层负载均衡，不适合四层，因此不适合做 Kubernetes 的负载均衡器（`service` 类型 `LoadBalancer`）。

### 直接在应用服务器上跑四层负载均衡器实际吗？

在 Kubernetes 节点上跑 L4 负载均衡器有多种方案，包括 Metallb、KubeVIP，或者干脆用 nodeport 配合 kubeproxy 或 Cilium。这些方法在 Kubernetes 侧实现起来相当简单。难点是：**如何把流量从网络网关路由到这些 Kubernetes 负载均衡器**。如果用静态路由，那意味着所有发往任意节点上任意容器的入向请求，都被迫只经由一个节点进入 Kubernetes 集群，这既可能形成瓶颈，也带来高可用问题。

更好的做法是使用动态路由协议（例如 Metallb 搭配 BGP），这能解决高可用问题。在这种方案里，前端公网 IP 存在于每个 Kubernetes 节点上（anycast），物理网络（你的交换机或路由器）把流量做三层负载均衡，发往所有跑着 Metallb 的 Kubernetes 节点。每个 Kubernetes 节点需要做一次四层查表，判断目的应用是否就运行在本节点上。但大多数情况下，它还得再做一次转发，把流量（穿过物理网络）送到真正跑着目的容器的那个节点，于是形成次优路由。

此外，在这种场景里用 BGP 做负载均衡，会和「把 BGP 用于其他目的」相冲突。常见例子是与 Calico CNI 的冲突。

参考：

<https://metallb.universe.tf/configuration/calico/#workaround-peer-with-spine-routers>

<https://docs.projectcalico.org/networking/bgp>

#### 结论：应用服务器不是做负载均衡的最佳位置。

- 可能形成次优路由
- 在 Kubernetes 节点上直接持有公网 IP 地址（安全风险）
- 每次增加／迁移／移除 Kubernetes 节点，都要改路由器／交换机上的 BGP 配置
- 与 Calico CNI 冲突

下图把「交换机做 L3」和「网关做 L4」两种落点的能力差异并排放：

{{< figure src="/images/posts/cncf/188-a-cloud-like-on-prem-load-balancer-for-kubernetes/01-switch-vs-gateway.svg"
    caption="交换机的 ECMP 只能按五元组哈希做 L3 分发，无法按目的端口挑后端；网络网关可以在做路由的同时按端口 DNAT 到不同后端。" >}}

## 为什么网络网关是做四层负载均衡的好位置？

每个私有网络都需要某种网络网关。它可以是一台 Linux 路由器、一个便宜的盒子，或者一台昂贵的专用高性能路由器。每一个进出私有云的包，都要经过网络网关的路由决策流程。不管怎样，网关为了路由本来就要改写信头。在这里再叠加一层四层负载均衡功能，不改变你的网络架构，加在网关上的开销也很小。所以网络网关几乎就是四层负载均衡功能的天然落点。

## 有哪些（适合 Kubernetes 的）选项？

### 用专用负载均衡设备（如 F5）做四层 K8s 负载均衡器，是不是过杀？

一些现代负载均衡设备提供了与 Kubernetes 的集成。专用负载均衡器提供许多种复杂而昂贵的负载均衡服务，四层只是其中很小的一部分。如果你的目标只是把 Kubernetes 应用暴露出去、或把流量路由进 Kubernetes，那么专用负载均衡器就是过杀。而且多数专用负载均衡器并不是为路由或 NAT 这类网关必备功能设计的，所以它们还需要一台独立的路由器作为单独设备。反过来也成立：大多数路由器不提供四层负载均衡功能。

### 实用、云式的网络网关，且与 Kubernetes 原生集成

一台 Linux 机器，加上可选的 DPDK／SmartNIC 加速，就能组成一台出色的网络网关，既做四层负载均衡，又与 Kubernetes 原生集成。几乎所有常见 Linux 发行版都具备最低限度的积木，即二层、三层、四层网络功能。

- FRR（Free Range Routing）是一套开源路由协议栈，它拥有最先进的 BGP 协议实现之一，与传统网络路由器相当。
- Nftables（就像 iptables，但更好）具备包过滤功能，可以查看 IP 包头里的 TCP/UDP 端口等信息并执行基本动作，例如放行／拒绝某些流，或者为 SNAT/DNAT 流量改写 IP 包头。SNAT（源地址转换）是网络网关让私有网络访问公网资源的关键功能。DNAT（目的地址转换）则是四层负载均衡所必需的基础包过滤能力。

[Netris SoftGate](https://www.netris.io/softgate/) 是一款软件，它会自动配置 FRR、nftables、Linux bridge 以及 Linux 系统的其他部分，从而为[你的私有云提供必需的网络服务](https://www.netris.io/kubernetes/)。可选地还有基于 DPDK 的网络加速，能利用 SmartNIC 硬件为单节点提供高达 100Gbps 流量的路由与四层负载均衡。你可以用两台节点做自动主备的高可用，甚至把它们横向扩展。

[Netris Operator](https://github.com/netrisai/netris-operator) 为这些关键网络服务提供 Kubernetes CRD（自定义资源定义）。下面是四层 K8s 负载均衡服务的 YAML 示例。

```
spec:
  backend:
  - 192.168.110.68:30590
  - 192.168.110.69:30590
  check:
    timeout: 2000
    type: tcp
  frontend:
    ip: 50.117.59.138
    port: 80
  ownerTenant: Admin
  protocol: tcp
  site: US/NYC
  state: active
...
```

Netris operator 会把这份 YAML 数据推给 Netris controller，随后 Netris SoftGate（你那台基于 Linux 的网络网关）会自动自我配置，把你请求的网络服务开通出来。

Netris Operator 持续监视 kube-api，如果你创建了一个 **LoadBalancer** 类型的 service，对应的 Netris CRD 会被自动创建。接着 Netris controller 会从标记为可供 K8s 负载均衡使用的 IP 池里分配一个公网 IP，然后通过 Netris SoftGate 把负载均衡器开出来。

```
kind: Service
metadata:
  name: podinfo
spec:
  type: LoadBalancer
  selector:
    app: podinfo
  ports:
    - name: http
      port: 80
      protocol: TCP
      targetPort: http
...
```

下图示意一条入向请求从公网 VIP 到 Pod 的完整路径：

{{< figure src="/images/posts/cncf/188-a-cloud-like-on-prem-load-balancer-for-kubernetes/02-request-path.svg"
    caption="公网 VIP 落在网络网关上，由 nftables 按端口 DNAT 到某个节点的 NodePort，再由节点本地的转发规则送到 Pod。" >}}

我自己做过网络运维，从中学到很多；也从我们的客户身上学到很多——他们用 Netris 运行着中到大型的私有云基础设施。

我在这里的目标是把这些经验分享给你，希望在你设计并搭建下一套基础设施、甚至只是一个小型家庭／办公室实验环境时能派上用场。

另外，如果有人对 Netris 感兴趣，可以用我们的沙箱环境玩一玩，或者安装免费版——从家庭／办公室小实验室一直用到一两个机柜的小型生产环境都够用。

非常欢迎你对 Netris 以及这篇文章提出反馈、评论和问题。

谢谢你读到这里！

---

## 总结

- **先定位置，再选产品。** L4 负载均衡不是孤立的设备选型问题，它取决于流量从公网进集群要经过哪几跳。位置选错，后续所有配置都会变成补丁。
- **交换机的边界在 L3。** 它的哈希不可编程、按端口选后端做不到，所以只适合做 ECMP 选路；指望它承担 `Service` 的 VIP 语义会立刻撞上公网 IP 数量问题。
- **节点侧方案（MetalLB／KubeVIP／Cilium）不是不能用，而是要把代价算清。** 静态路由带来单点，BGP anycast 带来次优路由和与 Calico 的配置争夺，公网 IP 落在节点上则是安全边界的外扩。
- **网关是唯一「顺手」的落点。** 它本来就要改写信头，加一层 DNAT 只多一次查表；这也是为什么作者说它不改变网络架构。
- **最容易踩的坑是把专用 LB 当万能药。** 专用设备的强项在 L7（WAF、TLS 卸载、DDoS 缓解），四层只是附带能力，而且它通常不带路由，你还得再买一台路由器。
- 一句话：**把 L4 负载均衡当成网关的一项功能，而不是一台独立设备的全部职责。**
