# Kubernetes 1.27：服务端字段校验与 OpenAPI v3 正式 GA

> 原文标题：Kubernetes 1.27: Server Side Field Validation and OpenAPI V3 move to GA
> 原文链接：https://kubernetes.io/blog/2023/04/24/openapi-v3-field-validation-ga/
> 发布日期：2023-04-24
> 原文作者：Jeffrey Ying (Google), Antoine Pelisse (Google)

---

## 核心要点

- Kubernetes 1.27 中，**服务端字段校验**（v1.25 引入、v1.26 Beta）与 **OpenAPI v3**（v1.23 引入、v1.24 Beta）同时 GA。
- 服务端字段校验的前提是 OpenAPI v3：v2 无法表达 `default`、`nullable`、`oneOf`、`anyOf`、`not`，导致客户端只能「放宽」以免误拒合法对象。
- 三种级别由查询参数 `fieldValidation` 控制：`Strict`（失败即报错）、`Warn`（返回 warning，请求仍成功，为默认值）、`Ignore`（跳过校验）。
- `kubectl` 会跳过客户端校验并自动使用 `Strict`；控制器默认使用 `Warn`。
- OpenAPI v3 文档按 group-version 分片，根发现端点为 `/openapi/v3`，单组文档在 `/openapi/v3/apis/<group>/<version>`，核心组为 `/openapi/v3/api/v1`。

## 导读

一个 `replica: 1000`（漏了结尾的 s）能让整个服务回滚到 1 个副本——这曾是 v1.8 之前 Kubernetes 的真实风险。当时的解法是让 kubectl 拉 OpenAPI v2 在客户端校验，但 CRD 出现后，v2 的表达能力不足变成了结构性缺陷：schema 表达不了，就只能在校验里放宽，于是「坏校验导致坏 OpenAPI，坏 OpenAPI 又反过来逼校验放宽」的循环持续了好几年。1.27 同时 GA 的这两项能力拆掉了这个循环：OpenAPI v3 无损表达 CRD 的结构化 schema，服务端字段校验则把校验搬回 apiserver。本文讲清了两者的因果关系、三种校验模式的取舍，以及客户端与服务端各该承担什么。

---

在 Kubernetes v1.8 之前（没错，就是那么早），YAML 里的一个拼写错误、一处缩进错误或一点小失误都可能带来灾难性后果。例如 `replica: 1000` 漏掉了结尾的 s，就可能造成故障——因为这个值会被忽略、字段缺失，副本数被重置回 1。当时通过在 kubectl 中拉取 OpenAPI v2、并用它来确认字段是否正确与存在，再执行 apply，解决了这个问题。不幸的是，那时 Custom Resource Definition 还不存在，代码是在这个假设下写的。后来引入 CRD 时，校验代码缺乏灵活性这一点，迫使 CRD 在暴露 schema 的方式上做了一些艰难取舍，让我们陷入了「坏校验导致坏 OpenAPI，坏 OpenAPI 又导致坏校验」的循环。随着新的 OpenAPI v3 与服务端字段校验在 1.27 GA，我们现在把这两个问题一起解决了。

服务端字段校验为发往 apiserver 的 create、update 和 patch 请求提供资源校验，它在 Kubernetes v1.25 中加入，v1.26 进入 Beta，现在于 v1.27 GA。它把 `kubectl validate` 的全部功能都搬到了服务端。

[OpenAPI](https://swagger.io/specification/) 是一个与语言无关的接口标准，用于发现 Kubernetes 集群支持的操作集合与类型集合。OpenAPI v3 是 OpenAPI 的最新标准，是对自 Kubernetes 1.5 起就受支持的 [OpenAPI v2](https://kubernetes.io/blog/2016/12/kubernetes-supports-openapi/) 的改进。OpenAPI v3 支持在 Kubernetes v1.23 中加入，v1.24 进入 Beta，现在于 v1.27 GA。

## OpenAPI v3

### 相比 v2，OpenAPI v3 提供了什么

#### 内置类型

Kubernetes 会在字段上提供某些注解，而这些注解在 OpenAPI v2 中无法表达，有些甚至在 Kubernetes 生成的 OpenAPI v2 里没有被表示出来。最值得注意的是 `default` 字段：它在 OpenAPI v3 中会发布，而在 OpenAPI v2 中被省略。用一个类型表示多种类型的情况，在 OpenAPI v3 中也能通过 `oneOf` 字段正确表达，其中包括 `IntOrString` 与 `Quantity` 的准确表示。

#### Custom Resource Definition

在 Kubernetes 中，Custom Resource Definition 使用结构化的 OpenAPI v3 schema，而它无法在不丢失某些字段的情况下表示为 OpenAPI v2。这些字段包括 `nullable`、`default`、`anyOf`、`oneOf`、`not` 等。OpenAPI v3 是 CustomResourceDefinition 结构化 schema 的完全无损表示。

下图对比了两代标准在表达能力上的差距：

![v2 丢掉了 default 与默认值语义，也表达不了 oneOf / anyOf / not，因此 CRD 的结构化 schema 必然有损；v3 把这些能力补齐，客户端与服务端终于看到同一份 schema。](/images/posts/kubernetes/505-openapi-v3-field-validation-ga/01-compare.svg)

> 💡 **译注**：为什么「无损表达」这件事比听起来重要得多？因为校验是一份 schema 的**消费方**。只要 OpenAPI v2 丢掉了 `default`，客户端就无法区分「用户没写这个字段」和「用户写的就是默认值」；只要 v2 表达不了 `oneOf`，客户端就只能对所有分支都放行。这不是精度问题，而是方向问题：漏掉的信息会让校验器倾向于放过，而放过恰恰是 `replica: 1000` 那类事故的成因。v3 的 `default` + `oneOf` 让 apiserver 能明确说出「这个字段必须是这两个形状之一，缺省时取此值」。

### 我要怎么用它？

OpenAPI v3 的根发现端点位于 Kubernetes API server 的 `/openapi/v3`。OpenAPI v3 文档按 group-version 分组，以减少传输的数据量，各个文档可以分别在 `/openapi/v3/apis/<group>/<version>` 访问，而 `/openapi/v3/api/v1` 表示传统的 group version。关于该端点的更多信息，请参阅 [Kubernetes API Documentation](https://kubernetes.io/docs/concepts/overview/kubernetes-api/)。

许多 OpenAPI 的消费方已经更新为使用 v3，包括 kubectl 的全部功能以及 server side apply。[client-go](https://github.com/kubernetes/client-go/blob/release-1.27/openapi3/root.go) 中提供了 OpenAPI v3 的 Golang 客户端。

## 服务端字段校验

查询参数 `fieldValidation` 可用于指示服务端应执行的字段校验级别。如果未传该参数，服务端字段校验默认处于 `Warn` 模式。

- Strict：严格字段校验，校验失败即报错
- Warn：执行字段校验，但错误以 warning 形式暴露，而不是让请求失败
- Ignore：不执行任何服务端字段校验

`kubectl` 会跳过客户端校验，并自动以 `Strict` 模式使用服务端字段校验。控制器默认以 `Warn` 模式使用服务端字段校验。

下图展示了三种模式在「发现问题时怎么办」上的区别：

![同一份校验逻辑，三种失败处理方式：Strict 直接拒绝请求，Warn 只记一条警告，Ignore 完全不校验。默认值是 Warn，这正是升级期不打断存量请求的关键。](/images/posts/kubernetes/505-openapi-v3-field-validation-ga/02-modes.svg)

在客户端校验时代，我们不得不格外宽松，因为 OpenAPI v2 里缺少某些字段，而我们不想拒绝可能合法的对象。这些问题在服务端校验中都已修复。更多文档见[这里](https://kubernetes.io/docs/reference/using-api/api-concepts/#field-validation)。

> 💡 **译注**：`Warn` 作为默认值是一个刻意的迁移设计。如果默认 `Strict`，那些在 YAML 里多写了几个废弃字段的存量清单会在升级到 1.27 后突然被拒绝，这会变成一次大面积停服事件。`Warn` 的效果是：请求照常成功，但 apiserver 在响应里回一条 warning——你可以先在预发和生产观察一段时间，确认没有大面积误报，再逐步把调用方切到 `Strict`。而 `kubectl` 直接上 `Strict` 是合理的，因为交互式操作的人能立刻看到错误并修正。

## 下一步是什么？

随着服务端字段校验与 OpenAPI v3 作为 GA 发布，我们提供了对 Kubernetes 资源更准确的表示。推荐使用服务端字段校验而非客户端校验；不过有了 OpenAPI v3，客户端也可以自由实现自己的校验（也就是「左移」），我们保证 OpenAPI 发布的是完整无损的 schema。

一些已有的工作会进一步改进通过 OpenAPI 可获得的信息，包括 [CEL 校验与准入](https://kubernetes.io/docs/reference/using-api/cel/)，以及内置类型上的 OpenAPI 注解。

利用 OpenAPI v3 中的类型信息，还可以构建许多用于编写与转换资源的其他工具。

## 如何参与？

这两个特性由 SIG API Machinery 社区推动，你可以在 Slack 频道 #sig-api-machinery 找到我们，也可以加入[邮件列表](https://groups.google.com/g/kubernetes-sig-api-machinery)，我们每隔一周的周三 11:00 AM PT 在 Zoom 上开会。

我们非常感谢所有帮助设计、实现和评审这两个特性的贡献者：

- Alexander Zielenski
- Antoine Pelisse
- Daniel Smith
- David Eads
- Jeffrey Ying
- Jordan Liggitt
- Kevin Delgado
- Sean Sullivan

---

## 总结

- **两者是捆绑关系，不是两个独立特性**：服务端字段校验之所以能「不再放宽」，前提是 OpenAPI v3 无损表达了 schema；单独上任何一半都拿不到收益。
- **默认 `Warn` 是给升级留的缓冲带**：它把「拒绝」降级为「可见的告警」，让你先观测再收紧，而不是一次性拒绝存量清单。
- **`kubectl` 与控制器走不同路径**：前者用 `Strict`（人要立刻知道错了），后者用 `Warn`（自动化流程不该因为多一个未知字段就崩掉）。
- **对 CRD 作者最直接的影响**：结构化 schema 终于被完整发布，`nullable`、`oneOf`、`default` 在服务端和客户端看到的一致，不必再为兼容 v2 而故意简化 schema。
- **方向是「左移」而非「取消客户端校验」**：OpenAPI v3 让客户端可以自己实现严格校验（在 CI 里提前失败），服务端校验则是最后一道兜底，两者是分层而不是替代。
