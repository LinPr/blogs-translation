# Crossplane 完成安全审计：加固项目、提升企业信心

> 原文标题：Crossplane Completes Security Audit – Hardening and Growing Enterprise Confidence
> 原文链接：https://www.cncf.io/blog/2023/07/27/crossplane-completes-security-audit-hardening-and-growing-enterprise-confidence/
> 发布日期：2023-07-27

---

## 核心要点

- Ada Logics 在 Crossplane 与 Crossplane Runtime 两个仓库中共发现 **16 个**安全问题：7 个 Low、8 个 Medium、1 个 High。
- 16 个问题中 **15 个已在 v1.13 修复**，并为所有仍在支持的版本发布了补丁版本；另有 2 个问题严重到分配了 CVE。
- 唯一的 High 级问题是 **CVE-2023-38495**：包管理器下载 OCI 镜像后，没有校验实际内容是否与预期一致，构成供应链攻击面。
- 修复（PR #4370）改为对下载的镜像及其各层做**完整的内容哈希校验**，代价是安装期小幅性能开销。
- 审计发现 **9 个问题落在 stable/beta 特性、7 个落在 alpha 特性**，说明实验性功能同样是主要攻击面。
- 此前已完成 fuzzing audit，加上本次完整审计与既有安全披露流程，项目已具备可复用的安全基线。

## 导读

Crossplane 把云资源抽象成 Kubernetes 对象，靠一套带包管理器的控制面来扩展能力——这套「从 registry 下载 OCI 包、解包、装进集群」的路径，正是供应链攻击最喜欢钻的地方。2023 年，项目方联合 Ada Logics、CNCF 与 OSTIF 做了一次完整安全审计，并在 7 月底公布结果。这篇公告把审计统计、威胁模型、唯一一个 High 级问题的根因与修复讲清楚了。读完你能得到三样东西：一份可核对的漏洞清单、一个「内容寻址校验为什么是这类问题的正确修复层」的直觉，以及判断自己该升到哪个版本的依据。

---

Crossplane 项目在过去几个月里与独立第三方安全研究公司 [Ada Logics](https://adalogics.com/) 合作，并联合 [CNCF](https://www.cncf.io/?s=security+audit) 与 [OSTIF](https://ostif.org/)，对本项目开展了一次安全审计。今天我们很高兴地宣布：审计已正式完成，完整报告与发现已在 [Crossplane 仓库](https://github.com/crossplane/crossplane/blob/master/SECURITY.md#audits)向公众开放。完成这次彻底的审计，是让项目走向成熟、完成加固、并持续提升企业信心的关键一步，也是我们朝着 CNCF 毕业（graduated）状态继续前进路上的重要环节。

## 审计结果概要

先看这次审计关键发现与结论的高层概览与统计：

- Ada Logics 团队共识别并报告了 **16 个**安全问题
- 其中 7 个被判定为 Low 严重性，8 个为 Medium，1 个被视为 High 严重性
- 9 个问题出现在 Crossplane 的 [stable](https://docs.crossplane.io/knowledge-base/guides/feature-lifecycle/#ga-features) 或 [beta](https://docs.crossplane.io/knowledge-base/guides/feature-lifecycle/#beta-features) 级别特性中，另外 7 个出现在 [alpha](https://docs.crossplane.io/knowledge-base/guides/feature-lifecycle/#alpha-features) 级别特性中
- 16 个问题中有 15 个已经修复并包含在 [v1.13 版本](https://blog.crossplane.io/crossplane-v1-13)里，同时为所有当前受支持的 Crossplane 版本发布了补丁版本
- 有 2 个问题影响足够严重，以致[分配了 CVE](https://github.com/crossplane/crossplane/security/advisories)

我们真心感谢 Ada Logics 团队对 Crossplane 代码库的严谨排查，以及他们以负责任的方式向维护者团队披露所发现的问题。毫无疑问，这次工作让 Crossplane 的部署变得更坚固、更安全，整个社区都会从中受益。

## 威胁模型与范围

本次审计的主要关注点是 [Core Crossplane](https://github.com/crossplane/crossplane) 与 [Crossplane Runtime](https://github.com/crossplane/crossplane-runtime) 两个仓库。这两个仓库既包含 Crossplane 自身的核心功能与机制，也包含 Crossplane provider 生态中很大一部分组件的核心功能，其重要性怎么强调都不过分。

虽然 Crossplane 及其 runtime 的整个代码库都在排查范围内，但审计在实践中自然地把重点放在了供应链攻击的潜在路径上。Crossplane 提供了一套有明确主张的包管理器，用来把新能力（provider 与 configuration）扩展进控制面——比如教会 Crossplane 如何在 AWS 中创建资源。包管理器会下载用户指定的 OCI 镜像，解开它，并把里面的内容安装进控制面。这条路径显然有可能被威胁行为者利用来实施供应链攻击、达成恶意目的，因此把重点放在这里被认定为审计的关键。

（原文此处有一张图：Crossplane 包的威胁模型与工作流，由完整审计报告提供。）

另一个重点领域是 Crossplane 提供给开发者的「claim」模型——开发者通过平台工程团队定义的抽象来申请基础设施资源。这个模型在开发者与平台工程师之间做了很强的关注点分离与权限隔离。平台工程师通常拥有组织全部基础设施资源的完整访问权限，而开发者则被有意限制在更窄的范围：只能访问用来表达其应用所需资源的简化抽象与 API。Ada Logics 团队重点审视了这个 claim 模型及其实现代码，以确保不存在可用于提权、或访问平台团队并未明确授权的资源的路径。

## 高危问题拆解

如前所述，16 个安全问题中有 1 个被判定为 High 严重性。鉴于其严重性与可利用性，该问题被分配了 [CVE-2023-38495](https://github.com/crossplane/crossplane/security/advisories/GHSA-pj4x-2xr5-w87m)。下面拆解这个问题的根因与修复方式。

当 Crossplane 包管理器按用户请求为控制面扩展功能（例如新增一个 provider）时，它会从 registry 下载符合 OCI 规范的镜像，然后解开其中包含的资源并应用到集群。虽然已有机制确保包管理器连接并从它想要的那个 registry 下载，但此前没有任何进一步校验去确认**实际下载到的内容**是否符合预期。这是一条关键的供应链攻击路径：如果某个 registry 被威胁行为者攻陷，他们就可以篡改该 registry 中某个 Crossplane 包的内容，而 Crossplane 会在不知情的情况下下载并安装这个不安全包的内容。

这个高危供应链攻击问题通过 [PR #4370](https://github.com/crossplane/crossplane/pull/4370) 讨论并修复。缓解该路径的修复方式，本质上是对下载到的镜像及其各层执行完整校验，确保下载到的字节与其内容哈希完全一致。这会在包安装期间带来轻微的性能开销，但考虑到它带来的安全收益，这个代价非常值得。

> 💡 **译注**：为什么「校验内容哈希」才是正确的那一层修复？OCI registry 的寻址方式是内容寻址：镜像的 digest 由 manifest 的内容算出，manifest 里又记录了每一层（layer）的 digest。问题在于从「解析 tag → 得到 digest」到「真正拉取各层」之间有一段窗口期，包管理器此前只相信「我连的是正确的 registry」，而不复核「我拿到的字节是不是 manifest 声明的那些」。于是被攻陷的 registry、被投毒的缓存或中间代理，都可以在这个窗口里替换内容。改为逐层比对哈希后，攻击者必须同时伪造 manifest 与所有层才能通过校验——篡改从「静默成功」变成「安装失败」，这才是可接受的失败模式。

## 持续抬高安全水位

Crossplane 项目现在已经完成了[模糊测试审计](https://blog.crossplane.io/fuzzing-security-audit/)和一次完整安全审计，并定义了严谨的[安全披露流程](https://github.com/crossplane/crossplane/blob/master/SECURITY.md)。在这些与安全相关的工作全部完成之后，项目已经拥有了一个相当出色的安全态势，我们打算只在这个良好基础上继续加固。

我们邀请你阅读本次审计的[详细报告](https://github.com/crossplane/crossplane/blob/master/SECURITY.md#audits)，也恳请用户社区与安全专业人士今后对项目中可能发现的任何漏洞进行[负责任披露](https://github.com/crossplane/crossplane/blob/master/SECURITY.md#reporting-a-vulnerability)。我们一起努力，才能让项目对所有采用者都保持安全可靠！

Crossplane 是一个社区驱动的项目，我们欢迎你加入社区，并通过多种方式参与贡献，例如提交与评论 [issue](https://github.com/crossplane/crossplane/issues/)、参加[社区会议](https://docs.google.com/document/d/1q_sp2jLQsDEOX7Yug6TPOv7Fwrys6EwcF5Itxjkno7Y/edit#heading=h.bag869lp4lyz)、分享你的[采用故事](https://github.com/crossplane/crossplane/blob/master/ADOPTERS.md)，以及为设计文档和 [pull request](https://github.com/crossplane/crossplane/pulls) 提供反馈。

我们非常愿意听到社区的声音，正是社区让这个项目变得出色。

无论你是开发者、用户，还是只是好奇我们在做什么，都欢迎通过以下任意渠道加入我们：

- [Crossplane 网站](https://www.crossplane.io/)
- [GitHub](https://github.com/crossplane/crossplane)
- [Slack](https://slack.crossplane.io/)
- [LinkedIn](https://www.linkedin.com/company/crossplane/)
- [Twitter](https://twitter.com/crossplane_io)
- [YouTube](https://www.youtube.com/@Crossplane)
- [Reddit](https://www.reddit.com/r/crossplane/)
- [Email](mailto:info@crossplane.io)

---

## 总结

- **数量与分布**：16 个问题里 7 个 Low、8 个 Medium、1 个 High；9 个落在 stable/beta 特性上，7 个落在 alpha 特性上——实验性功能并不因为「默认不开启」就安全。
- **唯一 High 级的教训**：包管理器信任了 registry 却没有复核下载内容，等于把供应链完整性外包给了 registry 运营方。修复方式是对镜像与各层做内容哈希校验。
- **升级动作**：15/16 已进 v1.13，且为所有受支持版本出了补丁；有 2 个问题带 CVE。仍在跑旧版本的环境应按官方补丁公告对齐版本。
- **边界**：审计范围覆盖 Core Crossplane 与 Crossplane Runtime，后者被大量 provider 复用，因此修复的收益会外溢到整个 provider 生态；但这不等于所有第三方 provider 都被审计过。
- **一句话**：这次审计把「默认信任 registry」改成了「默认校验内容」，这是供应链安全里最难也最值钱的那一步。
