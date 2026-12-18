# Grafana 8.4 发布：新面板、更好的查询缓存、更强的安全性与无障碍特性，还有更多

> 原文标题：Grafana 8.4 release: new panels, better query caching, increased security, accessibility features, and more!
> 原文链接：https://grafana.com/blog/grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/
> 发布日期：2022-02-18

---

## 核心要点

- Grafana 8.4 的主线是「让不熟悉开发工具和可观测性的用户也能上手」：新增面板选项、面板标题里显示 `$__interval`，以及一批键盘导航与屏幕阅读器改进。
- Bar chart 支持时间作为 x 轴并用字段属性给柱子上色，Geomap 支持跨多个图层的数据链接 tooltip。
- Loki 的 full-range logs volume 直方图默认开启：直方图反映**整个所选时间范围**的日志分布，而不再只覆盖前 1000 行；可用 `fullRangeLogsVolume` 特性开关关闭，计划在 8.5 移除该开关。
- 查询缓存现在可测量命中率、可手动清除某个数据源的缓存；Grafana Cloud Pro/Advanced 默认可用，Grafana Enterprise 建议配 Redis 或 Memcached。
- 安全侧补齐三件事：细粒度访问控制可授予 team（beta）、数据库加密密钥支持 Google Cloud KMS 与 Hashicorp Vault、SAML 用户可在不同组织映射不同角色。
- Recorded queries 走出特性开关，Grafana Enterprise 与 Grafana Cloud 付费档正式可用；告警新增 mute timings 与 Alert Panel 自定义分组。

## 导读

这是 Grafana 8.4 的发布说明。8.4 没有引入新的大概念，而是三条线同时推进：让新手更容易上手（新面板、标题变量、无障碍）、让大盘更快更省（查询缓存可观测、recorded queries 转正）、让企业数据更安全（细粒度权限、KMS、SAML 多组织）。文中对每一项都说明了适用版本（Grafana OSS / Enterprise / Cloud）和开启方式，读完后你能判断哪些特性需要额外配置、哪些在 Cloud 上开箱即用。

---

Grafana 8.4 来了！

[获取 8.4](https://grafana.com/get/?utm_source=blog&utm_campaign=v84)

本次发布包含一系列更新，聚焦于让 Grafana 更易用、提升性能，并保障你的数据安全。完整的新功能与能力列表，请参阅 [What's New in Grafana 8.4](https://grafana.com/docs/grafana/next/whatsnew/whats-new-in-v8-4/?pg=blog&plcmt=body-txt) 文档。

你可以通过 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 在几分钟内开始使用 Grafana。我们提供免费与付费的 Grafana Cloud 套餐，适应各种使用场景——[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。

## 易用性

Grafana 当然也有一批专家用户。但 8.4 的目标群体，是那些对开发工具、可观测性乃至 Grafana 本身都不太熟悉的用户，帮助他们轻松上手构建仪表盘、可视化自己的数据。我们也新增了面板与图表，以及让 Grafana 更易访问的特性。以下是 [Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 中部分亮点：

### 分享播放列表（playlists）

现在你可以像分享仪表盘一样分享播放列表链接，从而方便地在多台设备或 kiosk 上配置同一个播放列表。

### 新的面板选项

**Bar chart** 我们扩展了柱状图：现在可以用时间作为 x 轴，用字段属性给柱子着色，并更有效地使用 label。

**Geomap** Geomap 现在支持跨多个图层、带数据链接的 tooltip。

### 面板标题中的 $__interval 与 $__interval_ms

作为一项受欢迎的老特性，全局变量让 Grafana 能自动计算一个间隔，用于在查询中按时间聚合指标。然而在此之前，如果不进入面板编辑模式，就无法知道某个面板实际用的是哪个间隔。当一个仪表盘上有多个面板时，这会让人困惑。

在 Grafana 8.4 中，我们支持在面板标题里使用 $__interval 与 $__interval_ms，这样任何查看该面板的人都能看出应用的是哪个间隔。

> 💡 **译注**：`$__interval` 是 Grafana 按时间范围与像素宽度自动推算的步长，同一条 PromQL 在不同时间范围下会得到不同的采样间隔，进而影响曲线平滑度和查询成本。把它显示在标题里，等于把「当前这张图到底按多粗的粒度聚合」这件事摊开给看板的人——排查「为什么两张大屏数字对不上」时，这一行字往往就是答案。

### 新的无障碍特性

去年，我们阐明了[对无障碍的承诺](https://grafana.com/accessibility/?pg=blog&plcmt=body-txt)。延续这一使命，Grafana 8.4 改进了整体用户体验，使产品对所有潜在用户都可用、可访问，包括残障人士。

Grafana 主导航栏现在有更好的键盘导航，我们增加了焦点状态（focus states），并移除了键盘陷阱（keyboard traps）。

我们还确保通用组件——tooltip、取色器、模态框、下拉框等——都可以用键盘操作，这些区域的焦点陷阱与屏幕阅读器支持也得到了改进。

图表是这次改动较大的部分，它原本是我们无障碍能力最受限的区域之一。从 8.4 起，用户可以在时间序列面板上移动光标，并用键盘方向键做范围选择。

### 全范围日志量直方图（full-range logs volume）

在 Grafana 8.4 中，我们为 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 数据源默认启用了全范围日志量直方图。使用 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 查询 Loki 的用户，现在看到的直方图反映的是所选时间范围内日志行的分布。此前，直方图只覆盖最先返回的 1000 行日志所在的时间范围。

Loki 数据源的全范围日志量直方图仍然可以通过把 Grafana 的 `fullRangeLogsVolume` 特性开关设为 false 来关闭。我们预计用户选择关闭的唯一原因，是全范围直方图会给 Loki 增加查询负载。来自早期 OSS 采用者的反馈以及我们自己的内部测试都表明，这点负载增长不会成为问题，但我们暂时保留这个开关作为安全兜底。我们打算在 Grafana 8.5 中移除它。

> 原文此处用两张截图对比改动前与改动后：改动前的直方图只覆盖「最先返回的 1000 行日志」所在的时间段，改动后的直方图覆盖整个所选时间范围，因此能如实反映日志量随时间的变化。

## 性能改进

查询缓存能提升性能与用户体验，同时降低 Grafana 的[总体拥有成本（TCO）](https://grafana.com/go/webinar/tco-of-observability/?pg=blog&plcmt=body-txt)。当你能更快地跑查询、加载数据时，就能更有效地探索和解决问题。而当相当比例的查询根本不会打到数据源时，你消耗的资源更少，可能付的钱也更少。

### 度量并改进查询缓存

[查询缓存](https://grafana.com/blog/2021/09/02/reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud?pg=grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more&plcmt=in-text)通过把查询结果临时存入缓存，显著降低 Grafana 仪表盘的加载时间与成本。现在你可以度量查询缓存的命中率，看看它替你省下了多少查询——以及多少时间与金钱。你也可以用这些度量来调整缓存的 TTL，在性能与「看到秒级新鲜数据」之间取得平衡。

现在你还可以手动清除某个数据源的缓存，以防数据变陈旧，让下一批查询真正打到数据源本身。

所有 Grafana Cloud Pro 与 Advanced 客户默认可用缓存。（注意：它需要按数据源配置。在数据源设置里有一个 caching 标签页，你可以决定何时开启、缓存多久。）

缓存同样在 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 中可用。为了最佳性能与可靠性，我们建议用 Redis 或 Memcached 来配置。了解更多请参阅 [Grafana Enterprise 文档中的查询缓存](https://grafana.com/docs/grafana/next/enterprise/query-caching/?pg=blog&plcmt=body-txt)。

![查询缓存的路径：面板查询先落到 cache，命中即返回；只有 miss 时才回源数据源，回源结果再写回缓存。](/images/posts/grafana/861-grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/01-query-cache.svg)

### 开箱即用的 recorded queries

一些流行的数据源[插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)，例如 [ServiceNow](https://grafana.com/grafana/plugins/grafana-servicenow-datasource/?pg=blog&plcmt=body-txt) 和 [Jira](https://grafana.com/grafana/plugins/grafana-jira-datasource/?pg=blog&plcmt=body-txt)，返回的不是时间序列，而是某个特定时刻的数据。通过在 Grafana 中使用 [recorded queries](https://grafana.com/docs/grafana/latest/enterprise/recorded-queries/?pg=blog&plcmt=body-txt)，你可以持续查询并记录单个数据点，再把它按时间画出来。

recorded queries 最初在 [Grafana 8.3](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more&plcmt=in-text) 中以特性开关形式发布，现在已对 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 或付费 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 档位的用户开放。此外还有多项稳定性与易用性增强，让你可以开箱即用地创建和管理 recorded queries。

> 💡 **译注**：为什么会有「不是时间序列」的数据源？因为 Jira、ServiceNow 这类系统返回的是「此刻有多少张未关闭工单」这样的快照值。Grafana 的图表按时间轴绘制，一个孤立的数据点无法成线，所以需要由 Grafana 自己按固定间隔反复查询、把结果攒成一条时间序列——这就是 recorded queries 要解决的问题。

### 增强的告警能力

[Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 与 [Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 中默认启用。我们新增了一些函数，对需要为指标配置大量告警的大型组织很有用。

**支持 mute timings** [Mute timings](https://grafana.com/docs/grafana/next/alerting/unified-alerting/notifications/mute-timings/?pg=blog&plcmt=body-txt) 一直是社区呼声很高的需求。它是对新告警能力集的有力补充，允许你按重复的间隔或日程（例如周期性维护窗口）抑制特定告警。配合已有的 [silences](https://grafana.com/docs/grafana/next/alerting/unified-alerting/notifications/mute-timings/?pg=grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more&plcmt=in-text#mute-timings-vs-silences?pg=blog&plcmt=body-txt)，你能更精细地控制告警通知在什么时候发给值班人员。

**Alert Panel 的自定义分组** 新的 Alert Panel 用于展示你的告警及相关告警实例，它支持按一个或多个自定义 label 分组。你也可以选择不配置任何 label 的自定义分组模式，把所有告警实例显示为一个未分组列表。

传统上，Alert Panel 中的告警按创建它的告警规则分组。当你监控一台复杂设备（比如一台工业水泵）时，通常会为这个资源定义多条告警来观测不同指标。新的自定义分组能力允许你通过指定诸如「pump identifier」这样的 label，按单个资源查看它的全部告警实例。

## 安全性改进

Grafana Enterprise 的安全能力比以往更强。我们新增了访问控制、审计日志、高级授权和增强加密等功能，帮助你把数据开放给更多用户的同时降低风险。我们也相信，通过提供更好的安全特性，[Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 能为工程师和运维人员带来更高的生产力、更快的 MTTR 和更简单的管理。

### 细粒度访问控制支持 team（beta）

有时 Viewer、Editor 和 Admin 这三种角色并不能满足某个用户在 Grafana 里要做的事。现在你可以直接把细粒度角色分配给用户，让这些成员能够创建报表、使用 Explore 模式、创建数据源，以及在 Grafana 中执行其他特定操作。细粒度访问控制目前处于 beta 阶段。

在 8.4 中，你可以把角色分配给 team，角色会应用到该 team 的所有成员。这是一种一次性为一组用户授予特定权限的便捷方式。当你把 SSO 提供方（例如 Google Oauth 或 Okta）的 group 同步到 Grafana 的 team 时，权限管理也会因此更容易。

在 8.4 中，你还可以控制 Team 与 API key 功能本身的访问权限，例如查看或编辑 API key，以及向特定 team 添加成员。

要启用细粒度访问控制，请在 [Grafana 配置](https://grafana.com/docs/grafana/next/administration/configuration/?pg=grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more&plcmt=in-text#feature_toggles)的特性开关列表中加入 `accesscontrol`；如果你使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，则向 support 提交请求。

在[文档的细粒度访问控制章节](https://grafana.com/docs/grafana/next/enterprise/access-control/?pg=grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more&plcmt=in-text)了解更多。

### 用 KMS 集成加密 Grafana 数据库

Grafana 的数据库中存有密钥，例如用于查询数据源、发送告警通知以及在 Grafana 内执行其他功能的凭据。这些密钥通过加密密钥加密，而加密密钥通常存放在 Grafana 的配置文件中。现在，除了 [8.3 中已支持的](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more&plcmt=in-text) Amazon KMS 与 Azure Key Vault，你还可以从 Google Cloud Key Management 或 Hashicorp Vault 获取加密密钥。这让你能集中管理 Grafana 的加密密钥，降低密钥泄漏的可能性。

更多信息请参阅 Grafana 的[数据库加密](https://grafana.com/docs/grafana/next/administration/database-encryption/?pg=blog&plcmt=body-txt)文档。

### 让 SAML 用户在不同组织拥有不同角色

你可以使用 Grafana 的 SAML 集成，把 SAML 服务中的组织映射到 Grafana 里的[组织](https://grafana.com/docs/grafana/latest/manage-users/server-admin/server-admin-manage-orgs/?pg=blog&plcmt=body-txt)，从而让通过 SAML 认证的用户获得正确的权限。

此前，你只能为用户选择一个角色（Viewer、Editor 或 Admin），该角色会应用到 Grafana 中的所有组织。现在，你可以把一个 SAML 组织映射到不同组织中的不同角色，例如让某人在一个组织里是 Viewer、在另一个组织里是 Admin。

此外，你现在可以使用 `allowed_organizations` 属性，授予多个 SAML 组织访问 Grafana 的权限。此前只能映射一个。

更多内容请见我们的 [SAML 文档](https://grafana.com/docs/grafana/next/enterprise/saml/?pg=grafana-8-4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more&plcmt=in-text)。

## 获取更多信息

想快速了解其他新特性，请看 [What's new in 8.4 页面](https://grafana.com/docs/grafana/next/whatsnew/whats-new-in-v8-4/?pg=blog&plcmt=body-txt)。完整的新特性、变更与 bug 修复列表，请参阅[文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)与[发布说明](https://grafana.com/docs/grafana/latest/release-notes/release-notes-8-4-0/?pg=blog&plcmt=body-txt)。

欢迎到我们的[社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)讨论任何新特性、工作流，或如何把这些变化融入你的仪表盘、查询和可视化。

## 升级 Grafana

[下载](https://grafana.com/grafana/download?pg=blog&plcmt=body-txt)或在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上立即试用 Grafana 8.4。

升级 Grafana 安装的更多信息请参阅[升级指南](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)。

## 感谢社区！

衷心感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **8.4 的定位是「降低门槛」**：新面板选项、面板标题里暴露 `$__interval`、键盘可达的图表与组件，目标用户是刚接触可观测性的人，而不是老手。
- **Loki 直方图的行为变了**：full-range logs volume 默认开启，直方图覆盖整个所选时间范围而非前 1000 行，代价是 Loki 查询负载略增；`fullRangeLogsVolume` 开关是临时兜底，8.5 会移除。
- **查询缓存从「能用」走向「可运营」**：能看命中率、能调 TTL、能手清缓存；Cloud Pro/Advanced 默认可用，Enterprise 需自行配 Redis 或 Memcached，且缓存是按数据源逐个开启的。
- **安全特性要看清版本归属**：mute timings、recorded queries 在 Enterprise/Cloud 付费档；细粒度访问控制在 8.4 仍是 beta，需要 `accesscontrol` 特性开关；KMS 新增 Google Cloud KMS 与 Hashicorp Vault 两个来源。
- **SAML 的映射粒度变细**：从「一个用户一个全局角色」变成「同一 SAML 组织可在不同 Grafana 组织映射不同角色」，并把 `allowed_organizations` 扩展为可列多个。
- 一句话：8.4 不是一个有大卖点的版本，但它把易用性、缓存可观测性和企业安全这三块底座都补厚了一层。
