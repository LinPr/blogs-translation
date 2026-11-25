# Konveyor 0.3.0 发布公告

> 原文标题：Konveyor 0.3.0 release announcement
> 原文链接：https://www.cncf.io/blog/2024/01/31/konveyor-0-3-0-release-announcement/
> 发布日期：2024-01-31

---

## 核心要点

- Konveyor 0.3.0 一次性落地三大主题功能：Multi-Language Analyzer、Custom Assessment Module（自定义评估）与 Dynamic Reports。
- 多语言分析器基于 **LSP（Language Server Protocol）**，从 2022 年 12 月立项，思路是不为每种语言重写完整语法解析器，而是复用现成的 language server。
- Archetypes 用「标签分类」自动给应用归类，摆脱评估与应用之间一对一绑定带来的复制工作，面向大规模项目。
- Dynamic Reports 用新的 LSP 分析器数据，按需为一个或多个应用生成报告，第一次能在「整个应用清单」层面汇总迁移问题。
- 工程侧同步做了七项小改动：windup 容器可配 CPU/内存、暴露 Hub 指标、新增 ServiceMonitor、用 analyzer-lsp 替换 windup、Pathfinder 改为可选并最终移除。

## 导读

这是一篇版本发布公告，回答的是「Konveyor 0.3.0 带来了什么、为什么要这么做」。核心变化是把分析能力从「只懂 Java」扩展到多语言，并把评估从固定问卷改成组织可自定义，再用 Archetypes 与 Dynamic Reports 把评估结果变成可批量汇总的资产。读完后你能判断这次升级是否值得跟进：如果你的应用组合里有非 Java 技术栈，或者评估工作量大到需要自动化归类与汇总，这版正好对上。公告本身比较简短，重点在功能动机而非实现细节。

---

*本文由 Savitha Raghunathan 以 Ambassador 身份投稿。*

我们很高兴宣布 Konveyor 0.3.0 发布！这一版引入了若干重要功能，例如 Multi-Language Analyzer、Custom Assessment Module 和 Dynamic Reports。除这些重点功能外，我们还合入了各种小改动，以提升性能、回应用户反馈并改善整体可用性。

## **主要主题**

### **Multi-Language Analyzer**

本次 0.3.0 发布带来了大家期待已久的 Konveyor 多语言分析器，这一功能自 2022 年 12 月起就在开发中。它标志着一次重要里程碑：此前通过与 Windup 项目集成，我们完成了面向 Java 应用的关键一步，而这次把支持范围进一步扩展开来。考虑到更广泛的语言支持需求，我们借助 Language Server Protocol（LSP），为用户提供更全面、更通用的分析体验。这一策略让我们无需为每种语言构建完整的语言解析器，就能高效地增强语言分析能力，从而交付一个更强大、覆盖面更广的应用现代化工具。

> 💡 **译注**：为什么选 LSP 而不是自己写解析器？静态代码迁移分析需要精确的语义信息（符号解析、类型、调用关系），为每种语言自建解析器成本极高且要跟着语言版本持续维护。LSP 把「编辑器里能做的事」标准化成协议，Konveyor 只需做 LSP 客户端，就能复用各语言现成的 language server 拿到符号与引用信息——代价是分析能力受 language server 本身的成熟度约束，冷门语言可能没有可用的 server。

### **Custom Assessment Module**

针对用户反馈，我们引入了一个叫 Custom Assessments 的新功能：用户可以定义自己的问卷，从而在工具自带内容之外获得更贴合本组织情况的洞察，当前的重点是应用容器化。此外，该功能还增强了问卷生成的智能程度，使其与应用清单的标签（tagging）更紧密对齐，为用户提供与本组织真正相关、有意义的数据。

### **Archetypes**

该功能是一套增强的应用分类体系，用于在组织内部按其分类法（taxonomy）存储各类应用类型的信息。它按照应用携带的标签自动完成归类，从而简化评估流程。由于不再要求评估与应用之间维持一对一关系，这一机制缓解了「复制黏贴式复制评估」的繁琐做法，也解决了大规模项目中遇到的难题。

### **Dynamic Reports**

Konveyor 现有的应用评估依赖源码与二进制分析结果，传统上使用静态的 Windup 输出。但这种方式无法对清单中的多个应用做聚合。为克服这一限制，Konveyor 引入了 Dynamic Reports，改用新的 LSP 分析器提供的数据。这类报告可以按需为一个或多个应用生成，给出跨整个应用组合的迁移问题全景，并支持深入到具体问题，从而提升 Konveyor 框架内应用分析的灵活性与深度。

### **小改进**

这些更新旨在打磨并提升平台的整体用户体验。比较值得注意的改进包括：

- 允许自定义 windup 容器的内存与 CPU request
- 暴露 Hub 指标
- 为 Hub 指标添加 ServiceMonitor
- 用 analyzer-lsp 替换 windup
- 允许将 Pathfinder 设为可选
- 把代理配置透传到 Hub Pod
- 迁移 Pathfinder 的评估逻辑并移除 Pathfinder

可以在此查看变更日志。我们重视你的反馈，也鼓励你在使用最新 0.3.0 版本时试用这些功能。你可以从 community operators 安装。如果遇到问题或有功能建议，欢迎在此提交 issue。

祝现代化愉快！！

---

## 总结

- **多语言能力是这一版的主线**：Konveyor 之前靠 Windup 只覆盖 Java，0.3.0 用 LSP 一次性打开语言边界。选 LSP 是典型的「借力」取舍——分析深度受限于对应 language server 的实现质量，换来的是不必为每种语言维护解析器。
- **评估从「工具的问卷」变成「组织的问卷」**：Custom Assessments 让评估内容贴合自身情况，并以应用容器化为重点，这对做上云/容器化迁移规划的团队最直接。
- **Archetypes 解决的是规模问题**：一对一绑定在应用数量上来之后必然退化成复制黏贴，改成按标签归类后，新增应用只需打对标签即可落入既有评估路径。
- **Dynamic Reports 把分析结果从单点变成组合视图**：静态 Windup 输出无法跨应用聚合，这版改为按需生成、支持一个或多个应用，才能在组合层面回答「迁移风险集中在哪里」。
- **升级注意点**：windup 被 analyzer-lsp 替换、Pathfinder 从必选变可选并最终移除，若你在自定义清单或流水线里直接引用了这些组件，需要同步调整；Hub 指标与 ServiceMonitor 的加入则让 0.3.0 更容易被现有 Prometheus 监控体系接管。
