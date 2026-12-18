# 声明式配置之旅：为什么在 tracing 中忽略健康检查端点花了 5 年

> 原文标题：The Declarative configuration journey: Why it took 5 years to ignore health check endpoints in tracing
> 原文链接：https://opentelemetry.io/blog/2025/declarative-config/
> 发布日期：2025

---

## 核心要点

- 早期 OpenTelemetry 依赖环境变量进行配置，但随着复杂配置需求增长，环境变量的局限性日益明显
- 声明式配置通过 YAML 文件定义设置，支持树状结构的复杂配置，从根本上改变了配置方式
- 实验性：当前为实验阶段（file_format: '1.0-rc.1'），API 可能变化
- 用于根据 span 属性动态决定采样行为的采样器，支持
- 语言无关：一份配置文件可用于所有支持的 SDK
- 结构化：支持树状结构，适合复杂配置场景

## 导读

过去几年里，Java OpenTelemetry 最持续且最受欢迎的功能请求之一，就是能够高效地[为健康检查端点丢弃 spans](https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues/1060)——以及其他任何低价值、推高成本的端点。这个 issue 最早于 2020 年 8 月提出，但长期以来一直没有一个完整的解决方案。为什么解决这个看似简单的问题花了我们五年时间？答案在于 OpenTelemetry 配置系统的基本原则，以及通向更稳健、更灵活方案——声明式配置——的演进之路。（全文分 7 个小节展开。）

---

从一开始，OpenTelemetry 就依赖环境变量进行配置，这一选择源于环境变量在所有语言中的通用性和易解析性。然而，随着更复杂配置场景的需求增长，基于简单字符串的环境变量的局限性日益凸显，使得高级配置变得繁琐且难以管理。

于是有了声明式配置（declarative configuration）——一种利用 YAML 文件定义 OpenTelemetry 设置的强大演进。这种转变允许从任何树形数据源读取配置，从根本上改变了我们处理复杂配置的方式。本文将探讨声明式配置如何优雅地解决过去的难题，并以 Java 中排除健康检查等实际用例展示其即时效果。

## 快速上手

配置文件与语言无关，因此只要创建一个文件，就可以在所有 SDK 中使用。唯一的例外是带有具体语言名称的参数，这些参数只对该语言有效（例如 `instrumentation/development.java.spring_batch`）。请注意，声明式配置目前仍处于**实验性**阶段，相关内容可能还会变化。

以下是一个基本配置文件示例，可用于快速上手：

```yaml
file_format: '1.0-rc.1'

resource:
  attributes_list: ${OTEL_RESOURCE_ATTRIBUTES}
  detection/development:
    detectors:
      - service: # 将根据 OTEL_SERVICE_NAME 添加 "service.instance.id" 和 "service.name"

propagator:
  composite:
    - tracecontext:
    - baggage:

tracer_provider:
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: ${OTEL_EXPORTER_OTLP_TRACES_ENDPOINT:-http://localhost:4318/v1/traces}

meter_provider:
  readers:
    - periodic:
        exporter:
          otlp_http:
            endpoint: ${OTEL_EXPORTER_OTLP_METRICS_ENDPOINT:-http://localhost:4318/v1/metrics}

logger_provider:
  processors:
    - batch:
        exporter:
          otlp_http:
            endpoint: ${OTEL_EXPORTER_OTLP_LOGS_ENDPOINT:-http://localhost:4318/v1/logs}
```

你只需将 `OTEL_EXPERIMENTAL_CONFIG_FILE=/path/to/otel-config.yaml` 传给应用，即可激活实验性的声明式配置选项。在本文撰写时，该变量仅适用于 Java agent 和 JavaScript。

## Java 中的声明式配置

现在让我们看看声明式配置在 Java 生态中的更广泛实现。作为这一领域的先行者，Java agent 2.21+ 已全面支持声明式配置，大多数插桩和功能已经可用。我们正在 2026 年内完成剩余功能的支持，你可以在[项目看板][java-project]上跟踪进展，并查看[尚未支持的功能列表][list-not-supported]。

无论你是全新开始，还是从环境变量迁移而来，都可以利用以下资源：

- 前一节中基本的（语言无关的）配置文件示例，在你不需要任何进一步定制时是最快的上手方式。
- [迁移配置文件][migration-file] 将旧的环境变量映射到 YAML schema，可作为已使用环境变量配置工作负载的直接替代。
- [完整配置文件][full-file]（“kitchen sink”）展示了整个 schema，并以注释形式附带文档说明。适合想查看所有可用选项及其默认值的用户。

以上文件对任何支持声明式配置的语言都适用。

此外，Java agent 有许多特有的设置会放入配置文件的 instrumentation 部分。例如，如果你的应用中有系统属性 `otel.instrumentation.spring-batch.experimental.chunk.new-trace`，可以去掉 `otel.instrumentation` 前缀，按 `.` 分割、并将 `-` 转为 `_`，从而创建声明式配置文件：

```yaml
file_format: '1.0-rc.1'

# ...

instrumentation/development:
  java:
    spring_batch:
      experimental:
        chunk:
          new_trace: true
```

配置就绪后，开发者可以像往常一样使用 Java 插桩，将遥测数据发送到选定的可观测性后端。此外，声明式配置文件还提供了扩展和添加更多参数的灵活性，允许对可观测性设置进行高度定制和精细控制。

## 健康检查排除

如引言所述，Java 社区中最受欢迎的功能请求之一，就是能够排除健康检查（或其他不重要、嘈杂的资源）生成 traces。

为此，你需要在 `tracer_provider` 配置中添加一个新的 `sampler` 块，如下所示：

```yaml
file_format: '1.0-rc.1'

# ... 其余配置 ....

tracer_provider:
  # 配置采样以排除健康检查端点。
  sampler:
    rule_based_routing:
      fallback_sampler:
        always_on:
      span_kind: SERVER
      rules:
        # 规则匹配时采取的动作。必须是 DROP 或 RECORD_AND_SAMPLE。
        - action: DROP
          # 要匹配的 span 属性。
          attribute: url.path
          # 用于比较 span 属性的模式。
          pattern: /actuator.*
# ... 其余 tracer_provider 配置 ...
```

有关可用选项的更多细节，请参见 [Java sampler 文档][java-sampler]。

你可以自己动手试试：

1. 保存[完整配置][complete-config]
2. 使用 `-Dotel.experimental.config.file=/path/to/otel-config.yaml` 运行 Java agent

> 💡 **译注**：Sampler（采样器）决定哪些 span 会被记录和上报。`DROP` 表示直接丢弃，不记录；`RECORD_AND_SAMPLE` 表示记录并采样。基于规则的采样（rule_based_routing）允许根据 span 属性（如 `url.path`）灵活调整采样策略，从而在不修改应用代码的前提下剔除低价值遥测。

## 可用性

了解声明式配置后，你可能会想知道它在哪些地方可用、如何开始使用。你可以在[文档][declarative-docs]中找到入门指南和支持的语言。截至本文撰写时，Java 已完全合规，PHP、JavaScript 和 Go 部分合规。要查看最新状态，请查阅[合规矩阵][compliance-matrix]或[各语言实现跟踪 issue][tracking-issue]。

### Java

如前所述，[Java][java-declarative-config] 中的声明式配置是实验性的，但已可使用。可使用前面讨论的示例来设置新配置。如有问题或反馈，请在 CNCF Slack 的 [`#otel-java`][slack-java] 频道交流。

_给其他语言维护者的提示：创建一个桥接模块，将声明式配置设置和环境变量适配到统一接口是很有用的。Java 中的对应实现是 [Declarative Config Bridge][java-bridge]。_

### JavaScript

JavaScript SDK 中的实现正在开发中。已创建一个名为 [opentelemetry-configuration][js-package] 的新包，它同时处理环境变量和声明式配置。采用这种方式后，用户在环境变量和配置文件之间切换时无需更改插桩，因为新包会返回相同的配置模型。目前，该配置包正被添加到其他插桩包中，以便利用声明式配置。如有问题，请在 CNCF Slack 的 [`#otel-js`][slack-js] 频道交流。

### PHP

PHP 实现部分合规，你可以通过[从配置文件初始化][php-docs]开始使用。如需帮助或反馈，请在 CNCF Slack 的 [`#otel-php`][slack-php] 频道交流。

### Go

Go 有声明式配置的[部分实现][go-package]。每个支持的 schema 版本都有对应的包目录。例如，导入 `go.opentelemetry.io/contrib/otelconf/v0.3.0` 可以获得支持 0.3.0 版本配置 schema 的代码。你可以在[包索引][go-package-index]中找到所有可用版本。如有使用问题，请在 CNCF Slack 的 [`#otel-go`][slack-go] 频道交流。

## 这段旅程

那么，为什么在 tracing 中忽略健康检查端点实际上花了我们五年时间？

走向声明式配置——以及随之而来的健康检查排除方案——的旅程，凸显了 OpenTelemetry 的一项核心原则：通过严谨的规范构建可持续的解决方案。

从一开始，OpenTelemetry 依赖环境变量虽然普遍可用，但对于高级配置而言日益复杂。最终新增环境变量被禁止使用，留下了一个需要更稳健方案来填补的空白。

我们在本文中介绍的替代方案就是声明式配置。制定并就精确的语法和语义达成一致，是一个耗时且有时令人疲惫的过程。例如，我们就环境变量如何嵌入讨论了多个提案，最终才确定使用 `${OTEL_EXPORTER_OTLP_ENDPOINT:-http://localhost:4318}` 的当前方案。

这一过程是 OpenTelemetry 社区运作方式的有力案例研究。它证明了达成共识、促进协作，以及在多样化项目中引入重大新功能并推动其实现所需的集体努力。

## 声明式配置的下一步

声明式配置的旅程远未结束。我们当前的重点是大幅扩展语言支持，这对于确保开发者无论偏好哪种工具都能从声明式方法中受益至关重要。

我们非常渴望在继续开发和完善这些功能时获得用户反馈。我们鼓励你开始尝试当前实现，并主动反馈任何缺失的功能、痛点或改进方向。这种协作方式将帮助我们优先安排开发工作，并确保所构建的方案真正满足社区需求。你可以在 CNCF Slack 的 [`#otel-config-file`][slack-config] 频道分享反馈或提问。

除了提供反馈外，还有其他方式参与并推动声明式配置的发展。每个 OpenTelemetry SDK 都有专门的[特别兴趣小组（SIG）][sigs]负责其实现。加入这些 SIG 是了解开发现状、参与讨论、识别贡献机会的直接途径。无论是代码贡献、文档改进，还是分享你的使用经验，每一份贡献都有助于推动声明式配置生态的发展。你的积极参与是培育一套适用于现代应用开发的稳健且多功能工具的关键。

期待你的反馈！

## 附加资源

要了解更多关于声明式配置的工作，可以探索以下附加资源：

- [Simplifying OpenTelemetry with Configuration - Alex Boten, Honeycomb & Jack Berg, New Relic][yt-config]
- [声明式配置文档](https://opentelemetry.io/docs/languages/sdk-configuration/declarative-configuration/)
- [声明式配置仓库][declarative-repo]

[drop-spans-issue]:
  https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues/1060
[java-project]: https://github.com/orgs/open-telemetry/projects/151
[migration-file]:
  https://github.com/open-telemetry/opentelemetry-configuration/blob/db08177916083273421c1fd10247b63badd6a87a/examples/otel-sdk-migration-config.yaml?from_branch=main
[full-file]:
  https://github.com/open-telemetry/opentelemetry-configuration/blob/28784d4ea2054f95affe3912189ccd51ee6aea3a/schema-docs.md?from_branch=main
[java-sampler]:
  https://github.com/open-telemetry/opentelemetry-java-contrib/tree/b7a327218c8cf0928c8cb2198e5fa764d530afda/samplers?from_branch=main
[complete-config]:
  https://gist.github.com/zeitlinger/09585b1ab57c454f87e6dcb9a6f50a5c
[declarative-docs]: /docs/languages/sdk-configuration/declarative-configuration
[compliance-matrix]:
  https://github.com/open-telemetry/opentelemetry-specification/blob/af2606810c19c31850738d1fd105b4eca7aa8c98/spec-compliance-matrix.md?from_branch=main#declarative-configuration
[java-declarative-config]: /docs/zero-code/java/agent/declarative-configuration/
[slack-java]: https://cloud-native.slack.com/archives/C014L2KCTE3
[slack-js]: https://cloud-native.slack.com/archives/C01NL1GRPQR
[slack-php]: https://cloud-native.slack.com/archives/C01NFPCV44V
[slack-go]: https://cloud-native.slack.com/archives/C01NPAXACKT
[slack-config]: https://cloud-native.slack.com/archives/C0476L7UJT1
[java-bridge]:
  https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/3c573ea4492a5f25e0f482eb523f829d318d0027/declarative-config-bridge?from_branch=main
[js-package]:
  https://github.com/open-telemetry/opentelemetry-js/tree/ad92be4c2c1094745a85b0b7eeff1444a11b1b4a/experimental/packages/configuration?from_branch=main
[php-docs]:
  https://github.com/open-telemetry/opentelemetry-php/tree/08f0dc1afb23f7ff634cda54de4af8e779e11fe1/src/Config/SDK?from_branch=main#initialization-from-configuration-file
[go-package]:
  https://github.com/open-telemetry/opentelemetry-go-contrib/tree/848eb220bc83bb81d77383bbf39ebd86b5034407/otelconf?from_branch=main
[go-package-index]: https://pkg.go.dev/go.opentelemetry.io/contrib/otelconf
[sigs]:
  https://github.com/open-telemetry/community?tab=readme-ov-file#implementation-sigs
[yt-config]: https://www.youtube.com/watch?v=u6svjtGpXO4
[declarative-repo]:
  https://github.com/open-telemetry/opentelemetry-configuration
[list-not-supported]:
  /docs/zero-code/java/agent/declarative-configuration/#not-yet-supported-features
[tracking-issue]:
  https://github.com/open-telemetry/opentelemetry-configuration/issues/100

---

## 总结

**关键结论**

- 早期 OpenTelemetry 依赖环境变量进行配置，但随着复杂配置需求增长，环境变量的局限性日益明显
- 声明式配置通过 YAML 文件定义设置，支持树状结构的复杂配置，从根本上改变了配置方式
- 实验性：当前为实验阶段（file_format: '1.0-rc.1'），API 可能变化

**行文脉络**

- 快速上手
- Java 中的声明式配置
- 健康检查排除
- 可用性
- 这段旅程
- 声明式配置的下一步
- 附加资源

*（本段由正文结构与核心要点自动整理。）*
