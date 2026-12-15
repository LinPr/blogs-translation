# 用 ClickHouse 把 Parquet 数据装进 MySQL

> 原文标题：Loading Parquet data into MySQL with ClickHouse
> 原文链接：https://clickhouse.com/blog/parquet-to-mysql-with-clickhouse
> 发布日期：2026-09-11

---

## 核心要点

- Parquet 到 MySQL 没有原生通道，本文用 `clickhouse-local` 一个二进制把两端接起来：`url()` 表函数读 Parquet，`mysql()` 表函数写 MySQL。
- 最小可复现环境是两条命令：`docker run` 起一个 `mysql:8.4`，`curl https://clickhouse.com | sh` 拿到 ClickHouse 二进制。
- 实测把 StackOverflow votes 的 `2024.parquet` 写入 MySQL 共 **2,296,977 行**，耗时 **16.6 秒**，峰值内存 **227 MiB**。
- 读写方向都能走 `mysql()`：既可以用 `INSERT INTO FUNCTION mysql(...)` 写，也可以在 `FROM mysql(...)` 里查。
- 内层查询有两种传法：直接写成子查询时 ClickHouse 会解析成语法树、翻译成 MySQL 方言；用 `query($sql$...$sql$)` 传字符串时则是**原样透传**，因此 `tuple()` 这类 ClickHouse 专有函数会报 `FUNCTION stackoverflow.tuple does not exist`。
- 凭据可以放在 `named_collections` 里，之后用 `mysql(mysql_demo, query=...)` 一行带过，不必每次重复主机、库名、用户名、密码。

## 导读

这是一篇很实用的「顺手工具」型文章：作者要为一个 ClickPipes 的 MySQL CDC 演示准备数据，需要把 Parquet 灌进 MySQL，发现没有原生路径，于是用 `clickhouse-local` 走 table function 一次搞定。文章真正的干货不在命令本身，而在 `mysql()` 表函数的两种查询传参方式——一种是 ClickHouse 解析后翻译方言，另一种是字符串透传——这个差别决定了哪些 SQL 能跑、哪些会报错。读者读完能直接照抄出一套本地可复现的 Parquet → MySQL 搬运流程，并知道凭据该怎么放。

---

几周前，我在为一个[面向 ClickPipes 的 MySQL CDC 连接器](https://clickhouse.com/blog/mysql-cdc-connector-for-clickpipes-is-now-generally-available)的视频做准备，需要把一些数据从 Parquet 文件弄进 MySQL。这件事没有原生做法，于是我决定用 [clickhouse-local](https://clickhouse.com/docs/concepts/features/tools-and-utilities/clickhouse-local)——我最喜欢用来做这类临时数据活儿的工具。

> 视频：[YouTube](https://www.youtube.com/embed/PNkIYSVz-AU)

## 准备 MySQL

视频里我用的是 AWS RDS for MySQL，但为了让复现更容易，这篇博客里我们用跑在本机的 MySQL。可以这样启动 MySQL：

```bash
docker run --name parquet-mysql \
    -p 127.0.0.1:3306:3306 \
    -e MYSQL_ROOT_PASSWORD=local-root-password \
    -e MYSQL_DATABASE=stackoverflow \
    -e MYSQL_USER=admin \
    -e MYSQL_PASSWORD=local-demo-password \
    -v parquet-mysql-data:/var/lib/mysql \
    mysql:8.4
```

## 准备 ClickHouse

我们用它的二进制来跑 ClickHouse，可以这样下载：

```bash
curl https://clickhouse.com | sh
```

然后启动它：

```bash
./clickhouse -mn \
--config-file ch-config.yaml \
--param_mysql_password "local-demo-password" \
--param_mysql_host "127.0.0.1:3306" \
--output-format Pretty
```

> **Tip**
>
> 我们以明文传入 MySQL 主机和密码，因为它跑在我们自己机器上。对生产系统，这些值应该存在环境变量里。

`ch-config.yaml` 的内容如下：

```yaml
echo: 0
users_config: ch-users.yaml
named_collections:
  mysql_demo:
    host: '127.0.0.01'
    port: 3306
    user: 'admin'
    password: 'local-demo-password'
    database: 'stackoverflow'
```

`ch-users.yaml` 包含默认用户的配置。named collection `mysql_demo` 里放着我们的 MySQL 凭据，本文后面会用到。

## 探索 StackOverflow 数据集

现在 MySQL 与 ClickHouse 都跑起来了，我们来看看数据集。我们要处理的是 StackOverflow 的 votes 数据，它在下面这个 S3 bucket 里：

```sql
SET url_base = 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/stackoverflow/parquet/votes/';
```

使用 `url` 表函数时，`url_base` 这个参数会被拼接到相对路径前面，这样我们就不必反复重复同一个基础 URL。可以这样描述该 bucket 里的 `2024.parquet` 文件：

```sql
DESCRIBE url('2024.parquet');
```

```shell
┌──────────────┬──────────────────────┐
│ name         │ type                 │
├──────────────┼──────────────────────┤
│ Id           │ Int64                │
│ PostId       │ Int64                │
│ VoteTypeId   │ Int64                │
│ CreationDate │ DateTime64(3, 'UTC') │
│ UserId       │ Int64                │
│ BountyAmount │ UInt64               │
└──────────────┴──────────────────────┘

6 rows in set. Elapsed: 0.445 sec.
```

## 在 MySQL 中建表

现在连上 MySQL：

```bash
docker exec -it parquet-mysql mysql -u admin -p stackoverflow
```

然后执行下面这条查询，建一张表来存这些数据：

```sql
CREATE TABLE votes_from_parquet
(
    Id           BIGINT NOT NULL PRIMARY KEY,
    PostId       BIGINT,
    VoteTypeId   BIGINT NOT NULL,
    CreationDate DATETIME(3) NOT NULL,
    UserId       BIGINT,
    BountyAmount BIGINT UNSIGNED DEFAULT 0
)
ENGINE = InnoDB;
```

```shell
Query OK, 0 rows affected (0.039 sec)
```

## 把数据写入 MySQL

回到 ClickHouse 来摄取数据。
我们要用 [`mysql`](https://clickhouse.com/docs/reference/functions/table-functions/mysql) 表函数，如下面这条查询所示：

```sql
INSERT INTO FUNCTION mysql(
    {mysql_host:String},     -- MySQL host
    'stackoverflow',         -- MySQL database
    'votes_from_parquet',    -- MySQL table
    'admin',                 -- MySQL user
    {mysql_password:String}  -- MySQL password
)
(Id, PostId, VoteTypeId, CreationDate, UserId, BountyAmount)
SELECT Id, PostId, VoteTypeId, CreationDate, UserId, BountyAmount
FROM url('2024.parquet');
```

```shell
2296977 rows in set. Elapsed: 16.609 sec. Processed 2.30 million rows, 21.63 MB (138.29 thousand rows/s., 1.30 MB/s.)
Peak memory usage: 227.31 MiB.
```

{{< figure src="/images/posts/clickhouse/blog-0733-parquet-to-mysql-with-clickhouse/01-flow.svg" caption="clickhouse-local 用 url() 流式读 Parquet，再通过 mysql() 表函数批量写入 MySQL，中间不产生落地表。" >}}

## 从 ClickHouse 查询 MySQL

我们还可以在 `FROM` 子句里用 `mysql` 表函数来查询 MySQL：

```sql
SELECT *
FROM mysql(
    {mysql_host:String},
    'stackoverflow',
    (
        SELECT count(*) AS `votes`
        FROM votes_from_parquet
        WHERE tuple(VoteTypeId, PostId) IN ((2, 37996101), (2, 802038))
    ),
    'admin',
    {mysql_password:String}
);
```

像这样把内层查询传进去时，它使用的是 ClickHouse 语法。ClickHouse 会把它解析成语法树，把受支持的 ClickHouse 结构转换成 MySQL 合法的 SQL，再把生成的查询发给 MySQL 执行。

```shell
┏━━━━━━━┓
┃ votes ┃
┡━━━━━━━┩
│     5 │
└───────┘

1 row in set. Elapsed: 1.708 sec.
```

另一种做法是把查询当作字符串传给 `query` 函数，但这时查询必须是 MySQL 的 SQL。ClickHouse 会把它当成不透明的字符串，直接发给 MySQL，不解析也不改写里面的 SQL。如果我们原样传进去，就会拿到异常：

```sql
SELECT *
FROM mysql(
    {mysql_host:String},
    'stackoverflow',
    query($sql$
        SELECT count(*) AS `votes`
        FROM votes_from_parquet
        WHERE tuple(VoteTypeId, PostId) IN ((2, 37996101), (2, 802038))
    $sql$),
    'admin',
    {mysql_password:String}
);
```

```shell
Received exception:
Code: 1000. DB::Exception: mysqlxx::BadQuery: FUNCTION stackoverflow.tuple does not exist while executing query: 'SELECT * FROM (
        SELECT count(*) AS `votes`
        FROM votes_from_parquet
        WHERE tuple(VoteTypeId, PostId) IN ((2, 37996101), (2, 802038))
    ) AS __subquery LIMIT 0' (127.0.0.1:3306). (POCO_EXCEPTION)
```

MySQL 里没有 `tuple`，所以它无法解析这条查询。但如果我们去掉 `tuple` 再发出去，就能正常工作：

```sql
SELECT *
FROM mysql(
    {mysql_host:String},
    'stackoverflow',
    query($sql$
        SELECT count(*) AS `votes`
        FROM votes_from_parquet
        WHERE (VoteTypeId, PostId) IN ((2, 37996101), (2, 802038))
    $sql$),
    'admin',
    {mysql_password:String}
);
```

## 用 named collection 从 ClickHouse 查询 MySQL

我们也可以用配置文件里 named collection 定义的凭据来查询 MySQL。可以这样查询服务器的 named collections：

```sql
SELECT *
FROM system.named_collections
FORMAT Vertical;
```

```shell
Row 1:
──────
name:         mysql_demo
collection:   {'database':'[HIDDEN]','host':'[HIDDEN]','password':'[HIDDEN]','port':'[HIDDEN]','user':'[HIDDEN]'}
source:       CONFIG
create_query:

1 row in set. Elapsed: 0.001 sec.
```

然后就可以把 `mysql_demo` 作为第一个参数传进去，查询以字符串形式提供：

```sql
SELECT *
FROM mysql(
    mysql_demo,
    query=$sql$
    SELECT count(*)
    FROM votes_from_parquet
    WHERE (VoteTypeId = 2 AND CreationDate = '2024-01-01')
    $sql$
);
```

```text
┌──────────┐
│ count(*) │
├──────────┤
│ 10067    │
└──────────┘

1 row in set. Elapsed: 1.100 sec.
```

最后再来一条查询，找出既有点赞又有踩的帖子：

```sql
SELECT * FROM mysql(mysql_demo, query = '
  SELECT PostId, upvotes, downvotes,
         upvotes + downvotes AS total_votes,
         ROUND(
           100.0 * LEAST(upvotes, downvotes) / (upvotes + downvotes),
           1
         ) AS balance_pct
        FROM
        (
          SELECT PostId, SUM(VoteTypeId = 2) AS upvotes,
                 SUM(VoteTypeId = 3) AS downvotes
          FROM votes_from_parquet
          WHERE VoteTypeId IN (2, 3)
          GROUP BY PostId
        ) AS vote_totals
  WHERE upvotes > 0 AND downvotes > 0
  ORDER BY LEAST(upvotes, downvotes) DESC, total_votes DESC
  LIMIT 10'
);
```

```shell
┌──────────┬─────────┬───────────┬─────────────┬─────────────┐
│ PostId   │ upvotes │ downvotes │ total_votes │ balance_pct │
├──────────┼─────────┼───────────┼─────────────┼─────────────┤
│ 69699772 │ 205     │ 23        │ 228         │ 10.1        │
│ 69713899 │ 53      │ 9         │ 62          │ 14.5        │
│ 62099904 │ 37      │ 8         │ 45          │ 17.8        │
│ 10032024 │ 7       │ 16        │ 23          │ 30.4        │
│ 78114790 │ 7       │ 12        │ 19          │ 36.8        │
│ 62477194 │ 7       │ 9         │ 16          │ 43.8        │
│ 72231704 │ 8       │ 7         │ 15          │ 46.7        │
│ 77766725 │ 7       │ 8         │ 15          │ 46.7        │
│ 78129981 │ 24      │ 6         │ 30          │ 20          │
│ 77767692 │ 6       │ 8         │ 14          │ 42.9        │
└──────────┴─────────┴───────────┴─────────────┴─────────────┘

10 rows in set. Elapsed: 8.883 sec.
```

## 结论

这篇博客里，我们用 ClickHouse 读取了一个 Parquet 文件、把内容装进 MySQL，并查询了结果。

全程不离开 ClickHouse 就能做完这些事，正是我喜欢 table function 的原因。而且 MySQL 只是其中一个选项。还有面向 [Postgres](https://clickhouse.com/docs/reference/functions/table-functions/postgresql)、[SQLite](https://clickhouse.com/docs/reference/functions/table-functions/sqlite) 和 [MongoDB](https://clickhouse.com/docs/reference/functions/table-functions/mongodb) 的 table function，这里只举几个例子。

> 💡 **译注**：把内层查询写成子查询还是写成 `query()` 字符串，差别不在语法糖，而在「谁来翻译 SQL」。写成子查询时，ClickHouse 先把这段 ClickHouse 方言解析成自己的语法树，再降级成 MySQL 能接受的 SQL——所以 `tuple(...) IN (...)` 这种 ClickHouse 写法能被它翻译、`count(*)` 也能被正确下推。而 `query()` 是纯透传：ClickHouse 只负责把字符串原文交给 MySQL 并取回结果，任何 ClickHouse 专有函数都会在 MySQL 侧报不存在。实用推论是——想在 MySQL 上跑 ClickHouse 风格的便利语法就用子查询形式，想用 MySQL 特有语法（窗口函数、`LEAST`、`GROUP_CONCAT` 等）必须用 `query()` 透传，两者不能混着用。

---

## 今天就开始

有兴趣看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1967-get-started-today-sign-up&utm_blogctaid=1967)

---

## 总结

- **最短路径**：`clickhouse-local` + `url()` 读 + `mysql()` 写，两条命令搭起环境，不需要任何中间落地表或 ETL 工具。
- **实测数字**：StackOverflow votes 的 `2024.parquet` 共 2,296,977 行、21.63 MB，写入 MySQL 用 16.6 秒，峰值内存 227 MiB——适合一次性搬运和本地验证，不是高频同步方案。
- **传参方式决定语义**：子查询形式由 ClickHouse 解析并翻译方言，`query()` 形式原样透传给 MySQL；`tuple()` 报错正说明了两者的边界，用哪个取决于你写的是哪种方言。
- **凭据不要硬编码**：`named_collections` 让主机、库名、用户名、密码集中在一处，之后 `mysql(mysql_demo, query=...)` 即可；文中的明文参数只是本地演示。
- **容易踩的坑**：`ch-config.yaml` 示例里的 host 写的是 `'127.0.0.01'`，多了一个 `0`，照抄会连不上；实际应以命令行传入的 `--param_mysql_host` 为准。
- **可扩展方向**：同样的 table function 机制也适用于 Postgres、SQLite、MongoDB，加载与回查都能在同一次会话里完成。
