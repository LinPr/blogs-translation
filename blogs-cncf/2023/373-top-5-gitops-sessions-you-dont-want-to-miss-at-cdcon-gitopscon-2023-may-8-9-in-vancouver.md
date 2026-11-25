# cdCon + GitOpsCon 2023（5 月 8–9 日，温哥华）最不该错过的 5 场 GitOps 分享

> 原文标题：Top 5 GitOps sessions you don’t want to miss at cdCon + GitOpsCon 2023 (May 8-9 in Vancouver)!
> 原文链接：https://www.cncf.io/blog/2023/04/14/top-5-gitops-sessions-you-dont-want-to-miss-at-cdcon-gitopscon-2023-may-8-9-in-vancouver/
> 发布日期：2023-04-14

---

## 核心要点

- cdCon + GitOpsCon 2023 于 **5 月 8–9 日**在加拿大温哥华举行，由 CNCF 与 CD Foundation 合办，**标准票价 4 月 23 日截止**。
- 议程委员会从 **250+ 份投稿**中筛出 **60+ 场**，覆盖技术挑战、深度解析、终端用户案例与入门内容。
- 委员会单独挑出的 Top 5 之一是**用 Kepler 量化 GitOps 架构的能耗与 CO₂ 排放**——把「绿色云原生」做成了可测量的基准测试。
- Argo CD 相关的两场分别解决「PR 里看不见渲染后的差异」和「1 万个 Application 怎么在 40 分钟内同步完」。
- GitLab 已决定把 Flux 集成进 GitLab agent for Kubernetes，演讲会讲清底层实现、最佳实践与路线图。
- RingCentral 分享的是**持续数年的迁移过程**而非结论：如何从小处起步、安全推进 Kubernetes 迁移。

## 导读

这是一篇会议推介，但它同时是一份 2023 年 GitOps 痛点清单：能耗怎么算、Helm/Kustomize 渲染后的差异怎么审、大规模 Argo CD 的 CPU 瓶颈怎么破、多集群 agent 与 reconciler 的边界在哪。每一场分享都对应一个真实的生产难题，而不是功能宣讲。如果你的团队正在做 Argo CD 或 Flux 的规模化落地，下面这五场里至少有三场值得回看录像。顺带提醒：标准票价在 4 月 23 日结束。

---

在现代技术栈中，CI/CD 让 GitOps 成为可能。当越来越多的组织使用 CD 与 GitOps 的实践和技术来快速、可靠、安全地交付新功能时，CNCF 与 CD Foundation 把 [cdCon + GitOpsCon](https://events.linuxfoundation.org/cdcon-gitopscon/) 合并为一场专为 CD 与 GitOps 从业者设计的活动，便成了自然的演进。抓紧时间——标准票价将于 4 月 23 日结束！

通过把 CD 与 GitOps 两个社区聚到一起，今年 5 月 8–9 日在加拿大温哥华，我们让项目、用户与组织能够协作并共同塑造 CD 与 GitOps 的未来。这种协作的重要一环，就是保证有一份出色的议程来推动学习与对话。

[cdCon + GitOpsCon 议程委员会](https://events.linuxfoundation.org/cdcon-gitopscon/program/gitopscon-program-committee/)评审了 **250 多份**投稿，为最终议程选出 **60 多场**分享——从技术挑战与深度解析，到终端用户故事与入门内容。在这 60 多场里，委员会又精选出一个你真正不该错过的 Top 5：

- [评估 GitOps 架构的能耗足迹：一份基准分析](https://sched.co/1Jp7y) – *Al-Hussein Hameed Jasim，Tetra Pak & Niki Manoledaki，Weaveworks*：DevOps 实践的持续普及带来了不断增长的能耗需求。Jasim 与 Manoledaki 对 GitOps 架构与流程的能耗及相应 CO₂ 排放做了对比分析，借助轻量级的 Pod 级功耗指标 exporter **Kepler** 采集能耗相关数据来构建基准测试方法。听完你会理解这些发现对云原生领域意味着什么，也会拿到一些评估环保方案的新方法。

- [如何预览并 Diff 你的 Argo CD 部署](https://sched.co/1Jp9B) – *Kostis Kapelonis，Codefresh*：任何主流 Git 平台在创建 Pull Request 时都内置了「拟议改动与当前代码」的 diff 展示。理论上，这个 diff 足以让人理解改动内容以及它对目标环境的影响。但当你使用 Kustomize 或 Helm 这类负责为目标集群渲染 Kubernetes manifest 的模板工具时，如果要评审一份 Kubernetes manifest 的 PR，你看不到「究竟会改什么、这个 PR 会如何影响 Argo CD」的全貌。在这场分享中，你会学到另外四种对 Argo CD manifest 做 diff 的方式，以及如何为 PR 流程补上「改的是什么」的额外上下文。

- [Kubernetes 速赢与迁移最佳实践：RingCentral 案例](https://sched.co/1JpAy) – *Ivan Anisimov，RingCentral*：服务发现、自动发布与回滚、自愈，是 Kubernetes 众多好处中的几项。但迁移绝非小事，对企业来说可能是一个持续数年的项目。在这场分享中，Anisimov 介绍 RingCentral 在其仍在进行的迁移中学到的东西，并重点介绍那些能帮你「从小处起步、安全持续推进」的关键项目。听完你会得到一个经过真实世界检验的案例，以及一套可操作的起步步骤。

- [GitLab + Flux！](https://sched.co/1JpBk) – *Priyanka "Pinky" Ravi，Weaveworks & Viktor Nagy，GitLab*：由于 GitLab 与 Flux 的用户高度重叠，GitLab 已决定把 Flux 集成进 GitLab agent for Kubernetes。这场分享会拆解底层如何运作、有哪些最佳实践需要考虑，以及用户在路线图上能期待什么。Ravi 与 Nagy 还会说明「只用 Flux」与「只用 agent for Kubernetes」的差别、如何把 Flux 与 GitLab 的 UI 一起用，以及未来用户在 GitLab 与 Flux 的访问管理之间获得更顺畅体验的方式，并分享这次新集成给 GitLab 带来的一堆令人兴奋的东西。

- [一份关于 Argo 可扩展性的定量研究](https://sched.co/1JpBM) – *Andrew Anderson & Jun Duan，IBM*：Anderson 与 Duan 是如何在不到 **40 分钟**内同步 **1 万个** Argo CD Application 的？在这场分享中，他们讨论 Argo CD 的可扩展性——在性能尚属合理的前提下能支持多少个 Argo CD Application，以及从上游 Git 仓库的改动到下游 Kubernetes 集群资源之间的同步延迟。他们还讨论了 CPU 为何很容易成为性能瓶颈，以及三条应对路径：降低计算需求、增加算力供给、接受更长的同步延迟。

无论你是刚接触 GitOps 与 CD，还是资深技术人员，这场活动都是理想机会。你可以从经验丰富的从业者那里了解采用最有效的开源 GitOps 与 CD 技术（包括 Argo、Flux、Tekton、Jenkins、Spinnaker 与 CDEvents）时会遇到哪些挑战、有哪些最佳实践。

不管你是 CD & GitOps 新手，还是想强化已有认知，cdCon + GitOpsCon 都有适合你的内容。查看完整议程并[立即注册](https://events.linuxfoundation.org/cdcon-gitopscon/register/)！

> 💡 **译注**：为什么「在 PR 里看 diff」这件事在 GitOps 里反而变难了？因为传统 PR diff 比较的是**源码**，而 Argo CD 真正 apply 的是**渲染产物**。Kustomize 的 overlay 与 Helm 的 values 都可能让最终 manifest 与你在 diff 里看到的那几行 YAML 完全不同——一个 values 改动可以展开成几十个资源的变更，甚至引入 PR 里根本没出现的新对象。所以 Kapelonis 那场讲的「另外四种 diff 方式」，本质是把评审对象从源码换成渲染结果，这也是 Argo CD 用户在生产环境里最容易漏掉的一道闸门。

## 总结

- 这是一场**双社区合办**的活动：cdCon 代表 CI/CD 工程实践，GitOpsCon 代表声明式交付，合并后议程同时覆盖 Argo、Flux、Tekton、Jenkins、Spinnaker 与 CDEvents。
- Top 5 的选法很有信息量：一场讲能耗（可持续性）、两场讲 Argo CD（差异评审与规模化）、一场讲 Flux 与 GitLab 的集成、一场讲企业级迁移案例——正好对应「成本、可控、规模、生态、落地」五个维度。
- 大规模 Argo CD 的关键结论写在摘要里：CPU 是瓶颈，扩容不是唯一解，降低计算需求与接受更长同步延迟同样有效。
- GitLab 集成 Flux 这件事值得单独关注：它意味着 GitOps 的两种主流形态（agent 拉取式 vs. reconciler 持续调谐）开始在同一产品里共存。
- 票价截止日是 4 月 23 日（标准价），错过则按现场价；如果只为看内容，会后录像通常也会放出。
