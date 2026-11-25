# 回答你关于 Kubernetes 监控最常见的 9 个问题

> 原文标题：Answering your top 9 questions about monitoring in Kubernetes
> 原文链接：https://www.cncf.io/blog/2024/06/10/answering-your-top-9-questions-about-monitoring-in-kubernetes/
> 发布日期：2024-06-10
> 原文作者：Dexter Garner

---

## 核心要点

- 成本监控的关键是「实际用量 vs requests」：request 1 CPU、实际只用半个，就有一半是浪费；反过来长期贴着阈值跑的负载要扩配额。
- 工具分层：Prometheus / Grafana / Datadog 负责「现在着没着火」的一线监控，Fairwinds Insights 这类工具负责漏洞、过量配置、配置错误等「该修什么」。
- 责任边界：节点、控制面、add-on 的指标归平台/SRE 团队；应用自身日志、扩缩容事件归应用团队；资源打满这类灰区靠工单协作。
- 基线不是一次性工作：先跟 SRE 四大黄金信号（延迟、流量、错误、饱和度）跑一两周，再定阈值和告警，之后持续迭代。
- Namespace 隔离是第一位的最佳实践，其次是给工作负载打 team / owner / cost center 标签，用标签做跨命名空间的归因。
- 集群「备份」的正解是基础设施即代码：全部状态放进 Git，集群丢了就重建，而不是靠 Velero 做传统备份。

## 导读

这是 Fairwinds 一场 Kubernetes 平台监控 webinar 的问答整理，九个问题覆盖了成本、工具选型、可观测性框架、责任划分、基线、Namespace、监控必要性、备份与选型。它的价值不在技术深度，而在于把「平台团队到底该盯什么、应用团队该盯什么」这条常被含糊带过的边界讲清楚了，同时给出了一套可操作的基线流程。读完你能拿到一份监控清单的骨架，以及几个容易踩的坑：把 request 当实际用量、把监控当成一次性工程、把备份理解成存快照。

---

在 Kubernetes 里可以监控的东西很多，但你需要弄清楚哪些在监控意义上是「任务关键」的。[在最近的一场 webinar 中](https://webinars.cloudnativenow.com/building-a-kubernetes-platform-the-what-and-why-of-monitoring)，我们探讨了 Kubernetes 平台应该监控什么、该遵循哪些最佳实践，以及为什么 Kubernetes 监控对云原生应用开发如此关键。结尾的问答环节质量很高，我们想把答案更广泛地分享出来。

## 1. 我们怎么监控成本？

重要的是弄清楚三件事：今天每个工作负载花了多少钱、为什么花这么多、可以做哪些改动来降本。举例来说，如果你给某个工作负载把 request 设成 1 个 CPU，而它实际只用到半个 CPU，你基本上就浪费了半个 CPU。反过来，有些工作负载可能配置不足，从而导致可靠性问题。通过监控工作负载，你可以判断是否有负载长期顶着 CPU 和内存阈值跑——这种情况就应该[相应扩大资源配额](https://www.fairwinds.com/blog/how-to-correctly-set-resource-requests-and-limits)。要得到清晰的画面，你需要分析一个运行了一段时间的工作负载的成本。

> 💡 **译注**：这里的分母是 `requests`，不是实际用量。Kubernetes 的调度器按 request 预留资源，所以 request 定得虚高会让节点「看起来满了」而实际空转——这是云账单浪费最常见的一种，比闲置节点更隐蔽，因为集群视角看不出异常。

## 2. 我们该怎么选监控工具？

[Prometheus](https://prometheus.io/)、[Grafana](https://grafana.com/)、[Datadog](https://www.datadoghq.com/) 和 [Fairwinds Insights](https://www.fairwinds.com/insights) 彼此配合得很好。本质上，Prometheus、Grafana、Datadog 做的是「一线监控」：它们告诉你房子现在是不是着火了。如果你的应用正在崩溃、或者即将崩溃，这些工具会告诉你问题此刻在哪。Fairwinds Insights 则告诉你是否需要修漏洞、调整过量配置的工作负载、修复配置问题等等。它是对其他监控工具的补充。

## 3. Kubernetes 可观测性的最佳框架是什么？

可用的框架有很多。在公司内部，我们的应用用 Datadog，因为它开箱即用体验很好。也有开放标准，比如 [OpenTelemetry](https://opentelemetry.io/)——它是一组 API、SDK 和工具的集合，可以用来插桩、生成、采集和导出遥测数据，以分析软件性能与行为。OpenTelemetry 既有开源方案也有付费方案。Prometheus + Grafana 是 Kubernetes 内部可观测性的一套很好的栈，但最终选什么，取决于你如何在易用性、成本、社区熟悉度与可能提供不同特性的新平台之间做权衡。

## 4. 应用指标插桩、不同指标与日志的仪表盘告警，分别该由谁负责？

你需要有一个平台团队或 SRE 团队，负责节点本身的核心指标、运行 Kubernetes 自身的服务、控制面、你运行的所有 add-on（比如 cert manager 或 NGINX Ingress），以及其他支撑 Kubernetes 上应用的组件。另一端，如果你的应用跑在 Kubernetes 里，那么这些应用产生的日志——包括为这些应用拉起的 Job 以及扩缩容事件——应该由应用团队负责。当应用返回 500 错误之类的问题出现时，只有应用团队有上下文去理解某条日志到底意味着什么。

在「应用扩缩容出问题」和「应用内存/CPU 耗尽」之间还有一片灰色地带：问题该由应用团队还是 SRE 团队解决，取决于根因。两个团队之间需要协作。通常，如果平台团队在监控这些指标、且从自己这一侧找不到明显原因，他们会给应用团队开工单，说明应用正在「红线运行」，请对方解决。

下面这张图是这条责任边界的一个切分方式：

{{< figure src="/images/posts/cncf/846-answering-your-top-9-questions-about-monitoring-in-kubernetes/01-ownership.svg"
    caption="Kubernetes 监控的责任切分：节点、控制面、add-on 归平台/SRE 团队；应用日志、业务指标、扩缩容事件归应用团队；资源打满这类灰区由双方通过工单协作。" >}}

## 5. 在采用自适应黄金信号追踪之前，怎么做基线？

做基线很难，部分原因是它永远是一个持续的过程。你不能[把监控配一次](https://www.fairwinds.com/blog/building-a-kubernetes-platform-what-you-need-to-monitor-and-why)就完事；你必须不断细化：从可观测性角度要追踪什么、从监控角度仪表盘上要展示什么、以及要对什么告警。这是一个持续打磨的飞轮。

起步时，先确保你在追踪[四大黄金信号](https://sre.google/sre-book/monitoring-distributed-systems/)（延迟、流量、错误、饱和度），并观察正常行为长什么样。如果你今天就要上线应用，那就从今天开始看这些信号，看看应用生命第一周的正常状态是什么样。早期你必须不断看仪表盘，因为你还不知道正常长什么样（也不知道危险长什么样）。

一开始你其实是在做实验，摸索基线应该是什么。等你对应用在正常情况下的行为有了好的直觉，就可以开始设定阈值并明确：

- 这是我应用的正常区间
- 这是我要告警的位置
- 这些是我反复在看的东西

然后做一块把这些内容放在最显眼位置的仪表盘。

## 6. 关于 Namespace，有哪些最佳实践？

第一条最佳实践是**用 Namespace**。我们见过一些公司，基本上每个应用（以及其他一切）都部署在同一个 default 命名空间里。这会带来很多麻烦：所有东西混在一起，特定团队无法把资源分开，也无法做差异化授权。Namespace 提供了隔离，确保 A 应用团队访问不到 B 团队的东西，反之亦然。比如，你可以给 namespace A 施加不适用于 namespace B 的策略。

至少，按团队或按应用划分 Namespace 就是个很好的实践。此外还有「分层 Namespace」的概念：你可以创建一个 namespace，然后在其中创建子 namespace。这样你可以有一个承载所有应用的 namespace，再为每个应用或每个团队建子 namespace，甚至为各团队管理的每个应用再建子子 namespace。

这个概念的第二层，是给工作负载打标签，不管是团队、负责人还是成本中心。这提供了额外的方式来追踪资源、或把资源归因到某个业务单元/个人。你也可以用标签跨命名空间查看同类对象。例如，你可能有应用被标为 staging 和 production，这能给你的团队一个清晰的信号：哪些更重要。

## 7. 为什么监控在 Kubernetes 平台上如此关键？

无论你是否使用 Kubernetes，***监控都是关键的***。如果你不监控应用环境内部发生了什么，你就面临故障风险。监控展示你的整体健康指标，以及应用是否在正常行事。

你可能会觉得最坏情况是硬故障：用户访问不了应用，你每分钟都在丢收入。

但如果是「出了问题但没有完全挂掉」呢？也许 10% 的用户用得很艰难、不断收到错误信息，平台已经饱和。如果你的所有用户都在经历降级的体验，而你因为没配对的指标、看不到延迟已经飙到天花板、或者数据库正承压（举例），这种糟糕的用户体验可能会持续几小时甚至几天，直到团队里有人注意到。这可能比一个你很快知晓（并能着手解决）的硬故障更糟。

## 8. 你们有导出整个集群或部分节点的备份系统吗？

有一个叫 [Velero](https://velero.io/) 的开源方案可以做类似的事。但一般来说，我们建议客户把所有东西都存成[基础设施即代码](https://www.fairwinds.com/blog/why-infrastructure-as-code-scanning-matters-for-kubernetes-configuration)。我们[托管](https://www.fairwinds.com/managed-kubernetes)的每一个集群都是完全以基础设施即代码方式管理的。这意味着如果某个集群消失了，我们可以在几分钟内把所有这些 IaC 重新应用到新集群上、把它重建出来。这就是你思考备份策略的方式：你所有的状态都必须管理在某个 Git 仓库里，这样当集群死掉、消失或彻底失败时，它可以从零重建。

> 💡 **译注**：注意这里说的「状态」只包括声明式配置（Deployment、Service、CRD 等），不包括 etcd 里的运行时状态和持久卷里的业务数据。有状态工作负载（数据库、消息队列）仍需单独的备份方案，IaC 重建集群不会把数据带回来。

## 9. 指标用 Datadog 还是 Splunk？

我们对两者没有硬性推荐，但内部用的是 [Datadog](https://www.fairwinds.com/blog/prevent-risk-monitor-kubernetes-fairwinds-datadog)。它在把我们所有日志接进来、通过 Datadog 提供检索、决定保留多久这些方面做得很好。它开箱即用地抓取所有 Kubernetes 指标：你只要装上 Datadog agent，它就跑起来了。Splunk 大概有非常类似的能力，所以建议用一个样例集群或小集群把两者都试一下，看自己更喜欢哪个。

## 确保你在 Kubernetes 里做了监控

Kubernetes 以复杂著称，但不监控只会让这份复杂更难管理。确保你在采集集群事件、日志和链路的指标。监控会帮你理解今天的样子、应用与基础设施有多健康、以及该往哪改进。而光有监控还不够——你还需要把告警配上，这样一旦出问题，你能被通知到并快速解决。

如果你在监控和告警上需要帮助，[联系我们](https://www.fairwinds.com/fairwinds-managed-kubernetes-request)。我们的团队具备 Kubernetes 专业能力，能确保你的 Kubernetes 基础设施快速、安全、稳定。

## 总结

- **先定责任，再谈工具**：九个问题里最难的是第 4 个。节点/控制面/add-on 归平台侧，应用日志与业务指标归应用侧，资源打满这类灰区靠工单流转，先把这条线画出来，工具选型才有意义。
- **成本监控看 request 与实际用量的差**：虚高的 request 会让集群「看起来满」而实际空转，这是账单浪费最隐蔽的来源；长期贴着阈值跑的负载则该扩容而不是省。
- **基线只能靠迭代得到**：四大黄金信号起步，头一两周高频看盘建立「正常」的直觉，再定阈值与告警，然后持续打磨。想一次配好是行不通的。
- **Namespace + 标签是两件事**：Namespace 解决隔离与授权，标签解决跨命名空间的归因（team / owner / cost center / staging vs production），两者都要有。
- **IaC 能替代一半的「备份」需求，但替代不了数据备份**：声明式状态放 Git 即可重建集群，有状态负载的数据仍需独立方案。
- 一句话：Kubernetes 监控的难点不在采集，而在「谁负责哪一层」和「基线怎么来」这两件组织性的事。
