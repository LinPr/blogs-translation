# Grafana 的 Infinity 插件：Grafana Labs 将接手维护这个万能数据源插件

> 原文标题：Infinity plugin for Grafana: Grafana Labs will now maintain the versatile data source plugin
> 原文链接：https://grafana.com/blog/infinity-plugin-for-grafana-grafana-labs-will-now-maintain-the-versatile-data-source-plugin/
> 发布日期：2024-02-06

---


## 核心要点

- 这一切在 2020 年随着 Infinity 数据源插件的推出而改变
- %3Aquality(90)%2F&w=3840&q=75)
- 他们排山倒海的支持带来了大量功能需求，成为插件的转折点
- 团队已承诺改进该插件、处理 bug 修复，并支持新的 Grafana 功能，例如 Private data source connect
- JSON API 数据源等插件也因认证复杂、以及不支持告警等 Grafana 功能而未能满足需求

## 导读

Grafana 最初以帮助用户可视化 Graphite、Elasticsearch 等平台的时序数据而闻名。但随着格局演变，对 Grafana 接纳更多数据格式的需求激增，尤其是来自第三方 API 的数据。（全文分 2 个小节展开。）

---

挑战在于处理差异极大的数据结构 —— 从简单的 CSV 数组到通过 GraphQL 取回的复杂嵌套数据。虽然出现过 Simple JSON 数据源插件这类方案，但它们依赖中间件做数据转换，对希望从 Grafana 直连自己 endpoint 的用户构成了门槛。JSON API 数据源等插件也因认证复杂、以及不支持告警等 Grafana 功能而未能满足需求。

这一切在 2020 年随着 [Infinity 数据源插件](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=blog&plcmt=body-txt)的推出而改变。它最初只是我的个人副业项目，源自一个想可视化[从 Wikipedia 抓取的数据](https://twitter.com/yesoreyeram/status/1303677838386761728)的探索：

%3Aquality(90)%2F&w=3840&q=75)

如今，Infinity 数据源插件已是一个健壮的方案，让你能无缝查询并可视化来自 JSON、CSV、XML 与 GraphQL 端点的数据。今天我很高兴地宣布，Grafana Labs 将正式接手这个流行且万能的插件。

## Infinity 数据源插件与 Grafana 社区

Infinity 数据源插件在 Grafana 社区中迅速获得关注，成为各类数据可视化需求的常用选择。社区成员把它用于各种各样的场景，无论是可视化云计算成本数据，还是可视化 Pokémon 游戏数据。

被其功能吸引的社区志愿者成为了顾问。他们排山倒海的支持带来了大量功能需求，成为插件的转折点。今天，这个插件拥有长长一串强大的功能 —— 包括 Advanced OAuth、用 [JSONata 语言](https://docs.jsonata.org/overview.html)做数据后处理、以及告警 —— 下载量已达数百万。

%3Aquality(90)%2F&w=3840&q=75)

## Infinity 与 Grafana Labs：新篇章

意识到 Infinity 插件已经超出「单人项目」的出身，我认为最好把所有权与支持移交给 Grafana Labs。接下来的事情令人兴奋 —— Grafana Labs 团队已承诺改进该插件、处理 bug 修复，并支持新的 Grafana 功能，例如 [Private data source connect](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt)。这次演进开启了一个新篇章，确保 Infinity 作为 Grafana 数据源插件持续成长并保持重要地位。

在新的所有权之下，[Infinity 插件文档](https://grafana.github.io/grafana-infinity-datasource/?pg=blog&plcmt=body-txt)将迁移到 [Grafana 官方文档中心](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/?pg=blog&plcmt=body-txt)。这一变化也意味着 Infinity 现在成为在 Grafana 中可视化 JSON、CSV、XML 与 GraphQL 端点数据的官方推荐插件。

尽管有这次转变，Infinity 仍然是开源项目。我要感谢多年来帮助塑造并演进这个插件的所有社区成员，也非常期待未来的发展。

下图把 Infinity 的能力与它在 Grafana 中的位置画出来：

```
   外部数据来源                    Infinity 插件              Grafana
 ┌──────────────────┐         ┌────────────────────┐    ┌──────────────┐
 │ 第三方 REST API  │         │  数据源类型：        │    │  面板/仪表盘  │
 │ JSON / CSV       │──HTTP──▶│  JSON              │───▶│  表格/时序图  │
 │ XML              │         │  CSV               │    │              │
 │ GraphQL          │         │  XML               │    │  告警规则     │
 └──────────────────┘         │  GraphQL           │    │  （同一数据源）│
                              ├────────────────────┤    └──────────────┘
                              │ 认证：             │
                              │  Basic / 各类 OAuth │
                              │  （含 Advanced）    │
                              ├────────────────────┤
                              │ 后处理：           │
                              │  JSONata 表达式     │
                              ├────────────────────┤
                              │ 解析：             │
                              │  UQL / JSON / CSV   │
                              │  （无中间件）        │
                              └────────────────────┘
```

关键在于「无中间件」：数据从 API 取回后直接在插件内做解析与字段映射，所以你写的是 Grafana 查询而不是另起一个转换服务。

> 💡 **译注**：文中提到 Simple JSON 与 JSON API 两个前身插件「依赖中间件」，指的是它们的典型用法 —— 你得先跑一个自己写的小服务，把上游 API 的数据改写成插件能识别的固定结构。Infinity 的不同在于把解析能力搬进了插件本身（支持 UQL/JSONata 这类查询与表达式语法），因此可以直接指向任意 endpoint。另外要注意 `Private data source connect`：它是 Grafana Cloud 侧的能力，用来让云端 Grafana 访问你私有网络内的数据源 —— 这正好是 Infinity 直连内网 API 时会遇到的场景。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等一切最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这一切在 2020 年随着 Infinity 数据源插件的推出而改变
- %3Aquality(90)%2F&w=3840&q=75)
- 他们排山倒海的支持带来了大量功能需求，成为插件的转折点

**行文脉络**

- Infinity 数据源插件与 Grafana 社区
- Infinity 与 Grafana Labs：新篇章

*（本段由正文结构与核心要点自动整理。）*
