# Grafana 访问管理：如何用团队实现顺畅的用户与权限管理

> 原文标题：Grafana access management: How to use teams for seamless user and permission management
> 原文链接：https://grafana.com/blog/grafana-access-management-how-to-use-teams-for-seamless-user-and-permission-management/
> 发布日期：2024-09-11

---


## 核心要点

- 1. 建立直接联动： 把你现有的用户目录与 Grafana 同步，自动填充平台内的 teams
- 2. 把团队映射到资源： 轻松地把 Grafana teams 映射到专属文件夹，确保每个团队都有存放仪表盘与资源的工作区
- 2. 为更复杂的配置实现模块化结构，把关注点分离到不同的 Terraform 模块中
- 1. Provider 配置：用必要的 URL 与认证信息配置 Grafana provider
- 2. 创建团队：在 Grafana 中创建一个新团队

## 导读

如果你想简化 Grafana 实例中的用户访问与权限，那么这篇博文正适合你。因为我们要走一遍如何用 Grafana teams 建立一套精简的用户权限管理体系。（全文分 7 个小节展开。）

---

我们将以 [Entra ID](https://www.microsoft.com/en-us/security/business/identity-access/microsoft-entra-id)（原 Azure Active Directory）作为用户仓库与身份提供方，但这些步骤同样可以适配其他身份提供方，包括 Okta 与 Keycloak。

本篇讨论的特性在每一个 Grafana Cloud 套餐（包括我们的[永久免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）与 Grafana Enterprise 中都可用。而最终，我们的目标是**默认隔离，同时保留按需共享的能力**。我们将涵盖如何：

1. **建立直接联动：** 把你现有的用户目录与 Grafana 同步，自动填充平台内的 teams。
2. **把团队映射到资源：** 轻松地把 Grafana teams 映射到专属文件夹，确保每个团队都有存放仪表盘与资源的工作区。

## 为什么我们推荐用 teams 而不是 organizations 与自定义角色

虽然 Grafana 提供多种组织结构（例如 teams、organizations、自定义角色），但在 Grafana Labs，我们出于多个理由主张使用 teams。

- **Organizations** 提供的是刚性隔离，这常常会导致数据孤岛，妨碍协作与透明度，在项目与团队结构存在重叠的环境中尤其如此。
- **自定义角色（Custom roles）** 虽然在定义权限上很灵活，但会变得难以管理，而且在动态环境中仍可能不足以促成所需的协作程度。它们最适合用来创建那些与其他用户没有共享领域的高特权用户。
- **Teams** 则提供了恰当的平衡：

  - **透明度与协作。** 在从事相关项目的团队之间轻松共享仪表盘与数据。
  - **受控隔离。** 限制对敏感信息的访问，确保数据安全。
  - **数据源及其他资源权限。** 允许团队管理对特定数据源的访问，在不牺牲协作的前提下增强控制力。
  - **基于标签的访问控制（Label-based access control）**：用标签简化并精简权限管理，让维护一个安全高效的环境变得更容易。

想进一步了解这个话题，请看我们关于使用 [teams 还是 organizations](https://grafana.com/blog/2022/03/14/how-to-best-organize-your-teams-and-resources-in-grafana/?pg=blog&plcmt=body-txt) 的博文。

## 配置你的实例

既然我们已经讲了为什么我们认为你该用这种方案，那就来走一遍具体怎么实施。

### 把用户映射到「None」角色

使用 Entra ID 时，把所有用户都分配到「None」角色。这会移除对每个新仪表盘与文件夹的默认访问权，于是你可以从零开始构建用户的权限。

> **注意：** 使用其他身份提供方时，你可以把角色属性路径设为「None」，从而把每个用户都映射为 None 角色。请确保为你的管理员用户设置一些额外规则。例如使用 GitLab 时，请遵循[提供的文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/gitlab/?pg=blog&plcmt=body-txt#role-mapping-examples)。

### 确保外部组同步配置正确

使用 Entra ID 时，外部组同步开箱即可工作，无需额外配置。

> **注意：** 使用其他身份提供方时，[单点登录文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=blog&plcmt=body-txt)将帮助确保登录时携带组 claim。

想了解更多信息，请查看我们近期关于[如何配置 SSO](https://grafana.com/blog/2024/07/31/an-overview-of-grafana-sso-benefits-recent-updates-and-best-practices-to-get-started/?pg=blog&plcmt=body-txt) 的博文。

## 创建 teams

先在 Grafana 中创建你的 teams。你可以通过 Grafana UI、公开 API 或 Terraform 来完成。

> **注意：** 我们推荐使用 Terraform，因为它能为你的配置带来便利的状态管理与可扩展性。不过这属于更进阶的用例，所以我们会在本文末尾更多地探讨这个选项。

在 **Administration** > **Users and access** > **Teams** 下，你可以点击 **New team** 按钮，那里会呈现团队名称与角色选择器。你选择的名称仅用于展示，所以尽量描述得清楚一些。

通过角色选择器，你可以用角色形式给团队分配一些基础功能，例如 Datasource Explorer 角色，让团队成员能访问 Explore 菜单来反复迭代他们的查询。

## 同步团队成员

外部组同步（External group synchronization）是一项把身份提供方组映射到 Grafana 团队的特性。

登录时，用户会根据其在身份提供方中的组成员关系被分配到所属团队。与此同时，用户会被从不再映射到他们的团队中移除。

每个团队详情页中的「External group sync」标签，让你能为该特定团队添加与移除新的映射。

在 Entra ID 的情况下，团队的 External Group ID 必须与 Entra 界面中的 Object ID 一致。

> **注意：** 团队成员只会在登录时被自动分配与移除出映射的组。如果用户不登录，同步就不会发生。

文件夹让团队有一个存放项目、开展协作的地方，同时可以按需把其他内容共享给组织中的其他部分。

要创建团队文件夹，先在仪表盘视图中创建一个文件夹，然后进入你新建文件夹的权限（permissions）标签。在那里，你可以给团队添加新的「Admin」权限，并可选地移除已有权限。

添加 Admin 权限将允许这个基础角色为 None 的团队在文件夹中创建新的仪表盘与资源，而不把它们暴露给组织的所有文件夹与仪表盘。

移除已有权限会让这个文件夹只对你的团队可访问，而不是原来的文件夹创建者以及任何具有基础 Viewer 与 Editor 角色的人。文件夹的 Admin 访问是无法移除的，所以在授予这个基础角色时请多加留意。

## 把团队连接到数据源

别忘了给团队访问他们将要用到的数据源的权限；进入数据源的权限标签，给团队添加「Query」权限。你也可以移除 Editors 与 Viewers 的已有权限，把这个数据源变成团队专属的。

## 如何搞定规模化下的访问管理

通过用 Terraform 管理 Grafana 配置，你可以确保在不同环境间获得一致、受版本控制、易于复现的配置。这种做法显著减少手工配置错误，并精简 Grafana 资源的管理。

一个团队的示例配置大致如下：

```hcl
# Provider Configuration
terraform {
 required_providers {
   grafana = {
     source  = "grafana/grafana"
     version = "~> 3.4.0" # Use the latest version available
   }
 }
}

provider "grafana" {
 url  = "http://grafana.example.com" # Replace with your Grafana URL
 auth = "your-grafana-service-account-token"       # Insecure: prefer using a terraform variable
}

# Grafana Team
resource "grafana_team" "my_team" {
 name = "My Team"
}

# External Group Mapping
resource "grafana_team_external_group" "my_team_group" {
 team_id = grafana_team.my_team.id
 groups  = ["input-your-group-here"]
}

# Folder
resource "grafana_folder" "my_folder" {
 title = "My Folder"
}

# Folder Permissions
resource "grafana_folder_permission" "my_folder_permission" {
 folder_uid = grafana_folder.my_folder.uid
 permissions {
   team_id    = grafana_team.my_team.id
   permission = "Admin"
 }
}

# Prometheus Data Source
resource "grafana_data_source" "prometheus" {
 type = "prometheus"
 name = "Prometheus"

 # Add any necessary configuration for your Prometheus data source
 json_data_encoded = jsonencode({
   httpMethod = "POST"
   # Add other necessary configurations
 })
}

# Data Source Permissions
resource "grafana_data_source_permission" "prometheus_permissions" {
 datasource_uid = grafana_data_source.prometheus.uid
 permissions {
   team_id    = grafana_team.my_team.id
   permission = "Query"
 }
}
```

### 这段配置做了什么？

1. **Provider 配置**：用必要的 URL 与认证信息配置 Grafana provider。
2. **创建团队**：在 Grafana 中创建一个新团队。
3. **外部组映射**：把外部组映射到已创建的团队，这对与外部认证系统同步很有用。
4. **文件夹管理**：创建一个新文件夹并为该团队设置 Admin 权限。
5. **数据源配置**：搭起一个 Prometheus 数据源并把 Query 权限授予该团队。为了示例目的，部分配置被简化，想了解更多请查看[资源文档](https://registry.terraform.io/providers/grafana/grafana/latest/docs/resources/data_source)。

### 要点与警示

1. **认证头安全**：该配置使用服务账号令牌做认证。绝不要把该密钥硬编码进你的 Terraform 文件。使用变量，并安全地存放敏感信息。
2. **版本控制**：对 Terraform 配置做版本控制固然好，但把含敏感信息的文件提交进仓库要格外谨慎。
3. **状态文件管理**：Terraform 状态文件包含敏感信息。使用带适当访问控制的远程状态存储。
4. **测试**：始终先在非生产环境中测试你的 Terraform 配置。
5. **Grafana 版本兼容性**：确保 Grafana provider 版本与你的 Grafana 实例兼容。
6. **资源命名**：为你的资源使用一致的命名约定，以便配置增长时保持清晰。

### 最佳实践

1. 为可自定义的值使用变量，例如团队名、文件夹名与外部组标识符。
2. 为更复杂的配置实现模块化结构，把关注点分离到不同的 Terraform 模块中。
3. 必要时用 data source 引用已有的 Grafana 资源，而不是总去创建新的。

### 用 Terraform 更进一步

为了给你一个快速起步，并提供一个更循序渐进的方式，我们做了一个 Terraform 工作目录生成器，它会建立 Terraform 工作目录、把你所有的 Entra ID 组映射到 Grafana teams，并预先配置好团队文件夹与团队同步。

访问 [GitHub 仓库](https://github.com/grafana/grafana-team-terraform-generator)了解更多关于如何使用这个工具来自动化你的配置：

## 展望：细粒度资源管理的未来

我们致力于不断改进用户在 Grafana 中组织和管理的资源的方式。可以期待以下进展：

- **文件夹中纳入更多资源：** 扩展文件夹能力，以容纳仪表盘与告警之外的更广泛资源。
- **更先进的团队权限：** 为团队提供细粒度权限控制，让管理员在管理访问时拥有更大灵活性。
- **更顺畅的 IdP 集成：** 借助 SCIM 等特性，进一步简化 SSO 提供方与 Grafana teams 之间的同步流程。

我们对 Grafana 中访问控制的未来、以及这些改进将如何赋能团队在保持安全且结构良好的数据环境的同时有效协作，感到无比兴奋。如果你有任何反馈，欢迎在 GitHub 的 [issue 跟踪器](https://github.com/grafana/grafana/issues)中分享。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意「默认隔离 + 按需共享」的 teams 权限模型与配置流程：

```
  ① IdP 侧（以 Entra ID 为例）
  ┌───────────────────────────────────────────────────────────────┐
  │  用户 ──▶ 组（Group，Object ID）                              │
  │  所有用户角色映射为「None」→ 默认无任何仪表盘/文件夹访问权    │
  └───────────────────────────┬───────────────────────────────────┘
                              │ 登录时同步（仅登录时！）
                              ▼
  ② Grafana 侧
  ┌───────────────────────────────────────────────────────────────┐
  │  Team（名称仅用于展示 + 基础角色如 Datasource Explorer）      │
  │    └─ External group sync 标签                                │
  │         Groups = [Entra 组的 Object ID]                       │
  │         → 登录时自动加入 / 自动移除                           │
  └───────────────────────────┬───────────────────────────────────┘
                              │
                ┌─────────────┴─────────────┐
                ▼                           ▼
  ┌──────────────────────────┐  ┌──────────────────────────────┐
  │  Folder（团队工作区）    │  │  Data source（团队专用）     │
  │    permissions:          │  │    permissions:              │
  │      team = Admin        │  │      team = Query            │
  │    移除原有 Viewer/Editor│  │    移除 Editor/Viewer 权限   │
  │    → 团队可在此建仪表盘  │  │    → 其他人看不到这个数据源  │
  │    → 对其他人不可见      │  │                              │
  │  ⚠ Admin 权限不可移除    │  │                              │
  └──────────────────────────┘  └──────────────────────────────┘

  三种组织结构的取舍
  ┌───────────────┬────────────────────────────────────────────┐
  │ Organizations │ 刚性隔离 → 数据孤岛，协作与透明度受损      │
  ├───────────────┼────────────────────────────────────────────┤
  │ Custom roles  │ 灵活但难管；适合无共享领域的高特权用户     │
  ├───────────────┼────────────────────────────────────────────┤
  │ Teams         │ 平衡点：透明协作 + 受控隔离 + 资源权限 +   │
  │               │ 基于标签的访问控制                         │
  └───────────────┴────────────────────────────────────────────┘

  规模化：Terraform 配置的资源关系
    grafana_team ──┬──▶ grafana_team_external_group（IdP 组映射）
                   ├──▶ grafana_folder_permission（Admin）
                   └──▶ grafana_data_source_permission（Query）
```

> 💡 **译注**：这套方案的核心思路是**「白名单式」权限**：先把所有人压到 `None` 角色（连 Viewer 的默认权限都取消），再通过团队 + 文件夹权限逐个「授予」，而不是从「人人可见」往下收权。这样新增仪表盘天然是私有的，不会因为某人忘了设权限而泄露。有几个实操细节值得注意：① 外部组同步**只在用户登录时发生**，所以离职或转组的人如果不再登录，其团队成员身份不会自动更新，长期不清洗会留下权限残留；② 文件夹的 **Admin 权限不可移除**，一旦授出就无法通过 UI 收回，只能删文件夹，所以授予前要想清楚；③ 示例 Terraform 里 `auth` 那行原文明确标注了 "Insecure"，正确做法是用变量 + 环境变量或密钥管理系统注入服务账号令牌，绝不能把令牌提交进仓库——Terraform state 文件同样会明文记录敏感值，所以需要远程加密状态存储。

---

## 总结

**关键结论**

- 1. 建立直接联动： 把你现有的用户目录与 Grafana 同步，自动填充平台内的 teams
- 2. 把团队映射到资源： 轻松地把 Grafana teams 映射到专属文件夹，确保每个团队都有存放仪表盘与资源的工作区
- 2. 为更复杂的配置实现模块化结构，把关注点分离到不同的 Terraform 模块中

**行文脉络**

- 为什么我们推荐用 teams 而不是 organizations 与自定义角色
- 配置你的实例
- 创建 teams
- 同步团队成员
- 把团队连接到数据源
- 如何搞定规模化下的访问管理
- 展望：细粒度资源管理的未来

*（本段由正文结构与核心要点自动整理。）*
