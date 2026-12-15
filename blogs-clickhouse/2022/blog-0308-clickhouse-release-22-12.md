# ClickHouse 22.12 发布

> 原文标题：ClickHouse Release 22.12
> 原文链接：https://clickhouse.com/blog/clickhouse-release-22-12
> 发布日期：2022-12-19

---

## 核心要点

- 22.12 共 **17** 项新特性、**8** 项性能优化、**39** 个 bug 修复，是当年的收尾大版本。
- 新增 `grace_hash` JOIN：非内存受限的 Join 算法，性能明显优于 `partial_merge`，代价是多一份内存开销；每张表各扫两遍。
- 密码复杂度规则通过 `password_complexity` 配置项强制，可按正则逐条定义长度、数字、大写、特殊字符要求。
- 新增 BSON 读取格式（`BSONEachRow`），可以直接用 `clickhouse-local` 查 `mongodump` 导出的数据。
- ClickHouse Keeper 增加 Prometheus 端点，同时提升了高请求率下的写入性能，扫清 ZooKeeper 迁移的最后障碍。
- 支持 `GROUP BY ALL`，不必再把 `SELECT` 里的非聚合列重复一遍。

## 导读

这是 22.12 的发布说明，年末的「大礼包」版本。文章用实测数据回答一个问题：`grace_hash` 到底该在什么时候用——它把 `hash`、`parallel_hash`、`partial_merge`、`grace_hash` 四种算法在同一个自连接查询上的耗时与内存放在一起对比，结论是 Grace 在内存可控的前提下换到了比 `partial_merge` 更好的性能。除此之外，密码复杂度、BSON 支持、Keeper 的 Prometheus 端点、`GROUP BY ALL` 都是能直接改善生产环境的实用改动。读完之后你能判断自己的 Join 场景该选哪种算法，也能知道迁移 Keeper 的最后一块拼图已经补上。

---

年末大礼包来了。

对团队来说，11 个月的规律发版还不够，ClickHouse Cloud 的 Early Access、Beta 和 GA 也不够。说到这个，如果你想用最省心的方式在生产（或开发）环境跑 ClickHouse，今天就[开始 ClickHouse Cloud 的免费试用](https://clickhouse.cloud/signUp&loc=blog)吧。

作为节日礼物，我们很高兴推出 22.12。

## 发布摘要

17 项新特性。8 项性能优化。39 个 bug 修复。

如果这还不足以让你想试一试，看看这些头条条目：

* `grace_hash` JOIN
* 密码复杂度规则
* BSON 支持
* `GROUP BY ALL` 支持
* 为 ClickHouse Keeper 增加 Prometheus 端点

当然，还有大量性能改进。

## 有用链接

* [22.12 发布 changelog](https://clickhouse.com/docs/en/whats-new/changelog/)
* [22.12 发布演示](https://presentations.clickhouse.com/release_22.12)
* [ClickHouse 22.12 发布网络研讨会](https://www.youtube.com/watch?v=sREupr6uc2k)

<iframe width="560" height="315" src="https://www.youtube.com/embed/sREupr6uc2k" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>

## Grace ~~Hopper~~ Hash Join（Sergei Skvortsov、Vladimir Cherkasov）

历史上，ClickHouse 用户在 Join 上只有几个选择：用 `hash` 方法，它快但受内存约束；或者退回 `partial_merge` 算法。后者依赖对数据排序并落盘，通常能绕开内存限制，但要以性能为代价。虽然它至少让用户能执行大 Join，但往往性能很慢。在这个版本里，我们为 Join 算法家族引入了一个令人兴奋的非内存受限成员，它克服了 partial merge 的一些性能挑战：Grace Hash。

[Grace Hash 算法](https://en.wikipedia.org/wiki/Hash_join#Grace_hash_join)用两阶段的方式完成数据 Join。为了适配我们的查询管线，我们的实现与[经典的算法描述](https://www.youtube.com/watch?v=GRONctC_Uh0)略有不同。

第一阶段读取右表，按 key 列的哈希值把它切成 N 个 bucket（N 的初值是 `grace_hash_join_initial_buckets`）。这样做的目的是保证每个 bucket 都能被独立处理。第一个 bucket 的行被放进内存哈希表，其余的被写到磁盘。如果哈希表增长超过内存限制（例如由 `max_bytes_in_join` 设定），我们就增加 bucket 数量，并重新计算每一行所属的 bucket。不属于当前 bucket 的行会被刷出并重新分配。

![right-side-grace.png](https://clickhouse.com/uploads/right_side_grace_8054638766.png)

然后读取左表。属于第一个 bucket 的行直接完成 Join（因为哈希表在内存里），其余的行被刷到各自对应的磁盘 bucket。这两步的关键在于：哈希函数会一致地把同一个值分配到同一个 bucket，因此实际上完成了数据分区，用分解的方式解决了问题。

![left-side-grace.png](https://clickhouse.com/uploads/left_side_grace_c09fcd9258.png)

读完左表之后，我们还得处理磁盘上剩下的 bucket。这些是顺序处理的。我们按每个 bucket 的右表数据构建哈希表。同样，如果内存不够，就必须增加 bucket 数量。一旦某个右 bucket 的哈希表建好，我们就流式读取对应的左 bucket，完成这一对的 Join。注意这一步里可能会遇到属于其他 bucket 的行——因为它们在 bucket 数量增加之前就已经被保存了。这种情况下，我们把它们保存到新的实际 bucket 中，后续再处理。这个过程对所有剩余 bucket 重复。

![grace-final-step.png](https://clickhouse.com/uploads/grace_final_step_8424107c1a.png)

这种分区数据的方式保证我们既能限制内存，又能限制每张表需要被扫描的次数。表的两侧各被扫描两遍——一遍用于分区，一遍用于 Join 阶段。虽然不如 hash join 快，但相比 `partial_merge`，性能收益相当可观。

**现在我们看一个实际例子。**

在我们的 [play.clickhouse.com](https://sql.clickhouse.com?query_id=GEFQJZTCMQPSB8ZMDCHJWK) 上，`hits` 表里维护着一份匿名化的 [web analytics 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/metrica)。这张表每一行代表一次网站点击，记录了浏览器 agent、url 等细节。数据集还包含 `Referer` 列（同样是一个 URL），表示该 URL 的访客是从哪个前序位置过来的。假设我们想找出某个 URL 之前访问过的前两个页面，而不只是紧邻的 referer。我们可以用按时间排序来解决，但让我们故意把它弄难一点，用图分析来做。这实际上要求我们做深度为 2 的图遍历，如下图：

![url-self-join.png](https://clickhouse.com/uploads/url_self_join_511e5fc0c9.png)

这在 SQL 里可以用自连接实现：把 `hits` 表与自身 Join，寻找共享相同 URL 与 Referer 值的行对。

```
SELECT
	UserID,
	h1.Referer,
	h1.URL,
	h2.URL
FROM hits AS h1
INNER JOIN hits AS h2 ON h1.UserID = h2.UserID AND h1.URL = h2.Referer
WHERE h1.URL != '' AND h2.URL != '' AND h1.Referer != '' AND h2.Referer != ''
ORDER BY UserID ASC
LIMIT 10
```

这个查询的结果没什么特别有意思的，但我们记录下 `hash`、`parallel_hash`、`partial_merge` 和 `grace_join` 四种算法在性能与内存上的开销：

![hash-algorithms.png](https://clickhouse.com/uploads/hash_algorithms_061cca0703.png)
![hash-join-results.png](https://clickhouse.com/uploads/hash_join_results_ee7184297b.png)

注意：`parallel_hash` 是 `hash` join 的一个变体，它把数据切成 bucket，并发构建多个哈希表而不是一个，从而加速 Join，代价是更高的内存开销。

这里的结果相当清楚。Grace 在比 `partial_merge` 多花内存的前提下换到了更好的性能。而 `hash` 尤其是 `parallel_hash` 要快得多，但你要付出额外开销，并依赖有足够的内存。选择权在用户手里。注意这些结果会因数据和查询而异。

注意这里 Grace Hash 的测试用的是 `grace_hash_join_initial_buckets=128`。为 `grace_hash_join_initial_buckets` 选一个「正确」值的主要好处是避免我们前面描述过的重新分桶，从而可能加速 JOIN。目前这还需要用户手动调优。

> 💡 **译注**：`grace_hash` 与 `partial_merge` 的本质区别在「什么时候分区」。`partial_merge` 先把两侧数据完整排序再归并，排序是全局的、无法中途放弃，所以它必须把整个数据集物化到磁盘；`grace_hash` 则先按哈希把数据摊进 N 个 bucket，让每个 bucket 小到能装进内存，再把 Join 退化成 N 次小的内存 Join。这带来两个好处：内存上限可以从 bucket 数量推导出来（可预测），而且分区阶段扫过的数据在 Join 阶段不必再扫第二遍以外的次数。代价是 N 选小了会触发重分桶（前面的行被重新读一遍），所以初始 bucket 数要按「右表大小 / 可用内存」来估。

## 强制密码复杂度规则（Nikolay Degterinsky）

ClickHouse 把安全视为一等公民。在 22.12 之前，用户创建密码时没有任何复杂度强制。虽然我们相信用户会负责任，但错误和疏忽总会发生，弱密码是可能被创建出来的。ClickHouse Cloud 自身需要堵上这个口子，社区也需要。

密码强制可以通过在服务端配置里加入 `password_complexity` 配置键来设置。下面是一个用 4 条规则强制高强度标准的例子：

```
$ cat /etc/clickhouse-server/config.d/rules.yaml
password_complexity:
  - rule:
    pattern: '.{12}'
    message: 'be at least 12 characters long'
  - rule:
    pattern: '\p{N}'
    message: contain at least 1 numeric character
  - rule:
    pattern: '\p{Lu}'
    message: contain at least 1 uppercase character
  - rule:
    pattern: '[^\p{L}\p{N}]'
    message: contain at least 1 special character
```

现在违反这条策略的尝试会报错，例如：

```
clickhouse-cloud:) CREATE USER vasyan IDENTIFIED WITH sha256_password BY 'qwerty123'

DB::Exception: Invalid password. The password should: be at least 12 characters long, contain at least 1 uppercase character, contain at least 1 special character.
```

我们始终建议用户用 `clickhouse-client` 来创建用户和设置密码。除了在客户端侧确认密码满足规则之外，它还保证明文密码从不会被传输到服务端。

## BSON 支持（Pavel Kruglov、Mark Polokhov）

BSON（Binary Javascript Object Notation）是 MongoDB 用于数据存储与网络传输的、二进制编码的 JSON 格式。虽然基于 JSON，它有几个优点：具体来说，它支持日期、二进制数据等额外类型，而且由于长度与数组索引被编码进格式本身，构建和扫描都更快。我们预期多数用户会在与 [mongodump](https://www.mongodb.com/docs/database-tools/mongodump/#mongodb-binary-bin.mongodump) 工具生成的 dump 打交道时用到它。

[Mongo 的示例数据集](https://www.mongodb.com/docs/atlas/sample-data/)提供了一些有用的例子来测试这个特性。假设你已经把这些数据[加载](https://www.mongodb.com/docs/atlas/sample-data/)到你的 Mongo 或 Atlas 实例中，用 ClickHouse 导出并查询再简单不过。下面我们用 [clickhouse-local](https://clickhouse.com/docs/en/operations/utilities/clickhouse-local/) 查询 [movies 数据集的 comments](https://www.mongodb.com/docs/atlas/sample-data/sample-mflix/#sample_mflix.comments)。

```
mongodump --uri="<mongo uri>/sample_mflix" --username=default --db=sample_mflix --collection=comments --out=comments

clickhouse-local

SELECT count()
FROM file('comments/sample_mflix/comments.bson', BSONEachRow)

┌─count()─┐
│   41079 │
└─────────┘

1 row in set. Elapsed: 0.236 sec. Processed 36.86 thousand rows, 21.18 MB (156.37 thousand rows/s., 89.84 MB/s.)


SELECT
    name,
    text
FROM file('comments/sample_mflix/comments.bson', BSONEachRow)
LIMIT 1
FORMAT Vertical

Query id: 7d522673-f124-4598-bdff-86b12f2905d1

Row 1:
──────
name: Mercedes Tyler
text: Eius veritatis vero facilis quaerat fuga temporibus. Praesentium expedita sequi repellat id. Corporis minima enim ex. Provident fugit nisi dignissimos nulla nam ipsum aliquam.

1 row in set. Elapsed: 0.048 sec.
```

## ClickHouse Keeper 的 Prometheus 端点（Antonio Andelic）

我们早就认为 ClickHouse Keeper 已可用于生产，并鼓励所有用户尽可能从 Zookeeper 迁移过来。但对一些用户来说，能像监控旧的 Zookeeper 实例那样监控部署中的 ClickHouse Keeper，是迁移的一道障碍。因此，本版本除了提升高请求率下的写入性能，我们还为 ClickHouse Keeper 增加了 Prometheus 端点，让你能监控集群中这个关键组件。希望这能解除一些迁移的阻塞，让更多用户受益于负载下更稳定的集群协调。

```
$ cat /etc/clickhouse-keeper/config.d/prometheus.yaml
prometheus:
	port: 9369
	endpoint: /metrics
```

> 💡 **译注**：Keeper 的监控难点在于它是 ClickHouse 集群的「控制面」——表结构、副本分配、分布式 DDL 都依赖它的一致性日志。ZooKeeper 时代有一套成熟的 mntr / 四字命令与 exporter 生态，缺了等价的可观测性，运维团队就不敢换。加上 Prometheus 端点之后，既有的告警规则和看板可以直接复用，迁移的风险边界才真正清楚：出问题时能看见，而不是只能等 DDL 卡住才发现。

## GROUP BY ALL（TaoFengLiu）

从 Postgres 这类 OLTP 数据库过来的 ClickHouse 新用户，很快会发现 ClickHouse 在几个地方与 ANSI SQL 不同。这往往是有意为之，因为我们认为这些差异让分析查询写起来更简单、更简明。但在少数情况下，我们确实有一些功能缺口，而且很希望能补上。其中之一就是在 `GROUP BY` 里使用 `ALL` 子句的能力。这个简单的特性让用户不必再从 `SELECT` 子句里重复抄一遍非聚合列，查询因此更短、写起来更快。既然我们热爱速度，你现在就能在 22.12 中使用这个特性——[感谢社区贡献](https://github.com/ClickHouse/ClickHouse/pull/42265)。

```
SELECT
	county,
	town,
	district,
	street,
	median(price) AS med_price,
	count() AS c
FROM uk_price_paid
WHERE toYear(date) = 2022
GROUP BY county, town, district, street
ORDER BY count() DESC
LIMIT 10

// 用 ALL 更简洁

SELECT
	county,
	town,
	district,
	street,
	median(price) AS med_price,
	count() AS c
FROM uk_price_paid
WHERE toYear(date) = 2022
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10
```

## 总结

- Join 算法现在有三个可用档位：`hash`/`parallel_hash` 最快但吃内存，`grace_hash` 用可控的额外内存换来远好于 `partial_merge` 的性能，`partial_merge` 只在内存极度紧张时作为兜底。
- `grace_hash` 的调优旋钮只有 `grace_hash_join_initial_buckets`。它的作用不是「越大越好」，而是避免运行时重分桶；初始值偏低会多扫一轮数据。
- 密码复杂度是**正则一条条叠加**的配置，`\p{N}`、`\p{Lu}`、`[^\p{L}\p{N}]` 这些 Unicode 类可以直接用；规则一改立即对新创建的用户生效。
- BSON 读取用 `BSONEachRow` 格式，配合 `clickhouse-local` 就能直接查 `mongodump` 产物，不需要先把数据导进 MongoDB 再导出。
- `GROUP BY ALL` 只对「`SELECT` 里的非聚合表达式」自动分组，聚合函数的结果不会被分组；它的价值在于减少改写查询时的重复劳动。
- Keeper 的 Prometheus 端点补上了可观测性缺口，是 ZooKeeper 迁移的最后一块拼图——迁移前建议先把这个端点接进既有看板。
