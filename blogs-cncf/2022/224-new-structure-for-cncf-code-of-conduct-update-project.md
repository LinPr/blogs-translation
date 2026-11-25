# CNCF 行为准则更新项目的新组织架构

> 原文标题：New structure for CNCF Code of Conduct Update Project
> 原文链接：https://www.cncf.io/blog/2022/06/23/new-structure-for-cncf-code-of-conduct-update-project/
> 发布日期：2022-06-23
> 原文作者：CNCF 理事会与技术监督委员会（TOC）主席

---

## 核心要点

- 行为准则（CoC）更新工作组改为**对所有感兴趣的社区成员开放**，任何人不经邀请即可加入例会、在公开仓库提 PR 提案。
- 合入门槛定为「至少 3 名 Reviewer 支持 → 3 名 Approver 全票通过」，人数日后可依工作组反馈调整。
- Reviewer 席位按治理机构分配：理事会 1–2 人、TOC 1–2 人、7 个 TAG 各 1 人、Kubernetes CoC 委员会 1 人、市场委员会 1 人，另加 Linux Foundation 活动团队与 CNCF 的员工席位，**不设上限**。
- 初始 Approver 恰为 3 人且兼任工作组联席主席：理事会 1 人、TOC 1 人、社区选举 1 人。
- 两道外部批准不可绕过：CoC 文本本身的修改需 TOC 批准（CNCF Charter §13），新 CoC 委员会的设立需理事会批准（§5(d)(vii)）。
- 提名 Reviewer 或参选社区 Approver 的截止日期都是 **2022 年 7 月 11 日**。

## 导读

这篇公告回答的是「CNCF 的行为准则由谁改、怎么改」这个治理问题。第一版方案（6 月 6 日博客中的 Step 2）按固定名单组队，社区反馈希望更开放，于是推倒重来，改成全员可参与、按治理机构派席位、PR 走共识制的结构。读完你能弄清三层角色的分工（Reviewer 审、Approver 批、联席主席主持）、谁能报名、以及为什么 CoC 的最终生效还要绕回 TOC 和理事会。对想参与 CNCF 治理的人，这是一份带截止日期的行动说明；对只想了解流程的人，它展示了开源基金会如何把「社区共识」写成可执行的规则。

---

## 新的工作组结构

我们很高兴公布行为准则更新工作组（Code of Conduct Update Working Group）的初始结构。该工作组此前在[《CNCF 即将进行的行为准则更新》](https://www.cncf.io/blog/2022/06/06/upcoming-code-of-conduct-updates-at-cncf/)一文中作为 Step 2 预告过。也请一并阅读今天发布的另一篇博客：[《CNCF 临时行为准则委员会已启动》](https://www.cncf.io/blog/2022/06/23/cncfs-interim-cncf-code-of-conduct-committee-has-launched/)。

我们此前在多个 CNCF 邮件列表上公布过一版工作组结构。随后收到的反馈希望有更大灵活性，让更多有兴趣的人能参与进来。于是我们回到绘图板，根据这些建议和反馈重新设计了一套结构。请继续往下读，了解新结构。

### 工作组现在向所有感兴趣的参与者开放

任何社区成员都可以加入行为准则（CoC）工作组（WG）并参加工作组会议。工作组的全部工作成果都在公开的 GitHub 仓库中产出。

任何社区成员都可以通过提交 pull request 来提出方案。对于希望匿名提交方案和反馈的成员，我们也会建立相应机制。社区成员同样欢迎直接向工作组的任何联席主席、Approver 或 Reviewer 提出建议（关于这些角色，请继续往下读）。

## 评审与批准流程

我们这样设计评审与批准流程，是为了确保决策建立在共识之上，并让任何被合入的方案都获得广泛认可。初始规则是：**至少 3 名 Reviewer 评审并支持某个 PR，它才能提交给 Approver；并且 3 名 Approver 必须全部批准，该 pull request 才能合入。** 推进与批准一个 PR 所需的 Reviewer 和 Approver 人数，日后可以根据工作组反馈调整。

此外，行为准则文本本身的更新必须获得 CNCF 技术监督委员会（TOC）批准（CNCF Charter §13），新 CoC 委员会的设立必须获得 CNCF 理事会批准（CNCF Charter §5(d)(vii)）。


> 💡 **译注**：为什么合入门槛要写成「3 审 + 3 批全票」而不是简单多数？行为准则约束的是整个社区，它的正当性来自「各方都参与了制定」而不只是「投票赢了」。把 3 个 Approver 分别绑定到理事会、TOC 和民选社区成员三个来源，等于给每一方一张否决票——任何一方觉得被冒犯都能拦下，这样文本落地时才不会被质疑是某一派强加的。代价是效率：三个来源任何一处缺人，流程就卡住，所以后面才要设 alternate（候补）。

## 招募 Reviewer

我们正在从以下角色中招募 Reviewer：

- 任何活跃的 Incubating 或 Graduated 阶段项目的 [Maintainer](https://maintainers.cncf.io)，只要本人愿意担任 Reviewer
- 理事会（Governing Board）1–2 名代表——*可以是正式成员或候补成员；若任命 2 名代表，应来自不同公司*
- 技术监督委员会（TOC）1–2 名代表——*若任命 2 名代表，应来自不同公司*
- 每个 TAG 各 1 名代表——*可以是任何活跃成员*
  - TAG-Security
  - TAG-Storage
  - TAG-App-Delivery
  - TAG-Network
  - TAG-Runtime
  - TAG Contributor Strategy
  - TAG Observability
- Kubernetes CoC 委员会 1 名代表——*现任或荣休成员*
- 市场委员会（Marketing Committee）1 名代表

此外，Linux Foundation 活动团队与 CNCF 将指派员工担任 Reviewer。

Reviewer 人数**没有上限**。根据 Approver、现有 Reviewer 以及更广泛工作组的反馈，日后可以增补 Reviewer。

## 如果你想成为 Reviewer

如果你是一名活跃的 Incubating 或 Graduated 阶段项目的 [Maintainer](https://maintainers.cncf.io)，或者属于上述任一治理机构，并希望担任 Reviewer，请在 **2022 年 7 月 11 日**前告知 Taylor Waggoner <[twaggoner@linuxfoundation.org](mailto:twaggoner@linuxfoundation.org)>。如果你此前已经告知 Taylor Waggoner 你愿意加入 CoC 工作组，她会通过邮件联系你，确认你是想担任 Reviewer，还是以普通工作组成员身份参与。

## Approver

工作组初始设 3 名 Approver，他们同时担任工作组联席主席。3 名初始 Approver 将分别是：

- 理事会（Governing Board）1 名代表
- 技术监督委员会（TOC）1 名代表
- 1 名经选举产生的社区成员\*

\* 经选举产生的社区成员 Approver 必须是活跃的 Incubating 或 Graduated 阶段项目的 [Maintainer](https://maintainers.cncf.io)，其选举方式与[CNCF 理事会中的开发者代表选举](https://github.com/cncf/foundation/blob/main/maintainers-election-policy.md)相同，区别在于 Kubernetes 与非 Kubernetes 的 [Maintainer](https://maintainers.cncf.io) 将合并投票，而不是分开投票。

日后可根据工作组需要、并按工作组流程取得共识与批准后，增加 Approver 人数。此外，每位 Approver（理事会、TOC、社区成员）都可以指定一名或多名候补，在主 Approver 无法履职时代行职责。社区成员 Approver 选举中的第二名将自动获邀担任候补 Approver，日后若增加正式 Approver 人数，也可邀请其转任正式 Approver。

无论哪种情况，每名候补都必须在仓库中登记并注明候补身份。

## 如果你有意担任社区成员 Approver

如果你是一名活跃的 Incubating 或 Graduated 阶段项目的 [Maintainer](https://maintainers.cncf.io)，并希望参选社区成员 Approver，请在 **2022 年 7 月 11 日**前告知 Taylor Waggoner。收齐全部提名后，我们将公布候选人名单并启动选举。

## 下一步

社区成员 Approver 兼联席主席选举完成后，我们将公布全部初始联席主席、Approver 与 Reviewer 的名单，并安排一次启动会议，讨论拟定的时间表、交付物和贡献指南。后续进展请持续关注。

---

## 总结

- **这一版结构的核心变化是「开放参与 + 分权批准」。** 参与门槛被降到零（任何人都能加入会议、提 PR），但批准权被刻意分散到理事会、TOC、民选社区三个独立来源，防止规则由单一方写成。
- **两道外部批准是硬约束，不是礼节。** 工作组只能产出提案；CoC 文本生效要过 TOC（Charter §13），委员会设立要过理事会（§5(d)(vii)）。讨论时不要把「工作组通过」当成「已生效」。
- **席位安排反映的是代表性而非专业性。** 7 个 TAG、Kubernetes CoC 委员会、市场委员会各 1 席，是为了让不同技术领域和不同职能视角都在场，而不是按 CoC 经验挑人——所以 Reviewer 是「代表性岗位」，别指望它等同于法务审校。
- **容易踩的坑：把「社区成员 Approver」当成普通投票。** 它要求参选人是活跃的 Incubating/Graduated 项目 Maintainer，且 Kubernetes 与非 Kubernetes Maintainer 合并投票——这条规则改变了传统上两类 Maintainer 分开计票的惯例，参选前要确认自己的资格。
- 时间边界很明确：Reviewer 提名与社区 Approver 参选都截止 2022-07-11，过期只能等后续增补窗口。
- 一句话：这是一次把「社区共识」写成可执行流程的尝试，用否决权换取正当性，代价是流程更慢、更依赖候补制度。
