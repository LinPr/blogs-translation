# 当 Kubeflow 遇上 Cilium：排查 Kubernetes 里 60% 的 GPU 空转

> 原文标题：When Kubeflow meets Cilium: Debugging 60% idle GPUs in Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/07/23/when-kubeflow-meets-cilium-debugging-60-idle-gpus-in-kubernetes/
> 发布日期：2026-07-23
> 原文作者：Ramkumar Nagaraj、Bingi Narasimha Karthik（Golden Kubestronaut，Adobe）

---

## 核心要点

- 症状：分布式训练作业的 Pod 全部 Running、无崩溃、无 OOMKill、日志干净，但超过一半付费 GPU 空转，训练从未真正开始。
- 根因是两个系统各自正确、合起来错：Kubernetes 与 Kubeflow 调度时**拓扑无关**（只看 CPU/内存/GPU 数），而 Cilium 的 `CiliumNetworkPolicy` 是**拓扑感知**的，且无法重排已放置的 Pod。
- 同一根因有三种表现：硬阻断（秒级发现）、跨区延迟让 NCCL AllReduce 吞吐静默下降 **30%–60%**（小时级发现）、跨 AZ egress 只在账单上体现（天级发现）。
- 修复没碰 Cilium、没 patch Kubernetes 或 Kubeflow，只加 `nodeAffinity` + `topologySpreadConstraints` + `toleration` 几行 YAML，让整个训练组落在同一个网络可达的可用区。
- 实验环境里，训练组同区后 GPU 利用率从约 **40%** 升到约 **85%**。
- 模式可泛化：任何拓扑感知 CNI + 任何分布式 ML 框架都可能撞同一面墙，与具体是不是 Cilium/Kubeflow 无关。

## 导读

这是一篇故障复盘，回答的是「所有健康检查都是绿的，GPU 却有一半在空转」这类最难查的问题从哪来。作者的答案是职责边界：调度器不知道网络策略画的区界，网络策略又不能替调度器搬 Pod，两边都按自己的规则做对了事，合起来就把训练协调进程和 GPU worker 隔在了两个可用区。文章把一个 bug 拆成三种症状，按发现所需的时间排序——秒、小时、天——并指出真正持续烧钱的恰恰是最晚被发现的那两种。修复方案小得令人意外：不改 CNI、不改框架，只在 workload spec 里补上调度器缺失的那一条信息。

---

### 一个完全说不通的症状

第一次看到时，我们不相信仪表盘。一个分布式训练作业已经调度完成、状态健康——每个 Pod 都在跑，没有崩溃，没有 OOMKill，日志里什么都没有。然而我们付钱的一半以上 GPU 就那么空转着，训练从未真正开始。每一项健康检查都是绿的，没有任何东西在计算。

### 一个终于让人想通的类比

我们一直在找一个能解释它的说法，最后留下来的是这一个。想象一座满座的音乐厅：每位乐手都就位了，乐器调好了音，厅里灯也亮着。但指挥被带到了大楼的另一翼——而防火门，正在尽职地做着它该做的事，把那一翼封死了。结果是满场、昂贵、彻底安静。

这就是这个失效模式下的 GPU 集群。指挥是训练协调进程；乐手是 GPU worker，而他们只能通过指挥同步演奏——就像分布式训练通过协调进程同步梯度；防火门是网络策略：一条正确、有意为之的安全规则，只是没人把它告诉调度器。

### 根因：两个正确的系统，合起来是错的

Kubernetes 的调度在设计上拓扑无关。它按可用资源——CPU、内存、GPU 数量——放置 Pod，并不推理 Pod 落在哪个可用区。Kubeflow 继承了这个假设。

Cilium 则相反，它是拓扑感知的。运维人员用 `CiliumNetworkPolicy` 画出可用区边界，用于爆炸半径隔离、合规、成本控制，或者保护一个昂贵的专用 GPU 池。这是很好的安全实践——而且 Cilium 无法重新调度一个已经放置好的 Pod。

把两者放在一起，就得到一类问题：每个系统做出的决定单独看都是对的，合起来却是错的。协调进程落在一个区，GPU worker 落在另一个区，网络静默地阻断了它们之间的连接。没有任何一方手里握着那张同时画出「Pod 放在哪」和「哪扇门锁着」的地图。

{{< figure src="/images/posts/cncf/1551-when-kubeflow-meets-cilium-debugging-60-idle-gpus-in-kubernetes/01-two-correct-systems.svg"
    caption="调度器只看资源余量，Cilium 只看策略边界：训练协调进程落在可用区 A，GPU worker 落在可用区 B，梯度同步的连接被区边界策略拒绝，而所有 Pod 的健康状态依然是绿的。" >}}

> 💡 **译注**：为什么这类问题难查？因为可观测性信号全在「进程是否活着」这一层，而故障发生在「两个进程之间是否连得上」这一层。Pod phase、restart count、OOMKill、应用日志都属于前者；只有网络指标（连接建立失败、跨区流量、RTT）才属于后者。这也解释了作者后面那句「先埋点再出事」：没有 pod-zone 维度的指标，你根本看不到 Pod 被放到了两个区。

### 它是一道光谱，不是一个 bug

最让我们意外的是，同一个根因在生产里有三种完全不同的表现：

1. **硬阻断**。区边界的网络策略直接拒绝连接。worker 连不上协调进程，训练根本起不来。你几秒钟内就会发现。
2. **跨区延迟**。没有硬阻断，只有距离——梯度同步（NCCL AllReduce）每一步都要付跨区往返时延。吞吐静默下降 **30%–60%**，完全没有任何报错。你几个小时后才会发现，前提是你在盯着。
3. **跨 AZ egress 成本**。流量跨了可用区，只体现在云账单上的 inter-AZ 数据传输费用里。你几天后才会发现，在发票上。

我们搭的演示复现的是第一种情况，因为它失败得干净、看得见。但真正在真实集群里悄悄烧预算的，是第二种和第三种。

{{< figure src="/images/posts/cncf/1551-when-kubeflow-meets-cilium-debugging-60-idle-gpus-in-kubernetes/02-symptom-spectrum.svg"
    caption="同一根因按「多久才能发现」排成一道光谱：硬阻断以秒计，但可见；跨区延迟以小时计，只体现为吞吐下降；跨 AZ egress 以天计，只在账单上可见。" >}}

### 修复

意外之处在于要改的东西这么少。我们没有动 Cilium——锁着的门继续锁着，因为安全策略从来不是问题所在。我们也没有 patch Kubernetes 或 Kubeflow。我们只是给了调度器它缺失的那一条信息：把整个训练组放在一起，放进一个网络路径开放的可用区。

实践上，这就是 workload spec 上几行 Kubernetes 原生 YAML：用 `nodeAffinity` 把整个组钉到 GPU 区，用 `topologySpreadConstraints` 让协调进程与 worker 同址，再加一个 `toleration`，让协调进程真的能落在带 GPU taint 的节点上。一旦所有需要互相通信的 Pod 共享同一个区，流量就变成区内流量——硬阻断消失，延迟消失，跨 AZ egress 也消失。一个修复，三个症状全解。

如果你不想把区名写死，用带 zone topology key 的 `podAffinity` 可以达到同样效果，只是靠关系表达：把 worker 放到协调进程落到的那个区。同一个思路，可跨集群移植。

在我们的实验环境里，训练组被放到同一区的那一刻，GPU 利用率从约 **40%** 升到约 **85%**。

{{< figure src="/images/posts/cncf/1551-when-kubeflow-meets-cilium-debugging-60-idle-gpus-in-kubernetes/03-one-fix.svg"
    caption="修复只落在 workload spec 一处：让整个训练组同区之后，网络层的三个症状同时消失——策略不再拒绝、AllReduce 不再跨区、流量不再跨 AZ 计费。" >}}

### 我们学到了什么

**你的 Container Network Interface（CNI）对拓扑有看法，而你的调度器看不见。** 拓扑感知的网络策略对 Kubernetes 调度器是静默的——而故障就住在这份静默里。

**修复是 Kubernetes 原生的。** 不改 CNI，不改框架——只改 workload spec 里的 topology spread constraints 与 affinity。

**在需要之前先埋点。** 在 Prometheus 和 Grafana 里的 GPU 利用率与 pod-zone 指标，几秒钟就把问题暴露给了我们；没有它们，可能要花好几天。

**这个模式可以泛化。** 任何拓扑感知的 CNI 加上任何分布式 ML 框架都可能撞上同一面墙。它不是 Cilium 或 Kubeflow 特有的。

### 自己动手试

我们把整套东西打包成了一个可复现的实验环境——一个带 GPU 区与 CPU 区的 kind 集群、Cilium 策略、Prometheus recording rules、一个 Grafana 仪表盘，以及改动前后的演示脚本：

**仓库**：<https://github.com/ram2valar/kubeflow-cilium-lab>
**演讲录像（KubeCon + CloudNativeCon India 2026）**：<https://www.youtube.com/watch?v=BG9XGouyM9c>

把它起起来，看着 GPU 空转，应用修复，再看着它们回来。

---

## 总结

- **问题类型**：这不是配置错误，而是两个系统职责边界的空隙——调度器管资源、CNI 管连通性，谁也不持有「Pod 落在哪个区 + 哪些门锁着」的联合视图。
- **三种症状的发现成本递增**：硬阻断最容易被发现所以最不危险；跨区延迟与跨 AZ egress 分别以小时和天为单位暴露，才是长期成本黑洞。
- **修复的位置很重要**：答案不在网络层加放行规则（那会削弱安全边界），而在调度层补拓扑约束，让安全策略不必被绕过。
- **可移植写法**：`nodeAffinity` 适合区名固定的场景；`podAffinity` + zone topology key 适合要跨集群移植的场景，代价是依赖协调进程先落位。
- **先埋点**：GPU 利用率与 pod-zone 维度指标是这类问题的唯一早期信号，没有它们只能靠账单复盘。
- 一句话：当两个组件各自做对了决定却合起来失败时，去补那条没人负责传递的信息，而不是去改任何一个组件的行为。
