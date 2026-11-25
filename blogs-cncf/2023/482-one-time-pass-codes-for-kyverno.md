# 给 Kyverno 做一套一次性通行码

> 原文标题：One-time pass codes for Kyverno
> 原文链接：https://www.cncf.io/blog/2023/08/11/one-time-pass-codes-for-kyverno/
> 发布日期：2023-08-11
> 原文作者：Chip Zoller

---

## 核心要点

- 两条 ClusterPolicy 就能拼出一套自动化的例外申请机制：validate 在拦截坏 Deployment 时把 8 位随机码写进报错消息，mutate 负责把码记进 ConfigMap 并在使用后标记失效。
- 发码靠的是**监听 Kyverno 自己产生的 Event**：`reason=PolicyViolation` 且 message 含 `one-time pass code`，再用 JMESPath `split()` 从消息里切出码，追加进 ConfigMap 的 `codes` 键。
- 消费时不删码，而是原地替换成 `-<UTC 时间戳>-<用户名>`：码本身立刻失效，同时留下审计记录。
- 必须给策略加上 `spec.applyRules: One` 并把 `invalid-otp` 放在第一条，否则用户传一个无效码时会白白再生成一个新码，陷入无限发码。
- 打开 `v1/Event` 的资源过滤是这套方案的硬前提，也会明显抬高 Kyverno 的处理负载与资源占用；作者自己承认实用性有限，主要是演示 Kyverno 的灵活性。

## 导读

策略例外通常用 `exclude` 块、集中式 ConfigMap 或 Kyverno 1.9 引入的 `PolicyException` 资源来做，而 Chip Zoller 想试一个更「自动驾驶」的版本：用户被策略拦住时，报错消息里直接给他一个一次性通行码（OTP），带上这个码重试就能通过，但码只能用一次，而且谁在什么时候用过会被记下来。整套东西由两条策略组成——一条 validate 负责发码，一条 mutate 负责记账——中间靠 Kyverno 自己产生的 Event 把两段接起来。文章把 YAML、`kubectl apply` 的真实输出、ConfigMap 的前后状态都贴了出来，可以直接照着复现。作者本人也提醒：这东西偏概念验证，真实环境里还应加 RBAC 保护那个 ConfigMap。

---

现实生活中，强制的规则常常需要留例外，但得一事一议。策略也是如此。客观「坏」的行为当然应该被普遍禁止并尽可能广泛地执行，但确实存在一些合理情形，规则需要稍微弯一弯。我过去写过 Kyverno 里几种例外机制，这次想探索另一种可能：做一个某种意义上的「自动驾驶」例外系统——哪怕只是概念层面的。这篇文章里，我会分享一个自己捣鼓的小概念项目：如何用 Kyverno 实现一套一次性通行码系统来放行这些例外。它大概算不上高实用性，但能让你感受到什么是可能的，以及 Kyverno 为了支撑这种甚至有点疯狂的用例，究竟有多强大、多灵活。

如果你在读这篇文章，那你多半正在集群里跑着某种校验类（validation）策略。而且很有可能至少有一条策略处于 `Enforce` 模式——如你所知，只要资源违反策略里的一条或多条规则，它就会被拦下。在 Kyverno 里提供例外有几种方式：一种是在规则里定义 `exclude` 块，把例外列进去；另一种是在 ConfigMap 之类的其他 Kubernetes 资源里集中定义；还有一种是用 Kyverno 1.9 引入的正式 [PolicyException](https://kyverno.io/docs/writing-policies/exceptions/) 资源。这些都是很好用的机制，你应该试着用起来。但假如在某些场景下，你只想尽量少管、给一点更宽松的控制呢？假如你只是告诉开发者和用户「你可以这样绕过策略」，但同时保留某种准入系统呢？我想在这个点子上玩一玩，看看能不能给 Kyverno 做一个类似[一次性密码](https://en.wikipedia.org/wiki/One-time_password)的系统。结果发现，凭借 Kyverno 惊人的灵活性和能力，这件事不仅能做成，而且真的不难！

说到底，思路是这样的：当用户的资源被某条 validate 规则拦住时，回给他一个唯一的一次性通行码（OTP），同时确保这个码的生成和使用都被记录下来以便审计。当然，还要保证任何码都不会被重复使用。

结合几条分别用到 validate 和「针对既有资源的 mutate」的 Kyverno 策略，这一切都能实现。我期望的完整事件序列如下图所示。

{{< figure src="/images/posts/cncf/482-one-time-pass-codes-for-kyverno/01-otp-flow.svg"
    caption="闭环的四步：坏资源被 host-namespaces-otp 拦下并在消息里放码 → Event 触发 add-otp 把码写进 ConfigMap → 用户带 otp 标签重试 → manage-otp 给该码补上时间戳与用户名使其失效。" >}}

下面讲讲怎么把它搭起来。

首先需要一个我称之为 `platform` 的命名空间，用来放那个充当 OTP 流水账的 ConfigMap。显然，如果因为某种原因你真想在「真实」环境里实现这套东西，一定要用 RBAC 保护它，别让普通用户读到。这个 ConfigMap 有一个叫 `codes` 的键，里面放了几个初始码，让你对格式和内容有个概念。

```
apiVersion: v1
kind: ConfigMap
metadata:
  name: otp
  namespace: platform
data:
  codes: |-
    - ua8v92pg
    - 9akvm2o7
```

接下来要创建校验规则。这条策略里有两个规则。

1. `invalid-otp` 规则是通用的，不绑定任何特定规则或其他策略。它只检查那些设置了 `otp` 标签的 Deployment 在创建时，这个码是否还没被消费过。这个后面会派上用场。
2. `host-namespaces-otp` 规则其实就是 Kyverno 策略库里[一条现成的 Pod Security Standards 规则](https://kyverno.io/policies/pod-security/baseline/disallow-host-namespaces/disallow-host-namespaces/)，只做了轻微改动，让它从前面提到的 ConfigMap 里查询码。你会看到 OTP 码实际上是在这条规则的 `message` 字段里生成的。这一点很重要，因为下一阶段我们要把这部分信息采集出来，作为 ConfigMap 的输入驱动。

另外注意，我在这条策略里用了 `spec.applyRules: One`，并把 `invalid-otp` 排在前面。这是为了在用户指定了无效码或已经用过的码时，避免又生成一个新码。虽然只要有任何 Deployment 违反 `host-namespaces-otp` 规则，OTP 码就会被自动生成，但我们只希望在这个用户本来就没打算提供码的时候才生成。

完整的校验策略如下。

```
apiVersion: kyverno.io/v2beta1
kind: ClusterPolicy
metadata:
  name: disallow-host-namespaces-otp
spec:
  validationFailureAction: Enforce
  background: false
  applyRules: One
  rules:
    - name: invalid-otp
      match:
        any:
        - resources:
            kinds:
              - Deployment
            operations:
              - CREATE
            selector:
              matchLabels:
                otp: "?*"
      context:
      - name: otp
        configMap:
          name: otp
          namespace: platform
      preconditions:
        all:
        - key: "{{ request.object.metadata.labels.otp }}"
          operator: AnyNotIn
          value: "{{ parse_yaml(otp.data.codes) }}"
      validate:
        message: The code {{ request.object.metadata.labels.otp }} is invalid or has already been used.
        deny: {}
    - name: host-namespaces-otp
      match:
        any:
        - resources:
            kinds:
              - Deployment
            operations:
              - CREATE
      context:
      - name: otp
        configMap:
          name: otp
          namespace: platform
      preconditions:
        all:
        - key: "{{ request.object.metadata.labels.otp || '' }}"
          operator: AnyNotIn
          value: "{{ parse_yaml(otp.data.codes) }}"
      validate:
        message: >-
          Sharing the host namespaces is disallowed. The fields spec.hostNetwork,
          spec.hostIPC, and spec.hostPID must be unset or set to `false`. To get around this,
          you may use a one-time pass code "{{ random('[0-9a-z]{8}') }}" assigned as the value of
          a label with key "otp". Use of this code will be recorded along with your username.          
        pattern:
          spec:
            template:
              spec:
                =(hostPID): false
                =(hostIPC): false
                =(hostNetwork): false
```

这里的净效果是：如果用户试图创建一个「坏」Deployment（违反 `host-namespaces-otp` 规则），它会被拦下，但返回的报错消息里带着 OTP 码以及使用方式。同时注意我在消息里警告了：一旦使用这个码，它会被记录下来用于审计。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: busybox
  namespace: default
  labels:
    app: busybox
spec:
  replicas: 1
  selector:
    matchLabels:
      app: busybox
  template:
    metadata:
      labels:
        app: busybox
    spec:
      hostIPC: true
      containers:
      - image: busybox:1.28
        name: busybox
        command: ["sleep", "9999"]
```

```
$ kubectl apply -f baddeploy.yaml 
Error from server: error when creating "baddeploy.yaml": admission webhook "validate.kyverno.svc-fail" denied the request: 

resource Deployment/default/busybox was blocked due to the following policies 

disallow-host-namespaces-otp:
  host-namespaces-otp: 'validation error: Sharing the host namespaces is disallowed.
    The fields spec.hostNetwork, spec.hostIPC, and spec.hostPID must be unset or set
    to `false`. To get around this, you may use a one-time pass code "ee4co4k8" assigned
    as the value of a label with key "otp". Use of this code will be recorded along
    with your username. rule host-namespaces-otp failed at path /spec/template/spec/hostIPC/'
```

接下来要实现 ConfigMap 的管理机制，让 OTP 码在需要时被加入、在首次使用后被处理掉。这是最有趣的部分。我解释一下它是怎么工作的。

第一，在 `add-otp` 规则里，为了把 OTP 码动态加进 ConfigMap，我们从 Kyverno 在资源被拦截时产生的 Event 中把它解析出来。这个 Event——就是一个标准的 Kubernetes v1 Event——包含的消息里带着我们前面看到的 OTP。既然 Kyverno 能匹配这些 Event（你需要调整[资源过滤器](https://kyverno.io/docs/installation/customization/#resource-filters)来允许这一点），我们就可以用这个特定的 Event 作为触发条件，对 ConfigMap 执行 mutate-existing 规则。

> 注意：如果你去掉 Event 资源过滤器，Kyverno 的处理负载会上升，相应地也需要更多资源。

从消息里提取到 OTP 码之后，我们就可以把它追加到 ConfigMap 里。

第二，在 `manage-otp` 规则里，我们监听那些设置了 `otp` 标签的 Deployment 的创建，如果该值有效，就修改它在 ConfigMap 中的条目，记录时间戳以及消费它的用户是谁。这一手有双重作用：因为这条信息被追加进去了，码本身就失效了。这比直接把码从列表里删掉要好得多。

下面是把两条规则放在一起的第二条策略。

```
apiVersion: kyverno.io/v2beta1
kind: ClusterPolicy
metadata:
  name: manage-otp-list
spec:
  rules:
  - name: add-otp
    match:
      any:
      - resources:
          kinds:
            - v1/Event
          names:
            - "disallow-host-namespaces-otp.?*"
    preconditions:
      all:
      - key: "{{ request.object.reason }}"
        operator: Equals
        value: PolicyViolation
      - key: "{{ contains(request.object.message, 'one-time pass code') }}"
        operator: Equals
        value: true
    context:
    - name: otp
      variable:
        jmesPath: split(request.object.message,'"') | [1]
    mutate:
      targets:
        - apiVersion: v1
          kind: ConfigMap
          name: otp
          namespace: platform
      patchStrategicMerge:
        data:
          codes: |-
            {{ @ }}
            - {{ otp }}            
  - name: manage-otp
    match:
      any:
      - resources:
          kinds:
            - Deployment
          operations:
            - CREATE
          selector:
            matchLabels:
              otp: "?*"
    context:
    - name: otp
      configMap:
        name: otp
        namespace: platform
    preconditions:
      all:
      - key: "{{ request.object.metadata.labels.otp }}"
        operator: AnyIn
        value: "{{ parse_yaml(otp.data.codes) }}"
    mutate:
      targets:
        - apiVersion: v1
          kind: ConfigMap
          name: otp
          namespace: platform
          context:
          - name: used
            variable:
              jmesPath: replace_all(target.data.codes,'{{request.object.metadata.labels.otp}}','{{request.object.metadata.labels.otp}}-{{time_now_utc()}}-{{request.userInfo.username}}')
      patchStrategicMerge:
        data:
          codes: |-
                        {{ used }}
```

拿前面拿到的码，用一个 Deployment 试试。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: busybox
  namespace: default
  labels:
    app: busybox
    otp: 1t1h360g
spec:
  replicas: 1
  selector:
    matchLabels:
      app: busybox
  template:
    metadata:
      labels:
        app: busybox
    spec:
      hostIPC: true
      containers:
      - image: busybox:1.28
        name: busybox
        command: ["sleep", "9999"]
```

当一个有效码被消费时，Kyverno 会把 ConfigMap 从这样

```
apiVersion: v1
kind: ConfigMap
metadata:
  name: otp
  namespace: platform
data:
  codes: |-
    - ua8v92pg
    - 9akvm2o7
    - 1t1h360g
```

更新成这样

```
apiVersion: v1
kind: ConfigMap
metadata:
  name: otp
  namespace: platform
data:
  codes: |-
    - ua8v92pg
    - 9akvm2o7
    - 1t1h360g-2023-06-21T15:04:59Z-czoller
```

> 💡 **译注**：为什么用「追加后缀」而不是「删除该行」来实现一次性？因为后续的 `AnyNotIn` / `AnyIn` 判断都是拿标签值与 `parse_yaml(codes)` 得到的列表做**精确相等**比较。把 `1t1h360g` 改成 `1t1h360g-<时间>-<用户>` 之后，列表里就再没有一项等于原文，校验自然失败——一线多用：既失效，又留下了「谁在什么时候用过」的审计记录。

好，我们来端到端跑一遍，看看整套东西怎么工作！

创建一个「坏」Deployment。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: busybox
  namespace: default
  labels:
    app: busybox
spec:
  replicas: 1
  selector:
    matchLabels:
      app: busybox
  template:
    metadata:
      labels:
        app: busybox
    spec:
      hostIPC: true
      containers:
      - image: busybox:1.28
        name: busybox
        command: ["sleep", "9999"]
```

```
$ kubectl apply -f baddeploy.yaml 
Error from server: error when creating "baddeploy.yaml": admission webhook "validate.kyverno.svc-fail" denied the request: 

resource Deployment/default/busybox was blocked due to the following policies 

disallow-host-namespaces-otp:
  host-namespaces-otp: 'validation error: Sharing the host namespaces is disallowed.
    The fields spec.hostNetwork, spec.hostIPC, and spec.hostPID must be unset or set
    to `false`. To get around this, you may use a one-time pass code "uq1s17g8" assigned
    as the value of a label with key "otp". Use of this code will be recorded along
    with your username. rule host-namespaces-otp failed at path /spec/template/spec/hostIPC/'
```

我们就用刚拿到的 `uq1s17g8`。

我把同一个「坏」Deployment 拿过来，把这个码设为名为 `otp` 的标签的值。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: busybox
  namespace: default
  labels:
    app: busybox
    otp: uq1s17g8
spec:
  replicas: 1
  selector:
    matchLabels:
      app: busybox
  template:
    metadata:
      labels:
        app: busybox
    spec:
      hostIPC: true
      containers:
      - image: busybox:1.28
        name: busybox
        command: ["sleep", "9999"]
```

```
$ kubectl apply -f baddeploy.yaml 
deployment.apps/busybox created
```

我们再确认一下别人无法把同一个码用第二次，所以把刚创建的 Deployment 删掉。

```
$ kubectl delete deploy busybox
deployment.apps "busybox" deleted
```

然后再尝试创建完全相同的 Deployment。

```
$ kubectl apply -f baddeploy.yaml 
Error from server: error when creating "baddeploy.yaml": admission webhook "validate.kyverno.svc-fail" denied the request: 

resource Deployment/default/busybox was blocked due to the following policies 

disallow-host-namespaces-otp:
  invalid-otp: The code uq1s17g8 is invalid or has already been used.
```

可以看到，同一个码 `uq1s17g8` 现在被判定为无效，因为它之前已经被用过一次了。

作为有特权的集群管理员，我们还可以查一下 `otp` 这个 ConfigMap，看看某个码是谁、在什么时候用的。

```
$ kubectl -n platform get cm otp -o yaml
apiVersion: v1
data:
  codes: |-
    - ua8v92pg
    - 9akvm2o7
    - 1t1h360g-2023-06-21T15:04:59Z-czoller
    - uq1s17g8-2023-06-21T15:10:18Z-jdoe
kind: ConfigMap
metadata:
  annotations:
    policies.kyverno.io/last-applied-patches: |
      manage-otp.manage-otp-list.kyverno.io: replaced /data/codes
  creationTimestamp: "2023-06-20T13:01:27Z"
  name: otp
  namespace: platform
  resourceVersion: "5147565"
  uid: ed2cce4e-6cf4-4309-b2cc-a2c45493ef4e
```

就这样，你有了一套属于自己的、自管理且可审计的 Kyverno OTP 系统。

尽管这个概念在真实世界里大概不太实用，但仅仅为了验证它是否可行而做实验，我觉得挺有意思。谁知道呢，说不定你们当中真有人能用上！

## 总结

1. **发码与记账可以拆成两条策略：** 一条 validate 在 `message` 里用 `random('[0-9a-z]{8}')` 生成码，另一条 mutate 监听 Event 把码写进 ConfigMap。两条策略之间不靠共享状态，只靠 Kubernetes 的 Event 传递消息。
2. **`applyRules: One` 决定语义：** 一旦某条规则命中，后续规则不再评估。因此 `invalid-otp` 必须排第一，否则用户传了无效码也会被再发一个新码。
3. **失效靠「精确相等」的副作用：** 追加 `-时间戳-用户名` 之后，标签值不再等于列表里任何一项，`AnyNotIn` / `AnyIn` 判断自然翻转，同时留下审计线索。
4. **成本明码标价：** 需要打开 `v1/Event` 资源过滤，Kyverno 要处理的事件量随之上升，资源占用也会上升。
5. **这不是生产方案：** 作者明确说偏概念验证；真要用，至少得给 `platform` 命名空间的 ConfigMap 加上 RBAC，别让被策略约束的人读得到全部码。
