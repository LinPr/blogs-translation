# GitOps Days 2022：Flux Flagger 深度解析

> 原文标题：GitOps Days 2022: Flux Flagger deep dive
> 原文链接：https://www.cncf.io/blog/2022/08/30/gitops-days-2022-flux-flagger-deep-dive/
> 发布日期：2022-08-30

---

## 核心要点

- Helm OCI 支持随 flux2 v0.31 发布：Flux 可以从 OCI 兼容的容器 registry 拉取 chart，并用 Kubernetes Docker secret、用户名密码或 token 认证。
- Flux 已经支持把期望状态以 Helm chart、纯 YAML、Kustomize overlay 等多种格式存放；[RFC 0003](https://github.com/fluxcd/flux2/tree/main/rfcs/0003-kubernetes-oci) 让 OCI 成为集群内一切内容的唯一来源，并可用 cosign 替代 PGP 做验证。
- Kubernetes Job「只跑一次」的语义是所有 GitOps 工具的共同痛点；解法包括 CronJob、Helm hook、两个 Kustomization 交替触发，以及用 Tekton 承载复杂流程。
- Flagger 的 webhook 与自定义 Loadtester 可以把 Tekton 流水线挂进 canary 的预发布阶段，借此绕开 Job 只能运行单个镜像的限制。
- Flux 的状态观测建立在 kstatus 之上，因此不限于 Deployment 等内置类型，任何遵循 kstatus 标准的 CRD 都能被等待并回报状态。
- 非 CLI 用户可以用 Weave GitOps Core 这个开源 Web UI 查看 application、source、资源图与实时状态。

## 导读

这是 Flux 维护者 Stefan Prodan 与 Philip Laine 在 GitOps Days 2022 上 90 分钟演讲的整理稿，作者按时间戳把内容切成了可跳读的小节。文章覆盖四件事：Flux 对 Helm 的 OCI 支持、把 OCI 扩展到 Kubernetes 配置的 RFC、用 Flux 管理 Kubernetes Job 的各种变通方案，以及 GitOps 流水线的可观测性。每一节都标了视频时间点，适合当作「看演讲前先扫一遍要点」的索引来读。读完你能拿到 Flux 在 OCI 与 Job 两个长期痛点上当前的能力边界，以及 Flagger 被「非常规使用」时能做到什么。

---

大家好！👋 如果你错过了 Flux 维护者 Stefan Prodan 和 Philip Laine 在 [GitOps Days 2022](http://gitopsdays.com) 的分享，现在可以[在线观看完整演讲](https://youtu.be/9SVmaOSWZZE)了！这篇博客梳理了这场内容塞得满满的 90 分钟演讲的要点，并附上跳到具体片段的链接 🎬👀 来看看吧！🕵️

## Flux 项目概览

对新用户，Stefan 从 [0:48](https://youtu.be/9SVmaOSWZZE?t=48) 开始做了一个简短的 Flux 项目概览。其中包括一些背景：旧版本是在 Kubernetes 早期写就的——这段历史可能大家都会感兴趣。[2:35](https://youtu.be/9SVmaOSWZZE?t=155) 他接着总结了当前版本的 Flux 能做什么，[3:55](https://youtu.be/9SVmaOSWZZE?t=235) 则是子项目 Flagger。

## Flux 对 Helm 的 OCI 支持

过去一年里呼声最高的特性之一，是让 Flux 支持 Helm 的 OCI。[7:50](https://youtu.be/9SVmaOSWZZE?t=470) 好消息是 Helm OCI 支持已在 flux2 v0.31 版本中发布！这意味着你可以用 Flux 从 OCI 兼容的容器 registry 拉取 chart，并用 Kubernetes Docker secret、用户名 / 密码凭据，或 GitHub 这类支持 token 的 registry 的 token 来做认证。

Stefan 描述了接下来一个月内的计划 [9:10](https://youtu.be/9SVmaOSWZZE?t=550)：支持 OIDC 认证、自托管容器 registry 的自签名证书，以及从 Git 中的 chart 到 OCI 中 chart 的依赖关系。他还展示了 [12:00](https://youtu.be/9SVmaOSWZZE?t=720) 从 HTTPS Helm 仓库迁移到 OCI 仓库时 manifest 有哪些差异。剧透一下——改动清晰且极小 🙂

## 对 Kubernetes 配置的 OCI 支持

如果你想用 OCI 做的不仅是 Helm 呢？[17:50](https://youtu.be/9SVmaOSWZZE?t=1070) Flux 已经支持用多种格式存放你的期望状态——Helm chart、纯 YAML manifest、Kustomize overlay，以及在安装 [Weave TF-controller](https://github.com/weaveworks/tf-controller) 这类可选组件时的 Terraform 配置等。好消息是，[18:12](https://youtu.be/9SVmaOSWZZE?t=1092) 已经有一个 [RFC](https://github.com/fluxcd/flux2/tree/main/rfcs/0003-kubernetes-oci) 正是做这件事——让用户选择 OCI 作为集群内一切内容的唯一来源。这样一来，你可以用 cosign 而不是 PGP 做验证，其他特性应该保持一致。该 RFC 现已标记为可实施，相关工作已经启动！

## Flux 的 GitHub Repository Dispatch

[20:40](https://youtu.be/9SVmaOSWZZE?t=1240) 在最新版本的 Flux 中，一位社区成员加入了与 GitHub Repository Dispatch API 的集成，让你可以搭建发布晋级流水线——例如，指示 Staging 集群上的 Flux 总是安装最新可用的 Helm chart，在那里跑 Helm 测试，等应用按预期运行后，Flux 会向 Dispatch API 发送一个事件，GitHub Action 就能通过一次 Git commit 把该版本从 Staging 晋级到 Production。参见[我们文档中的分步指南](https://fluxcd.io/docs/use-cases/gh-actions-helm-promotion/)。

## 用 Flux 管理 Kubernetes Job

Philip 介绍了用 Flux 管理 Job 的挑战和若干解法。[23:47](https://youtu.be/9SVmaOSWZZE?t=1428) 从历史上看，触发 Kubernetes Job 对每个 GitOps 工具都是难题，因为一个 Kubernetes Job 资源代表的是一个「只运行到完成一次」的 Pod。要再次触发这个 job，你必须创建新的 Job 资源，或者删掉 Job 再重建。虽然大多数传统 CI/CD 流水线提供这个功能，但今天用 Flux 去调和集群里的一个 Job，它只会运行一次，跑完它的使命就结束了。这正是让部分开发者迟迟不肯接受 GitOps 的障碍。

[26:42](https://youtu.be/9SVmaOSWZZE?t=1602) Philip 解释了今天配合 Flux 开箱即用的几种现有方案：CronJob——如果你的用例允许 Pod 按计划运行；以及 Helm hook——想做事前 / 事后动作的开发者的首选方案。不幸的是，对非 Helm 用户来说没有等价选项。Philip 在 [27:54](https://youtu.be/9SVmaOSWZZE?t=1674) 针对这一点，给出了不依赖 Helm、用 GitOps 管理 Job 的潜在用例与解法。

[29:09](https://youtu.be/9SVmaOSWZZE?t=1749) Phillip 解释了数据库迁移这个用例、它当前的问题，并演示了一种替代技法：用两个 Kustomization 解决围绕 Job 触发与 Flux 的大部分抱怨。

[37:09](https://youtu.be/9SVmaOSWZZE?t=2229) Philip 解释了部署前后 job 在传统 CI/CD 系统里非常常见，但 Kubernetes Job 因为只能运行单个镜像而限制了用例，这正是 Tekton 能帮上忙的地方。他解释了 Tekton 当前的问题以及围绕它们的若干解法。包括 [39:29](https://youtu.be/9SVmaOSWZZE?t=2369) Kevin McDermott 的一个早期方案，把 Flux 的 notification controller 与 Tekton 的 event listener 集成。另一个方案是 [41:50](https://youtu.be/9SVmaOSWZZE?t=2510) 在 Flagger 的 canary 资源里使用 webhook，来实现例如 Helm 测试，以及利用 Flagger 内置 load tester 逻辑能做的各种事情。

[43:17](https://youtu.be/9SVmaOSWZZE?t=2597) 这就来到了 Philip 称为「I am sorry Stefan」的那部分，因为他「误用」了 Stefan 构建的工具，比如 Flagger 😂 其中一个不常听到的用例是：构建你自己的 Loadtester，以更多功能扩展 Flagger 内置的 tester，并由此想出新的点子。Philip 演示了一个自定义 Loadtester，在 rollout 之前触发 Tekton 跑复杂流水线 🤯，还演示了运行 Job 时你可能会关注的其他用例。[53:40](https://youtu.be/9SVmaOSWZZE?t=3220) 他说明了用 Tekton 做这类方案的好处，主要在于运行结果存储在 Kube API 而不是内存中，因此多次运行之间可以省下开销。

> 💡 **译注**：为什么「两个 Kustomization」这种看起来很别扭的技法反而成了主推方案？根源在 Job 的不可变性：Job 的 `spec` 里有 `ttlSecondsAfterFinished`、`generateName` 这类字段，但 Flux 调和的是「声明式期望状态」，它无法表达「这次要跑、下次不要跑」这种一次性语义。两个 Kustomization 的做法让其中一个持有 Job 定义、另一个负责在需要时把它替换掉（或改变其不可变字段触发重建），于是「触发」被翻译成了「让期望状态发生一次可观测的变化」——这是在不改动 GitOps 模型的前提下最接近幂等的做法。真正需要多步骤、多镜像的流程时，才应该交给 Tekton，因为它把「一次运行」建模成一串带状态的 TaskRun，而不是一个只能跑一次镜像的 Job。

## GitOps 流水线的可观测性

Stefan [55:00](https://youtu.be/9SVmaOSWZZE?t=3300) 讲了 Flux 内置的可观测性特性与工具。Flux v2 工具内置的主要特性之一依赖 kstatus 的魔法，它不仅支持 Deployment 这类 Kubernetes 内置资源类型，也支持任何集成了 kstatus 标准的 Custom Resource Definition。这让 Flux 可以等待并回报某个 Custom Resource 的状态。

[1:01:34](https://youtu.be/9SVmaOSWZZE?t=3694) Stefan 随后概述了如何用 Flux 搭建基于 Prometheus 栈、Loki 与 Grafana dashboard 的监控。他还讲解并解释了自定义 Flux dashboard 的配置细节，并演示了如何用这些 dashboard 针对不同开发者角色做不同场景下的监控。

但不用 CLI 的用户怎么用 dashboard？[1:17:20](https://youtu.be/9SVmaOSWZZE?t=4640) 为此 Stefan 演示了 Weave GitOps Core，一个面向 Flux 的开源 Web UI！[1:18:57](https://youtu.be/9SVmaOSWZZE?t=4737) Stefan 从登录界面开始，介绍了 Dex 集成 OIDC 提供方等功能选项。[1:19:39](https://youtu.be/9SVmaOSWZZE?t=4779) 我们看到 Web UI 如何以清晰的列表展示 application 和 source。[1:20:29](https://youtu.be/9SVmaOSWZZE?t=4829) 他部署了一个微服务演示应用，展示该 UI 如何让你展开一个 application、看到集群上被调和的所有其他 Flux 对象，再下钻一层看到某个 Flux 对象（比如一个 Kustomization）定义的 Kubernetes 对象——以及它们的事件、资源与来源的可视化图、以及实时状态。此外还有一个视图可以看到每个 Flux 对象在集群中实际存在的 YAML 定义，这对不想用 CLI 的人排查问题很有帮助。

# 视频！

如果你想从头看到尾，这里是完整视频：

# 下一步

想进一步了解 Flux，请访问 [Flux 网站](https://fluxcd.io/)和[文档](https://fluxcd.io/docs/)，并在 [GitHub](https://github.com/fluxcd/flux2) 上给我们点个 star，也欢迎到 [CNCF Slack 的 #flux 频道](https://cloud-native.slack.com/archives/CLAJ40HV3)找我们（[点此获取邀请](https://communityinviter.com/apps/cloud-native/cncf)）。

错过了 [GitOps Days](https://www.gitopsdays.com/) 大会？没关系，你可以在 [GitOps Days 2022 播放列表](https://youtube.com/playlist?list=PL9lTuCFNLaD0NVkR17tno4X6BkxsbZZfr)点播观看全部场次。

## 总结

- **OCI 是这一轮的主线**：Helm chart 从 OCI registry 拉取已在 flux2 v0.31 落地；把整个集群的期望状态都放进 OCI（RFC 0003）则是下一步，且换用 cosign 做验证后其他行为不变。
- **Job 的问题没有「完美解」**：CronJob 只适合定时场景，Helm hook 只服务 Helm 用户，两个 Kustomization 是绕开不可变性的通用技法，Tekton 才是多步骤流程的正解——按用例选，别指望一个方案通吃。
- **Flagger 的价值不止灰度发布**：它的 webhook 和自定义 Loadtester 相当于一个可编程的「发布前检查钩子」，能和 Tekton 这类流水线拼起来用。
- **kstatus 是可观测性的地基**：Flux 能等待自定义资源，靠的是资源实现 kstatus 标准；写 CRD 时遵循它，等于免费获得 Flux 的状态回报能力。
- **这篇是索引而非教程**：每个小节都只给要点和时间戳，真正的配置细节在视频与文档里，想上手别停在这篇。
