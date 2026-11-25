# Kubernetes 1.20：CSI 驱动中的 Pod 身份模拟与短生命周期卷

> 原文标题：Kubernetes 1.20: Pod Impersonation and Short-lived Volumes in CSI Drivers
> 原文链接：https://kubernetes.io/blog/2020/12/18/kubernetes-1.20-pod-impersonation-short-lived-volumes-in-csi/
> 发布日期：2020-12-18
> 原文作者：Shihang Zhang（Google）

---

## 核心要点

- Kubernetes 1.20 引入 alpha 特性 `CSIServiceAccountToken`：kubelet 把 Pod 的 **bound service account token** 通过 `NodePublishVolume` 的 volume context 交给 CSI 驱动，驱动不必再自己去取 token。
- 它同时消灭了两种现有的次优做法——给 CSI 驱动开 TokenRequest 权限、或从宿主文件系统直接读 token——两者都违反最小权限原则，且每个驱动都要重复实现一遍取 token 的逻辑。
- 从宿主文件系统读 token 还有四个具体缺陷：audience 默认是 kube-apiserver、`AutomountServiceAccountToken=false` 时 token 根本不存在、非 root 运行的驱动读不到文件、`BoundServiceAccountTokenVolume=false` 时拿到的是永不过期的 legacy token。
- 配套的 `RequiresRepublish=true` 让 kubelet 周期性重调 `NodePublishVolume`，证书这类短生命周期卷才能被刷新，而不是挂载时那一刻的内容一直用到 Pod 结束。
- 该特性为 alpha，计划在 1.21 进入 beta。

## 导读

CSI 驱动经常要替 Pod 去存储后端取凭证——但后端的访问控制是按 Pod 的身份做的，不是按驱动自己的身份。于是驱动面临一个尴尬问题：它需要以 Pod 的名义认证，可 Pod 的 token 并不天然在它手上。1.20 的答案是把这个 token 通过 volume context 主动递过去，同时给驱动一个「重发布」开关，让凭证能在卷的生命周期内被更新。这篇文章不长，但它讲清楚了一个权限模型上的取舍：为什么「给驱动开 TokenRequest 权限」和「让驱动读宿主文件」都不该继续用，以及 bound token 与 legacy token 的差别为什么会直接影响安全性。

---

通常，当 [CSI](https://github.com/container-storage-interface/spec/blob/baa71a34651e5ee6cb983b39c03097d7aa384278/spec.md) 驱动挂载 secret、证书这类凭证时，它必须向存储提供方完成认证，才能访问这些凭证。然而，对这些凭证的访问控制是基于 **Pod** 的身份，而不是基于 **CSI 驱动** 的身份。因此，CSI 驱动需要某种方式来拿到 Pod 的 service account token。

目前有两种都不太理想的实现方式：要么授予 CSI 驱动使用 TokenRequest API 的权限，要么直接从宿主文件系统读取 token。

这两种方式都有以下缺陷：

- 违反最小权限原则
- 每个 CSI 驱动都需要重新实现一遍「获取 Pod service account token」的逻辑

第二种方式的问题更大，原因在于：

- token 的 audience 默认是 kube-apiserver
- token 不保证存在（例如 `AutomountServiceAccountToken=false`）
- 对于以与 Pod 不同的（非 root）用户运行的 CSI 驱动，这种方式不奏效。参见 [service account token 的文件权限一节](https://github.com/kubernetes/enhancements/blob/f40c24a5da09390bd521be535b38a4dbab09380c/keps/sig-storage/20180515-svcacct-token-volumes.md#file-permission)
- 如果 `BoundServiceAccountTokenVolume=false`，拿到的可能是不会过期的 legacy Kubernetes service account token

Kubernetes 1.20 引入了一个 alpha 特性 `CSIServiceAccountToken`，用来改善安全状况。这个新特性允许 CSI 驱动接收 Pod 的 [bound service account token](https://github.com/kubernetes/enhancements/blob/master/keps/sig-auth/1205-bound-service-account-tokens/README.md)。

该特性还提供了一个开关，用于重新发布卷，从而让短生命周期卷可以被刷新。

{{< figure src="/images/posts/kubernetes/364-kubernetes-1.20-pod-impersonation-short-lived-volumes-in-csi/01-sat-flow.svg"
    caption="CSIServiceAccountToken 的关键动作是「把 token 递过去」：kubelet 签发绑定 token，经 NodePublishVolume 的 volume context 交给 CSI 驱动，驱动再拿它去换后端凭证。" >}}

## Pod 身份模拟

### 使用 GCP API

借助 [Workload Identity](https://cloud.google.com/kubernetes-engine/docs/how-to/workload-identity)，Kubernetes service account 在访问 Google Cloud API 时可以认证为一个 Google service account。如果 CSI 驱动需要代表它所挂载卷的那些 Pod 去访问 GCP API，它就可以用 Pod 的 service account token [换取 GCP token](https://cloud.google.com/iam/docs/reference/sts/rest)。当 `CSIServiceAccountToken` 特性启用时，Pod 的 service account token 会通过 `NodePublishVolume` RPC 调用中的 volume context 传递进来。例如：通过 [secret store CSI driver](https://github.com/GoogleCloudPlatform/secrets-store-csi-driver-provider-gcp) 访问 [Google Secret Manager](https://cloud.google.com/secret-manager/)。

### 使用 Vault

如果用户把 [Kubernetes 配置为一种认证方式](https://www.vaultproject.io/docs/auth/kubernetes)，Vault 会使用 `TokenReview` API 来校验 Kubernetes service account token。对于把 Vault 当作资源提供方的 CSI 驱动，它们需要把 Pod 的 service account 呈现给 Vault。例如 [secrets store CSI driver](https://github.com/hashicorp/secrets-store-csi-driver-provider-vault) 和 [cert manager CSI driver](https://github.com/jetstack/cert-manager-csi)。

## 短生命周期卷

为了让证书这类短生命周期卷持续有效，CSI 驱动可以在自己的 `CSIDriver` 对象中指定 `RequiresRepublish=true`，让 kubelet 周期性地对已挂载的卷调用 `NodePublishVolume`。这些重发布让 CSI 驱动得以确保卷内容是最新的。

> 💡 **译注**：为什么「重发布」是必须的？CSI 的 `NodePublishVolume` 原本是一次性的：卷挂上之后，内容就被认为是静态的，驱动再没有机会写它。但证书会过期，token 更是短命的——如果驱动只能在挂载那一刻把凭证写进卷里，那这个卷的有效期就等于最短期凭证的剩余寿命，Pod 活过这段时间就会拿着过期凭证去访问后端。`RequiresRepublish` 实际上是给驱动开了一个「周期性回调」的口子，让它可以覆盖写卷内容。代价是 kubelet 会按固定周期对每个这样的卷发起 RPC，卷数量多的时候要留意这部分开销。

## 下一步

该特性目前是 alpha，计划在 1.21 进入 beta。更多内容见以下 KEP 与 CSI 文档：

- [KEP-1855: Service Account Token for CSI Driver](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/1855-csi-driver-service-account-token/README.md)
- [Token Requests](https://kubernetes-csi.github.io/docs/token-requests.html)

我们随时欢迎你的反馈！

- SIG-Auth [定期开会](https://github.com/kubernetes/community/tree/master/sig-auth#meetings)，也可以通过 [Slack 和邮件列表](https://github.com/kubernetes/community/tree/master/sig-auth#contact)联系
- SIG-Storage [定期开会](https://github.com/kubernetes/community/tree/master/sig-storage#meetings)，也可以通过 [Slack 和邮件列表](https://github.com/kubernetes/community/tree/master/sig-storage#contact)联系

## 总结

- **问题的本质是身份错配**：卷的访问控制按 Pod 授权，执行挂载的却是 CSI 驱动。`CSIServiceAccountToken` 不去改这个模型，而是让驱动在需要时能拿到 Pod 的凭证，从而以 Pod 的身份说话。
- **bound token 与 legacy token 的区别是安全性的关键**：bound token 有过期时间、绑定 audience 和对象，泄露后窗口有限；legacy token 不过期，一旦被读到就是长期风险。这也是为什么 `BoundServiceAccountTokenVolume=false` 被列为缺陷。
- **迁移时要检查的使用前提**：`AutomountServiceAccountToken=false` 的 Pod 不会有 token，依赖该特性的驱动必须处理这个分支；以非 root 运行的驱动此前读不到宿主文件，现在则不需要读了。
- **动态凭证需要 `RequiresRepublish`**：凡是卷内容会过期（证书、token、轮转的 secret）的驱动，都应该打开这个开关，否则只能保证「挂载那一刻」正确。
- **这是一个 alpha 特性**：默认关闭，1.20 上需要显式打开 feature gate 才能用；官方计划在 1.21 进入 beta。
