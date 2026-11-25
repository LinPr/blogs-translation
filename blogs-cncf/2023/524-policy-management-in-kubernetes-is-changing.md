# Kubernetes 的策略管理正在改变

> 原文标题：Policy management in Kubernetes is changing
> 原文链接：https://www.cncf.io/blog/2023/09/14/policy-management-in-kubernetes-is-changing/
> 发布日期：2023-09-14
> 原文作者：Emin Alemdar

---

## 核心要点

- Validating Admission Policy 在 Kubernetes 1.26 进入 alpha、1.28 进入 beta（`admissionregistration.k8s.io/v1beta1`），把策略从第三方 webhook 变成 Kubernetes API 里的原生对象。
- 规则用 CEL（Common Expression Language）表达，在 API Server 进程内求值，不再需要每次请求都往集群里的某个 webhook Pod 发一次网络调用。
- 一条完整策略要两份资源：`ValidatingAdmissionPolicy` 定义规则与校验动作，`ValidatingAdmissionPolicyBinding` 决定这条策略绑到哪些资源、哪些命名空间。
- 演示效果：在打了 `environment: demo` 标签的命名空间里创建 `replicas: 6` 的 Deployment 会被直接 Deny，改回 5 即创建成功。
- 它只覆盖 Validating，不覆盖 Mutating，所以 Kyverno、OPA Gatekeeper 这类还要改写对象的工具不会被完全替代，但必须向这套原生机制靠拢。
- 该特性默认关闭，需要手动开启 `ValidatingAdmissionPolicy` feature gate 并启用对应 API 版本。

## 导读

Kubernetes 的准入控制一直是第三方策略引擎的地盘：Kyverno、OPA Gatekeeper、Datree 都靠 Mutating/Validating webhook 实现，代价是每个写请求多一跳网络调用、每家一套策略格式、以及 webhook 自身不可用时的失败策略问题。1.26 引入的 Validating Admission Policy 换了个思路——策略本身就是集群里的 API 对象，规则用 CEL 写，校验在 API Server 进程内完成。这篇来自 CNCF Ambassador 的文章先用一段原理讲清写请求的完整链路，再给出一个可复现的 demo：限制某个命名空间里 Deployment 的副本数。读完之后你会知道这套机制能替掉哪些东西、又替不掉哪些。

---

Kubernetes API Server 是 Kubernetes 控制面的核心组件之一。它对外暴露 Kubernetes API，扮演控制面前端的角色。当用户或某个进程与 Kubernetes 交互时，API Server 负责处理这些请求，同时还会校验并配置 `deployment`、`namespace` 之类的 Kubernetes API 对象——当然，是在 Kubernetes Admission Controller 的帮助下完成的。那么，什么是 Admission Controller？

按照 Kubernetes 官方文档的解释，Admission Controller 是一段在对象持久化**之前**、但在请求完成认证与鉴权**之后**拦截 Kubernetes API Server 请求的代码。Admission Controller 分两类：Mutating 与 Validating。有些控制器两者兼具，但一般来说，控制器要么修改请求（mutating，即改写对象），要么顾名思义地校验请求（validating）。

为了讲得更清楚，我先概括一下它整体是如何工作的。假设你有一个 YAML 文件，里面定义了某些 Kubernetes 对象，比如一个 deployment 或一个 pod，你想把它应用到集群上。当你把这个请求发给 API Server 时，它首先检查你是否有创建该对象所需的权限。随后请求被转交给 Mutating Admission Controller。这些控制器可能根据集群中的配置修改对象的定义。之后，如果定义通过了 schema 校验，请求会被继续转交给 Validating Admission Controller。如果一切正确，资源就会被创建，对象的详细信息被写入 etcd。

下图示意一次写请求穿过 API Server 的准入链路：

{{< figure src="/images/posts/cncf/524-policy-management-in-kubernetes-is-changing/01-admission-chain.svg"
    caption="认证鉴权通过后，请求先被 Mutating 控制器改写、再被 Validating 控制器校验，两者都放行后对象才写入 etcd。" >}}

像 [Kyverno](https://kyverno.io/)、[OPA Gatekeeper](https://open-policy-agent.github.io/gatekeeper/website/) 和 [Datree](https://www.datree.io/) 这样的第三方策略引擎工具，就是通过 Mutating 与 Validating Admission Webhook 来管理策略的。比如 Kyverno 以 Dynamic Admission Controller 的形式运行在集群内部，它接收来自 Kubernetes API Server 的 Mutating 与 Validating webhook 请求，套用匹配的策略，返回的结果要么强制执行准入策略，要么拒绝请求。OPA Gatekeeper 也类似：它是一个 Validating 与 Mutating webhook，强制执行由 [Open Policy Agent](https://www.openpolicyagent.org/) 求值的策略。但这些工具都有各自定义策略的格式，彼此之间当然存在差异。例如 OPA 使用一种叫 Rego 的语言，因为它是一门不同的语言、存在学习曲线，有些人一开始会觉得写策略甚至读懂策略都很困难。

不过在 Kubernetes 1.26 中，**Kubernetes [Validating Admission Policies](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/)** 的首个 alpha 版本已经可用。到了 Kubernetes 1.28，它已进入 beta 阶段。这个特性把声明式策略管理的标准化带进了 Kubernetes API，也就是说，我们可以用 Kubernetes 原生的方式来管理和定义策略。Validating Admission Policy 使用 [Common Expression Language](https://github.com/google/cel-spec)（CEL）定义策略规则，并允许我们写出可参数化、可限定作用范围的策略。构建、安装和维护第三方 webhook 可能相当复杂，而这个新特性会彻底去掉「调用远程 webhook」这一需求，让我们可以把策略作为 API 内置流程的一部分、用 CEL 表达式在集群内部管理。

那这是不是意味着第三方工具的终结？就我个人而言，答案是否定的；我相信 OPA Gatekeeper 和 Kyverno 这类工具会调整自己的方式去适配这套新思路。但如果它们不这么做，我认为这些工具会遇上麻烦——因为如果 Kubernetes API 已经原生提供了策略管理，大多数 Kubernetes 用户不会愿意再额外去维护另一套工具。*当然，这只是我的个人观点。*

# 我们来看看 Kubernetes Validating Admission Policies 的实际表现！

在进入 demo 之前，我得提醒你：这个特性在 Kubernetes API 中并非默认启用，你需要开启对应的 `ValidatingAdmissionPolicy` feature gate。根据你所用的 Kubernetes 版本，还需要在 API 中启用 **admissionregistration.k8s.io/v1alpha1** 或 **admissionregistration.k8s.io/v1beta1**。在这个 demo 中，我使用的是一个 1.27 版本的 Kubernetes 集群，Validating Admission Policy 资源用的是 `v1alpha1` API 版本。

要写出这些策略，我们需要两个资源。第一个是策略本身，用来定义某个资源上的实际规则以及校验动作；第二个是 binding 资源，把实际的策略绑定到例如某个命名空间上。

我会用一个简单的示例策略：为某个带标签的命名空间里的 deployment 对象定义一条副本数上限规则。先创建一个简单的 namespace 资源。

```
apiVersion: v1
kind: Namespace
metadata:
  labels:
    environment: demo
  name: demo
```

这里当然没什么特别之处，我用 `kubectl apply` 创建这个命名空间。接下来定义策略：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicy
metadata:
  name: "demo-policy"
spec:
  matchConstraints:
    resourceRules:
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments"]
  validations:
    - expression: "object.spec.replicas <= 5"
      message: "You can not have more than 5 replicas in the demo namespace for deployments"
```

这条策略会检查 deployment 资源，跟踪 create 与 update 两类操作，并要求这些 deployment 的副本数不超过 5。但我还需要一个 Policy Binding 资源：

```
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "demo-binding"
spec:
  policyName: "demo-policy"
  validationActions: [Deny]
  matchResources:
    namespaceSelector:
      matchLabels:
        environment: demo
```

从 binding 资源可以看出，这条策略会被强制应用到带有 `environment = demo` 标签的命名空间中的 deployment 资源上。我们用 `kubectl apply` 创建这些资源。

现在是时候测试这条新策略了。我用一个简单的 deployment 定义：

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: demo-app
  labels:
    app: nginx
spec:
  replicas: 6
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
```

这个 deployment 对象我不会再定义 Service 或其他任何特定内容。应用它：

```
kubectl apply -f deployment.yaml -n demo
```

如预期那样，我没能创建这个 deployment 对象。策略生效了，下面是错误信息：

```
The deployments "demo-app" is invalid: : ValidatingAdmissionPolicy
'demo-policy' with binding 'demo-binding' denied request: 
You can not create more than 5 replicas in the demo namespace for deployments
```

当然，就这个 demo 的目的而言，这是成功的结果。如果我把 `spec.replicas` 改成 5，deployment 就能成功创建。

> 💡 **译注**：为什么这个变化值得关注？差别不在「能不能校验」，而在**校验发生在哪里**。webhook 方案里，每个写请求都要序列化一份 AdmissionReview 发给集群里的另一个 Pod，再等它返回——这既增加了请求延迟，也引入了一个新的可用性依赖：webhook 挂了，要么整个集群写不进去（`failurePolicy: Fail`），要么策略形同虚设（`Ignore`）。把这层逻辑搬进 API Server 进程内部，等于把「外部依赖」变成了「API 的一个字段」，策略的加载、版本化、审计都跟着 API 对象一起走。代价是 CEL 只能安全地求值纯表达式、做不了 Mutating 那样的对象改写，也不能跑任意代码——这正是它和 Kyverno 的边界所在。

下图对比两种策略执行位置：

{{< figure src="/images/posts/cncf/524-policy-management-in-kubernetes-is-changing/02-webhook-vs-cel.svg"
    caption="第三方 webhook 把校验放到集群里的独立 Pod，每个请求多一跳；内置 Validating Admission Policy 用 CEL 在 API Server 进程内求值，代价是只支持 Validating。" >}}

从我在本文中展示的示例可以看出，Validating Admission Policy 极大简化了在 Kubernetes 中编写、强制执行和使用策略的过程，不再需要第三方工具。它同时也非常灵活：借助 CEL 表达式，你可以为多种操作、多条校验规则编写定义良好的自定义策略。你当然可以添加更多校验规则来扩展这些策略，也可以使用不同的校验动作（validation action）。我真心相信，这将成为 Kubernetes 中策略管理的事实标准。

这个特性目前在 Kubernetes 1.28 处于 beta 阶段，所以你可以开启 feature gate 自行试用。而我相信，当它默认启用、或者进入 stable 之后，这个特性会变得非常顺手。

---

## 总结

- **它替代的是「执行位置」，不是「策略语言生态」**：CEL 把校验搬进 API Server，省掉 webhook 那一跳；但 Mutating、跨资源查询、外部数据源（如镜像签名、云 API）这些能力 CEL 仍然做不了。
- **策略必须成对部署**：`ValidatingAdmissionPolicy` 只声明规则，没有 binding 就完全不生效；binding 里的 `validationActions`（`Deny` / `Warn` / `Audit`）决定了违规时是拒绝、只警告还是只记审计，这一点比 webhook 的二元开关更细。
- **`matchConstraints` 和 `matchResources` 是两层过滤**：前者限定「管哪些 API 资源与操作」，后者限定「管哪些命名空间/对象」，两者的交集才是最终生效范围，配错任一层都容易得到「策略静默不生效」的结果。
- **先在 `Audit` 模式下跑**：把 `validationActions` 设成 `Audit` 或 `Warn` 可以让现有工作负载不被拦截，同时观察审计日志里有多少对象会违规，再切到 `Deny`。
- **迁移节奏要看清版本**：1.26 是 `v1alpha1`、1.28 是 `v1beta1`，API 版本与 feature gate 都要显式打开，集群升级时这两处都是容易漏的检查点。
- 一句话概括：**准入控制正从「集群里多装一个组件」变成「集群 API 里多写一条表达式」**，运维面缩小了，但策略能力的上限也随之被 CEL 的表达能力框住。
