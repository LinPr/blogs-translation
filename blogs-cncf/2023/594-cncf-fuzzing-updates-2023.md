# CNCF Fuzzing 2023 年度进展：一本 60+ 页手册与 7 个项目的专项审计

> 原文标题：CNCF Fuzzing updates 2023
> 原文链接：https://www.cncf.io/blog/2023/11/07/cncf-fuzzing-updates-2023/
> 发布日期：2023-11-07
> 原文作者：David Korczynski、Adam Korczynski

---

## 核心要点

- CNCF 发布《Fuzzing Handbook》，位于 TAG-Security 仓库，60 多页，覆盖 C/C++、Golang、Python，Rust 与 Java 待补；重点是「用全开源框架把连续 fuzzing 跑起来」而非只讲概念。
- 2023 年下半年三个项目完成专项 fuzzing 审计：Dapr、Knative、Kyverno。
- Dapr 审计产出 **39 个 fuzzer** 的持续 fuzzing 套件（跑在 OSS-Fuzz 上），审计期间发现 3 个问题并全部修复；随后的安全审计在其基础上新增 fuzzer，命中第三方依赖的高危漏洞 **CVE-2023-37475**。
- Kyverno 审计新增 **15 个 fuzzer**，直接瞄准 admission handler 这类暴露在集群不可信输入下的高阶入口，审计期间发现 3 个问题。
- Knative 审计覆盖 Eventing、Serving、Pkg 三个子项目，围绕 OSS-Fuzz 建立套件，并重写既有 CRD fuzzer 以更有效利用覆盖率反馈；审计结束数月后这些 fuzzer 仍在运行。
- 2023 年上半年另有 Cilium、containerd、Crossplane、Helm 四个项目完成审计：containerd 命中 **CVE-2023-25153**（恶意 OCI 镜像耗尽内存导致完整 DoS），Helm 命中 **CVE-2022-23524 / 23525 / 23526 / 36055**。

## 导读

这篇是 CNCF fuzzing 项目的年度盘点，没有新架构、只有交付与结果。它回答两个问题：一年下来沉淀了什么可复用的东西（手册、仓库、OSS-Fuzz 集成），以及在真实项目上到底挖出了什么（7 个项目的审计与若干 CVE）。对项目维护者最有价值的是审计结论的模式——Dapr 的 39 个 fuzzer 成了后续安全审计的跳板，Kyverno 选择 fuzz 高阶入口并因此更依赖「连续性」，Knative 则重写既有 fuzzer 以用上覆盖率反馈。这三点基本就是「怎么把 fuzzing 真正接进项目」的三条路径。

---

Fuzzing 在当今的软件开发实践中扮演着核心角色，用于保障软件的安全性与可靠性。CNCF 致力于推动把 fuzzing 纳入 CNCF 项目的开发实践，本文中我们将介绍 2023 年的一些进展。

我们建议先阅读之前关于 fuzzing 的博客文章，它们提供了关于 CNCF 如何帮助落地 fuzzing 的有用数据与指标：

- [Improving Security by Fuzzing the CNCF landscape](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)
- [CNCF fuzzing open source projects for security and reliability](https://www.cncf.io/blog/2023/04/18/cncf-fuzzing-open-source-projects-for-security-and-reliability/)

注：CNCF fuzzing 团队将在 KubeCon NA 的 projects pavilion 设展位，如果你对 fuzzing 好奇，欢迎过来聊聊。

### 推出 CNCF Fuzzing Handbook

帮助开发者落地 fuzzing 的一项核心工作是编写易于获取的参考材料，清楚地描述如何在某个具体软件包上应用 fuzzing。改善这一点是我们近几个月工作的主要部分，因此我们很高兴宣布：我们已经编写了一本 fuzzing 手册，它以完全开源的 fuzzing 框架来介绍 fuzzing。

该手册可在 TAG-Security 仓库中获取，[点此查看](https://github.com/cncf/tag-security/blob/main/security-fuzzing-handbook/handbook-fuzzing.pdf)，它是一份超过 60 页 fuzzing 相关材料的综合实操指南。手册首先介绍 fuzzing 背后的概念与核心技术，然后以务实的方式全面覆盖 fuzzing，包含大量代码示例。目标是让读者对 fuzzing 形成实践直觉，从而能把它应用到任意软件包上。手册还包含大量关于如何使用开源 fuzzing 框架 [OSS-Fuzz](https://github.com/google/oss-fuzz) 建立连续 fuzzing 体系的文档。手册介绍了针对 C/C++/Golang 和 Python 的 fuzzing，我们也计划补充 Rust 与 Java。

手册是一份「活文档」，预计会根据 fuzzing 用户的需求持续扩展与调整。手册聚焦通用概念与技术，我们也建议访问 CNCF 专门的 [fuzzing 资源仓库](https://github.com/cncf/cncf-fuzzing)，其中包含用于 fuzz 大型 CNCF 项目的许多源码示例，以及相关 fuzzing 审计报告的链接。

我们欢迎对手册的反馈、指出的局限与建议，也乐意补充与 CNCF 项目相关的内容。

> 💡 **译注**：为什么「手册 + OSS-Fuzz」的组合比「写几个 fuzzer」重要得多？单个 fuzzer 的价值随时间衰减——代码一改，语料和入口就可能失效。真正决定收益的是**连续性**：fuzzer 挂在 OSS-Fuzz 上每次提交都跑，覆盖率反馈持续积累语料，才有机会撞上深路径里的边界条件。手册把「怎么接入 OSS-Fuzz」写成步骤，本质是在降低项目启动连续 fuzzing 的门槛；下面三个审计里 Kyverno 的案例正好说明，越是瞄准高阶 API 的 fuzzer，越需要长时间运行才有产出。

### 三个近期完成的 fuzzing 审计

除手册之外，CNCF 继续通过 fuzzing 集成与开发支持 CNCF 项目。过去几个月里有三个 CNCF 项目完成了专项 fuzzing 审计：Dapr、Knative 和 Kyverno。各份完整审计报告见以下链接：

- Dapr：[审计报告](https://docs.dapr.io/docs/Dapr-june-2023-fuzzing-audit-report.pdf)与[公告](https://blog.dapr.io/posts/2023/06/30/dapr-completes-fuzzing-audit/)。
- Kyverno：[审计报告](https://kyverno.io/blog/2023/09/06/kyverno-completes-fuzzing-security-audit/kyverno-2023-fuzzing-security-audit.pdf)与[公告](https://kyverno.io/blog/2023/09/06/kyverno-completes-fuzzing-security-audit/)。
- Knative：[审计报告](https://github.com/knative/docs/blob/main/reports/ADA-knative-fuzzing-audit-22-23.pdf)与[公告](https://knative.dev/blog/events/fuzzing-audit-2023/)。

下面我们给出每份报告的摘要：

Dapr 的 fuzzing 审计成果是一套成熟的、由 39 个 fuzzer 组成的 fuzzing 套件，持续运行在 OSS-Fuzz 上。审计过程中这些 fuzzer 发现了 3 个问题，且均已修复。有意思的是，在其 fuzzing 审计之后完成的安全审计在这套 fuzzing 套件之上又新增了 fuzzer——这得益于 fuzzing 审计期间工程化建立的连续化配置。Dapr 安全审计的审计员为 Dapr 的一个第三方依赖编写了 fuzzer，在该依赖中发现了一个高危 CVE（CVE-2023-37475）。该 CVE 并未以高危方式影响 Dapr。Dapr 的 fuzzing 工作表明，一次专项 fuzzing 审计如何为后续审计（其中包含细致的威胁建模）铺路——后者可以针对威胁建模中识别出的暴露代码路径补充专门的 fuzzer。

Kyverno 的 fuzzing 审计新增了一套完整的连续 fuzzing 套件，包含 15 个 fuzzer。这些 fuzzer 瞄准高阶入口，具体来说是 Kyverno 的 admission handler。这些 handler 会以来自集群的 admission 请求形式暴露在不可信输入之下。这些传入请求在抵达 Kyverno 的 handler 时已经过认证，但它们处理的请求既可能来自低权限用户，也可能来自高权限用户。因此这些 fuzzer 测试的是 Kyverno 已知的攻击面。由于瞄准的是高阶 API，fuzzer 需要时间才能探索到 Kyverno 的深处，因此连续性对 Kyverno 的 fuzzing 套件尤为重要。Kyverno 的 fuzzer 在审计期间发现了 3 个问题。

Knative 的 fuzzing 审计聚焦于 Knative 核心子项目：Eventing、Serving 与 Pkg。审计员围绕 OSS-Fuzz 构建了 Knative 的连续 fuzzing 套件，为复杂数据处理以及 Knative 的自定义资源类型新增了 fuzzer。复杂的数据路径是通过人工审阅识别出来的。Knative 源码树中原本已有用于测试其自定义资源类型缺陷的 fuzzer，审计员重写了这些 fuzzer，以便更高效地利用 fuzzing 插桩提供的覆盖率反馈。审计期间编写的所有 fuzzer 都被加入 Knative 的连续 fuzzing 套件，并在审计完成数月之后仍在运行。

{{< figure src="/images/posts/cncf/594-cncf-fuzzing-updates-2023/01-audit-flow.svg"
    caption="一次专项 fuzzing 审计的产出不是「一份报告」，而是一条持续运行的流水线：目标代码 + fuzzer 接入 OSS-Fuzz 后持续跑覆盖率引导的变异，新提交不断把语料推向更深的路径，最终产出可分诊的问题。" >}}

### 2023 年 CNCF Fuzzing 的延展

这三次审计之前，是 fuzz CNCF 项目忙碌的一年。今年早些时候，四个项目完成了各自的专项 fuzzing 审计：Cilium、containerd、Crossplane 和 Helm。审计进行时，containerd 与 Helm 都已毕业，Cilium 则在完成 fuzzing 审计一段时间之后毕业。containerd 的 fuzzing 审计发现了一个漏洞（CVE-2023-25153），它可能允许未认证用户用恶意 OCI 镜像耗尽机器内存。发现该问题的 fuzzer 能够以特定方式构造 OCI 镜像，从而耗尽内存并导致 containerd 完整拒绝服务。Helm 的 fuzzing 审计同样揭示出多个漏洞，并分配了多个 CVE（CVE-2022-23524、CVE-2022-23525、CVE-2022-23526、CVE-2022-36055）。

你可以在这里读到 Cilium、containerd、Crossplane 与 Helm 的 fuzzing 报告：

- Cilium fuzzing [审计报告](https://docs.cilium.io/en/stable/_downloads/9615617f6682a506cb8e18b1033218e3/CiliumSecurityAudit2022.pdf)与[公告](https://www.cncf.io/blog/2023/02/13/a-well-secured-project-cilium-security-audits-2022-published/)
- containerd fuzzing 审计[报告](https://containerd.io/img/ADA-fuzzing-audit-21-22.pdf)与[公告](https://www.cncf.io/blog/2023/03/02/containerd-completes-fuzzing-audit/)
- Crossplane fuzzing 审计[报告](https://github.com/crossplane/crossplane/blob/master/security/ADA-fuzzing-audit-22.pdf)与[公告](https://blog.crossplane.io/fuzzing-security-audit/)
- Helm fuzzing 审计[报告](https://github.com/helm/community/tree/main/security-audit/FUZZING_AUDIT_2022.pdf)与[公告](https://helm.sh/blog/helm-completes-fuzzing-security-audit/)

我们很期待继续用 fuzzing 工作支持 CNCF 生态，也欢迎 CNCF 项目维护者提供反馈与 fuzzing 需求。

---

## 总结

- **可复用的资产比一次性的报告更值钱**：60+ 页手册、`cncf-fuzzing` 仓库、OSS-Fuzz 接入路径，这三样让下一个项目不必从零开始。
- **审计的真正产出是持续运行的套件**：Dapr 的 39 个 fuzzer 成了后续安全审计的起点，Knative 的 fuzzer 在审计结束数月后仍在跑——判断一次审计是否成功，应看审计后套件是否还在 CI 里。
- **fuzz 什么入口，决定需要跑多久**：Kyverno 瞄准 admission handler 这类高阶入口，探索深、需要连续性；重写既有 CRD fuzzer 的 Knative 则说明「让覆盖率反馈真正起作用」往往比新增 fuzzer 收益更大。
- **收益是可量化的**：containerd 的 CVE-2023-25153 是未认证即可触发的完整 DoS，Helm 一次性带出 4 个 CVE——这类「解析不可信输入」的边界正是 fuzzing 的主场。
- **语言覆盖在扩展但仍有缺口**：C/C++、Golang、Python 已覆盖，Rust 与 Java 尚在计划中，用这两类语言实现的项目目前只能自行接入。
