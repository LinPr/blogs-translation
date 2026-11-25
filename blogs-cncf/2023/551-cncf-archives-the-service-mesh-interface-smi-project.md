# CNCF 将 Service Mesh Interface（SMI）项目归档

> 原文标题：CNCF Archives the Service Mesh Interface (SMI) Project
> 原文链接：https://www.cncf.io/blog/2023/10/03/cncf-archives-the-service-mesh-interface-smi-project/
> 发布日期：2023-10-03

---

## 核心要点

- CNCF 技术监督委员会（TOC）已投票批准归档 Service Mesh Interface（SMI）项目，SMI 由此成为 CNCF 第五个被归档的项目。
- SMI 诞生于 2020 年 3 月，以 Sandbox 项目身份进入 CNCF，目标是为 Kubernetes 上的服务网格提供统一接口和常见用例的基础功能集。
- 归档的直接原因是：自 2022 年 7 月宣布与 Gateway API 的 GAMMA 计划合作后，SMI 伞下再无新进展，维护者主动建议归档。
- 维护者的去处很明确：把服务网格相关的工作合并到 Kubernetes SIG Network 的 GAMMA 计划下继续推进。
- 归档后 CNCF 不再提供项目支持、不再做相关市场活动，项目在官网标记为已归档，但仍可协助更新文档以帮助用户迁移。

## 导读

这是一则流程性公告，信息量不大但值得记录：它标出了「服务网格标准化」这条路线的一次收敛。SMI 当初想做的是用一套跨厂商的 CRD 抽象掉 Istio、Linkerd、Consul 等实现之间的差异，但在 Gateway API 的 GAMMA 计划出现之后，社区选择了后者作为统一入口。文章给出的理由很克制——不是 SMI 做错了什么，而是项目生命周期走到了「该合并努力」的阶段。对使用者来说，最实际的信息是归档后会发生什么：支持、市场活动都停了，但文档更新还能找 CNCF 帮忙。

---

CNCF [**技术监督委员会（TOC）**](https://github.com/cncf/toc)已投票批准将 Service Mesh Interface（SMI）项目[**归档**](https://github.com/cncf/toc/pull/1156)。

SMI 的初衷是为 Kubernetes 上的服务网格提供统一接口，并为最常见的服务网格用例提供一套基础功能集。它于 2020 年 3 月被接纳为 CNCF Sandbox 项目。

SMI 是第五个被归档的 CNCF 项目。开源项目有自己的生命周期，项目可能因为各种原因变得不再活跃；也存在项目不再希望被 CNCF、维护者或 TOC 支持的情况。

> 💡 **译注**：Sandbox 是 CNCF 项目成熟度阶梯的第一级（往上是 Incubating、Graduated），定位就是「试验田」——允许探索性、可能失败的方案存在，也正因如此，Sandbox 阶段的项目被归档是正常退出路径而非失败惩罚。理解这一点，才能理解 Chris Aniszczyk 为什么强调「这是维护健康开源生态的一部分」：如果 Sandbox 项目只能进不能出，这个阶梯就失去了筛选意义。

「在 CNCF，项目有生命周期，其中有时就包括归档，尤其因为 Sandbox 项目本就是为实验而设的。这一切其实都是维护一个健康开源生态的一部分，」CNCF CTO Chris Aniszczyk 说。「项目会自然地走过生命周期，可能变得不那么活跃，也可能不再适配某个用例。就 SMI 而言，维护者已决定把服务网格方面的努力合并到 Kubernetes SIG Network 计划下的 [GAMMA](https://kubernetes.io/blog/2023/08/29/gateway-api-v0-8/) 框架中统一推进。」

2022 年 7 月，SMI 团队更新了项目博客：[宣布 SMI 与 Gateway API 的 GAMMA 计划开展合作](https://smi-spec.io/blog/announcing-smi-gateway-api-gamma/)。此后 SMI 伞下再无进一步工作，SMI 维护者目前建议将 SMI 项目归档，并建议大家参与 GAMMA 计划。

项目一旦被归档：

- CNCF 将不再为该项目的提供支持
- 该项目会在线上被列为已归档项目
- CNCF 可以提供文档更新之类的服务，以帮助用户迁移
- 该项目不再享有 CNCF 的其他市场推广活动

CNCF TOC 感谢 SMI 项目的维护者与贡献者，感谢他们在推进云原生服务网格技术与标准化方面所发挥的重要作用。

了解更多关于 [CNCF 归档流程](https://github.com/cncf/toc/blob/main/process/archiving.md)的信息。

---

## 总结

- **SMI 的退出是合并而非放弃。** 服务网格标准化的努力本身没有消失，而是转移到了 Gateway API 的 GAMMA 计划下，由 Kubernetes SIG Network 主导。
- **归档是 Sandbox 项目的正常结局之一。** 当实验性方案被更主流的方案吸收后，归档是清理生态、避免用户误用的合理动作。
- **判断项目是否已「实质停止」的信号很直接。** 2022 年 7 月之后再无进展、维护者自己建议归档——这类信号比版本号更能说明项目状态。
- **归档后要盯的是支持边界。** CNCF 不再提供支持与市场活动，只剩文档更新协助，仍在用 SMI 的团队应把迁移到 GAMMA 排进计划。
- **选型时优先看上位标准。** 当同一问题存在「被吸收的旧接口」与「正在演进的新接口」两条路线时，新项目应直接押注后者。

一句话：SMI 把服务网格的标准化接力棒交给了 GAMMA，自己退出了赛道。
