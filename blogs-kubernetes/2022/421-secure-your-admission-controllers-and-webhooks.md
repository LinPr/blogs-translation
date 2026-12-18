# 加固准入控制器

> 原文标题：Securing Admission Controllers
> 原文链接：https://kubernetes.io/blog/2022/01/19/secure-your-admission-controllers-and-webhooks/
> 发布日期：2022-01-19
> 原文作者：Rory McCune（Aqua Security）

---

## 核心要点

- 准入控制与认证、鉴权并列，是 Kubernetes 安全的**三大支柱**之一；webhook 用得好能限制工作负载权限、卡住不合规镜像，用不好会变成绕过策略或拿到集群权限的入口。
- SIG Security 的安全文档小组产出了一份**准入控制器威胁模型**，并据此提炼出一套最佳实践。
- 所有 webhook 流量必须**双向 TLS**：API server 与 webhook 都要使用可信 CA 签发的证书，互相验证身份。
- `failurePolicy` 是**有权衡的安全决策**：关键控制建议 fail closed（拿不到响应就拒绝），次要控制可以 fail open，两类可以混用。
- webhook 通常以工作负载形式跑在被它保护的集群里，因此必须收紧 **RBAC 权限、禁止特权容器、用 NetworkPolicy 限制外联**，并尽量做到**每个集群一个专属 webhook**。
- 规则库要**随每个 Kubernetes 版本重新评估**：API 在变，不测不审的规则会同时产生误报与漏报。

## 导读

准入控制器是集群里最像「保安」的组件：它在对象写入 etcd 之前做最后一道判断，因此几乎所有集群安全方案都会把策略塞进 webhook。但它同时是一个特权组件——它能读到写进集群的一切对象，也能决定一切对象能不能写进去。这篇文章来自 SIG Security 的威胁模型工作，把「用准入控制器反而引入风险」这件事拆成三块：webhook 自身怎么配、承载它的集群怎么配、它判断所依据的规则怎么维护。读完之后，你应该能回答一个具体问题：我这套准入控制，在哪些环节上是可以被绕过的。

---

[准入控制](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/)是 Kubernetes 安全的关键一环，与认证、鉴权并列。Webhook 准入控制器被广泛用于提升 Kubernetes 集群的安全性，方式多种多样，包括限制工作负载的权限、确保部署到集群的镜像满足组织的安全要求。

不过，和任何额外加入集群的组件一样，安全风险也会随之出现。一个典型的安全风险是：准入控制器的部署与管理没有被正确处理。为了帮助准入控制器的使用者与设计者恰当地管理这些风险，SIG Security 的[安全文档](https://github.com/kubernetes/community/tree/master/sig-security#security-docs)小组花了一些时间制定了一份[准入控制器威胁模型](https://github.com/kubernetes/sig-security/tree/main/sig-security-docs/papers/admission-control)。这份威胁模型考察了准入控制器被错误使用可能引发的风险——这些风险可能让安全策略被绕过，甚至让攻击者未授权地访问集群。

基于这份威胁模型，我们整理出一套应当采用的安全最佳实践，让集群运维者既能拿到准入控制器带来的安全收益，又能避开使用它带来的风险。

## 准入控制器与安全实践

从威胁模型中浮现出几条主线，都是关于如何确保准入控制器的安全。

下图示意准入控制在一份 API 请求中的位置：

![请求通过认证与鉴权之后才进入 mutating / validating webhook，两类 webhook 都通过 HTTPS 调用、只能拿到对象内容，最终决定这次写入是否落到 etcd。](/images/posts/kubernetes/421-secure-your-admission-controllers-and-webhooks/01-admission-chain.svg)

### 安全的 webhook 配置

确保集群里的任何安全组件都被正确配置很重要，准入控制器也不例外。使用准入控制器时，有几条安全最佳实践值得考虑：

- **为所有 webhook 流量正确配置 TLS**。API server 与准入控制器 webhook 之间的通信应当经过认证与加密，这样处于网络中间位置、能够查看或修改这些流量的攻击者就无从下手。要做到这一点，API server 与 webhook 必须使用由可信证书颁发机构签发的证书，以便双方验证彼此的身份。
- **只允许经过认证的访问**。如果攻击者能向准入控制器发送大量请求，就可能压垮该服务、使其失效。确保所有访问都要求强认证，可以缓解这一风险。
- **准入控制器 fail closed**。这是一项有权衡的安全实践，集群运维者是否配置它，取决于集群的威胁模型。如果准入控制器是 fail closed 的，那么当 API server 拿不到它的响应时，所有部署都会失败。这阻止了攻击者通过「搞掉准入控制器」来绕过它，但可能干扰集群运行。由于一个集群可以有多个 webhook，一个折中做法是：把关键控制放在 fail closed 的配置上，把不那么关键的控制设为 fail open。
- **定期审查 webhook 配置**。配置失误会导致安全问题，所以检查准入控制器 webhook 配置、确认设置正确很重要。这类审查可以由基础设施即代码（Infrastructure As Code）扫描器自动完成，也可以由管理员手动完成。

下图对比两种 `failurePolicy` 的取舍：

![fail closed 把可用性换成策略确定性，fail open 反过来；现实中通常是关键控制 fail closed、次要控制 fail open 的混用。](/images/posts/kubernetes/421-secure-your-admission-controllers-and-webhooks/02-fail-closed-vs-open.svg)

### 为准入控制准备安全的集群配置

大多数情况下，集群使用的准入控制器 webhook 会以工作负载的形式安装在集群内。因此，确保可能影响其运行的 Kubernetes 安全特性配置得当就很重要。

- **限制 [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 权限**。任何拥有权限、能够修改 webhook 对象配置或修改准入控制器所用工作负载的用户，都可能破坏其运行。所以要确保只有集群管理员拥有这些权限。
- **禁止特权工作负载**。容器系统的一个现实是：一旦给工作负载某些特权，就有可能突破到下层集群节点，并影响该节点上的其他容器。当准入控制器服务运行在它所保护的集群里时，务必仔细审查任何对特权工作负载的需求，并尽可能加以限制。
- **严格控制外部系统访问**。作为集群中的安全服务，准入控制器系统会接触到凭据之类的敏感信息。为降低这些信息被传出集群的风险，应当使用[网络策略](https://kubernetes.io/docs/concepts/services-networking/network-policies/)限制准入控制器服务对外部网络的访问。
- **每个集群使用专属 webhook**。虽然让一个准入控制器 webhook 服务多个集群是可行的，但这种模式存在风险：一旦 webhook 服务被攻击，共享它的场景影响面更大。另外，多个集群共用一个准入控制器也会增加复杂度和访问需求，使其更难被保护。

### 准入控制器的规则

任何用于 Kubernetes 安全的准入控制器，其核心要素之一就是它使用的规则库。规则需要能够准确达成目标，同时避免误报与漏报。

- **定期测试与审查规则**。准入控制器的规则需要被测试，以确保其准确性。它们也需要被定期审查，因为 Kubernetes API 会随每个新版本变化，规则应当在每个 Kubernetes 发布后重新评估，以判断需要做哪些改动才能保持最新。

> 💡 **译注**：为什么「每个集群一个专属 webhook」值得单独列为一条实践？因为 webhook 是**共享信任边界**的组件：它被多个集群调用，就必须持有能验证所有调用方的凭据，也必须被所有集群的网络策略放行；它一旦被打穿，受影响的是所有接入它的集群。把它按集群切开，代价是多跑几份，换来的是故障与攻击的影响半径不跨越集群边界。
>
> 💡 **译注**：`failurePolicy` 默认是 `Fail`，这一点常被忽略。也就是说，webhook 服务一旦不可用（Pod 被驱逐、证书过期、网络策略配错），集群里所有匹配该规则的写入都会失败——包括你自己用来修复它的那次 `kubectl apply`。所以修改 webhook 配置时要预留一条退路，比如先用 `namespaceSelector` 排除 `kube-system`。

---

## 总结

- **准入控制器是「必须被保护的安全组件」。** 它能看到所有写入集群的对象（包括 Secret），能决定任何对象是否被写入；它自己的配置与运行环境，就是攻击面的一部分。
- **按「配置 / 承载环境 / 规则」三层来审。** 配置层看 TLS、认证、`failurePolicy` 与定期审查；环境层看 RBAC、特权、出网与共享范围；规则层看准确性与随版本更新。
- **`failurePolicy` 没有标准答案，只有取舍。** 关键控制 fail closed、次要控制 fail open 的混合策略，比「全部 fail closed」更能在安全与可用性之间取得平衡。
- **共享 webhook 会放大影响半径。** 每个集群一份 webhook 增加的是运行成本，减少的是单点故障的波及范围，多数生产场景下这笔交易划算。
- **规则会腐烂。** Kubernetes API 每三个版本一小变，规则不跟着重测重审，就会在某个版本升级后开始误报或漏报——后者更危险，因为它是静默的。
- 一句话概括：准入控制器让安全策略变成强制，但它自己必须先被当成一个高价值目标来防护。
