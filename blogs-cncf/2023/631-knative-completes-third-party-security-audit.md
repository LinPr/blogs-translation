# Knative 完成第三方安全审计

> 原文标题：Knative completes third-party security audit
> 原文链接：https://www.cncf.io/blog/2023/12/11/knative-completes-third-party-security-audit/
> 发布日期：2023-12-11
> 原文作者：Adam Korczynski

---

## 核心要点

- 这是 Knative 几个月内完成的**第二次**第三方安全审计：7 月是 Ada Logics 做的 fuzzing 审计，这次聚焦威胁建模、人工代码审计与供应链风险评估。
- 审计范围以 Eventing、Serving、Pkg 三个核心子项目为主，Knative Extensions、Knative Func、Security-Guard 为辅。
- 共发现 **16 个**安全问题，除 1 个之外全部已通过上游补丁修复；其中 3 个问题位于 Knative 的第三方依赖中。
- 唯一被评为 **High** 的问题（ADA-KNATIVE-23-7）需要攻击者先污染 Knative 用户的供应链，真实场景下极少有用户以此方式消费 Knative，且该问题已修复。
- 审计期间分配了 **1 个 CVE**：CVE-2023-48713（Moderate），可让已在 Pod 内立足的攻击者瘫痪 Knative 自动扩缩容，已在 **v1.12.0 / v1.11.3 / v1.10.5** 修复。
- 顺带发现 Knative Serving 缺少几行 Prow 配置，导致其发布产物没有 SLSA provenance；修复后未来版本都会带可验证的 provenance。

## 导读

这是一篇结果通告：Knative 公布了由 Ada Logics 执行、OSTIF 协调、CNCF 出资的第三方安全审计结论。文章的价值不在于「审计通过了」这句话，而在于它把审计方法（威胁建模 + 人工代码审计 + 供应链风险）、问题分布（16 个问题、3 个在第三方依赖、1 个 High、1 个 CVE）和修复状态逐条交代清楚。读完之后你能判断：这些漏洞的实际触发门槛有多高，以及一个云原生项目该怎样把「可验证的构建来源」纳入安全基线。

---

Knative 很高兴宣布，由 [Ada Logics](https://adalogics.com/) 执行、[Open Source Technology Improvement Fund](https://ostif.org/)（OSTIF）协调的第三方安全审计已经完成。这是 Knative 在短短几个月内完成的第二次第三方安全审计。今年 7 月，Knative 完成了一次同样由 Ada Logics 执行的 fuzzing 安全审计。那次审计的重点是让 Knative 的 fuzzing 以自动化的方式持续改进；而这次完成的审计，重点在威胁建模、人工代码审计和供应链风险评估。

审计期间，Ada Logics 与 Knative 团队保持密切沟通，随着审计推进即时共享发现。Knative 团队与 Ada Logics 协作完成了所发现问题的缓解与修复。

审计主要覆盖 Knative 的三个核心子项目：Eventing、Serving 和 Pkg；对 Knative Extensions、Knative Func 和 Security-Guard 也做了少量关注。

Knative Extensions 是针对不同 Knative 使用场景的可选插件与扩展。例如用户可以在其中找到官方维护的多种 Knative Eventing 集成，Security-Guard 项目也归属 Knative Extensions。许多 Knative Extensions 子项目尚未完全成熟，不少还处于 Alpha 和 Beta 发布状态。

Ada Logics 共发现 16 个安全问题，除 1 个之外全部已通过上游补丁修复。发现的 3 个问题位于 Knative 的第三方依赖中。其中一个问题因其潜在影响被评为 High 严重级别（ADA-KNATIVE-23-7）。不过，攻击者需要先破坏 Knative 用户的供应链，而这在真实场景中极不可能发生，因为很少有 Knative 用户以能够支撑该攻击的方式消费 Knative；此外攻击者还需要极其精准地把握攻击时机。该问题已修复。

审计期间为另一个漏洞分配了 CVE：该漏洞可让已经获得提权位置的攻击者在集群中造成进一步破坏。攻击者需要首先在某个 Knative Pod 中立足，然后利用该漏洞造成 Knative 自动扩缩容的拒绝服务，从而使 Knative 完全无法扩缩容。该问题被分配为 **CVE-2023-48713**，严重级别 Moderate，已在 v1.12.0、v1.11.3 和 v1.10.5 中修复。

> 💡 **译注**：这里的分级差异值得注意——High 那个问题（ADA-KNATIVE-23-7）风险高但门槛也高（要先污染供应链），CVE-2023-48713 只是 Moderate 却更「现实」（只要能在 Pod 里立足）。评级衡量的是「一旦被利用的后果」，而实际风险还要乘上「利用路径有多长」。这也是为什么审计报告不能只看分数，必须看触发条件：前者几乎没有用户满足前置条件，后者一旦满足就直击控制面。

审计之前，Knative 已经投入建设了自己的 [provenance 生成器](https://github.com/knative/toolbox/tree/main/provenance-generator)，用来生成符合 SLSA 规范的 provenance 并将其加入发布产物。用户可以在消费之前按 [SLSA 官方指南](https://slsa.dev/spec/v1.0/verifying-artifacts)验证 provenance。Knative 维护者发现，Knative Serving 缺少几行 Prow 配置，导致 Knative Serving 的发布产物没有附带 provenance。该问题已[在此修复](https://github.com/knative/infra/pull/288)，从而确保 Knative Serving 未来的发布都会包含可验证的 provenance。

> 💡 **译注**：provenance 是「这个二进制是谁、用什么源码、在什么流水线上构建出来的」的密码学声明。它的意义在于把供应链攻击的检测点前移：攻击者即使替换了镜像，也无法伪造与官方构建流水线一致的签名，用户 `cosign verify-attestation` 就能发现。反过来说，只要某个发布版本漏掉了 provenance 生成，那一个版本就等于退回到「只能靠信任」的状态——所以 Knative 把「缺几行 Prow 配置」当成需要公开修复的问题，而不是配置瑕疵。

Knative 感谢 Ada Logics 执行本次安全审计、OSTIF 协调本次审计，以及 CNCF 为审计提供资金。

Knative 是一个鼓励社区贡献的开源项目。如果你希望参与 Knative 正在持续进行的安全工作，我们建议你通读这份报告，尤其是其中的战略建议（strategic recommendations）和 SAST 工具部分，这两部分都给出了对 Knative 安全态势有实际价值的建议。如果你有问题、意见或建议，可以[通过多种方式与社区交流](https://knative.dev/docs/community/)。

---

## 总结

- **审计的形态决定了它产出什么**：7 月的 fuzzing 审计产出的是「模糊测试覆盖度与自动化程度」，这次产出的是「威胁模型 + 人工审计结论 + 供应链风险清单」，两者互补而不重复。
- **16 个问题、1 个 High、1 个 CVE、几乎全部修复**：这是可以拿来横向对比其他 CNCF 项目审计结果的量化基线；值得注意的是 3 个问题出在第三方依赖里，说明审计必须穿透依赖树。
- **严重级别要乘以触发门槛**：ADA-KNATIVE-23-7 是 High 但现实利用路径极窄；CVE-2023-48713 只是 Moderate，却只需要一个 Pod 内立足点就能打瘫自动扩缩容。
- **供应链安全是「持续生成」而不是「审计一次」**：provenance 生成器早就存在，真正的缺口是 Serving 的发布流水线漏了配置——这类问题只能靠「每次发布都验证」发现。
- **次要子项目同样是攻击面**：Extensions、Func、Security-Guard 只做了少量关注，而其中大量项目还在 Alpha/Beta，属于典型的风险洼地。
