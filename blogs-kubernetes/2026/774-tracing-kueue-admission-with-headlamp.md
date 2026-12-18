# 我的 Kubernetes Job 为什么还在 Pending？用 Headlamp 追 Kueue 准入

> 原文标题：Why Is My Kubernetes Job Still Pending? Tracing Kueue Admission with Headlamp
> 原文链接：https://kubernetes.io/blog/2026/10/14/tracing-kueue-admission-with-headlamp/
> 发布日期：2026-10-14
> 原文作者：Utkarsh Raj (LFX Mentee, CNCF), René Dudfield (Microsoft), Kevin Hannon (Red Hat)

---

## 核心要点

- 在 Kueue 管理的集群里，Job 长时间 suspended 且没有 Pod、没有日志，往往**不是调度失败**，而是 Kueue 还没准入——先问「Workload 被准入了吗」，再问「Pod 为什么 Pending」。
- Headlamp 的 [Kueue 插件](https://github.com/headlamp-k8s/plugins/tree/main/kueue) `0.1.0-alpha` 提供 `v1beta2` 的 Cohort、ClusterQueue、LocalQueue、ResourceFlavor、Workload 只读视图，把过去要拼好几条 kubectl 的排查路径变成可点击的关系链。
- 判断分支只有两条：Workload 未准入就留在 Kueue 视图里查 `QuotaReserved` / `Admitted` condition；`Admitted=True` 但 Pod 仍 `Pending`，就转到普通的 Job / Pod 视图查调度问题。
- 检查要点里的 quota 是**按 PodSet 汇总**的：`parallelism: 3`、每 Pod 一个 CPU 的 Job 向 Kueue 要的是 3 个 CPU 和 3 个 Pod 槽位，只看单个 Pod 模板会低估需求。
- 文中的示例场景是配额不足：ClusterQueue 只有 2 个 CPU 和 2 个 Pod 槽位，Workload 要 3 个，于是 Job 一直 suspended，condition message 直接指出 quota 不够。
- 插件不替代 `kubectl` / `kueuectl`：脚本与 GitOps 仍该用命令行，插件替代的是「交互式排查时那些没有 UI 的重复跳转」。

## 导读

这是一篇把「为什么我的 Job 还不跑」拆成可执行检查清单的实操文章。它先划清 Kueue 准入与 kube-scheduler 调度的边界，再沿着 Headlamp 里 Kueue 插件的链接把 Workload → LocalQueue → ClusterQueue → ResourceFlavor / Cohort 一路走完，最后给出一份九步清单和一张与命令行对照的表。文章写得很克制：插件目前只是 `0.1.0-alpha` 的只读视图，不做任何写操作，也不臆造新状态——它读的就是同一批 Kubernetes API 对象。

---

你提交一个 [Kubernetes Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/)，然后等它的 Pod 出现。一分钟过去，又一分钟。Job 仍是 suspended，没有应用日志，甚至可能连一个可以检视的 Pod 都没有。

在 [Kueue](https://kueue.sigs.k8s.io/) 管理的集群里，这可以完全正常。Kueue 可能还在判断这个 Job 能否使用所请求的资源。真正有用的问题不只是「Pod 为什么 Pending」，而首先是「Kueue 准入这个 Workload 了吗」。

[Headlamp 的 Kueue 插件](https://github.com/headlamp-k8s/plugins/tree/main/kueue)把这场调查搬进了 Headlamp UI。你不必再用好几条命令和一大堆 YAML 对象去重建准入路径，而是可以从 Workload 开始，读它的 condition message，然后顺着链接走过 LocalQueue、ClusterQueue、ResourceFlavor 和 Cohort。

本文就沿这条 Headlamp 优先的路径走。命令行只出现在一小段可选的复现章节里。

## 开始之前

你需要一个[安装了 Kueue](https://kueue.sigs.k8s.io/docs/installation/) 的 Kubernetes 集群、一个 [Headlamp 安装](https://headlamp.dev/docs/latest/installation/)，以及 [`0.1.0-alpha` Kueue 插件](https://github.com/headlamp-k8s/plugins/tree/main/kueue/0.1.0-alpha)。你的 Kubernetes 身份必须被允许读取本文用到的 Kueue 资源。

这个 alpha 版本为 Kueue `v1beta2` 的 Cohort、ClusterQueue、LocalQueue、ResourceFlavor 和 Workload 提供只读视图。它没有自己的创建、编辑、停止、恢复或删除流程。在你权限允许的地方，Headlamp 仍照常提供标准的 YAML 与资源操作。

## 第一步：把准入和 Pod 调度分开

Kueue 和 Kubernetes 调度器回答的是不同的问题。

- **Kueue 准入**：考虑队列策略、配额、ResourceFlavor、准入检查（admission check）和其他在等待的 Workload，这个 Workload 现在应该开始吗？
- **Pod 调度**：Workload 被准入、Job 恢复之后，哪些节点能跑它的 Pod？

这条边界决定了调查方向。如果 Workload 没被准入，就留在 Headlamp 的 Kueue 部分。如果它被准入但 Pod 仍是 `Pending`，就转到 Headlamp 常规的 Job 与 Pod 视图，去检视调度器事件。

下图就是这条准入链路：

![Kueue 准入链路：Job 被 Kueue 包成 Workload，Workload 经命名空间的 LocalQueue 指向集群级的 ClusterQueue，ClusterQueue 再按 ResourceFlavor 和 Cohort 解释配额；Headlamp 插件把这条关系链做成可点击的跳转。](/images/posts/kubernetes/774-tracing-kueue-admission-with-headlamp/01-admission-chain.svg)

## Headlamp 优先的排查路径

最快的调查从 Workload 开始，而不是从 shell 开始。

## 第 1 步：打开 Workloads 视图

在 Headlamp 中打开 **Kueue → Workloads**。选中包含该 Job 的命名空间，然后找到为它创建的 Workload。

Kueue 会创建一个 [Workload](https://kueue.sigs.k8s.io/docs/concepts/workload/) 来表示 Job 的资源请求与准入状态。在这个 alpha 插件里，owner reference 以 `Kind/name` 文本形式显示，暂时还不能点击。Workload 的名字通常包含 Job 名，所以命名空间过滤加表格搜索是最简单的定位方式。

在打开详情页之前，列表本身已经能给出有用的第一轮扫描：

- LocalQueue
- 优先级与优先级类（priority class）
- active 状态
- admitted 状态
- completion 状态
- 可读的当前状态，如 `Admitted`、`Finished` 或 `Inadmissible`
- 存在时长

如果找不到匹配的 Workload，在继续之前先检查三件事：选中的命名空间是否正确、Job 是否提交到了某个 LocalQueue、以及你的 Kubernetes 账号能否列出 Workload。插件会做权限检查，在当前身份无法读取某个资源时显示权限提示信息。

## 第 2 步：读状态、condition 和事件

打开 Workload。先看它的当前状态和 [conditions](https://kueue.sigs.k8s.io/docs/tasks/troubleshooting/troubleshooting_jobs/#is-my-job-admitted)，而不是先看完整的 YAML。

做准入排查时，最重要的 condition 类型是 `QuotaReserved` 和 `Admitted`。

- `Admitted=True` 表示 Kueue 已准入该 Workload。Job 可以恢复，所以剩下仍 `Pending` 的 Pod 属于调查里的调度分支。
- `QuotaReserved=False` 且原因是 `Pending` 之类，表示 Kueue 还没有预留配额。condition message 会说明是什么阻止了预留。
- `Inadmissible` 状态表示该 Workload 当前无法装进现有的队列配置。缺失的 covered resource、不合适的 ResourceFlavor、被停止的队列，或者准入检查，都可能把你带到这个状态。

例如，condition message 可能报告 Kueue 无法分配 ResourceFlavor，因为 ClusterQueue 的 CPU 配额不足。这条消息就是「我的 Job 为什么还 Pending」的第一个真正答案。Headlamp 旅程的余下部分则在解释它背后的配置。

同时检查 **Events** 部分。condition 描述当前状态；事件有助于看清最近发生了什么变化、Kueue 尝试过什么。

## 第 3 步：把 Workload 的请求与它的分配结果对比

留在 Workload 详情页，检查 PodSet 与资源请求。插件会显示 Kueue 一起评估的 Pod 数量、CPU、内存以及其他资源。

这一点很关键，因为一个 `parallelism: 3`、每个 Pod 请求一个 CPU 的 Job，向 Kueue 要的是总共三个 CPU。只看单个 Pod 的模板会低估这个 Workload。

如果配额已经被预留，同一个页面还会显示分配到的 ClusterQueue、ResourceFlavor 以及已准入的资源用量。如果这些准入分配信息不存在，说明 Workload 还没走到那一步。

在我们的例子里，Workload 请求：

- 三个 Pod
- 总共三个 CPU
- 总共 600 MiB 内存

下一个问题是这个请求从哪个入口进入 Kueue。

## 第 4 步：顺着 LocalQueue 链接走

使用 Workload 详情页上的 [LocalQueue](https://kueue.sigs.k8s.io/docs/concepts/local_queue/) 链接。LocalQueue 是 Job 使用的命名空间级入口，它把命名空间内的 Workload 连到一个集群级的 ClusterQueue。

LocalQueue 页面显示：

- 它的命名空间与所连接的 ClusterQueue
- 停止策略与当前状态
- pending、reserving 和 admitted 的 Workload 计数
- Kueue conditions 与 Kubernetes events
- 同命名空间内的相关 Workload

这个页面回答两个实际问题：Job 进的是你预期的那个队列吗，以及它是那里唯一在等待的 Workload 吗？

如果 LocalQueue 处于 inactive 或被停止状态，那可能已经解释了等待的原因。如果它是 active 的，就顺着链接进入 ClusterQueue，检视它背后的容量。

## 第 5 步：检视 ClusterQueue 的容量与用量

[ClusterQueue](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/) 表示可供一个或多个 LocalQueue 使用的集群级配额与准入策略。

在它的 Headlamp 详情页上，把 Workload 请求与这些内容对比：

- covered resources
- 每个 ResourceFlavor 的 nominal quota
- 当前预留与用量
- 借入（borrowing）与借出（lending）上限
- pending、reserving 和 admitted 的 Workload 计数
- 队列策略（queueing strategy）与停止策略
- 抢占、公平共享（fair-sharing）、flavor fungibility 与准入检查设置
- Kueue conditions 与 Kubernetes events

对本文的示例来说，ClusterQueue 提供的 nominal quota 是两个 CPU 和两个 Pod 槽位，而 Workload 各要三个。condition message 和 ClusterQueue 页面现在讲的是同一个故事：Workload 装不下，所以 Kueue 让 Job 保持 suspended。

这是准入容量问题，它并不能证明 kube-scheduler 没能找到节点。

## 第 6 步：需要时检查 ResourceFlavor 与 Cohort

配额不一定只有一个池子。[ResourceFlavor](https://kueue.sigs.k8s.io/docs/concepts/resource_flavor/) 可以通过节点标签、污点、容忍和拓扑设置来表示某一类算力。当 condition 提到 flavor 分配，或 Workload 需要特定硬件类别（比如 GPU 节点）时，用 ClusterQueue 页面上的 ResourceFlavor 链接进去。

如果该 ClusterQueue 属于某个 [Cohort](https://kueue.sigs.k8s.io/docs/concepts/cohort/)，也顺着那个链接走。Cohort 让多个 ClusterQueue 共享闲置配额。Headlamp 页面会显示父 Cohort 与子 Cohort、成员 ClusterQueue、所引用的 ResourceFlavor、资源组、借入与借出上限，以及公平共享信息。

这些页面帮助回答一个更微妙的问题：这个 Workload 被卡住，是因为队列本身没有配额、因为借不到足够的配额，还是因为没有合适的 flavor 可以分配？

## 不离开 Headlamp 我们就能知道的

对这个示例中 pending 的 Job，UI 给了我们完整的解释：

1. Workload 没有被准入。
2. 它的 `QuotaReserved` condition 为 false，消息指向配额不足。
3. Workload 请求三个 CPU 和三个 Pod 槽位。
4. 它的 LocalQueue 是 active 的，并指向预期的 ClusterQueue。
5. ClusterQueue 只提供两个 CPU 和两个 Pod 槽位。
6. 因此 Kueue 让 Job 保持 suspended，直到配额可用或队列配置改变。

重要的不是 Headlamp 发明了新状态。它读取的是与其他客户端相同的 Kubernetes API 对象，然后把这些相关资源和人可读的值放进同一条连通的调查路径里。

下图是这个判断的分叉点：

![先分清是哪一段卡住：Kueue 只决定「能不能开始」，一旦 Admitted=True，剩下的 Pending 就该到 Job/Pod/节点的调度信息里找原因，两边混着查是最常见的误区。](/images/posts/kubernetes/774-tracing-kueue-admission-with-headlamp/02-two-branches.svg)

## 如果 Workload 已被准入，就切换视图

假设 Workload 详情页显示 `Admitted=True`，但应用仍未运行。Kueue 已经完成了它那部分决策。请在 Headlamp 标准的 Kubernetes 视图里继续：

1. 打开 **Workloads → Jobs**，检视 Job 状态与事件。
2. 打开 **Workloads → Pods**，按 Job 名或命名空间过滤。
3. 选中一个 `Pending` 的 Pod，读它的 **Events** 部分。

在这个阶段，要找的是调度器关心的问题，比如节点容量不足、[节点亲和](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/)、[污点与容忍](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)、拓扑约束、PersistentVolume 绑定，或者镜像拉取失败。

这条交接规则是本文最有用的一条排查原则：

- 未准入：在 Headlamp 里调查 Kueue 资源。
- 已 `Admitted` 但 Pod 仍 `Pending`：在 Headlamp 里调查 Job、Pod、节点和调度器信息。

## 可重复使用的 Headlamp 清单

下一个 Job 起不来时，走这条短路径：

1. 打开 **Kueue → Workloads** 并选中正确的命名空间。
2. 找到与该 Job 关联的 Workload。
3. 检查可读状态、`Admitted` 与 `QuotaReserved` condition。
4. 读 condition message 与最近的事件。
5. 把 PodSet 的资源请求与任何准入分配结果对比。
6. 顺着 LocalQueue 链接确认它的状态和 ClusterQueue。
7. 顺着 ClusterQueue 链接对比配额、预留、用量与策略。
8. 当消息指向 flavor 选择或共享配额时，检视 ResourceFlavor 或 Cohort 细节。
9. 如果已准入，转到 Headlamp 的 Job 与 Pod 视图。

## 这场调查里 Headlamp 替代了什么

插件并不替代 `kubectl` 或 [`kueuectl`](https://kueue.sigs.k8s.io/docs/reference/kubectl-kueue/) 在脚本、精确对象输出和变更上的作用。它替代的是交互式调查中那些重复的、没有 UI 的跳转。

| 问题 | Headlamp 路径 | 命令行等价物 |
| --- | --- | --- |
| Workload 被准入了吗？ | **Kueue → Workloads → 状态与 conditions** | `kubectl describe workload <workload-name> -n <namespace>` |
| 它进了哪个 LocalQueue？ | **Workload → 链接的 LocalQueue** | `kubectl get localqueue <localqueue-name> -n <namespace> -o yaml` |
| 哪个 ClusterQueue 提供配额？ | **LocalQueue → 链接的 ClusterQueue** | `kubectl get clusterqueue <clusterqueue-name> -o yaml` |
| 哪个 flavor 或共享配额相关？ | **ClusterQueue → ResourceFlavor 或 Cohort** | `kubectl get resourceflavor <flavor-name> -o yaml` 或 `kubectl get cohort <cohort-name> -o yaml` |
| 准入之后发生了什么？ | **Workloads → Jobs 与 Pods → events** | `kubectl describe job <job-name> -n <namespace>` 或 `kubectl describe pod <pod-name> -n <namespace>` |

对脚本和 GitOps 工作流来说，命令行仍是正确的工具。而对一个在问「这个为什么还在等」的人来说，连通的 Headlamp 路径通常读得更快。

> 💡 **译注**：为什么 Kueue 场景特别容易误判？因为 Job 用了 `suspend` 机制——Kueue 在准入前会主动把 Job 挂起，此时 Pod 根本不会被创建。于是 `kubectl get pods` 什么都没有、`kubectl describe job` 只看到 suspended，看起来像调度器没反应，实际是准入这一层还没放行。把「有没有 Workload」「Workload 的 condition」作为第一查询点，就能跳过整段无效的调度排查。

## 可选：复现这个 pending 场景

插件仓库包含用于本地测试的 [Cohort、ClusterQueue、LocalQueue、ResourceFlavor 与 Job 示例清单](https://github.com/headlamp-k8s/plugins/tree/main/kueue/test-files/deploy)。把这些示例应用到一个已安装 Kueue 的集群，然后在 Headlamp 里打开 Kueue 部分。

要复现本文所用的特定配额不匹配，请配置一个有两个 CPU 和两个 Pod 槽位的 ClusterQueue，然后提交一个包含三个 Pod、每 Pod 请求一个 CPU 的 Job。Job 进入它的 LocalQueue，Kueue 创建 Workload，而该 Workload 因为合并后的请求大于可用配额而保持 pending。

把这个环境与主流程分开是有意为之：资源配置好之后，调查本身就应该在 Headlamp 里进行。

## 当前 alpha 版本的局限

`0.1.0-alpha` 版本是对 Kueue 准入路径的初始只读视图。

- 插件不添加自己的创建、编辑、暂停、恢复或删除流程。
- Workload 的 owner reference 以文本显示，当前不可点击跳转。
- UI 受 Headlamp 所用身份的 Kubernetes 权限约束。
- 指标与可视化关系图属于后续可能的方向，而不是本版本的特性。

把这些限制讲清楚是有用的：这个插件当前的目的是让准入状态与资源关系更容易检视。

## 在 LFX Mentorship 期间开发

该插件是在 [CNCF LFX Mentorship](https://mentorship.lfx.linuxfoundation.org/) 2026 第二学期期间，用 TypeScript、React、Kubernetes API 和 Headlamp 的插件系统开发的。

Utkarsh Raj 在 René Dudfield（[@illume](https://github.com/illume)）和 Kevin Hannon（[@kannon92](https://github.com/kannon92)）的指导与评审下实现了这个插件。来自 Headlamp 和 Kueue 社区的反馈塑造了资源视图、状态呈现、导航、文档、测试以及首个 alpha 版本。

## 试用并反馈

浏览[插件源码与 README](https://github.com/headlamp-k8s/plugins/tree/main/kueue)、阅读 [`0.1.0-alpha` 发布文档](https://github.com/headlamp-k8s/plugins/tree/main/kueue/0.1.0-alpha)，或者在[发布 issue](https://github.com/headlamp-k8s/plugins/issues/1251) 里反馈。

如果按 Headlamp 路径走完之后，一个 pending 的 Workload 仍然难以解释，那正是能改进这个插件的那类反馈。

---

## 总结

- **先分层再排查**：Kueue 处理「现在该不该开始」（队列策略、配额、ResourceFlavor、准入检查），kube-scheduler 处理「跑在哪个节点」。不先分清这两层，就会在错误的层面浪费时间。
- **Job suspended 且无 Pod 是预期行为**：Kueue 在准入前不会创建 Pod，所以「没有 Pod」本身就是一条线索，而不是「调度器坏了」的证据。
- **quota 按 PodSet 汇总**：`parallelism: 3` 且每 Pod 一个 CPU 的 Job 要的是 3 个 CPU / 3 个槽位；忽略 PodSet 会系统性低估请求，从而误判「明明配额够」。
- **condition 是答案所在**：`QuotaReserved=False` 的消息会直接指出缺失的 covered resource、不合适的 flavor、被停止的队列或准入检查，比翻 YAML 快得多。
- **Headlamp 插件只是只读的连通视图**：`0.1.0-alpha` 覆盖 `v1beta2` 的五类资源，不做写操作、owner reference 还不可点击；脚本与 GitOps 仍应使用 `kubectl` / `kueuectl`。
- **一句话**：把「Workload 被准入了吗」作为第一问，能立刻把一类看起来像调度故障的问题归位到配额与队列配置上。
