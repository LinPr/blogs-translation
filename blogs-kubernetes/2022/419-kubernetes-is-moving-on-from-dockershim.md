# Kubernetes 告别 dockershim：承诺与后续步骤

> 原文标题：Kubernetes is Moving on From Dockershim: Commitments and Next Steps
> 原文链接：https://kubernetes.io/blog/2022/01/07/kubernetes-is-moving-on-from-dockershim/
> 发布日期：2022-01-07
> 原文作者：Sergey Kanzhelev, Jim Angel, Davanum Srinivas, Shannon Kularathna, Chris Short, Dawn Chen

---

## 核心要点

- Kubernetes **v1.24（2022 年 4 月）将彻底移除 dockershim**，v1.23 是最后一个内置 dockershim 的版本。
- 弃用在 **2020 年 12 月**正式宣布，移除时间点符合「弃用行为须继续可用至少一年」的项目弃用策略。
- 迁移意愿问卷收到 **600 多份**回复，结果显示仍有大量用户依赖 dockershim，且部分依赖不在用户自己可控的范围内。
- 项目曾在 2021 年**推迟过一次**移除，原因是其他容器运行时的采用率低于预期，这也给了项目更多时间识别阻塞问题。
- 1.24 发布团队与 CNCF 承诺**赶在 1.24 发布前**交付迁移文档、更新代码示例与教程，并产出面向集群运维者的迁移指南。

## 导读

Docker 是 Kubernetes 最早支持、也是被硬编码进 kubelet 的容器运行时，那个内置适配层就叫 dockershim。CRI（Container Runtime Interface）落地后，dockershim 成了项目里的一处异类——它让 kubelet 背着一段只服务单一运行时的代码，也让 CNCF 生态里一批工具长出了对这个适配层的脆弱依赖。这篇文章是移除前的最后一次集中沟通：为什么要移除、时间表怎么排、社区问卷暴露了什么、项目准备做什么来兜住迁移。对仍在用 Docker Engine 跑集群的人来说，结论很直接——现在就开始规划 1.24 的迁移。

---

Kubernetes 将在即将到来的 v1.24 版本中移除 dockershim。我们很高兴能借此再次践行社区价值观：支持开源容器运行时、让 kubelet 更小、并提升使用 Kubernetes 的团队的工程效率。如果你的 Kubernetes 集群[使用 Docker Engine 作为容器运行时](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/find-out-runtime-you-use/)，请准备好在 1.24 中完成迁移！想知道自己是否受影响，请参考[检查 dockershim 移除是否影响你](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/check-if-dockershim-removal-affects-you/)。

## 为什么要离开 dockershim

Docker 是 Kubernetes 使用的第一个容器运行时。这也是 Docker 对许多 Kubernetes 用户和爱好者来说如此熟悉的原因之一。对 Docker 的支持被硬编码进了 Kubernetes——项目把这个组件称作 dockershim。

随着容器化成为行业标准，Kubernetes 项目增加了对其他运行时的支持。这一进程最终凝结为容器运行时接口（CRI）的实现，让系统组件（比如 kubelet）能以标准化的方式与容器运行时对话。也正因如此，dockershim 变成了 Kubernetes 项目里的一处异常。对 Docker 和 dockershim 的依赖逐渐渗入 CNCF 生态中的各类工具与项目，产出了脆弱的代码。

移除 dockershim 这个 CRI 适配层，正是在践行 CNCF 的第一条价值观：「[快胜过慢](https://github.com/cncf/foundation/blob/master/charter.md#3-values)」。关于这个话题的后续沟通，敬请关注。

> 💡 **译注**：dockershim 的问题不在于「支持 Docker」本身，而在于它支持的**方式**。CRI 之前的 kubelet 直接内嵌了 Docker 的客户端逻辑，于是 kubelet 与 Docker 的 API 版本、错误语义、镜像与 Pod 的映射关系全部耦合在一起。CRI 把这些约定抽象成 gRPC 接口后，任何符合接口的运行时都能接进来，dockershim 就成了唯一一个「不是通过标准接口接入」的例外。留着它，等于让 kubelet 永远背着一份只为单一运行时存在的代码，也让生态里的工具误以为「Docker 就是 Kubernetes 的运行时模型」。

## 弃用时间表

我们在 2020 年 12 月[正式宣布](https://kubernetes.io/blog/2020/12/08/kubernetes-1-20-release-announcement/)弃用 dockershim。彻底移除的目标定在 Kubernetes 1.24，也就是 2022 年 4 月。这个时间表符合我们的[弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-a-feature-or-behavior)——弃用的行为在宣布之后必须继续正常工作至少 1 年。

包含 dockershim 的 Kubernetes 1.23 版本，我们还会在 Kubernetes 项目里继续支持一年。对于托管 Kubernetes 服务商而言，厂商支持很可能持续更久，但这取决于各家公司自己的安排。无论如何，我们相信所有集群运维方都有时间完成迁移。如果你对 dockershim 移除还有更多疑问，请参考 [Dockershim 弃用常见问题](https://kubernetes.io/dockershim)。

我们曾在[你准备好移除 Dockershim 了吗](https://kubernetes.io/blog/2021/11/12/are-you-ready-for-dockershim-removal/)这份问卷中询问大家是否觉得迁移准备就绪。我们收到了 600 多份回复。感谢每一位花时间填写问卷的人。

结果显示，要帮大家平稳迁移，我们还有很长的路要走。其他容器运行时确实存在，也已经被大量推广。但许多用户告诉我们，他们仍然依赖 dockershim，有时还存在需要返工重做的依赖。其中一些依赖并不在你的控制范围内。基于你们的反馈，我们正在采取以下一些措施。

## 后续步骤

基于你们提供的反馈：

- CNCF 和 1.24 发布团队承诺会在 1.24 发布前及时交付文档。这包括更多像本文这样信息量充足的博客文章、更新已有的代码示例、教程与任务文档，以及为集群运维者编写一份迁移指南。
- 我们正在联络 CNCF 社区的其他成员，帮助他们为这一变更做好准备。

如果你所在的项目依赖 dockershim，或者你有兴趣参与迁移工作，欢迎加入我们！无论是迁移工具还是文档，都总有空间容纳更多贡献者。想上手的话，来 [Kubernetes Slack](https://slack.kubernetes.io/) 的 [#sig-node](https://kubernetes.slack.com/archives/C0BP8PW9G) 频道打个招呼吧！

## 最后的话

作为一个项目，我们已经看到集群运维者在整个 2021 年里越来越多地采用其他容器运行时。我们相信迁移不存在重大阻塞。我们为改善迁移体验所采取的措施，会把这条路照得更亮一些。

我们理解，从 dockershim 迁移只是你为了让 Kubernetes 基础设施保持最新而需要做的又一件小事。对大多数人来说，这一步会直截了当、无感完成；在某些情况下，你会遇到磕碰或问题。社区已经充分讨论过推迟 dockershim 移除是否有帮助。例如，我们最近在 [11 月 11 日的 SIG Node 讨论](https://docs.google.com/document/d/1Ne57gvidMEWXR70OxxnRkYquAoMpt56o75oZtg-OeBg/edit#bookmark=id.r77y11bgzid)和 [12 月 6 日召开的 Kubernetes Steering 委员会会议](https://docs.google.com/document/d/1qazwMIHGeF3iUh5xMJIJ6PDr-S3bNkT8tNLRkSiOkOU/edit#bookmark=id.m0ir406av7jx)上都谈到了这件事。我们在 2021 年已经[推迟](https://github.com/kubernetes/enhancements/pull/2481/)过一次，因为其他运行时的采用率低于我们的期望，而这也给了我们更多时间去识别潜在的阻塞问题。

事到如今，我们相信你（以及 Kubernetes）从移除 dockershim 中获得的价值，足以抵消你付出的迁移成本。现在就开始规划，避免意外。在 Kubernetes 1.24 发布之前，我们还会带来更多更新与指南。

> 💡 **译注**：为什么「厂商支持更久」这件事值得单独提一句？因为托管服务的版本支持周期由服务商决定，而不是由 upstream 的发布节奏决定。EKS、GKE、AKS 这类平台往往会把某个 Kubernetes 小版本的支持窗口拉长到远超 upstream 的一年，dockershim 是否可用也随之不同。所以判断「我到底什么时候必须动」，要看**你所用的托管服务**的 dockershim 策略，而不能只看 upstream 1.24 的发布日期。

---

## 总结

- **这不是一次突然的移除，而是一条走了两年的既定路线。** 2020 年 12 月宣布弃用、2021 年因采用率不足推迟一次、2022 年 4 月在 1.24 中彻底移除，每一步都对得上项目自己的弃用策略。
- **受影响的前提是「用 Docker Engine 当容器运行时」。** 用 containerd 或 CRI-O 的集群不受影响；Docker 作为**构建镜像**的工具与这件事完全无关。
- **迁移的真正难点往往不在运行时本身，而在依赖链。** 问卷反馈里最关键的一条是「有些依赖不在你的控制范围内」——第三方 operator、日志采集、监控 agent 都可能假定节点上有 Docker socket。
- **文档与工具是这次的主要交付物。** 1.24 发布团队承诺的迁移指南、更新过的示例与教程，比任何口头安抚都更值得先去读一遍。
- **时间窗比 upstream 支持期更重要。** v1.23 在 upstream 还有一年支持，托管服务商的周期通常更长，但具体看厂商；不要用 upstream 的日期倒推自己的截止日。
- 一句话概括：dockershim 的移除是 CRI 抽象迟到的收尾——短期有迁移成本，长期换来的是一个只认标准接口、不再为单一运行时背债的 kubelet。
