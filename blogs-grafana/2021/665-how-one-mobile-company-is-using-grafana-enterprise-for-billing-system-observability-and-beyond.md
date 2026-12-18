# 一家移动运营商如何用 Grafana Enterprise 做计费系统可观测性

> 原文标题：How one mobile company is using Grafana Enterprise for billing system observability and beyond
> 原文链接：https://grafana.com/blog/how-one-mobile-company-is-using-grafana-enterprise-for-billing-system-observability-and-beyond/
> 发布日期：2021-05-26

---

## 核心要点

- 希腊最大移动网络运营商 Cosmote 用 Grafana Enterprise 做跨运营商结算数据的可视化，把「月末才知道账单长什么样」变成「随时能看」。
- 关键使能项是 Grafana Enterprise 的 **Oracle 插件**：直接查计费部门的 Oracle 库，绕过了原先「手工导出到 Excel 再画图」的流程。
- 单伙伴单日的互联话单就有 4,165 条记录，团队不再逐条翻，而是看被拒流量百分比是否低于对方 SLA 阈值。
- 使用范围从计费部门扩到 5 个业务与 IT 团队（Billing Systems、Revenue Assurance、Infrastructure 等）、至少 35 人在看 dashboard。
- 疫情期间这套能力被复用：希腊政府通过 Cosmote 网络群发疫苗接种通知短信，团队用 dashboard 实时追踪送达人数并对外发布进展。

## 导读

电信运营商之间为「接别人的用户打来的电话」不断互相结算，账算不清就是月末的一笔惊吓。这篇文章讲的是 Cosmote 计费部门怎么从 Oracle 里手工导 Excel 的原始状态，走到用 Grafana Enterprise 做集中化看板与告警。它回答的是一个很具体的问题：当数据躺在关系型数据库而不是时序库里，可观测性工具还能不能用？读完你会看到 Oracle 插件在这个场景里扮演的角色、SLA 阈值替代逐条核对的做法，以及一块内部 dashboard 如何长成跨部门甚至对外的信息窗口。

---

用手机打电话、发短信，看起来是个简单的过程，但在幕后，网络运营商之间一直在不断交换交易记录，为互联对方的用户而互相付费。如果电信公司没盯住数据和账单，月底就可能被自己的账单吓一跳。

希腊最大的移动网络 [Cosmote](https://www.cosmote.gr/) 用 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=how-one-mobile-company-is-using-grafana-enterprise-for-billing-system-observability-and-beyond&plcmt=in-text) 应对这一挑战。借助 Grafana dashboard，公司可以可视化业务指标、追踪收入与支出等等。

直到 2018 年前后，Cosmote 的计费部门连一个监控工具都没有。他们会从 Cosmote 的 Oracle 数据库里手工提取信息，放进 Excel，再画成表格或图形。范围有限，过程耗时。

让 Grafana Enterprise 成为理想选择的是它的 [Oracle 插件](https://grafana.com/grafana/plugins/grafana-oracle-datasource/?pg=how-one-mobile-company-is-using-grafana-enterprise-for-billing-system-observability-and-beyond&plcmt=in-text)，它让计费数据可以立刻被可视化。「再也不用等到月末了，」负责公司计费系统的资深分析师 Nikos Mexas 解释道。

借助 Grafana，Cosmote 现在对公司的计费系统有了一个集中视图，并通过短信和邮件通知，在预期收入、未来付款乃至欺诈迹象出现问题时告警。

> 💡 **译注**：这个案例的价值不在「Grafana 也能连 Oracle」，而在它把可观测性的对象从「系统是否健康」扩到了「业务数字是否正确」。传统上结算对账属于数据仓库 / BI 的领域，交付周期以天计；把 Oracle 当成一个可直接查询的数据源接进 Grafana，等于让业务方自己拖时间范围、自己下钻，把「提需求等报表」变成「自助查询」。代价是查询压力直接打在生产库上，这也是为什么这个能力出现在 Enterprise 版而不是 OSS 版——它需要的连接池、缓存与权限模型，OSS 数据源并没有提供。

![Cosmote 的链路：Oracle 计费库经 Oracle 数据源插件被 Grafana 直接查询，再由面板与阈值告警把异常推成短信/邮件。](/images/posts/grafana/665-how-one-mobile-company-is-using-grafana-enterprise-for-billing-system-observability-and-beyond/01-billing-flow.svg)

## 全体 dashboard 请注意

在这块 dashboard 上，计费团队可以查看连续数天的流量与被拒事件（例如未能完成的呼叫）。这些数据帮助 Nikos 和他的团队估算他们需要向另一家电信网络支付多少互联费用。

*原文配图：Cosmote 的 Interconnection Mobile Line of Business dashboard。*

不必去翻——比如说——4,165 条记录，而这还只是一家合作伙伴一天的量；团队只需看一眼被拒流量的百分比，确认它低于该公司的 SLA 阈值即可。这个阈值同时覆盖对外部合作伙伴和对内部客户所要求的响应时间。

「这是我以前看不到的东西，」Nikos 补充道。「就像我一直待在山洞里，而这就是我的光。差别太大了。」

## 成功铃声响起

如今，Cosmote 的计费团队不再是唯一使用 Grafana 的部门。五个高层级的业务与 IT 团队（包括 Billing Systems、Revenue Assurance 和 Infrastructure）都在用这个工具，至少有 35 人在看 dashboard。

借助 Grafana，Cosmote 甚至超出了日常的财务与系统监控任务。新冠疫情期间，随着希腊及其邻国推进疫苗接种，政府通过 Cosmote 的移动网络发送短信。Cosmote 能够实时追踪有多少人被通知到，随后发布 dashboard 展示其客户的接种进展。

总体而言，在帮助 Cosmote 拉动收入、增长业务、并让公司内部的人获得可见性方面，Grafana 是一场变革。「Grafana 是做这些事的完美工具，」Nikos 说。

想进一步了解 Cosmote 如何使用 Grafana，可以在[这里](https://grafana.com/success/cosmote?pg=how-one-mobile-company-is-using-grafana-enterprise-for-billing-system-observability-and-beyond&plcmt=in-text)查看他们的完整成功案例。

> 💡 **译注**：「4,165 条记录 → 一个百分比」是这篇文章里最值得记下的一句。它的意义不是省了多少人力，而是把判断标准显式化了：SLA 阈值写明了对伙伴的响应时间要求，于是「今天数据对不对」从一个需要人逐条确认的问题，变成一个可以自动判定、可以告警的问题。没有这一步，dashboard 只是把 Excel 搬到网页上；有了这一步，监控才真正成立。

*如果你想进一步了解 Grafana Enterprise，可以按需观看 [「Getting started with Grafana Enterprise and observability」](https://grafana.com/go/webinar/getting-started-with-grafana-enterprise-and-observability/?pg=blog&plcmt=in-text) 网络研讨会。也可以[在文档中阅读更多关于 Grafana Enterprise 的内容](https://grafana.com/docs/grafana/latest/enterprise/?pg=how-one-mobile-company-is-using-grafana-enterprise-for-billing-system-observability-and-beyond&plcmt=in-text)，如果想试用，欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise&pg=how-one-mobile-company-is-using-grafana-enterprise-for-billing-system-observability-and-beyond&plcmt=in-text)！*

---

## 总结

- **决定成败的是数据源，不是 dashboard**：整个故事的前提是 Oracle 插件让计费库变成 Grafana 能直接查的对象；换掉这一环，后面所有自助分析都不成立。
- **把「逐条核对」换成「阈值判定」才是可观测性的实质**：4,165 条记录收敛成一个被拒流量百分比，并挂在 SLA 阈值上，监控才能连续运行而不是靠人抽查。
- **交付节奏从「月末」变成「随时」**：同一份数据，报表达人变成自助查询，改变的是决策发生的时点，而不是数据的精度。
- **能力会外溢**：一套为结算搭的内部看板，最后被 5 个团队、35 人使用，甚至在疫苗通知这类与计费无关的场景里复用。
- **适用边界要清楚**：这类方案把查询压力直接压在生产关系库上，容量与权限必须先算清楚，否则省下的报表时间会变成数据库的故障时间。
