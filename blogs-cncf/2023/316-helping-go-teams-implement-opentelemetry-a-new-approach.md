# 帮 Go 团队落地 OpenTelemetry：一种新思路

> 原文标题：Helping Go teams implement OpenTelemetry: A new approach
> 原文链接：https://www.cncf.io/blog/2023/02/22/helping-go-teams-implement-opentelemetry-a-new-approach/
> 发布日期：2023-02-22

---

## 核心要点

- Go 编译成原生机器码，既不能像 Node/Python 那样 monkey-patch，也没有 JVM 的 Java Agent 字节码机制，所以自动插桩必须换个思路。
- Helios 的方案是「代理库（proxy library）+ 编译期 AST 改写 import」：把 `import "net/http"` 换成 `import http "github.com/helios/go-sdk/proxy-libs/helioshttp"`，业务代码里只多一行 import。
- 代理库与原库接口完全一致，插桩逻辑集中在少数被改写的函数里，例如 `http.Handle` 内部自动套上 `otelhttp.NewHandler`。
- 官方 OTel Go 示例里，插桩一个 HTTP 调用需要配置 exporter、TracerProvider、propagator 并手工包裹 handler，而这正是他们想消除的手工步骤。
- 为保证代理库不落后于原库，Helios 另做了三个内部工具：代理库生成器、接口校验器、按 Go 版本打 tag（如 `net/http` 在 Go 1.18 与 1.19 之间接口就有变化）。
- 方案的代价是编译期多一步改写，收益是最坏情况只会编译失败——不会让宿主进程内存损坏或段错误。

## 导读

这篇文章回答一个很具体的问题：在 Go 里做可观测性插桩，为什么不能照搬 Java 和 Node 的「零侵入」做法，以及有没有第三条路。作者先复盘了 Go 的编译模型带来的限制，再把业内四种候选方案（动态 hook、静态 hook、AST 改写、代理库）逐一点评，最后讲 Helios 如何把后两者拼起来：用代理库承载插桩，用编译期 AST 改写替换 import。读者能拿到的不只是一套工具链的设计理由，还有「如何让自动生成的插桩代码长期不腐烂」这类工程细节——生成器、接口校验器、版本对齐三者缺一不可。

---

## 开发者可以用 Helios 快速、轻松地给 Go 应用插桩

[OpenTelemetry](https://opentelemetry.io/)（OTel）正在成为应用可观测性与分布式追踪的行业标准，覆盖云原生与分布式架构，也正变成 Go 开发者的必备工具。然而，在 Go 里落地 OTel 并把数据送到可观测性平台，远谈不上直截了当。在 Helios，我们的使命是帮尽可能多的团队用上分布式追踪。正因如此，我们花了很大精力去打磨「无摩擦的代码插桩体验」——它可能就是「采纳 OpenTelemetry」与「放弃 OpenTelemetry」之间的差别。我们投入思考了一种新的 OTel Go 插桩方式：既容易实现和维护，又对终端用户保持非侵入、易理解。下面就来拆解这套新思路；任何人都可以在 Helios 上[免费开始使用](https://app.gethelios.dev/get-started)。

## OpenTelemetry 在不同语言里是怎么工作的？

在此前的两篇博客里，我写过如何在 [Java](https://gethelios.dev/blog/deploy-opentelemetry-java-guide-getting-started/) 和 [Node](https://gethelios.dev/blog/how-opentelemetry-works-under-the-hood-in-javascript/) 中部署 OTel。由 Google 开发、近年来越来越流行的开源语言 [Go](https://go.dev/) 情况不同：Node、Python 这类动态语言支持在运行时替换函数实现（也就是 [monkey-patching](https://opentelemetry.io/docs/concepts/instrumenting-library/)），Java 可以借助 [Java Agent](https://docs.oracle.com/javase/7/docs/api/java/lang/instrument/package-summary.html) 机制做字节码改写，而这些选项在 Go 里都不存在——至少不存在一种直截了当、可维护且安全的方式。Go 会被编译成原生机器码，运行时改动既有风险又具侵入性（还可能被安全扫描器判定为恶意行为）。

> 💡 **译注**：这里的关键不是「Go 不支持反射」，而是「Go 没有可安全替换函数体的运行时载体」。Node/Python 的函数调用要经过解释器或 JIT 的查找，Java 的方法体可以在类加载时被重写；Go 的调用点早在编译期就绑定到具体地址，想在运行时插一脚只能改已编译的机器码。也正因为如此，动态 hook 类工具在 Go 上必须面对 CPU 架构差异（x86 与 arm64 的指令补丁方式不同），可移植性和安全性都很难保证。

## 今天在 Go 里怎么做追踪？

按照 OpenTelemetry 官方文档的说明，Go 里的分布式追踪需要好几个手工步骤。最基础的 HTTP 客户端与服务端插桩，就要为每个 HTTP server endpoint 或每个 client 初始化手写代码。

```go
package main
import (
    "context"
    "flag"
    "fmt"
    "io"
    "log"
    "net/http"
    "time"
    "go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp"
    "go.opentelemetry.io/otel"
    "go.opentelemetry.io/otel/baggage"
    stdout "go.opentelemetry.io/otel/exporters/stdout/stdouttrace"
    "go.opentelemetry.io/otel/propagation"
    sdktrace "go.opentelemetry.io/otel/sdk/trace"
    semconv "go.opentelemetry.io/otel/semconv/v1.12.0"
    "go.opentelemetry.io/otel/trace"
)
func initTracer() (*sdktrace.TracerProvider, error) {
    // Create stdout exporter to be able to retrieve
    // the collected spans.
    exporter, err := stdout.New(stdout.WithPrettyPrint())
    if err != nil {
        return nil, err
    }
    // For the demonstration, use sdktrace.AlwaysSample sampler to sample all traces.
    // In a production application, use sdktrace.ProbabilitySampler with a desired probability.
    tp := sdktrace.NewTracerProvider(
        sdktrace.WithSampler(sdktrace.AlwaysSample()),
        sdktrace.WithBatcher(exporter),
    )
    otel.SetTracerProvider(tp)
    otel.SetTextMapPropagator(propagation.NewCompositeTextMapPropagator(propagation.TraceContext{}, propagation.Baggage{}))
    return tp, err
}
func main() {
    tp, err := initTracer()
    if err != nil {
        log.Fatal(err)
    }
    defer func() {
        if err := tp.Shutdown(context.Background()); err != nil {
            log.Printf("Error shutting down tracer provider: %v", err)
        }
    }()
    url := flag.String("server", "http://localhost:7777/hello", "server url")
    flag.Parse()
    client := http.Client{Transport: otelhttp.NewTransport(http.DefaultTransport)}
    bag, _ := baggage.Parse("username=donuts")
    ctx := baggage.ContextWithBaggage(context.Background(), bag)
    var body []byte
    tr := otel.Tracer("example/client")
    err = func(ctx context.Context) error {
        ctx, span := tr.Start(ctx, "say hello", trace.WithAttributes(semconv.PeerServiceKey.String("ExampleService")))
        defer span.End()
        req, _ := http.NewRequestWithContext(ctx, "GET", *url, nil)
        fmt.Printf("Sending request...\n")
        res, err := client.Do(req)
        if err != nil {
            panic(err)
        }
        body, err = io.ReadAll(res.Body)
        _ = res.Body.Close()
        return err
    }(ctx)
    if err != nil {
        log.Fatal(err)
    }
    fmt.Printf("Response Received: %s\n\n\n", body)
    fmt.Printf("Waiting for few seconds to export spans ...\n\n")
    time.Sleep(10 * time.Second)
    fmt.Printf("Inspect traces on stdout\n")
}
```

*[来源](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/2f95a2b77252563d9c966b72e6488a61fb1f696b/instrumentation/net/http/otelhttp/example/client/client.go)*

插桩一次简单的 HTTP 调用，就要分好几步去配置 client 的 transport，还要多次调用原生 `net/http` 模块。这里还埋着不少坑：初始化 HTTP client 的方式不止一种，我们见过一些客户就在这些事情上出错。

## 在 Go 里实现 OTel 的几种可能路径

当我们面对「找到一种几乎不需要手工劳动的 Go 插桩替代方案」这个挑战时，就知道必须跳出框框思考。我们判断，运行时插桩大概率不会成为我们的选择，更好的做法是在编译期完成插桩。原因来自 Go 的特性：（1）它会被编译成原生机器码；（2）动态替换函数实现不像在 Javascript 或 Python 里那样简单、安全。我们考虑过几种不同路径——每一种自然都有自己的优缺点。

### 我们始终记着几条指导原则

1. **安全**——方案绝不能把宿主应用置于内存损坏、段错误或类似问题的风险中。
2. **可维护**——它要相对容易编写和维护，不需要对 Go 内部机制有很深的理解。用汇编写插桩、或者为每种 CPU 架构做一套插桩库版本，都不在考虑范围内。
3. **可理解**——终端用户也就是开发者，应该能看懂发生了什么，并在需要时自行调试。看起来像魔术的东西不会被信任，我们希望使用者心里踏实。

### 我们考虑过的几种路径简述

1. **动态 hook**——在已编译的 Go 二进制执行期间，包裹（我们想插桩的）函数调用。我们对这条路径的担忧是安全（直接操作已编译代码）、可维护（插桩要用汇编写）和可移植（实现与 CPU 架构绑定）。
2. **静态 hook**——通过修改已编译二进制来 hook 函数调用。它与动态 hook 类似，只是发生在编译之后而不是运行时。不过顾虑也与动态 hook 相同。
3. **AST 改写**——用 [Go 的 AST](https://pkg.go.dev/go/ast) 解析源码，把相关函数调用替换成插桩后的代码。这条路径的主要缺点是支持新库的成本：每加一个库都要实现一套独有的 AST 变换。
4. **代理库**——创建一个与原库 API 完全相同的库，用它包住原库实现。库可以被人工替换成代理版本。主要缺点是代理库带来的少量额外开销，以及维护代理库本身的成本。

下图对比了两类插桩思路——这也是 Go 与动态语言、JVM 语言最容易混淆的地方：

{{< figure src="/images/posts/cncf/316-helping-go-teams-implement-opentelemetry-a-new-approach/01-runtime-vs-compiletime.svg"
    caption="运行时插桩依赖解释器或类加载器提供的可替换点；Go 没有这类载体，只能在编译期把代码换成插桩版本。" >}}

## Helios 的做法

在把上面这些选项都探索过之后，我们决定把 AST 与代理库两条路径（第 3、4 条）结合起来，形成一套机制：既创建代理库，又借助 AST 改写，在编译过程中或编译之前替换 import。

### 流程大致如下

1. 创建一个与原库接口完全一致的代理库。只有被插桩的函数（有时还有 struct，它们有自己的复杂度，可以另写一篇博客）才会被改写。

```go
func Handle(pattern string, handler Handler) {
    handler = otelhttp.NewHandler(handler, pattern)
    realHttp.Handle(pattern, handler)
}
```

*[来源](https://github.com/helios/go-sdk/blob/48801fd913fdc8e681c385cb9c9bb60795a08e22/proxy-libs/helioshttp/http.go#L80)*
（与现有做法——要求用户手工用 `otelhttp` 模块包裹 `http.Handler`——不同，代理库暴露了自己的 `Handle`，把这件事自动做掉了。）

2. 创建一个编译期插桩器（instrumentor）可执行程序，把被插桩库的 import 替换成代理库，例如把 `import "net/http"` 改写成 `import http "github.com/helios/go-sdk/proxy-libs/helioshttp"`。`go.mod` 文件也会相应更新，加入代理库。

下图是这条编译期链路：

{{< figure src="/images/posts/cncf/316-helping-go-teams-implement-opentelemetry-a-new-approach/02-compile-time-pipeline.svg"
    caption="instrumentor 在 go build 之前改写源码里的 import 与 go.mod，让编译产物自动带上 OTel 插桩，业务代码本身几乎不动。" >}}

### 这条路径的优势

1. 写代理库相对容易。它本质上和在别的语言里写插桩差不多，只是未被插桩的函数也要一并复制过去（不过我们正在消除这个需求，让代理库尽可能精简）。
2. 方案与平台无关——因为它发生在编译期。
3. 它完全安全——最坏的情况（我们特意避免它发生，但仍然如此）是编译过程失败，而修复起来很直接。
4. 它容易理解——开发者可以自己看到插桩做了什么，代理库源码对所有人开放，非常容易理解和调试。

想更直观地理解代理库的行为，可以看我们的 `net/http` 代理库。在 OpenTelemetry 给出的示例里，每个 HTTP endpoint 都要手工包一层 OpenTelemetry 的 wrapper handler。这当然不太方便。

```go
import (
    "net/http"
)
...
    helloHandler := func(w http.ResponseWriter, req *http.Request) {
        ctx := req.Context()
        span := trace.SpanFromContext(ctx)
        bag := baggage.FromContext(ctx)
        span.AddEvent("handling this...", trace.WithAttributes(uk.String(bag.Member("username").Value())))
        _, _ = io.WriteString(w, "Hello, world!\n")
    }
    otelHandler := otelhttp.NewHandler(http.HandlerFunc(helloHandler), "Hello")
    http.Handle("/hello", otelHandler)
    err = http.ListenAndServe(":7777", nil)
```

*[来源](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/ad04d9c71cb8974374ba8e3ee454fdaaddc3e345/instrumentation/net/http/otelhttp/example/server/server.go#L105)*

Helios 的代理库把这件事接管了：只要调用 `http.Handle`，我们的实现就会自动加上 wrapper handler，用户完全不用操心。

```go
import (
    http "github.com/helios/go-sdk/proxy-libs/helioshttp"
)
...
    helloHandler := func(w http.ResponseWriter, req *http.Request) {
        ctx := req.Context()
        span := trace.SpanFromContext(ctx)
        bag := baggage.FromContext(ctx)
        span.AddEvent("handling this...", trace.WithAttributes(uk.String(bag.Member("username").Value())))
        _, _ = io.WriteString(w, "Hello, world!\n")
    )
    http.Handle("/hello", helloHandler)
    err = http.ListenAndServe(":7777", nil)
```

### 还有几个问题没解决

1. 代理库怎么生成？Go module 动辄有几百个导出符号。手工建库会变得耗时、枯燥且容易出错。
2. 怎么保证代理库的接口始终与被插桩库对齐？回归总是风险。
3. 怎么处理 module 版本？和任何插桩方案一样，这一点必须考虑进去。

## 支撑编译期插桩的配套工具

为了让代理库的创建与维护可以产品化，我们做了一组内部工具，Helios 团队用它们来简化代理库的开发与维护：

1. **代理库生成器**——代理库必须匹配它所插桩的原库接口。Go 的 package 不是面向对象语言里的 class，无法继承。这意味着原库的每一个导出成员都要在代理库里重建——可能是几百个 const、var、type 和 func。从零建库既耗时又易错。为此我们写了一个工具，读取 Go package 的源码，生成代理库的样板代码，我们只需要在被真正插桩的函数里实现插桩的「业务逻辑」。
   假设原 module 长这样：

```go
package test_package
import (
    "context"
)
type ExportedType1 = string
type ExportedType2 = int64
var ExportedVar1 = 1234
var ExportedVar2 = "abcd"
const ExportedConst1 = 1234
const ExportedConst2 = "abcd"
func ExportedFunc1() {
    // Do something
}
func ExportedFunc2(input string, input2 []int, input3 *string, input4 <-chan string, input5 context.Context, input6 *context.Context, input7 ...string) (string, error) {
    // Do something
    return "success", nil
}
```

代理库生成器的输出则是：

```go
package heliostest_package
import (
    origin_test_package "test_package"
)
type ExportedType1 = origin_test_package.ExportedType1
type ExportedType2 = origin_test_package.ExportedType2
var ExportedVar1 = origin_test_package.ExportedVar1
var ExportedVar2 = origin_test_package.ExportedVar2
const ExportedConst1 = origin_test_package.ExportedConst1
const ExportedConst2 = origin_test_package.ExportedConst2
func ExportedFunc1() {
    origin_test_package.ExportedFunc1()
}
func ExportedFunc2(input string, input2 []int, input3 *string, input4 <-chan string, input5 context.Context, input6 *context.Context, input7 ...string) (string, error) {
    return origin_test_package.ExportedFunc2(input, input2, input3, input4, input5, input6, input7...)
}
```

2. **库接口校验器**——我们要确保代理库的接口与原库一致。这对防止未来无意破坏接口至关重要，也能缩短排查时间：当被插桩 package 的新版本引入接口变更时，必须被发现并处理。

3. **版本打 tag**——如上所述，代理库接口必须匹配原 package 的接口，而后者在不同版本之间当然会变化。例如 `net/http` 的接口在 Go 1.18 与 1.19 之间就发生了改变（比如新增了 `MaxBytesError` 这类 const）。为了应对，我们给代理库的不同版本打 tag，与它们对应的被插桩库版本匹配，并确保 instrumentor 在编译期把 import 指向正确的代理库版本。

## 收尾：用 Go 实现 OTel 有更简单的路

Go 是一门不太一样的编程语言，这直接影响在其上实现 OTel 的方式。在 Helios，我们开发了一套新的、有创造性的路径，让 Go 插桩几乎不需要手工劳动。我们把方案做得更简单也更安全，好让开发团队能更顺滑地用上分布式追踪。

下面是官方 OTel demo 应用（其中也有 Go 服务）在 Helios 插桩下的端到端追踪可视化效果。完整可视化可在 [Helios OpenTelemetry Sandbox](https://otelsandbox.gethelios.dev/?actionTraceId=e75ef634c7a26551dbeed5f6ad8cb163) 查看。

如果你是 Go 开发者，欢迎[用 Helios](https://app.gethelios.dev/get-started) 免费开始给你的代码做插桩。

---

## 总结

- **限制来自语言模型，不是工具不够努力。** Go 编译为原生机器码、调用点在编译期绑定，运行时替换函数体的路子在安全性和可移植性上都走不通，所以自动插桩只能往编译期走。
- **代理库 + import 改写是最小侵入的组合。** 插桩逻辑集中在少量被改写的函数里（如 `http.Handle`），业务代码只多一行 import；出问题时是编译失败，而不是线上进程崩溃。
- **自动生成是规模化前提。** 一个 Go module 可能有几百个导出符号，靠人手抄一遍接口不可维护；生成器负责样板，人只写插桩逻辑。
- **接口对齐需要单独的工具与版本策略。** 原库接口随 Go 版本变化（`net/http` 在 1.18 → 1.19 就变过），接口校验器加按版本打 tag 是防回归的两道闸。
- **适用边界要清楚。** 这套方案面向「不想改业务代码、又需要标准 OTel 数据」的团队；如果只需要少数几个手写 span，直接用 `otelhttp` 手工包裹依然更轻。
