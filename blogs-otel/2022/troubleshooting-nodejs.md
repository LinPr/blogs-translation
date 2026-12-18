# OpenTelemetry Node.js 追踪问题排查清单

> 原文标题：Checklist for TroublesShooting OpenTelemetry Node.js Tracing Issues
> 原文链接：<https://opentelemetry.io/blog/2022/troubleshooting-nodejs/>
> 发布日期：文中未注明

---

## 核心要点

- 排查的第一步是启用 OpenTelemetry 的诊断日志（DiagConsoleLogger），大多数 SDK 问题在启用日志后都能轻松发现
- Remote Sampling：继承父 span 的采样决策（默认行为），上游服务的采样决策会影响下游
- OpenTelemetry JS 默认不输出任何日志，启用诊断日志是排查问题的第一步
- 可通过 OTEL_LOG_LEVEL 环境变量控制日志级别，便于在生产环境中按需开启
- 自动插桩库为流行的包（数据库驱动、HTTP 框架、云服务 SDK 等）自动创建 span，无需手动编写插桩代码

## 导读

我尽量把这篇文章写得简短直接。你来到这里，很可能是因为在 Node.js 应用中安装了 OpenTelemetry 后却看不到任何 trace，或者某些预期的 span 缺失。（全文分 6 个小节展开。）

---

原因可能有很多，但有些更常见。本文将尝试列举常见问题，并给出诊断方法和提示。

## 前提条件

我假设你已经对 OpenTelemetry 是什么以及它如何工作有基本了解，并且已经在 Node.js 应用中尝试过安装与配置。

### 启用日志

OpenTelemetry JS 默认不会向其诊断日志输出任何内容。下文提到的多数 SDK 问题，在启用日志后都很容易发现。

你可以在服务中尽可能早的位置加入以下代码，把所有日志输出到控制台：

```js
// tracing.ts 或 main index.ts
import { diag, DiagConsoleLogger, DiagLogLevel } from '@opentelemetry/api';
diag.setLogger(new DiagConsoleLogger(), DiagLogLevel.DEBUG);
// 其余 otel 初始化代码
```

这对调试很有用。在生产环境把所有日志都打到控制台不是个好主意，因此解决问题后别忘了移除或关闭它。

小技巧：你可以使用 `OTEL_LOG_LEVEL` 环境变量来设置 `DiagLogLevel`，方便随时开关。

## 自动插桩库

很多用户选择使用自动插桩库，这类库会自动为常见包（数据库驱动、HTTP 框架、云服务 SDK 等）中的关键操作创建 span。

某些初始化模式和配置选项可能导致你的服务根本无法创建 span。

> 💡 **译注**：Auto-Instrumentation（自动插桩）指无需修改业务代码，由 SDK 自动为常用库打点产生 Span；与之相对的是手动插桩（manual instrumentation）。

要排除自动插桩库的问题，先尝试创建一个手动 span。如果你能看到手动 span 却看不到已安装自动插桩库产生的 span，请继续阅读本节。

```js
import { trace } from '@opentelemetry/api';
trace
  .getTracerProvider()
  .getTracer('debug')
  .startSpan('test manual span')
  .end();
```

### 安装并启用

要在服务中使用某个自动插桩库，你需要：

1. 安装它：`npm install @opentelemetry/instrumentation-foo`。可以在 OpenTelemetry Registry 中搜索可用的插桩。
2. 创建插桩对象：`new FooInstrumentation(config)`
3. 确保插桩已启用：调用 `registerInstrumentations(...)`
4. 确认你使用的是正确的 TracerProvider

对大多数用户而言，下面这样就可以了：

```js
// 先执行：npm install @opentelemetry/instrumentation-foo @opentelemetry/instrumentation-bar
// 把 foo 和 bar 替换为你需要插桩的实际包（HTTP/MySQL/Redis 等）
import { FooInstrumentation } from '@opentelemetry/instrumentation-foo';
import { BarInstrumentation } from '@opentelemetry/instrumentation-bar';
import { registerInstrumentations } from '@opentelemetry/instrumentation';
// 创建 TracerProvider、SpanProcessors 和 SpanExporters
registerInstrumentations({
  instrumentations: [new FooInstrumentation(), new BarInstrumentation()],
});
```

对于选择使用低层 API 而非 `registerInstrumentations` 的高级用户，请确保插桩使用了正确的 tracer provider，并在适当时调用 `enable()`。

### 在 require 之前启用

所有插桩都要求先启用它们，然后才 require 被插桩的包。**一个常见错误就是在启用插桩库之前就 require 了相关包**。

下面是一个**错误**示例：

```js
import { NodeTracerProvider } from '@opentelemetry/sdk-trace-node';
import { registerInstrumentations } from '@opentelemetry/instrumentation';
import { HttpInstrumentation } from '@opentelemetry/instrumentation-http';
import {
  SimpleSpanProcessor,
  ConsoleSpanExporter,
} from '@opentelemetry/sdk-trace-base';
import http from 'http'; // ⇐ 错误——此时插桩尚未注册
const provider = new NodeTracerProvider();
provider.addSpanProcessor(new SimpleSpanProcessor(new ConsoleSpanExporter()));
provider.register();
registerInstrumentations({ instrumentations: [new HttpInstrumentation()] });
// 使用 http 的应用代码
```

大多数情况下，插桩代码与应用代码位于不同文件或包中，因此这种问题不易发现。某些框架（如 serverless）会在插桩代码有机会运行之前就导入包，这点很容易被忽略。

要诊断此问题，请启用日志并确认你看到了插桩库被加载的记录，例如：

```nocode
@opentelemetry/instrumentation-http Applying patch for https@12.22.9
```

如果看不到，很可能是你的自动插桩库没有被应用。

### 库配置

某些自动插桩库包含自定义配置，用于控制**何时跳过插桩**。例如 HTTP 插桩有 `ignoreIncomingRequestHook` 和 `requireParentforOutgoingSpans` 等选项。

在某些情况下，某些库**默认不插桩**，你必须显式 opt-in 才能获得 span。例如 `ioredis` 插桩需要配置 `requireParentSpan = true` 才会为没有父 span 的内部操作创建 span。

如果你看不到某个库的 span，或许需要调整配置让它们出现。

### 被插桩库的版本

自动插桩库通常并不支持其目标库的所有版本。如果你使用的版本太旧或非常新，可能不被支持，因而不会创建 span。

请查阅所用插桩库的文档，确认你的版本是否兼容。这些信息通常在插桩库的 README 中，例如参见 [Redis README][]。

[Redis readme]:
  https://www.npmjs.com/package/@opentelemetry/instrumentation-redis

## 非记录（Non-Recording）和未采样（Non-Sampled）的 Span

应用中创建的 span 并不都会被导出。Span 可能被标记为“Not Sampled”或“Non-Recorded”，此时你不会在后端看到它们。

要排除这类问题，可以挂一个“debug span processor”，它只打印采样决策。如果控制台打印出 `span sampled: false`，请继续阅读本节。

```js
import { NodeTracerProvider } from '@opentelemetry/sdk-trace-node';
import { ReadableSpan } from '@opentelemetry/sdk-trace-base';
import { trace, Span, Context, TraceFlags } from '@opentelemetry/api';
const provider = new NodeTracerProvider();
provider.addSpanProcessor({
  forceFlush: async () => {},
  onStart: (_span: Span, _parentContext: Context) => {},
  onEnd: (span: ReadableSpan) => {
    const sampled = !!(span.spanContext().traceFlags & TraceFlags.SAMPLED);
    console.log(`span sampled: ${sampled}`);
  },
  shutdown: async () => {},
});
provider.register();
```

### NoopTracerProvider

如果你没有创建并注册一个有效的 TracerProvider，应用会使用默认的 TracerProvider，它会把所有 span 都作为 NonRecordingSpan 启动。

你需要在应用中尽可能早的位置加入类似下面的代码：

```js
import { NodeTracerProvider } from '@opentelemetry/sdk-trace-node';
import {
  ConsoleSpanExporter,
  SimpleSpanProcessor,
} from '@opentelemetry/sdk-trace-base';
const provider = new NodeTracerProvider();
provider.addSpanProcessor(new SimpleSpanProcessor(new ConsoleSpanExporter()));
provider.register();
```

### 远端采样决策

默认的采样行为（也是一种常见做法）是每个 span 从其父 span 继承采样决策。如果调用你服务的组件**配置为不采样**，那么你的服务也**不会看到 span**。

示例包括：

- API 网关可能配置了采样逻辑，或干脆关闭了追踪，这会影响所有下游追踪（包括你那本该被采样的无辜服务）。
- 调用你服务的外部用户也可能被插桩，并得出自己的采样决策（你无法控制）。这些采样决策随后会传播到你的服务并对其产生影响。
- 系统中的其他服务会根据自身需要和视角得出采样决策。很容易出现这样的情况：你把上游服务的某个不感兴趣端点配置为不采样，却没意识到它下游调用了一个非常重要、确实需要采样的端点。

> 💡 **译注**：这里的传播依赖 Context Propagation。上游在请求头中带上的 `sampled` 标志会被下游 SDK 读取，从而影响下游是否真正生成可导出的 Span。

### 本地采样器

你可以配置本地采样器，对某些 span 采样、对某些不采样。如果配置是很久以前由他人写的，或者复杂/不直观，那么 span 理所当然不会被采样和导出，这点很容易被忽略。

## 导出问题

有可能服务正在生成 span，但由于某些原因未能正确导出到后端，或在 Collector 中被抛出异常。

要排除导出问题，尝试添加 ConsoleExporter。如果你看到 span 导出到了控制台却没出现在后端，请继续阅读本节。

```js
import { NodeTracerProvider } from '@opentelemetry/sdk-trace-node';
import {
  ConsoleSpanExporter,
  SimpleSpanProcessor,
} from '@opentelemetry/sdk-trace-base';
const provider = new NodeTracerProvider();
provider.addSpanProcessor(new SimpleSpanProcessor(new ConsoleSpanExporter()));
provider.register();
```

### 配置 Exporter

你的服务应包含类似下面的 span 导出代码：

```js
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-proto';
// 创建 TracerProvider
const exporter = new OTLPTraceExporter();
provider.addSpanProcessor(new BatchSpanProcessor(exporter));
```

这里我用了 `@opentelemetry/exporter-trace-otlp-proto`，但也有其他 exporter 可选，每个都有若干配置选项。某个选项配置错误会导致导出失败，而默认情况下错误会被静默忽略。

下面几小节介绍几种常见的配置错误。

### OTLP exporter

- **格式**——OTLP 支持 `http/json`、`http/proto` 和 `grpc` 格式。你需要选择与你 OTLP collector 所支持格式匹配的 exporter 包。
- **路径**——如果你设置了 HTTP collector 端点（通过代码配置或环境变量），**必须同时设置路径**：`http://my-collector-host:4318/v1/traces`。如果忘记路径，导出会失败。在 gRPC 中则**不能**加路径：`grpc://localhost:4317`。一开始很容易搞混。
- **安全连接**——检查你的 collector 是否需要安全或非安全连接。HTTP 由 URL scheme 决定（`http:` / `https:`）。gRPC 中 scheme 不起作用，连接安全性完全由 credentials 参数决定：`grpc.credentials.createSsl()`、`grpc.credentials.createInsecure()` 等。HTTP 和 gRPC 的默认安全级别都是**非安全**。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）支持基于 HTTP 和 gRPC 的多种编码格式；4317 是 gRPC 默认端口，4318 是 HTTP 默认端口。

### Jaeger Exporter

Jaeger exporter 可以工作在“Agent”模式（基于 UDP）或“Collector”模式（基于 TCP）。决定使用哪种模式的逻辑有点绕，也缺乏文档。如果你在 exporter 配置中传入 `endpoint` 参数，或设置了 `OTEL_EXPORTER_JAEGER_ENDPOINT` 环境变量，exporter 会使用“Collector”HTTP sender；否则它会以“Agent”模式用 UDP sender 发往 `param` 中配置的 `host`，或 `OTEL_EXPORTER_JAEGER_AGENT_HOST`，或 `localhost:6832`。

### 设置厂商凭据

如果你使用厂商作为追踪后端，可能需要添加认证头等额外信息。例如，向 Aspecto 发送 trace 时，需要把 Aspecto token 作为 Authorization 头加入：

```js
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-proto';
// 创建 TracerProvider
const exporter = new OTLPTraceExporter({
  url: 'https://otelcol.aspecto.io/v1/trace',
  headers: {
    Authorization: 'YOUR_API_KEY_HERE',
  },
});
provider.addSpanProcessor(new BatchSpanProcessor(exporter));
```

如果未应用，你将无法在厂商账户中看到任何数据。

### Flush 与 Shutdown

当服务关闭或 lambda 函数结束时，可能并非所有 span 都已成功导出到 collector。你需要调用 tracer provider 的 shutdown 函数并 await 返回的 promise，以确保所有数据都已发送。

```js
import { NodeTracerProvider } from '@opentelemetry/sdk-trace-node';
const provider = new NodeTracerProvider();
provider.register();
// 当你终止服务时，调用 provider 的 shutdown：
provider.shutdown();
```

## 包版本兼容性

某些问题可能源于 SDK 与插桩库版本不兼容或过旧。

### SDK 版本

建议检查你的 SDK 和 API 包不至过旧且彼此兼容。`npm install` 时确保没有任何 peer dependency 警告。

### 其他 APM 库

OpenTelemetry 不保证与其他通过 monkey patching 实现魔法的 APM 库兼容。如果你安装了这类包，尝试移除或禁用，看看问题是否消失。

## 接下来？

### 获取帮助

如果上述方法都没解决你的问题，你可以在以下渠道寻求帮助：

- CNCF `#otel-js` [Slack 频道](https://cloud-native.slack.com/archives/C01NL1GRPQR)
- CNCF `#opentelemetry-bootcamp` [Slack 频道](https://cloud-native.slack.com/messages/opentelemetry-bootcamp)
- GitHub [讨论页](https://github.com/open-telemetry/opentelemetry-js/discussions)

### 资源

- [Opentelemetry-js GitHub 仓库](https://github.com/open-telemetry/opentelemetry-js)
- [OpenTelemetry Bootcamp](https://www.aspecto.io/opentelemetry-bootcamp/)
- [OpenTelemetry 文档](https://opentelemetry.io/docs/)

### 我该使用厂商方案吗？

另一种选择是使用厂商的 OpenTelemetry 发行版。这些发行版能为你节省时间和精力：

- 技术支持
- 为常见和高级用户预配置了常用功能
- 跟进最新 OpenTelemetry 版本
- 实现最佳实践，避免上述坑

OpenTelemetry 厂商列表见 [Vendors](https://opentelemetry.io/ecosystem/vendors/)。

_本文的一个版本[最初发布](originally posted)在 Aspecto 博客上。_

[originally posted]: <https://www.aspecto.io/blog/checklist-for-troubleshooting-opentelemetry-nodejs-tracing-issues>

---

## 总结

**关键结论**

- 排查的第一步是启用 OpenTelemetry 的诊断日志（DiagConsoleLogger），大多数 SDK 问题在启用日志后都能轻松发现
- Remote Sampling：继承父 span 的采样决策（默认行为），上游服务的采样决策会影响下游
- OpenTelemetry JS 默认不输出任何日志，启用诊断日志是排查问题的第一步

**行文脉络**

- 前提条件
- 自动插桩库
- 非记录（Non-Recording）和未采样（Non-Sampled）的 Span
- 导出问题
- 包版本兼容性
- 接下来？

*（本段由正文结构与核心要点自动整理。）*
