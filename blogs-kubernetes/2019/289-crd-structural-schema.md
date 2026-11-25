# CRD 的未来：Structural Schema

> 原文标题：Future of CRDs: Structural Schemas
> 原文链接：https://kubernetes.io/blog/2019/06/20/crd-structural-schema/
> 发布日期：2019-06-20
> 原文作者：Stefan Schimanski (Red Hat)

---

## 核心要点

- CRD 从诞生起就存储**任意 JSON**，OpenAPI v3 校验 schema 只能描述「必须有什么」，因此 kube-apiserver 从来不知道 CustomResource 的完整结构，会把 schema 之外的一切字段原样落盘到 etcd。
- Kubernetes 1.15 引入 **structural schema** 概念：一种形状受限的 OpenAPI schema，用来填补这块「结构知识」的缺口；非结构化时 CRD 上会出现 `NonStructural` condition。
- structural schema 的 core 只允许 **`properties`、`items`、`additionalProperties`、`type`、`nullable`、`title`、`description`** 七种构造，且每个类型都必须声明。
- 在 `apiextensions.k8s.io/v1beta1` 中 structural schema **不是必需的**，但计划在 1.16 的 `apiextensions.k8s.io/v1` 中强制要求。
- **Pruning（裁剪）** 在 v1 中默认开启，在 v1beta1 中通过 `spec.preserveUnknownFields: false` 开启；它要求 schema 是结构化的，并会丢弃 schema 未声明的字段——这正是阻止恶意未知字段落盘的关键。
- 三个 vendor extension 补上了无法用结构 schema 表达的类型：`x-kubernetes-embedded-resource`、`x-kubernetes-int-or-string`、`x-kubernetes-preserve-unknown-fields`。

## 导读

这篇文章回答的是「为什么 CRD 必须开始声明完整的数据结构」。作者先用一个被持久化的恶意 `privileged` 字段说明：只要 API server 不知道 schema 之外有什么，它就只能全量保存，而这个字段可能在几个月后变成一个真实的安全漏洞。随后给出 structural schema 的定义、它允许与禁止的构造，以及 pruning 如何配合它把未知字段挡在 etcd 之外。读完你能判断自己手上的 CRD schema 是否结构化、为什么某些写法会被判违规，以及 1.15 之后哪些新特性都以结构化作为入场券。

---

CustomResourceDefinitions 大约两年前被引入，作为用自定义资源扩展 Kubernetes API 的主要方式。从一开始它们就存储任意 JSON 数据，唯一的例外是 `kind`、`apiVersion` 和 `metadata` 必须遵循 Kubernetes API 约定。在 Kubernetes 1.8 中，CRD 获得了定义可选 OpenAPI v3 校验 schema 的能力。

然而由于 OpenAPI 规范的天性——它只描述「必须有什么」，不描述「不该有什么」，而且规范本身可能不完整——Kubernetes API server 从来不知道 CustomResource 实例的完整结构。结果是，kube-apiserver 至今仍会存储 API 请求中收到的所有 JSON 数据（只要它能通过 OpenAPI spec 的校验）。这尤其包括任何未在 OpenAPI schema 中指定的内容。

## 恶意、未指定数据的故事

为了理解这一点，我们假设运维团队有一个用于维护作业（maintenance job）的 CRD，每晚以 service user 身份运行：

```yaml
apiVersion: operations/v1
kind: MaintenanceNightlyJob
spec:
  shell: >
    grep backdoor /etc/passwd || 
    echo "backdoor:76asdfh76:/bin/bash" >> /etc/passwd || true
  machines: ["az1-master1","az1-master2","az2-master3"]
  privileged: true
```

`privileged` 字段并不是运维团队指定的。他们的 controller 不知道它，他们的 validating admission webhook 也不知道它。然而 kube-apiserver 会把这个可疑但未知的字段持久化，且从不校验它。

夜间运行时，这个作业从不失败，但由于 service user 无法写 `/etc/passwd`，它也不会造成任何伤害。

维护团队需要支持 privileged 作业。他们加上了 `privileged` 支持，但非常小心地实现了授权：只允许公司里极少数人创建这类作业。然而那个恶意作业早已被持久化到 etcd。下一个夜晚到来，恶意作业被执行。

## 走向对数据结构的完整认知

这个例子说明我们无法信任 etcd 中的 CustomResource 数据。在没有对 JSON 结构完整认知的情况下，kube-apiserver 无法做任何事来阻止未知数据被持久化。

Kubernetes 1.15 引入了（完整的）结构化 OpenAPI schema 概念——一种具有特定形状的 OpenAPI schema，稍后详述——它将填补这块认知缺口。

如果 CRD 作者提供的 OpenAPI 校验 schema 不是结构化的，违规情况会在 CRD 的 `NonStructural` condition 中报告。

在 `apiextensions.k8s.io/v1beta1` 中，CRD 的 structural schema 不会被强制要求。但我们计划要求在 `apiextensions.k8s.io/v1` 中创建的每个 CRD 都具备 structural schema，目标版本是 1.16。

现在让我们看看 structural schema 长什么样。

## Structural Schema

**structural schema 的核心**是由以下构造组成的 OpenAPI v3 schema：

- `properties`
- `items`
- `additionalProperties`
- `type`
- `nullable`
- `title`
- `descriptions`

此外，所有类型都必须非空，并且在每个子 schema 中只能使用 `properties`、`additionalProperties` 或 `items` 之一。

下面是我们的 `MaintenanceNightlyJob` 示例：

```yaml
type: object
properties:
  spec:
    type: object
    properties:
      command:
        type: string
      shell:
        type: string
      machines:
        type: array
        items:
          type: string
```

这个 schema 是结构化的，因为我们只使用了被允许的 OpenAPI 构造，并且为每个字段指定了类型。

注意我们省略了 `apiVersion`、`kind` 和 `metadata`。它们对每个对象都是隐式定义的。

从这个结构化的核心出发，我们还可以为了取值校验的目的，用几乎所有其他 OpenAPI 构造来增强它，只有少数限制，例如：

```yaml
type: object
properties:
  spec:
    type: object
    properties:
      command:
        type: string
        minLength: 1                          # value validation
      shell:
        type: string
        minLength: 1                          # value validation
      machines:
        type: array
        items:
          type: string
          pattern: "^[a-z0-9]+(-[a-z0-9]+)*$" # value validation
    oneOf:                                    # value validation
    - required: ["command"]                   # value validation
    - required: ["shell"]                     # value validation
required: ["spec"]                            # value validation
```

这些附加取值校验有一些值得注意的限制：

- core 构造中的最后 5 种不允许出现在这里：`additionalProperties`、`type`、`nullable`、`title`、`description`
- 每个被提到的 properties 字段，也必须出现在 core 中（不带那些蓝色的取值校验）。

如你所见，使用 `oneOf`、`allOf`、`anyOf`、`not` 的逻辑约束也是允许的。

总结一下，一个 OpenAPI schema 是结构化的，当且仅当

1. 它具备上面定义的、由 `properties`、`items`、`additionalProperties`、`type`、`nullable`、`title`、`description` 构成的 core，
2. 所有类型都已定义，
3. core 被取值校验扩展时遵循以下约束：  
   (i) 取值校验内部不得出现 `additionalProperties`、`type`、`nullable`、`title`、`description`  
   (ii) 取值校验中提到的所有字段都已在 core 中指定。

让我们稍微修改示例 spec，让它变成非结构化的：

```yaml
properties:
  spec:
    type: object
    properties:
      command:
        type: string
        minLength: 1
      shell:
        type: string
        minLength: 1
      machines:
        type: array
        items:
          type: string
          pattern: "^[a-z0-9]+(-[a-z0-9]+)*$"
    oneOf:
    - properties:
        command:
          type: string
      required: ["command"]
    - properties:
        shell:
          type: string
      required: ["shell"]
    not:
      properties:
        privileged: {}
required: ["spec"]
```

这个 spec 因为多个原因是非结构化的：

- 根层缺少 `type: object`（规则 2）。
- `oneOf` 内部不允许使用 `type`（规则 3-i）。
- `not` 内部提到了 `privileged` 属性，但它未在 core 中指定（规则 3-ii）。

现在我们知道了 structural schema 是什么、不是什么，接下来看看上面那次「禁止 `privileged` 字段」的尝试。虽然我们已经看到这在 structural schema 中不可能做到，但好消息是，我们根本不必提前显式地禁止不想要的字段。

{{< figure src="/images/posts/kubernetes/289-crd-structural-schema/01-two-layers.svg"
    caption="structural schema 的两层构成：core 用受限的 OpenAPI 构造把每个字段的类型钉死，value validation 只能在 core 之上叠加约束，不能反过来引入新的类型或字段。" >}}

## Pruning——不要保留未知字段

在 `apiextensions.k8s.io/v1` 中，pruning 将成为默认行为，并提供退出机制。在 `apiextensions.k8s.io/v1beta1` 中，pruning 通过以下方式启用：

```yaml
apiVersion: apiextensions/v1beta1
kind: CustomResourceDefinition
spec:
  …
  preserveUnknownFields: false
```

只有当全局 schema 或所有版本的 schema 都是结构化的，才能启用 pruning。

若 pruning 已启用，裁剪算法会

- 假定 schema 是完整的，即每个字段都被提到，未被提到的字段可以丢弃
- 运行于  
  (i) 通过 API 请求收到的数据  
  (ii) 在转换与准入请求之后  
  (iii) 从 etcd 读取时（使用 etcd 中数据对应的 schema 版本）

由于我们在结构化的示例 schema 中没有指定 `privileged`，这个恶意字段会在持久化到 etcd 之前被裁掉：

```yaml
apiVersion: operations/v1
kind: MaintenanceNightlyJob
spec:
  shell: >
    grep backdoor /etc/passwd || 
    echo "backdoor:76asdfh76:/bin/bash" >> /etc/passwd || true
  machines: ["az1-master1","az1-master2","az2-master3"]
  # pruned: privileged: true
```

## 扩展

虽然大多数类 Kubernetes API 都能用 structural schema 表达，但仍有一些例外，特别是 `intstr.IntOrString`、`runtime.RawExtension` 和纯 JSON 字段。

因为我们希望 CRD 也能使用这些类型，我们在允许的 core 构造之上引入了以下 OpenAPI vendor extension：

- `x-kubernetes-embedded-resource: true` —— 指定这是一个类似 `runtime.RawExtension` 的字段，内容是一个带 apiVersion、kind 和 metadata 的 Kubernetes 资源。其结果是这三个字段不会被裁剪，并且会被自动校验。
- `x-kubernetes-int-or-string: true` —— 指定该字段要么是整数要么是字符串。此时不能指定类型，但

  ```yaml
  oneOf:
  - type: integer
  - type: string
  ```

  是允许的，尽管是可选的。
- `x-kubernetes-preserve-unknown-fields: true` —— 指定裁剪算法不应裁剪任何字段。它可以与 `x-kubernetes-embedded-resource` 组合使用。注意在嵌套的 `properties` 或 `additionalProperties` OpenAPI schema 内部，裁剪会重新开始。

  可以在 schema 根层（以及任何 `properties`、`additionalProperties` 内部）使用 `x-kubernetes-preserve-unknown-fields: true`，从而获得传统 CRD 那种「什么都不裁剪」的行为，即便设置了 `spec.preserveUnknownProperties: false`。

## 结论

至此我们结束了对 Kubernetes 1.15 及之后 structural schema 的讨论。总结如下：

- structural schema 在 `apiextensions.k8s.io/v1beta1` 中是可选的。非结构化的 CRD 会像以前一样继续工作。
- pruning（通过 `spec.preserveUnknownProperties: false` 启用）要求 structural schema。
- structural schema 的违规会通过 CRD 中的 `NonStructural` condition 发出信号。

Structural schema 是 CRD 的未来。`apiextensions.k8s.io/v1` 将要求它。但是

```yaml
type: object
x-kubernetes-preserve-unknown-fields: true
```

是一个合法的 structural schema，它会带来旧的、无 schema 的行为。

从 Kubernetes 1.15 开始，CRD 的任何新特性都要求具备 structural schema：

- 发布 OpenAPI 校验 schema，从而支持 kubectl 客户端校验和 `kubectl explain`（在 Kubernetes 1.15 中为 beta）
- CRD 版本转换（在 Kubernetes 1.15 中为 beta）
- CRD 默认值（在 Kubernetes 1.15 中为 alpha）
- Server-side apply（在 Kubernetes 1.15 中为 alpha，CRD 支持尚待完成）。

当然，1.15 版本的 Kubernetes 文档中也描述了 [structural schema](https://kubernetes.io/docs/tasks/access-kubernetes-api/custom-resources/custom-resource-definitions/#specifying-a-structural-schema)。

> 💡 **译注**：为什么 pruning 必须依赖「结构化」才能做？因为裁剪的本质是「schema 里没提到的字段就丢掉」，这是一个**默认拒绝**的判定。只有当你承诺 schema 完整（每个合法字段都在里面）时，这条规则才是安全的；否则它会把本来合法、只是你没声明的字段一起删掉。这也是为什么非结构化 schema 不能开 pruning——不是实现偷懒，而是逻辑上无法判断「没提到」到底是「不允许」还是「忘了写」。同理，`x-kubernetes-preserve-unknown-fields: true` 加上 `type: object` 之所以仍是合法 structural schema，是因为它在根层显式声明了「这一层不做否定判定」，裁剪规则于是退化为旧行为，而不是失效。

## 总结

- **问题不是校验，而是知识缺失**：OpenAPI 只能表达「必须有」，无法表达「不该有」，于是 API server 只能全量存储；structural schema 补的正是这份「结构可知」。
- **两条硬规则**：所有 `type` 必须显式声明；同一层子 schema 中 `properties`、`additionalProperties`、`items` 只能选一个。违反了就在 CRD 上出现 `NonStructural` condition。
- **适用边界**：v1beta1 里非结构化 CRD 仍能跑，但拿不到 OpenAPI 发布、版本转换、默认值、server-side apply 这些新能力；要迁移就先补 `type`、再清理 value validation 里的 `type`/`additionalProperties`。
- **容易踩的坑**：开启 pruning 后字段是**真的被删掉**，包括你原本以为会透传的未知字段；`intstr.IntOrString`、`RawExtension`、纯 JSON 字段必须显式用 vendor extension 声明，否则会被裁空。
- **逃生舱存在但别当默认**：`type: object` + `x-kubernetes-preserve-unknown-fields: true` 能造出一个合法的 structural schema 来复刻旧行为，代价是所有新特性依然用不上。
- **一句话**：structural schema 不是更严格的校验，而是把「schema 就是数据的完整定义」这条契约写进 API。
