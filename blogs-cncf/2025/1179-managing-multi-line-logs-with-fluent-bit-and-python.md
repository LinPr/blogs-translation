# 用 Fluent Bit 和 Python 处理多行日志

> 原文标题：Managing multi-line logs with Fluent Bit and Python
> 原文链接：https://www.cncf.io/blog/2025/04/08/managing-multi-line-logs-with-fluent-bit-and-python/
> 发布日期：2025-04-08
> 原文作者：Sharad Regoti（CKA & CKS 认证软件工程师）

---

## 核心要点

- 一段 5 行的 Python 异常栈，如果按行处理就会变成 **5 条独立日志**，栈帧与异常头被彻底拆散，在 Elasticsearch 之类后端里搜错误信息会得到不完整结果。
- Fluent Bit 的多行解析器用 `state` + `regex` 规则判断「这一行是新记录的开始，还是上一条的续行」，把整段合并成 **1 条**结构化记录。
- 两种配置方式：内置解析器开箱支持 **CRI、Python、Go、Docker、Java**；也可用配置文件自定义规则。
- 合并可以在 **input 阶段**（tail 插件边读边合并，性能最好，官方推荐）或 **filter 阶段**（multiline filter 事后重组，更灵活但有约束）完成。
- filter 阶段的四条硬约束：性能更差；开 Buffer 时会攒消息直到拼完或超时；必须是 pipeline 里**第一个** filter；tag 重叠的多个 multiline filter 会造成**无限循环**。
- 选择原则很简单：日志文件 / 容器日志用 input 阶段，网络输入等已被拆成独立 record 的场景用 filter 阶段。

## 导读

多行日志是个典型的「看起来不是问题的问题」：jvm 的栈追踪、Python 的 traceback、Go 的 panic，在人和机器眼里的边界完全不同。这篇文章用一个 5 行的 `ZeroDivisionError` 例子把这个差异摆出来，然后给出 Fluent Bit 的两条解决路径：读文件时就合并，或者进了 pipeline 再合并。两者的差别不只是性能，还有 buffer 行为、filter 顺序、以及一个容易踩死自己的死循环陷阱。读完这篇你能判断自己的场景该选哪条路，以及为什么官方文档反复强调「优先用 tail 插件」。

---

**本篇你将了解到：**

- 多行日志为什么棘手
- 如何在 Fluent Bit 中配置多行解析器
- 如何选择合适的解析方式

## 引言

日志对监控与调试应用至关重要，但并非所有日志都是生而平等的。大多数日志遵循简单的逐行格式，另一些则跨越多行以提升可读性。然而，当它们与其他日志混在一起时，这些多行日志条目就会变得难以解析和分析。如果没有恰当的处理，重要细节会淹没在噪声里，让排查问题变得更耗时。

为解决这个难题，Fluent Bit 允许把多行日志合并成单条结构化记录。本文将探讨多行日志的复杂性、它为什么重要，以及如何配置 [Fluent Bit](https://docs.chronosphere.io/pipeline-data/plugins/source-plugins/fluent-bit) 来捕获与管理这些日志。

## 多行日志的挑战

### 多行日志为什么难管

与标准的单行[日志](https://chronosphere.io/learn/audit-log-definition-guide/)条目不同，堆栈追踪这类多行日志跨越多行，使它们更难处理与分析。

许多[日志](https://chronosphere.io/learn/your-introduction-to-log-collection/)处理器把每一行单独对待，导致调试困难，关键信息被切碎。这既影响可读性，也让排查变难——来自不同来源的日志会混在一起，很难还原一次错误的完整上下文。

这种碎片化还让在监控工具里做过滤、搜索与关联变得更难。举例来说，在 Elasticsearch 或任何其他日志平台中搜索某条具体的错误信息，可能返回不完整的结果，因为完整的堆栈追踪被拆到了多个条目里。

### 示例：Python 堆栈追踪日志

下面是一段典型的 Python 异常日志。异常发生时，Python 会输出一段跨多行的详细追踪，显示错误从哪里产生、又如何沿代码传播。

```
2025-02-20 22:26:09,444 - ERROR - An error occurred:
Traceback (most recent call last):
  File "/Users/final.py", line 25, in generate_errors
    5 / 0  # Intentional ZeroDivisionError
ZeroDivisionError: division by zero
```

在没有恰当的多行处理时，每一行都会被当作一条独立的日志记录。下图展示了每条栈追踪行如何变成各自独立的日志条目。

要解决这个问题，我们需要一种把相关行归组成单条日志记录的办法。答案是什么？Fluent Bit 的[多行解析器](https://docs.fluentbit.io/manual/administration/configuring-fluent-bit/multiline-parsing)允许我们按共同的模式合并多行日志。

下一节我们将探讨如何配置 [Fluent Bit](https://chronosphere.io/fluent-bit/) 来有效处理多行日志。

## Fluent Bit 中的多行解析

解析是把非结构化或原始文本数据转换成更易处理与分析的结构化格式的过程。

在 Fluent Bit 中，多行解析器是一个处理跨多行日志消息的组件，它依据正则表达式定义的规则把这些行拼成一条日志记录。

举例来说，解析器用 state 与 regex 规则来识别一条多行消息的起点，然后继续捕获属于同一条消息的后续行。

{{< figure src="/images/posts/cncf/1179-managing-multi-line-logs-with-fluent-bit-and-python/01-state-machine.svg"
    caption="多行解析的状态机：每读一行先判断是否匹配 start_state，命中则开启新记录，未命中就作为续行拼到上一条记录后面。" >}}

有两种配置多行解析器的方式：

- **内置多行解析器**：无需任何额外配置，[Fluent Bit](https://chronosphere.io/fluent-bit-academy/) 就提供了若干预配置的解析器（内置），用于解决特定的多行场景，比如 **CRI、Python、Go、Docker 与 Java**。可以参考这份[文档](https://github.com/fluent/fluent-bit/blob/master/conf/parsers.conf)预览内置解析器的配置。
- **可配置多行解析器**：除了上面列出的内置解析器，你还可以在配置文件中用自定义规则定义自己的多行解析器。

想进一步了解多行解析器，请参考这份[文档](https://docs.fluentbit.io/manual/administration/configuring-fluent-bit/multiline-parsing)。

### 解析多行日志：Input 阶段 vs Filter 阶段

在 [Fluent Bit](https://chronosphere.io/learn/fluent-bit-vs-fluentd/) 中处理多行日志解析时，关于「在哪里把相关的日志行拼起来」有两个主要选择：**input 阶段**或 **filter 阶段**。两种方式各有鲜明特点与性能影响。我们逐一来看。

### Input 阶段的多行解析

在 input 阶段，多行解析在数据被摄入后立刻生效——例如使用 tail 输入插件读取日志文件时。此时，解析器的规则用于把属于同一上下文的日志行归组成单条记录，然后才进入后续处理。这种方式确保日志的完整结构从摄入那一刻起就被保留下来，因此非常适合下游处理（如过滤、路由或输出格式化）依赖于完整日志条目的场景。

这种方式的一个关键优势是性能。由于拼接发生在读取日志文件的过程中，它避免了在 pipeline 后段再做缓冲与重复处理的开销。

### Filter 阶段的多行解析

另一种做法是使用 **multi-line filter** 在 pipeline 的后段拼接消息。这个 filter 的设计目的，是把属于同一上下文——比如堆栈追踪或多行应用日志——但在摄入阶段被拆成多条独立记录的日志行重新聚合起来。

不过，这种方式有一些细微之处：

- **性能考虑**：在 filter 阶段拼接日志的效率低于 input 阶段。Fluent Bit 文档建议，只要日志来自文件，就尽量使用 tail 插件的多行支持，因为它在摄入过程中就处理日志，而不是之后。
- **缓冲行为**：当 Buffer 选项启用时，filter 会一直持有消息，直到它们被完整拼接或触发超时。不启用缓冲时，它每次只处理一个 chunk，对那种会把多行消息拆到不同 chunk 的输入来说可能效果不佳。
- **在 pipeline 中的位置**：multi-line filter 应当是 pipeline 中的第一个 filter。由于它会把拼接后的记录重新投递到 pipeline 的头部，任何放在它之前的 filter 都会处理日志两次——拼接前一次、拼接后一次。这个 filter 会忽略自己重新投递的记录，但其他 filter 不会。
- **单 filter 限制**：你不能配置多个 tag 重叠的 multi-line filter，因为那会造成无限循环。正确做法是只用一个 filter，给它一个逗号分隔的解析器列表（例如 `multiline.parser = parser1,parser2`）。

### 选择合适的方式

- 当日志来自文件或容器、性能至关重要、且日志结构在摄入时已确定时，使用 **input 阶段解析**（例如通过 tail）。
- 当日志以独立记录的形式被摄入（例如通过网络输入）、需要之后再重组，或者你需要在初始处理之后灵活应用解析规则时，使用 **filter 阶段解析**。

{{< figure src="/images/posts/cncf/1179-managing-multi-line-logs-with-fluent-bit-and-python/02-input-vs-filter.svg"
    caption="两条路线的取舍：input 阶段边读边合并、开销最小；filter 阶段灵活但会引入缓冲等待、顺序约束与死循环风险。" >}}

> 💡 **译注**：为什么 filter 阶段的「必须是第一个 filter」这条约束这么重要？因为 multi-line filter 的工作方式是**把拼接好的记录重新投递到 pipeline 头部**，而不是就地修改。如果它前面还有别的 filter（比如一个 `modify` 改写字段的 filter），那条记录会先被改写一次、拼接后又被改写一次，于是重命名字段、追加标签这类操作会被执行两遍。更隐蔽的是**无限循环**：两个 tag 重叠的 multiline filter 会把对方的输出当成新输入，互相投递，日志量瞬间放大。所以官方给的方案是「一个 filter + 多个 parser」，用 parser 列表覆盖多种格式，而不是堆多个 filter。

## 结论

多行日志对调试很有帮助，但如果管理不当，会让分析变复杂。Fluent Bit 提供了稳健的解决方案：通过它的多行解析器，在 input 阶段或 filter 阶段把这些日志合并成单条结构化记录。选对方式——追求性能选 input，追求灵活选 filter——你就能简化排查流程，并确保关键细节不被破坏。

本文是一个两部分系列的第一篇。下一篇我们会详细讨论[如何在 Fluent Bit 中用内置解析器处理多行日志](https://chronosphere.io/learn/multiline-builtin-parsers-fluent-bit/)。

---

## 总结

- **多行日志的本质是「边界丢失」**：机器按换行符切分，人按语义分组，两者不一致就会把一次异常拆成五条记录，后续的搜索、聚合、告警都建立在错误的粒度上。
- **优先在 input 阶段合并**：tail 插件边读边拼，没有额外缓冲、没有重复处理，且下游 filter 一上来就能拿到完整字段。这是官方推荐，也是绝大多数日志文件场景的默认答案。
- **filter 阶段是「不得不」时的选择**：只有当多行消息在摄入时已经被拆成独立 record（典型是网络输入）才用它，并且必须放在 pipeline 第一位，还要接受 buffer 等待与超时的代价。
- **合并的判定靠 start_state**：解析器的核心是一条「什么样的行算新记录开头」的正则，命中即切分、未命中即续行。写自定义 parser 时，选错这一条正则，要么把十条日志并成一条，要么一条也并不上，两种错都很难从输出里一眼看出。
- **内置解析器先试，别急着自定义**：CRI、Python、Go、Docker、Java 这些格式的边界规则已经被踩过坑，直接用比手写正则稳。

一句话概括：多行日志的解法不是「收集时小心一点」，而是在管道最靠前的位置，用一条明确的正则把语义边界重新画出来。
