# Grafana 8.4 新特性：在 Grafana Loki 中使用全范围日志量直方图

> 原文标题：New in Grafana 8.4: How to use full-range log volume histograms with Grafana Loki
> 原文链接：https://grafana.com/blog/new-in-grafana-8-4-how-to-use-full-range-log-volume-histograms-with-grafana-loki/
> 发布日期：2022-03-03

---

## 核心要点

- Grafana 8.4 起，Loki 数据源的**全范围日志量直方图默认开启**；此前它只统计「最先返回的 1000 行日志」所覆盖的那段时间范围。
- 直方图不是单独扫一遍日志，而是把你当前的日志查询自动改写成 metric 查询 `sum by (level) (count_over_time({log query}[log volume interval]))`，`interval` 由 Grafana 按所选时间跨度自动取整成 1 分钟 / 1 小时 / 1 天这类值。
- 拉近时间范围**不会**触发新查询；想看清更细的分布，必须点「Reload log volume」按钮手动重跑。
- 只要日志里有级别信息，用 parser 抽成 `level` 标签，直方图就会变成按级别堆叠的柱状图；标签名不同就用 `label_format` 改名。
- pipeline 处理错误会让直方图整块渲染失败，因为它底层跑的是 metric 查询；在查询尾部加 `| __error__ = ""` 即可跳过报错行。
- 这个特性仍可用 `Full RangeLogsVolume` feature toggle 关掉，唯一原因是它会给 Loki 增加查询负载；计划在 Grafana 8.5 移除该开关。

## 导读

Grafana 8.4 里一个不太起眼但很实用的默认行为变更：Loki 的日志量直方图从「只覆盖前 1000 行的碎片时间窗」变成「覆盖你选的整个时间范围」。之前的实现有个隐藏缺陷——日志量大的文件里，1000 行可能只覆盖几秒钟，直方图会退化成一根柱子。这篇文章先讲清这个直方图底层跑的是什么查询、interval 怎么取整，再讲三个实操细节：为什么拉近范围不会重新查询、怎么让直方图按日志级别堆叠、以及 pipeline 报错为什么会让整块图挂掉以及怎么绕过。读完你就能判断自己的 Loki 日志要不要关掉这个默认开启的特性。

---

在刚刚发布的 [Grafana 8.4](https://grafana.com/blog/2022/02/17/grafana-8.4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/?pg=blog&plcmt=body-txt) 中，我们把 Grafana Loki 数据源的全范围日志量直方图设为默认开启。此前，这个直方图只会显示「最先返回的 1,000 行日志」所落在的那个时间范围内的数值。现在，用 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 查询 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的人看到的直方图，会反映所选时间范围内日志行的分布。

如果你想深入了解日志量，顺便学几个技巧，这里都给你备好了！

> 💡 **译注**：为什么这个改动值得单独写一篇？因为「日志量直方图」是 Explore 里判断「哪个时间段日志突然暴涨」的第一入口。旧实现只统计前 1000 行，如果这个文件日志量很大，1000 行可能只覆盖几秒钟，直方图就退化成一根柱子，根本看不出分布。全范围版本改为按整个时间跨度跑一次区间计数，代价是 Loki 要多算一遍，所以原文才保留了 feature toggle 作为「安全闸刀」。

注意：Loki 数据源的全范围日志量直方图仍然可以通过把 Grafana 的 `FullRangeLogsVolume` feature toggle 设为 false 来关闭。我们预计用户会这么做的唯一原因，是全范围直方图会给 Loki 增加查询负载。早期 OSS 采用者的反馈加上我们自己的内部测试表明，这点负载增长应该不成问题，但目前我们仍保留这个 feature toggle 作为安全闸刀。我们打算在 Grafana 8.5 中移除它。

## 1. 日志量展示了什么？

它展示所选时间范围内日志行的分布。底层它会跑下面这条查询 `sum by (level) (count_over_time({log query}[log volume interval]))`。[Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 会根据所选时间跨度自动把 interval 调整成简单友好的值（比如 1 分钟、1 小时、1 天）。

![日志量直方图的真实身份：Explore 把你的日志查询改写成一条带 count_over_time 的 metric 查询，这也解释了为什么 pipeline 报错会连带把直方图搞挂。](/images/posts/grafana/868-new-in-grafana-8-4-how-to-use-full-range-log-volume-histograms-with-grafana-loki/01-query-flow.svg)

## 2. 缩放：拉近时间范围

拉近时间范围不会触发新的查询；这样一来，当你不想多跑查询时就不会白白多跑。不过，如果你想更细致地看日志行的分布，随时可以点「Reload log volume」按钮，用更新后的分辨率重新跑一次日志量查询，看到更细的日志分布。

## 3. 如何按级别查看日志量

如果日志行里带有日志级别，试着用 parser（JSON、logfmt、regex……）把级别信息抽取到用于判断日志级别的 `level` 标签里。这样日志量直方图就会显示成按各种日志级别堆叠的柱状图。支持的日志级别清单、以及级别缩写与表达式的映射关系可以在[这里](https://grafana.com/docs/grafana/latest/explore/logs-integration/?pg=new-in-grafana-8-4-how-to-use-full-range-log-volume-histograms-with-grafana-loki&plcmt=in-text#log-level?pg=blog&plcmt=body-txt)找到。如果用来表示级别的标签不叫 `level`，你可以用 [label\_format](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=new-in-grafana-8-4-how-to-use-full-range-log-volume-histograms-with-grafana-loki&plcmt=in-text#labels-format-expression) 函数把标签重命名为 `level`。举例来说，如果你用 `error_level` 这个标签表示级别信息，可以用下面这条查询把它重命名为 `level` 来得到堆叠柱状图：`{error_level="WARN"} | json | label_format level=error_level`。在我们[在线演示站](https://play.grafana.org/explore?orgId=1&left=%7B%22datasource%22:%22Loki%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22expr%22:%22%7Berror_level%3D%5C%22WARN%5C%22%7D%20%7C%20json%20%7C%20label_format%20level%3Derror_level%22%7D%5D,%22range%22:%7B%22from%22:%22now-1h%22,%22to%22:%22now%22%7D%7D)上可以亲手试试！

## 4. 如何处理 pipeline 处理错误

在 LogQL 里，你可能会因为各种原因遇到 pipeline 处理错误。一个常见场景是：你用了 parser（比如 `| logfmt`、`| json`），但并非所有日志行都符合你尝试解析的格式。举例来说，如果你的查询里包含 `| json`，但扫到了一些不是合法 JSON 文档的日志行，就会产生 pipeline 处理错误。

由于日志量直方图底层跑的是一条 metric 查询，而只要有 pipeline 处理错误，metric 查询就会失败，所以只要你的原始查询里有任何 pipeline 处理错误，日志量直方图就会渲染失败。

要绕过这个问题，你可以在原始查询里加上 `__error__ = ""` 来跳过那些抛错的日志行。这么做之后，你看到的日志量直方图会表示**没有报错**的那些行的分布。

假设你跑的查询是 `{filename="/var/log/nginx/access.log"} | logfmt`，但直方图因为 pipeline 处理错误加载失败。比如，也许只有一部分行是 logfmt 格式。把查询改成 `{filename="/var/log/nginx/access.log"} | logfmt | __error__ = ""` 之后，日志量直方图就能加载出来了。它会展示 `/var/log/nginx/access.log` 中 logfmt parser 成功应用的那些日志行的分布，忽略其余的行。

更多信息见 [LogQL 文档](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt)中的「Pipeline Errors」一节。

## 告诉我们你的想法！

希望你会发现新的全范围日志量直方图很好用；我们也很期待听到你的反馈——你是怎么用的，以及你觉得我们还能怎么改进它！来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 找我们。

## 总结

- **默认行为变更本身很小，但影响很大。** 直方图现在覆盖你选的整个时间范围，而不是「前 1000 行恰好落在的那几秒钟」。
- **它是被派生的 metric 查询。** 理解这一点能解释两件事：为什么拉近范围不重新查（不会自动重跑），以及为什么 `| __error__ = ""` 能救活整块图。
- **想看级别分布，关键在 `level` 这个标签名。** 标签不叫 `level` 时用 `label_format` 改名，堆叠柱状图立刻就有了。
- **负载是有代价的。** 全范围扫描会给 Loki 加压，所以 8.4 仍保留 `FullRangeLogsVolume` 开关作为安全闸刀，8.5 才计划移除。
- **两个容易踩的小坑：** 只点放大不会刷新直方图，要手动点「Reload log volume」；加了 `__error__ = ""` 之后，图只反映成功解析的行，可能低估真实日志量。
