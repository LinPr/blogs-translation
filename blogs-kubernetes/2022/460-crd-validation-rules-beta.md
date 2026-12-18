# Kubernetes 1.25：CustomResourceDefinition 校验规则升级为 Beta

> 原文标题：Kubernetes 1.25: CustomResourceDefinition Validation Rules Graduate to Beta
> 原文链接：https://kubernetes.io/blog/2022/09/23/crd-validation-rules-beta/
> 发布日期：2022-09-23
> 原文作者：Joe Betz (Google)、Cici Huang (Google)、Kermit Alexander (Google)

---

## 核心要点

- 随 Kubernetes 1.25 发布，CRD 校验规则（Validation Rules）从 Alpha 升级为 Beta，可直接在 CRD schema 里用 CEL 声明校验逻辑。
- 规则在 CRD 创建/更新时"提前"编译并做类型检查，请求到达时在 API server 本地求值，不再需要远程调用 admission webhook。
- 典型用途覆盖范围校验、互斥集合、必填字段不可变、日期与 TTL 比较等；`self == oldSelf` 一行即可实现字段不可变。
- 校验规则会做成本估算（基于 CEL cost unit），并要求作者给 array/map/string 显式声明 `maxItems`、`maxProperties`、`maxLength`，否则可能因估算成本过高被拒。
- 缺省 webhook 意味着 API server 请求路径上少一个故障点，集群规模扩大、CRD 增多时可用性不再随 webhook 数量线性下降。

## 导读

给 CRD 加校验，过去的标准做法是写一个 validating admission webhook：要开发、要部署、要运维，还在 API server 的请求路径上多串一个远程依赖。1.25 把 CEL 校验规则推到 Beta，把这些约束直接变成 CRD schema 的一部分，编译期检查、运行期本地求值。这篇是官方 Beta 公告兼使用指南：先讲为什么选 CEL、为什么不用 webhook，再给写法与最佳实践、transition rule 做状态比较，最后落到成本预算这个最容易踩坑的点。

---

在 Kubernetes 1.25 中，[CustomResourceDefinition 的校验规则](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules)（CRD）已升级为 Beta！

校验规则让你可以用 [Common Expression Language](https://github.com/google/cel-spec)（CEL）声明自定义资源该如何校验。例如：

```
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
    ...
    openAPIV3Schema:
      type: object
      properties:
        spec:
          type: object
          x-kubernetes-validations:
            - rule: "self.minReplicas <= self.replicas && self.replicas <= self.maxReplicas"
              message: "replicas should be in the range minReplicas..maxReplicas."
          properties:
            replicas:
              type: integer
            ...
```

校验规则支持的用例很广。为了让你对这些能力有个直观感受，我们来看几个例子：

| 校验规则 | 用途 |
| --- | --- |
| `self.minReplicas <= self.replicas` | 校验一个整数字段小于或等于另一个整数字段 |
| `'Available' in self.stateCounts` | 校验 map 中存在键为 'Available' 的条目 |
| `self.set1.all(e, !(e in self.set2))` | 校验两个集合的元素互不相交 |
| `self == oldSelf` | 校验必填字段一旦设置就不可变 |
| `self.created + self.ttl < self.expired` | 校验 'expired' 日期晚于 'create' 日期加 'ttl' 时长 |

校验规则表达力强且灵活。想进一步了解校验规则能做什么，请参阅[校验规则文档](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules)。

## 为什么选 CEL？

选择 CEL 作为校验规则的语言，有几个原因：

- CEL 表达式可以很容易地内联到 CRD schema 中。它的表达力足以替代目前用 admission webhook 实现的绝大多数 CRD 校验检查。这样 CRD 就是自包含的，也更容易理解。
- CEL 表达式会针对 CRD 的 schema 做"提前"（ahead-of-time）编译与类型检查（在 CRD 被创建和更新时），从而保证它们在"运行期"（在自定义资源被校验时）能高效且安全地求值。甚至连 CEL 里的正则字符串字面量，也会在 CRD 创建或更新时被校验并预编译。

## 为什么不用校验 webhook？

与校验 webhook 相比，使用校验规则的好处有：

- CRD 作者受益于更简单的工作流，因为校验规则免去了开发与维护 webhook 的工作。
- 集群管理员受益于不再需要为 CRD 校验而安装、升级和运维 webhook。
- 集群可运维性提升，因为 CRD 校验不再需要远程调用 webhook 端点，从而消除了 Kubernetes API server 请求服务路径上的一个潜在故障点。这也让集群在安装越来越多的 CRD 扩展时仍能保持高可用——否则每多装一个 webhook，预期的控制平面可用性就会下降。

下图对比两条校验路径的差别：

![webhook 方案把校验放到 API server 之外的远程服务上，CEL 规则则内联在 CRD schema 中、在 API server 内本地求值。](/images/posts/kubernetes/460-crd-validation-rules-beta/01-webhook-vs-cel.svg)

## 开始使用校验规则

### 在 OpenAPIv3 schema 中编写校验规则

你可以为 CRD 的 OpenAPIv3 schema 的任意层级定义校验规则。校验规则会自动以其在 schema 中声明的位置为作用域。

CRD 校验规则的良好实践：

- 把校验规则尽可能贴近它所校验的字段。
- 校验相互独立的约束时，使用多条规则。
- 不要用校验规则去做那些已有手段可做的校验。
- 在可用的情况下，使用 OpenAPIv3 的[值校验](https://swagger.io/specification/#properties)（`maxLength`、`maxItems`、`maxProperties`、`required`、`enum`、`minimum`、`maximum` 等）与[字符串格式](https://swagger.io/docs/specification/data-models/data-types/#format)。
- 在合适的地方使用 `x-kubernetes-int-or-string`、`x-kubernetes-embedded-type` 与 `x-kubernetes-list-type=(set|map)`。

良好实践的例子：

| 校验需求 | 最佳实践 | 示例 |
| --- | --- | --- |
| 校验一个整数在 0 到 100 之间。 | 使用 OpenAPIv3 值校验。 | `type: integer`<br>`minimum: 0`<br>`maximum: 100` |
| 约束 map（带 additionalProperties 的对象）、array 与 string 的最大尺寸。 | 使用 OpenAPIv3 值校验。建议对所有 map、array 与 string 都这么做。这条最佳实践对规则成本估算至关重要（后文详述）。 | `type: array`<br>`maxItems: 100` |
| 要求某个 date-time 晚于某个特定时间戳。 | 用 OpenAPIv3 字符串格式声明该字段是 date-time，再用校验规则与特定时间戳比较。 | `type: string`<br>`format: date-time`<br>`x-kubernetes-validations:`<br>`- rule: "self >= timestamp('2000-01-01T00:00:00.000Z')"` |
| 要求两个集合互不相交。 | 用 x-kubernetes-list-type 声明这些数组是集合，再用校验规则校验它们互不相交。 | `type: object`<br>`properties:`<br>`  set1: type: array, x-kubernetes-list-type: set`<br>`  set2: ...`<br>`x-kubernetes-validations:`<br>`- rule: "!self.set1.all(e, !(e in self.set2))"` |

## CRD 转换规则

[转换规则](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#transition-rules)（Transition Rules）让校验规则可以把资源的新状态与旧状态做比较。你用转换规则来确保集群的 API server 不接受非法的状态转换。转换规则就是引用了 `oldSelf` 的校验规则。只有当旧值与新值同时存在时，API server 才会对转换规则求值。

转换规则的例子：

| 转换规则 | 用途 |
| --- | --- |
| `self == oldSelf` | 对必填字段来说，让它在设置后不可变。对可选字段来说，只允许从"未设置"转到"已设置"，或从"已设置"转到"未设置"。 |
| （在字段的父级上）`has(self.field) == has(oldSelf.field)`；在字段上：`self == oldSelf` | 让字段不可变：校验一个字段（即使是可选字段）在资源创建后永不改变（对必填字段，前一条规则更简单）。 |
| `self.all(x, x in oldSelf)` | 只允许向表示集合的字段添加元素（阻止删除）。 |
| `self >= oldSelf` | 校验某个数字单调递增。 |

## 使用函数库

校验规则可以访问几个不同的函数库：

- CEL 标准函数，定义见[标准定义列表](https://github.com/google/cel-spec/blob/v0.7.0/doc/langdef.md#list-of-standard-definitions)
- CEL 标准[宏](https://github.com/google/cel-spec/blob/v0.7.0/doc/langdef.md#macros)
- CEL [扩展字符串函数库](https://pkg.go.dev/github.com/google/cel-go/ext#Strings)
- Kubernetes [CEL 扩展库](https://pkg.go.dev/k8s.io/apiextensions-apiserver/pkg/apiserver/schema/cel/library#pkg-functions)，其中包含面向[列表](https://pkg.go.dev/k8s.io/apiextensions-apiserver/pkg/apiserver/schema/cel/library#pkg-functions)、[正则](https://pkg.go.dev/k8s.io/apiextensions-apiserver/pkg/apiserver/schema/cel/library#Regex)与 [URL](https://pkg.go.dev/k8s.io/apiextensions-apiserver/pkg/apiserver/schema/cel/library#Regex) 的补充函数。

使用这些函数库的例子：

| 校验规则 | 用途 |
| --- | --- |
| `!(self.getDayOfWeek() in [0, 6])` | 校验某个日期不是周日或周六。 |
| `isUrl(self) && url(self).getHostname() in [a.example.com', 'b.example.com']` | 校验 URL 的主机名在白名单内。 |
| `self.map(x, x.weight).sum() == 1` | 校验一个对象列表的权重之和为 1。 |
| `int(self.find('^[0-9]*')) < 100` | 校验字符串以小于 100 的数字开头。 |
| `self.isSorted()` | 校验列表有序。 |

## 资源占用与限制

为了防止 CEL 求值消耗过多计算资源，校验规则会施加一些限制。这些限制基于 CEL 的**成本单元**（cost unit），这是一种与平台和机器无关的执行开销度量。因此，无论规则在哪里执行，限制都是相同的。

### 估算成本限制

CEL 在设计上刻意非图灵完备，因此不存在停机问题。CEL 利用这一设计选择引入了"估算成本"子系统，能够静态计算任意 CEL 表达式的最坏情况运行开销。校验规则[已与估算成本系统集成](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#resource-use-by-validation-functions)，如果某个 CEL 表达式的估算成本足够差（高），它就不允许被包含进 CRD。估算成本的上限设得相当高，通常要在一个无界尺寸的对象上做 O(n^2) 或更差的运算才会超限。幸运的是，修复办法通常很简单：由于成本系统能感知 CRD schema 中声明的大小限制，CRD 作者可以给 schema 加上大小限制（数组用 `maxItems`、map 用 `maxProperties`、字符串用 `maxLength`）来降低估算成本。

良好实践：

对 CRD schema 中所有 array、map（带 `additionalProperties` 的 `object`）与 string 类型都设置 `maxItems`、`maxProperties` 和 `maxLength`！这样估算成本更低也更准确，通常还能让 CRD 更安全。

> 💡 **译注**：这里的"成本预算"不是性能优化建议，而是准入门槛。CEL 之所以能静态算出最坏开销，前提是知道容器尺寸的上界；一个没写 `maxItems` 的数组，估算时只能按"无界"算，于是任何遍历它的规则（`all`、`map`、`sum`）都可能直接被判为成本超标、连 CRD 都创建不出来。所以报错往往出现在 `kubectl apply` CRD 的那一刻，而不是某个请求进来的时候。

### CRD 校验规则的运行期成本限制

除了估算成本限制，CEL 在求值一个表达式时还会跟踪实际成本，一旦超过限制就会中止该表达式的执行。

由于估算成本限制已经在那里兜底，运行期成本限制很少被触及。但它确实可能发生。例如，一个很大的资源完全由单个大列表构成，而某条校验规则要么对列表中每个元素求值、要么遍历整个列表，就可能撞上这个限制。

CRD 作者可以用与规避估算成本限制大致相同的方式来确保不超运行期成本限制：给 array、map 与 string 类型设置 `maxItems`、`maxProperties` 和 `maxLength`。

## 未来工作

我们期待与社区一起推进 CRD 校验规则的采用，并希望看到该特性在接下来某个 Kubernetes 版本中升级为正式可用（GA）！

在 Kubernetes 贡献者中，已有越来越多的人在思考：如何用 CEL 替代 admission webhook，来实现可扩展的准入控制器，以覆盖策略执行类用例。感兴趣的人可以通过常规的 [SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery) 渠道联系我们，或在 Slack 的 [#sig-api-machinery-cel-dev](https://kubernetes.slack.com/archives/C02TTBG6LF4) 频道找到我们。

## 致谢

特别感谢 Cici Huang、Ben Luddy、Jordan Liggitt、David Eads、Daniel Smith、Dr. Stefan Schimanski、Leila Jalali，以及所有为校验规则做出贡献的人！

---

## 总结

- **定位**：CRD 校验规则把"字段级约束"从外部 webhook 搬进 CRD schema，用 CEL 表达；1.25 起为 Beta。
- **收益**：声明式、自包含、零代码；规则在 CRD 写入时预编译并类型检查，避免运行期才暴露表达式错误。
- **对可用性的影响**：API server 请求路径上不再有远程 webhook 调用，CRD 数量增长不再成比例地拖低控制平面可用性。
- **必守的一条实践**：所有 array / map / string 都要写 `maxItems` / `maxProperties` / `maxLength`，否则成本估算按无界计算，规则可能直接被拒或运行期被中止。
- **能力边界**：值校验（范围、枚举、必填）仍应交给 OpenAPIv3 内建校验；CEL 规则负责跨字段比较、集合关系与新旧状态比较（`oldSelf`）。
- **下一步**：Beta 之后的目标是 GA，社区同时在探索用 CEL 取代 webhook 做策略执行。
