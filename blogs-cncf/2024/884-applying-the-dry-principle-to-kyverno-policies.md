# 把 DRY 原则用在 Kyverno 策略上

> 原文标题：Applying the DRY principle to Kyverno policies
> 原文链接：https://www.cncf.io/blog/2024/07/31/applying-the-dry-principle-to-kyverno-policies/
> 发布日期：2024-07-31
> 原文作者：Jim Bugwadia（Nirmata）

---

## 核心要点

- Kyverno 策略用 YAML 书写，因此软件工程里的 DRY（Don't Repeat Yourself）原则同样适用，重复的策略逻辑同样会带来维护成本与 bug。
- 第一招是**策略变量**：把 RFC 6902 JSON Patch 抽到 `context` 的变量里声明一次，再用 JMESPath 的 `replace_all()` 把索引 `0` 与容器类型名替换掉，为三种容器类型复用同一份 patch。
- 第二招是 **YAML 锚点与别名**：`preconditions` 用 `&pre` 声明一次，`initContainers`、`ephemeralContainers` 两处用 `*pre` 引用，删掉两份重复的前置条件。
- 去重后的 `add-resources` 策略把「为未声明 memory request 的容器补 50Mi」这条规则从三份 patch + 三份前置条件，收敛成一处 patch 模板 + 一处前置条件。
- 其它可选路径包括 Helm 模板、Kustomize 或其它 IaC 工具；作者建议按团队已有的工具链选择，而不是为去重引入新工具。

## 导读

策略即代码（Policy as Code）写多了会遇到和普通代码一样的困境：同一段逻辑在文件里抄了三遍，改一处就要记得改三处。这篇文章用 Kyverno 的 `add-resources` 策略做例子——它要给 Pod 里的普通容器、init 容器、临时容器统一补上默认内存请求，而三者的 JSON Patch 路径各不相同。作者先演示「老实复制三份」的版本，再用策略变量把 patch 抽出来复用，最后用 YAML 锚点把重复的前置条件也收掉，两次重构后策略体量明显下降、可维护性上升。

---

软件开发中的 [Don't Repeat Yourself（DRY）原则](https://en.wikipedia.org/wiki/Don%27t_repeat_yourself)主张避免重复那些很可能发生变化的代码。用可复用的抽象替代相似的代码，能让软件更易维护，也能避免 bug。

本文会展示在 Kyverno 策略里应用 DRY 原则的几种做法——Kyverno 策略是用 YAML 写的。

## 用变量实现 DRY

Kyverno 策略可以声明并复用变量。看下面这条策略：它要修改 Pod 中的多种容器类型，在容器没有声明 memory request 时补上一个。这条策略规则会遍历 `containers`、`initContainers` 和 `ephemeralContainers` 三个列表，三者的结构完全一致。

由于策略规则使用的是 RFC 6902 JSON Patch，patch 的路径取决于容器类型。这条策略规则最初的实现，是为每种容器类型各复制一份 patch：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
 name: add-resources
spec:
 background: false
 rules:
 - name: default-memory
   match:
     any:
     - resources:
         kinds:
         - Pod
         operations:
         - CREATE
   mutate:
     foreach:
     - list: request.object.spec.containers[]
       preconditions:
         all:
         - key: "{{ element.resources.requests.memory || `0` }}"
           operator: Equals
           value: 0
       patchesJson6902: |-
         - path: /spec/containers/{{elementIndex}}/resources/requests/memory
           op: add
           value: 50Mi
     - list: request.object.spec.initContainers[]
       preconditions:
         all:
         - key: "{{ element.resources.requests.memory || `0` }}"
           operator: Equals
           value: 0
       patchesJson6902: |-
         - path: /spec/initContainers/{{elementIndex}}/resources/requests/memory
           op: add
           value: 50Mi
     - list: request.object.spec.ephemeralContainers[]
       preconditions:
         all:
         - key: "{{ element.resources.requests.memory || `0` }}"
           operator: Equals
           value: 0 
       patchesJson6902: |-
         - path: /spec/ephemeralContainers/{{elementIndex}}/resources/requests/memory
           op: add
           value: 50Mi
```

这条策略能用，但 patch 被复制了三遍，每种容器类型一份。要避免这种重复，可以把 patch 抽取到一个策略变量里，然后为每种容器类型复用该变量。借助 JMESPath，索引和容器类型都可以按类型覆盖：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
 name: add-resources
spec:
 background: false
 rules:
 - name: default-memory
   match:
     any:
     - resources:
         kinds:
         - Pod
         operations:
         - CREATE
   context:
   - name: patch
     variable:
       value: |-
         - path: /spec/containers/0/resources/requests/memory
           op: add
           value: 50Mi
   mutate:
     foreach:
     - list: request.object.spec.containers[]
       preconditions:
         all:
         - key: "{{ element.resources.requests.memory || `0` }}"
           operator: Equals
           value: 0
       patchesJson6902: "{{ patch | replace_all(@, '0', '{{elementIndex}}') }}"
     - list: request.object.spec.ephemeralContainers[]
       preconditions:
         all:
         - key: "{{ element.resources.requests.memory || `0` }}"
           operator: Equals
           value: 0 
       patchesJson6902: "{{ patch | replace_all(@,'0','{{elementIndex}}') | replace_all(@,'containers','ephemeralContainers')}}"
     - list: request.object.spec.initContainers[]
       preconditions:
         all:
         - key: "{{ element.resources.requests.memory || `0` }}"
           operator: Equals
           value: 0
       patchesJson6902: "{{ patch | replace_all(@,'0','{{elementIndex}}') | replace_all(@,'containers','initContainers')}}"
```

> 💡 **译注**：这里的 `replace_all` 是 JMESPath 的字符串函数，在 Kyverno 的模板求值阶段执行，作用是把变量里那份「通用模板」就地改写成当前容器类型所需的 patch。之所以要绕这一道，是因为 Kyverno 的变量在策略加载时就已完成求值，无法在 `foreach` 中直接用模板参数化路径——用字符串替换代替参数化，是这类声明式策略语言里常见的变通手法。

下图是同一份 patch 如何通过两次字符串替换，展开成三种容器类型各自的补丁：

{{< figure src="/images/posts/cncf/884-applying-the-dry-principle-to-kyverno-policies/02-patch-expand.svg"
    caption="patch 变量在 context 中声明一次，foreach 遍历时为每个容器列表用 replace_all 替换索引与容器类型名，最终生成对应的 RFC 6902 JSON Patch。" >}}

## 用 YAML 锚点与别名实现 DRY

策略规则里另一处重复是前置条件检查。YAML 本身就支持通过[锚点与别名](https://smcleod.net/2022/11/yaml-anchors-and-aliases/)复用内容。我们可以利用这个 YAML 特性，把每种容器类型在规则逻辑里重复的前置条件去掉：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
 name: add-resources
spec:
 background: false
 rules:
 - name: default-memory
   match:
     any:
     - resources:
         kinds:
         - Pod
         operations:
         - CREATE
   context:
   - name: patch
     variable:
       value: |-
         - path: /spec/containers/0/resources/requests/memory
           op: add
           value: 50Mi
   mutate:
     foreach:
     - list: request.object.spec.containers[]
       preconditions: &pre
         all:
         - key: "{{ element.resources.requests.memory || `0` }}"
           operator: Equals
           value: 0
       patchesJson6902: "{{ patch | replace_all(@, '0', '{{elementIndex}}') }}"
     - list: request.object.spec.ephemeralContainers[]
       preconditions: *pre
       patchesJson6902: "{{ patch | replace_all(@,'0','{{elementIndex}}') | replace_all(@,'containers','ephemeralContainers')}}"
     - list: request.object.spec.initContainers[]
       preconditions: *pre
       patchesJson6902: "{{ patch | replace_all(@,'0','{{elementIndex}}') | replace_all(@,'containers','initContainers')}}"
```

`&pre` 声明了一个名为 `pre` 的锚点，后续可以用 `*pre` 引用它。在需要更大灵活性时，YAML 锚点同样允许覆盖其中的字段。

两次重构前后的对照如下：

{{< figure src="/images/posts/cncf/884-applying-the-dry-principle-to-kyverno-policies/01-dry-compare.svg"
    caption="去重前后对比：patch 与前置条件各自从三份收敛为一份，后续调整默认内存值或新增容器类型时只需改一处。" >}}

继续阅读

- Kyverno 1.12 [已发布](https://www.cncf.io/blog/2024/05/10/kyverno-1-12-released/)
- 如何为 Kubernetes [编写 YAML](https://www.cncf.io/blog/2022/03/03/how-to-write-yaml-file-for-kubernetes/)
- 如何从 Kyverno 策略[生成 K8s ValidatingAdmissionPolicies](https://www.cncf.io/blog/2024/03/29/generating-kubernetes-validatingadmissionpolicies-from-kyverno-policies/)
- 现在就注册 [KubeCon + CloudNativeCon North American 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## 结论

编码中的 DRY 原则同样适用于策略即代码。本文用了两种有力的技巧来减少那些可能需要变更的逻辑重复。Kyverno 变量可以用来抽取（或「上提」）公共部分，只声明一次；而 YAML 锚点与别名则允许复用声明。

其它实践 DRY 的手段还包括使用 Helm 模板、Kustomize 或其它 IaC 工具。

Nirmata 是 Kyverno 的创建者与维护者之一。如果你正在使用 Kyverno 并且需要帮助，欢迎联系我们。

## 总结

- **两种去重粒度不同**：策略变量解决的是「同一段 patch 因参数不同而复制」的问题，YAML 锚点解决的是「同一份结构化片段被逐字复制」的问题，两者可以叠加使用。
- **变量做的是字符串替换，不是参数化**：`replace_all` 依赖模板里刻意留下的占位符（索引 `0`、类型名 `containers`），一旦模板内容本身含有这些字面量就会误伤，写模板时要留神。
- **锚点有解析成本**：YAML 锚点只在单文件内有效，跨文件复用要靠 Helm 模板或 Kustomize；另外部分工具对锚点的支持并不完整，导入渲染链路时要先验证。
- **去重的收益在变更时兑现**：默认内存从 50Mi 调整成 100Mi、或 Kubernetes 又多了某种容器列表时，去重后的策略只需改一行，而复制版必须三处同步修改——漏改一处就是线上行为不一致。
- **不要为去重引入新工具**：能用一个变量加一对锚点解决的事，不必立刻上 Helm 或 Kustomize；方案复杂度应当与策略数量匹配。
