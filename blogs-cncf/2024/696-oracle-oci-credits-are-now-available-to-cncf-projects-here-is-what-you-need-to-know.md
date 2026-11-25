# Oracle OCI 额度现已向 CNCF 项目开放：你需要知道的几件事

> 原文标题：Oracle OCI credits are now available to CNCF projects: Here is what you need to know
> 原文链接：https://www.cncf.io/blog/2024/02/02/oracle-oci-credits-are-now-available-to-cncf-projects-here-is-what-you-need-to-know/
> 发布日期：2024-02-02
> 原文作者：Jorge Castro、Shah Ahmadzai

---

## 核心要点

- Oracle 向 CNCF 捐赠了 300 万美元的 Oracle Cloud Infrastructure（OCI）额度，专门用于 Ampere ARM 架构的工作负载。
- 额度现已对**所有** CNCF 项目开放，申请入口是 CNCF Service Desk 工单（servicedesk.cncf.io）。
- 申请时需提交四项信息：额度用途说明、计划使用的 OCI 服务清单、粗估的月度支出、需要 OCI 访问权限的邮箱（个人或组邮箱）。
- CNCF 要求单个项目的预算上限为 5000 美元/月，超过这个数需要先与 CNCF 沟通。
- 硬性约束：运行的代码必须 100% 开源，且不得包含任何敏感数据；违规使用会被回收资源并撤销访问权限。

## 导读

这是一则资源开放公告，而不是技术教程：Oracle 此前宣布捐赠 300 万美元 OCI 额度给 ARM 工作负载，现在这笔额度正式对 CNCF 项目开放申请。文章给出了申请流程、需要准备的四类信息、5000 美元/月的预算建议，以及「代码必须全开源、不得含敏感数据」的使用红线。对正在为 CI、测试环境找 ARM 算力的 CNCF 项目维护者来说，这是一条可以直接落地的资源渠道；对其他人来说，它说明了 CNCF 与云厂商合作补贴项目基础设施的运作方式。

---

今天对 CNCF 项目来说是个好消息！[Oracle 捐赠了 300 万美元的 Oracle Cloud Infrastructure (OCI) 额度](https://blogs.oracle.com/cloud-infrastructure/post/3million-arm-credits)，用于基于 Ampere ARM 的工作负载。我们很高兴地宣布，这笔额度现在对**所有** CNCF 项目开放，我们也会和大家一起配合，确保你真正用上 Oracle 这份慷慨的捐赠。

CNCF 项目永远需要持续集成和测试所需的基础设施。CNCF 与 Oracle 这样的云厂商合作，正是为了保证这些项目能够用上基础设施领域最新的创新成果。

以下是需要了解的内容：

## 快速开始

如果你想开始使用 OCI，请提交一个 [CNCF Service Desk 工单](http://servicedesk.cncf.io)，并在其中包含以下信息：

- 额度将如何使用的说明
- 你计划使用的 OCI 服务清单
- 对预计 OCI 支出的粗略估算
  - 我们要求各项目把预算控制在最高 5000 美元/月。如果确需更多，请告知我们
- 需要 OCI 访问权限的用户列表，用邮箱或组邮箱列出

请注意，所运行的代码必须 100% 开源，且不得包含任何敏感数据。

CNCF 期望大家公平使用所分配的资源与额度，并保留在违反上述规则时终止已分配基础设施资源、撤销其访问权限的权利。

如果遇到任何问题，请提交 [CNCF Service Desk 工单](http://servicedesk.cncf.io)。

**上手 OCI 的有用资源：**

- [Oracle Architecture Center](https://docs.oracle.com/solutions/)
- [Oracle Cloud Infrastructure Documentation](https://docs.oracle.com/en-us/iaas/Content/GSG/Concepts/baremetalintro.htm)
- [My Oracle Support](https://support.oracle.com/portal/)
- [Oracle Cloud Infrastructure Fundamentals – Youtube](https://www.youtube.com/watch?v=gS7sQ-PzGFA&list=PLKCk3OyNwIztz74daeHO71Tb3_KnvRKGl)
- [Oracle Cloud Security Guide](https://docs.oracle.com/en-us/iaas/Content/Security/Concepts/security_guide.htm)

> 💡 **译注**：为什么这笔额度专门限定 Ampere ARM 而不是 x86？因为云原生项目的 CI 早已不只是「跑通一次测试」，而是要维护多架构镜像（`amd64` / `arm64`）。绝大多数维护者的开发机和默认 CI runner 都是 x86，`arm64` 路径往往只能在发布前的最后一步才被验证，架构相关的 bug 因此长期潜伏。真正的稀缺资源不是通用算力，而是**能被持续占用的 ARM 机器**——多架构构建、性能对比、以及依赖 ARM 的边缘/IoT 场景验证都要靠它。也正因如此，5000 美元/月这条上限值得当成共享池里的配额来理解，而不是一张无上限的信用卡。

---

## 总结

- **这是一笔定向资源**：300 万美元 OCI 额度，只面向 Ampere ARM 工作负载，补充的是 ARM CI 能力而不是通用云账单。
- **申请路径很轻**：一张 Service Desk 工单 + 四类信息（用途、服务清单、预算估算、用户邮箱），没有复杂的评审流程。
- **预算自我约束**：默认按 5000 美元/月规划，超额需提前沟通——把它理解为「共享池里的额度配额」而不是「无上限的信用卡」。
- **红线只有两条**：代码 100% 开源、不含敏感数据；违反即回收资源并撤销权限，这条比预算更容易被忽视。
- **适用边界**：只解决算力供给，不解决运维；拿到额度后仍需自己搭建 CI 流水线、镜像构建与集群管理。
