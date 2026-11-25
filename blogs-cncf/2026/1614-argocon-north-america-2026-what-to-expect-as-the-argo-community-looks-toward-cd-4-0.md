# ArgoCon North America 2026：Argo 社区望向 CD 4.0 之际，值得期待什么

> 原文标题：ArgoCon North America 2026: What to expect as the Argo community looks toward CD 4.0
> 原文链接：https://www.cncf.io/blog/2026/09/30/argocon-north-america-2026-what-to-expect-as-the-argo-community-looks-toward-cd-4-0/
> 发布日期：2026-09-30
> 原文作者：Dan Garfield、Christian Hernandez、Katie Lamkin（ArgoCon 联合主席）

---

## 核心要点

- Argo 社区已经启动 **Argo CD 4.0** 的愿景（visioning）流程，ArgoCon 被定位成讨论「用户今天在建什么、项目下一步往哪走」的场合。
- 首届 ArgoCon 是线上活动，聚集了近 4,000 名参会者，由 Intuit、Red Hat 与 Codefresh（现属 Octopus Deploy）联合举办。
- Argo 由四个项目组成：Argo CD、Argo Workflows、Argo Rollouts、Argo Events；可组合使用，也常被团队单独使用。
- ArgoCon North America 2026 是全天、双 track 活动，开场是维护者 keynote（讲近期进展与即将发布的版本），随后是社区实践分享。
- 往届讨论过的极端规模案例值得留意：在卫星上跑 Argo CD、把 Argo CD 扩到 60,000 个应用以上、用 Argo Workflows 处理大规模机器学习的超大数据集。
- 议程明确包含「翻车现场」——没按计划走的情况以及别人能从中吸取什么。

## 导读

这是一篇会议预告，但它的信息量在于把 Argo 项目的处境摆了出来：四个项目各自解决不同问题、又能组合成一套交付体系，用户规模已经推到卫星和六万应用的量级，而 CD 4.0 的愿景流程刚刚开局——这正是社区最需要坐下来对齐的时刻。文中讲了这一天怎么安排、适合谁来、需不需要提前准备。它还解释了为什么在 KubeCon 之外还要单独办这样一个会：Argo 的实践经验有大量细节藏在维护者和重度用户的脑子里，只能靠面对面交换。对已经在生产里跑 Argo 的团队，这一天更像一次集中的经验审计。

---

整个 Argo 项目的工作正在加速：采用率在增长、新的用例在出现、越来越多的维护者在社区里贡献。社区同时也启动了 Argo CD 4.0 的愿景流程，这让 ArgoCon 成为一个围绕「用户今天在建什么、项目下一步往哪走」建立连接的场合。

## 从一场线上聚会到全球社区

第一届 [ArgoCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/argocon/) 是一场线上活动，聚集了近 4,000 名参会者。Argo 的创造者 Pratik Wadher 与项目维护者一同出席，活动由 Intuit、Red Hat 与 Codefresh（现已成为 Octopus Deploy 的一部分）合作举办。

此后，ArgoCon 既以独立活动形式举办过，也作为 KubeCon + CloudNativeCon 的同期活动举办过，足迹横跨三大洲。

这场活动的核心，是 Argo 项目本身的广度。Argo 涵盖四个项目：Argo CD、Argo Workflows、Argo Rollouts 与 Argo Events。它们可以一起用，但每一个都在解决各自不同的问题，也常被团队单独使用。

> 💡 **译注**：把四个项目说成「一套工具」很容易误导。Argo CD 管声明式的持续交付（集群状态向 Git 收敛），Workflows 管 DAG/步骤式的批处理编排，Rollouts 管渐进式发布（canary、blue-green），Events 管事件触发。它们共享 Kubernetes 这个底座和 CRD 风格，但依赖方向和数据模型并不相同——所以社区里既有「四个全用」的平台团队，也有「只用 Rollouts」的团队。

与 Kubernetes 很像，Argo 各项目提供的是一组积木，团队可以用它们搭出适合自身需求的系统。把社区聚在一起，让实践者有机会展示自己搭了什么、讨论他们如何应对技术挑战、并交换最佳实践。

## 为什么要办 ArgoCon？

ArgoCon 为 Argo 维护者和实践者创造了一个专门的空间，用来交换落地经验、技术教训与想法。

这些经验的广度，恰好反映了项目被使用的不同方式。此前的社区讨论包括：在卫星上运行 Argo CD、把 Argo CD 扩展到 60,000 个应用以上的方法，以及用 Argo Workflows 在超大数据集上做机器学习。

对 KubeCon + CloudNativeCon 的参会者来说，ArgoCon 提供了一个深入这些项目、并直接从维护者和实践者那里学习的机会。

## 这一天会是什么样？

ArgoCon North America 2026 将是一场全天、双 track 的活动，演讲既覆盖 Argo 的各个项目，也包含它们如何组合使用的实例。

这一天将以维护者的 keynote 开场，内容涵盖近期进展以及即将发布的版本中值得期待的部分。随后议程进入社区成员的分享，讲他们的经验与方法。

全天的休息与茶点时间，也是继续与其他参会者、维护者以及参与 Argo 生态的组织交谈的机会。

## 参会者能带走什么？

参会者可以期待拿到改善软件交付、管理数据与机器学习流水线、以及实施渐进式交付的实用思路。

各场次会分享最佳实践，也会分享来自真实落地的教训——包括事情没有按计划发展的情形，以及其他人能从中学到什么。参会者还会听到新特性介绍，以及各个 Argo 项目各自的方向。

## 谁最适合参加？

ArgoCon 适合对 Argo 项目及其所解决问题感兴趣的实践者、管理员、用户、平台团队和工程负责人。

无论你已经在生产环境运行 Argo，还是想了解其他团队如何处理软件交付、工作流、事件与渐进式交付，这场活动都提供了同时向项目维护者与社区同伴学习的机会。

## 需要提前做功课吗？

不需要特别准备，但带着问题和经验来会更有收获。

那可能是一个你一直想不明白的疑问、一个效果特别好的实现，或者一个没按预期发展的情形。把这些经验与问题分享给维护者和其他社区成员，既能帮助社区互相学习，也会影响项目后续的演进方向。

## 找到你的社区

ArgoCon 归根到底是为了把构建、维护和使用 Argo 项目的人聚在一起。

通过创造分享技术经验、挑战、成功与问题的空间，这场活动让社区成员不仅能互相学习，也能贡献反馈与想法，帮助项目往前走。

欢迎在 KubeCon + CloudNativeCon North America 期间参加 ArgoCon North America 2026，加入 Argo 社区。

[立即报名](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026)

---

## 总结

- **这场会的真正议题是 CD 4.0**：Argo CD 4.0 的愿景流程刚启动，ArgoCon 是社区第一次集中对齐「4.0 该解决什么」的场合；如果你对 Argo CD 的方向有话要说，这是最直接的窗口。
- **四个项目，四种问题**：Argo CD（持续交付）、Workflows（编排）、Rollouts（渐进式发布）、Events（事件触发）共享 Kubernetes 底座但数据模型各异，会议的双 track 结构正是为了照顾「只用其中一个」的团队。
- **规模案例是干货来源**：卫星上跑 Argo CD、60,000+ 应用的扩缩、Workflows 上的大规模 ML，这些数字背后是别人已经踩过的坑，比自己试错便宜得多。
- **翻车经验被写进议程**：官方明确说要讲「没按计划走的情况」，这类内容通常比成功案例更有复用价值。
- **准备成本很低**：无需预习，但带一个具体问题去，收益差别很大。
- **一句话概括**：这是一场围绕「Argo 下一步」的社区对齐会，而不是产品发布会。
