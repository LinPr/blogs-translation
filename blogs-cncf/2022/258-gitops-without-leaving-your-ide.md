# 不离开 IDE 就能做 GitOps

> 原文标题：GitOps without leaving your IDE
> 原文链接：https://www.cncf.io/blog/2022/10/13/gitops-without-leaving-your-ide/
> 发布日期：2022-10-13
> 原文作者：juozasg、Daniel Holbach

---

## 核心要点

- VS Code GitOps 扩展（Weaveworks 出品）把「改 manifest → 提交 → 看集群变化」这条回路压缩进编辑器，底层仍然是 Flux。
- 依赖只有三样：`kubectl`、`flux` CLI、`git`；如果环境里有 `az`（Azure 集群）与 `docker`，扩展会自动用上。
- 0.21.0 加入 OCI 支持（对应 Flux 原生的 OCI 能力），0.22.0 加入对 Azure AKS/Arc 的基础支持。
- 日常操作都是「右键」级别：把 YAML 转成 `Kustomization` 或 `Source`、按需 reconcile、一键开关集群上的 GitOps 操作、查看 Flux 控制器日志与 CLI 调用轨迹。
- 下一步的两个方向已经明确：为完整 Flux 配置（Source + Workload + Azure `FluxConfig`）提供面向新手的图形化流程；把实现从 shell out 改为调用 Kubernetes 与 Azure 的 JavaScript API，以换取响应速度与性能的显著提升。

## 导读

这是一篇工具介绍，篇幅很短，价值在于把「IDE 里的 GitOps」这个体验具体化：它到底能替你省掉哪几个来回。文章顺带交代了扩展的依赖、版本节奏和实现路线的迁移计划，对评估是否引入这类工具的平台团队有参考价值。如果你已经在用 VS Code 加 Flux，读完可以直接装上试；如果你在自建内部开发者平台，可以把它当作「UI 层薄封装」的一个低成本样本。

---

欢迎来到 [Flux 生态分类下的第二篇博客](https://fluxcd.io/tags/ecosystem/)！这次我们聊的是 [Flux UI](https://fluxcd.io/ecosystem/#flux-uis)之一：[VS Code GitOps 扩展](https://github.com/weaveworks/vscode-gitops-tools)。

如果你已经在用 VS Code，这个扩展正合你的胃口：它提供了一种直观的方式，按 GitOps 的运维模型来管理、排障和运维你的 Kubernetes 环境，加速开发生命周期并简化持续交付流水线。当然，它底层用的是 Flux。

## 开始使用

安装：它[在 Visual Studio Code Marketplace 上](https://marketplace.visualstudio.com/items?itemName=Weaveworks.vscode-gitops-tools)，所以在 VS Code 里搜索它，点一下 Install 就装好了。

此外你还需要：

- [安装 Kubectl](https://kubectl.docs.kubernetes.io/installation/kubectl/)
- [安装 Flux CLI](https://fluxcd.io/docs/installation/#install-the-flux-cli)
- [安装 git](https://git-scm.com/downloads)

如果环境里有可用的 `az` 工具（用于 Azure 集群）和 `docker`，扩展会可选地使用它们。

前置条件齐了，我们就出发，实际跑一遍这个扩展。

## 一切从 IDE 里驱动

启动 VS Code 后，你应该能在 GitOps 扩展的 Clusters 区域看到可用的集群列表。现在你可以轻松地与每个集群里的资源交互。这使得「改 manifest、提交、观察集群变化」变得非常直接，而且全程不用离开 IDE。

下图是这个扩展替你省掉的那几个来回：

{{< figure src="/images/posts/cncf/258-gitops-without-leaving-your-ide/01-ide-loop.svg"
    caption="VS Code 扩展把编辑、提交、apply 与观察收进同一屏：当前实现是通过 shell out 调用 flux CLI 与 kubectl，再把集群侧的状态与日志回读到编辑器里。" >}}

扩展的设计目标是让你随时能拿到当下的任务与事件。想把 manifest 变成 `Kustomization` 或 `Source`？在 YAML 文件上右键即可。查看仓库、集群、Source、Kustomization 等——一眼就能看到。打开 GitOps Output 面板可以看 CLI 命令轨迹用于诊断，还有集群与组件版本、Flux 控制器日志，以及你排障可能需要的一切。点一下就能启用/禁用集群上的 GitOps 操作。可以按需 reconcile Source 与工作负载，还有更多功能——并且附带了最常用文档的链接。

> 💡 **译注**：为什么在 IDE 里做 GitOps 值得单独做个扩展，而不是「打开终端敲 `flux` 就行」？关键在于反馈回路的位置。GitOps 的调试本质上是「改一处声明 → 等调和 → 看集群里到底变成了什么」，这个循环每转一次都要在编辑器、终端、`kubectl get` 之间切换，心智负担远大于操作成本。扩展把这些动作并进同一屏，等于把「观察」和「修改」放在一起——这跟可观测性讲的是同一件事：缩短从信号到动作的距离。

## 持续演进

这个扩展正在快速增加新特性。在 0.21.0 中，团队加入了 OCI 支持，这是 Flux 原生支持的能力。如果想看视频演示，可以看 Annie Talvasto 与 Kingdon Barrett 在 CNCF 网络研讨会系列里做的那场分享。

在 0.22.0 中，加入了对 Azure AKS/Arc 的基础支持。后续版本会新增一套面向新手的图形化流程，用通用的 Flux Source（Git、OCI、Bucket、`HelmRepository`）与 Workload（`Kustomization`、`HelmRelease`）资源，以及 Azure 的 `FluxConfig` 资源，来创建完整的 Flux 配置。

团队已经开始把扩展的实现从 shell out 调用命令改为调用 Kubernetes 与 Azure 的 JavaScript API。这项工作完成后，扩展的响应速度与性能将显著提升。

## 加入社区

扩展背后的团队非常欢迎反馈。如果你喜欢看到的东西，请给[GitHub 上的扩展](https://github.com/weaveworks/vscode-gitops-tools)点个 star；如果缺什么就提 issue，如果可以就发 PR。

任何反馈都非常欢迎！

---

## 总结

- **它不替代 Flux，只是换了个前端。** 所有调和动作仍然由集群里的 Flux 控制器完成，扩展只负责触发与展示，因此团队已有的 GitOps 流程和安全模型不需要改动。
- **门槛低，但要先装三样东西。** `kubectl`、`flux`、`git` 缺一不可；`az`/`docker` 是可选项，只在你连 Azure 集群或用容器 registry 时才需要。
- **最常见的收益是排障。** GitOps Output 面板里能看到 CLI 命令轨迹、组件版本和控制器日志，「为什么没生效」这类问题不用再切三个终端去拼线索。
- **版本演进跟着 Flux 走。** 0.21.0 对齐 OCI，0.22.0 对齐 Azure，说明扩展的能力边界基本由 Flux 主项目的能力边界决定。
- **实现路线正在从 shell out 迁到 JS API。** 这不只是性能问题：摆脱对本地 CLI 的进程依赖后，扩展在不同平台上的行为一致性也会更好。

一句话概括：这是把 Flux 的操作面塞进 VS Code 的薄封装，适合已经用 VS Code 的团队低成本试水，不适合替代既有的多租户平台 UI。
