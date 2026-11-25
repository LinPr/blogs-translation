# Grafana 引入 SCIM provisioning：把企业级用户管理变简单

> 原文标题：Introducing SCIM provisioning in Grafana: Enterprise-grade user management made simple
> 原文链接：https://grafana.com/blog/introducing-scim-provisioning-in-grafana-enterprise-grade-user-management-made-simple/
> 发布日期：2025-05-15

---


## 核心要点

- 它提供了一套统一、自动化的方式来管理用户、团队与访问控制
- 降低访问控制配置错误的风险
- 通过恰当的撤销供给实现自动化合规
- 从 team sync 迁移到 SCIM 的自动化工具
- 针对现有团队与权限的批量迁移工具

## 导读

我们很高兴地宣布，SCIM provisioning 已在 Grafana Enterprise 与 Grafana Cloud Advanced 中以 public preview 形式提供！（全文分 4 个小节展开。）

---

这个强大的特性在上周的 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 上作为 [Grafana 12 发布](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=introducing-scim-provisioning-in-grafana-enterprise-grade-user-management-made-simple&plcmt=in-text)的一部分首次亮相，它改变了组织在 Grafana 中管理用户与团队的方式，为你的可观测性平台带来了自动化用户生命周期管理与更强的安全性。

本文中，我们将讨论为什么要加入这个特性，并解释你如何用 SCIM 在 Grafana 中更高效地管理团队。

## Grafana 手动管理用户的痛点

多年来，我们不断从用户那里听到一个清晰而一致的声音：在 Grafana 里把人配好实在太复杂了。

你需要在各种选项的迷宫里穿行，比如 [team sync](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-team-sync/?pg=introducing-scim-provisioning-in-grafana-enterprise-grade-user-management-made-simple&plcmt=in-text)——你得先手动创建每个团队，再把它连到你的身份提供方；或者更受限的 role sync，它不处理团队。对自建 Grafana Enterprise 的用户来说，还有 org mapping 带来更多选择。这是一片令人困惑的地貌，没有单一、直截了当的方式来管理整个用户生命周期。

除了初始配置，另一个痛点也响亮而清晰：**用户访问权限的更新不够快**。用户必须先登录，变更才会生效，这让安全团队对"员工离职后撤销访问的延迟"忧心忡忡。

随着 [Grafana Cloud IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 之类新工具的快速普及，这种迟缓变得更成问题。Grafana 管理员突然需要快速完成整个团队的上手，确保他们能承担 on-call 职责，并从第一天起就收到推送通知。但依赖个人登录带来了真实风险：如果某人漏看了请求或正好休假，就可能意味着关键故障的解决被延误。

## SCIM：用户供给的统一方案

SCIM（System for Cross-domain Identity Management）是一个开放标准，用于改善 Grafana 中的用户供给体验。它提供了一套统一、自动化的方式来管理用户、团队与访问控制。

### 真实世界的影响

组织在快速扩张，高效的团队管理已成为关键需求。从前，IT 团队要花好几个小时在 Grafana 里手动创建团队，然后等每个团队成员登录后访问权限才会同步。有了 SCIM，你在身份提供方里创建组的那一刻，整个流程就自动完成。团队成员立即获得 dashboard 访问权限，可以马上开始工作。

在管理员工离职时，影响更为显著。从前，撤销访问意味着要么人工介入，要么等下一个同步周期——这构成了潜在安全风险。现在，当用户在身份提供方中被停用，其 Grafana 访问权限会自动被撤销。没有延迟，没有安全缺口，也无需人工介入。

日常的团队管理也变得顺畅无碍。往团队里加新成员或修改角色都实时发生。再也不用等用户登录，再也不用人工同步。随着组成员关系在身份提供方中被调整，SCIM 会自动把这些变化反映到 Grafana，确保团队始终在正确的时间拥有正确的权限。

### 关键特性

SCIM 为企业环境而构建，对主流身份提供方有健壮的支持。到目前为止，我们已经充分测试了与 Azure AD 和 Okta 的集成，确保它们在 Grafana Enterprise 与 Grafana Cloud 中都能无缝工作。SCIM 为 Grafana 带来了若干强大能力：

**自动化用户生命周期管理**

- 加入 IdP 即即时创建用户
- 用户离开时自动撤销供给
- 用户属性实时同步
- 无需人工介入

**动态团队管理**

- 从 IdP 组自动创建团队
- 团队归属实时更新
- 不再需要手动建团队
- 组到团队的无缝映射

**增强的安全性**

- 离职用户立即失去访问权限（用户会被登出已有会话）
- 降低访问控制配置错误的风险
- 通过恰当的撤销供给实现自动化合规

关于 SCIM 在 Grafana 中如何工作的详细技术信息，包括用户识别、团队供给与角色管理，请参阅我们的[完整文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-scim-provisioning/?pg=blog&plcmt=body-txt)。

## 现状与未来规划

虽然 SCIM provisioning 为 Grafana 的用户管理带来了强大的自动化能力，但仍有若干领域我们正在积极改进。以下是即将到来的内容：

**改进的迁移体验**

- 从 team sync 迁移到 SCIM 的自动化工具
- 把 JIT 供给的用户无缝转换为 SCIM 管理的账号
- 针对现有团队与权限的批量迁移工具
- 迁移状态监控与回滚能力

**统一的角色管理**

- 通过 SCIM 完成完整的角色管理，取代 role sync
- 支持自定义角色与细粒度权限
- 基于 IdP 属性自动分配角色

**高级监控与管理**

- Grafana 内专门的 SCIM 配置 UI
- 实时同步状态监控
- 针对供给动作的详细审计日志
- 健康检查与排障工具
- 冲突自动解决

**扩展的平台支持**

- 更多身份提供方集成

## 接下来

我们正在积极开发下一波 SCIM 特性，也希望在这次 public preview 期间听到你的反馈。你可以这样参与：

- **今天就试试**：前往我们的 [SCIM 文档](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-scim-provisioning/?pg=blog&plcmt=body-txt)开始配置。
- **分享反馈**：通过开 [GitHub issue](https://github.com/grafana/grafana) 或联系你的 Grafana [支持渠道](https://grafana.com/contact/?pg=blog&plcmt=body-txt)告诉我们哪些好用、哪些不好用、你希望看到什么。
- **加入讨论**：如果你是 Grafana Cloud 客户，请联系你的客户团队。对于 Grafana Enterprise，请与你的客户成功经理沟通，或通过支持门户提交反馈。

你的意见将帮助我们在 SCIM 正式 GA 前决定改进方向。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

---

下图对比旧的三种方案与 SCIM 的管理模型：

```
 旧方案（三套并存，各自只管一段）
 ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
 │ team sync    │   │ role sync    │   │ org mapping  │
 │ 需先手动建团队│   │ 不处理团队   │   │ 仅自建 EE    │
 └──────┬───────┘   └──────┬───────┘   └──────┬───────┘
        └──────────────────┼──────────────────┘
                           ▼
                  用户必须登录一次
                  变更才真正生效

 SCIM（一条自动化通路）
 ┌──────────────┐   组/用户变更    ┌──────────────┐
 │ IdP          │──────────────────▶│ Grafana      │
 │ Azure AD/Okta│   SCIM 实时调用   │  用户 ✅ 创建 │
 │  组 → 团队   │◀──────────────────│  团队 ✅ 映射 │
 │  停用 → 撤销  │      状态回写     │  会话 ✅ 踢出 │
 └──────────────┘                  └──────────────┘
```

> 💡 **译注**：SCIM 与 SAML/OIDC 解决的是**两个不同阶段**的问题，别混在一起。SAML/OIDC 管的是"**认证**"——这个人登录时，证明他是谁；SCIM 管的是"**供给**"——这个人还在不在职、属于哪些组、拥有什么角色，这些都不需要他本人登录就能同步。旧方案的症结正是把供给绑在了认证上：用户不登录，一切不更新。

> 💡 **译注**："撤销访问时会登出已有会话"这句话值得单独拎出来。撤销权限与终止会话是两回事：只删权限的话，用户手里可能还握着有效 token，直到过期前依旧能操作。对安全审计而言，**能证明会话被立即终止**往往比能证明权限被删除更重要。

> 💡 **译注**：注意可用范围——Grafana Enterprise 与 Grafana Cloud Advanced，**不包含** OSS 版与 Cloud 免费版/Pro。文中列出的未来规划（迁移工具、自定义角色、审计日志）也还都在路上，所以现在评估落地时，得把"迁移期两套机制并存"的成本算进去。

---

## 总结

**关键结论**

- 它提供了一套统一、自动化的方式来管理用户、团队与访问控制
- 降低访问控制配置错误的风险
- 通过恰当的撤销供给实现自动化合规

**行文脉络**

- Grafana 手动管理用户的痛点
- SCIM：用户供给的统一方案
- 现状与未来规划
- 接下来

*（本段由正文结构与核心要点自动整理。）*
