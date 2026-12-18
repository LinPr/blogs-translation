# 用 AI 把任意 JSON API 在几分钟内变成仪表盘：Infinity 数据源插件 + Grafana Assistant

> 原文标题：Use AI to turn any JSON API into a dashboard in minutes with the Infinity data source plugin and Grafana Assistant
> 原文链接：https://grafana.com/blog/use-ai-to-turn-any-json-api-into-a-dashboard-in-minutes-with-the-infinity-data-source-and-grafana-assistant/
> 发布日期：2026-02-19

---


## 核心要点

- 2. 让 Assistant 查询你提供的 URL
- 4. 决定你要答案还是仪表盘，然后告诉 Assistant
- 1. 找一个返回 JSON 数据的 API
- 3. 描述你的需求，Assistant 会为你解析并变换数据
- 你提供的上下文越多，结果就越接近你所想

## 导读

互联网上充满了有趣的数据，正等着被可视化和查询。借助 Grafana Cloud 的最新更新，你可以在几分钟内就开始动手。（全文分 2 个小节展开。）

---

通过公开 API，你可以获取全球地震活动、天气预报、音乐目录以及数百万其它数据集的信息。此外还有大量数据藏在公司 API、合作伙伴服务和内部平台之中，支撑着日常的产品与运营。

到目前为止，要把这些数据可视化，意味着要在 API 文档里翻找、弄清数据变换、然后从零搭建仪表盘——但现在不必了。

借助 **[Infinity data source](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=use-ai-to-turn-any-json-api-into-a-dashboard-in-minutes-with-the-infinity-data-source-and-grafana-assistant&plcmt=in-text)** 插件，你可以直接从 Grafana 查询任意 JSON API。而当它与 Grafana Cloud 里的 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=blog&plcmt=body-txt) 搭配时，你可以从"一个 URL"走到"答案"，甚至走到"一个仪表盘"，只需几分钟！

本文将简要演示上手有多容易，然后给出若干示例展示能做到什么。

## 工作原理

工作流很简单：

1. **找一个返回 JSON 数据的 API**

2. **让 Assistant 查询**你提供的 URL。（你可以通过 Grafana Cloud UI 右上角的 pulsar 图标访问 Assistant。）

3. **描述你的需求**，Assistant 会为你解析并变换数据。

4. **决定你要答案还是仪表盘**，然后告诉 Assistant。它会直接回答，或者创建诸如 table、time series、stat panel 或任何其它 [Grafana 可视化](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)。

与 Assistant 一起做仪表盘时，你想描述得多细都可以。如果你心里已有具体构想，就说明你期望的数据形态以及想用哪些可视化——比如关键数字用 stat、趋势用 time series、地理空间数据用地图。你提供的上下文越多，结果就越接近你所想。

如果有哪里看起来不对，直接说出来。要求换个可视化、要求新的变换，或者指出哪里感觉不对。把它当成结对做仪表盘（pair dashboarding）：你们一起迭代、一步步细化结果，每一次迭代都让仪表盘更准确、更有用、更贴合你的需求。

> 注意：面向 Grafana 的 [Infinity data source 插件](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=use-ai-to-turn-any-json-api-into-a-dashboard-in-minutes-with-the-infinity-data-source-and-grafana-assistant&plcmt=in-text) 支持多种格式，包括 JSON、CSV 和 HTML。与 Assistant 一起使用时，目前只支持 JSON。

## 用 Assistant 和免费公开 API 构建仪表盘

开始之前，我们看一个任何人都能试的真实例子。为了证明它在实践中有效，我们用 USGS Earthquake API 来追踪全球地震活动。这个 API 完全免费，不需要 API key 或认证，因此可以立刻上手。

对于这类流行 API，你不需要知道确切的 endpoint、参数或数据结构。只需描述你的目标，Assistant 往往就能想出如何取得你需要的数据。如果你不确定 API 暴露了哪些数据，可以先让 Assistant 探索它、总结有哪些可用内容，再构建仪表盘。

**要使用的 API endpoint**：

[https://earthquake.usgs.gov](https://earthquake.usgs.gov/)

**试着这样问 Assistant**：

*查询 https://earthquake.usgs.gov 并构建一个展示近期显著地震的仪表盘。包含一个概览区、一张地震位置地图，以及关键统计与洞察。*

**看它运行：**

下图示意从 URL 到仪表盘的四步链路：

```
  ① 选 API            ② 交给 Assistant       ③ 描述需求
  ┌──────────────┐   ┌──────────────────┐   ┌────────────────────┐
  │ JSON API URL │──▶│ Infinity 数据源  │──▶│ "要概览+地图+统计" │
  │ 公开/内部    │   │ 拉取 + 解析 JSON │   │  自然语言描述      │
  └──────────────┘   └──────────────────┘   └─────────┬──────────┘
                                                      │
                          ④ 产出（可迭代）             ▼
                     ┌────────────────────────────────────────┐
                     │ 直接回答  │  或自动生成 panel       │
                     │           │  stat / timeseries /    │
                     │           │  table / geomap         │
                     └────────────────────────────────────────┘
                              ▲ 不满意就继续说，逐步收敛
```

> 💡 **译注**：这套组合的价值不只是"省掉读文档"，而是把"数据获取 → 结构解析 → 面板选择"这三段原本分属不同技能的工作收敛到一次自然语言交互里。需要注意两点限制：其一，与 Assistant 配合时 Infinity 只支持 JSON（CSV/HTML 需手工配置）；其二，公开 API 往往有速率限制与配额，用它做仪表盘时应关注刷新间隔，避免 dashboard 自动刷新把配额打满。另外内部 API 涉及认证时，凭据仍需通过 Infinity 的安全配置项（如 secure fields）注入，不要把 token 写进对话框。

---

## 总结

**关键结论**

- 2. 让 Assistant 查询你提供的 URL
- 4. 决定你要答案还是仪表盘，然后告诉 Assistant
- 1. 找一个返回 JSON 数据的 API

**行文脉络**

- 工作原理
- 用 Assistant 和免费公开 API 构建仪表盘

*（本段由正文结构与核心要点自动整理。）*
