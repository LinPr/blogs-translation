# Kubernetes 社区会议纪要 - 20160121

> 原文标题：Kubernetes Community Meeting Notes - 20160121
> 原文链接：https://kubernetes.io/blog/2016/01/kubernetes-community-meeting-notes_28/
> 发布日期：2016-01-28
> 原文作者：Rob Hirshfeld（纪要）

---

## 核心要点

- 本期重点是「应用配置」这件事：SIG-config 讨论的是运行在 Kubernetes 里的应用如何复用配置、如何做参数化（即模板），而不是讨论怎么部署 Kubernetes 本身。
- 参数化被归纳出三个真实需求：配置要有命名空间/集群级别的可见范围限制、要能做大改（改名）与小改（微调）两类定制、并且要允许外部方案或简单扩展接入，社区对具体做法尚未统一。
- 难点在于顺序：应用配置往往需要在一次操作里依序创建多个对象（"Distributed Chron"），因此必须在 compose、terraform、ansible 等众多既有选项之间找到一个「不强迫用户换工具」的平衡点。
- 关于 keystore 的容量取向：不适合塞大块数据/blob，大对象应该从另一个存储里按需拉取。
- SIG-federation 给出了集群联邦的设计方向：用统一的集群管理器把多个集群联邦起来，由它自动分发 Pod，并且 master 集群复用同一套 API。
- 一致性测试被明确为项目的优先级问题：预期前向兼容而非后向兼容，社区正在推动把测试提到更高的优先级。

## 导读

这是 2016 年 1 月 21 日社区会议的纪要，记录人换成了 Rob Hirshfeld。和上一期偏向演示不同，这一期内容更「设计」：应用配置的参数化边界在哪里、联邦化怎么落地、一致性测试该不该成为阻塞发布的硬门槛。文中出现的 `#18215`、PetSet、Ubernetes 这些名词都是当时正在进行中的具体提案，能帮助读者理解如今 ConfigMap、Operator、Cluster API 这些机制各自是从哪个痛点长出来的。阅读时注意区分「会议上的想法」与「已经落地的设计」——很多表述在 2016 年仍是进行时。

---

#### 1 月 21 日 —— 配置、联邦与测试，天哪。

纪要人：Rob Hirshfeld

- 用例分享（10 分钟）：[SFDC 的 Paul Brown](https://docs.google.com/a/google.com/presentation/d/1MEI97efplr3f-GDX1GcWGfkEuGKKV-4niu27kHOeMLk/edit?usp=sharing_eid&ts=56a114f8)
- SIG 汇报 —— SIG-config 与 [#18215](https://github.com/kubernetes/kubernetes/pull/18215) 的来龙去脉。

  - 主题是「K8s 里的应用配置」，不是「K8s 的部署」。
  - 讨论的焦点是配置的复用，具体说是参数化（也就是模板）。需求包括：
    - 包含作用域（集群、命名空间）
    - 轻微定制（改名字，但不改动主体配置）
    - 对「该怎么做」存在多种立场，包括允许外部方案或简单扩展
  - PetSet 创建的是带稳定命名空间（stable namespace）的实例
- 工作流提案

  - Distributed Chron。挑战在于：一份配置需要按顺序创建多个对象。
  - 正在设法平衡市面上众多的配置选项（compose、terraform、ansible 等等）
  - 目标是「在用户所在的地方与他们会合」（meet people where they are），保持简单
  - 问：对 keystore 的容量有没有倾向
    - 大尺寸 / 大块数据不适合
    - 对于更大的对象，可以从另一个存储里拉取数据（配置）
- SIG 汇报 —— SIG-federation —— Ubernetes-Lite 与 Ubernetes 设计的进展
- 目标是有一个集群管理器，这样就能把多个集群联邦起来。它们会自动分发 Pod。
- 计划是让 master 集群使用同一套 API
- [Quinton 的 Kubernetes 演讲](https://youtu.be/L2ZK24JojB4)
- [Kubernetes 的设计：](https://github.com/kubernetes/kubernetes/pull/19313)
- 一致性测试问答，Isaac Hollander McCreery

  - 发布流程中一致性测试的现状
  - 预期是前向兼容，但不保证后向兼容
  - 是否有兴趣开一个 sig-testing 会议
  - 测试需要成为项目中优先级更高的事项
  - 有大量精力在推动把它提为更高优先级

> 💡 **译注**：Ubernetes 是集群联邦（federation）的早期代号，后来拆成两档：Ubernetes-Lite 指「多个集群但共享同一套 API 与命名空间语义」的轻量形态，Ubernetes 指更完整的多集群联邦。这条路线后来演化为 `federation` API（v1.6 前后进入 beta），并在 2019 年前后被 Cluster API 与多集群管理方案取代。理解这段历史，有助于看懂今天「为什么 Kubernetes 本身不内置跨集群调度」。

想参与 Kubernetes 社区，可以考虑加入我们的 [Slack 频道](http://slack.k8s.io/)、看看 GitHub 上的 [Kubernetes 项目](https://github.com/kubernetes/)，或者加入 [Kubernetes-dev Google 群组](https://groups.google.com/forum/#!forum/kubernetes-dev)。如果你特别有热情，可以全都做一遍，然后参加我们的下一次社区对话——2016 年 1 月 27 日。请把自己或你想了解的话题加到[议程](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit)里，并加入[这个群组](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)以获得日历邀请。

还想看更多 Kubernetes 的内容？可以看这次会议的[录像](https://www.youtube.com/watch?v=izQLFx_6kwY&feature=youtu.be&list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ)，以及不断增长的 [Kubernetes 社区会议](https://www.youtube.com/playlist?list=PL69nYSiGNLP1pkHsbPjzAewvMgGUpkCnJ)录像档案。

## 总结

- 参数化的真正难点不是模板语法，而是作用域与顺序：配置要有可见范围限制（集群/命名空间），还要能在一次操作里依序创建多个互相依赖的对象。
- 「在用户所在的地方与他们会合」这条原则解释了为什么社区迟迟没有强行统一配置工具——已经在用 compose、terraform、ansible 的人不应该被迫迁移。
- keystore 不承担大对象的存储，这是一条明确的边界：配置应当保持小而可读，大块数据走外部存储按需拉取。
- 联邦化的设计取舍是「复用同一套 API」，而非新造一套跨集群接口；这个选择影响了后来 federation 的复杂度与最终命运。
- 一致性测试的定位被公开讨论为优先级问题，并明确只承诺前向兼容，这对依赖 Kubernetes API 的下游项目是一个必须记住的边界条件。
