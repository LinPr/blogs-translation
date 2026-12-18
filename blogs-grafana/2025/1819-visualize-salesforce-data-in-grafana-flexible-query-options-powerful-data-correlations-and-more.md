# 在 Grafana 中可视化 Salesforce 数据：灵活的查询方式、强大的数据关联，以及更多

> 原文标题：Visualize Salesforce data in Grafana: flexible query options, powerful data correlations, and more
> 原文链接：https://grafana.com/blog/visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more/
> 发布日期：2025-08-21

---


## 核心要点

- 编辑器支持实体与字段的自动补全建议，即使你对 schema 不完全熟悉，也能更容易地构造查询
- 认证：既支持基于凭证的认证，也支持基于 JWT 的认证，每种都有详细的配置选项
- 支持 Grafana 变量、模板与转换
- 增强的安全能力，比如支持多种认证方式
- 在 SELECT 或 WHERE 之后按 Ctrl+Space 可获得建议

## 导读

编辑器支持实体与字段的自动补全建议，即使你对 schema 不完全熟悉，也能更容易地构造查询；认证：既支持基于凭证的认证，也支持基于 JWT 的认证，每种都有详细的配置选项；支持 Grafana 变量、模板与转换。全文分 3 个小节展开。

---

## 首先，快速了解一下 Enterprise 数据源

Grafana Enterprise 数据源让你能在 Grafana 内连接外部系统与流行的专有平台，从而用你已经熟悉并喜爱的 Grafana dashboard 来可视化来自广泛来源的数据。虽然许多 Grafana 数据源由我们的合作伙伴或社区成员构建，但 Enterprise 数据源由 Grafana Labs 构建与维护，且仅在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 以及所有 [Grafana Cloud 层级](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（包括我们慷慨的 [Cloud 免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）中提供。

Salesforce 是我们目录中目前 30 多个 Enterprise 数据源之一，其他还包括 [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)、[Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Snowflake](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt) 与 [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)。

想了解更多关于 Grafana Enterprise 数据源的信息，请查看我们[近期的指南](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)。

## 为什么在 Grafana 中可视化 Salesforce 数据？

Grafana 的 Salesforce Enterprise 数据源让你能在 Grafana 内直接查询并可视化你的 Salesforce 数据。

它还让你能把 Salesforce 数据与其他数据源并排可视化，从而把销售与客户数据同系统 metrics、logs 等关联起来——全都在同一个 dashboard 里。这有助于你在业务结果与系统可用性、应用性能等运维指标之间建立联系。

### 查询 Salesforce 数据的灵活性

Salesforce Enterprise 数据源最强大的特性之一是：它提供三种独特的方式来访问与查询你的 Salesforce 数据，取决于你的用例以及你对 [Salesforce Object Query Language（SOQL）](https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql_sosl_intro.htm) 的熟悉程度。

这三种方式包括：

#### **SOQL editor**

这个模式让你直接在 Grafana 里写原生 SOQL 查询。编辑器支持实体与字段的自动补全建议，即使你对 schema 不完全熟悉，也能更容易地构造查询。在 `SELECT` 或 `WHERE` 之后按 **Ctrl+Space** 可获得建议。这个模式适合熟悉 SOQL、并希望对查询有更细粒度控制的用户。

#### **Query builder**

这个模式提供一个易用、点选式的界面来构建 SOQL 查询，你无需了解 SOQL 语法。

你选择 Salesforce 实体（或表）、选择字段、添加过滤条件、设置排序、指定条数上限。builder 可以把结果展示为表格、聚合或时间序列。它还提供 SOQL 预览，你也可以切到 SOQL editor 进一步定制生成的查询。

#### **Reports mode**

这种方式提供一种快速、简单的方法来访问 Salesforce 报表。只需点击下拉菜单，就能看到可用报表列表。

想了解更多关于这三种查询方式的信息，请访问我们的[技术文档](https://grafana.com/docs/plugins/grafana-salesforce-datasource/latest/salesforce-query-editor/?pg=blog&plcmt=body-txt/#salesforce-query-editor)。

### 其他关键特性

Salesforce Enterprise 数据源的其他特性还包括：

- **Annotations**：给图表添加带上下文的[注释](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=blog&plcmt=body-txt)，以获得更丰富的分析。
- **模板、变量与转换**：使用 Grafana 的[模板](https://grafana.com/docs/grafana/latest/alerting/fundamentals/templates/?pg=blog&plcmt=body-txt)、[变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)与[转换](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)，创建动态、可复用的 dashboard。
- **告警**：直接在 Grafana 内基于 Salesforce 数据[设置告警](https://grafana.com/docs/grafana/latest/alerting/set-up/?pg=blog&plcmt=body-txt)。
- **认证**：既支持[基于凭证的认证，也支持基于 JWT 的认证](https://grafana.com/docs/plugins/grafana-salesforce-datasource/latest/configure-salesforce-data-source/?pg=blog&plcmt=body-txt/#connected-app-settings)，每种都有详细的配置选项。

## Salesforce Enterprise 数据源常见问题

**Salesforce 是什么？**

Salesforce 是一个领先的、基于云的客户关系管理（CRM）平台，旨在帮你建立并改善客户关系。想了解更多，请看 [Salesforce 官网](https://www.salesforce.com/)。

**Grafana 的 Enterprise 数据源是什么？**

Grafana Enterprise 数据源让你能在 Grafana 内连接外部系统与流行的专有平台，从而用你的 Grafana dashboard 可视化来自广泛来源的数据。虽然许多 Grafana 数据源由我们的合作伙伴或社区成员构建，但 Enterprise 数据源由 Grafana Labs 构建与维护，且仅在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 以及所有 [Grafana Cloud 层级](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（包括我们慷慨的 [Cloud 免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）中提供。

Salesforce 是我们目录中目前 30 多个 Enterprise 数据源之一，其他还包括 [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)、[Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt) 与 [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)。

想了解更多关于 Grafana Enterprise 数据源的信息，请查看我们[近期的指南](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)。

**Grafana 的 Salesforce Enterprise 数据源有哪些关键特性？**

如上所述，Grafana 的 Salesforce Enterprise 数据源关键特性包括：

- 能在 Grafana 中查询、可视化 Salesforce 数据，并与其他数据源关联
- 灵活的查询方式，包括 SOQL editor、query builder 与 reports mode
- 支持 [Grafana 变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)、[模板](https://grafana.com/docs/grafana/latest/alerting/fundamentals/templates/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)与[转换](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)
- 支持[注释](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)与[告警](https://grafana.com/docs/grafana/latest/alerting/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)
- 增强的安全能力，比如支持多种认证方式

**我该去哪里了解更多？**

想了解更多关于 Salesforce Enterprise 数据源的信息，请查看我们的[技术文档](https://grafana.com/docs/plugins/grafana-salesforce-datasource/latest/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)。我们也有若干资源帮你更全面地了解 Grafana Enterprise 数据源，包括[文档](https://grafana.com/docs/plugins/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)、[插件目录](https://grafana.com/grafana/plugins/all-plugins/?enterprise=1&pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)以及[这场 webinar](https://grafana.com/go/webinar/grafana-plugins-overview-and-demo/?pg=visualize-salesforce-data-in-grafana-flexible-query-options-powerful-data-correlations-and-more&plcmt=in-text)。

*开始使用我们 Enterprise 数据源插件的最简单方式是在* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *里。我们有一个慷慨的永久免费套餐，包含 3 个活跃用户的 Enterprise 数据源访问权限。如果你还没注册，* *[今天就来免费注册吧！](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)*

---

下图示意三种查询方式各自适合的场景，以及它们如何共存：

```
                 你对 SOQL 的熟悉程度
        完全不懂            半懂             很熟
            │                │                │
            ▼                ▼                ▼
   ┌────────────────┐ ┌──────────────┐ ┌──────────────┐
   │ Reports mode   │ │Query builder │ │ SOQL editor  │
   │                │ │              │ │              │
   │ 选现成报表      │ │ 点选实体/字段 │ │ 手写原生查询  │
   │ 零学习成本      │ │ 自动生成SOQL │ │ Ctrl+Space   │
   │                │ │ 可预览 SQL   │ │ 补全实体/字段 │
   └───────┬────────┘ └──────┬───────┘ └──────┬───────┘
           │                 │                │
           │      同一份查询能力，三种入口      │
           └─────────────────┼────────────────┘
                             ▼
                ┌──────────────────────────┐
                │  Grafana Dashboard       │
                │  ┌────────┬────────────┐ │
                │  │Salesforce│系统 metrics│ │
                │  │(订单/SLA)│(可用性/CPU) │ │
                │  └────┬───┴─────┬──────┘ │
                │       └──关联────┘        │
                │  Variables / Annotations  │
                │  Transformations / 告警   │
                └──────────────────────────┘
```

三种入口产出的都是 SOQL，所以你可以先从 builder 起步，再切到 SOQL editor 精修。

> 💡 **译注**：**SOQL 是 Salesforce 自己的查询语言，不是 SQL**——这一点是理解本文的前提。它长得像 SQL（`SELECT Id, Name FROM Account WHERE ...`），但语法与能力都受限：**没有 JOIN**（关系通过点号路径表达，比如 `Account.Owner.Name`）、没有子查询做聚合、也不支持任意 `GROUP BY` 组合。这些限制来自 Salesforce 的多租户架构——你的查询要在共享数据库上跑，所以平台必须能预估并限制它的代价。**实践含义**：如果你习惯了 SQL，第一反应往往是把复杂逻辑写成一个巨大的查询，而在 SOQL 里这通常行不通；正确做法是**拆成多个简单查询，在 Grafana 侧用 transformations 做关联**。这也解释了为什么这个数据源要提供三种入口——SOQL 的表达能力有限，所以"把能做的用界面上做掉"变得更有价值。

> 💡 **译注**：**"三种查询方式"其实是同一个能力的三层抽象，理解它们的对应关系比记住三个名字更有用**。Reports mode 是对**已存在的 Salesforce 报表**的直接消费——最省事，但你能看到的完全取决于别人在 Salesforce 里建了什么。Query builder 是**可视化生成 SOQL**——它覆盖了最常见的 `SELECT ... WHERE ... ORDER BY ... LIMIT`，还提供 SOQL 预览（这一点很关键：它同时是学习工具）。SOQL editor 是**完全手写**。**建议的过渡路径是 builder → 预览 → 切到 editor 微调**：先用点选把 80% 搭出来，看一眼生成的 SOQL，再手动改剩下的 20%。这比从零手写快得多，也比死守 builder 灵活得多。

> 💡 **译注**：**"把 Salesforce 数据和系统 metrics 放在同一个 dashboard"这句话，是本文真正的价值主张，也恰好是最容易被做成"图表大杂烩"的地方**。它成立的前提是**两边有可对齐的维度**。什么算可对齐？时间（订单量的分钟级波动 vs 服务延迟）、实体（某个 region 的销售额 vs 该 region 的集群负载）、事件（一次营销活动的开始时间 vs 流量尖峰）。**如果没有共享维度，把两张图并排放并不会产生关联，只会产生错觉**——这是"业务 + 运维"类 dashboard 最常见的失败模式。实操建议：**先想清楚你要回答的那个跨域问题**（比如"上周的支付失败是否影响了成交额"），再反推需要哪两张图、用什么维度对齐，而不是把能接的数据源全接上。

> 💡 **译注**：**认证方式这一条（"基于凭证"与"基于 JWT"）值得展开，因为它决定了你在企业环境里能不能用起来**。基于凭证（用户名 + 密码 + security token）最直接，但**有明确的运维代价**：密码策略变更、强制过期、MFA 都会打断它，而且它通常绑定到某个具体真人账号——那个人离职或改密码，dashboard 就挂了。基于 JWT 的做法是走 Salesforce 的 **Connected App**（连接应用）机制，用证书签名换取 access token，**不依赖任何人的密码**，也更符合最小权限原则。所以实践顺序应该是：**能上 Connected App 就上 Connected App**，把凭证模式留作本地测试。文中链接的 `#connected-app-settings` 那一节就是配置入口。

> 💡 **译注**：**文末"免费套餐包含 3 个活跃用户的 Enterprise 数据源访问"这句，是 Grafana 商业策略里相当特别的一条**，值得留意。Enterprise 数据源是闭源、由 Grafana Labs 自建的——按常理这类功能会被完全锁在付费墙后。但 Grafana 选择在免费层开一个 3 用户的口子。**这个设计的意图很明显：降低"试一下"的门槛**。因为 Enterprise 数据源的采购决策通常卡在"我没用过，不知道能不能解决我的问题"这一步——给你 3 个席位，你就能真的接一个 Salesforce 或 Snowflake 试试，而不是看 demo 猜。**对你作为使用者的含义**：这是个零成本的评估窗口，值得用；但要注意 3 个用户的限制会自然排除掉大范围推广，所以**评估阶段就要想清楚"超过 3 人之后成本怎么算"**，别等到团队都用上了才发现预算没批。

---

## 总结

**关键结论**

- 编辑器支持实体与字段的自动补全建议，即使你对 schema 不完全熟悉，也能更容易地构造查询
- 认证：既支持基于凭证的认证，也支持基于 JWT 的认证，每种都有详细的配置选项
- 支持 Grafana 变量、模板与转换

**行文脉络**

- 首先，快速了解一下 Enterprise 数据源
- 为什么在 Grafana 中可视化 Salesforce 数据？
- Salesforce Enterprise 数据源常见问题

*（本段由正文结构与核心要点自动整理。）*
