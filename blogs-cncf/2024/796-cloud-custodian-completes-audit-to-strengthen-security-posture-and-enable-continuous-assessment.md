# Cloud Custodian 完成安全审计：加固安全基线并启用持续评估

> 原文标题：Cloud Custodian completes audit to strengthen security posture and enable continuous assessment
> 原文链接：https://www.cncf.io/blog/2024/04/19/cloud-custodian-completes-audit-to-strengthen-security-posture-and-enable-continuous-assessment/
> 发布日期：2024-04-19
> 原文作者：Cloud Custodian maintainers

---

## 核心要点

- Cloud Custodian 完成了一次安全审计：由 Ada Logics 执行、OSTIF 协调、CNCF 出资赞助，成果是「一次性审计 + 长期可持续的 fuzzing 基础设施」两件事。
- 审计路径是「先威胁建模、再代码审计、再接入 OSS-Fuzz、最后为项目定制 fuzzing 套件」，威胁模型在过程中持续修订。
- 审计后修复了两类不安全实践：临时文件处理与 URL 处理；同时把 OSS-Fuzz 测试并入常规流程，让漏洞发现从项目节点变成持续动作。
- 审计之前项目已有三道防线：所有 PR 用 Semgrep 与 Bandit 静态扫描、Docker 镜像用 Cosign 签名并附源码元数据、每次发布使用冻结的依赖图。
- 项目现有 400+ 贡献者，被数千个全球品牌用于把运维、成本、安全与合规治理代码化，是云治理领域的事实标准。

## 导读

这是一篇项目方的审计结项通告，信息量不大但结构清楚：为什么要审、怎么审、审完改了什么、以后靠什么持续发现漏洞。值得注意的是它的顺序——威胁模型先行，fuzzing 收尾，这说明一次安全审计真正的产出不是「修掉几个 bug」，而是把「怎么持续发现 bug」变成基础设施。如果你在给自研项目做安全投入的取舍，这篇可以当作一份最小可行的清单：静态扫描守住 PR、签名守住制品、冻结依赖守住发布、fuzzing 守住运行时输入面。

---

Cloud Custodian 维护者很高兴地宣布，与 Ada Logics 合作的安全审计已顺利完成。本次审计由 Open Source Technology Improvement Fund（OSTIF）协调，并由 Cloud Native Computing Foundation（CNCF）慷慨资助。这次审计是我们持续加固 Cloud Custodian 安全基线的重要一步。

多年来，Cloud Custodian 已成为云治理的事实标准。该项目让你能把治理的各个方面——运维、成本、安全与合规——全部代码化并自动化。数千个全球品牌在使用 Cloud Custodian，项目贡献者超过 400 人。在审计之前，Cloud Custodian 已实施了多项安全措施来保护自身运作：

- **静态分析（Static Analysis）**：所有 pull request 都会经过 Semgrep 与 Bandit 扫描，确保代码漏洞在开发流程早期就被发现并修正。
- **安全制品（Secure Artifacts）**：Docker 镜像制品发布时会附带用 Cosign 签名的源码元数据，提升分发物的完整性。
- **安全发布（Safe Releases）**：每次发布都在冻结的依赖图上进行，从而阻断注入攻击并保证可复现性。

**审计的目标与过程**

Ada Logics 发起的这次审计，主要目标是加固 Cloud Custodian 的安全框架。流程从编写一份完整的威胁模型开始，这份模型随后成为整个审计的路线图，并在审计过程中被不断细化，从而加深了我们对潜在安全威胁的理解与响应能力。

**关键活动**

**威胁模型形式化（Threat Model Formalization）**：建立一份正式的威胁模型是至关重要的第一步，它为识别与缓解风险提供了结构化的方法。

**代码审计（Code Audit）**：对 Cloud Custodian 代码库的审查，发现并修复了多个安全漏洞。

**接入 Fuzzing（Fuzzing Integration）**：一个重要的里程碑是把 Cloud Custodian 接入 OSS-Fuzz。这一举措让安全测试得以持续进行，从而不断发现和解决漏洞。

**开发 Fuzzing 套件（Fuzzing Suite Development）**：Ada 的团队专门为 Cloud Custodian 开发了一套有针对性的 fuzzing 套件。这套套件不仅检验 Cloud Custodian 抵御攻击的韧性，还搭建了可持续的基础设施，供后续的安全评估长期使用。

**审计带来的改进**

审计之后，项目做了如下几项关键改进：

**安全修复（Security Fixes）**：调整了与临时文件和 URL 处理相关的不安全实践。

**测试增强（Enhanced Testing）**：引入 OSS-Fuzz 测试进一步强化了我们的安全测试能力，确保对潜在威胁保持持续警惕。

> 💡 **译注**：为什么这次审计的价值主要落在「接入 OSS-Fuzz」而不是「修了几个 bug」？因为人工代码审计的覆盖面受限于审计者当下的视角，一次性投入换来的是当下已知问题的收敛；而 fuzzing 是把「未知输入的组合空间」交给机器长期穷举，每次 CI 提交都在重新探索。对一个以解析云厂商 API 响应、处理用户提供 URL 为主要输入面的治理工具来说，后者才是可持续的防线。

本次审计带来的洞察非常宝贵，对提升 Cloud Custodian 的安全基线贡献显著。我们将继续致力于 Cloud Custodian 的持续改进，确保它足够安全，并且始终跑在现代安全威胁之前。

我们感谢 Ada Logics 一丝不苟的工作、OSTIF 的协调，以及 CNCF 的支持。这次协作体现了我们的承诺：提供一个安全的工具，满足云治理不断演进的需求。

**资源**

[Cloud Custodian 官网](https://cloudcustodian.io/)

[Cloud Custodian GitHub](https://github.com/cloud-custodian/cloud-custodian)

OSTIF 博客文章：[ostif.org/cc-audit-complete/](http://ostif.org/cc-audit-complete/)

## 总结

- **审计的产出有两层**：表层是修掉临时文件处理与 URL 处理上的不安全实践，深层是把 OSS-Fuzz 与定制 fuzzing 套件留在项目里，让安全评估从一次性事件变成常态。
- **顺序值得抄**：先形式化威胁模型，再据模型决定审哪里、fuzz 哪里。没有威胁模型的审计，容易变成对代码风格的泛泛巡逻。
- **审计不等于从零建立安全**：项目在审计前已有静态扫描（Semgrep + Bandit）、制品签名（Cosign）、依赖冻结三条防线，审计是在这个基础上补「输入面」这一层。
- **对自研项目的启示**：把有限的预算投在「能持续跑的机制」上，比投在「一次性的深度报告」上收益更持久。
- 一句话：安全审计真正的交付物不是报告，而是那套以后每次提交都会自动运行的检查。
