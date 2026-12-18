# 集成 Deno 与 Grafana Cloud：零改动代码观测你的 JavaScript 项目

> 原文标题：Integrating Deno and Grafana Cloud: How to observe your JavaScript project with zero added code
> 原文链接：https://grafana.com/blog/integrating-deno-and-grafana-cloud-how-to-observe-your-javascript-project-with-zero-added-code/
> 发布日期：2025-08-15

---


## 核心要点

- 例如，任何 web 服务器的一种常见配置是：测量返回 500 状态码的请求比例，并在该比例超过 1% 时告警
- 比如，从下面的日志里我们能看出是 book 1 还是 book 2 的 name 字段为 null 吗？
- 结果，缺 name 的是 book 1！
- Deno 原生支持 TypeScript 与 Web 标准 API，并自带格式化器、linter、测试运行器等等，所以你可以跳过拼装工具链，直接开始写代码！
- Deno 还包含对监控 metrics、logs 与 traces 的内置 OpenTelemetry 支持

## 导读

*Andy Jiang 是一位有近 10 年经验的 JavaScript 工程师。他热衷于让 JavaScript 与 TypeScript 更好用。他目前在 Deno 担任产品营销经理。工作之外，Andy 喜欢做饭、写作和打网球。*（全文分 7 个小节展开。）

---

可观测性对现代应用至关重要。metrics、logs 与 traces 让你能排查生产问题、监控性能、理解使用模式。但在实践中，给 JavaScript 服务——无论是 Node.js 还是 Deno——加上可观测性，意味着要处理 SDK、手工为代码插桩，或者部署第三方 agent。

如果你能跳过这一切呢？

本文中，我们将探索如何用 Deno 与 Grafana Cloud 做到这一点。我们会走一遍如何把 Deno 与 Grafana Cloud 配起来，以及如何按请求过滤日志、为分布式系统配置追踪、获得内置 metrics 来观测你的 JavaScript 项目。注意：本文的代码可以在[这个 GitHub 仓库](https://github.com/lambtron/deno-grafana-example)中找到。

## 无需插桩的可观测性

[Deno](https://deno.com) 是 Node 的精神继任者，一个现代、开源、零配置的 JavaScript 与 TypeScript 工具链。Deno 原生支持 TypeScript 与 Web 标准 API，并自带[格式化器](https://docs.deno.com/runtime/reference/cli/fmt/)、[linter](https://docs.deno.com/runtime/reference/cli/lint/)、[测试运行器](https://docs.deno.com/runtime/reference/cli/test/)等等，所以你可以跳过拼装工具链，直接开始写代码！

Deno 还包含对监控 metrics、logs 与 traces 的[内置 OpenTelemetry 支持](https://docs.deno.com/runtime/fundamentals/open_telemetry/)。事实上，Deno 自动对 `console.log`、`Deno.serve`、`node:http` 和 `fetch` 这类 API 实现了可观测性，所以你无需任何额外工作就能拿到遥测数据。你也可以用 Deno 运行 Node.js 后端，从而自动为你的 Node 项目启用可观测性。

你可以用下面的命令安装 Deno：

```bash
curl -fsSL https://deno.land/install.sh | sh
```

要确认 Deno 安装正确，可以运行：

```bash
deno -v
deno 2.4.3
```

很好！现在 Deno 装好了，我们先绕一小段路，搭一个 collector 服务把所有遥测数据路由到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=integrating-deno-and-grafana-cloud-how-to-observe-your-javascript-project-with-zero-added-code&plcmt=in-text)。

## 配置 Grafana Cloud

我们会用 Docker 容器来运行 [OpenTelemetry collector](https://opentelemetry.io/docs/collector/)，它负责接收遥测数据。在一个 `Dockerfile` 里，我们从 `otel/opentelemetry-collector-contrib:latest` 拉取镜像，把必要的配置文件拷进容器，并设置容器启动时运行的默认命令：

```dockerfile
FROM otel/opentelemetry-collector-contrib:latest

COPY otel-collector.yml /otel-config.yml

CMD ["--config", "/otel-config.yml"]
```

接下来，[创建一个免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，它会给你一个 Grafana Cloud stack。点击 **Details**，找到 **OpenTelemetry**，然后点击 **Configure**。这个页面会提供 **OTLP Endpoint**、**Instance ID** 与 **Password / API token**，配置 collector 时你会用到它们。

最后，在 `otel-collector.yml` 文件里，我们用上面那些信息定义遥测数据应如何导出到 Grafana Cloud：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

exporters:
  otlphttp/grafana_cloud:
    endpoint: $_YOUR_GRAFANA_OTLP_ENDPOINT
    auth:
      authenticator: basicauth/grafana_cloud

extensions:
  basicauth/grafana_cloud:
    client_auth:
      username: $_YOUR_INSTANCE_ID
      password: $_YOUR_API_TOKEN

processors:
  batch:

service:
  extensions: [basicauth/grafana_cloud]
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlphttp/grafana_cloud]
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlphttp/grafana_cloud]
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlphttp/grafana_cloud]
```

注意你需要填入自己的 `$_YOUR_GRAFANA_OTLP_ENDPOINT`、`$_YOUR_INSTANCE_ID` 与 `$_YOUR_API_TOKEN`。

现在你可以构建并运行 collector 的 Docker 实例，开始收集遥测数据了：

```bash
docker build -t otel-collector . && docker run -p 4317:4317 -p 4318:4318 otel-collector
```

*关于如何配置 Grafana Cloud 与 Deno 的更多信息，请参考[我们的文档](https://docs.deno.com/examples/grafana_tutorial/)。*

## 按请求过滤日志

我们用这个示例项目：[一个简单的 Express API 服务器](https://github.com/lambtron/deno-grafana-example)。

许多工程师会把 `console.log` 当作最简单的调试方式。但单独的这些日志可能很嘈杂。比如，从下面的日志里我们能看出是 book 1 还是 book 2 的 `name` 字段为 `null` 吗？

```
[http] GET /api/book/1
[http] GET /api/book/2
[db] SELECT * FROM books WHERE id = 1
[db] SELECT * FROM books WHERE id = 2
error: Uncaught (in promise) PostgresError: 'name' column is null
  throw new PostgresError(`'name' column is null`);

    at query (file:///tmp/main.ts:29:9)
    at queryBook (file:///tmp/main.ts:25:3)
    at handleRequest (file:///tmp/main.ts:21:3)
    at file:///tmp/main.ts:18:1
```

没有上下文就很难判断，因为这些日志来自两个并行交织的请求。

不过，如果我们把每条日志与它所属的请求关联起来，就能找到答案：

```
[req:1] [http] GET /api/book/1
[req:2] [http] GET /api/book/2
[req:1] [db] SELECT * FROM books WHERE id = 1
[req:2] [db] SELECT * FROM books WHERE id = 2
[req:1] error: Uncaught (in promise) PostgresError: 'name' column is null
  throw new PostgresError(`'name' column is null`);

    at query (file:///tmp/main.ts:29:9)
    at queryBook (file:///tmp/main.ts:25:3)
    at handleRequest (file:///tmp/main.ts:21:3)
    at file:///tmp/main.ts:18:1
```

结果，缺 `name` 的是 book 1！

但调整日志去包含一个唯一的请求 ID，维护和扩展起来都很麻烦：

```diff
 app.get("/api/book/:id", async (req, res) => {
+  const requestId = Math.random();
+  console.log(`[req:${requestId}] [http] GET /api/book/${req.params.id}`);
-  console.log(`[http] GET /api/book/${req.params.id}`);
   const id = req.params.id;
   const book = await getBookFromDatabase(requestId, id);
   res.send(book);
 });

+ async function getBookFromDatabase(requestId: number, bookId: string) {
+   console.log(`[req:${requestId}] [db] getBookFromDatabase ${bookId}`);
-   console.log(`[db] getBookFromDatabase ${bookId}`);
    const book = books.get(bookId);
    if (book === undefined) throw new Error("No book found.");
    if (!book.author) throw new Error("Book is missing author.");
    return book;
  },
```

Deno 内置的 OpenTelemetry 支持会自动把 `console.log` 与调用它的那个请求关联起来。只需用 `OTEL_DENO=true` 启动 Deno 服务器：

```bash
OTEL_DENO=true deno -NRE server.js
```

## 按请求连接 span 与 trace

Span 与 trace 帮助回答生产环境异常的**是谁、什么、何时、持续多久**。无需任何额外代码插桩，Deno 会自动为每个入站与出站 HTTP 请求创建一个 span（包括 `fetch`、`Deno.serve` 与 `node:http`）：

这条 trace 展示了一个 GET 请求，它触发了一次授权检查，以及两次数据库查询。

为了让后续的 span 在 trace 中正确地嵌套在其父操作之下，我们可以加一些代码，为每个操作分配一个 span ID，并把该值作为父 span ID（Parent Span ID）传给它的子操作。

为了让这件事更简单，这里有一个工具函数 `withSpan`，它包裹 OpenTelemetry API 的 `startActiveSpan`，并处理 span 的生命周期——包括设置状态码与记录异常：

```typescript
import { Span, SpanStatusCode, trace } from "@opentelemetry/api";

const tracer = trace.getTracer("api");

export function withSpan<Args extends unknown[], T>(
  name: string,
  cb: (span: Span, ...args: Args) => Promise<T>,
): (...args: Args) => Promise<T> {
  return (...args) => {
    return tracer.startActiveSpan(name, async (span) => {
      try {
        return await cb(span, ...args);
      } catch (err) {
        span.setStatus({ code: SpanStatusCode.ERROR, message: String(err) });
        span.recordException(err as Error);
        throw err;
      } finally {
        span.end();
      }
    });
  };
}
```

现在这个工具函数可以包裹我们的 `getBookFromDatabase` 函数，为它提供正确的 span 上下文：

```typescript
import { withSpan } from "./utils.ts";

export const getBookFromDatabase = withSpan(
  "getBookFromDatabase",
  async function getBookFromDatabase(span, bookId: string) {
    span.setAttribute("book_id", bookId);
    console.log(`[db] getBookFromDatabase ${bookId}`);
    await new Promise((resolve) => setTimeout(resolve, 300));
    const book = books.get(bookId);
    if (book === undefined) throw new Error("No book found.");
    if (!book.author) throw new Error("Book is missing author.");
    return book;
  },
);
```

现在当我们再向 API 发一个请求并查看它的 trace 时，就能看到新的 `getBookFromDatabase` 作为嵌套 span 出现在父 HTTP trace 之下：

## 分布式追踪变得简单

但如果单个请求必须穿过多个微服务或边缘函数呢？分布式系统中的追踪也是可行的，但需要在发起请求时把"父操作"的上下文（即触发整组操作的那个操作）从一个服务传到另一个服务。

你可以自己实现这套逻辑，手动把 header 注入请求。下面是一个"感知 trace"的 `fetch` 示例：

```typescript
import { trace } from "npm:@opentelemetry/api";

export function fetchWithTrace(req: Request): Promise<Response> {
  const span = trace.getActiveSpan();
  if (!span) return fetch(req);
  const spanContext = span.spanContext();
  const traceparent = `00-${spanContext.traceId}-${spanContext.spanId}-01`;
  req.headers.set("traceparent", traceparent);
  return fetch(req);
}

// every call to `fetch` now needs to be replaced with `fetchWithTrace`
const resp = await fetchWithTrace(new Request("<https://example.com>"));
```

但这还没完——在接收端，你还需要读回 `traceparent` header，并用它创建一个新的 span。总的来说，这很繁琐、容易出错、难以维护。

用 Deno 和它内置的 OTel 支持可以跳过这一切。Deno 会自动在服务之间传播追踪信息：往出站请求里注入追踪信息，并从入站请求里读取追踪信息。

我们看个例子。我们运行一个新脚本，它只是用 `fetch` 调用 API 服务器：

```typescript
const resp = await fetch("<https://localhost:8000/api/book/1>");
const book = await resp.json();
console.log(book);
```

我们用 Deno 和 OTel 来运行它：

```bash
$ deno run -A --unstable-otel main.ts
{ id: "1", title: "The Great Gatsby", author: "F. Scott Fitzgerald" }
```

在 Grafana Cloud 里，我们可以看到最新的 trace 带有一个新的 service 名：

点开它，会看到三个 span：

Deno 自动跨两个服务跟踪了同一条 trace。对于更复杂的微服务架构，你可以想象 span 会在多个服务之间形成深深的嵌套。

## 内置 metrics

Metrics 是提醒你**何时**该去调查问题的好手段。它们是聚合数据，展示某件事发生的频繁程度。例如，任何 web 服务器的一种常见配置是：测量返回 500 状态码的请求比例，并在该比例超过 1% 时告警。

如果你想要更多关于程序健康状况的上下文，Deno 还会自动收集 [V8 的 metrics](https://opentelemetry.io/docs/specs/semconv/runtime/v8js-metrics/)，让你能监控 `v8js_memory_heap_size_bytes` 与垃圾回收耗时之类的指标。

## 下一步

Deno 开箱提供的遥测数据是一个强大的基础。零成本地，你的服务就在 metrics、logs 与 traces 中可见了，而且它们都在 Grafana Cloud 里统一且可搜索。从这里出发，你可以用自定义 span、event 或领域专属指标来扩展你的可观测性。

想了解更多，可以参考 [Deno 的 OpenTelemetry 文档](https://docs.deno.com/runtime/fundamentals/open_telemetry/)、[这份配置 Deno 与 Grafana 的分步教程](https://docs.deno.com/examples/grafana_tutorial/)，以及 [Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt)。

---

下图示意本文的完整链路：

```
   ┌──────────────────────────────┐
   │  Deno 运行时                  │
   │                              │
   │  console.log   ──┐           │
   │  Deno.serve    ──┤ 内置 OTel │
   │  node:http     ──┤ 自动插桩   │
   │  fetch         ──┘           │
   │                              │
   │  自动做三件事：               │
   │  ① 每个请求一个 span          │
   │  ② 日志自动带上 trace/span ID │
   │  ③ 出站请求注入 traceparent   │
   └──────────────┬───────────────┘
                  │ OTLP (4317 gRPC / 4318 HTTP)
                  ▼
   ┌──────────────────────────────┐
   │  otel-collector（Docker）     │
   │  receiver → batch → exporter  │
   │  + basicauth/grafana_cloud    │
   └──────────────┬───────────────┘
                  │ OTLP + Basic Auth
                  │ (Instance ID / Token)
                  ▼
   ┌──────────────────────────────┐
   │  Grafana Cloud               │
   │  Mimir(metrics) Loki(logs)   │
   │  Tempo(traces)               │
   └──────────────────────────────┘
```

> 💡 **译注**：**"零改动代码"这句话要精确理解：不是"零代码"，而是"零*业务*代码改动"**。Deno 内置的 OTel 支持在运行时层面拦截了 `console.log`、`Deno.serve`、`node:http`、`fetch` 这几个入口，所以 HTTP 的进出、日志的归属、跨服务的 context 传播都免费拿到。但你能拿到的东西也就止于此：**`getBookFromDatabase` 这类业务函数、Redis 命令、Kafka 生产消费、gRPC 调用，运行时是看不见的**。文章里 `withSpan` 那一段就是在补这个缺口——手工包一层，才能让数据库调用出现在 trace 里，并带上 `book_id` 这类属性。所以正确的预期是：**自动插桩给你覆盖率 20% 的骨架，剩下 80% 的价值要靠手工插桩**。

> 💡 **译注**：**`OTEL_DENO=true` 这个环境变量的设计思路值得注意**。它遵循了 OpenTelemetry 的通用约定（其他语言里叫 `OTEL_SDK_DISABLED`、`OTEL_TRACES_EXPORTER` 等），用环境变量控制 SDK 的开启与导出目标——**这意味着你可以在开发环境关掉它，在生产环境打开，而不用改一行业务代码**。这是可观测性落地时非常重要的一条实践：**插桩的开销与目标配置应该由部署环境决定，而不是写死在代码里**。同理，`--unstable-otel` 这个 flag 出现在后面的 `deno run` 里，说明 OTel 支持在当时还不是稳定特性，生产使用前值得确认当前版本的稳定状态。

> 💡 **译注**：**"按请求过滤日志"那两段日志对比，是全文最有教学价值的部分，也是很多人真正踩过的坑**。注意它的微妙之处：日志的顺序看起来完全正常（先 GET 1、再 GET 2、再两条 SQL、最后报错），但**报错到底属于哪个请求，从文本上根本无从判断**——因为两个请求的日志交织在同一个 stdout 里，而 `console.log` 的输出顺序反映的是"谁先写到标准输出"，不是"谁先发生"。这就是为什么多线程/异步服务里的日志必须带上下文标识。手工做（加 `requestId` 参数一路往下传）的问题文中说得很准："维护和扩展起来都很麻烦"——它污染了每个函数的签名，而且漏传一个就断链。**这正是 OpenTelemetry context propagation 要解决的核心问题**，也是为什么"trace ID 自动出现在日志里"这件事看似平淡、实则价值巨大。

> 💡 **译注**：**`traceparent` 那一节解释了 W3C Trace Context 的实际格式**：`00-<traceId>-<spanId>-01`。拆开看：`00` 是版本号，`traceId` 是 32 位十六进制（全链路唯一、所有服务共享），`spanId` 是 16 位十六进制（当前这一步），最后的 `01` 是 flags（`01` 表示"已采样"）。理解这个结构能解答一个常见疑惑：**为什么跨服务的 trace 会"断"**——最常见的原因就是中间某一跳没把头透传下去。典型场景：你用了自研的 HTTP 客户端、消息队列、或者某个中间件重写了 header，`traceparent` 就丢了。**排查 trace 断链时，第一件事永远是检查每一跳的请求头。**

> 💡 **译注**：**"内置 metrics"一节提到的 `v8js_memory_heap_size_bytes` 属于 Semantic Conventions 里的 runtime metrics**。这类指标的价值在于它们**是标准化的**：不管你是 Node、Deno 还是 Bun，只要遵循 SemConv，`v8js_memory_heap_size_bytes` 的含义与单位就一致，dashboard 和告警规则可以复用。这解释了为什么值得关注 SemConv ——它看起来只是一堆命名规范，实际作用是**让"跨语言、跨团队的观测数据可比较"**。反例是自定义指标名满天飞：`heap_used`、`jvm_memory_used`、`mem_used_bytes` 各写一套，最后没人能跨服务做聚合。

> 💡 **译注**：**文末"Deno 开箱提供的遥测数据是一个强大的基础"这句是全文最诚实的一句**，值得展开。它承认了自动插桩的天花板：你拿到的是"服务在收什么请求、发什么请求、打什么日志"，而不是"业务在做什么"。文章自己列的延伸方向是"custom spans、events 或 domain-specific metrics"——也就是**要把业务语义编码进遥测**。举个具体的：这个示例 API 里，一次 `GET /api/book/1` 的 HTTP span 只告诉你"这个端点花了 350ms"，但加上 `book_id` 属性（文中 `withSpan` 里那一行）之后，你就能回答"哪本书的查询最慢"。**从"端点级"到"实体级"的这一步，正是可观测性能否真正用于业务排障的分水岭。**

---

## 总结

**关键结论**

- 例如，任何 web 服务器的一种常见配置是：测量返回 500 状态码的请求比例，并在该比例超过 1% 时告警
- 比如，从下面的日志里我们能看出是 book 1 还是 book 2 的 name 字段为 null 吗？
- 结果，缺 name 的是 book 1！

**行文脉络**

- 无需插桩的可观测性
- 配置 Grafana Cloud
- 按请求过滤日志
- 按请求连接 span 与 trace
- 分布式追踪变得简单
- 内置 metrics
- 下一步

*（本段由正文结构与核心要点自动整理。）*
