# 把 Kyverno 与 Pod Security Admission 一起用

> 原文标题：Using Kyverno with Pod Security Admission
> 原文链接：https://www.cncf.io/blog/2023/07/18/using-kyverno-with-pod-security-admission/
> 发布日期：2023-07-18
> 原文作者：Kyverno Maintainers

---

## 核心要点

- Pod Security Admission（PSA）自 Kubernetes v1.23 默认启用、v1.25 转为稳定，PSP 也在 v1.25 被彻底移除；PSA 的核心差异是落在**标准**（Pod Security Standards，PSS）上，而不是逐项检查。
- PSA 是「全有或全无」：一个 profile 整体生效，无法挑拣其中某个 control；且例外只有 `usernames`、`runtimeClasses`、`namespaces` 三类，还必须写在控制面的 `AdmissionConfiguration` 里，即只有集群级启用时才能用例外。
- 最大的现实缺口是：能设置 `pod-security.kubernetes.io/enforce: privileged` 标签的人，等于能把某个 Namespace 的 PSA 整个关掉——而 Kubernetes RBAC 做不到这么细的权限，这正是 Kyverno 的切入点。
- Kyverno 与 PSA 有四种典型配合：用 Kyverno 强制或自动补写 PSA 标签、两者同时 enforce（Kyverno 补上 PSA 做不到的例外粒度）、用 Kyverno 生成 Policy Report 替代审计日志、在 CI 里用 Kyverno CLI 提前校验。
- Kyverno 内置 PSA 库并封装为 `podSecurity` 校验子规则，可以按 control 名称甚至按镜像豁免，例如对 `cadvisor` 镜像豁免 Seccomp 检查而其余 restricted 检查照旧。
- Policy Report 是集群内的 Kubernetes 原生资源，可挂 RBAC、随时反映当前状态，比「写在控制面或外部服务器上、常常无法事后开启」的审计日志更适合自助式多租户场景。

## 导读

Kubernetes 用 PSA 取代 PSP，方向是对的——从「一堆零散检查」转向「三档标准」。但标准化的代价是粒度：你没法只关掉某一条检查，也没法给某个监控组件开一个小口子，除非整个 Namespace 放弃保护。这篇 Kyverno 维护者写的文章说明，PSA 与准入控制器并不是竞争关系，而是可以互补：PSA 提供标准与强制点，Kyverno 补上例外粒度、合规可见性与流水线前置检查。读完你能拿到四个可直接落地的用法，以及两段可以照抄的策略 YAML。

把 Kyverno 与 Pod Security Admission 一起使用，可以同时拿到两者的好处。

[Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)（PSA）是 Kubernetes [PodSecurityPolicy](https://kubernetes.io/docs/concepts/security/pod-security-policy/)（PSP）的内置继任者，从 v1.23 起默认启用，在 v1.25 转为稳定——也正是在这个版本，PSP 被最终移除。PSA 与 PSP 在[许多方面](https://kyverno.io/blog/2023/05/24/podsecuritypolicy-migration-with-kyverno/#comparison)都不同，但最重要、也最贴近 PSA 运作方式的一点是：它专注于实现**标准**，而不是像 PSP 那样做单项检查。这里的标准就是 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)。许多人可能把 Kyverno 这类准入控制器视为 PSA 的竞争者，但实际上二者高度互补：既能带来更紧的安全保证，又能满足现代 Kubernetes 运维所需的灵活性。本文会说明 Kyverno 与 PSA 搭配使用的几个用例，以取得两全其美的效果。

## 引言

首先，为不熟悉 PSA 的读者解释一下它怎么用。这不会是完整教程，但至少能划清边界，让你知道它从哪里开始、到哪里结束。

PSA 基本上有两种用法：集群级与 Namespace 级。虽然它默认「开着」，但并不默认「生效」。由于 PSA 不像 PSP 那样需要 API 资源，它的「激活」方式也不同。要在集群级激活 PSA，必须在控制面本地创建并安装一个 `AdmissionConfiguration` 类型的特定文件，其内容决定 PSA 的行为。许多 Kubernetes PaaS 供应商已经在集群级替你做了这件事，而且很多时候你什么也配不了。比如在 EKS 这类场景里，PSA 在集群级是启用的，但被设为 privileged 模式，即允许不安全的 Pod 配置。要在 Namespace 级激活 PSA，只需给 Namespace 打上标签。两种方式并不互斥。就 Namespace 方式而言，使用 PSA 极其快捷简单。

接下来是开头提到的那条关键点：profile。PSA 是实现 Pod Security Standards（PSS）的技术。这些标准被划分为三个 **profile**：[privileged](https://kubernetes.io/docs/concepts/security/pod-security-standards/#privileged)——实际上等于完全没有安全限制、[baseline](https://kubernetes.io/docs/concepts/security/pod-security-standards/#baseline) 以及 [restricted](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)。每个 profile 是一组不同 **control** 的集合，每个 control 规定 Pod spec 的哪些字段应当/不应当被设置、以及设成什么值。restricted profile 是 baseline 的累积，因此启用 restricted 就自动包含了 baseline。

无论 PSA 以何种方式、在何种范围内激活，它实现的都是这些 profile。必须理解的关键点是：**这是一个全有或全无的命题**——profile 整体生效，无法挑选 profile 中的某几个 control 来检查。虽然每个 profile 都可以在 `audit`、`warn` 或 `enforce` 模式下检查（甚至可以同时使用多个模式），但你要么拿到整个 profile，要么一点都拿不到。

最后是例外的问题。用户出于某些特殊需求，需要把特定 Pod 战术性地排除在策略范围之外，这非常常见。PSA 允许通过豁免来实现排除，但仅当 PSA 在集群范围激活时才可用。可用的豁免维度是 `usernames`、`runtimeClasses` 和 `namespaces`，并且所有豁免都必须写进前面提到的 `AdmissionConfiguration` 文件。

PSA 的机制讲得差不多了，下面进入 PSA 与 Kyverno 的用例。

> 💡 **译注**：为什么「全有或全无」在实践中会变成大问题？因为 PSS 的 control 是按「能不能在云端安全运行」这个最坏情况设计的，其中几条（如 `capabilities.drop=["ALL"]`、`seccompProfile`、`allowPrivilegeEscalation=false`）会直接打断需要特权的能力型工作负载。可现实里总有那么一两个组件——CNI agent、监控采集器、服务网格的初始化容器——天生需要 `NET_ADMIN` 或 `hostPath`。PSA 只给你两个选项：整段 Namespace 降级到 privileged，或者放弃这个组件。前者等于把整个命名空间的安全护栏拆掉，后者在业务上不可行。例外粒度正是 PSA 相对 PSP 退化、需要外部工具补齐的地方。

## 用例

PSA 与 Kyverno 之间的交集点很多，以下是我们识别出、也常见被采用的四个。其中一些还有多种变体，这里不逐一覆盖。

两者的能力边界大致如下：

{{< figure src="/images/posts/cncf/458-using-kyverno-with-pod-security-admission/01-psa-vs-kyverno.svg"
    caption="PSA 与 Kyverno 的分工：PSA 的优势是一次性覆盖三档标准，短板是粒度与可见性；Kyverno 复用 PSA 的策略库，但把策略单位细化到单个 control，并补上集群内的 Policy Report 与 CLI 前置校验。" >}}

### 用 Kyverno 强制要求 PSA Namespace 标签

如开头所述，PSA 的运作方式之一是给 Namespace 打标签。没有至少一个 PSA 专属标签，什么都不会发生。Kyverno 可以在两方面帮上忙：

1. 校验标签是否打在了需要的地方、是否用了正确的值
2. 按你的标准自动写入这些标签

关于第一点，Kyverno 可以确保每个 Namespace 都带上*某个* PSA 标签，避免拼写错误或单纯忘记。至于这个/这些标签是什么、值是什么，完全由你决定，但都由策略即代码（policy-as-code，PaC）来驱动。这确实方便，但在某些情况下会是更严重的问题——比如你在集群范围激活了 baseline profile。此时如果用户能给 Namespace 打上 `pod-security.kubernetes.io/enforce: privileged` 标签，那就等于在那个 Namespace 上把 PSA 关掉了。这显然不好，可能危及该 Namespace 的安全。但由于 Kubernetes 的 RBAC 无法提供如此细粒度的权限，你可以把这项工作外包给 Kyverno，确保这个动作无法被执行。

关于第二点，Kyverno 可以按你在策略中设定的标准，真正替你写入（也就是 mutate）所需的 PSA 标签。即便你已经在 git 里写过，Kyverno 也能复核一遍，缺失时就补上。例如，你可能想默认给所有 Namespace 打上 `pod-security.kubernetes.io/enforce: baseline`，但对名字以 `pci-` 开头、或带有 `env: prod` 标签的 Namespace 打上 `pod-security.kubernetes.io/enforce: restricted`。Kyverno 的 [mutation](https://kyverno.io/docs/writing-policies/mutate/) 能力提供了非常灵活的定义方式来实现这些。

这些策略已经写好并在[这里](https://kyverno.io/policies/?policytypes=Pod%2520Security%2520Admission)提供给你。

### 让 PSA 与 Kyverno 同时 enforce

在这个最常见用例中，你同时使用 PSA 与 Kyverno，为集群提供全面保护，各自负责不同的事。由于例外的能力有限，我们常常看到 PSA 被一直用到「灵活性再也走不下去」的那一刻。最常见的例子是某些监控/可观测性工具和服务网格。这类工具的 Pod 往往需要连 baseline profile 都不允许的特权。与其在这些 Namespace 里关闭 Pod 安全（对许多人来说这是不可接受的），不如用 Kyverno，因为它足够灵活。

Kyverno 可以按你能想到的任何组合来排除一个 Pod：Pod 名称、镜像、用户、标签，随你。它都能把这个 Pod 从检查中豁免出去。

就 Kyverno 如何 enforce 而言，一般有两种选择。第一，Kyverno [发布并维护](https://kyverno.io/policies/pod-security/)了完整的 Pod Security Standards，做成一条条独立策略（每个 control 一条），并方便地打包成独立的 Helm chart 便于安装。第二，Kyverno 把 PSA 库直接集成进引擎，暴露一个简化的规则类型，即我们称为校验「子规则」的 [podSecurity](https://kyverno.io/docs/writing-policies/validate/#pod-security)。这个规则类型在底层由 PSA 驱动，提供了一种整合、简化强制 PSS 的方式。但除此之外，它还提供了 PSA 没有的能力。例如，使用这个 podSecurity 子规则，除了所有 Kyverno 规则类型都提供的[标准排除](https://kyverno.io/docs/writing-policies/match-exclude/)之外，还可以按名称豁免特定 control，甚至豁免特定镜像。这非常强大，同时用起来很简单。

举例来说，下面这条 Kyverno 策略作用于所有以 `prod-` 前缀开头的 Namespace 中的 Pod，强制 restricted profile，但 Seccomp 检查除外，并且专门针对使用 `cadvisor` 镜像的容器豁免。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: psa
spec:
  background: true
  validationFailureAction: Enforce
  rules:
  - name: restricted
    match:
      any:
      - resources:
          kinds:
          - Pod
          namespaces:
          - prod-*
    validate:
      podSecurity:
        level: restricted
        version: latest
        exclude:
        - controlName: Seccomp
        - controlName: Seccomp
          images:
          - cadvisor*
```

这只是一个例子，两种技术同时使用、各自强制 Pod 安全某个方面的方式还有很多变体。更多信息以及这些变体的清单，见[文档](https://kyverno.io/docs/writing-policies/validate/#psa-interoperability)。除文档之外，[这里](https://kyverno.io/policies/?policytypes=Pod%2520Security)还有可直接使用的预置样例。

顺便说一句，相比 PSA，用 Kyverno 强制其 Pod Security Standards 还多一个好处：得益于[规则自动生成](https://kyverno.io/docs/writing-policies/autogen/)能力，它可以直接拦截 Pod 控制器。这是 PSA 做不到的，而且只会拦截不合规的 Pod。

### 用 Kyverno 为 PSA 生成报告

PSA 允许给一个 Namespace 打多个标签（或在 `AdmissionConfiguration` 文件中做同样配置），从而得到多种行为的并集。例如，PSA 可以在 baseline profile 上 `enforce`，同时在 restricted profile 上 `audit` 和/或 `warn`。审计模式意味着所有违规都会被放行，但会写入 Kubernetes 审计日志。这种做法有几个缺点。审计日志无法从集群内部访问，因为它不是 Kubernetes 原生资源，而就是一个写在控制面、或可选地发送到外部服务器的日志文件。审计日志通常也无法事后开启，或者开启过程繁琐且有破坏性。在某些云 PaaS 产品中，如果创建集群时没有启用审计日志，之后就无法再启用，可能迫使你为了获得这些洞察而重建一个集群。

这又是一个 Kyverno 可以介入帮忙的机会。在 PSA 没有在最严格级别 enforce 的情况下，可以叠加 Kyverno 来生成它的 Policy Report。[Policy Report](https://kyverno.io/docs/policy-reports/) 是集群内的、Kubernetes 原生资源，是由上游 [Kubernetes policy 工作组](https://github.com/kubernetes-sigs/wg-policy-prototypes/tree/master/policy-report)制定的开放标准，已被许多其他工具采纳。相比审计日志，Policy Report 让你占优的地方在于：它们赋能自助服务，并与多租户方案相得益彰。因为它们只是另一种 Kubernetes 资源，可以在其之上套用 RBAC——例如让开发者看到自己 Namespace 里的违规，从而知道该负责修什么。它们也能帮你作为集群管理员或运维者随时知道集群里哪些资源不合规，因为 Policy Report 不是历史记录，而是始终反映当前集群状态。

但有一点很重要：Kyverno 的 Policy Reporting 特性只对**未被** PSA 拦截的 Pod 生效。不过只要这一点成立，启用并查看 Policy Report 的过程很简单：加载任意 Kyverno 策略（例如 [PSS 的 restricted profile](https://kyverno.io/policies/pod-security/subrule/restricted/restricted-latest/restricted-latest/)），以 `audit` 模式运行，并加上 `background: true` 标志。`audit` 模式意味着 Kyverno 不会拦截任何 Pod，而 `background` 字段设为 `true` 意味着它会周期性扫描集群、把现有资源与策略比对，给你多一层「没有漏掉什么」的安心。Policy Report 随后会在有 Pod 的每个 Namespace 中被创建。

报告能力也不仅限于 Pod，还能用来检查我们前面讨论的 Namespace 标签。比如你可能想知道哪些 Namespace 完全没有 PSA 标签——这能让你察觉到某人或某个东西在做它也许不该做的事。引入下面这条策略后，Kyverno 会在 `default` Namespace 中生成并维护一份 Cluster Policy Report，记录这些持续检查的结果。集群管理员可以方便地查看结果，也可以用 [Policy Reporter](https://kyverno.github.io/policy-reporter/) 等工具抓取并告警。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: psa-reporting
spec:
  validationFailureAction: audit
  background: true
  rules:
  - name: check-namespace-labels
    match:
      any:
      - resources:
          kinds:
            - Namespace
    validate:
      message: This Namespace is missing a PSA label.
      pattern:
        metadata:
          labels:
            pod-security.kubernetes.io/*: "?*"
```

### 在流水线中用 Kyverno CLI 对照 PSS profile 做测试

如果上面这些用例都没能引起你的兴趣，或者你不愿意在集群里额外安装任何东西，Kyverno **仍然**能提供价值。Kyverno 自带一个 CLI，可在 CI 流水线中对照 PSA 所强制的那些 Pod Security Standards 检查资源清单。但 PSA 本身内联在 Kubernetes API 中、没有外部工具，所以要完成同样的检查，就得先起一个完整运行的集群。如前所述，Kyverno 把 PSA 库直接集成进了它的引擎。而 CLI 本质上只是同一个 Kyverno 引擎的另一种形态，因此在集群外你能获得与集群内相同的能力。

拿我们前面提到的某条策略，再配上我们在[文档](https://kyverno.io/docs/testing-policies/#github-actions)中发布的 GitHub Action 工作流示例，你就能跑起来了。如果资源不通过，`kyverno apply` 命令会自然以错误码退出。CLI 与前面提到的 Kyverno 规则自动生成能力结合，意味着那些 Deployment、StatefulSet 等等在接触集群之前，你就能被告知问题。

下面你可以看到 Kyverno CLI 把一份未定义任何安全设置的标准 Deployment 与前文展示的 PSS restricted profile 做比对的结果。如你所见，Deployment 未通过检查，并且打印出的消息精确指出了哪些 control 失败、需要做什么来修复。

```
$ kubectl-kyverno apply restricted.yaml -r deploy.yaml 

Applying 1 policy rule to 1 resource...

policy psa -> resource default/Deployment/busybox failed: 
1. autogen-restricted: Validation rule 'autogen-restricted' failed. It violates PodSecurity "restricted:latest":
({Allowed:false ForbiddenReason:allowPrivilegeEscalation != false ForbiddenDetail:container "busybox" must set securityContext.allowPrivilegeEscalation=false})
({Allowed:false ForbiddenReason:unrestricted capabilities ForbiddenDetail:container "busybox" must set securityContext.capabilities.drop=["ALL"]})
({Allowed:false ForbiddenReason:runAsNonRoot != true ForbiddenDetail:pod or container "busybox" must set securityContext.runAsNonRoot=true})
({Allowed:false ForbiddenReason:seccompProfile ForbiddenDetail:pod or container "busybox" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost"})

pass: 0, fail: 1, warn: 0, error: 0, skip: 2
```

## 结语

Pod Security Admission 相对 PodSecurityPolicy 是重大改进，在集群中激活并开始使用再简单不过。如果你今天完全没有 Pod 安全措施，我们强烈建议你补上这个缺口，从 PSA 入手是个很好的方式。如我们希望你已清楚看到的，PSA 与 Kyverno 可以在许多地方配合使用，这不必是一个二选一的决定。在 PSA 合理、且能提供所需覆盖级别的地方用 PSA，再用 Kyverno 补上剩下的缝隙。

---

## 总结

- **先看清 PSA 的两个硬边界**：profile 整体生效无法挑拣 control；例外只有三类维度且只在集群级启用时可用。这两条决定了「纯 PSA」方案在真实集群里一定会在某处卡住。
- **最高优先级的补丁是标签治理**：能改 Namespace 标签的人等于能关掉该 Namespace 的 PSA，而 RBAC 管不到这么细。用 Kyverno 的 validate + mutate 把标签的写入与取值收敛到策略里，是投入产出比最高的一步。
- **混合 enforce 是主流做法**：监控组件、服务网格这类需要额外特权的负载，用 Kyverno 的 `podSecurity` 子规则按 control 名称或镜像精确开口，而不是把整个 Namespace 降级到 privileged。
- **Policy Report 补的是可见性，不是强制力**：它是集群内原生资源，能挂 RBAC、能反映当前状态，但只对未被 PSA 拦截的 Pod 生效；要替代「事后才能开、往往开不了」的审计日志，这是目前最实际的路径。
- **不想装东西也有得用**：Kyverno CLI 用的是同一个引擎，`kyverno apply` 在 CI 里就能拿 PSS 校验清单，配合规则自动生成还能提前覆盖 Deployment、StatefulSet 等控制器。
- 一句话：PSA 负责「把标准立起来」，Kyverno 负责「让标准能在真实集群里被执行下去」。
