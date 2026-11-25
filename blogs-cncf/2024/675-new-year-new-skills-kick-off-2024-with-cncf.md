# 新年新技能：用 CNCF 培训与认证开启 2024

> 原文标题：New year, new skills: kick off 2024 with CNCF
> 原文链接：https://www.cncf.io/blog/2024/01/18/new-year-new-skills-kick-off-2024-with-cncf/
> 发布日期：2024-01-18

---

## 核心要点

- CNCF 与 Linux Foundation 在 KubeCon+CloudNativeCon 芝加哥站宣布了 3 门新 e-Learning 课程、2 门新认证，以及 1 门刚发布的认证（Istio）。
- 三门新课程为 LFS251（Cloud Native Fuzzing Fundamentals）、LFS254（Detecting Cloud Runtime Threats with Falco）、LFS274（CI/CD with Tekton），其中两门直接围绕安全。
- 两门新认证 CAPA（Argo）与 CCA（Cilium）均为厂商中立的选择题考试，分别由 Argo 与 Cilium 创始人们创办的公司（Akuity、Isovalent）牵头开发。
- 二者预计在 KubeCon + CloudNativeCon Paris 前正式开放（GA）。
- Istio Certified Associate（ICA）在 2023 年 9 月发布，考试混合了动手场景题与选择题，面向有 6 个月 Istio 使用经验的从业者。
- 培训与认证专属的 Office Hours 已在 KubeCon+CloudNativeCon 现场举办首场，后续将以远程形式继续举办。

## 导读

这是一篇写给「想在新一年给自己加点技能」的人的公告。背景是 CNCF 做过一次关于培训与认证的微调查，结果显示绝大多数 IT 从业者愿意去上课、去考证，卡住他们的是时间与成本。围绕这个缺口，CNCF 把 2023 年底新增的课程与认证集中讲了一遍：三门课、两门新认证、一门刚 GA 的 Istio 认证。读完你能知道每一门课/认证面向谁、考什么、大概什么时候能用上。

---

CNCF 最近一项聚焦培训与认证的[微调查](https://www.cncf.io/blog/2023/09/19/cncf-microsurvey-training-helps-developer-careers-and-pay-but-lack-of-time-and-cost-hinder-efforts/)显示，绝大多数 IT 从业者都渴望参加新的培训课程或考取新的认证。受访者认为，拿到认证是提升技术能力的极佳方式，也能让人对工作更有投入感、更有成就感。

基于这一点，CNCF 与 Linux Foundation 一直在扩充培训与认证目录，推出反映云原生全景多样性的新内容——从安全、CI/CD 到 GitOps、网络与服务网格。

最近在芝加哥举办的 KubeCon+CloudNativeCon 上，除了宣布一门新发布的认证，还宣布了三门新 e-Learning 课程与两门新认证。

### 新培训

安全是当今软件与基础设施领域最重要的议题之一，因此我们的两门 e-Learning 课程都与之直接相关，这并不令人意外：

- [Cloud Native Fuzzing Fundamentals（LFS251）](https://training.linuxfoundation.org/training/cloud-native-fuzzing-fundamentals-lfs251/) 旨在让 IT 从业者掌握 fuzzing 的核心技能——这是一种经过验证的软件保障技术。
- [Detecting Cloud Runtime Threats with Falco（LFS254）](https://training.linuxfoundation.org/training/detecting-cloud-runtime-threats-with-falco-lfs254/) 面向 IT 从业者、安全分析师与 DevOps 工程师，讲解如何借助 CNCF 项目 [Falco](https://www.cncf.io/projects/falco/) 加固云原生环境。

我们还发布了 [CI/CD with Tekton（LFS274）](https://training.linuxfoundation.org/training/ci-cd-with-tekton-lfs274/)，它面向技术人员与非技术人员，目标是让人能用 Tekton 框架有效地管理持续集成与持续交付（CI/CD）工作流。

> 💡 **译注**：为什么 CNCF 的课程目录里，「安全」总是排在新增课程的第一位？因为云原生项目的成熟度曲线和人才缺口曲线并不同步——Falco、Kyverno 这类项目在 2020 年前后就已经进入生产，但「会写运行时的检测规则」和「会用策略做准入控制」这两项技能在 2023 年仍然是招聘难点。课程先补缺口，认证再给能力定价，这是 CNCF 培训体系的固定顺序。

### 两门新认证

整个生态在持续扩张，项目也变得越来越成熟，Argo 和 Cilium 就是例子——它们在最近 10 个月内双双毕业！为了帮助 IT 从业者在这两个项目上提升技能，CNCF 与 Linux Foundation Training and Certification 宣布为它们各推出一门认证。

[CAPA（Certified Argo Project Associate）](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/) 是一门助理级认证，考试为选择题，覆盖 Argo 项目的全部工具：Argo Workflows、Argo CD、Argo Rollouts 和 Argo Events。这门厂商中立的认证由 Argo 社区的一批知名成员共同开发，包括 Intuit、Red Hat 和 Bank Hapoalim，并由 Argo 项目创始人们创办的公司 Akuity 牵头。

[CCA（Cilium Certified Associate）](https://training.linuxfoundation.org/certification/cilium-certified-associate-cca/) 同样是助理级认证，考试形式也是选择题。CCA 也是厂商中立的认证，由来自 Microsoft、Solo.io、Conoa、Accenture、Datadog 的专家共同开发，由 Cilium 创始人的公司 Isovalent 牵头。

请留意：CAPA 与 CCA 都将在 KubeCon + CloudNativeCon Paris 之前正式开放（GA）。

### Istio 认证正式开放

9 月下旬，CNCF 与 Linux Foundation Training and Certification 推出了 [Istio Certified Associate（ICA）](https://training.linuxfoundation.org/certification/istio-certified-associate-ica/) 认证——这个著名的服务网格项目已在 [2023 年毕业](https://www.cncf.io/announcements/2023/07/12/cloud-native-computing-foundation-reaffirms-istio-maturity-with-project-graduation/)。ICA 考试旨在验证具备 6 个月 Istio 使用经验者的知识水平，形式是动手场景与选择题的混合。我们很高兴能在 KubeCon+CloudNativeCon 的 Istio Day 开场主题演讲中宣布该认证现已可用！

### 培训与认证的 Office Hours，以及不断壮大的社区

培训与认证团队希望让这些学习路径尽可能被更多人理解和使用，但总会有问题要问、有建议要提。为此，第一场专门面向 CNCF 培训与认证的 Office Hours 已在 KubeCon+CloudNativeCon 现场举办。基于这次成功，更多场次很快就会增加。这些场次将以远程方式举行，让整个社区都能就这些话题交换看法。如果你想了解更多，或希望持续获知 CNCF 培训与认证相关的活动，我们强烈建议你订阅[专属邮件列表](https://www.cncf.io/training/certification/)。

---

## 总结

- **选择顺序很清楚**：先看项目是否毕业（Argo、Cilium、Istio 都已毕业），再看是否有厂商中立的认证；厂商中立的出题方式意味着考的是项目本身，而不是某家发行版。
- **两门新认证都是助理级 + 纯选择题**，适合作为入门凭据；ICA 则混合动手场景题，门槛设在「6 个月 Istio 经验」，更偏能力验证。
- **三门课程按场景划分**：fuzzing 属于研发期的软件保障，Falco 属于运行时的威胁检测，Tekton 属于交付流水线——刚好覆盖「写、跑、发」三段。
- **时间点要记住**：CAPA 与 CCA 在 KubeCon + CloudNativeCon Paris 之前 GA，想赶这一波，准备窗口就是 Paris 站之前的这几个月。
- 一句话：这份公告的实用价值不在「有哪些课」，而在于它标出了 CNCF 认为 2024 年最缺人的三个技能面——安全、交付、服务网格。
