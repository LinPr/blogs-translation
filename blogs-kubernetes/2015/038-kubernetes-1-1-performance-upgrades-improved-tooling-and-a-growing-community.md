# Kubernetes 1.1：性能提升、工具改进与不断壮大的社区

> 原文标题：Kubernetes 1.1 Performance upgrades, improved tooling and a growing community
> 原文链接：https://kubernetes.io/blog/2015/11/kubernetes-1-1-performance-upgrades-improved-tooling-and-a-growing-community/
> 发布日期：2015-11-09
> 原文作者：David Aronchick（Google）

---

## 核心要点

- 1.1 的核心是规模：官方预告了千节点集群、单集群超过 100 万 QPS 的运行案例，把 7 月 1.0 的水平又推了一个量级。
- 网络吞吐的关键改动是可选启用原生 IP tables，尾延迟降低 80%，CPU 开销几乎完全消除。
- 三个 Beta 特性进入：Horizontal Pod Autoscaler（按 CPU 扩缩容）、HTTP load balancer（基于报文内省的七层路由，即 Ingress）、Job objects（跑批任务，失败自动重试直到成功）。
- 面向开发者的是两件小事但很实用：交互式运行容器，以及在部署前就做 schema 校验，把配置错误提前暴露。
- Rolling update 变安全了：更新过程中会先确认新 Pod 健康，再继续推进，避免把服务更新成不可用状态。
- 同一天 KubeCon 首办，约 400 名社区成员与数十家厂商到场，CoreOS、Univa、Redapt 等合作伙伴给出了背书。

## 导读

这是 Kubernetes 1.1 的发布公告，距离 1.0 发布只过了四个月。文章把这一版的变化归成六类：性能与网络、三个 Beta API 对象、开发者体验、滚动更新安全性，并附上合作伙伴的证言与参与方式。它适合当作 1.1 的「变更速览」来读——特别是 HPA、Ingress、Job 这三个当时刚进 Beta、后来成为日常用法的对象。需要留意的是，文中不少链接指向 `kubernetes.io/v1.1/` 老路径，多数已经失效，读的时候以概念为准。

---

自 7 月 Kubernetes 1.0 发布以来，我们看到了构建分布式系统、管理容器集群的公司的巨大采用热情。帮助我们让 Kubernetes 每天都更好一点的社区，其增长速度也让我们倍感谦卑。我们看到了 CoreOS 的 Tectonic、RedHat Atomic Host 等商业产品出现，为 Kubernetes 提供部署与支持。不断壮大的生态也在加入对 Kubernetes 的支持，包括 Sysdig、Project Calico 等工具厂商。

在数百位贡献者的帮助下，我们很自豪地宣布 Kubernetes 1.1 可用。它带来了大幅的性能升级、改进的工具，以及让应用更易构建和部署的新特性。

我们想重点介绍的工作包括：

- **显著的性能提升**：我们从第一天起就按 Google 规模的负载来设计 Kubernetes，而客户们也把它推到了极限。在 Kubernetes 1.1 中，我们做了进一步投入，确保你能在极高规模的环境中运行；本周晚些时候，我们会分享千节点集群、以及单集群超过 100 万 QPS 的案例。
- **网络吞吐的显著改进**：跑 Google 规模的负载也需要 Google 规模的网络。在 Kubernetes 1.1 中，我们提供了一个使用原生 IP tables 的选项，带来 80% 的尾延迟下降、CPU 开销几乎完全消除，以及可靠性与系统架构上的改进，确保 Kubernetes 在很远的未来都能处理好高吞吐规模。
- **Horizontal pod autoscaling（Beta）**：很多工作负载会经历使用率的尖峰期，导致用户体验忽好忽坏。Kubernetes 现在支持 horizontal pod autoscaling，也就是说你的 Pod 可以基于 CPU 使用率扩缩容。详见 [Horizontal pod autoscaling](http://kubernetes.io/v1.1/docs/user-guide/horizontal-pod-autoscaler.html)。
- **HTTP load balancer（Beta）**：Kubernetes 现在内建了基于报文内省来路由 HTTP 流量的能力。这意味着你可以让 `http://foo.com/bar` 去一个服务，而 `http://foo.com/meep` 去一个完全独立的服务。详见 [Ingress 对象](http://kubernetes.io/v1.1/docs/user-guide/ingress.html)。
- **Job objects（Beta）**：我们也经常被要求提供集成的批处理任务能力，比如处理一批图片生成缩略图，或者处理一个被切成很多块的大数据文件。[Job objects](https://github.com/kubernetes/kubernetes/blob/master/docs/user-guide/jobs.md#writing-a-job-spec) 引入了一个新的 API 对象，它运行一个工作负载，失败就重启，并持续重试直到成功完成。详见 [Job 对象](http://kubernetes.io/v1.1/docs/user-guide/jobs.html)。
- **缩短开发者测试周期的新特性**：我们持续在让「为 Kubernetes 开发应用」变得快速简单。两个加速开发者工作流的新特性是：以交互方式运行容器，以及改进的 schema 校验——它让你在部署之前就知道配置文件里有没有问题。
- **滚动更新的改进**：DevOps 运动的核心，是能在不影响运行中服务的前提下发布新版本。滚动更新现在会确保更新后的 Pod 健康，再继续推进更新。
- 还有更多。完整的更新列表见 GitHub 上的 [1.1 发布说明](https://github.com/kubernetes/kubernetes/releases)。

今天，我们也很自豪地迎来首届 Kubernetes 会议 [KubeCon](https://kubecon.io/)，约 400 名社区成员以及数十家厂商到场支持 Kubernetes 项目。

我们想特别提一下众多让 Kubernetes 变得更好的合作伙伴中的几位：

> 「我们把主要产品 Tectonic——它让任何公司都能在任何地方部署、管理和保护自己的容器——押在 Kubernetes 上，因为我们相信它就是数据中心的未来。Kubernetes 1.1 的发布是又一个重要里程碑，它将推动分布式系统与容器更广泛地被采用，并让我们走上一条必然通向全新一代产品与服务的道路。」—— Alex Polvi，CoreOS CEO。

> 「Univa 的客户在寻找可扩展、企业级的方案，以简化企业中容器与非容器工作负载的管理。我们选择 Kubernetes 作为新 Navops 套件的基础组件，它将帮助 IT 与 DevOps 团队快速把容器化工作负载集成进生产系统，并把这些工作负载延伸到云服务中。」—— Gary Tyreman，Univa CEO。

> 「我们看到客户对用 Kubernetes 大规模运行容器的巨大需求，这是推动 Redapt 专业服务业务增长的关键因素。作为值得信赖的顾问，工具带里有 Kubernetes 这样的工具真是太好了，它能帮客户达成目标。」—— Paul Welch，Redapt 云解决方案高级副总裁。

正如上面提到的，我们很希望得到你的帮助：

- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Slack](http://slack.kubernetes.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 StackOverflow 上提问（或回答问题）
- 通过[指南](https://kubernetes.io/docs/tutorials/kubernetes-basics/)开始运行、部署和使用 Kubernetes

但最重要的是，请告诉我们你正在如何用 Kubernetes 改造你的业务，以及我们怎样才能帮你做得更快。感谢你的支持！

## 总结

- 1.1 的叙事重心是「规模已被验证」：千节点、百万 QPS 这两个数字在当时是编排系统能否进入生产的分水岭。
- 网络改动值得单独记住：原生 IP tables 取代旧的用户态转发路径，收益是尾延迟降 80% 与 CPU 开销趋零，这类「数据面换实现」的优化往往比调参收益大一个数量级。
- HPA、Ingress、Job 三个对象同时进 Beta，意味着 Kubernetes 从「跑无状态服务」扩展到「自动扩缩 + 七层路由 + 批处理」三类工作负载。
- 滚动更新的语义在这一版被补全为「先健康再继续」，这是后来所有 Deployment 滚动策略的基础；此前更新可能把服务推向全部不可用的瞬间。
- 容易踩的坑：文中大量链接指向 `kubernetes.io/v1.1/docs/...` 老路径，如今多半 404，查资料应改用当前版本的 API 参考；HPA 当时只支持 CPU 指标，不要按今天的多指标能力去理解它。

---

> 💡 **译注**：为什么「原生 IP tables」能把尾延迟砍掉 80%？1.0 时代的 Service 转发依赖用户态代理（kube-proxy 的 userspace 模式）：每个数据包都要从内核态拷到用户态、查表、再拷回去，包一多就排队，尾延迟因此被放大。改用 IP tables 后，转发规则被下发到内核的 netfilter，包在协议栈里直接完成 DNAT，不再有两次上下文切换与内存拷贝。这也解释了公告里「CPU 开销几乎完全消除」的说法——省掉的是用户态代理进程的调度与拷贝成本，而不只是「算得更快」。
