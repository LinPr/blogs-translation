# Canva 如何用 ClickHouse 实现搜索快 10 倍、成本降 70%

> 原文标题：How Canva achieved 10x faster search and 70% lower costs with ClickHouse
> 原文链接：https://clickhouse.com/blog/canva-faster-search-lower-costs
> 发布日期：2026-07-14
> 原文作者：ClickHouse

---

## 核心要点

- Canva 用 ClickHouse 支撑超大规模实时可观测性，**每秒处理近 300 万个 span 和 300 万条日志**，服务 **2.4 亿**月活用户。
- 通过重做写入路径（把攒批上移到 collector）与存储设计，span 数据拿到 **14 倍压缩比**，基础设施成本下降约 **70%**。
- 查询与 schema 优化把 trace 搜索的 **P90 从 30 秒降到 2.5 秒**，约 **10 倍**提升。
- 生产集群是标准 ClickHouse 布局：**5 分片 3 副本**跨可用区，每节点约 **60 vCPU / 400 GB 内存**，Argo CD + Jsonnet 管理，单层 EBS GP3 SSD 走 JBOD。
- 关键转折是从 distributed 表 + async inserts 改为**在 collector 侧攒到每批约 20 万个 span（约 160 MiB）后直接写本地表**，把攒批与分发从数据库搬到上游。
- 日志链路上 Lambda 无法在内存里攒大批，于是改用 **async inserts** 按表调参，最终只用**两个 ClickHouse 节点**就稳定吃下 100% 日志；自由文本搜索靠把整条日志拍平成单列加 **ngram Bloom filter**。

## 导读

这是一篇客户案例，主角是 Canva 的可观测性平台：从 tracing 迁到 ClickHouse 开始，一路做到 traces 与 logs 双跑。文章的重点不在「ClickHouse 有多快」，而在几个具体决策的连锁效应——把 batching 从 ClickHouse 挪到 collector 之后，插入次数变少变大，压缩比和成本同时改善；省下来的资源又被投到查询侧，靠排序键对齐 Jaeger 的过滤条件、按天分区加 14 天 TTL、再用物化视图按 trace ID 建查找表，把 P90 从 30 秒压到 2.5 秒。读完你能拿到的是一份「可观测性平台在 ClickHouse 上怎么排优先级」的实践顺序：先写入、再存储、最后查询，顺序反了会白干。

---

## 摘要

Canva 用 ClickHouse 支撑超大规模实时可观测性，每秒处理近 300 万个 span 和 300 万条日志。通过重做写入与存储，团队拿到 14 倍压缩比，把基础设施成本降低约 70%。查询优化与 schema 改进又把 trace 搜索的 P90 从 30 秒压到 2.5 秒——10 倍的性能提升。

当 2.4 亿月活用户在创作、设计、发布时，日志增长得非常快——在 [Canva](https://www.canva.com/) 这个量级上，是每秒近 300 万个 span 和 300 万条日志。

「这个数字在飞速增长，」Canva 软件工程师 Zjan Carlo Turla 说，「它每年翻一倍，而我们基础设施承受的压力也随之增长。」

要跟上这个节奏，团队必须重新思考可观测性的处理方式，从写入、存储一直到搜索性能。用 Zjan 的话说：「我们需要重新思考运维基础设施的做法，需要构建能随需求扩展的东西。」

在我们的[悉尼 Open House Roadshow](https://clickhouse.com/videos/open-house-sydney-canva) 上，Zjan 分享了团队如何做到 10 倍性能提升与 70% 成本下降——他称之为「Canva 的迁移之旅：从 schema 设计到写入，再到在 ClickHouse 之上构建真正令人愉悦的体验」。

> 演讲视频：[Canva at ClickHouse Open House Sydney](https://www.youtube.com/watch?v=GhdvbyHtg4c)

## 更聪明的写入，省下 70% 成本

这段旅程从把 tracing 工作负载迁到 ClickHouse 开始。Zjan 解释说，第一步是把基础设施搭对。「我们决定保持非常简单，」他说。

Canva 的生产集群采用标准 ClickHouse 布局——5 个分片、3 个副本，分布在不同可用区，每个节点约 60 个 vCPU 和 400 GB 内存。团队直接管理所有东西：用 Argo CD 做部署，用 Jsonnet 模板化 Kubernetes manifest 与 ClickHouse 配置。扩缩容通过那些模板完成。存储同样精简：单层 EBS GP3 SSD，每节点挂多块盘（JBOD）。

这套配置给了他们扎实的基础，但正如 Zjan 所说：「仅仅部署好是不够的。要让东西在远远更小的基础设施上跑起来，需要相当多的工作。」

其中大部分工作聚焦在优化写入。trace 起始于 Canva 应用内部的 OpenTelemetry agent，流经 daemonset collector，再进入集中式 collector，最后落到 ClickHouse。早期团队用的是[分布式表](https://clickhouse.com/docs/engines/table-engines/special/distributed)加[异步插入](https://clickhouse.com/docs/optimize/asynchronous-inserts)，让 ClickHouse 自己处理攒批与分发。「它给了我们不错的表现，」Zjan 说，「但我们需要更多。」

突破口是把攒批**上移**。Canva 的 collector 本来就设计成能在内存里缓冲「相当数量的 trace 数据」，团队顺势而为：每批打包约 20 万个 span（约 160 MiB），直接写进本地表而不是分布式表。「把攒批挪进 collector，意味着我们往 ClickHouse 做的插入次数更少、批次更大，也把 ClickHouse 从攒批和分发中解放出来，」Zjan 说。

![Canva Customer User Story Issue 1208 (1).jpg](https://clickhouse.com/uploads/Canva_Customer_User_Story_Issue_1208_1_1b117fd27d.jpg)

collector 对 OpenTelemetry trace 做攒批与分组，直接插入 ClickHouse 节点。

这项改动，加上他所称的 ClickHouse「开箱即用的惊人性能」与「really amazing compression」，帮团队把 span 数据做到 14 倍压缩比，存储成本下降约 70%。用 Zjan 的话说：「我们拿到了推动生产工作负载所需的写入性能。」

「最棒的是，」他补充道，「它给了我们改善查询性能所需的余量。」

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1311-get-started-today-sign-up&utm_blogctaid=1311)

---

## 优化搜索：30 秒 → 2.5 秒

写入稳定下来、存储成本大幅下降之后，团队转向下一个挑战：让搜索更快。「迁到小得多的基础设施上已经是一场大胜，」Zjan 说，「但我们得把其中一部分改善传递给用户。」

Canva 的工程师高度依赖 Jaeger，他们最常见的查询——按 service name、span name 或 trace ID 过滤——需要在几秒内返回，而不是几十秒。团队很清楚从哪里下手。「要在 ClickHouse 上把 tracing 的性能做好，真的要从 schema 设计开始，」Zjan 说。

他们的 schema 以标准 trace context 属性为中心，再加上一小批最常被查询的 span 与 resource 字段。Zjan 说，最棘手的部分是要支持那些因服务而异的无 schema 属性。解决方案是：把它们存成**成对的数组**——一个存 key，一个存 value。「这样我们就能为某个类型存任意数量的任意属性名，」他说。ClickHouse 的 [mapFromArrays](https://clickhouse.com/docs/sql-reference/functions/tuple-map-functions#mapfromarrays) 之类的函数让查询时重建它们变得很容易。

在此基础上，团队针对工程师**实际的搜索方式**做优化。因为 Jaeger 把 service name、span name 和时间戳作为主过滤条件，Canva 就把这些同样的字段用作 ClickHouse 里的排序键。「这样你减少了需要扫描的 part 数量，查询就快得多，」Zjan 解释道。

他们同时按天分区 trace，并设置 14 天 TTL。「它让我们能按天为粒度轮转数据，」Zjan 说，「也防止 data part 变得过大。」

但有些搜索——比如按 trace ID 查找——完全跳过那些主过滤条件。为此，Canva 建了一张[物化视图](https://clickhouse.com/docs/materialized-views)查找表，以 trace ID 为键，存下相关的 service 与 span 名称。「查 trace ID 就能拿到你真正想命中的那些 part 的主键，」Zjan 说。「这张查找表，加上前面 schema 设计的工作，让我们的搜索变得非常非常快。」

为了再挤出一点速度，团队加了客户端优化，比如带退避机制的滑动搜索窗口——只在需要时扩大时间范围，而不是一次性扫描全部。「至少对 trace 来说，我们不需要在那一整段时间里展示所有结果，」Zjan 说。

把这些合在一起，效果就很说明问题：trace 搜索的 P90 从约 30 秒降到 2.5 秒——用 Zjan 的话说，是「性能上漂亮的 10 倍」。

## 让日志又快、又灵活、又熟悉

在 trace 跑得比以往更快更便宜之后，ClickHouse 已经证明它能扛住超大规模的可观测性。「这真的给了我们推进日志基础设施迁移的信心，」Zjan 说。

日志当然带来了自己的挑战。Canva 的日志管道依赖 Kinesis Data Streams 和 AWS Lambda 把数据送进 ClickHouse。但与 trace collector 不同，Lambda 无法在内存里缓冲大批数据。团队用 ClickHouse 的[异步插入](https://clickhouse.com/docs/optimize/asynchronous-inserts)解决了这个问题，让数据库来处理攒批。正如 Zjan 指出的：「我们做了大量实验，逐表调这些 async insert 参数，直到找到表现非常好的配置。」调好之后，他们只靠**两个 ClickHouse 节点**就可靠地吃下 100% 的日志，即便在降配运行的情况下也能保证写入可用性。

![Canva Customer User Story Issue 1208.jpg](https://clickhouse.com/uploads/Canva_Customer_User_Story_Issue_1208_163f048922.jpg)

Kinesis 把小批日志送给 Lambda，后者再用 async insert 把更大的负载写进 ClickHouse。

更大的障碍是搜索。「对日志来说，大部分工作在于给用户提供一个好的日志体验，」Zjan 说。「要做到这一点，我们真的需要让自由文本搜索在 ClickHouse 上工作起来。」

从 OpenSearch 过来，工程师们习惯了往搜索框里随便输点什么就能立刻得到结果。为了复刻这个体验，团队把每条日志对象——body、resource、metadata——拍平成一个字符串，再施加 ngram [Bloom filter](https://clickhouse.com/docs/optimize/skipping-indexes#bloom-filter-types)。这让跨每个字段的快速子串搜索成为可能，而这是 ClickHouse 标准索引做不到的。

剩下的最后一个障碍是开发者体验。他们的无 schema 方案——key/value 各一个数组——很强大，但谈不上好用。「它工作得很好，」Zjan 说，「但作为开发者和用户，用它简直是受罪。」

于是 Canva 建了一个查询网关，把自定义 DSL 翻译成 ClickHouse 查询，提供类似 Kibana 的查询能力。在此之上，他们又做了一个完全自定义的日志平台，带查询构建器、代码搜索和自动补全。最终结果是工程师们觉得熟悉的体验，而底层跑在更精简、更快的技术栈上。

> 💡 **译注**：为什么「把攒批挪到 collector」能同时换来压缩比和成本？ClickHouse 的 MergeTree 是按**写入批次**生成 part 的：一次插入落成一个 part，part 太碎就会触发后台 merge 频繁运转，而且小 part 的压缩算法没有足够数据可压——字典、前缀、编码都需要一定的数据体量才划算。把批从「ClickHouse 侧的 async insert 窗口」改成「collector 侧 160 MiB 的显式批」，part 数量直接下降几个数量级，merge 压力与压缩比一起改善。代价是写入端要自己承担缓冲与失败重试——这正是 collector 擅长的事。同一逻辑在日志链路上反过来用：Lambda 无法大缓冲，于是把攒批交回 ClickHouse 的 async inserts，但代价是按表精细调参。**选择谁来做 batching，取决于链路里哪个环节有能力持有内存。**

## 「用更少的东西做更多的事、存更多的数据」

在全面推上生产之前，团队做了最后几处调整来加固系统。他们把节点分成读写副本和只写副本，隔离更干净；增加了按小时和按天的 S3 备份；并搭了恢复任务，把数据恢复到独立的表，这样写入不会被阻塞。他们还在基于 ARM 的 Graviton 处理器上对集群做了基准测试，看到 Graviton3 上性能好 1.7 倍，Graviton4 上超过 2 倍。

这些收尾工作，帮助固化出一个不仅快、而且久经战阵的生产系统。今天，Canva 的 trace 与日志并肩跑在 ClickHouse 上，用旧系统所需资源的一小部分，支撑着全公司的可观测性。

对 Zjan 和团队来说，影响远不止省下的成本或查询速度。他们搭出了一个开发者真心愿意用的可观测性平台——排障更快、洞察更易得、扩展更简单。Zjan 特别提到「ClickHouse 出色的支持团队」，称他们「对把这套东西推上生产真的起了关键作用」。

用 Zjan 的话说：「我们用更少的东西做更多的事、存更多的数据。」对一家以赋能创意为使命的公司来说，这种清晰与效率真的不一样。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1312-get-started-today-sign-up&utm_blogctaid=1312)

---

## 总结

- **先写入、再存储、最后查询，顺序不能反**。Canva 拿到 10 倍搜索提升的前提，是写入侧先省出了资源余量；如果一边扛着碎片化写入一边调查询，两边都做不好。
- **谁有能力持有内存，谁就该负责攒批**。trace 链路里 collector 能缓冲 160 MiB，就把 batching 上移；日志链路里 Lambda 不能，就退回 ClickHouse 的 async inserts 并逐表调参。同一个问题，两条链路给了两个相反的答案。
- **schema 要照着真实查询长**。排序键选 Jaeger 首屏过滤用的 service name / span name / timestamp，TTL 和分区跟着「按天轮转」的需求定，这些都不是通用最佳实践，而是从工具行为反推出来的。
- **物化视图是补齐「绕开排序键」查询的标准手段**。trace ID 查找天然跨过所有主过滤条件，靠一张以 trace ID 为键的查找表把查询重新导回主键范围，比加索引更符合 ClickHouse 的模型。
- **无 schema 属性用「成对数组」换灵活，但要用 DSL 换回可用性**。成对数组的查询表达力强而书写体验差，所以最后必须补一层查询网关——这是灵活性必然要付出的前端成本。
- **降配不是只能靠软件**。Graviton3 上 1.7 倍、Graviton4 上 2 倍以上的基准结果说明，在同一条 ClickHouse 技术栈上换硬件代际也是一条实打实的成本曲线。
