# 当 mesh 可观测性里 0+0=2：一份实操排查指南

> 原文标题：A practical guide to solving when zero+zero=two in mesh observability
> 原文链接：https://www.cncf.io/blog/2026/08/11/a-practical-guide-to-solving-when-zerozerotwo-in-mesh-observability/
> 发布日期：2026-08-11
> 原文作者：Israel Blancas（Coralogix 软件工程师）、Jose Gomez-Selles（VictoriaMetrics 产品负责人）

---

## 核心要点

- 装了 Istio + Kiali + OpenTelemetry + Jaeger 之后 trace 依然断裂，原因不是「遥测不够」，而是**同一请求被拆成了两棵互不相干的 trace 树**。
- 在 Jaeger 里表现为同一个服务出现两份：`checkout`（来自应用内 OTel SDK）与 `checkout.otel-demo`（来自 Envoy sidecar）。
- 根因是**上下文传播**：Envoy 内置的 OTel tracer 为每个请求新建 root span，从不读取入站的 W3C `traceparent`，因此永远接不上应用那条 trace。
- 修法有两半：把 Envoy 换成 **Zipkin tracer**（它会从入站请求提取 B3 上下文），并让应用在 `tracecontext,baggage` 之外额外输出 **b3multi**。
- 修复后 checkout 服务的单条 trace 从约 **14 或 2 个 span** 变成 **51–75 个 span**，这才叫「可以调试一个请求」而不只是「有 tracing」。
- 关键洞察是 Collector 的定位：它不是又一个导出目标，而是**把两种格式归一化的汇合点**，凭这一点把 mesh 与应用接进同一条 pipeline。

## 导读

Istio 装好了，指标和日志都正常，唯独 trace 一打开就是断的——这个失败非常具体，而且根因不在「遥测不够」，在上下文传播。把「为什么断」拆到这一层之后，修法反而很短：换掉 Envoy 的 tracer 类型、给应用加一个环境变量，两段 YAML 就够。文中还点出了一个反直觉的地方——启用 `otel-tracing` provider 听起来该是终极零插桩方案，实际上恰恰是断裂的来源。如果你正在把 OpenTelemetry 和 service mesh 叠在一起用，这篇基本是必读。

---

一个像 [Istio](https://istio.io/latest/docs/overview/what-is-istio/) 这样的 Service Mesh 加上 [Kiali](https://kiali.io/)，第一天就能给你很多东西。

你装上 mesh，把 Prometheus 指过去，突然之间你有了请求速率、延迟、错误率，以及一幅相当不错的服务间流量图。你无需改动应用代码就获得了这种可见性，这通常足以回答事故期间的第一轮问题。

又因为你听说 OpenTelemetry 是新标准、[零代码插桩](https://opentelemetry.io/docs/zero-code/)能免去污染全部代码的负担，于是你全力投入。

这条 happy path 每篇教程都讲过，当然，它确实能跑。真正会占掉你周末的，是没法把点连起来。当你打开 tracing UI，你会看到 trace 是怎么散架的，那些本该在一起的 span 看起来并不属于同一个事务。你的 trace 现在断了。

这很让人沮丧，因为你拼的几块零件单独用都很好。你在 CNCF 生态里狠狠折腾了一圈——装 Istio、Prometheus、日志、给应用和第三方做插桩——最后却仍然没有一幅连贯的图。请求在那里，span 也在那里，但……总有什么不对劲，因为在分布式系统里每个请求都有自己的故事，而费了这么多功夫之后却错过了重点，实在挺可惜。

但先别（还）失去信心。其实，现在才是*真正的* OpenTelemetry 出场帮忙的时候。下面我们会展示，只要几处调整，OpenTelemetry 就能提供一条干净的路子把所有碎片连起来：应用插桩、上下文传播，以及最重要的——一个能同时以不同格式接收应用和 mesh 遥测的 Collector。

为了说明这个问题（以及怎么解决），让我们设想下面这个环境：

- 一个[已插桩](https://opentelemetry.io/docs/concepts/instrumentation/)的应用，比如 [OpenTelemetry Demo](https://opentelemetry.io/docs/demo/kubernetes-deployment/)，它本身也带 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/installation/) 和 [Jaeger](https://www.jaegertracing.io/docs/latest/getting-started/)。在这个环境里 trace 工作得非常漂亮。
- 在这个环境之上再装一个 Service Mesh，用 [Istio](https://istio.io/latest/docs/setup/getting-started/) 和 [Kiali](https://kiali.io/docs/installation/installation-guide/install-with-helm/) 覆盖网络与它的可观测性。这种情况下 Metrics 和日志仍然有用，但 **trace 断了**。

本文会帮读者修好这个集成问题：让 mesh 和应用的自动插桩贡献到同一条 trace。

剧透：有意思的部分**不是** trace 会断。有意思的部分是**为什么**会断，以及 OpenTelemetry 给了你什么务实、标准化的修法。

## Istio 已经给了你什么

[Istio 非常擅长在几乎不改动应用的前提下产出有用的遥测](https://medium.com/kialiproject/from-0-to-cloud-native-dev-environment-in-less-than-5-minutes-istio-ambient-kiali-e8e0ba7a39cb)。注入 sidecar 之后，你会得到：

- 服务之间的请求量
- 每个工作负载的延迟与错误率
- Kiali 里的拓扑视图
- 来自 proxy 的访问日志

对平台团队来说，这立刻就有价值，而且零成本。你能看到流量是否在流动、错误集中在哪里、请求路径上哪一跳在增加延迟。

如果你的工作是运维这套 mesh，这已经是个相当扎实的起点了。

但从「网络看起来不健康」到「这个具体用户请求失败了，因为 checkout 调了两次 product-catalog 并在超时后重试」之间还有一道沟。这道沟通常由 tracing 来填。而集成细节恰好在 tracing 这里开始变得要命。

## 问题不是遥测缺失，而是遥测碎片化

在 demo 里，OpenTelemetry 应用已经完成插桩。装 Istio 之前，Jaeger 显示的是跨 demo 各服务的完整端到端 trace。

等到 Istio sidecar 加上、Envoy tracing 开启之后，你仍然有遥测，但它不再统一了。

在 Jaeger 里，你开始看到同一个服务的两个版本：

- checkout
- checkout.otel-demo

第一个来自应用内部的 OpenTelemetry SDK。第二个来自 Envoy sidecar。乍一看这挺有希望——更多 span 应该意味着更好的可见性。实际上，你拿到的是同一个请求的两棵互不相干的 trace 树。

{{< figure src="/images/posts/cncf/1570-a-practical-guide-to-solving-when-zerozerotwo-in-mesh-observability/01-split-trace.svg"
    caption="应用侧与 mesh 侧各说各话：一边只有业务语义，一边只有网络语义，两者都不足以单独回答「这个请求为什么失败」。" >}}

这才是真正的集成问题。你不需要更多遥测。你需要已经有的遥测**能协同工作**。

## 为什么 trace 会裂开

~~万恶之~~ 问题的根源是**传播**（propagation）。

OpenTelemetry Demo 里的应用用 OpenTelemetry SDK 产生 span，并用标准的 [W3C Trace Context 头](https://www.w3.org/TR/trace-context-1/)传播上下文。一旦开启 Istio tracing，Envoy 也开始生成 span。如果 Envoy 没有提取相同的入站上下文并延续同一条 trace，它就新建一个 root span。

于是同一个请求有了两个故事：

- 应用 trace：带业务逻辑、RPC 和数据库 span
- mesh trace：带 proxy 跳转、网络延迟和重试

两者都有用，单独任何一个都不够。

这也是 OpenTelemetry 在这里重要的原因：它给你应用内部的插桩层、作为集成点的 Collector，以及用不止一种格式接收流量、同时仍把所有东西转发进同一个后端的灵活性。

## OpenTelemetry 能在这套环境里改变什么

要修这个东西，有两块务实的工作。

第一是 Collector。不要把 Collector 当成又一个导出目标，而要把它当成**mesh 与应用相遇的地方**。在 demo 里，应用已经通过 OTLP 向 Collector 发送数据。为了干净地集成 Envoy，Collector 还需要能以兼容方式接收 Envoy 用来提取上下文的追踪格式。

第二是传播。应用和 mesh 必须对头达成一致（也就是讲同一种语言）。如果应用只发一种格式，而 mesh 期望另一种、或者处理方式不同，你就会得到裂开的 trace。在这个例子里，务实的修法是让应用在 [tracecontext](https://www.w3.org/TR/trace-context-1/) 和 [baggage](https://opentelemetry.io/docs/concepts/signals/baggage/) 之外，额外输出 [B3](https://github.com/openzipkin/b3-propagation)。

正是这个组合让集成生效：

- 应用继续通过 OpenTelemetry 发送 trace
- Envoy 能加入已有的 trace，而不是新起一条
- Collector 仍然是接收与转发遥测的中心点

## OpenTelemetry Demo 的具体修法

理论讲完，开始动手。

### 把 Envoy 切换到 Zipkin tracer

Envoy 内置的 OTel tracer 会为每个请求开一个全新的 root span。它从不读入站的 W3C `traceparent` 头。每个服务内部的 OTel SDK 继续独立转发它自己的 `traceparent`，所以两股 trace 流永远不会汇合。

首先，我们要确保 [Envoy](https://istio.io/latest/docs/ops/deployment/architecture/#envoy) 把所有 span 导出到 collector，办法是确保服务和端口定义正确：

```
apiVersion: install.istio.io/v1alpha1
kind: IstioOperator
spec:
  meshConfig:
    extensionProviders:
      - name: otel-tracing
        opentelemetry:
          service: otel-collector.otel-demo.svc.cluster.local
          port: 4317
```

之后，从用户视角看真正的修法，是把 Envoy 换成它的 Zipkin tracer。Envoy 的 Zipkin tracer *会*从入站请求提取 B3 trace 上下文，并在已有 trace 下创建子 span。在同一个 `meshConfig` 里，我们需要加上：

```
enableTracing: true
    defaultConfig:
      tracing:
        zipkin:
          address: otel-collector.otel-demo.svc.cluster.local:9411
```

这是最让人意外的一点。人们会以为用 `otel-tracing` provider 启用 OpenTelemetry 就该是终极的零插桩方案（参见 [Telemetry](https://istio.io/latest/docs/reference/config/telemetry/) 资源）。但我们可以绕过它，因为 OpenTelemetry collector 能把多个 receiver 收敛进同一条 pipeline。只要把地址指向 OTel Collector 的 Zipkin receiver（端口 9411），span 最终还是会聚在一起。

> 💡 **译注**：为什么这里要「绕一下」，而不是直接用 OTel 协议？因为问题不在导出格式，而在**入站上下文提取**。Envoy 的 OTel tracer 目前只负责生成 span，不负责从入站请求里读 `traceparent` 续接上下文（相关改动在 Envoy 侧推进较慢）；而它的 Zipkin tracer 具备 B3 提取能力。于是折中方案变成：让 Envoy 用它能听懂的老协议（Zipkin/B3）把上下文续上，再让 Collector 把 Zipkin 数据翻译成 OTLP，送给 Jaeger。代价是多一个 receiver，收益是 trace 终于完整。

## 给应用服务加上 B3 传播

我们的改动把 Envoy 的 span 送进了 pipeline，这已经很好。但它并不能保证这些 span 会和应用 span 加入同一条 trace。

修法的另一半在应用侧的传播上。在 OpenTelemetry Demo 里，只要把 [b3multi 和 tracecontext、baggage 一起加进](https://opentelemetry.io/docs/specs/otel/context/api-propagators/) demo 的 values 就能做到：

```
default:
  envOverrides:
    - name: OTEL_PROPAGATORS
      value: "tracecontext,baggage,b3multi"
```

实践中，这会让自动插桩的应用在继续传播标准 W3C 头的同时，额外输出 Envoy 可以用来延续同一条 trace（而不是新建一条）的 B3 头。

### 结果

修好之后，我们不再看到应用一条 trace、sidecar 另一条，而是所有 span 聚在同一条包含了双方的 trace 里。在我们的例子里，从原来大约 14 个或 2 个 span 的簇，可以看到 checkout 服务现在有 51 到 75 个 span 在一起：

这就是「我们有 tracing」和「我们来调一个请求」之间的差别。

trace 统一之后，OpenTelemetry Demo 作为生产系统需要什么的示例，变得有用得多：

- 业务逻辑与下游调用的应用 span
- 网络跳转与重试的 proxy span
- 整条请求路径上同一个 trace ID

这才是值得追求的结果。

{{< figure src="/images/posts/cncf/1570-a-practical-guide-to-solving-when-zerozerotwo-in-mesh-observability/02-fixed-pipeline.svg"
    caption="修复后的链路：应用在 W3C 头之外额外发 B3，Envoy 用 Zipkin tracer 续接上下文后把 span 发给 Collector 的 Zipkin receiver，Collector 再统一以 OTLP 送往 Jaeger。" >}}

## 最后：为什么 Collector 在这里是中心

生产环境里的每个系统都涉及不同版本、来自不同项目、有着不同默认值的软件。应用可能插桩正确，Collector 可能运行正常，Jaeger 可能接收数据正常，而 trace 仍然断裂——因为某一个依赖没有配置成*恰好是其他组件需要的样子*。在我们的案例里，Envoy 内置的 OTel tracer 为每个请求新起 root span，而不去读入站的 `traceparent`，而[改变这个行为需要时间](https://github.com/envoyproxy/envoy/issues/30052#issuecomment-1831641644)（每个项目都这样！）。

这就是为什么把 Envoy 换成 Zipkin/B3 tracer 只是修法的一半。我们还需要一个地方，把以不同格式到达的 span 翻译成同一种语言。OpenTelemetry Collector 正适合做这件事：它以多种格式接收遥测，把一切归一化成 OpenTelemetry 模型，再导出到单一后端。一旦 Envoy 能从入站请求提取 trace 上下文并把 span 转发到 Collector 的 Zipkin receiver，应用 span 和 mesh span 就不再活在两个宇宙里：它们**都在同一条遥测 pipeline 里被处理**。

这个模式远不止适用于 tracing。Collector 可以处理语义约定的变更、采样、基数控制、span metrics 生成、信息脱敏，以及同时导出到多个后端。Istio 是个强大的系统，几乎零配置就提供路由、证书轮转和可观测性。但它有时需要针对性的调整才能发挥全部潜力。有一个能在飞行中归一化格式不一致的中央软件，才是让这个组合在生产中真正可用的原因。

## 总结

- **症状与根因要分开**：症状是「Jaeger 里同一个服务出现两份」，根因是「Envoy 不读入站上下文、每请求新建 root」。只盯着 Jaeger 里的重复服务名找不到解法。
- **修复是两半，缺一不可**：Envoy 侧换 Zipkin tracer 具备 B3 提取能力；应用侧加 `b3multi` 让头发得出。只做一半，span 进了 pipeline 但仍然各在各的 trace 里。
- **Collector 是翻译层，不是导出器**：能同时接收 OTLP 与 Zipkin、归一化成 OTel 模型再统一导出，这正是「多厂商、多默认值」环境的必需品。
- **量级上的验证指标**：修好前 checkout 的 trace 只有个位数到十几 span，修好后 51–75 个。span 数量在这里是「trace 是否真的接上了」的直接证据。
- **容易踩的坑**：以为启用 `otel-tracing` provider 就等于零插桩搞定一切——恰恰相反，在 Envoy 支持入站 `traceparent` 提取之前，这是断裂的来源。
- **可复用的判断**：只要出现「应用侧和基础设施侧各自有 trace」，先查两边用的传播格式是否一致，再查中间那一跳有没有真的提取并续接入站上下文。
