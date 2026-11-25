# Cortex 完成 OSTIF 安全审计

> 原文标题：Cortex completes OSTIF security audit
> 原文链接：https://www.cncf.io/blog/2026/08/03/cortex-completes-ostif-security-audit/
> 发布日期：2026-08-03
> 原文作者：Daniel Blando（Cortex 维护者）

---

## 核心要点

- Cortex 完成了一轮由 **OSTIF** 组织、**Quarkslab** 执行的独立安全审计，采用白盒代码审计，审计窗口为 2026 年初春。
- 共产生 **7 个有安全影响的发现项**：**6 个 Medium**、**1 个 Low**，没有 High 或 Critical。
- 审计重点在**租户边界（tenant boundary）与集群操作**这两块功能的机密性、完整性和可用性，而非全代码库泛扫。
- 报告除了发现项之外，还产出了**项目专属文档、修复建议**与**面向未来安全开发的建议**。
- 7 个发现项均已修复并通过验证，官方建议升级到最新版本以获取修复。

## 导读

这是一篇简短的审计结果通告，信息集中在「怎么审的、查出什么、修复了没有」三件事上。对 Cortex 的使用者来说，结论是明确的好消息：6 个 Medium 加 1 个 Low，没有高危项，且全部已修复。更值得留意的是审计范围的选择——多租户长期存储这类系统，风险几乎都集中在租户隔离与集群级操作上，Quarkslab 把人力投在这两处，比笼统地过一遍代码更有针对性。文末给出了审计报告、修复响应、Cortex 官方博客与 Quarkslab 博客四个原始链接，需要技术细节的读者可以直接去看 PDF。

---

**Open Source Technology Improvement Fund** 很高兴分享我们对 [Cortex](https://cortexmetrics.io/) 的安全审计结果。Cortex 为 Prometheus 与 OpenTelemetry 提供长期、多租户、可水平扩展的开源存储。在 [Quarkslab](https://www.quarkslab.com/) 与[云原生计算基金会](https://www.cncf.io/)（CNCF）的支持下，Cortex 获得了定制化的审查，以及面向当前与未来安全开发的文档。

**审计过程**：

2026 年初春，来自 Quarkslab 的两位审计人员以白盒代码审计的方式评估了 Cortex 的整体安全姿态。他们先进行了一段发现（discovery）期，随后研究此前建立的威胁模型，并与项目维护者对目标进行对齐。在理解项目及其威胁向量之后，审计进入代码审查阶段，使用静态分析，最后进行动态测试。这部分工作的重点围绕**租户边界与集群操作**的安全健康状况展开，也就是审视这两块功能的机密性、完整性和可用性。

**审计结果**：

- 7 个有安全影响的发现项（Findings）
  - 6 个 Medium
  - 1 个 Low
- 定制化的项目文档
- 修复建议
- 面向未来安全开发的建议

报告记录下了审计人员的正面印象，也给出了关于项目优势与整体风险领域的洞察。本次工作中识别出的全部 7 个发现项都已获得验证过的修复，因此请升级到 Cortex 项目的最新版本，以享用维护者与审计人员在这项工作中投入的成果。若想进一步了解 Cortex 或参与贡献，请访问他们的[网站](https://cortexmetrics.io/docs/)。

> 💡 **译注**：为什么「6 个 Medium、0 个 High」仍然值得认真对待？在漏洞分级里，High/Critical 通常指「可被远程、无认证、直接拿权限」的问题；Medium 更多是「需要特定前提条件」的组合型缺陷。对 Cortex 这种多租户系统而言，租户隔离上的 Medium 往往意味着「某个租户能读到另一个租户的部分数据」——在单租户环境里几乎无害，在托管服务里就是数据泄露。这也解释了审计为什么把焦点放在 tenant boundary 与 cluster operations，而不是均匀铺开。

**致谢** 感谢促成这次合作的个人与团队：

- Cortex 维护者与社区，特别是：Daniel Blando
- Quarkslab，特别是：Pauline Sauder
- 云原生计算基金会（CNCF）

审计报告可以在[**这里**](https://ostif.org/wp-content/uploads/2026/07/26-04-2696-REP-Cortex-security-audit-V1.1.pdf)阅读。

审计修复响应可以在[**这里**](https://ostif.org/wp-content/uploads/2026/07/cortex-security-audit-response.pdf)阅读。

Cortex 的博客可以在[**这里**](https://cortexmetrics.io/blog/2026/07/07/cortex-security-audit-results/)阅读。

Quarkslab 的博客可以在[**这里**](https://blog.quarkslab.com/cortex-security-audit.html)阅读。

---

## 总结

- **结果本身是好消息**：7 个发现项全部落在 Medium 与 Low，没有 High/Critical，说明 Cortex 在多租户存储这类高危组件上，基础安全面还算稳。
- **审计范围选得比等级更重要**：把人力压在租户边界与集群操作上，等于直接冲着「运维者最怕的那种事故」去查；泛扫全库反而容易两头空。
- **Medium 在多租户语境下的含义**：这类缺陷常常需要前置条件才能利用，但在托管服务里可能等同于跨租户数据暴露，不能因为级别不高就搁置。
- **已修复 + 建议升级**：报告明确所有发现项均已修复并验证，所以「升级到最新版本」是这篇文章中唯一需要你立刻执行的动作。
- **文档产出与报告同等重要**：威胁模型、修复建议、面向未来的安全开发建议，是这次审计留给项目长期的东西，比 7 条 findings 本身更耐用。
