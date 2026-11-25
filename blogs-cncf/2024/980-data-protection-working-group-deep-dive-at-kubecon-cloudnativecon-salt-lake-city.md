# KubeCon + CloudNativeCon 盐湖城站：数据保护工作组深度解析

> 原文标题：Data Protection Working Group deep dive at KubeCon + CloudNativeCon Salt Lake City
> 原文链接：https://www.cncf.io/blog/2024/10/21/data-protection-working-group-deep-dive-at-kubecon-cloudnativecon-salt-lake-city/
> 发布日期：2024-10-21

---

## 核心要点

- Data Protection Working Group（DPWG）在 KubeCon + CloudNativeCon Salt Lake City 的专场定于 **11 月 13 日 14:30**，覆盖备份、恢复、远程复制与流程编排。
- Changed Block Tracking（CBT）进入 Kubernetes 与 CSI，KEP 编号 **3314**，在 **Kubernetes 1.32** 中处于 **beta**；它把大卷备份从「全量拷贝」压成「只拷变更块」。
- Volume Group Snapshots（KEP **3476**，SIG Storage）一次性给一组卷打同一时间点的快照，避免为了卷间一致性而 quiesce 应用。
- DPWG 已发布《何时需要 Kubernetes 数据保护》白皮书，并正在编写《为数据保护准备 Kubernetes 应用的最佳实践》新白皮书。
- CBT 与 Volume Group Snapshot 这两项能力此前只以各家存储厂商的**私有 API** 形式存在，K8s 的价值在于把它们标准化。

## 导读

Kubernetes 早已不只是「无状态容器的编排器」——数据库、对象存储、以及直接用 API server 存状态的云原生应用，都把数据放在了集群里。数据进来了，保护数据的责任也就跟着进来了：备份、恢复、跨站复制，以及让这些流程能够被编排。这篇是 DPWG 在 KubeCon + CloudNativeCon Salt Lake City 专场前的预告，两位主讲人之一 Dave Smith-Uchida 把四个议题的「为什么」讲了一遍：为什么需要数据保护、CBT 怎么降备份成本、卷组快照怎么解决多卷一致性、以及应用侧要做什么准备。文中给出的 KEP 编号与版本状态是这篇文章最有价值的部分。

---

*社区投稿，作者 Dave Smith-Uchida，Veeam 技术负责人（[Linkedin](https://www.linkedin.com/in/dave-smith-uchida/)，[GitHub](https://github.com/dsu-igeek)）*

Kubernetes 上的数据正在增长：数据库、对象存储以及其他有状态应用不断迁移到这个平台。Data Protection Working Group（DPWG）关注的是 Kubernetes 上的数据可用性与数据保全——包括备份、恢复、远程复制，以及对这些流程的支撑与编排。在 [KubeCon + CloudNativeCon Salt Lake City 的 Data Protection Working Group Deep Dive（11 月 13 日 14:30）](https://sched.co/1hovn)上，Broadcom/VMware 云原生存储技术负责人 Xing Yang 和我将覆盖以下议题：

- Kubernetes 为什么需要数据保护
- Changed Block Tracking（CBT）深度解析
- Volume Group Snapshots 深度解析
- 《为数据保护准备 Kubernetes 应用的最佳实践》白皮书（新项目）
- Data Protection Working Group 的组织结构
- 如何参与 Data Protection Working Group

## **Kubernetes 为什么需要数据保护**

Kubernetes 最初的使命是「无状态容器编排器」，数据存储交给外部服务；如今它已经演变成一个在集群内同时承载数据与状态的平台。状态既可以存放在 Persistent Volume（PV）里，也可以存放在 Kubernetes 资源里——云原生应用会直接利用 Kubernetes API server 来保存自己的工作信息。Kubernetes 从无状态平台演化为有状态平台，随之而来的需求是：保护存放在 Kubernetes 中的数据，使其免于丢失、损坏，以及勒索软件攻击之类的威胁。Data Protection Working Group 已经发布了一份白皮书，说明「什么情况下你需要在 Kubernetes 上做数据保护」。我们会在 KubeCon 的专场里讲其中的要点，在此之前，欢迎先读这份文档：<https://github.com/kubernetes/community/blob/master/wg-data-protection/data-protection-workflows-white-paper.md>

## **Changed Block Tracking（CBT）深度解析**

Data Protection Working Group 一直在推进把 CBT 加到 Kubernetes 与 Container Storage Interface（CSI）中。CBT 通过跟踪两次快照之间发生变化的块，来提升大容量卷的备份与复制性能。执行备份时，备份系统先创建一个卷快照，再取回「自上一次备份快照以来发生变化的块列表」，只复制这些块。

下图示意这条增量路径：

{{< figure src="/images/posts/cncf/980-data-protection-working-group-deep-dive-at-kubecon-cloudnativecon-salt-lake-city/01-cbt-flow.svg"
    caption="CBT 增量备份路径：本次快照与上一份快照做差，得到变更块列表，只拷贝差异部分。" >}}

许多存储系统（传统存储与云存储都有）实现了 CBT，但对应 API 是私有的。既然 Kubernetes 已经为卷的分配、挂载、快照与克隆建立了标准 API，那么把 CBT 也纳入标准 API，就是存储系统标准化的下一步。Veeam Kasten 一直是使用私有 CBT 系统做 Kubernetes 数据保护的先行者，我们也很荣幸参与创建了 Kubernetes CBT API——它目前在 Kubernetes 1.32 中处于 beta 阶段。

> 💡 **译注**：CBT 的价值不在「能备份」，而在「备份成本随变更量而不是卷容量增长」。一个 10 TB 的卷如果每天只改 20 GB，全量备份每天要搬 10 TB，增量只要搬 20 GB——这直接决定了备份窗口能否压进可接受范围，以及 RPO 能不能做到小时级甚至分钟级。这也是为什么标准化 API 比某家厂商的实现更重要：没有标准接口，备份软件就得为每种存储后端写一套适配。

Changed Block Tracking 的 KEP：<https://github.com/kubernetes/enhancements/issues/3314>

## **Volume Group Snapshots 深度解析**

Volume Group Snapshot 是另一项支撑数据保护的 Kubernetes 增强。当一个应用使用多个卷时，对全部卷取一份一致的快照非常重要。在应用运行期间逐个卷打快照，可能造成卷之间的数据不一致，产出的备份甚至可能无法使用。获得一致性的一种办法是先 quiesce 应用，再逐个给它使用的卷打快照；但这个过程可能耗时相当长，而应用在 quiesce 状态下是不可用的。Volume Group Snapshot 把组内所有卷一起打快照，无需为了达成一致性而 quiesce 应用。

下图对比了两种做法：

{{< figure src="/images/posts/cncf/980-data-protection-working-group-deep-dive-at-kubecon-cloudnativecon-salt-lake-city/02-volume-group-snapshot.svg"
    caption="逐个卷快照与 Volume Group Snapshot 的差别：后者用一次组快照换取卷间同一时间点，代价是依赖存储侧支持。" >}}

与 CBT 一样，这项能力同样由许多存储系统提供，但只通过私有 API 暴露。

> 💡 **译注**：多卷一致性之所以是硬需求，是因为卷之间往往存在引用关系——比如数据库的数据卷和 WAL 卷，两个卷分别打快照，恢复出来的状态可能对不上，轻则回滚重放失败，重则数据损坏。而用 quiesce 换一致性等于拿可用性做交换，对大业务来说是不可接受的。注意 Volume Group Snapshot 只保证「同一时间点」，不保证应用层语义一致（比如内存里尚未刷盘的数据），应用侧仍需配合检查点机制。

Volume Group Snapshot 的 KEP：<https://github.com/kubernetes/enhancements/tree/master/keps/sig-storage/3476-volume-group-snapshot>

## **白皮书：为数据保护准备 Kubernetes 应用的最佳实践**

工作组的一个新项目是编写《为数据保护准备 Kubernetes 应用的最佳实践》白皮书。在使用备份与恢复这类数据保护方案时，应用需要以特定方式组织，才能让备份与恢复流程产出一致的备份、并把应用恢复到可用状态。这是一个进行中的项目，我们邀请所有人加入，分享自己的需求、经验和想法，探讨如何最好地为应用做好数据保护准备。

## **Data Protection Working Group 的组织结构**

Data Protection Working Group 由这样一群人组成：他们使用 Kubernetes，并为这个平台构建应用、存储与数据保护方案。我们对任何关心 Kubernetes 上数据保护的人开放。欢迎来参加我们的专场交流想法、了解如何贡献，也把你们的需求告诉我们！

[点击这里了解 Kubernetes Data Protection Working Group 的更多信息。](https://github.com/kubernetes/community/blob/master/wg-data-protection/README.md)

## **欢迎来 KubeCon + CloudNativeCon North America 2024 找我们！**

欢迎到 Veeam 展台（#K7）观看 Veeam Kasten 数据保护方案的现场演示，并与我们的主题专家交流。

### **Kanister**

Kanister 是一个用于 Kubernetes 上数据保护与数据管理的开源框架。它是 CNCF Sandbox 项目，地址：<https://www.kanister.io/>。

欢迎来 [KubeCon + CloudNativeCon Salt Lake City 的 Data Protection Working Group Deep Dive（11 月 13 日 14:30）](https://sched.co/1hovn)找 Xing 和我。

---

## 总结

- **CBT 与卷组快照是同一件事的两个面**：前者降低备份的数据搬运量，后者解决多卷备份的时间点一致性；两者此前都是存储厂商私有能力，现在通过 KEP 3314（1.32 beta）和 KEP 3476 进入标准 API。
- **CBT 的前提是「已有基准快照」**：第一次备份必然是全量，增量收益从第二次开始；变更块的粒度、以及「变更块列表」本身的可靠性，决定了备份能否真正缩短窗口。
- **卷组快照不等于应用一致性**：它只保证组内卷处于同一时间点，内存中未落盘的数据仍需应用侧的检查点或 quiesce 配合。
- **最容易踩的坑在应用侧**：备份能跑通不代表恢复能跑通；应用如果没有按数据保护的要求组织（例如依赖多个卷之间隐含的顺序），恢复出来的状态可能不可用。
- **参与方式很直接**：DPWG 是开放工作组，白皮书与 KEP 都在 GitHub 上，需求的表达渠道就是工作组本身。
- 一句话概括：Kubernetes 既然已经承载了状态，备份/恢复/复制就该像分配卷一样，有一套跨厂商的标准接口。
