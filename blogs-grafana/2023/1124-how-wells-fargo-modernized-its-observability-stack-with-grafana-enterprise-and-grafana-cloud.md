# Wells Fargo 如何用 Grafana Enterprise 和 Grafana Cloud 实现可观测性技术栈现代化

> 原文标题：How Wells Fargo modernized its observability stack with Grafana Enterprise and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-wells-fargo-modernized-its-observability-stack-with-grafana-enterprise-and-grafana-cloud/
> 发布日期：2023-02-22

---

## 核心要点

- Wells Fargo 此前同时使用多家监控厂商，遗留方案缺乏云原生能力、只能采集少量指标，且大量告警被判定为噪声、冗余或不可操作。
- 团队把 **25,000 多条告警规则**精简掉 15% 以上，再用 Python 脚本把其中 **21,000 条**转成 Alerting as Code 配置迁到 Grafana Cloud。
- 架构落点是 Grafana Agent（Linux/Windows 采集）+ Grafana Mimir（聚合与 Mimir Alertmanager）+ Grafana Enterprise/Cloud（统一可视化）。
- 迁移约 10 个月后，活跃指标消费量从 0 增长到**每分钟 1 亿条指标**，并为应用、运维、SRE 和产品团队建好了开箱即用的 dashboard 库。
- 关键心态是「undo what we had done to ourselves while remaining in control」：在拆除历史包袱的同时不失去对生产环境的控制。

## 导读

2021 年底，美国四大银行之一的 Wells Fargo 启动了一次近乎「反熵」的可观测性改造：不是叠加工具，而是先把多年积累的多厂商、手工运维、海量无效告警收拢到一个开放标准的架构上。这篇 ObservabilityCON 2022 演讲回顾梳理了他们的策略、三个明确目标、Agent + Mimir + Grafana 的落地架构，以及 2.5 万条告警迁移中最难啃的部分。如果你正在做监控系统整合或告警治理，文中的数字和迁移手法值得直接借鉴。

---

随便想一个监控工具——任何一个都行。想到了吗？很好。你想到的那个工具，很可能不久前就在 Wells Fargo 的后台跑着。

「你能叫出名字的，我们大概都有，」Senior Software Engineering Manager Nikhilesh Tekwani 这样形容这家美国金融机构里那张由各种可观测性方案织成的复杂网络。

在这位负责人于 2021 年底推动美国四大银行之一的可观测性战略现代化时，同时应付多家厂商只是他面对的若干问题之一。Observability Engineering Team 还受困于遗留方案的其他毛病：需要人工维护、数据库彼此割裂，以及大量被判定为不可操作、噪声或冗余的遗留告警。

「我们必须撤掉自己当初给自己造出来的东西，同时还要保持掌控，」Tekwani 说。

在 ObservabilityCON 2022 的演讲[《Wells Fargo 的可观测性转型，由 Grafana Enterprise 和 Grafana Cloud 驱动》](https://grafana.com/go/observabilitycon/2022/wells-fargo-observability-transformation-powered-by-grafana-enterprise-and-grafana-cloud/?pg=blog&plcmt=body-txt)中，Tekwani 详细分享了团队具体是怎么做到的。他讲了这个团队如何用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 和 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 统一可观测性数据、迁移与自动化告警、交付开箱即用的 dashboard，并回顾了过去一年走了多远。

## 构建现代可观测性架构

2021 年底，Tekwani 的团队在既有监控方案上遇到了严重问题。这些遗留方案全都缺乏云就绪能力，只能采集一小部分指标。同时还有大量手工工作占用了开发者宝贵的时间。

「我们的开发者和 SRE 一直在被动响应问题，而没法在一开始就阻止问题发生，」Tekwani 说。

在转型旅程的起点，团队明确了核心策略：利用开源与开放标准，以有竞争力的价格交付一致、可操作、由业务价值驱动的可观测性能力。他们还确定了三个目标：

1. 现代化，以降低故障成本
2. 提升应用程序可用性
3. 通过自动化、减少人工工作来优化工程产能

> 💡 **译注**：第 1 条「降低故障成本」和第 2 条「提升可用性」看似重复，其实指向不同的账。可用性算的是 SLO 与停机时长，故障成本算的是每次故障造成的业务损失与人力投入（排查、复盘、客户补偿）。前者驱动监控覆盖率与告警质量，后者驱动 MTTR 与自动化程度。银行这类机构通常两者都要向业务方交代，所以会拆成两个目标分别度量。

## 落地 Grafana Agent 与 Grafana Mimir

实现 Wells Fargo 可观测性目标的第一步，是定义一套新架构。团队用 [Grafana Agent](https://grafana.com/docs/tempo/latest/configuration/grafana-agent/?pg=blog&plcmt=body-txt) 等工具采集并转换监控数据，然后再通过 Grafana Cloud 完成聚合与可视化。「我们用 Grafana Agent 从 Linux 和 Windows 操作系统平台采集数据，」Tekwani 说。

团队最终选定 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 作为可观测性架构的数据聚合层。「与 Grafana 合作的神奇之处就在这里，」Tekwani 说。[Mimir Alertmanager](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/alertmanager/?pg=blog&plcmt=body-txt) 让他们可以编写告警，这些告警随后被送入 Big Panda 做事件关联。指标再从 Mimir 流入可观测性层，团队在那里用 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt) 可视化数据，并与 ServiceNow 等其他厂商集成来做事故管理。

下图是这一架构的简化视图：

![Wells Fargo 的数据流：Grafana Agent 从 Linux/Windows 采集指标写入 Mimir，Mimir Alertmanager 产出告警送事件关联平台，指标最终在 Grafana Enterprise/Cloud 中统一可视化。](/images/posts/grafana/1124-how-wells-fargo-modernized-its-observability-stack-with-grafana-enterprise-and-grafana-cloud/01-data-flow.svg)

值得注意的是，告警的产生位置（Mimir Alertmanager）与告警的消费位置（Big Panda、ServiceNow）是分开的：Mimir 只负责「判定规则是否成立」，事件关联与工单流转交给专门系统。这样既保留了 Prometheus 兼容的告警语义，又不用在 Grafana 里重建 ITSM 流程。

## 把遗留告警迁移到 Grafana Cloud

团队在可观测性技术栈现代化过程中最大的挑战是迁移遗留告警。「我们有超过 25,000 条告警规则，服务于 4,000 多个应用团队，」Tekwani 说。「它们全都要被抽取和转换。」

团队评估了所有现有告警，把它们削减了 15% 以上，然后迁移到 Grafana Cloud。「Grafana Labs 的 [Alexandre de Verteuil](https://grafana.com/author/alexandre/?pg=blog&plcmt=body-txt) 帮了我们很多，」Tekwani 说。「他和我们的一位工程师帮我们写了一套 Python 脚本，把遗留数据转换成正确的文件格式，从而把 21,000 条[遗留规则转成 as-code 配置](https://grafana.com/blog/2022/09/20/grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/?pg=how-wells-fargo-modernized-its-observability-stack-with-grafana-enterprise-and-grafana-cloud&plcmt=in-text)。」

> 💡 **译注**：为什么非要「转成代码」而不是「在 UI 里一条条重建」？因为 2.1 万条规则既无法人工重录，也无法评审。转成 Terraform/配置文件后，规则进入 Git，可以 diff、可以 review、可以按团队批量回滚——这正是「撤掉历史包袱同时保持掌控」的具体手段：迁移过程本身是可审计的。

## 「我们才刚刚开始」

仅仅 10 个月的工作之后，团队已经交付了许多主要目标。

随着 Grafana Enterprise 与 Grafana Cloud 上的可视化完成标准化并投入运行，团队为应用、运维、SRE 和产品团队建成了一个开箱即用的 Grafana dashboard 库。「我们的活跃指标消费量也从零增长到每分钟 1 亿条指标，」Tekwani 说，他正打算[招聘更多工程师](https://grafana.com/blog/2023/02/17/hire-learning-with-wells-fargo-give-everyone-an-equal-voice-and-let-the-best-idea-win/?pg=how-wells-fargo-modernized-its-observability-stack-with-grafana-enterprise-and-grafana-cloud&plcmt=in-text)来扩建他的可观测性团队。「而我们才刚刚开始。」

还有工作要做，但 Wells Fargo 通往现代化、集成式可观测性技术栈的旅程已经有了很好的开局，部分要归功于他们与 Grafana Labs 的合作。「我们在很短的时间里一起走了很远，」Tekwani 说。「我们在现代化一个非常庞大的系统，这需要时间。但我们想庆祝胜利、从挫折中学习，用一块块垫脚石而不是里程碑来持续推进。」

*[观看完整的 ObservabilityCON 演讲](https://grafana.com/go/observabilitycon/2022/wells-fargo-observability-transformation-powered-by-grafana-enterprise-and-grafana-cloud/?pg=blog&plcmt=body-txt)**，了解 Wells Fargo 如何在不到一年内完成可观测性战略转型。我们在 [ObservabilityCON 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的所有演讲现在都可以点播观看。*

---

## 总结

- **先立策略再选工具**：Wells Fargo 先写下「开源、开放标准、有竞争力的价格」这条策略和三个目标，然后才去挑 Agent、Mimir、Grafana，这让后续每个技术决策都有可回溯的依据。
- **告警治理本身就是迁移**：2.5 万条规则先砍掉 15% 再迁移，说明「迁移」的机会恰是清理噪声的最佳时机——如果原样搬过去，只是把技术债换了个厂商。
- **as-code 是规模化的前提**：2.1 万条规则靠 Python 脚本转成配置，进入版本控制后才能评审与回滚；靠 UI 点击无法完成这个量级的迁移。
- **告警判定与事件流转分层**：Mimir Alertmanager 负责规则求值，Big Panda 负责事件关联，ServiceNow 负责工单——职责分离比「全都塞进 Grafana」更容易与既有 ITSM 体系共存。
- **用垫脚石而非里程碑管理预期**：Tekwani 强调大型系统改造需要时间，先庆祝局部胜利，这条经验对任何跨年度的平台迁移都适用。
