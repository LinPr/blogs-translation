# Notation 2023 年安全审计结果公布

> 原文标题：Announcing results of Notation security audit 2023
> 原文链接：https://www.cncf.io/blog/2023/07/11/announcing-results-of-notation-security-audit-2023/
> 发布日期：2023-07-11
> 原文作者：Notary Project 维护者

---

## 核心要点

- 2023 年初，CNCF 资助 Notary Project 与 Ada Logics 完成了 Notation 库与 CLI 的首次安全审计，共发现 **7 个问题**：1 个高危、2 个中危、3 个低危、1 个信息级。
- 全部 7 个问题在 **Notation v1.0.0-RC.6** 中修复，因此 RC-7 与即将发布的 1.0.0 都已包含修复；其中 3 个问题申请了 CVE，另外 4 个是文档或 CLI 参数命名问题，按非 CVE 跟踪。
- 最严重的一类漏洞是「无限数据攻击」：攻击者给一个镜像挂上大量签名，让 `notation ls` 无限枚举直至资源耗尽，形成拒绝服务。
- 修复方式是给枚举加**默认 100 个签名的可配置上限**（CVE-2023-33957、CVE-2023-33958）；另有一个「验证了非预期 artifact」的问题（CVE-2023-33959）在 notation-go 库中修复。
- 此前 2023 年 3 月完成的 fuzzing 审计已为 3 个 Notation 代码仓库写下 20 个 fuzzer，并发现 2 个问题（含 1 个关键安全修复）。
- Notation 构建流程目前**不生成** SLSA provenance，维护者计划补充，以保证二进制来源可验证。

## 导读

这是一篇安全审计的结项公告，信息密度集中在「发现了什么、怎么修的、还差什么」。值得注意的不是「7 个问题」这个数字，而是问题的分布：真正能被利用的只有 3 个，其余是文档缺失和参数命名误导——这恰恰是供应链工具最常见的安全欠账。文章还顺带交代了 fuzzing 审计的成果和 SLSA provenance 的缺口，读完之后你会清楚 notation 这条签名链路当前的可信边界在哪里。

下图是这次审计的问题分类与修复落点：

{{< figure src="/images/posts/cncf/449-announcing-results-of-notation-security-audit-2023/01-findings-map.svg"
    caption="7 个问题分成三类：能被远程触发的拒绝服务（3 个，均有 CVE）、未来可能被触发的不确定行为（1 个，信息级）、文档与参数命名缺陷（2 个）以及验证对象错位（1 个，有 CVE）；除文档类外全部落在 RC.6。" >}}

---

2023 年初，Notary Project 在[云原生计算基金会](https://cncf.io/)的指导下，开始与 [Ada Logics](https://adalogics.com/) 合作，对 Notation 库与 CLI 进行首次安全审计。Notation 库与 CLI 是最新 Notary Project 规范的参考实现。Ada Logics 发现了 7 个问题，这些问题已由 Notary Project 维护者修复。本文总结整体发现，并记录从这次安全审计结果中学到的几点经验。

我们非常感谢 CNCF 资助这项工作、OSTIF 安排审计，以及 Ada Logics [执行](https://adalogics.com/blog/notation-security-audit-2023)并[发布](https://github.com/notaryproject/notaryproject/blob/main/security/reports/audit/ADA-notation-security-audit-23.pdf)了这次安全审计。

## 发现汇总

Ada Logics 识别出 7 个严重程度不一的问题：

- 1 个高危问题
- 2 个中危问题
- 3 个低危问题
- 1 个信息级问题

所有问题均在 [Notation v1.0.0-RC.6](https://notaryproject.dev/blog/2023/announcing-notation-rc6/) 中修复。因此，Notation CLI 后续的所有发布——包括最新的 RC-7 和即将到来的 1.0.0——都包含这些修复。Notary Project 维护者为其中三个问题申请了 CVE，其余四个作为非 CVE 问题跟踪，涉及文档或 CLI 命令参数改名。

以下是本次安全审计中识别出的 7 个问题的具体细节：

- `notation ls` 中可能的无限数据攻击，ADA-NOT-23-1，即 [CVE-2023-33958](https://github.com/notaryproject/notation/security/advisories/GHSA-rvrx-rrwh-r9p6)，在 Notation-v1.0.0-RC.6 中修复。
- 允许的签名上限可能导致无限数据攻击，ADA-NOT-23-2，即 [CVE-2023-33957](https://github.com/notaryproject/notation/security/advisories/GHSA-9m3v-v4r5-ppx7)，在 Notation-v1.0.0-RC.6 中修复。
- 覆盖全局变量可能导致 Notation 在将来出现未定义行为，ADA-NOT-23-3，在 Notation-v1.0.0-RC.6 中修复。
- 安全相关文档不足，ADA-NOT-23-4，已通过在「安全部署 Notation」中更新文档修复。
- 环境变量中以明文存储敏感信息，ADA-NOT-23-5，已通过补充「如何向 OCI registry 认证」的安全最佳实践文档修复。
- 对拉取的 artifact descriptor 校验不足，ADA-NOT-23-6，即 [CVE-2023-33959](https://github.com/notaryproject/notation-go/security/advisories/GHSA-xhg5-42rf-296r)，在 Notation-v1.0.0-RC.6 中修复。
- `notation inspect` 中资源耗尽导致的拒绝服务，ADA-NOT-23-7，在 Notation-v1.0.0-RC.6 中修复。

## 按类别看细节

### 无限数据攻击可导致资源耗尽，进而形成拒绝服务（ADA-NOT-23-1、ADA-NOT-23-2、ADA-NOT-23-7）

这个问题最初是针对 `notation list` 命令报告的，该命令会列出与某个已签名镜像（OCI artifact）关联的所有签名 artifact。该问题也会影响其他 CLI 命令，例如 `notation inspect`，或会拉取镜像所有关联签名的 `notation verify`。细节参见 [CVE-2023-33957](https://github.com/notaryproject/notation/security/advisories/GHSA-9m3v-v4r5-ppx7) 与 [CVE-2023-33958](https://github.com/notaryproject/notation/security/advisories/GHSA-rvrx-rrwh-r9p6)。风险在于，威胁行为者可以给某个 OCI artifact（例如容器镜像）关联大量签名，使 Notation 无休止地枚举所有签名，从而发起拒绝服务攻击。修复相对直接：为 Notation CLI 的任意操作设定一个默认可配置的最大枚举上限——100 个签名。用户可按自身需要调整这个数字。

> 💡 **译注**：为什么是「默认 100」而不是直接拒绝额外签名？因为签名数量本身是合法的表达力——多签、多副本、密钥轮换都会让数量上涨。若硬性禁止，就会把安全策略变成一个可用性事故。所以这里选择的是**有界枚举**：既让攻击者无法无限撑大工作量，又给正常用户留了可调的余地；代价是签名超过上限的镜像需要显式提高阈值才能被完整验证。

### 覆盖全局变量可能导致未定义行为（ADA-NOT-23-3）

Notation 在验证命令中覆盖了一个全局 import 标识符。当前没有可利用的方式，但若将来有贡献者加入能让攻击者触发问题的代码，它可能导致 Notation 出现未定义行为。由于我们没找到攻击向量，该问题被标记为信息级。

### 文档不足与 CLI 命令描述不清（ADA-NOT-23-4、ADA-NOT-23-5）

Notation 维护者完善了文档，补充了以下安全最佳实践：

- [安全部署 Notation](https://notaryproject.dev/docs/concepts/secure-deployment/)
- 安全地开发与管理插件。确保插件从可信来源下载
- 将 `plain-http` 参数改名为 `insecure-registry`，以明确「通过 HTTP 向 registry 认证是不安全的，只应用于测试目的」

### 校验了非预期的 artifact（ADA-NOT-23-6）

该问题允许已攻陷 registry 的威胁行为者，对非预期的 artifact 进行签名或验证。细节参见 [CVE-2023-33959](https://github.com/notaryproject/notation-go/security/advisories/GHSA-xhg5-42rf-296r)。该问题已在 notation-go 库中修复，现在会校验 Notation 签名或验证的 descriptor 正是用户提供的那一个。

## Fuzzing

Notary Project 于 2023 年 3 月宣布完成 fuzzing 安全审计。该审计同样由 Ada Logics 执行，属于 [CNCF 的一项倡议](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)，目的是把 fuzzing 引入 CNCF 全景。fuzzing 审计为 3 个 Notation 代码仓库编写了 20 个 fuzzer，并发现和处理了 2 个问题，其中包含一个关键安全修复。fuzzing 审计的完整报告见[这里](https://github.com/notaryproject/notaryproject/tree/main/security/reports/fuzzing/ADA-fuzzing-audit-22-23.pdf)。

## SLSA

Supply chain Levels for Software Artifacts（SLSA）是一份标准与控制措施的清单，用于防止篡改、提升完整性，并保护软件包与基础设施的安全。它被组织为一系列等级，逐级提供更高的完整性保证。

Notation 的构建流程目前不生成 provenance artifact。Notary Project 维护者计划为 Notation 生成 provenance artifact，以确保二进制的来源可追溯。

## 结语

Notary Project 维护者衷心感谢 CNCF、OSTIF 与 Ada Logics 赞助、组织并执行了这次安全审计。除了上述观察之外，审计方还指出，Notation 贡献者在实现上遵循了较高的安全标准与最佳实践。

如果你对审计报告有疑问，可以在 [CNCF](https://slack.cncf.io/) Slack 工作区的 [#notary-project](https://cloud-native.slack.com/messages/notary-project/) 频道联系 Notary Project 维护者。如果你发现任何安全漏洞，请按照这份[指南](https://github.com/notaryproject/.github/blob/main/SECURITY.md#reporting-a-vulnerability)，通过各 Notary Project 仓库的 GitHub 安全漏洞披露流程提交。

---

## 总结

- **可利用面比问题数量小得多**：7 个问题里只有 3 个拿到了 CVE，其中两个是同一类「无限枚举签名」的 DoS，另一个是「验证对象错位」。剩下的 4 个是文档缺失、参数命名误导和一处尚无攻击向量的全局变量覆盖。
- **供应链工具的安全欠账常常在文档里**：`plain-http` 改名为 `insecure-registry` 这类改动不修任何代码，但直接决定了用户会不会在生产里用明文认证。审计把这类问题单列出来是对的。
- **上限要可配置**：默认 100 个签名的枚举上限是这次修复的核心手法，既堵住 DoS，又保留多签与密钥轮换的合法空间。
- **还差 provenance**：Notation 目前不产出 SLSA provenance，二进制来源无法被独立验证；这是签名工具自身可信链条上最明显的一段空白。
- 适用边界：本文结论针对 Notation v1.0.0-RC.6 及之后版本，仍在使用 RC.6 之前版本的环境应尽快升级。
