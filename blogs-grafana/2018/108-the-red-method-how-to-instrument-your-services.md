# RED 方法：如何为你的服务做指标埋点

> 原文标题：The RED Method: How to Instrument Your Services
> 原文链接：https://grafana.com/blog/the-red-method-how-to-instrument-your-services/
> 发布日期：2018-08-03

---

## 核心要点

- RED 方法由 Tom Wilkie 在 2015 年提出，只要求每个服务暴露三个指标：**Rate**（每秒请求数）、**Errors**（失败请求数）、**Duration**（请求耗时分布）。
- USE 方法（Utilization / Saturation / Errors）面向硬件与内核资源，套到服务上不成立；内存这类资源连「使用率」「错误数」怎么定义都说不清。
- RED 的价值不在指标本身，而在**一致性**：所有服务都用同一套视图，运维团队才能规模化值班，也才能让人为自己没写过的代码 on-call。
- RED 是用户体验的良好代理：错误率高就是用户在报错，Duration 高就是站点慢，因此它天然适合做告警和 SLA 度量。
- Four Golden Signals 出自 Google SRE 书，等于 RED 加一个 Saturation；饱和度可以用 kube-state-metrics 采到的 CPU 用量与 quota 之比来近似。
- USE 与 RED 不是二选一：RED 关心用户的幸福，USE 关心机器的幸福，是同一系统的两个视角。

## 导读

这篇是 Tom Wilkie 在 GrafanaCon EU 2018 演讲的整理稿，回答的是一个很实际的问题：微服务架构里，到底该给每个服务埋哪些指标才算「够用」。他的答案是只要三个——请求速率、错误数、耗时。文章先用 USE 方法做反例，说明为什么从硬件监控借来的 checklist 套不到服务上；再解释 RED 为什么能让人敢为陌生代码值班；最后把 RED 与 Google SRE 的 Four Golden Signals 对齐，指出后者就是 RED 加一个饱和度。读完你能立刻给自己的服务定下三条指标，也能判断什么时候还需要回头用 USE 看机器。

---

> 原文作者：Tom Wilkie（Grafana Labs）

今年三月在 [GrafanaCon EU](https://www.grafanacon.org/2018/) 上，我们很高兴介绍了 Grafana Labs 最新加入的团队成员之一 Tom Wilkie——他随着 [Kausal 的收购](https://kausal.co/blog/grafana-labs-to-acquire-kausal/)加入，担任产品副总裁。

而且他带了礼物来：他那场广受欢迎的演讲，讲的是他在 2015 年创造的、用于监控微服务的 RED 方法。

#### USE 方法

演讲中 Tom 先过了一遍 USE 埋点方法，它由 [Brendan Gregg](http://www.brendangregg.com/usemethod.html) 推广开来：

**对每一种资源，监控：**

- Utilization（使用率：资源处于忙碌状态的时间百分比）
- Saturation（饱和度：资源还有多少工作要做，通常指队列长度）
- Errors（错误：错误事件的计数）

「这是一种把每样东西都过一遍的清单式做法，」他说，「它帮你意识到自己不知道什么。」但他同时指出，这个方法虽然有用，却有些抽象。比如把它套到内存上就很难。「内存的使用率很微妙。它到底是什么？缓存算不算进使用率？」他说，「内存的饱和度也挺怪的……而什么算内存错误？在 Linux 上又该怎么计数？」

### RED 方法

接着 Tom 转向他自己的 RED 方法，这是他的一位新同事问他「你的监控哲学是什么」之后创造出来的。「USE 方法其实并不适用于服务；它适用于硬件、网络、磁盘这类东西，」Tom 说，「我们真的很想要一套面向微服务的监控哲学，于是就想出了 RED 方法。」

**对每一种资源，监控：**

- Rate（速率：每秒的请求数）
- Errors（错误：这些请求中失败的数目）
- Duration（耗时：这些请求花费的时间）

（可看他的[演讲幻灯片](/files/grafanacon_eu_2018/Tom_Wilkie_GrafanaCon_EU_2018.pdf?pg=the-red-method-how-to-instrument-your-services&plcmt=in-text)，讲的是 RED 方法在 [Prometheus](/oss/prometheus/?pg=the-red-method-how-to-instrument-your-services&plcmt=in-text) 上的实现）

「每个人都应该了解错误率、请求速率，以及这些请求时延的某种分布，」Tom 解释道，「你为架构里的每一个服务都建这套模型，就能得到架构运行状况的一个漂亮而一致的视图。给服务之间带来这种一致性，能让你的运维团队可扩展，也能让你安排人去为不是他们写的代码值班。」

他还指出，「RED 方法是衡量客户有多满意的一个很好的代理指标。如果错误率高，那基本会传导到用户那里，他们会看到页面加载错误。如果耗时高，你的网站就是慢。所以这些指标非常适合用来构建有意义的告警、度量你的 SLA。」

> 💡 **译注**：RED 里最容易被误读的是 Duration。它不是「平均耗时」，Tom 说的原话是「some distribution of latency」——因为平均值会把长尾藏起来：一个服务 99% 的请求 20ms、1% 的请求 3s，平均耗时看上去仍然健康，但真实挨骂的是那 1% 的用户。所以落地时应该对 Duration 采直方图（histogram）或 summary，再用 `histogram_quantile` 之类的查询看 p50/p90/p99，而不是只留一个 `_sum / _count` 的平均值。同理，Rate 与 Errors 要保证分子分母来自同一批请求，否则算出来的错误率会在流量突增时失真。

下图对比两种方法的关注对象与落点：

{{< figure src="/images/posts/grafana/108-the-red-method-how-to-instrument-your-services/01-compare.svg" caption="USE 面向资源、指标抽象难落地；RED 面向服务、三指标一致可复制，这是它适合做跨团队标准的根本原因。" >}}

#### Four Golden Signals（四大黄金信号）

最后 Tom 看了第三种方法：来自 [Google SRE 书](https://landing.google.com/sre/book.html)的 Four Golden Signals。

**对每一个服务，监控：**

- Latency（时延：服务一个请求所花的时间）
- Traffic（流量：系统承担了多少需求）
- Errors（错误：失败请求的比率）
- Saturation（饱和度：你的服务有多「满」）

这基本上和 RED 方法一样，只是多了饱和度。他解释了一种度量饱和度的做法：「用 [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics)——你在 Kubernetes 集群上跑的一个小任务，它抓取 Kubernetes API，导出关于 job、service、pod 等等的很有意思的元数据——你可以把一个服务正在使用的 CPU 量跟它的 quota 做比较。也就是它应该用多少、或者它被允许用多少，作为一个 1 到 0 之间的比例。这就给了你一个衡量服务有多『满』的指标，至少是某种代理。这非常有用，因为你可以据此建一个告警。」

下图给出从用户体验一路落到机器资源的三层视图，以及每层该采集什么：

{{< figure src="/images/posts/grafana/108-the-red-method-how-to-instrument-your-services/02-layers.svg" caption="从上到下依次是 SLO/告警、RED、加饱和度的 Four Golden Signals、以及面向硬件的 USE；越往下越接近机器，也越不适合直接对用户承诺。" >}}

#### 同一枚硬币的两面

Tom 建议把 USE 和 RED 方法一起用。「RED 方法关心的是你的用户、他们开不开心，」Tom 说，「而 USE 方法关心的是你的机器、它们开不开心。这其实只是同一个系统的两个不同视角。它们是互补的。」

在下面的视频里看 Tom 的完整演讲。

#### 视频：RED 方法——如何为你的服务做指标埋点

## 总结

- 三个指标、覆盖所有服务，比每个服务各埋十个指标更有价值——RED 的真正产出是「一致」，不是「全面」。
- USE 不是被 RED 取代，而是分工：服务层用 RED 定位「用户受影响了吗」，资源层用 USE 定位「机器哪里卡住了」。
- Duration 必须按分布采集，只留平均值等于主动放弃了对长尾的可见性。
- Saturation 是唯一需要额外数据源的信号，依赖 kube-state-metrics 这类能拿到 quota 的组件；没有它，Four Golden Signals 就退化成 RED。
- 容易踩的坑：把 RED 套到批处理、消息队列这类「没有请求」的组件上。这类组件的等价物是「入队速率 / 处理失败数 / 端到端延迟」，名字可以沿用，但语义要重新定义。
