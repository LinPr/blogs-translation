# Adaptive Logs 新特性：面向用户的临时暂停、豁免与按服务建议

> 原文标题：New in Adaptive Logs: user-facing temporary pauses, exemptions, and per-service recommendations
> 原文链接：https://grafana.com/blog/new-in-adaptive-logs-user-facing-temporary-pauses-exemptions-and-per-service-recommendations/
> 发布日期：2025-04-22

---


## 核心要点

- 接着点击 Apply，该日志流的日志就会以 100% 的摄取率进来
- 过去几个月，我们交付了若干新特性，帮助减少琐务（toil）、精准应用建议，以及——我们最兴奋的一点——在优化日志摄取的同时，让最终用户依然安心！
- 做法是把日志行归入模式（pattern），再根据这些模式被查询的频率给出建议
- 这会让应用 Adaptive Logs 建议时的沟通变得困难，你会遇到应用团队的抵触——他们说"真的需要"那些他们几乎（或从不）查询的日志
- 但有了在 Adaptive Logs 中创建临时例外的新能力，你不再需要做这个取舍！

## 导读

我们[去年推出了 Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=new-in-adaptive-logs-user-facing-temporary-pauses-exemptions-and-per-service-recommendations&plcmt=in-text)，帮你在 Grafana Cloud 中优化日志量与成本。此后我们一直在根据你们的反馈努力改进。（全文分 4 个小节展开。）

---

过去几个月，我们交付了若干新特性，帮助减少琐务（toil）、精准应用建议，以及——我们最兴奋的一点——在优化日志摄取的同时，让最终用户依然安心！

我们来快速看看今天就可以如何用上这些新能力，因为我们还在持续践行这个使命：确保你摄取的每一行日志都值得你的注意力。

## 通过暂停 Adaptive Logs 给开发者安心感——以及一个紧急出口

[Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs/?pg=blog&plcmt=body-txt) 会识别并丢弃你价值最低的日志行。做法是把日志行归入模式（pattern），再根据这些模式被查询的频率给出建议。这种方式在帮助可观测性团队优化 Grafana Cloud 支出方面已被证明非常成功，但我们也意识到这种方式有其局限：开发者可能更愿意把日志行留着——*以防万一*，因为过去的活动未必能预测未来。

当然，保留超出需要的日志会增加排障时的琐务，成本也确实更高。但"万一……"这种情形依然存在。这会让应用 Adaptive Logs 建议时的沟通变得困难，你会遇到应用团队的抵触——他们说"真的需要"那些他们几乎（或从不）查询的日志。

但有了在 Adaptive Logs 中创建临时例外的新能力，你不再需要做这个取舍！开发者与可观测性部门都能得到想要的东西：它让两侧都能在一小段时间内有选择地摄取某些日志，同时其余时间依然保留成本与琐务的优化收益。而 Grafana Cloud 用户要做的只是点一下"Pause Adaptive Logs"按钮。

### 它是怎么工作的

如果你想向开发者介绍这个新的暂停功能，可以想象以下任一场景：

- 有事故被宣布，影响了你的服务或应用。
- 你的服务反复出现某个间歇性问题，而你一直没能定位。
- 你正在给 API server 部署更新，想确保 rollout 一切顺利。
- 你的服务出现了奇怪的现象。你的蜘蛛感应响了，但你还不太确定是什么。

在所有这些情况下，拥有全套日志都会非常有帮助，让你能迅速把发生的事查到底。而这正是新特性所做的：它创建临时豁免，保留所有匹配特定过滤条件的日志。

只需在 [Grafana Logs Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt) 中进入你关心的日志流，然后点击 **Pause Adaptive Logs**。

![](https://grafana.com/media/blog/2025/04/adaptive-logs-update/adaptive-logs-update-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

接着点击 **Apply**，该日志流的日志就会以 100% 的摄取率进来。刷新 Logs Drilldown，或重跑你的查询，瞧！

![](https://grafana.com/media/blog/2025/04/adaptive-logs-update/adaptive-logs-update-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

一小时后，这个临时暂停会自动关闭，Adaptive Logs 恢复正常行为。你也可以随时用同一个按钮手动关闭。我们特意不允许选择过大的日志流，以避免摄取过多日志，让组织确信它们仍能获得预期的成本节省收益。

所以下次系统里有什么看着不对时，你的 Grafana Cloud 用户可以暂停 Adaptive Logs，临时阻止它丢弃日志行。他们能在那个关键时刻获得所需的详细洞察，等尘埃落定，同样的日志行又会被丢弃——全程无需改动 Grafana 配置。

现在，让我们再谈一次"你真的需要那些日志吗"这个话题吧 :)

### 今天就试试

暂停 Adaptive Logs 的能力处于 public preview，对在 Cloud Grafana 实例中查询、针对该 stack 的 Logs 数据源的所有 Grafana Cloud 客户可用。除了 Logs Drilldown，它也在 Grafana 的 Explore 模式中可用。（管理员可以按[这份文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs/additional-configuration/turn-off-pause-adaptive-logs/?pg=blog&plcmt=body-txt)关闭该特性。）

我们很高兴交付这个特性，它为可观测性部门与最终用户都创造了"两全其美"的局面。我们期待根据你们团队的反馈继续改进它，并计划未来在其它 Adaptive Telemetry 产品中引入类似特性。

## 用豁免保留业务关键日志

组织常常需要出于我们系统无法推断的原因保留某些日志组。例如，你可能必须满足合规、审计以及其它客户特定的要求，而 Adaptive Logs 对此并不知情！

沿着 Adaptive Metrics 的脚步，我们很高兴宣布 Adaptive Logs 的豁免（exemptions）。它的工作原理是告诉 Adaptive Logs 引擎：别动，永远不要丢弃这些日志。

要使用豁免，进入 Adaptive Logs UI，切到 **Configuration** 标签页，点击 **Add New Exemption**。为你希望保留的日志提供有效的 stream selector；你也可以选择填写原因，好让自己记得当初为什么这么做。你可以随时添加、修改或删除豁免。

![](https://grafana.com/media/blog/2025/04/adaptive-logs-update/adaptive-logs-update-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

豁免已正式对所有 Grafana Cloud 客户可用。

## 用按服务丢弃实现精准粒度的日志丢弃

我们了解到，很多应用共享公共的服务、使用公共框架、或按公共标准编写，因而产生相似的日志行——在大型组织里尤其如此。但对产生日志的众多服务拥有细粒度控制，并把优化决策权下放到团队层，对确保"优化与结果"之间的正确平衡至关重要。

为帮助做到这一点，我们新增了按服务（per-service）应用单独丢弃率的能力。

我们来看它如何作用于一个被多个服务共同产生的常见模式。在这个例子里，假设你特别希望完整保留匹配 `mimir/ruler-querier` 服务模式的日志，同时假设该服务刚开始产生这些日志行。

要专门为某条建议应用丢弃率，打开"Edit recommendation"弹窗。在按服务丢弃率覆盖（per-service drop rate overrides）区块，为特定服务输入期望的丢弃率；本例中，为 `mimir/ruler-querier` 服务输入 0。

![](https://grafana.com/media/blog/2025/04/adaptive-logs-update/adaptive-logs-update-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

该特性让组织能在享受 Adaptive Logs 收益的同时，尊重不同服务与团队的不同需求。它今天已进入 public preview，对所有 Grafana Cloud 客户可用。

## 今天就开始从日志中获得更多

按服务丢弃率、豁免，以及面向用户的临时例外，缓解了"可能因为合规或其它不可预见的未来需求而需要某些日志行"这种焦虑。这应该能让 Grafana Cloud 用户更放心地使用 Adaptive Logs，我们也等不及想看借助这些特性，你们能在日志量上再节省多少。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意 Adaptive Logs 的三层控制机制如何共同决定一行日志是否被保留：

```
                    一行日志进入
                         │
                         ▼
              ┌──────────────────────┐
              │ ① 豁免 Exemption？   │  命中 stream selector
              │    （永久、显式）    │──────────▶ 永远保留（丢 0%）
              └──────────┬───────────┘
                         │ 否
                         ▼
              ┌──────────────────────┐
              │ ② 临时暂停？（1h）   │  用户在 Drilldown/Explore
              │  点击 Pause Adaptive │──────────▶ 该 stream 100% 摄取
              └──────────┬───────────┘
                         │ 否 / 已过期
                         ▼
              ┌──────────────────────┐
              │ ③ 模式 → 建议丢弃率  │
              │   全局建议值         │
              │   + 按服务覆盖       │───▶ 按 pattern 与 service
              └──────────────────────┘      计算最终丢弃比例
                                          （如 mimir/ruler-querier: 0%）
```

> 💡 **译注**：这三层机制的分工值得留意：**豁免**是永久且面向合规的（谁都不能动），**临时暂停**是限时且面向排障的（1 小时后自动失效，避免忘记关掉导致成本悄悄涨回去），**按服务丢弃率**是精细调优（同一个 pattern 下，某个关键服务保留、其它服务照常丢弃）。文中特意限制"不能暂停过大的日志流"，就是为了防止临时暂停被当成绕过成本治理的后门。

> 💡 **译注**：`mimir/ruler-querier` 是 Mimir 内部的 `ruler` 组件中负责执行查询的那部分。把它设为 0% 丢弃是个典型场景：ruler 的日志量可能不大，但它出错时的日志几乎总是排障的唯一线索，而这类服务的日志又很容易被归入一个"高频噪音"模式而被整体丢弃。按服务覆盖正是为这种"模式相同、价值不同"的情况设计的。

---

## 总结

**关键结论**

- 接着点击 Apply，该日志流的日志就会以 100% 的摄取率进来
- 过去几个月，我们交付了若干新特性，帮助减少琐务（toil）、精准应用建议，以及——我们最兴奋的一点——在优化日志摄取的同时，让最终用户依然安心！
- 做法是把日志行归入模式（pattern），再根据这些模式被查询的频率给出建议

**行文脉络**

- 通过暂停 Adaptive Logs 给开发者安心感——以及一个紧急出口
- 用豁免保留业务关键日志
- 用按服务丢弃实现精准粒度的日志丢弃
- 今天就开始从日志中获得更多

*（本段由正文结构与核心要点自动整理。）*
