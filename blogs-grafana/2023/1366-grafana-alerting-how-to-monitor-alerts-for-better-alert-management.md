# Grafana Alerting：如何监控告警以做好告警管理

> 原文标题：Grafana Alerting: How to monitor alerts for better alert management
> 原文链接：https://grafana.com/blog/grafana-alerting-how-to-monitor-alerts-for-better-alert-management/
> 发布日期：2023-12-09

---


## 核心要点

- 随着 Grafana 10.2 发布，我们对 Grafana Alerting 做了一系列增强
- %3Aquality(90)%2F&w=3840&q=75)
- Grafana Alerting 中的 Insights 板块包含一个时间选择器，让用户指定可视化的首选时间范围，支持相对与绝对两种配置方式，提供了灵活性
- Insights 现已向所有 Grafana Cloud 用户开放，它提供告警规则与通知的统计等有价值的信息，帮助你监控告警数据并快速分析告警表现
- Grafana 管理的告警规则

## 导读

随着 [Grafana 10.2](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-2/?pg=blog&plcmt=body-txt) 发布，我们对 Grafana Alerting 做了一系列增强。这些更新包括推出 Insights —— Grafana Alerting 首页的一个新板块。Insights 现已向所有 Grafana Cloud 用户开放，它提供告警规则与通知的统计等有价值的信息，帮助你监控告警数据并快速分析告警表现。（全文分 3 个小节展开。）

---

你可以直接在改版后的 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 首页访问 Insights，该页面还包含一个专门的 Get started 板块。（注：现有的 Grafana Alerting 用户对 Get started 板块的内容应该不陌生，因为它包含了以前放在首页上所有 Grafana Alerting 入门信息。）

%3Aquality(90)%2F&w=3840&q=75)

Insights 展示一组预定义的 panel，帮助用户监控告警数据、发现关于其组织告警管理表现的关键趋势，并找出能解释「为什么会出问题」的模式。

## Grafana Alerting 中的 Insights：关键特性与子板块

Grafana Alerting 中的 Insights 板块包含一个时间选择器，让用户指定可视化的首选时间范围，支持相对与绝对两种配置方式，提供了灵活性。此外，用户可以在页面上启用自动刷新设置，以实时查看信息。

Insights 页面按子板块划分，依据数据源对 panel 分组。这有助于组织内容，也让用户更容易找到并理解每个子板块内的关联关系。

这 5 个子板块是：

- Grafana 管理的告警规则
- Grafana Alertmanager
- Mimir 管理的告警规则
- Mimir 管理的告警规则 —— 按规则组
- Mimir Alertmanager

我们逐个细看。

### 监控 Grafana 管理的告警规则

这个子板块帮助你监控 [Grafana 管理的告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=blog&plcmt=body-txt)，提供如下信息：

- 触发次数最多的告警规则实例
- 当前处于触发状态的告警规则数量
- 按状态划分的告警规则实例分布
- 当前处于活跃或暂停状态的告警规则数量
- 是否存在求值失败与漏掉的求值

%3Aquality(90)%2F&w=3840&q=75)

### 监控 Grafana Alertmanager

这个子板块给出 [Grafana Alertmanager](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alertmanager/?pg=blog&plcmt=body-txt) 的概览，提供：

- 按当前处于活跃、被抑制（silence 或 mute）、未处理三种状态划分的触发告警规则实例分布
- 关于系统中 silence 类型的信息

%3Aquality(90)%2F&w=3840&q=75)

### 监控 Mimir 管理的告警规则

这个子板块提供来自指定数据源的 [Mimir 管理的告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-mimir-loki-managed-rule/?pg=blog&plcmt=body-txt)的洞察，提供如下信息：

- 触发次数最多的告警规则
- 当前处于触发或 pending 状态的告警规则实例数量
- 是否存在求值失败与漏掉的求值

%3Aquality(90)%2F&w=3840&q=75)

### 监控 Mimir 管理的告警规则 —— 按规则组

这个子板块帮助你追踪来自指定数据源的 Mimir 管理的[告警规则组](https://grafana.com/docs/grafana/latest/alerting/manage-notifications/view-alert-groups/?pg=blog&plcmt=body-txt)，提供如下信息：

- 成功与失败的求值次数
- 求值间隔
- 组内告警规则数量
- 求值组内告警规则耗时
- 求值间隔中用于求值告警规则的百分比

%3Aquality(90)%2F&w=3840&q=75)

### 监控 Mimir Alertmanager

这个子板块给出指定数据源的 [Mimir Alertmanager](https://grafana.com/docs/mimir/latest/references/architecture/components/alertmanager/?pg=blog&plcmt=body-txt) 概览，提供如下信息：

- 按当前处于活跃、被抑制（silence 或 mute）、未处理三种状态划分的触发告警规则实例分布
- 关于系统中 silence 类型的信息
- 成功与失败的通知数量
- 你的 Alertmanager 配置是否无效

%3Aquality(90)%2F&w=3840&q=75)

## 收集你的反馈

当你开始使用 Insights 里的这些 panel 时，我们想知道哪些对你有用、哪些没用，以便持续改进它们。

要提供反馈，只需点击 panel 右上角的菜单按钮，选择 **Rate this panel**。这会弹出一个窗口，你可以在其中告诉我们该 panel 是否有用。感谢你的输入！

%3Aquality(90)%2F&w=3840&q=75)

## 进一步了解 Grafana Alerting 中的告警管理

Grafana Alerting 中新的 Insights 标签是盯着系统状态、了解你组织在告警管理方面表现的好用工具。它简化了监控，并提供实用的可视化，让你更容易识别与处理问题。

Insights 是我们为 Grafana Alerting 增加的若干特性之一，目的是让用户对其告警数据拥有更多可见性。例如今年早些时候，我们推出了[告警状态历史系统](https://grafana.com/blog/2023/07/10/how-we-improved-grafanas-alert-state-history-to-provide-better-insights-into-your-alerting-data/?pg=grafana-alerting-how-to-monitor-alerts-for-better-alert-management&plcmt=in-text)，利用 Grafana Loki 的查询能力帮助你分析告警行为并创建相关 dashboard。

想进一步了解 Grafana Alerting，请查看我们的[技术文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)。

下图示意 Insights 的五个子板块与它们各自回答的问题：

```
  Insights（时间选择器 + 自动刷新）
  ┌────────────────────────────────────────────────────────────┐
  │ ① Grafana 管理的告警规则                                    │
  │    哪些规则触发最多？有多少在 firing？有求值失败吗？           │
  ├────────────────────────────────────────────────────────────┤
  │ ② Grafana Alertmanager                                     │
  │    firing 实例里有多少活跃 / 被 silence / 未处理？            │
  ├────────────────────────────────────────────────────────────┤
  │ ③ Mimir 管理的告警规则                                      │
  │    同 ①，但数据源来自 Mimir 侧的 rule evaluation             │
  ├────────────────────────────────────────────────────────────┤
  │ ④ Mimir 管理的告警规则 —— 按规则组                           │
  │    组级视角：求值耗时 / 间隔 / 占用比例的饱和度               │
  ├────────────────────────────────────────────────────────────┤
  │ ⑤ Mimir Alertmanager                                       │
  │    同 ②，外加通知成功失败数、配置是否非法                     │
  └────────────────────────────────────────────────────────────┘
      ▲                                    ▲
      │                                    │
   「规则层」                          「路由层」
   （算得对不对、快不快）              （发没发出去、有没有被压）
```

前四个板块看「产生告警的那一侧」，后两个看「处理并发送告警的那一侧」；排查时先判断是哪一侧的问题，再进去看对应面板。

> 💡 **译注**：Grafana 管理的告警规则与 Mimir 管理的告警规则走的是两条完全不同的求值路径。前者在 Grafana 自己进程内求值，用 Grafana Alertmanager 路由；后者把规则下推到 Mimir（或 Loki）的 ruler 组件里求值，由 Mimir Alertmanager 路由，Grafana 只负责展示。这也是 Insights 要分五个子板块的原因 —— 两边的指标来自不同数据源，指标名与 label 都不通用，混在一张 panel 里看没有意义。

*Grafana Alerting 可用于 Grafana OSS、Grafana Enterprise 或 Grafana Cloud。最省事的上手方式是 Grafana Cloud 慷慨的永久免费套餐。[现在就免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 随着 Grafana 10.2 发布，我们对 Grafana Alerting 做了一系列增强
- %3Aquality(90)%2F&w=3840&q=75)
- Grafana Alerting 中的 Insights 板块包含一个时间选择器，让用户指定可视化的首选时间范围，支持相对与绝对两种配置方式，提供了灵活性

**行文脉络**

- Grafana Alerting 中的 Insights：关键特性与子板块
- 收集你的反馈
- 进一步了解 Grafana Alerting 中的告警管理

*（本段由正文结构与核心要点自动整理。）*
