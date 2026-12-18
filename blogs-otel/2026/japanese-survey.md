# OpenTelemetry 日本社区调查

> 原文标题：OpenTelemetry Japanese Community Survey
> 原文链接：<https://opentelemetry.io/blog/2026/japanese-survey/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 日本社区调研报告展示了日本技术社区对 OTel 的采用现状和参与模式
- 调研通过 CNCF 社区渠道和日本社交平台（X、Qiita、Zenn）分发，目标受众为开发、SRE、DevOps、平台工程等角色的从业者
- 语言生态方面，Go 团队表现出最强的采用承诺，从评估阶段的 39% 跃升至生产环境的 76%，是所有语言中增幅最大的
- 社区满意度较高，NPS 得分为 +49，但 27.37% 的被动用户代表转化机会

## 导读

本报告呈现 OpenTelemetry 日本社区调查的发现，旨在了解日本开发者与工程师中 OTel 的认知、采纳与社区参与现状。调查面向开发、SRE、DevOps 和平台工程等角色的从业者，通过 CNCF 社区渠道与 X（前 Twitter）、[Qiita](https://qiita.com/)、Zenn 等日本社交平台分发。目标是制定数据驱动的策略，在日本技术生态中有意义地提升 OTel 使用与参与度。（全文分 5 个小节展开。）

---

## 关键结论

- 在 OTel 采纳方面，本次调查触达了成熟受众：61.47% 已在生产环境运行，另有 25.69% 在评估中——合计近 87% 的受访者。
- traces 以 93% 主导信号采集，与全球 OTel 调查中通常由 metrics 领先的情况相反。
- 社区满意度高，NPS 为 +49，但仍有 27.37% 处于被动——这是通过更好文档与社区参与可转化的机会。
- Go 团队表现出最强的采纳意愿，从评估阶段的 39% 跃升至生产阶段的 76%——所有语言中增幅最大。
- 86% 的受访者参加技术会议，但只有 25% 参加了 KubeCon Japan 2025，对未来各届意味着巨大未触达空间。
- Twitter/X 是第二大信息渠道（83%），但 OpenTelemetry 在那里没有账号，在本地流行社交平台 Zenn 和 Qiita 上也无存在。若想触达日本受众，我们应考虑解决这一问题。

## 人群分布与背景

受访者高度偏向 **开发团队**（44.95%），SRE 为第二大群体（22.94%）。DevOps、平台工程与销售工程构成中段，运维与专职可观测性角色合计不足 7%。地理上，调查高度集中在 **关东地区**（76.15%，含东京），近畿（大阪/京都地区）以 12.84% 远居第二。考虑到东京在日本科技业的主导地位这并不意外，但需承认结果可能未能充分代表这些都市圈之外的更广日本开发者群体。

在公司规模上，调查偏向较大组织：44.04% 来自中大型公司（100–999 人），35.78% 来自 1000 人以上企业。小公司（1–49 人）仅占 14.68%。这与大型组织通常有更成熟可观测性实践、有资源评估和采纳 OTel 等工具相关。

![image1](<https://opentelemetry.io/blog/2026/japanese-survey/team-type.png) ![image2](<https://opentelemetry.io/blog/2026/japanese-survey/region.png) ![image3](<https://opentelemetry.io/blog/2026/japanese-survey/company-size.png)
![image4](<https://opentelemetry.io/blog/2026/japanese-survey/vendor.png)

## OpenTelemetry 采纳

### OTel 采纳成熟度

采纳情况整体积极。绝大多数（61.47%）已在生产运行 OTel，25.69% 仍在测试或评估。仅 12.84% 听说过但未用过。"生产运行"与"评估中"合计近 87%，表明本次调查触达的已是较投入的受众，这通过社区渠道分发时较典型。

![image5](<https://opentelemetry.io/blog/2026/japanese-survey/otel-adoption.png)

### 采集的遥测信号

**traces** 以 93% 居首，其后是 metrics（71%）、logs（60%），profiles 以 13% 大幅落后。这与 OTel 社区内此前由 metrics 领先的调查相反。

![image6](<https://opentelemetry.io/blog/2026/japanese-survey/telemetry-signals.png)

### Collector 发行版选择

在 Collector 选择中，**Contrib Collector** 最受欢迎（59%），反映对其更广插件生态的需求。Core Collector 与 OCB（OpenTelemetry Collector Builder）各占 27%。OCB 数据值得注意，27% 的用户在构建自定义发行版，表明社区中有相当部分有高级、生产级需求。值得注意的是，中大型公司（100–999 人）占所有 Contrib Collector 用户的一半——相比其在 Core（23%）和 OCB（32%）中的占比明显偏高。这可能反映这些组织复杂到需要 Contrib 的广泛集成库，但尚未达到构建和维护完全自定义 OCB 发行版的规模或平台工程能力。

![image7](<https://opentelemetry.io/blog/2026/japanese-survey/collector-distribution.png)
![image8](<https://opentelemetry.io/blog/2026/japanese-survey/collector-distribution-table.png)

### 编程语言

Java 居首（61%），紧随其后是 Go（57%）和 JavaScript/TypeScript（50%）。Python 为 33%。有意思的是，OTel 采纳与编程语言对比显示，在 28 个评估和 67 个运行 OTel 的受访者中，分别有 39% 和 76% 在用 Go。而 Java 受访者中 71% 在评估 OTel、69% 在生产运行。这表明 Go 团队一旦采纳 OTel 就格外投入。

![image9](<https://opentelemetry.io/blog/2026/japanese-survey/programming-lang.png) ![image10](<https://opentelemetry.io/blog/2026/japanese-survey/otel-adoption-programming-lang.png)

### 净推荐值（NPS）

约 +49 的 NPS（61.05% 推荐者减去 11.58% 贬损者）对开源项目而言是积极结果。超过 6 成受访者是热情倡导者。不过仍有超过四分之一处于被动，是通过更好文档、社区活动和成功案例转化他们的机会。

> 💡 **译注**：NPS 只问一个问题——「你有多大可能把它推荐给同事」，再用推荐者占比减去贬损者占比；单一问题让它天然跨群体可比，这也是它常被拿来做横向对照的原因。但它衡量的是口碑意愿而非使用深度，对开源项目还会混入社区归属感，所以 +49 更应读作「愿意替项目说话的人明显多于不满者」，不能直接换算成留存率或续用率。

![image11](<https://opentelemetry.io/blog/2026/japanese-survey/nps.png)

## IT 社区与活动

### 活动类型偏好

明确多数（64.22%）偏好 **线上线下活动兼具**，表明混合方式最能服务社区。纯线下偏好为 22.02%，纯线上为 8.26%。仅 5.5% 对两种形式都无偏好。这有力支持举办混合活动，而非只选其一。

![image12](<https://opentelemetry.io/blog/2026/japanese-survey/event-types.png)

### 参加过的活动

通用 IT **会议** 以 86% 主导参与度，反映日本活跃的会议文化。KubeCon + CloudNativeCon Japan 2025、动手工作坊和技术深度分享各吸引 25% 的受访者。社交活动（17%）和入门教程（9%）较低。如果 86% 受访者参加技术会议，而仅约 25% 参加了上一届（首届）KubeCon，那么未来活动还有大量潜在参会者空间，这让我们进一步追问：**未参加 KubeCon 的人中偏好线上活动的比例是多少？** 如下图所示，我们未发现活动选择与缺席 KubeCon 之间有关系。**因此，我们建议未来 KubeCon 活动探索更好地触达日本社区的方式。**

![image12](<https://opentelemetry.io/blog/2026/japanese-survey/events-attended.png) ![image13](<https://opentelemetry.io/blog/2026/japanese-survey/events-table.png)

## 信息来源

**官方文档**（85%）、**Twitter/X**（83%）、**GitHub**（81%）和 **博客**（80%）是四大主导信息渠道——高度集中。日本特有平台 Zenn（62%）与 Qiita（39%）也显著，反映日语技术内容的重要性。YouTube（19%）和 LinkedIn（9%）是本社区使用最少的渠道。鉴于 OpenTelemetry 目前没有 Twitter/X 账号，这给治理委员会提出一个问题：**我们是否开设 Twitter/X 账号以触达日本受众，或探索其他本地平台？**

![image14](<https://opentelemetry.io/blog/2026/japanese-survey/information-sources.png)

## 总结

调查描绘了一个 **成熟且投入** 的社区。多数受访者已在生产使用 OTel，广泛推荐它，并通过会议与在线平台积极参与技术社区。关键机会在于：

- 随时间扩大关东以外的覆盖。
- 聚焦关东地区的当下活动。
- 培育仍在评估的 25%。
- 增长日语文档。
- 为日本社区拓展社交触达。
- 举办兼顾线下与线上群体的混合活动。
