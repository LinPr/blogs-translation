# Grafana Enterprise 数据源插件：它们是什么，以及如何上手

> 原文标题：Grafana Enterprise data source plugins: A brief guide to what they are and how to get started
> 原文链接：https://grafana.com/blog/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/
> 发布日期：2024-05-14

---


## 核心要点

- Cloud Free Forever 套餐： 包含 Enterprise 插件访问权限，面向 3 个活跃用户免费
- Cloud Advanced 套餐： 包含最多 5 个活跃用户的 Enterprise 插件访问权限。之后每增加一个用户为 55 美元
- 这是因为我们完全致力于把 Grafana 打造成一个开放、可组合、可扩展的可观测性平台，服务于全球超过 2000 万用户
- 其中包含 3 个活跃用户的 Enterprise 数据源访问权限
- Grafana Labs 目前提供 20 多个 Enterprise 数据源——我们还在不断扩充产品线，让你能连接并可视化所有常用的数据源

## 导读

Grafana 最强大的特性之一，就是无论数据存放在哪里，都能统一数据并从中提炼价值。这是因为我们完全致力于把 Grafana 打造成一个开放、可组合、可扩展的可观测性平台，服务于全球超过 2000 万用户。（全文分 5 个小节展开。）

---

但我们究竟如何兑现开放与可扩展的承诺？Grafana 数据源插件扮演了重要角色。

数据源插件让你能在 Grafana 内部连接外部系统，从而用你熟悉且喜爱的 Grafana 仪表盘可视化来自各种来源的数据。能在同一个集中位置查看所有指标、日志与 trace——而且不必把数据摄取或迁移到某个公共后端——意味着你可以关联数据、快速定位根因、缩短 MTTR。

我们拥有一个庞大的 Grafana 数据源插件生态——这对社区是好消息，但也可能带来「该用哪类插件」的疑问。本文中，我们将专门探讨 **Grafana Enterprise 数据源插件**，包括它们是什么、定价如何运作等，好让你今天就能开始使用它们。

下图示意三类数据源插件适用的 Grafana 版本范围：

```
   ┌───────────────────────────────────────────────────────────┐
   │                  Grafana 数据源插件生态                   │
   └───────────────────────────────────────────────────────────┘
              │                    │                    │
              ▼                    ▼                    ▼
   ┌────────────────────┐ ┌──────────────────┐ ┌────────────────────┐
   │ 社区 / 合作伙伴    │ │ Grafana Labs     │ │ Enterprise 插件    │
   │ 贡献的插件         │ │ 维护的开源插件   │ │ (Labs 构建维护)    │
   │ 150+ 中的大部分    │ │ 60+              │ │ Splunk / Datadog / │
   │                    │ │                  │ │ Dynatrace 等       │
   ├────────────────────┤ ├──────────────────┤ ├────────────────────┤
   │ OSS 可用           │ │ OSS 可用         │ │ 仅 Enterprise 与   │
   │                    │ │                  │ │ Grafana Cloud      │
   └────────────────────┘ └──────────────────┘ └────────────────────┘
```

关键区别不在「能不能用」，而在「在哪里可用」以及「谁负责维护」。

## 什么是 Grafana Enterprise 数据源插件？

我们的[目录](https://grafana.com/grafana/plugins/data-source-plugins/?pg=grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started&plcmt=in-text)中有 150 多个数据源。许多由社区成员创建，许多由合作伙伴创建，还有 60 多个由 Grafana Labs 构建并维护。这些数据源中大部分可以在 Grafana OSS 中免费使用。

Grafana Enterprise 数据源由 Grafana Labs 构建并维护，仅在 Grafana Enterprise 与 Grafana Cloud 中可用，其中也包括我们慷慨的永久免费额度。这些数据源通常连接专有工具或平台，例如 Splunk、Dynatrace 或 Databricks。

Enterprise 数据源提供一流的终端用户体验——包括点击式查询构建与数据筛选——让你比以往更快地拿到确切想要的数据。通过让你在单一窗格（single pane of glass）中查询、可视化并对数百个异构数据源告警，它们强化了你的整体可观测性策略。例如，你可以把来自 Datadog 的基础设施健康指标、来自 Splunk 的日志、来自 Dynatrace 的应用性能数据，甚至来自 ServiceNow 的事故工单关联起来，从而简化排障流程。

此外，由于所有 Grafana Enterprise 数据源插件都由 Grafana Labs 团队维护与支持，它们消除了在内部自行构建并维护插件的开销。

## 目前有哪些 Enterprise 数据源插件可用？

Grafana Labs 目前提供 20 多个 Enterprise 数据源——我们还在不断扩充产品线，让你能连接并可视化所有常用的数据源。

当前 Enterprise 数据源插件清单包括：

- [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)
- [Databricks](https://grafana.com/solutions/databricks/visualize/?pg=grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started&plcmt=in-text)
- [Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)
- [Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt)
- [MongoDB](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)
- [New Relic](https://grafana.com/solutions/new-relic/visualize/?pg=blog&plcmt=body-txt)
- [Oracle](https://grafana.com/solutions/oracle-database/visualize/?pg=blog&plcmt=body-txt)
- [SAP HANA](https://grafana.com/solutions/sap-hana/visualize/?pg=grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started&plcmt=in-text)
- [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)
- [Snowflake](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)
- [Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)
- [Wavefront](https://grafana.com/solutions/wavefront/visualize/?pg=blog&plcmt=body-txt)

……还有更多。要查看 Grafana Enterprise 数据源的完整列表，请浏览我们的[插件页面](https://grafana.com/grafana/plugins/all-plugins/?enterprise=1&pg=grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started&plcmt=in-text)。

## Grafana Enterprise 插件多少钱？

如前所述，Grafana Enterprise 插件可供 Grafana Enterprise 与 Grafana Cloud 两类用户使用。

Grafana Enterprise 用户作为其 Grafana Enterprise 许可的一部分，可访问所有 Enterprise 插件。想了解更多 Grafana Enterprise 的定价与许可模式，请[联系我们的团队](https://grafana.com/contact?pg=pricing&plcmt=self-managed)。

对 Grafana Cloud 而言，Enterprise 插件的访问权限与定价随套餐层级而异：

- **Cloud Free Forever 套餐：** 包含 Enterprise 插件访问权限，面向 3 个活跃用户免费。
- **Cloud Pro Pay as you Go 套餐：** 在 Cloud Pro 中，Enterprise 插件被视为付费附加项。如果你在 Cloud Pro 中启用 Enterprise 插件，仍可免费获得最多 3 个活跃用户的访问权限，超出部分为每活跃用户每月 55 美元。
- **Cloud Advanced 套餐：** 包含最多 5 个活跃用户的 Enterprise 插件访问权限。之后每增加一个用户为 55 美元。

*最新套餐与定价详情请参阅*[*我们的定价页面*](https://grafana.com/pricing/?pg=grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started&plcmt=in-text)*。*

再次强调，所有 Enterprise 数据源插件都由 Grafana Labs 团队构建、维护与支持——这意味着与在内部自行构建和管理插件相比，总体拥有成本（TCO）显著更低。

## 安装与配置方面可以期待什么？

上手 Grafana Enterprise 数据源非常容易。

事实上，在 Grafana Cloud 实例上，它是一键安装，装完即可使用。插件安装后，你通过进入 **Connections > Data sources > Add data source** 来把它配置为一个数据源。然后选择你想连接的 Enterprise 插件，并在插件配置页上完成其余步骤，包括身份认证。

填完全部必填字段与步骤后，你可以保存并测试新数据源。系统会出现一条消息，确认你已成功连接。

更多细节，可参考你所安装的具体插件的文档。

## 在哪里可以了解更多？

我们有多项资源可用于深入了解 Grafana Enterprise 数据源插件，包括我们的[技术文档](https://grafana.com/docs/plugins/?pg=grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started&plcmt=in-text)与[这场网络研讨会](https://grafana.com/go/webinar/grafana-plugins-overview-and-demo/?pg=grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started&plcmt=in-text)，主讲人是 Grafana Labs 解决方案工程团队的 Christine Wang 与 Aengus Rooney。

上手 Enterprise 数据源插件最简单的方式是在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中。我们提供慷慨的永久免费额度，其中包含 3 个活跃用户的 Enterprise 数据源访问权限。如果你还没注册，[今天就免费注册吧！](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)

> 💡 **译注**：Enterprise 插件与 Grafana 自身的版本强绑定：即使你能拿到插件二进制，它的使用也受 Grafana Enterprise 许可或 Grafana Cloud 订阅约束。选型时需要区分三件事——插件是否开源（能否自建）、是否有官方支持（SLA 与升级路径）、以及在哪个套餐里计费（按活跃用户还是随许可包含）。这里的「活跃用户」指在计费周期内登录过 Grafana 的用户数，而不是你创建过的账号总数。

---

## 总结

**关键结论**

- Cloud Free Forever 套餐： 包含 Enterprise 插件访问权限，面向 3 个活跃用户免费
- Cloud Advanced 套餐： 包含最多 5 个活跃用户的 Enterprise 插件访问权限。之后每增加一个用户为 55 美元
- 这是因为我们完全致力于把 Grafana 打造成一个开放、可组合、可扩展的可观测性平台，服务于全球超过 2000 万用户

**行文脉络**

- 什么是 Grafana Enterprise 数据源插件？
- 目前有哪些 Enterprise 数据源插件可用？
- Grafana Enterprise 插件多少钱？
- 安装与配置方面可以期待什么？
- 在哪里可以了解更多？

*（本段由正文结构与核心要点自动整理。）*
