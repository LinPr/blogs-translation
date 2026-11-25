# Vitess 公布安全审计结果

> 原文标题：Vitess announces security audit results
> 原文链接：https://www.cncf.io/blog/2023/06/05/vitess-security-audit-results/
> 发布日期：2023-06-05

---

## 核心要点

- Ada Logics 于 2023 年 3 月起对 Vitess 代码库做了完整第三方安全审计，**未发现 Critical 级问题**。
- 共报告 **12 个** Moderate / Low / Informational 级别问题，其中 Vitess 发布了 **2 个 Moderate 严重级别的 CVE** 并附补丁版本。
- 审计重点是新加入的 **VTAdmin** 组件：先建立正式威胁模型，再按模型做手工审计。
- 审计过程中删除了部分无用代码，Ada Logics 还向 Vitess 的 fuzz 测试套件**贡献了 2 个额外 fuzzer**。
- SLSA 制品（如 provenance attestation）在审计开始前已启动，截至发文仍在推进中。

## 导读

这是一份项目方发布的安全审计结果公告，回答的是「Vitess 上一次审计已经过去四年，今天的代码还安全吗」。结论是代码基线健康：零 Critical，问题集中在 Moderate 及以下，且可修复项都已修复或排期。对使用 Vitess 的团队来说，值得关注的不是「零 Critical」这个结论本身，而是审计范围里包含的 SLSA 供应链评审——它决定了你能否验证自己拉下来的二进制到底是不是项目构建出来的。

---

Vitess 维护者团队很高兴公布最近一次针对 Vitess 代码库的第三方安全审计结果。

Vitess 上一次接受审计是在 2019 年。考虑到已经过去的时间，以及这期间代码变更的规模，维护者团队决定申请一次新的审计。

从 2023 年 3 月开始，来自 [Ada Logics](https://adalogics.com) 的独立团队对 Vitess 做了一次完整的安全审计，并特别聚焦于 VTAdmin——这是 Vitess 中相对较新的一个新增组件。

## 审计范围

本次审计的目标是：

- 为 VTAdmin 产出一份正式的威胁模型（threat model）。
- 依据该威胁模型，对 VTAdmin 代码做手工审计。
- 让 Vitess 的 fuzz 测试套件与维护者识别出的威胁对齐。
- 对 Vitess 其余代码库做手工审计。
- 对 Vitess 做一次针对软件制品供应链等级（Supply Chain Levels for Software Artifacts，SLSA）的评审。

## 审计结果

- 审计期间没有发现 Critical 级问题。
- 共报告 12 个 Moderate / Low / Informational 级问题。
- Vitess 公布了两个 Moderate 严重级别的 CVE，并发布了包含修复的补丁版本。
- 所有在「我们控制范围内」的被报告问题，要么已经修复，要么已有在年底前修复的计划。
- 作为审计的副产品，我们删掉了一些无用代码——这从来都是好事。
- Ada Logics 为 Vitess 的 fuzz 测试套件额外贡献了两个 fuzzer。
- 在审计开始之前，Vitess 团队就已经着手生成 SLSA 制品（例如 provenance attestation），这部分工作仍在进行中。

报告中的一些亮点：

> 「我们对 VTAdmin 的总体评价非常正面。VTAdmin 遵循了安全的设计与编码实践。」

> 「VTAdmin 的代码整洁、结构良好，因此易于理解和审计。」

> 「这种对安全披露的专业响应，是维护良好的安全策略的重要组成部分。」

我们感谢 [Cloud Native Computing Foundation](https://cncf.io) 赞助本次审计，也感谢 [OSTIF](https://ostif.org) 为审计提供的协调支持。

特别感谢 Andrew Mason 和 Dirkjan Bussink 承担了大部分修复工作，以及 Ada Logics 的 Adam Korczynski 和 David Korczynski 执行了本次审计。

完整审计报告可以[在这里](https://github.com/vitessio/vitess/tree/main/doc/VIT-03-report-security-audit.pdf)阅读。

> 💡 **译注**：为什么一次审计里要专门做 SLSA 评审？因为审计保证的是「源码里没有已知缺陷」，而 SLSA 保证的是「你拿到的二进制确实由这份源码、经这条构建流水线产出」——即 provenance attestation（来源证明）。这两件事缺一不可：前者防漏洞，后者防被篡改的构建产物。Vitess 用「仍在进行中」来描述它，说明生成 provenance 需要改造构建流程，而不是写个文档就能完成。

## 总结

- **零 Critical 不等于零风险**：12 个 Moderate / Low / Informational 问题里仍有 2 个升级为 CVE，升级前应对照补丁版本号检查自己的部署。
- **审计的价值在范围设计**：威胁模型先于手工审计、fuzz 目标与威胁对齐，比单纯「扫一遍代码」更能覆盖真实攻击面。
- **VTAdmin 是这次的重点**：新组件往往缺少历史沉淀，被单独拉出来做威胁建模是合理做法。
- **SLSA 是长期项**：文章明确说 provenance attestation 还在推进，说明供应链可信是可交付能力，而不是一次性结论。
- **删除无用代码也是收益**：攻击面缩小本身就是安全改进，公告里把它列为结果而非附带说明。
