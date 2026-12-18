# Grafana Labs 的生成式 AI：新进展、下一步，以及我们对开源社区的愿景

> 原文标题：Generative AI at Grafana Labs: what’s new, what’s next, and our vision for the open source community
> 原文链接：https://grafana.com/blog/generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community/
> 发布日期：2023-08-29

---


## 核心要点

- Grafana Incident auto-summary 也标志着 Grafana Incident 中新的 OpenAI 集成所使能的首个特性
- 视化与流程提供动力，而这正是大帐篷、开源方式能比私有内部开发做得好得多的地方
- 赋能工程师，既包括 Grafana Labs 内部的，也包括我们全球社区里的
- 覆盖风险，因为安全与长期价值胜过炫目的演示
- 可以想见，生成式 AI 在 Grafana Labs 一直是个巨大的话题

## 导读

可以想见，生成式 AI 在 Grafana Labs 一直是个巨大的话题。我们对其潜在作用感到兴奋——它有望弥合人与我们每天面对的超人规模可观测性数据之间的鸿沟。（全文分 3 个小节展开。）

---

我们也一直在讨论开源在其中扮演什么位置——尤其如果[那位 Google 研究员是对的](https://www.semianalysis.com/p/google-we-have-no-moat-and-neither)、OSS 将在竞争中胜过 OpenAI 及其伙伴的话。我们能扮演什么角色，把社区一起带上来？

我们已经在推进几个显而易见的想法（比如查询助手），也慢慢浮现出许多不那么显而易见的想法。在 Grafana Labs 的 AI/机器学习（AI/ML）团队，我们不可能全部探索，所以一直聚焦于两个优先级：

- **赋能工程师**，既包括 Grafana Labs 内部的，也包括我们全球社区里的
- **覆盖风险**，因为安全与长期价值胜过炫目的演示

下面重点介绍我们已发布的、基于大语言模型（LLM）技术的首批 Grafana 特性；同时，秉承 Grafana Labs [公开透明地分享](https://grafana.com/blog/2020/12/09/the-7-cultural-values-that-drive-grafana-labs/?pg=blog&plcmt=body-txt)这一核心文化价值观，我们也会介绍我们的长期思路。

## 用 Grafana Incident auto-summary 简化事故响应

对on-call 工程师来说，收尾一次事故既是一种解脱，也是一项成就。太好了，服务又稳定了！但待办清单上还有另一个紧急问题……等等，还要写"文书"？！事后复盘很重要，而它依赖好的记录。但写总结既乏味又耗时，这恰恰是你刚扑灭一场火之后最不想做的事。

今天我们推出 Grafana Incident auto-summary，它一键就能生成一份有用的概要，抓住事故时间线中的关键细节。我们从 6 月起就在内部使用 auto-summary，从今天起你也可以用了，Grafana Cloud 的任何套餐都行，包括我们慷慨的永久免费套餐。（还没有 Grafana Cloud 账号？[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）

Grafana Incident auto-summary 也标志着 Grafana Incident 中新的 [OpenAI 集成](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/configure/integrations/configure-open-ai/?pg=blog&plcmt=body-txt)所使能的首个特性。只需带上你自己的 [OpenAI API key](http://platform.openai.com) 即可开始。

### Grafana Incident auto-summary 如何工作

auto-summary 最初是我们的 LLM 实验之一：我们把 LLM 应用到不同的用户问题上，并构建衡量我们能解决得多好的方式。为了把人工投入保持得低，我们同时使用语言指标与自动评估：我们用 GPT 把生成的总结与我们内部事故的人工撰写报告做比较。这帮助我们快速迭代，改进提示质量、修正边界情况。（举个例子？坚持使用[无责表述](https://grafana.com/blog/2022/03/04/turn-mistakes-into-wins-how-our-no-blame-culture-works-at-grafana-labs/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text)。我们曾发现一份生成的总结里包含"有罪的团队受到了训斥"这样的话，它其实是基于时间线里一句在上下文中说得通的玩笑式评论，但放进总结就不合适了。）

我们将在后续博客中分享更多关于评估框架的内容。我们也计划把为社区打造的这套工具与数据集发布出来，让大家能在真正有用的特性上继续迭代。

这只是个开始。这是 Grafana Cloud 中上线的第一个 AI 特性，而我们以 LLM 为中心的工作大多聚焦于使能开源的 LLM 特性。

## 以大帐篷、开源的方式构建强大的生成式 AI 特性

开源不只是 Grafana 起源故事里的一个细节。它已经[融入我们今天运作的方式](https://grafana.com/blog/2022/12/28/grafana-labs-open-source-projects-2022/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text)，而 Grafana 的领导层非常希望我们为社区在各处都使能生成式 AI 特性。我们想为你在 Grafana 中构建的广大数据源、可视化与流程提供动力，而这正是大帐篷、开源方式能比私有内部开发做得好得多的地方。

已经有一个开源、由 LLM 驱动的 Grafana 特性问世了：Partner Data Source 团队把基础 OpenAI 支持合入了 [Azure Data Explorer 数据源](https://grafana.com/grafana/plugins/grafana-azure-data-explorer-datasource/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text)，于是你可以描述你需要的 KQL 查询并得到建议。想了解更多，请看 [GitHub 上的 Azure Data Explorer 数据源](https://github.com/grafana/azure-data-explorer-datasource/pull/577)以及[我们近期的博客](https://grafana.com/blog/2023/07/25/lessons-learned-from-integrating-openai-into-a-grafana-data-source/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text)。

不过那还是个孤立的特性。我们的目标是让任何插件（或 Grafana 核心产品）都能轻松加入 LLM 驱动的特性，而不必强迫用户逐一启用和配置。为做到这一点，我们在核心 Grafana 中构建架构支持，让你能在一处配置与管理你的 LLM 集成。

最领先的一组特性围绕 PromQL 查询编辑器展开，它将帮助你自然地从问题走到查询，并解释你不太熟悉的查询。我们会把这些完全开源，因为目标不只是做一个更好的 PromQL 编辑器，而是要在许多数据源中使能查询构建器与解释器——包括不由我们直接开发的那些。

> 💡 **译注**：这篇博客里真正有分量的，是那个不显眼的选择：**把 «LLM 集成的配置点» 放进核心 Grafana，而不是放进每个功能里**。这看起来是个工程细节，实际上是决定「大帐篷」能不能装下 AI 的关键结构决策。
>
> ```
>   方案一：每个功能各自集成（插件式重复）
>
>   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
>   │ PromQL 助手  │  │ ADX 生成器   │  │ 插件 C 的助手│
>   │              │  │              │  │              │
>   │ 自己的 key   │  │ 自己的 key   │  │ 自己的 key   │
>   │ 自己的模型   │  │ 自己的模型   │  │ 自己的模型   │
>   │ 自己的审计   │  │ 自己的审计   │  │ 自己的审计   │
>   └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
>          │                 │                 │
>          └────────┬────────┴────────┬────────┘
>                   ▼                 ▼
>             用户要配 N 次      数据出网 N 条路径
>             合规审查 N 次      成本归属说不清
>
>
>   方案二：核心统一配置（本文的做法）
>
>   ┌────────────────────────────────────────────────┐
>   │  Grafana 核心                                   │
>   │  ┌──────────────────────────────────────────┐  │
>   │  │ LLM 集成层：provider / key / 模型 / 开关  │  │ ← 只配一次
>   │  │            审计日志 / 用量 / 限流         │  │
>   │  └────────────────┬─────────────────────────┘  │
>   └───────────────────┼────────────────────────────┘
>                       │ 统一接口
>          ┌────────────┼────────────┐
>          ▼            ▼            ▼
>     PromQL 助手   ADX 生成器   第三方插件
>     （开源）      （开源）     （社区自己写）
> ```
>
> 这个选择带来四个连带好处，每一个都对应「大帐篷」的一个痛点：
>
> | 问题 | 核心统一配置如何解决 |
> |------|-------------------|
> | 用户要配 N 次 | 一次配置，所有功能共享 |
> | 数据出网路径不清（合规） | 只有一个出口，可审计、可关闭 |
> | 谁来付 token 费用 | 用量可集中统计与限额 |
> | 第三方插件要自己重造轮子 | 调核心接口即可，不必各自接 LLM |
>
> 而「把 PromQL 助手完全开源」这一步，和上面的架构决策是配套的：如果配置层在核心、而功能层只有自家产品能用，那大帐篷就只是个入口。开源功能层，等于告诉社区「你可以照着做一个 LogQL 助手、TraceQL 助手、SQL 助手」，而不必从零开始对接模型。
>
> 另一个值得单独拎出来的细节是**评估方法**。他们用 GPT 去对比「生成的总结」与「人工撰写的事后复盘」，这在工程上很实用（人工评估太贵，无法支撑快速迭代），但它有一个隐含的前提条件：**你必须有大量人工撰写的高质量参照物**。Grafana 有内部事故复盘的历史数据，所以这条路走得通；没有这个语料的团队照搬这套方法，会得到一个「用模型评估模型」的空转循环。
>
> 文中那个「有罪的团队受到了训斥」的例子，正好点出了这类自动评估的盲区：**语言指标（流畅度、覆盖率、相似度）无法度量「语气与组织文化是否一致」**。这类问题只能靠人工抽查发现，然后写回提示词（比如显式要求无责表述）。所以现实的评估体系通常是两层：自动指标负责「快」，人工抽查负责「准」，而人工发现的问题会被固化成规则回到第一层。

## 加入 Grafana Labs 的 AI 对话

我们很期待听到你对生成式 AI 的反馈与想法！

如果你很想给自己的 OSS 插件加入 LLM 驱动的特性，请保持关注！我们很快会在博客上分享更多内容。

你可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text) 中试用 Grafana Incident auto-summary，包括我们的永久免费套餐。（[今天就注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）只需添加 [OpenAI 集成](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/configure/integrations/configure-open-ai/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text) 即可启用——你需要填入 OpenAI API key 的详细信息——并[告诉我们你的看法](https://github.com/grafana/incident-community/discussions)。

你在用 [Azure Data Explorer](https://grafana.com/grafana/plugins/grafana-azure-data-explorer-datasource/?pg=blog&plcmt=body-txt) 新的查询生成器吗？[开一个 GitHub 讨论帖](https://github.com/grafana/azure-data-explorer-datasource/discussions/new/choose)，分享你的想法与反馈。

一如既往，欢迎在我们的 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text)与[社区论坛](https://community.grafana.com/?pg=generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community&plcmt=in-text)中交流。

*如果你还没有在用 Grafana Cloud——上手可观测性最简单的方式——* *[现在注册，获取 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，包含不限量的指标、日志、追踪与用户，长期保留，以及对所有 Enterprise 插件的访问。*

---

## 总结

**关键结论**

- Grafana Incident auto-summary 也标志着 Grafana Incident 中新的 OpenAI 集成所使能的首个特性
- 视化与流程提供动力，而这正是大帐篷、开源方式能比私有内部开发做得好得多的地方
- 赋能工程师，既包括 Grafana Labs 内部的，也包括我们全球社区里的

**行文脉络**

- 用 Grafana Incident auto-summary 简化事故响应
- 以大帐篷、开源的方式构建强大的生成式 AI 特性
- 加入 Grafana Labs 的 AI 对话

*（本段由正文结构与核心要点自动整理。）*
