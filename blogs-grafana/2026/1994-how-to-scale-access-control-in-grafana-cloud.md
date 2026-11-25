# 如何在 Grafana Cloud 中扩展访问控制

> 原文标题：How to scale access control in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-scale-access-control-in-grafana-cloud/
> 发布日期：2026-07-07

---


## 核心要点

- 在 Grafana Cloud 中认证用户有很多选项，包括与身份提供商的原生集成，以及对通用认证方式的支持
- 对采用这种方式的组织，Grafana 的 SSO 与 SCIM 集成让用户和组可以从身份提供商侧管理，而不必把 Grafana 当作一个独立的身份系统
- 这把他们能做的事扩展到了 Editor 角色默认提供的范围之外
- 要查看支持的方法与集成的完整列表，请看这里
- 当用户在身份提供商中被添加、移除或更新时，这些变更会自动反映到 Grafana Cloud

## 导读

AcmeCloud 没有手动处理一切，而是依赖 SSO（Single Sign-On，单点登录）做身份认证、SCIM（System for Cross-domain Identity Management，跨域身份管理系统）做用户供给（provisioning）。（全文分 2 个小节展开。）

---

SSO 处理用户如何登录，而 SCIM 确保正确的用户与用户组自动出现在 Grafana Cloud 中。在 Grafana Cloud 中认证用户有很多选项，包括与身份提供商的原生集成，以及对通用认证方式的支持。要查看支持的方法与集成的完整列表，[请看这里](https://grafana.com/docs/grafana/latest/setup-grafana/configure-access/configure-authentication/?pg=how-to-scale-access-control-in-grafana-cloud&plcmt=in-text)。

当用户在身份提供商中被添加、移除或更新时，这些变更会自动反映到 Grafana Cloud。同样的概念也适用于用户组：组会直接映射为 [Grafana team](https://grafana.com/docs/grafana/latest/administration/team-management/?pg=how-to-scale-access-control-in-grafana-cloud&plcmt=in-text)。身份提供商中的组通常按职能组织用户，大多数情况下与 Grafana team 对应，因为做同一角色的用户通常有相同的使用场景与权限水平。

结果就是身份的单一事实来源，无需手动对账用户，也不必担心配置漂移。

对采用这种方式的组织，Grafana 的 SSO 与 SCIM 集成让用户和组可以从身份提供商侧管理，而不必把 Grafana 当作一个独立的身份系统。

如果你对 SCIM 供给这个概念不熟，可以看看[这篇博客](https://grafana.com/blog/introducing-scim-provisioning-in-grafana-enterprise-grade-user-management-made-simple/?pg=how-to-scale-access-control-in-grafana-cloud&plcmt=in-text)了解更多。

> **提示：** 在启用 SCIM 之前，先在身份提供商中建立清晰的组命名约定。随着环境增长，这会让权限映射容易得多。

## 用 RBAC 构建分层访问模型

用户现在已同步进 Grafana Cloud，下一步是定义这些用户实际能做什么。

AcmeCloud 选择主要通过基于角色的访问控制（RBAC）来管理访问。这有助于保持可扩展性，同时通过基础角色、team 成员关系与资源级权限的组合，提供更大的灵活性与安全性。要深入了解如何制定 RBAC 策略与配置，请参阅[我们文档中的指引](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/plan-rbac-rollout-strategy/?pg=how-to-scale-access-control-in-grafana-cloud&plcmt=in-text)。

Grafana 中的基础角色奠定地基，其分配从身份提供商映射而来：

- Admin 被赋予 Admin 角色
- 来自 SRE 团队的 AcmeCloud 内部用户获得 Editor 角色
- 承包商完全不给基础角色

这让内部 SRE 团队能广泛访问 dashboard 与数据。他们可以构建 dashboard 与告警，也能跨所有租户查询 metrics、logs 与 traces。唯一还缺的就是配置或更改数据源的能力。

承包商可以登录，但默认面对的是一个空的 Grafana 体验。目前他们在 Grafana 里没有可执行的操作，但他们需要能查看仅包含自己 tenant id 的 dashboard。

为了在基础角色提供的权限之上继续叠加，通过 SCIM 供给出来的 team 被用来分层追加访问权限。

用户从其基础角色以及所属的任意 team 继承权限。这是一个重要区别：Grafana 中的权限是**累加的，而非限制性的**。用户的实际访问权限是所有已分配角色与 team 成员关系的组合。

对来自 SRE 团队的内部用户，一个共享 team 被授予额外能力，包括配置与管理数据源。这把他们能做的事扩展到了 Editor 角色默认提供的范围之外。

对正在设计自己访问模型的组织，一个有用的起点是先分配所需的最小角色，然后用 team 按需追加额外能力。

> **提示：** 避免把高权限的基础角色当作捷径。随着职责演进，team 通常是更可扩展的访问管理方式。

## 用 team 与 folder 限制 dashboard 可见性

承包商被归入按租户划分的 team，在这一层不追加任何额外能力。相反，访问通过 folder 权限控制。

每个 team 被赋予对某个特定 dashboard folder 的查看权限，因此承包商只能看到与自己租户相关的 dashboard，别的一概看不到。

folder 权限提供了一种简单可扩展的方式来划分 dashboard 可见性，无需为每个客户创建独立的 Grafana 实例。

对 AcmeCloud 来说，这种方式在运营简洁性与租户隔离之间取得了平衡。管理多个客户、业务单元或环境的组织，往往会发现 folder 权限是切分 dashboard 访问最简单的方式之一。

> **提示：** 设计 folder 结构时把未来的增长考虑进去。以后重新整理几百个 dashboard 会变成一项大工程。

下图示意 AcmeCloud 的分层访问模型：

```
   身份提供商（单一事实来源）
   ┌────────────────────────────────────────┐
   │ 用户 / 组                              │
   │   · 组命名约定 ← 启用 SCIM 前先定好    │
   └───────┬────────────────────────────────┘
           │ SSO（认证）  +  SCIM（供给：用户/组）
           ▼
   ┌──────────────────────────────────────────────────────┐
   │ Grafana Cloud                                        │
   │                                                      │
   │  第 1 层：基础角色（从 IdP 映射）                    │
   │    Admin  ← 管理员                                  │
   │    Editor ← SRE 内部用户                            │
   │    （无） ← 承包商                                  │
   │                                                      │
   │  第 2 层：team（SCIM 供给，权限累加）                │
   │    SRE shared team → + 数据源配置/管理               │
   │    承包商 team     → 不追加能力                      │
   │                                                      │
   │  第 3 层：folder 权限（租户隔离）                    │
   │    承包商 team A → 仅看 tenant A 的 folder           │
   │    承包商 team B → 仅看 tenant B 的 folder           │
   └──────────────────────────────────────────────────────┘

   关键：权限 = 基础角色 ∪ 所有 team 权限 ∪ 资源级权限（累加）
```

> 💡 **译注**：文中那句"权限是**累加的，而非限制性的**"（additive, not restrictive）是整篇的技术核心，也是最容易踩坑的地方——它意味着**你无法用"不给某个 team 权限"来收回基础角色已经给出的能力**。所以顺序必须是"给最小基础角色 → 再用 team 往上加"，而不是反过来。这也解释了为什么承包商的方案是"不给基础角色 + 靠 folder 权限控制"：只有从零起步，folder 层面的限制才是真正有效的边界。如果先给了 Viewer 基础角色再去想"只让他看某个 folder"，就会受制于 Grafana 权限模型的粒度（基础角色的 dashboard 查看权限是全局的）。另一个容易忽略的实操点是三个"提示"凑成的顺序问题：**先在 IdP 里定好组命名约定**（否则 SCIM 同步过来一堆名字混乱的 team，权限映射越理越乱）→ **别用高权限基础角色当捷径**（短期省事，长期无法收敛）→ **folder 结构按未来增长设计**（事后重排几百个 dashboard 是纯苦工）。AcmeCloud 是文中虚构的示例公司，这套三层模型（IdP 为基础 + 基础角色 + team + folder）本质上是把"身份"和"能力"分开管理：身份只在 IdP 一处维护，能力在 Grafana 侧按层叠加。

---

## 总结

**关键结论**

- 在 Grafana Cloud 中认证用户有很多选项，包括与身份提供商的原生集成，以及对通用认证方式的支持
- 对采用这种方式的组织，Grafana 的 SSO 与 SCIM 集成让用户和组可以从身份提供商侧管理，而不必把 Grafana 当作一个独立的身份系统
- 这把他们能做的事扩展到了 Editor 角色默认提供的范围之外

**行文脉络**

- 用 RBAC 构建分层访问模型
- 用 team 与 folder 限制 dashboard 可见性

*（本段由正文结构与核心要点自动整理。）*
