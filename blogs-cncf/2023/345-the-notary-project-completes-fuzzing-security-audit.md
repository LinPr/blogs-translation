# Notary 项目完成模糊测试安全审计

> 原文标题：The Notary project completes fuzzing security audit
> 原文链接：https://www.cncf.io/blog/2023/03/21/the-notary-project-completes-fuzzing-security-audit/
> 发布日期：2023-03-21
> 原文作者：Adam Korczynski、David Korczynski、Feynman Zhou

---

## 核心要点

- 审计由 Ada Logics 在 2022 年末至 2023 年初的几个月内执行，覆盖 Notary 三个活跃子项目，**共写出 20 个 fuzzer**，发现并修复 **2 个问题**，其中 1 个是严重安全缺陷。
- 严重缺陷编号 **CVE-2023-25656**：Notation-go 会因一份含 `=#` 字符序列的恶意安全策略触发内存耗尽，已在 **Notation v1.0.0-rc.3** 中通过拒绝含该序列的策略修复。
- 另一个问题为 slice bounds out of range panic，属于功能缺陷而非安全问题，根因同样在第三方依赖，崩溃可恢复，已在 **notation-go v1.0.0-RC.3** 修复。
- 两个问题的根因都不在 Notary 自己的代码里，而在第三方依赖——这正是 fuzzing 相对静态分析与人工审计的差异化价值。
- 三个项目已接入 **OSS-Fuzz**，fuzzer 托管在 `cncf/cncf-fuzzing` 仓库，因此审计结束后仍持续运行，不是一次性检查。

## 导读

这是一份安全审计的结果公告，信息密度集中在三个数字上：20 个 fuzzer、3 个子项目、2 个问题。但真正值得读的是「为什么只有 2 个」和「为什么这 2 个静态分析找不到」。文章先交代 Notary 项目与三个子项目的分工，再解释 coverage-guided fuzzing 的机制，然后落到两条具体发现——一条是被分配了 CVE 的内存耗尽漏洞，一条是可恢复的 panic。对正在给 Go 项目搭 fuzzing 流水线的读者，文末关于 OSS-Fuzz 与 `cncf-fuzzing` 仓库的双仓结构是最可直接复用的部分。

---

Notary 项目很高兴地宣布，其模糊测试（fuzzing）安全审计已经完成。本次审计由 Ada Logics 执行，是 [CNCF 的一项计划](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)的一部分，目标是把 fuzzing 引入整个 CNCF 生态。审计跨越 2022 年末到 2023 年初的数月时间，最终为 Notary 的 3 个子项目写出了 20 个 fuzzer，发现并处理了 2 个问题，其中包含一个严重安全修复。

审计的完整报告可以在[这里](https://github.com/notaryproject/notaryproject/tree/main/security/reports/fuzzing/ADA-fuzzing-audit-22-23.pdf)获取。

## Notary 项目简介

Notary 项目是一套用于签名与验证制品（artifact）、保障其分发过程安全的标准与工具。它 2015 年在 Docker 内部启动，支撑着 [Docker Content Trust](https://docs.docker.com/engine/security/trust/)——也就是 `docker trust` 那一组命令。借助 Notary 项目，用户可以证明数据的可信性，并验证已签名数据的完整性。

Notary 项目于 2017 年 10 月被 CNCF 接纳，以孵化项目（incubating project）的身份托管。贡献者既有独立个人，也有来自 Microsoft、AWS、Docker 等组织的成员。Notation-go 与 Notation-core-go 是 Notary 项目的子项目，这些实现的目标是构建一套可与符合 OCI v1.1 的 registry 配合使用的签名框架，让签名能够方便地与镜像关联并随镜像分发。

模糊测试审计覆盖了下面三个活跃的代码子项目：

- [Notary](https://github.com/notaryproject/notary)：用于运行可信集合并与之交互的服务端与客户端。
- [Notation-go](https://github.com/notaryproject/notation-go)：一组用于支持 OCI 制品签名与验证的库，基于 Notary 标准。
- [Notation-core-go](https://github.com/notaryproject/notation-core-go)：用于签名信封（signature envelope）的加密库，以及签名格式的具体实现。

## 对 Notary 项目做模糊测试

模糊测试是一种软件测试方法：把伪随机数据送入目标 API，目的是发现缺陷与安全问题。伪随机数据由 fuzzing 引擎生成，随着时间推移，它会生成能覆盖代码库更多部分的测试用例。这类做法叫「覆盖率引导的模糊测试」（coverage-guided fuzzing），在内存安全语言与内存不安全语言实现的项目中都被证明能有效发现缺陷。这其中包括若干其他 CNCF 托管项目；最近的一个例子是 containerd [在其模糊测试审计中](https://www.cncf.io/blog/2023/03/02/containerd-completes-fuzzing-audit/)发现了一个安全问题。

为什么需要给自己的软件做模糊测试？这里试着列出几条主要理由。第一，经验证据表明 fuzzing 是一种已被验证的找缺陷手段，在安全关键型软件中已经发现了数以万计的缺陷。第二，fuzzer 能找到静态分析和人工审计漏掉的缺陷。这是因为 fuzzer 依赖对被测代码的插桩与执行，从而获得与其他分析手段不同的视角，能观测到代码更深处，包括第三方依赖中的问题。举例来说，Istio 中一个高危漏洞 [CVE-2022-23645](https://github.com/istio/istio/security/advisories/GHSA-856q-xv3c-7f2f) 就源于一个相当不符合直觉的[行为](https://adalogics.com/blog/fuzzing-istio-cve-CVE-2022-23635)，静态分析和人工分析几乎不可能发现它。第三，fuzzing 在直觉上很自然——它与单元测试、集成测试关系紧密，因此能很好地融入开发者的工作流。第四，fuzzing 已经是领先科技公司安全开发生命周期的一部分，而且这一状况持续了十多年。

一套健壮的 fuzzing 体系有一个关键组成部分：确保 fuzzer 持续运行。Notary 项目模糊测试审计的审计方把 Notary、Notation-go 和 Notation-core-go 接入了 [OSS-Fuzz](https://github.com/google/oss-fuzz)。OSS-Fuzz 是 Google 运营的开源项目，以大规模算力持续运行关键开源项目的 fuzzer，因此能取得远高于开发者本地运行的运行时长与结果。OSS-Fuzz 是开源 fuzzing 基础设施中的关键一环，许多 CNCF 项目都已接入，包括 Kubernetes、Helm、containerd、Argo、Flux、Envoy、Fluent-bit 等。

下图是这套链路的三个角色，以及 fuzzer 源码为什么要放在独立仓库里：

{{< figure src="/images/posts/cncf/345-the-notary-project-completes-fuzzing-security-audit/01-fuzz-pipeline.svg"
    caption="fuzzing 审计链路：fuzzer 代码放在 cncf/cncf-fuzzing 仓库，OSS-Fuzz 从那里拉取并持续运行，命中的输入再回到三个子项目定位与修复。" >}}

审计方把三个 Notation 项目接入 OSS-Fuzz 之后，为三个项目分别编写了 fuzzer，并把它们加入 CNCF 的 fuzzing 仓库 <https://github.com/cncf/cncf-fuzzing>。随后他们让 OSS-Fuzz 从该仓库拉取这些 fuzzer，从而保证 fuzzer 在审计期间以及审计结束之后都能持续运行。

> 💡 **译注**：为什么要绕一层 `cncf/cncf-fuzzing` 仓库，而不是把 fuzzer 直接写进项目主仓？因为 OSS-Fuzz 的构建配置需要一个稳定的、由 OSS-Fuzz 侧维护的入口，而项目主仓的目录结构与构建方式随时可能变化。把 harness 放在独立仓库，OSS-Fuzz 那边只需要维护一份拉取配置；等 harness 稳定后再迁回上游主仓，还能顺带跑进项目自己的 CI。containerd 的审计后来就走完了这条「先独立、后上游」的路径。

## 发现

这次模糊测试审计发现两个问题，根因都在第三方依赖上。其中一个被判定为 Notation-go 中的内存耗尽漏洞，编号 **CVE-2023-25656**。该漏洞可由一份特制的恶意安全策略触发，策略中包含字符序列 `=#`。问题已在 **Notation v1.0.0-rc.3** 及之后版本修复，做法是拒绝任何包含该字符序列的策略。漏洞披露见 [GHSA-87x9-7grx-m28v](https://github.com/notaryproject/notation-go/security/advisories/GHSA-87x9-7grx-m28v)。

第二个被发现的问题是 slice bounds out of range panic，属于功能缺陷而非安全问题。根因在一个第三方依赖中，崩溃是可恢复的。该问题已在 **notation-go v1.0.0-RC.3** 中修复。

## 参与贡献

Notary 项目下有多个子项目，其中 Notation、Notation-go、Notation-core-go 等较新的子项目正处于活跃开发中。欢迎你为 Notary 项目的代码与文档做贡献；开始贡献的一个好办法是加入 [CNCF](https://slack.cncf.io/) Slack 工作区中的 [#notary-project](https://cloud-native.slack.com/messages/notary-v2/) 频道。如果你发现问题或想提出改进建议，可以在相关子项目的仓库里创建 issue 或提交 pull request。

---

## 总结

- **20 个 fuzzer 换 2 个问题**不是低效，而是基线：审计的价值一半在于挖出的缺陷，另一半在于把持续运行的 fuzzing 基础设施留给了项目。
- 两个问题的根因都在第三方依赖，说明 fuzzing 的观测深度能穿透到项目自身代码之外——这是静态分析和人工审计的结构性盲区。
- `=#` 这种字符序列触发的内存耗尽，是典型的「不符合直觉的输入」：策略解析器在处理转义时踩坑，只有真正把畸形输入喂进去才会暴露。
- 修复方式是白名单式的「拒绝含该序列的策略」，而不是重写解析逻辑——在安全修复里，缩小输入面往往比修正实现更快、更不容易引入回归。
- 真正让审计结果长期有效的不是报告，而是 OSS-Fuzz 的持续运行 + `cncf/cncf-fuzzing` 的 harness 托管；一次性审计只能证明「当时没有已知问题」。
