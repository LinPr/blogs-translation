# Observability as code：在 Grafana 中自动化可观测性工作流、以代码方式管理 dashboard

> 原文标题：Observability as code: automate observability workflows and manage dashboards as code in Grafana
> 原文链接：https://grafana.com/blog/observability-as-code-grafana-12/
> 发布日期：2025-05-08

---


## 核心要点

- 新 API 以 v1beta1 版本发布
- v2 schema 支持新的布局可能性，并构成即将推出的 dynamic dashboard 特性的基础
- 随 Grafana 12 发布，这一切都要改变了
- 对于我们在 GrafanaCON 2025 上首次亮相的这次大版本发布，主要聚焦于交付一等公民级的 dashboards as code 管理体验，为未来管理更多资源打下基础
- 新 dashboard schema 可通过 v2alpha1 Dashboard API 端点访问，与新的 v1beta1 API 以及传统 API 端点并行运行

## 导读

过去几年，Grafana Labs 与社区涌现出许多 as code 工具，让用户能以编程方式管理 dashboard 与其它资源。（全文分 7 个小节展开。）

---

坦白说，虽然我们分享过一些把 Grafana 当代码用的最佳实践，但一直没能给出**清晰的推荐**——推荐那些直接集成进 Grafana、且由 Grafana Labs 支持的工具。

随 [Grafana 12 发布](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=observability-as-code-grafana-12&plcmt=in-text)，这一切都要改变了。我们引入一套 observability as code 特性与工具，旨在简化你以编程方式管理 Grafana 资源的方式。对于我们在 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 上首次亮相的这次大版本发布，主要聚焦于交付一等公民级的 ***dashboards as code*** 管理体验，为未来管理更多资源打下基础。

社区已清楚地告诉我们，健壮的 as code 体验对规模化运营 Grafana 有多重要。这也是为什么 Grafana 12 不只是加特性——我们还在**重建 Grafana 的核心组件**，以交付你的关键工作流所需的一致性与可靠性。

下面深入看看有哪些新东西。

## 回到基础：具有一致、带版本 API 的 App Platform

*在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中为实验性*

在 Grafana 12 中，我们重新思考了 API。这意味着我们为管理 dashboard、文件夹之类的东西引入了**一致、带版本、面向资源**的 API。

在底层，Grafana 采用受 Kubernetes 启发的架构，并使用 Kubernetes API 模式来获得一致性与健壮性。虽然借鉴了 Kubernetes 的风格，但对于不想与我们的 API 打交道的用户，我们让这一切保持隐形。Grafana 的运行方式一如既往，使用你配置的数据库。新平台只是为我们所有 observability as code 工具提供了一个稳定、可预测的基础。

想进一步了解新的 API 结构，请查阅我们的 [dashboard API 文档](https://grafana.com/docs/grafana/latest/developers/http_api/dashboard/?pg=blog&plcmt=body-txt)。

**在 Grafana 12 中：**

- dashboard 与文件夹可以使用[新的资源 API](https://play.grafana.org/swagger?api=dashboard.grafana.app-v1beta1)（`/apis/...`），与既有的传统 API（`/api/...`）并行运行
- 新 API 以 `v1beta1` 版本发布

**未来将：**

- 把 dashboard 与文件夹 API 推进到稳定版本
- 把所有核心 Grafana 资源（例如数据源配置与告警规则）迁移到新 API 结构
- 在未来一年内对相应的传统 API 端点走正式弃用流程，给用户足够时间更新与迁移

## 新的 dashboard schema（v2）

*在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中为实验性*

传统 dashboard JSON 模型把所有东西混在一起——布局、面板定义、查询。我们引入新的 schema 版本（v2），构建在新的 API 基础之上。它把布局与面板配置（`elements`）解耦，让 JSON 结构更干净、在 Git diff 中更易读，并支撑诸如 [dynamic dashboards](https://grafana.com/blog/2025/05/07/dynamic-dashboards-grafana-12/?pg=observability-as-code-grafana-12&plcmt=in-text) 这类强大的新特性。

想了解更多，请查阅我们的 [dashboard schema 文档](https://grafana.com/docs/grafana/latest/observability-as-code/schema-v2/?pg=blog&plcmt=body-txt)。

**在 Grafana 12 中：**

- 新 dashboard schema 可通过 `v2alpha1` Dashboard API 端点访问，与新的 `v1beta1` API 以及传统 API 端点并行运行
- v2 schema 支持新的布局可能性，并构成即将推出的 dynamic dashboard 特性的基础

**未来将：**

- 稳定 v2 schema，先推进到 public preview，再到正式可用（GA）状态
- 探索工具化并创建迁移路径，帮助用户把既有 dashboard 采用新 schema
- 利用 schema v2 的灵活性构建更多特性

## Git Sync：从 Grafana UI 对 dashboard 做版本控制

*在 Grafana OSS 与 Grafana Enterprise 中为实验性。对有限数量的 Grafana Cloud 用户为 private preview。*

Git Sync 把 Git 工作流直接带进 Grafana UI。你可以把 Grafana dashboard 与文件夹（或整个实例）连接到一个 GitHub 仓库，从而无需离开 Grafana 就能保存 dashboard 改动、创建分支、打开 pull request。这是开始对 dashboard 做版本控制最简单的方式。

阅读我们的 [Git Sync 深度解析博客](https://grafana.com/blog/2025/05/07/git-sync-grafana-12/?pg=observability-as-code-grafana-12&plcmt=in-text)了解更多。

**在 Grafana 12 中：**

- Git Sync 在 Grafana OSS 与 Enterprise 中作为*实验性*特性提供，并对有限数量的 Grafana Cloud 用户以 private preview 方式提供
- 支持连接 GitHub 仓库，通过新的资源 API 做双向同步
- 可直接把 dashboard 保存到 `main`，或从 Grafana 保存弹窗创建新分支与 PR
- 可选集成通过 webhook 提供即时更新，并在 PR 中提供 dashboard 图片预览

**未来将：**

- 支持纯 Git（plain Git）与其它托管 Git 服务商
- 扩展对其它 App Platform 资源（例如数据源配置、告警规则等）的支持

## Foundation SDK：用代码定义 dashboard

*在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中为 public preview*

Grafana foundation SDK 提供库，让你用 Go、Java 等流行的编程语言以编程方式定义 Grafana 资源（如 dashboard）。不必手工拼 JSON，你可以在既有的开发工作流与 CI/CD pipeline 中使用强类型 builder 来创建、校验与操作资源。

想了解更多，请查阅我们的 [foundation SDK 文档](https://grafana.com/docs/grafana/latest/observability-as-code/foundation-sdk/?pg=blog&plcmt=body-txt)。

**在 Grafana 12 中：**

- SDK 支持 Go、Java、PHP、Python 与 TypeScript
- SDK 支持 dashboard 与告警规则

**未来将：**

- 扩展 SDK 支持以覆盖更多 Grafana 资源，包括所有通过资源 API 可用的资源
- 确保 SDK 与 Grafana 发布版本及 API 版本保持紧密同步

## Grafana CLI（`grafanactl`）

*在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中为 public preview*

许多 as code 方案依赖自研脚本调用 Grafana API，在 CI/CD 中尤其如此。名为 `grafanactl` 的新 Grafana CLI 为自动化 pipeline 与本地开发提供了官方、精简的替代方案，将极大简化你把 Grafana 当代码用的方式，并帮助摆脱自研工具。

`grafanactl` 提供了 Git Sync 范围之外的场景所需的灵活性与可定制性。用 grafanactl，你可以直接从命令行管理资源，把本地定义（例如从 Git 或另一个 Grafana 实例拉取的）同步到你的 Grafana 实例。但这远不止于此：它还简化了多个 Grafana 实例之间的同步。

想了解更多，可以阅读我们的 [CLI 文档](https://grafana.com/docs/grafana/latest/observability-as-code/grafana-cli/?pg=blog&plcmt=body-txt)。

**在 Grafana 12 中：**

- 允许你 get、pull、push 与 validate 通过新 API 管理的资源
- 与 foundation SDK 集成，通过 serve 命令支持对资源改动做实时预览与仅本地预览

**未来将：**

- 根据用户反馈迭代 CLI 的 UX
- 探索新增能力，例如 linting
- 由新 API 支撑的资源会自动在 CLI 中可用

## 新的 Terraform 资源

*在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中为 public preview*

长期以来手工往 Grafana 的 Terraform provider 里加资源，导致了一致性问题。我们通过**直接构建在 App Platform API 之上**的新资源来解决这个问题。这种基础性做法意味着未来的资源可以自动生成，确保它们的外观与行为保持一致。第一个以这种方式构建的资源（用于 dashboard）随 Grafana 12 到来。

**在 Grafana 12 中：**

- 引入用于 dashboard（`grafana_apps_dashboard_dashboard_v1beta1`）与 playlist（`grafana_apps_playlist_playlist_v0alpha1`）的新 Terraform 资源，构建在新 API 之上并支持基于 schema 的校验

**未来将：**

- 建设自动化能力：新的资源 API 一出现，就自动为其生成对应的 Terraform 资源
- 改进 Grafana UI 中对通过 Terraform 供应的资源的处理，让你更容易区分手工创建的 dashboard 与通过 Terraform 创建的 dashboard，同时帮助避免误改由 Terraform 管理的资源

## 现在就在 Grafana 12 中试用 observability as code 工具

现在就来探索 Grafana 中可用的 observability as code 新特性！在生产环境启用之前，请务必查看每个特性的[发布阶段（release stage）](https://grafana.com/docs/release-life-cycle/?pg=blog&plcmt=body-txt)。对于仍在活跃开发中的实验性特性——例如 Git Sync 与 schema v2——我们建议**不要在生产环境使用**，而应在开发环境中试用。

我们很想听听你对 Grafana 中 observability as code 体验的看法——加入我们的 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=observability-as-code-grafana-12&plcmt=in-text)，在 #observability-as-code 频道分享反馈！

想了解 Grafana 12 中所有最新最棒的特性，请看 [Grafana 12 发布博客](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=observability-as-code-grafana-12&plcmt=in-text)。想查看 GrafanaCON 的全部头条，请阅读 [GrafanaCON 2025 公告博客](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=observability-as-code-grafana-12&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意 observability as code 各工具与底层 API 平台的分层关系：

```
 ┌──────────────────────────────────────────────────────────────────┐
 │  消费方式（人 / CI）                                             │
 │  Git Sync（UI 内）  grafanactl（CLI）  Terraform  foundation SDK  │
 └───────────┬─────────────┬──────────────┬────────────┬───────────┘
             │             │              │            │
             ▼             ▼              ▼            ▼
 ┌──────────────────────────────────────────────────────────────────┐
 │  新资源 API：/apis/<group>/<version>   例 dashboard.grafana.app  │
 │  v1beta1（结构化资源）      v2alpha1（dashboard schema v2）       │
 └───────────┬──────────────────────────────────────────────────────┘
             │  并行运行、逐步替代
             ▼
 ┌──────────────────────────────────────────────────────────────────┐
 │  旧 API：/api/...（legacy，未来一年走弃用流程）                   │
 └──────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：注意 `/apis/...` 与 `/api/...` 的区别不是"新旧两套接口"这么简单，而是**两套 API 范式**。旧 `/api/` 是 Grafana 自己的分页/错误码约定；新 `/apis/<group>/<version>/<resource>` 借用 Kubernetes 的资源模型——按 group+version 定位 API、资源有 kind、更新走资源版本（resourceVersion）。这就是为什么文中说"未来资源可以**自动生成**"：只要一个资源按这个模型定义好，API、CLI、Terraform、SDK 都能从同一份定义派生，不必逐个手写。

> 💡 **译注**：`v1beta1` / `v2alpha1` 是 Kubernetes 风格的版本后缀，含义是：`alpha` = 可能随时不兼容变更，`beta` = 接口基本稳定但仍有调整可能，稳定版去掉后缀。Grafana 在这里用同一套语义，所以看到 `v2alpha1` 的 dashboard schema 就该知道——**它随时可能改**，别把它写进长期依赖的自动化里。

> 💡 **译注**：Git Sync 双向同步（bi-directional）这一点值得特别留意。传统 provisioning 是单向的（文件 → Grafana），UI 上的改动会被覆盖。Git Sync 允许 UI 与 Git 互相更新，代价是**冲突处理**成为必须面对的问题：UI 改了、Git 也改了，谁赢？这也是它被标为实验性、且明确不建议上生产的原因之一。

---

## 总结

**关键结论**

- 新 API 以 v1beta1 版本发布
- v2 schema 支持新的布局可能性，并构成即将推出的 dynamic dashboard 特性的基础
- 随 Grafana 12 发布，这一切都要改变了

**行文脉络**

- 回到基础：具有一致、带版本 API 的 App Platform
- 新的 dashboard schema（v2）
- Git Sync：从 Grafana UI 对 dashboard 做版本控制
- Foundation SDK：用代码定义 dashboard
- Grafana CLI（`grafanactl`）
- 新的 Terraform 资源
- 现在就在 Grafana 12 中试用 observability as code 工具

*（本段由正文结构与核心要点自动整理。）*
