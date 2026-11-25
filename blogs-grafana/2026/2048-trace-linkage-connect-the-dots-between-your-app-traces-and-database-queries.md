# Trace linkage：把你的应用 trace 与数据库查询连起来

> 原文标题：Trace linkage: connect the dots between your app traces and database queries
> 原文链接：https://grafana.com/blog/trace-linkage-connect-the-dots-between-your-app-traces-and-database-queries/
> 发布日期：2026-11-03

---


## 核心要点

- 这个连接建立在你的 OpenTelemetry 插桩已经发出的 database 属性之上
- 旧版等价物 db.statement，所以已有的插桩在团队采纳稳定约定的过程中仍能持续受益
- trace linkage 最初的想法来自这个问题：什么样的共享上下文能把应用侧插桩与从数据库采集的遥测连接起来？
- 答案是利用 trace context：trace ID 与 span ID
- 一侧是我们有一个应用 trace，其中的 span 代表一次查询执行

## 导读

这个连接建立在你的 OpenTelemetry 插桩**已经发出**的 database 属性之上。[Grafana Cloud Traces](https://grafana.com/docs/grafana-cloud/send-data/traces/?pg=trace-linkage-connect-the-dots-between-your-app-traces-and-database-queries&plcmt=in-text) 由 Tempo 驱动，会保留这些属性，而 trace linkage 使用查询文本、数据库系统与数据库名，把一个 database span 与它在 Database Observability 中支撑该查询的上下文连接起来。（全文分 1 个小节展开。）

---

我们支持稳定约定如 `db.query.text` 及其旧版等价物 `db.statement`，所以已有的插桩在团队采纳稳定约定的过程中仍能持续受益。

## 它如何工作？

trace linkage 最初的想法来自这个问题：什么样的共享上下文能把应用侧插桩与从数据库采集的遥测连接起来？

答案是利用 trace context：trace ID 与 span ID。一侧是我们有一个应用 trace，其中的 span 代表一次查询执行。在 Database Observability 一侧，我们在从数据库采集关于查询执行的遥测。只要我们采集的遥测包含相同的 trace ID 与 span ID，我们就能在应用 trace 与 Database Observability 之间建立链接。

这引导我们找到了 [sqlcommenter](https://google.github.io/sqlcommenter/)，一个捐给 OpenTelemetry 社区的开源项目。它的想法（令人愉快地）简单：**让 SQL 语句在注释里随身携带一小段 trace context**。启用 trace context 传播后，sqlcommenter 会把应用的 trace ID 与 span ID 注入到 SQL 语句末尾的注释中。这是在单次查询执行的层级上完成的，所以它就像一根共享的线，让我们能从某个 trace span 追踪到一次具体的查询执行。

下图示意 trace context 如何借 SQL 注释跨越应用与数据库的边界：

```
   ┌──────────────────────────────┐        ┌──────────────────────────┐
   │ 应用（OTel 插桩）            │        │ 数据库                   │
   │                              │        │                          │
   │ trace_id = 4bf92f...         │        │  执行 SQL                │
   │ span_id  = 00f067...         │        │  日志/审计/查询统计中    │
   │        │                     │        │  带有同一注释            │
   │        ▼                     │        │        │                 │
   │ 生成 SQL：                   │        │        ▼                 │
   │  SELECT ... FROM orders      │  SQL   │  /*traceparent=          │
   │  WHERE user_id = ?           │───────▶│    00-4bf92f...-00f067.. │
   │                              │        │    */                    │
   │ 末尾追加注释（sqlcommenter） │        │                          │
   └──────────────────────────────┘        └────────────┬─────────────┘
                                                        │
                                          采集到 Database Observability
                                          遥测含相同 trace_id / span_id
                                                        │
                     ┌──────────────────────────────────┘
                     ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ Grafana Cloud Traces（Tempo）                                │
   │   保留 db.query.text / db.statement、db.system、db.name     │
   │                          │                                   │
   │                          ▼  按 trace_id + span_id 关联       │
   │   application trace span  ◀──────▶  Database Observability   │
   │   （"这次请求里这个 span          （"这次查询执行的          │
   │     是一次查询执行"）               数据库侧上下文"）        │
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇文章描述的技术点非常精巧，是**"用最笨的办法解决最难的连接问题"**的典型。① 问题本质：应用侧的 trace 知道"我发起了一次 SELECT"，数据库侧知道"我执行了一次 SELECT 花了 43ms、扫了 12 万行、命中了哪个索引"，**但两者互不知道对方说的是同一次查询**。数据库不是你的进程，它不参与你的分布式追踪；它看到的只是一条 SQL 文本，没有任何请求上下文。这个"语义鸿沟"是所有 APM 产品长久以来的痛点。② 为什么常规方案都失败？**（a）按时间戳匹配**——数据库慢查询日志和应用 span 的时间接近，但并发高时几十个查询在同一毫秒内，无法唯一对应；**（b）按 SQL 文本匹配**——同样的 SQL 会被成百上千个用户同时执行，只能匹配到"这一类查询"，不能匹配到"这一次执行"；**（c）按连接 ID**——数据库的连接池会复用连接，连接 ID 与请求不是一一对应。三条路都只能做模糊关联，无法做到精确。③ **sqlcommenter 的思路是把上下文塞进 SQL 本身**。SQL 的注释 `/* ... */` 是标准语法的一部分，数据库会忽略它但会**原样记录**它（在慢查询日志、pg_stat_statements、审计日志、performance_schema 里）。所以只要在查询末尾写上 `/*traceparent=00-<trace_id>-<span_id>-01*/`，数据库侧的遥测就自动带上了 trace 上下文。这个方案的妙处在于：**不需要改数据库、不需要改协议、不需要数据库厂商支持**——它利用了"SQL 文本会被完整记录"这个已有事实。④ **"这是捐给 OpenTelemetry 社区的开源项目"** 这一点很重要。开源 + 官方社区托管意味着它是**中立标准**，不是某家厂商的私有协议。否则"要在 SQL 里塞特定格式的注释"这种事，只有跨厂商共识才能推行——没人愿意为了某家 APM 工具污染自己的 SQL。⑤ 文中提到同时支持 `db.query.text` 与旧版 `db.statement`，这反映的是 OTel SemConv 演进的现实问题：`db.statement` 在新版 SemConv 中被 `db.query.text`（以及 `db.query.summary`）取代，但**存量插桩还在发旧字段**。同时支持两者，让用户不必为了用上这个功能而先做一次全面升级——这是对"标准会演进"这一事实的务实回应。⑥ 一个安全提示（原文未强调但实际部署时必须注意）：**把 trace ID 写进 SQL 注释意味着 SQL 文本会变化**，这会带来两个副作用。一是**破坏查询指纹聚合**——`pg_stat_statements` 等工具按 SQL 文本做归一化统计，如果每条查询的注释都不同（trace ID 每次都变），可能被当成不同的语句，导致统计碎片化（多数实现会做归一化处理，但需要确认）。二是**如果 SQL 被记录到对外可见的地方**（错误信息返回给前端、审计日志被共享），trace ID 会泄漏内部标识。所以启用时要确认 sqlcommenter 的注释格式能被你的数据库统计工具正确归一化。

---

## 总结

**关键结论**

- 这个连接建立在你的 OpenTelemetry 插桩已经发出的 database 属性之上
- 旧版等价物 db.statement，所以已有的插桩在团队采纳稳定约定的过程中仍能持续受益
- trace linkage 最初的想法来自这个问题：什么样的共享上下文能把应用侧插桩与从数据库采集的遥测连接起来？

**行文脉络**

- 它如何工作？

*（本段由正文结构与核心要点自动整理。）*
