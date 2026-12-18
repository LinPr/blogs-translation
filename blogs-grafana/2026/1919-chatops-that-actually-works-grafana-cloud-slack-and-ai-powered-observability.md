# 真正有效的 ChatOps：Grafana Cloud、Slack 与 AI 驱动的可观测性

> 原文标题：ChatOps that actually works: Grafana Cloud, Slack, and AI-powered observability
> 原文链接：https://grafana.com/blog/chatops-that-actually-works-grafana-cloud-slack-and-ai-powered-observability/
> 发布日期：2026-02-03

---


## 核心要点

- 参与 on-call 轮值
- 分配事故角色并管理事故工作流
- 在你的 stack 上启用 Grafana IRM，并且
- 在 Grafana Cloud 中被分配相应的 IRM 角色与权限
- 管理事故与 on-call 工作流（需具备相应 IRM 权限）

## 导读

参与 on-call 轮值；分配事故角色并管理事故工作流；在你的 stack 上启用 Grafana IRM，并且。全文分 1 个小节展开。

---

## 常见问题：Grafana Cloud app for Slack

**Grafana Cloud app for Slack 是什么？**

Grafana Cloud app for Slack 是一个把你的 Slack 工作区与 Grafana Cloud 账号连接起来的集成。它让团队可以直接在 Slack 中与可观测性数据、告警、事故工作流和 AI 辅助洞察交互。

**我在哪里能找到 Grafana Cloud app for Slack 的官方文档？**

关于如何开始使用 Grafana Cloud app for Slack 的详细说明，见[我们的文档页](https://grafana.com//docs/grafana-cloud/security-and-account-management/slack-integration/?pg=blog&plcmt=body-txt)。

**Grafana Assistant 在 Slack 里如何工作？**

Grafana Assistant 让你在 Slack 中通过 @Grafana 用自然语言提问。它可以拉取仪表盘、调查问题，并基于你的问题给出洞察。

**我如何用 Grafana Cloud app for Slack 管理事故？**

当你的 stack 启用了 Grafana Cloud IRM 时，你可以直接在 Slack 中管理事故。使用 slash 命令或自然语言提示，你可以声明并更新事故、自动创建与管理事故频道、分配角色、协调响应者、把问题升级给 on-call 用户或团队、跟踪事故状态与时间线等等。

**我必须先是 IRM 用户才能使用 Grafana Cloud app for Slack 吗？**

不需要。安装或使用 Grafana Cloud app for Slack 不要求你是 IRM 用户。任何人都可以用这个 Slack app 在 Slack 中与 Grafana Assistant（@Grafana）交互。不过，IRM 专属功能确实需要 IRM 访问权限。要使用以下能力：

- 声明与管理事故
- 参与 on-call 轮值
- 升级事故或呼叫用户
- 分配事故角色并管理事故工作流

你必须：

- 在你的 stack 上启用 Grafana IRM，并且
- 在 Grafana Cloud 中被分配相应的 IRM 角色与权限

更多信息见文档中[从 Slack 管理 on-call 与事故响应](https://grafana.com/docs/grafana-cloud/security-and-account-management/slack-integration/?pg=chatops-that-actually-works-grafana-cloud-slack-and-ai-powered-observability&plcmt=in-text#manage-on-call-and-incident-response-from-slack)一节。

**我可以在不用 AI 的情况下使用 Grafana Cloud app for Slack 吗？**

使用 Grafana Cloud app for Slack 时，AI 完全是可选的。只有当你选择通过 @Grafana 与 Grafana Assistant 交互时才会用到 AI。

你可以在完全不用任何 AI 功能的情况下使用 Slack app，用来：

- 管理事故与 on-call 工作流（需具备相应 IRM 权限）
- 使用 `/grafana` slash 命令

如果你不使用 Assistant（不 @Grafana）：

- 不会发生任何 AI 驱动的交互
- Slack app 就作为一个标准集成运行

**使用 Grafana Cloud app for Slack 有额外费用吗？**

Grafana Cloud app for Slack 包含在所有 Grafana Cloud 套餐中（包括免费层），安装或使用该 app 不会在你的 Grafana Cloud 账单上产生单独条目。

如果你已是 Grafana IRM 用户，通过 Slack 使用事故响应与 on-call 功能不产生额外费用。告警、通知以及 Slack 内的工作流本身都不额外收费。如果你不是现有 IRM 用户，则无法使用 Slack app 的事故响应功能。

在公开预览阶段，通过 Slack 使用 Grafana Assistant（@Grafana）不计入 Assistant 活跃使用量，因此可免费使用。

下图示意这个 Slack app 的两条使用路径及其权限要求：

```
              Slack 工作区
   ┌──────────────────────────────────────────┐
   │  /grafana 命令        @Grafana 提及      │
   │  （标准集成）         （AI 助手）        │
   └────────┬─────────────────────┬───────────┘
            │                     │
            │ 无需 AI             │ 预览期免费
            ▼                     ▼
   ┌──────────────────┐   ┌──────────────────┐
   │ 告警/看板链接    │   │ 自然语言查询     │
   │ 事故声明/升级    │   │ 拉看板/做调查    │
   │ （需 IRM 权限）  │   └──────────────────┘
   └──────────────────┘
```

> 💡 **译注**：这段 FAQ 里最容易误解的是"是否需要付费/是否有 AI"。两点值得记住：其一，Slack app 本身包含在所有套餐（含免费层），但**事故响应功能依赖栈上已启用 Grafana IRM 且你被授予相应 IRM 角色**——权限是硬门槛，费用不是；其二，只有当你在 Slack 里 @Grafana 时才会调用 AI，用 `/grafana` 命令执行的标准操作完全不经过 AI，这也是很多团队在合规审查时能放行的关键。

---

## 总结

**关键结论**

- 参与 on-call 轮值
- 分配事故角色并管理事故工作流
- 在你的 stack 上启用 Grafana IRM，并且

**行文脉络**

- 常见问题：Grafana Cloud app for Slack

*（本段由正文结构与核心要点自动整理。）*
