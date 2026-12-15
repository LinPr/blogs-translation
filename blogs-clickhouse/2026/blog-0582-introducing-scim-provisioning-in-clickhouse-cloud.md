# 在 ClickHouse Cloud 中引入 SCIM 预配

> 原文标题：Introducing SCIM Provisioning in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/introducing-scim-provisioning-in-clickhouse-cloud
> 发布日期：2026-09-30
> 原文作者：Raymond Lee

---

## 核心要点

- ClickHouse Cloud 现在支持 SCIM 2.0（RFC 7644）端点，身份提供商（IdP）成为「谁在组织里、能做什么」的唯一事实来源。
- 在 IdP 里把成员分配到 ClickHouse 应用即自动加入组织，取消分配即移除，在组之间移动则其在 ClickHouse 中的角色跟着变。
- SCIM 建立在 SAML 之上：没有可用的 SAML 连接就无法启用；撤掉 SAML 连接会立即吊销全部 SCIM 密钥并关闭预配。
- 同一时刻最多可持有 2 个 API key，足够做无中断轮换；密钥只对 SCIM 端点生效，读不了数据、管不了 service、也碰不到账单。
- 边界明确：只能预配到已验证的邮箱域名、只能映射 custom role，Admin 等系统角色对 SCIM 不可见，因此配错或被攻陷的 IdP 组无法把人提成组织管理员。
- 已在 Enterprise 与 BYOC 组织正式可用（GA），除开启开关外无需申请；Basic 与 Scale 计划不含 SAML SSO 与 SCIM。

## 导读

SAML SSO 解决的是「登录」，但成员进出组织仍然是手工活：入职要管理员记得发邀请，转组要手工改角色，离职后账号往往要等到有人发现才被清理——这三件事里最后一件最让安全团队睡不着。这篇公告说明 ClickHouse Cloud 如何用 SCIM 2.0 把成员生命周期交给 IdP：在 Okta 或 Microsoft Entra ID 里分配/取消分配应用，成员就相应地出现和消失；通过 push group 把组映射成 custom role，权限也跟着走。文中给了从生成密钥、对接 IdP 到映射角色的完整配置步骤，也划清了 SCIM 明确不管的五条边界，适合正在做企业级身份治理的人对照自己的流程核对。

---

ClickHouse Cloud 现在会说 SCIM 2.0 了。你的身份提供商成为「谁在组织里、他们能做什么」的唯一事实来源：没有手工邀请，也不会有人离职后留下无人认领的账号。

SAML SSO 解决了身份验证问题：组织里的成员可以用企业身份登录 ClickHouse Cloud。但它把成员管理留成了一件独立的、手工的工作。有人加入团队，管理员得记得去邀请；有人换了团队，他的 ClickHouse 角色得手工改；有人离职，他的访问权限会一直留着，直到管理员注意到——正是这一点让安全团队睡不安稳。

[SCIM 预配](https://clickhouse.com/docs/cloud/security/scim-setup)补上了这个缺口。ClickHouse Cloud 暴露一个标准的 SCIM 2.0 端点（RFC 7644），所以你的 IdP 可以实时把成员关系的变化推给我们。在 IdP 里把某人分配到 ClickHouse 应用（例如 Okta），他就会出现在你的组织里；取消分配，他就被移除；在组之间移动，他在 ClickHouse 里的角色就跟着变。

## 配置过程

SCIM 建立在 SAML 之上，所以先从一条已配置好的 SAML 连接开始。在组织设置页打开 **SAML & SCIM settings**，切到 **SCIM configuration** 标签页。

![ClickHouse Cloud 中的 SAML 与 SCIM 设置页](https://clickhouse.com/uploads/scim_settings_e8f0d3f96c.png)

打开 **Enable SCIM**。这时会出现两样东西：你的 **SCIM Endpoint URL**，以及一个 **API keys** 面板。

![SCIM 端点 URL 与 API 密钥面板](https://clickhouse.com/uploads/scim_endpoint_api_keys_b7ff52f923.png)

点击 **+ Generate new key** 并选择有效期，从一周到永不过期都可以。这个密钥的作用域仅限于 SCIM 端点：它读不了你的数据，管不了 service，也碰不到账单。

![生成新的 SCIM API 密钥](https://clickhouse.com/uploads/generate_scim_key_5ab402b23d.png)

你会拿到一个 **Key ID** 和一个 **Key Secret**。现在就把两者都复制下来，或者下载凭据文件。secret 只显示这一次，之后再也看不到。把它们粘贴进你的 IdP：包括 Okta 和 Microsoft Entra ID 在内的大多数提供商都接受它们作为 HTTP Basic 凭据（key 当用户名，secret 当密码）。对于只提供单一 bearer token 字段的提供商，使用 `Bearer <keyId>:<keySecret>`。

你最多可以同时持有两个密钥，这足够在轮换时不出现预配空档。

## 把组映射到角色

SCIM 还会在用户跨组流动时保持权限对齐，不需要管理员手工改角色。预配用户只是价值的一半，另一半是在没有人工介入的情况下把权限配对。

如果你的 IdP 支持 group push，ClickHouse Cloud 会把 IdP 的组表示为以[custom role](https://clickhouse.com/docs/cloud/security/cloud-access-management)为后端的 SCIM Group。Okta 的 Push Groups、Entra ID 的 group provisioning——推送一个组就会创建或关联一个匹配的 custom role，该组的成员就获得这个角色。

要把一个 IdP 组关联到你已有的角色，进入 **Users and roles → Roles**。SCIM 激活后，每个 custom role 会多出一个 **SCIM group** 列，在那里填上 IdP 发送的组名即可。

![把一个 IdP 组映射到 ClickHouse custom role](https://clickhouse.com/uploads/scim_role_mapping_2e6e26bf9f.png)

一旦 IdP 写入过某个映射，ClickHouse 就按该组稳定的外部 ID 而不是名字来跟踪它，所以在 Okta 里重命名组不会断开这条连接。已关联的映射会显示一个链接图标，并在控制台里变成只读——从那一刻起它们归 IdP 所有。

被预配的用户始终带着你在 SAML 设置里配置的 **default assigned roles**。

> 💡 **译注**：用「稳定的外部 ID」而不是组名做追踪键，是这类目录同步集成的关键设计。组名在 IdP 里是给人看、随时会改的显示属性，SCIM 规范专门定义了 `externalId` 来承载「跨系统不变的身份」。如果按名字匹配，改名在被删除/重建之间会表现为「一个组消失、另一个组出现」，权限就会先被短暂收回再重新授予——在自动化流水线里这就是一次可观测的中断。

## SCIM 管什么、不管什么

SCIM 的作用域是刻意收窄的。在接上去之前，有几个边界值得先知道：

- **必须有 SAML。** 没有活跃的 SAML 连接就无法启用 SCIM；而移除该连接会立即吊销所有 SCIM 密钥并关闭预配。
- **只限已验证域名。** 用户只能被预配到为你的 SAML 连接验证过的邮箱域名上。IdP 无法把某人预配到你并不控制的域名。
- **只限 custom role。** Admin 之类的系统角色对 SCIM 不可见，也无法通过它分配。一个配置错误或被攻陷的 IdP 组，无法把某人变成组织管理员。
- **只覆盖 SSO 用户。** SCIM 看到的是 SSO 目录。你在 SAML 之外手工邀请的成员不由它管理、也不在它列出的范围内。
- **不涉及密码同步。** 身份验证留在你的 IdP 里；ClickHouse 从不接收也不存储 SSO 用户的凭据。

取消预配的工作方式是发送一个把 `active` 设为 `false` 的 `PATCH` 或 `PUT`，或者发送 `DELETE`。每一次预配/取消预配动作都会写入组织的审计日志。

## 可用性

| 计划 | SAML SSO | SCIM 预配 |
| --- | --- | --- |
| Basic | — | — |
| Scale | — | — |
| Enterprise | Included | Included |

[SCIM 预配](https://clickhouse.com/docs/cloud/security/scim-setup)现已对 Enterprise 与 BYOC 组织正式可用，除开启开关外没有别的申请步骤。因为它是标准 SCIM 2.0，任何合规的身份提供商都能用；我们针对 Okta 与 Microsoft Entra ID 端到端跑通了完整生命周期。

目录管理本该是一种「看不见」的工作。有了 SCIM，你的身份提供商仍然是唯一管理访问权限的地方，而 ClickHouse Cloud 自己会跟上。

## 总结

- **定位**：SCIM 补的是 SAML SSO 留下的缺口。SSO 管「能不能登录」，SCIM 管「该不该在组织里、该有什么角色」，两者叠起来才能覆盖成员全生命周期。
- **配置路径**：先有可用的 SAML 连接 → 打开 **Enable SCIM** → 生成 key（最多 2 个，可无中断轮换）→ 把 Key ID/Key Secret 作为 HTTP Basic 凭据粘进 IdP，或写成 `Bearer <keyId>:<keySecret>`。
- **角色映射**：靠 IdP 的 group push + custom role 上的 **SCIM group** 列完成；写入一次后按外部 ID 跟踪，改名不断链，映射在控制台变只读。
- **安全边界**：只能作用于已验证域名、只能分配 custom role、只管 SSO 目录、不同步密码、依赖 SAML 存活。这四条把「IdP 被攻陷」的爆炸半径限制在成员与权限，而不是组织管理权。
- **容易踩的坑**：secret 只显示一次；撤掉 SAML 连接等于一键关停 SCIM；手工邀请的成员不受 SCIM 管理，别指望它们出现在目录同步里。
- **适用面**：Enterprise 与 BYOC 直接用；Basic/Scale 既没有 SAML SSO 也没有 SCIM，要走身份治理得先升级计划。
