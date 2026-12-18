# Kubernetes v1.34：镜像拉取的 Service Account Token 集成晋升 Beta

> 原文标题：Kubernetes v1.34: Service Account Token Integration for Image Pulls Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2025/09/03/kubernetes-v1-34-sa-tokens-image-pulls-beta/
> 发布日期：2025-09-03

---

## 核心要点

- Kubelet Credential Provider 的 ServiceAccount token 集成在 v1.34 晋升 **beta**，距「集群里不再有长期有效的 image pull secret」又近一步。
- 破坏性变更：`tokenAttributes.cacheType` 在 beta 变为**必填**，取值 `Token`（按 token 缓存凭据）或 `ServiceAccount`（按 SA 身份缓存凭据）。
- beta 新增镜像拉取凭据隔离：kubelet 为每个已拉取镜像记录 ServiceAccount 坐标（namespace / name / UID），Pod 只能使用它有权使用的 SA 拉取过的镜像。
- 缓存复用前会精确比对 SA 坐标；删除并重建 ServiceAccount 会改变 UID，从而一次性让所有已缓存镜像的访问权失效。
- 配套的 audience 限制（v1.33 起 beta）要求用 RBAC 的 `request-serviceaccounts-token-audience` 授权 kubelet 才能申请镜像拉取用的 token。
- 该特性依赖 feature gate `KubeletServiceAccountTokenForCredentialProviders`（beta，默认开启），并需要 credential provider 自身支持 SA token。

## 导读

镜像拉取长期靠 `imagePullSecrets` 撑着：一个长期有效的 registry 凭据，被塞进每个需要它的 namespace。v1.33 的 alpha 让 kubelet 可以拿 Pod 自己的 ServiceAccount token 去换 registry 凭据，v1.34 这个能力进入 beta，并补上了真正让它能上生产的两块拼图——必填的 `cacheType` 决定了凭据缓存的粒度，镜像级 SA 坐标校验则决定了谁能用某个已经拉到本地的镜像。本文给出新的配置字段、完整的拉取流程、audience 的 RBAC 写法，以及从 alpha 升级时需要改的那一行。

---

Kubernetes 社区通过减少对长期凭据的依赖，持续推进安全最佳实践。继 Kubernetes v1.33 中成功的 [alpha 发布](https://kubernetes.io/blog/2025/05/07/kubernetes-v1-33-wi-for-image-pulls/)之后，*Service Account Token Integration for Kubelet Credential Providers* 已在 Kubernetes v1.34 晋升为 **beta**，让我们离「从集群中彻底消除长期有效的 image pull secret」这个目标更近了一步。

这项增强允许 credential provider 使用工作负载专属的 service account token 去获取 registry 凭据，为传统的 image pull secret 提供了一种安全、短时效的替代方案。

## beta 带来了什么？

beta 晋级带来了若干重要变化，让这个特性更健壮、更接近生产可用：

### 必填的 `cacheType` 字段

**相对 alpha 的破坏性变更**：在使用 service account token 时，credential provider 配置中的 `cacheType` 字段是**必填**的。该字段是 beta 新增的，必须显式指定，以确保缓存行为正确。

```
# CAUTION: this is not a complete configuration example, just a reference for the 'tokenAttributes.cacheType' field.
tokenAttributes:
  serviceAccountTokenAudience: "my-registry-audience"
  cacheType: "ServiceAccount"  # Required field in beta
  requireServiceAccount: true
```

两种缓存策略二选一：

- **`Token`**：按 service account token 缓存凭据（适用于凭据生命周期与 token 绑定的场景）。当 credential provider 把 service account token 换成了与之同生命周期的 registry 凭据，或者 registry 本身就支持 Kubernetes service account token 时，用这个。注意：kubelet 无法直接把 service account token 发给 registry，需要 credential provider 插件把 token 转换成 registry 期望的用户名/密码形式。
- **`ServiceAccount`**：按 service account 身份缓存凭据（适用于凭据对使用同一 service account 的所有 Pod 都有效的场景）。

> 💡 **译注**：为什么 beta 非要把 `cacheType` 变成必填？因为 kubelet 的凭据缓存是个 key-value 表，key 选什么直接决定了「什么时候该重新换一次凭据」。用 `Token` 做 key 时，token 一换（哪怕还是同一个 SA），缓存自然失效，安全性最好但换取更频繁；用 `ServiceAccount` 做 key 时，同一 SA 的多个 Pod 共享一份凭据，省事，但如果 registry 侧给的是短时效凭据，就得靠 `defaultCacheDuration` 兜住过期风险。alpha 阶段这个语义是隐式的，配错了不会报错、只会悄悄用错缓存粒度，所以 beta 直接要求你把它写出来。

### 隔离的镜像拉取凭据

beta 版本在使用 service account token 拉取镜像时，为容器镜像提供了更强的安全隔离。它确保 Pod 只能访问那些「用它们有权使用的 ServiceAccount」拉取过的镜像。这既阻止了对敏感容器镜像的未授权访问，也实现了更细粒度的访问控制：不同工作负载可以根据各自的 ServiceAccount 拥有不同的 registry 权限。

当 credential provider 使用 service account token 时，系统会为每个被拉取的镜像记录 ServiceAccount 身份（namespace、name 与 [UID](https://kubernetes.io/docs/concepts/overview/working-with-objects/names/#uids)）。当某个 Pod 尝试使用一个已缓存的镜像时，系统会校验该 Pod 的 ServiceAccount 是否与最初拉取该镜像时使用的 ServiceAccount 完全一致。

管理员可以通过删除并重建 ServiceAccount 来吊销对已拉取镜像的访问权——重建会改变 UID，从而使缓存的镜像访问权限失效。

关于这项能力的更多细节，见[镜像拉取凭据校验](https://kubernetes.io/docs/concepts/containers/images/#ensureimagepullcredentialverification)文档。

## 工作原理

### 配置

credential provider 通过配置 `tokenAttributes` 字段来选择使用 ServiceAccount token：

```
#
# CAUTION: this is an example configuration.
#          Do not use this for your own cluster!
#
apiVersion: kubelet.config.k8s.io/v1
kind: CredentialProviderConfig
providers:
- name: my-credential-provider
  matchImages:
  - "*.myregistry.io/*"
  defaultCacheDuration: "10m"
  apiVersion: credentialprovider.kubelet.k8s.io/v1
  tokenAttributes:
    serviceAccountTokenAudience: "my-registry-audience"
    cacheType: "ServiceAccount"  # New in beta
    requireServiceAccount: true
    requiredServiceAccountAnnotationKeys:
    - "myregistry.io/identity-id"
    optionalServiceAccountAnnotationKeys:
    - "myregistry.io/optional-annotation"
```

### 镜像拉取流程

从高层看，`kubelet` 与你的 credential provider、以及容器运行时是这样协作的：

- 当镜像不在本地时：

  - `kubelet` 按配置的 `cacheType`（`Token` 或 `ServiceAccount`）检查自己的凭据缓存
  - 如有需要，`kubelet` 为 Pod 的 ServiceAccount 申请一个 ServiceAccount token，并把它连同所需的注解一起传给 credential provider
  - provider 用这个 token 换取 registry 凭据，再返回给 `kubelet`
  - `kubelet` 按 `cacheType` 策略缓存凭据，并用这些凭据拉取镜像
  - `kubelet` 记录与被拉取镜像关联的 ServiceAccount 坐标（namespace、name、UID），供后续的授权校验使用
- 当镜像已在本地时：

  - `kubelet` 校验该 Pod 的 ServiceAccount 坐标是否与缓存镜像记录的坐标一致
  - 若完全一致，可直接使用本地缓存的镜像，无需从 registry 拉取
  - 若不一致，`kubelet` 使用新 ServiceAccount 的凭据重新拉取
- 开启镜像拉取凭据校验后：

  - 授权基于记录的 ServiceAccount 坐标强制执行，确保 Pod 只能使用「它有权使用的 ServiceAccount」拉取过的镜像
  - 管理员可以通过删除并重建 ServiceAccount 来吊销访问权；UID 改变后，此前记录的授权不再匹配

![v1.34 的镜像拉取链路：kubelet 只为 Pod 的 ServiceAccount 申请 token，token 交给节点上的 credential provider 换取 registry 凭据，凭据本身不进镜像、也不落盘；拉取成功后会记下 SA 坐标，供本地镜像复用时做授权校验。](/images/posts/kubernetes/664-kubernetes-v1-34-sa-tokens-image-pulls-beta/01-pull-flow.svg)

### Audience 限制

beta 版本建立在 service account 节点 audience 限制（自 v1.33 起为 beta）之上，确保 `kubelet` 只能为获得授权的 audience 申请 token。管理员用 RBAC 配置允许的 audience，使 kubelet 能够为镜像拉取申请 service account token：

```
#
# CAUTION: this is an example configuration.
#          Do not use this for your own cluster!
#
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: kubelet-credential-provider-audiences
rules:
- verbs: ["request-serviceaccounts-token-audience"]
  apiGroups: [""]
  resources: ["my-registry-audience"]
  resourceNames: ["registry-access-sa"]  # Optional: specific SA
```

## 上手 beta 版本

### 前置条件

1. **Kubernetes v1.34 或更高版本**
2. **已开启 feature gate**：`KubeletServiceAccountTokenForCredentialProviders=true`（beta，默认开启）
3. **credential provider 支持**：把 credential provider 更新到能够处理 ServiceAccount token

### 从 alpha 迁移

如果你已经在用 alpha 版本，迁移到 beta 需要的改动很小：

1. **加上 `cacheType` 字段**：在 credential provider 配置中补上必填的 `cacheType` 字段
2. **复核缓存策略**：根据 provider 的行为在 `Token` 与 `ServiceAccount` 之间做出选择
3. **测试 audience 限制**：确认你的 RBAC 配置或其他集群授权规则能正确限制 token 的 audience

### 示例配置

下面是一个完整示例，展示如何为 service account token 配置 credential provider（该示例假设集群使用 RBAC 授权）：

```
#
# CAUTION: this is an example configuration.
#          Do not use this for your own cluster!
#

# Service Account with registry annotations
apiVersion: v1
kind: ServiceAccount
metadata:
  name: registry-access-sa
  namespace: default
  annotations:
    myregistry.io/identity-id: "user123"
---
# RBAC for audience restriction
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: registry-audience-access
rules:
- verbs: ["request-serviceaccounts-token-audience"]
  apiGroups: [""]
  resources: ["my-registry-audience"]
  resourceNames: ["registry-access-sa"]  # Optional: specific ServiceAccount
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: kubelet-registry-audience
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: registry-audience-access
subjects:
- kind: Group
  name: system:nodes
  apiGroup: rbac.authorization.k8s.io
---
# Pod using the ServiceAccount
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
spec:
  serviceAccountName: registry-access-sa
  containers:
  - name: my-app
    image: myregistry.example/my-app:latest
```

## 下一步

对 Kubernetes v1.35，我们（Kubernetes SIG Auth）预期该特性会继续停留在 beta，并会持续收集反馈。

你可以在 Kubernetes 文档的[镜像拉取的 service account token](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-credential-provider/#service-account-token-for-image-pulls)页面了解更多。

也可以关注 [KEP-4412](https://kep.k8s.io/4412)，跟踪该特性在未来几个 Kubernetes 版本中的进展。

## 行动号召

本文介绍了 Kubernetes v1.34 中 Kubelet Credential Provider 的 ServiceAccount token 集成晋级 beta 的情况，并讨论了其中的关键改进，包括必填的 `cacheType` 字段以及与 Ensure Secret Pull Images 的增强集成。

alpha 阶段我们已经收到社区的正向反馈，在把这个特性稳定到 GA 的过程中，希望能听到更多声音。特别是希望 credential provider 的实现方在对接新的 beta API 与缓存机制时反馈问题。欢迎在 Kubernetes Slack 的 [#sig-auth-authenticators-dev](https://kubernetes.slack.com/archives/C04UMAUC4UA) 频道联系我们。

## 如何参与

如果你有兴趣参与该特性的开发、分享反馈，或参加 SIG Auth 的其他在研项目，欢迎在 Kubernetes Slack 的 [#sig-auth](https://kubernetes.slack.com/archives/C0EN96KUY) 频道联系我们。

也欢迎参加每两周一次的 [SIG Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md#meetings)，时间在隔周的周三。

---

## 总结

- **这解决的是「长期镜像凭据」这个老问题。** 凭据由 kubelet 用 Pod 自己 SA 的 token 现换，寿命以 token 为界，`imagePullSecrets` 那种「一次写入、长期有效」的隐患随之消失。
- **beta 的关键是把缓存语义写明确。** `cacheType` 从可选变必填，`Token` 与 `ServiceAccount` 分别对应「按 token 失效」和「按身份共享」两种取舍，选错不会报错但会改变凭据的实际寿命。
- **镜像级授权是 beta 真正的新能力。** 记录的 SA 坐标（含 UID）让「同一个镜像，A 的 Pod 能用、B 的 Pod 不能用」成为可能，也让吊销变成删 SA 这样一个原子动作。
- **升级动作很小但必须做**：补 `cacheType`、按 provider 行为选缓存策略、确认 RBAC 的 audience 授权已就位；不改配置的话 alpha 集群在升级后无法正常工作。
- **它不是无条件的**：需要 credential provider 侧实现支持，也依赖 v1.33 起 beta 的节点 audience 限制来约束「kubelet 到底能为哪些 audience 要 token」。
