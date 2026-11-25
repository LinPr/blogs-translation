# 跟上云原生与 Kubernetes 安全的节奏：CKS 认证更新

> 原文标题：Keep up with cloud native and Kubernetes security with the updated CKS certification
> 原文链接：https://www.cncf.io/blog/2024/10/17/keep-up-with-cloud-native-and-kubernetes-security-with-the-updated-cks-certification/
> 发布日期：2024-10-17

---

## 核心要点

- **CKS 考试于 2024 年 10 月 15 日完成更新**，考纲域（Cluster Setup、Cluster Hardening 等）名称不变，变的是各域下的**能力项**（新增、删除、措辞更新）与部分域的**百分比权重**。
- 报考 CKS 的前提是先取得 **CKA**，但 CKA 证书**不必处于有效期**——只要考过即可。
- 推动这次更新的数据：2023 年 CNCF 年度调查中 **84%** 的云原生社区在使用或评估 Kubernetes，**40%** 的组织把安全列为头号挑战。
- 同一份调查里，对于**尚未开始或刚刚开始**云原生之旅的组织，**46%** 说最大障碍是**缺少培训**——这正是认证要解决的问题。
- CKS 是**动手实操、基于表现的考试**（performance-based），在模拟真实环境中考查构建、部署、运行时三个阶段的 K8s 与容器安全能力。
- 认证的价值被明确归为四类：能力验证、行业认可、职业晋升、跟进最新安全趋势与演进中的威胁。

## 导读

CKS 在 2024 年 10 月 15 日做了一次更新，这类更新最容易引发两类误解：一是以为考纲推倒重来，二是以为「反正域没变，不用管」。真实情况在两者之间——域的名字确实没动，但域下的能力项和权重调整了，而这恰恰决定了复习时间的分配。这篇文章把更新公告、调研数据和认证价值论证放在一起，回答「为什么现在要更新」「CKS 到底考什么」「考出来有什么用」。对准备报考的人，最实用的一条信息藏在正文中段：CKA 是报考前提，但**过期的 CKA 也算数**。

---

### *[CKS](https://www.cncf.io/training/certification/cks/) 考试已于 2024 年 10 月 15 日更新*

## **云原生与 Kubernetes 的采用正在加速**

云原生技术的采用在所有企业中持续增长，大多数新应用都构建在云原生平台上，尤其是构建在 Kubernetes 上。这在很大程度上源于 Kubernetes 作为核心云原生技术的成熟度与信任度不断提升——它已是管理云原生环境的事实标准。根据 2023 年 CNCF 年度调查，[84% 的云原生社区](https://www.cncf.io/reports/cncf-annual-survey-2023/)正在使用或评估 Kubernetes。

在 CNCF，我们看到新会员、[云原生大使（cloud native ambassador）](https://www.cncf.io/people/ambassadors/)以及通过了全部 Kubernetes 认证的 [Kubestronaut](https://www.cncf.io/training/kubestronaut/) 数量显著增加，这说明社区支持非常强劲。[那些在 Kubernetes 上运行应用的人](https://www.cncf.io/blog/2024/06/06/the-voice-of-kubernetes-experts-report-2024-the-data-trends-driving-the-future-of-the-enterprise/)，比以往任何时候都更信任它来承载关键业务组件，比如数据库、实时分析和 AI/ML 工作负载。[在最近一项针对已采用 Kubernetes 的组织的调查中](https://www.cncf.io/blog/2024/06/06/the-voice-of-kubernetes-experts-report-2024-the-data-trends-driving-the-future-of-the-enterprise/)，80% 表示计划把大部分新应用构建在云原生之上。这意味着他们的云原生数据平台需要提供企业级能力，才能让这些应用高效、安全地运行。

然而，采用云原生方式也会引入新的挑战，包括安全与技能缺口。践行良好的云安全实践，能保护组织免受可能带来严重财务、运营、法律和声誉后果的多种风险。恰当的云安全措施对保护数据、维持合规、确保业务连续性至关重要。在 2023 年 CNCF 年度调查中，[40% 的组织](https://www.cncf.io/reports/cncf-annual-survey-2023)把安全列为头号挑战；但对那些尚未开始或刚刚开始云原生之旅的组织来说，**46% 表示最大挑战是缺少培训**。

## **安全认证至关重要**

CNCF 致力于壮大精通 Kubernetes 安全的专家社区，以支撑组织和行业层面的持续增长。认证是这一过程中的关键一步，它让持证安全专家能快速在就业市场建立可信度与价值，也让企业能更快招到高质量团队来支撑自身增长。

在当前的数字化格局中，云环境必须安全才能保护数据、维持业务流程，因此像 CKS 和 KCSA 这样的云安全认证对 Kubernetes 从业者尤为重要。

> 💡 **译注**：这里把「安全」和「缺培训」并列，其实是在解释认证的存在理由——安全之所以成为头号挑战，很大程度不是工具不够，而是团队不知道该怎么用。这也是 CKS 采用实操考而不是选择题考的原因：能背出 RBAC 的四个动词，和能在 2 小时里把一份越权的 RoleBinding 找出来并修掉，是两种完全不同的能力，后者才是生产环境真正需要的。

## **Certified Kubernetes Security Specialist（CKS）的价值**

[Certified Kubernetes Security Specialist（CKS）](https://www.cncf.io/training/certification/cks/) 认证由云原生计算基金会（CNCF）联合 [Linux Foundation Education](https://training.linuxfoundation.org/) 与领域专家共同设计，被视为 DevOps 领域最有价值的认证之一，因为它是动手实操、基于表现的考试，在模拟真实环境中检验考生对 Kubernetes 与云安全的知识。CKS 认证还带来这些好处：

- **验证已被证明的专业能力**：CKS 认证证明个人对 Kubernetes 安全有深入理解，包括在构建、部署和运行时保护基于容器的应用与 Kubernetes 平台的能力。
- **行业认可**：随着 Kubernetes 持续作为容器编排的领先平台，持有 CKS 认证会被雇主与同行视为 Kubernetes 安全专业能力的标志，这对涉及云原生基础设施的岗位至关重要。
- **职业发展与机会**：随着安全在软件开发与运维中的重要性不断提升，持有 CKS 认证的专业人士更容易胜任 DevSecOps 工程师、云安全架构师、Kubernetes 管理员等岗位，从而获得更好的工作机会与职业成长。
- **跟进安全趋势与演进中的威胁**：CKS 考试要求对 Kubernetes 最新安全工具与技术有扎实理解，帮助专业人士跟上云原生领域不断演进的安全挑战，并准备好应对新兴风险。

## **CKS 有哪些变化？**

[CKS 考试已于 2024 年 10 月 15 日更新](https://training.linuxfoundation.org/cks-program-changes)，以确保 Certified Kubernetes Security Specialist 在保护 Kubernetes 与基于容器的应用方面具备最新的技能与知识。CKS 的各个域（即 Cluster Setup、Cluster Hardening 等）保持不变，但能力项会有变化，包括新增、删除和措辞更新，同时部分域的百分比权重也会调整。这些更新与 Kubernetes 及云安全的最新发展保持一致。

取得 [Certified Kubernetes Administrator（CKA）](https://www.cncf.io/training/certification/cka/) 是报名并参加 CKS 考试的前提，不过你的 CKA 认证不必处于有效期。

CKS 认证对那些希望专精 Kubernetes 安全方向的人尤其有价值——随着容器采用持续增长，这是一个关键领域。当 Kubernetes 继续作为管理云原生应用的首选平台占据主导地位时，跟上最新的安全实践就变得不可或缺。CKS 考试的这些即将到来（已生效）的变化，确认了持证 CKS 专业人士确实掌握着保护基于容器应用的最新技能与知识，也让专业人士能够验证自身专长、提升职业前景，进而为各行业云原生倡议的整体安全与成功做出贡献。

---

## 总结

- **更新的是能力项和权重，不是域的名字**：这说明考试框架已经稳定（Cluster Setup / Hardening / Minimize Microservice Vulnerabilities / Supply Chain Security / Monitoring, Logging and Runtime Security / 等），调整发生在「每个域考多深」这一层。
- **复习策略要跟着权重走**：域名称不变容易让人误以为不用重排时间，实际上权重调整直接改变了单位时间收益，先比对官方 competencies 列表再排计划。
- **报考门槛的实用细节**：需要 CKA，但 CKA 无需在有效期内——对早年的持证者来说，这省掉了一次重考。
- **CKS 是实操考**，因此「会查文档 + 会动手」比背诵概念更重要；这也是它被认为更有价值的原因。
- **数据支撑的因果链要看清**：84% 使用/评估 K8s → 安全成为 40% 组织的头号挑战 → 46% 的组织卡在缺培训 → 认证作为补口手段。
- 一句话概括：这次更新的信号是「Kubernetes 安全的基础盘没变，但对最新威胁的覆盖变细了」。
