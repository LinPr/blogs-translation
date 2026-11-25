# 优化 Kyverno CLI 性能：我的 LFX 导师计划之旅

> 原文标题：Optimizing Kyverno CLI performance: My LFX mentorship journey
> 原文链接：https://www.cncf.io/blog/2025/12/10/optimizing-kyverno-cli-performance-my-lfx-mentorship-journey/
> 发布日期：2025-12-10

---

## 核心要点

- 在 3000+ 资源的集群上用 Kyverno CLI 校验策略，原本要跑 10–15 分钟；优化后降到 1–2 秒，提速 99%。
- 三个瓶颈都要在同一个 PR 体系里解决：顺序拉取资源（每个 GVK 串行）、重复拉取 namespace（每次 API 调用 +200ms）、每个资源都重建 RestMapper（每次发现 +200ms）。
- 解法是「并发资源加载器（worker pool）+ namespace 缓存 + 延迟 RestMapper 发现」三件套，都用懒加载思路削掉重复工作。
- 并发加载器对 3000+ 资源的加载效率比串行高 80%，并发度与单次 API 拉取数量分别由 `--concurrent` 和 `--batch-size` 控制。
- 新增 `--show-performance` 标志暴露性能指标，让用户能在生产级集群上自己调优 worker 数与 batch size。
- 这是 LFX Mentorship 12 周项目的产出，配套两份 PR（#13560、#13550）与一份 Kyverno Design Proposal。

## 导读

一个 CLI 命令在大集群上跑 15 分钟，看起来像是「策略引擎慢」，实际上是被三处串行的、重复的 API 调用拖垮的：资源按 GVK 一个个取、namespace 反复重取、RestMapper 每个资源都重建一次。作者在 LFX 导师计划里做的，就是把这三点分别改成并发、缓存和懒加载，最终把执行时间压到 1–2 秒。这篇文章既是一次性能排查的完整复盘，也是一份「如何参加 LFX 导师计划」的实操记录。

---

### 为什么选择开源

2025 年初探索 [CNCF 项目](https://www.cncf.io/projects/)时，我偶然发现了 [Kyverno](https://www.cncf.io/projects/kyverno/)，它的社区给我留下了深刻印象。导师和社区成员鼓励我加入 [LFX Mentorship](https://lfx.linuxfoundation.org/tools/mentorship/)，也激励我去帮助更多人开启自己的开源之旅。起初只是一点好奇，很快就变成了一段有意义的开源贡献旅程。

### Kyverno 是什么

Kyverno 是一个运行在 Kubernetes 集群中的云原生策略引擎。它通过「策略即代码」为平台和应用强制实施安全与合规的最佳实践。Kyverno 以动态准入控制器的形式工作，依据策略规则对资源执行 mutate、validate 或 generate 操作。

> 💡 **译注**：Kyverno 与 OPA/Gatekeeper 的关键区别在于「不需要学一门新语言」——策略直接用 Kubernetes 原生的 YAML 写，规则里的匹配条件、变量都沿用 K8s 的对象结构。这也是它成为 CNCF 毕业项目的直接原因之一：运维团队的学习成本低得多。

### LFX 导师计划简介

LFX 导师计划是一个为期 12 周的项目，为学员提供参与开源项目的指导与支持。项目维护者给学生提供边学边做的机会，通过为社区驱动的项目做贡献来获得真实世界经验。该计划每年运行三次，分别在春季、夏季和秋季。

### 选拔流程与上手

了解 LFX 导师计划后，我按官方流程提交了申请。在贡献了几周之后，我对 Kyverno 的代码库、社区和维护者都熟悉了起来。我意识到 Kyverno 的项目最适合我。

申请流程从创建学员档案开始，我回答了一些关于背景、申请动机和对项目理解方式的基础问题。我提交了一封求职信（cover letter），强调我的动机、我能为社区做什么，以及我解决问题的方法，还附上了此前对 Kyverno 贡献的链接。

### 我的导师计划工作

被选中参与 Kyverno 项目后，我的工作从与导师 [Shuting Zhao](https://mentorship.lfx.linuxfoundation.org/mentor/6c6848ba-76ae-49b6-a3b0-3754deb849f7)、[Mariam Fahmy](https://mentorship.lfx.linuxfoundation.org/mentor/f9b67ae7-aea2-49ca-97de-5b83c53194cf) 和 [Yugandhar Reddy Suthari](https://mentorship.lfx.linuxfoundation.org/mentor/bede4d74-a783-42a5-9a94-d043c78fa207) 的启动会议开始。我们每周开会，跟踪进度、规划下一步并评审我的工作。

最初我们聚焦在上手流程上：理解问题陈述、研究受影响的代码库，并起草一份 Kyverno Design Proposal（KDP），即针对本项目问题陈述的解决方案设计。方案定稿后，我才开始实现。

### 问题陈述

Kyverno 提供了一个命令行界面（CLI），可以在把策略应用到集群之前，先用它校验和测试策略与资源的匹配情况。使用 Kyverno CLI 的 apply 命令时，资源可以来自文件清单、stdin，也可以通过 `--cluster` 标志直接取自集群中的现有资源。

当使用 `kubectl apply policy.yaml --cluster` 对集群中已有的资源实施策略时，结果在 1–2 秒内就能返回。然而，当被策略校验的资源数量达到 3000+ 时，apply 命令的执行时间约为 10–15 分钟。

> 💡 **译注**：为什么资源数一多就崩？因为这类 CLI 的实现通常是「按 GVK 枚举 → 逐个拉取 → 逐个校验」的朴素串行循环。单个资源耗时只有几百毫秒，看起来无感；但 3000 个资源乘以每次调用里的两处 200ms 固定开销，就把总时长推到了分钟级。性能问题往往不是「某一步很慢」，而是「固定开销被重复了 3000 次」。

### 分析与解决方案

我识别出三个主要的瓶颈：

1. **顺序加载资源**：CLI 会为所有需要从集群拉取的资源生成一个 `gvkMap`。每个 GVK 都用 dynamic client 串行拉取，在大型集群上导致执行时间显著增加。
2. **重复拉取 namespace**：策略应用逻辑会重复地从集群动态拉取 namespace 资源，每次 API 调用额外增加 200+ ms 开销。
3. **急切的 RestMapper 发现**：策略处理逻辑为每个资源都重建一次 RestMapper，触发 `GetAPIGroupResource` 方法，每次发现过程又额外增加 200+ ms 开销。

在集群中有 3000+ 资源时，这些瓶颈叠加起来就是约 15 分钟的开销。

针对识别出的每个瓶颈，我设计了如下解法：

1. **并发资源加载器**：我加入了带 worker pool 的并发资源加载策略。每个 worker 从 `gvkMap` 中取出 GVK，用 dynamic client 并行加载资源。并发度（worker 数）和单次 API 调用拉取的资源数可分别通过 `--concurrent` 与 `--batch-size` 标志配置。我还加入了 `--show-performance` 标志来暴露性能指标。
2. **namespace 缓存**：我加入了一个 namespace 缓存来存储 namespace 资源，避免在对每个已获取资源执行策略时重复调用 API。
3. **延迟 RestMapper 发现**：我加入了一个延迟 RestMapper，采用懒加载的方式，只在真正需要时才去发现集群中的资源。

下图对比了优化前后的执行路径：

{{< figure src="/images/posts/cncf/1369-optimizing-kyverno-cli-performance-my-lfx-mentorship-journey/01-before-after.svg"
    caption="优化前：每个 GVK 串行拉取、每个资源重取 namespace、每个资源重建 RestMapper，三处固定开销被乘以资源数量。优化后：worker pool 并发拉取 GVK，namespace 走本地缓存，RestMapper 只在首次需要时发现一次。" >}}

### 结果与影响

借助并发资源加载器、namespace 缓存和延迟 RestMapper 这些策略：

- **执行时间下降**：我把 Kyverno apply 命令在 3000+ 资源上执行策略时的 15 分钟耗时压缩到 1–2 秒，大集群上的命令执行时间改善了 99%。
- **并发资源加载器效率**：在 3000+ 资源的场景下，并发资源加载器的加载效率比顺序加载器高出最多 80%。
- **用户体验提升**：这些改进让用户可以在大型集群上更快、更顺畅地完成资源策略校验。
- **可配置的性能调优**：`--show-performance` 标志让用户可以针对生产级集群设置最优的 worker 数与 batch size，细调策略校验的性能。

### 反思与关键收获

这段导师计划经历改变了我对开源和贡献的看法。友好的 Kyverno 社区成员，以及每周会议上导师给出的积极反馈，为我营造了一个支持性的学习环境。这段经历让我理解到，开源不只是提交和 PR，更是培育协作、分享想法。带着从 LFX 导师计划学到的一切，我在九月结业，目前仍在为 Kyverno 社区做贡献。

### 参考资料

- Kyverno CLI 文档：关于 Kyverno CLI 及其用例的说明 —— [Kyverno CLI](https://kyverno.io/docs/kyverno-cli)。
- Kyverno Slack 与社区会议：加入 Kyverno Slack 社区和每周社区会议，分享你的故事与贡献 —— [Kyverno Slack](https://slack.k8s.io/#kyverno)、[社区会议](https://kyverno.io/community/#community-meeting)
- CNCF Slack：如果你有兴趣为 CNCF 项目做贡献或加入社区，可以加入 CNCF Slack —— CNCF Slack
- 导师计划项目：了解 Kyverno 及其他开源项目的导师计划 —— [Mentorships](https://mentorship.lfx.linuxfoundation.org/#projects_all)

我的 PR：导师计划期间的贡献 —— [PR1](https://github.com/kyverno/kyverno/pull/13560)、[PR2](https://github.com/kyverno/kyverno/pull/13550)

---

## 总结

- **性能排查看「重复次数」而非「单步耗时」**：200ms 的 namespace 拉取本身不是问题，被重复 3000 次才是问题；先统计哪些固定开销被乘上了资源数量，优化目标自然浮出来。
- **并发只解决第一类瓶颈**：worker pool 把「N 次串行」变成「N/并发度 次并行」，但 namespace 重复拉取和 RestMapper 重建属于「同一份数据被反复计算」，必须靠缓存和懒加载，并发反而会放大浪费。
- **默认值要保守，调优要可观测**：`--concurrent` 与 `--batch-size` 不设死，配合 `--show-performance` 暴露指标，才能让用户按自己集群的 API server 承载能力调参。
- **CLI 的体验直接影响策略落地的意愿**：15 分钟的校验没人会在 CI 里跑，1–2 秒才可能进流水线——性能在这里不是优化项，而是可用性的前提。
- 对想参与开源的人：LFX Mentorship 的路径是「先贡献几周 → 熟悉代码库与社区 → 再申请」，KDP 这类设计提案是让导师认可你想法的关键载体。
