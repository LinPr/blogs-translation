# 每周 Kubernetes 社区 Hangout 纪要 —— 2015 年 5 月 22 日

> 原文标题：Weekly Kubernetes Community Hangout Notes - May 22 2015
> 原文链接：https://kubernetes.io/blog/2015/06/Weekly-Kubernetes-Community-Hangout/
> 发布日期：2015-06-00

---

## 核心要点

- 5 月 22 日下班时进入 code freeze，前置的 code slush 阶段把在途 PR 抽干；社区 PR 通道计划关闭约 6 周，然后重新打开。
- v1 冻结期的修复重点被明确限定在两件事：文档，以及「体验」。
- E2E 测试变红导致合并入口收窄：短期只允许 on-call 合并，并把 Jenkins 日志推到 GCS 供社区查看；长期方案是合并队列，每次合并跑一次 e2e，而不是多次合并一起跑。
- 集群升级被正式列为 v1 的收尾特性：GCE 走 Persistent Disk 挂载新镜像，OpenShift 走 `yum update`，另一条思路是仿照 `kube-push` 原地升级 master——但升级 Docker daemon 会杀掉 master 上的 pod，这一点被明确认可。
- 优雅终止（例如给 postgres 发 SIGTERM）当时还没实现：API 与客户端工具已经有了 grace period，缺的是 kubelet 真正使用它、以及把超时设为大于 0 的值。

## 导读

这是 5 月 22 日的社区 Hangout 纪要，主题只有一件事：v1 要冻结了，冻结之后什么能做、什么不能做。

三条线值得注意。第一是「合并入口收窄」——e2e 变红时团队怎么处理，短期靠 on-call，长期靠合并队列，这个思路后来成为 Kubernetes 的常态。第二是集群升级被列为 v1 特性，以及它暴露出的一个死结：升级 master 上的 Docker daemon 就会杀掉 master 上的 pod，这是「kubelet 与 master 同机部署」这个假设的直接后果。第三是优雅终止仍然缺席，这解释了为什么早期 Pod 删除经常「硬切」。

---

2015 年 6 月 2 日，星期二

每周，Kubernetes 贡献者社区都会在 Google Hangouts 上开一次虚拟会议。我们希望任何感兴趣的人都能知道这个论坛上讨论了什么。

讨论 / 议题

- Code Freeze
- 集群升级
- E2E 测试问题

Code Freeze 流程从 5 月 22 日下班时开始，包含：

- Code Slush —— 把在途的 PR 抽干。如果有针对 v1 的问题要提，请今天提。
- 社区 PR —— 计划约 6 周后重新打开。
- v1 的修复重点领域 —— 文档，以及体验。

E2E 问题与 LGTM 流程

- 观察到端到端测试变红。
- 计划是把合并权限收窄到 on-call 人员。Quinton 负责沟通。
- 我们能把 Jenkins 的运行结果开放给社区吗？（Paul）

  - 需要解决的问题/顾虑是 Jenkins 的安全加固。短期结论：考虑把 Jenkins 日志推送到 GCS bucket。Lavalamp 会与 Jeff Grafton 跟进。
  - 长期方案可能是一个合并队列，即每次合并都跑一次 e2e（而不是多次合并一起跑）。OpenShift 今天已经有这个了。

作为 v1 收尾特性的 Kubernetes 集群升级

- GCE 会用 Persistent Disk（PD）来挂载新镜像。
- OpenShift 会走传统的更新模型，用 `yum update`。
- 一个粗略的思路是做一个类似 `kube-push` 的东西，原地更新 master。会上的反馈是：

  - 升级 master 上的 Docker daemon 会杀掉 master 上的 pod。这一点达成共识。可能会考虑加一个「升级」阶段或显式步骤。
  - 这和 HA master 升级有什么不同？HA 场景被视为超集。做升级的这项工作会是 HA master 升级的前置条件。
- Mesos 调度器实现了滚动式的节点升级。

Hangout 上请大家关注 v1 的几件事

- - 讨论到这是一个最终一致（eventually consistent）的设计。\*

    - 会上的结论是：需要为跨多个部件的更新原子性寻找一种模式。Paul 准备好评审时会 ping Tim。
- e2e 的回归 [#8499](https://github.com/GoogleCloudPlatform/kubernetes/issues/8499)（Eric Paris）
- 请求对方向做评审，如果没有评审就直接看代码 [#8334](https://github.com/GoogleCloudPlatform/kubernetes/pull/8334)（Mark）
- 优雅终止（例如给 postgres 发 sigterm）尚未实现 [#2789](https://github.com/GoogleCloudPlatform/kubernetes/issues/2789)（Clayton）

  - 需求是把 grace period 调大，或者把管道打通。API 与客户端工具已经有了，缺的是 kubelet 去使用它，而且我们没有把超时值设为大于 0。
  - Brendan 会跟进这个优雅终止问题。
- 负载均衡器由 JustinSB 完成得差不多了。

> 💡 **译注**：为什么「升级 master 上的 Docker daemon 会杀掉 master 上的 pod」这件小事值得写进 v1 特性讨论？因为在当时的部署模型里，master 组件本身也是以容器形式跑在同一台机器上的，而它们同样由 kubelet 管理。于是「升级容器运行时」和「升级被它管理的组件」变成了同一件事，必须停机。这个循环依赖后来靠两个方向解开：一是把 master 组件移出 kubelet 的管理范围（static pod / 独立进程），二是把容器运行时本身做成可以热替换的独立服务（即后来的 CRI 与重启 dockerd 不再影响容器）。换句话说，容器运行时的可升级性，是集群可升级性的前置条件。

- [←上一篇](https://kubernetes.io/blog/2015/05/kubernetes-on-openstack/)
- [下一篇→](https://kubernetes.io/blog/2015/06/cluster-level-logging-with-kubernetes/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **Code freeze 分两步走**：先是 code slush 抽干在途 PR，再是正式冻结；社区 PR 通道关闭约 6 周，期间只修文档与体验。
- **e2e 变红直接收窄了合并权限**：短期靠 on-call 把关 + Jenkins 日志进 GCS，长期靠合并队列逐次验证，这套「用队列换可回滚性」的做法一直沿用。
- **集群升级成为 v1 特性，但被一个循环依赖卡住**：master 组件本身跑在受 kubelet 管理的容器里，升级 Docker daemon 就等于停掉 master。
- **HA master 升级被看作普通升级的超集**：先能原地升级单 master，才谈得上 HA，顺序不能反。
- **优雅终止当时仍未闭环**：API 与客户端工具已有 grace period，但 kubelet 没真正使用、超时也没设成大于 0，所以 Pod 删除常表现为硬切。
- **最终一致性给 v1 留了个口子**：跨多个对象的原子更新当时还没有定案的模式，这为后来的 ownerReference、级联删除等机制留了空间。
