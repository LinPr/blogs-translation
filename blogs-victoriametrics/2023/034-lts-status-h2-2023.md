# VictoriaMetrics 长期支持（LTS）：现状

> 原文标题：VictoriaMetrics Long-Term Support (LTS): Current State
> 原文链接：https://victoriametrics.com/blog/lts-status-h2-2023/
> 发布日期：2023-10-15

---


## 核心要点

- 对 v1.79.14 的支持已于 2024 年 7 月结束
- 如果你仍在使用 v1.79.14，我们建议升级到较新的版本
- 上一个 LTS 版本 v1.87.x 将继续接收 bug 修复，直到 2023 年 1 月
- 但请注意，在 v1.87.x 与 v1.93.x 之间引入了一些 non-backward compatible 变更
- 如果在使用 v1.93.x 时遇到任何问题，我们建议回退到 v1.91.3

## 导读

[](https://victoriametrics.com/blog/lts-status-h2-2023/lts-state-h2-2023.webp)VictoriaMetrics LTS 版本的状态（全文分 4 个小节展开。）

---

我们每月多次发布 VictoriaMetrics，其中至少包含一次重要更新。然而，由于这些新版本常常引入新特性，它们可能不够稳定。这就是我们还会在常规版本之外定期发布[长期支持版本（LTS）](https://en.wikipedia.org/wiki/Long-term_support)的原因。这些 LTS 版本只专注于 bug 修复，不含新特性与性能改进。

我们[承诺](https://victoriametrics.com/blog/lts-status-h1-2023/)每六个月发布一次 LTS 版本，并支持它们一年。让我概述 LTS 版本最近的变更。

> 💡 **译注**：LTS 的运作方式与常规版本的关键差别，在于「**只修 bug、不加特性**」这条约束。常规版本为了保持向前推进，每次都会带新特性与性能改进，但这些改动同时也带来行为变更的风险；LTS 分支则是从某个常规版本切出来后，只接受 bugfix 回移植，因此它的行为在一年支持期内高度可预测。这也解释了本文的升级建议逻辑：v1.87.x → v1.93.x 之间跨越了几十个常规版本，累积了若干 non-backward compatible 变更，所以必须翻 CHANGELOG；而 v1.93.x 中出现问题时回退到 v1.91.3，是因为 LTS 分支之间不保证平滑回退。

## **LTS 版本：v1.79.x。已废弃**

我们最初于 2022 年 7 月发布此版本，对 v1.79.14 的支持已于 2024 年 7 月结束。

如果你仍在使用 v1.79.14，我们建议升级到较新的版本。

## **上一个 LTS 版本：v1.87.x**

上一个 LTS 版本 [v1.87.x](https://docs.victoriametrics.com/victoriametrics/changelog/#v1879) 将继续接收 bug 修复，直到 2023 年 1 月。

## **当前 LTS 版本：v1.93.x**

VictoriaMetrics 最新的 [LTS 版本](https://docs.victoriametrics.com/victoriametrics/changelog/#v1935)相比 1.87.x 带来了大量性能改进与特性。

我们将继续支持它直到 2024 年 7 月。

## **从 v1.87.x 升级到 v1.93.x**

我们建议在执行升级前先审阅这些版本之间的 [CHANGELOG](https://docs.victoriametrics.com/victoriametrics/changelog/)，以便对新特性或潜在问题有所准备。你可以按[这些文档](https://docs.victoriametrics.com/victoriametrics/#how-to-upgrade-victoriametrics)中的指南从 v1.87.x 升级到 v1.93.x。如果你计划升级 VictoriaMetrics 集群，请参阅[这些说明](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#updating--reconfiguring-cluster-nodes)。

1.93.x 版本已经过充分测试，并被许多人在生产中使用。但请注意，在 v1.87.x 与 v1.93.x 之间引入了一些 non-backward compatible 变更。如果在使用 v1.93.x 时遇到任何问题，我们建议回退到 v1.91.3。

我们强烈建议升级你的 [Grafana dashboard](https://docs.victoriametrics.com/victoriametrics/#monitoring) 与[告警规则](https://docs.victoriametrics.com/victoriametrics/#monitoring)或 VictoriaMetrics 组件，因为每个版本都包含各种改进。

下图示意 LTS 版本的发布节奏与支持窗口：

```
   2022                               2023                                2024
   Q3    Q4    Q1    Q2    Q3    Q4    Q1    Q2    Q3    Q4    Q1    Q2    Q3
   │     │     │     │     │     │     │     │     │     │     │     │     │
   ▼
   ┌─────────────────────────────────────────────────────────────────┐
   │ v1.79.x  (2022-07 发布)                                         │
   │ 支持至 2024-07                              已废弃 ✗             │
   └─────────────────────────────────────────────────────────────────┘

               ▼
               ┌─────────────────────────────────────────────┐
               │ v1.87.x  (上一个 LTS)                       │
               │ 支持至 2023-01（原文如此）                  │
               └─────────────────────────────────────────────┘

                                       ▼
                                       ┌───────────────────────────────┐
                                       │ v1.93.x  (当前 LTS)           │
                                       │ 支持至 2024-07                │
                                       └───────────────────────────────┘

   发布节奏：每 6 个月一个 LTS，每个 LTS 支持 1 年 → 任意时刻有 2 个 LTS 重叠
   ┌──────────────┐
   │  LTS N       │
   └──────┬───────┴──────────┐
          │ 支持期 1 年       │
          └──────────┬────────┘
                     └──────────────┐
   ┌──────────────────────────────┐ │
   │  LTS N+1（6 个月后发布）      │◀┘
   └──────────────────────────────┘
```

---

## 总结

**关键结论**

- 对 v1.79.14 的支持已于 2024 年 7 月结束
- 如果你仍在使用 v1.79.14，我们建议升级到较新的版本
- 上一个 LTS 版本 v1.87.x 将继续接收 bug 修复，直到 2023 年 1 月

**行文脉络**

- **LTS 版本：v1.79.x。已废弃**
- **上一个 LTS 版本：v1.87.x**
- **当前 LTS 版本：v1.93.x**
- **从 v1.87.x 升级到 v1.93.x**

*（本段由正文结构与核心要点自动整理。）*
