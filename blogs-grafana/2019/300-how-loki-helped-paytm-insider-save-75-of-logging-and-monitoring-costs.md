# Loki 如何帮 Paytm Insider 把日志与监控成本降低 75%

> 原文标题：How Loki Helped Paytm Insider Save 75% of Logging and Monitoring Costs
> 原文链接：https://grafana.com/blog/how-loki-helped-paytm-insider-save-75-of-logging-and-monitoring-costs/
> 发布日期：2019-11-20

---

## 核心要点

- Paytm Insider 用 Loki + Promtail + Grafana 替换原有 ELK 日志链路，日志与监控栈成本下降约 75%，规模化增长时成本不再跟着线性上涨。
- 排查延迟类问题的平均耗时从约 30 分钟降到 10 分钟（多数情况更快），因为指标与日志能在同一个 dashboard 上按同一时间窗口对齐。
- 改造前的问题是「监控散落三处」：CloudWatch 管日志、Prometheus 管 Kubernetes 指标、ELK 管应用日志，同一个故障会从三个地方冒出三条告警，相关性分析基本靠人肉。
- 存储后端从默认 EBS 换成 AWS S3（存日志块）+ DynamoDB（存索引）之后，日志栈可以水平扩展，不再担心 Elasticsearch 节点 OOM 重启导致丢日志。
- 落地规模参考值：单服务每分钟 2,000 条日志、共 25 个服务；单个 Loki Pod（StatefulSet）+ Promtail（DaemonSet）。在上线后的一次售票洪峰中，Loki 零日志丢失、Prometheus 零指标丢失。

## 导读

这是一篇典型的用户案例，但它讲的问题非常具体：日志量随业务量增长时，ELK 的扩容成本会跟着一起涨，而监控数据又分散在 CloudWatch、Prometheus、ELK 三个系统里，导致「一个故障三条告警、三个 dashboard」。Paytm Insider 的解法是用 Loki 做日志的集中层，配 S3 + DynamoDB 存储，再借 Grafana 把指标和日志放到同一屏上对齐时间轴。读完你能拿到两点可复用的判断：日志系统的瓶颈究竟在「存」还是在「索引」，以及把日志和指标放到同一个时间窗口里看，对缩短排障时间到底有多大作用。

---

[Paytm Insider](https://insider.in/) 的口号是「让每一天都不那么平常」——这是印度一个很受欢迎的活动门票购买平台，其技术经理 [Hitesh Pachpor](https://www.linkedin.com/in/hitesh-pachpor/) 这么说。「这个平台是由我们内心那个粉丝驱动的，他想在线上订票时获得最省心的体验。」

所以当一场大型板球比赛或某位大牌音乐人的演唱会开票时，公司的 DevOps/SRE 团队很清楚必须为流量猛增做好准备——而这个平台平日里的访问量就已经超过 100 万次。

这家公司四年前在孟买以活动管理业务起家，现在跑着一套自建的 AWS、Kubernetes 和 Grafana 技术栈。「我们的目标是确保系统始终在线，让移动端和 Web 端的用户总能访问到平台」，DevOps 工程师 [Aayush Anand](https://www.linkedin.com/in/theaayushanand/) 说。

## 规模增长带来的挑战

但随着平台规模扩大，团队开始遇到问题。

为了排查任何影响用户体验的平台问题，「我们需要随时都有日志」，DevOps 工程师 [Piyush Baderia](https://www.linkedin.com/in/baderiapiyush/) 说。「随着规模增长，日志与监控栈的成本也随规模一起上涨，这对我们并不理想。」

其次，在那些由大促开票引起的流量尖峰期间，「日志量会指数级上升，日志丢弃率和缓冲、传输日志的耗时也随之上升」，Baderia 说。「于是可能客户正在遭遇问题，而我们既不知道，也没法好好排查。」

「日志量一高，在控制成本的前提下扩容 Elastic 集群就非常困难」，他补充道，「而且节点经常把内存耗尽，导致重启和日志丢失。」

## 监控散落各处

也许最关键的是，「我们所有的监控方案没有一个集中的地方」，Baderia 说。

团队对不同服务用了不同的监控方案。Anand 说：「AWS 环境里跑的各种应用，日志走 CloudWatch。Kubernetes 这一层我们有一套 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-loki-helped-paytm-insider-save-75-of-logging-and-monitoring-costs&plcmt=in-text) 监控，用来跟踪 Pod 用量、CPU 利用率这类指标。然后应用这一层我们用 ELK 追踪应用日志，定位 bug 和各个服务的性能瓶颈。」

结果是，「你要看问题得跑很多个不同的 dashboard」，Baderia 说。「做关联分析变得越来越难。而且我们的告警完全不集中——一个故障，我们会从三个不同的地方收到三条不同的告警，既制造噪音，也让我们更难排查。」

## 寻找集中式方案

团队意识到，他们需要一种方式「把所有日志串起来，让它们更有意义，也让我们能更快、更顺地定位生产环境里的问题」，Anand 说。

他们本来就在用 Grafana 搭配 Prometheus，于是开始探索 Loki。「我们发现用 promtail 其实可以[追踪应用日志，并把它们的指标放进同一个 dashboard](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/?pg=how-loki-helped-paytm-insider-save-75-of-logging-and-monitoring-costs&plcmt=in-text)」，Anand 说。「在 Kubernetes 上部署 Loki 再配 Grafana，对我们来说是说得通的。」

这套方案大约在 2019 年 7 月落地。「Loki 用起来和集成进我们的栈都相当容易」，Baderia 说。「它在 AWS 上自带默认的 EBS 存储，默认 Helm chart 里对资源用量等我们可能需要的东西也有不错的预估。但翻过文档和几篇博客之后，我们发现还可以用 AWS DynamoDB 存索引、用 AWS S3 作为后端存日志，这样就能尽可能水平扩展，而不用担心日志栈会不会挂掉。」

![Paytm Insider 的日志链路：Promtail 以 DaemonSet 采集每个节点的 Pod 日志并打上 label，推送到单个 Loki Pod；日志块落 S3、索引落 DynamoDB，查询与 Prometheus 指标一起在 Grafana 上按同一时间轴对齐。](/images/posts/grafana/300-how-loki-helped-paytm-insider-save-75-of-logging-and-monitoring-costs/01-flow.svg)

> 💡 **译注**：把 EBS 换成 S3 + DynamoDB 是这个案例里最容易被忽略的一步。EBS 是挂在单个节点上的块存储，容量和节点绑定，写满就得迁数据、扩副本，扩容本质上是垂直的；而 S3 是按对象追加的、容量近乎无限，DynamoDB 是按吞吐计费的键值索引，查询路径走的是 key 查找而不是扫盘。存储与索引各自独立扩展，才有了后文「用户规模在涨、监控成本不跟着涨」的结果。反过来说，这个组合也把成本结构从「持续运行的磁盘」换成了「按写入量与存储量计费」，日志量暴增时账单仍会涨，只是涨得慢、且不会因为节点 OOM 丢日志。

有了这套之后，团队开始收获收益。「一旦所有日志和指标都在同一个 dashboard 上，我们只要把应用日志的时间范围和指标对齐，就能很快看出是什么造成了 CPU 利用率尖峰」，Anand 说。「这大幅缩短了我们对各种生产问题的响应时间。我们能用比以前快得多、也聪明得多的方式，弄清是什么造成了延迟、是什么造成了应用里的 bug。」

举例来说，Paytm Insider 的某个应用曾出现响应时间变慢。「用 Loki，我们能看到这个调用花了这么多时间，但在本地跑它并不花这么多时间」，Anand 说。「于是进一步排查，我们发现是 middleware 在调用另一个 API，而那个调用更慢。」

## 相当亮眼的结果

今天，团队每个服务每分钟产生 2,000 条日志，Loki 集中了 25 个服务的日志。他们用单个 Loki Pod（以 StatefulSet 部署），Promtail 以 DaemonSet 部署。

**在用 Loki 之前，排查一个延迟问题的平均响应时间约 30 分钟。用 Loki 配合 Grafana 和 Prometheus 之后，降到了 10 分钟。「多数情况下还更短」，Baderia 说。**

**此外，通过在环境中引入 Loki，团队把日志与监控栈的成本降低了近 75%。「这对我们来说非常棒，因为现在即使用户规模在涨，我们的成本至少在这个监控与日志栈上没有跟着涨那么多」，Baderia 说。**

集中告警也省下了时间。「现在日志和指标在同一个数据源里、用同一个可视化工具，我们可以用 Grafana 做集中告警」，Baderia 说。「所有告警现在都来自一个地方，我们不用再去别处找。直接点开告警，看那段时间的指标和日志状态就行。」

而且既然监控集中了，团队就有了把基础设施性能和应用性能关联起来的手段。

## 往前看

Paytm Insider 团队正在做进一步的成本优化，并希望补充更多能力。比如他们想在 dashboard 里把 Loki 加为数据源、用 Loki 的 label 实现按 API 的监控，并把 panel 集成进自己的栈以实现水平扩展。

但即便如此，Loki 已经「对我们非常管用」，Anand 说。

「从装上 Loki 到现在，不管应用日志量多大，Loki 一次都没有挂过，也没有出过一次事故」，Baderia 补充道。

Baderia 顺口提到，就在当天平台刚经历了一次巨大的流量尖峰，因为一场印度对孟加拉国的 T20 板球赛开票了。

现在这已经不算什么事了。「非常顺利」，他说。「Loki 上一条日志都没丢，Prometheus 上一个指标都没丢。」

## 总结

- 这个案例的核心不是「换了个日志系统」，而是把「存日志」「查日志」「看指标」三件事收进同一条链路：ELK 时代索引和存储耦合在一起，扩容只能整体加机器，成本随日志量线性上涨；Loki 只索引 label、把日志块丢进对象存储，扩容点分开了。
- 选择 S3 + DynamoDB 而不是默认 EBS 是关键一步——对象存储负责容量、DynamoDB 负责索引查找，两者都按用量付费且可水平扩展，才出现「用户规模涨、监控成本不跟着涨」的结果。
- 排障时间从 30 分钟降到 10 分钟的机制值得记住：不是 Loki 查得更快，而是「省掉了在不同系统之间对齐时间窗口」的那段人工成本。
- 容易踩的坑：Loki 的优势建立在 label 设计上，label 打得太细（比如把请求 ID、用户 ID 做成 label）会让索引和流数量爆炸，反而退化成高成本系统；这个案例里按服务维度打 label，是它 25 个服务只用一个 Loki Pod 就能撑住的原因。
- 需要保留的边界：单个 Loki Pod + StatefulSet 在这个量级（每服务 2,000 行/分钟、25 个服务）够用，但这不是普适容量结论；日志量再上一个数量级时，读写路径需要拆分部署。
