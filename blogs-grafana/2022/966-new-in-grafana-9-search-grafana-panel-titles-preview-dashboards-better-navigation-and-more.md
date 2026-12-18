# Grafana 9 新功能：搜索 panel 标题、预览 dashboard、更好的导航，还有更多！

> 原文标题：New in Grafana 9: Search Grafana panel titles, preview dashboards, better navigation, and more!
> 原文链接：https://grafana.com/blog/new-in-grafana-9-search-grafana-panel-titles-preview-dashboards-better-navigation-and-more/
> 发布日期：2022-07-12

---

## 核心要点

- Grafana 9 在导航与搜索上做了三项可用性改造：加宽并展开的竖向导航栏、导航栏内可直接访问的「星标 dashboard」、以及从 Explore 直接把查询变成 panel 或 dashboard。
- 搜索从「按 dashboard 标题查」扩展成「按 panel 标题查」，并改用全文检索技术重写，查询与排序都更快、结果相关性更高。
- 有三个能力在 OSS 里以 feature flag 形式提供：`savedItems`（导航里的星标 dashboard）、`panelTitleSearch`（按 panel 标题搜索）、`dashboardPreviews`（dashboard 预览）。
- dashboard 预览功能是在 Grafana Labs 内部 hackathon 上由一个 Grafanista 小队做出来的，初衷是「dashboard 名字不够用来找到正确的那个」。
- Explore 里点 **Add to dashboard**，新 panel 会自动带上全部查询和一份基于当前结果的默认可视化，省掉「先查再复制到 dashboard」的搬运。
- 上述 beta 能力在 Grafana Cloud 上要联系 Grafana Labs 支持开通。

## 导读

这是一篇功能速览式的产品公告，主题集中在 Grafana 9 的 **UI 与检索层**，而不是数据源或查询语言。三块内容分别是：导航怎么变得更像「入口」而不是「菜单」、搜索怎么从只认得 dashboard 名字变成也认得 panel 名字并支持预览、以及 Explore 与 dashboard 之间的那道墙怎么被拆掉。对日常在几十上百个 dashboard 里找东西的人来说，这几项改动省下的时间比任何新可视化类型都直接。

---

Grafana Labs 全体团队非常高兴地把我们最新最强的版本 [Grafana 9](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt) 带给大家，今年我们是在 [GrafanaCONline](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt) 上介绍它的。除了推出 [Grafana Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=blog&plcmt=body-txt)、新的[命令面板](https://grafana.com/blog/2022/06/22/new-in-grafana-9-introducing-the-command-palette/?pg=blog&plcmt=body-txt)，以及让[基于角色的访问控制正式 GA](https://grafana.com/blog/2022/06/27/new-in-grafana-9-role-based-access-control-rbac-is-now-ga/?pg=blog&plcmt=body-txt) 之外，我们还对 Grafana 的导航与搜索功能做了大幅更新，目的是在用户的可观测性旅程中持续支持社区和用户。

## Grafana 9 的导航

在 Grafana 9 里，我们把资源和精力投在了改进 Grafana UI 内部的导航上。目标是让在 Grafana 里穿行更符合直觉，并帮助团队改善他们在组织内共享数据的方式。

### 增强的竖向导航栏

首先，我们更新了竖向导航栏，把它做得更大、更易读。用户现在可以展开竖向导航栏，从而更好地总览 Grafana 的全部功能以及已安装的集成。

![展开后的 Grafana 9 竖向导航栏](https://a-us.storyblok.com/f/1022730/3238e81b63/grafnaa-9-features-expanded-vertical-navigation-bar.png/m/filters:format(webp):quality(90)/)

### 导航栏里的星标 dashboard（beta）

此外，用户现在可以直接从 Grafana 的导航里保存并访问自己最爱的可视化：竖向导航栏里新增了一个星标 dashboard 区块。

![导航栏中的星标 dashboard 区块](https://a-us.storyblok.com/f/1022730/ad13568792/grafana-9-features-starred-dashboards.png/m/filters:format(webp):quality(90)/)

*注：导航栏里的星标 dashboard 目前是需要主动开启的功能，只能通过启用* *`savedItems`* *feature flag 来访问。关于 feature toggle 的更多内容，见我们的 Grafana 文档中的* *[feature toggles](https://grafana.com/docs/grafana/latest/packages_api/data/featuretoggles/?pg=blog&plcmt=body-txt)* *。*

> 💡 **译注**：为什么这些功能都藏在 feature flag 后面？因为 `savedItems` 和 `dashboardPreviews` 都改动了导航与检索的**数据模型**——前者要为每个用户持久化一份「收藏」清单，后者要额外存储并定期刷新每个 dashboard 的缩略图快照。这类落库的、长期有后台任务在跑的能力，一旦放出去就很难再改语义，所以 Grafana 选择先在 OSS 里以 opt-in 方式收集反馈，同时只在 Cloud 上按需开通。想试的话，把对应的 flag 打开就行，不需要换版本。

### 在 Explore 里创建 panel 和 dashboard

有了 Grafana 9，现在可以直接在 Explore 模块里创建 panel 和/或 dashboard。点击 Explore 工具栏里的 **Add to dashboard** 按钮，用户就能在新的或已有的 dashboard 里创建一个 panel。生成的 panel 会带上该 panel 的全部查询，以及一份从 Explore 当前结果里自动挑出来的默认可视化。

![从 Explore 把查询直接加到 dashboard](https://a-us.storyblok.com/f/1022730/a4549d9946/grafana-9-features-add-panels-in-dashboards.png/m/filters:format(webp):quality(90)/)

## Grafana 搜索的改进

### 按 panel 标题搜索（beta）

除了按标题搜索 dashboard，你现在还可以按 panel 标题搜索！如果某个 panel 的标题匹配你的搜索词，它就会出现在搜索结果里。

整体搜索性能也提升了：查询和排序都变快了，结果相关性更高，因为 Grafana 现在由全文检索技术驱动。

*注：这项目前在 Grafana OSS 里是需要主动开启的功能，通过启用* *`panelTitleSearch`* *feature flag 访问。关于 feature toggle 的更多内容，见* *[feature toggles](https://grafana.com/docs/grafana/latest/packages_api/data/featuretoggles/?pg=blog&plcmt=body-txt)**。*

![按 panel 标题搜索的搜索结果](https://a-us.storyblok.com/f/1022730/97b94250e5/grafana-9-features-search-panel-titles.png/m/filters:format(webp):quality(90)/)

### dashboard 预览（beta）

搜索 dashboard 变容易的另一个原因，是 dashboard 预览。dashboard 预览给出全部可用 dashboard 的缩略总览，当 dashboard 的名字不足以帮你判断时，它能让你快速找到对的那一个。有趣的事实：这个功能是公司内部一次 [Grafana Labs hackathon](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/?pg=blog&plcmt=body-txt) 上，一个 Grafanista 小队做出来的！

*注：这项目前在 Grafana OSS 里是需要主动开启的功能，通过启用* *`dashboardPreviews`* *feature flag 访问。更多细节参见* *[Dashboard previews 文档](https://grafana.com/docs/grafana/next/dashboards/previews/?pg=blog&plcmt=body-txt)* *。*

![dashboard 预览视图](https://a-us.storyblok.com/f/1022730/870987d4a1/grafana-9-features-dashboard-preview.png/m/filters:format(webp):quality(90)/)

## 告诉我们你怎么看 Grafana 9！

Grafana 9 的导航与搜索更新，会让个人和团队都更容易使用 Grafana。如果你想在 Grafana Cloud 上使用其中任何 beta 功能，请联系 [Grafana Labs 客户支持](https://grafana.com/contact?pg=new-in-grafana-9-search-grafana-panel-titles-preview-dashboards-better-navigation-and-more&plcmt=in-text)。

想看到 Grafana 9 全部最新功能的演示——包括新的 [Grafana Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=blog&plcmt=body-txt) 和[命令面板](https://grafana.com/blog/2022/06/22/new-in-grafana-9-introducing-the-command-palette/?pg=blog&plcmt=body-txt)——你可以按需回看 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上的「[Deep dive into Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)」专场。

Grafanista 们会继续创新以改进性能与可用性，但我们依然很想要社区的反馈！直接联系我们，或者在 [GitHub discussions](https://github.com/grafana/grafana/discussions/50887)、[Grafana Labs Community Slack](https://slack.grafana.com/?pg=new-in-grafana-9-search-grafana-panel-titles-preview-dashboards-better-navigation-and-more&plcmt=in-text) 里告诉我们你对 Grafana UX 的想法。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最省事的方式。我们有一个慷慨的永久免费额度，以及适配各种场景的付费方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

## 总结

- **这次发布的主题是「找得到」，不是「画得出」。** 三项导航改造加两项搜索增强，解决的都是「我知道有这个东西，但不知道它在哪」这类损耗，而不是新增可视化类型。
- **搜索的粒度从 dashboard 下沉到了 panel。** 这一层粒度变化最实际：排障时你往往记得「有个叫 p99 latency 的面板」，而不记得它挂在哪个 dashboard 下。
- **全文检索重写带来的是连带收益。** 查询与排序变快、结果相关性提高，是换检索引擎的直接结果；按 panel 标题搜索只是这套引擎暴露出来的一个新入口。
- **Explore 与 dashboard 之间的搬运被消掉了。** 先探索、后固化是 Grafana 的典型工作流，`Add to dashboard` 把「复制查询 → 新建 panel → 重选可视化」三步压成一步。
- **beta 功能要自己开 flag。** OSS 里的 `savedItems`、`panelTitleSearch`、`dashboardPreviews` 都是 opt-in，Cloud 上则走支持开通；尝鲜前先确认版本与 flag 名对得上。
