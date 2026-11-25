# Kubernetes v1.34：解耦的污点管理器转为稳定版

> 原文标题：Kubernetes v1.34: Decoupled Taint Manager Is Now Stable
> 原文链接：https://kubernetes.io/blog/2025/09/15/kubernetes-v1-34-decoupled-taint-manager-is-now-stable/
> 发布日期：2025-09-15

---

## 核心要点

- `SeparateTaintEvictionController` 特性门控在 Kubernetes 1.34 转为 GA：给节点打 `NoExecute` 污点与驱逐 Pod 这两件事，正式拆进两个独立组件。
- 拆分后 node lifecycle controller 只负责应用污点，驱逐流程由专属的 taint eviction controller 承担，两者可分别演进而互不牵连。
- 想退回旧行为，可以在 kube-controller-manager 上关闭该控制器：`--controllers=-taint-eviction-controller`。
- 该特性从 1.29 的 beta 走到 1.34 的 stable，KEP 编号为 3902。
- 结构上的收益很直接：基于污点的驱逐逻辑从此有独立控制器可改，也能被替换成自定义实现。

## 导读

这是一篇短小的稳定版公告，没有新增 API，也没有行为变更。它讲的是 Kubernetes 控制面里一次「职责切分」：原本 node lifecycle controller 既打污点又驱逐 Pod，现在只保留前一半。对普通用户来说几乎无感，但对想改驱逐策略、或想做自定义基于污点驱逐的团队，这意味着有了一个明确的接缝。文章还给出了关闭新控制器的开关。

---

这项增强把「管理节点生命周期」和「驱逐 Pod」的职责分离到两个不同的组件中。在此之前，node lifecycle controller 同时承担两件事：把不健康的节点标记上 `NoExecute` 污点，以及把 Pod 从这些节点上驱逐。现在，由专门的 taint eviction controller 负责驱逐流程，node lifecycle controller 则只专注于应用污点。这种分离不仅改善了代码组织，也让改进 taint eviction controller、或构建基于污点驱逐的自定义实现变得更容易。

下图是解耦之后的职责链路：

{{< figure src="/images/posts/kubernetes/672-kubernetes-v1-34-decoupled-taint-manager-is-now-stable/01-split.svg" caption="node lifecycle controller 只负责打 NoExecute 污点，taint eviction controller 监听污点后执行驱逐，两个控制器各有一处可替换的接缝。" >}}

## 有什么新变化？

特性门控 `SeparateTaintEvictionController` 在此版本中转为 GA。如果用户希望关闭基于污点的驱逐，可以选择在 kube-controller-manager 中设置 `--controllers=-taint-eviction-controller`。

> 💡 **译注**：为什么这次拆分值得单独发一篇稳定公告？因为「打污点」和「驱逐」耦合在一个控制器里时，想调整驱逐行为只能整块替换 node lifecycle controller，风险极高——它同时管着节点健康判定。拆成独立控制器后，驱逐策略可以单独演进、单独替换，甚至被第三方实现替代；而 `--controllers` 这个开关让「我需要旧行为」的集群有一条明确的退路，这也是 GA 的常见配套。

## 我该如何进一步了解？

更多细节请参考 [KEP](http://kep.k8s.io/3902)，以及 beta 阶段的公告文章：[Kubernetes 1.29: Decoupling taint manager from node lifecycle controller](/blog/2023/12/19/kubernetes-1-29-taint-eviction-controller/)。

## 如何参与贡献？

衷心感谢所有帮助完成这项特性设计、实现与评审，并推动它从 beta 走到 stable 的贡献者：

- Ed Bartosh (@bart0sh)
- Yuan Chen (@yuanchen8911)
- Aldo Culquicondor (@alculquicondor)
- Baofa Fan (@carlory)
- Sergey Kanzhelev (@SergeyKanzhelev)
- Tim Bannister (@lmktfy)
- Maciej Skoczeń (@macsko)
- Maciej Szulik (@soltysh)
- Wojciech Tyczynski (@wojtek-t)

## 总结

- **这是一次纯粹的职责重构**：没有新 API、没有新字段，kubelet 与用户视角的驱逐行为与之前一致，变的是控制面内部的边界。
- **GA 的判据是「可安全默认开启」**：`SeparateTaintEvictionController` 默认生效，说明这个拆分在生产规模下已被验证过足够多的版本。
- **`--controllers=-taint-eviction-controller` 是逃生门**：只在确实需要旧行为时使用，长期看应视为过渡手段而非配置项。
- **真正的价值在于可扩展性**：驱逐逻辑独立后，无论是上游改进还是下游自定义实现，都不必再触碰 node lifecycle controller 的健康判定代码。
- **排查驱逐问题时看对组件**：1.34 之后与「Pod 因污点被赶走」相关的日志和指标来自 taint eviction controller，而不是 node lifecycle controller。
