# ClickStack 为 ClickHouse Cloud 带来告警能力

> 原文标题：Alerting arrives in ClickStack for ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/alerting-arrives-in-clickstack-for-clickhouse-cloud
> 发布日期：2025-11-05
> 原文作者：Mike Shi

---

## 核心要点

- ClickStack 在 ClickHouse Cloud 上线告警功能，与开源版功能对齐，且无需任何自定义配置或自建基础设施。
- 私有预览用户可以在 HyperDX UI 里直接创建**基于搜索**或**基于图表**的告警，覆盖 logs、metrics、traces 三类信号。
- 告警开箱支持 Slack、PagerDuty 和通用 webhook，延迟尖峰、错误率、业务 KPI 都能实时触发。
- 基于搜索的告警支持 SQL 或 Lucene 两种语法，可按分组列（如服务名）分别设阈值，任一分组越界即触发。
- 基于图表的告警可由 dashboard 上任意 SQL 聚合驱动，因此可以使用 ClickHouse 的任意函数做统计计算。
- 后续路线包括邮件通知、异常检测这类更复杂的告警逻辑，以及用 ClickHouse warehouses 隔离告警计算的专用算力池。

## 导读

这是 ClickStack 在 ClickHouse Cloud 上的一个功能补齐：告警。今年 8 月 ClickStack 进入 ClickHouse Cloud 之后，最常被要求的能力就是它——在此之前，想要告警的云上用户得自己搭。文章说明了告警的两种创建方式（搜索式、图表式）、通知渠道的集成方式，以及后端为支撑云上规模所做的处理优化。读者还能看到官方对下一步的判断：邮件、异常检测，以及用 warehouse 把告警算力与主读写负载隔离开。这篇是产品公告，不涉及架构细节，读完能判断自己现在是否该试用。

---

ClickStack 在 ClickHouse Cloud 中的告警功能现已可用，它与开源版功能对齐，并省去了自定义配置的需要。

私有预览用户可以在 HyperDX UI 中直接创建基于搜索或基于图表的告警，覆盖 logs、metrics 和 traces。告警开箱即与 Slack、PagerDuty 和 webhook 集成，帮助团队实时响应延迟、错误或 KPI 的尖峰。

今年 8 月，我们[宣布 ClickStack 进入 ClickHouse Cloud](https://clickhouse.com/blog/announcing-clickstack-in-clickhouse-cloud)，标志着可观测性与分析统一未来的开端。此后我们一直在忙于客户入驻、把 HyperDX UI 扩展到能承载 PB 级负载，以及交付企业级功能。

今天，我们很高兴分享最受期待的能力之一——告警，它现在已对 ClickHouse Cloud 中的 ClickStack 用户开放。

## 新功能：ClickHouse Cloud 中的告警

参与私有预览的用户现在可以直接在 HyperDX 界面里创建和管理告警。这些告警在你的 ClickStack 信号——logs、metrics、traces——之间无缝工作，并与你已经在用的通知工具集成。

ClickStack 告警开箱支持 Slack、PagerDuty 和通用 webhook，让你可以灵活接入任何系统或工作流。无论你监控的是延迟尖峰、错误率，还是存在 ClickHouse 里的业务 KPI，告警都能帮你立即行动。

![ClickStack webhook 配置](https://clickhouse.com/uploads/clickstack_webhook_9f59806558.png)

## 为什么告警重要

本次发布在功能上与开源版 ClickStack 对齐，同时为 ClickHouse Cloud 用户简化了配置。没有基础设施要管理，也不需要自定义配置——告警直接就能用，就在 HyperDX 中由 Cloud 托管的 ClickStack UI 里。

我们还对 UI 和后端服务做了优化，确保告警处理能随着 ClickHouse Cloud 中看到的规模和性能需求一起扩展。

---

## 开始使用 ClickStack

一条命令即可部署全球最快、扩展性最好的开源可观测性栈。

[立即开始](https://clickhouse.com/o11y?loc=blog-cta-4-get-started-with-clickstack-get-started&utm_blogctaid=4)

---

## ClickStack 中的告警

ClickHouse Cloud 中的 ClickStack 告警提供了灵活的方式，来实时发现问题并做出响应。

在 HyperDX UI 里，用户可以通过两种方式创建告警——基于搜索或基于图表。

**基于搜索**的告警让你用 SQL 或 Lucene 语法定义一条查询，然后针对分组列（比如服务名）在给定时间窗口内的匹配事件数设定阈值。当任意一个由 `GROUP BY` 产生的分组计数高于或低于该阈值时，告警自动触发——向配置好的 Webhook 发送一个事件。

> 💡 **译注**：注意「按分组列分别设阈值」这个细节——它和「对整条查询的总数设阈值」是两件事。前者意味着 `GROUP BY ServiceName` 会产出 N 行，每一行独立判定是否越界，所以一条告警就能覆盖所有服务，而不必为每个服务各配一条；代价是分组基数一旦很高（比如按 `user_id` 分组），告警事件就会成批放大，因此分组列通常选服务、区域、端点这类基数可控的维度。

![在 ClickStack 中创建告警](https://clickhouse.com/uploads/create_clickstack_alert_2fc88a80ab.png)

对于更进阶的场景，你可以直接在 dashboard 上构建**基于图表**的告警，由完整的 SQL 聚合驱动。这允许用户使用任意 ClickHouse 函数来做丰富的聚合与统计计算。当算出的指标越过阈值时，就可以针对该图表触发告警。

举个例子，看看我们公开的 [ClickPy 演示环境](https://clickpy.clickhouse.com)，它提供 Python 包下载量的分析。

这个对外公开的演示接入了 OpenTelemetry tracing，以便我们排查性能问题。借助这些数据，我们可以把这个公开应用里跨用户交互的查询性能可视化出来。在这个例子里，我们跟踪查询延迟的 99 分位，并配置了一条告警：一旦它超过设定阈值就触发——意味着用户可能正在经历更慢的体验。

[查看告警演示视频](https://clickhouse.com/uploads/simple_dashboard_alert_a706021a90.mp4)

> **Note**：要添加告警，图表所属的底层 dashboard 必须先保存。

## 展望：ClickStack 的下一步

展望未来，我们会继续扩展 ClickStack 告警：接入更多渠道（比如邮件），并支持更复杂的告警逻辑（比如异常检测），以支撑更丰富的场景。

我们也在探索为告警提供专用算力池，让有大规模告警需求的用户能借助 [ClickHouse warehouses](https://clickhouse.com/docs/cloud/reference/warehouses) 把告警处理与主读写负载隔离开。

## 结论

私有预览用户现在可以体验 ClickStack 集成在 ClickHouse Cloud 中的告警，享用与开源版同样强大的、由 ClickHouse 驱动的告警能力。

如果你想加入私有预览，请联系你的 ClickHouse 客户代表，或填写[意向表](https://clickhouse.com/cloud/clickstack-private-preview)。

## 总结

- **这是一次功能对齐而不是新造轮子**：云上 ClickStack 的告警能力与开源版一致，差别在于免去了基础设施建设与自定义配置。
- **两种创建方式对应两类问题**：基于搜索适合「某类事件在窗口内超过 N 次」这类计数场景，可按分组列分别设阈值；基于图表适合把任意 SQL 聚合的结果当作告警依据。
- **通知渠道决定它能不能落地**：Slack、PagerDuty、webhook 开箱可用，意味着不需要为了告警再建一套告警路由。
- **注意一个使用前提**：图表告警依赖 dashboard 已保存，这是实际动手时最容易卡住的一步。
- **路线图里最有价值的一条是算力隔离**：用 ClickHouse warehouses 把告警计算挪出主读写路径，才是大规模告警真正稳定的前提。
