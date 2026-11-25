# 理解 Kubernetes 指标：有效监控的最佳实践

> 原文标题：Understanding Kubernetes metrics: Best practices for effective monitoring
> 原文链接：https://www.cncf.io/blog/2026/03/18/understanding-kubernetes-metrics-best-practices-for-effective-monitoring/
> 发布日期：2026-03-18
> 原文作者：Sam Suthar（Middleware）

---

## 核心要点

- Kubernetes 指标分四层：集群、控制面、节点、Pod。自外向内逐层下钻，先看容量水位，再看决策链路，最后落到具体工作负载。
- 节点磁盘剩余低于 10–15% 时 kubelet 会主动驱逐 Pod；节点内存耗尽则可能导致 Pod 被终止或应用崩溃——这两条是硬阈值，不是建议值。
- 控制面指标的信号很直接：列 Pod 通常 100ms 的请求如果变成 2s，说明 API Server 过载；scheduler 队列长度从个位数涨到 50+，说明资源或调度出了问题。
- Pod 层四个关键指标是 restart 次数、Pending 数量、Pod phase 与资源用量；Pending 的三大原因是资源不足、调度问题、镜像问题。
- Kubernetes 默认不长期存储指标，必须靠采集组件：Metrics Server（每 15 秒从 kubelet 汇总 CPU/内存）、cAdvisor（内嵌 kubelet，容器级指标）、Kube-State-Metrics（watch API Server 输出对象状态）。
- Metrics Server 只提供实时数据供 `kubectl top` 与 HPA 使用；要留存与告警，仍需要 Prometheus 这类时序库。

## 导读

这是一篇面向刚开始做 Kubernetes 监控的团队的入门梳理：指标为什么重要、分成哪几类、每类该看什么、以及用什么把数据拿到手。它不谈复杂查询，而是把「节点磁盘剩多少会触发驱逐」「API 延迟多高算异常」「Pending 的 Pod 怎么列出来」这些可操作的判据摆清楚。对已经有一套 Prometheus 的团队，它的价值在于帮你核对监控面板的覆盖面；对还没起步的团队，它给出的是一条从 `kubectl top` 到 Kube-State-Metrics 的最小可行路径。

---

Kubernetes 指标反映集群活动。管理 Kubernetes 集群、节点与应用都需要它们。没有指标，定位问题和提升性能都会变得更困难。

本文将解释 Kubernetes 指标是什么、你需要了解哪些类别，以及如何采集它们。

## 什么是 Kubernetes 指标？

Kubernetes 指标是反映 Kubernetes 环境中各对象运行状况的信息。它们之所以关键，是因为没有它们就很难在问题伤及应用之前发现并解决。指标让你看到集群的整体表现。

## Kubernetes 指标的类别

Kubernetes 会产生不同的指标，帮助你理解不同系统层次上的性能表现。以下是常见的几类：

### 集群指标

在 Kubernetes 中，集群指的是运行你应用的完整环境。它包含控制面（API Server、scheduler、controller manager 等）、节点（虚拟机或物理服务器）以及 Pod/工作负载（运行你程序的容器）。

因此集群指标是控制面、节点与 Pod/容器指标的总和。它们提供与整个 Kubernetes 集群的健康度、性能与资源使用相关的数据。

#### 1. 节点 CPU 资源用量

它告诉你集群节点消耗了多少 CPU 容量，相对于可用容量而言。把集群中所有节点的 CPU 消耗加总，就能得到集群的 CPU 总用量。每个节点的 CPU 算力是固定的。持续观察这个指标，可以判断节点是过载、均衡还是利用不足。

#### 2. 节点内存用量

它表示节点上所有进程正在使用的内存（RAM）量，这些进程包括 kubelet、容器运行时、运行中的 Pod 以及系统服务。内存用量中几个重要的组成部分：

- 工作集内存（Working set memory）：进程正在活跃使用、无法回收的内存。
- 缓存内存（Cache memory）：文件系统缓存，在需要时可以被回收。
- RSS（Resident Set Size，常驻内存集）：实际占据 RAM 的那部分内存。

监控节点内存用量有助于避免集群资源耗尽——资源耗尽会导致 Pod 被终止并从节点上移除，或者应用崩溃。

#### 3. 节点磁盘用量

当磁盘使用超过某个点——比如剩余空间不足 10–15%——kubelet 会赶走一个 Pod 来腾出空间。

节点磁盘用量表示集群中每个节点在硬盘上占用的空间量。如果磁盘空间耗尽，节点上可能一个 Pod 都不剩。

{{< figure src="/images/posts/cncf/1435-understanding-kubernetes-metrics-best-practices-for-effective-monitoring/01-metric-layers.svg"
    caption="同一套集群的四层指标视角：集群层看整体水位，控制面层看决策链路是否跟得上，节点层决定 Pod 的存活与驱逐，Pod 层定位到具体工作负载。" >}}

### 节点指标

在 Kubernetes 集群中，节点指标提供了大量关于节点健康度与资源使用的信息。

监控单个节点有助于排查特定节点上的问题。Node CPU Usage 与 Node Memory Consumption 这类指标显示一个节点用掉了多少 CPU 与内存。

其他节点指标包括：

#### 1. 磁盘 I/O 与可用磁盘空间

磁盘 I/O 衡量节点存储设备上的读写速率，可用磁盘空间则显示节点文件系统上剩余的容量。

高磁盘 I/O 会拖慢执行大量读写任务的工作负载，造成延迟。同时，磁盘空间耗尽可能触发 Pod 驱逐或节点故障。

#### 2. 网络带宽用量

它显示节点的网络接口每秒发送与接收的数据量。网络问题会影响 Pod 之间、节点之间以及节点与外部服务之间的通信，造成延迟或超时。

### 控制面指标

控制面指标反映控制面的有效性。先澄清一点，Kubernetes 有两个主要部分：

- 控制面：大脑（决定什么该跑在哪里）
- 节点：工人（真正运行你的应用与容器）

控制面承载 Kubernetes 的决策与集群运行能力。它调度你的程序（也就是 Pod），监控集群健康度，并向工作节点下发指令。

跟踪控制面指标有助于发现 API Server、scheduler 与各 controller 等关键服务的问题，确保集群的可靠性与响应能力。

#### 1. API Server 请求延迟

它指 Kubernetes API Server 响应客户端查询所花的时间，这些查询包括列出节点、部署对象、获取 Pod 信息。它反映了请求与响应的耗时。

假设列出所有 Pod 的请求通常耗时 100 毫秒。如果延迟涨到 2 秒，服务器可能正因过载而变慢。

过长的 API 请求耗时意味着控制面迟缓，这会让整个集群的响应能力下降。

> 💡 **译注**：100ms → 2s 这个对比值得记住，因为 API Server 延迟是「雪崩的第一块砖」。controller、scheduler、kubelet 全都通过 watch/list 与它交互；一旦 API Server 变慢，各控制器的调谐循环（reconcile loop）就会被拉长，表现为「滚动更新卡住」「Pod 迟迟不调度」，而这些表象通常不会出现在 API Server 自己的日志里。看到这类症状先去查 `apiserver_request_duration_seconds`，比挨个组件排查要快。

#### 2. Scheduler 队列长度

它显示有多少 Pod 正在等待被调度到节点上。监控队列长度有助于早期发现资源短缺或 scheduler 性能问题。

如果原本通常很小的 scheduler 队列长度突然涨到 50 以上，集群可能在资源分配或配置上出了问题。

队列长度过大导致的部署延迟与扩缩容延迟，会损害可用性与用户体验。

### Pod 指标

Pod 指标是关于运行中 Pod 的性能数据。Kubernetes Monitoring 帮助你尽早发现问题、知道何时该扩容，并在用户察觉之前让一切平稳运行。

除了 CPU 用量与内存消耗，以下是 Pod 指标的其他例子。

#### 1. Pod 重启次数

它显示一个 Pod 的容器因崩溃、失败或资源不足而重启了多少次。如果重启频繁发生，问题可能出在应用或资源上。

#### 2. Pending Pod 数量

它显示有多少 Pod 处于 pending 状态。Pending 的 Pod 是仍在等待被调度到节点上的 Pod。它们在等 Kubernetes scheduler 为它们找到一个合适的节点。

Pod 处于 pending 的原因可能包括：

- 可用资源不足
- 调度问题
- 镜像问题

运行 **`kubectl get pods --field-selector=status.phase=Pending`** 可以拿到等待调度的 Pod 列表。

#### 3. Pod 状态

Pod 状态显示 Pod 当前的状况或健康度，表明它是平稳运行还是遇到了问题。常见的 Pod 状态包括：

- Pending：Pod 已被 Kubernetes 接受，但它的节点操作尚未被调度。
- Running：Pod 已被分配到节点，且至少有一个容器在运行。
- Succeeded：Pod 中所有容器都成功结束。
- Failed：一个或多个容器以错误状态终止。
- Unknown：由于通信不畅，Kubernetes 无法确定 Pod 的状况。

如果你运行这条命令：

```
kubectl get pods
```

就会看到 Pod 列表及其状态。

## 如何在 Kubernetes 中采集指标

你需要 Kubernetes 监控工具来采集、处理、有时还要存储信息以便分析，因为 Kubernetes 默认并不存储所有指标。

### Metrics Server

Metrics Server 采集 Kubernetes 中节点与 Pod 的 CPU 和内存指标。它向其他组件提供实时资源用量数据，而不做长期存储。

Metrics Server 从每个节点上的 kubelet 采集资源用量数据，并通过 Kubernetes API 暴露聚合后的指标。它每 15 秒采集一次数据，以提供近乎实时的资源利用率。

下面是设置 Metrics Server 的步骤：

**1. 用 kubectl 命令安装 Metrics Server**

```
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

这会创建所需的 Deployment、ServiceAccount、角色与绑定。

2. 运行 **`kubectl get deployment metrics-server -n kube-system`** 验证安装

这会确认它正在运行且有可用的 Pod。

3. 然后就可以查看节点与 Pod 的指标了：节点用 `kubectl top node`，跨所有 namespace 的所有 Pod 用 `kubectl top pod -A`（原文在此处附有这两条命令，页面抓取时未能保留，命令内容按官方文档补注）。

### cAdvisor

Container Advisor，即 cAdvisor，实时采集 Pod 与容器的资源消耗数据。

由于 cAdvisor 内嵌在 kubelet 中，它会在每个节点上自动采集容器级数据。kubelet 的端点暴露的指标可以与 Prometheus 配合，用来构建仪表盘与分析数据。

### Kube-State-Metrics

这个工具监控 Kubernetes 的节点、namespace、Deployment 与 Pod。它跟踪集群状态、配置与健康度，使监控系统能够采集指标用于可视化、告警与分析。

以下是安装方式：

**1. 通过 Helm 安装**

首先，添加 Prometheus 社区的 Helm 仓库：

```
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
```

在集群中安装 Kube-State-Metrics：

```
helm install kube-state-metrics prometheus-community/kube-state-metrics
```

这会自动创建所需的 Deployment、ServiceAccount 与权限。

**2. 用 YAML manifest 手动安装**

应用 GitHub 仓库中提供的官方 Kube-State-Metrics manifest：

```
kubectl apply -f https://github.com/kubernetes/kube-state-metrics/releases/latest/download/kube-state-metrics-standalone-release.yaml
```

这会把 Kube-State-Metrics 部署到你的集群中。你可以接着确认它是否在运行（原文此处附了一条校验命令，页面抓取时未保留）。

{{< figure src="/images/posts/cncf/1435-understanding-kubernetes-metrics-best-practices-for-effective-monitoring/02-collection-path.svg"
    caption="三类采集器的取数入口完全不同：Metrics Server 走 kubelet 的 Summary API 并汇总暴露，cAdvisor 内嵌在 kubelet 内直接暴露容器指标，Kube-State-Metrics 只 watch API Server 中的对象状态。" >}}

### 结论

指标帮助你检查 Pod、节点与集群。它们让你能够持续关注工作负载的健康度与状态，尽早发现问题，并确保应用运行良好。

*如果想了解指标能揭示哪些问题的背景，可以阅读我们的博客*[*《Kubernetes Troubleshooting Techniques》*](https://middleware.io/blog/kubernetes-troubleshooting-techniques/)*。*

## 总结

- **分层看指标，别平铺**：集群层的容量水位、控制面层的决策延迟、节点层的存活条件、Pod 层的具体故障，是四种不同的问题，混在一张面板上只会互相淹没。
- **硬阈值要背下来**：磁盘剩余 10–15% 触发驱逐、scheduler 队列 50+ 属于异常、API 请求从 100ms 涨到 2s 属于过载。这些数字让「感觉有点慢」变成可判定的告警。
- **三件套分工不同**：Metrics Server 供 `kubectl top` 与 HPA 用（实时、短窗口），cAdvisor 提供容器级资源消耗，Kube-State-Metrics 提供对象状态（期望态与实际态的差异）。缺任何一块，排障时都会瞎一只眼。
- **Kubernetes 不是存储**：默认不保留历史指标，所以「查一下昨天的 CPU」这件事必须由 Prometheus 之类的时序库来回答，而非 API Server。
- **Pending 是最值得盯的单一信号**：它同时编码了资源不足、调度约束与镜像拉取三类问题，数量一涨，往往意味着用户侧已经感知到延迟。
