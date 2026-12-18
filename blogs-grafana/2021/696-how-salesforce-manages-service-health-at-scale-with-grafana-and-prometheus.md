# Salesforce 如何用 Grafana 和 Prometheus 大规模管理服务健康

> 原文标题：How Salesforce manages service health at scale with Grafana and Prometheus
> 原文链接：https://grafana.com/blog/how-salesforce-manages-service-health-at-scale-with-grafana-and-prometheus/
> 发布日期：2021-07-09

---

## 核心要点

- Salesforce 同时使用 Grafana OSS 与 Grafana Enterprise，用自定义面板（repeat rows、分页、自定义弹窗）拼出动态且复杂的服务健康视图。
- 告警底座叫 hyperlocal observability（HLO）：把 Prometheus、Grafana、Alertmanager 打包在一起的开源云原生组合，再与自研时序平台 Argus 配合，构成低延迟、高可用的告警方案。
- Commerce Cloud 每月服务 20 亿购物者，客户每天产生超过 300 万笔交易，平台可用性为 99.99%。
- 数据规模：每分钟处理超过 7000 万条电商指标，内部团队据此配置了数千条告警定义；Grafana 告警加上自研告警服务每分钟处理超过 12 万条告警。
- 每天有超过 300 名活跃用户通过 Grafana 看内部服务状态；首要面板刻意把 6 张关键图表放在首屏（above the fold），以便最快形成判断。
- 可用面板的判定标准是可使用、可理解、够全面；团队还借助自动化工具解决 dashboard 的模板化、版本管理与扩展性问题。

## 导读

这是一场 GrafanaCONline 2021 分享的要点整理，回答「一家体量大到每分钟 7000 万条指标的公司，如何让服务健康和告警既快又不出错」。结论是两条腿走路：底层用打包好的 Prometheus + Grafana + Alertmanager（HLO）配合自研 Argus 拿到低延迟，上层用严格的 dashboard 设计标准与自动化工具保证「看得懂」。读完你能拿到一组可迁移的设计原则——首屏优先、模板化、告警定义规模化，以及它们背后的数字量级。

---

云软件公司 Salesforce 是全球排名第一的客户关系管理平台（CRM）。它通过一个整合平台，帮助企业把市场、销售、商务、服务和 IT 团队连接起来。

在 [GrafanaCONline 2021 的一场演讲](https://grafana.com/go/grafanaconline/2021/salesforce-grafana-stack/?pg=blog&plcmt=in-text)中，来自 Salesforce 的团队介绍了他们如何用 Grafana 的 dashboard、Prometheus 和插件来可视化并管理整体服务健康与告警，同时在全公司范围内驱动产品可用性洞察。「我们借助 Grafana Labs 的云原生方案来管理低延迟告警，并支撑自动修复与自动扩缩容，」产品管理高级总监 Frances Zhao-Perez 说。

这场分享从 Salesforce 的技术栈讲起，其中既有 Grafana OSS，也有 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?=blog&pg=how-salesforce-manages-service-health-at-scale-with-grafana-and-prometheus&plcmt=in-text)。首先，Salesforce 首席软件工程师 Pavan Rangavajhala 讲的是公司如何用 Grafana 得到实时的服务健康洞察。他重点介绍了他们依赖的自定义 Grafana 面板，以及用到的若干特性——比如 repeat rows、分页、自定义弹窗——如何用来构造动态且复杂的 dashboard。

接着，首席软件工程师 Sanjana Chandrashekar 概述了 Salesforce 高度分布式的云原生架构，这套架构需要「一个能提供近实时反馈的可靠告警系统」，她说。为满足这一需求，他们采用了 hyperlocal observability（HLO）——一套把 Prometheus、Grafana 和 Alertmanager 打包在一起的开源云原生可观测性后端工具集。它与 Salesforce 自研的时序监控平台 Argus 配合工作，构成一套完整的低延迟、高可用告警方案。

> 💡 **译注**：「hyperlocal」的重点不在「本地」，而在**离被监控对象足够近**。集中式告警链路里，指标要先跨机房写到中心存储、再由中心规则评估，端到端延迟动辄以分钟计；把 Prometheus、Grafana、Alertmanager 按业务域就近部署，评估就发生在数据旁边。代价是每个域各有一套，配置和版本的一致性必须靠自动化工具兜住——这正是下文说他们「开发了自动化工具」的原因。

Chandrashekar 解释说，公司内部一直在大力推动自动化，让告警与 dashboard 方案更易管理，这也促使他们开发了自动化工具。她随后结合 Grafana dashboard 的场景，拆解了这些工具带来的几项好处——即模板化、版本管理、可扩展性和集成能力。

随后，软件架构师 John O’Brien 的分享谈的是什么样的 dashboard 才算「能用」（即可使用、可理解、够全面），并逐一走过 Salesforce 的三个 Grafana dashboard 使用场景：趋势、健康检查、性能监控。他还谈到了 dashboard 的质量标准，并列出了一份 Salesforce 认为有价值的 Grafana 特性清单，例如在标题和其他文本里使用 `$variables`，以及在 HTML panel 里调用 JavaScript。

最后，负责 Salesforce Commerce Cloud 的软件工程经理 Joe Pallotta 展示了这一切如何串联起来。Commerce Cloud 平台每月服务 20 亿购物者，Salesforce 的客户每天产生超过 300 万笔交易，平台可用性达到历史性的 99.99%。「Grafana 是我们每天用来监控这些客户在平台上表现的工具，确保他们在最关键的销售活动中不掉链子，」他说。

接着他以案例形式讲解了他们为客户最重要的节假日购物期——从黑色星期五到 Cyber Week——制定的监控策略。Grafana 作为其指标栈的一部分，「就是那扇窗，让人看清我们的客户在平台上表现如何」，他说。

Salesforce 每分钟处理超过 7000 万条电商指标。基于这些指标，公司内部团队配置了数千条各不相同的告警定义。Grafana 告警与 Salesforce 自研告警服务结合，每分钟处理超过 12 万条告警，为内部团队提供主动监控能力。每天，Grafana 服务于公司内部团队中超过 300 名活跃用户。

Pallotta 展示了他们用来有效监控客户平台表现的一块主面板，并解释了这块面板为什么被刻意设计成尽可能快地呈现关键洞察。它有一个概览区，首屏就摆出六张彼此独立的图表，让用户能迅速判断各客户站点的活动情况与平台整体健康度。

Salesforce 能观测到的数据包括系统高利用率、每台服务器的 CPU、数据库连接数。基于看到的情况，他们可以把排查导向问题根因，找出客户可能正在遭遇的问题。Pallotta 随后完整走了一遍其中一次排查过程，展示若干 Grafana 图表如何合力定位一个问题。

「这种快速的根因分析让我们能主动发现客户侧的问题，」他说。「细节足够充分时，客户就能快速处理，我们内部团队也能及时修复。」

![Salesforce 的服务健康链路：HLO 把 Prometheus、Grafana、Alertmanager 打包成近实时的告警底座，告警再流向自动修复/扩缩容与人工根因分析两条路径。](/images/posts/grafana/696-how-salesforce-manages-service-health-at-scale-with-grafana-and-prometheus/01-alerting-flow.svg)

HLO 的定位很具体：它不是为了取代公司级的中心化监控，而是把 Prometheus、Grafana、Alertmanager 压到离业务足够近的地方，让告警延迟足够低；Argus 则承担时序数据的长期平台职责。两者叠加，才既有近实时的响应，又不至于让每个团队各自重复搭一套。

*想了解更多 Salesforce 如何使用 Grafana——包括团队日常用来排查问题、保障 Commerce Cloud 客户体验的那几块面板的确切样子——可以* *[观看完整演讲视频](https://grafana.com/go/grafanaconline/2021/salesforce-grafana-stack/?pg=blog&plcmt=in-text)**。GrafanaCONline 2021 的全部场次现已可按需回看。*

---

## 总结

- **低延迟和高可用要分别解决**：HLO（Prometheus + Grafana + Alertmanager）解决「快」，与 Argus 的协同解决「稳」，指望一套组件同时做到两件事通常两头都不占。
- **dashboard 是被设计出来的，不是被堆出来的**：首屏 6 张图、repeat rows、`$variables`、HTML panel 里的 JS，都是为了压缩从「打开面板」到「形成判断」的时间。
- **告警定义要能规模化**：7000 万指标/分钟、数千条告警定义、12 万条告警/分钟，这个量级下人工维护告警必然失控，模板化与版本管理是必需品而非优化项。
- **衡量 dashboard 的标准是「可理解」**：可使用、可理解、够全面这三条里，最容易忽略的是第二条——图能画出来不等于别人看得懂。
- **容易踩的坑是把 Grafana 只当展示层**：这里的 Grafana 同时承担告警计算与路由（配合 Alertmanager），只接一个只读数据源会浪费掉一半能力。
