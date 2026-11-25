# 新课程：用 Falco 检测云上的运行时威胁

> 原文标题：New course: detecting cloud runtime threats with Falco
> 原文链接：https://www.cncf.io/blog/2023/11/07/new-course-detecting-cloud-runtime-threats-with-falco/
> 发布日期：2023-11-07

---

## 核心要点

- CNCF 与 Linux Foundation Training and Certification 联合推出新课程 **Detecting Cloud Runtime Threats with Falco（课程编号 LFS254）**。
- 课程为**在线、自定进度**形式，内容约 **20 小时**，面向 IT 从业者、安全分析师与 DevOps 工程师。
- 教学目标覆盖 Falco 的安装配置、系统调用（syscall）安全、syscall 之外的数据源监控、用 **Falcosidekick** 管理输出、编写自定义规则、以及与标准安全框架的集成。
- 学完可获得**结业证书**与**数字徽章**。
- 定位是补齐「云原生环境里跑起来之后」这一段安全能力——运行时（runtime）检测，而不是镜像扫描或准入控制。

## 导读

这是一篇课程发布公告，信息量集中在一件事上：Linux Foundation 把 Falco 的运行时安全知识做成了一门 20 小时的系统课程。它值得记录的原因不是课程本身多新，而是它反映了一个现实——容器与 Kubernetes 的运行时威胁检测，长期只能靠散落的博客和源码自学，缺少成体系的教学材料。文中的两段引言分别来自 Linux Foundation 培训业务负责人和 CNCF CTO，把「为什么是现在」说得很直接：云 adoption 在加速，运行时安全是云原生拼图里缺的那一块。如果你正在给团队定安全培训计划，这篇给出了明确的学习路径与产出（证书 + 徽章）；如果你只是想知道课程覆盖什么，下面七条学习目标就是完整清单。

---

[Cloud Native Computing Foundation](https://www.cncf.io/) 与 [Linux Foundation Training and Certification](https://training.linuxfoundation.org/) 宣布推出 [Detecting Cloud Runtime Threats with Falco（LFS254）](https://training.linuxfoundation.org/training/detecting-cloud-runtime-threats-with-falco-lfs254/)，帮助 IT 从业者、安全分析师与 DevOps 工程师掌握用 Falco 加固云原生环境的能力。

在一个由云原生环境主导的格局里，健壮的运行时安全是必需的。Falco 是一个开源的 CNCF 项目，是检测异常行为的强大助力。[Detecting Cloud Runtime Threats with Falco（LFS254）](https://training.linuxfoundation.org/training/detecting-cloud-runtime-threats-with-falco-lfs254/) 深入讲解如何安装和使用 Falco 来保护云原生应用，包括如何编写 Falco 规则、管理输出、以及针对特定需求配置 Falco。

> “随着云 adoption 持续加速，理解并落地像 Falco 这样有效的安全措施，对 IT 从业者的职业能力组合至关重要。”
>
> – Clyde Seepersad，Linux Foundation 培训与认证业务高级副总裁、总经理

> “运行时安全是云原生这幅拼图里关键的一块，而 Falco 是在 Kubernetes 生态中被广泛采用的有效工具。任何希望更好地理解云原生安全的人都强烈推荐这门课。”
>
> – Chris Aniszczyk，CNCF CTO

> 💡 **译注**：为什么课程特别强调「syscall 之外的数据源」？因为 Falco 的经典形态是挂 eBPF 探针或内核模块，靠系统调用事件流做检测——这种方式对「进程做了什么」非常敏感，但对「容器编排层发生了什么」就不够，比如 Kubernetes 审计日志里的 exec、API 调用层面的权限提升。把审计日志、云厂商事件等数据源一并喂进同一套规则引擎，才能把「容器内行为」和「谁在操作集群」这两类信号关联起来，这也是现代运行时检测绕不开的一步。

这门在线、自定进度的课程包含约 20 小时的课程材料。完成课程后，顺利结业的学员将能够：

- 描述 Falco 在保护云原生环境中的角色
- 安装并配置 Falco
- 掌握主机安全中的系统调用
- 通过监控 syscall 之外的数据源来提升云安全
- 使用 Falcosidekick 有效管理 Falco 的输出
- 编写并定制 Falco 规则
- 理解 Falco 如何与标准安全框架集成

成功完成课程的学习者将获得结业证书以及数字徽章。

**用 Falco 提升你的安全技能——** [**今天就报名**](https://training.linuxfoundation.org/training/detecting-cloud-runtime-threats-with-falco-lfs254/) **！**

---

## 总结

- 课程的核心价值是**结构化**：把安装配置、syscall 基础、扩展数据源、输出管理（Falcosidekick）、规则编写、框架集成这六块拼成一条学习路径，而不是让人自己在文档里摸索。
- 七条学习目标里，**「编写并定制 Falco 规则」**是最实用也最难的一项——Falco 的规则语言决定了它的检测能力上限，规则写得粗糙就会淹没在告警里。
- **Falcosidekick** 被单独立为目标，说明课程把「告警之后往哪送」当成工程问题对待：Falco 本身只负责产生事件，与 Slack、PagerDuty、Elasticsearch 等下游的对接要靠它。
- 「与标准安全框架集成」这一条面向合规场景：运行时检测的输出需要能映射到既有控制项上，否则安全团队拿不到可审计的证据。
- 投入产出比很明确：约 20 小时、在线自定进度、完成后有结业证书与数字徽章，适合作为团队安全培训的基线课程。
- 一句话概括：这门课补的是「镜像扫完了、Pod 跑起来了之后」那一段被长期忽视的运行时检测能力。
