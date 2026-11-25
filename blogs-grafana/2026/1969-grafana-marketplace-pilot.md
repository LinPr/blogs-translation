# Grafana Marketplace 初探：扩展大帐篷

> 原文标题：An early look at the Grafana Marketplace: Expanding the big tent
> 原文链接：https://grafana.com/blog/grafana-marketplace-pilot/
> 发布日期：2026-04-21

---


## 核心要点

- 兑现这一承诺的方式之一，就是我们超过 300 个 Grafana 插件的庞大生态
- 在 GrafanaCON 2026 开幕主题演讲中宣布的 Grafana Marketplace 目前处于试点阶段
- 许多开发者会继续免费提供插件，我们也致力于同时支持免费与付费模式，确保你拥有最广泛的选择来满足可观测性需求
- 这些插件可能变得关键任务级，此时持续的支持与兼容性就至关重要
- Grafana Marketplace 旨在为独立开发者与伙伴提供一条可持续的路径，在 Grafana 生态中贡献并维护有影响力的插件

## 导读

作为 Grafana Labs 大帐篷（big tent）理念的一部分，我们相信无论你的数据在哪里，你都应该能可视化它。兑现这一承诺的方式之一，就是我们超过 300 个 Grafana 插件的庞大生态。（全文分 2 个小节展开。）

---

这个生态混合了多种[插件类型](https://grafana.com/blog/data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana/?pg=grafana-marketplace-pilot&plcmt=in-text)——数据源、应用和 panel——帮你扩展 Grafana，以新的、有意义的方式可视化数据。这些插件来自 Grafana Labs、我们的商业伙伴以及开源社区。

随着你的可观测性实践不断演进，你常常依赖一组不断增长的插件来触达各种系统与服务中的目标数据。这些插件可能变得关键任务级，此时持续的支持与兼容性就至关重要。

为了支持这些插件持续、可持续地成长，我们推出了 Grafana Marketplace——一个新平台，让独立软件供应商、系统集成商以及 Grafana 社区的开发者可以销售和分发为 Grafana 开发的插件。

在 [GrafanaCON 2026](https://grafana.com/events/grafanacon/?pg=grafana-marketplace-pilot&plcmt=in-text) 开幕主题演讲中宣布的 Grafana Marketplace 目前处于试点阶段。我们邀请广大用户社区帮助我们塑造这个机会，让构建、维护和规模化高质量插件的过程更简单。

## 我们为什么要构建 Grafana Marketplace

Grafana Marketplace 旨在为独立开发者与伙伴提供一条可持续的路径，在 Grafana 生态中贡献并维护有影响力的插件。它建立在我们[现有插件目录](https://grafana.com/grafana/plugins/?pg=grafana-marketplace-pilot&plcmt=in-text)之上，为第三方伙伴与开发者增加了赚取收入的能力，从而进一步支持插件开发。这些付费插件还附带更新与支持的保证，确保你需要的工具长期保持安全可靠。

虽然 Grafana Marketplace 引入了新的付费商业插件，我们要强调：社区与开源插件是——并将永远是——Grafana 的核心部分。这个市场完全是自愿参与的。许多开发者会继续免费提供插件，我们也致力于同时支持免费与付费模式，确保你拥有最广泛的选择来满足可观测性需求。

## 认识 Grafana Marketplace 的创始伙伴

为启动试点阶段，我们与一组精选组织合作，他们用社区最受期待的一些方案为 Grafana Marketplace 铺了底。

### Crest Data

[Crest Data](https://www.crestdata.ai/) 是一家数据与 AI 驱动的技术方案提供商，服务企业与技术创新者在可观测性与网络安全领域的需求。

Crest Data 团队很自豪能把针对多种 IT 与安全平台的高性能原位（in-place）查询能力直接带入 Grafana 生态，包括 Akamai、Dell PowerScale、Fortinet、Meraki、NetApp ONTAP、Proofpoint、Tableau、Zoom 以及 Zscaler（ZIA、ZPA）。

"我们非常期待看到 Grafana 社区利用这些插件释放其 IT 与安全栈的全部潜力，"Crest Data CEO Malhar Shah 说。"我们期待继续合作，支持不断演进的 Grafana Marketplace。"

下图示意 Marketplace 在插件生态中的位置：

```
   ┌─────────────────── Grafana 插件生态（300+）───────────────────┐
   │                                                               │
   │  ① Grafana Labs 官方插件       免费 / 随产品提供              │
   │  ② 社区开源插件                免费，长期存在                 │
   │  ③ 商业伙伴插件                                               │
   │        └─▶ ┌───────────────────────────────────────────────┐  │
   │            │   Grafana Marketplace（pilot，自愿参与）      │  │
   │            │   · ISV / SI / 社区开发者可销售插件           │  │
   │            │   · 付费插件附带更新与支持保证                │  │
   │            │   · 建在现有插件目录之上                      │  │
   │            └───────────────────────────────────────────────┘  │
   │                                                               │
   └───────────────────────────────────────────────────────────────┘
        用户选择：免费插件照旧可用，付费插件多一层 SLA
```

> 💡 **译注**：这篇公告的核心问题是"**谁来维护插件**"，而不是"怎么卖插件"。背景很现实：像 Akamai、NetApp、Zscaler、Tableau 这些系统的数据源插件，社区版往往是一次性提交后就没人管了——API 一升级、Grafana 一大版本更新，插件就烂掉。而企业用户恰恰是那些把这类插件用到生产里的人。Marketplace 的解法是给厂商一条**赚钱的正当理由**，换来"更新与支持保证"。两点值得注意：一是明确表态"**开源与社区插件永远是核心、Marketplace 完全自愿参与**"，这是在安抚社区——Grafana 的护城河本来就是社区插件生态，如果被商业化挤掉就本末倒置了；二是"pilot 阶段"意味着分成比例、审核标准、质量追责这些机制都还没定，现在加入的伙伴其实是在共同定义规则。对使用者的实际影响：以后选插件要看清"是社区维护还是 Marketplace 付费插件"，两者的 SLA 完全不同。

---

## 总结

**关键结论**

- 兑现这一承诺的方式之一，就是我们超过 300 个 Grafana 插件的庞大生态
- 在 GrafanaCON 2026 开幕主题演讲中宣布的 Grafana Marketplace 目前处于试点阶段
- 许多开发者会继续免费提供插件，我们也致力于同时支持免费与付费模式，确保你拥有最广泛的选择来满足可观测性需求

**行文脉络**

- 我们为什么要构建 Grafana Marketplace
- 认识 Grafana Marketplace 的创始伙伴

*（本段由正文结构与核心要点自动整理。）*
