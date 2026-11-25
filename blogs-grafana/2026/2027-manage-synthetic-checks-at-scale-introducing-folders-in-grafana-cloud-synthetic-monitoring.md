# 规模化地管理 synthetic check：Grafana Cloud Synthetic Monitoring 中的文件夹

> 原文标题：Manage synthetic checks at scale: Introducing folders in Grafana Cloud Synthetic Monitoring
> 原文链接：https://grafana.com/blog/manage-synthetic-checks-at-scale-introducing-folders-in-grafana-cloud-synthetic-monitoring/
> 发布日期：2026-10-07

---


## 核心要点

- 但随着你的 Synthetic Monitoring 配置增长，一个一个管理 check 的过程不再可扩展
- 通过 API 或 Terraform 创建但未指定文件夹的 check 会被存放在默认文件夹里
- 更快找到你需要的 check：按文件夹浏览分组后的 check，而不是扫一个扁平列表，只展开你关心的那些文件夹
- 把相关 check 作为一组管理：在一次操作中对一个文件夹里的每个 check 启用、禁用、移动或删除。这在维护窗口或环境清理期间管理 check 时非常理想
- 给团队更清晰的归属：把 Grafana Cloud 文件夹权限与 Synthetic Monitoring 角色结合，让每个团队管理自己文件夹里的 check

## 导读

但随着你的 Synthetic Monitoring 配置增长，一个一个管理 check 的过程不再可扩展；通过 API 或 Terraform 创建但未指定文件夹的 check 会被存放在默认文件夹里；更快找到你需要的 check：按文件夹浏览分组后的 check，而不是扫一个扁平列表，只展开你关心的那些文件夹。全文分 2 个小节展开。

---

## Synthetic Monitoring 中文件夹的好处

Grafana Cloud Synthetic Monitoring 是一个黑盒监控方案，让你通过从全球各地 probe 位置运行 check 来主动评估系统可靠性与性能。你可以设置[不同类型的 check](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/create-checks/checks/?pg=manage-synthetic-checks-at-scale-introducing-folders-in-grafana-cloud-synthetic-monitoring&plcmt=in-text#choose-a-check-type)，包括 ping check、browser check、scripted check、DNS check 与 HTTP check，以在各种网络层次上验证系统性能。

但随着你的 Synthetic Monitoring 配置增长，一个一个管理 check 的过程不再可扩展。你可能对同一个服务有几十个 check、有面向生产与预发的两套独立集合，或有数百个分属不同团队的 check。没有分组方式的话，找到正确的 check、跨它们做变更、以及保持归属清晰，全都需要更多手工工作。

文件夹给你一种与组织实际工作方式对齐的方式来管理 check。按团队、服务、环境或任何对你有意义的结构来分组 check，然后用这个分组来浏览 check、跨它们采取行动、以及控制访问。因为 Synthetic Monitoring 使用标准 Grafana Cloud 文件夹，你用于 dashboard 与告警规则的组织结构现在也能延伸到你的 synthetic check。

文件夹为你的 Synthetic Monitoring 配置带来三项关键好处：

- **更快找到你需要的 check**：按文件夹浏览分组后的 check，而不是扫一个扁平列表，只展开你关心的那些文件夹。
- **把相关 check 作为一组管理**：在一次操作中对一个文件夹里的每个 check 启用、禁用、移动或删除。这在维护窗口或环境清理期间管理 check 时非常理想。
- **给团队更清晰的归属**：把 Grafana Cloud 文件夹权限与 Synthetic Monitoring 角色结合，让每个团队管理自己文件夹里的 check。

## 文件夹如何工作

一个 Synthetic Monitoring check 可以放在你能编辑的任意 Grafana Cloud 文件夹里，比如你团队的文件夹、某个服务的文件夹，或文件夹树里的任何位置。当你在 Synthetic Monitoring 应用中创建一个 check 时，默认的 Synthetic Monitoring 文件夹会被预先选中，你可以通过搜索或浏览文件夹树把它改成任何其它文件夹。通过 API 或 Terraform 创建但未指定文件夹的 check 会被存放在默认文件夹里。

如果一个包含 check 的文件夹从 Grafana Cloud 中被删除，它的 check 会被自动移动到默认的 Synthetic Monitoring 文件夹，并继续无中断地运行。

### 把 check 分配到文件夹

当你创建或编辑一个 check 时，用 **Folder** 字段来选择它应该放在哪里。你也可以直接在 check 编辑器里创建新文件夹。

下图示意 check 与文件夹树的关系，以及文件夹被删除时的行为：

```
   Grafana Cloud 文件夹树（与 dashboard / 告警规则共用）
   ┌──────────────────────────────────────────────────────────────┐
   │  root                                                        │
   │   ├── Synthetic Monitoring（默认文件夹）                     │
   │   │     ├── check: 无文件夹的 API / TF 创建项                │
   │   │     └── check: 被删除文件夹迁入的项（继续运行不中断）    │
   │   ├── payments（团队文件夹）                                 │
   │   │     ├── check: checkout-prod-http                        │
   │   │     └── check: checkout-prod-browser                     │
   │   ├── staging（环境文件夹）                                  │
   │   │     └── check: api-staging-ping                          │
   │   └── identity（服务文件夹）                                 │
   │         └── check: login-flow-scripted                       │
   └──────────────────────────────────────────────────────────────┘

   权限叠加
   ┌──────────────────────────────────────────────────────────────┐
   │ Grafana Cloud 文件夹权限（谁能看/改这个文件夹）              │
   │           ＋                                                 │
   │ Synthetic Monitoring 角色（能对 check 做什么）               │
   │           ＝ 团队管理自己文件夹里的 check                    │
   └──────────────────────────────────────────────────────────────┘

   批量操作（一次作用于整个文件夹）
   enable / disable / move / delete ──▶ 维护窗口、环境清理

   删除文件夹的兜底
   folder deleted ──▶ checks 自动移到默认文件夹 ──▶ 继续运行
```

> 💡 **译注**：这个功能的实质是**把"组织维度"从产品内部提升到了平台层**。几个要点：① 最关键的架构决策是"**使用标准 Grafana Cloud 文件夹**"而不是自建一套 Synthetic Monitoring 专属的分组机制。这一句话背后是巨大的体验差异：如果自建，用户就要维护两套组织结构（dashboard 一套文件夹、check 另一套分组），还要处理二者不一致时的困扰；复用平台文件夹则意味着**同一套权限模型、同一套导航路径、同一套 Terraform 资源**。文中那句"the same organizational structure you use for dashboards and alert rules can now extend to your synthetic checks"正是这个意思。② **批量操作**是规模化管理的核心。原文描述的场景很具体：维护窗口期间要禁用一批 check、环境清理时要删掉一整个环境的 check。没有文件夹时，这些操作要么靠 API 脚本、要么靠逐个点——而这两者在"临时救急"的场景下都不现实。③ **权限的自然后果**值得注意：因为用的是标准文件夹权限，所以可以做到"payments 团队能管自己文件夹里的 check，但看不到 security 文件夹里的"。这和前面 2024 篇（多通知策略）的思路完全一致——**用资源边界来承载权限边界**，而不是发明新的权限系统。④ 一个容易被低估的健壮性设计：**删除文件夹时 check 自动迁到默认文件夹并继续运行**。这个兜底很重要，因为 synthetic check 是"有副作用的生产负载"——如果删文件夹导致 check 被连带删除，你可能在一次目录整理中静默失去对关键端点的监控，而这种缺失往往几个月后才发现。⑤ 注意 API / Terraform 创建但未指定文件夹的 check 会落在默认文件夹——这对 IaC 用户是个提醒：如果你希望检查项出现在正确的团队文件夹里，需要在 Terraform 资源里显式指定文件夹，否则它们会全堆在默认目录下，失去了这次更新的收益。

---

## 总结

**关键结论**

- 但随着你的 Synthetic Monitoring 配置增长，一个一个管理 check 的过程不再可扩展
- 通过 API 或 Terraform 创建但未指定文件夹的 check 会被存放在默认文件夹里
- 更快找到你需要的 check：按文件夹浏览分组后的 check，而不是扫一个扁平列表，只展开你关心的那些文件夹

**行文脉络**

- Synthetic Monitoring 中文件夹的好处
- 文件夹如何工作

*（本段由正文结构与核心要点自动整理。）*
