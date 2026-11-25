# Grafana 发布周期：年终更新

> 原文标题：Grafana release cycle: end-of-year update
> 原文链接：https://grafana.com/blog/grafana-release-cycle-end-of-year-update/
> 发布日期：2024-11-09

---


## 核心要点

- 此后我们在各次小版本里改进了数据源与可视化，就在上个月，11.3 发布标志着 Scenes 驱动的仪表盘正式 GA
- 过去，严重漏洞会触发非计划发布，把补丁版本号加一（例如从 10.3.0 到 10.3.1）
- 例如，如果版本从 11.3.0 变成 11.3.1，并没有任何迹象表明这是一次安全修复、bug 修复还是小幅功能更新
- 2024 年 11 月 25 日至 2024 年 12 月 2 日
- 2024 年 12 月 19 日至 2025 年 1 月 2 日

## 导读

此后我们在各次小版本里改进了数据源与可视化，就在上个月，11.3 发布标志着 Scenes 驱动的仪表盘正式 GA；过去，严重漏洞会触发非计划发布，把补丁版本号加一（例如从 10.3.0 到 10.3.1）；例如，如果版本从 11.3.0 变成 11.3.1，并没有任何迹象表明这是一次安全修复、bug 修复还是小幅功能更新。全文分 3 个小节展开。

---

> 注意：截至 2025 年 2 月 20 日，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

对 Grafana 来说又是重要的一年。4 月，我们在 [GrafanaCon 2024](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=grafana-release-cycle-end-of-year-update&plcmt=in-text) 上发布了 Grafana 11.0，其中带来了 Explore Metrics 的无查询（queryless）体验，以及用 Canvas 面板做自定义可视化。此后我们在各次小版本里改进了数据源与可视化，就在上个月，11.3 发布[标志着 Scenes 驱动的仪表盘正式 GA](https://grafana.com/blog/2024/10/23/grafana-11.3-release-all-the-new-features/?pg=grafana-release-cycle-end-of-year-update&plcmt=in-text)。

现在，临近年底，我们为你带来一些重要的 Grafana 发布更新，包括一个全新的、专门讲 Grafana 发布相关事务的[文档首页](https://grafana.com/docs/grafana/next/upgrade-guide/when-to-upgrade/?pg=blog&plcmt=body-txt)！

## Grafana 假日季发布冻结

每年 Grafana 会实行两次发布冻结以配合假日季。今年的冻结安排如下：

**冻结日期：**

- 2024 年 11 月 25 日至 2024 年 12 月 2 日
- 2024 年 12 月 19 日至 2025 年 1 月 2 日

**受影响产品：**

- Grafana Cloud 中的 Grafana
- Grafana OSS
- Grafana Enterprise
- Grafana query service
- 多租户数据源服务

在这些时间段内不会执行任何计划内发布。不过这并不适用于运营事故或安全事件过程中可能需要的变更。

## Grafana 安全发布：改进版本命名约定

我们增强了安全发布版本的命名约定，让你更容易把安全发布与标准补丁发布清楚地区分开。

过去，严重漏洞会触发非计划发布，把补丁版本号加一（例如从 10.3.0 到 10.3.1）。但我们发现这些发布的命名约定并没有清楚地传达更新的性质。例如，如果版本从 11.3.0 变成 11.3.1，并没有任何迹象表明这是一次安全修复、bug 修复还是小幅功能更新。这种不清晰导致了人们对更新紧迫性和性质的困惑。

我们的新做法直接解决了这个问题。今后，安全发布会在版本号后追加「+security」，表示该发布是标明的版本**加上**安全修复。

**举例**：一个名为「11.2.3+security-01」的发布，内容就是 11.2.3 所发布的东西**加上**标示的安全修复。一旦发布，该安全修复也会自动包含在受影响版本未来的所有发布中。

这一命名约定应能让辨认安全更新及其所基于的 Grafana 版本变得更容易，从而更好地理解每次发布的重要性和紧迫性。

## 发布信息现已纳入 Grafana 文档

博客很好——它为我们提供了一个空间，传达关于 Grafana Enterprise 与 Grafana OSS 发布你需要知道的一切。但博客来了又去。所以，为了进一步改善你对这些信息的访问，现在你可以在文档中「Upgrade Grafana」章节下的[「Upgrade Strategies」](https://grafana.com/docs/grafana/next/upgrade-guide/when-to-upgrade/?pg=blog&plcmt=body-txt)里找到发布日程、信息和更新（包括本文这样的内容）。

我们希望这能进一步加深你对 Grafana 发布的了解。感谢你，Grafana 团队祝你节日快乐！

下图示意一年中的发布节奏与两次冻结窗口：

```
  2024
  11月                          12月                        2025
  │                             │                            │
  ├── 11.3.x ──▶ ██████████ ──▶ ├── 常规发布 ──▶ ██████████ ──▶ ├── 恢复
  │              冻结①           │                冻结②          │
  │        (11/25 - 12/2)        │          (12/19 - 1/2)       │
  │                             │                            │
  └─ 安全事件驱动的非常规发布不受冻结限制 ──────────────────────────▶

  版本号语义：
   11.3.0   ── 常规 minor
   11.3.1   ── 常规 patch（性质不明，旧命名问题）
   11.2.3+security-01 ── 11.2.3 的内容 + 该安全修复
```

> 💡 **译注**：`+security` 这类后缀在语义化版本（SemVer）里属于「构建元数据」（build metadata），按规范不参与版本优先级比较——也就是说 `11.2.3+security-01` 与 `11.2.3` 在 SemVer 排序上是等价的。这正是 Grafana 想要的效果：它明确表达「这是 11.2.3 加一个修复」，而不是一个更高的版本线。升级时需要留意的实践含义是：不要把 `+security` 当成新功能版本，它不会带来任何功能变更，但应当尽快应用。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 此后我们在各次小版本里改进了数据源与可视化，就在上个月，11.3 发布标志着 Scenes 驱动的仪表盘正式 GA
- 过去，严重漏洞会触发非计划发布，把补丁版本号加一（例如从 10.3.0 到 10.3.1）
- 例如，如果版本从 11.3.0 变成 11.3.1，并没有任何迹象表明这是一次安全修复、bug 修复还是小幅功能更新

**行文脉络**

- Grafana 假日季发布冻结
- Grafana 安全发布：改进版本命名约定
- 发布信息现已纳入 Grafana 文档

*（本段由正文结构与核心要点自动整理。）*
