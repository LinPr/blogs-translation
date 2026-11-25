# APIServer dry-run 与 kubectl diff

> 原文标题：APIServer dry-run and kubectl diff
> 原文链接：https://kubernetes.io/blog/2019/01/14/apiserver-dry-run-and-kubectl-diff/
> 发布日期：2019-01-14

---

## 核心要点

- Kubernetes **1.13 把服务端 dry-run 与 `kubectl diff` 提升到 beta**，它们补上了声明式配置管理（configuration-as-code）里长期缺失的「服务端预演」环节。
- 原有的 `kubectl apply --dry-run` 是**纯客户端**行为：不访问 apiserver，因此没有服务端校验、不经过 admission controller，像 CustomResource 名称这类只在服务端校验的规则完全查不出来。
- 服务端 dry-run 的请求除**不写入存储**外，其余处理与真实请求一致：补默认值、走 validating 与 mutating admission 链，最后把「本该被写入」的对象返回给用户。
- 只有**所有动态 admission controller 都显式声明自己没有 dry-run 副作用**时，dry-run 请求才会被处理；因此 webhook 必须在 `admissionregistration.k8s.io/v1beta1.Webhook` 的 `sideEffects` 字段里声明这一点。
- `kubectl diff` 展示「当前 live 对象」与「新的 dry-run 对象」之间的差异，可通过 `KUBECTL_EXTERNAL_DIFF` 换成任意 diff 工具，例如 `KUBECTL_EXTERNAL_DIFF=meld kubectl diff -f some-resources.yaml`。
- 注意：`kubectl apply --server-dry-run` 在 **v1.18 已弃用**，改用 `--dry-run=server`。

## 导读

这篇是 Apply 工作组给出的功能说明：为什么声明式配置管理还差一步、这一步怎么补上的。文章先把痛点拆成两个——本地校验看不到服务端的规则，以及「对象最终长什么样」被 defaulting、mutating webhook 和合并规则悄悄改变；然后分别介绍服务端 dry-run（解决「会变成什么」）和 `kubectl diff`（解决「变了什么」）。对有 CI/CD 流水线的团队来说，这两者合起来才是「PR 里就能看到 apply 效果」的完整答案。

---

声明式配置管理（也就是 configuration-as-code）是 Kubernetes 的关键优势之一。它允许用户把集群的期望状态提交到版本库，跟踪不同版本，并通过 CI/CD 流水线改进审计与自动化。[Apply 工作组](https://groups.google.com/forum/#!forum/kubernetes-wg-apply)正在修复其中的一些缺口，并且很高兴宣布 Kubernetes 1.13 把服务端 dry-run 与 `kubectl diff` 提升到了 beta。这两个特性对 Kubernetes 的声明式模型是很大的改进。

## 挑战

为了让 Kubernetes 的声明式体验变得顺滑，还缺几块拼图，我们尝试解决了其中一些：

- 编译器和 linter 在检测代码 pull request 中的错误方面做得不错，但对 Kubernetes 配置文件缺少良好的校验手段。现有方案是运行 `kubectl apply --dry-run`，但它执行的是*本地* dry-run，不与服务端通信：它既没有服务端校验，也不经过 validating admission controller。举个例子，Custom resource 的名称只在服务端校验，所以本地 dry-run 帮不上忙。
- 由于多种原因，很难知道你的对象将被服务端如何应用：
  - Defaulting 会把某些字段设成可能出乎意料的值；
  - Mutating webhook 可能设置字段，或者覆盖/改动某些值；
  - Patch 与合并可能产生令人意外的效果，得到意料之外的对象。例如，很难预知合并之后列表会以什么顺序排列。

工作组尝试解决了这些问题。

## APIServer dry-run

实现 [APIServer dry-run](/docs/reference/using-api/api-concepts/#dry-run) 正是为了解决这两个问题：

- 它允许把发往 apiserver 的单个请求标记为「dry-run」；
- apiserver 保证 dry-run 请求不会被持久化到存储；
- 请求仍然按典型请求处理：字段被补上默认值，对象被校验，经过 validating admission 链、再经过 mutating admission 链，最后把最终对象像平常那样返回给用户，只是不被持久化。

虽然动态 admission controller 本不应对每个请求产生副作用，但只有所有 admission controller 都显式声明自己没有 dry-run 副作用时，dry-run 请求才会被处理。

{{< figure src="/images/posts/kubernetes/258-apiserver-dry-run-and-kubectl-diff/01-dry-run-path.svg"
    caption="服务端 dry-run 的请求路径：defaulting、mutating webhook 与 validating admission 全部照常执行，只在最后一步丢弃持久化。" >}}

### 如何启用

服务端 dry-run 通过 feature gate 启用。该特性在 1.13 中进入 Beta 后应当默认启用，但仍可以用 `kube-apiserver --feature-gates DryRun=true` 开启/关闭。

如果你有动态 admission controller，可能需要修改它们以：

- 当 webhook 请求中指定了 dry-run 参数时，移除所有副作用；
- 在 `admissionregistration.k8s.io/v1beta1.Webhook` 对象的 [`sideEffects`](https://v1-13.docs.kubernetes.io/docs/reference/generated/kubernetes-api/v1.13/#webhook-v1beta1-admissionregistration) 字段中声明该对象在 dry-run 时（或任何时候）都没有副作用。

### 如何使用

你可以在 kubectl 中通过 `kubectl apply --server-dry-run` 触发该特性：它会给请求打上 dryRun 标志，返回该对象被应用后的样子，或者如果会失败则返回错误。

## Kubectl diff

APIServer dry-run 很方便，因为它让你看到对象会如何被处理；但如果对象很大，很难准确识别究竟改了什么。`kubectl diff` 做的正是你想要的事：展示当前「live」对象与新的「dry-run」对象之间的差异。它让你能非常方便地只关注对象上做出的改动、服务端如何合并这些改动，以及 mutating webhook 如何影响输出。

{{< figure src="/images/posts/kubernetes/258-apiserver-dry-run-and-kubectl-diff/02-dry-run-compare.svg"
    caption="两种 dry-run 的边界：客户端 dry-run 只做本地解析，服务端 dry-run 才走完整的 defaulting 与 admission 链。" >}}

### 如何使用

`kubectl diff` 力求与 `kubectl apply` 尽可能相似：`kubectl diff -f some-resources.yaml` 会展示 yaml 文件中各资源的差异。你甚至可以通过 `KUBECTL_EXTERNAL_DIFF` 环境变量使用自己喜欢的 diff 程序，例如：

```
KUBECTL_EXTERNAL_DIFF=meld kubectl diff -f some-resources.yaml
```

## 下一步

工作组仍在努力改进其中一些方面：

- 服务端 apply（server-side apply）正尝试通过给字段添加 owner 语义来改进 apply 场景！它还将改进对 CRD 与 union 的支持！
- diff 缺少一些 `kubectl apply` 具备且可能有用的特性，例如按 label 过滤，或显示被裁剪（prune）掉的资源。
- 最终，`kubectl diff` 会使用服务端 apply！

#### 注意：

flag `kubectl apply --server-dry-run` 在 v1.18 中已弃用。请在 `kubectl apply` 及其他子命令中使用 flag `--dry-run=server` 来调用服务端 dry-run。

> 💡 **译注**：为什么 dry-run 必须「挪到服务端」才有意义？因为 Kubernetes 对象的最终形态并不是 YAML 里写的那份——它要经过 defaulting 补字段、经过 mutating webhook 改写、再经 apply 的合并逻辑（其中列表的合并策略还可能重排元素）。这些步骤全部发生在服务端，客户端无论怎么模拟都可能与服务端实现产生偏差（尤其是 CRD，其 schema 与校验规则只存在于服务端）。因此「本地 dry-run 通过」并不能证明「apply 会成功」；同理，`kubectl diff` 的价值也不只是好看——它比较的正是「服务端最终会存的对象」和「当前存着的对象」，这才是审计与 CI 门禁真正需要的信号。而 `sideEffects` 这个字段存在的理由在于：dry-run 承诺不改变任何状态，如果某个 webhook 在被调用时会发邮件、写外部系统，那这个承诺就破了，所以 apiserver 要求 webhook 先自证清白。

---

## 总结

- 服务端 dry-run 解决的是「会变成什么」：它跳过持久化，但完整走一遍 defaulting、mutating 与 validating admission。
- `kubectl diff` 解决的是「变了什么」：把 live 对象与 dry-run 结果做 diff，服务端合并与 webhook 的影响因此可见。
- 客户端 dry-run 的局限是结构性的，不是实现问题：服务端独有的校验（如 CRD 名称）与改写（defaulting、webhook）它永远看不到。
- 使用服务端 dry-run 的前提是 webhook 声明 `sideEffects`，并在收到 dry-run 参数时真的不产生副作用——这一条是启用时最容易踩的坑。
- 名称在版本间变过：1.13 的 `--server-dry-run` 到 v1.18 已弃用，现在统一用 `--dry-run=server`。
- 一句话概括：dry-run 从客户端搬到服务端，让「apply 之前先看清楚」第一次变得可信。
