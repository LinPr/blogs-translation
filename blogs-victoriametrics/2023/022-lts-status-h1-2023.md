# VictoriaMetrics 长期支持（LTS）：承诺、当前与下一个 LTS 版本

> 原文标题：VictoriaMetrics Long-Term Support (LTS): Commitment, Current and Next LTS Versions
> 原文链接：https://victoriametrics.com/blog/lts-status-h1-2023/
> 发布日期：2023-02-17

---


## 核心要点

- 在接下来的 6 个月里，v1.87.x 与 v1.79.x 都会接收 bug 修复
- 并且每 6 个月把某个版本标记为 LTS
- LTS 版本之间有 6 个月重叠期，为升级到下一个 LTS 版本留出足够时间
- v1.79.x 系列将在 2023 年 7 月之后停止接收新的 bug 修复
- 它将接收 bug 修复直至 2024 年 1 月

## 导读

[](https://victoriametrics.com/blog/lts-status-h1-2023/roadmap1.webp)（全文分 4 个小节展开。）

---

VictoriaMetrics 一直在改进，频繁的更新带来新特性、性能提升与 bug 修复，这些都列在 [CHANGELOG 页面](https://docs.victoriametrics.com/victoriametrics/changelog/)。我们通常至少每月发布一次。所有新特性与 bug 修复都进入最新版本，因此我们建议[定期把 VictoriaMetrics 组件升级到最新可用版本](https://docs.victoriametrics.com/victoriametrics/#how-to-upgrade-victoriametrics)。但最新版本也可能在最新特性中带有 bug。因此我们决定在常规版本之上开始发布[长期支持版本（LTS）](https://en.wikipedia.org/wiki/Long-term_support)，它们只包含 bug 修复，不包含新特性与性能改进。

> 💡 **译注**：这里说的「LTS 只含 bug 修复」是它的核心约定——LTS 分支不发新特性，所以升级到 LTS 的新补丁版本时行为变化极小，风险可控。这正是「偏好稳定而非新特性」的用户所需要的：他们可以长期停在 LTS 线上，只吸收关键修复。与之配套的是 6 个月的版本重叠期（新旧 LTS 同时收修复），保证升级窗口足够宽。

## **我们的承诺**

我们承诺为每个 LTS 版本提供一年支持，并且每 6 个月把某个版本标记为 LTS。

这让偏好稳定性、不急于追新特性与性能改进的用户可以停留在 LTS 版本上。LTS 版本之间有 6 个月重叠期，为升级到下一个 LTS 版本留出足够时间。

## **当前 LTS 版本：v1.79.x**

2022 年 7 月我们切出了 LTS 版本，即 v1.79.x。这个版本在 Github 上被显式标记为 LTS，其最新版本是 [v1.79.8](https://docs.victoriametrics.com/victoriametrics/changelog/#v1798)。该版本包含了 [CHANGELOG](https://docs.victoriametrics.com/victoriametrics/changelog/) 中列出的后续版本里所有重要的 bug 修复。

v1.79.x 系列将在 2023 年 7 月之后停止接收新的 bug 修复。

## **下一个 LTS 版本：v1.87.x**

我们准备把 v1.87.x 标记为下一个 LTS，它将接收 bug 修复直至 2024 年 1 月。在接下来的 6 个月里，v1.87.x 与 v1.79.x 都会接收 bug 修复。

## **从 v1.79.x 升级到 v1.87.x**

建议在升级前阅读这两个版本之间的 [CHANGELOG](https://docs.victoriametrics.com/victoriametrics/changelog/)，以便对新特性或问题有所准备。按照[这些文档](https://docs.victoriametrics.com/victoriametrics/#how-to-upgrade-victoriametrics)，从 v1.79.x 升级到 v1.87.x 是没问题的。如果你要升级 VictoriaMetrics 集群，请阅读[这些文档](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#updating--reconfiguring-cluster-nodes)。万一出现罕见问题，从 v1.87.x 降级回 v1.79.x 也是可以的。

我们建议同步升级 VictoriaMetrics 组件的 [Grafana 仪表盘](https://docs.victoriametrics.com/victoriametrics/#monitoring)与[告警规则](https://docs.victoriametrics.com/victoriametrics/#monitoring)，因为它们每个版本都包含各种改进。

下图示意 LTS 版本的支持窗口与重叠关系：

```
        2022                              2023                        2024
   7月   10月   1月    4月    7月    10月   1月    4月    7月    10月   1月
    │     │     │     │     │     │     │     │     │     │     │
    ▼           ▼           ▼                                          
  ┌───────────────────────────────────────┐
  │  v1.79.x  LTS（当前）                  │  支持至 2023-07
  │  最新: v1.79.8                        │
  └───────────────────────────────────────┘
                ┌───────────────────────────────────────┐
                │  v1.87.x  LTS（下一个）                │  支持至 2024-01
                └───────────────────────────────────────┘
                │◀──── 6 个月重叠期 ────▶│
                两个 LTS 同时接收 bug 修复

  规则：每 6 个月标记一个新 LTS，每个 LTS 支持 1 年
```

---

## 总结

**关键结论**

- 在接下来的 6 个月里，v1.87.x 与 v1.79.x 都会接收 bug 修复
- 并且每 6 个月把某个版本标记为 LTS
- LTS 版本之间有 6 个月重叠期，为升级到下一个 LTS 版本留出足够时间

**行文脉络**

- **我们的承诺**
- **当前 LTS 版本：v1.79.x**
- **下一个 LTS 版本：v1.87.x**
- **从 v1.79.x 升级到 v1.87.x**

*（本段由正文结构与核心要点自动整理。）*
