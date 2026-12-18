# 如何快速找出未被使用的指标，并从 Grafana Cloud 榨出更多价值

> 原文标题：How to quickly find unused metrics and get more value from Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud/
> 发布日期：2021-07-03

---

## 核心要点

- cortex-tools v0.8.0 新增 `analyse` 系列命令，能列出「在 Grafana Cloud 存储里是活跃序列、但没有出现在任何 Grafana dashboard 上」的指标，并按 cardinality 从高到低排序。
- 判定口径很窄：只在 dashboard 上出现过的才算「已使用」；被告警规则使用、被临时查询使用、以及通过模板变量间接引用的指标，都会被误判为未使用。
- 两步走：先 `cortextool analyse grafana` 拉出 dashboard 里被画出来的指标清单，再 `cortextool analyse prometheus` 拿到按 cardinality 排序的未使用清单。
- 删除手段是在 remote_write 配置里加 `write_relabel_configs`，用 `source_labels: [__name__]` 配 `regex: metric_a|metric_b`、`action: drop` 在采集侧拦截。
- 动手删之前必须先跟团队和相关方确认；这份清单是「思考指标使用情况的起点」，不是可以直接执行的删除指令。

## 导读

这篇文章回答的是可观测性团队最典型的成本问题：指标写了一堆，钱按月按活跃序列付，但没人说得清哪些真的有人看。Grafana 给出的答案很直接——用 CLI 把「存储里的活跃序列」和「dashboard 上真正画出来的指标」做差集，再把差集按 cardinality 排序，最贵的无用指标就浮到最上面。读完你能拿到完整的操作路径（装工具、建 API key、跑两条命令、写 drop 规则），也会清楚这套方法的误判边界在哪里——这一步比命令本身更重要，因为误删一条告警依赖的指标，代价远大于省下的那点费用。

---

*“我希望有一种快办法，能看到那些按 cardinality 排在前列、却从来没被加到任何 dashboard 上的指标。”* —— *Steph Timms，Mailchimp 高级系统工程师*

随着软件系统的复杂度爆炸式增长，对这些系统做插桩所产生的数据量也在同步爆炸。这给我们的用户带来了一个难题——尤其是那些在大企业里负责可观测性团队和可观测性平台的人。他们必须在成本管理与「放手让各团队想插桩什么就插桩什么」之间找到恰当的平衡。可观测性负责人往往要支持几十个团队，而这些团队在用着几百个 dashboard。要可扩展地弄清「哪个团队关心哪个信号」，并不容易。

当我们和一批 Grafana Cloud 用户聊到这个挑战时，我们意识到：如果能回答「哪些指标没有被使用」这个问题，就能给用户一条快速上手的路径，去弄清楚哪些指标才是重要的。

我们很高兴分享 [cortex-tools](https://github.com/grafana/cortex-tools#analyse)（我们与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud&plcmt=in-text) 交互用的命令行工具）[最近发布的一组命令](https://github.com/grafana/cortex-tools/releases/tag/v0.8.0)，它**会生成一份指标清单，按 cardinality 排序，列出那些没有被使用的指标。**

在这些命令（`analyse` 系列命令）的语境里，「未使用指标」目前的定义是：在 Grafana Cloud 存储中是一条活跃序列，但没有出现在某个 Grafana 实例的任何 dashboard 上。

好，我们来试一下。

## 开始上手

上手非常容易。

1. 首先，安装 [cortex-tools](https://github.com/grafana/cortex-tools#analyse)，这是一组用来与 Cortex 交互的强大命令行工具。
2. 创建一个 Grafana API key。
3. 运行 cortextool 的 `analyse grafana` 命令，`./cortextool analyse grafana --address=<grafana-address> --key=<api-key>`，查看在 Grafana dashboard 中被画出来的指标清单。
4. 运行 `analyse prometheus` 命令，`./cortextool analyse prometheus --address=https://prometheus-us-central1.grafana.net/api/prom --id=<grafanacoud-instance-id> --key=<grafanacloud-api-key> --log.level=debug`，查看一份按 cardinality 排序、在 Grafana dashboard 中没有被使用的指标清单。要拿到你的 Cloud Prometheus 查询端点地址，请在 Grafana Cloud Portal 里进入 Prometheus 页面。

下图是这两条命令与后续删除动作在链路里的位置：

![cortextool 用两条命令分别读取 Grafana 的 dashboard 与 Cloud Prometheus 的活跃序列，差集按 cardinality 排序后，最终通过 remote_write 的 write_relabel_configs 在采集侧拦下。](/images/posts/grafana/693-how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud/01-unused-metrics-flow.svg)

没有出现在你 Grafana dashboard 上的指标，是删除的首要候选。我们仍然建议在删除前与团队和相关方确认，但这份清单应该能成为你思考指标使用情况的一个不错的起点。请记住：用于告警和查询的指标，以及出现在使用模板变量的 dashboard 上的指标，都会被判定为未使用。

想了解这个功能的更多细节，[看这里的文档](https://grafana.com/docs/grafana-cloud/how-do-i/control-prometheus-metrics-usage/usage-analysis-cortextool/?pg=how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud&plcmt=in-text)。

> 💡 **译注**：这里的判定口径是「是否被 dashboard 引用」，而不是「是否被查询」。这个差别决定了整套方法的适用边界。真实环境里一条指标可能被三类东西用到——面板、告警规则、临时排障查询。后两者不会被 `analyse grafana` 看到，所以它们会被判成「未使用」；而告警依赖的指标一旦删掉，告警会静默失效，比面板变空危险得多。另外，2021 年的实现读的是 dashboard JSON 里显式出现的指标名，通过模板变量或变量查询间接拉取的指标也识别不出来。所以正确用法是：把清单当**候选池**，逐条回溯告警规则与仪表盘引用之后再动手，而不要拿它当删除清单直接执行。

## 删除未使用的指标

现在你手上有一份未被使用指标的清单了，接下来怎么把它们从[写入（ingestion）](https://grafana.com/docs/grafana-cloud/billing-and-usage/metrics/?pg=how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud&plcmt=in-text)里去掉？假设你看到 `metric_a` 和 `metric_b` 没有在任何 Grafana dashboard 中使用，cardinality 又太高，而你不需要它们。

如果你用 Prometheus 或 Grafana Agent 把指标发到 Grafana Cloud，就需要修改 remote_write 配置，阻止这些指标被发送出去。

做法是在现有的 remote_write 配置里，往 `write_relabel_configs` 加一条条目。

例如：

```
remote_write:
- url:
  basic_auth:
    username:
    password:
  write_relabel_configs:
  - source_labels: [__name__]
    regex: metric_a|metric_b
    action: drop
```

你可以在 Grafana Cloud portal 的 Prometheus 卡片里找到 remote_write 的 URL、用户名和 API key 配置信息。

这条规则会查找所有 `__name__` 标签的值是 `metric_a` 或 `metric_b` 的指标。`__name__` 标签在 Prometheus 里代表指标的名称。规则用正则去匹配指标名，所以你想加多少指标都可以，只要用 `|` 竖线把它们分开。

就这些！感谢一路读下来。我们找出了按 cardinality 排序的、未被使用的主要指标，并且把其中几条从发送链路里删掉了。

> 💡 **译注**：为什么要在 remote_write 上 drop，而不是在存储侧删除？因为计费与容量压力都发生在**写入路径**上：数据只要被采集端推上来、进入存储，就已经计入活跃序列。`write_relabel_configs` 是在数据离开采集器之前就把它丢掉，链路后段完全感知不到它，写入量立刻下降。代价是这条规则对历史数据无效——已经写进去的序列会随着时间窗口滚出保留期，所以效果是渐进的，不是立刻归零。另外这段配置是 `write_relabel_configs` 而不是 `relabel_configs`：后者作用在抓取（scrape）阶段，前者作用在发送（write）阶段，写错位置规则不会报错，只是完全不生效。

## 下一步

Grafana Cloud 让上手 metrics、logs、traces 和 dashboard 都变得很容易。（如果你还没在用，看看我们覆盖各种使用场景的 [Grafana Cloud 免费与付费方案](https://grafana.com/products/cloud/?pg=how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud&plcmt=in-text)，并[注册免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。）我们使命的一部分，就是让你能掌控自己的数据。你在试用这个功能的过程中，我们[很想听听你的反馈](https://grafana.com/contact?pg=how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud&plcmt=in-text)。这个方向上还会有更多进展——我们正在改进这些工具，让你对自己的 metrics、logs 和 traces 使用情况有更多洞察。

---

## 总结

- **先把「未使用」定义清楚**：这里是「活跃序列存在，但没出现在任何 dashboard 上」，既不是「没人查询」也不是「没有价值」，理解这三者的差别是正确使用这份清单的前提。
- **两条命令缺一不可**：`analyse grafana` 建立「已使用」集合，`analyse prometheus` 提供带 cardinality 的候选集合，差集才有意义；只跑后者等于没有基准。
- **告警与模板变量是最大的误判来源**：文档明确说明这两类指标会被判为未使用，删除前必须人工回溯，否则省下的是账单、丢掉的是告警。
- **删除动作发生在写入侧**：靠 remote_write 的 `write_relabel_configs` + `action: drop` 在采集端拦截，注意它是 `write_` 前缀而非 scrape 阶段的 `relabel_configs`。
- **效果是渐进的**：已写入的历史序列要等保留期滚过才消失，别指望规则上线当天账单立刻下降。
- 一句话：这套工具的定位是「帮你开始讨论哪些指标该留」，而不是「自动清理」。
