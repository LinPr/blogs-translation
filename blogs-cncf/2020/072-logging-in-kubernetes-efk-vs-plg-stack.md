# Kubernetes 日志方案：EFK 与 PLG 技术栈对比

> 原文标题：Logging in Kubernetes: EFK vs PLG Stack
> 原文链接：https://www.cncf.io/blog/2020/07/27/logging-in-kubernetes-efk-vs-plg-stack/
> 发布日期：2020-07-27
> 原文作者：Anjul Sahu（InfraCloud 解决方案架构师，原文发布于 InfraCloud blog）

---

## 核心要点

- EFK（Elasticsearch + Fluentd + Kibana）为日志**正文**建倒排索引，因此支持全文检索与相关性打分，代价是索引本身占块存储、CPU 与内存。
- PLG（Promtail + Loki + Grafana）**只索引元数据（label）**，日志正文压缩成 chunk 存进对象存储，查询时按时间范围与选择器捞出 chunk 再 grep。
- Loki 的读写路径完全解耦：写侧是 distributor → ingester → index/chunks，读侧是 querier，两侧可各自水平扩缩容。
- 多租户实现方式不同：Elasticsearch 靠「每租户一个索引 / 路由 / 字段 / 过滤器」，Loki 靠 HTTP header 里的 `X-Scope-OrgID`。
- 成本结论：需要长期保留日志时 Loki 明显更便宜；需要复杂检索、机器学习与丰富可视化时 EFK 更合适。

## 导读

这篇回答的是「Kubernetes 上做日志，到底该选 EFK 还是 Loki 那套」。作者先分别拆两套栈的架构与组件职责，再把它们放在查询语言、扩展性、多租户、成本四个维度上逐个对比。结论不是「谁赢」而是「按场景选」：Loki 的成本优势来自一个明确的设计取舍——不为日志正文建索引；EFK 的能力优势也正是来自它愿意付这份索引成本。读完你能说清两套栈各自的数据路径，也能判断自己的场景该往哪边偏。

---

随着分布式系统复杂度不断提高、云原生方案越来越多，监控与可观测性成为理解系统行为的关键环节。我们需要可扩展的工具，能从所有服务采集数据，并给工程师一个关于性能、错误、日志与组件可用性的统一视图。这些工具还必须在成本上可控、性能上过关。本文会依次看两套流行方案——EFK（Elasticsearch）与 PLG（Loki），理解它们的架构与差异。

{{< figure src="/images/posts/cncf/072-logging-in-kubernetes-efk-vs-plg-stack/01-compare.svg" caption="两套栈的分界线是「为谁建索引」：EFK 为日志正文建倒排索引，换来全文检索与相关性排序，代价是索引本身要占块存储与内存；PLG 只索引 label，正文压缩进对象存储，换来成本与运维简单，代价是正文只能靠扫描过滤。" >}}

## EFK 技术栈

你可能听说过非常流行的 ELK 或 EFK 栈。它是一组监控工具——Elasticsearch（对象存储）、Logstash 或 Fluentd（日志路由与聚合）、Kibana（可视化）。

典型的工作流如下：

**Elasticsearch** 是一个实时、分布式的对象存储、搜索与分析引擎。它擅长为日志这类半结构化数据建索引。信息被序列化成 JSON 文档，实时建索引并分布到集群的各个节点上。Elasticsearch 使用倒排索引（inverted index）来列出所有唯一词及与之关联的文档，从而支持全文检索；其底层是 Apache Lucene 搜索引擎库。

**Fluentd** 是一个数据收集器，把数据的采集与消费统一起来以便更好地利用。它尽量把数据结构化为 JSON。它采用插件式架构，社区提供了上百个[插件](https://www.fluentd.org/plugins/all)覆盖各类使用场景。

**Kibana** 是 Elasticsearch 数据的可视化引擎，具备时序分析、机器学习、图分析与位置分析等能力。

### Elasticsearch 架构

典型的 Elasticsearch 集群里，数据以分片（shard）的形式存放在各节点上。集群由多个节点组成，以提升可用性与容错性。任何节点都有能力承担全部角色，但在大规模部署中，节点可以被指派特定职责。

集群中有以下几类节点：

1. Master 节点——控制集群，至少需要 3 个，任一时刻只有一个处于活跃状态
2. Data 节点——存放索引数据并执行与数据相关的任务
3. Ingest 节点——用于 ingest pipeline，在建索引之前对数据做转换与富化
4. Coordinating 节点——负责路由请求、处理搜索的 reduce 阶段、协调批量索引
5. Alerting 节点——运行告警任务
6. Machine Learning 节点——运行机器学习任务

数据并不是整块存放的：每个索引被切成若干主分片（primary shard）分散到不同节点，每个主分片再带若干副本分片（replica shard）。写入先落到主分片，再复制到副本；查询时主副本都能承接读请求。这样既把负载摊到多个节点上，也在某个节点挂掉时保住数据可用性。

每个分片内部的数据以倒排索引的形式组织：把日志正文切词后，为每个词记录「它出现在哪些文档里」，于是查一个关键词就变成了查这张表，而不必逐条扫描原始日志。全文检索速度与相关性打分都建立在这个结构上。

##### EFK 栈——快速安装

详细步骤可以参考 DigitalOcean 上的[这篇好文章](https://www.digitalocean.com/community/tutorials/how-to-set-up-an-elasticsearch-fluentd-and-kibana-efk-logging-stack-on-kubernetes)。这里我的演示用 helm chart 安装。

快速开始：

```
$ helm install efk-stack stable/elastic-stack --set logstash.enabled=false --set fluentd.enabled=true --set fluentd-elasticsearch.enabled=true
```

## PLG 技术栈（Promtail、Loki、Grafana）

如果你没见过这个缩写不必惊讶，它更常见的名字是 Grafana Loki。不管怎样，这套栈因为其「有主见」的设计取舍而越来越受欢迎。Grafana 你应该知道，是个流行的可视化工具。Grafana Labs 设计了 **Loki**——一个受 Prometheus 启发、可水平扩展、高可用、支持多租户的日志聚合系统。它只索引元数据，不索引日志内容。正是这个设计取舍让它极具成本效益且易于运维。

**Promtail** 是一个 agent，负责把本地系统上的日志发往 Loki 集群。**Grafana** 是可视化工具，从 Loki 数据源消费数据。

Loki 建立在与 Prometheus 相同的设计原则之上，因此很适合存储与分析 Kubernetes 的日志。

> 💡 **译注**：「只索引元数据」这句话是理解 Loki 成本模型的钥匙。Elasticsearch 那类系统会为日志正文里的每个词建立词条到文档的映射（倒排索引），索引体积常与原始日志同量级甚至更大，而且要放在块存储上、占用大量内存做缓存；Loki 只把 label 组合（`app`、`namespace`、`pod` 等）映射到「哪些 chunk 覆盖哪段时间」，倒排索引极小，正文压缩后直接丢给对象存储。代价是**你没法按正文关键词做索引级检索**——LogQL 里的 `|= "error"` 是先把候选 chunk 取出来再逐行过滤。所以 Loki 的查询快慢几乎完全取决于「选择器能不能把候选 chunk 缩到很小」，这也是为什么 label 设计在 Loki 里比在 Elasticsearch 里重要得多。

### Loki 架构

Loki 既可以单进程模式运行，也可以多进程模式运行，后者提供各组件独立的水平扩展能力。

Loki 的设计让它既能当单体用，也能当微服务用。单进程模式适合本地开发和小规模监控；生产环境与可扩展负载则建议采用微服务模式。Loki 的写路径与读路径是解耦的，因此可调性很高，可以根据需要独立扩缩。

下面是 Loki（微服务模式）的组件拆解：写路径由 Promtail → distributor → ingester → 后端存储组成，读路径则是 querier 直接面向 Index 与 Chunks，两条路径之间没有共享的运行时状态。

### 组件

**Promtail**——这是安装在节点上的 agent（以 DaemonSet 形式），它从各个 job 拉取日志，并与 Kubernetes API server 通信获取元数据，再用这些信息给日志打标签；随后把日志转发给 Loki 的中央服务。该 agent 支持与 Prometheus 相同的标签规则，以保证元数据能够对齐。

**Distributor**——Promtail 把日志发给 distributor，后者充当缓冲区。为了承载每秒数百万次的写入，它会把流入的数据攒批，并按到达顺序压缩成 chunk。系统中有多个 ingester，同一条 stream 的日志会因一致性哈希而被送往同一个 ingester，从而让同一 chunk 内的条目彼此相关。这是通过 ingester 的哈希环（ring）与一致性哈希实现的。为提供容错与冗余，写入默认会做 *n* 次（默认 3 次）复制。

**Ingester**——chunk 到达后会被 gzip 压缩并追加日志。一旦 chunk 写满，就被刷写到数据库中：元数据进 Index，日志 chunk 数据进 Chunks（通常是对象存储）。刷写之后，ingester 会创建新的 chunk 并把新条目写进去。

**Index**——索引是类似 DynamoDB、Cassandra、Google Bigtable 等的数据库。

**Chunks**——压缩格式的日志块存放在 S3 之类的对象存储里。

**Querier**——它位于读路径上，承担全部重活。给定时间范围与标签选择器，它会去索引里找出哪些 chunk 匹配，然后读取这些 chunk 并 grep 出结果。

下图把上面这些组件串成一条链路，可以看清「写」与「读」在哪一步分家：

{{< figure src="/images/posts/cncf/072-logging-in-kubernetes-efk-vs-plg-stack/02-flow.svg" caption="Promtail 推送到 distributor 后按 stream 一致性哈希分片，ingester 把日志攒成 gzip 的 chunk，写满即刷到 Index（元数据）与 Chunks（对象存储）；Querier 走反方向，先查 Index 定位候选 chunk，再从对象存储读出来逐行过滤。" >}}

下面看看实际运行效果。

要在 Kubernetes 里安装，最简便的方式是用 helm。假设你已[安装](https://helm.sh/docs/intro/quickstart/)并配置好 helm。

添加 Loki 的 chart 仓库并安装 Loki 栈：

```
$ helm repo add loki https://grafana.github.io/loki/charts
$ helm repo update
$ helm upgrade --install loki loki/loki-stack --set grafana.enabled=true,prometheus.enabled=true,prometheus.alertmanager.persistentVolume.enabled=false,prometheus.server.persistentVolume.enabled=false
```

原文此处配了一张示例仪表盘截图：同一块面板上，上半部分是来自 Prometheus 的 ETCD 指标，下半部分是来自 Loki 的 ETCD Pod 日志。这正是两套栈配合时的典型玩法——指标告诉你「ETCD 变慢了」，日志告诉你「变慢那一刻它说了什么」。

现在我们已经讨论了两套日志技术的架构，接下来看看它们如何相互比较。

#### 对比

##### 查询语言

Elasticsearch 使用 Query DSL 与 Lucene 查询语言，提供全文检索能力。它是一个成熟强大的搜索引擎，操作符支持非常全面，能检索正文并用相关性评分排序。另一边，Loki 使用 [LogQL](https://grafana.com/docs/loki/latest/logql/)，灵感来自 PromQL（Prometheus 查询语言）。它用日志标签来过滤和选取日志数据。你可以像[文档](https://grafana.com/docs/loki/latest/logql/)里写的那样使用一些操作符与算术运算，但成熟度比不上 Elasticsearch 那一套。

结合标签信息，Loki 的查询用于运维监控时相当简单，也很容易与指标关联起来。

##### 可扩展性

两者都能水平扩展，但 Loki 更有优势，因为它的读写路径解耦、采用微服务架构。你可以按具体需求做定制，用承载极大规模的日志数据。

##### 多租户

在共享集群里承载多个租户是降低 OPEX 的常见做法。两种技术都提供了承载多租户的方式。以 Elasticsearch 而言，有[多种方式](https://www.elastic.co/blog/found-multi-tenancy)把租户隔开——每个租户一个索引、基于租户的路由、使用唯一的租户字段，以及使用搜索过滤器。

在 Loki 里，多租户是通过在 HTTP 请求头里带 `X-Scope-OrgId` 来[支持](https://grafana.com/docs/loki/latest/operations/multi-tenancy/)的。

##### 成本

Loki 是一个极具成本效益的方案，原因就是那个「不为实际日志数据建索引」的设计取舍。只有元数据被索引，因此在[存储](https://grafana.com/blog/2020/02/19/how-loki-reduces-log-storage/)与内存（缓存）上都省下来了。对象存储比 Elasticsearch 集群所需的块存储便宜。

#### 结论

EFK 栈可用于多种用途，提供最大程度的灵活性，以及功能丰富的 Kibana UI 来做分析、可视化与查询。它还具备机器学习能力。

Loki 栈在 Kubernetes 生态里很有用，因为它具备元数据发现机制。你可以在 Grafana 里轻松把时序数据与日志关联起来做可观测性。

当考虑成本、需要长期存储日志时，对于云原生方案的日志，Loki 是很好的选择。

市场上还有更多替代方案，可能对你更合适。例如在 GKE 里集成了 Stackdriver，提供了很好的可观测性方案。本文的分析没有把它们包括进来。

欢迎告诉我们你的想法或评论。

### 参考资料

1. [Loki / Promtail / Grafana vs EFK by Grafana](https://grafana.com/docs/loki/latest/overview/comparisons/)
2. <https://www.elastic.co/blog/found-elasticsearch-from-the-bottom-up>
3. https://www.elastic.co/blog/found-elasticsearch-in-production/

## 总结

- 两套栈的分水岭是「索引什么」：EFK 索引日志正文，所以能全文检索、能按相关性排序；Loki 只索引 label，正文只压缩存储，所以便宜但在正文里「盲搜」只能靠 grep 扫描。
- Loki 的成本优势不是免费的：它换掉了索引能力。日志正文里出现过的关键词，如果不在 label 上，就只能靠时间范围 + 选择器先把数据捞出来再过滤，查询成本随扫描量线性上升。
- 实操上最容易踩的坑是 label 设计——Loki 的 label 相当于 Prometheus 的维度，把高基数字段（如 request id、用户 id）打成 label 会让索引膨胀，成本优势直接消失。
- 多租户在 Loki 里只是请求头 `X-Scope-OrgID`，网关层必须做好注入与校验，否则租户隔离形同虚设。
- 选型边界：需要复杂检索、机器学习、丰富可视化 → EFK/Kibana；需要与指标共用同一套标签体系、长期留存、控制成本 → PLG。
