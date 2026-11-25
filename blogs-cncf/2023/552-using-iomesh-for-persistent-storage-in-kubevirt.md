# 在 KubeVirt 中使用 IOMesh 作为持久化存储

> 原文标题：Using IOMesh for persistent storage in KubeVirt
> 原文链接：https://www.cncf.io/blog/2023/10/04/using-iomesh-for-persistent-storage-in-kubevirt/
> 发布日期：2023-10-04

---

## 核心要点

- KubeVirt v1.0 于 2023 年 7 月 11 日发布，把 VM 纳入 Kubernetes API 管理，运维人员只需懂 Kubernetes 一套操作即可同时管理容器与虚拟机。
- 选型的硬门槛有两条：VM 的快照 / 恢复 / 克隆依赖 CSI 的 VolumeSnapshot 能力（且 API 版本必须是 v1），热迁移则要求持久卷支持 RWX 访问模式。
- 推荐组合是「块存储 + Kubernetes 原生（CSI Driver + 声明式 API）+ 存储与计算融合部署」，融合部署靠 I/O 本地化换性能。
- 案例中的视频渲染业务提的门槛是单节点随机读 100K+、随机写 40K+ IOPS，顺序带宽 1GiB/s；实测 IOMesh 分别达到 130K+、45K+ IOPS 与 1.6GiB/s+。
- 融合 VM 与容器管理有两条路线：容器为中心（KubeVirt，Kubernetes 跑裸金属）与共存（Kubernetes 跑在 VM 里），Gartner 认为前者的采用率在上升。

## 导读

这是一篇由 IOMesh 团队撰写的客座文章，落点在「KubeVirt 该配什么样的存储」，而不只是产品介绍。文章先把 KubeVirt v1.0 的意义讲清楚——VM 变成 Kubernetes 里的一等公民，运维负担因此大幅下降；接着给出容器为中心与共存两条融合路线的对比，说明为什么前者更省运维成本。真正有复用价值的是第二节那份选型清单：哪些能力是生产可用性的前提，哪些是 KubeVirt 特有的硬要求。最后用一个视频渲染的案例给出可对照的数字，读者可以据此判断自己的业务是不是同一类负载。

---

2023 年 7 月 11 日，KubeVirt 社区正式宣布 KubeVirt v1.0 发布。作为一个完全成熟的 Kubernetes 虚拟机管理方案，KubeVirt 为用户现代化 IT 基础设施提供了另一种选择：配合 Kubernetes 的持久化存储，用户可以在 Kubernetes 之上同时便利地运行 VM 与容器，而无需担心集群的稳定性与性能。

作为领先的企业级 Kubernetes 原生分布式存储，IOMesh 能为 KubeVirt 中的 VM 与容器提供出色的性能与高可用。下文将深入探讨 Kubernetes 存储在支撑 KubeVirt 时的关键能力，并通过一个案例看看 IOMesh 的表现。

## Gartner：VM 与容器的管理融合正在主导 Kubernetes 部署

云原生技术加速了 IT 基础设施的现代化进程，同时也引入了新的管理挑战。挑战之一就是：如何把既有的虚拟化工作负载与新的容器工作负载放在同一个平台上，并实现两者的统一管理。为解这道题，一批聚焦「VM 与容器管理融合」的项目应运而生。

目前，VM 与容器管理的融合有两条基本路线：

- **容器为中心（Container-centric）**：在这类方案中，用户在部署于裸金属之上的 Kubernetes 集群里创建、运行和管理 VM。借助 Kubernetes API，用户可以在同一个集群中对 VM 和容器实现集中管理。示例方案：KubeVirt。
- **共存（Coexist）**：在这类方案中，用户在虚拟化环境里创建、运行和管理 VM 与容器。用户部署 hypervisor（或 HCI），用若干台 VM 承载 Kubernetes 集群，这些集群与 VM 一起通过虚拟网络统一管理。示例方案：VMware Tanzu 与 [SmartX SKS](https://www.smartx.com/global/smtx-kubernetes-service/)。想进一步了解共存方案，可参阅：[Kubernetes on VMs vs. Bare Metal: Comparison of Architecture and Capabilities](https://www.smartx.com/blog/2023/08/k8s-deployment-environment-comparison-en/)。

{{< figure src="/images/posts/cncf/552-using-iomesh-for-persistent-storage-in-kubevirt/01-two-routes.svg"
    caption="两条融合路线：共存方案里 Kubernetes 跑在 hypervisor 之上的 VM 中；容器为中心方案里 Kubernetes 直接跑在裸金属上，VM 由 KubeVirt 以 Pod 形式承载，与容器共用同一套 API。" >}}

作为容器为中心的方案，KubeVirt 让用户通过 Kubernetes API 集中管理容器与 VM。由于管理员只需熟悉 Kubernetes 的操作，这降低了运维（O&M）的复杂度。此外，传统虚拟化依赖厂商的私有 API，而 KubeVirt 通过 Kubernetes API 与 Kubernetes 无缝集成；这种紧密集成让用户可以轻松接入 Kubernetes 丰富的生态，使用其中的监控、日志、网络、存储等各类工具。

这正是 Gartner 在《Market Guide for Container Management》中强调的：与使用裸金属服务器相比，越来越多的用户转向把 VM 与容器管理融合起来的方案；借助统一平台，用户可以兼得两种 IT 架构的优势，并按自己偏好的节奏推进 IT 转型。

## 如何挑选对 KubeVirt 友好的存储？

要充分释放 KubeVirt 在集中管理上的潜力，底层存储必须能同时为容器和 VM 提供高性能。因此块存储可能是更好的选择。此外，存储方案还应对 KubeVirt 友好，也就是能为 KubeVirt 中的 VM 提供那些高级特性。

- **生产可用的 Kubernetes 原生块存储**
  - Kubernetes 原生：存储方案应使用 Kubernetes 原生技术（例如原生 CSI Driver 与声明式 API），为生产环境中的有状态应用提供稳定支撑。
  - 融合部署：存储与计算融合部署可以提升性能（即通过 I/O 本地化）以及 VM 与容器管理的效率。
  - 高可扩展性：允许用户从小规模起步，后续按需扩容，而不必频繁更换 IT 基础设施组件。

- **对 KubeVirt 友好的特性**
  - VM 快照、恢复与克隆：KubeVirt 通过 Kubernetes CSI Driver 的 VolumeSnapshot 能力实现 VM 快照与恢复。因此存储方案的 CSI Driver 应支持该能力。用户还应确保 Kubernetes VolumeSnapshot API 的版本为 v1。KubeVirt 使用快照与恢复 API 来实现 VM 克隆。
  - 热迁移：存储的持久卷应支持 RWX，才能实现 VM 热迁移。

> 💡 **译注**：为什么热迁移非要 RWX 不可？热迁移的过程是「目标节点先把 VM 的磁盘挂上、内存状态同步过去，然后瞬间切换」。如果持久卷是 RWO（只能被一个节点挂载），目标节点就挂不上盘，KubeVirt 要么只能冷迁移，要么得先在块层做一次全量拷贝——迁移时间会随磁盘容量线性增长，几百 GB 的盘基本不可接受。RWX 让源节点和目标节点同时看到同一份数据，迁移的代价就从「拷数据」降到「拷内存页」。所以这里说的 RWX 通常指块存储通过 CSI 提供的多节点读写，而不是只有 NFS 一类文件存储才做得到。

## IOMesh：为 KubeVirt 中的容器与 VM 提供可靠、高性能的分布式存储

IOMesh 是企业级的 Kubernetes 原生分布式存储方案。借助 Kubernetes 原生的运维方式与工具，IOMesh 可以完全融入 Kubernetes 生态，通过融合部署为 KubeVirt 中的容器与 VM 提供生产就绪的存储服务。

## 案例研究

一家视频技术研发公司正在开发离线视频渲染服务，核心应用运行在 KubeVirt 中的 VM（Windows + Linux）与容器上。

由于这些应用对存储性能与可用性要求很高，该用户评估并测试了多种云原生存储方案，但没有一个能满足预期。用户的关键需求如下：

- 存储类型：云原生分布式存储。
- 高级特性：多副本策略以保证高可用。
- 性能要求：高随机读写 IOPS 与顺序读写带宽。
  - 随机读 IOPS（单节点）：100K+。
  - 随机写 IOPS（单节点）：40K+。
  - 顺序读写带宽（单节点）：1GiB/s。
- 其他特性：生产级的可靠性与稳定性。低开销。

为了找到合适的存储方案，用户尝试了更多选项，并对 IOMesh 做了性能测试。结果令人印象深刻：在模拟生产环境中，IOMesh 的单节点随机读写 IOPS 分别达到 130K+ 与 45K+，顺序读写带宽超过 1.6GiB/s。此外，IOMesh 丰富的高级特性也帮助提升了 Kubernetes 集群的可用性。

想了解更多 IOMesh 相关信息，请参阅 [IOMesh 文档](https://docs.iomesh.com/deploy-iomesh-cluster/install-iomesh)，并加入 [IOMesh 的 Slack 社区](https://iomesh.slack.com/join/shared_invite/zt-pnqohdau-vZnhWMsm0ETSbPA_AJGCRw#/shared-invite/email)获取更新与社区支持。

### 参考

1. Market Guide for Container Management, Gartner — <https://www.gartner.com/document/4012524>

---

## 总结

- **KubeVirt v1.0 的实质变化是管理面收敛**：VM 不再是 Kubernetes 之外的另一个世界，管理员用一套 Kubernetes 操作就能覆盖容器与虚拟机，这是运维成本下降的主要来源。
- **选存储先看 KubeVirt 的硬依赖**：VolumeSnapshot v1 决定快照、恢复、克隆能不能用；RWX 决定热迁移能不能做。这两项不满足，KubeVirt 的高级能力就废了一半。
- **块存储优于文件存储的直觉来自 VM 的 I/O 特征**：VM 的系统盘是块设备语义，直接给块设备比套一层文件系统少一次转换。
- **融合部署的收益是 I/O 本地化**：数据落在本机磁盘上，读操作不必走网络，对随机读 IOPS 这类指标影响最大。
- **本文的性能数字来自厂商的模拟生产环境测试**，量级可作参考，但与自身负载的匹配度仍需自行验证——尤其是副本数、网络和盘型不同，结果差异会很大。

一句话概括：KubeVirt 让 VM 用上了 Kubernetes 的调度与生态，而能不能用好，取决于底层存储是否原生、是否支持 RWX 与快照。
