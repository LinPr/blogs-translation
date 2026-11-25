# Rook 发布首个大版本 v1.0

> 原文标题：Rook releases its first major milestone – v1.0
> 原文链接：https://www.cncf.io/blog/2019/05/02/rook-releases-its-first-major-milestone-v1-0/
> 发布日期：2019-05-02

---

## 核心要点

- Rook 在 2019 年 5 月发布 v1.0，这是自 2016 年 11 月首次公开以来第一个**大版本**，此前版本一路从 v0.1 走到 v0.9。
- 发布时项目在 GitHub 上刚突破 5,000 stars、累计下载接近 4,000 万次。
- Ceph operator 新增对 Nautilus 的支持（此前已支持 Luminous 与 Mimic），并把 Ceph 集群升级流程改为全自动，去掉易错的手工步骤。
- EdgeFS 增加了 OpenStack Swift 协议支持和 iSCSI 块存储 CSI driver，还提供了向导式（wizard）集群配置界面，作为直接写 YAML 的替代。
- NFS operator 加入 dynamic provisioning：Pod 申请 NFS 文件系统时，Rook 按需创建并准备好，无需人工介入。
- 下一步计划继续打磨各存储 provider，并通过与 Crossplane 集成来探索新资源类型的动态供给。

## 导读

这篇是 Rook v1.0 的发布公告，篇幅很短，但把「这个版本到底变了什么」讲清楚了：一个存储编排项目从 v0.x 走到 v1.0，重点不在新功能数量，而在把 Ceph 升级这类最容易出事的运维动作自动化，以及把 NFS 从「静态准备卷」推进到「按需供给」。读完你能知道 v1.0 相对 v0.9 的四个具体变化，也能看清 Rook 当时的技术路线——以 Ceph/EdgeFS/NFS 三个 operator 覆盖块、文件、对象三类存储，再往 Crossplane 那侧延伸控制面能力。

---

[Rook](https://rook.io/) 是一个面向 Kubernetes 的开源云原生存储编排器（storage orchestrator），自 2016 年 11 月首次公开发布以来，它和它活跃的社区一直在成长和演进。随着代码库经历一系列小版本逐步成熟——从[v0.1](https://github.com/rook/rook/releases/tag/v0.1.0) 的简陋起步，到去年年底的 [v0.9](https://github.com/rook/rook/releases/tag/v0.9.0)——我们非常高兴地宣布 Rook 的第一个**大版本**：[v1.0](https://github.com/rook/rook/releases/tag/v1.0.0)。

团队想感谢整个社区的所有活动与参与，这些对项目成长、走到这个重要里程碑至关重要。项目最近刚在 GitHub 上突破 5,000 stars，累计下载次数已接近 4,000 万次。

完整的细节可以读 Rook 的[博客](https://blog.rook.io/rook-v1-0-a-major-milestone-689ca4c75508)。以下是 v1.0 最值得关注的几个亮点：

- [rook.io 网站](https://rook.io/)做了彻底重设计：新的视觉体验、插图、用户指南和文档布局。
- [Ceph](https://ceph.com/) operator 现在支持 [Nautilus](http://docs.ceph.com/docs/nautilus/releases/nautilus/)，即 Ceph 的最新大版本，包含它的全部新特性与改进。Nautilus 与此前已支持的 [Luminous](http://docs.ceph.com/docs/master/releases/luminous/) 和[Mimic](http://docs.ceph.com/docs/master/releases/mimic/) 并存。同时，Ceph 集群升级流程现在完全自动化，通过去掉易错的手工步骤来保证升级成功。
- EdgeFS 新增了重要的存储协议支持：[OpenStack Swift](https://rook.io/docs/rook/v1.0/edgefs-swift-crd.html)，以及新的 iSCSI 块存储 [CSI driver](https://rook.io/docs/rook/v1.0/edgefs-csi.html)。还构建了全新的管理体验，包含友好的「向导」，作为直接管理 YAML 文件之外的另一种集群搭建方式。
- Rook 的 NFS operator 通过加入 [dynamic provisioning](https://kubernetes.io/blog/2017/03/dynamic-provisioning-and-storage-classes-kubernetes/) 支持，可用性大幅提升。现在当你的 Pod 申请一个 NFS 文件系统时，Rook 会按需创建并准备好它，无需任何人工干预。

> 💡 **译注**：这里说的 dynamic provisioning 之所以关键，是因为它把「存储供给」从运维动作变成了控制循环。此前用 NFS 通常要先在外部 NFS server 上手工建目录、再写 PV 指向它；加入 dynamic provisioning 后，PVC 一提交，operator 就去创建后端并绑定 PV，Pod 的启动路径里不再有人工环节——这也是 Rook 想把所有存储 provider 都收敛到同一套声明式模型里的原因。

展望未来，Rook 计划继续推进并成熟化它支持的所有存储 provider，同时在 [Rook framework](https://blog.rook.io/rooks-framework-for-cloud-native-storage-orchestration-c66278014df7) 上做更多投入。我们将通过与 [Crossplane](https://crossplane.io/) 集成，来探索新资源类型的动态供给——Crossplane 是由 [Upbound](https://upbound.io/) 创立的开源多云控制面，而 Upbound 正是 Rook 的创始维护者。

参与 Rook 项目的方式有很多，从把 Rook 拿来试用、提 issue，到为新功能写代码，都欢迎加入我们，帮助项目继续成长。你可以在 Rook [网站](https://rook.io/)了解更多，并在 [GitHub](https://github.com/rook/rook) 或 [Slack](https://slack.rook.io/) 上加入社区。

## 总结

- v1.0 的实质进展是「把易错的人工步骤变成代码」：Ceph 集群升级全自动、NFS 从静态卷走向 dynamic provisioning，这两项都比新增一个存储后端更能降低生产事故率。
- 版本矩阵值得记一笔：Ceph 侧同时支持 Luminous / Mimic / Nautilus 三个大版本，选型时不必被绑死在最新版上。
- EdgeFS 补齐了 Swift（对象）与 iSCSI（块）两条协议，加上向导式配置，明显是在降低「非 Ceph 用户」的上手门槛。
- 适用边界：Rook 管的是「在 Kubernetes 里跑存储」这件事，它自己不提供存储引擎，底层仍是 Ceph / EdgeFS / NFS 各自的运维模型与故障语义。
- 容易踩的坑：动态供给依赖 operator 正常运行，operator 挂掉时 PVC 会一直 Pending，这类问题要去看 operator 日志而不是 Pod 事件。
