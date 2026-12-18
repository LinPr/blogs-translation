# 在 Grafana 中管理访问权限：用 teams、roles 与真实模式走通单 stack 之路

> 原文标题：Managing access in Grafana: a single stack journey with teams, roles, and real-world patterns
> 原文链接：https://grafana.com/blog/managing-access-in-grafana-a-single-stack-journey-with-teams-roles-and-real-world-patterns/
> 发布日期：2025-09-08

---


## 核心要点

- 在这个假设里，我属于一支为 50 人工程组织服务的可观测性团队，而我今天的目标是为各个工程团队把 Grafana 搭好
- 为了帮你和你的组织保持清晰、协作与安全，我们建议把所有用户放进同一个 Grafana Cloud stack，用 teams、roles 与 folders 来管理访问权限
- 在这个过程中，我想减少搭建与维护的工作量
- 我也要确保团队能访问到正确的 dashboard 与数据，避免互相踩到对方的工作，同时在需要时仍能协作
- 用单个 stack，我能得到统一的 SSO、集中式配置与 plugin 管理

## 导读

当多个团队一起用 Grafana 时，事情会开始变得有点乱。dashboard 堆成山，权限变得不清楚，团队之间还会不小心覆盖掉彼此的工作。（全文分 8 个小节展开。）

---

为了帮你和你的组织保持清晰、协作与安全，我们建议把所有用户放进**同一个 Grafana Cloud stack**，用 teams、roles 与 folders 来管理访问权限。为说明这一点，我会分享一个假设性的例子，展示如何把这件事落到三个团队上实践。

我们开始吧！

## 三个团队，一个 stack

设想现在是周一早上，我端着咖啡坐下准备开始一天的工作。在这个假设里，我属于一支为 50 人工程组织服务的可观测性团队，而我今天的目标是为各个工程团队把 Grafana 搭好。

在这个过程中，我想减少搭建与维护的工作量。我也要确保团队能访问到正确的 dashboard 与数据，避免互相踩到对方的工作，同时在需要时仍能协作。所有这些我都在**单个 Grafana Cloud stack** 里完成——不需要多 stack 的复杂度。

在我们的设置里，有三个团队：

- **Team A** 构建产品功能，需要对自己的 dashboard 与 data source 有自治权。
- **Team B** 负责数据工程，需要对自己的 dashboard 有自治权。
- **Team C** 是我们的可观测性团队（也就是我们），我们担任 Grafana stack 的管理员。

> 注意：本文聚焦于你在 Grafana Cloud 中需要遵循的步骤。不过，同样的基本概念在 Grafana Enterprise 中也可以照做。

## 1. 创建 stack

用[单个 stack](https://grafana.com/docs/grafana-cloud/security-and-account-management/cloud-stacks/?pg=blog&plcmt=body-txt)，我能得到统一的 SSO、集中式配置与 plugin 管理。同样重要的是：把一切放在一个 stack 下，意味着团队之间不会被隔离成孤岛。他们能发现彼此的 dashboard、分享工作、相互学习。

当所有人都在一个 stack 里工作，协作会容易得多。一个团队做出来的 dashboard 可以直接分享给其他团队，而不必在多个 stack 之间复制。团队可以选择开放特定的 folder 或 dashboard，鼓励复用与交叉学习，同时仍然保持对自己工作的所有权。

像「Everyone」这样的共享空间，让发布面向管理层（executive）的 dashboard 或跨团队指标变得简单，所有团队都能从中受益。而且因为一切都在同一个环境里，当团队重组、跨组协作、或临时聚在一起攻坚新项目时，用户能轻松适应。

## 2. 创建团队及其 folder

我先以 Viewer 角色[作为默认角色](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=blog&plcmt=body-txt#auto_assign_org_role)添加新用户。这是一个安全基线：他们能看到一切，但什么都不能改。

每个团队都需要被加进同一个 stack，并创建为一个 [Grafana Team](https://grafana.com/docs/grafana/latest/administration/team-management/configure-grafana-teams/?pg=blog&plcmt=body-txt#create-a-grafana-team)。为此，我为每个团队创建一个他们能管理的 [folder](https://grafana.com/docs/grafana/latest/dashboards/manage-dashboards/?pg=blog&plcmt=body-txt#create-a-dashboard-folder)，并授予他们 `fixed:teams:read` [fixed role](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/?pg=blog&plcmt=body-txt#fixed-role-definitions)。这意味着他们能把自己团队 folder 里的东西分享给其他团队，以鼓励协作与相互学习。

我把 Team C 升级到 Admin 角色，好让他们能管理实例中的所有资源。

为了鼓励创造力同时保持整洁，我为每位团队成员创建一个个人 folder，供他们起草内容，准备好之后再移到团队 folder 里。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F4c1a9e7b32%2Fiam-teams-folders.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

*stack 中的 teams 与 folders，以及授予 Team A 的权限*

## 3. 设计顶层 folder 结构

我会限制顶层 folder 的数量，以保持组织有序与安全。我们会有一个「Everyone」folder 存放所有团队都能管理的共享内容，一个「Admins」folder 存放只有我们能访问的敏感内容（也就是 Team C 的 folder），再加上每个团队各一个 folder。

这个设置帮用户快速理解该去哪儿、能访问什么、能管理什么。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F8b2d6f1c47%2Fiam-top-level-folders.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

*stack 中的 teams 与 folders，以及授予 Team A、Team B 的相关 admin 权限*

## 4. 配置数据访问

接下来，我聚焦于团队如何与数据交互。所有团队都把指标转发到一个共享的数据库 tenant，但并非每个人都应该看到全部数据。我创建一个共享的 metrics [data source](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)，并基于**按团队配置的 label based access controls（LBAC）**，只授予每个团队查询其那一片数据的权限。这样我们既维持了集中的可观测性管道，又保留了数据隔离。

我给所有团队授予 `datasources:explorer` [fixed role](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/?pg=blog&plcmt=body-txt#fixed-role-definitions)，好让他们能用 Drilldown app 方便地探索 data source。

不过 Team A 需要为产品特定用例构建并管理自己的 data source。对他们，我授予 `datasources:creator` fixed role，好让他们能独立创建与管理自己的 data source。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F5d3e8c2a91%2Fiam-datasources.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

*stack 中的 teams 与 data source，以及授予 Team A、Team B 的相关权限*

## 5. 考虑非 folder 资源与 stack 级权限

并非所有 Grafana 资源都放在 folder 里。Service account、alert contact point、[Fleet Management](https://grafana.com/docs/grafana-cloud/cloud-fleet-management/?pg=blog&plcmt=body-txt) collector，以及其他功能资源都在 stack 层级管理。对这些资源，我会查看团队管理 UI 里的角色选项，谨慎地给团队分配 [fixed role](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/?pg=blog&plcmt=body-txt#fixed-role-definitions)。

例如，我给团队授予 Frontend Observability 的 writer fixed role，好让他们能创建与管理 service。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F2f7b9d4e63%2Fiam-frontend-obs.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

*stack 中的 Grafana Cloud Frontend Observability 资源，以及授予 Team A 的相关权限*

## 6. 用 Terraform 与 SSO 扩展

一旦这个模型跑起来了，我就把它代码化。

所有新用户通过 Identity Provider 经由 [SCIM](https://grafana.com/blog/2024/09/10/introducing-scim-support-in-grafana-cloud/?pg=blog&plcmt=body-txt) 加入（这个例子里我用 Okta）。在他们同步进来时，会根据 Okta 的 group 成员关系自动分配到正确的团队。我用 [role sync](https://grafana.com/docs/grafana-cloud/security-and-account-management/set-up-sso-in-grafana-cloud/saml-team-role-mapping/?pg=blog&plcmt=body-txt#configure-role-sync-for-saml) 逻辑给我们团队分配 Admin 角色而不是默认角色（我把默认设成了 Viewer）。

我用 Terraform 为团队配置 [folder](https://grafana.com/docs/grafana/latest/administration/provisioning/?pg=blog&plcmt=body-txt#dashboards)、[fixed role](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/rbac-provisioning/?pg=blog&plcmt=body-txt) 与共享 data source 的 [LBAC 规则](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/rbac-provisioning/?pg=blog&plcmt=body-txt)。

假设我需要新增一个叫 Team D 的团队。现在我只需要把新的 Okta group 推送到 Grafana，跑一下我的 Terraform 脚本，然后他们就会自动被配置好、可以开始用 Grafana 了。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x760%2F2d66109666%2Fiam-terraform-sso.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

*从 Okta 添加新的 Team D，并用 Terraform 自动化其余 IAM 配置*

## 下一步

把 Grafana 中的访问与权限做对，是释放其全部潜力的最佳方式之一。有了正确的结构，团队能更容易协作、在不增加额外开销的前提下保持安全，并在彼此工作之上构建，而不是从零开始。若想更深入理解这些想法，以下资源会有帮助。

我们的[最小权限自定义角色讲解博客](https://grafana.com/blog/2025/04/23/how-to-use-custom-roles-and-least-privilege-in-grafana-cloud/?pg=blog&plcmt=body-txt)会带你走一遍如何设计简单而安全的角色，让人只拥有需要的访问权限。我的 [metrics data source 的 LBAC 演示](https://grafana.com/blog/2024/10/02/how-to-set-up-label-based-access-control-in-grafana-cloud/?pg=blog&plcmt=body-txt)展示了如何让每个团队清楚看到自己的数据，同时仍受益于共享管道。我们[介绍 SCIM 的博客](https://grafana.com/blog/2024/09/10/introducing-scim-support-in-grafana-cloud/?pg=blog&plcmt=body-txt)则涵盖了如何把 Grafana 接到你的身份提供方，让引入新用户变得简单、并随着组织成长保持权限同步。

把它们放在一起看，这些资源会帮你把单 stack 模型落到实践里，让你的团队从 Grafana 中获得最大的价值。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意这套权限模型的四层结构：

```
 Stack 层级（所有团队共享）
 ┌──────────────────────────────────────────────────────────────┐
 │ 统一 SSO · 集中配置 · plugin 管理                              │
 │                                                              │
 │  非 folder 资源：service account / contact point /            │
 │  Fleet Management collector / Frontend Observability service │
 │  └── 通过 team + fixed role 授权（stack 级）                   │
 └───────────────────────────┬──────────────────────────────────┘
                             ▼
 Folder 层级（顶层保持少量）
 ┌──────────────────────────────────────────────────────────────┐
 │  Everyone  │  Admins (Team C)  │ TeamA │ TeamB │ 个人草稿      │
 │   全员可管   │    仅我们可见      │ 团队可管│ 团队可管│ 每人一个   │
 └───────────────────────────┬──────────────────────────────────┘
                             ▼
 Data 层级（共享管道 + 切片授权）
 ┌──────────────────────────────────────────────────────────────┐
 │  一个共享 metrics data source                                 │
 │  ├─ LBAC：Team A 只看到 label 匹配自己的 series               │
 │  ├─ LBAC：Team B 只看到自己那一片                             │
 │  └─ datasources:explorer → 全员可用 Drilldown 探索            │
 │                                                              │
 │  Team A 额外：datasources:creator → 可自建 data source        │
 └───────────────────────────┬──────────────────────────────────┘
                             ▼
 自动化层
 ┌──────────────────────────────────────────────────────────────┐
 │  Okta group ──SCIM──▶ 用户自动入团队                            │
 │  Okta group ──role sync──▶ Team C 得 Admin，其他人得 Viewer    │
 │  Terraform ──▶ folder + fixed role + LBAC 规则                │
 │  ⇒ 新增 Team D = 推 group + 跑 Terraform = 完成                │
 └──────────────────────────────────────────────────────────────┘
```

四层各有各的机制，但共同遵守同一条原则：**默认给最少，其余靠显式授予**。

> 💡 **译注**：**先理解 LBAC（label based access control）为什么是这套方案的技术支点，否则会觉得"共享一个 data source"很不安全**。直觉上，要让团队数据隔离，最直接的做法是**每个团队一个 data source**——各连各的后端。但这在多租户 TSDB（比如 Grafana Cloud Metrics / Mimir）里行不通得很好：**你要为每个团队维护一套凭证、一套配置、一套故障排查路径**，而且**共享的采集管道就断了**。**LBAC 的思路完全不同**：只有一个 data source、只有一个后端 tenant，但**在查询时按 label 过滤**——Team A 的查询会被自动注入一个类似 `{team="a"}` 的约束，它**在查询层面就看不到别人的 series**。**这个设计的关键优势是**：管道集中（一套采集、一套运维），**但可见性按 label 切分**。**代价是它依赖 label 的正确性**——如果你的 metrics 里没有可靠的 team/pod/namespace 之类 label，LBAC 就无从下手。**所以实践顺序必须是：先保证 label 规范，再上 LBAC**，反过来会做出一个"看起来隔离了、其实谁都能看到全部"的假安全。

> 💡 **译注**：**「默认 Viewer，而不是 Editor」这条看似平淡的设定，其实是整套方案里最重要的一条安全决策**。文中说 Viewer 是「a safe baseline：they can see everything, but they can't change anything」。**为什么默认值这么关键**？因为**默认值决定了绝大多数用户的实际权限**——绝大多数人不会去申请权限变更，所以默认值就是事实上的权限分布。**如果默认是 Editor**，那么任何人加进来就能改任何 dashboard，一次误操作就能让全公司的图表变形，而且**事后追责极难**（因为日志里只显示"某人改了"，而这个人可能是无心之失）。**如果默认是 Viewer**，那么每一次写权限都是一个**显式的、有记录的、经过思考的决定**。**这个"默认最小权限（least privilege）"原则的实践难点在于"摩擦"**——人们会抱怨"为什么我不能改"。**文中的解法很值得学**：它给每个人一个**个人 folder 供他们完全自由地管理**（起草、试验），只在"共享的、会影响他人的"资源上收紧。**这样既保证了安全，又给了每个人一块可以随便折腾的地方**——把"摩擦"转移到了一个无害的位置。

> 💡 **译注**：**`datasources:explorer` 与 `datasources:creator` 这两个 fixed role 的区分，展示了一个成熟权限设计的典型做法：把「用」和「建」拆开**。注意文中的分配逻辑：**所有团队**都拿到 `explorer`（能用 Drilldown 探索已有的 data source），**只有 Team A** 拿到 `creator`（能自己建 data source）。**为什么要这样拆**？因为**"创建 data source" 是一个高权限动作**——它意味着可以指向任意后端、配置任意凭证。如果所有人都能建，那 LBAC 的隔离就形同虚设（Team B 完全可以自己建一个绕过 LBAC 的 data source）。**但"使用已有的 data source 探索数据"是低风险、高价值的**——它让每个团队都能自助分析，而不需要经过可观测性团队。**这个拆分模式可以推广**：把权限按「读 / 写 / 建」三个层次切开，而不是笼统的"编辑权"。**很多权限事故的根源就是把"能改内容"和"能改配置"混成了一个角色**——前者是日常操作，后者是架构变更，风险量级完全不同。

> 💡 **译注**：**第 5 节「并非所有资源都在 folder 里」是整个模型最容易被漏掉、也最容易出事的部分，值得单独强调**。前四节搭的是一个很整齐的「folder = 权限边界」心智模型，但**这个模型在第 5 节被打破了**：service account、contact point、Fleet Management collector、Frontend Observability service——**这些资源根本没有 folder 概念，它们活在 stack 层级**。**这意味着你无法用 folder 权限去约束它们**，必须单独用 team + fixed role 授权。**为什么这里容易出事**：因为它打破了"我只要管好 folder 就行了"的直觉。**举个具体的坑**：你精心设计了 folder 权限，Team A 只能看自己的 dashboard——但**如果他们同时拥有 alert contact point 的写权限，他们就可以把告警发到任意 webhook**，包括别人的。**或者**：他们有 service account 的创建权限，就能生成一个长期 token 绕过所有 UI 层的限制。**所以实践上必须做一次"资源清点"**：把所有 Grafana 资源类型列出来，逐一确认它归 folder 管还是归 stack 管，**没有一个统一的心智模型可以覆盖全部**。**这也解释了为什么下一节要立刻上 Terraform**——当权限分布在两层、多种资源类型上时，手工维护必然出错。

> 💡 **译注**：**最后用 SSO + Terraform 收尾，这一段的价值不在"自动化"三个字，而在于它把权限模型从「配置」变成了「声明」**。注意作者的流程：**Okta group 是唯一的事实来源**——用户属于哪个 group，决定他进哪个团队；Terraform 是唯一的手段——folder、fixed role、LBAC 规则全由代码定义。**这个组合解决了一个手工配置永远解决不了的问题：一致性**。当有 50 个人、3 个团队时，手工点几下还行；但当组织增长到几百人、十几个团队，**手工配置的权限必然出现漂移**——有人离职了没移除、有人换组了权限没撤、某个 folder 漏授了权限。**而声明式的做法让"当前应该是什么状态"变得可查询、可审计、可回滚**。**那句「新增 Team D 只需推 group + 跑 Terraform」正是这个模型的回报**——它把一个原本需要几十步、容易漏项的操作，压缩成两个原子动作。**不过要提醒一句实践中容易忽略的点**：**Terraform 管理的是"声明过的"资源，手工创建的资源会成为"影子资源"**。如果有人在 UI 里手动建了一个 folder 或授予了一个角色，Terraform 并不知道它的存在，也就不会去修正它。**所以上 Terraform 的前提是：把手工操作关掉（或用只读权限限制住）**，否则会出现"代码说一套、实际是另一套"的分裂状态。

---

## 总结

**关键结论**

- 在这个假设里，我属于一支为 50 人工程组织服务的可观测性团队，而我今天的目标是为各个工程团队把 Grafana 搭好
- 为了帮你和你的组织保持清晰、协作与安全，我们建议把所有用户放进同一个 Grafana Cloud stack，用 teams、roles 与 folders 来管理访问权限
- 在这个过程中，我想减少搭建与维护的工作量

**行文脉络**

- 三个团队，一个 stack
- 1. 创建 stack
- 2. 创建团队及其 folder
- 3. 设计顶层 folder 结构
- 4. 配置数据访问
- 5. 考虑非 folder 资源与 stack 级权限
- 6. 用 Terraform 与 SSO 扩展
- 下一步

*（本段由正文结构与核心要点自动整理。）*
