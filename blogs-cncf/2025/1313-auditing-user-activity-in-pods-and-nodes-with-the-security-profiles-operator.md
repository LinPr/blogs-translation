# 用 Security-Profiles-Operator 审计 Pod 与节点上的用户活动

> 原文标题：Auditing user activity in pods and nodes with the Security-Profiles-Operator
> 原文链接：https://www.cncf.io/blog/2025/10/07/auditing-user-activity-in-pods-and-nodes-with-the-security-profiles-operator/
> 发布日期：2025-10-07

---

## 核心要点

- Kubernetes 原生 audit 日志只覆盖控制面，看不到 `kubectl exec` 之后**容器内部**执行了什么，这构成了一个真实的安全与合规盲区。
- Security-Profiles-Operator（SPO）新增的 JSON 审计日志能力，把 seccomp 配成「只记录不拦截」，让进程创建事件（`execve`、`clone`）落到节点级日志里，再富化成 JSON Lines。
- 关键设计是用 **mutating webhook** 把 API Server 的 **request UID** 注入 exec 会话环境变量，从而与 apiserver audit log 的 annotations 字段对齐，做到「谁在什么时候做了什么」可追溯。
- 每条日志包含时间戳、可执行文件名、命令行参数、用户/组 ID 与 syscall，客户端无法伪造。
- 启用路径为五步：装 cert-manager 与 SPO → 配置日志落盘位置 → 打开 JSON Enricher 与过滤规则 → 建 SeccompProfile → 用 ProfileBinding 绑定到目标 namespace。
- 性能上只记录进程创建并异步处理，作为补充数据源还会用到 eBPF；特权容器场景需要 CRI-O 1.33+ 并加 `--privileged-seccomp-profile` 参数。

## 导读

Kubernetes 的 audit log 有个众所周知的盲区：它能告诉你「有人发起了 exec 会话」，却完全不知道会话里敲了什么命令。这篇文章介绍 Security-Profiles-Operator 补上这一块的做法——把 seccomp 从「拦截」切换成「审计」，配合主机 audit 日志、`/proc` 与 eBPF 富化，输出结构化的 JSON 日志。文章不只讲原理，还给出一条可执行的启用路径（cert-manager、SPO、JSON Enricher、SeccompProfile、ProfileBinding），并主动交代了两个容易踩的坑：特权调试容器需要 CRI-O 新版支持，以及大规模 syscall 日志对性能的影响。对需要做事故复盘或满足合规审计的团队，这是一份能直接照着落地的说明。

---

[Kubernetes 原生 audit 日志](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)对于跟踪控制面活动必不可少，但它们无法记录 `kubectl` 调试会话期间容器*内部*或主机节点上发生的事情。这造成了一个安全与合规缺口：Pod 内或节点上的恶意或未授权操作不会被记录。缺少这种可见性，就既无法完整理解用户行为，也无法开展事故调查，更无法满足监管合规要求。**Security-Profiles-Operator（SPO）** 新增的审计日志特性正是为此而设：它在节点级别实现细粒度、服务端的用户活动记录。

设想这样一个场景：一个工程团队负责维护处理金融交易的应用程序。应用部署在 Kubernetes 上，多个容器（位于 Pod 中）承载不同的工作负载。当客户报出一个 bug 时，一名工程师通过 **kubectl exec** 获得了访问 Pod 的权限来排查问题（也可能是 kubectl debug node）。然而在会话过程中，他误删或误改了某个关键配置文件。应用随之故障，造成财务损失与业务中断。

在事后审计中，安全团队可以从 Kubernetes 控制面日志看到这名工程师发起过一次 kubectl exec 会话，但日志无法揭示容器内*到底*运行了什么命令。这是一个运维黑盒：文件可能是工程师误删的，也可能是恶意人员盗用其凭据故意造成的。由于客户端日志很容易被篡改或伪造，它并不是可靠的方案。SPO 的审计日志特性就在这里发挥作用——它提供容器内操作的、不可篡改的关键记录，补上了这道安全缺口。

其他场景还包括跟踪容器自身发起的 syscall，以及容器镜像在 Kubernetes 上部署时调用过的进程/可执行文件。

### **SPO 的审计日志特性如何工作**

[Security-Profiles-Operator（SPO）](https://github.com/kubernetes-sigs/security-profiles-operator)提供了一个新的 [JSON 审计日志特性](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/installation-usage.md#audit-json-log-enricher)，可以生成详细、结构化的用户活动日志。与 Kubernetes 记录自身 API Server 审计日志的方式类似，该特性以 JSON Lines 格式生成日志，便于解析和分析。这一过程提供了强大的服务端方案，能够细粒度地记录用户活动，有效填补节点级别的安全缺口。

SPO 让 seccomp profile 的分发到 Kubernetes 节点变得更容易。这里的主要信息来源，来自把 seccomp profile 配置为记录（而非限制）进程创建后产生的审计日志。当审计方同时配置了 Kubernetes 控制面审计与 SPO 审计日志后，**json-audit-log enricher** 容器会在 SPO DaemonSet 中启动。该容器监听主机审计日志（`/var/log/audit/audit.log`）中的条目。对每一条日志，它从 `/proc/<pid>` 获取命令行/环境信息，并可选地从 eBPF 获取补充信息。然后按你的配置过滤日志，并把输出发送到文件或标准输出。

下图示意这条采集链路：

{{< figure src="/images/posts/cncf/1313-auditing-user-activity-in-pods-and-nodes-with-the-security-profiles-operator/01-audit-pipeline.svg"
    caption="SPO 节点级审计链路：seccomp profile 把进程创建记为 SCMP_AUDIT 事件而非拒绝，enricher 尾随主机 audit.log 并用 /proc 与 eBPF 富化后输出 JSON Lines。" >}}

默认情况下，**kubectl exec** 不会把用户认证（user）细节传入容器上的 exec 会话，这使得审计针对具体用户的操作变得困难。SPO 中的审计日志器用 **mutating webhook** 解决了这个问题：它把 Kubernetes API Server 的 **request UID** 作为环境变量注入会话。每一次发往 API Server 的请求——包括启动新 exec 会话的请求——都带有 request UID。该 ID 随后会被 SPO 的审计日志 enricher 记录下来，可用于与 API Server 的审计日志（[annotations](https://kubernetes.io/docs/reference/config-api/apiserver-audit.v1/#audit-k8s-io-v1-Event)）做关联，从而形成完整的「谁做了什么」链条。

这条关联路径是本特性的核心：

{{< figure src="/images/posts/cncf/1313-auditing-user-activity-in-pods-and-nodes-with-the-security-profiles-operator/02-uid-correlation.svg"
    caption="request UID 是两侧日志的连接键：webhook 把它注入 exec 会话环境，enricher 写入每条容器内事件，apiserver audit log 在 annotations 里记录同一个 UID。" >}}

该特性通过一组过滤规则引入了[**高级日志过滤**](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/installation-usage.md#filtering-logs)。这些规则定义在 SPOD 资源上，让用户可以控制哪些日志条目被输出（"Metadata"）、哪些被丢弃（"None"）。规则按其 **priority** 升序求值，第一条匹配的规则决定动作。当日志条目包含规则中指定的全部 **matchKeys** 时即为匹配；如果还提供了 **matchValues**，则至少有一个值需要匹配。这套机制提供细粒度控制，确保只记录相关的安全事件；如果没有规则匹配，则应用默认的记录行为。在审计用户操作时，过滤器会被配置为只记录包含目标 UID 的那些条目。

每条日志行包含事件的关键信息：时间戳、可执行文件名称、命令行参数、用户与组 ID，以及系统调用（syscall）。这种细粒度记录尤其适合以下场景：

- 观察用户和自动化进程在 Pod 内做了什么。
- 跟踪有人何时使用 `kubectl exec` 这类命令在容器内运行命令或脚本。
- 监控调试容器（debug container）中的活动——用户可能会在其中运行各种工具。

### **如何启用**

要用 SPO 开启这项审计，首先安装 **cert-manager**（在部分环境中可选）以及 **SPO** 本身。接着配置 operator，把日志存到主机本地、外部卷，或输出到标准输出。然后启用 **JSON Enricher** 并指定一组过滤器，只记录用户活动。最后创建一个 **SeccompProfile** 来记录特定的 syscall（如 `execve` 和 `clone`），再用一个 **ProfileBinding** 自动把这个 profile 应用到目标 namespace 中的 Pod 上。

详细步骤见[用户指南](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/doc/audit-logging-guide.md)和[文档](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/installation-usage.md)。

> 💡 **译注**：这里的关键思路是「把限制器反过来用」。seccomp 的常规用法是 `SCMP_ACT_ERRNO` 之类，直接拒绝危险 syscall；而审计模式用 `SCMP_ACT_LOG`，让内核照常放行但把每次调用写进 audit 子系统。这样既不会因为策略写错而搞挂业务（审计比拦截安全得多，可以放心先观察再收紧），又能拿到「容器里到底跑了什么」的一手证据。代价是日志量大，所以配套必须要有过滤规则——这也是为什么文章花了一整段讲 matchKeys/priority。

### **使用特权容器时的注意事项**

当使用 **kubectl debug** 进行节点调试时，为了访问主机文件系统，可能会创建一个特权 Pod；这会因为容器运行时不同而引入行为差异。对于 **CRI-O** 运行时，需要一项特定功能才能把 seccomp profile 应用到特权容器上。

从 CRI-O 1.33 及更新版本开始，引入了「[允许特权容器使用 seccomp profile](https://github.com/cri-o/cri-o/pull/9190)」的功能。这让你可以把前面创建的 seccomp profile 应用到 CRI-O 配置中。关键在于通过一个额外参数，让 CRI-O 运行时使用该 profile。

为此，你必须在 CRI-O 运行时配置中加入 **`--privileged-seccomp-profile`** 参数。这一步确保即便是在特权调试 Pod 上，也依然受 seccomp profile 的记录约束，从而保持审计覆盖的完整性。

### **性能考量**

必须正视用 seccomp profile 做大规模日志记录带来的性能影响。SPO 的设计目标是尽量降低这种影响：它主要只记录进程创建，并异步处理这些事件。这个做法有助于避免日志记录成为节点上的瓶颈。

该特性把 eBPF 作为补充数据源。虽然 eBPF 理论上可以作为这类日志记录的主要数据源，但该能力目前在 operator 中还不是可配置特性。对大多数场景而言，默认的「异步 + 聚焦进程创建」的记录方式，在安全可见性与集群性能之间提供了很好的平衡。

### **结语**

借助 **Security-Profiles-Operator**，你可以突破标准 Kubernetes audit 日志的局限，完整掌握 Pod 内与主机节点上的用户操作。对于任何需要对容器化环境做全面安全监控、威胁检测与合规的组织，这都是一个强大且必要的工具。

---

## 总结

- **盲区的本质**：原生 audit 日志停在 API 层，`kubectl exec` 之后容器里的行为完全没有记录，而客户端日志又不可信——所以补这块只能靠服务端、靠内核。
- **技术路径是 seccomp 审计模式**：`SCMP_ACT_LOG` 让 syscall 照常执行但写入主机 audit 日志，配合 `/proc/<pid>` 与 eBPF 富化，最终产出 JSON Lines。
- **request UID 是关联的关键**：没有它，节点日志和 apiserver audit log 是两条无法对齐的时间线；有了它，一次 exec 会话的「发起者」和「执行内容」才能接上。
- **过滤规则不是可选项**：审计模式只为记录不为拦截，日志量天然很大，必须靠 SPOD 上的 matchKeys/priority 过滤把噪声裁掉，否则会拖累节点。
- **两个容易踩的坑**：特权调试容器在 CRI-O 上要 1.33+ 并显式加 `--privileged-seccomp-profile`；否则你以为覆盖到了节点调试场景，实际没有。
- 一句话：这是一条「先观测、后收紧」的安全路径——先用审计模式看清容器里发生了什么，再决定哪些 syscall 该真正拦住。
