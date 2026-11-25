# CARE 扩展：通过 CKS 考试现在可以延长你的 CKA 认证

> 原文标题：Expanding CARE: Passing CKS can now extend your CKA certification
> 原文链接：https://www.cncf.io/blog/2026/06/17/expanding-care-passing-cks-can-now-extend-your-cka-certification/
> 发布日期：2026-06-17
> 原文作者：Christophe Sauthier（CNCF 云原生培训与认证负责人）

---

## 核心要点

- 从 **6 月 18 日**起，通过 Certified Kubernetes Security Specialist（CKS）考试或完成 CKS 重认证，将**自动**恢复或延长你的 Certified Kubernetes Administrator（CKA）认证。
- 规则很直接：你的 CKA 到期日会被更新为与新 CKS 认证的到期日一致；**无论 CKA 仍在有效期内还是已经过期**都适用。
- 也就是说，一次成功的 CKS 考试现在可以同时保住 CKS 和 CKA 两个证书，把原本两条独立的续证窗口合并成一条。
- 这对 Kubestronaut（需同时维持五项 Kubernetes 认证）意义最大——少一个需要规划的重认证周期。
- 官方强调 CARE 的目标**不是降低认证难度**，而是让认证维护方式更贴合人们实际的技能成长路径。
- 准备路径不变：如果你已在备考 CKS，无需任何额外操作，通过或续期后 CKA 到期日自动同步。

## 导读

这是 CNCF CARE（Certification Advancement & Recertification Experience）计划的一次规则扩展，篇幅不长，但影响面很具体：所有同时持有或打算持有 CKA 与 CKS 的人，从此少了一条续证时间线。文章解释了三件事——改了什么、为什么是 CKS 与 CKA 这一对、以及对 Kubestronaut 这样的多证持有者意味着什么。如果你手上的 CKA 快到期或者已经过期，这条新规可能就是最省事的恢复路径。

---

几个月前，CNCF 推出了 [CARE 计划](https://www.cncf.io/training/#care)——Certification Advancement & Recertification Experience（认证进阶与重认证体验）——让已获认证的专业人士在持续提升云原生技能的同时，更容易保持证书有效。

CARE 的设计初衷很简单：认证应当认可持续学习，而不是制造不必要的续证摩擦。自发布以来，我们一直在听取社区反馈，尤其是来自考生和需要管理多条认证时间线的 Kubestronaut 的反馈。今天，我们推出这项工作的下一步。

从 6 月 18 日起，通过 Certified Kubernetes Security Specialist（CKS）考试，或对你的 CKS 进行重认证，将自动恢复或延长你的 Certified Kubernetes Administrator（CKA）认证。

## 变化是什么？

如果你取得或重认证了 CKS，你的 CKA 认证将被更新，以匹配新 CKS 认证的到期日期。无论你的 CKA 仍在有效期内还是已经过期，这条规则都适用。

实践中，这意味着一次成功的 CKS 考试现在可以同时保持你的 CKS 和 CKA 认证有效。对于从 Kubernetes 管理自然转向 Kubernetes 安全的考生来说，这创造了一条更简单、更实用的续证路径。

## 为什么是 CKS 和 CKA？

CKS 直接建立在 CKA 所覆盖的知识与动手技能之上。备考 CKS 的考生需要深入理解 Kubernetes 管理，足以保护集群、工作负载、网络与运行时环境。

正因为这种关系，通过 CKS 是一个强信号：考生依然展现出 CKA 所代表的核心 Kubernetes 管理能力。

这次更新更清晰地认可了这种进阶关系。

## 这对 Kubestronaut 意味着什么

对 Kubestronaut 而言，同时维持五项有效的 Kubernetes 认证需要仔细规划。CKA 和 CKS 都是这条路径的一部分，而在此之前，考生往往必须分别管理两者的续证窗口。

***有了这次更新，重认证你的 CKS 也能让 CKA 恢复有效状态或延长其有效期。这让 Kubestronaut 和准 Kubestronaut 少了一个需要管理的重认证周期，同时仍然保留认证路径的价值与严谨性。***

> 💡 **译注**：为什么 CNCF 敢让一次考试「顺带」续另一个证书？因为 CKS 的考纲本身就建立在 CKA 的能力之上——它考的是在已具备集群管理能力的前提下做安全加固，而不是考另一套独立知识。对认证机构来说，这意味着 CKS 的通过结果可以作为 CKA 能力的**持续证据**（ongoing evidence）；对考生来说，真正省掉的不是学习成本，而是「为了不让另一个证过期，专门再考一遍已经会的东西」这种纯粹的时间损耗。注意这不等于放宽标准：你仍然必须通过一场完整的、动手的 CKS 实操考试。

## 减少续证摩擦

CARE 的目标不是让认证变简单，而是让认证维护更贴合人们实际提升技能的方式。

许多 Kubernetes 专业人士从 CKA 起步，之后转向以安全为重心的岗位或职责。当他们继续前进并通过 CKS 时，认证计划应当认可这份进展。

## 考生接下来该做什么？

如果你的 CKA 即将到期，或者已经过期，现在取得 CKS 就可以恢复或延长它。如果你已经在备考 CKS，无需任何额外步骤。一旦你通过或续期 CKS，你的 CKA 到期日期就会更新为与 CKS 到期日期一致。

CARE 计划将持续根据社区反馈演进。感谢每一位分享经验、提出问题、帮助我们找出认证旅程中可改进之处的人。

我们期待看到更多考生通过 CKS、Kubestronaut 以及更远的路径继续他们的 Kubernetes 之旅。

👉 [查看 CARE 计划详情与 FAQ](https://www.cncf.io/training/#care)

👉 [成为 Kubestronaut](https://www.cncf.io/training/kubestronaut/)

👉 [今天就预约你的 CKS 考试](https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/)

---

## 总结

**1. 一条考试，两个证书。**6 月 18 日起，通过或重认证 CKS 会自动把 CKA 的到期日对齐到 CKS 的到期日，无需额外申请或操作。

**2. 过期也能救。**规则明确覆盖「CKA 已过期」的情况——这让 CKS 成为一条实际的 CKA 恢复路径，而不只是延期手段。

**3. 合并的是时间线，不是标准。**CARE 改变的是证书维护的行政摩擦，考试难度与考纲不变；你依然要通过完整的 CKS 实操考试。

**4. 收益最大的是多证持有者。**Kubestronaut 需要维持五项有效认证，少一条独立续证窗口，等于少一次排期、少一次预算申请、少一个容易忘的截止日。

**5. 行动建议很具体：**CKA 临近到期或已过期的人，与其直接重考 CKA，不如评估走 CKS 这条路——同一场考试同时续上两个证书，且方向通常与职业发展一致。

一句话概括：**认证体系开始按「技能是连续成长的」来设计续证规则，而不是按「每个证书各自计时」来收摩擦成本。**
