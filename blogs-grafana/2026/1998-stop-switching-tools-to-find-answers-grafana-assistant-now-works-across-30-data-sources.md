# 别再为了找答案来回切工具：Grafana Assistant 现在支持 30+ 数据源

> 原文标题：Stop switching tools to find answers: Grafana Assistant now works across 30+ data sources
> 原文链接：https://grafana.com/blog/stop-switching-tools-to-find-answers-grafana-assistant-now-works-across-30-data-sources/
> 发布日期：2026-07-14

---


## 核心要点

- 你不必迁移数据，也不必统一到单一厂商
- 结果是：本来被设计用来降低"多工具来回切换"认知负担的 AI，反而给本已碎片化的 stack 又添了一个孤岛
- 当你作为值班工程师、而某个东西坏了的时候，你很快就会发现自己深陷在一连串你并不常用的工具里——切换标签页、复制查询结果、手工拼凑出一幅"发生了什么以及为什么"的图景
- 人们越来越多地借助 AI 来绕开这件事，但结果往往参差不齐
- 举例来说，如今许多可观测性、数据仓库或项目管理工具都自带强大的 AI assistant，可以帮你更快得到答案

## 导读

当你作为值班工程师、而某个东西坏了的时候，你很快就会发现自己深陷在一连串你并不常用的工具里——切换标签页、复制查询结果、手工拼凑出一幅"发生了什么以及为什么"的图景。（全文分 1 个小节展开。）

---

人们越来越多地借助 AI 来绕开这件事，但结果往往参差不齐。

举例来说，如今许多可观测性、数据仓库或项目管理工具都自带强大的 AI assistant，可以帮你更快得到答案。但这些 assistant 只能看到它们被构建于其上的那份数据。或者，你可以通过 MCP 或内置集成来扩展这些 AI，但这些连接不会自己配置、也不会自己维护。

结果是：本来被设计用来降低"多工具来回切换"认知负担的 AI，反而给本已碎片化的 stack 又添了一个孤岛。

我们认为有更好的办法。

在 Grafana Labs，我们一直秉持"big tent"（大帐篷）理念。你不必迁移数据，也不必统一到单一厂商。Grafana 连接你的团队本来就信任的工具与数据源，并把一切汇聚呈现。现在，我们把同样的承诺延伸到了 AI 上——通过 [Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=stop-switching-tools-to-find-answers-grafana-assistant-now-works-across-30-data-sources&plcmt=in-text)。

## 把 Assistant 扩展到 30+ 数据源

要得到一个答案，通常意味着打开好几个工具、自己把故事拼起来。Assistant 把这一步压缩成一步：问它一个问题，它就会在你已经在用的所有东西里搜索答案，而不是由你来做搜索。

Assistant 构建在 Grafana 原生的数据源架构之上。它不要求你把数据带给它，而是它来到你的数据面前。它目前[支持 30 多个数据源](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/guides/querying/?pg=stop-switching-tools-to-find-answers-grafana-assistant-now-works-across-30-data-sources&plcmt=in-text#supported-data-sources)，所以如果你的团队已经在 Grafana 中查询这些源（无论是通过 [Grafana Cloud](https://grafana.com/products/cloud?pg=stop-switching-tools-to-find-answers-grafana-assistant-now-works-across-30-data-sources&plcmt=in-text) 还是 [Grafana 13](https://grafana.com/blog/grafana-13-release-all-the-latest-features/?pg=stop-switching-tools-to-find-answers-grafana-assistant-now-works-across-30-data-sources&plcmt=in-text)），Assistant 现在也能在它们之上推理、查询与可视化。

### 你已经在跑的可观测性平台

下图示意"把数据带到 AI"与"让 AI 来到数据面前"两种思路的差别：

```
   ❌ 常见做法：每个工具一个 AI
   ┌────────────┐  ┌────────────┐  ┌────────────┐
   │ 工具 A     │  │ 工具 B     │  │ 工具 C     │
   │  └ AI（只看│  │  └ AI（只看│  │  └ AI（只看│
   │     A 的数据）│ │     B 的数据）│ │    C 的数据）│
   └────────────┘  └────────────┘  └────────────┘
        → 又多了 3 个孤岛；跨工具问题还得人来拼

   ❌ 另一种做法：靠 MCP/集成把 AI 接遍全栈
        AI ──MCP──▶ 工具 A
           └─MCP──▶ 工具 B   ← 连接要自己配、自己维护
           └─MCP──▶ 工具 C

   ✅ Grafana Assistant：AI 来到数据面前
   ┌──────────────────────────────────────────────────┐
   │  Grafana Assistant                               │
   │     │ 复用 Grafana 原生数据源架构                │
   │     ▼                                            │
   │  Grafana 数据源层（30+ 个，已配好、已维护）      │
   │   ┌────────┬────────┬────────┬────────┐          │
   │   │ 可观测 │ 数仓   │ 项目   │ 其它   │          │
   │   │ 平台   │        │ 管理   │        │          │
   │   └────────┴────────┴────────┴────────┘          │
   │   一次提问 → 跨源检索 → 推理/查询/可视化         │
   └──────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇的论证结构值得单独说一下，因为它戳中了当前 AI 工具的一个真实反模式：**"降低认知负担"的工具反而增加了认知负担**。文中描述得很准确——每个工具自带一个 AI，而每个 AI 只能看到自己脚下的那份数据，于是跨工具的关联问题（"这次延迟上升是不是因为上周那个数据仓库任务的变更？"）还是得人来拼，而你手里现在多了三个只能各说各话的 AI。另一条路是 MCP/集成，但它的问题是"这些连接不会自己配置、也不会自己维护"——这句话说得很轻，实际成本很重：每个连接都涉及凭据、权限、schema 变更、版本升级。Grafana Assistant 的答案之所以更省事，是因为它**站在了已有的数据源层上**：你已经为了做 dashboard 配好了这些数据源、也一直在维护它们，Assistant 只是复用这层连接，于是"AI 接入"的边际成本接近于零。这也解释了 "it comes to your data, instead of asking you to bring your data to it" 这句的实质——不是修辞，而是架构选择：不做数据搬运/索引复制，直接走查询层。判断价值的标准也很直接：如果你团队已经在 Grafana 里查这些源，那么这条能力是**现成可用的**，不需要额外工作。

---

## 总结

**关键结论**

- 你不必迁移数据，也不必统一到单一厂商
- 结果是：本来被设计用来降低"多工具来回切换"认知负担的 AI，反而给本已碎片化的 stack 又添了一个孤岛
- 当你作为值班工程师、而某个东西坏了的时候，你很快就会发现自己深陷在一连串你并不常用的工具里——切换标签页、复制查询结果、手工拼凑出一幅"发生了什么以及为什么"的图景

**行文脉络**

- 把 Assistant 扩展到 30+ 数据源

*（本段由正文结构与核心要点自动整理。）*
