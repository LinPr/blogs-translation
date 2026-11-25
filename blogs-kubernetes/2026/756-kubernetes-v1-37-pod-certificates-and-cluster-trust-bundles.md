# Kubernetes v1.37：Pod Certificates 与 Cluster Trust Bundles

> 原文标题：Kubernetes v1.37: Pod Certificates and Cluster Trust Bundles
> 原文链接：https://kubernetes.io/blog/2026/08/28/kubernetes-v1-37-pod-certificates-and-cluster-trust-bundles/
> 发布日期：2026-08-28
> 原文作者：Taahir Ahmed

---

## 核心要点

- Pod Certificates 与配套的 Cluster Trust Bundles 在 v1.37 **GA**，把面向 TLS/mTLS 的 X.509 证书签发直接做进了 Kubernetes 核心。
- 动机是 service account JWT 属于 **bearer token**：谁拿到令牌谁就是这个身份，而令牌又必须分发给所有对端，对端一旦被攻陷即可冒充你；X.509 走的是**持有证明**，只出示签名证明、私钥不出工作负载。
- 私钥由 **kubelet 生成**，签发流程是 kubelet 创建 `PodCertificateRequest`、signer 控制器填 `status.certificateChain` 与 `status.beginRefreshAt`，kubelet 再把私钥与证书写进容器文件系统。
- 自动轮换内置：核心将自带的 signer 签发的证书**最长 24 小时**，其他 signer 最长 **91 天**；应用必须用 inotify 或轮询拾取更新，推荐用单文件的 *credential bundle* 规避读写竞态。
- 与 JWT 不同，Pod Certificates 是**可插拔**的：kubelet 提供通用机制，同一集群内可同时存在多种证书类型的 signer；安全校验（如节点隔离）放在 kube-apiserver 而非 signer 里。
- 核心尚未自带任何 signer，试用需装第三方实现，例如作者写的 toy 实现 [Tinycert](https://github.com/ahmedtd/tinycert)。

## 导读

Kubernetes 里的工作负载要访问别的系统，凭据一直是 service account JWT——方便、能联邦、几乎被所有云厂商支持，但它有个结构性缺陷：bearer token 意味着「令牌即身份」，你得把令牌副本交给每一个对端。Pod Certificates 换了一条路：用 X.509 做持有证明，私钥由 kubelet 在节点上生成、从不离开，应用只出示证书链。v1.37 这套机制连同 Cluster Trust Bundles 一起 GA。这篇文章讲清为什么需要它、组件如何协作、签发与轮换的完整时序，以及如何用 Tinycert 在自己的集群里跑通。

---

Kubernetes 提供了大量特性，让你能安全、可靠地运行生产工作负载。调度、健康检查、资源上限这些方面大概是你最先想到的，但 Kubernetes 还有另一个重要特性：**生产身份**（production identity）——你的工作负载如何向其他系统证明自己，从而完成它该做的事。

到目前为止，Kubernetes 内置的主要生产身份机制是 service account JWT（JSON Web Token）。这是由集群控制面签发的、带加密签名的令牌，当你的工作负载使用它时，世界上任何人都能据此判断调用者是谁。

在 Kubernetes 1.37 中，一项新的内置生产身份技术的地基已经 GA。Pod Certificates（以及与之紧密关联的 Cluster Trust Bundles）把面向 TLS 与 mTLS 的 X.509 证书签发，直接构建进了 Kubernetes 核心。

为什么要这样做？

service account JWT 有很多优点：

- 它直接内建于 kubelet，用起来相当「魔法」。它会在你的工作负载启动之前就被写入容器的文件系统，并自动保持更新。
- 签发系统遵循最小权限原则；`NodeRestriction` 准入插件确保令牌只能由**当前真正在运行你 Pod 的那个 kubelet** 请求。
- 它可以被联邦，因此你可以用它去认证 Kubernetes 之外的其他系统。所有大型云厂商的 Pod 到云认证都建立在 service account JWT 之上，它也被大量其他服务与软件包广泛支持。只要对方能理解 JWT，你就能用 service account token 认证到它那里。

然而 service account JWT 有一个很大的缺点——它是 **bearer token**。对 bearer token 来说，只要你*持有*这个令牌，你*就是*令牌所声明的那个身份。而由于你必须把 JWT 的副本交给所有对端才能完成认证，*它们*也就可以变成你。

对此存在一些部分缓解手段，service account token 也确实用上了（时间绑定、对象绑定、受众绑定），但没有一个是完备的防御。

下图是两种凭据模型的对照：

{{< figure src="/images/posts/kubernetes/756-kubernetes-v1-37-pod-certificates-and-cluster-trust-bundles/01-bearer-vs-pop.svg" caption="bearer token 与持有证明的对比：JWT 必须把令牌副本交给每个对端，拿到副本的人即成为该身份；X.509 只发送签名证明，私钥由 kubelet 在节点上生成且不离开，节点隔离校验由 kube-apiserver 承担。" >}}

解决这个问题的方向是**持有证明**（proof-of-possession）凭据：你不把*整个*凭据发给对端，而只发一份证明你持有该凭据的证据。实践中，这类方案总是建立非对称加密签名之上（RSA、ECDSA 等等）。

这里有好几种标准的做法，例如请求签名（AWS SigV4、JWT DPoP、RFC 9421）；但部署最广、理解成本最低的方案是 X.509 证书，也就是 TLS 用的那一套。在 TLS 中，你的凭据被拆成两部分：

- 一份**私钥**。为了最高安全性，它应该在工作负载内部（或硬件安全模块中）生成，并且永不离开。
- 一份**证书**。它描述了你的身份与公钥，并由某个 Certificate Authority 签名。

Pod Certificates 的目标是：让在 Kubernetes 工作负载里使用 X.509 证书，变得和用 service account JWT 一样简单，同时维持 Kubernetes 的高安全标准。我认为我们达到了这个目标。

正如下文架构与示例两节将要说明的，service account JWT 的签发设计与 Pod Certificates 之间有很多相似之处。但两者在一处有显著分歧：Pod Certificates 是一套**灵活得多**的机制。Kubernetes 只提供一种口味的 service account JWT，声明（claims）是标准化的。

X.509 生态比 JWT 生态丰富得多，用于不同目的的 X.509 证书会包含不同的扩展与信息。正因如此，Pod Certificates 把通用机制构建进 kubelet，同时提供一个可插拔接口，使得**同一个集群内可以同时签发多种不同类型的证书**。

长远来看，我预计 Kubernetes 至少会自带两种证书 provider：

- 一种为 Kubernetes service 所使用的 DNS 名称签发服务端 TLS 证书。
- 一种提供 SPIFFE 客户端证书，填补今天 service account JWT 所扮演的角色。

在本文余下部分，我会带你走一遍使用 Pod Certificates 的 Kubernetes 工作负载的整体架构，并给出一个安装和使用真实（但只是玩具级的）Pod Certificates signer 控制器的示例。

> 💡 **译注**：bearer token 的根本问题不在「怎么保管」，而在「必须复制」。你可以用短 TTL、受众绑定、对象绑定把风险压小，但只要对端拿到过一份副本，那段有效期内它就能冒充你——这是协议层的事实，不是实现缺陷。X.509 的持有证明改变的是这一点：对端只看到证书和签名，私钥始终留在你的进程里，即使对端被完全攻陷，它也拿不到可复用的凭据。这也是为什么基础设施领域的 mTLS 与 SPIFFE 会被反复重提。

## 架构

使用 Pod Certificates 与 Cluster Trust Bundles 时，涉及以下主要组件：

- **你的应用**：在 pod spec 中请求证书，并从容器文件系统读取密钥、证书与信任包，用于 (m)TLS。
- **kubelet**：代表你的工作负载创建 `PodCertificateRequest` 对象，并读取 `ClusterTrustBundle` 对象。
- **signer 控制器**：响应 `PodCertificateRequest`，并发布 `ClusterTrustBundle`。

下图是这三个组件的连接关系：

{{< figure src="/images/posts/kubernetes/756-kubernetes-v1-37-pod-certificates-and-cluster-trust-bundles/02-components.svg" caption="Pod Certificates 的组件与数据流：pod spec 声明 projected 卷源，kubelet 生成私钥并创建 PodCertificateRequest，signer 控制器签发证书并发布信任包，最终由 kubelet 落盘到容器文件系统。" >}}

要理解这些组件各自做什么，最好的方式是按时间顺序走一遍签发流程：

1. 你的应用 Pod 被调度到某个节点后，kubelet 会在其 spec 中识别出所有 `podCertificate` 与 `clusterTrustBundle` 类型的 projected 卷源。
2. 对每个 `podCertificate` 源：
   1. kubelet 根据 `keyType` 字段生成一个新的私钥。
   2. kubelet 创建一个 `PodCertificateRequest`，发给该源中指定的 signer。
   3. signer 控制器看到这个 `PodCertificateRequest`，决定是否签发证书。
   4. signer 控制器通过填写 `status.certificateChain` 字段来签发证书。
   5. signer 控制器还会填写 `status.beginRefreshAt` 字段，告知 kubelet 应该从何时开始尝试刷新证书。
   6. kubelet 取回已签发的证书，把私钥和证书写入容器文件系统。
3. 对每个 `clusterTrustBundle` 源：
   1. kubelet 收集所有匹配该源中 signer 名称与标签选择器的 `ClusterTrustBundle`。
   2. kubelet 把所有匹配到的 `ClusterTrustBundle` 中的证书合并，并（以稳定方式）重新排序（避免应用意外依赖某种特定顺序）。
   3. kubelet 把证书写入该源指定的文件路径。
4. 你的应用 Pod 启动，应用从文件系统读取密钥、证书与信任锚。
5. 当被选中的 `ClusterTrustBundle` 内容发生变化时，kubelet 会定期更新来自 `clusterTrustBundle` 源的文件。应用必须通过 inotify 或轮询来拾取这些变化。
6. 当每份证书的 `beginRefreshAt` 时间到达后，kubelet 会重复第 2 步的流程来刷新证书，并把更新后的私钥与证书链写入文件系统。与第 5 步一样，应用必须通过 inotify 或轮询来拾取变化。

几个关键要点：

- **自动轮换是内置的**。应用*必须*正确处理轮换。核心 Kubernetes 最终自带的任何 signer 签发的证书，最长生命周期都是 **24 小时**；其他 signer 允许的最长生命周期是 **91 天**。
- 为了让自动轮换的支持尽可能简单，kubelet 支持把私钥与证书链写入**同一个文件**（即 *credential bundle*）。这样应用只需订阅这一个文件的 inotify 事件（或轮询它），读取内容并使用即可。kubelet 也支持把私钥与证书链写入**分开的文件**，但那样应用需要小心处理轮换过程中读到一半的竞态条件。
- 在一切可能的地方，安全校验都被构建进 kube-apiserver，而不是把负担压在 signer 或应用开发者身上。举个例子：内置的 `NodeRestriction` 准入插件强制节点隔离，确保一个被攻陷的节点无法通过为「未调度到自己这儿的 Pod」请求证书来扩散访问权限。

## 动手试试

因为 Kubernetes 项目目前尚未在核心中自带任何 Pod Certificate signer，所以想试这些特性，你需要在集群里安装第三方 signer。为了降低门槛，我写了 [Tinycert](https://github.com/ahmedtd/tinycert)，你可以把它装进自己的集群（或一个 Kind 集群）。

Tinycert 不是完整的生产级方案，但它是试验 Pod Certificates 的好起点，也可以作为你自己 signer 的基础。

Tinycert 提供：

- [ahmedtd.github.io/tinycert-service](https://ahmedtd.github.io/tinycert-service) signer：为你的 Pod 所属的所有 Kubernetes Service 的 DNS 名称签发带 SAN 的证书。
- [ahmedtd.github.io/tinycert-spiffe](https://ahmedtd.github.io/tinycert-spiffe) signer：签发 SPIFFE 兼容证书，标识你的 Pod 的 namespace 与 service account。这些证书既能用作客户端证书，也能（稍费些功夫）用作服务端证书。
- 一个 Go 库 [github.com/ahmedtd/tinycert/lib/spiffefsd](https://github.com/ahmedtd/tinycert/lib/spiffefsd)：帮助你的应用从遵循 [SPIFFE Filesystem Delivery（草案标准）](https://github.com/spiffe/spiffe/pull/376)的目录中加载 SPIFFE 证书与信任包，并为 Go TLS 库配置正确的客户端与服务端认证。
- 一个使用 mutual TLS 与 SPIFFE 证书通信的 SPIFFE 客户端与服务端示例。

## 下一步

- 阅读 [Pod Certificates](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/#pod-certificate-requests) 与 [Cluster Trust Bundles](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/#cluster-trust-bundles) 的文档。
- 审阅并对 [SPIFFE Filesystem Delivery 草案标准](https://github.com/spiffe/spiffe/pull/376)提出反馈，它的目标是让在原生 Kubernetes 上直接使用 SPIFFE 证书尽可能简单。
- 参与 Kubernetes SIG Auth，一起塑造直接构建进 Kubernetes 核心的 signer 的未来。
- 尝试基于 Tinycert 构建你自己的 signer。

编码愉快！

---

## 总结

- **换的是凭据模型，不是便利性**：Pod Certificates 的使用体验对齐 service account JWT（kubelet 自动写入、自动轮换），但底层的安全属性从「持有令牌」换成了「持有私钥」，对端被攻陷不再是身份失守。
- **最大的行为变化是应用必须处理轮换**：证书 24 小时（核心 signer）或最长 91 天（第三方 signer）就会更新，文件会被原地改写。应用如果只在启动时读一次证书，会在一天后突然握手失败——这是上线前最该检查的地方。
- **优先用单文件 credential bundle**：私钥与证书链写进同一个文件，应用只需盯一个 inotify 事件；用分开的文件时，必须自己处理私钥与证书来自不同轮换代的竞态。
- **安全边界在 apiserver，不在 signer**：`NodeRestriction` 准入插件保证一个被攻陷的节点无法为别的节点上的 Pod 申请证书。写自己的 signer 时不要重复实现这类校验，也不该指望 signer 兜底。
- **现在还是「自带 signer」的阶段**：核心没有内置 signer，生产落地要先选或写一个 signer 控制器，并想清楚信任包的发布方式——`ClusterTrustBundle` 的顺序会被 kubelet 稳定重排，应用不能依赖某个特定顺序。
- **一句话**：v1.37 之后，Kubernetes 原生就能给你发短命的 mTLS 证书，前提是你的应用学会在证书被换掉时重新加载。
