# Kyverno 1.13 发布

> 原文标题：Announcing Kyverno release 1.13!
> 原文链接：https://www.cncf.io/blog/2024/11/07/announcing-kyverno-release-1-13/
> 发布日期：2024-11-07

---

## 核心要点

- Kyverno **1.13** 包含来自 **39 位贡献者**的 **700 多项改动**，核心是三类能力：Sigstore bundle 格式的镜像签名验证、ValidatingAdmissionPolicy 的例外（PolicyException）支持、以及校验规则里的 assertion tree。
- 新增 `SigstoreBundle` 验证类型，可直接验证 GitHub Artifact Attestations 签出的 SLSA Provenance，不再需要额外的 attestor 适配。
- 当 Kyverno 策略使用 `validate.cel` 时，会自动生成 Kubernetes 原生 `ValidatingAdmissionPolicy`；1.13 起 PolicyException 里的资源会被写入生成对象的 `matchConstraints.excludeResourceRules`，例外机制对 CEL 策略同样生效。
- `generate` 规则支持 `foreach`（按 JMESPath 展开列表批量生成，含 clone 模式），并且触发资源**不再匹配规则时也会删除**已生成的下游资源。
- 两处安全加固属于破坏性变更：移除 wildcard 角色（改为绑定 system view role）、默认禁止跨命名空间创建 PolicyException（对应 **CVE-2024-48921**），升级需按官方指引操作。
- API 版本层面 PolicyException 与 CleanupPolicy 升到稳定的 **v2**；`spec.validationFailureAction` 等 4 个字段被废弃，能力下放到规则级字段，将在未来版本移除。

## 导读

这不是一篇「新版本有什么」的清单，而是一份带迁移含义的升级说明。Kyverno 1.13 一边在补能力——Sigstore bundle 验证、CEL 策略的例外、assertion tree、`foreach` 生成；一边在做减法——移除过宽的 RBAC、收紧例外的作用域、废弃策略级开关。文章末尾的 API 版本管理一节决定了你升级时要改哪些 YAML，安全加固一节决定了升级后现有策略会不会突然失效。如果你正在集群里跑 Kyverno，建议先读这两节，再回头读特性细节。

---

Kyverno 1.13 正式发布，带来 Sigstore bundle 验证、ValidatingAdmissionPolicy 的例外、新的 assertion tree、generate 增强、更强的 ValidatingAdmissionPolicy 与 PolicyException 支持，以及大量其他改进！

Kyverno 1.13 包含[来自 39 位贡献者的 700 多项改动](https://github.com/kyverno/kyverno/compare/release-1.12...v1.13.0-rc.3)！本文会重点介绍这个版本里的一些主要变化与增强。

## 主要特性

### Sigstore Bundle 验证

Kyverno 1.13 引入了对使用 [sigstore bundle 格式](https://github.com/sigstore/protobuf-specs/blob/main/protos/sigstore_bundle.proto)的容器镜像签名进行验证的支持。这让 [GitHub Artifact Attestations](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations)可以被无缝验证，使用验证类型 `SigstoreBundle`。

下面的例子验证那些包含由 GitHub Artifact Attestation 创建并签名的 SLSA Provenance 的镜像。

示例策略如下：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: sigstore-image-verification
spec:
  validationFailureAction: Enforce
  webhookTimeoutSeconds: 30
  rules:
  - match:
      any:
      - resources:
          kinds:
          - Pod
    name: sigstore-image-verification
    verifyImages:
    - imageReferences:
      - "*"
      type: SigstoreBundle
      attestations:
      - type: https://slsa.dev/provenance/v1
        attestors:
        - entries:
          - keyless:
              issuer: https://token.actions.githubusercontent.com
              subject: https://github.com/nirmata/github-signing-demo/.github/workflows/build-attested-image.yaml@refs/heads/main
              rekor:
                url: https://rekor.sigstore.dev
              additionalExtensions:
                githubWorkflowTrigger: push
                githubWorkflowName: build-attested-image
                githubWorkflowRepository: nirmata/github-signing-demo
        conditions:
        - all:
          - key: "{{ buildDefinition.buildType }}"
            operator: Equals
            value: "https://actions.github.io/buildtypes/workflow/v1"
          - key: "{{ buildDefinition.externalParameters.workflow.repository }}"
            operator: Equals
            value: "https://github.com/nirmata/github-signing-demo"
```

演示仓库见：<https://github.com/nirmata/github-signing-demo>。

> 💡 **译注**：Sigstore bundle 的价值在于「把验证所需的一切打包成一个文件」——签名、证书链、Rekor 透明日志条目都在同一个 protobuf 里。之前的 `keyless` 验证要分别去 Fulcio 取证书、去 Rekor 查条目，中间任何一环不可达或格式不一致都可能让验证失败；bundle 让验证变成对单一日志的离线核对，这也是 GitHub Artifact Attestations 能直接用 `SigstoreBundle` 类型验证的前提。

### ValidatingAdmissionPolicies 的例外

Kyverno 1.13 引入了这样的能力：当 Kyverno 策略使用 `validate.cel` 子规则、并据此自动生成 Kubernetes `ValidatingAdmissionPolicy` 时，可以同时利用 PolicyException 声明。

PolicyException 中指定的资源会被用来填充生成的 `ValidatingAdmissionPolicy` 的 `matchConstraints.excludeResourceRules` 字段，从而为这些资源创建排除项。下面的例子用一个 Kyverno ClusterPolicy、一个 PolicyException，以及最终生成的 ValidatingAdmissionPolicy 来说明这一功能。

Kyverno 策略：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: disallow-host-path
spec:
  background: false
  rules:
    - name: host-path
      match:
        any:
        - resources:
            kinds:
            - Deployment
            - StatefulSet
            operations:
            - CREATE
            - UPDATE
            namespaceSelector:
              matchExpressions:
                - key: type
                  operator: In
                  values:
                  - connector
      validate:
        failureAction: Audit
        cel:
          expressions:
            - expression: "!has(object.spec.template.spec.volumes) || object.spec.template.spec.volumes.all(volume, !has(volume.hostPath))"
              message: "HostPath volumes are forbidden. The field spec.template.spec.volumes[*].hostPath must be unset."
```

PolicyException：

```
apiVersion: kyverno.io/v2
kind: PolicyException
metadata:
  name: policy-exception
spec:
  exceptions:
  - policyName: disallow-host-path
    ruleNames:
    - host-path
  match:
    any:
    - resources:
        kinds:
        - Deployment
        names:
        - important-tool
        operations:
        - CREATE
        - UPDATE
```

生成的 ValidatingAdmissionPolicy 及其绑定如下：

```
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  labels:
    app.kubernetes.io/managed-by: kyverno
  name: disallow-host-path
  ownerReferences:
  - apiVersion: kyverno.io/v1
    kind: ClusterPolicy
    name: disallow-host-path
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups:
      - apps
      apiVersions:
      - v1
      operations:
      - CREATE
      - UPDATE
      resources:
      - deployments
      - statefulsets
    namespaceSelector:
      matchExpressions:
      - key: type
        operator: In
        values:
        - connector
    excludeResourceRules:
    - apiGroups:
      - apps
      apiVersions:
      - v1
      operations:
      - CREATE
      - UPDATE
      resourceNames:
      - important-tool
      resources:
      - deployments
  validations:
  - expression: '!has(object.spec.template.spec.volumes) || object.spec.template.spec.volumes.all(volume,
      !has(volume.hostPath))'
    message: HostPath volumes are forbidden. The field spec.template.spec.volumes[*].hostPath
      must be unset.
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  labels:
    app.kubernetes.io/managed-by: kyverno
  name: disallow-host-path-binding
  ownerReferences:
  - apiVersion: kyverno.io/v1
    kind: ClusterPolicy
    name: disallow-host-path
spec:
  policyName: disallow-host-path
  validationActions: [Audit, Warn]
```

此外，针对特定命名空间内资源的 Kyverno 策略，现在会生成一个使用 `matchConstraints.namespaceSelector` 字段的 ValidatingAdmissionPolicy，把它的执行范围限定在该命名空间。

策略片段：

```
match:
  any:
  - resources:
      kinds:
      - Deployment
      operations:
      - CREATE
      - UPDATE
      namespaces:
      - production
      - staging
```

生成的 ValidatingAdmissionPolicy：

```
matchConstraints:
  namespaceSelector:
    matchExpressions:
    - key: kubernetes.io/metadata.name
      operator: In
      values:
      - production
      - staging
  resourceRules:
  - apiGroups:
    - apps
    apiVersions:
    - v1
    operations:
    - CREATE
    - UPDATE
    resources:
    - deployments
```

{{< figure src="/images/posts/cncf/1013-announcing-kyverno-release-1-13/01-cel-vap.svg"
    caption="CEL 策略的落地路径：Kyverno 把 ClusterPolicy 里的 validate.cel 编译成原生 ValidatingAdmissionPolicy，PolicyException 则被翻译成 excludeResourceRules，两者最终由 API server 在准入阶段求值。" >}}

> 💡 **译注**：注意这条路径上 K8s API server 才是真正执行策略的一方，Kyverno 退化成「编译器 + 生命周期管理者」。好处是 CEL 策略在 API server 内原地求值，不再有一次 webhook 网络往返，也少了 webhook 不可用时的失败模式；代价是例外必须表达成 VAP 自己能理解的结构，所以要映射到 `excludeResourceRules`，而 `resourceNames` 只支持按名字排除，比 Kyverno 原生的 PolicyException 表达能力要窄一些。

### 带 Assertion Tree 的校验规则

Kyverno-JSON 让 Kyverno 策略可以在任何地方使用，甚至用于非 Kubernetes 工作负载。它引入了强大的 [assertion tree](https://kyverno.io/blog/2023/12/13/kyverno-chainsaw-exploring-the-power-of-assertion-trees/) 概念。

此前 [Kyverno CLI 已经支持 assertion tree](https://kyverno.io/docs/kyverno-cli/assertion-trees/)，现在在 1.13 版本中，assertion tree 也可以作为子类型用在校验规则里。

下面是一个策略示例，它使用 assertion tree 拒绝 Pod 使用默认 service account：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: disallow-default-sa
spec:
  validationFailureAction: Enforce
  rules:
  - match:
      any:
      - resources:
          kinds:
          - Pod
    name: disallow-default-sa
    validate:
      message: default ServiceAccount should not be used
      assert:
        object:
          spec:
            (serviceAccountName == 'default'): false
```

## 其他特性与增强

### Generate 相关变化

`foreach` 声明允许在资源声明中为子元素生成多个目标资源。每个 `foreach` 条目必须包含一个列表属性，写成不带花括号的 JMESPath 表达式，用来定义它要处理的子元素。

下面这个例子为一组 Namespace 创建 networkpolicy，这些 namespace 名存放在一个 ConfigMap 里，可以方便地动态调整。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: foreach-generate-data
spec:
  rules:
  - match:
      any:
      - resources:
          kinds:
          - ConfigMap
    name: k-kafka-address
    generate:
      generateExisting: false
      synchronize: true
      orphanDownstreamOnPolicyDelete: false
      foreach:
        - list: request.object.data.namespaces | split(@, ',')
          apiVersion: networking.k8s.io/v1
          kind: NetworkPolicy
          name: my-networkpolicy-{{element}}-{{ elementIndex }}
          namespace: '{{ element }}'
          data:
            metadata:
              labels:
                request.namespace: '{{ request.object.metadata.name }}'
                element: '{{ element }}'
                elementIndex: '{{ elementIndex }}'
            spec:
              podSelector: {}
              policyTypes:
              - Ingress
              - Egress
```

触发用的 ConfigMap 定义如下，它的 data 里包含一个 namespaces 字段，用来定义多个命名空间。

```
kind: ConfigMap
apiVersion: v1
metadata:
  name: default-deny
  namespace: default
data:
  namespaces: foreach-ns-1,foreach-ns-2
```

类似地，下面是 `foreach` 声明使用 clone 源类型的例子：它把源 Secret 克隆到一批匹配的既有命名空间里，这些命名空间名同样存放在上面的 ConfigMap 中。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: foreach-clone
spec:
  rules:
  - match:
      any:
      - resources:
          kinds:
          - ConfigMap
          namespaces:
          - default
    name: k-kafka-address
    generate:
      generateExisting: false
      synchronize: true
      foreach:
        - list: request.object.data.namespaces | split(@, ',')
          apiVersion: v1
          kind: Secret
          name: cloned-secret-{{ elementIndex }}-{{ element }}
          namespace: '{{ element }}'
          clone:
            namespace: default
            name: source-secret
```

此外，每个 `foreach` 声明都支持以下声明：Context 和 Preconditions。更多信息请参阅 [Kyverno 文档](https://kyverno.io/docs/writing-policies/generate/#foreach)。

这个版本还允许对 generate 规则的模式做更新。除了删除之外，如果触发资源被改动到不再匹配规则中的定义，同样会导致下游资源被移除。

### API 调用增强

#### 默认值

在 API server 返回错误的情况下，可以用 `apiCall.default` 为 API 调用上下文条目提供一个回退值。

下面的例子展示了如何为 context 条目添加默认值：

```
    context:
    - name: currentnamespace
      apiCall:
        urlPath: "/api/v1/namespaces/{{ request.namespace }}"
        jmesPath: metadata.name
        default: default
```

#### 自定义 Header

Kyverno 的 Service API 调用现在也支持自定义 header。这对认证或者添加其他 HTTP 请求头很有用。下面是一个在 HTTP Authorization header 里添加 token 的例子：

```
     context:
        - name: result
          apiCall:
            method: POST
            data:
              - key: foo
                value: bar
              - key: namespace
                value: "{{ `{{ request.namespace }}` }}"
            service:
              url: http://my-service.svc.cluster.local/validation
              headers:
                - key: "UserAgent"
                  value: "Kyverno Policy XYZ"
                - key: "Authorization"
                  value: "Bearer {{ MY_SECRET }}"
```

### Policy Report 增强

#### Mutate 与 Generate 规则的报告

除了 validate 与 verifyImages 规则之外，Kyverno 1.13 也支持为 generate 和 mutate（包括 mutate existing 策略）记录策略结果。容器参数 `--enableReporting` 可以用来为特定规则类型开启或关闭报告。它接受逗号分隔的取值：validate、mutate、mutateExisting、generate 和 imageVerify。详见[这里](https://main.kyverno.io/docs/installation/customization/#container-flags)。

规则决策会在 policy report 里留下一条审计结果：

```
apiVersion: wgpolicyk8s.io/v1alpha2
kind: PolicyReport
metadata:
  labels:
    app.kubernetes.io/managed-by: kyverno
  namespace: default
results:
- message: mutated Pod/good-pod in namespace default
  policy: add-labels
  result: pass
  rule: add-labels
  scored: true
  source: kyverno
scope:
  apiVersion: v1
  kind: Pod
  name: good-pod
  namespace: default
...
```

注意需要给 reports controller 授予相应权限，如果没有配置 RBAC 权限，策略准入时会返回一条警告信息。

#### 报告中的自定义数据

新增 `reportProperties` 字段，用于在 policy report 中承载自定义数据。比如下面这条 validate 规则会给 policy report 增加 operation 和 objName 两个额外条目：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: require-owner
spec:
  background: false
  rules:
  - match:
      any:
      - resources:
          kinds:
          - Namespace
    name: check-owner
    context:
    - name: objName
      variable:
        jmesPath: request.object.metadata.name
    reportProperties:
      operation: '{{ request.operation }}'
      objName: '{{ objName }}'
    validate:
      validationFailureAction: Audit
      message: The `owner` label is required for all Namespaces.
      pattern:
        metadata:
          labels:
            owner: ?*
```

你可以看到 `results.properties` 里新增了这两个自定义条目：

```
apiVersion: wgpolicyk8s.io/v1alpha2
kind: ClusterPolicyReport
metadata:
  ownerReferences:
  - apiVersion: v1
    kind: Namespace
    name: bar
results:
- message: validation rule 'check-owner' passed.
  policy: require-owner
  result: pass
  rule: check-owner
  scored: true
  source: kyverno
  properties:
    objName: bar
    operation: CREATE
scope:
  apiVersion: v1
  kind: Namespace
  name: bar
```

### GlobalContextEntries 增强

#### API 调用重试

Kyverno 的 GlobalContextEntry 提供了一套强大的机制，用来在策略中拉取外部数据。用 apiCall 从 API 取数据时，偶发的网络问题有时会让拉取失败。

为此，Kyverno 现在为 GlobalContextEntry 内的 API 调用提供了内置重试逻辑。你现在可以为 API 调用可选地指定 `retryLimit`：

```
apiVersion: kyverno.io/v2alpha1
kind: GlobalContextEntry
metadata:
  name: gctxentry-apicall-correct
spec:
  apiCall:
    urlPath: "/apis/apps/v1/namespaces/test-globalcontext-apicall-correct/deployments"
    refreshInterval: 1h
    retryLimit: 3
```

`retryLimit` 字段决定当 API 调用初次失败后 Kyverno 会重试多少次。该字段可选，默认值为 3，为临时性的网络抖动提供合理程度的韧性。

通过引入这套重试机制，Kyverno 进一步强化了可靠拉取外部数据的能力，确保即使偶尔出现连接问题，策略也能平稳工作。这项增强提升了整个 Kubernetes 策略执行框架的健壮性与可靠性。

#### 通过 CLI 注入 Global Context Entry

Kyverno CLI 现在允许用 Values 文件动态注入 global context entry。这个特性通过模拟不同场景，方便了灵活的策略测试与执行，而不需要改动集群里的 GlobalContextEntry 资源。

你现在可以在 Values 文件中同时定义 global values 和规则级 values，从而在测试时对策略求值有更强的控制。

```
apiVersion: cli.kyverno.io/v1alpha1
kind: Value
metadata:
  name: values
globalValues:
  request.operation: CREATE
policies:
  - name: gctx
    rules:
      - name: main-deployment-exists
        values:
          deploymentCount: 1
```

在这个例子里，`request.operation` 被设为全局值，而 deploymentCount 是为 gctx 策略中某条具体规则设置的。使用 Kyverno CLI 时，你可以引用这个 Values 文件，把这些 global context entry 注入到策略求值过程。

### 安全加固

Kyverno 项目致力于做到安全、可用于生产，同时保持易用。这个版本包含了一些重要变化，以进一步增强项目的安全性。

#### 移除通配符角色

此前的 Kyverno 版本包含通配符（wildcard）view 权限。这些权限在 1.13 中被移除，替换为绑定到 system view role 的 role binding。

这项改动不会影响准入控制期间的策略行为，但可能影响那些为自定义资源写了 mutate 和 generate 策略的用户，也可能影响针对自定义资源的校验规则在 policy report 里的结果上报。现在还提供了 Helm 选项，可以在不破坏既有策略的前提下升级 Kyverno，升级指引见[这里](https://main.kyverno.io/docs/installation/upgrading/#upgrading-to-kyverno-v113)。

#### 移除例外的不安全配置

在之前的版本中，policy exception 允许在所有命名空间创建。这带来一个潜在的安全问题：任何拥有创建 policy exception 权限的用户都能绕过策略，甚至可以作用于其他命名空间。详情见 [CVE-2024-48921](https://github.com/kyverno/kyverno/security/advisories/GHSA-qjvc-p88j-j9rm)。

这个版本更改了默认值，禁用了 policy exception，并且只允许在指定的命名空间中创建 exception。为了保持向后兼容，请遵循[升级指引](https://main.kyverno.io/docs/installation/upgrading/#upgrading-to-kyverno-v113)。

> 💡 **译注**：这条 CVE 的本质是「豁免权」的权限边界没对齐：PolicyException 是一个普通的命名空间级资源，创建它只需要该命名空间的 RBAC，但它能豁免的策略可能是集群级的。于是某个命名空间的管理员可以给自己开一个例外，绕过全集群的安全基线。默认关闭 + 只允许在受控命名空间创建，等于把「谁能豁免」收敛到平台团队手里；升级时如果原本依赖任意命名空间自建例外，就必须提前迁移。

### 策略违规与变更的警告

现在可以通过策略设置 `spec.emitWarning` 让准入响应里附带一条警告信息，这可以用来在准入事件中上报策略违规，也可以上报变更。

### 变量的浅层求值

Kyverno 默认会做嵌套的变量替换，这在某些情况下并不合适。以下面的 ConfigMap 为例，它用 `{{ }}` 记法定义了一段 `.hcl` 字符串内容，而 `{{ }}` 正是 Kyverno 的变量语法。这种情况下需要指示 Kyverno 不要去尝试解析 HCL 中的变量，可以通过 `{{- ... }}` 记法实现浅层（只替换一次）的变量替换。

```
apiVersion: v1
data:
  config: |-
    from_string
    {{ some hcl tempalte }}
kind: ConfigMap
metadata:
  annotations:
  labels:
    argocd.development.cpl.<removed>.co.at/app: corp-tech-ap-team-ping-ep
  name: vault-injector-config-http-echo
  namespace: corp-tech-ap-team-ping-ep
```

如果只想把规则数据替换进 HCL，而不做嵌套替换，下面的策略使用 `{{- hcl }}` 声明来实现浅层替换。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: vault-auth-backend
spec:
  validationFailureAction: Audit
  background: true
  mutateExistingOnPolicyUpdate: true
  rules:
  - name: vault-injector-config-blue-to-green-auth-backend
    context:
    - name: hcl
      variable:
        jmesPath: replace_all( '{{ request.object.data.config }}', 'from_string', 'to_string')
    match:
      any:
      - resources:
          kinds:
          - ConfigMap
          names:
          - test-*
          namespaces:
          - corp-tech-ap-team-ping-ep
    mutate:
      patchStrategicMerge:
        data:
          config: '{{- hcl }}'
      targets:
      - apiVersion: v1
        kind: ConfigMap
        name: '{{ request.object.metadata.name }}'
        namespace: '{{ request.object.metadata.namespace }}'
    name: vault-injector-config-blue-to-green-auth-backend
```

### 改进的 ArgoCD 集成

由 Kyverno 管理的 webhook 配置会在卸载时自动清理。但资源删除顺序是随机的，如果 Kyverno 在这个过程中失去了执行清理所需的 RBAC 权限，这个行为就可能失效。这个版本引入了基于 finalizer 的清理方案，确保 webhook 能被成功移除。

该特性处于 [beta 阶段](https://main.kyverno.io/docs/installation/uninstallation/#clean-up-webhooks)，未来会作为默认的清理策略。

### API 版本管理

Kyverno 1.13 在策略 CRD 上引入了新的变化：

- Policy Exceptions 与 Cleanup Policies 都升级到稳定版本（v2）。
- 若干策略级设置被废弃：
  - `spec.validationFailureAction`
  - `spec.validationFailureActionOverrides`
  - `spec.mutateExistingOnPolicyUpdate`
  - `spec.generateExisting`
- 它们被规则内部更细粒度的控制项取代：
  - `spec.rules[*].validate.failureAction`
  - `spec.rules[*].validate.failureActionOverrides`
  - `spec.rules[*].verifyImages[*].failureAction`
  - `spec.rules[*].mutate.mutateExisting`
  - `spec.rules[*].generate.generateExisting`

注意这些废弃字段会在未来的版本中移除，因此建议尽早迁移到新的设置上。

## 结论

Kyverno 1.13 有望成为一个出色的版本，包含许多新特性、增强与修复。想开始使用 Kyverno，可以看[快速入门指南](https://kyverno.io/docs/introduction/quick-start/)，或者直接进入文档的[安装](https://kyverno.io/docs/installation/methods/)章节。

想从 Kyverno 获得最大价值，也可以看看[现有的企业版方案](https://kyverno.io/support/)。

---

## 总结

- **1.13 的主线是「让 CEL 策略成为一等公民」。** 自动生成 ValidatingAdmissionPolicy、PolicyException 映射为 `excludeResourceRules`、命名空间作用域映射为 `namespaceSelector`，三件事凑齐后，用 `validate.cel` 写的策略在能力和治理方式上才和原生 webhook 策略对等。
- **generate 从「单发」变成「批量 + 有生命周期」。** `foreach` 支持数据生成与 clone 两种形态，并且触发资源失配时下游资源会被回收，减少了手动清理的负担。
- **可观测性缺口被补上。** mutate 与 generate 的结果现在也进 PolicyReport，`reportProperties` 允许携带自定义字段，排障时能直接看到「哪条规则对哪个对象做了什么」。
- **升级的两个硬门槛：RBAC 与例外作用域。** wildcard view 权限被移除，可能影响自定义资源的 mutate/generate 与上报；PolicyException 默认禁用且限定命名空间，涉及 CVE-2024-48921。两者都有官方升级指引，不能跳过。
- **API 字段迁移要提前做。** 策略级的 `validationFailureAction`、`generateExisting` 等四个字段已废弃，能力下放到规则级；PolicyException 与 CleanupPolicy 升至 v2。现在不改，下个大版本会中断。
- 一句话：1.13 是 Kyverno 与 Kubernetes 原生准入机制对齐的一次发布，能力更强，但迁移成本主要落在 RBAC 与 YAML 字段上。
