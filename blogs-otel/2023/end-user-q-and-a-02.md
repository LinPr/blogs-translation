# 终端用户问答系列：在 Uplight 使用 OTel

> 原文标题：End-User Q&A Series: Using OTel at Uplight
> 原文链接：https://opentelemetry.io/blog/2023/end-user-q-and-a-02/
> 发布日期：2023-03-23

---

## 核心要点

- Uplight 通过并购形成，使命是通过帮助公用事业公司优化电网运营来拯救地球，降低资源消耗和碳排放
- 80% 的追踪需求立即满足
- 从结构化日志入门，降低开发者学习曲线
- 实现供应商中立，避免锁定
- 开发者体验良好，采用顺畅

## 导读

本文由 [Rynn Mancuso](https://github.com/musingvirtual)（Honeycomb）和 [Reese Lee](https://github.com/reese-lee)（New Relic）联合贡献。（全文分 4 个小节展开。）

---

2023 年 3 月 2 日（周四），OpenTelemetry（OTel）终端用户工作组举办了 2023 年第二次[终端用户问答活动](https://opentelemetry.io/community/end-user/interviews-feedback/)。该系列每月与一个在生产环境中使用 OpenTelemetry 的团队进行一次轻松的讨论，目标是深入了解他们的环境、成功经验和面临的挑战，并与社区分享，从而共同让 OpenTelemetry 变得更出色！

本月，我与 [Doug Ramirez](https://www.linkedin.com/in/dougramirez/) 进行了交流，他是 [Uplight](https://uplight.com) 的首席架构师。

## 概览

Doug 热爱可观测性，进而也热爱 OpenTelemetry，因为从中获得的反馈让他为自己写的代码感到兴奋。

在本次活动中，Doug 分享了：

- 他所在组织的 OpenTelemetry 之旅
- 他如何在 Uplight 内部推广 OpenTelemetry
- Uplight 在 OpenTelemetry 之路上遇到的挑战，以及一些改进建议。

## 问答

### 谈谈你的角色？

Uplight 由若干通过并购整合到一起、如今统一在 Uplight 品牌下的公司组成。其使命是拯救地球——帮助公用事业公司运营电网、减少资源消耗并抵消 CO2 排放。该组织拥有一个中央数据平台，为公用事业公司集中管理大型数据集。随着业务增长，Uplight 数据平台已成为最终向客户交付价值的应用所依赖的极为关键的组件。

Doug 作为平台首席架构师，其职责是帮助设计和架构平台，使其既满足业务需求，又能让开发者轻松利用该平台。为达成这一目标，他把可观测性作为一项架构特性加以优化——过去一年中，他花了大量时间谈论和思考可观测性，并把它融入到一切之中。

### 你认为可观测性能帮你解决什么问题？

由于 Uplight 是多家公司整合而成，这意味着存在不同的技术栈、不同的设计模式，以及解决同一问题的不同方式。

尽管有这些不同的系统和不同的技术栈，Doug 认为能够把它们作为一个整体来观察是至关重要的。他希望为公司各地开发者创造一致的代码观测体验，无论他们使用什么技术栈——也就是一条通往可观测性的共同路径。这是通过把 OpenTelemetry 作为标准和工具来实现的。

### 你的架构是怎样的？

Uplight 使用"一切"技术，包括大量 Ruby、Java、Python，还有一些 .NET，因此很难概括其技术栈。有大量遗留代码，有很多单体应用。新开发工作用 Python 编写，他们使用 [FastAPI](https://fastapi.tiangolo.com) 做微服务。

面对这么多不同的语言和框架，问题是如何在这些不同平台中引入或植入可观测性和 OTel。

> 💡 **译注**：OpenTelemetry 把 traces、metrics、logs 统称为「信号（signal）」，它们共用同一套 SDK、Resource 与上下文传播机制，所以接入任何一个信号都得先把 SDK 引入进程。Uplight 从结构化日志切入，是因为日志是开发者现成的心智模型——用最低的认知成本把 SDK 和采集管道先铺到位，之后补 metrics/traces 只是加插桩，不用再动一次架构。

最终目标是让大家理解 OpenTelemetry 以及围绕可观测性的长期愿景。大多数开发者对日志已经很熟悉和习惯——他们只想写一条日志看看发生了什么。因此，Doug 先让开发者把 [OpenTelemetry（结构化）日志](https://opentelemetry.io/docs/specs/otel/logs/) 加到各个平台的所有服务中。为了使用 OTel 日志，开发者必须把 [OpenTelemetry 语言专属 SDK](https://opentelemetry.io/docs/languages/sdk-configuration/) 引入代码。一旦跨过这道坎、把 SDK 引入代码，开发者就更容易在代码中添加[其他信号](https://opentelemetry.io/docs/concepts/signals/)（如 [metrics](https://opentelemetry.io/docs/concepts/signals/metrics/) 和 [traces](https://opentelemetry.io/docs/concepts/signals/traces/)），因为 OTel 的脚手架已经搭好了！

Doug 和他的团队意识到，结构化日志的问题其实早已被 OpenTelemetry 解决。贡献者和维护者对日志和结构化标准进行了深入思考，重新发明轮子毫无意义。日志规范已经存在，因此 Uplight 选择借助 OTel 的力量，让开发者更快更轻松地走上可观测性之路。同样地，采用 OpenTelemetry 日志之后，采用 [traces](https://opentelemetry.io/docs/concepts/signals/traces/) 和 [metrics](https://opentelemetry.io/docs/concepts/signals/metrics/) 就成了顺理成章的下一步。

### 你的构建和部署流程是怎样的？

构建使用 [CircleCI](https://circleci.com) 和 [Jenkins](https://www.jenkins.io)。一切都在容器中运行，他们使用所有云服务商。他们正在推进部署工具和流程的标准化。

### OTel 日志还比较新，为什么要用这么新的东西？

作为 [较新的 OpenTelemetry 信号](https://opentelemetry.io/docs/specs/otel/logs/)，围绕日志成熟度有很多担忧。也有人担心 OTel 本身是否会消失，或日志是否会被从规范中移除。但当 Uplight 的人开始探索和使用日志关联（log correlation）——即把日志链接到 traces——之后，所有这些顾虑都烟消云散了。

### OTel 之路上有哪些挑战？

Uplight 内部面临的最大挑战之一是防范厂商锁定，同时仍然能够发出有意义的遥测数据以实现可观测性。Uplight 的一些人觉得他们的 APM 厂商提供的 SDK 就够用了；但这意味着厂商锁定。

提供良好的开发者体验是关键。让开发者看到他们可以轻松插桩代码、使用一个已成为事实标准的框架，并且这个框架是可移植的，不会让他们被锁定在某个厂商，这一点很重要。

当开发者亲身体验到 OpenTelemetry 的效果后，他们的想法开始转变：

- 看到结构化日志、能够关联 traces 和日志、并发出 metrics。
- 体验到[上下文传播](https://opentelemetry.io/docs/languages/js/propagation/)的好处——即 spans 和 traces 在不同操作之间交互，从而提供一次服务调用的端到端视图。

### 你如何在组织内推广 OpenTelemetry？

关于 OpenTelemetry 是否足够成熟到值得采用，内部有很多争论。因此 Doug 花了大量时间向人们介绍 OpenTelemetry，说明它并不是 bleeding edge（它已经存在一段时间了），而且得到了主要可观测性厂商的支持。事实上，这些厂商都在自己的博客上讨论它。这些努力帮助获得了 Uplight 领导层和工程师们的认同。

Doug 在 Uplight 的主要架构目标是可观测性、可部署性和安全性。可观测性叙事的一部分包括介绍 OpenTelemetry 并展示它是如何运作的。为此，Doug 制作了若干简短的内部 [Loom](https://loom.com) 视频，灵感来自[微软的 Channel 9](<https://en.wikipedia.org/wiki/Channel_9_(Microsoft)>)。这些 Loom 视频在组织内非常高效地快速传播了关于 OpenTelemetry 的信息（包括理论和代码片段），反响极好。视频主题涵盖结构化日志、metrics、traces，以及把分布式追踪与 webhook 平台集成。

内部黑客松也被证明是推广 OpenTelemetry、让大家上手使用的非常有效的手段。

### 开发者对把 OTel SDK 集成到应用代码中的体验如何？

Doug 在 OpenTelemetry 上的目标之一，是为实现语言 SDK 创造愉悦的开发者体验。关于共享库是否能降低实现 OTel SDK 的门槛，内部曾有大量争论。最终决定让团队自行选择路径：一些团队实现 Uplight 共享库，另一些使用 Doug 创建的参考架构中的代码片段，还有一些直接使用 SDK。

Doug 的主要心得是：让大家立即开始使用 OpenTelemetry，熟悉它，不必纠结于是否要创建共享库。

### 手动插桩还是自动插桩？

Uplight 的人混合使用了手动和自动插桩。Doug 的主要建议是：做让插桩跑起来所需的最少工作，做让 traces 和日志发出并关联所需的最少工作，然后按需精炼。

SDK 已提供你所需的一切。在此之上你决定优化多少取决于你自己。Doug 的建议是：做让起步所需的最少工作。

### 你们如何部署 OTel Collector？

Uplight 目前有几种不同的 Collector 配置：

- 作为 [sidecar](https://github.com/open-telemetry/opentelemetry-operator#deployment-modes) 独立运行的 Collector
- 对于较大的 Kubernetes 集群，每个[集群中运行的 Collector](https://opentelemetry.io/docs/collector/installation/#kubernetes)
- 开发者用 [Docker 在本地](https://opentelemetry.io/docs/collector/installation/#docker)运行的 Collector

Doug 的最终目标是让任何环境中的任何部署都能轻松地把遥测数据发送到 [OTel Collector 网关](https://opentelemetry.io/docs/collector/deploy/gateway/)。

Uplight 的 Collector 通常由基础设施团队运行和维护，除非个别团队决定接管自己的 Collector。那些接管自己 Collector 的团队到目前为止体验是正面的。Uplight 以后可能会重新考虑是否应该让开发团队拥有自己的 Collector，但目前，给开发者一条快速搭建 Collector 的路径对进一步推广 OpenTelemetry 更重要。

## 反馈

### 社区参与

Doug 到目前为止在 OpenTelemetry 上的体验非常正面。他很高兴看到 OTel 社区在 [CNCF 社区 Slack](https://communityinviter.com/apps/cloud-native/cncf) 上非常活跃，并建议 OpenTelemetry 新手直接加入一些 OTel 频道（如 [#otel-collector](https://cloud-native.slack.com/archives/C01N6P7KR6W)、[#otel-logs](https://cloud-native.slack.com/archives/C01N5UCHTEH)、[#otel-python](https://cloud-native.slack.com/archives/C01PD4HUVBL)），看看大家在讨论什么。各频道中的讨论帮助他做出了在 Uplight 的决策。

### 贡献

Doug 对 Python SDK 做过一些贡献；不过理解贡献的流程花了一些时间。他起初不确定如何参与、在 Slack 上找谁沟通，以及如何推动别人 review 自己的 PR。任何能让贡献变得超级简单和直观的改进都会非常有帮助。

### 沟通

Doug 发现在某些类型的讨论中很难确定该去哪里。是 GitHub issues 还是 Slack？如果你是一个想做贡献的新人该去哪里？如果你是 OTel 新手且遇到问题该去哪里？如何确保讨论不被重复？

### 简单的参考实现

Doug 希望看到非常简单的参考实现，帮助从零开始使用 OTel 的人。例如，他们运行一个简单的 "Hello World" 程序向 Collector 发数据，却什么都没显示出来，需要一些指导。我们如何帮助那些对 Docker 不太熟悉、对 OpenTelemetry 也不太熟悉的人？能否提供一些非常简单的参考实现，在入门阶段手把手引导？例如，对于一个 Ruby 开发者，克隆 X 仓库，运行 `docker compose up`[^1]，一切就应该跑起来了。这样他们就能专注于学习 OpenTelemetry，而不是在 Docker 网络和其他干扰事情上折腾。

我与 Doug 分享了我们有 [OTel Demo 应用](https://github.com/open-telemetry/opentelemetry-demo#-opentelemetry-demo)（以及 Slack 上的 [#otel-community-demo](https://cloud-native.slack.com/archives/C03B4CWV4DA) 频道），它提供了一个开箱即用的 OTel 示例。我还分享了 [#otel-config-file](https://cloud-native.slack.com/archives/C0476L7UJT1) Slack 频道，旨在简化 OTel 的引导配置。

Doug 希望看到一个更有针对性的、语言专属的开箱即用示例。例如，一个包含两个互相通信的 Python 服务的 FastAPI 示例，用于演示上下文传播，数据经过 Collector 最终把 traces 发到 Jaeger。

## 后续

如果你希望完整查看我与 Doug 的对话，这里有[视频](https://www.youtube.com/watch?v=ptYWBF-R1Fc)。

如果有人想继续与 Doug 交流，请在 [#otel-user-research](https://cloud-native.slack.com/archives/C01RT3MSWGZ) Slack 频道联系他！

此外，请关注本月晚些时候的 OTel in Practice 系列活动，时间定于 3 月 27 日 09:00 PT/11:00 ET，[链接](https://surl.li/fqdox)，届时将有更多 Doug 的 OTel 探索内容。

## 总结

OpenTelemetry 的核心在于社区，没有贡献者、维护者和用户，我们走不到今天。聆听 OpenTelemetry 在现实中如何被实现只是图景的一部分。我们重视用户反馈，鼓励所有用户与我们分享你的体验，以便我们持续改进 OpenTelemetry。

如果你有关于在组织内使用 OpenTelemetry 的故事想分享，我们很乐意倾听！分享途径：

- 在 [CNCF 社区 Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的[终端用户讨论组电话](https://opentelemetry.io/community/end-user/discussion-group/)
- 加入我们的 [OTel in Practice 环节](https://opentelemetry.io/community/end-user/otel-in-practice/)
- 报名参加我们每月的[访谈/反馈活动](https://opentelemetry.io/community/end-user/interviews-feedback/)
- 加入 [LinkedIn 上的 OpenTelemetry 群组](https://www.linkedin.com/groups/14081251)
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post)上分享你的故事

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [Twitter](https://twitter.com/opentelemetry) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

[^1]: `docker-compose` 已被弃用。详情请参阅 [迁移到 Compose V2](https://docs.docker.com/compose/)。
