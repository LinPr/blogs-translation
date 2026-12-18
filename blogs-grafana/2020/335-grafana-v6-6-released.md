# Grafana v6.6 发布

> 原文标题：Grafana v6.6 Released
> 原文链接：https://grafana.com/blog/grafana-v6-6-released/
> 发布日期：2020-01-28

---

## 核心要点

- 新增 `Stat` 面板，定位是替代 `Singlestat`，支持自动字号、按面板尺寸自动排版、阈值配色、Data links，以及按 series/row/column 横向或纵向重复。
- Gauge、Bar Gauge、Stat 三个面板的 min/max 现在可以留空，由 Grafana 按全部数据自动计算；所有面板支持自定义单位，写法有 `<unit>`、`prefix: <unit>`、`si:Ups` 三种。
- 时间选择器（time picker）大改：不用多点一次就能填绝对起止时间、输入框聚焦自动弹日历、单日历同时选起止、可以直接选最近的绝对时间区间。
- 破坏性变更：为对齐 Chrome 80，`cookie_samesite = none` 现在会真正渲染 `SameSite=None`，要保留旧行为（不写该属性）必须把它设为 `disabled`。
- CloudWatch 的 period 从默认 60s 改为按时间范围自动计算 `time range in seconds / 2000`，再向上取整到 `[60, 300, 900, 3600, 21600, 86400]`，降低撞上 Get Metric Data 单请求 100,800 点上限的风险。
- Enterprise 版新增白标（white labeling）配置项与 APT/YUM 仓库，`backendSrv` 移除了全部 AngularJS 依赖，直接调用它的第三方插件必须自行触发 `$digest`。

## 导读

这是 Grafana 6.6 稳定版的发布公告，回答的是「这一版值不值得升级、升级前要注意什么」。功能面主要是可视化：新的 `Stat` 面板正式接替 `Singlestat`，单位与 min/max 的配置负担被大幅削减，时间选择器换了设计。真正需要提前处理的是两处破坏性变更——`cookie_samesite` 语义变了，以及 `backendSrv` 去掉 AngularJS 依赖后插件里的 digest 不再自动触发。读完你能判断自己哪些面板会因为 Bar Gauge 的 `Unfilled` 默认值而变样，以及升级后哪些插件可能要改代码。

---

Grafana 6.6 稳定版包含了对 Alerting、CloudWatch、Explore、Loki、Graphite、Stackdriver 等方面的改进。

## 亮点

- [**Panels:**](#new-stat-panel) [新的 stat 面板](#new-stat-panel)
- [**Panels:**](#auto-min-max) [Bar Gauge/Gauge/Stat 自动 min/max](#auto-min-max)
- [**Panels:**](#news-panel) [News 面板](#news-panel)
- [**Panels:**](#custom-data-units) [自定义数据单位](#custom-data-units)
- [**Panels:**](#bar-gauge-unfilled-option) [Bar Gauge 的 Unfilled 选项](#bar-gauge-unfilled-option)
- [**TimePicker:**](#new-time-picker) [新设计与新功能](#new-time-picker)
- [**Alerting 增强**](#alerting-enhancements)
- [**Explore:**](#explore-logs-panel-log-message-line-wrapping-options) [日志消息支持折行选项](#explore-logs-panel-log-message-line-wrapping-options)
- [**Explore:**](#explore-logs-panel-column-with-unique-log-labels) [独立的日志标签列](#explore-logs-panel-column-with-unique-log-labels)
- [**Explore:**](#explore-context-tooltip) [上下文 tooltip](#explore-context-tooltip)
- **Explore:** Prometheus 查询支持指定 step
- **Graphite:** Graphite 数据源里新增 Metrictank dashboard
- **Loki:** 支持模板变量（template variable）查询
- **Postgres/MySQL/MSSQL:** 支持 region annotations
- [**Security:**](#cookie-management-modifications) [cookie samesite 属性新增 disabled 选项](#cookie-management-modifications)
- **TablePanel, GraphPanel:** CSV 导出排除隐藏列
- [**Enterprise:**](#enterprise-white-labeling) [白标](#enterprise-white-labeling)
- [**Enterprise:**](#enterprise-apt-and-yum-repositories) [APT 与 YUM 仓库](#enterprise-apt-and-yum-repositories)
- [**Stackdriver:**](#stackdriver-meta-labels) [Meta labels](#stackdriver-meta-labels)
- [**CloudWatch:**](#cloudwatch-calculate-period-based-on-time-range) [按时间范围计算 period](#cloudwatch-calculate-period-based-on-time-range)
- [**CloudWatch:**](#cloudwatch-display-partial-result-in-graph-when-max-data-points-per-call-limit-is-reached) [达到单次调用数据点上限时在图上显示部分结果](#cloudwatch-display-partial-result-in-graph-when-max-data-points-per-call-limit-is-reached)

## 新的 stat 面板

本次发布新增了一个名为 `Stat` 的面板。这个面板的设计目标是取代当前的 `Singlestat`，成为展示大号单一数字加 sparkline 的主要方式。这个面板当然建立在新的面板基础设施与选项设计之上。因此你可以使用新的阈值 UI 和 data links。它还支持与 Gauge、Bar Gauge 面板相同的重复（repeating）功能，也就是会针对查询结果里的每个 series 或每一行重复一份独立的可视化。

关键特性：

- 自动处理字号
- 根据面板尺寸自动处理布局
- 基于阈值的配色，自动适配浅色或深色主题
- 支持 Data links
- 可按每个 series、行或列，横向或纵向重复

## 自动 min/max

对于 Gauge、Bar Gauge 和 Stat 面板，你现在可以把 min 和 max 设置留空。这种情况下，Grafana 会基于全部数据来计算 min 和 max。

## News 面板

这个面板把 RSS 源展示为新闻条目，v6.6 的默认首页 dashboard 里就有它。把它加到你自定义的首页 dashboard，就能持续跟进 Grafana 的新闻；或者把你自己的 RSS 源换成默认源。

## 自定义数据单位

一个多年来呼声最高的功能终于来了。所有面板现在都支持自定义单位。在单位选择器里输入任意文本，选中 `Custom: <your unit>` 选项即可。默认情况下，这段文本会作为后缀单位使用。如果你想要自定义前缀，就输入 `prefix: <your unit>`，让自定义单位出现在数值之前。如果你想要一个自定义的 SI 单位（带自动 SI 后缀），指定 `si:Ups`。像 1000 这样的值会被渲染成 `1 kUps`。

你也可以在单位选择器里粘贴一个原生 emoji，并把它选为自定义单位。

> 💡 **译注**：自定义单位看起来只是显示层的小功能，但它解决的是一个长期存在的建模问题：业务指标（订单数、任务数、Ups）往往不在 Grafana 内置的物理单位体系里，以前只能靠 `Singlestat` 的 value mapping 或者干脆不写单位。`si:` 前缀尤其关键——它让自定义单位也能复用 SI 的 k/M/G 换算，而不是把 1000 原样显示出来。升级后如果发现某个面板的数值突然带了 `k` 后缀，大概率就是有人把单位写成了 `si:` 形式。

## Bar Gauge 的 Unfilled 选项

Bar Gauge 可视化新增了一个显示选项：`Unfilled`。这个选项默认开启，所以它会改变这个可视化在旧 dashboard 上的显示效果。如果你更喜欢原来的默认效果——不显示未填充区域、数值紧跟在后面——你需要去更新可视化的设置。

## 新的时间选择器

时间选择器经历了一次大的设计更新。关键变化：

- 不用额外点击就能快速访问绝对时间的 from 和 to 输入框。
- from 或 to 输入框获得焦点时，日历会自动出现。
- 一个日历视图就能同时选择并展示 from 和 to 的日期。
- 你现在可以选择最近的绝对时间区间。

## Alerting 增强

- 我们引入了一项新配置，用于强制两次评估之间的最小间隔，以降低后端负载。
- 邮件 notifier 现在可以选择给所有收件人只发一封邮件。
- OpsGenie、PagerDuty、Threema 和 Google Chat notifier 已更新，会发送更多信息。

## Cookie 管理变更

为了对齐 [Chrome 80 的一项变更](https://www.chromestatus.com/feature/5088147346030592)，Grafana 的 [`cookie_samesite`](https://grafana.com/docs/installation/configuration/?pg=grafana-v6-6-released&plcmt=in-text#cookie-samesite)[设置](https://grafana.com/docs/installation/configuration/?pg=grafana-v6-6-released&plcmt=in-text#cookie-samesite)引入了一项破坏性变更。当该设置为 `none` 时，Grafana 现在会正确地渲染带 `SameSite=None` 属性的 cookie。此前 `none` 的行为是：cookie 上完全省略 `SameSite` 属性。当 `cookie_samesite` 设为 `disabled` 时，Grafana 会沿用旧行为。

更多内容请阅读[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-6-released&plcmt=in-text#important-changes-regarding-samesite-cookie-attribute)。

> 💡 **译注**：这里容易踩的坑是「省略 `SameSite`」和「`SameSite=None`」在浏览器眼里并不等价。Chrome 80 起，未声明 `SameSite` 的 cookie 会被当作 `Lax` 处理，于是把 Grafana 嵌进 iframe（比如自建门户里的 dashboard）就会出现登录态丢失。Grafana 6.6 的修法是显式写出 `SameSite=None`，但浏览器同时要求这类 cookie 必须带 `Secure`，所以升级前要确认 Grafana 是以 HTTPS 暴露的，否则 cookie 会被直接丢弃。

## Explore/Logs 面板：日志消息折行选项

我们为日志引入了 wrap-lines 选项，因为有些用户觉得一条日志一行显示更高效。折行（wrapped）是默认设置；不折行的设置会导致横向滚动。

## Explore/Logs 面板：独立日志标签列

在收到社区反馈后，我们决定重新引入标签列。不过为了更好的可读性和实用性，我们把它改造成了一个 Unique labels 列，只包含非公共（non-common）标签。所有公共标签展示在上方。

## Explore：上下文 tooltip

从图上一大堆线条里隔离出某个 series，对下钻（drill-down）很重要。这就是我们在 Explore 里实现上下文 tooltip 的原因——它让你能从中复制数据和标签，用来进一步精炼查询。

## Enterprise：白标

本次发布为 grafana.ini 文件新增了白标选项（也可以通过环境变量设置）。

```
[white_labeling]
# Set to complete url to override login logo
login_logo = https://my.logo.url/images/logo.png

# Set to complete css background expression to override login background
login_background = url(http://www.bhmpics.com/wallpapers/starfield-1920x1080.jpg)

# Set to complete url to override menu logo
menu_logo = https://my.logo.url/images/logo_icon.png

# Set to complete url to override fav icon (icon shown in browser tab)
fav_icon = https://my.logo.url/images/logo_icon_32px.png

# Set to complete url to override apple/ios icon
apple_touch_icon = https://my.logo.url/images/logo_icon_32px.png

# Below is an example for how to replace the default footer & help links with 2 custom links
footer_links = support guides
footer_links_support_text = Support
footer_links_support_url = http://your.support.site
footer_links_guides_text = Guides
footer_links_guides_url = http://your.guides.site
```

你可以定制登录页、侧边菜单栏和页脚链接。

## Enterprise 的 APT 与 YUM 仓库

现在你可以从 APT 和 YUM 仓库安装企业版。下表给出各 Grafana 版本对应的 APT 仓库（操作说明见[安装文档](https://grafana.com/docs/grafana/latest/installation/debian/?pg=grafana-v6-6-released&plcmt=in-text#install-from-apt-repository)）：

|  |  |  |
| --- | --- | --- |
| Grafana Version | Package | Repository |
| Grafana OSS | grafana | `https://packages.grafana.com/oss/deb stable main` |
| Grafana OSS (Beta) | grafana | `https://packages.grafana.com/oss/deb beta main` |
| Grafana Enterprise | grafana-enterprise | `https://packages.grafana.com/enterprise/deb stable main` |
| Grafana Enterprise (Beta) | grafana-enterprise | `https://packages.grafana.com/enterprise/deb beta main` |

下表给出各 Grafana 版本对应的 YUM 仓库（操作说明见[安装文档](https://grafana.com/docs/grafana/latest/installation/rpm/?pg=grafana-v6-6-released&plcmt=in-text#install-from-yum-repository)）：

|  |  |  |
| --- | --- | --- |
| Grafana Version | Package | Repository |
| Grafana OSS | grafana | `https://packages.grafana.com/oss/rpm` |
| Grafana OSS (Beta) | grafana | `https://packages.grafana.com/oss/rpm-beta` |
| Grafana Enterprise | grafana-enterprise | `https://packages.grafana.com/enterprise/rpm` |
| Grafana Enterprise (Beta) | grafana-enterprise | `https://packages.grafana.com/enterprise/rpm-beta` |

我们建议所有用户都安装 Grafana 企业版（Grafana Enterprise Edition），它可以通过 Grafana Enterprise [订阅](https://grafana.com/products/enterprise/?utm_source=grafana-install-page&pg=grafana-v6-6-released&plcmt=in-text)无缝升级。

## Stackdriver：Meta labels

从现在开始，可以在 group by、过滤器和 alias 字段里使用元数据标签（meta data label）。遗憾的是没有 API 能取回所有标签，不过 group by 字段的下拉框自带一份预定义的常见系统标签列表。用户标签无法预定义，但可以在 group by 字段里手动输入。如果一个元数据标签、用户标签或系统标签被包含在 group by 段里，就可以基于它创建过滤器，也可以在 alias 字段里展开它的值。

## CloudWatch：按时间范围计算 period

在 Grafana 6.5 里，period 字段留空会默认成 60 秒。当用户发出时间跨度很大的查询时，很可能撞上 Get Metric Data（GMD）API 单请求 100,800 个数据点的上限。在 Grafana 6.6 里，period 字段留空时会根据时间范围自动计算。使用的公式是 `time range in seconds / 2000`，然后向上吸附到预定义 period 数组 `[60, 300, 900, 3600, 21600, 86400]` 中的下一个更大值。这会降低面板收到 `Too many datapoints requested` 错误的风险。

## CloudWatch：达到单次调用数据点上限时在图上显示部分结果

如果一次 GMD 调用里所有查询都是 metric stat（没有使用 math expression），Grafana 会分页（paginate）响应，直到收到全部数据点。但使用 math expression 时不支持分页，因此这种情况下无法拿到超过 100,800 个数据点。以前达到这个上限时，我们只显示一条错误消息。在 Grafana 6.6 里，我们还会把已收到的这 100,800 个数据点画到图上。

## 升级

见[升级说明](https://grafana.com/docs/installation/upgrading/?pg=grafana-v6-6-released&plcmt=in-text#upgrading-to-v6-6)。

## 变更日志

完整的新功能、改动和 bug 修复列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 关于 backendSrv 即将到来的变更（致插件作者）

在从 AngularJS 迁移到 React 的过程中，我们移除了核心数据获取服务 `backendSrv` 里的所有 AngularJS 依赖。这项改动已经进入 master，并将在下一个 Grafana `major` 版本中引入。

移除 `backendSrv` 里的 AngularJS 依赖有一个不幸的副作用：通过 `backendSrv` 发出的任何请求都不再触发 AngularJS digest。正因如此，直接使用 `backendSrv` 的外部插件可能会在 UI 上遇到奇怪的行为。

作为插件作者，要解决这个问题，你需要在直接调用 `backendSrv` 之后手动触发 digest。

示例：

```
backendSrv.get(‘http://your.url/api’).then(result => {
    this.result = result;
    this.$scope.$digest();
});
```

## 下载

前往[下载页](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=v66&pg=grafana-v6-6-released&plcmt=in-text)获取下载链接与说明。

## 致谢

非常感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **升级前先排两件事**：`cookie_samesite = none` 的语义变化（需要 HTTPS，否则 cookie 被丢弃）、以及 Bar Gauge 的 `Unfilled` 默认开启会让旧面板显示效果改变；两者都不报错，只是「看起来不一样」或「登录态没了」。
- **`Stat` 是 `Singlestat` 的正式继任者**：它站在新面板基础设施上，所以阈值 UI、data links、重复功能都能用；`Singlestat` 在这之后进入维护状态，新面板不建议再基于它做。
- **自定义单位要认准三种写法**：裸文本是后缀、`prefix:` 是前缀、`si:` 才会自动换算 k/M/G；写错前缀只会让单位原样贴在数值旁边，很容易被当成显示 bug 排查半天。
- **CloudWatch 的 period 自动计算是防错而非常规配置**：`time range in seconds / 2000` 向上吸附，代价是短区间查询的精度会变粗；对精度敏感的面板仍应显式写 period。
- **插件作者要留意 `backendSrv`**：从下一个 major 版本起，直接调用它不再自动触发 digest，必须自己 `$scope.$digest()`，否则数据到了但 UI 不刷新。
- 一句话：6.6 是可视化体验的一次集中升级，代价是两处静默的破坏性变更。
