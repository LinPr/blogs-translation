# 一次 GCP Persistent Disk 故障如何滚成 23 小时宕机，以及我们学到的几条重要教训

> 原文标题：How a GCP Persistent Disk Incident Snowballed into a 23-Hour Outage – and Taught Us Some Important Lessons
> 原文链接：https://grafana.com/blog/how-a-gcp-persistent-disk-incident-snowballed-into-a-23-hour-outage-and-taught-us-some-important-lessons/
> 发布日期：2020-01-24

---

## 核心要点

- 2020 年 12 月 7–8 日，GCP SSD 持久盘性能严重降级，Grafana Cloud US-East 集群的 Graphite 查询最长 23 小时不可用，峰值时 20% 的查询失败。
- 故障是逐级放大的：盘挂不上 → 节点被监控自动重启、反复重启 → Cassandra 写入失败或超过 2 秒 → StatefulSet 的 `OrderedReady` 策略把整个集群的恢复堵在一个 Pod 上。
- 恢复第一步是删掉并重建 StatefulSet、改掉 Pod Management Policy；但所有 Cassandra 节点都换了 IP，Metrictank 不会重新解析 DNS，只能重启全部实例，这一步花了 20 多个小时。
- 顺手修掉两个存在多年的 bug：gocql 连接判定失效时重建连接（PR #1579）、写队列满时的死锁改用 atomics（PR #1569），同类故障的恢复时间预计从 23 小时降到 3 小时以内。
- 真正保住数据的不是 Cassandra，而是 Kafka 上的 WAL：集群恢复后积压数据仍能补写进去；而 Kafka 用的是非 SSD 盘，没被同一波故障打中，属于运气。

## 导读

这是一篇 Grafana Cloud 托管 Graphite 服务的故障复盘，回答的是「一个底层云的盘故障，为什么会变成 23 小时的查询不可用」。结论是级联失效比单点故障更致命：SSD 降级只是引信，节点反复重启、StatefulSet 的串行启动策略、客户端不重解析 IP、写入队列死锁，才是把恢复时间一点点撑长的原因。读完你能拿到一份完整的失效链条，以及「为什么最小改动是两个锁与一次连接重建」、「WAL 放在非 SSD 上为什么值钱」这类可迁移到自家系统的判断。

---

在 Grafana Labs，我们的[托管 metrics Graphite 服务](/go/hosted-graphite-monitoring/?pg=how-a-gcp-persistent-disk-incident-snowballed-into-a-23-hour-outage-and-taught-us-some-important-lessons&plcmt=in-text)跑在分布在不同位置的多个 Kubernetes 集群里，每个集群跑一个或多个 Metrictank 集群，每秒处理数百万个数据点。其中一部分用 Google 的 BigTable 做后端存储，但大多数由 Cassandra 集群承载，而 Cassandra 我们也跑在 Kubernetes 上。这让 Cassandra 成为我们 Grafana Cloud Graphite 服务里一件任务关键型（mission-critical）的基础设施。

12 月 7–8 日，持续 6 到 23 小时，我们 US-East 集群里的 Grafana Cloud Graphite 客户无法执行那些需要从 Cassandra 加载数据的查询——因为这些数据不在内存缓存里。（按设计，最近几小时的数据总在内存中可用，这是被读取最频繁的部分。）高峰时，20% 的查询在失败。

这篇博文给出这次宕机的复盘，并分享我们学到了什么、以及因此做了什么。

## 问题

宕机由一次 Google Cloud Platform 事故触发：GCP 的固态盘（SSD）性能劣化到如此程度，以至于大量 I/O 操作在很长一段时间里持续失败。

我们收到的告警是：一些 Metrictank 实例无法排空（drain）它们的写队列，这说明它们写不进 Cassandra。当时 Google 还没有发布事故报告，但我们有位同事注意到自己的 Discord 聊天服务器挂了。那台聊天服务器也托管在 GCP 上，所以我们当时就能猜到问题可能与 GCP 有关。后来，大约在事故开始 90 分钟后，Google 发布了一份[事故报告](https://status.cloud.google.com/incident/compute/19012)，证实了我们的猜测。

由于 SSD 持久卷受事故影响过于严重，计算节点开始出现内核死锁（kernel deadlock）和轻微的文件系统损坏。这些问题导致节点上运行的监控进程自动触发重启。又由于 Google 这起事故，节点重新启动时，有些节点无法挂载 Cassandra Pod 所需的磁盘卷——这进一步引发了自动化的节点重启。结果，对我们 Cassandra 集群的写操作要么彻底失败，要么执行超过 2 秒。在这样的条件下，Cassandra 集群无法完成它的工作。我们尝试扩容集群里的计算节点数量，希望新节点挂载磁盘的成功率更高一些，但连这个办法也没用。

我们用 Kubernetes StatefulSet 来跑 Cassandra 集群，而这个 StatefulSet 配置的 Pod Management Policy 是 `OrderedReady`。该策略确保 StatefulSet 中的 Pod 是逐个启动的，而不是一起启动。在存储故障期间，我们所有 Cassandra Pod 都已失效，因此要让 Cassandra 集群重新上线，集群里的每个 Pod 都必须按顺序启动，Kubernetes 会等一个 Pod 健康之后才启动下一个。Google 曾通告说大多数存储卷应该可用；然而祸不单行，序列中的第二个 Cassandra Pod 因为它的存储卷仍然不可用而启动失败。由于这个 Pod Management Policy，在这个有问题的节点启动之前，其他 Cassandra 节点一个都起不来。

> 💡 **译注**：`OrderedReady` 是 StatefulSet 的默认策略，本意是保护有状态系统——Cassandra 这类需要 quorum 的集群，同时拉起所有成员反而可能互相等不到对方而全部起不来。但它把「部分可用」变成了「全有或全无」：只要序列里有一个节点挂载不上盘，后面所有健康节点都被挡住。这也是为什么恢复的第一步不是修节点，而是删掉并重建 StatefulSet、换成 `Parallel` 策略，先让能起来的节点起来、凑够 quorum。

下图是这次故障的放大路径：

{{< figure src="/images/posts/grafana/333-how-a-gcp-persistent-disk-incident-snowballed-into-a-23-hour-outage-and-taught-us-some-important-lessons/01-cascade.svg" caption="失效链条：GCP SSD 降级只是引信，节点自动重启、持久盘挂载失败、Cassandra 写入超时、StatefulSet 串行启动逐级把可用性压到零。" >}}

## 处理

要在 GCP 事故结束后恢复 Cassandra 集群，我们不得不删除、然后用更新过的 Pod Management Policy 重建这个 Kubernetes StatefulSet。这让除一个之外的所有 Cassandra Pod 都启动了，而这已经足够让 Cassandra 集群恢复正常运行。

## 下一个问题

问题并没有到此为止。Cassandra 集群恢复到可运行状态之后，所有 Metrictank 实例都无法重新连接到新集群。只要 Metrictank 还连着 Cassandra 集群中的至少一个节点，它就会从所连节点那里获取任何被重建节点的 IP 地址。而这一次，所有 Cassandra 节点都必须重建、并被分配了新的 IP 地址，于是 Metrictank 彻底失去了与 Cassandra 的连接。它的 service hostname 是对的，只是根本不会重新解析到新 IP——因为这个失效模式从来没被考虑过。

## 处理（第二步）

为了恢复连接，我们不得不重启所有 Metrictank 实例——这花了 20 多个小时。一条常见的运维规程是：在长时间宕机期间，调高 Kafka topic 的保留时间（retention）以避免数据丢失。这意味着 Metrictank 实例重启时，要消费的数据量比平时大得多。我们还临时给集群加了更多节点，确保重启不会因为 CPU 饥饿而变慢。而在 Metrictank 实例从 Kafka 重放它们的 write ahead log——并且消费的数据量显著超出平时——的过程中，其中一些实例撞上了 Metrictank 里的另一个 bug，进一步拉长了总恢复时间。

那个 bug 导致的死锁是这样发生的：当 Metrictank 中等待写入 Cassandra 的数据队列已满，而 ingestor 又试图为某个「队列里已经有待写项」的 series 追加数据时。按设计，写队列满时 ingester 会故意阻塞。在阻塞期间，新的 metrics 只是被暂存（spool）到 Kafka 里。然而，发生阻塞的那段代码路径同时恰好持有一把内部锁，用来在并发读写 series 状态信息时防止竞态。一旦某个 series 的数据成功持久化到 Cassandra，就会触发一个回调去更新其中一部分状态信息，而这一操作同样需要使用那把内部锁。于是形成了死锁：ingester 在写队列排空之前无法释放锁，而写队列在 ingester 释放锁之前无法排空。这是一个长期存在的 bug，我们一直没处理，因为我们认为它需要一次大的代码重构。而且平时我们只要把写队列调得比需要的更大，就能绕过它。这么多年里，我们大概只见过它发生一两次，而且靠改一下配置重新部署就能轻松解决。

这个修复从来不是高优先级，但当我们在最不巧的时机撞上它时，我们决定一次性解决掉。我们意识到，把锁和 atomics 结合起来用，就能干净地修掉它，而不需要一次大重构。

下图是这个死锁的循环结构：

{{< figure src="/images/posts/grafana/333-how-a-gcp-persistent-disk-incident-snowballed-into-a-23-hour-outage-and-taught-us-some-important-lessons/02-deadlock.svg" caption="死锁闭环：ingester 持锁阻塞、落盘回调要同一把锁，队列与锁互相等待；修法是把被保护的状态结构换成 atomic 更新，去掉对锁的依赖。" >}}

## 经验教训与正面收获

1. 用 WAL（Write Ahead Log）先把收到的数据快速摄入并存储、再去处理，是个正确的决定：因为 Cassandra 集群恢复之后，我们仍然能把 Kafka 里的所有数据摄入，处理并写入 Cassandra。同时我们也很幸运，Kafka 用的是非 SSD 磁盘；否则它可能会被同一波打垮 Cassandra 的问题影响。
2. 我们分布在全球的团队有效协作，覆盖了这次持续 23 小时的事故涉及的所有时区。参与处理这次事故的有三个人，分别位于巴拉圭、阿尔巴尼亚和澳大利亚。
3. 这次事故促使我们修掉了 Metrictank 代码里两个老 bug。如果再次进入类似状况，恢复应该只需不到 3 小时，而不是 23 小时。

- 我们修掉了「所有 Cassandra IP 都变化后 Metrictank 无法重连」的问题，做法是[在检测到 gocql 连接已死时重新实例化连接](https://github.com/grafana/metrictank/pull/1579)。
- 第二个问题是当 Metrictank 写队列完全写满、而新数据仍在被摄入时可能发生的死锁。我们的修法是[用 atomics 更新某个内部数据结构](https://github.com/grafana/metrictank/pull/1569)，而不是用锁去保护它。有时候用新的眼光看一个老问题，会发现解法比原先设想的简单得多。

1. 我们的监控有效地检测到了 Metrictank 的写入实例无法冲刷写队列。如果没有这条告警，发现得会晚得多，因为错误率上升得非常慢——Metrictank 一直从内存里服务了绝大多数查询。我们花了很多时间思考监控 Metrictank 集群的最佳实践，并整理了一份你通常需要告警的指标清单。可以看 [Metrictank 文档里的运维指南](https://github.com/grafana/metrictank/blob/master/docs/operations.md#useful-metrics-to-monitoralert-on)里的建议。
2. 幸运的是，这事发生在周末，客户通常不在工作，负载降到只剩告警类查询（而这些查询大多命中缓存数据）。

### 结语

我们为这次事故道歉。虽然影响面相对较小，但仍有少数客户受到了明显影响，而且持续时间远超常态。我们力求做得更好，正在让系统更可靠。后续状态更新请见我们的[状态页](https://status.grafana.com/?pg=how-a-gcp-persistent-disk-incident-snowballed-into-a-23-hour-outage-and-taught-us-some-important-lessons&plcmt=in-text)。

> 💡 **译注**：这里最值得抄走的不是「Cassandra 要重建」，而是「恢复路径也必须被演练」。Metrictank 拿到 IP 之后只缓存、不重解析，平时完全无害；只有「全部节点同时换 IP」这种只在灾难里出现的组合才会暴露它。同类风险在客户端侧普遍存在：gRPC 长连接、DNS 缓存、连接池都会持有已失效的地址。判断标准很简单——这个失效模式是否只在「最糟的那一天」才被触发；如果是，就别指望热修，得提前在代码里留一条重建连接的路径。

---

## 总结

- **级联失效的放大器是策略，不是硬件**：GCP 的 SSD 降级本身只影响 I/O，真正把 6 小时拖成 23 小时的是 `OrderedReady` 的串行启动、节点监控的自动重启、以及客户端不重解析 DNS 这三层「自动化」。
- **WAL 的价值在灾难里才显形**：Kafka 上的 write ahead log 让 Cassandra 恢复后仍能补齐全部积压数据，这是这次事故没有丢数据的关键；但它跑在非 SSD 盘上纯属运气，架构评审时该把「WAL 与主存储不共享同一故障域」写成硬约束。
- **告警要盯「排不空」而不是「报错」**：写队列无法 drain 是最早、最灵敏的信号；错误率反而因为内存缓存承担了大部分查询而上升极慢，只靠错误率告警会晚很久才发现。
- **老 bug 的优先级会被灾难重估**：两个 bug 都被「加大队列」「改配置重部署」绕过多年，直到同时爆发；绕过手段越顺手，越容易把必须修的根因一直挂着。
- **适用边界**：Cassandra + StatefulSet + 自研客户端的组合决定了这次的教训；如果你的存储层是无状态的、或客户端每次请求都重新解析，故障形态会完全不同，别照搬结论。
- 一句话：这场宕机不是「云不靠谱」，而是一串各自合理的默认设置在同一个下午同时失效。
