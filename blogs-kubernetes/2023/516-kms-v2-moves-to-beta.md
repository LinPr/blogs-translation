# Kubernetes 1.27：KMS v2 进入 Beta

> 原文标题：Kubernetes 1.27: KMS V2 Moves to Beta
> 原文链接：https://kubernetes.io/blog/2023/05/16/kms-v2-moves-to-beta/
> 发布日期：2023-05-16
> 原文作者：Anish Ramasekar, Mo Khan, Rita Zhang (Microsoft)

---

## 核心要点

- KMS v2 的 `v2beta1` API 在 Kubernetes 1.27 进入 Beta，`v2beta1` 与 v1.25 的 alpha 设计**不兼容**，带着 alpha 特性升级会导致数据丢失。
- 关键差异是 DEK 的生命周期：KMS v1 每次加密都生成新 DEK，KMS v2 只在 apiserver 启动和 KMS 插件报告 KEK 轮转时生成。
- 加密算法为 AES-GCM、12 字节 nonce（8 字节原子计数器 + 4 字节随机数），因此**不能**在启用 VM 状态保存/恢复的节点上使用 KMS v2。
- 实测 12k Secret 的加密耗时：KMS v1 的 p95 为 160ms，KMS v2 为 80μs，快约三个数量级。
- v1.28 计划维持 Beta，待研究的方向包括消除 VM 状态存储限制的密码学改动、key 轮转的 REST API，以及不可解密资源的处理。

## 导读

etcd 静态加密是每个正式集群的必修课，而 KMS 供应商模式决定了密钥不落在 etcd 里。但过去的 KMS v1 有一个结构性开销：每写一个对象就要为它生成一把新的数据加密密钥，并往远端插件跑一趟。写多的集群里，这一步的延迟会直接体现在 apiserver 的写路径上。KMS v2 换掉的正是这个模型——把「每个请求问一次远端」改成「启动时问一次、轮转时再问一次」，代价是把 DEK 的复用范围扩大到整个 apiserver 生命周期，也因此对 nonce 的唯一性提出了更硬的要求。这篇文章交代了 v2 的 API 形状、四个调用的时序、性能数字，以及最容易被忽略的一条使用禁区：VM 快照恢复会让计数器回退，从而重复 nonce。

---

在 Kubernetes 1.27 中，我们（SIG Auth）把 Key Management Service（KMS）v2 API 推进到了 Beta。

## KMS 是什么？

保护 Kubernetes 集群时要考虑的第一件事，就是对 etcd 里的数据做静态加密。KMS 提供了一个接口，让供应商可以使用存放在外部密钥服务中的密钥来完成这层加密。

KMS v1 从 1.10 起就是 Kubernetes 的特性，目前自 v1.12 起处于 Beta。KMS v2 在 v1.25 中以 alpha 引入。

#### 注意

KMS v2 的 API 与实现在 v1.25 的 alpha 版本与 v1.27 的 beta 版本之间发生了不兼容的变化。KMS v2 的设计在[上一篇博客文章](https://kubernetes.io/blog/2022/09/09/kms-v2-improvements/)写成之后已经改变，与那篇文章中的设计并不兼容。从启用该 alpha 特性的旧版本尝试升级，会造成数据丢失。

## `v2beta1` 带来了什么？

KMS 加密供应商使用信封加密方案来加密 etcd 中的数据。数据用数据加密密钥（DEK）加密，而 DEK 又用存放在远程 KMS 中、由其保管的密钥加密密钥（KEK）加密。在 KMS v1 中，每次加密都会生成一个新的 DEK；在 KMS v2 中，新的 DEK 只在服务端启动时生成，以及当 KMS 插件告知 API server 发生了 KEK 轮转时生成。

下图画出这个信封结构，以及哪些调用被压缩到了边界上：

{{< figure src="/images/posts/kubernetes/516-kms-v2-moves-to-beta/01-envelope.svg"
    caption="信封加密的两层：DEK 在 apiserver 内存里缓存，用于加密资源对象；KEK 留在远端 KMS，只通过 KMS 插件的 Encrypt / Decrypt / Status 三个调用被使用。" >}}

#### 谨慎

如果你运行的是基于虚拟机的节点、并且对该特性使用了 VM 状态存储，那么你**不能**使用 KMS v2。

在 KMS v2 中，API server 使用 AES-GCM 加密，nonce 为 12 字节（8 字节原子计数器加 4 字节随机数据）。如果 VM 被保存并恢复，可能出现以下问题：

1. 如果 VM 在状态不一致时被保存，或被不当恢复，计数器值可能丢失或损坏。这会导致同一个计数器值被使用两次，从而让同一个 nonce 被用于两条不同的消息。
2. 如果 VM 被恢复到更早的状态，计数器值可能被设回它之前的值，导致同一个 nonce 被再次使用。

尽管这两种情况都被 4 字节的随机 nonce 部分缓解，但它仍可能危及加密的安全性。

> 💡 **译注**：为什么这里必须把「不能用于 VM 状态存储」单独拎出来？因为信封加密的安全性依赖一个前提：同一把 DEK 下，nonce 绝不重复。计数器型 nonce 天然单调递增，正常运行时不会撞车；但 VM 快照把「内存里的计数器」一起拍了进去，回滚就等于让计数器倒退，下一个 nonce 会和历史某一条重合。AES-GCM 在 nonce 复用下的失效不是「强度下降一点」，而是密钥流复用、可恢复明文甚至可伪造认证标签。所以这一条是先决条件，不是性能建议。

### 时序图

原文此处用四张时序图分别描述四个调用，涉及的五方是 user、kube-apiserver、KMS 插件、external KMS 与 etcd。它们的交互可以归纳如下。

#### Encrypt 请求

用户在 etcd 里创建或更新一个待加密的资源时，kube-apiserver 直接用缓存中的 DEK 加密该资源，然后把密文对象存入 etcd。这一路径上不再有 KMS 插件调用——DEK 由启动时的 Generate DEK 流程准备好。

#### Decrypt 请求

用户 get 或 list 一个加密资源时，kube-apiserver 从 etcd 取回密文对象。若解密后的 DEK 不在缓存中，它就向 KMS 插件发出 decrypt 请求，插件调用 external KMS 用远端 KEK 解出 DEK 并返回；apiserver 把解出的 DEK 放入缓存，再用 DEK 解密资源并返回给用户。命中缓存时这一步插件调用会被完全跳过。

#### Status 请求

kube-apiserver 每 1 分钟（出错或不健康时每 10 秒）向 KMS 插件发一次 status 请求。插件校验远端 KEK 的状态并返回形如 `{"healthz": "ok", "key_id": "<remote KEK ID>", "version": "v2beta1"}` 的响应。一旦 `key_id` 发生变化，即判定发生了 KEK 轮转，apiserver 随之轮转 DEK。

#### 生成数据加密密钥（DEK）

kube-apiserver 本地生成一个新的 DEK，然后向 KMS 插件发出 encrypt 请求；插件调用 external KMS 用远端 KEK 加密这把 DEK 并返回加密结果。apiserver 保存加密后的 DEK 并缓存明文 DEK，此后所有写请求都复用它。

### 性能改进

在 KMS v2 中，我们对 KMS 加密供应商的性能做了显著改进。在 KMS v1 的情况下，每次加密都会生成新的 DEK。这意味着对每一个写请求，API server 都要调用 KMS 插件，用远端的 KEK 加密 DEK。API server 还必须缓存这些 DEK，以避免每个读请求都要调用 KMS 插件。当 API server 重启时，它必须根据缓存大小，对 etcd 存储中的每一个 DEK 调用 KMS 插件来重建缓存。这对 API server 是相当大的开销。在 KMS v2 中，API server 在启动时生成一个 DEK 并缓存它，同时也调用 KMS 插件用远端 KEK 加密这个 DEK。这是启动时的一次性调用，以及在 KEK 轮转时的一次调用。随后 API server 就用缓存的 DEK 加密资源，这减少了调用 KMS 插件的次数，并改善了 API server 请求的整体延迟。

我们做了一项测试，创建 12k 个 secret，并测量 API server 加密资源所花的时间。使用的指标是 [`apiserver_storage_transformation_duration_seconds`](/docs/reference/instrumentation/metrics/)。对 KMS v1，测试运行在一个 2 节点、受管的 Kubernetes v1.25 集群上，测试期间集群没有额外负载。对 KMS v2，测试运行在 Kubernetes CI 环境中，使用如下[集群配置](https://github.com/kubernetes/kubernetes/blob/release-1.27/test/e2e/testing-manifests/auth/encrypt/kind.yaml)。

| KMS 供应商 | 95 分位耗时 |
| --- | --- |
| KMS v1 | 160ms |
| KMS v2 | 80μs |

结果表明，KMS v2 加密供应商比 KMS v1 加密供应商快三个数量级。

下图对比两种 DEK 生命周期：

{{< figure src="/images/posts/kubernetes/516-kms-v2-moves-to-beta/02-v1-vs-v2.svg"
    caption="差别不在密码学，而在调用模型：v1 为每个对象生成 DEK 并逐个向插件求加密，v2 在启动和轮转时各做一次，其余读写都复用内存里的 DEK。" >}}

## 下一步是什么？

对于 Kubernetes v1.28，我们预期该特性仍处于 Beta。在接下来的几个版本中，我们想研究：

- 通过密码学改动来消除对 VM 状态存储的限制。
- 修改 Kubernetes REST API，以便围绕密钥轮转提供更稳健的方案。
- 处理无法解密的资源。细节见 [KEP](https://github.com/kubernetes/enhancements/pull/3927)。

你可以阅读[为数据加密使用 KMS 供应商](/docs/tasks/administer-cluster/kms-provider/)来进一步了解 KMS v2。也可以关注 [KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-auth/3299-kms-v2-improvements/#readme)，跟踪未来几个 Kubernetes 版本中的进展。

## 行动号召

在本文中，我们介绍了 Kubernetes v1.27 对 KMS 加密供应商所做的改进，也讨论了新的 KMS v2 API 及其工作方式。我们很想听到你对这个特性的反馈，尤其是来自 Kubernetes KMS 插件实现者的反馈——他们正在经历用这个新 API 构建集成方案的过程。请通过 Kubernetes Slack 上的 [#sig-auth-kms-dev](https://kubernetes.slack.com/archives/C03035EH4VB) 频道联系我们。

## 如何参与

如果你有兴趣参与该特性的开发、分享反馈，或参与其他正在进行的 SIG Auth 项目，请通过 Kubernetes Slack 上的 [#sig-auth](https://kubernetes.slack.com/archives/C0EN96KUY) 频道联系我们。

也欢迎你参加每两周一次的 [SIG Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md#meetings)，会议在隔周的周三举行。

## 致谢

这个特性由来自多家公司的贡献者共同推动。我们想向每一位贡献了时间与精力、帮助这件事成为可能的人致以诚挚的感谢。

---

## 总结

- **KMS v2 改的是 DEK 生命周期，不是加密算法**：仍然是信封加密，只是把「每个对象一把 DEK」换成「每个 apiserver 生命周期一把 DEK」，于是插件调用从「每写一次一次」降到「启动一次 + 轮转一次」。
- **性能数字要按测试条件读**：160ms → 80μs 是 12k Secret 的 p95 对比，v1 跑在 2 节点受管 v1.25 集群、v2 跑在 CI 的 kind 环境，两者硬件并不相同；量级差异（三个数量级）可信，具体倍数不宜直接外推。
- **Alpha 升 Beta 不兼容**：v1.25 的 alpha 设计与 v1.27 的 `v2beta1` 不可互换，已在旧版本启用 alpha 特性的集群不能直接升级，否则会丢数据。
- **VM 状态存储是硬禁区**：计数器型 nonce 依赖单调递增，快照回滚会破坏这个前提；这条限制要等到后续版本的密码学改动才可能解除。
- **落地前先确认插件侧**：v2 的收益依赖插件正确实现 Encrypt / Decrypt / Status 三个调用，并在 Status 里如实报告 KEK 轮转，否则「只在轮转时换 DEK」这条优化就失去了触发点。
