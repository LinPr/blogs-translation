# 欢迎 StrimziCon 2024！

> 原文标题：Welcome StrimziCon 2024!
> 原文链接：https://www.cncf.io/blog/2024/02/07/welcome-strimzicon-2024/
> 发布日期：2024-02-07

---

## 核心要点

- StrimziCon 是首个专门面向 Strimzi 与 Apache Kafka 的会议，2024 年为首届，由项目 maintainer 与 CNCF 联合组织，完全线上举办。
- 会期定在 2024 年 5 月 22 日（周三）CEST 下午，设两条并行 track：一条讲特性与 Strimzi 工作原理，一条讲运维与和其他项目的配合。
- 演讲征集（CFP）截止到 2024 年 3 月 10 日，四类议题：核心 Strimzi、案例研究、集成、运维。
- 评审委员会由已在生产环境使用 Strimzi 的 adopters 组成，公司背景包括 Apple、Atruvia、Axual、Decathlon、IBM、Red Hat、SBB。
- 会议由 Paolo Patierno 与 Kate Stanley 主持，两人分别以 maintainer 与 contributor 身份参与组织。
- 参会前值得做的功课是 Strimzi 的 CRD 模型与 Kafka 基本运维动作，否则 feature track 的深潜会听得吃力。

## 导读

一场只讲 Kafka on Kubernetes 的会议，为什么值得在日历上标记？Strimzi 把 Kafka 的部署、升级、扩缩容和 TLS/认证都收进了 Kubernetes CRD 里，也正因如此，它的坑几乎都集中在「运维」而不是「写代码」上。这篇文章宣布首届 StrimziCon 的形态、日期与征稿方向，并列出评审阵容——他们的共同点是都在生产环境跑过 Strimzi。如果你在云原生环境里处理「数据在流动中」的问题，这是一个直接把生产经验捞回来的机会。

---

我们非常高兴地宣布首届 StrimziCon 将于今年晚些时候举办！这将是第一场专门聚焦于我们钟爱的 Strimzi 与 Apache Kafka 项目的会议，形式为线上（virtual）。会议由项目 maintainer 主导组织，并与 [Cloud Native Computing Foundation](https://www.cncf.io/) 合作推进。

### 为什么参加 StrimziCon？

StrimziCon 面向的是希望了解 Strimzi 与事件流（event streaming）的开发者、DevOps 工程师和解决方案架构师。这场活动会把 Strimzi 社区聚在一起，你将听到专家和用户分享用例、最佳实践，以及他们在自己组织中使用 Strimzi 的经验。如果你正在做云原生技术，正在寻找在云环境中处理「数据在流动中」（data in motion）的方法，不要错过这次机会。

会议将于 **5 月 22 日（周三）** 举行（CEST 下午），设两条并行 track，覆盖以下主题：

- 特性与 Strimzi 的工作原理（features）
- 运维，以及与其他项目的配合使用（operations）

**演讲者**征集现已开放，我们热切期待你的投稿，来讨论：

- **核心 Strimzi**：深入某一个具体组件或特性。
- **案例研究**：概述一个用例，或复盘一次真实的 Strimzi 部署，重点讲遇到的困难、得到的教训和关键收获。
- **集成**：探讨 Strimzi 如何与其他 CNCF 项目集成，例如 OpenTelemetry、KEDA 等。
- **运维**：分享运行 Strimzi、在生产环境维护集群需要什么。

投稿截止日期为 3 月 10 日。

### 来自社区，回馈社区

我们鼓励任何社区成员投稿：从 Strimzi 深度解析，到你在生产中如何运维和使用它，再到与其他项目的集成。来自社区、回馈社区，这是最好的分享方式。

Paolo Patierno 与 Kate Stanley 作为 Strimzi 社区中的 maintainer 和 contributor，与 CNCF 团队一起组织了这场会议，并将在活动期间担任主持。

所有提交的演讲都会由 StrimziCon 议程委员会评审，委员会成员来自已经在生产环境使用 Strimzi 的不同公司。我们将有来自 Apple、Atruvia、Axual、Decathlon、IBM、Red Hat 和 SBB 的代表：

- [Paolo Patierno](https://www.linkedin.com/in/paolopatierno/)（Senior Principal Software Engineer @Red Hat）
- [Kate Stanley](https://www.linkedin.com/in/katherine-kate-stanley-3796b579/)（Principal Software Engineer @Red Hat）
- [Yaodong Yang](https://www.linkedin.com/in/yaodongyang/)（Staff Software Engineer @Apple）
- [Philipp Bocker](https://www.linkedin.com/in/philipp-b%C3%B6cker/)（Solution Manager @Atruvia）
- [Richard Bosch](https://www.linkedin.com/in/richard-bosch-nl/)（Developer Advocate @Axual）
- [Thomas Dangleterre](https://www.linkedin.com/in/thomas-dangleterre/)（Software Engineer @Decathlon）
- [Sam Hawker](https://www.linkedin.com/in/samuel-hawker/)（Software Engineer @IBM）
- [Lukas Kral](https://www.linkedin.com/in/lukaskral16/)（Senior Software Quality Engineer @Red Hat）
- [Paul Mellor](https://www.linkedin.com/in/paul-r-mellor/)（Technical Writer @Red Hat）
- [Maciej Raciborski](https://www.linkedin.com/in/maciej-raciborski-ab92b5219/)（Technical Product Owner @SBB）

委员会成员将凭借他们作为项目用户和贡献者的经验与知识，挑选出最好的提案，做出一份精彩的议程。

### 加入我们：投稿，或注册参会

你可以在 CNCF 活动体系下的官方[页面](https://community.cncf.io/events/details/cncf-virtual-project-events-2024-hosted-by-cncf-presents-strimzicon-2024-virtual/)上找到更多细节。

别忘了在[这里](https://sessionize.com/strimzicon-2024/)提交你的提案。

即使你没有考虑演讲，我们也希望你能以参会者身份加入。

线上、免费、注定精彩——这些都是与 Strimzi 社区在 StrimziCon 相聚的理由！

> 💡 **译注**：为什么首届 StrimziCon 的议题被刻意拆成「features」和「operations」两条 track？因为 Strimzi 这类 operator 的价值和风险是同一枚硬币的两面：它用 CRD 把 Kafka 集群、Topic、User、MirrorMaker 2 的部署声明化，让「起一个 Kafka」变成 `kubectl apply`；但一旦集群跑起来，真正决定你半夜会不会被叫醒的是滚动升级顺序、KRaft 与 ZooKeeper 的取舍、机架感知与副本分布、以及跟 cert-manager / OPA / OpenTelemetry 这些周边怎么对接。所以征稿里特意点名「与 OpenTelemetry、KEDA 的集成」——把 Kafka 的 lag 指标接进 OTel、用 KEDA 按 lag 扩缩消费者，是当下最常见的组合。

---

## 总结

- **这是一个项目专属会议，而不是通用 Kafka 大会**：议题范围锁定 Strimzi 与 Apache Kafka 在 Kubernetes 上的运行方式，首届定于 2024 年 5 月 22 日线上举行。
- **两条 track 对应两类读者**：想搞清 CRD 怎么映射成 Kafka 集群的人看 features track；已经在生产上跑、关心升级与集成的看 operations track。
- **CFP 是参与门槛最低的入口**：3 月 10 日前提交，四类议题中「案例研究」和「运维」对没有开源项目背景的一线团队最友好。
- **评审阵容说明了议程取向**：Apple、Atruvia、Axual、Decathlon、IBM、Red Hat、SBB 都是在生产环境用 Strimzi 的 adopters，评审标准会偏向可落地的经验而非概念介绍。
- **参会前值得做的功课**：至少搞清楚 Strimzi 的 CRD 模型（Kafka、KafkaTopic、KafkaUser）与 Kafka 的基本运维动作，否则 feature track 的深潜会听得吃力。
- **一句话**：如果你想在 Kubernetes 上把 Kafka 跑稳，这场会议提供的是别人踩过坑之后留下的地图。
