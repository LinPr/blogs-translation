# OpenTelemetry 最佳实践（概览·下篇）

> 原文标题：OpenTelemetry best practices (overview part 2/2)
> 原文链接：https://www.cncf.io/blog/2020/06/26/opentelemetry-best-practices-overview-part-2-2/
> 发布日期：2020-06-26
> 原文作者：Ran Ribenzaft（Epsagon 联合创始人兼 CEO，原文发布于 Epsagon 博客）

---

## 核心要点

- 把**初始化与插桩分离**是 OTel 最重要的一条工程约束：插桩代码只调 `getTracer`，完全不知道后面挂了哪个 exporter，因此切换后端只需改初始化处的 flag 或环境变量。
- 生产环境用 `BatchSpanProcessor` 而非 `SimpleSpanProcessor`：后者每个 span 结束即提交，前者攒到 buffer 满或定时 flush 才发，代价是必须把队列参数配对。
- `BatchSpanProcessor` 的三个关键参数是 `Max Queue Size`（内存中最多缓冲多少 span）、`Schedule Delay`（两次 flush 的间隔，防止高流量时陷入 flush 循环）、`Max per batch`（每次 flush 最多提交多少）。
- 队列满时框架会**丢弃新 span**（load shedding），所以参数配错不是「慢一点」，而是**静默丢数据**；没有硬上限的队列会无限增长，反过来拖垮应用的性能和内存。
- Auto-instrumentation 覆盖 Java、Ruby、Python、JavaScript、PHP 的 HTTP client/server 与数据库客户端，但它包裹函数、消耗 CPU 与内存，必须做「开启 vs 关闭」的基准对比。
- 单元测试里用 memory exporter 验证 tag、指标计数等元数据，而**最可靠的用法示例往往就在各语言 SDK 自己的单元测试里**，因为文档长期滞后于代码。

## 导读

这篇是 OpenTelemetry 系列的第二篇，回答「2020 年这个还处在 beta 期的项目，到底有哪些能照着做的最佳实践」。作者的立场很实际：项目太新，业界还没有成体系的规范，所以他给的是几条从代码和测试里趟出来的经验——插桩与导出解耦、把 BatchSpanProcessor 的参数当性能参数来调、用源码和测试代替缺失的文档、对 auto-instrumentation 的开销保持警惕。读完你能写出换后端不用改业务代码的接入层，也能知道队列配错时数据是怎么悄悄消失的。

---

在 OpenTelemetry 系列的第二篇文章里，我们聚焦使用 OpenTelemetry 的最佳实践——生态与其组件已在[第一篇](https://www.cncf.io/blog/2020/05/11/introduction-to-opentelemetry-overview-part-1-2/)中讲过。

先回顾一下：OpenTelemetry 是一个令人兴奋的可观测性新生态，背后有一批领先的监控公司。它是一个与厂商无关的可观测性方案，由 CNCF 支持，代表继 OpenCensus 和 OpenTracing 之后开放可观测性的第三次演进。OpenTelemetry 是全新的生态，仍处于发展的早期阶段。正因如此，目前还没有多少广泛流传的最佳实践。本文梳理了**当下已经可用**的一些最佳实践，以及使用 OpenTelemetry 时需要考虑什么。此外，它还探讨了 OpenTelemetry 的现状，并说明与社区取得联系的最佳方式。

## OpenTelemetry 最佳实践

新归新，实现 OpenTelemetry 时仍然有一些值得记在心里的好准则。下面是我们最看重的几条。

### 让初始化与插桩保持分离

OpenTelemetry 最大的好处之一是，它通过自己的 API 实现了与厂商无关的插桩。这意味着应用内部所有的遥测调用都走 OpenTelemetry API，而该 API 独立于你所使用的任何厂商。如图 1 所示，你可以对任何受支持的 OpenTelemetry provider 使用同一份代码：

厂商 provider 与插桩之间的分离。（来源：GitHub）

这个例子展示了导出如何与插桩解耦：插桩需要做的只是调用 `getTracer`。插桩代码对注册了哪些 provider（exporter）一无所知，它只知道自己能拿到并使用一个 tracer：

```
const tracer = opentelemetry.trace.getTracer('example-basic-tracer-node');
```

这里还有一条附加的最佳实践：把 provider 的配置放在应用或服务的顶层——通常放在应用的入口处。这样能确保 OpenTelemetry 的初始化与插桩调用分离，让你可以为自己场景选择最合适的 tracing 框架，而无需改动任何插桩代码。把 provider 配置与插桩分离之后，切换 provider 只需要一个 flag 或环境变量。

跑集成测试的 CI 环境可能并不想 provision 一个 jaeger、zipkin 或其他 tracing/metrics provider。这通常是为了减少活动部件以降成本、降复杂度。举例来说，本地开发时 tracer 或 metrics 可以用内存 exporter，而生产环境可以用托管 SaaS。让 provider 的初始化与插桩保持解耦，就能按环境轻松切换 provider；这反过来也让你在换厂商时能轻松切换实现。

下图是一次 span 从产生到送达后端的完整链路：

{{< figure src="/images/posts/cncf/069-opentelemetry-best-practices-overview-part-2-2/01-flow.svg" caption="插桩代码只与 API 对话；SDK 里的 processor 决定攒批策略，exporter 决定发往哪里。这正是「换后端不改业务代码」能成立的结构原因。" >}}

> 💡 **译注**：为什么「初始化与插桩分离」值得被列为第一条最佳实践？因为它把一个会变的东西（后端是谁、导不导出、采样率多少）和一个不该变的东西（业务代码里的打点位置）解耦了。如果直接在业务代码里 `new JaegerExporter()`，那么每次换后端、每次在 CI 里关掉导出，都要改业务代码并且重新评审；而把装配收拢到入口处之后，业务代码里只剩 `getTracer('name')` 这种纯 API 调用，切换就变成了改启动参数。这也是 OpenTelemetry 与早期 OpenTracing/OpenCensus 实现最大的工程差异之一。

### 了解配置开关

OpenTelemetry 的 tracing 支持两种把 trace 送出应用的策略：[SimpleSpanProcessor](https://github.com/open-telemetry/opentelemetry-specification/blob/de3a38878e8535edc5a7acbd8b713be4f4a14031/specification/sdk-span-processors.md#simple-processor) 和 [BatchSpanProcessor](https://github.com/open-telemetry/opentelemetry-specification/blob/de3a38878e8535edc5a7acbd8b713be4f4a14031/specification/sdk-span-processors.md#batching-processor)。SimpleSpanProcessor 每结束一个 span 就提交一次，而 BatchSpanProcessor 会先缓冲 span，直到发生 flush 事件。flush 事件可以由 buffer 被填满触发，也可以由超时触发。

BatchSpanProcessor 有几个属性：

- **Max Queue Size**：内存中缓冲的 span 数量上限。超出这个数量的 span 会被丢弃。
- **Schedule Delay**：两次 flush 之间的时间间隔。它能确保你不会在流量高峰期陷入 flush 循环。
- **Max per batch**：每次 flush 时提交的 span 数量上限。

BatchSpanProcessor 的配置项。（来源：GitHub）

当队列满了，框架就开始丢弃新 span（[load shedding](https://landing.google.com/sre/sre-book/chapters/addressing-cascading-failures/#xref_cascading-failure_load-shed-graceful-degredation)），也就是说如果这些参数没配好，数据丢失就会发生。没有硬上限的话，队列可能无限增长，进而影响应用的性能和内存占用。这对「在线」请求/响应型服务尤其重要，对异步服务同样必要。

### 去找示例……有时也去找测试

OpenTelemetry 仍是一个非常年轻的项目。这意味着大多数库的文档还很稀疏。举个例子，上面提到的 BatchSpanProcessor，配置项在 [Go OpenTelemetry SDK](https://github.com/open-telemetry/opentelemetry-go) 里甚至都没有文档！找示例的唯一办法是搜代码：

BatchSpanProcessor 配置的用法。（来源：GitHub）

由于项目仍在活跃开发中，重心在特性和实现上，这也讲得通。所以如果你需要答案，就去读源码！

### 默认用 Auto-Instrumentation……但要小心性能开销

OpenTelemetry 支持 Java、Ruby、Python、JavaScript 和 PHP 的[自动追踪](https://github.com/open-telemetry/oteps/blob/master/text/0001-telemetry-without-manual-instrumentation.md)。自动追踪会为内置库自动采集 trace 和 metrics，例如：

- HTTP Clients
- HTTP Servers & Frameworks
- Database Clients（Redis、MySQL、Postgres 等）

Auto-instrumentation 显著降低了采纳可观测性的门槛，但你需要密切监控它，因为它会给程序执行增加额外开销。

正常执行时，程序直接调用 HTTP client 或数据库驱动。Auto-instrumentation 会用额外功能包裹这些函数，以内存和 CPU 的形式消耗时间与资源。正因如此，务必在开启和关闭 auto-tracing 两种情况下对你的应用做基准测试，确认性能可以接受。

### 用内存 span exporter 做单元测试

多数时候，单元测试关注程序逻辑而忽略遥测。但偶尔，验证正确的元数据（包括 tag、指标计数和 trace 元数据）是否存在是很有用的。要做到这一点，需要一个记录调用的 mock 或 stub 实现。

大多数语言都没有为这些构造的用法提供文档，所以请记住：找用法示例最好的地方，就是各项目自己的 OpenTelemetry 单元测试！

在单元测试中初始化 meter。（来源：GitHub）

在单元测试中使用 metric meter。（来源：GitHub）

测试可以为自己的用例配置专属的 test exporter（上图 4 中的「meter」）。记住 OpenTelemetry 把插桩与导出分离了，这就允许生产代码使用与测试不同的 exporter。图 5 的例子展示了一个测试配置自己的「meter」、向它发起调用、然后对产出的指标做断言。这让你能测试自己的代码是否正确地设置指标与指标 tag。

## 定制化与 Beta 版本

OpenTelemtry 于 2020 年 3 月 30 日正式进入 beta 阶段！由于项目尚年轻，各语言在支持程度、文档、示例和可用 exporter 上都不相同。所以在假设某个 provider 受支持之前，一定要先核实。

找信息最好的地方是 GitHub 上 [OpenTelemetry](https://github.com/open-telemetry) 组织下各语言的仓库，或者对应语言的 Gitter 频道。官方的 [OpenTelemetry 项目状态页](https://opentelemetry.io/project-status/)也是不错的信息来源。

## 反馈！

OpenTelemetry 在 Gitter 上有一个非常活跃的社区，全球频道地址是 [open-telemetry/community](https://gitter.im/open-telemetry/community)。每种语言也都有自己的 Gitter 频道，贡献机会极多，尤其是文档和 exporter 方向。由于 OpenTelemetry 年轻，连规范都还在活跃开发中，所以现在正是提反馈、参与进来的好时机。

## 结论

OpenTelemetry 最近进入 beta，已经可以投入使用了。要记住这里面的库和生态都还很年轻。请务必考虑这些 OpenTelemetry 最佳实践，并到测试和示例里去挖文档：

- 让插桩与导出保持分离。
- 了解 OpenTelemetry 在底层做了什么。
- 把测试当作文档来读。

另外，如果你遇到问题，OpenTelemetry 社区非常乐于助人，通过 Gitter 就能轻松联系到。

## 总结

- 判断一个 OTel 接入是否健康的第一个信号，是**业务代码里有没有出现 exporter 或后端 SDK 的构造**；有就说明解耦没做到，未来换后端要动业务代码。
- `BatchSpanProcessor` 的参数不是「调优项」而是「容量项」：队列上限决定了崩溃前能吞下多少突发，`Schedule Delay` 决定了导出压力在时间上的分布，`Max per batch` 决定了单次请求的体积。
- 队列满导致的丢弃是**静默的**——没有异常、没有重试，只有后端看到的 span 变少。因此要把「导出的 span 数 vs 产生的 span 数」当作一个需要观测的信号。
- Auto-instrumentation 降低的是「接入成本」，不是「运行成本」；包一层就多一次函数调用与内存分配，在延迟敏感路径上必须实测。
- 这篇写于 2020 年 6 月，当时 OTel 刚进入 beta，各语言支持不一致；如今 `SimpleSpanProcessor` 仍只建议用于调试与测试，生产默认走 batch，但具体参数名与默认值请以当前版本文档为准。
