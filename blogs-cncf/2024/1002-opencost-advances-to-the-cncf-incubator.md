# OpenCost 晋升 CNCF 孵化器（Incubator）

> 原文标题：OpenCost advances to the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2024/10/31/opencost-advances-to-the-cncf-incubator/
> 发布日期：2024-10-31

---

## 核心要点

- OpenCost 于 **2024 年 10 月**从 CNCF Sandbox 晋升为 **Incubating** 项目，意味着成本可见性被认定为 Kubernetes 的基础能力之一。
- 项目最初由 **Kubecost** 主导、Amazon、Adobe、Google、Microsoft、SUSE 等组织专家共同发起，以厂商中立的方式标准化 Kubernetes 成本核算。
- 核心能力是**按 service / deployment / container 等维度实时分摊成本**，跨 AWS、Google Cloud、Azure 与本地基础设施使用同一套模型。
- 已集成主流云厂商的 billing API，并支持把成本数据导出到 **Prometheus**。
- 通过 **OpenCost Plugins** 插件框架，把成本监控扩展到 Datadog、OpenAI、MongoDB Atlas 等外部服务。
- 与 **FinOps Foundation** 对齐，为 Kubernetes 场景的 FinOps 实践者提供成本优化的方法论支撑。

## 导读

这篇是 OpenCost 团队为项目晋升 CNCF 孵化阶段写的公告，由 OpenCost 博客交叉发布。文章没有停在「恭喜晋升」上，而是把晋升当作一次能力盘点：为什么 Kubernetes 成本管理需要一个厂商中立的开源标准、从 Sandbox 到 Incubating 在 CNCF 语境里意味着什么、以及项目已经落了哪些具体集成。对正在被 Kubernetes 账单困扰的团队来说，值得关注的是它给出的分摊维度与导出路径——这两点决定了它能否嵌进你现有的可观测性栈。文末也交代了下一步方向：更多集成、更细的实时监控、对多云与混合云的更深支持。

---

*本文交叉发布于 [OpenCost 博客](https://www.opencost.io/blog/cncf-incubation)，作者 [Ajay Tripathy](https://github.com/AjayTripathy)*

OpenCost 项目自豪地宣布：我们已经达到 CNCF Incubating 状态！这段旅程中的这个里程碑，凸显了为 OpenCost 贡献的社区所付出的大量投入。我们要感谢来自全球各地组织的开发者、Kubernetes 实践者和 FinOps 团队，是他们让这个项目持续有意义。

云原生的采用仍在加速，对清晰、可管理的 Kubernetes 成本洞察的需求也同步增长。OpenCost 正是为满足这一需求而生——它是一个开源工具，目标是让 Kubernetes 成本管理更易获得、更加标准化。OpenCost 最初由 Kubecost 主导、并得到 Amazon、Adobe、Google、Microsoft、SUSE 等组织专家支持的协作项目，随后被接纳进入 CNCF Sandbox，以改进 Kubernetes 的成本管理。我们晋升为 CNCF Incubation，反映了社区的有力支持，也反映了项目所致力于解决的重要挑战。

> 💡 **译注**：CNCF 的项目成熟度分三档——Sandbox（试验田，看是否有持续贡献）、Incubating（已被证明在生产可用、社区健康、有明确治理）、Graduated（广泛采用的事实标准）。从 Sandbox 到 Incubating 不是「人气投票」，而是要提交 due diligence 材料，回答采用情况、安全实践、治理结构与发布流程等问题。所以这个晋升的实际含义是：OpenCost 的成本分摊模型已经被审计过一遍，可以放心当作基础设施依赖，而不只是一个实验性脚本。

## OpenCost 的重要性

OpenCost 填补了一个关键空白：在多云环境下提供对 Kubernetes 成本的实时可见性。凭借其厂商中立的框架，OpenCost 让团队能够按 Kubernetes service、deployment、container 等维度分摊成本。通过标准化成本分摊，OpenCost 帮助减少成本超支，并为预算规划提供可信的模型——无论你用的是 AWS、Google Cloud、Microsoft Azure 还是本地基础设施。

## 从 Sandbox 到 Incubating

在 CNCF 内部从 Sandbox 推进到 Incubation，代表着云原生与开源社区投下的一张信任票。达到这一状态的项目，会因其创新性与可靠性而被认可，同时也意味着它们具备广泛采用的潜力。对 OpenCost 而言，这次转变验证了项目针对 Kubernetes 成本难题的解决方案，也认可了这个工具正在成为大规模 Kubernetes 成本管理的基础组件。

## OpenCost 的关键里程碑

OpenCost 的成长非常可观。以下是一些值得注意的亮点：

- **更广的平台集成**：OpenCost 已集成主流云厂商的 billing API，并支持 Prometheus 以顺畅地导出成本数据。
- **社区驱动的开发**：来自 Adobe、Google、SUSE 以及许多其他组织的多元化贡献者群体，为打磨 OpenCost 做出了重要贡献，频繁的发布让项目保持灵活、有效与安全。
- **开源插件框架**：新增 [OpenCost Plugins](https://github.com/opencost/opencost-plugins)，可为 Datadog、OpenAI、MongoDB Atlas 等工具和服务提供成本监控。
- **FinOps 认证**：通过与 FinOps Foundation 对齐，OpenCost 为希望优化 Kubernetes 成本的 FinOps 实践者提供支持。

## OpenCost 的势头

作为一个 Incubating 项目，OpenCost 的未来是光明的，充满扩展能力的机会。我们期待开发新的集成、改进实时成本监控，并为多云与混合云环境提供更深入的支持。我们的进展依赖于用户社区，我们邀请任何对 Kubernetes 成本管理感兴趣的人加入我们，共同为 Kubernetes 运维构建一个可持续、透明的未来。

## 一起塑造 OpenCost 的未来

OpenCost 由我们社区的激情与专业能力驱动。我们鼓励你在 [GitHub](https://github.com/opencost) 上了解 OpenCost，并在 [CNCF Slack](https://cloud-native.slack.com/) 上与我们交流。我们正在共同打造一个面向全球 Kubernetes 团队的关键工具，帮助他们更有效、更透明地管理云成本。你要去 KubeCon NA 2024 吗？欢迎到 CNCF Project Pavillion 的 OpenCost 展台打个招呼。

---

## 总结

- **晋升 Incubating 的实质**是治理、安全与采用情况通过了 CNCF 的尽职调查，项目从「可以试」变成「可以依赖」。
- **成本分摊维度是核心价值**：按 service / deployment / container 拆账，才能把账单变成团队能认领的责任单元；只有集群总账对 FinOps 没有意义。
- **导出到 Prometheus 是关键的集成决策**：它让成本指标和你已有的可观测性栈共用同一套存储与告警链路，不必再维护第二套数据通道。
- **插件框架解决的是成本边界问题**：Kubernetes 成本只是云账单的一部分，Datadog、OpenAI、MongoDB Atlas 这类外部依赖同样要计入分摊。
- **厂商中立是它能成为标准的前提**：由 Kubecost 发起但交给 CNCF 托管，才可能被其他商业成本工具接受为共同底座。
- 一句话概括：OpenCost 把「Kubernetes 花了多少钱」从月末的账单惊吓，变成可以按 workload 归属、可以告警的实时指标。
