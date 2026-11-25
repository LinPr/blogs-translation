# 给购物车加上可观测性：线上零售商 ASOS 如何用 Grafana Cloud 降低 MTTR

> 原文标题：Add observability to cart: How online retailer ASOS reduces MTTR with Grafana Cloud
> 原文链接：https://grafana.com/blog/add-observability-to-cart-how-online-retailer-asos-reduces-mttr-with-grafana-cloud/
> 发布日期：2024-12-31

---


## 核心要点

- 每年有超过 2000 万顾客来到这家英国线上零售商，把商品加进数字购物车，他们期待在浏览和结账时获得丝滑的线上体验
- 大约 10 年前，「可观测性作为一个概念还不存在
- 大约还有 800 位 ASOS 工程师在使用 Grafana，他们可以为这话背书
- 借助 Grafana Cloud，ASOS 能够持续提供这样的体验
- 鉴于 Grafana 带来的直接收益，ASOS 对这个开源工具的采用迅速扩大

## 导读

喜欢朋友在 ASOS 上的穿搭？那很可能有 Grafana Cloud 的一份功劳。

---

每年有超过 2000 万顾客来到这家英国线上零售商，把商品加进数字购物车，他们期待在浏览和结账时获得丝滑的线上体验。借助 Grafana Cloud，ASOS 能够持续提供这样的体验。

「我们为许多面向客户的旅程都设置了告警，」ASOS 首席主任工程师（Lead Principal Engineer）Dylan Morley 说。「一旦哪里出问题，我们几乎立刻就能知道。」

但情况并非一直如此。大约 10 年前，「可观测性作为一个概念还不存在。数据是散落的，很难找到你需要的东西，」Morley 说。没有集中的数据存储，「出了事件，你得自己去把所有想要的信息找出来。」

为了缓解这种压力，ASOS 在 2017 年开始使用 Grafana OSS，很大程度上是因为 Grafana Labs 的「大帐篷」哲学——它让组织自选工具，并把所有分散的数据汇集到一个动态 dashboard 中。

有了不断增长的 [100 多个 Grafana 插件](https://grafana.com/grafana/plugins/all-plugins/?pg=blog&plcmt=body-txt)目录和用于监控第三方工具的 [65 多个 Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/?pg=blog&plcmt=body-txt)，「Grafana 提供的数据源模型意味着，我们可以把来自任意数据源的任意数据，与我们已有的遥测数据快速画在一起，」Morley 说。「这给了我们一个整体视图，从用户视角理解我们的系统。」

鉴于 Grafana 带来的直接收益，ASOS 对这个开源工具的采用迅速扩大。到 2022 年，团队迁到了全托管的 Grafana Cloud 平台，从而不必再自行更新维护 Grafana，可以把精力放在扩展可观测性战略、并投入到 [Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt) 和 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 等其他 Grafana Cloud 工具上。

能够使用 [Grafana Enterprise 插件](https://grafana.com/docs/plugins/?pg=blog&plcmt=body-txt)是迁到 Grafana Cloud 的另一个关键收益。

「我们自己跑 Grafana 的时候，需要查询 New Relic 和 ServiceNow，所以自建了一些插件——但那带来了维护开销，」Morley 说。「Enterprise 插件的好处之一是，我们可以把（现有插件）弃用，直接利用 Grafana Cloud 提供的能力，需要自己拥有和维护的代码更少了。」

现在问题发生时，「所有监控集中在一处很有帮助，」ASOS 站点可靠性工程师 Fahri Ulucay 说。「我们有高层级的 dashboard。如果在上面看到某个指标在波动，大家可以一起进 Grafana 放大、看细节，这有助于更快定位（问题），也就能更快解决。」

> *「当我们的 SLO 或错误预算亮红灯时，我们知道那是真问题……我们对所用指标能准确反映和描述 ASOS 所依赖的系统，有了强得多的信心。」*
>
> *—— Adam Watson，首席站点可靠性工程师*

听起来好得不像真的？大约还有 800 位 ASOS 工程师在使用 Grafana，他们可以为这话背书。

「SRE 里我们其实有不少工具，也希望人们在平台上用起来，但我从没见过有人对 Grafana 有意见，」首席站点可靠性工程师 Adam Watson 说。「我得说 Grafana 的好处之一是，它从来不是障碍。」

因此，「我们准备得更充分、也更有信心，」Watson 继续说。「我们不仅明白哪些指标对我们最重要，也明白它们在我们所支持的系统与服务的整体图景中处在什么位置。」

下图概括了 ASOS 的可观测性演进路径：

```
  2017 之前              2017                2022 之后
 ┌──────────────┐    ┌──────────────┐    ┌────────────────────────┐
 │ 无集中数据存储│    │ Grafana OSS  │    │ Grafana Cloud（全托管）│
 │ 数据散落各处 │───▶│ 统一 dashboard│───▶│ ┌────────┐ ┌─────────┐ │
 │ 事件时人工翻 │    │ 大帐篷：自选 │    │ │ SLO    │ │ K8s     │ │
 │ 找信息       │    │ 数据源与插件 │    │ │ 错误预算│ │Monitor  │ │
 └──────────────┘    └──────────────┘    │ └────────┘ └─────────┘ │
                                          │ ┌────────────────────┐ │
                                          │ │ Enterprise 插件    │ │
                                          │ │ New Relic/ServiceNow│ │
                                          │ │ 替代自研，减少维护 │ │
                                          │ └────────────────────┘ │
                                          └────────────────────────┘
                                           约 800 位工程师使用
                                           面向客户的旅程全部告警覆盖
```

想进一步了解 ASOS 的可观测性栈、以及 Grafana Cloud 如何降低 MTTR 和整体成本，请看 [ASOS 客户案例](https://grafana.com/success/asos/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这个案例里最值得借鉴的决策是「为了少维护代码而购买 Enterprise 插件」——ASOS 自己写了 New Relic 和 ServiceNow 的插件，功能上能跑，但每次 Grafana 升级、每次上游 API 变化都要跟着改，维护成本被低估了。用一个托管平台的现成插件替换自研插件，表面上是多了一笔订阅费，实际是把「持续的、不可预测的维护负担」换成了「固定的、可预算的支出」。另外注意 2017 到 2022 之间的路径选择：先上 OSS 建立使用习惯和数据源模型，成熟后再迁托管版——这种「先自建验证价值、再托管换取规模」的顺序，比一开始就买 SaaS 更容易获得团队认同。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 每年有超过 2000 万顾客来到这家英国线上零售商，把商品加进数字购物车，他们期待在浏览和结账时获得丝滑的线上体验
- 大约 10 年前，「可观测性作为一个概念还不存在
- 大约还有 800 位 ASOS 工程师在使用 Grafana，他们可以为这话背书

*（本段由正文结构与核心要点自动整理。）*
