# 在 Kubernetes 上安全地管理密钥

> 原文标题：Keeping secrets secure on Kubernetes
> 原文链接：https://www.cncf.io/blog/2023/10/10/keeping-secrets-secure-on-kubernetes/
> 发布日期：2023-10-10
> 原文作者：John Walsh

---

## 核心要点

- Kubernetes 内置的 Secret 只做 base64 **编码**、不做**加密**，一条 `base64 --decode` 就能还原出明文。
- 默认情况下 Secret 以未加密形式落在 etcd，任何能访问 etcd 集群的人都能读到；etcd 还缺审计日志、密钥年龄视图与自动轮转这几项对敏感数据至关重要的能力。
- Kubernetes 把 Secret 推送给所有节点，因此拿到节点 root 权限的人可以冒充 kubelet 取走全部 Secret。
- 把 Secret 投递为环境变量或明文文件都会扩大暴露面；RBAC 只提供 get/set，缺少「能写入、只能读回密文」的零信任模型。
- 引入 Vault、AWS Secrets Manager 等外部方案只能解决一部分问题，Secret Zero 依然无解；Conjur 用 Secretless Broker sidecar 代表应用认证建连，应用自身完全拿不到密钥。

## 导读

这篇文章从「为什么 Kubernetes 原生 Secret 不够用」讲起，逐条列出五个具体缺陷：只编码不加密、etcd 未加密且无审计、节点级越权、投递方式暴露、RBAC 粒度不足。作者随后指出，换成 HashiCorp Vault 之类的第三方方案并不能同时保证「只给需要的容器」「不落盘不进环境变量」「应用无法泄漏」「跨系统传输始终 TLS」「定期自动轮转」这五件事，Secret Zero 问题也仍然存在。最后的落点是 CyberArk Conjur 的 Secretless Broker 模式：把认证与取密从应用里剥离，应用只连 localhost，由 sidecar 代它完成多因素认证并建立到外部系统的连接。文章带有明显的厂商视角，但它对原生 Secret 缺陷的清点是可以独立复用的检查表。

---

在云原生环境里处理密钥对很多组织来说都是难题。几乎任何应用都需要某种密钥——数据库密码、服务令牌、证书，或者用来建立安全连接。过去几年 [Kubernetes](https://developer.cyberark.com/use-cases/kubernetes-security/) 的流行，意味着许多安全管理员如今都在寻找在 Kubernetes 服务中妥善处理密钥的能力。然而 Kubernetes 内置的密钥能力是有限的：它们缺少一些安全处理密钥所必需的功能。

不安全地管理密钥会带来很多风险。泄漏在源代码里、应用日志里或以其他方式泄漏的密钥，可能落入不该拿到它的人手中，后果可能是灾难性的。

### Kubernetes 如何处理密钥

Kubernetes 提供了一个 [Secret 对象](https://kubernetes.io/docs/concepts/configuration/secret/)来安全地存储密钥值。Kubernetes 中的密钥有两类：

- **内置密钥**——Kubernetes Service Account 自动生成凭据，用于安全地访问 Kubernetes API。
- **自定义密钥**——你可以自己创建 Secret 对象来存储敏感数据。

Kubernetes 密钥可以通过以下方式之一创建：

- **自动创建**——已有的、含敏感数据的文件可以用 kubectl 命令直接存成 Secret 对象：

```
kubectl create secret my-secret --from-file=./credentials.txt
```

- **手动创建**——你可以用 JSON 或 YAML 编写 Secret manifest：

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-secret
data:
  username: bXktdXNlcm5hbWUK
  password: bXktcGFzc3dvcmQK
type: Opaque
```

然后基于这份 manifest 用 `kubectl apply` 创建该对象。

### Kubernetes 密钥的局限

Kubernetes 存储密钥的方式存在若干局限。

第一，上面示例 manifest 里的敏感值是 *base64 编码*的——因此并不是*加密*的——用下面这条命令就能轻松*解码*：

```
echo bXktdXNlcm5hbWUK | base64 --decode
```

它直接输出 `my-username`。因此，密钥的 manifest 不能和其他 manifest（Deployment、Service 等等）一起存进 Git。你不会想把明文的敏感值放进代码仓库。

第二，Kubernetes 用 [etcd](https://etcd.io/) 作为密钥的存储。etcd 是一个以性能出色著称的分布式键值存储，但它缺少一些对敏感数据至关重要的特性，比如审计日志、密钥年龄的可观测性以及自动轮转。

此外，Kubernetes 默认把密钥以未加密形式存入 etcd，这意味着任何能访问 etcd 集群的人都能访问这些密钥。

第三，任何对 Kubernetes 节点有 root 权限的人，都可以通过冒充 kubelet 拿到全部密钥。Kubernetes 目前会把所有密钥分发给所有节点。因此，阻止[权限提升](https://kubernetes.io/docs/concepts/policy/pod-security-policy/#privilege-escalation)对于阻断密钥访问至关重要。

第四，Kubernetes 把密钥提供给 Pod 的方式，要么是暴露为环境变量，要么是挂载为包含明文密钥的文件。环境变量很容易通过调试日志之类的途径泄漏敏感值；磁盘上的明文文件则对所有能访问该 Pod 的人可见。

第五，Kubernetes 的 RBAC 功能对密钥只提供 *get* 和 *set* 权限。当你 *get* 一个密钥时，你只能拿到它解密后的值。更安全的零信任配置应该允许开发者 *set* 一个密钥，之后只能取回*加密后*的值供消费使用——这在 Kubernetes 里没有原生支持。

### 在容器环境中保护密钥

在 Kubernetes 上获得更安全的密钥管理，常见做法是引入外部密钥管理方案，比如 [HashiCorp Vault](https://www.vaultproject.io/)、[AWS Secrets Manager](https://aws.amazon.com/secrets-manager/)、[Azure Key Vault](https://azure.microsoft.com/services/key-vault/) 或 [Google Secret Manager](https://cloud.google.com/secret-manager)。这种做法能解决 Kubernetes 自身的一部分问题，但其他更普遍的密钥管理挑战依然存在。即便是用了第三方方案，下面这些事仍然几乎无法保证：

- 密钥只对真正需要它的容器可用。要做到这一点，必须与 Kubernetes 紧密集成，才能把密钥映射到容器并获得足够的可见性。
- 密钥不落盘、不进入环境变量。
- 应用不会泄漏密钥。
- 系统间的密钥传输始终是 TLS 加密的。
- 密钥被定期、自动地轮转。

此外，很多第三方方案并没有解决 *Secret Zero* 问题。

> 💡 **译注**：Secret Zero 指的是「用来取其他密钥的那把密钥」本身怎么安全地交给应用。不管你把密钥存到哪个 vault，应用总得先有一个凭据去登录 vault，这个初始凭据就是新的 Secret Zero。它没法靠再引入一个保管系统消除——只能靠工作负载身份（如 SPIFFE/SPIRE、云厂商的 instance identity）或 sidecar 代持来绕开，这也是后文 Secretless Broker 存在的理由。

### Kubernetes 密钥与 CyberArk Conjur

处理密钥的最好办法是……根本不处理它。CyberArk Conjur 可以替你处理。

Conjur 使用一个名为 [Secretless Broker](https://docs.cyberark.com/conjur-enterprise/12.4/en/Content/Overview/scl_how_it_works.htm?TocPath=Fundamentals%7CSecretless%20pattern%7C_____2) 的 sidecar 容器，把已认证的请求代理到数据库等外部系统。这个 broker 使用多因素认证，以原生方式向 CyberArk Conjur 完成认证，从而拿到所需的密钥。这实际上解决了 Secret Zero 问题。密钥管理完全与应用分离，从而消除了泄漏密钥的风险——应用根本访问不到密钥。

下图示意这一代理关系：

{{< figure src="/images/posts/cncf/560-keeping-secrets-secure-on-kubernetes/01-secretless-broker.svg"
    caption="Secretless Broker 模式：应用只连 localhost，由 sidecar 完成对 Conjur 的多因素认证并把连接代理到外部系统，密钥始终不进应用进程。" >}}

Secretless Broker 从不把密钥写到磁盘上，并且在所有与 CyberArk Conjur 的通信中、以及在到受保护外部系统的连接中，都使用强加密。

---

## 总结

- **原生 Secret 只解决「存」，不解决「给、换、跨边界」。** base64 不是加密，etcd 默认未加密，Secret 会分发到所有节点，这三件事决定了它更适合当「配置容器」而不是凭据保险箱。
- **五个缺陷可以当检查表用。** 编码而非加密、etcd 无审计/无轮转、节点级越权、投递方式暴露（环境变量/明文文件）、RBAC 粒度不足——换成外部 vault 之后第 1、2 条能改善，第 3、4、5 条仍然要看集成本身做得如何。
- **第三方 vault 不是终点。** 文章列出的五条「仍然几乎无法保证」才是真正的验收标准：最小可见范围、不落盘不进环境变量、应用无法泄漏、跨系统传输加密、自动轮转。
- **Secret Zero 是结构性难题。** 任何「保管其他密钥的系统」自己都需要一个入口凭据，因此更可靠的方向是工作负载身份或代持型 sidecar，而不是再造一层 vault。
- **Secretless 模式的取舍要看清。** 它确实把密钥从应用进程里移走了，代价是多一个 sidecar、多一次代认证跳转，并且强依赖该 sidecar 与后端的可用性——它挪动了信任边界，而不是消灭了信任边界。
