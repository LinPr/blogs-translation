# 如何在 Grafana Cloud 中用 Grafana Machine Learning 预测节假日数据

> 原文标题：How to forecast holiday data with Grafana Machine Learning in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-forecast-holiday-data-with-grafana-machine-learning-in-grafana-cloud/
> 发布日期：2023-01-10

---

## 核心要点

- Grafana Machine Learning 新增 **Holidays** 功能：把公共假日、月末结算这类「可预期的重复事件」告诉模型，让预测在假日当天不再按普通工作日外推。
- 假日有两种录入方式——在 UI 里逐条添加事件，或直接给一个公共 iCalendar 地址；日历会在每次模型重训时刷新（默认每天一次）。
- 一个 holiday 可以关联任意多个 forecast，模型用该假日的历史出现情况推断未来同类日期的行为。
- 只加 holiday 通常不够：还要在 **Training Model → Advanced algorithm settings** 里启用 **Separate weekly / daily seasonality for holiday**，才能打开 Prophet 的条件季节性。
- 示例中美国感恩节与 Native American Heritage Day 两天，仅靠 holiday 调整预测仍偏高，叠加条件季节性后 in-sample 预测才贴近真实值。
- 典型适用对象是「人驱动的指标」：网站流量、访问量这类在周末与公共假日明显偏离工作日的序列。

## 导读

时间序列预测模型擅长捕捉年、周、日三种周期性，却对「哪些天是假日」一无所知——它会把圣诞节当成普通周一。Grafana Machine Learning 的 Holidays 功能补上了这块：把 iCalendar 里的假日事件喂给 Prophet，并在需要时让日/周季节性在假日单独建模。本文用一个网站流量的完整案例走完三步——先看到预测失准、再添加 holiday、最后打开条件季节性——并给出每一步的 in-sample 预测对比。读完你会知道这个功能在什么场景下真的有用、以及为什么「加了假日还是不准」往往是因为漏了第二步。

---

一年多一点之前，我们[发布了 Grafana Machine Learning](https://grafana.com/blog/2021/10/13/introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting/?pg=how-to-forecast-holiday-data-with-grafana-machine-learning-in-grafana-cloud&plcmt=in-text)，让 Grafana Cloud Pro 与 Advanced 用户能方便地查看自己时间序列的预测值。最近我们又为 Grafana Machine Learning 增加了[异常检测（Outlier Detection）](https://grafana.com/blog/2022/12/22/introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud/?pg=how-to-forecast-holiday-data-with-grafana-machine-learning-in-grafana-cloud&plcmt=in-text)：它让你能监控一组同类对象（比如 Kubernetes 中经负载均衡的一组 pod），并在其中某个对象的行为开始偏离同伴时告警。今天我们要谈的是 Grafana Machine Learning 的另一个新特性，它帮助用户把预测做得更准：Holidays。

## 问题：预测为什么会失准

我们提供的预测模型是 [Prophet](https://facebook.github.io/prophet/)，它会自动考虑时间序列中的许多特征，包括年、周、日三种季节性。也就是说，每年同一天、每周同一天、每天同一时刻重复出现的模式都会被模型捕获，并体现在预测里。这正是预测能被用于自适应告警、从而免去配置复杂阈值的主要原因。

但如果你的序列呈现的是**其他周期**的重复模式呢？比如你有一个每月最后一天运行的备份任务，那天的 I/O 指标可能一片混乱，让告警误报。又比如衡量网站流量的指标，既在周末与工作日之间有明显差异，也在公共假日有明显差异——这种情况下，公共假日的预测值可能看起来就像普通工作日，与你真实的流量预期完全不同。

既然这些事件你是提前知道的，能把它告诉模型、让它像对待常规季节性那样处理就好了：从过去这类事件中学习，并把学到的东西用到未来的预测里。

## 解决方案：Grafana Machine Learning 中的 Holidays

Grafana Machine Learning 的 Holidays 特性正是为此而生。它把特定、重复且可预期的数据偏移纳入考虑——你告诉模型这些事件过去何时发生过、将来又会在何时发生。

我们在 Grafana Machine Learning 的 UI 里加了一个新页签，在那里可以用两种方式之一定义假日：直接在 UI 中添加假日事件，或者提供一个公共 iCalendar 地址，我们会导入它并在生成预测时应用。每次预测模型重训时（默认每天一次）都会刷新该 iCalendar，因此你可以确信用的是日历里的最新事件。

假日创建好之后，你可以把它关联到任意多个 forecast。所有被关联的 forecast 都会使用该假日过去的发生情况，来推断未来发生时的行为。

下图示意假日从外部日历进入预测模型的过程：

![Holidays 的接入路径：iCalendar 提供事件日期，Holiday 对象是这些事件的集合，可关联到多个 forecast，并在每日重训时被 Prophet 消费。](/images/posts/grafana/1094-how-to-forecast-holiday-data-with-grafana-machine-learning-in-grafana-cloud/01-holidays-flow.svg)

> 💡 **译注**：Prophet 本身不认识「节假日」这个概念，它只认识两类输入——时间序列本身的周期结构，以及一张「日期 → 事件名」的外部表。Holidays 功能做的就是把 iCalendar 转成后者，让假日成为模型里的一个显式回归项，而不是指望它从数据里自己猜出来。为什么必须显式给？因为每年假日日期浮动（感恩节是 11 月第四个星期四）、且单个假日在一年的样本里只出现一次，模型的年季节性根本无从学到「这一天应该低」。这也解释了为什么假日事件要带上**历史**日期：模型是靠过去几年同一假日的表现来估这个偏移量的。

## Holidays 在 Grafana Machine Learning 中如何工作

我们用一个完整例子走一遍何时以及如何使用 Holidays 特性。下面这条序列是网站流量，能看到清晰的周趋势与日趋势：一天之内流量按固定模式起落，工作日明显高于周末。但我们也能看到，2022 年的感恩节与 Native American Heritage Day（图中高亮部分），数据看起来更像周末而不是工作日，所以常规的 Grafana Machine Learning 预测不太可能对这两天给出准确的值。

![Grafana dashboard 中展示的网站流量序列：工作日高于周末，感恩节两天明显下探](https://a-us.storyblok.com/f/1022730/6e9956d694/grafana-dashboard-machine-learning-website-traffic.png)

创建预测并查看 in-sample 预测值，印证了我们的怀疑：这两天假日期间的 in-sample 预测明显偏离，模型为这两天预测了常规工作日的数值。同时注意蓝色**预测（predicted）**线远高于绿色**实际（actual）**线：

![in-sample 对比：蓝色 predicted 线在假日两天远高于绿色 actual 线](https://a-us.storyblok.com/f/1022730/79df502a77/grafana-dashboard-machine-learning-predicted-v-actual.png)

我们来创建一个假日来解决这个问题。幸运的是，Google Calendar 里有很多预置（并且持续更新）的各国公共假日日历，所以我们先把 **Holidays in the United States** 的 iCalendar URL 取出来：

![从 Google Calendar 获取美国公共假日 iCalendar 的地址](https://a-us.storyblok.com/f/1022730/513fa55a09/grafana-machine-learning-ui-add-icalendar.png)

![在 UI 中填入美国公共假日 iCalendar 的 web 地址](https://a-us.storyblok.com/f/1022730/d77ddd9984/grafana-machine-learning-ui-add-icalendar-public-address.png)

接下来，在 Grafana Machine Learning UI 新增的 Holidays 页签里，点击 **+Holiday** 按钮，用上面的 iCalendar URL 创建一个假日，并把它关联到已有的 forecast：

![在 Holidays 页签中创建 Holiday 的界面](https://a-us.storyblok.com/f/1022730/b445eec183/grafana-machine-learning-ui-create-holiday.png)

保存之后，我们的预测会自动带着该假日 iCalendar 中的全部事件重新训练。再看一次 in-sample 预测，可以看到感恩节与 Native American Heritage Day 的流量确实已经按假日做了调整，但还不完美：日季节性与周季节性的效应似乎比假日效应更强。

![加入 Holiday 后的 in-sample 预测：假日两天已下调，但仍偏高](https://a-us.storyblok.com/f/1022730/f895da9fcf/grafana-dashboard-machine-learning-holidays-2.png)

我们可以再做最后一处调整。**Edit** 这个 forecast，进入 **Training Model** 页签，展开 **Advanced algorithm settings**。这里有两个选项：**Separate weekly seasonality for holiday** 与 **Separate daily seasonality for holiday**。默认情况下这两项都没有选中，我们在这里选中 **U.S. Public Holidays**：

![Training Model 高级设置：为假日启用独立的日/周季节性](https://a-us.storyblok.com/f/1022730/c46d227872/grafana-dashboard-machine-learning-training-model-ui.png)

这样我们就能利用 Prophet 的[条件季节性（conditional seasonalities）](https://facebook.github.io/prophet/docs/seasonality,_holiday_effects,_and_regressors.html#seasonalities-that-depend-on-other-factors)——它告诉模型：日/周季节性在*假日*与*非假日*是不同的。再看一次预测结果：

![调整 Training Model 后的预测：假日两天的曲线与实际值基本吻合](https://a-us.storyblok.com/f/1022730/2e0a4af42b/grafana-dashboard-machine-learning-holidays-3.png)

成功了！这些 in-sample 预测现在比之前准确得多。我们的模型成功学到了两件关键的事：

1. 美国公共假日整体的流量水平低于非假日。
2. 假日的日季节性与周季节性幅度远小于非假日。

我们还能看到，对 2022 年实际观测到的公共假日——12 月 26 日星期一的圣诞节——的预测也比随后几天温和得多，可见模型明确地在把学到的知识外推到未来，正是我们想要的效果：

![未来预测：圣诞节等美国公共假日已被单独调整](https://a-us.storyblok.com/f/1022730/c00f454f11/grafana-dashboard-machine-learning-future-forecasts.png)

> 💡 **译注**：为什么「加了 holiday」还会不准、必须再开条件季节性？Prophet 里 holiday 与 seasonality 是两个独立的加性项，默认情况下模型的日/周季节性曲线是**全时段共用**的一条。假日两天的流量整体被下调后，那条共用的周季节性曲线还在按工作日形态往这两天叠加起伏，于是预测仍然偏高。开启 separate seasonality 相当于为「假日」这个条件下单独拟合一条日/周曲线——假日那天的曲线更平、峰谷更浅，这才对得上真实观测。代价是参数变多、需要的假日样本也更多，所以这个开关是可选而不是默认。

## 进一步了解 Grafana Machine Learning

Grafana Machine Learning 的目标是预测你的时间序列数据，无论数据来自哪里——存在 Prometheus、Postgres，甚至 Grafana Loki 里都可以。但现实世界中总有一些事件是模型根本无法提前知道的。新的 Holidays 特性让你仅凭一份自己惯用的 iCalendar，就能把这类知识带进预测。对于我们上面这种由人行为驱动的指标来说，这一点至关重要：它能帮你避免在那些你明知会表现不同的日子里，被毫无意义的告警叫醒。

想了解更多，请看 [Grafana Machine Learning 文档](https://grafana.com/docs/grafana-cloud/machine-learning/?pg=how-to-forecast-holiday-data-with-grafana-machine-learning-in-grafana-cloud&plcmt=in-text)。你也可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=how-to-forecast-holiday-data-with-grafana-machine-learning-in-grafana-cloud&plcmt=in-text) 的 #machine-learning 频道找到 Grafana Machine Learning 团队。

*Grafana Machine Learning 面向所有处于 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-forecast-holiday-data-with-grafana-machine-learning-in-grafana-cloud&plcmt=in-text) Pro 或 Advanced 套餐的客户。如果你还没在用 Grafana Cloud，可以[注册 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。*

---

## 总结

- **Holidays 解决的是「已知但模型学不到」的偏移**：假日日期每年浮动、单个假日一年只出现一次，年季节性无从捕捉，只能靠外部日历显式喂进去。
- **两步都要做**：只加 holiday 只调整整体水平；要让假日当天的日/周起伏也变平，必须打开 `Separate weekly / daily seasonality for holiday`。作者的原话是「仍不完美」，指的就是这个阶段。
- **iCalendar 是维护成本的解法**：与其每年手工补假日事件，不如订阅 Google Calendar 里现成的国家公共假日日历，重训（默认每天）时自动刷新。
- **一个 holiday 可复用**：定义一次、关联多个 forecast，跨服务、跨团队的同类指标共享同一份假日定义。
- **最适用的场景是人驱动的指标**：网站流量、订单量、工单量这类在假日明显下探的序列；反过来，机器指标（CPU、磁盘）若在假日无变化，加了也不会提升精度。
- 边界在于：模型只能修正它「见过历史样本」的事件。全新出现的异常（如一次性促销）仍然要靠 Outlier Detection 或告警阈值兜底。
