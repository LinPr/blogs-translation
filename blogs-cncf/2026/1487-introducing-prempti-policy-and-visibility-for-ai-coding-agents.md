# 认识 Prempti：为 AI 编码代理补上策略与可见性

> 原文标题：Introducing Prempti: Policy and visibility for AI coding agents
> 原文链接：https://www.cncf.io/blog/2026/05/20/introducing-prempti-policy-and-visibility-for-ai-coding-agents/
> 发布日期：2026-05-20
> 原文作者：Leonardo Grasso（Falco Maintainer）

---

## 核心要点

- Claude Code 这类编码代理在你的用户会话、你的权限、你的文件系统里读文件、跑 shell、发网络请求，但开发者对它「到底做了什么」几乎没有结构化可见性。
- Falco 团队在 5 月 12 日发布 Prempti：一个运行在用户空间的轻量服务，无需 root、内核模块或容器，在工具调用**执行之前**拦截并按 Falco 规则裁决。
- 裁决只有三种：Allow（放行）、Deny（阻断并告知代理原因）、Ask（交互式询问你）。默认模式是 Guardrails，推荐先用 Monitor 观察几天再开阻断。
- 它复用 Falco 的插件体系新增 `coding_agent` 事件源，字段是 `tool.name`、`tool.input_command`、`tool.file_path`、`agent.cwd` 这类，写过 Falco 规则的人可零成本迁移。
- 默认规则集覆盖六类：工作目录越界、敏感路径（`/etc/`、`~/.ssh/`、`~/.aws/`、`.env`）、关闭沙箱、威胁行为、MCP 与 skill 内容投毒、持久化向量。
- 能力边界要说清：它拦截的是「代理声明的工具调用」，不是这些调用产生的系统调用；它不是沙箱，深度 syscall 级可见性仍要靠 Falco 的 eBPF/kmod。

## 导读

AI 编码代理已经真的进入了开发流程：它坐在终端里，替你读文件、跑命令、发请求、改代码。随之而来的问题很具体——它在你机器上到底做了什么，你其实只能看到聊天窗口里的那点输出。Falco 团队把这个空白定义为「运行时黑箱」，并用 Prempti 去填：在每次工具调用落到系统之前拦截一次，把事件送进 Falco 规则引擎，再把裁决送回代理。这篇文章讲清了它的工作原理、三种裁决、默认规则集覆盖的六类风险，也坦白交代了它的能力边界。如果你正在给团队放开编码代理的权限，这份材料可以直接当作评估清单。

---

AI 编码代理已经成为开发者工作流中真实的一部分。像 Claude Code 这样的工具就坐在你的终端里，读取你的文件、执行 shell 命令、发起网络请求、写代码——全都是代表你做的。它们快、能干，而且越来越多地被托付在真实机器上执行真实任务。

但伴随这份信任而来的，是一个值得认真对待的问题：你的编码代理究竟在你的机器上做什么？

5 月 12 日，Falco 团队发布了 Prempti，这是 Falco 生态里的一个新的实验性项目。Falco 是 CNCF 毕业项目、云原生运行时安全事实上的标准，长期为容器、Kubernetes 和主机带来策略驱动的检测能力。Prempti 把同一套模型扩展到了一个新的表面：AI 代理的工具调用生命周期。

## 代理在运行时是个黑箱

当一个编码代理执行 bash 命令、写文件、读配置时，这些动作发生在你的用户会话内、用你的权限、在你的文件系统上、拿着你的凭据。使用这些工具的大多数开发者，对这类活动没有任何结构化的可见性。你看得到代理的聊天输出，但看不到底下发生了什么。

举个简单的场景：你让编码代理重构一个模块。它读取你的源文件，做出修改。然后——也许是被一个恶意依赖触发，也许是它刚解析的文件里藏了一条意外指令——它试图读取 `~/.ssh/known_hosts` 或者往 `~/.aws/` 写文件。应该允许吗？如果它试过，你会知道吗？

[Falco 博客](https://falco.org/blog/introducing-prempti/)上的演示记录了这个情形。代理试图读写它不被允许触及的区域，两次都被拦住了。代理本身收到了一条结构化消息，说明了原因。这就是检测与护栏在工具调用这一层同时生效。

## Prempti 如何工作

Prempti 作为轻量用户空间服务与你的编码代理并行运行。它不需要 root、内核模块或容器。当你的代理发起一次工具调用——写文件、执行 shell 命令、读文件——Prempti 会在它执行**之前**拦截，用 Falco 规则评估，然后给出裁决：

| 裁决 | 会发生什么 |
| --- | --- |
| **Allow** | 工具调用正常进行 |
| **Deny** | 工具调用被阻断，代理被告知原因 |
| **Ask** | 交互式提示你批准或拒绝 |

架构是这样的：

1. Prempti 的 hook 在每次工具调用之前触发
2. 拦截器通过 Unix socket 把事件发送给 Falco
3. Falco 的规则引擎用你的策略评估该事件
4. 命中的规则产生裁决（deny / ask / allow）
5. 拦截器把裁决送回给代理

下图示意一次工具调用的完整判定回路：

{{< figure src="/images/posts/cncf/1487-introducing-prempti-policy-and-visibility-for-ai-coding-agents/01-intercept-loop.svg" caption="工具调用的拦截回路：Prempti 的 hook 在调用执行前触发，事件经 Unix socket 送进 Falco 规则引擎，裁决（Allow/Deny/Ask）再沿原路返回代理；Deny 时还会附带结构化原因，让代理自己能向用户解释。" >}}

Prempti 用 Falco 的插件系统定义了新的事件源（`coding_agent`），字段是为这个语境专门设计的：`tool.name`、`tool.input_command`、`tool.file_path`、`agent.cwd` 等等。如果你写过 Falco 规则，这些策略会立刻让你觉得眼熟。

> 💡 **译注**：为什么选「复用 Falco 规则引擎」而不是另造一套 DSL？因为策略的价值不在表达能力，而在既有资产和运维习惯：团队已经有 Falco 规则库、告警通道、CI 校验和值班流程，把 AI 代理这类新事件源接进同一个引擎，等于让新风险直接继承现有的响应链路。反过来，如果另起一套语法，安全团队就得为同一个威胁模型维护两套规则。

## 两种模式：Monitor 与 Guardrails

**Monitor 模式**会按你的规则评估每一次工具调用并记录结果，但不强制执行任何动作。这是推荐的起点：跑几个会话，看看代理实际触碰了什么，在开启阻断之前先把规则调准。

**Guardrails 模式**（默认）会完整执行裁决——deny 阻断、ask 提示你、allow 放行。

```bash
premptictl mode monitor      # 只观察
premptictl mode guardrails   # 执行裁决
premptictl logs -f           # 实时查看事件
```

## 规则：熟悉的 Falco YAML，新的上下文

下面这条规则阻断把内容直接管道给 shell 解释器的行为，这是提示注入攻击的经典路径：

```yaml
- macro: is_bash
    condition: tool.name = "Bash"

  - macro: is_pipe_to_shell
    condition: >
     tool.input_command contains "| bash"
     or tool.input_command contains "|bash"
     or tool.input_command contains "| sh"
     or tool.input_command contains "|sh"
     or tool.input_command contains "| zsh"
     or tool.input_command contains "|zsh"
     or tool.input_command contains "bash <("
 

  - rule: Deny pipe to shell interpreter
    desc: >
      Blocks Bash commands that pipe network-fetched or generated content directly
      into a shell interpreter. Covers curl|bash, wget|sh, bash <(...), and
      similar patterns used for remote code execution and supply chain attacks.
    condition: is_bash and is_pipe_to_shell
    output: >
      Falco blocked piping content to a shell interpreter (%tool.input_command)
    priority: CRITICAL
    source: coding_agent
    tags: [coding_agent_deny]
```

`output` 字段对 LLM 友好，因此代理会把它作为一条结构化消息收到，并能直接呈现给用户。相关性 ID 让你能跨日志追踪每一个事件。

默认规则集覆盖六个方面：

- **工作目录边界** —— 对会话项目目录之外的文件访问做监控与询问
- **敏感路径** —— 拒绝对 `/etc/`、`~/.ssh/`、`~/.aws/`、云凭据、`.env` 文件等的读写
- **沙箱关闭** —— 检测试图禁用代理自身沙箱配置的行为
- **威胁** —— 凭据访问、破坏性命令、管道到 shell、编码载荷、数据外泄、IMDS 访问、反弹 shell，以及从已知恶意主机安装依赖
- **MCP 与 skill 内容** —— MCP server 配置投毒与 slash command 文件注入
- **持久化向量** —— hook 注入、git hooks、包仓库重定向、AI API base URL 覆盖，以及 API key 泄漏到 env 文件

自定义规则放在 `~/.prempti/rules/user/`，升级时会被保留。

## 坦率说明局限

Prempti 拦截的是代理**声明的**工具调用，而不是这些工具调用产生的系统调用。如果代理写了一个恶意二进制并运行它，Falco 看到的是 `gcc main.c -o main` 和 `./main`，而不是 `./main` 在操作系统层面做了什么。要在 Linux 上获得深度 syscall 级可见性，Falco 的内核插桩（eBPF/kmod）仍然是正确的工具。

Prempti 不是沙箱。把它理解为代理层面的策略层——它是对沙箱和系统加固的补充，而不是替代。

## 上手

从 GitHub 下载最新版本：<https://github.com/falcosecurity/prempti/releases>

完整的技术讲解与架构细节：<https://falco.org/blog/introducing-prempti>

## 参与进来

面向 AI 编码代理的运行时安全是一片新领域。威胁模型还在被定义，合适的默认策略也还在摸索中。如果你试用了 Prempti，我们很想知道你发现了什么：

- 你写过哪些规则？抓到了什么？
- 你需要支持哪些代理或平台？
- 哪些地方的表现不符合预期？

提一个 [issue](https://github.com/falcosecurity/prempti/issues)、发起一次 [discussion](https://github.com/falcosecurity/prempti/discussions)，或者到 [CNCF Slack 的 Falco 频道](https://kubernetes.slack.com/archives/CMWH3EH32)找我们。每一条反馈都会影响这个项目下一步的走向。

*Prempti 基于 Apache License 2.0 发布。目前支持 Linux（x86_64、aarch64）、macOS（Apple Silicon、Intel）与 Windows（x86_64、ARM64）上的 Claude Code。Codex 集成已在计划中。*

---

## 总结

1. **问题定位准，不是「代理会不会干坏事」，而是「你不知道它干了什么」**：代理用你的凭据、你的权限行事，日志层面却只留下聊天文本。把工具调用变成结构化事件，是让这类行为可审计的最小前提。
2. **三种裁决覆盖了真实运维的灰度**：Allow/Deny 是硬的，Ask 留出了人工闸门。默认 Guardrails 而非只有监控，说明作者认为工具调用的风险已经高到需要默认阻断。
3. **Monitor 先行是唯一合理的上线路径**：规则不是一次写对的，尤其像「工作目录边界」这种依赖项目结构的规则，先观察几天再开阻断，可以避免把正常开发流打断。
4. **拦截层级决定了它能看到什么**：工具调用层拿得到 `tool.input_command`、`tool.file_path` 这类语义化字段，比 syscall 层更懂意图，但看不到二进制内部行为；两者是互补关系，不是替代关系。
5. **对平台团队的落点**：把 Prempti 当作开发者自助工具引入，同时用 Falco 既有的告警与审计链路承载它的事件——否则又会多出一个没人看的日志源。
