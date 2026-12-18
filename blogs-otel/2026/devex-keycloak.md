# Keycloak 的可观测性之旅：写给项目维护者的指南

> 原文标题：Keycloak's observability journey: a guide for project maintainers
> 原文链接：<https://opentelemetry.io/blog/2026/devex-keycloak/>
> 发布日期：2026-11-02

---

## 核心要点

- 这是 Developer Experience SIG 的实践者访谈，受访者是 Keycloak 项目的 Martin Bartoš 与 Alexander Schwartz
- 结尾给出了几条面向其他项目的战略性建议，包括「先量成本」「启动敏感的应用用原生集成」「先把信号统一到一套配置」等
- 结论不是「push 不好」，而是：采用 push 等于改变了威胁模型，必须在 collector 侧设计限流、认证、配额
- 类加载变慢：每个类都要过一遍 transformer 链
- metaSpace 占用增加：生成的辅助类需要常驻
- Java agent 通过字节码插桩工作，需要在类加载时改写字节码

## 导读

作为系列报道的一部分，Developer Experience SIG 会采访各组织，了解他们在真实环境中部署 OpenTelemetry 的情况，以便把实用经验分享给更广泛的社区。本文介绍 CNCF 项目 [Keycloak](https://www.keycloak.org/)，并从**为自己交付的软件添加原生 OpenTelemetry 支持的项目维护者**这一视角，回顾这段历程。（全文分 6 个小节展开。）

---

如果你曾经需要一套 Identity and Access Management（IAM）方案，Keycloak 很可能出现在你的候选清单里：它是一套被广泛使用、由社区驱动的开源 IAM 系统，通过 OpenID Connect（OIDC）、OAuth 2.0 和 SAML 等行业标准协议，同时对人类用户与非人类用户进行认证，从而为应用提供安全防护。

当 Keycloak 团队的 [Martin Bartoš](https://github.com/mabartos) 和 [Alexander Schwartz](https://github.com/ahus1) 开始着手提升系统的生产可用性时，他们设想的是「开箱即用（batteries-included）」的可观测性体验。他们以 [Quarkus](https://quarkus.io/) Java 框架为基础，目标是让用户在高风险的认证流程中也能信任原生遥测。然而通往顺畅 OpenTelemetry 集成的道路表明：对维护者而言，这段旅程往往不只关乎实现新的信号，同样关乎架构上的取舍。

## 原生集成何时胜过 agent：来自 Java 世界的经验

显而易见的第一步是 [OpenTelemetry Java agent](https://opentelemetry.io/docs/zero-code/java/agent/)——一种零代码方案，在启动时挂载并即时改写字节码，从而为任意 JVM 应用引入 tracing。它让团队能够快速探索 OpenTelemetry 的各项特性，但代价立刻显现：对 Keycloak 来说，本来近乎瞬时的启动被 agent 拖长了数十秒。这并非 Keycloak 独有。agent 必须扫描、并可能转换应用加载的每一个类，agent 维护者[已确认这种启动开销是该方案固有的](https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues/8629)，用户报告的启动时间增幅约为三分之一。

> 💡 **译注**：Java agent 的「零代码」来自 `-javaagent` 参数——JVM 启动时加载 agent，由它在类加载阶段用字节码插桩改写每个类。功能上很省事，但这份全量扫描/改写的开销落在启动路径上。原生框架集成（如 Quarkus 扩展）通常在构建期或框架初始化期完成埋点，因此没有这份运行时成本。

下图对比两种接入方式在启动路径上的差异：

```
                        ┌──────────────────────────────────────────┐
  JVM 启动 ────────────▶│ OpenTelemetry Java agent                 │──▶ 启动多出数十秒
                        │ 扫描并改写每个已加载的类                 │
                        └──────────────────────────────────────────┘

                        ┌──────────────────────────────────────────┐
  JVM 启动 ────────────▶│ Quarkus 原生集成                         │──▶ 启动近乎瞬时
                        │ 框架层埋点，不做全量扫描                 │
                        └──────────────────────────────────────────┘
```

> 「OpenTelemetry Java agent 确实让我们得以探索各种特性，但它给 Keycloak 带来了极慢的启动，」Alexander Schwartz 在采访中表示。「对于一个安全敏感、即时性能和快速扩缩容都至关重要的应用来说，让启动时间增加数十秒，是我们根本无法接受的。」

团队转向了 Quarkus 原生集成，既保住了快速启动，又保留了所需的遥测能力。对于同样对性能敏感的应用的维护者，原生框架支持值得优先于通用 agent 来考虑。

## 集成信号：metrics 与 traces

Keycloak 的可观测性之旅始于 metrics，它立刻带来了价值；但团队很快意识到，tracing 才是深入根因分析时缺失的那一环。在涉及数据库或 LDAP 瓶颈的复杂流程中，tracing 提供了精确定位请求究竟卡在哪里的上下文。而当 exemplars 出现时，把这两类信号关联起来的威力变得最为清晰——开发者可以从一个 metric 尖峰直接跳到一条有代表性的 trace，大幅缩短排查 99 分位延迟所需的时间。

> 💡 **译注**：exemplar 是挂在 metric 数据点上的「样例引用」，通常携带该时间窗口内某条 trace 的 trace ID（以及部分属性）。它让「指标异常 → 具体请求」的跳转成为一次点击，而不必再去按时间范围和维度反查 trace。要让它生效，SDK 需要开启 exemplar 采样，后端（如 Prometheus、Tempo、Mimir）也需要支持存储与联动查询。

回顾碎片化架构带来的挑战时，Martin Bartoš 分享道：

> 「我们在 meetup 和会议上经常听到社区维护者说，搭建一套碎片化的可观测性栈极其令人困惑。我们在 Keycloak 上的目标，是把这个体验完全统一到一套原生范式之下，而不是让用户去对付互不相连的 Prometheus 端点、各自的 tracing 扩展和独立的日志聚合器。」

## 在 Keycloak 中启用 tracing

tracing 通过 Keycloak 自身的配置开启。OpenTelemetry 支持默认就是打开的，但你需要至少启用一个组件（例如 tracing）才能真正用起来。使用下面的配置，Keycloak 就会开始导出 traces：

```sh
bin/kc.sh start --tracing-enabled=true ...
```

或者在 Kubernetes 中通过 Operator 部署 Keycloak 时：

```yaml
apiVersion: k8s.keycloak.org/v2alpha1
kind: Keycloak
metadata:
  name: example-kc
spec:
  telemetry:
    endpoint: http://localhost:4317 # default option
    serviceName: keycloak # default option
    protocol: grpc # default option
  tracing:
    enabled: true
```

关于这些功能的完整搭建指南，请参考 Keycloak 官方文档中的 [telemetry](https://www.keycloak.org/observability/telemetry) 与 [tracing](https://www.keycloak.org/observability/tracing)。

![Jaeger UI 展示一条 Keycloak trace，其中包含 HTTP 请求、认证流程与数据库查询的 span](<https://opentelemetry.io/blog/2026/devex-keycloak/jaeger-tracing.png)

_图片来源：[Keycloak tracing 指南](https://www.keycloak.org/observability/tracing)。_

## 「信任」的取舍：push 与 pull 模型

向 OpenTelemetry 的迁移也引出了一个关于数据信任的根本性讨论。像 Prometheus 这样的传统 pull 模型提供了很高的可信度，因为 scraper 连接的是一个已知且受信任的端点。Alexander Schwartz 这样解释他的顾虑：

> 「我来自传统的 Prometheus 背景，很看重 pull 系统内建的背压与可信锚定。当一套架构完全依赖开放 TCP socket 上的 push 遥测时，它会为平台运维者引入复杂的边界问题：你真的能验证那条指标声明的来源 pod 吗？还是一个被攻陷的 pod 就能用伪造信号把你的基础设施淹没？」

push 类信号缺少内建背压，这仍然是维护者的核心关切——他们必须保护应用环境免于过载，否则可观测性栈本身就可能变成负债。

下图对比两种模型在背压与来源可信度上的差别：

```
Pull（Prometheus）                            Push（OTLP）
┌──────────────────────────────────────┐      ┌──────────────────────────────────────┐
│ Collector ──scrape──▶ 目标           │      │ 应用 / SDK ──push──▶ Collector       │
│ 背压内建：拉不动就慢下来             │      │ 背压需自建，否则观察端变负债         │
│ 来源可信：端点是配置好的             │      │ 来源待证：被攻陷 pod 可灌假信号      │
└──────────────────────────────────────┘      └──────────────────────────────────────┘
```

## 痛点与社区需求

展望未来，社区明确呼吁更多的标准化和更好的工具。对 Keycloak 来说，身份提供方（identity provider）缺少标准化的[语义约定（semantic conventions）](https://opentelemetry.io/docs/specs/semconv/)，意味着只能依赖自定义前缀，这对期待整个生态保持一致性的用户来说是一种摩擦。

Martin Bartoš 强调，对非专家而言入门门槛依然很高：

> 「大多数开发者并不是 OpenTelemetry 专家，他们是正在实现业务合规要求的新手。这条路一开始就是陡峭的学习曲线，这正是生态迫切需要明确的、最佳实践的导览指南，以及能在部署前拦住破坏性变更的自动化校验工具的原因。」

团队还提到，打算采用 OpenTelemetry 的维护者会受益于更好的校验工具，例如 [Weaver](https://github.com/open-telemetry/weaver)，以及帮助新手走完集成过程的系统性指南。

> 💡 **译注**：Weaver 是 OpenTelemetry 的 SemConv 工具链，用于把遥测定义（registry）当作可校验的 schema——生成文档与代码，并对实际发出的遥测做一致性检查（live-check）。对维护者而言，它把「我们声称发出的遥测」变成机器可验证的事实。

## 给同行维护者的战略性结论

对于走上这条路的同行维护者，Keycloak 团队的经验给出了几条具体建议。在决定采用 agent 之前，先量一量它的代价；对启动敏感的应用，原生框架集成是更合适的选择。先从一个最快见效的信号做起，再把所有信号统一到一套原生配置之下，让用户不必自己拼装碎片化的栈。把 push 遥测视为对你威胁模型的改变，而不只是一个运维细节。而在语义约定尚未覆盖你的领域时，谨慎地选择属性名，并做好在上游约定到位后向其收敛的准备。

---

## 总结

**关键结论**

- 这是 Developer Experience SIG 的实践者访谈，受访者是 Keycloak 项目的 Martin Bartoš 与 Alexander Schwartz
- 结尾给出了几条面向其他项目的战略性建议，包括「先量成本」「启动敏感的应用用原生集成」「先把信号统一到一套配置」等
- 结论不是「push 不好」，而是：采用 push 等于改变了威胁模型，必须在 collector 侧设计限流、认证、配额

**行文脉络**

- 原生集成何时胜过 agent：来自 Java 世界的经验
- 集成信号：metrics 与 traces
- 在 Keycloak 中启用 tracing
- 「信任」的取舍：push 与 pull 模型
- 痛点与社区需求
- 给同行维护者的战略性结论

*（本段由正文结构与核心要点自动整理。）*
