# Backstage 项目进入 CNCF 孵化器

> 原文标题：Backstage project joins the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2022/03/15/backstage-project-joins-the-cncf-incubator/
> 发布日期：2022-03-15

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Backstage 从 Sandbox 晋级为 CNCF 孵化项目。
- Backstage 2016 年在 Spotify 内部诞生，2020 年 3 月开源，2020 年 9 月进入 CNCF Sandbox，18 个月后晋级孵化。
- 已有 100 家公开列名的采用企业，覆盖美国航空、Expedia Group、Netflix、Zalando 等，行业横跨零售、游戏、金融、制造与政府。
- 社区规模：500+ 贡献者、20k+ commits、9k+ PR 与 issue、15k+ GitHub stars、60+ 开源插件。
- 晋级前团队集中做了核心组件的更新、精简、文档化、弃用与稳定化，为 Core Framework 1.0 发布铺路。
- 定位是「开发者门户」：把组织的工具、服务、应用、数据与文档收进同一个 UI，直接对准 SaaS 泛滥与「一切上云」带来的开发者体验碎片化。

## 导读

这是一条项目晋级公告：CNCF TOC 投票接受 Backstage 成为孵化项目。公告里真正有信息量的不是「恭喜」二字，而是它给出的项目状态快照——诞生的原因（Spotify 扩张期的新人上手难题）、进入 Sandbox 一年半里补齐了什么（核心组件稳定化、为 1.0 做准备）、以及采用面有多宽（100 家公开列名企业、60+ 插件、500+ 贡献者）。读完你能判断一件事：开发者门户这个品类在 2022 年已经从「Spotify 的一个内部工具」变成了云原生基础设施里的标准一层。

---

CNCF [技术监督委员会](https://github.com/cncf/toc)（TOC）已投票接受 Backstage 成为 CNCF 孵化项目。

[Backstage](https://backstage.io/) 是一个用于构建开发者门户的开放平台，由全球社区共同维护。它把组织内的工具、服务、应用、数据和文档统一到一个一致的用户界面里，让开发者可以轻松地创建、管理、探索软件。

Backstage 于 2016 年在 Spotify 诞生，当时公司增长极快，新工程师的上手（onboarding）成了一个难题。这个项目后来成了 Spotify 遏制软件混乱、让工程师更快更高效工作的关键工具。2020 年 3 月，Spotify 将 Backstage 开源，把这段经验分享给更广泛的社区。

> 💡 **译注**：CNCF 的成熟度分三级——Sandbox（沙箱，看想法值不值得投入）、Incubating（孵化，看社区与治理是否站得住）、Graduated（毕业，看生产采用规模）。晋级孵化不是发奖，而是一次尽调：TOC 要确认项目有中立的治理、真实的贡献者结构和可用的发布流程，而不只是「代码开源了」。对使用者来说，孵化级别是「可以试着上生产」的信号。

"软件栈每天都在变得更大、更复杂——Backstage 就是为解决 SaaS 泛滥和「一切上云」这类让开发者体验变复杂的问题而生的，"CNCF TOC 成员、该项目 sponsor Erin Boyd 说。"改善开发者体验正变得越来越重要，我们很高兴看到 Backstage 社区迈出这一步，也期待生态之间有更多协作。"

自 2020 年 9 月进入 CNCF Sandbox 以来，项目在核心组件与功能、插件、贡献者、采用者和社区活动等方面都有增长。团队花了时间对核心组件做更新、精炼、文档化、弃用和稳定化，为即将到来的 Core Framework 1.0 发布做准备，涉及 Software Catalog、Software Templates、TechDocs 和 API Reference。

今天，Backstage 已被 [100 家公开列名的采用企业](https://github.com/backstage/backstage/blob/master/ADOPTERS.md)使用，包括 American Airlines、Expedia Group、HelloFresh、Netflix、Peloton、Roku、Splunk、Wayfair、Zalando 等。采用范围跨越各类公司与行业，涵盖零售、游戏、金融服务、制造业和政府。它还有一个活跃的开源社区，500 多名开发者提交 PR、添加新功能、构建插件。

"看到来自截然不同行业的组织把 Backstage 当作自己的开发平台、并一起把开发者体验做得更好，这非常了不起，"Spotify 高级站点可靠性工程师 Johan Haals 说。"过去一年我们的社区增长巨大，我很期待社区为提高项目迭代速度所做的努力。"

**核心组件：**

- **Backstage Software Catalog**：管理你的全部软件（微服务、库、数据管道、网站、ML 模型等）
- **Backstage Software Templates**：快速拉起新项目，并用组织的最佳实践统一工具链
- **Backstage TechDocs**：以「文档即代码」的方式，让技术文档的创建、维护、查找和使用都变简单
- **Backstage Plugins**：通过不断增长的开源工具生态扩展可定制性与功能，这些工具可以轻松接入你的 Backstage 体验

**重要里程碑：**

- [插件市场](https://backstage.io/plugins)里有 60+ 开源插件，包括官方插件（Snyk、FireHydrant）、呼声很高的插件（PagerDuty、Prometheus），以及基于新想法与新功能的插件（XCMetrics、[Tech Insights](https://github.com/backstage/backstage/issues/7576)）
- [100+ 家公开列名的采用者](https://github.com/backstage/backstage/blob/master/ADOPTERS.md)
- 2k+ forks
- 20k+ commits
- 500+ 贡献者
- 9k+ PR 与 issue
- GitHub 上 15k+ stars
- 4k+ Discord 成员

"随着云原生开发的兴起，对服务做编目和索引的能力成了改善开发者体验、提升效率的必要条件，"CNCF CTO Chris Aniszczyk 说。"像 Backstage 这样的开发者门户，建立在「面向云原生部署的服务目录」这一理念之上，并提供了通过各类插件扩展门户的能力。随着项目插件生态的成长，我们预期全球的平台工程团队会加速采用。"

Backstage 演进得很快，这既得益于核心维护者在打磨平台成熟度，也得益于整个贡献者社区通过插件生态不断提供增强、缺陷修复和新功能。团队承诺保持[公开路线图](https://backstage.io/docs/overview/roadmap)及时更新，帮助社区理解该在哪里、以何种方式贡献，并计划开始协调特别兴趣小组（SIG）来推动社区贡献。

作为 CNCF 托管的项目，Backstage 归属于一个与其技术利益一致的中立基金会，同时也属于更大的 Linux Foundation——后者提供治理、市场支持和社区外联。与 Backstage 同为孵化阶段的技术还有 Argo、Buildpacks、CloudEvents、CNI、Contour、Cortex、CRI-O、Dragonfly、emissary-ingress、Falco、Flux、gRPC、in-toto、KEDA、Knative、KubeEdge、NATS、Notary、OpenTelemetry、Operator Framework、Rook、SPIFFE、SPIRE 和 Thanos。关于各成熟度级别的具体要求，请访问 [CNCF 毕业标准](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

想进一步了解 Backstage：

- 看[项目站点](http://backstage.io)和 [GitHub 仓库](https://github.com/backstage)
- [读文档](https://backstage.io/docs/overview/what-is-backstage)
- [看 demo](https://www.youtube.com/playlist?list=PLf1KFlSkDLIBtMGwRDfaVlKMqTMrjD2yO)
- 在 [GitHub](https://github.com/backstage/community) 与 [Discord](https://discord.com/invite/MUpMjP2) 加入社区
- 订阅 newsletter
- 收听 [NerdOut@Spotify 播客](https://open.spotify.com/show/5eXZwvvxt3K2dxha3BSaAe?si=60c2079d81394c83)里的 Backstage 专题

---

## 总结

- **晋级的实质是治理与流程被认可。** 公告里最实在的一句是「对核心组件做更新、精炼、文档化、弃用和稳定化」——孵化评审看的正是这种工程纪律，而不是 star 数。
- **18 个月的路径值得记：** 2020 年 3 月开源 → 2020 年 9 月进 Sandbox → 2022 年 3 月进孵化。Sandbox 阶段的主要工作是让项目「像项目」，而不是加功能。
- **开发者门户这个品类已经成型。** 100 家公开采用者横跨航空、流媒体、零售、金融与政府，说明「服务目录 + 统一 UI + 插件生态」是可复用的组织级解法，不是某家公司的特例。
- **插件生态既是增长引擎也是治理负担。** 60+ 插件、500+ 贡献者是优势，但也意味着 API 稳定性压力；公告提到 1.0 前集中稳定核心组件，正是对这种压力的回应。
- **适用边界：** 采用者名单里的 100 家是「公开列名」，不等于全部用户；15k stars 之类指标是 2022 年 3 月的快照，不构成当前的选型依据。
