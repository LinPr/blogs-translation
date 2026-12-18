# Grafana v5.3 发布

> 原文标题：Grafana v5.3 Released
> 原文链接：https://grafana.com/blog/grafana-v5-3-released/
> 发布日期：2018-10-11

---

## 核心要点

- Google Stackdriver 成为内置核心数据源：用 GCE service account 的 key 文件做 server-to-server 认证，支持告警、heatmap 与基础变量，但仍缺 templating queries，处于 beta。
- Stackdriver 是第一个支持「单位自动探测」的核心插件：Grafana 自动把 Stackdriver 的单位类型映射到 Grafana 单位，Y 轴直接显示正确量纲。
- TV / Kiosk 模式改成三档循环：隐藏侧边栏 → 隐藏整个顶栏 → 按 Esc 回默认；视图模式会写进 URL，因此 playlist 可以指定模式启动。
- 通知提醒（notification reminders）配置在通知渠道上而非单条告警上，一旦设置会影响该渠道下的所有告警。
- Postgres 获得图形化查询构建器；GitLab OAuth 可按组过滤；native annotations 支持用模板变量过滤 tag；新增 `Text box` 变量类型。

## 导读

这是 Grafana 5.3 稳定版的发布公告，按特性分节，每节都附带了文档链接。七项内容里权重最高的是 Google Stackdriver 成为核心数据源——它同时带来了两项此前只有外挂才有的能力：告警与单位自动探测。TV/Kiosk 的改造解决的是「值班大屏怎么少点几次鼠标」，把视图模式做成可编码进 URL 的状态。告警侧的提醒功能把「问题一直没修好就一直提醒」从外部 Alertmanager 搬进了 Grafana 内部。读完你能判断 5.3 里哪些特性和自己的部署相关，也能知道哪些还是 beta、哪些会影响到升级后的告警行为。

##v5.3 稳定版发布！Grafana v5.3 带来新特性、大量增强与 bug 修复。本文详细介绍主要的新特性与增强。

- [Google Stackdriver](#google-stackdriver) 成为核心数据源！
- [TV 模式](#tv-与-kiosk-模式)改进，更易用
- [告警](#通知提醒)支持通知提醒
- [Postgres](#postgres-查询构建器)获得新的查询构建器！
- [OAuth](#改进的-gitlab-oauth-支持)对 GitLab 的支持改进
- [注解](#注解)支持模板变量过滤
- [变量](#变量)支持自由文本

## Google Stackdriver

Grafana v5.3 内置了对 [Google Stackdriver](https://cloud.google.com/stackdriver/) 的支持，让你能在 Grafana 中可视化 Stackdriver 指标。

上手这个插件很简单。只需创建一个有 Stackdriver API scope 访问权限的 GCE service account，从 Google 下载 service account 的 key 文件，在 Grafana 的 Stackdriver 数据源配置页上传它，你就得到一个安全的 server-to-server 认证配置。与其他核心插件一样，Stackdriver 内置支持告警，同时也支持 heatmap 与基础变量。

如果你已经习惯 Stackdriver Metrics Explorer 的界面，会发现 Grafana 的查询编辑器与它有很多相似之处。可以用通配符和正则表达式添加过滤条件。你可以做 Group By、Primary Aggregation 与 Alignment。

Alias By 让你按自己的意愿格式化图例，这是 Metrics Explorer 里还没有的特性。另外两个只有 Grafana 插件才支持的特性是：在查询编辑器里手动设置 Alignment Period，以及添加 Annotations 查询。

Grafana 的 Stackdriver 插件支持单位自动探测。Grafana 会尝试把 Stackdriver 的单位类型映射到 Grafana 中对应的单位类型，映射成功时面板的 Y 轴会自动更新，显示正确的计量单位。这是第一个提供单位探测支持的核心插件，我们打算在不久的将来把这一支持扩展到其他核心插件。

该数据源仍处于 `beta` 阶段，意思是它正在积极开发中，还缺一个重要特性——模板化查询（templating queries）。请试用，但要注意它可能还会变化、也可能有 bug。我们非常希望听到你的反馈。

关于如何上手与使用，请阅读 [在 Grafana 中使用 Google Stackdriver](https://grafana.com/docs/features/datasources/stackdriver/)。

> 💡 **译注**：用 service account key 文件而不是 OAuth 用户授权，是「服务端代理访问」这种数据源模式的必然选择。Grafana 后端代替浏览器去调云厂商 API，因此需要一份长期有效、不依赖任何真人登录的凭据；service account key 正好满足，代价是这把 key 一旦泄露就是永久凭据，必须靠轮换和最小 scope 来兜底。这也解释了为什么同期的云数据源（Stackdriver、CloudWatch）都走同一条路——前端 OAuth token 会在几小时后过期，无法支撑一条长期运行的告警规则。

## TV 与 Kiosk 模式

我们改进了 TV 与 kiosk 模式，让它更易用。现在顶栏上有一个图标，可以让你循环切换不同的视图模式。

1. 第一种视图模式下，侧边栏与顶栏上的大部分按钮会被隐藏。
2. 第二种视图模式下，顶栏完全隐藏，只显示 dashboard 本身。
3. 按 escape 键回到默认视图模式。

切换视图模式时，URL 会更新以反映所选模式。这样就能以指定视图模式打开某个 dashboard。此外，这也让 [playlist](https://grafana.com/docs/reference/playlist) 能以指定视图模式启动。

## 通知提醒

你在用 Grafana 告警，并且有些通知比其他的更重要？那么可以设置提醒，让系统持续告警直到问题被修复。提醒是在通知渠道上设置的，会影响使用该渠道的所有告警。关于提醒为什么对你有用的更多例子，见[多序列](https://grafana.com/docs/alerting/rules/#multiple-series)。

在这里了解如何启用与配置提醒。

## Postgres 查询构建器

Grafana 5.3 为 Postgres 带来了新的图形化查询构建器。这让 Postgres 的集成方式更贴近其他数据源，也让高级用户与初学者都能更容易地处理 Postgres 中的时间序列。更多内容见[文档](https://grafana.com/docs/features/datasources/postgres/#query-editor)。

## 改进的 GitLab OAuth 支持

Grafana 5.3 为 GitLab 带来了新的 OAuth 集成，可以配置为只允许特定 GitLab 组的成员通过认证。这样就能在共享环境中使用 GitLab OAuth 搭配 Grafana，而不必给所有人开放 Grafana 访问权限。了解如何启用与配置见[文档](https://grafana.com/docs/auth/gitlab/)。

## 注解

Grafana 5.3 改进了对[原生注解](https://grafana.com/docs/reference/annotations/#native-annotations)的支持，使得按 tag 过滤时可以使用模板变量。更多内容见[文档](https://grafana.com/docs/reference/annotations/#query-by-tag)。

## 变量

Grafana 5.3 带来一种全新的变量类型，名为 `Text box`，让为变量提供自由文本输入更简单、更顺手。这个新变量类型会显示为一个自由文本输入框，可带一个预填的默认值。

## 更新日志

查看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 获取新特性、变更与 bug 修复的完整列表。

## 总结

- 升级 5.3 前先确认一件事：通知提醒是渠道级配置，绑错渠道会把「一直提醒」扩散到该渠道下的所有告警，改完要按告警重要性重新梳理渠道划分。
- Stackdriver 是 beta，缺 templating queries，意味着还不能用变量做多 project／多资源的动态切换，只适合固定几块图的场景。
- 单位自动探测看起来是小功能，实际影响的是「同一块面板里多序列对比」——单位不统一时 Y 轴会静默说谎，这类错误极难在图上肉眼发现。
- TV/Kiosk 的视图模式写进 URL，真正的收益是 playlist 可编程：可以用脚本或 URL 直接拉起一块无边框大屏，不再依赖浏览器插件。
- GitLab OAuth 按组过滤解决了共享环境下的准入问题，但它是「组」粒度而非「角色」粒度，Grafana 内的 Org/Role 仍需另行配置。
