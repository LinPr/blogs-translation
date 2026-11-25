# Backstage 安全审计与后续更新

> 原文标题：Backstage security audit & updates
> 原文链接：https://www.cncf.io/blog/2022/08/30/backstage-security-audit-updates/
> 发布日期：2022-08-30

---

## 核心要点

- 由 OSTIF 赞助、X41 D-Sec 执行的独立安全审计于 2022 年 8 月 18 日结束，共发现 2 个严重、2 个高危、5 个中危、3 个低危漏洞，合计 12 个主发现，另有 15 个无直接安全影响的旁支发现。
- 截至 Backstage 1.5 版本，12 个主发现中已有 8 个完全修复；多数修复其实在 1.3 版本就已包含，落后几个版本的用户不必紧张。
- 剩下 4 个未修复项里，3 个属于限流 / 内部 DoS 范畴：按新发布的 Backstage 威胁模型，这被明确划在 Backstage 的安全边界之外。
- 第 4 项是 service-to-service 认证能力不足，已通过引入 token 过期机制补上一部分，后续会随后端系统演进继续完善。
- 审计还强化了一个已有决定：「默认关闭登录」从 1.1 版本起适用于所有认证提供方，以降低用户被冒充的风险。
- 除审计报告外，项目同时发布首版 [Backstage Threat Model](https://backstage.io/docs/overview/threat-model)，把散落在文档各处的安全考量集中到一处。

## 导读

这是一篇项目公告，回答的问题是：一次外部安全审计到底给 Backstage 改了什么、还有什么没改、为什么没改。文章给出审计发现的完整分级与修复进度，逐条说明四个遗留项的性质——其中三个被威胁模型明确排除在范围外，一个已部分缓解；最后介绍新发布的威胁模型文档，说明它覆盖哪些角色与插件。读完你能判断自己所在版本是否已包含修复、哪些风险需要由部署方自己承担，以及该去读威胁模型的哪几节。

---

TL;DR：Backstage 的安全态势在持续成熟！今天我们发布一份独立安全审计报告，以及 Backstage 威胁模型的第一版。

作为 [CNCF](https://www.cncf.io/) 中的[孵化项目](https://www.cncf.io/blog/2022/03/15/backstage-project-joins-the-cncf-incubator)，Backstage 有幸参与了一次由赞助支持的安全审计。[Open Source Technology Improvement Fund（OSTIF）](https://ostif.org/)作为其持续保障开源软件生态安全工作的一部分赞助了本次审计，审计本身由 [X41 D-Sec](https://x41-dsec.de/) 执行。我们做审计的目标是评估并改善 Backstage 的安全态势，重点放在 Backstage 核心框架和插件上。

## 报告发现与修复

本次安全审计与改进工作已于本月早些时候、8 月 18 日结束。审计的**发现**合计为 2 个严重、2 个高危、5 个中危、3 个低危漏洞，另有 15 个无直接安全影响的旁支发现。截至 [Backstage 1.5 版本](https://backstage.io/docs/releases/v1.5.0)，12 个主发现中的 8 个以及许多旁支发现已完全修复。如果你落后了几个版本也不必担心，大多数修复其实已包含在 1.3 版本中。

在尚未修复的 4 个发现中，3 个与限流或内部 DoS 顾虑相关。随着 Backstage 威胁模型（详见下文）的引入，Backstage 的定位是：这不在 Backstage 的安全顾虑范围之内。相反，我们信任 Backstage 的内部用户不会刻意破坏服务的可用性。这并不是说我们永远不会处理这些问题，而是说随着我们把近期精力放在以其他方式改进产品上，它们被推后为潜在的未来改进项。

最后一项待处理发现是补全我们的 service-to-service 认证系统的能力。审计在这一领域指出了我们早期实现中的若干缺失环节。此后我们通过引入 token 过期机制弥补了这一缺口，并会随着后端系统的演进（[backend system 的演进](https://github.com/backstage/backstage/issues/11611)）继续推进，以支持更复杂、更加固的部署形态。

另一个重要发现是：由于大多数认证提供方默认启用登录，存在造成混淆和用户被冒充的可能性。这一发现强化了我们把登录改为「默认对所有认证提供方关闭」的决定，该决定是 [1.1 版本](https://backstage.io/docs/releases/v1.1.0)的一部分。

也许这次审计最重要的成果是，它帮助我们聚焦于持续改进 Backstage 的安全性。它为我们在实现和文档两方面指明了后续的优先领域。其中一个被指出的具体领域，是关于 Backstage 部署安全模型的文档。此前已有若干举措在文档中强调这一点，但仍然不够清晰。我们缺少的是一份完全专注于详述 Backstage 安全顾虑的文档。这就是为什么除了发布安全审计报告，我们还同时推出了 [Backstage 威胁模型](https://backstage.io/docs/overview/threat-model)。

> 💡 **译注**：把「限流 / 内部 DoS」移出安全边界，是这个公告里最需要留意的判断，而不是一条免责话术。理由是威胁模型先界定了信任边界：Backstage 假定能登录进来的都是内部受信用户，那么「内部用户狂发请求把服务打挂」就属于运维事故而非安全漏洞——加固手段是资源配额和限流，不是打补丁。反过来说，一旦你的部署把 Backstage 暴露给了不受信用户、或把匿名访问打开了，这条假设不再成立，那三个「范围外」的发现就要按真实风险重新评估。

## 认识 Backstage 威胁模型

现有的 Backstage 文档里，安全顾虑交织在正文各处，但要把它们全部找出来，你得花大量时间阅读。此前我们缺少一处「一站式」入口，供对 Backstage 安全模型和顾虑感兴趣的读者查阅。因此我们很高兴推出 [Backstage 威胁模型](https://backstage.io/docs/overview/threat-model)，它填补了这一空白。威胁模型为运维者、开发者和安全研究者列出了关键的安全考量。它是一份活文档，会随 Backstage 项目一同演进与扩充。

威胁模型文档涵盖典型 Backstage 部署中涉及的信任模型与角色、落在 Backstage 集成方身上的责任，以及所有 Backstage 项目共通的配置顾虑。除这三个主题之外，它还深入介绍了一些核心特性。`auth`、`catalog`、`scaffolder`、`techdocs` 四个插件各自单独成节，说明其特有的安全顾虑。

考虑到你可能时间有限，我们想指出几个关键部分。请务必熟悉集成方在保护 Backstage 安装免受未授权访问方面的责任。如果你把组织数据摄入到 catalog 中并用它来登录用户，还需要看看认证和 catalog 两节的前半部分。

## 链接与参考

- [Backstage Threat Model](https://backstage.io/docs/overview/threat-model)
- [Backstage Security Policy](https://github.com/backstage/backstage/blob/master/SECURITY.md)

代表 Backstage 维护者与社区：感谢 CNCF、OSTIF 和 X41 D-Sec 提供改进项目的机会。

## 总结

- **先看版本，再看结论**：12 个主发现已有 8 个修复，其中多数落在 1.3；只要你的版本不低于 1.3，绝大多数问题已经不在了，升级到 1.5 则补齐剩余部分。
- **「范围外」不等于「无风险」**：那 3 项限流 / DoS 发现被排除，前提是 Backstage 只对受信内部用户开放；一旦对外暴露或开匿名访问，这个前提失效，得自己用配额、限流和网络策略顶上。
- **默认关闭登录是被审计验证过的正确选择**：多个认证提供方默认开启会带来冒充风险，1.1 起改为默认关闭，部署时不要为了省事关掉这个默认值。
- **最该读的是集成方责任那一节**：威胁模型把「保护安装免受未授权访问」明确归给部署方，这是 Backstage 与多数 SaaS 产品在责任划分上最大的区别。
- **遗留的 service-to-service 认证要盯着**：token 过期只是补了一个洞，复杂部署形态下的完整方案仍依赖 backend system 的演进。
