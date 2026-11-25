# Grafana 3.0 稳定版发布

> 原文标题：Grafana 3.0 Stable Released
> 原文链接：https://grafana.com/blog/grafana-3-0-stable-released/
> 发布日期：2016-05-12

---

## 核心要点

- Grafana 3.0 稳定版发布，最大变化是重写的插件架构与 SDK：插件被拆成 App、Panel 等独立类型，可以脱离 Grafana 主仓库单独分发。
- 随包提供 `grafana-cli` 命令行工具，用它从 Grafana.net 插件仓库直接安装插件，装插件不再等于重新编译或替换 Grafana 二进制。
- 新增 templated data source：同一份 dashboard 可以套用到多个数据源实例，不必为每个实例复制一套面板。
- Preferences 提升到 org 与 user 两级，home dashboard、时区、主题都可分别设置；dashboard playlist 变为持久化，annotation 弹层可以携带可点击链接。
- 同期上线 Grafana.net 平台站，先提供插件仓库，dashboard 仓库、Hosted Grafana、Hosted metrics、on-prem 实例监控与备份均标注为即将推出。
- 数据源侧补上 InfluxDB 0.11+ 支持（含新函数），安装侧新增 OSX Homebrew 渠道。

## 导读

这篇是 Grafana 3.0 稳定版的发布公告，回答的是「3.0 到底改了什么、值不值得现在升级」。结论是这一版的重量级改动不在可视化，而在插件体系：插件从「打进 Grafana 主仓库」变成「装在本地目录里运行时加载」，并由此长出一整套以 Grafana.net 为中心的插件分发与安装链路。读完你能分清清单里哪些是能力增量（App / Panel 插件、模板化数据源、两级 Preferences），哪些只是体验打磨（UI 与 UI polish、annotation 链接），也能看清 2016 年 5 月这个时间点上哪些东西还只是「即将推出」。

---

Grafana 3.0 稳定版现在可以下载了！过去一个月我们一直在打磨特性、修 bug，并确认每件事都按预期工作。这个版本收到的热情与反馈远超我们的预期。下面的特性列表能让你更深入地了解 3.0 提供了什么，也顺便看看我们还在忙些什么。

下载 Grafana 3.0。Live Demo。

## 发布亮点

- **UI** 有大幅改进，并做了细节打磨
- **重新设计**的插件架构与 SDK
- **grafana-cli** 命令行工具随 Grafana 一起发布，用来安装插件
- **持久化**的 dashboard playlist
- **Preferences**：home dashboard、时区、主题，可按 org 与用户两级设置
- **新**的插件类型：App 与 Panel
- 围绕 Grafana 打造的**新平台站** [Grafana.net](https://grafana.net)

  - 插件仓库
  - dashboard 仓库（即将推出）
  - Hosted Grafana 与 Hosted metrics（即将推出）
  - 对 on-prem Grafana 的监控与备份（即将推出）
- **Annotation** 弹层里可以放可点击的链接
- **模板化数据源（templated data source）**：同一份 dashboard 可轻松复用于多个数据源实例
- **支持 OSX Homebrew** [Homebrew 安装说明](/docs/installation/mac/?pg=grafana-3-0-stable-released&plcmt=in-text)
- **支持** InfluxDB 0.11+（以及新函数）
- [完整 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)

{{< figure src="/images/posts/grafana/025-grafana-3-0-stable-released/01-plugin-install-path.svg" caption="3.0 的插件安装链路：插件住在 Grafana.net 仓库里，grafana-cli 把它解到本地 plugins/ 目录，Grafana 启动时读 plugin.json 完成注册——升级插件只是换目录里的文件。" >}}

> 💡 **译注**：为什么「重写插件架构」被排在亮点第二位，而不是 UI？因为在 3.0 之前，data source 和 panel 插件基本是长在 Grafana 主仓库里的 in-tree 代码，想加一种数据源或一种图表，得改 Grafana 源码、重新构建、把新二进制发出去。3.0 把插件变成「本地目录 + `plugin.json` 描述文件」的运行时加载物，于是第三方作者可以自己发插件、用户可以自己装插件，而 Grafana 本体不必跟着重编译。这条变化本身不产生任何新图表，但它决定了后面几年 Clock、Worldmap 这类插件能不能存在。

## 3.0 新特性视频（screencast）

我录了一段 19 分钟的视频，演示这个版本里所有主要的新特性。如果你更愿意读文字，可以看 [What's new in Grafana 3.0](/docs/guides/whats-new-in-v3/?pg=grafana-3-0-stable-released&plcmt=in-text) 这篇文章。

## 商业支持

我们在这里，就是为了让你的 Grafana 项目成功。[Grafana 商业支持订阅](https://grafana.net/support/plans)现在可以购买了。

- 获得 Grafana 开发团队核心成员的升级通道；我们会和你一起尽快解决任何 Grafana 问题。
- 三档生产级支持，响应时间和沟通渠道逐级增强；挑最适合你的那一档。
- 每一档都提供不限次数的故障支持。

我们坚持 Grafana 100% 开源的策略。如果你的组织认为 Grafana 有价值，请考虑购买订阅：你能直接获得 Grafana 核心团队的支持、bug 修复和培训。

## [Grafana.net](http://Grafana.net)

[Grafana.net](https://grafana.net) 提供一个中央仓库，让社区聚在一起发现、创建并分享插件（数据源、面板、App）和 dashboard。

我们同时在做一套托管的、兼容 Graphite 的数据源，会针对 Grafana 的使用方式做优化。把现有数据源和这个 OpenSaaS 选项混着用会很容易。最后，[Grafana.net](http://Grafana.net) 还可以充当管理你所有 Grafana 实例的枢纽：监控它们的健康状况与可用性、做 dashboard 备份等等。

> 💡 **译注**：这一段暴露了 3.0 的商业逻辑——插件仓库和 dashboard 仓库是「聚人」的入口，真正的收入来自后面的托管服务与多实例管理。所以清单里那些「即将推出」并不是随口一提的路线图，而是产品结构的一部分：先把分发中心建起来，再在上面卖托管与运维能力。对自建用户来说，实际能立刻用到的只有插件仓库。

## 插件展示

有了 Grafana 3.0 和 [Grafana.net](https://grafana.net)，发现和安装插件都非常快、非常简单。下面这几个我建议你试试！

#### [Clock Panel](https://grafana.net/plugins/grafana-clock-panel)

同时支持当前时间和倒计时两种模式。

#### [Worldmap Panel](https://grafana.net/plugins/grafana-worldmap-panel)

一个世界地图面板，既能吃普通 time series（前提是 series 名里带国家代码），也能吃 GeoHash 编码——后者可以和 Elasticsearch 的 GeoHash 聚合配合使用。

#### [Pie Chart Panel](https://grafana.net/plugins/grafana-piechart-panel)

一个简单的饼图面板，现在以外部插件的形式提供。

#### [WorldPing App](https://grafana.net/plugins/raintank-worldping-app)

这是一个完整的 Grafana App：它增加新的面板、数据源和页面，让你直接在自己 on-prem 的 Grafana 上做功能齐全的全球性能监控。

#### [Zabbix App](https://grafana.net/plugins/alexanderzobnin-zabbix-app)

这个 App 内含已经非常受欢迎的 Zabbix 数据源插件、2 个 dashboard 和一个 triggers 面板。它由 [Alexander Zobnin](https://github.com/alexanderzobnin/grafana-zabbix) 创建并维护。

完整插件列表见 [Grafana.net](https://grafana.net/plugins)。

{{< figure src="/images/posts/grafana/025-grafana-3-0-stable-released/02-plugin-types.svg" caption="Panel 与 DataSource 是单一能力的零件，App 是把零件加页面打包起来的容器：装 WorldPing 或 Zabbix 时，面板、数据源、页面会一次到位。" >}}

## 即将举行的网络研讨会

5 月 18 日，周三 - 1:00pm EDT

拆解 Grafana 的新插件架构。

Matt Toback 会深入讲解 Grafana 3.0 的新插件架构，以及如何用 [Grafana.net](http://Grafana.net) 扩展你的面板、数据源，甚至引入全新的应用。

立即注册

5 月 25 日，周三 - 1:00pm EDT

拆解 Grafana 的新插件架构。

Matt Toback 会深入讲解 Grafana 3.0 的新插件架构，以及如何用 [Grafana.net](http://Grafana.net) 扩展你的面板、数据源，甚至引入全新的应用。

立即注册

（译注：原文 5 月 18 日与 5 月 25 日两场的标题、讲者与简介完全相同，应为当时官网的排版笔误，这里照原文保留。）

## 致谢

非常感谢每一位帮忙测试 beta 版并报告问题的人。

下载 Grafana 3.0。Live Demo。

---

## 总结

- **这一版的分水岭是插件体系，不是 UI**：3.0 把插件从「Grafana 源码的一部分」变成「本地目录里的独立产物」，`grafana-cli` + Grafana.net 仓库补齐了分发与安装环节；UI 改进只是同一版本里的体验打磨。
- **升级收益能立刻感知的只有几项**：templated data source 解决「一份 dashboard 服务多个数据源实例」的复制问题，两级 Preferences 解决个人偏好与组织默认值的冲突，playlist 持久化解决刷新即丢的问题——其余亮点大多是「即将推出」。
- **注意「即将推出」的边界**：dashboard 仓库、Hosted Grafana、Hosted metrics、on-prem 实例监控与备份在公告时都还没有上线，把路线图当现成功能做技术选型会踩空。
- **插件的可维护性依赖外部作者**：Clock、Worldmap、Pie Chart、WorldPing、Zabbix 全是仓库里的第三方产物，其中 Zabbix App 由个人维护——装之前要接受「插件寿命不由 Grafana 官方保证」这个前提。
- **商业支持与开源并不冲突**：正文明确承诺 100% 开源策略，订阅卖的是响应时间、bug 修复优先级与培训，而不是功能阉割版。
- 一句话：3.0 是 Grafana 从「一个绘图前端」长成「一个可扩展平台」的那一版，真正的变化发生在插件边界上。
