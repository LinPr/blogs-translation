# 在 Grafana 中可视化 CockroachDB：CockroachDB Enterprise 数据源来了

> 原文标题：Visualize CockroachDB in Grafana: Introducing the CockroachDB Enterprise data source
> 原文链接：https://grafana.com/blog/visualize-cockroachdb-in-grafana-introducing-the-cockroachdb-enterprise-data-source/
> 发布日期：2024-08-30

---


## 核心要点

- 强一致性：该数据库支持 ACID 事务，在你的分布式环境中提供强一致性与可靠性
- 企业级安全：CockroachDB 包含角色访问控制（RBAC）、静态与传输中加密等高级安全特性，并支持 Kerberos 认证以实现安全、经过认证的访问
- 要配置 CockroachDB 数据源，你需要主机 URL、默认数据库，以及三种受支持认证方式之一的详细信息
- 分布式 SQL：CockroachDB 提供带 PostgreSQL 兼容接口的水平可扩展 SQL 数据库，确保你的应用在增长时不必牺牲性能或一致性
- CockroachDB 这套 SQL 数据库提供

## 导读

我们很高兴地宣布，CockroachDB 现已作为 Grafana 的 Enterprise 数据源加入。（全文分 3 个小节展开。）

---

这个数据源现已以 private preview 形式提供，它让你能安全、无缝地访问 CockroachDB 这套分布式 SQL 数据库，同时发挥 Grafana 强大的可视化能力。

[CockroachDB](https://grafana.com/solutions/cockroachdb/visualize/?pg=visualize-cockroachdb-in-grafana-introducing-the-cockroachdb-enterprise-data-source&plcmt=in-text) 是我们 30 多个 Enterprise 数据源目录中的最新成员，该目录包括 [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)、[Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Snowflake](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[MongoDB](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)、[Oracle](https://grafana.com/solutions/oracle-database/visualize/?pg=blog&plcmt=body-txt)、[New Relic](https://grafana.com/solutions/new-relic/visualize/?pg=blog&plcmt=body-txt)、[Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt)、[Wavefront](https://grafana.com/solutions/wavefront/visualize/?pg=blog&plcmt=body-txt) 与 [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)。所有 Enterprise 插件都可在 Grafana Enterprise 以及 Grafana Cloud 的所有套餐层级（包括我们慷慨的永久免费套餐）中使用。

我们来细看 CockroachDB 数据源及其部分核心特性。

## CockroachDB 是什么？

CockroachDB 是一个[云原生、分布式 SQL 数据库](https://www.cockroachlabs.com/)，为构建有弹性、可扩展应用的开发者而设计。它特别适合需要高可用性、水平扩展能力与强一致性的用例。

CockroachDB 这套 SQL 数据库提供：

- **分布式 SQL**：CockroachDB 提供带 PostgreSQL 兼容接口的水平可扩展 SQL 数据库，确保你的应用在增长时不必牺牲性能或一致性。
- **强一致性**：该数据库支持 ACID 事务，在你的分布式环境中提供强一致性与可靠性。
- **弹性与高可用**：CockroachDB 的设计目标是承受硬件故障，让你的应用以最小停机时间持续运行。
- **全局分布**：凭借对数据做地理分布（geo-distribute）的能力，CockroachDB 确保低延迟访问并符合数据驻留（data residency）要求。
- **企业级安全**：CockroachDB 包含角色访问控制（RBAC）、静态与传输中加密等高级安全特性，并支持 [Kerberos 认证](https://web.mit.edu/kerberos/#what_is)以实现安全、经过认证的访问。

## 如何用 Grafana 可视化 CockroachDB

当你安装 Grafana 的 CockroachDB 数据源后，会进入配置编辑器，界面如下：

要配置 CockroachDB 数据源，你需要主机 URL、默认数据库，以及三种受支持认证方式之一的详细信息。关于每种认证方式及详细配置步骤的更多信息，请参阅[我们的文档](https://grafana.com/docs/plugins/grafana-cockroachdb-datasource/latest/?pg=visualize-cockroachdb-in-grafana-introducing-the-cockroachdb-enterprise-data-source&plcmt=in-text)。填完所有必填字段后，点击 **Save and Test** 按钮。连接成功即确认数据源配置正确、可以使用了！

CockroachDB Enterprise 数据源发布时即附带一套核心特性，为你提供灵活性，让你以最适合自己的方式使用数据——既可以走 builder 模式的引导式路径，也可以通过原始 SQL 查询编辑器完全掌控。你可以轻松创建仪表盘来监控与可视化数据，例如下面演示的事务（transaction）数据。把 SQL 的能力与 CockroachDB 的可靠性、Grafana 的可视化结合起来，你就能让数据活起来，强化你的监控策略。

## 下一步

我们的目标是在未来几个月大幅完善 CockroachDB Enterprise 数据源——我们非常希望听到来自我们出色社区的反馈来帮助指引方向。你的意见对塑造这个插件的未来发展极为宝贵。想联系我们，请访问我们的 [GitHub 仓库](https://github.com/grafana/grafana)，并使用「datasource/cockroachDB」标签提交反馈。

*上手我们的 Enterprise 数据源插件最简单的方式是在* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**。我们提供慷慨的永久免费额度，包含供 3 个活跃用户访问 Enterprise 数据源的权限。如果你还没注册，* *[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

下图示意 CockroachDB 数据源在 Grafana 中的配置与查询路径：

```
  ┌───────────────────────────────────────────────────────────────┐
  │  CockroachDB（云原生分布式 SQL）                              │
  │    · PostgreSQL 兼容接口                                      │
  │    · ACID 事务 / 强一致性                                     │
  │    · 地理分布数据（geo-distribution）                         │
  │    · RBAC / 静态与传输加密 / Kerberos 认证                    │
  └───────────────────────────┬───────────────────────────────────┘
                              │
                              │ ① 配置阶段：三项必填
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  CockroachDB 数据源配置编辑器                                 │
  │    ┌─────────────────────┐                                    │
  │    │ Host URL            │                                    │
  │    │ Default database    │                                    │
  │    │ 认证方式（三选一）  │                                    │
  │    └─────────┬───────────┘                                    │
  │              ▼                                                │
  │        [ Save and Test ] ──▶ 连接成功 = 配置正确              │
  └───────────────────────────┬───────────────────────────────────┘
                              │
                              │ ② 查询阶段：两种模式
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  查询编辑器                                                   │
  │    ┌──────────────┐          ┌───────────────────────┐        │
  │    │ Builder 模式 │  或      │ 原始 SQL 查询编辑器   │        │
  │    │（引导式）    │          │（完全掌控）           │        │
  │    └──────┬───────┘          └───────────┬───────────┘        │
  │           └──────────────┬───────────────┘                    │
  └──────────────────────────┼────────────────────────────────────┘
                             ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  Grafana 仪表盘                                               │
  │    · 事务数据可视化                                           │
  │    · 与 Grafana Cloud / Enterprise 其他数据源同屏组合         │
  └───────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这个插件目前是 **private preview**，比 public preview 更早的阶段——通常需要向 Grafana Labs 申请开通，功能范围也较小（发布时只支持仪表盘查询这类基础能力）。文中提到的三种认证方式是这类数据库数据源的常见组合（连接串/密码、客户端证书、Kerberos），其中 Kerberos 放在这里主要是为了满足企业内部统一身份体系的要求。另一个容易忽略的点：CockroachDB 兼容 PostgreSQL 协议，但 Grafana 仍然单独做了 CockroachDB 插件，而没有让用户直接用 PostgreSQL 数据源——原因是 CockroachDB 有自己的系统表与指标视图，专用插件能把这些开箱即用的查询封装好。

---

## 总结

**关键结论**

- 强一致性：该数据库支持 ACID 事务，在你的分布式环境中提供强一致性与可靠性
- 企业级安全：CockroachDB 包含角色访问控制（RBAC）、静态与传输中加密等高级安全特性，并支持 Kerberos 认证以实现安全、经过认证的访问
- 要配置 CockroachDB 数据源，你需要主机 URL、默认数据库，以及三种受支持认证方式之一的详细信息

**行文脉络**

- CockroachDB 是什么？
- 如何用 Grafana 可视化 CockroachDB
- 下一步

*（本段由正文结构与核心要点自动整理。）*
