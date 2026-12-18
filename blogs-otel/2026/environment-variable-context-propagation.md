# 帮助我们稳定环境变量上下文传播

> 原文标题：Help us stabilize environment variable context propagation
> 原文链接：<https://opentelemetry.io/blog/2026/environment-variable-context-propagation/>
> 发布日期：2026-09-08

---

## 核心要点

- 并非所有的 trace 都会跨越网络边界
- 在 CI/CD、批处理和命令行工作流中，trace 通常通过进程创建（父进程启动子进程）传播
- 反馈期至少持续到 2026 年 11 月 2 日，并在报告新问题后重新计算 14 天
- 当没有共享的方式在进程间传递 trace 信息时，每个进程的 span 会形成独立的 trace，导致可观测性断裂
- OpenTelemetry 规范现已发布环境变量作为上下文传播载体的候选版本（Release Candidate）

## 导读

并非所有的 trace 都会跨越网络边界；在 CI/CD、批处理和命令行工作流中，trace 通常通过进程创建（父进程启动子进程）传播；反馈期至少持续到 2026 年 11 月 2 日，并在报告新问题后重新计算 14 天。全文分 5 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

一条 trace 并不总是跨越网络边界。工作流运行器启动一个 shell，shell 启动构建工具，构建工具再启动测试进程。批处理和数据处理系统也会创建类似的子进程链。如果没有一种共享方式在这些边界间传递 trace 信息，每个进程的 span 可能最终散落在不同的 trace 中。

如果你对 [context propagation][] 不熟悉，它是把信息从一个服务或进程传递到下一个的机制。对于 tracing，这包括让新 span 加入同一 trace 的 trace 和 span 标识符。它还可以携带 baggage：由应用定义、传递给下游工作的键值对。

OpenTelemetry 规范现在有一个 release candidate，用于[使用环境变量作为上下文传播载体][env-carrier-spec]。它标准化了当协议头或消息元数据不可用时，propagator 如何使用环境变量在进程间携带 trace 上下文和 baggage 等数据。

在将该规范标记为 Stable 之前，我们希望听取语言实现者、工具作者、平台工程师，以及运行真实 CI/CD、批处理和命令行工作负载的用户的反馈。

## 什么是环境变量载体？

载体是用于在服务或进程间传递传播数据的媒介。propagator 把传播字段写入载体，并在接收端读取它们。HTTP 头是常见的载体。当一个进程启动另一个进程时，子进程的环境可以扮演同样角色：传播字段在子进程启动前写入，并在其初始化期间读取。

> 💡 **译注**：「载体（carrier）」这层抽象的价值在于把「传什么」和「怎么传」拆开：propagator 只负责把 traceparent / baggage 序列化成字符串，写进 HTTP 头还是写进子进程的 environ 由载体决定。正因为如此，同一套 W3C propagator 不加改动就能从网络请求复用到 CI 里的 fork/exec——环境变量是进程创建时唯一必然被继承的通道，既不需要协议配合，也不需要中间件。

Release candidate 定义了让它在跨平台上一致工作的规则。在规范中，用于字符串键值载体的 propagator 类型称为 [`TextMapPropagator`][text-map-propagator]。

例如，使用 W3C Trace Context 和 W3C Baggage propagator 时，传播字段表示为如下环境变量：

```text
TRACEPARENT=00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
TRACESTATE=vendorname=opaquevalue
BAGGAGE=build.id=42,repository.name=example
```

[OpenTelemetry Propagators API][propagators-api] 把向载体写入传播字段称为 **injection（注入）**，读取称为 **extraction（提取）**。

在进程内部，OpenTelemetry 把传播数据保存在 `Context` 中。对于 tracing，该数据包括 `SpanContext`；也可包括 `Baggage`。注入时，propagator 从当前 `Context` 读取数据并写入载体。提取时，它读取载体并返回包含该数据的新 `Context`。

环境载体不解释这些值；它把它们当作纯字符串处理。配置的 propagator 仍负责选择字段名称、校验和解析值。这使该载体既可用于 W3C 格式，也可用于 B3 等格式。

环境变量名称比 HTTP 头名称有更多限制，因此规范定义了一套归一化算法。它把 ASCII 字母转换为大写，把不支持的字符替换为下划线，并确保名称不以数字开头。例如：

```text
x-b3-traceid -> X_B3_TRACEID
```

该规则在实现读取（`Get`）、写入（`Set`）或列出（`Keys`）环境变量时一致适用，包括在 Windows 等不区分大小写的平台上。

## 进程间的传播如何工作

预期的生命周期遵循进程环境已有的工作方式：

1. 初始化期间，配置的 propagator 从子进程启动时接收到的环境中提取值到 `Context`。
2. 应用使用该 `Context` 创建 span 并执行工作。
3. 在启动另一个子进程之前，应用复制环境，并从其当前 `Context` 把传播字段注入到该副本。
4. 应用用修改后的环境启动子进程，循环重复。

```
┌─────────────────────┐
│ 从环境提取上下文      │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│ 创建 span 并执行工作  │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│ 复制环境并注入上下文   │
└──────────┬──────────┘
           ▼
┌─────────────────────┐
│ 用副本环境启动子进程    │──┐
└─────────────────────┘  │
        ┆ 在子进程中重复    │
        ▼                   │
   (回到顶部)               │
```

应用应为每个子进程使用单独的环境副本。当多个进程并发运行且属于不同 span 时，这尤为重要。把传播变量视为启动输入，也避免了对父进程全局环境的修改依赖。

## 用例与实现

### OpenTelemetry 语言实现

OpenTelemetry 语言实现可提供辅助工具，让配置的 propagator 从进程环境读写。视语言而定，辅助工具可能是一个 carrier 类型、一对 getter/setter，或其他语言恰当的 API。它可能位于 API、SDK 或 contrib 包中。插桩可使用这些辅助工具在进程启动时提取传入值，并在启动子进程前把字段注入到复制的环境。

这些辅助工具不启动子进程。应用代码或插桩负责启动子进程，并把准备好的环境传递给相应的进程 API。配置的 propagator 处理其传播格式，因此集成无需自己解析 W3C Trace Context、W3C Baggage、B3 或其他受支持格式。

### otel-cli 等命令行工具

命令行工具可以应用同样的模式，而无需每个 shell 脚本直接集成 OpenTelemetry API。在配置好 tracing（例如设置 OTLP 端点）后，[otel-cli][] 可以围绕一条命令创建 span，并把该 span 的 `TRACEPARENT` 注入到命令的环境中：

```console
otel-cli exec --service build --name compile -- make all
```

默认情况下，当存在有效的传入 `TRACEPARENT` 时，`otel-cli` 用它作为所创建 span 的父 span。如果 `make`、它启动的进程、或另一个 `otel-cli` 调用提取了传播的 `TRACEPARENT`，它们的 span 可留在同一条 trace 中。这是使用环境变量跨越命令边界延续 trace 的实际示例。OpenTelemetry 语言实现为已插桩的应用和库提供相同的底层构建块。

### Shell 脚本

[Thoth][] 为 shell 脚本以及 GitHub Actions 提供 OpenTelemetry 插桩。对于 shell 脚本，source 其 `otel.sh` 文件会初始化项目的 SDK 和自动插桩。它为脚本创建根 span，为支持的命令创建 span，并把插桩延续到子 shell 和使用 shebang 的可执行脚本。它还可以通过 `curl` 和 `wget` 等受支持的 HTTP 客户端注入 W3C `traceparent` 头。Thoth 通过子进程环境传播 `TRACEPARENT` 和 `TRACESTATE`。

### GitHub Actions

GitHub Actions 的环境传播不只是假设。两个独立的社区项目展示了不同方法：

- Thoth 还提供工作流级和 job 级插桩。其 job 级插桩在 GitHub runner 上运行，把插桩注入 shell、Node.js、Docker 和 composite action 步骤，并使用 `TRACEPARENT` 和 `TRACESTATE` 把上下文延续到子进程。
- [Run with Telemetry][] 把特定命令包裹在一个 span 中，并将结果的 `TRACEPARENT` 放入该命令的环境。其可选的 `job-as-parent` 模式让生成的命令 span 加入代表整个 job 的 trace。

### Jenkins

[Jenkins OpenTelemetry 插件][Jenkins OpenTelemetry plugin] 在一个成熟的 CI 系统中提供了具体示例。它在 shell、batch 和 PowerShell 步骤的环境中暴露当前 `TRACEPARENT` 和 `TRACESTATE`。由步骤调用的、感知 OpenTelemetry 的构建或测试工具可使用该上下文，将其 span 连接到 Jenkins pipeline trace。

该插件还有一个配置选项，可把选定的 `OTEL_*` SDK 配置变量导出给下游工具。这些变量解决的是另一个问题：`TRACEPARENT` 和 `TRACESTATE` 携带 trace 上下文，而 `OTEL_EXPORTER_OTLP_ENDPOINT` 等变量配置下游进程如何处理遥测。

### Argo Workflows

[Argo Workflows][] 是另一个有用的示例。Argo 把工作流步骤建模为运行在 Kubernetes 上的容器。工作流集成可以把传播字段注入每个容器的环境。已插桩的代码或 `otel-cli` 等工具随后可提取这些字段并延续 trace。

```
┌────────────────────┐
│ 工作流集成            │
└─────┬──────────┬───┘
      │注入字段    │注入字段
      ▼          ▼
┌─────────────┐ ┌─────────────┐
│ Pod A 中的容器│ │ Pod B 中的容器│
│ 自有环境     │ │ 自有环境     │
└─────────────┘ └─────────────┘
```

每个目标容器需要单独注入，因为 Kubernetes Pod 不继承彼此的进程环境。在容器内部，同一载体可把传播字段传递给它启动的任何子进程。

该机制同样适用于批处理调度器、ETL 系统、测试运行器，以及其他通过进程创建而非请求协议连接工作的环境。

## 安全与限制

环境变量对进程中运行的所有代码都可访问。在某些系统上，它们也可能对具有足够权限的其他进程或用户可见。不要把传播变量用于密钥，并在跨越信任边界传递前审查 baggage。接收进程必须把传播字段视为不受信任的输入，并让配置的 propagator 校验它们。

环境载体仅传输传播字段。它不创建 span、不配置 SDK、不替代通过网络协议的传播，也不在容器或 Kubernetes Pod 之间自动传播。

## 请现在报告问题

该文档目前标记为 Release Candidate。多个 OpenTelemetry 语言已有实现，当前覆盖情况记录在[规范合规矩阵][specification compliance matrix]中。更广泛的实现工作在 [SDK 实现跟踪 issue 4771][sdk-tracker] 中跟踪。

**反馈期：** 我们将至少等待到 2026 年 11 月 2 日，并且在没有新的相关问题报告的情况下至少等待 14 天，才会稳定该规范。如果重大发现需要规范更新，我们会在这些更新可供评审时重新启动 14 天反馈期。这给社区留出时间在稳定化前验证任何实质性变更。

我们现在希望确定这些要求是否足够清晰、可移植、安全且可实现，以将文档标记为 Stable。我们特别希望获得对以下问题的反馈：

- 归一化规则在你的操作系统和运行时上工作吗？
- 你的语言实现能否以语言恰当的方式暴露提取和注入？
- 进程启动和子环境指引是否足够清晰？
- 该模型是否适用于 GitHub Actions 和 Argo Workflows 等 CI/CD 系统，以及批处理和命令行工具？
- 是否遗漏了任何并发、安全或信任边界方面的顾虑？
- 是否有要求导致不同实现之间出现不兼容行为？

请阅读[环境变量载体规范][env-carrier-spec]，并对照实现或具体用例进行评估。发现问题后，请在可以采取行动的地方报告：

- 对于不清晰或不正确的要求、可移植性问题、缺失的用例或规范级安全顾虑，请[在 OpenTelemetry Specification 仓库开 issue][new-spec-issue]。在[稳定化 issue #5040][stabilization-issue] 上添加链接到新 issue 的评论。
- 对于特定于某个语言实现的行为，请在该实现的仓库开 issue，并交叉引用[实现跟踪][sdk-tracker]。
- 对于特定于某个工具或工作流平台的行为，请在该项目仓库开 issue。如果它也暴露了规范的缺口，请创建规范 issue 并把两者关联。

有用的报告应包含被插桩的进程或工作流、操作系统和运行时、配置的 propagator、环境变量名称、预期与实际行为，以及尽可能小的复现示例。还请指出问题是否涉及并发子进程、名称归一化或安全边界。

对稳定化 issue 点赞以帮助优先排序工作。当你发现阻碍或可以分享具体实现或生产经验时请添加评论；仅含 "+1" 的评论无助于我们评估规范。

你现在的反馈将帮助确保 Stable 意味着这一机制在语言实现、工具和工作流平台间一致工作。

[Argo Workflows]: https://github.com/argoproj/argo-workflows
[context propagation]: /docs/concepts/context-propagation/
[env-carrier-spec]:
  https://github.com/open-telemetry/opentelemetry-specification/blob/eec6fadba46a5002f55ff88ce4405d58a1aa4aec/specification/context/env-carriers.md
[Jenkins OpenTelemetry plugin]:
  https://github.com/jenkinsci/opentelemetry-plugin/blob/6f67e4ab1d1513f7f513d7570907dd341094a74d/docs/job-traces.md#environment-variables-for-trace-context-propagation-and-integrations
[new-spec-issue]:
  https://github.com/open-telemetry/opentelemetry-specification/issues/new/choose
[otel-cli]: https://github.com/tobert/otel-cli
[propagators-api]:
  https://github.com/open-telemetry/opentelemetry-specification/blob/ce9394dc3dd53bb182611d2f3ba1e8f53975e905/specification/context/api-propagators.md#operations
[Run with Telemetry]:
  https://github.com/krzko/run-with-telemetry/blob/c2636c369317450dfd825ae4b67760d49600ca18/README.md#environment-variables-injection
[sdk-tracker]:
  https://github.com/open-telemetry/opentelemetry-specification/issues/4771
[specification compliance matrix]:
  https://github.com/open-telemetry/opentelemetry-specification/blob/eec6fadba46a5002f55ff88ce4405d58a1aa4aec/spec-compliance-matrix.md
[stabilization-issue]:
  https://github.com/open-telemetry/opentelemetry-specification/issues/5040
[text-map-propagator]:
  https://github.com/open-telemetry/opentelemetry-specification/blob/ce9394dc3dd53bb182611d2f3ba1e8f53975e905/specification/context/api-propagators.md#textmap-propagator
[Thoth]:
  https://github.com/plengauer/Thoth/blob/f1837aa22450dd691359f1dd05bcc6aec41162dd/README.md#automatic-instrumentation-of-shell-scrips

---

## 总结

**关键结论**

- 并非所有的 trace 都会跨越网络边界
- 在 CI/CD、批处理和命令行工作流中，trace 通常通过进程创建（父进程启动子进程）传播
- 反馈期至少持续到 2026 年 11 月 2 日，并在报告新问题后重新计算 14 天

**行文脉络**

- 什么是环境变量载体？
- 进程间的传播如何工作
- 用例与实现
- 安全与限制
- 请现在报告问题

*（本段由正文结构与核心要点自动整理。）*
