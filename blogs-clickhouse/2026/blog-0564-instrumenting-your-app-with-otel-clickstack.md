# 用 OpenTelemetry 与 ClickStack 为 NextJS 应用埋点

> 原文标题：Instrumenting your NextJS application with OpenTelemetry and ClickStack
> 原文链接：https://clickhouse.com/blog/instrumenting-your-app-with-otel-clickstack
> 发布日期：2026-07-30

---

## 核心要点

- 以 ClickPy（1.8 万亿行、每周 150 万次查询的 NextJS 应用）为例，用 ClickStack 的浏览器 SDK 与 Node.js SDK 各写几行代码，就拿到了跨前后端的完整分布式 trace。
- 浏览器侧的关键是 `tracePropagationTargets`：它让浏览器请求带上 `traceparent` 头，从而与服务端 span 归入同一条 trace。
- 服务端开启 `advancedNetworkCapture` 后，连发往 ClickHouse 的 SQL 请求体都会被记录下来，这是后续按查询分析性能的前提。
- 想要更细的粒度就手写 span：ClickPy 在所有查询唯一的入口 `query()` 里包一层，记录 `db.response_time_ms`、`db.rows_returned` 与查询参数。
- 分析结果：`getPackageRanking` 平均耗时超过 4 秒，是页面上最贵的可视化；下载量与查询延迟之间只有弱相关，说明物化视图确实把「热门包更慢」这个直觉消掉了。
- ClickStack 同时支持 schema-on-write（ClickHouse 的 JSON 类型）与 schema-on-read，可以在查询时用 `splitByChar` / `JSONExtractString` 从原始字符串里解析字段。

## 导读

这篇是一份可照着做的埋点教程：目标应用是一个已经用 ClickHouse 做分析的 NextJS 站点，问题不是「要不要可观测性」，而是「怎么用最少的代码把应用数据和可观测数据放到同一张表里分析」。作者给出的路径是 ClickStack 的两个 SDK——浏览器端拿到会话回放与网络抓取，服务端拿到完整 HTTP 请求体（于是 SQL 也可观测），再用自定义 span 把查询与 UI 组件对应起来。后半段是这篇真正的价值所在：用 ClickHouse 的 SQL 直接回答「热门包是不是更慢」这类只有把两类数据 join 起来才能回答的问题。

---

## 为什么选 ClickStack

你已经在用 ClickHouse 支撑实时分析，这样的公司不在少数。ClickHouse 很快成了对外与对内分析的默认选择，支撑着一些[最大的面向用户的分析负载](https://clickhouse.com/user-stories?useCase=1)。传统数据仓库根本跟不上现代应用要求的并发与低延迟查询，这也是那么多公司转向 ClickHouse 的原因。

不过，让 ClickHouse 在分析上出色的那些特性——快速扫描、高压缩率、处理巨量数据的能力、以及应对高基数负载——同样让它非常适合 logs、traces 和 metrics。再加上开源许可、互操作性、对 OpenTelemetry 的原生支持（以及存储自有 wide events 的能力），你就有了一个扎实的可观测性底座。

「可观测性和分析不该住在两座孤岛上」这个想法不只我们有。正如 Sierra 的 Arup Malakar 在[他们最近的博客](https://clickhouse.com/blog/sierra-observability-analytics)里所说：

> 「如果我们不再把可观测性和分析看作两座不同的岛，而是同一个数据问题、由一个像 ClickHouse 这样优秀的计算引擎来驱动，那该多好。归根到底，这些全是数据，我们只是需要一种访问它的方式。」
>
> —— Arup Malakar，Sierra

随着我们[最近发布 ClickStack](https://clickhouse.com/blog/announcing-clickstack-in-clickhouse-cloud)，把你的实时分析与可观测性统一起来从未如此容易。只要用 ClickStack SDK 或任意一个 OpenTelemetry SDK 给应用埋点，就能立刻开始把应用数据与错误、性能指标、问题关联起来——全在同一处。

这篇文章会用一个实际例子展示这有多容易：给 [ClickPy](https://clickpy.clickhouse.com/) 埋点。这是一个由 ClickHouse 驱动的 NextJS 应用，数据量超过 1.8 万亿行，每周接收 150 万次以上查询。

## ClickPy

ClickPy 是我们已经运行了几年的项目，让用户可以探索 [PyPI](https://pypi.org/)——Python 生态的中心包仓库——的下载数据。PyPI 每天有近 20 亿次下载，是关于「开发者依赖哪些库」的丰富元数据来源。

数据集增长极其迅猛。上线几年后，主表现在存储了近 1.8 万亿行，代表 2016 年以来真实世界的大规模 Python 包下载。尽管体量如此，查询仍然保持亚秒级——展示了 ClickHouse 处理高吞吐、高并发负载的能力。

> 想深入了解 ClickPy 及其内部原理，我们推荐去年[突破 1 万亿行](https://clickhouse.com/blog/clickpy-one-trillion-rows)时发的那篇博客。

这个应用是一个直白的 React + Next.js 前端，几个页面，图表用 Apache ECharts，ClickHouse 查询由 Node.js 通过官方客户端发起。它采用 SSR/CSR 混合模型：首屏加载快，因为数据在服务端从 ClickHouse 取好后作为 props 传入；图表在客户端渲染以保证交互性和响应速度。得益于物化视图与合理的表选择，即使到了万亿行级别性能也撑得住——首屏快、图表响应快、实时探索顺畅。这种简单性让它容易埋点，同时又有足够多的活动部件来暴露真实问题、充当一个像样的示例；我们想看性能是否还有优化空间，以及某些包的属性是否会导致仪表盘加载变慢。

## 用 OTel 与 ClickStack 给 NextJS 埋点

ClickStack 把三样东西凑到一起：ClickHouse 作数据库，HyperDX 作界面，OpenTelemetry 作数据采集。就这些。三者合起来给你一套完整的可观测性栈，不必再在多个工具之间来回折腾。

![ClickStack 架构](https://clickhouse.com/uploads/clickstack_arch_7aea262e12.png)

对 ClickPy 这个场景，我们主要关注从应用里采集**sessions 与 traces**。sessions 可以回放用户的浏览器体验；traces 则来自应用两侧——我们托管在 Vercel 上的 Node.js 服务端代码，以及浏览器里运行的 React 前端。

埋点有几种选择。可以完全用原生 OpenTelemetry SDK 手工接起来，但 ClickStack 也提供了自己的 SDK 来改善开发体验。比如 Node.js SDK 内置异常捕获并且默认值合理，几行代码就能跑起来；前端侧，ClickStack JavaScript SDK 让在浏览器里采集 trace 变得简单，这些 trace 除了能带用户会话，还能与服务端关联起来，让我们可视化并回放用户体验。

![ClickStack 中的会话与 trace](https://clickhouse.com/uploads/2025_09_04_13_23_35_1bf80c88a1.png)

### 部署 ClickStack

在本地部署 ClickStack 最快的方式是用 all-in-one 镜像，它包含 ClickHouse、HyperDX 以及 OTel collector 端点：

```bash
docker run -p 8080:8080 -p 4317:4317 -p 4318:4318 docker.hyperdx.io/hyperdx/hyperdx-all-in-one
```

这样会在本地 8080 端口暴露 HyperDX。打开 [http://localhost:8080](http://localhost:8080) 创建用户，所有 source 都会自动创建好。

![登录 HyperDX](https://clickhouse.com/uploads/login_hyperdx_3c1c247744.png)

#### ClickHouse Cloud

对 ClickHouse Cloud 用户，[HyperDX 正处于私有预览](https://clickhouse.com/cloud/clickstack-private-preview)，可按需开通。HyperDX 可以为任意 service 启动——用户不需要创建账号，认证会自动处理。

![Cloud 中的 ClickStack](https://clickhouse.com/uploads/cloud_clickstack_a22ee815a1.gif)

在撰写本文时，Cloud 里还没有提供 ingestion 端点，所以用户需要在本地运行一个 OTel collector 来处理数据接入。下面这些命令可以帮你起步：

```bash
curl -O https://raw.githubusercontent.com/ClickHouse/clickhouse-docs/refs/heads/main/docs/use-cases/observability/clickstack/deployment/_snippets/otel-cloud-config.yaml

# modify to your cloud endpoint
export CLICKHOUSE_ENDPOINT=
export CLICKHOUSE_PASSWORD=
# optionally modify
export CLICKHOUSE_DATABASE=default

# osx
docker run --rm -it \
  -p 4317:4317 -p 4318:4318 \
  -e CLICKHOUSE_ENDPOINT=${CLICKHOUSE_ENDPOINT} \
  -e CLICKHOUSE_USER=default \
  -e CLICKHOUSE_PASSWORD=${CLICKHOUSE_PASSWORD} \
  -e CLICKHOUSE_DATABASE=${CLICKHOUSE_DATABASE} \
  --user 0:0 \
  -v "$(pwd)/otel-cloud-config.yaml":/etc/otel/config.yaml \
  -v /var/log:/var/log:ro \
  -v /private/var/log:/private/var/log:ro \
  otel/opentelemetry-collector-contrib:latest \
  --config /etc/otel/config.yaml
```

collector 部署好之后，回到 HyperDX 界面创建一个 trace source 和一个 session source。

![ClickStack sources](https://clickhouse.com/uploads/clickstack_sources_8ffbedf7f1.gif)

### 给浏览器埋点

我们的 [Next.js](https://clickhouse.com/docs/clickstack/ingesting-data/sdks/nextjs) 应用同时有客户端和服务端组件。客户端侧我们使用 ClickStack Browser SDK。你当然可以用原生 OpenTelemetry SDK（与 ClickStack 完全兼容），但 ClickStack JavaScript SDK 带来一个大优势：会话回放，外加内置的 console 与 HTTP 请求网络抓取，开个开关就行。

埋点只需要几行代码。先安装包：

```bash
npm install @hyperdx/browser
```

接下来，要在「应用启动时一定会加载」的位置初始化 SDK。在我们的例子里，ClickPy 会先展示一个 cookie 同意横幅——[加在 layout.js 里](https://github.com/ClickHouse/clickpy/blob/main/src/app/layout.js)。这是加初始化的理想位置：

```javascript
import HyperDX from '@hyperdx/browser';

HyperDX.init({
 url: process.env.NEXT_PUBLIC_OTEL_EXPORTER_OTLP_ENDPOINT || 'http://localhost:4318',
 apiKey: process.env.NEXT_PUBLIC_HYPERDX_API_KEY || '',
 service: 'clickpy-frontend',
 tracePropagationTargets: [
   /localhost:\d+/i,
   new RegExp(process.env.NEXT_PUBLIC_DOMAIN || 'localhost', 'i')
 ],
 consoleCapture: true,
 advancedNetworkCapture: true,
});
```

这里有几处值得注意：

* **Service name**——来自浏览器的 span 会被标记为 `clickpy-frontend`，便于和服务端生成的 span 区分。
* **OTLP endpoint**——默认把 trace 发给本地 OpenTelemetry collector（localhost:4318）。部署到 Vercel 这类平台时，我们通过 `NEXT_PUBLIC_OTEL_EXPORTER_OTLP_ENDPOINT` 环境变量设置它。
* **API key**——用本地 collector 且不开认证时不需要；但如果你用的是公网端点、把 ClickPy 部署在公开互联网上，就必须有。我们用 `NEXT_PUBLIC_HYPERDX_API_KEY` 处理。
* **Console + 网络抓取**——开启 `consoleCapture` 与 `advancedNetworkCapture` 后，[SDK 会自动记录 console 日志以及请求/响应细节（含 header 与 body）](https://clickhouse.com/docs/use-cases/observability/clickstack/sdks/browser)。
* **Trace 传播**——魔法就发生在这里。定义 `tracePropagationTargets` 之后，浏览器发往我们服务器的请求会带上 `traceparent` header。这意味着浏览器里生成的 span 与服务端为同一条 trace 生成的 span 被关联起来——于是我们拿到了**横跨前端与后端的完整分布式 trace**。

> OpenTelemetry 的 span 是一次带时长的操作，代表一个工作单元，比如一次 HTTP 请求或一次数据库查询，含其上下文与元数据。trace 是这些 span 的集合，合起来展示一个请求或工作流跨服务的端到端旅程。有了 trace 传播，客户端与服务端的 span（比如用户在某个包页面做筛选时）会被串进同一条 trace，给你一个完全连通的交互视图。在我们的场景里，一条 trace 就是用户在仪表盘页面打开或筛选某个 Python 包的过程，其中的 span 代表诸如「查询 ClickHouse」这样的工作单元。

> 💡 **译注**：`traceparent` 是 W3C Trace Context 规定的请求头，格式为 `00-{trace-id}-{span-id}-{flags}`。没有它，浏览器发起的 fetch 在服务端看来就是一条全新请求，服务端 SDK 只能起一条新 trace；带上它之后，服务端把同一个 trace-id 沿用下来，前端 span 自然成为根 span 的子节点。这也是为什么「只装两个 SDK」就能拿到端到端链路，前提却是必须显式配置 `tracePropagationTargets`——SDK 不会替你把所有外发请求都注入这个头，跨域目标要你自己列出来。

只做完这一步，ClickPy 的每次页面加载、用户交互和浏览器网络调用就都直接进到 ClickStack，随时可与服务端的 trace 和日志关联。

### 给 NodeJS 服务端埋点

服务端侧同样有几种选择：用 Node.js 的原生 OpenTelemetry、[Vercel 面向 Next.js 的 SDK](https://vercel.com/docs/otel)，或者 ClickStack Node.js SDK（完全兼容 OTel，并提供一些有用的默认值）。由于 ClickPy 跑在 Vercel 上，后两者最合逻辑。

这个例子我们用 ClickStack SDK，因为它开箱提供 HTTP 请求与响应的抓取。对 ClickPy 尤其有用：我们的服务端组件是通过 HTTP 向 ClickHouse 发查询的——也就是说请求体里就是那些我们想观测和分析的 SQL 查询。

同样需要安装对应的包：

```bash
npm add @hyperdx/node-opentelemetry
```

因为我们用的是较老版本的 NextJS（14），还需要开启 instrumentation hook。这只需要在 `next.config.js` 文件里打开对应的开关：

> 注意 NextJS 15 及以后的版本可以跳过这一步。

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  experimental: {
    instrumentationHook: true,
  },
};

module.exports = nextConfig;
```

开启后，在项目根目录（如果你的目录结构如此，则放在 `/src`）创建 `instrumentation.js` 并导出一个 `register` 函数来初始化 SDK，NextJS 会在服务端启动时调用它。

```javascript
// instrumentation.js
export async function register() {
  if (process.env.NEXT_RUNTIME === 'nodejs') {
    const { initSDK } = await import('@hyperdx/node-opentelemetry');
    initSDK({
      service: 'clickpy',
      // Auto-instruments Next.js + HTTP and captures headers/bodies
      advancedNetworkCapture: true,
      // You can add more instrumentations here if you need them later:
    });
  }
}
```

`service` 参数保证服务端 span 被标记为服务名 `clickpy`，一眼能看出它们来自后端。开启 `advancedNetworkCapture` 后，我们还会捕获完整的 HTTP 请求与响应，包括发往 ClickHouse 的 SQL 查询，从而对性能有更深的可见性。

进一步的 SDK 配置完全通过环境变量完成。我们设置了四个关键变量，直接写在 shell 里或 `.env.local` 文件里：

```bash
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
HYPERDX_API_KEY=38a8701c-3d72-49f8-8d96-aedaf77d0d55
OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_CLIENT_REQUEST=accept-encoding,host,traceparent,user-agent
OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST=accept-encoding,host,traceparent,user-agent
```

同样是配置 OTLP endpoint 和可选的 API key。两个 header 抓取变量指定客户端与服务端调用分别记录哪些请求头，确保像 `traceparent` 这样有用的上下文被保留，同时把 `authorization` 之类的敏感头排除在外。这里还有别的选项，如果用户需要[遮蔽请求或响应体](https://clickhouse.com/docs/use-cases/observability/clickstack/sdks/browser)、或限制响应头抓取，可以用它们。

### 扩展埋点

这些 SDK 开箱就提供丰富的埋点，但有时你需要更细的信息。在我们的例子里，我们想把查询直接关联到仪表盘上对应的可视化组件。每个组件都有名字和参数，所以我们也想把它们记下来。我们还想记录每次 ClickHouse 请求的完整耗时，以及返回的行数和任何查询设置。最简单的做法是在每个查询发起的位置创建一个自定义 span，在查询完成时结束它。由于 ClickPy 里所有查询都走同一个 [`query` 函数](https://github.com/ClickHouse/clickpy/blob/9f4b4bfd6fd9447f5988671904f50a1cf71e231b/src/utils/clickhouse.js#L766)，实现起来很直接。

```javascript
async function query(query_name, query, query_params) {
    const results = await clickhouse.query({
        query: query,
        query_params: query_params,
        format: 'JSONEachRow',
        clickhouse_settings: getQueryCustomSettings(query_name)
    })
    let query_link = `${process.env.NEXT_PUBLIC_QUERY_LINK_HOST || process.env.CLICKHOUSE_HOST}?query=${base64Encode(query)}`
    if (query_params != undefined) {
        const prefixedParams = Object.fromEntries(
            Object.entries(query_params)
                .filter(([, value]) => value !== undefined)
                .map(([key, value]) => [`param_${key}`, Array.isArray(value) ? `['${value.join("','")}']` : value])
        );
        query_link = `${query_link}&tab=results&${Object.entries(prefixedParams).map(([name, value]) => `${encodeURIComponent(name)}=${encodeURIComponent(value)}`).join('&')}`
    }
    return Promise.all([Promise.resolve(query_link), results.json()]);
}
```

要创建自定义 span，我们在 `query` 方法开始时于当前 OpenTelemetry trace 上调用 `startSpan`，在 ClickHouse 查询结束、函数返回之前用 `end()` 关闭它。中间我们采集统计信息，比如查询响应时间，作为 span 属性。下面是最相关的代码，完整函数见[这里](https://github.com/ClickHouse/clickpy/blob/9f4b4bfd6fd9447f5988671904f50a1cf71e231b/src/utils/clickhouse.js#L766-L826)。

```javascript
export async function query(query_name, query, query_params) {
  const span = tracer.startSpan(query_name, {
    attributes: {
      'db.system': 'clickhouse',
      // Add a short/obfuscated statement if you want. Full SQL can be large/PII.
      // 'db.statement': truncate(query),
      'db.parameters': truncate(safeJson(query_params ?? {})), // ← your params
    },
  });

  try {
    const start = performance.now();
    // run the query inside the span's context
    const results = await context.with(trace.setSpan(context.active(), span), () =>
      clickhouse.query({
        query,
        query_params,
        format: 'JSONEachRow',
        clickhouse_settings: getQueryCustomSettings(query_name),
      })
    );

    const data = await results.json(); // materialize rows to count
    const end = performance.now();
    // annotate outcome
    if (span.isRecording()) {
      span.setAttribute('db.response_time_ms', Math.round(end - start));
      span.setAttribute('db.rows_returned', Array.isArray(data) ? data.length : 0);
      // attach useful customs
      span.setAttribute('clickhouse.settings', truncate(safeJson(getQueryCustomSettings(query_name))));
    }

    span.setStatus({ code: SpanStatusCode.UNSET });
    span.end();
    return Promise.all([Promise.resolve(query_link), Promise.resolve(data)]);
  } catch (err) {
    if (span.isRecording()) {
      span.recordException(err);
      span.setStatus({ code: SpanStatusCode.ERROR, message: err?.message });
    }
    span.end();
    throw err;
  }
}
```

这段埋点的结果是：每次 ClickHouse 查询都会多出一个 span，它作为自动捕获的 `ClickHouse.query` span（记录 HTTP 请求与负载）的兄弟节点存在。

{{< figure src="/images/posts/clickhouse/blog-0564-instrumenting-your-app-with-otel-clickstack/01-flow.svg" caption="浏览器 SDK 与服务端 SDK 通过 traceparent 把同一次交互串成一条 trace，经 OTel collector 写入 ClickHouse，再由 HyperDX 回放会话、下钻 SQL span。" >}}

## 分析数据

ClickPy 埋好点之后，我们就可以采集并探索可观测性数据了。应用本身部署在 Vercel 上，公开地址是 [clickpy.clickhouse.com](https://clickpy.clickhouse.com)。部署到 Vercel 需要我们设置前面列出的那些环境变量。

为了接收遥测数据，我们跑了一个走 SSL 的 OpenTelemetry Collector 端点。ClickPy 公开实例的数据被写入我们在 [sql.clickhouse.com](https://sql.clickhouse.com) 公开 demo 集群里的 `otel_clickpy` 数据库——欢迎用你自己的 SQL 查询去探索它。你也可以在我们的公开 HyperDX 实例 [play-clickstack.clickhouse.com](https://play-clickstack.clickhouse.com) 上直接可视化这些数据。Trace 位于 `ClickPy Traces` source 下，会话回放位于 `ClickPy Sessions` 下。

举例来说，如果你打开 ClickPy，进到某个包页面，再按时间筛选，你的会话就会出现在我们的公开 HyperDX 实例里。你可以回放这次会话、查看每一个用户动作，并下钻到过程中生成的 trace 与 span。这既给了你用户流程的高层视图，也给了每一步性能的细粒度拆解——对调试、优化和理解真实使用情况都很有力。

![ClickPy trace](https://clickhouse.com/uploads/clickpy_trace_e29a5f059d.gif)

注意我们如何逐条检视每个 ClickHouse 查询，同时看到关联的可视化与（得益于自定义埋点）实际发出的查询：

![查询明细](https://clickhouse.com/uploads/clickpy_query_f34ceeb827.png)

会话回放帮我们调试单个用户的问题，但我们也可以退后一步，从更高层面看数据，发现模式、找出改善整体应用性能的办法。

ClickStack 的优势之一是灵活：它同时支持 **schema-on-write**（通过 ClickHouse 的 JSON 类型）与 **schema-on-read**。后者意味着我们可以在查询时用 ClickHouse 内置的字符串函数从原始字符串里解析出字段，这在「插入时并没有预处理一切」的情况下很好用。

用户每次导航到某个包页面，都会触发一个 `documentLoad` span。该 span 上的 `location.href` 属性包含包 URL。通过筛选 `SpanName: documentLoad`，并从 `location.href` 中提取包名，我们就能看到每个用户访问了哪些包。注意我们如何利用 ClickHouse 的 SQL 函数 [`splitByChar`](https://clickhouse.com/docs/sql-reference/functions/splitting-merging-functions#splitbychar) 从 URL 里解析出包名——相当于在读时构造 schema。

![搜索包](https://clickhouse.com/uploads/searching_packages_v2_d587ae5e3f.gif)

给每次 ClickHouse 查询的 span 打上对应可视化的名字之后，我们就能轻松跟踪并比较不同可视化随时间的性能。`db.response_time_ms` 让我们看到每个可视化类型的查询成本。下面我们把它按时间画出来，并按 SpanName（此处即可视化名字）分组。

![包排名](https://clickhouse.com/uploads/package_ranking_v3_ebfd4479d1.gif)

立刻可以看出 `getPackageRanking` 查询是最贵的，平均超过 4 秒。这个可视化想展示的是某个包按其总下载量在同类中的排名。

> 根据用户体验，我们本来就觉得这个查询最慢。尽管该可视化是异步加载的，但实证地展示出它相对页面上其他组件有多夸张之后，我们确实启动了一些优化工作。

再看每个可视化随时间的性能，我们还会看到其他可视化出现一些剧烈的延迟尖峰。看可视化类型，它们都来自 [clickpy.clickhouse.com](https://clickpy.clickhouse.com) 的落地页——我们在这个页面上展示「emerging」和「hot」包。这大体上与站点活跃度相关，但也促使我们进一步调查这些尖峰的成因。

> ClickHouse Cloud 服务上跑着若干公开 demo，查询负载会波动，这让诊断更有挑战。该服务在用户探索 [sql.clickhouse.com](https://sql.clickhouse.com) 上的公开数据集时，还允许执行任意 SQL 查询。这种程度的应用内省引发了多项优化工作。

### 关联可观测数据与业务数据

跳出 HyperDX 这一层可视化，我们还可以用其他可视化工具基于同一份可观测数据做更复杂的分析——这正好说明「把可观测数据当成又一个数据问题」的收益。

下面的例子里我们用 ClickHouse Cloud 的可视化能力；不过同样的图用 Grafana 或 Superset 之类的工具也能轻松构建。

一个简单的例子：***用户在 ClickPy 里最常探索哪些包？***

同样是，我们从 `location.href` 列里提取包名，并用 `rum.sessionId` 值统计最近 12 小时内的独立访客数。

```sql
SELECT splitByChar('/', SpanAttributes['location.href'])[-1] as Package, count() as visits, uniq(ResourceAttributes['rum.sessionId']) as sessions
FROM otel_clickpy.otel_traces WHERE Package !=''
GROUP BY Package
ORDER BY visits DESC
LIMIT 20
```

上面这个简单例子，大多数可观测性工具都能做到。但假设我们想更进一步，把业务数据和可观测数据关联起来。

比如，我们常好奇 ClickPy 对更热门的包是不是明显更慢。这看似直觉：包越热门 = ClickHouse 里行数越多。但我们用了增量物化视图，这应该能抵消掉——在插入时就算好聚合，再靠后台合并让每个项目的行数保持相对恒定。

> 增量物化视图把计算从查询时挪到插入时，做法是把某个 SELECT 查询的结果持久化。新行插入时，定义的 SQL 查询会立即执行，结果写入目标表。对目标表的查询会显著更快，因为重活已经做完了。随后后台合并把同一个 GROUP BY key 的部分聚合结果合并起来，保证长期看结果既准确又高效。更多细节见[文档](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)。

为此我们需要一个查询来回答：高下载量包（也就是为我们这约 1.8 万亿行贡献更多的那些）的查询，是否比下载量较小的包的查询加载更慢。如果 ClickPy 实现得好，更大的包不该明显更慢。

**要回答这个问题，我们需要把可观测数据与业务数据关联起来。**

先看业务数据里每个包的总下载量（通过 `pypi.pypi_downloads_per_day` 物化视图）：

```sql
SELECT
  project,
  sum(count) AS total
FROM pypi.pypi_downloads_per_day
GROUP BY project
```

要衡量 ClickPy 里按包粒度的性能，我们用 ClickHouse 查询的平均响应时间，也就是 `db.response_time_ms` 列。包名以 JSON 字符串形式嵌在 span 属性里，我们用 schema-on-read 的方式通过 [`JSONExtractString`](https://clickhouse.com/docs/sql-reference/functions/json-functions#jsonextractstring) 函数把它解析出来。

```sql
SELECT
  JSONExtractString(SpanAttributes['db.parameters'], 'package_name') AS project,
  avg(toUInt64OrZero(SpanAttributes['db.response_time_ms'])) AS avg_performance
FROM otel_clickpy.otel_traces
WHERE JSONExtractString(SpanAttributes['db.parameters'], 'package_name') != ''
  AND toUInt64OrZero(SpanAttributes['db.response_time_ms']) > 0
GROUP BY project
ORDER BY avg_performance DESC
```

我们[用 `INNER JOIN` 把这两个查询结果集连起来](https://sql.clickhouse.com/?query=LS1NZWFzdXJlIGF2ZXJhZ2UgcmVzcG9uc2UgdGltZSBpbiByZWxhdGlvbiB0byBwYWNrYWdlIHNpemUKU0VMRUNUIAogIGQucHJvamVjdCwgCiAgZC50b3RhbCwKICB0LmF2Z19wZXJmb3JtYW5jZQpGUk9NIChTRUxFQ1QKICBwcm9qZWN0LAogIHN1bShjb3VudCkgQVMgdG90YWwKRlJPTSBweXBpLnB5cGlfZG93bmxvYWRzX3Blcl9kYXkKR1JPVVAgQlkgcHJvamVjdCkgZApJTk5FUiBKT0lOCihTRUxFQ1QKICBKU09ORXh0cmFjdFN0cmluZyhTcGFuQXR0cmlidXRlc1snZGIucGFyYW1ldGVycyddLCAncGFja2FnZV9uYW1lJykgQVMgcHJvamVjdCwKICBhdmcodG9VSW50NjRPclplcm8oU3BhbkF0dHJpYnV0ZXNbJ2RiLnJlc3BvbnNlX3RpbWVfbXMnXSkpIEFTIGF2Z19wZXJmb3JtYW5jZQpGUk9NIG90ZWxfY2xpY2tweS5vdGVsX3RyYWNlcwpXSEVSRSBKU09ORXh0cmFjdFN0cmluZyhTcGFuQXR0cmlidXRlc1snZGIucGFyYW1ldGVycyddLCAncGFja2FnZV9uYW1lJykgIT0gJycKICBBTkQgdG9VSW50NjRPclplcm8oU3BhbkF0dHJpYnV0ZXNbJ2RiLnJlc3BvbnNlX3RpbWVfbXMnXSkgPiAwCkdST1VQIEJZIHByb2plY3QKT1JERVIgQlkgYXZnX3BlcmZvcm1hbmNlIERFU0MpIHQKT04gZC5wcm9qZWN0ID0gdC5wcm9qZWN0Ck9SREVSIGJ5IHJhbmQoKSwgZC50b3RhbCBBU0MgTElNSVQgMTAwMA&chart=eyJ0eXBlIjoic2NhdHRlciIsImNvbmZpZyI6eyJ0aXRsZSI6IkxhdGVuY3kgcGVyIHBhY2thZ2Ugc2l6ZSIsIngiOiJ0b3RhbCIsInkiOiJhdmdfcGVyZm9ybWFuY2UifX0)，并在 ClickHouse Cloud 里画一张散点图（x 轴下载量，y 轴平均响应时间），用肉眼检查热度与页面/查询延迟之间是否存在相关性。如果我们的设计成立，趋势应该是平的，而不是从左下到右上线性上升。

![延迟与包规模](https://clickhouse.com/uploads/2025_09_04_14_51_34_375231060e.png)

如上图所示，除了一些值得调查的异常点，趋势相当平——说明我们的性能并没有随包变大而劣化，这很令人鼓舞。

最后一步，我们可以利用 ClickHouse 的统计函数来检验相关性。[`corr`](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/corr) 函数计算两个数值列之间的 Pearson 相关系数，1 表示强正线性关系，-1 表示强负线性关系，0 表示无相关。

我们扩展查询，计算包下载量（总量）与两个性能指标——ClickHouse 查询的平均响应时间和最大响应时间——之间的相关性。

```sql
SELECT
    corr(total, max_performance),
    corr(total, avg_performance)
FROM
(
    SELECT
        d.project,
        d.total,
        t.max_performance,
        t.avg_performance
    FROM
    (
        SELECT
            project,
            sum(count) AS total
        FROM pypi.pypi_downloads_per_day
        GROUP BY project
        ORDER BY total DESC
        LIMIT 1000
    ) AS d
    INNER JOIN
    (
        SELECT
            JSONExtractString(SpanAttributes['db.parameters'], 'package_name') AS project,
            max(toUInt64OrZero(SpanAttributes['db.response_time_ms'])) AS max_performance,
            avg(toUInt64OrZero(SpanAttributes['db.response_time_ms'])) AS avg_performance,
            quantile(0.9)(toUInt64OrZero(SpanAttributes['db.response_time_ms'])) AS p90_performance
        FROM otel_clickpy.otel_traces
        WHERE (JSONExtractString(SpanAttributes['db.parameters'], 'package_name') != '') AND (toUInt64OrZero(SpanAttributes['db.response_time_ms']) > 0)
        GROUP BY project
        ORDER BY max_performance DESC
    ) AS t ON d.project = t.project
    ORDER BY rand(), d.total ASC
    LIMIT 1000
)
```

这些结果表明，下载量与平均或最大响应时间之间只有弱相关。

## 结论

用 OpenTelemetry 和 ClickStack 给应用埋点只需要几行代码，却能立即打开对性能与行为的深度可见性。trace 与会话回放流入 ClickHouse 之后，我们可以精确定位慢查询、调查异常，并实时理解真实世界的用户体验。

更重要的是，ClickStack 不止于传统可观测性：因为分析数据与可观测数据并排放在同一个引擎里，我们可以直接把业务指标（比如包下载量）与性能指标（比如查询延迟）关联起来。这个统一视图把可观测性变成了一个数据问题——这个概念在我们的[可观测性成本优化手册](/resources/engineering/observability-cost-optimization-playbook)和 [Mastering Kubernetes Observability 指南](https://clickhouse.com/resources/engineering/mastering-kubernetes-observability-guide)里有详细展开——也正是 ClickStack 特别擅长解决的问题，对想摆脱按人头计费、把数据掌握在自己手里的团队来说，它是一个有力的 [New Relic 替代方案](https://clickhouse.com/resources/engineering/new-relic-alternatives/)。

本文聚焦于 trace，尚未涉及日志。后续文章里我们会展示，在 ClickStack 中采集日志并与 trace 关联同样简单，对调试和洞察同样有力。

---

## 总结

- **两行 SDK 初始化就能拿到跨端 trace**，前提是浏览器端配好 `tracePropagationTargets`。少了这一步，前端与后端会产生两条互不相干的 trace，会话回放也就无法下钻到服务端 SQL。
- **服务端的价值在请求体**。`advancedNetworkCapture` 记录的不只是 URL，还有发往 ClickHouse 的 SQL 语句本身；这是把「查询性能」变成可聚合字段的唯一前提。
- **自动埋点不够用时，手工包 span**。ClickPy 所有查询集中在唯一的 `query()` 函数，所以只需包一层就能给每次查询加上 `db.response_time_ms`、`db.rows_returned`，并顺带把可视化名字作为 span 名。
- **schema-on-read 让事后分析成为可能**。包名没有单独建列，而是查询时用 `splitByChar` 从 `location.href`、用 `JSONExtractString` 从 `db.parameters` 里解析出来——不必改表结构就能新增维度。
- **结论可以量化**：`getPackageRanking` 平均超过 4 秒，是页面上最贵的可视化；下载量与延迟的相关性很弱，说明增量物化视图把「热门包更慢」这个直觉消掉了。
- **容易踩的坑**：`tracePropagationTargets` 要匹配实际域名（Vercel 预览域名会变）；抓取请求头时别忘了 `authorization` 这类敏感头要排除；`service` 名字要前后端分开，否则 span 无法区分来源。
