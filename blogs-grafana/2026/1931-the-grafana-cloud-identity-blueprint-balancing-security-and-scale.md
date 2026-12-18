# Grafana Cloud 身份蓝图：在安全与规模之间取得平衡

> 原文标题：The Grafana Cloud identity blueprint: balancing security and scale
> 原文链接：https://grafana.com/blog/the-grafana-cloud-identity-blueprint-balancing-security-and-scale/
> 发布日期：2026-02-24

---


## 核心要点

- SCIM 不是让你手工创建和维护团队，它允许你的身份提供方（IdP）自动把用户和团队推送到 Grafana，且成员关系已经定义好
- Stack 级 SSO 可以降低 portal 意外成为通往生产数据访问路径的风险
- 你的 IdP 成为"谁存在、谁属于哪里"的系统记录源
- SCIM 还支持即时撤销（deprovisioning）
- 当某用户在你的身份提供方里被禁用时，他对 Grafana stack 的访问会在近乎实时内被移除

## 导读

SCIM 不是让你手工创建和维护团队，它允许你的身份提供方（IdP）自动把用户和团队推送到 Grafana，且成员关系已经定义好；Stack 级 SSO 可以降低 portal 意外成为通往生产数据访问路径的风险；你的 IdP 成为"谁存在、谁属于哪里"的系统记录源。全文分 3 个小节展开。

---

## 为什么 SCIM 对规模化运营至关重要

对于使用 Okta 或 Entra ID 的组织，[SCIM 同步（SCIM provisioning）](https://grafana.com/docs/grafana/latest/setup-grafana/configure-access/configure-scim-provisioning/?pg=blog&plcmt=body-txt) 是让分层身份模型变得可落地的关键。

SCIM 不是让你手工创建和维护团队，它允许你的身份提供方（IdP）自动把用户和团队推送到 Grafana，且成员关系已经定义好。你的 IdP 成为"谁存在、谁属于哪里"的系统记录源。

SCIM 还支持即时撤销（deprovisioning）。当某用户在你的身份提供方里被禁用时，他对 Grafana stack 的访问会在近乎实时内被移除。这显著降低了失效账号与离职流程缺口带来的暴露面。

同样重要的是，当 SCIM 与 [RBAC](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/?pg=blog&plcmt=body-txt)、[文件夹](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/folder-access-control/?pg=blog&plcmt=body-txt) 和 [数据源权限](https://grafana.com/docs/grafana/latest/administration/data-source-management/teamlbac/?pg=blog&plcmt=body-txt) 结合时，它能实现"第零天就绪"（day-zero readiness）。新工程师到场时，会发现自己的仪表盘、文件夹和团队成员关系已经就位，无需手工配置或提交访问申请。

随着组织成长，手工访问模型不只是拖慢速度，它最终会变成运营与安全风险的来源。随着 SCIM 现已在 Grafana Cloud stack 上正式可用（GA），团队可以在到达那个临界点之前很早就用上这套方法。

> 注意：SCIM 同步使用凭据（token 或 service account）来自动化 provisioning。请像对待管理员凭据一样对待它：存放在 vault/secret manager 中、定期轮换、限制谁能创建/管理它，并监控 provisioning 活动中的异常。

## 第一层：把 Grafana Cloud portal 当作管理保险库

Grafana Cloud portal 是你账号的控制平面（control plane）。它管理计费、stack 创建、支持访问以及账号级配置。由于它代表了你整个可观测性足迹，把它当作一个严格控制的管理空间是有好处的。

在实践中，这意味着对 portal 的访问应限于一小群平台或可观测性管理员。大多数工程师根本不需要登录 grafana.com。保持这个群体小，可以降低误操作的影响半径（blast radius），并简化合规与审计。

对 portal 的访问最好以声明式或通过身份提供方来管理。基于 Terraform 的管理和私有 SSO 都能确保认证强度与生命周期策略保存在你的 IdP 里，而不是在 Grafana 里手工维护。

维护一个"破窗"（break glass）账号也是良好实践。这个账号不应依赖 SSO，应安全地存放在密码保险库中，并定期审阅与测试其访问。它的用途是在你的身份提供方不可用时，确保你仍能访问。

结论：这一层是刻意限制性的。Grafana Cloud portal 是为运维者（operators）设计的，不是用于日常工程工作的。

## 第二层：把 Grafana stack 当作自动化工作空间

Grafana stack 是工程团队花时间的地方。这里探索仪表盘、调查告警、理解事故。

在这一层，优先级从严格控制转向可预测的自动化。

在安全意识更强的环境中，工程师应直接针对自己的 stack URL 认证，例如 your-org.grafana.net。[Stack 级 SSO](https://grafana.com/docs/grafana/latest/setup-grafana/configure-access/configure-authentication/?pg=blog&plcmt=body-txt) 可以降低 portal 意外成为通往生产数据访问路径的风险。

stack 层的用户与团队创建应由你的身份提供方驱动，而不是手工邀请。工程师不应为获得访问而等待。理想情况下，在他们登录之前访问权限就已经存在。

即便不在 Okta 或 Entra ID 环境中，使用 SAML、OIDC 或 OAuth 的 stack 级私有 SSO 也能让 Grafana 把认证决策交给那个你已信任的系统。

正是这种分离，让账号层可以保持严格治理，同时为工程师保留顺畅体验。

下图示意两层身份模型及各自的控制要点：

```
  ┌───────────────────────────────────────────────────────────┐
  │  第一层：Grafana Cloud portal（控制平面）                 │
  │  · 计费 / stack 创建 / 支持访问 / 账号配置                │
  │  · 仅限少数平台管理员登录                                 │
  │  · Terraform + 私有 SSO 管理，策略留在 IdP                │
  │  · 保留 1 个 break-glass 账号（不走 SSO，存 vault）       │
  └───────────────────────┬───────────────────────────────────┘
                          │ 职责分离
  ┌───────────────────────▼───────────────────────────────────┐
  │  第二层：Grafana stack（your-org.grafana.net）            │
  │  · 日常工程：看板 / 告警 / 事故                           │
  │  · Stack 级 SSO（SAML / OIDC / OAuth）                    │
  │  · SCIM 自动推送用户与团队，day-zero 就绪                 │
  │  · RBAC + folder 权限 + datasource 权限                   │
  └───────────────────────────────────────────────────────────┘
        ▲
        └── IdP（Okta / Entra ID）= 唯一身份记录源
```

> 💡 **译注**：这套"两层身份模型"的要害是把**管理面**与**工作面**的认证入口分开。若允许工程师用 portal 的 SSO 会话顺带访问 stack，portal 就成了通往生产数据的隐含路径，即使权限配得再细也留下了旁路；反过来让工程师直连 stack URL，portal 才能被压缩成"只有极少数人能进"的保险库。三个容易忽略的实践点：SCIM token 本身就是管理员级凭据必须入 vault 并轮换；break-glass 账号必须不走 SSO 且定期实测，否则真出事时它只是个摆设；"day-zero 就绪"依赖 SCIM 与 RBAC/folder/datasource 权限三者配合，只做 SCIM 而无权限映射，新人进来仍然看不到东西。

---

## 总结

**关键结论**

- SCIM 不是让你手工创建和维护团队，它允许你的身份提供方（IdP）自动把用户和团队推送到 Grafana，且成员关系已经定义好
- Stack 级 SSO 可以降低 portal 意外成为通往生产数据访问路径的风险
- 你的 IdP 成为"谁存在、谁属于哪里"的系统记录源

**行文脉络**

- 为什么 SCIM 对规模化运营至关重要
- 第一层：把 Grafana Cloud portal 当作管理保险库
- 第二层：把 Grafana stack 当作自动化工作空间

*（本段由正文结构与核心要点自动整理。）*
