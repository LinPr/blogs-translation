# 幻灯片：Kubernetes 与集群管理（爱丁堡大学演讲）

> 原文标题：Slides: Cluster Management with Kubernetes, talk given at the University of Edinburgh
> 原文链接：https://kubernetes.io/blog/2015/06/slides-cluster-management-with/
> 发布日期：2015-06-00

---

## 核心要点

- 2015 年 6 月 5 日，作者在爱丁堡大学做了一场面向普通听众的演讲《Cluster Management with Kubernetes》，幻灯片公开可访问。
- 演讲用一个音乐商店系统当贯穿案例：Kibana 做前端 UI、Elasticsearch 做后端，把 Pod、Replication Controller、Service 这些抽象落到具体组件上。
- 讲法选择「先有系统、后有概念」，让没有容器经验的听众也能理解调度单元与副本控制的用途。
- 这场演讲的时间点（Kubernetes 1.0 发布前一个月）说明当时社区的主要工作仍是把概念讲清楚，而不是堆功能。

## 导读

这是一篇典型的 2015 年早期公告类短文：只说明作者在哪、讲了什么、幻灯片在哪，没有技术论证。它值得留档的原因有两个——第一，它展示了 Kubernetes 早期布道的方法论：用 Kibana + Elasticsearch 这种听众熟悉的技术栈来解释 Pod 和 Service；第二，它精确标注了「Kubernetes 1.0 前夜」这个时间坐标，那时 Replication Controller 还是副本管理的主角，Deployment 尚未出现。

---

2015 年 6 月 26 日，星期五

2015 年 6 月 5 日，星期五，我在爱丁堡大学做了一场面向普通听众的演讲，题目是 [Cluster Management with Kubernetes](https://docs.google.com/presentation/d/1H4ywDb4vAJeg8KEjpYfhNqFSig0Q8e_X5I36kM9S6q0/pub?start=false&loop=false&delayms=3000)。演讲里包含一个音乐商店系统的例子，前端 UI 用 Kibana，后端基于 Elasticsearch——这样的具体例子有助于把 Pod、Replication Controller 和 Service 这些概念讲实。

[Cluster Management with Kubernetes](https://docs.google.com/presentation/d/1H4ywDb4vAJeg8KEjpYfhNqFSig0Q8e_X5I36kM9S6q0/pub?start=false&loop=false&delayms=3000)。

> 💡 **译注**：为什么用 Kibana + Elasticsearch 做案例？因为在 2015 年，这是运维和开发都熟悉的组合：Elasticsearch 提供有状态的后端，Kibana 提供无状态的前端。用它俩当例子，可以自然地展示三类对象——Kibana 是无状态副本，适合用 Replication Controller 横向扩缩；Elasticsearch 是有状态服务，需要稳定的网络标识，这正是 Service 存在的理由；而两者合起来构成一个「系统」，就对应到 Pod 与标签选择器的组织方式。换句话说，案例不是随便挑的，它把「无状态 / 有状态 / 服务发现」三个教学重点一次装了进去。

- [←上一篇](https://kubernetes.io/blog/2015/06/cluster-level-logging-with-kubernetes/)
- [下一篇→](https://kubernetes.io/blog/2015/06/the-distributed-system-toolkit-patterns/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **这是一条资源索引，不是技术文章**。它的价值全在链接里：想还原 2015 年 Kubernetes 的对外叙事，幻灯片本身比这篇正文信息量大得多。
- **Replication Controller 而非 Deployment**。文中提到的是 RC——Deployment 要到 1.2 才出现，看到这个细节就能给材料定年份。
- **教学用案例的选择有讲究**。无状态前端 + 有状态后端，一次覆盖扩缩容、服务发现、有状态服务的稳定标识三个主题。
- **阅读时注意时间边界**。文中出现的 `kubectl` 命令形态、API 版本都属于 1.0 之前，直接照抄到今天的环境会失败。
