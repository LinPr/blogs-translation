# 如何用 InfluxDB 与 Grafana 计算某个值随时间的变化量

> 原文标题：How to calculate the difference of a value over time with InfluxDB and Grafana
> 原文链接：https://grafana.com/blog/how-to-calculate-the-difference-of-a-value-over-time-with-influxdb-and-grafana/
> 发布日期：2023-11-29

---


## 核心要点

- 最上方的数据点于 2023 年 10 月 3 日 8:32:09 GMT 写入数据库
- 最下方的数据点于 2023 年 10 月 4 日 7:59:38 GMT 写入
- 如果我们想知道最近那个数据点（值 0.87）与一天（1d）之前写入的最旧数据点（值 0.56）之间的 CPU 负载差异，可以用下面这个查询
- 这个结果说明，数据库中最新的值（0.87）与一天前采集的过去那个点（0.56）之间的差异是 0.310
- 这是对的，因为 0.87-0.56 = 0.31

## 导读

了解过去有助于理解现在，甚至预测未来。所以无论你是在监控 CPU 使用率，还是你的 IoT 设备开了多久又关了多久，总有一天你会想知道某个值随时间的变化量。（全文分 2 个小节展开。）

---

[InfluxDB](https://www.influxdata.com/products/influxdb/) 是一个用于存储与检索时间序列数据的开源数据库。借助它自己的查询语言 —— flux 与 InfluxQL —— 它提供了不同且强大的数据分析方式。而要把这些数据以清晰、更直观的方式理出头绪，你可以用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)。

本文我们来看看如何用 Grafana 可视化 InfluxDB 查询返回的数据，该查询使用了内建的 `difference()` 函数。

## 使用 Grafana 与 InfluxDB：分步示例

***注：**要跟着本文一起操作 —— 并在 Grafana 中可视化 InfluxDB 数据 —— 如果你还没做，请先在你的 Connections 中[添加并配置 InfluxDB 数据源](https://grafana.com/docs/grafana/latest/datasources/influxdb/?pg=blog&plcmt=body-txt)。*

开始之前，先看下面这个名为 "cpu\_load" 的 InfluxDB 数据库。它有一个时间戳（纳秒精度的 [Unix 时间](https://www.unixtimestamp.com/)）、一个服务器名（cs30）、一个包含服务器位置元数据的 tag（emea\_west），最后是一个 value 字段（例如 0.56）。


```
1696321929371835915    cs30    emea_west    0.56
1696322083725184366    cs30    emea_west    0.76
1696322090789971557    cs30    emea_west    0.78
1696322093558034654    cs30    emea_west    0.35
1696322099153723182    cs30    emea_west    0.65
1696406363443417871    cs30    emea_west    0.9
1696406367178746980    cs30    emea_west    0.92
1696406370058539266    cs30    emea_west    0.99
1696406372466320956    cs30    emea_west    0.99
1696406378586702043    cs30    emea_west    0.87
```

如上所述，这个数据集中的时间戳是 Unix 时间（自 epoch 起的秒数）。最上方的数据点于 2023 年 10 月 3 日 8:32:09 GMT 写入数据库。最下方的数据点于 2023 年 10 月 4 日 7:59:38 GMT 写入。

如果我们想知道最近那个数据点（值 0.87）与一天（1d）之前写入的最旧数据点（值 0.56）之间的 CPU 负载差异，可以用下面这个[查询](https://stackoverflow.com/questions/52566289/using-influxdb-difference-function)：


```
SELECT difference(last(value)) FROM cpu_load
WHERE time >= now() - 1d
GROUP BY time(1d)
```

在这个例子中，该查询的结果看起来像这样：


```
Time                  cpu.difference
*******************   **************
2023-10-04 02:00:00   0.310
```

这个结果说明，数据库中最新的值（0.87）与一天前采集的过去那个点（0.56）之间的差异是 0.310。这是对的，因为 0.87-0.56 = 0.31。

理解这个查询的一种方式是这么想：你选定了过去某个时间点，同时为了让结果有顺序，你也选择了一个「过去那次测量与数据库中最新写入的测量之间必须已经过去的最小时间跨度」。

但底层到底发生了什么？我们来拆解这个查询。

在 `SELECT` 子句中我们用了两个函数：[`difference()`](https://docs.influxdata.com/flux/v0/stdlib/universe/difference/) 与 [`last()`](https://docs.influxdata.com/influxdb/v1/query_language/functions/#last)。

`difference()` 函数返回两个值之间的差。`last(value)` 函数指定我们要看时间戳最近的字段值。`last(value)` 中的参数 `value` 指的是存储测量值的 InfluxDB 字段，在本例中是 0.87。

在 `WHERE` 子句中，我们指定从今天往回看多远，用来跟 `SELECT` 里的最后一个值作比较。本例中我们选 1 天（`1d`）。

最后，因为 `difference()` 函数需要一个 `GROUP BY` 间隔，我们设置一个时间间隔来按时间给查询结果排序，这又需要 `time()` 函数。[`time()`](https://docs.influxdata.com/influxdb/cloud/query-data/influxql/explore-data/group-by/#timetime_interval) 函数接受 duration 数据类型格式（秒、分、时、天）。本例中我们选的时间间隔是 `1d`，所以查询在 `WHERE` 子句指定的时间范围内按 1 天分组。

要在 Grafana 中使用这条 InfluxQL 查询：

1. 切换左上角的菜单
2. 点击 **Explore**
3. 从数据源下拉菜单选择 **InfluxDB**
4. 点击 **Edit** 按钮切换到原始查询模式
5. 把查询复制/粘贴到文本区域
6. 点击 **Run query**
7. 点击 **Add to dashboard**，这样你就能在 panel 中可视化数据

%3Aquality(90)%2F&w=3840&q=75)

## 总结与下一步

Grafana 的「大帐篷」理念意味着你可以可视化来自广泛数据源的数据 —— 包括 InfluxDB。关于如何使用 InfluxDB 与 Grafana 的更多信息，请查看我们的[技术文档](https://grafana.com/docs/grafana/latest/datasources/influxdb/?pg=how-to-calculate-the-difference-of-a-value-over-time-with-influxdb-and-grafana&plcmt=in-text)，其中包含这份[详细的上手指南](https://grafana.com/docs/grafana/latest/getting-started/get-started-grafana-influxdb/?pg=how-to-calculate-the-difference-of-a-value-over-time-with-influxdb-and-grafana&plcmt=in-text)。

下图示意这条查询的处理链路：

```
  InfluxDB 中 cpu_load 的原始点（时间升序）
  ┌──────────────────────┬──────────┐
  │ time                 │  value   │
  ├──────────────────────┼──────────┤
  │ 2023-10-03 08:32:09Z │  0.56  ◀─┼── WHERE time >= now() - 1d
  │ 2023-10-03 08:34:43Z │  0.76    │   的起点落在这附近
  │ 2023-10-03 08:34:50Z │  0.78    │
  │ 2023-10-03 08:35:33Z │  0.35    │
  │ 2023-10-03 08:36:59Z │  0.65    │
  │ 2023-10-04 07:59:23Z │  0.90    │
  │ 2023-10-04 07:59:27Z │  0.92    │
  │ 2023-10-04 07:59:30Z │  0.99    │
  │ 2023-10-04 07:59:32Z │  0.99    │
  │ 2023-10-04 07:59:38Z │  0.87  ◀─┼── last(value)
  └──────────────────────┴──────────┘
                                  │
        GROUP BY time(1d) 分组后   │
                                  ▼
                     ┌────────────────────────┐
                     │ 2023-10-04 02:00:00    │
                     │ cpu.difference = 0.310 │
                     └────────────────────────┘
                        0.87 − 0.56 = 0.31
```

`last()` 决定取哪个点，`WHERE` 决定回溯窗口的起点，`GROUP BY` 决定结果按什么时间桶对齐。

> 💡 **译注**：`GROUP BY time(1d)` 生成的桶边界默认按 epoch 对齐，因此结果里的时间戳是 `2023-10-04 02:00:00` 这类整点，而非「最近 24 小时之前那个点」的精确时刻。若把窗口改成 `7d` 而 `GROUP BY` 仍是 `1d`，`difference()` 会在每个 1 天桶之间逐段求差，得到 7 个差值而不是 1 个 —— 这是使用该函数时最常见的误读。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。想了解我们慷慨的永久免费套餐与适配各种场景的方案，请[立即注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*
