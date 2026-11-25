# Kubernetes 1.2 的五天

> 原文标题：Five Days of Kubernetes 1.2
> 原文链接：https://kubernetes.io/blog/2016/03/five-days-of-kubernetes-12/
> 发布日期：2016-03-28
> 原文作者：David Aronchick（Google）

---

## 核心要点

- 2016 年 3 月，Kubernetes 项目连续拿下三个里程碑：发布 1.2 版本、在欧洲办了第一届 KubeCon、被 CNCF（Cloud Native Computing Foundation）接纳。
- 官方用一周时间集中发布 6 篇 1.2 深度文章（3/28 至 4/1，外加一篇 ConfigMap 彩蛋），覆盖性能与规模、多 zone 高可用、Spark/Zeppelin 大数据、Ingress 网络和 Deployment。
- 规模那条线是 1.2 最硬的指标：单集群实测突破 1000 节点。
- 三篇是生态伙伴的嘉宾文章——Sysdig 讲容器元数据、AppFormix 讲企业运维化，说明 1.2 的能力已经被第三方工具链消化。
- 1.2 的叙事重心从「能跑容器」转向「能在生产里大规模跑容器」：规模、跨 zone 韧性、声明式部署与 L7 入口同时就位。

## 导读

这是一篇系列文章的索引贴，回答的是「Kubernetes 1.2 到底带来了什么，我该从哪读起」。作者 David Aronchick 把发布节奏和文章清单摆在了一起：六天六篇，每篇对准一个生产落地时会撞上的具体问题——规模上限、跨可用区、数据处理框架、外部流量入口、滚动更新。它的价值不在技术细节，而在一张路线图：如果你只有时间读一篇，就按你当前卡住的那一环去挑。读完你至少能知道 1.2 把哪些此前需要自建的拼图变成了内置能力。

---

Kubernetes 项目在过去几周拿下了一些巨大的里程碑。我们发布了 [Kubernetes 1.2](https://kubernetes.io/blog/2016/03/kubernetes-1-2-even-more-performance-upgrades-plus-easier-application-deployment-and-management)，在欧洲办了[第一届大会](https://kubecon.io/)，并被[云原生计算基金会](https://cncf.io/)（CNCF）接纳。趁着喘口气的间隙，我们想花点时间，重点介绍一下自上一个里程碑（就在四个月前）以来社区贡献的优秀工作。

我们的使命是让构建分布式系统变得简单、人人可用。Kubernetes 1.2 有非常多的新特性，但其中少数几个真正体现了我们朝这个目标迈出的步伐。在接下来一周里，我们会发布一系列深度文章，讲清都有哪些新东西——本周请每天回来看看，了解那些持续让 Kubernetes 成为「大规模运行容器最简方式」的新能力。谢谢，敬请期待！

| 日期 | 文章 |
|------|------|
| 3/28 | [1000 nodes and Beyond: Updates to Kubernetes performance and scalability in 1.2](https://kubernetes.io/blog/2016/03/1000-nodes-and-beyond-updates-to-Kubernetes-performance-and-scalability-in-12)<br>Sysdig 嘉宾文章：[How container metadata changes your point of view](https://kubernetes.io/blog/2016/03/how-container-metadata-changes-your-point-of-view) |
| 3/29 | [Building highly available applications using Kubernetes new multi-zone clusters（也就是「Ubernetes Lite」）](https://kubernetes.io/blog/2016/03/building-highly-available-applications-using-kubernetes-new-multi-zone-clusters-aka-ubernetes-lite/)<br>AppFormix 嘉宾文章：[Helping Enterprises Operationalize Kubernetes](https://kubernetes.io/blog/2016/03/appformix-helping-enterprises) |
| 3/30 | [Using Spark and Zeppelin to process big data on Kubernetes 1.2](https://kubernetes.io/blog/2016/03/using-Spark-and-Zeppelin-to-process-Big-Data-on-Kubernetes) |
| 3/31 | [Kubernetes 1.2 and simplifying advanced networking with Ingress](https://kubernetes.io/blog/2016/03/kubernetes-1-2-and-simplifying-advanced-networking-with-ingress/) |
| 4/1 | [Using Deployment Objects with Kubernetes 1.2](https://kubernetes.io/blog/2016/04/using-deployment-objects-with) |
| 彩蛋 | ConfigMap API：[Configuration management with Containers](https://kubernetes.io/blog/2016/04/configuration-management-with-containers) |

你可以在 Twitter 上关注我们：[@Kubernetesio](https://twitter.com/kubernetesio)

> 💡 **译注**：把 6 篇按主题排队看，能看出 1.2 想解决的其实是生产化路上的三道坎：**规模**（单集群 1000+ 节点）、**韧性**（跨 zone 打散，单 zone 挂掉应用不挂）、**接入**（Ingress 把 L7 路由与 TLS 终止收进 API 对象）。这三件事在 1.2 之前都需要用户自己在集群外搭一套，属于「能跑」和「敢上生产」之间的差价。

## 总结

- 1.2 的核心信息是「生产就绪」：1000+ 节点规模、跨 zone 高可用、Deployment GA、Ingress 入口，四件事同时补齐。
- 判断一个版本是否值得跟进，看的是它解决了哪几个「上生产前必须自己搭」的差价，而不是特性数量；1.2 填的正是规模、韧性和接入这三块。
- 系列里有两篇来自 Sysdig 和 AppFormix 的嘉宾文章，这本身是个信号：核心 API 稳定到第三方工具可以围绕它构建产品了。
- 阅读顺序建议按当前瓶颈选：卡在容量看 1000 nodes，卡在单区故障看 multi-zone，卡在流量接入看 Ingress，卡在发布流程看 Deployment。
- 这类索引贴的技术含量有限，但它是理解「一个版本想讲什么故事」的快捷入口，比逐篇翻 changelog 高效。
