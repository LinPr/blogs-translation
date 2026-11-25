# 用 gcx CLI 工具，让你和你的 agent 在终端里做可观测性

> 原文标题：Get observability in the terminal, for you and your agents, with the gcx CLI tool
> 原文链接：https://grafana.com/blog/get-observability-in-the-terminal-for-you-and-your-agents-with-the-gcx-cli-tool/
> 发布日期：2026-04-28

---


## 核心要点

- 例如，它能找出会导致破坏性操作的命令，这些命令需要显式确认，以减少 agent 犯的错
- 你要做的只是把 agent 指向某个服务，然后让它把该服务提升到标准状态
- gcx 就是为这样的世界构建的，因为它一开始就把 agent 放在心里，既帮助它们更快地响应 CLI 输出，也帮助减少 token 燃烧
- gcx 站在同一个位置上，它的默认值针对"调用者是 LLM"这一情形做了调优
- "这个 endpoint 为什么这周变慢了？" agent 会拉取 traces 与延迟直方图，而不只是 diff

## 导读

你要做的只是把 agent 指向某个服务，然后让它把该服务提升到标准状态。gcx 暴露了覆盖整个可观测性生命周期的原语：（全文分 3 个小节展开。）

---

- **埋点（Instrumentation）**：把 OpenTelemetry 接入代码库；验证 metrics、logs、traces 是否在流动；确认数据是否落到正确的 metrics、logs 与 traces 后端——全部在终端里完成。
- **告警、SLO 与合成检查**：根据你的服务实际发出的信号生成告警规则。基于真实的延迟或可用性指标定义 SLO 并推上线。搭起 synthetic probe，这样报障的就不是用户自己了。
- **Frontend Observability、Application Observability 与 Kubernetes Monitoring**：接入一个 Faro 埋点的前端、创建 app，并管理 sourcemap 让 stack trace 可读。借助 [Instrumentation Hub](https://grafana.com/blog/instrumentation-hub-a-guided-scalable-way-to-roll-out-your-observability-coverage-without-losing-control/?pg=get-observability-in-the-terminal-for-you-and-your-agents-with-the-gcx-cli-tool&plcmt=in-text) 接入后端服务与 Kubernetes 基础设施。
- **一切即代码**：把 dashboard、告警、SLO 与检查拉取成文件。用你的 agent 在本地编辑它们。再推回去。当需要人来看一眼时，直接打开一个指向 Grafana Cloud 的[深度链接](https://grafana.com/docs/grafana/latest/developer-resources/mcp/guides/generate-deeplinks-to-grafana/?pg=get-observability-in-the-terminal-for-you-and-your-agents-with-the-gcx-cli-tool&plcmt=in-text)。

把这一切放在一处，过去要花好几天的工单，就变成了一次 agent 会话。

## 为什么这对 agent 很重要

能通过命令行访问 Grafana、把可观测性当作代码来管理固然很好，但 gcx 真正的威力在你把 agent 接到它上面时才显现出来。

没有生产环境上下文，agent 只是在源码文件上做模式匹配，祈祷能撞上正确答案。有了 gcx，同一个 agent 可以读取运行中系统的状态，基于真实的生产观测而不是假设做出更有依据的决策。

结果是对话的形态变了。下面举几个你可能作为用户提出的问题，以及它如何通过使用 gcx 来解释和回应这些请求：

- **"这个 endpoint 为什么这周变慢了？"** agent 会拉取 traces 与延迟直方图，而不只是 diff。
- **"我这条新查询高效吗？"** agent 会针对真实的 metrics 后端实例运行这条 PromQL 查询，并据此迭代结果。
- **"我们的 checkout 达到 SLO 了吗？"** agent 在写任何一行字之前，会先读 SLO 定义与当前燃烧率（burn rate）。
- **"这条告警太吵了，修一下。"** agent 会检查规则、触发历史与相关 dashboard，然后提出调优后的阈值。

## 当 agent 驱动 gcx 时的行为

越来越清楚的是，agentic 编程工具就该待在终端里。CLI 契合模型真正的推理方式——文本进、文本出、稳定的退出码——而且它们能与开发者已有的每个凭证和配置组合。由 CLI 驱动的 agent 每个任务的成本往往更低，也比等效的 GUI 驱动方案更可靠。

gcx 就是为这样的世界构建的，因为它一开始就把 agent 放在心里，既帮助它们更快地响应 CLI 输出，也帮助减少 token 燃烧。

agent 已经知道怎么跑 `git`、`kubectl` 和 `go test`。gcx 站在同一个位置上，它的默认值针对"调用者是 LLM"这一情形做了调优。

当调用者是一个 LLM（而不是坐在键盘前的人）时，最重要的两件事是：

- 每条命令都通过 `--output` 输出 JSON 或 YAML，字段名跨版本保持稳定。这样，今天解析响应的 agent 下个月仍然能工作。
- 退出码与错误形状有文档且一致，因此 agent 可以按失败分支、自行恢复，而不是从 `stderr` 字符串里猜。

除此之外，gcx 还以你预期的方式为 agent 场景做了调优：它会自动检测自己是否由 Claude Code、Cursor 或类似工具驱动，并去掉 spinner、截断等对人有用的噪声（也可以用 `GCX_AGENT_MODE=true` 强制开启）。

它自带一份机器可读的、关于自身命令与 flag 的目录，因此 agent 可以在运行时发现能力，而不是从过时的训练数据里猜。例如，它能找出会导致破坏性操作的命令，这些命令需要显式确认，以减少 agent 犯的错。kubectl 风格的命名 context 让一个 agent 能在一次会话里同时操作多个 stack，而不改动全局状态。

agent 调用 gcx 的方式，和它已经在调用 `git` 或 `kubectl` 的方式一样：跑命令、读输出、继续下一步。不需要 wrapper，不需要 shim，也不需要定制的集成层。

## 今天就试用 gcx，并用自定义可观测性 skill 快速起步

要开始，请从 <https://github.com/grafana/gcx> 安装 gcx。然后把它指向你的 Grafana Cloud stack，交给你的编程 agent，几分钟内就能开始修那些挣扎中的服务。

虽然能力强的 agent 能自己摸索出大多数 gcx 工作流，我们仍附带了一组可移植的 agent skill，用来加速那些经常出现的任务。

Skill 是用于引导 AI agent 的专门指令，gcx 的 agent skill 覆盖可观测性配置、告警调查、SLO 管理与调查、合成检查调查等。它们在任何遵循 `.agents` skill 约定的 harness 中都能工作，包括 Claude Code，并且可以用一条命令安装。

下图示意人/AI 两种调用者与 gcx 的交互路径：

```
   人（终端）                        Agent（Claude Code / Cursor / …）
     │                                        │
     │ 直接敲命令                             │ 读自身 catalog 发现能力
     │ 看 spinner / 彩色输出                  │ 自动检测 → 去掉人类友好噪声
     ▼                                        ▼
   ┌───────────────────────────────────────────────────────────────┐
   │                          gcx CLI                              │
   │  --output json|yaml   ·  稳定字段名   ·  一致退出码/错误形状  │
   │  破坏性命令需显式确认  ·  kubectl 风格命名 context 隔离多 stack │
   └───────────────────────────────┬───────────────────────────────┘
                                   ▼
   ┌───────────────────────────────────────────────────────────────┐
   │  可观测性生命周期原语                                         │
   │  埋点/OTel 校验 · 告警与 SLO · synthetic · Faro 前端 ·          │
   │  Instrumentation Hub · dashboard/alert/SLO 拉取→本地编辑→推送  │
   └───────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇里有几条关于"给 agent 设计 CLI"的具体原则，比工具本身更值得记。第一条是**输出契约优先**：`--output` 输出 JSON/YAML、字段名跨版本稳定、退出码与错误形状有文档——这直接决定了 agent 能不能"按失败分支自行恢复"，而不是去正则匹配 `stderr` 里的人类文字。第二条是**机器可读的自我描述**：gcx 自带命令与 flag 的 catalog，agent 在运行时发现能力，避免靠过时的训练数据瞎猜（这是 2026 年 CLI 设计里越来越重要的一点）。第三条是**破坏性操作要显式确认**——agent 犯错不是"答错"而常常是"误执行"，所以需要一道硬闸。还有个实用细节：`GCX_AGENT_MODE` 让输出自动剥掉 spinner 与截断，因为这些对 LLM 纯属噪声，还白烧 token。至于"CLI 比 GUI 更适合 agent"的论断，理由也说得挺实在：文本进文本出、可组合、复用已有凭证、每任务成本更低更可靠——本质上是因为 GUI 需要视觉理解和坐标点击，而 CLI 的接口就是模型最擅长的文本。文中关于"有无生产上下文的 agent 差异"那段也很到位：没有 gcx 时 agent 在看源码做模式匹配，有 gcx 时它能读运行中系统的真实状态——这就是"猜"与"看"的区别。

---

## 总结

**关键结论**

- 例如，它能找出会导致破坏性操作的命令，这些命令需要显式确认，以减少 agent 犯的错
- 你要做的只是把 agent 指向某个服务，然后让它把该服务提升到标准状态
- gcx 就是为这样的世界构建的，因为它一开始就把 agent 放在心里，既帮助它们更快地响应 CLI 输出，也帮助减少 token 燃烧

**行文脉络**

- 为什么这对 agent 很重要
- 当 agent 驱动 gcx 时的行为
- 今天就试用 gcx，并用自定义可观测性 skill 快速起步

*（本段由正文结构与核心要点自动整理。）*
