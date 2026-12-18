# 我们搞坏了 OTel Demo

> 原文标题：We broke the OTel demo
> 原文链接：<https://opentelemetry.io/blog/2026/we-broke-the-demo/>
> 发布日期：2026-09-02

---

## 核心要点

- OpenTelemetry Demo 3.0 是一次有意的破坏性升级
- 如果你一直在运行 Demo，你会发现服务结构变了、属性名称变了、仪表盘失效了——这不是意外，而是故意的
- 此外还改进了负载生成器（从 Locust 迁移到 k6）、添加了端到端遥测健全性测试框架，并清理了 62 项漏洞积压
- Demo 积累了一些阻碍其发展的技术债，3.0 版本是社区清理这些债务、为未来铺路的重大更新

## 导读

OpenTelemetry Demo 3.0 是一次有意的破坏性升级；如果你一直在运行 Demo，你会发现服务结构变了、属性名称变了、仪表盘失效了——这不是意外，而是故意的；此外还改进了负载生成器（从 Locust 迁移到 k6）、添加了端到端遥测健全性测试框架，并清理了 62 项漏洞积压。全文分 7 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

如果你运行 Demo 已有一段时间，最近可能看到了一些结构性变化，甚至可能因为东西没有按预期工作而生气。我们感同身受，完全理解。不幸的是，没有更好的方式在不破坏现有流程的情况下做出改变。

你所熟悉的一些东西不见了。新增了一些服务。属性名变了。如果你有带自定义指标的仪表盘，现在一切都坏了。

这不是意外。

OTel Demo 一直是一个活的参考实现，是社区展示 OTel 能做什么的地方。过一段时间，我们积累了一些阻碍我们前进的东西。3.0 是我们在清理这些。有意的、带着一些短期痛苦、非常明确的。

以下是主要变化的亮点。

## 我们搞坏了什么（以及为什么）

如果你在升级，两个变化会立即影响你：一个破坏你的仪表盘，另一个破坏你在本地或 fork 中运行 Demo 的方式。

### 没人想要但人人都需要的重命名

这个值得单独成节，因为它触及每个服务并会破坏你现有的仪表盘和查询：所有自定义遥测属性已从 `app.*` 重命名为 `demo.*`。

每一个都是。`app.product.id` 现在是 `demo.product.id`。`app.order.id` 现在是 `demo.order.id`。`app.payment.amount` 现在是 `demo.payment.amount`。如此等等，跨所有服务。但为什么？

当我们在 2022 年开始 OTel Demo 时，`app.*` 还不是保留属性，我们用那个命名空间构建了所有自定义属性和指标。时间过去，2023 年 `app.*` 被加入项目，用于[描述与客户端应用（如 Web 应用或移动应用）相关的属性](https://opentelemetry.io/docs/specs/semconv/registry/attributes/app/)。

但如果它在 2023 年就引入了，为什么 Demo 还在用它？

我们可以想到两个主要原因：

- 我们需要工具来帮忙。
- 我们需要更多贡献者来帮忙做这件事。

第一个由 [Martin Thwaites](https://github.com/martinjt) 把 [OpenTelemetry Weaver](https://github.com/open-telemetry/weaver) 引入 Demo 而解决。第二个由 [Florian Bourgey](https://github.com/fbourgey) 帮助解决，他通过 [Bloomberg 导师计划](https://www.cncf.io/blog/2026/03/31/sustaining-opentelemetry-moving-from-dependency-management-to-stewardship/)成为 Demo 贡献者。这恰好展示了 OTel Demo 与整个 OTel 生态的交织程度。

### 从 `docker-compose.yaml` 到 `compose.yaml`，以及每种用例一个模式

另一个破坏性变更：`docker-compose.yaml` 没了。现在是 `compose.yaml`，拆分到多个文件，并支持多种不同的 Demo 运行方式，从完整默认栈到去掉 Kafka、可观测性栈或两者的精简组合。

为什么要费这个事？两个原因：可维护性和让 fork 维护者更轻松。OTel Demo 是 OTel 组织下 fork 最多的项目，有 6,859 个 fork，这种可配置性让那些 fork 的维护者不必再携带我们 compose 文件和 Collector 配置的完整副本，而是在其上叠加自己的变更。这也意味着部署自己后端的厂商可以运行 Demo 而不让我们的可观测性栈碍事，而不是手动把它拆掉。

## 我们新增了什么

破坏性变更说完，以下是 3.0 中真正新的东西。

### 大新东西：Agentic Demo

你是否曾尝试追踪一个 agentic AI 系统并想知道它该是什么样子？哪个 span 代表"代理决定使用哪个工具"？有缓存时如何衡量 LLM 延迟？端到端完整 trace 长什么样？代理调用工具用的参数是什么？一个完整工作流的总 token 使用量是多少？

3.0 终于给出了真实答案。

把它合并进来花了相当长时间。

我们新增了三个全新服务，组成一个完整的、可观测的 AI 栈：

- 一个 LangGraph ReAct 代理，接受用户请求、推理、选择要调用的正确工具并把响应返回给用户。它还支持多轮请求，用户可对生成的响应追问。
- 一个 Model Context Protocol（MCP）服务器，把 Demo 能力暴露为代理可发现和调用的工具。
- 一个 Chatbot UI，真实用户可实时与代理交互。

代理支持原生 LangGraph 工具和 MCP 工具，包含 LLM 响应缓存，并（对我们最重要的）完全用 OpenTelemetry 插桩。每次工具调用、每次 LLM 交互、每个推理步骤都提供从 chatbot 到代理、再到 MCP、MCP 经 frontend 到其他微服务再回到用户的分布式追踪能力。所有产生的遥测数据流经 OTel Collector 管道。

说到 OTel 管道，作为 OpenTelemetry Demo，我们遵循 OTel 语义约定，因此我们还把 [gen-ai normalizer processor](https://github.com/open-telemetry/opentelemetry-demo/pull/3604) 加入 Collector，把 Traceloop/OpenLLMetry 遥测转换为官方 `gen_ai.*` semconv。

如果你在构建 AI 系统并想知道如何用 OpenTelemetry 正确观测它们，现在可以运行 Demo 看看它到底是什么样子。

### 持续性能剖析

持续性能剖析（Continuous profiling）是我们长期以来想在 Demo 中拥有的东西。我们在 2024 年就[开始讨论](https://github.com/open-telemetry/opentelemetry-demo/issues/1601)。3.0 终于发布了它。我们使用 [firepit](https://github.com/florianl/firepit) 作为后端添加了持续性能剖析支持，并配有用于查看 profile 的 Web UI。Demo 现在覆盖完整图景：traces、metrics、logs 和 profiles，全部流经同一管道。

> 💡 **译注**：Profiling（性能剖析）是除 traces、metrics、logs 之外的"第四信号"，定期采集进程的调用栈快照以统计分析 CPU、内存、锁等资源消耗的热点函数。Continuous profiling 指持续采集而非按需触发，让性能瓶颈可观测化。

### OpAMP 服务器

Demo 中的一切都把信号发送到单个 Collector 实例，但真实部署不是只运行一个 Collector。它们运行数十个，有时数千个，分布在服务、区域和团队中。一旦到了那个规模，一个新问题出现：你如何真正知道每个 Collector 在运行什么配置，又如何在不 SSH 登录每台机器的情况下更改它？

这正是 Open Agent Management Protocol（OpAMP）要解决的问题，3.0 在 Demo 中添加了 OpAMP 服务器，让你看到它端到端工作。

机制：Collector 已自带一个 OpAMP extension。配置后，该 extension 打开到 OpAMP 服务器的 WebSocket 连接，并持续报告 Collector 的状态（版本、OS、当前配置和健康状态）。

在 Demo 中，你可以在 `http://localhost:8080/opamp/` 观察这个过程。UI 显示 Collector 上报，你可以查看所有 Collector 详情以及完整的活动配置。

这是未来允许远程配置更新的基础。

> 💡 **译注**：OpAMP（Open Agent Management Protocol）是 OpenTelemetry 定义的开放协议，用于远程管理可观测性代理（如 Collector）的配置、健康和版本。它让运维人员可以在中心化面板上看到所有 Collector 实例的状态并统一下发配置，不必逐台 SSH。

## 我们改进了什么

3.0 不仅是新东西和坏掉的东西。它还让 Demo 中已有部分变得更好。

## 复现真实生产环境

在真实生产系统中，多种插桩标准共存。你无法从一张白纸开始。为反映这一现实，`Ad` 服务现在暴露一个 Prometheus `/metrics` 端点，带自定义 `demo_ad_served_total{category}` 计数器，由 OTel Collector 通过 `prometheus/ad` receiver 抓取。这让 Demo 更接近你在生产中实际会遇到的情况：并非每个服务都说同一种插桩语言，OTel Collector 是把它们统一起来的东西。

我们还为 `Product Catalog` 服务添加了 `SQLCommenter` 支持。数据库查询现在在 SQL 注释中携带 OpenTelemetry trace 上下文，实现分布式 trace 与 PostgreSQL 查询日志的关联——另一个来自真实世界可观测性工作的模式。

### 新的负载生成器

Locust 从第一个版本起就一直在用，但它带来了庞大的 Python 依赖树（超过一千行 pinned requirements）。3.0 用 [k6](https://k6.io/) 替换它——一个以单一 Go 二进制发布的负载测试工具——负载测试脚本在其上从零重建。

核心是一个新的自定义扩展 xk6-otel，把 OpenTelemetry Go SDK 直接桥接到 k6 的 JavaScript 运行时。每个场景为每个任务打开一个真实 OTel span，向每个出站请求注入 `W3C traceparent`，并传播与旧 Locust 钩子相同的 baggage，使负载生成器的流量仍像以前一样。

还有两个主要加分。K6 自带的内置测试指标（Virtual Users（VU）、请求时长等）通过 OTLP 发出，这意味着现在"测试表现如何"和"测试产生了什么"都进入同一管道。最令人印象深刻的是内存消耗。新负载生成器现在的内存限制为 512 MiB，而 Locust 过去使用 1,500 MiB。

### 新的测试套件

我们构建了一个遥测健全性测试框架，真正验证端到端可观测性管道。该框架在 Jaeger 中遍历 trace 以验证服务到服务的边（确保每个 span 正确流经系统），在 Prometheus 中验证 metrics，在 OpenSearch 中验证 logs。

这不是那种能写成激动人心发布说明的工作，但我们可以说，有了它之后合并 PR 更有信心了。

### 不光鲜的工作：清理 62 项漏洞积压

这个版本中并非所有东西都是新服务或新能力。有些只是悄悄堆积的债务，这个周期我们终于还清了其中一大块。

今年早些时候，[Piotr Kiełkowicz](https://github.com/Kielek) 在查看 Demo 的 OpenSSF Scorecard 结果后联系了我们：62 个漏洞被标记，大多数可追溯到一个不断增长的、未合并的 Dependabot PR 堆。那个积压存在的原因平凡而熟悉：维护者带宽。审批者人手紧张，依赖升级排队的速度比能被评审和放心合并的速度更快，而信心才是真正的瓶颈——没人想在没有办法知道是否悄悄弄坏东西的情况下，把一波依赖更新合并到这么大一个项目里。

Piotr 开始一块块啃积压，时机恰好与本版本的另一部分对齐：我们已提到的新遥测健全性测试框架。一旦有了自动化检查遍历 trace、metrics 和 logs 端到端，合并依赖升级不再是信仰之跃。那种信心让积压真正流动起来，而不是只增长。

结果：从 62 个被标记问题降到个位数，整个过程中总共解决 300 多个 CVE，随着清理在整个依赖图中积聚势头。项目因此明显更健康。

## 3.0 为未来奠定了什么

如果你退一步看这个版本的形态，OpenTelemetry Demo 不再只是一个"追踪购物车"的参考应用。它是一个全面的多信号参考，现在覆盖：

- Agentic AI 系统及如何插桩
- 持续性能剖析与 traces、metrics 和 logs 并列
- 混合插桩设置，演示零代码插桩和手动插桩
- 带 telemetry 的 OpenFeature 特性开关评估
- 通过 SQLCommenter 的数据库查询关联
- 不同标准以复现真实世界生产场景

还有很多无法在一篇博文中容纳的东西。

## 行动号召

在属性重命名和转向 `compose.yaml` 之间，你的 fork 或厂商说明某处已坏。总结一下，对所有有如何配置 OTel Demo 向其后端发送数据说明的厂商（是的，主 [README](https://github.com/open-telemetry/opentelemetry-demo#demos-featuring-the-astronomy-shop) 上列出的全部 45 家）发出行动号召。请查看你当前的说明并更新它们，因为它们不再有效。我们创建了一个[跟踪所有更新的 issue](https://github.com/open-telemetry/opentelemetry-demo/issues/3720)，我们将在 3.0 发布 60 天后从主 README 移除未勾选的条目。

## 感谢

没有贡献者就没有这一切。衷心感谢这个周期中每个开 PR、评审 PR、报告 issue 或参加 SIG 会议的人。清理 PR、遥测重命名、新服务，全部是社区工作，这体现得淋漓尽致。

特别感谢：

- [Felix George](https://github.com/fali007)，感谢让 agentic 服务合并的耐心和投入。
- [Dónal O'Sullivan](https://github.com/osullivandonal) 和 [Florian Lehner](https://github.com/florianl)，感谢持续性能剖析和 firepit。
- [Martin Thwaites](https://github.com/martinjt)，感谢把 OpenTelemetry Weaver 引入 Demo。
- [Florian Bourgey](https://github.com/fbourgey)，感谢推动属性重命名工作。
- [Shenoy Pratik](https://github.com/ps48)，感谢构建遥测健全性测试套件。
- [Cijo Thomas](https://github.com/cijothomas)，感谢推动 OpAMP 服务器。
- [Matthew Wimpelberg](https://github.com/mwimpelberg28)，感谢推动 k6 负载生成器迁移。
- [Piotr Kiełkowicz](https://github.com/Kielek)，感谢一点点啃下漏洞积压直到清零。

我们搞坏 Demo 是为了构建更好的东西。希望你觉得 3.0 值得升级。

试试看，告诉我们你的发现。开个 issue，来 SIG 会议，或在 [CNCF Slack](https://cloud-native.slack.com/archives/C03B4CWV4DA) 找到我们。就是这样工作的。

---

## 总结

**关键结论**

- OpenTelemetry Demo 3.0 是一次有意的破坏性升级
- 如果你一直在运行 Demo，你会发现服务结构变了、属性名称变了、仪表盘失效了——这不是意外，而是故意的
- 此外还改进了负载生成器（从 Locust 迁移到 k6）、添加了端到端遥测健全性测试框架，并清理了 62 项漏洞积压

**行文脉络**

- 我们搞坏了什么（以及为什么）
- 我们新增了什么
- 我们改进了什么
- 复现真实生产环境
- 3.0 为未来奠定了什么
- 行动号召
- 感谢

*（本段由正文结构与核心要点自动整理。）*
