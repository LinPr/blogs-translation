# Grafana 的 Strava 插件更新了什么

> 原文标题：What’s new in the updated Strava plugin for Grafana
> 原文链接：https://grafana.com/blog/whats-new-in-the-updated-strava-plugin-for-grafana/
> 发布日期：2021-05-21

---

## 核心要点

- Strava 数据源插件 2021 年发布 1.3.0 版本，从「只能查少量字段」升级为可按活动、指标、区间取数。
- 新增 graph 菜单可拉取心率、速度/配速、海拔、功率、踏频的时序数据，并可用 **Fit to Range** 把曲线对齐到 dashboard 时间范围。
- 新增 stats 查询，可把活动名称、时长、平均心率等作为单值展示；table 视图支持 extended stats（平均速度、爬升、平均功率等）。
- 支持模板变量：先从 Strava 拉活动列表，再用变量驱动活动查询，还能按运动类型过滤，这是做出可复用 dashboard 的关键。
- 表格新增 data links，可用 `${__data.fields.id}` 把某一行直接跳到该活动的详情 dashboard。

## 导读

这篇介绍 Strava 数据源插件 1.3.0 的能力更新，回答的是「用 Grafana 看自己的运动数据，能做到什么程度」。结论是这个版本把「选一次活动、看一张图」变成了「做一套可复用的分析 dashboard」：变量负责选活动，graph 查询负责画心率/配速曲线，stats 与表格负责汇总，data link 负责从汇总跳进详情。读完你会知道每种查询该放在什么面板里，以及为什么 `Fit to Range` 和模板变量这两个小功能对「可复用」如此关键。

---

Grafana dashboard 常被用来监控公司的指标，那用它监控自己呢？

这就是我们在 2020 年初做 [Strava 插件](https://grafana.com/grafana/plugins/grafana-strava-datasource/?pg=whats-new-in-the-updated-strava-plugin-for-grafana&plcmt=in-text)时的想法。Strava 是一个让运动员记录和分析训练的服务，在跑步、骑行等活动中被广泛使用。在一次训练过程中，应用会采集各类数据（GPS 轨迹、速度、心率等等）并发送给 Strava 处理。之后你可以分析自己的表现，和别人比较或分享成绩——而这些指标非常适合在 Grafana dashboard 里可视化。

[Strava 插件](https://grafana.com/grafana/plugins/grafana-strava-datasource/?pg=whats-new-in-the-updated-strava-plugin-for-grafana&plcmt=in-text)最初的版本查询选项很有限，但我们改掉了这一点。最近发布的 1.3.0 更新带来一堆新功能，让「取出特定统计与数据、并画成图表」变得可行（也很容易）。

以下是部分亮点：

插件现在提供更多**查询选项**，并支持抓取某一次具体活动（例如 run、ride 或其他类型）的数据。

你也可以从 **graph 菜单**里选择，拉取心率、速度/配速、海拔、功率、踏频等参数的时序数据。**Fit to Range** 开关能把图表对齐到当前时间范围，让构建可复用的 dashboard 更容易。

下面是两张可视化训练期间心率波动的图表示例。

这张心率图是通过抓取 Strava 生成的 splits 做出来的。你也可以抓数据为速度或配速做出类似的图——或者任何你需要的指标——并按标准区间（通常是 1 km）切分。

用 **stats 查询**，你可以做一个把多项统计（例如活动名称、时间、平均心率等）以单值展示的面板。这是快速回看某次训练数据的好办法。

把它们组合起来，你就得到一个针对某次具体活动的详细分析 dashboard，所有信息都在一处。

更新后的 Strava 插件还支持**模板变量**，这是构建可复用 dashboard 的另一把钥匙。你可以从 Strava 拉取活动列表，然后在活动查询里使用变量。活动也可以按类型过滤。

我们还为 table 视图增加了**扩展统计（extended stats）**，所以在 stats 选择器里可以选平均速度、爬升、平均功率等数据。

下图是这些统计（以及默认值）在开启扩展统计的表格里的呈现效果。

上面这个 table 视图还可以用来跳转到活动 dashboard，因为新加了 data links 支持。只要加一条 data link 指向 dashboard 的 URL，并用 `${__data.fields.id}` 作为活动变量的值即可。

例如：`d/GwhHYYjMz/strava-activity-analysis-custom?var-Activity=${__data.fields.id}`

> 💡 **译注**：`${__data.fields.id}` 是 Grafana 的数据链接变量，渲染时会被替换成「当前这一行」对应字段的值。它把表格从静态展示变成导航入口：概览表里每行是一个活动，点哪行就带着该活动的 id 跳到详情 dashboard，详情页再用 `var-Activity` 这个变量去查 Strava。这套「列表页 + 详情页」的模式和业务系统里的主从页面完全同构，只是数据源换成了运动 API——理解这一点，就能把同样的结构搬到任何支持按 id 查询的数据源上。

而且如果这还不够，更新后的插件里还自带若干 dashboard（见下），你只要导入就能用——完全不费劲。

运动愉快！

*上手 Grafana 和插件最省事的方式是* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=whats-new-in-the-updated-strava-plugin-for-grafana&plcmt=in-text)**。* *[我们新增了慷慨的免费方案并升级了付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=whats-new-in-the-updated-strava-plugin-for-grafana&plcmt=in-text)**。如果你还没在用 Grafana Cloud，*[*现在免费注册*](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)*，看看哪个方案符合你的场景。*

## 总结

- **三种查询对应三种面板**：graph 查询出时序（心率、配速曲线），stats 查询出单值（本次活动的平均心率），table + extended stats 出明细汇总；选错查询类型，面板就只能凑合。
- **可复用性来自「变量 + Fit to Range」两件套**：变量决定「看哪次活动」，Fit to Range 决定「曲线是否贴合当前时间范围」，缺一个就要为每次训练复制一份 dashboard。
- **splits 是现成的分段能力**：按 1 km 切分的心率/配速曲线不需要自己在 Grafana 里算，Strava 已经算好，插件只是取回来。
- **data link 让表格变成导航**：`${__data.fields.id}` 把行数据注入目标 dashboard 的变量，形成「概览 → 详情」的路径，这是把个人数据做成应用而非一张图的转折点。
- 一句话：1.3.0 让 Strava 插件从「能出图」变成了「能搭一套能长期复用的运动分析 dashboard」。
