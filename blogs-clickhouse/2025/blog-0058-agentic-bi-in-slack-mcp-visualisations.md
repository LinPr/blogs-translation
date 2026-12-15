# Slack 里的 Agentic BI：MCP 驱动的分析与可视化

> 原文标题：Agentic BI in Slack: MCP-powered analytics and visualisations
> 原文链接：https://clickhouse.com/blog/agentic-bi-in-slack-mcp-visualisations
> 发布日期：2025-08-26
> 原文作者：Al Brown

---

## 核心要点

- 这是「在 Slack 里用 ClickHouse + MCP 做 chat-native BI」系列的第二篇，在上篇纯文本/表格回答的基础上加了**出图能力**，代码量约 **50 行**。
- 实现路径只有三步：system prompt 要求 LLM 在用户要图时额外产出一份 **Vega-Lite** spec（JSON）→ Python 侧用 **vega-altair / vl-convert** 把 spec 渲染成 PNG → 用 `files_upload_v2` 把图片贴回 Slack 线程。
- 不需要独立的可视化服务或渲染集群：LLM 直接产出声明式的图表 JSON，渲染在 bot 进程内完成，这是方案能压到 50 行的根本原因。
- 每轮回答最终在 Slack 里落成**一条消息、三个产物**：文字摘要 → 图表图片 → 最终 SQL，让结论和可追溯性同时到位。
- 作者对边界的定调很清楚：**不是替代 BI，而是给它定尺寸**——看板留给经过策展的 KPI，对话式 BI 承接那 80% 随手探索的需求。
- 明确的三个局限：做不了复杂统计可视化、上千点的数据不适合塞进上下文、每次请求都要重新查询和渲染，高频指标还是看板更划算。

## 导读

上一篇文章证明了「在 Slack 里问 ClickHouse」是可行的，但只能回一张表或一段摘要，读起来仍然要脑补。这一篇补上最后一块体验拼图：让 agent 顺手把图也画出来，直接贴进对话。整条链路是「LLM 出 Vega-Lite spec → 本地渲染 PNG → 上传到线程」，作者强调这套东西一个下午就能 fork 下来改。读完之后你能判断的不仅是怎么做，更是**什么时候不该用**——文中那张经典 BI 与 chat-native BI 的对照表，把两侧的适用边界划得很利落。

---

> 传统 BI 假定看板就是终点。但大多数时候，终点其实是一次对话。[本文延续「在 Slack 内用 ClickHouse + MCP 构建 **chat-native BI 层**」这个系列](https://clickhouse.com/blog/agentic-analytics-slack-clickhouse-mcp)：
>
> * 在 Slack 线程里通过 MCP 查询 ClickHouse，回答分析类问题。
> * **生成可视化**并把图加进 Slack 线程。
> * 用 MCP 工具把查询执行、语义上下文和护栏尽量推到靠近数据的地方。
> * 足够简单，一个下午就能 fork 下来跑通并改造成你自己的技术栈。

看板有一笔隐性税负：有问题的人和 BI 团队之间的交接、想自助时学一门新 BI 工具的成本、安全访问的授予与管理，以及在你只想快速确认一下时不得不退回写 SQL。chat-native 的 BI 层把这笔税负压掉了：

* **用自然语言提问。**「最近 90 天各渠道的注册趋势怎么样？」
* **让 AI 干重活。**agent 通过 MCP 工具生成 SQL，你不需要自己学语法。
* **在数据所在的地方执行。**查询直接在 ClickHouse 里跑——没有 ETL 跳转，只有快。
* **看到答案，也看到路径。**你同时拿到一张可视化和那条精确的 SQL，所以如果这次分析有价值，之后随时可以把它变成 KPI 或看板。

我们不是要取代 BI，而是给它**定尺寸**。看板继续承载经过策展的 KPI；对话承接那流动的、探索性的 80%。

## 相比上一篇文章新增了什么

[在 Slack BI agent 的第一个版本里，agent 用一张表或一段简短文字摘要来回答](https://clickhouse.com/blog/agentic-analytics-slack-clickhouse-mcp)。这一次我们加了**可视化能力**：

1. LLM 生成一份 **vega-lite** 可视化 spec（JSON）
2. Python 机器人用 **vega-altair** 从 spec 渲染出图表，把图片附到 Slack 消息上

这么小的一个增量，整体手感完全变了——线程变成了轻量的、*可分享的*迷你报告。

{{< figure src="/images/posts/clickhouse/blog-0058-agentic-bi-in-slack-mcp-visualisations/01-flow.svg" caption="出图链路：LLM 只产出声明式的 Vega-Lite spec，真正的像素渲染由 bot 进程内的 vl-convert 完成，因此不需要独立的可视化服务。" >}}

## 一个直白的方案

我们花了大约 [50 行代码](https://github.com/ClickHouse/examples/pull/311/files#diff-c2732de3eb904c5f74440667747fb319d949309b4966924ecc6a345fcf2471ec) 加上可视化。思路很简单：

1. system prompt 指示 LLM：如果用户要求可视化，就产出一份兼容 vega-lite 的 spec
2. 如果 LLM 输出里含有 spec，就用 vega-altair 创建可视化
3. 把图表渲染成 PNG，并把图片上传到 Slack 线程

现在 system prompt 长这样：

````none
Available capabilities:
1) ClickHouse tools to explore databases, tables, and execute SQL queries
2) Chart generation by providing Vega-Lite specifications

When users ask for data analysis with visualizations:
1. First query the database using available tools
2. If a visualization would be helpful, create a Vega-Lite chart specification
3. Format your Vega-Lite spec as JSON within ```json blocks
4. Choose appropriate chart types: bar charts for categories, line charts for time series, scatter for correlations, pie for proportions

Example Vega-Lite specification format:
```json
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "title": "Chart Title",
  "data": {"values": [{"category": "A", "value": 100}, {"category": "B", "value": 200}]},
  "mark": "bar",
  "encoding": {
    "x": {"field": "category", "type": "nominal"},
    "y": {"field": "value", "type": "quantitative"}
  }
}
```
````

而把返回的 spec 变成可视化的代码是：

```py
async def render_and_upload_chart(client, channel, thread_ts, vega_lite_spec, title="Chart"):
    """Render Vega-Lite spec to PNG and upload to Slack"""
    try:
        # Parse the Vega-Lite specification
        if isinstance(vega_lite_spec, str):
            spec = json.loads(vega_lite_spec)
        else:
            spec = vega_lite_spec

        # Render to PNG using vl-convert
        png_data = vlc.vegalite_to_png(spec)

        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
            tmp_file.write(png_data)
            tmp_file.flush()

            # Upload file to Slack
            response = await client.files_upload_v2(
                channel=channel,
                file=tmp_file.name,
                title=title,
                thread_ts=thread_ts
            )

        # Clean up temp file
        os.unlink(tmp_file.name)
        return response

    except Exception as e:
        logging.error(f"Error rendering and uploading chart: {e}")
        return None
```

没有可视化服务器，没有复杂的渲染管线。只是利用 LLM 对数据和对 Vega-Lite 两方面的理解，按需生成合适的图表。

> 💡 **译注**：这条路之所以能压到 50 行，是因为 Vega-Lite 是**声明式**的——它描述「横轴是什么、纵轴是什么、用什么 mark」，而不描述怎么画。渲染器（vl-convert）负责把声明翻译成像素，所以模型只需要产出 JSON，不需要写绘图代码。换成 matplotlib 之类的命令式方案，模型就得生成代码、还要处理数据注入与转义，出错面会大一个量级。

## 实际用起来是什么样

一次典型交互：

**用户**：

「PyPI 上下载量最高的 10 个 Python 包是哪些？画个图」

**机器人**：

「**关键发现：**

PyPI 上下载量最高的 10 个 Python 包是：1. **boto3** - 431 亿次下载（AWS SDK）

2. **urllib3** - 256 亿次下载（HTTP 客户端库）

3. **botocore** - 238 亿次下载（AWS 核心库）

4. **requests** - 217 亿次下载（HTTP 库）

5. **setuptools** - 205 亿次下载（打包工具）

6. **certifi** - 196 亿次下载（SSL 证书）

7. **idna** - 191 亿次下载（域名处理）

8. **python-dateutil** - 172 亿次下载（日期时间工具）

9. **typing-extensions** - 168 亿次下载（类型提示回移植）

10. **s3transfer** - 167 亿次下载（AWS S3 传输工具）」

![tmpd4gjyf5h.png](https://clickhouse.com/uploads/tmpd4gjyf5h_453fbee1c5.png)

图表就地出现在 Slack 线程里。没有新标签页，没有上下文切换。可视化和解读就在问题被提出的地方。

![mcp_slackbot_image_generation.gif](https://clickhouse.com/uploads/mcp_slackbot_image_generation_e60f7dae94.gif)

## 画图的 prompt 策略

用户提问时，我们喂给模型的是：

* [预设的 system prompt](https://github.com/sdairs/examples/blob/b1116b92788f5f5f17ecd03046392ee70d390aab/ai/mcp/slackbot/main.py#L53)
* 用户那句自然语言问题

system prompt 里包含 LLM 应该怎么表现、应该产出什么的指令，包括：

* 要求包含**最终 SQL** 和结果行的**预览**
* 一份**风格指南**（比如：时间序列优先用折线，离散类别用柱状）

上面那段对话对应的 vega spec 大致是这样：

```
{
  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
  "title": {
    "text": "Top 10 Most Downloaded Python Packages on PyPI",
    "fontSize": 16,
    "fontWeight": "bold"
  },
  "data": {
    "values": [
      {
        "package": "boto3",
        "downloads": 43084499578,
        "downloads_formatted": "43.1B"
      },
      {
        "package": "urllib3",
        "downloads": 25600943735,
        "downloads_formatted": "25.6B"
      },
...
    ]
  },
  "mark": {
    "type": "bar",
    "color": "#1f77b4",
    "tooltip": true
  },
  "encoding": {
    "y": {
      "field": "package",
      "type": "nominal",
      "sort": "-x",
      "axis": {
        "title": "Package Name",
        "labelFontSize": 11
      }
    },
    "x": {
      "field": "downloads",
      "type": "quantitative",
      "axis": {
        "title": "Total Downloads",
        "format": ".2s"
      }
    },
  },
  ...
  "width": 500,
  "height": 300
}
```

LLM 在生成 Vega-Lite spec 这件事上表现相当好。它们能：

* 把图表类型和数据形态对上（时间序列 → 折线，类别 → 柱状）
* 给出合理的刻度和格式化
* 加上一些贴心的小处理，比如标签旋转、坐标轴格式化

## 那些真正影响体验的 Slack UX 细节

设计 Slack 侧体验时，正是这些细节决定了它是一个噱头，还是团队真的会用的工具。agent 被组织成让每个回答都像一份完整的迷你报告：

* **一条消息，三个产物**：摘要 → 图表图片 → SQL 代码块。
* **线程原生**：追问会继承上下文（同一张表、同样的过滤条件、同样的时间窗口），除非用户另说。
* **多入口**：你可以在公开线程里 @ 机器人对话，也可以在私聊里处理敏感分析。

## 为什么 ClickHouse 很适合当 chat BI 的大脑

在幕后，性能和灵活性都很重要。ClickHouse 为这类 chat-native 分析提供了一层天然的底座：

* **大规模下的速度**：列式引擎加向量化执行，让 agent 感觉是即时的。
* **SQL 优先**：容易追踪、容易评审、容易缓存。
* **时间序列原生**：物化视图加聚合，让「什么变了」变成一行 SQL。

## 为什么 MCP 是那层胶水

最后，是 MCP 这一层让 agent 保持健壮、可移植、可信任。它定义了模型能做什么、以及怎么做：

* **明确的能力边界**。工具精确地暴露模型可以做的事。
* **可移植性**。同一份 agent 代码可以放在 Slack、Web UI 或任何其他界面后面，而不用换掉数据大脑。
* **可扩展性**。你可以再加更多 MCP server，让 agent 对接其他数据源或工具。

## 与传统 BI 相比

| 关注点 | 传统 BI | Chat-Native BI（本文方案） |
| ----- | ----- | ----- |
| 策展型 KPI | 优秀 | 尚可（交给看板） |
| 探索式问答 | 较慢（要新建图表块） | 即时（在线程里问） |
| 复用 | 看板 | 线程历史 + 重新 prompt |
| 可解释性 | 参差不齐 | SQL 和 spec 都贴出来 |
| 简单性 | 要么学做图，要么懂 SQL | 只需要自然语言对话 |

**结论**：不是二选一。高管汇报用看板；探索循环用对话。

## 取舍

实事求是地说说它做不了什么：

**复杂可视化**：你不会得到可交互的 3D 散点图或复杂的统计可视化。而 Slack 里绝大多数临时问题也不需要它们。

**嘈杂的可视化**：LLM 是在拼一份 JSON spec 来生成可视化的，也就是说要画的数据正在被加载进它的上下文窗口。几千上万个点就没法实际画了。

**像素级的精致设计**：图表干净、能用，但不会符合你的品牌规范，也拿不到设计奖。对内部分析来说这没什么。

**缓存**：每次请求都会生成新的查询和新的可视化。ClickHouse 会帮你做查询和结果缓存，但如果是高频访问的指标，传统看板可能更高效。

## 更大的图景

这不是要取代所有 BI 工具。看板，特别是运维监控和高管汇报用的看板，承担着重要的职责。但大量分析工作是探索性的、对话性的——它发生在 Slack 线程里、发生在站会上、发生在排查问题的时候。

对这类场景来说，能在对话发生的地方按需生成可视化，就把摩擦去掉了。这不革命，只是实用。

## 自己动手试

[代码在 GitHub 上](https://github.com/ClickHouse/examples/tree/main/ai/mcp/slackbot)。用你自己的 ClickHouse 实例（或者我们的公共 playground），几分钟就能跑起来：

1. clone 仓库
2. 配置你的 Slack 机器人和 API key
3. 运行机器人：`uv run main.py`

从简单的问题开始，然后迭代。你可能会惊讶于不离开 Slack 能覆盖多少分析场景。

如果你也在试类似的想法，或者对这个方案怎么改进有看法，欢迎到我们的 [community Slack](https://clickhouse.com/slack) 或 [GitHub](https://github.com/ClickHouse/examples) 找我们。

---

## 总结

- **增量成本极低，体验增量很大**。50 行代码换来的是线程从「一段文字」变成「一份可转发的迷你报告」，这是投入产出比最高的那部分改造。
- **声明式图表格式是能压到 50 行的前提**。LLM 会写 Vega-Lite JSON，这一点已经足够可靠；换成命令式绘图库，代码量和失败面都会陡然上升。
- **把 SQL 和 spec 一并贴出来是刻意的设计**。它让「看图」和「验证图」在同一屏完成，这也是 chat-native BI 能取的信任基础——读者不必盲信。
- **上下文窗口就是这套方案的天花板**。数据要先进模型上下文才能变成 spec，所以点数一多就不可行；超过这个量级就该走看板或预聚合。
- **高频指标不该走这条路**。每次请求都重新查询重新渲染，和看板的一次计算多次复用正好相反，两者是分工而非替代。
- 一句话概括：把「看图」这一步也挪进对话，chat BI 才算闭环；但它的主场是探索，不是汇报。
