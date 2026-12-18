# Kubernetes 1.22：Server-side Apply 转为 GA

> 原文标题：Kubernetes 1.22: Server Side Apply moves to GA
> 原文链接：https://kubernetes.io/blog/2021/08/06/server-side-apply-ga/
> 发布日期：2021-08-06
> 原文作者：Jeffrey Ying（Google）、Joe Betz（Google）

---

## 核心要点

- Server-side Apply（SSA）在 Kubernetes v1.22 转为 GA，受 [弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)保护，可以放心依赖而不必担心后续的向后不兼容改动。
- SSA 用服务端实现替换了 `kubectl apply` 的客户端实现，因此非 kubectl 的工具/客户端也能使用；它在 API server 上运行新的合并算法，并跟踪字段归属。
- 相对 Beta 2，GA 补齐了两块关键能力：`status`、`scale` 等 **subresource** 支持，以及 **client-go 与 Kubebuilder** 的完整支持。
- client-go 新增 `Apply` 函数与自动生成的「apply configurations」类型，字段全部为指针——这是为了能准确表达「我不关心这个字段」，避免把 `maxReplicas` 误设为 `0`。
- 迁移既有控制器时推荐「extract/modify-in-place/apply」工作流，避免因漏写字段导致字段被误删。
- 无 schema 的 CRD 会被 SSA 当作非结构化数据处理：键视为 struct 字段，列表默认原子；有 schema 的 CRD 可用 `+default`、`+mapType`、`+structType` 等注解控制合并粒度。

## 导读

Server-side Apply 是 Kubernetes 里少数「改了控制器写法」的特性：它把「客户端算 patch」变成「服务端算合并」，并顺带引入了字段归属这个新概念。这篇文章由负责该特性的两位工程师撰写，从 GA 的含义讲起，重点解释 GA 之前补齐的两件事——subresource 支持与 client-go/Kubebuilder 的完整支持。中间用一段很具体的代码对比说明为什么需要生成「apply configurations」类型：普通 Go struct 里未设置的字段会被序列化成零值，这对 apply 语义是致命的。最后给出控制器迁移的推荐工作流和 CRD 的合并策略配置。正在写控制器或打算把现有控制器迁到 SSA 的读者，可以直接对照最后一节操作。

---

Server-side Apply（SSA）在 Kubernetes v1.22 版本中提升为 GA。GA 这个里程碑意味着你可以依赖该特性及其 API，不必担心未来出现向后不兼容的变更。GA 特性受 Kubernetes [弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)保护。

## 什么是 Server-side Apply？

Server-side Apply 帮助用户和控制器通过声明式配置管理资源。Server-side Apply 用服务端实现替换了由「kubectl apply」实现的客户端 apply 特性，从而允许 kubectl 之外的工具/客户端使用。Server-side Apply 是一种新的合并算法，同时跟踪字段归属，运行在 Kubernetes api-server 上。Server-side Apply 让冲突检测这类新能力成为可能，系统因此能知道两个参与者何时试图编辑同一个字段。更多信息请参考 [Server-side Apply 文档](https://kubernetes.io/docs/reference/using-api/server-side-apply/)和 [Beta 2 发布公告](https://kubernetes.io/blog/2020/04/01/kubernetes-1.18-feature-server-side-apply-beta-2/)。

## 相比 Beta 有哪些新东西？

自 [Beta 2 发布](https://kubernetes.io/blog/2020/04/01/kubernetes-1.18-feature-server-side-apply-beta-2/)以来，增加了 subresource 支持，client-go 和 Kubebuilder 也都为 Server-side Apply 增加了完整支持。这补齐了让控制器开发真正可行所需的 Server-side Apply 功能。

### 对 subresource 的支持

Server-side Apply 现在完整支持 `status` 和 `scale` 这类 subresource。这对[控制器](https://kubernetes.io/docs/concepts/architecture/controller/)尤其重要，因为它们常常负责写入 subresource。

## client-go 中的 Server-side Apply 支持

以前，Server-side Apply 只能从 client-go 的类型化客户端调用，方式是使用 `Patch` 函数并把 `PatchType` 设为 `ApplyPatchType`。现在，客户端中包含了 `Apply` 函数，可以用更直接、类型更安全的方式调用 Server-side Apply。每个 `Apply` 函数接收一个「apply configuration」类型作为参数，它是 Apply 请求的结构化表示。例如：

```
import (
         ...
         v1ac "k8s.io/client-go/applyconfigurations/autoscaling/v1"
)

hpaApplyConfig := v1ac.HorizontalPodAutoscaler(autoscalerName, ns).
         WithSpec(v1ac.HorizontalPodAutoscalerSpec().
                  WithMinReplicas(0)
         )

return hpav1client.Apply(ctx, hpaApplyConfig, metav1.ApplyOptions{FieldManager: "mycontroller", Force: true})
```

注意这个例子中 `HorizontalPodAutoscaler` 是从「applyconfigurations」包导入的。每个「apply configuration」类型都表示与对应 Go struct 相同的 Kubernetes 对象 kind，但其中所有字段都是指针，以便让字段可选，从而准确表达 apply 请求。例如，上面例子中的 apply configuration 序列化成 YAML 时，会产生：

```
apiVersion: autoscaling/v1
kind: HorizontalPodAutoscaler
metadata:
    name: myHPA
    namespace: myNamespace
spec:
    minReplicas: 0
```

要理解为什么需要这样做，可以看看上面这段 YAML 为什么无法由 `v1.HorizontalPodAutoscaler` Go struct 生成。举个例子：

```
hpa := v1.HorizontalPodAutoscaler{
         TypeMeta: metav1.TypeMeta{
                  APIVersion: "autoscaling/v1",
                  Kind:       "HorizontalPodAutoscaler",
         },
         ObjectMeta: ObjectMeta{
                  Namespace: ns,
                  Name:      autoscalerName,
         },
         Spec: v1.HorizontalPodAutoscalerSpec{
                  MinReplicas: pointer.Int32Ptr(0),
         },
}
```

上面这段代码试图声明与前面例子中相同的 apply configuration，但序列化成 YAML 时产生的是：

```
kind: HorizontalPodAutoscaler
apiVersion: autoscaling/v1
metadata
  name: myHPA
  namespace: myNamespace
  creationTimestamp: null
spec:
  scaleTargetRef:
    kind: ""
    name: ""
  minReplicas: 0
  maxReplicas: 0
```

其中（除了别的之外）包含被设为 `0` 的 `spec.maxReplicas`。这几乎肯定不是调用方想要的（预期的 apply configuration 对 `maxReplicas` 字段什么都没说），并且可能对生产系统产生严重后果：它会让自动扩缩器把 pod 缩到零。问题根源在于，Go struct 包含必填字段，如果未显式设置，它们就是零值。Go struct 对 create 和 update 操作来说工作正常，但与 apply 从根本上不兼容——这就是我们引入自动生成的「apply configuration」类型的原因。

「apply configurations」还带有便捷的 `With<FieldName>` 函数，让构建 apply 请求更容易。这让开发者可以直接设置字段，不必应付「apply configuration」类型中所有字段都是指针、用 Go 写起来不方便这一事实。例如 `MinReplicas: &0` 不是合法的 Go 代码，所以没有 `With` 函数时，开发者会用某个库来绕过这个问题，比如 `MinReplicas: pointer.Int32Ptr(0)`，但像 `corev1.Protocol` 这样的字符串枚举仍然是问题，因为通用库无法支持它们。除了便捷性，`With` 函数还把开发者与底层表示隔离开来，这使得未来为支持更多特性而修改底层表示时更安全。

下图是把上面两种写法放回一次实时的 apply 请求后的样子：

![Server-side Apply 的写入路径：客户端只提交「我想要的最终状态」，字段归属的判定与对象合并都在 API server 完成，最终对象连同 managedFields 一起写入 etcd。](/images/posts/kubernetes/390-server-side-apply-ga/01-apply-path.svg)

## 在控制器中使用 Server-side Apply

无论你的控制器如何实现，都可以使用 Server-side Apply 的新支持。不过，client-go 的新支持让在控制器中使用 Server-side Apply 更容易。

在编写使用 Server-side Apply 的新控制器时，一个好做法是让控制器每次调和某个对象时都重新创建该对象的 apply configuration。这能确保控制器完整调和它负责的所有字段。控制器通常应该通过在 `ApplyOptions` 中设置 `Force: true`，无条件地设置它拥有的所有字段。控制器还必须提供一个 `FieldManager` 名称，且该名称对调用 apply 的那个调和循环而言是唯一的。

把既有控制器升级到使用 Server-side Apply 时，同样的做法通常效果不错——把控制器改成每次调和任何对象时都重新创建 apply configuration。可惜的是，控制器可能有多个代码路径，根据各种条件更新对象的不同部分。把这样的控制器迁移到 Server-side Apply 可能有风险：如果控制器在某次 apply 请求中漏掉了此前 apply 请求里包含的字段，该字段可能会被意外删除。为了缓解这类迁移的风险，client-go 的 apply 支持提供了一种方式，可以把控制器中任何执行「read/modify-in-place/update」（或 patch）流程的调和代码，替换成「extract/modify-in-place/apply」流程。下面是新工作流的例子：

```
fieldMgr := "my-field-manager"
deploymentClient := clientset.AppsV1().Deployments("default")

// read, could also be read from a shared informer
deployment, err := deploymentClient.Get(ctx, "example-deployment", metav1.GetOptions{})
if err != nil {
  // handle error
}

// extract
deploymentApplyConfig, err := appsv1ac.ExtractDeployment(deployment, fieldMgr)
if err != nil {
  // handle error
}

// modify-in-place
deploymentApplyConfig.Spec.Template.Spec.WithContainers(corev1ac.Container().
	WithName("modify-slice").
	WithImage("nginx:1.14.2"),
)

// apply
applied, err := deploymentClient.Apply(ctx, deploymentApplyConfig, metav1.ApplyOptions{FieldManager: fieldMgr})
```

对于使用 Custom Resource Definition（CRD）的开发者，Kubebuilder 的 apply 支持会提供相同能力。相关文档会在可用时收录进 Kubebuilder 手册。

> 💡 **译注**：为什么 GA 之后仍推荐「extract/modify-in-place/apply」而不是直接拼一个新的 apply configuration？关键在于 apply 的语义是「我声明的东西我负责，我没声明的别动」，因此漏写字段等于放弃所有权，服务端会把它从对象里删掉。`ExtractDeployment` 先把对象上现有字段全部转成该 manager 视角下的 apply configuration，再只改动目标字段，等于把「读-改-写」的安全边界保留了下来，同时获得 apply 的冲突检测能力。这也是从 `kubectl apply` 时代迁移过来时最容易踩的坑。

## Server-side Apply 与 CustomResourceDefinition

强烈建议所有 [Custom Resource Definition](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)（CRD）都带有 schema。没有 schema 的 CRD 会被 Server-side Apply 当作非结构化数据处理：键被当作 struct 中的字段，列表被假定为原子。

声明了 schema 的 CRD 可以在 schema 中指定额外的注解。完整可用注解列表请参考文档。

Beta 以来的新注解：

**Defaulting（默认值）：** 对于 applier 未明确表达兴趣的字段，其值应当被设默认值。这可以防止某个 applier 无意中拥有一个被设了默认值的字段，从而与其他 applier 产生冲突。若未指定，默认值是 nil 或对应类型的 nil 等价物。

- 用法：详见 [CRD Defaulting](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#defaulting) 文档。
- Golang：`+default=<value>`
- OpenAPI 扩展：`default: <value>`

map 与 struct 的原子性：

**Maps：** 默认情况下 map 是细粒度的，不同的 manager 可以管理每个 map 条目。它们也可以被配置为原子，这样单个 manager 拥有整个 map。

- 用法：更详细的概览请参考[合并策略](https://kubernetes.io/docs/reference/using-api/server-side-apply/#merge-strategy)
- Golang：`+mapType=granular/atomic`
- OpenAPI 扩展：`x-kubernetes-map-type: granular/atomic`

**Structs：** 默认情况下 struct 是细粒度的，不同的 applier 可以拥有每个字段。对某些类型的 struct，可能希望原子性。这最常见于坐标型的小 struct，例如 Field/Object/Namespace Selector、Object Reference、RGB 值、Endpoints（Protocol/Port 组合）等。

- 用法：更详细的概览请参考[合并策略](https://kubernetes.io/docs/reference/using-api/server-side-apply/#merge-strategy)
- Golang：`+structType=granular/atomic`
- OpenAPI 扩展：`x-kubernetes-map-type:atomic/granular`

## 接下来是什么？

在 Server-side Apply 之后，API Expression 工作组的下一个重点，是提升已发布 Kubernetes API schema 的表达能力和体积。想看我们正在做的事的完整清单，请加入我们的工作组并参考工作项文档。

## 如何参与？

apply 相关的工作组是 [wg-api-expression](https://github.com/kubernetes/community/tree/master/wg-api-expression)。它在 Slack 上位于 [#wg-api-expression](https://kubernetes.slack.com/archives/C0123CNN8F3)，也可以通过[邮件列表](https://groups.google.com/g/kubernetes-wg-api-expression)联系；我们每两周的周二太平洋时间 9:30 在 Zoom 上开会。

我们也想借这个机会感谢所有参与、让这次 GA 成为可能的贡献者的辛勤工作：

- Andrea Nodari
- Antoine Pelisse
- Daniel Smith
- Jeffrey Ying
- Jenny Buckley
- Joe Betz
- Julian Modesto
- Kevin Delgado
- Kevin Wiesmüller
- Maria Ntalla

---

## 总结

- **SSA 改变的是「谁算 patch」**：客户端不再计算 diff，而是提交完整意图，由 API server 按字段归属合并；因此它不只是 kubectl 的替代实现，而是可以被任何工具和控制器复用的 API 能力。
- **指针化不是风格问题，是语义问题**：普通 Go struct 里未设置的必填字段会序列化成零值，`maxReplicas: 0` 足以让生产环境的 HPA 把副本缩到 0；apply configurations 用指针区分「没设置」与「设为零」。
- **控制器迁移优先用 extract/modify/apply**：直接在旧代码上拼新的 apply configuration，最容易在条件分支里漏字段，而漏字段的后果是字段被删；`Extract<Kind>` 保留了原有读-改-写路径的安全性。
- **`Force` 与 `FieldManager` 是两个必填项**：`Force: true` 表示控制器无条件拥有自己负责的字段，`FieldManager` 必须对调和循环唯一，否则归属记录会互相覆盖，冲突检测也就失去意义。
- **CRD 的合并粒度要显式声明**：没有 schema 就等于放弃细粒度合并（列表原子、键当字段）；有 schema 时用 `+default`、`+mapType`、`+structType` 把「哪些字段该由谁拥有」写清楚，才能避免默认值引发的归属冲突。
- **一句话概括**：SSA GA 意味着声明式 API 的合并语义终于成了稳定契约，代价是控制器和工具必须改用指针化的 apply configuration，而不是直接序列化业务 struct。
