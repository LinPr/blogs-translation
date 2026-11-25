# kube-proxy 的微妙之处：排查一次间歇性连接重置

> 原文标题：kube-proxy Subtleties: Debugging an Intermittent Connection Reset
> 原文链接：https://kubernetes.io/blog/2019/03/29/kube-proxy-subtleties-debugging-an-intermittent-connection-reset/
> 发布日期：2019-03-29

---

## 核心要点

- 故障根因是 **conntrack 把返回包标记为 `INVALID` 之后没有 iptables 规则丢弃它**：包带着 Pod IP 源地址直达客户端，客户端不认这个连接便回 RST，服务端收到合法的 Pod-to-Pod RST 后关闭连接。
- 只有**并发多客户端拉大文件**时才能稳定复现；单客户端、以及不经 Kubernetes 的纯 VM 环境都复现不出来，因此最初排查时网络连通性看起来一切正常。
- 触发条件通常是 conntrack 表满、或包落在 TCP 窗口之外，属于**拥塞 + 大载荷**场景才会遇到的组合。
- 修复已在 **v1.15+** 落地（PR #74840）；受影响集群可先用 `echo 1 > /proc/sys/net/ipv4/netfilter/ip_conntrack_tcp_be_liberal` 缓解，或补一条丢弃 `INVALID` 包的规则。
- 三个关键 iptables 链：`KUBE-SERVICES` 按目的地址分发、`KUBE-SVC-*` 做负载均衡、`KUBE-SEP-*` 执行 DNAT；理解这条链路是读懂该 bug 的前提。
- 这个 bug 存在了很长时间却长期未被发现，原因是应用层重试掩盖了它，且大载荷高并发不是常见压测路径。

## 导读

这篇文章回答一个很具体的问题：为什么通过 ClusterIP Service 给同集群 Pod 传大文件时，会偶发连接被重置，而且单客户端压不出来、去掉 Kubernetes 就消失。作者从 Kubernetes 三种流量路径（Pod 到 Pod、Pod 到外部、Pod 到 Service）讲起，逐段解释 iptables 链与 conntrack 状态机，最后定位到「`INVALID` 状态的包没被丢弃，于是以未改写源地址的形式漏到客户端」这一环。读完你能拿到的不只是一个 patch，而是一条可以复用的排障思路：当现象只在特定负载形状下出现时，要去看数据面而不是应用层。

---

我最近遇到一个会导致间歇性连接重置的 bug。深挖之后发现，它是由几个不同网络子系统微妙地组合在一起造成的。这件事帮我更好地理解了 Kubernetes 网络，我觉得值得分享给对同一话题感兴趣的更广泛读者。

## 症状

我们收到一份用户报告，说他们在使用 ClusterIP 类型的 Kubernetes Service，向同集群内运行的 Pod 提供大文件时遇到了连接重置。对集群的初步排查没有发现什么有趣的东西：网络连通性正常，下载文件也没出问题。然而，当我们把负载在多个客户端上并行运行时，就能复现这个问题了。更让人困惑的是，如果把同样的负载跑在不带 Kubernetes 的虚拟机上，问题无法复现。这个问题可以用[一个简单的应用](https://github.com/tcarmet/k8s-connection-reset)轻松复现，显然和 Kubernetes 网络有关——但具体是什么？

## Kubernetes 网络基础

在深入这个问题之前，先聊聊 Kubernetes 网络的一些基础，因为 Kubernetes 处理来自 Pod 的网络流量时，会根据目的地的不同采用非常不同的方式。

### Pod 到 Pod

在 Kubernetes 中，每个 Pod 都有自己独立的 IP 地址。这样带来的好处是，Pod 内运行的应用可以使用自己的标准端口，而不必重映射到某个随机的不同端口。Pod 之间具备 L3 连通性：它们可以互相 ping，也可以互相发送 TCP 或 UDP 包。[CNI](https://github.com/containernetworking/cni) 是为跨主机运行的容器解决这一问题的标准，支持 CNI 的插件非常多。

### Pod 到外部

对于从 Pod 发往外部地址的流量，Kubernetes 直接使用 [SNAT](https://en.wikipedia.org/wiki/Network_address_translation)。它做的事情是把 Pod 内部的源 IP:port 替换成宿主机的 IP:port。当返回包到达宿主机时，它再把 Pod 的 IP:port 改写回目的地址并发回原 Pod。整个过程对原 Pod 是透明的，Pod 完全不知道发生过地址转换。

### Pod 到 Service

Pod 是有生命周期的、会消失的。绝大多数情况下，人们想要的是可靠的服务，否则基本没什么用。于是 Kubernetes 引入了「service」这个概念，它本质上就是 Pod 前面的一个 L4 负载均衡器。Service 有几种不同类型，最基础的一种叫 ClusterIP。对于这种类型的 Service，它拥有一个唯一的 VIP 地址，该地址只在集群内部可路由。

在 Kubernetes 中实现这一特性的组件叫 kube-proxy。它运行在每个节点上，编写复杂的 iptables 规则，在 Pod 与 Service 之间做各种过滤和 NAT。如果你登录到某个 Kubernetes 节点执行 `iptables-save`，就会看到由 Kubernetes 或其他程序插入的规则。其中最重要的链是 `KUBE-SERVICES`、`KUBE-SVC-*` 和 `KUBE-SEP-*`。

- `KUBE-SERVICES` 是 Service 报文的入口。它做的是匹配目的 IP:port，并把报文分派到对应的 `KUBE-SVC-*` 链。
- `KUBE-SVC-*` 链扮演负载均衡器的角色，把报文均匀地分发给各个 `KUBE-SEP-*` 链。每个 `KUBE-SVC-*` 拥有的 `KUBE-SEP-*` 链数量，等于它背后 endpoint 的数量。
- `KUBE-SEP-*` 链代表一个 Service EndPoint。它只做 DNAT，把 Service 的 IP:port 替换成 Pod 的 endpoint IP:port。

对于 DNAT，conntrack 会介入，并用一个状态机跟踪连接状态。之所以需要这个状态，是因为必须记住被改成的目的地址，并在返回包回来时再改回去。iptables 也可以依赖 conntrack 状态（ctstate）来决定报文的去向。其中下面这 4 个 conntrack 状态尤其重要：

- *NEW*：conntrack 对这个包一无所知，这种情况发生在收到 SYN 包时。
- *ESTABLISHED*：conntrack 知道该包属于一条已建立的连接，这种情况发生在握手完成之后。
- *RELATED*：该包不属于任何连接，但与另一条连接有关联，这对 FTP 之类的协议尤其有用。
- *INVALID*：包出了问题，conntrack 不知道该如何处理它。这个状态在本文讨论的 Kubernetes 问题中扮演核心角色。

下面的时序展示了 Pod 与 Service 之间一条 TCP 连接的工作方式。事件顺序是：

- 左侧的客户端 Pod 向 Service 192.168.0.2:80 发送一个包
- 该包经过客户端节点上的 iptables 规则，目的地址被改成 Pod IP，10.0.1.2:80
- 服务端 Pod 处理该包，并发回一个目的地址为 10.0.0.2 的包
- 该包回到客户端节点，conntrack 识别出它，并把源地址改回 192.169.0.2:80
- 客户端 Pod 收到响应包

*正常的包流*

> 💡 **译注**：为什么必须是 conntrack 而不是无状态 NAT？因为一个 Service 的 DNAT 只发生在去程，回程的包已经带着 Pod IP，宿主机必须能把它「认」回原来的连接，才能反向改写。conntrack 表就是这份映射的唯一记录——这也解释了后文为什么表一满，整条链路就开始出错。

## 是什么导致了连接重置？

背景讲够了，那么真正出问题、导致意外连接重置的到底是什么？

如下图所示，问题出在包 3。当 conntrack 无法识别某个返回包时，会把它标记为 *INVALID*。最常见的原因包括：conntrack 因容量耗尽而无法继续跟踪某条连接、包本身落在 TCP 窗口之外，等等。对于那些被 conntrack 标记为 *INVALID* 状态的包，我们没有对应的 iptables 规则去丢弃它们，因此它会被转发给客户端 Pod，而源 IP 地址没有被改写（如图中包 4 所示）！客户端 Pod 不认识这个包，因为它的源 IP 不同——是 Pod IP 而不是 Service IP。于是客户端 Pod 会说：「等一下，我不记得跟这个 IP 有过这条连接，这家伙为什么一直给我发这个包？」基本上，客户端做的事情就是向服务端 Pod 的 IP 发一个 RST 包，也就是包 5。不幸的是，这是一个完全合法的 Pod-to-Pod 包，能够被送达服务端 Pod。服务端 Pod 并不知道客户端侧发生的所有地址转换。在它看来，包 5 和包 2、包 3 一样是完全合法的。服务端 Pod 只知道：「好吧，客户端 Pod 不想跟我说话了，那就关闭连接吧！」砰！当然，要让这一切发生，RST 包本身也必须是合法的，得带有正确的 TCP 序列号等。但一旦它成立，双方就都同意关闭这条连接。

*连接重置的包流*

{{< figure src="/images/posts/kubernetes/273-kube-proxy-subtleties-debugging-an-intermittent-connection-reset/01-conntrack-invalid.svg"
    caption="两条返回路径的分叉点：conntrack 认得包时源地址被改回 Service VIP；标记为 INVALID 时原始 Pod IP 直接漏给客户端，引发 RST。" >}}

## 如何解决？

理解了根因之后，修复并不困难。至少有 2 种方式可以解决。

- 让 conntrack 对包更宽松，不要把这些包标记为 *INVALID*。在 Linux 上，可以通过 `echo 1 > /proc/sys/net/ipv4/netfilter/ip_conntrack_tcp_be_liberal` 做到这一点。
- 专门加一条 iptables 规则，丢弃被标记为 *INVALID* 的包，这样它就不会到达客户端 Pod 造成伤害。

[修复](https://github.com/kubernetes/kubernetes/pull/74840)已在 v1.15+ 中可用。不过，对于受该 bug 影响的用户，可以在集群中应用下面的规则来缓解问题。

```
apiVersion: extensions/v1beta1
kind: DaemonSet
metadata:
  name: startup-script
  labels:
    app: startup-script
spec:
  template:
    metadata:
      labels:
        app: startup-script
    spec:
      hostPID: true
      containers:
      - name: startup-script
        image: gcr.io/google-containers/startup-script:v1
        imagePullPolicy: IfNotPresent
        securityContext:
          privileged: true
        env:
        - name: STARTUP_SCRIPT
          value: |
            #! /bin/bash
            echo 1 > /proc/sys/net/ipv4/netfilter/ip_conntrack_tcp_be_liberal
            echo done
```

> 💡 **译注**：这里用 DaemonSet 而不是逐台 SSH，关键在于该 sysctl 是**节点级**的，必须在每个节点上都设置；而且这个 DaemonSet 需要 `privileged` 才能写 `/proc/sys` 下的内核参数。选择「放宽 conntrack」而非「丢弃 INVALID」是有取舍的——放宽只是不再误杀，表满时仍会丢掉本应被跟踪的映射；丢弃则更彻底，但也可能连带丢掉真正异常的包。

## 小结

显然，这个 bug 几乎一直存在。让我意外的是它直到最近才被注意到。我认为原因可能是：（1）它更多发生在为大载荷提供服务的拥塞服务器上，而这未必是常见的使用场景；（2）应用层做了重试，能容忍这类重置。不管怎样，无论 Kubernetes 增长得多快，它仍然是一个年轻的项目。除了密切倾听客户反馈、不把任何事当作理所当然并深入挖掘之外，并没有什么别的秘诀——正是这些让我们能把它打造成运行应用的最佳平台。

特别感谢 [bowei](https://github.com/bowei) 在排查过程和本文写作中提供的咨询，感谢 [tcarmet](https://github.com/tcarmet) 报告问题并提供复现环境。

---

## 总结

- **问题的本质是「漏包」而不是「错包」**：conntrack 判定 `INVALID` 是正确的，错在数据面没有对应规则把这类包丢掉，于是未改写源地址的包流到了客户端。
- **排障启示**：单客户端正常、并发才复现、脱离 Kubernetes 就消失——这三个特征组合起来，几乎可以断定问题在数据面（NAT/conntrack）而非应用或 CNI 连通性。
- **两类缓解手段的边界**：`ip_conntrack_tcp_be_liberal=1` 是收敛症状，不解决表满；补丢弃 `INVALID` 的规则更治本，但要确认没有依赖 `INVALID` 语义的既有策略。
- **容易踩的坑**：手工加 iptables 规则会被 kube-proxy 的周期性同步覆盖或打乱顺序；要长期生效应依赖 kube-proxy 自身在新版本中的行为，或用本文这种节点级 sysctl 方式。
- 一句话概括：看似随机的连接重置，追到底是一条 `INVALID` 包没被丢弃的规则缺口。
