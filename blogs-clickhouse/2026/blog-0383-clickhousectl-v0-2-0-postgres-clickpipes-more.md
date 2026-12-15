# clickhousectl v0.2.0：Postgres、ClickPipes 以及更多

> 原文标题：clickhousectl v0.2.0: Postgres, ClickPipes and more
> 原文链接：https://clickhouse.com/blog/clickhousectl-v0-2-0-postgres-clickpipes-more
> 发布日期：2026-05-20

---

## 核心要点

- v0.2.0 把 Postgres 纳入管理范围：本地走 Docker（支持 16 / 17 / 18 三个大版本），云端走 ClickHouse Cloud 托管 Postgres。
- ClickPipes 管理覆盖全部受支持数据源：S3/GCP/Azure Blob（批处理）、Kafka/Kinesis（流式）、Postgres/MySQL/MongoDB（CDC）、BigQuery（快照）。
- `cloud service query` 不再需要本地 ClickHouse 客户端二进制，改走 ClickHouse Cloud 的 Query Endpoint 用 HTTP 发 SQL。
- 新建服务时会自动创建一个**只绑定该服务**的 API Key，且 Query Endpoint 只认这把 key，泄密影响面被限制在单个服务内。
- 表格输出从圆角 Unicode 框线改为 Markdown 风格 ASCII 表格，便于粘贴进 markdown / PR / LLM 对话，也更省 token。
- Cloud API 客户端抽成独立 crate `clickhouse-cloud-api`，CLI 本身成了它的下游用户。

## 导读

这是一篇发布说明，回答的是「clickhousectl 从 0.1 到 0.2 加了什么」以及「为什么这么加」。主要变化有三块：一是 Postgres 成为一等公民，本地和托管两条路径共用 `server list`；二是 ClickPipes 的创建与运维全部进了 CLI，覆盖七类数据源；三是 Cloud 侧 SQL 执行改走 Query Endpoint，不再依赖本地二进制。文末还交代了两个容易被忽略的细节——为 agent 优化的输出格式，以及 CLI 自身的授权边界设计。读完你能判断这个版本是否值得升级，以及那条「自动签发只绑单服务的 key」的设计对你的安全模型意味着什么。

---

我们发布 `clickhousectl` v0.2.0。这个版本加入了 Postgres（本地与 ClickHouse Cloud 托管两种形态）、覆盖全部受支持数据源的 ClickPipes 管理、针对 Cloud 服务的 HTTP SQL 执行、若干面向 agent 的输出调整，以及一个独立的 Rust 客户端库用于访问 ClickHouse Cloud API。

如果你已经装了 `clickhousectl`，用下面的命令升级：

```bash
clickhousectl update
```

如果还没装，用下面这条安装：

```bash
curl https://clickhouse.com/cli | sh
```

## Postgres

`clickhousectl` 现在也管 Postgres 了。和 ClickHouse 一样，你可以本地用（Docker 支撑），也可以在 ClickHouse Cloud 里用（托管 Postgres）。本地开发，准备好上生产时切到 Cloud。由 ClickHouse 托管的 Postgres 提供[最快的企业级云 Postgres](https://postgresbench.clickhouse.com)，底层是 NVMe，带 HA、只读副本和时间点恢复。

本地 Postgres 以 Docker 容器方式运行，按 `(name, major version)` 作键。数据存放在 `.clickhouse/servers/<name>-pg<major>/data/` 下，所以同一个名字可以承载多个 Postgres 大版本，各自状态隔离。支持的版本是 16、17、18。

```bash
# 预拉镜像（可选；start 时会按需拉取）
clickhousectl local install postgres@16

# 启动一个 Postgres 实例
clickhousectl local postgres start --name dev --version 16 --port 5433

# 用 psql 连接（本机有 psql 就用它，否则走 docker exec）
clickhousectl local postgres client --name dev --query "SELECT 1"

# 把连接变量写进 .env
clickhousectl local postgres dotenv --name dev

# 停止 / 移除
clickhousectl local postgres stop dev
clickhousectl local postgres remove dev
```

ClickHouse 与 Postgres 服务共用 `server list`，所以一条命令就能并排看到两种引擎。

Cloud 托管的 Postgres 需要一个 [ClickHouse Cloud](https://console.clickhouse.cloud/signUp) 账号，且 CLI 必须已用 API Key 完成认证。

```bash
# 创建一个托管 Postgres 服务
clickhousectl cloud postgres create \
  --name my-pg \
  --region us-east-1 \
  --size c6gd.large \
  --storage-gb 100 \
  --pg-version 17 \
  --ha-type sync
```

## ClickPipes

`clickhousectl` 现在可以创建和管理 [ClickPipes](https://clickhouse.com/docs/integrations/clickpipes)——ClickHouse Cloud 用于流式与批量摄入的托管连接器。

支持的数据源：

| 数据源 | 模式 | 子命令 |
|--------|------|------------|
| S3 / GCP / Azure Blob | 批量 | `clickpipe create object-storage` |
| Kafka / Redpanda / Confluent / MSK | 流式 | `clickpipe create kafka` |
| Amazon Kinesis | 流式 | `clickpipe create kinesis` |
| Postgres | CDC | `clickpipe create postgres` |
| MySQL | CDC | `clickpipe create mysql` |
| MongoDB | CDC | `clickpipe create mongodb` |
| BigQuery | 快照 | `clickpipe create bigquery` |

创建一个 Kafka pipe：

```bash
clickhousectl cloud clickpipe create kafka <service-id> \
  --name my-kafka-pipe \
  --brokers 'broker:9092' --topics events \
  --format JSONEachRow \
  --kafka-type redpanda \
  --auth SCRAM-SHA-256 --username user --password pass \
  --ca-certificate ./ca.crt \
  --database default --table events \
  --column "event_id:Int64" --column "name:String"
```

创建一个 Postgres CDC pipe：

```bash
clickhousectl cloud clickpipe create postgres <service-id> \
  --name my-pg-pipe \
  --host db.example.com --pg-database mydb \
  --username pguser --password pgpass \
  --table-mapping "public.users:public_users" \
  --table-mapping "public.orders:public_orders"
```

pipe 跑起来之后，你可以列出、启动、停止、扩缩容、重新同步（仅 CDC pipe）以及删除它：

```bash
clickhousectl cloud clickpipe list <service-id>
clickhousectl cloud clickpipe scale <service-id> <clickpipe-id> \
  --replicas 2 --cpu-millicores 250 --memory-gb 1
clickhousectl cloud clickpipe resync <service-id> <clickpipe-id>
```

## 改进

### 在 ClickHouse Cloud 里查询 ClickHouse 服务

查询 ClickHouse Cloud 里的 ClickHouse 服务，不再需要一个本地 ClickHouse 二进制充当客户端。CLI 现在通过 ClickHouse Cloud 的 Query Endpoint，用 HTTP 发送 SQL。

`cloud service create` 默认会在新服务上开通 Query Endpoint。同时会新建一把**只作用于该服务**的 API Key（所以它没法越权乱来），而 Query Endpoint 本身也被锁定为只接受这把新 key。CLI 会把新 key 和你已有的 API Key 存到一起。之后 `cloud service query` 就用这把 key 走 HTTP 执行 SQL：

```bash
clickhousectl cloud service query --name my-service --query "SELECT 1"
clickhousectl cloud service query --id <service-id> \
  --query "SELECT count() FROM system.tables" \
  --format JSONEachRow
echo "SELECT 1+1" | clickhousectl cloud service query --name my-service
```

对于还没有 Query Endpoint 或没存 key 的既有服务，`cloud service query` 会在首次使用时惰性开通。想让它直接失败，加 `--no-auto-enable`；想在创建时就跳过这一步，在 `service create` 上加 `--no-enable-query`。

Query Endpoint 的绑定以 `sql_console_admin` 角色创建，该角色只在被绑定的服务内授予读写权限。API Key 本身没有任何组织级角色，所以真正赋权的只有这条绑定：一把被窃取的 key 只能打它被签发时对应的那个服务。`cloud service delete` 会把存下来的 key 从 `credentials.json` 里移除。

> 💡 **译注**：为什么要专门做「每个服务一把 key + endpoint 只认这把 key」？因为 CLI 会长期把凭证留在磁盘上（`credentials.json`），而开发者机器上的凭证是最容易泄漏的一环。若沿用组织级 API Key，一次泄漏就等于整个组织下所有服务裸奔；把权限收敛到「一把 key ↔ 一个服务」，等于把爆炸半径从 org 降到单个 service。这也是为什么 `--debug` 那个小功能有用——你能一眼看到命令到底用了哪份凭证。

### 体验

两个小改动，但当 agent（或人）在读输出时差别很大。

**更轻的表格。** 表格输出现在使用 Markdown 风格的 ASCII 分隔表格，不再是圆角的 Unicode 框线字符。结果更适合粘进 markdown 文件、PR 描述或者和 LLM 的对话里，agent 读的时候也更省 token。

**用 `--debug` 排查凭证解析。** 给任意 `cloud` 命令加 `--debug`，它会在命令执行前把解析到的凭证来源和 API URL 打到 stderr。

```bash
clickhousectl cloud --debug service list
# [debug] auth source: credentials file (.clickhouse/credentials.json)
# [debug] api url: https://api.clickhouse.cloud/v1
# ... normal output ...
```

## Rust 的 clickhouse-cloud-api 客户端库

`clickhousectl` 通过 [ClickHouse Cloud API](https://clickhouse.com/docs/cloud/manage/api/api-overview) 管理 ClickHouse Cloud。Cloud API 相关代码现在抽成了独立的 crate：[`clickhouse-cloud-api`](https://github.com/ClickHouse/clickhousectl/tree/main/crates/clickhouse-cloud-api)，一个带类型的异步 Rust 客户端。

CLI 现在和其他下游用户一样，只是这个 crate 的一个使用方。

## 新贡献者

感谢在这个版本里提交代码的新贡献者：

- Kaushik Iska ([@iskakaushik](https://github.com/iskakaushik))
- Mark Dawson ([@markdawson](https://github.com/markdawson))

## 接下来

发布 v0.2.0 时，`clickhousectl` 才 5 周大，但已经有超过 5000 名 ClickHouse 开发者用它来在本地和 Cloud 上构建。

要支持的功能还有很多：针对 [ClickStack](https://clickhouse.com/cloud/clickstack)（ClickHouse 的可观测性套件）的工作已经在推进，我们也正在研究本地 PeerDB 支持，以对齐 Cloud 上已经可用的 Postgres ↔ ClickHouse CDC 能力。

功能之外，我们正在对 agentic experience（AX，agent 体验）做一些有意思的探索：如何针对 agent 更好地优化 CLI、我们的 API、MCP 以及其他接触面。我们在想怎么提升 agent 完成任务的能力，以及它的一致性、速度、工具调用和成本。体验这一侧可以预期会有快速迭代。

`clickhousectl` 还处于 beta，我们很想听到你的反馈：请在 [`clickhousectl` 仓库提 issue](https://github.com/ClickHouse/clickhousectl)，也欢迎来[社区 Slack](https://clickhouse.com/slack) 找我们。

## 总结

- v0.2.0 的主线是把「本地开发 → 云端生产」的路径打通：Postgres 有本地 Docker 与 Cloud 托管两套，共用同一套 `server list` 视图。
- ClickPipes 覆盖文中所列全部数据源（S3/GCP/Azure Blob、Kafka 系、Kinesis、Postgres/MySQL/MongoDB 三种 CDC 与 BigQuery），`create` 之后能在 CLI 里完成 list / start / stop / scale / resync / delete 全生命周期操作，不必切控制台。
- Cloud 侧查询改走 Query Endpoint + HTTP，摆脱了本地 ClickHouse 二进制的依赖；代价是首次使用会惰性开通 endpoint 与专用 key。
- 授权模型值得注意：专用 key 无组织级角色、endpoint 只认单服务，泄漏面被限制在单服务内；删除服务时对应 key 会一并清理。
- 输出格式向 agent 友好靠拢（Markdown 表格、严格退出码语义、`--debug` 显示凭证来源），这类改动对脚本化使用的影响往往比功能本身更大。
- 适用边界：Cloud 的 Postgres 与 ClickPipes 能力都要求 ClickHouse Cloud 账号与 API Key 认证，纯本地场景用不到这两块。
