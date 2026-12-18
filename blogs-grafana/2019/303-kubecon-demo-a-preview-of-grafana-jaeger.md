# KubeCon 演示：Grafana 与 Jaeger 集成预览

> 原文标题：KubeCon Demo: A Preview of Grafana & Jaeger
> 原文链接：https://grafana.com/blog/kubecon-demo-a-preview-of-grafana-jaeger/
> 发布日期：2019-11-23

---

## 核心要点

- Grafana 在 KubeCon + CloudNativeCon 圣地亚哥站演示了「分布式追踪数据源」这一未来功能，把 tracing 补进原本只有 metrics 和 logs 的并排视图。
- 演示环境是一个三层应用：负载均衡、应用层和一个「数据库」；应用层出现周期性错误，从 panel 下钻到 Explore 看日志再跳到 Jaeger 链路。
- 指标与日志的关联不是靠猜，而是让 Prometheus 数据源和 Loki 数据源共用同一套 relabeling 规则，从配置层面保证两边标签一致。
- 日志到链路的跳转靠应用统一打印 trace ID，Explore 的日志查看器解析出该字段后生成链接；Loki 的 derived fields 从 Grafana v6.5 beta 起就支持配置这类外链。
- 当时 Jaeger 是用 iframe 嵌进来的，属于「意图声明」；长期目标是在 Grafana 内原生渲染 trace，并支持 Jaeger 之外的追踪系统。

## 导读

这是 2019 年 KubeCon 展台上的一段演示记录，回答的问题是：Grafana 只有 metrics 和 logs 时，排障链路在哪一步断掉，以及补上 tracing 之后怎么把三者串起来。结论并不是「我们又接了一个数据源」，而是「关联必须由元数据保证」——标签规则共享决定 metrics/logs 能对上，trace ID 的规范打印决定 logs/traces 能对上。读完之后你能理解当时这套演示的技术支点在哪，也能看出哪些是已经落地的能力（derived fields 的外链）、哪些还只是分支上的实验代码。

---

这周在圣地亚哥的 KubeCon + CloudNativeCon 上，我们在 Grafana Labs 的展台演示了 Grafana 的一个未来功能：分布式追踪数据源。到目前为止，Grafana 一直在把 metrics 和 logs 汇聚到一起，在同一块屏幕上并排查看。现在我们加上了 tracing——对 Grafana 里更完整的可观测性来说，这正是一直缺失的那块拼图。

在演示里，我们给一个简单的三层演示应用做了个 dashboard：一个负载均衡、一个应用层，还有一个「数据库」。在这块 dashboard 上可以看到应用层有周期性出现的错误。我们切到 [Grafana Explore](https://grafana.com/docs/features/explore/?pg=kubecon-demo-a-preview-of-grafana-jaeger&plcmt=in-text) 区域，从这里转向查看该应用的日志。从日志里可以看到，Grafana 能够把日志行中的字段解析出来，并把特定字段链接到别的应用——在这个例子里，就是把 trace ID 链接到 [Jaeger](https://github.com/jaegertracing/jaeger)。

metrics、logs、traces 之间之所以能无缝切换，靠的是遥测数据自带的元数据：在上面这个例子里，应用的 metrics 来自一个 [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-demo-a-preview-of-grafana-jaeger&plcmt=in-text) 数据源，而这个数据源使用的一组 relabeling 规则与我们的日志聚合系统 [Loki](https://github.com/grafana/loki) 数据源共享。正是这种配置上的共享，从机制上保证了 metrics/logs 可以相互关联。

> 💡 **译注**：这里的关键是「关联键必须由写入侧保证一致」。Prometheus 的 relabeling 决定了一条 series 最终带哪些标签（比如 `job`、`namespace`、`pod`），Loki 也有自己的 label 配置；两边如果各自维护一套命名，查询时就只能靠字符串拼凑去猜对应关系。共享同一份规则，等于把「对得上」这件事从运维纪律变成了系统约束。

![演示的核心是这条下钻链：metrics 定位到出错的层级，logs 给出具体日志行，trace ID 把日志接到那条分布式链路上；每一跳的关联键都由写入侧保证一致。](/images/posts/grafana/303-kubecon-demo-a-preview-of-grafana-jaeger/01-flow.svg)

从 logs 跳到 traces，则是靠应用始终一致地记录 trace ID 实现的。这些 ID 能被 Explore 的日志查看器解析出来，并转成可点击的链接以查看更详细的信息。在上面那段演示里，它是一个指向实验性 Jaeger 数据源的内部链接，而且只在该分支上可用。从 Loki 匹配到的模式生成外部链接这件事，从 Grafana v6.5 beta 起就已经可行了。在 Loki 数据源配置里新增了一个关于 derived fields 的小节，可以在其中创建用于外部链接的模式。

> 💡 **译注**：derived fields（派生字段）的思路是「在查询结果上做一次正则抽取，再把抽到的值代入链接模板」。它不需要改动日志本身，也不需要额外的存储，代价是正则要在查询时对每条日志执行，模式写得太宽会拖慢日志浏览。

实验性的 Jaeger 数据源还带了一个 trace 选择器：先列出各个服务，再展开成各自的操作（operation），然后显示最近的十条 trace。我们加这个功能，是为了让你在没有 trace ID、不是直接从 Explore 进来的情况下，也能快速浏览 trace。

对 Grafana 的这些改动基本还处于进行中的状态；你可以跟进[这个 PR](https://github.com/grafana/grafana/pull/20297)。

这次演示是一份意图声明：目前我们只是把 Jaeger UI 嵌在一个 iframe 里，但将来我们要让 Grafana 能够原生地可视化 trace。我们也想把 Grafana 的「大帐篷」（big tent）理念用在这里——尽管现在的演示只针对 Jaeger，未来我们希望支持其他的分布式追踪系统。

包含 Jaeger 数据源的那个实验分支里还有一个 [Docker compose 文件](https://github.com/grafana/grafana/tree/23ca0a96875121ad5a602ff49ebdb7daaf316f77/traceui)，可以让你把大部分组件一起跑起来：Grafana（该分支的实验镜像）、Loki 和 Jaeger。注意这个 compose 文件把 Loki 本身用作了 Docker 的 logging driver（[见安装说明](https://github.com/grafana/loki/blob/fd25e6d180009e3fc80642f81d07e470ba6546e9/docs/clients/docker-driver/README.md)）。

视频里用的那个演示应用，可以看这个 [GitHub 仓库](https://github.com/grafana/tns)。试试看，然后告诉我们你的想法。

## 总结

- 这次演示补的是「第三种信号」：Grafana 此前只有 metrics 和 logs 并排，加上 tracing 之后才能从一个错误 panel 一路下钻到具体那条慢请求。
- 两处关联各有各的前提：metrics↔logs 靠共享 relabeling 规则，logs↔traces 靠应用规范打印 trace ID，缺任何一半跳转都会断。
- derived fields 是当时已经可用的部分（v6.5 beta 起支持外链），Jaeger 数据源和 Explore 内的跳转则还在实验分支上，不能当成已发布能力。
- iframe 嵌入只是过渡方案，说明当时 Grafana 还没有原生的 trace 渲染与查询后端；打算落地的团队要按「实验特性」评估，别按稳定特性做容量规划。
- 演示代码的分支与环境（Loki 当 Docker logging driver）是刻意做窄的，能跑通不等于能上生产。
