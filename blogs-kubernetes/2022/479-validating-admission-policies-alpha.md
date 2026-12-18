# Kubernetes 1.26：引入验证型准入策略

> 原文标题：Kubernetes 1.26: Introducing Validating Admission Policies
> 原文链接：https://kubernetes.io/blog/2022/12/20/validating-admission-policies-alpha/
> 发布日期：2022-12-20
> 原文作者：Joe Betz (Google), Cici Huang (Google)

---

## 核心要点

- Kubernetes 1.26 带来验证型准入策略（Validating Admission Policy）的第一个 alpha 版本，用 CEL 表达式在 kube-apiserver 进程内做准入校验，不再需要外挂 webhook 二进制。
- CEL 早在 CRD 的 Validation rules 里就已进入 Kubernetes；这次把它的适用范围扩展到准入场景，覆盖绝大多数生产环境里的简单校验逻辑。
- 策略与作用范围解耦：`ValidatingAdmissionPolicy` 只写「校验什么」，`ValidatingAdmissionPolicyBinding` 决定「对谁生效」，同一份策略可以被多个 binding 复用。
- 通过 `paramKind` + `paramRef` 引入参数化，同一条策略能在不同环境给出不同阈值，例如 test 环境 5 副本、production 环境 1000 副本。
- 省掉的不只是一个 webhook 二进制：还省掉了它的部署、监控、升级与回滚计划，以及 webhook 超时或不可用导致整个控制面不可用的风险。

## 导读

准入 webhook 是 Kubernetes 里最常用的扩展点之一，但也是最容易被低估的运维负担：为了一个 `<=` 判断，你要构建、部署、监控一个 webhook 服务，还要祈祷它别在控制面最忙的时候超时。验证型准入策略换了一条路——把校验逻辑写成 CEL 表达式，直接嵌进 Kubernetes 资源对象里，由 kube-apiserver 在进程内求值。这篇文章讲清三件事：策略与 binding 如何分工、参数化怎么让一条策略适配多个环境、以及为什么这个改动在规模化场景下比 webhook 更安全。读完你能判断自己集群里哪些 webhook 可以换成 CEL 策略。

---

在 Kubernetes 1.26 中，验证型准入策略（validating admission policies）的第一个 alpha 版本已经可用！

验证型准入策略使用 [Common Expression Language](https://github.com/google/cel-spec)（CEL），为[验证型准入 webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks) 提供了一种声明式的、进程内的替代方案。

CEL 最初是为了 [CustomResourceDefinition 的 Validation rules](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules) 而引入 Kubernetes 的。这项增强把 CEL 在 Kubernetes 中的用途扩展到了覆盖面广得多的准入场景。

准入 webhook 的开发和运维都可能相当繁重。webhook 开发者必须实现并维护一个处理准入请求的二进制程序。此外，准入 webhook 的运维也很复杂：每个 webhook 都必须被部署、被监控，并且要有明确的升级与回滚方案。更糟的是，一旦某个 webhook 超时或变得不可用，Kubernetes 控制面就可能跟着不可用。这项增强把 CEL 表达式嵌入 Kubernetes 资源，而不是调用远程的 webhook 二进制，从而避开了准入 webhook 的大部分复杂性。

例如，要限制一个 Deployment 最多能有多少个副本，先定义一条验证策略：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicy
metadata:
  name: "demo-policy.example.com"
spec:
  matchConstraints:
    resourceRules:
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments"]
  validations:
    - expression: "object.spec.replicas <= 5"
```

`expression` 字段包含用于校验准入请求的 CEL 表达式，`matchConstraints` 声明这个 `ValidatingAdmissionPolicy` 可以校验哪些类型的请求。

接下来把策略绑定到合适的资源上：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "demo-binding-test.example.com"
spec:
  policyName: "demo-policy.example.com"
  matchResources:
    namespaceSelector:
      matchExpressions:
      - key: environment
        operator: In
        values:
        - test
```

这个 `ValidatingAdmissionPolicyBinding` 把上述策略只绑定到了 `environment` 标签值为 `test` 的命名空间。binding 一旦创建，kube-apiserver 就会开始执行这条准入策略。

为了强调这种做法比准入 webhook 简单多少，可以设想：如果这个例子改用 webhook 实现，那么仅为了执行一次 `<=` 比较，就需要开发并维护一整个二进制程序。在审查生产环境中广泛使用的各类准入 webhook 时我们发现，绝大多数 webhook 执行的都是相对简单的检查，而这些检查全都能用 CEL 轻松表达。

验证型准入策略具有很高的可配置性，策略作者可以定义出可参数化、并能按集群管理员的需要限定作用范围的策略。

![策略与绑定的分工：ValidatingAdmissionPolicy 只描述校验逻辑，ValidatingAdmissionPolicyBinding 通过 namespaceSelector 与 paramRef 决定它对哪些命名空间生效、用哪份参数；求值全部发生在 kube-apiserver 进程内。](/images/posts/kubernetes/479-validating-admission-policies-alpha/01-policy-binding.svg)

例如，上面那条准入策略可以被改造成可配置的形式：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicy
metadata:
  name: "demo-policy.example.com"
spec:
  paramKind:
    apiVersion: rules.example.com/v1 # You also need a CustomResourceDefinition for this API
    kind: ReplicaLimit
  matchConstraints:
    resourceRules:
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments"]
  validations:
    - expression: "object.spec.replicas <= params.maxReplicas"
```

这里的 `paramKind` 定义了用于配置这条策略的资源类型，`expression` 则通过 `params` 变量访问参数资源。

这样一来就能定义多个 binding，每个 binding 各自配置。例如：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "demo-binding-production.example.com"
spec:
  policyName: "demo-policy.example.com"
  paramRef:
    name: "demo-params-production.example.com"
  matchResources:
    namespaceSelector:
      matchExpressions:
      - key: environment
        operator: In
        values:
        - production
```

```
apiVersion: rules.example.com/v1 # defined via a CustomResourceDefinition
kind: ReplicaLimit
metadata:
  name: "demo-params-production.example.com"
maxReplicas: 1000
```

这一对 binding 与参数资源，把 `environment` 标签为 `production` 的命名空间里的 Deployment 限制在最多 1000 个副本。

之后你可以再换一对 binding 与参数资源，为 `test` 环境中的命名空间设置另一个上限。

希望这已经让你窥见验证型准入策略能做到什么！还有很多特性我们尚未提及。

想了解更多，请阅读 [Validating Admission Policy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/)。

我们正在努力为准入策略补充更多特性、并让这项增强更易用。试试看，把反馈发给我们，帮我们构建一个比准入 webhook 更简单的替代方案！

> 💡 **译注**：这里真正的收益点在「故障域」。webhook 是控制面之外的一个服务：kube-apiserver 发出准入请求后必须等它回包，`timeoutSeconds` 一到就按 `failurePolicy` 处理——设为 `Fail` 时 webhook 挂掉等于集群写操作全挂，设为 `Ignore` 又等于安全策略静默失效。把逻辑搬进 kube-apiserver 进程内，就消除了这个网络跳数和随之而来的超时面；再加上 CEL 表达式是纯函数、有求值成本上限，不会像 webhook 那样拖慢 apiserver。代价是表达能力受限于 CEL，需要访问外部系统或做复杂计算的校验仍然得留在 webhook 里。

## 如何参与？

如果你想参与准入策略的开发、讨论增强路线图，或者报告 bug，可以通过 [SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery) 与开发者取得联系。

---

## 总结

- 验证型准入策略把准入校验从「调用远程服务」变成「在 apiserver 内求值 CEL」，故障域随之从控制面外部收回到进程内部。
- 资源模型是两段式：`ValidatingAdmissionPolicy` 描述校验逻辑与匹配约束，`ValidatingAdmissionPolicyBinding` 负责把策略限定到具体的命名空间或资源上。
- 参数化是这套模型可复用的关键：`paramKind` 声明参数类型，`paramRef` 指向具体的参数对象，一份策略因此能服务多个环境的不同阈值。
- 1.26 里这是 alpha（`admissionregistration.k8s.io/v1alpha1`），API 与字段后续可能变化，生产环境采用前要确认目标版本的特性状态。
- 迁移判断标准很直接：只用对象自身字段做比较、不需要外部数据源的 webhook，基本都是可以删掉的候选。
