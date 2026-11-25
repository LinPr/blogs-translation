# 用 Kyverno 让服务网格更安全

> 原文标题：Securing services meshes easier with Kyverno
> 原文链接：https://www.cncf.io/blog/2024/02/16/securing-services-meshes-easier-with-kyverno/
> 发布日期：2024-02-16
> 原文作者：Kyverno 项目

---

## 核心要点

- 服务网格的 initContainer 必须持有 `NET_ADMIN` 与 `NET_RAW`（部分实现甚至以 root 用户运行 initContainer），这与 Kubernetes 官方 Pod Security Standards 的 baseline 直接冲突。
- Pod Security Admission（PSA）最细只能做到「关掉包含该检查的整个 profile」，而 baseline 被 restricted 包含，关掉它基本等于放弃 Pod 安全。
- Kyverno 提供三档解法：逐条手写 `validate` 策略、`validate.podSecurity` 子规则、以及 PolicyException，粒度可以细到「某个镜像 + Pod 中的某个字段位置」。
- 1.12 起，`validate.podSecurity` 的 `exclude[]` 支持 `restrictedField` 与 `values`，PolicyException 也支持 `podSecurity` 段，把例外从策略里彻底解耦。
- 服务网格厂商用 CNI 插件（DaemonSet）绕开 initContainer 权限问题，代价是更高特权、CNI 专业知识门槛与潜在冲突。

## 导读

服务网格几乎成了 Kubernetes 的默认配置，但它那个改 iptables 的 initContainer 一直是个安全难题：它要 `NET_ADMIN`/`NET_RAW`，而 Pod Security Standards 明确禁止。难的不是「知道有这个冲突」，而是「开口子开得多准」——开大了等于没有安全策略，开小了又拦不住。这篇文章把「排除范围」逐级拆成六档，说明 PSA 为什么只能到第三档，以及 Kyverno 为什么要做到第六档，并预告 1.12 用 `restrictedField` + PolicyException 把这件事变成一行配置。

---

服务网格在当今的 Kubernetes 里实在太常见了，有些平台甚至把服务网格直接构建进集群默认配置。服务网格在多个方面确实有用，这一点众所周知；但同样众所周知的是，它们会大幅增加集群的复杂度。除了复杂度，服务网格在强制实施 Pod 安全方面还有一个（声名不佳的）问题：它们需要提升后的特权，而这对其他准入控制器——比如 Kubernetes 自带的 Pod Security Admission——来说很难处理。本文会详细解释这个问题，说明在采用服务网格时 Kyverno 为什么能真正救场，并预览 Kyverno 1.12 中即将到来的能力：它会让「把服务网格搞安全」变成一件轻松的事。

## 引言

服务网格为 Kubernetes 应用[带来许多好处](https://konghq.com/learning-center/service-mesh/what-is-a-service-mesh)，包括更好的负载均衡、双向 TLS、可观测性等等。你现在用的某个集群里可能就已经跑着服务网格了。目前最流行的开源服务网格是 [Istio](https://istio.io/) 与 [Linkerd](https://linkerd.io/)。所有服务网格的工作方式本质上相同（本文不打算深入展开）。关键在于：为了让流量能被导向 sidecar 代理并从代理流出，需要调整底层 Linux 节点上的 iptables 规则。这些调整——或者说配置修改——本质上是服务网格在重写网络栈的路由规则。为了完成这件事，Istio 和 Linkerd 这类网格会在 Pod 中其他容器启动之前，用一个 [initContainer](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/) 来执行。而要让这个 initContainer 完成工作，它需要一些权限，这些权限在重视安全的集群里往往很成问题。最基本地，这些 initContainer 必须添加两个允许其修改网络栈的 [Linux capabilities](https://man7.org/linux/man-pages/man7/capabilities.7.html)：`NET_ADMIN` 与 `NET_RAW`。这些 initContainer 甚至可能进一步以 root 用户运行，而这在容器世界里是大忌。

举例来说，Linkerd 2.14 会向任何应加入其网格的 Pod 注入这样一个 initContainer（为简洁起见省略了部分字段）。

```
initContainers:
  - image: cr.l5d.io/linkerd/proxy-init:v2.2.3
    name: linkerd-init
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        add:
          - NET_ADMIN
          - NET_RAW
      privileged: false
      readOnlyRootFilesystem: true
      runAsNonRoot: true
      runAsUser: 65534
      seccompProfile:
        type: RuntimeDefault
```

问题在于，服务网格 initContainer 所需的这些额外权限，被 Kubernetes 官方的 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) 所禁止。这件事本身并不是主要问题；真正的问题是：取决于所用的策略引擎，为这些特殊的 initContainer 开口子要么很难，要么根本不可能。我们在 [Kyverno 社区](https://kyverno.io/community/)里几乎每周都能听到用户的抱怨，而问题最严重的似乎是那些使用 [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) 的人——那是实现 Pod Security Standards 的进程内准入控制器。这个问题已经显著到 Istio 和 Linkerd [都尝试](https://istio.io/latest/docs/setup/additional-setup/cni/)[解决它](https://linkerd.io/2.14/features/cni/)（更准确地说，是绕过它）：它们提供了另一个选项——自定义 CNI 插件。

## CNI 插件

这些 CNI 插件对很多人有效，但大体上仍然是「解决一个问题、制造另一些问题」。毕竟 iptables 规则**仍然必须**被重写，网格里**仍然必须**有某个东西负责这件事。在这两个项目里，CNI 插件都实现为一个 DaemonSet，运行特权容器在每个节点上执行这些修改，从而避免在每个 Pod 里都要有 initContainer。这确实有优点，但也有缺点。

- DaemonSet 的特权更高：它需要 hostPath 卷，并把一个配置文件和一个二进制文件复制到每个节点。
- 它要求你理解 CNI 插件，这是专门知识。
- 增加运维与自动化的复杂度。
- 会与其他 CNI 插件产生潜在冲突，因为它们彼此并不知道对方存在，而如何把多个 CNI 串起来并没有标准做法。
- 在集群水平扩容或节点重启期间会产生潜在的竞态：DaemonSet 的 Pod 可能还没启动，工作负载 Pod 就先起来了。

{{< figure src="/images/posts/cncf/718-securing-services-meshes-easier-with-kyverno/02-init-vs-cni.svg" caption="两条路线：左侧是网格自带的 initContainer（权限随 Pod 扩散），右侧是 CNI 插件 DaemonSet（权限收敛到单个 Namespace 的单个工作负载）。" >}}

## 问题的关键

但为什么「解决 initContainer 问题」本身是个问题？答案在于「排除」（exclusion）。排除——也就是如何让某些资源不适用于策略——正是区分「好的准入控制器」与「出色的准入控制器」的地方。目标是在不影响你客观上需要的东西的前提下，提供尽可能强的 Pod 安全态势。你希望能把「好的」与「坏的」分开，而你的服务网格无疑属于「好的」那一类。但就像筛子滤沙一样，你必须小心地把「好的」筛出去，只留下「坏的」。在前面那个 initContainer 例子里，你绝对不希望非服务网格的 Pod 也能添加 `NET_ADMIN` 能力，因为那会让它们对网络栈拥有不受限制的访问权，从而可以进行例如嗅探与伪装之类的操作。缩小这个漏斗口径的选项如下，从最大到最小排列。

- 在整个集群关闭 Pod 安全
  - 这显然不可行，无需进一步讨论。
- 在受影响的 Namespace 关闭 Pod 安全
  - 因为讨论的是「每个必须加入网格的 Pod 里的 initContainer」，那基本意味着你得在集群的大多数 Namespace 里关掉 Pod 安全——实际上等同于第一个选项，不可行。
- 关闭包含该检查的 profile（如果适用）
  - Pod Security Standards 被组织成称为 profile 的集合，每个 profile 包含多个 control。control 是一条关于**要检查哪些字段**、以及**哪些值允许或不允许**的规则。你可以找到包含这项检查的 profile 并整体关掉它，但这显然也关掉了同一 profile 里的其他 control。同样不理想。而且并非所有策略准入控制器都提供这种能力。
- 在所有 Pod 上关闭该 control
  - 那些申请 `NET_ADMIN` 与 `NET_RAW` 的 initContainer 违反了 [Pod Security Standards baseline profile 中的「Capabilities」control](https://kubernetes.io/docs/concepts/security/pod-security-standards/#baseline)，而 baseline 是 Pod 安全的基础 profile（restricted profile 建立在 baseline 之上）。你可以干脆对任何使用这类 initContainer 的 Pod 都不做这项检查，但这同样不行，因为那样恶意容器也可以添加 `NET_ADMIN`。你其他 control 都还在强制实施固然很好，但一刀切地停用一个 control 仍然过头了。
- 只对某个镜像关闭该 control
  - 如果能做到这一层，你已经做得不错了。你可以对匹配特定模式的镜像不做这些特权能力的检查。但我们还能做得更好。（顺便说一句，按 initContainer 的名字来判断并不完全安全，因为恶意用户可以创建一个叫 `istio-init` 的 initContainer，实际使用的镜像却是 `ubuntu:latest`。）
- 只对某个镜像、且只在 Pod 中的某个位置关闭该 control
  - 这才是我们想要的效果。我们可以把例外限制到**只**针对某个特定镜像，且**只**在 Pod 中的某个特定位置。例如，我们可以放过出现在 `initContainers[]` 数组中的 `istio/proxyv2` 镜像，但仅限 capabilities 检查这一项。如果同一个镜像出现在主 `containers[]` 列表里，整个 Pod 仍会被拒绝。

很多人在这件事上受挫，原因之一是 Pod Security Admission（PSA）。使用 PSA 时，你能做到的最细粒度就是从上面数第三条：关掉包含该检查的 profile。由于 restricted profile 包含了 baseline profile，在 Namespace 上关掉 baseline 基本等同于完全不实施 Pod 安全。正是这一限制催生了 CNI 插件方案：如果服务网格能把这些提升权限的需求集中到单个控制器（一个 DaemonSet）里，而该控制器只运行在单个 Namespace 中，那我们基本上就可以只对那一个 Namespace 做例外。

{{< figure src="/images/posts/cncf/718-securing-services-meshes-easier-with-kyverno/01-exclusion-funnel.svg" caption="排除范围的六档漏斗：PSA 只能做到第三档——关掉整个 profile；越往下越精准，但需要策略语言支持「镜像 + 字段位置」级别的条件。" >}}

## Kyverno 中的策略

在 Kyverno 中，实现 Pod Security Standards 有几种选择。第一种也是「最初」的方式，是为 Pod Security Standards 中的每个 control 写一条 `validate` 规则。Kyverno 已经提供了这样一整套策略，打包成 [Helm chart](https://github.com/kyverno/kyverno/tree/main/charts/kyverno-policies)，同时也可以作为[独立策略](https://kyverno.io/policies/?policytypes=Pod%2520Security%2520Standards%2520%28Baseline%29%2BPod%2520Security%2520Standards%2520%28Restricted%29)获取。例如，baseline profile 中的「Capabilities」control 可以在[这里](https://kyverno.io/policies/pod-security/baseline/disallow-capabilities/disallow-capabilities/)找到。用这种风格的策略，你可以做到任意细的粒度。稍微的缺点是：对于预置的 Pod Security Standards 策略，涉及这些服务网格 initContainer 时需要做一定修改。其中有些修改比较温和，有些则可能相当激进。

例如，同样一项「Capabilities」检查，为了给这些服务网格 initContainer 开口子，可能得写成下面这样。

> 由于 Kyverno 在策略编写上非常灵活，同一份声明几乎总有多种写法，所以如果你已经这么做且结果不同，不必担心。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: disallow-capabilities
spec:
  validationFailureAction: Enforce
  background: true
  rules:
    - name: adding-capabilities-service-mesh
      match:
        any:
        - resources:
            kinds:
              - Pod
      preconditions:
        all:
        - key: "{{ request.operation || 'BACKGROUND' }}"
          operator: NotEquals
          value: DELETE
      validate:
        message: >-
          Any capabilities added beyond the allowed list (AUDIT_WRITE, CHOWN, DAC_OVERRIDE, FOWNER,
          FSETID, KILL, MKNOD, NET_BIND_SERVICE, SETFCAP, SETGID, SETPCAP, SETUID, SYS_CHROOT)
          are disallowed. Service mesh initContainers may only add NET_ADMIN and NET_RAW to this list.          
        foreach:
          - list: request.object.spec.initContainers[]
            preconditions:
              all:
              - key: "{{ element.image }}"
                operator: AnyIn
                value:
                - "*/istio/proxyv2*"
                - "*/linkerd/proxy-init*"
              - key: "{{ element.securityContext.capabilities.add[] || `[]` }}"
                operator: AnyNotIn
                value: ["NET_ADMIN","NET_RAW","AUDIT_WRITE","CHOWN","DAC_OVERRIDE","FOWNER","FSETID","KILL","MKNOD","NET_BIND_SERVICE","SETFCAP","SETGID","SETPCAP","SETUID","SYS_CHROOT"]
            deny:
              conditions:
                all:
                - key: "{{ element.securityContext.capabilities.add[] || `[]` }}"
                  operator: AnyNotIn
                  value: ["AUDIT_WRITE","CHOWN","DAC_OVERRIDE","FOWNER","FSETID","KILL","MKNOD","NET_BIND_SERVICE","SETFCAP","SETGID","SETPCAP","SETUID","SYS_CHROOT",""]
          - list: request.object.spec.[ephemeralContainers, containers][]
            deny:
              conditions:
                all:
                - key: "{{ element.securityContext.capabilities.add[] || `[]` }}"
                  operator: AnyNotIn
                  value: ["AUDIT_WRITE","CHOWN","DAC_OVERRIDE","FOWNER","FSETID","KILL","MKNOD","NET_BIND_SERVICE","SETFCAP","SETGID","SETPCAP","SETUID","SYS_CHROOT",""]
```

欢迎[在 Kyverno Playground 里试一试](https://playground.kyverno.io/#/?content=N4IgDg9gNglgxgTxALhAQzDAagUwE4DOMEAdsgAQDWCAbviRAHTED0NAjADomUwkAmFAMJQArgQAu%2BAArR4CbgFscEtPzSrk3cuRJplFfjAJooUCAHcAtHAxoARjFgSYOAtwJgccLSR01TGHUXUgAxNCdRPBwAQTgQsnIAURIAMwg8OBxtcns0OEoAczwIUQEKCTxRbL9yKqg3Xx0dK119HAo1IxJCmztHZ1cCKwJ8GngcK2UCAAsc5vJFDTgZpoXmtBIENfXyVuiCUszG%2Bd3m3gECHbOF1tl%2BU50waLhSIwSrx42za9uqHG25E4IGAwDqOAAjtVJIwIF48BpiH4AD7I8gAcgAQjEhABpADiACUAPIAVQAcgARdHkAC%2BtOBXwWcPwGgyFHJEAkSShpnctRuATEHXIlKSABkkgAVJJfIVBDQdJmLNwmQoigB8VmVOhiW3ItjADicMBcbnIXRw/FyALe5AkMxwFrMlit5FgknIAAoYqTKQBJKUAfQA6oTA0kADTkIQACWJIfJ0cpOKDxKwSUJ4bF0dCCfJmcjOvIoQAytL/ZTo7j/eLxdGALK48nEqvkAvBzH%2BqlB8uErD%2BoRR8jlqWhIQxaTR0f4yvT6XSCdTkfS0lzkcATVLQbjJOJUoAlMW0NFyEYTC6LFbGCOxhMVbNyHxTUJSKo%2BPgCIs0AhyKQoL%2BXTttKQYxJSDbdhaAjAcGhIxCG9oQPaMzGO6xgSIwyrpNE%2BSrMWrQehIFDRFCbgYRA9gAFbeBhnjeMwJAvm%2BEQkJ%2BADaAC6xZPC8bymkinwCjc3xQL8wmtJQAIUMCoLkDgDTKCQGEwEs6p0gyIDcesLIIhI7LkHqCD%2BiQWkLEK1RicJexAiAABULDoawzwQAAHrQABMtmMkJVktDZ9mwDw%2BD8CwzluVYz4SF5mk%2BeJ/yAjJYLyTgim0d4USmggr5KTgLkYYaxqDG4jBdJx5CouQAAGnGVep3m%2Bdp8JsngFCGZyEjGaZzTmSKbHAh2oHgd2wJFiAA1wSGI3Ar6AbBmGEZTSAcb5otKZCGmGZZpWsogKNeaJpmi1lhWlKLTWdaLU2Lanbt/UgV2PZ9gOQ6LaO46Tq90qzjdo2jouH23SAo5rj9wKlluO6xnuUrAlxsW7PwOBbJZZyvAI/GkIJDULKYoldX5kkJSCSUKUjaVwBlEhZW%2BuX5f0JpmgQJX8PwZUVdVHG1fS9XY8yTV6S1BlbO1nXw75PUUH1IAzYGobhjKi3LYmq2pummbZjte35odgPHVKlZnbW4qXc2raLQND2Ur2mbPZrYPSu90ifVK33O/9TuA8DBuexDu7Evui2w/haGSMRkLQuRVE0YwdFwIwbE4GAjrKAiUDZe%2BrGENGaMZ5%2BHGcVpiPI11aPvAJKM3LjFdnBJUk2bJyWpTH6V4Jl6e04wBUDPxxWlRx5VohzXMafjzQ6c1rXC1you82ZpgWeQUsy3N8t20t8bK4Da0ber21HdrhJHaO3ujedxuA1dZuAxb3ZW09g5r29S7O67nsLs/b9SiDr2%2B1D/sw4DIOJBdogAOEcLIKB0CYFwIQJEFAODcAuIIcg9wlAqDUBoNAaw9AGCfJIYgVhIAPBILHNYkV04sU/GsVoOCRSOQgBFRiEhTgqTQOqQwEACj4GYBABy%2BDeFhQ8sgdgjB3IAAZRGnBPIULGNc8EhAimAVQ9gGj8huK0QhypWjAnYAAVjEWIrgMV1F7AAF5aJsnogxAA2HmuwNGiAsTogAzM4gA7HY9YGjFAWMJEkAMfihAwzFhomAFj0S2XRBYqwLknGaWMXIqw9hwmROicQkxViACcYjIxWPcuwXJ%2BjxHRKsOYQoQZSgSDAKICQQYGh0CgAAXkRqkNAogoBET4OkU4owKatypu3PKYlcaWGkK3cYDR1RJAILYKAiJSAUFaVAUYXwu4MyGCjLo1dWgDTAhBckwdxrwWLAAYmsuDbcezhpi34CUMA2yDIXVis8GAEycDqmQUslZsUcL8GJCQAChIIBclCE4NwCBJApUWXyGouwqgkBiAQfEJRRD3PIGIr48LEWchIECrk0LlmwvWFiggpJRiCwxbUHOlDCDULaLg%2Bw4gED2Fciw1SIpGUEGZa5YRjBnG6KkXgGR1xWgEAaInU4rQumRQUEJM5vTKbUxykM04ZydAkpxXioi9oqhEp0Gqg09MiqyP1esLZqq5G7KGgcuVlqQITQtfYzclzrXcCsO67gGBsCfjgeQBBPA%2BDINQSQZQqhghYJyLQiggVJJ4H4IQiAxDSE5HIcxD8tLJUWiFSarxexGGvEUHwXogiE14GYSEmyAAWdglbnGeL%2BO6yphQIBFsISUcKkAy1xOrZWjFCSnXupLaIIIcT8liPcvW5oGjGEsrKPGztEhhh6QioUBg0QLHVuyZGTdBTK26OsW47d%2B6AAcJTKmzoEKWxdVhl0wFXRkPVua90HqPdY09sVWHsINHgRgUBdH8B4SwGNwVQrtoQIw00yAaDuVEXyr4Ua0JBTjRB8tuwFX9KVVIFVYsRkWDGa8sFUyZmmHmYkL5j6FhrONdXc1Ys/hWv2VpHZ9rjl0eaGc1oFzBqMbFi8t5HyCXfJuL8/5gLgUSFBaoiFUhFAVF1cqDVpAtVyeqApsoiKyX4AoNY3RujnGVuVL0gtYAxkQFSGC6uVMvAUEJGUFwyhKQ4Fae01DBo02Zxza0aROa/hipwBKit0qmGyt2J%2BjlTKWUuV5fy%2BD7QKCcu5bE2K8qW5txpth3YBrFO4vEypij5ADVUZ7j5grZqWZiQNfRkCVybWZbtbBVjdWnVcZq9wEB0B%2BCEjcOAnAkCQEU0kBARQXXDhRCyI58zTCBJ9cjCAOAYhIV4BGz1ggM2QC5SyEo6bqAQC0iAA===)，亲自看看效果。里面有 Istio 与 Linkerd 的示例 Pod，可以试着取消注释、复制一些元素来测试。

由于 Istio 的 initContainer 比 Linkerd 的 initContainer 需要更多权限，还需要对另外几条策略做一些微调，这些策略位于 [restricted profile](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted) 中。例如，这里有一个 [Kyverno Playground 链接](https://playground.kyverno.io/#/?content=N4IgDg9gNglgxgTxALhAQzDAagUwE4DOMEAdsgAQDWCAbviRAHTED0NAjADomUwkAmFAMJQArgQAu%2BAArR4CbgFscEtPzSrk3cuRJplFPDgCOomEYC0eUSQtoCFhiTwQIE7gTA44WkjpposOoSxCQAYmgwYkYAgnAhpBQAoiQAZhB4cDja5ABGaHCUAOYuNoLkEtbZfuTWUDgEvjo6Frr6OIY2dg5OVq4SFjCSxDnN5IoacAAWTWPNaCQIs3PkrUYEEKKZDcsrzbwCjaN7Y62y/Mf%2BgTDBHZfNygQEaEUd5AB8FvdjAEo2JHwiuR7LV%2BuQhro3MCoFAIAB3HD8RjkJIwCRTfAVDHkVIwHBQfjkTzeRgEbxbNEIISkKQADwkjGsJBiBAAcqQfv1vg9xBI8jgiSoKhByAADSqiHCigA05AyWIFuPx/AIRK8cEYcBpkRI%2BAIAG0AFQAXVJ5LwlOpJDpDKZLPZJE5bml3J0xI1fDRVtUfD1RtNZLgFIkVJpOHpjJs9o5/VlC0J7sYODAGOUeEC3p1fpNZqDFpD3vDtqjbJjbld415/MFfIkIvFVVFyJO5G5CwQ0g0UjwZG5rXduxOgeDoetRcHLbtpcd/QoEuqLeaAF4ABTJ1P4DPa32EACUE5WrVXw/zo5t%2B4rK1XU4dTok%2B4qVUv5FXnokmZ3BAvNUXrRXMAmV4H04EAAEJDSGBIWDAFxaVoAAmQ0QOfHRj3NS0w3pb9FyvFcbzLe85yfH8Wy1a0s0IA85iPFcTwwscsKok5rxLW9%2Bgfec%2BzVbwmOXNcUxwNMt3Iz9sJw/t0ILTCJF4lZ8JnNwiMlZ9XwBd9t11PdZNWch/0AnBgLAiDhggaDYIQpCQBQwU83om1tLGeS7yUhccLIn1NKOEiTgk2ypIYmTrJ0JzZ0fZSSBAaUQHWTZthQdBMFwQhQgoDhuAOcpziUFQ1A0NBZj0AxwRMixIAuEgBxyN8P082ZWkKt5IOIQY1OOACXjefgIEKfBmFMprTJgiA4JoeDkHYRh4IABkm440DwIovJ84qEkGMBVFyeoCC40quJA9gAFYpqmrgrO85pWgsAAvPaQEO46ADZkPOlpVlEW72AAZk%2BgB2Z7losRQuJ%2BJIABEAEkQaEAAVHaYC4gByQ0EZ22lbv%2BvZLtyRHkZ28rlvugBOKbpXu%2BD2FJo7pp2ixYSKAB9TYJDAUQJHp%2Bo6CgJd%2BBwVI0FEKAZL4dJjjo/z7PuQJYThaQLRoKIcFeJICDgQINBSnFAjJe5VbANBciiNE8SWvY1EECtWlZJJofpmJQYAWXB1kLfIK2bZ%2BGIAHVuX4FwwF41oYgAGSD%2B4YJgeX6leco%2BagbXzqMNQAHkSCgBA7zCBWCAQSRBIoWP47kksAHFSn98gpvuELFM1uPXMcksAFUyTwChK5qdyKJN%2Br2goXJxAQXJhra/S%2B4HofaXGxhPoOuaFpN16CHqZNjlaYW3wUEixbPccq9YgiXMikBoH4H4GlirJ4qPoNJAgRQz42LYslB3m31CAgr6iuAxFzvAH4vhon8QDhiyOtd%2BV8AC%2BQA)，展示了 [require-run-as-nonroot 策略](https://kyverno.io/policies/pod-security/restricted/require-run-as-nonroot/require-run-as-nonroot/)为了豁免 `istio-init` 需要写成什么样。

像刚才展示的这些独立 Kyverno 策略提供了最大灵活性，但在 Kyverno 里还有一条更省事的路径来实现 Pod Security Standards。第二种实现方式是使用我们称之为 `validate` 风格策略的「subrule」。[在这种风格中](https://kyverno.io/docs/writing-policies/validate/#pod-security)，用 `podSecurity` 元素专门引用这些 Pod Security Standards。底层上，Kyverno 实现的正是与 Kubernetes Pod Security Admission 完全相同的库，只是换了一个「包装层」，让应用这些标准更灵活。

例如，使用这类 subrule，你可以很轻松地实施 Pod Security Standards 的整个 baseline profile，同时为这些服务网格镜像做排除，像这样。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: pod-security-standards
spec:
  background: true
  validationFailureAction: Enforce
  rules:
  - name: baseline-service-mesh
    match:
      any:
      - resources:
          kinds:
          - Pod
    validate:
      podSecurity:
        level: baseline  ## enforce the baseline profile
        version: latest  ## enforce the latest version of this profile
        exclude:         ## exclude certain controls with optionally certain images
        - controlName: Capabilities
          images:
          - "*/istio/proxyv2*"
          - "*/linkerd/proxy-init*"
```

这里的 `exclude[]` 块指定了我们一直在讨论的「Capabilities」control，`images[]` 字段则指定了应被排除的两个服务网格镜像。有了这项能力，你得到的是类似 PSA 的行为，但粒度是 PSA 根本无法实现的。

这两种选择给了你充足的空间，但它们都涉及直接修改策略本身。还存在另一种选择，可以把例外与策略本体解耦，那就是 [Policy Exception](https://kyverno.io/docs/writing-policies/exceptions/)。例如，你可以写一个 PolicyException 资源，让某个给定 Pod 免于某个策略中的某条特定规则。这对开发者自助特别有用：其他用户不必去看一眼 Kyverno 策略，就能申请例外。不过就 1.11 的现状而言，它对于服务网格 initContainer 这类场景还不够细，因此在 Kyverno 1.12 中会得到不错的升级。下一节展开。

## 1.12 中的增强

在即将发布的 Kyverno 1.12 中，我们做了一些令人兴奋的增强，让服务网格容器这类场景的排除变得更简单。

1.12 的第一项增强，是可以通过列出具体字段及其值，进一步细化 `podSecurity` subrule 的排除条件。这让你既能用简单的策略语言风格，又能下到漏斗的最底层。例如，下面展示了你将如何实施 Pod Security Standards 的整个 baseline profile，但只针对 `initContainers` 列表排除 Istio 与 Linkerd 的镜像。

```
### Coming in Kyverno 1.12 ###
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: pod-security-standards
spec:
  background: true
  validationFailureAction: Enforce
  rules:
    - name: baseline-service-mesh
      match:
        any:
          - resources:
              kinds:
                - Pod
      validate:
        podSecurity:
          level: baseline
          version: latest
          exclude:
            - controlName: Capabilities
              images:
                - "*/istio/proxyv2*"
                - "*/linkerd/proxy-init*"
              restrictedField: spec.initContainers[*].securityContext.capabilities.add
              values:
                - NET_ADMIN
                - NET_RAW
```

第二项增强是让 Policy Exception 具备 `podSecurity` 感知能力：你将可以在 PolicyException 资源中豁免特定的 control 名称。例如，下面是一个你在 Kyverno 1.12 中可以为前面的 `validate.podSecurity` subrule 创建的 PolicyException，它让你把这些排除解耦出来，但只对 `staging` Namespace 中创建的 Pod 生效。

```
### Coming in Kyverno 1.12 ###
apiVersion: kyverno.io/v2beta1
kind: PolicyException
metadata:
  name: pod-security-exception
  namespace: kyverno
spec:
  exceptions:
  - policyName: pod-security-standards
    ruleNames:
    - baseline-service-mesh
  match:
    any:
    - resources:
        namespaces:
        - staging
  podSecurity:
    - controlName: Capabilities
      images:
        - "*/istio/proxyv2*"
        - "*/linkerd/proxy-init*"
```

> 💡 **译注**：这两处增强解决的是同一个工程问题——「例外的坐标系」不匹配。策略是按「control + 镜像」描述的，而实际要放过的对象是「Pod 里 `initContainers[]` 这一段的 `capabilities.add` 字段」。1.12 之前只能在控制面整体放过，于是同一镜像出现在 `containers[]` 时也一并被放过；`restrictedField` 把例外锚定到字段路径，才真正把「镜像 + 位置」这两维闭合。PolicyException 侧加 `podSecurity` 段则是把「谁能申请例外」与「例外内容」分开，便于多租户自助。

未来还会进一步增强，使其能作用于特定容器。详见并关注[这个 issue](https://github.com/kyverno/kyverno/issues/8570)。

## 结语

本文介绍了一些关于服务网格的知识、它们为什么使用 initContainer，以及由此带来的安全问题。我们讨论了 Kyverno 能以尽可能细的粒度解决这些问题的多种方式，同时预览了下一个版本，以及这个过程将如何变得更简单。如果你还有其他问题或反馈，欢迎[联系我们](https://kyverno.io/community/#get-in-touch)。

---

## 总结

- **冲突的本质是 capability，不是网格本身**：`NET_ADMIN` / `NET_RAW` 违反 baseline 的 Capabilities control，而任何绕过手段最终都要有人去改 iptables，问题只是「谁有权改」。
- **PSA 的天花板在 profile 层**：因为 restricted 包含 baseline，在 Namespace 关掉 baseline 就等于不实施安全，所以 PSA 用户除了上 CNI 插件没有别的精细化选项。
- **Kyverno 的价值在于「例外的坐标系」可控**：`validate` 逐条写最灵活，`validate.podSecurity` 最省事，PolicyException 最适合开发者自助；三者可以组合。
- **1.12 的两个关键字段值得记住**：`restrictedField` 把例外锚定到 `spec.initContainers[*].securityContext.capabilities.add`，`podSecurity` 段让 PolicyException 能按 control 而非整条规则豁免。
- **CNI 插件不是免费的**：特权 DaemonSet、hostPath、CNI 链式调用的非标准化、节点扩缩容竞态，都是把安全边界从「每个 Pod」搬到「每个节点」后必须接受的代价。
