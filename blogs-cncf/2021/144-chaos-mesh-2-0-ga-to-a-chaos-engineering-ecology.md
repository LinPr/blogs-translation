# Chaos Mesh 2.0 GA：走向混沌工程生态

> 原文标题：Chaos Mesh 2.0 GA: To a chaos engineering ecology
> 原文链接：https://www.cncf.io/blog/2021/09/01/chaos-mesh-2-0-ga-to-a-chaos-engineering-ecology/
> 发布日期：2021-09-01
> 原文作者：Zhiqiang Zhou

---

## 核心要点

- Chaos Mesh 2.0 于 2021 年 7 月 23 日正式 GA，改进集中在三块：易用性、原生实验编排与调度、更丰富的故障注入类型。
- 新增原生 Workflow，支持串行 / 并行组合多个实验，并可插入通知与健康检查；此前要靠 Argo Workflow 拼装。
- 新增 Schedule 自定义对象，参照 CronJob 语义描述周期任务，显式回答「是否允许同时执行多个实验」。
- 故障注入从系统级与云上（AWSChaos、GCPChaos）扩展到应用级：新增 JVMChaos（基于 chaosblade-exec-jvm）与 HTTPChaos。
- 物理机场景独立出 Chaosd 工具，支持进程 kill、网络、JVM、压力、磁盘等注入类型。
- Chaos Dashboard 现在可以创建、查看、更新 AWSChaos 与 GCPChaos，并展示更详细的实验记录。

## 导读

这篇文章回答的是：Chaos Mesh 从 1.0 走到 2.0，究竟补上了哪几块能力，让「做混沌工程」不再只是「跑单个故障实验」。作者把近一年的工作归到三条主线上——控制台更好用、编排与调度变成原生能力、故障类型从系统层下探到应用层。读完你会清楚 Workflow 与 Schedule 解决了旧版 `cron` / `duration` 字段的哪些表达力缺陷，也能判断 JVMChaos、HTTPChaos、Chaosd 分别适用于哪类环境。

---

2021 年 7 月 23 日，Chaos Mesh 2.0 正式 GA！这是一个令人兴奋的版本，也是我们朝理想中的混沌工程生态迈出的坚实一步。

让混沌工程变得更简单，一直是 Chaos Mesh 坚定不移的目标，而这次发布是关键一步。经过近一年的持续投入，我们在三个主要方向上取得了重大改进：易用性、原生的实验编排与调度，以及故障注入类型的丰富度。

## 易用性

我们一直致力于提升 Chaos Mesh 的可用性，其中一条关键路径是 Chaos Dashboard——一个让用户编排混沌实验的 Web 界面。在 Chaos Mesh 2.0 中，我们从以下几个方面改进了 Chaos Dashboard，进一步降低了混沌实验的复杂度：

- 现在支持创建、查看和更新 AWSChaos 与 GCPChaos，因此在云环境中执行混沌实验可以获得与在 Kubernetes 中一致的体验；
- 它可以展示每个实验更详细的记录，进一步提升可见性。

*（原文此处配了一张 Chaos Dashboard 实验详情页截图）*

## 原生的实验编排与调度

做混沌实验时，单个实验往往不足以模拟一个完整的测试场景，而手动启动或停止实验既繁琐又危险。之前我们把 [Argo 与 Chaos Mesh 结合](https://chaos-mesh.org/blog/building_automated_testing_framework)，以 workflow 的形式自动注入故障。但后来我们意识到，Argo workflow 并不是描述声明式混沌实验的最佳方式，于是决定另写一个 workflow 引擎。Chaos Mesh 2.0 提供原生 Workflow 来支持实验编排，这意味着你可以串行或并行地执行多个实验，甚至可以织入通知和健康检查，以模拟更复杂的实验场景。

*（原文此处配了一张 Workflow 编排图截图）*

在之前的版本里，我们用 `cron` 和 `duration` 字段来定义周期性执行的混沌实验。没过多久我们就发现，这种描述方式并不合适。例如，单次执行所需的时间往往会超过一个执行周期。这个定义本身能工作，但缺少对「期望行为」研究的合适描述。我们参考 CronJob，为 Chaos Mesh 引入了新的自定义对象 Schedule。它为周期性执行的任务增加了更显式的属性，例如是否允许同时执行多个实验，从而对行为加以约束。

> 💡 **译注**：为什么旧版 `cron` + `duration` 不够用？因为这两个字段只描述「什么时候开始」和「持续多久」，无法表达「上一次还没结束，下一次该不该来」。当单次实验耗时超过调度周期时，两次实验会在同一批 Pod 上叠加，故障效果互相干扰，结论就不可信了。Schedule 把这类并发语义做成显式字段，正是为了让实验可复现——这也是混沌工程能被当作「实验」而非「捣乱」的前提。

*（原文此处配了一张 Schedule 周期执行图截图）*

## 更丰富的故障注入类型

Chaos Mesh 此前已支持系统级的故障注入类型，以及面向云环境（如 AWSChaos、GCPChaos）的故障注入。从 2.0 起，随着 JVMChaos 和 HTTPChaos 的引入，向应用层注入混沌成为可能。

### JVMChaos

Java、Kotlin 等 JVM 语言在业界被广泛使用。JVMChaos 可以通过 JVM 字节码增强、Java Agent 等手段轻松模拟。目前 JVMChaos 使用 [chaosblade-exec-jvm](https://github.com/chaosblade-io/chaosblade-exec-jvm)，支持注入多种应用级故障类型，包括方法延迟、指定返回值、OOM 以及抛出自定义异常。更多信息可参考文档：[Simulate JVM Application Faults](https://chaos-mesh.org/docs/simulate-jvm-application-chaos)。

### HTTPChaos

HTTPChaos 是 2.0 版本支持的全新 Chaos 类型。它可以从服务端劫持 HTTP 服务的请求与响应，也能中断连接、注入延迟，或修改 Header / Body。它适用于所有以 HTTP 作为通信协议的场景。更多信息请参考 [Simulate HTTP Faults](https://chaos-mesh.org/docs/simulate-http-chaos-on-kubernetes)。

下图给出 2.0 的能力分层，新增的编排层是这一版最结构性变化：

{{< figure src="/images/posts/cncf/144-chaos-mesh-2-0-ga-to-a-chaos-engineering-ecology/01-layers.svg" caption="Chaos Mesh 2.0 的四层结构：Dashboard 负责交互，Workflow / Schedule 负责组合与调度，CRD 描述具体故障类型，最终由 chaos-daemon 或 Chaosd 落到集群与物理机上执行。" >}}

## Chaosd：面向物理节点的故障注入工具

Chaos Mesh 是为 Kubernetes 设计的。对于物理机环境，我们提供了 [Chaosd](https://github.com/chaos-mesh/chaosd)。它从 Chaos Mesh 中的关键组件 chaos-daemon 演化而来，我们基于物理机的特性补充了专门的混沌实验。目前 Chaosd 支持在物理机上注入进程 kill、网络、JVM、压力、磁盘等几类故障。

## 未来展望

Chaos Mesh 仍在活跃开发中，我们还有一些更强大的特性正在推进，包括：

- 在运行时注入 JVMChaos，降低 JVMChaos 的使用成本、让它更易用。
- 引入插件机制以构建自定义混沌实验，同时不打乱 Scheduling 功能。

此外，我们注意到混沌实验可以在大量场景中被复用，因此计划推出一个平台，让定制化的实验可以变成模板。这将使用户不仅能分享和复用具体的混沌实验，还能复用面向不同场景的 Workflow。

## 上手试试

可以直接在浏览器中体验 Chaos Mesh 2.0 的交互式场景！无需安装或配置，因为完整的开发环境已经预置了你需要的一切。你也可以访问 [Chaos Mesh 文档](https://chaos-mesh.org/docs) 获取更多信息。

## 致谢

感谢所有 [Chaos Mesh 贡献者](https://github.com/chaos-mesh/chaos-mesh/graphs/contributors)，没有你们的努力，Chaos Mesh 不可能从 1.0 走到 2.0！

如果你对 Chaos Mesh 感兴趣、愿意帮我们改进它，欢迎加入[我们的 Slack 频道](https://slack.cncf.io/)，或向我们的 [GitHub 仓库](https://github.com/chaos-mesh/chaos-mesh) 提交 pull request 或 issue。Chaos Mesh 期待你的参与和反馈！

---

## 总结

- **这一版的核心不是「多了一种故障」，而是「实验可以组合」**。Workflow 让「A 结束后再注入 B」成为声明式描述，Schedule 让周期性实验的并发语义显式化，这两点直接决定了实验结果能否复现。
- **应用层故障是补短板**。此前系统级（PodChaos、NetworkChaos、StressChaos）只能模拟资源与网络层面的异常；JVMChaos 能打到方法延迟、指定返回值、抛自定义异常，HTTPChaos 能改 Header / Body，这才覆盖了「服务本身逻辑出错」的常见故障。
- **边界要分清**：Chaos Mesh 本体面向 Kubernetes，物理机要用独立的 Chaosd；HTTPChaos 只适用于 HTTP 协议场景，gRPC 之外的私有协议需要另想办法。
- **容易踩的坑**：从旧版迁到 2.0 时，如果还在用 `cron` + `duration` 描述周期实验，应评估是否需要改用 Schedule——否则单次实验超时仍会与下一轮叠加。
- **后续演进方向**值得关注：运行时注入 JVMChaos（免去重启成本）与实验模板平台（复用 Workflow），都是为了把混沌工程从「专家手工操作」推向「团队日常资产」。

一句话概括：Chaos Mesh 2.0 把混沌实验从「单发动作」升级成「可编排、可调度、可复用的工作流」。
