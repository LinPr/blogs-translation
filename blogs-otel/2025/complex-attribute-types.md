# OTel 宣布支持复杂属性类型

> 原文标题：Announcing Support for Complex Attribute Types in OTel
> 原文链接：https://opentelemetry.io/blog/2025/complex-attribute-types/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 宣布即将支持复杂属性类型，从 OTLP 1.9.0 开始在所有信号上支持：Maps（字符串键和任意类型值）、异构数组（包含任意类型元素）、字节数组、空值
- 此前这些类型仅在 logs 上支持，其他信号限制为基本类型和基本类型数组
- 值可以是任意支持的类型（包括嵌套 map）
- 仅支持基本类型：string, int, double, bool
- 仅支持同构数组：string[], int[], double[], bool[]

## 导读

在遥测中，使用简单的键值属性作为属性是很常见的。大多数遥测后端都为此模式进行了优化，使存储、索引和查询数据都很高效。（全文分 5 个小节展开。）

---

OpenTelemetry 正是基于这一点设计的。语义约定（Semantic Conventions）和插桩旨在提供可以轻松过滤和聚合的有用属性。

但当数据本身复杂时会发生什么？OpenTelemetry 也致力于为真实世界的系统、库和应用捕获可观测性，而这些系统的可观测属性有时是复杂的。

最近，OpenTelemetry 宣布即将支持从 OTLP
[1.9.0](https://github.com/open-telemetry/opentelemetry-proto/releases/tag/v1.9.0)
开始，在所有 OTel 信号中捕获复杂数据，以及未来生态中各 OpenTelemetry API 和 SDK 版本的支持。

在这篇文章中，我们将介绍何时以及如何使用复杂数据、何时应避免使用，以及后端如何开始支持它。

## OpenTelemetry 中即将支持的复杂属性类型

OpenTelemetry API 和 SDK 正在为所有信号添加对以下属性类型的支持：

- Map（映射，键为字符串，值为任何支持的类型）
- 异构数组（包含任何支持类型的元素）
- 字节数组
- 空值

直到最近，这些类型仅在 logs 上受支持——其他信号上的属性仅限于基元和基元数组。

遵循
[OTEP 4485：扩展属性以支持复杂值](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.49.0/oteps/4485-extending-attributes-to-support-complex-values.md)
及其在 OTLP 和规范中的实现，此支持正扩展到所有 OTel 信号。

新的属性类型，尤其是 map 和异构数组，应谨慎使用。许多可观测性后端未针对查询、索引或聚合复杂属性进行优化。语义约定将假设复杂属性不会被索引，并会避免在 metrics 或其他需要高效查询的场景中使用它们。

> 💡 **译注**：这句话是这次变更里最关键的边界：允许传输 ≠ 允许索引。metrics 的每个 label 组合都会生成一条独立时间序列，嵌套 map 会让基数以指数方式膨胀；而 traces 的属性虽然不进索引，跨语言 SDK 的类型映射一致性也是成本。所以 OTLP 1.9.0 先在协议层放开——协议只负责编码，真正的瓶颈在各自后端的存储模型，能不能用最终取决于目标后端。


在可能的情况下，请坚持使用基元值。

## 我们为什么要这样做？

在处理语义约定和插桩时，我们越来越多地遇到基元属性无法合理捕获真实场景复杂性的情况。

示例包括：

- **[LLM 操作](https://opentelemetry.io/docs/specs/semconv/gen-ai/non-normative/examples-llm-calls)**
  —— 工具定义和输入/输出消息等输入参数本身就是结构化的
- **GraphQL** —— 响应可能包含
  [结构化错误列表](https://graphql.org/learn/response/#errors)
- **[数据库操作](https://github.com/open-telemetry/semantic-conventions/blob/v1.38.0/docs/database/database-spans.md)**
  —— 批量操作具有基元属性无法充分捕获的属性

在将复杂属性支持扩展到所有信号之前，我们探索了几种替代方案：

### 仅限于 logs（和 spans）的支持

为不同信号设置不同的属性集合类型会影响 API 的人机工程学，使处理属性变得不够方便和高效。

### 扁平化

扁平化对于基元 map 很有效，但对数组则会失效。例如，结构化数据如：

```json
{
  "data": [
    {
      "foo": "bar",
      "baz": 42
    }
  ]
}
```

会被报告为：

```text
data.0.foo = "bar"
data.0.baz = 42
```

或：

```text
data.foo = ["bar"]
data.baz = [ 42 ]
```

两种方法都有局限性，导致用户体验不佳。

### 字符串序列化

另一种选择是要求用户或插桩将复杂数据序列化为字符串。虽然可行，但这可能导致不一致和错误。它还限制了后处理并导致糟糕的截断策略。最终，是否保留结构还是序列化数据应由后端决定。在后端处理序列化提供了更大的一致性和对终端用户的便利。

## 后端应如何支持复杂属性？

我们鼓励后端构建利用结构化属性值的用户体验，允许用户基于嵌套属性查询数据。

同时，我们建议后端在接收时将复杂属性序列化为 JSON（或其他合适的格式）。

OTel 规范、语义约定和 API 文档将向插桩作者清楚地传达复杂属性支持可能有限，并将继续在可能时推荐扁平属性。

## 何时应使用复杂属性？

当你能合理地用基元属性表达数据时，请使用基元属性。

仅当数据过于复杂而无法用基元属性表达时才使用复杂属性——例如，当需要记录复杂对象列表时。

对于语义约定和插桩库，我们不建议因此公告而更改任何现有内容。这应仅影响需要使用复杂属性的新功能。

## 有评论？

我们已开通了一个
[GitHub issue 来讨论本文](https://github.com/open-telemetry/community/issues/3119)，
我们很希望得到你的反馈。

---

## 总结

**关键结论**

- OpenTelemetry 宣布即将支持复杂属性类型，从 OTLP 1.9.0 开始在所有信号上支持：Maps（字符串键和任意类型值）、异构数组（包含任意类型元素）、字节数组、空值
- 此前这些类型仅在 logs 上支持，其他信号限制为基本类型和基本类型数组
- 值可以是任意支持的类型（包括嵌套 map）

**行文脉络**

- OpenTelemetry 中即将支持的复杂属性类型
- 我们为什么要这样做？
- 后端应如何支持复杂属性？
- 何时应使用复杂属性？
- 有评论？

*（本段由正文结构与核心要点自动整理。）*
