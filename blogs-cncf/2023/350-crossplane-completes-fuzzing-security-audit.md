# Crossplane 完成模糊测试安全审计

> 原文标题：Crossplane completes fuzzing security audit
> 原文链接：https://www.cncf.io/blog/2023/03/24/crossplane-completes-fuzzing-security-audit/
> 发布日期：2023-03-24
> 原文作者：Adam Korczynski、Jared Watts

---

## 核心要点

- Crossplane 完成一轮模糊测试安全审计，由 Ada Logics 执行、CNCF 资助（属于「用模糊测试改进 CNCF 生态安全」计划），共产出 **13 个 fuzzer**，在 Crossplane 与 crossplane-runtime 两个项目中合计发现 **4 个问题**。
- 其中 1 个是安全问题：半可信用户可控制 crossplane-runtime 在特定状态下分配的内存量，通过资源耗尽造成拒绝服务，为此分配了 **CVE-2023-27483** 与 **CVE-2023-27484** 两个编号。
- 修复以补丁版本形式对全部受支持的 Crossplane 版本发布，包括 crossplane-runtime **v0.19.2** 与 Crossplane **v1.11.2**。
- 审计一开始，Ada Logics 就把 Crossplane 接入了 Google 的 **OSS-Fuzz**，让 fuzzer 在审计期间与结束后都持续运行，一旦发现 bug 直接通知维护者。
- Crossplane 已达成稳定的 v1 里程碑并宣布可用于生产，但目前仍是 CNCF 孵化级别项目；模糊测试只是其安全加固投入的起点。

## 导读

这是一篇典型的安全审计收尾公告，值得读的地方不在结论而在方法：13 个 fuzzer 在两个仓库里只捞出 4 个问题，其中 1 个是能被半可信用户触发的内存耗尽型 DoS。文章解释了为什么「fuzzing 必须持续跑」而不是一次性做一轮——接进 OSS-Fuzz 之后，语料会一直积累、回归会被自动发现。对平台团队的实际意义是：Crossplane 这类「谁能写 Composition 谁就能影响控制面」的组件，其 DoS 面来自 API 输入的规模，而不是明显的越权。

---

Crossplane 很高兴地宣布，我们的模糊测试安全审计已顺利完成。这项工作由 [Ada Logics](https://adalogics.com/) 团队执行，并由 CNCF 资助，属于[把模糊测试引入 CNCF 生态](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)这一计划的一部分。本次审计编写了 13 个 fuzzer，在 Crossplane 的两个项目中共发现 4 个问题。

其中一个问题是安全缺陷，同时影响 [Crossplane 项目](https://github.com/crossplane/crossplane)及其关键依赖 [crossplane-runtime](https://github.com/crossplane/crossplane-runtime)。该问题被分配了两个 CVE 编号：

- CVE-2023-27483
- CVE-2023-27484

审计的完整报告见[这里](https://github.com/crossplane/crossplane/blob/master/security/ADA-fuzzing-audit-22.pdf)。

## Crossplane 是什么？

Crossplane 是一个用于构建云原生控制面的框架，不需要写代码。它有一个高度可扩展的后端（providers），让你能构建出可编排应用与基础设施的控制面，无论这些负载跑在哪里；它还有一个高度可配置的前端（compositions），让你掌控对外提供的声明式 API 的 schema。

Crossplane 目前是 CNCF 的孵化级别项目。项目虽然已经达成稳定的 v1 里程碑并被宣布可用于生产部署，但仍会继续成熟与加固。这一成熟过程中的关键一环，就是与 CNCF 和 Ada Logics 合作，改善我们的安全状况、发现漏洞，并确保漏洞被负责任地披露与修复。本文所述的模糊测试投入是我们整体安全工作中的重要部分，而这只是开始，后面还有更多。

## 模糊测试是什么？

模糊测试（fuzzing）是一种软件测试技术：把伪随机数据喂给应用，目的是找出缺陷与安全漏洞。这些伪随机数据由模糊测试引擎生成，并非真正的随机——引擎会生成并保存能探索目标应用新覆盖率的输入（也叫「测试用例」），再在这些输入的基础上变异，产生新的输入。模糊测试已被证明能在各类软件项目中有效发现可靠性缺陷与安全漏洞，也包括许多 CNCF 托管的项目。

> 💡 **译注**：注意这里说的「伪随机」不是随便撒字节。fuzzer 会根据覆盖率反馈保留「能走到新代码路径」的输入，形成语料库；正是这套反馈循环让它在没有人工构造用例的情况下钻到深层分支——也正因如此，把它接进 OSS-Fuzz 持续跑，价值远大于一次性跑一轮。

一套强大的模糊测试体系有个重要元素：连续性。fuzzer 持续运行至关重要。为此，Crossplane 接入了 OSS-Fuzz 项目——这是 Google 支持的开源项目，为关键开源项目持续运行 fuzzer，并在发现 bug 时通知项目维护者。只要项目仍在接入状态，OSS-Fuzz 就会用充足的资源持续运行这些 fuzzer。Ada Logics 在审计开始时就把 Crossplane 接入 OSS-Fuzz，这样在审计过程中以及审计结束之后，fuzzer 都会持续运行。

## 发现的问题

本次模糊测试审计共发现 4 个问题。其中一个是安全漏洞：它允许半可信用户控制 crossplane-runtime 在某个状态下分配的内存量，从而通过资源耗尽造成拒绝服务。该问题同时影响 crossplane-runtime 与 Crossplane，Crossplane 团队为此发布了两份安全公告：

- [GHSA-v829-x6hh-cqfq](https://github.com/crossplane/crossplane/security/advisories/GHSA-v829-x6hh-cqfq)
- [GHSA-vfvj-3m3g-m532](https://github.com/crossplane/crossplane-runtime/security/advisories/GHSA-vfvj-3m3g-m532)

该漏洞的修复以一组补丁版本向公众发布，覆盖所有受支持的 Crossplane 版本，包括最新发布的 crossplane-runtime [v0.19.2](https://github.com/crossplane/crossplane-runtime/releases/tag/v0.19.2) 与 Crossplane [v1.11.2](https://github.com/crossplane/crossplane/releases/tag/v1.11.2)。

## 如何参与

Crossplane 是一个社区驱动的项目，我们欢迎你加入社区，通过多种方式做贡献，例如提交和评论 [issue](https://github.com/crossplane/crossplane/issues/)、参加[社区会议](https://docs.google.com/document/d/1q_sp2jLQsDEOX7Yug6TPOv7Fwrys6EwcF5Itxjkno7Y/edit#heading=h.bag869lp4lyz)、分享你的[采用故事](https://github.com/crossplane/crossplane/blob/master/ADOPTERS.md)，以及为设计文档和 [pull request](https://github.com/crossplane/crossplane/pulls) 提供反馈。

具体到安全领域，我们鼓励并非常感谢你按照我们的[安全披露](https://github.com/crossplane/crossplane/blob/master/SECURITY.md)流程来报告漏洞。

我们很愿意听到社区的声音，因为正是社区让这个项目变得出色。无论你是开发者、用户，还是单纯对我们的工作感兴趣，都欢迎通过以下任一方式加入我们：

- [Crossplane 官网](https://www.crossplane.io/)
- [Github](https://github.com/crossplane/crossplane)
- [Twitter](https://twitter.com/crossplane_io)
- [Slack](https://slack.crossplane.io/)
- [Youtube](https://www.youtube.com/@Crossplane)
- [Email](mailto:info@crossplane.io)

---

## 总结

- **13 个 fuzzer、4 个问题，产出不算高，但含金量在「只有 1 个安全级」这条。** 说明大部分输入路径在解析阶段就被拒绝，真正的风险集中在「规模可控的输入触发大额分配」这类地方。
- **DoS 是控制面项目最现实的威胁模型。** Crossplane 的 Composition 与 provider 配置由平台用户编写，属于「半可信」输入；一个合法的 YAML 就可能在特定状态下把内存放大到不可接受的程度，这类 bug 用单元测试很难覆盖。
- **接进 OSS-Fuzz 比写完 13 个 fuzzer 更重要。** 审计结束、人撤走之后，fuzzer 仍在跑；语料持续累积，后续回归会在合入前被拦下。
- **修复走的是标准补丁通道。** crossplane-runtime v0.19.2 与 Crossplane v1.11.2 覆盖受支持版本，用户要做的就是升级到这两个版本或更高版本。
- **「v1 稳定 + 可用于生产」不等于「安全投入结束」。** 项目自述这轮模糊测试只是加固过程的开始，后续还会继续与 CNCF、Ada Logics 合作。
