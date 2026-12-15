# clickhousectl v0.5.0 新特性

> 原文标题：What's new in clickhousectl v0.5.0
> 原文链接：https://clickhouse.com/blog/clickhousectl-v0-5-0
> 发布日期：2026-11-02
> 原文作者：Al Brown

---

## 核心要点

- **UDF 打通「本地 → Cloud」全链路**：`local udf init` 生成目录骨架，`local udf deploy` 装进本地服务器用普通 SQL 验证，`cloud udf deploy` 一步完成打包、创建（或发新版本）、挂载到服务并唤醒服务。
- **本版含 7 项 breaking change**：更新类命令的改名 flag 从 `--name` 改为 `--new-name`（`--name` 现在只负责**选中**目标）、`org` 系列改用 `--org-id` / `--org-name`、`cloud clickpipe schema-discover` 的参数顺序改为引擎名在前、原生 client 参数必须写在 `--` 之后。旧写法会以 usage error（exit 2）失败，不会被静默重新解释。
- **ClickHouse Managed Postgres 补齐可观测性与网络访问**：新增 `postgres metrics` / `logs` / `slow-queries` / `prometheus` 四个出口，加上走 OAuth 登录、无需 `psql` 与密码的只读 `postgres query`，以及可重复的 `--ip-allow` 规则与 `--block-public-access`。
- **ClickPipes 新增 `clickpipe update`**，可安全地对运行中的 pipe 打补丁，并内置 CDC 的 pause → update → resume 流程；BigQuery CDC 支持 `query_based`（按水位列）与 `events_based`（按事件函数）两种复制方式，按 `--sync-interval-seconds` 或 `--sync-cron` 调度。
- **ClickStack 进入 CLI**：数据源、角色、dashboard、alert、webhook、saved search 全部可管理，`dashboard validate` 与 `webhook validate` 让 CI 在创建之前就拦住坏定义。
- **每个 Cloud 命令的 help 都会列出它所需的 API key 权限**，且该列表由 API 定义生成；agent 可以在执行前判断自己的 key 够不够，而不是靠一次失败调用反推。

## 导读

这篇文章是 `clickhousectl`（`chctl`）v0.5.0 的发布说明，回答的是「从 v0.4.0 到现在，这个统一 ClickHouse / Postgres 的 CLI 又补了哪些口子」。结论可以概括成三条主线：UDF 从本地测试一路接到 Cloud 部署、ClickHouse Managed Postgres 从一个能创建的服务变成能诊断的服务、以及整个命令表面被重构成一套可被脚本和 agent 泛化的输入规则。代价是七处 breaking change，凡是被 CI 固化的脚本都值得逐条对照表格检查一遍。读完你应能判断升级要改哪几行命令，以及哪些新能力马上能用、哪些还带 Beta 标签。

---

[`clickhousectl`](https://github.com/ClickHouse/clickhousectl)（`chctl`）用一个 CLI 同时管理 ClickHouse 与 Postgres，既管你笔记本上的，也管 ClickHouse Cloud 里的。在本地，它负责安装与切换 ClickHouse 版本、运行项目作用域的 ClickHouse 服务器和 Docker 支撑的 Postgres，并连接客户端。在 Cloud 端，它覆盖 ClickHouse、ClickHouse Managed Postgres、ClickPipes、ClickStack、备份、密钥与成员的全生命周期。

[v0.4.0](https://clickhouse.com/blog/clickhousectl-v0-4-0) 退出了 beta，并加入水平自动扩缩容与 ClickPipe schema 发现。v0.5.0 的亮点是：

- **UDF 端到端**：脚手架、本地测试，然后用一条命令发到 Cloud。
- **ClickHouse Managed Postgres**：指标、服务器日志、慢查询模式、走 HTTP 的只读 SQL，以及 IP 允许规则。
- **更一致、更利于自动化的命令表面**：统一的选择器、`--file` 输入、全局 org 选择、处处 JSON 错误。注意其中一部分是 **breaking** 变更，见[破坏性变更](#breaking-changes)。
- **Saved queries 与 Query API endpoints**：saved queries 转为 GA，并且可以暴露成 HTTP endpoint。
- **BigQuery CDC ClickPipes**：从 BigQuery 持续复制，支持按间隔或 cron 调度。
- **ClickStack 来到 CLI**：dashboard、alert、webhook、saved search、source 与 role。
- **help 里带权限**：每个 Cloud 命令都会列出它需要的 API key 权限。
- **Cloud 覆盖面显著扩大**：服务设置、扩缩容调度、升级窗口、快照、备份 bucket、BYOC 基础设施、org 角色、配额、额度。

如果你已经装好了，原地升级：

```bash
clickhousectl update
```

如果还没装，用下面任意一种方式安装：

```bash
curl https://clickhouse.com/cli | sh
pip install clickhousectl
uv tool install clickhousectl
npm i -g clickhousectl
cargo install clickhousectl
```

## 用户自定义函数：从本地到 Cloud

可执行 UDF 现在有了完整的工作流。`local udf init` 会生成一个 UDF 目录骨架（一份 `udf.json` 定义加一个 Python 脚本，或者原生的 `amd64/`／`arm64/` 二进制）。`local udf deploy` 把它装进本地服务器，于是你可以用普通 SQL 测试它。等它跑通了，`cloud udf deploy` 会一步完成打包目录、创建 UDF（或新版本）、挂载到你的服务上，并唤醒服务。

如果需要更细的控制，底层 Cloud 命令也可用（Beta）：`cloud udf create`、`version create`、`attach` / `detach`（带 `--wake`）以及 `attachment list`。

```bash
clickhousectl local udf init my_udf
clickhousectl local udf deploy my_udf
clickhousectl local client --query "SELECT my_udf(1)"
clickhousectl cloud udf deploy my_udf --service <service-id>
```

参见[用户自定义函数指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/user-defined-functions.md)。

## ClickHouse Managed Postgres：可观测性、查询与网络访问

现在你可以从终端检查 ClickHouse Managed Postgres 服务。`postgres metrics` 以紧凑序列返回服务指标，`postgres logs` 以表格展示服务器日志（可按严重级别或正文文本过滤），`postgres slow-queries` 列出归一化后的查询模式，并按总耗时、平均耗时、p95、p99、CPU、行数、WAL 等排序。接着 `get` 会展示某个模式最近的若干次执行。`postgres prometheus` 则把原始 Prometheus endpoint 暴露出来，供你已有的抓取方案使用。Agent 也可以用同一批命令对慢 Postgres 做根因分析。

`cloud postgres query` 用你的 OAuth 登录，通过 HTTP 执行只读 SQL——不需要 `psql`，不需要网络通路，也不需要密码。同样新增的还有：`postgres backup list`（带 Status 列）、`postgres list` 里显示 provider，以及经过校验的 `config` 输入。`postgres get` 会显示最早可恢复时间点。配置写入（`--set`、`--pg-config-file`）额外接受 29 项 Postgres 设置，包括 autovacuum 阈值、`checkpoint_timeout`、`wal_buffers`、`io_method` 和 `default_toast_compression`。枚举值会在发送任何请求之前先做校验。

你也可以从 CLI 设置网络访问。`postgres create` 接受可重复的 `--ip-allow <IP_OR_CIDR>:<PORTS>[=<DESCRIPTION>]` 规则，或 `--block-public-access`；`postgres update` 用 `--add-ip-allow` 与 `--remove-ip-allow <RULE_ID>` 增删规则（仅 IPv4）。`postgres restore` 会把源服务的 IP 规则复制到恢复后的服务上，因为恢复 API 原本会把它向所有地址开放。

```bash
clickhousectl cloud postgres slow-queries list <postgres-id> \
  --from-date 2026-10-14T00:00:00Z --to-date 2026-10-15T00:00:00Z --sort-by p95_duration
clickhousectl cloud postgres logs <postgres-id> --from-date ... --to-date ... --severity ERROR
clickhousectl cloud postgres query <postgres-id> --query "SELECT version()"
clickhousectl cloud postgres update <postgres-id> --add-ip-allow '203.0.113.0/24:5432..6432=office'
```

参见 [ClickHouse Managed Postgres 指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/managed-postgres.md)。

## 一致的命令表面

0.5.0 统一了命令接收输入的方式，于是你学会一条命令，就大致知道其余命令长什么样。这对人很重要，对能从一个命令泛化到下一个命令的 agent 更重要。现在的规则是：

- 先把子命令路径写完，然后用**位置参数 ID** 指定已有资源。
- 或者用 **`--name`** 按精确名称选中资源。
- 用 **`--org-id` 或 `--org-name`** 选择组织，这两者可以放在 `cloud` 之后的任意位置。
- **`--new-name`** 用于重命名资源。

多数变更把旧写法保留成隐藏别名，但有几处会破坏现有脚本。

### 破坏性变更 {#breaking-changes}

| 变更 | 0.4.x | 0.5.0 |
| --- | --- | --- |
| 更新类命令的改名 flag（`service`、`postgres`、`key`、`org update`）。`--name` 现在只用于**选中**目标 | `cloud service update <id> --name reporting` | `cloud service update <id> --new-name reporting` |
| Org 相关命令（`org get`、`update`、`usage`、`prometheus`）现在和其他命令一样用 `--org-id` / `--org-name` 选择 org，而不是位置参数 ID。org 是作用域，不是资源 | `cloud org get <org-id>` | `cloud org get --org-id <org-id>`（或 `--org-name prod`） |
| ClickPipe schema discovery 的参数顺序（Kafka、Kinesis、对象存储、Pub/Sub） | `cloud clickpipe schema-discover <service-id> kafka ...` | `cloud clickpipe schema-discover kafka <service-id> ...` |
| 原生 client/server 参数必须跟在 `--` 之后。不认识的 flag 以前会被静默吞掉 | `local client dev --some-native-flag` | `local client dev -- --some-native-flag` |
| `postgres promote` / `switchover` 上的 `--wait` / `--wait-timeout` 被移除 | `cloud postgres promote <id> --wait` | `cloud postgres promote <id>`，然后轮询 `cloud postgres get <id>` |
| GCP Postgres 的规格按 API 重命名，不再保留别名。C4/C4A/C4D 加上 `-lssd-`，Z3 加上 `highmem` | `--size c4-standard-4` | `--size c4-standard-lssd-4`（`z3-highlssd-8` → `z3-highmem-highlssd-8`） |
| `service create` 移除 `--encryption-key` / `--encryption-role`，因为 API 不再接受 | `cloud service create ... --encryption-key <arn>` | 已移除（`service get` 仍显示这些字段） |

旧写法会以 usage error（exit 2）失败，不会被静默地重新解释。

> 💡 **译注**：为什么「原生参数必须跟在 `--` 后面」值得列为 breaking change？因为在此之前，`clickhousectl` 的 flag 解析器会把不认识的 `--xxx` 都当成自己的参数收下再忽略，于是 `local client dev --max_memory_usage=...` 这类本该透传给 `clickhouse client` 的参数会凭空消失——客户端没报错，查询却按默认内存跑。加上 `--` 分隔符等于把「CLI 自己的参数」和「透传给底层程序的参数」划清边界，代价是现有脚本要补两个字符，收益是这类静默降级从此不可能发生。同一版里 `--wait` 被移除也是同一个思路：CLI 自己去等异步操作，永远不如让调用方按 `get` 的输出轮询来得可控，而 `--wait-timeout` 这类猜测性的超时设置正是「等待语义不清」的产物。

### 增量变更（旧写法仍然可用）

| 变更 | 0.4.x | 0.5.0 |
| --- | --- | --- |
| 全局 org 选择 | 只能在叶子命令上用 `--org-id` | `cloud --org-name prod service list`。任意层级都可用 |
| 处处按名选中（service、Postgres、key、ClickPipe、role、BYOC、endpoint、ClickStack）；成员与邀请用 `--email` | `cloud service query --id <id>`，`--name` 只在 query 上支持 | `cloud service get --name analytics`、`cloud clickpipe get <service-id> --name ingest-orders` |
| 本地实例名改为位置参数 | 各命令混用 `--name` / 位置参数 | `local postgres start app`、`local server dotenv dev`（`--name` 是隐藏别名） |
| JSON 文档输入 | `--config-file` / `--settings-file` / `--file` | `--file <PATH>`（支持时用 `-` 读 stdin）；旧写法是隐藏别名 |
| Postgres restore / read-replica 按名指定源 | 只支持源 ID | `--source-name primary` |

## Saved queries 与 Query API endpoints

`cloud saved-query` 可以带着默认参数创建、更新和删除 saved query。这些操作现在转为 GA，所以 Beta 标签已经去掉。用 `cloud query-api-endpoint` 你可以管理 Query API endpoint，把 saved query 暴露成 HTTP endpoint——比如让 dashboard 或应用直接从 ClickHouse 取数。修复项：一旦某个 org 有了 endpoint，`query-api-endpoint list` 和 `--name` 查找就会因解码错误而失败。

```bash
clickhousectl cloud saved-query create <service-id> --name top_pages --database default \
  --sql-file top_pages.sql --param limit=10
```

参见 [Query API 参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/query-api.md)。

## ClickPipes

ClickPipes 的支持在这个版本里扩展了很多。最重磅的新增是 `clickpipe update`——一条完整的更新命令，可以安全地对运行中的 pipe 打补丁，包括 CDC 的 pause → update → resume 流程。CDC pipe 获得高级表映射（包括选择表引擎；Postgres 现在默认用 ReplacingMergeTree）、目标数据库选择，以及 CDC 扩缩容。

**BigQuery CDC。** `clickpipe create bigquery` 以前只支持快照。现在它接受 `--replication-mode cdc` 或 `cdc_only`，配合 `--replication-method query_based`（每张表指定一个 `queryCdcWatermarkColumn`）或 `events_based`（每张表指定一个 `eventsFunction`，取 `appends` 或 `changes`）。同步按 `--sync-interval-seconds` 或 cron 调度执行 `--sync-cron`（默认 UTC，除非你加上 `CRON_TZ=<zone>` 前缀）。调优 flag 覆盖拉取并行度、可见性延迟和拉取窗口大小。非法组合会在本地就失败，早于读取 service-account key。

```bash
clickhousectl cloud clickpipe create bigquery <service-id> --name orders-cdc ... \
  --replication-mode cdc --replication-method query_based --sync-cron '*/15 * * * *' \
  --table-mapping-json '{"sourceDatasetName":"shop","sourceTable":"orders","targetTable":"orders","queryCdcWatermarkColumn":"updated_at"}'
```

带 `--service-account-file` 与 `--staging-path` 的完整示例，见 [ClickPipe 配置参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/clickpipe-configuration.md) 的 "Configure BigQuery CDC" 一节。

另外：MongoDB 的表映射接受 `structuredIngestion`（用带类型的列、排除项、排序键和分区，取代单个 JSON 列），MySQL pipe 接受 `--mysql-type cloudsqlmysql` 以支持 Cloud SQL。

更小的新增：Postgres TLS 控制、GCP workload identity、Kinesis Protobuf schema（以及从 access key 推断认证）、Kafka AWS Glue schema registry、MongoDB 初始加载并行度、BigQuery 快照调优、source 调优选项、streaming 表定义、让受支持的 pipe 以暂停状态启动，以及 DNS 目标。校验现在发生在发送之前：端口区间、扩缩容区间、插入大小和对象存储必需列都会提前检查。

```bash
clickhousectl cloud clickpipe stop <service-id> <clickpipe-id>
clickhousectl cloud clickpipe update <service-id> <clickpipe-id> --file patch.json
clickhousectl cloud clickpipe start <service-id> <clickpipe-id>
```

参见 [ClickPipes 指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/clickpipes.md) 与 [ClickPipe 配置参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/clickpipe-configuration.md)。

## ClickStack

新的 `cloud clickstack` 命令组用来管理 Cloud 服务里的 ClickStack（可观测性）资源：数据源、角色、dashboard、alert、webhook 和 saved search。你可以把 dashboard 和 alert 以 JSON 形式存进仓库、从 CI 里 apply，也可以让 agent 帮你搭一块 dashboard。`dashboard validate` 在创建之前检查定义，`webhook validate` 对 webhook 做同样的事。

CLI 支持最新的 ClickStack API 契约：

- Dashboard 接受全部四种过滤器（查询表达式、静态列表、Prometheus 标签、source 过滤器）、堆叠折线瓦片、序列热力图和 `lineInterpolation`。
- Alert 可以用内联的 `chartConfig`（`source: inline`）取代瓦片或 saved search。`channel` / `channels` 现在可选，新增的 `displayName` 与 `tags` 字段会直接透传。`name` 现在是 Handlebars 标题模板。`alert list` 显示 `displayName`，`--name` 匹配这两个字段中的任意一个。
- 角色权限会对照其集成（ClickHouse 或 MongoDB）做校验，所以拼写错误会在本地失败，而不是被静默丢弃。

```bash
clickhousectl cloud clickstack source list <service-id>
clickhousectl cloud clickstack dashboard validate <service-id> --file dashboard.json
clickhousectl cloud clickstack dashboard create <service-id> --file dashboard.json
clickhousectl cloud clickstack webhook validate <service-id> --file webhook.json
clickhousectl cloud clickstack webhook create <service-id> --file webhook.json
clickhousectl cloud clickstack alert create <service-id> --file alert.json
```

参见 [ClickStack 指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/clickstack.md)。

## 服务配置

现在可以从 CLI 管理多得多的 Cloud 服务设置：

- `service settings`：读取 ClickHouse 设置 schema，并带类型地设置或读取设置。
- `service scaling-schedule`：基于时间的扩缩容调度。
- `service upgrade-window`：控制升级发生的时间窗口。
- `service profile list`：查看某个地域可用的服务 profile。
- `service wake`：显式唤醒一个已闲置的服务。
- `service snapshot`（Beta）：列出快照并管理快照配置。
- `service replica-aware-routing`。
- IP 允许列表的描述字段。

```bash
clickhousectl cloud service settings set <service-id> --setting 'enable_analyzer=1'
clickhousectl cloud service scaling-schedule set <service-id> --file schedule.json
```

参见 [Cloud 服务指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/cloud-service.md)。

## 备份

`backup bucket` 管理服务自己的备份 bucket（bring your own storage），`service backup-config` 管理备份配置，包括加密。备份时间戳现在统一归一化为 UTC。AWS 备份 bucket 在 `--file` 请求体里接受 `iamRoleExternalId`（创建时必需；更新时省略表示保留当前值，赋值表示替换，设为 `null` 表示清空）。

## 组织、治理与 BYOC

新增的 org 级命令：`org role`（自定义角色）、`org quota`、`org balance`（额度余额）、`org prometheus` 发现，以及 `org notifications`（Beta）。后者会翻页遍历 org 通知，并可按严重级别、类型、资源和日期区间过滤。`org byoc` 端到端管理 BYOC 基础设施：`validate` 检查你的云账号是否就绪，`create`（含 bring-your-own-VPC 相关 flag）负责开通，`progress` 跟踪开通进度，`get`、`update` 和 `delete` 覆盖其余操作。私有 endpoint 配置和标签也支持。

```bash
clickhousectl cloud org byoc validate ...
clickhousectl cloud org byoc create ...
clickhousectl cloud org byoc progress ...
```

## 认证与身份

`cloud auth whoami` 显示当前凭证背后的身份，`auth login` 与 `auth status` 现在会校验并展示它。第一次执行 `service query` 时，CLI 会绑定你自己的 API key，不再另铸一个 query key，因此用的是你已有的角色。空的 API key 凭证会被拒绝，`--debug` 会解释最终选中了哪个凭证来源以及原因。

```bash
clickhousectl cloud auth whoami
```

## 命令会告诉你它需要哪些权限

每个 Cloud 命令的 help 现在都会列出它在后台发出的 API 调用所需的 API key 权限。这份列表由 API 定义生成，因此始终与 API 同步。agent 可以在执行命令之前读一遍，就判断自己的 key 够不够，而不必靠一次失败的调用才得知。这也为即将到来的功能打了地基：将来 agent 可以针对自己 key 覆盖不到的命令申请临时权限提升。

```bash
clickhousectl cloud service create --help
...
  API key permission: control-plane:organization:create-service
  API key permission: control-plane:service:manage
```

## 为自动化与 agent 而构建

- **处处 JSON 错误**：在 `--json` 模式（或检测到 agent）下，每一次 Cloud 运行时失败——包括认证错误和取消——都会以结构化 JSON 错误打印。退出码稳定：1 表示错误，2 表示用法错误，3 表示已取消，4 表示需要认证。
- **管理类命令的结构化输出**，附带成文的 JSON 输出契约（见[自动化参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/automation.md)）。
- API key 支持 **`--all` 翻页**，ClickStack 的选择器也支持翻页。
- 关闭的 stdout 管道（`| head`）会被安静处理。
- help 中的 agent context 块已标准化，并在整棵命令树上做过检查。
- Agent 检测现在优先遵循 agents.md 的 `AI_AGENT` 变量。旧 `AGENT` 变量里的未识别取值不再打开 JSON 输出（已知的 agent 名或 `AGENT=1` 仍然可以）。
- 分页列表输出保持一致：UDF 列表返回顶层 `result` 数组加 `nextCursor`，与 `cloud key list` 同形。

## 本地开发改进

本地开发这一轮拿到一批修复：

- 服务器端口在配置重载后保持不变。
- Postgres 的 SQL 文件和 stdin 通过 Docker 流式传递（`psql` 管道可用）。
- `init` 会恢复运行时的 `.gitignore`。
- 下载改为条件式，因此最新的构建会被复用。
- 元数据损坏和 Docker 失败的错误信息更清晰。
- 匿名 Postgres 卷会连同容器一起删除。

`local udf`（上文）是这一轮主要的本地新功能。

## 致谢

感谢 [Zach Naimon](https://github.com/ArctypeZach)，他是本版本 UDF 工作的共同作者；也感谢 [@ylw510](https://github.com/ylw510)，他让安装失败时能显示 `clickhouse --version` 的错误输出（[#993](https://github.com/ClickHouse/clickhousectl/pull/993)）。

---

## 总结

- **升级前先对一遍破坏性变更表**：受影响最大的三类脚本是带 `--name` 做改名的、`cloud org get <id>` 这种位置参数的、以及在 `clickhousectl` 后面直接跟原生 client flag 的。这三处都会以 exit 2 明确失败，不会静默改语义。
- **UDF 的价值在「本地即可验证」**：`local udf init` + `local udf deploy` 让 UDF 在进 Cloud 之前就能用普通 SQL 跑通，`cloud udf deploy` 只是把已验证的东西推上去，而不是把 Cloud 当作调试环境。
- **Managed Postgres 从「能建」走到「能诊断」**：`slow-queries` 给出归一化模式并按 p95/p99、CPU、WAL 排序，`get` 再下钻到单次执行，配合 `prometheus` 出口可以直接接进已有监控。这条链路对 agent 做根因分析尤其有用。
- **`clickpipe update` 是这次 ClickPipes 最实用的改动**：CDC pipe 的 pause → update → resume 由 CLI 负责编排，避免自己拼四步操作时把 pipe 停在半路。
- **help 里的权限列表是给 agent 看的**：列表由 API 定义生成而非手写，所以不会漂移；判断「这个 key 够不够」从试错变成了读文档。
- 一句话：v0.5.0 是在补能力面的同时，把 CLI 的输入规则收敛成一套可被泛化的契约——代价是一次性的迁移成本。
