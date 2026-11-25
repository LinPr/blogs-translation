# 用 OpenTelemetry 解决 Android 应用问题：走出本地 profiling

> 原文标题：Solving Android app issues with OpenTelemetry: Beyond local profiling
> 原文链接：https://www.cncf.io/blog/2024/12/30/solving-android-app-issues-with-opentelemetry-beyond-local-profiling/
> 发布日期：2024-12-30

---

## 核心要点

- 本地 profiling（Android Studio Profiler）只能覆盖**受控环境可复现**的三类问题：主线程阻塞/ANR、内存泄漏、CPU/GPU 过载掉帧。
- 生产环境独有、本地难以复现的问题集中在三处：异常用户行为、特定机型/OS 版本的崩溃、弱网与后端延迟。
- 集成只需要三样东西：`opentelemetry-bom` 1.44.1 + semconv 1.28.0-alpha、一个 `Resource`、一个 `SdkTracerProvider`。
- 把 `device.model`、`os.version`、屏幕分辨率等元数据放进 **Resource**，就能自动附加到所有 span，无需逐条手写。
- 三个真实场景——网络延迟、机型/OS 差异、异常用户行为——都可以靠「给 span 挂对属性」定位到具体维度。
- 采集端只是起点，数据最终要靠 exporter → Collector → 后端（Jaeger、Loki 或厂商平台）落地。

## 导读

这篇文章来自 Embrace 团队，讨论一个 Android 开发者迟早会撞上的边界：当 bug 只在用户的真机上出现、在模拟器和测试机上完全正常时，本地 profiling 就帮不上忙了。作者给出的答案是 OpenTelemetry——用同一套 SDK 把 span、metric、log 从生产环境采回来。文章前半段对比本地 profiling 与生产可观测性的分工，中段给出可直接抄的 Gradle 依赖与 Kotlin 初始化代码，后半段用网络延迟、机型差异、异常用户行为三个真实场景演示如何用属性（attribute）把问题定位到具体维度。如果你正在给移动端加可观测性，这篇的代码片段和「该往 span 上挂什么标签」的思路都能直接复用。

---

### *OpenTelemetry 是一个强大的可观测性框架，能帮工程师监控并解决常见的 Android 性能问题。下面我们会深入几个具体场景，并附上插桩示例。*

作为 Android 开发者，我解决 bug、测性能、改善应用体验的第一反应永远是：在本地跑起来，然后 profile 它。Android Studio Profiler 这类工具提供了很强的能力，能发现并处理各种性能问题，比如主线程阻塞、内存泄漏、CPU 占用过高。

这些本地工具不可或缺，但它们确实有局限。有些问题在受控环境里根本不会出现——那里网络稳定、用户行为可预测、测试机型范围也有限。而在真实世界里，用户会以意想不到的方式使用应用，机型五花八门，网络状况千差万别，于是一些本地难以复现的问题就暴露出来了。

这正是 OpenTelemetry 的用武之地。

OpenTelemetry 是一个用于采集、处理、导出应用性能数据的框架。它在移动端还算新面孔，但在后端性能管理领域已经成为快速增长的行业标准。

把这一框架用到移动端，收益是显著的。OpenTelemetry 让开发者能从生产环境采集可观测性数据，从而获得一扇观察应用真实行为的窗口。

## 本地 profiling 与生产可观测性

### 本地 profiling 有它的用武之地

对于能在受控环境中复现的问题，本地 profiling 的价值无可替代。

有不少常见问题可以在本地被发现并解决：

- **主线程阻塞**：阻塞主线程的任务会导致应用卡死或 ANR，因为该线程负责处理用户交互和渲染 UI。
- **内存泄漏**：不再需要的对象没有被正确释放就会造成内存泄漏，进而占用过多内存，最终可能触发 Out Of Memory（OOM）错误。
- **容量型掉帧**：当 CPU 或 GPU 等资源过载时，UI 可能无法在给定的时间片内正确渲染完成。

这些问题在测试阶段都很容易复现，本地 profiling 工具非常擅长发现并修复它们。

### 什么时候需要生产可观测性

本地 profiling 覆盖的问题面很宽，但并非所有问题都会在本地环境里显形。诊断下面这几类问题，生产环境的可观测性是必需的：

- **意料之外的用户行为**：用户可能上传超大文件、连续快速操作，或以计划外的方式浏览应用，从而踩出边缘场景。
- **特定设备上的崩溃**：Android 生态极其分散，问题可能只在特定机型或特定 OS 版本上出现，本地测试往往发现不了。
- **网络连通性差**：真实用户经常遇到网速慢或不稳定的网络，导致超时或加载很久，而这种状况很难模拟。

下图把两类工具各自负责的问题范围摆在一起：

{{< figure src="/images/posts/cncf/1076-solving-android-app-issues-with-opentelemetry-beyond-local-profiling/01-local-vs-production.svg"
    caption="本地 profiling 与生产可观测性的分工：左边是受控环境里可稳定复现的问题，右边是只在真实世界条件下才暴露的问题。" >}}

像 OpenTelemetry 这样面向生产环境的可观测性工具，是发现并解决这些挑战的关键。

## Android 上的 OpenTelemetry

**OpenTelemetry** 是一个强大的可观测性框架，帮助开发者采集、处理并导出 **traces**、**metrics**、**logs** 等遥测数据。

用 OpenTelemetry 做性能监控，相比专有工具优势很多。基于 OpenTelemetry 构建的 SDK 非常灵活，工程师可以轻松把插桩扩展到第三方库。作为一个开源且被广泛采用的框架，OpenTelemetry 还能让组织避免厂商锁定，对自己的数据有更强掌控力。

把 OpenTelemetry 集成进 Android 应用后，你就能追踪单个操作的性能、定位瓶颈，并洞察应用在各种真实条件下的表现。下面我们一步步看怎么做。

### 初次集成与初始化

要把 OpenTelemetry SDK 加进应用，可以引入 OTel 的 BOM（bill of materials）以及若干必要依赖，像这样：

```toml
# libs.versions.toml
[versions]
opentelemetry-bom = "1.44.1"
opentelemetry-semconv = "1.28.0-alpha"

[libraries]
opentelemetry-bom = { group = "io.opentelemetry", name = "opentelemetry-bom", version.ref = "opentelemetry-bom" }
opentelemetry-api = { group = "io.opentelemetry", name = "opentelemetry-api" }
opentelemetry-context = { group = "io.opentelemetry", name = "opentelemetry-context" }
opentelemetry-exporter-otlp = { group = "io.opentelemetry", name = "opentelemetry-exporter-otlp" }
opentelemetry-exporter-logging = { group = "io.opentelemetry", name = "opentelemetry-exporter-logging" }
opentelemetry-extension-kotlin = { group = "io.opentelemetry", name = "opentelemetry-extension-kotlin" }
opentelemetry-sdk = { group = "io.opentelemetry", name = "opentelemetry-sdk" }
opentelemetry-semconv = { group = "io.opentelemetry.semconv", name = "opentelemetry-semconv", version.ref = "opentelemetry-semconv" }
opentelemetry-semconv-incubating = { group = "io.opentelemetry.semconv", name = "opentelemetry-semconv-incubating", version.ref = "opentelemetry-semconv" }
```

```kotlin
// build.gradle.kts
implementation(platform(libs.opentelemetry.bom))
implementation(libs.opentelemetry.api)
implementation(libs.opentelemetry.context)
implementation(libs.opentelemetry.exporter.otlp)
implementation(libs.opentelemetry.exporter.logging)
implementation(libs.opentelemetry.extension.kotlin)
implementation(libs.opentelemetry.sdk)
implementation(libs.opentelemetry.semconv)
implementation(libs.opentelemetry.semconv.incubating)
```

接着，我们可以创建一个 OpenTelemetry 实例，作为集中配置点，统一管理 tracer provider、resource 和 exporter。

tracer provider 负责创建并管理 tracer，而 tracer 负责产生 span。resource 携带关于应用的元数据，会被附加到每个 span 上，帮助遥测数据带上上下文。exporter 则决定遥测数据发往哪里——比如某个后端可观测性平台，或用于排查的本地文件。

```kotlin
// 会被附加到遥测数据上、用于提供更好上下文的 Resource。
// 这里是补充应用、设备、OS 信息的好地方。
val resource = Resource.getDefault().toBuilder()
    .put(ServiceAttributes.SERVICE_NAME, "[app name]")
    .put(DeviceIncubatingAttributes.DEVICE_MODEL_NAME, Build.DEVICE)
    .put(OsIncubatingAttributes.OS_VERSION, Build.VERSION.RELEASE)
    .build()

// tracer provider 会创建 span，并把它们交给已配置的 span processor 导出。
// 现在先用一个最简单的 span processor，把 span 打到控制台。
val sdkTracerProvider = SdkTracerProvider.builder()
    .addSpanProcessor(SimpleSpanProcessor.create(LoggingSpanExporter.create()))
    .setResource(resource)
    .build()

// OpenTelemetry SDK 是 OpenTelemetry API 的入口，用于创建 span、metric 等遥测数据。
// 创建它并注册为全局实例。
val openTelemetry = OpenTelemetrySdk.builder()
    .setTracerProvider(sdkTracerProvider)
    .buildAndRegisterGlobal()
```

初始化完成之后，就可以通过 `openTelemetry.sdkTracerProvider.get()` 拿到 tracer 并创建 span 了。

一个 **trace** 代表分布式系统中的一次操作或一条工作流。对 Android 应用来说，它可以刻画一次用户请求或用户操作在应用内走过的完整旅程。在这个旅程内部，一个 **span** 代表一个独立的工作单元，比如一次网络请求、一次数据库查询或一次 UI 渲染任务，它记录了该工作的耗时与上下文细节。代码里长这样：

```kotlin
val tracer = openTelemetry.sdkTracerProvider.get("testAppTracer")
val span = tracer.spanBuilder("someUserAction").startSpan

try {
    someAction()
} catch (e: Exception) {
    span.recordException(e)
    span.setStatus(StatusCode.ERROR)
} finally {
    span.end()
}
```

> 💡 **译注**：为什么示例里 `try/finally` 一定要写 `span.end()`？因为 OTel 的 span 是在 `end()` 被调用的那一刻才真正导出——它需要开始和结束两个时间戳才能算出耗时。如果异常路径漏了 `end()`，这个 span 就永远不会出现在后端，而恰恰是出错的那次调用最需要被看到。同理，`recordException` 只是把堆栈挂到 span 的 event 上，它不会自动把 span 标成失败，所以 `setStatus(StatusCode.ERROR)` 必须单独调用。

下图把这几层的职责串起来：

{{< figure src="/images/posts/cncf/1076-solving-android-app-issues-with-opentelemetry-beyond-local-profiling/02-otel-data-path.svg"
    caption="Android 上的 OpenTelemetry 数据通路：tracer 产生 span，span processor 决定排队策略，exporter 决定发往哪里。" >}}

## 用 OpenTelemetry 解决具体问题

现在我们已经知道如何在 Android 应用里搭起 OpenTelemetry 实例，接下来看看几类常见问题，以及这个框架实际如何帮我们追踪它们。

### 网络延迟问题

网络表现是生产环境中最不可控的因素之一。本地测试跑在稳定、高速的条件下，而真实用户面对的场景千差万别：时断时续的移动网络、不可靠的公共 Wi-Fi、后端在流量高峰期的延迟。这些情况会导致请求耗时过长、操作失败，甚至让用户直接弃用应用。

用 OpenTelemetry，你可以给网络请求插桩，测量其耗时并定位瓶颈。给 span 挂上 endpoint URL、请求体大小、响应状态等元数据，就能分析出这类趋势：

- **哪些 endpoint 造成最长延迟**：找出持续表现糟糕的 API，优先优化它们。
- **网络状况对用户体验的影响**：把高延迟 span 与用户流失关联起来，量化慢响应对用户的实际影响。
- **响应时间的地域差异**：理解不同地区的性能差异，针对受影响最严重的区域做改进。

看一个例子。

假设我们有一个供用户上传图片到服务器的 endpoint。网络表现可能与图片大小、用户位置、连接类型都有关系。用 OpenTelemetry 给这个网络请求插桩，就能采集到相关元数据并分析趋势，比如是否大图片或特定地区与更长的上传时间相关。插桩方式如下：

```kotlin
fun uploadImage(image: ByteArray, networkType: String, region: String) {
    val span = tracer.spanBuilder("imageUpload")
        .setAttribute(HttpIncubatingAttributes.HTTP_REQUEST_SIZE, image.size.toLong())
        .setAttribute(NetworkIncubatingAttributes.NETWORK_CONNECTION_TYPE, networkType)
        .setAttribute("region", region)
        .startSpan()
    try {
        doNetworkRequest()
    } catch (e: Exception) {
        span.recordException(e)
        span.setStatus(StatusCode.ERROR)
    } finally {
        span.end()
    }
}
```

### OS 版本或设备特有问题

Android 生态极其庞大，应用要跑在各种各样的设备、OS 版本和硬件配置上。这种多样性使得保证「所有设备上体验一致」变得极其困难。某些崩溃或 bug 可能只在特定设备上、或特定条件下才浮现，处于受控测试环境中的你很难发现。

用 OpenTelemetry，你可以集中地采集设备相关元数据，并在初始化时把它写进 resource 配置。这样重要的上下文信息就会被自动附加到 span、log 和 metric 上，保证遥测数据的一致性。

分析这些元数据，可以发现这类趋势：

- **特定机型上的高频崩溃**：使用老旧机型或低端设备的用户可能因资源不足而崩溃；识别出这一模式后，可以优化内存占用，或提供一个轻量版应用。
- **Android 版本间的行为变化**：某些崩溃只出现在特定 OS 版本上，原因可能是 Android API 变更、更严格的权限要求，或更新中引入的 bug。有了这些数据，就能优先安排兼容性修复，或升级依赖以避开已废弃的 API。
- **硬件相关的渲染问题**：部分设备的图形驱动或硬件特性比较特殊，会导致 UI 出现图形撕裂、伪影等渲染问题。例如某个自定义动画在非标准分辨率或刷新率的设备上表现异常。屏幕规格或 GPU 相关元数据能帮你精准定位并解决这些不一致。

看看怎么配置：

```kotlin
// 往 Resource 对象里塞一些有用的属性。
val resource = Resource.getDefault().toBuilder()
    .put("device.model", Build.MODEL)
    .put("device.manufacturer", Build.MANUFACTURER)
    .put("os.version", Build.VERSION.SDK_INT.toString())
    .put("screen.resolution", getResolution())
    .build()

// 用这个 resource 对象去构建 tracer、logs 及其他遥测数据的 provider。
val sdkTracerProvider = SdkTracerProvider.builder()
    .setResource(resource)
    .build()
```

### 意料之外的用户行为

真实用户经常以意想不到的方式与应用交互。这种不可预测性会带来性能问题、崩溃或体验缺陷，而它们在本地测试中完全不会被发现。

举个例子：用户可能上传远超预期大小的文件，造成内存或性能瓶颈；也可能在短时间内反复执行同一个操作，比如反复提交表单或刷新页面，从而引发竞态条件或服务端过载；还有些用户会以从未测试过的顺序浏览应用，触发意料之外的状态或错误。

借助 OpenTelemetry 给用户交互插桩，你可以采集并分析刻画用户真实使用方式的 span。这些数据能揭示意料之外的行为模式，让你可以：

- **识别资源消耗大的操作**：追踪图片上传、数据库查询、API 调用等操作对应的 span，找出过度消耗影响性能的场景。
- **发现罕见的导航路径**：监控用户导航流，发现经常导致错误或崩溃的操作序列，从而优先修复真实世界里的问题。
- **找出高需求功能**：分析 span 看哪些操作或功能被使用得最频繁——哪怕它们不在你最初的测试用例里。这既能指导优化，也能指导功能优先级。

设想这样一个场景：用户频繁地在两个界面之间快速来回切换（比如商品列表页和商品详情页）。这种行为看似无害，却可能在不经意间造成资源泄漏或拖累渲染性能。

给 span 打上界面名称、时间戳以及其他用户交互等导航元数据，你就能分析导航行为的模式：

- 用户可能在以超出预期的高频在两个界面间切换，这说明需要引入缓存或懒加载机制来降低资源压力。
- 某个特定界面可能持续产生错误，暴露其渲染逻辑中的边缘场景或瓶颈。
- 对导航序列的洞察能帮助改进用户体验流，让应用对常见行为更直观，同时更优雅地处理边缘场景。

这种发现并处理异常用户行为的能力，能让应用即便在非常规使用场景下也保持可靠与流畅。

## 下一步：把数据转发到你想要分析的地方

如前所述，用 OpenTelemetry 给 Android 应用插桩，对监控和理解常见性能问题极有帮助。

不过，一旦开始采集数据，你就需要一个地方来接收它。OpenTelemetry 作为框架的一大好处是：非常非常多的可观测性工具都支持接收这类数据。你可以把它转发到某个厂商的后端，也可以转发到任意数量的开源工具，比如用 Jaeger 存 span、用 Loki 存 log。

要把 OpenTelemetry 数据从 SDK 转发出去，需要添加一个或多个 exporter，为数据在生成之后指定目的地。

exporter 是一个组件，它把负责采集数据的 SDK 与负责接收数据的外部 OpenTelemetry collector 连接起来。exporter 是按 OpenTelemetry 数据模型设计的，导出过程中不会丢失任何信息。[各语言生态里都有大量 exporter](https://opentelemetry.io/ecosystem/registry/?component=exporter&language=) 可用。

[OpenTelemetry collector](https://opentelemetry.io/docs/collector/) 提供了一种与厂商无关的方式来接收、处理和导出遥测数据。它并非总是必需的，因为你可以通过 exporter 直接把数据发给选定的后端。但如果你需要管理多个数据采集源、并向多个可观测性后端发送数据，那么引入 collector 是更好的做法。它允许你的服务快速把数据甩出去，剩下的重试、批处理、加密乃至敏感数据过滤都交给 collector 处理。

如果你用的是 Embrace 的 SDK，我们有一篇[教程](https://embrace.io/blog/android-opentelemetry-exporter-walkthrough/)手把手讲如何为 Android 配置 OpenTelemetry exporter。你也可以直接使用基础的 [OpenTelemetry Android SDK](https://github.com/open-telemetry/opentelemetry-android)，它构建在 Java SDK 之上，并且有自己的 [exporter 资源](https://github.com/open-telemetry/opentelemetry-java/tree/main/exporters)。

## 最后的结论

在一个应用要跑在无数设备上、环境千差万别、用户形形色色的世界里，想要做到最优的性能与可靠性，光靠本地测试是不够的。Android Studio Profiler 这类工具在解决「受控环境可复现」的问题上确实出色，而生产可观测性填补的正是另一块空白——那些只在特定条件下才浮出的真实世界问题。

OpenTelemetry 提供了一套健壮的框架来采集和分析遥测数据，让开发者获得在生产环境中理解和优化应用所需的洞察。通过给 span 插桩并附加有意义的元数据，你可以精确定位瓶颈、诊断设备或 OS 特有问题，并发现那些影响性能与体验的异常用户行为。

想自己动手试试？看看 [OpenTelemetry SDK for Android](https://github.com/open-telemetry/opentelemetry-android)。如果需要更进阶的监控能力，可以用 Embrace 的[开源 Android SDK](https://github.com/embrace-io/embrace-android-sdk)，它构建在 OpenTelemetry 之上、沿用同一套数据约定，但额外提供了追踪 ANR 等复杂 Android 问题的能力，且方式与 OpenTelemetry 兼容。

---

## 总结

- **分工要清楚**：本地 profiling 解决「可复现」的问题（ANR、内存泄漏、掉帧），生产可观测性解决「只在特定条件下出现」的问题（异常行为、特定机型、弱网）。两者不是替代关系。
- **最小集成只有三件套**：`Resource` 管上下文、`SdkTracerProvider` 管 span 的产生与导出、`OpenTelemetrySdk` 注册为全局入口；其余都是在这个骨架上加 exporter。
- **元数据放 Resource，业务维度放 attribute**：`device.model`、`os.version` 这类全局环境信息写进 Resource 才能被所有 span 自动继承；`image.size`、`region` 这类只在某次操作里有意义的，才逐条 `setAttribute`。
- **卡点是 span 的生命周期**：`startSpan` 之后必须保证 `end()` 被调用，`recordException` 与 `setStatus(ERROR)` 要成对出现，否则错误路径上的 span 会「消失」或看起来是成功的。
- **别急着直连后端**：exporter 直发只适合验证阶段；生产环境用 Collector 承接，把重试、批处理、脱敏这些与业务无关的逻辑从客户端挪走——移动端本就不该承担这些负担。
