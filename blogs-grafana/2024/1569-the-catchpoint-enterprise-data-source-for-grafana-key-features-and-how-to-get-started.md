# Grafana 的 Catchpoint Enterprise 数据源：核心特性与上手指南

> 原文标题：The Catchpoint Enterprise data source for Grafana: key features and how to get started
> 原文链接：https://grafana.com/blog/the-catchpoint-enterprise-data-source-for-grafana-key-features-and-how-to-get-started/
> 发布日期：2024-09-12

---


## 核心要点

- - Catchpoint 是一家领先的 IPM 平台，为你的基础设施、应用与用户体验提供全面的洞察
- Catchpoint 数据源让你实时监控互联网栈的性能与可用性，包括 Web 应用及其底层资源，从而能快速识别并处理潜在问题，避免它们影响用户
- Grafana 的 Catchpoint Enterprise 数据源插件提供一系列特性以增强你的监控体验，包括
- 自定义查询：使用 SLO、RUM 与 Test 三种查询类型创建自定义查询，从 Catchpoint 取出你确切需要的服务水平目标、真实用户监控与性能测试数据

## 导读

今年早些时候，我们很高兴宣布 Catchpoint 现已作为 Enterprise 数据源提供给 Grafana！（全文分 5 个小节展开。）

---

今年早些时候，我们很高兴宣布 Catchpoint 现已作为 Enterprise 数据源提供给 Grafana！

随着 [Catchpoint Enterprise 数据源](https://grafana.com/solutions/catchpoint/visualize/?pg=blog&plcmt=body-txt)的 public preview 版本发布，你可以把 Catchpoint 强大的数字体验监控（Digital Experience Monitoring，DEM）与互联网性能监控（Internet Performance Monitoring，IPM）能力无缝带入 Grafana 仪表盘，增强你实时可视化与分析性能指标的能力。

继续阅读，了解更多关于在 Grafana 中可视化 Catchpoint 数据、该数据源的核心特性，以及如何开始安装。你也可以在下方视频中查看该数据源的演示。

## Catchpoint 是什么？

[Catchpoint](https://www.catchpoint.com/) 是一家领先的 IPM 平台，为你的基础设施、应用与用户体验提供全面的洞察。借助 Catchpoint，你可以监控整个数字生态、识别性能瓶颈，并确保最佳的性能与可用性。

## 为什么要把 Catchpoint 与 Grafana 集成？

把 Catchpoint 与 Grafana 集成，为你的监控与可视化工具箱增添了新的维度。以下是一些关键收益：

### 统一监控

借助 Grafana 的 Catchpoint Enterprise 数据源，你可以把性能数据集中到一处。把 Catchpoint 的详细指标与 Grafana 中的其他数据源结合，获得对数字体验的整体视图。

### 增强的可视化

利用 Grafana 强大的可视化能力，创建动态、可交互的仪表盘。用各种 panel 可视化 Catchpoint 数据，自定义视图，并对性能指标获得更深的洞察。

### 实时分析

Catchpoint 数据源让你实时监控互联网栈的性能与可用性，包括 Web 应用及其底层资源，从而能快速识别并处理潜在问题，避免它们影响用户。

## 核心特性

Grafana 的 Catchpoint Enterprise 数据源插件提供一系列特性以增强你的监控体验，包括：

- **自定义查询**：使用 `SLO`、`RUM` 与 `Test` 三种查询类型创建自定义查询，从 Catchpoint 取出你确切需要的服务水平目标、真实用户监控与性能测试数据。
- **全面的指标**：访问广泛性能指标，包括可用性、响应时间等。
- **告警**：基于 Catchpoint 数据在 Grafana 中设置告警，及时了解关键问题。

## 上手

Catchpoint 数据源在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中可用，包括我们慷慨的[永久免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。要上手，请遵循我们的[技术文档](https://grafana.com/docs/plugins/grafana-catchpoint-datasource/latest/?pg=the-catchpoint-enterprise-data-source-for-grafana-key-features-and-how-to-get-started&plcmt=in-text)，其中详细说明了如何安装插件、配置数据源并创建你的第一个仪表盘。

## 加入社区

我们很期待看到你如何用 Catchpoint 数据源增强你的监控能力。加入我们的[社区论坛](https://community.grafana.com/?pg=the-catchpoint-enterprise-data-source-for-grafana-key-features-and-how-to-get-started&plcmt=in-text)参与讨论，分享你的经验、洞察与反馈。我们期待听到你的声音——也请继续关注未来的更多更新与增强！

*上手我们的 Enterprise 数据源插件最简单的方式是在* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**。我们提供慷慨的永久免费额度，包含供 3 个活跃用户访问 Enterprise 数据源的权限。如果你还没注册，* *[今天就免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 Catchpoint 数据进入 Grafana 的通路与三种查询类型：

```
  Catchpoint 平台（IPM / DEM）
  ┌───────────────────────────────────────────────────────────────┐
  │  · 合成测试节点（Test）    · 真实用户监控（RUM）              │
  │  · 服务水平目标（SLO）     · 可用性 / 响应时间等指标          │
  └───────────────────────────┬───────────────────────────────────┘
                              │  Catchpoint API
                              ▼
  Grafana
  ┌───────────────────────────────────────────────────────────────┐
  │  Catchpoint Enterprise 数据源插件                             │
  │    query type 三选一：                                        │
  │      ┌────────┬──────────────────────────────────────────────┐│
  │      │ SLO    │ 服务水平目标达成情况                         ││
  │      ├────────┼──────────────────────────────────────────────┤│
  │      │ RUM    │ 真实用户会话/页面性能数据                    ││
  │      ├────────┼──────────────────────────────────────────────┤│
  │      │ Test   │ 合成监测测试结果（可用性、响应时间）         ││
  │      └────────┴──────────────────────────────────────────────┘│
  │                                                               │
  │  查询结果 ──┬──▶ Panel 可视化（时序 / 表格 / 状态…）          │
  │            └──▶ Alerting 规则（基于 Catchpoint 数据告警）      │
  │                                                               │
  │  ← 同时可与其他数据源（Prometheus / Loki …）混合，形成        │
  │     「统一监控」视图                                          │
  └───────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：Catchpoint 属于 **DEM/IPM**（数字体验监控 / 互联网性能监控）这一品类，它和你在集群内部署的指标、日志、追踪是互补的：内部遥测告诉你服务自己觉得怎么样，而 Catchpoint 这类外部探针是从**真实互联网出口**和**真实用户浏览器**这两个「最后一公里」位置去观测——CDN、DNS、BGP 路由、第三方脚本这些你控制不了却最容易出问题的环节，只有从外部看才看得见。文中提到的三种查询类型正好对应这类外部观测的三个来源：`Test` 是合成监测（主动拨测）、`RUM` 是真实用户监控（被动采集）、`SLO` 则是把前两者转成业务可读的服务水平目标。注意该数据源是 **Enterprise 插件**，OSS 版 Grafana 无法加载，需要 Grafana Enterprise 授权或 Grafana Cloud 账号（免费套餐含 3 个活跃用户的使用额度）。

---

## 总结

**关键结论**

- - Catchpoint 是一家领先的 IPM 平台，为你的基础设施、应用与用户体验提供全面的洞察
- Catchpoint 数据源让你实时监控互联网栈的性能与可用性，包括 Web 应用及其底层资源，从而能快速识别并处理潜在问题，避免它们影响用户
- Grafana 的 Catchpoint Enterprise 数据源插件提供一系列特性以增强你的监控体验，包括

**行文脉络**

- Catchpoint 是什么？
- 为什么要把 Catchpoint 与 Grafana 集成？
- 核心特性
- 上手
- 加入社区

*（本段由正文结构与核心要点自动整理。）*
