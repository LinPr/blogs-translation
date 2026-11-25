# Kubernetes 1.3 的五天

> 原文标题：Five Days of Kubernetes 1.3
> 原文链接：https://kubernetes.io/blog/2016/07/five-days-of-kubernetes-1-3/
> 发布日期：2016-07-11

---

## 核心要点

- 距第一次 commit 推送正好两年，Kubernetes 1.3 完成发布：800 多位贡献者、累计 30000+ 次 commit。
- 官方用五天集中发布 10 篇深度文章（每天一篇主文 + 一篇伙伴文章），另加一篇 Bonus。
- 五天的主题依次是：本地开发（Minikube）与容器引擎（rktnetes）、自动扩缩容、有状态负载（Pet Set 跑千实例 Cassandra）、跨集群服务、Dashboard 界面。
- 伙伴文章分别来自 Rancher、Diamanti、Citrix、Wercker，说明 1.3 的能力已被生态厂商接住并做成产品。
- 这是理解 1.3「从能跑容器到能跑生产负载」这条主线的最短路径：按当天卡住的环节挑一篇读即可。

## 导读

这是一篇系列索引贴，回答的是「Kubernetes 1.3 带来了什么，我该从哪读起」。作者没有罗列 changelog，而是把十篇深度文章按天排成一张表，每天对准一类具体问题：本地怎么跑、扩容怎么做、有状态服务怎么落、跨集群怎么通、界面怎么看。它的价值在于结构——你能看出 1.3 的重心是「把生产落地时不得不自己搭的拼图变成内置能力」。读完你至少知道该按什么顺序补课，以及每篇文章对应哪个痛点。

---

上周我们[发布了 Kubernetes 1.3](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)，距第一次 Kubernetes commit 被推送到 GitHub 正好两年。如今累计 30000+ 次 commit、来自 800 多位贡献者，这个 1.3 版本塞满了由用户反馈驱动的更新。

虽然最新版本加入了许多新的改进和特性，我们这里只挑几个最突出的重点介绍。跟着读下去，看看这些深度文章讲了什么新东西，以及我们如何持续把 Kubernetes 打造成大规模管理容器的最佳方式。

| 日期 | 文章 |
|------|------|
| Day 1 | [Minikube：在本地轻松运行 Kubernetes](https://kubernetes.io/blog/2016/07/minikube-easily-run-kubernetes-locally)<br>[rktnetes：把 rkt 容器引擎带进 Kubernetes](https://kubernetes.io/blog/2016/07/rktnetes-brings-rkt-container-engine-to-Kubernetes) |
| Day 2 | [Kubernetes 中的自动扩缩容](https://kubernetes.io/blog/2016/07/autoscaling-in-kubernetes)<br>*伙伴文章：[Kubernetes in Rancher，更进一步](https://kubernetes.io/blog/2016/07/kubernetes-in-rancher-further-evolution)* |
| Day 3 | [用 Pet Set 部署上千个 Cassandra 实例](https://kubernetes.io/blog/2016/07/thousand-instances-of-cassandra-using-kubernetes-pet-set)<br>*伙伴文章：[容器中的有状态应用，by Diamanti](https://kubernetes.io/blog/2016/07/stateful-applications-in-containers-kubernetes)* |
| Day 4 | [跨集群服务](https://kubernetes.io/blog/2016/07/cross-cluster-services)<br>*伙伴文章：[Citrix 与 NetScaler CPX](https://kubernetes.io/blog/2016/07/Citrix-NetScaler-and-Kubernetes)* |
| Day 5 | [Dashboard：Kubernetes 的全功能 Web 界面](https://kubernetes.io/blog/2016/07/dashboard-web-interface-for-kubernetes)<br>*伙伴文章：[用 Kubernetes 驱动 Wercker 的自动化平台](https://kubernetes.io/blog/2016/07/automation-platform-at-wercker-with-kubernetes)* |
| Bonus | [性能与可扩展性的更新](https://kubernetes.io/blog/2016/07/update-on-kubernetes-for-windows-server-containers/) |

> 💡 **译注**：把这张表按主题重排，能看出 1.3 补的是「上生产前的差价」：Day 1 解决开发者的入门摩擦（Minikube 把整个集群塞进一台笔记本的虚拟机），Day 2 让容量随负载自动伸缩，Day 3 用 Pet Set 给有状态服务固定身份与存储，Day 4 用联邦服务把可用性抬到单集群之上，Day 5 提供可视化运维入口。这五件事在 1.3 之前都需要用户自己在集群外搭一套（或者根本做不到），所以它们同年一起出现并非巧合，而是「能否承载生产负载」这个问题的五个侧面。

**保持联系**

我们很想听到你的声音，也期待看到你加入这个不断成长的社区：

- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stackoverflow](https://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.kubernetes.io/) 上与社区交流
- 在 Twitter 关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 1.3 的十篇文章可按痛点挑读：入门看 Day 1，容量看 Day 2，有状态看 Day 3，多云/多区看 Day 4，可视化运维看 Day 5。
- 两年 30000+ commit、800+ 贡献者的数字，说明此时项目已越过「单点功能」阶段，进入生态共建节奏。
- 每天配一篇伙伴文章是刻意的信号：核心 API 稳定到第三方厂商可以围绕它做产品（Rancher、Diamanti、Citrix、Wercker）。
- 索引贴的技术含量有限，但它给出了一个版本的「叙事骨架」，比逐条读 release note 更能快速判断该不该升级。
- 唯一需要注意的坑：这类文章里的链接和功能命名会随版本演进失效（如 Pet Set 后来变成 StatefulSet），读的时候要对齐当前文档。
