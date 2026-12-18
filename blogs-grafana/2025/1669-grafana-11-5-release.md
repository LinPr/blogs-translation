# Grafana 11.5 发布：轻松分享 Grafana Dashboard 与 Panel、为插件加固前端代码等

> 原文标题：Grafana 11.5 release: easily share Grafana dashboards and panels, secure frontend code for plugins, and more
> 原文链接：https://grafana.com/blog/grafana-11-5-release/
> 发布日期：2025-01-30

---


## 核心要点

- Grafana 11.5 来了，带来新功能以增强你在 Grafana 中分享、迁移并告警全部数据的方式
- 在 Grafana 11.5 中，我们新增了通过 Migration Assistant 迁移 Grafana 插件目录中 100 多个插件中任意一个的能力
- 2. Share an embed： 允许把 Panel 作为 iframe 嵌入
- 3. Share a snapshot： 允许在移除敏感数据后公开分享一个可交互的 Panel
- AWS Athena（Version 2.19.0）

## 导读

Grafana 11.5 来了，带来新功能以增强你在 Grafana 中分享、迁移并告警全部数据的方式；在 Grafana 11.5 中，我们新增了通过 Migration Assistant 迁移 Grafana 插件目录中 100 多个插件中任意一个的能力；2. Share an embed： 允许把 Panel 作为 iframe 嵌入。全文分 10 个小节展开。

---

新年，新 Grafana 版本！

Grafana 11.5 来了，带来新功能以增强你在 Grafana 中分享、迁移并告警全部数据的方式。

[Grafana 11.5：立即下载](https://grafana.com/grafana/download/11.5.0/?pg=blog&plcmt=body-txt)

以下是本次 Grafana 版本的部分亮点。如果你想要本次发布全部变化的更多细节，请参阅[变更日志](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)或[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-5/?pg=blog&plcmt=body-txt)。

## 分享 Grafana Dashboard 与 Panel

### Grafana Dashboard：改进的分享体验

*在 Grafana 所有版本中正式可用*

你有那么多漂亮的 Grafana Dashboard，现在是时候分享给全世界了！我们为 Grafana Dashboard 重新设计了分享体验：更精简、更易导航，也更聚焦于你想做的事。

新体验有一个更显眼、更易访问的 **Share** 按钮，根据常见用例提供选项，还新增了 **Export** 选项，可在 JSON 与 PDF 之间选择。观看下方视频了解完整演示。

### Grafana Panel：改进的分享体验

注意到规律了吗？作为 Grafana 11.5 的一部分，我们也重新设计了 Panel 的分享体验。现在当你打开 **panel actions** 菜单时，会有三个分享选项：

1. **Share a link：** 用于与组织内用户做内部分享。
2. **Share an embed：** 允许把 Panel 作为 iframe 嵌入。
3. **Share a snapshot：** 允许在移除敏感数据后公开分享一个可交互的 Panel。

*注：创建 library panel 的选项已从分享选项中移出，现在位于编辑模式下 panel actions 菜单中的* ***More*** *下。*

### Grafana Dashboard Panel 图片：可自定义、可分享

*在 Grafana 所有版本中正式可用*

最后，我们对 Panel 图片分享体验做了较大改动。当你[分享一个 Panel 链接](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/share-dashboards-panels/?pg=blog&plcmt=body-txt#share-an-internal-link-1)时，会出现一个新的 **Panel preview** 区域，你可以：

- 自定义 Panel 图片。
- 预览 Panel 图片。
- 无需 URL 即可下载并分享图片。

你也可以通过修改宽度、高度与缩放来自定义图片：

![](https://grafana.com/media/blog/2025/01/grafana-11-5/panel-preview.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

想进一步了解这些关于分享 Grafana Dashboard 与 Panel 的全部改动，请参阅[分享 Dashboard 与 Panel 文档](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/share-dashboards-panels/?pg=blog&plcmt=body-txt)与[共享 Dashboard 文档](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/share-dashboards-panels/shared-dashboards/?pg=blog&plcmt=body-txt)。

## 数据管理：ad-hoc filter

*在 Grafana 所有版本中以 public preview 提供*

11.5 的一大变化是 ad-hoc filter 的工作方式。以前你必须逐层点开几个下拉菜单才能构造一个 filter。我们精简了流程，现在用更少的点击就能为数据创建强大的 filter。

观看下方完整演示：

要试用重新设计的 filter，请启用 `newFiltersUI` feature flag。更多内容见我们的 [Dashboard 文档](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/use-dashboards/?pg=blog&plcmt=body-txt#filter-dashboard-data)。

## 数据源新特性

### 加固前端插件代码：Plugin Frontend Sandbox

*在 Grafana 所有版本中以 private preview 提供*

Plugin Frontend Sandbox 是一项安全功能，把插件的前端代码与 Grafana 主应用隔离。

启用后，插件运行在独立的 JavaScript 上下文中，带来这些安全收益：

- 阻止插件修改其指定区域之外的 Grafana 界面部分
- 阻止插件干扰其他插件的功能
- 保护 Grafana 核心特性不被插件篡改
- 阻止插件修改浏览器全局对象与行为

运行在 Frontend Sandbox 内的插件应当继续正常工作，预期功能不会有明显变化。想了解更多（包括如何启用该功能），请参阅[Plugin Frontend Sandbox 文档](https://grafana.com/docs/grafana-cloud/whats-new/2025-01-14-plugin-frontend-sandbox/?pg=blog&plcmt=body-txt)。

下图示意启用 Sandbox 前后插件与 Grafana 主应用的隔离边界：

```
   启用前                                启用后
 ┌────────────────────────────┐      ┌────────────────────────────┐
 │      Grafana 主应用        │      │      Grafana 主应用        │
 │  ┌──────────────────────┐  │      │  ┌──────────┐ ┌──────────┐ │
 │  │  plugin frontend code│  │      │  │  core    │ │ sandbox  │ │
 │  │  (共享全局上下文)    │  │      │  │          │ │ ┌──────┐ │ │
 │  └──────────────────────┘  │      │  │          │ │ │plugin│ │ │
 │   ▲ 可读写全局对象         │      │  │          │ │ └──────┘ │ │
 │   │ 可改动他人 UI          │      │  │          │ │ 独立 JS  │ │
 │   │ 可覆盖其他插件         │      │  │          │ │ context  │ │
 └───┼────────────────────────┘      └──┴──────────┴─┴──────────┴─┘
     │                                                    │
  风险：越权、冲突、覆盖                           边界受控，仅暴露
                                                    约定的 API
```

隔离的核心是把插件放进独立的 JavaScript context，只通过受限接口与主应用通信。

### Elasticsearch 数据源插件：cross-cluster search

*在 Grafana 所有版本中以 public preview 提供*

Elasticsearch 数据源插件现在支持 Elasticsearch 的 cross-cluster search 功能。

如果你是 Elasticsearch 的重度用户，可能因为地理隔离、不同团队或部门、合规或扩展性原因而搭了多个集群。以前你需要为每个集群在 Grafana 中单独配置数据源。现在有了 cross-cluster search，你可以从单个 Grafana 数据源查询所有这些集群的数据。这让查询全部 Elasticsearch 日志更简单、更方便。你可以在 [Elasticsearch 文档](https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-cross-cluster-search.html)中进一步了解 cross-cluster search 功能。

要享用这一能力，必须在 Elasticsearch 中启用它（阅读[启用文档](https://www.elastic.co/guide/en/cloud/current/ec-enable-ccs.html)），并在 Grafana 中打开 `elasticsearchCrossClusterSearch` [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=blog&plcmt=body-txt)。

想了解更多，请查看我们的[插件文档](https://grafana.com/docs/grafana/latest/datasources/elasticsearch/?pg=blog&plcmt=body-txt)。

## 一键开启迁往 Grafana Cloud 的协助

*在 Grafana OSS 与 Grafana Enterprise 中以 public preview 提供*

对于厌倦了本地运行 Grafana、想搬到云上的用户，有好消息。你现在可以用 Grafana Cloud Migration Assistant，只需几次点击就把 Grafana OSS 或 Grafana Enterprise 实例迁移到 Grafana Cloud。

在 Grafana 11.5 中，我们新增了通过 Migration Assistant 迁移 [Grafana 插件目录](https://grafana.com/grafana/plugins/all-plugins/?pg=blog&plcmt=body-txt)中 100 多个插件中任意一个的能力。

我们还让从自管实例迁移 Grafana Alerting 资源变得轻松。不必再逐条手工迁移告警，Migration Assistant 为你节省时间，几分钟内即可把告警复制到 Grafana Cloud 实例。

准备好动手了？立即浏览我们的文档，了解 [Cloud Migration Assistant](https://grafana.com/docs/grafana-cloud/account-management/migration-guide/?pg=blog&plcmt=body-txt)以及如何过渡到 Grafana Cloud。

## AWS 数据源支持 Private Data Source Connect

*在 Grafana 所有版本中正式可用*

借助 [Private Data Source Connect (PDC)](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt)，你可以在 Grafana Cloud 实例（或 stack）与私有网络内受保护的数据源之间建立私有、安全的连接。

PDC 现在支持更多 AWS 数据源插件，包括：

- AWS Athena（[Version 2.19.0](https://github.com/grafana/athena-datasource/releases/tag/v2.19.0)）
- Amazon Aurora（[Version 0.4.0](https://grafana.com/grafana/plugins/grafana-aurora-datasource/?tab=changelog&pg=grafana-11-5-release&plcmt=in-text)）
- OpenSearch（[Version 2.21.0](https://github.com/grafana/opensearch-datasource/releases/tag/v2.21.0)）
- Amazon Redshift（[Version 1.20.0](https://github.com/grafana/redshift-datasource/releases/tag/v1.20.0)）
- AWS X-Ray（[Version 2.13.0](https://github.com/grafana/x-ray-datasource/releases/tag/v2.13.0)）

因此，即使你的集群托管在 virtual private cloud（VPC）或其他私有网络中，也能享受 Grafana Cloud 的便利与强大。

你可以在[支持 PDC 的数据源插件完整清单](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt#pdc-known-limitations)中查看。

## Grafana Alerting：RBAC 更新

### 通知策略的 RBAC

*在 Grafana 所有版本中正式可用*

通过基于角色的访问控制（RBAC）管理通知策略。使用固定角色选择谁可以创建、编辑与读取通知策略。

你只能对整个通知策略树授予不同访问级别，无法针对单条通知策略授予。

### 告警通知的 RBAC

*在 Grafana 所有版本中正式可用*

feature flag `alertingApiServer` 现在默认启用。

在 UI 中，管理员可以更细粒度地控制用户能访问通知设置的哪些部分。

Enterprise 用户可以利用新的 RBAC 权限，OSS 用户则可以通过托管角色（managed roles）管理对 contact point 的访问。

> 💡 **译注**：Grafana 的 RBAC 分两层——固定角色（fixed role）由 Grafana 预置、开箱可用；自定义角色（custom role）与细粒度权限是 Grafana Enterprise 的能力。OSS 用户能用前者，后者需要 Enterprise 授权。

## 进一步了解 Grafana

想获得 Grafana 全部新功能的详细清单，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [变更日志](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)或[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-5/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新功能的体验、讨论最佳实践，并探索把这些更新融入工作流的创意方式。你的洞察与用例对丰富 Grafana 生态极其宝贵。

## 升级到 Grafana 11.5

立即下载 [Grafana 11.5](https://grafana.com/grafana/download/11.5.0?pg=grafana-11-5-release&plcmt=in-text)，或注册 Grafana Cloud 体验全部最新功能——它提供真正有用的永久免费套餐以及适配各种使用场景的付费方案。今天就注册[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从早期版本升级的用户提供了分步说明，以确保平稳过渡。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-11-5-release&plcmt=in-text)致以诚挚感谢！

你们的贡献——从 pull request 到宝贵的反馈——对持续改进 Grafana 至关重要。你们的热情与投入激励着 Grafana Labs 不断创新、持续提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Grafana 11.5 来了，带来新功能以增强你在 Grafana 中分享、迁移并告警全部数据的方式
- 在 Grafana 11.5 中，我们新增了通过 Migration Assistant 迁移 Grafana 插件目录中 100 多个插件中任意一个的能力
- 2. Share an embed： 允许把 Panel 作为 iframe 嵌入

**行文脉络**

- 分享 Grafana Dashboard 与 Panel
- 数据管理：ad-hoc filter
- 数据源新特性
- 一键开启迁往 Grafana Cloud 的协助
- AWS 数据源支持 Private Data Source Connect
- Grafana Alerting：RBAC 更新
- 进一步了解 Grafana
- 加入 Grafana Labs 社区

*（本段由正文结构与核心要点自动整理。）*
