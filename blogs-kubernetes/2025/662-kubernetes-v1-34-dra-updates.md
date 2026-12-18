# Kubernetes v1.34：DRA 正式晋级 GA

> 原文标题：Kubernetes v1.34: DRA has graduated to GA
> 原文链接：https://kubernetes.io/blog/2025/09/01/kubernetes-v1-34-dra-updates/
> 发布日期：2025-09-01

---

## 核心要点

- `resource.k8s.io` 组下的核心 DRA API 在 v1.34 晋级 General Availability，默认 API 版本变为稳定的 `v1`，DRA 随之默认启用。
- 因为默认 API 版本已是稳定的 `v1`，所有已经进入 beta 的 DRA 特性在 v1.34 中**同样默认开启**，不再需要显式 opt in。
- 晋级 beta 的三项：Admin Access 收紧为命名空间标签授权、Prioritized List 支持备选设备列表、kubelet 通过 PodResources API 上报已分配的 DRA 资源。
- 新增四项 alpha：Extended resource mapping（用 `.spec.resources` 消费 DRA 资源）、Consumable capacity（同一物理设备可被多个 claim 分片共享）、Binding conditions（PreBind 阶段等设备就绪）、Resource health status（在 Pod status 中暴露设备健康）。
- GA 不等于冻结：社区后续版本仍会持续加新特性，但承诺不再对 DRA 做破坏性改动，驱动作者可以放心开始适配。

## 导读

Kubernetes 1.34 给 Dynamic Resource Allocation 一次性结清了 GA 这笔账：核心 API 升到 `v1` 并默认开启，连带已 beta 的特性也一起默认打开。这不只是"打上 GA 标签"，默认行为的变化意味着集群升级后 DRA 就是开着的，驱动和监控链路要提前想清楚。文章按 GA、beta、alpha 三档逐条交代了这个版本里的 DRA 变更，也说明了资源健康、可消费容量等新能力解决的具体问题。最后它把下一阶段的路标指给了 1.35。

---

Kubernetes 1.34 来了，它给 Dynamic Resource Allocation（DRA）带来了一大波增强！这个版本是一个重要里程碑：`resource.k8s.io` 组下的许多 API 晋级到了 General Availability（GA），你在 Kubernetes 上管理设备的方式因此被充分释放。除此之外，若干关键特性进入了 beta，还有一批全新的 alpha 特性带来了更强的表达力和灵活性。

下面就来深入看看 Kubernetes 1.34 里 DRA 的新东西。

## DRA 的核心现已 GA

v1.34 版本的头号特性，是 DRA 的核心晋级到 General Availability。

Kubernetes 的 [Dynamic Resource Allocation（DRA）](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/) 为管理专用硬件与基础设施资源（比如 GPU、FPGA）提供了灵活的框架。DRA 提供的 API 让每个工作负载声明它所需设备的属性，而把实际设备的分配交给调度器，从而提升可靠性、并改善昂贵硬件的利用率。

晋级 GA 之后，DRA 是稳定的，并且会长期留在 Kubernetes 里。社区仍然可以期待在接下来若干个 Kubernetes 版本中持续有新的 DRA 特性加入，但这些特性不会对 DRA 做破坏性改动。因此 DRA 的使用者和驱动开发者可以放心开始采用。

从 Kubernetes 1.34 开始，DRA 默认启用；已经进入 beta 的 DRA 特性**同样**默认启用。这是因为 DRA 的默认 API 版本现在就是稳定的 `v1`，而不是那些需要显式启用的早期版本（例如 `v1beta1` 或 `v1beta2`）。

下图是从工作负载声明到设备真正挂进容器的三步：

![DRA 的分配链路：Pod 通过 ResourceClaim 声明设备属性，调度器匹配 DeviceClass 与 ResourceSlice 选设备，最终由 kubelet 与 DRA 驱动完成设备准备。](/images/posts/kubernetes/662-kubernetes-v1-34-dra-updates/01-alloc-flow.svg)

GA 前后最直接的变化是默认行为：

![GA 之前 DRA 与 beta 特性都需要显式 opt in；v1.34 起默认 API 版本为 v1，DRA 与已 beta 的特性一并默认启用。](/images/posts/kubernetes/662-kubernetes-v1-34-dra-updates/02-ga-default.svg)

> 💡 **译注**：为什么 GA 会导致"beta 特性也默认开启"？因为 Kubernetes 的特性开关粒度是"特性门控"，而 DRA 的特性门控与 API 版本绑定。当默认 API 版本从 `v1beta1`/`v1beta2` 切到稳定的 `v1` 时，挂在 `v1` 上的 beta 特性就跟着一起默认可见了。这也是为什么升级到 1.34 时要先确认驱动版本——集群侧的能力已经开了，驱动跟不上就会出错。

## 晋级 beta 的特性

若干强大的特性晋级到了 beta，为 DRA 的资源管理带来了更多控制力、灵活性和可观测性。

[Admin access 标签](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#admin-access) 已更新。在 v1.34 中，你可以把设备的使用限制在获得授权的用户（或软件）范围内。这样做是为了避免提权：当请求 admin access 时，DRA 驱动可能会授予额外权限；同时也是为了避免访问正被普通应用使用（很可能在另一个命名空间里）的设备。限制的生效方式是：只有对带有 `resource.k8s.io/admin-access: "true"` 标签的命名空间拥有访问权的用户，才有权创建 `adminAccess` 字段为 true 的 ResourceClaim 或 ResourceClaimTemplate 对象。这确保非管理员用户无法滥用该特性。

[Prioritized list](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#prioritized-list) 让用户为工作负载指定一份可接受设备的列表，而不只是单一类型的设备。于是，工作负载可能在单块高性能 GPU 上跑得最好，但用两块中端 GPU 也能跑。调度器会按列表顺序尝试满足这些备选项，因此工作负载会拿到节点上当前可用的最优设备组合。

kubelet 的 API 已更新，可以上报通过 DRA 分配的 Pod 资源。这让节点监控代理能够知道某个节点上 Pod 已分配的 DRA 资源，也使得在 PodResources API 中使用 DRA 信息来开发新特性和集成成为可能。

## 新的 alpha 特性

Kubernetes 1.34 还引入了若干新的 alpha 特性，让我们得以一窥 DRA 资源管理的未来。

DRA 中的 [Extended resource mapping](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#extended-resource) 支持让集群管理员把 DRA 管理的资源公布为*扩展资源*，从而让开发者用熟悉而更简单的请求语法来消费它们，同时仍然享受动态分配的好处。这使得既有工作负载无需修改就能开始使用 DRA，简化了应用开发者和集群管理员转向 DRA 的过程。

[Consumable capacity](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#consumable-capacity) 引入了灵活的共享模型：来自不相关 Pod 的多个独立 resource claim，可以各自分配到同一块底层物理设备的一部分容量。这项新能力由可选的、管理员定义的共享策略管理，这些策略规定了设备总容量如何划分，并由平台针对每次请求执行。这在预定义分区不可行的场景下实现了设备共享。

更多信息见 [Kubernetes v1.34: DRA Consumable Capacity](https://kubernetes.io/blog/2025/09/18/kubernetes-v1-34-dra-consumable-capacity/)。

[Binding conditions](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/how-dra-works/#device-binding-conditions) 通过允许 Kubernetes 调度器推迟把 Pod 绑定到节点，直到其所需的外部资源（例如可挂载设备或 FPGA）被确认完全就绪，从而提升某几类设备的调度可靠性。这避免了过早的 Pod 分配可能导致的失败，并通过在把 Pod 提交到节点之前显式建模资源就绪状态，保证了更稳健、更可预测的调度。

DRA 的*资源健康状态*通过 Pod Status 暴露分配给 Pod 的设备的健康状态，从而改善可观测性。无论设备是通过 DRA 还是 Device Plugin 分配的，这个功能都有效。它让理解设备不健康的原因并做出恰当响应变得更容易。

更多信息见 [Kubernetes v1.34: Pods Report DRA Resource Health](https://kubernetes.io/blog/2025/09/17/kubernetes-v1-34-pods-report-dra-resource-health/)。

## 下一步是什么？

虽然 DRA 在这个周期晋级到了 GA，DRA 上的硬活并没有停下。还有若干处于 alpha 和 beta 的特性，我们计划在接下来几个版本中带到 GA，同时我们也在持续改进 DRA 的性能、可伸缩性和可靠性。所以请期待 1.35 版本中同样野心勃勃的一批 DRA 特性。

## 参与其中

一个好的起点是加入 WG Device Management 的 [Slack 频道](https://kubernetes.slack.com/archives/C0409NGC1TK)和[例会](https://docs.google.com/document/d/1qxI87VqGtgN7EAJlqVfxx86HGKEAc2A3SKru8nJHNkQ/edit?tab=t.0#heading=h.tgg8gganowxq)，会议时间同时照顾到美/欧与欧/亚太两个时段。

并非所有增强想法都已经登记为 issue，所以如果你想帮忙，或者自己就有想法，欢迎来和我们聊！各个层次都有活可干，从困难的核心改动到 kubectl 的易用性改进，新人都可以接手。

## 致谢

衷心感谢这个周期里 DRA 的新贡献者：

- Alay Patel（[alaypatel07](https://github.com/alaypatel07)）
- Gaurav Kumar Ghildiyal（[gauravkghildiyal](https://github.com/gauravkghildiyal)）
- JP（[Jpsassine](https://github.com/Jpsassine)）
- Kobayashi Daisuke（[KobayashiD27](https://github.com/KobayashiD27)）
- Laura Lorenz（[lauralorenz](https://github.com/lauralorenz)）
- Sunyanan Choochotkaew（[sunya-ch](https://github.com/sunya-ch)）
- Swati Gupta（[guptaNswati](https://github.com/guptaNswati)）
- Yu Liao（[yliaog](https://github.com/yliaog)）

## 总结

- **GA 的实质是"默认打开"**。核心 API 变成 `v1`、DRA 与已 beta 特性默认启用，这是升级到 1.34 时最需要留意的行为变化，而不是 API 形态本身有变。
- **兼容性承诺给了驱动作者时间**。项目明确后续 DRA 新特性不做破坏性改动，驱动可以按稳定 API 适配，不必每版追着改。
- **beta 的三项补的是治理与可观测**。Admin Access 用命名空间标签把"特权访问设备"关进笼子，Prioritized List 让"次优设备也能跑"显式表达，PodResources 上报则把 DRA 资源暴露给节点监控。
- **alpha 的方向是降低采用门槛与提升利用率**。Extended resource mapping 让存量工作负载不改 YAML 就能吃到 DRA；Consumable capacity 处理"整块给一个 Pod 太浪费"的场景；Binding conditions 把"设备是否真的就绪"纳入调度判断。
- **不要用 GA 当作"功能到顶"的信号**。1.34 只是把地基定死了，1.35 还会继续加层，团队应把 DRA 当成一个持续演进的子系统来规划。
