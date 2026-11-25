# GitOpsCon Europe 2023 回顾，以及接下来的 GitOpsCon

> 原文标题：GitOpsCon Europe 2023 and beyond!
> 原文链接：https://www.cncf.io/blog/2024/01/19/gitopscon-europe-2023-and-beyond/
> 发布日期：2024-01-19

---

## 核心要点

- GitOpsCon Europe 2023 于 12 月 5–6 日线上举行，拆成两个半天、多条 track，覆盖从入门到熟练用户的全部层级。
- 用户侧分享来自 Deutsche Telekom、Bank Hapoalim、Orange、FOND OF GmbH 等行业，厂商侧有 Weaveworks、Codefresh、Akuity、AWS、Red Hat。
- 开场主题演讲由 Weaveworks CEO Alexis Richardson 讲「六年之后，GitOps 是不是变无聊了」，主线是 GitOps 如何成为 Kubernetes 的运维模型。
- Flamingo（Flux + Argo CD）把两套生态拼在一起，提供 Helm 支持、GUI 与按需的 Terraform 基础设施支持。
- Akuity 的 Christian Hernandez 提出「Rendered Manifests」模式：把 Kustomize / Helm 的渲染责任从 GitOps 控制器搬到 CI。
- GitOpsCon North America 2024 定于 4 月 15 日在西雅图举行，与 Open Source Summit 同址，CFP 截止 2 月 4 日。

## 导读

这是一份 GitOpsCon Europe 2023 的会后综述：两天、多条 track 的议程被压缩成几场「值得单独说」的分享。作者关注的重点不是工具清单，而是 GitOps 这套实践在各行业落地时暴露的真实断点——遗留系统怎么接进来、两套控制器生态怎么共存、渲染该放在流水线的哪一段。对已经在用 Argo CD 或 Flux 的人，文末那个「Rendered Manifests」模式最值得带走：它把漂移检测从运行时提前到了 CI。

---

GitOpsCon Europe 2023 于 12 月 5 日和 6 日以线上形式举行。它拆成多条 track，分布在两个半天里。演讲覆盖了所有用户层级，所以无论你刚开始 GitOps 之旅，还是已经在用 GitOps 实践，都有能提供有价值信息的场次。

从 GitOps 如何起作用、系统在哪里崩掉的故事，到终端用户谈 GitOps 落地、用户如何说服更大的组织采纳 GitOps、操作指南等等——每个人都能找到东西。

我们听到了来自许多不同行业的分享，包括 Deutsche Telekom、Bank Hapoalim、Orange 和 FOND OF GmbH。同时，多家厂商，如 Weaveworks、Codefresh、Akuity、AWS 和 Red Hat，也分享了他们帮助客户实施 GitOps 的故事。

## 值得一看的演讲

这是一届很棒的 GitOpsCon，有大量优质内容和讨论！不过，两天的议程里总有几场格外突出。

### 主题演讲：六年之后，GitOps 是不是变无聊了？

Weaveworks CEO Alexis Richardson 的开幕主题演讲至少可以说是非常有意思。Alexis 带我们回顾了 GitOps 从何而来、它如何成为 Kubernetes 的运维模型，并提出「GitOps 是不是变无聊了」这个问题。

> 💡 **译注**：这里的「boring」（无聊）在技术语境里是褒义——指技术已经稳定到不需要再被讨论、可以像水电一样被默认使用。Alexis 的真问题其实是：GitOps 已经从「新范式」退化为「默认做法」，那么下一个范式在哪里？

### Deutsche Telekom 用 GitOps 把遗留系统迁向云原生

Deutsche Telekom 5G 云原生核心团队负责人 Michal Sewera 分享了 GitOps 如何帮助 Deutsche Telekom 弥合遗留应用与云原生应用之间的鸿沟。Michal 给出了三段式迁移旅程中值得考虑的 3 条关键经验。

## 两个 GitOps 巨头，一个强大方案：Flamingo（Flux + Argo）

Weaveworks 的 Priyanka Ravi 与 Microsoft 的 Joaquin Rodriguez 演示了 Flux 与 Argo CD 组合起来是什么样子。这个方案叫 Flamingo。借助 Flamingo，用户可以兼得两者之长：一流的 Helm 支持、易用的 GUI，以及在需要时对 Terraform 基础设施的支持。

## GitOps 的艺术：Rendered Manifests

第二天，来自 Akuity 的 Christian Hernandez 描述了一种新模式：把 Kustomize 或 Helm 的渲染责任从 GitOps 控制器里拿走，放进 CI 流水线。做法是在 CI 流水线中把部署清单渲染出来，这样在 CI 阶段就能看到可能的漂移。

{{< figure src="/images/posts/cncf/677-gitopscon-europe-2023-and-beyond/01-rendered-manifests.svg"
    caption="Rendered Manifests 模式：渲染发生在 CI 而不是控制器里，渲染产物本身进入 Git，漂移在合并前即可用 diff 发现。" >}}

控制器侧渲染与 CI 侧渲染的差别，本质是把「不确定」提前暴露：前者要等集群里的对象与仓库内容对账时才知道渲染结果，后者在 PR 里就能看到最终 YAML 的差异。

## GitOpsCon North America 2024

GitOps 工作组很自豪地宣布，GitOpsCon North America 将于 2024 年 4 月 15 日在华盛顿州西雅图举行！本次活动与 Open Source Summit 同址举办，所以在你过完 GitOps 的瘾之后，剩下的整周还有更多开源演讲和活动。[CFP 开放至 2 月 4 日（周日）](https://sessionize.com/GitOpsCon-North-America-2024/)，欢迎来分享你用 GitOps 做的所有酷东西，也别忘了 2024 年 4 月 15 日在西雅图见！

---

## 总结

- **规模**：两个半天、多条 track 的线上会议，参与者横跨终端用户与厂商两类视角，说明 GitOps 已经进入「有分工的成熟期」。
- **用户侧最有价值的是失败叙事**：Deutsche Telekom 的遗留系统迁移、以及「系统在哪里崩掉」的场次，比工具演示更能说明边界条件。
- **Flamingo 的意义**：Flux 与 Argo CD 不再被当成二选一，组合方案承认了两套生态各有所长（Helm 渲染、GUI、Terraform）。
- **Rendered Manifests 是可立即采用的模式**：把 Kustomize / Helm 渲染放到 CI，代价是仓库里多一份渲染产物，收益是漂移在 merge 前可见、控制器不再承担模板职责。
- **后续动作**：北美场 2024 年 4 月 15 日西雅图，CFP 2 月 4 日截止。
