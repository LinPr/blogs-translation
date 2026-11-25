# kubectl debug 没告诉你的事：静默的证据缺口

> 原文标题：What kubectl debug doesn’t tell you: The silent evidence gap
> 原文链接：https://www.cncf.io/blog/2026/05/18/what-kubectl-debug-doesnt-tell-you-the-silent-evidence-gap/
> 发布日期：2026-05-18
> 原文作者：Shamsher Khan（CNCF Community Member）

---

## 核心要点

- `kubectl debug` 会话是故障现场唯一的直接观察，但会话结束后 Kubernetes API 不保留其终止上下文：退出码、时长、`--target` 目标容器全部丢失。
- 根因是 API 设计而非 bug：`EphemeralContainerStatus` 类型里**没有** `lastState` 和 `restartCount` 字段，而普通容器的 `ContainerStatus` 有。
- 三条命令即可复现：起一个 nginx pod，用 `--target=nginx` 附加 busybox 并 `exit 42`，再读 `ephemeralContainerStatuses`；退出码只在当前 `State.Terminated` 还在时可读，任何后续 pod 变更都会把它覆盖掉。
- 运维代价在交接班：工程师写了「exit 42 = 连接池耗尽」的笔记，下一个人却无法验证会话多长、针对哪个容器、跑了什么——只能从零开始。
- 在受监管环境里这有合规影响：PCI-DSS 10.3、SOC 2 的访问活动要求，仅靠标准 Kubernetes 审计日志无法回答「谁看了哪个容器、看了多久」。
- 现有缓解手段只有三条：应用层写共享卷、用 watch API 在 Terminated 瞬间抓取、把结论送进外部 SIEM；作者建议给 `EphemeralContainerStatus` 加一个最小化的 `lastState`。

## 导读

这篇文章讲的不是一个 bug，而是一个被广泛使用的调试工具与它留下的证据之间的结构性断层。`kubectl debug` 用临时容器（ephemeral container）进入故障 Pod，可一旦会话结束、Pod 状态再发生任何变化，退出码、会话时长、目标容器这些关键线索就从 API 里消失了——因为 `EphemeralContainerStatus` 在设计上就没有 `lastState`。作者用三条命令复现了这个缺口，逐字段对比了两种 status 类型，然后把矛头指向真实的代价：故障交接、责任追溯、以及受监管行业的合规要求。如果你所在的团队把 `kubectl debug` 当成标准排障手段，这篇值得当作流程设计的前提读一遍。

---

### 没有留下任何记录的会话

一次 `kubectl debug` 会话可能包含对故障系统状态的唯一直接观察。然而一旦会话结束，Kubernetes 并不会在它的 API 中保留这次会话的终止上下文。这不是 `kubectl` 的 bug——它直接源自 Kubernetes API 对临时容器的设计。

一旦 Pod 状态发生变化，Kubernetes API 就不再暴露那次调试会话的终止上下文。编码了你发现的退出码、会话持续了多久、你针对的是哪个容器——在后续的 Pod 更新之后，这些都不再被 Kubernetes API 保留。

下面就是它看起来的样子，以及它对事故响应流程意味着什么。

### 用三条命令复现

你不需要什么特殊的集群就能看到这一点。任何 Kubernetes 1.25+ 集群都可以。三条命令即可确认这个缺口。

第 1 步 **—** 部署一个稳定的目标 Pod：

```bash
kubectl run debug-target --image=nginx:alpine -n default
kubectl wait --for=condition=Ready pod/debug-target -n default
```

**第 2 步 — 附加一个调试会话，跑 10 秒，用一个有辨识度的退出码退出：**

```bash
kubectl debug debug-target -n default \
  --image=busybox:1.36 \
  --target=nginx \
  -it -- sh -c "echo 'finding: connection pool exhausted'; sleep 10; exit 42"
```

注意：`--target` 是 `kubectl` CLI 的一个特性，它把调试容器接入目标容器的进程命名空间。目标容器名并不会作为 API 字段存到 Pod 对象上。

**第 3 步 — 退出后立刻检查临时容器状态：**

```bash
kubectl get pod debug-target -n default \
  -o jsonpath='{.status.ephemeralContainerStatuses[*]}' | jq .
```

**你会得到：**

```json
{
  "containerID": "containerd://...",
  "image": "busybox:1.36",
  "name": "debugger-xxxxx",
  "ready": false,
  "state": {
    "terminated": {
      "exitCode": 42,
      "finishedAt": "2026-04-17T16:43:56Z"
    }
  }
}
```

退出码在这里可见——但只在这个 `State.Terminated` 条目还存在的期间。任何其它事件修改了 Pod 的那一刻——另一个容器重启、第二个调试会话被附加、Pod 被重新调度——这份终止上下文就会被替换，先前会话的退出码不再可观测。会话结束后再去查日志：

```bash
kubectl logs debug-target -c debugger-xxxxx -n default

Error from server (NotFound): container "debugger-xxxxx" not found
```

*没有 `lastState` 可以兜底。一旦当前状态改变，终止上下文就无法再通过 Kubernetes API 访问。*

**为什么会这样：API 规范层面的决定**

这不是 bug，也不是缺失的功能——它是一个明确的 API 设计决定。Kubernetes API（v1.32）中的 `EphemeralContainerStatus` 类型不包含 `lastState` 字段：

```
EphemeralContainerStatus:
  containerID    string
  image          string
  name           string
  ready          boolean
  state          ContainerState
  # lastState:   absent by design
  # restartCount: absent by design
```

对比一下普通容器的 `ContainerStatus`：

```
ContainerStatus:
  containerID    string
  image          string
  lastState      ContainerState    ← 保留上一次终止记录
  name           string
  ready          boolean
  restartCount   integer           ← 统计重启次数
  state          ContainerState
```

关键区别在于：`ContainerStatus.lastState` 会保留上一次的终止记录——退出码、起始时间、结束时间、原因——并且能跨重启存活。`EphemeralContainerStatus` 没有对应字段。

下图把两者的字段差异摆在一起看，缺口就在右侧那两行「by design 缺失」的字段上：

{{< figure src="/images/posts/cncf/1485-what-kubectl-debug-doesnt-tell-you-the-silent-evidence-gap/01-status-compare.svg" caption="ContainerStatus 与 EphemeralContainerStatus 的字段对比：普通容器靠 lastState 和 restartCount 把上一次终止记录留在 API 里，临时容器因为「失败不重启」的语义，这两个字段被设计性地排除，于是退出码只能活在当前 state 里。" >}}

引入临时容器是为了在不影响 Pod 生命周期保证的前提下支持调试。它们的设计明确回避了重启语义，这也影响了它们在 Kubernetes API 中状态暴露的方式。Kubernetes 规范把临时容器定义为

「失败后不重启（not restarted on failure）」。

因此，适用于普通容器的重启统计与末次状态保留机制，在设计上就被排除了。参见 [Kubernetes 临时容器文档](https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/) 与 [kubectl debug 参考](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_debug/) 了解上游规范。

> 💡 **译注**：为什么这个设计决定当年是合理的？临时容器的语义是「一次性、不参与调度与重启策略」，它既没有 restartPolicy，也不会被 kubelet 重建。`restartCount` 和 `lastState` 在普通容器里的存在理由是「容器会重启，所以需要记住上一次为什么死」；而临时容器根本不重启，这两个字段在 1.16 alpha 阶段看起来就是无意义的。真正的转折点是 `kubectl debug` 从「alpha 实验特性」变成了「生态里标准的排障入口」——同一个字段缺失，从「无用」变成了「丢掉证据」。

### 实践中到底丢了什么

| 调查信号 | Pod 状态变化后还能看到吗？ |
| --- | --- |
| 退出码 | 仅当当前 `State.Terminated` 仍在时 |
| 会话时长 | 不可获取 |
| 目标容器（`--target`） | 未作为 API 字段记录 |
| 调试容器日志 | 终止后无法访问 |

这些信号只短暂存在，不会跨 Pod 状态迁移保留下来。

退出码约定在 SRE 流程里尤其常见——`exit 42` 代表「连接池耗尽」，`exit 1` 代表「配置文件缺失」。一旦 Pod 状态改变，这些信号就无法再通过 Kubernetes API 观测。

*部分绕过办法：在退出前把发现写入共享卷上的文件，或者在另一个终端里用 `kubectl logs -f` 实时捕获 stdout。注意 `kubectl logs -f` 要求会话正在向 stdout 写、且用户在退出前已经开始捕获——在真实故障中不一定做得到。*

### 对事故响应的影响

看一个真实的交接序列：

1. 值班工程师把 `kubectl debug` 附加到一个状态不佳的 Pod 上
2. 在容器里调查了 12 分钟
3. 定位到问题，用退出码 42 退出
4. 写下事故笔记：「发现连接池耗尽，exit 42」
5. 交接给下一位工程师

下一位工程师想验证：

```bash
# 这次调试会话持续了多久？
kubectl get pod my-pod -o jsonpath='{.status.ephemeralContainerStatuses[*]}' | jq .
# 时长：不可获取

# 他们针对的是哪个容器？
# --target 是 kubectl CLI 的 flag —— 不存储在 API 里

# 我能看到他们执行了什么吗？
kubectl logs my-pod -c debugger-xxxxx
# Error: container not found
```

交接完全依赖第一位工程师的笔记。如果笔记不完整——在故障进行中这很常见——诊断上下文就无法再通过 Kubernetes API 观测。第二位工程师从零开始。

在某些受监管环境中，这带来合规层面的影响。要求操作行为可追溯的框架——比如 PCI-DSS 关于审计日志的 10.3 条，或 SOC 2 的访问活动要求——在临时容器会话这件事上，仅靠 Kubernetes API 没有任何机制能满足该要求。

> 因为 Kubernetes API 不把 `--target` 的容器名或会话时长记录为 API 字段，对于临时容器会话，「谁看了哪个容器、看了多久」这个问题，目前无法仅靠标准 Kubernetes 审计日志回答。

### 今天能做什么

**应用层日志：** 建立团队约定，在退出前把发现写入共享卷或外部系统。做法简单，但在事故压力下需要纪律。

**通过 watch API 实时捕获：** 在 Terminated 迁移的时刻做事件驱动捕获，可以在后续任何 Pod 修改替换掉它之前，把 `State.Terminated` 块保存下来。事件驱动的捕获方式能在临时容器终止状态出现的那一刻保留它，赶在它被后续 Pod 更新替换之前。这需要对 Pod 变更做 watch，并假设在捕获之前没有其它控制器更新该 Pod。

**外部可观测性系统：** 在退出前，于应用层把调试会话的发现发送到外部审计日志或 SIEM。

可参考的实现见 [github.com/opscart/k8s-causal-memory](https://github.com/opscart/k8s-causal-memory)，`scenarios/05-ephemeral-exit/` 下有可复现的场景。下面是一次 10 秒会话、退出码 42 时捕获到的记录：

```
container_name:     debugger-1776446626
target_container:   nginx
exit_code:          42
exit_class:         ERROR
duration_seconds:   10.0
node_name:          opscart-m02
```

凡是 Pod 状态变化后 Kubernetes API 不再暴露的东西——在退出的那一刻全部被保留了下来。

### 这值得提一个 KEP 吗？

这引出了 Kubernetes 的一个潜在改进方向。一个选项是为临时容器引入最小化的终止历史——类似 `ContainerStatus` 里的 `lastState`。可以把 `lastState` 字段加到 `EphemeralContainerStatus` 上，破坏性变更极小，因为临时容器从不重启。它只需要存储最近一次的终止记录。

临时容器以 alpha 形态引入（Kubernetes v1.16）时，排除 `lastState` 的设计决定是合理的。但随着 `kubectl debug` 在整个生态里成为标准的事故响应工具，缺少终止记录已经带来了真实的运维后果。

当临时容器成为标准调试机制，连最小化的终止历史都不存在，就引出了关于 Kubernetes 自身可观测性与可审计性的更广泛问题。

这类提案天然的归属方会是 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node)——它负责 kubelet 与容器生命周期——或者 [SIG Instrumentation](https://github.com/kubernetes/community/tree/master/sig-instrumentation)——它负责可观测性原语。

**复现该场景：** [github.com/opscart/k8s-causal-memory/scenarios/05-ephemeral-exit](https://github.com/opscart/k8s-causal-memory/tree/main/scenarios/05-ephemeral-exit)

---

## 总结

1. **缺的不是日志，是状态字段**：`kubectl logs` 在容器终止后必然 404，真正的问题是 `EphemeralContainerStatus` 里没有 `lastState`，所以连「上一次退出码是多少」都无从谈起。修流程之前先认清这一点，才不会把时间花在找日志插件上。
2. **退出码只是短期可见的缓存**：`State.Terminated` 是一个会被覆盖的当前态，不是历史记录。任何并发事件（另一个容器重启、第二次 debug、重新调度）都会让它消失，所以「先记下来再走」不是好习惯而是必需动作。
3. **`--target` 从未进入 API**：它只是 CLI 侧的命名空间加入动作，Pod 对象上根本没有这个字段。这意味着事后审计无法区分「进了 nginx 容器」和「进了 sidecar」，责任界定天然模糊。
4. **合规缺口是真实的**：PCI-DSS 10.3 与 SOC 2 的访问活动要求，在临时容器会话上没有 API 层面的落脚点，只能靠外部 SIEM 或应用层上报补足。
5. **短期靠约定，长期靠 KEP**：watch API 抓 Terminated 瞬间是可工程化的折中方案；彻底解决需要给 `EphemeralContainerStatus` 加 `lastState`，归属方是 SIG Node 或 SIG Instrumentation。
