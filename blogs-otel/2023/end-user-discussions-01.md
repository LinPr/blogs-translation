# OpenTelemetry 终端用户讨论纪要（2023 年 1 月）

> 原文标题：OpenTelemetry End-User Discussions Summary for January 2023
> 原文链接：<https://opentelemetry.io/blog/2023/end-user-discussions-01/>
> 发布日期：2023-01（文中未明确完整日期）

---

## 核心要点

- 这是 OTel 终端用户讨论月度纪要系列的第一篇，从 2023 年 1 月的会议开始
- 讨论采用 Lean Coffee 形式：与会者把自己的话题贴到 像这样的 Agile Coffee 看板 上，大家投票决定要讨论哪些
- OpenTelemetry 的采用与赋能
- 开发者必须在心理上准备好开始给代码做插桩，要记得可能需要深入既有代码去插桩
- “大爆炸”式全盘上线未必是采用 OpenTelemetry 的最佳方式，对组织而言可能过于沉重。从一个或两个组件开始

## 导读

本文由 [Henrik Rexed](https://github.com/henrikrexed)（Dynatrace）、[Michael Hausenblas](https://github.com/mhausenblas)（AWS）、[Pranay Prateek](https://github.com/pranay01)（SigNoz）、[Rynn Mancuso](https://github.com/musingvirtual)（Honeycomb）和 [Reese Lee](https://github.com/reese-lee)（New Relic）共同贡献。（全文分 4 个小节展开。）

---

每月，OpenTelemetry（OTel）社区的用户都会聚在一起，谈论他们在真实场景中如何使用 OpenTelemetry。会议分为美洲（AMER）、欧洲/中东/非洲（EMEA）和亚太（APAC）三场。讨论采用 [Lean Coffee 形式](https://agilecoffee.com/leancoffee/)：与会者把自己的话题贴到 [像这样的 Agile Coffee 看板](http://agile.coffee/?http_ok#b3b37364-d40e-4029-847c-8ee059d60855) 上，大家投票决定要讨论哪些。

这是与 OpenTelemetry 社区其他用户认识、并在实战中学习/分享 OpenTelemetry 使用经验的好机会。每场会议都有一位 OTel 治理委员会成员或维护者出席，帮助答疑、听取反馈，并为讨论的话题补充背景与见解。

这是 OTel 终端用户讨论月度纪要系列的第一篇，从 2023 年 1 月的会议开始。

## 我们聊了什么

本月三场会议中出现了几个共同主题：

- OpenTelemetry 的采用与赋能
- [Connectors](https://github.com/open-telemetry/opentelemetry-collector/pull/6140)（Collector）
- [Service Graph Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/d02d376f20a67762c85766590249911b77198b8b/processor/servicegraphprocessor?from_branch=main)（Collector）
- 信号关联（例如 metrics/traces 关联、logs/traces 关联）

下面我们就深入这些以及其他话题。

## 讨论亮点

以下是本月讨论的小结。

### OpenTelemetry Collector

#### 1- OpenTelemetry Transformation Language（OTTL）

**问：** exporter 会支持 [OTTL](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/6f6508287432467610c3385020845f1bac937532/pkg/ottl?from_branch=main)（一种用于转换 OpenTelemetry 数据的语言）吗？用例：数据需要转换，但不想在 processor 里做。

**答：** 出于关注点分离的考虑，OTTL 不太可能被加入 exporter；不过这或许可以用 [connectors](https://github.com/open-telemetry/opentelemetry-collector/pull/6140)（一种新的 Collector 组件，作为 exporter/receiver 对把管道拼接起来）或 [routing processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/71fc94173de0ee2cf1bd9d38d4c16ea20722a362/processor/routingprocessor?from_branch=main) 来解决。routing processor 会读取 HTTP 请求或属性，并把数据路由到指定的 exporter。

> 💡 **译注**：**OTTL（OpenTelemetry Transformation Language）** 是 Collector 中用于在 pipeline 内对遥测数据做转换、过滤的专用语言，常配合 transform processor 使用。**Connector** 是 Collector 的一种组件，既是上一段 pipeline 的 exporter、又是下一段 pipeline 的 receiver，可把多条管道串联/分叉，实现数据扇出、聚合等。

#### 2- Service Graph Processor

**问：** 如何用 OpenTelemetry 生成服务图（service graph）、产出指标，并把数据发送到可视化工具？

**答：** [Service Graph Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/d02d376f20a67762c85766590249911b77198b8b/processor/servicegraphprocessor?from_branch=main) 负责生成服务图。该 processor 仍处于 alpha 阶段，因此围绕服务图还存在一些已知问题，比如依赖映射。单个 span 并不包含完整上下文，要得到完整画面，必须把 span 发到一个中心化的服务。

#### 3- 在 pipeline 中分流数据

**问：** 如果我想用 Collector 把不同数据集合发给不同后端，最佳做法是什么？

**答：** 可以用 [connectors](https://github.com/open-telemetry/opentelemetry-collector/pull/6140)（一种新的 Collector 组件，作为 exporter/receiver 对把管道拼接起来）来解决。Connectors 即将上线。更多信息见 [Connector PR](https://github.com/open-telemetry/opentelemetry-collector/pull/6372)。

另一种方式是使用 [routing processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/71fc94173de0ee2cf1bd9d38d4c16ea20722a362/processor/routingprocessor?from_branch=main)。它读取 HTTP 请求或属性，把数据路由到指定 exporter。但这种方式需要建立新的网络连接，效率可能不高。

#### 4- 处理遥测数据中的时钟漂移

**问：** 当服务器之间时钟不同步时，会出现某些数据点被记录到“未来”的情况。能否在 OTel Collector 层面做点什么来缓解？

**答：** 时钟偏移（clock skew）总会发生，时钟无法完全同步，尤其在微服务架构中。生成遥测数据的系统的所有者，更了解自家时钟的特性，由他们来处理更合适。Collector 并不适合解决这一问题。

#### 5- Collector 高级部署与配置

**问：** 什么时候该水平扩展（增加副本），什么时候该改单个 collector 的配置？什么时候加 collector、什么时候改配置？

**答：** 部署和配置 Collector 时需要考虑几点：

- 如果你的 Collector 里只有无状态组件，可以基于指标进行扩缩（加副本）。
- 可以按处理类型对 pipeline 做分片。例如建一条 metrics pipeline、一条 logs pipeline、一条 traces pipeline，因为它们的工作负载各不相同。
- 也可以按处理的数据类型拆分 Collector。如果某个 namespace 中含 [个人身份信息（PII）](https://www.investopedia.com/terms/p/personally-identifiable-information-pii.asp) 的数据更多，你可能想为该 namespace 部署一台专用 Collector，并使用 [attributes processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/ecf97200a5140932805ed4a4cc66f2927e2cfb8e/processor/attributesprocessor/README.md?from_branch=main) 做处理。

### OpenTelemetry 采用与赋能

**问：** 如果你已在组织内决定采用 OpenTelemetry……接下来呢？在不让开发者感到不堪重负的前提下，如何推广 OpenTelemetry、让他们用得起劲？

**答：** 社区的一些建议：

- 找到愿意做 OpenTelemetry champion（布道者/推广者）的人
- 把 OpenTelemetry 新手和熟悉它的人结对
- OpenTelemetry 的真正价值，要等你插桩了若干服务、看清它们如何串联起来后才会显现
- 开发者必须在心理上准备好开始给代码做插桩，要记得可能需要深入既有代码去插桩
- “大爆炸”式全盘上线未必是采用 OpenTelemetry 的最佳方式，对组织而言可能过于沉重。从一个或两个组件开始。

### OpenTelemetry 语言 API 与 SDK

#### 1- 新语言插桩

**问：** 怎么找到不同语言（例如 [Dart](https://dart.dev)、[Lua](https://www.lua.org)）的 OTel 实现信息？

**答：** [CNCF Slack](https://communityinviter.com/apps/cloud-native/cncf) 总是个不错的起点。有按语言划分的频道，命名规则为 **otel-&lt;language_name>**。如果没找到你所用语言的频道，欢迎在 [OpenTelemetry CNCF Slack 频道](https://cloud-native.slack.com/archives/CJFCJHG4Q) 或 [GitHub](https://github.com/open-telemetry/community) 上发起讨论，例如 [这个关于 OTel for Perl 的 issue](https://github.com/open-telemetry/community/issues/828)。也可以查看 [此页面](https://opentelemetry.io/docs/languages/other/) 了解更多信息。

#### 2- Python 插桩

**问：** Python 的自动插桩成熟度如何？使用 OpenTelemetry Python 的人体验如何？

**答：** Python 自动插桩仍处于 beta 阶段；不过已有公司在生产环境使用 OTel Python，因此在生产中大概率不会出问题。作为一个 SIG，OTel Python 尽量避免发布破坏性变更，但和所有事一样，无法保证绝对没有破坏性变更。Python 插桩何时标记为 stable，尚无明确时间表。

### 其他话题

#### 1- OpenTelemetry exemplars

**问：** 用户在哪里可以深入了解 [Exemplars](https://opentelemetry.io/docs/specs/otel/metrics/data-model/) 及其在真实场景中的使用？

**答：** [Exemplars](https://opentelemetry.io/docs/specs/otel/metrics/data-model/) 用于把 OpenTelemetry 的 [metrics](https://opentelemetry.io/docs/concepts/signals/metrics/) 与 [traces](https://opentelemetry.io/docs/concepts/signals/traces/) 关联起来。Exemplars 目前仍处于早期开发阶段，还有更多工作要做。关于 exemplars 的最新进展，可查看 CNCF 上的 [#otel-metrics 频道](https://cloud-native.slack.com/archives/C01NP3BV26R) Slack。也可参考 [Michael Hausenblas 近期关于该话题的演讲](https://www.slideshare.net/Altinity/osa-con-2022-signal-correlation-the-ho11y-grail-michael-hausenblas-awspdf)。

> 💡 **译注**：**Exemplars** 是附在 metric 数据点上的示例引用（例如一条 trace 的 trace ID、span ID），用于把指标与其来源的链路关联起来，是 metrics/traces 信号关联的关键机制。

#### 2- traces 与 logs 的关联

**问：** 有没有更简便地把 traces 关联到 logs 的方法？

**答：** 实现关联需要时间，目前在持续推进。某些语言（如 Java、Go）的关联工作比其他语言更成熟。最好的做法是在与你情况相关的某个语言专属仓库里提出该问题。一个可行的变通方案是：在 log 层面发起 trace，这样每条 log 都有自己的关联 trace。

#### 3- Profiling

**问：** OpenTelemetry 中 Profiling 的进展如何？

**答：** 已有一份关于 profiling 的 OTel proposal，已被接受，正在积极开发与讨论中。当前重点是先敲定协议，然后才能开始 SDK 层面的工作。可在 GitHub 查看 [profiling 仓库](https://github.com/open-telemetry/opentelemetry-profiling)，以及 [Profiling Vision pull request](https://github.com/open-telemetry/oteps/pull/212)。

> 💡 **译注**：**Profiling（性能剖析）** 是 OTel 继 traces/metrics/logs 之后的第四类信号（signal），用于采集程序运行时的调用栈采样数据，定位热点函数与资源消耗。OTel 正在将其纳入统一的可观测性体系。

#### 4- 上下文传播

**问：** 浏览器无法自动追踪上下文传播（context propagation），必须手动处理。现有变通方案开销很大，该如何解决？

**答：** 解决办法是加入 [JavaScript SIG](https://cloud-native.slack.com/archives/C01NL1GRPQR) 并在那里提出该问题。如果有人在内部开发了解决此问题的 API，能贡献回 OTel 社区就太好了。

> 💡 **译注**：**Context Propagation（上下文传播）** 是分布式链路追踪的核心机制——通过在请求跨越进程/服务边界时传递 trace context（如 W3C TraceContext 头），把多个服务串联成一条完整 trace。浏览器侧没有标准化的自动注入机制，因此 JS 场景需要特别处理。

## 会议纪要与录像

如需深入了解上述话题，请查看：

- [AMER](https://docs.google.com/document/d/1p_FoGbLiDC9VPqqLblJqQtHBn3tr-aPxhu2GaIykU6k/edit?usp=sharing) 会议纪要 + [会议录像](https://www.youtube.com/watch?v=a_Hr515wl9U)
- [EMEA](https://docs.google.com/document/d/1fh4RWyZ-ScWdwrgpRHO9mnfqLSKfxUTf4wZGdUvnnUM/edit?usp=sharing) 会议纪要
- [APAC](https://docs.google.com/document/d/1eDYC97LfvE428cpIf3A_hSGirdNzglPurlxgKCmw8o4/edit?usp=sharing) 会议纪要

今后，我们将会录制所有终端用户讨论会议。

## 加入我们！

如果你有关于所在组织如何使用 OpenTelemetry 的故事，我们很想听！分享方式：

- 在 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 参加我们每月的 [终端用户讨论组会议](https://opentelemetry.io/community/end-user/discussion-group/)
- [参加我们的 OTel in Practice 系列活动](https://opentelemetry.io/community/end-user/otel-in-practice/)
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post) 上分享你的故事

请关注 OpenTelemetry 的 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [Twitter](https://twitter.com/opentelemetry)，并用 **#OpenTelemetry** 标签分享你的故事！

---

## 总结

**关键结论**

- 这是 OTel 终端用户讨论月度纪要系列的第一篇，从 2023 年 1 月的会议开始
- 讨论采用 Lean Coffee 形式：与会者把自己的话题贴到 像这样的 Agile Coffee 看板 上，大家投票决定要讨论哪些
- OpenTelemetry 的采用与赋能

**行文脉络**

- 我们聊了什么
- 讨论亮点
- 会议纪要与录像
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
