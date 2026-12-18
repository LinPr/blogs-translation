# Grafana v6.7 发布：Dashboard、Google Sheets、Azure OAuth 等

> 原文标题：Grafana v6.7 released: Dashboards, Gdocs, Azure OAuth and more
> 原文链接：https://grafana.com/blog/grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more/
> 发布日期：2020-03-20

---

## 核心要点

- **Query history**（beta）让 Explore 里跑过的查询可回看、可加注释、可分享链接、可加星标，但数据只存在浏览器本地，不跨用户共享。
- 新增 **Azure AD OAuth** 集成，可以直接在 Azure Portal 里把用户和组映射到 Grafana 角色；Enterprise 版还能把 Azure 组与 Grafana Team 做 Team Sync。
- 新增 `min_refresh_interval` 配置，管理员可在全局限制 dashboard 自动刷新的下限，防止过低刷新率压垮数据源。
- Stackdriver 数据源加了 **Project Selector**，同一个 service account 授权的多个 GCP 项目可以在不换数据源的情况下切换查询。
- Enterprise 版补充了 white labeling 的应用标题自定义、Reporting 的超时与并发配置、dashboard 直接导出 PDF，以及报表的横向（landscape）模式。
- 报表版面固定：竖版每页 3 个 panel，横版每页 2 个 panel。

## 导读

这是 Grafana v6.7 的发布公告，回答的是「这个版本给日常用 Grafana 的人加了什么」。对 OSS 用户来说，实质增量有三处：Explore 的查询历史、限制刷新率的管理开关、以及 Stackdriver 的多项目切换；对 Enterprise 用户来说，重点在报表（PDF 导出、横版、超时/并发控制）与 Azure AD 的团队同步。读完你会知道哪些能力在 OSS、哪些需要 Enterprise，以及 `min_refresh_interval` 和 Reporting 的两条配置具体怎么写。

---

本版本包含对授权（Authorization）和 Enterprise 报表能力的改进，以及一个用于 Google Sheets 的新插件。详情见下文。

## 亮点

- [**Dashboard：**](#enforce-minimum-dashboard-refresh-interval)[强制最小刷新间隔](#enforce-minimum-dashboard-refresh-interval)
- **数据源：** Google Sheets 数据源
- [**Explore：**](#query-history)[查询历史](#query-history)
- [**授权：**](#azure-oauth)[Azure OAuth](#azure-oauth)
- [**Stackdriver：**](#stackdriver-project-selector)[项目选择器](#stackdriver-project-selector)
- [**Enterprise：**](#white-labeling-customizes-application-title)[应用标题的 white labeling](#white-labeling-customizes-application-title)
- [**Enterprise：**](#reporting-configuration-for-timeout-and-concurrency)[报表的超时与并发配置](#reporting-configuration-for-timeout-and-concurrency)
- [**Enterprise：**](#export-dashboard-as-pdf)[把 dashboard 导出为 PDF](#export-dashboard-as-pdf)
- [**Enterprise：**](#report-landscape-mode)[报表横向模式](#report-landscape-mode)
- [**Enterprise：**](#azure-oauth-team-sync-support)[Azure OAuth 的 Team Sync 支持](#azure-oauth-team-sync-support)

## 通用功能

通用功能在 Grafana 所有版本中都可用。

### 查询历史

> BETA：查询历史是 beta 功能。它保存在你的浏览器本地，不会与他人共享。

查询历史是一项新功能，让你查看并操作之前在 Explore 中运行过的查询。你可以把查询加回 Explore 的查询编辑器、写注释、创建并分享 URL 链接、给自己常用的查询加星标等等。加星标的查询会显示在 Starred 标签页，这样经常跑的查询不必每次从头敲。

在 [Explore](https://grafana.com/docs/grafana/latest/features/explore/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text) 中进一步了解查询历史。

> 💡 **译注**：「存在浏览器本地」是个容易被忽略的边界。查询历史落在浏览器的 localStorage 里，因此换一台机器、换一个浏览器、或者清掉站点数据，历史就没了；团队里也没法互相看到对方跑过什么。Grafana 后来把它做成了可选的服务端存储（query history 的 `enabled` 配置），正是为了解决「排障时想抄同事的查询」这个真实需求。所以在 6.7 上不要把它当审计或知识共享手段。

### Azure OAuth

Grafana v6.7 带来了针对 Microsoft Azure Active Directory 的新 OAuth 集成。你现在可以在 Azure Portal 中把用户和组分配到 Grafana 角色。启用与配置方法见 [Azure AD OAuth2 authentication](https://grafana.com/docs/grafana/latest/auth/azuread/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text)。

### 强制最小 dashboard 刷新间隔

允许过低的 dashboard 刷新间隔，会给数据源和 Grafana 带来严重负载。Grafana v6.7 允许你限制 dashboard 的刷新间隔，使其无法被设为低于给定值。这为管理员提供了一种在全局层面控制 dashboard 刷新行为的手段。

更多信息及启用方法，请参考 [Configuration](https://grafana.com/docs/grafana/latest/installation/configuration/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text#min-refresh-interval) 中的 `min_refresh_interval`。

### Stackdriver 项目选择器

Grafana 中的 Stackdriver 数据源只针对一个 service account 配置，而该 service account 在 Google Cloud Platform（GCP）里总是关联一个默认项目。根据你在 GCP 中的设置，这个 service account 可能被授予了除默认项目之外更多项目的访问权限。

在 Grafana 6.7 中，贡献者增强了查询编辑器，新增项目选择器，让你无需切换数据源就能查询不同项目。非常感谢 [Eraac](https://github.com/Eraac)、[eliaslaouiti](https://github.com/eliaslaouiti) 和 [NaurisSadovskis](https://github.com/NaurisSadovskis) 促成此事！

## Grafana Enterprise 功能

通用功能同样包含在 Grafana Enterprise 版软件中。

### White labeling 自定义应用标题

本版本新增一个 white-labeling 选项，用于自定义应用标题。配置方法见 [White labeling](https://grafana.com/docs/grafana/latest/enterprise/white-labeling/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text)。

```ini
[white_labeling]
# Set to your company name to override application title
app_title = Your Company
```

### 报表的超时与并发配置

本版本为报表（reporting）功能的渲染请求增加了更多配置。你可以在配置中设置单个 panel 渲染请求的超时时间，以及调用渲染服务的最大并发数。做法见 [Reporting](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text)。

```ini
[reporting]
# Set timeout for each panel rendering request
rendering_timeout = 10s
# Set maximum number of concurrent calls to the rendering service
concurrent_render_limit = 10
```

### 把 dashboard 导出为 PDF

该功能允许你把 dashboard 导出为 PDF 文档。所有 dashboard panel 都会被渲染成图片并加入 PDF 文档。详见 [Export dashboard as PDF](https://grafana.com/docs/grafana/latest/enterprise/export-pdf/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text)。

### 报表横向模式

现在你的报表可以使用竖向或横向模式。竖版每页渲染三个 panel，横版每页两个 panel。

由于这一变更，[Reporting](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text) 的文档已同步更新。

### Azure OAuth 的 Team Sync 支持

在使用 Microsoft Azure AD 配置 OAuth 时，你现在可以把 Azure 组与 Grafana 中的 Team 同步。详见 [Team sync](https://grafana.com/docs/grafana/latest/enterprise/team-sync/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text)。

## Changelog

完整的新功能、变更与 bug 修复列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 升级 Grafana

下载链接见[下载页面](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v67&pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text)。

升级 Grafana 安装的更多信息见 [Upgrading](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafana-v6-7-released-dashboards-gdocs-azure-oauth-and-more&plcmt=in-text)。

## 致谢

衷心感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **OSS 侧真正的运维价值是 `min_refresh_interval`**：它把「某个 dashboard 设了 1s 刷新」这种个体行为升级为全局护栏，成本是那些确实需要秒级刷新的看板也得接受这个下限。
- **查询历史在 6.7 是浏览器私有物**：适合自己重复跑查询，不适合当团队知识库或审计日志；升级后若发现「同事看不到我的历史」，那是设计如此。
- **Azure AD 集成分两层**：OSS 能做的是把 Azure 用户/组映射到 Grafana 角色；把 Azure 组同步为 Grafana Team 属于 Enterprise 的 Team Sync。
- **Reporting 的三个配置要一起调**：`rendering_timeout` 定单 panel 上限，`concurrent_render_limit` 定对渲染服务的并发压力量，两者不匹配时要么 PDF 里出现空白 panel，要么渲染服务被打满。
- 容易踩的坑：PDF 导出与报表都依赖外部 image renderer，升级后没装或没升级 renderer 插件时，这些 Enterprise 功能会直接失败，而不是静默降级。
