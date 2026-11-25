# 如何为 React Native 应用添加 OTEL 可观测性埋点

> 原文标题：How to add OTEL instrumentation to a React Native app
> 原文链接：https://www.cncf.io/blog/2024/08/05/how-to-add-otel-instrumentation-to-a-react-native-app/
> 发布日期：2024-08-05
> 原文作者：Jonathan Munz（Embrace）

---

## 核心要点

- React Native 应用可以复用 OpenTelemetry JS 的包来做埋点：`WebTracerProvider` + `BatchSpanProcessor` + `OTLPTraceExporter` 三件套就能把移动端 span 发到 OTLP-HTTP collector。
- 关键在 `provider.register()` 时配置 W3C propagator（`W3CTraceContextPropagator` + `W3CBaggagePropagator`），否则客户端的 trace ID 不会写进请求头，客户端与后端 span 无法拼成同一条 trace。
- Android 模拟器访问宿主机不能用 `localhost`，需要用 `10.0.2.2` 之类的地址，原文用 `getLocalhost()` 函数处理这一差异。
- 自动插桩要关掉浏览器专属的两项：`@opentelemetry/instrumentation-user-interaction` 与 `@opentelemetry/instrumentation-document-load`；fetch 插桩则要传 `propagateTraceHeaderCorsUrls: /.*/` 才能让请求带上 trace 头。
- 通过 `react-native-device-info` 补齐 `os.name`、`os.version`、`service.version`、`device.id` 等 Resource 属性后，就能按 App 版本维度对 trace 分组，把线上问题定位到具体发版。
- 代价是工具链假定运行在 Node 或浏览器环境：Web 专属的 Performance API 不存在，CORS 配置也得硬塞，这些需要用社区贡献（如 `ReactNativeDetector`）来补。

## 导读

React Native 用 JavaScript/TypeScript 写一次就能同时出 iOS 与 Android 应用，但它的可观测性一直是个尴尬地带：既不是浏览器，也不是 Node。这篇文章从一个能跑通的最小路径出发——先起一套 OpenTelemetry Demo，观察 Web 前端的埋点长什么样，再把同样的结构搬到移动端，逐段说明哪些要保留、哪些要删掉、哪些要绕过去。最终拿到的效果是：在 Grafana 里能看到客户端发出的 HTTP span 与后端服务 span 属于同一条 trace，并且可以按 App 版本、操作系统版本这些移动端特有维度做筛选。

---

React Native 让开发者可以用 JavaScript 和 TypeScript 为 iOS 与 Android 构建原生移动应用。以 Web 语言为核心、内置原生部署能力，React Native 是快速构建功能丰富的移动应用、同时保持开发者上手周期很短的好办法。

今天我们来看看 React Native 开发者可以用 OpenTelemetry 为移动应用做可观测性埋点的几种方式。为什么要用 OpenTelemetry（OTel）？OTel 项目让开发者可以用标准化的信号获得关于应用的关键洞察，而且不会被厂商锁定。OTel [核心信号](https://opentelemetry.io/docs/concepts/signals/)的可移植性与可扩展性，让你无论应用是跑在 Kubernetes 集群里，还是作为 Android 应用装在千百万人手上，都能度量并改进它。

## **OpenTelemetry Demo 项目**

我们用一个顺手的起点：[OpenTelemetry Demo](https://opentelemetry.io/docs/demo/)。这个 demo 会拉起一个虚构的「天文商店」，让你看到 OpenTelemetry 在分布式系统里如何工作。目前示例里还没有包含移动应用，但如果你按步骤搭起来，就能在一个用 NextJS 实现的店面里点来点去。用 [Docker](https://opentelemetry.io/docs/demo/docker-deployment/) 的方式启动 demo 大概是最快的，它默认跑在 <http://localhost:8080>：

小提示：你大概可以用 `make start-minimal` 而不是 demo Docker 说明里的 `make start`。这样能省资源，尤其是你接下来还要在模拟器里跑应用的时候。

继续阅读

- 如果你错过了 OTel Community Day，可以[读读这篇回顾](https://www.cncf.io/reports/otel-community-day-2024/)
- [如何找到](https://www.cncf.io/online-programs/cncf-live-webinar-uncovering-hidden-otel-traces-leveraging-prometheus-in-a-standardized-manner/)隐藏的 OTel trace（网络研讨会）
- 用 OTel 拆解[分布式追踪的魔力](https://www.cncf.io/online-programs/cloud-native-live-using-otel-distributed-tracing-for-real-time-observability/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

在 demo 应用里点一会儿之后，你可以去看看它产生的遥测数据。例如 trace 会被导出到 <http://localhost:8080/grafana> 上的 Grafana。进入 Explore 标签页、筛选来自 frontend 服务的 span，就能看到我们刚才在 demo 应用里的操作确实生成了一批 span：

再深入看 Web 应用的代码，会发现这些遥测全部是由 OpenTelemetry 的包生成的，它们在 [FrontendTracer.ts](https://github.com/open-telemetry/opentelemetry-demo/blob/main/src/frontend/utils/telemetry/FrontendTracer.ts) 里完成初始化，具体包括：

- 把 trace 送到 Grafana 所需的 OpenTelemetry 组件，包括 [Tracer Provider](https://opentelemetry.io/docs/concepts/signals/traces/#tracer-provider)、[Span Processor](https://opentelemetry.io/docs/specs/otel/trace/sdk/#span-processor) 和 [Exporter](https://opentelemetry.io/docs/concepts/components/#exporters)。关于这些组件如何协同工作的入门介绍，可以看 [OpenTelemetry 文档](https://opentelemetry.io/docs/concepts/components/)。
- [OpenTelemetry Browser Detector](https://www.npmjs.com/package/@opentelemetry/opentelemetry-browser-detector) 包用于采集浏览器类型、浏览器版本等信息，并把它们作为每个 span 上 Resource 属性的一部分。
- [OpenTelemetry Meta Packages for Web](https://www.npmjs.com/package/@opentelemetry/auto-instrumentations-web) 的自动插桩会自动采集来自 HTTP 请求、用户操作等的遥测。
  - （注意，因为同时加入了 [Propagator](https://opentelemetry.io/docs/specs/otel/context/api-propagators)，HTTP 请求会带上正确的头，使客户端与服务端两边的插桩产生的 span 能合并成同一条 trace。）

那么，如果我们的店面是用 React Native 移动应用实现的，怎样才能拿到同样的遥测？第一步，我们先做一个最小应用，复刻 demo 网站店面的一部分功能；然后看看添加遥测的几种可选方案。

## **先跑一个没有任何遥测的店面应用**

在 OpenTelemetry Demo 的 [Embrace fork](https://github.com/embrace-io/opentelemetry-demo) 上，我们加了一个简单的 React Native 应用，你可以这样搭起来并运行：

```
cd src/reactnativeapp
npm install
npm run android # or ios
```

这个示例只实现了网站店面的一部分：列出商品、支持加入购物车，界面很简单：

在店面里点一阵子之后，你可以到 Grafana 里看看。你会看到：虽然后端服务仍然为我们发出的请求生成了 span，但它们不再显示任何来自客户端的 span。我们需要给 React Native 应用加上埋点，把那部分客户端遥测补回来。

## **用 OpenTelemetry JS 包重建埋点**

要给 React Native 应用加埋点，可以照搬 Web 应用埋点里重要的那几部分，只是换成移动端的语境。具体来说，我们需要一个 TracerProvider、一个 SpanProcessor，以及 Web 自动插桩。浏览器专属的部分我们会跳过，因为它不再相关了。

小提示：如果你想直接跳到完成的代码，可以在我们 OpenTelemetry Demo fork 的 [opentelemetry-js-example 分支](https://github.com/embrace-io/opentelemetry-demo/compare/main...embrace-io:opentelemetry-demo:opentelemetry-js-example)上找到。

我们可以从创建一个 Tracer 函数开始。它的初始化过程与我们在 Web 应用里看到的 [FrontendTracer](https://github.com/open-telemetry/opentelemetry-demo/blob/main/src/frontend/utils/telemetry/FrontendTracer.ts) 函数非常相似，只是去掉了浏览器专属的功能：

```
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web';
import { Resource } from '@opentelemetry/resources';
import { SEMRESATTRS_SERVICE_NAME } from '@opentelemetry/semantic-conventions';

...
const Tracer = async () => {
  const resource = new Resource({
    [SEMRESATTRS_SERVICE_NAME]: "reactnativeapp",
  });
  const provider = new WebTracerProvider({ resource });
  
  ...
```

这里我们同样使用了 `WebTracerProvider` 并设置了一个 Resource。我们省掉了 `browserDetector`，因为它对 React Native 应用不相关，目前只设置了服务名属性。

接下来，我们要加一个 span processor 和 exporter，把 trace 发到 Docker 容器里运行的 OTLP-HTTP collector。注意这里的 `localhost` 是一个变量而非字符串字面量，这是为了处理 [Android 模拟器](https://developer.android.com/studio/run/emulator-networking)的网络差异。如果你不是在模拟器里跑应用，直接设成 `'localhost'` 就行：

```
import { BatchSpanProcessor, SimpleSpanProcessor, ConsoleSpanExporter} from '@opentelemetry/sdk-trace-base';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';

...

const localhost = await getLocalhost();
provider.addSpanProcessor(
  new BatchSpanProcessor(
    new OTLPTraceExporter({
      url: `http://${localhost}:8080/otlp-http/v1/traces`,
    }),
    {
      scheduledDelayMillis: 500,
    }
  )
);
```

小提示：可以向 provider 添加任意多个 span processor，以便叠加额外功能。例如你可以在每个 span 上加一个唯一的 session ID，Web 应用里就是这么做的。另外，加上这一行 `provider.addSpanProcessor(new SimpleSpanProcessor(new ConsoleSpanExporter()));` 对调试非常有帮助，它能让你在 console 里看到每个 span 结束时输出。

接着，在 provider 上调用 `register`，把它设为全局 tracer provider，这样自动插桩默认就能找到它。同时，我们会把 provider 配置为使用 W3C propagator，让 trace 信息作为 HTTP 头的一部分写入任何被插桩的请求。这样 trace 就能跨越 API 边界：

```
import { CompositePropagator, W3CBaggagePropagator, W3CTraceContextPropagator } from '@opentelemetry/core';

...

provider.register({
	propagator: new CompositePropagator({
		propagators: [new W3CBaggagePropagator(), new W3CTraceContextPropagator()],
  }),
});
```

最后，我们再次利用 `@opentelemetry/auto-instrumentations-web` 来自动插桩网络请求。不过我们会关掉一些其它仅适用于 Web 的自动插桩，比如 `@opentelemetry/instrumentation-user-interaction` 和 `@opentelemetry/instrumentation-document-load`：

```
import { registerInstrumentations } from '@opentelemetry/instrumentation';
import { getWebAutoInstrumentations } from '@opentelemetry/auto-instrumentations-web';

...
  
registerInstrumentations({
  tracerProvider: provider,
  instrumentations: [
    getWebAutoInstrumentations({
      '@opentelemetry/instrumentation-user-interaction': { enabled: false },
      '@opentelemetry/instrumentation-document-load': { enabled: false },
      '@opentelemetry/instrumentation-fetch': {
        propagateTraceHeaderCorsUrls: /.*/,
        clearTimingResources: false,
      },
    }),
  ],
});
```

> 💡 **译注**：`propagateTraceHeaderCorsUrls` 在浏览器里的作用是限定哪些跨域 URL 才允许被注入 `traceparent` 头，避免把追踪信息泄露给第三方。在 React Native 里没有真正的浏览器 CORS 语义，但 fetch 插桩仍然会检查这个列表，所以必须给它一个匹配全部的正则，否则请求头上不会带 trace 上下文，客户端与后端的 span 就会断成两条互不相干的 trace。

下图是移动端 tracer 的各部件与它们的分工：

{{< figure src="/images/posts/cncf/886-how-to-add-otel-instrumentation-to-a-react-native-app/02-tracer-layers.svg"
    caption="移动端 tracer 初始化的五个部件：Resource 描述环境、Provider 承载全局配置、SpanProcessor 批量缓冲、Exporter 通过 OTLP 发出、Propagator 负责把上下文写进 HTTP 头。" >}}

## 让 Tracer 更贴合 React 的用法

到这里，我们完全可以直接在某个全局位置调用 `Tracer()`，不过先把它包成一个 hook，会更符合 React 的用法：

```
export interface TracerResult {
  loaded: boolean;
}

export const useTracer = () : TracerResult => {
  const [loaded, setLoaded] = useState<boolean>(false);

  useEffect(() => {
     if (!loaded) {
      Tracer()
        .catch(() => console.warn("failed to setup tracer"))
        .finally(() => setLoaded(true))
    }
  }, [loaded]);

  return {
    loaded
  }
}
```

然后，我们在 `RootLayout` 里加载启动屏的既有逻辑中挂上这个 Tracer，同时也可以挂上其它任何在允许用户交互之前必须完成的操作：

```
export default function RootLayout() {
  ...
  
  const {loaded: tracerLoaded} = useTracer();

  const loaded = useMemo<boolean>(() => tracerLoaded && otherThingLoaded && ..., [tracerLoaded, otherThingLoaded, ...])
```

现在可以再次启动应用，往购物车里加几件商品了。切回 Grafana 的 explore 界面再做一次 span 查询，这次筛选包含新 `service.name` `reactnativeapp` 的 span，看看能查到什么：

成功了！即使是这样简单的埋点，也让我们获得了关于移动客户端额外的信息。我们能看到从客户端视角看请求完成需要多久，而不只是后端的处理时间。我们能够按调用我们 API 的不同服务做分组。最重要的是，我们不仅看到了 React Native 插桩产生的那个 HTTP POST 请求 span，而且因为我们在请求头里传播了它的 trace ID，同一条 trace 还包含了参与生成响应的所有后端服务的 span。

下图是从客户端到后端的完整链路：

{{< figure src="/images/posts/cncf/886-how-to-add-otel-instrumentation-to-a-react-native-app/01-trace-path.svg"
    caption="fetch 自动插桩产生客户端 span，BatchSpanProcessor 通过 OTLP 发给 collector，同时 W3C propagator 把 traceparent 写进请求头，使后端的 span 归入同一条 trace。" >}}

## 添加属性以捕获移动设备上下文

不过，这些遥测还缺了一些我们在 Web 示例里拥有的关键属性。具体来说，我们想看到移动客户端本身的信息。虽然我们不能用 `browserDetector` 自动帮我们抓取这些信息，但可以在设置 resource 时加入我们手头可用的额外属性：

```
import { getDeviceId, getSystemVersion, getVersion } from 'react-native-device-info';
import { Platform } from 'react-native';

...

const resource = new Resource({
  [SEMRESATTRS_SERVICE_NAME]: "reactnativeapp",
  [SEMRESATTRS_OS_NAME]: Platform.OS,
  [SEMRESATTRS_OS_VERSION]: getSystemVersion(),
  [SEMRESATTRS_SERVICE_VERSION]: getVersion(),
  [SEMRESATTRS_DEVICE_ID]: getDeviceId(),
});
```

小提示：如果[语义约定](https://opentelemetry.io/docs/concepts/semantic-conventions/)里已经有对应你所需属性的键，那就始终优先用它，这样你的数据才能与理解 OpenTelemetry 的分析工具良好配合。不过你随时可以添加任何对自己应用有意义的其它属性。你添加的属性越多，后续做分析时能拿到的信息和上下文就越多！

这里我们借助 [react-native-device-info](https://www.npmjs.com/package/react-native-device-info) 库来拉取一些关于移动应用运行环境的额外信息。如果回到 Grafana 里看那条 trace，现在应该能在 resource 属性里看到它们：

这可能看起来只是个小改动，但它实际上打开了我们此前缺失的一大能力：按客户端的特征来分析性能并排查问题。举例来说，如果我们注意到某个 API 突然出现问题，现在就可以把与某个端点相关的 trace 按 React Native 应用的版本分组。这意味着我们有可能把问题根因收敛到某个具体 App 版本的改动上。

这种方法也有一些缺点。虽然我们基本上能够复用 OpenTelemetry JS 的包达成目标，但不得不小心翼翼地绕过这样一个事实：现有工具链假定运行环境要么是 Node，要么是浏览器。例子包括：工具假定存在仅适用于 Web 的 [Performance API](https://developer.mozilla.org/en-US/docs/Web/API/Performance)，或者必须给 fetch 插桩传入 `propagateTraceHeaderCorsUrls: /.*/` 选项，尽管我们在示例应用里并没有发起 CORS 请求。

## 收尾

这些都不是根本性的限制，我们可以想象只要向 OpenTelemetry 仓库做少量贡献，很多问题就会消失。例子包括一个假想中的 `ReactNativeDetector`，能自动完成我们上面手动做的 resource 属性设置；或者是对 instrumentation-fetch 包做更新，在 Web 专属 API 不可用时提供回退。像 OpenTelemetry 这样的开放标准的好处在于，开发由社区驱动，所以随着 React Native 开发者的采用度上升，我们可以期待这类改进背后会有更多动力。[Embrace](https://embrace.io/) 正在帮助让 OpenTelemetry 为移动开发者所用。我们在 OTel 之上构建了 [iOS](https://github.com/embrace-io/embrace-apple-sdk) 和 [Android](https://github.com/embrace-io/embrace-android-sdk) SDK，同时与社区合作推进规范演进。本文也是我们探索如何把 React Native 遥测映射到 OTel 的一部分成果。

## 总结

- **最小可行埋点只有三件套**：TracerProvider + BatchSpanProcessor + OTLPTraceExporter，加上 `registerInstrumentations` 就能出数据；先跑通这条链路，再去加属性。
- **propagator 决定 trace 是否连续**：不配 W3C propagator，客户端和后端就是两条互不相干的 trace，这个错误在 Grafana 里表现为「客户端 span 消失」。
- **移动端的环境差异集中在地址与 API 上**：模拟器要用 `10.0.2.2` 访问宿主机，Web Performance API 不存在，CORS 相关参数成了必填项，这些都是「能跑但别扭」的地方。
- **Resource 属性是可分析性的前提**：补上 `service.version`、`os.version`、`device.id` 之后，才能按发版维度筛 trace；这也是从「有数据」到「能定位问题」的关键一步。
- **留意 SDK 的兼容性假设**：照搬 Web 包在 React Native 上可行，但属于借用而非官方支持，升级 SDK 版本时要回归验证一遍。
