# 巴黎 KubeCon + CloudNativeCon Europe：数据保护工作组深度解析专场

> 原文标题：Data Protection Working Group deep dive session at KubeCon + CloudNativeCon Europe in Paris
> 原文链接：https://www.cncf.io/blog/2024/02/13/data-protection-working-group-deep-dive-session-at-kubecon-cloudnativecon-europe-in-paris/
> 发布日期：2024-02-13
> 原文作者：Dave Smith-Uchida

---

## 核心要点

- 数据保护工作组（Data Protection Working Group）关注的是 Kubernetes 上数据的**可用性与保全**——备份、恢复、远程复制，以及如何把这些流程编排起来。
- 专场时间已定：**3 月 21 日 11:55**，巴黎 KubeCon + CloudNativeCon Europe，由 VMware 云原生存储技术负责人 Xing Yang 与作者 Dave Smith-Uchida 共同主讲。
- 内容分三块：为什么 Kubernetes 需要数据保护、工作组自身的组织结构、以及进行中的项目更新——重点是目前正在推进的 **Changed Block Tracing KEP**。
- 工作组的成员构成是双向的：既包括用 Kubernetes 跑业务的人，也包括为这个平台做应用、存储和数据保护方案的人，任何关心数据保护的人都可以参与。
- 数据库、对象存储等有状态应用正在持续迁入 Kubernetes，这是这个领域从「边缘话题」变成「必修课」的直接原因。

## 导读

这篇是一则很短的活动通告，核心信息其实只有三条：什么时间、讲什么、以及这个工作组是干什么的。但它顺带点出了一个容易被忽略的背景——当数据库和对象存储这类有状态负载搬进 Kubernetes 之后，「数据怎么备份、怎么恢复、怎么复制到异地」就从存储团队的问题变成了平台团队必须回答的问题。如果你正在为集群里的有状态负载设计备份方案，这场专场里的 Changed Block Tracing KEP 部分值得留意，它关系到增量备份能不能只传变化的块。

---

Kubernetes 上的数据正处于增长之中，数据库、对象存储以及其它有状态应用正在向这个平台迁移。数据保护工作组（Data Protection Working Group）聚焦于 Kubernetes 的数据可用性与保全——备份、恢复、远程复制，以及为便利和编排这些流程所做的工作。在 [KubeCon + CloudNativeCon 巴黎站的数据保护工作组深度解析专场（3 月 21 日，11:55）](https://kccnceu2024.sched.com/event/1Yhh4/kubernetes-data-protection-wg-deep-dive-dave-smith-uchida-kasten-by-veeam)，Xing Yang（云原生存储技术负责人，VMware）和我将覆盖以下话题：

- Kubernetes 为什么需要数据保护
- 数据保护工作组的组织结构
- 进行中的项目更新，例如 Changed Block Tracing KEP

数据保护工作组的成员既有使用 Kubernetes 的人，也有为这个平台构建应用、存储与数据保护方案的人。我们欢迎任何关心 Kubernetes 上数据保护的人加入。欢迎来参加我们的专场，交流想法、学习、了解如何做贡献，也告诉我们你的需求是什么！

> 💡 **译注**：Changed Block Tracing KEP 之所以是这场专场的重头戏，是因为它是增量备份的前提。现在大多数 CSI 备份靠的是「定期全量快照 + 事后比对」，代价是卷越大备份窗口越长；改变块追踪的思路是让存储层在写入时就记下哪些块变过，备份工具只需拉取这份变更记录，从而把备份从「扫全卷」变成「读增量」。这也是为什么它必须由 KEP 走 Kubernetes 的标准化流程——它要求 CSI 驱动暴露新的能力，不是某个备份厂商自己能决定的事。

也欢迎到 Veeam 的展位（E11）看看，现场会有我们 Kasten K10 数据保护产品的演示，也能和我们的领域专家当面聊。[点这里了解更多关于 Kubernetes 数据保护工作组的信息。](https://github.com/kubernetes/community/blob/master/wg-data-protection/README.md)

---

## 总结

- **这场专场的定位是「工作组工作报告」而不是产品发布**：它讲的是工作组在解决什么问题、怎么组织、在手项目进展到哪一步。
- **Changed Block Tracing KEP 是最值得关注的进行中项目**：它决定增量备份能否只传变化块、而非反复扫描全卷，直接影响备份窗口与成本。
- **有状态负载上云是这个工作组存在的理由**：数据库与对象存储迁入 Kubernetes 之后，备份/恢复/远程复制就不再是存储厂商的私事，而需要平台层标准化。
- **参与门槛很低**：工作组对使用者与方案提供者同时开放，专场本身也是收集需求、招募贡献者的场合。
