# Loki 的 GA 之路：用 loki-canary 提前发现日志丢失

> 原文标题：Loki’s Path to GA: Loki-Canary Early Detection for Missing Logs
> 原文链接：https://grafana.com/blog/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/
> 发布日期：2019-07-19

---

## 核心要点

- loki-canary 是 Loki 的端到端黑盒测试：按可配置间隔写入可配置大小的日志，再经 promtail 送进 Loki，然后用 websocket 把同一批日志读回来核对。
- 判定依据是日志里写入的时间戳，据此产出三个计数器（missing / out-of-order / duplicate）以及一条「写入到读到」的延迟直方图，由 Prometheus 抓取并告警。
- websocket 在服务端被替换（例如 rollout）时会断连并漏日志，所以 canary 增加了回查逻辑，把日志分为「websocket 漏了」和「Loki 里也没有」两类报告。
- 上线规模是集群里数百个 canary 实例、每天数百万条小日志；文中一次 9:40 左右的 Loki rollout 只造成轻微延迟上升和几条 websocket 漏读，回查确认数据并未丢失。
- Loki 当时在 GitHub 上已有近 6500 stars，这篇是「Loki 的 GA 之路」系列中的一篇，系列其他文章分别讲 Docker 日志驱动与 systemd 支持、pipeline stage、查询优化。

## 导读

这篇回答一个运维里最难自证的问题：日志管道到底有没有丢数据。Loki 团队在频繁发版的过程中发现，rollout 是否平滑、有没有数据丢失，靠人看日志是看不出来的，于是把「金丝雀」这个老办法做成了常驻的黑盒测试。读完你能知道 loki-canary 的完整闭环（写、采集、存、回读、比对）、它输出的指标与告警方式，以及为什么单靠 websocket 判定不够、还要再做一次回查。

---

去年 12 月在 KubeCon 北美站发布的 [Loki](https://github.com/grafana/loki)，是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/)，它优化了存储、搜索与聚合，并让日志可以直接在 Grafana 里原生探索。Loki 既能[以微服务方式运行，也能以单体方式运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/)，还能[把日志与指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/)帮用户省钱。

不到一年，Loki 在 GitHub 上已经快有 6500 stars，并且[正在快速接近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/)。在 Grafana Labs，我们一直在努力开发让它走到 GA 的关键特性。接下来几周，我们会逐一介绍其中一些，这篇聚焦 loki-canary 项目。

开发和测试 Loki 的过程中，我们一直在不断发布新版本。rollout 时不时会出问题，日志里也会冒出告警和错误信息，而我们发现，往往说不清一次 rollout 到底是平滑完成了，还是可能丢了数据。

很明显，我们需要一种能在日志没能从应用进入 Loki 时立刻被通知到的手段——换句话说，一个全天候运行、一出问题就说话的端到端黑盒测试。借「矿井里的金丝雀」这个老说法，loki-canary 诞生了：它是 Loki 里日志缺失的早期发现机制。

它的工作方式相当直接：loki-canary 以可配置的间隔、按可配置的大小写入日志，这些日志会被 promtail 读取并发送到 Loki。同时，loki-canary 会向 Loki 建立一条 websocket 连接，实时 tail 自己写下的日志。loki-canary 产生一系列指标，由 Prometheus 抓取并据此告警。这些指标包括缺失、乱序、重复日志的计数器。此外，通过比对 canary 写进日志里的时间戳，我们还构造了一个直方图，记录日志从生成到通过 websocket 被收到的响应时间。

下图是这个闭环的形状——注意 canary 既是写入方，也是校验方：

![loki-canary 同时扮演生产者与校验者：日志经 promtail 进入 Loki 后，canary 再从 Loki 回读同一批日志，用写入的时间戳做端到端比对。](/images/posts/grafana/227-lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/01-canary-loop.svg)

在最初部署 canary 时，我们发现 websocket 连接断开期间日志可能被漏掉，而这在 rollout 期间很常见——canary 连着的那个服务端实例被替换掉了。于是我们加了一点额外功能：直接去查那些在 websocket 上没看到的日志，然后分别报告它们「只是 websocket 漏了」还是「Loki 里也彻底没有」。

现在，我们的集群里有几百个 canary，每天欢快地叫着几百万条小日志，一有问题就告诉我们。所幸我们的 canary 是数字的，不必真的牺牲性命来警告我们日志丢了。

作为替代，我们做了 dashboard 来观察 Loki 的表现：

![canary dashboard：一次 Loki rollout 期间的延迟与缺失日志计数](https://a-us.storyblok.com/f/1022730/152327df32/canary_dashboard.png)

这张快照显示的是 9:40 左右的一次 Loki rollout，它带来了轻微的延迟上升，以及几条在 websocket 连接上漏掉的日志。不过随后针对缺失日志的回查确认，这些日志实际上都安全地存进了 Loki——这次 rollout 期间没有任何日志被丢弃。

> 💡 **译注**：为什么必须用 websocket 回读，而不是直接查 Loki？因为 Loki 的写入是异步的，日志「进了 Loki」和「查询能查到」之间存在延迟窗口，直接查会把正常的写入延迟误判成丢失。canary 把两种失败模式拆开：websocket 漏读多半是服务端实例被替换导致的连接问题，回查才是判断数据是否真正落盘的依据——这也是它能用来验证 rollout 是否安全的原因。

关于 loki-canary 项目的更多信息，包括如何自己运行它，请看 loki-canary 的[文档](https://grafana.com/docs/loki/latest/operations/loki-canary)。

## 更多关于 Loki

在其他博客文章里，我们还在聚焦 Loki 的关键特性，包括 [Docker 日志驱动插件与 systemd 支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/)、[pipeline stage](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/)以及查询优化。记得回来看更多[关于 Loki 的内容](https://grafana.com/categories/loki/)。

## 总结

- loki-canary 的价值不在于「多了一个监控指标」，而在于它把「日志有没有丢」变成了可以从外部观测的布尔问题，不依赖 Loki 自身的内部状态。
- 三个计数器（missing / out-of-order / duplicate）加上一条写入到读出的延迟直方图，就足以覆盖 rollout 期间最常见的那几类故障。
- websocket 断连会天然漏读，所以必须配一次回查来做二次判定；只看 websocket 会把正常的实例替换误报成数据丢失。
- 它的部署形态很轻：几百个实例、每天几百万条日志，说明这套黑盒测试的开销远小于它替代的人工判断。
- 适用边界要清楚：canary 只能证明「canary 写的这类日志没丢」，对特定租户、特定 label 组合上的问题需要另外的措施。
