# 云原生成熟度模型 2.0

> 原文标题：Cloud Native Maturity Model 2.0
> 原文链接：https://www.cncf.io/blog/2022/05/18/cloud-native-maturity-model-2-0/
> 发布日期：2022-05-18

---

## 核心要点

- Cartografos 工作组发布云原生成熟度模型 2.0，距 2021 年 KubeCon 北美站首次发布约半年，期间与各 TAG 逐项复核，以确保模型跟上市场变化速度。
- 模型仍为 5 个级别，每一级都同时覆盖人员、流程、策略、技术四个维度，并按关键主题拆分。
- 新增「业务成果」（Business Outcomes）章节，把话题从「技术能带来什么」推进到「CEO、CFO、董事会能期待什么」，并要求第一步就定义可衡量的 KPI。
- 文中给出的 KPI 示例是具体数字：应用基础设施支出降低 25%、开发成本降低 10%、团队在基础设施上的投入减少 15%、每季度多交付 10% 的功能。
- 流程章节补入 GitOps 与「必须建立 CI/CD 卓越中心」的要求，第三级加入标准逐步成形的说明；技术章节则提升了安全的分量，并进一步整合 Infrastructure as Code（IaC）。
- 后续计划包括重估模型结构与版式、持续打磨已发布产物、把模型集成进 cncf.io、与 TAG 合作并把材料并入模型、以及复审工作组章程。

## 导读

这是一则模型版本更新公告，但真正有用的是它透露了成熟度模型「补哪一块」的判断：技术维度已经讲得够多，缺的是把云原生投入翻译成高管能签字的业务指标。文章列出了十来个可以直接抄的 KPI 样例，也说明了流程（GitOps、CI/CD 卓越中心）和技术（安全、IaC）两处具体改动。读完你会知道 2.0 相对 1.0 改了什么、模型怎么组织，以及如果想参与该往哪里提反馈。

---

KubeCon 2021 北美站见证了[云原生成熟度模型](https://github.com/cncf/cartografos/blob/main/reference/prologue.md)（Cloud Native Maturity Model）的发布。这个模型由 [Cartografos 工作组](https://github.com/cncf/cartografos)（Cartografos Working Group）推出，用于帮助采用方和最终用户（adopters and end-users）在 CNCF 全景图（CNCF landscape）以及更广阔的云原生生态中找准位置。发布的同时，工作组还推出了绘本 [《Admiral Bash's Island Adventure》](https://www.cncf.io/wp-content/uploads/2021/10/Admiral-Bash.pdf)。

今天，我们很高兴宣布云原生成熟度模型的这次更新。除了原有成员 Danielle Cook、Simon Forster、Robert Glenn 和 John Forman，我们还与 CNCF 社区的新成员 Annalisa Gennaro、Marcello Testi 和 Jonathan Gershater 一起工作。过去六个月里，小组重新审查了整个模型，并与各个 TAG 交流，以确保它能反映市场变化之快。

成熟度模型包含 5 个级别，每一级都覆盖人员（people）、流程（process）、策略（policy）和技术（technology），并按关键主题展开。下面是对部分更新的概述。

*欢迎在 KubeCon EU 的 Project Pavillion 与 Cartografos 工作组见面！了解这个小组并参与进来！你也可以参加 [Intro to the Maturity Model](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/schedule/) 这场分享。*

**新增章节：业务成果（Business Outcomes）**

在成熟度模型里，我们认为有必要说明的不只是「技术层面应该期待什么」，还包括「业务层面可以期待什么」。今天我们上线了新的[业务成果](https://github.com/cncf/cartografos/blob/main/reference/business_outcomes.md)章节。与模型保持一致，我们考虑的是业务领导者——CEO、CFO、董事会成员等——能从云原生中得到什么。

这其中包括确保业务目标与「云原生如何帮你达成这些目标」对齐。一些例子：

- 支撑到 100 万用户：提供随任意时刻用户量弹性伸缩的基础设施，并具备出问题时快速故障转移的能力。
- 交付卓越的客户体验：确保应用足够可靠，不至于让用户受挫。
- 让功能更快上市：用微服务方式构建应用。更小的团队更敏捷，因为每个团队都有专注的职能。API 把构建与部署所需的跨团队沟通降到最低。

云原生并不是一条线性演进的路，过程中一定会遇到挫折；但成熟度的第一级，就是弄清楚你将如何衡量成功（也就是你的 KPI），以及你将如何向利益相关方展示这些成功。

一些定量与定性的 KPI 示例：

- 通过成本优化，应用基础设施支出降低 25%
- 开发成本降低 10%
- 尽可能自动化，把团队在应用基础设施上的投入减少 15%
- 通过自动化识别容器中的 CVE，提升应用安全性
- 改善合规状况：你可以限制并追踪对应用的访问，并证明符合 SOC 2
- 加速开发生命周期：落地 CI/CD 流水线后，每季度多交付 10% 的功能
- 迁移计划：这取决于你的组织，但你应该有一份成形的迁移计划——先迁一个应用还是先迁几个，都必须提前确定
- 以净推荐值（NPS）提升来衡量的客户体验改善
- 消除信息孤岛：部门之间不再彼此隔离，形成一个独特而集成的生态
- 业务目标与 IT 目标对齐：人人参与、人人知情，资源能更高效地投向这些目标
- 加强内部沟通：交叉传播带来新的视角与共享的知识

完整的[业务成果内容可以在 GitHub 上查看](https://github.com/cncf/cartografos/blob/main/reference/business_outcomes.md)。

**流程部分的更新**

流程章节现在纳入了 GitOps 相关内容，以及「必须为 CI/CD 建立卓越中心（Center of Excellence）」的要求。我们还调整了第三级，补充了标准如何逐步成形的说明。

**技术部分的更新**

我们进一步提升了安全在整个技术章节中的分量，也进一步整合了 Infrastructure as Code（IaC）。

> 💡 **译注**：为什么这一版要把「业务成果」放在最前面？成熟度模型这类框架最常见的死法是：它变成平台团队的自评表，业务侧看不懂也不关心，于是预算一紧就第一个被砍。让 CEO/CFO 能在模型里找到「我这季度省了 25% 基础设施支出」这种可对账的数字，模型才有机会进入决策流程。这也是为什么文中强调第一级不是技术动作，而是先定义 KPI——先有度量口径，后面的成熟度才有意义。

**下一步**

Cartografos 工作组承诺让成熟度模型持续保持最新、保持相关，让各种规模的组织的演进旅程中都能用得上。为此，我们的下一步包括：

- 重新评估模型的结构与版式
- 持续打磨已发布的产物
- 将站点集成进 cncf.io（目标）
- 与各 TAG 合作，并把相关材料整合进模型
- 复审工作组章程

我们欢迎任何在云原生领域工作的人加入这个小组。相关信息见下方资源部分。你也可以联系 Danielle Cook（[danielle@fairwinds.com](mailto:danielle@fairwinds.com)）或 Simon Forster（simon@stakegy.com）了解更多并参与进来。

**资源**

Cloud Native Maturity Model

- <https://github.com/cncf/cartografos>
  - [Prologue](https://github.com/cncf/cartografos/blob/main/reference/prologue.md)
  - [People](https://github.com/cncf/cartografos/blob/main/reference/people.md)
  - [Process](https://github.com/cncf/cartografos/blob/main/reference/process.md)
  - [Policy](https://github.com/cncf/cartografos/blob/main/reference/policy.md)
  - [Technology](https://github.com/cncf/cartografos/blob/main/reference/technology.md)

- [Cloud Native Maturity Model Spreadsheet](https://docs.google.com/spreadsheets/d/1wn3qxV11wAoOMBFzigeCHEHrZqWHA8wG05zRWhW7RXQ/edit#gid=2147231259)

- <https://community.cncf.io/cncf-cartografos-working-group/>

- CNCF Slack: #cartografos-wg

---

## 总结

- **2.0 的主线是「向业务侧翻译」。** 新增的业务成果章节不是为了好看，而是给模型一个能进入预算讨论的入口；技术维度的改动（安全、IaC）反而是配角。
- **模型的骨架没变：5 个级别 × 人员/流程/策略/技术四个维度。** 升级是内容补全而非结构重写，所以已有的自评结论大体仍然有效，但每一级的具体描述需要重新对照。
- **KPI 样例可以直接借用，但要注意它们是「示例」。** 25%、10%、15%、10% 这几个数字是文中给出的示范口径，不是行业基准线，套用前要先确认自己的基线怎么算。
- **流程章节的门槛被抬高了。** GitOps 和「CI/CD 卓越中心」从最佳实践变成写入模型的要求，意味着只在个别团队做 CI/CD 已经不算成熟。
- **容易踩的坑：把成熟度当成线性的打分表。** 文中明确说云原生不是线性演进、一定会遇到挫折；用它定位「下一步该补什么」比用它排名更有价值。

一句话概括：2.0 把云原生成熟度从「技术清单」往「可对账的业务账本」推了一步，先定义 KPI，再谈层级。
