# LitmusChaos 3.0 发布：混沌工程的演进

> 原文标题：Unveiling LitmusChaos 3.0: embracing evolution in chaos engineering
> 原文链接：https://www.cncf.io/blog/2023/10/05/unveiling-litmuschaos-3-0-embracing-evolution-in-chaos-engineering/
> 发布日期：2023-10-05

---

## 核心要点

- LitmusChaos 3.0 重写了 UI，底层换成 Harness 的 UIcore 库，交互与视觉一并更新。
- 新增「环境（Environments）」概念，用来分组管理跨集群、跨环境的 Chaos Infrastructure。
- 新增 Chaos Studio，把调参这件事从配置文件搬进可视化界面。
- 韧性探针（Resilience Probes）改为插件化架构，可写一次复用多次，用于稳态校验。
- 术语全面重命名：Agents/Delegates → **Chaos Infrastructures**，Scenarios/Workflows → **Chaos Experiments**，原来的 Chaos Experiments → **Chaos Faults**。
- 开箱支持 MongoDB 副本集，可通过 Bitnami Mongo 的 Helm Chart 安装。

## 导读

这是一篇项目方发布的版本公告，信息密度集中在「改了什么名字」和「多了什么功能」两件事上。最容易被忽略但影响最大的是术语重命名——3.0 里的 "Chaos Experiment" 和 2.x 里的 "Chaos Experiment" 不是同一个东西，升级时照旧文档抄 YAML 会踩坑。功能层面，Environments 解决的是多集群下的组织问题，Chaos Studio 解决的是调参门槛，韧性探针的插件化则直接关系到「实验做完怎么判断系统确实恢复了」。文章最后指向 3.0.0 的 Release notes，具体字段变更需要回那里核对。

---

我们很高兴宣布 LitmusChaos 3.0 正式发布，这标志着混沌工程领域的一次显著进步。本次发布包含大量令人期待的新功能与增强，能让用户把混沌实验推进到新的层次。下面来看看 LitmusChaos 3.0 都能带来什么：

## 全新改版的用户体验

在 LitmusChaos 3.0 中，我们重构了用户界面（UX），提供更清爽、更直观的体验。新的 UI 现在使用 [Harness UIcore 库](https://uicore.harness.io/)，承诺带来更顺畅的用户旅程。

## 用「环境」组织混沌基础设施

环境（Environments）让用户可以更有效地组织和管理自己的混沌基础设施（Chaos Infrastructures）。无论你是在不同集群还是不同环境中运行混沌实验，这个功能都能帮助简化操作。

## Chaos Studio：简化实验调参

我们引入 Chaos Studio，这是一个强大的工具，简化了混沌实验的调参过程。借助 Chaos Studio，用户可以轻松微调混沌参数与配置。告别复杂的设置流程，迎来精简的混沌工程。

## 韧性探针成为一等公民

LitmusChaos 3.0 认可韧性探针（Resilience Probes）在混沌工程中的重要性。现在韧性探针支持插件化架构，这意味着用户可以「写一次、用多次」，从而为稳态校验提供完整支持，并提升系统韧性。

## 支持 MongoDB 高可用

我们很高兴宣布，LitmusChaos 3.0 为 MongoDB 副本集提供了开箱即用的支持。你现在可以通过 Bitnami Mongo 用 Helm 安装 MongoDB 副本集，从而把混沌工程无缝集成进 MongoDB 基础设施。

## 术语变更

我们相信清晰与一致的重要性。本次发布中，我们细化了术语，使其更好地反映实际功能：

- **Chaos Agents/Delegates** 现在称为 **Chaos Infrastructures**。
- **Chaos Scenarios/Workflows** 现在称为 **Chaos Experiments**。
- **Chaos Experiments** 已更名为 **Chaos Faults**。

**API 重构与代码架构改进**

在幕后，我们投入了大量精力做 API 重构、补充后端单元测试、改进代码架构。这些变更提升了开发者体验，让向 LitmusChaos 生态贡献代码变得更容易。更多信息请访问 [LitmusChaos 网站](https://litmuschaos.io/)。

> 💡 **译注**：为什么这次重命名要单独拎出来讲？因为混沌工具链里的三层概念一直被混着叫：**基础设施**（跑实验的执行器）、**实验**（一组故障按什么顺序、什么条件执行）、**故障**（单个原子动作，比如 pod-delete、network-loss）。2.x 时代 "Chaos Experiment" 指的是单个故障，而 3.0 把它提升到了「实验编排」这一层，原来的单故障改叫 Chaos Fault。如果升级时直接沿用旧的 ChaosEngine YAML 或 Grafana 面板里的实验名，很容易对不上号——先核对 3.0.0 的 release notes 再改。

我们迫不及待想看到这次发布能激发哪些精彩的实验与创新。感谢你成为 LitmusChaos 社区的一员！

对这些即将到来的功能感到兴奋吗？加入 [Litmus 社区](https://kubernetes.slack.com/messages/CNXNB0ZTN)（Kubernetes Slack 上的 #litmus 频道），与我们分享你的想法！

Release notes：[https://github.com/litmuschaos/litmus/releases/tag/3.0.0](https://github.com/litmuschaos/litmus/releases/tag/3.0.0)

---

## 总结

- **这是一次 UX 与概念模型的双重重构**，不是单纯的版本号递进。UI 换成 Harness UIcore，术语体系随之重排，两者是配套的。
- **Environments 解决多集群治理**：当混沌基础设施分布到多个集群时，扁平列表会迅速失控，环境这一层分组是必要的中间抽象。
- **Chaos Studio 降低的是调参门槛**，而不是实验能力的上限——它把原本需要改 YAML 的参数微调变成了界面操作，适合把实验交给非平台团队维护的场景。
- **韧性探针插件化才是长期价值所在**：稳态校验的逻辑（延迟阈值、错误率、业务指标）在各团队之间高度相似，写一次复用多次能显著减少重复定义。
- **升级前务必核对术语映射**，这是最容易在自动化流水线里静默失败的地方：名字变了，但语义边界也变了。

一句话概括：LitmusChaos 3.0 把混沌实验从「一堆执行器加脚本」推进到有明确层次的生产工具，代价是升级时需要重新对一遍术语。
