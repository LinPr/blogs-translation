# 更快、更协作的数据探索：Grafana Cloud 中的 saved queries 介绍

> 原文标题：Faster, more collaborative data exploration: Introducing saved queries in Grafana Cloud
> 原文链接：https://grafana.com/blog/faster-more-collaborative-data-exploration-introducing-saved-queries-in-grafana-cloud/
> 发布日期：2025-10-28

---


## 核心要点

- rate(http_requests_total[5m]) 用于请求速率
- Private：这是默认设置，意味着这条查询只对你自己可见
- 在许多组织里，查询知识集中在早期采用者或管理员身上
- 性能团队也可以整理一份「已批准查询」清单，标准化跨团队的延迟、可用性或资源使用率计算方式，减少定义不一致的情况
- 在 Grafana 里，annotations 是一种在你的可视化里标出特定事件（包括部署、特性发布、事件的起止时间）的方式

## 导读

**写查询是 Grafana 最强大的特性之一**，但它也可能是最耗时的特性之一。无论你是在探索 logs 还是构建新的 dashboard，你常常会发现自己和团队一遍又一遍地重写同样的查询。（全文分 3 个小节展开。）

---

这就是我们推出 [saved queries](https://grafana.com/whats-new/2025-09-05-save--reuse--and-share-queries-in-dashboards-and-explore/?pg=blog&plcmt=body-txt) 的原因：这个特性让你团队里的每个人都能轻松保存、分享、复用查询，不必每次都从零开始。它帮新成员更快上手，也让整个组织受益于一致的、精心写就的、体现共享最佳实践的查询。

继续读下去，了解如何在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中开始使用 saved queries，并看下面视频里的功能演示。

（视频：https://www.youtube.com/watch?v=YzrgoFAxK_g）

## 我们为什么要做 saved queries

对于成长中的工程团队来说，可扩展性是成功的关键。在使用 Grafana Cloud 时，metric 标准化与可复用的查询组件这类实践，对团队高效扩展其可观测性策略起着至关重要的作用。

通过与用户交流，我们注意到他们如何在可观测性工作流的不同阶段共享知识——从构建 dashboard，到创建[告警规则](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/?pg=blog&plcmt=body-txt)，再到排查问题。一个共同的主题浮现出来：用户想要一种更简单的方式，在 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 里直接复用查询，而不必重写一遍或者去翻找正确的 dashboard。Explore 往往是用户调查 logs 或 metrics 的自然入口，所以这份摩擦拖慢了他们的速度。

另一个反复出现的挑战是让新成员上手 Grafana Cloud。在许多组织里，查询知识集中在早期采用者或管理员身上。有些团队尝试手工维护可复用查询的集合来弥合这个差距，但这种方式无法规模化。

我们构建 saved queries 来满足这些需求，帮团队无缝地捕获、分享和复用知识，从而更快、更大规模地从 Grafana Cloud 获得价值。下面细看其中一些关键收益与用例。

### 标准化可观测性方法论

团队常常依赖众所周知的框架，比如 **[RED](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=blog&plcmt=body-txt#red-method)**[（Rate、Errors、Duration）](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=blog&plcmt=body-txt#red-method)或 **[USE](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=blog&plcmt=body-txt#use-method)**[（Utilization、Saturation、Errors）](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=blog&plcmt=body-txt#use-method)来监控系统健康。有了 saved queries，你可以在所有 dashboard 和告警里锁定这些关键 metric 的一致定义。

例如，你可以为所有服务保存一套一致的 RED 查询，比如：

- `rate(http_requests_total[5m])` 用于请求速率
- `rate(http_requests_errors_total[5m])` 用于错误率
- `histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))` 用于延迟

依赖 USE 方法论的基础设施团队，可以为节点或容器 metric 保存基线查询，以便进行更一致的资源分析。

### 更快地构建 dashboard

传统上，构建一个 Grafana dashboard 通常意味着为每个 panel 写一条新查询。现在有了 saved queries，你可以从一个可复用查询的库里取出查询，快速填满 panel，于是你把更多时间花在可视化数据上、更少时间花在写代码上。

例如，团队可以为请求吞吐量、错误计数或缓存命中率这类 metric 创建一个「基线查询库」。创建 dashboard 时，用户直接从这些可信查询里挑就行。性能团队也可以整理一份「已批准查询」清单，标准化跨团队的延迟、可用性或资源使用率计算方式，减少定义不一致的情况。

### 改善上手指引与知识分享

不是每个人都是查询语言专家。例如，在 Explore 里写 Grafana Loki 查询的团队，常常不得不写复杂的 [LogQL](https://grafana.com/docs/loki/latest/query/?pg=blog&plcmt=body-txt) 表达式，涉及 label、正则过滤和 rate 函数。

有了 saved queries，熟练用户可以把他们充分验证过的 LogQL 查询保存下来，比如「每个服务的错误率」或「慢请求日志」，其他人无需深入学 LogQL 就能复用。

这种知识分享也能让排障工作流受益。当事件发生时，响应者可以简单地打开 Explore，复用过往调查留下的 saved queries，从而加快响应速度。

### 管理 annotations

在 Grafana 里，[annotations](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=faster-more-collaborative-data-exploration-introducing-saved-queries-in-grafana-cloud&plcmt=in-text) 是一种在你的可视化里标出特定事件（包括部署、特性发布、事件的起止时间）的方式。有了 saved queries，annotations 变得更容易管理和复用。

团队不必在每个 dashboard 上手工重建 annotation 查询，而可以保存一条查询——比如一条 Loki LogQL 表达式 `{app="frontend", message=~"Deployment.*completed"}` 用来标记部署，或者一条从 metrics 里取事件时间戳的 PromQL 查询——然后在各个 dashboard 上复用它。这保证了部署、故障、配置变更等事件覆盖层的一致性，同时简化了非专家的配置工作、降低了维护开销。

### 减少代价高昂的错误

意外写出一条昂贵的或低效的查询，会拖慢系统并影响成本。saved queries 让查询语言专家能提供可信、优化过的查询，供其他人安全复用。这降低了风险，也帮团队在 dashboard 与 Explore 会话之间保持一致的查询性能。

下图示意 saved queries 如何把「个人知识」变成「团队资产」：

```
   之前：知识散落在个人手里                       之后：查询作为团队资产

   ┌──────────┐    ┌──────────┐              ┌───────────────────────────┐
   │ Alice    │    │ Bob      │              │  Saved queries 库          │
   │ 记得     │    │ 又重写了  │              │                           │
   │ 那条查询 │    │ 一遍      │              │  [RED] 请求速率            │
   └────┬─────┘    └────┬─────┘              │  [RED] 错误率              │
        │               │                    │  [RED] p95 延迟            │
        ▼               ▼                    │  [Loki] 各服务错误率        │
   Dashboard A     Dashboard B               │  [Anno] 部署标记            │
   （口径可能不同）  （口径可能不同）            │  tags: red, prod, approved │
                                             └─────────────┬─────────────┘
                                                           │
                                    ┌──────────────────────┼──────────────────┐
                                    ▼                      ▼                  ▼
                              Dashboard A            Dashboard B        Explore
                              （口径一致）            （口径一致）      （排障时直接取用）
```

**核心变化**：**不是"少写几次查询"，而是**查询的定义有了唯一来源**。**以前 Alice 和 Bob 各写一版，两者的 `rate` 窗口不同、过滤条件不同，于是两个 dashboard 上的"错误率"其实不是同一个东西**——**这类不一致在事后复盘时极难发现**。

## 开始使用 saved queries

使用 saved queries 特性主要有两种方式：保存一条查询，或使用一条已保存的查询。

### 如何保存查询

当你在查询编辑器里创建了一条想保存的查询时，点击 **Save query**。

![Grafana Cloud 界面截图，展示查询编辑器与一条查询……](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x616%2Fb9b2f417a4%2Fsave-query-button.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

这会打开 saved queries 抽屉，你可以在其中为查询输入标题、可选描述和 tags。

![「Saved queries」抽屉截图，展示查询设置，含标题、描述与 tags 字段……](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1153x924%2F4405b4add8%2Fsaved-queries-title-description-and-tags.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

tags 与详细描述有助于按对你组织有意义的主题给查询分组。这让其他人能通过一个可搜索的列表轻松找到与自己相关的查询。

你还可以为查询选择两种可见性：

- **Private**：这是默认设置，意味着这条查询只对你自己可见。
- **Shared**：当你想让组织内其他用户也能看到这条查询时使用。

### 如何使用已保存的查询

要访问队友保存的其他查询，在查询编辑器里点击 **+ Add from saved queries**。

![「Saved queries」抽屉截图，展示搜索与过滤选项、tags……](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1146x929%2Ff97feb9b2a%2Fsaved-queries-filter-by-tags.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

这同样会打开 saved queries 抽屉，你可以在其中按数据源、作者或 tags 搜索与过滤查询。

注意，当你把一条已保存查询加到 panel 或 Explore 里时，查询内容是被**复制**进去的；如果这条查询的作者后来做了修改，你需要重新添加一次。

你也可以创建一个「你最常回看的查询」清单，在 **Favorites** 标签页里快速找到它们。

## 收尾

saved queries 今天以 **public preview** 形式向所有 Grafana Cloud 用户提供，也可以通过 `queryLibrary` 特性开关在 Grafana Enterprise 中启用。想了解更多关于如何保存、分享和管理查询的信息，请看我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt#saved-queries)。

往前看，我们正在探索让 saved queries 更强大的方式，包括更好地支持参数化查询、支持告警规则，以及按引用（by reference）存储查询的能力——这样一次修改就能自动更新所有使用它的 dashboard。

同时，我们很想听听你在开始使用 saved queries 后的想法。请填写 saved queries 抽屉里的反馈表，分享你喜欢什么、我们可以改进什么。你的反馈会帮助塑造这个特性的未来！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

**Tags**：[Grafana Cloud](https://grafana.com/tags/grafana-cloud?pg=faster-more-collaborative-data-exploration-introducing-saved-queries-in-grafana-cloud) · [Dashboard](https://grafana.com/tags/dashboard?pg=faster-more-collaborative-data-exploration-introducing-saved-queries-in-grafana-cloud)

> 💡 **译注**：**文章里那个看似不起眼的细节——「加进来的是**副本**，作者改了要重新添加」——其实是这个特性最重要的设计约束，也是它和"引用式复用"的根本区别，值得说清楚**。**当前实现是**拷贝语义（copy by value）**：**你点 `+ Add from saved queries` 时，查询文本被塞进 panel 的 JSON 里，之后就和库里的那条脱钩了**。**这个选择的**好处**是**简单且可预测**——**库里那条被删了、被改了、作者离职了，你的 dashboard 都不会挂**；**而且 panel 的历史版本、导出 JSON、迁移到别的实例，行为都一致**。**代价是**一致性要靠人维护**：**如果团队发现那条 p95 计算有个 bug（比如忘了 `by (le)`），修好库里那条之后，所有已经拷贝过的 panel 仍然是错的**——**而没有人会知道它们错了**。**文章最后说"正在探索按引用存储（store queries by reference），这样一次修改自动更新所有使用它的 dashboard"，指的正是把语义从 copy 改成 reference**。**但这里有个真实的两难，值得提前想清楚**：**引用语义解决了"改一处生效全部"，但引入了"改一处炸掉全部"的风险**——**如果某人改了共享库里的核心查询，可能在几十个 dashboard 上同时引起变化，而其中某些 dashboard 的 owner 根本不知道**。**这正是为什么成熟版本控制系统（以及 Terraform 这类 IaC 工具）都会配 `plan` / `diff` 和评审流程**。**所以合理的预期是**：**引用式查询上线时，几乎必然会配套"哪些 dashboard 受影响"的预览，以及某种形式的锁（**比如标记某个 dashboard 为"锁定此查询版本"**）**。**对现在就要用的团队，一个务实建议**：**把 `Shared` 库当成"模板库"而不是"唯一真相源"，并且**在查询描述里写清版本或日期**（**比如 `p95 latency v2 (2025-10, 加 by(le))`**）——**这样后续排查"为什么两个 dashboard 数不一样"时，至少有线索**。

> 💡 **译注**：**「减少代价高昂的错误」这一节说的问题，在 Loki 场景下比在 Prometheus 场景下严重一个数量级，值得解释为什么**。**Prometheus 的查询开销主要取决于**时间范围和序列数量**——**一条写错的 PromQL 通常是"算了太多序列"或"时间范围太大"，开销是**可预测的、线性放大的**。**而 LogQL 的查询开销取决于**扫描的日志字节数**——**因为 Loki 只索引 label，正文是现场扫描的**。**这带来一个危险的特性**：**一个语法完全正确、看起来人畜无害的 LogQL 查询，可能是灾难性的**。**举个具体例子**：**`{namespace="prod"} |~ "error"` 和 `{namespace="prod", app="payment"} |~ "error"`**——**前者会扫描 prod 下所有应用的**全部日志行**，可能是后者的 100 倍**。**如果这条查询被放进一个每 5 分钟运行的告警规则里，它不只是慢，而是在**持续烧掉 fair use 额度**（**见 1856 篇：每月免费查询量是摄入量的 100 倍**）。**这正是 saved queries 在日志场景价值更高的原因**：**它让"那个知道怎么写才便宜的人"只写一次，其他人复制就行**——**而不是让 20 个人各自摸索、其中 5 个人写出全表扫描**。**一个实操建议**：**把"已批准查询"的 tag 和"性能"绑在一起**，**在共享库的查询描述里写明它的典型扫描量**（**比如 `约 200MB/次 @ 6h 范围`**）——**这让复用者能自己判断这条查询能不能放进高频告警里**。**这个习惯比任何文档都有效，因为它把成本信息放在了决策发生的地方**。

> 💡 **译注**：**「私有 vs 共享」这个默认值是 Private，看起来是个小设计，实际上反映了 SaaS 产品里一个反复权衡的问题，值得点一下**。**默认 Private 的**好处**：**避免意外泄露**（**查询里可能含内部主机名、客户 ID、甚至是凭据片段**），**也避免"库被垃圾查询淹没"**（**如果默认共享，每个人保存的临时调试查询都会出现在所有人的搜索里**）。**代价是**发现性差**——**新用户打开抽屉看到的是一片空白，得先自己存几条**。**这个设计通常配一个"引导"机制来弥补**，**Grafana 的做法是**Favorites**——**但更有意思的是文章里提到的那些用例（RED/USE 基线库、已批准查询）本质上都需要**管理员预先填充**。**换句话说**：**saved queries 的价值在上线那一刻是零，必须有人先投入**——**这和一个组织里"平台团队建设内部查询库"的职责是同一件事**。**对正在推广这套机制的团队，一个具体建议**：**在推出 saved queries 的同时，安排一个人（通常是 SRE 或平台工程师）花一天时间，把现有 dashboard 里最常用的 20–30 条查询抽出来，加上 tags 和描述，设为 Shared**。**这一天的投入决定了这个特性是"又一个没人用的按钮"还是"团队真正的知识库"**。**顺带说，tags 的设计也很关键**：**文章举的例子是 `red`、`prod`、`approved` 这类**语义标签**，而不是**按 dashboard 名分组**——**这是对的**，**因为一个查询会被多个 dashboard 用到，按用途打标签才能被搜到**。

---

## 总结

**关键结论**

- rate(http_requests_total[5m]) 用于请求速率
- Private：这是默认设置，意味着这条查询只对你自己可见
- 在许多组织里，查询知识集中在早期采用者或管理员身上

**行文脉络**

- 我们为什么要做 saved queries
- 开始使用 saved queries
- 收尾

*（本段由正文结构与核心要点自动整理。）*
