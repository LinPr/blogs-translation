# Grafana Labs 在 KubeCon：Loki 迈向 GA

> 原文标题：Grafana Labs at KubeCon: Loki’s March Toward GA
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-lokis-march-toward-ga/
> 发布日期：2019-05-24

---

## 核心要点

- Loki 不建全文倒排索引，只对每条 stream 的 label 建索引；开发环境每周摄入 >10TB 日志，索引只有约 500MB，小四个数量级以上。
- 日志正文按块压缩，压缩比最高约 10 倍，这让系统更容易水平扩展、也更容易运维。
- 数据模型与 Prometheus 完全一致，只是把值的 float64 换成字节；采集端 Promtail 复用 Prometheus 代码基做服务发现与 relabel，因此指标与日志能按同一套 label 无缝切换。
- 同一个二进制既能单进程跑在笔记本上（离线可用），也能多机部署成集群，用一致性哈希 + Dynamo 风格复制 + 本地磁盘。
- Grafana Cloud 里的托管 Loki 走微服务架构：读写路径分离、每层都有缓存、chunk 存 GCS、索引存 Bigtable，且存储后端可插拔到 S3、Azure、MinIO。
- 下一步是 LogQL，目标是能把 Prometheus 查询与日志查询合成一个指标，从而直接基于原始日志流做告警。

## 导读

这是 Tom Wilkie 在 KubeCon + CloudNativeCon EU 上关于 Loki 的演讲回顾，回答一个很具体的问题：既然 Splunk、Elasticsearch 已经能做日志搜索，为什么还要再做一个日志系统。答案藏在索引成本里——全文倒排索引的规模与数据量同阶，而 Loki 只索引 label，索引能小四个数量级。文章依次讲了数据模型、与 Prometheus 的对齐方式、单二进制与微服务两种部署形态，以及 LogQL 的方向。读完你能理解「无索引日志聚合」这套取舍的边界：它换来可运维性与成本，代价是放弃复杂检索。

---

在本周的 KubeCon + CloudNativeCon EU 上，Grafana Labs 产品 VP Tom Wilkie 做了一场关于 Loki 的演讲。Loki 是一个受 Prometheus 启发的服务，[在 Grafana 里原生优化了日志的搜索、聚合与探索](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=grafana-labs-at-kubecon-lokis-march-toward-ga&plcmt=in-text)。如果你错过了，这里是回顾。

Wilkie 的演讲概述了 Grafana Labs 为什么以及如何构建 Loki，以及团队做进去的功能与架构。我们的原则是公开开发项目，所以[设计文档](https://docs.google.com/document/d/11tjK_lvp1-SVsFZjgOTr1vV3-q6vBAsZYIQ5ZeYBkyM/view#heading=h.5xmknwtxwpne)从开发伊始就公开可访问。Loki 于去年十二月在 KubeCon 北美站发布；项目现在在 [GitHub 上有 6000 多颗星](https://github.com/grafana/loki)。

「Loki 是我们水平可扩展、高可用、多租户的日志聚合系统，」Wilkie 说。「我们试着让 Loki 尽量接近你用 Prometheus 处理指标时的那套体验，只不过对象换成日志。」

以下是主要特性：

## 简单且运行成本低

现有的日志聚合系统都用倒排索引。它们把每一行日志拿过来，切分成 token，然后为每一个 token 插入一条元组。对一条消息或一行日志里的所有字段都建索引，有一个很大的好处：搜索非常快。

「Google 在互联网上做搜索就是这么做的，所以这是非常成熟的技术，」Wilkie 说。

但倒排索引极难扩展。索引的规模与摄入的数据量同阶。「倒排索引的另一个问题是，你要么把所有写入发到所有节点，要么把所有读取发到集群里所有节点，这让它在交互式读写两方面都难以扩展，」Wilkie 说。

于是团队采用了另一种数据模型。「我们为数据库里每条 stream 维护一系列 tag，就像一袋键值对，」Wilkie 说。「stream 本身不建索引。这意味着我们用来存 tag 的索引要小得多。在我们的开发环境里，每周摄入 >10TB，但索引大约只有 ~500MB。小了四个数量级以上。」

数据被分组成块，压缩比最高可达 10 倍。这个模型让系统扩展与运维都容易得多。而且，「通过使用这些 tag、并且从与我们 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-labs-at-kubecon-lokis-march-toward-ga&plcmt=in-text) 指标相同的地方取这些 tag，指标与日志之间的切换变得非常容易，」Wilkie 说。

![两种索引模型的差别不在「能不能搜」，而在「索引跟不跟着数据量一起涨」：倒排索引随每一行日志膨胀，Loki 只索引 label，索引规模由 label 组合数决定，与日志行数无关。](/images/posts/grafana/197-grafana-labs-at-kubecon-lokis-march-toward-ga/01-compare.svg)

## 与现有可观测性栈集成

想象一下你值班时收到一条告警会发生什么。要定位问题，得走好几步、跨好几个系统。

*（图：告警）*

「如你所见，我们不得不用了五个不同的系统。如果把 Slack 或 PagerDuty 以及每一步都算上，你还得在它们之间手工翻译，」Wilkie 说。「在整条流程里保持上下文连贯非常困难，这就是我们想解决的问题。」

Prometheus 的数据模型相对简单。「如果你想做一次查询，通常是指定一组针对 label 的匹配条件，这会选出一些时间序列，然后你对它们做 rate、聚合、百分比或数学运算，做任何你需要做的事，把原始数据变成你在 dashboard 上展示的信息，」Wilkie 说。

为了拿到这些 label，Prometheus server 会与 Kubernetes API server 通信，问它：你的对象模型里有哪些 service、哪些 pod、哪些 deployment、哪些对象？然后你对返回的这些对象套一组规则，这叫 relabeling 规则。

「如果你只是把服务名放进 job name 里，很容易不小心把 dev 和 prod 环境聚合到一起，」Wilkie 说。「我们做的 relabeling 之一就是把 namespace 名放进 job name，这样就避免了那个错误。」

Loki 里做的是同一件事。「Loki 的数据模型与 Prometheus 的数据模型完全相同，只是把原来的值从 float64 换成了字节，」Wilkie 说。「然后为了采集这些值，我们用 Prometheus 的代码基，把它嵌进一个我们叫做 Promtail 的 job 里。它会去和 Kubernetes API server 通信，收集一列 target，对它们做 relabel 让它们保持一致。这样你就能对某个服务非常轻松快速地在指标与日志之间切换。」

想了解更多 Loki 如何关联指标与日志——以及如何帮你省钱——请看[这篇博客](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/?pg=grafana-labs-at-kubecon-lokis-march-toward-ga&plcmt=in-text)。

> 💡 **译注**：这里说的「数据模型完全相同，只是把 float64 换成字节」值得停一下。Prometheus 里一条时间序列的身份由「指标名 + 一组 label」确定，值随时间变化；Loki 里一条 stream 的身份同样由一组 label 确定，值是「按时间排好序的日志块」。因此两边可以用同一套 label 选择器（`{namespace="prod", job="api"}`）表达「我要看哪个对象的数据」，这也是 Grafana 里能在同一屏从指标跳到日志、反过来也能跳的根本原因。代价是：label 组合的基数决定 stream 数量，把用户 ID、请求 ID 这类高基数字段塞进 label 会让 stream 爆炸——这是 Loki 最常见的使用误区，也是它后来引入结构化元数据与 cardinality 限制的直接原因。

## 云原生与「飞行模式」

对经常出差的开发者来说，能在一个不需要联网的技术上工作是个很大的加分项。「我真的很希望 Loki 是那种我在断网时也能在笔记本上开发的东西，」Wilkie 说。

于是团队把 Loki 做成单个二进制，可以作为单个进程运行。

「你可以把日志存在磁盘上，」他说。「当然，我笔记本的存储有限。你的单台服务器和数据中心的存储也有限，所以我们需要让它能扩展。因此，同一个二进制、同一套技术，可以扩展出去。」

方案是：把它装到多台服务器上。在所有你想采集日志的客户端上装 Promtail，「它会收集这些日志并发到你的 Loki 集群。它用的是大家应该都熟悉的技术——分布式哈希、Dynamo 风格的复制——来实现这一点，然后可以使用本地磁盘。」

Grafana Labs 也提供 Loki 的托管版本，那个用的是微服务架构。按设计，Loki [既能作为微服务运行，也能作为单体运行](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/?pg=grafana-labs-at-kubecon-lokis-march-toward-ga&plcmt=in-text)。

「我们有微服务架构，几乎把每一个服务都拆成了独立功能，读写路径是分开的，」Wilkie 说。「我们在每一层都有缓存，而且我们跑 Grafana Cloud 时不喜欢用本地存储，我们喜欢用云存储。所以在 Grafana Cloud 里，我们用 Bigtable 和 GCS 存 chunk。Bigtable 存索引，chunk 进 GCS。当然，这些都是可插拔的，所以你可以在 Amazon、Azure、MinIO 上跑。这些都支持。」

构建 Loki 时，「我们采用了云原生的所有最佳实践，」Wilkie 说。「我们把它容器化，让它 Kubernetes 原生，用了云存储，让它能在云上以极大规模运行。」

## 接下来做什么

团队正在做 LogQL，一种类似 PromQL 的查询语言。（看看[设计文档](https://docs.google.com/document/d/1DAzwoZF0yD4oFSFcUlRcGG0Ent2myAlFr_lZc6es3fs/edit)。）

「我们听过所有用过 Loki 早期版本的人的反馈，我们要给 Loki 加上告警，让你能直接基于原始日志流做告警，」Wilkie 说。「我们大概会用 LogQL 来做这件事。我们希望 LogQL 能让你把 Prometheus 查询和日志查询合成单个指标，并从日志里提取指标。这是基于日志构建告警的好办法。」

## 总结

- 核心取舍是「不索引正文」：索引规模由 label 组合数决定而不是日志行数，开发环境 10TB/周仅约 500MB 索引，代价是失去全文检索级别的查询能力。
- 与 Prometheus 共用数据模型与 relabel 逻辑，是从指标切到日志、再切回来的前提；Promtail 复用 Prometheus 代码基正是为此。
- 部署形态上单二进制与微服务共用同一套技术，笔记本、单机、集群与 Grafana Cloud 之间不需要换概念。
- 存储后端可插拔（GCS/Bigtable、S3、Azure、MinIO），本地磁盘适合单机，云存储适合托管大规模。
- 常见坑：把高基数字段（用户 ID、请求 ID）放进 label 会让 stream 数量爆炸，索引也会随之变大，反而丢掉了 Loki 最核心的成本优势。
- 方向是 LogQL 与基于日志的告警：让「日志里提取的指标」与 Prometheus 指标能在同一条查询里相加。
