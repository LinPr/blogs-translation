# 用 ClickHouse 做 webhook 端点，并用 HMAC 校验来源

> 原文标题：Using ClickHouse as a webhook endpoint with HMAC verification
> 原文链接：https://clickhouse.com/blog/clickhouse-webhook-endpoint
> 发布日期：2026-02-20
> 原文作者：Mark Needham

---

## 核心要点

- ClickHouse **25.12** 引入 [`HMAC` 函数](https://clickhouse.com/blog/clickhouse-release-25-12#hmac)，配合 `getClientHTTPHeader` 读请求头，就能在库内完成 webhook 签名校验，把伪造请求挡在落表之前。
- 经典三段式：`webhook_staging` 收全量、物化视图当 SQL 触发器验签、`webhook_logs` 只留通过的行——**不匹配的行根本不会写入目标表**。
- 关键设置是 `allow_get_client_http_header=1`，因为读取客户端 HTTP 头默认是关闭的。
- 端点本身就是一个 URL：`INSERT INTO webhook_staging (raw_payload) FORMAT RawBLOB`，`RawBLOB` 让整个请求体被当作单个字符串，不做解析。
- 生产环境应使用 `Null` 引擎做 staging 表加独立用户最小授权，而不是示例里的 `MergeTree` 加默认管理员。
- 已用 GitHub webhook（`X-GitHub-Event` 头 + `X-Hub-Signature-256`）在 ClickHouse Cloud 上端到端验证。

## 导读

Webhook 端点通常意味着要写一个 HTTP 服务：收请求、验签、解析 JSON、再写库——一个自己维护的小服务，多一处故障点。ClickHouse 本身就能通过 HTTP 接口接受 `INSERT`，25.12 又补上了 `HMAC` 函数，于是「验签」这件事可以直接写成物化视图里的一个 `WHERE` 条件。这篇文章用一条完整可复现的路径演示了这套做法：先本地起三张表跑通伪造请求被丢弃的效果，再接到真实 GitHub 仓库上验证。读完你能拿到可直接复制的建表语句、端点 URL 构造方式和最小权限用户配置。

---

## webhook 模式

ClickHouse 一个很妙的能力是可以用物化视图把表串起来：数据先摄入一张表，物化视图充当 SQL 触发器，结果再写入另一张表。

再叠加 `Null` 表引擎就更强了。`Null` 引擎不存数据，而是把它收到的一切转发给所有连接的物化视图——这让它成为完美的 staging 层。

于是就有了一个干净的三段式：

1. 一张 staging 表接收所有到来的数据
2. 一个物化视图校验并转换它
3. 一张最终表只保存通过校验的数据

{{< figure src="/images/posts/clickhouse/blog-0376-clickhouse-webhook-endpoint/01-flow.svg" caption="三段式：staging 表收下每个请求，物化视图用 HMAC 重算签名并比对，只有匹配的行才被写入 logs 表。" >}}

## 建表

看看在 ClickHouse 里怎么把这套东西搭起来。
想跟着动手的话，你需要一个跑着的 ClickHouse 服务器或 ClickHouse Cloud 服务。

先创建 staging 表：

```sql
CREATE TABLE webhook_staging (
    received_at DateTime DEFAULT now(),
    raw_payload String,
    signature String DEFAULT getClientHTTPHeader('X-Hub-Signature-256')
) ENGINE = MergeTree()
ORDER BY received_at
SETTINGS allow_get_client_http_header=1;
```

`allow_get_client_http_header` 这个设置是必需的，因为读取客户端 header 默认被禁用。

> 我们用 `MergeTree` 引擎创建 `webhook_staging`，是为了能调试到来的请求。在生产系统中我们会用 `Null` 引擎，并且可能再加一个物化视图来捕获无效请求。

接下来是一张只存已验证行的表：

```sql
CREATE TABLE webhook_logs (
    received_at DateTime,
    payload JSON
) ENGINE = MergeTree()
ORDER BY received_at;
```

最后是一个负责校验数据的物化视图：

```sql
CREATE MATERIALIZED VIEW webhook_validator TO webhook_logs AS
SELECT
    received_at,
    raw_payload::JSON as payload
FROM webhook_staging
WHERE signature = 'sha256=' || lower(hex(HMAC('SHA256', raw_payload, 'my_secret_key')));
```

我们把请求头里带来的签名，与用共享密钥算出的期望签名做比较。
我们的共享密钥是 `my_secret_key`。

如果到来的行与期望签名不匹配，它就不会被写入 `webhook_logs` 表。

> 💡 **译注**：把校验放进物化视图，实质上是把「鉴权」从应用层挪到了数据层的写入路径上。好处是没有中间服务可以被打穿——`webhook_logs` 这张表在物理上只会收到通过校验的数据，后面的查询、下游物化视图都不需要再考虑脏数据。代价是验签必须在 `INSERT` 的同步路径上完成，所以 `HMAC` 的计算开销会直接计入写入延迟；对高频 webhook 建议用 `Null` 引擎省掉 staging 的存储成本，把物化视图只留验证这一层。

## 创建一个受限用户

在自己机器上做实验时用默认管理员用户就行，但生产系统里更安全的做法是创建一个只带最小权限的专用用户。
我们创建的这个用户会被用在稍后构造的 webhook URL 里。

先创建用户：

```sql
CREATE USER webhook_receiver
IDENTIFIED WITH sha256_hash
BY 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855';
```

这个哈希是空字符串的 SHA256，所以构造 webhook URL 时不需要密码。

接着给这个用户授予它需要的权限：

```sql
GRANT INSERT ON default.webhook_staging TO webhook_receiver;
GRANT SELECT ON default.webhook_staging TO webhook_receiver;
GRANT SHOW TABLES ON default.webhook_staging TO webhook_receiver;
GRANT SHOW DATABASES ON default.* TO webhook_receiver;
```

如果想更谨慎，还可以给这个用户施加限流以防止被滥用。

## 构造 webhook URL

ClickHouse 接受通过 HTTP 的插入，这意味着整个 webhook 端点就是一个内嵌了 `INSERT` 查询的 URL：

```
http://localhost:8123/?user=webhook_receiver&query=INSERT+INTO+webhook_staging+(raw_payload)+FORMAT+RawBLOB
```

关键部分：

- `user=webhook_receiver`——我们创建的受限用户
- `query=INSERT INTO webhook_staging (raw_payload) FORMAT RawBLOB`——URL 编码后的查询，用于插入原始请求体

`FORMAT RawBLOB` 让 ClickHouse 把整个请求体当作单个字符串值，而不是尝试解析它。

然后我们可以发一个合法请求来测试，也就是用正确密钥计算签名的那个：

```bash
PAYLOAD='{"event":"user_login","user_id":456}'
SIGNATURE=$(echo -n "$PAYLOAD" | openssl dgst -sha256 -hmac "my_secret_key" | cut -d' ' -f2)

curl -X POST "http://localhost:8123/?user=webhook_receiver&allow_get_client_http_header=1&query=INSERT%20INTO%20webhook_staging%20(raw_payload)%20FORMAT%20RawBLOB" \
  -H "X-Hub-Signature-256: sha256=$SIGNATURE" \
  -d "$PAYLOAD"
```

现在用 ClickHouse Client 连上我们的 ClickHouse 服务器：

```bash
clickhouse client
```

然后可以查询 `webhook_staging` 和 `webhook_logs` 的内容：

```sql
SELECT * FROM webhook_staging;
```

```shell
Row 1:
──────
received_at: 2026-02-20 15:42:22
raw_payload: {"event":"user_login","user_id":456}
signature:   sha256=5a23c796b6248c725a6ec7fc2cf0788117d69d376ee6241f411a8887297d3ca4

1 row in set. Elapsed: 0.001 sec.
```

```sql
SELECT * FROM webhook_logs;
```

```shell
Row 1:
──────
received_at: 2026-02-20 15:42:22
payload:     {
    "event": "user_login",
    "user_id": 456
}

1 row in set. Elapsed: 0.003 sec.
```

两张表都有数据。现在换个密钥来算签名，再发一次请求：

```bash
PAYLOAD='{"event":"user_login","user_id":456}'
SIGNATURE=$(echo -n "$PAYLOAD" | openssl dgst -sha256 -hmac "rogue_key" | cut -d' ' -f2)

curl -X POST "http://localhost:8123/?user=webhook_receiver&allow_get_client_http_header=1&query=INSERT%20INTO%20webhook_staging%20(raw_payload)%20FORMAT%20RawBLOB" \
  -H "X-Hub-Signature-256: sha256=$SIGNATURE" \
  -d "$PAYLOAD"
```

再对 `webhook_staging` 跑一次查询：

```shell
Row 1:
──────
received_at: 2026-02-20 15:43:21
raw_payload: {"event":"user_login","user_id":456}
signature:   sha256=01f65041f2505f2b245f3caff410913a22a0ff8c7e8414c9fe1e861359973a7a

Row 2:
──────
received_at: 2026-02-20 15:42:22
raw_payload: {"event":"user_login","user_id":456}
signature:   sha256=5a23c796b6248c725a6ec7fc2cf0788117d69d376ee6241f411a8887297d3ca4

2 rows in set. Elapsed: 0.002 sec.
```

再看 `webhook_logs`：

```shell
Row 1:
──────
received_at: 2026-02-20 15:42:22
payload:     {
    "event": "user_login",
    "user_id": 456
}

1 row in set. Elapsed: 0.004 sec.
```

`webhook_staging` 多了一行，`webhook_logs` 没有——签名对不上，物化视图把它丢掉了。

## GitHub webhook

本地跑通这套模式后，我们用 ClickHouse Cloud 把它接到一个真实的 GitHub 仓库上。结构几乎一样，只有一处不同——staging 表多了一列 `event_type`（来自 GitHub 发送的 `X-GitHub-Event` 头），`webhook_logs` 也多了一列 `event_type`。

> 原文此处嵌入了配套视频：[在 YouTube 观看](https://www.youtube.com/embed/9-2N58cZhoQ)

下面的查询会创建我们的表与物化视图。

```sql
CREATE TABLE webhook_staging (
    received_at DateTime DEFAULT now(),
    raw_payload String,
    event_type String DEFAULT getClientHTTPHeader('X-GitHub-Event'),
    signature String DEFAULT getClientHTTPHeader('X-Hub-Signature-256')
) ENGINE = MergeTree()
ORDER BY received_at
SETTINGS allow_get_client_http_header=1;
```

```sql
CREATE TABLE webhook_logs (
    received_at DateTime,
    event_type String,
    payload JSON
) ENGINE = MergeTree()
ORDER BY received_at;
```

```sql
CREATE MATERIALIZED VIEW webhook_validator TO webhook_logs AS
SELECT
    received_at,
    event_type,
    raw_payload::JSON as payload
FROM webhook_staging
WHERE signature = 'sha256=' || lower(hex(HMAC('SHA256', raw_payload, 'my_secret_key')));
```

在 ClickHouse Cloud 里点击 **Connect** 拿到你的集群 URL，然后用同样的方式构造 webhook URL——只要把 `localhost:8123` 换成你的 Cloud 主机，并加上 `allow_get_client_http_header=1`：

```
https://<host>:8443/?user=webhook_receiver&allow_get_client_http_header=1&query=INSERT+INTO+webhook_staging+(raw_payload)+FORMAT+RawBLOB
```

### 配置 GitHub webhook

在你的 GitHub 仓库里进入 **Settings → Webhooks → Add webhook**：

1. 把你的 ClickHouse URL 粘贴到 **Payload URL**
2. 把 **Content type** 设为 `application/json`
3. 在 **Secret** 字段输入你的密钥——它必须与物化视图里的 `my_secret_key` 一致
4. 选择要发送哪些事件（一开始用 push 事件就够了）
5. 点击 **Add webhook**

![GitHub webhook 配置](https://clickhouse.com/uploads/2026_02_20_15_48_01_9837c2f742.png)

GitHub 会立刻发送一个 `ping` 事件。刷新 webhook 页面，你应该能看到 "Last delivery was successful"。

![投递成功](https://clickhouse.com/uploads/2026_02_20_15_48_31_e808d6d9c3.png)

### 验证它工作了

然后我们可以点击表名来查看每张表的内容。

你应该在两张表里都能看到 `ping` 事件，这证明 HMAC 校验通过了。现在对仓库做点改动——往分支提交、开 PR、合并——push 事件就会出现在两张表里。

![两张表都有事件](https://clickhouse.com/uploads/2026_02_20_16_11_08_fbcc3df256.png)

### 测试签名校验

为了确认校验确实在工作，回到 GitHub，把 webhook 密钥改成别的，然后再提交一次。

`webhook_staging` 会有新的行，但 `webhook_logs` 不会——物化视图算出了不同的 HMAC，把它们过滤掉了。

![签名不匹配时 logs 表不增长](https://clickhouse.com/uploads/Webhook_Diagram_for_Blog_ae59da5240.jpg)

---

## 准备好创建你自己的 webhook 端点了吗？

想看看 ClickHouse 在你自己数据上的表现？几分钟内就能开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-77-ready-to-create-your-own-webhook-endoint-sign-up&utm_blogctaid=77)

---

## 总结

1. **端点即查询**：ClickHouse 的 HTTP 接口接受 `INSERT`，所以一个 webhook 端点可以只是一条内嵌查询的 URL，不需要额外部署任何服务。`FORMAT RawBLOB` 是关键——它保证请求体被原样作为一个字符串收下，这样签名才能在原始字节上验证。
2. **物化视图兼做校验层**：`WHERE signature = 'sha256=' || lower(hex(HMAC(...)))` 这个条件在写入路径上执行，不匹配的行物理上不会到达目标表。这比在应用层校验更难被绕过，因为校验和数据写入是同一个原子操作。
3. **`Null` 引擎是生产环境的正确选择**：示例用 `MergeTree` 是为了能回看伪造请求做调试；生产上应该用 `Null` 让 staging 不落盘，只做转发，必要时再挂第二个物化视图把无效请求单独收集起来。
4. **两个容易忘的开关**：`allow_get_client_http_header=1` 必须加在表定义的 `SETTINGS` 里（或查询参数里），否则 `getClientHTTPHeader` 一律返回空串，校验会把所有请求都判为非法；`user=webhook_receiver` 必须是一个只有 `INSERT`/`SELECT` 权限的专用用户。
5. **密钥一致性是最常见的失败原因**：GitHub 侧的 Secret 必须与物化视图里的 `my_secret_key` 逐字一致，否则表面看是「webhook 投递成功、但数据没进表」——因为 ClickHouse 侧并不报错，只是过滤器把行丢了。
6. **适用边界**：这套模式适合事件量不大、需要「先验证再入仓」的场景。如果 webhook 流量很高，HMAC 计算会成为写入路径上的固定开销，此时应权衡是否把限流、去重、批量解析也放到 staging 侧。
