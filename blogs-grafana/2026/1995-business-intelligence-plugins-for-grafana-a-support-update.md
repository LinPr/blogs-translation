# Grafana 的商业智能插件：支持更新

> 原文标题：Business intelligence plugins for Grafana: A support update
> 原文链接：https://grafana.com/blog/business-intelligence-plugins-for-grafana-a-support-update/
> 发布日期：2026-07-09

---


## 核心要点

- 兼容性：插件已更新到与 Grafana 13 和 React 19 兼容——维护窗口的核心工程工作已基本完成
- 今年 1 月，我们宣布 Grafana Labs 接管了由 Volkov Labs 创建的商业智能（BI）插件的维护工作，并承诺了六个月的维护期
- 今天我们要分享一个更新：我们将把维护承诺延长到 2026 年底
- 2025 年 9 月，我们的长期合作伙伴 Volkov Labs 宣布被收购
- 鉴于这一消息，我们在 2026 年 1 月承诺接手其广受欢迎的 BI 插件套件的维护与开发，以确保 Grafana 社区的连续性

## 导读

今年 1 月，我们[宣布 Grafana Labs](https://grafana.com/blog/business-intelligence-plugins-for-grafana-whats-next/?pg=business-intelligence-plugins-for-grafana-a-support-update&plcmt=in-text) 接管了由 Volkov Labs 创建的商业智能（BI）插件的维护工作，并承诺了六个月的维护期。（全文分 2 个小节展开。）

---

今天我们要分享一个更新：**我们将把维护承诺延长到 2026 年底**。正如今年早些时候宣布的那样，该承诺包括保持与近期 Grafana 版本的兼容性，同时以尽力而为（best-effort）的方式处理 bug 修复、安全更新与社区贡献。

我们希望坦诚说明为什么延长维护期、过去几个月我们学到了什么，以及我们对后续支持方式的思考。

## 简单回顾——以及现状

2025 年 9 月，我们的长期合作伙伴 Volkov Labs 宣布被收购。鉴于这一消息，我们在 2026 年 1 月承诺接手其广受欢迎的 [BI 插件套件](https://grafana.com/grafana/plugins/all-plugins/?search=Volkov&pg=business-intelligence-plugins-for-grafana-whats-next&plcmt=in-text)的维护与开发，以确保 Grafana 社区的连续性。

自那以来，我们在 1 月列出的优先事项上取得了显著进展：

- **兼容性**：插件已更新到与 [Grafana 13](https://grafana.com/blog/grafana-13-release-all-the-latest-features/?pg=business-intelligence-plugins-for-grafana-a-support-update&plcmt=in-text) 和 [React 19](https://grafana.com/blog/react-19-is-coming-to-grafana-what-plugin-developers-need-to-know/?pg=business-intelligence-plugins-for-grafana-a-support-update&plcmt=in-text) 兼容——维护窗口的核心工程工作已基本完成。
- **bug 修复与社区 PR**：我们持续以尽力而为的方式分诊 issue 并评审社区贡献。
- **安全**：我们持续监控并响应第一方与第三方漏洞。

## 我们从你那里听到的

过去几周，我们一直在直接与依赖这些插件的客户和解决方案架构师会面。目标很简单：在对其未来做出任何决定之前，先理解你们*如何*以及*为什么*使用它们。

我们了解到的情况确实很有价值。许多组织使用 **[Business Charts](https://github.com/grafana/business-charts)**、**[Business Variable](https://github.com/grafana/business-variable)** 与 **[Business Text](https://grafana.com/grafana/plugins/marcusolsson-dynamictext-panel/?pg=business-intelligence-plugins-for-grafana-a-support-update&plcmt=in-text)** 这样的插件，去做核心 Grafana panel 做不到的事，构建高度专门化、面向特定角色的可视化，贴合行业垂直领域、专有数据，甚至定制的物理环境（想象一下为"从房间另一头看大屏也能读清"而设计的 dashboard）。

下图示意这批 BI 插件在 Grafana 中的定位：

```
   Grafana 核心 panel                    Volkov Labs BI 插件
   ┌──────────────────────────┐        ┌──────────────────────────────┐
   │ Time series / Stat / Gauge│        │ Business Charts（ECharts 驱动）│
   │ Table / Text / Bar gauge  │  扩展  │  高度定制的图表/可视化       │
   │ ……通用可视化能力         │───────▶│ Business Variable            │
   │                          │        │  联动变量与筛选             │
   └──────────────────────────┘        │ Business Text（动态文本）    │
                                       │  大屏可读、行业垂直定制      │
                                       └──────────────────────────────┘

   维护方变更时间线
   2025/09  Volkov Labs 宣布被收购
   2026/01  Grafana Labs 接手维护，承诺 6 个月
   2026/07  延长维护至 2026 年底（本公告）
```

> 💡 **译注**：这类"接手社区插件"的公告里，最要看清的是**承诺的边界**：文中反复出现 "best-effort basis"（尽力而为），且明确维护内容只有三条——保持与新版本 Grafana 的兼容、修 bug、处理安全更新。这**不等于功能开发**，也不等于"长期承诺"。对比一下时间线就明白分量：2025 年 9 月 Volkov Labs 被收购 → 2026 年 1 月承诺 6 个月 → 2026 年 7 月延长到年底。也就是说这是一次次短期续期，而不是永久接管的表态，重度依赖这些插件（尤其是 Business Charts 这类 ECharts 驱动的图表）的团队应当按"上游可能最终停止演进"来做规划，比如评估核心 panel 能否覆盖、或考虑把关键可视化迁到官方支持的路径上。另一方面，"我们从你那里听到的"这段其实透露了延长的真实原因：这些插件被用于核心 panel 无法覆盖的场景（行业垂直的专有可视化、大屏远距离可读），如果直接停掉会伤到实际生产。想要影响它的未来，去 GitHub 仓库提 issue/PR 以及直接联系 Grafana 表达使用场景，是当下最有效的动作。

---

## 总结

**关键结论**

- 兼容性：插件已更新到与 Grafana 13 和 React 19 兼容——维护窗口的核心工程工作已基本完成
- 今年 1 月，我们宣布 Grafana Labs 接管了由 Volkov Labs 创建的商业智能（BI）插件的维护工作，并承诺了六个月的维护期
- 今天我们要分享一个更新：我们将把维护承诺延长到 2026 年底

**行文脉络**

- 简单回顾——以及现状
- 我们从你那里听到的

*（本段由正文结构与核心要点自动整理。）*
