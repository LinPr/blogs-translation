# KCB Bank Uganda 如何用 Grafana 大幅改善交易服务监控

> 原文标题：How KCB Bank Uganda greatly improved transaction service monitoring with Grafana
> 原文链接：https://grafana.com/blog/how-kcb-bank-uganda-greatly-improved-transaction-service-monitoring-with-grafana/
> 发布日期：2022-12-15

---

## 核心要点

- 2019 年 KCB Bank Uganda 复盘系统时发现：由于监控流程陈旧，服务可能宕机数小时而内部无人收到告警，直接导致客户不满、客服投诉上升和收入下滑。
- 最初的统一 dashboard 方案只覆盖了 **55%** 的系统活动，且维护成本高——每次新增监控项都要改代码重新构建。
- 改用 Grafana OSS 后，团队把 Prometheus 装到所有运维与基础设施系统上，Grafana 统一接入包括 Microsoft SQL Server 和 JSON 数据源在内的全部数据源，交易服务监控能力提升 **96%**。
- 关键做法是「抄天气预警」：为每一类交易单独建 dashboard 存放早期预警指标，并给每个指标挂上 alert，配合 Grafana Alerting 与 Grafana playlists 实现 7×24 全域可视。
- 收益不止于可用性：交易趋势实时分析、发电机组燃油与 CCTV 等 ICT 设施监控、以及基于数据库脚本的信用卡盗刷追踪，都长在了同一套 Grafana 上。

## 导读

这是一家银行把监控从 Excel 表格迁到统一可观测平台的完整案例。文章讲清了三件事：为什么「有一个 dashboard」并不等于「能发现问题」——最初的方案只覆盖 55% 的系统活动，还得为每个新指标改代码；为什么预警要按交易类型逐个建模而不是做一个总览；以及监控做扎实之后，同一套数据如何被业务侧（交易趋势、反欺诈）和设施侧（燃油、CCTV）复用。对正在做监控平台整合的团队来说，这里最值得抄的不是工具选型，而是「指标 → dashboard → alert」的挂载方式。

---

2019 年，[KCB Bank Uganda](https://ug.kcbgroup.com/) 复盘自家系统时，得出了一个让人吃惊的结论：由于监控流程陈旧，它的服务可能宕机数小时，而内部没有任何人收到告警。这种停机带来了沮丧的客户、上涨的客服投诉，以及收入的下滑。

在 GrafanaCONline 2022 的一场题为「[With Grafana, KCB Bank Uganda improved service uptime and has the tools to scale](https://grafana.com/go/grafanaconline/2022/kcb-bank-monitoring-automation-use-case/?pg=blog&plcmt=body-txt)」的演讲中，系统与软件工程师 Fauzi Lutaaya 分享了这家公司如何从用 Excel 表格跟踪手机银行、ATM 服务等应用交易，走到构建一套集中式监控工具，并借此大幅提升服务可用性。

## 用早期预警告警提升服务可用性

KCB Bank 在东非七个国家运营。直到 2019 年，其乌干达的交易系统仍部署在肯尼亚。为了提升系统可靠性、缩短 ICT 事件的处理时间，该银行把这些业务迁移到乌干达，并启动了一项计划：在统一 dashboard 上 7×24 监控所有关键应用服务。

这个计划的初版实现了「有统一 dashboard」的目标，但它只捕获了 **55%** 的系统活动，而且维护成本很高——每加一项新内容往往都要改代码重新构建。

于是 Grafana 登场。KCB Bank Uganda 部署了 [Grafana OSS](https://github.com/grafana/)，用于监控关键应用服务的基础设施、提供实时消息告警，并为交易处理生成可视化（例如饼图和直方图）。在所有运维与基础设施系统上安装 [Prometheus](https://grafana.com/docs/grafana/latest/getting-started/get-started-grafana-prometheus/?pg=blog&plcmt=body-txt) 之后，Lutaaya 的团队用 Grafana 接入了全部数据源，包括 Microsoft SQL Server，以及用于查询企业数据的 JSON 数据源。

受天气类预警的启发，KCB Bank Uganda「为每一类交易分别设计了多个 dashboard 来存放早期预警指标，并给每个指标都挂上告警」，Lutaaya 说。借助 [Grafana Alerting](https://grafana.com/products/alerting/?plcmt=body-txt&pg=how-kcb-bank-uganda-greatly-improved-transaction-service-monitoring-with-grafana)，该银行对时间敏感的问题拥有完整可见性，管理员则用 [Grafana playlists](https://grafana.com/docs/grafana/latest/dashboards/create-manage-playlists/?pg=blog&plcmt=body-txt) 轮流展示整个生态的视图。

这种能下钻到关键细粒度项（例如某台服务器上的系统负载或磁盘空间）的能力，促成了交易服务监控 **96%** 的提升。「稳定的服务可用性带来了稳定的收入归集，」Lutaaya 补充道，「我们的账目开始变得更好看了。」

> 💡 **译注**：为什么强调「每个指标都挂告警」而不是做一个总览 dashboard？因为监控的有效性取决于「发现问题的路径长度」。总览页要求有人恰好盯着屏幕，而挂在指标上的 alert 是主动推送：指标越贴近业务语义（某一类交易的失败率、某一台机器的磁盘余量），告警就越不容易变成噪音。这也是文章说初版方案「只覆盖 55%」的要害——覆盖率的瓶颈通常不在采集，而在「指标是否被逐个建模到可告警的粒度」。

## 用 Grafana dashboard 支撑现代银行业务的扩张

KCB Bank Uganda 取得的这些成果「让我们看到了新的机会」，Lutaaya 说。他的团队扩展了用例，如今用 Grafana 实时分析业务产品的交易趋势，也用来监控发电机组燃油、CCTV 画面等 ICT 基础设施项。

他们还在 Grafana 支撑的能力清单里加上了欺诈检测。「我们做电商，数字化程度比传统银行更高，这也给环境带来了更多风险，」Lutaaya 说。「[如果客户的卡被盗刷]，我可以写一个小脚本，从数据库里追踪这张卡的活动。然后我们就能和当地执法等外部机构协作。」

清单上的下一项，是一个研究项目：用 Grafana 触发服务重启、服务停止这类重要操作。这些工作都在改善客户体验，而效率提升还带来另一个额外好处。「我希望 IT 同事能去参加那场美好的社交聚会，而不是整天被关在办公室里，但这不意味着业务就该暴露在风险中。所以用 Grafana，我们可以写聪明的脚本、搭聪明的界面，并围绕特定告警建立一套处理流程，」Lutaaya 说。「不知不觉间，你的支持工作做得更好、更省事，业务也在赚钱。」

*[观看完整演讲](https://grafana.com/go/grafanaconline/2022/kcb-bank-monitoring-automation-use-case/?pg=blog&plcmt=body-txt)，了解更多 KCB Bank Uganda 的系统架构，以及它如何在各项业务中持续落地 Grafana。[GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的所有场次现在都可以点播观看。*

---

## 总结

- **「有 dashboard」不等于「能发现故障」**：初版方案只覆盖 55% 的系统活动，还要为新指标改代码；真正的分水岭是把指标建模到可告警的粒度。
- **告警要按业务单元逐个挂**：按交易类型拆 dashboard、每个指标一条 alert，比做一个大总览页更能缩短发现问题的路径。
- **统一数据源是关键收益**：Prometheus 负责基础设施指标，Microsoft SQL Server 与 JSON 数据源负责业务数据，全部收进 Grafana 后才有「一张图看全」的可能。
- **监控资产的复用价值高于预期**：同一套 Grafana 后来被用于交易趋势分析、欺诈检测、发电机燃油与 CCTV 监控，边际成本远低于新建系统。
- **需要留意的边界**：文章里的 96% 是银行自述的业务改善幅度，不是可复现的基准数字；自动化处置（服务重启/停止）当时仍处于研究阶段，落地前需要配套的审批与回滚流程。
