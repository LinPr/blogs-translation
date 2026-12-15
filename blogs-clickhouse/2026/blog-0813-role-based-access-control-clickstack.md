# ClickStack 推出基于角色的访问控制（RBAC）

> 原文标题：Announcing Role Based Access Control in ClickStack
> 原文链接：https://clickhouse.com/blog/role-based-access-control-clickstack
> 发布日期：2026-04-01
> 原文作者：Mike Shi

---

## 核心要点

- Managed ClickStack 上线 **RBAC**（基于角色的访问控制），这是 ClickStack 发布以来呼声最高的功能之一。
- 覆盖的资源类型包括 dashboard、saved search、source、alert、webhook、notebook；每种资源有 **no access / read / manage** 三档权限。
- 默认每种资源类型只用一条策略，切到细粒度模式后可为角色定义多条互相独立求值的规则，按 name、ID、tags 等属性匹配。
- 用户体系仍然托管在 ClickHouse Cloud：用户在 Cloud 层被邀请进组织，再在 ClickStack 的 Team Settings 里分配角色；用 ClickStack 至少需要 SQL console 只读权限，要开 alert 等功能则需要 admin 权限。
- 数据行级访问（例如「只能看 payment Service 的日志」）目前仍要靠在 ClickHouse 里配置 `sql-console-role:<email>` 角色，属于跨两层的拆分模型，官方计划后续把它收进 ClickStack。
- 新用户可配置一个默认角色，减少逐个手工分配的运维成本。

## 导读

这是 ClickStack 发布 RBAC 能力的公告。它要解决的问题很具体：在此之前，一个 ClickStack 实例里的所有用户共享同一套权限，团队若想隔离访问，唯一手段是开多个 HyperDX 实例，各自配连接凭证和数据源——等于用环境级隔离来模拟产品内的权限控制，代价是重复搭建和更高的运维开销。文章交代了新模型的三层结构：角色、资源类型上的三档权限、以及可选的多条细粒度规则；也交代了它和 ClickHouse Cloud 用户生命周期管理的分工。最后一部分值得留意：作者没有把这次发布说成终点，而是明确点出行级访问目前仍需在 ClickHouse 侧配置角色，是已知的短板。

---

我们上线了 ClickStack 发布以来呼声最高的功能之一：Managed ClickStack 的**基于角色的访问控制**（Role-Based Access Control，RBAC）。ClickStack RBAC 让团队可以按角色定义权限，控制谁能访问 dashboard、saved search、notebook 这类具体资源。权限既可以给到很宽的范围，也可以收窄到单个资源；同时还能管控谁可以创建、修改或管理平台上的关键功能。

这让平台达到了企业级可用的状态，也为更高级的访问控制打下基础——后续更新计划扩展 RBAC 的能力，例如行级访问控制。

## RBAC 的基础

在 RBAC 之前，所有 ClickStack 用户属于同一个组，在整个应用内共享同一套权限，无法在单个实例内部区分不同用户或不同团队的访问范围。

要引入任何程度的隔离，团队只能依赖多个独立的 HyperDX 实例。每个实例配置自己的连接凭证和数据源，实际上是在**环境层面**而不是在产品内部做访问切分。这虽然为限制底层数据的访问提供了一种绕行办法，但代价是重复的搭建和更高的运维开销。

这个模型无法适应真实团队的使用方式。它没有办法控制对某个 dashboard 的访问、没有办法强制只读权限，也无法限制 dashboard 创建或 notebook 这类功能的使用。显然，访问控制需要一种更灵活、更集中的方式。

## 基于组的访问控制模型

从用户反馈来看，ClickStack 显然需要一套更灵活的、基于组的访问控制方式。RBAC 的核心是引入「定义角色并把用户指派到角色」的能力，每个角色掌管平台上一批关键资源的访问权限，这些资源包括 dashboard、saved search、source、alert、webhook 和 notebook。

对每种资源类型，角色可以被赋予三档访问级别之一：无访问（no access）、只读（read）、管理（manage）。这个模型覆盖了大多数场景，让团队可以决定谁能看数据、谁能改东西、谁拥有完全控制权。管理权限允许用户创建、编辑和删除资源，只读权限则保证可见性而不带来被修改的风险。

![example_role.png](https://clickhouse.com/uploads/example_role_9592821de7.png)

除了资源访问，RBAC 还在角色层面引入了管理权限的控制。团队可以定义哪些角色能看到团队成员及其被分配的角色，同时把管理用户与权限这类敏感操作限制为仅管理员可用。这样就把「消费数据的用户」和「负责治理访问的用户」清楚地分开了。

## 细粒度控制

虽然在资源层面赋予无访问、只读、管理三档权限已经是一个扎实的基础，但很多团队需要更精确的控制。为此，ClickStack 的 RBAC 支持细粒度的访问规则，允许把权限收窄到特定资源，而不是统一施加。

![manage_role.png](https://clickhouse.com/uploads/manage_role_7775b966a9.png)

默认情况下，每种资源类型只用一条访问策略，作用于该类型的所有资源。切换到细粒度控制后，角色可以定义多条访问规则，每条规则独立求值。只要资源匹配任意一条规则，该组内的用户就能访问它；不匹配的资源则保持不可访问。这样就能只把与某个团队或某个角色相关的资产挑出来开放。

![fine_grained_control.png](https://clickhouse.com/uploads/fine_grained_control_824d3ea149.png)

访问规则可以用资源的属性来定义，例如 name、ID 或 tags。比如上图中，该角色被授予了对所有包含「errors」一词的 saved search 的只读权限，以及对任何打了某个团队标签的 search 的管理权限。每条规则同时指定**匹配条件和访问级别**，从而形成一个灵活、有针对性的权限模型。同样的细粒度过滤也可以用在 dashboard、source 和 notebook 上。

关于支持的过滤条件完整定义，请参阅 [RBAC 文档](https://clickhouse.com/docs/use-cases/observability/clickstack/rbac)。

## 与 ClickHouse Cloud 集成

ClickStack 的 RBAC 被设计为与 ClickHouse Cloud 无缝协作，保证用户管理与权限在整个平台上保持一致。用户在 ClickHouse Cloud 层面管理：他们被邀请加入一个组织，并通过 Cloud 控制台获得基础访问权限。

![cloud_users_roles.png](https://clickhouse.com/uploads/cloud_users_roles_bb0173e545.png)

一旦用户以成员身份获得了 ClickHouse Cloud 的访问权，他就会出现在 ClickStack 的 Team Settings 界面里，可以在那里被分配角色。用户至少需要 SQL console 的只读权限才能使用 ClickStack；而完整的管理员需要 SQL console 的 admin 权限——启用 alert 这类功能时这是必需的。

这个模型把用户生命周期管理集中在 ClickHouse Cloud，而 ClickStack 只负责应用内部的基于角色的权限。落到实践中，就是团队在 Cloud 层管理「用户是谁、能访问什么」，再用 ClickStack 的角色控制「该用户在可观测性工作流里能看到什么、能做什么」。

为了让体验尽可能顺畅，新用户会被分配一个默认角色——这个可以在 ClickStack 的团队设置中配置。

![security_policies.png](https://clickhouse.com/uploads/security_policies_ec73a11cf5.png)

## 进一步增强控制

这个版本为 ClickStack 的 RBAC 建立了基础，但它只是第一步。虽然它引入了对功能和资源的结构化控制，但很清楚的一点是：访问策略需要变得更细，并且要从应用层延伸到数据本身。

目前，在数据层面限制访问通常要在 ClickHouse 中配置权限，再把这些权限映射到特定的连接和数据源。实践中，ClickStack 的 source 映射到表，因此可以通过上面描述的细粒度权限，控制哪些角色能看到或使用这些 source，从而限制访问。这在需要在表级别限制访问的场景下是够用的。

但行级访问会带来额外的复杂度。在这种场景下，不同角色可以访问每个 source 中不同的行，通常通过 SQL 过滤条件来定义，例如「只能访问 payment Service 的日志」。

要在今天做到这一点，管理员必须通过 ClickHouse 本身来管理访问：为[单个 SQL console 用户分配角色](https://clickhouse.com/docs/cloud/security/common-access-management-queries#granular-access-control)。这些角色遵循 `sql-console-role:<email>` 的命名模式，定义控制每个用户对特定数据集访问的权限。这些 SQL console 用户会出现在 ClickStack 中，可以像前面描述的那样被指派到一个 ClickStack 角色。

> 💡 **译注**：这里之所以会出现「角色要在两个地方各定义一次」的割裂，是因为两套授权系统解决的是不同层面的问题。ClickHouse 的角色管的是**数据层**——谁能查哪张表、哪些行，鉴权发生在 SQL 执行路径上，ClickStack 无法绕过；ClickStack 的角色管的是**应用层**——谁能看哪个 dashboard、能不能建 notebook，鉴权发生在 HTTP API 上。要表达「某个角色只能看 payment Service 的日志」，其实需要两层同时收窄：ClickStack 侧限定可见的 source，ClickHouse 侧限制该用户在这个 source 背后的表上能读到哪些行。眼下只能分别配置，所以用户数和角色数一多，两边就很容易不同步。

虽然这带来了一定程度的控制，但它引入了一个拆分模型：角色在 ClickHouse 里定义一份，在 ClickStack 里另外定义一份，管理员必须在两层之间协调权限。随着用户数和角色数增长，这会很快变得难以管理，也没法有效扩展。

我们的目标是把这一层控制直接带进 ClickStack。后续更新将聚焦于支持更细粒度的数据访问，以及能够在角色层面定义过滤条件，以满足这些行级访问需求。这将让团队在一个地方同时管理应用访问和数据访问，而不必依赖割裂的或手工的绕行方案。

## 结语

RBAC 是 ClickStack 向前迈出的重要一步，为平台内的资源和流程带来了结构化、可扩展的访问控制。通过引入角色、细粒度权限以及与 ClickHouse Cloud 的无缝集成，团队现在能以更高的精度管理访问，同时降低运维开销。

我们计划继续扩展这些能力，覆盖更细粒度的数据访问。敬请期待后续更新。

## 总结

- **RBAC 解决的是「单实例内部无法区分用户」这个结构性问题。** 在此之前唯一的隔离手段是开多个 HyperDX 实例，用环境级隔离代替产品内权限，代价是重复配置和维护成本。
- **权限模型简单到能预测：** 六类资源（dashboard、saved search、source、alert、webhook、notebook）× 三档级别（no access / read / manage），再加上角色级的管理权限开关。
- **细粒度规则是「多条独立求值的白名单」。** 默认一条策略管全类型；切换后每条规则各自带匹配条件和访问级别，资源命中任一规则即可访问，未命中即不可访问——注意这是白名单语义，不匹配就等于拒绝。
- **用户身份归 ClickHouse Cloud，应用权限归 ClickStack。** 别指望只在 ClickStack 里建账号；用户必须先作为组织成员出现在 Cloud 中，且需要相应的 SQL console 权限（只读用于基本使用，admin 用于 alert 等）。
- **行级访问目前仍是已知缺口。** 现阶段要靠在 ClickHouse 侧配置 `sql-console-role:<email>` 角色，与 ClickStack 角色形成两层协调，规模一大就容易失配；官方已明确要把过滤条件下沉到角色层。
- **上线前记得配置默认角色。** 新用户会套用团队设置里的默认角色，否则容易一上来权限过大或过小。
