# Kubernetes 专家之声 2024：塑造企业未来的数据趋势

> 原文标题：The voice of Kubernetes experts report 2024: the data trends driving the future of the enterprise
> 原文链接：https://www.cncf.io/blog/2024/06/06/the-voice-of-kubernetes-experts-report-2024-the-data-trends-driving-the-future-of-the-enterprise/
> 发布日期：2024-06-06
> 原文作者：Rajiv Thakkar（Portworx, Pure Storage 产品营销总监）

---

## 核心要点

- 已经采用 Kubernetes 的组织里，**41%** 把大部分新应用建在云原生平台上；五年内这一比例将翻倍到 **80%**。
- **96%** 的受访组织已设有平台工程职能；高管把「转向平台工程」看作晋升的比例是其他职能的 **1.8 倍**。
- **58%** 计划用 KubeVirt 一类技术把部分 VM 迁到 Kubernetes 管理之下，其中 **65%** 打算在两年内完成。
- **98%** 的受访者在云原生平台上跑数据密集型负载：数据库 **72%**、分析 **67%**、AI/ML **54%**。
- 调研覆盖 500 人以上企业的 **527 名**从业者，**56%** 有 4 年以上 Kubernetes 经验，**91%** 至少两年。
- 为支撑平台工程，企业愿意投入的方式依次是：内部再培训 **63%**、外部顾问 **59%**、招聘熟手 **52%**。

## 导读

这是 Portworx（Pure Storage 旗下）联合第三方调研公司 Dimensional Research 做的一份「跑数据在 Kubernetes 上」的从业者调查摘要，样本是 500 人以上企业里的 527 名平台工程师到 C-level 高管。文章只挑了三条主线：云原生平台正在取代传统基础设施成为新应用的默认底座；平台工程团队是这件事的实际执行者，而且高管层认可它的价值；以及两个具体趋势——VM 向 Kubernetes 收敛、有状态负载全面上云。数据本身不复杂，但它的价值在于给出了一组可引用的比例：41% / 80%、96%、58%、98%，以及这些数字背后「从新兴技术到关键业务承载者」的判断。

---

今天，6 月 6 日，是 Kubernetes 的十周年纪念日。Kubernetes 最初是 Google 内部的一个项目，2014 年 6 月以开源形式发布。过去十年里，它已经成为容器编排事实上的标准，被全世界的开发者和组织用于现代应用开发。

Portworx by Pure Storage 与第三方调研公司 Dimensional Research 合作，调研了 500 多名在 500 人以上企业里「把数据跑在 Kubernetes 上」的从业者。受访者跨越不同职能，从平台工程师到 VP、C-level 级别的高管都有。**56%** 的受访者可以归类为专家（Kubernetes 经验 4 年以上），而绝大多数（**91%**）至少有两年经验。

这份报告揭示了专家们在虚拟化和持久化存储方面的首要关注点，以及平台工程师在管理横跨混合云、多云、虚拟机与容器环境的复杂 Kubernetes 环境时所面对的数据管理挑战。

## 云原生平台就是未来的平台

专家们已经发话了：云原生平台将主导未来。在已经采用 Kubernetes 的组织中，**41%** 已经把大部分新应用建在云原生平台上。未来五年，这个数字将翻倍——**80%** 的组织计划把大部分新应用建在云原生平台上。

有一点已经很清楚：Kubernetes 不再只是一项新兴技术。那些把数据跑在 Kubernetes 上的人，比以往任何时候都更信任它来承载关键业务应用，比如数据库、实时分析和 AI/ML 负载。这些关键负载的不断涌现，意味着云原生数据平台必须提供企业级能力，才能让这些应用高效、安全地运行。

继续阅读

- 为什么[云审计数据联邦（Cloud Auditing Data Federation）](https://www.cncf.io/blog/2023/12/14/why-cloud-auditing-data-federation-is-important-for-an-enterprise/)对企业很重要
- 企业中的 [LLM](https://www.cncf.io/online-programs/cncf-live-webinar-llms-in-the-enterprise-promise-and-practice/)（网络研讨会）
- 重塑[企业云原生安全](https://www.cncf.io/online-programs/cncf-on-demand-webinar-reshape-enterprise-cloud-native-security-with-harbor-and-narrows/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## 平台工程的重要性正在上升

在这些云原生平台的增长过程中，平台工程团队处在驾驶座上。在受访的 **527** 名参与者中，**96%** 表示其组织已设有平台工程职能。

这些团队是推动云原生成功的关键一环，而高管们对他们的价值并不陌生。高管把「转向平台工程」看作晋升的比例是其他职能的 **1.8 倍**；他们也愿意投入时间和资源来支撑这个越来越重要的职能：再培训现有员工（**63%**）、引入外部顾问（**59%**）、招聘熟练工程师（**52%**）。

## 报告要点

以上只是报告中的几个亮点。Kubernetes 专家们关于企业数据趋势的更多要点还包括：

- **传统 VM 基础设施正处在拐点**：**58%** 的组织将通过 KubeVirt 这类技术，把部分 VM 迁移到 Kubernetes 管理之下。在这些组织中，**65%** 计划在两年内完成 VM 迁移，说明紧迫性很高。
- **跑在 Kubernetes 上的数据加速了应用交付**：几乎所有（**98%**）受访者都在云原生平台上运行数据密集型负载，其中数据库（**72%**）、分析（**67%**）和 AI/ML 负载（**54%**）被建在 Kubernetes 上。

在这里阅读完整报告：[The Voice of Kubernetes Experts 2024: The Top Data Trends Driving the Future of the Enterprise](https://portworx.com/resources/voice-of-kubernetes-expert-report/)，看看那些在 Kubernetes 旅程上走得更远的趋势引领型组织，是如何为云原生的未来做规划的。

> 💡 **译注**：这份调查的样本口径值得注意——它只覆盖「500 人以上企业」且「已经在 Kubernetes 上跑数据」的人群，所以 96% 有平台工程职能、98% 跑数据密集型负载这类数字，衡量的是**已经上船的人有多深**，而不是整个市场的渗透率。41% → 80% 这组预测同理：分母是「已采用 Kubernetes 的组织」，不是所有企业。引用这些数字时如果把分母丢掉，就会得出「八成企业都把新应用建在云原生上」的错误结论，这也是厂商调研报告最常被误读的地方。

---

## 总结

- **报告的核心判断只有一句**：Kubernetes 已经从「新兴技术」变成关键业务负载的承载者，数据库、实时分析、AI/ML 都在往里搬。
- **数字要看分母**：41%、96%、98% 的分母都是「500 人以上、已经在 Kubernetes 上跑数据」的企业，代表的是深度采用者的现状，不是全市场渗透率。
- **平台工程是这条路径上的组织形态**：96% 的组织已设该职能，高管把它当作晋升而不是降级（1.8 倍），并且真金白银投入再培训与招聘。
- **两条具体趋势值得跟踪**：VM 通过 KubeVirt 向 Kubernetes 收敛（58%，其中 65% 在两年内），以及有状态负载的持续上移（数据库 72%）。
- **对做数据平台的人的含义**：应用搬上来之后，真正卡住的是持久化存储、数据管理与跨云一致性——这正是报告想做广告的地方，也是选型时最该自己验证的地方。
