# CRI-O 完成第二次 OSTIF 审计

> 原文标题：CRI-O completes second OSTIF audit
> 原文链接：https://www.cncf.io/blog/2026/01/16/cri-o-completes-second-ostif-audit/
> 发布日期：2026-01-16
> 原文作者：Helen Woeste（OSTIF 沟通与运营）

---

## 核心要点

- CRI-O 完成了由 **OSTIF** 组织、**X41 D-Sec** 执行的第二次安全审计，审计窗口为 2025 年深秋。
- 结论是**没有高危问题**：共 2 个发现项（findings），全部被评为 **Informational**（信息级），没有 Critical / High / Medium。
- 审计范围聚焦五个方向：包依赖、sandbox 实现、fuzzing 集成、DoS 攻击面和镜像验证流程。
- 审计报告对 CRI-O 代码的评价是「设计良好、执行有效，在极简主义与实用健壮性之间取得了合理平衡」。
- 尽管问题等级不高，报告仍建议补齐**自动化**的安全最佳实践，以提升运行时与可靠性。

## 导读

这是一篇审计结果通告，信息密度集中在三段：审计怎么做的、查出了什么、以及审计方怎么评价。对 CRI-O 的使用者来说，最有价值的结论是「第二次独立审计仍无高危发现」——这意味着这个 CRI（Container Runtime Interface）实现在经历了多年生产使用后又接受了一轮外部检验。文章同时给出了审计报告与 X41 博客的原始链接，需要看具体发现项细节的读者可以直接去读 PDF。如果你关心容器运行时供应链安全，这份结果的解读方式比结论本身更值得注意：Informational 级别并不等于「可以不管」。

---

**Open Source Technology Improvement Fund** 很高兴分享我们对 [**CRI-O**](https://cri-o.io/) 的安全审计结果。CRI-O 是 [Kubernetes](https://kubernetes.io/) 容器运行时接口（Container Runtime Interface，CRI）的一个实现，符合 OCI 规范（即名称中的 -O），在 OCI 格式的容器镜像与 Kubernetes 控制面之间提供后端。在 [**X41 D-Sec**](https://x41-dsec.de/) 与[**云原生计算基金会**](https://www.cncf.io/)（CNCF）的协助下，CRI-O 完成了[与 OSTIF 合作的第二次安全审计](https://ostif.org/our-audit-of-cri-o-is-complete-high-severity-issues-found-and-fixed/)。

**审计过程**：

这次安全工作发生在 2025 年深秋，由 X41 的审计团队执行。审计人员人工审阅了 CRI-O 公开仓库的源码，并辅以静态分析工具，以此评估项目的安全健康状况。他们特别关注包依赖、sandbox 实现、fuzzing 集成、DoS 攻击面以及镜像验证流程，围绕与项目功能相关的多个安全关切对项目进行了检查。

**审计结果**：

- 2 个发现项（Findings）
  - 2 个为 Informational（信息级）
- 进一步的安全工作建议

审计报告将 CRI-O 代码描述为「设计良好、执行有效，在极简主义与实用健壮性之间取得了合理平衡」。本次工作中识别出两个具有安全影响的发现项，虽然它们被评级为 Informational，报告仍敦促采用健壮且自动化的安全最佳实践，以帮助提升运行时表现与可靠性。

> 💡 **译注**：为什么「只有 Informational」仍然值得写一条建议？在审计分级里，Informational 通常指「当前不构成可利用漏洞，但反映了设计取舍或运维假设」的问题——它不会立刻被扫描器报警，因此最容易被长期搁置。对一个容器运行时来说，这类问题往往落在默认配置、错误处理路径或依赖更新的自动化程度上：单次不可利用，但和别的弱点叠加时可能被放大。报告强调「自动化」，本质是说这类问题靠人盯不住，得让 CI 和依赖更新流程去兜。

**致谢**：感谢让这次工作得以完成的个人与团队：

- CRI-O 维护者与社区，特别是：Peter Hunt 和 Sascha Grunert
- X41 D-Sec，特别是：Markus Vervier、Eric Sesterhenn、Alexander Schloegl、Christian Mayr、Hannes Moesl-Canaval 和 Antonela Conti
- CNCF

审计报告可以在[**这里**](https://ostif.org/wp-content/uploads/2026/01/X41-OSTIF-CRI-O-Audit-Public-Report-2025-12-03.pdf)阅读。

X41 的博客可以在[**这里**](https://x41-dsec.de/security/research/job/news/2026/01/13/cri-o/)阅读。

---

## 总结

- **结果本身是好消息**：两次独立审计都没有出现 Critical / High 级别发现，说明 CRI-O 的代码质量与攻击面控制在容器运行时里属于较稳的一档。
- **Informational 不等于无关紧要**：这类发现通常指向设计取舍与运维假设，报告建议用自动化手段（CI 检查、依赖更新、fuzzing 常态化）来兜住，而不是靠人定期复查。
- **审计范围值得记住**：依赖、sandbox、fuzzing、DoS、镜像验证——这五项基本覆盖了容器运行时最容易被攻击的入口，也可以当作自建评估清单使用。
- **注意审计报告与 X41 博客的分工**：OSTIF 这篇是结果通告，具体发现项的技术细节要看 PDF 与 X41 的博文。
- **供应链安全的信号意义**：由基金会出资、第三方执行的定期审计，本身是项目成熟度的体现，也是采用方做风险判断时可引用的证据。
