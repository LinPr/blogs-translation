# 用 SLSA 评估加固 CNCF 的软件供应链

> 原文标题：Building secure software supply chains in CNCF with SLSA assessments
> 原文链接：https://www.cncf.io/blog/2023/04/19/building-secure-software-supply-chains-in-cncf-with-slsa-assessments/
> 发布日期：2023-04-19

---

## 核心要点

- CNCF 联合 Chainguard，对两个毕业项目 **Argo** 与 **Prometheus** 做了基于 SLSA 的软件供应链安全评估，评估依据是当时尚未定稿的 **SLSA v0.1** 规范。
- **Argo CD** 在 source、build、provenance 三个部分全部达到 **SLSA Level 3**，意味着源码与构建平台均满足可审计性与来源完整性要求。
- **Prometheus** 的 Source 与 Build 同样是 **Level 3**，但发布产物中找不到 provenance 文档，Provenance 部分被判为 **Level 0**。
- Chainguard 的建议很具体：在 Prometheus 的构建基础设施里补上 provenance 生成，并覆盖 Prometheus 伞下的所有子项目。
- SLSA 相比「只给产物签名」多出来的关键一环是 provenance——它记录产物是怎么构建出来的、依赖了什么，从而让被篡改的产物既能被识别、也不会被采用。
- 评估进行时，Argo 维护者已在为发布对象补充 provenance 与签名，以进一步提升 SLSA 等级。

## 导读

这是一次供应链安全评估的结果公布，但信息量比一般的「我们又做了一次审计」要大：两个顶级项目在同一套量表下被打出了不同的分数，而分差恰好出在 provenance 这一项上。文章讲了 SLSA 是什么、Chainguard 怎么评的、Argo 和 Prometheus 各拿到什么等级，以及差距的具体成因。读完之后你会明白：源码可信、构建可信，并不自动等于「你手上这个二进制包可信」——中间那一环叫 provenance，而 Prometheus 那次正好缺的就是它。对正在设计内部构建流水线的团队来说，这三个分档就是一张现成的路线图。

---

为持续推进毕业项目与孵化项目的安全性，我们最近与 [Chainguard](https://www.chainguard.dev/) 合作，对两个毕业项目 Argo 和 Prometheus 的软件供应链安全实践进行了评估。

这些工作建立在既有安全投入之上：我们一直与 [OSTIF 合作开展独立安全审计](https://www.cncf.io/blog/2022/08/08/improving-cncf-security-posture-with-independent-security-audits/)，与 [ADA Logics 合作开展模糊测试审计](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)，而这次补上的是软件供应链这个安全健康度的关键维度。

对 Argo 和 Prometheus 的评估基于 [Supply-chain Levels for Software Artifacts](https://slsa.dev/)（SLSA），它提供了一套衡量软件供应链完整性的框架。SLSA 隶属于[开源安全基金会](https://openssf.org/)（OpenSSF），其中详细列出了可用于提升产物完整性、构建更具韧性系统的标准与技术控制项。

SLSA 最重要的方面之一是 provenance 文档的存在。provenance 文档超越了产物签名的范畴：它展示一个软件产物是如何被构建出来的、包含哪些依赖。这既能防止产物被篡改，也能防止被篡改过的产物被使用。

> 「随着我们持续看到软件供应链攻击在频率和严重程度上双双上升，我们认为现在比以往任何时候都更需要确保项目采取措施，借助 SLSA 持续改进其安全实践。」——Chris Anisczyck，CNCF CTO

## 结果

### Argo

Argo 是一组用于在 Kubernetes 上完成工作的工具集合，该项目于 2022 年 12 月毕业。

本次评估聚焦于 ArgoCD，即面向 Kubernetes 的 GitOps 持续交付工具。

Chainguard 评估团队的结论是：Argo CD 供应链的源码（source）、构建（build）与 provenance 三部分全部达到 SLSA Level 3。这意味着「源码平台与构建平台分别满足特定标准，以保证源码的可审计性与 provenance 的完整性」。更通俗地说，它表明一个系统的构建完全可信、构建定义来自源码、且系统具备加固过的 CI。审计进行时，维护者正在通过为发布对象补充 provenance 与签名来提升其 SLSA 等级。

完整的 ArgoCD SLSA 评估报告见[此处](https://github.com/argoproj/argoproj/blob/master/docs/software_supply_chain_slsa_assessment_chainguard_2023.pdf)。

### Prometheus

Prometheus 是 CNCF 使用最广泛的项目之一，提供云原生监控系统与时序数据库。

对 Prometheus 的评估在 Source 与 Build 两部分同样给出了 SLSA Level 3。然而，审计没有在已发布的产物中找到 provenance，因此 Provenance 部分被评为 SLSA Level 0。Chainguard 评估团队建议 Prometheus 维护者在 Prometheus 构建基础设施内部、以及 Prometheus 伞下的各个项目中实现 provenance 生成。

完整的 Prometheus SLSA 评估报告见[此处](https://prometheus.io/docs/operating/security/#external-audits)。

这些审计基于 SLSA 的 0.1 版本，该版本强调一组围绕源码、构建过程与 provenance 的软件供应链安全实践。关于 0.1 版 SLSA 规范的更多信息见：<https://slsa.dev/spec/v0.1/requirements>。截至本文撰写时，SLSA 1.0 规范已经公布。

两次评估的 Source 与 Build 部分结论一致，差别只出现在 Provenance 这一栏：

{{< figure src="/images/posts/cncf/380-building-secure-software-supply-chains-in-cncf-with-slsa-assessments/01-levels.svg" caption="同一次评估中 Argo CD 与 Prometheus 的得分差异：差距不在源码与构建，而在发布产物缺少 provenance。" >}}

> 💡 **译注**：为什么签名不够、还要 provenance？签名只回答「这个包是谁发布的」，它给的是**发布者身份**；provenance 回答的是「这个包是怎么被构建出来的」，它给的是**构建过程**。攻击者完全可以拿一个被植入后门的包，用维护者的合法密钥签名发布——签名验证会通过，但 provenance 会暴露构建来源不对（不是来自预期的仓库、预期的 CI、预期的提交）。所以 SLSA 把 provenance 单列为一部分评分，而不是把它当作签名的附属品；Prometheus 拿到 Level 3 / Level 3 / Level 0 这个组合，正是「流程可信、产物不可追溯」的典型画像。

## 总结

- 同一次评估、同一套量表，Argo CD 拿到三连 Level 3，Prometheus 拿到 Level 3 / Level 3 / Level 0，差距精确落在 provenance 上。
- SLSA Level 0 并不表示项目「不安全」，它表示该维度**没有可验证的证据**——这里指的是发布产物中没有 provenance 可查。
- 供应链安全是分层递进的：源码可信（Source）→ 构建可信（Build）→ 产物可追溯（Provenance），前一层达标不会自动带来后一层。
- 对自建流水线的团队，最低成本的一步是让 CI 在构建时自动产出并随产物发布 provenance，而不是事后补文档。
- 这次评估依据的是 SLSA v0.1，而 SLSA 1.0 规范已经公布；对照旧报告做规划时要注意版本差异，不要直接拿 0.1 的等级语言套 1.0 的要求。
