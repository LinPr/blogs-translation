# Grafana 中的 SQL expressions：合并并加工来自多个数据源的数据

> 原文标题：SQL expressions in Grafana: Combine and manipulate data from multiple sources
> 原文链接：https://grafana.com/blog/sql-expressions-in-grafana-combine-and-manipulate-data-from-multiple-sources/
> 发布日期：2025-10-30

---


## 核心要点

- 许多组织把 80%–90% 的数据放在数据仓库中，但仍然依赖其他运营系统
- 由于并非每个人都精通 SQL，我们正把 SQL expressions 与 Grafana LLM 插件集成，在你的工作流中提供 AI 辅助
- 你还能得到性能与可靠性改进建议、列命名最佳实践，以及面板优化方面的指导
- 建议会被保存下来（从新到旧），便于快速取用，也形成一份改进历史
- 此外，Dolthub 社区对我们反馈的问题响应和修复也非常迅速

## 导读

许多组织把 80%–90% 的数据放在数据仓库中，但仍然依赖其他运营系统；由于并非每个人都精通 SQL，我们正把 SQL expressions 与 Grafana LLM 插件集成，在你的工作流中提供 AI 辅助；你还能得到性能与可靠性改进建议、列命名最佳实践，以及面板优化方面的指导。全文分 4 个小节展开。

---

## 合并数据源响应

SQL expressions 可以同时 join 不同类型的数据源。这意味着你可以在单个查询里连接完全不同的系统。它为合并散落在众多系统中的数据打开了大门，也拓宽了 Grafana"big tent"（大帐篷）理念的可能性。

也就是说，你可以把 Prometheus 指标与 MySQL 表做关联，也可以把 Microsoft Azure 的数据与 Google Sheets 做 join——直接在 Grafana 里完成，不需要数据仓库。

当你的部分数据位于你无法集中、或不愿集中的系统里时，这种能力尤其强大。许多组织把 80%–90% 的数据放在数据仓库中，但仍然依赖其他运营系统。SQL expressions 让你能临时性地补上这最后一段缺口，无需等待 ETL 管道。

下图示意 SQL expressions 在 Grafana 内的执行位置：

```
   ┌────────────┐   ┌────────────┐   ┌────────────┐
   │ Prometheus │   │   MySQL    │   │ Google     │
   │ (metrics)  │   │  (tables)  │   │ Sheets     │
   └─────┬──────┘   └─────┬──────┘   └─────┬──────┘
         │                │                │
         └────────────────┼────────────────┘
                          ▼
                ┌──────────────────────┐
                │  SQL expression      │
                │  (go-mysql-server)   │
                │  JOIN / 聚合 / 过滤  │
                └──────────┬───────────┘
                           ▼
                   ┌───────────────┐
                   │ Panel / Alert │
                   └───────────────┘
```

各数据源先按原生查询取回结果集，再在 Grafana 进程内以虚拟 SQL 表的形式参与 join，不会把数据落到外部数据库。

## 使用自然语言

由于并非每个人都精通 SQL，我们正[把 SQL expressions 与 Grafana LLM 插件集成](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=blog&plcmt=body-txt#llm-integration)，在你的工作流中提供 AI 辅助。该插件目前处于 public preview，安装之后你可以用它获得关于查询的详细解释。你还能得到性能与可靠性改进建议、列命名最佳实践，以及面板优化方面的指导。建议会被保存下来（从新到旧），便于快速取用，也形成一份改进历史。如果你的查询存在解析错误，例如语法问题，LLM 可以自动识别错误并帮你正确地重写查询。

> 💡 **译注**：SQL expressions 是 Grafana 内建的一种"表达式"类型，它把各数据源返回的 DataFrame 暴露成虚拟表（schema 由返回的列自动推导），因此不需要真实数据库就能跑 `SELECT ... FROM` 与 `JOIN`。

## 更多可以探索的思路

想找更多使用 SQL expressions 的方式？下面几个选项可以帮你上手：

- **GitHub + Sheets + Prometheus：** 把 GitHub 的 PR 与 issue 数据、Google Sheets 中的团队归属数据、Prometheus 的服务可靠性指标三者 join 起来，然后构建能并排展示工程吞吐与服务健康度的仪表盘。
- **用于告警的阈值表：** 在某个 SQL 数据源中按集群或服务定义自定义阈值，再把它与 Loki 或 Prometheus 的实时指标 join。你的告警逻辑保持灵活、由数据驱动，而不是硬编码在表达式里。
- **SQL 套娃：** 创建 recording rules，然后在 Prometheus 中查询这些指标；如果你愿意，还可以对那些由 SQL expressions 生成的指标再跑 SQL expressions。

## 接下来做什么

我们很期待社区开始探索 SQL expressions，但我们的工作还没结束。我们正在探索以下未来能力：

- 支持更多数据源类型
- 更好的 UI，让用户了解虚拟 SQL schema 长什么样
- 把多个 SQL expressions 串联起来，从而构建引用了数据处理管道不同环节的仪表盘
- 用自定义函数扩展 SQL expressions

我们迫不及待想看到社区把这个新特性的各种用法。如果你有疑问或想反馈，请通过[这个 Google Form](https://docs.google.com/forms/d/e/1FAIpQLSf1NL7dYklOvEMshQmnaIgM2kanUwUcETywlX-AluLE25pVfA/viewform) 告诉我们。

### 感谢 Dolthub

SQL expressions 的核心组件是来自 Dolthub 的 go-mysql-server。由于该项目用 Go 编写，我们无需先把数据插入另一个数据库就能使用它。它在运维上也帮到了我们——我们的技术栈使用 Go，这与 Grafana Labs 的整体工程能力相契合。此外，Dolthub 社区对我们反馈的问题响应和修复也非常迅速。

你可以[在他们的博客上了解更多](https://www.dolthub.com/blog/2025-09-25-grafana-with-go-mysql-server/)。

---

## 总结

**关键结论**

- 许多组织把 80%–90% 的数据放在数据仓库中，但仍然依赖其他运营系统
- 由于并非每个人都精通 SQL，我们正把 SQL expressions 与 Grafana LLM 插件集成，在你的工作流中提供 AI 辅助
- 你还能得到性能与可靠性改进建议、列命名最佳实践，以及面板优化方面的指导

**行文脉络**

- 合并数据源响应
- 使用自然语言
- 更多可以探索的思路
- 接下来做什么

*（本段由正文结构与核心要点自动整理。）*
