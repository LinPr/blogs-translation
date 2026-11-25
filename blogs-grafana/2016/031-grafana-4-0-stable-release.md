# Grafana 4.0 稳定版发布

> 原文标题：Grafana 4.0 Stable Release
> 原文链接：https://grafana.com/blog/grafana-4-0-stable-release/
> 发布日期：2016-12-13

---

## 核心要点

- Grafana v4.0（稳定版 v4.0.2）发布，唯一的重量级新功能是 **Alerting**：它把 Grafana 从可视化工具变成可用于关键业务的监控工具。
- 告警规则由 grafana-server 在后端按固定频率评估，因此只支持能在服务端查询的数据源：Graphite、Prometheus、InfluxDB、OpenTSDB，Elasticsearch 赶不上 v4。
- 一条规则 = 名称 + 评估频率 + 一组必须全部成立的条件；当前只有 `Query` 条件（查询字母 + 时间范围 + 聚合函数），结果压成单值后做阈值检查。
- 通知渠道内置 `Slack`、`PagerDuty`、`Email`、`Webhook`；在 grafana.ini 里配好 s3 或 webdav 外部图片存储，通知里可以带图表截图与指标值。
- 告警状态变化写入内建的 annotation store，但只支持 MySQL / Postgres / SQLite 三种 Grafana 自有数据库。
- 新增 **Ad-hoc filter** 变量类型：运行时按 key/value 动态加过滤条件，自动作用于该数据源的所有查询；另有 TV/Kiosk 模式、row 菜单滑出、面板拖拽插入与一批键盘快捷键，且无 breaking change。

## 导读

这篇是 Grafana 4.0 稳定版的发布公告，回答的是「4.0 到底新在哪、升级有没有风险」。结论是这一版只讲一件事：告警。为了让告警跑起来，Grafana 第一次真正需要后端自己去查数据源、算阈值、发通知，于是数据源支持范围被后端能力反向裁剪成四个，状态变化需要有地方落盘，通知需要有地方取图表截图。读完你能看清告警规则的构成（名称 + 频率 + 条件）、触发之后数据流向哪里、为什么 Elasticsearch 当时用不了，也能判断这次升级的实际成本——官方称没有 breaking change，但插件需要先更新。

---

Grafana v4.0.2 已稳定，现在可以[下载](/get?pg=grafana-4-0-stable-release&plcmt=in-text)。经过了大约 4 周的 beta 修复与测试，我们很自豪地宣布 Grafana v4.0 稳定版正式发布，已经可以上生产环境。这个版本包含大量小新功能、修复与 UX 改进。但在这些常规更新之上，还有一个核心新功能：**告警（Alerting）**！下面详细介绍 Grafana v4 带来了哪些新东西。

## 告警（Alerting）

对 Grafana 来说，告警是一个真正具有革命性的功能。它把 Grafana 从一个可视化工具，变成一个真正可用于关键业务的监控工具。告警规则配起来非常容易：直接复用你已有的 graph 面板，阈值只需把图表右侧的手柄拖到想要的位置就能设定。规则会被 grafana-server 持续评估，条件满足时就发出通知。

这个功能做了一年多，中间经历过许多次迭代与重写，只为了让地基足够稳固。能最终发布出来，我们非常自豪！由于告警的执行在后端完成，并非所有数据源插件都被支持。目前支持 Graphite、Prometheus、InfluxDB 和 OpenTSDB。Elasticsearch 正在做，但赶不上 v4 发布。

{{< figure src="/images/posts/grafana/031-grafana-4-0-stable-release/01-alert-eval-loop.svg" caption="4.0 的告警评估回路：grafana-server 按规则频率在后端拉数据、压成单值、比阈值；状态变化写入 annotation store，并按渠道发出通知，通知里的图表图片取自外部图片存储。" >}}

> 💡 **译注**：为什么告警一上来就把数据源砍到四个？因为 4.0 的告警不是浏览器里的 JS，而是 grafana-server 里的一个后端调度器：它得自己按时去拉数据、自己算阈值。这就要求数据源插件具备**后端查询**能力。当时 Graphite、Prometheus、InfluxDB、OpenTSDB 的插件已经把查询逻辑搬进了 Go 后端，而 Elasticsearch 插件还停留在「浏览器直连」的形态——服务端拿不到查询结果，告警就无从评估。这也是之后几年 Grafana 一直推 backend plugin 的根本原因：告警、记录规则这类服务端能力，天生要求数据源能在服务端被查询。

### 规则（Rules）

规则配置允许你指定一个名称、这条规则多久评估一次，以及一组必须全部为真、告警才会触发的条件。

目前存在的条件类型只有一种：`Query` 条件。它允许你指定一个查询字母、时间范围和聚合函数。字母指的是你已经在 **Metrics** 标签页里添加过的某个查询。查询结果经聚合函数处理后会得到一个单值，这个值随即用于阈值检查。

我们计划在未来加入其他条件类型，比如 `Other Alert`——你可以把另一个告警的状态纳入自己的条件，以及 `Time Of Day`（按时间段判断）。

### 通知（Notifications）

如果规则触发、状态发生变化时没有办法发出通知，告警就没多大用处。你可以配置不同类型的通知。目前提供 `Slack`、`PagerDuty`、`Email` 和 `Webhook`，还有更多正在做，会在 beta 期间陆续加上。通知随后可以挂到你的告警规则上。如果你在 grafana.ini 配置文件里配置了外部图片存储（有 s3 和 webdav 两种选项），就能得到内容非常丰富的通知：图表截图和指标值都会一并包含在通知里。

### Annotation

告警状态的变化会被记录到一个内建于 Grafana 的新 annotation store 中。这个 store 目前只支持把 annotation 存在 Grafana 自己的内部数据库里（mysql、postgres 或 sqlite）。Grafana 的 annotation 存储目前只用于告警状态变化，但我们希望在未来版本里让用户直接在 Grafana 界面内以 annotation 的形式给图表加注释。

> 💡 **译注**：为什么 annotation 只能落在 Grafana 自己的库里？因为状态变化是一条需要被「按时间查询」的记录（什么时候从 ok 变成 firing），而 4.0 并没有为此引入新的存储后端，直接复用了 Grafana 已有的那套 DB 连接。代价是：告警历史不在你的 TSDB 里，也不在 dashboard JSON 里，它是 Grafana 实例的私有状态——迁移、备份、清理 Grafana 时，这块数据必须跟着一起搬，否则告警面板上的历史会凭空消失。

### Alert List 面板

这个新面板可以展示告警规则，或者告警规则状态变化的历史。你可以按自己关心的状态做过滤。对于总览型（overview）的 dashboard 来说，这是个非常有用的面板。

## Ad-hoc filter 变量

这是一种全新、且和以往很不一样的模板变量。它让你能在运行时即时创建新的 key/value 过滤器，key 和 value 都带自动补全。过滤条件会自动应用到所有使用该数据源的查询上。这个功能打开了更具探索性的 dashboard 的可能。右侧的 gif 动画里是一个用于 Elasticsearch 日志数据的 dashboard。它用一个 query 变量来快速切换数据的分组方式，又用一个 interval 变量控制时间桶的粒度。缺的那一块，是动态给日志查询加过滤条件的手段。有了 `Ad-Hoc Filters` 变量，你可以给任何日志属性动态加过滤器！

{{< figure src="/images/posts/grafana/031-grafana-4-0-stable-release/02-adhoc-filter.svg" caption="Ad-hoc filter 的作用范围：运行时输入的 key/value 不会改 dashboard 定义，而是被附加到该数据源上每一条查询里，所以一个过滤器能同时影响多个面板。" >}}

> 💡 **译注**：在 ad-hoc filter 之前，模板变量都是「预先枚举好的选项」——query 变量从数据源里拉一批值，custom 变量由作者手写列表，interval 变量给几个固定粒度。也就是说，dashboard 作者必须先猜到读者会按哪些维度切分，再把下拉框摆上去。ad-hoc filter 把顺序倒了过来：不预置维度，探索时现场敲 key/value，条件自动追加到该数据源的每条查询。它之所以重要，是因为排障的真实路径往往是「先看到错误率飙了，才想起来要按 `host` 或 `level` 再切一刀」，而这一刀在写 dashboard 的时候根本预料不到。

## UX 改进

我们总是尽量在每个版本里带上一些 UX/UI 的细化和打磨。

### TV 模式与 Kiosk 模式

```
  Grafana 太常被挂在墙上的电视里用了，所以我们觉得一个干净的 TV 模式会很有必要。
  在 TV 模式下，顶部导航栏、row 控制与面板控制都会淡出为透明。

  这在用户一分钟无操作后自动发生，也可以用 d v 快捷键手动切换。
  任何鼠标移动或键盘操作都会把导航栏和控制项恢复回来。

  另一个功能是 kiosk 模式。可以用 d k 快捷键启用，
  或者在加载 dashboard 时给 URL 加上 &kiosk。
  在 kiosk 模式下，导航栏会被完全隐藏/移出视野。
```

### 新的 row 菜单与添加面板体验

我们花了很多时间改进 dashboard 的搭建体验，想让它既更高效、对新手也更友好。在尝试了许多「不错但不够好」的 `build mode` 方案之后，我们最终决定：先把绿色的 row 菜单改好，`build mode` 留到未来版本继续做。

新的 row 菜单会在鼠标移到 row 边缘时自动滑出。你不再需要先悬停到那个小绿图标上、再点击它才能展开 row 菜单。

拖放行为也有一些小的改进。现在把一个面板从一行拖到另一行时，面板会被插入，Grafana 会自动为它腾出空间。在一行内拖动面板时，只是重新排序。

看右侧的动画可以看到，你可以拖放一个新面板。这并非必须——你也可以只点击面板类型，它会被自动插入到 row 的末尾。拖动新面板的好处是，你可以把新面板插到任意位置，而不只是 row 的末尾。

我们计划未来用更丰富的网格与布局系统进一步改进 dashboard 的搭建。

### 键盘快捷键

Grafana v4 引入了一批非常强大的键盘快捷键。你现在可以用鼠标悬停来聚焦一个面板。面板处于聚焦状态时，直接按 `e` 切换面板编辑模式，按 `v` 切换全屏模式。`p r` 移除面板，`p s` 打开分享弹窗。

一些好用的导航快捷键：

- `g h` 跳到 home dashboard
- `s s` 打开搜索，并预选 starred
- `s t` 以标签列表视图打开搜索

### 升级与破坏性变更

没有破坏性变更。旧 dashboard 和旧功能的行为应当保持不变。grafana-server 重启时会自动升级自己的数据库 schema。更新之前，建议先备份 Grafana 的数据库。

如果你在用插件，请务必更新插件，因为有些插件在 v4 上可能无法完美工作。

可以用 grafana-cli 更新插件：

```
grafana-cli plugins update-all
```

### Changelog

完整的新功能、变更与 bug 修复列表，见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 文件。

### 下载

前往 [v4 下载页](/grafana/download?pg=grafana-4-0-stable-release&plcmt=in-text) 获取下载链接与安装说明。

非常感谢所有帮忙提 bug 报告、功能请求和 pull request 的 Grafana 用户与开发者！

下次见，继续画图！Torkel Ödegaard

---

## 总结

- **4.0 的实质增量是「Grafana 开始自己算」**：在此之前 Grafana 只是把查询代理给数据源再画出来；告警要求服务端定时拉数、聚合成单值、比阈值，这是 Grafana 从「展示层」变成「判定层」的分水岭。
- **数据源支持范围由后端能力决定，不是产品取舍**：Graphite / Prometheus / InfluxDB / OpenTSDB 有后端查询实现，所以能告警；Elasticsearch 当时还是前端直连插件，因此 v4 缺席——如果你依赖 Elasticsearch 做告警，别指望 4.0。
- **告警状态是 Grafana 实例的私有数据**：annotation store 只落在 MySQL / Postgres / SQLite 里，迁移实例时要连库一起搬，别以为历史在 TSDB 里。
- **通知的信息量取决于外部图片存储**：不配 s3 / webdav，通知就只有文本；配了才有图表截图与指标值，这决定了值班的人能不能在手机上直接判断。
- **升级门槛低但不为零**：官方确认无 breaking change、重启自动迁移 DB schema，仍需先备份数据库，并用 `grafana-cli plugins update-all` 把插件升到兼容 v4 的版本。
- 一句话：4.0 = 可视化工具 + 一个跑在后端的告警引擎，前者还是原来那个 Grafana，后者改变了它的定位。
