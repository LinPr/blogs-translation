# 我当选 OpenTelemetry 治理委员会成员后的目标

> 原文标题：My goals as a newly elected OpenTelemetry Governance Committee member
> 原文链接：https://grafana.com/blog/my-goals-as-a-newly-elected-opentelemetry-governance-committee-member/
> 发布日期：2021-11-02

---

## 核心要点

- Juraci Paixão Kröhling 于 2021 年 10 月加入 Grafana Labs，几周后即当选 OpenTelemetry 治理委员会（Governance Committee）成员，任期两年。
- OpenTelemetry 每年改选治理委员会的若干席位，该委员会按[治理章程](https://github.com/open-telemetry/community/blob/main/governance-charter.md)整体监督项目。
- 他强调当选是过去几年社区贡献的结果：代码、演讲、博客、答疑；同时也是 Grafana Labs 愿意把正式工时投入 OTel 的结果。
- 两项施政目标：一是让 OTel 的决策兼容更广泛的开源可观测性生态（用户、开发者、项目、厂商）；二是在各 SIG 与项目中新建并强化多元化举措，例如 Outreachy。
- Grafana Labs 对 OTel 的投入早于这次选举：Grafana Tempo 从诞生起就支持 OTLP 作为输入协议，Grafana Agent 内嵌了 OpenTelemetry Collector 的部分能力。

## 导读

这是一篇当选感言兼施政说明，篇幅短，但有两层信息值得读。表层是他个人的两个目标：社区兼容性与多元化。更深一层是一个信号——2021 年 Grafana Labs 开始专门组建 OpenTelemetry 团队，并愿意让工程师用工作时间去做上游治理工作。理解这一点，才能解释后面几年 Grafana 产品线（Tempo、Agent、Alloy、Beyla）为什么持续向 OTLP 靠拢：这不是零散的功能点，而是有组织投入的结果。

---

我 10 月加入 Grafana Labs 担任软件工程师，负责组建一个聚焦 OpenTelemetry 的团队；几周之后，我就被迅速鼓励去竞选 OpenTelemetry 董事会的一个席位。

每年，[OpenTelemetry](https://opentelemetry.io) 社区都会为治理委员会（Governance Committee）董事会的若干席位举行选举，该委员会[从整体上监督这个项目](https://github.com/open-telemetry/community/blob/main/governance-charter.md)。今年选举的[结果](https://github.com/open-telemetry/community/issues/852#issuecomment-953405474)已经公布，我很高兴地分享：我当选了，将在董事会任职。

我感谢投给我的每一票，也很荣幸能与董事会的成员共事。我相信这次选举的结果反映了我过去几年对社区的贡献，包括[代码贡献](https://opentelemetry.devstats.cncf.io/d/9/developer-activity-counts-by-repository-group-table?orgId=1&var-period_name=Last%20year&var-metric=contributions&var-repogroup_name=All&var-country_name=All)、[演讲](https://speakerhub.com/speaker/juraci-paixao-krohling)、博客文章，以及支持用户。

> 💡 **译注**：OpenTelemetry 的治理委员会选举不是「谁代码写得多谁当选」。候选人要提交一份公开的竞选纲领（platform），投票者是社区成员（含各公司代表），选出的席位负责章程、预算、SIG 边界、跨项目协调这类事务性决策。所以这篇文章里「社区」与「多元化」这两条目标，本质上是在回答「我代表谁做决定」，而不是「我要写什么代码」。对厂商员工来说，这条线尤其需要说清楚——席位属于项目，不属于雇主。

这也反映了 Grafana Labs 对投资 OpenTelemetry 的承诺。没有公司的支持，没有把正式工作时间投入到这件事上的自由，我不会成为候选人。

Grafana Labs 对 OpenTelemetry 的兴趣并非新鲜事：自 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=my-goals-as-a-newly-elected-opentelemetry-governance-committee-member&plcmt=in-text) 诞生以来，我们就支持把 OTLP 作为其可能的输入协议；我们的 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=my-goals-as-a-newly-elected-opentelemetry-governance-committee-member&plcmt=in-text) 也内嵌了 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 的部分组件。

作为董事会成员，我的目标与我[提交的竞选纲领](https://github.com/open-telemetry/community/blob/main/elections/2021/governance-committee-candidates.md#Juraci-Paix%C3%A3o-Kr%C3%B6hling)一致：

- **社区**：确保 OpenTelemetry 的决策持续兼容更广泛的开源可观测性生态的利益，包括用户、开发者、项目和厂商。
- **多元化**：在 OpenTelemetry 的各 SIG 与项目中创建新的多元化举措，并强化已有的举措，例如 [Outreachy](https://www.outreachy.org/)。

我期待在接下来的两年里与董事会成员协作！

你有兴趣[加入 Grafana Labs](https://grafana.com/about/careers/?pg=my-goals-as-a-newly-elected-opentelemetry-governance-committee-member&plcmt=in-text) 吗？来和我以及其他 Grafanista 一起做 OpenTelemetry 和可观测性生态的其他部分吧！

---

## 总结

- 这是一篇人事公告，实质内容很少，但两个日期值得记住：2021 年 10 月组建 OTel 团队，同年 11 月拿下治理委员会席位——意味着 Grafana 把上游影响力当成一项要专门投入人力的工作。
- 两条目标分别对应 OTel 当时最现实的两个风险：一是决策被单一厂商或单一信号（traces）绑架，二是贡献者结构过于同质。
- 「Tempo 自始支持 OTLP、Agent 内嵌 Collector 组件」这句是全文信息量最大的技术陈述，它预告了后续几年 Grafana 全线产品向 OTLP 收敛的方向。
- 阅读这类治理类文章时，注意区分「席位属于项目」与「席位属于公司」——候选人在文中主动划了这条线。
