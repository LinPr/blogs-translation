# Grafana 13.2 发布：更轻松地查询和探索你的数据

> 原文标题：Grafana 13.2 release: easier ways to query and explore your data
> 原文链接：https://grafana.com/blog/grafana-13-2-release-all-the-latest-features/
> 发布日期：2026-08-20

---


## 核心要点

- 今天就下载 Grafana 13.2，或注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费层以及面向各种用例的方案
- Grafana 13.2 的完整更新列表，请看我们的 What's New 文档
- 而你的热情与投入激励着 Grafana Labs 不断创新并提升 Grafana 平台
- 下图示意本次发布的三项主要能力变化
- 重新设计的 query variable 编辑器：用重新设计的编辑器体验更轻松地创建 query variable

## 导读

它仍然会展示你最近和收藏的 dashboard，但现在还会高亮正在触发的告警，帮你更快采取行动。如果你安装并启用了 Grafana Assistant，还可以直接从首页与 Assistant 开始一次对话。（全文分 4 个小节展开。）

---

### 数据源、数据可视化及其它更新

- **[Workload Identity Federation 支持](https://grafana.com/whats-new/2026-06-24-google-workload-identity-federation-for-bigquery-and-google-cloud-monitoring/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)** **BigQuery 与 Google Cloud Monitoring 数据源**：用安全、短时效的凭据连接 BigQuery 与 Google Cloud Monitoring。
- **[重新设计的 query variable 编辑器](https://grafana.com/whats-new/2026-07-13-create-query-variables-more-easily-with-the-redesigned-editor/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)**：用重新设计的编辑器体验更轻松地创建 query variable。
- **[Dashboard 多选分组](https://grafana.com/whats-new/2026-07-08-organize-dashboards-faster-with-multi-select-grouping/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)**：一次选中多个 panel 并立即把它们归组为一行（row）或一个标签页（tab），让重构 dashboard 变得容易。

……还有更多。Grafana 13.2 的完整更新列表，请看我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13-2/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)。

## 进一步了解 Grafana

关于 Grafana 全部新特性的深入列表，请看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)、[Grafana changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13-2/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)。分享你对新特性的使用体验、讨论最佳实践，并探索把这些更新融入你工作流的创意方式。你的洞见与用例对丰富 Grafana 生态极其宝贵。

## 升级到 Grafana 13.2

今天就[下载 Grafana 13.2](https://grafana.com/grafana/download/13.2.0?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)，或注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费层以及面向各种用例的方案。今天就注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)也提供分步说明，帮助想从更早版本升级的用户确保平滑过渡。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-13-2-release-all-the-latest-features&plcmt=in-text)致以衷心感谢！

你的贡献——从 pull request 到宝贵的反馈——对持续增强 Grafana 至关重要。而你的热情与投入激励着 Grafana Labs 不断创新并提升 Grafana 平台。

下图示意本次发布的三项主要能力变化：

```
   ┌────────────────────────────────────────────────────────────┐
   │ 首页（Home）                                               │
   │   最近使用的 dashboard / 收藏的 dashboard                  │
   │   ＋ 正在触发的告警（高亮，便于快速行动）                  │
   │   ＋ 若已启用 Assistant → 直接从首页开启对话               │
   └────────────────────────────────────────────────────────────┘

   ┌────────────────────────────────────────────────────────────┐
   │ 数据源                                                     │
   │   BigQuery / Google Cloud Monitoring                       │
   │     → Workload Identity Federation                        │
   │     → 短时效凭据，替代长期静态密钥                         │
   └────────────────────────────────────────────────────────────┘

   ┌──────────────────────────┬─────────────────────────────────┐
   │ 查询变量                  │ Dashboard 编辑                  │
   │ 重新设计的编辑器          │ 多选 panel → 一键归组           │
   │ 创建 query variable       │  → row 或 tab                   │
   │ 更轻松                    │  → 快速重构 dashboard 结构      │
   └──────────────────────────┴─────────────────────────────────┘
```

> 💡 **译注**：这是典型的版本发布公告，但要留意三处信息密度的差异。第一，**Workload Identity Federation（WIF）** 这一项技术含量最高：它让 Grafana 用云端签发的短时效身份令牌去访问 BigQuery / Google Cloud Monitoring，而不是存放长期有效的 service account 密钥。这对受审计约束的企业是刚需，因为静态密钥一旦泄漏就是永久风险，而 WIF 的令牌几分钟就过期。第二，**首页展示"正在触发的告警"** 这个改动看似小，实际是把 Grafana 首页从"导航页"往"值班入口"的方向推——值班工程师打开 Grafana 的第一诉求往往是"现在有什么坏了"，而不是"我上次看了哪些 dashboard"。第三，**panel 多选归组为 row / tab** 是纯粹的编辑效率改进，但对手工维护大型 dashboard 的团队收益很直接：以前重组布局要逐个拖动，现在可以框选批量操作。另外注意文中"sign up for Grafana Cloud, which offers an **actually useful** forever-free tier"里的 "actually useful" 是 Grafana 一贯的营销措辞（暗讽别家免费层名不副实），译文保留了这个语气。

---

## 总结

**关键结论**

- 今天就下载 Grafana 13.2，或注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费层以及面向各种用例的方案
- Grafana 13.2 的完整更新列表，请看我们的 What's New 文档
- 而你的热情与投入激励着 Grafana Labs 不断创新并提升 Grafana 平台

**行文脉络**

- 进一步了解 Grafana
- 加入 Grafana Labs 社区
- 升级到 Grafana 13.2
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
