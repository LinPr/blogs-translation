# 在 Grafana 中可视化 Google Cloud BigQuery 数据：最新更新、关键特性等

> 原文标题：Visualize Google Cloud BigQuery data in Grafana: the latest updates, key features, and more
> 原文链接：https://grafana.com/blog/visualize-google-cloud-bigquery-data-in-grafana-the-latest-updates-key-features-and-more/
> 发布日期：2025-06-19

---


## 核心要点

- SQL 查询编辑器：使用强大的 SQL 编辑器，对 BigQuery 标准 SQL、dataset、表、列、macro 与模板变量提供丰富自动补全
- 可视化查询编辑器：不想写 SQL？没问题。数据源也包含可视化查询编辑器，支持基础聚合、过滤、分组、排序，以及原始查询预览
- Google Cloud Ready - BigQuery 是一个合作伙伴集成验证计划，目的是提升客户对合作伙伴与 BigQuery 集成质量的信心
- Cloud BigQuery 数据源、重点介绍关键特性，并提供一些上手的有用资源
- 这些特性共同为把 BigQuery 数据纳入 Grafana 可观测性工作流提供了稳健方案

## 导读

在 Grafana Labs，我们对"大帐篷"（big tent）理念的坚持是深入的。我们在可观测性方案中优先考虑互操作性与灵活性，并相信你应当能连接并可视化来自广泛数据源的数据，包括开源与商业技术。（全文分 2 个小节展开。）

---

我们丰富的 [Grafana 数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)生态直接反映了这些价值——今天，我们很高兴分享该生态的一个近期里程碑。

Grafana Labs 的 [Grafana Google Cloud BigQuery 数据源](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=blog&plcmt=body-txt)已成功获得 **Google Cloud Ready – BigQuery** 认定。

[Google Cloud Ready - BigQuery](https://cloud.google.com/bigquery/docs/bigquery-ready-overview) 是一个合作伙伴集成验证计划，目的是提升客户对合作伙伴与 [BigQuery](https://cloud.google.com/bigquery) 集成质量的信心。

获得这项认定意味着我们已证明：在 Grafana 与 BigQuery 集成时，该数据源满足了一组核心的功能与互操作性要求。加入该计划也意味着我们会有更多机会与 Google Cloud 合作伙伴工程团队及 BigQuery 团队紧密协作来制定路线图。

本文会简要概述我们的 Grafana Google Cloud BigQuery 数据源、重点介绍关键特性，并提供一些上手的有用资源。

## Grafana 的 Google Cloud BigQuery 数据源：概览与关键特性

我们的 Google Cloud BigQuery 数据源让你可以在 Grafana 中查询并可视化 Google Cloud BigQuery 的数据——后者是托管在 Google Cloud 上的全托管、无服务器、AI-ready 数据平台。

Grafana 的 Google Cloud BigQuery 数据源关键特性包括：

- **查询与可视化**：直接在 Grafana dashboard 中可视化 Google Cloud BigQuery 数据，支持时间序列与表格两种可视化。你可以用 [macro](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/query/macros/?pg=visualize-google-cloud-bigquery-data-in-grafana-the-latest-updates-key-features-and-more&plcmt=in-text) 简化语法并让查询动态化，例如按时间范围过滤。
- **灵活的认证方式**：数据源支持通过 [Google Service Account key（JWT）](https://cloud.google.com/iam/docs/service-account-creds)、[VM metadata server](https://cloud.google.com/compute/docs/metadata/overview)（运行在 Google Cloud Compute Engine 上时）以及 [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation)（运行在 Google Kubernetes Engine 上时）进行认证，从而适配不同部署场景。
- **SQL 查询编辑器**：使用强大的 SQL 编辑器，对 BigQuery 标准 SQL、dataset、表、列、macro 与模板变量提供丰富自动补全。
- **可视化查询编辑器**：不想写 SQL？没问题。数据源也包含可视化查询编辑器，支持基础聚合、过滤、分组、排序，以及原始查询预览。

此外，该插件还集成了 [Google Cloud Resource Manager API](https://cloud.google.com/resource-manager/reference/rest)，让你在 Grafana 中从单个数据源访问多个 Google Cloud 项目。这些特性共同为把 BigQuery 数据纳入 Grafana 可观测性工作流提供了稳健方案。

## 了解更多与下一步

想进一步了解 Grafana 的 Google Cloud BigQuery 数据源（包括如何安装、配置与 provisioning），请访问我们的[插件目录页面](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=blog&plcmt=body-txt)。

你也可以在[这篇博客](https://grafana.com/blog/2025/02/25/data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana/?pg=visualize-google-cloud-bigquery-data-in-grafana-the-latest-updates-key-features-and-more&plcmt=in-text)中、以及观看这场[网络研讨会](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb/?pg=visualize-google-cloud-bigquery-data-in-grafana-the-latest-updates-key-features-and-more&plcmt=in-text)来了解我们广泛的 Grafana 数据源插件生态。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意该数据源在 Grafana 内的位置与三种认证路径：

```
                    ┌────────────────────────────────────────┐
                    │            Grafana（dashboard）         │
                    │  ┌──────────────┐  ┌────────────────┐  │
                    │  │ SQL 编辑器    │  │ 可视化查询编辑器│  │
                    │  │ 自动补全      │  │ 聚合/过滤/分组  │  │
                    │  └──────┬───────┘  └────────┬───────┘  │
                    └─────────┼───────────────────┼──────────┘
                              └────────┬──────────┘
                                       ▼
                    ┌────────────────────────────────────────┐
                    │  Google Cloud BigQuery 数据源插件       │
                    │  · macro（$__timeFilter 等）           │
                    │  · Resource Manager API → 多项目访问    │
                    └─────────────────┬──────────────────────┘
                                      │ 认证（三选一）
            ┌─────────────────────────┼─────────────────────────┐
            ▼                         ▼                         ▼
 ┌─────────────────────┐  ┌─────────────────────┐  ┌──────────────────────┐
 │ Service Account key │  │ VM metadata server  │  │ Workload Identity    │
 │ (JWT)               │  │                     │  │ Federation           │
 ├─────────────────────┤  ├─────────────────────┤  ├──────────────────────┤
 │ 通用方案             │  │ 仅 Compute Engine   │  │ 仅 GKE               │
 │ 需管理密钥文件       │  │ 无需密钥（推荐）     │  │ 无需密钥（推荐）      │
 └─────────────────────┘  └─────────────────────┘  └──────────────────────┘
```

> 💡 **译注**："Google Cloud Ready – BigQuery"是一个**伙伴集成验证计划**，不是产品质量认证。它验证的是一组具体的能力清单（能否连接、认证、查询、正确处理类型与错误等），价值在于"官方背书 + 更深的工程协作渠道"，而不是"这个插件一定好用"。选型时仍应自己做 PoC。

> 💡 **译注**：三种认证方式的取舍很实际：**Service Account key（JWT）** 通用但在任何环境都能用——也意味着密钥泄露风险最高，需要靠密钥轮换与最小权限控制；**VM metadata server** 与 **Workload Identity Federation** 都做到了"无长期密钥"，是各自平台上的推荐做法（前者靠实例身份，后者靠 GKE 的 ServiceAccount 绑定）。生产环境优先选后两者。

> 💡 **译注**：注意认证支持与部署场景是**绑定**的：metadata server 只在 Compute Engine 上可用，Workload Identity Federation 只在 GKE 上可用。如果你在自建 Kubernetes 或本地机房跑 Grafana，就只有 Service Account key 这一条路——这也是很多团队最终仍要管理密钥文件的原因。

> 💡 **译注**：`macro` 是 Grafana 数据源层的变量替换机制，例如 `$__timeFilter(time_column)` 会被展开成符合当前 dashboard 时间选择器的 SQL 条件。它的价值在于**让查询随时间选择器动态变化**，而不必为每个时间范围手写 SQL。注意本文的 macro 链接指向 Infinity 数据源的文档——因为 BigQuery 插件复用了同一套 macro 机制。

---

## 总结

**关键结论**

- SQL 查询编辑器：使用强大的 SQL 编辑器，对 BigQuery 标准 SQL、dataset、表、列、macro 与模板变量提供丰富自动补全
- 可视化查询编辑器：不想写 SQL？没问题。数据源也包含可视化查询编辑器，支持基础聚合、过滤、分组、排序，以及原始查询预览
- Google Cloud Ready - BigQuery 是一个合作伙伴集成验证计划，目的是提升客户对合作伙伴与 BigQuery 集成质量的信心

**行文脉络**

- Grafana 的 Google Cloud BigQuery 数据源：概览与关键特性
- 了解更多与下一步

*（本段由正文结构与核心要点自动整理。）*
