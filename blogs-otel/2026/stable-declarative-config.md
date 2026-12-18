# 声明式配置正式稳定！

> 原文标题：Declarative configuration is stable!
> 原文链接：https://opentelemetry.io/blog/2026/stable-declarative-config/
> 发布日期：文中未注明

---

## 核心要点

- 这是一个多年协作的成果，目标是在各种语言间提供一致的 OpenTelemetry 配置方式，并提供比当前环境变量更丰富的配置语言
- 目前已有 C++、Go、Java、JS、PHP 五种语言的实现，.NET 和 Python 正在开发中
- Go 实现已被 Collector 用于配置内部遥测

## 导读

这是一个多年协作的成果，目标是在各种语言间提供一致的 OpenTelemetry 配置方式，并提供比当前环境变量更丰富的配置语言；目前已有 C++、Go、Java、JS、PHP 五种语言的实现，.NET 和 Python 正在开发中；Go 实现已被 Collector 用于配置内部遥测。全文分 5 个小节展开。

---

## 发生了什么？

[声明式配置规范](https://opentelemetry.io/docs/specs/otel/configuration/#declarative-configuration)的关键部分已标记为稳定，包括：

- 数据模型的 JSON schema，定义于 [opentelemetry-configuration](https://github.com/open-telemetry/opentelemetry-configuration)，该仓库已发布稳定的 `1.0.0` 版本
- 文件中数据模型的 YAML 表示（[规范链接](https://opentelemetry.io/docs/specs/otel/configuration/data-model/#yaml-file-format)）
- 数据模型的内存表示（[规范链接](https://opentelemetry.io/docs/specs/otel/configuration/sdk/#in-memory-configuration-model)）
- YAML 映射节点的通用表示 `ConfigProperties`（[规范链接](https://opentelemetry.io/docs/specs/otel/configuration/api/#configprovider)）
- 在数据模型中引用自定义插件组件的机制 `PluginComponentProvider`（[规范链接](https://opentelemetry.io/docs/specs/otel/configuration/sdk/#plugincomponentprovider)）
- 用于解析 YAML 文件并实例化 SDK 组件的 SDK 操作 `Parse` 和 `Create`（[规范链接](https://opentelemetry.io/docs/specs/otel/configuration/sdk/#sdk-operations)）
- 用于指示应使用声明式配置并指向配置文件路径的标准环境变量 `OTEL_CONFIG_FILE`（[规范链接](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/#declarative-configuration)）

> 💡 **译注**：声明式配置（Declarative Configuration）是 OpenTelemetry 提供的一种通过 YAML/JSON 文件统一配置 SDK 的方式，旨在替代分散的环境变量配置。数据模型（data model）定义了配置的结构，JSON Schema 用于校验配置文件的正确性。

## 语言实现的现状如何？

目前已有五种语言的实现可用：

- C++
- Go
- Java
- JS
- PHP

.NET 和 Python 的开发正在进行中。

此外，Go 实现已被 Collector 用于配置其内部遥测。

今后，实现状态可通过以下资源跟踪：

- [规范合规矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/9a946352ecdec2565520e9c65d635f6e68d6cdfb/spec-compliance-matrix.md#declarative-configuration)，用于查看规范 API 和 SDK 特性的语言状态
- [opentelemetry-configuration 语言支持状态](https://github.com/open-telemetry/opentelemetry-configuration/blob/854f201660436d0e66f73785b7b310e4f8d46c6e/language-support-status.md)，用于了解特定类型和属性的细节状态

## 这对你意味着什么？

随着语言实现的推进，跨语言一致地配置 OpenTelemetry 的能力将不断提升。此外，新的配置模型提供了更丰富的语言来指定选项，超越了当前支持的环境变量。这两点从一开始就是配置工作组的目标。

语言实现的稳定时间线与规范不同，但应该很快就会到来。如果你使用的语言尚无实现，或缺少你希望实现或看到实现的功能，请在 [opentelemetry-configuration](https://github.com/open-telemetry/opentelemetry-configuration) 中提 issue 告诉我们！我们很乐意听到你的声音。

请查阅相关语言的文档了解使用方法。如果文档尚不存在，请在 [opentelemetry.io](https://github.com/open-telemetry/opentelemetry.io) 中提 issue 请求！

即使特定语言实现尚未声明稳定，面向用户的部分也可能更早稳定。稳定 schema 是稳定用户体验最重要的一环。

## 下一步是什么？

工作并未到此结束，但重点确实在转移：

- 随着 corresponding 规范概念稳定，继续在 schema 中建模新概念并稳定现有类型。
- 调整规范提案流程，使其"声明式配置优先"。这意味着当为 SDK 提出新功能时，应同时提出相应的声明式配置类型和属性。声明式配置 schema 是 SDK 用户体验的关键部分，应在设计过程中尽早考虑。
- 弃用互操作性不佳的环境变量。弃用并不意味着删除，但我们希望表明声明式配置是首选路径，也是我们投入的方向。（[跟踪 issue](https://github.com/open-telemetry/opentelemetry-specification/issues/3967)）
- 需要更多语言实现声明式配置！规范和数据模型已稳定，没有理由不实现。
- 用于配置插桩的声明式配置 API 部分（即 `ConfigProvider`）不在本次初始稳定化范围内。我们需要更多语言构建原型。
- 动态配置的故事，即如何在运行时更改遥测？（[遥测策略 OTEP](https://github.com/open-telemetry/opentelemetry-specification/pull/4738)）

## 致谢

衷心感谢所有通过多年协作使之成为可能的杰出贡献者。特别感谢那些从项目伊始就参与的人——不确定如果我们一开始就知道这要花这么长时间和这么多精力，还会不会开始 😅！除了下面列出的人之外，我知道还有其他被遗漏的人，包括参与实现、评审和以其他方式贡献的人。

- Alex Boten [codeboten](https://github.com/codeboten)
- Anuraag Agrawal [anuraaga](https://github.com/anuraaga)
- Arthur Silva Sens [ArthurSens](https://github.com/ArthurSens)
- Brett McBride [brettmc](https://github.com/brettmc)
- Carlos Alberto Cortez [carlosalberto](https://github.com/carlosalberto)
- David Ashpole [dashpole](https://github.com/dashpole)
- Diego Hurtado [ocelotl](https://github.com/ocelotl)
- Dominic Lüchinger [dol](https://github.com/dol)
- Gregor Zeitlinger [zeitlinger](https://github.com/zeitlinger)
- Jamie Danielson [JamieDanielson](https://github.com/JamieDanielson)
- Jay DeLuca [jaydeluca](https://github.com/jaydeluca)
- Liudmila Molkova [lmolkova](https://github.com/lmolkova)
- Marc Alff [Marc Alff](https://github.com/marcalff)
- Marylia Gutierrez [maryliag](https://github.com/maryliag)
- Mike Goldsmith [MikeGoldsmith](https://github.com/MikeGoldsmith)
- Pablo Baeyens [mx-psi](https://github.com/mx-psi)
- Piotr Kiełkowicz [Kielek](https://github.com/Kielek)
- Robert Pellard [pellared](https://github.com/pellared)
- Tobias Bachert [Nevay](https://github.com/Nevay)
- Trask Stalnaker [trask](https://github.com/trask)
- Tristan Sloughter [tsloughter](https://github.com/tsloughter)
- Tyler Yahn [MrAlias](https://github.com/MrAlias)
- Yevhenii Solomchenko [ysolomchenko](https://github.com/ysolomchenko)
- Yuri Shkuro [yurishkuro](https://github.com/yurishkuro)

---

## 总结

**关键结论**

- 这是一个多年协作的成果，目标是在各种语言间提供一致的 OpenTelemetry 配置方式，并提供比当前环境变量更丰富的配置语言
- 目前已有 C++、Go、Java、JS、PHP 五种语言的实现，.NET 和 Python 正在开发中
- Go 实现已被 Collector 用于配置内部遥测

**行文脉络**

- 发生了什么？
- 语言实现的现状如何？
- 这对你意味着什么？
- 下一步是什么？
- 致谢

*（本段由正文结构与核心要点自动整理。）*
