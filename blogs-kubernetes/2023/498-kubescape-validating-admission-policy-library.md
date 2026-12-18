# Kubernetes Validating Admission Policy 实战：把 Kubescape 的合规控制搬到 CEL

> 原文标题：Kubernetes Validating Admission Policies: A Practical Example
> 原文链接：https://kubernetes.io/blog/2023/03/30/kubescape-validating-admission-policy-library/
> 发布日期：2023-03-30
> 原文作者：Craig Box (ARMO)、Ben Hirschberg (ARMO)

---

## 核心要点

- ValidatingAdmissionPolicy 在 v1.26 以 **alpha** 形式引入，用 CEL 声明式地做准入校验，不需要部署和维护 webhook 服务。
- 它解决了 webhook 的三个结构性问题：多一次网络跳跃带来的延迟、`failurePolicy` 在「降可用性」与「放弃阻断」之间的两难、以及 webhook 本身要按生产服务运维的成本。
- Kubescape 把大量控制项迁移到 CEL，产出了可直接 `kubectl apply` 的策略库 `cel-admission-library`；示例 C-0017 要求容器根文件系统只读（NSA 加固指南要求，但不受 Pod Security Standards 强制）。
- `matchConstraints` 会**自动把请求对象转换成匹配的版本**再校验，这让规则天然对未来新增的 API 版本免疫。
- 策略对象本身不生效，必须配 `ValidatingAdmissionPolicyBinding`；`paramRef` 可以把 `ControlConfiguration` 里的参数（必填 label、允许的 registry、capabilities）注入策略。
- alpha 阶段的实际限制也要认清：不能生产使用、托管 K8s 大多未默认开启、类型检查要等 1.27 的改进。

## 导读

准入控制在 Kubernetes 里一直有个尴尬：想强制执行自定义策略，就得跑一个 webhook，而 webhook 是「策略系统里唯一会挂的那个生产服务」。ValidatingAdmissionPolicy（VAP）是官方给出的折中——把校验逻辑放进 API server 进程内，用 CEL 表达。这篇文章是 VAP 最早的一批实战记录：作者来自 Kubescape 团队，他们把项目里用 Rego 写的合规控制项逐条翻译成 CEL，做成一个公开的策略库，并完整演示了从 minikube 启特性门控、装策略、写 binding、看拒绝信息，到用 `paramRef` 注入参数的全流程。它还详细解释了为什么把三条表达式合并进同一个策略对象——这是为了原子启停、避免留下合规缺口。读完之后你既能判断 VAP 是否适合替换现有的 webhook，也能直接拿这个库当模板写自己的策略。

---

准入控制是 Kubernetes 控制平面的重要组成部分，许多内部能力都依赖「在 API 对象提交给服务器时批准或修改它」。对管理员来说，能够定义「哪些对象可以进入集群」这类业务逻辑或策略，同样很有用。为了更好地支撑这个用例，[Kubernetes 在 v1.7 引入了外部准入控制](https://kubernetes.io/blog/2017/06/kubernetes-1-7-security-hardening-stateful-application-extensibility-updates/)。

除了数不清的自研内部实现之外，许多开源项目和商业方案都用用户自定义的策略来实现准入控制器，包括 [Kyverno](https://github.com/kyverno/kyverno) 和 Open Policy Agent 的 [Gatekeeper](https://github.com/open-policy-agent/gatekeeper)。

尽管基于策略的准入控制器已经有了相当程度的采用，仍有一些障碍阻碍它们被广泛使用。Webhook 基础设施必须作为一个生产级服务来维护，随之而来的一切负担都在。准入控制 webhook 的失败情形只有两个选择：要么失败关闭（fail closed），从而降低集群可用性；要么失败开放（fail open），但这就否定了该特性用于策略执行的意义。网络跳跃与求值时间使得准入控制成为延迟中相当显眼的一部分——比如在「serverless」环境里，为了响应一次网络请求而拉起 Pod 时。

## Validating Admission Policy 与 Common Expression Language

Kubernetes 1.26 版本以 alpha 形式引入了一个折中方案。[Validating Admission Policy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) 是一种声明式的、进程内的准入 webhook 替代方案。它们使用 [Common Expression Language](https://github.com/google/cel-spec)（CEL）来声明校验规则。

CEL 由 Google 为安全与策略类用例开发，其设计基于 Firebase 实时数据库的经验。它的设计使其可以被安全地嵌入应用之中，并在微秒级完成求值，对计算与内存的影响都很有限。[CRD 的校验规则](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules)在 v1.23 把 CEL 引入了 Kubernetes 生态，当时就有人指出，这门语言很适合用来做更通用的、基于准入控制的校验实现。

下图对比了两条路径的结构差异：

![准入策略的两条实现路径：webhook 是独立服务，需要一次网络往返并承担自身可用性；ValidatingAdmissionPolicy 在 API server 进程内用 CEL 求值，把「策略是否生效」与「策略服务是否健康」这两件事合并成一件。](/images/posts/kubernetes/498-kubescape-validating-admission-policy-library/01-webhook-vs-cel.svg)

## 让 CEL 跑起来 —— 一个实战例子

[Kubescape](https://github.com/kubescape/kubescape) 是一个 CNCF 项目，已经成为用户改善 Kubernetes 集群安全态势、验证合规性最流行的方式之一。它的[控制项（controls）](https://github.com/kubescape/regolibrary)——即针对 API 对象的一组组检查——是用 [Rego](https://www.openpolicyagent.org/docs/latest/policy-language/) 写的，也就是 Open Policy Agent 的策略语言。

Rego 以复杂著称，主要原因在于它是一种声明式查询语言（像 SQL）。Kubernetes 曾[考虑过](https://github.com/kubernetes/enhancements/blob/499e28/keps/sig-api-machinery/2876-crd-validation-expression-language/README.md#alternatives)采用它，但它无法提供 CEL 那样的沙箱约束。

这个项目收到的一个常见功能请求是：希望能基于 Kubescape 的检查结果和输出来实现策略。举个例子，在扫描出 Pod 中存在[指向云凭据文件的已知路径](https://hub.armosec.io/docs/c-0020)之后，用户希望有能力强制执行「这些 Pod 根本不应被准入」的策略。Kubescape 团队认为这是把现有控制项移植到 CEL、并作为准入策略应用的绝佳机会。

### 把策略拿出来看看

把大量控制项转换过来并没有花我们太久，很快就建起了一个[Validating Admission Policy 库](https://github.com/kubescape/cel-admission-library)。我们拿其中一条作为例子。

Kubescape 的[控制项 C-0017](https://hub.armosec.io/docs/c-0017) 覆盖的是「容器必须使用不可变（只读）根文件系统」这一要求。按照 [NSA Kubernetes 加固指南](https://kubernetes.io/blog/2021/10/05/nsa-cisa-kubernetes-hardening-guidance/#immutable-container-filesystems)，这是最佳实践，但目前并不是任何 [Pod 安全标准](https://kubernetes.io/docs/concepts/security/pod-security-standards/)的强制要求。

下面是我们用 CEL 实现它的方式：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicy
metadata:
  name: "kubescape-c-0017-deny-resources-with-mutable-container-filesystem"
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups:   [""]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["pods"]
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments","replicasets","daemonsets","statefulsets"]
    - apiGroups:   ["batch"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["jobs","cronjobs"]
  validations:
    - expression: "object.kind != 'Pod' || object.spec.containers.all(container, has(container.securityContext) && has(container.securityContext.readOnlyRootFilesystem) &&  container.securityContext.readOnlyRootFilesystem == true)"
      message: "Pods having containers with mutable filesystem not allowed! (see more at https://hub.armosec.io/docs/c-0017)"
    - expression: "['Deployment','ReplicaSet','DaemonSet','StatefulSet','Job'].all(kind, object.kind != kind) || object.spec.template.spec.containers.all(container, has(container.securityContext) && has(container.securityContext.readOnlyRootFilesystem) &&  container.securityContext.readOnlyRootFilesystem == true)"
      message: "Workloads having containers with mutable filesystem not allowed! (see more at https://hub.armosec.io/docs/c-0017)"
    - expression: "object.kind != 'CronJob' || object.spec.jobTemplate.spec.template.spec.containers.all(container, has(container.securityContext) && has(container.securityContext.readOnlyRootFilesystem) &&  container.securityContext.readOnlyRootFilesystem == true)"
      message: "CronJob having containers with mutable filesystem not allowed! (see more at https://hub.armosec.io/docs/c-0017)"
```

`matchConstraints` 针对三个可能的 API 组给出匹配规则：Pod 所在的 `core/v1` 组、`apps/v1` 工作负载控制器，以及 `batch/v1` 作业控制器。

#### 注意：

`matchConstraints` 会替你把 API 对象转换成匹配的版本。举例来说，如果某个 API 请求针对的是 `apps/v1beta1`，而你在 `matchConstraints` 里匹配的是 `apps/v1`，那么该请求会先从 `apps/v1beta1` 转换成 `apps/v1`，然后才做校验。这个性质很有用：它让校验规则对新增的 API 版本天然安全——否则请求方只要改用新引入的版本，就能绕过校验规则。

`validations` 包含针对对象的 CEL 规则。这里有三条不同的表达式，是为了应对 Pod 的 `spec` 可能出现在不同位置这一事实：对象根部的 *naked pod*（裸 Pod）、`template` 下的（工作负载控制器或 Job）、以及 `jobTemplate` 下的（CronJob）。

只要任何一个 `spec` 没有把 `readOnlyRootFilesystem` 设为 true，该对象就不会被准入。

#### 注意：

在最初的版本里，我们把三条表达式归并到了同一个策略对象中。这意味着它们可以被原子地启用或停用，因此不存在用户只为某个 API 组启用了策略、却忘了另外几个，从而意外留下合规缺口的可能。把它们拆成独立策略则可以让我们用上 1.27 版本带来的改进，包括类型检查。我们正在与 SIG API Machinery 讨论如何在 API 进入 `v1` 之前最好地解决这个问题。

### 在集群里使用这个 CEL 库

策略以 Kubernetes 对象的形式提供，然后通过[选择器（selector）](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/#label-selectors)绑定到特定资源上。一次请求进入准入链之后的求值顺序是这样的：

![一条 ValidatingAdmissionPolicy 的生效路径：请求先由 binding 判定是否落在它的作用范围，再按策略的 matchConstraints 转换到匹配版本，最后逐条执行 CEL 表达式；任何一条为 false 即拒绝。](/images/posts/kubernetes/498-kubescape-validating-admission-policy-library/02-vap-request-path.svg)

[Minikube](https://minikube.sigs.k8s.io/docs/) 是安装并配置测试用 Kubernetes 集群的快捷方式。要安装启用了 `ValidatingAdmissionPolicy` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)的 Kubernetes v1.26：

```
minikube start --kubernetes-version=1.26.1 --extra-config=apiserver.runtime-config=admissionregistration.k8s.io/v1alpha1  --feature-gates='ValidatingAdmissionPolicy=true'
```

在集群中安装这些策略：

```
# 安装配置 CRD
kubectl apply -f https://github.com/kubescape/cel-admission-library/releases/latest/download/policy-configuration-definition.yaml
# 安装基础配置
kubectl apply -f https://github.com/kubescape/cel-admission-library/releases/latest/download/basic-control-configuration.yaml
# 安装策略
kubectl apply -f https://github.com/kubescape/cel-admission-library/releases/latest/download/kubescape-validating-admission-policies.yaml
```

要把策略应用到对象上，需要创建一个 `ValidatingAdmissionPolicyBinding` 资源。我们把上面那个 Kubescape C-0017 控制项应用到任何带有 `policy=enforced` 标签的命名空间：

```
# 创建绑定
kubectl apply -f - <<EOT
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: c0017-binding
spec:
  policyName: kubescape-c-0017-deny-mutable-container-filesystem
  matchResources:
    namespaceSelector:
      matchLabels:
        policy: enforced
EOT

# 创建一个用于运行示例的命名空间
kubectl create namespace policy-example
kubectl label namespace policy-example 'policy=enforced'
```

现在，如果你尝试创建一个没有指定 `readOnlyRootFilesystem` 的对象，它将不会被创建。

```
# 下一行应当失败
kubectl -n policy-example run nginx --image=nginx --restart=Never
```

输出会显示我们预期的错误：

```
The pods "nginx" is invalid: : ValidatingAdmissionPolicy 'kubescape-c-0017-deny-mutable-container-filesystem' with binding 'c0017-binding' denied request: Pods having containers with mutable filesystem not allowed! (see more at https://hub.armosec.io/docs/c-0017)
```

下图展示这三类对象之间的连接关系：

![绑定是策略与参数的连接点：binding 通过 policyName 启用某条策略、通过 paramRef 注入参数，并用 matchResources.namespaceSelector 限定它作用于哪些命名空间。](/images/posts/kubernetes/498-kubescape-validating-admission-policy-library/03-policy-binding-params.svg)

### 配置

策略对象可以包含配置，配置由另一个对象提供。Kubescape 的许多控制项都需要配置：要求哪些 label、允许或拒绝哪些 capabilities、允许容器从哪些 registry 部署等等。这些控制项的默认值定义在 [ControlConfiguration 对象](https://github.com/kubescape/cel-admission-library/blob/main/configuration/basic-control-configuration.yaml)里。

要使用这个配置对象，或者使用你自己按同样格式编写的对象，在绑定对象里加上 `paramRef.name` 即可：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: c0001-binding
spec:
  policyName: kubescape-c-0001-deny-forbidden-container-registries
  paramRef:
    name: basic-control-configuration
  matchResources:
    namespaceSelector:
      matchLabels:
        policy: enforced
```

> 💡 **译注**：为什么 CEL 能把「一个 webhook 服务」变成「一段表达式」？关键在于准入校验的本质只是「读一个 JSON 对象，返回 true 或 false 加一句原因」。这类工作在进程内做和在网络另一端做，语义完全一样，差别只在工程代价：跨进程要序列化、要证书、要处理对端挂掉；进程内只剩一次函数调用。CEL 之所以能承担这个角色，是因为它被设计成**非图灵完备**——没有循环、没有 IO、求值必然终止，所以可以安全地跑在 API server 里而不怕策略把控制平面拖死。代价是表达力受限：凡是需要访问集群外部数据、或需要遍历未知长度列表做复杂聚合的策略，CEL 就写不出来。Kubescape 也明确说了，正因如此他们无法把整个库都移植过来。

## 小结

对大多数控制项来说，把它转换成 CEL 很简单。我们没法移植整个 Kubescape 库，因为有些控制项检查的是 Kubernetes 集群之外的东西，有些则需要准入请求对象里并不存在的数据。总体而言，我们很乐意把这个库贡献给 Kubernetes 社区，并会继续为 Kubescape 和 Kubernetes 用户开发它。希望它有用——无论是直接拿来用，还是作为你编写自己策略的范例。

至于 validating admission policy 这个特性本身，我们非常期待看到这个原生能力被引入 Kubernetes。我们期待看着它走向 Beta 乃至 GA，最好能在今年年底之前。需要注意的是，这个特性目前处于 Alpha，这意味着现在正是个绝佳时机，可以在 Minikube 这类环境里上手试一试、开着跑一圈。但它还不被认为达到生产可用与稳定，也不会在大多数托管 Kubernetes 环境中被启用。在底层能力稳定之前，我们不建议 Kubescape 用户在生产环境中使用这些策略。请关注[这个 KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-api-machinery/3488-cel-admission-control/README.md)，当然也关注这个博客，等待最终的发布公告。

---

## 总结

- **VAP 换掉的是 webhook 基础设施，不是策略表达能力**：它把「策略服务可用性」这个故障域从你的集群里彻底删掉，代价是只能写 CEL 写得出的规则——不能访问外部数据、不能做复杂聚合。
- **一个策略对象 = 一组表达式，一个 binding = 一次启用**：把多条表达式合并进同一个策略是为了原子启停（避免某个 API 组漏配出合规缺口）；拆开则能享受 1.27 的类型检查等改进。这两种取舍在 API 进 `v1` 前还会再调整。
- **`matchConstraints` 的版本转换是被低估的安全属性**：请求的 `apps/v1beta1` 会被转换成 `apps/v1` 再校验，所以「换个 API 版本绕过策略」这条路走不通。这是 VAP 相对某些 webhook 实现的实质优势。
- **`paramRef` 让策略可复用**：同一份 CEL 表达式配不同的 `ControlConfiguration`，就能表达「生产命名空间必须来自白名单 registry、开发命名空间随意」这类差异，不必复制策略。
- **现在别上生产**：v1.26 的 VAP 是 alpha，需要手动开特性门控和 `admissionregistration.k8s.io/v1alpha1` 运行时配置，托管 K8s 基本都没开。适合在 minikube 里验证策略逻辑，等 Beta/GA 再谈落地。
