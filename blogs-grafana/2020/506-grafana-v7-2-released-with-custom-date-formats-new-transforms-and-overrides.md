# Grafana v7.2 发布：自定义日期格式、新的变换与字段覆盖

> 原文标题：Grafana v7.2 released with custom date formats, new transforms and overrides
> 原文链接：https://grafana.com/blog/grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides/
> 发布日期：2020-09-24

---

## 核心要点

- 新增全局 `[date_formats]` 配置段，可自定义 `full_date` 与秒/分/时/日/月/年七档时间格式，作用于时间选择器与图表坐标轴；组织级与用户级设置尚未提供。
- Field options 与 Override 标签页正式摘掉 beta 标记，同时补上表格列的值过滤器和正则匹配的 override 规则。
- 新增 `Group By` 变换（多字段分组 + 任意聚合），`Labels to fields` 可指定某个 label 作为值字段名，变换支持拖拽调整顺序。
- Prometheus 数据源新增 `$__rate_interval`：比 `$__interval` 大一个 scrape interval，且不小于 4 倍 scrape interval（默认 15s，即下限 60s）。
- 查询改为拖拽排序、Explore 里也能打开 query inspector；Loki 解析字段可切换显示；告警通知渠道的敏感配置（API token、密码）改为加密入库，升级需按 upgrade notes 迁移。
- 企业版补三件事：报告与「导出为 PDF」支持 grid 布局、报告可独立于源 dashboard 设置时间范围、组织级报告设置（如品牌）。

## 导读

这是 Grafana 7.2 的发布说明，回答的是「承接 7.0 的大改之后，这一版补上了什么」。7.0 引入的 field options 在这一版正式 GA，并顺手补上两块此前缺失的能力：给表格列加值过滤器、让 override 规则用正则批量挑字段。日期格式终于可以全局定制，不必再忍受 `MM/DD`。对 Prometheus 用户来说最实用的一条是 `$__rate_interval`，它把 `rate()` 窗口太短导致曲线断点这个老问题做进了变量层。读完你能判断这次升级对自己有没有实际收益、升级前要注意哪一步迁移，以及哪些能力只在 Enterprise 里。

---

7.2 稳定版构建在 Grafana 7.0 的重大进展之上。

[获取 7.2](https://grafana.com/get/?utm_source=blog&utm_campaign=v72)

想上手 Grafana？[看这场 webinar](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt)，里面有界面演示和环境搭建。

## 亮点

- **新增日期格式化选项**
- **Field options 走出 beta**
  - 新增表格列过滤器
  - 新的字段覆盖选择方式
- **新的变换与增强**
- **拖拽调整查询顺序**
- **在 Explore 中检查查询**
- **Prometheus 的 `$__rate_interval`**
- **切换 Loki 解析字段的显示**
- **告警渠道的敏感配置现已加密**
- **Grafana Enterprise 功能**
  - 报告 grid 布局
  - 报告时间范围
  - 组织级报告设置

## 新增日期格式化选项

现在你可以自定义 Grafana 里日期的格式。自定义日期格式会作用于时间范围选择器、图表以及其他面板可视化。

下面的截图展示了自定义的完整日期格式，带 12 小时制与 am/pm 后缀。图表同样显示 12 小时制，并且月和日的格式是自定义的，而不是 Grafana 默认的 `MM/DD`。

（原文配图：自定义 `full_date` 与图表坐标轴日期格式的效果对比。）

日期格式通过调整 Grafana 配置文件里的[服务端全局设置](https://grafana.com/docs/grafana/v7.2/administration/configuration?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#date_formats)来设定。我们希望将来能加上组织级和用户级设置。

```
[date_formats]
full_date = MMM Do, YYYY @ hh:mm:ss a
interval_second = hh:mm:ss a
interval_minute = hh:mm a
interval_hour = MMM DD hh:mm a
interval_day = MMM DD
interval_month = YYYY-MM
interval_year = YYYY
```

另外还有实验性支持：根据浏览器所在位置与语言，动态调整每个用户当前的日期格式。该功能默认关闭。

[Configuration](https://grafana.com/docs/grafana/v7.2/administration/configuration?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#date_formats) 主题已随这次改动更新。

> 💡 **译注**：七档 `interval_*` 不是让你手动指定「用哪个」，而是 Grafana 根据当前时间范围跨度自动挑档位的**模板**——看 5 分钟窗口时用 `interval_second`，看一年时用 `interval_year`。所以只改 `full_date` 而不动 `interval_*`，会出现悬停提示是新格式、坐标轴还是旧格式的割裂感。也正是因为它是实例级配置（写在 `grafana.ini` / 环境变量里），多租户场景下没法让不同团队用不同格式——这是官方把 org-level、user-level 列进 roadmap 的直接原因。

## Field options 走出 beta

经过大量测试与用户反馈，我们去掉了 Field 与 Override 标签页里配置选项的 beta 标记。本次发布还包含以下功能增强。

### 新增表格列过滤器

现在你可以对任意表格列动态施加值过滤器。这个选项既可以对所有列启用，也可以通过 override 规则只对某一列启用。

（原文配图：表格列的过滤设置。）

### 新的字段覆盖选择方式

现在你可以添加使用正则匹配器的 override 规则，来选择要把规则应用到哪些字段。

[Field options](https://grafana.com/docs/grafana/v7.2/panels/field-options/?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text) 文档已随这些改动更新。

## 新的变换与增强

Grafana 7.2 包含以下变换增强：

- 新增 [Group By](https://grafana.com/docs/grafana/v7.2/panels/transformations/types-options?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#group-by) 变换，支持按多个字段分组，并对其他字段添加任意数量的聚合。
- [Labels to fields](https://grafana.com/docs/grafana/v7.2/panels/transformations/types-options?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#labels-to-fields) 变换现在允许你挑选一个 label，用它作为值字段的名称。
- 你可以拖动变换来调整顺序。记住，变换是按 UI 里列出的顺序依次处理的，所以动手挪之前先想清楚。

> 💡 **译注**：最后这条提醒的分量比它看起来重。Grafana 的变换是**管道式**的，每一步吃上一步的输出；一旦顺序错了，往往不是报错而是静默给出错误结果——比如把 `Labels to fields` 挪到 `Group By` 后面，分组时就找不到那个 label 了，聚合出来的数字看着合理但对不上。这也是为什么这次要加拖拽：以前调整顺序得删了重建，成本高到没人愿意试，反而更容易将一个错误顺序固化下来。

## 拖拽调整查询顺序

以前只能用上下箭头改变查询顺序，这些箭头现在已移除。取而代之的是一个抓手图标，让你在列表里拖放查询来调整顺序。

## 在 Explore 中检查查询

现在你在 dashboard 里能享受的 query inspector 全部细节，在 Explore 里也有了。点击查询历史旁边的按钮即可打开 query inspector 标签页。详见 [Explore 中的 Query inspector](https://grafana.com/docs/grafana/v7.2/explore?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#query-inspector)。

## Prometheus 的 `$__rate_interval`

现在你可以在 Prometheus 里使用新变量 `$__rate_interval`，主要用于 rate 类函数。`$__rate_interval` 一般情况下比 `$__interval` 大一个 scrape interval，但永远不会小于 scrape interval 的四倍（默认是 15s）。详见 [Prometheus 数据源](https://grafana.com/docs/grafana/v7.2/datasources/prometheus?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#using-__rate_interval-variable)。

![`$__interval` 只保证图上点够稀疏，窗口可能只覆盖一两个样本；`$__rate_interval` 给窗口加了一个 scrape 并按 4 倍 scrape 兜底，`rate()` 才有足够样本可算。](/images/posts/grafana/506-grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides/01-rate-interval.svg)

## 切换 Loki 解析字段的显示

得益于一位社区成员的精彩贡献，你现在可以在 Explore 里切换解析字段的显示。

## 告警渠道的敏感配置现已加密

告警通知渠道现在把敏感配置与密钥（例如 API token 和密码）加密存储在数据库中。

请阅读[升级说明](https://grafana.com/docs/grafana/v7.2/installation/upgrading?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#ensure-encryption-of-existing-alert-notification-channel-secrets)了解详情以及如何迁移。

## Grafana Enterprise 功能

以下功能包含在 Grafana Enterprise 版本中。

### 报告 grid 布局

渲染报告时多了一个新的布局选项：grid 布局。选中后，报告会沿用 dashboard 里的面板布局，做到所见即所得。在文档里了解更多关于 [grid 布局](https://grafana.com/docs/grafana/v7.2/enterprise/reporting?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#layout-and-orientation)的信息。

grid 布局同样适用于[把 dashboard 导出为 PDF](https://grafana.com/docs/grafana/v7.2/enterprise/export-pdf?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text)功能。

（原文配图：grid 布局下的报告页面。）

### 报告时间范围

现在你可以生成一份报告，它的时间范围与作为其来源的 dashboard 不同。这意味着你不再需要用变通手法——比如复制 dashboard，或者小心翼翼地让报告生成时间卡在月末——来产出覆盖你想要的时段的报告。

更多信息请参阅 [Reports time range](https://grafana.com/docs/grafana/v7.2/enterprise/reporting?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#report-time-range)。

### 组织级报告设置

现在你可以在 Reporting 页面的 Settings 标签页里配置组织级报告设置，例如报告品牌。设置会应用于当前组织的所有报告。

（原文配图：组织级报告设置页面。）

更多信息请参阅 [Reports settings](https://grafana.com/docs/grafana/v7.2/enterprise/reporting?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text#reports-settings)。

## Grafana 生态其他部分的新东西

### ADX（Azure Data Explorer）插件

我们与 Microsoft 合作，为 ADX 数据源插件加上了可视化查询构建器，提升了易用性。目标是不论用户此前是否会用 KQL（Kusto Query Language）写查询，都能更容易地查询并可视化自己的数据。

（原文配图：ADX 插件的可视化查询构建器。）

### 升级

升级 Grafana 安装的更多信息请参阅[升级文档](https://grafana.com/docs/grafana/v7.2/installation/upgrading/?pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text)。

## 感谢

非常感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

[今天就下载 Grafana 7.2，或在云端试用](https://grafana.com/get/?utm_source=blog&utm_campaign=v72&pg=grafana-v7-2-released-with-custom-date-formats-new-transforms-and-overrides&plcmt=in-text)。

想上手 Grafana？[看这场 webinar](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt)，里面有界面演示和环境搭建。

---

## 总结

- **这一版的主线是「把 7.0 的新东西补完」**：field options 在大量测试与用户反馈之后正式摘掉 beta 标记，并同时新增表格列过滤器与正则 override 两项能力。
- **`$__rate_interval` 是 Prometheus 用户最该用起来的一条**：它把「`rate()` 窗口至少覆盖 4 个样本」这个经验规则内置成变量，把手写的 `rate(x[$__interval])` 换掉，能避免短窗口下因样本不足造成的曲线断点。
- **日期格式目前只有实例级配置**：`[date_formats]` 写在服务端配置里，组织级与用户级设置尚未提供；按浏览器语言自动适配属于默认关闭的实验特性，不适合当稳定能力规划。
- **升级前必看告警渠道迁移**：敏感设置从此加密入库，存量渠道里的明文密钥要按 upgrade notes 的步骤迁移，别跳过这一节。
- **企业版三条都围绕报告**：grid 布局、独立时间范围、组织级设置，是给「每月出 PDF 发给管理层」这个流程补的最后几块拼图。
- 一句话：7.2 没有新范式，但把 7.0 承诺的细节真正磨平了。
