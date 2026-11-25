# Grafana 12 发布：observability as code、dynamic dashboards、全新 Grafana Alerting 工具等

> 原文标题：Grafana 12 release: observability as code, dynamic dashboards, new Grafana Alerting tools, and more
> 原文链接：https://grafana.com/blog/grafana-12-release-all-the-new-features/
> 发布日期：2025-05-07

---


## 核心要点

- 想象一下对 40000+ 行、近 20 列做排序，CPU 性能提升 97.8%
- 随着 Grafana 12 发布，我们为 Grafana API 引入了新模型：一致、带版本、面向资源
- Grafana 12 引入一套新的 observability as code 工具，帮你把组织中的可观测性工作流自动化
- Grafana 12 来了！
- [Grafana 12.0：立即下载！

## 导读

Grafana 12 来了！在 [GrafanaCON 2025 的开幕主题演讲](https://grafana.com/events/grafanacon/2025/keynote-grafana-12/?pg=blog&plcmt=body-txt)中，我们揭晓了几十个新的理由，让你更爱这款人人喜爱的 dashboarding 与可视化工具——尤其是当你的工作就是让团队、服务，当然还有一大堆漂亮的 Grafana dashboard 保持井然有序时。（全文分 13 个小节展开。）

---

[Grafana 12.0：立即下载！](https://grafana.com/grafana/download/12.0.0/?pg=blog&plcmt=body-txt)

本次发布带来强大的新工具，让你的可观测性工作流更上一层楼。你可以用新的 Drilldown 体验深入指标、日志与 Trace；原生管理告警与 recording rule；用 Git Sync 把 dashboard 同步到 GitHub。dashboard 更快、更灵活，具备 tab、条件逻辑，以及极速的表格与 geomap。别错过尝试 SQL Expressions——它可以组合来自任何地方的数据；在 Grafana Cloud 与 Grafana Enterprise 中，你还能用 SCIM 即时同步用户与团队。额外惊喜：全新的配色主题，让 Grafana 真正成为你的。

对没能抢到 [Seattle GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 门票的朋友，别担心——下面是我们为你准备的 Grafana 12 最新最重磅亮点。（你也可以在 [GrafanaCON 公告博客](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=grafana-12-release-all-the-new-features&plcmt=in-text)中查看这场年度最大社区活动的全部头条。）

要看最新版本中全部 Grafana 改进的完整清单，你也可以查阅 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-0/?pg=blog&plcmt=body-txt)与 [Grafana changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)。另外，[Grafana YouTube 频道](https://www.youtube.com/watch?v=mHSzaVYBh38&list=PLDGkOdUX1UjpiwsY70JvqQkazkiDYxxkj)上有关于 Grafana 12 的完整 demo 与视频讲解。

## Observability as code

Grafana 12 引入一套新的 observability as code 工具，帮你把组织中的可观测性工作流自动化。

新的 observability as code 特性与功能让你像管理组织中其它代码库一样对 dashboard 做版本管理、校验与部署，减少手工流程并提升团队一致性。此外，可复用的代码模板、版本控制与自动化带来了顺畅的 dashboard 部署。

我们来看看 Grafana 12 如何做到这一切。

### Git Sync

dashboard 太多？看不清改了什么？

来认识 Git Sync——Grafana 12 中新的 observability as code 工具，把 Git 工作流直接带进 Grafana UI，让你无需离开 Grafana 就能合并 dashboard 改动、创建分支、开 pull request。

借助 Git Sync（在 Grafana 12 中为实验性），你可以把整个 Grafana 实例镜像到 Git，也可以只针对某个特定文件夹以保持范围紧凑。跑起来之后，任何 dashboard 的编辑都会被跟踪并保存为 Git 变更。

Git Sync 目前支持 dashboard 与文件夹，未来一年内会加入更多资源类型，扩展你在团队内自动化可观测性的能力。

如果你有兴趣试用 Git Sync，请填写[这份意向表](https://forms.gle/fEZUdFXwW1L2cRCJ6)，我们的团队会联系你，说明资格与后续版本更新。

想了解更多，请看我们的 [Git Sync 深度解析博客](https://grafana.com/blog/2025/05/07/git-sync-grafana-12/?pg=grafana-12-release-all-the-new-features&plcmt=in-text)或 [Git Sync 文档](https://grafana.com/docs/grafana/latest/observability-as-code/provision-resources/use-git-sync/?pg=blog&plcmt=body-txt)。

### Dynamic dashboards

要监控并排障一个系统，你需要获取大量信号——从高层概览数据到详细的指标、日志与 Trace。然而当你试图把所有这些信号塞进单一 dashboard 时，它很快就变得笨重难用。Dynamic Dashboards 引入一组实验性工具，帮你**在恰当的时刻只显示恰当的信息**，从而更快找到所需内容。

dynamic dashboards 让复杂的 dashboard 更易浏览、更快找到所需信息，提供的功能包括 **tab**——让你按上下文、用户群或用例切分 dashboard 而无需把指标拆散到多个 dashboard 中，以及**条件渲染**——基于变量选择或面板是否有数据来显示或隐藏面板乃至整行。

那自定义 dashboard 外观呢？dynamic dashboards 特性引入了增强的面板编辑能力，例如 **auto-grid 选项**——一种灵活的布局方式，能适应不同屏幕尺寸与动态内容。现在 dashboard 创建者可以定义最大列数或面板最大高度，让布局更具响应性、更易维护。

我们还加入了**上下文感知侧边栏**，它会根据所选内容（tab、row 或 panel）呈现最相关的选项，让你无需进入完整编辑模式即可快速修改。

有兴趣尝试这套更直观的 dashboarding 体验？在我们的 [dynamic dashboards 深度解析博客](https://grafana.com/blog/2025/05/07/dynamic-dashboards-grafana-12/?pg=grafana-12-release-all-the-new-features&plcmt=in-text)或 [dynamic dashboards 文档](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/create-dynamic-dashboard/?pg=blog&plcmt=body-txt)中了解更多。

## 新的 Grafana API、Terraform 资源与 CLI 工具

随着 Grafana 12 发布，我们为 Grafana API 引入了新模型：一致、带版本、面向资源。

这些新 API 支撑 Git Sync、为我们新的 dashboard Terraform 资源提供动力，也是 [grafanactl](https://grafana.com/docs/grafana/latest/observability-as-code/grafana-cli/?pg=grafana-12-release-all-the-new-features&plcmt=in-text) CLI 工具背后的引擎。在 Grafana 12 中，这一新模型用于 dashboard、文件夹，以及公告横幅（announcement banner）与 playlist 等元素——但我们计划把它扩展到所有 Grafana 资源。

目前我们以实验性方式发布这些 API，目的是收集反馈，并在未来的 Grafana 版本中向用户提供稳定版。

想了解更多，可以阅读我们的 [Grafana API 文档](https://grafana.com/docs/grafana/latest/developers/http_api/dashboard/?pg=blog&plcmt=body-txt)。

## Dashboard 与可视化更新

### Table 面板：更快、更健壮

在 Grafana 12 中，你可以比以往更快地加载、排序与过滤大表格——table 可视化已重构为使用 react-data-grid 库。Grafana 中的 table 面板现在能轻松处理海量数据集。想象一下对 40000+ 行、近 20 列做排序，CPU 性能提升 97.8%。

新的 table 可视化还为大表格实现了快得多的文本换行，并支持通过 override 按字段切换换行。

更新后的 Grafana table 可视化处于 public preview。要在 Grafana OSS 或 Grafana Enterprise 中试用新表格，请打开 `tableNextGen` 特性开关。如果你使用 Grafana Cloud，请联系 Grafana Labs 支持团队获取新表格。

想了解更多，请看我们的 [table 面板文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt)。

## Grafana dashboard 的新主题

为庆祝 Grafana 12 发布，我们让社区抢先体验若干新的实验性主题！你可以用 **Sapphire dusk**、**Tron**、**Gilded grove**、**Gloom** 或 **Desert bloom** 为你的 Grafana 体验添点风格。

要预览各主题的配色，点击页面右上角的用户图标并选择 **Change theme**。

想给 dashboard 换个新面貌？请看 [Grafana 主题文档](https://grafana.com/docs/grafana-cloud/whats-new/2025-04-11-introducing-experimental-themes/?pg=grafana-12-release-all-the-new-features&plcmt=in-text)。

![](https://grafana.com/media/blog/2025/05/grafana-12-release/grafana-12-release-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## SCIM 用户与团队供应

我们很高兴宣布 Grafana Enterprise 与 Grafana Cloud Advanced 中 SCIM（System for Cross-domain Identity Management）用户与组供应进入 public preview。

此前，被供应的用户需要各自登录 Grafana，管理员则要花大量时间创建与管理团队——无论手工还是通过供应。本次发布引入 SCIM 集成，可从你的身份提供商（IdP）无缝同步 Grafana 团队。得益于你已有的 IdP，现在可以做到团队即时入职、管理简化，无需手动创建与管理团队。

SCIM 也可与 Okta SAML 和 Azure AD SAML 配合使用；当团队有变化时，自动化的访问管理会确保通过你的 IdP 及时回收访问权限。

启用 `enableSCIM` 特性开关即可开始使用 SCIM，简化团队管理并加速用户入职流程。

想了解更多，请阅读我们的 [SCIM 文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-scim-provisioning/?pg=blog&plcmt=body-txt)。

## 关联并转换来自多个数据源的数据：SQL expressions

你是否曾不得不拼接来自不同数据源的数据，比如来自 Grafana Loki 的日志和来自 Salesforce 的 BI 数据？传统上这意味着导出到中央数仓、编写 ETL 作业——或者干脆放弃，在电子表格里做计算。

来认识 SQL expressions——服务端表达式，用类 MySQL 语法操作与转换数据源查询的结果。SQL expressions 在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中处于 private preview，让你能轻松查询与转换数据，从简单过滤到高度复杂的多步转换。你现在可以无限制地从多个数据源关联并转换数据，打破数据孤岛。

如果你想以 private preview 方式试用 SQL expressions，请按我们的[启用文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=grafana-12-release-all-the-new-features&plcmt=in-text#before-you-begin)操作。想了解更多，请查看我们的 [SQL expressions 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=blog&plcmt=body-txt)。

## Grafana Alerting：有哪些新东西

### 把数据源告警迁移到 Grafana 的新工具

我们用一个新工具简化了数据源托管告警规则的迁移——Grafana Alerting 中的该工具允许你把 Prometheus 与 Loki 告警规则导入为 Grafana 托管的告警规则。

使用这个已正式可用的新工具与 API，你可以简化从数据源告警到 Grafana 托管告警的迁移，同时保留规则的行为。告警规则可以从易用的 UI 工具导入，也可以通过兼容 [Mimirtool](https://grafana.com/docs/mimir/latest/manage/tools/mimirtool/?pg=grafana-12-release-all-the-new-features&plcmt=in-text) 的 API 端点导入。

想了解更多，请阅读我们的 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/alerting-migration/?pg=blog&plcmt=body-txt)。

## Grafana Drilldown 应用正式可用

Grafana Drilldown 应用在 Grafana 中提供免查询（queryless）、点选式的体验，让你快速在可观测性数据中找到洞察——无需查询或复杂语法。以下是 Drilldown 应用的最新进展。

### Traces Drilldown

在 GrafanaCON 2025 上，我们宣布 Grafana Traces Drilldown 正式可用，提供一套更精炼、更集成的深度 Trace 分析方案。

在 Grafana 12 中，我们新增了：

#### Exemplars

检查 Trace 时，你可以利用直接嵌入 Trace 指标中的 exemplar。exemplar 会突出显示代表关键事件或异常的代表性 span，为 Trace 数据中的关键操作提供快速可视摘要。它们帮你关联并优先处理值得进一步调查的区域——全程无需手工翻查大量 Trace 细节。

#### 流式返回（Streaming）

借由对 TraceQL 查询流式返回的支持，Traces Drilldown 现在会在结果产生时逐步返回部分结果，你不再需要等全部结果处理完才能开始分析。关键 Trace 细节一就绪你就可以开始探索，带来更灵敏、更动态的可观测性体验。

想了解更多，请看我们的 [Traces Drilldown 文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/traces/?pg=blog&plcmt=body-txt)。

### Metrics Drilldown

在 [ObservabilityCON 2024](https://grafana.com/blog/2024/09/24/observabilitycon-2024-announcements/?pg=grafana-12-release-all-the-new-features&plcmt=in-text) 上，我们宣布 Metrics Drilldown 正式可用，此后我们一直努力扩展其能力，帮你只需几次点击就能减少需要管理的指标数量。

#### 更快的过滤

- **前缀与后缀过滤**：用新的前缀与后缀过滤选项精炼指标探索，更精确地定位你要找的数据。
- **按标签分组**：基于指标标签进行分组，更有效地组织与理解指标。这提供了有价值的上下文并简化分析。
- **排序选项**：按最近历史、关联 dashboard 与相关告警对指标排序，量身定制你的视图。这让你能高效地排定优先级并展开调查。

#### 改进的 UI

- **可折叠侧边栏**：我们引入了可折叠侧边栏，为过滤提供更多屏幕空间，让你专注于最重要的数据。
- **更好的指标计数**：我们现在在每个过滤动作后提供所显示指标的实时计数，让你立即看到所选条件的影响。

想了解更多，请看我们的 [Metrics Drilldown 文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt)。

### Logs Drilldown

在 [ObservabilityCON 2024](https://grafana.com/blog/2024/09/24/observabilitycon-2024-announcements/?pg=grafana-12-release-all-the-new-features&plcmt=in-text) 上，我们宣布 [Logs Drilldown](https://grafana.com/blog/2025/02/20/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/?pg=grafana-12-release-all-the-new-features&plcmt=in-text#whats-new-in-logs-drilldown) 正式可用，此后我们一直努力扩展其能力，帮你以更灵活、更多选项的方式可视化日志数据。

#### 增强的可视化与过滤能力

- **定向日志检索**：你可以在 Drilldown 查询中指定多个包含过滤器，实现更细致的日志检索。
- **正则支持**：我们在标签与字段查询中加入了正则表达式支持，为深度日志分析提供健壮灵活的模式匹配。
- **JSON 可视化**：用我们新的专用 JSON 可视化探索并理解 JSON 格式的日志条目，让复杂数据结构更易阅读与解读。
- **服务选择分页**：服务选择现在支持分页，让用户更易浏览与发现服务相关数据。
- **排序顺序改变查询方向**：排序顺序与查询方向现已关联，使用来自 Loki 的新查询方向 **Forward**。设置 **Oldest first** 会按从最旧到最新的顺序查询日志数据；设置 **Newest first** 会以 **Backwards** 方向查询（即从最新日志行到最旧）。

想了解更多，请阅读我们的 [Logs Drilldown 文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt)。

### 认识 Investigations

Investigations（处于 public preview）提供一个中心枢纽，用于关联并分析所有 Grafana Drilldown 应用中的多样信号，带来更高效、更有效的排障。

有了 Investigations，你现在可以把 Metrics、Logs 与 Traces Drilldown 中的面板无缝加入同一个 investigation 视图。在那里，你可以通过比较信号在两个不同时间窗口中的行为，更深入地洞察关联与异常，并与团队其他成员分享你的发现与分析。

## Grafana Cloud Migration Assistant 更新

我们很高兴宣布 Grafana Cloud Migration Assistant 现已对所有 Grafana 用户正式可用。

从 Grafana OSS 或 Grafana Enterprise 迁移到 Grafana Cloud 变得更简单了——它提供友好的界面，自动迁移你的资源，无需写代码。Grafana Cloud Migration Assistant 会以几个简单步骤安全地完成传输。

你现在可以选择要迁移哪些资源，并对迁移结果表做排序与过滤。我们还提供了更好的稳定性、更快的迁移速度与更完善的错误处理，让你迁移到 Grafana Cloud 更快、更高效、更少出错。

准备好迁移了？浏览我们的[迁移指南](https://grafana.com/docs/grafana-cloud/security-and-account-management/migration-guide/cloud-migration-assistant/?pg=blog&plcmt=body-txt)了解 Cloud Migration Assistant，并开始轻松迁移到 Grafana Cloud。

如有问题或需要协助，请[联系我们的支持团队](https://grafana.com/contact/?pg=grafana-12-release-all-the-new-features&plcmt=in-text)，或加入我们的 [Grafana 社区论坛](https://community.grafana.com/?pg=grafana-12-release-all-the-new-features&plcmt=in-text)参与讨论。

## 进一步了解 Grafana 12

想查看 Grafana 12 全部新特性的深入清单，请查阅 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-0/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新特性的经验、讨论最佳实践，并探索把这些更新融入工作流的创意方式。你的洞察与用例对丰富 Grafana 生态极为宝贵。

## 升级到 Grafana 12

今天就[下载 Grafana 12](https://grafana.com/grafana/download/12.0.0/?pg=blog&plcmt=body-txt)，或注册 Grafana Cloud 体验全部新特性——它提供真正有用的永久免费额度以及适合各种用例的套餐。今天就来注册[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从早期版本升级的用户提供分步说明，确保平稳过渡。

## 特别感谢我们的社区

我们对 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-12-release-all-the-new-features&plcmt=in-text)致以衷心感谢！

从 pull request 到宝贵反馈，你的贡献对持续改进 Grafana 至关重要。你的热情与投入，激励着 Grafana Labs 持续创新并提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图汇总 Grafana 12 各条更新线所处的成熟度阶段，便于规划升级：

```
                    实验性             public preview        GA（正式可用）
              ┌────────────────┬──────────────────────┬────────────────────┐
 Observability│ Git Sync       │                      │                    │
 as code      │ Dynamic dashbd │                      │                    │
              │ 新 API / grafanactl                   │                    │
              ├────────────────┼──────────────────────┼────────────────────┤
 Visualization│ 新主题         │ Table 面板（新）     │                    │
              │                │                      │                    │
              ├────────────────┼──────────────────────┼────────────────────┤
 数据关联     │                │ SQL expressions      │                    │
              │                │ Investigations       │                    │
              ├────────────────┼──────────────────────┼────────────────────┤
 身份与迁移   │                │ SCIM 供应            │ Migration Assistant│
              │                │                      │ 告警迁移工具       │
              ├────────────────┼──────────────────────┼────────────────────┤
 Drilldown    │                │                      │ Traces/Metrics/    │
              │                │                      │ Logs Drilldown     │
              └────────────────┴──────────────────────┴────────────────────┘
                  慎用于生产        可评估、可试用          可上生产
```

> 💡 **译注**：这张成熟度表是升级前最该看的东西。Grafana 12 里"实验性"和"GA"混在同一个版本中，功能列表看起来都一样亮眼，但只有最后两列能进生产。特别是 Dynamic Dashboards——它会把你保存的 dashboard **不可逆地**转成 v2 schema，务必先在开发环境验证。

> 💡 **译注**：`SCIM`（System for Cross-domain Identity Management）是让 IdP（Okta、Azure AD 等）自动向 Grafana 同步用户与组的标准协议。它和 SAML/OIDC 的区别在于：后两者只解决**登录认证**，用户与组的增删仍需人工；SCIM 解决的是**生命周期供应**——员工离职在 IdP 侧停用后，Grafana 侧的访问会被自动回收。这也是文中强调"timely revocation"的意义。

> 💡 **译注**：SQL expressions 的价值在于**跨数据源 join**。Grafana 传统的 transform 只能在单个 panel 内对多个 query 结果做拼接，遇到"Loki 日志 × Salesforce BI 数据"这种跨源关联就必须先出仓。SQL expressions 把这些运算放到**服务端**（Grafana 后端执行而非浏览器），既能做多步转换，也避免把大量原始数据拉到前端。注意它是 private preview，需按文档手动开启。

---

## 总结

**关键结论**

- 想象一下对 40000+ 行、近 20 列做排序，CPU 性能提升 97.8%
- 随着 Grafana 12 发布，我们为 Grafana API 引入了新模型：一致、带版本、面向资源
- Grafana 12 引入一套新的 observability as code 工具，帮你把组织中的可观测性工作流自动化

**行文脉络**

- Observability as code
- 新的 Grafana API、Terraform 资源与 CLI 工具
- Dashboard 与可视化更新
- Grafana dashboard 的新主题
- SCIM 用户与团队供应
- 关联并转换来自多个数据源的数据：SQL expressions
- Grafana Alerting：有哪些新东西
- Grafana Drilldown 应用正式可用

*（本段由正文结构与核心要点自动整理。）*
