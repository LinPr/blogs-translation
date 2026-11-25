# JavaScript 库插桩

> 原文: https://opentelemetry.io/docs/languages/js/libraries/

## 概述

在使用第三方库和框架构建应用程序时，您可以避免手动向这些依赖项添加追踪、日志和指标。许多库要么原生支持 OpenTelemetry，要么由社区插桩包覆盖。

---

## 原生支持 OpenTelemetry 的库

部分库内置了 OpenTelemetry 支持。一旦您完成 OTel SDK 的设置，遥测数据就会自动流动——尽管可能还需要额外的库特定配置。

具有原生支持的示例：

- **Next.js** — https://nextjs.org/docs/app/building-your-application/optimizing/open-telemetry
- **SvelteKit** — https://svelte.dev/docs/kit/observability

如果您了解某个具有原生 OTel 集成的 JS 库，欢迎在 opentelemetry.io 的 GitHub 仓库中提交 issue 进行贡献。

---

## 插桩库

对于没有内置支持的库，您可以使用单独的插桩包来自动生成遥测数据。例如，Express 插桩库"将根据入站 HTTP 请求自动创建 span"。

> **重要提示：** 本文档假设编译后的应用程序以 CommonJS 格式运行。如果使用 ESM，则必须添加 ESM 支持文档中描述的 loader hook。

---

### 安装

根据需要安装各个包：

```sh
npm install --save @opentelemetry/instrumentation-http @opentelemetry/instrumentation-express
```

或者使用捆绑了所有 Node.js 或浏览器插桩的元包（metapackage）：

```sh
# Node.js
npm install --save @opentelemetry/auto-instrumentations-node

# Browser（浏览器）
npm install --save @opentelemetry/auto-instrumentations-web
```

> **注意：** 使用元包很方便，但会增加依赖图的大小。当您明确知道需要什么时，建议优先使用单独的包。

---

### 注册

安装后，需要向 NodeSDK 注册插桩。使用自动插桩元包的示例（TypeScript）：

```typescript
/*instrumentation.ts*/
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';

const sdk = new NodeSDK({
  // 注册所有插桩包
  instrumentations: [getNodeAutoInstrumentations()]
});

sdk.start()
```

CommonJS 的相同模式：

```javascript
/*instrumentation.js*/
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');

const sdk = new NodeSDK({
  instrumentations: [getNodeAutoInstrumentations()]
});
```

**禁用特定插桩**（例如，禁用文件系统插桩）：

```typescript
instrumentations: [
  getNodeAutoInstrumentations({
    '@opentelemetry/instrumentation-fs': {
      enabled: false,
    },
  }),
],
```

**仅使用选定的插桩库**（而非完整元包）：

```typescript
import { HttpInstrumentation } from "@opentelemetry/instrumentation-http";
import { ExpressInstrumentation } from "@opentelemetry/instrumentation-express";

const sdk = new NodeSDK({
  instrumentations: [
    // Express 插桩需要先对 HTTP 层进行插桩
    new HttpInstrumentation(),
    new ExpressInstrumentation(),
  ]
});
```

---

### 配置

各个库可能会暴露额外的配置选项。例如，Express 插桩支持忽略中间件或通过 `requestHook` 丰富 span：

```typescript
import { Span } from '@opentelemetry/api';
import { ATTR_HTTP_REQUEST_METHOD, ATTR_URL_FULL } from '@opentelemetry/semantic-conventions';
import { ExpressInstrumentation, ExpressLayerType, ExpressRequestInfo } from '@opentelemetry/instrumentation-express';

const expressInstrumentation = new ExpressInstrumentation({
  requestHook: function (span: Span, info: ExpressRequestInfo) {
    if (info.layerType === ExpressLayerType.REQUEST_HANDLER) {
      span.setAttribute(ATTR_HTTP_REQUEST_METHOD, info.request.method);
      span.setAttribute(ATTR_URL_FULL, info.request.baseUrl);
    }
  },
});
```

请查阅每个库自己的文档以了解其完整的配置选项。

---

### 查找可用的插桩库

所有可用 JS 插桩包的完整注册表位于：

`https://opentelemetry.io/ecosystem/registry/?language=js&component=instrumentation`

---

## 向您自己的库添加原生插桩

如果您维护一个库并希望直接添加 OTel 支持，文档指向三个资源：

1. **库概念页面** — 关于何时以及插桩什么内容的指南
2. **手动插桩文档** — 追踪、指标和日志的代码示例
3. **插桩实现指南**（GitHub：`opentelemetry-js-contrib/GUIDELINES.md`）— 面向 Node.js 和浏览器的 JS 特定最佳实践

---

## 创建自定义插桩库

当开箱即用的可观测性无法满足需求时，您可以构建一个插桩库，使用以下技术注入遥测调用：

- 包装接口（wrapping interfaces）
- 订阅库回调（subscribing to library callbacks）
- 将现有遥测数据映射到 OTel 模型

上述同一实现指南也涵盖了 Node.js 和浏览器目标的相关内容。
