# 在 Kubernetes 上运行 OpenShell：平台工程师指南

> 原文标题：OpenShell on Kubernetes: A guide for platform engineers
> 原文链接：https://www.cncf.io/blog/2026/11/11/openshell-on-kubernetes-a-guide-for-platform-engineers/
> 发布日期：2026-11-11

---

## 核心要点

- OpenShell 由 NVIDIA 发起、2026 年 9 月进入 CNCF Sandbox；它**不自带调度器**，Kubernetes 后端直接用 SIG Apps 的 Agent Sandbox（`agents.x-k8s.io` 的 Sandbox 资源），每个 agent 落地成 Pod、Service、PVC、Secret 和 NetworkPolicy。
- 管控只有四类，全部写在 YAML 里：文件系统（Landlock 限定读写路径）、进程（非 root、无 capability、seccomp）、网络（**默认拒绝出站**，可按二进制 / host / port / HTTP method 放行）、凭据（agent 只见占位符，supervisor 只在白名单端点替换成真实 key）。
- 官方 demo 用 2 节点 kind 集群跑通全流程：Kubernetes 1.35 + Cilium 1.20 + Agent Sandbox v1.0.5 + OpenShell 0.1.3 + Kyverno 1.18.2，从创建到删除共 10 个可验证步骤。
- 当前沙箱**只能通过 Gateway API 创建**，不能直接创建 Kubernetes 对象；OpenShellSandbox CRD 与 operator 仍停留在 issue `openshell#1719`。
- 与同为 CNCF Sandbox 的 Agent Substrate 分工清晰：OpenShell 回答「这个 agent 允许做什么」（每请求策略、对象对 Kubernetes 可见），Substrate 回答「如何便宜地跑几千个大多空闲的 agent」（actor + 快照 + gVisor）。
- Kyverno 在准入阶段补上 7 条 CEL 策略（6 个 ValidatingPolicy + 1 个 MutatingPolicy），覆盖镜像必须钉 sha256、CPU 上限 4 核 / 内存 8Gi、禁止 `envFrom` 注入 Secret 等 RBAC 管不了的问题。

## 导读

AI agent 不只是调 API：它跑 shell、装包、读文件、开网络连接，而它读到的文本往往是一分钟前刚从互联网上抓下来的。所以每个 agent 本质上都是**带着真凭据运行的不受信代码**。OpenShell 的解法不是把 agent 关进更硬的笼子，而是在笼子外面放一个可信的 supervisor，由它决定 agent 能碰到什么。这篇文章按「创建 → 运行 → 更新 → 停止/删除」的顺序拆开这条控制链，再把它和另一个 CNCF 沙箱项目 Agent Substrate 逐项对比，最后说明平台团队还需要用 RBAC 和 Kyverno 补上哪些 OpenShell 主动不管的部分。

---

## OpenShell 是什么

AI agent 不只是调用 API。它们会跑 shell、安装软件包、读文件、建立网络连接。而它们据以行动的内容，常常是一分钟前刚从互联网上抓下来的文本。所以每个 agent 都是持有真实凭据的不受信代码。

[OpenShell](https://github.com/NVIDIA/OpenShell) 由 NVIDIA 发起，现已是 [CNCF Sandbox 项目](https://www.cncf.io/projects/openshell/)，它的定位就是安全地运行这类 agent 的运行时。OpenShell 把每个 agent 跑在沙箱里，沙箱之外有一个**可信的 supervisor** 决定 agent 能触达什么。你在 YAML 里声明四类管控：

- **文件系统（Filesystem）**：Landlock 限定 agent 可读写的路径。在 demo 里，`/usr`、`/etc` 和另外几个路径是只读的，只有 `/sandbox`、`/tmp` 和 `/dev/null` 可写。
- **进程（Process）**：在 agent 启动前，沙箱运行时把它降到一个非 root 用户，不给任何 capability，并施加 seccomp。
- **网络（Network）**：出站流量默认拒绝。规则可以按二进制、host、port 和 HTTP method 放行。
- **凭据（Credentials）**：agent 每个 API key 只能看到一个占位符。supervisor 负责换成真实 key，而且只对 provider 允许的端点换。

对 Kubernetes 管理员来说，关键点是 OpenShell **不自带调度器**。它的 Kubernetes 后端使用 [Agent Sandbox](https://agent-sandbox.sigs.k8s.io/)，也就是 SIG Apps 提供的 `agents.x-k8s.io` Sandbox 资源。agent 最终表现为 Pod、Service、PVC、Secret 和 NetworkPolicy——这些你已经会跑了。OpenShell 补的是 Kubernetes 看不见的那部分：哪个 agent 在调用、是哪个二进制发出的请求、以及某个 POST 是否允许离开集群。

一条 NetworkPolicy 能说「这个 Pod 可以访问 443 端口的 api.github.com」，它没法说「`curl` 可以读 issue，但不能创建 issue」。OpenShell 可以，而且它能在**不重启**的情况下修改运行中沙箱的这条规则。

## 一个沙箱如何被创建与运行

在 Kubernetes 上，OpenShell 的 gateway 拥有每一个沙箱，Agent Sandbox 把每个沙箱变成 Pod。[nirmata/demo-openshell](https://github.com/nirmata/demo-openshell) 仓库在一个 2 节点 kind 集群上跑通了整个流程，环境是 Kubernetes 1.35、Cilium 1.20、Agent Sandbox v1.0.5、OpenShell 0.1.3 和 Kyverno 1.18.2。仓库里的 `openshell-sandbox-lifecycle.md` 文件逐步描述了每个阶段。

**注意 1：** 目前 OpenShell 沙箱只能通过调用 Gateway API 创建，不能通过 Kubernetes API 创建。社区有一个未关闭的 issue（[openshell#1719](https://github.com/NVIDIA/OpenShell/issues/1719)），要求提供 Kubernetes 的 OpenShellSandbox CRD 和一个 operator。

**注意 2：** 每个 agent 一个 Supervisor Pod 提供了很强的隔离，但在大规模环境下扩展性可能不佳。路线图里包含更灵活的部署方式（见 [RFC 0018](https://github.com/NVIDIA/OpenShell/pull/4377)）。

## OpenShell on Kubernetes · 控制路径与数据路径

gateway 创建 Kubernetes 对象，Agent Sandbox 创建 agent Pod。agent Pod 自身没有出站网络访问能力；supervisor 打开通向它的唯一一条连接，agent 发出的每个请求都要沿这条连接回来做策略检查。Kyverno 在准入阶段检查这些 Kubernetes 对象。

{{< figure src="/images/posts/cncf/1664-openshell-on-kubernetes-a-guide-for-platform-engineers/01-control-path.svg"
    caption="控制路径：客户端不碰 Kubernetes API，请求全部经 gateway 落到对象上；NetworkPolicy 与处于 suspended 状态的 Sandbox 先落地，workload Pod 被调度门挡住，直到 supervisor 就位。" >}}

1. **准备集群。** 装一个同时能执行 ingress 和 egress NetworkPolicy 的 CNI——demo 用 Cilium 替换了 kindnet。然后安装 Agent Sandbox 控制器和 CRD，再装 OpenShell gateway 的 Helm chart。
2. **创建沙箱。** `openshell sandbox create --workspace demo --name policy-demo --from nicolaka/netshoot@sha256:… --no-auto-providers` 通过 mTLS 把请求发给 gateway。客户端从不直接与 Kubernetes API 对话。workspace（这里是 `demo`）把沙箱、策略和日志归到一组。
3. **gateway 校验并记录请求。** 它认证调用方，解析镜像、策略、provider 和资源，拒绝不安全的设置，然后在 `Provisioning` 阶段写入一条沙箱记录。**这条记录才是事实来源，而不是 Pod。**
4. **网络策略先行。** Kubernetes driver 在该 namespace 中创建两条 NetworkPolicy（若已存在则检查它们）。一条覆盖 workload Pod：完全禁止出站，入站只接受来自 supervisor 的 TCP 5500。另一条覆盖 supervisor Pod。**只有做完这些**，driver 才会以 suspended 状态创建 Sandbox 资源。
5. **Agent Sandbox 创建工作负载。** 控制器创建 workload Pod 和给 `/sandbox` 用的 PVC，并用一个 scheduling gate 把 Pod 按住。
6. **OpenShell 复查通过准入的 Pod。** 准入之后 driver 会把 Pod 读回来，检查非 root 的 UID 和 GID、没有新增 capability、`RuntimeDefault` seccomp、没有使用 host namespace、没有 ServiceAccount token、标签和卷符合预期。如果某个准入 webhook 改动了其中任何一项，创建就失败。
7. **创建 supervisor。** driver 创建一个 supervisor Pod、一个指向 workload Pod 5500 端口的 Service、供该沙箱使用的 TLS 与 bootstrap Secret，以及一个给 supervisor 用的短期 token。**workload 永远拿不到 gateway 凭据。** 之后调度门解除。
8. **supervisor 建立连接。** supervisor 用一个绑定到 namespace、Sandbox UID、自身 Pod UID 和 runtime generation 的身份向 gateway 认证。它取回策略，然后通过 Service 连接 workload。在 workload 内部，沙箱运行时施加文件系统、进程、socket 和 DNS 管控。**在这些管控确认生效之前，agent 的命令不会启动。**
9. **运行与更新。** agent 的每个出站请求都先到 supervisor，由 supervisor 在打开上游连接之前检查目标、端口、发起调用的二进制和 HTTP 请求。exec、SSH、日志和文件同步同样经过 supervisor。`openshell policy update` 加载新版本的策略并等待沙箱确认，**无需重启**。在 demo 里，`curl` 起初被阻断；更新之后它可以读 api.github.com，但对 `/issues` 的 POST 返回 `policy_denied`。`openshell logs policy-demo --source sandbox` 会显示每个被放行和被拒绝的请求。
10. **停止、启动与删除。** 停止会挂起 Sandbox 并移除 workload Pod，但保留 PVC。启动会生成新的 runtime generation 并重新跑一遍 Pod 检查。删除会移除 Sandbox，并由 owner reference 清理它的 Pod、Service、Secret 和 PVC；那两条 namespace 级 NetworkPolicy 会保留下来。如果创建到一半失败，driver 会回滚。

OpenShell 只检查它维持安全所必需的 Pod 设置。至于跑哪些镜像、沙箱能长多大、能拿到哪些凭据、谁能改 OpenShell 的 RBAC，都留给平台团队决定。

刚才那 10 步在数据面上是一条闭合环路：agent 的进程活在 Pod 里，但它发出的每一个出站请求都得沿唯一那条连接回到 supervisor，由 supervisor 完成策略判定后才决定是否打开上游连接。

{{< figure src="/images/posts/cncf/1664-openshell-on-kubernetes-a-guide-for-platform-engineers/02-request-path.svg"
    caption="数据路径：agent Pod 没有自己的出站通路，所有请求在 supervisor 处汇聚并接受检查；被拒绝时返回 policy_denied 与机器可读的原因，让 agent 改请求而不是反复撞墙。" >}}

> 💡 **译注**：为什么非要在沙箱外面再放一个 supervisor，而不是把策略交给 NetworkPolicy 或容器本身？因为 NetworkPolicy 的作用点是「Pod 之间的 L3/L4 连接」，它无法区分同一个 Pod 里 `curl` 和 `python` 谁发的包，也看不到 HTTP method。而 agent 的行为特征是「在一个容器里跑任意代码」，所以唯一能同时看到**调用者身份、发起调用的二进制、以及应用层语义**的位置，只能是容器外面那个被强制代理所有出站流量的进程。这也是 OpenShell 把「凭据占位符」放在 supervisor 里做替换的原因：真实的 key 从来没进过沙箱，即使 agent 被提示注入攻陷，能泄露的也只有占位符。

## OpenShell 与 Agent Substrate 对比

[Agent Substrate](https://github.com/agent-substrate/substrate) 是另一个为 agent 提供沙箱化执行环境的 CNCF 项目。两个项目都在 2026 年 9 月申请并获准进入 CNCF Sandbox（[#522](https://github.com/cncf/sandbox/issues/522) 和 [#523](https://github.com/cncf/sandbox/issues/523#issuecomment-5866116052)）。二者都在 Kubernetes 上为每个 agent 跑独立沙箱，但构建方式不同。OpenShell 使用 SIG Apps 的 [Agent Sandbox](https://agent-sandbox.sigs.k8s.io/) 项目；Substrate 有自己的调度器、控制器和沙箱运行时。

Lin Sun 的 CNCF 文章 [Why sandboxing your agent is not enough](https://www.cncf.io/blog/2026/07/07/why-sandboxing-your-agent-is-not-enough/) 为 Substrate 立论：「给你的 agent 加沙箱是必要的，但并不充分。」Agent Sandbox 关注的是安全地运行 agent；Substrate 关注的是安全且便宜地大规模运行 agent——通过挂起空闲 agent，而不是给每个 agent 一个 Pod。

Agent Substrate 并不打算被直接使用，它需要一个编排层，比如 [Agent Executor](https://github.com/google/ax)、Kagent，或者未来可能的 OpenShell（详见下文）。

|  | OpenShell | Agent Substrate |
| --- | --- | --- |
| 出身 | NVIDIA | Google |
| CNCF Sandbox | 2026 年 9 月 26 日投票通过 | 2026 年 9 月 28 日投票通过 |
| 主要解决的问题 | 这个 agent 允许做什么？ | 如何便宜地跑几千个大多空闲的 agent？ |
| 工作单元 | 每个 agent 一个沙箱：一个 Sandbox、一个 workload Pod、一个 supervisor Pod | 一个 actor：一个身份加一份快照。活跃时它在共享 worker Pod 内的独立沙箱里运行。worker 被设计成可承载多个 actor（`--max-actors` 默认 1000），但自动扩缩 demo 注明当前每个 worker 只持有一个 actor |
| Kubernetes 构件 | Agent Sandbox。gateway 创建 `agents.x-k8s.io` Sandbox 资源，由 Agent Sandbox 控制器 reconcile | 自有的 WorkerPool CRD（`ate.dev`），由 `atecontroller` 转成 worker Pod 的 Deployment。不使用 Agent Sandbox |
| 路由 | 经 gateway 和沙箱的 supervisor | 通过 `ate-target-actor` 头。router 在需要时恢复 actor，再由 atunnel 把请求送进它的沙箱。actor 没有 Pod IP |
| 凭据 | supervisor 在 provider 允许的端点上把占位符替换成真实 key | egress gateway 把 `ate-secret://` 占位符头替换成真实凭据。actor 和快照从不持有 Secret |
| 身份 | supervisor 身份绑定 namespace、Sandbox UID、Pod UID 和 runtime generation | 每个 actor 一份 SPIFFE X.509 证书，有效期 1 小时，组件之间全部 mTLS。基于 OpenFGA 的访问策略仍在推进 |
| 状态 | 一块 `/sandbox` PVC，可跨停止/启动存活 | 对象存储中的内存和文件系统快照。挂起与恢复耗时不到 1 秒，目标是 p95 100 ms |
| 自动扩缩 | gateway 用 HPA（多副本需要外部 PostgreSQL），加上节点自动扩缩器。Sandbox 没有 `/scale` 子资源，所以 HPA、KEDA 和 VPA 都无法以沙箱为目标。每来一个新 agent 就是一次 gateway API 调用 | WorkerPool 有 `/scale` 子资源，HPA 可按池的满载程度扩缩 worker（demo 只在 kind 上跑），再加节点自动扩缩器。池满时请求排队等待 |
| 成熟度 | v0.1.x | Pre-1.0 |

有三个领域对 Kubernetes 集群管理员最重要：

1. **策略能细到什么程度。** OpenShell 在为单个沙箱服务的 supervisor 上检查每个请求，因此可以允许 `curl` 读 GitHub issue、阻止 `curl` 创建 issue。Substrate 在共享的 egress gateway 上按 actor 和目的 host 检查流量。社区正在推进原生支持 OpenFGA 策略并允许外部策略。
2. **Kubernetes 能看见什么。** 每个 OpenShell 沙箱都是一组 Kubernetes 对象，所以 RBAC、Kyverno、审计日志和 `kubectl` 都能对它生效。Substrate 把 actor、模板和 egress 策略放在自己的 API 里，底层是 PostgreSQL，因此 Kubernetes API server 不在请求路径上。准入控制能看到 Substrate 的 worker 池，但看不到 agent 或它们的 egress 策略。
3. **隔离强度。** Substrate 要求每个 actor 都跑在 gVisor 或 Cloud Hypervisor 沙箱里，普通容器不被支持——这正是它能做快照的前提。OpenShell 跑标准容器加 Landlock 和 seccomp，你也可以为不受信的 agent 强制要求更强的 RuntimeClass。

扩缩方式也由此而来。用 OpenShell 时，由你的应用决定跑多少沙箱，并在创建时确定每个沙箱的规格，就像 demo 用 Kyverno 设置默认值和上限那样。用 Substrate 时，HPA 扩缩 worker 池，agent 数量与 Pod 数量解耦。

目前的选择取决于你的负载。如果你有大量突发、大部分时间空闲的 agent（比如每个用户一个助手），并且最在意单 agent 成本，那就看 Substrate。如果你的 agent 持有真实凭据、要访问生产系统，并且你需要按请求的控制和对 Kubernetes 对象的策略，那就看 OpenShell。

很多大型企业最终大概率两者都要用，未来也许可以两者一起用。OpenShell 的 [RFC 0012](https://github.com/NVIDIA/OpenShell/pull/2048)（2026 年 9 月 10 日合并）把隔离做成可插拔的**隔离后端**，与执行策略的 supervisor 解耦。团队已经提议实现一个 Substrate 后端（[NVIDIA/OpenShell#3362](https://github.com/NVIDIA/OpenShell/issues/3362)）。那样 OpenShell 保留策略、凭据和审计控制，Substrate 补上 gVisor 隔离以及保留内存的挂起/恢复。

其中一个阻塞点已经解决。[#3366](https://github.com/NVIDIA/OpenShell/pull/3366)（9 月 21 日合并）意味着共享契约不再强制要求 Landlock 或 seccomp 的证据，gVisor 后端可以提供自己的证据。还有两件事没定：一是为运行在独立进程中的后端提供带版本的传输协议，二是保留内存的生命周期操作。截至 10 月 11 日该 issue 仍未关闭。有位贡献者点了 +1 并询问维护者是否会接受，但目前还没有维护者回复。

如果被接受，你就能同时拿到 OpenShell 的按请求策略和 Substrate 的密度。在那之前，对管理员而言差别在于**策略在哪里执行**。用 OpenShell，Kyverno 检查沙箱本身；用 Substrate，Kyverno 检查 worker 池，而每个 agent 的策略配置在 Substrate 自己的 API 里。

## Kyverno 补了什么

Kubernetes 的设置决定了沙箱 Pod 的镜像、权限、资源、凭据和网络规则。OpenShell 自己检查其中一部分（见上文第 6 步），剩下的靠 RBAC 和 Kyverno（或其他 Kubernetes 策略引擎）补上。

先从 RBAC 开始。如果只有 gateway 的 ServiceAccount 和 Agent Sandbox 控制器能创建 Sandbox 资源，其他用户就绕不过 gateway——当然 cluster-admin 仍然可以。RBAC 决定谁能对哪类资源执行什么动词；它不看请求内容，也不能补默认值。所以这些问题依然存在：

- agent 可以跑哪些镜像？
- 一个沙箱最大能有多大？
- agent 能直接拿到裸的 API key 吗？
- 有人能往 OpenShell 的 Role 里加通配符权限，或者把 workload 的 NetworkPolicy 打开吗？

Kyverno 在准入阶段检查这些，对所有向沙箱 namespace 发请求的用户和 ServiceAccount 生效，包括 cluster-admin 和 gateway 自己。demo 的 `kyverno-demo.sh` 跑六项 RBAC 做不到的检查，然后通过 OpenShell 创建一个能通过全部检查的沙箱：

| 管控项 | 尝试的操作 | Kyverno 策略 | 结果 |
| --- | --- | --- | --- |
| Pod 安全 | 一个带 `privileged: true` 容器的 Sandbox | `enforce-sandbox-pod-security` | 拒绝：「每个沙箱容器都必须以非 root 运行、丢弃所有 capability、并禁用特权提升。」 |
| RBAC | 一个名为 `openshell-*`、对 `*` 资源授予 `*` 动词的 Role | `restrict-openshell-rbac` | 拒绝：「OpenShell RBAC 规则不得包含通配符。」 |
| 网络 | 一个让 `openshell-sandbox-workloads` NetworkPolicy 允许全部出站的 patch | `verify-openshell-network-boundary` | 拒绝：「……不得允许 workload 直接出站。」 |
| 供应链 | 一个使用 `nicolaka/netshoot:v0.13` 标签的 Sandbox | `enforce-sandbox-image-hygiene` | 拒绝：「沙箱镜像必须使用不可变的 sha256 digest 引用。」 |
| 资源 | 一个不设资源的 Sandbox，然后一个申请 8 CPU / 16Gi 内存的 Sandbox | `default-sandbox-resources`、`enforce-sandbox-resource-bounds` | 第一个获得默认值（100m CPU request）；第二个被拒绝：「最多 4 CPU、8Gi 内存、20Gi 临时存储」 |
| 凭据 | 一个用 `envFrom` 加载 Kubernetes Secret 的 Sandbox | `protect-sandbox-credentials` | 拒绝：「请使用 OpenShell provider，而不是注入 Kubernetes Secret……」 |

一个通过 OpenShell 创建、镜像钉了 digest 的沙箱会被准入，并保留 Kyverno 添加的 100m CPU request。七条策略全部运行在 Enforce 模式，其中六条是 ValidatingPolicy、一条是 MutatingPolicy，全部用 CEL 编写。它们分别匹配 Sandbox 资源、名为 `openshell-*` 的 Role 和 ClusterRole，以及 `openshell-sandbox-workloads` NetworkPolicy。

策略检查的是**请求内容而非发送者**，所以对 gateway 同样生效。即使 gateway 被攻陷，也无法把一个特权、未钉版本或超规格的 Sandbox 推过准入。不过，gateway 的 ServiceAccount 仍然可以在沙箱 namespace 里直接创建 Pod 和 NetworkPolicy。上生产时应把策略扩展到 Pod，以及任何选中 OpenShell workload 的 NetworkPolicy。

demo 还留了四类策略没做，因为每一类都需要签名密钥或其他前置准备：

- **镜像校验**：要求 gateway、supervisor、运行时和 agent 镜像具备 Cosign 签名、SBOM 与来源证明（provenance attestation）以及漏洞检查。
- **RuntimeClass**：对不受信的 agent 要求 gVisor 或 Kata 之类的 RuntimeClass。
- **workspace 预算**：限制每个 workspace 的沙箱数量、存活时长和 GPU 数量。
- **清理**：用 Kyverno 的清理策略删除空闲沙箱，并跳过处于法律保留状态的那些。

准入控制只能看见由 OpenShell 创建的 agent。一个团队自己写的、直接调 `api.openai.com` 的 Deployment 从不经过 gateway 或 supervisor。对这种情况，Nirmata 的 [Runtime for Kyverno](https://github.com/nirmata/runtime) 或其他内核监控器以 DaemonSet 形式运行，把 eBPF 程序挂到 RuntimePolicy 选中的 Pod 上，观察 exec、文件打开、网络和 DNS 活动。在监控模式下，它会报告没人批准过的 AI 工具：`claude`、`ollama` 这类 agent CLI、stdio MCP server、`*.gguf` 模型文件，以及针对模型 provider 域名的 DNS 查询。结果以 OpenReport 的形式写进 Pod 所在 namespace。

未来的集成还可能把 Kyverno 策略带进 OpenShell Supervisor，从而对沙箱操作的放行与拒绝做更细粒度的控制。

## 结语

agent 以及集成 LLM 的应用，正在成为 Kubernetes 上显眼的工作负载。管理员会被要求像对待其他一切工作负载一样对待它们：隔离、可审计、受策略约束。OpenShell 建在 Agent Sandbox 之上而不是绕开它，并补上了 Kubernetes 对象无法表达的、按二进制和按请求的控制。

OpenShell 检查它依赖的 Pod 设置，其余的留给你。这种关注点分离与 CNCF 生态配合得很好——其余的都是 Kubernetes 对象，准入控制处理起来很顺手。用 RBAC 控制谁能创建沙箱，用 Kyverno 控制这些沙箱可以装什么以及其他 Kubernetes 配置（从 demo 里的七条策略开始）。**OpenShell 管 agent，Kyverno 管其余一切。**

自己试一下：

```
git clone https://github.com/nirmata/demo-openshell
cd demo-openshell
./scripts/setup.sh && ./scripts/install-cli.sh && ./scripts/verify.sh
./scripts/demo.sh           # OpenShell L7 policy
./scripts/kyverno-demo.sh   # Kyverno admission policies
./scripts/cleanup.sh
```

你需要 Docker、kind、kubectl、Helm、curl、SSH 和 `nc`。然后在自己的 OpenShell 集群上试试这些策略，并告诉我们哪里会崩。

## 资料来源

- [OpenShell 架构](https://docs.nvidia.com/openshell/latest/about/architecture)与 [Kubernetes 安装](https://docs.nvidia.com/openshell/latest/kubernetes/setup)
- [OpenShell 0.1.0 升级说明](https://github.com/NVIDIA/OpenShell/blob/v0.1.3/docs/upgrade/0-1-0.mdx)（移除 `inference.local`）
- [CNCF 项目页：OpenShell](https://www.cncf.io/projects/openshell/)、[Sandbox 申请 #522](https://github.com/cncf/sandbox/issues/522)、[onboarding issue #535](https://github.com/cncf/sandbox/issues/535)
- [CNCF 项目页：Agent Substrate](https://www.cncf.io/projects/agent-substrate/)、[Sandbox 申请与投票结果 #523](https://github.com/cncf/sandbox/issues/523#issuecomment-5866116052)
- GitHub 上的 [agent-substrate/substrate](https://github.com/agent-substrate/substrate) 及其 [WorkerPool 自动扩缩 demo](https://github.com/agent-substrate/substrate/tree/main/demos/autoscaled-workerpool)
- [About Agent Substrate（GKE 文档）](https://docs.cloud.google.com/kubernetes-engine/ai-ml/about-agent-substrate)
- [Why sandboxing your agent is not enough（Lin Sun，CNCF Ambassador 文章，2026 年 7 月 7 日）](https://www.cncf.io/blog/2026/07/07/why-sandboxing-your-agent-is-not-enough/)
- [OpenShell RFC 0012：隔离后端接口（#2048）](https://github.com/NVIDIA/OpenShell/pull/2048)、[把 Agent Substrate 作为委托隔离后端（#3362）](https://github.com/NVIDIA/OpenShell/issues/3362)、[后端无关的确认（#3366）](https://github.com/NVIDIA/OpenShell/pull/3366)
- [Agent Sandbox](https://github.com/kubernetes-sigs/agent-sandbox)
- [Runtime for Kyverno（Nirmata）](https://github.com/nirmata/runtime)
- [nirmata/demo-openshell](https://github.com/nirmata/demo-openshell)

## 总结

- **OpenShell 的位置是「沙箱外面的策略点」，不是又一层沙箱。** 它复用 Agent Sandbox 与 Kubernetes 原语，只新增 Kubernetes 表达不了的那部分：按二进制、按 HTTP method 的请求级策略，以及从不进入沙箱的真实凭据。
- **它是「策略执行器」，不是「安全边界全集」。** 镜像来源、资源上限、RBAC 通配符、Secret 注入这些属于准入阶段的事，作者明确留给 Kyverno；把两者当成互斥选项就会漏掉一半攻击面。
- **隔离强度与可运维性要权衡。** 每 agent 一个 Supervisor Pod 隔离很强，但大规模下的开销是已知问题（RFC 0018）；如果密度优先，就等 Substrate 作为隔离后端落地。
- **注意当前边界。** v0.1.x，沙箱只能从 Gateway API 创建、无法用 HPA 直接以沙箱为目标、gateway 的 ServiceAccount 仍可在沙箱 namespace 里直接建 Pod 和 NetworkPolicy——上生产前这些都要在策略里补上。
- **选型先看负载形状。** 大量突发、大多空闲、成本敏感的 agent 助手类负载偏向 Substrate；持有真实凭据、访问生产系统、需要每请求控制的负载偏向 OpenShell。
