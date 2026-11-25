# Command Line Options

Envoy 的行为由两部分共同驱动：**配置文件**（bootstrap config）和**命令行参数**（command line flags）。命令行参数用于控制启动行为、热重启机制、线程并发、日志格式、服务标识等核心运行时参数。理解这些选项对于在生产环境中正确部署和操作 Envoy 至关重要。本文档覆盖 Envoy v1.40.0-dev 的全部 CLI 选项。

## 配置加载（Configuration）

### `-c <path>` / `--config-path <path>`

指定 JSON/YAML/proto3 bootstrap 配置文件的路径。支持的文件扩展名为 `.json`、`.yaml`、`.pb`（binary proto）、`.pb_text`（text proto）。

如果未提供 `--config-yaml`，则此参数为必填项。

### `--config-yaml <yaml string>`

以内联方式传入 YAML 或 JSON 格式的 bootstrap 配置字符串。当与 `--config-path` 同时使用时，此处的值会**覆盖并合并**到文件配置中，优先级更高。

```bash
./envoy -c bootstrap.yaml --config-yaml "node: {id: 'node1'}"
```

这种设计使得在 Kubernetes 等容器化环境中，可以将公共配置存储在 ConfigMap 文件中，再通过环境变量或启动脚本注入差异化的节点信息，无需为每个实例维护独立的配置文件。

### `--mode <string>`

控制 Envoy 的运行模式：

- `serve`（默认）：验证配置后开始处理流量
- `validate`：仅验证配置文件语法和语义，成功退出码为 `0`，失败为 `1`，**不会产生任何网络流量**

`validate` 模式非常适合用于 CI/CD 流水线中对配置变更进行静态验证，防止错误配置上线。

## 管理接口与地址（Admin & Addressing）

### `--admin-address-path <path>`

指定一个文件路径，Envoy 启动后会将 admin 接口的实际地址和端口写入该文件。这对于使用动态端口（端口 `0`）时，其他工具探测实际监听地址非常有用。

### `--local-address-ip-version <string>`

指定服务器本地 IP 所使用的 IP 版本，可选值为 `v4` 或 `v6`，默认为 `v4`。

此设置影响追加到 `X-Forwarded-For` 头部的 IP 地址格式。在双栈（dual-stack）网络环境中，需要根据实际部署需求明确设置。

## 热重启（Hot Restart）

热重启是 Envoy 的核心运维特性，允许在不中断现有连接的情况下升级 Envoy 二进制或更新配置。实现原理是通过共享内存（shared memory）在父子进程之间传递监听套接字（listener sockets）和统计数据。

### `--base-id <integer>`

为共享内存区域分配指定的基础 ID。同一台机器上运行多个 Envoy 实例时，每个实例必须使用不同的 `base-id`，否则会产生共享内存冲突。

### `--use-dynamic-base-id`

自动选择一个未被占用的 base ID，替代手动指定的 `--base-id`。

> **注意**：当 `--restart-epoch` 非零时，不能使用此选项，因为子进程需要与父进程使用相同的 base ID 才能共享内存。

### `--base-id-path <path>`

将选定的 base ID 写入指定文件。配合 `--use-dynamic-base-id` 使用，可让外部脚本或监控系统获知实际使用的 base ID。

### `--restart-epoch <integer>`

热重启的代数计数器，默认为 `0`（首次启动）。每次热重启时递增。Envoy 根据此值判断是**创建**还是**打开**共享内存区域：
- epoch `0`：创建新的共享内存区域
- epoch > 0：打开父进程已创建的共享内存区域

### `--skip-hot-restart-on-no-parent`

当设置了 `--restart-epoch` 但父进程在子进程初始化前已退出时，允许回退到正常启动流程，而不是报错退出。这在父进程意外崩溃后自动恢复的场景中非常有用。

### `--skip-hot-restart-parent-stats`

在热重启期间跳过从父进程复制统计数据的步骤。可避免主线程过载或内存峰值。如果未使用热重启，此选项无效。

### `--socket-path <path>`

热重启域套接字（Unix Domain Socket）的文件路径。默认值为 `@envoy_domain_socket`（`@` 前缀表示 Linux 抽象命名空间）。

Envoy 会在路径后追加 `_{role}_{id}` 后缀。**所有参与热重启的 Envoy 实例必须使用相同的 socket-path 值。**

### `--socket-mode <string>`

热重启套接字文件的八进制权限，如 `644`。默认为 `600`（仅 owner 可读写）。

> **注意**：当 `--socket-path` 以 `@` 开头（抽象命名空间）或未设置时，不能使用此选项，因为抽象命名空间的套接字不存在文件系统权限。

### `--hot-restart-version`

打印一个不透明的热重启兼容性版本字符串，可与 admin 接口的 `/hot_restart_version` 端点返回值进行比对，以确认两个 Envoy 实例是否可以进行热重启切换。

### `--disable-hot-restart`

在默认启用热重启的构建版本中，显式禁用热重启功能。

### `--drain-time-s <integer>`

热重启或 LDS（Listener Discovery Service）监听器变更时，Envoy 优雅排空（drain）连接的秒数。默认值为 `600` 秒（10 分钟）。

通常应设置为小于 `--parent-shutdown-time-s` 的值，确保排空完成后父进程才关闭。

### `--drain-strategy <string>`

控制热重启排空阶段的行为：

- `gradual`（默认）：在整个排空窗口期间，被排空的请求比例从 0% 逐渐上升到 100%
- `immediate`：立即建议所有请求进行排空

`gradual` 模式对客户端更友好，减少因连接突然断开导致的错误；`immediate` 适合需要快速切换的场景。

### `--parent-shutdown-time-s <integer>`

热重启期间，Envoy 等待父进程关闭的秒数。默认值为 `900` 秒（15 分钟）。

## 线程与性能（Threading & Performance）

### `--concurrency <integer>`

设置工作线程（worker threads）的数量，直接影响 Envoy 的并发处理能力。

**默认行为**（Linux）：取以下三者的最小值：
1. 硬件逻辑 CPU 数
2. cpuset 大小（`/sys/fs/cgroup` 中的 CPU affinity 设置）
3. cgroup CPU 限制（对应 Kubernetes `resources.limits.cpu` 或 Docker `--cpus`）

这一设计确保 Envoy 不会超额使用被容器运行时限制的 CPU 资源。

**禁用 cgroup 检测**：设置环境变量 `ENVOY_CGROUP_CPU_DETECTION=false`。

> **注意**：即使设置为 `0`，Envoy 仍会运行一个工作线程。

### `--cpuset-threads`

保留此参数仅为向后兼容。由于 cpuset 大小已经被纳入默认并发计算中，此参数不再有额外效果。

## 日志（Logging）

### `-l <string>` / `--log-level <string>`

设置全局日志级别。此选项主要面向开发者调试使用。有效级别包括（从低到高）：`trace`、`debug`、`info`、`warn`、`error`、`critical`、`off`。

### `--component-log-level <string>`

以逗号分隔的列表形式，为特定组件设置独立的日志级别：

```
--component-log-level upstream:debug,connection:trace
```

> **注意**：与 `--enable-fine-grain-logging` 不兼容，二者不能同时使用。

### `--log-path <path>`

指定日志输出文件路径。默认输出到 stderr。收到 `SIGUSR1` 信号时，日志文件会被**重新打开**（re-open），支持日志文件滚动（log rotation）。

### `--log-format <format string>`

自定义日志行的元数据布局格式。默认格式为：

```
[%Y-%m-%d %T.%e][%t][%l][%n] [%g:%#] %v
```

完整的格式标志说明：

| 标志 | 含义 | 示例输出 |
|------|------|---------|
| `%v` | 日志消息正文 | `some user text` |
| `%_` | 消息（转义换行符） | `some user text\nbelow` |
| `%j` | 消息（JSON 转义字符串） | RFC 7159 格式 |
| `%N` | Envoy 版本字符串 | `c93f9f.../1.38.0/Clean/RELEASE/BoringSSL` |
| `%t` | 线程 ID | `1232` |
| `%P` | 进程 ID | `3456` |
| `%n` | Logger 名称 | `filter` |
| `%l` | 日志级别（全称） | `debug`、`info` |
| `%L` | 日志级别（缩写） | `D`、`I` |
| `%Y` | 四位年份 | `2018` |
| `%m` | 月份 01-12 | `03` |
| `%d` | 日期 01-31 | `27` |
| `%H` | 小时（24 小时制）00-23 | `15` |
| `%M` | 分钟 00-59 | `25` |
| `%S` | 秒 00-59 | `06` |
| `%e` | 毫秒 000-999 | `008` |
| `%f` | 微秒 000000-999999 | `008789` |
| `%F` | 纳秒 000000000-999999999 | `008789123` |
| `%T` / `%X` | ISO 8601 时间 HH:MM:SS | `13:25:06` |
| `%z` | UTC 偏移 | `-07:00` |
| `%@` | 源文件路径和行号 | `my_file.cc:123` |
| `%s` | 源文件名（basename） | `my_file.cc` |
| `%g` | 源文件完整相对路径 | `/some/dir/my_file.cc` |
| `%#` | 源代码行号 | `123` |
| `%!` | 源函数名 | `myFunc` |
| `%%` | 字面量 `%` | `%` |

### `--log-format-escaped`

对应用日志内容进行 C 风格转义序列处理，防止单条日志条目因换行符跨越多行。每行末尾的换行符不会被转义。在日志聚合系统（如 ELK、Loki）中，单行格式更易于解析。

### `--log-stacktrace-single-entry`

将完整的堆栈跟踪（stack trace）作为单个日志条目输出，各帧（frames）之间用换行符分隔但保持在同一条记录中。专为 JSON 格式日志聚合系统设计，避免堆栈信息被拆分成多条独立日志。

### `--enable-fine-grain-logging`

启用细粒度日志控制，支持通过 admin 接口在**运行时**动态调整每个文件的日志级别，无需重启 Envoy。

> **注意**：与 `--component-log-level` 不兼容。

### `--skip-deprecated-logs`

抑制 Protobuf 验证期间的已弃用字段警告日志。在生产环境中，如果已知并接受使用了某些已弃用的字段，可以用此选项减少日志噪音。默认行为是记录这些警告。

## 服务标识（Service Identity）

这三个参数用于标识 Envoy 实例在集群中的身份，多项功能依赖这些信息：

### `--service-cluster <string>`

本地服务集群名称，覆盖 bootstrap 配置中的 `node.cluster` 字段。

以下功能依赖此设置：statsd 统计、健康检查集群验证、运行时覆盖目录、User-Agent 头部追加、HTTP 限流、CDS（Cluster Discovery Service）、HTTP 链路追踪。

### `--service-node <string>`

本地服务节点名称，覆盖 bootstrap 配置中的 `node.id` 字段。

以下功能依赖此设置：statsd 统计、CDS、HTTP 链路追踪。

### `--service-zone <string>`

本地服务所在区域（Zone），例如 AWS 可用区（Availability Zone）或 GCP Zone。覆盖 `node.locality.zone`。

当 discovery service 路由逻辑需要利用 zone 数据（如优先路由到同区域实例）时必须设置。

## 文件 I/O（File I/O）

### `--file-flush-interval-msec <integer>`

文件缓冲区的刷新间隔，单位毫秒。默认值为 `10000`（10 秒）。缓冲区满时也会立即刷新，以先发生者为准。

### `--file-flush-min-size-kb <integer>`

触发刷新的最小缓冲区大小，单位 KB。默认值为 `64` KB。同样遵循"达到大小或到达间隔，先满足者触发"的逻辑。

合理调整这两个参数可以在 I/O 性能与日志实时性之间取得平衡。

## Protobuf 与配置验证（Protobuf / Configuration Validation）

### `--allow-unknown-static-fields`（原 `--allow-unknown-fields`）

禁用对静态配置中未知 Protobuf 字段的验证。未知字段会在首次使用时记录警告，并计入 `server.static_unknown_fields` 统计指标。

`--allow-unknown-fields` 是已弃用的别名，功能相同。

### `--reject-unknown-dynamic-fields`

对动态（xDS）配置启用严格的未知字段验证。默认为 `false`，允许较旧版本的 Envoy 接受来自较新 xDS 服务器的配置（向前兼容）。未知字段会被记录日志并计入 `server.dynamic_unknown_fields`。

### `--ignore-unknown-dynamic-fields`

完全忽略动态配置中的未知字段，不记录警告，也不计入统计。同时会禁用已弃用字段和 work-in-progress 字段的警告与计数。

> **警告**：强烈建议至少在 canary/staging 环境中保留默认行为（不设置此选项），以便及时发现配置兼容性问题。在生产环境全量使用此选项可能导致潜在问题被静默忽略。

## 扩展管理（Extensions）

### `--disable-extensions <extension list>`

以逗号分隔的扩展名称列表，指定要禁用的扩展。被禁用的扩展无法被静态或动态配置使用，但**仍然链接在二进制文件中**（不影响二进制大小）。

扩展名称格式为 `category/name`，例如：

```
--disable-extensions envoy.grpc_credentials/envoy.grpc_credentials.file_based_metadata
```

此功能可用于安全加固，在特定部署环境中禁用不需要的扩展，减少攻击面。

## 诊断与其他（Diagnostics & Misc）

### `--version`

打印 Envoy 的版本和构建信息，格式为：

```
{git_commit}/{release}/{source_status}/{build_mode}/{tls_library}
```

各字段含义：
- `git_commit`：源码的 Git commit hash
- `release`：版本号（如 `1.9.0` 或 `1.9.0-dev`）
- `source_status`：`Clean`（未修改）或 `Modified`（有本地修改）
- `build_mode`：`RELEASE`（生产构建）或 `DEBUG`（调试构建）
- `tls_library`：`BoringSSL`、`BoringSSL-FIPS` 或 `OpenSSL`

### `--enable-mutex-tracing`

启用互斥锁（mutex）竞争统计（`MutexStats`）收集，并开放 `/contention` admin 端点。默认禁用，因为有轻微的性能开销。

在排查高并发下的性能问题时，可临时启用此选项识别锁竞争热点。

### `--enable-core-dump`

仅 Linux 平台有效（其他平台为 no-op）。通过 `prctl(PR_SET_DUMPABLE)` 启用 core dump 生成。

在容器化环境中，提升后的 capabilities 通常会禁止 core dump，此选项可覆盖该默认行为，便于调试崩溃问题。

### `--stats-tag`

为所有 Envoy 统计指标附加一个通用标签（tag）。格式为 `tag:value`，可重复使用以添加多个标签：

```bash
./envoy -c config.yaml --stats-tag region:us-west-2 --stats-tag env:production
```

- 标签名（tag name）只允许字母数字字符
- 标签值（tag value）允许除 `.` 之外的所有字符
- 不允许重复的标签名

此功能对于多租户或多环境部署中区分指标来源非常实用。

## 重要注意事项与最佳实践

1. **热重启生产实践**：`--drain-time-s` 应根据业务长连接的最大生命周期来设置，确保所有连接在父进程关闭前有机会正常完成。

2. **并发配置**：在 Kubernetes 中，始终设置 `resources.limits.cpu`，Envoy 会自动感知并限制工作线程数量，防止 CPU 节流（throttling）导致的延迟尖刺。

3. **配置验证流水线**：在 CI/CD 中使用 `--mode validate` 对配置文件进行预验证，可在部署前捕获大多数配置错误。

4. **动态字段兼容性**：升级 xDS 控制平面时，不要在生产环境全量设置 `--ignore-unknown-dynamic-fields`，应先在 canary 环境验证新字段的兼容性。

5. **日志格式设计**：在 JSON 日志聚合环境中，建议使用 `--log-format-escaped` 和 `--log-stacktrace-single-entry` 组合，确保每条日志都是完整的单行记录。

6. **服务标识**：在生产部署中，`--service-cluster` 和 `--service-node` 应通过部署脚本动态注入，而非硬编码在配置文件中，以保证每个实例的唯一性。

## 相关主题

- [Admin Interface](https://www.envoyproxy.io/docs/envoy/latest/operations/admin) — admin HTTP 接口的完整 API 文档
- [Hot Restart](https://www.envoyproxy.io/docs/envoy/latest/operations/hot_restarter) — 热重启脚本和工作原理详解
- [Statistics](https://www.envoyproxy.io/docs/envoy/latest/operations/stats_overview) — 统计指标系统概览
- [Bootstrap Configuration](https://www.envoyproxy.io/docs/envoy/latest/configuration/overview/bootstrap) — Bootstrap 配置文件结构
- [Logging](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/logging) — 日志架构概述
- [Runtime](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/runtime) — 运行时配置覆盖（Runtime Override）
- [xDS API](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration) — 动态配置（xDS）体系介绍
