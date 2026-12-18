# 实战技巧：在 Grafana 中使用半相对时间范围

> 原文标题：Pro tip: How to use semi-relative time ranges in Grafana
> 原文链接：https://grafana.com/blog/pro-tip-how-to-use-semi-relative-time-ranges-in-grafana/
> 发布日期：2022-02-04

---

## 核心要点

- 除了绝对时间范围与相对时间范围，Grafana 还支持**半相对**时间范围：起点写死成某个绝对时间戳，终点用相对当前时间的 `now`。
- 半相对范围会随时间自动「拉远」视野：数据点之间的 interval 越来越大，历史累积得越来越完整，细节则越来越少。
- 第一个用例是排查偶发故障：把起点固定在 `2021-06-01 00:00:00`、终点设为 `now`，用注解（annotation）标出每次 `Bootup complete`，就能看出重启是否随机、是否随时间恶化。
- 第二个用例是按工作时段监控：起点用 `now/d+8h`（当天 8:00），避免零点到 8 点这段没有数据的空白占掉一半屏幕。
- 关键取舍是：你想看「最近 N 天」就用相对范围；你想看「从某个时刻到现在」的全过程，就必须用半相对范围。

## 导读

Grafana 的时间选择器通常被当成两个选项：绝对（2021-12-02 到 2021-12-05）或相对（最近 2 天）。这篇文章指出还有第三种组合方式——起点绝对、终点相对，也就是半相对时间范围（semi-relative time range）。作者用两个真实仪表盘说明它为什么有用：一个是排查家里 pfSense 路由器的随机重启，一个是只看当天 8 点以后的工作时段数据。读完你会知道这两种场景下时间范围该怎么填，以及为什么用「最近 7 天」反而看不出问题。

---

只要你对 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 仪表盘的工作原理有最粗浅的了解，大概就已经意识到[时间范围选择器](https://grafana.com/docs/grafana/latest/dashboards/time-range-controls/?pg=blog&plcmt=body-txt)是最重要的功能之一。毕竟，当你用 Grafana 可视化时间序列和日志时，metrics 查询和 logs 查询都必须先定义时间范围。你可以选择[绝对时间范围](https://grafana.com/docs/grafana/latest/dashboards/time-range-controls/?pg=blog&plcmt=body-txt)（从 2021-12-02 00:00:00 到 2021-12-05 23:59:59），也可以选择[相对时间范围](https://grafana.com/docs/grafana/latest/dashboards/time-range-controls/?pg=blog&plcmt=body-txt)（从 2 天前到现在）；而修改时间范围会自动用新的范围刷新所有面板查询。（更多细节见[时间范围控制](https://grafana.com/docs/grafana/latest/dashboards/time-range-controls/?pg=blog&plcmt=body-txt)文档页。）

但你是否知道，除了绝对和相对时间范围之外，还可以用**半相对**时间范围？我的意思是：你可以把开始时间设成一个绝对的时刻，把结束时间设成一个相对于当前时间的「现在」。这很有用，因为它让你能*实时*观察从一个固定时间点到现在发生了什么。

随着时间推移，图会自动、渐进地向后拉远，显示更多历史、更少细节（因为数据点之间的 [interval](https://grafana.com/docs/grafana/latest/panels/queries/?pg=pro-tip-how-to-use-semi-relative-time-ranges-in-grafana&plcmt=in-text#query-options/?pg=blog&plcmt=body-txt) 变大了）。同理，高数据分辨率的重要性会下降，而查看整段时间里历史趋势的价值会上升。

两者的差别可以这样对照：

![相对时间范围的窗口宽度恒定在 7 天，视图一直在滑动；半相对时间范围把起点钉死，窗口随时间单调变宽，代价是早期细节被逐渐压缩。](/images/posts/grafana/851-pro-tip-how-to-use-semi-relative-time-ranges-in-grafana/01-compare.svg)

![时间选择器里的半相对时间范围](https://a-us.storyblok.com/f/1022730/11a740c010/semirelative1.png/m/filters:format(webp):quality(90)/)

当你需要监控某件事随时间的进展，同时又想看到从起始点开始的完整历史时，半相对时间范围的仪表盘就派上用场了。

我在使用 Grafana 的过程中发现了半相对时间范围的两个用例。第一个是跟踪偶发的问题。第二个是对只在工作时段更新的 metrics 做实时监控。下面我来演示它们是怎么工作的。

# 排查随机出现的问题

去年，[我家的 pfSense 路由器](https://alexandre.deverteuil.net/post/troubleshooting-pfsense-reboots-with-grafana/)[反复随机重启，我决定动手排查](https://alexandre.deverteuil.net/post/troubleshooting-pfsense-reboots-with-grafana/)。问题偶发、很难抓现场，所以我专门做了一个仪表盘来监控它。我给它设了半相对时间范围（固定开始时间、相对结束时间），用来可视化重启随时间的发生频率。

`Start time: 2021-06-01 00:00:00`

`End time: now`

下面的图表面板用绿色显示 `kernel` syslog 应用每 12 小时的日志行数。我更关心的是那些用红色竖虚线画出的注解（annotation），它们标记了日志中每次出现字符串 “Bootup complete” 的时刻。我用这个仪表盘量化和分析从 5 月起计划外重启的模式。

![pfSense 日志图表面板](https://a-us.storyblok.com/f/1022730/25255e7d58/semirelative2.png/m/filters:format(webp):quality(90)/)

*我的 pfSense 日志图表面板*

我注意到这些重启真的很随机，并且随时间越来越糟。这种模式说明问题很可能与硬件有关。

换掉硬件之后，我想持续观察计划外重启是继续发生还是停止了。由于重启是随机出现的，我不知道需要多久才能确认问题已解决。

借助半相对时间范围，我可以在视野里保留硬件更换之前的那段时间。这样就能更容易看出排查期间情况是变好还是变差，进而验证我到底有没有解决问题。

下面是同一张图，时间已经过去了一个多月。请注意图的起点始终固定，因此我们任何时刻都能看到这个问题的完整历史。随着时间推进，图向左压缩。我在 8 月 15 日更换了硬件。等了几周后，图清楚地表明我的修复解决了问题。

![一个月后的图表面板](https://a-us.storyblok.com/f/1022730/03e37e25a2/semirelative3.png/m/filters:format(webp):quality(90)/)

*一个月后的图表面板*

这个可视化是排查该问题的正确工具，因为我关心的是观察一个不断增长的时间范围，用来分析并找出故障发生的模式。数据点之间相隔很远，整个流程从发现到解决花了几个月加几周。如果我用了相对时间范围（比如最近七天），就很难看出这个模式在数周、数月尺度上是如何逐步变化的。

想了解如何配置类似的东西，可以看[这篇博客](https://grafana.com/blog/2019/12/09/how-to-do-automatic-annotations-with-grafana-and-loki/?pg=blog&plcmt=body-txt?pg=blog&plcmt=body-txt)和 [Loki 注解查询的文档](https://grafana.com/docs/grafana/latest/datasources/loki/?pg=pro-tip-how-to-use-semi-relative-time-ranges-in-grafana&plcmt=in-text#annotations/?pg=blog&plcmt=body-txt)。

# 只在特定工作时段监控

今天我们生活和工作都在浏览器里。每天我们会打开几百个标签页，并且经常为了项目和日常工作反复重开同一批标签。我用 Tree Style Tabs 和 Tab Session Manager 两个扩展，把[自己的 Firefox 标签页](https://alexandre.deverteuil.net/post/organize-firefox-tabs/)整理成持久会话。我想拿到一些关于已保存标签和会话的统计，于是写了个脚本，用 Prometheus 和 Grafana 把 Firefox 标签页数量画到图上。

我为了可视化「随时间打开的标签页」而做的仪表盘，用了另一种半相对时间范围。它默认显示「当前工作日到目前为止」，因为这是我打开这个仪表盘时最常想看的时间范围。

`Start time: now/d+8h`

`End time: now`

这等价于 “Today so far” 这个时间范围预设，只不过通过给周期性起点追加 `+8h`，起点变成了早上 8:00 而不是 12:00am。我一般要到 8:30–9:00 才开始打开 Firefox 标签页，所以把时间范围的起点设在零点没有意义。

> 💡 **译注**：`now/d` 里的 `/d` 是 Grafana 的取整操作符，把「现在」向下取整到当天零点；后面的 `+8h` 再在此基础上加 8 小时，所以起点是今天 08:00。用它的意义不只是省事——Grafana 会按时间范围自动推算 panel 的 `interval`，如果范围里有一半时间根本没有数据，这段时间既浪费横向像素，也会把真正有数据的那几个小时压得更扁。把起点对齐到业务开始时间，等于让分辨率都花在有用的数据上。

![我的 Firefox 标签页面板](https://a-us.storyblok.com/f/1022730/8968ac1d54/semirelative4.png/m/filters:format(webp):quality(90)/)

*我的 Firefox 标签页仪表盘*

假设你有一个重要的业务过程指标，想每天跟踪「当天到目前为止」的情况，但数据是从正常工作时间、也就是早上 8 点才开始流入的。用周期选择器 `now/d` 会让零点到 8 点这段没有数据的空白浪费大量屏幕空间。把开始时间设成 `now/d+8`，就能把视图限制在你关心的业务时段，从而优化显示效果。

# 最后几点想法

我想把这些进阶技巧分享出来，以凸显 Grafana 作为可视化工具的灵活性。现在我在想，还有哪些场合半相对时间范围能派上用场。如果你有想法，来我们的[公开 Slack 工作区](https://slack.grafana.com/?pg=pro-tip-how-to-use-semi-relative-time-ranges-in-grafana&plcmt=in-text)聊聊，或者发邮件到 [alexandre@grafana.com](mailto:alexandre@grafana.com) 告诉我！

*Grafana Cloud 是上手 metrics、logs、traces 和仪表盘最省事的方式。我们提供慷慨的永久免费额度，并有适配各种场景的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

## 总结

- **三种时间范围**：绝对（两端都是时间戳）、相对（两端都相对 now）、半相对（起点绝对 + 终点 now）。第三种不是新功能，只是把前两种混着填。
- **它解决的问题**：固定起点保证「起点之后的所有历史」一直在视野内，随时间推进图自动压缩，适合看「从某个事件之后有没有再发生」。
- **适用边界**：事件偶发、总时长以周或月计、需要一眼看到完整历史时才划算。如果你只关心最近一段时间，相对范围更清晰——半相对范围会让早期细节越来越难看清。
- **容易踩的坑**：把起点写成零点（`now/d`）会引入一段没有数据的空白，既浪费像素也拉低了有效分辨率；用 `now/d+8h` 对齐业务开始时间更合理。
- **一句话**：半相对时间范围把「固定参照点」和「持续到现在」这两件事同时表达了出来，而这恰好是长期排查与日常巡检最常见的视角。
