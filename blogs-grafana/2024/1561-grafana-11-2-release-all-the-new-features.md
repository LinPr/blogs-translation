# Grafana 11.2 发布：数据源、可视化、转换等全新更新

> 原文标题：Grafana 11.2 release: new updates for data sources, visualizations, transformations, and more
> 原文链接：https://grafana.com/blog/grafana-11-2-release-all-the-new-features/
> 发布日期：2024-08-29

---


## 核心要点

- 在我们持续扩充已超过 100 个数据源的目录时，我们始终坚守「大帐篷（big tent）」理念，它优先考虑 Grafana 中软件的互操作性
- 你也可以学习用转换更充分利用数据的 10 种方法，以及一位 Grafana 工程师推荐入门用的 5 个转换
- 在使用 SAML 且用户属于超过 150 个组时就会碰到这种情况
- Grafana 11.2 的发布带来了一批新的 Grafana 数据源、可视化与转换的更新，以及 Grafana Alerting 与授权认证方面的更多能力
- 随着 Grafana 11.2 的发布，以下转换现已正式可用

## 导读

Grafana 11.2 的发布带来了一批新的 Grafana 数据源、可视化与转换的更新，以及 Grafana Alerting 与授权认证方面的更多能力。此外，对于那些想从本地部署迁移到云端的用户，Grafana Cloud 有了新的迁移助手（Migration Assistant），目前处于 public preview 阶段。（全文分 11 个小节展开。）

---

[立即下载 Grafana 11.2！](https://grafana.com/grafana/download?pg=blog&plcmt=body-txt-btn)

想进一步了解本次发布中所有变更的更多细节，请参阅 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-2/?pg=blog&plcmt=body-txt)。

## Grafana 的大帐篷：所有最新数据源

### 新增与改进的 Grafana 数据源

在我们持续扩充已超过 100 个数据源的目录时，我们始终坚守「大帐篷（big tent）」理念，它优先考虑 Grafana 中软件的互操作性。我们很高兴地宣布，以下数据源已推出，并可在 Grafana 的所有版本中使用：

- [Yugabyte](https://grafana.com/grafana/plugins/grafana-yugabyte-datasource/?pg=blog&plcmt=body-txt)**：** 可视化来自 Yugabyte（分布式 SQL 数据库）的关系型数据。
- [Amazon Managed Service for Prometheus](https://grafana.com/grafana/plugins/grafana-amazonprometheus-datasource/?pg=blog&plcmt=body-txt)**：** 使用亚马逊的托管服务，大规模监控并可视化由 Prometheus 采集的指标。

### 更多 Enterprise 数据源

我们也一直在稳步扩充 Enterprise 数据源的目录，这些数据源由 Grafana Labs 全面支持，可在 Grafana Enterprise 以及 Grafana Cloud 的所有套餐层级（包括我们慷慨的永久免费套餐）中使用。以下是一些可用于查询与可视化数据的新数据源：

- [Atlassian Statuspage](https://grafana.com/docs/plugins/grafana-atlassianstatuspage-datasource/latest/?pg=blog&plcmt=body-txt)：监控服务的状态与事故历史，用实时状态更新让干系人保持知情。
- [Drone](https://grafana.com/docs/plugins/grafana-drone-datasource/latest/?pg=blog&plcmt=body-txt)：可视化并监控 Drone 的 CI/CD 流水线状态、构建时长与其他关键指标。
- [Netlify](https://grafana.com/docs/plugins/grafana-netlify-datasource/latest/?pg=blog&plcmt=body-txt)：跟踪 Netlify 托管站点的部署状态、构建性能指标与整体站点健康。
- [Zendesk](https://grafana.com/docs/plugins/grafana-zendesk-datasource/latest/?pg=blog&plcmt=body-txt)：监控并分析来自 Zendesk 的客户支持指标，例如工单量、响应时间与客户满意度。
- [Cloudflare](https://grafana.com/grafana/plugins/grafana-cloudflare-datasource/?pg=blog&plcmt=body-txt)：跟踪并分析受 Cloudflare 保护站点的 Web 流量、安全事件与性能指标。
- [Azure CosmosDB](https://grafana.com/grafana/plugins/grafana-azurecosmosdb-datasource/?pg=blog&plcmt=body-txt)：可视化并查询存储在 Azure CosmosDB 中的数据
- [Catchpoint](https://grafana.com/grafana/plugins/grafana-catchpoint-datasource/?pg=blog&plcmt=body-txt)：用 Catchpoint 合成监控（synthetic monitoring）的实时数据，监控 Web 应用与服务的性能。
- [Adobe Analytics](https://grafana.com/grafana/plugins/grafana-adobeanalytics-datasource/?pg=blog&plcmt=body-txt)：可视化来自 Adobe Analytics 的网站流量、用户行为与转化指标，支撑数据驱动的营销决策。

想了解更多，请查看[我们的 Enterprise 数据源指南](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=grafana-11-2-release-all-the-new-features&plcmt=in-text)以及[完整的 Enterprise 数据源目录](https://grafana.com/grafana/plugins/all-plugins/?enterprise=1&pg=grafana-11-2-release-all-the-new-features&plcmt=in-text)。

### Grafana 数据源的公开路线图

我们也很高兴分享由 Grafana 团队、我们的合作伙伴与社区共同构建的数据源插件的[新公开路线图](https://github.com/orgs/grafana/projects/619/views/1?pane=info)。所有现有的与潜在的 Grafana 用户现在都能看到我们当前的计划、[请求新插件](https://github.com/grafana/grafana/issues/new?assignees=&labels=area%2Fdatasource%2Ctype%2Fnew-plugin-request&projects=&template=3-data_source_request.yaml&title=%5BNew+Data+Source%5D%3A+%3Cname-of-service%3E)、为已有请求投票，或通过评论提出想法与建议。

## Grafana 仪表盘与可视化的更新

### Canvas 面板更新

*在 Grafana 所有版本中正式可用（Generally available）*

**标准化的 tooltip**

作为我们在各面板间标准化 tooltip 工作的一部分，我们更新了 Canvas 面板的 tooltip，使其支持所有绑定数据的元素。除了元素名与数据之外，tooltip 现在还会显示时间戳。相比之前只在配置了数据链接时才显示 tooltip 的实现，这是一次进步。

**数据链接（Data links）改进**

我们更新了 Canvas 面板，现在你无需使用 override 就能给 Canvas 面板元素添加数据链接。**Selected element**（选中元素）配置中现在包含 **Data links** 区域，你可以用与其他可视化相同的步骤为元素添加数据链接。

Canvas 面板元素中的数据链接也可以配置为单击即打开。要启用此功能，在 **Selected element** 数据链接选项的 **One-click** 区域下选择 **Link**。如果一个元素有多个数据链接，列表中的第一个链接具备单击功能。

作为这项改进的一部分，我们还新增了通过拖放来控制数据链接显示顺序的能力。

想了解更多，请阅读我们的 [Canvas 面板文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt#data-links)。

### 状态时间线（state timeline）支持分页

*在 Grafana 所有版本中正式可用*

到目前为止，状态时间线中的所有时间序列都被设计为塞进面板的单个窗口内，这可能让它难以阅读。借助最近的这项[社区贡献](https://github.com/grafana/grafana/pull/89586)，状态时间线可视化现在通过 **Page size** 选项支持分页，让你对状态时间线可视化分页，限制一次显示多少条序列。

如果你在动态数据源上运行查询，分页尤其有用。无论你是有许多只有两个字段（时间 + 值）的数据帧，还是少数包含多个字段（时间 + 多个值）的数据帧，它同样有帮助。

想了解更多，请阅读我们的[状态时间线文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/state-timeline/?pg=blog&plcmt=body-txt#page-size-enable-pagination)。

## Grafana 中所有最新的转换

转换（Transformations）是 Grafana 中的函数，帮你在查询结果应用到可视化*之前*对其做处理。以下是 Grafana 11.2 带来的部分转换改进。

### 转置数据（Transpose data）

转置函数是一项[社区贡献](https://github.com/grafana/grafana/pull/88963)，它对数据帧做透视（pivot），把行变成列、列变成行。当你需要切换数据的朝向以更好地适配可视化需求时，这个转换就派上用场。（*注意：如果你有多种数据类型，它会默认使用 string 类型。*）

当你无法在可视化之前做预处理时，这会特别有用。例如，AWS Athena 用户无法在查询中使用 PIVOT。

想了解更多，请阅读我们的[转置文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#transpose)。

### 模板变量支持

**Limit**、**Sort by**、**Filter data by values**、**Grouping to matrix**（[一项社区贡献](https://github.com/grafana/grafana/pull/88551)！）、**Heatmap** 与 **Histogram** 转换现在都支持模板变量。这使得转换配置可以基于面板数据与仪表盘变量动态生成。

### 升级为 GA 的转换

随着 Grafana 11.2 的发布，以下转换现已正式可用：

- [Format string](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#format-string)：这个转换提供了一种便捷方式，用于标准化与定制字符串数据的呈现，以便更好地可视化与分析，例如把字符串数据格式化为大写、小写、标题大小写等。
- `Add field from calculation` 的[累积与窗口计算](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#add-field-from-calculation)：累积函数与窗口函数是两种新的计算类型，可用于基于现有数据生成新字段。

  - **累积函数（cumulative function）**基于当前行及之前的所有行进行计算。你可以计算截至当前行（含）的总和或均值。
  - 使用**窗口函数（window function）**，你可以对数据中指定的集合（或窗口）计算均值、标准差或方差。窗口可以是尾随窗口（trailing）或居中窗口（centered）。使用尾随窗口时，当前行是窗口中的最后一行；使用居中窗口时，窗口以当前行为中心。
- [Group to nested table](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#group-to-nested-tables)：这个转换让你能轻松按指定字段对表格数据分组，并对每个分组做计算，从而提升表格可视化的深度与实用性。

想了解更多，请查看我们的[转换文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)，并了解你可以对数据执行的[各种转换函数](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#transformation-functions)。

你也可以学习[用转换更充分利用数据的 10 种方法](https://grafana.com/blog/2024/05/14/grafana-transformations-10-new-ways-to-get-more-out-of-your-data/?pg=blog&plcmt=body-txt)，以及一位 Grafana 工程师推荐入门用的 [5 个转换](https://grafana.com/blog/2024/06/04/5-useful-transformations-you-should-know-to-get-the-most-out-of-grafana/?pg=blog&plcmt=body-txt)。

## Grafana 11.2 中的 Explore 特性

### 过滤与固定日志

*在 Grafana 所有版本中正式可用*

Grafana Explore 现在支持在内容大纲（content outline）中过滤与固定（pin）日志。

**过滤日志：** 所有日志级别现在都自动出现在内容大纲中。你可以按日志级别过滤（目前支持 Elasticsearch 与 Loki 数据源）。要选择多个过滤器，在 Mac 上按住 command 键、在 Windows 上按住 control 键再点击。

**固定日志：** 新的固定功能让用户可以把日志固定到内容大纲，方便在排查过程中快速引用。要固定一条日志，把鼠标悬停在日志面板中的某条日志上，点击日志行菜单里的 Pin to content outline 图标。点击一条已固定的日志会打开日志上下文弹窗，展示该日志与其他日志的上下文高亮关系。在这里，你还可以用分屏模式打开该日志：左窗格保留原来的时间范围，右窗格则使用该日志特定的时间范围。

### Grafana Loki 的正向方向搜索

*在 Grafana 所有版本中正式可用*

Explore 现在支持对 Grafana Loki 日志搜索做正向方向（forward direction）搜索。这让用户能够按时间正序无缝浏览某个时间范围内的日志。（例如，用日志追踪某个特定用户的操作。）

想了解更多，请阅读我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/datasources/loki/query-editor/?pg=grafana-11-2-release-all-the-new-features&plcmt=in-text)。

## Grafana Alerting 中的新特性

### 告警历史的集中视图

有了 Grafana 11.2，你现在可以从[一个集中页面](https://grafana.com/docs/grafana-cloud/whats-new/centralized-alert-history-page/?pg=blog&plcmt=body-txt)看到由 Grafana 托管告警规则生成的*所有*告警事件的历史。

有了这个统一视图，你可以快速发现随时间变化的告警模式、观察趋势、做预测，甚至调试那些可能触发过于频繁的告警。每当一个告警实例在一段时间内改变状态时，就会显示一个告警事件。无论是否设置了静默（silence）或静音时段（mute timing），所有告警事件都会被显示，因此你会看到完整的数据历史——即便你并不一定会收到通知。

想了解更多，请阅读我们的 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)。

## 与 OAuth 提供方的组织映射集成

*在 Grafana OSS 与 Grafana Enterprise 中正式可用*

有了 Grafana 11.2，你可以根据从身份提供方（IdP）取得的属性值，把用户以特定角色分配到 Grafana 中的特定组织。

这是一个长期存在的功能请求，我们与社区紧密合作，让这个功能落地。

对于 Generic OAuth 与 Okta，你可以配置包含用户所属组织的 claim（使用 `org_attribute_path` 设置）。其他 OAuth 提供方则使用与组映射相同的属性来做组织映射：Entra ID（原 Azure AD）、GitLab 与 Google 使用当前用户的 Groups，GitHub 使用用户的 Teams。

要为你的实例配置组织映射，请查阅你所用 OAuth 提供方对应的 [Grafana 文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/?pg=blog&plcmt=body-txt)。在每个 OAuth 提供方页面的 **Org roles mapping example** 小节下，你可以找到组织映射配置的示例。

### 对 Azure AD 更好的 SAML 集成

*在 Grafana 所有版本中正式可用*

使用 SAML 协议把 Grafana 与 Azure AD 搭配配置时，Azure AD Graph API 有时会返回一次后续的 Graph API 调用而不是信息本身。在使用 SAML 且用户属于超过 150 个组时就会碰到这种情况。

有了 Grafana 11.2，我们提供了一种机制：在 Azure AD 中把一个应用设置为[服务账号（Service Account）](https://grafana.com/blog/2024/06/12/grafana-update-service-account-tokens-are-replacing-api-keys/?pg=grafana-11-2-release-all-the-new-features&plcmt=in-text)，并从 Graph API 获取信息。

关于如何为此设置注册 Azure AD 应用，请参阅我们的 [SAML 认证文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/saml/?pg=blog&plcmt=body-txt#configure-a-graph-api-application-in-azure-ad)。

### LDAP 配置的 API 支持

*在 Grafana 所有版本中以 public preview 提供*

[SSO 设置 API](https://grafana.com/docs/grafana/latest/developers/http_api/sso-settings/?pg=blog&plcmt=body-txt)已更新，加入了对 LDAP 设置的支持。该功能位于特性开关 `ssoSettingsLDAP` 之后。

你很快就能从 UI 与 Terraform 配置 LDAP。

## Grafana Cloud 的迁移助手

*在 Grafana OSS 与 Grafana Enterprise 中以 public preview 提供*

从 Grafana OSS 或 Grafana Enterprise 迁移到 Grafana Cloud 传统上一直很复杂，需要具备 Grafana HTTP API 的技术知识，还要经历耗时的手工流程。新的 Grafana Cloud Migration Assistant 改变了这一点，它提供一个用户友好的界面来自动化资源迁移——无需编码。这个工具只需几个简单步骤，就能安全地完成到 Grafana Cloud 的迁移。

这个直观的 UI 提供迁移状态的实时更新，让你的迁移旅程更快、更高效、更少出错。最初，Grafana Cloud Migration Assistant 支持仪表盘、文件夹与核心数据源，未来更新计划纳入告警、应用插件与面板插件。

准备好动手了吗？浏览我们的[迁移指南](https://grafana.com/docs/grafana-cloud/account-management/migration-guide/?pg=blog&plcmt=body-txt)，今天就进一步了解 Grafana Cloud Migration Assistant，并开启你轻松过渡到 Grafana Cloud 的旅程。

## 进一步了解 Grafana 11.2

想获得 Grafana 11.2 所有新特性的深入清单，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-2/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新特性的体验、讨论最佳实践，并探索把这些更新融入你工作流的创意方式。你的洞察与用例对丰富 Grafana 生态极为宝贵。

## 升级到 Grafana 11.2

今天就下载 Grafana 11.2，或注册 Grafana Cloud 体验所有新特性——它提供真正有用的永久免费额度，并有适配各种用例的套餐。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为想从更早版本升级的用户提供分步说明，确保过渡顺畅。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-11-2-release-all-the-new-features&plcmt=in-text)致以衷心感谢！

从 pull request 到宝贵的反馈，你的贡献对持续改进 Grafana 至关重要。而你的热情与投入激励着 Grafana Labs 的我们坚持创新、不断提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

下图归纳 Grafana 11.2 的更新版图：

```
  Grafana 11.2
  ┌───────────────────────────────────────────────────────────────┐
  │ ① 数据源（Data Sources）                                      │
  │    全版本可用：Yugabyte、Amazon Managed Service for Prometheus│
  │    Enterprise：Atlassian Statuspage / Drone / Netlify /       │
  │                Zendesk / Cloudflare / Azure CosmosDB /        │
  │                Catchpoint / Adobe Analytics                   │
  │    + 公开路线图（可投票 / 可提插件请求）                      │
  ├───────────────────────────────────────────────────────────────┤
  │ ② 仪表盘与可视化                                              │
  │    Canvas 面板：标准化 tooltip（含时间戳）                    │
  │                 无需 override 即可加 data link                │
  │                 单击打开 + 拖放排序                           │
  │    State timeline：Page size 分页（社区贡献）                 │
  ├───────────────────────────────────────────────────────────────┤
  │ ③ 转换（Transformations）                                     │
  │    新增：Transpose（行列互换，默认 string）                   │
  │    模板变量支持：Limit / Sort by / Filter data by values /    │
  │                  Grouping to matrix / Heatmap / Histogram     │
  │    升为 GA：Format string / 累积与窗口计算 / Group to nested  │
  ├───────────────────────────────────────────────────────────────┤
  │ ④ Explore                                                     │
  │    日志过滤（按 level）+ 固定（pin）到内容大纲                │
  │    Loki 正向方向搜索（时间正序）                              │
  ├───────────────────────────────────────────────────────────────┤
  │ ⑤ Alerting / 认证授权                                         │
  │    告警历史集中视图（含被静默的事件）                         │
  │    OAuth 组织映射（org_attribute_path）                       │
  │    Azure AD SAML + Graph API（>150 组场景）                   │
  │    LDAP 配置 API（public preview，flag ssoSettingsLDAP）      │
  ├───────────────────────────────────────────────────────────────┤
  │ ⑥ Grafana Cloud Migration Assistant（public preview）         │
  │    仪表盘 / 文件夹 / 核心数据源 → 后续纳入告警与插件          │
  └───────────────────────────────────────────────────────────────┘

  转换在流水线中的位置：
    查询(Query) ──▶ 转换(Transform) ──▶ 可视化(Visualize)
                     ▲
                     └─ 在应用可视化「之前」重塑数据形状
                        · Transpose：行列互换
                        · 累积函数：当前行 + 之前所有行
                        · 窗口函数：尾随窗口 / 居中窗口
```

> 💡 **译注**：这版更新里几个状态标记值得区分：**Generally available（GA）** 表示功能稳定、可用于生产；**public preview** 则可能变更、不建议承载关键负载——所以 Migration Assistant 与 LDAP 配置 API 目前都还算「试用」阶段。另外「累积/窗口计算」这两种新计算类型容易被混淆：累积函数是从第一行一路算到当前行（算总额、算均值），结果的长度与输入行数一致；窗口函数则只看当前行前后一段滑动区间（尾随窗口把当前行放在末尾，居中窗口以当前行为中心），适合算滚动平均这类指标。最后，State timeline 的分页与 Transpose 转换都是社区 PR 贡献的，这也呼应了文末对社区的致谢。

---

## 总结

**关键结论**

- 在我们持续扩充已超过 100 个数据源的目录时，我们始终坚守「大帐篷（big tent）」理念，它优先考虑 Grafana 中软件的互操作性
- 你也可以学习用转换更充分利用数据的 10 种方法，以及一位 Grafana 工程师推荐入门用的 5 个转换
- 在使用 SAML 且用户属于超过 150 个组时就会碰到这种情况

**行文脉络**

- Grafana 的大帐篷：所有最新数据源
- Grafana 仪表盘与可视化的更新
- Grafana 中所有最新的转换
- Grafana 11.2 中的 Explore 特性
- Grafana Alerting 中的新特性
- 与 OAuth 提供方的组织映射集成
- Grafana Cloud 的迁移助手
- 进一步了解 Grafana 11.2

*（本段由正文结构与核心要点自动整理。）*
