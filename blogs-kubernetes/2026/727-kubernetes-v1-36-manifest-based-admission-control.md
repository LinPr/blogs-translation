# Kubernetes v1.36：删不掉的准入策略

> 原文标题：Kubernetes v1.36: Admission Policies That Can't Be Deleted
> 原文链接：https://kubernetes.io/blog/2026/05/04/kubernetes-v1-36-manifest-based-admission-control/
> 发布日期：2026-05-04
> 原文作者：Anish Ramasekar（Microsoft）、Benjamin Elder（Google）

---

## 核心要点

- v1.36 以 Alpha 引入 **manifest-based admission control**（特性门控 `ManifestBasedAdmissionControlConfig`），admission webhook 与基于 CEL 的策略可以作为磁盘文件，由 kube-apiserver 在开始服务请求之前加载。
- 补掉了 bootstrap 期的策略空窗：从 API server 开始服务到策略对象被创建并生效之间的那段缺口不再存在——从备份恢复、etcd 故障后重建时，这段空窗最危险。
- 打破了自保护死结：manifest 策略可以拦截对 `validatingadmissionpolicies`、`validatingadmissionpolicybindings`、`validatingwebhookconfigurations`、`mutatingwebhookconfigurations` 的 `DELETE` / `UPDATE`，这是基于 API 的准入永远做不到的。
- 所有 manifest 对象的名字**必须**以 `.static.k8s.io` 结尾；这个保留后缀既避免与 API 侧对象撞名，也让指标与审计日志能区分决策来源。
- 代价是自包含：策略不能用 `paramKind`，admission webhook 只能是 URL（不能引用 Service），binding 只能引用同一份 manifest 集合里的策略；启动时任何一个 manifest 非法，API server 直接起不来。
- 运行期文件被 watch，改动先校验再原子替换，校验失败则保留上一份可用配置；多个 API server 实例之间不同步，靠指标上的配置 hash 标签发现漂移。

## 导读

准入策略本身也是 API 对象，于是 Kubernetes 长期存在两个结构性缺陷：集群刚起来那一小段时间里策略还没生效；足够高权限的人可以直接把策略删掉，而准入链对此无能为力。v1.36 的答案是把策略从 API 搬到磁盘——文件在 API server 开始服务之前加载，且因为恢复路径不经过 API，这类策略可以反过来保护自己的 API 同胞。文章讲了机制、给出了拒绝特权容器的完整 YAML、演示了「保护被保护者」的用法，也交代了自包含带来的限制与启动/运行期两套失败策略。这是一个 Alpha 特性，但思路对任何管共享集群的平台团队都值得提前看。

---

如果你曾试图在一整片 Kubernetes 集群上强制执行某项安全策略，大概撞上过一个令人沮丧的鸡生蛋问题。准入策略是 API 对象，也就是说在有人创建它们之前它们并不存在，而任何拥有相应权限的人都能把它们删掉。集群 bootstrap 期间总有一段策略尚未生效的窗口，也没有任何办法阻止一个高权限用户移除它们。

Kubernetes v1.36 引入了一个 Alpha 特性来解决这个问题：**manifest-based admission control**。它让你把 admission webhook 和基于 [CEL](https://kubernetes.io/docs/reference/using-api/cel/) 的策略定义成磁盘上的文件，由 API server 在启动时、开始服务任何请求之前加载。

## 要补的那个缺口

今天大多数 Kubernetes 策略执行都是通过 API 完成的。你把 ValidatingAdmissionPolicy 或一份 webhook 配置创建成 API 对象，准入控制器随后把它捡起来。这在稳态下工作得很好，但存在一些根本性限制。

在集群 bootstrap 期间，API server 开始服务请求与你的策略被创建并生效之间存在一段缺口。如果你正在从备份恢复，或者正在从 etcd 故障中重建，这段缺口可能相当可观。

还有一个自保护问题。准入 webhook 和策略无法拦截针对自身配置资源的操作。Kubernetes 在 `ValidatingWebhookConfiguration` 这类类型上会跳过调用 webhook，以避免循环依赖。这意味着一个权限足够高的用户可以删掉你的关键准入策略，而准入链里没有任何东西能阻止他。

我们——Kubernetes SIG API Machinery——想要一种方式来说：「这些策略永远在线，没有例外。」

![基于 API 的准入与基于 manifest 的准入：前者要等对象创建完才生效、且无法拦截对自身配置资源的操作；后者在启动前从磁盘加载，恢复路径不经过 API。](/images/posts/kubernetes/727-kubernetes-v1-36-manifest-based-admission-control/01-compare.svg)

## 它是怎么工作的

你在已经通过 `--admission-control-config-file` 传给 API server 的 `AdmissionConfiguration` 文件里加一个 `staticManifestsDir` 字段。把它指向一个目录，把你的策略 YAML 文件丢进去，API server 就会在开始服务之前加载它们。

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ValidatingAdmissionPolicy
  configuration:
    apiVersion: apiserver.config.k8s.io/v1
    kind: ValidatingAdmissionPolicyConfiguration
    staticManifestsDir: "/etc/kubernetes/admission/validating-policies/"
```

这些 manifest 文件就是标准的 Kubernetes 资源定义。唯一的要求是：这些 manifest 定义的所有对象，名字**必须**以 `.static.k8s.io` 结尾。这个保留后缀可以防止与基于 API 的配置撞名，也让你在看指标或审计日志时能一眼判断某次准入决策来自哪一侧。

下面是一个完整示例，拒绝在 `kube-system` 之外运行特权容器：

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: "deny-privileged.static.k8s.io"
  annotations:
    kubernetes.io/description: "Deny launching privileged pods, anywhere this policy is applied"
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: ["v1"]
      operations: ["CREATE", "UPDATE"]
      resources: ["pods"]
  variables:
  - name: allContainers
    expression: >-
      object.spec.containers +
      (has(object.spec.initContainers) ? object.spec.initContainers : []) +
      (has(object.spec.ephemeralContainers) ? object.spec.ephemeralContainers : [])
  validations:
  - expression: >-
      !variables.allContainers.exists(c,
      has(c.securityContext) && has(c.securityContext.privileged) &&
      c.securityContext.privileged == true)
    message: "Privileged containers are not allowed"
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "deny-privileged-binding.static.k8s.io"
  annotations:
    kubernetes.io/description: "Bind deny-privileged policy to all namespaces except kube-system"
spec:
  policyName: "deny-privileged.static.k8s.io"
  validationActions:
  - Deny
  matchResources:
    namespaceSelector:
      matchExpressions:
      - key: "kubernetes.io/metadata.name"
        operator: NotIn
        values: ["kube-system"]
```

![manifest 的生命周期：启动前从 staticManifestsDir 读取并校验，校验通过才进入准入链；运行期文件一变就重新校验、原子替换。](/images/posts/kubernetes/727-kubernetes-v1-36-manifest-based-admission-control/02-load-path.svg)

> 💡 **译注**：为什么这项特性只能用 CEL 策略而不是 webhook？因为「在 etcd 可用之前、在任何请求被服务之前就生效」要求校验过程完全在 API server 进程内完成，不能有外部依赖。基于 CEL 的 ValidatingAdmissionPolicy 是进程内求值，天然满足；而 webhook 需要建立网络连接，那个时刻 Service 和 Endpoints 可能还不存在。这也是为什么 manifest 版 webhook 只能是 URL 形式——URL 直连不依赖 Service 解析。

## 保护过去无法保护的东西

我们最兴奋的部分，是能够拦截针对准入配置资源本身的操作。

在基于 API 的准入下，webhook 和策略永远不会在 `ValidatingAdmissionPolicy` 或 `ValidatingWebhookConfiguration` 这类类型上被调用。这个限制有其充分理由：如果一个 webhook 能拒绝针对自身配置的改动，你就可能被锁在外面，没有任何办法通过 API 修复。

基于 manifest 的策略没有这个问题。如果一个坏策略挡住了不该挡的东西，你在磁盘上改那个文件，API server 就会捡起改动。不存在循环依赖，因为恢复路径不经过 API。

这意味着你可以写一条基于 manifest 的策略，来阻止你的关键 API 准入策略被删除。对于管理共享集群的平台团队，这是显著的改善。你现在可以保证基线安全策略不会被集群管理员移除——无论是有意的还是手滑。

实际长这样。这条策略阻止对携带 `platform.example.com/protected: "true"` 标签的准入资源的任何修改或删除：

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: "protect-policies.static.k8s.io"
  annotations:
    kubernetes.io/description: "Prevent modification or deletion of protected admission resources"
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups: ["admissionregistration.k8s.io"]
      apiVersions: ["*"]
      operations: ["DELETE", "UPDATE"]
      resources:
      - "validatingadmissionpolicies"
      - "validatingadmissionpolicybindings"
      - "validatingwebhookconfigurations"
      - "mutatingwebhookconfigurations"
  validations:
  - expression: >-
      !has(oldObject.metadata.labels) ||
      !('platform.example.com/protected' in oldObject.metadata.labels) ||
      oldObject.metadata.labels['platform.example.com/protected'] != 'true'
    message: "Protected admission resources cannot be modified or deleted"
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "protect-policies-binding.static.k8s.io"
  annotations:
    kubernetes.io/description: "Bind protect-policies policy to all admission resources"
spec:
  policyName: "protect-policies.static.k8s.io"
  validationActions:
  - Deny
```

有了它，任何打了 `platform.example.com/protected: "true"` 标签的基于 API 的准入策略或 webhook 配置都不会被篡改。保护本身住在磁盘上，无法通过 API 移除。

> 💡 **译注**：注意这条策略的表达式是「反向」写的——它判定的是 `oldObject` 有没有保护标签，而不是 `newObject`。因为 `DELETE` 请求里根本不存在 `newObject`，只有 `oldObject`；对 `UPDATE` 而言，判断的也是改动前是否受保护，这样攻击者无法先摘掉标签再删除。

## 几个需要知道的点

基于 manifest 的配置是刻意做成自包含的。它们不能引用 API 资源，这意味着策略没有 `paramKind`，admission webhook 不引用 Service（只能是 URL），而 binding 只能引用同一份 manifest 集合里的策略。这些限制存在的原因是：配置必须在没有任何集群状态的情况下工作，包括在 etcd 可用之前的启动阶段。

如果你跑多个 API server 实例，每个实例独立加载自己的 manifest 文件。内置没有跨服务器同步。这与其他基于文件的 API server 配置（比如加密静态数据）是同一个模型。该特性启用后，Kubernetes 会在相关指标上以一个标签的形式暴露配置 hash，方便你发现漂移。

文件在运行期被 watch，所以更新策略不需要重启 API server。如果你更新了 manifest 文件，API server 会校验新配置并以原子方式换入。如果校验失败，它会保留上一份可用的配置并记录错误。这意味着你可以用标准配置管理工具（Ansible、Puppet，甚至挂载的 ConfigMap）把策略变更推广到整个集群舰队，而不用让 API server 停机。

启动时的首次加载更严格：任何一个 manifest 非法，API server 就不会启动。这是有意的。在启动阶段，快速失败比在没有预期策略的情况下运行更安全。

## 试一试

在 Kubernetes v1.36 中试用：

1. 为每个 kube-apiserver 启用 [`ManifestBasedAdmissionControlConfig`](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#ManifestBasedAdmissionControlConfig) 特性门控。
2. 创建一个目录，放入你的静态 manifest 文件。如果你需要把它挂载进运行 API server 的那个 Pod，也一并做了。只读就行。
3. 在你的 [`AdmissionConfiguration`](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/) 中把 `staticManifestsDir` 配成该目录路径。
4. 用 `--admission-control-config-file` 指向你的 `AdmissionConfiguration` 文件启动 API server。

完整文档在 [Manifest-Based Admission Control](https://kubernetes.io/docs/reference/access-authn-authz/manifest-admission-control/)，进展可以关注 [KEP-5793](https://kep.k8s.io/5793)。

我们很想听你的反馈。到 Kubernetes Slack 的 [#sig-api-machinery](https://kubernetes.slack.com/archives/C0EG7JC6T) 频道找我们（邀请见 <https://slack.k8s.io/>）。

## 如何参与

如果你有兴趣为这项特性或其他 SIG API Machinery 项目做贡献，来 Kubernetes Slack 的 [#sig-api-machinery](https://kubernetes.slack.com/archives/C0EG7JC6T) 找我们。也欢迎参加 [SIG API Machinery 会议](https://github.com/kubernetes/community/blob/master/sig-api-machinery/README.md#meetings)，每两周的周三举行。

---

## 总结

- **它解决的是「策略比集群晚到」的问题**：把 webhook 与 CEL 策略变成启动前加载的磁盘文件，bootstrap、备份恢复、etcd 重建这些场景下的策略空窗被彻底消掉。
- **真正的杀手能力是自保护**：manifest 策略能作用于 `admissionregistration.k8s.io` 下的配置类型，因为它的恢复路径是改文件而不是调 API，不会出现「坏 webhook 锁死自己」的死循环。
- **`.static.k8s.io` 后缀不是装饰**：它是判断准入决策来源的锚点，在指标与审计日志里能直接区分磁盘策略与 API 策略。
- **两套失败策略要分清**：启动时任一 manifest 非法就拒绝启动（fail fast），运行期校验失败则保留上一份可用配置（keep last good）——前者保安全，后者保可用。
- **自包含是硬约束，不是疏漏**：没有 `paramKind`、webhook 仅 URL、binding 只能同集合内互引，都是为了让配置在 etcd 不可用时依然可求值。
- **多实例不同步**：每个 kube-apiserver 各自读自己的目录，用指标上的配置 hash 标签巡检漂移，别再指望服务器之间自动收敛。
