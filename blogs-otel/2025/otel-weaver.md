# 设计驱动可观测性：用 OpenTelemetry Weaver 解锁一致性

> 原文标题：Observability by Design: Unlocking Consistency with OpenTelemetry Weaver
> 原文链接：<https://opentelemetry.io/blog/2025/otel-weaver/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Weaver 是一个开源 CLI 和自动化平台，用于管理、验证和演进语义约定（Semantic Conventions）
- 它帮助团队实践"可观测性即设计"理念，通过类型安全和自动化方式确保遥测数据的一致性和可靠性
- 用户也可以创建自定义注册表，扩展或覆盖官方约定，并进行静态和实时合规性检查

## 导读

OpenTelemetry Weaver 是一个开源 CLI 和自动化平台，用于管理、验证和演进语义约定（Semantic Conventions）；它帮助团队实践"可观测性即设计"理念，通过类型安全和自动化方式确保遥测数据的一致性和可靠性；用户也可以创建自定义注册表，扩展或覆盖官方约定，并进行静态和实时合规性检查。全文分 6 个小节展开。

---

> [!NOTE] TL;DR
>
> OpenTelemetry Weaver 帮助团队构建"设计驱动可观测性"（observability by design），通过语义约定（semantic conventions）实现一致、类型安全且自动化的遥测。借助 Weaver，你可以定义、校验并演进你的遥测 schema，确保系统间的可靠性与清晰度。

## 为什么一致性很重要：语义约定登场

你是否经历过……

- 一次部署因为某个指标名变更，而让既有告警或仪表盘失效？
- 因为不同团队对同一事物使用不同的指标名，而写出过于复杂的查询？
- 由于插桩缺失或不清不楚，在生产问题排查上耗费数小时？
- 团队为解读未文档化或不一致的指标而苦恼？

如果其中任何一条听起来耳熟，你不是一个人。这些症状的根源是把遥测当作事后补丁，而非软件设计中有意识的一环。语义约定正是为此而生。

**语义约定（Semantic Conventions）** 是一组针对遥测数据的规则和标准命名。可以把它们想象成指标、traces 和 logs 的"语法"，这样所有人以及所有工具（包括你的工具链）都明白你所说的 `http.request.method`、`db.system.name` 或 `http.client.request.duration` 到底指什么。

> 💡 **译注**：语义约定（SemConv）是 OpenTelemetry 维护的一套统一命名规范，用于让不同语言、不同工具产生的遥测数据具有一致的字段名、单位和语义，从而实现跨工具互操作。

[OpenTelemetry Semantic Convention](https://opentelemetry.io/docs/specs/semconv/) 是一个庞大的开放目录，包含 900+ 个属性和信号，覆盖 70 多个领域，由 9 个特别兴趣小组（SIG）维护。这个开放目录确保了：

- **一致性**：一个名字，一处含义。
- **互操作性**：工具、团队和厂商之间能够相互理解。
- **自动化**：机器可读的标准使代码与文档生成、静态与实时合规检查等成为可能。

但跨团队、跨工具维护和演进这样一个注册表并不容易。这正是
[OTel Weaver](https://github.com/open-telemetry/weaver) 的用武之地。

## 设计驱动可观测性：一种现代工程实践

"设计驱动可观测性"指的是从软件开发生命周期（SDLC）的一开始就把可观测性融入其中。这通常被称为"可观测性左移"（observability shift left），因为它把可观测性关切在开发时间线上更早（更"左"）地处理——从部署后的监控前移到设计与开发阶段：

1. **设定明确目标**：预先定义可观测性目标。你需要哪些信号（signal）？
2. **自动化**：用工具从约定自动生成代码、文档、测试和 schema。
3. **校验**：在 CI/CD 中尽早发现可观测性问题，而不是在生产中。
4. **迭代**：基于真实反馈和不断演进的需求完善你的遥测。

换言之，**把遥测当作公开 API 对待**。如果你不会在版本之间破坏应用的 API，那就也别破坏你的遥测。

## OTel Weaver：赋能语义约定与设计驱动可观测性

**OTel Weaver** 是开源的 CLI 与自动化平台，帮助你管理、校验并演进语义约定与可观测性工作流。

Weaver 能为你做什么？

- **定义并版本化你的语义约定**：创建你自己的约定，或在 OTel 的基础上构建。对你的 schema 进行版本化，并与团队或社区共享。
- **基于策略的校验**：强制执行最佳实践——命名、稳定性、不可变性等。检测破坏性变更，维护质量。你甚至可以定义自己的策略！
- **实时插桩检查**：检查你的应用遥测是否符合你定义的 schema 和最佳实践。测量插桩覆盖率（类似代码覆盖率），以确保单元和集成测试确实在覆盖所有已插桩代码。从此不再在生产中错过关键信号。
- **代码与文档生成**：开箱即用地生成多种编程语言的 Markdown 文档和常量。我们还在推进更高级的方案，自动生成类型安全的插桩辅助代码（Go、Rust……），让集成更简单、更安全。
- **Diff 与演进**：通过自动 diff 和升级/降级支持，安全地演进你的遥测 schema。

> 定义：注册表（registry）是语义约定的集合，而语义约定是描述指标、日志、traces 等遥测数据应当如何命名与结构化的标准化定义。OpenTelemetry 维护着官方语义约定注册表，但团队、项目或厂商也可以定义并发布自己的自定义注册表，以满足特定需求。

Weaver 目前支持一种基本形式的多注册表机制，允许一个自定义注册表导入并覆盖另一个注册表（例如扩展官方 OTel 语义约定）。目前只支持两层：你的自定义注册表和一个依赖。这覆盖了许多常见场景，但我们知道在灵活性和协作上还有更大潜力。

## Weaver 实战：关键命令

上手 Weaver 很简单：它以预构建的二进制 CLI 形式提供（见
[releases 页面](https://github.com/open-telemetry/weaver/releases)）以及 Docker
[镜像](https://hub.docker.com/r/otel/weaver)，可随时接入任意 CI/CD 流水线或本地工作流。

### OTel 语义约定社区如何使用 Weaver

OTel 语义约定社区依赖 Weaver 作为构建、校验和演进官方注册表的主要工具。以下是社区使用的一些命令。

**检查官方 OTel 注册表：**<br/> Weaver 确保对注册表的每一次变更都一致、经过校验，并遵循核心策略。

```bash
weaver registry check -r registry-path
```

下面列出的是为 OTel 注册表实现的策略概览。

| **属性规则**                                              | **命名与结构**                      | **稳定性与演进**                              |
| ------------------------------------------------------- | ---------------------------------- | -------------------------------------------- |
| 注册表之外不允许出现属性                                  | 名称必须遵循格式规则                | 不允许移除元素                                |
| 属性上不设置要求级别                                      | ID 必须匹配命名模式                 | 不允许稳定性降级                              |
| 同一组内不允许重复属性                                    | 属性必须使用完全限定名               | 不允许类型或单位变更                          |
| 属性集必须不可变                                          | 不允许命名空间冲突                  | 定义需要标注稳定性                            |
| 稳定组中的实验性属性必须是 opt-in                         | 不允许常量名冲突                    | 枚举值一旦定义便不可更改                      |

**生成 Markdown 文档：**<br/> Weaver 自动生成你在 opentelemetry.io 上看到的人类可读文档。

```bash
weaver registry update-markdown -r registry-path --target=markdown
```

**生成插桩辅助代码：**<br/> 每个受支持的 OpenTelemetry SDK 都得益于以其母语自动生成的常量和代码，避免拼写错误和不一致。

例如，由 Weaver 为 Go 客户端 SDK 生成的代码可在此
[仓库](https://github.com/open-telemetry/opentelemetry-go/tree/3264bf171b1e6cd70f6be4a483f2bcb84eda6ccf/semconv?from_branch=main)
中找到。所用 Weaver 命令如下：

```bash
weaver registry generate -r registry-path -t templates-root-dir go
```

类似地，为 OpenTelemetry Semantic Conventions for Java 库生成的代码可见于该
[项目](https://github.com/open-telemetry/semantic-conventions-java)。Weaver 提供了一个与 Jinja2 兼容的嵌入式模板系统，带有大量自定义函数，便于为不同语言生成代码。

**跟踪变更与 schema 演进：**<br/> Weaver 跟踪注册表版本之间的 diff，以突出破坏性变更或改进。

```bash
weaver registry diff -r current-version-registry-path --baseline-registry previous-version-registry-path
```

**实时插桩检查与覆盖率：**<br/> 用户和维护者可以利用 Weaver
[live-check](https://github.com/open-telemetry/weaver/tree/4da6fa62e174e1f0df1a990234bd32f5018cb23a/crates/weaver_live_check?from_branch=main#readme)
应用是否正确发出了符合官方语义约定或自定义注册表（见下文）的遥测。

```bash
weaver registry live-check --registry registry-path
```

此命令会针对注册表生成一份应用所发出信号的合规报告。

![实时检查报告](<https://opentelemetry.io/blog/2025/otel-weaver/live-check.png)

Weaver `live-check` 不仅可用于校验应用对语义约定的合规性，还能直接在你的 CI/CD 工作流中应用到所链接的所有库上！除了基础模型合规性之外，自定义 Rego 策略还能实现组织特定的不变量与最佳实践检查。每个属性和信号在收到时都会经过策略引擎。例如，你可以为某个指标的取值范围定义策略，或要求某个属性的字符串值匹配某个正则。策略独立于语义约定注册表，因此可以按需为应用或库定义检查。

**用 `weaver emit` 模拟遥测**<br/> 插桩和构建仪表盘往往发生在不同时间，有时还是不同的人。这会拖慢你的可观测性工作：前端和 SRE 团队要等应用在预发布或生产环境中发出真实数据后才能构建有用的仪表盘或告警。Weaver 用 `emit` 命令解决了这个"鸡生蛋"问题。

```bash
weaver registry emit --registry registry-path --endpoint http://localhost:4317
```

此命令以 OTLP 格式生成示例遥测，可直接发送到你的 Collector、后端或可视化工具。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准数据传输协议，SDK 通过它把 traces、metrics、logs 等信号发送给 Collector 或后端。

### 自定义注册表：定义并校验你自己的遥测 schema

Weaver 驱动核心 OTel 注册表的同时，你也可以用它来定义和管理自己应用的遥测 schema。这意味着你可以复用并扩展现有约定，同时添加为你的领域量身定制的自定义信号、属性和事件，并能对你的应用遥测是否最新、完整进行静态和实时检查。

> 注意：我们正在积极改进自定义注册表的使用体验，提供更好的入门指引、更简洁的配置，以及更集成的代码生成和文档支持。我们在这方面寻求反馈和帮助。

为帮助你上手，这里给出一个使用自定义注册表的"ToDo"应用示例。首先创建一个 `registry_manifest.yaml` 文件来指定你的注册表：

```yaml
name: todo_app
description: OTel signals for my native ToDo app
semconv_version: 0.1.0
dependencies:
  - name: otel
    registry_path: https://github.com/open-telemetry/semantic-conventions/archive/refs/tags/v1.34.0.zip[model]
```

导入并扩展现有约定，并定义你自己的信号和属性：

```yaml
imports: # import signals from the dependency registry, i.e. OTel semantic conventions
  metrics:
    - db.client.* # import all metrics with names starting with `db.client.`
  events:
    - app.*
    - exception # import the event named `exception`
  entities:
    - host
    - host.cpu

groups:
  - id: metric.todo.completion_time
    type: metric
    brief: Measures the time between the creation and completion of a ToDo item.
    metric_name: todo.completion_time
    instrument: histogram
    unit: s
    attributes:
      - id: todo.priority # define your own attribute
        type: string
        brief: The priority of the ToDo item.
      - id: todo.category
        type: string
        brief: The category of the ToDo item.
      - ref: user.id # reference an existing attribute from the imported registry
        requirement_level: required # refine the requirement level
    entity_associations:
      - os.name
      - os.version
  - id: event.todo.deleted
    type: event
    brief: Emitted whenever a ToDo item is deleted by the user.
    attributes:
      - id: delete.reason
        type: string
        brief: The reason for deletion.
      - id: todo.priority
        type: string
        brief: The priority of the deleted ToDo item.
      - ref: user.id
        requirement_level: required
    entity_associations:
      - os.name
      - os.version
```

## Weaver 的下一步是什么？

我们正在努力让 Weaver 更强大、更灵活、更易于采用：

- **更好的文档与更易上手**：可以期待更多动手示例、分步指南，以及对易用性的持续改进。我们还在为自定义注册表量身打造模板和策略。
- **多注册表支持**：增强对组合、分层和管理多个语义约定注册表的支持，包括冲突解决。这也将让库作者能够轻松发布和共享自己的注册表。
- **Schema v2**：一套新命令，用于打包并发布已解析、自包含的应用与库遥测 schema。这项标准化工作（遥测 schema v2）将让整个可观测性生态更容易地基于语义约定和 Weaver 构建。
- **类型安全的语义约定 API 生成**：自动生成强类型的插桩库，以减少错误并加速开发。一个面向 Prometheus 的 Go 类型安全客户端 API 示例已经在
  [promconv](https://github.com/sh0rez/promconv/tree/4ef6f697497dec4dc87a0d670cd90ee12335bcdf?from_branch=main)
  推进中。一个更通用的、基于 Weaver 的 Go 类型安全客户端 API 也正在
  [MrAlias/semconv-go](https://github.com/MrAlias/semconv-go)
  开发中。

敬请期待，下一代语义约定管理即将到来，Weaver 将让整个社区无缝衔接。

## 参与进来！

- **试用 Weaver**：
  [OpenTelemetry Weaver GitHub](https://github.com/open-telemetry/weaver)
- **了解更多**：[OTel Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/)
- **加入交流**：CNCF Slack：
  - [#otel-semantic-conventions](https://cloud-native.slack.com/archives/C041APFBYQP)
  - [#otel-weaver](https://cloud-native.slack.com/archives/C0697EXNTL3)
- **贡献**：你的反馈和贡献将共同塑造可观测性的未来！

Weaver 的设计目标是高度可扩展和可配置。你可以用 Weaver 内置的引擎创建自定义注册表、用 Rego 编写策略、用 Jinja2 设计模板。如果你想入门或有疑问，欢迎到 Slack 的
[#otel-weaver](https://cloud-native.slack.com/archives/C0697EXNTL3)
频道找我们。我们很乐意帮忙，也始终期待你的想法！

> 可观测性不仅仅是一种工具，更是一种实践。以设计驱动的方式构建它，借助 OpenTelemetry Weaver 提供的清晰、一致且自动化的工作流。

---

## 总结

**关键结论**

- OpenTelemetry Weaver 是一个开源 CLI 和自动化平台，用于管理、验证和演进语义约定（Semantic Conventions）
- 它帮助团队实践"可观测性即设计"理念，通过类型安全和自动化方式确保遥测数据的一致性和可靠性
- 用户也可以创建自定义注册表，扩展或覆盖官方约定，并进行静态和实时合规性检查

**行文脉络**

- 为什么一致性很重要：语义约定登场
- 设计驱动可观测性：一种现代工程实践
- OTel Weaver：赋能语义约定与设计驱动可观测性
- Weaver 实战：关键命令
- Weaver 的下一步是什么？
- 参与进来！

*（本段由正文结构与核心要点自动整理。）*
