# 隔离（isolation）如何改善 Prometheus 2.17 的查询

> 原文标题：How isolation improves queries in Prometheus 2.17
> 原文链接：https://grafana.com/blog/how-isolation-improves-queries-in-prometheus-2-17/
> 发布日期：2020-05-06

---

## 核心要点

- Prometheus 内嵌 TSDB 早就具备 ACID 里的 C（一致性）、D（持久性）和有争议的 A（原子性），但直到 v2.16 都缺 I（隔离性）。
- 没有隔离性时，与一次 scrape 并发执行的查询只能看到这次抓取已经写入的一部分样本，也就是读到「半次抓取」。
- 这个问题最常由 histogram 暴露：`histogram_quantile` 的各个 bucket 若分别来自本次和上次抓取，算出来的分位数会严重失真。
- v2.17（2020 年 3 月发布）正式加入隔离性，代价是 CPU、内存和查询延迟略有上升，多数场景感知不到。
- v2.17 发布后曾出现性能大幅回退的报告，但那是另一个问题，已在 v2.17.1 修复。

## 导读

这篇文章回答的是一个极难复现的问题：为什么 `histogram_quantile` 偶尔会给出数学上不可能的结果。根因不在查询函数，而在存储层缺少隔离性——查询可能读到混着两个抓取周期样本的快照，而累积直方图的 bucket 一旦跨周期混用，单调性就崩了。读完你会拿到一个可以本地复现的完整实验：一个随机数 target、五个并行 job、101 毫秒的抓取间隔、一条 `this_should_not_happen` 记录规则，用 v2.16.0 和 v2.17.2 各跑一遍，看这条记录规则从「每分钟都产出结果」变成「再也不产出结果」。这也是理解「为什么隔离性需要付出性能代价」的最好入口。

---

人生中确实有些场合，隔离是受欢迎的。

其中一个场合，就是 [ACID](https://en.wikipedia.org/wiki/ACID) 这个缩写里的 I。ACID 概括了维护数据库事务完整性所需的关键属性。内嵌在 Prometheus server 里的时序数据库（TSDB）已经具备 C（一致性）、D（持久性），以及——有些争议的——A（原子性）。

但直到 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-isolation-improves-queries-in-prometheus-2-17&plcmt=in-text) v2.16（含）为止，它都没有 I（隔离性）。在 Prometheus 的语境里，缺少隔离性意味着：一个与某次抓取并发执行的查询，只能看到这次抓取已写入样本中的一部分。要触发它，需要时机恰好、查询类型也恰好。而且即便触发了，影响往往也很难察觉。

但有时候，它会带来非常诡异的结果。而由于原因既难找又难懂，一旦真的撞上，可能会伤得很重。

最常见的问题与直方图有关。[`histogram_quantile`](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile) 函数会遍历一个直方图的各个 bucket，如果其中一些 bucket 来自本次抓取、另一些来自上一次抓取，它就会被严重带偏。

你可能从我[上一篇博客](https://grafana.com/blog/2020/04/14/how-histograms-changed-the-game-for-monitoring-time-series-with-prometheus/?pg=how-isolation-improves-queries-in-prometheus-2-17&plcmt=in-text)里知道，直方图是我在 Prometheus 宇宙里最喜欢的主题之一。所以，隔离性终于在 3 月发布的 2.17 版里被加入 Prometheus TSDB，让我非常兴奋。

> 💡 **译注**：这里的「隔离」不是指网络隔离或租户隔离，而是数据库术语：一个读操作要么看到某次写之前的全貌，要么看到写之后的全貌，不能看到「写了一半」的中间态。Prometheus 的写入单位是一次 scrape——一次抓取会在一个事务里追加该 target 暴露的成百上千个样本。没有隔离性时，查询在追加事务提交之前就能读到已落盘的那部分样本，于是同一个 `histogram_quantile` 里，`le` 较小的 bucket 可能已经是新值、`le` 较大的 bucket 还是旧值。由于 Prometheus 的 bucket 是累积计数、必须单调不减，这种跨周期混用会直接破坏单调性，分位数就被算到不可能的区间里去。这也是为什么症状看起来像「查询函数有 bug」，而实际根因在存储层的可见性语义。

## 背景

所有地基、背后的理论以及隔离性的初版实现，很早以前就由 [Prometheus 团队成员](https://prometheus.io/governance/#team-members) Brian Brazil 完成了。他在 [PromCon 2017](https://promcon.io/2017-munich/) 的史诗级演讲 [Staleness and Isolation in Prometheus 2.0](https://promcon.io/2017-munich/talks/staleness-in-prometheus-2-0/) 的[后半段](https://youtu.be/GcTzd2CLH7I?t=1561)里把这一切都讲清楚了。我真心建议你全神贯注地看完这个视频。它信息密度很高，但我也没法讲得比他更好。

理论从那时起并没有真正变化，不过你可能已经注意到，隔离性这个特性并没有进 v2.0。不知怎么的，[最初的 pull request](https://github.com/prometheus-junkyard/tsdb/pull/105) 被遗忘了。一年之后，另一位 Prometheus 团队成员、也是[我在 Grafana Labs 的同事](https://grafana.com/blog/2019/09/13/meet-the-grafana-labs-team-goutham-veeramachaneni/?pg=how-isolation-improves-queries-in-prometheus-2-17&plcmt=in-text) [Goutham Veeramachaneni](https://github.com/gouthamve) 在做大学课题时把它捡了起来。但[新的 PR](https://github.com/prometheus-junkyard/tsdb/pull/306) 遭遇了和上一个同样的命运。

在我追求[更好的 Prometheus 直方图](https://kccnceu20.sched.com/event/ZekL/better-histograms-for-prometheus-bjorn-rabenstein-grafana-labs)的过程中，我给了那个 PR [第三次生命](https://github.com/prometheus/prometheus/pull/6841)。原则上这活儿不多。我只是得把代码调整到适应又两年繁忙开发带来的变化，还得追掉一些 bug。但现在它终于完成了，故事有了一个圆满的结局。

但天下没有免费的午餐。隔离性是有代价的：CPU 使用率、内存使用率和查询延迟都会略微上升。在大多数场景下，你可能不会察觉到这些变化。不过，当 v2.17 发布之后[性能大幅回退的报告](https://github.com/prometheus/prometheus/issues/7048)传来时，我的心跳漏了一拍。幸运的是，那是另一个问题导致的，并且被[迅速修复](https://github.com/prometheus/prometheus/pull/7051)、以 v2.17.1 发布。

## 隔离性的影响

在自己机器上试很容易。用一个简单的环境，你就能观察到隔离性起作用（以及不起作用）的效果。

首先，你需要一个用于抓取的测试目标。如果你有可用的 Go 开发环境，可以直接跑 [prometheus/client\_golang](https://github.com/prometheus/client_golang) 里的一个示例：

```
$ GO111MODULE=on go get github.com/prometheus/client_golang/examples/random@v1.5.1
$ random
```

你可以在浏览器里（或用 `curl`）通过 URL `http://localhost:8080/metrics` 查看这个示例目标输出的指标。

现在你需要一个 Prometheus 配置文件来抓取这个测试目标。我们实际上会并行抓取它五次，为了让撞上隔离性问题更可能发生。把下面内容放进一个名为 `prometheus.yml` 的文件：

```
global:
  scrape_interval:     101ms
  evaluation_interval: 11ms

rule_files:
  - "demo-rules.yml"

scrape_configs:
  - job_name: 'example1'
    static_configs:
      - targets: ['localhost:8080']
  - job_name: 'example2'
    static_configs:
      - targets: ['localhost:8080']
  - job_name: 'example3'
    static_configs:
      - targets: ['localhost:8080']
  - job_name: 'example4'
    static_configs:
      - targets: ['localhost:8080']
  - job_name: 'example5'
    static_configs:
      - targets: ['localhost:8080']
```

注意 `scrape_interval` 和 `evaluation_interval` 这两个有点奇怪的数值。它们同样是刻意构造的，也是为了更容易撞上隔离性问题。本质上，它们让规则评估非常频繁地发生，并且发生在抓取周期的各个不同阶段。另外，这个配置引用了一个规则文件 `demo-rules.yml`。用下面的内容创建它：

```
groups:
- name: demo
  rules:
  - record: this_should_not_happen
    expr: |2
        irate(rpc_durations_histogram_seconds_bucket{le="-8.999999999999979e-05"}[1s])
      > ignoring (le)
        irate(rpc_durations_histogram_seconds_bucket{le="1.0000000000000216e-05"}[1s])
```

这条规则检查示例目标暴露的直方图里的两个 bucket。如果「时长较短」的那个 bucket 的计数高于「时长较长」的 bucket，我们就撞上了一个本不该发生的情况。（记住：Prometheus 的直方图是累积的。）推测中的原因是：由于缺少隔离性，规则评估看到的是「时长较短」bucket 的较新版本，却把它与「时长较长」bucket 的较旧版本做了比较。

你可以用最后一个尚未实现隔离性的 Prometheus 版本，也就是 v2.16.0，来验证。用你喜欢的方式，以上面创建的文件运行那个版本的 Prometheus server。用 Docker 格外简单：

```
$ docker run --net=host -v $(pwd):/etc/prometheus prom/prometheus:v2.16.0
```

让它跑几分钟，然后在内置表达式浏览器的 *Graph* tab 里执行查询 `sum(count_over_time(this_should_not_happen[1m]))`。你会看到类似下面的结果（原文此处配有一张截图：查询曲线在 1 以上反复出现峰值）。

这条查询统计的是：每分钟内 `this_should_not_happen` 的评估产生了结果的次数。

现在换成 v2.17，再试同样的事情：

```
$ docker run --net=host -v $(pwd):/etc/prometheus prom/prometheus:v2.17.2
```

想跑多久就跑多久。上面那条同样的查询，结果将始终是下面这样（原文此处配有一张截图：图表中没有任何数据点）。

本不该发生的事，不再发生了。任务完成！

---

![同一条记录规则在 v2.16 与 v2.17 下的差别：缺少隔离性时查询会读到跨两次抓取的桶计数，桶的单调性被打破，`this_should_not_happen` 便有了值。](/images/posts/grafana/406-how-isolation-improves-queries-in-prometheus-2-17/01-isolation-compare.svg)

## 总结

- **隔离性修的是「可见性」，不是「正确性算法」**：`histogram_quantile` 本身没问题，问题是它可能拿到一份由两个抓取周期拼起来的快照。
- **症状具有极强的迷惑性**：结果只在「时机恰好 + 查询恰好遍历多个 bucket」时出错，日常看板大多碰不到，一旦碰到就像随机 bug。
- **升级的收益主要在直方图场景**：单值 gauge、counter 的查询几乎感受不到差异；累积直方图（尤其是 `histogram_quantile`）是最大的受益者。
- **代价真实但通常可忽略**：CPU、内存与查询延迟都会略微上升；如果升级后确实看到明显回退，先确认是不是撞上了别的已知问题（v2.17 的那次回退由 v2.17.1 修复）。
- **复现方法值得留着**：用 101ms 抓取、11ms 评估间隔、五个并行 job 加一条违反单调性的记录规则，是一套可复用的「存储层并发语义」验证脚手架。
- 一句话：v2.17 让 Prometheus 的查询第一次能「看到完整的抓取」，代价是几个百分点的资源开销。
