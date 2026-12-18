# Grafana 9.3 新特性：全新的导航体验

> 原文标题：Grafana 9.3 feature: New navigation updates
> 原文链接：https://grafana.com/blog/grafana-9-3-feature-new-navigation-updates/
> 发布日期：2022-12-08

---

## 核心要点

- Grafana 9.3 引入了全新的导航（beta）：菜单按「相关的工具归到一组」重排，页面统一加上面包屑（breadcrumbs）与侧边栏，顶部新增常驻 header 并内置 dashboard 搜索。
- 设计的两个关键场景是**新团队上手**和**故障响应**——前者要一致的布局来降低学习成本，后者要一致的行为来减少找东西的时间。
- Grafana OSS / Enterprise 自建实例通过 `topnav` feature toggle 开启；Grafana Cloud 需要联系支持团队开通。
- beta 期反馈走 Grafana 仓库的 navigation GitHub discussion（#58910），而非 issue。

## 导读

这是一篇产品公告，信息量集中在「改了什么、怎么打开」。真正值得注意的不是那三条 UI 变化，而是文中给出的设计动机：Grafana 已经从可视化工具长成了一个包含告警、OnCall、Incident、Synthetic Monitoring 的可观测性套件，功能越多、「找不到」和「跳不过去」的代价就越大。所以 9.3 的导航改造本质是一次**信息架构重排**，目标是把「一致」当成可用性指标来对待。开启了 beta 的团队可以直接反馈，因为这个版本后续还在迭代。

---

随着 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 从一个可视化平台成长为可观测性解决方案，我们一路加了很多工具。这些工具是为了在整个软件开发生命周期里帮到你——不管你是想[预防故障](https://grafana.com/go/observabilitycon/2022/incident-response-made-easier-with-grafana-alerting-oncall-and-incident/?pg=blog&plcmt=body-txt)、在[监控应用或基础设施](https://grafana.com/go/observabilitycon/2022/deep-dive-into-grafana-cloud-integrations-for-easy-to-use-infrastructure-monitoring/?pg=blog&plcmt=body-txt)，还是正处在[故障处理过程中](https://grafana.com/go/observabilitycon/2022/incident-response-made-easier-with-grafana-alerting-oncall-and-incident/?pg=blog&plcmt=body-txt)。

但无论我们做了多少工具，只要你找不到它们，或者在 Grafana 内部来去切换很别扭，它们就帮不上忙。Grafana 的易用性在两个关键时刻尤其重要：

1. 第一是某个组织、或组织里的一个新团队开始采用 Grafana 的时候。我们希望他们的上手过程更顺畅。这个场景下「一致」是关键。
2. 第二是故障响应流程，这时候速度真的重要。你希望产品的所有部分行为一致，这样你能轻松找到要找的东西，并在 Grafana 内的不同页面之间跳转。

基于这个思路，我们在最新的 [Grafana 9.3 版本](https://grafana.com/blog/2022/11/29/grafana-9.3-release/?pg=blog&plcmt=body-txt)里给 Grafana 换了一套新的外观与手感，配合新的导航特性（beta）带来一致的页面布局。

上面演示视频里，Grafana 重新设计的导航有以下亮点：

- 重做的导航菜单，把相关的工具归到一组，更容易找到你要的东西
- 更新后的布局带面包屑和侧边栏，让你能在页面之间快速跳转
- 新的 header 出现在 Grafana 的所有页面，其中包含 dashboard 搜索功能

## 开启 beta 版的新导航

如果你在本地跑的是 [Grafana 开源版](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt)，可以用 `topnav` feature toggle 开启新导航。关于[配置 Grafana](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=grafana-9-3-feature-new-navigation-updates&plcmt=in-text#feature_toggles)的更多内容见文档。

要在 Grafana Cloud 上开启新导航，请联系支持团队。

如果你已经加入了 beta，请通过 [navigation GitHub discussion](https://github.com/grafana/grafana/discussions/58910) 分享反馈。

## 进一步了解 Grafana 9.3

完整的新特性列表请看 [changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)，或者我们的 [Grafana 9.3 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-3/?pg=grafana-9-3-feature-new-navigation-updates&plcmt=in-text)。

你也可以来我们的 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-9-3-feature-new-navigation-updates&plcmt=in-text)，讨论任何新特性、工作流，或者怎样把这些改动融入你的 dashboard、查询和可视化。

另外，可以免费点播我们的「[Grafana 入门](https://grafana.com/go/webinar/getting-started-with-grafana/?pg=blog&plcmt=body-txt)」网络研讨会！

今天就[下载 Grafana 9.3](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v93&pg=grafana-9-3-feature-new-navigation-updates&plcmt=in-text)，或者在 [Grafana Cloud](https://grafana.com/get/?pg=blog&plcmt=body-txt) 上试用 Grafana 9.3——它提供慷慨的永久免费额度和适配各种场景的方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！升级安装的更多信息可以参考[升级 Grafana 文档](https://grafana.com/docs/grafana/latest/setup-grafana/upgrade-grafana/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：为什么一个「换导航」的改动值得单独发公告？因为 feature toggle 意味着它默认关闭——已有部署升级到 9.3 后界面不会有任何变化。这个策略在大型开源项目里很常见：先让愿意尝鲜的团队打开开关跑一段时间，把信息架构的问题（分组是否合理、面包屑层级是否符合直觉）暴露出来，再决定是否默认打开。所以 beta 期反馈渠道的优先级高于 issue。

---

## 总结

- **改的是信息架构，不是主题皮肤**：三条变化（分组菜单、面包屑 + 侧边栏、常驻 header 带搜索）都在解决同一个问题——功能变多后，用户找不到入口、跳不动页面。
- **评估标准已经写清楚了**：新团队上手要一致，故障响应要快。如果你的团队常用 Grafana 做 on-call，这次改动值得优先试用；如果只是偶尔看板，可以等默认开启。
- **开启方式按部署形态分三档**：OSS / Enterprise 自建改 `topnav` feature toggle，Grafana Cloud 找支持，两者都不是开箱即得。
- **9.3 同期还有其他改动**：同批发布的还有 [OAuth token 相关的安全增强](https://grafana.com/blog/2022/12/09/grafana-9-3-feature-grafana-oauth-token-improvements/)，升级前建议一起读完 changelog。
