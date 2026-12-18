# 终端用户问答系列：在 Lightstep 迁移到 OTel

> 原文标题：End-User Q&A Series: Migrating to OTel at Lightstep
> 原文链接：https://opentelemetry.io/blog/2023/end-user-q-and-a-04/
> 发布日期：2023-07

---

## 核心要点

- Deployment — 示例 ingress/00-install.yaml
- DaemonSet — 示例 daemonset-features/01-install.yaml
- StatefulSet — 示例 smoke-statefulset/00-install.yaml
- Sidecar — 示例 instrumentation-python/00-install-collector.yaml
- Jacob 将在 8 月 17 日 13:00 ET/10:00 PT 的 OTel in Practice 上与终端用户工作组再次交流。请务必标记你的日历！

## 导读

感谢 [Adriana Villela](https://github.com/avillela)（Lightstep from ServiceNow）的贡献。（全文分 4 个小节展开。）

---

2023 年 OpenTelemetry（OTel）终端用户工作组的第四次[终端用户问答 session](https://opentelemetry.io/community/end-user/interviews-feedback/)中，我们与 [Jacob Aronoff](https://www.linkedin.com/in/jaronoff97) 进行了交谈，他是 [Lightstep from ServiceNow](https://lightstep.com/) 的 Staff Software Engineer，同时也是 OpenTelemetry Operator 维护者。如果你想了解一家厂商如何在内部使用 OTel，请继续阅读！

这一系列访谈是与在生产环境中使用 OpenTelemetry 的团队的月度轻松讨论。目标是与社区分享我们学到的他们的做法、成功经验和面临的挑战，以便我们共同改进 OpenTelemetry。

## 概览

在本次 session 中，Jacob 分享了：

- 他如何从 OpenTracing 和 OpenCensus 迁移到 OpenTelemetry
- [`TargetAllocator`](https://github.com/open-telemetry/opentelemetry-operator/blob/ac5bae83adb06d320b49239cec50469c0db784df/cmd/otel-allocator/README.md?from_branch=main) 是什么，以及他目前如何使用它
- 为什么你可能不想以 sidecar 方式部署 Collector

## 访谈

### 背景

Jacob 在 Lightstep from ServiceNow 的遥测管道团队（Telemetry Pipeline Team）工作了近两年。第一年他专注于 OTel 迁移，包括内部迁移以及为客户简化迁移。

他加入团队时说："我们当时的 tracing 还在用 OpenTracing，metrics 则是 OpenCensus 和一些手写的 Statsd 的混合体。"这意味着他们必须在每个 Kubernetes pod 上运行一个代理（proxy 作为 sidecar 部署在每个 pod 上，意味着你必须运行另一个应用来读取 [Statsd](https://github.com/statsd/statsd) 并转发 metrics）。

大约那时 OpenTelemetry metrics 发布候选刚刚公布，他将其视为一个机会："我们有一个内部 OTel 团队一直在大量工作，希望获得即时反馈来改进它，所以我启动了迁移工作。"

### OpenCensus metrics 迁移

由于之前做过类似迁移，他最初计划尽可能安全地进行。他们本可以一次性完成，因为代码在 monorepo 中，但那样会有推送 bug 的风险。

Jacob 说："这是用于告警的应用数据，我们用它来了解工作负载在所有环境中的运行状况，所以不能让它停机，否则将是灾难性的。对用户也是一样，他们想知道如果迁移到 OTel 是否会失去告警能力。你需要一个安全且简便的迁移。"

他的团队在 Kubernetes 中做了基于 feature flag 的配置。他说："它会禁用 sidecar 并启用一些代码，然后将 metrics 的 OTel 替换并转发到目标位置。这就是当时的路径。"

然而在此过程中，他在用于监控公共环境的环境中测试时注意到了一些"相当大的性能问题"。他与 OTel 团队合作缓解了这些顾虑，发现最大的阻碍之一是他们在 metrics 上大量使用了属性。

"逐一查明哪些 metrics 在使用它们并删除它们非常繁琐。我有一个理论，认为一个代码路径是问题所在——我们在那里做从内部 tagging 实现到 OTel tags 的转换，这伴随着大量其他逻辑且开销很大，而且几乎每次调用都会执行，"他说。"不如趁机开始从 OpenCensus 到 OTel 的另一次迁移。"

他将此视为另一个机会："在我们等待 OTel metrics 团队推出更高性能的代码和实现的同时，我们也可以验证一个理论：如果我们完全迁移到 OTel，会看到更多性能收益。"因此，他们暂停了 metrics 工作，开始迁移 tracing。

### OpenTracing 迁移

对于 tracing，Jacob 决定尝试"全有或全无"的方式。从 OpenTracing 到 OTel 的路径较为明确，有一些文档和示例可供参考。此外，"它们是向后兼容的，你可以同时使用两者，"他说，"只要正确设置了 propagator。"

> 💡 **译注**：Propagator（传播器）是 OTel 中负责在服务间传递上下文信息的组件，通过在请求头中注入/提取 trace context 和 baggage，使分布式 trace 能够跨服务串联起来。

正确设置 propagator 后，他们确保所有插件（现已开源）正常工作。他们从 staging 环境回退了几次，但除了他遗漏的一个 bug 外没有遇到重大问题。

"我必须实现一个自定义 sampler，用 OTel 比 OpenTracing 简单十倍，"他说。"我能够删掉一千行代码和一些危险的 hack，所以这真的是一件好事。"

> 💡 **译注**：Sampler（采样器）决定一个 trace 是否被采样记录。OTel 提供了灵活的 Sampler API，支持自定义采样策略。

### 如何开始迁移

"我从团队拥有的流量很小的服务开始，但流量又不能太低，要保持持续，"Jacob 说。"选择这种服务的原因是，如果流量太低，比如每 10 分钟一个请求，你就需要担心采样率，[而且]你可能没有太多数据可以对比——这才是关键：你需要有数据可以对比。"

他早期为 metrics 迁移写了一个脚本，查询所有 metrics 上的不同 build tag。如果新 build tag 的标准差比之前的版本大 1，可能意味着插桩库有问题。

"我还需要检查的另一件事是所有属性在迁移前后是否仍然存在，这也很重要，"Jacob 指出。有时并非如此，比如 Statsd 自动添加了他们不关心的东西，这些可以安全忽略。

对于 tracing，Jacob 说："我选择了一个既有内部 trace（停留在单个服务内）又有跨多个服务、使用不同类型插桩的 trace 的服务，从 Envoy 到 OTel 到 OpenTracing。"

他解释道："你想看到的是迁移前后的 trace 具有相同的结构。所以我写了另一个脚本检查这些结构是否相对一致并且属性也相同……这就是 tracing 迁移的关键——重要的是所有属性保持不变。"

### 数据丢失时

"'为什么丢失'的故事才是真正复杂的，"Jacob 说。有时，简单到只是"忘记在某处添加某些东西"，但有时可能是上游库没有为 OTel 发出你预期的内容。

他讲述了一个迁移 gRPC util 包（现已在 Go contrib 中）时发现传播问题的故事。

"我试图理解哪里出了问题。当我看代码时——这告诉你我做这个迁移有多早——本应有 propagator 的地方只有一个 'TODO'，"他分享道。"它直接导致我们 staging 中整个服务的 trace 停止了。"

他花了一些时间修复它，但他们反过来又在等待其他东西，如此循环——Jacob 说有"无穷无尽的这类循环"。一旦解决了问题，他就将其上游化，使社区可以使用。

"很多 metrics 方面的工作为 OTel metrics 带来了巨大的性能提升，"他说。"比如 OTel Go metrics。它也给 Statsd 的人们带来了一些关于 API 在各种功能上应该有多描述性的启发。所以像 Views 和 Views 的使用是我们早期在迁移中大量使用的东西。"

### Metrics Views

"Metrics View 是在 OTel 的 Meter Provider 内运行的东西，"Jacob 解释道。有很多配置选项，比如丢弃属性，这是最常见的用例之一。"例如，你是一个集中的 SRE，不希望任何人用 user ID 属性来插桩代码，因为那是高基数（high cardinality）的东西，会使你的 metrics 成本爆炸。你可以创建一个 View 加入到插桩中，告诉它不记录、拒绝它。"

> 💡 **译注**：基数（Cardinality）指数据中不同值的数量。高基数属性（如 user ID）会导致 metrics 时间序列数量爆炸，极大增加存储和查询成本。Views 是 OTel Metrics SDK 中用于控制指标如何被聚合、过滤或转换的配置机制。

还有更高级的用例，例如动态更改 metrics 的时间性（temporality）或聚合（aggregation）方式。时间性指 metric 是否包含之前的测量值（累积型 cumulative 和增量型 delta），聚合指你如何发送 metrics。

"它对我们的 histograms 最有用，"Jacob 说。"当你记录 histogram 时，有几种不同的类型——DataDog 和 Statsd 的 histogram 不是真正的 histogram，因为它们记录的是聚合样本。它们给你一个 min、max、count、average 和 P95 之类的。问题在于，在分布式计算中，如果你有多个应用报告 P95，你无法从这些聚合观察中获得真正的 P95。"

"原因在于，如果你有五个 P95 观察值，没有一个聚合操作能从中给出整体 P95。你需要原始数据的某些信息来重新计算。你可以得到 P95 的平均值，但那不是一个好的指标，不能告诉你太多。它不太准确。如果你要根据某个指标告警并在半夜叫醒某人，你应该基于准确的测量值来告警。"

最初，他们确实有一些人依赖 min、max、sum、count 工具，所以他们使用 Metrics SDK 中的 View 配置自定义聚合或 histogram，以输出分布（distribution），或在 OpenTelemetry 中称为指数直方图（exponential histogram）。"我们做了双发；这行得通，因为它们是不同的 metric 名称，所以没有重叠。"

完成迁移后，他们能够回到任何使用 min、max、sum、count 的 dashboard 或告警，将其改为分布。"因为我们有过去几周、几个月在公共环境中运行 OTel metrics 的足够数据，这成为可能，"Jacob 说。"那是关键功能之一，因为有了它，迁移容易了十倍，而且我们可以从应用端完成，不需要引入任何其他组件，这真的很棒。"

### 日志和 span 事件

当 Jacob 开始 OTel 迁移时，日志还太早。"我们会改变的是收集日志的方式；我们之前用 Google 的 log agent，基本上在 GKE 集群的每个节点上运行 [fluentbit](https://fluentbit.io)，然后发送到 GCP，我们在那里 tail，"他说。他注意到可能有一些他目前不知道的近期变更。

"很长时间以来，我们在内部大量使用 span events 和 logs，"他说。"我是它们的忠实粉丝。"他不太喜欢日志，认为它们"笨重且昂贵"。他建议用户尽可能选择 tracing 和 trace logs，尽管他确实喜欢日志用于本地开发，而 tracing 用于分布式开发。

> 💡 **译注**：Span event 是 trace span 中的一种结构化日志事件，记录 span 执行期间发生的离散事件。与独立日志不同，span event 嵌入在 trace 上下文中，天然关联了其所属的请求链路。

### Kubernetes 中的遥测收集

Kubernetes 现在能够原生发出 OTel traces，Jacob 有兴趣看看从这些 traces 获得的数据是否足以使用 [spanmetrics processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/b01fd364d01962e666dc347eb13421053ea93bac/processor/spanmetricsprocessor?from_branch=main) 生成更好的 Kubernetes metrics。

> **注意：** spanmetrics processor 已弃用，应改用 [spanmetrics connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/b01fd364d01962e666dc347eb13421053ea93bac/processor/spanmetricsprocessor?from_branch=main)。

"我非常关注基础设施 metrics，比如 Kubernetes 基础设施 metrics，我发现它们当前形式非常痛苦，"他说。目前他使用 Prometheus API 来收集它们，这是可观测性社区中普遍的方式，因为 Kubernetes 已经原生发出这些指标。

"这就是我们现在做的，我使用一个我参与开发的 OTel 组件——Target Allocator 来分配那些 target，这是获取所有这些数据的高效方式，"Jacob 说。

"我们还使用在集群中运行的 [daemonset](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) 来获取这些数据，所以效果很好。令人沮丧的是 Prometheus 本身。Prometheus scrape 值可能是一个超级常见的问题，当你还要担心 metrics 基数时，它会爆炸，这变得非常烦人。"

### Target Allocator

"Target Allocator 是 [OTel Kubernetes Operator](https://github.com/open-telemetry/opentelemetry-operator) 的一个组件，它做 Prometheus 做不到的事情：在 scraper 池中动态分片 target，"Jacob 分享道。使用 Target Allocator 不需要运行 Prometheus 实例；但需要 Prometheus CRD 存在，Target Allocator 才能拾取它们。

来自[文档](https://github.com/open-telemetry/opentelemetry-operator/tree/de81a64ae8d7d2f4f48945049d8ef9ad3509f89e/cmd/otel-allocator?from_branch=main#prometheuscr-specifics)：

> Prometheus CRD 也必须存在，Allocator 才能拾取它们。获取它们的最佳位置是 prometheus-operator 的 [Releases](https://github.com/prometheus-operator/prometheus-operator/releases)。只需部署 Allocator 监视的 CR 对应的 CRD。可以从 bundle.yaml 文件中挑选。

他进一步解释，虽然 Prometheus 有一些用于[分片](https://www.techtarget.com/searchoracle/definition/sharding)的实验性功能，但查询仍然存在问题，因为 Prometheus 不仅是一个 scraper 也是一个数据库。你必须在这些 Prometheus 实例之间做某种协调，这可能很昂贵，或者使用 Prometheus 扩展方案如 [Thanos](https://github.com/thanos-io/thanos#) 或 [Cortex](https://cortexmetrics.io)——然而这涉及运行更多需要监控的组件。

"在 OTel 中，我们挂接这个 [Prometheus receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/c9585747e97d1ba5a0aae3bee72eaf76438951f4/receiver/prometheusreceiver/README.md?from_branch=main) 来获取所有这些数据，但因为我们想比 Prometheus 更高效——因为我们不需要存储数据——我们有了这个叫 Target Allocator 的组件，它去做 Prometheus 的服务发现，"Jacob 说。"它说给我所有需要 scrape 的 target。然后 Target Allocator 说：根据这些 target，将它们均匀分配给正在运行的 collector 集合。"

这就是该组件的主要功能，它也有助于 job 发现。如果你使用 Prometheus service monitor——这是 [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator) 的一部分，是在集群中运行 Prometheus 的流行方式——"Target Allocator 也可以拉取这些 service monitor 和 pod monitor 并更新 monitor 和 scrape 配置来完成这些。"

Jacob 的团队不运行任何 Prometheus 实例——他们只是运行 collector 中的 Prometheus receiver 并将数据发送到 Lightstep。"这很好，"他说。

他的团队过去运行 Prometheus sidecar，作为 Prometheus 安装的一部分运行。它会坐在与 Prometheus 实例相同的 pod 上，读取 Prometheus 用于持久化和批处理的 write-ahead log。然而，如果你的 Prometheus 实例嘈杂，它可能效率低下。"它会变得非常嘈杂，不是最好的，"Jacob 说。"Collector 是运行这个的最好方式。"

### Collector 设置

Jacob 的团队在 Lightstep 运行很多不同类型的 Collector。"我们运行 metrics 相关的、tracing 相关的、内部的、外部的——随时都有很多不同的 collector 在运行，"他分享道。

"一切都在不断变化。"他们经常调整来运行实验，因为为客户和终端用户创建功能的最佳方式是先确保内部可行。

"我们在一条路径上运行，两个环境中可能有两个 collector 运行不同的镜像和不同的版本。这变得非常 meta，谈论起来也非常令人困惑，"他说。"而且，如果你在一个环境中将 Collector A 的数据发送给 Collector B，Collector B 也会发出关于自身的遥测数据，然后又被 Collector C 收集，所以就这样链式下去。"

简而言之，你需要确保 collector 确实在工作。"这就是我们调试这些东西时的问题。当出现问题时，你必须思考问题到底出在哪里——是在数据收集方式、数据发出方式，还是数据生成的源头？一系列可能的问题。"

### OTel 上的 Kubernetes 模式

OTel Operator 在 Kubernetes 中支持四种 [Collector 部署模式](https://github.com/open-telemetry/opentelemetry-operator/blob/f6b0d947a4c48444a0483b3b0dcaf1e60c4458d6/docs/api/opentelemetrycollectors.md?from_branch=main)：

- [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — 示例 [ingress/00-install.yaml](https://github.com/open-telemetry/opentelemetry-operator/blob/107d2c31a61f1cea3a1d6b21241c5fee7ff79f41/tests/e2e/ingress/00-install.yaml?from_branch=main)
- [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) — 示例 [daemonset-features/01-install.yaml](https://github.com/open-telemetry/opentelemetry-operator/blob/f6b0d947a4c48444a0483b3b0dcaf1e60c4458d6/tests/e2e/daemonset-features/01-install.yaml?from_branch=main)
- [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) — 示例 [smoke-statefulset/00-install.yaml](https://github.com/open-telemetry/opentelemetry-operator/blob/6d2f18b0ac0303aff2b904c2de76296cea60fbf9/tests/e2e/smoke-statefulset/00-install.yaml?from_branch=main)
- [Sidecar](https://www.techtarget.com/searchapparchitecture/tip/The-reasons-to-use-or-not-use-sidecars-in-Kubernetes) — 示例 [instrumentation-python/00-install-collector.yaml](https://github.com/open-telemetry/opentelemetry-operator/blob/cd1d136a539820a87bbc26fa2d8ff1fb821bbcf1/tests/e2e/instrumentation-python/00-install-collector.yaml)

你应该使用哪种取决于你的需求，比如你希望如何运行应用以确保可靠性。

"Sidecar 是我们用得最少的，如果让我打赌的话，可能也是整个行业用得最少的，"Jacob 说。"它们很贵。如果你不是真的需要，就不应该用。"以 sidecar 方式运行的例子是 Istio，"用 sidecar 运行非常有意义，因为它代理流量并接入你的容器网络来改变一切的工作方式。"

如果你为所有服务以 sidecar 方式部署 Collector，会有成本开销，而且能力也有限。他说："如果你在做 Kubernetes API 调用或属性增强，以 sidecar 方式运行的开销会呈指数级增长。"他分享了一个例子："……如果你在 10k 个 pod 上以 sidecar 方式运行 [Collector 并使用 [k8sattributesprocessor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/k8sattributesprocessor?from_branch=main)]，那就是向 K8s API 发起的 10k 次 API 调用。这很贵。"

另一方面，如果你在 StatefulSet 上部署五个 pod，"那就不那么贵了。"以 StatefulSet 模式运行时，你会得到一个应该始终存在的精确副本数，每个副本都有可预测的名称——这"在你想要一致 ID 时是非常有价值的"。

由于一致的 ID，你可以用 Target Allocator 做一些额外的工作，这就是为什么它是必需的。StatefulSet 还保证的一件事是原地部署（in-place deployment），DaemonSet 也可用；即先创建新 pod 再关闭旧 pod 的方式。

> 💡 **译注**：StatefulSet 的"1-down 1-up"指先停一个旧 pod、再启一个新 pod 的滚动更新方式。由于 StatefulSet 的 pod 有固定名称和序号，Target Allocator 分配的 target 在滚动更新时不需要重新计算哈希环，保证了 scrape 的稳定性。相比之下，Deployment 的 pod 名称是随机的，每次滚动更新都会导致 target 重新分配。

"在 Deployment 中你通常做 1-up、1-down，也就是所谓的[滚动部署](https://www.techtarget.com/searchitoperations/definition/rolling-deployment)或滚动更新，"Jacob 说。如果你用 Target Allocator 做这件事，可能会得到不太可靠的 scrape。因为当新副本上线时你必须重新分配所有 target——你放置这些 target 的哈希环已经变了，需要重新计算所有已分配的哈希。

而 StatefulSet 则不需要，因为你得到一致的 ID 范围。"所以当你做 1-down 1-up 时，每次都保持相同的 target。就像一个占位符——你不需要重新计算环，"他解释道。

他指出这实际上只作为 metrics 用例有用，即你 scrape Prometheus 的场景。他指出其他场景可能会用 Deployment 模式运行，因为该模式提供了你需要的大部分功能。Collector 通常是无状态的，所以不需要保持任何东西，因此 Deployment 更精简。"你可以直接运行和滚动部署，每个人都很开心，"他说。"我们大部分 collector 就是以 Deployment 方式运行的。"

对于节点级 scraping，DaemonSet 很有用。"这允许你 scrape 每个节点上运行的 kubelet，也允许你 scrape 每个节点上运行的 node exporter——这是大多数人运行的另一个 Prometheus daemonset，"他解释道。

DaemonSet 对扩展很有用，因为它保证在每个匹配其 selector 的节点上都有 pod 运行。"如果你有 800+ 个节点的集群，运行一堆小 collector 获取这些小 metrics 比运行几个更大的 StatefulSet pod 更可靠，因为你的爆炸半径小得多，"他说。

"如果一个 pod 宕机，你只丢失少量数据，但记住，所有这些基数的东西意味着大量内存。所以如果你用 StatefulSet scrape 所有这些节点，那是大量 target、大量内存，更容易宕机，你可能丢失更多数据。"

如果 Collector 宕机，它会快速恢复，因为通常是无状态的，这意味着"通常影响很小，"Jacob 说。然而，如果你已经过了饱和点，影响"会更加波动，可能上下波动很快。"因此，拥有水平 pod 自动扩缩器（HPA）是个好主意。

这对 metrics 角度有用，但你也可以用 tracing 工作负载来做 tracing。由于一切都是基于推送的，它们更容易扩展，你可以分配 target 并做负载均衡。

"拉取式是 Prometheus 如此普遍的原因……因为它使本地开发变得很容易，你可以直接 scrape 本地端点，这也是大部分后端开发的方式，"他说。"你可以打端点 A 然后打你的 metrics 端点。然后再打端点 A 和 metrics 端点并检查，所以这是一个简单的开发循环。这也意味着你不需要跨网络，所以如果你有非常严格的代理要求来发送数据，本地开发对此要容易得多。这就是为什么 OTel 现在有一个非常好的 Prometheus exporter，它可以两者兼顾。"

### 集中式 OTel Collector 网关

目前有一个[集中式网关](https://opentelemetry.io/docs/collector/deploy/gateway/)正在推进中，这是 Jacob 之前提到的 Collector 链的一部分。这项工作以 [Arrow](https://arrow.apache.org/) 为中心。Lightstep 在改进"OTel 数据的处理速度和入口成本方面做了大量工作，使用 Apache Arrow——一个用于列式数据表示的项目，"Jacob 解释道。

他们目前正在做一些实现验证来调查其性能，并确认一切按预期工作。

### 保持遥测最新

Jacob 指出保持遥测最新很重要，因为库作者和维护者一直在开发新的性能功能和软件改进。

"这也使迁移变得容易。从某个早期版本迁移到最新版本，你可能会错过很多破坏性变更，必须小心，"他说。

他推荐使用 Dependabot，OTel 中也使用它。OTel 包同步更新，意味着你需要"一次更新相当多的包，但它确实为你全部完成，这很好，"他说。但你应该对所有依赖都这样做，因为"CVE 在行业中不断发生。如果你不跟进漏洞修复，你就把自己暴露在安全攻击之下，你不希望这样。'采取行动'是我的建议。"

## 附加资源

- 在 [OTel YouTube 频道](https://youtu.be/dpXhgZL9tzU)观看完整对话
- 要了解更多关于 OTel Operator 的信息，请在 [CNCF Slack](https://communityinviter.com/apps/cloud-native/cncf) 的 [#OTel-operator 频道](https://cloud-native.slack.com/archives/C033BJ8BASU)联系我们
- Jacob 将在 8 月 17 日 13:00 ET/10:00 PT 的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 上与终端用户工作组再次交流。请务必[标记你的日历](https://shorturl.at/cIJT2)！

## 结语

OpenTelemetry 一切关于社区，没有贡献者、维护者和用户，我们不会走到今天。我们重视用户反馈——请分享你的经验，帮助我们改进 OpenTelemetry。

以下是与我们联系的方式：

- [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上的 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 每月 [End Users Discussion Group 会议](https://opentelemetry.io/community/end-user/discussion-group/)
- [OTel in Practice session](https://opentelemetry.io/community/end-user/otel-in-practice/)
- [每月访谈/反馈 session](https://opentelemetry.io/community/end-user/interviews-feedback/)
- [OpenTelemetry LinkedIn](https://www.linkedin.com/groups/14081251)
- [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/368f811f81c27798a031b4c92024ecdd65cddc19/README.md?from_branch=main#submitting-a-blog-post)

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [X](https://x.com/opentelemetry)（前身为 Twitter）上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

---

## 总结

**关键结论**

- Deployment — 示例 ingress/00-install.yaml
- DaemonSet — 示例 daemonset-features/01-install.yaml
- StatefulSet — 示例 smoke-statefulset/00-install.yaml

**行文脉络**

- 概览
- 访谈
- 附加资源
- 结语

*（本段由正文结构与核心要点自动整理。）*
