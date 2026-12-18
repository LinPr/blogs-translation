# Kubernetes 1.30：多 Webhook 与模块化鉴权变得容易多了

> 原文标题：Kubernetes 1.30: Multi-Webhook and Modular Authorization Made Much Easier
> 原文链接：https://kubernetes.io/blog/2024/04/26/multi-webhook-and-modular-authorization-made-much-easier/
> 发布日期：2024-04-26
> 原文作者：Rita Zhang (Microsoft)、Jordan Liggitt (Google)、Nabarun Pal (VMware)、Leigh Capili (VMware)

---

## 核心要点

- Kubernetes 1.30 把**结构化鉴权配置（Structured Authorization Configuration，KEP-3221）**推进到 Beta 并默认启用，配置文件版本为 `apiserver.config.k8s.io/v1beta1`、`kind: AuthorizationConfiguration`。
- 最关键的能力是**一个 API server 里可以配多个 Webhook authorizer**（其他类型如 `Node`、`RBAC` 仍最多出现一次），每个 webhook 有独立的 `timeout`、`authorizedTTL`、`unauthorizedTTL` 和 `failurePolicy`。
- `matchConditions` 用 **CEL** 在调用 webhook 之前做预筛，最多 64 条；不匹配的请求根本不会打到 webhook，这是控制 webhook QPS 与延迟的直接手段。
- 配置文件**自动重载**：改完不必重启 kube-apiserver，解决了旧版 authorizer 链改一次就要重启的问题。
- `--authorization-config` 与 `--authorization-modes` / `--authorization-webhook-*` **互斥**，切换时必须把旧参数从 kube-apiserver 命令行里删掉。
- 1.31 预计仍是 Beta；GA 时会移除特性门控，并把配置文件版本升到 `v1`。

## 导读

这篇文章接着上一篇讲认证的文章，转向*鉴权*：决定某人能访问什么、不能访问什么。旧版 kube-apiserver 的鉴权链只能用命令行参数拼，而且整条链里只允许一个 webhook，想实现分层策略就只能在一个 webhook 内部再套 webhook。1.30 的 `AuthorizationConfiguration` 文件把这条链变成声明式数组：多个 webhook、各自的超时与失败策略、用 CEL 写的 `matchConditions` 预筛、以及不重启就生效的热加载。文中给了三个可直接抄的配置：保护 CRD 的、避免嵌套 webhook 的，以及 `kind` 集群的完整启动配置。

---

随着 Kubernetes 1.30 的发布，我们（SIG Auth）把结构化鉴权配置推进到了 Beta。

今天的文章讲的是*鉴权*：决定某人能访问什么、不能访问什么。请回看昨天的文章，了解 Kubernetes v1.30 在*认证*（弄清是谁在执行某个操作，并确认他确实是其所声称的那个人）方面有什么新东西。

## 引言

Kubernetes 持续演进，以满足系统管理员和开发者各自错综复杂的需求。保障集群安全性与完整性的一个关键方面是 API server 鉴权。直到最近，kube-apiserver 中鉴权链的配置还相当刚性，受限于一组命令行参数，并且鉴权链中只允许一个 webhook。这种做法虽然能用，却限制了集群管理员定义复杂、细粒度鉴权策略所需的灵活性。最新的结构化鉴权配置特性（[KEP-3221](https://kep.k8s.io/3221)）旨在彻底改变这一方面：它引入了一种更结构化、更通用的鉴权链配置方式，重点在于支持多个 webhook 并提供显式的控制机制。

## 为什么需要改进

集群管理员长期以来一直希望能在 API Server 的 handler 链中指定多个鉴权 webhook，并对每个 webhook 的超时、失败策略这类细节行为有控制权。这个需求源于构建分层安全策略的愿望：请求可以按特定顺序针对多组条件或规则做校验。之前的限制也让动态配置 authorizer 链变得困难，没有留下高效管理复杂鉴权场景的空间。

[结构化鉴权配置特性](https://kubernetes.io/docs/reference/access-authn-authz/authorization/#configuring-the-api-server-using-an-authorization-config-file)通过引入一种配置文件格式来配置 Kubernetes API Server 鉴权链，解决了这些限制。这种格式允许在鉴权链中指定多个 webhook（其他所有鉴权类型最多只能指定一次）。每个 webhook authorizer 都有定义明确的参数，包括超时设置、失败策略，以及用 [CEL](https://kubernetes.io/docs/reference/using-api/cel/) 规则写的调用条件——在请求被派发给 webhook 之前先做预筛，帮你避免不必要的调用。该配置还支持自动重载，确保改动能动态生效而无需重启 kube-apiserver。这个特性解决了当前的限制，也为更有效地保障和管理 Kubernetes 集群开辟了新的可能。

## 示例配置

下面是一个结构化鉴权配置的示例，以及所有字段的说明、默认值和可选值。

```
apiVersion: apiserver.config.k8s.io/v1beta1
kind: AuthorizationConfiguration
authorizers:
  - type: Webhook
    # Name used to describe the authorizer
    # This is explicitly used in monitoring machinery for metrics
    # Note:
    #   - Validation for this field is similar to how K8s labels are validated today.
    # Required, with no default
    name: webhook
    webhook:
      # The duration to cache 'authorized' responses from the webhook
      # authorizer.
      # Same as setting `--authorization-webhook-cache-authorized-ttl` flag
      # Default: 5m0s
      authorizedTTL: 30s
      # The duration to cache 'unauthorized' responses from the webhook
      # authorizer.
      # Same as setting `--authorization-webhook-cache-unauthorized-ttl` flag
      # Default: 30s
      unauthorizedTTL: 30s
      # Timeout for the webhook request
      # Maximum allowed is 30s.
      # Required, with no default.
      timeout: 3s
      # The API version of the authorization.k8s.io SubjectAccessReview to
      # send to and expect from the webhook.
      # Same as setting `--authorization-webhook-version` flag
      # Required, with no default
      # Valid values: v1beta1, v1
      subjectAccessReviewVersion: v1
      # MatchConditionSubjectAccessReviewVersion specifies the SubjectAccessReview
      # version the CEL expressions are evaluated against
      # Valid values: v1
      # Required, no default value
      matchConditionSubjectAccessReviewVersion: v1
      # Controls the authorization decision when a webhook request fails to
      # complete or returns a malformed response or errors evaluating
      # matchConditions.
      # Valid values:
      #   - NoOpinion: continue to subsequent authorizers to see if one of
      #     them allows the request
      #   - Deny: reject the request without consulting subsequent authorizers
      # Required, with no default.
      failurePolicy: Deny
      connectionInfo:
        # Controls how the webhook should communicate with the server.
        # Valid values:
        # - KubeConfigFile: use the file specified in kubeConfigFile to locate the
        #   server.
        # - InClusterConfig: use the in-cluster configuration to call the
        #   SubjectAccessReview API hosted by kube-apiserver. This mode is not
        #   allowed for kube-apiserver.
        type: KubeConfigFile
        # Path to KubeConfigFile for connection info
        # Required, if connectionInfo.Type is KubeConfigFile
        kubeConfigFile: /kube-system-authz-webhook.yaml
        # matchConditions is a list of conditions that must be met for a request to be sent to this
        # webhook. An empty list of matchConditions matches all requests.
        # There are a maximum of 64 match conditions allowed.
        #
        # The exact matching logic is (in order):
        #   1. If at least one matchCondition evaluates to FALSE, then the webhook is skipped.
        #   2. If ALL matchConditions evaluate to TRUE, then the webhook is called.
        #   3. If at least one matchCondition evaluates to an error (but none are FALSE):
        #      - If failurePolicy=Deny, then the webhook rejects the request
        #      - If failurePolicy=NoOpinion, then the error is ignored and the webhook is skipped
      matchConditions:
      # expression represents the expression which will be evaluated by CEL. Must evaluate to bool.
      # CEL expressions have access to the contents of the SubjectAccessReview in v1 version.
      # If version specified by subjectAccessReviewVersion in the request variable is v1beta1,
      # the contents would be converted to the v1 version before evaluating the CEL expression.
      #
      # Documentation on CEL: https://kubernetes.io/docs/reference/using-api/cel/
      #
      # only send resource requests to the webhook
      - expression: has(request.resourceAttributes)
      # only intercept requests to kube-system
      - expression: request.resourceAttributes.namespace == 'kube-system'
      # don't intercept requests from kube-system service accounts
      - expression: "!('system:serviceaccounts:kube-system' in request.groups)"
  - type: Node
    name: node
  - type: RBAC
    name: rbac
  - type: Webhook
    name: in-cluster-authorizer
    webhook:
      authorizedTTL: 5m
      unauthorizedTTL: 30s
      timeout: 3s
      subjectAccessReviewVersion: v1
      failurePolicy: NoOpinion
      connectionInfo:
        type: InClusterConfig
```

下面的配置示例展示了需要「多个 webhook、各自不同设置、先后顺序与失败模式」的真实场景。

### 保护已安装的 CRD

确保 Custom Resource Definition（CRD）在集群启动时可用一直是个关键需求。要让某个 controller 去 reconcile 这些 CRD，拦路石之一就是需要为它们提供保护机制，而这可以通过多个鉴权 webhook 实现。以前做不到，因为根本没法在 Kubernetes API Server 鉴权链中指定多个鉴权 webhook。现在有了结构化鉴权配置特性，管理员可以指定多个 webhook，从而在 RBAC 力所不及的地方提供解决方案，尤其是在拒绝对某些 CRD 授予「非系统」用户权限这件事上。

假设该场景满足以下条件：

- 「受保护」的 CRD 已经安装。
- 它们只能被 `admin` 组中的用户修改。

```
apiVersion: apiserver.config.k8s.io/v1beta1
kind: AuthorizationConfiguration
authorizers:
  - type: Webhook
    name: system-crd-protector
    webhook:
      unauthorizedTTL: 30s
      timeout: 3s
      subjectAccessReviewVersion: v1
      matchConditionSubjectAccessReviewVersion: v1
      failurePolicy: Deny
      connectionInfo:
        type: KubeConfigFile
        kubeConfigFile: /files/kube-system-authz-webhook.yaml
      matchConditions:
      # only send resource requests to the webhook
      - expression: has(request.resourceAttributes)
      # only intercept requests for CRDs
      - expression: request.resourceAttributes.resource.resource = "customresourcedefinitions"
      - expression: request.resourceAttributes.resource.group = ""
      # only intercept update, patch, delete, or deletecollection requests
      - expression: request.resourceAttributes.verb in ['update', 'patch', 'delete','deletecollection']
  - type: Node
  - type: RBAC
```

### 避免不必要的嵌套 webhook

某位系统管理员希望在把请求交给 Open Policy Agent 这类框架的 webhook 之前，先对请求施加特定的校验。过去要做到这一点，就得在那个已加入鉴权链的 webhook 内部再跑嵌套 webhook。结构化鉴权配置特性简化了这个过程，它提供一个结构化的 API，以便在需要时选择性地触发额外的 webhook。它还让管理员能为每个 webhook 设置不同的失败策略，从而保证响应更一致、更可预测。

```
apiVersion: apiserver.config.k8s.io/v1beta1
kind: AuthorizationConfiguration
authorizers:
  - type: Webhook
    name: system-crd-protector
    webhook:
      unauthorizedTTL: 30s
      timeout: 3s
      subjectAccessReviewVersion: v1
      matchConditionSubjectAccessReviewVersion: v1
      failurePolicy: Deny
      connectionInfo:
        type: KubeConfigFile
        kubeConfigFile: /files/kube-system-authz-webhook.yaml
      matchConditions:
      # only send resource requests to the webhook
      - expression: has(request.resourceAttributes)
      # only intercept requests for CRDs
      - expression: request.resourceAttributes.resource.resource = "customresourcedefinitions"
      - expression: request.resourceAttributes.resource.group = ""
      # only intercept update, patch, delete, or deletecollection requests
      - expression: request.resourceAttributes.verb in ['update', 'patch', 'delete','deletecollection']
  - type: Node
  - type: RBAC
  - name: opa
    type: Webhook
    webhook:
      unauthorizedTTL: 30s
      timeout: 3s
      subjectAccessReviewVersion: v1
      matchConditionSubjectAccessReviewVersion: v1
      failurePolicy: Deny
      connectionInfo:
        type: KubeConfigFile
        kubeConfigFile: /files/opa-default-authz-webhook.yaml
      matchConditions:
      # only send resource requests to the webhook
      - expression: has(request.resourceAttributes)
      # only intercept requests to default namespace
      - expression: request.resourceAttributes.namespace == 'default'
      # don't intercept requests from default service accounts
      - expression: "!('system:serviceaccounts:default' in request.groups)"
```

上面两个例子都是同一个模式：链路按 `authorizers` 数组的先后顺序逐个询问，谁先给出 Allow 就放行，谁给出 Deny 就拒绝，都给不出意见才落到下一个。

![结构化鉴权配置的执行顺序：每个 webhook 先用 CEL 的 matchConditions 预筛，命中后才发出 SubjectAccessReview；多个 webhook 与内置的 Node、RBAC 按数组顺序串成一条链。](/images/posts/kubernetes/580-multi-webhook-and-modular-authorization-made-much-easier/01-authz-chain.svg)

> 💡 **译注**：`matchConditions` 是这套设计里最有实际价值的字段。webhook 鉴权失败最常见的生产事故不是策略写错，而是 webhook 服务变慢或被限流——API server 的每个请求都要同步等它返回 SubjectAccessReview。把「只拦 CRD 的写操作」「只拦 default 命名空间」这类条件写成 CEL，等于把绝大部分流量在本地就滤掉，webhook 的 QPS 和 p99 延迟都能降一到两个数量级，而且不匹配时不会产生任何网络调用。

## 下一步

从 Kubernetes 1.30 起，该特性处于 Beta 并默认启用。对于 Kubernetes v1.31，我们预期该特性仍停留在 Beta，以便从用户那里收集更多反馈。一旦可以 GA，特性门控将被移除，配置文件版本会升到 v1。

在 [structured authorization configuration](https://kubernetes.io/docs/reference/access-authn-authz/authorization/#configuring-the-api-server-using-an-authorization-config-file) 的 Kubernetes 文档页面可以了解更多。也可以跟踪 [KEP-3221](https://kep.k8s.io/3221) 来了解后续 Kubernetes 版本中的进展。

## 行动号召

在这篇文章中，我们介绍了结构化鉴权配置特性在 Kubernetes v1.30 中带来的好处，以及几个面向真实场景的示例配置。要使用该特性，你必须用 `--authorization-config` 命令行参数指定鉴权配置的路径。从 Kubernetes 1.30 起，该特性处于 Beta 并默认启用。如果你想继续用命令行参数而不是配置文件，它们会照原样继续工作。同时指定 `--authorization-config` 和 `--authorization-modes` / `--authorization-webhook-*` 是不行的，你需要把旧参数从 kube-apiserver 命令中删掉。

下面的 kind 集群配置会在 API server 上设置该命令行参数，从 files 目录下的 `authorization_config.yaml` 文件加载 AuthorizationConfiguration。所需的 kubeconfig 与证书文件也可以放进 files 目录。

```
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
featureGates:
  StructuredAuthorizationConfiguration: true  # enabled by default in v1.30
kubeadmConfigPatches:
  - |
    kind: ClusterConfiguration
    metadata:
      name: config
    apiServer:
      extraArgs:
        authorization-config: "/files/authorization_config.yaml"
      extraVolumes:
      - name: files
        hostPath: "/files"
        mountPath: "/files"
        readOnly: true
nodes:
- role: control-plane
  extraMounts:
  - hostPath: files
    containerPath: /files
```

我们很希望听到你对这个特性的反馈。特别是，我们希望听到 Kubernetes 集群管理员和鉴权 webhook 实现者的反馈，因为他们正在用这个新 API 构建集成。请在 Kubernetes Slack 的 [#sig-auth-authorizers-dev](https://kubernetes.slack.com/archives/C05EZFX1Z2L) 频道联系我们。

## 如何参与

如果你有兴趣帮助开发该特性、分享反馈，或参与其他正在进行的 SIG Auth 项目，请在 Kubernetes Slack 的 [#sig-auth](https://kubernetes.slack.com/archives/C0EN96KUY) 频道联系我们。

也欢迎参加每两周一次的 [SIG Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md#meetings)，会议在每个隔周的周三举行。

## 致谢

该特性由来自多家公司的贡献者推动。我们要向每一位投入时间与精力让这件事成为可能的人致以衷心的感谢。

---

## 总结

- **配置文件取代参数拼装**：鉴权链现在是一个 `authorizers` 数组，顺序即优先级；只有 Webhook 类型可以出现多次，`Node`、`RBAC` 各最多一次。
- **每个 webhook 独立治理**：`timeout`（上限 30s）、`authorizedTTL` / `unauthorizedTTL`（缓存判定结果）、`failurePolicy`（`Deny` 或 `NoOpinion`）都按 webhook 单独设置，不再是一条链路一套全局策略。
- **`matchConditions` 是性能与稳定性的闸门**：最多 64 条 CEL，任一为 false 就跳过该 webhook；表达式本身报错时按 `failurePolicy` 决定是拒绝还是忽略。
- **CRD 保护与去嵌套是两个典型收益**：前者让 RBAC 覆盖不到的「禁止非系统用户改 CRD」得以实现，后者把过去塞在一个 webhook 里的分层校验拆成链上多个节点。
- **迁移是硬切换**：`--authorization-config` 与 `--authorization-modes` / `--authorization-webhook-*` 不能共存，必须删掉旧参数；`kind` 集群可用示例里的 `extraArgs` + `extraVolumes` 挂载配置文件来试。
- **热加载是运维层面的关键差别**：改完配置不需要重启 kube-apiserver，这正是旧参数方案最让人难受的地方。
