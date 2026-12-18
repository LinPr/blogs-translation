# ClickHouse Agents 现已支持 Managed Postgres

> 原文标题：ClickHouse Agents is now available for Managed Postgres
> 原文链接：https://clickhouse.com/blog/clickhouse-agents-managed-postgres
> 发布日期：2026-07-03

---

## 核心要点

- ClickHouse Agents 现在能直接连 ClickHouse Cloud 里的 **Managed Postgres**：用自然语言探索 Postgres 数据、把 Postgres 与 ClickHouse 的查询放在一起做，甚至让 agent 帮你监控、调优和迁移数据库。
- 默认**只读**、按设计保证安全——团队里任何人都能放心探索，不存在改数据的风险。
- 一次提问可以跨两个引擎：agent 分别查 OLTP（Postgres）和 OLAP（ClickHouse），再把答案按用户对齐合并，例如「把上周 Postgres 的注册用户与 ClickHouse 里的事件数匹配，看哪些套餐激活最快」。
- 内置两个打包好的 skill：Postgres → ClickHouse 迁移（发现、访问模式分析、schema 设计、类型映射、ClickPipes / PeerDB CDC 摄取、验证）与 Postgres 性能调优（找慢查询模式、跑 EXPLAIN、看指标、给出排序后的修复建议）。
- 可观测数据来自两个来源：原生服务指标（CPU、内存、磁盘 IOPS、连接数、缓存命中率、死锁、WAL 字节等）与 Query Insights 的慢查询模式（p50/p95/p99、错误数、共享缓冲区命中、CPU 时间）。

## 导读

ClickHouse Agents 六月进入 beta 时只能看 ClickHouse 自己的数据，现在它把手伸到了同一个 Cloud 里的 Managed Postgres。这篇短文交代三件事：agent 靠哪几个工具读 Postgres、五个已经跑通的用例分别解决了什么真实问题、以及下一步要把「给建议」升级成「自动执行」。对于同时维护事务库和分析库的团队，它值得一读的点在于：跨 OLTP/OLAP 的联合推理终于不必先建一条管道。

---

![image1.png](https://clickhouse.com/uploads/image1_a3e34189e4.png)

## TL;DR：

[ClickHouse Agents](https://clickhouse.com/blog/clickhouse-agents-beta) 现在支持 ClickHouse 的 **Managed Postgres**。你可以用自然语言探索 Postgres 数据、把 Postgres 和 ClickHouse 放在一起查，并构建能监控、调优甚至协助迁移数据库的 agent。默认全部只读，安全由设计保证。

ClickHouse Agents 于 2026 年 6 月 [OpenHouse 期间以 beta 形式发布](https://clickhouse.com/blog/clickhouse-agents-beta)，是 ClickHouse Cloud 里一个完全托管的 agentic 服务，由 Claude 驱动。你可以不写代码就构建 agent、扎根于实时数据，然后用自然语言提问，而不必写 SQL 或拼装工具。团队用它做从自助式数据探索到查询性能分析的各种事情，几秒就能从问题走到答案。

底层上，它把一个 agent builder 和聊天界面，与一个沙箱化代码执行器配在一起。它构建在开放的栈上：可以连接任何兼容 MCP 的系统，带上你自己的 agent、模型和工具，以 ClickHouse Cloud 作数据底座，没有厂商锁定。它构建在 [LibreChat](https://clickhouse.com/blog/clickhouse-acquires-librechat) 之上——这个开源 AI 聊天平台通过一次战略收购加入 ClickHouse，并被 [Coinbase](https://x.com/brian_armstrong/status/2070670644577280109)、Shopify 这类公司大规模信任使用。

本次发布把同样的 agentic 体验扩展到 ClickHouse Cloud 里所有的 Managed Postgres 服务。现在开发者可以通过 agentic 界面同时查 Postgres 和 ClickHouse，这与我们「为 OLTP 和 OLAP 提供统一数据栈」的愿景一致。

## 演示

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/ai_agent_video_C_1280p_crf30_e9c80d2edd.mp4" type="video/mp4" />
</video>

演示展示了 ClickHouse Agents 如何直连一个 Managed Postgres 实例。借助 `run_postgres_select_query` 工具，agent 解析 schema 以识别可用的数据库和表。为了评估服务健康度，我们使用 `get_postgres_metrics` 与 `list_postgres_slow_query_patterns`，把实时性能数据呈现出来并自动识别瓶颈。

## 用例

### 用自然语言查询 Postgres

把一个 agent 指向某个 Managed Postgres 服务，就能用自然语言探索你的运营数据。问一句*「我们各套餐分别有多少活跃订阅，过去 30 天里哪些流失了？」*，agent 会检查 schema、执行查询，并连同它用到的 SQL 一起返回答案。访问默认只读，因此团队里任何人都可以安全探索，没有改动数据的风险。

ClickHouse Agents 本来就能让你构建由 ClickHouse Cloud 数据支撑的自定义 agent，现在这份数据也包含 Postgres。给 agent 它需要的上下文（你的 schema、你的约定、团队最常问的问题），它就成为你运营数据上的专家。Postgres 支持让你的事务数据可以直接喂进你构建的自定义 agent。

### 把 Postgres（OLTP）与 ClickHouse（OLAP）放在一起查

把一个 agent 同时指向一个 Postgres 服务和一个 ClickHouse 服务，它就能跨两边推理。它分别查询两个引擎——OLTP 与 OLAP——再合并答案，于是你可以把实时的运营数据带进分析。

*「把上周来自 Postgres 的注册用户取出来，匹配他们在 ClickHouse 里的事件数，然后告诉我哪些套餐激活得最快。」*

在这一个请求背后，agent 对 Postgres 跑一次查询拿到注册用户，对 ClickHouse 跑查询拿到每个用户的事件数，按用户把两边对齐，再替你给套餐排好序。

> 💡 **译注**：为什么这类 agent 的产品化要先做只读？因为 LLM 生成的 SQL 在小概率下会带上写操作或全表扫这类高代价语句，而 Postgres 的权限模型（role / grant）恰恰是最现成的护栏：给 agent 一个只有 `SELECT` 权限的账号，最坏结果只是一次慢查询，而不是一次误更新。先只读、再逐步给受控的写能力，是这一代数据库 agent 的通用安全路径。

### 从 Postgres 迁移到 ClickHouse 做分析

我们观察到的一个常见模式是：随着 Postgres 增长，分析查询变慢，团队想把这部分负载迁到 ClickHouse。一个迁移 agent 可以带你走完整个过程，记录步骤，并基于你的数据实际被怎么查询，推荐适合 ClickHouse 的数据模型。

我们把这套流程打包成了一个 skill，引导 agent 走完完整工作流：发现、访问模式分析、ClickHouse schema 设计（引擎、ORDER BY、分区、物化视图）、Postgres 到 ClickHouse 的类型映射、ClickPipes / PeerDB CDC 摄取，以及验证。完整内容见 [Postgres 到 ClickHouse 迁移 skill](https://clickhouse.com/uploads/Postgres_to_Clickhouse_Migration_Skill_f2d94fed1c.md)。

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/ai_agent_skill_A_1280p_crf28_cfa9107793.mp4" type="video/mp4" />
</video>

它的依据是我们的数据建模指南：Postgres 到 ClickHouse 数据建模建议（v2）以及最初的建议。

### 监控你的数据库

在 [Query Insights](https://clickhouse.com/docs/cloud/managed-postgres/monitoring/query-insights)（[发布博客](https://clickhouse.com/blog/postgres-query-insights-clickhouse-cloud)）和原生服务指标之上构建一个 agent，就能盯住你的数据库。问一句这一周趋势如何、现在哪些查询最重，就能拿到一份清晰的总结，而不是去做一张仪表盘。

Agent 是基于完整画面工作的。原生指标以分桶时间序列的形式提供，窗口可任选，包含：

* CPU 使用率与内存使用率
* 磁盘用量与磁盘 I/O（IOPS）
* 网络流量
* 连接数
* 缓存命中率
* 操作吞吐（fetch、insert、update、delete）
* 死锁
* 数据库大小
* 已提交与已回滚事务

而从 Query Insights，对每一种慢查询模式（按数据库、用户、操作和应用分组）还能拿到：

* 调用次数与错误次数
* 总耗时、平均、最大，以及 p50 / p95 / p99 耗时
* 返回行数
* 共享缓冲区缓存命中与读取
* CPU 时间
* WAL 字节数

### 定位并修复慢查询

问 agent 某个服务为什么慢。Query Insights 会指出最重的查询，EXPLAIN 揭示最糟那条的执行计划，服务指标显示服务器是否承压。举例来说，对大表做顺序扫描往往指向缺少索引；把索引加上，查询就会快很多。

我们开发了一个 skill，帮 agent 自己跑完整个闭环。[Postgres 性能调优 skill](https://clickhouse.com/uploads/Postgres_Performance_Tuning_c0271d3463.md) 会找出慢查询模式、执行 EXPLAIN、检查指标，并返回按优先级排序的修复建议。

## 下一步

我们才刚开始。我们想扩展 ClickHouse Agents 的方向包括：

* **一个构建在正式 skills 之上的官方性能推荐引擎。** 今天引导 agent 的这些精选 skills 会升级成一等的推荐引擎。而且它们不再只在被提问时运行：可以按你选定的间隔自行调度，让关于慢查询、schema 和容量的洞察自动送达，而不必等你按最优阈值去翻找。如果你的数据库性能开始恶化，我们希望在你的应用受影响之前就通知到你。
* **一个自愈的性能调优 agent。** 下一个跨越是从建议走向行动。把推荐引擎与安全、自动化的修复配对，agent 就能自行施加修复，调整 autovacuum 设置和其他 Postgres 配置，在问题到达你之前就发现并解决它。

---

## 试用 ClickHouse 托管的 Postgres

ClickHouse + Postgres 已成为可扩展应用的统一数据栈。随着 Managed Postgres 在 ClickHouse Cloud 上线，这套栈是项目第一天的决策。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-1199-try-postgres-managed-by-clickhouse-sign-up&utm_blogctaid=1199)

---

## 总结

- **能力边界很清楚**：agent 通过三个专用工具读 Postgres——`run_postgres_select_query` 查数据、`get_postgres_metrics` 看服务指标、`list_postgres_slow_query_patterns` 找慢查询模式；全部只读，这是它能被放心交给整个团队的前提。
- **跨引擎联合推理是真正的差异点**：两个引擎各自查、结果在 agent 层按业务键对齐，不需要先建 ETL 管道把事务数据搬进 ClickHouse。它的代价是延迟取决于两次查询加对齐，不适合做毫秒级联表。
- **迁移 skill 把「经验」变成了可复用的流程**：发现 → 访问模式分析 → schema 设计（引擎/ORDER BY/分区/物化视图）→ 类型映射 → ClickPipes / PeerDB CDC 摄取 → 验证，这套顺序才是「迁移不翻车」的关键，单次建议做不到。
- **容易踩的坑**：文中所有示例都建立在「只读」之上；一旦未来开写权限或自愈调参，风险面会完全改变——这也是「下一步」里最需要谨慎的一条。
- **定位**：它不是替代 psql 或 Grafana 的工具，而是把「提问 → 查两个库 → 给结论」这条本来要跨三个人交接的路径压到几秒。
