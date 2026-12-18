# 如何在 Grafana 中最好地组织团队与资源

> 原文标题：How to best organize your teams and resources in Grafana
> 原文链接：https://grafana.com/blog/how-to-best-organize-your-teams-and-resources-in-grafana/
> 发布日期：2022-03-15

---

## 核心要点

- Grafana 里有三种隔离手段，推荐度从高到低是：**Folders + Teams**（灵活共享）> **Instances / Stacks**（真正隔离）> **Orgs**（介于两者之间，两头不占）。
- 用户组织资源的四个动因是：安全（客户 A 看不到客户 B）、整洁（面板与告警不混在一起）、成本归属（向部门/客户计费）、配置差异化（版本、认证、插件按需不同）。
- **Orgs 很少被推荐**：它比 Folders 少了「可选共享」的灵活性，又比 Instances 少了配置级隔离（所有 Org 共享同一份 Grafana 配置、认证提供方、feature toggle 和品牌定制），且 Grafana Cloud 里根本没有 Org。
- 选型的判断标准只有一条：是否需要**真正的隔离**（信息绝不跨团队泄漏）。需要 → Instance/Stack；不需要 → Folders + Teams。
- Folders 的硬限制是「只有部分资源能放进文件夹」：dashboard、library panel、alert 可以；data source、annotation、report、playlist、API key、snapshot 不行，后者的权限粒度各不相同。

## 导读

只要一家公司用 Grafana 服务多个团队、部门或外部客户，就会撞上同一个问题：怎么在「共享」和「隔离」之间划线。这篇文章把 Grafana 的三套组织机制摆在一起，先说清用户的四个真实动因，再用三个客户案例说明各自的适用场景，最后给出 Grafana Labs 自己的推荐顺序和产品路线图。最有价值的部分是「限制」小节——Orgs 为什么被劝退、Folders 为什么管不住 annotation 和 report，这些都是选型时最容易漏掉、上线后最难回退的细节。如果你正在为多租户 Grafana 做设计，这篇是 2022 年时点的权威口径。

---

几乎所有把 Grafana 用作可观测性或数据可视化服务的公司，都有多个团队、事业部或自己的客户要服务。

这些团队（下文用小写的「team」作为团队/事业部/客户的统称）各自都需要入驻，最好能走自助流程；需要学会怎么上手；还需要管理和共享（或至少能看见）自己的资源，比如 data source、dashboard、alert，甚至用户。此外，Grafana 的运维者也想要一套易于管理、能通过 provisioning 和 API 自动化的体系。

[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 内部存在多种组织资源和权限的结构。这里我们要为那些希望在 Grafana 中[组织人员与资源](https://grafana.com/docs/grafana/latest/manage-users/manage-teams/?pg=blog&plcmt=body-txt)、[保证数据安全](https://grafana.com/blog/2022/02/22/how-secure-is-your-grafana-instance-what-you-need-to-know/?pg=blog&plcmt=body-txt)、为用户裁剪 Grafana 体验、并尽量降低管理开销的人，给出我们的建议和未来计划。

## 为什么要组织起来？

用户告诉我们，在 Grafana 里组织人员与资源主要有 4 个动因：

1. **安全：** 客户 A 不应该能看到客户 B 的信息。
2. **整洁：** 所有人的 dashboard、alert 等混在一起，事情就变得杂乱无章。
3. **成本归属：** 他们需要追踪成本，并向自己的客户、部门或事业部计费。
4. **配置/定制：** 部门 A 的工作方式不同，希望他们的 Grafana 工作区有较大的配置差异（版本、认证、插件等）。

我们关于在 Grafana 中组织资源和人员的建议，会随这些需求不同而不同。

下图把三种手段放在同一个「隔离强度 vs 灵活度」的坐标上，这是全文所有建议的底层依据：

![三种组织手段的隔离强度自上而下递增：Folders + Teams 灵活但只能管住部分资源；Orgs 隔离更多却无法选择性共享，且所有 Org 共用同一份配置；Instances / Stacks 完全隔离，代价是失去单一玻璃面板、管理成本最高。](/images/posts/grafana/877-how-to-best-organize-your-teams-and-resources-in-grafana/01-isolation-spectrum.svg)

## 什么是「team」？

每个 Grafana 部署都不一样，但 [team](https://grafana.com/tutorials/create-users-and-teams/?pg=blog&plcmt=body-txt) 大致长这样：

- 对一个 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 客户来说，一个 4–8 人的运维团队可能负责可观测性服务（包括 Grafana 本身）。这些用户通常是管理员。
- 类似地，其他服务团队（比如管理某个 PaaS 或数据库的团队）是「two-pizza team（两个披萨能喂饱的团队）」，不到 20 人。
- 这些团队产出的可观测性数据，其受众（比如工程或 devops 组织，甚至外部客户）可能更大，一般在几十人，多则上百人。

## 在 Grafana 中组织团队的最佳实践

以下是我们建议你在 Grafana 中组织人员与团队的方式：

- 在可能的情况下，我们建议你用 **Folder 和 Team** 来组织，以管理对 Grafana 核心资源（如 dashboard 和 alert）的访问。Folder 和 Team 是最容易管理的组织工具，并且允许团队之间灵活共享。我们计划在未来让 folder 和 team 变得更有用。
- 如果你想要真正的隔离——确保团队之间没有任何信息泄漏——我们建议你用 **Instance 或 Stack** 来分隔团队。你可以用 provisioning 在实例之间同步部分资源。
- **我们很少推荐用 Org 来分隔团队**，因为它既没有 Folder 的灵活性，也没有 Instance 和 Stack 的真实隔离能力。另外值得一提的是：Grafana Cloud 中没有 Org。（*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *用「Organization」这个词指* *[grafana.com](https://grafana.com/?pg=how-to-best-organize-your-teams-and-resources-in-grafana&plcmt=in-text)* *上的账号，但这一概念与 Grafana 应用内部的 Organization 并不相同。*）

下面是用每种手段可以共享和/或隔离的资源：

## Folder 和 Team

**Folder** 是资源的容器。目前你可以把 dashboard、library panel 和 alert 放进 folder（但 data source、annotation、report、playlist 这类资源不行）。你可以为 folder 创建 view、edit、admin 权限，这些权限会作用于 folder 内的所有资源。

**Team** 是用户的集合。你可以把权限授予 team，这些权限会作用于该 team 的所有成员。（下文我会用小写「team」指真正的一群人，用大写「Team」指 Grafana 中 Team 这个概念——它把用户分组。）

### 用户案例

在一家 **Grafana Enterprise 客户**那里，每一组 SRE 都会在 Grafana 中对应一个 Team，与他们负责的服务相关联，服务以 Kubernetes namespace 表示。可观测性团队把他们的 Active Directory 组同步到一个 Grafana Team，为该团队创建一个 folder，并给这个团队一个带凭据的 data source，用于从 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)/Thanos 访问自己的 namespace。

在这个案例中，我们会建议用 Folder 和 Team 来组织并管理对 Grafana 核心资源（如 dashboard 和 alert）的访问。

- Folder 和 Team 可以[通过文件 provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/?pg=how-to-best-organize-your-teams-and-resources-in-grafana&plcmt=in-text#provision-folders-structure-from-filesystem-to-grafana?pg=blog&plcmt=body-txt)，也可以[通过 Grafana 的 API](https://grafana.com/docs/grafana/latest/http_api/folder/?pg=blog&plcmt=body-txt) 创建，而 team 可以从 Active Directory、Google Oauth 等 SSO 提供方同步。这意味着你可以用程序实现一套新团队入驻流程：创建 folder、从 SSO 提供方把团队成员同步到 Grafana 的 Team、给该团队授予对某些共享资源的访问权限，并允许团队成员创建和管理自己的 dashboard、alert 与共享 panel。
- Team 还有自己的[偏好设置](https://grafana.com/docs/grafana/latest/manage-users/manage-teams/?pg=how-to-best-organize-your-teams-and-resources-in-grafana&plcmt=in-text#set-team-member-permissions?pg=blog&plcmt=body-txt)，因此你可以为不同的用户群体定制落地页、时区和某些 UI 偏好。这让 Team 加 Folder 成为管理入驻与访问最方便、最灵活的方式。

### 限制

最重要的限制是：只有特定资源能放进 folder，因此也只有这些资源能用 folder 权限做访问控制。有些资源（比如 data source）有自己的权限，可以授予 Team，但另一些没有。如果用户创建了 annotation、report、alert notification channel、API key、Snapshot 或 Playlist，这些资源会在所有 Team 之间共享。

> 💡 **译注**：这个限制的根源在于 Grafana 的权限模型是「资源 → 容器 → 权限」三段式，而 2022 年时只有 dashboard、library panel、alert 实现了「容器」这一层。annotation、report 这类资源没有 folder 概念，权限只能挂在全局或用户层面，所以一旦多团队共用同一个实例，它们天然是公共的。这也是后文路线图里「让更多资源能放进 folder」被列为核心投入方向的原因——不解决它，Folders + Teams 的多租户方案就总有漏洞。

## Grafana Org

**Org** 在 Grafana 内部提供了一定程度的隔离。它的目的是提供完全独立的体验，看起来就像单个实例里有多个 Grafana 实例。多个 Org 比多个 Grafana 实例更易管理、成本更低。**然而，我们很少推荐把 Org 当作分隔团队的方式，因为它既没有 Folder 的灵活性，也没有 Instance 和 Stack 的真正隔离。** Grafana Cloud 中也没有 Org，那里我们建议改用 Stack（见下文）。

### 用户案例

一家**消费科技公司**目前为每个入驻 Grafana 的团队建立一个 Grafana Org。各团队之间基本独立运作。

### 限制

- Org 不如 Folder 灵活：

  - 和 Folder 一样，Org 也分隔对资源的访问，而且隔离的资源比 Folder 更多。但与 folder 不同，你无法选择在它们之间共享什么。Org 会隔离 Team、data source、API key、plugin、dashboard、folder 以及其他资源。
  - 资源无法在 Org 之间共享，除非你写程序在它们之间 provisioning 或同步资源。
  - 用户必须手动从一个 Org 切换到另一个 Org，才能看到它的 dashboard、folder 等。你无法在 Org 之间搜索或移动内容。
  - Org 之间的用户管理更复杂：用户必须在每个 Org 内单独添加/provision 和管理。
- Org 不如 Instance 或 Stack 隔离：

  - 所有 Org 共享同一份 Grafana 配置，这意味着它们无法使用不同的认证提供方（例如一个用 Google Auth、另一个用 Okta）、feature toggle、自定义品牌，或其他存在于实例级别的定制。

## Grafana Instance 与 Grafana Cloud Stack

Grafana Instance 是完全隔离的 Grafana 部署。配置、用户、资源——一切都彼此独立。**如果你想要真正的隔离，我们建议你用 Instance 来分隔团队。** 比如你有两个客户，他们的用户永远不该看到对方的数据。[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 会为每个 [stack](https://grafana.com/docs/grafana-cloud/fundamentals/cloud-portal/?pg=how-to-best-organize-your-teams-and-resources-in-grafana&plcmt=in-text#your-grafana-cloud-stack?pg=blog&plcmt=body-txt) 创建一个新的 Grafana Instance（以及 Grafana Cloud Metrics、Grafana Cloud Logs 和 Grafana Cloud Traces 的租户）。

你可以用 API 或 provisioning 在实例之间同步部分数据（比如 data source）。

关于计费的一点说明：一个 Grafana Enterprise 许可证只适用于单个实例，但你可以为额外实例购买许可证，价格低于第一个实例。如果某个用户在多个实例中都是活跃的，从许可角度看会被计为多个活跃用户。

### 用户案例

一家 **IoT 公司**为每个客户（都是化工厂）管理一个独立的 Grafana 实例。他们本想只用一个实例，但当时没有任何办法用 Folder 或 Team 把 annotation 彼此隔开，所以转而运营多个独立实例。

### 限制

隔离有优点也有代价。如果你想在多个实例之间共享资源，就得用 API 或 provisioning 来做同步。此外，用户不再真正面对「单一玻璃面板（single pane of glass）」——团队要创建链接到公共 dashboard 的告警、或在 UI 里协作编辑 dashboard，都会变得更复杂。管理多个实例和 stack 也更耗时、更复杂。

> **Grafana Cloud Organization**：Grafana Cloud 的 Organization 与 Grafana 的 Org 不是一回事。Grafana Cloud Organization 通常代表整个公司，它可以包含多个 stack，并提供集中式用户管理和计费。如果你想把你从 Grafana Labs 购买的所有 Grafana Cloud 产品在计费、账号管理和管理权限上分开，你可能会建立多个 Grafana Cloud Organization。不过，几乎所有 Grafana Cloud 用户只有一个 Grafana Cloud Organization。

## 下一步

Grafana Labs 计划投入解决用户在 Grafana 扩展到新团队、部门、事业部时遇到的组织问题，例如让你能把更多种类的 Grafana 资源放进 Folder。最终这会演化为针对 Team 的个性化体验，重点是不同的功能、产品和用户流程。

**我们会把投入最重的地方放在 Folder 和 Team 上，作为在 Grafana 中组织人员的方式**，为你提供这些工具：把更多资源组织进 folder、为 Team 分配特定权限、把 Team 与 SSO 提供方同步、把 Service Account（API key）加入 Team、允许 Team 管理自己的资源而不碰其他 Team 的资源，等等。

**我们还计划改进 Grafana 的 provisioning、API 和 as-code 能力，让实例之间的资源管理更容易。**

**我们不打算在 Org 上大量投入**，因为 Folder 和 Team 能以更大的灵活性提供类似的功能。

*如果你还没有使用 Grafana Cloud——开始上手可观测性最简便的方式——* *[立即注册，获取 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，包含不限量的 metrics、logs、traces 和用户，长期保留，以及一个 Enterprise 插件的使用权。*

---

## 总结

- **先问「是否需要真正的隔离」，再选手段**。答案是需要，就不要幻想用 Org 或 Folder 拼凑：跨 Org 的 annotation、report、API key 共享是模型层面的漏洞，不是配置能补的。
- **Folders + Teams 是默认选项**，因为它便宜、灵活、可 provisioning、可对接 SSO，还能给不同团队做落地页与时区定制。代价是覆盖的资源类型有限，遇到 annotation / report / playlist 就得绕路。
- **Org 是被明确劝退的中间态**：它的隔离比 Folder 强、比 Instance 弱，而两端的优点都没拿到——既不能选择性共享，又共享同一份配置（认证、feature toggle、品牌）。
- **隔离不是免费的**：Instance/Stack 换来安全，却拿走了单一玻璃面板、跨团队 dashboard 协作，以及「一个许可证覆盖全公司」的计费模型——多实例里同一个用户会被重复计数。
- **注意同名不同义**：Grafana 的 `Org`、Grafana Cloud 的 `Organization`（通常等于一个公司，内含多个 stack）是两个概念，讨论多租户方案时混用会直接导致架构判断错误。
