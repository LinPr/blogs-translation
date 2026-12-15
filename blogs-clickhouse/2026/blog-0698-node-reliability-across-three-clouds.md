# 检测、处置、留下证据：横跨三家云的节点可靠性

> 原文标题：Detect, act, keep the evidence: node reliability across three clouds
> 原文链接：https://clickhouse.com/blog/node-reliability-across-three-clouds
> 发布日期：2026-11-19

---

## 核心要点

- ClickHouse Cloud 跑在 AWS、GCP、Azure 三家云上数以万计的 Kubernetes 节点里，磁盘坏掉、内核任务卡死、网络半通不通是**日常事件**，而这些故障大多不会让 Kubernetes 把节点标成 NotReady。
- 一次真实的 EC2 故障里，软件 RAID 阵列中两块 NVMe 有一块失效，内核先报 `raid0 array has a missing/failed member`，接着是连续的 EXT4 与 I/O 错误；节点始终 Ready，没人被叫醒，只有 VM 上的内核环形缓冲区留下了痕迹。
- 根因之一是 NPD 的上游规则把 EXT4 错误标为 `temporary`：临时规则只产生一条 **1 小时后过期**的 Event，不设置 Node Condition，因此链路上没有任何东西会反应。
- 团队最终自建三个组件：传感器 **NPD**（上游组件，零改动部署，只加配置）、执行器 **NPM**（自研控制器，三档处置：evaluate → drain → terminate）、取证工具 **NDC**（先 `kubectl cp`/`kubectl run`，kubelet 挂了退回 SSM/S3，再不行走快照离线采集）。
- 他们放弃了「原地修复」：AWS 的 auto-repair 常常只是原地重启，重启后问题依旧；GCP 与 Azure 的内置检查覆盖不到他们关心的信号，Azure 甚至无法控制 auto-repair 行为。
- 可用性靠安全闸门而不是靠运气：kill switch、dry-run、命名空间/污点/注解/标签排除、全局冷却（例如每集群 15 分钟最多处置 1 台）、以及指标告警。

## 导读

这篇文章回答一个很具体的运维问题：当云厂商告诉你「实例在运行」、Kubernetes 告诉你「节点 Ready」，而业务侧看到的是副本写不进缓存盘、Pod 卡在 ContainerCreating，你该由谁来判断节点坏了、又该由谁把它摘掉？作者把三家云各自的 NPD 配置和 auto-repair 行为翻了一遍，发现「修复」这件事既不可控也不一致，于是把检测、处置、取证三件事全部收回自己手里。读完你能拿到一套可落地的三段式设计，以及比设计更值钱的部分——为什么他们的检查规则宁可漏报也不愿误报，以及哪些信号只观测、不处置。

---

ClickHouse Cloud 运行在 AWS、GCP、Azure 上数以万计的 Kubernetes 节点之上。在这个量级上，一块盘坏了、一个内核任务卡住、网络半可用，都是每天都会发生的事。这些故障大多数在一开始并不像节点故障：Kubernetes 仍然把节点报成 Ready，云厂商控制台显示实例正在运行。你实际看到的却是某个 ClickHouse 副本写不进它的缓存盘、某个 Pod 一直停在 ContainerCreating，或者一条查询在某个副本上超时、换到其他副本就正常。

云服务提供商（CSP）有时会尝试检测并修复这些问题，但他们并没有 100% 成功。而且「修复」的行为在不同云厂商之间并不一致，对某个具体问题也不总是最优解。我们希望在跨 CSP 的场景下拥有更多控制权和一致性。于是我们启动了一个项目，叫 Compute Layer Reliability。

这篇文章讲的是：我们逐家看过各云如何处理节点健康之后发现了什么、为什么决定把检测和反应都自己拿过来做，以及为此构建或采纳的三个组件：

- Node Problem Detector（**NPD**），传感器。[云原生组件](https://github.com/kubernetes/node-problem-detector)，按我们的需要做了采纳。它跑在每个节点上，把内核日志、系统日志的文本行加上少量主动探针，转成 Kubernetes 的 Node Condition 和 Event。

- Node Problem Mitigator（**NPM**），执行器。这是一个控制器，它监听那些 Condition，并以受控的方式把节点摘出服务：打污点（taint）、驱逐（drain），然后终止实例。

- Node Debug Collector（**NDC**），取证工具。它在节点消失之前抓走日志与系统状态，即使节点已经无法连通也能做到。

## 为什么启动这个项目、我们学到了什么、决定了什么 {#why_we_started_what_we_learned_and_what_we_decided}

### 引发这一切的那次故障

我们发现了一台 EC2 节点，它背后软件 RAID 阵列的两块 NVMe 盘里有一块已经失效。内核记录了 `raid0 array has a missing/failed member`，随后是源源不断的 EXT4 错误和缓存文件系统上的 I/O 错误。那台节点上的 ClickHouse Pod 已经持续写入失败很长一段时间。数据没有丢，但系统处于降级状态，值班工程师花了大量时间去定位根因。

没有任何告警是因为「节点本身不健康」而触发的。Kubernetes 的 Node 对象一直保持 Ready。云厂商也没有把该实例标记出来。这个故障唯一可见的地方，是 VM 自己的内核环形缓冲区。

那个集群上其实跑着 [Node Problem Detector](https://github.com/kubernetes/node-problem-detector)。NPD 是 Kubernetes 里做这件事的标准工具：一个 DaemonSet，tail 内核与系统日志，用规则去匹配，然后把问题报告到 Node 对象上。我们去翻它的日志时发现，它确实匹配到了那些 EXT4 错误。但上游针对 EXT4 错误的规则被标成了 "temporary"。临时规则只会产出一条 Kubernetes Event，而 Event 一小时后就过期。它不会设置 Node Condition，于是我们这套栈里没有任何东西对它作出反应。

此外还有一些情况，仅仅把节点 drain 掉就解决了各种问题。每一次，都是人靠读日志发现问题，而每一次，修法都一样。

### Kubernetes 给了你什么，又在哪里止步

Kubernetes 内置了 [Node condition](https://kubernetes.io/docs/reference/node/node-status/#condition)：Ready、MemoryPressure、DiskPressure、PIDPressure 和 NetworkUnavailable。kubelet 负责设置它们，Kubernetes 的内置控制器会对它们作出反应。当 Ready 变成 false，节点会被打上污点，Pod 会被驱逐出去。

这些 Condition 覆盖的是 kubelet 自己对节点的观察。它们不覆盖退化的 RAID 阵列、不覆盖已经变成只读的文件系统、不覆盖被卡住的内核任务拖住的容器运行时，也不覆盖许多其他故障模式——在这些模式里，kubelet 一直报 Ready，而 VM 已经降级。

Kubernetes v1.37 带来了对 [Lifecycle Conditions](https://kubernetes.io/blog/2026/09/09/kubernetes-v1-37-node-lifecycle-conditions/) 的支持，它部分改善了对节点状态的监控和对 drain 过程的控制。我们启动项目时这个特性还不存在，而且至今仍不够成熟，无法用在生产环境。

### 在项目之前，各家云替我们做了什么

我们的集群同时跑在三家云上，而每一家给的答案都不一样。我们对每家云都做了大量调研，并从部分云厂商内置在 VM 里的 agent 中拉出了实际运行的配置。以下是我们发现的情况。

**在 AWS 上**，我们特意关掉了节点 auto-repair，因为我们见过磁盘碎片启发式反复把节点标成不健康的案例。auto-repair 的行为还会影响卷如何挂载到节点、如何从节点卸载。直接把 Pod 从坏节点上驱逐出去，比等 auto-repair 跑完更快。多数情况下，auto-repair 只是原地重启节点，这意味着正在运行的容器会短暂中断。而被重启的节点，往往以同样的方式再次出问题。

**在 GCP 上**，厂商在每个节点上部署了自己的 NPD，检查项很长，其中包含若干自定义插件。出于类似的原因，[auto-repair](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair) 也是关闭的。内置的 NPD 检查并没有覆盖我们关心的那些重要信号。

**在 Azure 上**，厂商同样以宿主机进程的方式运行 NPD，检查项也很多。Azure 没有内置机制去对 NPD 发布的 Condition 作出反应。这些 VM 的 auto-repair 机制也无法控制。当 Azure 检测到问题时，VM 可能被[重启、重装镜像或重新部署](https://learn.microsoft.com/en-us/azure/aks/node-auto-repair)。这意味着流程跑完之后，老问题还是可能回来，而且它依然不覆盖我们关心的信号。

### 决定

我们决定走自己的路：在三家云厂商上实现一致的检测、反应和调试信息采集。

1. **自己做检测**。我们在三家云上运行自己的 node-problem-detector 配置。检查规则由我们自己写，依据是我们真实见过的故障。真正伤到我们的故障会变成永久 Condition，而不是一小时后过期的 Event。
2. **自己做反应**。我们不尝试原地修复节点。一个报告了硬件或内核问题的节点会被摘出服务，工作负载重新调度到健康节点上。我们写了一个控制器 [node-problem-mitigator（NPM）](https://github.com/ClickHouse/node-problem-mitigator)，它监听 NPD 发布的 Condition，并为每个 Condition 应用一个配置好的响应，从纯观测一直到终止实例。
3. **留下证据**。在这个项目之前，从不健康节点上收集诊断信息是一场与 drain 抢时间的手工赛跑，而且常常是节点已经不响应了。运维得记住不同 CSP 的不同步骤，再执行同一串命令把采集到的数据上传到共享存储里分析。我们创建了 node-debug-collector 来解决这些问题。

{{< figure src="/images/posts/clickhouse/blog-0698-node-reliability-across-three-clouds/01-flow.svg" caption="三段式闭环：NPD 把节点内的内核与系统信号转成 Node Condition，NPM 只消费 Condition 并逐档加压（evaluate → drain → terminate），NDC 在节点消失前把证据取走——处置动作因此可以和「判断谁坏了」解耦。" >}}

## Node Problem Detector：把不健康的节点暴露给 Kubernetes {#node_problem_detector_exposing_unhealthy_nodes_to_kubernetes}

**Kubernetes 看不到节点内部**

正如上面看到的，有些节点故障永远到不了 Kubernetes。一次内核 soft lockup，或者一块挂不上的 NVMe 缓存盘，会让节点保持 Ready，同时持续影响工作负载。我们需要一个节点内部的传感器，把这些故障转成 Kubernetes 能理解的信号。
我们选择了上游的 [Node Problem Detector](https://github.com/kubernetes/node-problem-detector)（NPD），而不是自己写一个 agent。它是个很小的 DaemonSet，维护活跃，能发出标准的 Node Condition 和 Event。我们未做任何改动地部署上游镜像。我们加的一切都是配置，因此三家云上的所有集群跑的是同一个检测器、同一份检查清单，增加或调整检查只是一次配置变更加一次滚动发布。

**从内部监控**

NPD 自带几种 monitor 类型。我们用了其中两种。

**日志监视器（log monitor）**：NPD tail 内核环形缓冲区或某个 journald unit，把每一行拿去和正则规则匹配。它们开销低，能覆盖任何在日志里留下痕迹的东西。下面这条规则用来捕获 ext4 文件系统上的错误：

```json
{
  "type": "permanent",
  "condition": "Ext4Error",
  "reason": "Ext4HasError",
  "pattern": "EXT4-fs error .*"
}
```

日志监视器的主要缺点是有粘性：一旦匹配到某个日志模式，由此产生的 Node Condition 就会无限期保持激活。自定义插件监视器则会反复执行检查，并根据最新结果更新 Condition。

> 💡 **译注**：这里说的「粘性」是 NPD 规则模型的必然结果，不是实现缺陷。`log` monitor 是**事件驱动**的——它只在日志行出现的瞬间做一次匹配，之后再也没有输入能告诉它「问题已经好了」，因此 Condition 一旦置上就只能靠外部清除；而 `custom plugin` monitor 是**轮询驱动**的，每次执行都有新的退出码作为观测值，Condition 因此能随观测结果翻转。这也解释了他们为什么把 EXT4 这类「一旦发生就不会自愈」的错误放进日志规则、把「现在盘还挂得上吗」放进插件规则：判断依据是「这个信号有没有可能自己恢复」，而不是哪种 monitor 更好写。

**自定义插件监视器**：按计划执行脚本，读取退出码和 stdout。当日志里什么都没有，或者一行日志不足以说明问题时，我们就用它。一个例子是 NVMe 超时检查，它只在同一分钟内至少两块设备超时时才触发——单块设备超时通常是一次能自愈的抖动，而两块同时超时几乎总是宿主机侧的故障。另一个例子是一个校验本地 NVMe 盘是否正确挂载的脚本。

无论检测方式如何，在我们的配置里检测到的每个问题都会变成一个发布在 Node 对象上的 Condition。这让我们对节点问题有了可见性，也让我们能够对它采取行动。

**少误报比快检测更重要**

我们工作中相当一部分花在了调查生产环境里的节点问题、把每一个变成一条检测规则、再把它调到不误报上。迁移客户工作负载代价很高，还可能造成中断，所以每条检查都必须证明「节点本身有问题」，而不是「某个 Pod 有问题」或者「一次短暂抖动」。我们同时也希望避免对集群级问题采取行动，比如错误的网络策略或 CNI 配置错误——迁移工作负载解决不了这些问题，反而很可能放大影响。

上面提到的 NVMe 超时检查之所以统计受影响的设备数量，就是这个原因。网络检查是个很好的观测信号，但我们不针对它做处置：一次区域级故障会让每个节点都在同样的探针上失败，迁移 Pod 帮不上忙。Pod 创建检查会忽略开机后的头几分钟，因为那时节点 CSI/CNI 还在初始化，失败是正常的。意外情况由正常的 on-call 流程调查和处理。

同一套检查部署在每一家云上。GCP 和 AKS 会部署它们自己的 NPD daemon，而且无法禁用。如果厂商托管的 NPD 已经报告了某个 Condition，我们就关掉自己的那条，而不是把同一个问题报两遍。

![](https://clickhouse.com/uploads/node_reliability_nov2026_image2_8e3ce2bbe7.png)

图：一周内在生产节点上检测到的问题

## Node Problem Mitigator：不是那个包管理器 {#node_problem_mitigator_not_the_package_manager}

**处置难题**

能力越大责任越大，也就是说，没有任何现成工具愿意为「杀错节点」负责。因此它们对我们的用途来说往往没有牙齿：当我们确信节点是坏的，我们需要它消失。带着这个前提，「终止」这件事很难被「行业标准化」——不存在放之四海而皆准的方案。
问题不在于现有工具不够精巧，而在于「终止阈值」会因以下几点而差别巨大：

- 工作负载类型（有状态 / 无状态）
- 集群里运行软件的成熟度（PDB、SIGTERM 纪律、超时保证等）
- 组织里的开发者文化 / 集群运维的 YOLO 程度

在决定怎么做之前，我们看了一圈现有的开源控制器：

- [Medik8s](https://github.com/medik8s) 的 [node-healthcheck-operator](https://github.com/medik8s/node-healthcheck-operator) 和 [self-node-remediation](https://github.com/medik8s/self-node-remediation)。有能力，但需要安装并配置 CustomResource。从一行内核日志到节点被 drain，这条链路要经过 NPD、一个 condition、一个 operator、一个自定义资源，再加第二个 DaemonSet。对我们的需求来说活动部件太多，同时又没法在需要时方便地实现自定义逻辑。
- [Draino](https://github.com/planetlabs/draino)。已废弃，最后一次提交大约在六年前。而且它只做 drain。
- [Cluster API MachineHealthChecks](https://cluster-api.sigs.k8s.io/developer/core/controllers/machine-health-check.html)。为了解决这个问题而做的架构改动太大了。
- 上游新的 [node-readiness-controller](https://github.com/kubernetes-sigs/node-readiness-controller) 配合 [descheduler](https://github.com/kubernetes-sigs/descheduler)。零自定义代码，而且复用了我们已经在跑的组件。但耦合太松：如果 descheduler 配置错误，节点会被打上污点却永远不会被 drain。它也让我们无法控制后续步骤，比如终止实例。而且我们启动项目时，Node Readiness Controller 本身还不成熟。
- [Karpenter 自己的节点 auto-repair](https://karpenter.sh/docs/concepts/disruption/#node-auto-repair)。我们在 GCP 和 Azure 集群里不跑 Karpenter。这个特性本身依赖 AWS 的 node agent，无法做到跨云一致。

**我们自己的 NPM**

所以我们自己写了一个控制器，使命很简单：以期望的激进程度杀掉坏节点。这个控制器只负责销毁/移除节点，从不去判断节点是好是坏；那个任务交给 node-problem-detector。

控制器观察节点的状态和 Condition，每个 Condition 都配置了一组处置步骤（从最不激进到最激进）：

- Evaluate：dry run，只观察情况
- Drain：在遵守 PDB 的前提下优雅地移除 Pod
- Terminate：drain（带超时），然后终止实例/VM。

处置进行中时这些步骤可以被上调（如果有另一个带更激进步骤的 Condition 触发），但方向只有一个：朝着更激进的方向。
无论选择哪一档步骤，都可以先用一个 pre-mitigation Job 收集节点调试信息（见下一节 NDC）。调试包采集默认是 best-effort 的，它不阻塞处置，以确保我们尽可能快地摆脱不健康节点。

![](https://clickhouse.com/uploads/MDSN_202_diagram_node_mitigation_flow_1600x1494_c85735cfbc.jpg)

**安全性**
把这样的东西部署进生产集群时，第一个冒出来的念头是「万一呢？」万一它开始一次删掉太多节点怎么办？万一有些工作负载我们希望人来确认之后再杀怎么办？node-problem-mitigator 用了多种安全闸门来降低「处置」本身的风险：

- Kill switch：一个 ConfigMap 值，可以停掉控制器的任何活动
- Dry-run / 评估模式：预览将要发生的处置而不真正执行
- 排除项：工作负载的命名空间、节点污点、注解和标签；我们可以过滤并跳过这些节点
- 全局节点处置冷却：控制处置节奏。比如可以配置成每集群最多 15 分钟处置一个节点
- 暴露各种指标，并对卡住的处置、异常高的处置数量等告警

![](https://clickhouse.com/uploads/node_reliability_nov2026_image3_1804aa86ec.png)

**上线**
上线这样一个「危险」工具是很大的责任。所幸我们团队足够勇敢，一步一步地接了下来：

- 先从评估 Condition 及其模式开始。用传感器和告警把过程覆盖得宽裕一些；一开始手动盯仪表盘
- 对有把握的 Condition 逐步配置更激进的处置
- 从 dev 和 staging 环境开始，并且始终比生产环境领先一步
- 配置保持细粒度；有些 Condition 比另一些更危险

node-problem-mitigator 是开源的，欢迎贡献：
[https://github.com/ClickHouse/node-problem-mitigator](https://github.com/ClickHouse/node-problem-mitigator)

## Node Debug Collector：从节点上拿到证据 {#node_debug_collector_get_the_evidence_from_the_node}

当我们检测到一个可疑节点，第一件想做的事是从它身上取出一些遥测数据：日志、指标、系统状态等等。节点被删除之后，可能很有用的诊断信息就丢了。如果能在替换坏节点之前先拿到一个调试包，不是很好吗？

不同的云服务提供商有不同的调试包采集方式（[EC2RL](https://github.com/awslabs/aws-ec2rescue-linux)、[AKS periscope](https://github.com/Azure/aks-periscope)），但它们都是云特有的，而且大多是为自家支持团队定制的。调试采集因此变成麻烦事：不同云要不同的授权和采集方式，还要把节点和它在云上的实例表示对应起来。工作量不小，尤其是在故障处理期间。

在我们支持的三家 CSP 里，GCP 用的工具最接近我们的需求：[**sosreport**](https://github.com/sosreport/sos)。它高度模块化、开源、与云无关。实际上它的插件数量非常多，我们必须把所有支持的采集器筛一遍，把包精简到只包含与我们集群相关的采集器。

很好，采集器有了。剩下的唯一一件事就是把它送到坏节点上、跑起来、把结果收回来。事实证明这才是调试采集里难得多的部分：一方面我们用了三家不同的云，另一方面节点本身是坏的，投递和执行都可能成为挑战。坏节点可能坏到无法正常发出遥测或响应采集请求，也可能完全不响应。

我们对这个问题的处理：

- 先尝试用 **kubectl cp** 和 **kubectl run**。
- 如果 kubelet 已经死了，退回 SSM/S3 作为传输通道（以及 GCP/Azure 上的对应物）。
- 可选地以 **snapshot** 模式运行：离线采集调试信息。通过快照克隆根卷，创建一个临时实例/VM，挂上根卷，采集任何离线可得的东西。

快照模式也可以用于「脆弱」的节点：那些我们担心采集器本身造成的最小影响会带来问题的节点。

![](https://clickhouse.com/uploads/MDSN_202_diagram_node_debug_collector_flow_1600x1530_3b06cf4f9c.jpg)

这个工具既可以由开发者手动使用，也可以由 node-problem-mitigator 自动触发。两种情况下，CSP 的差异都被安全地抽象掉了，采集可以用一条命令完成，云的细节会从 `ProviderID` 这类节点属性推断出来。为遵守我们的数据隐私政策，不会从节点上导出敏感数据。

## 结论 {#conclusion}

自从上线 NPD+[NPM](https://github.com/ClickHouse/node-problem-mitigator)+NDC 这套系统以来，我们每个月都在修复一批不健康节点。对这些问题的可见性改善，让我们能发现新的故障模式，也能在 VM 配置变更上线到生产之前先验证它们。诊断信息被自动采集，我们可以毫无延迟地交给 CSP 支持团队。

和任何「可靠性改进」一样，它是有代价的：系统复杂度上升。新的自动化引入新的故障模式，而我们花了很大力气确保自己理解并准备好了应对这些新挑战。一条过宽的检测规则可能 drain 掉健康节点却什么都没修好；执行器的一个 bug 可能一次 drain 掉太多节点，或者反过来把错误压住而不采取行动。我们接受了这个权衡，因为那些安全闸门（kill switch、dry-run、限流、排除项）把每一种故障模式都变成了有界且可观测的事件；也因为一个在三家云上行为一致的控制器，比三套我们无法完全控制的厂商专属修复机制更容易推理。

值得一提的是，这套系统不会对外部关于 VM 问题的信号作出反应。AWS 发布 [EC2 实例的 Status Checks](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/monitoring-system-instance-status-check.html)，GCP 有[对 Shielded Node 的完整性监控](https://docs.cloud.google.com/compute/shielded-vm/docs/shielded-vm#integrity-monitoring)，Azure 会[发布关于节点 auto-repair 失败尝试的 Kubernetes 事件](https://learn.microsoft.com/en-us/azure/aks/node-auto-repair#monitor-node-auto-repair-using-kubernetes-events)。你可能还想对完全无响应的节点采取行动——那种情况下 NPD 连 Condition 都发不出来，因为它拿不到 CPU 或网络资源份额。这些情况的处理我们会放在后续文章里讲。

[*欢迎联系*](https://clickhouse.com/company/careers?search=site+reliability+engineer) *如果你想加入 ClickHouse 里实现这类项目的团队。*

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能用上 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3094-get-started-today-sign-up&utm_blogctaid=3094)

---

## 总结

- **真正的分界线是「谁能看见」。** kubelet 只能报它自己观察到的五种 Condition，退化的 RAID、只读文件系统、被内核任务拖死的运行时都不在其中；这类故障必须由节点内的传感器翻译成 Node Condition，才可能被控制面看见。
- **Condition 与 Event 的选择是设计决策，不是细节。** `temporary` 规则只发一小时就过期的 Event，链路上没人消费；改成 `permanent` 才会落到 Node 对象上。选检测规则的类型，等于选它在系统的哪一层生效。
- **检测和处置必须解耦。** NPD 只负责「说节点坏了」，NPM 只负责「按配置的激进度处置」，所以换检测规则不用改控制器，改处置策略不用碰检测逻辑；NPM 也因此能开源成通用工具。
- **误报的代价高于漏报的代价（在处置环节）。** 迁移客户工作负载会造成中断，所以规则必须证明是节点本身的问题：NVMe 超时要求同分钟两盘、Pod 创建检查跳过开机头几分钟、集群级网络问题只观测不处置——这些克制才是能上生产的前提。
- **没有证据的处置等于丢诊断。** 节点一旦被终止，事后就无法复盘，所以 NDC 的三级投递（kubectl → SSM/S3 → 快照离线）是整条链路的一部分，而不是附加功能。
- **代价是复杂度，靠闸门把它变成有界事件。** kill switch、dry-run、排除项、全局冷却把「一次删太多节点」这类故障模式限制在可观测的范围内，这也是三家云用同一套逻辑优于三套不可控厂商机制的原因。
