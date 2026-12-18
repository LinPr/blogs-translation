# OpenTelemetry 文档可用性调查洞察

> 原文标题：Insights from the OpenTelemetry Docs Usability Survey
> 原文链接：<https://opentelemetry.io/blog/2024/otel-docs-survey/>
> 发布日期：2024（文中未明确完整日期）

---

## 核心要点

- OpenTelemetry 终端用户 SIG 对社区进行了文档可用性调查，以了解 OpenTelemetry 文档的用户友好程度
- 调查共收到 48 份回复，将用于指导文档改进工作并在关键领域进行提升
- 调查询问用户在哪里查找 OTel 文档、希望在文档中看到更多什么内容，以及如何评价文档的当前状态
- 早期调查显示，三分之二的受访者将全面的文档列为他们入门 OpenTelemetry 时最希望拥有的资源

## 导读

[OpenTelemetry 终端用户 SIG](https://opentelemetry.io/community/end-user/) 近期对社区做了调研，想了解 [OpenTelemetry 文档](https://opentelemetry.io/docs/) 的用户友好程度。在更早的一次调查中，三分之二的受访者把“完善的文档”列为他们在上手 OpenTelemetry 时最希望拥有的顶级资源。于是我们决定再深入挖一挖。（全文分 4 个小节展开。）

---

本次文档可用性调查询问用户：去哪里查阅 OTel 文档、希望在文档中看到更多什么内容、以及如何评价文档的现状。我们收到了 48 份回复，将据此聚焦文档工作，在关键领域做出改进。

衷心感谢每一位参与调查的人！下面我们来回顾结果。

## 关键结论

- 受访者希望能有**更多视觉辅助**，比如图示和截图。
- 在我们询问的三类文档（组件概念、安装说明、故障排查）中，**故障排障文档**被认为最需要改进。
- 当被问及最希望在 OTel 文档中新增什么信息时，最多的回答是**更多示例**和**更广覆盖**——深度和广度都要。
- [Collector](https://opentelemetry.io/docs/collector/) 文档是查阅最频繁的资源，这一发现与 SIG Communications [年终回顾](../year-in-review/#which-pages-were-the-most-popular) 中的页面浏览分析一致。
- 经过归一化与加权后，[Java](https://opentelemetry.io/docs/languages/java/) 文档获得**最高综合评分**，反映出近期对其[组织结构](../year-in-review/#ia-improvements)改进的积极影响。与之相反，[Swift](https://opentelemetry.io/docs/languages/swift/) 文档综合评分最低。
- 在最受欢迎的六套文档中，[JavaScript](https://opentelemetry.io/docs/languages/js/) 文档评分**最低**。

## 详细洞察

### 关于受访者

- 79% 在生产环境使用 OTel。
- 21% 就职于可观测性或 APM 厂商。
- 98% 具备可观测性的既有知识：中级（60%）或专家（38%）。

#### 问：你在查找 OpenTelemetry 信息时，主要依赖哪个来源？

- 总体上，多数受访者（52%）依赖 [opentelemetry.io](https://opentelemetry.io/docs/) 文档。
- 处于可观测性实践早期的受访者（初学者和中级）更倾向于使用 opentelemetry.io 文档。
- 专家级可观测性从业者更偏好代码仓库的文档。

> **以 [opentelemetry.io](https://opentelemetry.io/docs/) 为主信息源的受访者**<br>_按可观测性知识水平_
>
> | 初学者 | 中级 | 专家 |
> | :---: | :---: | :---: |
> |  100% |  62% |  44% |

### 文档愿望清单

#### 问：你希望在 opentelemetry.io 上新增哪些当前没有的功能或信息？

我们请受访者用自己的话描述，希望 [opentelemetry.io](https://opentelemetry.io/docs/) 文档新增什么。我们大致把回答归为六类，有些答案跨多类。完整回答见 [Docs Usability Survey Responses](https://docs.google.com/spreadsheets/d/1kpJQYiEGtpZorICbl-QfYL3mKfeoRLiUywvKcV8fcNA)。

- 更多示例：17（35%）
- 更深或更广覆盖：13（27%）
- 更好的结构：8（17%）
- 增加代码仓库文档：5（10%）
- 其他：2（4%）
- 未作答：7（15%）

![按类别统计功能请求数量的横向条形图](<https://opentelemetry.io/blog/2024/otel-docs-survey/feature-request.png)

#### 问：解释 OpenTelemetry 概念时，更多视觉辅助（例如图示和截图）是否有帮助？

压倒性的 81% 回答“是”：他们希望有更多视觉辅助。

### 文档现状

#### 问：opentelemetry.io 现有文档在解释 OpenTelemetry 各组件方面做得如何？

多数受访者认为组件概念文档处于平均水平，最高评分为 3。

![展示用户对组件概念文档评分（1 低 到 5 高）百分比的堆叠行图](<https://opentelemetry.io/blog/2024/otel-docs-survey/component-explanations.png)

#### 问：OpenTelemetry 的安装说明有多直接、多易用？

多数受访者认为 OTel 说明优于平均，最高评分为 4。中级可观测性知识的受访者评分高于专家：55% 的中级者给安装说明打 4 或 5 分，而专家中只有 17%。

![展示用户对安装说明评分（1 低 到 5 高）百分比的堆叠行图](<https://opentelemetry.io/blog/2024/otel-docs-survey/installation-instructions.png)

#### 问：故障排障部分有多全面？

多数受访者认为这部分文档需要改进。只有 15% 给故障排障文档打 4 或 5 分，且他们都是中级受访者。没有专家级受访者给故障排障文档打高于 3 的分。

![展示用户对故障排障文档评分（1 低 到 5 高）百分比的堆叠行图](<https://opentelemetry.io/blog/2024/otel-docs-survey/troubleshooting.png)

#### 问：你对下列语言和组件的 OTel 文档使用体验打几分？

受访者只需给适用于自己的文档打分，因此我们可以从回答推断哪些文档集使用最多。

- Collector 文档使用最多：77% 的受访者为它打分。
- 接下来五套文档受欢迎程度接近，50%–67% 的受访者打分。

![展示各 OTel 组件评分数的横向条形图](<https://opentelemetry.io/blog/2024/otel-docs-survey/top-six-bar.png)

以下是所有语言和组件的评分表。结果经归一化和加权后，可看到额外洞察：

- Java 文档综合评分最高。
- Swift 文档综合评分最低。

> 💡 **译注**：这里的「归一化加权」不是把「差／一般／好」直接算平均分：它先按各档位的权重归一化，再折算成可横向比较的分数，因此样本量很小的语言（如 PHP 仅 7 份）也可能排在大样本语言（Go 27 份）之前。读小样本调查时，排序的说服力低于「差评占比」——后者对样本量不敏感，更能说明文档究竟卡在哪。

> **你对下列语言和组件的 OTel 文档使用体验打几分？**
>
> | 语言或组件 | 差 | 一般 | 好 | 总评分数 | 归一化加权 |
> | :--- | :---: | :---: | :---: | :---: | :---: |
> | Java     |  3 | 16 |  8 | 27 | 7.3333 |
> | PHP      |  1 |  4 |  2 |  7 | 7.1429 |
> | Go       |  6 | 12 |  9 | 27 | 7.1111 |
> | Collector|  9 | 17 | 11 | 37 | 6.8108 |
> | Python   |  6 | 17 |  8 | 31 | 6.7742 |
> | Kubernetes | 6 | 20 |  6 | 32 | 6.3750 |
> | C++      |  0 |  7 |  0 |  7 | 6.0000 |
> | JavaScript | 3 | 19 |  2 | 24 | 6.0000 |
> | Ruby     |  1 |  5 |  1 |  7 | 6.2857 |
> | Rust     |  4 |  4 |  2 | 10 | 5.6000 |
> | .NET     |  4 |  8 |  2 | 14 | 5.7143 |
> | Erlang   |  1 |  6 |  0 |  7 | 5.4286 |
> | FaaS     |  5 |  7 |  0 | 12 | 4.3333 |
> | Swift    |  3 |  3 |  0 |  6 | 4.0000 |
> | **合计** | 52 | 145 | 51 |    |        |

如果把这些洞察合起来看：使用人数最多、又最需要改进的，是 JavaScript 文档。

> **改进重点应放在哪里？**<br> _JavaScript 是六套最常用文档之一，但评分最低。_
>
> | 语言或组件 | 差 | 一般 | 好 | 总评分数 | 归一化加权 |
> | :--- | :---: | :---: | :---: | :---: | :---: |
> | Go        |  6 | 12 |  9 | 27 | 7.1111 |
> | Java      |  3 | 16 |  8 | 27 | 7.3333 |
> | JavaScript|  3 | 19 |  2 | 24 | 6.0000 |
> | Python    |  6 | 17 |  8 | 31 | 6.7742 |
> | Collector |  9 | 17 | 11 | 37 | 6.8108 |
> | Kubernetes|  6 | 20 |  6 | 32 | 6.3750 |

## 了解更多

详细调查结果见 [Docs Usability Survey Responses](https://docs.google.com/spreadsheets/d/1kpJQYiEGtpZorICbl-QfYL3mKfeoRLiUywvKcV8fcNA)。

## 你的反馈至关重要

再次感谢每一位参与调查的人！你的反馈对引导 OpenTelemetry 的未来发展、确保它持续满足你不断演进的需求至关重要。请通过以下渠道保持联系并留意后续调查：

- [#otel-sig-end-user Slack 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)
- [#otel-comms Slack 频道](https://cloud-native.slack.com/archives/C02UN96HZH6)
- [终端用户资源页面](https://opentelemetry.io/community/end-user/)

---

## 总结

**关键结论**

- OpenTelemetry 终端用户 SIG 对社区进行了文档可用性调查，以了解 OpenTelemetry 文档的用户友好程度
- 调查共收到 48 份回复，将用于指导文档改进工作并在关键领域进行提升
- 调查询问用户在哪里查找 OTel 文档、希望在文档中看到更多什么内容，以及如何评价文档的当前状态

**行文脉络**

- 关键结论
- 详细洞察
- 了解更多
- 你的反馈至关重要

*（本段由正文结构与核心要点自动整理。）*
