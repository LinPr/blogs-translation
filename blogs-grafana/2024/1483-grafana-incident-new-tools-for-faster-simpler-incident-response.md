# Grafana Incident：让事故响应更快、更简单的新工具

> 原文标题：Grafana Incident: new tools for faster, simpler incident response
> 原文链接：https://grafana.com/blog/grafana-incident-new-tools-for-faster-simpler-incident-response/
> 发布日期：2024-05-07

---


## 核心要点

- 你对事故的初始响应，会在很大程度上决定你解决问题的速度
- 例如，在一次重大系统中断中，Sift 可以隔离并诊断错误模式或 Kubernetes 容器故障，让团队立刻启动修复工作
- 这不仅加快了响应时间，也显著减少了系统停机
- Slack 附件上传（Slack Attachment Uploads）这类功能允许团队仅仅通过回复一个机器人 emoji，就把关键消息与文件直接附加到事故时间线
- 在 Grafana Labs，我们致力于帮助团队大幅改善事故（incident）的管理与响应方式

## 导读

在 Grafana Labs，我们致力于帮助团队大幅改善事故（incident）的管理与响应方式。通过 [Grafana Incident Response & Management (IRM)](https://grafana.com/products/cloud/irm/?pg=grafana-incident-new-tools-for-faster-simpler-incident-response&plcmt=in-text)，我们提供工具来赋能团队、简化流程并提升事故管理策略的成效——同时我们也在不断寻找把方案做得更好的方法。（全文分 5 个小节展开。）

---

这一战略的核心组件是 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=grafana-incident-new-tools-for-faster-simpler-incident-response&plcmt=in-text)，它消除了事故管理中繁琐的任务，好让你专注于更快地真正解决问题。我们在两年前推出 Grafana Incident，此后做了大量改进。本文中，我们想重点介绍一些近期创新——它们重塑了我们的事故管理方式——并简要预览接下来会有什么，让你的团队为未来的挑战做好充分准备。

下图示意 Grafana IRM 套件中各服务在事故生命周期里的分工：

```
   告警产生            事故协作             事后复盘
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│Grafana       │   │Grafana       │   │文档 / 时间线 │
│Alerting      │──▶│Incident      │──▶│OpenAI 摘要   │
│Grafana SLOs  │   │(声明/协作)   │   │             │
└──────┬───────┘   └──────┬───────┘   └──────────────┘
       │                  │
       │ 通知/升级         │ 诊断
       ▼                  ▼
┌──────────────┐   ┌──────────────┐
│Grafana OnCall│   │Sift          │
│(值班/升级链) │   │(ML 诊断助手) │
└──────────────┘   └──────────────┘
```

IRM 并非单一产品，而是一组互相集成的服务；本篇文章的重点就是把它们更紧密地缝合起来。

## 用 Sift 调查实现快速响应

你对事故的初始响应，会在很大程度上决定你解决问题的速度。Sift 是 Grafana Cloud 中的诊断助手，它利用 [Grafana Machine Learning](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/?pg=grafana-incident-new-tools-for-faster-simpler-incident-response&plcmt=in-text) 快速筛过数据，实时识别问题并排序。例如，在一次重大系统中断中，Sift 可以隔离并诊断错误模式或 Kubernetes 容器故障，让团队立刻启动修复工作。这不仅加快了响应时间，也显著减少了系统停机。[了解 Sift 调查](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/manage/sift/?pg=grafana-incident-new-tools-for-faster-simpler-incident-response&plcmt=in-text)。

## 通过 Grafana OnCall 简化事故协作

Grafana IRM 实际上是一组服务的集合（Grafana Alerting、Grafana Incident、Grafana OnCall、Grafana SLOs），我们一直在努力更好地集成这些工具。例如，我们把 Grafana Incident 与 Grafana OnCall 配对，以改善事故期间的团队协同。

这样，相关团队成员可以按照各自的可用性与偏好的联系方式被自动通知。当关键问题出现时，该特性确保合适的人员——例如值班的数据库工程师——被迅速拉进沟通链路，促成更高效的解决过程。[进一步了解如何添加参与人](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/manage/add-participants/?pg=grafana-incident-new-tools-for-faster-simpler-incident-response&plcmt=in-text)。

## 通过 OpenAI 集成实现 AI 驱动的摘要

OpenAI 集成会自动生成简洁、可执行的事故摘要。这种分析不仅能快速抓住事故要点，也能帮助团队在记录与沟通事故影响时确保不遗漏关键细节。[了解 OpenAI 集成](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/configure/integrations/configure-open-ai/?pg=grafana-incident-new-tools-for-faster-simpler-incident-response&plcmt=in-text)。

## 沟通与报告能力的增强

事故期间，清晰、简洁的沟通至关重要。当你在努力让服务重新上线时，最不希望发生的就是重要消息或交接被遗漏。因此我们做了增强，以改善事故期间的沟通流。

Slack 附件上传（Slack Attachment Uploads）这类功能允许团队仅仅通过回复一个机器人 emoji，就把关键消息与文件直接附加到事故时间线。这确保所有相关信息集中且可访问，简化了记录过程。[用 Slack 简化记录](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/configure/integrations/configure-slack/?pg=grafana-incident-new-tools-for-faster-simpler-incident-response&plcmt=in-text#manage-slack-attachments)。

此外，直接从 Grafana OnCall 告警或任意 Grafana 面板声明事故的能力，是一个改变游戏规则的功能：团队一旦检测到异常，就能立即启动响应。这种快速声明能力确保潜在问题在升级之前就被处理，从而维持运行连续性、把影响降到最小。

## 即将到来的创新

随着 Grafana Incident 不断演进，我们的路线图上有若干令人期待的特性，用于改善团队管理与响应事故的方式。以下只是我们目前正在推进的一部分更新：

- **事故类型与私有事故。** 我们正在扩展能力，加入私有事故（private incident），以增强安全性与保密性。这能让团队更安全地处理敏感数据，并支持需要隐私的事故类型，例如安全泄露。这些私有事故可以配置特定的可见性设置，确保敏感信息保持机密。
- **事故阶段（Incident phases）。** 可自定义的事故阶段让团队能按各自的运营规程定义并管理事故的每个阶段。这种灵活性确保我们的工具与你的内部流程对齐，使事故管理与现有工作流更自然地融合。
- **Grafana OnCall 与 Grafana Incident 共用单一 Slack App。** 为简化使用体验，我们正把两款工具的 Slack 应用合并为一个。这一集成将简化你在 Slack 环境中对工具的安装与维护，降低复杂度并改善团队间的信息流转。
- **Flow Labels。** 我们计划加入从 Grafana OnCall 告警组到事故的标签自动同步。该特性有助于在事故全生命周期中保持连续性与上下文，确保告警升级为事故时所有相关数据被自动带过去。
- **Grafana IRM 移动 App 中的事故功能。** 我们的移动能力正在扩展，将包含完整的事故管理功能，让响应者能直接在移动设备上管理事故。这确保团队成员即使不在工位也能及时响应事故，这对维持高可用与快速响应至关重要。
- **在 Grafana OnCall 升级链中自动声明事故。** 我们计划实现把事故自动声明作为 Grafana OnCall 升级流程的一部分。这将提供从告警到事故管理的无缝过渡，帮助团队更快动员、带着更多上下文行动，缩短响应时间与潜在损失。

我们对未来充满期待，同时我们也邀请你现在就去探索这些已经可用的新特性，并把它们整合进你的事故管理策略。随着我们在不断变化的技术格局中持续演进平台，请继续关注更多更新与洞见。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Sift 是 Grafana Cloud 中的自动化调查（investigation）能力，它在事故发生时自动对相关指标、日志、trace 做异常检测与相关性分析，把「最可疑的几个信号」排到前面，而不是让人一条条翻看。它属于「诊断辅助」而非「自动修复」：目标是缩短从「知道出事了」到「知道大概哪里出事了」的这段时间。

---

## 总结

**关键结论**

- 你对事故的初始响应，会在很大程度上决定你解决问题的速度
- 例如，在一次重大系统中断中，Sift 可以隔离并诊断错误模式或 Kubernetes 容器故障，让团队立刻启动修复工作
- 这不仅加快了响应时间，也显著减少了系统停机

**行文脉络**

- 用 Sift 调查实现快速响应
- 通过 Grafana OnCall 简化事故协作
- 通过 OpenAI 集成实现 AI 驱动的摘要
- 沟通与报告能力的增强
- 即将到来的创新

*（本段由正文结构与核心要点自动整理。）*
