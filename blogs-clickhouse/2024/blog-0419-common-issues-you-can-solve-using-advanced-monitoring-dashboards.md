# 用高级监控面板解决的常见问题

> 原文标题：Common issues you can solve using advanced monitoring dashboards
> 原文链接：https://clickhouse.com/blog/common-issues-you-can-solve-using-advanced-monitoring-dashboards
> 发布日期：2024-12-30
> 原文作者：Lionel Palacin

---

## 核心要点

- ClickHouse 自带一套**开箱可用的 Advanced Dashboard**，访问路径是 `<your_clickhouse_url>/dashboard`，OSS 与 Cloud 都有，无需额外安装组件。
- 自管理部署需要先启用 [`metric_log`](https://clickhouse.com/docs/en/operations/system-tables/metric_log) 与 [`asynchronous_metric_log`](https://clickhouse.com/docs/en/operations/system-tables/asynchronous_metric_log) 才有数据；Cloud 上这两个表默认已启用。
- 面板专用账号需要三类读权限（`system.dashboards`、`system.metric_log`、`system.asynchronous_metric_log`）外加两个特殊授权：`CREATE TEMPORARY TABLE ON *.*` 与 `REMOTE ON *.*`。
- 每张图就是 `system.dashboards` 里的一条 `title` + `query` 记录，因此**改图表就是改 SQL**，自定义图表可以通过 URL 参数传递，也可以建一张同构表插进去。
- 三个最能说明问题的信号：**Inserted Rows/sec 与 Max Parts for Partition 背离**说明写入没有攒批；**CPU 突增但 QPS 不变**说明有重查询；**Selected Rows/sec 突增**往往指向主键设计问题。
- 定位到峰值时间后，用 `system.query_log` 按 `event_time` 过滤并 `ORDER BY query_duration_ms DESC`，就能找回当时具体是哪条查询读了多少行。

## 导读

生产环境监控数据库不是可选项——你需要随时知道部署是否健康，才能在故障发生前干预、发生后定位。这篇文章介绍 ClickHouse 自带的 Advanced Dashboard：它由哪些系统表供数、怎么开权限、默认有哪些图表，以及怎么把图表改成自己关心的指标。真正的价值在后半段：作者用三个具体场景演示如何从图上的一个尖峰出发，一步步落到 `system.query_log` 里的具体 SQL，其中还包含一组真实对比——同一查询在无主键表上读出 1.5 亿行、在有主键表上只读 624 万行，耗时从 37 秒降到 3 秒。

---

在生产环境监控数据库系统不是可选项；必须有对部署健康状况的总体视角，才能预防或解决故障。

在 ClickHouse，我们非常清楚这一点，所以 ClickHouse 默认自带一组预定义的监控高级面板。**[Advanced Dashboard](https://clickhouse.com/docs/en/operations/system-tables/dashboards)** 是一个轻量工具，用来给你对 ClickHouse 系统及其运行环境的深度洞察，帮你提前发现性能瓶颈、系统故障与低效之处。

Advanced Dashboard 在 ClickHouse OSS（开源软件）与 Cloud 中都可用。无论你是管理高查询负载的数据工程师，还是负责 ClickHouse 可用性的 SRE，高级面板都能让你有效地监控与排障。

## 高级面板怎么开始用

高级面板开箱即用。取决于你的环境，可能需要启用[metric log](https://clickhouse.com/docs/en/operations/system-tables/metric_log)与[异步 metric log](https://clickhouse.com/docs/en/operations/system-tables/asynchronous_metric_log)才能给默认可视化供数。如果你跑在 ClickHouse Cloud 上，这些默认已启用，不需要额外配置。

要启用它们，按[全局设置文档](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#metric_log)的说明编辑服务器配置文件 `/etc/clickhouse-server/config.d/metric_log.xml`：

```xml
<clickhouse>
    <metric_log>
        <database>system</database>
        <table>metric_log</table>
        <flush_interval_milliseconds>7500</flush_interval_milliseconds>
        <collect_interval_milliseconds>1000</collect_interval_milliseconds>
        <max_size_rows>1048576</max_size_rows>
        <reserved_size_rows>8192</reserved_size_rows>
        <buffer_size_rows_flush_threshold>524288</buffer_size_rows_flush_threshold>
        <flush_on_crash>false</flush_on_crash>
    </metric_log>
    <asynchronous_metric_log>
        <database>system</database>
        <table>asynchronous_metric_log</table>
        <flush_interval_milliseconds>7500</flush_interval_milliseconds>
        <collect_interval_milliseconds>1000</collect_interval_milliseconds>
        <max_size_rows>1048576</max_size_rows>
        <reserved_size_rows>8192</reserved_size_rows>
        <buffer_size_rows_flush_threshold>524288</buffer_size_rows_flush_threshold>
        <flush_on_crash>false</flush_on_crash>
    </asynchronous_metric_log>
</clickhouse>
```

ClickHouse 服务器起来之后，高级面板就能在下面这个地址访问：

`<your_clickhouse_url>/dashboard`

![advanced_dashboard_screen1.png](https://clickhouse.com/uploads/advanced_dashboard_screen1_4332a42059.png)

默认情况下你可以用 `default` 用户登录访问面板。不过建议为此专门建一个用户。

要运行默认的可视化，该用户需要以下读权限：

-   [system.dashboards](https://clickhouse.com/docs/en/operations/system-tables/dashboards) 表：可视化定义存在这里。
-   [system.metric_log](https://clickhouse.com/docs/en/operations/system-tables/metric_log) 表：这里保存来自 system.metrics 与 system.events 两张表的指标值历史。
-   [system.asynchronous_metric_log](https://clickhouse.com/docs/en/operations/system-tables/asynchronous_metric_log) 表：这里保存 system.asynchronous_metrics 的历史值。

访问用户还需要两个特殊授权：`CREATE TEMPORARY TABLE ON *.*` 与 `REMOTE ON *.*`。

我们来为实验创建一个面板用户：

```sql
-- Create dashboard user
CREATE USER dashboard_user IDENTIFIED BY <password>;

-- Create dashboard role and assign to dashboard_user
CREATE ROLE dashboard;
GRANT dashboard TO dashboard_user;

-- Grant rights to access advanced dashboards
GRANT REMOTE ON *.* to dashboard;
GRANT CREATE TEMPORARY TABLE on *.* to dashboard;
GRANT SELECT ON system.metric_log to dashboard;
GRANT SELECT ON system.asynchronous_metric_log to dashboard;
GRANT SELECT ON system.dashboards to dashboard;
```

用户名可以通过 URL 参数提供：`<your_clickhouse_url>/dashboard?user=dashboard`。

![advanced_dashboard_screen2.png](https://clickhouse.com/uploads/advanced_dashboard_screen2_4b36188072.png)

输入你创建面板用户时用的密码即可登录。

顶栏可以看到应用加载面板定义所用的 SQL 查询。

```sql
-- Load dashboard definition
SELECT title, query FROM system.dashboards WHERE dashboard = 'Overview'
```

面板字段的查询过滤器被设为 "Overview"。不同的面板集合面向不同用途。默认情况下，一组面板面向本地部署（"Overview"），另一组面向 Cloud 部署（"Cloud Overview"）。

## 开箱即用的可视化

高级面板里的默认图表用于提供对 ClickHouse 系统的实时可见性。下面逐个说明每张图表，并按三类分组以便浏览。

**ClickHouse 专属**：

这些指标用来监控 ClickHouse 实例的健康与性能。

-   Queries Per Second：跟踪正在处理的查询速率。
-   Selected Rows/Sec：表示查询正在读取的行数。
-   Inserted Rows/Sec：衡量数据摄取速率。
-   Total MergeTree Parts：显示 MergeTree 表中活动 part 的数量，有助于发现未攒批的插入。
-   Max Parts for Partition：突出显示任一分区中最大的 part 数量。
-   Queries Running：显示当前正在执行的查询数。
-   Selected Bytes Per Second：表示查询正在读取的数据量。

**系统健康专属**：

监控底层系统与观察 ClickHouse 本身同样重要。

-   IO Wait：跟踪 I/O 等待时长。
-   CPU Wait：衡量由 CPU 资源争抢造成的延迟。
-   Read From Disk：跟踪从磁盘或块设备读取的字节数。
-   Read From Filesystem：跟踪从文件系统读取的字节数，包含 page cache。
-   Memory (tracked, bytes)：显示被 ClickHouse 跟踪的进程的内存使用量。
-   Load Average (15 minutes)：报告系统当前的 15 分钟负载均值。
-   OS CPU Usage (Userspace)：运行用户态代码占用的 CPU。
-   OS CPU Usage (Kernel)：运行内核代码占用的 CPU。

**ClickHouse Cloud 专属**：

ClickHouse Cloud 用对象存储（S3 类型）存放数据，监控这个接口有助于发现问题。

-   S3 Read wait：衡量对 S3 读请求的延迟。
-   S3 read errors per second：跟踪读错误率。
-   Read From S3 (bytes/sec)：跟踪从 S3 存储读取数据的速率。
-   Disk S3 write req/sec：监控对 S3 存储的写操作频率。
-   Disk S3 read req/sec：监控对 S3 存储的读操作频率。
-   Page cache hit rate：page cache 的命中率。
-   Filesystem cache hit rate：文件系统缓存的命中率。
-   Filesystem cache size：文件系统缓存的当前大小。
-   Network send bytes/sec：跟踪入向网络流量的当前速度。
-   Network receive bytes/sec：跟踪出向网络流量的当前速度。
-   Concurrent network connections：跟踪当前并发网络连接数。

{{< figure src="/images/posts/clickhouse/blog-0419-common-issues-you-can-solve-using-advanced-monitoring-dashboards/01-flow.svg" caption="Advanced Dashboard 的三层结构：metric_log 与 asynchronous_metric_log 提供指标历史，system.dashboards 存图表定义，浏览器以专用用户执行这些 SQL 并画图。" >}}

> 💡 **译注**：为什么这套面板「加一张图只是插一条记录」却不能随手乱加？因为面板的每条 `query` 都是由浏览器以面板用户的身份直接打到 ClickHouse 上的，它既享受不到查询缓存之外的特殊待遇，也不是预先算好的物化结果。这意味着每多一张图，就多一条周期性执行的真实查询，指标窗口越长（`{seconds:UInt32}`）、`merge('system', '^asynchronous_metric_log')` 扫的表越多，代价越明显。这也是官方建议单独建 `dashboard_user` 而不是用 `default` 的真正原因——不只是权限最小化，更是为了让这些查询可以被单独限流、单独观察。

## 自定义默认图表

每张可视化都关联一条给它供数的 SQL 查询。点击铅笔图标即可编辑这条查询。

![advanced_dashboard_screen3.png](https://clickhouse.com/uploads/advanced_dashboard_screen3_c5eb28108c.png)

在那里你可以按需修改查询。也可以添加自己的图表：点击 "Add chart"，然后在新添加的图表里编辑查询。例如，我们加一张跟踪主键所占用内存的图表。下面是给这张可视化供数的 SQL 查询。

```sql
SELECT toStartOfInterval(event_time, INTERVAL {rounding:UInt32} SECOND)::INT AS t, avg(value) FROM merge('system', '^asynchronous_metric_log') WHERE event_date >= toDate(now() - {seconds:UInt32}) AND event_time >= now() - {seconds:UInt32} AND metric = 'TotalPrimaryKeyBytesInMemory' GROUP BY t ORDER BY t WITH FILL STEP {rounding:UInt32}
```

注意通过 Web 应用添加的图表只会被编码成查询参数，因此很容易加书签。

如果你想要更稳妥的做法，可以把新的可视化直接存进 ClickHouse。

首先，创建一张与默认 `system.dashboards` 表结构相同的新表。

```sql
-- Create a separate database
CREATE DATABASE custom;

-- Create the custom dashboard table
CREATE TABLE custom.dashboards
(
    `dashboard` String,
    `title` String,
    `query` String
) ORDER BY ()
```

然后把你的自定义可视化插入这张表。

```sql
-- Total size primary keys visualization query
INSERT INTO custom.dashboards (dashboard, title, query)
VALUES (
    'Overview',
    'Total primary keys size',
    'SELECT toStartOfInterval(event_time, INTERVAL {rounding:UInt32} SECOND)::INT AS t, avg(value) FROM merge(\'system\', \'^asynchronous_metric_log\') WHERE event_date >= toDate(now() - {seconds:UInt32}) AND event_time >= now() - {seconds:UInt32} AND metric = \'TotalPrimaryKeyBytesInMemory\' GROUP BY t  ORDER BY t WITH FILL STEP  {rounding:UInt32}'
);
```

有了这条查询，你就能在 Web 应用里把自定义数据库中的面板定义与默认定义合并起来。

```sql
SELECT title, query FROM merge(REGEXP('custom|system'),'dashboards') WHERE dashboard = 'Overview'
```

确保面板用户对自定义数据库有正确的授权。

## 用高级面板定位问题

拥有这样一个对 ClickHouse 服务健康状况的实时视图，对在问题影响业务之前加以缓解、或直接解决它们都有极大帮助。下面是几个可以用高级面板发现的问题。

### 未攒批的插入

正如最佳实践文档所述，建议始终以[批量方式](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts)向 ClickHouse 插入数据。

批大小合理的批量插入能减少摄取过程中创建的 [part 数量](https://clickhouse.com/docs/en/parts)，从而带来更高效的磁盘写入与更少的合并操作。

发现插入未达最优的关键指标是 **Inserted Rows/sec** 与 **Max Parts for Partition**。

![advanced_dashboard_screen4.png](https://clickhouse.com/uploads/advanced_dashboard_screen4_705b38951e.png)

上面这个例子显示，在 13 点到 14 点之间，**Inserted Rows/sec** 与 **Max Parts for Partition** 出现了两个尖峰。这说明我们以合理的速度摄取数据。

之后在 16 点以后，我们看到 **Max Parts for Partition** 又有一次大的尖峰，但 **Inserted Rows/sec** 速度非常慢。也就是说产生了大量 part，却只写入很少的数据，这说明 part 的大小没有达到最优。

### 资源密集的查询

跑消耗大量资源（例如 CPU 或内存）的 SQL 查询很常见。但监控这些查询、理解它们对部署整体性能的影响很重要。

如果查询吞吐没变、资源消耗却突然变化，就可能意味着有更昂贵的查询在执行。取决于你在跑什么查询，这可能是预期内的，但能从高级面板发现它们是好事。

下面是一个 CPU 使用率出现峰值、而每秒执行查询数没有明显变化的例子。

![advanced_dashboard_screen5.png](https://clickhouse.com/uploads/advanced_dashboard_screen5_0af9049d66.png)

### 糟糕的主键设计

用高级面板还能发现的另一个问题是主键设计不佳。如[文档](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#a-table-with-a-primary-key)所述，选择最贴合用例的主键，能通过减少 ClickHouse 执行查询所需读取的行数来大幅提升性能。

可以用来发现主键改进空间的一个指标是 **Selected Rows per second**。被选中行数突然出现峰值，既可能意味着整体查询吞吐上升，也可能意味着有些查询为了完成要选中极大量的行。

![advanced_dashboard_screen6.png](https://clickhouse.com/uploads/advanced_dashboard_screen_6_70d24d6fd6.png)

用时间戳作为过滤条件，你可以在 `system.query_log` 表里找到峰值那一刻执行的查询。

我们跑一条查询，显示上午 11:20 到 11:30 之间执行的所有查询，看看哪些查询读了太多行。

```sql
SELECT
    type,
    event_time,
    query_duration_ms,
    query,
    read_rows,
    tables
FROM system.query_log
WHERE has(databases, 'default') AND (event_time >= '2024-12-23 11:20:00') AND (event_time <= '2024-12-23 11:30:00') AND (type = 'QueryFinish')
ORDER BY query_duration_ms DESC
LIMIT 5
FORMAT VERTICAL

Row 1:
──────
type:              QueryFinish
event_time:        2024-12-23 11:22:55
query_duration_ms: 37407
query:             SELECT
    toStartOfMonth(review_date) AS month,
    any(product_title),
    avg(star_rating) AS avg_stars
FROM amazon_reviews_no_pk
WHERE
    product_category = 'Home'
GROUP BY
    month,
    product_id
ORDER BY
    month DESC,
    product_id ASC
LIMIT 20
read_rows:         150957260
tables:            ['default.amazon_reviews_no_pk']

Row 2:
──────
type:              QueryFinish
event_time:        2024-12-23 11:26:50
query_duration_ms: 7325
query:             SELECT
    toStartOfMonth(review_date) AS month,
    any(product_title),
    avg(star_rating) AS avg_stars
FROM amazon_reviews_no_pk
WHERE
    product_category = 'Home'
GROUP BY
    month,
    product_id
ORDER BY
    month DESC,
    product_id ASC
LIMIT 20
read_rows:         150957260
tables:            ['default.amazon_reviews_no_pk']

Row 3:
──────
type:              QueryFinish
event_time:        2024-12-23 11:24:10
query_duration_ms: 3270
query:             SELECT
    toStartOfMonth(review_date) AS month,
    any(product_title),
    avg(star_rating) AS avg_stars
FROM amazon_reviews_pk
WHERE
    product_category = 'Home'
GROUP BY
    month,
    product_id
ORDER BY
    month DESC,
    product_id ASC
LIMIT 20
read_rows:         6242304
tables:            ['default.amazon_reviews_pk']

Row 4:
──────
type:              QueryFinish
event_time:        2024-12-23 11:28:10
query_duration_ms: 2786
query:             SELECT
    toStartOfMonth(review_date) AS month,
    any(product_title),
    avg(star_rating) AS avg_stars
FROM amazon_reviews_pk
WHERE
    product_category = 'Home'
GROUP BY
    month,
    product_id
ORDER BY
    month DESC,
    product_id ASC
LIMIT 20
read_rows:         6242304
tables:            ['default.amazon_reviews_pk']
```

在这个小例子里，我们看到同一条查询分别在 `amazon_reviews_no_pk` 与 `amazon_reviews_pk` 两张表上执行。可以推测有人正在为 `amazon_reviews` 表测试一种主键方案。

## 结语

这篇文章里我们了解了 ClickHouse 的[高级面板](https://clickhouse.com/docs/en/operations/system-tables/dashboards)特性，怎么开始用它，以及可以用它解决或发现的一些常见问题。

这个轻量监控工具在 ClickHouse 中开箱可用，无论你选哪种部署方式。

话虽如此，如果你想用自己惯用的监控工具来监控 ClickHouse，我们也鼓励你这么做，文档里有[Prometheus](https://clickhouse.com/docs/en/integrations/prometheus) 等示例。

最后，你也可以探索 ClickHouse Cloud 专属的新[面板](https://clickhouse.com/docs/en/cloud/manage/dashboards)特性，它可以创建更丰富的可视化。

## 总结

- **先确认供数链路。** 自管理部署要显式启用 `metric_log` 与 `asynchronous_metric_log`，否则面板是空的；Cloud 默认已开。
- **权限要单独开。** 面板用户除了三张系统表的 SELECT，还要 `CREATE TEMPORARY TABLE ON *.*` 和 `REMOTE ON *.*`，所以别图省事用 `default`。
- **图表即 SQL。** 图表定义就是 `system.dashboards` 里的一行，改 SQL 就改了图；要持久化就建同构表再往里面插，然后用 `merge(REGEXP('custom|system'),'dashboards')` 合并查询。
- **三个信号对应三类病因。** `Max Parts for Partition` 涨而 `Inserted Rows/sec` 不涨 = 没攒批；CPU 涨而 QPS 不变 = 有重查询；`Selected Rows/sec` 突增 = 主键可能选错。
- **从图落到查询靠 `system.query_log`。** 按峰值时间段过滤 `event_time`、只看 `type = 'QueryFinish'`，再按 `query_duration_ms` 降序，就能拿到具体的 `read_rows` 与 `tables`。
- **主键的收益可以被量化。** 示例里同一条查询，无主键表读 150,957,260 行、37.4 秒；有主键表读 6,242,304 行、3.27 秒，读放大相差 24 倍。
