# 事故响应与值班管理合一：隆重推出 Grafana Cloud IRM

> 原文标题：Incident response and on-call management in one app: Introducing Grafana Cloud IRM
> 原文链接：https://grafana.com/blog/oncall-management-incident-response-grafana-cloud-irm/
> 发布日期：2025-03-12

---


## 核心要点

- 该应用还为 Grafana Cloud IRM 提供全新的统一首页，把 alert group 与 incident 放在同一个视图中
- 这为不久的将来提供更一致的用户体验打下基础，例如单一 webhook 系统、OnCall 与 Incident 中的单一集成，以及统一的洞察
- 在 Grafana Labs，我们始终在寻找办法，开发出能为用户提供最佳工具的产品，帮他们日常理解自己的系统
- 中构建了 OnCall 与 Incident，让响应与修复事故更轻松——而且全都建立在大家熟悉并喜爱的 Grafana Dashboard 之上
- 全新的统一 Grafana Cloud IRM 应用将于本月在所有 Grafana Cloud 环境中推出

## 导读

在 Grafana Labs，我们始终在寻找办法，开发出能为用户提供最佳工具的产品，帮他们日常理解自己的系统。我们在全托管可观测性平台 Grafana Cloud 中构建了 OnCall 与 Incident，让响应与修复事故更轻松——而且全都建立在大家熟悉并喜爱的 Grafana Dashboard 之上。我们深知这两个工具之间顺畅的体验能让响应者快速理解系统的复杂性，并迅速行动恢复稳定。所以我们很高兴宣布，我们把 OnCall 与 Incident 应用合并为统一的 Grafana Cloud IRM 应用与 UI，并在今天芝加哥的 [ObservabilityCON on the Road](https://grafana.com/events/observabilitycon-on-the-road/?pg=blog&plcmt=body-txt) 上正式发布。（全文分 2 个小节展开。）

---

对于 Grafana OnCall（Cloud）和/或 Grafana Incident 的现有用户，服务不会中断，也不会丢失任何数据。全新的统一 Grafana Cloud IRM 应用将于本月在所有 Grafana Cloud 环境中推出。

> ## Grafana OnCall OSS 的未来
>
> 作为这些变更的一部分，OSS 项目 Grafana OnCall（grafana/oncall）自今日（2025-03-11）起进入只读的维护模式，并将在 2026-03-24 被归档。Grafana OnCall（OSS）将保持完全开源，采用 AGPLv3 许可。不过，除关键 bug 修复与安全修复之外，我们不再为该项目做贡献。用于通过 Grafana Cloud 发送通知的 [Cloud Connection 功能](https://grafana.com/docs/oncall/latest/set-up/open-source/?pg=oncall-management-incident-response-grafana-cloud-irm&plcmt=in-text#cloud-connection-update) 也将于 2026-03-24 关闭，因此 Grafana OnCall（OSS）用户需要为短信、电话与推送通知迁移到其他服务。更多信息请参考 [Grafana OnCall OSS 公告博客](https://grafana.com/blog/2025/03/11/grafana-oncall-maintenance-mode?pg=oncall-management-incident-response-grafana-cloud-irm&plcmt=in-text) 与[通知文档](https://grafana.com/docs/oncall/latest/manage/notify?pg=blog&plcmt=body-txt)。

## Grafana Cloud IRM 有什么新东西

![](https://grafana.com/media/blog/2025/03/grafana-irm/grafana-irm-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

有了 Grafana Cloud IRM 应用，你在 OnCall 与 Incident 之间会拥有一致的用户体验，从而更好地做事故响应与管理。该应用还为 Grafana Cloud IRM 提供全新的统一首页，把 alert group 与 incident 放在同一个视图中。

这为不久的将来提供更一致的用户体验打下基础，例如单一 webhook 系统、OnCall 与 Incident 中的单一集成，以及统一的洞察。

Grafana Cloud IRM 应用会出现在左侧面板中，与其他 Grafana Cloud 方案并列。在接下来的一个月里，我们会继续在面板中显示旧版 OnCall 与 Incident 应用，并附上通知引导用户前往新的统一 IRM 应用。现有链接也将继续可用，会重定向到 IRM 应用中的同一页面。

![](https://grafana.com/media/blog/2025/03/grafana-irm/grafana-irm-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

通过把 OnCall 与 Incident 的应用和代码库合并进统一的 Grafana Cloud IRM 应用，我们消除了用户在管理两个独立应用时可能遇到的重复。这一举措也让我们的开发团队跑得更快，帮他们为用户提供更好的体验。

总体而言，这套统一的 IRM 方案让你能在 Grafana Cloud 可观测性栈旁边，整合、定制并自动化事故响应与管理的核心组件，从而获得更快的响应速度。

> 💡 **译注**：IRM 是 Incident Response & Management 的缩写。在这次合并之前，Grafana Cloud 里"OnCall"负责告警路由与值班排班，"Incident"负责事故本身的生命周期（声明事故、拉作战室、记录时间线、复盘），两者通过集成打通但各有各的 UI 与配置。合并的动机不是新增功能，而是消除"同一个 webhook 要配两遍""同样的事故在两个地方各有一份视图"这类重复。

下图示意合并前后的结构变化：

```
   合并前（两个 App、两套代码）              合并后（一个 App）
 ┌──────────────┐  ┌──────────────┐      ┌───────────────────────┐
 │ OnCall(Cloud)│  │ Incident     │      │ Grafana Cloud IRM     │
 │  ├ 告警路由  │  │  ├ 事故声明  │      │  ├ 告警路由/值班表    │
 │  ├ 值班表    │  │  ├ 作战室    │      │  ├ 事故声明/作战室    │
 │  └ 通知渠道  │  │  └ 时间线    │      │  ├ 时间线             │
 └──────┬───────┘  └──────┬───────┘      │  ├ 统一首页视图       │
        │ 集成打通        │              │  └ 单一 webhook 系统  │
        └────────┬────────┘              └───────────┬───────────┘
                 ▼                                   ▼
          两套配置、两份视图                  一套配置、一份视图
```

## 进一步了解 Grafana Cloud IRM

如果你想了解更多信息，可以在我们 Grafana Labs 社区 Slack 的 [#grafana-irm 频道](https://grafana.slack.com/archives/C08GTBY3MNX)联系我们，或联系你的客户经理。你也可以参考 [Grafana Cloud IRM 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/?pg=blog&plcmt=body-txt)。

我们相信这样一个世界：事故并不可怕——它们是了解系统中令人意外之处、并在团队之间分享专业知识的机会。我们很自豪能展示我们为此迈出的这些步伐。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手事故响应与管理最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&redirectPath=irm&plcmt=in-text)**！*

---

## 总结

**关键结论**

- 该应用还为 Grafana Cloud IRM 提供全新的统一首页，把 alert group 与 incident 放在同一个视图中
- 这为不久的将来提供更一致的用户体验打下基础，例如单一 webhook 系统、OnCall 与 Incident 中的单一集成，以及统一的洞察
- 在 Grafana Labs，我们始终在寻找办法，开发出能为用户提供最佳工具的产品，帮他们日常理解自己的系统

**行文脉络**

- Grafana Cloud IRM 有什么新东西
- 进一步了解 Grafana Cloud IRM

*（本段由正文结构与核心要点自动整理。）*
