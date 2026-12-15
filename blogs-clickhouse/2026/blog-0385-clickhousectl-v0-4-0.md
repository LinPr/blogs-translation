# clickhousectl v0.4.0 有哪些新东西

> 原文标题：What's new in clickhousectl v0.4.0
> 原文链接：https://clickhouse.com/blog/clickhousectl-v0-4-0
> 发布日期：2026-07-31

---

## 核心要点

- `service create` / `service scale` 现在暴露水平自动扩缩容：固定每个副本的内存、让副本数在 `--min-replicas` 到 `--max-replicas` 之间浮动。
- 水平参数与垂直参数（`--num-replicas`、`--min/max-replica-memory-gb`）互斥；CLI 会在发出任何网络请求前就拒绝只给 `--min-replicas` 而不给 `--max-replicas` 的写法。
- `clickpipe schema-discover`（beta）可以只探测 Kafka / Kinesis 源、推断字段与类型，不必真的建 pipe；但它要求 API Key，不支持只读 OAuth 登录。
- 对象存储连续摄入新增两个控制：`--skip-initial-load`（跳过初始快照）与 `--start-after`（从指定对象 key 之后续读），两者互斥。
- MySQL CDC pipe 可用 `--server-id` 指定复制 server ID，避免多个 pipe 读同一 MySQL 实例时与既有副本冲突。
- 新增匿名使用遥测，但**没有 install ID、没有指纹**，首次运行只打印通知不发送；`telemetry disable`、`DO_NOT_TRACK=1`、`cargo build --no-default-features` 三条路都能关掉。

## 导读

这是 clickhousectl 的月度发布说明，回答的是「v0.3.0 之后又补了哪些能力」。主要内容可以分成四块：云服务的水平自动扩缩容、ClickPipes 的 schema 预探测与摄入起点控制、Postgres 配置的真正局部更新，以及一批围绕本地服务生命周期与安装体验的修正。其中最有争议也最需要说清的是最后新增的匿名遥测——它收了什么、凭什么说不可追踪、怎么关。读完你能判断这些改动里哪些会改变你的脚本行为，也能明确遥测的开关位置。

---

[`clickhousectl`](https://github.com/ClickHouse/clickhousectl) 是 ClickHouse 的 CLI，覆盖本地与云端，目标同时服务人类和 AI agent 用 ClickHouse 开发。

[v0.3.0](https://clickhouse.com/blog/clickhousectl-v0-3-0) 带来了 agent 感知的默认行为、Cloud 的 OAuth 查询，以及本地服务自定义配置。v0.4.0 增加了 Cloud 服务的水平自动扩缩容、ClickPipe schema 探测、对 ClickPipe 摄入更细的控制，以及可退出的匿名使用遥测。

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

## Cloud 服务的水平自动扩缩容

ClickHouse Cloud 服务有两种自动扩缩容模式：垂直（副本数固定，每个副本的内存可变）和水平（每个副本内存固定，副本数可变）。v0.4.0 在 `service create` 和 `service scale` 上暴露了水平扩缩容：

```bash
clickhousectl cloud service create --name my-service \
  --min-replicas 2 --max-replicas 8 --autoscaling-mode horizontal

clickhousectl cloud service scale <service-id> \
  --min-replicas 2 --max-replicas 8 --autoscaling-mode horizontal
```

水平参数与垂直参数互斥（垂直侧是 `--num-replicas`、`--min-replica-memory-gb` / `--max-replica-memory-gb` 组成的可变区间），并且 CLI 会在发出任何网络调用之前就拒绝「给了 `--min-replicas` 却没给 `--max-replicas`」这种写法。水平自动扩缩容要求组织级特性已开启。

> 💡 **译注**：垂直与水平扩缩容为什么必须互斥，而不是「两个都开着更灵活」？因为两者的伸缩维度不同：垂直模式在副本数不变的前提下调整单副本内存，扩缩容意味着**重启副本、重新加载数据到内存**；水平模式内存固定，靠增减副本来扛负载，新副本可以从对象存储冷启动。同时开两套策略会让「扩容」有两个互相冲突的答案，也让计费口径无法确定，所以 CLI 层面就把它做成二选一的开关，并在本地先做参数校验，省掉一次注定失败的 API 往返。

## ClickPipe schema 探测（beta）

`clickpipe schema-discover` 会探测 Kafka 或 Kinesis 源，返回推断出的字段与类型，而不真的创建 pipe。你可以用它先预览 `--column` 定义，再真正建 pipe。它接受与对应 `create` 子命令相同的源连接参数，但不含目标端选项：

```bash
clickhousectl cloud clickpipe schema-discover <service-id> kafka \
  --brokers 'broker:9092' --topics events \
  --format JSONEachRow \
  --auth SCRAM-SHA-256 --username user --password pass
```

注意 `schema-discover` 需要 API key，不支持只读的 OAuth 登录。

## 对 ClickPipe 摄入更细的控制

带连续摄入的对象存储 pipe 新增两个控制项：`--skip-initial-load` 跳过初始快照、只摄入新对象；`--start-after` 从指定对象 key 之后继续摄入：

```bash
clickhousectl cloud clickpipe create object-storage <service-id> \
  --name my-s3-continuous-pipe \
  --source-url 'https://bucket.s3.us-east-1.amazonaws.com/data/**' \
  --format JSONEachRow \
  --continuous \
  --queue-url 'https://sqs.us-east-1.amazonaws.com/123/my-queue' \
  --start-after obj-key-001 \
  --database default --table events \
  --column "event_id:Int64" --column "name:String"
```

`--skip-initial-load` 只在设置了 `--queue-url` 时生效，并且与 `--start-after` 互斥。

MySQL CDC pipe 现在可以用 `--server-id` 设置复制 server ID，这在多个 pipe 读同一个 MySQL 实例、或需要避开与既有副本冲突时很有用：

```bash
clickhousectl cloud clickpipe create mysql <service-id> \
  --name my-mysql-pipe \
  --host mysql.example.com \
  --username root --password pass \
  --table-mapping "mydb.users:mydb_users" \
  --server-id 4242
```

## Postgres 配置的局部更新

`cloud postgres config patch` 现在执行真正的局部更新。只传你想改的设置，配置里其他值保持当前值不变：

```bash
clickhousectl cloud postgres config patch <pg-id> --set max_connections=500
```

## 全局 OAuth token

`cloud auth login` 拿到的 OAuth token 现在全局存放在 `~/.clickhouse/tokens.json`，和你的版本、配置放在一起。既有的项目内 token 文件会在首次使用时自动迁移。OAuth 仍然是**只读**的。

API Key 凭证（`credentials.json`）依旧是项目内的。需要破坏性权限时，按组织 / 项目级别使用 API Key。

## 更安全的本地服务生命周期

`local server stop <name>` 现在是幂等的，与 `docker stop`、`systemctl stop` 的行为一致。停一个存在但没在跑的服务会以退出码 0 成功返回，而不是报错。未知名字仍然会失败，所以拼写错误还能暴露出来。`--json` 输出新增了 `already_stopped` 字段，脚本据此可以区分「真的停了」和「本来就没跑」。

`local remove <version>` 现在拒绝删除正在被某个运行中服务使用的版本。此前它会从服务底下把二进制删掉，然后报告成功。现在它会失败并列出占用它的服务名，加 `--force` 则会先把这些服务停掉：

```bash
clickhousectl local remove 26.5
# Error: Version 26.5 is in use by running server(s): default.
# Stop them first, or pass --force.

clickhousectl local remove 26.5 --force
# Stopped server 'default'
# Removed 26.5
```

`--config` 现在是 `local server start` 的主参数（`--config-file` 作为隐藏别名仍然可用）；`stop-all` 会立即刷新进度输出，所以在优雅退出的等待期间不再看起来像卡住了。

## 匿名使用遥测

v0.4.0 增加了匿名使用遥测，帮助我们理解哪些命令真正重要。每个事件包含：命令路径、传入 flag 的**名字**（绝不是值，也绝不是位置参数）、退出码、CLI 版本、操作系统与架构、是否在 CI 中运行、以及是否在检测到的 coding agent 下运行。这里**没有 install ID，也没有指纹**。

`clickhousectl` 首次运行会打印一次性的遥测通知，并且不发送任何遥测——这样你有机会在发出任何数据之前退出。退出方式有以下几种：

```bash
# 按机器持久关闭
clickhousectl telemetry disable

# 查看当前状态
clickhousectl telemetry status

# 按环境/ shell 关闭（https://consoledonottrack.com）
export DO_NOT_TRACK=1
```

想在不发送的前提下看清到底会发什么，设置 `CHCTL_TELEMETRY_DEBUG=1`。你还可以用 `cargo build --no-default-features` 把遥测整个编译掉。完整细节见[遥测文档](https://clickhouse.com/docs/interfaces/cli#telemetry)。

## 一条命令跑起服务

在全新安装的环境里，你现在可以既不设默认版本、也不指定版本就启动服务，它会自动安装 ClickHouse 的最新 master build。

```bash
clickhousectl local server start
```

`clickhousectl` 现在还会记录已安装 master build 的 etag。如果这个 build 没有变化，后续安装会复用已装的二进制：

```bash
clickhousectl local install latest
# 第一次运行：下载 master
clickhousectl local install latest
# latest is up to date (master build unchanged); using 26.7.1.1
```

## 更好的更新可见性

`clickhousectl` 会在你执行命令时检查是否有可用更新，把结果缓存起来，24 小时内不再重复检查。「有可用更新」的提示现在在后续命令中更常出现，以鼓励更频繁地升级。运行 `clickhousectl update` 会更新二进制并清除缓存。

## 总结

- 水平自动扩缩容与垂直模式是互斥的两种策略，选型取决于负载是「需要更多内存」还是「需要更多并行副本」；参数冲突在本地就被拦下，不会浪费一次 API 调用。
- `schema-discover` 解决的是「建 pipe 前不知道列类型」这个具体痛点，但它要求 API Key —— 只用 OAuth 只读登录的工作流拿不到这个能力。
- 摄入控制的两个新开关语义要分清：`--skip-initial-load` 是从「现在」开始只吃新对象，`--start-after` 是从某个已知 key 之后继续，前者依赖 `--queue-url`，两者不能同时用。
- `local server stop` 幂等、`local remove` 保护运行中版本，这两处改动直接影响脚本的幂等性与退出码判断（新增 `already_stopped` 字段就是为此）。
- 遥测的默认姿态是「首次运行只通知不发送」，但通知之后默认是开启的；介意的话应在首次运行时就执行 `telemetry disable` 或设置 `DO_NOT_TRACK=1`。
- OAuth token 迁到了全局路径且仍只读，意味着跨项目复用登录态是安全的；需要写权限时依旧要落到项目内的 API Key。
