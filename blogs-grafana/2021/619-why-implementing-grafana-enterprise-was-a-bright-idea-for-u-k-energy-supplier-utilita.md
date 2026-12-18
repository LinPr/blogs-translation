# 为什么部署 Grafana Enterprise 对英国能源供应商 Utilita 是个明智之举

> 原文标题：Why implementing Grafana Enterprise was a bright idea for U.K. energy supplier Utilita
> 原文链接：https://grafana.com/blog/why-implementing-grafana-enterprise-was-a-bright-idea-for-u-k-energy-supplier-utilita/
> 发布日期：2021-03-18

---

## 核心要点

- Utilita 是英国第一家、也是唯一一家专做 Smart Pay As You Go（智能预付费）的能源供应商，2019 年开始引入 Grafana，如今用它监控销售、支付与客服三条链路。
- 落地的关键在 Oracle 插件：Utilita 是 Oracle 技术栈公司，有了官方 Oracle 数据源插件，接入成本才低到可以全公司铺开。
- 一个具体的收益是挽回注册损失——过去往往要等用户在线注册完成后才发现对方不具备服务资格，现在用 dashboard 实时监控注册流程，当场拦下。
- 告警被用在两个非典型场景：用户开始给支付卡充值但中途放弃时告警；用 dashboard map 在用户来电之前就发现并着手处理停电。
- 正在进行的新功能是预测性电器用量（predictive appliance usage），仍处 beta：用户填写家庭人数与家电清单，Grafana dashboard 展示其能耗，据此给出更准确的节能建议。

## 导读

这是一篇客户案例，回答的是「一家传统行业的 Oracle 公司为什么值得为 Grafana 企业版付费」。结论是：价值不在画图，而在把三条原本靠人盯的业务流程（注册资格审查、充值完成率、停电发现）变成实时可观测的流程，节省的钱和资源直接从业务侧算得出来。读完你会看到一个很典型的落地路径——先借一个官方数据源插件打通既有数据库，再从「省钱」的场景切入，最后长成面向客户的数字化产品；也会明白为什么这类公司选企业版而不是纯开源版。

---

能效（energy efficiency）这个词常用来形容家电或灯泡。但放到商业里，确保你的销售团队——以及客户——把自己的精力用对地方，才是成功的关键。

这正是 [Utilita](https://utilita.co.uk/) 得到的一条重要经验。Utilita 是英国第一家、也是唯一一家专做 Smart Pay As You Go 能源的供应商。通过使用 [Grafana Enterprise](https://grafana.com/products/enterprise/)——以及它的一系列企业功能和插件——来监控销售、支付和客户支持，他们节省了时间和成本，并把省下来的钱（和有用的信息）传递给了客户。

他们在 2019 年接触到 Grafana，而把它作为全公司范围的监控与可视化解法落地并不复杂。Utilita 的 Web 开发经理 Adrian Goater 说，因为公司是基于 Oracle 的，[Oracle 插件](https://grafana.com/grafana/plugins/grafana-oracle-datasource)让这件事变得容易。

他表示，Utilita 现在使用 Grafana 的强度「相当高」，其中他们越来越依赖的一项能力是告警。随着业务增长、客户变多，告警已经成为一个格外重要的工具。

Grafana 解决的一个大问题出在客户注册流程上。过去，Utilita 常常要等到潜在新客户在网上完成注册之后，才发现对方并不具备获得服务的资格。这带来了收入损失和资源浪费。现在，他们有了一个 dashboard，可以实时监控注册流程。

![Utilita 的接入方式：不需要改造 Oracle 业务库，Oracle 数据源插件把查询结果直接喂给 Grafana 的 dashboard 与告警规则，业务团队看面板即可闭环。](/images/posts/grafana/619-why-implementing-grafana-enterprise-was-a-bright-idea-for-u-k-energy-supplier-utilita/01-monitoring-flow.svg)

团队还为 Grafana 告警找到了许多别的用法。比如，他们最常用的一块 dashboard 会在客户开始给支付卡充值、却在完成之前停下来时通知他们。他们还使用 dashboard map，从而能在客户打电话来之前就发现停电并开始修复。

> 💡 **译注**：这两个用例值得单独拎出来看，因为它们都不是「指标超阈值」型告警。充值中途放弃是一个**漏斗中断**事件——需要把「发起充值」和「充值完成」当成两条时间序列做配对，缺了后者才触发；停电则需要把地理信息落到 map panel 上，才能从「某台设备离线」推到「哪个区域受影响」。这两类告警的共同点是：判断依据来自业务状态机而不是资源水位，而这恰恰是能源零售这种行业里最花钱的故障。

## 更好的客户体验

Utilita 已经把 Grafana 的用途从单纯的监控工具，扩展成了提升客户整体体验的东西。

他们正在开发的一个新功能是预测性电器用量。该功能目前仍处于 beta 阶段，流程始于客户填写一份问卷，说明家里住着几口人、有哪些家电。

这些数据会展示在 Grafana dashboard 里，显示他们的能耗情况。「一旦我们对他们的家电和能耗了解得更多，就能给出更准确的节能建议，」Goater 解释道。

*原文配图（内部 dashboard）：展示某位 Utilita 客户的各项家电及其能耗。抓取时该图丢失。*

有 Grafana 在技术工具箱里，Utilita 还在继续探索用指标创造新功能的各种方式。

「多亏了 Grafana，」Goater 说，「我们现在有能力快速、高效地增加额外的技术——数字产品——而且给业务带来的额外成本非常低。」

想进一步了解 Utilita 如何使用 Grafana Enterprise，可以在[这里](https://grafana.com/success/utilita/)查看完整的成功案例。

*我们[最近推出了 Grafana Enterprise Stack](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/)，这是我们为大型企业量身打造的自管理可观测性技术栈。[在这里了解更多产品信息](https://grafana.com/products/enterprise/)，如果想试用，欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise)。*

---

## 总结

- **选型的第一道门槛是数据源，不是可视化**：Utilita 之所以能「简单地」全公司铺开，是因为 Oracle 插件让既有数据库零改造接入；反过来，如果你的核心数据在插件覆盖不到的系统里，Grafana 的接入成本会陡增。
- **最值钱的用例往往不是技术指标，而是业务漏斗**：注册资格审查、充值未完成、停电发现，本质上都是「该发生的事没发生」这类业务信号，用告警盯住它们的收益远比盯 CPU 使用率直观。
- **监控工具的终点是产品化**：predictive appliance usage 把 Grafana 从「内部看板」变成了「对客户交付的服务界面」，这也是 Goater 强调「加数字产品几乎不增加成本」的原因。
- **企业版与开源版的差别不在画图**：这个案例里真正用到的是插件、告警与规模化运维支持，纯 OSS 版本并非做不到同样的事，但需要自己承担集成与维护成本。
- 一句话：这是一条典型的传统行业落地路径——先打通数据库，再解决一个赔钱的流程，最后把它变成产品。
