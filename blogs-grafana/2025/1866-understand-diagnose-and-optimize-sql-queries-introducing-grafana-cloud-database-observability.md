# 理解、诊断并优化 SQL 查询：Grafana Cloud Database Observability 登场

> 原文标题：Understand, diagnose, and optimize SQL queries: Introducing Grafana Cloud Database Observability
> 原文链接：https://grafana.com/blog/understand-diagnose-and-optimize-sql-queries-introducing-grafana-cloud-database-observability/
> 发布日期：2025-11-13

---


## 核心要点

- 这会导致专家型 DBA 负担过重，也会造成开发与运维团队在事故期间难以有效协作
- 大家普遍认同：大多数应用性能问题并非源于应用本身，而是源于底层的数据库
- 缓慢或低效的数据库查询往往是这些问题的主因，是应用性能事故最大的驱动因素
- 如果你一直在排查缓慢的 API 调用或响应迟钝的服务，那么根因很可能就藏在数据库层
- 这就是为什么我们很高兴向你介绍 Grafana Cloud Database Observability 的 public preview

## 导读

大家普遍认同：大多数应用性能问题并非源于应用本身，而是源于底层的数据库。缓慢或低效的数据库查询往往是这些问题的主因，是应用性能事故最大的驱动因素。（全文分 2 个小节展开。）

---

如果你一直在排查缓慢的 API 调用或响应迟钝的服务，那么根因很可能就藏在数据库层。这就是为什么我们很高兴向你介绍 [Grafana Cloud Database Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/database-observability/?pg=blog&plcmt=body-txt) 的 public preview。

Database Observability 让应用开发者、SRE 和 DBA 都能在 Grafana Cloud 内理解、诊断并优化他们的 SQL 查询。你可以把整条技术栈——从应用到基础设施——的数据关联起来，从而快速拼出全局图景，理解你的 SQL 查询如何影响整个系统的性能。

下图示意 Database Observability 的数据接入与关联关系：

```
   应用 / APM                   Database Observability
  ┌──────────────┐            ┌──────────────────────────┐
  │ App O11y     │            │  Fleet overview (RED)    │
  │ · trace/span │            │  Query analysis          │
  └──────┬───────┘            │  Plan / 执行详情         │
         │                    └───────────▲──────────────┘
         │ 关联 trace ↔ query             │
         └────────────────────────────────┤
                                          │
  ┌──────────────┐    SQL 采集             │
  │ PostgreSQL / │────────────────────────┘
  │ MySQL …      │
  └──────────────┘
```

应用侧 trace 与数据库侧查询记录通过 query 指纹关联，形成"从慢接口下钻到具体 SQL"的路径。

## 为什么你需要数据库级别的可观测性

应用级可观测性能有效地隔离事故、指出是哪个数据库调用慢，但到此为止你基本就得靠自己了。你无法获得关于真实根因的洞察，数据库于是变成一个黑盒。大多数工具缺乏关键的查询级洞察——它们能确认"问题出在数据库"，却说不清为什么慢、该怎么解决。这个显著的可见性缺口掩盖了真正的根因，迫使团队把时间浪费在处理症状而非底层问题上。

现代技术格局只会加剧这一挑战。如今许多组织专职 DBA 越来越少，而管理云数据库服务使用的开发者越来越多。这意味着 SRE 和应用开发者经常要排查数据库性能问题，却往往不具备处理复杂问题所需的专业知识。这会导致专家型 DBA 负担过重，也会造成开发与运维团队在事故期间难以有效协作。

应用开发者和 SRE 需要更好的工具，能够即时理解查询性能、消除数据库瓶颈，而不必完全依赖稀缺的 DBA 资源。他们需要具备从"识别出一个慢调用"快速走到"深入分析查询执行"的能力。

这正是 Database Observability 的用武之地。

## Grafana Cloud 如何给你所需的数据库洞察

Database Observability 包含各类能力，无论你要看高层概览还是细粒度细节，都能帮你理解数据库的状态。下面我们逐一走过这些视图，看看你可以如何利用我们的方案。

### 浏览你的数据库舰队

上手第一步，你会看到一个概览页，给出数据库舰队的鸟瞰视图，通过广受青睐的 RED（rate、error、duration）指标信号，让你快速、轻松地识别异常尖峰或行为趋势。

> 💡 **译注**：这里的 "query 指纹"（query fingerprint / normalized query）指把 SQL 中的字面量归一化后得到的模板，例如 `SELECT * FROM t WHERE id = ?`，这样同一模板的成千上万次执行可以聚合成一条统计记录，避免高基数。

---

## 总结

**关键结论**

- 这会导致专家型 DBA 负担过重，也会造成开发与运维团队在事故期间难以有效协作
- 大家普遍认同：大多数应用性能问题并非源于应用本身，而是源于底层的数据库
- 缓慢或低效的数据库查询往往是这些问题的主因，是应用性能事故最大的驱动因素

**行文脉络**

- 为什么你需要数据库级别的可观测性
- Grafana Cloud 如何给你所需的数据库洞察

*（本段由正文结构与核心要点自动整理。）*
