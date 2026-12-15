# clickhousectl v0.3.0 有哪些新东西

> 原文标题：What's new in clickhousectl v0.3.0
> 原文链接：https://clickhouse.com/blog/clickhousectl-v0-3-0
> 发布日期：2026-07-23

---

## 核心要点

- 在 agent 环境里运行时，`clickhousectl` 会自己识别出来并把 stdout 默认切到 JSON 输出，判据是 `AGENT`、`AI_AGENT` 等非敏感环境变量。
- 退出码对齐 [`gh`](https://cli.github.com/) 的约定：`0` 成功、`1` 一般错误、`2` 用户取消、`4` 需要认证，脚本可以按失败原因分支。
- `cloud service query` 新增 OAuth：用 OAuth 时**不必先开通 Query Endpoint**；idle 服务会被自动唤醒，stopped 服务则拒绝唤醒并提示手动 start。
- 本地服务支持按名字挂载自定义配置文件（`.xml` / `.yaml` / `.yml`），文件会叠加在默认配置之上，只需写要改的部分。
- 安装渠道新增 Python 生态：`pip install`、`pipx install`、`uv tool install` 都能装。
- 版本解析优先查本地已安装版本，命中就离线即时返回；`local use 26.5` 这类命令不再必须联网。

## 导读

这是一份发布说明，回答的是「agent 用 CLI 时到底卡在哪，v0.3.0 怎么逐个解决」。文章列出的改动几乎都指向同一个方向：让 CLI 在无人值守、被程序调用的场景下更可预测——结构化输出、可分支的退出码、OAuth 免预置、离线版本解析。同时它也补齐了人类用户的常规需求：一行命令把 `clickhouse` 放到 PATH、用自定义配置文件覆盖默认设置、多几个安装渠道。读完你能判断哪些改动会直接影响你的 agent 工作流，哪些只是顺手装个包更方便。

---

[`clickhousectl`](https://github.com/ClickHouse/clickhousectl) 是 ClickHouse 的 CLI，覆盖本地与云端，目标同时服务人类和 AI agent 用 ClickHouse 开发。

[v0.2.0](https://clickhouse.com/blog/clickhousectl-v0-2-0-postgres-clickpipes-more) 带来了托管 Postgres、覆盖八个数据源的 ClickPipes，以及 SQL-over-HTTP。v0.3.0 带来一批面向 agent 体验的改进、更多安装方式、Query Endpoint 的 OAuth 支持，以及自定义配置。

如果你已经装了，就地升级：

```bash
clickhousectl update
```

如果还没装，从下面挑一个你顺手的方式：

```bash
curl https://clickhouse.com/cli | sh
pip install clickhousectl
uv tool install clickhousectl
npm i -g clickhousectl
cargo install clickhousectl
```

## PATH 上一个全局的 `clickhouse`

当你用 `clickhousectl local use latest` 选定默认 ClickHouse 版本后，它现在会把 ClickHouse 放到你 PATH 上的 `~/.local/bin/clickhouse`。这类似于用二进制自己做 `./clickhouse install`，但版本可以全局地用 `clickhousectl` 管理。这意味着你可以直接 shell 调 `clickhouse` 二进制，用它那一堆子命令（`local`、`benchmark`、`format` 等）。

> 💡 **译注**：为什么这个「放个软链到 PATH」的改动值得一提？因为 `clickhouse` 二进制本身是个多合一工具（`clickhouse local` 做本地分析、`clickhouse benchmark` 跑压测、`clickhouse format` 做数据转换），而 `clickhousectl` 管的是「哪个版本被激活」。两者分工清晰之后，脚本里可以直接写 `clickhouse local -q "..."`，版本切换由 `chctl local use` 负责，不需要在脚本里硬编码二进制路径。

## 改进 agent 体验

### 在 agent 里默认输出结构化结果

在 v0.3.0 里，`clickhousectl` 能检测自己是不是跑在各种 coding agent 内部，并据此自动优化行为。例如在 agent 里运行时，它现在会默认往 stdout 输出 JSON。

这个检测依赖 agent 通过非敏感环境变量自我声明（`AGENT`、`AI_AGENT`，以及一些尚未标准化的、各 agent 专属的变量）。

### 有意义的错误码

与此配套，退出码现在遵循 [`gh`](https://cli.github.com/) 的约定，这样 agent 和脚本就能按失败原因分支处理。

| 码 | 含义 |
| ---- | ------------------------------------------------------------ |
| `0`  | 成功 |
| `1`  | 错误（下面未归类的都算） |
| `2`  | 已取消（用户中止） |
| `4`  | 需要认证（无凭证、401/403、OAuth 只读场景下的写操作） |

## Cloud 凭证的 `.env` 支持

`clickhousectl` 现在会读工作目录下的 `.env` 文件，取其中的 `CLICKHOUSE_` 环境变量。把你的 Cloud API 凭证写进去，任何 `cloud` 命令都会自动用上：

```env
CLICKHOUSE_CLOUD_API_KEY=your-key
CLICKHOUSE_CLOUD_API_SECRET=your-secret
```

## 用 OAuth 查询 ClickHouse Cloud 服务

`cloud service query` 通过 HTTP 对 Cloud 服务执行 SQL。此前它只支持用 API Key 认证，且必须先开通 Query Endpoint。v0.3.0 增加了用 OAuth 查询服务的能力。使用 OAuth 时，你不需要事先开通 Query Endpoint。

```bash
clickhousectl cloud auth login
clickhousectl cloud service query --name my-service --query "SELECT 1"
```

查询一个处于 idle 的服务会自动把它唤醒。而 stopped 的服务永远不会被唤醒，会直接失败并提示你运行 `clickhousectl cloud service start`。

## 本地服务的自定义配置文件

本地服务用一套合理的默认值启动，但有时你就是需要改某个设置。v0.3.0 允许你把配置丢进 `~/.clickhouse/configs/`，再按名字引用：

```bash
mkdir -p ~/.clickhouse/configs
cat > ~/.clickhouse/configs/analytics.xml <<'EOF'
<clickhouse>
    <query_log>
        <database>system</database>
        <table>query_log</table>
    </query_log>
</clickhouse>
EOF

# 看看有哪些可用配置
clickhousectl local server configs

# 带着某个配置启动服务
clickhousectl local server start --config-file analytics
```

这个具名文件会叠加在 ClickHouse 内置默认配置之上，所以只需要写你想改的设置，不必重写一整份配置。文件可以是 `.xml`、`.yaml` 或 `.yml`，引用时可以带扩展名也可以不带。

## 更多安装方式

`clickhousectl` 此前已经通过安装脚本、`cargo binstall`、npm 和 crates.io 分发。v0.3.0 补上了 Python 打包生态：

```bash
pip install clickhousectl
# 或
pipx install clickhousectl
# 或
uv tool install clickhousectl
```

## `local init` 里的 Postgres

`local init` 会为你的 ClickHouse 项目文件脚手架出一套标准目录结构。既然托管与本地 Postgres 现在都是 `clickhousectl` 的一部分，`init` 也会在 `clickhouse/` 旁边多铺一棵 `postgres/` 树：

```bash
clickhousectl local init
```

```
clickhouse/
├── tables/
├── materialized_views/
├── queries/
└── seed/
postgres/
├── tables/
├── views/
├── functions/
├── queries/
└── seed/
```

## 更快、更离线友好的版本解析

当你给出 `stable` 或 `26.5` 这类版本表达式时，`clickhousectl` 现在会**先**检查本机已安装的版本，然后再去访问网络。如果本地就有匹配，`clickhousectl local use 26.5` 这类命令会瞬时完成、并且离线可用；只有本地找不到合适的版本时才回退到远程查询。

## 移除废弃字段

废弃的 API 字段现在会从 CLI 输出里隐藏，以免给 agent 造成困惑。

## 总结

- v0.3.0 的重心是 agent 体验：自动检测运行环境、默认 JSON、按 `gh` 约定分级退出码，让 CLI 更适合被程序驱动而不是被人盯着看。
- OAuth 支持让 `cloud service query` 少了一步「先开通 Query Endpoint」的前置条件，但 OAuth 仍是只读的，写操作还得用 API Key。
- 自定义配置采用「叠加默认值」而非「替换默认值」的语义，所以配置文件可以写得极短，这对维护一组按场景切换的小配置很关键。
- 版本解析先本地后网络，直接带来两个好处：离线可用、以及 `local use` 这类高频命令的响应时间。
- 一个容易踩的边界：stopped 服务不会被自动唤醒，只有 idle 的会；脚本里若假设「查询会自动拉起服务」就会在 stopped 状态下失败。
- 安装渠道扩到 Python 生态后，`pip` / `pipx` / `uv` 用户不必再为一个 CLI 引入 cargo 或 npm 工具链。
