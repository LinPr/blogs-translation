# OpenTelemetry eBPF Instrumentation 达到 v1.0.0

> 原文标题：OpenTelemetry eBPF Instrumentation reaches v1.0.0
> 原文链接：<https://opentelemetry.io/blog/2026/obi-v1-release/>
> 发布日期：2026-10-30

---

## 核心要点

- OBI（OpenTelemetry eBPF Instrumentation）发布 v1.0.0
- 这是 2026 年 OTel 项目的旗舰目标之一，标志着「零代码插桩」这条路线从实验走向稳定
- v1.0 的核心不是功能数量，而是兼容性承诺
- 这意味着 1.x 期间，配置格式、部署方式、以及「发出哪些遥测」都有了明确的稳定性边界

## 导读

我们很高兴宣布 OpenTelemetry eBPF Instrumentation——OBI——发布 v1.0.0！

---

[OBI](https://opentelemetry.io/docs/zero-code/obi/) 为运行中的 Linux 应用带来 OpenTelemetry 可观测性，而无需修改其源代码。它使用 eBPF，配合针对具体运行时的插桩，跨服务、跨语言、跨框架地采集应用 metrics 和 traces。你可以从请求速率、错误、延迟和服务依赖开始，再随着需求增长构建更深的可见性。

这个版本兑现了我们[为 2026 年设定的旗舰目标](https://opentelemetry.io/blog/2026/obi-goals/)：为 OBI 建立稳定的基础。它代表了一整年在扩大插桩覆盖面、提升正确性、强化发布工具链，以及建立用户在长期运维 OBI 时所需的兼容性与遥测迁移实践方面的努力。

对用户而言，最重要的变化是可预期性：清楚升级会带来什么，以及在发生变化时如何继续前进。

OBI 1.0 为配置与部署建立了[有文档记录的兼容性承诺][versioning]，涵盖 Config v2、由它生成的 schema、有文档的部署接口，以及受支持的环境。

在遥测方面，承诺的是一条可靠路径：随着 OBI 与 OpenTelemetry 演进，用户能平稳迁移。OBI 输出的遥测中，一部分遵循稳定的语义约定，一部分的约定仍在发展中。后者会随着约定成熟而变化。对于遵循稳定约定的遥测，如果其实际行为与约定不符，我们也会修复这些 bug。

为了让这种演进可控，OBI 在一个[兼容 Weaver 的 schema registry][registry] 中描述自己的遥测。[OpenTelemetry Weaver](https://github.com/open-telemetry/weaver) 帮助我们对这些遥测进行定义、校验与评审，使其符合应遵循的约定。已发布的[遥测 schema](https://opentelemetry.io/docs/specs/otel/schemas/) 描述了版本之间可表示的转换，而对于需要额外操作的变化，则由发布说明和迁移指南说明。

对于维护仪表盘、告警和处理管道的团队，这提供了一种规划升级、主动适配的方式。承诺的是一条在遥测演进过程中受支持的向前路径，并配套理解与管理这些变化所需的定义、工具与指南。

> 💡 **译注**：这里要分清两个容易混淆的角色。**OBI 是采集端**：它以 DaemonSet 或主机进程的形式运行在每个节点上，用 eBPF 在内核侧挂载探针，观察进程的系统调用（如 `write`、`connect`、`sendmsg`）与 socket 数据，据此还原出 HTTP/gRPC 请求、数据库语句、消息收发，并生成 span 与 metric；它不侵入应用，也不需要应用加载 SDK。**Collector 是管道端**：它把来自 OBI、SDK 或其他 agent 的 OTLP 数据统一接进来，做批处理、过滤、脱敏、采样与多后端导出。所以典型链路是「被插桩进程 → OBI（eBPF 采集）→ OTLP → Collector（加工与路由）→ 后端」。另需注意：OBI 嵌入 Collector 时走的是独立的 [receiver 版本线][receiver-versioning]，它与 OBI 自身的 1.x 版本号不绑定。

这套基础伴随着项目各方面的大量进展。

- **对应用依赖更广的可见性。** 在走向 1.0 的各个版本中，OBI 增加了对 MQTT、NATS、AMQP 1.0、MSSQL、Couchbase、Memcached 和 Aerospike 等系统的插桩。对于运维混合技术栈的团队，这意味着有更多机会通过同一套插桩手段理解数据库与消息活动。[支持矩阵][support] 记录了每种协议的覆盖范围、trace 传播能力和限制。

- **更好的 trace 与更实用的服务细节。** [对 HTTP/2 与 gRPC 传播的改进][v0-14] 加强了对已有连接、多路复用流量和单个 stream context 的处理。框架路由发现扩展到了 Django、FastAPI、Flask、Rails、.NET 以及若干 PHP 框架。路由模板帮助团队区分慢端点，而不必把每个唯一 URL 都变成一个独立的 metric 序列。

- **从自动插桩通往应用级洞察的路径。** OBI 可以通过[受支持的 OpenTelemetry Go Trace API 与 Auto SDK 配置][v0-11] 捕获应用自己创建的 span。Node.js 也为没有注册 SDK 的应用增加了[可选的自动手动 span 捕获][v0-12-1]。这些能力让开发者能够补充业务操作细节，同时用 OBI 完成周边自动插桩，前提是满足文档中记录的运行时要求。

- **调查故障时更多的上下文。** [Trace-log 关联](https://opentelemetry.io/docs/zero-code/obi/trace-log-correlation/)可以为受支持的应用日志补充 trace context，帮助团队从某条请求的路径跳转到与之关联的日志。Mattia Meleleo 的[零代码 trace-log 关联演示](https://opentelemetry.io/blog/2026/obi-trace-log-correlation/)展示了它跨两个服务工作的效果，并说明了如何启用。OBI 还增加了 [Go、Java、.NET、Node.js 和 Python 的运行时 metrics][runtime]，以及 TCP 重传、连接失败等网络测量。运行时 metrics 仍属实验性，可用性取决于运行时和已启用的特性。

- **面向 AI 应用的插桩。** OBI 的覆盖面扩展到了模型提供商、embeddings、reranking、向量检索和 MCP 交互。相关工作包括[工具调用与检索的插桩][v0-10]，以及[兼容 OpenAI 的网关和原生 Ollama 支持][v0-11]。这些能力帮助团队把 AI 依赖与应用的其余部分放在一起调查。详细内容提取需要显式开启 payload 捕获与特性配置；它不会对每个部署自动启用。

1.0 背后的大量工作不像新增协议那样显眼，但对运维插桩至关重要。贡献者[加固了 parser，修正了生命周期与导出行为][v0-12-1]，[解决了缓冲区安全与连接中断相关的 bug][v0-13]，并改进了 trace 的父子关系。发布工具链增加了[签名产物、校验和以及软件物料清单（SBOM）][rc2]，验证范围扩展到了更多内核与架构。这些投入帮助用户评估并运维他们所部署的软件。

对于现有用户，Config v2 是 1.0 的配置契约。它自 v0.11.0 起可用，包含生成的 schema 以及 `obi config validate` 和 `obi config migrate` 命令。Config v1 出于向后兼容仍然受支持，但已冻结，不再接受修复或新特性。请遵循[配置迁移指南][migration]，检查通过环境变量传入的配置，并在小范围滚动发布前先在 canary 部署中对比遥测。将 OBI 嵌入 Collector 的用户在选择版本时，还应查看[该 receiver 独立的 v0 发布线][receiver-versioning]。

如果你是 OBI 新手，请从受支持的 Linux 主机或 Kubernetes 集群上[一个有代表性的服务开始](https://opentelemetry.io/docs/zero-code/obi/setup/)。导出到你的 OpenTelemetry Collector 或兼容后端，检查产出的 metrics 和 traces，再逐步扩展。当你需要 OBI 无法自动观察到的应用特定上下文时，语言 agent 和手动插桩依然有价值。

下图示意 OBI 1.0 面对不同用户群体的两种工作模式：

```
        新用户                                     现有用户
          │                                          │
          ▼                                          ▼
  ┌──────────────────┐                    ┌────────────────────────┐
  │ 选一个代表性服务 │                    │ Config v1              │
  │ 部署 OBI         │                    │ （冻结，仅兼容）       │
  └────────┬─────────┘                    └───────────┬────────────┘
           │                                          │ obi config migrate
           ▼                                          ▼
  ┌──────────────────┐                    ┌────────────────────────┐
  │ 导出到 Collector │                    │ Config v2（1.0 契约）  │
  │ 或兼容后端       │                    │ 生成 schema + validate │
  └────────┬─────────┘                    └───────────┬────────────┘
           │                                          │
           ▼                                          ▼
  ┌──────────────────┐                    ┌────────────────────────┐
  │ 检查 metrics /   │                    │ canary 部署对比遥测    │
  │ traces，逐步扩展 │                    │ → 全量滚动             │
  └──────────────────┘                    └────────────────────────┘
```

OBI 始于 Grafana Beyla 的捐赠，并[通过跨组织协作与更广泛的 OpenTelemetry 社区，达成了第一个 alpha 版本](https://opentelemetry.io/blog/2025/obi-announcing-first-release/)。正是这种协作把项目带到了 1.0。

我们要特别感谢那些以持续投入促成这一里程碑的贡献者：

- [Nikola Grcevski](https://github.com/grcevski) 和 [Mario Macias](https://github.com/mariomac)，开发了 OBI 的插桩基础，并扩展了运行时支持、服务发现、框架集成与配置。
- [Nimrod Avni](https://github.com/NimrodAvni78)，负责配置 schema 生成、Collector 集成、协议覆盖，以及遥测 registry 与 Weaver 校验工作。
- [Mattia Meleleo](https://github.com/mmat11)，负责 trace-log 关联、trace-context 处理、Go 插桩改进以及发布准备。
- [Rafael Roquetto](https://github.com/rafaelroquetto)，负责 eBPF 基础设施、缓冲区处理、parser 加固与性能优化。
- [Giuseppe Ognibene](https://github.com/pinoOgni)，负责网络可观测性、BPF verifier 测试、运行时 metrics，以及插桩与 exporter 的正确性。
- [Stephen Lang](https://github.com/skl)，强化了 CI、集成测试与 ARM 覆盖，同时改进了应用插桩。
- [Marc Tudurí](https://github.com/marctc)，扩展了协议插桩、Python 异步追踪，以及 Python 与 .NET 的运行时 metrics。
- [Haibin Zhang](https://github.com/NameHaibinZhang)，扩展了 GenAI 插桩，包括 embeddings、reranking、Qwen 和 MCP。

同样感谢每一位社区成员：贡献代码、评审变更、改进文档、报告 bug，或分享运行 OBI 的经验。问题复现、部署反馈，以及关于意外行为的提问，都帮助我们打造了更好的项目。这个版本属于所有推动它走到这里的人。

1.0 发布之后，我们正把这份势头转向规划 OBI 在 2027 年的工作——我们希望你来参与塑造它。

如果你一直在关注某个 issue、希望支持某种协议或运行时，或有某个特性能让 OBI 在你的环境中更有用，请告诉我们。把你的用例补充到[已有 issue](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues)，[提交一个特性请求](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/new/choose)，或者把想法带到 [SIG eBPF Instrumentation 会议](https://github.com/open-telemetry/community#sig-ebpf-instrumentation)。告诉我们你想达成什么、如今卡在哪里，以及一个成功的方案会带来什么。

[试用 OBI 1.0](https://opentelemetry.io/docs/zero-code/obi/setup/)，分享你的经验，帮助我们决定接下来做什么。

[versioning]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/blob/v1.0.0-rc.2/VERSIONING.md
[registry]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/tree/v1.0.0-rc.2/schemas/obi
[support]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/blob/v1.0.0-rc.2/SUPPORT_MATRIX.md
[runtime]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/blob/v1.0.0-rc.2/SUPPORT_MATRIX.md#runtime-metrics
[v0-10]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v0.10.0
[v0-11]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v0.11.0
[v0-12-1]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v0.12.1
[v0-13]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v0.13.0
[v0-14]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v0.14.0
[rc2]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/releases/tag/v1.0.0-rc.2
[migration]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/blob/v1.0.0-rc.2/devdocs/config/version-2.0/migration.md
[receiver-versioning]: https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/blob/v1.0.0-rc.2/VERSIONING.md#release-scope

---

## 总结

**关键结论**

- OBI（OpenTelemetry eBPF Instrumentation）发布 v1.0.0
- 这是 2026 年 OTel 项目的旗舰目标之一，标志着「零代码插桩」这条路线从实验走向稳定
- v1.0 的核心不是功能数量，而是兼容性承诺

*（本段由正文结构与核心要点自动整理。）*
