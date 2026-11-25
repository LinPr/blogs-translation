# Grafana 中的 Canvas 面板：用全部最新特性创建自定义可视化

> 原文标题：Canvas panel in Grafana: create custom visualizations with all the latest features
> 原文链接：https://grafana.com/blog/canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features/
> 发布日期：2024-05-15

---


## 核心要点

- 用 transformations 更充分利用数据的 10 种方式
- Canvas 面板在 Grafana 10 中正式可用，它把 Grafana 的强大与自定义元素的灵活性结合起来
- 让我们看看在 Grafana 11（现已正式可用）中我们加入的所有令人兴奋的新特性
- 今天下载 Grafana 11，或注册 Grafana Cloud 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案
- Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展

## 导读

Canvas 面板在 Grafana 10 中正式可用，它把 Grafana 的强大与自定义元素的灵活性结合起来。[Canvas 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)是可扩展的、由表单构建的面板，你可以用它把元素明确地摆放在静态与动态布局中。这让你能够以标准 Grafana 面板无法做到的方式设计自定义可视化并叠加数据。最棒的部分？这一切都能在 Grafana 的 UI 里完成。（全文分 5 个小节展开。）

---

让我们看看在 [Grafana 11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)（现已正式可用）中我们加入的所有令人兴奋的新特性。

### 流程图（Flowcharting）

现在你可以在 canvas 面板中构建丰富的动态流程图。从流程流图到复杂网络拓扑图，你可以创建并自定义连接，来可视化元素之间的关系。

每个元素都有一系列锚点（anchor point），连接可以附着其上。

只需从一个锚点点击并拖拽到另一个锚点，就能创建一条新连接。

如果你敢于尝试、只是想随手一放，也可以创建不终止于锚点的连接！

要改变连接的形状，只需拖拽任一线段的中点控制点，就能创建新的顶点。当拖到接近垂直或水平时，你会看到线段吸附到位。

要移除一个顶点，把它拖回到形成直线的位置使其吸附即可。

你自定义的连接形状不会直接受锚点元素位置的影响。移动源元素与目标元素，只会分别影响第一段与最后一段的显示方式。注意：保存模型存储自定义连接形状的方式使其不关心元素是否被移动过。简言之：元素移动时，你的顶点不会跟着移动。

不过，删除某个元素会移除所有以它为终点的连接。

你可以自定义连接的颜色、粗细与圆角半径，甚至把这些样式绑到数据上。这在标记某条有问题的连接时特别有用！你还可以指定箭头方向、线条样式（实线、虚线、点线），甚至为连接添加动画来帮助可视化流向。

要删除一条连接，直接点击这条连接，然后按 **Delete** 或 **Backspace** 键。

要旋转一个元素，先选中它，然后点击并拖拽旋转控制点。要同时旋转多个元素，按住 Shift 选择以显示组旋转控制点。

注意：虽然旋转会影响元素的锚点，但它不应影响你连接的整体形状。考虑到这一点，你可能需要重绘连接以达到期望的效果。

我们用 Canvas 面板做流程图的目标，是让你能够可视化、理解并更好地掌控复杂系统。你应当能够快速、以用户友好的方式把图摆出来，而不必操心那些往往很脆弱、很琐碎的细节。那些细节交给我们！

如果你想进一步了解幕后的细节，我邀请你深入看看 [Canvas 连接背后的源代码](https://github.com/grafana/grafana/tree/main/public/app/plugins/panel/canvas/components/connections)。

下图示意 Canvas 流程图里「元素 / 锚点 / 连接 / 顶点」四者的关系：

```
      ┌──────────────┐                      ┌──────────────┐
      │   元素 A     │                      │   元素 B     │
      │              │                      │              │
      │  ·  ← 锚点   │◀──── 连接 ────┬─────▶│  ·  ← 锚点   │
      │  ·           │                │     │  ·           │
      └──────────────┘                │     └──────────────┘
                                      ● ← 拖拽中点新增的顶点
                                        （删除元素 B 会移除这条连接）

  锚点       : 连接可以挂载的位置，随元素旋转而移动
  顶点(vertex): 自定义的拐点，元素移动时保持不动
  连接       : 可绑定数据 → 颜色 / 粗细 / 圆角 / 箭头 / 动画
```

### 创建交互式按钮

现在你可以在 canvas 面板中加入交互式按钮。按钮可以被配置为调用某个 API endpoint。这把 Grafana 的能力推向了新高度，让你能创建可用于控制外部系统的交互式仪表盘。

你可以为 canvas 按钮配置基础的、未认证的 HTTP 请求，例如 GET、POST 与 PUT，并支持多种 payload 内容类型，包括 JSON、text、JavaScript 等。API 编辑器也完全兼容[仪表盘变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)，因此在配置 API 的 endpoint、query 参数、header 参数与 payload 时，你可以提供更丰富的上下文！

canvas 按钮把 Grafana 转变为一个双向的监控方案，我们很期待看到社区如何采用它。到目前为止，我们已看到[用户向自己的 InfluxDB 写数据](https://community.grafana.com/t/use-canvas-button-to-write-data-point-to-influxdb/108179?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)，以及尝试完全不离开 Grafana 就管理他们的 IT 基础设施。

### 易用性改进

#### 平移与缩放

对于特别大的 canvas，你可以启用平移与缩放特性开关，无缝地浏览你的设计。

要启用该特性，你必须先开启 `canvasPanelPanZoom` [特性开关](https://grafana.com/docs/grafana/next/setup-grafana/configure-grafana/feature-toggles/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)。开启后，你可以把 canvas 编辑器选项中的 `Pan and zoom` 与 `Infinite panning` 都打开来试用。该特性处于公开预览阶段，[我们欢迎任何反馈](https://github.com/grafana/grafana/issues/new?assignees=&labels=&projects=&template=1-feature_requests.md&labels=area/panel/canvas)。

#### 吸附与对齐

过去，想相对于 canvas 的其他部分精确摆放某个元素或一组元素并不容易。现在你可以毫不费力地在 canvas 上吸附（snap）并对齐某个元素或一组元素。

#### 扩展的数据链接支持

在 Canvas 面板中，支持数据链接的元素比以往任何时候都多。此前支持仅限文本元素与指标值元素。现在，几乎所有元素都支持数据链接。数据链接让你能链接其他仪表盘与外部资源，并以模板变量与数据的形式携带当前仪表盘的上下文。想了解如何在 canvas 中设置数据链接，请参阅我们的 [Canvas 面板文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text#data-links)。

## 在 Grafana 中开始使用 Canvas 面板

想今天就体验 Grafana 中的 Canvas 面板？你可以[用 play.grafana.org 上的这个演示仪表盘](https://play.grafana.org/d/adl8u6nt2mfwgc/g11-canvas-demo?orgId=1&from=now-6h&to=now&refresh=5s)探索本文概述的全部内容。

把这些令人兴奋的更新汇聚在一起，Canvas 面板正在成长为 Grafana 中一个强大而多才多艺的可视化工具，让你把数据绑定到契合具体用例的自定义可视化上。

## 进一步了解 Grafana 11

Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展。进一步了解有哪些新东西，包括：

- [如何不写任何 PromQL 也能探索指标](https://grafana.com/blog/2024/05/14/how-to-explore-metrics-without-promql-queries-in-grafana/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)
- [用 transformations 更充分利用数据的 10 种方式](https://grafana.com/blog/2024/05/14/grafana-transformations-10-new-ways-to-get-more-out-of-your-data/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)
- [Grafana Alerting 中用于更快事故响应的最新工具](https://grafana.com/blog/2024/05/14/grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)

想看所有最新特性的实际效果，请观看我们在 GrafanaCON 2024 的 [「Grafana 11 Deep Dive」](https://youtu.be/8pPJ_X1xPfA?feature=shared) 场次，现已可按需观看。

Grafana 11 全部新特性的详尽清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/v11.0/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的[新特性文档](https://grafana.com/docs/grafana/v11.0/whatsnew/whats-new-in-v11-0/?pg=blog&plcmt=body-txt)。

## 升级到 Grafana 11

[今天下载 Grafana 11](https://grafana.com/grafana/download/11.0.0?pg=blog&plcmt=body-txt)，或注册 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号吧。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从更早版本升级的用户提供了分步说明，以确保平滑过渡。

## 加入 Grafana Labs 社区

我们[欢迎你对 Canvas 的任何反馈](https://github.com/grafana/grafana/issues/new?assignees=&labels=&projects=&template=1-feature_requests.md&labels=area/panel/canvas)，也期待与社区在未来开发中合作。想了解 Canvas 的起源？看看[我们最初那篇 Canvas 面板博客](https://grafana.com/blog/2023/05/11/use-canvas-panels-to-customize-visualizations-in-grafana/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)。

我们也邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你对新特性的体验、讨论最佳实践，并探索把这些更新整合进你工作流的创意方式。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features&plcmt=in-text)致以衷心感谢！

从 pull request 到宝贵反馈，你们的贡献对持续改进 Grafana 至关重要。你们的热情与投入，激励着 Grafana Labs 不断创新、持续提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Canvas 面板与传统面板的本质区别是「元素与数据解耦」：折线图、表格这类面板由数据驱动布局，而 Canvas 的布局由你手工摆放，数据只是绑定到元素上的属性。这让它适合做拓扑图、大屏、状态看板这类「布局本身就是信息」的场景。按钮调用 API 的能力目前限于未认证的基础 HTTP 请求，敏感操作仍应放在后端做鉴权。

---

## 总结

**关键结论**

- 用 transformations 更充分利用数据的 10 种方式
- Canvas 面板在 Grafana 10 中正式可用，它把 Grafana 的强大与自定义元素的灵活性结合起来
- 让我们看看在 Grafana 11（现已正式可用）中我们加入的所有令人兴奋的新特性

**行文脉络**

- 在 Grafana 中开始使用 Canvas 面板
- 进一步了解 Grafana 11
- 升级到 Grafana 11
- 加入 Grafana Labs 社区
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
