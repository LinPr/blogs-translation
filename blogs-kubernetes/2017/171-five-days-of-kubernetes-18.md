# Kubernetes 1.8 的五天

> 原文标题：Five Days of Kubernetes 1.8
> 原文链接：https://kubernetes.io/blog/2017/10/five-days-of-kubernetes-18/
> 发布日期：2017-10-24

---

## 核心要点

- Kubernetes 1.8 由 1,400 余名贡献者完成，提交 3,000 多个 PR、5,000 多个 commit，主仓库累计 commit 已超 66,000 个。
- 全部仓库累计 commit 超过 120,000 个，仅 v1.7.0 到 v1.8.0 之间的增量就有 17,839 个。
- 这一版的重点是安全与工作负载支持的增强，同时社区把精力放在流程、架构与治理模型的成熟化上。
- 官方把重点特性拆成 5 篇深度文章，从 Day 1 的概览一直到 Day 5 的 Network Policy，本文是这组系列的总入口。

## 导读

Kubernetes 1.8 发布后，官方没有把所有新特性挤进一篇长文，而是拆成五篇专题依次发出，本文就是这份目录兼发布公告。它值得单独成篇的理由在于：1.8 是社区治理开始成形的版本，`sig-release`、`sig-architecture` 与选举流程在这一版前后陆续落地，发布节奏本身也在变得可预期。文中给出的几组 commit 与贡献者数字，可以用来判断项目的规模增长曲线。读完这篇你能知道该按什么顺序去读后面四篇，以及每一项大致解决什么问题。

---

Kubernetes 1.8 已经发布，它由数百名贡献者在这次发布中推入的数千个 commit 共同促成。

社区统计主仓库的 commit 已超过 66,000 个，并且主仓库之外的开发仍在持续快速增长——这标志着项目在成熟度和稳定性上的提升。社区记录的跨所有仓库 commit 超过 120,000 个，其中仅 v1.7.0 到 v1.8.0 这一个版本区间就有 17,839 个。

在我们这支 1,400 余人且仍在扩大的社区帮助下，我们发出了 3,000 多个 PR、推送了 5,000 多个 commit，交付了在安全与工作负载支持上有显著更新的 Kubernetes 1.8。这一切都指向更高的稳定性，而这是项目范围内推动[流程](https://github.com/kubernetes/sig-release)成熟、将[架构](https://github.com/kubernetes/community/tree/master/sig-architecture)正规化、并强化 Kubernetes [治理模型](https://github.com/kubernetes/community/tree/master/community/elections/2017)的结果。

虽然贡献的改进很多，我们在下面这一系列深度文章中挑出了几项关键特性。 [跟着读下去](https://twitter.com/kubernetesio)，看看存储、安全以及其他方面都有什么新东西和改进。

**Day 1：** [Kubernetes 1.8 的五天](https://kubernetes.io/blog/2017/10/five-days-of-kubernetes-18)  
**Day 2：** [kubeadm v1.8 发布：为 Kubernetes 集群带来简便升级](https://kubernetes.io/blog/2017/10/kubeadm-v18-released)  
**Day 3：** [Kubernetes v1.8 回顾：养育一个 Kubernetes 需要一整个村庄](https://kubernetes.io/blog/2017/10/it-takes-village-to-raise-kubernetes)  
**Day 4：** [使用 RBAC：在 Kubernetes v1.8 中正式可用](https://kubernetes.io/blog/2017/10/using-rbac-generally-available-18)  
**Day 5：** [在 Kubernetes 中实施 Network Policy](https://kubernetes.io/blog/2017/10/enforcing-network-policies-in-kubernetes)

> 💡 **译注**：文中「主仓库」指 `kubernetes/kubernetes`，「所有仓库」还包括 `kubernetes/client-go`、`kubernetes/website`、各 SIG 的工具仓库等。两个数字（66,000 与 120,000）相差近一倍，说明到 1.7/1.8 这个阶段，项目的大量实际改动已经发生在主仓库之外——这正是下文 172 篇（Day 3）里「创新机制越来越不依赖 `kubernetes/kubernetes` 里的代码」那句话的数据背景。看项目的活跃度时只盯主仓库会低估它。

**保持联系**

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目

---

## 总结

1. **这是一份系列目录，不是技术正文**。它的价值是给出五篇专题的入口和顺序，实质内容都在后面四篇里。
2. **数字要看口径**：主仓库 66,000 个 commit、全仓库 120,000 个、单版本增量 17,839 个，三个数字分别对应「核心代码规模」「生态广度」「单版发布体量」。
3. **1.8 的另一条主线是治理**。文中特意给出 `sig-release`、`sig-architecture` 与选举流程的链接——流程与架构的成熟度和特性同等重要，这也是 172 篇的主题。
4. **读完 Day 1 之后按兴趣跳读即可**。Day 2（kubeadm 升级）与 Day 4（RBAC GA）是当时运维侧最直接可用的两项，Day 3 是社区视角的回顾，Day 5 讲 Network Policy 的落地方式。
