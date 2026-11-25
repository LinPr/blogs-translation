# JavaScript SDK 快速入门

> 原文: https://opentelemetry.io/docs/languages/js/getting-started/

本指南涵盖两个环境的 OpenTelemetry JavaScript 快速入门：**Node.js** 和 **浏览器（Browser）**。

---

## 目录

- [Node.js 快速入门](#nodejs-快速入门)
  - [概述](#概述)
  - [前提条件](#前提条件)
  - [示例应用程序](#示例应用程序)
  - [添加仪表化](#添加仪表化)
  - [运行仪表化后的应用程序](#运行仪表化后的应用程序)
  - [预期输出](#预期输出)
  - [故障排查](#故障排查)
  - [后续步骤](#后续步骤)
- [浏览器快速入门](#浏览器快速入门)
  - [概述（浏览器）](#概述浏览器)
  - [前提条件（浏览器）](#前提条件浏览器)
  - [示例应用程序（浏览器）](#示例应用程序浏览器)
  - [安装](#安装)
  - [配置步骤](#配置步骤)
  - [运行应用程序](#运行应用程序)
  - [附加仪表化](#附加仪表化)
  - [元包](#元包)

---

## Node.js 快速入门

### 概述

本节介绍如何在 Node.js 应用程序中启用遥测数据采集（链路追踪 Traces 和指标 Metrics）。**5 分钟内即可完成！**

> **注意：** 日志（Logging）支持目前仍在开发中。

---

### 前提条件

- 已安装 **Node.js**
- 可选：**TypeScript**

---

### 示例应用程序

本指南使用 **Express** 框架作为示例，其他框架（如 Koa、Nest.JS 等）也同样受支持。

**第一步：初始化项目并安装依赖**

```sh
npm init -y
npm install express @types/express
npm install -D tsx
```

**第二步：创建 `app.ts`**

创建一个监听 8080 端口的基础 Express 服务器，包含一个 `/rolldice` 路由，返回 1 到 6 之间的随机数：

```ts
// app.ts
import express, { Express } from 'express';

const PORT: number = parseInt(process.env.PORT || '8080');
const app: Express = express();

function getRandomNumber(min: number, max: number) {
  return Math.floor(Math.random() * (max - min + 1) + min);
}

app.get('/rolldice', (req, res) => {
  res.send(getRandomNumber(1, 6).toString());
});

app.listen(PORT, () => {
  console.log(`Listening for requests on http://localhost:${PORT}`);
});
```

**第三步：运行应用程序**

```sh
npx tsx app.ts
```

---

### 添加仪表化

#### 安装仪表化所需的包

```sh
npm install @opentelemetry/sdk-node \
  @opentelemetry/api \
  @opentelemetry/auto-instrumentations-node \
  @opentelemetry/sdk-metrics \
  @opentelemetry/sdk-trace-node
```

各包说明：

| 包名 | 用途 |
|------|------|
| `@opentelemetry/sdk-node` | Node.js SDK 核心 |
| `@opentelemetry/api` | OpenTelemetry API |
| `@opentelemetry/auto-instrumentations-node` | 自动为常用库创建 Span |
| `@opentelemetry/sdk-metrics` | 指标（Metrics）SDK |
| `@opentelemetry/sdk-trace-node` | 链路追踪（Tracing）SDK |

> `@opentelemetry/auto-instrumentations-node` 会自动为应用程序调用的库代码创建对应的 Span。

#### 创建 `instrumentation.ts`

在应用代码运行之前初始化 SDK，创建 `instrumentation.ts` 文件：

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { ConsoleSpanExporter } from '@opentelemetry/sdk-trace-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import {
  PeriodicExportingMetricReader,
  ConsoleMetricExporter,
} from '@opentelemetry/sdk-metrics';

const sdk = new NodeSDK({
  traceExporter: new ConsoleSpanExporter(),
  metricReader: new PeriodicExportingMetricReader({
    exporter: new ConsoleMetricExporter(),
  }),
  instrumentations: [getNodeAutoInstrumentations()],
});

sdk.start();
```

---

### 运行仪表化后的应用程序

使用 `--import` 标志在应用代码之前加载仪表化模块：

```sh
npx tsx --import ./instrumentation.ts app.ts
```

> **重要说明：**
>
> - 对于 **ESM 应用**，还需要添加加载器钩子：
>   ```sh
>   --experimental-loader=@opentelemetry/instrumentation/hook.mjs
>   ```
> - 使用 TypeScript 的 `--import` 方式需要 **Node.js v20+**。

---

### 预期输出

启动服务后，多次访问 `http://localhost:8080/rolldice`，控制台将打印以下类型的遥测数据：

**Span 数据示例（链路追踪）：**

```json
{
  "traceId": "...",
  "spanId": "...",
  "duration": "...",
  "attributes": {
    "http.method": "GET",
    "http.route": "/rolldice",
    "http.status_code": 200
  },
  "status": { "code": 0 }
}
```

输出字段包括：
- `traceId` — 追踪 ID
- `spanId` — Span ID
- `duration` — 持续时间
- HTTP 相关属性（方法、路由、状态码等）
- `status` — 状态

**指标数据示例（稍有延迟，通过周期性导出器输出）：**

- `http.server.duration` — 直方图（Histogram），HTTP 服务端请求持续时间
- `nodejs.eventloop.utilization` — 仪表（Gauge），Node.js 事件循环利用率
- `v8js.gc.duration` — V8 垃圾回收持续时间

---

### 故障排查

如果仪表化未按预期工作，可以通过启用诊断日志来排查问题。

在 `instrumentation.ts` 的顶部添加以下代码：

```ts
import { diag, DiagConsoleLogger, DiagLogLevel } from '@opentelemetry/api';

// 设置为 DiagLogLevel.DEBUG 可获得更详细的输出
diag.setLogger(new DiagConsoleLogger(), DiagLogLevel.INFO);
```

日志级别说明：

| 级别 | 用途 |
|------|------|
| `DiagLogLevel.INFO` | 标准诊断信息 |
| `DiagLogLevel.DEBUG` | 更详细的调试输出 |

> **注意：** `diag.setLogger()` 必须在所有其他 OpenTelemetry 代码之前调用。

---

### 后续步骤

完成快速入门后，建议继续探索以下内容：

1. **添加手动仪表化** — 创建自定义 Span 和指标，以获得更精细的可观测性
2. **配置真实的导出器（Exporter）** — 将遥测数据发送到后端（如 Jaeger、Zipkin、OTLP 兼容的后端等），而非仅输出到控制台
3. **探索 OpenTelemetry Demo 项目** — 参考真实示例：
   - Payment Service（JavaScript）
   - Frontend（TypeScript）

---

## 浏览器快速入门

### 概述（浏览器）

本节介绍如何在浏览器应用程序中添加 OpenTelemetry 链路追踪。

> **注意：** 浏览器客户端仪表化目前被标记为 **实验性（experimental）**，且大部分规范尚未明确。如希望参与贡献，请加入 GitHub 上的 Browser SIG。

---

### 前提条件（浏览器）

- 已安装 **Node.js**
- 可选：**TypeScript**

---

### 示例应用程序（浏览器）

创建一个基础的 `index.html` 文件。其中一个关键细节是 `traceparent` 元标签，它携带由服务端生成的追踪上下文。

**`traceparent` 格式：**

```
{version}-{traceId}-{spanId}-{sampleDecision}
```

采样决策（sampleDecision）取值说明：

| 值 | 含义 |
|----|------|
| `01` | 已采样（sampled） |
| `00` | 未采样（not sampled） |

**示例 `index.html`：**

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Document Load Instrumentation Example</title>
  <!-- traceparent 元标签携带服务端生成的追踪上下文 -->
  <meta
    name="traceparent"
    content="00-ab42124a3c573678d4d8b21ba52df3bf-d21f7bc17caa5aba-01"
  />
</head>
<body>
  <h1>Document Load Instrumentation Example</h1>
  <!-- 脚本标签放在 </body> 之前 -->
  <script type="module" src="document-load.ts"></script>
</body>
</html>
```

---

### 安装

安装所需的四个核心包：

```sh
npm install @opentelemetry/api \
  @opentelemetry/sdk-trace-web \
  @opentelemetry/instrumentation-document-load \
  @opentelemetry/context-zone
```

各包说明：

| 包名 | 用途 |
|------|------|
| `@opentelemetry/api` | OpenTelemetry API |
| `@opentelemetry/sdk-trace-web` | Web 浏览器链路追踪 SDK |
| `@opentelemetry/instrumentation-document-load` | 文档加载自动仪表化 |
| `@opentelemetry/context-zone` | 基于 Zone.js 的上下文管理 |

**TypeScript 项目额外步骤：**

```sh
# 初始化 TypeScript 配置
npx tsc --init

# 安装 parcel 作为开发依赖（用于打包）
npm install -D parcel
```

---

### 配置步骤

#### 第一步：添加脚本标签

在 `index.html` 的 `</body>` 标签之前添加：

```html
<script type="module" src="document-load.ts"></script>
```

#### 第二步：创建 Tracer Provider 并注册仪表化

创建 `document-load.ts`（或 `document-load.js`），包含完整的追踪配置：

```js
import {
  ConsoleSpanExporter,
  SimpleSpanProcessor,
} from '@opentelemetry/sdk-trace-base';
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web';
import { DocumentLoadInstrumentation } from '@opentelemetry/instrumentation-document-load';
import { ZoneContextManager } from '@opentelemetry/context-zone';
import { registerInstrumentations } from '@opentelemetry/instrumentation';

// 创建 WebTracerProvider，配置 SpanProcessor 和 Exporter
const provider = new WebTracerProvider({
  spanProcessors: [new SimpleSpanProcessor(new ConsoleSpanExporter())],
});

// 注册 Provider，使用 ZoneContextManager 以支持异步操作
provider.register({
  contextManager: new ZoneContextManager(),
});

// 注册自动仪表化插件
registerInstrumentations({
  instrumentations: [new DocumentLoadInstrumentation()],
});
```

**关键配置说明：**

| 组件 | 说明 |
|------|------|
| `WebTracerProvider` | 浏览器端 Tracer Provider |
| `SimpleSpanProcessor` | 同步处理并立即导出每个 Span（适合开发调试） |
| `ConsoleSpanExporter` | 将 Span 数据输出到浏览器控制台 |
| `ZoneContextManager` | 基于 Zone.js 管理异步上下文，确保追踪上下文在异步操作中正确传播 |
| `DocumentLoadInstrumentation` | 自动追踪文档加载过程中的性能时序 |

> **生产环境建议：** 在生产环境中，推荐使用后端导出器配合 `BatchSpanProcessor` 以提高效率：
> ```js
> import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
> // 使用 BatchSpanProcessor 替代 SimpleSpanProcessor
> ```

---

### 运行应用程序

```sh
npx parcel index.html
```

打开 parcel 启动的开发服务器地址（默认 `http://localhost:1234`），打开浏览器开发者工具的控制台，将看到类似以下的 Span 输出：

**控制台输出示例：**

```json
{
  "traceId": "ab42124a3c573678d4d8b21ba52df3bf",
  "parentId": "d21f7bc17caa5aba",
  "name": "documentLoad",
  "timestamp": 1621234567890000,
  "duration": 456789,
  "attributes": {
    "http.url": "http://localhost:1234/",
    "http.user_agent": "Mozilla/5.0 ..."
  },
  "status": { "code": 0 },
  "events": [
    { "name": "fetchStart", "time": [...] },
    { "name": "connectEnd", "time": [...] },
    { "name": "responseEnd", "time": [...] }
  ]
}
```

输出字段说明：

| 字段 | 说明 |
|------|------|
| `traceId` | 追踪 ID |
| `parentId` | 父 Span ID（来自 `traceparent` 元标签） |
| `name` | Span 名称（如 `documentLoad`） |
| `timestamp` | Span 开始时间戳 |
| `duration` | Span 持续时间（微秒） |
| `attributes` | Span 属性（URL、User-Agent 等） |
| `status` | Span 状态 |
| `events` | 事件列表，包含文档加载各阶段时序里程碑 |

**`events` 中的时序里程碑示例：**

- `fetchStart` — 开始获取资源
- `connectEnd` — TCP 连接建立完成
- `responseEnd` — 响应接收完成

---

### 附加仪表化

除文档加载追踪外，还可以添加 Ajax 请求和用户交互的追踪支持。

**安装附加包：**

```sh
npm install @opentelemetry/instrumentation-user-interaction \
  @opentelemetry/instrumentation-xml-http-request
```

**更新 `document-load.ts`，注册附加仪表化：**

```js
import {
  ConsoleSpanExporter,
  SimpleSpanProcessor,
} from '@opentelemetry/sdk-trace-base';
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web';
import { DocumentLoadInstrumentation } from '@opentelemetry/instrumentation-document-load';
import { UserInteractionInstrumentation } from '@opentelemetry/instrumentation-user-interaction';
import { XMLHttpRequestInstrumentation } from '@opentelemetry/instrumentation-xml-http-request';
import { ZoneContextManager } from '@opentelemetry/context-zone';
import { registerInstrumentations } from '@opentelemetry/instrumentation';

const provider = new WebTracerProvider({
  spanProcessors: [new SimpleSpanProcessor(new ConsoleSpanExporter())],
});

provider.register({
  contextManager: new ZoneContextManager(),
});

registerInstrumentations({
  instrumentations: [
    new DocumentLoadInstrumentation(),
    new UserInteractionInstrumentation(),   // 追踪用户交互（点击等）
    new XMLHttpRequestInstrumentation(),    // 追踪 XHR 请求
  ],
});
```

**附加仪表化包说明：**

| 包名 | 用途 |
|------|------|
| `@opentelemetry/instrumentation-user-interaction` | 自动追踪用户交互事件（如点击） |
| `@opentelemetry/instrumentation-xml-http-request` | 自动追踪 XMLHttpRequest（Ajax）请求 |

---

### 元包

`@opentelemetry/auto-instrumentations-web` 是一个便捷的元包，将最常用的浏览器仪表化插件打包在一起，无需逐个安装：

```sh
npm install @opentelemetry/auto-instrumentations-web
```

```js
import { getWebAutoInstrumentations } from '@opentelemetry/auto-instrumentations-web';

registerInstrumentations({
  instrumentations: [
    getWebAutoInstrumentations(), // 包含所有常用浏览器仪表化
  ],
});
```

---

## 总结

| 环境 | 状态 | 核心包 | 自动仪表化包 |
|------|------|--------|--------------|
| Node.js | 稳定 | `@opentelemetry/sdk-node` | `@opentelemetry/auto-instrumentations-node` |
| 浏览器 | 实验性 | `@opentelemetry/sdk-trace-web` | `@opentelemetry/auto-instrumentations-web` |

两种环境都支持输出到控制台（适合开发调试），生产环境建议配置 OTLP 兼容的后端导出器以将遥测数据发送至可观测性平台。
