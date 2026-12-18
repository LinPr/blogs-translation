# Grafana 8.1 发布：全新 Geomap 与 Annotations 面板、插件管理更新等

> 原文标题：Grafana 8.1 released: New Geomap and Annotations panels, updated plugin management, and more
> 原文链接：https://grafana.com/blog/grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more/
> 发布日期：2021-08-06

---

## 核心要点

- Grafana 8.1 带来两个新面板：Geomap 取代 WorldMap，支持自定义底图瓦片层、OSM 与多种 ArcGIS 图层，并可在 light/dark 主题间切换；Annotations 面板让标注可列表化、按 tag 查询并即时过滤。
- 既有面板同步增强：Time Series 面板开始支持标注（annotations），并可按阈值给折线着色。
- Transformations 新增「用查询结果动态设置面板配置」与「行转字段」两项能力，每个 transformation 还带上了上下文相关的用法说明。
- 日志与链路侧新增 Prettify JSON 选项；把 span 跳到 Loki 查询时的默认行为改成只查 span 实际起止的那段时间，而不是固定 1 小时。
- 插件管理有了新 UX，并且能一边浏览新插件一边看到哪些已安装；该功能以 beta 形式藏在 feature flag 后面，8.0 的「不重启加载插件」是它的前置。
- 企业版能力进展：细粒度访问控制扩展到 Explore 模式、LDAP/SAML 配置、admin/stats 与 admin/settings 页面的权限，并允许调整内建 Viewer/Editor/Admin 角色的部分权限；Reporting 调度器支持自定义间隔、起止日期、仅工作日等；白标可自定义加载 logo。

## 导读

8.1 是一个典型的「小版本、大面积」更新：没有颠覆性改动，但把 8.0 推出的可组合化方向往前推了一格——Geomap 终于替掉了年久失修的 WorldMap，Annotations 从「藏在角落的功能」变成可浏览、可检索的一等公民，插件管理则继续朝着「像应用商店一样」演进。对企业用户来说，更值得关注的是细粒度访问控制的权限项扩容和 Reporting 调度器的灵活化。读完这篇你能判断哪些特性值得立刻升级去用、哪些还带着 beta 标签需要谨慎。

---

我们很高兴地宣布 Grafana 8.1 发布。这个版本延续了我们「可组合、开放的可观测性平台」的承诺：既带来新的可视化与动态面板配置能力，也扩展了我们在 Grafana 8.0 中推出的功能。

[获取 8.1](https://grafana.com/get/?utm_source=blog&utm_campaign=v81)

借助 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)，你几分钟内就能上手 Grafana。我们有免费和付费的 Grafana Cloud 方案来适配各种使用场景——[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

下面进入 8.1 的重点。

## 推出 Geomap 面板

8.1 引入的两个新面板中的第一个是 Geomap 面板。Geomap 面板是大家期待已久的 WorldMap 面板替代品。

Geomap 面板带来了一些令人兴奋的新增能力，包括定义自定义底图瓦片层。面板还内置了多种地图图层选项，例如 Open Street Maps 和若干 ArcGIS 选项，以及原有的 Carto 瓦片集。如果你喜欢当前的 Carto 地图，还可以在浅色和深色主题之间切换。

其他新特性包括：可以定义数据图层、显示当前地图比例尺，以及在同一个 dashboard 上的多个 Geomap 面板之间共享同一个视图。你可以在 [Geomap 面板文档](https://grafana.com/docs/grafana/latest/visualizations/geomap/?pg=blog&plcmt=in-text)里探索可用的选项。

## 全新的 Annotations 面板

Grafana 8.1 还包含 Annotations 面板。我们从用户那里得知，找到并探索标注（annotations）可能相当困难。Annotations 面板提供了可配置的视图，用来查看某个 dashboard 上、乃至整个组织范围内正在使用的标注。

这个新面板让你可以列出标注，也可以按 tag 查询标注。你甚至可以在面板内按 tag 实时过滤。配置项请见 [Annotations 面板文档](https://grafana.com/docs/grafana/next/panels/visualizations/annotations/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。

## 既有面板的新特性

说到标注，Time Series 面板现在也支持标注了。Time Series 面板现在还能按阈值给折线着色。

Transformations 也有若干重要更新，包括可以动态地[用查询结果设置面板配置](https://grafana.com/docs/grafana/next/panels/transformations/config-from-query/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)、[把行转换为字段](https://grafana.com/docs/grafana/next/panels/transformations/rows-to-fields/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)，以及为每个 transformation 新增了一个说明区域，提供一些快速的、上下文相关的使用指引。

> 💡 **译注**：「用查询结果设置面板配置」这项能力的意义在于把面板从「静态配置」变成「可被查询驱动」。例如单位、阈值、甚至颜色映射都可以由一条查询返回的字段决定，这样一个 dashboard 就能通过模板变量切换服务、并自动跟随该服务的配置，而不必为每个服务复制一份面板。它同时也是 Grafana 后续「动态 dashboard」方向的基础构件。

## 日志与链路

Grafana 8.1 的改动远不止可视化。在日志与链路方面，探索日志时新增了 Prettify JSON 选项。我们还改动了创建「1 小时 span 的 Loki 查询」时的一些默认行为：现在只查询 trace span 实际开始的那段时间、以及 span 的持续时长。还有其他改动，可在 [Grafana 文档的 trace to logs 章节](https://grafana.com/docs/grafana/next/datasources/tempo/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text#trace-to-logs)中了解。

## 插件与数据源

插件和插件管理在 Grafana 体验中的核心地位日益凸显。Grafana 8.1 带来了全新的插件管理 UX，它建立在 8.0 发布的「无需重启 Grafana 即可加载插件」能力之上。现在你在浏览新插件时，也能看到哪些插件已经安装。新的插件管理 UX 目前以 beta 形式提供，位于 feature flag 之后。[这里可以了解如何开启](https://grafana.com/docs/grafana/latest/plugins/catalog/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。

数据源也有一些改进，包括 MySQL 数据源的时区支持，以及我们与 Elastic 合作推进的一些 Elasticsearch 数据源特性，例如支持搜索 frozen indices、rate aggregation、"top_metrics" aggregation 等。[更多关于这些特性的内容见这篇近期博客](https://grafana.com/blog/2021/07/29/how-were-working-with-the-elastic-team-to-make-the-elasticsearch-data-source-for-grafana-even-more-powerful/?src=li&mdm=social&pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。

## 企业版特性

这些特性包含在企业版中。你可以在[产品页面](https://grafana.com/products/enterprise/grafana/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)进一步了解 Grafana Enterprise，并[联系我们获取演示](https://grafana.com/contact?about=grafana-enterprise-stack&plcmt=blog&pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more)。

### 细粒度访问控制新增权限项

[细粒度访问控制在 8.0 中作为 beta 特性发布](https://grafana.com/blog/2021/06/23/new-in-grafana-enterprise-8.0-fine-grained-access-control-for-reporting-and-user-management/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)，让企业版用户能够自定义访问 Users、Orgs、LDAP 设置和 Reports 的权限。

在 8.1 中，你现在可以授予或撤销 Viewer、Editor 或 Admin 使用 Explore 模式、配置 LDAP 或 SAML 设置、查看 admin/stats 或 admin/settings 页面的权限。如果你希望用户的权限与某个内建角色的默认权限不同，也可以修改内建 Viewer、Editor、Admin 角色的一部分权限。

关于细粒度访问控制（仍处于 beta）的概述和可用权限的完整列表，见[细粒度访问控制](https://grafana.com/docs/grafana/latest/enterprise/access-control/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)文档。

### 新增并改进的报表调度器

灵活性是我们对报表调度器的目标。在 8.1 中，你可以选择按自定义间隔发送报表，例如每 4 小时或每 2 周。你也可以通过提供起止日期，让报表只在一段有限时间内发送；或者只在工作日发送，或者只在每月最后一天发送。这次改动伴随着 Reporting 近期的一些其他改进，比如可以为报表选择模板变量，以及撰写报表的 UX 得到改善。详见 [Grafana Enterprise Reporting](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text) 文档。

### Grafana 加载 logo 的白标定制

Grafana Enterprise 的白标能力让你可以改变 Grafana 的外观与观感，使其契合你的产品或公司品牌。在 8.1 中，你可以自定义 Grafana 在用户浏览器中加载时显示的 logo。准备一个你最炫的 gif 吧！关于如何配置它，以及其他 Grafana UI 元素（如角标 logo 和应用页脚），见 [Grafana Enterprise 文档](https://grafana.com/docs/grafana/next/enterprise/white-labeling/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。

## 获取更多信息

想快速了解更多的特性，可以看我们的 [8.1 新特性页面](https://grafana.com/docs/grafana/next/whatsnew/whats-new-in-v8-1/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。完整的新特性、变更与 bug 修复列表，请查阅[文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v8-0/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)和[发布说明](https://grafana.com/docs/grafana/latest/release-notes/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。欢迎到我们的[社区论坛](https://community.grafana.com?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)讨论任何新特性、工作流，或者如何把这些改动用到你的 dashboard、查询和可视化里。

## 升级 Grafana

[现在就可以下载 Grafana 8.1，或在云端试用](https://grafana.com/get/?utm_source=blog&utm_campaign=v81&pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。

关于升级 Grafana 安装的更多信息，请参考[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafana-8-1-released-new-geomap-and-annotations-panels-updated-plugin-management-and-more&plcmt=in-text)。

## 致谢

衷心感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **Geomap 是这次最值得升级的理由**：WorldMap 长期缺乏维护，Geomap 把图层、底图、比例尺、跨面板视图共享都补齐了，地理类看板可以整体迁移过来。
- **Annotations 从附属功能变成可运营的对象**：能在面板里按 tag 列出和实时过滤标注，意味着「谁在什么时候发过什么事件」第一次可以被系统地检索。
- **8.1 的两处默认行为变更需要注意**：trace 跳 Loki 时默认只查 span 的实际时长而不再固定 1 小时，依赖「前后各多看一段」的排查习惯会受影响；插件管理新 UX 在 feature flag 后，别在正式环境直接指望它。
- **企业版的价值集中在治理侧**：细粒度访问控制把权限粒度推进到 Explore、LDAP/SAML 配置和 admin 页面；Reporting 调度器支持自定义间隔、有限期发送和仅工作日，适合固定节奏的对外汇报。
- **适用边界**：小版本升级通常风险低，但 8.1 改动了日志查询默认行为、且插件管理 UX 仍是 beta，升级前建议在预发环境先验证这两处。
- 一句话概括：8.1 没有大新闻，但把 8.0 铺好的「可组合」地基又夯实了一层——新的地图、可检索的标注、以及更像应用商店的插件体系。
