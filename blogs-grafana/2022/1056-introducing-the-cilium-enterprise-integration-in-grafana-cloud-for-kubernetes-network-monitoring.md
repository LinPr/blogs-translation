# Grafana Cloud 中的 Cilium Enterprise 集成正式发布：为 Kubernetes 网络提供可观测性

> 原文标题：Introducing the Cilium Enterprise integration in Grafana Cloud for Kubernetes network monitoring
> 原文链接：https://grafana.com/blog/introducing-the-cilium-enterprise-integration-in-grafana-cloud-for-kubernetes-network-monitoring/
> 发布日期：2022-11-18

---

## 核心要点

- Grafana Labs 与 Isovalent 达成战略合作，把 Cilium Enterprise 的 eBPF 网络数据接入 Grafana Cloud，形成官方集成。
- 该集成**仅支持 Isovalent Cilium Enterprise**，不支持 Cilium 开源版。
- 集成预置 **4 个仪表盘**：Cilium overview、Hubble overview、Cilium operator overview、Cilium Agent overview。
- 附带 **17 条告警规则**，全部由 Isovalent 亲自策划编写，覆盖 endpoint 错误、丢包率、identity 数量逼近上限等关键故障点。
- 数据统一以标准 Prometheus 格式暴露，用 Grafana Agent 抓取即可，无需专有采集器。
- 面向的角色从系统管理员、DevOps、网络工程师一直到 SRE 与 DevSecOps，同一套仪表盘可分层取用。

## 导读

现代应用被拆成一堆 API 驱动的服务之后，一次点击可能引发后端几十上百次调用，任一环路的故障、过载或延迟都会以极难定位的方式表现成「应用有问题」。这篇是 Cilium Enterprise 集成进 Grafana Cloud 的发布说明：为什么单靠 Kubernetes 层面的指标不够、eBPF 提供的数据路径视角补上了什么、四个预置仪表盘各看什么、17 条告警分别盯哪些故障。读完后你应该清楚这套集成适合谁用、以及它的能力边界在哪。

---

把现代应用构建成一组 API 驱动的服务带来了很多好处，但说实话，简化的监控与排障并不在其中。在这样一个世界里，用户的一次「点击」可能在背后引发几十、甚至几百次 API 调用，底层连通性的任何故障、超容或者延迟，都可能（而且常常真的会）以极其难以发现和定位的方式负面影响应用行为。

这就把应用团队和 Kubernetes 平台团队放在了一个尴尬的位置：连通性可观测性比以往任何时候都更关键，但要实现它也比以往任何时候都更难。

上个月，Grafana Labs [宣布与 Isovalent 达成战略合作](https://grafana.com/about/press/2022/10/24/grafana-labs-partners-with-isovalent-to-bring-best-in-class-grafana-observability-to-ciliums-service-connectivity-on-kubernetes/?pg=blog&plcmt=body-txt)——Isovalent 是 Cilium 的创造者——正面迎接这一挑战。我们通过推出 [Grafana Cloud 上的 Cilium Enterprise 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-cilium-enterprise/?pg=blog&plcmt=body-txt)，让深入洞察 Kubernetes 上运行的应用的连通性、安全性与性能变得更容易。

## 为什么是 Cilium Enterprise 加 Grafana Cloud？

Cilium 是一个[开源项目](https://github.com/cilium/cilium)，为 Kubernetes 等云原生环境以及容器编排平台提供由 eBPF 驱动的网络、安全与可观测性能力。

Cilium 让你可以对你技术栈中 L3、L4、L7 的网络流应用并监控策略，从而既能观测也能阻断流量，还能基于 label 应用网络策略。

这是一种极其灵活的方式，其背后是 eBPF——一项革命性的 Linux 内核技术，由 Isovalent 在上游共同维护。Cilium 没有沿用 iptables 这类传统内核网络功能，而是基于 eBPF 构建，从而形成一套高效而强大的连接与安全织构，并把可观测性作为一等公民内建其中。Cilium 在集群内运行单个 agent 和一个 operator，并在应用层面完成所有插桩。

[Isovalent Cilium Enterprise](https://isovalent.com/product/) 是 Isovalent 提供的加固、企业级版本，为企业用例和规模提供额外特性。本集成面向 Isovalent Cilium Enterprise 使用，不支持 Cilium 开源软件。

借助用于 Grafana Cloud 的 Isovalent Cilium Enterprise 集成，Cilium Enterprise 部署产生的数据可以被导入 Grafana Cloud，让多种用户角色都能受益于方案中打包好的仪表盘、指标与告警。关心集群本身的系统管理员可以获取正在发生的 Kubernetes 事件信息、查看被观测集群的当前状态以及网络用量数据。DevOps 团队可以聚合出用于排查应用问题的信息。网络工程师可以钻到比系统管理员所需的更细的层面，SRE 和 DevSecOps 组织则能更深入地理解自己的应用以及它们如何遵守既有的安全策略。

下图是从 Cilium 到 Grafana Cloud 的数据通路：

![Cilium Enterprise 的观测数据流：Cilium Agent 与 Operator 以标准 Prometheus 格式暴露 eBPF 数据路径上的指标，由集群内的 Grafana Agent 抓取并 remote_write 到 Grafana Cloud，落到预置的 4 个仪表盘和 17 条告警规则上。](/images/posts/grafana/1056-introducing-the-cilium-enterprise-integration-in-grafana-cloud-for-kubernetes-network-monitoring/01-cilium-data-flow.svg)

## 面向 Cilium Enterprise 的 Grafana 仪表盘

Grafana Cloud 中新的 Cilium Enterprise 集成让团队可以轻松开始监控和维护 Kubernetes 网络层。集成自带四个预构建仪表盘，从 Kubernetes 集群的整体概览一路下钻到 Pod 之间的具体网络追踪，帮助你提取有意义的洞察。

### Cilium overview 仪表盘

Cilium overview 仪表盘展示集群总体状态与信息，例如错误数、Cilium Agent 的 API 延迟、总流量——可以说是人人都有得看的大杂烩。

这个仪表盘包含已记录和已消费的 Kubernetes 事件数据，以及流量 agent controller 运行时的 BPF map 操作。仪表盘里还有网络相关信息，例如 L7 请求数、Ingress 数据包、丢包率等等。

### Hubble overview 仪表盘

[Hubble](https://cilium.io/blog/2019/11/19/announcing-hubble/) 是运行在 Cilium 之上的、面向云原生工作负载的全分布式网络与安全可观测性平台。它提供集群内网络流的详细数据，包括集群里发生了多少流、流的类型以及流的分布追踪。这个预置 Grafana 仪表盘里有 21 种以上不同的可视化，你可以下钻到某条网络策略，也能查看各种 HTTP 指标的可视化。

你最终会收集到关于 Kubernetes 集群本身、它的网络以及各个组件的系统级信息——全部以标准 Prometheus 格式呈现，可以用 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 抓取。

还有一个额外的可视化，面向使用 [Hubble Timescape](https://isovalent.com/blog/post/2021-09-release/) 的用户——那是一个可观测性与分析平台，用来存储和查询 Cilium 与 Hubble 能收集到的全部可观测性数据。这个仪表盘帮助对 Timescape 应用本身做元监控，跟踪它跑得好不好。（注意：Hubble Timescape 仅在 Hubble 企业版中提供。）

### Cilium operator overview 仪表盘

我们还支持通过 Cilium operator overview 仪表盘监控 Cilium Enterprise 部署的整体状态，它帮助跟踪 operator 的资源占用。

### Cilium Agent overview 仪表盘

Cilium Enterprise 集成中最受欢迎的 Grafana 仪表盘之一是 Cilium Agent overview 仪表盘，它让你可以对自己的 Cilium Enterprise 部署做元监控。

其中的 Kubernetes 相关面板所监控的 Kubernetes 状态比默认的 Kubernetes 部署更多，让你能看到正在接收和消费的事件、正在发起的 API server 调用，以及其中是否有调用被丢弃。

> 💡 **译注**：为什么这里反复强调「元监控」（meta monitoring）？因为 Cilium 本身就是观测数据的生产者——如果 Agent 自己的 API 调用在失败、identity 数量逼近 per-node 上限、或网络策略把 Cilium 系统本身的流量挡掉了，那么你会看到「所有应用指标突然变平」这种假象，而真正的原因在观测链路自己身上。所谓元监控，就是先确认「测量仪本身是健康的」，再看测量结果。这也是下面那 17 条告警存在的意义：它们大多盯的不是业务，而是 Cilium 自己的健康度。

## 用于监控 Cilium Enterprise 的 Grafana 告警

在面向 Grafana Cloud 的 Cilium Enterprise 集成里，有 17 条告警规则，全部由 Cilium 背后的公司 Isovalent 专门策划和创建，用来帮你监控 Cilium Enterprise 部署。这些告警监控与 Cilium Agent 及 Kubernetes 集群状态相关的核心 Cilium 组件。它们从跟踪 warning 一直到监控 endpoint 错误这类关键数据点——所谓 endpoint 错误，是指对 Cilium endpoints API 的调用因服务端错误而失败，或者 Cilium Agent 因网络策略规则遭遇高丢包率——从而确保你的策略没有把 Cilium 系统观测自己的能力给挡住。

此外还有针对 endpoint 处于非法状态的告警，以及关于正在更新多少 API 调用、这些调用是否在失败的告警。另外在 identity 跟踪方面，有一条告警会在你接近每节点可用 identity 数量上限时发出警告。

## 进一步了解 Grafana Cloud 中的 Cilium Enterprise

要开始使用，请查看 [Cilium Enterprise 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-cilium-enterprise/?pg=blog&plcmt=body-txt)和 [Cilium Enterprise 解决方案页](https://grafana.com/solutions/cilium-enterprise/monitor/?pg=blog&plcmt=body-txt)。如果你试了这个集成，欢迎告诉我们你的想法！可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系团队。

*Grafana Cloud 是上手指标、日志、追踪和 dashboard 最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **补的是网络这一层**：Kubernetes 层面的指标看不见 Pod 之间的流，Cilium 的 eBPF 数据路径恰好补上 L3/L4/L7 的连通性视角。
- **落地成本低**：数据是标准 Prometheus 格式，用现成的 Grafana Agent 抓取即可，不需要额外专有采集器。
- **开箱即用的四盘十七告警**：从集群概览（Cilium overview）到流级细节（Hubble overview）再到两类元监控（operator、Agent），告警由 Isovalent 编写，覆盖 endpoint 错误、丢包、identity 上限等真实故障点。
- **能力边界要说清**：仅支持 Isovalent Cilium Enterprise，开源 Cilium 不在支持范围内；Hubble Timescape 的相关面板也只在企业版可用。
- 一句话：这套集成的核心价值不在于「多一块仪表盘」，而在于它把「观测链路自身的健康」也纳入了观测范围。
