# 把 Kubernetes 策略执行延伸到 AI 工作负载的运行时安全

> 原文标题：Extending Kubernetes policy enforcement to runtime security for AI workloads
> 原文链接：https://www.cncf.io/blog/2026/10/15/extending-kubernetes-policy-enforcement-to-runtime-security-for-ai-workloads/
> 发布日期：2026-10-15
> 原文作者：Nirmata

---

## 核心要点

- 准入控制只能回答「这份 spec 看起来对吗」，回答不了「这个 pod 运行时真的在按 spec 做事吗」；对非确定性的 AI 工作负载，这个缺口正是事故高发区。
- Nirmata Runtime 用 eBPF + Linux Security Modules（LSM）把策略下沉到内核：BPF-LSM 程序挂在 `bprm_check_security` 与 `file_open`，cgroup 级 eBPF 程序挂在出口路径，per pod 生效。
- 五种行为全在内核同步决策：`exec`、`open`、`network`、`protocol`（按实际在线路上说的应用协议判定，不看端口）、`dns`（只观测不阻断，因为 DNS 阻断的失效模式比它要挡的流量更糟）。
- 策略语言复用 Kyverno 的 CEL 与 `podSelector`/`namespaceSelector`，默认 `monitor` 模式上线，先看 `WouldDeny` 反事实信号，再翻到 `enforce`。
- 「旁侧」与「下方」是关键区别：sidecar、agent、用户态代理都可能被工作负载自身看到、拖住或绕过；内核里的控制在同一个系统调用指令上执行，工作负载没有投票权。
- 报告走 OpenReports 标准对象；无法归因的事件不会被静默丢弃，而是计入 `events_dropped_total{reason="unattributed_kernel_deny"}`。

## 导读

这篇文章来自 Kyverno 的创造者 Nirmata，回答的是一个很具体的工程问题：当 AI agent 的行为在部署时还没完全确定下来，你还能靠什么来约束它？作者的答案是换一个执行位置——不再在 pod 旁边放 sidecar，而是把策略放进内核。文章把「为什么旁侧的控制天然不可信」讲得很清楚，也给出了可运行的 `RuntimePolicy` 示例和一条设计上相当克制的取舍：`dns` 只观测不阻断。如果你在评估 AI 工作负载的运行时安全方案，这里最值得带走的不是工具有哪些功能，而是「准入控制在哪些问题上根本不是正确的抽象」这个判断。

---

Nirmata 创造了 Kyverno，并在 2020 年把它捐给了 CNCF。Kyverno 现在是 CNCF 的毕业项目，被广泛用于执行和自动化配置安全与最佳实践。

然而，准入控制只回答一个问题：这份 spec 看起来对吗？它无法回答 pod 开始运行之后真正重要的那个问题：这个工作负载*正在做*的事，和它的 spec 说它该做的一致吗？对于自主 AI agent 和具备非确定性的 LLM 应用，大多数有意思的事故就发生在这个缺口里。

一个镜像看起来无害的容器，在启动之后拉取第二阶段的 payload。一个没人把网络访问收紧到位的 sidecar，开始和一个没人批准过的目的地通信。一个任何配置策略都没预料到的进程被执行了，因为策略描述的始终是容器的*声明*行为，而不是它的运行时行为。

**应对这个缺口的一种思路是内核级运行时执行：让安全决策在工作负载执行的同时生效。Nirmata Runtime for Kyverno 是这种思路的一个开源实现，它用 eBPF 和 Linux Security Modules（LSM）把策略执行延伸到 Kubernetes 准入控制之外。**

> 💡 **译注**：为什么非要用内核？因为准入控制是「时间点上的一次性判定」——它只看到 apiserver 收到的那份对象，之后 pod 里发生什么它管不着。而 eBPF 之所以适合补这一层，是因为它的钩子（LSM hook、cgroup 挂载点）位于系统调用真正生效的位置，策略判定与操作在同一个调度窗口内完成，不存在「判完之后才执行」的竞争窗口，也不需要在容器镜像里塞任何东西。

## 在工作负载的下方，而不是旁边

设计前提很简单：任何跑在工作负载*旁边*的控制——一个 sidecar、一个 agent、一个用户态代理——都是工作负载自身的失陷能够看到、拖住或者绕开的东西。而跑在它*下方*、在内核里、在与它所拦截的那个系统调用同一条指令上执行的控制，不处于这种位置。工作负载没有投票权。

{{< figure src="/images/posts/cncf/1634-extending-kubernetes-policy-enforcement-to-runtime-security-for-ai-workloads/01-enforcement-position.svg"
    caption="同一个判定放在哪一层，决定了它能不能被绕过：旁侧控制与工作负载共享信任域，失陷后可以被看到、拖住或绕过；内核控制在系统调用生效点同步执行，进程本身没有否决权。" >}}

具体来说，Nirmata Runtime 把 BPF-LSM 程序直接挂到 `bprm_check_security` 和 `file_open` 上，把 cgroup 作用域的 eBPF 程序挂到出口路径上，按 pod 生效。五种行为全部在内核内决定，且与被它们拦截的操作同步：

- **exec** —— 按解析后的内核路径拒绝进程执行
- **open** —— 按解析后的内核路径拒绝文件访问
- **network** —— 按目的地拒绝出口流量
- **protocol** —— 按*线路上实际传输的应用协议*拒绝，与目的地端口无关——一个伪装成 443 端口 HTTPS 的反向 shell，不会因为端口看起来对就蒙混过关
- **dns** —— 观测并上报解析行为，但不阻断，因为 DNS 阻断的失效模式比它所能阻止的流量更糟

被拒绝的 exec 在进程运行之前就返回 `-EPERM`。被拒绝的连接永远建立不起来。在「决策」与「执行」之间不存在任何一个窗口让失陷的工作负载去竞速。

## 复用 Kubernetes 的策略概念来做运行时执行

如果你已经为准入控制写过 Kyverno 策略，那你已经会这里的策略语言：CEL。`RuntimePolicy` 用同样的方式定位工作负载——`podSelector`/`namespaceSelector`——并按行为表达允许/拒绝逻辑，包括可以按刷新间隔从 ConfigMap 或 HTTP 源拉取实时值的表达式。准入与运行时变成一条连续的策略叙事，而不是两个用不同语法、靠口口相传知道该先查哪个的工具硬粘在一起。

每条策略默认以 `monitor` 模式发布。在你把它翻到 `enforce` 之前，先观察它*本会*拒绝什么——包括一个 `WouldDeny` 的反事实信号。没有任何东西会悄悄进入阻断模式。

除了语言之外，Nirmata Runtime 还使用同样的上报 API，即 [OpenReports](http://openreports.io/)，并将加入类似 Kyverno 的细粒度例外机制，以获得无缝的运维体验。

## 对集群里的 AI agent 提供同一套保证

一个编码 agent、一个 MCP server、一个自主的流水线步骤——它们也都是 pod，上面的推理对它们同样适用，不需要特例。但 agent 提出了一个准入控制从来不是为回答它而设计的问题：agent 的行为在部署时并不完全可知，因为它所做的一部分事情是由模型在运行时生成的。你可以审查镜像，但你无法审查 agent 尚未做出的决定。

对于行为动态确定的 AI 工作负载，内核级执行提供了一层额外的控制，它独立于应用层的防护措施运行。这可以补充现有的 AI agent 安全手段，包括网络策略、准入控制和应用层护栏。

如果一个 agent 的运行时失陷了——一次 prompt injection、一个供应链依赖、一次跑到不该去的地方的工具调用——执行边界是无法被争辩、被绕开推理、或者被运行在其内部的东西悄悄关掉的，因为它根本不运行在那个进程*里面*。

具体到 Nirmata Runtime，你可以针对每个 agent 工作负载：

- **限定它允许和哪些模型 provider 与 endpoint 通信** —— dns 与 network 行为会报告或阻断白名单之外的解析与出口，从而捕获一个开始调用无人审查过的 provider 的 agent。
- **限制它可以启动哪些二进制和 MCP server** —— exec 白名单把任意的工具调用封闭到工作负载契约所声明的、agent 可以运行的那一组，不多不少。
- **检测镜像中已经存在的 agent CLI 与 SDK**（那些你并非为 agent 而构建的镜像），以及工作负载读取的模型文件与 MCP 配置，趁它们还没变成未声明的攻击面。

下面这条策略作用在一个只应访问内部 LLM gateway、且绝不应读取自身文件系统上凭据的 agent pod 上，长这样：

```
apiVersion: runtime.nirmata.io/v1alpha1
kind: RuntimePolicy
metadata:
  name: agent-gateway-only
spec:
  mode: enforce
  podSelector:
    matchLabels:
      nirmata.io/agent: "true"
  behaviors:
  - network:
      allow:
        values:
        - llm-gateway.ai-platform.svc.cluster.local
        - kube-dns.kube-system.svc.cluster.local
      deny:
        values:
        - "*"
  - protocol:
      allow:
        values:
        - tls
        - dns
      deny:
        values:
        - "*"
  - open:
      deny:
        values:
        - "/root/.aws/credentials"
        - "/root/.kube/config"
        - "/root/.ssh/id_rsa"
        - "/var/run/secrets/kubernetes.io/serviceaccount/token"
```

`network` 和 `protocol` 都带 `"*"` 哨兵值，所以一个连接必须同时通过两者：用错误协议访问 gateway 的地址会被拒绝，到其他任何地方的 TLS 也会被拒绝。这里的 `open` 不需要哨兵——这四条路径正是失陷后的 agent 会去够的东西，用来横向进入云账号、集群或另一台主机，点名它们就够了。（`open` 需要节点上 BPF-LSM 已启用；`network`/`protocol` 只需要 cgroup v2 和 BPF。）

如果一次 prompt injection 让某个工具调用执行 `cat ~/.aws/credentials`，或者干脆去和另一个 endpoint 通信，内核已经在 agent 自己的进程——或者任何让它失陷的东西——有机会辩解之前就做出了决定。

它的执行方式和其他任何工作负载一样——没有 agent 专用的代理，没有独立的控制面，也不假设 agent 自带的护栏会起作用。完整示例在 [examples/shadow-ai/](http://examples/shadow-ai/)，端到端覆盖了意外的 DNS、AI SDK 检测，以及 MCP server/配置发现。

## 可观测性：说清「为什么被拒」，而不只是「拒了」

运行时安全监控受益于能解释「是哪条策略触发了某个执行决定」的上下文信息，而不是只上报事件计数。

当 Nirmata Runtime 拒绝某个操作时，内核把决策编码在 map 的 key 里，用户态则用编译后的策略对观测到的目标重新求值，从而归因出真正负责的那条策略。如果某个事件无法归因，它不会被静默丢弃——而是被计入并记录为一个缺口 `(events_dropped_total{reason="unattributed_kernel_deny"})`，因为一个看起来和「什么都没发生」一模一样的监控盲区，比一个显式的错误更糟。发现结果以标准 Kubernetes OpenReports 对象落地——不需要专有看板就能看到集群实际在做什么。

不过，原始观测和可读报告是两回事，而 CEL 就是把前者变成后者的东西。在 `monitor` 模式下观测 `exec` 会把一个 pod 运行的*每一个*进程都流式输出——这是必要的，因为你此时还不知道自己在找什么；而作为报告它又是无用的，因为其中大部分是 `sh`、`grep`，以及一个正常容器 argv 的其余部分。`monitorFilter` 是一个针对单次观测的 CEL 谓词，在写入发现结果之前运行，所以噪声根本到不了 Report：

```
apiVersion: runtime.nirmata.io/v1alpha1
kind: RuntimePolicy
metadata:
  name: detect-agent-cli
spec:
  mode: monitor
  podSelector:
    matchLabels:
      app: ai-workload
  behaviors:
  - exec:
      deny:
        values: ["*"]
  monitorFilter:
    expressions:
    - name: exec-events-only
      expression: 'has(event.exec)'
    - name: agent-cli-or-inference-server
      expression: >-
        event.exec.argv.exists(a, a in [
          "claude", "codex", "gemini", "aider", "goose", "opencode", "crush",
          "cursor-agent", "ollama", "litellm", "text-generation-launcher",
        ]) ||
        event.exec.argv.exists(a,
          a.startsWith("@anthropic-ai/") ||
          a.startsWith("@openai/") ||
          a.startsWith("@google/gemini-cli"))
```

第一个表达式是个守卫——没有它，第二个表达式会拿到 `open` 和 `network` 的观测上去求值，而在那些观测里 `event.exec` 并不存在。第二个才是真正的问题：不是「有没有一个二进制运行了」，而是「是否有 agent CLI 或本地推理服务器被调用了」，匹配依据是它被调用时的名字，或者启动器拉取的包名，因为 `npx`、`uvx` 和 `python` 只是解释器——身份在 `argv` 里，不在 exec 路径里。一条策略，不需要 sidecar 事后解析日志，产出的 Report 直接说「一个 agent CLI 出现在了一个并非为 agent 而构建的 pod 上」，而不是「有个进程运行了」。

## 接下来

运行时执行是保障 Kubernetes 与 AI 工作负载安全的更广泛的纵深防御方法中的一个组件。把运行时控制与准入策略、网络安全、应用层防护结合起来，可以帮助组织应对工作负载生命周期不同阶段的安全风险。

Nirmata Runtime 已作为开源项目提供。社区可以查看实现、审阅示例、贡献改进，并通过 [GitHub 仓库](https://github.com/nirmata/runtime) 分享反馈。

喜欢这个项目的话，请给它一个 ⭐ 表示支持，也便于接收更新。

---

## 总结

- **准入控制不是运行时安全的正确抽象。** 它判定的是对象形态，管不了 pod 起来之后的 exec、文件访问和出口流量；AI 工作负载因为行为由模型在运行时生成，这个缺口被放大。
- **执行位置决定可信度。** sidecar 和用户态代理与工作负载同处一个信任域，可能被看到、拖住或绕过；BPF-LSM 钩子在系统调用生效点同步判定，`-EPERM` 在进程运行前返回。
- **`protocol` 行为是容易被忽略的一层。** 按线路上的实际应用协议而不是端口号判定，才能挡住「伪装成 443 HTTPS 的反向 shell」，这是 L3/L4 网络策略做不到的。
- **`dns` 只观测不阻断是刻意取舍。** 原文的理由是「DNS 阻断的失效模式比它要挡的流量更糟」——阻断解析会连带打挂依赖它的正常流量，所以这里只上报。
- **策略语言与准入统一到 CEL。** 复用 Kyverno 的 `podSelector` 与 CEL 表达式，默认 `monitor` + `WouldDeny` 反事实信号上线，避免「静默进入阻断模式」这类事故。
- **可观测性要能回答「为什么」。** 内核在 map key 里编码决策、用户态重新求值归因；无法归因的事件计入 `events_dropped_total`，而不是伪装成「什么都没发生」。
