# JavaScript 手动插桩

> 原文: https://opentelemetry.io/docs/languages/js/instrumentation/

## 概述

插桩（Instrumentation）是向应用程序添加可观测性代码的过程。根据你的工作对象是应用程序还是库，处理方式有所不同：

- **应用程序插桩**：安装并初始化 OpenTelemetry SDK，然后使用 API 发出遥测数据。
- **库插桩**：仅安装 API 包。库本身不会发出遥测数据——只有在托管于已初始化 SDK 的应用程序中时，才会发出遥测数据。

手动插桩可以与自动（零代码）插桩以及第三方依赖的插桩库组合使用。

---

## 示例应用程序设置

### 依赖安装

```shell
npm init -y
npm install express @types/express
npm install -D tsx
```

### 库文件：`dice.ts`

```ts
function rollOnce(min: number, max: number) {
  return Math.floor(Math.random() * (max - min + 1) + min);
}

export function rollTheDice(rolls: number, min: number, max: number) {
  const result: number[] = [];
  for (let i = 0; i < rolls; i++) {
    result.push(rollOnce(min, max));
  }
  return result;
}
```

### 应用文件：`app.ts`

```ts
import express, { type Express } from 'express';
import { rollTheDice } from './dice';

const PORT: number = parseInt(process.env.PORT || '8080');
const app: Express = express();

app.get('/rolldice', (req, res) => {
  const rolls = req.query.rolls ? parseInt(req.query.rolls.toString()) : NaN;
  if (isNaN(rolls)) {
    res.status(400).send("Request parameter 'rolls' is missing or not a number.");
    return;
  }
  res.send(JSON.stringify(rollTheDice(rolls, 1, 6)));
});

app.listen(PORT, () => {
  console.log(`Listening for requests on http://localhost:${PORT}`);
});
```

使用 `npx tsx app.ts` 运行，然后访问 `http://localhost:8080/rolldice?rolls=12`。

---

## 手动插桩配置

### 安装 API 包

```shell
npm install @opentelemetry/api @opentelemetry/resources @opentelemetry/semantic-conventions
```

### 初始化 SDK（仅适用于应用程序，库跳过此步骤）

```shell
npm install @opentelemetry/sdk-node
```

SDK 必须在任何其他模块加载之前初始化。延迟或缺少初始化会导致所有 tracer/meter 使用无操作（no-op）实现。

### `instrumentation.ts`

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { ConsoleSpanExporter } from '@opentelemetry/sdk-trace-node';
import { PeriodicExportingMetricReader, ConsoleMetricExporter } from '@opentelemetry/sdk-metrics';
import { resourceFromAttributes } from '@opentelemetry/resources';
import { ATTR_SERVICE_NAME, ATTR_SERVICE_VERSION } from '@opentelemetry/semantic-conventions';

const sdk = new NodeSDK({
  resource: resourceFromAttributes({
    [ATTR_SERVICE_NAME]: 'yourServiceName',
    [ATTR_SERVICE_VERSION]: '1.0',
  }),
  traceExporter: new ConsoleSpanExporter(),
  metricReader: new PeriodicExportingMetricReader({
    exporter: new ConsoleMetricExporter(),
  }),
});

sdk.start();
```

`ATTR_SERVICE_NAME` 是必填项；`ATTR_SERVICE_VERSION` 是可选项，但强烈建议填写。

运行命令：

```shell
npx tsx --import ./instrumentation.ts app.ts
# 或对于 JS：
node --import ./instrumentation.mjs app.js
```

> 注意：在 TypeScript 中使用 `--import` 需要 Node.js v20+。在 Node.js v18 上请使用 JS 变体。

---

## 链路追踪（Traces）

### TracerProvider

对于 Node.js 应用程序，初始化 SDK（如上所述）会自动设置 `TracerProvider`。

对于**浏览器**（实验性/未指定），需安装 `@opentelemetry/sdk-trace-web` 并配置 `WebTracerProvider`：

```ts
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web';
import { BatchSpanProcessor, ConsoleSpanExporter } from '@opentelemetry/sdk-trace-base';
import { defaultResource, resourceFromAttributes } from '@opentelemetry/resources';

const resource = defaultResource().merge(resourceFromAttributes({
  [ATTR_SERVICE_NAME]: 'service-name-here',
  [ATTR_SERVICE_VERSION]: '0.1.0',
}));

const provider = new WebTracerProvider({
  resource,
  spanProcessors: [new BatchSpanProcessor(new ConsoleSpanExporter())],
});

provider.register();
```

### Span 处理器

| 处理器 | 描述 |
|---|---|
| `BatchSpanProcessor`（默认/推荐） | 缓冲 span 并批量导出，开销更低，适合生产环境 |
| `SimpleSpanProcessor` | 立即导出每个 span，适合开发/调试，但每次 span 创建时会阻塞网络导出，增加延迟 |

### 获取 Tracer

在需要编写追踪代码的地方调用 `getTracer`：

```ts
import opentelemetry from '@opentelemetry/api';

const tracer = opentelemetry.trace.getTracer(
  'instrumentation-scope-name',
  'instrumentation-scope-version',
);
```

- 作用域名称和版本应唯一标识被插桩的模块（包、类等）。
- 名称是必填项；版本是推荐项。
- 建议在本地调用 `getTracer`，而不是导出共享的 tracer 实例，以避免加载顺序问题。

在示例应用中：
- `app.ts` 使用 `trace.getTracer('dice-server', '0.1.0')`
- `dice.ts` 使用 `trace.getTracer('dice-lib')`

### 创建 Span

有两种方法可用：

| 方法 | 描述 |
|---|---|
| `tracer.startSpan(name)` | 启动一个 span，但不在上下文中激活它 |
| `tracer.startActiveSpan(name, callback)` | 启动一个 span，在回调期间将其设置为上下文中的活跃 span，并作为第一个参数传递。**大多数情况下优先使用** |

```ts
export function rollTheDice(rolls: number, min: number, max: number) {
  return tracer.startActiveSpan('rollTheDice', (span: Span) => {
    const result: number[] = [];
    for (let i = 0; i < rolls; i++) {
      result.push(rollOnce(min, max));
    }
    span.end(); // 始终结束 span
    return result;
  });
}
```

控制台输出示例：

```js
{
  instrumentationScope: { name: 'dice-lib', version: undefined, schemaUrl: undefined },
  traceId: '30d32251088ba9d9bca67b09c43dace0',
  name: 'rollTheDice',
  id: 'cc8a67c2d4840402',
  kind: 0,
  timestamp: 1756165206470000,
  duration: 35.584,
  attributes: {},
  status: { code: 0 },
  events: [],
  links: []
}
```

### 嵌套 Span

在本身处于活跃 span 内调用的函数中调用 `startActiveSpan`，内部 span 会自动将外部 span 设置为其父级：

```ts
function rollOnce(i: number, min: number, max: number) {
  return tracer.startActiveSpan(`rollOnce:${i}`, (span: Span) => {
    const result = Math.floor(Math.random() * (max - min + 1) + min);
    span.end();
    return result;
  });
}
```

每个子 span 的 `parentSpanContext.spanId` 会被设置为父 span 的 ID，并共享相同的 `traceId`。

### 独立（兄弟）Span

使用 `tracer.startSpan` 创建互为兄弟关系而非嵌套关系的 span：

```js
const doWork = () => {
  const span1 = tracer.startSpan('work-1');
  const span2 = tracer.startSpan('work-2');
  const span3 = tracer.startSpan('work-3');
  span1.end();
  span2.end();
  span3.end();
};
```

三者共享同一父级但相互之间不嵌套，适合概念上独立的工作单元。

### 获取当前 Span

```js
const activeSpan = opentelemetry.trace.getActiveSpan();
```

### 从上下文获取 Span

```js
const ctx = getContextFromSomewhere();
const span = opentelemetry.trace.getSpan(ctx);
```

### Span 属性

使用 `span.setAttribute` 向 span 附加键/值元数据：

```ts
function rollOnce(i: number, min: number, max: number) {
  return tracer.startActiveSpan(`rollOnce:${i}`, (span: Span) => {
    const result = Math.floor(Math.random() * (max - min + 1) + min);
    span.setAttribute('roll.value', result);
    span.end();
    return result;
  });
}
```

语义约定（Semantic Conventions）提供了标准化的属性名称，也可以使用自定义属性。属性可以在 span 创建时通过 options 对象设置：

```ts
const span = tracer.startActiveSpan('rollTheDice', { attributes: { 'dice.rolls': rolls } }, (span) => { ... });
```

### Span 事件

事件是 span 上带时间戳的注释，表示某个时间点发生的事情：

```ts
span.addEvent('Encountered an error!', {'exception.escaped': false });
```

### Span 状态

设置 span 的状态以指示成功或错误：

```ts
import { SpanStatusCode } from '@opentelemetry/api';

span.setStatus({ code: SpanStatusCode.ERROR, message: 'error description' });
```

- 默认状态为 `Unset`（未设置）。
- 仅在存在明确错误条件时才设置为 `Error`。
- 除非你想显式覆盖下游的错误状态，否则避免设置 `Ok`。

### 记录异常

```ts
try {
  // 有风险的操作
} catch (ex) {
  span.recordException(ex);
  span.setStatus({ code: SpanStatusCode.ERROR });
}
```

### Span 类型（Kind）

表示分布式追踪中 span 之间的关系。在创建 span 时通过 `kind` 选项设置：

```ts
tracer.startActiveSpan('http.request', { kind: SpanKind.CLIENT }, (span) => { ... });
```

可用的类型：

| 类型 | 描述 |
|---|---|
| `INTERNAL`（默认） | 内部操作，不跨越进程边界 |
| `SERVER` | 处理来自远程客户端的请求 |
| `CLIENT` | 向远程服务发起请求 |
| `PRODUCER` | 向消息队列发送消息 |
| `CONSUMER` | 从消息队列接收消息 |

### 使用 `sdk-trace-base`（框架无关）

对于 Node.js 或浏览器以外的环境，直接使用 `@opentelemetry/sdk-trace-base`，并手动注册全局 tracer provider。

---

## 指标（Metrics）

### 初始化指标

指标通过 `metricReader` 作为 SDK 初始化的一部分进行设置。示例使用带有 `ConsoleMetricExporter` 的 `PeriodicExportingMetricReader`。

### 获取 Meter

```ts
import opentelemetry from '@opentelemetry/api';

const meter = opentelemetry.metrics.getMeter('instrumentation-scope-name', 'version');
```

### 仪器类型

| 类型 | 描述 |
|---|---|
| `Counter`（计数器） | 单调递增的值（例如请求计数） |
| `UpDownCounter`（上下计数器） | 可增可减的值（例如队列大小） |
| `Histogram`（直方图） | 值的分布（例如延迟） |
| `ObservableGauge`（可观测仪表） | 在采集时观测到的值（例如 CPU 使用率） |
| `ObservableCounter`（可观测计数器） | 异步单调计数器 |
| `ObservableUpDownCounter`（可观测上下计数器） | 异步上下计数器 |

### Counter 示例

```ts
const counter = meter.createCounter('dice-lib.rolls.counter', {
  description: 'How many times the dice has been rolled',
});

// 在 rollOnce 中：
counter.add(1, {'roll.value': result });
```

### Histogram 示例

```ts
const histogram = meter.createHistogram('task.duration', {
  description: 'Records task durations',
  unit: 'ms',
});

const startTime = performance.now();
// 执行工作
histogram.record(performance.now() - startTime, { 'task.name': 'rollDice' });
```

### Observable Gauge 示例

```ts
const gauge = meter.createObservableGauge('cpu.usage', {
  description: 'CPU usage',
});

gauge.addCallback((result) => {
  result.observe(getCpuUsage(), { 'cpu.core': '1' });
});
```

### 批量可观测回调

在单次采集中观测多个仪器：

```ts
meter.addBatchObservableCallback((observableResult) => {
  observableResult.observe(cpuGauge, getCpuUsage());
  observableResult.observe(memGauge, getMemUsage());
}, [cpuGauge, memGauge]);
```

---

## 日志（Logs）

### 配置

日志需要 `@opentelemetry/sdk-logs` 包和一个 `LoggerProvider`：

```ts
import { LoggerProvider, BatchLogRecordProcessor, ConsoleLogRecordExporter } from '@opentelemetry/sdk-logs';

const loggerProvider = new LoggerProvider({ resource });
loggerProvider.addLogRecordProcessor(
  new BatchLogRecordProcessor(new ConsoleLogRecordExporter())
);
```

全局注册：

```ts
import { logs } from '@opentelemetry/api-logs';
logs.setGlobalLoggerProvider(loggerProvider);
```

或通过 `NodeSDK` 使用 `logRecordProcessors` 选项进行配置。

### 获取 Logger 并发出日志

```ts
const logger = logs.getLogger('instrumentation-scope-name', 'version');

logger.emit({
  severityNumber: SeverityNumber.INFO,
  severityText: 'INFO',
  body: 'Roll result: ' + result,
  attributes: { 'roll.value': result },
});
```

严重性级别（Severity）在 `@opentelemetry/api-logs` 中以 `SeverityNumber` 枚举常量定义：

| 常量 | 描述 |
|---|---|
| `TRACE` | 最详细的调试信息 |
| `DEBUG` | 调试信息 |
| `INFO` | 一般信息 |
| `WARN` | 警告信息 |
| `ERROR` | 错误信息 |
| `FATAL` | 严重错误，通常导致程序终止 |

---

## 后续步骤

- **配置导出器**：将遥测数据发送到后端，参见 [Exporters](https://opentelemetry.io/docs/languages/js/exporters/) 页面。
- **使用插桩库**：自动插桩依赖项，参见 [Libraries](https://opentelemetry.io/docs/languages/js/libraries/)。
- **配置资源检测**：参见 [Resources](https://opentelemetry.io/docs/languages/js/resources/)。
- **ESM（ES 模块）支持**：参见 [ESM 支持文档](https://github.com/open-telemetry/opentelemetry-js/blob/main/doc/esm-support.md)。
