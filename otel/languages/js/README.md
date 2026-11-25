# JavaScript SDK 概览

> 原文: https://opentelemetry.io/docs/languages/js/

## 简介

OpenTelemetry JavaScript SDK 实现了适用于 Node.js 和浏览器环境的 OpenTelemetry，支持收集链路追踪（Traces）、指标（Metrics）和日志（Logs）数据。

---

## 信号稳定性状态

| 信号 | 状态 |
|------|------|
| Traces（链路追踪） | 稳定（Stable） |
| Metrics（指标） | 稳定（Stable） |
| Logs（日志） | 开发中（Development） |

> **注意：** 浏览器客户端插桩目前被标注为"实验性且大多数规范尚未确定"。

---

## 版本支持

- **Node.js：** 支持所有活跃（active）或维护（maintenance）状态的 LTS 版本
- **浏览器：** 目标为当前主流浏览器的受支持版本（无官方列表）
- **TypeScript：** 遵循 DefinitelyTyped 的 2 年支持窗口策略

---

## 代码仓库

| 仓库 | 说明 |
|------|------|
| `opentelemetry-js` | 核心 API 与 SDK |
| `opentelemetry-js-contrib` | 核心发行版之外的额外插桩库 |

---

## 快速入门（Node.js）

### 安装依赖

```shell
npm install @opentelemetry/sdk-node @opentelemetry/api \
  @opentelemetry/auto-instrumentations-node \
  @opentelemetry/sdk-metrics @opentelemetry/sdk-trace-node
```

### 创建插桩文件

创建 `instrumentation.ts`（TypeScript）或 `instrumentation.mjs`（JavaScript），在应用代码运行前配置 SDK：

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { ConsoleSpanExporter } from '@opentelemetry/sdk-trace-node';
import {
  PeriodicExportingMetricReader,
  ConsoleMetricExporter,
} from '@opentelemetry/sdk-metrics';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';

const sdk = new NodeSDK({
  traceExporter: new ConsoleSpanExporter(),
  metricReader: new PeriodicExportingMetricReader({
    exporter: new ConsoleMetricExporter(),
  }),
  instrumentations: [getNodeAutoInstrumentations()],
});

sdk.start();
```

### 运行应用

使用 `--import` 标志确保插桩代码在应用代码之前加载：

```shell
# TypeScript
npx tsx --import ./instrumentation.ts app.ts

# JavaScript
node --import ./instrumentation.mjs app.js
```

`auto-instrumentations-node` 包会自动为库中调用的代码创建 Span，Express 路由无需手动创建 Span。

**输出说明：**
- Span 数据通过 `ConsoleSpanExporter` 在每次请求时输出
- 指标数据（如 `http.server.duration` 直方图）通过 `ConsoleMetricExporter` 定期输出

### 故障排除

在插桩文件顶部添加以下代码以启用调试日志：

```ts
import { diag, DiagConsoleLogger, DiagLogLevel } from '@opentelemetry/api';

diag.setLogger(new DiagConsoleLogger(), DiagLogLevel.DEBUG);
```

> **注意：** ESM 应用需要额外的 loader hook，详见 ESM 支持文档。

---

## 手动插桩

### 库与应用的区别

- **库（Library）：** 仅安装 API 包（`@opentelemetry/api`）——库本身不发出遥测数据，只有在嵌入到已初始化 SDK 的应用中才会发出。
- **应用（App）：** 安装 SDK 并配置 `NodeSDK` 实例，包含导出器和资源信息。

### 安装

```shell
# API 包（库和应用均需要）
npm install @opentelemetry/api @opentelemetry/resources @opentelemetry/semantic-conventions

# 应用还需要安装 SDK
npm install @opentelemetry/sdk-node @opentelemetry/sdk-trace-node
```

### 获取 Tracer

```ts
import { trace } from '@opentelemetry/api';

const tracer = trace.getTracer('my-scope-name', '1.0.0');
```

### 创建 Span

推荐使用 `tracer.startActiveSpan()`，它会自动将 Span 设为当前上下文中的活跃 Span：

```ts
tracer.startActiveSpan('operation-name', (span) => {
  try {
    // 执行操作
    doWork();
  } finally {
    span.end(); // 必须调用 end()
  }
});
```

> **注意：** 始终调用 `span.end()`，否则 Span 不会被导出。

### 嵌套 Span

在活跃 Span 内部调用 `startActiveSpan` 会自动将新 Span 设为子 Span：

```ts
tracer.startActiveSpan('parent', (parentSpan) => {
  // 子 Span 自动成为 parentSpan 的子节点
  tracer.startActiveSpan('child', (childSpan) => {
    doChildWork();
    childSpan.end();
  });
  parentSpan.end();
});
```

### 独立 Span（兄弟 Span）

使用 `tracer.startSpan()` 创建不嵌套的独立 Span：

```ts
const span = tracer.startSpan('independent-span');
// 执行独立操作
span.end();
```

### Span 处理器

| 处理器 | 说明 | 适用场景 |
|--------|------|----------|
| `BatchSpanProcessor` | 批量处理后导出，推荐用于生产环境 | 生产 |
| `SimpleSpanProcessor` | 立即导出每个 Span，可用于调试 | 调试 |

---

## 导出器（Exporters）

### OTLP 导出器（推荐）

OTLP 是推荐的导出方式，支持三种传输协议：

| 包名 | 协议 | 适用环境 |
|------|------|----------|
| `@opentelemetry/exporter-trace-otlp-proto` | HTTP/protobuf | Node.js、浏览器 |
| `@opentelemetry/exporter-trace-otlp-http` | HTTP/JSON | Node.js、浏览器 |
| `@opentelemetry/exporter-trace-otlp-grpc` | gRPC | 仅 Node.js |

默认端点为 `localhost:4318`。

```ts
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { OTLPMetricExporter } from '@opentelemetry/exporter-metrics-otlp-http';

const traceExporter = new OTLPTraceExporter({
  url: 'http://localhost:4318/v1/traces',
  headers: {
    'Authorization': 'Bearer <token>',
  },
});

const metricExporter = new OTLPMetricExporter({
  url: 'http://localhost:4318/v1/metrics',
});
```

### 浏览器使用注意

浏览器环境仅支持 HTTP/JSON 或 HTTP/protobuf，不支持 gRPC。浏览器部署还需要：
- 在 Collector 端配置 CORS 头
- 配置 CSP 指令
- 推荐使用反向代理（如 NGINX）而非直接暴露 Collector

### 其他支持的后端

**Jaeger：** 原生接受 OTLP，使用标准 OTLP 导出器指向端口 4317 或 4318 即可。

**Prometheus：**

```shell
npm install @opentelemetry/exporter-prometheus
```

```ts
import { PrometheusExporter } from '@opentelemetry/exporter-prometheus';

// 启动本地 HTTP 服务器，在 :9464/metrics 路径提供抓取端点
const exporter = new PrometheusExporter();
```

> 推荐使用 Prometheus 的 OTLP 接收器（较新版本支持），而非 `exporter-prometheus`。

**Zipkin：**

```shell
npm install @opentelemetry/exporter-zipkin
```

```ts
import { ZipkinExporter } from '@opentelemetry/exporter-zipkin';

const exporter = new ZipkinExporter({
  url: 'http://localhost:9411/api/v2/spans',
});
```

**控制台（调试用）：**

```ts
import { ConsoleSpanExporter } from '@opentelemetry/sdk-trace-node';
import { ConsoleMetricExporter } from '@opentelemetry/sdk-metrics';

const traceExporter = new ConsoleSpanExporter();
const metricExporter = new ConsoleMetricExporter();
```

### 自定义导出器

通过实现 `SpanExporter` 接口可以创建自定义导出器。

---

## 插桩库（Instrumentation Libraries）

### 两种主要方式

**1. 原生集成的库：** 某些框架（如 Next.js、SvelteKit）内置了 OpenTelemetry 支持，只需配置 SDK 即可。

**2. 插桩包装库：** 对于其他依赖，OTel 提供了包装包。

### 安装单个插桩库

```shell
npm install --save @opentelemetry/instrumentation-http @opentelemetry/instrumentation-express
```

### 使用元包（安装所有）

```shell
npm install --save @opentelemetry/auto-instrumentations-node
```

> **权衡：** 元包更方便，但依赖树更大。若已知确切需求，推荐使用单独的包。

### 注册插桩库

在 `instrumentation.ts/js` 文件中通过 `NodeSDK` 的 `instrumentations` 数组注册：

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { HttpInstrumentation } from '@opentelemetry/instrumentation-http';
import { ExpressInstrumentation } from '@opentelemetry/instrumentation-express';

// 方式一：使用完整自动插桩包
const sdk = new NodeSDK({
  instrumentations: [getNodeAutoInstrumentations()],
});

// 方式二：指定特定插桩库
const sdk2 = new NodeSDK({
  instrumentations: [
    new HttpInstrumentation(),
    new ExpressInstrumentation(),
  ],
});
```

### 禁用特定插桩库

```ts
const sdk = new NodeSDK({
  instrumentations: [
    getNodeAutoInstrumentations({
      '@opentelemetry/instrumentation-fs': { enabled: false },
    }),
  ],
});
```

### 配置插桩库

各个插桩库暴露自己的配置选项。以 Express 为例，支持 `requestHook` 回调：

```ts
import { ExpressInstrumentation } from '@opentelemetry/instrumentation-express';

new ExpressInstrumentation({
  requestHook: (span, info) => {
    span.setAttribute('custom.attribute', 'value');
  },
});
```

---

## 资源（Resources）

资源是描述产生遥测数据的实体的元数据属性，例如进程名称、Pod 名称、容器 ID 或 Kubernetes 命名空间。

### 三种添加资源的方式

**1. 环境变量（优先级最高）**

```shell
export OTEL_SERVICE_NAME="my-service"
export OTEL_RESOURCE_ATTRIBUTES="deployment.environment=production,host.name=my-host"
```

环境变量的值会覆盖代码中定义的值。

**2. 在代码中定义**

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { resourceFromAttributes } from '@opentelemetry/resources';
import { ATTR_SERVICE_NAME, ATTR_SERVICE_VERSION } from '@opentelemetry/semantic-conventions';

const sdk = new NodeSDK({
  resource: resourceFromAttributes({
    [ATTR_SERVICE_NAME]: 'my-service',
    [ATTR_SERVICE_VERSION]: '1.0.0',
  }),
});
```

**3. 资源探测器（Resource Detectors）**

安装探测器包后，通过 `resourceDetectors` 数组配置：

```shell
npm install @opentelemetry/resource-detector-container
```

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { envDetector, processDetector } from '@opentelemetry/resources';
import { containerDetector } from '@opentelemetry/resource-detector-container';

const sdk = new NodeSDK({
  resourceDetectors: [
    envDetector,       // 必须显式添加，否则将丢失
    processDetector,   // 必须显式添加，否则将丢失
    containerDetector, // 添加 container.id 等容器属性
  ],
});
```

> **警告：** 自定义 `resourceDetectors` 时，必须显式重新添加 `envDetector` 和 `processDetector`，否则这些内置属性将丢失。

### 内置检测

SDK 默认自动检测进程/运行时属性。启用 `DiagLogLevel.DEBUG` 可查看每个探测器在启动时找到的内容：

```
EnvDetector found resource. Resource { attributes: {...} }
```

### 容器检测

需要安装 `resource-detector-container` 包，它从 cgroup 信息中添加 `container.id` 属性。

更多适用于云环境、部署信息等的探测器可在 `opentelemetry-js-contrib` 仓库中以 `resource-detector-*` 包的形式获取。

---

## 采样（Sampling）

采样通过限制生成的链路数量来降低遥测数据量。默认情况下，100% 的 Span 都会被采样——若不需要管理数据量，无需任何配置。

### TraceIdRatioBasedSampler（最常用）

按可配置的百分比确定性地采样链路。

**通过环境变量配置：**

```shell
export OTEL_TRACES_SAMPLER="traceidratio"
export OTEL_TRACES_SAMPLER_ARG="0.1"
```

**Node.js（TypeScript）：**

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { TraceIdRatioBasedSampler } from '@opentelemetry/sdk-trace-node';

const sdk = new NodeSDK({
  sampler: new TraceIdRatioBasedSampler(0.1), // 采样 10% 的链路
});
```

**浏览器（TypeScript）：**

```ts
import { WebTracerProvider, TraceIdRatioBasedSampler } from '@opentelemetry/sdk-trace-web';

const provider = new WebTracerProvider({
  sampler: new TraceIdRatioBasedSampler(0.1),
});
```

参数 `0.1` 表示"采样 10% 的链路"。Node.js 使用 `sdk-trace-node` 中的 `NodeSDK`；浏览器使用 `sdk-trace-web` 中的 `WebTracerProvider`。

---

## 上下文传播（Context Propagation）

### 自动传播

插桩库（如 `@opentelemetry/instrumentation-http`）会自动处理传播。当客户端调用服务器时，双方都会发出共享相同 `traceId` 的 Span，服务器 Span 的 `parentId` 与客户端 Span 的 `id` 匹配。这在不同语言编写的服务之间也能正常工作。

### 手动传播

当没有匹配的插桩库时使用手动传播。

**发送方：将上下文注入到 carrier 对象中**

```typescript
import { propagation, context } from '@opentelemetry/api';

const output: Record<string, string> = {};
propagation.inject(context.active(), output);
const { traceparent, tracestate } = output;
// 将 traceparent 和 tracestate 通过自定义协议发送
```

**接收方：提取上下文并在其下启动子 Span**

```typescript
import { propagation, context, trace } from '@opentelemetry/api';

const input = { traceparent: '...', tracestate: '...' };
const activeContext = propagation.extract(context.active(), input);
const span = tracer.startSpan(spanName, { attributes: {} }, activeContext);
```

**自定义协议示例（TCP/JSON）：**

将 `traceparent`/`tracestate` 嵌入消息载荷的 `_meta` 字段中，这是一种适用于任何非 HTTP 传输的实用模式：

```json
{
  "_meta": {
    "traceparent": "00-...",
    "tracestate": ""
  },
  "data": "..."
}
```

> **重要：** 如果你的代码是库，只依赖 `@opentelemetry/api`。没有注册 SDK 时，所有调用都是无操作（no-ops），这是正确的行为。

---

## 上下文 API（Context API）

OpenTelemetry JavaScript 上下文 API 支持在异步执行边界上存储和传播遥测数据（如 Span）。

### 核心概念

| 概念 | 说明 |
|------|------|
| Context Manager | 活跃上下文工作所必需；通常由 SDK 提供，或通过 `setGlobalContextManager` 手动注册 |
| ROOT_CONTEXT | 空的基线上下文，在没有其他上下文时处于活跃状态 |
| Context Keys | 通过 `api.createContextKey(description)` 创建；用于获取/设置/删除类型化条目 |
| 不可变性 | 每次操作（`setValue`、`deleteValue`）都返回新的上下文对象；原始对象不会被修改 |

### 使用示例

```ts
import * as api from '@opentelemetry/api';

// 创建上下文键
const key = api.createContextKey('my-key');

// 获取活跃上下文
const ctx = api.context.active();

// 在上下文中设置值（返回新上下文，原上下文不变）
const newCtx = ctx.setValue(key, 'my-value');

// 在指定上下文范围内执行回调
api.context.with(newCtx, () => {
  // 在此回调内，api.context.active() 返回 newCtx
  const value = api.context.active().getValue(key);
  console.log(value); // 'my-value'
});
// 回调执行后，外部上下文恢复

// 删除值（返回新上下文）
const ctxWithout = newCtx.deleteValue(key);
```

### 嵌套上下文

`with()` 调用可以嵌套；内部上下文会遮蔽外部上下文，内部回调完成后外部上下文恢复：

```ts
api.context.with(outerCtx, () => {
  api.context.with(innerCtx, () => {
    // 此处 innerCtx 处于活跃状态
  });
  // 此处 outerCtx 重新处于活跃状态
});
```

> 该机制依赖 Node.js 的 `AsyncLocalStorage` 或浏览器的 `zone.js` 等原语，在不手动传递的情况下跨异步跳转追踪上下文。

---

## Serverless 函数

### AWS Lambda

**1. 安装依赖**

```shell
npm install @opentelemetry/sdk-trace-node @opentelemetry/sdk-trace-base \
  @opentelemetry/exporter-trace-otlp-http @opentelemetry/instrumentation \
  @opentelemetry/api @opentelemetry/auto-instrumentations-node
```

**2. 创建 wrapper 文件（`lambda-wrapper.js`）**

```js
const { NodeTracerProvider } = require('@opentelemetry/sdk-trace-node');
const { BatchSpanProcessor } = require('@opentelemetry/sdk-trace-base');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');
const { registerInstrumentations } = require('@opentelemetry/instrumentation');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');

const provider = new NodeTracerProvider();

// 注意：需要禁用 AWS X-Ray 上下文传播以避免非记录 Span
const exporter = new OTLPTraceExporter({
  url: process.env.OTEL_EXPORTER_OTLP_ENDPOINT,
});

provider.addSpanProcessor(new BatchSpanProcessor(exporter));
provider.register({
  // 禁用 AWS X-Ray 头，避免产生非记录 Span
  // disableAwsContextPropagation: true,
});

registerInstrumentations({
  instrumentations: [getNodeAutoInstrumentations()],
});
```

**3. 通过环境变量加载 wrapper**

```yaml
# serverless.yml
functions:
  my-function:
    handler: handler.main
    runtime: nodejs14.x
    environment:
      NODE_OPTIONS: '--require lambda-wrapper'
```

> **关键注意事项：** 设置 `disableAwsContextPropagation: true` 以避免 X-Ray 头产生非记录 Span。Wrapper 通过 `NODE_OPTIONS: --require lambda-wrapper` 环境变量加载，确保在其他代码之前运行。

部署方式支持 Serverless Framework、AWS CLI、Terraform 或控制台。

### GCP Cloud Functions

**1. 创建 wrapper 文件（`otelwrapper.js`）**

```js
const { NodeTracerProvider } = require('@opentelemetry/sdk-trace-node');
const { BatchSpanProcessor } = require('@opentelemetry/sdk-trace-base');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');
const { registerInstrumentations } = require('@opentelemetry/instrumentation');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');
const { resourceFromAttributes } = require('@opentelemetry/resources');
const { ATTR_SERVICE_NAME } = require('@opentelemetry/semantic-conventions');

const provider = new NodeTracerProvider({
  resource: resourceFromAttributes({
    [ATTR_SERVICE_NAME]: process.env.K_SERVICE || 'my-cloud-function',
  }),
});

const exporter = new OTLPTraceExporter({
  url: process.env.OTEL_EXPORTER_OTLP_ENDPOINT,
});

provider.addSpanProcessor(new BatchSpanProcessor(exporter));
provider.register();

registerInstrumentations({
  instrumentations: [getNodeAutoInstrumentations()],
});
```

**2. 通过环境变量加载 wrapper**

```shell
NODE_OPTIONS=--require ./otelwrapper.js
```

> **网络注意事项：** 若 OTel Collector 运行在 GCP VM 中，可能需要创建 VPC 访问连接器以发送链路数据。

---

## 社区与支持

- **GitHub Discussions：** 在核心仓库中提问
- **CNCF Slack：** 加入 `#otel-js` 频道
- **贡献指南：** 参见仓库中的 `CONTRIBUTING.md`

---

## 文档章节导航

| 章节 | 说明 |
|------|------|
| 快速入门 | Node.js 和浏览器的入门指南 |
| 插桩 | 手动插桩详细说明 |
| 插桩库 | 使用第三方插桩库 |
| 导出器 | 配置各种遥测数据导出后端 |
| 上下文 API | 跨异步边界的上下文管理 |
| 传播 | 跨服务的上下文传播 |
| 资源 | 配置遥测数据的资源属性 |
| 采样 | 控制链路采样率 |
| Serverless | AWS Lambda 和 GCP Cloud Functions |
| 基准测试 | SDK 性能基准数据 |
| API 参考 | 完整 API 文档 |
| 示例 | 代码示例 |
| 组件注册表 | 可用组件列表 |
