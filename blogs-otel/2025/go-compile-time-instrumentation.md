# Alibaba、Datadog 与 Quesma 携手推进 Go 编译期插桩

> 原文标题：Alibaba, Datadog, and Quesma Join Forces on Go Compile-Time Instrumentation
> 原文链接：<https://opentelemetry.io/blog/2025/go-compile-time-instrumentation/>
> 发布日期：2025-03-11

---

## 核心要点

- Quesma 也将加入并贡献其在 instrgen 方面的经验
- 这种方式无需修改代码，不依赖 eBPF，在编译时完成所有工作
- 这是开源协作精神的完美体现，不同厂商为了社区利益共同推进标准化

## 导读

Quesma 也将加入并贡献其在 instrgen 方面的经验；这种方式无需修改代码，不依赖 eBPF，在编译时完成所有工作；这是开源协作精神的完美体现，不同厂商为了社区利益共同推进标准化。全文分 1 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

标准只有在被广泛采用时才有用，而采用只有在配套工具便利时才有效。我想，如果引入 [国际单位制（SI）](https://en.wikipedia.org/wiki/International_System_of_Units) 时你必须自己造一台秤来以千克称重，它也不会太流行！

如果你在 [Go 中使用 OpenTelemetry](https://opentelemetry.io/docs/languages/go/)，应该熟悉配置插桩库以从知名开源组件自动生成遥测数据的挑战。由于 Go 是编译型语言，目前你有两个选择[^1]：

- 使用一个独立二进制，分析你的 Go 进程并把 eBPF 程序挂载到应用中的钩子上——参见 [opentelemetry-go-instrumentation](https://github.com/open-telemetry/opentelemetry-go-instrumentation/)。
- 在代码中手动配置插桩库，例如参见 [插桩 HTTP 服务器](https://opentelemetry.io/docs/languages/go/getting-started/#instrument-the-http-server)。

出于各种原因，这些选项在你的环境中可能都不可行或不理想。不过，情况即将改变！

## 开放标准核心的产业协作

过去几个月，OpenTelemetry 收到了不止一份，而是两份来自行业领导者的捐献提案，旨在解决上述问题，在 Go 应用中实现零代码、厂商中立的编译期插桩。它们是：

- Alibaba 的 [opentelemetry-go-auto-instrumentation](https://github.com/alibaba/opentelemetry-go-auto-instrumentation) [捐献提案](https://github.com/open-telemetry/community/issues/2344)
- Datadog 的 [Orchestrion](https://github.com/datadog/orchestrion) [捐献提案](https://github.com/open-telemetry/community/issues/2497)

我们非常感谢 Alibaba 和 Datadog 提出这些捐献提案。这再次表明更广泛的行业正在向 OpenTelemetry 定义的标准汇聚。

编译期插桩利用标准 Go 工具链的 `-toolexec` 机制，在 Go 源码传递给编译器之前重写它，在所有相关位置（包括依赖和 Go 标准库）添加插桩。

> 💡 **译注**：`-toolexec` 是 `go build` 留给外部程序的钩子：编译每个包时，Go 都通过它来调用 `compile`、`link` 等工具。套一层包装器上去，就能在源码进入编译器之前改写 AST，因此连 `net/http`、`database/sql` 这类依赖和标准库都能被插桩。这是 eBPF 之外唯一能做到「零代码改动又覆盖三方库」的路径，代价是必须在构建期完成，无法像 eBPF 那样对已编译好的二进制事后挂载。

这项公告最激动人心的部分是，最终"胜出"的不会是 Alibaba 或 Datadog 的方案。本着开源协作的真正精神，两家组织决定携手投入必要资源，共同创建一个新的 [Go 编译期插桩 SIG](https://github.com/open-telemetry/community/blob/c5047e230dcd918218de73a05ffdc52db158dc1a/projects/go-compile-instrumentation.md?from_branch=main)，旨在提供统一、厂商中立的方案，汲取两种方案各自的优点，造福整个社区。Quesma 也将以进一步贡献支持他们，带来 [instrgen](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/dafdad14b7858c7f491c8cb72e4bc7deaf9378e3/instrgen/README.md) 的经验——这是 OpenTelemetry 早期基于 `-toolexec` 的 Go 编译期插桩实验方案，将作为该 SIG 初期工作的一部分被取代。

从更长期看，该 SIG 将聚焦：

- 开发编译器插件或增强功能，自动注入插桩代码，确保最小的运行时性能开销并与现有 Go 项目兼容。
- 提供与 OpenTelemetry 及其他监控框架对齐的标准化插桩模式。

如果你有兴趣贡献，或只是想了解更多，以下是该 SIG 的一些有用信息：

- GitHub 仓库：[opentelemetry-go-compile-instrumentation](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation)
- CNCF Slack：[#otel-go-compt-instr-sig](https://cloud-native.slack.com/archives/C088D8GSSSF)
- 会议：每隔一周的周四 UTC 时间 08:00 – 09:00（订阅 [此 Google Group](https://groups.google.com/a/opentelemetry.io/g/calendar-go) 获取日历邀请，或阅读更多关于[我们的社区日历](https://github.com/open-telemetry/community/?tab=readme-ov-file#calendar)）

我们期待看到这个新 SIG 运作，也迫不及待想看到这项出色协作的成果！

[^1]:
    除非你想"自己造秤"，或者说 OTel 的等价做法——手动为第三方库做插桩。

---

## 总结

**关键结论**

- Quesma 也将加入并贡献其在 instrgen 方面的经验
- 这种方式无需修改代码，不依赖 eBPF，在编译时完成所有工作
- 这是开源协作精神的完美体现，不同厂商为了社区利益共同推进标准化

**行文脉络**

- 开放标准核心的产业协作

*（本段由正文结构与核心要点自动整理。）*
