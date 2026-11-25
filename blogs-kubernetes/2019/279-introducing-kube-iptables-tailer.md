# 推出 kube-iptables-tailer：让 Kubernetes 集群的网络更可见

> 原文标题：Introducing kube-iptables-tailer: Better Networking Visibility in Kubernetes Clusters
> 原文链接：https://kubernetes.io/blog/2019/04/19/introducing-kube-iptables-tailer/
> 发布日期：2019-04-19

---

## 核心要点

- Box 开源的 **kube-iptables-tailer** 把 iptables 丢包日志转换成 Kubernetes Event，应用负责人用一条 `kubectl describe pods` 就能在 Events 段看到丢包。
- 它以 **DaemonSet** 形式跑在集群的每个节点上，用 Go 编写，多个 goroutine 分工、用 channel 传递数据，周期性地 tail 宿主机上的 iptables 日志文件。
- 解析靠**日志前缀**：Calico 策略产生的丢包在日志里带 `calico-drop:` 前缀；前缀作为环境变量可配置，因此不绑定 Calico。
- 事件内容包含流量方向、对端 IP 与对端 Pod 所在 namespace，并额外做了 **DNS 反查**（覆盖裸机与 VM 上的服务）。
- 对 API server 的调用实现了**指数退避**，避免大量丢包同时上报时压垮 API server；解析器还会过滤重复日志。
- 相比人工翻原始 iptables 日志，省掉了「把不断变化的 Pod IP 映射回 Pod」这件最痛苦的事。

## 导读

这篇文章讲的是一个具体而常见的运维痛点：网络策略声明错了，包被 iptables 丢掉，日志却只有应用负责人看不到的宿主机文件。Box 的解法是把「节点上的内核日志」翻译成「Pod 上的 Kubernetes 事件」，让最该知道问题的人在自己的 namespace 里直接看到。全文分两步展开：先给读者看应用负责人视角的最终体验（`kubectl describe pods` 里的 Events），再拆开服务内部的三段处理流程——tail 日志、按前缀解析、定位 Pod 并发事件。读完你能理解这个工具的适用边界（任何会在 iptables 日志里留前缀的策略工具都能接），也能照着它的设计思路，把宿主机层面的信息通过 Kubernetes API 投递给 Pod。

---

在 Box，我们用 Kubernetes 让工程师能够完整拥有其微服务的整个生命周期。在网络方面，我们的工程师使用 Tigera 的 [Project Calico](https://www.tigera.io/tigera-calico/) 以声明式方式管理运行在集群里的应用网络策略。应用负责人通过定义 Calico 策略，让自己的 Pod 能够收发网络流量，而该策略会被实例化为 iptables 规则。

然而，有时这样的网络策略会缺失，或者被应用负责人声明错了。这种情况下，iptables 规则会导致受影响的 Pod 之间发生网络丢包，而这些丢包被记录在一个应用负责人访问不到的文件里。我们需要一种机制，基于网络策略把这些 iptables 丢包的通知无缝投递出去，帮助应用负责人快速诊断出对应的问题。为此，我们开发了一个名为 [kube-iptables-tailer](https://github.com/box/kube-iptables-tailer) 的服务，从 iptables 日志中检测丢包，并把它们作为 Kubernetes 事件上报。我们很高兴将 kube-iptables-tailer 开源，供你在自己的集群里使用——无论你用的是 Calico 还是别的网络策略工具。

## 为应用负责人改善体验

应用负责人不需要对自己的应用做任何额外改动。他们只要运行 `kubectl describe pods`，就能检查自己的 Pod 流量是否被 iptables 规则丢弃过。kube-iptables-tailer 发出的所有结果都会显示在 *Events* 段里；对开发者而言，这与翻读原始 iptables 日志相比是完全不同的体验。

```
$ kubectl describe pods --namespace=YOUR_NAMESPACE

...
Events:
 Type     Reason      Age    From                    Message
 ----     ------      ----   ----                    -------    
 Warning  PacketDrop  5s     kube-iptables-tailer    Packet dropped when receiving traffic from example-service-2 (IP: 22.222.22.222).

 Warning  PacketDrop  10m    kube-iptables-tailer    Packet dropped when sending traffic to example-service-1 (IP: 11.111.11.111).
```

*\* kube-iptables-tailer 发往存在网络问题的 Kubernetes Pod 的事件输出*

> 💡 **译注**：这里选择 Kubernetes Event 而非邮件、Slack 或单独日志，关键在于**权限边界恰好对齐**。Event 是 namespace 级对象，读权限本来就随 Pod 一起派给应用负责人；而 iptables 日志在宿主机上，属于集群管理员的地盘。用 Event 相当于把「节点级事实」投递到「租户级可见面」，既不用放开宿主机访问权，也不要求应用负责人学习新工具——`kubectl describe` 是他每天都在用的命令。

## kube-iptables-tailer 背后的处理流程

在有 kube-iptables-tailer 之前，Box 的工程师要获取与自身网络策略相关的丢包信息，唯一办法是翻原始 iptables 日志、再去匹配自己的服务 IP。这样做体验很差，因为 iptables 日志里只有最基础的 IP 地址信息。把这些 IP 映射到具体 Pod 是件痛苦的事，尤其是在 Kubernetes 世界里——Pod 和容器都是临时的，IP 频繁变化。这个过程中我们的工程师要敲一堆手工命令。此外，iptables 日志会因为大量丢包而变得很噪，若 IP 地址被复用，应用负责人甚至可能拿到过期数据。借助 kube-iptables-tailer，开发者们的日子轻松多了。如下图所示，这个服务的原理可以分为三步：

{{< figure src="/images/posts/kubernetes/279-introducing-kube-iptables-tailer/01-flow.svg" caption="三步链路：DaemonSet 每个节点 tail iptables 日志，parser 按前缀识别丢包并去重，再由 Kubernetes API 把 IP 映射成 Pod 并写入 Event。" >}}

### 1. 监听 iptables 日志文件的变化

我们不再要求工程师人工解读原始 iptables 日志，而是用 kube-iptables-tailer 来发现该文件里的变化。我们把服务以 **DaemonSet** 形式跑在集群的每个宿主机节点上，由它周期性地 tail iptables 日志文件。服务本身用 Go 编写，其中多个 goroutine 负责不同的组件并发运行，组件之间用 channel 共享信息。以这一步为例，服务会把它在 iptables 日志文件中检测到的任何变化发到一个 Go channel 上，供后续解析。

### 2. 根据日志前缀解析 iptables 日志

解析器通过某个特定的 Go channel 收到新的日志消息后，会先解析日志前缀，判断这条消息是否包含与网络策略相关的丢包信息。基于我们 Calico 策略的丢包，在 iptables 日志中会带上 `calico-drop:` 作为日志前缀。这种情况下，解析器会用日志消息中的数据创建一个对象，并把数据存为该对象的字段。这些顺手造出来的对象，随后会被用来定位 Kubernetes 中运行着的相关 Pod，并把通知直接投递给它们。解析器还能识别重复日志并把它们过滤掉，以避免造成混淆、消耗额外资源。解析过程结束后，就进入 kube-iptables-tailer 发送结果的最后一步。

### 3. 定位 Pod 并发出事件

借助 Kubernetes API，kube-iptables-tailer 会用上一步解析出的对象里保存的 IP 去匹配集群中的发送方和接收方。如果成功定位，就会向这些受影响的 Pod 发布一个事件。Kubernetes 事件是专门用来提供「Kubernetes 组件内部正在发生什么」这类信息的对象。在 Box，事件的一个典型用途就是把错误直接上报给相应的应用（更多细节见这篇[博客文章](https://kubernetes.io/blog/2018/01/reporting-errors-using-kubernetes-events/)）。kube-iptables-tailer 生成的事件包含有用的信息，例如流量方向、IP 地址，以及对端 Pod 所在的 namespace。我们还加上了 DNS 查询，因为我们的 Pod 也会与运行在裸机主机和 VM 上的服务收发流量。此外还实现了指数退避，以避免把 Kubernetes API server 压垮。

## 结语

在 Box，kube-iptables-tailer 为多个团队的许多开发者节省了时间，也让他们心情更好。过去面对基于网络策略的丢包只能盲飞，现在这个服务能帮助发现 iptables 日志文件中的变化，并把对应信息直接投递到 Kubernetes 集群里的 Pod 上。如果你没有使用 Calico，同样可以配置任意其他日志前缀（在服务里通过环境变量设置）来匹配你自己 iptables 规则里定义的内容，从而获得与网络策略相关丢包的通知。你可能还会发现其他场景，适合通过 Kubernetes API 把宿主机系统的信息开放给 Pod。作为一个开源项目，我们非常欢迎任何贡献，一起来改进这个项目。项目托管在 GitHub 上：<https://github.com/box/kube-iptables-tailer>

*特别感谢 [Kunal Parmar](https://www.linkedin.com/in/kunalparmar/)、[Greg Lyons](https://www.linkedin.com/in/greg-lyons-8277a188/) 和 [Shrenik Dedhia](https://www.linkedin.com/in/shrenikd/) 对本项目的贡献。*

---

## 总结

- **核心思路是「翻译」而不是「告警」**：内核只负责把丢包写进日志，工具负责把它翻译成租户能看懂、能检索、能定位到对象的事件。链条上每一段都只做一件事。
- **前缀是唯一的耦合点**：kube-iptables-tailer 不理解 Calico 策略模型，只认日志前缀。这既是它能跨工具复用的原因，也是它的边界——日志里没有前缀的丢包（例如不属于任何策略的规则）它看不见。
- **`DaemonSet` + tail 是必要的，不是可选优化**：iptables 日志写在每个节点本地，没有中心化来源；daemon 形态天然保证「节点上有多少个日志文件，就有多少个采集者」。
- 容易踩的坑：一是**日志量**，丢包风暴时会同时产生大量日志和大量事件，去重与指数退避不是锦上添花而是必需品；二是 **IP 复用**，短时间内 IP 换主会让映射结果失真，事件的时间戳与 namespace 信息要一起看。
- 适用边界：适用于「策略导致的丢包」这类可解释问题；对连接超时、DNS 失败等非 iptables 层面的网络问题无能为力。
- 一句话：把宿主机上只读、噪杂、无权限边界的日志，转成 Kubernetes 里带权限、带对象归属的结构化事件，是这个工具真正的价值。
