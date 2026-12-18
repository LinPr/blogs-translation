# Kubernetes 1.33：Volume Populator 正式可用（GA）

> 原文标题：Kubernetes 1.33: Volume Populators Graduate to GA
> 原文链接：https://kubernetes.io/blog/2025/05/08/kubernetes-v1-33-volume-populators-ga/
> 发布日期：2025-05-08
> 原文作者：Danna Wang（Google）、Sunny Song（Google）

---

## 核心要点

- Kubernetes *volume populators* 在 v1.33 正式 GA：`AnyVolumeDataSource` feature gate 被当作「始终启用」，PVC 的 `dataSourceRef` 可以指向任意合适的自定义资源。
- 相比 beta 有四项主要增强：populator Pod 变为可选、新增 `MutatorConfig` 修改 Kubernetes 资源、提供者自带指标管理器、修复 PVC 删除时的临时资源泄漏。
- 新增三个插件式函数：`PopulateFn()` 执行数据填充、`PopulateCompleteFn()` 判断是否成功完成、`PopulateCleanupFn()` 清理临时资源。
- GA 修复的是 beta 期的真实缺陷：填充进行中删除原 PVC 会因 finalizer 处理受限而泄漏 `PVC prime` 等临时资源。
- 未来方向包括多次同步、双向同步、按优先级填充、多源（同提供者 / 跨提供者）填充。

## 导读

volume populator 解决的是一类老问题：PVC 创建时要「预置数据」，但数据源不一定来自 Kubernetes 内置对象——可能是一份快照、一个镜像、一张外部清单。GA 之后 `dataSourceRef` 可以指向任何自定义资源，填充逻辑由 CSI 驱动一侧的插件负责。这篇不长的发布说明重点讲 beta 到 GA 之间修了什么：资源泄漏、资源的可定制修改、指标的归属，以及「populator Pod 不再是必需品」。读完你会知道 GA 对插件作者提出了哪些新接口，以及为什么「删 PVC」这种日常操作曾经是个坑。

---

Kubernetes 的 *volume populators*（卷填充器）现在正式可用（GA）了！对于 Kubernetes v1.33，`AnyVolumeDataSource` feature gate 被视为始终启用，这意味着用户可以把任意合适的[自定义资源](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/#custom-resources)指定为 PersistentVolumeClaim（PVC）的数据源。

下面是在 PVC 中使用 `dataSourceRef` 的示例：

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pvc1
spec:
  ...
  dataSourceRef:
    apiGroup: provider.example.com
    kind: Provider
    name: provider1
```

## 新变化

相比 beta，共有四项主要增强。

### populator Pod 变为可选

在 beta 阶段，Kubernetes 的贡献者发现：在卷填充进行中删除 PVC 可能导致资源泄漏；这些泄漏源于 finalizer 处理的限制。

在晋级 GA 之前，Kubernetes 项目增加了支持：如果原始 PVC 被删除，则删除临时资源（`PVC prime` 等）。

![从 PVC 到最终绑定：populator 先用一个临时的 PVC prime 承载填充目标，数据填充完成后才与原 PVC 合流；GA 的关键改动是这条链路上任何一步失败或被中断时都能清干净。](/images/posts/kubernetes/640-kubernetes-v1-33-volume-populators-ga/01-populator-flow.svg)

为此，我们引入了三个基于插件的函数：

- `PopulateFn()`：执行提供者特定的数据填充逻辑。
- `PopulateCompleteFn()`：检查数据填充操作是否已成功完成。
- `PopulateCleanupFn()`：数据填充完成后，清理由提供者特定函数创建的临时资源。

一个提供者示例已加入 [lib-volume-populator/example](https://github.com/kubernetes-csi/lib-volume-populator/tree/master/example)。

### 用 mutator 函数修改 Kubernetes 资源

为了 GA，CSI volume populator 控制器的代码增加了 `MutatorConfig`，允许指定 mutator 函数来修改 Kubernetes 资源。例如，如果 `PVC prime` 并非原 PVC 的精确副本，而你又需要把提供者特定的信息传给驱动，就可以把这些信息写进可选的 `MutatorConfig`。这让你可以在 volume populator 中定制 Kubernetes 对象。

> 💡 **译注**：为什么需要 mutator 而不是让插件自己改对象？因为 `PVC prime` 是由核心控制器生成的，插件直接改写它有竞态风险，也不利于审计。「声明式地描述要改哪些字段」把变更收敛到控制器手里，插件只提供配置，变更顺序与冲突就由控制器统一保证。这和 admission webhook 里 mutating 的思路是一脉相承的。

### 提供者可灵活处理指标

beta 阶段暴露出一个新需求：不仅要聚合来自 lib-volume-populator 的指标，还要聚合提供者代码库中其他组件的指标。

为此，SIG Storage 引入了[提供者指标管理器](https://github.com/kubernetes-csi/lib-volume-populator/blob/8a922a5302fdba13a6c27328ee50e5396940214b/populator-machinery/controller.go#L122)。该增强把指标逻辑的实现下放给提供者本身，而不再完全依赖 lib-volume-populator。这一转变在指标采集与聚合上带来更大的灵活性与控制力，使提供者的性能画像更加完整。

### 清理临时资源

在 beta 阶段，我们发现：由于 finalizer 处理的限制，在卷填充进行中删除 PersistentVolumeClaim（PVC）可能导致资源泄漏。在本次 GA 版本中，我们改进了 populator，使其支持在原始 PVC 被删除时删除临时资源（`PVC prime` 等）。

## 如何使用

要试用该特性，请按照此前 beta 博客中的[步骤](https://kubernetes.io/blog/2022/05/16/volume-populators-beta/#trying-it-out)操作。

## 未来方向与潜在特性需求

下一步，volume populator 有几项潜在的特性需求：

- 多次同步：当前实现是从源到目标的一次性单向同步。可以扩展为支持多次同步，从而支持周期性同步，或让用户按需触发同步。
- 双向同步：在上一条的基础上扩展，让源与目标之间双向同步。
- 按优先级填充数据：给定一组不同的 `dataSourceRef`，按优先级进行填充。
- 从同一提供者的多个源填充数据：把多个不同的源填充到一个目标。
- 从不同提供者的多个源填充数据：把多个不同的源填充到一个目标，并把不同资源的填充串成流水线。

为了确保我们做的东西真正有价值，Kubernetes SIG Storage 非常希望了解你对这个特性的具体用例。任何与 volume populator 相关的疑问或具体问题，请联系 [SIG Storage 社区](https://github.com/kubernetes/community/tree/master/sig-storage)。

---

## 总结

- **GA 的实质是把「可选」变成「默认」**：`AnyVolumeDataSource` 不再需要单独开启，`dataSourceRef` 指向 CR 从此是稳定能力，依赖它的 CSI 驱动可以放心把路线图押上去。
- **beta 到 GA 修的主要是「异常路径」**：正常填充流程早已跑通，真正欠缺的是填充中途删 PVC 时能不能把 `PVC prime` 清干净。三个新函数（`PopulateFn` / `PopulateCompleteFn` / `PopulateCleanupFn`）本质上是把「开始、判定完成、善后」这三段语义显式化，让插件无法再靠隐式约定蒙混过关。
- **`MutatorConfig` 解决的是「PVC prime 不总是 PVC 的复制品」**：有些驱动需要对目标对象做额外标注或改写，与其让插件越权改对象，不如以配置形式声明，由控制器执行。
- **指标归属下放是个信号**：核心库不再假装能替提供者算清全部指标。对运维而言，这意味着你看到的 provider 指标质量取决于插件实现，排障时要知道去哪找。
- **演进方向都指向「不再是单向一次性」**：多次同步、双向同步、多源与优先级填充，说明 populator 想从「创建时灌一次数据」变成持续的数据搬运机制。
- 一句话：volume populator 从此是稳定 API，但它的可靠性高度依赖你所用 CSI 驱动是否实现了完整的三段函数与清理逻辑。
