# 视频：如何上手 Grafana Phlare 做持续剖析

> 原文标题：Watch: How to get started with Grafana Phlare for continuous profiling
> 原文链接：https://grafana.com/blog/watch-how-to-get-started-with-grafana-phlare-for-continuous-profiling/
> 发布日期：2022-11-15

---

## 核心要点

- Grafana Phlare 是在 2022 年 11 月初的 ObservabilityCON 上发布的开源持续剖析系统，定位为指标、日志、追踪之后的「可观测性第四支柱」。
- Phlare 抓取 `pprof` 格式的 profile，并复用 Prometheus 的**服务发现**，因此沿用 Mimir / Prometheus / Loki 的配置就能得到相同的标签，便于跨信号关联。
- 数据最终落在对象存储上做长期保留，查询入口是 Grafana 的 Phlare 数据源。
- 查询分两步：先选 profile 类型（不同类型从不混合），再用与 Prometheus 指标选择器相同（但没有指标名）的语法选 job。
- 火焰图里有两个关键口径：**self** 是函数自身耗时，**total** 是 self 加上所有子调用的耗时。
- 定位复制集里「某一台明显更高」的实例，是这套工具最实用的排查路径之一。

## 导读

Phlare 是 Grafana 在 2022 年推出的持续剖析数据库，这篇是配套视频教程的图文记录。Cyril Tovena 从「Phlare 怎么工作」讲到「怎么在本地 docker-compose 里跑起来」，再到「怎么在 Grafana 里用火焰图和 Top 表格把 CPU 热点读出来」。读完你会知道 profile 数据从被 scrape 到落对象存储再到可视化这条链路，以及读火焰图时 self / total 这两个口径到底差在哪。

---

11 月初 [ObservabilityCON](https://grafana.com/blog/2022/11/02/observabilitycon-2022-announcements?pg=watch-how-to-get-started-with-grafana-phlare-for-continuous-profiling&plcmt=in-text) 上的一大新闻是 [Grafana Phlare](https://grafana.com/oss/phlare/?pg=watch-how-to-get-started-with-grafana-phlare-for-continuous-profiling&plcmt=in-text) 的发布。[Phlare](https://grafana.com/oss/phlare/?pg=blog&plcmt=body-txt) 是一个开源、可水平扩展、高可用、多租户的持续剖析聚合系统。持续剖析被称为继指标、日志和追踪之后的可观测性第四支柱。

Phlare 的想法起源于 Grafana Labs 的一次全公司 hackathon。我们当时开始研究持续剖析，是为了理解支撑 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的那些软件自身的性能，包括 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)、[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 和 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)。你也可以用它来理解*你自己的*应用的资源占用，从而优化性能与成本。

在一段新的[视频教程](https://www.youtube.com/watch?v=ORINvZAurIY)中，Grafana Labs 首席工程师 Cyril Tovena 演示了如何上手使用 Phlare，并介绍了几个可视化特性。（另外还有一篇文字教程，讲[如何启动单个 Phlare 进程](https://grafana.com/docs/phlare/latest/operators-guide/get-started/?pg=blog&plcmt=body-txt)。）

「Phlare 的构建思路和 Grafana Loki、Grafana Tempo、Grafana Mimir 一脉相承，」他说，「所以如果你已经用过这几个项目，会觉得非常顺手。」

## Grafana Phlare 是如何工作的

Cyril 先解释 Phlare 的基本原理。「Phlare 会抓取 `pprof` 格式的 profile，」他说，「而且它使用和 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 相同的服务发现——这意味着如果你用给 Mimir、Prometheus 或 Loki 的同一份配置来配置 Phlare，你的 profile 上最终会带上相同的标签，从而能非常容易地在这些不同的信号之间做关联。」

你的 profile 最终会存到对象存储上以便长期保留，之后可以通过 Grafana 查询。要改善应用性能，你先看清问题在哪、该优化什么，然后迭代。「接着你看收益如何，再试一次，」他说，「然后再迭代一次。」

下图是这条链路的全貌：

![Phlare 的 profile 数据流：应用以 pprof 格式暴露 profile，Phlare 用 Prometheus 服务发现抓取并打标签，写入对象存储长期保留，最后由 Grafana 的 Phlare 数据源查询展示。](/images/posts/grafana/1054-watch-how-to-get-started-with-grafana-phlare-for-continuous-profiling/01-profile-pipeline.svg)

## 上手准备

开始之前，你必须装好 [docker-compose 和 docker](https://docs.docker.com/get-docker/)。他还建议克隆 Grafana Phlare 的 GitHub 仓库，然后进入 [tools/docker-compose 目录](https://github.com/grafana/phlare/tree/main/tools/docker-compose)，找到复现他演示所需的文件。

## Grafana Phlare 演示

接着 Cyril 走读 docker-compose 文件，说明演示从哪里启动、如何工作。他跑了两个服务：Grafana Phlare 和 Grafana（用来可视化 Phlare 的数据）。等 Phlare 开始同步并抓取 Phlare 与 Grafana 自身之后，他在本地访问 Grafana，展示了 [Phlare 数据源](https://grafana.com/docs/grafana/next/datasources/phlare/?pg=blog&plcmt=body-txt)是如何被自动 provision 出来的。

他解释说，在 Phlare 里——或者说在做剖析时通常如此——你必须先选一个 **profile 类型**，不同类型的 profile 从不会被混合在一起。选择 profile 所用的语言和 Prometheus 选择指标时一样（只是没有指标名），也和 Loki 选择日志流时一样。

选好 job（在演示里选项是 Phlare 或 Grafana）之后，Cyril 运行查询，Graph 面板显示出 CPU 使用率随时间的变化。「这是所有聚合后的 profile 随时间的总和，」他说。你可以在这个时间窗口上继续下钻，用 **Flame graph**（火焰图）或 **Top table**（Top 表格）单独查看，或者用分屏同时看。

> 💡 **译注**：为什么必须先选 profile 类型？因为 CPU、内存分配、goroutine、锁竞争这些 profile 的**采样口径和栈的含义完全不同**——CPU profile 的每个样本代表「此刻正在执行的栈」，而内存 profile 的样本代表「这次分配发生的栈」。把它们混在一张图里求和,数字就没有物理意义了。Phlare 强制先选类型，本质是在保护「聚合后的数字仍然可解释」这条底线；而选择器语法与 Prometheus 保持一致，是为了让标签（job、instance、namespace）能跨信号对齐。

**[Flame graph](https://grafana.com/docs/grafana/next/panels-visualizations/visualizations/flame-graph/?pg=blog&plcmt=body-txt)** 展示的是按调用栈聚合后的结果。一条竖线代表一个调用栈，它显示「导致 CPU 消耗的这一串函数调用」，他解释道。点击其中一条线，面板会切到另一个视图，让你既能看到调用到当前函数的那些函数，也能看到当前函数正在调用的那些函数。

「这里有『self』和『total』两个概念，」他解释说，「self 是只花在这个函数本身的时间，total 则是 self 加上它所有子调用的时间。」

在 **Top table** 视图里，符号列表可以按 self 排序。降序排列后，很容易看出 self 最高的函数（而不是它调用的子函数）。列表也可以按 total 排序，从而看出哪个函数是所有调用链的源头。

点击 **Both** 视图，然后从列表里选一个函数，就能看到这个函数在火焰图里的位置。

演示最后，Cyril 讲了如何切换直方图，以便看出多个应用之间的差异。「如果你有一个副本数非常高的 replica set，你就能看出是不是其中某一部分比其他的更高，」他说——而那正是开始挖应用问题所在的好起点。

## 进一步了解 Grafana Phlare

关于部署 Phlare 的多种方式，见 [Grafana Phlare 部署模式](https://grafana.com/docs/phlare/latest/operators-guide/architecture/deployment-modes/?pg=blog&plcmt=body-txt)。

试用 [Grafana Phlare](https://github.com/grafana/phlare)，阅读 [Grafana Phlare 文档](https://grafana.com/docs/phlare/latest/?pg=blog&plcmt=body-txt)了解如何上手，然后告诉我们你的想法！你可以在 Phlare 的 GitHub 仓库里[提一个 issue](https://github.com/grafana/phlare/issues/new/choose)，或者到 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=watch-how-to-get-started-with-grafana-phlare-for-continuous-profiling&plcmt=in-text) 的 #phlare 频道参与讨论。

---

## 总结

- **Phlare 复用 LGTM 的既有约定**：pprof 抓取、Prometheus 服务发现、对象存储长期保留、Grafana 查询。熟悉 Loki/Tempo/Mimir 的人几乎没有学习成本，这也让 profile 与 metrics/logs/traces 天然共享标签。
- **profile 类型不可混合**是设计约束而非限制：不同信号的样本语义不同，混算会失去可解释性。
- **读火焰图先分清 self 与 total**：找「自身耗时大户」看 self，找「调用链源头」看 total；点击栈线可以在调用者与被调用者之间双向游走。
- **最实用的排查姿势**是从「聚合视图看异常实例」开始——在副本集里找那个明显偏高的实例，再下钻到函数。
- 一句话：Phlare 把持续剖析从「一次性采样的调试工具」变成了「可以长期留存的第四类时序数据」。
