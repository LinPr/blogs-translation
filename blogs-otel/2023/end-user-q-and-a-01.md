# 终端用户问答系列：在 GraphQL 中使用 OTel

> 原文标题：End-User Q&A Series: Using OTel with GraphQL
> 原文链接：https://opentelemetry.io/blog/2023/end-user-q-and-a-01/
> 发布日期：2023-02-09

---

## 核心要点

- Dynatrace 的 Henrik Rexed 采访了一位来自金融服务机构的用户 J，深入讨论了他的团队如何在 GraphQL 环境中使用 OpenTelemetry
- 强类型 schema：API 结构通过 schema 定义，支持自省和验证
- 这种架构下，主网关聚合了所有 GraphQL 端点，导致单个查询可能触发大量后端调用
- 单一端点：所有查询通过一个端点，请求体中描述需要的数据结构
- J 的团队计划使用 Exemplars 来关联 traces 和 metrics，实现更深层次的可观测性

## 导读

本文由 [Rynn Mancuso](https://github.com/musingvirtual)（Honeycomb）和 [Reese Lee](https://github.com/reese-lee)（New Relic）联合贡献。（全文分 3 个小节展开。）

---

2023 年 1 月 26 日（周四），OpenTelemetry 终端用户工作组举办了 2023 年首次月度终端用户问答活动。该系列每月与一个在生产环境中使用 OpenTelemetry 的团队进行一次轻松的讨论，目标是深入了解他们的环境、成功经验和面临的挑战，并与社区分享，从而共同让 OpenTelemetry 变得更出色！

本月，Dynatrace 的 [Henrik Rexed](https://github.com/henrikrexed) 与在一家金融服务机构工作的 J，讨论了他们如何在 [GraphQL](https://graphql.org/) 中使用 OpenTelemetry。

## 概览

J 和他的团队踏上 OpenTelemetry 之旅主要有两个原因：

- J 所在公司使用几种不同的可观测性后端。他的团队换到了一个与其他有交互的团队不同的后端厂商。OpenTelemetry 让他们即使使用不同厂商也能继续获得端到端 Traces。
- 他的团队使用 GraphQL，需要更好地理解 GraphQL 调用背后到底发生了什么。

J 还分享了：

- 他团队的 OpenTelemetry 配置
- 他和团队如何帮助其他团队开始使用 OpenTelemetry
- 他推动 OpenTelemetry 成为其组织标准的努力
- 他和团队在 OpenTelemetry 之路上遇到的挑战，以及一些改进建议。

## 问答

### 为什么选择 OpenTelemetry？

J 所在公司的技术生态非常多样，从本地传统的老旧大型机，到 AWS 云和 Azure 云，运行着 Windows 和 Linux 服务器。他们还使用多种不同的语言，包括 [Node.js](https://nodejs.org/en/)、[.NET](https://dotnet.microsoft.com/en-us/)、[Java](https://www.java.com/en/)、C、C++ 和 [PL/I](https://en.wikipedia.org/wiki/PL/I)（大型机）。

整个组织中，不同团队选择了不同的可观测性平台来满足各自需求，形成了开源和专有可观测性工具并存的格局。

J 的团队最近从一个可观测性后端迁移到另一个。迁移后，他们开始在 trace 数据中看到缺口，因为与他们集成的其他团队仍在使用不同的可观测性后端。因此他们不再拥有 trace 的端到端视图。解决方案是使用一种标准的、与厂商无关的方式发出遥测数据：OpenTelemetry。

他的团队采用 OpenTelemetry 的另一个原因是 [GraphQL](https://graphql.org)，他们已经使用 GraphQL 四年了。GraphQL [是一种用于查询和操作 API 的开源语言](https://en.wikipedia.org/wiki/GraphQL)。在 GraphQL 中，一切都在数据体（body）中：请求、响应和错误，因此一切都返回 [HTTP 200 状态码](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/200)，给人一种连失败也成功的错觉。这意味着 J 和他的团队对背后发生的事情没有可见性。

> 💡 **译注**：GraphQL 把业务失败、部分字段报错都塞进 200 响应体，所以基于 HTTP 状态码、5xx 比例构建的传统监控在这里几乎全部失效——错误率永远是 0。要恢复可见性，只能在 resolver/field 这一层生成 span，并在响应体里判定错误；这也是为什么 OTel 的 GraphQL 插桩对一次查询会产出成千上万个 span：它把「一个 HTTP 请求」摊开成了整张字段树的执行图。

他们在 GraphQL 响应中传递大量数据，因为他们有一个主网关把所有不同的 GraphQL 端点整合成一个，所以看起来就像一个巨大的查询。OpenTelemetry 暴露了他们 GraphQL 系统中海量数据——trace 大到包含 **三到四千** 个 span！他们已围绕 Node.js GraphQL 系统完成插桩，并开始对 .NET GraphQL 系统插桩。

他们仍面临的一个黑盒是 AWS，他们正在寻求围绕 [Lambda](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html) 和 [ECS](https://aws.amazon.com/ecs/) 等组件添加分布式追踪。

### 应用如何部署到生产环境？

团队使用 GitLab，并用 GitLab pipeline 做 CI/CD，借助 [Ansible Tower](https://access.redhat.com/products/ansible-tower-red-hat) 管理部署。GitLab 自定义 pipeline 把 Kubernetes YAML 文件（不使用 [Helm](https://helm.sh)）部署到 [EKS 集群](https://docs.aws.amazon.com/eks/latest/userguide/clusters.html)。

团队目前处于规划早期阶段，计划使用亚马逊的 [cdk8s](https://aws.amazon.com/about-aws/whats-new/2021/10/cdk-kubernetes-cdk8s-available/) 部署到 Kubernetes，并用 Flagger 管理这些部署（包括[金丝雀部署](https://martinfowler.com/bliki/CanaryRelease.html)）。

### GraphQL 中的查询是如何构建的？

GraphQL 中有两种构建网关的系统。一种是使用 [Apollo Federation](https://www.apollographql.com/docs/federation/)，另一种是通过 [Schema Stitching](https://blog.logrocket.com/understanding-schema-stitching-graphql/)。Schema stitching 允许用户运行跨越多个 GraphQL API 的单一查询。J 的团队选择了 Schema Stitching，因为与越来越封闭的 Apollo 不同，它更开源、更灵活、更少专有绑定。

这允许用户查询或 [mutate](https://graphql.org/learn/queries/#mutations) 任意多的数据。GraphQL 的用途包括微服务开发，以及提取数据用于分析。

### 你们如何生成 traces？

为了对代码插桩，他们配置 [Node.js SDK](https://opentelemetry.io/docs/languages/js/getting-started/nodejs/) 并使用若干 [Node.js 自动插桩插件](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/17f4334056e1a97463e5dbf5f45f2e1195d47d7e/plugins/node?from_branch=main)。虽然团队目前仅使用[自动插桩](https://opentelemetry.io/docs/specs/otel/glossary/#automatic-instrumentation)来生成 traces 和 [span](https://opentelemetry.io/docs/concepts/observability-primer/#spans)，但他们偶尔也会向 span 添加更多数据（如 [attribute](https://opentelemetry.io/docs/concepts/signals/traces/#attributes)）。他们通过获取 [context](https://opentelemetry.io/docs/concepts/signals/traces/#context-propagation) 找到 span，并向其注入自定义 attribute。

目前团队没有创建自定义 span 的计划，事实上 J 正在劝阻团队创建自己的自定义 span。因为他们做了大量异步编程，开发者很难理解 context 在异步进程之间的行为。

traces 通过厂商 agent 发送到他们的可观测性后端，该 agent 安装在所有节点上。

### 除了 traces，你们还用其他信号吗？

团队实现了一个自定义的 Node.js 插件，用于获取关于 GraphQL 的某些 [metrics](https://opentelemetry.io/docs/concepts/signals/metrics/) 数据，例如已弃用字段的使用情况和整体查询使用情况，这些是他们无法从 traces 中获取的。这些 metrics 通过 [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector#-opentelemetry-collector) 的 [OTLP metrics receiver](https://github.com/open-telemetry/opentelemetry-collector/blob/b3125cea266d6453df1bd48a17686f752f7d07d9/receiver/otlpreceiver/README.md?from_branch=main) 发送到可观测性后端。

长期目标是把这个插件贡献回 OpenTelemetry 社区。不过目前该插件与他们自己的系统耦合，需要针对更通用的用例做修改。此外，该插件需要经过组织内部开源软件组的审核才能对外共享。

### 你们做日志吗？

团队使用 [Amazon Elasticache](https://en.wikipedia.org/wiki/Amazon_ElastiCache) 和 [ELK stack](https://www.techtarget.com/searchitoperations/definition/Elastic-Stack) 做日志。他们目前正在进行一项概念验证（POC），把 .NET 日志迁移到可观测性后端。最终目标是将 [metrics](https://opentelemetry.io/docs/concepts/signals/metrics/)、[logs](https://opentelemetry.io/docs/concepts/signals/logs/) 和 [traces](https://opentelemetry.io/docs/concepts/signals/traces/) 统一到一个平台。

他们目前已经能够使用 [Node.js Bunyan](https://nodejs.org/en/blog/module/service-logging-in-json-with-bunyan/) 在 ELK 中自动把 traces 链接到日志。他们希望借助 [OpenTelemetry 的 Exemplar](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#exemplars) 把 traces 和 metrics 关联起来。

### 组织如何把遥测数据发送到各种可观测性后端？

J 的团队组合使用专有后端 agent 和 OpenTelemetry Collector（用于 metrics）。他们是 J 所在公司中 OpenTelemetry 的主要使用者之一，他希望帮助更多团队完成切换。

### 谁有权访问插桩数据？

traces 用于诊断目的。如果生产环境出现问题，traces 帮助开发者定位问题可能在哪。

由于 GraphQL 主要返回 HTTP 200，会给人没有错误的印象，而实际上背后可能有错误。拥有 traces 让开发者能够看到响应体中是否真的有错误。例如，当访问数据库时如果出现连接挂起，GraphQL 会报告 HTTP 200，但 Trace 会显示有错误以及错误的位置。

SRE 团队也使用可观测性数据来提升系统可靠性和性能。

### 你如何评价整体的 OpenTelemetry 采用体验？

团队最初的采用超级快速和简单——80% 的追踪需求立刻得到满足。剩下的 20% 需要一些额外的概念验证工作，也相对快速完成了。总体来说是非常正面的体验。

J 的团队已经说服了其他几个团队使用 OpenTelemetry；不过也遇到了一些挑战。例如，J 希望确保这些团队摆脱专有软件（如 [Apollo Studio](https://studio.apollographql.com)），因为 OpenTelemetry 已能满足同样的需求。

### 有没有在全组织使用 OpenTelemetry 的计划？

团队最近已与内部的开源软件（OSS）和企业架构（EA）团队沟通，推动把 OpenTelemetry 定为企业标准。他们希望用自己生产就绪的 OpenTelemetry 系统的成功经验，来向全组织展示 OpenTelemetry 的价值。

### 你们在生产环境中是否看到了在 GraphQL 中使用 OpenTelemetry 的好处？

使用 [GraphQL OpenTelemetry 插件（Node.js 版）](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/0b33a118f289c0435a241c84c3c3923312fc2b98/packages/instrumentation-graphql?from_branch=main)使得定位一个在生产环境中表现异常的 GraphQL resolver 问题变得非常容易。

### 插桩库产生的输出对你来说有意义吗，还是需要做一些调整？

在 Node.js 方面，团队使用了 [HTTP](https://www.npmjs.com/package/@opentelemetry/instrumentation-http)、[Express](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/0b33a118f289c0435a241c84c3c3923312fc2b98/packages/instrumentation-express?from_branch=main)、[GraphQL](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/0b33a118f289c0435a241c84c3c3923312fc2b98/packages/instrumentation-graphql?from_branch=main) 的自动插桩，以及某些系统上的 [AWS SDK](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/0b33a118f289c0435a241c84c3c3923312fc2b98/packages/instrumentation-aws-sdk?from_branch=main)。

最有用的插桩是 GraphQL 和 AWS SDK。虽然 GraphQL 自动插桩非常有用，但仍有一些改进空间，比如添加忽略某些字段的能力。J 已提交了一个 [pull request 来解决此问题](https://github.com/open-telemetry/opentelemetry-js-contrib/pull/1134)。

团队没有看到 HTTP 和 Express 自动插桩带来太多价值。他们发现 HTTP 插桩有些过于嘈杂。Express 的使用非常少，因此该插桩没有带来实际价值。此外，团队计划在不久的将来从 Express 迁移到 [GraphQL Yoga](https://github.com/dotansimha/graphql-yoga)。他们预计迁移到 GraphQL Yoga 后会有一些插桩缺口，因此计划为它编写一个 OpenTelemetry 插件，并打算贡献回 OpenTelemetry 社区。

### 你们计划对大型机代码插桩吗？

J 的团队使用的可观测性后端为大型机提供了原生插桩。J 和他的团队非常希望能用 OpenTelemetry 对大型机代码插桩。遗憾的是，目前没有适用于 PL/I（以及其他大型机语言如 [FORTRAN](https://en.wikipedia.org/wiki/Fortran) 和 [COBOL](https://en.wikipedia.org/wiki/COBOL)）的 OpenTelemetry SDK。团队非常希望大型机上能使用 OpenTelemetry，但不确定是否有足够的意愿来推动这样一项工作。

**注意：** 如果有人有兴趣或最终创建了大型机上的 OpenTelemetry 实现，请联系我们！

## 挑战与展望

在与 J 的交流中，他还分享了一些有待改进的方面和建议。

### JavaScript 维护

OpenTelemetry 的语言维护者数量不多，因此他们不一定有足够的精力处理所有事情。他们目前专注于跟上规范变化以更新 SDK 和 API。这意味着他们经常没有时间（有时也缺乏专业知识）来管理 contrib 仓库（如 GraphQL）。这是一个已知问题，目前没有解决方案。OpenTelemetry 社区欢迎任何改进建议！

此外还有一项重大聚焦于[稳定语义约定](https://docs.google.com/document/d/1ghvajKaipiNZso3fDtyNxU7x1zx0_Eyd02OGpMGEpLE/edit#)的工作，作为该工作的一部分，维护者计划审查现有插桩库，确保它们都与最新约定保持同步。某些语言（如 Java）维护得很好，但其他语言（如 Node.js）则不然。

JavaScript 环境堪称为"开发界的西部荒野"，因为：

- 多个层面：Web 端 vs 服务端
- 多种语言：JavaScript、TypeScript、Elm
- 两个相似但不同的服务端运行时：Node.js 和 [Deno](https://deno.land)

J 的一个建议是把 OTel JavaScript 视为一个层级结构，从一个核心 JavaScript 团队开始，分为两个子组：前端 Web 组和后端组。前端和后端再进一步拆分。例如，后端可以有一个独立的 Deno 和 Node.js 组。

另一个建议是设立一个独立于核心 SDK 和 API 维护者组的 contrib 维护者组。

### JavaScript 贡献

为 OpenTelemetry JavaScript 做贡献有时进展缓慢，尤其是插件方面。插件的维护在很大程度上依赖插件的原作者；但在许多情况下原作者已经离开，或者维护者不常查看 GitHub，导致一些 pull request（PR）的进展非常缓慢。缓解这一问题的一种方式是让更多贡献者参与进来，这可能有助于引入更多贡献者。

### 文档

J 和他的团队在文档方面也遇到了一些挑战，注意到在线文档中有一些缺口：

- 在 JavaScript 的 metrics 下，完全没有提到 Observable Gauge。J 不得不深入代码才能找到它。
- 有一些简短的、非常高层级的 metric API 示例。这些示例目前没有说明需要引入哪些库，也没有讨论如何导出数据。
- 在 .NET 中，由于大量的 async/await 以及线程间跳转，很难在工作中保持 trace 延续。.NET 文档在上下文传播方面，针对这种特定场景缺乏一些细节。

## 总结

OpenTelemetry 的核心在于社区，没有贡献者、维护者和用户，我们走不到今天。聆听 OpenTelemetry 在现实中如何被实现只是图景的一部分。我们重视用户反馈，鼓励所有用户与我们分享你的体验，以便我们持续改进 OpenTelemetry。

如果你有关于在组织内使用 OpenTelemetry 的故事想分享，我们很乐意倾听！分享途径：

- 在 [CNCF 社区 Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的[终端用户讨论组电话](https://opentelemetry.io/community/end-user/discussion-group/)
- [加入我们的 OTel in Practice 环节](https://opentelemetry.io/community/end-user/otel-in-practice/)
- [报名参加我们每月的访谈/反馈活动](https://opentelemetry.io/community/end-user/interviews-feedback/)
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post)上分享你的故事

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [Twitter](https://twitter.com/opentelemetry) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！
