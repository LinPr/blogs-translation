# Banco Itaú 如何在本地与 AWS 上追踪每天 15 亿条指标：Grafana 与可观测性实践

> 原文标题：How Banco Itaú tracks 1.5B daily metrics on-prem and in AWS with Grafana and observability
> 原文链接：https://grafana.com/blog/how-banco-ita-tracks-1-5b-daily-metrics-on-prem-and-in-aws-with-grafana-and-observability/
> 发布日期：2022-11-29

---

## 核心要点

- Banco Itaú 是拉美最大银行，技术团队约 **16,000 人**、分属 **1,840 个跨职能团队**（其中 15,000 名工程师），基础设施横跨约 **2,000 个 AWS 账号**与近 **13,000 台本地主机**。
- 每天通过 Prometheus 摄入超过 **15 亿条指标样本**，指标存储用 Thanos + Prometheus，可视化用 Grafana；日志走 Splunk、链路走 Jaeger、APM 走 AppDynamics。
- 只有 **50 人的运维团队**无法靠工单支撑全公司，因此他们把可观测性做成**平台即服务**：文档库 + 类 Stack Overflow 的问答站 + 500 多个 Grafana 组织、约 4,500 个面板，任何人可看可分享，编辑权限受限。
- 银行为支持客户数字化，计划在年底前把**一半本地基础设施**迁到 AWS（含从遗留大型机迁移），并用 Grafana 监控云端数字渠道。
- 迁移早期一次 AWS 子版本发布影响了他们的数字渠道，于是双方共建 **Grafana 交通灯面板**，对 Auto Scaling、Elastic Load Balancing、AWS Global Accelerator 做红/黄/绿总览，非绿时下钻或由 Alertmanager 直接告警。
- 下一步：落地 SLI/SLO、在 Grafana 上建统一「单一面板」减少工具切换，日志评估引入 Loki，指标侧评估用 Mimir 补 Thanos 的短板。

## 导读

这是一篇典型的「规模化可观测性」用户案例，值得读的不是它用了哪些工具，而是它为什么要把可观测性做成自助服务：当一家银行有 1,840 个团队、每天 15 亿条样本时，集中式 SRE 团队必然成为瓶颈，架构选择（Thanos 联邦、多 Grafana 组织）只是手段，组织设计才是主线。文章还记录了一个少见的跨公司协作场景——银行与 AWS 共用一套交通灯面板，把「云厂商的变更」变成了可被观测、可被告警的信号。读完你会拿到一套可迁移的判断：什么情况下该建平台团队、文档与问答站该怎么长出来、SLI/SLO 该放在哪一步做。

---

巴西的 Banco Itaú 是拉丁美洲最大的银行，因此当性能或可用性问题影响到它的应用时，引发的连锁反应可能是巨大的。

「这会影响巴西整个经济，也可能损害其他银行的业务。」Banco Itaú 的 SRE 经理 Ana Paula Genari Martin 在她[最近的 ObservabilityCON 演讲](https://grafana.com/go/observabilitycon/2022/how-banco-itau-solves-infrastructure-puzzles-with-1-billion-metrics-using-grafana/?pg=blog&plcmt=body-txt)中说。

考虑到其数字业务的规模，让这些应用持续运行绝非易事。Banco Itaú 约有 16,000 名技术人员，分布在 1,840 个跨职能团队中，其中包括 15,000 名在多种技术栈上工作的工程师。他们每天从本地数据中心和 AWS 摄入 15 亿条指标。

当然，没有哪个技术栈或团队是完美的。事故总会发生，SRE、运维团队和应用团队必须快速响应。或者用 Martin 的玩笑话说：「故障总会发生。正因如此，我才有一份工作要做。」没有任何单一团队能独自管理所有这些风险，这就是 Banco Itaú 构建了以服务形式交付的可观测性平台的原因——它让整个业务组织都有能力更快地响应问题。

「我和我的团队的目标，是让那些直接交付价值或面向客户的团队，具备韧性并在危机中做到卓越。」Martin 说。

## 如何用 Grafana 拼出 15 亿块拼图

Banco Itaú 在这个领域一直是先行者，它是巴西第一家建网站、做线上业务的银行。「我们相信技术是让我们保持客户满意、赢得客户喜爱、并维持这段关系的关键。」Martin 说。

这种前瞻性思维转化为庞大的基础设施足迹，也产生了海量数据。他们拥有约 2,000 个 AWS 账号，以及近 13,000 台本地主机，每天通过 Prometheus 摄入超过 15 亿条指标样本。

为了照看所有这些资源，他们用 Thanos、Prometheus 和 Grafana 处理指标；用 Splunk 处理日志；用 Jaeger 处理链路追踪；用 AppDynamics 做应用性能监控。他们还会在生产环境引入混沌工程，以更好地防范未来的问题。

尽管 Banco Itaú 有一支 50 人的团队负责运维，但这仍不足以应对如此庞大组织可能涌来的工单洪水。这也是他们构建「可观测性平台即服务」的原因——让每个人都能拿到这些信息。

「对我们来说，让人们把这个平台当服务来用非常重要，因为如果大家每次想建个面板、改个告警都要开工单，我们根本应付不过来。」Martin 说。

为了支撑这段旅程，他们建了一个庞大的文档库，让用户有能力自己完成这些任务。此外还有一个类似 Stack Overflow 的问答站点，用户可以提交问题，由 Martin 团队里的工程师审阅回答。如果某个问题反复出现，解决方案随后会被补进文档。

如今，他们拥有 500 多个 [Grafana 组织](https://grafana.com/docs/grafana/latest/administration/organization-management/?pg=blog&plcmt=body-txt)和约 4,500 个面板，用来可视化数据、改善可观测性。谁可以编辑这些面板是有限制的，但公司内任何人都可以查看或分享它们，以获得更好的洞察。

「我们用 Grafana 来理解正在发生什么、把它解释清楚，并在事故期间做出反应。」Martin 说。

下图是这个平台的组织形态：一个自助入口，扇出到四类信号后端。

![平台即服务：约 50 人 SRE 团队维护入口，全公司 1,840 个团队自助使用；指标、日志、链路、APM 各有一套后端，尚未收敛到单一后端。](/images/posts/grafana/1062-how-banco-ita-tracks-1-5b-daily-metrics-on-prem-and-in-aws-with-grafana-and-observability/01-platform-fanout.svg)

## 管理迁往 AWS 的过程，以及接下来做什么

在 Banco Itaú 拥抱 AWS 的进程中，Grafana 是关键一环。该银行计划在年底前把一半的本地基础设施迁到云上，包括从遗留大型机迁移出去，以更好地服务不断变化的客户需求。他们正用 Grafana 监控托管在云端的数字渠道。

「我们的客户正在[走向]数字化，」Martin 说，「没人再去实体网点，大家都用智能手机或在网上办业务，所以性能好不好非常重要。」

在迁移早期，曾有一次 AWS 内部子版本发布影响了他们的数字业务，于是这两个巨头建立起一套机制，以避免未来再出现这类事故。他们在 Grafana 里搭了交通灯面板，对关键基础设施组件的性能做高层总览，包括 AWS Auto Scaling、Elastic Load Balancing 和 AWS Global Accelerator。

「如果 AWS 对这些组件中的任何一个做了变更，他们可以来看这个面板，甚至收到[来自 Alertmanager 的]告警……这样一旦他们的改动影响到 Banco Itaú，他们就能被提醒。」Martin 说，「我们这样协作，是为了在出问题、或者彼此业务互相干扰时能非常快地响应。」

如果某一盏灯不是绿色，用户可以点击它获取更多细节。例如对 Application Load Balancer，他们可以点进 Grafana 中对应的交通灯图标，看到更多细节，更好地理解自己环境内部的行为。

下图是这个交通灯机制从变更到响应的闭环：

![AWS 交通灯面板：云厂商的一次变更先把灯打红，人可以从灯下钻，也可以让 Alertmanager 直接通知双方团队，形成跨公司的事故响应闭环。](/images/posts/grafana/1062-how-banco-ita-tracks-1-5b-daily-metrics-on-prem-and-in-aws-with-grafana-and-observability/02-aws-traffic-light.svg)

他们还在向技术栈上游走，监控托管在 AWS 上的应用和业务指标，确保客户能够按预期走完旅程。对那些在可观测性旅程上走得更远的团队，他们可以把自身对用户行为的理解与 Grafana 的信号结合起来，更容易识别潜在的客户问题。

展望未来，Banco Itaú 希望采用 SLI 和 SLO，以遵循 SRE 最佳实践。他们还计划在 Grafana 上构建统一的「单一面板」（single pane of glass），让团队不必在日志、指标、链路追踪和事故响应等工具之间来回切换。

作为这些整合努力的一部分，他们也在为日志探索混合方案，有可能把 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 加进来。而在指标侧，虽然他们高度依赖 Thanos，但 Martin 表示它确实存在一些挑战，因此他们正考虑用 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 来补足 Prometheus 的存储需求。

> 💡 **译注**：为什么一家银行会同时用 Thanos 和 Mimir？Thanos 与 Mimir 解决的是同一个问题的两个阶段——当 Prometheus 单机无法容纳全量历史指标时，Thanos 的路线是「保留 Prometheus 本地 TSDB，再通过 sidecar 把块上传到对象存储、由 Querier 做全局查询」，改动小、但查询路径长、运维组件多；Mimir 的路线是把写路径整个接管（distributor → ingester → 对象存储），原生支持多租户与水平扩展，代价是采集端要改成 `remote_write`。文中「Thanos 有挑战、考虑 Mimir 补足」正是这种演进：不是替换掉 Prometheus 生态，而是换掉存储与查询这一层。同理，日志侧从 Splunk 转向「混合方案 + Loki」也不是为了功能，而是为了按标签索引的低成本与和指标共用的标签体系。

*[点播观看 Banco Itaú 的完整演讲](https://grafana.com/go/observabilitycon/2022/how-banco-itau-solves-infrastructure-puzzles-with-1-billion-metrics-using-grafana/?pg=blog&plcmt=body-txt)* *，了解更多他们如何在大规模下管理站点可靠性与性能。还有更多* *[ObservabilityCON 内容](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt)* *可以探索，包括 Grafana Labs 最新开源项目的动态，以及由 JPMorgan Chase、Wells Fargo、Adobe 等公司专家带来的分享！*

---

## 总结

- **组织规模先于工具选择**：1,840 个团队、每天 15 亿样本，意味着集中式 SRE 一定成为瓶颈；把可观测性做成自助服务（文档 + 问答站 + 受控的面板编辑权限）才是这套体系能跑起来的原因。
- **平台团队的成功指标是「工单减少」**：Martin 明确说不能靠工单支撑全公司的看板与告警需求，因此文档库和类 Stack Overflow 的问答站是产品的一部分，而不是附带品。
- **多 Grafana 组织是隔离手段，不是目标**：500 多个组织对应公司内的组织边界，配合「任何人可看可分享、编辑受限」的权限模型，才在大规模下既开放又不失控。
- **跨公司协作可以把外部依赖变成内部信号**：交通灯面板把 AWS 的变更纳入自己的可观测性闭环，红/黄/绿三态 + 下钻 + Alertmanager 通知，成本远低于事后排查。
- **下一步是收敛，而不是继续堆工具**：SLI/SLO、single pane of glass、日志混合方案（Loki）、指标存储补强（Mimir）——方向都是减少工具切换与存储成本。
