# OpenTelemetry 入门调查洞察

> 原文标题：Insights from the OpenTelemetry Getting Started Survey
> 原文链接：<https://opentelemetry.io/blog/2024/otel-get-started-survey/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry End-User SIG 针对用户如何入门 OpenTelemetry 进行了调研，收到 104 份回复
- 调研结果将指导社区和供应商改进入门内容
- 2. 技术栈：79.8% 使用 Kubernetes，63.5% 使用 Docker
- 3. 最重要的组件：83% 认为 Traces 规范、插桩 API/SDK、Metrics 规范最重要

## 导读

入门新技术可能很困难，这就是为什么我们努力去到最终用户所在的地方。作为这一目标的一部分，[OpenTelemetry End-User SIG](https://opentelemetry.io/community/end-user/) 近期对社区进行了调查，以了解如何最好地帮助用户入门 OpenTelemetry。我们收到的 104 份回复将有助于推动社区和厂商改进赋能内容。（全文分 4 个小节展开。）

---

来看看结果吧！

## 关键要点

- 无论 OTel 经验水平如何，大家都希望看到以下内容：
  1. 全面完整的文档（67.3% 的受访者）。
  2. 插桩参考实现（65.3% 的受访者）。
  3. 详细教程（63.4% 的受访者）。
- 受访者大多在使用容器化技术，79.8% 的受访者使用 Kubernetes，63.5% 的受访者使用 Docker。
- 超过 83% 的受访者表示 Traces 规范、插桩 API 与 SDK 以及 Metrics 规范是其 OTel 旅程中最重要的方面。

> 💡 **译注**：Traces（追踪）和 Metrics（指标）是 OpenTelemetry 定义的两类核心 Signal（信号）。Traces 规范描述了如何通过 Span 表示一次请求在分布式系统中的调用链路；Metrics 规范描述了如何以时间序列表达系统测量值。插桩 API 与 SDK 则是各语言实现这些规范的库。

## 详细洞察

### 问：你在搭建可观测性旅程时使用哪些技术？

在 104 名受访者中，大多数在使用容器：79.8% 使用 Kubernetes，63.5% 使用 Docker。

![展示所用技术的图表](<https://opentelemetry.io/blog/2024/otel-get-started-survey/1-technologies-used.png)

### 问：你的组织处于可观测性旅程的哪个阶段？

在 104 名受访者中：

- 25% 是初学者，正在学习可观测性或使用过监控工具。
- 49% 是中级用户，正在建立可观测性实践。
- 26% 是专家，已有成熟的可观测性实践。

![展示可观测性旅程阶段的图表](<https://opentelemetry.io/blog/2024/otel-get-started-survey/2-level.png)

### 问：你的组织使用哪些编程语言？

[JavaScript](https://opentelemetry.io/docs/languages/js/)、[Java](https://opentelemetry.io/docs/languages/java/)、[Go](https://opentelemetry.io/docs/languages/go/) 和 [Python](https://opentelemetry.io/docs/languages/python/) 是最广泛使用的语言，被超过 50% 的受访者使用。

使用的[其他语言](https://opentelemetry.io/docs/languages/other/)包括 Scala、TypeScript、[Erlang/Elixir](https://opentelemetry.io/docs/languages/erlang/)、Perl、R、Lua、Matlab、Julia、Haskell、COBOL、Kotlin 和 SAS。

![展示所用语言的图表](<https://opentelemetry.io/blog/2024/otel-get-started-survey/3-languages.png)

### 问：入门 OpenTelemetry 时你希望有哪些资源？

根据受访者处于可观测性旅程的不同阶段，他们偏好的资源也不同：

- 正在学习可观测性的人和正在建立实践的人希望看到全面完整的文档以及详细教程和视频。
- 已有成熟实践的人更偏好插桩参考实现以及全面完整的文档。

![展示期望资源的图表](<https://opentelemetry.io/blog/2024/otel-get-started-survey/4-resources.png)

### 问：在你的 OTel 旅程中，项目的哪个部分对你最重要？

大多数受访者表示 [Traces 规范](https://opentelemetry.io/docs/specs/otel/trace/api/)、[插桩 API 与 SDK](https://opentelemetry.io/docs/languages/) 以及 [Metrics 规范](https://opentelemetry.io/docs/specs/otel/metrics/api/) 对他们最重要。

![展示最重要方面的图表](<https://opentelemetry.io/blog/2024/otel-get-started-survey/5-importance.png)

## 了解更多

如需更详细地查看调查结果，请查看[结果](https://github.com/open-telemetry/sig-end-user/tree/e834e9da4494b626d1e4a4936fba31563b37b607/end-user-surveys/getting-started?from_branch=main)。

## 保持联系

感谢每一位参与调查的人！我们依靠你的反馈来帮助指导 OpenTelemetry 的未来发展并确保它持续满足你不断演变的需求。我们将在以下渠道发布后续调查：

- [#otel-sig-end-user Slack 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)——你也可以在这里联系我们！
- [最终用户资源页面](https://opentelemetry.io/community/end-user/)。

---

## 总结

**关键结论**

- OpenTelemetry End-User SIG 针对用户如何入门 OpenTelemetry 进行了调研，收到 104 份回复
- 调研结果将指导社区和供应商改进入门内容
- 2. 技术栈：79.8% 使用 Kubernetes，63.5% 使用 Docker

**行文脉络**

- 关键要点
- 详细洞察
- 了解更多
- 保持联系

*（本段由正文结构与核心要点自动整理。）*
