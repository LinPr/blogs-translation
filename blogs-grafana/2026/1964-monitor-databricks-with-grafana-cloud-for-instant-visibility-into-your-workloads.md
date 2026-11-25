# 用 Grafana Cloud 监控 Databricks，即时获得工作负载可见性

> 原文标题：Monitor Databricks with Grafana Cloud for instant visibility into your workloads
> 原文链接：https://grafana.com/blog/monitor-databricks-with-grafana-cloud-for-instant-visibility-into-your-workloads/
> 发布日期：2026-04-20

---


## 核心要点

- 该集成默认使用 10 分钟的抓取间隔
- 如果你已经准备好了 service principal，整个过程大约需要 10 分钟
- system table 中的 Databricks 计费数据有 24 到 48 小时的固有延迟
- exporter 的查询可能需要 90 到 120 秒才能跑完（它在查询大量数据），因此抓取超时设为 9 分钟
- Server hostname - 你的 workspace URL（形如 dbc-abc123.cloud.databricks.com）

## 导读

该集成默认使用 10 分钟的抓取间隔；如果你已经准备好了 service principal，整个过程大约需要 10 分钟；system table 中的 Databricks 计费数据有 24 到 48 小时的固有延迟。全文分 3 个小节展开。

---

## **上手**

安装方式如下：

1. 你需要一个 Grafana Cloud 账号。如果没有，可以[注册永久免费套餐](https://grafana.com/auth/sign-up/create-user?pg=monitor-databricks-with-grafana-cloud-for-instant-visibility-into-your-workloads&plcmt=in-text)，无需信用卡。
2. 在你的 Grafana 实例中，进入 **Connections** > **Add new connection**，搜索 **Databricks**。
3. 按安装向导配置 Alloy。你需要从 Databricks workspace 拿到四样东西：

   - **Server hostname** - 你的 workspace URL（形如 `dbc-abc123.cloud.databricks.com`）
   - **Warehouse HTTP path：**执行查询的 SQL warehouse
   - **Client ID：**你 service principal 的 OAuth2 client ID
   - **Client secret：**对应的 secret
4. 授予你的 service principal 访问 system table 的权限。安装说明里包含了所需的确切 SQL `GRANT` 语句。
5. 点击 **Install dashboards and alerts**，就完成了。

如果你已经准备好了 service principal，整个过程大约需要 10 分钟。

## **几点需要注意的事项**

### **计费数据有延迟**

system table 中的 Databricks 计费数据有 24 到 48 小时的固有延迟。这是 Databricks 的限制，我们无法绕过。dashboard 中看到的成本数字非常适合做趋势分析，但不要指望它是实时账单。

### **抓取间隔与超时**

该集成默认使用 10 分钟的抓取间隔。exporter 的查询可能需要 90 到 120 秒才能跑完（它在查询大量数据），因此抓取超时设为 9 分钟。如果你发现数据出现缺口，请检查你的 SQL Warehouse 是否在两次抓取之间自动挂起了。

### **Pipeline 表权限**

`system.lakeflow.pipeline_update_timeline` 表有时需要标准 System Tables 授权之外的显式 `SELECT` 权限。如果你看不到 pipeline 指标，请复核你的 service principal 是否有该表的访问权限。

## **试一试**

我们认为这个集成让盯着 Databricks workspace 这件事容易了很多——无论你关心的是成本、作业可靠性还是 SQL 性能。这些 dashboard 与告警提供了一个扎实的起点，你可以在此基础上继续定制。

试一下并告诉我们你的想法。我们在 [Grafana Community Slack](https://slack.grafana.com/?pg=monitor-databricks-with-grafana-cloud-for-instant-visibility-into-your-workloads&plcmt=in-text) 里。如果有问题或反馈，来 #integrations 频道聊聊。

如果你还在监控其它数据平台，可能也会对我们的 [Snowflake 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-snowflake/?pg=monitor-databricks-with-grafana-cloud-for-instant-visibility-into-your-workloads&plcmt=in-text)感兴趣，它提供相似的能力。

*Grafana Cloud 集成团队对本文有贡献。*

下图示意该集成的数据路径：

```
  Databricks workspace
  ┌──────────────────────────────────────┐
  │  system tables（计费/lakeflow/jobs） │
  │        ▲                             │
  │        │ SQL（经 SQL Warehouse）     │
  └────────┼─────────────────────────────┘
           │
           │ OAuth2（Client ID / secret）
           ▼
  ┌──────────────────────────────────────┐
  │  Alloy + Databricks exporter         │
  │  · 默认 10 分钟抓取间隔              │
  │  · 查询耗时 90–120s → 超时设 9 分钟  │
  └───────────────┬──────────────────────┘
                  │ remote_write / OTLP
                  ▼
  ┌──────────────────────────────────────┐
  │  Grafana Cloud                       │
  │  预置 dashboards + alerts            │
  │  ├ 成本趋势（注意 24–48h 数据延迟）  │
  │  ├ 作业/pipeline 可靠性              │
  │  └ SQL 性能                          │
  └──────────────────────────────────────┘
```

> 💡 **译注**：这篇短文的三个"注意事项"其实比安装步骤更有价值，因为它们都是**接入后会真的踩到的坑**。第一，**计费数据有 24–48 小时固有延迟**——这意味着 Databricks 成本 dashboard 天生只能做事后趋势分析，如果你想做"预算超支即时告警"，得换思路（比如基于查询量/DBU 使用量的代理指标，而不是账单）。第二，**10 分钟抓取间隔 + 9 分钟超时**这个组合值得琢磨：查询本身要跑 90–120 秒，说明 exporter 是在做大范围聚合而不是取瞬时值，所以它对数据的新鲜度要求本来就不高；但这也意味着如果 SQL Warehouse 在两次抓取之间自动挂起（auto-suspend），下一次抓取会因为唤醒失败而丢数据——把 warehouse 的自动挂起设为合理的空闲时间，或改用 Serverless，是常见解法。第三，`system.lakeflow.pipeline_update_timeline` 需要额外 `SELECT` 授权，这是 Databricks system table 权限模型的一个已知差异点，容易在"按文档授完权"之后仍然看不到数据。这类"沉默失败"（不是报错，只是没数据）最费时间。

---

## 总结

**关键结论**

- 该集成默认使用 10 分钟的抓取间隔
- 如果你已经准备好了 service principal，整个过程大约需要 10 分钟
- system table 中的 Databricks 计费数据有 24 到 48 小时的固有延迟

**行文脉络**

- **上手**
- **几点需要注意的事项**
- **试一试**

*（本段由正文结构与核心要点自动整理。）*
