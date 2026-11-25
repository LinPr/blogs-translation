# Kubernetes v1.36：声明式校验（Declarative Validation）正式 GA

> 原文标题：Kubernetes v1.36: Declarative Validation Graduates to GA
> 原文链接：https://kubernetes.io/blog/2026/05/05/kubernetes-v1-36-declarative-validation-ga/
> 发布日期：2026-05-05
> 原文作者：Yongrui Lin（Google）

---

## 核心要点

- Kubernetes v1.36 中，用于内置类型（native types）的**声明式校验**正式 GA，`DeclarativeValidation` 特性门控默认开启。
- 用 `types.go` 里的 `+k8s:` 标记标签替代手写 Go 校验函数，替掉了约 **18000 行**样板代码，并让校验规则可被程序化发现。
- 新增代码生成器 `validation-gen`，其定位与 deepcopy / conversion / defaulting 生成器一致：解析标签、生成 Go 校验函数、注册到 API scheme。
- **ambient ratcheting**（随处可用的棘轮机制）成为默认能力：更新对象时若某字段语义未变，新加的校验规则对该字段跳过，因此收紧校验不再需要「先写棘轮代码、等一个 release、再收紧」。
- 同一批结构化标签也让 `kube-api-linter` 能静态分析 API 类型、自动执行 API 约定，减轻 SIG API Machinery 评审负担。
- 后续方向：迁移其余遗留手写校验；把规则发布到 OpenAPI，让 `kubectl`、客户端库、IDE 做客户端侧校验，并供 Kubebuilder 复用。

## 导读

Kubernetes 内置 API 的校验规则过去几乎全靠手写 Go 代码，累积成一片难以维护、难以被工具分析的技术债。v1.36 把这件事彻底转向声明式：规则写成 `types.go` 字段上方的 `+k8s:` 标记，由 `validation-gen` 生成校验函数。GA 带来的不只是语法替换，还有两个附带收益——校验棘轮变成默认行为，以及结构化标记让静态分析与 OpenAPI 暴露成为可能。这篇文章交代了动机、标签体系、一个示例，以及 GA 之后项目打算怎么继续推进。

---

在 Kubernetes v1.36 中，Kubernetes 内置类型的**声明式校验**（Declarative Validation）已达到 General Availability（GA）。

对用户来说，这意味着 API 更可靠、更可预测、文档也更完善。通过转向声明式模型，项目还为将来通过 OpenAPI 发布校验规则、以及与 Kubebuilder 这类生态工具集成铺平了道路。对贡献者和生态开发者来说，这套框架用统一、可维护的机制替代了成千上万行手写校验代码。

本文覆盖三件事：为什么必须做这次迁移、声明式校验框架如何工作，以及这次 GA 带来了哪些新能力。

## 动机：摆脱「手写」的技术债

多年来，Kubernetes 内置 API 的校验几乎完全依赖手写 Go 代码。如果某个字段需要有最小值边界，或者两个字段需要互斥，开发者就得写显式的 Go 函数来强制这些约束。

随着 Kubernetes API 面不断扩大，这种做法导致了若干系统性问题：

1. **技术债**：项目累积了大约 18000 行样板校验代码。这些代码难以维护、容易出错，在代码评审中需要投入大量精力逐行推敲。
2. **不一致**：没有集中式框架，同样的校验规则在不同资源上的落地方式有时并不一致。
3. **API 不透明**：手写校验逻辑难以被发现，也难以被程序化分析。这意味着客户端与工具链在不查源码、或不实际发请求撞错误的情况下，无法预知校验规则。

SIG API Machinery 提出的方案就是**声明式校验**：直接在 `types.go` 文件里使用接口定义语言（IDL）标签——具体说是 `+k8s:` 标记标签——来定义校验规则。

## 认识 `validation-gen`

声明式校验特性的核心是一个新的代码生成器，叫 `validation-gen`。正如 Kubernetes 用生成器处理 deep copy、conversion 和 defaulting，`validation-gen` 解析 `+k8s:` 标签并自动生成对应的 Go 校验函数。

这些生成的函数随后被无缝注册到 API scheme。该生成器在设计上是一个可扩展框架：开发者只需描述自己解析哪些标签、应当产出什么 Go 逻辑，就能插入新的「Validator」。

{{< figure src="/images/posts/kubernetes/728-kubernetes-v1-36-declarative-validation-ga/01-pipeline.svg" caption="从 types.go 的 +k8s: 标签到运行时校验：validation-gen 生成 Go 校验函数并注册到 scheme，请求进来时由生成的函数求值。" >}}

### 一整套 +k8s: 标签

声明式校验框架引入了一整套标记标签，提供针对 Go 类型高度优化的丰富校验能力。受支持标签的完整清单见[官方文档](https://kubernetes.io/docs/reference/using-api/declarative-validation/#declarative-validation-tag-reference)。下面列出了你今后会在 Kubernetes 代码库里看到的一些最常见标签：

- **存在性**：`+k8s:optional`、`+k8s:required`
- **基础约束**：`+k8s:minimum=0`、`+k8s:maximum=100`、`+k8s:maxLength=16`、`+k8s:format=k8s-short-name`
- **集合**：`+k8s:listType=map`、`+k8s:listMapKey=type`
- **联合体**：`+k8s:unionMember`、`+k8s:unionDiscriminator`
- **不可变性**：`+k8s:immutable`、`+k8s:update=[NoSet, NoModify, NoClear]`

**用法示例：**

```go
type ReplicationControllerSpec struct {
    // +k8s:optional
    // +k8s:minimum=0
    Replicas *int32 `json:"replicas,omitempty"`
}
```

把这些标签放在字段定义正上方，约束就成了自文档——任何读类型定义的人立刻能看到。

> 💡 **译注**：为什么非得把规则放进标签，而不是写在别处？关键在于**可被机器读取**。手写 Go 函数对编译器是代码、对工具链却是黑盒；而结构化的 `+k8s:` 标签本身带有语义，linter 能静态检查它、生成器能据此产出代码、将来还能导出成 OpenAPI schema。同一份事实只有一个来源，这是消除「文档与实现对不上」的前提。

## 进阶能力：「随处可用的棘轮」

这项工作最有分量的产出之一，是校验棘轮（validation ratcheting）如今成为 API 的标准、默认行为。过去，如果我们需要收紧校验，就必须先写一套手写的棘轮代码，等一个 release 周期，然后才能收紧校验，以免破坏已存在的对象。

有了声明式校验，这个安全机制是内置的。当用户更新一个已存在的对象时，校验框架会把传入对象与 `oldObject` 做比较。如果某个字段的值与其先前状态语义等价（也就是用户没动它），新的校验规则就会被跳过。这种「随处可用的棘轮」意味着我们可以立即放宽或收紧校验，并以尽可能小的破坏性落地。

{{< figure src="/images/posts/kubernetes/728-kubernetes-v1-36-declarative-validation-ga/02-ratcheting.svg" caption="棘轮机制：更新时逐字段比较新旧对象，未变更的字段跳过新规则，只在真正被改动的字段上执行收紧后的校验。" >}}

## 用 `kube-api-linter` 扩展 API 评审

达到 GA 要求我们对生成代码有绝对的信心，但我们的视野不止于校验本身。声明式校验是「让 API 评审更简单、更一致、更可规模化」这一整体方案的关键一环。

通过把校验规则从晦涩的 Go 函数搬进结构化标记，我们为 `kube-api-linter` 这类工具提供了能力。这个 linter 现在可以静态分析 API 类型并自动执行 API 约定，显著减轻 SIG API Machinery 评审者的手工负担，同时为贡献者提供即时反馈。

## 下一步

随着 Kubernetes v1.36 发布，声明式校验正式 GA。作为稳定特性，相关的 `DeclarativeValidation` 特性门控现在默认开启。它已成为为 Kubernetes 内置类型新增校验规则的主要机制。

展望未来，项目承诺更广泛地采用声明式校验，包括迁移成熟 API 上剩余的历史手写校验代码，并要求所有新 API 与新字段都使用它。这一持续演进的迁移会继续削减代码库的复杂度，同时提升整个 Kubernetes API 面的一致性与可靠性。

除核心迁移之外，声明式校验还为更广阔的生态打开了空间。由于校验规则现在被定义为结构化标记而非晦涩的 Go 代码，它们可以被解析并反映到 Kubernetes API server 发布的 OpenAPI schema 中。这为 `kubectl`、客户端库和 IDE 在请求发出之前就执行丰富的客户端侧校验铺平了道路。同一套声明式框架也可以被 Kubebuilder 这类生态工具消费，从而为 Custom Resource Definition（CRD）的作者带来更一致的开发体验。

## 参与进来

向声明式校验的迁移是一项持续的工作。框架本身已经 GA，但把更老的 API 迁移到新的声明式格式仍有大量工作。

如果你有兴趣为 Kubernetes API Machinery 的核心做贡献，这是一个绝佳的起点。读一读 `validation-gen` 的文档，找找打了 `sig/api-machinery` 标签的 issue，并加入 Kubernetes Slack 上 [#sig-api-machinery](https://kubernetes.slack.com/messages/sig-api-machinery) 和 [#sig-api-machinery-dev-tools](https://kubernetes.slack.com/messages/sig-api-machinery-dev-tools) 频道的讨论（邀请见 <https://slack.k8s.io/>）。你也可以参加 [SIG API Machinery 会议](https://github.com/kubernetes/community/tree/master/sig-api-machinery#meetings)直接参与。

## 致谢

衷心感谢所有帮助这项特性走到 GA 的人：

- [Tim Hockin](https://github.com/thockin)
- [Joe Betz](https://github.com/jpbetz)
- [Aaron Prindle](https://github.com/aaron-prindle)
- [Lalit Chauhan](https://github.com/lalitc375)
- [David Eads](https://github.com/deads2k)
- [Darshan Murthy](https://github.com/darshansreenivas)
- [Jordan Liggitt](https://github.com/liggitt)
- [Patrick Ohly](https://github.com/pohly)
- [Maciej Szulik](https://github.com/soltysh)
- [Wojciech Tyczynski](https://github.com/wojtek-t)
- [Joel Speed](https://github.com/JoelSpeed)
- [Bryce Palmer](https://github.com/everettraven)

以及一路上做出贡献的众多 Kubernetes 社区成员。

欢迎来到 Kubernetes 校验的声明式未来！

---

## 总结

- **收益分三层**：对内砍掉约 18000 行手写校验代码；对外让 API 行为更一致、更可预测；对生态打开 OpenAPI 与 Kubebuilder 的集成路径。
- **棘轮从「要专门加」变成「默认就有」**：过去收紧校验要先垫一个 release 的手写 ratcheting 代码，现在框架按字段比较新旧对象自动跳过未变更字段。
- **标签是给机器读的事实源**：`+k8s:` 标记同时服务于生成器（产出 Go 代码）、linter（静态检查约定）和将来的 OpenAPI schema 导出，避免文档与实现分叉。
- **GA 不等于迁移完成**：框架稳定、门控默认开，但历史 API 的手写校验仍在陆续搬迁，新 API 与新字段则被要求一律使用声明式。
- **客户端侧校验是下一个台阶**：规则一旦进入 OpenAPI 描述，`kubectl`、SDK 与 IDE 就能在请求发出前拦住错误，减少无效的 API server 往返。
