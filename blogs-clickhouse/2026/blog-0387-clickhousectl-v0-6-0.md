# clickhousectl v0.6.0 新特性

> 原文标题：What's new in clickhousectl v0.6.0
> 原文链接：https://clickhouse.com/blog/clickhousectl-v0-6-0
> 发布日期：2026-11-19
> 原文作者：Al Brown

---

## 核心要点

- **项目像 Git 一样工作，服务器配置也进了仓库**：目录里只要有 `.clickhouse/` 就是项目根，`cd` 到任意子目录下命令仍能解析到同一个项目（搜索向上到 home 目录为止），用 `CLICKHOUSECTL_PROJECT_DIR` 可以显式钉死根目录；每次 `local clickhouse start` 依次合并 `~/.clickhouse/config.d/`、项目根下的 `clickhouse/config.d/`，最后才是 `--config` 指定的文件，后层覆盖前层而数据路径与端口永远由 CLI 兜底。
- **连 Cloud 不必碰密码**：`cloud clickhouse client` 用浏览器以你的 Cloud 用户身份登录原生 TLS 连接；`cloud clickhouse create --dotenv` 把一次性密码直接写进 `.env`，人类输出与 JSON 输出都不含密码，避免泄漏进 agent 上下文或终端记录。
- **安装与更新开始校验完整性**：每个 release 发布 `SHA256SUMS` 与 GitHub build provenance，安装脚本、`update`、npm 三条路径都会校验；`update` 只在新二进制成功跑通 `--version` 之后才替换，失败则保留旧文件。
- **`search`、shell 补全与 `feedback`**：`search` 按路径、flag、描述和 agent context 排序返回命令，并列出最多三个匹配的 flag；bash/zsh/fish 的 Tab 补全覆盖命令、flag、本地实例名与已安装版本。
- **ClickHouse Managed Postgres 转 GA**，同时加入 Postgres 19、AWS PrivateLink 私有 endpoint、standby 数量与删除保护。
- **异步写命令的 `--json` 输出带 `next` 对象**：给出解析后的读取命令、要盯的字段、表示完成与失败的取值、建议轮询间隔，agent 不必再猜该轮询什么。

## 导读

这篇文章是 `clickhousectl` v0.6.0 的发布说明，主线其实只有一条：把 CLI 从「一堆能用的命令」变成「agent 能可靠驱动的接口」。因此本版出现的不是又一个 Connector，而是项目作用域、可校验安装、结构化异步完成信号、可分支的退出码与错误码——这些都是自动化真正依赖的地基。功能面上，Managed Postgres 转为 GA、ClickPipes 可以从 `schema-discover` 的输出直接生成目标列、ClickStack 支持 PromQL 图表。需要动作的升级项有两条：0.5.x 保存的 OAuth 登录需要重新登录一次，`local server` / `cloud service` 已更名为 `local clickhouse` / `cloud clickhouse`（旧名仍可用）。

---

[`clickhousectl`](https://github.com/ClickHouse/clickhousectl)（`chctl`）用一个 CLI 同时管理 ClickHouse 与 Postgres，既管你笔记本上的，也管 ClickHouse Cloud 里的。在本地，它负责安装与切换 ClickHouse 版本、运行项目作用域的 ClickHouse 服务器和 Docker 支撑的 Postgres，并连接客户端。在 Cloud 端，它覆盖 ClickHouse、ClickHouse Managed Postgres、ClickPipes、ClickStack、备份、密钥与成员的全生命周期。

[v0.5.0](https://clickhouse.com/blog/clickhousectl-v0-5-0) 把 UDF 从本地送到 Cloud，加入 ClickHouse Managed Postgres 可观测性，并统一了命令表面。v0.6.0 的亮点是：

- **像 Git 一样工作的项目**：从项目的任意子目录运行命令，用环境变量钉住项目根，把服务器配置检入仓库。
- **不需要密码的 Cloud 连接**：`cloud clickhouse client` 通过浏览器登录，`create --dotenv` 把一次性密码写进 `.env`，不落终端。
- **`search`、shell 补全与 `feedback`**：按关键词找命令或 flag，用 Tab 补全，并告诉我们 CLI 哪里做不到。
- **ClickHouse Managed Postgres**：服务转为 GA，CLI 加入 Postgres 19、AWS PrivateLink endpoint、standby 数量和删除保护。
- **从发现输出直接建 ClickPipes**：`--columns-from` 把 `schema-discover` 的输出变成 pipe 的目标列。
- **可校验的安装**：安装脚本、`update` 以及 npm 都会拿每个下载文件对照 release 的 checksum。安装不再依赖 GitHub API。

其中几项改变了现有行为，而且 0.5.x 保存的 OAuth 登录需要重新登录一次。见[升级说明](#upgrade-notes)。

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

## 像 Git 一样工作的项目

在 0.5.x 里，项目作用域命令使用的是「当前目录」的精确路径。在项目根启动一个服务器，然后 `cd` 进 `src/`，CLI 就看不见它了。0.6.0 里，包含 `.clickhouse/` 的目录就是项目根——就像包含 `.git/` 的目录之于 Git。

在你的项目目录里执行一次 `clickhousectl local init`。此后本地服务器、Postgres 实例、保存的 API key、UDF 源码和 `.env` 回退，都会从该目录或其下任意子目录解析。

```bash
clickhousectl local init
clickhousectl local clickhouse start dev
cd src/app
clickhousectl local client dev --query "SELECT version()"
```

最近的 `.clickhouse/` 胜出，所以嵌套在另一个项目里的项目自成一体。向上查找会在你的 home 目录停下，因此全局的 `~/.clickhouse/` 永远不会成为其下目录的项目。`.clickhouse/` 被 git 忽略，所以克隆仓库之后要跑一次 `local init`。不执行 `local init` 直接启动服务器仍然可用。

### 显式指定项目根

脚本、CI 任务和 monorepo 经常需要一个固定的项目根，无论命令从哪里运行。设置 `CLICKHOUSECTL_PROJECT_DIR` 就会跳过目录发现：

```bash
export CLICKHOUSECTL_PROJECT_DIR=~/code/app
clickhousectl local init               # initializes ~/code/app, not the current directory
clickhousectl local clickhouse start   # state in ~/code/app/.clickhouse/
```

### 可以检入仓库的服务器配置

命名配置以前只在带 `--config` 时生效，而且只能来自你的 home 目录。没有任何配置会对每次启动生效，团队也无法通过仓库共享配置。现在每次 `local clickhouse start` 都会在 `--config` 文件之前合并两个 `config.d` 目录：

| 位置 | 作用于 | 生效时机 |
| --- | --- | --- |
| `~/.clickhouse/config.d/` | 本机上的每个服务器 | 每次启动 |
| 项目根下的 `clickhouse/config.d/` | 本项目内的每个服务器 | 每次启动 |
| `~/.clickhouse/configs/` | 你用名字指定的那个服务器 | 仅在带 `--config NAME` 时 |

后一层覆盖前一层，而 CLI 自己管理的数据路径和端口永远排在最后。`local init` 会生成 `clickhouse/config.d/`，`local clickhouse configs` 列出将会生效的内容。

```bash
cat > clickhouse/config.d/logging.xml <<'XML'
<clickhouse>
    <logger><level>debug</level></logger>
</clickhouse>
XML
clickhousectl local clickhouse start dev
```

参见[本地开发指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/local-development.md)。

> 💡 **译注**：为什么「配置分三层、后层覆盖前层」这件事值得单列一节？因为它把 ClickHouse 社区版的 `config.d` 惯例（把配置拆成目录里的小文件，按文件名排序合并）和团队协作需求接了起来：`~/.clickhouse/config.d/` 是个人的机器级偏好，`clickhouse/config.d/` 是跟仓库走的团队级约定，`--config NAME` 才是针对单次调试的临时覆盖。配置顺序一旦确定，团队成员拉下代码就能得到同一份 `logger.level`，而不会像以前那样「在我机器上是 debug，在你机器上不是」。另外注意 CLI 把数据路径和端口放在最后一层——这两个值一旦被仓库里的配置覆盖，就会导致两个人共用同一个数据目录而互相踩踏，这是必须由 CLI 兜底的边界。

## 不碰密码连上 Cloud

Cloud API 只在创建时返回一次 `default` 用户的密码。有两个新增特性意味着你很少需要看到它。

### 通过浏览器登录的交互式客户端

`cloud clickhouse client` 以原生 TLS 协议在一个 Cloud 服务上打开 `clickhouse client`。客户端会用浏览器以你的 Cloud 用户身份登录，因此不涉及服务密码。它需要安装 ClickHouse 25.12 或更新版本，`--` 之后的参数会原样传给 `clickhouse client`。

```bash
clickhousectl local install latest
clickhousectl cloud clickhouse client <service-id>
clickhousectl cloud clickhouse client --name analytics -q "SELECT version()" -- --format CSV
```

浏览器这一步需要真人参与，所以在 CI 和 agent 里继续用 `cloud clickhouse query`。

### 连接设置写入 `.env`

`cloud clickhouse create --dotenv` 会把新服务的连接设置和它的一次性密码写入 `.env`（或你指定的文件）。密码此后只进文件。它既不出现在人类可读输出里，也不出现在 JSON 输出里，因此永远不会进入 agent 的上下文或会话记录。

```bash
clickhousectl cloud clickhouse create --name analytics \
  --ip-allow 203.0.113.10/32 --dotenv .env.local
```

目标文件会在服务创建之前就被检查。如果创建之后写入失败，命令会照常打印密码并退出 1，因此凭证绝不会丢失。

对已有服务，`cloud clickhouse dotenv` 会写入相同的设置，但不含密码。它是一次读操作，因此 OAuth 登录也能用：

```bash
clickhousectl cloud clickhouse dotenv <service-id> --local
```

两者都写入 `CLICKHOUSE_HOST`、`CLICKHOUSE_PORT`、`CLICKHOUSE_HTTP_PORT`、`CLICKHOUSE_USER` 和 `CLICKHOUSE_SECURE=true`。已存在的文件会原地编辑，只替换这几个 key，因此在创建时写入的密码可以存活到之后的 `dotenv`。

参见 [Cloud 服务指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/cloud-service.md)。

## 用 `search` 找命令

Agent 靠遍历 `--help` 来学 CLI。当它想要的能力是一个 flag 而非命令时，这条路就断了。比如「IP access list」对应的其实是 `--ip-allow`。新的顶层 `search` 会按路径、flag、描述和 agent context 给命令排序，并为每条命令展示最多三个匹配的 flag。一张小的同义词表把控制台里的说法映射到 CLI 的说法。

```bash
clickhousectl search ip access list
cloud clickhouse create  Create a service
    --ip-allow      Allowed IP/CIDR, optionally IP_OR_CIDR=DESCRIPTION (repeatable)
cloud clickhouse update  Update service configuration
    --add-ip-allow     IP/CIDR to add, optionally IP_OR_CIDR=DESCRIPTION (repeatable)
    --remove-ip-allow  IP or CIDR to remove from the service allow list (repeatable)
cloud postgres create  Create a Postgres service
    --ip-allow  Allowed IPv4 address or CIDR and ports (repeatable)
...
```

`--limit` 设置返回多少条命令（默认 5），`--json` 返回 `results` 数组。什么都没匹配到的搜索以 exit 0 结束并返回空数组。它在离线状态下运行，不触碰任何状态。

## Shell 补全

命令树很深，所以 0.6.0 为 bash、zsh 和 fish 加入 Tab 补全。在你的 shell 启动文件里写一行，就能同时注册 `clickhousectl` 与 `chctl`：

```bash
eval "$(clickhousectl completions bash)"   # ~/.bashrc
eval "$(clickhousectl completions zsh)"    # ~/.zshrc, after compinit
clickhousectl completions fish | source    # ~/.config/fish/config.fish
```

补全覆盖命令、flag、本地服务器与 Postgres 实例名，以及已安装的版本。它每次按 Tab 时都运行已安装的 CLI，所以 `update` 之后它自动保持最新。它离线工作，也不记录遥测。

## 告诉我们 CLI 做不到什么

遥测只能看出哪些命令被运行过，看不出某人到底想做什么。`clickhousectl feedback` 会给团队发一条简短的自由文本消息，而 help 里的 agent context 会邀请编码 agent 在 CLI 缺少某项能力、或 help 误导了它时使用这条通道。

```bash
clickhousectl feedback "postgres client should accept a database name"
```

一条消息最多 500 字符。发送时会附带 CLI 版本、操作系统、架构、是否检测到编码 agent，以及你当前凭证所属 Cloud 组织的 ID。它绝不包含你的姓名、邮箱、密钥或组织名称。反馈是一次显式操作，所以 `telemetry disable` 和 `DO_NOT_TRACK` 不会拦它。[feedback 参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/feedback.md)列出了发送的全部内容。

## ClickHouse Managed Postgres

Postgres 相关操作已在 Cloud API 中转正，`cloud postgres` 上的 Beta 标签也随之消失。本版还加入了四件可以从终端设置的事。

**Postgres 19。** `postgres create --pg-version 19` 已被接受，适用于已启用 Postgres 19 的组织。

**基于 AWS PrivateLink 的私有 endpoint（Beta）。** 新的 `cloud postgres private-endpoint` 命令组为 AWS Postgres 服务创建 endpoint service、审批可连接的 VPC endpoint，并管理允许访问的额外地域。API 对收到的每个列表都是整体替换，所以 `update` 会先读回 endpoint、合并你的改动，只发送发生变化的列表。审批一个 VPC endpoint 永远不会撤销另一个。

**Standby 数量。** `create` 和 `update` 上的 `--standby-count 0|1|2` 设置热备数量。`none` 取 0，`async` 取 1，`sync` 取 1 或 2。给定的 `--ha-type` 不接受的取值会在任何请求发出前以 usage error 失败。`get` 与 `list` 会显示该数量。

**删除保护。** `postgres update --deletion-protection true` 会让 API 在该服务上拒绝 `delete`，直到你把它关掉。它适用于已启用删除保护的组织，`get` 与 `list` 会显示该设置。

```bash
clickhousectl cloud postgres create --name app-db --region us-east-1 --size <size> \
  --pg-version 19 --ha-type sync --standby-count 2
clickhousectl cloud postgres private-endpoint create <postgres-id>
clickhousectl cloud postgres private-endpoint update <postgres-id> \
  --add-vpc-endpoint 'vpce-0123456789abcdef0=Production VPC'
clickhousectl cloud postgres update <postgres-id> --deletion-protection true
```

更小的变更：

- `logs`、`metrics`、`slow-queries list`、`slow-queries get` 和 `backup list` 可以用 `--name <postgres-name>` 取代服务 ID。
- `slow-queries list` 会显示每个模式的 database、user、operation 和 app，也就是 `slow-queries get` 需要的那些键。
- `logs --severity` 会在请求之前就对照支持的级别做校验。
- `config patch` 与 `config replace` 用 `--file -` 从 stdin 读取文档。
- `--size` 接受新的 GCP local-SSD 规格，且它的 help 为每个 provider 点名一个小规格。
- `switchover` 的 help 现在说明了它做什么。它也能在不带 HA 的服务上工作，做法是把 primary 迁到一台新开出来的服务器上。

参见 [ClickHouse Managed Postgres 指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/managed-postgres.md)。

## ClickHouse 服务配置

**删除保护。** 用 `clickhouse create --deletion-protection` 开启，或之后用 `clickhouse update --deletion-protection true|false` 修改。`clickhouse delete` 会以错误码 `deletion_protected` 拒绝受保护的服务，该错误的 `command` 字段里装着能关掉保护的那条 `update` 命令。带 `--force` 时，服务会在被停止之前先做检查，因此受保护的服务同样不会被停掉。

```bash
clickhousectl cloud clickhouse create --name prod --deletion-protection
clickhousectl cloud clickhouse update <service-id> --deletion-protection false
clickhousectl cloud clickhouse delete <service-id>
```

**JWT 认证 provider（Beta）。** `cloud clickhouse jwt-provider` 让用户用来自你的身份提供方的 JWT 登录服务，适用于 Enterprise 层。令牌持有者会拿到令牌 roles claim 里列出的 ClickHouse 角色。`update` 会整体替换配置，所以要保留就得再传一次 `--roles-claim`。

```bash
clickhousectl cloud clickhouse jwt-provider create <service-id> corp-sso \
  --issuer https://auth.example.com --audience analytics \
  --jwks-url https://auth.example.com/.well-known/jwks.json \
  --roles-claim clickhouse:roles
```

**实例 profile。** Enterprise 和 BYOC 组织可以用 `clickhouse scale --profile` 更换实例 profile。`clickhouse profile list` 显示可用的 profile。

**任意地域。** `clickhouse create --region` 现在接受任意 region ID，把校验交给 Cloud，因此一个未公开列出的私有 region 也能像公有 region 一样工作。如果 Cloud 拒绝了某个 region，而某个已知 region 很接近，错误信息会点名它。为此在 0.5.1 加入的 `--custom-region` 现在是 `--region` 的废弃别名，将在 1.0.0 中移除。

另外：`clickhouse delete --force` 最多等待停止 10 分钟，超时则什么也不删；`backup list` 可以用 `--name <service-name>` 取代服务 ID。

参见 [Cloud 服务指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/cloud-service.md)。

## ClickPipes

创建一个 Kafka、Kinesis、对象存储或 Pub/Sub pipe，以前意味着要把每个发现出来的字段手工抄进一个 `--column` flag。现在这四种 create 都接受 `--columns-from <PATH|->`，它直接读取 `clickpipe schema-discover --json` 的输出。每个 source 字段都会变成一个目标列，每个默认未被禁用的 metadata 字段也一并带上，类型按发现的结果使用。

```bash
clickhousectl cloud clickpipe schema-discover object-storage <service-id> \
  --storage-type s3 --source-url 'https://example-bucket.s3.amazonaws.com/events/**' \
  --format JSONEachRow --iam-role "$S3_IAM_ROLE_ARN" --json > discovery.json

clickhousectl cloud clickpipe create object-storage <service-id> \
  --name events-snapshot --storage-type s3 \
  --source-url 'https://example-bucket.s3.amazonaws.com/events/**' \
  --format JSONEachRow --iam-role "$S3_IAM_ROLE_ARN" \
  --database default --table events \
  --columns-from discovery.json --start-paused
```

先编辑 `discovery.json` 删掉不想要的字段，或用 `--column` 补上更多字段。`--columns-from -` 读 stdin，所以发现结果可以直接管道送进 create。`schema-discover` 还会在新增的 `Virtual` 与 `Disabled By Default` 两列里标明哪些字段是 ClickPipes 自己添加的 metadata（比如 `_topic` 或 `_path`）。

新选项：

- **MongoDB**：`--table-mapping-json` 接受 `mongoConfig`。`{"persistDeletedDocuments": true}` 会保留删除前那一刻的完整文档，而不只是 `_id`。
- **Postgres 与 MySQL**：`--use-json-native-format true` 把 JSON 列存成原生 ClickHouse `JSON` 而不是 `String`。这是创建时的选择，并且需要为该组织启用该特性。
- **对象存储**：TabSeparated 格式可用 `--skip-first-lines <N>`，`create` 与 `schema-discover` 都支持；`--object-storage-max-file-size <BYTES>` 在 `create` 与 `settings update` 上可用。
- **反向私有 endpoint**：`VPC_ENDPOINT_SERVICE` 现在接受 `--custom-private-dns-mapping NAME=TARGET_ID`，其中 target 是可用区 ID，例如 `use1-az1`。
- `clickpipe list` 与 `--name` 查找会翻完每一页，因此不需要新 flag 就能看到所有 pipe。

CLI 还会在发送请求之前抓住更多错误，也更清楚地说明命令做了什么：

- Kafka 的 create 与 schema discovery 需要认证，Kafka、Kinesis 与 Pub/Sub 的 create 需要列。API 一直都在拒绝这些请求，现在它们会在本地以 usage error 失败。
- 每个 source 的 flag 都会在读取凭证之前检查。
- 当 API 接受了启动请求却没有真正应用时，`clickpipe start` 会以自己的错误码退出 1：`clickpipe_still_pausing`、`clickpipe_start_not_applied`，或针对 `Completed` pipe 的 `clickpipe_start_no_effect`。
- `cdc-scaling update` 同时需要 `--cpu-millicores` 和 `--memory-gb`，并且它说的是变更「已被接受」而非「已完成」。
- `clickpipe update` 拒绝根级 `settings` 对象，因为整条 pipe 的更新不会应用它。请用 `clickpipe settings update`。

参见 [ClickPipes 指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/clickpipes.md) 与 [ClickPipe 配置参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/clickpipe-configuration.md)。

## ClickStack

Dashboard 与 alert 接受 PromQL 图表。在 chart config 里把 `configType` 设为 `promql`，就能对着 kind 为 `promql` 的 source 查询 `expressions`，适用于 `dashboard create`、`update`、`validate` 以及内联 alert 图表。在 0.5.0 里，CLI 自己的图表检查会在它们到达 API 之前就拒掉这些。

`alert list` 增加了服务端过滤：`--tag`、`--search`、`--source` 和 `--state`。重复同一个 flag 可以匹配多个取值中的任意一个。

```bash
clickhousectl cloud clickstack alert list <service-id> --state ALERT --state PENDING --tag checkout
```

日志 source 在 `source create|update --file` 中接受 OpenTelemetry 的 `eventNameExpression` 与 `severityNumberExpression` 字段，metric 与 PromQL source 接受 `minAutoGranularity`。

CLI 仍然会在发送之前拒掉 `--file` 请求体里的未知 key，但现在把取值交给 API 校验。ClickStack 里出现新的图表类型或枚举值时，不再需要等一次 CLI 发布才能用。

参见 [ClickStack 指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/clickstack.md)。

## 组织与 BYOC

三个新的 Beta 命令组：

- `cloud org byoc access` 控制 ClickHouse 人员何时可以访问你的 BYOC 基础设施。`--mode always` 允许，`--mode never` 拒绝，`--mode window` 允许从 `--start` 起 `--duration` 秒的时间窗。
- `cloud org preview` 列出提供给该组织的预览特性，并开关它们。
- `cloud member notification-settings` 列出并更新某个成员对其角色通知默认值的个人覆盖，来源可以是 flag 或 `--file` 请求体。

```bash
clickhousectl cloud org byoc access update <byoc-id> --mode window \
  --start 2026-11-10T09:00:00Z --duration 14400
clickhousectl cloud org preview list
clickhousectl cloud member notification-settings update <user-id> --effect disabled \
  --notification service_backup_failed --resource <service-id> --channel email
```

`cloud org role list` 和角色名查找现在会翻完每一页，因此对拥有超过 250 个角色的组织仍然完整。`cloud activity list` 默认返回最近 7 天，因为一个繁忙组织的完整历史会淹没 agent 的上下文。更早的条目请传 `--from-date`。`--to-date` 现在包含所指定的那一天。

## 为自动化与 agent 而构建

### 异步命令会告诉你要轮询什么

异步 Cloud 写操作在 API 接受之后立即返回。Agent 很少去读文档里的完成条件表，于是只能猜该轮询什么。这些命令的 `--json` 输出现在带一个 `next` 对象，里面有解析后的读取命令、要检查的字段，以及表示完成或失败的取值：

```json
"next": {
  "command": "clickhousectl cloud clickhouse get 1234-... --org-id 5678-... --json",
  "field": "state",
  "until": ["running"],
  "fail_on": ["failed"],
  "interval_seconds": 5
}
```

原样执行 `command`，当 `field` 取到 `until` 里的某个值时停止。它覆盖 ClickHouse 服务的 create、start、wake、stop 和 delete，Postgres 的 create、restore、read-replica create、resize 和 promote，ClickPipe 的 start、stop 和 resync，CDC 扩缩容，以及反向私有 endpoint 的创建。没有可靠完成信号的命令（例如 Postgres switchover 或 HA 变更）不带 `next`，[自动化参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/automation.md)说明了这些情况该检查什么。

### 可以据以分支的退出码与错误码

- **403 不再是认证错误。** 以前每个 Cloud API 的 403 都会以 `auth_required` 退出 4，于是一次配额或策略拒绝会把 agent 赶去用一把有效 key 重新登录。现在 403 以 `http_4xx` 退出 1，并带上服务器的消息。exit 4 保留给 401、缺少凭证和凭证校验被拒。
- **非法输入一律退出 2。** 解析之后才检查、但永远不可能成功的输入——比如未知的 `--provider`、格式错误的 `--ip-allow`，或含未知字段的 `--file` 请求体——以前会退出 1。空资源 ID（常见于未设置的 shell 变量）同样算 usage error，并且什么都不会发送。
- **`resource_not_found` 名副其实。** 无论按 ID 还是 `--name` 选中缺失资源，都会一致地报它，且它的 `command` 字段会列出该作用域内确实存在的东西。对仍然存在的服务执行 delete 而被 API 拒绝时，报的是 `http_4xx`。
- **错误会点名问题所在。** 读不到的 `--file` 会点出 flag 与路径。形状不对的请求体会点出问题取值的 JSON 路径，例如 `policies[0].permissions[0]`。help 会列出 `--file` 的请求体字段，枚举错误会列出可接受的取值。
- **统一的 JSON 错误信封。** `update` 和 `skills` 的失败，以及 `auth login`、`logout` 和 `signup`，现在都遵循 JSON 模式。本地错误把 clickhousectl 自己的摘要放在 `message`，把来自其他程序（ClickHouse、Docker、操作系统）的文本放进 `details`。

### 更小的变更

- 在检测到编码 agent 时，`CLICKHOUSECTL_AUTO_JSON=0` 可以保持人类可读输出。显式的 `--json` 仍然优先。
- Resize、HA 与 CDC 扩缩容的更新会说变更「已被接受」而非「已完成」。
- 以 `-` 开头的分页游标现在会被接受，并且每条提示建议的列表命令都会检查能否解析。

## 可校验的安装与更安全的更新

到目前为止，安装脚本、npm 的 postinstall 和 `update` 都只是信任到某一个下载路径的 TLS，没有任何环节校验二进制本身。从 v0.6.0 起，每个 release 都会为它的归档发布 `SHA256SUMS` 文件和一个 GitHub build provenance 证明。归档从 builds.clickhouse.com 提供，而 `SHA256SUMS` 从 GitHub release 读取——于是投递归档的服务器无法同时为它背书。

| 安装路径 | 校验内容 |
| --- | --- |
| 安装脚本 | 归档对照 GitHub release 的 `SHA256SUMS`。不匹配则什么都不装 |
| `clickhousectl update` | 解压前做同样的校验。不匹配则已安装的二进制保持不变 |
| npm | 归档对照发布时嵌入 npm 包的 `SHA256SUMS` |
| pip、uv、pipx | 没有单独下载。二进制就在 PyPI 提供的 wheel 里 |
| `cargo install` | 从 crates.io 源码构建，Cargo 会对照 index checksum 校验 |

要确认某个归档确实由仓库的 release workflow 构建，用 GitHub CLI 验证它的证明：

```bash
gh attestation verify "clickhousectl-${TARGET}-${VERSION}.tar.gz" -R ClickHouse/clickhousectl
```

`update` 本身也更谨慎：

- 它拒绝覆盖由 npm、pip、uv 或 pipx 管理的二进制，并打印包管理器的升级命令。
- 它只在新二进制成功跑通 `--version` 之后才替换。失败则保留旧二进制。
- 最新版本从 builds.clickhouse.com 解析。0.5.0 问的是 GitHub API，后者对每个 IP 每小时只允许 60 次未认证请求，所以 `update` 可能因 `403 rate limit exceeded` 失败。如果你在 0.5.x 上踩到这个，重跑安装脚本。
- 后台更新检查可以用 `CLICKHOUSECTL_NO_UPDATE_CHECK=1` 关掉。`--version` 不再在网络上等最多 10 秒，检查失败后会在 1 小时后重试，而不是 1 天后。

参见 [release 校验](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/install-verification.md)。

## 认证

**OAuth 登录被钉在它的授权服务器上。** `cloud auth login` 现在会把授权服务器的配置跟令牌一起保存，之后每次刷新都用这份保存的配置。0.5.x 保存的登录没有它，所以 `auth status` 会把 OAuth 显示为 `Login required`，Cloud 命令以 exit 4 结束并提示重新登录。升级后执行一次 `clickhousectl cloud auth login`。

**保存的 API key 只对它被保存时对应的 API 有效。** 当 `auth login --api-key` 用 `--url` 对非生产 API 校验一把 key 时，该 API 会跟 key 一起保存。之后某条命令指向了不同的 API，就会以 exit 4 结束而不发送这把 key。

**保存的凭证失败即关闭（fail closed）。** 一个存在但读不了的 `credentials.json` 会让 Cloud 命令停下，并在错误里点出该文件。CLI 不再回退到你并不想使用的环境变量或 OAuth 凭证。无法刷新的 OAuth 登录会被保留并报为 `Expired`，以前则是被删掉。令牌以原子方式写入，刷新带锁，因此两条并发命令不会把文件写坏。

**存储的 query key 已移除。** 自 0.5.0 起，`cloud clickhouse query` 会把你的活动 API key 绑定到服务的 Query API endpoint。0.6.0 不再使用早期版本创建并存储的按服务 query key，尽管这些 key 本身仍存在于你的组织中。它也移除了 `repair-query-key`。残留记录会在该服务下一次查询或删除时清除，CLI 会打印针对它点名的那把 key 的 `cloud key delete` 命令。只读 API key 无法绑定自身，现在会以 `query_key_bind_forbidden` 失败，并给出用有写权限 key 执行绑定的命令。

另外：当凭证覆盖多个组织且未选定任何组织时，命令退出 2 并列出每个组织的 ID 与名称。匹配到多个组织的 `--org-name` 会列出可传给 `--org-id` 的 ID。OAuth device flow 可以通过设置 `CLICKHOUSECTL_AUTH_URL` 和 `CLICKHOUSECTL_CLIENT_ID` 对自定义 API 目标登录。

参见[认证参考](https://github.com/ClickHouse/clickhousectl/blob/main/docs/reference/authentication.md)。

## 本地开发改进

**运行你自己编译的 ClickHouse 构建。** `local install --binary <PATH>` 会把文件复制到 `~/.clickhouse/versions/`，用副本跑一次 `--version`，然后按它报告的版本安装。此后 `local use`、`clickhouse start --version` 和 `local remove` 都把它当作普通安装对待。重新构建后用 `--force` 替换。

```bash
clickhousectl local install --binary ~/ClickHouse/build/programs/clickhouse
```

其余是一轮修复：

- 被停止的服务器会用它上次运行的版本重启。以前 `stop` 会清掉记录的版本，于是之后不带 `--version` 的 `start` 会用默认版本跑这个数据目录，静默地升级或降级了它。
- 接受服务器名的命令在名字被省略时遵循同一条选择规则：先找名为 `default` 的服务器，否则用项目里该引擎唯一的服务器。若有多台且没有 `default`，则以 `server_selection_required` 失败并列出名字。`remove` 从不猜。
- 诸如 `list` 这样的只读命令不再在当前目录创建 `.clickhouse/`。
- 端口检查能识别通配与 `::1` 监听，拒绝端口 0 以及 HTTP 与 TCP 端口相同的情况，并且被省略的端口绝不会占用另一个监听器已用的那个。
- 服务器进程用原生方式查找，不依赖 `pgrep`、`ps` 或 `lsof`，并且在信任存储的 PID 之前会先确认它确实是一个 ClickHouse 服务器。
- `local clickhouse stop`、`remove` 和 `local remove` 不再需要 Docker。
- 精确版本在 Intel macOS 上重新可以安装。
- `dotenv` 会给含 `$` 或其他 shell 特殊字符的值加引号。

本地 Postgres 方面：

- `local postgres client` 在第一条失败的语句处停下脚本并退出 3。以前失败的 `--queries-file` 或管道脚本会打印错误却退出 0。要跑完剩余语句请传 `-- -v ON_ERROR_STOP=0`。
- 新容器命名为 `clickhousectl-pg-<project hash>-<name>-<major>`，于是两个项目可以使用相同的实例名。已有容器保持原名。
- 恢复一个端口已被占用的实例会以 `port_in_use` 失败。停止一个已停止的实例会成功并报 `already_stopped`。

参见[本地开发指南](https://github.com/ClickHouse/clickhousectl/blob/main/docs/guides/local-development.md)。

## 命令重命名

`local server` 现在是 `local clickhouse`，`cloud service` 现在是 `cloud clickhouse`，并用 `ch` 与 `pg` 作为两种引擎的短别名。旧名字仍然可用。在本地，每种引擎的 `list` 与 `stop-all` 现在只覆盖该引擎，而 `local status` 会同时显示两者。

## 升级说明 {#upgrade-notes}

重命名保留了旧写法，所以多数脚本照常工作。下面这些变更需要动作，或者会改变现有脚本看到的结果。

### 破坏性变更

| 变更 | 0.5.x | 0.6.0 |
| --- | --- | --- |
| 早期版本保存的 OAuth 登录不可用 | 保存的登录会被刷新并使用 | `auth status` 显示 `Login required`。执行一次 `clickhousectl cloud auth login` |
| `local server list` 与 `local server stop-all` 只覆盖 ClickHouse | 两者都列出并停止 ClickHouse 与 Postgres | `local status` 列出两种引擎。`local postgres stop-all` 停止 Postgres |
| `repair-query-key` 被移除，存储的按服务 query key 不再使用 | `cloud service repair-query-key <id>` | 查询会绑定活动 API key。用 `cloud key delete` 删除残留的 `clickhousectl-query-<service-name>` key |
| Kafka ClickPipe 的 create 与 discovery 需要认证。Kafka、Kinesis 与 Pub/Sub 的 create 需要列 | 请求发出，API 拒绝（exit 1） | 在任何请求之前以 usage error（exit 2）失败。传入 `--auth` 或某个凭证 flag，以及 `--column` 或 `--columns-from` |
| 本地命令的 JSON `project_scope` | 存在 `parent_projects_searched` | `kind` 为 `project_root`、`current_directory` 或 `env_override`。`parent_projects_searched` 被移除 |

### 行为变更

| 变更 | 0.5.x | 0.6.0 |
| --- | --- | --- |
| 项目作用域 | 当前目录的精确路径 | 当前目录或某个父目录中最近的 `.clickhouse/`，向上到 home 目录为止。共享父目录里的 `.clickhouse/` 现在会成为其下目录的项目，所以请在每个项目里跑 `local init` |
| 与凭证无关的 Cloud API 403 | Exit 4，`auth_required` | Exit 1，`http_4xx` |
| 解析之后才发现的非法输入 | Exit 1，错误码 `other` | Exit 2，usage error |
| `local postgres client` 带文件或管道脚本 | 失败语句之后继续，退出 0 | 在第一条失败语句处停下，退出 3 |
| 不带日期的 `cloud activity list` | 全部历史 | 最近 7 天。需要更多请传 `--from-date` |
| 对 npm、pip、uv 或 pipx 安装执行 `clickhousectl update` | 覆盖了被管理的二进制 | 拒绝，并打印包管理器的升级命令 |
| 服务 create 上的 `--custom-region` | 发送一个 CLI 不认识的 region | `--region` 的废弃别名，1.0.0 中移除 |
| 用脚本或 `update` 安装早于 v0.6.0 的 release | 不校验 checksum 直接安装 | 拒绝，因为那些 release 没有 `SHA256SUMS` |

> 💡 **译注**：为什么 403 从「认证错误」改回「普通 HTTP 错误」是个值得写进发布说明的修复？因为在 Cloud API 里 403 有两种含义：401 才是「你是谁我不知道」，403 是「我知道你是谁，但不允许」。旧实现把两者都映射到 exit 4 与 `auth_required`，于是配额超限、策略拒绝、服务被删除保护挡住这些情况，都会让自动化脚本去刷一次登录——登录当然会成功，然后下一次调用继续 403，形成一个看不出原因的循环。把 403 归到含服务器消息的 `http_4xx`、只让 401 与凭证缺失走 exit 4，等于让退出码重新对应「该修什么」：4 去修凭证，1 去读错误文本里的业务原因。这也是本版 `resource_not_found` 能在 `command` 字段里列出「该作用域内到底有什么」的前提——错误必须先被正确分类，才能附带可执行的下一步。

## Rust API 库

`clickhousectl` 构建在 [`clickhouse-cloud-api`](https://crates.io/crates/clickhouse-cloud-api) 之上，这是一个 ClickHouse Cloud API 的类型化 Rust 客户端，与 CLI 同步发布。从 0.6.0 起它有了[变更日志](https://github.com/ClickHouse/clickhousectl/blob/main/crates/clickhouse-cloud-api/CHANGELOG.md)，说明 Rust 调用方升级时需要改什么。本版较大的变更：

- 时间戳字段改为 `jiff::Timestamp`，以前是 `chrono` 类型。在传输层仍然是 UTC 的 RFC 3339。
- 含必填字段的请求结构体不再实现 `Default`，于是 `..Default::default()` 无法静默填上一个 API 刚刚改为必填的字段。
- 该 crate 重新导出 `reqwest`，于是预构建的 HTTP 客户端与库使用同一版本。

## 致谢

感谢 [Emanuele De Cupis](https://github.com/balanza)，他加入了对自定义 API 目标的 OAuth device 登录（[#1082](https://github.com/ClickHouse/clickhousectl/pull/1082)）；感谢 [@divyenduz](https://github.com/divyenduz)，他摘掉了 Postgres 的 Beta 标签（[#1382](https://github.com/ClickHouse/clickhousectl/pull/1382)）；也感谢 [Andrey Chudnovskiy](https://github.com/achudnovskij)，他加入了 Postgres 19（[#1462](https://github.com/ClickHouse/clickhousectl/pull/1462)）。

---

## 总结

- **升级只需要两个动作**：跑一次 `clickhousectl cloud auth login` 修好被钉住的 OAuth 登录；在每个项目根跑一次 `local init`，因为 `.clickhouse/` 现在是项目边界。
- **项目作用域是这一版最影响日常的改动**：作用域从「当前目录」变成「向上最近的 `.clickhouse/`」，好处是终于可以在子目录里干活，代价是共享父目录里若存在 `.clickhouse/`，其下所有目录都会被归到同一个项目。
- **配置分层让团队约定可检入仓库**：`~/.clickhouse/config.d/` → `clickhouse/config.d/` → `--config NAME`，后者覆盖前者，而数据路径与端口永远由 CLI 兜底，避免配置把两个人指到同一个数据目录。
- **供应链层面补上了校验**：安装脚本、`update`、npm 三条路径都对照 `SHA256SUMS`，归档与校验文件来自不同主机，`update` 还要新二进制跑通 `--version` 才替换——这是「装 CLI」这件事第一次有了可验证的终点。
- **给 agent 的三件基础设施**：`next` 对象告诉它异步命令该轮询什么，401/403 的区分让退出码真正可分支，`search` 与 help 里的权限列表让它能先查再执行。
- 一句话：v0.6.0 的多数改动不是新功能，而是把 CLI 的行为收敛到「可以被脚本信任」——这对人类用户是稳定性，对 agent 用户是可编程性。
