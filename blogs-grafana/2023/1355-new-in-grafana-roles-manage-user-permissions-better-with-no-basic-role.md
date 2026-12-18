# Grafana 角色新特性：用「No basic role」更好地管理用户权限

> 原文标题：New in Grafana roles: Manage user permissions better with ‘No basic role’
> 原文链接：https://grafana.com/blog/new-in-grafana-roles-manage-user-permissions-better-with-no-basic-role/
> 发布日期：2023-11-23

---


## 核心要点

- 自我们在 Grafana 9.0 引入基于角色的访问控制（RBAC）以来，用户 —— 以及后来的服务账号 —— 都必须被分配一个包含基础权限集的角色
- 该特性正在 Grafana Cloud 实例上逐步推出，并将在 Grafana Enterprise 10.2 的二进制中可用
- 1. Organization administrator（组织管理员）：可访问组织全部资源，包括 dashboard、用户与团队
- 2. Editor（编辑者）：可查看与编辑 dashboard、文件夹与 playlist
- 3. Viewer（查看者）：可查看 dashboard 与 playlist

## 导读

自我们在 Grafana 9.0 引入[基于角色的访问控制](https://grafana.com/blog/2022/06/27/new-in-grafana-9-role-based-access-control-rbac-is-now-ga/?pg=blog&plcmt=body-txt)（RBAC）以来，用户 —— 以及后来的[服务账号](https://grafana.com/blog/2022/08/24/new-in-grafana-9.1-service-accounts-are-now-ga/?pg=new-in-grafana-roles-manage-user-permissions-better-with-no-basic-role&plcmt=in-text) —— 都必须被分配一个包含基础[权限集](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/?pg=blog&plcmt=body-txt#basic-roles)的角色。这有时会使组织创建出权限超出必要的用户与服务账号。结果是，Grafana 管理员不得不针对个案对用户权限做额外调整。（全文分 3 个小节展开。）

---

随着我们持续改进 Grafana 中的访问控制，我们很高兴宣布从 [Grafana 10.2](https://grafana.com/blog/2023/10/24/grafana-10.2-release-grafana-panel-title-generator-interactive-visualizations-and-more/?pg=new-in-grafana-roles-manage-user-permissions-better-with-no-basic-role&plcmt=in-text) 起，管理员可以把用户与服务账号指定为 **No basic role**，这是 Grafana 中一个新的无权限角色。该特性正在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 实例上逐步推出，并将在 Grafana Enterprise 10.2 的二进制中可用。

本文我们将展示 No basic role 如何减少管理员在权限管理上的手工劳动、把用户访问限制在其履职所需的资源范围内，并提升 Grafana 实例的整体安全性。

## Grafana 中的 No basic role：无权限角色的优势

在组织中授予正确的权限与访问权是个挑战。这是我们从引入[团队角色](https://grafana.com/docs/grafana/latest/administration/team-management/?pg=blog&plcmt=body-txt)（可为整组用户设置权限）以来一直在 Grafana 里推进的事情。

直到最近，Grafana 用户可以被分配[三种角色](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/?pg=new-in-grafana-roles-manage-user-permissions-better-with-no-basic-role&plcmt=in-text#organization-roles)之一：

1. **Organization administrator（组织管理员）**：可访问组织全部资源，包括 dashboard、用户与团队。
2. **Editor（编辑者）**：可查看与编辑 dashboard、文件夹与 playlist。
3. **Viewer（查看者）**：可查看 dashboard 与 playlist。

所有用户与服务账号的基线角色一直是 Viewer 角色。但这可能让用户获得查看 dashboard、文件夹乃至数据源的能力，而这些本不该被他们访问。

为解决这一点，我们加了第四个选项 —— **No basic role**，这是一个不带任何权限的角色。这个新选项以多种方式提供了更轻松的用户管理体验：

- **更紧的访问控制。** 用户无法访问其他团队的 dashboard。把用户限制在所需的 dashboard 上，管理员可以强化团队边界并促进凝聚力。
- **更小的爆炸半径。** 如果服务账号 token 被盗用，而该账号没有任何权限而非默认 Viewer 角色，攻击者能获取的信息会受限得多。
- **简化访问管理。** 不必为每个私有 dashboard 逐一按人限制访问，而是基于整个团队设置限制，节省时间并确保安全范围界定正确。

借助 No basic role，我们把权限管理又推进了一步：不再给团队之外的用户授予权限。取而代之，你通过 Team Role sync 或 RBAC 授予权限。

## 如何在 Grafana 中设置 No basic role

无论你是从零开始，还是创建新团队或服务账号，在 Grafana UI 中管理权限都很容易。先看如何为既有团队设置 No basic role。

- 打开角色选择菜单。它位于用户详情页或组织的用户页面。
- 选择 **No basic role** 选项。
- 点击 **Update** 按钮。

任何用户的基线都应该是完全没有权限，管理员也不应逐个人地分配角色。相反，权限应基于用户所属的团队来分配。

%3Aquality(90)%2F&w=3840&q=75)

你也可以用 No basic role 缩小服务账号的权限范围 —— 服务账号对机器对机器交互很重要。做法与团队类似。

- 进入服务账号的角色选择器，它位于「create service account」菜单、服务账号列表页，或某个服务账号的详情页中。
- 打开 Role picker 菜单。
- 选择 **No basic role** 选项。
- 点击 **Apply** 按钮。

关于设置 No basic role 的更多信息，请查看我们的[文档](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/plan-rbac-rollout-strategy/?pg=new-in-grafana-roles-manage-user-permissions-better-with-no-basic-role&plcmt=in-text#manage-user-permissions-through-teams)。

借助 No basic role，你的服务账号可以从一张白纸开始，这让你能遵循[最小权限原则](https://csrc.nist.gov/glossary/term/least_privilege)。

%3Aquality(90)%2F&w=3840&q=75)

如果你正在对用户或服务账号使用 RBAC，我们鼓励你把基线角色更新为 No basic role，并通过 RBAC 补上任何缺失的权限。

## 在 Grafana 中上手 No basic role

有了新的 No basic role 特性，我们继续采取措施确保 Grafana 是一个安全的应用。想进一步了解，请查看我们的[角色与权限文档](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/?pg=blog&plcmt=body-txt)。

请记住，该特性是为限制对 dashboard 或其他资源的访问而设计的。如果你的目标是把 Grafana dashboard 分享给任何人，你可能想看看 [public dashboard](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/dashboard-public/?pg=blog&plcmt=body-txt) 特性。

还需要说明，这个特性是社区提出的需求。因此，在我们持续把 Grafana 塑造成满足社区需求的样子时，我们希望听到你的反馈。请前往 [Grafana Community Slack](https://slack.grafana.com/?pg=new-in-grafana-roles-manage-user-permissions-better-with-no-basic-role&plcmt=in-text)，或联系你的客户代表，告诉我们你的想法！

下图示意四种角色选项之间权限范围的收缩方向：

```
  基线角色（Grafana 10.2 之前）

  Administrator ──▶ 组织内全部资源（dashboard / 用户 / 团队）
        ▲
        │ 权限更多
        │
  Editor ────────▶ dashboard / folder / playlist 的查看 + 编辑
        ▲
        │
  Viewer ────────▶ dashboard / folder / playlist 的查看
        ▲
        │ 默认基线（问题所在：仍能看不该看的内容）
        │
  ───────────────────────────────────────────────────────────
  No basic role ─▶ 无任何权限（Grafana 10.2 新增）
                   ↑ 新的推荐基线

  权限来源改为：

  ┌──────────────┐    ┌────────────────────┐    ┌──────────────┐
  │ 用户 / 服务账号│───▶│ Team Role sync     │───▶│ 实际权限集合  │
  └──────────────┘    │ 或 RBAC 显式授予    │    │ （按需、最小）│
                      └────────────────────┘    └──────────────┘
```

上图的重点是基线的移动：从「默认能看」变成「默认什么都不能看」，可见性改为由团队归属显式推导。

> 💡 **译注**：这一改动本质上是在纠正 RBAC 系统里一个常见的默认值错误 —— 出于易用性把 Viewer 设为基线，等于给每个新建账号预置了一份读权限。No basic role 把基线置空后，「用户看不到任何 dashboard」会成为新账号的预期行为，需要团队归属或 RBAC 授权才能看到内容。这也意味着升级前需要检查现有自动化流程：若有脚本依赖「新建账号即可读」的假设，升级后会失效。

*如果你还没用 Grafana Cloud —— 上手可观测性最省事的方式 —— [现在就注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户、长期保留，以及全部 Enterprise 插件。*

---

## 总结

**关键结论**

- 自我们在 Grafana 9.0 引入基于角色的访问控制（RBAC）以来，用户 —— 以及后来的服务账号 —— 都必须被分配一个包含基础权限集的角色
- 该特性正在 Grafana Cloud 实例上逐步推出，并将在 Grafana Enterprise 10.2 的二进制中可用
- 1. Organization administrator（组织管理员）：可访问组织全部资源，包括 dashboard、用户与团队

**行文脉络**

- Grafana 中的 No basic role：无权限角色的优势
- 如何在 Grafana 中设置 No basic role
- 在 Grafana 中上手 No basic role

*（本段由正文结构与核心要点自动整理。）*
