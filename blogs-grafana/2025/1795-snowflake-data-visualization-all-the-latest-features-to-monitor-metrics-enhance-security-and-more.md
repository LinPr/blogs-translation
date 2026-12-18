# Snowflake 数据可视化：监控指标、强化安全等所有最新特性

> 原文标题：Snowflake data visualization: all the latest features to monitor metrics, enhance security, and more
> 原文链接：https://grafana.com/blog/snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more/
> 发布日期：2025-07-17

---


## 核心要点

- 在 Snowflake Enterprise 数据源 1.9 版本中，我们推出了名为 Snowpark Metrics 的预置 dashboard
- 该特性与我们支持的各种认证提供方兼容
- 智能 SQL 查询编辑器，支持时间序列与表格两种格式，便于灵活探索数据
- 支持 Grafana 变量，包括多值变量，用于动态、可复用的查询
- 支持标注（annotations）与告警

## 导读

2020 年，我们[为 Grafana 引入了 Snowflake Enterprise 数据源](https://grafana.com/blog/2020/10/23/introducing-the-snowflake-enterprise-plugin-for-grafana/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)，让用户能把来自 Snowflake 云数据存储与分析服务的数据无缝拉进 Grafana dashboard。它面向 Grafana Enterprise 与 Grafana Cloud 用户，不仅能查询并可视化 Snowflake 数据，还能与其它数据源放在一起看，让你在几分钟内发现相关性及其它有价值的洞察。（全文分 4 个小节展开。）

---

2023 年，我们还发布了 [Grafana Cloud 的 Snowflake 专属集成](https://grafana.com/blog/2023/05/24/how-to-monitor-snowflake-with-grafana-cloud/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)，提供两个预置 dashboard——**Snowflake Data Ownership**（下图）与 **Snowflake Overview**——帮用户监控其 [Snowflake Data Cloud 的用量与计费指标](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-snowflake/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text#metrics)。该集成还引入了[一组六个与 Snowflake 相关的告警](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-snowflake/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text#alerts)，自动安装到你的 Grafana Cloud 账号中。

进展并未止步。本文回顾近期的一些更新——从新的预置 dashboard 到更健壮的安全选项——它们进一步提升了在 Grafana 中可视化与管理 Snowflake 指标的用户体验。

## 更多可视化 Snowflake 数据的方式

在 Snowflake Enterprise 数据源 1.9 版本中，我们推出了名为 **Snowpark Metrics** 的预置 dashboard。你可以用它监控并分析 [Snowpark](https://www.snowflake.com/en/data-cloud/snowpark/) 的指标——Snowpark 是一组库与运行时，在 Snowflake 内安全地部署并处理 Python 及其它编程语言，用以构建数据 pipeline、机器学习模型等。

借助 Snowpark Metrics dashboard，你可以一眼看清 events 表内所有激活的函数与存储过程。你还能查看并过滤在某个特定数据库上被使用的函数，并监控函数、内存与 CPU 使用情况，以帮助识别潜在瓶颈。

此外，我们发布了 **Logs** dashboard，你可以在其中浏览来自 events 表的日志消息。这对调试一次升级告警很有用，也可以借助时间过滤器，深入查看系统在任意时刻正在发生什么。

## 安全性增强

我们也一直在为 Snowflake 数据源插件提供更丰富的安全特性。

例如，你现在可以使用**密钥对认证**（key pair authentication），在基础认证之外再加一层更健壮的安全防护。要生成公钥与私钥，我们建议遵循 [Snowflake 文档](https://docs.snowflake.com/en/user-guide/key-pair-auth.html)。另外，使用密钥对认证时，务必更新 Snowflake 中的 `rsa_public_key`，并在数据源配置中提供用户名与未加密的私钥。

此外，你可以使用 **OAuth 认证**，代表登录到 Grafana 的用户把 token 传给 Snowflake。该特性与我们[支持的各种认证提供方](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)兼容。

最后，Snowflake Enterprise 数据源现在支持 **[Private data source connect（PDC）](https://grafana.com/blog/2023/10/05/unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)**——这套方案让你能在 Grafana Cloud 实例（或 stack）与私有网络内受保护的数据源之间建立私密、安全的连接。想进一步了解 PDC，请参考我们的[技术文档](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt)。

## 自定义会话参数与默认查询

Snowflake 有可以在多个层级设置的[参数](https://docs.snowflake.com/en/sql-reference/parameters)。这些参数让你控制账号、用户会话与对象的行为，且都有默认值。Snowflake 数据源插件的用户现在可以灵活覆盖并自定义会话参数，例如提高客户端内存上限。

现在也可以自定义你创建新可视化时使用的默认查询。这在查询数据时提供了一个扎实的起点，如果你总是从同一个数据库查询，会特别有用。

## 常见问题：Grafana 的 Snowflake Enterprise 数据源

**什么是 Snowflake？**

Snowflake 是一个基于云的数据存储与分析服务。它的 AI Data Cloud 帮助全球组织构建、使用并共享数据、应用与 AI 方案。想了解更多，请访问 [Snowflake 网站](https://www.snowflake.com/en/)。

**什么是 Grafana 的 Enterprise 数据源？**

Grafana Enterprise 数据源让你能在 Grafana 内连接外部系统与流行的专有平台，从而用 Grafana dashboard 可视化来自广泛来源的数据。虽然许多 Grafana 数据源由我们的合作伙伴或社区成员构建，但 Enterprise 数据源由 Grafana Labs 构建与维护，且仅在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 以及所有 [Grafana Cloud 套餐](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)中可用，包括我们慷慨的 [Cloud 免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

Snowflake 是我们目前目录中 30 多个 Enterprise 数据源之一，其它还包括 [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)、[Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt) 与 [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)。

想进一步了解 Grafana Enterprise 数据源，请查看我们[近期的指南](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)。

**Grafana 的 Snowflake Enterprise 数据源有哪些关键特性？**

如上所述，Grafana 的 Snowflake Enterprise 数据源的关键特性包括：

- 能在 Grafana 中把 Snowflake 数据与其它数据源放在一起查询和可视化
- 智能 SQL 查询编辑器，支持时间序列与表格两种格式，便于灵活探索数据
- 支持 [Grafana 变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)，包括多值变量，用于动态、可复用的查询
- 支持[标注（annotations）](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)与[告警](https://grafana.com/docs/grafana/latest/alerting/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)
- 增强的安全能力，如支持多种认证选项与 [Private data source connect（PDC）](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)

**在哪里可以了解更多？**

想了解更多信息并今天就开始使用 Snowflake Enterprise 数据源，可以查看我们的[插件目录](https://grafana.com/grafana/plugins/grafana-snowflake-datasource/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)与[技术文档](https://grafana.com/docs/plugins/grafana-snowflake-datasource/latest/?pg=snowflake-data-visualization-all-the-latest-features-to-monitor-metrics-enhance-security-and-more&plcmt=in-text)。

*上手我们的 Enterprise 数据源插件最简单的方式是在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。我们提供慷慨的永久免费额度，包含 3 个活跃用户的 Enterprise 数据源访问权限。如果你还没注册，[今天就来免费注册吧！](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)*

---

下图示意 Snowflake 数据源在 Grafana 中的位置与三条安全路径：

```
 ┌──────────────────────────────── Grafana ────────────────────────────────┐
 │                                                                         │
 │   Dashboard / Explore / Alerting                                        │
 │        │                                                                │
 │        ▼                                                                │
 │   ┌──────────────────────────────────────────────────────────────┐      │
 │   │ Snowflake Enterprise 数据源插件                                │      │
 │   │  · 智能 SQL 编辑器（时间序列 / 表格）                            │      │
 │   │  · 变量（含多值）· 标注 · 告警                                   │      │
 │   │  · 可自定义 session 参数 / 默认查询                              │      │
 │   └──────────────────────────┬───────────────────────────────────┘      │
 └──────────────────────────────┼──────────────────────────────────────────┘
                                │ 认证（三选一）
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
 ┌──────────────┐      ┌──────────────┐      ┌────────────────────┐
 │ 基础认证      │      │ 密钥对认证    │      │ OAuth              │
 │ 用户名+密码   │      │ RSA 公私钥    │      │ 代表登录用户传 token│
 │ （最弱）      │      │ （更强，无密码）│      │ （随会话失效）       │
 └──────────────┘      └──────────────┘      └────────────────────┘
                                │
                                ▼
                     ┌────────────────────────┐
                     │ PDC（Private data      │
                     │ source connect）        │
                     │ 打通到私有网络的隧道     │
                     └────────────────────────┘
                                │
                                ▼
                     ┌────────────────────────┐
                     │  Snowflake Data Cloud  │
                     └────────────────────────┘
```

> 💡 **译注**：**PDC 解决的是"网络可达性"，不是"认证"**，这一点常被混淆。如果 Snowflake 部署在私有网络里（比如通过 PrivateLink 或只有内网可达），Grafana Cloud 从公网根本连不上它——这时无论认证多强都没用，需要的是 PDC 建立一条从 Grafana Cloud 到你网络的出站隧道。三行认证与 PDC 是**正交**的两件事：前者回答"你是谁"，后者回答"能不能到达"。

> 💡 **译注**：**密钥对认证 vs OAuth** 的取舍要点：密钥对是**长期凭证**（虽然比密码强，私钥仍可能泄漏、仍需轮换），OAuth 是**短期凭证**（token 随登录会话失效，泄漏窗口更小，且能追溯"是谁在用哪个身份查数据"）。所以 OAuth 更适合"人在 Grafana 里交互式查询"，密钥对更适合"服务账号、固定 pipeline"。文中特意强调"未加密的私钥"，是因为插件需要直接使用私钥做签名——这就要求配置本身被当作敏感数据保护（走加密存储、不要明文放 Git）。

> 💡 **译注**：**Snowpark Metrics dashboard** 的价值在于它监控的是"数据平台内部的计算"，而不是"数据平台的账单"。传统上 Snowflake 监控关注 credit 消耗；但当你在 Snowpark 里跑 Python UDF、跑 ML 训练时，真正的问题往往是"哪个函数拖慢了整个 pipeline""内存是否撞到上限"。函数级、内存级、CPU 级的视角正是从"花多少钱"深入到"为什么花这么多钱"。

> 💡 **译注**：注意 **Events 表 + Logs dashboard** 这个组合的模式：Snowflake 自带 `ACCOUNT_USAGE` / `INFORMATION_SCHEMA` 这类审计视图，它们本质上是"把发生的事情记成表"。所以"查日志"在这里就变成了"用 SQL 查表"，并通过 Grafana 的时间过滤器做切片。理解这一点后，"用 Grafana 监控 Snowflake"就不再神秘——它就是把这些内省视图接到一个可视化界面上。

> 💡 **译注**：这篇是典型的产品公告文，其中"Enterprise 数据源"这个分类需要留意——它不是"开源插件 + 企业版增值"，而是**只有 Grafana Enterprise / Cloud 才有**的闭源插件。所以 Snowflake 数据源的可用性取决于你的 Grafana 部署形态。Grafana Cloud 免费版包含 3 个活跃用户的访问权限，这是评估时可以利用的入口。

---

## 总结

**关键结论**

- 在 Snowflake Enterprise 数据源 1.9 版本中，我们推出了名为 Snowpark Metrics 的预置 dashboard
- 该特性与我们支持的各种认证提供方兼容
- 智能 SQL 查询编辑器，支持时间序列与表格两种格式，便于灵活探索数据

**行文脉络**

- 更多可视化 Snowflake 数据的方式
- 安全性增强
- 自定义会话参数与默认查询
- 常见问题：Grafana 的 Snowflake Enterprise 数据源

*（本段由正文结构与核心要点自动整理。）*
