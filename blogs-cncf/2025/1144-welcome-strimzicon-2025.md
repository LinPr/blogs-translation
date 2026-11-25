# 欢迎 StrimziCon 2025！

> 原文标题：Welcome StrimziCon 2025!
> 原文链接：https://www.cncf.io/blog/2025/03/07/welcome-strimzicon-2025/
> 发布日期：2025-03-07

---

## 核心要点

- StrimziCon 2025 定在 **2025 年 6 月 4 日（周三）CEST 下午**，线上举办、免费参加，由 Strimzi 项目 maintainer 与 CNCF 共同组织。
- 这是继 [StrimziCon 2024](https://strimzi.io/blog/2024/06/06/strimzicon2024-roundup/) 之后的第二届，延续「全部虚拟」的形式，聚焦 Strimzi 与 Apache Kafka。
- 征稿截止 **3 月 16 日**，分四个方向：Core Strimzi、Case Studies、Integrations（含 OpenTelemetry、KEDA）、Operations。
- 议程由 9 人程序委员会评审，成员来自 Apple、Axual、Corti、IBM、LittleHorse Enterprises、Red Hat 六家已在生产中使用 Strimzi 的组织。
- 投稿走 Sessionize，参会注册走 CNCF 社区活动页；不打算演讲也建议以听众身份参加。

## 导读

StrimziCon 是 CNCF 生态里少数几个「完全由项目 maintainer 自己办」的会议：没有商业议程委员会，评审席上坐的都是把 Strimzi 跑在生产里的采用者。这篇文章是一份征稿启事兼参会邀请，交代了三件事——会什么时候开（6 月 4 日下午 CEST，线上）、投稿投什么（深入组件、案例复盘、跨项目集成、生产运维），以及谁来评审。对正在用 Strimzi 管 Kafka 的团队来说，Case Studies 与 Operations 两个 track 的价值通常高于功能宣讲：前者告诉你别人踩过哪些坑，后者告诉你集群在长期运行中会怎么退化。

---

我们非常高兴地宣布 StrimziCon 将在今年晚些时候回归！在 [StrimziCon 2024](https://strimzi.io/blog/2024/06/06/strimzicon2024-roundup/) 取得巨大成功之后，Strimzi 社区决定在 2025 年再办一次。和去年一样，这次活动聚焦于我们钟爱的 Strimzi 与 Apache Kafka 项目，并且采用「虚拟」形式。它由项目 maintainer 组织并推动，与 [Cloud Native Computing Foundation](https://www.cncf.io/) 合作举办。

> 💡 **译注**：Strimzi 是一个 Kubernetes Operator，把 Apache Kafka 的部署、扩缩容、升级、TLS 与认证配置都收敛成 CRD（如 `Kafka`、`KafkaTopic`、`KafkaUser`）。这件事之所以值得单独办会，是因为 Kafka 是有状态系统：broker 的滚动升级、存储卷的重绑定、topic 的再平衡都无法靠「删掉 pod 重建」解决。Operator 的价值就在于把这些顺序与约束编码进调谐循环，而一旦编码错了，代价是数据丢失或集群长时间不可用——这正是需要案例复盘与运维经验交流的场景。

### 为什么要参加 StrimziCon？

StrimziCon 面向的是想了解 Strimzi 与事件流的开发者、DevOps 工程师与解决方案架构师。这场活动会把 Strimzi 社区聚在一起，你可以从专家与用户那里了解真实用例、最佳实践，以及他们在自己组织里使用 Strimzi 的经验。如果你在做云原生技术，并且正在寻找「在云环境里如何处理数据流动（data in motion）」的答案，不要错过这个机会。

大会将在 **6 月 4 日（周三）** 举行（CEST 下午）。

**演讲者**征集现已开启，我们非常期待你的提案，可以围绕以下方向：

- **Core Strimzi**：深入某个具体组件或特性。
- **Case Studies**：概述一个用例，或复盘一次真实的 Strimzi 部署，重点讲清难点、经验教训与关键收获。
- **Integrations**：探讨 Strimzi 如何与其他 CNCF 项目集成，比如 OpenTelemetry、KEDA 等。
- **Operations**：分享在生产中运行 Strimzi、维护集群到底需要做哪些事。

投稿截止日期为 3 月 16 日。

### 从社区到社区

我们鼓励任何社区成员提交演讲：从 Strimzi 的深度剖析，到你在生产环境里如何运维与使用它，再到与其他项目的集成。从社区到社区，这是最好的分享方式。

Paolo Patierno 与 Kate Stanley 作为 Strimzi 社区的 maintainer 与贡献者，一直与 CNCF 团队一起组织这场会议，并将在活动期间担任主持。

所有提交的议题都会由 StrimziCon 程序委员会评审，委员会成员来自不同公司，都是已经在生产中使用 Strimzi 的采用者。我们将有来自 Apple、Axual、Corti、IBM、LittleHorse Enterprises 与 Red Hat 的代表：

- [Paolo Patierno](https://www.linkedin.com/in/paolopatierno/)（Senior Principal Software Engineer @Red Hat）
- [Kate Stanley](https://www.linkedin.com/in/katherine-kate-stanley-3796b579/)（Principal Software Engineer @Red Hat）
- [Yaodong Yang](https://www.linkedin.com/in/yaodongyang/)（Staff Software Engineer @Apple）
- [Colt McNealy](https://www.linkedin.com/in/colt-mcnealy-900b7a148/)（Founder and CEO @LittleHorse Enterprises）
- [Dale Lane](https://www.linkedin.com/in/dalelane/)（Chief Architect @IBM）
- [Daniel Mulder](https://www.linkedin.com/in/daniel-mulder-81923981/)（Senior Cloud DevOps Engineer @Axual）
- [Gantigmaa Selenge](https://www.linkedin.com/in/gselenge/)（Senior Software Engineer @Red Hat）
- [Maros Orsak](https://www.linkedin.com/in/majkl-orsak/)（Senior Software Quality Engineer @Red Hat）
- [Steffen Wirenfeldt Karlsson](https://www.linkedin.com/in/steffenwk/)（Senior Staff Platform Engineer @Corti）

委员会成员会运用他们在该项目上作为用户与贡献者的经验与知识，挑选出最好的提案，做出一份精彩的议程。

### 加入我们：提交议题，或注册参会！

你可以在 CNCF 活动体系下的官方[页面](https://community.cncf.io/events/details/cncf-virtual-project-events-hosted-by-cncf-presents-strimzicon-2025-virtual/)找到更多细节。

别忘了在[这里](https://sessionize.com/strimzicon-2025/)提交你的提案。

即使你不打算演讲，我们也希望你能以听众身份加入。

线上、免费，而且会再次精彩！来 StrimziCon 加入 Strimzi 社区吧！

---

## 总结

- **时间与形式已定，剩下的是投稿。** 6 月 4 日下午 CEST，全程线上免费；征稿 3 月 16 日截止，只有约一周半的窗口。
- **四个 track 里，Case Studies 与 Operations 的信息密度最高。** Core Strimzi 讲的是「这个特性怎么用」，另外两个讲的是「在真实集群里用它会遇到什么」，后者很难从文档里读到。
- **评审席由采用者组成，不是厂商。** 九个席位来自六家在生产里跑 Strimzi 的组织，这意味着提案的评判标准偏向「真实经验」而不是「产品宣传」。
- **不投稿也值得听。** 对正在评估或刚落地 Strimzi 的团队，这是成本最低的一次横向对照：看别人怎么划 topic、怎么规划升级窗口、怎么和 OpenTelemetry、KEDA 这类项目拼接。
