# 用 GenAI 语义约定与 Weaver 构建 OTel 插桩的 Agent Harness

> 原文标题：Building an Agent Harness for OTel Instrumentation with GenAI Semantic Conventions and Weaver
> 原文链接：<https://opentelemetry.io/blog/2026/agent-harness-genai-instrumentation/>
> 发布日期：2026-11-12

---

## 核心要点

- 手工为每个框架写插桩既慢又容易偏离规范
- 解法是把这件事当作一个有明确验收标准的生产流程来设计
- 以 CrewAI 为例（≤0.80 版本没有足够 hook），不得不包装以下内部方法
- 有 violation 时进程非零退出——这是能进 CI 的前提
- 这条「非零退出」看似细节，实则是整个方案能成立的关键：它把「AI 生成的代码是否合规」变成可自动判定的布尔值
- 这是插桩设计的核心原则，也是 Research Agent 最重要的产出

## 导读

给一个 GenAI 框架做插桩，意味着要找到合适的扩展点、把它的操作映射到 OpenTelemetry 语义约定、验证结果，并在框架演进时持续维护。每来一个新框架就重做一遍，需要投入相当可观的工程时间。（全文分 10 个小节展开。）

---

我们一直在试验：让一队 agent 来完成其中大部分工作。这些 agent 检查某个框架、提出方案、按 [OpenTelemetry GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)实现，并用 [OpenTelemetry Weaver](https://github.com/open-telemetry/weaver) 检查产出的遥测数据。工程师负责评审方案与最终产出的 pull request。

## 为什么要把插桩自动化？

即便是经验丰富的贡献者，也可能花上数天给一个框架做插桩。不同实现在属性选择、单位、span 边界上也往往不一致，导致跨框架查询遥测数据变得困难。Agent 可以接手其中重复性的调研与实现工作；GenAI 语义约定与 Weaver 则提供了共享的规范，以及一种校验产出的手段。

## 三个组成部分

这套系统由 GenAI 语义约定、Weaver 和一个 orchestrator 构成。

**GenAI 语义约定**定义契约：span 名称、属性名、单位，以及哪些字段承载模型、token、消息与 tool call。生成的插件应遵循这些定义。

**Weaver** 是校验器。我们依赖它的 [live-check](https://github.com/open-telemetry/weaver/tree/v0.25.1/crates/weaver_live_check) 能力：它启动一个 OTLP 监听器，把运行中的插桩发出的遥测数据流过一组 _advisor_，再与解析后的语义约定注册表比对。内置 advisor 覆盖基础检查（`missing_attribute`、`type_mismatch`）；默认的 OTel Rego 策略补充命名与格式规则，你也可以通过 `--advice-policies` 提供自己的策略。每条发现都带级别——`violation`、`improvement` 或 `information`——当报告里出现 violation 时，Weaver 以非零状态码退出。

> 💡 **译注**：Weaver 是 OTel 官方的「语义约定工具链」，既能从 YAML 定义生成代码与文档，也能反过来校验真实遥测。本文用的是它的 live-check 模式：它像一个假 backend 那样通过 OTLP 接收数据，逐条对照 SemConv registry 打分，把「span 名不合规」「属性缺失」这类问题当作编译错误来报。这比让模型自己判断「像不像符合规范」可靠得多。

**编排层（orchestration layer）** 负责调度 agent 并提交最终的 pull request。我们用的是自建的多 agent 任务平台，但一个编排器其实只需要能检出仓库、运行 agent、开 pull request 即可。

## 架构

给定一个框架仓库，比如 [LangChain](https://github.com/langchain-ai/langchain)，系统会为它开一个带插桩的 pull request。下图示意各角色与外部规范之间的关系：

```
                目标框架仓库
            ┌────────────────────┐
            │ LangChain          │
            │ repository         │
            └────────────────────┘
                      │
                 检出、克隆
                      ▼
  ┌────────────────────────────────────────┐
  │               Team Lead                │
  └───────────────────┬────────────────────┘
                      ├──▶ Research             克隆仓库、研究架构与扩展点
                      ├──▶ Plan Review          打分、产出 execution-plan.md
                      ├──▶ Coding               按 GenAI SemConv 实现
                      ├──▶ Code Review & Tests  评审代码、补单元测试
                      ├──▶ E2E & Deploy         准备 Kubernetes 集成测试
                      └──▶ Observation          抓 OTLP 交给 Weaver 校验

                 全部通过后
                      │
                      ▼
           ┌──────────────────────┐
           │ Pull request         │
           │ 含生成的插桩         │
           └──────────────────────┘

    GenAI semantic conventions ┄┄▶ target spec（目标规范）
    Weaver live-check          ┄┄▶ conformance signal（一致性信号）
```

## Agent 团队

编排器把工作分配给彼此独立的 agent，分别负责调研、规划、编码、测试与验证。

- **Team Lead Agent** —— 初始化整轮运行，为其他 agent 排序，并持有这一轮循环的状态。
- **Instrumentation Research Agent** —— 克隆目标框架，研究它的架构，优先寻找公开扩展点，例如 hook 与 callback。它会调研已有实现，产出一份调研报告，列出候选插桩策略；只有当这些扩展点无法观测到所需生命周期时，才考虑方法包装（method wrapping）。
- **Plan Review Agent** —— 从复杂度、可维护性和覆盖率三个维度给候选方案打分，选出最佳者，并写出细粒度的 `execution-plan.md`，指明用哪些扩展点、每个属性应从何处取值。这一步本质上是生成规格，也正是适合人工评审的切入点。
- **Coding Agent** —— 按 GenAI 语义约定实现 `execution-plan.md`，复用共享的 GenAI 工具（utilities）。
- **Code Review & Test Validation Agent** —— 评审生成的代码、编写单元测试，并与 Coding Agent 反复往来，直到评审意见处理完毕、测试通过。
- **E2E Generation & Deployment Agent** —— 与编码并行工作，提前准备集成测试 harness，使插件就绪时测试环境也已就绪。
- **Observation Agent** —— 在 Kubernetes 上运行 harness，抓取 OTLP 输出，交给 Weaver 做语义校验，并持续观察工作负载，寻找内存泄漏和其他运行时回归。

## 循环工程

Team Lead Agent 负责调度每一步。当方案需要变更时，其他 agent 可以把控制权交回给它。

下图示意一轮完整循环，以及两类退回路径：

```
  ① Instrumentation research   克隆仓库、研究架构、提出候选策略
        │
        ▼
  ② Plan review & scoring      产出 execution-plan.md
        │
        ▼
  ③ Coding                     按 SemConv 实现
        │
        ▼
  ④ Code review & unit tests
        │
        ▼
  ⑤ E2E integration test       在 Kubernetes 上跑框架示例
        │
        ▼
  ⑥ Weaver live-check ──violation──▶ 退回 ③
        │ clean
        ▼
  ⑦ Soak & runtime watch ──regression──▶ 退回 ③
        │ stable
        ▼
     Pull request
```

代码评审与单元测试之后，我们把框架的示例打包成容器镜像，加上插桩，在测试用 Kubernetes 集群里运行。Weaver 校验产出的 OTLP 数据。出现 violation 就把工作退回 Coding Agent；通过则进入 soak test，观察内存泄漏与其他运行时回归。工程师可以随时打断 Team Lead，修改方案或重跑某一步。

## 生成的插桩长什么样

有两个设计选择塑造了生成的代码。

第一，`execution-plan.md` 在任何代码写出之前就固定了插桩点。我们不会直接让 Coding Agent 去包装方法：调研阶段优先采用公开 hook 与 callback，只要它们能覆盖所需生命周期。例如 OpenAI Agents SDK 暴露了生命周期 hook，那里就优先采用该策略。下面展示的 CrewAI 插件要支持到 0.80，而该版本的公开 callback 并未暴露这些 span 所需的完整 start/end 生命周期，所以它的方案选择了方法包装。较新的 CrewAI 版本提供了更宽的事件监听 API；对这些版本，应优先评估用原生 API。包装方案会呈现为一份显式、可评审的目标清单：

```python
_CREWAI_UNINSTRUMENT_TARGETS = (
    ("crewai.crew", "Crew", "kickoff"),
    ("crewai.crew", "Crew", "kickoff_async"),
    ("crewai.flow.flow", "Flow", "kickoff"),
    ("crewai.flow.flow", "Flow", "kickoff_async"),
    ("crewai.agent", "Agent", "execute_task"),
    ("crewai.task", "Task", "execute_sync"),
    ("crewai.tools.tool_usage", "ToolUsage", "_use"),
)
```

评审者可以拿这些目标去对照框架的 API。

第二，agent 会把框架对象映射到共享的 GenAI 工具上，而不是自己手写属性名。[`opentelemetry-util-genai`](https://github.com/open-telemetry/opentelemetry-python-genai) 现已位于 OpenTelemetry Python GenAI 仓库的 `util/opentelemetry-util-genai` 目录下。它的 `handler.invoke_local_agent()` 方法会为在同一进程内运行的 agent 创建一个 `AgentInvocation`。

下面的最小包装器把我们的 CrewAI 示例适配到该上游 API；它不是原始生成插件的代码片段。这里 `wrapped` 是原始的已绑定 `Agent.execute_task` 方法，`instance` 是 CrewAI agent，`args` 与 `kwargs` 是该方法的参数。包装器注册与 SDK 配置已省略：

```python
from opentelemetry.util.genai.handler import get_telemetry_handler


def wrap_execute_task(wrapped, instance, args, kwargs):
    handler = get_telemetry_handler()
    with handler.invoke_local_agent(agent_name=instance.role) as invocation:
        if invocation.should_capture_content:
            invocation.agent_description = instance.goal
        return wrapped(*args, **kwargs)
```

这个工具会启动一个 `INTERNAL` span，在调用期间将它设为 current，并在上下文管理器退出时结束它。如果被包装的方法抛出异常，工具会记录这次失败，并让异常继续向外传播。包装器在复制 agent 的 goal 之前会检查 `should_capture_content`——因为 goal 里可能含有用户提供的指令。

共享工具负责属性名与遥测生命周期，但插桩仍须正确映射框架的数据。这些映射我们既用测试和人工评审来验证，也用 Weaver 的 registry 检查来验证。

原始生成的插件使用的是我们为早期工具包所做的扩展，位于 [alibaba/loongsuite-python](https://github.com/alibaba/loongsuite-python)，其中包括 fork 特有的 `InvokeAgentInvocation` 类型。上面的示例改用上游 API，以便读者直接从 OpenTelemetry 的工具起步。把这些插件迁移到上游 API 属于下文所述的上游化工作的一部分。

## 用 Weaver 验证输出

Weaver 把产出的 OTLP 数据与解析后的语义约定注册表比对。

Observation Agent 并不直接调用 Weaver。它通过 conformance runner 驱动运行：runner 启动场景、把它指向一个 OTLP 端点，并把产出的数据交给 `weaver registry live-check`。要跑一个公开示例，可在 [semantic-conventions-conformance](https://github.com/open-telemetry/semantic-conventions-conformance) 仓库根目录执行 CrewAI/OpenInference 场景：

```sh
otel-conformance scenarios/gen-ai/python/crewai/openinference
```

它的 `conformance.yaml` 指定了 runner 与插桩：

```yaml
runner: genai-conformance
instrumented_library: crewai
instrumentation_library: openinference-instrumentation-crewai
```

这个公开场景演示的是 runner 搭配 OpenInference，而不是我们的 LoongSuite 插件。`genai-conformance` 包装器提供了语义约定注册表的版本固定（pin）与 advice 策略，因此重复运行用的是同一套定义。

随后每个场景都在各自的 live-check 下运行，出现 violation 就判定该次运行失败。这是默认行为；`--report-only` 是退出方式，它把语义发现降级为警告，但场景崩溃或没有产出可供度量的数据时仍会失败。

在我们用 LoongSuite 插件的另一次运行中，一个样本实体返回了这样的发现：

```json
{
  "live_check_result": {
    "all_advice": [
      {
        "id": "span_status_ok_set_by_instrumentation",
        "context": { "status_code": "ok" },
        "message": "Span 'execute_tool ping' has status.code='ok'; instrumentations must leave status UNSET on success (OK is reserved for application code).",
        "level": "violation",
        "signal_type": "span",
        "signal_name": "execute_tool ping"
      }
    ],
    "highest_advice_level": "violation"
  }
}
```

runner 中与领域无关的 advice 策略把「插桩把 span 状态设为 OK」标记为问题。Coding Agent 在一个 tool span 上就是这么做的。Weaver 的非零退出码把这条发现送回去修正。

同一个 runner 还会产出覆盖矩阵，显示某个插件发出了哪些注册表定义的属性、漏掉了哪些。覆盖率是度量而非门禁，所以这类运行使用 `--report-only`：缺失属性会被记录，但不会导致构建失败。

![14 个 LoongSuite Python 插桩、29 个属性下 invoke-agent internal span 的覆盖矩阵](<https://opentelemetry.io/blog/2026/agent-harness-genai-instrumentation/invoke-agent-internal-spans-loongsuite.svg)

矩阵展示了 14 个 LoongSuite Python 插桩、29 个属性的覆盖情况。社区的[实时一致性矩阵](https://open-telemetry.github.io/semantic-conventions-conformance/?link-check=no&last-validated=2026-10-29#/signals/span%3Agen_ai.invoke_agent.internal)展示了同一信号在公开场景下的表现；它目前还不包含上面这些 LoongSuite 插件。

另外，对于 agent 发出、但注册表未定义的属性，Weaver live-check 会报为 `missing_attribute` violation。当我们临时接受某个已知 violation 时，会在 `expected_violations` 中列出其 finding `id` 与原因。如果 Weaver 不再报出该 violation，这次运行同样会失败，提示该条目已过期、应当删除。覆盖率只统计注册表定义的属性，因此自定义扩展不会抬高插件的分数。如果多个框架需要同一个注册表未定义的属性，我们会提议把它加入 GenAI 语义约定。

Coding Agent 曾为 CrewAI 插件添加 `gen_ai.crewai.*` 属性，用于承载 GenAI 语义约定中缺失的细节；由于 [OpenTelemetry 的命名指南](https://opentelemetry.io/docs/specs/semconv/general/naming/)警告该前缀可能与未来的标准属性冲突，未来的 prompt 应要求 agent 只发出注册表定义的 GenAI 属性。

## 目前已经交付的内容

我们用这套系统驱动了一系列 GenAI 框架、agent SDK 与 agent benchmark 的端到端插桩开发。生成的插件位于 Loongsuite Python 中的 `instrumentation-loongsuite` 包，也就是阿里巴巴基于 Apache-2.0 发布的 OpenTelemetry Python 插桩发行版；每个插件都在 pull request 阶段经过人工评审。它们目前覆盖的框架与 SDK 包括 CrewAI、LangChain、LangGraph、LiteLLM、AutoGen、AgentScope、Dify、Google ADK、Claude Agent SDK、Microsoft Agent Framework、MCP 和 mem0，此外还有 BFCL-v4、WebArena、MiniSWEAgent 等 agent benchmark。

一致性检查有助于让它们的遥测数据在各框架之间保持一致。

我们也在努力把这批插桩贡献到 OpenTelemetry Python GenAI 项目；相关讨论已在 [opentelemetry-python-genai#185](https://github.com/open-telemetry/opentelemetry-python-genai/issues/185) 中开放，首批插桩 pull request 已进入评审。

## 哪些做法没有奏效

第一个版本没有 Weaver 检查。我们让一个评审模型判断遥测数据是否遵循规范，但它有时会放过违反约定的输出。我们随后用「与注册表比对 + violation 非零退出」取代了这种判断。

Claude Agent SDK 则暴露了另一种限制。它的 Python 包包装的是闭源的 Claude Code CLI，agent 循环、tool 派发与模型调用都发生在 CLI 内部。插件能上报跨越进程边界的内容，但抓不到 CLI 内部的细节。调研与规划无法还原框架本身没有暴露的数据。

规划仍然需要框架领域的专业知识。第一版 `execution-plan.md` 常常漏掉框架生命周期的细节，因此需要一位熟悉该框架的工程师在实现之前评审方案。相比让 agent 独自选择插桩策略，它们在「实现一份已评审的方案」上更可靠。

## 人工审查在哪里不可替代

语义约定定义了属性名与 span 类型，但把框架的操作映射到它们仍需判断。

有些取值有直接的来源：`gen_ai.tool.name` 与 `gen_ai.tool.call.id` 来自 tool-call 对象，`gen_ai.usage.input_tokens` 与 `gen_ai.usage.output_tokens` 来自 provider 的 usage 数据。另一些映射需要更多判断。CrewAI 暴露 crew、task、agent 与 flow，插桩必须决定它们之中哪些操作代表一次 `invoke_agent` 操作、哪些需要不同的 span。这个决定需要人工评审。

如果你维护某个 GenAI 框架，并希望以这种方式为它编写插桩；或者你愿意帮助改进驱动这一切的语义约定：

- 如果你发现我们的 agent 很可能踩到的缺口，请在 [GenAI 语义约定仓库](https://github.com/open-telemetry/semantic-conventions-genai)提 issue。
- 加入 [GenAI Semantic Conventions and Instrumentation SIG](https://github.com/open-telemetry/community/blob/8b6c5060617ced1caf4c39ff5b7318aa2e9c7569/projects/gen-ai.md) 的讨论，帮助决定接下来标准化什么。
- 随着生成的插桩向上游迁移，为 [OpenTelemetry Python GenAI](https://github.com/open-telemetry/opentelemetry-python-genai) 贡献代码。

---

## 总结

**关键结论**

- 手工为每个框架写插桩既慢又容易偏离规范
- 解法是把这件事当作一个有明确验收标准的生产流程来设计
- 以 CrewAI 为例（≤0.80 版本没有足够 hook），不得不包装以下内部方法

**行文脉络**

- 为什么要把插桩自动化？
- 三个组成部分
- 架构
- Agent 团队
- 循环工程
- 生成的插桩长什么样
- 用 Weaver 验证输出
- 目前已经交付的内容

*（本段由正文结构与核心要点自动整理。）*
