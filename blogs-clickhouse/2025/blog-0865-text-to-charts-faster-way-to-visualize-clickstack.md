# 从文字到图表：用 ClickStack 更快地做可视化

> 原文标题：From text to charts: a faster way to visualize with ClickStack
> 原文链接：https://clickhouse.com/blog/text-to-charts-faster-way-to-visualize-clickstack
> 发布日期：2025-10-22
> 原文作者：ClickStack Team

---

## 核心要点

- ClickStack 新增 **text-to-chart** 功能：直接输入一句自然语言描述，就能生成日志、链路追踪或指标的可视化图表，不需要点菜单、不需要选下拉框。
- 实现路径是**文本提示 → LLM 转成查询 → 自动构建对应图表**，目标是把「有想法」到「看到结果」压缩到几秒。
- 开启方式极简：设置环境变量 `ANTHROPIC_API_KEY` 即可，目前**只支持 Anthropic**，后续会支持 OpenAI 等其他 LLM 提供方。
- 最快的试用方式是本地 Docker 镜像 `docker.hyperdx.io/hyperdx/hyperdx-local`，用 `-e` 传 key；该镜像**关闭了认证、仅供试验，不能用于生产**。
- 想直接看效果可以连 [公开演示环境](https://play-clickstack.clickhouse.com/)，在 **Chart Explorer** 顶部的 **AI Assistant** 里输入提示词即可。

## 导读

这是一则产品功能发布说明，讲的是 ClickStack（ClickHouse 的开源可观测性栈）新增的自然语言生成图表能力。它的价值判断很清晰：自然语言生成图表这类能力先在商业智能工具里出现，现在在可观测性场景里同样成立——排查日志、链路、指标时，能立刻把猜测变成图，异常就更容易被看见。文章给出了完整的落地路径（一个环境变量、一个 Docker 命令、一个演示环境），也明确交代了当前边界：依赖 Anthropic 账号、本地镜像无认证所以不能上生产。对已经在用 ClickStack 的团队，读完可以直接开箱验证；对还在选型的团队，这篇更多是说明「LLM 被放在哪一层」——它不替代查询引擎，只负责把意图翻译成查询。

---

![clickstack-text-to-chart.png](https://clickhouse.com/uploads/clickstack_text_to_chart_1ec8213e10.png)

ClickStack 新的 text-to-chart 功能让分析可观测性数据变得前所未有地简单。不管你处理的是日志还是链路追踪，ClickStack 都让你**只要描述出想要的图**就能创建它。没有菜单，没有下拉框——输入你想看什么，就立刻得到可视化，从而加速你走向根因分析的路径。

过去一年里，大语言模型开始进入可观测性工具，帮助用户跑得更快、少花时间在重复劳动上。现在，我们通过 ClickStack 把同样的便利带到了数据可视化上。

[ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview) 是一个高性能的可观测性栈，目标是让人人都能用上 ClickStack。它把 ClickHouse 的力量、速度与灵活性带给了日志、指标与链路追踪——全部打包在一个任何人都能使用的开源产品里。这个新功能延续了同一使命，让 ClickStack 更易用。

![simple_text_to_chart.gif](https://clickhouse.com/uploads/simple_text_to_chart_49ec63e8ed.gif)

## 你描述图表，我们来构建

想看过去 24 小时按服务划分的错误率？直接打出来就行。需要按 endpoint 拆解的延迟？描述它，图就出现了。

ClickStack 接收你的文本提示，用 LLM 把它转换成查询，再自动构建出对应的可视化。它很快、很直观，设计目标就是让你在几秒内从想法走到洞察。

这类自然语言生成图表的能力最早出现在商业智能工具里，而现在它在可观测性场景中被证明同样有用。当你探索日志、链路追踪或指标时，能瞬间把模式可视化出来，会大大降低发现异常、理解系统真实状况的难度。

> 💡 **译注**：这类功能真正的技术分歧点在「LLM 输出什么」。如果让模型直接吐出一张图的规格（坐标轴、数据点），那它必须连数据一起算对，几乎不可能；ClickStack 选择让模型只负责生成查询、把执行交回 ClickHouse，于是「算得对不对」和「图长什么样」被彻底解耦——模型错了顶多是查错了列，而不会凭空编造出趋势。这也解释了为什么它对 prompt 的要求偏向「说清指标与维度」：模型的任务是补全 `WHERE`/`GROUP BY`/时间窗，而不是理解你的业务语义。理解了这一层，你在提示词里写清服务名、endpoint 名、时间范围，命中率会明显高于只写一句「帮我看看有没有问题」。

> **开始使用 ClickStack**
>
> 想探索世界上最快的、可扩展性最好的开源可观测性栈吗？几秒钟就能在本地跑起来。
>
> [Start exploring](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## 试一试

开启 text-to-chart 只需要一个 Anthropic API key。设置好环境变量 `ANTHROPIC_API_KEY`，ClickStack 就会启用该功能。

最快上手并试验这个功能的方式，是用我们的[本地专用 Docker 镜像](https://clickhouse.com/docs/use-cases/observability/clickstack/deployment/hyperdx-only)，通过 `-e` 参数传入 key。

```bash
docker run -p 8080:8080 docker.hyperdx.io/hyperdx/hyperdx-local -e ANTHROPIC_API_KEY='<YOUR KEY>'
```

请注意，这个 Docker 镜像是为了快速试验，不是给生产用的。本地镜像里认证是关闭的，这让它非常适合测试新功能，但不适合真实运行环境。

要做功能测试，可以连接我们的[公开演示环境](https://play-clickstack.clickhouse.com/)。在本地 localhost:8080 启动 HyperDX，点击 `Connect to Demo Server`，你就能自动获得来自我们 OTel 演示环境的日志、链路追踪与指标的实时流。

![hyperdx_demo.png](https://clickhouse.com/uploads/hyperdx_demo_f562ea040d.png)

连上之后，进入 **Chart Explorer**。在顶部你会看到 **AI Assistant**，它随时准备帮你描述并即时生成图表。选一个数据源，试几条提示词，看看从文字到可视化能有多快。

在下面的例子里，我们只凭几句简单的文字提示，就为日志和链路追踪生成了图表。

![text_to_chart.gif](https://clickhouse.com/uploads/text_to_chart_6b73d46e08.gif)

## 接下来

目前该功能依赖用户拥有 Anthropic 账号。这个功能未来的迭代会支持其他 LLM 提供方，包括 OpenAI。

这也是我们正在构建的若干个 AI 功能之一，目的是让 ClickStack 更直观、更高产。我们才刚开始，后面还有很多东西会让探索可观测性数据变得更快、更强大。

## 总结

- **它解决的是「从意图到图表」这一段摩擦**：选数据源、挑聚合、配时间窗这些点击动作被一句话取代，而底下的查询引擎仍然是 ClickHouse，能力边界没有变。
- **LLM 的位置在「翻译层」**：负责把自然语言转成查询，不参与存储与计算，所以生成的图准不准，取决于提示是否明确指定了指标、维度、时间范围和服务/endpoint 名称。
- **启用只有一步**：设置 `ANTHROPIC_API_KEY` 即可；当前只支持 Anthropic，OpenAI 等其他提供方在路线图上。
- **两个环境要分清**：本地 Docker 镜像（`hyperdx-local`）关闭认证，只用于快速试验；真实环境请走正常部署，演示数据则连 [play-clickstack.clickhouse.com](https://play-clickstack.clickhouse.com/)。
- **入口是 Chart Explorer 里的 AI Assistant**：选好数据源再输入提示词，日志与链路追踪都能这样出图。
