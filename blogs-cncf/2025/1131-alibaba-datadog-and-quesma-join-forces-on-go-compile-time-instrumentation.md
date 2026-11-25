# 阿里巴巴、Datadog 与 Quesma 联手推进 Go 编译期插桩

> 原文标题：Alibaba, Datadog, and Quesma Join Forces on Go Compile-Time Instrumentation
> 原文链接：https://www.cncf.io/blog/2025/02/27/alibaba-datadog-and-quesma-join-forces-on-go-compile-time-instrumentation/
> 发布日期：2025-02-27
> 原文作者：OpenTelemetry Governance Committee

---

## 核心要点

- 阿里巴巴与 Datadog 先后向 OpenTelemetry 提交**两份捐赠提案**：前者捐 `opentelemetry-go-auto-instrumentation`，后者捐 `Orchestrion`，目标都是让 Go 拥有**零代码、厂商中立、编译期**的插桩能力。
- 两家没有让方案互相竞争，而是**合力启动新的 Go Compile-Time Instrumentation SIG**，把两个方案各自最好的部分合并成一个统一方案；Quesma 随后加入，带来 OpenTelemetry 早期实验项目 `instrgen` 的经验。
- 技术原理是借用标准 Go 工具链的 **`-toolexec`** 机制：在源码送入编译器之前重写它，从而把埋点注入所有相关位置——**包括依赖库和 Go 标准库**。
- 长期目标两条：开发编译器插件或增强，自动注入插桩代码并保证**运行时开销最小、兼容现有 Go 项目**；提供与 OpenTelemetry 及其他监控框架对齐的**标准化插桩模式**。
- SIG 仓库为 `opentelemetry-go-compile-instrumentation`，Slack 频道 `#otel-go-compt-instr-sig`，双周会（每隔一个周四）UTC 08:00–09:00。
- 这解决的是 Go 生态的一个结构性痛点：编译型语言无法像 Python/Java 那样在运行时挂 agent，现有选项只剩 eBPF 旁挂或手写 SDK 两难。

## 导读

这是一篇 OpenTelemetry 治理委员会的公告，内容是 Go 可观测性领域一次罕见的「竞品合并」：阿里巴巴和 Datadog 各自带着一套编译期插桩方案来到 OpenTelemetry，最后决定不各做各的，而是联合成立 SIG、合并成一个厂商中立的方案。文章不长，但把三件事说清了——为什么 Go 特别需要编译期插桩（语言特性决定的，不是偏好问题）、`-toolexec` 这个钩子如何工作、以及为什么以前的手写 SDK 和 eBPF 两条路都不够好。对正在为 Go 服务发愁「怎么自动埋点」的团队，这决定了未来一两年该等什么、现在该忍什么。

---

标准只有在被广泛采用时才真正有用，而采用只有在工具链足够顺手时才真正发生。我想，如果当初推行[国际单位制](https://en.wikipedia.org/wiki/International_System_of_Units)时，你得自己造一台秤才能称出「千克」，这套单位大概不会太受欢迎。

如果你在 Go 里用 [OpenTelemetry](https://opentelemetry.io/docs/languages/go/)，应该很熟悉配置插桩库的麻烦——想让知名的开源组件自动产生遥测数据，就得逐个配置。由于 Go 是编译型语言，你目前只有两个选项[1](https://opentelemetry.io/blog/2025/go-compile-time-instrumentation/#fn:1)：

- 用一个独立二进制去分析你的 Go 进程，在应用的钩子上挂载 eBPF 程序——见 [opentelemetry-go-instrumentation](https://github.com/open-telemetry/opentelemetry-go-instrumentation/)。
- 在代码里手工配置插桩库，例如参见 [Instrument the HTTP server](https://opentelemetry.io/docs/languages/go/getting-started/#instrument-the-http-server)。

由于各种原因，在你的环境里这两个选项可能都不可行，或者都不是最优解。不过，情况即将改变！

> 💡 **译注**：为什么 Go 特别难做「零代码」？因为 JVM 和 Python 这类语言在运行时还有一层可以介入的东西——字节码、解释器、或者 `java -javaagent` 这样的挂载点，agent 可以在类加载时改写方法体。Go 编译出来就是一个静态链接的原生二进制，没有类加载器、没有字节码，进程启动后结构就固定了。所以「不改代码就插桩」在 Go 里只有两条路：要么从外部用 eBPF 观测系统调用和函数入口（能看到现象，但拿不到应用语义，比如 HTTP 路由、gRPC 方法名），要么在**编译之前**改源码。编译期插桩走的是后者，因此它既能拿到语义，又不需要开发者改代码。
>
> 那 eBPF 方案为什么不算够用？因为它依赖内核版本与符号信息（uprobes 需要函数符号未被裁剪），对静态编译、strip 过的二进制常常失效，而且它给出的是「在这里发生了什么」，不是「这是哪个 HTTP 路由的哪个 handler」——缺少业务语义的 span 在追踪里价值有限。

## 开放标准的核心是产业协作

过去几个月里，OpenTelemetry 收到的捐赠提案不是一个，而是两个，来自行业领先者，都是为了解决上面这个问题，让 Go 应用能够用上零代码、厂商中立的编译期插桩。这两份提案是：

- 阿里巴巴捐赠的 [opentelemetry-go-auto-instrumentation](https://github.com/alibaba/opentelemetry-go-auto-instrumentation)（[提案](https://github.com/open-telemetry/community/issues/2344)）
- Datadog 捐赠的 [Orchestrion](https://github.com/datadog/orchestrion)（[提案](https://github.com/open-telemetry/community/issues/2497)）

我们非常感谢阿里巴巴和 Datadog 的这两份捐赠提案。这再次说明，更广泛的业界正在向 OpenTelemetry 定义的标准收敛。

编译期插桩利用标准 Go 工具链的 `-toolexec` 机制，在源码被交给 Go 编译器之前重写它，把所有相关位置的插桩都加上（包括依赖项以及 Go 标准库）。

下图示意这条链路的工作方式——关键点在于「改写发生在编译之前」：

{{< figure src="/images/posts/cncf/1131-alibaba-datadog-and-quesma-join-forces-on-go-compile-time-instrumentation/01-compile-time-flow.svg"
    caption="Go 编译期插桩的执行链路：go build 通过 -toolexec 钩子先改写源码（含依赖与标准库），再交给未改动的官方编译器，最终产出启动即可按 OTLP 导出的二进制。" >}}

这次公告最令人兴奋的部分在于：**胜出的不会是阿里巴巴的方案，也不会是 Datadog 的方案**。本着开源协作的真正精神，这两家组织决定联手，投入必要资源来启动一个新的 [Go Compile-Time Instrumentation SIG](https://github.com/open-telemetry/community/blob/main/projects/go-compile-instrumentation.md)，目标是提供一个统一的、厂商中立的方法——吸取两个方案各自最好的部分，让整个社区受益。Quesma 将提供进一步的支持与贡献，带来它在 [instrgen](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/dafdad14b7858c7f491c8cb72e4bc7deaf9378e3/instrgen/README.md) 上的经验——那是 OpenTelemetry 早期基于 `-toolexec` 提供 Go 编译期插桩的实验性方案，将在这个 SIG 的初期工作中被取代。

> 💡 **译注**：这里「被取代（superseded）」是个好消息，而不是重复造轮子。`instrgen` 是 OpenTelemetry 自己的实验品，它证明了 `-toolexec` 这条路可行，但作为实验项目缺少生产级的规则库与维护人力；阿里巴巴的方案与 Orchestrion 则在各自产品里被真实业务打磨过（前者服务阿里内部大量 Go 服务，后者是 Datadog 的 Go 自动插桩基础）。把三者合成一个 SIG，本质是把「验证过可行性」与「验证过可用性」的两批经验合到一起——这也是为什么公告强调「vendor-neutral」：单一厂商的方案容易偏向自家后端支持的语义，中立方案才能保证导出到任意 OTLP 后端时行为一致。
>
> 顺带说明 `-toolexec` 为什么是合适的切入点：它是 `go build` 的官方参数，允许你在**每次调用编译器/汇编器/链接器时**插入一个包装程序。因此它既能介入自有代码，也能介入 `go.sum` 里的第三方模块和标准库——不需要 fork 依赖，也不需要 vendor 目录打补丁。代价是构建变慢（每次编译多一层进程调用）和版本跟踪成本（Go 内部工具链的接口变动需要跟进）。

长期来看，这个 SIG 将聚焦于：

- 开发编译器插件或增强功能，自动注入插桩代码，保证运行时性能开销最小，并与现有 Go 项目兼容。
- 提供标准化的插桩模式，与 OpenTelemetry 及其他监控框架对齐。

如果你有兴趣参与贡献，或者只是想了解更多，下面是关于这个 SIG 的一些有用信息：

- GitHub 仓库：[opentelemetry-go-compile-instrumentation](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation)
- CNCF Slack：[#otel-go-compt-instr-sig](https://cloud-native.slack.com/archives/C088D8GSSSF)
- 会议：每隔一个周四，UTC 08:00 – 09:00（订阅[这个 Google Group](https://groups.google.com/a/opentelemetry.io/g/calendar-go) 获取日历邀请，或阅读[我们的社区日历](https://github.com/open-telemetry/community/?tab=readme-ov-file#calendar)了解更多）

我们期待看到这个新 SIG 开始运转，也迫不及待想看到这次了不起的协作结出果实！

---

1. 除非你想「自己造秤」，也就是 OpenTelemetry 的对应物——手工给第三方库做插桩。[↩︎](https://opentelemetry.io/blog/2025/go-compile-time-instrumentation/#fnref:1)

## 总结

- **这是一次「竞品合并」而非「选型」**：阿里巴巴与 Datadog 都带来了可用的方案，最终选择在 OpenTelemetry 下合并成厂商中立方案，避免 Go 生态再分裂出两套互不兼容的自动插桩。
- **技术路线是编译期源码重写，不是运行时注入**：借助 `-toolexec` 在编译器之前改源码，因此能覆盖依赖库与标准库——这正是手写 SDK 做不到、eBPF 也拿不到语义的那部分。
- **对使用者的实际影响**：理想状态下只需换一个构建命令，就能获得与手写 SDK 一致的 trace/metric/log，且无需为每个框架手动配置 exporter 与 propagator。
- **代价要提前知道**：构建时间会变长，插桩质量依赖规则库对库版本的覆盖，Go 工具链升级时插桩层需要跟进；对构建时长敏感的大型单体仓库，应先在 CI 里做基线测量。
- **现在能做什么**：关注 `opentelemetry-go-compile-instrumentation` 仓库与双周会；若卡在 eBPF 方案的语义缺失或手写 SDK 的维护成本上，这是接下来最值得押注的方向。

一句话概括：Go 的可观测性短板不是缺 API，而是缺一个「不用改代码就能自动埋点」的可靠入口——这个 SIG 就是要把它做成标准的一部分。
