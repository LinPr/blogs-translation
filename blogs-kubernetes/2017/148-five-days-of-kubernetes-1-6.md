# Kubernetes 1.6 的五天

> 原文标题：Five Days of Kubernetes 1.6
> 原文链接：https://kubernetes.io/blog/2017/03/five-days-of-kubernetes-1-6/
> 发布日期：2017-03-29

---

## 核心要点

- 1.6 由 1,110 余名贡献者共同完成，合入约 5,000 个 commit，主题是「多用户、多工作负载、大规模」。
- 官方从众多改动中挑出 5 项重点特性，做成「Five Days of Kubernetes」系列，每天一篇深度文章。
- Day 1 讲动态供给与 StorageClass 转 stable，Day 2 讲可扩展性，Day 3 讲高级调度，Day 4 讲私有 DNS zone 与上游 nameserver，Day 5 讲 RBAC。
- 系列中的 Day 4、Day 5 两篇的发布月份已经跨到 2017 年 4 月，不是严格的「五个连续日」。

## 导读

这是一篇索引式的短公告：Kubernetes 1.6 发布后，社区没有把新特性堆在一篇长文里，而是拆成五篇专题依次发出，本文就是那份目录。它值得单独成篇的理由在于，1.6 恰好是多项能力集中毕业的一个版本——存储（动态供给）、安全（RBAC）、调度（亲和性与多调度器）在同一次发布里一起从 alpha/beta 走向 stable 或 beta，官方需要一个入口把这些线索串起来。读完这篇你能知道该按什么顺序去读那五篇，以及每一项大致解决什么问题。

---

在 1,110 余名贡献者组成的、不断壮大的社区帮助下，我们向 [Kubernetes 1.6](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale) 推送了约 5,000 个 commit，把重点放在「多用户、多工作负载、大规模」上。虽然贡献的改进很多，我们从中挑选了几项特性，在下面列出的一系列深度文章里逐篇展开。

跟着读下去，看看都有什么新东西：

|  | Five Days of Kubernetes |
| --- | --- |
| Day 1 | [Dynamic Provisioning and Storage Classes in Kubernetes Stable in 1.6](https://kubernetes.io/blog/2017/03/dynamic-provisioning-and-storage-classes-kubernetes) |
| Day 2 | [Scalability updates in Kubernetes 1.6](https://kubernetes.io/blog/2017/03/scalability-updates-in-kubernetes-1-6/) |
| Day 3 | [Advanced Scheduling in Kubernetes 1.6](https://kubernetes.io/blog/2017/03/advanced-scheduling-in-kubernetes) |
| Day 4 | [Configuring Private DNS Zones and Upstream Nameservers in Kubernetes](https://kubernetes.io/blog/2017/04/configuring-private-dns-zones-upstream-nameservers-kubernetes) |
| Day 5 | [RBAC support in Kubernetes](https://kubernetes.io/blog/2017/04/rbac-support-in-kubernetes) |

> 💡 **译注**：把这个系列当成一条阅读路径而不是五篇独立的文章会更有效。Day 1（存储）和 Day 3（调度）解决的是「有状态负载怎么落到合适的节点和盘上」，Day 2（可扩展性）解释为什么 1.6 敢宣称支持 5,000 节点，Day 4（DNS）和 Day 5（RBAC）则是多租户的前提——没有按命名空间细分的权限和可控的 DNS 解析，多用户共享一个集群就无从谈起。1.6 的发布主题「multi-user, multi-workloads at scale」正是这五篇合起来的意思。

**保持联系**

- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- [下载](http://get.k8s.io/) Kubernetes

---

## 总结

1. **这是一份目录，不是一篇技术文章**。它的价值在于给出 5 篇专题的入口和顺序，正文的实质内容都在那 5 篇里。
2. **1.6 的主题是「multi-user, multi-workloads at scale」**。5,000 节点、RBAC、动态存储、高级调度这几项合在一起，才构成「一个集群能给多个团队用」的完整前提。
3. **数字可以拿来当规模感参考**：1,110 余名贡献者、约 5,000 个 commit，对应 5 项被挑出来重点讲的特性——挑选比例本身就说明 1.6 的改动面有多宽。
4. **注意日期的小错位**。Day 4 和 Day 5 的链接指向 `/2017/04/`，所以「五天」是发布节奏上的说法，不是字面上的连续五个自然日。
5. **后续查资料时优先看 Day 1 和 Day 3**。存储与调度这两块在 1.6 的改动最终沉淀成了今天仍在用的 API（StorageClass、node affinity、taints/tolerations），其余几篇更多是当时的过渡形态。
