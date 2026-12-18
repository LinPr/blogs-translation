# 航运/第三方物流公司如何用 Grafana LGTM Stack 降低 MTTR 并提升可用性

> 原文标题：How shipping/third-party logistics companies reduce MTTR and increase uptime with the Grafana LGTM Stack
> 原文链接：https://grafana.com/blog/how-shipping-third-party-logistics-companies-reduce-mttr-and-increase-uptime-with-the-grafana-lgtm-stack/
> 发布日期：2024-03-23

---


## 核心要点

- 每年有超过 2.96 亿个包裹通过 DHL 及其高级服务 Time Definite International 在全球运送
- 截至 2023 年，团队已将 Grafana 的使用规模扩展到 80 条告警、40 个仪表盘与 60 名活跃用户
- 让这家公司如此受欢迎的一个特点是：Blinkit 承诺所有配送都在 10 分钟内完成
- 作为综合集装箱物流领域的领导者，Maersk 服务着 10 万多家客户，通过海运、港口、空运与陆运运输货物
- 总体而言，这家公司负责保障全球贸易的 20% 顺畅流动

## 导读

如今，一切都能被追踪：运输、配送、餐饮订单……对消费者来说，知道包裹或快递员的位置是个加分项，但对从事航运、配送与第三方物流的企业来说，这是必需品。同样必需的，还有一套合适的可观测性系统来确保一切都能到达该去的地方。毕竟，错误、宕机或任何导致延迟的事情，最终都会带来不满意的客户与收入损失。（全文分 3 个小节展开。）

---

这里，来自全球最大的一些航运与第三方物流（3PL）公司的内部人士，分享 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责链路、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）如何帮助他们的团队更快解决问题、改善客户体验。

正如 DHL Express 的 IT 负责人 Djamel Djedi 所说：「这套可观测性栈带来了太多好处。」

## 主动监控与降低 MTTR

每年有超过 2.96 亿个包裹通过 [DHL](https://www.dhl.com/us-en/home.html?locale=true) 及其高级服务 Time Definite International 在全球运送。宕机、误报、错误与失败请求的容错空间极小。而 [DHL Express](https://grafana.com/blog/2023/08/16/reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack/?pg=how-shipping-third-party-logistics-companies-reduce-mttr-and-increase-uptime-with-the-grafana-lgtm-stack&plcmt=in-text) 瑞士的 IT 团队 —— 这个本地单元为经由该国流转的每个包裹提供清关进度追踪、分析、移动端与光学字符识别（OCR）扫描以及仓储管理等解决方案 —— 意识到他们传统的监控系统不够用了。由于系统是烟囱式的（siloed），IT 团队在问题出现时往往只能被动应对，这拖长了发现与解决问题的耗时。

DHL 用[以 Grafana 为中心的可观测性方案](https://grafana.com/blog/2023/08/16/reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack/?pg=how-shipping-third-party-logistics-companies-reduce-mttr-and-increase-uptime-with-the-grafana-lgtm-stack&plcmt=in-text)（结合 Grafana、Grafana k6 与 Prometheus）改造了 IT 与业务流。之后他们就能采取主动监控的方式，而健壮的 Grafana 仪表盘与 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=how-shipping-third-party-logistics-companies-reduce-mttr-and-increase-uptime-with-the-grafana-lgtm-stack&plcmt=in-text) 实现进一步强化了这一点。

「我们的告警里包含应用名、问题描述、指向 Grafana 仪表盘的链接，以及指向 Microsoft Teams 里某个 wiki 的链接（内含处置说明），」首席架构师 Michael Lerch 说。「结果呢？无论谁当班，都能快速应对出现的问题，解决速度比我们过去能做到的快得多。」

截至 2023 年，团队已将 Grafana 的使用规模扩展到 80 条告警、40 个仪表盘与 60 名活跃用户。在这个过程中，他们也降低了集体的日常压力。「我喜欢每天早上到公司，看看 Grafana 仪表盘显示一切都好，」IT 负责人 Djamel Djedid 说。「你不用翻邮件，也不用祈祷没人给你打电话或 ping 你 —— 你已经知道了。」

%3Aquality(90)%2F&w=3840&q=75)

了解 [DHL 的可观测性栈](https://grafana.com/blog/2023/08/16/reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack/?pg=how-shipping-third-party-logistics-companies-reduce-mttr-and-increase-uptime-with-the-grafana-lgtm-stack&plcmt=in-text)以及它分阶段实施 Grafana 技术栈的做法。

## 顺畅的客户体验

印度数百万消费者依赖 [Blinkit](https://grafana.com/success/blinkit/?pg=blog&plcmt=body-txt)（前身为 Grofers）配送生鲜与日用品。让这家公司如此受欢迎的一个特点是：[Blinkit](https://blinkit.com/) 承诺所有配送都在 10 分钟内完成。

客户满意度不只取决于即时送达 —— Blinkit 也需要让购物者在**下单时**就有顺畅的体验。结账流程中的卡顿会导致购物车被放弃，所以问题必须快速修复以避免销售损失。在把 ELK Stack 换掉（「我们有一半时间都在确保 ELK Stack 正常运行，」Blinkit 工程经理 Vaibhav Krishna 说）改用 Grafana Cloud 之后，Blinkit 持续获得了看清整体可观测性图景所必需的关键数据，而且是实时的。

在 Grafana 中可视化的一个关键数据源是**每分钟客户结账数**，它与 Blinkit 的客户满意度与忠诚度指标直接相关。

「[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 帮我们确保结账流程始终对客户可用，」Krishna 说。「如果没有可用的结账系统，我们就不存在电商平台。」

%3Aquality(90)%2F&w=3840&q=75)

看看 [Grafana Cloud 如何达成 Blinkit 的可观测性目标](https://grafana.com/success/blinkit/?pg=blog&plcmt=body-txt)。

## 自助接入与真实用户监控

作为综合集装箱物流领域的领导者，Maersk 服务着 10 万多家客户，通过海运、港口、空运与陆运运输货物。总体而言，这家公司负责保障全球贸易的 20% 顺畅流动。

Maersk 拥有庞大而复杂的基础设施，并以云优先、技术驱动的方式经营业务。当公司开始现代化其技术版图时，目标是给客户带来更高的可靠性、可见性与敏捷性。其中很重要的一点是让开发者自主选择技术 —— 但这也有代价。由于缺乏全面覆盖，管理各类工具并关联数据「几乎不可能」，Maersk 平台工程总监 Roshith Radhakrishnan 说。

为解决这个问题，Maersk 通过用 Grafana LGTM Stack 构建一个集中式的内部可观测性平台（称为 MOP）来革新其可观测性实践。MOP 为用户提供简便的自助接入，并把可观测性民主化，让整个开发组织中的所有用户都能拿到数据。

但团队还想看到 MOP 的各个功能被如何使用，因此需要一个前端可观测性方案。借助 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt) —— 一个高度可配置的 Web SDK —— Maersk 在不增加额外成本、也不引入新厂商麻烦的情况下，为其平台加上了真实用户监控（RUM）。MOP 现在有模板化（但可自定义）的前端仪表盘，前端用户可以在上面监控页面性能摘要，其中包含 web vitals 与其他指标，例如异常、错误与用户分析数据。

换句话说，「Grafana Labs 救了我们，」Maersk 可观测性平台高级工程经理 Henry Kühl 说。

%3Aquality(90)%2F&w=3840&q=75)

进一步了解 [Maersk 如何用 Grafana LGTM Stack 与 Faro 为其平台服务](https://grafana.com/about/events/observabilitycon/2023/how-maersk-consolidated-observability-with-grafana-lgtm-stack/?pg=how-shipping-third-party-logistics-companies-reduce-mttr-and-increase-uptime-with-the-grafana-lgtm-stack&plcmt=in-text)，以及它如何为所有边缘端点提供可观测性打开了可能性。

下图把三家公司的「改造前痛点 → 用了什么 → 得到什么」串起来：

```
 ┌────────────┬───────────────────────┬──────────────────┬────────────────────┐
 │ 公司        │ 改造前                 │ 采用的方案         │ 结果                │
 ├────────────┼───────────────────────┼──────────────────┼────────────────────┤
 │ DHL Express│ 烟囱式监控，被动救火    │ Grafana + k6     │ 80 告警 / 40 仪表盘 │
 │ 瑞士        │ 定位与解决都慢          │ + Prometheus     │ 60 活跃用户         │
 │            │                       │ + Grafana        │ 告警内含 dashboard  │
 │            │                       │   Alerting       │ 与处置 wiki 链接     │
 ├────────────┼───────────────────────┼──────────────────┼────────────────────┤
 │ Blinkit    │ ELK Stack 维护成本高    │ Grafana Cloud    │ 实时查看每分钟结账数  │
 │            │ 一半时间在保它可用      │ (Grafana + Loki) │ 结账问题快速定位      │
 ├────────────┼───────────────────────┼──────────────────┼────────────────────┤
 │ Maersk     │ 工具分散、数据难关联    │ LGTM Stack 构建  │ 自助接入 + 数据民主化 │
 │            │ 前端体验无可见性        │ 内部平台 MOP     │ + Faro 做 RUM        │
 │            │                       │ + Grafana Faro   │ 模板化前端仪表盘      │
 └────────────┴───────────────────────┴──────────────────┴────────────────────┘
```

三家公司的痛点各异，但共性是：先解决「数据能关联」，再谈「问题能定位」。

> 💡 **译注**：几个术语。**MTTR**（Mean Time To Repair/Recovery）是平均修复时间，注意它和 MTTD（平均发现时间）是两回事 —— 这篇文章里 DHL 的改进其实**同时**压低了这两者（主动监控提前发现问题，告警带 runbook 链接加速修复），而不是只改 MTTR。**3PL** 指第三方物流（third-party logistics），即把仓储、运输等环节外包给专业服务商的商业模式。**RUM**（Real User Monitoring）采集的是真实浏览器里发生的行为与性能数据，与合成监控（synthetic monitoring，如 k6 跑脚本）互补 —— Maersk 用 Faro 做的正是前者。另外注意 **Time Definite International** 是 DHL 的时效性国际快递产品名，属于专有产品名称，不译。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路与仪表盘最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 每年有超过 2.96 亿个包裹通过 DHL 及其高级服务 Time Definite International 在全球运送
- 截至 2023 年，团队已将 Grafana 的使用规模扩展到 80 条告警、40 个仪表盘与 60 名活跃用户
- 让这家公司如此受欢迎的一个特点是：Blinkit 承诺所有配送都在 10 分钟内完成

**行文脉络**

- 主动监控与降低 MTTR
- 顺畅的客户体验
- 自助接入与真实用户监控

*（本段由正文结构与核心要点自动整理。）*
