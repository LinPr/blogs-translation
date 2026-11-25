# Grafana 4.0 Beta 发布

> 原文标题：Grafana 4.0 Beta Release
> 原文链接：https://grafana.com/blog/grafana-4-0-beta-release/
> 发布日期：2016-11-10

---

## 核心要点

- **告警（Alerting）是 4.0 的核心新功能**，它把 Grafana 从可视化工具变成真正可承载关键业务的监控工具；这个功能做了一年多、反复重写，只为把地基打牢。
- 告警规则由 **grafana-server 后端周期性求值**，因此并非所有数据源插件都被支持：首发支持 Graphite、Prometheus、InfluxDB、OpenTSDB，Elasticsearch 赶不上 4.0。
- 规则由名称、求值频率和一组「必须同时满足」的条件组成；当时唯一的条件类型是 `Query`，它引用 Metrics 标签页里已有的查询字母，经聚合函数算出单值再做阈值判断。
- 通知支持 `Slack`、`PagerDuty`、`Email`、`Webhook`；若在 `grafana.ini` 里配了外部图片存储（s3 / webdav），通知里可以带上图表截图和指标值。
- 新增 **ad-hoc filter 变量**：可以在运行时动态给某个数据源的所有查询叠加 key/value 过滤，key 和 value 都带自动补全。
- **无破坏性变更**（no breaking changes），旧 dashboard 照常可用，`grafana-server` 重启时自动升级数据库 schema，但升级前建议先备份数据库。

## 导读

这篇是 Grafana 4.0 Beta 的发布公告，回答的是「4.0 到底带来了什么」。答案可以压成一句话：Grafana 开始自己判断「数据不正常」了。在此之前它只负责把查询结果画出来，阈值永远要靠看图和另外一套告警系统；4.0 把规则、求值、状态流转、通知全都收进了 grafana-server，图上的阈值线可以直接拖。代价是这套告警跑在后端，数据源支持面收窄到四个，Elasticsearch 用户要再等等。除了告警，这一版还有一批 UX 改动值得单独看：TV mode 与 kiosk mode 把仪表盘变成适合挂在墙上的东西，键盘快捷键把操作从鼠标里解放出来，ad-hoc filter 变量则让 dashboard 第一次支持「随手加过滤条件」的探索式查询。读完你能判断这一版该不该升、哪些功能在自己的场景里真的会用上。

---

Grafana v4.0 Beta 现已[开放下载](/grafana/download?pg=grafana-4-0-beta-release&plcmt=in-text)。和往常一样，这个版本包含大量小的新功能、修复和 UX 改进。但在这些常规内容之上，还有一个核心新功能：**告警（Alerting）**！下面是 Grafana v4 新增内容的详细说明。

## 告警

对 Grafana 来说，告警是一个真正革命性的功能。它把 Grafana 从一个可视化工具，变成了真正可承载关键业务的监控工具。告警规则可以直接用你现有的 graph panel 来配置，阈值高低只要把图右侧的手柄拖到对应位置就能设定。规则会由 grafana-server 持续求值，条件满足时就会发出通知。

这个功能做了一年多，经历了大量迭代和重写，只为确保基础足够扎实。能最终发布它，我们非常自豪！由于告警的执行是在后端处理的，所以并非所有数据源插件都被支持。目前支持 Graphite、Prometheus、InfluxDB 和 OpenTSDB；Elasticsearch 正在做，但赶不上 v4 发布。

> 💡 **译注**：为什么「后端执行」会直接决定数据源支持面？因为 Grafana 的绝大多数查询是浏览器发起的——前端拿到 dashboard JSON 后，自己拼查询、自己调数据源 HTTP 接口、自己渲染。告警不能这么干：没有人开着浏览器，也没有人按刷新。规则必须由 grafana-server 独立完成「构造查询 → 发请求 → 解析响应 → 算聚合值」这一整条链路，而这条链路在 2016 年是每个数据源插件各写一遍的。所以「支持告警」实质上等于「这个插件已经实现了服务端查询路径」，Elasticsearch 被推迟的原因也在这里——它的查询体是嵌套 JSON，服务端要重建一遍比 Prometheus 那种拼 URL 的查询麻烦得多。

### 规则

规则配置里可以指定名称、规则的求值频率，以及一组条件——这些条件必须全部为真，告警才会触发。

目前唯一存在的条件类型是 `Query` 条件，你可以指定查询字母、时间范围和聚合函数。这里的字母指的是你在 **Metrics** 标签页里已经添加的某条查询。查询结果再套上聚合函数，得到一个单值，这个值随后用于阈值判断。

我们计划在未来加入其他条件类型，比如 `Other Alert`——让你可以在条件里引用另一个告警的状态，以及 `Time Of Day`。

### 通知

如果规则触发和状态变化时无法发出通知，告警就没什么用了。你可以配置不同类型的通知。目前提供 `Slack`、`PagerDuty`、`Email` 和 `Webhook`，还有更多类型正在路上，会在 beta 期间加上。通知随后可以被加到告警规则上。如果你在 `grafana.ini` 配置文件里配置了外部图片存储（有 s3 和 webdav 两个选项），你就能得到信息量很足的通知——图表截图和指标值都会包含在通知里。

### Annotation

告警状态变化会被记录到一个内置于 Grafana 的新 annotation 存储里。这个存储目前只支持把 annotation 存在 Grafana 自己的内部数据库（mysql、postgres 或 sqlite）中。Grafana 的 annotation 存储目前只用于告警状态变化，但我们希望在未来版本里加上让用户直接在 Grafana 内部以 annotation 形式给图加注释的能力。

### Alert List 面板

这个新面板可以展示告警规则，或者告警规则状态变化的历史。你可以按自己关心的状态过滤。对于总览型 dashboard 来说，这个面板非常有用。

> 💡 **译注**：把「规则求值」「状态存储」「通知」拆成三块，是这套设计里最关键的一步。注解存储只落在 Grafana 自己的库里，意味着告警的历史与指标数据是**两套存储**：指标可能在 Prometheus 里只保留 15 天，而「这条告警在 11 月 10 日 03:12 从 alerting 变成 ok」这条记录会一直躺在 Grafana 的 sqlite 里。好处是排查「当时到底报了什么」时不受指标保留期限制；代价是这套 annotation 无法跨 Grafana 实例共享，也不会跟着指标一起被清理。后来的多副本部署之所以要先解决状态外置，源头就在这类「Grafana 自己存一份」的设计上。

## Ad-hoc filter 变量

这是一种全新且很不一样的模板变量。它让你可以在运行时即时创建新的 key/value 过滤条件，key 和 value 都支持自动补全。过滤条件会自动应用到使用该数据源的所有查询上。这个功能让探索式 dashboard 有了更多可能。右侧的 gif 动画里是一块用于 Elasticsearch 日志数据的 dashboard：它用一个 query 变量让你快速切换数据的分组方式，再用一个 interval 变量控制时间桶的粒度。缺的是什么呢——缺的是一种能把过滤条件动态加到日志查询上的办法。有了 `Ad-Hoc Filters` 变量，你就可以给任意日志属性动态添加过滤条件了！

> 💡 **译注**：ad-hoc filter 与普通模板变量的区别在于「作用范围」而非「形态」。普通变量是 dashboard 级的：它在顶部下拉框里选一个值，然后由每条查询自己用 `$var` 去引用，改了变量等于改了所有引用它的查询文本。ad-hoc filter 反过来——它不进入查询文本，而是由 Grafana 在发请求时把过滤条件**注入到该数据源的所有查询**里，所以它天然是「全局生效」的，也不需要为每条查询改写法。这个设计对 Elasticsearch 这类支持任意字段过滤的数据源特别合适：日志字段动辄几十个，不可能为每个字段预先定义一个模板变量，而 ad-hoc filter 让用户在图上点几下就能按 `host=web-03`、`level=error` 收窄范围。它的边界也很清楚——只对实现了「过滤条件注入」的数据源插件有效，换个数据源可能就看不到这个变量选项。

## UX 改进

我们总是希望在每个版本里带来一些 UX/UI 的打磨和优化。

### TV mode 与 Kiosk mode

Grafana 经常被用在挂在墙上的电视上，所以我们觉得做一个干净的 TV mode 会很有用。在 TV mode 下，顶部导航栏、row 和面板的控制项都会淡出到透明。

这个效果在用户一分钟无操作后自动触发，但也可以用 `d v` 快捷键序列手动切换。任何鼠标移动或键盘操作都会恢复导航栏和控制项。

另一个功能是 kiosk mode。它可以用 `d k` 快捷键启用，也可以在加载 dashboard 时给 URL 加上 `&kiosk`。在 kiosk mode 下，导航栏会被完全隐藏/移除。

### 新的 row 菜单与添加面板体验

我们花了很多时间改进 dashboard 的搭建体验，试图让它既更高效、对新手也更容易。在尝试了多次「不错但不够好」的 `build mode` 方案之后，我们最终决定先把绿色 row 菜单改好，把 `build mode` 留到未来的版本继续做。

新的 row 菜单会在你把鼠标移到 row 边缘时自动滑出。你不再需要先悬停到那个小小的绿色图标上、再点击它才能展开 row 菜单。

拖放行为也有一些小改进。现在当你把面板从一个 row 拖到另一个 row 时，面板会被插入，Grafana 会自动为它腾出空间。当你在同一个 row 内拖动面板时，就只是重新排序。

如果你看右侧的动画，可以看到你可以拖放一个新面板。这不是必须的——你也可以直接点击面板类型，它会自动插入到 row 的末尾。拖动新面板的好处是，你可以把新面板插到任意位置，而不只是 row 的末尾。

我们计划未来用更丰富的网格与布局系统进一步改进 dashboard 搭建。

### 键盘快捷键

Grafana v4 引入了若干很强大的键盘快捷键。现在你可以把鼠标悬停在面板上来让它获得焦点。面板获得焦点后，你可以直接按 `e` 切换面板编辑模式，或按 `v` 切换全屏模式。`p r` 移除面板，`p s` 打开分享弹窗。

一些好用的导航快捷键：

- `g h` 跳转到首页 dashboard
- `s s` 打开搜索，并预选 starred
- `s t` 在 tags 列表视图中打开搜索

### 升级与破坏性变更

没有破坏性变更。旧的 dashboard 和功能应该照常工作。grafana-server 会在重启时自动升级它的数据库 schema。建议在更新前先备份 Grafana 的数据库。

如果你在使用插件，请务必更新它们，因为有些插件在 v4 上可能无法完美工作。

你可以用 grafana-cli 更新插件：

```
grafana-cli plugins update-all
```

### Changelog

完整的 new features、changes 和 bug fixes 列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

### 下载

前往 [v4 下载页面](/grafana/download?pg=grafana-4-0-beta-release&plcmt=in-text) 获取下载链接与说明。

非常感谢所有帮助提交 bug 报告、功能请求和 pull request 的 Grafana 用户与开发者！

### GrafanaCon

今年的 [GrafanaCon](https://grafanacon.org) 上，我会讲 v4.0 的全部新东西。早鸟票已经售罄，但仍有票可买！

下次见，继续画图！—— Torkel Ödegaard

---

{{< figure src="/images/posts/grafana/030-grafana-4-0-beta-release/01-alerting-loop.svg" caption="4.0 告警的执行闭环：grafana-server 按间隔求值面板上的规则，条件满足则改变状态、写入 annotation，并经由配置好的通知渠道发出消息。" >}}

告警闭环的关键在于「求值发生在服务端」：

{{< figure src="/images/posts/grafana/030-grafana-4-0-beta-release/02-adhoc-filter.svg" caption="ad-hoc filter 与普通模板变量的区别：普通变量进入查询文本，ad-hoc filter 由 Grafana 在发请求前注入到该数据源的所有查询里。" >}}

## 总结

- **4.0 的分界线是「Grafana 开始自己判断异常」**：规则、求值、状态、通知四件事从外部系统收进 grafana-server，阈值线也能直接在图上拖，这让 Grafana 第一次具备了不依赖 Alertmanager 就能告警的能力。
- **告警的能力面被数据源卡住**：只支持 Graphite、Prometheus、InfluxDB、OpenTSDB，因为只有它们实现了服务端查询路径；Elasticsearch 用户升级前要清楚自己拿不到这个功能。
- **条件类型当时只有 `Query`**：没有 `Other Alert`、没有 `Time Of Day`，复杂逻辑（比如「A 且 B 才告警」「只在夜间告警」）要么自己想办法绕，要么等后续版本。
- **annotation 存在 Grafana 自己的库里**：好处是告警历史不受指标保留期限制，代价是不能跨实例共享、也不会随指标一起清理，多副本部署前要先想清楚。
- **升级本身是低风险的**：官方明确无破坏性变更、schema 自动迁移，但「先备份数据库」和「用 `grafana-cli plugins update-all` 更新插件」这两步不要省。
- 一句话：4.0 把 Grafana 从「看图的地方」变成了「会叫你起床的地方」，而这份能力的边界，写在支持的数据源名单里。
