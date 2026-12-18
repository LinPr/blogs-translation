# Grafana JSON API：如何在 Grafana Cloud 中导入第三方数据源

> 原文标题：Grafana JSON API: How to import third-party data sources in Grafana Cloud
> 原文链接：https://grafana.com/blog/grafana-json-api-how-to-import-third-party-data-sources-in-grafana-cloud/
> 发布日期：2023-08-31

---


## 核心要点

- 选好 API 后，你会被带到查询编辑器，默认可视化类型设为 Table
- 你有没有想过试试 Grafana Cloud，但手头没有任何可监控的数据？
- 用 Grafana JSON API 插件，你可以查询公开可用的 JSON 端点
- JSON API 是开始使用 Grafana Cloud 的绝佳方式
- 在此基础上，如果我们想更进一步，可以再加一个查询来处理定量数据，并用更丰富的可视化类型——它们支持 Number 这类字段类型

## 导读

你有没有想过试试 Grafana Cloud，但手头没有任何可监控的数据？别担心！用 [Grafana JSON API 插件](https://grafana.com/grafana/plugins/marcusolsson-json-datasource/?pg=grafana-json-api-how-to-import-third-party-data-sources-in-grafana-cloud&plcmt=in-text)，你可以查询公开可用的 JSON 端点。（全文分 2 个小节展开。）

---

JSON API 是开始使用 Grafana Cloud 的绝佳方式。你可以快速看到数据跑起来的样子，而且用 JSON API 可以构建、分析、监控的东西实在太多。它非常适合探索性数据分析，因为你可以在无代码环境里可视化数据、创建可视化面板。此外，如果你有一个 `/health` 端点，你可以直接打过去，立刻得到服务是健康还是宕机的反馈。用 Grafana JSON API，可能性是无限的。

我们最近确实看到很多人对使用 JSON API 插件感兴趣，因为它让你能可视化任何返回 JSON 的 URL 里的数据，比如 REST API 或静态文件服务器。有了这种灵活性，你可以从任意数量的数据源里取数。所以我们来玩一下，从一个遥远的星系拉点数据。本教程会演示如何查询一个公开可用的 [Star Wars API](https://swapi.dev/api/planets/?format=json)，并用取到的数据做一个仪表盘。

## 开始使用 Grafana JSON API 的 5 个步骤

你可以在几分钟内用 Grafana JSON API 插件搭好一个仪表盘。按以下步骤操作，就能开始探索数据、熟悉 Grafana UI。

### 1. 找到 JSON API 卡片

登录你的 Grafana Cloud 账号，导航到 **Connections** 面板。搜索 **JSON API**，点击对应卡片。（如果你之前没用过 Grafana Cloud，可以[今天就注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！）

### 2. 创建你的数据源

进入 JSON API 数据源页面后，你会看到一个安装按钮，它会带你到[插件首页](https://grafana.com/grafana/plugins/marcusolsson-json-datasource/?pg=grafana-json-api-how-to-import-third-party-data-sources-in-grafana-cloud&plcmt=in-text)。在那里点击 **get plugin**，选择你的 stack，安装插件。安装好 JSON API 数据源后，点击 **Create a JSON API data source**。

### 3. 构建你的仪表盘

在配置页填入你想查询的 URL。你可以用任何不需要认证的公开 URL。本例中我们[使用 Star Wars API](https://swapi.dev/api/planets/?format=json)。点击 **Save & test**。然后你会看到一个成功消息，带有链接可以让你在仪表盘里可视化这个数据源。点击 **Building a dashboard** 继续。

### 4. 添加可视化

在仪表盘创建页面，选择 **Add visualization**，选择你的 "Star Wars" 数据源。

Star Wars API 给我们一个包含星球大战宇宙中所有行星的 JSON 数据源，其中有温度、行星名、自转周期等信息。我们选它做示例，是因为它满足我们对公开 API 的要求。它也有很多定量数据，可以展示某种数值型数据——而且说真的，谁不想知道哪个虚构的星球自转周期最长呢？（剧透：是 Kamino。）

选好 API 后，你会被带到查询编辑器，默认可视化类型设为 **Table**。下一步我们就能把数据列成表。

### 5. 添加你的查询

数据源选好后，我们就能加查询了。用 [JSONPath 查询语言](https://grafana.github.io/grafana-json-datasource/jsonpath)查询 API 里的 `name`。如果写 `$..name`，这个查询会以表格可视化返回星球大战各行星的名字。拆解一下：`..`（点点）语法让我们能深入 JSON 的两层嵌套。

> 提示：如果你在查询里看到报错，确认大小写是否正确。查询是大小写敏感的，并且查询开头和结尾不应有空格。

在此基础上，如果我们想更进一步，可以再加一个查询来处理定量数据，并用更丰富的可视化类型——它们支持 Number 这类字段类型。举个例子，我们来看 `rotation_period`。这是感受「在 Grafana 里可视化数据有多容易」的好方法。

要查看自转周期，我们点击 **Alias** 字段右侧的 **+** 图标，输入 `$..rotation_period`。在屏幕右上角，你就能看到表格可视化。如果点击下拉并选择 **bar chart**，你就能以图表形式看到自转周期，图表标签里是行星名。

点击屏幕右上角的 **Save** 保存你的可视化。现在你可以查看仪表盘了！

保存后，你会被重定向到仪表盘页面。

## 下一步

恭喜，你现在有了第一个用 JSON API 做的仪表盘！如果你想用给定的数据集继续这个实验，下一个挑战是：把 `$..population` 以 Number 类型加进你选的某个可视化面板，并把行星的气候 `$..climate` 以 String 类型加进你选的某个可视化，看看气候是否与人口规模直接相关！

> 💡 **译注**：这篇教程看起来只是「点五下鼠标」，但它实际上演示了一个很容易被低估的机制：**Grafana 的数据模型不是 JSON，而是「数据帧（DataFrame）」**。JSON API 插件做的事，是把任意形状的 JSON 翻译成 Grafana 认识的列式结构。理解这层翻译，才知道 `$..name` 这种写法在做什么、以及什么时候它会失效。
>
> ```
>   任意 JSON（Star Wars API 返回）
>
>   {
>     "count": 60,
>     "results": [
>       { "name": "Tatooine", "rotation_period": "23", "climate": "arid" },
>       { "name": "Kamino",   "rotation_period": "27", "climate": "temperate" },
>       ...
>     ]
>   }
>              │
>              │  ① root_selector（根选择器）：先定位到数组
>              │     $            ← 整个响应
>              │     $.results     ← 只取 results 这一层
>              ▼
>   ② fields（字段映射）：每条记录里挑哪些键，各是什么类型
>
>      name            → String
>      rotation_period → Number   ← 注意 API 返回的是字符串 "23"
>      climate         → String
>              │
>              ▼
>   Grafana DataFrame（列式，一张表）
>
>   ┌──────────┬─────────────────┬────────────┐
>   │ name     │ rotation_period │ climate    │
>   │ (string) │ (number)        │ (string)   │
>   ├──────────┼─────────────────┼────────────┤
>   │ Tatooine │              23 │ arid       │
>   │ Kamino   │              27 │ temperate  │
>   └──────────┴─────────────────┴────────────┘
>              │
>              ▼
>   ③ 面板：Table / Bar chart / Stat / Time series……
> ```
>
> 这里有一个关键点：`$..name` 用的是 **递归下降**（`..` 表示「任意层级」），所以它能把 `results[*].name` 一次性全捞出来，**不需要知道 `results` 这一层的名字**。这在探索阶段非常好用——你不用先读懂 API 文档就能取到字段。但它的代价是：
>
> | 写法 | 优点 | 风险 |
> |------|------|------|
> | `$..name`（递归下降） | 不用懂结构，探索快 | JSON 里任意层级有同名键都会被捞进来；层级变了结果也跟着变 |
> | `$.results[*].name`（显式路径） | 结果确定，结构变了会直接报错 | 需要先看文档 |
>
> 所以教程里用 `$..` 是合适的（读者还不知道响应长什么样），但**一旦要长期运行，就该换成显式路径**——因为「悄悄多出一列」比「明确报错」更难排查。
>
> 第二个关键点，也是这套方案最容易被撞上的墙：**Grafana 的大多数面板是「时间序列面板」，它们要求每一行有一个时间戳字段**。而 Star Wars API 的数据没有时间维度。这就是为什么教程里所有图都停在 **Table** 和 **Bar chart**——它们是「按序号/分类画」的，不需要时间轴。如果你真的想画折线图，就必须在数据里造出时间字段（或者用 `time` 类型字段)，否则时间序列面板会报 "Data is missing a time field"。
>
> 这也解释了为什么文章中提到的 `/health` 端点场景值得单独拿出来说：健康检查天然有时间维度（每次探测一个时间点 + 一个状态值），所以你只要给每行补一个「当前时间」和「状态数值」，就能直接做成一条可用性时间线。**同一个插件，做「无时间的静态数据」和做「有时间戳的监控数据」，走的是完全不同的两条路。**

---

## 总结

**关键结论**

- 选好 API 后，你会被带到查询编辑器，默认可视化类型设为 Table
- 你有没有想过试试 Grafana Cloud，但手头没有任何可监控的数据？
- 用 Grafana JSON API 插件，你可以查询公开可用的 JSON 端点

**行文脉络**

- 开始使用 Grafana JSON API 的 5 个步骤
- 下一步

*（本段由正文结构与核心要点自动整理。）*
