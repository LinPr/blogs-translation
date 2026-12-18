# Grafana 10.2 发布：Grafana 面板标题生成器、交互式可视化等

> 原文标题：Grafana 10.2 release: Grafana panel title generator, interactive visualizations, and more
> 原文链接：https://grafana.com/blog/grafana-10-2-release-grafana-panel-title-generator-interactive-visualizations-and-more/
> 发布日期：2023-10-25

---


## 核心要点

- Grafana 10.2 来了！
- 下载 Grafana 10.2
- 让我们深入 Grafana 10.2！
- 今天就来下载 Grafana 10.2，或在 Grafana Cloud 上探索 Grafana 的全部新特性 —— 它提供慷慨的永久免费套餐以及适配各种需求的定制套餐
- 当你选择 kind is equal to server 时，你会按 HTTP 状态码看到数据，包括 span 数、错误率，以及从 P50 到 P99 的延迟

## 导读

Grafana 10.2 来了！；下载 Grafana 10.2；让我们深入 Grafana 10.2！。全文分 12 个小节展开。

---

Grafana 10.2 来了！

[下载 Grafana 10.2](https://grafana.com/grafana/download/?pg=blog&plcmt=button)

一如既往，最新版 Grafana 带来了大量 dashboard 与数据可视化改进。你可以给 Canvas 可视化添加*交互式*按钮；用 AI 自动生成 dashboard 面板标题与描述；在时间序列中放大特定的 y 轴取值区间。

受 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 持续走红的启发，我们还对 Tempo 数据源做了重大改进，包括直接从聚合后的 trace 展示 RED（rate、error、duration）指标。

在 Grafana Enterprise 中，我们还新增了帮助更好地管理用户与服务账号（service account）权限的新工具。

伴随这些特性的，还有简化告警流程、改进 trace 结果导航、优化 dashboard 管理的多项增强。

关于本次发布所有更新的完整概览，请参考我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-2/?pg=blog&plcmt=body-txt)。

关于每项特性的深入细节，我们的 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 提供了详尽信息。

让我们深入 Grafana 10.2！

## 改进的（且交互式的！）Grafana 可视化

*在所有版本的 Grafana 中以公开预览（public preview）提供*

Dashboard 比以往更动态。你现在可以给在 [Canvas 面板](https://grafana.com/blog/2023/05/11/use-canvas-panels-to-customize-visualizations-in-grafana/?pg=grafana-10-2-release-grafana-panel-title-generator-interactive-visualizations-and-more&plcmt=in-text)中创建的自定义可视化添加交互式按钮，让你能从 dashboard 直接调用特定 API 端点。

Grafana 10.2 还带来更多更新，帮你从可视化中挖掘更多洞见。在查看[时间序列](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt)面板与[蜡烛图（candlestick）](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/candlestick/?pg=blog&plcmt=body-txt)面板时，你现在可以在 y 轴上放大，并下钻到特定取值区间。我们还引入了若干细化改进，比如[仪表（gauge）](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/gauge/?pg=blog&plcmt=body-txt)样式调整，以及[柱状图（bar chart）](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/bar-chart/?pg=blog&plcmt=body-txt)的改进 —— 这些设计都是为了让你的可视化更直观、更有效。

## 用 AI 生成 Grafana 面板标题、描述与变更摘要

*在所有版本的 Grafana 中以公开预览提供*

名字里有什么？呃，有了 dashboard，你都不必再操心了。现在，当你向 Grafana dashboard 或面板输入数据时，AI 会推荐合适的标题与描述，省去搭建可视化与监控系统时的一层手工输入。

此外，当你对 Grafana dashboard 做出改动时，系统会自动生成这些改动的简明摘要。该特性不仅省时间，还能确保你拥有清晰的 dashboard 迭代历史。

要启用这些 AI 能力，你必须先启用 `dashgpt` [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=grafana-10-2-release-grafana-panel-title-generator-interactive-visualizations-and-more&plcmt=in-text#experimental-feature-toggles)，然后安装并配置 Grafana 的 LLM app 插件。更多信息请参考 [Grafana LLM app 插件文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/llm-plugin/?pg=grafana-10-2-release-grafana-panel-title-generator-interactive-visualizations-and-more&plcmt=in-text)。Grafana Cloud 用户请提交支持工单来启用该特性。

启用后，在面板与 dashboard 的 **Title** 与 **Description** 字段旁，或在你点击 **Save** 按钮时，留意 **✨ Auto generate** 选项。

## 用公共 dashboard 分享你的 dashboard，现已 GA

*在所有版本的 Grafana 中正式可用（GA）*

你现在可以在不需要任何人登录的情况下分享 dashboard。使用当前的分享模型，你可以创建公共 dashboard URL，把 Grafana dashboard 分享给任何人。这意味着你的数据对同事、利益相关者或你选定的任何人都更易获取。（看，妈妈，这是我做的！）若需要变更，你可以暂停该 dashboard、做出更新，再恢复分享。有了公共 dashboard，分享流程既简化又灵活。

想了解更多，见我们的[公共 dashboard 文档](https://grafana.com/docs/grafana-cloud/whatsnew/?pg=blog&plcmt=body-txt#public-dashboards)。

## 把 Grafana 告警与 Grafana OnCall 集成

*在所有版本的 Grafana 中正式可用*

在 Grafana 10.2 中，你可以把 Grafana Alerting 连接到 Grafana OnCall，这意味着你的告警现在能无缝遵循你指定的升级链（escalation chain）与排班。通过这一集成，你还可以路由告警、检测趋势、识别模式，帮助改进告警管理。

想了解更多，见我们的 [Grafana OnCall 与 Alerting 集成文档](https://grafana.com/docs/grafana/next/alerting/alerting-rules/manage-contact-points/configure-oncall/?pg=blog&plcmt=body-txt)。

## 用 Grafana Tempo 计算 RED 指标并按标签分组 trace span

*在所有版本的 Grafana 中以实验特性（experimental）提供*

使用 Grafana Tempo 中的 [Metrics Summary](https://grafana.com/docs/tempo/latest/api_docs/metrics-summary/?pg=blog&plcmt=body-txt) 特性来聚合 span 并计算 RED 指标。这让你直接看到 trace span 的请求速率、错误率与耗时。

当你选择 **kind is equal to server** 时，你会按 HTTP 状态码看到数据，包括 span 数、错误率，以及从 P50 到 P99 的延迟。

要看更多细节，可以按 HTTP 方法与服务名聚合，观察各服务的表现、它们使用的方法与产生的状态码。

想了解更多，请阅读我们在 Grafana Tempo 数据源中如何使用[「aggregate by」计算 RED 指标](https://grafana.com/docs/grafana-cloud/whatsnew/?pg=blog&plcmt=body-txt#tempo-data-source-aggregate-by-search-option-to-compute-red-metrics-over-spans-aggregated-by-attribute)的文档。

我们还推出了新的 TraceQL 能力，允许你为每条 trace 查询多个 span set，从而获得更精准的 trace 搜索结果。这项实验性能力不再需要你在长长的 span 与 span ID 列表中翻找，而是按特定标签对 span 分组 —— 比如服务名、主机名、云区域，甚至 span 上的属性如 method、URL 或状态码。

例如，按服务名分组时，结果会清晰地归类到「load generator」或「ride-sharing app」这类服务之下。点击服务链接会直接把你带到该 trace 及其中特定的 span，简化导航与分析流程。

想了解更多，见我们的[每条 trace 多个 span set 文档](https://grafana.com/docs/grafana-cloud/whatsnew/?pg=blog&plcmt=body-txt#multiple-spansets-per-trace)。

## 把 dashboard 变量直接用于 transformation

*在所有版本的 Grafana 中以实验特性提供*

在 Grafana 10.2 中，你可以在 transformation 内使用 dashboard 变量来创建自适应的面板。此前只有 **add field from calculation** 这一个 transformation 支持这么做。现在你可以把变量用于一系列 transformation。例如，你可以用 dashboard 变量作为阈值来过滤数据，或基于另一个变量设置行数上限，而面板会实时更新。

此外，新的静默（muting）特性会在 transformation 不适用于你的数据时将其弱化显示。如果你只有一条数据序列，**merge transformation** 会灰显，因为它需要两条序列才能工作。一旦你加入另一条序列，该 transformation 又变为可用。这些更新提供了更动态的面板与更清晰的界面，帮你优化数据可视化工作。

想了解更多，见我们的[transformation 中支持 dashboard 变量文档](https://grafana.com/docs/grafana-cloud/whatsnew/?pg=blog&plcmt=body-txt#support-for-dashboard-variables-in-transformations)。

## Grafana Pyroscope 数据源支持模板变量

*在所有版本的 Grafana 中正式可用*

Grafana Pyroscope 数据源现在支持模板变量。你可以定义诸如 `profile type` 或 `label` 这样的变量，并即时预览其取值。通过同步变量，你还可以修改并应用查询，在火焰图中看到实时数据更新。当你调整 profile type 或 label 时，关联的 label 取值会动态变化。

## 用临时凭证（Temporary Credentials）配置 AWS 数据源

*在 Grafana Cloud 中以私有预览（private preview）提供*

此前在 Grafana Cloud 中使用 CloudWatch 数据源插件，意味着要生成长期的 AWS 用户凭证，并定期在 AWS 与 Grafana 两边轮换 secret key。

现在，借助临时凭证，你创建一个 IAM role 让 Grafana 去扮演（assume）以查询数据。这些凭证会过期，免去了手工轮换密钥的必要。这种方式让你维护 AWS 数据源的工作更少。

想了解更多，见我们的 [CloudWatch 数据源中的临时凭证文档](https://grafana.com/docs/grafana-cloud/whatsnew/?pg=blog&plcmt=body-txt#temporary-credentials-in-cloudwatch-data-source)。

## 用改进的 dashboard 浏览功能导航与管理 Grafana dashboard

*在所有版本的 Grafana 中正式可用*

当你在 Grafana 中打开 **Dashboards** 视图，你会立刻注意到通用文件夹（general folder）不见了。但别担心，此前位于该文件夹中的 dashboard 现在会与其他文件夹一起显示，简化你的导航体验。

另外，性能升级确保无论你查看 10 项还是 10,000 项，体验保持一致。包含大量 dashboard 的文件夹可以展开，便于滚动与搜索。

此外，新的文件夹视图改进把设置、权限与重命名功能整合进一个统一界面，让 dashboard 管理更容易。

想了解更多，见我们的[新的浏览 dashboard 文档](https://grafana.com/docs/grafana-cloud/whatsnew/?pg=blog&plcmt=body-txt#new-browse-dashboards)。

## Grafana 中通过「No basic role」实现更好的访问控制

*在 Grafana Cloud 与 Grafana Enterprise 中正式可用*

随着 **No basic role** 的引入，Grafana 管理员对 Grafana 中的访问管理有了更多控制。这个新角色不带任何预定义权限，让管理员可以用 API 或 UI 为特定服务账号或用户设置自定义能力（capability）。

想了解更多，见我们的 [No basic role 文档](https://grafana.com/docs/grafana-cloud/whatsnew/?pg=blog&plcmt=body-txt#no-basic-role)。

下图按主题梳理了 Grafana 10.2 的主要更新与各自的成熟度：

```
                    ┌──────────────────────────────────────────┐
                    │            Grafana 10.2                  │
                    └──────────────────────────────────────────┘
        ┌───────────────────┬────────────────────┬───────────────────┐
        ▼                   ▼                    ▼                   ▼
  ┌───────────┐      ┌────────────┐      ┌────────────┐     ┌─────────────┐
  │ 可视化     │      │ AI 辅助     │      │ Tempo      │     │ 访问控制     │
  ├───────────┤      ├────────────┤      ├────────────┤     ├─────────────┤
  │ Canvas 按钮│      │ 面板标题    │      │ Metrics    │     │ No basic    │
  │ y 轴下钻   │      │ 描述生成    │      │ Summary    │     │ role        │
  │ gauge/柱图 │      │ 变更摘要    │      │ TraceQL    │     │ (Cloud/Ent) │
  │  (预览)    │      │  (预览)     │      │ 多 span set│     │  (GA)       │
  └───────────┘      └────────────┘      │  (实验)     │     └─────────────┘
                                          └────────────┘
        ┌───────────────────┬────────────────────┬───────────────────┐
        ▼                   ▼                    ▼                   ▼
  ┌───────────┐      ┌────────────┐      ┌────────────┐     ┌─────────────┐
  │ 公共      │      │ OnCall     │      │ Pyroscope  │     │ CloudWatch  │
  │ dashboard │      │ 告警集成    │      │ 模板变量    │     │ 临时凭证     │
  │  (GA)     │      │  (GA)      │      │  (GA)      │     │ (私有预览)   │
  └───────────┘      └────────────┘      └────────────┘     └─────────────┘
```

选择是否启用某项特性时，先看它的成熟度标签：GA 可放心用于生产，公开预览适合尝鲜但需留意接口变动，实验特性则不应作为关键路径依赖。

> 💡 **译注**：Grafana 的成熟度分三档 —— experimental、public preview、generally available（GA）。三者不仅是措辞差异，也对应配置开关的状态：实验特性往往藏在 `feature_toggles` 里（如本例的 `dashgpt`），公开预览多半默认可用但界面会标注，GA 则是无需开关的稳定功能。

## 进一步了解 Grafana 10.2

关于所有最新更新的完整概览，请参考我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、[changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's new 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-2/?pg=blog&plcmt=body-txt)。

你也可以加入我们的 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-10-2-release-grafana-panel-title-generator-interactive-visualizations-and-more&plcmt=in-text)参与讨论。分享你对新特性的想法、讨论最佳实践，并探索把这些更新融入 dashboard 与可视化的创新方式。

### 现在就升级 Grafana

今天就来下载 [Grafana 10.2](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)，或在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上探索 Grafana 的全部新特性 —— 它提供慷慨的永久免费套餐以及适配各种需求的定制套餐。今天就用 [Grafana Cloud 免费](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)开始可视化你的数据！

关于升级当前 Grafana 环境的指导，请参考我们的[升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)。

## 衷心感谢！

向敬业的 Grafana 社区致以最热烈的敬意。你们的贡献 —— 从 PR 到反馈 —— 在每个版本中都发挥着关键作用，让 Grafana 变得更好。你们的热情与投入也驱动着 Grafana Labs 的团队持续创新与改进。

---

## 总结

**关键结论**

- Grafana 10.2 来了！
- 下载 Grafana 10.2
- 让我们深入 Grafana 10.2！

**行文脉络**

- 改进的（且交互式的！）Grafana 可视化
- 用 AI 生成 Grafana 面板标题、描述与变更摘要
- 用公共 dashboard 分享你的 dashboard，现已 GA
- 把 Grafana 告警与 Grafana OnCall 集成
- 用 Grafana Tempo 计算 RED 指标并按标签分组 trace span
- 把 dashboard 变量直接用于 transformation
- Grafana Pyroscope 数据源支持模板变量
- 用临时凭证（Temporary Credentials）配置 AWS 数据源

*（本段由正文结构与核心要点自动整理。）*
