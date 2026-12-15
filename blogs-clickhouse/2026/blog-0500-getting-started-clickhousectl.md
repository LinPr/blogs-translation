# clickhousectl 上手指南：本地与云端通用的 ClickHouse CLI

> 原文标题：Getting started with clickhousectl: the ClickHouse CLI for local and cloud
> 原文链接：https://clickhouse.com/blog/getting-started-clickhousectl
> 发布日期：2026-07-30
> 原文作者：Al Brown

---

## 核心要点

- `clickhousectl`（别名 `chctl`）把两件事装进一个静态二进制：本地 ClickHouse 版本/实例/项目脚手架管理，以及 ClickHouse Cloud 的服务操作。
- 一条命令安装：`curl https://clickhouse.com/cli | sh`，装到 `~/.local/bin/clickhousectl` 并创建 `chctl` 别名；版本二进制放在 `~/.clickhouse/versions/`，全机共享，不会每个项目重下一份。
- 项目脚手架固定四个目录 `tables/`、`materialized_views/`、`queries/`、`seed/`，把 schema 变成可版本化的文件，本地是唯一事实来源，Cloud 只是另一个执行目标。
- 命名 server 每个都有独立的 data 目录（`.clickhouse/servers/<name>/data/`），端口冲突时自动改端口，因此可以 `dev` 跑生产版本、`staging` 跑待升级版本做升级验证。
- Cloud 的权限被**刻意拆成两层**：浏览器 OAuth 只给读权限；任何改状态的操作（建服务、扩缩容、迁移 schema）都必须显式配置 API key——因为 `chctl` 是 agent 也能驱动的工具，这一步强制你确认「是否真要把写权限交给它」。
- 自带三个 agent skill（`clickhouse-best-practices` 含 28 条规则、`clickhousectl-local-dev`、`clickhousectl-cloud-deploy`），`chctl skills --agent claude` 一条命令装进 `.claude/skills/`。

## 导读

这篇是一份操作手册，回答的是「一个新项目从装 ClickHouse 到跑进 CI，最短路径长什么样」。作者给出的答案是收敛到一个 CLI：本地版本、命名 server、项目目录结构、Cloud 服务、agent skill、CI 集成六件事都用同一套命令表达。读完之后你手上会有一份可直接抄的目录骨架、一段能跑通的 GitHub Actions workflow，以及一个设计上值得注意的取舍——为什么读权限可以走 OAuth、写权限必须走 API key。如果你正在纠结「本地开发环境和云端 schema 怎么保持一致」，这篇的答案很干脆：schema 写成文件，本地是 source of truth。

---

如果你经常用 ClickHouse，通常需要两样东西：一个干净的本地环境，以及一种从终端管理 Cloud 服务的方式。`clickhousectl` 把这两样都放在一处。它负责本地版本管理、隔离的 server、项目脚手架和 ClickHouse Cloud 操作，不用把你打发到一堆 shell 脚本里。

安装它：

```shell
curl https://clickhouse.com/cli | sh
```

安装脚本会检测你的操作系统和架构，把二进制放到 `~/.local/bin/clickhousectl`，并创建 `chctl` 别名。确认它在你的 PATH 上：

```shell
chctl --version
```

## 引导一个项目

安装一个 ClickHouse 版本并把它标记为活跃版本：

```shell
chctl local use stable
```

如果你还没装，这会拉取最新的 stable 版本，并把它设为活跃版本。二进制文件放在 `~/.clickhouse/versions/` 下，由这台机器上的所有项目共享，所以你不会每次都重新下载一遍 ClickHouse。确认当前用的是哪个：

```shell
chctl local which

26.2.8.7 (stable)
```

要列出本地已安装的版本，或者查看上游所有可用版本：

```shell
chctl local list
chctl local list --remote
```

需要时固定到某个具体发布版本：

```shell
chctl local use 26.3
```

现在为项目建一个目录并进入其中。脚手架布局、命名 server 的 data 目录以及 SQL 文件都**以你执行 `chctl` 时所在的目录为作用域**，所以请一开始就为它选好位置：

```shell
mkdir events-pipeline && cd events-pipeline
```

生成脚手架布局：

```shell
chctl local init

clickhouse/
├── tables/              # CREATE TABLE statements
├── materialized_views/  # Materialized view definitions
├── queries/             # Saved analytical queries
└── seed/                # Test data (CSVs or INSERT scripts)
```

一套合理的标准布局能帮人和 agent 同样看清正在发生什么。把 `tables/` 和 `materialized_views/` 当作你 schema 的唯一事实来源，日常查询丢进 `queries/`，开发过程中需要加载的数据放在 `seed/`。

把建表语句写到 `clickhouse/tables/events.sql`：

```sql
CREATE TABLE IF NOT EXISTS events
(
    timestamp DateTime,
    user_id   UInt64,
    event     LowCardinality(String),
    properties String
)
ENGINE = MergeTree()
ORDER BY (event, timestamp)
```

启动一个命名 server 并应用它：

```shell
chctl local server start --name dev
chctl local client --name dev --queries-file clickhouse/tables/events.sql
```

这样你就得到了一个隔离的实例，它有自己的 data 目录 `.clickhouse/servers/dev/data/`。命名 server 想跑多少个都行，它们之间不共享状态。

灌一些数据。写到 `clickhouse/seed/events.sql`：

```sql
INSERT INTO events VALUES
    (now(), 1, 'page_view', '{"page": "/pricing"}'),
    (now(), 2, 'signup', '{"plan": "cloud"}'),
    (now(), 1, 'page_view', '{"page": "/docs"}');
```

应用它并查询：

```shell
chctl local client --name dev --queries-file clickhouse/seed/events.sql
chctl local client --name dev --query "SELECT event, count() FROM events GROUP BY event"

┌─event─────┬─count()─┐
│ page_view │       2 │
│ signup    │       1 │
└───────────┴─────────┘
```

## 管理本地开发 server

当你并排跑多个版本时，命名 server 会变得更有用。在 `dev` 旁边再起第二个 server，但用不同发布版本：

```shell
chctl local server start --name staging --version latest
```

`--version` 只对这一个 server 覆盖你固定的版本。`dev` 继续跑在 `chctl local use stable` 解析出的那个版本上；`staging` 跑在 `latest` 此刻解析出的版本上。如果那个版本没装，`chctl` 会先把它取下来。

列出它们：

```shell
chctl local server list
+---------+---------+-------+------------+-----------+----------+
| Name    | Status  | PID   | Version    | HTTP Port | TCP Port |
+---------+---------+-------+------------+-----------+----------+
| dev     | running | 99493 | 26.2.8.7   | 8126      | 9003     |
| staging | running | 98060 | 26.4.1.997 | 8128      | 9007     |
+---------+---------+-------+------------+-----------+----------+

2 servers, 2 running
```

这就是做升级测试的套路：让 `dev` 保持在你生产环境的版本上，把 `staging` 指向你正在评估的版本，然后把同一批 schema 文件应用到两者。如果有东西坏了，你在升级之前就会知道。

默认端口被占用时端口会自动分配，所以你不必自己管。

把同样的 schema 文件应用到新 server：

```shell
chctl local client --name staging --queries-file clickhouse/tables/events.sql
```

然后对任意一个 server 跑你保存好的查询：

```shell
chctl local client --name staging --queries-file clickhouse/queries/daily_events.sql
```

用完了就停掉一个 server：

```shell
chctl local server stop staging
```

或者把它连同 data 目录一起彻底删除：

```shell
chctl local server remove staging
```

## 连接 ClickHouse Cloud

到目前为止你看到的每条命令都有一个 Cloud 对应版本。

Cloud 的认证在设计上被拆成两半。基于浏览器的 OAuth 只给你只读权限。任何会改变状态的操作（创建服务、扩缩容、应用 schema 变更）都需要显式的 API key 认证。

之所以这样拆，是因为 `chctl` 是一个 agent 也能驱动的工具。获取 API key 需要在 Cloud 控制台做一次刻意的操作，这就逼出那个问题：我是否真的想给这个 CLI（以及随之而来的、运行它的任何东西）对我 Cloud 账户的写权限？

{{< figure src="/images/posts/clickhouse/blog-0500-getting-started-clickhousectl/01-flow.svg" caption="clickhousectl 的三层职责与权限：local 无需认证，Cloud 读走浏览器 OAuth，Cloud 写必须显式 API key——写入权限被刻意做成独立的一步。" >}}

以只读方式认证：

```shell
chctl cloud auth login
```

OAuth 会在你的浏览器中打开，令牌之后缓存在本地。如果你属于多个 Cloud 组织，先列出来再挑一个：

```shell
chctl cloud org list
+-------------------+--------------+
| Name              | ID           |
+-------------------+--------------+
| CLICKHOUSECTL_CLI | 5fae43a3-... |
+-------------------+--------------+
```

只有一个组织时，`chctl` 会自动选中它，你可以跳过这一步。有多个组织时，用 `--org-id` 给命令划定作用域：

```shell
chctl cloud service list --org-id 5fae43a3-xxxx-xxxx-xxxx-6e139718b9a3

+------+----------+---------+----------+-----------+--------------+
| Name | ID       | State   | Provider | Region    | Endpoint     |
+------+----------+---------+----------+-----------+--------------+
| blog | c04e...  | running | aws      | us-east-1 | xyz...cloud  |
+------+----------+---------+----------+-----------+--------------+
```

对于任何会写入的操作，在 [Cloud 控制台](https://clickhouse.cloud)里生成一个 API key，并用它认证：

```shell
chctl cloud auth login --api-key <key> --api-secret <secret>
```

或者把 `CLICKHOUSE_API_KEY` 和 `CLICKHOUSE_API_SECRET` 设为环境变量，`chctl` 会自动读取。API key 在创建时就绑定到单个组织，所以用这种方式认证后不再需要 `--org-id`。认证流程的改进敬请期待。

有了写权限，就可以创建服务：

```shell
chctl cloud service create --provider aws --region us-east-1 --name getting_started

Service created successfully!

Service: getting_started
  ID: c04e0b96-xxxx-xxxx-xxxx-a91717ae4906
  State: provisioning
  Provider: aws
  Region: us-east-1
  Replicas: 3
  Min Memory/Replica: 16 GB
  Max Memory/Replica: 120 GB
  Host: xyz.us-east-1.aws.clickhouse.cloud
  Port: 9440

Credentials (save these, password shown only once):
  Username: default
  Password: xyz
```

把密码存到你能取回的地方。它不会再次显示。

扩缩容也是同样的方式。只传你想改的参数，不需要把每个参数都重述一遍：

```shell
chctl cloud service scale c04e0b96-xxxx-xxxx-xxxx-a91717ae4906 --num-replicas 4

Service getting_started scaling updated
  Replicas: 4
```

应用你在本地开发好的 schema 文件：

```shell
chctl cloud service client --name getting_started --queries-file clickhouse/tables/events.sql --user default --password xyz
```

## 与 AI agent 协同开发

`chctl` 自带面向编码助手的 agent skill。安装 Claude Code 那一套：

```shell
chctl skills --agent claude
```

三个 skill 会落到 `.claude/skills/`：

- [`clickhouse-best-practices`](https://github.com/ClickHouse/agent-skills/tree/main/skills/clickhouse-best-practices)：28 条规则，覆盖 schema 设计、查询优化和写入。它让 agent 在主键、数据类型、JOIN 和分区这些事上保持诚实。
- [`clickhousectl-local-dev`](https://github.com/ClickHouse/agent-skills/tree/main/skills/clickhousectl-local-dev)：如何用 `chctl` 管理版本、生成项目脚手架、启动 server、编写 schema、灌入种子数据。
- [`clickhousectl-cloud-deploy`](https://github.com/ClickHouse/agent-skills/tree/main/skills/clickhousectl-cloud-deploy)：Cloud 认证、服务创建、从本地迁移 schema，以及应用的连接配置。

装好这些之后，像这样的提示词：

> 帮我搭一个追踪 Web 分析事件的 ClickHouse 项目。我要存页面浏览、会话和转化。

会让 agent 拿起 `clickhousectl-local-dev`，然后大致做这些事：

- 安装一个 ClickHouse 版本
- 生成项目脚手架
- 启动 dev server
- 写出 `clickhouse/tables/page_views.sql`、`sessions.sql`、`conversions.sql` 之类的文件
- 灌入种子数据
- 运行验证

接着再补一句：

> 把这个推到 ClickHouse Cloud。在 AWS us-east-1 创建一个服务。

它就会切到 `clickhousectl-cloud-deploy`：`cloud auth login`、`cloud service create`，然后针对它刚在本地写好的同一批 SQL 文件执行 `cloud service client --queries-file`。本地项目是唯一事实来源，Cloud 只是另一个目标。

> 💡 **译注**：为什么写权限要单独设一道 API key 的门槛？因为 `chctl` 被设计成「agent 可以直接驱动」的工具，而 agent 的一个常见失败模式是**过度执行**——你让它查一下服务列表，它顺手把 `service create` 也跑了。浏览器 OAuth 的令牌是「人点一下就能拿到」的东西，天然不该带写权限；API key 必须在控制台里刻意生成并手工注入环境变量，这就把「授予写权限」变成一个必须由人显式完成的动作。这个模式值得所有给 agent 用的 CLI 抄：**读权限可以顺手，写权限必须刻意**。

## 在 CI/CD 中使用 clickhousectl

`chctl` 是一个静态二进制，带 JSON 输出和环境变量认证，所以能直接塞进流水线，不需要写很多包装脚本。

下面是一个 GitHub Actions workflow，它在每次 push 时启动 ClickHouse、应用你的 schema 并跑测试查询：

```yaml
name: Schema validation
on: [push]

env:
  CLICKHOUSE_VERSION: "26.3"

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install clickhousectl
        run: curl https://clickhouse.com/cli | sh

      - name: Install ClickHouse
        run: chctl local install ${{ env.CLICKHOUSE_VERSION }}

      - name: Start server
        run: chctl local server start --name ci

      - name: Apply schema
        run: |
          for f in clickhouse/tables/*.sql; do
            chctl local client --name ci --queries-file "$f"
          done

      - name: Run test queries
        run: |
          for f in clickhouse/queries/test_*.sql; do
            chctl local client --name ci --queries-file "$f"
          done

      - name: Stop server
        run: chctl local server stop ci
```

把 `CLICKHOUSE_VERSION` 固定成和生产一致。升级时只改这一处，下一次 push 时 CI 就会用新版本验证你的整套 schema——这已经是一次升级前所需信心的大部分。

如果 CI 需要向 Cloud 写入，在 workflow 里把 `CLICKHOUSE_API_KEY` 和 `CLICKHOUSE_API_SECRET` 设为 secret，`chctl` 会自动读取。或者显式传入：

```shell
chctl cloud auth login --api-key $CLICKHOUSE_API_KEY --api-secret $CLICKHOUSE_API_SECRET
```

`--json` 会给出机器可读输出，方便下游脚本化处理：

```shell
chctl cloud service list --json | jq '.[0].id'
```

## 下一步

clickhousectl 在 [github.com/ClickHouse/clickhousectl](https://github.com/ClickHouse/clickhousectl) 开源。想了解它背后的设计思路，请看 [Introducing clickhousectl](/blog/introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud)。

如果你还没有 ClickHouse Cloud 账户，[注册](https://clickhouse.cloud)一个，然后把最后两节对着一个真实服务跑一遍。

---

## 总结

- **本地和云端共用一个二进制，但凭证模型必须分开**。`chctl local` 完全不需要认证，`chctl cloud` 的读操作走浏览器 OAuth，写操作必须显式 API key。这个拆分对 CI 尤其重要：只读的 job 可以共享 OAuth 令牌，会改状态的 job 才注入 secret。
- **`chctl local init` 生成的目录结构是这套工具真正的价值所在**。`tables/` 和 `materialized_views/` 成为 schema 的唯一事实来源后，本地 server、Cloud 服务、CI 三者执行的其实是同一批 `.sql` 文件——「本地和云端 schema 不一致」这个问题从流程上被消除。
- **命名 server 天然支持升级验证**：`--version` 只覆盖单个 server，所以让 `dev` 停在生产版本、`staging` 指向候选版本、对两者应用同一批 schema 文件，就是一次低成本的前置验证。
- **端口和 data 目录都是自动隔离的**，可以放心并行开多个 server；但反过来说，server 的状态只在你执行 `chctl` 的那个目录下，换目录就等于换了一套环境，这一点容易踩。
- **agent skill 是这套 CLI 的一等公民，不是附加物**。`clickhouse-best-practices` 的 28 条规则本质上把「ClickHouse 该怎么做」编码成了 agent 可执行的约束，这比把最佳实践写进文档更有效。
- 一句话概括：`clickhousectl` 把 ClickHouse 项目的「环境、结构、权限」三件事从脚本堆里收回到一个可版本化、可被 agent 驱动的入口。
