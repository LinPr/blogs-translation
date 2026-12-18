# 来自 OpenTelemetry 开发者体验调查的洞察

> 原文标题：Insights from the OpenTelemetry Developer Experience Survey
> 原文链接：<https://opentelemetry.io/blog/2025/devex-survey/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Developer Experience SIG 对社区进行了调研，以更好地了解如何改善开发者体验
- 共收到 218 份回复，将用于指导 SIG 工作优先级
- 83% 在生产环境使用 OTel
- 77.4% 不为供应商工作
- 82% 认为组织处于可观测性旅程的中级或高级阶段
- 平台以 Kubernetes (68.2%) 和 AWS (34.6%) 为主

## 导读

OpenTelemetry 开发者体验 SIG 近期调查了社区，以更好地了解 SIG 能在哪些方面最大程度地改善开发者体验。我们收到了 218 份回复，将用于指导 SIG 内部工作的优先级排序。本篇文章总结了我们的发现以及近期将聚焦的方向。（全文分 3 个小节展开。）

---

感谢所有参与调查的人！如果你有兴趣加入这些工作或对 OpenTelemetry 开发者体验可以改进的方面有更多见解，请随时联系我们。SIG 的联系信息可在社区仓库的
[跨领域 SIG 列表](https://github.com/open-telemetry/community/?tab=readme-ov-file#cross-cutting-sigs)
中找到，我们在 GitHub 上也有自己的
[仓库](https://github.com/open-telemetry/sig-developer-experience)。

## 关键要点

调查回复突出了改进文档、更深入示例以及在调试、配置和生产环境部署 OpenTelemetry 方面需要更实质性指导的需求。以下为主要关注领域：

- 文档：
  - 文档难以导航，需要用户在 OpenTelemetry 网站和 GitHub 仓库之间切换。许多用户反映需要从各种来源拼凑信息。
  - 缺少 SDK 和 Collector 的生产环境使用示例。
- 本地调试：
  - 很难知道为什么导出不起作用、SDK 是否在丢弃数据。更好的本地调试工具将有助于故障排除。
- SDK 配置：
  - 整体复杂性（配置和概念两方面）
  - SDK 配置复杂，许多用户指出排查 exporter 是最痛苦的部分。
- Collector 运维：
  - 需要 Collector 配置及其组件的调试指导。OTTL 被多次提到难以排查。

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于在处理管道中转换遥测数据的表达式语言，功能强大但语法复杂，调试困难是社区常见反馈。

## 详细洞察

### 关于受访者

调查回复来自用户，其中大多数在生产环境中使用 OpenTelemetry（83%），且不在厂商工作（77.4%）。82% 认为其组织在可观测性旅程中处于中级或高级阶段。

使用的平台倾向于 Kubernetes（68.2%）和 AWS（34.6%），裸金属仍占相当比例（12%）。

编程语言分布在 Go、Java、JavaScript、Python 和 .NET 等常见语言之间，但也有较广泛的分布，甚至包括没有官方 API/SDK 实现的语言，如下图二所示。

虽然后端或运维工作者占受访者的大多数，但移动端和浏览器也有所代表，见下图三：

![问卷回复图表。问题：你的组织在可观测性旅程中的位置？](<https://opentelemetry.io/blog/2025/devex-survey/image3.png)

![问卷回复图表。问题：你在哪些平台上运行 OpenTelemetry？](<https://opentelemetry.io/blog/2025/devex-survey/image11.png)

![问卷回复图表。问题：你使用哪些编程语言与 OpenTelemetry 配合？](<https://opentelemetry.io/blog/2025/devex-survey/image7.png)

![问卷回复图表。问题：你通常从事哪类服务？](<https://opentelemetry.io/blog/2025/devex-survey/image9.png)

### 文档

结果显示，绝大多数人在开始使用 OpenTelemetry 时从网站和语言 GitHub 仓库获取第一手信息（75.1% 和 43.8%），25.1% 从其厂商的文档开始。然而，在与手动插桩、自动插桩和 SDK 设置相关的三个问题中，不清楚的文档排名第一。在 Collector 方面，它仅次于"配置 processors"排名第二。

关于文档用户体验的更多细节可在终端用户 SIG 进行的
[调查](https://opentelemetry.io/blog/2024/otel-docs-survey/)
结果中找到。

### Collector 使用

结果显示，Collector 入门倾向于比较容易，但从 Collector 运维问题和整体体验问题的结果来看，入门和使用更复杂管道或在更大部署中运维之间似乎存在差距。详见未来计划部分。

有趣的是，在"你使用哪个 Collector？"这个问题上，_collector-contrib_ 占了很大比例。遗憾的是，尚不清楚这是因为不了解 OCB
（[https://github.com/open-telemetry/opentelemetry-collector/tree/main/cmd/builder](https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/cmd/builder?from_branch=main)）
来构建自定义镜像、不感兴趣，还是缺少相关文档。

![问卷响应图表。问题：开始运维 OpenTelemetry Collector 有多复杂？](<https://opentelemetry.io/blog/2025/devex-survey/image10.png)

![问卷响应图表。问题：你在哪些环境中使用 OpenTelemetry Collector？](<https://opentelemetry.io/blog/2025/devex-survey/image6.png)

![问卷响应图表。问题：你使用哪种 Collector 发行版？](<https://opentelemetry.io/blog/2025/devex-survey/image4.png)

### SDK 与插桩

手动插桩和 SDK 入门略微偏向更困难。另一方面，自动插桩明确倾向于更容易入门。尽管自动插桩入门相对简单，但结果显示丰富遥测数据更为困难。

![问卷响应图表。问题：你是否直接使用 OpenTelemetry SDK 或通过所用语言的厂商 SDK？](<https://opentelemetry.io/blog/2025/devex-survey/image1.png)

![问卷响应图表。问题：使用 OpenTelemetry 手动插桩你的应用有多复杂？](<https://opentelemetry.io/blog/2025/devex-survey/image8.png)

![问卷响应图表。问题：开始使用 OpenTelemetry SDK 有多复杂？](<https://opentelemetry.io/blog/2025/devex-survey/image2.png)

![问卷响应图表。问题：开始使用自动插桩有多复杂？](<https://opentelemetry.io/blog/2025/devex-survey/image5.png)

### 调试

在调查最后一个问题"可以改变什么来改善开发者体验？"的回复中，一个共同主题是希望有一个更容易设置的本地环境——可以在本地看到运行应用产生的所有遥测数据——以及希望 SDK 在开发和生产中出问题时（如数据被丢弃或 exporter 配置错误）提供更多信息。

## 未来计划

受访者的反馈是我们努力改善 OpenTelemetry 开发者体验的宝贵资源。我们将把部分反馈导向相应 SIG，着手原型化一些解决方案，并与其他团队跟进。

再次感谢所有参与调查的人！虽然调查已经结束，但我们仍欢迎反馈。如果你想提供更多信息或加入我们，请随时通过
[Slack 或每周会议](https://github.com/open-telemetry/community/?tab=readme-ov-file#cross-cutting-sigs)
联系我们。

---

## 总结

**关键结论**

- OpenTelemetry Developer Experience SIG 对社区进行了调研，以更好地了解如何改善开发者体验
- 共收到 218 份回复，将用于指导 SIG 工作优先级
- 83% 在生产环境使用 OTel

**行文脉络**

- 关键要点
- 详细洞察
- 未来计划

*（本段由正文结构与核心要点自动整理。）*
