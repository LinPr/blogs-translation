# Dashboard：Kubernetes 的全功能 Web 界面

> 原文标题：Dashboard - Full Featured Web Interface for Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/07/dashboard-web-interface-for-kubernetes/
> 发布日期：2016-07-15
> 原文作者：Piotr Bryk（Google）

---

## 核心要点

- Kubernetes Dashboard 在 1.3 发布周期带来大版本更新（v1.1.0），从「只看得到」变成「能改得动」：工作负载资源的创建、编辑、更新、删除全部进了 UI。
- 覆盖范围扩到所有工作负载类型：Pet Sets、Deployments、DaemonSets 都能在界面上做运维操作，比如对 Deployment 做滚动更新。
- 新增节点（Node）的 beta 视图，用于总览分析与快速筛出问题节点，详情页可跳到该节点上运行的 Pod。
- 同期还补了 namespaced 资源支持、国际化、性能优化和大量 bug 修复。
- 后续三个方向：覆盖更多资源类型以替代 CLI、把资源用量图表接进来做排障、以及支持集群外访问与自定义认证。

## 导读

这篇是 SIG-UI 在 Kubernetes 1.3 发布周写的进度通报，回答的是「Dashboard 现在到底能干什么、还差什么」。结论很明确：读写能力已经补齐，工作负载和节点都在掌握之中，但真正的运维闭环——用量监控、安全接入——还没做完。文章本身不长，价值在于那份路线图：它准确预告了随后一两年 Dashboard 的重心会落在认证授权上。读完你能判断当年该不该把 Dashboard 当成日常操作入口，也能理解为什么它最终没能完全取代 kubectl。

---

***编者按：**本文是[深入解读 Kubernetes 1.3 新特性系列](https://kubernetes.io/blog/2016/07/five-days-of-kubernetes-1-3)中的一篇。*

[Kubernetes Dashboard](http://github.com/kubernetes/dashboard) 这个项目的目标，是给 Kubernetes 世界带来一个通用目的的监控与运维 Web 界面。三个月前我们[发布](https://kubernetes.io/blog/2016/04/building-awesome-user-interfaces-for-kubernetes)了第一个生产可用版本，此后 Dashboard 有了大量改进。在单一 UI 里，你可以完成与 Kubernetes 集群之间的大部分交互，全程不用离开浏览器。本文拆解最新版本引入的新特性，并勾勒未来的路线图。

**全功能 Dashboard**

得益于社区和项目成员的大量贡献，我们为 [Kubernetes 1.3 发布](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)交付了许多新特性。我们认真听取了用户给出的各种反馈（见[信息图摘要](http://static.lwy.io/img/kubernetes_dashboard_infographic.png)），并优先处理了呼声最高、最痛的那些请求。

Dashboard UI 现在能处理所有工作负载资源。这意味着不管你跑的是什么工作负载类型，它都能在 Web 界面里看到，并且你能对它做运维变更。举例来说，你可以用 [Pet Sets](https://kubernetes.io/docs/user-guide/petset/) 修改有状态的 MySQL 安装，用 Deployments 对 Web 服务器做滚动更新，或者用 DaemonSets 安装集群监控。

除了查看资源，你还可以创建、编辑、更新和删除它们。这一能力打开了很多用例。例如你可以杀掉一个失败的 Pod、对 Deployment 做滚动更新，或者只是整理你的资源。你还可以导出、导入云应用的 YAML 配置文件，并把它们存进版本控制系统。

这个版本还包含一个用于管理与运维场景的集群节点 beta 视图。UI 会列出集群里所有节点，方便做总览分析并快速筛查有问题的节点。详情视图展示该节点的全部信息，并链接到运行在其上的 Pod。

此外还有不少范围更小的新特性也随这个版本一起交付，包括：对 namespaced 资源的支持、国际化、性能改进，以及大量 bug 修复（更多细节见[发行说明](https://github.com/kubernetes/dashboard/releases/tag/v1.1.0)）。所有这些改进让产品的使用体验更好、更简单。

**未来的工作**

团队对未来有跨越多个用例的宏大计划。我们也对所有功能请求持开放态度，你可以在我们的 [issue tracker](https://github.com/kubernetes/dashboard/issues) 上提交。

以下是接下来几个月我们要聚焦的几个方向：

- [处理更多 Kubernetes 资源](https://github.com/kubernetes/dashboard/issues/961)——把集群用户可能与之交互的所有资源都展示出来。一旦完成，Dashboard 就能作为 CLI 的完整替代品。
- [监控与故障排查](https://github.com/kubernetes/dashboard/issues/962)——为 Dashboard 中展示的对象增加资源用量统计与图表。这个方向将让云应用具备可执行的调试与排障能力。
- [安全、认证与登录](https://github.com/kubernetes/dashboard/issues/964)——让 Dashboard 可以从集群外部的网络访问，并支持自定义认证系统。

> 💡 **译注**：这份路线图的顺序值得注意：先补「能操作」（资源 CRUD），再补「看得懂」（用量图表），最后才补「能安全地开放出去」（认证登录）。Dashboard 最初是作为 `kube-system` 里的一个 Pod 部署、通过 `kubectl proxy` 访问的，本身不带身份体系——这个设计让它在补齐认证之前，绝不能直接暴露到公网；后来 Dashboard 因默认配置暴露导致的入侵事件，正是这条路线图最后一步走得太慢的代价。今天官方的建议是不要直接 `kubectl proxy` 或裸露访问，而要配合 `metrics-server` 与基于 token/RBAC 的登录方式。

**联系我们**

我们很想和你交流，听听你的反馈！

- 发邮件到 [SIG-UI 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-ui)
- 在 Kubernetes Slack 的 [#SIG-UI 频道](https://kubernetes.slack.com/messages/sig-ui/) 找我们
- 参加我们的例会：CEST 下午 4 点。详情见 [SIG-UI 日历](https://calendar.google.com/calendar/embed?src=google.com_52lm43hc2kur57dgkibltqc6kc%40group.calendar.google.com&ctz=Europe/Warsaw)。

## 总结

- Kubernetes 1.3 周期里 Dashboard 的能力边界从「只读面板」推进到「可运维的控制台」，工作负载与节点都在覆盖范围内。
- 判断一个 UI 是否真的可用，看它是否覆盖了你全部的 workload 类型；Pet Sets、Deployments、DaemonSets 三类的齐备是这一版的硬指标。
- YAML 导入导出是个被低估的功能：它让 UI 操作的产物能回到版本控制，避免配置漂移成只有界面里才存在的状态。
- 认证与外部访问被放在最后，是有代价的取舍；在补齐之前，Dashboard 只应通过 `kubectl proxy` 或受限的内网入口访问。
- 「替代 CLI」这个目标最终没有完全实现，原因不在功能覆盖，而在声明式工作流与可审计性——脚本化的 `kubectl apply` 依然是生产操作的主流。
