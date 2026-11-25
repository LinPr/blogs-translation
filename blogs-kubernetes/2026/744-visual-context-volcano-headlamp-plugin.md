# 用 Headlamp 更快地查看 Volcano 工作负载

> 原文标题：Inspect Volcano workloads faster with Headlamp
> 原文链接：https://kubernetes.io/blog/2026/06/25/visual-context-volcano-headlamp-plugin/
> 发布日期：2026-06-25
> 原文作者：Mahmoud Magdy（independent）

---

## 核心要点

- Volcano 插件把 Volcano 的三类核心资源——Job、Queue、PodGroup——以独立的列表与详情视图搬进 Headlamp 侧边栏，排障时不必在 `kubectl` 与 Volcano CLI 之间来回跳。
- 它的价值在**关系可视化**：map view 一次呈现 Job → PodGroup → Pod 以及所在 Queue 的关联，工作负载 pending 时能直接看出卡在哪一环。
- Job 详情页聚合了任务明细、Pod 状态、关联 Queue/PodGroup 链接、conditions 与 events，并支持 **Suspend** / **Resume** 与在页面内直接查看 Job 日志（单 Pod / 全 Pod、容器选择、previous logs、timestamps、follow）。
- Queue 页展示 capacity、已分配资源、deserved 与 guaranteed resources、reservation 明细与子队列——这些字段正是判断「资源被谁占着、被什么限制住」的关键。
- 插件不替代 `kubectl` 或 Volcano CLI：自动化与脚本仍走 CLI，插件改善的是交互式排障。

## 导读

Kubernetes 原本是按长跑服务设计的：Pod 起来后长期在线。批处理、AI/ML 与 HPC 负载的行为不一样——作业动态到达、争抢有限资源，而且往往要多个 worker 同时启动才能开始干活。Volcano 用队列、优先级、配额和 gang scheduling 补上这层调度语义，代价是多出几类新资源，排障时得在它们之间反复横跳。这篇介绍 Headlamp 的 Volcano 插件：把 Job、Queue、PodGroup 和它们的关系收进一个 UI。读完你会知道它补上了哪些视图、哪些场景最省事，以及它还差什么。

[Volcano](https://volcano.sh/) 是面向 Kubernetes 的云原生批处理调度器，为高性能计算、AI/ML 以及其他批处理负载而构建。

[Headlamp](https://headlamp.dev/) 是一个可扩展的 Kubernetes Web UI。借助插件系统，Headlamp 能呈现内置 Kubernetes 资源之外的 API 与工作流。Volcano 插件把 Volcano 的核心资源带进 Headlamp，让你在一个地方查看工作负载状态、队列行为和 gang scheduling 细节。

Kubernetes 最初是围绕长跑服务设计的，应用被预期启动后长期保持可用。批处理、AI/ML 与 HPC 负载往往表现不同：作业动态到达、争抢有限资源，而且可能需要多个 worker 同时启动才能开始做有用的工作。

Volcano 用队列、优先级、配额和 gang scheduling 这类概念扩展 Kubernetes。它不把每个 Pod 独立对待，而是把作业视为一个整体，并考虑它推进所需的资源来调度。

为了让这类工作负载更易运维与排障，Volcano 插件把这份调度上下文直接带进了 Headlamp。

观看这段短视频，了解 Volcano 插件在 Headlamp 中的样子：

## 可视化上下文让团队更快理解 Volcano 的 Job、Queue 与 PodGroup

使用 Volcano 时，理解一个批处理负载往往意味着在多个相关资源之间移动：你可能先从 Job 开始，接着看关联的 PodGroup，查看它背后的 Pod，检查 Queue，最后再回到 Job。用 `kubectl` 和 Volcano CLI 这类工具当然都能做到，但很快就会变得碎片化。

Headlamp 的 Volcano 插件把关键资源聚到同一个 UI 里，让这个工作流更顺手。你不必再手工重建关系，可以直接在 Job、Queue、PodGroup、Pod 与事件之间跳转。

Volcano 在 Kubernetes 核心对象之上引入了自己的资源：

Job
:   把一个批处理负载描述为一组 task，以及这些 task 创建出来的 Pod。

Queue
:   用配额和优先级在团队或负载之间划分集群容量。

PodGroup
:   把一组 Pod 绑定在一起，让调度器能把它们当作单个单位来做 gang scheduling。

插件把这三类资源都直接呈现在 Headlamp 中，在侧边栏的 Volcano 分区下为每一类提供专门的列表与详情视图。

{{< figure src="/images/posts/kubernetes/744-visual-context-volcano-headlamp-plugin/01-resource-graph.svg" caption="Volcano 的资源关系：Job 通过 PodGroup 把一组 Pod 绑成调度单位，PodGroup 从 Queue 那里取得配额与优先级，只有整组成员都能落位时 gang scheduling 才放行。" >}}

## Job：负载状态、操作与日志

Job 视图是插件体验的中心。在列表视图中，你能快速掌握一个负载的基本情况，包括状态、所属队列、running 与 minimum-available 的对比值、task 数量以及 age。

详情视图更进一步，把调试 Job 时通常需要的信息都摊开：task 明细、Pod 状态、关联的 Queue 与 PodGroup 链接、conditions、events 等。插件把这些上下文留在一页里，省掉了在多个 CLI 命令之间跳转。

Job 页面还会在状态合适时提供受支持的生命周期操作，包括 **Suspend** 与 **Resume**，因此可以直接从 UI 操作 Job。

另一个有用的补充是直接的 **Job 日志**入口。你可以在 Job 详情页内打开该 Volcano Job 所创建 Pod 的日志，而不必离开页面。日志查看器同时支持单 Pod 与全 Pod 视图，以及容器选择、行数、previous logs、timestamps、follow 等常见日志控制。

## Queue：调度容量与资源上下文

Queue 视图远不止几个顶层字段。它通过展示 capacity、已分配资源、deserved 与 guaranteed resources、reservation 明细、子队列等，帮你理解资源是如何被分配和约束的。

这让 Queue 页面在理解「资源如何跨队列共享与受限」时有用得多。

## PodGroup：gang scheduling 状态与阻塞原因

PodGroup 是理解 Volcano gang scheduling 的核心，插件让这份状态更易检查。PodGroup 视图会突出显示进度、conditions、最小资源需求等。

这也让你更清楚地判断：一个负载是不是因为尚未满足「整组一起运行」所需的调度条件而被阻塞。

## Map view：Job、Queue、PodGroup 与 Pod 一屏之内

map view 展示 Volcano 资源之间如何连接。你不必逐个检查资源，而是能看出 Job、PodGroup、Queue 与 Pod 彼此的关联。

当负载处于 pending 或没有按预期推进时，这一点尤其有用。图里可以显示 Job、它关联的 PodGroup、为该负载创建的 Pod，以及围绕它的 Queue 上下文。warning 与 error 状态也让需要关注的资源更容易被找出来。

## 为什么它要和 CLI 工具并用

插件并不打算取代 `kubectl` 或 Volcano CLI。它们在自动化、脚本和原始对象检查上依然重要。插件改善的是交互式排障体验：更快发现关联资源、理解结构化的详情页，以及在不频繁切换工具的前提下从调度状态走到运行时输出。

> 💡 **译注**：为什么 gang scheduling 需要专门的可视化？gang scheduling 的语义是「全有或全无」——一组 Pod 要么全部拿到资源一起启动，要么整体等待，否则会退化成互相死锁。这意味着排障的关键信息不在单个 Pod 上，而在「组」和「队列」两个层面：组内还差几个 Pod 没落位、Queue 的 deserved/guaranteed 是否已被别的负载占满。CLI 一次只能看一类对象，把这些关系串起来要靠人脑；map view 的价值正是把这一步自动化。

## 下一步

这项工作把 Volcano 的主要工作流派进了 Headlamp，包括 Job、Queue、PodGroup 与 map view。未来的可能方向包括 Prometheus 集成、更丰富的调度洞察，以及跨 Volcano 负载的、更偏工作流视角的可见性。

## 试用并反馈

试用插件：

1. 安装 Headlamp。
2. 从 Headlamp UI 打开 Plugin Catalog。
3. 搜索 Volcano。
4. 安装 Volcano 插件。
5. 把 Headlamp 连接到已安装 Volcano 的 Kubernetes 集群。

如果你有想法、功能需求或 bug 报告，请在 [Headlamp plugins 仓库](https://github.com/headlamp-k8s/plugins)开 issue。来自真实 Volcano 用户的反馈会帮助塑造下一步方向。

## 总结

- **先理解资源模型，再看 UI**：Job 描述负载，PodGroup 把 Pod 绑成调度单位，Queue 提供带配额的容量池；三者串起来才是 Volcano 的调度语义。
- **排序检查顺序**：负载卡住时按「Queue 的 available 是否足额 → PodGroup 的最小组资源是否满足 → Pod 是否被创建」这条链路排查，比逐个 Pod 看事件高效。
- **留着 CLI**：自动化、批量脚本与原始对象检查仍用 `kubectl` 和 Volcano CLI，插件只覆盖交互式排障。
- **已知缺口**：目前没有原生 Prometheus 集成与更细的调度洞察，容量趋势仍需自己看监控。
- **本质收益是减少上下文重建**：把分散在多个 CLI 调用里的关联关系一次画出来，这才是它省下的时间。
