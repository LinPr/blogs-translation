# 用 Hyperlight 在 hypervisor 隔离的 micro-VM 中运行 Linux 应用

> 原文标题：Run Linux applications in hypervisor-isolated micro-VMs with Hyperlight
> 原文链接：https://www.cncf.io/blog/2026/11/09/run-linux-applications-in-hypervisor-isolated-micro-vms-with-hyperlight/
> 发布日期：2026-11-09

---

## 核心要点

- Hyperlight 是 **CNCF Sandbox** 项目，形态是一个**库形式的 VMM**：应用把它链接进来，而不是像 QEMU／Firecracker 那样跑成独立进程；核心用 Rust 写，提供 Python 与 .NET SDK。
- 新增的 **`hyperlight-unikraft`**（CLI 名为 `hluk`）在 micro-VM 里跑 Unikraft unikernel，可以直接执行**未修改的 Linux 二进制**——没有 SDK、没有特殊 libc、不需重新编译，支持 Python／Node.js／.NET（JIT 与 Native AOT）／Java／PHP／Go／Rust／C／Bash／PowerShell，x86_64 与 arm64 均可。
- 关键机制是对「运行时已就绪」状态做快照并毫秒级恢复：Python 导入 numpy／pandas／scikit-learn 的脚本从原生 **1,119 ms** 降到 **45 ms**，Roslyn 编译 C# 从 **1,549 ms** 降到 **95 ms**；但 hello world 反而更慢（Python 22 ms vs 17 ms），因为固定开销占主导。
- 权限模型是 capability-based 白名单：默认无网络、看不到宿主文件，必须由嵌入方显式添加 mount／network／listen 端口。
- 已有七类集成落地，包括 urunc（把 guest 当 OCI 容器交给 containerd／Kubernetes 跑）、smolagents、MCP server、ClickHouse UDF、verl 训练、agent-sandbox 与 OpenAI Agents SDK。
- 实测规模：同一台机器上 8 个共享同一 Python 快照的 micro-VM 合计约 **850 次调用/秒**，每次恢复只需几毫秒。

## 导读

这篇文章回答的是容器与虚拟机之间那个老取舍的新版本：语言级沙箱启动快但只有软件挡在代码与宿主之间，虚拟机有 hypervisor 兜底但启动慢。Hyperlight 的解法是把 VMM 做成一个库、只保留应用真正需要的设备与内核组件，再靠「运行时预热完成后的快照」把启动成本压到毫秒级——而 unikraft 这一支让它可以跑未经修改的 Linux 程序。文中那组启动耗时表值得细看，因为它诚实地给出了「快在哪里、又慢在哪里」：hello world 反而输给原生，赢的是导入模块、编译这类有实际前置工作负载。如果你的场景是 AI agent 执行生成代码、或数据库里跑用户提交的 UDF，这篇的实践路径很直接。

越来越多的云原生系统在运行团队里没人写过的代码：AI agent 一秒前生成的 Python，或者客户刚上传的插件。每一段这样的代码，都需要一道它与其他一切之间的边界。

最近两起攻击说明了边界太薄会怎样。2026 年 5 月，npm 蠕虫 [Mini Shai-Hulud](https://www.akamai.com/blog/security-research/mini-shai-hulud-worm-returns-goes-public) 在 CI runner 和开发者机器上运行，读取了一千多个已知的凭据位置，并藏在 AI coding agent 的会话 hook 里，以至于连 `npm uninstall` 之后它都还活着。2026 年 10 月，[PHP2Shell](https://www.theregister.com/cyber-crime/2026/10/22/hackers-pile-on-php2shell-as-aws-reveals-attacks-began-before-disclosure/5304749)——PHP 运行时自身的一对内存处理缺陷——可以让未认证的攻击者在服务器上执行代码，而在补丁发布前就已经观测到利用尝试。代码本身、或它底下的运行时，都可能是出问题的那一环；而决定损害有多大的，是出问题的代码能够到多远。

常规选择总是在拿一个属性换另一个属性。进程沙箱或语言沙箱启动只要毫秒级，但挡在代码与宿主之间的只有软件：沙箱本身的一个 bug，或者它与宿主共享的内核的一个 bug，代码就出去了。虚拟机把 hypervisor 放在中间，可它生来是为启动一整个操作系统设计的，启动需要时间。[Hyperlight](https://github.com/hyperlight-dev/hyperlight) 是一个 CNCF Sandbox 项目，能帮忙填上这道缝。本文讲它是怎么做到的、它在学会运行未修改的 Linux 应用（就是你今天在 Linux 上跑的那些二进制，无需移植、无需重编译）的过程中发生了什么变化，以及现在哪些集成在用它——从 Kubernetes 容器运行时到 agent 框架和数据库。

## 一个可以嵌入的 VMM

Hyperlight 是一个库形式的虚拟机监视器（VMM）。它不像 QEMU 或 Firecracker 那样作为独立进程运行：应用程序把它链接进来。核心用 Rust 编写，提供 Python 和 .NET 的 SDK。应用向 Hyperlight 请求一个沙箱，Hyperlight 就创建一个 micro-VM——它有自己的内存，通过宿主 hypervisor 的 CPU 虚拟化扩展实现隔离：Linux 上是 KVM 或 MSHV，Windows 上是 WHP，macOS 上是 Hypervisor.framework。

一个 Hyperlight micro-VM 不携带任何模拟设备，也不带其它它不需要的东西。客户机只能通过宿主选择暴露的函数访问宿主。沙箱能碰到什么由 capability 决定：这是一份嵌入方写下的白名单，不存在「有人必须记得去掉」的预设权限。

下图是嵌入方、Hyperlight 库与 micro-VM 之间的边界关系：

{{< figure src="/images/posts/cncf/1655-run-linux-applications-in-hypervisor-isolated-micro-vms-with-hyperlight/01-embed-arch.svg"
    caption="Hyperlight 作为库被链接进应用进程：应用通过 SDK 请求沙箱，库经宿主 hypervisor（KVM／MSHV／WHP／Hypervisor.framework）建出 micro-VM，宿主与客户机之间只有嵌入方显式声明的那几条 capability 通道。" >}}

你可能通过 `hyperlight-wasm` 和 `hyperlight-js` 了解 Hyperlight——它们在其中运行 WebAssembly 和 JavaScript，其 guest 是为 Hyperlight 专门构建的。本文讲的是这个家族的最新成员 [hyperlight-unikraft](https://github.com/hyperlight-dev/hyperlight-unikraft)，它运行未修改的 Linux 程序。

## 未修改的 Linux 应用

hyperlight-unikraft（CLI 名为 `hluk`）在 micro-VM 中运行一个 unikernel：一个为单一应用构建的操作系统，只有单一地址空间，并且只包含该应用需要的那些内核组件，例如内存分配器、调度器或文件系统。内核来自 Linux Foundation 项目 [Unikraft](https://unikraft.org/)。客户机运行的就是 Linux 会运行的那个二进制。没有 SDK，没有特殊 libc，不用重新编译。

> 💡 **译注**：unikernel 与容器的差别不在隔离强度，而在「内核里放了什么」。容器共享宿主的完整内核——几万个系统调用、驱动、文件系统实现，绝大部分与被跑的进程无关，却都是攻击面。unikernel 把内核裁剪到只剩这个应用会用到的那部分，直接与它链接成一个地址空间里的镜像，因此既能跑原生二进制，又不需要一个通用内核。代价是「一个镜像只服务一个应用」，这也是它过去难以普及的原因；Hyperlight 用「基础 rootfs + Dockerfile 扩展」把这层成本摊掉了。

今天，hyperlight-unikraft 可以运行 Python、Node.js、.NET（JIT 与 Native AOT）、Java、PHP、Go、Rust、C、Bash 和 PowerShell，x86_64 与 arm64 都支持。

每种运行时以一个基础 rootfs 的形式发布，项目可以用一个普通的 Dockerfile 扩展这个基础 rootfs，通过 pip、npm 或 .NET SDK 添加依赖包。`hluk build` 会把结果变成一个 guest 镜像。有网络访问权限的 Python guest 还可以按需 `pip install`。

因为 guest 运行的是普通的 Linux 二进制，它也可以运行另一个沙箱，例如 Wasmtime WebAssembly 运行时，并在它出错时把它关在里面。在一场 [WasmCon 2026 演讲](https://youtu.be/jwta07eFEJE)中，Hyperlight 团队演示了针对一个后来已修复的 Wasmtime 漏洞（[CVE-2023-26489](https://github.com/bytecodealliance/wasmtime/security/advisories/GHSA-ff4p-7xrq-q5r8)）的利用，该漏洞能让 WebAssembly 代码读到沙箱外的内存。直接在宿主上运行时，这个利用从宿主进程中读到了密钥。在 hyperlight-unikraft 内运行时，它只能触到 micro-VM 自己的内存，宿主的密钥仍然够不着。利用代码和演示都在 [GitHub 上](https://github.com/danbugs/wasmconeu2026)。hypervisor 边界把一次沙箱逃逸降级为一次客户机崩溃。

## 常常比原生更快，靠的是就绪运行时的快照

Python、Node.js 或 .NET 程序的启动延迟，很少是操作系统造成的。它们来自语言运行时在你的代码运行之前所做的工作：导入模块、JIT 编译、加载框架。hyperlight-unikraft 把这些工作做一次，在那一刻给 micro-VM 打快照，然后以毫秒级恢复。对于一个启动工作量很重的运行时来说，hypervisor 隔离的沙箱会比同一程序在宿主上原生启动更快就绪。

每个运行时镜像都有一个小驱动，负责启动运行时，然后等待来自宿主的调用。当驱动停下来待命时，运行时已经完全启动并且空闲，`hluk` 就在这个点上取快照。项目可以加上自己的预热代码（`warm_exec = "import flask, pandas"`），这样快照里就带上了它用到的库。之后的运行直接恢复这个快照，只需几毫秒，而不是重新引导。

{{< figure src="/images/posts/cncf/1655-run-linux-applications-in-hypervisor-isolated-micro-vms-with-hyperlight/02-snapshot.svg"
    caption="快照的取点决定了收益：冷路径只走一次（引导 + 预热），把「运行时已就绪」这一刻存进镜像，之后每次运行都走毫秒级恢复的热路径。" >}}

加速幅度取决于运行时在启动阶段做了多少工作。下表是同一脚本在同一台机器上的中位实际耗时（一台 8 vCPU 的 Azure VM，在嵌套虚拟化下运行 KVM，`hluk` 0.20.1，2026 年 11 月），两边都计入进程启动时间（[benchmark harness 在 GitHub 上](https://github.com/danbugs/hluk-startup-bench)）：

| 工作负载 | hluk，从快照恢复 | 原生 |
| --- | --- | --- |
| Python hello world | 22 ms | 17 ms |
| Node.js hello world | 39 ms | 22 ms |
| 在 guest 内由 Roslyn 编译的 C# 源码 | 95 ms | 1,549 ms（`dotnet run`） |
| 导入 numpy、pandas、scikit-learn 的 Python 脚本 | 45 ms | 1,119 ms |

对于 hello world，固定开销占主导，micro-VM 更慢。一旦运行时在你的代码之前做了实际工作，恢复那份工作就胜过重做一遍。有些运行时对此有自己的答案，比如 V8 的启动快照或 Java 的 CRaC。VM 快照则是同一套机制对每个运行时都生效，而且它恢复出来的沙箱仍然由 hypervisor 隔离。因为恢复很便宜，一个快照可以同时支撑许多 micro-VM：在同一台机器上，八个共享同一个 Python 快照的 micro-VM 合计服务了约 850 次调用/秒，每次恢复只需几毫秒。

## 接入点在哪

你可以通过 `hluk` CLI 使用 hyperlight-unikraft，也可以把它作为 Rust 库嵌入。沙箱从 rootfs 或已保存的快照引导，挂载与网络规则需在启动前声明：

```
let mut sandbox = SandboxBuilder::from_snapshot_dir(cached)?
    .mount(Mount::ro("./data", "/mnt/data"))
    .network(NetworkPolicy::AllowAll)
    .listen_ports(ListenPorts::from_ports([8080]))
    .boot()?;                                   // restores in ~3 ms

sandbox.run("print(open('/mnt/data/x.csv').read())")?;
```

默认什么都不授予：在嵌入方像上面那样加上 mount 和网络规则之前，guest 没有网络，也看不到任何宿主文件。

## 生态中的各类集成

在过去几个月里，hyperlight-unikraft 成为了多个生态中集成的基础：

| 集成 | 作用 |
| --- | --- |
| [urunc](https://github.com/urunc-dev/urunc) | 把 hyperlight-unikraft guest 作为 containerd 下的 OCI 容器运行，于是 `docker run`、`nerdctl` 和 Kubernetes（配合 RuntimeClass）可以启动它们，或从快照恢复（[#632](https://github.com/urunc-dev/urunc/pull/632)、[#1058](https://github.com/urunc-dev/urunc/pull/1058)） |
| [smolagents-hyperlight](https://github.com/hyperlight-dev/hyperlight-unikraft/tree/main/integrations/smolagents) | 在步骤之间暂停的 micro-VM 中运行 smolagents CodeAgent 生成的代码 |
| [mcp-server-hyperlight](https://github.com/hyperlight-dev/hyperlight-unikraft/tree/main/integrations/mcp) | 一个 MCP server，其 `run_python` 工具在多次调用之间保留变量的 micro-VM 中运行代码 |
| [clickhouse-hyperlight](https://github.com/hyperlight-dev/hyperlight-unikraft/tree/main/integrations/clickhouse) | `CREATE FUNCTION ... ENGINE = HyperlightPython` 让 ClickHouse 用 Python 定义 UDF，运行在 micro-VM 中 |
| [verl-hyperlight](https://github.com/hyperlight-dev/hyperlight-unikraft/tree/main/integrations/verl) | 在训练节点的 micro-VM 中运行 verl 训练期间用来给模型代码打分的测试用例 |
| [agent-sandbox](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/hyperlight-sandbox/) | 在没有 RuntimeClass 的情况下，把 Kubernetes sandbox 的 Python 运行时跑在 hyperlight-unikraft micro-VM 里，于是预热池可以从快照毫秒级地为被申领的 pod 提供替换 |
| [openai-agents-hyperlight](https://github.com/hyperlight-dev/hyperlight-unikraft/tree/main/integrations/openai-agents) | OpenAI Agents SDK 的 sandbox provider，把 sandbox agent 的每条 shell 命令放在一个从热快照恢复的全新 micro-VM 中运行 |

其中几个例子展示了快照模型在不同场景下承担的不同职责。

**Kubernetes。** 借助 urunc，hyperlight-unikraft guest 以普通容器镜像的形式发布，于是 Kubernetes 可以像跑其它 pod 一样跑它。镜像里也可以带上热快照，这样容器是「恢复」而不是「引导」。不需要特权容器。

**Agent。** Agent 框架生成代码并执行，常常是逐步进行、步骤之间携带状态。smolagents 执行器和 MCP server 为每个会话保留一个 micro-VM，通过它的控制台而不是网络与它通信，并在需要时用热快照的新副本替换它。

**数据库。** 在 ClickHouse 中，任何被允许执行 `CREATE FUNCTION` 的用户都可以写 Python UDF，而这段代码不必在服务器本身上运行。每个数据块都从该函数的快照开始，几毫秒内恢复，因此一次查询不可能在 guest 里留下任何东西给下一次查询发现——即使下一次是由另一个用户发起的。

**模型训练。** 代码场景的强化学习通过把模型给出的解法跑在测试用例上来打分，次数可达数千上万分。verl-hyperlight 在训练节点上从热快照运行每个用例，没有网络，也看不到宿主。

在每一个场景里，Hyperlight 都坐在既有组件之下——一个容器运行时、一个 agent 框架或一个数据库——而不是替换它们。沙箱里的代码仍然是我们一开始面对的那段代码：由 agent 生成，或者由陌生人上传，如今被放在 hypervisor 边界之后，并且从一个热快照启动。

## 试一试

在一台有 KVM 的 Linux 宿主上，或者一台 Apple silicon 的 Mac 上，两条命令就能得到一个项目（Windows 用 `install.ps1` 代替）：

```
curl -fsSL https://raw.githubusercontent.com/hyperlight-dev/hyperlight-unikraft/main/install.sh | sh
hluk init hello --template python
```

`hluk init` 会写一个 manifest 和一个 `main.py`，并拉取一个 14 MB 的 Python rootfs。第一次 `hluk run` 会引导 guest 并保存快照；第二次在约 3 ms 内恢复它。模板也覆盖其它运行时。

现在有意思的问题不再是 Hyperlight 能不能运行你的代码，而是：如果 VM 隔离只花几毫秒，你会拿它来构建什么。如果你在某个项目里试了它，或者碰到了不合适的地方，欢迎开 issue 或 pull request——我们很想听听。

Hyperlight 是一个 CNCF Sandbox 项目；issue、pull request 和集成都欢迎提交到 [github.com/hyperlight-dev](https://github.com/hyperlight-dev)。

---

## 总结

- **取舍被改写了**：传统上「毫秒级启动」与「hypervisor 级隔离」不可兼得，Hyperlight 用库形式 VMM + 裁剪后的 unikernel + 就绪态快照，把两者拉到同一量级。
- **能跑原生二进制是分水岭**：`hyperlight-unikraft` 不需要移植或重编译，现有 Python／Node.js／.NET／Java／PHP／Go／Rust 程序可以直接进沙箱，这是它相比 `hyperlight-wasm` 的实用差别。
- **性能要按工作负载看**：快照赢在有前置工作的场景（1,119 ms → 45 ms），输在 hello world（22 ms vs 17 ms）。判断是否适用，先看你的运行时在启动阶段做了多少事。
- **权限默认关闭**：没有网络、看不到宿主文件，mount 与 network 都必须显式声明；这种 capability 白名单模型比「默认全给再收」更不容易出错。
- **落地路径是「垫在下面」而不是替换**：urunc 让它变成 OCI 容器，MCP／smolagents 让它变成有状态的 agent 执行环境，ClickHouse 让它变成 UDF 沙箱，verl 用它跑训练期的代码评分。
- **安全收益的实证**：WasmCon 2026 演示中，同一个 Wasmtime 逃逸利用在宿主上读到了密钥，在 hyperlight-unikraft 里只崩掉了 guest——hypervisor 把「沙箱逃逸」降级为「客户机崩溃」。
