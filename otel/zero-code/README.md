# 零代码插桩（Zero-code Instrumentation）

> 原文: https://opentelemetry.io/docs/zero-code/

## 概述

零代码插桩让运维团队无需修改应用源代码，即可为应用添加可观测性。它通过向应用注入 OpenTelemetry API 和 SDK 来工作，注入机制因语言而异——字节码操作、猴子补丁（monkey patching）或 eBPF 均有使用。

**核心特点：**

- 自动对应用所使用的库进行插桩（HTTP 请求/响应、数据库调用、消息队列等）
- 不修改应用本身的业务代码
- 最简配置：只需一个服务名即可开始
- 自定义业务逻辑的插桩仍需手动使用 SDK

**支持语言：** .NET、Go、Java、JavaScript、PHP、Python

---

## 工作原理

零代码插桩与代码级插桩的本质区别在于"自动"与"手动"。零代码方式是需要快速获得服务可见性的运维团队的首选路径。可配置选项包括：

- 数据源设置
- 导出器（Exporter）配置
- 传播器（Propagator）配置
- 资源（Resource）配置

配置通过环境变量或特定于语言的机制（系统属性、初始化方法参数）完成。

---

## Kubernetes 支持

OpenTelemetry Operator for Kubernetes 可以将零代码插桩**注入**到 .NET、Java、Node.js、Python 或 Go 应用中，无需修改部署清单中的应用代码。

详见：[通过 Operator 注入零代码插桩](https://opentelemetry.io/docs/platforms/kubernetes/operator/automatic/)

---

## Go 零代码插桩

> 原文: https://opentelemetry.io/docs/zero-code/go/

**状态：** 持续演进中（work in progress）

**代码仓库：** [opentelemetry-go-instrumentation](https://github.com/open-telemetry/opentelemetry-go-instrumentation)

Go 零代码插桩提供两种子方案：

### 1. 编译时插桩（Compile-time Instrumentation）

> 原文: https://opentelemetry.io/docs/zero-code/go/compile-time/

**状态：** 稳定，自 v1.0.0 起可用于生产

编译时插桩工具 `otelc` 在构建阶段自动将遥测注入 Go 应用，最终生成一个内置插桩的二进制文件——无需运行时 Agent。

**工作原理：**

1. 通过 Go 的 `-toolexec` 机制拦截包的编译过程
2. 将包/函数与插桩规则进行匹配
3. 注入与 OpenTelemetry 插桩代码链接的钩子点

此方法也覆盖你不拥有的第三方依赖，因为插桩发生在编译阶段。

**适用场景：**

- 可修改构建管道但不能修改源码
- 需要对第三方库内部进行插桩
- 不适合在应用旁运行特权 Agent

**代码仓库：** [opentelemetry-go-compile-instrumentation](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation)

---

### 2. Auto SDK（自动 SDK）

> 原文: https://opentelemetry.io/docs/zero-code/go/autosdk/

Auto SDK 是一个定制化的 OpenTelemetry Go SDK，用于将手动编写的 Span 与零代码 eBPF 插桩的 Span 桥接，从而共享 Trace 上下文。

**可用性：** 自 `go.opentelemetry.io/otel` v1.36.0 起作为间接依赖自动引入。

验证方式：

```
# 检查 go.mod 中是否存在
go.opentelemetry.io/auto/sdk
```

**基本用法（无需特殊初始化）：**

```go
tracer := otel.Tracer("example-server")
_, span := tracer.Start(r.Context(), "manual-span")
defer span.End()
span.AddEvent("Request handled")
```

Auto SDK 会自动注册其 `TracerProvider`，无需手动初始化。

**高级用法：**

```go
import autosdk "go.opentelemetry.io/auto/sdk"

tp := autosdk.TracerProvider()
otel.SetTracerProvider(tp)
```

**重要警告：** 在 eBPF 插桩应用中，手动调用 `otel.SetTracerProvider(...)` 设置自定义 Provider 会与 Auto SDK 冲突，导致手动 Span 无法与 eBPF Span 正确关联。必须使用 Auto SDK 自己的 Provider。

**工作原理：**

- eBPF 程序扫描二进制文件中的 `go.opentelemetry.io/auto/sdk` 依赖
- 若找到，则激活 Auto SDK 的 `TracerProvider`
- Auto SDK 本身经过 eBPF 插桩，其函数符号像 `net/http` 等受支持包一样被 hook
- 这样手动 Span 和自动 Span 的上下文传播得以统一

**适用场景：** 当 Go eBPF 支持的包列表未覆盖所有代码路径，需要自定义 Span 与同一 Trace 关联时。

---

## PHP 零代码插桩

> 原文: https://opentelemetry.io/docs/zero-code/php/

### 前置条件

- PHP 8.0+
- OpenTelemetry PHP 扩展
- Composer 自动加载
- OpenTelemetry SDK
- 一个或多个插桩库
- 正确的配置

### 安装扩展

扩展可通过 **pecl**、**pickle**、**PIE** 或 **php-extension-installer**（Docker）安装。Linux 平台也可通过 RPM（Remi 仓库）或 APK（Alpine，目前在 testing 分支）安装。

**注意：** 扩展本身不生成 Trace——必须与 SDK 配合使用。

**PECL 安装步骤：**

```shell
# 1. 安装构建依赖（apt 或 brew）
apt install gcc make autoconf  # Debian/Ubuntu
# 或 brew install gcc make autoconf  # macOS

# 2. 安装扩展（选择其一）
pecl install opentelemetry
# 或
php pickle.phar install opentelemetry
# 或（Docker）
install-php-extensions opentelemetry

# 3. 在 php.ini 中添加
echo "extension=opentelemetry.so" >> /path/to/php.ini

# 4. 验证
php -m | grep opentelemetry
```

### 安装 SDK 和插桩库

通过 Composer 安装。以 Slim + PSR-18 应用为例：

```shell
composer require \
    open-telemetry/sdk \
    open-telemetry/exporter-otlp \
    open-telemetry/opentelemetry-auto-slim \
    open-telemetry/opentelemetry-auto-psr18
```

完整的可用库列表可在 Packagist 上通过 `instrumentation` 标签筛选。

### 配置

支持通过环境变量或 `php.ini` 配置：

| 变量 | 示例值 |
|---|---|
| `OTEL_PHP_AUTOLOAD_ENABLED` | `true` |
| `OTEL_SERVICE_NAME` | `your-service-name` |
| `OTEL_TRACES_EXPORTER` | `otlp` |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `http/protobuf` |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://collector:4318` |
| `OTEL_PROPAGATORS` | `baggage,tracecontext` |

这些变量也可以直接写入 `php.ini` 配置文件。

### 预期 Trace 输出（Slim + PSR-18 示例）

- 一个 HTTP 事务的根 Span
- 每个执行 Action 的 Span
- 每个 PSR-18 客户端发出的出站 HTTP 调用的 Span（自动附加分布式追踪头）

### 自定义插桩原理

扩展允许对任意类方法注册 `pre` 和 `post` 观察者函数：

- `pre` 钩子启动 Span 并附加到上下文
- `post` 钩子结束 Span 并处理异常（不影响异常传播）

核心 API：

```php
// 创建具名插桩实例
$instrumentation = new CachedInstrumentation('my-instrumentation');

// 注册钩子
OpenTelemetry\Instrumentation\hook(
    MyClass::class,
    'myMethod',
    pre: function (MyClass $obj, array $params, string $class, string $function) {
        // 启动 Span
    },
    post: function (MyClass $obj, array $params, mixed $returnValue, ?Throwable $exception) {
        // 结束 Span
    }
);

// 上下文管理
Context::storage();

// 在 post 钩子中获取活跃 Span
Span::fromContext($scope->context());
```

---

## Python 零代码插桩

> 原文: https://opentelemetry.io/docs/zero-code/python/

Python Agent 通过猴子补丁（monkey patching）在运行时修改库函数，在不修改代码的情况下捕获遥测数据。

### 安装

```shell
# 安装核心包
pip install opentelemetry-distro opentelemetry-exporter-otlp

# 扫描已安装包并自动安装匹配的插桩库
opentelemetry-bootstrap -a install
```

`opentelemetry-distro` 包含 API、SDK 和工具。Bootstrap 命令会扫描已安装的包（例如 Flask → `opentelemetry-instrumentation-flask`）并自动安装对应的插桩库。

**注意：** 使用 `uv` 的用户在执行 bootstrap 步骤时可能遇到问题，请参阅故障排除指南。

### 运行

**方式一：CLI 参数**

```shell
opentelemetry-instrument \
    --traces_exporter console,otlp \
    --metrics_exporter console \
    --service_name your-service-name \
    --exporter_otlp_endpoint 0.0.0.0:4317 \
    python myapp.py
```

**方式二：环境变量**

```shell
OTEL_SERVICE_NAME=your-service-name \
OTEL_TRACES_EXPORTER=console,otlp \
OTEL_METRICS_EXPORTER=console \
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=0.0.0.0:4317 \
opentelemetry-instrument python myapp.py
```

### 配置方式映射规则

CLI 参数与环境变量的对应规则：将参数名转为大写并加前缀 `OTEL_`。
例如：`--exporter_otlp_endpoint` → `OTEL_EXPORTER_OTLP_ENDPOINT`

### 核心 CLI 参数

| 参数 | 作用 |
|---|---|
| `--traces_exporter` | 逗号分隔的导出器列表（如 `console`、`otlp`）|
| `--metrics_exporter` | 指标目标；用 `none` 跳过 |
| `--service_name` | 发送到可观测性后端的服务名 |
| `--exporter_otlp_endpoint` | Collector 地址（gRPC 默认 `0.0.0.0:4317`，HTTP 默认 `0.0.0.0:4318`）|
| `--exporter_otlp_headers` | 部分后端要求的认证头 |

使用 HTTP 替代 gRPC：加上 `--exporter_otlp_protocol http/protobuf`

### Python 专用环境变量

**URL 排除**

| 变量 | 作用 |
|---|---|
| `OTEL_PYTHON_EXCLUDED_URLS` | 全局正则排除列表 |
| `OTEL_PYTHON_<LIBRARY>_EXCLUDED_URLS` | 按库排除（Django、Flask、Requests 等）|

**请求属性追踪**

| 变量 | 作用 |
|---|---|
| `OTEL_PYTHON_DJANGO_TRACED_REQUEST_ATTRS` | 追踪 Django 请求属性 |
| `OTEL_PYTHON_FALCON_TRACED_REQUEST_ATTRS` | 追踪 Falcon 请求属性 |
| `OTEL_PYTHON_TORNADO_TRACED_REQUEST_ATTRS` | 追踪 Tornado 请求属性 |

**日志配置**

| 变量 | 作用 |
|---|---|
| `OTEL_PYTHON_LOG_CORRELATION` | 将 Trace 上下文注入日志 |
| `OTEL_PYTHON_LOG_FORMAT` | 自定义日志格式字符串 |
| `OTEL_PYTHON_LOG_LEVEL` | 日志级别：`info`、`error`、`debug`、`warning` |
| `OTEL_PYTHON_LOG_AUTO_INSTRUMENTATION` | 自动配置日志处理器（默认：`true`）|
| `OTEL_PYTHON_LOG_CODE_ATTRIBUTES` | 在日志中添加文件/函数/行号属性 |

**其他配置**

| 变量 | 作用 |
|---|---|
| `OTEL_PYTHON_DJANGO_INSTRUMENT=false` | 禁用 Django 自动插桩 |
| `OTEL_PYTHON_ELASTICSEARCH_NAME_PREFIX` | 覆盖默认的 Elasticsearch 操作名前缀 |
| `OTEL_PYTHON_GRPC_EXCLUDED_SERVICES` | 逗号分隔的要跳过的 gRPC 服务 |
| `OTEL_PYTHON_ID_GENERATOR` | ID 生成器（如 `xray` 用于 AWS X-Ray 兼容 ID）|
| `OTEL_PYTHON_INSTRUMENTATION_SANITIZE_REDIS=true` | 清洗 Redis 查询数据 |
| `OTEL_PYTHON_AUTO_INSTRUMENTATION_EXPERIMENTAL_GEVENT_PATCH` | gevent 猴子补丁（值：`patch_all`）|

### 禁用特定插桩包

使用 `OTEL_PYTHON_DISABLED_INSTRUMENTATIONS`，值为逗号分隔的入口点名称列表。例如禁用 Redis、Kafka 和 gRPC 客户端：

```shell
OTEL_PYTHON_DISABLED_INSTRUMENTATIONS=redis,kafka,grpc_client
```

入口点名称定义在各包 `pyproject.toml` 的 `opentelemetry_instrumentor` 下。

---

自动插桩可让你无需修改源代码，就能从 .NET 应用和服务发送链路追踪（Traces）和指标（Metrics）到可观测性后端。

### 兼容性

| 项目 | 要求 |
|---|---|
| .NET Framework 最低版本 | 4.6.2 |
| 支持架构 | x86、AMD64、ARM64（ARM64 为实验性，不支持 CentOS）|
| 测试操作系统 | Alpine、Debian、CentOS Stream9、macOS Sonoma、Windows Server 2022/2025、Ubuntu 22.04（x64 和 ARM64）|

### 安装

**Linux / macOS：**

```shell
# 下载并运行安装脚本
curl -sSfL https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/releases/latest/download/otel-dotnet-auto-install.sh -O
sh ./otel-dotnet-auto-install.sh

# 赋予执行权限并 source 插桩脚本
chmod +x $HOME/.otel-dotnet-auto/instrument.sh
. $HOME/.otel-dotnet-auto/instrument.sh

# 运行应用
OTEL_SERVICE_NAME=myapp ./MyNetApp
```

macOS 额外需要安装 `coreutils`：`brew install coreutils`

离线安装可使用 `LOCAL_PATH` 或 `DOWNLOAD_DIR` 变量。

**Windows（仅 PowerShell 5.1 Desktop，不支持 Core v6+）：**

```powershell
$module_url = "https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/releases/latest/download/OpenTelemetry.DotNet.Auto.psm1"
$download_path = Join-Path $env:TEMP "OpenTelemetry.DotNet.Auto.psm1"
Invoke-WebRequest -Uri $module_url -OutFile $download_path -UseBasicParsing
Import-Module $download_path
Install-OpenTelemetryCore
Register-OpenTelemetryForCurrentSession -OTelServiceName "MyServiceDisplayName"
.\MyNetApp.exe
```

### Windows 服务插桩

```powershell
Register-OpenTelemetryForWindowsService -WindowsServiceName "YourServiceName" -OTelServiceName "YourOTelServiceName"
```

注意：此命令会触发服务重启。配置变更后同样需要手动重启。Windows 服务的环境变量存储在注册表路径 `HKLM\SYSTEM\CurrentControlSet\Services\$svcName` 下，名为 `Environment` 的 `REG_MULTI_SZ` 值中。

### IIS / ASP.NET 插桩

```powershell
Register-OpenTelemetryForIIS
```

此命令会触发 IIS 重启。对于 .NET Framework 应用，`OTEL_SERVICE_NAME` 等配置可在 `Web.config` 的 `appSettings` 中设置。若未设置服务名，系统会自动生成（例如 `"SiteName\VirtualDirectoryPath"`）。配置变更后执行 `iisreset.exe`。

### 核心环境变量

| 变量 | 作用 |
|---|---|
| `OTEL_SERVICE_NAME` | 设置服务名称 |
| `OTEL_RESOURCE_ATTRIBUTES` | 添加资源属性（如环境、版本） |
| `OTEL_TRACES_EXPORTER` | 链路追踪导出目标（加 `console` 可输出到标准输出）|
| `OTEL_METRICS_EXPORTER` | 指标导出目标 |
| `OTEL_LOGS_EXPORTER` | 日志导出目标 |

### 日志与链路关联

SDK 在活跃 Trace 内自动将 `TraceId`、`SpanId` 和 `TraceState` 写入日志记录。目前仅适用于使用 `Microsoft.Extensions.Logging` 的应用。

### 其他部署方式

- **NuGet 包** — 适用于自包含（self-contained）应用
- **Docker / Kubernetes** — 参考 GitHub 上的示例；同样支持 OpenTelemetry Operator for Kubernetes

### 排查问题

在导出器环境变量中加入 `console`，可在排查管道问题前先将遥测数据直接输出到标准输出。

### 卸载

- **Linux / macOS：** 无需显式卸载——更改仅影响当前 Shell 会话
- **Windows：** 依次执行 `Unregister-OpenTelemetryForIIS`、`Unregister-OpenTelemetryForWindowsService`，最后 `Uninstall-OpenTelemetryCore`

---

## Java 零代码插桩

> 原文: https://opentelemetry.io/docs/zero-code/java/

Java 零代码插桩提供三种主要方式：

| 方式 | 适用场景 |
|---|---|
| Java Agent JAR | 通用推荐方案，功能最全 |
| Spring Boot Starter | Spring Boot Native 镜像或需要 Spring 配置文件管理 OTel |
| Quarkus OpenTelemetry 扩展 | Quarkus 框架应用 |

---

### Java Agent

> 原文: https://opentelemetry.io/docs/zero-code/java/agent/

Java Agent 是一个附加到任意 Java 8+ 应用的 JAR，通过字节码注入自动捕获遥测数据，无需修改源代码。它针对服务"边缘"进行插桩：入站请求、出站 HTTP、数据库调用等。

#### 快速开始

从 [opentelemetry-java-instrumentation Releases](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases) 下载 `opentelemetry-javaagent.jar`，该 JAR 已内置 Agent 和所有插桩库。

**方式一：命令行参数**

```shell
java -javaagent:path/to/opentelemetry-javaagent.jar \
     -Dotel.service.name=your-service-name \
     -jar myapp.jar
```

**方式二：环境变量**

```shell
export JAVA_TOOL_OPTIONS="-javaagent:path/to/opentelemetry-javaagent.jar"
export OTEL_SERVICE_NAME="your-service-name"
java -jar myapp.jar
```

#### 配置方式

三种配置 Agent 的方式（优先级相同，按需选择）：

1. `-D` 系统属性，例如 `-Dotel.traces.exporter=zipkin`
2. 环境变量，例如 `OTEL_TRACES_EXPORTER=zipkin`
3. Java properties 文件，通过 `-Dotel.javaagent.configuration-file=path/to/file.properties` 或 `OTEL_JAVAAGENT_CONFIGURATION_FILE` 指定

也可使用声明式 YAML 配置，适合同时管理大量选项的场景。

#### 关键配置项

| 系统属性 | 环境变量 | 作用 |
|---|---|---|
| `otel.service.name` | `OTEL_SERVICE_NAME` | 设置服务名 |
| `otel.traces.exporter` | `OTEL_TRACES_EXPORTER` | 选择链路追踪导出器 |
| `otel.javaagent.configuration-file` | `OTEL_JAVAAGENT_CONFIGURATION_FILE` | 指定 properties 配置文件路径 |
| `otel.javaagent.debug` | `OTEL_JAVAAGENT_DEBUG` | 启用详细调试日志 |

#### 排查问题

```shell
OTEL_JAVAAGENT_DEBUG=true java -javaagent:path/to/opentelemetry-javaagent.jar -jar myapp.jar
```

#### 文档子章节

| 章节 | 内容 |
|---|---|
| Getting Started | 初始配置 |
| Configuration | Agent 配置选项 |
| Declarative Configuration | 基于配置文件的设置 |
| Supported Libraries | 自动插桩覆盖范围 |
| Suppressing Instrumentation | 禁用特定库 |
| Annotations | 注解方式插桩 |
| Extending with the API | 添加自定义 Span / 指标 |
| Application Server Configuration | 应用服务器 Agent 路径配置 |
| Extensions | 不修改发行版添加能力 |
| Performance | 性能开销参考数据 |

---

### Spring Boot Starter

> 原文: https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/

**推荐使用场景（相比 Java Agent）：**

- 构建 **Spring Boot Native Image** 应用（Java Agent 不支持 Native Image）
- Java Agent 启动开销过高
- 已运行其他 Java 监控 Agent（存在兼容冲突）
- 希望通过 **`application.properties` / `application.yml`** 管理 OTel 配置
- 偏好在 `application.yaml` 内使用声明式 YAML 进行结构化配置

#### 文档子章节

| 章节 | 内容 |
|---|---|
| Getting Started | 初始配置 |
| Extending with the API | 在自动插桩基础上添加自定义 Span 和指标 |
| Declarative Configuration | 基于 YAML 的结构化配置 |
| SDK Configuration | 配置 OTel SDK |
| Programmatic Configuration | 代码方式配置 |
| Out-of-the-box Instrumentation | 自动覆盖范围 |
| Annotations | Span / 指标注解 |
| Additional Instrumentation | 额外库和集成 |
| Other Spring Autoconfiguration | Spring 特定自动配置选项 |

---

### Quarkus OpenTelemetry 扩展

> 原文: https://opentelemetry.io/docs/zero-code/java/quarkus/

专为 Quarkus 框架设计的原生 OpenTelemetry 扩展。详细配置和文档见 [官方页面](https://opentelemetry.io/docs/zero-code/java/quarkus/)。

---

## JavaScript（Node.js）零代码插桩

> 原文: https://opentelemetry.io/docs/zero-code/js/

在不修改任何源代码的情况下，从 Node.js 应用和流行库/框架中捕获遥测数据。

### 安装

```shell
npm install --save @opentelemetry/api
npm install --save @opentelemetry/auto-instrumentations-node
```

这两个包包含 API、SDK 和所有插桩工具。

### 启动应用

**方式一：内联环境变量**

```shell
env OTEL_TRACES_EXPORTER=otlp \
    OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=your-endpoint \
    node --require @opentelemetry/auto-instrumentations-node/register app.js
```

**方式二：导出环境变量（推荐）**

```shell
export OTEL_TRACES_EXPORTER="otlp"
export OTEL_EXPORTER_OTLP_ENDPOINT="your-endpoint"
export OTEL_NODE_RESOURCE_DETECTORS="env,host,os"
export OTEL_SERVICE_NAME="your-service-name"
export NODE_OPTIONS="--require @opentelemetry/auto-instrumentations-node/register"
node app.js
```

### 核心环境变量

| 变量 | 作用 |
|---|---|
| `OTEL_TRACES_EXPORTER` | 设置 Trace 导出器类型 |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | 遥测数据目标端点 |
| `OTEL_NODE_RESOURCE_DETECTORS` | 控制激活的资源探测器 |
| `OTEL_SERVICE_NAME` | 服务标识名称 |
| `OTEL_LOG_LEVEL` | 日志级别：`none`、`error`、`warn`、`info`、`debug`、`verbose`、`all` |

### 资源探测器配置

`OTEL_NODE_RESOURCE_DETECTORS` 默认激活所有探测器，可按需缩减：

| 值 | 说明 |
|---|---|
| `env` | 从环境变量中读取资源属性 |
| `host` | 主机名等主机信息 |
| `os` | 操作系统信息 |
| `process` | Node.js 进程信息 |
| `serviceinstance` | 服务实例上下文 |
| `container` | 容器上下文 |
| `alibaba` | 阿里云资源探测 |
| `aws` | AWS 资源探测 |
| `azure` | Azure 资源探测 |
| `gcp` | GCP 资源探测 |
| `all` | 激活所有探测器 |
| `none` | 关闭所有探测 |

示例——仅使用两个探测器：

```shell
OTEL_NODE_RESOURCE_DETECTORS=env,host
```

### 插桩库控制

默认激活所有受支持的库，可通过以下变量精细控制：

**仅启用指定库** — `OTEL_NODE_ENABLED_INSTRUMENTATIONS`

使用去掉 `@opentelemetry/instrumentation-` 前缀的名称，逗号分隔：

```shell
OTEL_NODE_ENABLED_INSTRUMENTATIONS="http,express"
```

**禁用指定库** — `OTEL_NODE_DISABLED_INSTRUMENTATIONS`

保持完整列表并仅排除指定项：

```shell
OTEL_NODE_DISABLED_INSTRUMENTATIONS="fs,grpc"
```

**同时设置两者时：** 先应用启用列表，再从结果中应用禁用列表——同时出现在两个列表中的库最终被禁用。

### 日志说明

- 默认级别：`info`
- 生产环境建议保持 `info` 级别
- 所有日志均输出到 `console`，与运行环境无关
- `debug` 模式极度详细，会对性能产生负面影响——仅在排查问题时启用

---

## eBPF 插桩（OBI）

> 原文: https://opentelemetry.io/docs/zero-code/obi/

OpenTelemetry eBPF Instrumentation（OBI）在内核/操作系统层面提供自动插桩，无需特定语言的 Agent。

eBPF（扩展的 Berkeley Packet Filter）允许在内核中安全运行沙盒程序，从而在不修改应用代码、不注入 Agent 的情况下捕获遥测数据。

**主要特点：**

- 不依赖语言运行时
- 不需要修改应用代码或重新部署
- 在内核层拦截系统调用和网络事件
- 适合多语言混合架构或无法修改应用的场景

详细文档见 [OBI 官方页面](https://opentelemetry.io/docs/zero-code/obi/)。

---

## 快速对比

| 语言 | 机制 | 主要工具 |
|---|---|---|
| Java | 字节码注入 | `opentelemetry-javaagent.jar` / Spring Boot Starter / Quarkus 扩展 |
| .NET | 原生 Profiler API | Shell/PowerShell 安装脚本 |
| Python | 猴子补丁 | `opentelemetry-instrument` CLI |
| JavaScript | require hook | `@opentelemetry/auto-instrumentations-node` |
| PHP | PHP 扩展 hook | `opentelemetry` PECL 扩展 + SDK |
| Go | 编译时注入 / eBPF | `otelc` 编译工具 / Auto SDK |
| 所有语言 | eBPF（内核层） | OpenTelemetry eBPF Instrumentation (OBI) |

---

## 通用环境变量参考

以下环境变量适用于所有支持零代码插桩的语言：

| 变量 | 作用 |
|---|---|
| `OTEL_SERVICE_NAME` | 服务名称（必填） |
| `OTEL_RESOURCE_ATTRIBUTES` | 以 `key=value,key2=value2` 格式附加资源属性 |
| `OTEL_TRACES_EXPORTER` | 链路追踪导出器（`otlp`、`console`、`zipkin` 等） |
| `OTEL_METRICS_EXPORTER` | 指标导出器（`otlp`、`console`、`none` 等） |
| `OTEL_LOGS_EXPORTER` | 日志导出器（`otlp`、`console`、`none` 等） |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | OTLP 导出端点（gRPC 默认 `http://localhost:4317`）|
| `OTEL_EXPORTER_OTLP_PROTOCOL` | 协议：`grpc`（默认）或 `http/protobuf` |
| `OTEL_PROPAGATORS` | 传播器列表（默认 `tracecontext,baggage`）|

---

## 参考链接

- [OpenTelemetry 零代码插桩概念说明](https://opentelemetry.io/docs/concepts/instrumentation/zero-code/)
- [OpenTelemetry Operator for Kubernetes](https://opentelemetry.io/docs/platforms/kubernetes/operator/)
- [通过 Operator 注入零代码插桩](https://opentelemetry.io/docs/platforms/kubernetes/operator/automatic/)
- [Java Agent 下载页](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases)
- [Go 编译时插桩 GitHub](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation)
- [Go eBPF 插桩 GitHub](https://github.com/open-telemetry/opentelemetry-go-instrumentation)
- [Node.js 插桩库列表](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/main/metapackages/auto-instrumentations-node)
- [PHP Packagist 插桩库](https://packagist.org/?tags=instrumentation)
