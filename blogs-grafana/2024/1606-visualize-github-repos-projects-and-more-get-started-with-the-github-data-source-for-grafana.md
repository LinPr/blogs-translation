# 可视化 GitHub 仓库、项目以及更多：GitHub 数据源上手指南

> 原文标题：Visualize GitHub repos, projects, and more: get started with the GitHub data source for Grafana
> 原文链接：https://grafana.com/blog/visualize-github-repos-projects-and-more-get-started-with-the-github-data-source-for-grafana/
> 发布日期：2024-10-29

---


## 核心要点

- 2020 年，我们推出了 Grafana 的 GitHub 数据源插件，帮助组织可视化并深入洞察他们使用这个流行版本控制与协作平台的情况
- GitHub App 认证通过授予更细粒度的权限、降低权限过大的风险，提供了更强的安全性
- 类似地，如果你是工程经理或产品负责人，需要同时推进两个不同项目、涉及多个团队，那么很难追踪新功能上线后支持团队解决了多少 issue，或者 QA 测试期间发现了多少 bug
- GitHub 数据源插件提供一系列功能，帮你快速、轻松地可视化 GitHub 活动
- 该插件目前支持以下查询类型

## 导读

2020 年，我们推出了 Grafana 的 GitHub 数据源插件，帮助组织可视化并深入洞察他们使用这个流行版本控制与协作平台的情况。（全文分 4 个小节展开。）

---

此后，数千名用户安装了这个数据源，我们也一直在努力扩展它的能力、让它更易用。本文会细看 [GitHub 数据源插件](https://grafana.com/grafana/plugins/grafana-github-datasource/?pg=blog&plcmt=body-txt)如何让你可视化与团队日常 GitHub 使用、上报的 issue 等相关的关键指标与数据。我们也会回顾关键功能与近期更新，并给出一些有用的资源，帮你今天就安装并开始使用这个数据源。

## 为什么要在 Grafana 里可视化 GitHub

无论你是 SRE、DevOps 工程师、系统管理员还是产品经理，你都需要一个开发与版本控制平台，与团队一起协作项目、上报 issue 与 bug、跟踪 pull request（PR）等等。GitHub 是满足这些需求最广泛使用的平台之一，也彻底改变了整个行业的代码协作方式。

GitHub 是个强大的平台，能让你管理生产级项目所需的一系列任务，但要监控这个平台、确保你满足关键要求与截止期限，可能是件难事。举例来说，你的团队可能在规定时限内解决了所有内部上报的 PR，但外部用户提交的、与产品使用或整体终端用户体验相关的 PR 呢？

类似地，如果你是工程经理或产品负责人，需要同时推进两个不同项目、涉及多个团队，那么很难追踪新功能上线后支持团队解决了多少 issue，或者 QA 测试期间发现了多少 bug。

你当然可以用 GitHub Web UI 跟踪数据、查看仓库状态，但那个 UI 在「把所需数据集中展示在一处」这件事上有所局限。

这正是我们希望用 GitHub 数据源插件解决的挑战：它使用 GitHub API 拉取查询编辑器中定义的数据，然后展示在 Grafana 仪表盘上。

这个数据源由 Grafana Labs 维护，可在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（包括我们慷慨的永久免费层）、[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 与 [Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 中使用。无论你用的是[免费还是企业级 GitHub 账号](https://github.com/pricing)，都能使用这个数据源。

## 关键功能与近期更新

GitHub 数据源插件提供一系列功能，帮你快速、轻松地可视化 GitHub 活动。该插件目前支持以下查询类型：

|  |  |
| --- | --- |
| **查询类型** | **描述** |
| Commits | 查看某个分支上一个或多个文件的提交次数 |
| Issues | 跟踪上报的 issue，如 bug 修复、功能请求等 |
| Contributors | 查看为某个 GitHub 仓库做出贡献的用户 |
| Tags | 查看指向 Git 历史中特定位置的引用 |
| Releases | 查看软件何时发布可部署 |
| Pull requests | 可视化 PR 状态，例如 open 或 closed |
| Labels | 查看 issue、pull request、discussion 等的分类 |
| Repositories | 查看不同项目对应的不同仓库 |
| Milestones | 跟踪仓库中一组 issue 或 PR 的进展 |
| Packages | 查看所有可用 package |
| Vulnerabilities | 查看任何安全漏洞 |
| Projects | 可视化 project（数据的集合） |
| Stargazers | 可视化仓库的 GitHub star 数 |
| Workflows | 可视化 GitHub workflow |
| Workflow usage | 监控 workflow 用量限额 |

### 变量与宏

你可以在仪表盘与查询中使用变量，让它们更动态、更可交互。与其把查询与可视化 GitHub 数据的选项硬编码，变量让你从下拉框里选一个值，就能轻松改变展示的数据。

类似地，你可以在查询语法中使用宏，让查询更动态。例如你可以用 `multiVar` 宏把一个多值变量展开成 GitHub 查询字符串，或用 `day` 宏返回 UTC 时间下的日期。下面是 Query 字段中使用宏 `$__multiVar(prefix,$var)` 的一个示例。

想了解更多变量与宏的内容，请参考我们的[技术文档](https://grafana.com/docs/plugins/grafana-github-datasource/latest/variables-and-macros/?pg=blog&plcmt=body-txt)。

### Annotations

有了 annotation（注解），你可以在图表上叠加事件，让团队成员看可视化时获得额外上下文。例如，借助 GitHub 数据源插件的 annotation，你可以显示与 GitHub 提交、issue、PR、release 和 tag 相关的事件。

想了解更多 annotation 的内容，请查阅我们的[文档](https://grafana.com/docs/plugins/grafana-github-datasource/latest/annotations/?pg=blog&plcmt=body-txt)。

### 缓存

GitHub 数据源的缓存默认开启。它把查询数据临时存起来，相同查询再次发起时自动取用，从而减少仪表盘加载时间、改善用户体验。

> ***注意***：*缓存减少了通过 API 调用 GitHub 的次数。不过如果查询请求过于频繁，仍会受* *[GitHub rate limit](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)* *限制，返回查询结果可能需要最多 5 分钟。*

### GitHub App 认证

作为近期更新的一部分，你现在可以用 [GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app) 认证 GitHub 数据源，作为经典[个人访问令牌（PAT）](https://grafana.com/docs/plugins/grafana-github-datasource/latest/setup/token/?pg=visualize-github-repos-projects-and-more-get-started-with-the-github-data-source-for-grafana&plcmt=in-text#creating-a-personal-access-token-classic)的替代方案。GitHub App 认证通过授予更细粒度的权限、降低权限过大的风险，提供了更强的安全性。

你可以在我们的[文档](https://grafana.com/docs/plugins/grafana-github-datasource/latest/setup/token/?pg=visualize-github-repos-projects-and-more-get-started-with-the-github-data-source-for-grafana&plcmt=in-text#using-github-app-authentication)中学习如何设置 GitHub App 认证。

## GitHub 数据源插件上手指南

我们提供了[详细的分步文档](https://grafana.com/docs/plugins/grafana-github-datasource/latest/setup/?pg=blog&plcmt=body-txt)，讲解如何安装与配置 GitHub 数据源插件。此外，你可以在 [Grafana Play 平台](https://play.grafana.org/d/bdnahipisghdsa/getting-started-with-grafana-play?from=now-1h&to=now&timezone=browser)上找到[实时、可交互的仪表盘示例](https://play.grafana.org/d/cdgx261sa1ypsa/github-single-repo-with-overrides)，它们展示了插件的用法。

同样在 Grafana Play 上，你还能[找到示例](https://play.grafana.org/d/d5b56357-1a57-4821-ab27-16fdf79cab57/github3a-queries-and-multi-variables?from=now-24h&to=now&var-repo=grafana%2Fgrafana&var-repo=grafana%2Fk6&var-repo=grafana%2Floki&var-repo=grafana%2Fmimir&var-repo=grafana%2Ftempo)，了解如何用 GitHub 数据源拉取仓库中 issue 的数据，以及在查询中使用多个变量值。

最后，我们在 Grafana 仪表盘市场里有一批[为 GitHub 数据源预先配置好的仪表盘](https://grafana.com/grafana/dashboards/?dataSource=grafana-github-datasource&pg=visualize-github-repos-projects-and-more-get-started-with-the-github-data-source-for-grafana&plcmt=in-text)，还有[分步说明](https://grafana.com/docs/plugins/grafana-github-datasource/latest/sample-dashboards/?pg=visualize-github-repos-projects-and-more-get-started-with-the-github-data-source-for-grafana&plcmt=in-text#use-pre-configured-dashboards)讲怎么导入它们。

下图示意查询从编辑器到面板的数据流：

```
   ┌───────────────────────────────┐
   │ Grafana Dashboard             │
   │  变量：$repo、$milestone ...   │
   └───────────────┬───────────────┘
                   │ 变量求值（含 multiVar 宏展开）
                   ▼
   ┌───────────────────────────────┐
   │ Query Editor                  │
   │  Query Type = Pull requests   │
   │  Owner/Repo = $repo           │
   └───────────────┬───────────────┘
                   │
                   ▼
   ┌───────────────────────────────┐        ┌──────────────────┐
   │ 插件缓存                       │──命中──▶│ 直接返回结果      │
   │  （默认启用）                  │        └──────────────────┘
   └───────────────┬───────────────┘
                   │ 未命中
                   ▼
   ┌───────────────────────────────┐
   │ GitHub REST API               │
   │  （受 rate limit 约束）        │
   └───────────────┬───────────────┘
                   │
                   ▼
   ┌───────────────────────────────┐
   │ 面板 / Annotation / Alert      │
   └───────────────────────────────┘
```

## 想参与进来吗？

我们很想听听你对 GitHub 数据源插件的反馈，以及我们未来可以怎么改进它。请试用一下并告诉我们你的想法，也欢迎考虑[参与贡献](https://github.com/grafana/github-datasource/issues)！另外再提一次，如果你想获得更多上手帮助，请查阅我们的[技术文档](https://grafana.com/docs/plugins/grafana-github-datasource/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这类「把 SaaS 平台当数据源」的插件有个共同的结构性问题：SaaS API 返回的多是对象列表（issue 列表、PR 列表），而 Grafana 面板期望的是「带时间戳的数值序列」。插件的工作就是把这层语义差补上——按时间窗聚合计数、把对象字段映射成标签，然后交给面板渲染。也正因如此，GitHub 的 rate limit、缓存时长、查询时间范围三者需要一起调，否则很容易出现「面板加载慢」甚至「429」的情况。

---

## 总结

**关键结论**

- 2020 年，我们推出了 Grafana 的 GitHub 数据源插件，帮助组织可视化并深入洞察他们使用这个流行版本控制与协作平台的情况
- GitHub App 认证通过授予更细粒度的权限、降低权限过大的风险，提供了更强的安全性
- 类似地，如果你是工程经理或产品负责人，需要同时推进两个不同项目、涉及多个团队，那么很难追踪新功能上线后支持团队解决了多少 issue，或者 QA 测试期间发现了多少 bug

**行文脉络**

- 为什么要在 Grafana 里可视化 GitHub
- 关键功能与近期更新
- GitHub 数据源插件上手指南
- 想参与进来吗？

*（本段由正文结构与核心要点自动整理。）*
