# 面向事故响应的 AI 诊断：Grafana IRM 中 Sift 的新特性

> 原文标题：AI-powered diagnostics for incident response: New Sift features in Grafana IRM
> 原文链接：https://grafana.com/blog/ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm/
> 发布日期：2024-02-22

---


## 核心要点

- 它会高亮 4xx 与 5xx 错误码升高的指标，既给出整体指标的图形化表示，也提供按 label 拆分的视图以便快速定位问题
- %3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)
- 其中最令人兴奋的是 Grafana OnCall 中新增的 Sift outgoing webhook
- 始终值得再检查一下表单上的 label —— Sift 在提供 cluster 与 namespace label 时效果最好，所以如果合适，务必加上它们
- 更具体地说，你必须加上 cluster 与 namespace label 才能触发调查

## 导读

[Sift](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=blog&plcmt=body-txt) 是 Grafana Cloud 中一个由机器学习驱动的诊断功能，SRE 与 DevOps 团队可以用它自动化事故调查中的例行部分，例如在日志中搜索新的错误、找出最近的部署、识别过载的 Kubernetes 节点。我们希望 Sift 能成为你调查的跳板，让你在看到告警或宣布事故时，有用的上下文已经摆在那里。（全文分 7 个小节展开。）

---

自从去年 [Sift 进入 public preview](https://grafana.com/blog/2023/09/14/announcing-sift-automated-system-checks-for-faster-incident-response-times-in-grafana-cloud/?pg=ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm&plcmt=in-text) 以来，我们一直在努力改进它。我们加入了许多很棒的新特性，包括新的首页、在 Grafana 中更多启动 Sift 调查的方式，以及一些放宽的约束 —— 让你可以调查并不运行在 Kubernetes 上的服务。我们很期待看到用户把这些新能力用起来，所以来看看近几个月我们做的一些最大改进。

## 让发起调查更容易

直到最近，Sift 调查只能由 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=blog&plcmt=body-txt) 触发，这限制了 Sift 的作用。过去几个月里我们加入了大量额外的方式来运行 Sift 调查，横跨 Grafana 内外。

其中最令人兴奋的是 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 中新增的 Sift outgoing webhook。这个 webhook 让你可以把一次新的 Sift 调查作为 OnCall 升级链（escalation chain）的一部分来触发，于是你可以对每一个告警组自动执行调查。Sift 甚至会把结果回写到告警组的 resolution notes，这样你在确认告警之前就能从 Slack 或 OnCall 里看到结果！

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

我们还让 Sift 调查可以从 Grafana 内的多个页面发起：你会在 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt)、仪表盘面板菜单、告警实例表、Grafana OnCall 告警组以及命令面板中看到按钮。这些入口让你基于当前页面触发 Sift 调查，并会尝试用来源处的查询或告警填充表单。

始终值得再检查一下表单上的 label —— Sift 在提供 `cluster` 与 `namespace` label 时效果最好，所以如果合适，务必加上它们。从下面的短视频可以看到，你可以从 Grafana 面板触发新的 Sift 调查。查询中使用的 label 会被直接填进表单。

## Sift 的新家

Sift 有了新首页！以前 Sift 只能在事故期间访问，现在 Sift 结果可以从侧边栏 **Alerts & IRM** > **Machine learning** > **Sift investigations** 进入。（你也可以用 Grafana 顶部的搜索功能找到 Sift。）此外，你可以用更新后的 Sift 首页创建新的调查，或查看任何已有或自动生成的调查。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

## Sift：不只是给 Kubernetes 用的

Sift 的第一版需要基于 Kubernetes 的 label 才能正常工作。更具体地说，你必须加上 `cluster` 与 `namespace` label 才能触发调查。现在不再是这样了，Sift 会针对任何 label 集合运行调查。不过，如果你运行在 Kubernetes 中，有些分析只在提供了 cluster 和/或 namespace 时才会执行，所以能提供就尽量提供！

谨慎选择你的 label：它们控制**范围（scope）**，能减少噪音、加快调查速度。创建调查时，请提供一组能标识你想调查的服务的 label。更多信息见 Sift 文档中的 [Label Management](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=blog&plcmt=body-txt#label-management) 一节。

## 可配置的检查

Sift 会尽量在不产生太多噪音的情况下调查问题，但有时它需要更多指引。Sift 首页新增的「Configuration」标签页让你定制 Sift 的运行方式 —— 无论是调整「某结果算不算有趣」的阈值、用不同配置多次运行同一项检查，还是完全禁用某些检查。

%3Aquality(90)%2F&w=3840&q=75)

## 针对 HTTP 服务的新检查

我们还在增加一项新检查：HTTP Error Series。这项检查旨在检测调查所属 cluster 与 namespace 内 HTTP 错误的增加。它会高亮 4xx 与 5xx 错误码升高的指标，既给出整体指标的图形化表示，也提供按 label 拆分的视图以便快速定位问题。

从下面的短视频可以看到，你可以下钻后立即用新的 HTTP error series 检查定位问题来源。

## 帮助关联事件的事故时间线

Sift 现在会跟踪触发调查的那个告警或 SLO 所关联的指标，并把该指标画在时间线面板上供快速参考。Sift 各项检查发现的事件随后作为 annotation 叠加在该指标上，便于在不同事件之间建立关联。例如，在下面这张截图里，一个显而易见的观察是：某类错误模式恰好与我们某个服务的 SLO 预算燃烧告警开始触发的时间完全一致！

%3Aquality(90)%2F&w=3840&q=75)

## 今天就开始用 Sift

即便有了这些新特性，我们对如何改进 Sift 仍有无数想法，包括更智能的 label 选择、为已有检查重构 UI，以及全新的检查 —— 帮助你更快解决事故、降低 MTTR。

今天就在 Grafana Cloud 中试试 Sift，看看它如何帮你自动化调查。Sift 在所有 Grafana Cloud 套餐中可用，无需额外费用。如果你想提供任何反馈，请在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm&plcmt=in-text) 的 #machine-learning channel 里联系我们。

下图把 Sift 的触发入口与它内部的检查流程画在一起：

```
 触发入口（过去只有 Grafana Incident）
 ┌──────────────┬──────────────┬──────────────┬──────────────┐
 │ Incident     │ OnCall       │ Explore /    │ 命令面板      │
 │              │ 升级链 webhook│ 面板/告警表  │              │
 └──────┬───────┴──────┬───────┴──────┬───────┴──────┬───────┘
        └──────────────┴──────────────┴──────────────┘
                              │ 传入一组 label（scope）
                              ▼
                 ┌────────────────────────────┐
                 │  Sift 调查                  │
                 │  ├── 日志中新出现的错误      │
                 │  ├── 最近的部署              │
                 │  ├── 过载的 K8s 节点         │
                 │  └── HTTP Error Series      │
                 │        （4xx/5xx 升高）      │
                 └─────────────┬──────────────┘
                               ▼
                 ┌────────────────────────────┐
                 │ 时间线：把发现叠成 annotation │
                 │ 在触发告警的指标曲线上展示     │
                 └─────────────┬──────────────┘
                               │
              ┌────────────────┴────────────────┐
              ▼                                 ▼
      Incident 里查看                  OnCall 告警组 resolution notes
                                       （Slack 里就能看到）
```

注意「label 决定 scope」这一点贯穿全图：它既是降噪手段，也是决定哪些检查能跑的前置条件。

> 💡 **译注**：Sift 这类工具的定位不是「自动定位根因」，而是「把例行排查动作预先跑完」。文中提到的检查项 —— 日志中新出现的错误、最近的部署、过载的节点 —— 恰好是值班工程师上手最先查的几件事，也是最容易自动化的几件事。它能压缩的是「从告警到拿到上下文」的时间，而不是「从上下文到根因」的判断。理解这个边界，才能判断该给 Sift 喂什么样的 label：label 越贴近「出问题的那个工作负载」，Sift 给出的上下文就越相关。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 它会高亮 4xx 与 5xx 错误码升高的指标，既给出整体指标的图形化表示，也提供按 label 拆分的视图以便快速定位问题
- %3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)
- 其中最令人兴奋的是 Grafana OnCall 中新增的 Sift outgoing webhook

**行文脉络**

- 让发起调查更容易
- Sift 的新家
- Sift：不只是给 Kubernetes 用的
- 可配置的检查
- 针对 HTTP 服务的新检查
- 帮助关联事件的事故时间线
- 今天就开始用 Sift

*（本段由正文结构与核心要点自动整理。）*
