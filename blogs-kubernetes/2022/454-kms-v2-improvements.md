# Kubernetes 1.25：KMS V2 的改进

> 原文标题：Kubernetes 1.25: KMS V2 Improvements
> 原文链接：https://kubernetes.io/blog/2022/09/09/kms-v2-improvements/
> 发布日期：2022-09-09
> 原文作者：Anish Ramasekar, Rita Zhang, Mo Khan, Xander Grzywinski (Microsoft)

---

## 核心要点

- Kubernetes v1.25 引入 Key Management Service（KMS）API 的新版本 `v2alpha1`，SIG Auth 开始为「加密 etcd 中的 API 数据」重做底层接口。
- v1 的四个短板是本次重做的动因：集群启动时串行解密全部资源填充 apiserver 缓存导致启动慢且可能触发外部密钥服务限流；密钥轮换靠人工、易出错；健康检查被迫用 encrypt/decrypt 调用做探针；缺少 trace ID，日志难以关联。
- v2alpha1 带来的四项能力：支持使用密钥层级（key hierarchy）的插件以减少对远程 vault 的请求、用额外元数据让插件告诉 apiserver 自己在用哪把密钥（换密钥无需重启 apiserver）、专用的 status API 上报插件健康、`EncryptRequest`/`DecryptRequest` 中新增每次信封操作生成的 `UID` 字段。
- etcd 中的数据改为更标准的 proto 格式，便于外部工具观察加密状态。
- 1.26 计划再发一个 alpha 版本，并希望能提供参考插件实现供试用。
- 该特性处于 alpha，`v2alpha1` 目前面向 KMS 插件作者，尚不适合生产使用。

## 导读

「加密 etcd 里的数据」是 Kubernetes 安全基线的一部分，而 KMS 插件负责把加解密操作交给外部密钥服务。旧接口能用，但运维起来很痛：集群重启时 apiserver 要把所有加密对象串行解一遍才能填满缓存，密钥服务的调用量和限流都被这一波拉满。1.25 的 `v2alpha1` 就是针对这类工程问题重做的接口，围绕缓存、密钥层级、健康状态和可观测性四个方向改。读完之后你能说清 v1 到底卡在哪、v2 的四个改动各解决什么问题，以及为什么现在还不能上生产。

---

随着 Kubernetes v1.25，SIG Auth 引入了 Key Management Service（KMS）API 的新版本 `v2alpha1`。大量改进正在推进中，我们很高兴能够踏上构建新一代、更完善的 KMS 之路！

## 什么是 KMS

在保障 Kubernetes 集群安全时，首先要考虑的事情之一就是对持久化的 API 数据进行静态加密。KMS 提供了一个接口，让 provider 可以使用存放在外部密钥服务中的密钥来完成这项加密。

使用 KMS v1 的静态加密自 v1.10 起就是 Kubernetes 的特性，截至 v1.12 处于 beta 阶段。

## `v2alpha1` 有哪些新东西

最初的 v1 实现在帮助 Kubernetes 用户加密 etcd 数据方面是成功的，但它在几个关键方面确实有所不足：

1. **性能：** 集群启动时，所有资源会被串行拉取并解密，用来填充 `kube-apiserver` 的缓存。使用 KMS 插件时，由于要向远程 vault 发起大量请求，这可能造成启动缓慢。此外，取决于集群中存在多少加密资源，还有可能触达外部密钥服务的 API 限流。
2. **密钥轮换：** 在 KMS v1 中，轮换 key-encrypting key 是一个人工的、容易出错的过程。要判断集群上究竟有哪些加密密钥正在使用也很困难。
3. **健康检查与状态：** 在 KMS v2 API 之前，`kube-apiserver` 只能被迫用 encrypt 和 decrypt 调用作为代理，来判断 KMS 插件是否健康。对云服务而言，这些操作通常是要真实付费的。无论成本如何，这些操作本身并不能给出服务健康状况的全貌。
4. **可观测性：** 在没有某种 trace ID 的情况下，很难把 `kube-apiserver`、KMS 和 KMS 插件各处日志中的事件关联起来。

KMS v2 增强试图解决上述全部不足，尽管并非所有计划中的特性都在最初的 alpha 版本里实现。以下是 Kubernetes v1.25 中已经到来的改进：

1. 支持使用密钥层级（key hierarchy）的 KMS 插件，以减少对远程 vault 发起的网络请求。了解更多，请查看 [KMS 插件如何利用密钥层级的设计细节](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/3299-kms-v2-improvements#key-hierachy)。
2. 现在会跟踪额外的元数据，使 KMS 插件能够告知 `kube-apiserver` 它当前使用的是哪把密钥，从而无需重启 API server 即可完成轮换。存储在 etcd 中的数据采用更标准的 proto 格式，以便外部工具观察其状态。了解更多，请查看[元数据的细节](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/3299-kms-v2-improvements#metadata)。
3. 使用专用的 status API 向 API server 传达 KMS 插件的健康状况。了解更多，请查看[status API 的细节](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/3299-kms-v2-improvements#status-api)。
4. 为改善可观测性，v2 API 的 `EncryptRequest` 与 `DecryptRequest` 中新增了 `UID` 字段。该 UID 会为每一次信封操作生成。了解更多，请查看[可观测性的细节](https://github.com/kubernetes/enhancements/tree/master/keps/sig-auth/3299-kms-v2-improvements#Observability)。

### 时序图

#### Encrypt 请求

{{< figure src="/images/posts/kubernetes/454-kms-v2-improvements/01-encrypt-sequence.svg"
    caption="v2alpha1 的一次 Encrypt：apiserver 为每个资源生成 DEK 并带上 UID 发起请求，插件用本地缓存的 KEK 完成包装后回传 ciphertext 与 annotations，因此不必为每次写入都访问远程 vault。" >}}

#### Decrypt 请求

{{< figure src="/images/posts/kubernetes/454-kms-v2-improvements/02-decrypt-sequence.svg"
    caption="v2alpha1 的一次 Decrypt：请求携带 ciphertext 与 UID，annotations 里的密钥标识让插件知道该用哪把 KEK；只有缓存未命中时才回落到远程 vault。" >}}

> 💡 **译注**：为什么密钥层级能解决启动慢的问题？v1 里每次加解密都要打到远程 KMS，而集群启动时 apiserver 需要把所有加密对象解一遍，请求量等于对象数——这既是延迟问题也是账单问题。引入 KEK（key-encrypting key）缓存后，插件只在本地用缓存中的 KEK 包装 DEK，远程 vault 仅在 KEK 需要刷新时被访问。代价是「密钥的有效期」被拆成了两层：轮换 KEK 不需要重写 etcd 数据，而轮换 DEK 才需要，这正是 v2 用元数据记录「当前用哪把密钥」的原因。

## 接下来

对于 Kubernetes v1.26，我们预计会发布另一个 alpha 版本。就目前而言，这个 alpha API 将可供 KMS 插件作者使用。我们希望在下个版本中附带一个参考插件实现，届时你就能试用该特性。

你可以阅读[使用 KMS provider 进行数据加密](/docs/tasks/administer-cluster/kms-provider/)来进一步了解 KMS v2。也可以关注 [KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-auth/3299-kms-v2-improvements/#readme)，跟踪它在未来几个 Kubernetes 版本中的进展。

## 如何参与

如果你有兴趣参与该特性的开发，或想分享反馈，请在 Kubernetes Slack 的 [#sig-auth-kms-dev](https://kubernetes.slack.com/archives/C03035EH4VB) 频道联系我们。

也欢迎参加每两周一次的 [SIG Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md#meetings)，时间为隔周的周三。

## 致谢

该特性是由来自多家公司的贡献者共同推动的成果。我们想向每一位投入时间与精力促成此事的人致以衷心的感谢。

---

## 总结

- **v2alpha1 的定位是「修工程债」而非加新功能**：性能、轮换、健康检查、可观测性四个问题各自对应一项改动，彼此独立又互相配合。
- **密钥层级是性能解法的核心**：DEK/KEK 分层后，远程 vault 只在少数场景被访问，启动时的请求量不再与集群对象数成正比。
- **元数据让轮换不再需要重启**：插件上报当前使用的密钥，apiserver 据此决定是否重写，etcd 里改存标准 proto，外部工具也能读懂加密状态。
- **status API 取代了「拿加解密当探针」**：健康检查不再产生真实的云服务调用成本，也不再是间接推断。
- **`UID` 是把三处日志串起来的那根线**：每次信封操作一个 UID，排查「这个对象为什么解不开」时不再靠时间戳猜。
- **边界很清楚**：v1.25 只是 alpha，API 面向插件作者，生产环境应继续使用 v1 并关注 1.26 的参考实现。
