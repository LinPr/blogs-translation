# OpenTelemetry Go 编译期插桩 v1 发布

> 原文标题：Announcing v1 of OpenTelemetry Go Compile-Time Instrumentation
> 原文链接：<https://opentelemetry.io/blog/2026/go-compile-time-instrumentation-v1/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 社区发布 Go 编译时埋点（Compile-Time Instrumentation）的首个稳定版本 v1
- 需要内核 eBPF 支持，覆盖范围受限于 eBPF 能力
- 用户可通过规则格式扩展对新库的支持，而无需修改 otelc 核心代码
- 无需重新构建，可对已有二进制埋点
- 灵活度高，可自定义业务 Span 和属性

## 导读

如果你写 Java、Python、Node.js 或 .NET，多年来已经可以在不修改应用代码的前提下为应用接入 OpenTelemetry：启动时挂载一个 agent，遥测数据就开始流出。Go 一直是例外。Go 程序编译成单个静态二进制，启动时没有运行时可供挂钩，因此 Go 开发者只能手工插桩，或者借助进程外的 eBPF agent。（全文分 7 个小节展开。）

---

这一空白正在补上。OpenTelemetry 社区宣布 [OpenTelemetry Go 编译期插桩](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation) 的首个稳定版本发布。当我们在 2025 年初[宣布这个 SIG](https://opentelemetry.io/blog/2025/go-compile-time-instrumentation/) 时，Alibaba 与 Datadog 联手，要构建一种统一、厂商中立的、在构建期为 Go 做插桩的方式。v1 就是这个项目的首个稳定版本。

如果你构建并运行 Go 服务，只需在构建二进制或容器镜像的方式上改一行，就能为应用及其依赖获得 OpenTelemetry 的 traces 和 metrics，且无需改代码。对平台工程师或 SRE 而言，这意味着无需等待每个团队各自给代码插桩，就能为整个机群的服务补上可观测性。

## 什么是 Go 编译期插桩？

Go 编译成单个静态二进制，长久以来这让自动插桩比解释型语言更难。本项目在构建期间挂入标准 Go 工具链（通过其 `-toolexec` 机制），在代码、依赖以及标准库被编译时把 OpenTelemetry 插桩注入进去。没有独立的 agent，运行时也没有要挂载的东西。

对你的意义是：无需改源码即可获得遥测，插桩被直接编译进二进制。你的应用代码无需关心插桩，同时还能覆盖你并不拥有的第三方库。

## v1 的关键能力

- **零代码插桩**：无需手工改代码，即可为应用及其依赖插桩。
- **编译期注入，无额外运行时开销**：插桩被编译进二进制，而非运行时挂载。
- **第三方与标准库覆盖**：可为你不拥有的依赖和标准库包插桩。
- **v1 支持的插桩**：常见库和框架，包括 `net/http`、`database/sql`、gRPC、Redis，以及 Go runtime metrics，后续还会持续增加。完整最新列表见[支持的库](https://opentelemetry.io/docs/zero-code/go/compile-time/supported-libraries/)。
- **基于规则且可扩展**：通过 SIG 的 instrumentation-rule 格式即可为新库添加支持。参见[插桩指南](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation/blob/v1.0.0/docs/instrument-guide.md)和[规则参考](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation/blob/v1.0.0/docs/rules.md)。
- **符合语义约定**：产出的遥测遵循当前 OpenTelemetry 语义约定。
- **CI/CD 友好**：可在开发期运行，或直接放入构建流水线。

> 💡 **译注**：Semantic Conventions（语义约定 / SemConv）是 OTel 对遥测属性名与取值的统一约定（如 `http.request.method`、`db.system`），便于跨语言、跨后端的数据可关联、可查询。

## 快速上手

项目附带一个名为 `otelc` 的命令行工具，它封装了标准 Go 工具链。构建改动只有一行：在原本运行 `go build` 的地方改为运行 `otelc go build`。`go` 之后的所有参数都会转发给工具链，因此构建的其余部分保持不变；同样的替换也适用于容器构建。默认情况下，`otelc` 会自动发现你模块中受支持的库并插桩，无需配置，无需改代码。

要安装 `otelc`、通过它构建应用并查看产出的遥测，请遵循[快速入门指南](https://opentelemetry.io/docs/zero-code/go/compile-time/getting-started/)。其他内容——配置、支持的库、问题排查——请见[编译期插桩文档](https://opentelemetry.io/docs/zero-code/go/compile-time/)。

## 什么时候该用它？

如果你编写或运维 Go 服务，现在有三种互补的方式获取 OpenTelemetry 遥测，编译期插桩正是成立公告里承诺的第三种：

- **编译期插桩（本项目）**：适用于可以重新构建应用，且希望不改代码、无额外运行时开销、覆盖依赖与标准库的场景。
- **eBPF 插桩（[OpenTelemetry eBPF Instrumentation，即 OBI](https://opentelemetry.io/docs/zero-code/obi/)）**：适用于无法重新构建二进制，或希望从进程外做零代码、多语言插桩的场景。
- **用 [OpenTelemetry Go API](https://opentelemetry.io/docs/languages/go/) 手工插桩**：适用于自定义 span 和领域特定遥测，可与其他两种组合使用。

v1 发布的是一组聚焦的插桩，而非整个 Go 生态的全集，覆盖范围会随每个版本扩展。如果你依赖的库尚未覆盖，可以为它加一条规则，或把编译期插桩与手工 span 结合使用。上述三种方式以不同手段解决相互重叠的问题，因此我们正与 OBI 和 Go SIG 合作撰写后续文章，深入比较它们。

## 下一步

v1 覆盖了编译期方案的核心。接下来的优先事项：

- **更多插桩**：扩展对常用 Go 库和框架的覆盖，让更多应用在换上 `otelc` 后即刻可用。
- **基于 Registry 的发现**：利用现有的 [OpenTelemetry Registry](https://opentelemetry.io/ecosystem/registry/) 发现并分发插桩，让你无需等待新的 `otelc` 版本即可获得对新库的支持。
- **性能**：持续降低构建期与运行时成本。
- **采用与认知**：投入文档、示例和布道，让团队知道有这个工具以及如何融入构建。

## 参与其中

编译期插桩已是 v1，塑造其未来走向的最佳方式就是亲自使用并参与进来。

- **试用并反馈结果。** 把 `otelc` 加入一次构建，在项目的 [GitHub discussions 和 issues](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation) 分享哪些可行、哪些不行。真实反馈驱动路线图。
- **为你使用的库做插桩。** 覆盖范围通过 SIG 的规则格式扩展；[插桩指南](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation/blob/v1.0.0/docs/instrument-guide.md)会带你走一遍添加流程。
- **加入 SIG。** 在 CNCF Slack 的 [#otel-go-compile-instrumentation](https://cloud-native.slack.com/archives/C088D8GSSSF) 和 SIG 例会中找到我们。

## 致谢

走到 v1 是整个 Go 编译期插桩 SIG 的里程碑。感谢推动此次稳定版的维护者们，包括 [Xabier Martinez](https://github.com/txabman42)（Cabify）、[Yi Yang](https://github.com/y1yang0)（Alibaba）、[Haibin Zhang](https://github.com/NameHaibinZhang)（Alibaba）和 [Dario Castañé](https://github.com/darccio)（Datadog），以及所有贡献代码、规则、文档和反馈的人。

特别感谢 [Azhar Momin](https://github.com/amazingakai)，他通过 [LFX Mentorship 项目](https://mentorship.lfx.linuxfoundation.org/project/3e530f5c-12f3-4321-836a-39de799a4d15)加入，如今已成为最活跃的贡献者之一并担任 approver。

下图示意 Go 三种插桩方式的关系：

```
                Go 服务获取 OTel 遥测的三种互补方式

  ┌─────────────────────────┐   ┌─────────────────────────┐   ┌─────────────────────────┐
  │  编译期插桩 (本项目)      │   │  eBPF 插桩 (OBI)         │   │  手工插桩 (Go API)       │
  │                         │   │                         │   │                         │
  │  构建: otelc go build   │   │  进程外, 内核挂钩         │   │  代码里显式写 span       │
  │  插桩编译进二进制        │   │  无需重新构建二进制       │   │  覆盖自定义/领域逻辑      │
  │  覆盖依赖 + 标准库        │   │  多语言通用              │   │  可与前两者组合           │
  └────────────┬────────────┘   └────────────┬────────────┘   └────────────┬────────────┘
               │                              │                            │
               └──────────────────────────────┴────────────────────────────┘
                                              │
                                              ▼
                                   OpenTelemetry traces / metrics
```

---

## 总结

**关键结论**

- OpenTelemetry 社区发布 Go 编译时埋点（Compile-Time Instrumentation）的首个稳定版本 v1
- 需要内核 eBPF 支持，覆盖范围受限于 eBPF 能力
- 用户可通过规则格式扩展对新库的支持，而无需修改 otelc 核心代码

**行文脉络**

- 什么是 Go 编译期插桩？
- v1 的关键能力
- 快速上手
- 什么时候该用它？
- 下一步
- 参与其中
- 致谢

*（本段由正文结构与核心要点自动整理。）*
