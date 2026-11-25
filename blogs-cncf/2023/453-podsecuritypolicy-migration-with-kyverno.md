# 用 Kyverno 完成 PodSecurityPolicy 迁移

> 原文标题：PodSecurityPolicy migration with Kyverno
> 原文链接：https://www.cncf.io/blog/2023/07/12/podsecuritypolicy-migration-with-kyverno/
> 发布日期：2023-07-12

---

## 核心要点

- PSP 从 Kubernetes v1.21 起进入弃用流程，在 v1.25 被彻底移除，官方推荐的接替者是 Pod Security Admission（PSA）；但 PSA 只提供 baseline / restricted 两档、且不支持 mutation 与细粒度排除。
- PSP、PSA、Kyverno 三者的差异集中在九个维度：作用对象、选项数量、是否可变异、是否依赖 RBAC、作用范围、对 Pod 控制器的支持、审计、消息定制、例外机制。
- Kyverno 作为外部动态准入控制器，可以覆盖任意资源（含自定义资源），提供任意字段的 validate / mutate，审计结果以集群内可见的 Policy Report 形式落地。
- 迁移的推荐顺序是：先用 Kyverno CLI 按 baseline 扫一遍集群摸底，逐条把 PSP 字段翻译成策略规则，先跑 `Audit` 模式确认没有 FAIL，再把 RBAC 换绑到更宽松的 PSP，最后切到 `Enforce`。
- 只要集群里还启用着 PSP，它就始终是「隐式拒绝」；因此让 Pod 通过 API Server 的唯一办法是先换用一个最大程度宽松的 PSP，交给 Kyverno 去兜住安全边界。
- 全部 PSP 迁移完毕、并改绑到最宽松的 PSP 之后，才建议在维护窗口里通过 `--disable-admission-plugins` 关掉 PSP 准入插件。

## 导读

Kubernetes v1.25 删掉了 PodSecurityPolicy，而大量生产集群还在依赖它，于是升级被卡在「要么不敢升、要么裸奔」的两难里。这篇 Kyverno 项目的迁移指南先把 PSP、PSA、Kyverno 放在同一张对比表上逐项拆解，说明为什么 PSA 的「一刀切 profile」难以覆盖真实环境，再用一套完整的实操示例走出迁移的每一步。文章的价值在于它给出的是一个可执行的顺序约束——先 Audit 观察、再换绑宽松 PSP、最后 Enforce 并关闭插件，而不是一句「换成 Kyverno 就好了」。跟着做之前，建议先在实验集群里把整条链路走通一遍。

---

如你所闻，Kubernetes 中的 [PodSecurityPolicy](https://kubernetes.io/docs/concepts/security/pod-security-policy/)（PSP）已经不复存在。自 v1.21 开始弃用之后，它最终在 v1.25 中被移除。现网仍有大量组织依赖 PSP，如果你正在读这篇文章，你大概就是其中之一。当你把集群一步步升向 v1.25 时，时钟一直在走。摆在面前的选择是：要么推迟集群升级——这意味着跟不上频繁的发布节奏、并且有跑在无人维护版本上的风险；要么升到 v1.25 或更高版本，然后干脆让 Pod 失去安全约束。这两个选择其实都不可接受。本文会告诉你有哪些可选方案，并给出从 PSP 迁到 Kyverno 的分步指南，让你能放心地升级。

## 背景

PSP 是 Kubernetes 内置的 API 对象与准入控制器，在 v1.0 发布之后不久就存在了。它在 v1.25 被移除，意味着它已经存续了相当长的时间。作为 Kubernetes 最早的 Pod 安全形态，它经历过一些成长的烦恼，也逐渐感受到越来越苛刻的用例与用户带来的压力。这种压力最终导致一个决定：不再把它从 beta API 提升为正式版本（它一直停留在 beta），而是转向它的继任者 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)（PSA）。

这已经是非常非常简略的版本了。关于 PSP 的历史脉络与回顾，可以看 Kubernetes 项目[这篇博文](https://kubernetes.io/blog/2022/08/23/podsecuritypolicy-the-historical-context/)；更早的一篇博文则把弃用与最终移除的「是什么」和「为什么」讲得很清楚，见[这里](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)，两篇都推荐一读。

这个故事的一句话版本大致是这样。

PSP 最终促成了一套被称为 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) 的标准。和所有标准一样，它们描述的是「应该是什么」（what），而不是「怎么做」（how）。标准不是技术，它定义的是 Pod 要做到什么程度才算安全。标准被组织成若干「控制项」（control），每个控制项基本上就是一条指令，规定某（几）个字段应当以规定的方式配置。这些标准今天仍然存在，因为它们把 Pod 里几乎所有（好吧，是大部分）与安全相关的字段都收纳进来了，并提供了一种容易理解的方式去加固它们。这些标准之所以有价值，是因为在它们出现之前，Pod 安全多少还是「西部荒野」：不清楚到底*应该*做什么来保护 Pod、在什么场景下做、以及用什么方式做最好。而在标准出现之前，PSP 至少还是那个「怎么做」。

等到 PSP 大势已去，就必须找一个替代品。这个替代品就是 Pod Security Admission（PSA）。PSA 是 Pod Security Standards 的「怎么做」（再强调一次，标准本身只是「是什么」）。PSA 实现了 Pod Security Standards，而这些标准大体上被拆成两个 profile。PSA 已经带来了很多改进，其中最讨人喜欢的一点是它不像 PSP 那样与 RBAC 绑定。PSA 是今天在进程内为 Pod 提供安全约束的方式，如果你从没接触过 PSP，它也是入门 Pod 安全的好起点。但凡事皆有取舍：PSA 在套用这些标准时非常刚性——整个 profile 的控制项一次性全部生效，没有任何定制空间。这在某些场景下可行，但在当今大多数真实环境里运维 Kubernetes 时，缺乏灵活性是个很大的挑战。这正是 Kyverno 可以补位的地方，它能给你上述所有方案中最好的组合：完整覆盖 Pod 安全，方式完全灵活，能贴合你当前的处境，而且实施起来很容易。

## 对比

我们整理了一张对比表，可以看清这三种方案各自的成色。下面我们会逐行解释这些差异意味着什么。

| Pod Security Policy | Pod Security Admission | Kyverno |
| --- | --- | --- |
| 仅作用于 Pod | 仅作用于 Pod | 任意对象 |
| 选项有限 | 只有 2 个选项（仅 PSS，有缺项\*） | 任意 |
| 变异能力有限 | 无变异 | 可变异任意内容 |
| 需要修改 RBAC | 不需要 RBAC | 不需要 RBAC |
| 限于 User、Group、ServiceAccount | 限于集群、Namespace | 任意关联 |
| 不支持 Pod 控制器 | 不支持 Pod 控制器\*\* | 自动支持 Pod 控制器 |
| 无审计 | 审计记录在 audit log | 审计落在 Policy Report |
| 消息不可定制 | 消息不可定制 | 消息完全可定制 |
| 无排除 | 排除能力有限 | 灵活排除 |
| 集成在内 | 集成在内 | 外部组件 |

\* 缺 readOnlyRootFilesystem、runtimeClass（不含已弃用项）
\*\* 仅支持审计

**仅作用于 Pod。** PSP 与 PSA 正如其名，只对 Pod 生效。这本身是件好事，但 Pod 并不是 Kubernetes 里唯一需要安全保障的资源。Kyverno 可以覆盖 Kubernetes 中的任何东西，包括自定义资源，无论现在已有的还是将来新增的。

**选项有限。** PSP 大约提供 20 个用于控制 Pod spec 的选项（其中若干已经弃用或移除），它们天然都偏安全方向。PSA 更少，每个 profile 只有一个选项（baseline 与 restricted）。Kyverno 则允许访问每一个 Pod 字段（以及其他每一种资源的每一个字段）。

**变异能力有限。** 这是 PSP 身上挺好、但在 PSA 里消失的一点：如果没指定某些字段，Pod 可以被变异以套用默认值。PSA 完全丢掉了这个能力。PSP 大约有 5 种变异，PSA 一个都没有。而用 Kyverno，你可以在任何资源上变异任何内容。

**需要修改 RBAC。** 这是了解 PSP 的人最头疼的点之一。从 PSP 在集群里被启用的那一刻起，它基本上就是一个破坏性变更，除非你已经准备好了大量 RBAC 资源：Role、RoleBinding、ClusterRole、ClusterRoleBinding，以及 PodSecurityPolicy 资源本身。它的行为是隐式拒绝 + 显式允许，而且前提是你先被授权使用至少一个 PSP。PSA 在这方面有改进：它压根不与 RBAC 绑定，因此消解了大量复杂度。Kyverno 与 PSA 一样，消费策略不需要 RBAC。策略一旦存在，就按其定义生效。

**限于 User、Group 与 ServiceAccount。** 由于与 RBAC 绑定，PSP 的适用范围也被绑在这些主体上，这让它很难施用，往往还会织出一张庞大的映射关系网。PSA 的适用范围限于整个集群或某个 Namespace，再细就没了。Kyverno 可以关联到任何对象，粒度做到你在 Kubernetes 里能表达的程度。

**不支持 Pod 控制器。** PSP 用户的另一个痛点：Deployment、StatefulSet 这类 Pod 控制器总是被放行，而 Pod 会被拦下。你通常得去查 ReplicaSet 才能搞明白为什么。PSA 在这里的行为基本一样。Kyverno 则通过[自动生成 Pod 控制器规则](https://kyverno.io/docs/writing-policies/autogen/)的能力，原生支持 Pod 控制器。

**无审计。** PSP 要么拦、要么不拦，没有中间态。PSA 可以审计、告警或拦截，但审计记录锁在 API Server 的 audit log 里，在集群内部看不到。Kyverno 把审计结果生成为集群内可见的自定义资源，称为 [Policy Report](https://kyverno.io/docs/policy-reports/)。它是 Kubernetes Policy Working Group 制定的开放标准，除 Kyverno 之外也被其他工具采纳。Policy Report 本身也是一种 Kubernetes 资源，因此可以被其他工具抓取，更重要的是，其他用户可以在 RBAC 控制下读取它。

**消息不可定制。** PSP 拦下一个 Pod 时，返回的消息无法定制。PSA 同样如此。Kyverno 返回的消息可以完全定制，这非常有用，比如可以给开发者和用户展示应该联系哪个团队、发邮件给谁。

**无例外机制。** 一个 Pod 一旦被 PSP「抓到」，PSP 就没有能力把它排除。PSA 这里只有几个选项，且都只涉及集群级配置。Kyverno 基本上可以排除你能写出来的任何条件，它的[策略例外](https://kyverno.io/docs/writing-policies/exceptions/)功能还能把这个能力推得更远。

**集成在内。** PSP 与 PSA 都集成在控制面里。Kyverno 是外部组件（一个动态准入控制器），因此必须在你的集群里单独运行。为此，Kyverno 使用 webhook。

## 迁移路线

从 PSP 迁移到 Kyverno 时，下面是我们推荐的高层做法。文中给出了本次迁移涉及的 Kyverno 概念链接，但仍建议你在真正动手前多花点时间读文档，当然也要在实验环境或非生产环境里做试验。

0. 开始之前，建议先用 [Kyverno CLI](https://kyverno.io/docs/kyverno-cli/) 按 Pod Security Standards 的 baseline profile 扫一遍集群——Kyverno 把这个 profile 实现为一条简单的规则，用起来很省事。从 baseline 入手是识别「最低垂的果实」、确定目标的好办法。一条命令即可：

```
curl -s https://raw.githubusercontent.com/kyverno/policies/main/pod-security/subrule/podsecurity-subrule-baseline/podsecurity-subrule-baseline.yaml | kubectl kyverno apply --cluster -
```

1. 确定要把哪些 PSP 迁到 Kyverno 上，从范围最窄的 PSP 开始。多数情况下，PSP 里的每个字段都应翻译成一条规则。大部分字段已被 Pod Security Standards 覆盖，Kyverno 也已经有针对整套标准的[现成策略](https://kyverno.io/policies/?policytypes=Pod%2520Security%2520Standards%2520(Baseline)%2BPod%2520Security%2520Standards%2520(Restricted))。此外它还有专门针对 [PSP 迁移场景](https://kyverno.io/policies/?policytypes=PSP%2520Migration)的策略，覆盖 PSP 曾经提供的其余全部能力（含变异类用例）。

2. 先确定策略应当作用的范围，然后把需要的 Kyverno 策略以 `Audit` 模式安装。与 PSP 不同，Kyverno 策略的消费不需要 RBAC，装好即刻生效。Kyverno 策略有[两种形态](https://kyverno.io/docs/kyverno-policies/)：ClusterPolicy 与 Policy。Policy 是 Namespaced 的，因此只能作用于同一个 Namespace 内的 Pod。ClusterPolicy 是集群级的，但仍可配置成在更细的粒度上选择性生效，包括指定的 Namespace、指定的 User、一组 User、某个 ServiceAccount，或它们的组合。换句话说，Policy 的最大作用域是 Namespace，ClusterPolicy 的最大作用域是集群；两者都只能缩小作用域，不能放大。它们可以按需混用搭配。

3. 继续之前，等 [Policy Report](https://kyverno.io/docs/policy-reports/) 生成出来，确认报告里没有 Failed 条目。被 PSP 拦下的 Pod 根本不会走到 Kyverno 这一环，因此与 PSP 对应的 Kyverno 策略，其 Policy Report 里不应该出现 Failed 结果。如果想更严格地限定 Kyverno 策略的作用面，可以配置 match 块，只考虑因为某个特定 PSP 而被放行的 Pod——通过 `kubernetes.io/psp` 注解实现，该注解的值就是完成校验时使用的 PSP 名称。注意，如果选择基于这个注解来匹配，就会禁用[自动生成规则](https://kyverno.io/docs/writing-policies/autogen/)，因此报告里只会出现 Pod。[后台扫描](https://kyverno.io/docs/policy-reports/)（默认开启）必须在这类策略上启用，才能评估集群里已经存在的资源。

4. 报告符合预期后，修改 RBAC，改为引用一个更宽松的 PSP。只要集群里启用了 PSP，它就是隐式拒绝：只有存在至少一个允许该 Pod 的 PSP，Pod 才能被创建。

5. 创建一个会违反被弃用 PSP 的测试 Pod（此前会被拦下），确认它被更宽松的 PSP 放行。

6. 等 10–20 秒，然后检查该 Pod 所在 Namespace 的 Policy Report。

7. 确认报告里与此 Pod 对应的结果是 Fail。这说明 Kyverno 策略已经抓到了这个 Pod，它现在违反了 Kyverno 策略。

8. 把策略切到 `Enforce` 模式，它就会像刚被弃用的 PSP 一样拦下这些 Pod。

9. 持续重复这个流程，直到所有 PSP 都换到最宽松的那一个，并且安全约束已由 Kyverno 强制执行。

10. 可选：在停机窗口内，你可以通过从 `--enable-admission-plugins` 中移除 `PodSecurityPolicy` 值，或反过来向 Kubernetes API Server 的 `--disable-admission-plugins` 添加 `PodSecurityPolicy` 值，来停用 PSP（如适用）。

这条链路有一个贯穿全程的前提：PSP 准入插件仍然启用，所以它始终是「隐式拒绝」。这决定了为什么必须先把闸门放到最松，再让 Kyverno 接手。

```
┌────────────────────────────────────────────────────────────────────────────┐
│ 前提：PSP 准入插件仍启用 → 隐式拒绝，Pod 必须命中所允许的 PSP              │
└────────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌────────────────────┐      ┌────────────────────┐      ┌────────────────────┐
│ 1. PSP 原样        │ ───▶ │ 2. Kyverno Audit   │ ───▶ │ 3. 报告全 PASS     │
│ 兜住 Pod           │      │ 只观察不拦截       │      │ 确认无 FAIL        │
└────────────────────┘      └────────────────────┘      └────────────────────┘

                                                                  │
                                                                  ▼
┌────────────────────┐      ┌────────────────────┐      ┌────────────────────┐
│ 6. 关闭 PSP        │ ◀─── │ 5. Kyverno Enforce │ ◀─── │ 4. RBAC 换绑       │
│ 准入插件           │      │ 开始拦截           │      │ 宽松 PSP 放行      │
└────────────────────┘      └────────────────────┘      └────────────────────┘
```

## 手把手迁移

本节带你走一遍完整流程，与上面的路线一一对应。你的 PSP 大概与这里不同，所以我们用几个简单例子来说明。请记住你的 RBAC 状况很可能也不一样，把这里当作理解「需要做什么」的通用模板。

我们假设：

1. 使用 Kubernetes v1.24（本文同样适用于更早的版本）。Kyverno 支持的版本见[兼容性矩阵](https://kyverno.io/docs/installation/#compatibility-matrix)。
2. 有一个名为 `qa` 的 Namespace，是本教程的操作对象。
3. 有一个名为 `chip` 的用户，目前在 `qa` Namespace 内受某个 PSP 约束，我们希望把它迁到 Kyverno 上。

首先，我们识别出下面这个 PSP，它要求与 Pod spec 的 `hostNetwork`、`hostIPC`、`hostPID` 字段对应的宿主命名空间必须未设置，或者在已定义时显式设为 `false`。这是很多 PSP 里的常见组成项，因为它能阻止 Pod 以可能危害宿主的方式访问底层主机。它也是个好例子，因为这个字段能很自然地映射到 Pod Security Standards 中同名控制项，而 Kyverno 正好有一条策略覆盖它，见[这里](https://kyverno.io/policies/pod-security/baseline/disallow-host-namespaces/disallow-host-namespaces/)。

```
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: qa
spec:
  hostNetwork: false
  hostIPC: false
  hostPID: false
  seLinux:
    rule: RunAsAny
  supplementalGroups:
    rule: RunAsAny
  runAsUser:
    rule: RunAsAny
  fsGroup:
    rule: RunAsAny
```

接下来，我们在 `qa` Namespace 里创建一个 Role，允许使用上面这个 PSP。

```
kind: Role
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: psp-qa-role
  namespace: qa
rules:
- apiGroups:
  - extensions
  resources:
  - podsecuritypolicies
  resourceNames:
  - qa
  verbs:
  - use
```

Role 建好之后，我们需要在 `qa` Namespace 里把它绑定给用户 `chip`。

```
kind: RoleBinding
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: psp-qa-bind
  namespace: qa
subjects:
- kind: User
  name: chip
roleRef:
  kind: Role
  name: psp-qa-role
  apiGroup: rbac.authorization.k8s.io
```

下面这个「好」Pod 没有使用任何宿主命名空间，会被放行。

```
apiVersion: v1
kind: Pod
metadata:
  labels:
    app: busybox
  name: goodpod
spec:
  automountServiceAccountToken: false
  hostIPC: false
  containers:
  - name: busybox
    image: busybox:1.35
    args:
    - sleep
    - 1d
```

下面这个是「坏」Pod，如果由用户 `chip` 创建，会被 `qa` PSP 拦下。

```
apiVersion: v1
kind: Pod
metadata:
  labels:
    app: busybox
  name: badpod
spec:
  automountServiceAccountToken: false
  hostIPC: true
  containers:
  - name: busybox
    image: busybox:1.35
    args:
    - sleep
    - 1d
```

基线建立好了。安装 Kyverno 之后，把这个策略引入集群，它提供的校验强度与我们的 `qa` PSP 相同。注意几点：

1. 这是一个 ClusterPolicy，意味着它作用于整个集群，但它已经被缩小到只匹配 `qa` Namespace。后面会放开，现在先限制在这个 Namespace。
2. 该策略只匹配 `Pod`，不匹配其他类型的资源。
3. 策略处于 `Audit` 模式，意味着它不会拦下任何违规 Pod。稍后我们会改动它，让它提供与 PSP 相同的拦截动作。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: disallow-host-namespaces
  annotations:
    policies.kyverno.io/title: Disallow Host Namespaces
    policies.kyverno.io/category: Pod Security Standards (Baseline)
    policies.kyverno.io/severity: medium
    kyverno.io/kyverno-version: 1.6.0
    kyverno.io/kubernetes-version: "1.22-1.23"
    policies.kyverno.io/subject: Pod
    policies.kyverno.io/description: >-
      Host namespaces (Process ID namespace, Inter-Process Communication namespace, and
      network namespace) allow access to shared information and can be used to elevate
      privileges. Pods should not be allowed access to host namespaces. This policy ensures
      fields which make use of these host namespaces are unset or set to `false`.            
spec:
  validationFailureAction: Audit
  background: true
  rules:
    - name: host-namespaces
      match:
        any:
        - resources:
            kinds:
              - Pod
            namespaces:
              - qa
      validate:
        message: >-
          Sharing the host namespaces is disallowed. The fields spec.hostNetwork,
          spec.hostIPC, and spec.hostPID must be unset or set to `false`.                    
        pattern:
          spec:
            =(hostPID): "false"
            =(hostIPC): "false"
            =(hostNetwork): "false"
```

装上这条 Kyverno 策略后，假设 `qa` Namespace 里已有现存的 Pod（至少包括上面那个「好」Pod），等 10–20 秒再查 Policy Report。我们要确保 `PASS` 列有结果、`FAIL` 列没有。由于 PSP 提供了同等强度的保护，被 PSP 拦下的 Pod 根本不会被创建，所以 Kyverno 也就看不到任何违反相同控制项的 Pod。

```
$ kubectl -n qa get policyreport
NAME                            PASS   FAIL   WARN   ERROR   SKIP   AGE
cpol-disallow-host-namespaces   1      0      0      0       0      3s
```

报告看起来没问题了，现在引入一个更宽松的 PSP。这个 PSP 比 `qa` PSP 更开放，它允许使用宿主命名空间。由于 Pod 必须至少通过一个 PSP，而 PSP 仍然处于启用状态，那么唯一的迁移办法就是：在某一时刻把 PSP 放到最大程度宽松，让 Pod 能穿过 API Server 并被 Kyverno 抓到。它不一定和你的宽松 PSP 长得一样，但能说明整体流程。在集群里创建这个名为 `permissive` 的 PSP。

```
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: permissive
  annotations:
    seccomp.security.alpha.kubernetes.io/allowedProfileNames: "*"
spec:
  hostIPC: true
  hostPID: true
  hostNetwork: true
  seLinux:
    rule: RunAsAny
  supplementalGroups:
    rule: RunAsAny
  runAsUser:
    rule: RunAsAny
  fsGroup:
    rule: RunAsAny
  hostPorts:
  - min: 0
    max: 65535
  volumes:
  - '*'
  allowedCapabilities:
  - '*'
```

`permissive` PSP 创建好后，把 `qa` Namespace 里的 `psp-qa-role` Role 改成引用新的 PSP。唯一的改动就是把 `resourceNames` 下的 `qa` 换成 `permissive`。

```
kind: Role
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: psp-qa-role
  namespace: qa
rules:
- apiGroups:
  - extensions
  resources:
  - podsecuritypolicies
  resourceNames:
  - permissive
  verbs:
  - use
```

因为 `chip` 用户仍然绑定着这个 Role，现在应该可以用一个「坏」Pod 来测试了。此时我们预期 PSP 会放行，Pod 会在集群里被创建。

```
apiVersion: v1
kind: Pod
metadata:
  labels:
    app: busybox
  name: badpod
spec:
  automountServiceAccountToken: false
  hostIPC: true
  containers:
  - name: busybox
    image: busybox:1.35
    args:
    - sleep
    - 1d
```

通过检查 `badpod` 上的注解，验证这次被评估的是 `permissive` PSP。这里可以看到注解 `kubernetes.io/psp` 的值是 `permissive`，说明这个 Pod 的创建请求命中了一个更宽松的 PSP。

```
$ kubectl -n qa get po badpod -o yaml
apiVersion: v1
kind: Pod
metadata:
  annotations:
    kubectl.kubernetes.io/last-applied-configuration: |
            {"apiVersion":"v1","kind":"Pod","metadata":{"annotations":{},"labels":{"app":"busybox"},"name":"badpod","namespace":"qa"},"spec":{"automountServiceAccountToken":false,"containers":[{"args":["sleep","1d"],"image":"busybox:1.35","name":"busybox"}],"hostIPC":true}}
    kubernetes.io/psp: permissive
```

创建这个「坏」Pod 之后，等几秒，再取一次 Kyverno 的 Policy Report，确认这次是 Kyverno 抓到了它。此时应该能看到 `FAIL` 列有一个结果，说明 Kyverno 发现我们的「坏」Pod 违反了之前创建的策略。

```
$ kubectl -n qa get policyreport
NAME                            PASS   FAIL   WARN   ERROR   SKIP   AGE
cpol-disallow-host-namespaces   1      1      0      0       0      3m3s
```

我们再检查一下报告内容确认无误。下面的命令假设你已安装 [yq](https://github.com/mikefarah/yq)。

```
$ kubectl -n qa get policyreport cpol-disallow-host-namespaces -o jsonpath='{.results[?(@.result=="fail")]}' | yq -p json -
category: Pod Security Standards (Baseline)
message: 'validation error: Sharing the host namespaces is disallowed. The fields spec.hostNetwork, spec.hostIPC, and spec.hostPID must be unset or set to `false`.          . rule host-namespaces failed at path /spec/hostIPC/'
policy: disallow-host-namespaces
resources:
  - apiVersion: v1
    kind: Pod
    name: badpod
    namespace: qa
    uid: 60c5f78a-0ff0-4666-8705-d4f6f3e943d2
result: fail
rule: host-namespaces
scored: true
severity: medium
source: kyverno
timestamp:
  nanos: 0
  seconds: 1.684957284e+09
```

「坏」Pod 明确失败，报告里还带着更多细节。

现在你确信配置正确了，把 Kyverno 策略切到 `Enforce` 模式，再尝试创建一个「坏」Pod。你应该会看到它被拦下。

```
spec:
  validationFailureAction: Enforce
```

```
Error from server: error when creating "badpod.yaml": admission webhook "validate.kyverno.svc-fail" denied the request: 

resource Pod/qa/extrabadpod was blocked due to the following policies 

disallow-host-namespaces:
  host-namespaces: 'validation error: Sharing the host namespaces is disallowed. The
    fields spec.hostNetwork, spec.hostIPC, and spec.hostPID must be unset or set to
    `false`. rule host-namespaces failed at path /spec/hostIPC/'
```

当你对这些结果感到踏实后，如果愿意，可以移除对 `qa` Namespace 的匹配，让 Kyverno 策略作用到整个集群。

当集群的所有方面都迁移到宽松的 PSP 之上后，你可以选择停用集群中的 PodSecurityPolicy 准入插件：从 `--enable-admission-plugins` 中移除 `PodSecurityPolicy` 值，或反过来向 Kubernetes API Server 的 `--disable-admission-plugins` 添加 `PodSecurityPolicy` 值。

> 💡 **译注**：为什么整条迁移路径必须先「把 PSP 放宽」再「让 Kyverno 收紧」？因为这两个准入控制器在请求链上是串联的，任一环节拒绝整个请求就失败。PSP 是隐式拒绝模型——只要启用了插件、而 Pod 没有命中任何允许它的 PSP，创建就会被拒。所以安全边界只能「平移」不能「叠加」：先把 PSP 的闸门放到最松（保证请求能流过去），同时让 Kyverno 在 `Audit` 模式下确认自己能看到全部原本被 PSP 拦下的流量，再切 `Enforce` 接手。顺序反了，要么全放行、要么全拦死。

---

## 总结

- PSP 的移除不是一个「功能替换」问题，而是一个**准入链路顺序**问题：PSP 与 Kyverno 在请求路径上串联，必须先放宽前者、再收紧后者，才能做到安全边界不断档。
- PSA 解决了 PSP 与 RBAC 纠缠的复杂度，代价是牺牲了定制能力——两档 profile、无 mutation、无细粒度例外、审计锁在 API Server 日志里。真实环境里这些恰恰是刚需。
- Kyverno 的四个关键增量值得记住：可作用于任意资源（含 CR）、完整的 validate/mutate 能力、基于 `kubernetes.io/psp` 注解做精确匹配、审计以 Policy Report 这种集群可见的开放标准资源落地。
- 迁移的验收标准是硬指标而非主观判断：Policy Report 里 FAIL 从 0 变成 1，说明 Kyverno 真的接管了原本由 PSP 拦截的那部分流量。
- 用 `kubernetes.io/psp` 注解做 match 会禁用 auto-gen，报告里就只剩 Pod 而不含控制器资源——这是收紧范围时容易忽略的副作用。
- 最后一步停用 PSP 插件务必放在停机窗口，且只在全部 PSP 都已改绑到最宽松版本之后执行；顺序错了会让集群短时间失去 Pod 安全约束。

一句话：PSP 时代的安全策略是可以机械翻译成 Kyverno 规则的，难的不是翻译，而是让两个准入控制器在切换期间不留下「谁都没管」的缝隙。
