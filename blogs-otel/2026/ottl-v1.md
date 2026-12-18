# OpenTelemetry Transformation Language 达到 v1

> 原文标题：OpenTelemetry Transformation Language reaches v1
> 原文链接：<https://opentelemetry.io/blog/2026/ottl-v1/>
> 发布日期：2026-10-27

---

## 核心要点

- 稳定意味着所有语法在 1.x 内冻结：路径、字面量、操作符、函数调用、where 子句都不再改动
- 这对使用 transform/filter 等处理器的用户是重大利好——配置终于可以「写一次，长期有效」
- 新函数不能直接进 v1 标准集，因为一旦进入就永远不能删
- 一种专门用于在 Collector 管道内改写遥测数据的声明式语言
- 它不是通用编程语言，而是围绕「telemetry 的路径与字段」设计的 DSL

## 导读

[OpenTelemetry Transformation Language（OTTL）](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/b21bf1a21be57988b655aa03ff664dbb250d6a99/pkg/ottl)现已发布 v1。从 opentelemetry-collector-contrib v0.164.0 起，OTTL 对 traces、metrics 和 logs 均达到稳定状态。（全文分 4 个小节展开。）

---

发布 v1 意味着 OTTL 满足 Collector 的[「stable」稳定性标准](https://github.com/open-telemetry/opentelemetry-collector/blob/ebfdf90d82abe991c69554b31f2efc4a96622803/docs/component-stability.md#stable)——在测试、基准测试、文档和遥测自观测方面均达标。它还带来了覆盖整个 1.x 系列的兼容性承诺：如果你编写 OTTL 语句，语法和标准函数将保持向后兼容；如果你基于 OTTL 构建自己的组件，Go API 也将保持兼容。

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于在遥测数据流转过程中改写数据的表达式语言，形如 `set(attributes["env"], "prod") where name == "http.server.duration"`。它被 transform processor、filter processor、tail sampling 等多种组件共用，是 Collector 最核心的「数据处理 DSL」。

## v1 承诺覆盖的范围

在将 OTTL 提升为稳定版之前，我们[逐一审查了语法中的每个 token、类型和特性](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/50217)。[语言参考](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/b21bf1a21be57988b655aa03ff664dbb250d6a99/pkg/ottl/LANGUAGE.md)中记录的所有内容现已在 1.x 上冻结，包括路径（path）、字面量（literal）、运算符、函数调用和 `where` 子句。我们可以在 minor 版本中新增语法，但不会移除现有语法或改变其语义。

在 1.x 生命周期内，我们不会从[标准函数集](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/b21bf1a21be57988b655aa03ff664dbb250d6a99/pkg/ottl/ottlfuncs/README.md#function-stability)中移除任何函数，也不会以不向后兼容的方式修改既有签名。针对某个 1.x 版本能解析的语句，在任何后续 1.x 版本中都会解析并保持相同行为。

这个承诺是有代价的。加入标准集的每个函数都将永久存在，所以我们不能再像 v1 之前那样随意添加函数。新函数现在从实验状态起步，位于 [`xottl` 模块](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/b21bf1a21be57988b655aa03ff664dbb250d6a99/pkg/ottl/xottl/ottlfuncs/README.md)，只有启用 `pkg.ottl.functions.enableExperimental` feature gate 时，使用它们的语句才会被解析。`xottl` 的版本号为 0.x，因此实验函数可能在任何版本中变更或消失。

函数在满足[提升条件](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/b21bf1a21be57988b655aa03ff664dbb250d6a99/pkg/ottl/ottlfuncs/README.md#promotion-to-standard)后会进入标准集：至少经历两个 minor 版本作为实验函数、具备完整测试与文档、没有未决的变更提案、并有真实的用户需求。提升会冻结函数签名，因此实验期就是你反馈函数参数或行为是否有问题的窗口。

以下几项有意置于承诺之外：

- [Lambda 驱动的函数](https://opentelemetry.io/blog/2026/lambda-powered-function-land-in-ottl/)（`Filter`、`MapEach`、`MapKeys`、`Any`、`All`、`Find`、`Reduce` 和 `When`）仍属实验性质，需要 `ottl.functions.enableLambda` feature gate。
- Profiles 支持仍在开发中，已移至 [`xprofile` 模块](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/b21bf1a21be57988b655aa03ff664dbb250d6a99/pkg/ottl/contexts/xprofile/README.md)，该模块单独按 0.x 版本管理。
- 实验性 Go API（例如 `SliceGetter`）位于 `xottl` 中。

contrib 自带的 transform processor、filter processor 等组件会注册这些实验函数，但默认关闭。要试用它们，需启用对应的 feature gate，例如 `--feature-gates=pkg.ottl.functions.enableExperimental`，无需自行构建。

函数从「实验」到「标准」的流转：

```
                        ┌──────────────────────────────────────────┐
                        │            xottl 模块 (0.x)              │
                        │  实验函数，需 feature gate 才可解析        │
                        │  pkg.ottl.functions.enableExperimental    │
                        └───────────────────┬──────────────────────┘
                                            │
                        提升条件（全部满足）  │
                        ┌───────────────────▼──────────────────────┐
                        │ ① 至少 2 个 minor 版本处于实验状态        │
                        │ ② 测试与文档完整                         │
                        │ ③ 无未决的变更提案                       │
                        │ ④ 有真实用户需求                         │
                        └───────────────────┬──────────────────────┘
                                            │
                                            ▼
                        ┌──────────────────────────────────────────┐
                        │        标准函数集 (1.x 冻结)             │
                        │  语法 / 签名 / 行为 永久向后兼容          │
                        └──────────────────────────────────────────┘

  可以新增：新函数、新语法（minor 版本）
  不可变更：移除函数、改名、改签名、改语义
```

## 升级时会发生什么变化

在为 v1 做准备的各个版本中，我们清理了不想在整个 1.x 期间背负的内容。我们移除了长期废弃的函数（如 `Base64Decode` 和旧的 profile 函数），并移除了已经达到稳定状态的 feature gate，包括 `ottl.PanicDuplicateName` 和 `ottl.contexts.enableOTelColContext`。v0.164.0 移除了 `ottl.set.allowNil` gate。如果你仍向 Collector 传入这些 gate，请在升级前移除。

如果你一次跨多个版本升级，请阅读 [contrib changelog](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/b21bf1a21be57988b655aa03ff664dbb250d6a99/CHANGELOG.md)中你所处版本到 v0.164.0 之间 `pkg/ottl` 的相关条目。

## 我们是如何走到这里的

OTTL 于 2022 年作为 transform processor 的配置语言问世。今天，opentelemetry-collector-contrib 中已有 14 个组件在其配置中接受 OTTL：

- **Processors**：transform、filter、tail sampling、adaptive tail sampling、log deduplication、lookup、partitioning、span pruning
- **Connectors**：routing、count、sum、signal to metrics
- **Exporters**：Honeycomb marker、NATS

在 [2026 年 Collector 调研](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/)中，transform processor 与 routing connector 的使用率相较 2025 年都有显著增长。

OTTL 的稳定化是 Collector SIG [「Stable by Default」](https://opentelemetry.io/blog/2025/stability-proposal-announcement/)工作的一部分，也是[稳定最常用 Collector 组件](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/44130)这一更大努力的一部分。我们在 2026 年 4 月创建了 [OTTL 稳定性跟踪 issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/47305)，并在整个夏天完成了测试、文档和可观测性方面的要求。更难的问题是：对函数集而言「冻结」到底意味着什么？我们在 [#50927](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/50927) 中给出了答案，实验函数的流程也由此而来。

[毕业申请](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/51068)收集到了来自 New Relic、Grafana Labs、SigNoz 和 Genesys 的生产环境背书：

| 组织 | OTTL 用途 |
|------|----------|
| New Relic | 丢弃客户不用的 host metrics，降低摄取成本 |
| Grafana Labs | 在 Grafana Cloud 管道中把 cluster / namespace 属性复制到每个信号 |
| SigNoz | 将 filter processor 条件作为客户控制摄取量的方式并写入文档 |
| Genesys | 将 Prometheus 指标映射到 OpenTelemetry，并处理 CloudWatch 指标 |

New Relic 和 SigNoz 都在自己的 Collector 发行版中提供了基于 OTTL 的组件。在这些背书到位后，[#51236](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/51236) 将 traces、metrics 和 logs 提升为稳定。

## 接下来

OTTL 到 v1 之后，下一个是 transform processor。我们正在[积极推动它达到稳定](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/47306)，其测试、文档、配置和可观测性审查均已完成。

我们也在推进把 lambda 函数及其 Go API 纳入 v1 承诺。Lambda 是自 cache 以来我们为 OTTL 添加的最大特性，它彻底改变了编写函数的方式，解锁了 OTTL 此前无法处理的转换场景。如果你使用 lambda，欢迎在 [Collector Contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues)提 issue 反馈（喜欢或不喜欢的地方）。待 profiles 信号稳定后，我们也会考虑把 `xprofile` 纳入 v1 承诺。

如果你想帮忙，实验函数是最容易上手的地方。试用它们，遇到不适用你场景的情况就提 issue。你也可以回答问题、评审 Pull Request，或认领标有 [`pkg/ottl`](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues?q=is%3Aopen+is%3Aissue+label%3Apkg%2Fottl) 的 issue。如果你是 OTTL 新手，建议从[转换遥测数据](https://opentelemetry.io/docs/collector/transforming-telemetry/)开始，并到 CNCF Slack 的 `#otel-collector` 频道找我们。

---

## 总结

**关键结论**

- 稳定意味着所有语法在 1.x 内冻结：路径、字面量、操作符、函数调用、where 子句都不再改动
- 这对使用 transform/filter 等处理器的用户是重大利好——配置终于可以「写一次，长期有效」
- 新函数不能直接进 v1 标准集，因为一旦进入就永远不能删

**行文脉络**

- v1 承诺覆盖的范围
- 升级时会发生什么变化
- 我们是如何走到这里的
- 接下来

*（本段由正文结构与核心要点自动整理。）*
