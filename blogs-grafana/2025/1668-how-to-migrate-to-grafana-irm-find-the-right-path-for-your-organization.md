# 如何迁移到 Grafana IRM：为你的组织找到合适的路径

> 原文标题：How to migrate to Grafana IRM: find the right path for your organization
> 原文链接：https://grafana.com/blog/how-to-migrate-to-grafana-irm-find-the-right-path-for-your-organization/
> 发布日期：2025-01-29

---


## 核心要点

- 时间差异：迁移后的通知/升级规则在时间上可能有细微差别。例如，PagerDuty 中的 4 分钟延迟，在 Grafana IRM 中可能变成 5 分钟
- 6. 提供迁移后支持：专业服务可以处理可能出现的任何问题，并确保你的团队完全适应新设置
- 3. 搭建客户测试环境：为减少问题，会搭建测试环境，在正式切换前验证迁移后的配置
- 4. 提供终端用户指导：专业服务会安排专门的 office hours，解答你的团队在迁移期间可能遇到的任何疑问或顾虑
- 2. 编写 Terraform 脚本：专业服务可以为使用 infrastructure as code（IaC）的团队创建定制的 Terraform 脚本，以便利迁移过程

## 导读

*注：本文于 2025 年 4 月更新，以反映我们现在支持 Opsgenie 迁移工具。*（全文分 5 个小节展开。）

---

近年来，数百个组织从传统的事件响应工具迁移到 Grafana IRM，以提升生产可靠性、降低成本并整合工具链。

[Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 是我们的故障响应与管理产品，它帮助了[包括 LATAM Airlines](https://www.youtube.com/watch?v=IE3o-W3fE0s) 在内的组织，用可观测性原生的流程简化令人紧张的事件处理。但每个组织对实际迁移过程都有自己的顾虑。

本文讨论迁移到 Grafana IRM 的三条不同路径，帮你根据团队资源、时间线与具体需求确定最合适的做法。

## 组织为什么迁移到 Grafana IRM

在深入迁移路径之前，先快速说明优先迁移到 Grafana IRM 背后的驱动因素。

- **可观测性原生工作流**：Grafana IRM 用户能更快解决事件，因为 Grafana IRM 内建于客户的 single pane of glass——[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 之中。这意味着可观测性信号天然融入告警、事件响应与事件协作流程。
- **工具整合**：把故障响应与管理纳入更广的 Grafana 生态，组织可以减少需要管理的工具数量，简化运维并降低开销。
- **成本节省**：传统事件响应工具往往带有高昂且不灵活的许可费用，还会对基础的治理与授权功能加价。Grafana IRM 通过[活跃用户定价](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/irm-invoice/?pg=blog&plcmt=body-txt)提供了更具成本效益的方式，带来用量弹性，客户只需为实际使用付费。

有了这些收益，我们来看看可供你选择的三条迁移路径。

## 路径 #1：借助专业服务迁移

对于希望大规模迁移、时间紧张，或干脆想把迁移过程外包给专家的组织，选择专业服务是理想之选。这条路径尤其适合希望尽量减少对日常运营干扰、确保平稳过渡的团队。

![](https://grafana.com/media/blog/2025/01/grafana-irm-migration/irm-migration-ps.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

**预计时间**：通常 3 到 4 周，需要 50 到 60 小时的专业服务时间。

### 主要收益

**全面支持**：从初始审计到迁移后支持，专业服务团队处理迁移的每一个环节，确保没有遗漏。

**减轻员工负担**：借助专业服务，你的内部团队可以专注于核心职责，而不必被迁移过程的细枝末节拖住。

### 专业服务会做什么：

1. **执行审计**：流程的第一步是对你现有的事件响应设置做一次彻底审计。这包括评估当前工具、配置与工作流，以制定量身定制的迁移计划。
2. **编写 Terraform 脚本**：专业服务可以为使用 infrastructure as code（IaC）的团队创建定制的 Terraform 脚本，以便利迁移过程。
3. **搭建客户测试环境**：为减少问题，会搭建测试环境，在正式切换前验证迁移后的配置。
4. **提供终端用户指导**：专业服务会安排专门的 office hours，解答你的团队在迁移期间可能遇到的任何疑问或顾虑。
5. **承担主要工作量**：他们承接迁移的主体工作，确保所有配置、集成与工作流都准确迁移到 Grafana IRM。
6. **提供迁移后支持**：专业服务可以处理可能出现的任何问题，并确保你的团队完全适应新设置。

### 专业服务路径适合你吗？

如果你的组织面临紧迫的截止日期、缺少管理大规模迁移的内部资源，或者只是想依靠专家确保过渡无瑕，那么这条路径很可能最适合你。

## 路径 #2：使用我们的 IRM 迁移工具自行迁移

对于拥有足够工程资源与事件响应管理经验的团队，Grafana Labs 的 [IRM 迁移工具](https://github.com/grafana/oncall/tree/dev/tools/migrators)提供了一种高效方式，让你独立管理迁移过程。这条路径也专门面向从 PagerDuty、Splunk OnCall（VictorOps）或 Opsgenie 等工具迁出的组织。

> 💡 **译注**：迁移工具是逐个对象调源端 API 读取、再到目标端重建，而 on-call 配置本质上是一张有向图：服务指向集成、升级策略指向值班表、通知规则指向用户。跨对象的引用必须先拿到目标端 id 才能落地，所以对象的创建顺序和 id 映射是迁移失败的主要来源；至于「4 分钟变 5 分钟」这类漂移，则是因为两套产品对延迟的计时起点和取整粒度不同，只能靠测试环境实测校准。

**预计时间**：通常 3 到 4 周，取决于你的设置复杂程度。

### 主要收益

**控制力与灵活性**：自行迁移让你掌控整个过程，可以按具体需求与时间线调整。

**成本高效**：内部管理迁移可以避免外包带来的成本。

### 可迁移的资源

迁移工具支持迁移多种关键资源，包括：

- **用户通知规则**：确保你的团队继续及时收到告警与通知。
- **值班表（on-call schedule）**：迁移值班表，确保覆盖与连续性无缝衔接。
- **升级策略（escalation policy）**：确保升级策略准确迁移，以维持事件响应流程的完整性。
- **服务（集成）**：迁移服务集成，确保持续连通你的监控与告警工具。
- **事件规则**：请联系你的客户经理讨论具体用例。

### 限制

虽然迁移工具为大多数迁移提供了稳健方案，但仍有一些限制需要注意：

- **集成支持**：并非所有集成类型都受支持，可能需要额外的手工配置。
- **时间差异**：迁移后的通知/升级规则在时间上可能有细微差别。例如，PagerDuty 中的 4 分钟延迟，在 Grafana IRM 中可能变成 5 分钟。
- **手工配置**：某些资源可能需要在 PagerDuty 中手工调整后才能成功迁移。

### 前置条件

在走这条路径之前，请确保已具备必要的前置条件：

- **PagerDuty API 用户 token：** 你需要获取一个 PagerDuty API 用户 token 以便迁移。可按[此处](https://support.pagerduty.com/docs/api-access-keys#generate-a-user-token-rest-api-key)说明操作。
- **Splunk API ID 与 API token：** 如果你使用的是 Splunk，流程相同。可按[此处](https://help.victorops.com/knowledge-base/api/#:~:text=currently%20in%20place.-,API%20Configuration%20in%20Splunk%20On%2DCall,-To%20access%20the)说明操作。

### 使用 Grafana IRM 迁移工具自行迁移适合你吗？

如果你的团队具备必要的工程资源、事件响应管理经验，并且乐于在内部管理迁移过程，那么这条路径提供了一种平衡的方案，兼具控制力、灵活性与效率。

## 路径 #3：不使用 Grafana IRM 迁移工具自行迁移

对于从本文前面未提及的其他厂商迁移、或不愿意使用迁移工具的团队，不使用这些工具的自行迁移提供两条不同子路径：

- 使用 Terraform 的 as-code 迁移
- 完全基于 UI 的迁移

这条路径适合拥有强大工程资源、时间线灵活且具备事件响应经验的团队。

### 子路径 #1：使用 Terraform provider 做 as-code 迁移

这条子路径适合已经在使用 IaC、并熟悉 Terraform 的团队。它提供结构化、可重复的迁移方式。

![](https://grafana.com/media/blog/2025/01/grafana-irm-migration/irm-migration-tf.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

预计时间：3 到 5 周，取决于你的设置复杂程度与所需的定制程度。

#### 主要收益

**IaC 集成：** as-code 迁移让你可以把事件响应配置作为代码来维护，确保一致性与可追溯性。

**灵活性**：Terraform 的灵活性让你可以定制迁移过程以满足具体需求。

#### 挑战

**Terraform 能力要求**：你的团队需要熟练掌握 Terraform 才能有效管理这条迁移路径。

**额外测试**：迁移后的测试至关重要，用于确保所有配置都被准确迁移并按预期工作。

### 子路径 #2：完全在 UI 中迁移

对于较小的团队，或希望在小规模上试用 Grafana IRM 的团队，UI 迁移提供了一种低代码、动手实践的方式。不过，它也是最耗时的选项。

![](https://grafana.com/media/blog/2025/01/grafana-irm-migration/irm-migration-ui.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

预计时间：4 到 6 周，取决于团队规模与迁移范围。

#### 主要收益

**低代码方式**：这条子路径几乎不需要编码，使缺少大量工程资源的团队也能上手。

**动手控制**：基于 UI 的迁移让你可以手工梳理并重建事件响应配置，对整个流程有高度控制。

#### 挑战

**耗时**：由于需要手工操作，这条子路径可能很费时间，尤其是在较大规模迁移时。

**可扩展性**：虽然适合小规模迁移，但所需时间会随迁移规模显著增加。

### 不使用 Grafana IRM 迁移工具自行迁移适合你吗？

这条路径为偏好动手方式的人，或从不受支持的厂商迁移、但具备工程资源与经验的团队，提供了灵活性与控制力。as-code 迁移适合已在用 Terraform 的团队，而基于 UI 的迁移适合较小规模的低代码迁移。

## 今天就开始你的 Grafana IRM 迁移

随着更多组织认识到从传统事件响应工具切换到 Grafana IRM 的收益，对灵活、高效迁移路径的需求越来越重要。无论你选择借助专业服务快速迁移、利用 Grafana 的 IRM 迁移工具在内部高效完成，还是选择动手自管的方案，Grafana 都能在你偏好的方式上提供灵活性。

规划迁移时，考虑时间线、资源可用性与工程能力等因素至关重要。仔细评估这些因素，你就能做出明智决定，确保平稳过渡到 Grafana IRM，让你的团队充分享受新工作流、成本节省与工具整合的好处。

下图归纳三条迁移路径的选择依据：

```
                    ┌──────────────────────────────┐
                    │ 起始：现有 IRM 工具是什么？  │
                    └──────────────┬───────────────┘
                                   │
        ┌──────────────────────────┼──────────────────────────┐
        │                          │                          │
        ▼                          ▼                          ▼
 ┌──────────────┐         ┌──────────────────┐       ┌──────────────────┐
 │ 资源紧/时限紧│         │ PagerDuty /      │       │ 其他厂商，或有   │
 │ 想外包       │         │ Splunk / Opsgenie│       │ 工程能力自管     │
 └──────┬───────┘         └────────┬─────────┘       └────────┬─────────┘
        ▼                          ▼                          ▼
 ┌──────────────┐         ┌──────────────────┐       ┌──────────────────┐
 │ 路径 #1      │         │ 路径 #2          │       │ 路径 #3          │
 │ Professional │         │ migrator tools   │       │ Terraform 或 UI  │
 │ services     │         │ (自助)           │       │ (全手工)         │
 └──────────────┘         └──────────────────┘       └──────────────────┘
```

工具越接近官方迁移工具覆盖范围，迁移成本越低；完全自管则最灵活但最耗时。

想进一步了解 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)，请查看[我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/?pg=blog&plcmt=body-txt)，并了解[为什么这么多组织正在切换](https://grafana.com/blog/2024/01/12/incident-response-thats-fast-and-cost-effective-why-these-3-companies-chose-grafana-cloud/?pg=how-to-migrate-to-grafana-irm-find-the-right-path-for-your-organization&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 时间差异：迁移后的通知/升级规则在时间上可能有细微差别。例如，PagerDuty 中的 4 分钟延迟，在 Grafana IRM 中可能变成 5 分钟
- 6. 提供迁移后支持：专业服务可以处理可能出现的任何问题，并确保你的团队完全适应新设置
- 3. 搭建客户测试环境：为减少问题，会搭建测试环境，在正式切换前验证迁移后的配置

**行文脉络**

- 组织为什么迁移到 Grafana IRM
- 路径 #1：借助专业服务迁移
- 路径 #2：使用我们的 IRM 迁移工具自行迁移
- 路径 #3：不使用 Grafana IRM 迁移工具自行迁移
- 今天就开始你的 Grafana IRM 迁移

*（本段由正文结构与核心要点自动整理。）*
