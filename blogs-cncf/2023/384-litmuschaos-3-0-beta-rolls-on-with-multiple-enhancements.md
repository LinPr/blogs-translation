# LitmusChaos 3.0 Beta 持续推进，带来多项增强

> 原文标题：LitmusChaos 3.0 Beta Rolls On With Multiple Enhancements
> 原文链接：https://www.cncf.io/blog/2023/04/21/litmuschaos-3-0-beta-rolls-on-with-multiple-enhancements/
> 发布日期：2023-04-21
> 原文作者：LitmusChaos Maintainers

---

## 核心要点

- LitmusChaos 3.0 Beta 于 KubeCon Detroit 2022 宣布启动，已迭代 5 个版本（至 Beta5），计划在 KubeCon Chicago 2023 转为 GA。
- 新增 agent Helm Chart，把执行平面（execution plane）的搭建从手工步骤压缩成一次 `helm install`。
- helper Pod 从「每个目标 Pod 一个」改为「每个节点一个」的 just-in-time 模型，在同时注入数十个目标时显著降低资源占用。
- ChaosResult 的 verdict 语义收窄到 probe 级别（二值判定），并补充错误码与判定输出，减少翻日志排查。
- ChaosEngine 支持为 chaos-runner、experiment、helper Pod 注入 sidecar（典型用途：把日志投递到自定义 sink）。
- 首个应用层故障注入（ALFI）能力落在 Spring Boot：延迟、异常、CPU/内存压力、应用杀死，已上架 ChaosHub。

## 导读

这是一篇项目进展公告，回答的是「LitmusChaos 3.0 Beta 这半年到底交付了什么、还差什么」。作者按「已交付 / 即将到来」两段，逐项交代了 5 个版本的改动：agent Helm Chart 解决上手成本，per-node helper 解决规模化注入的资源浪费，ChaosResult/probe schema 增强解决结果可解释性，sidecar 注入解决日志外发，Spring Boot 实验则标志 Litmus 从基础设施混沌向应用层故障注入迈出第一步。对正在评估混沌平台的团队，这份清单可以直接用来判断 3.0 是否已覆盖自己的场景。

---

在 KubeCon Detroit 2022 上，LitmusChaos 的维护者宣布启动 [3.0 Beta](https://github.com/litmuschaos/litmus/discussions/3801)，计划通过多项增强让这个混沌平台更健壮、更精简、对开发者更友好——简而言之，让它对那些想提升云原生应用韧性的团队更有用、更易用。此后项目又发布了 5 个版本，期间团队从早期采用者和 beta 测试组那里收集到大量有价值的反馈：一部分已经落进平台，另一部分会出现在后续版本里。本文带你看看截至 3.0 Beta5 已经交付的重要特性，并提前预览 3.0 在 KubeCon Chicago 2023 转为 GA 之前还会带来什么。

## 已交付的内容

### Chaos Agent（Delegate）Helm Chart

这是 Litmus 社区呼声很高的一项需求：[agent helm chart](https://github.com/litmuschaos/litmus-helm/tree/master/charts/litmus-agent) 简化了执行平面的搭建过程，缩短了上手做实验的周转时间。那些要自动化测试床搭建、或者要构建自助平台（让用户/开发者各自拥有独立的功能性混沌实例）的团队，可以直接用这个 chart。

### 借助按节点即时创建的 helper 提升实验可扩展性

Litmus 的一个差异化特性是：它能即时启动并限制其特权 Pod 的执行——在 Litmus 的「通用语」里这些 Pod 通常叫 helper，用来做 cgroups 操作、注入网络规则等——并且只在混沌持续期间运行，而不是作为 agent 的一部分常驻。但过去每有一个目标 Pod 就要启动一个 helper Pod，在同时对数十个目标注入混沌时会造成明显的资源占用上升。现在这一点已通过 per-node helper 模型优化：一个 helper 可以对该节点上所有 Pod 执行故障注入，同时保持其瞬时性。

下图对比了这两种 helper 模型的差异：

{{< figure src="/images/posts/cncf/384-litmuschaos-3-0-beta-rolls-on-with-multiple-enhancements/01-helper-models.svg"
    caption="旧模型按目标 Pod 一对一启动 helper，10 个目标就要 10 个特权 Pod；新模型每个节点只起一个 helper，覆盖该节点上全部目标，混沌结束即回收。" >}}

### 通过错误输出与 probe 判定提升可调试性

在社区围绕实验执行的反馈中，有一条是：整体实验结果的解读往往非常主观，很少能落进「通过/失败」这种非黑即白的分类——而 ChaosResult status 资源里的 verdict 属性恰恰只给这样的二值。相反，*verdict* 更适合用在 [probe](https://github.com/litmuschaos/chaos-operator/blob/aa8bea81628755fb52f39cf0e08a8214bd393962/api/litmuschaos/v1alpha1/chaosresult_types.go#L67) 上，因为 probe 的结果本身就是二值的：假设要么被证实，要么被证伪。由此衍生出的需求是：每个 probe 的状态应当携带更多关于失败原因的信息，让人不必翻日志就能理解它的 verdict；而且用户常常希望从 result 对象里把这些信息解析出来，展示到别处。这里同样需要一种易于关联错误的方式（可以类比 [ERROR_CODES](https://github.com/litmuschaos/chaos-operator/blob/aa8bea81628755fb52f39cf0e08a8214bd393962/api/litmuschaos/v1alpha1/chaosresult_types.go#L134)）。

这些反馈最终让 ChaosResult 资源（尤其是 probe schema）变得更丰富，增加了可调试性，也更好地支持结果解读与集成。

> 💡 **译注**：为什么要区分 experiment 级 verdict 和 probe 级 verdict？一次混沌实验往往同时校验多个假设（Pod 是否重启、延迟是否落在区间内、业务指标是否劣化），把它们压成一个 pass/fail 必然丢失信息。把二值判定下沉到 probe，实验结果就变成「一组可解释的断言」，这才便于接入 CI 门禁或看板。

### 实验 Pod 的 sidecar 支持

LitmusChaos 平台高级用户的另一个需求，是能够定义往实验 Pod 资源里加入 sidecar，主要用途是把日志投递到自定义 sink。ChaosEngine schema 已增强，允许用户[注入 sidecar](https://github.com/litmuschaos/chaos-operator/blob/aa8bea81628755fb52f39cf0e08a8214bd393962/api/litmuschaos/v1alpha1/chaosengine_types.go#L157) 到 chaos-runner、experiment 和 helper Pod 中，并附带必要的护栏，避免容器启动/终止时的竞态条件。

### Spring Boot 应用混沌实验

LitmusChaos 此前一直聚焦基础设施混沌（它至今仍是最被需要的混沌类型），但社区也一直有在平台内提供 ALFI（Application Level Fault Injection，应用层故障注入）的诉求。我们朝这个方向迈出了第一步：新增 [spring-boot chaos](https://hub.litmuschaos.io/spring-boot/all-experiments) 支持（延迟、异常、CPU/内存压力以及应用杀死），现已在 ChaosHub 上可用。

## 即将到来的内容

过去几个版本我们解决了 3.0 目标中的一些重要事项，接下来几个季度还会加入其他关键能力，包括：

- 一套完全重构、更简洁的 UI，采用以韧性评分（resilience score）驱动的 UX，并支持对测试环境做逻辑分组
- 更新版 ChaosHub，提供易用的说明文档，指导如何用 workflow 承载实验
- 更新版 Chaos-CI-Lib，附带 GitLab 模板与 GitHub Actions，改为配合 Chaos Workflow（引用 Chaos-Center 上的 workflow dashboard）而非 ChaosEngine CR
- 改进的 SDK，便于做集成和自定义实验构建
- 支持执行平面的「精简」部署，不再依赖 event-tracker、exporter 之类的辅助组件

一如既往，如果没有社区以 issue、代码、Slack 讨论、参加同步电话会议等形式做出的出色贡献，这一切都不可能实现。

向各位致以诚挚的感谢，维护者们期待与你继续合作，一起改善你的混沌工程体验！

---

## 总结

- **3.0 的主题是「减负」而非「加功能」**：agent Helm Chart 降低搭建成本，per-node helper 降低规模化注入的资源开销，lean setup 目标则是砍掉非必要组件。
- **可解释性比通过率更重要**：把 verdict 下沉到 probe、给 probe 补错误码与判定输出，是为了让实验结果能被程序解析、被看板展示，而不只是让人读日志。
- **sidecar 注入的意义在「可观测性外挂」**：混沌 Pod 是短生命周期的，日志不主动外发就会随 Pod 消失，这也是社区反复提这个需求的原因。
- **Spring Boot 实验标志方向转变**：从「杀 Pod、断网、压 CPU」这类基础设施故障，走向在应用进程内注入延迟与异常，覆盖的业务语义更细。
- **GA 时间点已明确**：KubeCon Chicago 2023，在此之前还有 UI 重构、ChaosHub/CI-Lib 更新、SDK 与精简部署数项待交付。
