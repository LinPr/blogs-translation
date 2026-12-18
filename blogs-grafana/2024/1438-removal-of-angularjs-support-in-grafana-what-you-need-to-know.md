# Grafana 中移除 AngularJS 支持：你需要知道的事

> 原文标题：Removal of AngularJS support in Grafana: what you need to know
> 原文链接：https://grafana.com/blog/removal-of-angularjs-support-in-grafana-what-you-need-to-know/
> 发布日期：2024-03-12

---


## 核心要点

- 为 Grafana 11 默认移除 AngularJS 支持做好规划，避免意外
- 在 Grafana 11（4 月发布预览版、5 月正式可用）中，对所有自建与云端 Grafana 实例，AngularJS 支持将默认关闭
- 今天，Grafana 插件目录拥有超过 200 个插件，来自 Grafana、我们的商业伙伴以及社区
- 在 Grafana v5（2018）中，我们开始了所有 Grafana 组件的迁移；此后不久，在 Grafana v6 中我们引入了基于 React 的插件开发平台
- 2. 在我们的文档中搜索该插件，寻找可用的迁移建议

## 导读

为 Grafana 11 默认移除 AngularJS 支持做好规划，避免意外；在 Grafana 11（4 月发布预览版、5 月正式可用）中，对所有自建与云端 Grafana 实例，AngularJS 支持将默认关闭；今天，Grafana 插件目录拥有超过 200 个插件，来自 Grafana、我们的商业伙伴以及社区。全文分 8 个小节展开。

---

> *更新：我们在 2025 年 4 月发表了[另一篇博客文章](https://grafana.com/blog/2025/04/03/angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know/?pg=removal-of-angularjs-support-in-grafana-what-you-need-to-know&plcmt=in-text)，带来关于 Grafana 移除 AngularJS 支持的最新进展。*

在 Grafana 11（4 月发布预览版、5 月正式可用）中，对所有自建与云端 Grafana 实例，AngularJS 支持将默认关闭。这会阻止任何依赖 AngularJS 的插件被加载，并有可能显著干扰你的仪表盘体验。

本文说明正在发生什么、如何判断自己是否受影响，以及如何迁移到受支持的数据源与可视化 panel。读完它，确保你在 Grafana 11 上过渡顺畅。

## 背景

Grafana 从 AngularJS v1 迁移到 React 的旅程很漫长。

AngularJS v1 是一个较老的前端 JavaScript 框架，其活跃开发多年前就已停止。Grafana Labs 选择 React 作为 JavaScript 的继任者，既基于它的特性，也基于它当时在开发者社区中的流行度 —— 这对我们与更广泛的开源社区合作扩展 Grafana 能力至关重要。在 Grafana v5（2018）中，我们开始了所有 Grafana 组件的迁移；此后不久，在 Grafana v6 中我们引入了基于 React 的插件开发平台。

在 Grafana v9 中，我们正式弃用了 AngularJS 支持，原本打算在 Grafana v10 中移除它，但事情没完全按计划走……我们意识到，Grafana 用户仍然很难弄清楚自己会受到怎样的影响，所以我们把移除再推迟了一年，并加大了让这个依赖关系更可见的力度，希望能降低用户被变更打懵的可能。我们对新的 Grafana Cloud 用户关闭了 AngularJS，但对已有用户与自管理发行版保留了它。

在 Grafana 11（将于 5 月正式可用）中，我们将在所有云端、开源与 Enterprise 实例中默认关闭 AngularJS。

## 插件：更新后的目录

Grafana 受益于它出色的用户、贡献者与插件开发者社区；后者为生态带来了数百个强大的可视化与数据源，支持了我们从未想象过的用例。这些特性中许多诞生于 Grafana 的早期，当时项目的能力要有限得多。如果没有这些贡献，我们绝不可能如此有用、如此成功，我们对此永远心怀感激。

今天，[Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)拥有超过 200 个插件，来自 Grafana、我们的商业伙伴以及社区。我们提供大量内置的[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)、[可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)，以及我们的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 应用套件，帮助你监控任何东西：从 [Kubernetes 集群](https://grafana.com/blog/2023/07/12/monitor-the-past-present-and-future-of-your-kubernetes-resource-utilization/?pg=removal-of-angularjs-support-in-grafana-what-you-need-to-know&plcmt=in-text)到[发电厂](https://grafana.com/blog/2023/10/20/how-flexcity-used-grafana-cloud-to-help-balance-the-national-power-grid-in-france/?pg=removal-of-angularjs-support-in-grafana-what-you-need-to-know&plcmt=in-text)，乃至一次登月。

对插件开发者，我们提供 [create-plugin](https://grafana.com/developers/plugin-tools/?pg=blog&plcmt=body-txt) —— 一个用于搭建与更新新 app、panel 与数据源的开源工具，还有我们[新的开发者门户](https://grafana.com/developers/?pg=blog&plcmt=body-txt)（含教程与指引），以及一组[示例](https://github.com/grafana/grafana-plugin-examples/?pg=blog&plcmt=body-txt)。

许多插件与我们一起走过了从 AngularJS 到 React 的旅程，至今仍在目录中，被全球数百万 Grafana 用户使用。另一些插件所支持的服务已经式微或停止运营。还有一些，开发者离开了、优先级变了，无法再维护自己的项目。

我们最近建立的[弃用政策](https://grafana.com/legal/plugin-deprecation/?pg=blog&plcmt=body-txt)旨在为用户与插件开发者双方提供更多清晰度，说明我们如何策展目录以确保良好的用户体验。

依赖 AngularJS 且未给出迁移计划的插件已从目录中移除。以这种方式下架会抑制进一步采用 —— 否则就会给该插件的用户带来中断。

## 如何判断你是否在使用基于 Angular 的插件

自 Grafana v10 发布以来，我们在 Grafana 内部陆续增加了额外的提示，用于暴露某个插件是否依赖 AngularJS、以及是否已从目录中弃用。

### 在仪表盘中

从 Grafana v10.1 起，在编辑使用 AngularJS panel 插件或数据源的仪表盘时会显示一个警告图标，如下图所示。

此外，从 Grafana v10.4 起，当仪表盘存在任何 AngularJS 插件依赖时，顶部会显示一条警告横幅，受影响的 panel 中也会显示警告图标。

### 在 Grafana 的 Plugins 页面

*注：这适用于 Grafana V10.1 或更高版本*

在 **Administration** > **Plugins and Data** > **Plugins** 的目录视图中，Grafana 管理员可以查看实例上安装了哪些插件。依赖 AngularJS 或已弃用的插件会显示警告图标，如下图所示。

当你查看任一插件的详情页时，它会显示一条警告以及弃用信息，其中可能包含具体的迁移建议，如下图所示。

### 在 Grafana 文档中

在 [Grafana 文档](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)中，我们列出了每一个曾经依赖过 AngularJS 的插件。

我们给出了「若该插件后续已更新到 React，则最低需升级到的版本」，以及可能可以替换原插件或提供类似功能的备选插件。

### 列出所有依赖 Angular 的仪表盘

除了 Grafana 内部的警告之外，我们还创建了 `detect-angular-dashboards` —— 一个新的开源工具，让你能查询某个 Grafana 实例，列出所有依赖 AngularJS 插件的仪表盘，包括你自己创建的私有插件。

该工具需要一个 service account 与 API key，使用说明见 [README](https://github.com/grafana/detect-angular-dashboards)。


```
GRAFANA_TOKEN=glsa_aaaaaaaaaaa ./detect-angular-dashboards http://my-grafana.example.com/api | tee output.json
2023/08/17 11:25:54 Detecting AngularJS dashboards for "http://my-grafana.example.com/api"
[
  {
    "Detections": [
      {
        "PluginID": "akumuli-datasource",
        "DetectionType": "datasource",
        "Title": "Panel two"
      },
      {
        "PluginID": "grafana-worldmap-panel",
        "DetectionType": "panel",
        "Title": "Angular"
      }
    ],
    "URL": "http://my-grafana.example.com/d/ef5e2c21-88aa-4619-a5db-786cc1dd37a9/angular",
    "Title": "Angular"
  },
  {
    "Detections": [
      {
        "PluginID": "grafana-worldmap-panel",
        "DetectionType": "panel",
        "Title": "World map panel"
      }
    ],
    "URL": "http://my-grafana.example.com/d/Y-RvmuRWk/datasource-tests-elasticsearch-v7",
    "Title": "Datasource tests - Elasticsearch v7"
  },
  {
    "Detections": [
      {
        "PluginID": "akumuli-datasource",
        "DetectionType": "datasource",
        "Title": "My panel"
      }
    ],
    "URL": "http://my-grafana.example.com/d/e10a098c-ad80-4d3c-b979-c39a4ce41183/new-dashboard",
    "Title": "New dashboard"
  }
]
```

*注：*`detect-angular-dashboards` *工具需要你升级到 Grafana 10.1 或更高版本才能检测私有插件。基础功能在所有 Grafana 版本中都可用。*

## 如果你正在使用 AngularJS 插件，该怎么做

1. **检查你是否在运行插件的最新版本。** 大量基于 Angular 的插件已更新到 React，仅通过更新就能避免中断。请务必查看 breaking change 文档，以防插件在版本之间有过变更。

   要更新插件，请前往插件详情页 **Administration** > **Plugins and Data** > **Plugins** > **Plugin\_name**，点击 **Update**。Grafana Cloud 用户还可以在 [grafana.com](https://grafana.com/?pg=removal-of-angularjs-support-in-grafana-what-you-need-to-know&plcmt=in-text) 的实例详情页一次性更新所有插件。
2. **在我们的[文档](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)中搜索该插件，寻找可用的迁移建议。** 如果没有，请根据你的用例，在我们的可视化、数据源与插件目录中浏览最合适的替代品。
3. **开始迁移。** 一旦知道自己受何种影响，就先处理最重要的受影响仪表盘。如果使用 Grafana Enterprise 或 Grafana Cloud，你可以用 [usage insights](https://grafana.com/docs/grafana/latest/dashboards/assess-dashboard-usage/?pg=blog&plcmt=body-txt) 帮助排定优先级。然后编辑受影响的 panel，改用替代插件。
4. **在 Grafana 11 之前先在你的实例上尝试移除 AngularJS 支持**，验证一切符合预期 —— 这是终极测试。可以通过添加[配置参数](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=blog&plcmt=body-txt#angular_support_enabled) `angular_support_enabled=false` 来完成；Grafana Cloud 用户则可通过联系 Grafana support 完成。

## 如何从 AngularJS 插件迁移

对某些 Grafana 核心插件（无需安装的内置可视化），可以自动迁移。当实例移除 AngularJS 支持时，会自动发生迁移；也可在 panel 编辑器中手动触发；或者通过启用 [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=blog&plcmt=body-txt) `autoMigrateOldPanels` 触发。对于后者，你需要保存改动，才能把新的插件 ID 持久化到 `dashboard.json` 中。

自动迁移支持下表所示插件。每个目标插件也都内置于 Grafana，无需安装。

|  |  |
| --- | --- |
| **插件** | **迁移目标** |
| Graph (old) | Time series |
| Singlestat | Stat |
| Stat (old) | Stat |
| Table (old) | Table |
| Worldmap | Geomap |

不过大多数情况下，迁移是手动的。对数据源，你需要（必要时）安装，配置合适的数据源，然后在仪表盘 panel 的查询编辑器中选择它。同样，panel 插件也需要（必要时）安装、选为可视化类型，然后按需配置以展示你的数据。

**即使可以自动迁移，我们也强烈建议你在 Grafana 11 关闭 AngularJS 支持之前先尝试迁移**，以验证一切仍按预期工作。特别是，视用例不同，legacy graph panel 最合适的替代品可能是 time series、bar chart 或 histogram 可视化。

## 移除 AngularJS 支持后会发生什么？

如果一个插件依赖 AngularJS 支持、而该支持在 Grafana 实例上不可用，该插件将加载失败。它不会在目录中显示为已安装，之前配置过的数据源不会出现在数据源列表里，任何需要该插件的仪表盘 panel 会显示类似这样的警告：`Error loading: plugin_name` 或 `Panel plugin not found: plugin_name`。

会自动迁移到 React 替代插件的插件会被加载。配置不会丢失。`dashboard.json` 保持完整，可以编辑以使用替代插件。如果移除 AngularJS 支持只是通过 feature toggle 临时进行，而你重新启用了支持，那么所有配置过的数据源都会重新出现，仪表盘也会恢复工作。

## AngularJS 支持什么时候被移除？

在 Grafana 11（4 月发布预览版、5 月正式可用）中，对所有 Grafana Cloud 用户与自建（OSS 与 Enterprise）安装，AngularJS 支持将默认关闭。

新的 Grafana Cloud 用户将无法申请在其实例上添加 AngularJS 支持。自建用户可以通过配置参数 `angular_support_enabled=true` 重新启用支持，但考虑到即将到来的彻底移除，我们极不推荐这么做。

在 Grafana 12 中，AngularJS 支持将与配置参数开关一起被完全移除。

## Grafana 插件的下一步

这种规模的弃用从来都不轻松。我们不得不与社区中许多优秀的插件告别，我们也知道对 Grafana 用户而言一定程度的干扰不可避免。

然而前景是光明的。目录仍在扩展，出现了令人兴奋的新插件，例如 [variable panel](https://grafana.com/grafana/plugins/volkovlabs-variable-panel/?pg=blog&plcmt=body-txt) 与 [funnel panel](https://grafana.com/grafana/plugins/mckn-funnel-panel/?pg=blog&plcmt=body-txt)。我们的工具与平台已经演进，让插件更强大 —— 例如新的 [Scenes](https://grafana.com/blog/2023/09/12/grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today/?pg=removal-of-angularjs-support-in-grafana-what-you-need-to-know&plcmt=in-text) 框架，以及用 [create-plugin 工具](https://grafana.com/developers/plugin-tools/?pg=blog&plcmt=body-txt)简化插件的开发与维护。连使用插件都变得更简单，比如 Grafana Cloud 中[最近的改进](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt#install-plugins-from-within-grafana)让你能直接在 Grafana 内管理插件生命周期。

所以再强调一遍：

- 通过产品内警告与我们的工具，检查是否存在对 AngularJS 插件的依赖。
- 查阅[指引](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)，按需更新或迁移。
- 为 Grafana 11 默认移除 AngularJS 支持做好规划，避免意外。

下图展示一次版本升级的判定路径：

```
 升级到 Grafana 11（AngularJS 默认关闭）
              │
              ▼
   仪表盘里是否有 AngularJS 插件依赖？
   （看警告横幅 / 警告图标 / detect-angular-dashboards）
              │
      ┌───────┴────────┐
      │ 没有            │ 有
      ▼                ▼
   一切照旧      ┌──────────────────────────────┐
                │ 是内置的可自动迁移插件吗？      │
                │ Graph(old)→Time series       │
                │ Singlestat→Stat              │
                │ Stat(old)→Stat               │
                │ Table(old)→Table             │
                │ Worldmap→Geomap              │
                └───────┬──────────────┬───────┘
                        │ 是            │ 否
                        ▼               ▼
              自动替换为 React 版   手动迁移：
              （配置不丢失）        更新插件版本 → 查迁移建议
                                   → 选替代插件 → 改 panel
                        │               │
                        └───────┬───────┘
                                ▼
                  想在 11 之前验证？
                  angular_support_enabled=false
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
              一切正常，可升级        有 panel 报错 → 回去修
                                │
                                ▼
                     Grafana 12：连开关一起彻底移除
```

右侧那条「手动迁移」路径是绝大多数人的实际路径 —— 自动迁移只覆盖五个内置面板。

> 💡 **译注**：几个要点。第一，`angular_support_enabled` 是**配置参数**（写在 `grafana.ini` 或环境变量里），而 `autoMigrateOldPanels` 是 **feature toggle**，两者机制不同：前者决定是否加载 Angular 插件，后者决定是否自动把旧 panel 换成新的。第二，文中说「配置不会丢失」是基于 `dashboard.json` 仍然保留旧插件 ID —— 只要重新打开 Angular 支持，旧配置就能复活；但这只在 Grafana 11 阶段成立，到 Grafana 12 开关被删掉后就没有回头路了。第三，AngularJS v1 与 Angular（2+）是两个完全不同的框架，Grafana 说的是前者。第四，迁移 Graph (old) 时不要机械地选 Time series：单值展示选 Stat、分类对比选 Bar chart、分布选 Histogram 才更贴合原意。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 为 Grafana 11 默认移除 AngularJS 支持做好规划，避免意外
- 在 Grafana 11（4 月发布预览版、5 月正式可用）中，对所有自建与云端 Grafana 实例，AngularJS 支持将默认关闭
- 今天，Grafana 插件目录拥有超过 200 个插件，来自 Grafana、我们的商业伙伴以及社区

**行文脉络**

- 背景
- 插件：更新后的目录
- 如何判断你是否在使用基于 Angular 的插件
- 如果你正在使用 AngularJS 插件，该怎么做
- 如何从 AngularJS 插件迁移
- 移除 AngularJS 支持后会发生什么？
- AngularJS 支持什么时候被移除？
- Grafana 插件的下一步

*（本段由正文结构与核心要点自动整理。）*
