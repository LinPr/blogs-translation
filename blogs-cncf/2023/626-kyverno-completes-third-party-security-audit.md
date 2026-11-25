# Kyverno 完成第三方安全审计

> 原文标题：Kyverno completes third-party security audit
> 原文链接：https://www.cncf.io/blog/2023/12/05/kyverno-completes-third-party-security-audit/
> 发布日期：2023-12-05
> 原文作者：Kyverno maintainers

---

## 核心要点

- 审计由 Ada Logics 执行、OSTIF 协作、CNCF 出资，是一次覆盖四项目标的整体性安全审计，而非只看代码。
- 手工代码审计共发现 10 个安全问题，其中 4 个根因在尚未发布的 Notary verifier 里，1 个属于第三方依赖且已由 Cosign 维护者修复。
- 审计过程共分配 6 个 CVE，唯一「High」级别的是 CVE-2023-47630（Kyverno Engine Image Loader）。
- 使用官方发布版本的用户不受 Notary verifier 那 4 个 CVE 影响，因为这些代码从未进入任何公开版本；只有从 main 分支自行构建的用户会受影响。
- 新增的两个策略执行 fuzzer 未发现任何策略绕过；SLSA 评估显示 Kyverno 符合最高等级要求。
- 所有问题已修复并进入 Kyverno v1.10.6 与 v1.11.1。

## 导读

策略引擎是集群准入链路上的关键一环：它一挂，整个集群就写不进去；它一被绕过，所有的合规承诺就都失效了。Kyverno 这次第三方安全审计的价值正在于它同时回答了「实现有没有漏洞」和「策略能不能被绕过」两个问题。文章给出的不只是结论，还有方法论：威胁建模、手工审计、fuzzing 与 SLSA 四条线并行，各自得出了什么，以及哪些发现其实只影响开发者自己。对在评估 Kyverno 生产可用性的团队，这份报告可以用来判断升级到哪个补丁版本、以及该不该从 main 构建。

---

Kyverno 项目很高兴地宣布，它已完成第三方安全审计。审计由 [Ada Logics](https://adalogics.com/) 执行，与 Kyverno 维护者及[开源技术改进基金](https://ostif.org/)（OSTIF）合作，并由[云原生计算基金会](https://www.cncf.io/)（CNCF）出资。

这是一次整体性的安全审计，包含四个目标：

1. 为 Kyverno 定义正式威胁模型。
2. 针对安全漏洞开展手工代码审计。
3. 对照威胁模型评估 Kyverno 的 fuzzing 套件。
4. 依据 SLSA 评估 Kyverno 的供应链风险。

在手工代码审计目标下，Ada Logics 发现了 10 个安全问题。其中 4 个的根因在 Notary verifier 里——该组件在审计之前从未发布过。还有 1 个发现位于 Kyverno 的一个第三方依赖中，已由 Cosign 项目的维护者修复。

审计过程中总共为以下组件分配了 6 个 CVE：

| CVE ID | 受影响的 Kyverno 组件 | CVE 严重级别 |
| --- | --- | --- |
| CVE-2023-42816 | Notary verifier | Moderate |
| CVE-2023-42815 | Notary verifier | Low |
| CVE-2023-42813 | Notary verifier | Moderate |
| CVE-2023-42814 | Notary verifier | Low |
| CVE-2023-47630 | Kyverno Engine Image Loader | High |
| CVE-2023-46737 | Cosign（上游） | Low |

在 Ada Logics 于本次安全审计中报告这些发现之前，Notary verifier 从未进入过任何公开版本，因此从官方发布版本使用 Kyverno 的用户并未受这 4 个 CVE 影响。只有从 main 分支自行构建 Kyverno 的用户会受其影响——而从 main 构建是极不推荐的。

> 💡 **译注**：这里有一个容易误读的点：CVE 编号的存在不等于「发布版本有洞」。CVE 是对**代码库中的缺陷**做标识，只要缺陷存在于某个可获取的 commit 里，就应当分配编号，哪怕这段代码从未进过 release。所以判断影响面要看的是「这段代码在哪个版本被引入」，而不是「CVE 有多严重」。这也是为什么维护者强调「不要从 main 构建」——main 上既有未发布的功能，也有未修复的问题，它不承担任何兼容性与安全性承诺。

在审计的 fuzzing 目标下，Ada Logics 编写了三个新的 fuzzer 并加入 Kyverno 的 fuzzing 套件。今年早些时候，Kyverno 已完成过一次专门的 fuzzing 安全审计，当时 Ada Logics 把 Kyverno 接入了 OSS-Fuzz，并构建了一个聚焦高覆盖率入口点的 fuzzing 套件。在本次安全审计中，Ada Logics 专门为策略执行写了两个 fuzzer，试图构造能够绕过 Kyverno 策略的准入请求。此外，他们还为一个实现了复杂数据处理例程的第三方依赖写了一个 fuzzer。两个策略 fuzzer 没有发现任何可能的策略绕过；针对第三方依赖的 fuzzer 发现了两个可靠性 bug。

在 SLSA 目标下，审计者发现 Kyverno 令人印象深刻地符合最高等级的 SLSA 评分，从而为使用者提供了防篡改的构建产物。Kyverno 采用了 [slsa-github-generator](https://github.com/slsa-framework/slsa-github-generator)，通过在 GitHub Actions 上随发布同时生成可验证的 provenance 来确保满足 SLSA 第 3 级。使用者可以用 [slsa-verifier](https://github.com/slsa-framework/slsa-verifier) 校验 Kyverno 的 provenance。

Kyverno 维护者已迅速处理了审计中发现的全部问题，修复已并入 Kyverno v1.10.6 和 v1.11.1。通过把安全工作放在优先位置，Kyverno 团队希望为使用者提供顺畅且安全的体验。Kyverno 将继续投入于稳健的安全措施，保持在潜在威胁与漏洞之前。

有兴趣为 Kyverno 做贡献的安全研究者，可以[在这里](https://github.com/kyverno/kyverno/blob/main/SECURITY.md)了解如何上手，或者[参与 Kyverno 社区](https://kyverno.io/community)。

---

## 总结

- **四目标并行是这类审计的范式**：威胁模型定义「怕什么」，手工审计找「实现漏洞」，fuzzing 验「策略能不能被绕过」，SLSA 查「构建产物能不能被篡改」——四者覆盖的是不同层面的风险，缺一项结论就不完整。
- **10 个问题、6 个 CVE，只有 1 个 High**：且这个 High 在 Image Loader 而非策略引擎核心，说明准入决策这条主链路的实现相对扎实。
- **「未发布代码里的漏洞」仍需处理但不能等同于线上风险**：Notary verifier 的 4 个 CVE 对官方发行版用户零影响，判断影响面要看代码引入的版本，而不是 CVE 的严重级别。
- **策略 fuzzer 零绕过是本次最有价值的结果**：对策略引擎来说，「被绕过」比「崩掉」严重得多，专为构造绕过准入请求而写的 fuzzer 没找到路径，比修掉若干崩溃更有说服力。
- **SLSA 第 3 级靠的是 slsa-github-generator**：provenance 随发布自动生成，用户可用 slsa-verifier 自行校验，这把「信任维护者」换成了「验证构建」。
- 一句话：补丁版本 v1.10.6 / v1.11.1 是这次审计的交付物，升级到它们才算真正拿到了审计的收益。
