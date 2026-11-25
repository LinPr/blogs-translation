# Dragonfly 完成安全审计

> 原文标题：Dragonfly completes security audit!
> 原文链接：https://www.cncf.io/blog/2023/09/15/dragonfly-completes-security-audit/
> 发布日期：2023-09-15
> 原文作者：Dragonfly maintainers

---

## 核心要点

- Trail of Bits 与 OSTIF 合作，以超过 4 个工程师周的工作量完成了 Dragonfly2 的安全审计，范围还包含负责镜像分发的子项目 Nydus 的仓库。
- 审计报告共记录 19 个发现：5 个 high、1 个 medium、4 个 low、5 个 informational，另有 4 个被列为 undetermined。
- 19 个发现中有 9 个归类为「数据校验」（Data Validation），其中 3 个是 high 严重级别，是本次最集中的问题类别。
- 报告还对 Dragonfly2 的代码库成熟度（Codebase Maturity）做了评级，覆盖项目代码的 11 个方面。
- 由于项目规模与时间限制，本次审计未做全量覆盖，多个专项特性不在范围内，毕业前仍有继续审计的空间。

## 导读

这是一份「审计结项公告」，信息密度主要集中在那 19 个发现的分布上：为什么一个 P2P 文件分发系统会有近一半问题落在数据校验？为什么审计方要把「未覆盖」的部分明确写进报告？文章交代了审计的方法（静态工具 + 人工审查 + fuzz）、范围边界（含 Nydus 子仓库）、以及留给项目的后续动作。对正在评估 Dragonfly 或任何 CNCF 孵化项目成熟度的团队来说，这份报告的价值不在于「通过了」，而在于它把攻击面画了出来。

---

这个夏天，[Trail of Bits](https://www.trailofbits.com/) 与 OSTIF 合作，投入超过四个工程师周，完成了对 Dragonfly2 的安全审计。作为 [CNCF](https://www.cncf.io/) 的孵化项目，[Dragonfly2](https://d7y.io/) 提供基于 P2P 技术的文件分发能力。本次审计范围还纳入了负责镜像分发的子项目 [Nydus](https://nydus.dev/) 的仓库。此次合作围绕若干与项目安全性和长期演进相关的目标来界定与组织，为的是配合项目走向毕业（graduation）。

Trail of Bits 的审计团队综合使用静态与手工测试，并辅以自动化与人工流程：引入 semgrep 与 CodeQL 工具、对 client、scheduler、manager 的代码做人工审查、对 gRPC handler 做 fuzz 测试，从而为项目识别出多方面的问题以改进安全性。通过把精力聚焦在高层业务逻辑与外部可达的端点上，审计团队得以在审计过程中抓住重点，并为 Dragonfly2 的后续工作提供指引与建议。

> 💡 **译注**：为什么「数据校验」会成为 P2P 分发系统里最密集的问题类别？因为这类系统的核心信任假设是「从陌生节点拿到的数据块是可信的」——调度器分配 peer、客户端从多个 peer 并发拉取分片、再拼接成完整文件。链路上任何一处缺少长度、哈希或任务归属校验，攻击者就能用一个恶意 peer 注入损坏或被篡改的内容，而下游往往已经把这些数据落盘甚至交给了容器运行时。所以这类实现里，「每个校验点都是攻击面」不是夸张说法，这也是审计把 9 个发现归到这一类的直接原因。

审计报告共记录 19 个发现：5 个被评为 high，1 个 medium，4 个 low，5 个 informational，另有 4 个被视为 undetermined（未能定级）。其中 9 个发现被归类为 Data Validation（数据校验），而这 9 个里有 3 个是 high 严重级别。报告同时对 Dragonfly2 的 Codebase Maturity（代码库成熟度）做了评级与审查，涵盖项目代码的 11 个方面，并在报告中逐一分析。

这是一个规模较大的项目，受时间与范围限制，本次无法做全量审查；出于同样的原因，多个专项特性也落在本次审计范围之外。正因如此，这个项目非常适合继续开展后续审计工作，在毕业之前进一步改进并提升代码质量、加固安全性。持续的安全投入至关重要，因为安全本身就是一个不断移动的靶子。

我们要感谢 Trail of Bits 团队，特别是 Dan Guido、Jeff Braswell、Paweł Płatek 和 Sam Alws 在本项目上的工作。感谢 Dragonfly2 的维护者与贡献者，特别是 Wenbo Qi，为本次合作所做的持续工作与贡献。最后，我们感谢 CNCF 资助了这次审计，并支持开源安全方面的工作。

## 相关链接

### OSTIF 与 Trail of Bits

- OSTIF：<https://ostif.org/>
- Trail of Bits：<https://www.trailofbits.com/>
- Dragonfly 安全审计报告：<https://ostif.org/dragonfly-audit/>

### Dragonfly 社区

- 官网：<https://d7y.io/>
- GitHub 仓库：<https://github.com/dragonflyoss/Dragonfly2>
- Slack 频道：[CNCF Slack](https://slack.cncf.io/) 上的 [#dragonfly](https://cloud-native.slack.com/messages/dragonfly/)
- 讨论组：[dragonfly-discuss@googlegroups.com](mailto:dragonfly-discuss@googlegroups.com)
- Twitter：[@dragonfly\_oss](https://twitter.com/dragonfly_oss)

### Nydus 社区

- 官网：<https://nydus.dev/>
- GitHub 仓库：<https://github.com/dragonflyoss/image-service>
- Slack 频道：[#nydus](https://join.slack.com/t/nydusimageservice/shared_invite/zt-pz4qvl4y-WIh4itPNILGhPS8JqdFm_w)

---

## 总结

- **看分布比看总数有用**：19 个发现里 5 个 high，且近一半集中在 Data Validation，说明风险主要来自「处理从对等节点拿到的数据」这条主路径，而不是周边的运维接口。
- **审计范围是有边界的**：报告明确写了多个专项特性未覆盖，这类「未覆盖声明」本身就是重要信息——它告诉你哪些地方还没有第三方视角看过。
- **把 Nydus 纳入范围是有意为之**：Dragonfly 的价值一半在分发、一半在镜像格式，镜像子项目的安全性直接决定了整套供应链的可信度。
- **fuzz gRPC handler 是高性价比动作**：审计团队对 gRPC handler 做 fuzz，恰好覆盖了组件间通信这个最容易被手工审查漏掉的入口。
- **对使用者的实际建议**：把本次报告当作待办清单来读，重点关注 high 级别数据校验问题的修复版本，升级时对照 release notes 确认这些路径已经加固。
- 一句话概括：**这份公告真正说的是「攻击面已被画出来」**，而不是「Dragonfly 已经没有安全问题」。
