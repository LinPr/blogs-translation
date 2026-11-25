# Resources（资源）

> 原文: https://opentelemetry.io/docs/concepts/resources/

## 简介

**资源（Resource）** 以资源属性（Resource Attributes）的形式捕获生成遥测数据的实体的元数据信息。例如，一个运行在 Kubernetes 容器中的进程可能具有进程名称、Pod 名称、命名空间以及部署名称——这四个属性都可以被包含在资源中。

在可观测性后端（如 Jaeger）中，资源属性会被分组展示在每条 Trace 的 "Process" 标签下，帮助你快速定位问题来源。

资源在初始化时附加到 `TracerProvider` 或 `MeterProvider`（度量提供器），一旦绑定便**不可更改**。从该提供器产生的所有 Span（链路追踪片段）和 Metric（指标）都将携带该资源的属性。

---

## 语义属性与 SDK 默认值

SDK 会自动提供以下几个属性：

| 属性键 | 默认值 | 说明 |
|---|---|---|
| `service.name` | `"unknown_service"` | 服务的逻辑名称，建议显式设置 |
| `telemetry.sdk.name` | SDK 名称 | 使用的 OpenTelemetry SDK 名称 |
| `telemetry.sdk.language` | SDK 语言 | 编程语言（如 `java`、`python`、`go` 等） |
| `telemetry.sdk.version` | SDK 版本号 | 当前使用的 SDK 版本 |

强烈建议通过代码或环境变量 `OTEL_SERVICE_NAME` 显式设置 `service.name`，而不是依赖默认值 `"unknown_service"`。

### 服务相关语义属性（service.*）

根据 OpenTelemetry 语义约定，以下是完整的服务资源属性：

| 属性键 | 稳定性 | 类型 | 说明 |
|---|---|---|---|
| `service.name` | Stable（稳定） | string | 服务的逻辑名称，同一服务的所有水平扩展实例应使用相同名称 |
| `service.namespace` | Stable（稳定） | string | 服务所属的命名空间或分组（如团队名称），同一命名空间内 `service.name` 应唯一 |
| `service.instance.id` | Stable（稳定） | string | 服务实例的唯一标识，命名空间 + 服务名 + 实例 ID 的三元组需全局唯一，推荐使用 UUID（v1、v4 或 v5） |
| `service.version` | Stable（稳定） | string | 服务版本号，自由格式字符串，如 `2.0.0` |
| `service.criticality` | Alpha（实验性） | string | 服务的运营重要性等级 |

#### `service.criticality` 可选值

| 值 | 含义 |
|---|---|
| `critical` | 宕机会直接影响收入或核心功能（如支付、认证） |
| `high` | 重要服务，但可容忍降级（如购物车、搜索） |
| `medium` | 辅助性服务，用户影响有限（如分析、报表） |
| `low` | 非核心后台任务（如批处理作业、内部看板） |

#### 对等服务属性（peer service）

| 属性键 | 稳定性 | 说明 |
|---|---|---|
| `service.peer.name` | Development（开发中） | 应与远端服务实际的 `service.name` 保持一致 |
| `service.peer.namespace` | Development（开发中） | 应与远端服务实际的 `service.namespace` 保持一致 |

---

## 资源检测器（Resource Detectors）

各语言 SDK 提供内置的资源检测器，可自动从运行环境中发现并填充属性。检测器应在应用初始化阶段快速完成检测。

检测器按检测范围分为以下几类：

| 检测器类型 | 检测内容 |
|---|---|
| `os` | 操作系统类型、版本等属性 |
| `host` | 主机名、架构等属性 |
| `process` / `runtime` | 进程 ID、可执行文件名、运行时名称和版本等 |
| `container` | 容器 ID 等容器相关属性 |
| `kubernetes` | Pod 名称、命名空间、节点名等 Kubernetes 属性 |
| `cloud` | 云厂商名称、地域、可用区等云平台特有属性 |

> 注意：资源检测器作为独立包提供，不内置于 SDK 核心中，需要单独安装和引入。

### 检测器合并规则

多个检测器的结果会依次合并。合并时，后加载检测器的属性值优先级更高（在有冲突时会覆盖前一个）。

SDK 必须解析 `OTEL_RESOURCE_ATTRIBUTES` 环境变量，并将其作为**次级资源**合并——这意味着代码中显式设置的资源属性优先级更高。

---

## 自定义资源

可以通过**代码**或**环境变量**两种方式添加自定义属性。建议遵循 OpenTelemetry 语义约定来命名自定义属性。

### 通过环境变量设置

使用 `OTEL_RESOURCE_ATTRIBUTES` 环境变量，格式为逗号分隔的 `key=value` 对：

```shell
env OTEL_RESOURCE_ATTRIBUTES=deployment.environment.name=production yourApp
```

使用 `OTEL_SERVICE_NAME` 专门设置服务名称（优先级高于 `OTEL_RESOURCE_ATTRIBUTES` 中的 `service.name`）：

```shell
env OTEL_SERVICE_NAME="my-service" yourApp
```

组合使用多个属性的完整示例：

```console
env OTEL_SERVICE_NAME="app.js" \
  OTEL_RESOURCE_ATTRIBUTES="service.namespace=tutorial,service.version=1.0,\
service.instance.id=`uuidgen`,host.name=${HOSTNAME},host.type=`uname -m`,\
os.name=`uname -s`,os.version=`uname -r`" \
  node --import ./instrumentation.mjs app.js
```

### 通过代码设置（以 Node.js 为例）

```javascript
const { resourceFromAttributes } = require('@opentelemetry/resources');
const { ATTR_SERVICE_NAME, ATTR_SERVICE_VERSION } = require('@opentelemetry/semantic-conventions');

const sdk = new opentelemetry.NodeSDK({
  resource: resourceFromAttributes({
    [ATTR_SERVICE_NAME]: "yourServiceName",
    [ATTR_SERVICE_VERSION]: "1.0",
  })
});
```

> 重要说明：当代码中的资源属性与环境变量同时设置时，**环境变量中的值优先级更高**，会覆盖代码定义的值。

---

## 容器环境下的资源检测（Node.js 示例）

在容器化环境中，需要额外安装对应的检测器包：

```sh
npm install @opentelemetry/resource-detector-container
```

在初始化代码中引入并配置检测器：

```javascript
const { containerDetector } = require('@opentelemetry/resource-detector-container');
const { envDetector, processDetector } = require('@opentelemetry/resources');

const sdk = new opentelemetry.NodeSDK({
  traceExporter: new opentelemetry.tracing.ConsoleSpanExporter(),
  instrumentations: [getNodeAutoInstrumentations()],
  resourceDetectors: [envDetector, processDetector, containerDetector],
});
sdk.start();
```

> 注意：显式指定 `resourceDetectors` 时，只有列出的检测器才会生效。若仅指定 `containerDetector`，则进程和环境变量属性将不会被检测，需要将所有需要的检测器都列出。

启用三个检测器后，遥测数据中将同时包含 `container.id` 和完整的进程属性集。

---

## 调试资源检测

启用调试日志可以查看检测到的资源属性（以 Node.js 为例）：

```javascript
diag.setLogger(new DiagConsoleLogger(), DiagLogLevel.DEBUG);
```

运行时注入属性并观察输出：

```console
env OTEL_RESOURCE_ATTRIBUTES="host.name=localhost" \
  node --import ./instrumentation.mjs app.js
```

输出中将显示类似 `"EnvDetector found resource"` 和 `"ProcessDetector found resource"` 的条目，以及 `process.pid`、`process.executable.name`、`process.runtime.name` 等属性。

---

## 相关环境变量参考

以下是与资源配置直接相关的环境变量：

| 环境变量 | 默认值 | 类型 | 说明 |
|---|---|---|---|
| `OTEL_RESOURCE_ATTRIBUTES` | — | String | 以逗号分隔的 `key=value` 对，用于设置资源属性 |
| `OTEL_SERVICE_NAME` | — | String | 覆盖 `service.name`，优先级高于 `OTEL_RESOURCE_ATTRIBUTES` |
| `OTEL_SDK_DISABLED` | `false` | Boolean | 设置为 `"true"` 时启用无操作 SDK |

`OTEL_RESOURCE_ATTRIBUTES` 格式规范：
- 格式：`key1=value1,key2=value2`
- 解析出错时，整个变量将被丢弃并上报错误
- 由该变量设置的属性作为次级资源合并，代码中显式设置的属性优先级更高

---

## Resource SDK 规范要点

根据 OpenTelemetry Resource SDK 规范：

**资源创建方式：**
- **Create（创建）**：从属性集合构建一个新资源，可选提供 `schema_url`
- **Merge（合并）**：合并两个资源，更新资源的值在键冲突时具有优先权；若两个资源的 `schema_url` 均非空且不同，则合并结果的 `schema_url` 未定义并应记录错误
- **Empty Resource（空资源）**：规范建议（但不强制）提供空资源

**不可变性：**
资源一旦创建即为不可变。创建后唯一的操作是获取只读的属性集合，该集合针对枚举遍历而非键查找进行了优化。

**关联方式：**
资源在创建时关联到 `TracerProvider`、`MeterProvider` 或 `LoggerProvider`，之后产生的所有 Span、Metric 或 LogRecord 都继承该资源。

---

## 在可观测性后端中查看资源

以 **Jaeger** 为例，资源属性以 "Process" 标签的形式展示在每条 Trace 详情页中，帮助你快速了解产生该 Trace 的服务实体信息（如服务名、所在 Pod、部署环境等）。

---

## 延伸阅读

- [OpenTelemetry 资源 SDK 规范](https://opentelemetry.io/docs/specs/otel/resource/sdk/)
- [服务资源语义约定](https://opentelemetry.io/docs/specs/semconv/registry/attributes/service/)
- [SDK 环境变量规范](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/)
- [Node.js 资源配置指南](https://opentelemetry.io/docs/languages/js/resources/)
- [OpenTelemetry 概念总览](https://opentelemetry.io/docs/concepts/)
