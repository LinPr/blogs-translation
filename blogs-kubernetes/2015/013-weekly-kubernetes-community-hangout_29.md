# Kubernetes 社区周会纪要 —— 2015 年 4 月 24 日

> 原文标题：Weekly Kubernetes Community Hangout Notes - April 24 2015
> 原文链接：https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_29/
> 发布日期：2015-04-00

---

## 核心要点

- 本场唯一议题是 Flocker 与 Kubernetes 的集成演示：control service 与 master 同机部署，每个节点跑 flocker agent 管理本地 ZFS 数据集。
- Flocker 的卖点不是「网络卷」而是「可迁移的本地卷」：volume 连同数据一起搬到另一个节点，容器重新挂载，工作负载因此变得可移植。
- 当时的数据迁移依赖 Powerstrip + Powerstrip Flocker 这层适配，社区目标是把它做成 Kubernetes 的一等 volume plugin；会上有人估算「加进 Kubernetes 不超过 45 分钟」。
- ZFS 后端是唯一支持原地更换介质的方案，扩容缩容、按负载动态创建副本与预分配都被视为比快照更进一步的诉求。
- flocker control service 可以作为 Pod 运行，唯一硬要求是能连到各节点的 ZFS agent，且宿主机上 `zfs` 二进制可用。
- Cinder 支持「还有几天」；把 Flocker 做成 plugin、由 Kubernetes 自己保管持久化元数据，被明确排在 v1.0 之后。

## 导读

这篇纪要只有一场演示和一轮问答，但信息密度不低：它记录了「容器存储编排」在 2015 年春天的原始形态——卷是宿主机上的 ZFS 数据集，迁移靠 control service 调度，接入 Kubernetes 靠 Powerstrip 这类外部适配层。问答里反复纠缠的两个问题，恰好是此后几年存储生态的主线：卷该不该成为 Kubernetes 的一等公民（in-tree / CSI），以及「复制、快照、按负载动态创建」这些能力到底属于编排器还是存储系统。读完你会明白为什么 `PersistentVolume` / `PersistentVolumeClaim` 的抽象在当年显得既必要又不够用。

---

2015 年 4 月 30 日，星期四

社区每周都会通过 Google Hangouts 线上聚会。我们希望任何感兴趣的人都能了解这个论坛上讨论了什么。

议程：

- Flocker 与 Kubernetes 的集成演示

纪要：

- Flocker 与 Kubernetes 集成演示
- —— Flocker 问答

    - 迁移之后，文件还在 node1 上吗？
    - Brendan：有没有计划把它做成一个 volume？这样我们就不需要 Powerstrip 了？

      - Luke：得先搞清楚有多少人感兴趣，才能决定是否把它做成 Kubernetes 里一等的持久磁盘提供方（first-class persistent disk provider）。
      - Brendan：去掉对 Powerstrip 的依赖会让使用变简单。完全支持去做。
      - Tim：把它加进 Kubernetes 应该不超过 45 分钟 :)
    - Derek：这跟 persistent volumes 和 claims 相比如何？

      - Luke：差别不大，除了那个新颖的基于 ZFS 的后端。它让工作负载真正可移植。
      - Tim：跟基于网络的卷非常不同。有意思的是，它是唯一一个允许升级介质的方案。
      - Brendan：claims，对于复制型 claim 它看起来怎样？比如 Cassandra 想在底下有复制的数据。能高效地扩缩容会很好。按负载动态创建存储。这比做快照更进一步——用编程方式创建带预分配的副本。
      - Tim：这对自动供给（auto-provisioning）有帮助。
    - Brian：Flocker 还需要其他组件吗？

      - Kai：Flocker control service 与 master 同机部署（博客文章里有图）。Powerstrip + Powerstrip Flocker。我们对把状态持久化在 etcd 里非常感兴趣。它保存每个 volume 的元数据。
      - Brendan：将来 Flocker 可以是一个 plugin，持久化由我们来负责。v1.0 之后。
      - Brian：有兴趣为 Flocker 这类服务加一个通用 plugin。
      - Luke：当单节点上要扩展到大量容器时，ZFS 会变得非常有价值。
    - Alex：Flocker 服务可以作为 Pod 运行吗？

      - Kai：可以，唯一的要求是 flocker control service 能跟 ZFS agent 通信。ZFS agent 需要装在宿主机上，`zfs` 二进制需要可访问。
      - Brendan：理论上，所有 ZFS 相关的东西都能塞进一个带设备的容器里。
      - Luke：是的，还在处理跨容器挂载的问题。
      - Tim：pmorie 正在解决让 kubelet 跑在容器里的问题，可能可以复用。
    - Kai：Cinder 支持就要来了，还有几天。
- Bob：把 Kubernetes 推到 GKE 的流程是什么？需要更多可见性才能建立信心。

> 💡 **译注**：这里的 Powerstrip 是一个「可插拔的 Docker API 代理」——它把 `docker run` 时携带的标签翻译成对存储后端的调用。在 volume plugin 机制成熟之前，这是让外部存储系统挂上容器而不改 Docker 的办法。它的问题正是 Brendan 点出的耦合：多一个进程、多一层故障点，且语义只存在于标签里。这条路后来被两条线取代：in-tree volume plugin（`AWSElasticBlockStore`、`GCEPersistentDisk`、`Cinder` 等）负责「供应与挂载」，CSI（Container Storage Interface）负责把「供应商代码出树」——两者共同的前提都是 Kubernetes 自己持有「卷 → 节点」的绑定关系，而不是存储系统各做一套。

下图示意这场演示里的组件位置与数据迁移路径：

![Flocker 的 control service 与 kube-master 同机部署，每个节点一个 agent 管理本地 ZFS 数据集；卷迁移时数据集整体搬到另一节点，容器重新挂载。](/images/posts/kubernetes/013-weekly-kubernetes-community-hangout_29/01-flocker-integration.svg)

- [←上一篇](https://kubernetes.io/blog/2015/04/borg-predecessor-to-kubernetes/)
- [下一篇→](https://kubernetes.io/blog/2015/05/appc-support-for-kubernetes-through-rkt/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **「本地卷 + 可迁移」是 Flocker 与网络卷的根本分歧**。网络卷（EBS、Cinder 这类块设备或 NFS）天生位置无关，但性能与介质升级受限；ZFS 走的是「数据跟着数据集走」，好处是能在原地换盘、能利用本地 IO，代价是迁移期间数据要真的搬一遍。
- **接入方式决定了能走多远**。Powerstrip 能在不改 Docker 的前提下把存储挂上去，但它把语义藏在标签里，既不可观测也无法被调度器理解——这正是「做成 plugin」被反复提起的原因。45 分钟能加进去的是挂载动作，不是持久化语义。
- **claims 与复制型负载的缺口当年就暴露了**：Cassandra 这类应用真正想要的是「按负载动态创建带预分配的副本」，而 `PersistentVolumeClaim` 只能表达「我要一块多大、什么访问模式的盘」。这条缺口后来由 StatefulSet + 动态供给 + 各存储系统的 operator 分摊填上。
- **元数据放在哪里是个治理问题**。会上明确说「Flocker 管 volume 元数据，将来由 Kubernetes 管」，这不只是实现细节：谁持有「卷在哪个节点、绑定给哪个 Pod」，谁就能在节点故障时做正确的重调度决策。
- 注意边界：Cinder 支持、容器化 kubelet、跨容器挂载当时都还在「几天内 / 处理中」的状态，这篇纪要描述的是能力地图而非可用功能清单。

一句话概括：Flocker 的演示让社区第一次把「有状态的容器」当成编排器必须回答的问题，而不只是存储厂商的插件问题。
