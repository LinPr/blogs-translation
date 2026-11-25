# 给 AI Gateway 加上分布式追踪：我的 LFX Mentorship 之旅

> 原文标题：Adding distributed tracing to AI Gateway: My LFX mentorship journey
> 原文链接：https://www.cncf.io/blog/2025/10/20/adding-distributed-tracing-to-ai-gateway-my-lfx-mentorship-journey/
> 发布日期：2025-10-20
> 原文作者：Zhengke Zhou

---

## 核心要点

- kgateway 的 AI Gateway 基于 Envoy 的 **extproc**（外部处理）能力实现：所有发往 LLM 服务商的请求都由扩展程序拦截处理。
- 项目之前只有 Logs 与 Metrics：Metrics 只能回答「发生了什么」，回答不了「在哪里发生」，排障仍需在大量日志里翻找。
- 该项目为 AI Gateway 补上 Traces，并遵循 **OpenTelemetry GenAI 语义约定**，同时支持 OpenAI、Anthropic、Gemini 等多家服务商。
- 配置面收敛到 **GatewayParameters** 一个 CRD：用户在其中指定 tracing 后端、采样率与 OTel tracer。
- 最大的工程教训是测试策略：先做 E2E（把 trace 直接发到 Tempo、用 TraceQL 断言）比写单元测试复杂得多，最终改为让 Collector 输出结构化日志、用 `kubectl logs` 取全部 trace 数据。
- 作者给出的可复用经验：**先贡献、再申请**——在投递申请前就提 PR 解决实际问题，是最有效的「能力证明」。

## 导读

这是一篇 mentor 项目复盘，作者是 LFX Mentorship 的学员 Zhengke Zhou，任务是把 OpenTelemetry 分布式追踪接进 kgateway 的 AI Gateway。文章前半段讲申请策略（先深入用产品、先在社区提 PR，再交申请），后半段是真正的技术内容：control plane 与 data plane 怎么分工、为什么各家 LLM 的响应格式差异是核心难点、以及他在测试策略上踩的坑。对想参与开源的学生，这是一份可操作的路线图；对做 AI 网关可观测性的人，第 3 节之后的部分有直接参考价值。

---

在当下快速演进的 AI 图景里，如何有效监控与调试 AI Gateway 已经成为一个关键挑战。本文分享我通过 LFX Mentorship 项目的完整经历——在这个项目里，我给 kgateway 的 AI Gateway 功能加上了 OpenTelemetry 分布式追踪支持。

从 LFX Mentorship 的申请策略，到项目实施过程中的挑战与心得，希望这篇文章能给想参与开源项目的同学提供有价值的参考。

### 我的背景与准备

在申请 LFX Mentorship 之前，我在实习期间就已经接触过 [OpenTelemetry](https://opentelemetry.io/)，具备可观测性领域的基础知识。更重要的是，我参与了 Jaeger 社区的开发工作，为 traces [增加了 Clickhouse 支持](https://github.com/jaegertracing/jaeger/pull/6935)，这让我有了分布式追踪的实际经验。

这些经历让我觉得，这个关于 AI Gateway 分布式追踪的 LFX Mentorship 项目，是一个既能深入学习、又能回馈开源社区的绝佳机会。

### 申请策略：先贡献，后申请

我知道大家看到感兴趣的项目时都会很兴奋，恨不得立刻投递申请。我采取的是另一种策略：**先深入理解项目、积极参与社区，然后再提交申请**。

### 深度体验产品

我没有急着提交申请，而是先去实际体验项目涉及的产品：[AI Gateway](https://kgateway.dev/docs/ai/about/)。在使用过程中我发现了一个实际问题——我无法直接访问官方指南里提到的那些 LLM 服务商。

### 主动解决问题

我不只是报告了问题，而是主动提出了解决方案。我把这个问题带到了社区 Slack 里：

![作者在 Slack 中提出 LLM 服务商端点无法访问的问题](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-17-at-2.38.52-PM.jpg)

最终，我成功提交了 [PR：允许覆盖默认的 LLM 服务商端点](https://github.com/kgateway-dev/kgateway/pull/11282)，解决了这个配置问题。

### 为什么这种做法很重要

通过在申请前就贡献代码，我达成了几个目标：

- **深入理解项目**：真正搞懂了项目的架构与痛点
- **建立信任**：向导师证明我有能力完成项目任务
- **融入社区**：提前与社区成员建立了联系

## 项目核心：为 AI Gateway 增加分布式追踪

### 要解决的问题

AI Gateway 是用 Envoy 的 extproc 功能实现的：所有发往 LLM 服务商的请求都会被扩展程序拦截并处理。目前，AI Gateway 在可观测性领域已经引入了 Metrics（可观测性的三大信号是 Logs、Metrics、Traces）。但问题发生时，Metrics 只能告诉我们「发生了什么」，却无法告诉我们「问题发生在哪里」——我们只能在海量日志里翻找排障，既费时又低效。

分布式追踪可以帮我们做到：

- **可视化请求流向**：清楚看到请求在系统中经过的完整路径
- **快速定位问题**：通过查询失败的请求（例如 `attributes.http.status=400`）迅速找到问题
- **性能分析**：理解各阶段的延迟
- **监控 LLM 调用**：跟踪对不同 LLM 服务商的调用与性能

> 💡 **译注**：这里的 `attributes.http.status=400` 是 OpenTelemetry 的 Span 属性写法——属性名带 `http.` 前缀表示它来自 HTTP 语义约定。能这么查，前提是网关在 span 上如实记录了 HTTP 层的结果，而不是只记「这次 LLM 调用失败了」。这也说明为什么语义约定比自定义字段重要：只有字段名统一，跨服务商的横向比较与告警才写得出来。

### 项目目标

我们的目标是为 AI Gateway 提供完整的可观测性支持：

**1. 配置灵活性**：用户可以配置 OpenTelemetry tracer 与 Span Exporter

**2. 标准化追踪**：遵循 [OpenTelemetry 的 GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-spans/)

**3. 多厂商支持**：支持 OpenAI、Anthropic、Gemini 等多家 LLM 服务商

**4. 易用性**：提供简单的配置方式和清晰的文档

### 设计方案

项目分成两大部分，更多细节见 [EP-11777](https://github.com/kgateway-dev/kgateway/blob/main/design/11177.md)：

**Control Plane**：通过 GatewayParameters API 提供配置接口，用户可以在其中指定追踪后端、采样率等参数。

**Data Plane**：在 AI 扩展服务里实现真正的分布式追踪逻辑，采集并导出 trace 数据。

关键挑战在于处理不同 LLM 服务商之间的响应格式差异。每家服务商的 API 响应结构都不一样，我们需要统一提取模型名、token 用量、响应状态等关键信息，并按 OpenTelemetry 标准格式化。

下图把请求路径与 trace 的出口画在一起：

{{< figure src="/images/posts/cncf/1327-adding-distributed-tracing-to-ai-gateway-my-lfx-mentorship-journey/01-trace-path.svg"
    caption="control plane 通过 GatewayParameters 下发 tracing 配置；data plane 在 extproc 中拦截请求并生成 span，经 OTLP 送到 Collector / Tempo / Grafana。" >}}

## 开发过程中的重要教训

### 关键的测试策略教训

项目早期我犯了一个重要错误——跳过单元测试，直接去做端到端（E2E）测试。当时我选择把生成的 trace 直接发送到 Tempo 做验证。用 Helm 装 Tempo 和 Grafana 确实很简单，向网关发请求后也能清楚观察到 trace 的生成，但当要写自动化测试时，这种方式变得极其复杂。

**问题所在：**

- 需要编写复杂的 TraceQL 查询来验证数据
- TraceQL 语法难以调试，耗费了大量时间
- 测试环境配置复杂、难以维护

**更好的方案：**

在与导师 Nina 讨论之后，我了解到系统里早就有一个更简单的办法：把 trace 发给 OTel Collector，由 Collector 输出结构化日志。这样我们就可以用 `kubectl logs` 直接从容器日志里取出全部 trace 数据，大大简化了测试过程。

### 关键收获

**1. 先写单元测试**：单元测试能更快验证核心逻辑，避免在复杂的集成环境里调试

**2. 及时求助**：遇到困难时不要一个人死磕——导师的经验能帮你少走弯路

**3. 了解已有工具**：充分了解项目现有的测试工具与方法，避免重复造轮子

### 社区协作

在整个开发过程中，kgateway 社区的支持至关重要。无论是技术讨论还是代码评审反馈，社区成员总是非常乐于帮忙。这让我深切体会到开源项目的协作精神。

## 项目成果与价值

### 落地的功能

通过这个项目，我们为 kgateway 的 AI Gateway 增加了完整的分布式追踪支持：

- **统一的配置接口**：用户可以通过 GatewayParameters 轻松配置分布式追踪
- **多厂商支持**：支持 OpenAI、Anthropic、Gemini 等主流 LLM 服务商
- **标准化追踪**：遵循 OpenTelemetry GenAI 语义约定
- **灵活部署**：支持发送到任何兼容 OTLP 的后端存储

### 如何体验分布式追踪功能

想自己体验一下这个分布式追踪功能？按下面的步骤可以快速搭起一套完整的测试环境：

**1. 安装 Gateway**

参照 [快速开始指南](https://kgateway.dev/docs/quickstart/)。安装时选择开发版本 v2.1.0。

**2. 启用 AI 扩展**

按 [Set up AI Gateway](https://kgateway.dev/docs/ai/setup/) 操作时，注意以下几处配置：

升级 kgateway 并启用 AI Gateway 扩展：

![升级 kgateway 并启用 AI Gateway 扩展](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-21-at-12.28.38-PM.jpg)

创建带分布式追踪配置的 GatewayParameters 资源：

![创建带分布式追踪配置的 GatewayParameters 资源](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-21-at-12.27.39-PM.jpg)

**3. 部署 OTel 组件栈**

我们只需要 traces 相关组件。如果需要其他功能（logs、metrics），请参考 [OTel Stack](https://kgateway.dev/docs/observability/otel-stack/)。

安装 Tempo：

![安装 Tempo](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-21-at-12.29.52-PM.jpg)

安装 OTel Collector：

![安装 OTel Collector](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-21-at-12.35.40-PM.jpg)

配置 Grafana，以便更直观地观察 trace

用 [deploy-grafana-using-helm-charts](https://grafana.com/docs/grafana/latest/setup-grafana/installation/helm/#deploy-grafana-using-helm-charts) 安装 Grafana。

![Grafana 中的 Tempo 数据源配置页面](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-17-at-2.43.06-PM.jpg)

把 Tempo 配置为数据源，URL 字段填 `http://tempo.telemetry:3100`。

**4. 创建 tracing 策略**

![创建 tracing 策略](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-21-at-12.37.56-PM.jpg)

**5. 发送测试请求**

用 [Ollama 跑本地 LLM](https://kgateway.dev/docs/ai/ollama/) 发送一个测试请求：

![用 Ollama 发送测试请求](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-21-at-12.40.40-PM.jpg)

**6. 验证分布式追踪**

通过命令行检查 trace 是否被正常采集：

![通过命令行检查 trace 采集情况](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-21-at-12.42.37-PM.jpg)

通过 Grafana 更直观地观察 trace：

![Grafana 中的 Tempo 查询页面](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-17-at-2.44.46-PM.jpg)

这说明分布式追踪功能工作正常，你的 AI Gateway 请求已经被完整追踪并记录下来！

### 个人收获

通过 LFX Mentorship，我不只完成了一个有意义的技术项目，更重要的是：

- **深度参与开源**：从使用者变成贡献者，深入理解开源项目如何运转
- **技术能力提升**：在分布式追踪、AI Gateway 架构等方面有了更深的理解
- **协作能力增强**：学会如何在国际化团队里有效沟通与协作

## 给想参与开源的同学们的建议

### LFX Mentorship 申请策略

**1. 提前准备**：在申请之前就开始关注并参与目标项目

**2. 主动贡献**：通过小的 PR 或 issue 报告建立社区信任

**3. 深入理解**：确保自己真正理解项目的技术栈与业务价值

**4. 展示能力**：用实际的代码贡献证明你的技术能力

### 项目执行建议

**1. 保持沟通**：定期与导师、社区同步进展与问题

**2. 增量推进**：从小功能做起，逐步构建完整方案

**3. 重视测试**：先写单元测试，再做集成测试

**4. 文档先行**：好的文档能帮社区更好地理解与使用你的贡献

## 结语

从申请 LFX Mentorship 到完成 AI Gateway 分布式追踪项目，这段经历让我深刻理解了开源社区的力量与价值。技术本身很重要，但学会如何与社区协作、解决真实问题、为更广泛的用户创造价值，更加重要。

如果你也对开源贡献感兴趣，为什么不从今天开始？找一个你感兴趣的项目，提交你的第一个 issue 或 PR。每一次微小的贡献，都是通往更大目标的一步。

最后，特别感谢我的导师 [@Nina](https://github.com/npolshakova) 和 [@Andy](https://github.com/andy-fong)，感谢他们抽出宝贵时间指导我完成这个项目！

## 总结

- **AI Gateway 的追踪难点不在埋点，在归一化**：extproc 里能拿到请求与响应，但 OpenAI、Anthropic、Gemini 的响应结构各不相同，要先统一提取模型名、token 用量与状态，才能按 GenAI 语义约定填 span 属性。
- **control plane 与 data plane 的边界要早定**：配置（后端地址、采样率、tracer）走 GatewayParameters 这类 CRD，埋点逻辑留在扩展服务里，用户就不用碰 data plane 的代码。
- **测试策略是最容易返工的地方**：直接对 Tempo 断言意味着要写 TraceQL、维护一套 Tempo + Grafana，成本高且难调试；让 Collector 把 span 打成日志、用 `kubectl logs` 断言，是更廉价的等价做法。
- **申请开源项目的有效信号是「先有贡献」**：作者先在社区提 PR 修掉真实配置问题，再提交申请——这比简历更能证明能完成任务。
- **给排障者的实践价值**：有了 traces 之后，定位失败请求从「在日志里 grep」变成「按 `attributes.http.status=400` 过滤」，这也是 Metrics 与 Traces 的分工所在。
- 一句话概括：这个项目的技术含量不在接入 OTel，而在把「各家 LLM 不一样」这件事消化在网关里，让上层只看到统一的一次调用。
