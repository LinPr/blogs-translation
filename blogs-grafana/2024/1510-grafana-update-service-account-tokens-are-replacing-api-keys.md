# Grafana 更新：Service account token 正在取代 API key

> 原文标题：Grafana update: Service account tokens are replacing API keys
> 原文链接：https://grafana.com/blog/grafana-update-service-account-tokens-are-replacing-api-keys/
> 发布日期：2024-06-13

---


## 核心要点

- 2024 年 11 月 30 日前： 依赖通过自动化配置 API key 的开发者，应按照 Grafana 9.1 起提供的指南迁移到 SAT
- 从 Grafana 9.1 起就有一条详细的迁移路径可从 API key 迁移到 SAT，我们鼓励开发者在 2024 年 12 月 31 日前完成过渡，以避免工作流中断
- 在迁移过程中，如果你需要更多时间，我们建议把 Terraform 版本固定在 <v2.19.0
- 2025 年 1 月 31 日前： 我们会把所有剩余的 API key 自动迁移为 SAT，并移除 API key 端点。任何依赖 API key 配置的自动化都将停止工作
- 1. 所有已有的 API key 都会继续正常工作，我们会在 2025 年 1 月把它们迁移为 SAT；对于用 API key 认证的 API 调用方，无需任何操作

## 导读

2024 年 11 月 30 日前： 依赖通过自动化配置 API key 的开发者，应按照 Grafana 9.1 起提供的指南迁移到 SAT；从 Grafana 9.1 起就有一条详细的迁移路径可从 API key 迁移到 SAT，我们鼓励开发者在 2024 年 12 月 31 日前完成过渡，以避免工作流中断；在迁移过程中，如果你需要更多时间，我们建议把 Terraform 版本固定在 <v2.19.0。全文分 2 个小节展开。

---

> **TL;DR**
>
> - 所有**已有的 API key** 都会继续正常工作。
> - Grafana Terraform provider 的 `api_key` 资源已在 v3 中移除。
> - 那些**通过脚本或 Terraform 等配置工具来创建 API key** 的自动化流程，需要迁移为使用 service account token。

增强安全性并提供灵活的访问控制，一直是 Grafana 的核心使命之一。为配合这些努力，我们在 Grafana 9.1 中让 service account 正式可用（GA）。

service account 本质上是模拟 Grafana 用户的「机器账号」，用于运行自动化工作负载——例如每天统计 Grafana 中数据源的数量，或用 Terraform 配置告警。这些任务运行在 Grafana 之外的脚本或服务中，需要与 Grafana 的 API 交互。

service account 被用于应用认证之后，促使我们重新评估 API key 的使用——长期以来，API key 一直是 Grafana API 的主要认证方式。

在整体评估 Grafana 中的机器对机器交互后，我们发现同时支持 API key 与 service account 会扩大安全面，并带来额外的运维成本。

**因此，我们正在弃用 API key，以便把精力集中在支持 Grafana 中的 service account 上。**

今后，机器对机器认证将通过 service account token（SAT）进行。相比传统 API key，SAT 提供更强的安全性，并对认证与数据访问提供更细粒度的控制。

下图示意两种认证方式的演进路径：

```
  旧模型（API key）                    新模型（service account）
  ┌────────────────────┐              ┌──────────────────────────────┐
  │  API key           │              │  Service account             │
  │  • 单一角色（Admin/│              │  • 绑定组织与角色            │
  │    Editor/Viewer） │              │  • 可分配固定角色            │
  │  • 无过期概念      │              │  • 多个 token 并存           │
  │  • 无法审计到人    │              │  • 可设有效期、可轮换        │
  └─────────┬──────────┘              └──────────────┬───────────────┘
            │                                        │
            ▼                                        ▼
  ┌───────────────────────────────────────────────────────────────┐
  │                  Grafana HTTP API                             │
  └───────────────────────────────────────────────────────────────┘
            ▲                                        ▲
            │ 2025 年 1 月起自动迁移                  │
            └──────────── 现有 key ───────────────────┘
```

## 如何从 API key 迁移到 service account

我们已尽力确保从 API key 到 service account 的过渡对开发者尽可能平滑。

有两种不同的用例需要考虑：

1. 所有**已有的 API key** 都会继续正常工作，我们会在 2025 年 1 月把它们迁移为 SAT；对于用 API key 认证的 API 调用方，无需任何操作。
2. 那些**通过脚本或 Terraform 等工具创建 API key** 的自动化流程，需要迁移为使用 service account token。

从 Grafana 9.1 起就有一条[详细的迁移路径](https://grafana.com/docs/grafana/latest/administration/api-keys/?pg=grafana-update-service-account-tokens-are-replacing-api-keys&plcmt=in-text#migrate-api-keys-to-grafana-service-accounts)可从 API key 迁移到 SAT，我们鼓励开发者在 2024 年 12 月 31 日前完成过渡，以避免工作流中断。

下面是 Grafana 中 API key 弃用的详细时间线：

- **2024 年 8 月 31 日前：** 将无法再创建新的 API key。
- **2024 年 11 月 30 日前：** 依赖**通过自动化配置 API key** 的开发者，应按照 Grafana 9.1 起提供的指南迁移到 SAT。
- **2025 年 1 月 31 日前：** 我们会把所有剩余的 API key 自动迁移为 SAT，并移除 API key 端点。**任何依赖 API key 配置的自动化都将停止工作。**

Grafana Terraform provider 的 `api_key` 资源已在 [v3.0.0](https://github.com/grafana/terraform-provider-grafana/releases/tag/v3.0.0) 中移除。在迁移过程中，如果你需要更多时间，我们建议把 Terraform 版本固定在 <v2.19.0。

下面是 Grafana Terraform 资源的迁移指南：

- **到 3.0 版本：** 我们会从 Grafana Terraform provider 中移除 `api_key` 资源。
- **固定到 2.19 版本：** 这样会遵循上面列出的 Grafana API key 弃用详细时间线。

## 进一步了解 Grafana 中的 service account

service account 与 SAT 增强了安全性，并让 Grafana 内的访问控制更灵活。这是因为 service account 与 API key 不同，支持细粒度的、基于角色的访问控制（RBAC）。要了解更多并了解如何设置 service account，请查看我们的 [service account 文档](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=grafana-update-service-account-tokens-are-replacing-api-keys&plcmt=in-text)。

在 Grafana 11——我们在 GrafanaCON 2024 上发布的开源可视化工具最新大版本——中，我们还推出了[安全地扩展](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=grafana-update-service-account-tokens-are-replacing-api-keys&plcmt=in-text#easier-to-manage-at-scale)组织内 Grafana 的新方式。想了解所有最新功能的完整演示，请查看「[Grafana 11 深度解析](https://grafana.com/about/events/grafanacon/2024/grafana-11-deep-dive/?pg=grafana-update-service-account-tokens-are-replacing-api-keys&plcmt=in-text)」GrafanaCON 演讲，现已可点播观看。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：这里最容易踩的坑是把「API key 弃用」理解成「所有 key 立刻失效」。实际上**调用方不受影响**——现有 key 会照常工作，并在 2025 年 1 月被后台自动换成 SAT；真正需要改的是**创建方**，也就是 Terraform、Ansible、CI 脚本里那些 `POST /api/auth/keys` 的逻辑。如果你的 Terraform 用到 `grafana_api_key` 资源，升级到 provider v3 会直接报错，所以要么固定在 v2.19，要么改成 `grafana_service_account` + `grafana_service_account_token` 两个资源。

---

## 总结

**关键结论**

- 2024 年 11 月 30 日前： 依赖通过自动化配置 API key 的开发者，应按照 Grafana 9.1 起提供的指南迁移到 SAT
- 从 Grafana 9.1 起就有一条详细的迁移路径可从 API key 迁移到 SAT，我们鼓励开发者在 2024 年 12 月 31 日前完成过渡，以避免工作流中断
- 在迁移过程中，如果你需要更多时间，我们建议把 Terraform 版本固定在 <v2.19.0

**行文脉络**

- 如何从 API key 迁移到 service account
- 进一步了解 Grafana 中的 service account

*（本段由正文结构与核心要点自动整理。）*
