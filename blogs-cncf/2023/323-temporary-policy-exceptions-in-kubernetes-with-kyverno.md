# 用 Kyverno 在 Kubernetes 中实现临时策略例外

> 原文标题：Temporary policy exceptions in Kubernetes with Kyverno
> 原文链接：https://www.cncf.io/blog/2023/03/01/temporary-policy-exceptions-in-kubernetes-with-kyverno/
> 发布日期：2023-03-01
> 原文作者：Chip Zoller

---

## 核心要点

- Kyverno 1.9 引入的 Policy Exception 把「例外」从策略里解耦成独立资源：申请例外的人不需要看得到、也改不了策略本身。
- 但 break-glass 场景的例外必须短命。组合 Kyverno 1.9 的 cleanup policy 与 generate 规则，可以给每条 PolicyException 自动生成一条 4 小时后执行的 ClusterCleanupPolicy。
- 落地只需两处授权：用 ClusterRole aggregation 追加「创建 ClusterCleanupPolicy」和「删除 PolicyException」两个权限，不必改动任何现成 ClusterRole。
- TTL 由 `time_add('{{ time_now_utc() }}','4h') | time_to_cron(@)` 算出 cron 表达式，名称里拼 `random('[0-9a-z]{8}')` 保证唯一，清理策略的 `match` 只命中这一条例外。
- 例外本身也要限制形状：PolicyException 只是普通自定义资源，可以对它施加 Kyverno validate 规则，挡住「一条例外豁免所有 Pod」这种等于取消策略的写法。
- 到期后由 Kyverno 的 cleanup 控制器删除例外，策略自动恢复原状，全程不需要人工回来收尾。

## 导读

策略引擎的通病是「一刀切」：要么全集群强制，要么给某人开个永久的洞。Kyverno 1.9 的 Policy Exception 把洞变成了一种独立、可审计、可被策略约束的资源，但「例外活多久」这件事它不负责。这篇文章补上了最后一块：用 generate 规则在例外被创建的瞬间，顺手生成一条只针对它的定时清理策略，让例外自带过期时间。真正的看点不是那段 YAML，而是背后的思路——把「过期」实现成「另一个资源的状态」，而不是在例外上塞一个 `expireAt` 字段。读完你应该能照着搭一套自己的 break-glass 流程。

---

[近期发布的 Kyverno 1.9](https://nirmata.com/2023/02/02/kyverno-v1-9-0-exceptions-cleanup-and-more/) 里有一个很棒的新特性，我们称之为 [Policy Exceptions](https://kyverno.io/docs/writing-policies/exceptions/)，它把策略本身与策略所应用的工作负载解耦。但如果你只想在很短的一段时间内启用策略例外呢？下面我会演示如何把策略例外与 Kyverno 的其他特性结合起来——比如新的清理策略（cleanup policies）和面向时间的 JMESPath 过滤器——为你的例外做一套自定义的过期时间系统。

Policy Exception 是一种让「哪些资源被排除在策略作用域之外」这件事更可控的方式，但最重要的是，它让策略与这些排除项解耦。有了 Policy Exception，策略作者可以是一个团队，申请例外的人可以是另一个团队。授予例外可以通过一个独立资源完成，不需要修改策略本身。这带来了非常强大而灵活的作用域控制，对运维团队和其他 Kubernetes 用户也是一种助力——他们可以（在你设定的控制之下）创建例外，而整个流程彼此独立。他们甚至不需要有权限查看自己正在为其编写例外的那些策略。

这种能力对多个团队都是福音。但如果你确实想让「普通」Kubernetes 用户在一次性或特殊情况下创建策略例外（想想断电这类 break-glass 场景），这些例外就应当是短命的。举个例子：假设你有一条[禁止 Pod 使用 host namespaces 的策略](https://kyverno.io/policies/pod-security/baseline/disallow-host-namespaces/disallow-host-namespaces/)。这条策略对集群整体安全很重要。但可能存在这样的情况：需要临时解除这一限制，而且只针对某个非常具体的资源，比如一个需要访问底层主机的排障 Pod。这可以是让该 Pod 通过策略的正当理由。但问题一旦解决，这个例外就不再需要，理应被移除。这时 Kyverno 1.9 的另一个开创性特性就派上用场了：[cleanup policies](https://kyverno.io/docs/writing-policies/cleanup/)。

Cleanup policy 让 Kyverno 可以按照细粒度的选择条件、以周期性时间删除资源。由于 cleanup policy 只是另一种自定义资源，Kyverno 的 [generate 规则](https://kyverno.io/docs/writing-policies/generate/) 就能像创建其他 Kubernetes 资源一样创建它。我会在后续文章里更深入地介绍 cleanup policy。

Policy Exception 是一个新的 alpha 级特性，你需要在 Kyverno 1.9 运行起来之后先启用它。关于要传哪个参数，见[文档](https://kyverno.io/docs/writing-policies/exceptions/)。启用之后，除非你也用了 `--exceptionNamespace` 参数来限制 Policy Exception 只能在哪些命名空间创建，否则它们是集群范围可用的。在这种情况下，你首先要决定的是：如何对「允许 Policy Exception 进入集群」这一过程做闸门控制，文档里列出了几种可能。最低限度，它应当由 Kubernetes RBAC 控制。也可以把 GitOps 系统与流程当作一种审批工作流来用。另一个很自然的诉求，是限制 Policy Exception 能长成什么样。由于 Policy Exception 可以作用于多条策略、多条规则，并且可以使用 [match/exclude 块](https://kyverno.io/docs/writing-policies/match-exclude/)的全部能力，你大概会想确定在你的环境里例外必须多具体。举个例子：允许一个开发者创建一条「让所有 Pod 都豁免某个匹配所有 Pod 的 ClusterPolicy」的例外，显然没有意义。这样的例外基本上等于否定了那条策略的存在。既然 Policy Exception 只是一个普通的 Kubernetes 自定义资源，你就可以对它施加 Kyverno 的 [validate 规则](https://kyverno.io/docs/writing-policies/validate/)。[这里有个示例](https://kyverno.io/policies/other/policy-for-exceptions/policy-for-exceptions/)，里面包含若干条独立的规则，你可以挑出对自己有意义的那些。

程序上的事情理清了，我们就可以开始创建实现 Policy Exception 过期时间所需的组件了。完整方案如下所示。工作流是这样的：

1. 用户在 `falcon-dev` 命名空间中创建一个 Policy Exception。
2. 通过校验（如果有的话）后，它被持久化到集群中。
3. Kyverno 观察到这次创建，并做出响应：生成一个 ClusterCleanupPolicy，设置为从现在起四小时后删除这个 Policy Exception。
4. 到达过期时间后，Kyverno 删除该 Policy Exception。

下图示意这条链路上四个角色的先后关系：

{{< figure src="/images/posts/cncf/323-temporary-policy-exceptions-in-kubernetes-with-kyverno/01-exception-lifecycle.svg"
    caption="例外从创建到回收的全过程：generate 规则在 PolicyException 落地时生成一条只匹配它的 ClusterCleanupPolicy，cleanup 控制器按 cron 到期删除，策略随之恢复。" >}}

首先我们需要给 Kyverno 追加一些权限，让它既能创建清理策略、又能删除 Policy Exception。由于 Kyverno 使用 ClusterRole 聚合（aggregation），这个过程简单高效，不需要修改任何现成的 ClusterRole。

```
# allow a Kyverno generate rule to create ClusterCleanupPolicies
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  labels:
    app.kubernetes.io/instance: kyverno
    app.kubernetes.io/name: kyverno
    app: kyverno
  name: kyverno:create-cleanups
rules:
- apiGroups:
  - kyverno.io
  resources:
  - clustercleanuppolicies
  verbs:
  - create
  - get
  - list
  - update
  - delete
---
# allow the Kyverno cleanup controller to remove PolicyExceptions
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  labels:
    app.kubernetes.io/component: cleanup-controller
    app.kubernetes.io/instance: kyverno
    app.kubernetes.io/name: kyverno-cleanup-controller
  name: kyverno:cleanup-controller-polex
rules:
- apiGroups:
  - kyverno.io
  resources:
  - policyexceptions
  verbs:
  - list
  - delete
```

要做实际的活，我们用一条 generate 规则来替我们创建 ClusterCleanupPolicy。ClusterCleanupPolicy 是集群作用域的，允许 Kyverno 删除集群中任何位置的任何资源。我们来逐步分析下面这条策略。

当任何 PolicyException 进来时，Kyverno 会生成一个 ClusterCleanupPolicy，名字由三部分组成：创建该 Policy Exception 的命名空间名、Policy Exception 自身的名字，以及一个 8 字符长的随机字符串以增加唯一性。由于清理策略要求 cron 格式的 schedule，Kyverno 会取当前时间加上四小时，把最终时间转换成 cron 格式。同时会往 ClusterCleanupPolicy 上写一个标签，便于识别；并且它的 match 只命中流量开始时创建的那一条具体 Policy Exception。

```
apiVersion: kyverno.io/v2beta1
kind: ClusterPolicy
metadata:
  name: automate-cleanup
spec:
  background: false
  rules:
  - name: cleanup-polex
    match:
      any:
      - resources:
          kinds:
          - PolicyException
    generate:
      apiVersion: kyverno.io/v2alpha1
      kind: ClusterCleanupPolicy
      name: polex-{{ request.namespace }}-{{ request.object.metadata.name }}-{{ random('[0-9a-z]{8}') }}
      synchronize: false
      data:
        metadata:
          labels:
            kyverno.io/automated: "true"
        spec:
          schedule: "{{ time_add('{{ time_now_utc() }}','4h') | time_to_cron(@) }}"
          match:
            any:
            - resources:
                kinds:
                - PolicyException
                namespaces:
                - "{{ request.namespace }}"
                names:
                - "{{ request.object.metadata.name }}"
```

现在一切就绪，我们创建一些 Policy Exception 来测试。我要创建下面这一条：允许 `falcon-dev` 命名空间中一个名为 `emergency-busybox`、由用户 `chip` 创建的特定 Pod，豁免 `disallow-host-namespaces` ClusterPolicy 里的 `host-namespaces` 规则。

```
apiVersion: kyverno.io/v2alpha1
kind: PolicyException
metadata:
  name: emergency-busybox
  namespace: falcon-dev
spec:
  exceptions:
  - policyName: disallow-host-namespaces
    ruleNames:
    - host-namespaces
  match:
    any:
    - resources:
        kinds:
        - Pod
        names:
        - emergency-busybox
        namespaces:
        - falcon-dev
      subjects:
      - kind: User
        name: chip
```

作为用户，我现在可以创建那个本来会被拦下的 Pod 了。

```
$ kubectl -n falcon-dev run emergency-busybox --image busybox:1.28 --overrides '{"spec":{"hostPID": true}}' -- sleep 1d

pod/emergency-busybox created
```

我们查一下 ClusterCleanupPolicy 的数量，看看发生了什么。

```
$ kubectl get clustercleanuppolicies

NAME                                          SCHEDULE       AGE
polex-falcon-dev-emergency-busybox-y8mnuyyb   24 19 11 2 6   87s
```

太好了！可以看到它为我们生成了一个像样的 ClusterCleanupPolicy。我们来看它的内容。

```
apiVersion: kyverno.io/v2alpha1
kind: ClusterCleanupPolicy
metadata:
  creationTimestamp: "2023-02-11T15:24:31Z"
  generation: 1
  labels:
    app.kubernetes.io/managed-by: kyverno
    kyverno.io/automated: "true"
    kyverno.io/generated-by-kind: PolicyException
    kyverno.io/generated-by-name: emergency-busybox
    kyverno.io/generated-by-namespace: falcon-dev
    policy.kyverno.io/gr-name: ur-dpfvn
    policy.kyverno.io/policy-name: automate-cleanup
    policy.kyverno.io/synchronize: disable
  name: polex-falcon-dev-emergency-busybox-y8mnuyyb
  resourceVersion: "1601278"
  uid: 8323279e-18a2-41f6-afc7-44a74db8f240
spec:
  match:
    any:
    - resources:
        kinds:
        - PolicyException
        names:
        - emergency-busybox
        namespaces:
        - falcon-dev
  schedule: 24 19 11 2 6
```

可以看到，这个清理策略的内容是按照规则里的模板信息生成的。注意这里的 schedule 就是四小时之后（由 UTC 时间转换而来）。

至此，剩下的就是让你的用户去做他们的排障工作、你继续忙自己的事。到达过期时间后，Kyverno 会删除这个 Policy Exception，于是这些指定名字的 Pod 再也不能绕过规则，你的策略恢复到先前的状态，而你全程一根手指都没动过。

到这一步，你可以想象不仅 Policy Exception 本身有多有用，其他多种 Kyverno 能力也可以被组合起来，真正改善你作为平台工程师的日常。工具箱里有这样的工具，只要你能想到，几乎没有做不到的事。

> 💡 **译注**：为什么用「生成一条 cleanup policy」来实现过期，而不是在 PolicyException 上加一个 `expireAt` 字段？因为这个特性的目标是**让申请例外的人不能决定例外活多久**。如果把过期时间做成例外资源自身的字段，创建者就能把 `expireAt` 填成十年后，闸门等于形同虚设。改成由平台团队维护的 ClusterPolicy 统一生成清理策略，TTL 就从「申请者的输入」变成了「平台方的策略」——申请者只能决定「要豁免什么」，决定不了「豁免多久」。附带的好处是清理逻辑复用 Kyverno 已有的 cleanup 机制，不需要在 admission webhook 里做定时器。

---

## 总结

- **Policy Exception 解决的是「谁有权开洞」，cleanup policy 解决的是「洞什么时候自动封上」。** 两者是正交的能力，组合起来才构成一套完整的 break-glass 流程：前者解耦策略与例外，后者给例外加生命周期。
- **授权要提前想清楚，而不是等出事再补。** 除了给 Kyverno 加创建 ClusterCleanupPolicy、删除 PolicyException 的权限（通过 ClusterRole aggregation，不动现成 ClusterRole），更关键的是限制「谁能创建例外」——RBAC、GitOps 审批流，至少要有一样。
- **例外的形状同样是一个攻击面。** 一条匹配所有 Pod 的例外等于删掉策略本身，所以要用 validate 规则约束 PolicyException 的 spec：限定 policyName/ruleNames、限定 subjects、限制 match 范围。Kyverno 官方给了可挑选的规则集。
- **cron 是这套方案的粒度下限。** `time_to_cron` 把「现在 + 4 小时」压成分钟级的 cron 表达式，因此过期精度是分钟；如果业务需要秒级失效，得换别的机制（例如在例外上写时间戳，再用一条策略周期性校验并删除）。
- **注意版本状态。** 文章写作时 Policy Exception 是 v2alpha1 的 alpha 特性，需要显式开启 feature flag，且 `ClusterCleanupPolicy` 也属于 v2alpha1；升级 Kyverno 前务必确认 API 版本是否变化，别把生产流程建在 alpha API 上却不跟进 release notes。
