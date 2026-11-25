# 用 Node Dashboard 可视化 Kubelet 性能

> 原文标题：Visualize Kubelet Performance with Node Dashboard
> 原文链接：https://kubernetes.io/blog/2016/11/visualize-kubelet-performance-with-node-dashboard/
> 发布日期：2016-11-17
> 原文作者：Zhou Fang（Google）

---

## 核心要点

- Kubernetes 1.4 引入 node performance dashboard（node-perf-dash.k8s.io），把 Kubelet 的行为拆到可观测的粒度上，供开发者优化代码、供集群维护者按 SLO 配置。
- Kubernetes 的两条核心 SLO：99% 的 API 调用在 1s 内返回；99% 的 Pod 及其容器（镜像已预拉取）在 5s 内启动。
- 1.4 之前只测集群级 SLO，容易受其他因素干扰；1.4 起把节点密度与资源消耗测试并入 e2e-node 测试集，资源数据由独立的 cAdvisor Pod 采集。
- 创建 105 个 Pod 的 99% 启动延迟在不同 build 之间波动接近 40s，追踪发现瓶颈不在创建容器，而在 status manager 更新 Pod 状态。
- 根因是 Kubelet 对 API server 的 QPS 限制（默认 5），导致状态回写排队；调高 QPS 后 "running" 曲线与 "pod_running" 收敛，说明此前 e2e 结果低估了 Kubelet 自身性能。
- 看板还支持任选两个 tracing probe 作为起止点，从而剔除状态更新开销、单独观察 Kubelet 内部某段代码的性能变化。

## 导读

这篇文章讲的是一个典型的「测出来的数字不可信」问题：大家都以为 Pod 启动慢是 Kubelet 创建容器慢，但把启动过程切成 8 个追踪点之后才看清，慢在最后一步——把状态写回 API server 时被 QPS 限流卡住了。作者介绍了 1.4 新增的节点级性能看板，以及它给出的三类视图：跨 build 的性能趋势、不同节点配置的对比、以及可下钻的时序与追踪。读完你会理解为什么「端到端 SLO」必须配合「分段追踪」才能定位问题，也会看到一条具体的排查链路：从 99% 延迟曲线异常，到发现 straggler 事件，再到定位 QPS 配置。

---

*说明：该 Node Performance Dashboard 已于 2019 年初随 `kubernetes/contrib` [仓库废弃](https://github.com/kubernetes-retired/contrib/issues/3007)一并下线，原文中的地址已不可访问。*

在 Kubernetes 1.4 中，我们引入了一个新的节点性能分析工具，叫做 *node performance dashboard*（节点性能看板），用于以丰富得多的细节可视化和探索 Kubelet 的行为。这个新特性让 Kubelet 开发者容易理解和改进代码性能，也让集群维护者能依据给出的服务等级目标（SLO）来设置配置。

**背景**

一个 Kubernetes 集群由 master 节点和 worker 节点组成。master 节点管理集群状态，worker 节点承担运行和管理 Pod 的实际工作。为此，每个 worker 节点上都有一个名为 [Kubelet](/docs/admin/kubelet/) 的二进制程序，它监视 Pod 配置的任何变更，并采取相应动作确保容器成功运行。Kubelet 的高性能——例如以低延迟收敛到新的 Pod 配置、以低资源消耗高效完成日常维护——对整个 Kubernetes 集群至关重要。为度量这一性能，Kubernetes 使用[端到端（e2e）测试](https://github.com/kubernetes/kubernetes/blob/master/docs/devel/e2e-tests.md#overview)持续监控带新特性的最新构建的基准变化。

**Kubernetes 的 SLO 由以下基准定义**：

- **API 响应性**：99% 的 API 调用在 1s 内返回。
- **Pod 启动时间**：99% 的 Pod 及其容器（镜像已预拉取）在 5s 内启动。

在 1.4 版本之前，我们只在集群层面度量并定义这些指标，这就带来了其他因素可能影响结果的风险。除此之外，我们还想要更多与性能相关的 SLO，例如特定机型上允许的最大 Pod 数，从而让你的集群达到最大利用率。为了正确地度量，我们希望引入一组只针对单个节点性能的隔离测试。此外，我们还希望从这些新测试中采集更细粒度的资源使用与 Kubelet 操作追踪数据。

**数据采集**

自 1.4 起，节点特定的密度与资源使用测试已加入 e2e-node 测试集。资源使用由一个独立的 cAdvisor Pod 度量，以便灵活设置监控间隔（与 Kubelet 内置的 cAdvisor 相比）。性能数据，例如延迟与资源使用的百分位数，记录在持久化的测试结果日志中。测试还会记录时间序列数据，例如 Pod 的创建时间、运行时间，以及实时资源使用。Kubelet 操作的追踪数据记录在它的日志里，与测试结果一同保存。

**Node Performance Dashboard**

自 Kubernetes 1.4 起，我们持续构建最新的 Kubelet 代码并运行节点性能测试。数据由我们的新性能看板收集，地址是 [node-perf-dash.k8s.io](http://node-perf-dash.k8s.io/)。图 1 给出了看板的预览。你可以从选择测试开始探索：既可以借助短测试名的下拉列表（区域 (a)），也可以逐项选择测试选项（区域 (b)）。测试详情显示在区域 (c)，包含来自 Ginkgo（Kubernetes 使用的 Go 测试框架）的完整测试名。然后在区域 (d) 选择节点类型（镜像与机型）。

**（原文图 1：在 node performance dashboard 中选择一个测试）**

"BUILDS" 页面展示了跨不同构建的性能数据（图 2）。图表包括 Pod 启动延迟、Pod 创建吞吐量，以及 Kubelet 与运行时（当时是 Docker）的 CPU/内存使用。这样一来，随着新特性合入，很容易监控性能随时间的变化。

**（原文图 2：跨不同构建的性能数据）**

**对比不同节点配置**

比较不同配置之间的性能总是很有意思，例如比较不同机型的启动延迟、不同 Pod 数量，或者比较承载不同 Pod 数量时的资源使用。看板提供了便捷的做法：点击测试选择菜单右上角的 "Compare it" 按钮（图 1 中的区域 (e)）。被选中的测试会被加入 "COMPARISON" 页面的对比列表，如图 3 所示。一系列构建的数据会被聚合为单个值以便对比，并以柱状图展示。

**（原文图 3：对比不同的测试配置）**

**时间序列与追踪：深入性能数据**

Pod 启动延迟是 Kubelet 的一项重要指标，尤其是在每节点创建大量 Pod 时。借助看板你可以看到延迟的变化，例如创建 105 个 Pod 时的变化，如图 4 所示。当你看到波动很大的曲线时，可能会以为这种差异来自不同的构建。然而，由于这里的测试是针对同一份 Kubernetes 代码运行的，我们可以得出结论：这种差异来自性能波动。对比 build #162 和 #173 的 99% 延迟，差异接近 40s，这非常大。为了深挖波动的来源，我们来看看 "TIME SERIES" 页面。

**（原文图 4：创建 105 个 Pod 时的 Pod 启动延迟）**

具体看 build #162，我们可以在 Pod 创建延迟图中看到绘制出的追踪数据（图 5）。每条曲线是「已到达某个追踪探针的 Pod 操作数量」的累积直方图。追踪 Pod 的时间戳要么来自性能测试采集，要么来自解析 Kubelet 日志。目前我们采集以下追踪数据：

- "create"（测试侧）：测试通过 API client 创建 Pod；
- "running"（测试侧）：测试通过 API server 观察到 Pod 处于运行状态；
- "pod_config_change"：Kubelet SyncLoop 检测到 Pod 配置变更；
- "runtime_manager"：runtime manager 开始创建容器；
- "infra_container_start"：Pod 的 infra 容器（即 pause 容器）启动；
- "container_start"：Pod 的容器启动；
- "pod_running"：Pod 处于运行状态；
- "pod_status_running"：status manager 为运行中的 Pod 更新状态。

时序图表明，status manager 更新 Pod 状态花了很长时间（"running" 的数据没有显示，因为它与 "pod_status_running" 重叠）。我们发现这一延迟是由 Kubelet 对 API server 的每秒查询数（QPS）限制引入的（默认是 5）。意识到这一点之后，我们在额外测试中发现，调高 QPS 限制后，"running" 曲线逐渐与 "pod_running" 收敛，延迟大幅降低。因此，先前 e2e 测试的 Pod 启动结果反映的是 Kubelet 延迟与状态上传时间之和，Kubelet 的性能因此被低估了。

**（原文图 5：使用 build #162 数据的 TIME SERIES 页面）**

进一步，对比 build #162（图 5）与 build #173（图 6）的时序数据，我们发现 Pod 启动延迟的性能波动实际上发生在更新 Pod 状态期间。build #162 有几个拖尾的 "pod_status_running" 事件，带有很长的延迟尾部。这为后续优化提供了有用的思路。

**（原文图 6：build #173 的 Pod 启动延迟）**

未来我们计划使用 Kubernetes 中具有固定日志格式的 event 来更方便地采集追踪数据。届时不必再去抽取已有的日志条目，你可以自己在 Kubelet 内部插入追踪探针，获得每个分段的拆分延迟。

你可以在 "TRACING" 页面查看跨不同构建的任意两个探针之间的延迟，如图 7 所示。举例来说，选择 "pod_config_change" 作为起始探针、"pod_status_running" 作为结束探针，就能得到 Kubelet 在连续构建上的延迟变化，且不含状态更新的开销。有了这个特性，开发者可以监控 Kubelet 内部某段特定代码的性能变化。

**（原文图 7：绘制任意两个探针之间的延迟）**

下图把一次 Pod 启动在各追踪探针上的时间轴摊开，可以直观看出延迟究竟堆在哪一段：

{{< figure src="/images/posts/kubernetes/126-visualize-kubelet-performance-with-node-dashboard/01-flow.svg" caption="同一份 Kubernetes 代码、同样的 105 Pod 测试，延迟差异集中在 status manager 回写状态这一段——它受 Kubelet 对 API server 的 QPS 限制约束。" >}}

> 💡 **译注**：为什么调大 Kubelet 的 QPS 就能让延迟掉下来？Kubelet 对 API server 的客户端是带限速器（rate limiter）的，默认 QPS 5、burst 10；当 105 个 Pod 在几秒内创建完成，每个 Pod 的状态变更都要走客户端回写，请求在限速器里排队，`pod_status_running` 就被拖出秒级尾巴。端到端测试测到的是「创建 + 回写」的总时间，所以会把这段排队时间算到 Kubelet 头上。这也解释了为什么后来 kubectl 和各类 controller 的限速参数会成为大规模集群的必调项——默认值是为小集群设计的。

**未来工作**

[node performance dashboard](http://node-perf-dash.k8s.io/) 是一个全新的特性。它仍是 alpha 版本，处于活跃开发中。我们会持续优化数据采集与可视化，为开发者和集群维护者提供更多测试、指标与工具。

请加入我们的社区，帮助我们构建 Kubernetes 的未来！如果你对节点或性能测试特别感兴趣，欢迎在我们的 [Slack 频道](https://kubernetes.slack.com/messages/sig-scale/)与我们交流，或参加我们每周二上午 10 点（太平洋时间）在 [SIG-Node Hangout](https://github.com/kubernetes/community/tree/master/sig-node) 举行的会议。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 端到端 SLO（API 1s、Pod 启动 5s）只能告诉你「有没有问题」，定位「问题在哪」必须靠分段追踪。
- 把 Pod 启动切成 8 个探针后，才能真正区分「Kubelet 慢」和「Kubelet 等 API server 慢」——本例是后者。
- Kubelet 客户端默认 QPS 5 是为小规模场景设计的，批量创建 Pod 时会成为瓶颈；这是大规模集群必须调整的参数。
- 跨 build 对比时，如果代码相同而结果差异很大，说明测量本身受环境或配置波动影响，此时应下钻时序而不是归因于代码。
- 独立的 cAdvisor Pod 而非 Kubelet 内置 cAdvisor 采集资源数据，是为了让采样间隔可独立调整，避免与被测组件耦合。
- 这条看板已在 2019 年随 `kubernetes/contrib` 废弃而下线，但「用追踪探针拆分端到端延迟」的方法至今仍是性能分析的标准动作。
