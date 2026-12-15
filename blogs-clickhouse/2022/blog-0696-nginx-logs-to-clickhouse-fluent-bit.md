# 用 Fluent Bit 把 Nginx 日志发送到 ClickHouse

> 原文标题：Sending Nginx logs to ClickHouse with Fluent Bit
> 原文链接：https://clickhouse.com/blog/nginx-logs-to-clickhouse-fluent-bit
> 发布日期：2022-10-20
> 原文作者：Calyptia

---

## 核心要点

- 用 Fluent Bit 的 **`tail`（输入）+ `nest`（过滤）+ `http`（输出）** 三个插件，即可在 **5 分钟**内把 Nginx access 日志送进 ClickHouse，无需 Kafka 或中间代理。
- 关键技巧是 `nest` 过滤器把解析出的所有字段**嵌到 `log` 键下**，与 ClickHouse 侧的 `log JSON` 列对齐——这是 JSON 类型能自动推导 schema 的前提。
- 建表只需两列：`timestamp DateTime` 与 `log JSON`，引擎 `MergeTree ORDER BY tuple()`；JSON 类型当时仍是**实验特性**，需先 `SET allow_experimental_object_type = 1`。
- 写入通过 HTTP 接口完成，URI 里直接带 `INSERT INTO fluentbit.jsonlogs FORMAT JSONEachRow`；ClickHouse Cloud 用 **8443 + `tls on`**，自建非加密集群用 **8143 + `tls off`**。
- 用 `DESCRIBE TABLE ... SETTINGS describe_extend_object_types = 1` 可以反查出 JSON 列被自动展开成 `Tuple(agent, code, host, method, path, referer, remote, size, user)` 共 **9 个字段**。
- 查询时用点号路径访问 `log.code`，示例数据里 200 有 397 条、301 有 26 条、404 有 17 条、500 有 9 条；整个查询 **0.003 秒**完成。

## 导读

这篇是 Calyptia 系列文章的第一篇，目标是「最短路径」：不引入任何中间件，只用 Fluent Bit 一个二进制，把文件里的日志变成 ClickHouse 里可查的行。它值得读的地方不在于 `tail` 或 `http` 插件本身，而在于 JSON 类型与 `nest` 过滤器的配合——一旦结构对上了，你就获得了一张「不需要预先定义 schema」的表，可以随意加字段而不用改表结构。读完你能拿到一份可直接套用的 Fluent Bit 配置，以及这条路线当前的两个约束：JSON 类型是实验特性、写入是同步 HTTP 而非批量攒批。

---

![calypia-blog.png](https://clickhouse.com/uploads/calypia_blog_97dbedcd22.png)

这篇博客是一个系列的一部分：
  - [用 Fluent Bit 把 Kubernetes 日志发送到 ClickHouse](https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit)

## 引言

在 Uber [把这款极速数据库](https://www.uber.com/en-PT/blog/logging/)引入自家基础设施之后，ClickHouse 已成为接收日志的热门后端。所有数据存储都有一个共同挑战：如何从各种来源摄入数据。所幸，云原生计算基金会（CNCF）项目 Fluent Bit 已经为许多后端（例如 Amazon）解决了这个问题。Fluent Bit 是一个超快、轻量且高度可扩展的日志与指标处理器和转发器。

在这篇博客里，我们走一遍如何在 5 分钟内配置 Fluent Bit 把日志路由到 ClickHouse。下一篇文章中，我们将展示一个日常的可观测性用例：从 Kubernetes 采集并丰富日志。

## 环境

* Ubuntu 20.04 LTS，同时运行 ClickHouse 和 [Calypita Fluent Bit](https://calyptia.com/download/)（由 Fluent Bit 创作者提供的 LTS 版本）
* Fluent Bit v1.9.9

关于 ClickHouse，我们推荐试试我们的 serverless 版 [ClickHouse Cloud](https://clickhouse.cloud/signUp)，它有足够宽裕的免费试用额度，完全够跟着这篇博客做完。或者，本文所有说明也应兼容 22.6 以上的自管理版本。

## 创建 ClickHouse 数据库与表

第一步是在 ClickHouse 里创建一个数据库来存日志。可以通过 [clickhouse-client](https://clickhouse.com/docs/en/interfaces/cli/) 或 ClickHouse Cloud 控制台执行下面的命令：

```sql
CREATE DATABASE fluentbit
```

注意 **[JSON 类型](https://clickhouse.com/docs/en/sql-reference/data-types/json/)目前在 ClickHouse 核心数据库中还是实验特性**，在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 里默认不启用。如果用户希望在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 中使用这项能力，可以在启动服务后提交支持工单。

创建数据库之后，我们需要通过实验开关 `allow_experimental_object_type` 启用 JSON 对象类型：

```sql
SET allow_experimental_object_type = 1
```

设置好之后，就可以按给定结构创建表了。这会创建一个 `log` 字段，用来容纳所有 JSON 对象。

```sql
CREATE TABLE fluentbit.jsonlogs
(
    timestamp DateTime,
    log JSON
)
Engine = MergeTree ORDER BY tuple()
```

建好之后，我们就可以配置 Fluent Bit 发送数据了。

## 在 Ubuntu 上配置 Fluent Bit

以下说明使用的是 Fluent Bit 开源版。如果你有兴趣使用带额外高级特性的 LTS 版本，可以在[这里](https://calyptia.com/products/)了解 Calyptia 的产品。

为了演示，我们发送基础的 Nginx access 日志，并假设用户使用 Ubuntu 系统。其他系统的说明可以在[这里](https://docs.fluentbit.io/manual/installation/getting-started-with-fluent-bit#install-on-linux-packages)找到：

```bash
curl https://raw.githubusercontent.com/fluent/fluent-bit/master/install.sh | sh
```

这会把 Fluent Bit 安装到 /opt/fluent-bit。如果你需要一些测试用的 Nginx access 日志，可以从[这里](https://gist.githubusercontent.com/agup006/b936d299c11b60283bdaf05a12e334eb/raw/b87905c7ea1e21745dba87233666135ee61d0087/apache-access.log)下载一批模拟 access 日志，放到 `/var/log/access.log` 下。

```bash
sudo wget -O /var/log/access.log https://gist.githubusercontent.com/agup006/b936d299c11b60283bdaf05a12e334eb/raw/b87905c7ea1e21745dba87233666135ee61d0087/apache-access.log
sudo chmod a+r /var/log/access.log
```

作为 Fluent Bit 配置的高层介绍：我们会指定一组 [Inputs](https://docs.fluentbit.io/manual/pipeline/inputs)、[Filters](https://docs.fluentbit.io/manual/pipeline/filters) 和 [Outputs](https://docs.fluentbit.io/manual/pipeline/outputs)。在 Input 侧，我们使用 [`tail`](https://docs.fluentbit.io/manual/pipeline/inputs/tail) 插件，它负责读取 access 日志并用一种已知格式解析。

这些日志被解析之后，我们用 Fluent Bit 的 [Nest Filter](https://docs.fluentbit.io/manual/pipeline/filters/nest) 把所有字段嵌到一个名为 "log" 的字段之下，这样 ClickHouse 才能识别出 [JSON 对象](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-intro)将放在哪个字段里。

最后但同样重要的是，我们用 Fluent Bit 的 [HTTP output](https://docs.fluentbit.io/manual/pipeline/outputs/http) 插件配合几个参数把日志路由到 ClickHouse。从 URI 里可以看到，我们用的是前面创建的数据库和表。

{{< figure src="/images/posts/clickhouse/blog-0696-nginx-logs-to-clickhouse-fluent-bit/01-flow.svg" caption="Fluent Bit 的三个插件串成一条链路：tail 读文件并按 nginx_access 格式解析，nest 把字段收到 log 键下，HTTP output 用 JSONEachRow 写进 ClickHouse 的 JSON 列。" >}}

### Fluent Bit 配置

**注意：** 我们还需要指定默认用户的密码，好让 Fluent Bit 使用 HTTP Basic Authentication。对 [ClickHouse Cloud](https://clickhouse.cloud/signUp)，我们指定 8443 端口并通过 `tls on` 参数启用 SSL。使用自管理 ClickHouse 的用户，如果集群没有加密，可能需要用 8143 端口，并且需要显式设置使用 http，也就是 `tls off` 参数。

把下面的配置文件追加到 `/etc/fluent-bit/fluent-bit.conf`。

```ini
[INPUT]
    name tail
    path /var/log/access.log
    read_from_head true
    parser nginx_access

[FILTER]
    Name nest
    Match *
    Operation nest
    Wildcard *
    Nest_under log

[OUTPUT]
    name http
    tls on
    match *
    host <YOUR CLICKHOUSE CLOUD HOST>
    port 8443
    URI /?query=INSERT+INTO+fluentbit.jsonlogs+FORMAT+JSONEachRow
    format json_stream
    json_date_key timestamp
    json_date_format epoch
    http_user default
    http_passwd <YOUR PASSWORD>
```

如果使用 [ClickHouse Cloud](https://clickhouse.cloud/signUp)，创建集群时就会拿到你的连接凭据，例如：

![connect_cloud.png](https://clickhouse.com/uploads/connect_cloud_d46c740325.png)

用下面的命令运行 Fluent Bit，把日志发送到 ClickHouse：

```bash
/opt/fluent-bit/bin/fluent-bit -c /etc/fluent-bit/fluent-bit.conf
```

> 💡 **译注**：为什么这里必须用 `nest` 而不能直接把解析出的字段平铺？因为 ClickHouse 侧的列只有 `timestamp` 和 `log` 两个，平铺的 `code`、`host`、`path` 在表里找不到对应列，写入会失败或整行进 `log` 之外的位置。`nest` 的作用就是让「Fluent Bit 的记录结构」与「ClickHouse 的表结构」严格对齐——JSON 类型的价值是内部字段可以自由增减，但顶层键必须与列名一一对应。

## 在 ClickHouse 中搜索日志

在 ClickHouse 里执行下面的语句就能看到日志。不加 [FORMAT](https://clickhouse.com/docs/en/sql-reference/statements/select/format/#default-format) 选项时，我们看到的只是 JSON 的值。

```sql
SET output_format_json_named_tuples_as_objects = 1

SELECT * FROM fluentbit.jsonlogs FORMAT JSONEachRow
```

![logs.png](https://clickhouse.com/uploads/logs_9043688a6c.png)

把日志放进 ClickHouse 之后的一个好处是：我们可以做即席查询做分析，而不必预先指定任何 schema。用 [DESCRIBE](https://clickhouse.com/docs/en/sql-reference/statements/describe-table/) 命令加上 [`describe_extend_object_types`](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-semi-structured/#json-object-type) 设置，就能发现 jsonlogs 表里有哪些可用字段。

```sql
DESCRIBE TABLE fluentbit.jsonlogs
FORMAT Vertical
SETTINGS describe_extend_object_types = 1

Row 1:
──────
name:               timestamp
type:               DateTime
default_type:
default_expression:
comment:
codec_expression:
ttl_expression:

Row 2:
──────
name:               log
type:               Tuple(agent String, code String, host String, method String, path String, referer String, remote String, size String, user String)
default_type:
default_expression:
comment:
codec_expression:
ttl_expression:

2 rows in set. Elapsed: 0.001 sec.
```

我们可以执行下面的命令了解返回了多少种错误码——注意我们是通过点号分隔的 json 路径访问 code 字段的。

```sql
SELECT
    count(log.code) AS count,
    log.code AS code
FROM fluentbit.jsonlogs
GROUP BY log.code

┌─count─┬─code─┐
│    26 │ 301  │
│     9 │ 500  │
│   397 │ 200  │
│    17 │ 404  │
└───────┴──────┘

4 rows in set. Elapsed: 0.003 sec.
```

对于希望可视化这些日志的用户，我们推荐 Grafana 及其官方支持的 ClickHouse 插件。更多细节见[这里](https://clickhouse.com/docs/en/connect-a-ui/grafana-and-clickhouse)，可视化 JSON 日志的示例在[早前这篇文章](https://clickhouse.com/blog/visualizing-data-with-grafana)的末尾。下面展示的是上面那些数据在 Grafana 的 Logs 视图里的样子。

![grafana-logs.png](https://clickhouse.com/uploads/grafana_logs_a00eb90de0.png)

注意：请确保你的 Grafana 实例能访问你的 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 服务，并且 IP Access List 规则配置正确。

## 小结

在这篇文章中，我们用 Fluent Bit 和 JSON 类型把 Nginx 日志加载进了 ClickHouse。系列的下一篇文章里，我们将探讨一个常见的可观测性用例：采集 Kubernetes 日志。

*如果你对最新技术充满热情、热爱开源，我们目前正在为[集成团队](https://clickhouse.com/company/careers)招聘，非常期待收到你的消息。*

## 总结

- **三个插件就能跑通一条日志管道**：`tail` 负责增量读文件、`nest` 负责结构对齐、`http` 负责投递，中间不需要 Kafka、不需要额外 agent，这是「5 分钟」的真正含义。
- **JSON 类型省掉的是「提前定义 schema」这一步，不是「定义 schema」本身**：字段仍然会被推成具体类型（此例中 `code` 是 `String` 而不是整数），所以后续要做数值比较时还是得显式转换。
- **端口与 TLS 是自建集群最容易踩的地方**：Cloud 走 8443 + `tls on`，非加密自建集群走 8143 + `tls off`；端口写对但 `tls` 没配对，症状通常是连接被重置而不是报认证错误。
- **实验特性意味着要自带开关**：`allow_experimental_object_type` 是会话级 `SET`，换连接就失效；生产环境应把它写进用户 profile 或配置，否则 Fluent Bit 的写入会莫名失败。
- **同步 HTTP 写入不是攒批通道**：Fluent Bit 的 `http` output 会按 `Retry_Limit` 重试单批请求，适合中小流量；日志量大时应换成批处理输出或加一层缓冲，否则 ClickHouse 侧会看到大量小 part。
- **`DESCRIBE ... SETTINGS describe_extend_object_types = 1` 是排查 JSON 列的首选工具**：它能告诉你 ClickHouse 到底把半结构化数据推成了什么类型，比直接猜字段名可靠。
