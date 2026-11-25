# KubeCon + CloudNativeCon Europe 2025 同期活动深度解读：BackstageCon Europe

> 原文标题：KubeCon + CloudNativeCon Europe 2025 co-located event deep dive: BackstageCon Europe
> 原文链接：https://www.cncf.io/blog/2025/02/21/kubecon-cloudnativecon-europe-2025-co-located-event-deep-dive-backstagecon-europe/
> 发布日期：2025-02-21

---

## 核心要点

- BackstageCon Europe 于 **2025 年 4 月 1 日**在伦敦举办，与 KubeCon + CloudNativeCon Europe 2025 同期同地，采用**单 track** 议程，联席会议主席为 Blair Fraser、Bryan Landes、Balaji Sivasubramanian。
- BackstageCon 自 **2022 年**在芝加哥的 KubeCon + CloudNativeCon North America 首次亮相，到 2025 年已是第四届；2024 年 Backstage 按**终端用户提交数**计是排名第一的 CNCF 项目。
- 今年的三条主线：用 Backstage **降本**、针对不同用例**优化 Backstage**、以及由 Philips 主持、H&M / IKEA / Volvo Cars 参与的采用者圆桌。
- 议程覆盖从「解锁 Backstage 的潜力」开场主题、赞助商 keynote，到可观测性插桩、monorepo 推进、安全与事件监控、Argo Workflows 集成、升级策略、合规流程精简。
- 参会无需预备功课，但主办方建议先读一遍 Backstage 的最新 [release change](https://github.com/backstage/backstage/releases)；议程对全技能水平开放，平台工程与开发者门户相关角色收益最大。

## 导读

这是 KubeCon 同期活动系列里的一篇「参会指南」，对象是 BackstageCon——围绕 CNCF 开发者门户项目 Backstage 的单日单 track 会议。文章没有讲技术细节，价值在于给出三样东西：定位（面向平台工程与开发者门户，而非通用 Kubernetes 用户）、今年的差异化（降本、分场景优化、四家大厂采用者圆桌）、以及一天的节奏（上午主题 + 赞助商 keynote + 圆桌，下午贡献者与采用者分享）。文中一个容易被忽略的数据是「2024 年 Backstage 按终端用户提交数计是 CNCF 第一」，这解释了为什么一个「门户」项目能单独撑起一场大会：它的代码贡献主要来自使用它的企业，而不是一家厂商。

---

**联席主席：** **Blair Fraser、Bryan Landes、Balaji Sivasubramanian**

**2025 年 4 月 1 日**

**伦敦**

我们希望 [BackstageCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/backstagecon/) 的参会者离场时，对 Backstage 的最新趋势与用例有更深的理解。去年，按终端用户提交数计算，Backstage 是排名第一的 CNCF 项目。我们想从这个成绩起跳，把 Backstage 社区聚到一起，分享成功案例、使用场景以及 Backstage 项目的未来。BackstageCon 从 2022 年起步，首秀在芝加哥的 KubeCon + CloudNativeCon North America。

**谁会从这个活动里获益最多？**

BackstageCon 的议程适合所有技能水平，但我们认为，任何从事平台工程、开发者门户工作，或对提升开发者生产力感兴趣的人，都会从这个活动里收获最大。对 Backstage 的早期采用者来说，这是一个向有经验的用户和贡献者学习的绝佳机会。而资深的 Backstage 用户则能了解 Backstage 的未来走向，并把这场活动当作与其他采用者建立联系的良机。

> 💡 **译注**：「按终端用户提交数（end user commits）排名第一」这个说法值得展开。CNCF 衡量项目活跃度时会把贡献者分成厂商（vendor）与终端用户（end user）两类：前者是卖相关产品的公司，后者是纯粹的使用方。Backstage 的特殊之处在于它的主要贡献来自 Spotify 之外的大量企业采用者——这意味着项目路线图更多由「自己要用」的需求驱动，而不是厂商的商业诉求。对评估技术选型的人来说，这比 star 数更能说明项目是否会长期活下去。

**今年有什么新东西？**

今年覆盖的新话题很多！你会看到的一条大主题是：利用 Backstage 实现成本节省、针对不同用例优化 Backstage，以及由 Philips 主持、H&M、IKEA 和 Volvo Cars 代表参与的采用者圆桌。

**这一天会是什么样？**

活动将在主会场以主席的欢迎致辞开场。我们采用单 track 议程，第一场是「解锁 Backstage 的潜力」。接着是赞助商带来的 keynote，然后进入一系列精彩议题，从在 Backstage 上做可观测性插桩，到推动 monorepo 的采用。在午餐休息之前，我们会与来自 Philips、H&M、IKEA 和 Volvo Cars 的 Backstage 采用者进行一场圆桌讨论。

下午的议程包括由贡献者和采用者主导的分享，主题涵盖安全与事件监控、Argo Workflows 与 Backstage 的结合、升级策略，以及某家采用者如何成功地精简了合规流程。下午的收尾是程序委员会联席主席的几句致辞，之后大家就可以去享受伦敦的夜生活了。

**我需要先做功课吗？**

不需要任何准备工作，但参会者如果先了解一下最新的 [Backstage release change](https://github.com/backstage/backstage/releases)，并浏览以下资源，会更有收获：

- [Banishing the Sprawl, Why our engineering team needs an internal developer portal](https://tfir.io/banishing-the-sprawl-why-your-engineering-team-needs-an-internal-developer-portal/)
- [Backstage Wrapped 2024](https://tfir.io/banishing-the-sprawl-why-your-engineering-team-needs-an-internal-developer-portal/)
- [Backstage in Salt Lake City](https://backstage.io/blog/2024/12/09/kubecon-slc-24)

*本文由 Blair Fraser 提交，他特别提到：虽然团队一直期待与开源同好相见交流，但他们尤其期待在 Canary Wharf 享用[下午茶](https://www.afternoontea.co.uk/uk/london/canary-wharf/sunborn-yacht-hotel-london/)。*

## 总结

- **定位明确**：BackstageCon 是围绕「内部开发者门户（IDP）」的单 track 单日会，目标人群是平台工程、开发者门户与开发者生产力方向的人，而不是通用 Kubernetes 运维。
- **今年的三个新看点**：用 Backstage 降本、按用例分场景优化、以及 Philips + H&M + IKEA + Volvo Cars 的采用者圆桌——后者是全场信息密度最高的部分，因为它是同行讲真实落地而非厂商讲愿景。
- **议程有清晰的「上手 → 深化」梯度**：开场讲潜力，中段讲可观测性、monorepo、安全与事件监控、Argo Workflows 集成，收尾落到升级策略与合规，恰好覆盖一个门户从落地到长期维护的完整周期。
- **「终端用户提交数第一」是本文最硬的信息**：它说明 Backstage 的演进由采用方主导，这对担心「门户项目被单一厂商绑架」的团队是一个正面信号。
- **参会成本很低**：无预备要求，唯一建议是先扫一遍 release notes，避免在会上听到自己版本里早就变了的 API。

一句话概括：如果你想在一天内看清「企业自建开发者门户」这件事在 2025 年的真实水位，这一天的主会场就是浓缩样本。
