# Kubernetes 1.30：ValidatingAdmissionPolicy 正式可用

> 原文标题：Kubernetes 1.30: Validating Admission Policy Is Generally Available
> 原文链接：https://kubernetes.io/blog/2024/04/24/validating-admission-policy-ga/
> 发布日期：2024-04-24
> 原文作者：Jiahui Feng (Google)

---

## 核心要点

- **ValidatingAdmissionPolicy（VAP）随 Kubernetes 1.30 正式可用（GA）**，用声明式的 CEL 表达式替代一部分 validating admission webhook。
- 策略与绑定分离：`ValidatingAdmissionPolicy` 写规则，`ValidatingAdmissionPolicyBinding` 决定作用范围与动作（`Warn` / `Deny`）。
- API server 会**用被匹配的类型做类型检查**，字段名拼错（如 `Privileged` 应为 `privileged`）会以 `status.typeChecking.expressionWarnings` 直接报出。
- 仅产生 warning 时会**评估全部表达式**；一旦动作是 `Deny`，则在第一个导致拒绝的表达式处**停止评估**。
- 自 1.28 起可用变量组合（`variables`）把重复子表达式抽出来，配合 CEL 可选类型（`c.?securityContext`）简化「先判存在再取值」的啰嗦写法。
- 策略不是独立进程，**没有自己的 metrics**；改用 API server 的 `apiserver_validating_admission_policy_check_*` 指标做监控，这些指标目前仍是 Alpha。

## 导读

这篇文章回答的问题是：能不能不写 webhook、不部署一个独立服务，就把准入校验做掉？答案是能，而且 1.30 已经 GA。作者用一个真实的 webhook（强制 `runAsNonRoot`、`readOnlyRootFilesystem` 等安全上下文）逐行改写成 VAP，过程中演示了类型检查如何当场抓出字段名大小写错误、`Warn` 与 `Deny` 两种动作的差异、变量组合与可选类型如何把策略变干净，最后给出用 PromQL 监控策略执行耗时与频次的方法。

---

我代表 Kubernetes 项目宣布，作为 Kubernetes 1.30 发布的一部分，**ValidatingAdmissionPolicy 已达到正式可用（general availability）**。如果你还没有读过关于这个新的声明式方案（用于替代 validating admission webhook）的介绍，那么此前那篇关于该新特性的[文章](https://kubernetes.io/blog/2022/12/20/validating-admission-policies-alpha/)可能值得一读。如果你已经听说过 ValidatingAdmissionPolicy 并迫不及待想试一试，那现在就是最好的时机。

让我们通过替换一个简单的 webhook，来尝一尝 ValidatingAdmissionPolicy 的味道。

## 示例 admission webhook

首先，我们看一个简单 webhook 的例子。以下是一段 webhook 代码的摘录，它强制 `runAsNonRoot`、`readOnlyRootFilesystem`、`allowPrivilegeEscalation` 与 `privileged` 都取权限最小的值。

```
func verifyDeployment(deploy *appsv1.Deployment) error {
	var errs []error
	for i, c := range deploy.Spec.Template.Spec.Containers {
		if c.Name == "" {
			return fmt.Errorf("container %d has no name", i)
		}
		if c.SecurityContext == nil {
			errs = append(errs, fmt.Errorf("container %q does not have SecurityContext", c.Name))
		}
		if c.SecurityContext.RunAsNonRoot == nil || !*c.SecurityContext.RunAsNonRoot {
			errs = append(errs, fmt.Errorf("container %q must set RunAsNonRoot to true in its SecurityContext", c.Name))
		}
		if c.SecurityContext.ReadOnlyRootFilesystem == nil || !*c.SecurityContext.ReadOnlyRootFilesystem {
			errs = append(errs, fmt.Errorf("container %q must set ReadOnlyRootFilesystem to true in its SecurityContext", c.Name))
		}
		if c.SecurityContext.AllowPrivilegeEscalation != nil && *c.SecurityContext.AllowPrivilegeEscalation {
			errs = append(errs, fmt.Errorf("container %q must NOT set AllowPrivilegeEscalation to true in its SecurityContext", c.Name))
		}
		if c.SecurityContext.Privileged != nil && *c.SecurityContext.Privileged {
			errs = append(errs, fmt.Errorf("container %q must NOT set Privileged to true in its SecurityContext", c.Name))
		}
	}
	return errors.NewAggregate(errs)
}
```

可以看看[什么是 admission webhook？](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks)，或者查看这个 webhook 的[完整代码](webhook.go)，跟着本文的演练走一遍。

## 策略

现在让我们尝试用 ValidatingAdmissionPolicy 忠实地重建这套校验。

```
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: "pod-security.policy.example.com"
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments"]
  validations:
  - expression: object.spec.template.spec.containers.all(c, has(c.securityContext) && has(c.securityContext.runAsNonRoot) && c.securityContext.runAsNonRoot)
    message: 'all containers must set runAsNonRoot to true'
  - expression: object.spec.template.spec.containers.all(c, has(c.securityContext) && has(c.securityContext.readOnlyRootFilesystem) && c.securityContext.readOnlyRootFilesystem)
    message: 'all containers must set readOnlyRootFilesystem to true'
  - expression: object.spec.template.spec.containers.all(c, !has(c.securityContext) || !has(c.securityContext.allowPrivilegeEscalation) || !c.securityContext.allowPrivilegeEscalation)
    message: 'all containers must NOT set allowPrivilegeEscalation to true'
  - expression: object.spec.template.spec.containers.all(c, !has(c.securityContext) || !has(c.securityContext.Privileged) || !c.securityContext.Privileged)
    message: 'all containers must NOT set privileged to true'
```

用 `kubectl` 创建该策略。很好，目前为止没有任何抱怨。不过我们把策略对象取回来，看看它的 status。

```
kubectl get -oyaml validatingadmissionpolicies/pod-security.policy.example.com
```

```
  status:
    typeChecking:
      expressionWarnings:
      - fieldRef: spec.validations[3].expression
        warning: |
          apps/v1, Kind=Deployment: ERROR: <input>:1:76: undefined field 'Privileged'
           | object.spec.template.spec.containers.all(c, !has(c.securityContext) || !has(c.securityContext.Privileged) || !c.securityContext.Privileged)
           | ...........................................................................^
          ERROR: <input>:1:128: undefined field 'Privileged'
           | object.spec.template.spec.containers.all(c, !has(c.securityContext) || !has(c.securityContext.Privileged) || !c.securityContext.Privileged)
           | ...............................................................................................................................^
```

该策略是按其匹配的类型 `apps/v1.Deployment` 做检查的。看 `fieldRef`，问题出在第 3 个表达式（索引从 0 开始）。出问题的表达式访问了一个未定义的 `Privileged` 字段。啊，看起来是复制粘贴的错误。字段名应该是小写。

```
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: "pod-security.policy.example.com"
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments"]
  validations:
  - expression: object.spec.template.spec.containers.all(c, has(c.securityContext) && has(c.securityContext.runAsNonRoot) && c.securityContext.runAsNonRoot)
    message: 'all containers must set runAsNonRoot to true'
  - expression: object.spec.template.spec.containers.all(c, has(c.securityContext) && has(c.securityContext.readOnlyRootFilesystem) && c.securityContext.readOnlyRootFilesystem)
    message: 'all containers must set readOnlyRootFilesystem to true'
  - expression: object.spec.template.spec.containers.all(c, !has(c.securityContext) || !has(c.securityContext.allowPrivilegeEscalation) || !c.securityContext.allowPrivilegeEscalation)
    message: 'all containers must NOT set allowPrivilegeEscalation to true'
  - expression: object.spec.template.spec.containers.all(c, !has(c.securityContext) || !has(c.securityContext.privileged) || !c.securityContext.privileged)
    message: 'all containers must NOT set privileged to true'
```

再检查一次它的 status，你应该会看到所有 warning 都已清除。

> 💡 **译注**：这一步是 VAP 相对 webhook 的关键优势之一。webhook 的校验逻辑编译在二进制里，字段名写错只有真正接到请求时才会暴露，甚至可能一直静默通过；VAP 的表达式是对着 `apps/v1.Deployment` 的 OpenAPI schema 做静态类型检查的，写错的字段在创建策略对象那一刻就被指出来了。

接下来，为我们的测试创建一个 namespace。

```
kubectl create namespace policy-test
```

然后，我把策略绑定到该 namespace。但此时我把动作设为 `Warn`，这样策略会打印出[警告](https://kubernetes.io/blog/2020/09/03/warnings/)而不是拒绝请求。这在开发和自动化测试期间收集所有表达式的结果时特别有用。

```
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "pod-security.policy-binding.example.com"
spec:
  policyName: "pod-security.policy.example.com"
  validationActions: ["Warn"]
  matchResources:
    namespaceSelector:
      matchLabels:
        "kubernetes.io/metadata.name": "policy-test"
```

测试一下策略的执行效果。

```
kubectl create -n policy-test -f- <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  labels:
    app: nginx
  name: nginx
spec:
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      containers:
      - image: nginx
        name: nginx
        securityContext:
          privileged: true
          allowPrivilegeEscalation: true
EOF
```

```
Warning: Validation failed for ValidatingAdmissionPolicy 'pod-security.policy.example.com' with binding 'pod-security.policy-binding.example.com': all containers must set runAsNonRoot to true
Warning: Validation failed for ValidatingAdmissionPolicy 'pod-security.policy.example.com' with binding 'pod-security.policy-binding.example.com': all containers must set readOnlyRootFilesystem to true
Warning: Validation failed for ValidatingAdmissionPolicy 'pod-security.policy.example.com' with binding 'pod-security.policy-binding.example.com': all containers must NOT set allowPrivilegeEscalation to true
Warning: Validation failed for ValidatingAdmissionPolicy 'pod-security.policy.example.com' with binding 'pod-security.policy-binding.example.com': all containers must NOT set privileged to true
Error from server: error when creating "STDIN": admission webhook "webhook.example.com" denied the request: [container "nginx" must set RunAsNonRoot to true in its SecurityContext, container "nginx" must set ReadOnlyRootFilesystem to true in its SecurityContext, container "nginx" must NOT set AllowPrivilegeEscalation to true in its SecurityContext, container "nginx" must NOT set Privileged to true in its SecurityContext]
```

看起来不错！策略和 webhook 给出了等价的结果。

再试几个其他用例，当我们对策略有信心之后，也许该做些清理了。

- 对每个表达式，我们都重复访问 `object.spec.template.spec.containers` 以及每个 `securityContext`；
- 有一种「先检查字段是否存在，再访问它」的模式，看起来有点啰嗦。

幸运的是，自 Kubernetes 1.28 起，这两个问题都有了新的解法。变量组合（Variable Composition）让我们可以把重复的子表达式提取成独立变量。Kubernetes 启用了 CEL 的[可选类型库](https://github.com/google/cel-spec/wiki/proposal-246)，它非常适合处理那些——你猜对了——可选的字段。

把这两个特性放在一起考虑，我们把策略稍作重构。

```
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: "pod-security.policy.example.com"
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments"]
  variables:
  - name: containers
    expression: object.spec.template.spec.containers
  - name: securityContexts
    expression: 'variables.containers.map(c, c.?securityContext)'
  validations:
  - expression: variables.securityContexts.all(c, c.?runAsNonRoot == optional.of(true))
    message: 'all containers must set runAsNonRoot to true'
  - expression: variables.securityContexts.all(c, c.?readOnlyRootFilesystem == optional.of(true))
    message: 'all containers must set readOnlyRootFilesystem to true'
  - expression: variables.securityContexts.all(c, c.?allowPrivilegeEscalation != optional.of(true))
    message: 'all containers must NOT set allowPrivilegeEscalation to true'
  - expression: variables.securityContexts.all(c, c.?privileged != optional.of(true))
    message: 'all containers must NOT set privileged to true'
```

现在策略干净、可读多了。更新策略，你应该会看到它的行为与之前完全一致。

现在把策略绑定的动作从警告改为真正拒绝未通过校验的请求。

```
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "pod-security.policy-binding.example.com"
spec:
  policyName: "pod-security.policy.example.com"
  validationActions: ["Deny"]
  matchResources:
    namespaceSelector:
      matchLabels:
        "kubernetes.io/metadata.name": "policy-test"
```

最后，移除 webhook。现在结果应该只包含来自该策略的消息。

```
kubectl create -n policy-test -f- <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  labels:
    app: nginx
  name: nginx
spec:
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      containers:
      - image: nginx
        name: nginx
        securityContext:
          privileged: true
          allowPrivilegeEscalation: true
EOF
```

```
The deployments "nginx" is invalid: : ValidatingAdmissionPolicy 'pod-security.policy.example.com' with binding 'pod-security.policy-binding.example.com' denied request: all containers must set runAsNonRoot to true
```

请注意，按设计，策略会在第一个导致请求被拒绝的表达式处停止评估。这与表达式只产生警告时的情况不同。

下图示意一个请求进来后策略与绑定的协作路径，以及两种动作在评估行为上的差异：

![请求先按 policy 的 matchConstraints 与 binding 的 matchResources 双重筛选；动作是 Warn 时所有表达式都会评估并汇总警告，动作是 Deny 时命中第一条失败表达式即终止。](/images/posts/kubernetes/578-validating-admission-policy-ga/01-request-path.svg)

## 设置监控

与 webhook 不同，策略不是一个能暴露自身指标的独立进程。取而代之，你可以使用 API server 的指标。

以下是几个常见监控任务的 PromQL 示例。

查询上面那个策略执行的 95 分位耗时。

```
histogram_quantile(0.95, sum(rate(apiserver_validating_admission_policy_check_duration_seconds_bucket{policy="pod-security.policy.example.com"}[5m])) by (le))
```

查询策略的评估速率。

```
rate(apiserver_validating_admission_policy_check_total{policy="pod-security.policy.example.com"}[5m])
```

你可以阅读[指标参考](https://kubernetes.io/docs/reference/instrumentation/metrics/)来进一步了解上述指标。ValidatingAdmissionPolicy 的指标目前处于 Alpha，随着稳定性在未来版本中提升，会有更多更好的指标出现。

---

## 总结

- **GA 的含义**：VAP 的 API（`admissionregistration.k8s.io/v1`）在 1.30 已稳定，不再需要特性门控，可以正式用来替代简单场景的 validating webhook。
- **策略与绑定必须配对**：光有 `ValidatingAdmissionPolicy` 不会拦住任何请求，还得有 `ValidatingAdmissionPolicyBinding` 指定作用范围与动作；`Warn` 适合灰度验证，`Deny` 才是真正的拦截。
- **静态类型检查是它的隐性收益**：表达式对着被匹配类型的 schema 校验，字段名、类型错误在创建策略时就以 `expressionWarnings` 暴露，不必等线上流量触发。
- **两种动作的评估语义不同**：`Warn` 会跑完所有表达式以便一次收集全部问题；`Deny` 命中第一条就停，因此错误信息一次只给一条。
- **变量与可选类型能显著降噪**：用 `variables` 抽出重复路径、用 `c.?field` 与 `optional.of(...)` 替代 `has()` 判断，策略的可读性差别很大。
- **监控要换位置**：没有独立进程就没有 `/metrics` 端点，用 API server 的 `apiserver_validating_admission_policy_check_duration_seconds` 与 `..._check_total`，且这些指标在 1.30 仍是 Alpha，指标名可能变化。
